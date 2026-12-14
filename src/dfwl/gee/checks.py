"""Small server-side checks for Week 1: HLS scale and Saudi AOI refinement.

Everything here reduces at a coarse scale and only pulls small dictionaries or a
single polygon to the client.
"""

from __future__ import annotations

from typing import Any

import ee

from dfwl.config import dataset_id, find_aoi, settings
from dfwl.gee.aoi import aoi_geometry
from dfwl.gee.collections import hls
from dfwl.gee.composites import max_ndvi


def _bbox_geometry(aoi_id: str) -> ee.Geometry:
    w, s, e, n = find_aoi(aoi_id)["bbox"]
    return ee.Geometry.Rectangle([w, s, e, n], proj="EPSG:4326", geodesic=False)


def hls_red_percentiles(aoi_id: str, year: int, scale_m: int = 300) -> dict[str, Any]:
    """5th, 50th and 95th percentile of the raw HLS red band (no scaling applied).

    Returns per sensor (L30 band B4, S30 band B4) percentiles of the cloud-masked
    annual median, plus the band's data type as stored in Earth Engine.
    """
    geom = aoi_geometry(aoi_id)
    start, end = f"{year}-01-01", f"{year + 1}-01-01"
    out: dict[str, Any] = {}
    for key in ("hls_landsat", "hls_sentinel"):
        col = ee.ImageCollection(dataset_id(key)).filterBounds(geom).filterDate(start, end)
        first = col.first()
        dtype = first.select("B4").bandTypes().get("B4")
        stats = (
            col.select("B4")
            .median()
            .reduceRegion(
                ee.Reducer.percentile([5, 50, 95]), geom, scale_m, maxPixels=1e9, bestEffort=True
            )
        )
        out[key] = ee.Dictionary(
            {"n_scenes": col.size(), "dtype": dtype, "percentiles": stats}
        ).getInfo()
    # Same check through the project's pipeline function (scale_factor = 1.0)
    piped = (
        hls(geom, start, end, scale_factor=1.0)
        .select("red")
        .median()
        .reduceRegion(
            ee.Reducer.percentile([5, 50, 95]), geom, scale_m, maxPixels=1e9, bestEffort=True
        )
    )
    out["pipeline_red"] = piped.getInfo()
    return out


def _max_ndvi_years(geom: ee.Geometry, years: list[int]) -> ee.Image:
    """Per-pixel max of the annual max-NDVI of each sample year.

    One request over all years at once exceeds Earth Engine's interactive memory
    limit (about 10,000 HLS scenes per AOI for 2017 to 2025), so years are sampled.
    """
    per_year = [max_ndvi(hls(geom, f"{y}-01-01", f"{y + 1}-01-01")) for y in years]
    return ee.ImageCollection(per_year).max().rename("ndvi_max")


def refine_aoi(aoi_id: str, method: str | None = None) -> dict[str, Any]:
    """Vegetation (max NDVI over the sample years) in a transfer AOI bbox, refined polygon.

    Returns n_pixels (NDVI >= threshold at the coarse scale), n_total, and the
    GeoJSON of convex hull(mask) buffered by buffer_m, or None if the mask is empty.
    """
    cfg = settings()["aoi_refine"]
    years = [int(y) for y in cfg["years"]]
    thr, scale = cfg["ndvi_threshold"], cfg["scale_m"]
    geom = _bbox_geometry(aoi_id)
    ndvi = _max_ndvi_years(geom, years).clip(geom)
    veg = ndvi.gte(thr)
    counts = ee.Dictionary(
        {
            "n_pixels": veg.selfMask()
            .reduceRegion(ee.Reducer.count(), geom, scale, maxPixels=1e9, bestEffort=True)
            .get("ndvi_max"),
            "n_total": ndvi.reduceRegion(
                ee.Reducer.count(), geom, scale, maxPixels=1e9, bestEffort=True
            ).get("ndvi_max"),
        }
    ).getInfo()
    years_txt = ",".join(map(str, years))
    result: dict[str, Any] = {"aoi": aoi_id, "years": years_txt, "scale_m": scale, **counts}
    # Vegetation in a ring just outside the bbox: if large, the bbox cuts off fields.
    ring_m = cfg["edge_ring_m"]
    ring = geom.buffer(ring_m, maxError=scale).difference(geom, maxError=scale)
    ring_ndvi = _max_ndvi_years(ring, years)
    result["n_pixels_ring"] = (
        ring_ndvi.gte(thr)
        .selfMask()
        .reduceRegion(ee.Reducer.count(), ring, scale, maxPixels=1e9, bestEffort=True)
        .get("ndvi_max")
        .getInfo()
    )
    if not counts.get("n_pixels"):
        result["geometry"] = None
        return result
    # One polygon per connected vegetation cluster, with its pixel count. Isolated
    # patches (towns, palm groves, wadi beds) smaller than min_cluster_px are dropped
    # so they do not stretch the hull; pivot farms form large contiguous clusters.
    v = veg.selfMask()
    vectors = v.reduceToVectors(
        reducer=ee.Reducer.countEvery(),
        geometry=geom,
        scale=scale,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e9,
        bestEffort=True,
    )
    min_px = int(cfg.get("min_cluster_px", 1))
    kept = vectors.filter(ee.Filter.gte("count", min_px))
    result.update(
        ee.Dictionary(
            {
                "min_cluster_px": min_px,
                "n_clusters": vectors.size(),
                "n_clusters_kept": kept.size(),
                "n_pixels_kept": kept.aggregate_sum("count"),
            }
        ).getInfo()
    )
    if not result["n_clusters_kept"]:
        result["geometry"] = None
        return result
    method = method or cfg.get("method", "convex_hull")
    if method == "convex_hull":
        poly = (
            kept.geometry(maxError=scale)
            .convexHull(maxError=scale)
            .buffer(cfg["buffer_m"], maxError=scale)
        )
    elif method == "clusters":
        # Union of the kept clusters, each buffered: tighter for scattered farms.
        poly = (
            kept.map(lambda f: f.buffer(cfg["buffer_m"], maxError=scale))
            .union(maxError=scale)
            .geometry(maxError=scale)
        )
    else:
        raise ValueError(f"aoi_refine.method must be convex_hull or clusters, got {method}")
    result["method"] = method
    result["geometry"] = poly.transform("EPSG:4326", maxError=scale).getInfo()
    return result


def grace_series(aoi_id: str) -> list[dict[str, Any]]:
    """Monthly GRACE/GRACE-FO mascon water storage (cm) averaged over the AOI bbox.

    About 200 monthly values: a small getInfo at the mascon's ~50 km scale.
    """
    geom = _bbox_geometry(aoi_id) if "bbox" in find_aoi(aoi_id) else aoi_geometry(aoi_id)
    col = ee.ImageCollection(dataset_id("grace_mascon")).select("lwe_thickness")

    def _row(img: ee.Image) -> ee.Feature:
        v = img.reduceRegion(ee.Reducer.mean(), geom, 55660, maxPixels=1e9, bestEffort=True)
        return ee.Feature(
            None, {"date": img.date().format("YYYY-MM-dd"), "lwe_cm": v.get("lwe_thickness")}
        )

    fc = ee.FeatureCollection(col.map(_row)).filter(ee.Filter.notNull(["lwe_cm"]))
    return [f["properties"] for f in fc.getInfo()["features"]]

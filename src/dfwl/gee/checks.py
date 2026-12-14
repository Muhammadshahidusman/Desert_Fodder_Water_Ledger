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


def refine_aoi(aoi_id: str) -> dict[str, Any]:
    """Max-NDVI vegetation summary inside a transfer AOI bbox and a refined polygon.

    Returns n_pixels (NDVI >= threshold at the coarse scale), n_total, and the
    GeoJSON of convex hull(mask) buffered by buffer_m, or None if the mask is empty.
    """
    cfg = settings()["aoi_refine"]
    year, thr, scale = cfg["year"], cfg["ndvi_threshold"], cfg["scale_m"]
    geom = _bbox_geometry(aoi_id)
    ndvi = max_ndvi(hls(geom, f"{year}-01-01", f"{year + 1}-01-01")).clip(geom)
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
    result: dict[str, Any] = {"aoi": aoi_id, "year": year, "scale_m": scale, **counts}
    if not counts.get("n_pixels"):
        result["geometry"] = None
        return result
    vectors = veg.selfMask().reduceToVectors(
        geometry=geom,
        scale=scale,
        geometryType="polygon",
        eightConnected=True,
        maxPixels=1e9,
        bestEffort=True,
    )
    hull = (
        vectors.geometry(maxError=scale)
        .convexHull(maxError=scale)
        .buffer(cfg["buffer_m"], maxError=scale)
    )
    result["geometry"] = hull.transform("EPSG:4326", maxError=scale).getInfo()
    return result

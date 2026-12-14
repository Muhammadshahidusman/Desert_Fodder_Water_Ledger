"""Open reference field polygons that replace manual labels (no `ee` imports).

* US: USDA NASS Crop Sequence Boundaries (CSB), queried per county from the official
  NASS ArcGIS FeatureServer (public domain).
* Saudi Arabia: Fields of The World (FTW) global boundaries, read per AOI bbox from
  the country GeoParquet on Source Cooperative (CC-BY 4.0).

Center pivots are kept with `circular_fields` (circularity 4*pi*A/P^2 in UTM).
Outputs are GeoParquet in EPSG:4326 under data/external/{csb,ftw}/.
"""

from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import shapely

from dfwl.config import DATA_DIR, downloads, find_aoi, settings

STORAGE_CRS = "EPSG:4326"


def _metric_crs(gdf: gpd.GeoDataFrame, crs: str | int | None) -> Any:
    if crs is not None:
        return crs
    if gdf.crs is not None and gdf.crs.is_projected:
        return gdf.crs
    return gdf.estimate_utm_crs()


def circularity(
    gdf: gpd.GeoDataFrame, crs: str | int | None = None, simplify_m: float = 0.0
) -> pd.Series:
    """4*pi*A/P^2 per polygon, computed in a metric CRS (UTM if not given).

    1.0 for a perfect circle, about 0.785 for a square, near 0 for slivers.

    simplify_m: polygons traced from raster pixels (CSB from 30 m CDL, FTW from 10 m
    imagery) have staircase edges that inflate the perimeter by up to 4/pi, so a
    rasterised circle scores about 0.62. The perimeter is then measured on the
    geometry simplified with this tolerance (use the source pixel size). Area always
    comes from the original geometry.
    """
    metric = gdf.to_crs(_metric_crs(gdf, crs)).geometry
    area = metric.area
    perim = (metric.simplify(simplify_m) if simplify_m > 0 else metric).length
    out = 4 * math.pi * area / perim.pow(2)
    return out.where(perim > 0, 0.0)


def circular_fields(
    gdf: gpd.GeoDataFrame,
    min_circularity: float = 0.85,
    min_ha: float = 5,
    max_ha: float = 260,
    *,
    crs: str | int | None = None,
    simplify_m: float = 0.0,
) -> gpd.GeoDataFrame:
    """Keep polygons that look like center pivots.

    Adds `circularity` and `area_ha` (both computed in `crs`, default the local UTM
    zone) and returns rows with circularity >= min_circularity and
    min_ha <= area_ha <= max_ha. Geometry stays in the input CRS. See `circularity`
    for `simplify_m` (perimeter of pixel-traced polygons).
    """
    if gdf.empty:
        return gdf.assign(circularity=pd.Series(dtype=float), area_ha=pd.Series(dtype=float))
    metric_crs = _metric_crs(gdf, crs)
    area_ha = gdf.to_crs(metric_crs).geometry.area / 10_000
    circ = circularity(gdf, metric_crs, simplify_m)
    out = gdf.assign(circularity=circ.to_numpy(), area_ha=area_ha.to_numpy())
    keep = (
        (out["circularity"] >= min_circularity)
        & (out["area_ha"] >= min_ha)
        & (out["area_ha"] <= max_ha)
    )
    return out.loc[keep].copy()


def circularity_summary(raw: gpd.GeoDataFrame, crs: str, source: str) -> dict[str, float]:
    """Counts and circularity quantiles of all polygons inside the area range."""
    ref = settings()["reference"]
    if raw.empty:
        return {"n_all": 0, "n_in_area": 0, "circ_q50": float("nan"), "circ_q90": float("nan")}
    allc = circular_fields(
        raw,
        0.0,
        ref["min_area_ha"],
        ref["max_area_ha"],
        crs=crs,
        simplify_m=ref[f"{source}_simplify_m"],
    )
    c = allc["circularity"]
    return {
        "n_all": len(raw),
        "n_in_area": len(allc),
        "circ_q50": float(c.quantile(0.5)) if len(c) else float("nan"),
        "circ_q90": float(c.quantile(0.9)) if len(c) else float("nan"),
    }


def circular_fields_from_config(
    gdf: gpd.GeoDataFrame, crs: str | int | None = None, source: str = "csb"
) -> gpd.GeoDataFrame:
    """`circular_fields` with thresholds from config/settings.yaml `reference`."""
    ref = settings()["reference"]
    return circular_fields(
        gdf,
        min_circularity=ref["min_circularity"],
        min_ha=ref["min_area_ha"],
        max_ha=ref["max_area_ha"],
        crs=crs,
        simplify_m=ref[f"{source}_simplify_m"],
    )


def aoi_utm(aoi_id: str) -> str:
    return f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"


# ---------------------------------------------------------------- CSB (US)
def _get_json(url: str, params: dict[str, Any], timeout: int = 120) -> dict[str, Any]:
    full = url + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(full, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_csb_county(geoid: str, service_url: str | None = None) -> gpd.GeoDataFrame:
    """All CSB polygons of one county (5-digit GEOID), paged, returned in EPSG:4326."""
    cfg = downloads()["crop_sequence_boundaries"]
    url = (service_url or cfg["service_url"]).rstrip("/") + "/query"
    page = int(settings()["reference"]["csb_page_size"])
    where = f"statefips='{geoid[:2]}' AND cntyfips='{geoid[2:]}'"
    frames: list[gpd.GeoDataFrame] = []
    offset = 0
    while True:
        data = _get_json(
            url,
            {
                "where": where,
                "outFields": "*",
                "outSR": 4326,
                "orderByFields": "objectid",
                "resultOffset": offset,
                "resultRecordCount": page,
                "f": "geojson",
            },
        )
        feats = data.get("features", [])
        if feats:
            frames.append(gpd.GeoDataFrame.from_features(feats, crs=STORAGE_CRS))
        exceeded = data.get("properties", {}).get("exceededTransferLimit") or data.get(
            "exceededTransferLimit"
        )
        if len(feats) < page and not exceeded:
            break
        offset += len(feats)
        if not feats:
            break
    if not frames:
        return gpd.GeoDataFrame(geometry=[], crs=STORAGE_CRS)
    gdf = pd.concat(frames, ignore_index=True)
    return gpd.GeoDataFrame(gdf, geometry="geometry", crs=STORAGE_CRS)


def csb_active_in_year(gdf: gpd.GeoDataFrame, year: int) -> gpd.GeoDataFrame:
    """CSB fields whose CDL code in `year` is a crop (not fallow or non-crop cover)."""
    col = f"cdl{year}"
    if col not in gdf.columns:
        raise KeyError(f"CSB release has no column {col}")
    inactive = set(settings()["reference"]["csb_inactive_codes"])
    return gdf.loc[~gdf[col].isin(inactive)].copy()


def build_csb_reference(
    aoi_id: str, out_dir: Path | None = None, *, refresh: bool = False
) -> gpd.GeoDataFrame:
    """Fetch CSB for a US AOI (or reuse the cached raw file), keep circular fields."""
    rec = find_aoi(aoi_id)
    if "geoid" not in rec:
        raise ValueError(f"{aoi_id} is not a US county AOI")
    out_dir = out_dir or DATA_DIR / "external" / "csb"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / f"csb_all_{aoi_id}.parquet"
    if raw_path.exists() and not refresh:
        raw = gpd.read_parquet(raw_path)
    else:
        raw = fetch_csb_county(rec["geoid"])
        raw.to_parquet(raw_path)
    circ = circular_fields_from_config(raw, crs=aoi_utm(aoi_id), source="csb")
    circ = circ.assign(region=aoi_id)
    circ.to_parquet(out_dir / f"csb_circular_{aoi_id}.parquet")
    circ.attrs["summary"] = circularity_summary(raw, aoi_utm(aoi_id), "csb")
    return circ


# ---------------------------------------------------------------- FTW (Saudi)
def fetch_ftw_bbox(
    bbox: list[float], source_url: str | None = None, min_confidence: float | None = None
) -> gpd.GeoDataFrame:
    """FTW polygons whose bbox lies inside `bbox` [w, s, e, n], via HTTP range reads.

    Uses DuckDB so only the row groups that overlap the bbox are downloaded.
    """
    import duckdb

    cfg = downloads()["fields_of_the_world_global"]
    local = DATA_DIR.parent / cfg["local_path"] if cfg.get("local_path") else None
    if source_url:
        src = source_url
    elif local is not None and local.exists() and local.stat().st_size == cfg["size_bytes"]:
        src = local.as_posix()  # full file downloaded once (robust to flaky HTTP)
    else:
        src = cfg["parquet_url"]
    w, s, e, n = (float(v) for v in bbox)
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    conf_sql = ""
    if min_confidence is not None:
        conf_sql = f"AND (confidence IS NULL OR confidence >= {float(min_confidence)})"
    q = f"""
        SELECT id, confidence,
               "determination:datetime" AS determination_datetime,
               "metrics:area" AS ftw_area_m2,
               geometry
        FROM read_parquet('{src}')
        WHERE bbox.xmin >= {w} AND bbox.xmax <= {e}
          AND bbox.ymin >= {s} AND bbox.ymax <= {n}
          {conf_sql}
    """
    df = con.execute(q).fetch_df()
    con.close()
    geom = shapely.from_wkb(df.pop("geometry").map(bytes))
    gdf = gpd.GeoDataFrame(df, geometry=geom, crs=STORAGE_CRS)
    gdf["year"] = pd.to_datetime(gdf["determination_datetime"], utc=True).dt.year
    return gdf


def ftw_us_source(partition: str) -> str:
    """Local FTW US state file if fully downloaded, else its URL (HTTP range reads)."""
    cfg = downloads()["fields_of_the_world_global"]
    local = DATA_DIR.parent / cfg["us_local_dir"] / f"{partition}.parquet"
    if local.exists() and local.stat().st_size == cfg["us_size_bytes"].get(partition):
        return local.as_posix()
    return cfg["us_partition_url"].format(partition=partition)


def clip_to_polygon(gdf: gpd.GeoDataFrame, polygon_geojson: dict[str, Any]) -> gpd.GeoDataFrame:
    """Keep features whose representative point lies inside the polygon (EPSG:4326)."""
    poly = shapely.geometry.shape(polygon_geojson)
    inside = gdf.geometry.representative_point().within(poly)
    return gdf.loc[inside.to_numpy()].copy()


def build_ftw_reference(
    aoi_id: str,
    out_dir: Path | None = None,
    *,
    refresh: bool = False,
    polygon_geojson: dict[str, Any] | None = None,
) -> gpd.GeoDataFrame:
    """Fetch FTW in an AOI (or reuse the cached raw file) and keep circular fields.

    Saudi AOIs use their bbox and the Saudi file. US AOIs pass `polygon_geojson` (the
    TIGER county); FTW is read from the AOI's state partition and clipped to it.
    """
    rec = find_aoi(aoi_id)
    if polygon_geojson is None and "bbox" not in rec:
        raise ValueError(f"{aoi_id} has no bbox; pass polygon_geojson")
    ref = settings()["reference"]
    out_dir = out_dir or DATA_DIR / "external" / "ftw"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / f"ftw_all_{aoi_id}.parquet"
    if raw_path.exists() and not refresh:
        raw = gpd.read_parquet(raw_path)
    else:
        if polygon_geojson is not None:
            bbox = list(shapely.geometry.shape(polygon_geojson).bounds)
            src = ftw_us_source(rec["ftw_partition"]) if "ftw_partition" in rec else None
        else:
            bbox, src = rec["bbox"], None
        raw = fetch_ftw_bbox(bbox, source_url=src, min_confidence=ref["ftw_min_confidence"])
        raw = raw.loc[raw["year"].isin(ref["ftw_years"])]
        if polygon_geojson is not None:
            raw = clip_to_polygon(raw, polygon_geojson)
        raw.to_parquet(raw_path)
    circ = circular_fields_from_config(raw, crs=aoi_utm(aoi_id), source="ftw")
    circ = circ.assign(region=aoi_id)
    circ.to_parquet(out_dir / f"ftw_circular_{aoi_id}.parquet")
    circ.attrs["summary"] = circularity_summary(raw, aoi_utm(aoi_id), "ftw")
    return circ


def reference_all_fields(aoi_id: str, year: int) -> gpd.GeoDataFrame | None:
    """All cached reference fields of an AOI in the area range, nearest year to YEAR.

    Used for shape-tolerant precision. None if the raw file is missing.
    """
    circ_path = reference_path(aoi_id)
    src = circ_path.parent.name  # csb or ftw
    raw_path = circ_path.parent / f"{src}_all_{aoi_id}.parquet"
    if not raw_path.exists():
        return None
    raw = gpd.read_parquet(raw_path)
    if src == "csb" and f"cdl{year}" in raw.columns:
        raw = csb_active_in_year(raw, year)
    if "year" in raw.columns and len(raw):
        ref_year = min(set(raw["year"]), key=lambda y: (abs(int(y) - year), -int(y)))
        raw = raw.loc[raw["year"] == ref_year]
    ref = settings()["reference"]
    return circular_fields(raw, 0.0, ref["min_area_ha"], ref["max_area_ha"], crs=aoi_utm(aoi_id))


def reference_path(aoi_id: str) -> Path:
    """Path of the circular reference GeoParquet for an AOI (CSB or FTW)."""
    rec = find_aoi(aoi_id)
    if "geoid" in rec and settings()["reference"].get("us_source", "csb") == "csb":
        return DATA_DIR / "external" / "csb" / f"csb_circular_{aoi_id}.parquet"
    return DATA_DIR / "external" / "ftw" / f"ftw_circular_{aoi_id}.parquet"

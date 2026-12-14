"""Pivot detection on a local max-NDVI GeoTIFF (TRD 4.2). No `ee` imports.

The Hough accumulator holds one float array per radius, so a county-size raster is
processed in overlapping tiles. A circle is kept by the tile whose core (the tile
minus the overlap margin) contains its centre, so each circle is counted once.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

from dfwl.config import OUTPUT_DIR, find_aoi, settings
from dfwl.pivots.hough import (
    Circle,
    circle_ring_fraction,
    circle_vegetation_fraction,
    detect_circles,
    detect_circles_components,
    suppress_overlaps,
)
from dfwl.pivots.vectorize import circles_to_gdf

STORAGE_CRS = "EPSG:4326"


def _tile_starts(size: int, core: int) -> list[int]:
    return list(range(0, max(size, 1), core))


def detect_circles_tiled(
    ndvi: np.ndarray,
    pixel_size_m: float,
    *,
    min_radius_m: float,
    max_radius_m: float,
    min_ndvi: float,
    min_vegetated_fraction: float,
    tile_px: int = 1024,
    threshold: float = 0.35,
    min_ring_contrast: float = 0.3,
    ring: tuple[float, float] = (1.1, 1.3),
    max_centre_ratio: float = 0.8,
    method: str = "hough",
    min_circularity: float = 0.8,
    min_disk_iou: float = 0.9,
) -> list[Circle]:
    """Circles over the full array in full-array pixel coordinates.

    method: "hough" (tiled Hough, filters below), "components" (round connected
    components, see detect_circles_components) or "both" (union, then NMS).

    A circle is kept when (1) its vegetated fraction (NDVI >= min_ndvi inside) is at
    least `min_vegetated_fraction`, (2) the inside fraction exceeds the fraction in the
    annulus ring[0]*r to ring[1]*r by `min_ring_contrast`, and (3) it survives
    non-maximum suppression of overlapping circles.
    """
    if method not in ("hough", "components", "both"):
        raise ValueError(f"unknown method {method!r}")
    out: list[Circle] = []
    if method in ("components", "both"):
        out += detect_circles_components(
            ndvi,
            pixel_size_m,
            min_radius_m=min_radius_m,
            max_radius_m=max_radius_m,
            min_ndvi=min_ndvi,
            min_circularity=min_circularity,
            min_disk_iou=min_disk_iou,
        )
    if method == "components":
        return suppress_overlaps(out, max_centre_ratio)
    margin = int(np.ceil(2 * max_radius_m / pixel_size_m)) + 4
    core = max(tile_px - 2 * margin, margin)
    h, w = ndvi.shape
    for r0 in _tile_starts(h, core):
        for c0 in _tile_starts(w, core):
            rs, cs = max(r0 - margin, 0), max(c0 - margin, 0)
            re_, ce = min(r0 + core + margin, h), min(c0 + core + margin, w)
            sub = ndvi[rs:re_, cs:ce]
            if not np.any(np.nan_to_num(sub) >= min_ndvi):
                continue
            for c in detect_circles(
                sub,
                pixel_size_m,
                min_radius_m=min_radius_m,
                max_radius_m=max_radius_m,
                min_ndvi=min_ndvi,
                threshold=threshold,
            ):
                row, col = c.row + rs, c.col + cs
                if not (r0 <= row < r0 + core and c0 <= col < c0 + core):
                    continue
                inside = circle_vegetation_fraction(sub, c, min_ndvi)
                if inside < min_vegetated_fraction:
                    continue
                outside = circle_ring_fraction(sub, c, min_ndvi, *ring)
                if inside - outside < min_ring_contrast:
                    continue
                out.append(Circle(row, col, c.radius_px, c.score))
    return suppress_overlaps(out, max_centre_ratio)


def detect_pivots_geotiff(
    tif: Path, aoi_id: str, year: int, *, tile_px: int = 1024
) -> gpd.GeoDataFrame:
    """Detect pivots in a max-NDVI GeoTIFF (projected, metres) and return EPSG:4326 polygons.

    Columns: pivot_id, region, year, radius_m, area_ha, hough_score, geometry.
    `area_ha` is computed in the AOI's UTM zone.
    """
    ndvi, transform, crs = read_ndvi(tif)
    circles = detect_circles_tiled(ndvi, abs(transform.a), tile_px=tile_px, **detector_params())
    return circles_to_fields(circles, transform, crs, aoi_id, year)


def read_ndvi(tif: Path) -> tuple[np.ndarray, Any, str]:
    """Band 1 of a projected GeoTIFF as float32 with NaN for nodata, plus transform and CRS."""
    with rasterio.open(tif) as src:
        if src.crs is None or not src.crs.is_projected:
            raise ValueError(f"{tif} must be in a projected (metric) CRS, got {src.crs}")
        arr = src.read(1, window=Window(0, 0, src.width, src.height), masked=True)
        return arr.filled(np.nan).astype("float32"), src.transform, src.crs.to_string()


def detector_params(**overrides: Any) -> dict[str, Any]:
    """Keyword arguments for detect_circles_tiled from config/settings.yaml."""
    piv = settings()["pivots"]
    params = {
        "min_radius_m": piv["min_radius_m"],
        "max_radius_m": piv["max_radius_m"],
        "min_ndvi": piv["min_peak_ndvi"],
        "min_vegetated_fraction": settings()["scoring"]["min_vegetated_fraction"],
        "threshold": piv["hough_threshold"],
        "min_ring_contrast": piv["min_ring_contrast"],
        "ring": tuple(piv["ring"]),
        "max_centre_ratio": piv["max_centre_ratio"],
        "method": piv["method"],
        "min_circularity": piv["min_circularity"],
        "min_disk_iou": piv["min_disk_iou"],
    }
    params.update(overrides)
    return params


def circles_to_fields(
    circles: list[Circle], transform: Any, crs: str, aoi_id: str, year: int
) -> gpd.GeoDataFrame:
    """Circles in pixel coordinates to EPSG:4326 pivot polygons with UTM area_ha."""
    cols = ["pivot_id", "region", "year", "radius_m", "area_ha", "hough_score", "geometry"]
    if not circles:
        return gpd.GeoDataFrame({c: [] for c in cols[:-1]}, geometry=[], crs=STORAGE_CRS)
    gdf = circles_to_gdf(circles, transform, crs)
    utm = f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"
    gdf["area_ha"] = gdf.to_crs(utm).geometry.area.to_numpy() / 10_000
    gdf["region"] = aoi_id
    gdf["year"] = year
    return gdf[cols].to_crs(STORAGE_CRS)


def fields_path(aoi_id: str, year: int) -> Path:
    return OUTPUT_DIR / "tables" / f"fields_{aoi_id}_{year}.parquet"


def tune_detector(
    tif: Path,
    aoi_id: str,
    year: int,
    ref: gpd.GeoDataFrame,
    grid: dict[str, list[Any]],
    *,
    tile_px: int = 1024,
    ref_all: gpd.GeoDataFrame | None = None,
) -> pd.DataFrame:
    """Object F1 against `ref` for every combination of detector parameters in `grid`.

    Calibrate on training AOIs only; report the chosen setting on the hold-outs.
    """
    from itertools import product

    from dfwl.pivots.score import score_pivots

    ndvi, transform, crs = read_ndvi(tif)
    utm = f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"
    iou = settings()["scoring"]["iou_threshold"]
    keys = list(grid)
    rows = []
    for values in product(*(grid[k] for k in keys)):
        over = dict(zip(keys, values, strict=True))
        if "ring" in over:
            over["ring"] = tuple(over["ring"])
        circles = detect_circles_tiled(
            ndvi, abs(transform.a), tile_px=tile_px, **detector_params(**over)
        )
        pred = circles_to_fields(circles, transform, crs, aoi_id, year)
        rows.append({**over, **score_pivots(pred, ref, utm, iou, ref_all).as_dict()})
    key = "f1" if ref_all is None else "f1_mixed"
    return pd.DataFrame(rows).sort_values(key, ascending=False, ignore_index=True)

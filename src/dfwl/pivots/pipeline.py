"""Pivot detection on a local max-NDVI GeoTIFF (TRD 4.2). No `ee` imports.

The Hough accumulator holds one float array per radius, so a county-size raster is
processed in overlapping tiles. A circle is kept by the tile whose core (the tile
minus the overlap margin) contains its centre, so each circle is counted once.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.windows import Window

from dfwl.config import OUTPUT_DIR, find_aoi, settings
from dfwl.pivots.hough import Circle, circle_vegetation_fraction, detect_circles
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
) -> list[Circle]:
    """Hough circles over the full array, tile by tile, in full-array pixel coordinates.

    Circles whose vegetated fraction (NDVI >= min_ndvi inside the circle) is below
    `min_vegetated_fraction` are dropped.
    """
    margin = int(np.ceil(2 * max_radius_m / pixel_size_m)) + 4
    core = max(tile_px - 2 * margin, margin)
    h, w = ndvi.shape
    out: list[Circle] = []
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
                if circle_vegetation_fraction(sub, c, min_ndvi) < min_vegetated_fraction:
                    continue
                out.append(Circle(row, col, c.radius_px, c.score))
    return out


def detect_pivots_geotiff(
    tif: Path, aoi_id: str, year: int, *, tile_px: int = 1024
) -> gpd.GeoDataFrame:
    """Detect pivots in a max-NDVI GeoTIFF (projected, metres) and return EPSG:4326 polygons.

    Columns: pivot_id, region, year, radius_m, area_ha, hough_score, geometry.
    `area_ha` is computed in the AOI's UTM zone.
    """
    piv = settings()["pivots"]
    sc = settings()["scoring"]
    with rasterio.open(tif) as src:
        if src.crs is None or not src.crs.is_projected:
            raise ValueError(f"{tif} must be in a projected (metric) CRS, got {src.crs}")
        arr = src.read(1, window=Window(0, 0, src.width, src.height), masked=True)
        ndvi = arr.filled(np.nan).astype("float32")
        transform, crs = src.transform, src.crs.to_string()
        px = abs(transform.a)
    circles = detect_circles_tiled(
        ndvi,
        px,
        min_radius_m=piv["min_radius_m"],
        max_radius_m=piv["max_radius_m"],
        min_ndvi=piv["min_peak_ndvi"],
        min_vegetated_fraction=sc["min_vegetated_fraction"],
        tile_px=tile_px,
    )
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

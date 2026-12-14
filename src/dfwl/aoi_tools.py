"""AOI geometry helpers without Earth Engine: areas in UTM and coverage checks."""

from __future__ import annotations

from typing import Any

import geopandas as gpd
from shapely.geometry import box, shape

STORAGE_CRS = "EPSG:4326"


def area_km2(geom_geojson: dict[str, Any], utm_epsg: int) -> float:
    """Area of a GeoJSON geometry (EPSG:4326) in km2, computed in the given UTM zone."""
    s = gpd.GeoSeries([shape(geom_geojson)], crs=STORAGE_CRS).to_crs(f"EPSG:{utm_epsg}")
    return float(s.area.iloc[0] / 1e6)


def bbox_km2(bbox: list[float], utm_epsg: int) -> float:
    """Area of a [w, s, e, n] box in km2, computed in the given UTM zone."""
    s = gpd.GeoSeries([box(*bbox)], crs=STORAGE_CRS).to_crs(f"EPSG:{utm_epsg}")
    return float(s.area.iloc[0] / 1e6)


def fields_outside(fields: gpd.GeoDataFrame, polygon_geojson: dict[str, Any]) -> tuple[int, int]:
    """(n_outside, n_total): fields whose representative point is outside the polygon."""
    if fields.empty:
        return 0, 0
    poly = shape(polygon_geojson)
    pts = fields.to_crs(STORAGE_CRS).geometry.representative_point()
    outside = int((~pts.within(poly)).sum())
    return outside, len(fields)

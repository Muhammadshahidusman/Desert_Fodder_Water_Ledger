"""Convert detected circles (pixel space) into GeoDataFrame polygons."""

from __future__ import annotations

import geopandas as gpd
from affine import Affine
from shapely.geometry import Point

from dfwl.pivots.hough import Circle


def circles_to_gdf(circles: list[Circle], transform: Affine, crs: str) -> gpd.GeoDataFrame:
    """Buffer circle centres by their radius in the raster's (projected) CRS.

    `transform` is the rasterio affine of the source tile; the CRS must be metric
    (UTM) so the radius maps to metres.
    """
    px = abs(transform.a)
    records = []
    for i, c in enumerate(circles):
        x, y = transform * (c.col + 0.5, c.row + 0.5)
        r_m = c.radius_px * px
        records.append(
            {
                "pivot_id": i,
                "radius_m": r_m,
                "area_ha": 3.141592653589793 * r_m**2 / 10_000,
                "hough_score": c.score,
                "geometry": Point(x, y).buffer(r_m, quad_segs=32),
            }
        )
    return gpd.GeoDataFrame(records, geometry="geometry", crs=crs)

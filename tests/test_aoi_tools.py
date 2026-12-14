import geopandas as gpd
import pytest
from shapely.geometry import Point, box, mapping

from dfwl.aoi_tools import area_km2, bbox_km2, fields_outside


def test_bbox_area_utm():
    # 0.1 x 0.1 degree at 30N: about 9.65 km x 11.09 km
    assert bbox_km2([38.0, 30.0, 38.1, 30.1], 32637) == pytest.approx(107.1, rel=0.01)


def test_area_km2_matches_bbox():
    geom = mapping(box(38.0, 30.0, 38.1, 30.1))
    assert area_km2(geom, 32637) == pytest.approx(bbox_km2([38.0, 30.0, 38.1, 30.1], 32637))


def test_fields_outside():
    poly = mapping(box(38.0, 30.0, 38.1, 30.1))
    fields = gpd.GeoDataFrame(
        geometry=[Point(38.05, 30.05).buffer(0.002), Point(38.5, 30.5).buffer(0.002)],
        crs="EPSG:4326",
    )
    assert fields_outside(fields, poly) == (1, 2)

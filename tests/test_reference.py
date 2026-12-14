import math

import geopandas as gpd
import pytest
from shapely.geometry import Point, box

from dfwl.reference import circular_fields, circularity

UTM = "EPSG:32612"
X0, Y0 = 700_000.0, 3_700_000.0


def _shapes() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {"name": ["circle", "square", "thin"]},
        geometry=[
            Point(X0, Y0).buffer(400, quad_segs=64),  # 50.3 ha
            box(X0 + 2000, Y0, X0 + 2700, Y0 + 700),  # 49 ha
            box(X0 + 4000, Y0, X0 + 6000, Y0 + 50),  # 10 ha sliver
        ],
        crs=UTM,
    )


def test_circularity_values():
    c = circularity(_shapes(), crs=UTM)
    assert c.iloc[0] == pytest.approx(1.0, abs=0.01)
    assert c.iloc[1] == pytest.approx(math.pi / 4, abs=0.01)
    assert c.iloc[2] < 0.2


def test_circular_fields_keeps_only_circle():
    out = circular_fields(_shapes(), crs=UTM)
    assert list(out["name"]) == ["circle"]
    assert out["area_ha"].iloc[0] == pytest.approx(math.pi * 400**2 / 10_000, rel=0.01)


def test_circular_fields_area_limits():
    gdf = gpd.GeoDataFrame(
        {"name": ["tiny", "ok", "huge"]},
        geometry=[
            Point(X0, Y0).buffer(100, quad_segs=64),  # 3.1 ha < 5
            Point(X0 + 3000, Y0).buffer(400, quad_segs=64),  # 50 ha
            Point(X0 + 9000, Y0).buffer(1000, quad_segs=64),  # 314 ha > 260
        ],
        crs=UTM,
    )
    assert list(circular_fields(gdf, crs=UTM)["name"]) == ["ok"]


def test_circular_fields_from_geographic_input_uses_utm():
    gdf = _shapes().to_crs("EPSG:4326")
    out = circular_fields(gdf)  # CRS estimated from data
    assert list(out["name"]) == ["circle"]
    assert out.crs.to_epsg() == 4326
    assert out["area_ha"].iloc[0] == pytest.approx(50.27, rel=0.01)


def _pixel_circle(radius_m: float = 400, px: float = 30) -> gpd.GeoDataFrame:
    """A circle traced from raster pixels (staircase edge), like CSB from 30 m CDL."""
    from shapely import union_all

    n = int(radius_m // px) + 1
    cells = [
        box(X0 + i * px, Y0 + j * px, X0 + (i + 1) * px, Y0 + (j + 1) * px)
        for i in range(-n, n)
        for j in range(-n, n)
        if ((i + 0.5) * px) ** 2 + ((j + 0.5) * px) ** 2 <= radius_m**2
    ]
    square = box(X0 + 5000, Y0, X0 + 5700, Y0 + 700)
    return gpd.GeoDataFrame(
        {"name": ["pixel_circle", "square"]}, geometry=[union_all(cells), square], crs=UTM
    )


def test_pixel_traced_circle_needs_simplify():
    gdf = _pixel_circle()
    raw = circularity(gdf, crs=UTM)
    assert raw.iloc[0] < 0.85  # staircase perimeter hides the circle
    smooth = circularity(gdf, crs=UTM, simplify_m=30)
    assert smooth.iloc[0] >= 0.9
    assert smooth.iloc[1] == pytest.approx(math.pi / 4, abs=0.01)  # square unchanged
    out = circular_fields(gdf, crs=UTM, simplify_m=30)
    assert list(out["name"]) == ["pixel_circle"]


def test_clip_to_polygon_keeps_inside_fields():
    from shapely.geometry import mapping

    from dfwl.reference import clip_to_polygon

    gdf = gpd.GeoDataFrame(
        {"id": [1, 2]},
        geometry=[Point(-114.2, 33.8).buffer(0.002), Point(-110.0, 33.8).buffer(0.002)],
        crs="EPSG:4326",
    )
    out = clip_to_polygon(gdf, mapping(box(-114.7, 33.0, -113.3, 34.3)))
    assert out["id"].tolist() == [1]


def test_ftw_us_source_falls_back_to_url(monkeypatch, tmp_path):
    import dfwl.reference as ref

    monkeypatch.setattr(ref, "DATA_DIR", tmp_path / "data")
    src = ref.ftw_us_source("US_AZ")
    assert src.startswith("https://") and src.endswith("US_AZ.parquet")


def test_us_reference_path_follows_settings():
    from dfwl.config import settings
    from dfwl.reference import reference_path

    expected = "ftw" if settings()["reference"]["us_source"] == "ftw" else "csb"
    assert reference_path("az_la_paz").parent.name == expected

import geopandas as gpd
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Point
from typer.testing import CliRunner

from dfwl.cli import app
from dfwl.pivots.pipeline import detect_circles_tiled, detect_pivots_geotiff
from dfwl.pivots.score import score_pivots

UTM = "EPSG:32612"
PX = 30.0
X0, Y0 = 700_000.0, 3_750_000.0  # upper-left corner, La Paz County area
# (row, col) centres in pixels, radius 13 px = 390 m (47.8 ha)
CENTRES = [(40, 40), (40, 160), (150, 90), (230, 230)]
R_PX = 13


def _raster(shape=(280, 280), half_disk=None):
    img = np.full(shape, 0.08, dtype="float32")
    yy, xx = np.ogrid[: shape[0], : shape[1]]
    for cy, cx in CENTRES:
        img[(yy - cy) ** 2 + (xx - cx) ** 2 <= R_PX**2] = 0.75
    if half_disk is not None:  # a disk that is only half vegetated
        cy, cx = half_disk
        disk = (yy - cy) ** 2 + (xx - cx) ** 2 <= R_PX**2
        img[disk & (xx < cx)] = 0.75
    return img


def _write_tif(path, img):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=img.shape[0],
        width=img.shape[1],
        count=1,
        dtype="float32",
        crs=UTM,
        transform=from_origin(X0, Y0, PX, PX),
        nodata=np.nan,
    ) as dst:
        dst.write(img, 1)
    return path


def _truth_gdf():
    geoms = [
        Point(X0 + (c + 0.5) * PX, Y0 - (r + 0.5) * PX).buffer(R_PX * PX, quad_segs=32)
        for r, c in CENTRES
    ]
    return gpd.GeoDataFrame({"ref_id": range(len(geoms))}, geometry=geoms, crs=UTM).to_crs(
        "EPSG:4326"
    )


def test_tiled_detection_matches_untiled_and_dedups():
    img = _raster()
    kw = dict(min_radius_m=300, max_radius_m=450, min_ndvi=0.45, min_vegetated_fraction=0.5)
    small_tiles = detect_circles_tiled(img, PX, tile_px=96, **kw)
    one_tile = detect_circles_tiled(img, PX, tile_px=4096, **kw)
    assert len(small_tiles) == len(one_tile) == len(CENTRES)


def test_detect_pivots_geotiff(tmp_path):
    tif = _write_tif(tmp_path / "ndvi.tif", _raster())
    gdf = detect_pivots_geotiff(tif, "az_la_paz", 2023)
    assert gdf.crs.to_epsg() == 4326
    assert list(gdf.columns) == [
        "pivot_id",
        "region",
        "year",
        "radius_m",
        "area_ha",
        "hough_score",
        "geometry",
    ]
    assert len(gdf) == len(CENTRES)
    assert gdf["area_ha"].between(40, 56).all()
    assert (gdf["region"] == "az_la_paz").all()


def test_low_vegetation_circle_dropped():
    img = _raster(half_disk=(150, 220))
    kw = dict(min_radius_m=300, max_radius_m=450, min_ndvi=0.45)
    kept = detect_circles_tiled(img, PX, min_vegetated_fraction=0.9, **kw)
    centres = {(round(c.row), round(c.col)) for c in kept}
    assert not any(abs(r - 150) <= 2 and abs(c - 220) <= 2 for r, c in centres)


def test_score_pivots_perfect_and_partial():
    truth = _truth_gdf()
    s = score_pivots(truth, truth, UTM)
    assert (s.tp, s.fp, s.fn, s.f1) == (4, 0, 0, 1.0)

    pred = truth.iloc[:3].copy()
    shifted = truth.to_crs(UTM).geometry.iloc[3].centroid.buffer(100)  # IoU < 0.5
    pred = gpd.GeoDataFrame(geometry=[*pred.to_crs(UTM).geometry, shifted], crs=UTM)
    s = score_pivots(pred, truth, UTM)
    assert (s.tp, s.fp, s.fn) == (3, 1, 1)
    assert s.f1 == pytest.approx(0.75)


def test_cli_detect_and_score(tmp_path):
    tif = _write_tif(tmp_path / "ndvi.tif", _raster())
    fields = tmp_path / "fields.parquet"
    ref = tmp_path / "ref.parquet"
    _truth_gdf().to_parquet(ref)
    runner = CliRunner()
    r1 = runner.invoke(app, ["detect-pivots", str(tif), "az_la_paz", "2023", "--out", str(fields)])
    assert r1.exit_code == 0, r1.output
    r2 = runner.invoke(
        app,
        [
            "score-pivots",
            "az_la_paz",
            "2023",
            "--pred",
            str(fields),
            "--ref",
            str(ref),
            "--out",
            str(tmp_path / "score.json"),
        ],
    )
    assert r2.exit_code == 0, r2.output
    assert '"f1": 1.0' in r2.output


def test_rectangles_and_blocks_give_no_false_circles():
    """Rectangular fields and a large vegetated block must not yield circles (La Paz FP mode)."""
    img = _raster(shape=(400, 400))
    img[300:390, 10:200] = 0.75  # large block: small circles fit everywhere inside it
    for r0, c0 in [(20, 300), (80, 300), (140, 300)]:  # 600 m x 900 m rectangles
        img[r0 : r0 + 20, c0 : c0 + 30] = 0.75
    circles = detect_circles_tiled(
        img,
        PX,
        min_radius_m=150,
        max_radius_m=900,
        min_ndvi=0.45,
        min_vegetated_fraction=0.5,
        tile_px=400,
    )
    centres = sorted((round(c.row), round(c.col)) for c in circles)
    assert len(circles) == len(CENTRES), centres


def test_tune_detector_ranks_by_f1(tmp_path):
    from dfwl.pivots.pipeline import tune_detector

    tif = _write_tif(tmp_path / "ndvi.tif", _raster())
    grid = {"threshold": [0.35, 0.95], "min_radius_m": [150]}
    df = tune_detector(tif, "az_la_paz", 2023, _truth_gdf(), grid, tile_px=280)
    assert len(df) == 2
    assert df.loc[0, "threshold"] == 0.35 and df.loc[0, "f1"] == 1.0
    assert df["f1"].is_monotonic_decreasing


def test_precision_against_all_fields_tolerates_square_reference():
    from shapely.geometry import box

    truth = _truth_gdf().to_crs(UTM)
    squares = gpd.GeoDataFrame(geometry=[box(*g.bounds) for g in truth.geometry], crs=UTM).to_crs(
        "EPSG:4326"
    )
    res = score_pivots(_truth_gdf(), _truth_gdf().iloc[:2], UTM, 0.5, ref_all=squares)
    assert res.precision_all_fields == 1.0  # circle vs its bounding square: IoU 0.785
    assert res.recall == 1.0 and res.f1_mixed == 1.0
    assert res.precision == 0.5  # strict precision vs the 2 circular refs only


def test_component_detector_finds_disks_not_rectangles():
    from dfwl.pivots.hough import detect_circles_components

    img = _raster(shape=(400, 400))
    img[300:390, 10:200] = 0.75
    for r0, c0 in [(20, 300), (80, 300), (140, 300)]:
        img[r0 : r0 + 20, c0 : c0 + 30] = 0.75
    circles = detect_circles_components(
        img, PX, min_radius_m=150, max_radius_m=900, min_ndvi=0.45, min_circularity=0.8
    )
    got = sorted((round(c.row), round(c.col)) for c in circles)
    assert got == sorted(CENTRES)
    assert all(abs(c.radius_px - R_PX) < 1.0 for c in circles)

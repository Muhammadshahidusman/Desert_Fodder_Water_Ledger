import geopandas as gpd
from shapely.geometry import Point

from dfwl.pivots.summary import pivot_summary

UTM = 32637
X0, Y0 = 500_000.0, 3_300_000.0


def _p(dx, r=400):
    return Point(X0 + dx, Y0).buffer(r, quad_segs=32)


def test_counts_area_and_turnover():
    # 2020: pivots A, B. 2021: A (shifted 50 m), C (new). B is lost.
    gdf = gpd.GeoDataFrame(
        {"region": ["sa"] * 4, "year": [2020, 2020, 2021, 2021]},
        geometry=[_p(0), _p(2000), _p(50), _p(5000)],
        crs=f"EPSG:{UTM}",
    ).to_crs("EPSG:4326")
    out = pivot_summary(gdf, {"sa": UTM}).set_index("year")
    assert out.loc[2020, "n_pivots"] == 2
    assert abs(out.loc[2020, "area_ha"] - 2 * 50.26) < 0.5
    assert out.loc[2021, ["n_kept", "n_new", "n_lost"]].tolist() == [1, 1, 1]
    assert out.loc[2020, "n_kept"] is None or str(out.loc[2020, "n_kept"]) == "<NA>"

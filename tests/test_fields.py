import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from dfwl.fields import chunks, csb_fields, stratified_sample


def _csb(n_alf=20, n_other=200):
    x0, y0 = 700_000.0, 3_740_000.0
    geoms, codes = [], []
    for i in range(n_alf + n_other):
        geoms.append(Point(x0 + (i % 30) * 1500, y0 + (i // 30) * 1500).buffer(400))
        codes.append(36 if i < n_alf else 24)
    g = gpd.GeoDataFrame(
        {"csbid": [f"c{i}" for i in range(len(geoms))], "cdl2025": codes},
        geometry=geoms,
        crs="EPSG:32612",
    )
    return g.to_crs("EPSG:4326")


def test_stratified_sample_keeps_rare_class():
    df = pd.DataFrame({"c": ["a"] * 10 + ["b"] * 990})
    out = stratified_sample(df, "c", 100, seed=1)
    assert len(out) == 100
    assert (out["c"] == "a").sum() == 10


def test_csb_fields_schema(monkeypatch):
    from dfwl import fields

    cfg = fields.settings()
    monkeypatch.setitem(cfg["features"], "max_fields_per_aoi", 50)
    out = csb_fields("az_la_paz", _csb())
    assert len(out) == 50
    assert list(out.columns) == ["field_id", "region", "x_m", "y_m", "area_ha", "geometry"]
    assert out.crs.to_epsg() == 4326
    assert out["area_ha"].between(45, 55).all()
    assert out["field_id"].str.startswith("c").all()
    assert len(chunks(out, 20)) == 3

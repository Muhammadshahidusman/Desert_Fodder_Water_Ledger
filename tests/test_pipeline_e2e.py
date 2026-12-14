"""End-to-end run of the local (post-export) pipeline on synthetic exported tables."""

import numpy as np
import pandas as pd
from typer.testing import CliRunner

from dfwl import cli, tables
from dfwl.et.pipeline import MONTHS
from tests.synthetic import field_year_table

US = ("az_la_paz", "az_maricopa", "ca_imperial")
SA = ("sa_al_jawf",)


def _et_rows(fy: pd.DataFrame, us: bool, rng) -> pd.DataFrame:
    rows = []
    for _, r in fy.iterrows():
        row = {"field_id": r["field_id"], "region": r["region"], "year": r["year"]}
        green = 0.7 if r["true_class"] == "perennial_fodder" else 0.25
        for k, m in enumerate(MONTHS):
            ndvi = green + rng.normal(0, 0.03)
            row[f"ndvi_{m}"] = ndvi
            if us:
                eto = 90 + 160 * np.sin(np.pi * k / 11)
                row[f"eto_{m}"] = eto
                row[f"et_{m}"] = max(0.0, 1.2 * ndvi - 0.05) * eto
        rows.append(row)
    return pd.DataFrame(rows)


def _era5(year: int) -> pd.DataFrame:
    d = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    s = np.sin(np.pi * (d.dayofyear.to_numpy() - 15) / 365)
    return pd.DataFrame(
        {
            "date": d.strftime("%Y-%m-%d"),
            "temperature_2m_max": 273.15 + 18 + 24 * s,
            "temperature_2m_min": 273.15 + 3 + 22 * s,
            "dewpoint_temperature_2m": 273.15 + 1.0,
            "surface_net_solar_radiation_sum": (10 + 14 * s) * 1e6,
            "surface_net_thermal_radiation_sum": -6e6,
            "u_component_of_wind_10m": 3.0,
            "v_component_of_wind_10m": 1.0,
            "elevation_m": 650.0,
        }
    )


def test_local_pipeline_end_to_end(tmp_path, monkeypatch):
    rng = np.random.default_rng(3)
    raw = tmp_path / "tables"
    raw.mkdir()
    us = field_year_table(n_fields=25, years=(2021, 2022, 2023, 2024), regions=US, seed=1)
    sa = field_year_table(n_fields=20, years=(2023, 2024, 2025, 2026), regions=SA, seed=2)
    sa = sa.drop(columns=["cdl_code", "cdl_fraction"])
    sa.loc[sa["year"] == 2026, [f"A{i:02d}" for i in range(64)]] = np.nan  # no AlphaEarth yet
    for (region, year), g in us.groupby(["region", "year"]):
        g.drop(columns=["true_class"]).to_csv(raw / f"fy_{region}_{year}_c0.csv", index=False)
        _et_rows(g, True, rng).to_csv(raw / f"et_{region}_{year}_c0.csv", index=False)
    for (region, year), g in sa.groupby(["region", "year"]):
        g.drop(columns=["true_class"]).to_csv(raw / f"fy_{region}_{year}_c0.csv", index=False)
        _et_rows(g, False, rng).to_csv(raw / f"et_{region}_{year}_c0.csv", index=False)
        _era5(year).to_csv(raw / f"era5_{region}_{year}.csv", index=False)

    out = tmp_path / "outputs"
    monkeypatch.setattr(tables, "TABLE_DIR", raw)
    monkeypatch.setattr(cli, "TABLES", out / "tables")
    monkeypatch.setattr(cli, "MODEL_DIR", out / "models")
    runner = CliRunner()
    for args in (
        ["train-classifier"],
        ["predict", *SA],
        ["fit-et"],
        ["apply-et", *SA],
        ["build-ledger"],
        ["report-us"],
    ):
        r = runner.invoke(cli.app, args)
        assert r.exit_code == 0, (args, r.output, r.exception)

    bench = pd.read_csv(out / "tables" / "crop_benchmark.csv")
    assert {"spatial_cv", "temporal_holdout", "spatial_holdout"} <= set(bench["evaluation"])
    pred = pd.read_parquet(out / "tables" / "crop_predictions.parquet")
    truth = sa.set_index(["field_id", "year"])["true_class"]
    acc = (
        pred.set_index(["field_id", "year"])["crop_class"]
        == truth.loc[pred.set_index(["field_id", "year"]).index]
    ).mean()
    assert acc > 0.9
    led = pd.read_parquet(out / "tables" / "regional_ledger.parquet")
    assert set(led["year"]) == {2023, 2024, 2025, 2026}
    per = led[led["crop_class"] == "perennial_fodder"]["m3_per_ha"]
    sea = led[led["crop_class"] == "seasonal_crop"]["m3_per_ha"]
    assert per.mean() > sea.mean()
    assert set(pred.loc[pred["year"] == 2026, "model_set"]) <= {"A_fallback", "A"}
    assert len(pred) == len(sa)  # no field-year dropped
    us_acc = pd.read_csv(out / "tables" / "accuracy_us.csv")
    assert "crop_macro_f1_spatial_cv" in set(us_acc["metric"])
    ban = pd.read_csv(out / "tables" / "ban_comparison.csv")
    assert (ban["n_post_years"] == 0).all()  # 2026 is pre-ban
    assert ban["preliminary"].all()
    grid = pd.read_parquet(out / "tables" / "grid_5km.parquet")
    assert grid["n_fields"].sum() == len(pred)

    # The app renders every tab from these outputs without an exception
    import importlib.util
    from pathlib import Path

    if importlib.util.find_spec("streamlit") is None:
        return
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("DFWL_TABLES", str(out / "tables"))
    app = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app), default_timeout=60).run()
    assert not at.exception, at.exception
    assert len(at.metric) == 4

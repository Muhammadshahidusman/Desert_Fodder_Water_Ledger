import numpy as np
import pandas as pd
import pytest

from dfwl.et.kc_model import KcModel
from dfwl.et.pipeline import MONTHS, annual_et, eto_monthly_from_era5, fit_and_score, to_long


def _et_table(n=30, slope=1.25, intercept=-0.05, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for region in ("az_la_paz", "az_maricopa", "ca_imperial"):
        for i in range(n):
            row = {"field_id": f"{region}_{i}", "region": region, "year": 2023, "area_ha": 50.0}
            base = rng.uniform(0.15, 0.8)
            for k, m in enumerate(MONTHS):
                ndvi = np.clip(base + rng.normal(0, 0.05), 0.05, 0.9)
                eto = 100 + 150 * np.sin(np.pi * k / 11)  # mm/month, summer peak
                row[f"ndvi_{m}"] = ndvi
                row[f"eto_{m}"] = eto
                row[f"et_{m}"] = np.clip(slope * ndvi + intercept, 0, 1.25) * eto
            rows.append(row)
    return pd.DataFrame(rows)


def test_to_long_shape():
    t = _et_table(n=2)
    long = to_long(t)
    assert len(long) == len(t) * 12
    assert {"ndvi", "eto_mm", "et_mm", "month"} <= set(long.columns)


def test_fit_and_score_recovers_kc():
    model, scores = fit_and_score(to_long(_et_table()))
    assert model.slope == pytest.approx(1.25, abs=0.02)
    assert set(scores["held_out_region"]) == {"az_la_paz", "az_maricopa", "ca_imperial"}
    ann = scores[scores["scale"] == "annual"]
    assert (ann["rmse_pct_of_mean"] < 2).all()


def test_eto_from_era5_summer_peak():
    dates = pd.date_range("2023-01-01", "2023-12-31", freq="D")
    doy = dates.dayofyear.to_numpy()
    season = np.sin(np.pi * (doy - 15) / 365)
    daily = pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "temperature_2m_max": 273.15 + 20 + 22 * season,
            "temperature_2m_min": 273.15 + 5 + 20 * season,
            "dewpoint_temperature_2m": 273.15 + 0.0 * season,
            "surface_net_solar_radiation_sum": (10 + 14 * season) * 1e6,
            "surface_net_thermal_radiation_sum": -6e6 * np.ones(len(dates)),
            "u_component_of_wind_10m": 3.0 * np.ones(len(dates)),
            "v_component_of_wind_10m": 1.0 * np.ones(len(dates)),
        }
    )
    eto = eto_monthly_from_era5(daily, elevation_m=600)
    assert len(eto) == 12
    assert eto.loc[7] > 2 * eto.loc[1]
    assert 1500 < eto.sum() < 3500  # hyper-arid annual ETo, mm


def test_annual_et_with_external_eto():
    t = _et_table(n=3).drop(columns=[f"eto_{m}" for m in MONTHS] + [f"et_{m}" for m in MONTHS])
    eto = pd.Series(200.0, index=range(1, 13))
    out = annual_et(t, KcModel(1.0, 0.0), eto_month=eto)
    expected = t[[f"ndvi_{m}" for m in MONTHS]].sum(axis=1).to_numpy() * 200
    assert np.allclose(out["et_mm_year"].to_numpy(), expected)


def test_net_of_rain_threshold():
    from dfwl.et.pipeline import net_of_rain

    t = pd.DataFrame({"et_mm_year": [1000.0, 50.0]})
    assert net_of_rain(t, 60)["et_mm_year"].tolist() == [1000.0, 50.0]
    assert net_of_rain(t, 150)["et_mm_year"].tolist() == [880.0, 0.0]


def test_heldout_annual_predictions_and_plot(tmp_path):
    from dfwl.et.plots import plot_et_heldout

    _, scores = fit_and_score(to_long(_et_table()))
    pred = scores.attrs["annual_pred"]
    assert {"region", "field_id", "year", "et_mm", "pred_mm"} <= set(pred.columns)
    assert len(pred) > 0
    out = plot_et_heldout(pred, tmp_path / "et.png")
    assert out.exists() and out.stat().st_size > 1000

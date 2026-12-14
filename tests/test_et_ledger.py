import numpy as np
import pandas as pd
import pytest

from dfwl.et.eto import eto_fao56
from dfwl.et.kc_model import fit_kc, regression_scores
from dfwl.ledger.water_ledger import field_volume_m3, regional_ledger, switch_scenario


def test_fao56_example_magnitude():
    # Hot arid summer day: ETo should be roughly 8 to 14 mm/day
    eto = eto_fao56(
        np.array(44.0), np.array(28.0), np.array(5.0), np.array(16.0), np.array(3.0), 600.0
    )
    assert 8 < float(eto) < 14


def test_kc_fit_recovers_line():
    rng = np.random.default_rng(0)
    ndvi = rng.uniform(0.1, 0.85, 500)
    eto = rng.uniform(3, 10, 500)
    et = (1.3 * ndvi - 0.05) * eto
    m = fit_kc(ndvi, eto, et)
    assert m.slope == pytest.approx(1.3, abs=0.01)
    s = regression_scores(et, m.predict_et(ndvi, eto))
    assert s["r2"] > 0.99


def test_volume_units():
    # 1500 mm over 50 ha at 100% efficiency = 750,000 m3
    v = field_volume_m3(pd.Series([1500.0]), pd.Series([50.0]), efficiency=1.0)
    assert v.iloc[0] == pytest.approx(750_000)


def test_ledger_and_scenario():
    fields = pd.DataFrame(
        {
            "region": ["sa_al_jawf"] * 3,
            "year": [2025] * 3,
            "crop_class": ["perennial_fodder", "perennial_fodder", "seasonal_crop"],
            "area_ha": [50.0, 50.0, 50.0],
            "et_mm_year": [2400.0, 2200.0, 700.0],
        }
    )
    led = regional_ledger(fields, efficiency=0.85)
    assert set(led["crop_class"]) == {"perennial_fodder", "seasonal_crop"}
    sc = switch_scenario(led)
    assert (sc["saved_mcm"] > 0).all()


def test_ban_comparison_and_sensitivity():
    from dfwl.ledger.water_ledger import ban_comparison, efficiency_sensitivity

    rows = []
    for year, area in [(2023, 100.0), (2024, 100.0), (2025, 100.0), (2026, 40.0)]:
        rows.append(
            {
                "region": "sa_hail",
                "year": year,
                "crop_class": "perennial_fodder",
                "area_ha": area,
                "et_mm_year": 2000.0,
            }
        )
    fields = pd.DataFrame(rows)
    led = regional_ledger(fields, efficiency=1.0)
    cmp_ = ban_comparison(led, [2023, 2024, 2025], 2026)
    r = cmp_.iloc[0]
    # 100 ha x 2000 mm = 2.0 MCM baseline; 40 ha -> 0.8 MCM after
    assert r["volume_mcm_baseline"] == pytest.approx(2.0)
    assert r["volume_mcm_post"] == pytest.approx(0.8)
    assert r["volume_mcm_change"] == pytest.approx(-1.2)
    assert bool(r["preliminary"]) is True
    sens = efficiency_sensitivity(fields, [0.75, 0.85, 0.9])
    v = sens[sens["year"] == 2023].set_index("efficiency")["volume_mcm"]
    assert v[0.75] > v[0.85] > v[0.9]


def test_grid_summary_aggregates():
    from dfwl.ledger.water_ledger import grid_summary

    f = pd.DataFrame(
        {
            "region": ["sa_al_jawf"] * 3,
            "year": [2025] * 3,
            "x_m": [500_100.0, 504_900.0, 512_000.0],
            "y_m": [3_300_100.0, 3_304_000.0, 3_300_100.0],
            "area_ha": [50.0, 40.0, 30.0],
            "crop_class": ["perennial_fodder", "seasonal_crop", "perennial_fodder"],
            "volume_m3": [1e6, 3e5, 6e5],
        }
    )
    g = grid_summary(f, {"sa_al_jawf": 32637}, cell_km=5)
    assert len(g) == 2
    first = g.sort_values("lon").iloc[0]
    assert first["n_fields"] == 2
    assert first["perennial_area_ha"] == pytest.approx(50.0)
    assert 29 < first["lat"] < 31 and 38 < first["lon"] < 40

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

import numpy as np
import pandas as pd

from dfwl.crops.phenology import is_perennial_rule, phenology_features, regularise


def _series(values):
    idx = pd.date_range("2023-10-01", periods=len(values), freq="8D")
    return pd.Series(values, index=idx)


def test_alfalfa_sawtooth_is_perennial():
    t = np.arange(46)  # one year at 8 days
    saw = 0.55 + 0.25 * ((t % 6) / 5.0)  # 7 to 8 cut cycles a year, always green
    f = phenology_features(_series(saw))
    assert f["green_fraction"] > 0.9
    assert f["n_peaks_per_year"] >= 6
    assert is_perennial_rule(f)


def test_winter_wheat_is_seasonal():
    t = np.arange(46)
    wheat = 0.12 + 0.65 * np.exp(-((t - 20) ** 2) / 30)
    f = phenology_features(_series(wheat))
    assert f["n_peaks_per_year"] <= 2
    assert not is_perennial_rule(f)


def test_regularise_grid():
    dates = pd.to_datetime(["2024-01-01", "2024-01-05", "2024-01-20"])
    s = regularise(dates, np.array([0.2, 0.3, 0.5]), freq="8D")
    assert s.notna().all()

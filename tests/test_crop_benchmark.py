import numpy as np
import pandas as pd

from dfwl.crops.benchmark import rule_predict, run_benchmark
from dfwl.crops.features import feature_sets, ndvi_columns
from dfwl.crops.labels import label_field_years
from dfwl.crops.phenology import harmonic_coefficients
from tests.synthetic import field_year_table


def test_harmonics_recover_known_signal():
    t = np.arange(37) * 10 / 365.25
    v = 0.4 + 0.2 * np.cos(2 * np.pi * t) + 0.05 * np.sin(2 * np.pi * 3 * t)
    h = harmonic_coefficients(v, t, 3)
    assert abs(h["h_constant"] - 0.4) < 0.01
    assert abs(h["h_amp1"] - 0.2) < 0.01
    assert abs(h["h_amp3"] - 0.05) < 0.01


def test_feature_sets_shapes():
    df = field_year_table(n_fields=5)
    sets = feature_sets(df)
    assert set(sets) == {"A", "B", "C"}
    assert len(ndvi_columns(df)) == 37
    assert sets["B"].shape[1] == 64
    assert sets["C"].shape[1] == sets["A"].shape[1] + 64
    assert {"green_fraction", "n_peaks_per_year", "h_amp3"} <= set(sets["A"].columns)


def test_rule_baseline_on_synthetic():
    df = field_year_table(n_fields=10)
    a = feature_sets(df)["A"]
    pred = rule_predict(a)
    acc = (pred == df["true_class"]).mean()
    assert acc > 0.9


def test_benchmark_runs_all_evaluations():
    df = field_year_table(n_fields=40)
    sets = feature_sets(df)
    ndvi_max = df[ndvi_columns(df)].max(axis=1)
    labels = label_field_years(df["cdl_code"], df["cdl_fraction"], ndvi_max)
    res = run_benchmark(df, sets, labels)
    assert set(res["evaluation"]) == {"spatial_cv", "temporal_holdout", "spatial_holdout"}
    assert set(res["feature_set"]) == {"A", "B", "C", "rule"}
    ml = res[res["feature_set"] != "rule"]
    assert (ml["macro_f1"] > 0.9).all(), res
    cv = res[(res["evaluation"] == "spatial_cv") & (res["feature_set"] == "A")].iloc[0]
    assert cv["n_perennial_fodder"] + cv["n_seasonal_crop"] + cv["n_fallow"] == cv["n_test"]
    assert isinstance(res, pd.DataFrame)

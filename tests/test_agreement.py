import numpy as np
import pandas as pd
import pytest

from dfwl.validation.agreement import (
    LIMITATION,
    agreement_table,
    optical_sar_agreement,
    sar_cut_events,
    worldcereal_consistency,
)


def test_sar_cut_events_counts_drops():
    # four 3 dB drops, NaN gaps ignored
    vh = np.array([-14, -17, -14, np.nan, -17, -14, -17, -14, -17.0])
    assert sar_cut_events(vh, 2.0) == 4
    assert sar_cut_events(np.array([-15.0, -15.5, -16.0]), 2.0) == 0


def test_optical_sar_agreement():
    opt = pd.Series(["perennial_fodder"] * 5 + ["seasonal_crop"] * 5)
    sar = pd.Series([True] * 4 + [False] + [False] * 5)
    r = optical_sar_agreement(opt, sar)
    assert r["agreement"] == pytest.approx(0.9)
    assert r["n_both_perennial"] == 4
    assert 0.7 < r["kappa"] <= 1


def test_worldcereal_consistency():
    opt = pd.Series(["seasonal_crop", "seasonal_crop", "perennial_fodder", "fallow"])
    share = pd.Series([0.9, 0.8, 0.7, 0.1])
    r = worldcereal_consistency(opt, share)
    assert r["n_worldcereal_winter_fields"] == 3
    assert r["share_not_perennial"] == pytest.approx(2 / 3)


def test_agreement_table_has_limitation():
    preds = pd.DataFrame(
        {
            "field_id": ["a", "b"],
            "year": [2021, 2021],
            "crop_class": ["perennial_fodder", "seasonal_crop"],
        }
    )
    sawtooth = {f"vh_{k:02d}": (-14.0 if k % 2 else -17.0) for k in range(10)}
    flat = {f"vh_{k:02d}": -15.0 for k in range(10)}
    table = pd.DataFrame(
        [
            {"field_id": "a", "year": 2021, "wc_wintercereals": 0.0, **sawtooth},
            {"field_id": "b", "year": 2021, "wc_wintercereals": 0.9, **flat},
        ]
    )
    out = agreement_table("sa_hail", preds, table, ftw_score={"f1": 0.8})
    assert set(out["check"]) == {
        "optical_vs_sentinel1",
        "worldcereal_2021_winter_cereals",
        "pivots_vs_ftw",
    }
    assert (out["limitation"] == LIMITATION).all()
    sar = out[out["check"] == "optical_vs_sentinel1"].iloc[0]
    assert sar["agreement"] == 1.0


def test_linear_trend_per_year():
    from dfwl.validation.agreement import linear_trend_per_year

    dates = pd.Series(pd.date_range("2010-01-01", periods=60, freq="MS"))
    years = (dates - dates.min()).dt.days / 365.25
    vals = 5.0 - 1.5 * years
    assert linear_trend_per_year(dates, vals) == pytest.approx(-1.5, abs=1e-6)


def test_literature_count_uses_one_year():
    preds = pd.DataFrame(
        {
            "field_id": ["a_2017_1", "a_2017_2", "a_2018_1"],
            "year": [2017, 2017, 2018],
            "crop_class": ["seasonal_crop"] * 3,
        }
    )
    table = preds[["field_id", "year"]]
    out = agreement_table("sa_al_jawf", preds, table)
    row = out[out["check"] == "al_jawf_count_vs_lopez_valencia_2020"].iloc[0]
    assert row["n_mapped"] == 2 and row["mapped_year"] == 2017

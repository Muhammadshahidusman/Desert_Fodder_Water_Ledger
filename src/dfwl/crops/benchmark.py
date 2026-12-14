"""Week 3 benchmark: feature sets A, B, C and a rule baseline (TRD 4.3). No `ee`.

Evaluations:
* spatial_cv: GroupKFold on 20 km blocks, training regions, training years.
* temporal_holdout: train on training years, test on the test year(s), training regions.
* spatial_holdout: train on training regions and years, test on the hold-out region
  (role `spatial_holdout` in aois.yaml), all years.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from dfwl.config import aois, settings
from dfwl.crops.classify import CLASSES, cross_validate, fit_final, spatial_blocks
from dfwl.crops.labels import PERENNIAL, SEASONAL


def _roles() -> tuple[set[str], set[str]]:
    train = {r["id"] for r in aois()["training"] if r["role"] == "train"}
    hold = {r["id"] for r in aois()["training"] if r["role"] == "spatial_holdout"}
    return train, hold


def rule_predict(a: pd.DataFrame) -> pd.Series:
    """Transparent baseline from feature set A: perennial / fallow / seasonal."""
    cfg = settings()
    rb = cfg["crops"]["rule_baseline"]
    out = pd.Series(SEASONAL, index=a.index, dtype=object)
    out[a["ndvi_max"] < cfg["crops"]["fallow_max_ndvi"]] = "fallow"
    per = (a["green_fraction"] >= rb["green_fraction"]) & (
        a["n_peaks_per_year"] >= rb["n_peaks_per_year"]
    )
    out[per] = PERENNIAL
    return out


def _counts(y: pd.Series) -> dict[str, int]:
    return {f"n_{c}": int((y == c).sum()) for c in CLASSES}


def _row(name: str, evaluation: str, y_tr: pd.Series, y_te: pd.Series, pred) -> dict:
    return {
        "feature_set": name,
        "evaluation": evaluation,
        "n_train": len(y_tr),
        "n_test": len(y_te),
        "macro_f1": float(f1_score(y_te, pred, average="macro", labels=CLASSES)),
        "macro_f1_std": np.nan,
        **_counts(y_te),
    }


def run_benchmark(
    table: pd.DataFrame, sets: dict[str, pd.DataFrame], labels: pd.Series
) -> pd.DataFrame:
    """Return one row per (feature set or rule, evaluation) with macro F1 and counts."""
    train_regions, hold_regions = _roles()
    train_years = set(settings()["years"]["train"])
    test_years = set(settings()["years"]["test"])

    ok = labels.isin(CLASSES)
    for X in sets.values():
        ok &= X.notna().all(axis=1)
    reg, yr = table["region"], table["year"]
    m_train = ok & reg.isin(train_regions) & yr.isin(train_years)
    m_temporal = ok & reg.isin(train_regions) & yr.isin(test_years)
    m_spatial = ok & reg.isin(hold_regions)
    rows: list[dict] = []

    # Spatial block CV on the training set
    if m_train.sum() > 0:
        xy = table.loc[m_train, ["x_m", "y_m"]].rename(columns={"x_m": "x", "y_m": "y"})
        groups = spatial_blocks(xy, region=reg[m_train])
        y_tr = labels[m_train].astype(str)
        for name, X in sets.items():
            if len(np.unique(groups)) < 2:
                break
            cv = cross_validate(X[m_train], y_tr, groups)
            rows.append(
                {
                    "feature_set": name,
                    "evaluation": "spatial_cv",
                    "n_train": int(m_train.sum()),
                    "n_test": int(m_train.sum()),
                    "macro_f1": cv.macro_f1_mean,
                    "macro_f1_std": cv.macro_f1_std,
                    **_counts(y_tr),
                }
            )
        a = sets["A"][m_train]
        rows.append(_row("rule", "spatial_cv", y_tr, y_tr, rule_predict(a)))

    # Hold-outs: train once on the full training set
    for evaluation, m_test in (("temporal_holdout", m_temporal), ("spatial_holdout", m_spatial)):
        if m_train.sum() == 0 or m_test.sum() == 0:
            continue
        y_tr = labels[m_train].astype(str)
        y_te = labels[m_test].astype(str)
        for name, X in sets.items():
            model = fit_final(X[m_train], y_tr)
            rows.append(_row(name, evaluation, y_tr, y_te, model.predict(X[m_test])))
        rows.append(_row("rule", evaluation, y_tr, y_te, rule_predict(sets["A"][m_test])))
    return pd.DataFrame(rows)

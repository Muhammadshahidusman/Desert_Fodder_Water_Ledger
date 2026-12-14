"""Train and evaluate crop classifiers with spatially blocked cross validation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import GroupKFold

from dfwl.config import settings

CLASSES = ["perennial_fodder", "seasonal_crop", "fallow"]


@dataclass
class CVResult:
    macro_f1_mean: float
    macro_f1_std: float
    fold_scores: list[float]
    report: str


def spatial_blocks(
    gdf_xy: pd.DataFrame, block_km: float | None = None, region: pd.Series | None = None
) -> np.ndarray:
    """Group id per sample from a square grid on projected x/y (metres).

    Pass `region` when rows come from different UTM zones, so blocks from two zones
    never share an id.
    """
    if block_km is None:
        block_km = float(settings()["crops"]["cv"]["block_km"])
    bx = np.floor(gdf_xy["x"].to_numpy() / (block_km * 1000)).astype(np.int64)
    by = np.floor(gdf_xy["y"].to_numpy() / (block_km * 1000)).astype(np.int64)
    ids = bx * 100_000 + by
    if region is not None:
        codes = pd.factorize(region.to_numpy())[0].astype(np.int64)
        ids = codes * 10_000_000_000 + ids
    return ids


def _model(seed: int | None = None) -> LGBMClassifier:
    cfg = settings()
    lg = cfg["crops"]["lightgbm"]
    return LGBMClassifier(
        n_estimators=int(lg["n_estimators"]),
        learning_rate=float(lg["learning_rate"]),
        random_state=int(cfg["random_seed"] if seed is None else seed),
        verbose=-1,
    )


def cross_validate(
    X: pd.DataFrame,
    y: pd.Series,
    groups: np.ndarray,
    n_splits: int | None = None,
    seed: int | None = None,
) -> CVResult:
    """GroupKFold on spatial blocks so no block sits in train and test together."""
    if n_splits is None:
        n_splits = int(settings()["crops"]["cv"]["n_splits"])
    n_splits = min(n_splits, len(np.unique(groups)))
    scores: list[float] = []
    preds = pd.Series(index=y.index, dtype=object)
    for tr, te in GroupKFold(n_splits=n_splits).split(X, y, groups):
        model = _model(seed)
        model.fit(X.iloc[tr], y.iloc[tr])
        p = model.predict(X.iloc[te])
        preds.iloc[te] = p
        scores.append(f1_score(y.iloc[te], p, average="macro"))
    return CVResult(
        macro_f1_mean=float(np.mean(scores)),
        macro_f1_std=float(np.std(scores)),
        fold_scores=scores,
        report=classification_report(y, preds.astype(str), zero_division=0),
    )


def fit_final(X: pd.DataFrame, y: pd.Series, seed: int | None = None) -> LGBMClassifier:
    model = _model(seed)
    model.fit(X, y)
    return model

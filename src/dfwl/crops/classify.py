"""Train and evaluate crop classifiers with spatially blocked cross validation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import GroupKFold

CLASSES = ["perennial_fodder", "seasonal_crop", "fallow"]


@dataclass
class CVResult:
    macro_f1_mean: float
    macro_f1_std: float
    fold_scores: list[float]
    report: str


def spatial_blocks(gdf_xy: pd.DataFrame, block_km: float = 20.0) -> np.ndarray:
    """Group id per sample from a square grid on projected x/y (metres)."""
    bx = np.floor(gdf_xy["x"].to_numpy() / (block_km * 1000)).astype(int)
    by = np.floor(gdf_xy["y"].to_numpy() / (block_km * 1000)).astype(int)
    return bx * 100_000 + by


def cross_validate(
    X: pd.DataFrame, y: pd.Series, groups: np.ndarray, n_splits: int = 5, seed: int = 42
) -> CVResult:
    """GroupKFold on spatial blocks so no block sits in train and test together."""
    scores: list[float] = []
    preds = pd.Series(index=y.index, dtype=object)
    for tr, te in GroupKFold(n_splits=n_splits).split(X, y, groups):
        model = LGBMClassifier(n_estimators=400, learning_rate=0.05, random_state=seed, verbose=-1)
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


def fit_final(X: pd.DataFrame, y: pd.Series, seed: int = 42) -> LGBMClassifier:
    model = LGBMClassifier(n_estimators=400, learning_rate=0.05, random_state=seed, verbose=-1)
    model.fit(X, y)
    return model

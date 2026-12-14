"""NDVI-based crop coefficient model: ETa = Kc(NDVI) * ETo.

Calibrated against OpenET monthly ensemble ET in Arizona, then applied in Saudi
Arabia where no field ET ground truth exists. Kept deliberately simple and
physically interpretable; the embedding-based regressor is the challenger.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class KcModel:
    slope: float
    intercept: float
    kc_max: float = 1.25

    def kc(self, ndvi: np.ndarray) -> np.ndarray:
        return np.clip(self.slope * ndvi + self.intercept, 0.0, self.kc_max)

    def predict_et(self, ndvi: np.ndarray, eto: np.ndarray) -> np.ndarray:
        return self.kc(ndvi) * eto


def fit_kc(ndvi: np.ndarray, eto: np.ndarray, et_obs: np.ndarray) -> KcModel:
    """Least squares on Kc_obs = ET_obs / ETo against NDVI (rows with ETo > 0.5 mm)."""
    ndvi, eto, et_obs = map(np.asarray, (ndvi, eto, et_obs))
    ok = np.isfinite(ndvi) & np.isfinite(eto) & np.isfinite(et_obs) & (eto > 0.5)
    kc_obs = et_obs[ok] / eto[ok]
    slope, intercept = np.polyfit(ndvi[ok], kc_obs, 1)
    return KcModel(float(slope), float(intercept))


def regression_scores(obs: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    obs, pred = np.asarray(obs, float), np.asarray(pred, float)
    ok = np.isfinite(obs) & np.isfinite(pred)
    o, p = obs[ok], pred[ok]
    resid = p - o
    ss_res = float(np.sum(resid**2))
    ss_tot = float(np.sum((o - o.mean()) ** 2))
    return {
        "n": int(ok.sum()),
        "rmse": float(np.sqrt(np.mean(resid**2))),
        "bias": float(np.mean(resid)),
        "mae": float(np.mean(np.abs(resid))),
        "r2": 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan"),
    }

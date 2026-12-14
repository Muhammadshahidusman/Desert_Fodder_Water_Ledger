"""Field-level phenology features from an NDVI time series (numpy, offline).

Alfalfa signature: NDVI stays green most of the year and shows a saw-tooth of
repeated harvest cuts (about 6 to 9 cuts per year in Arizona). Winter wheat or
seasonal fodder shows one or two broad peaks and a long fallow period.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import find_peaks


def regularise(dates: pd.DatetimeIndex, values: np.ndarray, freq: str = "8D") -> pd.Series:
    """Resample irregular observations to a regular grid with linear interpolation."""
    s = pd.Series(values, index=pd.DatetimeIndex(dates)).sort_index().dropna()
    s = s[~s.index.duplicated()]
    grid = pd.date_range(s.index.min(), s.index.max(), freq=freq)
    return s.reindex(s.index.union(grid)).interpolate("time").reindex(grid)


def phenology_features(
    series: pd.Series,
    *,
    green_threshold: float = 0.4,
    peak_prominence: float = 0.12,
    min_cut_spacing_days: int = 20,
) -> dict[str, float]:
    """Return interpretable features for one field-year series on a regular grid."""
    v = series.to_numpy(dtype="float64")
    if v.size < 4:
        raise ValueError("Need at least 4 observations")
    step_days = float((series.index[1] - series.index[0]).days) or 8.0
    distance = max(1, round(min_cut_spacing_days / step_days))
    peaks, _ = find_peaks(v, prominence=peak_prominence, distance=distance)
    years = max((series.index[-1] - series.index[0]).days / 365.25, 1e-6)
    return {
        "ndvi_mean": float(np.nanmean(v)),
        "ndvi_max": float(np.nanmax(v)),
        "ndvi_min": float(np.nanmin(v)),
        "ndvi_amplitude": float(np.nanmax(v) - np.nanmin(v)),
        "green_fraction": float(np.mean(v >= green_threshold)),
        "n_peaks_per_year": float(len(peaks) / years),
        "ndvi_std_diff": float(np.nanstd(np.diff(v))),
    }


def is_perennial_rule(features: dict[str, float]) -> bool:
    """Transparent rule baseline to compare against ML models."""
    return features["green_fraction"] >= 0.7 and features["n_peaks_per_year"] >= 4

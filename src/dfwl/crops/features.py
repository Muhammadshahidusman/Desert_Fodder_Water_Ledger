"""Per field-year feature sets for crop classification (TRD 4.3). No `ee` imports.

Input is the field-year table written by `dfwl.gee.features` (one row per field and
agricultural year, October to September, labelled by the year it ends):

    field_id, region, year, x_m, y_m, area_ha,
    [cdl_code, cdl_fraction]            (US only)
    ndvi_00 .. ndvi_NN                  (median NDVI per composite window, NaN if none)
    A00 .. A63                          (AlphaEarth annual embedding, field mean)

Feature set A: phenology metrics + harmonic coefficients from the NDVI series.
Feature set B: AlphaEarth embedding means.
Feature set C: A + B.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from dfwl.config import settings
from dfwl.crops.phenology import harmonic_coefficients, phenology_features

_NDVI_RE = re.compile(r"^ndvi_(\d+)$")
_EMB_RE = re.compile(r"^A\d{2}$")


def ndvi_columns(df: pd.DataFrame) -> list[str]:
    cols = [c for c in df.columns if _NDVI_RE.match(c)]
    return sorted(cols, key=lambda c: int(_NDVI_RE.match(c).group(1)))  # type: ignore[union-attr]


def embedding_columns(df: pd.DataFrame) -> list[str]:
    return sorted(c for c in df.columns if _EMB_RE.match(c))


def _series(row: np.ndarray, year: int, step_days: int, start_month: int) -> pd.Series:
    start = pd.Timestamp(year=year - 1 if start_month > 1 else year, month=start_month, day=1)
    idx = start + pd.to_timedelta(np.arange(row.size) * step_days, unit="D")
    s = pd.Series(row.astype("float64"), index=idx)
    return s.interpolate(limit_direction="both")


def phenology_table(df: pd.DataFrame) -> pd.DataFrame:
    """Feature set A for every row: phenology metrics plus harmonic coefficients."""
    cfg = settings()
    step = int(cfg["crops"]["composite_days"])
    start_month = int(cfg["seasons"]["start_month"])
    n_h = int(cfg["crops"]["n_harmonics"])
    cols = ndvi_columns(df)
    if not cols:
        raise KeyError("No ndvi_NN columns in the field-year table")
    values = df[cols].to_numpy(dtype="float64")
    t_years = np.arange(len(cols)) * step / 365.25
    rows = []
    for v, year in zip(values, df["year"].to_numpy(), strict=True):
        if np.isfinite(v).sum() < 4:
            rows.append({})
            continue
        s = _series(v, int(year), step, start_month)
        feats = phenology_features(s)
        feats.update(harmonic_coefficients(v, t_years, n_h))
        feats["n_obs"] = float(np.isfinite(v).sum())
        rows.append(feats)
    return pd.DataFrame(rows, index=df.index)


def feature_sets(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Return {'A': phenology, 'B': embeddings, 'C': both} aligned with df."""
    a = phenology_table(df)
    emb = embedding_columns(df)
    b = df[emb].astype("float64") if emb else pd.DataFrame(index=df.index)
    sets = {"A": a}
    if emb:
        sets["B"] = b
        sets["C"] = pd.concat([a, b], axis=1)
    return sets

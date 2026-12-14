"""Synthetic field-year tables shaped like the Earth Engine export (for tests only)."""

from __future__ import annotations

import numpy as np
import pandas as pd

N_WINDOWS = 37  # 10-day composites over one agricultural year
CDL = {"perennial_fodder": 36, "seasonal_crop": 24, "fallow": 61}


def ndvi_curve(cls: str, rng: np.random.Generator) -> np.ndarray:
    t = np.arange(N_WINDOWS)
    if cls == "perennial_fodder":  # cut every ~30 days, always green
        v = 0.5 + 0.3 * ((t + rng.integers(0, 3)) % 3) / 2.0
    elif cls == "seasonal_crop":  # one winter peak
        v = 0.12 + 0.65 * np.exp(-((t - rng.uniform(14, 20)) ** 2) / 12)
    else:
        v = np.full(N_WINDOWS, 0.12)
    v = v + rng.normal(0, 0.02, N_WINDOWS)
    v[rng.random(N_WINDOWS) < 0.15] = np.nan  # cloud gaps
    return v


def field_year_table(
    n_fields: int = 60,
    years=(2019, 2020, 2021, 2022, 2023, 2024),
    regions=("az_la_paz", "az_maricopa", "ca_imperial"),
    seed: int = 0,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    classes = list(CDL)
    centroids = {c: rng.normal(0, 1, 64) for c in classes}
    rows = []
    fid = 0
    for region in regions:
        for _ in range(n_fields):
            fid += 1
            x, y = rng.uniform(0, 120_000), rng.uniform(0, 120_000)
            area = rng.uniform(20, 60)
            for year in years:
                cls = classes[rng.integers(0, 3)]
                row = {
                    "field_id": f"f{fid}",
                    "region": region,
                    "year": year,
                    "x_m": x,
                    "y_m": y,
                    "area_ha": area,
                    "cdl_code": CDL[cls],
                    "cdl_fraction": rng.uniform(0.75, 1.0),
                    "true_class": cls,
                }
                for k, v in enumerate(ndvi_curve(cls, rng)):
                    row[f"ndvi_{k:02d}"] = v
                emb = centroids[cls] + rng.normal(0, 0.8, 64)
                for k in range(64):
                    row[f"A{k:02d}"] = emb[k]
                rows.append(row)
    return pd.DataFrame(rows)

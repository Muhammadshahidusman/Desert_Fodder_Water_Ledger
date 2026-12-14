"""Good-practice area estimation (Olofsson et al., 2014, Remote Sens. Environ. 148).

Given a confusion matrix of sample counts (rows = map class, cols = reference
class) and mapped area per class, return area-weighted accuracies and
error-adjusted area estimates with 95% confidence intervals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def olofsson(counts: np.ndarray, mapped_area: np.ndarray, classes: list[str]) -> dict:
    n = np.asarray(counts, dtype=float)
    a_m = np.asarray(mapped_area, dtype=float)
    if n.shape[0] != n.shape[1] or n.shape[0] != a_m.size:
        raise ValueError("counts must be k x k and mapped_area length k")
    w = a_m / a_m.sum()
    n_i = n.sum(axis=1)
    p = (w[:, None] * n) / n_i[:, None]  # estimated area proportions p_ij

    overall = float(np.trace(p))
    users = np.diag(p) / p.sum(axis=1)
    producers = np.diag(p) / p.sum(axis=0)
    p_j = p.sum(axis=0)
    area_adj = p_j * a_m.sum()

    # Standard error of estimated area proportion (eq. 10)
    se_pj = np.sqrt(
        np.sum(
            (w[:, None] ** 2) * (n / n_i[:, None]) * (1 - n / n_i[:, None]) / (n_i[:, None] - 1),
            axis=0,
        )
    )
    ci95 = 1.96 * se_pj * a_m.sum()

    table = pd.DataFrame(
        {
            "class": classes,
            "mapped_area": a_m,
            "adjusted_area": area_adj,
            "adjusted_area_ci95": ci95,
            "users_accuracy": users,
            "producers_accuracy": producers,
        }
    )
    return {"overall_accuracy": overall, "table": table, "proportions": p}

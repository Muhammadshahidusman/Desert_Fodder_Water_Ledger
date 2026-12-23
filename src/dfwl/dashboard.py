"""Regional, aggregated data for the public dashboard (docs/index.html). No `ee` imports.

Only region-year totals leave this module: no field ids, geometries or grid cells, so
the public page cannot point at a single farm.
"""

from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

import pandas as pd

from dfwl.config import aois

# (check, column, target text, pass test) for the Saudi agreement rows
_SAUDI_CHECKS = [
    ("pivots_vs_ftw", "f1_mixed", "F1 >= 0.85", lambda v: v >= 0.85),
    ("worldcereal_2021_winter_cereals", "share_not_perennial", ">= 90%", lambda v: v >= 0.90),
    ("optical_vs_sentinel1", "agreement", ">= 85%", lambda v: v >= 0.85),
    (
        "al_jawf_count_vs_lopez_valencia_2020",
        "difference_pct",
        "within 15%",
        lambda v: abs(v) <= 15,
    ),
]


def _num(v, nd: int = 3):
    v = float(v)
    return None if math.isnan(v) else round(v, nd)


def _records(df: pd.DataFrame, nd: int = 3) -> list[dict]:
    out = []
    for r in df.to_dict(orient="records"):
        out.append({k: (_num(v, nd) if isinstance(v, float) else v) for k, v in r.items()})
    return out


def build_dashboard_data(tables: Path) -> dict:
    """Collect ledger, sensitivity, GRACE, US accuracy and Saudi agreement tables."""
    regions = [{"id": r["id"], "name": r.get("short_name", r["name"])} for r in aois()["transfer"]]
    ids = [r["id"] for r in regions]
    led = pd.read_parquet(tables / "regional_ledger.parquet")
    led = led[led["region"].isin(ids)]
    cols = ["region", "year", "crop_class", "n_fields", "area_ha", "volume_mcm"]
    data: dict = {
        "generated": dt.date.today().isoformat(),
        "regions": regions,
        "ledger": _records(led[cols].sort_values(["region", "year", "crop_class"]), 2),
    }
    sens_p = tables / "efficiency_sensitivity.csv"
    if sens_p.exists():
        s = pd.read_csv(sens_p)
        data["sensitivity"] = _records(s[s["region"].isin(ids)], 2)
    gt = tables / "grace_trend.csv"
    if gt.exists():
        data["grace_trend"] = _records(pd.read_csv(gt), 3)
    gs = tables / "grace_series.csv"
    if gs.exists():
        g = pd.read_csv(gs)
        g["date"] = pd.to_datetime(g["date"]).dt.strftime("%Y-%m")
        data["grace_series"] = _records(g[["region", "date", "lwe_cm"]], 2)
    us = tables / "accuracy_us.csv"
    if us.exists():
        data["us_accuracy"] = _records(pd.read_csv(us), 3)
    rows = []
    for rid in ids:
        p = tables / f"agreement_{rid}.csv"
        if not p.exists():
            continue
        a = pd.read_csv(p)
        for check, col, target, ok in _SAUDI_CHECKS:
            hit = a[a["check"] == check]
            if hit.empty or col not in hit or pd.isna(hit[col].iloc[0]):
                continue
            v = float(hit[col].iloc[0])
            rows.append(
                {
                    "region": rid,
                    "check": check,
                    "value": round(v, 3),
                    "target": target,
                    "meets_target": bool(ok(v)),
                }
            )
        k = a.loc[a["check"] == "optical_vs_sentinel1", "kappa"] if "kappa" in a else []
        if len(k) and not pd.isna(k.iloc[0]):
            rows.append(
                {
                    "region": rid,
                    "check": "optical_vs_sentinel1_kappa",
                    "value": round(float(k.iloc[0]), 3),
                    "target": "reported",
                    "meets_target": None,
                }
            )
    data["saudi_checks"] = rows
    return data

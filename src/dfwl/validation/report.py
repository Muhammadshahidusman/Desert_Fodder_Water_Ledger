"""US validation results against the PRD section 8 targets (no `ee` imports)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def us_accuracy(tables: Path) -> pd.DataFrame:
    """One row per metric from crop_benchmark.csv, et_scores.csv and pivot_score_*.json."""
    rows: list[dict] = []

    def add(metric: str, where: str, value: float, target: str, ok: bool) -> None:
        rows.append(
            {
                "metric": metric,
                "where": where,
                "value": round(value, 3),
                "target": target,
                "meets_target": ok,
            }
        )

    bench_p = tables / "crop_benchmark.csv"
    if bench_p.exists():
        b = pd.read_csv(bench_p)
        b = b[b["feature_set"] != "rule"]
        cv = b[b["evaluation"] == "spatial_cv"]
        if len(cv):
            best = cv.sort_values("macro_f1", ascending=False).iloc[0]
            fs = best["feature_set"]
            add(
                "crop_macro_f1_spatial_cv",
                fs,
                best["macro_f1"],
                ">= 0.85",
                best["macro_f1"] >= 0.85,
            )
            for ev, metric, target in (
                ("spatial_holdout", "crop_macro_f1_imperial_holdout", 0.80),
                ("temporal_holdout", "crop_macro_f1_temporal_holdout", None),
            ):
                r = b[(b["evaluation"] == ev) & (b["feature_set"] == fs)]
                if len(r):
                    v = float(r["macro_f1"].iloc[0])
                    add(
                        metric,
                        fs,
                        v,
                        f">= {target:.2f}" if target else "reported",
                        v >= target if target else True,
                    )
    et_p = tables / "et_scores.csv"
    if et_p.exists():
        e = pd.read_csv(et_p)
        for _, r in e[e["scale"] == "annual"].iterrows():
            v = float(r["rmse_pct_of_mean"])
            add("et_annual_rmse_pct_of_mean", r["held_out_region"], v, "<= 15", v <= 15)
    for p in sorted([*tables.glob("pivot_score_az_*.json"), *tables.glob("pivot_score_ca_*.json")]):
        s = json.loads(p.read_text(encoding="utf-8"))
        # f1_mixed: recall on circular fields, precision against all reference fields
        f1 = s.get("f1_mixed", s["f1"])
        where = f"{s['region']} {s.get('year', '')}".strip()
        add("pivot_f1_iou50", where, f1, ">= 0.90", f1 >= 0.90)
    return pd.DataFrame(rows, columns=["metric", "where", "value", "target", "meets_target"])

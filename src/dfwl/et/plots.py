"""Week 4 figure: held-out annual ET, Kc model vs OpenET, one panel per county."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from dfwl.et.kc_model import regression_scores


def plot_et_heldout(annual_pred: pd.DataFrame, out: Path) -> Path:
    """Scatter of predicted vs OpenET annual ET (mm) per held-out region, with 1:1 line."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    regions = sorted(annual_pred["region"].unique())
    fig, axes = plt.subplots(1, len(regions), figsize=(4.2 * len(regions), 4.2), squeeze=False)
    hi = float(np.nanpercentile(annual_pred[["et_mm", "pred_mm"]].to_numpy(), 99.5)) * 1.05
    for ax, region in zip(axes[0], regions, strict=True):
        d = annual_pred[annual_pred["region"] == region]
        s = regression_scores(d["et_mm"], d["pred_mm"])
        pct = 100 * s["rmse"] / float(d["et_mm"].mean())
        ax.hexbin(
            d["et_mm"],
            d["pred_mm"],
            gridsize=40,
            extent=(0, hi, 0, hi),
            mincnt=1,
            bins="log",
            cmap="viridis",
        )
        ax.plot([0, hi], [0, hi], color="0.3", lw=1)
        ax.set(
            xlim=(0, hi), ylim=(0, hi), aspect="equal", title=region, xlabel="OpenET annual ET (mm)"
        )
        ax.text(
            0.03,
            0.97,
            f"n {len(d):,}\nRMSE {s['rmse']:.0f} mm ({pct:.1f}%)\n"
            f"bias {s['bias']:.0f} mm\nR2 {s['r2']:.3f}",
            transform=ax.transAxes,
            va="top",
            fontsize=9,
        )
    axes[0][0].set_ylabel("Kc(NDVI) x ETo annual ET (mm)")
    fig.suptitle("Annual ET, county held out (leave-one-county-out)")
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out

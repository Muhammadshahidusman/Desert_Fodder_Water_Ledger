"""Saudi agreement checks with independent sources (TRD 4.6). No `ee` imports.

No field-level ground truth exists for Saudi Arabia. Every number here is agreement
with another dataset, not accuracy.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from dfwl.config import settings
from dfwl.crops.labels import PERENNIAL

LIMITATION = (
    "No field-level ground truth exists for Saudi Arabia; accuracy there is estimated "
    "from agreement with independent datasets."
)
_VH = re.compile(r"^vh_(\d+)$")


def vh_columns(df: pd.DataFrame) -> list[str]:
    cols = [c for c in df.columns if _VH.match(c)]
    return sorted(cols, key=lambda c: int(_VH.match(c).group(1)))  # type: ignore[union-attr]


def sar_cut_events(vh_db: np.ndarray, drop_db: float) -> int:
    """Number of VH drops >= drop_db between consecutive valid windows."""
    v = np.asarray(vh_db, dtype="float64")
    v = v[np.isfinite(v)]
    if v.size < 2:
        return 0
    return int(np.sum(-np.diff(v) >= drop_db))


def sar_perennial(table: pd.DataFrame) -> pd.Series:
    """SAR class per field-year: True if cut events >= sar_min_cuts_perennial."""
    cfg = settings()["validation"]
    cols = vh_columns(table)
    cuts = table[cols].apply(lambda r: sar_cut_events(r.to_numpy(), cfg["sar_drop_db"]), axis=1)
    return (cuts >= cfg["sar_min_cuts_perennial"]).rename("sar_perennial")


def optical_sar_agreement(optical_class: pd.Series, sar_is_perennial: pd.Series) -> dict:
    """Agreement on the perennial class (binary) and Cohen's kappa, with counts."""
    opt = (optical_class == PERENNIAL).astype(int)
    sar = sar_is_perennial.astype(int)
    n = len(opt)
    both = int(((opt == 1) & (sar == 1)).sum())
    kappa = float(cohen_kappa_score(opt, sar)) if opt.nunique() + sar.nunique() > 2 else np.nan
    return {
        "n_field_years": n,
        "n_optical_perennial": int(opt.sum()),
        "n_sar_perennial": int(sar.sum()),
        "n_both_perennial": both,
        "agreement": float((opt == sar).mean()) if n else np.nan,
        "kappa": kappa,
    }


def worldcereal_consistency(optical_class: pd.Series, wc_winter_share: pd.Series) -> dict:
    """Share of WorldCereal winter-cereal fields that are NOT mapped perennial (target >= 90%)."""
    thr = settings()["validation"]["worldcereal_min_share"]
    wc = wc_winter_share >= thr
    n = int(wc.sum())
    not_per = int((optical_class[wc] != PERENNIAL).sum())
    return {
        "n_worldcereal_winter_fields": n,
        "n_not_perennial": not_per,
        "share_not_perennial": not_per / n if n else np.nan,
    }


def agreement_table(
    region: str,
    preds: pd.DataFrame,
    table: pd.DataFrame,
    ftw_score: dict | None = None,
) -> pd.DataFrame:
    """One row per check for a region (outputs/tables/agreement_<region>.csv).

    preds: field_id, year, crop_class. table: the field-year table with vh_* and
    wc_wintercereals columns (WorldCereal is 2021; it is compared with 2021 predictions).
    """
    m = preds.merge(table, on=["field_id", "year"], how="inner", suffixes=("", "_t"))
    rows = []
    if vh_columns(m):
        sar = sar_perennial(m)
        rows.append(
            {"check": "optical_vs_sentinel1", **optical_sar_agreement(m["crop_class"], sar)}
        )
    if "wc_wintercereals" in m:
        m21 = m[m["year"] == 2021]
        rows.append(
            {
                "check": "worldcereal_2021_winter_cereals",
                **worldcereal_consistency(m21["crop_class"], m21["wc_wintercereals"]),
            }
        )
    if ftw_score:
        rows.append({"check": "pivots_vs_ftw", **ftw_score})
    lit = settings()["validation"].get("literature_al_jawf_pivots")
    if region == "sa_al_jawf" and lit and len(preds):
        # One year only (field ids are per year): the mapped year closest to the paper's
        year = int(preds["year"].min())
        n_mapped = int(preds.loc[preds["year"] == year, "field_id"].nunique())
        rows.append(
            {
                "check": "al_jawf_count_vs_lopez_valencia_2020",
                "mapped_year": year,
                "literature_year": settings()["validation"]["literature_al_jawf_year"],
                "n_mapped": n_mapped,
                "n_literature": int(lit),
                "difference_pct": 100 * (n_mapped - lit) / lit,
            }
        )
    out = pd.DataFrame(rows)
    out.insert(0, "region", region)
    out["limitation"] = LIMITATION
    return out


def linear_trend_per_year(dates: pd.Series, values: pd.Series) -> float:
    """OLS slope in value units per year."""
    t = pd.to_datetime(dates)
    x = (t - t.min()).dt.days.to_numpy() / 365.25
    y = pd.to_numeric(values).to_numpy(dtype="float64")
    ok = np.isfinite(y)
    if ok.sum() < 3:
        return float("nan")
    return float(np.polyfit(x[ok], y[ok], 1)[0])

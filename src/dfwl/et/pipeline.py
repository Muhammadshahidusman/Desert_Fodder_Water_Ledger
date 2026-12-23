"""Week 4 ET pipeline on exported tables (TRD 4.4). No `ee` imports.

ET table (one row per field and calendar year): field_id, region, year, area_ha,
ndvi_m01..m12, and in the US et_m01..m12 (OpenET, mm/month), eto_m01..m12 (gridMET,
mm/month). Saudi ETo comes from ERA5-Land AOI-mean daily rows via FAO-56.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from dfwl.config import settings
from dfwl.et.eto import eto_fao56, wind_2m
from dfwl.et.kc_model import KcModel, fit_kc, regression_scores

MONTHS = [f"m{m:02d}" for m in range(1, 13)]


def to_long(et_table: pd.DataFrame) -> pd.DataFrame:
    """Field-month rows: field_id, region, year, month, ndvi, [eto_mm, et_mm]."""
    keep = ["field_id", "region", "year"]
    parts = []
    for i, m in enumerate(MONTHS, start=1):
        d = et_table[keep].copy()
        d["month"] = i
        d["ndvi"] = et_table.get(f"ndvi_{m}")
        if f"eto_{m}" in et_table:
            d["eto_mm"] = et_table[f"eto_{m}"]
        if f"et_{m}" in et_table:
            d["et_mm"] = et_table[f"et_{m}"]
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def _days(year: pd.Series, month: pd.Series) -> np.ndarray:
    start = pd.to_datetime(dict(year=year, month=month, day=1))
    return start.dt.days_in_month.to_numpy()


def fit_and_score(long: pd.DataFrame) -> tuple[KcModel, pd.DataFrame]:
    """Kc fit on daily-equivalent values, plus leave-one-region-out scores.

    Returns the model fitted on all regions and a score table with rows for each
    held-out region at monthly and annual scale (mm), and annual RMSE / mean ET.
    The held-out annual predictions (region, field_id, year, et_mm, pred_mm) are in
    `scores.attrs["annual_pred"]`.
    """
    d = long.dropna(subset=["ndvi", "eto_mm", "et_mm"]).copy()
    days = _days(d["year"], d["month"])
    d["eto_day"] = d["eto_mm"] / days
    d["et_day"] = d["et_mm"] / days
    rows, preds = [], []
    for region in sorted(d["region"].unique()):
        tr, te = d[d["region"] != region], d[d["region"] == region].copy()
        if tr.empty or te.empty:
            continue
        m = fit_kc(tr["ndvi"], tr["eto_day"], tr["et_day"])
        te["pred_mm"] = m.predict_et(te["ndvi"].to_numpy(), te["eto_mm"].to_numpy())
        monthly = regression_scores(te["et_mm"], te["pred_mm"])
        ann = te.groupby(["field_id", "year"])[["et_mm", "pred_mm"]].sum(min_count=12).dropna()
        annual = regression_scores(ann["et_mm"], ann["pred_mm"])
        preds.append(ann.reset_index().assign(region=region))
        mean_et = float(ann["et_mm"].mean()) if len(ann) else float("nan")
        for scale, sc in (("monthly", monthly), ("annual", annual)):
            rows.append(
                {
                    "model": "kc_ndvi",
                    "held_out_region": region,
                    "scale": scale,
                    **sc,
                    "mean_obs_mm": float(te["et_mm"].mean()) if scale == "monthly" else mean_et,
                }
            )
    scores = pd.DataFrame(rows)
    if not scores.empty:
        scores["rmse_pct_of_mean"] = 100 * scores["rmse"] / scores["mean_obs_mm"]
    scores.attrs["annual_pred"] = pd.concat(preds, ignore_index=True) if preds else pd.DataFrame()
    final = fit_kc(d["ndvi"], d["eto_day"], d["et_day"])
    return final, scores


def eto_monthly_from_era5(daily: pd.DataFrame, elevation_m: float) -> pd.Series:
    """Monthly ETo (mm) from ERA5-Land daily AOI means (Kelvin, J m-2, m s-1)."""
    d = daily.copy()
    d["date"] = pd.to_datetime(d["date"])
    tmax = d["temperature_2m_max"].to_numpy() - 273.15
    tmin = d["temperature_2m_min"].to_numpy() - 273.15
    tdew = d["dewpoint_temperature_2m"].to_numpy() - 273.15
    rn = (
        d["surface_net_solar_radiation_sum"].to_numpy()
        + d["surface_net_thermal_radiation_sum"].to_numpy()
    ) / 1e6
    u10 = np.hypot(d["u_component_of_wind_10m"].to_numpy(), d["v_component_of_wind_10m"].to_numpy())
    d["eto_mm"] = eto_fao56(tmax, tmin, tdew, rn, wind_2m(u10), elevation_m)
    return d.groupby(d["date"].dt.month)["eto_mm"].sum()


def annual_et(et_table: pd.DataFrame, model: KcModel, eto_month: pd.Series | None = None):
    """et_mm_year per field-year: sum over months of Kc(NDVI) x ETo.

    eto_month: monthly ETo (index 1..12) used when the table has no eto columns.
    Months with no NDVI are filled from the field's mean NDVI that year.
    """
    long = to_long(et_table)
    if "eto_mm" not in long or long["eto_mm"].isna().all():
        if eto_month is None:
            raise ValueError("No eto columns in the table and no eto_month given")
        long["eto_mm"] = long["month"].map(eto_month)
    long["ndvi"] = long.groupby(["field_id", "year"])["ndvi"].transform(
        lambda s: s.fillna(s.mean())
    )
    long["et_pred_mm"] = model.predict_et(long["ndvi"].to_numpy(), long["eto_mm"].to_numpy())
    out = long.groupby(["field_id", "region", "year"], as_index=False)["et_pred_mm"].sum()
    return out.rename(columns={"et_pred_mm": "et_mm_year"})


def net_of_rain(et_year: pd.DataFrame, rain_mm_year: float) -> pd.DataFrame:
    """Subtract effective rainfall from et_mm_year where annual rain is not negligible."""
    cfg = settings()["irrigation"]
    out = et_year.copy()
    if rain_mm_year >= cfg["rain_ignore_below_mm"]:
        net = out["et_mm_year"] - cfg["effective_rain_fraction"] * rain_mm_year
        out["et_mm_year"] = net.clip(lower=0)
    return out

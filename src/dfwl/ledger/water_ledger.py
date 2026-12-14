"""Convert field-level ET into abstraction volumes and ban scenarios.

Reference figures (cite in reports, see docs/PRD.md sources):
  * perennial fodder ~32,000 m3/ha/yr (Estidama, via Arab News, Nov 2026)
  * seasonal fodder <= 9,000 m3/ha/yr (MEWA, via Arab News, Nov 2026)
These are policy reference values, used only for the scenario comparison, never
as a substitute for the satellite estimate.
"""

from __future__ import annotations

import pandas as pd

PERENNIAL_REF_M3_HA = 32_000.0
SEASONAL_REF_M3_HA = 9_000.0


def field_volume_m3(
    et_mm_year: pd.Series, area_ha: pd.Series, efficiency: float = 0.85
) -> pd.Series:
    """Gross irrigation volume = net crop ET / application efficiency.

    1 mm over 1 ha = 10 m3. Rainfall is ignored (hyper-arid; check CHIRPS < 100 mm/yr).
    """
    if not 0 < efficiency <= 1:
        raise ValueError("efficiency must be in (0, 1]")
    return et_mm_year * area_ha * 10.0 / efficiency


def regional_ledger(fields: pd.DataFrame, efficiency: float = 0.85) -> pd.DataFrame:
    """Aggregate per region, year and crop class.

    Required columns: region, year, crop_class, area_ha, et_mm_year.
    """
    req = {"region", "year", "crop_class", "area_ha", "et_mm_year"}
    missing = req - set(fields.columns)
    if missing:
        raise KeyError(f"Missing columns: {sorted(missing)}")
    df = fields.copy()
    df["volume_m3"] = field_volume_m3(df["et_mm_year"], df["area_ha"], efficiency)
    out = df.groupby(["region", "year", "crop_class"], as_index=False).agg(
        n_fields=("area_ha", "size"), area_ha=("area_ha", "sum"), volume_m3=("volume_m3", "sum")
    )
    out["volume_mcm"] = out["volume_m3"] / 1e6
    out["m3_per_ha"] = out["volume_m3"] / out["area_ha"]
    return out


def switch_scenario(ledger: pd.DataFrame, share_switched: float = 1.0) -> pd.DataFrame:
    """Water saved if a share of perennial fodder area switches to seasonal fodder.

    Uses the satellite m3/ha for perennial fields and the official seasonal
    reference for the replacement crop.
    """
    per = ledger[ledger["crop_class"] == "perennial_fodder"].copy()
    switched_area = per["area_ha"] * share_switched
    per["saved_m3"] = switched_area * (per["m3_per_ha"] - SEASONAL_REF_M3_HA).clip(lower=0)
    per["saved_mcm"] = per["saved_m3"] / 1e6
    return per[["region", "year", "area_ha", "m3_per_ha", "saved_mcm"]]


def ban_comparison(
    ledger: pd.DataFrame, baseline_years: list[int], post_from_year: int
) -> pd.DataFrame:
    """Baseline mean vs post-ban mean per region and crop class (TRD 4.5).

    `preliminary` is True while fewer than 2 post-ban years exist.
    """
    led = ledger.copy()
    base = led[led["year"].isin(baseline_years)]
    post = led[led["year"] >= post_from_year]
    keys = ["region", "crop_class"]
    agg = {"n_fields": "mean", "area_ha": "mean", "volume_mcm": "mean"}
    b = base.groupby(keys).agg(agg).add_suffix("_baseline")
    p = post.groupby(keys).agg(agg).add_suffix("_post")
    out = b.join(p, how="outer").reset_index()
    out["volume_mcm_change"] = out["volume_mcm_post"] - out["volume_mcm_baseline"]
    out["area_ha_change"] = out["area_ha_post"] - out["area_ha_baseline"]
    out["n_post_years"] = int(post["year"].nunique())
    out["preliminary"] = out["n_post_years"] < 2
    return out


def efficiency_sensitivity(fields: pd.DataFrame, efficiencies: list[float]) -> pd.DataFrame:
    """Regional total volume (MCM) per region and year for each efficiency value."""
    parts = []
    for eff in efficiencies:
        led = regional_ledger(fields, efficiency=eff)
        tot = led.groupby(["region", "year"], as_index=False)["volume_mcm"].sum()
        tot["efficiency"] = eff
        parts.append(tot)
    return pd.concat(parts, ignore_index=True)


def grid_summary(fields: pd.DataFrame, utm_epsg: dict[str, int], cell_km: float) -> pd.DataFrame:
    """Aggregate field-years to square grid cells (no individual field is exposed).

    fields needs region, year, x_m, y_m (UTM of the region), area_ha, crop_class and
    volume_m3. Returns one row per region, year and cell with the cell centre in
    EPSG:4326 (lat, lon).
    """
    from pyproj import Transformer

    size = cell_km * 1000.0
    df = fields.copy()
    df["cx"] = (df["x_m"] // size + 0.5) * size
    df["cy"] = (df["y_m"] // size + 0.5) * size
    df["per_ha"] = df["area_ha"].where(df["crop_class"] == "perennial_fodder", 0.0)
    out = df.groupby(["region", "year", "cx", "cy"], as_index=False).agg(
        n_fields=("area_ha", "size"),
        area_ha=("area_ha", "sum"),
        perennial_area_ha=("per_ha", "sum"),
        volume_m3=("volume_m3", "sum"),
    )
    out["volume_mcm"] = out["volume_m3"] / 1e6
    lat = pd.Series(index=out.index, dtype="float64")
    lon = pd.Series(index=out.index, dtype="float64")
    for region, idx in out.groupby("region").groups.items():
        tr = Transformer.from_crs(f"EPSG:{utm_epsg[region]}", "EPSG:4326", always_xy=True)
        x, y = tr.transform(out.loc[idx, "cx"].to_numpy(), out.loc[idx, "cy"].to_numpy())
        lon[idx], lat[idx] = x, y
    out["lat"], out["lon"] = lat, lon
    return out.drop(columns=["cx", "cy"])

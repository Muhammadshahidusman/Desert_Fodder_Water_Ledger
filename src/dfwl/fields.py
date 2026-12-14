"""Field polygons for per-field feature extraction (no `ee` imports).

* US training AOIs: CSB polygons of 5 to 260 ha (all shapes: features are per field,
  so the classifier does not need circles). If a county has more than
  `features.max_fields_per_aoi` fields, a sample stratified by the latest CDL class
  keeps rare alfalfa fields.
* Saudi AOIs: detected pivots, outputs/tables/fields_<aoi>_<year>.parquet.

Output columns: field_id, region, x_m, y_m (UTM centroid), area_ha, geometry (4326),
simplified for upload.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from dfwl.config import DATA_DIR, find_aoi, settings

STORAGE_CRS = "EPSG:4326"


def _finish(gdf: gpd.GeoDataFrame, aoi_id: str, ids: pd.Series) -> gpd.GeoDataFrame:
    cfg = settings()["features"]
    utm = f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"
    m = gdf.to_crs(utm)
    out = gpd.GeoDataFrame(
        {
            "field_id": ids.astype(str).to_numpy(),
            "region": aoi_id,
            "x_m": m.geometry.centroid.x.to_numpy(),
            "y_m": m.geometry.centroid.y.to_numpy(),
            "area_ha": (m.geometry.area / 10_000).to_numpy(),
        },
        geometry=m.geometry.simplify(cfg["simplify_m"]).to_crs(STORAGE_CRS).to_numpy(),
        crs=STORAGE_CRS,
    )
    return out


def stratified_sample(df: pd.DataFrame, by: str, n: int, seed: int) -> pd.DataFrame:
    """Up to n rows, at least min(class size, n // k) per class, rest proportional."""
    if len(df) <= n:
        return df
    groups = df.groupby(by, dropna=False)
    k = groups.ngroups
    floor = n // max(k, 1)
    parts = [g.sample(min(len(g), floor), random_state=seed) for _, g in groups]
    taken = pd.concat(parts)
    rest = df.drop(taken.index)
    extra = n - len(taken)
    if extra > 0 and len(rest):
        taken = pd.concat([taken, rest.sample(min(extra, len(rest)), random_state=seed)])
    return taken


def csb_fields(aoi_id: str, csb: gpd.GeoDataFrame | None = None) -> gpd.GeoDataFrame:
    """CSB field polygons (5 to 260 ha) for a US AOI, sampled if very many."""
    cfg = settings()
    fcfg = cfg["features"]
    if csb is None:
        csb = gpd.read_parquet(DATA_DIR / "external" / "csb" / f"csb_all_{aoi_id}.parquet")
    utm = f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"
    area = csb.to_crs(utm).geometry.area / 10_000
    lo, hi = cfg["crops"]["min_area_ha"], cfg["crops"]["max_area_ha"]
    sel = csb.loc[(area >= lo) & (area <= hi)].copy()
    cdl_cols = sorted(c for c in sel.columns if c.startswith("cdl") and c[3:].isdigit())
    if cdl_cols:
        sel["_strat"] = (
            sel[cdl_cols[-1]]
            .isin(cfg["crops"]["perennial_codes"])
            .map({True: "alfalfa", False: "other"})
        )
        sel = stratified_sample(sel, "_strat", int(fcfg["max_fields_per_aoi"]), cfg["random_seed"])
    id_col = "csbid" if "csbid" in sel.columns else None
    ids = sel[id_col] if id_col else pd.Series(np.arange(len(sel)))
    return _finish(sel, aoi_id, ids)


def pivot_fields(aoi_id: str, year: int, path: Path | None = None) -> gpd.GeoDataFrame:
    """Detected pivots of one AOI and year as feature-extraction fields."""
    from dfwl.pivots.pipeline import fields_path

    piv = gpd.read_parquet(path or fields_path(aoi_id, year))
    ids = piv["pivot_id"].map(lambda i: f"{aoi_id}_{year}_{int(i):06d}")
    return _finish(piv, aoi_id, ids)


def chunks(gdf: gpd.GeoDataFrame, size: int) -> list[gpd.GeoDataFrame]:
    return [gdf.iloc[i : i + size] for i in range(0, len(gdf), size)]


def interim_path(aoi_id: str) -> Path:
    return DATA_DIR / "interim" / f"fields_{aoi_id}.parquet"

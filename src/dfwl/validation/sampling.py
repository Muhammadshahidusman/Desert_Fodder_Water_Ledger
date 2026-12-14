"""Stratified random sampling of mapped fields for reference labelling."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd


def stratified_sample(
    fields: gpd.GeoDataFrame, strata_col: str, n_per_stratum: dict[str, int] | int, seed: int = 42
) -> gpd.GeoDataFrame:
    """Draw a fixed number of fields per map class (Olofsson recommends >= 50 per class)."""
    parts = []
    for cls, grp in fields.groupby(strata_col):
        n = n_per_stratum if isinstance(n_per_stratum, int) else n_per_stratum.get(str(cls), 0)
        parts.append(grp.sample(n=min(n, len(grp)), random_state=seed))
    out = gpd.GeoDataFrame(pd.concat(parts), crs=fields.crs)
    out["ref_label"] = ""  # filled by the interpreter
    out["interpreter_notes"] = ""
    return out

"""Active pivot counts and area per region and year, with year-to-year turnover (no `ee`).

A pivot counts as active in a year if the detector found it in that year's max-NDVI.
Turnover compares consecutive years: a pivot is "kept" if its centre lies inside a
pivot of the previous year. Area is computed in the region's UTM zone.
"""

from __future__ import annotations

import geopandas as gpd
import pandas as pd


def pivot_summary(pivots: gpd.GeoDataFrame, utm_epsg: dict[str, int]) -> pd.DataFrame:
    """One row per region and year.

    pivots: columns region, year, geometry (any CRS). Returns region, year, n_pivots,
    area_ha, median_area_ha, n_kept (centre inside a previous-year pivot), n_new,
    n_lost (previous-year pivots with no current pivot centre inside).
    """
    rows = []
    for region, g in pivots.groupby("region"):
        g = g.to_crs(f"EPSG:{utm_epsg[region]}")
        prev = None
        for year in sorted(g["year"].unique()):
            cur = g.loc[g["year"] == year]
            area = cur.geometry.area / 10_000
            row = {
                "region": region,
                "year": int(year),
                "n_pivots": len(cur),
                "area_ha": float(area.sum()),
                "median_area_ha": float(area.median()) if len(cur) else float("nan"),
                "n_kept": pd.NA,
                "n_new": pd.NA,
                "n_lost": pd.NA,
            }
            if prev is not None and len(cur) and len(prev):
                cen = gpd.GeoDataFrame(geometry=cur.geometry.centroid, crs=cur.crs)
                hit = gpd.sjoin(cen, prev[["geometry"]], predicate="within", how="inner")
                kept = hit.index.nunique()
                prev_cen = gpd.GeoDataFrame(geometry=prev.geometry.centroid, crs=prev.crs)
                back = gpd.sjoin(prev_cen, cur[["geometry"]], predicate="within", how="inner")
                row.update(
                    n_kept=kept, n_new=len(cur) - kept, n_lost=len(prev) - back.index.nunique()
                )
            rows.append(row)
            prev = cur
    return pd.DataFrame(rows)

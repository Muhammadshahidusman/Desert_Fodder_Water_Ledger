"""Load exported Earth Engine CSV tables from data/raw/tables/ (no `ee` imports).

File names (set by the export commands):
    fy_<aoi>_<year>_c<k>.csv     field-year table (crop features)
    et_<aoi>_<year>_c<k>.csv     field ET table (monthly)
    era5_<aoi>_<year>.csv        AOI-mean daily ERA5-Land (Saudi ETo)
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from dfwl.config import DATA_DIR

TABLE_DIR = DATA_DIR / "raw" / "tables"
_NAME = re.compile(r"^(fy|et|era5)_(?P<aoi>[a-z_]+?)_(?P<year>\d{4})(?:_c\d+)?\.csv$")
_DROP = ["system:index", ".geo"]


def table_name(kind: str, aoi_id: str, year: int, chunk: int | None = None) -> str:
    return f"{kind}_{aoi_id}_{year}" + (f"_c{chunk}" if chunk is not None else "")


def have_table(name: str, directory: Path | None = None) -> bool:
    """True if the export `name` was already downloaded (skip re-exporting it)."""
    return ((directory or TABLE_DIR) / f"{name}.csv").exists()


def list_tables(kind: str, directory: Path | None = None) -> list[tuple[str, int, Path]]:
    out = []
    for p in sorted((directory or TABLE_DIR).glob(f"{kind}_*.csv")):
        m = _NAME.match(p.name)
        if m and p.name.startswith(kind + "_"):
            out.append((m.group("aoi"), int(m.group("year")), p))
    return out


def load_tables(
    kind: str, aoi_ids: list[str] | None = None, directory: Path | None = None
) -> pd.DataFrame:
    """Concatenate all tables of one kind, optionally for some AOIs only."""
    frames = []
    for aoi, year, path in list_tables(kind, directory):
        if aoi_ids and aoi not in aoi_ids:
            continue
        df = pd.read_csv(path, dtype={"field_id": str}).drop(columns=_DROP, errors="ignore")
        df["region"] = df.get("region", aoi)
        df["year"] = df.get("year", year)
        frames.append(df)
    if not frames:
        raise FileNotFoundError(f"No {kind}_*.csv tables in {directory or TABLE_DIR}")
    return pd.concat(frames, ignore_index=True)

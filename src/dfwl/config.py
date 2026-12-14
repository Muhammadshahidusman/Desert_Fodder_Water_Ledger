"""Load project configuration from config/*.yaml."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


def project_root() -> Path:
    """Return the repository root (the folder holding pyproject.toml)."""
    here = Path(__file__).resolve()
    for parent in [here, *here.parents]:
        if (parent / "pyproject.toml").exists():
            return parent
    raise FileNotFoundError("Could not locate pyproject.toml above " + str(here))


ROOT = project_root()
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"


def _load(name: str) -> dict[str, Any]:
    path = CONFIG_DIR / name
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


@lru_cache(maxsize=1)
def settings() -> dict[str, Any]:
    return _load("settings.yaml")


@lru_cache(maxsize=1)
def datasets() -> dict[str, Any]:
    return _load("datasets.yaml")


@lru_cache(maxsize=1)
def downloads() -> dict[str, Any]:
    return _load("downloads.yaml")


@lru_cache(maxsize=1)
def aois() -> dict[str, Any]:
    return _load("aois.yaml")


def dataset_id(key: str) -> str:
    """Earth Engine ID for a dataset key in datasets.yaml."""
    try:
        return str(datasets()[key]["ee_id"])
    except KeyError as exc:
        raise KeyError(f"Unknown dataset key '{key}' in config/datasets.yaml") from exc


def find_aoi(aoi_id: str) -> dict[str, Any]:
    """Return the AOI record (training or transfer) with this id."""
    cfg = aois()
    for group in ("training", "transfer"):
        for rec in cfg.get(group, []):
            if rec["id"] == aoi_id:
                return rec
    raise KeyError(f"AOI '{aoi_id}' not found in config/aois.yaml")

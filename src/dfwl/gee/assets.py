"""Check that every Earth Engine ID in config/datasets.yaml resolves and has its bands."""

from __future__ import annotations

from typing import Any

import ee

from dfwl.config import datasets


def _band_names(
    ee_id: str, asset_type: str, contains: dict[str, list[str]] | None = None
) -> list[str]:
    """Band names of the asset (first matching image for a collection). Small getInfo."""
    if asset_type == "IMAGE_COLLECTION":
        col = ee.ImageCollection(ee_id)
        for prop, values in (contains or {}).items():
            for v in values:
                col = col.filter(ee.Filter.listContains(prop, v))
        img = col.limit(1).first()
    else:
        img = ee.Image(ee_id)
    return list(img.bandNames().getInfo() or [])


def check_one(key: str, rec: dict[str, Any]) -> tuple[str, str, bool, str]:
    ee_id = rec["ee_id"]
    try:
        info = ee.data.getAsset(ee_id)
    except Exception as exc:  # EE raises EEException with useful text
        return (key, ee_id, False, str(exc)[:120])
    asset_type = info.get("type", "")
    wanted = list(rec.get("bands") or [])
    if not wanted or asset_type not in ("IMAGE", "IMAGE_COLLECTION"):
        return (key, ee_id, True, asset_type)
    try:
        have = set(_band_names(ee_id, asset_type, rec.get("check_contains")))
    except Exception as exc:
        return (key, ee_id, False, f"{asset_type}; band check failed: {str(exc)[:80]}")
    missing = [b for b in wanted if b not in have]
    if missing:
        return (key, ee_id, False, f"{asset_type}; missing bands {missing}")
    return (key, ee_id, True, f"{asset_type}; {len(wanted)} bands ok")


def check_all() -> list[tuple[str, str, bool, str]]:
    """Return (key, ee_id, ok, message) for each dataset."""
    return [check_one(key, rec) for key, rec in datasets().items()]

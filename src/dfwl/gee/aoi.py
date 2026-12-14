"""Resolve AOI ids from config/aois.yaml into ee.Geometry objects."""

from __future__ import annotations

import json

import ee

from dfwl.config import DATA_DIR, dataset_id, find_aoi


def aoi_geometry(aoi_id: str) -> ee.Geometry:
    """Return the AOI geometry.

    Priority: a refined polygon in data/external/aois/<id>.geojson, then a TIGER
    county GEOID, then the configured bbox.
    """
    refined = DATA_DIR / "external" / "aois" / f"{aoi_id}.geojson"
    if refined.exists():
        gj = json.loads(refined.read_text(encoding="utf-8"))
        return ee.FeatureCollection(gj).geometry()

    rec = find_aoi(aoi_id)
    if "geoid" in rec:
        counties = ee.FeatureCollection(dataset_id("us_counties"))
        return counties.filter(ee.Filter.eq("GEOID", rec["geoid"])).geometry()
    if "bbox" in rec:
        w, s, e, n = rec["bbox"]
        return ee.Geometry.Rectangle([w, s, e, n], proj="EPSG:4326", geodesic=False)
    raise ValueError(f"AOI '{aoi_id}' has neither geoid nor bbox")


def county_geojson(aoi_id: str, simplify_m: float = 30.0) -> dict:
    """GeoJSON (EPSG:4326) of a US AOI's TIGER county, simplified. One small getInfo."""
    rec = find_aoi(aoi_id)
    if "geoid" not in rec:
        raise ValueError(f"{aoi_id} has no county GEOID")
    counties = ee.FeatureCollection(dataset_id("us_counties"))
    geom = counties.filter(ee.Filter.eq("GEOID", rec["geoid"])).geometry()
    return geom.simplify(maxError=simplify_m).getInfo()

"""Per-field tables computed on Earth Engine and written by batch export (TRD 4.3, 4.4).

Field polygons are uploaded from a local GeoDataFrame (EPSG:4326) with `field_id`,
`region`, `x_m`, `y_m` and `area_ha` already set. Two tables:

* field-year table (agricultural year Oct..Sep, labelled by the end year):
  ndvi_00..ndvi_NN (median NDVI per composite window), A00..A63 (AlphaEarth mean,
  calendar year = label year), and for the US cdl_code + cdl_fraction (majority CDL
  class and its pixel share).
* ET table (calendar year): ndvi_m01..m12 (monthly median NDVI), and for the US
  et_m01..m12 (OpenET ensemble, mm/month) and eto_m01..m12 (gridMET, mm/month).
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

import ee

from dfwl.config import dataset_id, settings
from dfwl.gee.collections import alphaearth, cdl, gridmet_eto, hls, openet_monthly, sentinel1


def fields_to_fc(geojson: dict[str, Any]) -> ee.FeatureCollection:
    """FeatureCollection from a GeoJSON FeatureCollection dict (EPSG:4326)."""
    return ee.FeatureCollection(json.loads(json.dumps(geojson)))


def window_starts(year: int) -> tuple[list[date], int]:
    """Start dates of the composite windows of the agricultural year ending in `year`."""
    cfg = settings()
    step = int(cfg["crops"]["composite_days"])
    start = date(year - 1, int(cfg["seasons"]["start_month"]), 1)
    end = date(year, int(cfg["seasons"]["start_month"]), 1)
    starts = []
    d = start
    while d < end:
        starts.append(d)
        d += timedelta(days=step)
    return starts, step


def ndvi_windows(aoi: ee.Geometry, year: int) -> ee.Image:
    """Median NDVI per composite window over the agricultural year ending in `year`."""
    starts, step = window_starts(year)
    end = starts[-1] + timedelta(days=step)
    col = hls(aoi, starts[0].isoformat(), end.isoformat())
    bands = []
    for k, s in enumerate(starts):
        e = s + timedelta(days=step)
        sub = col.filterDate(s.isoformat(), e.isoformat()).select("ndvi")
        # Empty windows become fully masked bands -> null in the table
        bands.append(
            ee.Image(
                ee.Algorithms.If(sub.size().gt(0), sub.median(), ee.Image.constant(0).updateMask(0))
            )
            .rename(f"ndvi_{k:02d}")
            .toFloat()
        )
    return ee.Image.cat(bands)


def cdl_majority(fc: ee.FeatureCollection, year: int, scale: int = 30) -> ee.FeatureCollection:
    """Add cdl_code (majority class) and cdl_fraction (its pixel share) per field."""
    hist = cdl(year).reduceRegions(
        collection=fc, reducer=ee.Reducer.frequencyHistogram(), scale=scale
    )

    def _maj(f: ee.Feature) -> ee.Feature:
        h = ee.Dictionary(f.get("histogram"))
        keys = h.keys()
        vals = h.values()
        total = ee.Number(vals.reduce(ee.Reducer.sum()))
        imax = ee.List(vals).indexOf(vals.reduce(ee.Reducer.max()))
        code = ee.Number.parse(keys.get(imax))
        frac = ee.Number(vals.get(imax)).divide(total.max(1))
        return f.set({"cdl_code": code, "cdl_fraction": frac}).set("histogram", None)

    return hist.filter(ee.Filter.notNull(["histogram"])).map(_maj)


def vh_windows(aoi: ee.Geometry, year: int) -> ee.Image:
    """Median Sentinel-1 VH (dB) per SAR window over the agricultural year (cut detection)."""
    cfg = settings()
    step = int(cfg["validation"]["sar_window_days"])
    start = date(year - 1, int(cfg["seasons"]["start_month"]), 1)
    end = date(year, int(cfg["seasons"]["start_month"]), 1)
    col = sentinel1(aoi, start.isoformat(), end.isoformat()).select("VH")
    bands = []
    k, d = 0, start
    while d < end:
        e = d + timedelta(days=step)
        sub = col.filterDate(d.isoformat(), e.isoformat())
        bands.append(
            ee.Image(
                ee.Algorithms.If(sub.size().gt(0), sub.median(), ee.Image.constant(0).updateMask(0))
            )
            .rename(f"vh_{k:02d}")
            .toFloat()
        )
        k, d = k + 1, e
    return ee.Image.cat(bands)


def worldcereal_fractions() -> ee.Image:
    """Share-ready 0/1 bands wc_<product> from ESA WorldCereal 2021 (classification 100 = yes)."""
    col = ee.ImageCollection(dataset_id("worldcereal_2021"))
    bands = []
    for prod in settings()["validation"]["worldcereal_products"]:
        img = col.filter(ee.Filter.eq("product", prod)).select("classification").mosaic()
        bands.append(img.eq(100).rename(f"wc_{prod}").toFloat())
    return ee.Image.cat(bands)


def field_year_table(
    fc: ee.FeatureCollection, aoi: ee.Geometry, year: int, *, us: bool
) -> ee.FeatureCollection:
    """Per field-year features. Outside the US it also carries the validation columns:
    vh_00..vh_NN (Sentinel-1 VH, dB) and wc_<product> (WorldCereal 2021 pixel share).
    """
    scale = int(settings()["scale_m"]["optical"])
    img = ndvi_windows(aoi, year).addBands(alphaearth(aoi, year))
    if not us:
        img = img.addBands(vh_windows(aoi, year)).addBands(worldcereal_fractions())
    out = img.reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=scale)
    out = out.map(lambda f: f.set("year", year))
    if us:
        out = cdl_majority(out, year)
    return out


def monthly_stack(col: ee.ImageCollection, band: str, prefix: str, year: int, how: str):
    bands = []
    for m in range(1, 13):
        s = ee.Date.fromYMD(year, m, 1)
        sub = col.filterDate(s, s.advance(1, "month")).select(band)
        red = sub.sum() if how == "sum" else sub.median()
        bands.append(
            ee.Image(ee.Algorithms.If(sub.size().gt(0), red, ee.Image.constant(0).updateMask(0)))
            .rename(f"{prefix}_m{m:02d}")
            .toFloat()
        )
    return ee.Image.cat(bands)


def et_table(
    fc: ee.FeatureCollection, aoi: ee.Geometry, year: int, *, us: bool
) -> ee.FeatureCollection:
    """Monthly NDVI (and OpenET ET + gridMET ETo in the US) per field, calendar year."""
    start, end = f"{year}-01-01", f"{year + 1}-01-01"
    img = monthly_stack(hls(aoi, start, end), "ndvi", "ndvi", year, "median")
    if us:
        img = img.addBands(monthly_stack(openet_monthly(aoi, start, end), "et", "et", year, "sum"))
        img = img.addBands(monthly_stack(gridmet_eto(aoi, start, end), "eto", "eto", year, "sum"))
    scale = int(settings()["scale_m"]["et"])
    out = img.reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=scale)
    return out.map(lambda f: f.set("year", year))


def era5_daily_means(aoi: ee.Geometry, year: int) -> ee.FeatureCollection:
    """AOI-mean daily ERA5-Land variables for FAO-56 ETo (small table, one row a day)."""
    bands = list(
        {
            "temperature_2m_max",
            "temperature_2m_min",
            "dewpoint_temperature_2m",
            "surface_net_solar_radiation_sum",
            "surface_net_thermal_radiation_sum",
            "u_component_of_wind_10m",
            "v_component_of_wind_10m",
        }
    )
    col = (
        ee.ImageCollection(dataset_id("era5_land_daily"))
        .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
        .select(sorted(bands))
    )

    elev = (
        ee.Image(dataset_id("srtm"))
        .select("elevation")
        .reduceRegion(ee.Reducer.mean(), aoi, 1000, maxPixels=1e9, bestEffort=True)
        .get("elevation")
    )

    rain = (
        ee.ImageCollection(dataset_id("chirps_daily"))
        .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
        .sum()
        .reduceRegion(ee.Reducer.mean(), aoi, 5566, maxPixels=1e9, bestEffort=True)
        .get("precipitation")
    )

    def _row(img: ee.Image) -> ee.Feature:
        d = img.reduceRegion(ee.Reducer.mean(), aoi, 11132, maxPixels=1e9, bestEffort=True)
        return ee.Feature(None, d).set(
            {"date": img.date().format("YYYY-MM-dd"), "elevation_m": elev, "rain_mm_year": rain}
        )

    return ee.FeatureCollection(col.map(_row))

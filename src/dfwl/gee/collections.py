"""Analysis-ready Earth Engine collections with harmonised band names.

Common optical band names used everywhere downstream:
    blue, green, red, nir, swir1, swir2
"""

from __future__ import annotations

import ee

from dfwl.config import dataset_id, settings

COMMON = ["blue", "green", "red", "nir", "swir1", "swir2"]
_HLS_L30 = ["B2", "B3", "B4", "B5", "B6", "B7"]
_HLS_S30 = ["B2", "B3", "B4", "B8A", "B11", "B12"]
_S2 = ["B2", "B3", "B4", "B8", "B11", "B12"]


# ---------------------------------------------------------------- indices
def add_indices(img: ee.Image) -> ee.Image:
    """Append NDVI, EVI and NDMI. Expects reflectance in 0..1."""
    ndvi = img.normalizedDifference(["nir", "red"]).rename("ndvi")
    ndmi = img.normalizedDifference(["nir", "swir1"]).rename("ndmi")
    evi = img.expression(
        "2.5 * (N - R) / (N + 6 * R - 7.5 * B + 1)",
        {"N": img.select("nir"), "R": img.select("red"), "B": img.select("blue")},
    ).rename("evi")
    return img.addBands([ndvi, evi, ndmi])


# ---------------------------------------------------------------- HLS
def _fmask_clear(img: ee.Image) -> ee.Image:
    fmask = img.select("Fmask")
    bits = settings()["cloud"]["hls_fmask_bits_masked"]
    clear = ee.Image(1)
    for b in bits:
        clear = clear.And(fmask.bitwiseAnd(1 << b).eq(0))
    return img.updateMask(clear)


def hls(
    aoi: ee.Geometry, start: str, end: str, *, scale_factor: float | None = None
) -> ee.ImageCollection:
    """Merged HLS L30 + S30, cloud masked, common band names, with indices.

    scale_factor: defaults to settings.yaml `hls.scale_factor` (1.0). Earth Engine
    stores HLS v002 bands as reflectance doubles (confirmed Week 1: La Paz 2023 red
    p5/p50/p95 = 0.12/0.20/0.30), so no rescaling is needed. NDVI/NDMI are scale
    invariant, EVI is not.
    """
    if scale_factor is None:
        scale_factor = float(settings()["hls"]["scale_factor"])

    def prep(sensor_bands: list[str]):
        def _f(img: ee.Image) -> ee.Image:
            masked = _fmask_clear(img)
            refl = masked.select(sensor_bands, COMMON).multiply(scale_factor)
            return add_indices(refl).copyProperties(img, ["system:time_start"])

        return _f

    l30 = (
        ee.ImageCollection(dataset_id("hls_landsat"))
        .filterBounds(aoi)
        .filterDate(start, end)
        .map(prep(_HLS_L30))
    )
    s30 = (
        ee.ImageCollection(dataset_id("hls_sentinel"))
        .filterBounds(aoi)
        .filterDate(start, end)
        .map(prep(_HLS_S30))
    )
    return l30.merge(s30).sort("system:time_start")


# ---------------------------------------------------------------- Sentinel-2
def sentinel2(aoi: ee.Geometry, start: str, end: str) -> ee.ImageCollection:
    """S2 SR harmonized masked with Cloud Score+, common band names, with indices."""
    thr = settings()["cloud"]["s2_cloudscore_threshold"]
    cs = ee.ImageCollection(dataset_id("s2_cloudscore"))
    col = (
        ee.ImageCollection(dataset_id("sentinel2_sr"))
        .filterBounds(aoi)
        .filterDate(start, end)
        .linkCollection(cs, ["cs_cdf"])
    )

    def _prep(img: ee.Image) -> ee.Image:
        clear = img.select("cs_cdf").gte(thr)
        refl = img.select(_S2, COMMON).divide(10000).updateMask(clear)
        return add_indices(refl).copyProperties(img, ["system:time_start"])

    return col.map(_prep)


# ---------------------------------------------------------------- Sentinel-1
def sentinel1(aoi: ee.Geometry, start: str, end: str) -> ee.ImageCollection:
    """S1 GRD IW, VV+VH in dB, plus VH-VV ratio (dB difference)."""
    col = (
        ee.ImageCollection(dataset_id("sentinel1_grd"))
        .filterBounds(aoi)
        .filterDate(start, end)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
        .select(["VV", "VH"])
    )
    return col.map(
        lambda img: img.addBands(img.select("VH").subtract(img.select("VV")).rename("vh_vv"))
    )


# ---------------------------------------------------------------- embeddings + labels
def alphaearth(aoi: ee.Geometry, year: int) -> ee.Image:
    """AlphaEarth Foundations 64-d annual embedding (bands A00..A63)."""
    return (
        ee.ImageCollection(dataset_id("alphaearth"))
        .filterBounds(aoi)
        .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
        .mosaic()
        .clip(aoi)
    )


def cdl(year: int) -> ee.Image:
    """USDA Cropland Data Layer for one year (band 'cropland')."""
    return ee.Image(f"{dataset_id('cdl')}/{year}").select("cropland")


def openet_monthly(aoi: ee.Geometry, start: str, end: str) -> ee.ImageCollection:
    """OpenET ensemble monthly ET (mm/month), band renamed to 'et'."""
    return (
        ee.ImageCollection(dataset_id("openet_ensemble_monthly"))
        .filterBounds(aoi)
        .filterDate(start, end)
        .select(["et_ensemble_mad"], ["et"])
    )


def gridmet_eto(aoi: ee.Geometry, start: str, end: str) -> ee.ImageCollection:
    """gridMET grass reference ET (mm/day), US only."""
    return (
        ee.ImageCollection(dataset_id("gridmet"))
        .filterBounds(aoi)
        .filterDate(start, end)
        .select(["eto"])
    )


def era5_land_daily(aoi: ee.Geometry, start: str, end: str) -> ee.ImageCollection:
    """ERA5-Land daily aggregates (used to compute FAO-56 ETo outside the US)."""
    return (
        ee.ImageCollection(dataset_id("era5_land_daily")).filterBounds(aoi).filterDate(start, end)
    )


def worldcover() -> ee.Image:
    return ee.ImageCollection(dataset_id("worldcover")).first()

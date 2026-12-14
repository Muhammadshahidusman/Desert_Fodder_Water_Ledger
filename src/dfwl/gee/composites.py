"""Temporal composites and harmonic (phenology) features on Earth Engine."""

from __future__ import annotations

import math

import ee


def max_ndvi(col: ee.ImageCollection) -> ee.Image:
    """Seasonal maximum NDVI, the input for circle (pivot) detection."""
    return col.select("ndvi").max().rename("ndvi_max")


def monthly_median(col: ee.ImageCollection, year: int, band: str = "ndvi") -> ee.Image:
    """12-band image of monthly medians (band names m01..m12)."""
    imgs = []
    for m in range(1, 13):
        start = ee.Date.fromYMD(year, m, 1)
        sub = col.filterDate(start, start.advance(1, "month")).select(band)
        imgs.append(sub.median().rename(f"m{m:02d}"))
    return ee.Image.cat(imgs)


def harmonic_features(
    col: ee.ImageCollection, band: str = "ndvi", n_harmonics: int = 3
) -> ee.Image:
    """Least-squares harmonic fit per pixel.

    Returns constant, trend and cos/sin coefficients plus amplitude per harmonic.
    Alfalfa (6 to 9 cuts a year in Arizona) loads on higher harmonics than wheat.
    """

    def _add_terms(img: ee.Image) -> ee.Image:
        t = ee.Date(img.get("system:time_start")).difference(ee.Date("2000-01-01"), "year")
        terms = [ee.Image(1).rename("constant"), ee.Image(t).float().rename("t")]
        for k in range(1, n_harmonics + 1):
            w = 2 * math.pi * k
            terms.append(ee.Image(t).multiply(w).cos().rename(f"cos{k}"))
            terms.append(ee.Image(t).multiply(w).sin().rename(f"sin{k}"))
        return img.select(band).addBands(ee.Image.cat(terms)).float()

    indep = ["constant", "t"] + [
        f"{p}{k}" for k in range(1, n_harmonics + 1) for p in ("cos", "sin")
    ]
    fit = (
        col.map(_add_terms)
        .select([*indep, band])
        .reduce(ee.Reducer.linearRegression(numX=len(indep), numY=1))
    )
    coef = fit.select("coefficients").arrayProject([0]).arrayFlatten([indep])
    amps = [
        coef.select(f"cos{k}").hypot(coef.select(f"sin{k}")).rename(f"amp{k}")
        for k in range(1, n_harmonics + 1)
    ]
    return coef.addBands(amps)

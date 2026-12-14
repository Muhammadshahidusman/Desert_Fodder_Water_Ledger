"""Baseline circle detection on a max-NDVI raster with the Hough transform.

Works on a numpy array so it can be unit tested without Earth Engine. Feed it a
max-NDVI tile exported at 30 m (HLS) or 10 m (Sentinel-2).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from skimage.feature import canny
from skimage.transform import hough_circle, hough_circle_peaks


@dataclass(frozen=True)
class Circle:
    row: float
    col: float
    radius_px: float
    score: float


def detect_circles(
    ndvi_max: np.ndarray,
    pixel_size_m: float,
    *,
    min_radius_m: float = 150,
    max_radius_m: float = 900,
    radius_step_px: int = 1,
    min_ndvi: float = 0.45,
    canny_sigma: float = 2.0,
    max_peaks: int = 500,
    threshold: float = 0.35,
) -> list[Circle]:
    """Detect circular fields.

    1. Binarise vegetation (NDVI >= min_ndvi) so desert background is flat.
    2. Canny edges, Hough circle accumulator across the radius range.
    3. Keep peaks above `threshold` (fraction of a perfect circle's edge votes).
    """
    arr = np.nan_to_num(ndvi_max.astype("float32"), nan=0.0)
    veg = (arr >= min_ndvi).astype("float32")
    edges = canny(veg, sigma=canny_sigma)

    r_min = max(3, round(min_radius_m / pixel_size_m))
    r_max = max(r_min + 1, round(max_radius_m / pixel_size_m))
    radii = np.arange(r_min, r_max + 1, radius_step_px)

    acc = hough_circle(edges, radii)
    scores, cx, cy, rr = hough_circle_peaks(
        acc,
        radii,
        min_xdistance=r_min,
        min_ydistance=r_min,
        threshold=threshold,
        total_num_peaks=max_peaks,
    )
    return [
        Circle(float(y), float(x), float(r), float(s))
        for s, x, y, r in zip(scores, cx, cy, rr, strict=True)
    ]


def circle_vegetation_fraction(ndvi_max: np.ndarray, c: Circle, min_ndvi: float = 0.45) -> float:
    """Share of pixels inside the circle that are vegetated; filters false circles."""
    yy, xx = np.ogrid[: ndvi_max.shape[0], : ndvi_max.shape[1]]
    inside = (yy - c.row) ** 2 + (xx - c.col) ** 2 <= c.radius_px**2
    if not inside.any():
        return 0.0
    return float((np.nan_to_num(ndvi_max[inside]) >= min_ndvi).mean())


def circle_ring_fraction(
    ndvi_max: np.ndarray, c: Circle, min_ndvi: float = 0.45, inner: float = 1.1, outer: float = 1.3
) -> float:
    """Vegetated share of the annulus just outside the circle (inner*r to outer*r).

    A real pivot has bare or different ground around it; a circle fitted inside a large
    field or at a rectangle corner has vegetation on both sides of its edge.
    """
    yy, xx = np.ogrid[: ndvi_max.shape[0], : ndvi_max.shape[1]]
    d2 = (yy - c.row) ** 2 + (xx - c.col) ** 2
    ring = (d2 > (inner * c.radius_px) ** 2) & (d2 <= (outer * c.radius_px) ** 2)
    if not ring.any():
        return 1.0
    return float((np.nan_to_num(ndvi_max[ring]) >= min_ndvi).mean())


def suppress_overlaps(circles: list[Circle], max_centre_ratio: float = 0.8) -> list[Circle]:
    """Greedy non-maximum suppression: drop a circle whose centre is closer than
    max_centre_ratio * (r1 + r2) to a higher-scoring kept circle. Pivots do not overlap."""
    kept: list[Circle] = []
    for c in sorted(circles, key=lambda k: -k.score):
        if all(
            (c.row - k.row) ** 2 + (c.col - k.col) ** 2
            >= (max_centre_ratio * (c.radius_px + k.radius_px)) ** 2
            for k in kept
        ):
            kept.append(c)
    return kept

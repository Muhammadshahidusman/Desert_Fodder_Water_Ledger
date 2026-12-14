import numpy as np

from dfwl.pivots.hough import circle_vegetation_fraction, detect_circles


def _synthetic(shape=(200, 200), centres=((60, 60), (140, 130)), r=25):
    img = np.full(shape, 0.08, dtype="float32")
    yy, xx = np.ogrid[: shape[0], : shape[1]]
    for cy, cx in centres:
        img[(yy - cy) ** 2 + (xx - cx) ** 2 <= r**2] = 0.75
    return img


def test_detects_two_pivots():
    img = _synthetic()
    circles = detect_circles(
        img, pixel_size_m=30, min_radius_m=600, max_radius_m=900, threshold=0.5
    )
    assert len(circles) >= 2
    found = {(round(c.row / 10), round(c.col / 10)) for c in circles[:2]}
    assert (6, 6) in found and (14, 13) in found
    for c in circles[:2]:
        assert abs(c.radius_px - 25) <= 2
        assert circle_vegetation_fraction(img, c) > 0.9

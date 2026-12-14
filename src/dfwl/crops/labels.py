"""Field-year labels from USDA CDL (TRD 4.3). No manual labels, no `ee` imports.

Rules, in order:
1. Crop or fallow CDL code and max NDVI below `fallow_max_ndvi` -> fallow (nothing grew).
2. CDL majority class covering less than `min_label_fraction` -> excluded (mixed field).
3. CDL code in `fallow_codes` -> fallow.
4. CDL code in `perennial_codes` -> perennial_fodder.
5. CDL code in `check_codes` (other hay) -> excluded from training, kept for reporting.
6. Non-crop CDL codes (forest, shrub, water, urban...) -> excluded.
7. Any other crop code -> seasonal_crop.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from dfwl.config import settings

PERENNIAL = "perennial_fodder"
SEASONAL = "seasonal_crop"
FALLOW = "fallow"
CLASSES = [PERENNIAL, SEASONAL, FALLOW]
CHECK = "check_other_hay"


def _cfg() -> dict:
    crops = dict(settings()["crops"])
    inactive = set(settings()["reference"]["csb_inactive_codes"])
    crops["noncrop_codes"] = sorted(inactive - set(crops["fallow_codes"]))
    return crops


def label_field_years(
    cdl_code: pd.Series, cdl_fraction: pd.Series, ndvi_max: pd.Series
) -> pd.Series:
    """Vectorised label per field-year. Returns class name or NA (excluded)."""
    c = _cfg()
    code = pd.to_numeric(cdl_code, errors="coerce")
    frac = pd.to_numeric(cdl_fraction, errors="coerce")
    nmax = pd.to_numeric(ndvi_max, errors="coerce")
    out = pd.Series(pd.NA, index=code.index, dtype="object")

    crop = ~code.isin(c["noncrop_codes"]) & code.notna()
    out[crop] = SEASONAL
    out[code.isin(c["check_codes"])] = CHECK
    out[code.isin(c["perennial_codes"])] = PERENNIAL
    out[code.isin(c["fallow_codes"])] = FALLOW
    out[frac < c["min_label_fraction"]] = pd.NA
    out[(nmax < c["fallow_max_ndvi"]) & crop] = FALLOW
    return out


def training_mask(labels: pd.Series) -> np.ndarray:
    """True where the label is one of the 3 training classes."""
    return labels.isin(CLASSES).to_numpy()

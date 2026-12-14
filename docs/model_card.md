# Model card (fill in at Week 7)

## Models
1. Pivot detector: Hough baseline; U-Net or Mask R-CNN (optional `dl` extra).
2. Crop classifier: perennial_fodder / seasonal_crop / fallow (LightGBM on phenology, AlphaEarth embeddings, or both).
3. ET model: Kc(NDVI) x ETo, calibrated on OpenET.

## Training data
Arizona and California CDL years, OpenET monthly ensemble. List years and counts.

## Evaluation
* Spatially blocked CV (20 km blocks), temporal hold-out year 2024, Imperial County spatial hold-out.
* Saudi transfer: agreement with FTW boundaries, ESA WorldCereal, Sentinel-1 cut detection, Lopez Valencia et al. 2020 and GRACE. No field-level ground truth; no manual labels.

## Intended use
Water-productivity analytics and policy scenario analysis. Not for enforcement
against individual farms without field verification.

## Limitations
Fill in: domain shift US to Saudi, dust and haze, efficiency assumption, missing ban boundary.

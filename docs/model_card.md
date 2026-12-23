# Model card: Desert Fodder Water Ledger

Status: models implemented and tested on synthetic data. Metrics below are filled from
`outputs/tables/` once the Earth Engine exports have run. No number is reported before
it is computed.

## Models
1. **Pivot detector.** Hough circle transform on seasonal max-NDVI (HLS, 30 m):
   NDVI >= 0.45 mask, Canny edges, radius 250 to 900 m, peak threshold 0.35. A circle
   is kept if its vegetated share is >= 0.5 and exceeds the share in the ring 1.1r to
   1.3r by >= 0.5, then overlapping circles are suppressed. Radius and contrast were
   tuned on La Paz 2023 only (`dfwl tune-pivots`). Tiled with overlap. Optional U-Net
   only if Hough F1 < 0.90 (PRD F4).
2. **Crop classifier.** LightGBM (400 trees, learning rate 0.05, seed 42), classes
   `perennial_fodder`, `seasonal_crop`, `fallow`. Feature sets: A phenology and
   harmonics from 10-day NDVI composites, B AlphaEarth 64-band annual embedding,
   C both. The set with the best spatial-CV macro F1 is used for Saudi prediction.
   Baseline: green fraction >= 0.7 and >= 4 NDVI peaks a year.
3. **ET model.** ETa = clip(a x NDVI + b, 0, 1.25) x ETo, fitted on monthly field
   means against the OpenET ensemble. Saudi ETo from ERA5-Land (FAO-56 Penman-Monteith).

## Training data (no manual labels)
* Fields: USDA Crop Sequence Boundaries 2018-2025 polygons of 5 to 260 ha in La Paz and
  Maricopa (Arizona) and Imperial (California), at most 6,000 per county, sampled to
  keep alfalfa.
* Labels: CDL majority class per field-year covering >= 70% of the field. CDL 36 is
  perennial fodder, 61 is fallow, other crops are seasonal. CDL 37 (other hay) is held
  out and reported. Any crop field-year with max NDVI < 0.3 is fallow.
* Years: training 2019 to 2023, temporal hold-out 2024.
* Counts per class, La Paz and Maricopa 2019 to 2023 (spatial CV): 17,605 perennial
  fodder, 7,051 seasonal, 5,125 fallow; 29,781 field-years. Imperial hold-out: 13,545,
  8,017 and 1,264.

## Evaluation
| Metric | Target | Result |
|---|---|---|
| Pivot F1 at IoU >= 0.5 vs FTW, Arizona 2023 (La Paz tuned, Maricopa) | >= 0.90 | 0.30 and 0.30 (target missed) |
| Pivot F1 vs FTW, Imperial hold-out 2023 | reported | 0.00 (FTW circles below min radius) |
| Pivot F1 vs FTW, Saudi AOIs 2024 and 2025 (agreement) | >= 0.85 | 0.60 to 0.73 (missed) |
| Crop macro F1, 20 km spatial block CV (feature set C) | >= 0.85 | 0.896 (std 0.014) |
| Crop macro F1, Imperial County hold-out | >= 0.80 | 0.869 (22,826 field-years) |
| Crop macro F1, 2024 temporal hold-out | reported | 0.939 |
| Annual ET RMSE / mean OpenET ET, leave-one-county-out | <= 15% | La Paz 16.5% and Maricopa 15.3% (missed), Imperial 13.7% |
| Saudi optical vs Sentinel-1 perennial agreement | >= 85% | 32.4% to 43.8%, kappa -0.196 to -0.093 (missed) |
| Saudi WorldCereal 2021 winter cereals not mapped perennial | >= 90% | Tabuk 90.0%, Hail 86.3%, Al Jawf 85.4%, Wadi Ad-Dawasir 76.2% (3 of 4 missed) |
| Al Jawf pivot count vs Lopez Valencia et al. (2020) | within 15% | 3,749 (2017) vs more than 5,000 (2015): -25.0% (missed) |

Saudi Arabia: no field-level ground truth exists; accuracy there is estimated from
agreement with independent datasets (`agreement_<region>.csv`): pivot F1 against Fields
of The World circular fields, WorldCereal 2021 winter-cereal consistency, optical vs
Sentinel-1 cut-count agreement and Cohen's kappa, Al Jawf pivot count against Lopez
Valencia et al. (2020), and the GRACE/GRACE-FO storage trend.

## Intended use
Water-productivity analytics and policy scenario analysis at regional level. Not for
enforcement against individual farms. The app shows a 5 km grid, not single fields.

## Limitations
* **Pivot reference.** CSB keeps only 7 to 44 circles per county, so the US reference is
  Fields of The World (FTW, ADR-0004, owner to confirm). FTW is a model output: pivot F1
  is agreement with FTW. Recall uses FTW circles (circularity >= 0.85); precision uses
  all FTW fields of 5 to 260 ha (a pivot inside a square field still has IoU 0.785).
* **Pivot detector misses the PRD target.** US F1 0.30 is far below 0.90. Pivots under
  250 m radius (about 20 ha) are not detected; Imperial's FTW circles are mostly smaller.
  Areas step with whole 30 m pixels of radius. A U-Net (PRD F4) is the planned upgrade.
* **Domain shift.** Arizona alfalfa is cut 6 to 9 times a year; Saudi alfalfa is often
  cut 8 to 10 times. Dust and haze differ. Agreement checks, not accuracy, cover this.
* **Irrigation efficiency.** Volumes use 0.85 with sensitivity at 0.75 and 0.90.
* **Ban boundary.** The legal sedimentary-shelf boundary is not published as open GIS.
  AOIs are regional study windows.
* **One post-ban season.** Before/after comparisons with one season after November 2026
  are preliminary.
* **SAR cut proxy disagrees with the classifier.** Kappa is below 0 in all 4 regions. The proxy counts VH drops of 2 dB or more between 12-day windows and was never
  calibrated: US tables carry no VH, so its skill against CDL is unknown. Irrigation wets
  the soil and moves VH too. Treat this check as inconclusive, not as evidence for or
  against the classifier.
* **ET model.** Kc = 0.903 x NDVI + 0.093 from OpenET in the US, applied with ERA5-Land
  ETo in Saudi Arabia. Saudi volumes have no direct check.
* **GRACE** resolves about 300 km. It gives regional context, not field validation.

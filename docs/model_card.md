# Model card: Desert Fodder Water Ledger

Status: models implemented and tested on synthetic data. Metrics below are filled from
`outputs/tables/` once the Earth Engine exports have run. No number is reported before
it is computed.

## Models
1. **Pivot detector.** Hough circle transform on seasonal max-NDVI (HLS, 30 m):
   NDVI >= 0.45 mask, Canny edges, radius 150 to 900 m, peak threshold 0.35, circles
   with a vegetated fraction below 0.5 dropped. Tiled with overlap for county-size
   rasters. Optional U-Net only if Hough F1 < 0.90 (PRD F4).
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
* Counts per class: pending (`crop_benchmark.csv`).

## Evaluation
| Metric | Target | Result |
|---|---|---|
| Pivot F1 at IoU >= 0.5 vs circular CSB fields (Arizona) | >= 0.90 | pending; see the CSB caveat below |
| Crop macro F1, 20 km spatial block CV | >= 0.85 | pending |
| Crop macro F1, Imperial County hold-out | >= 0.80 | pending |
| Crop macro F1, 2024 temporal hold-out | reported | pending |
| Annual ET RMSE / mean OpenET ET | <= 15% | pending |

Saudi Arabia: no field-level ground truth exists; accuracy there is estimated from
agreement with independent datasets (`agreement_<region>.csv`): pivot F1 against Fields
of The World circular fields, WorldCereal 2021 winter-cereal consistency, optical vs
Sentinel-1 cut-count agreement and Cohen's kappa, Al Jawf pivot count against Lopez
Valencia et al. (2020), and the GRACE/GRACE-FO storage trend.

## Intended use
Water-productivity analytics and policy scenario analysis at regional level. Not for
enforcement against individual farms. The app shows a 5 km grid, not single fields.

## Limitations
* **CSB as the pivot reference.** CSB polygons follow 30 m CDL pixels and usually hold a
  pivot inside a larger square or merged field. Only 7 (La Paz), 29 (Maricopa) and 44
  (Imperial) CSB polygons pass circularity >= 0.85 and 5 to 260 ha. The US pivot F1
  reference needs a decision before it is reported.
* **Domain shift.** Arizona alfalfa is cut 6 to 9 times a year; Saudi alfalfa is often
  cut 8 to 10 times. Dust and haze differ. Agreement checks, not accuracy, cover this.
* **Irrigation efficiency.** Volumes use 0.85 with sensitivity at 0.75 and 0.90.
* **Ban boundary.** The legal sedimentary-shelf boundary is not published as open GIS.
  AOIs are regional study windows.
* **One post-ban season.** Before/after comparisons with one season after November 2026
  are preliminary.
* **GRACE** resolves about 300 km. It gives regional context, not field validation.

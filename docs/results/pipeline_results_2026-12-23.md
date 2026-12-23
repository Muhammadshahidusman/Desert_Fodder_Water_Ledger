# Crop, ET and water ledger results (2026-12-23)

All 206 feature tables exported (83 crop, 83 ET, 40 ERA5) and the full pipeline re-run.

Saudi Arabia: no field-level ground truth exists. Saudi rows are agreement with
independent datasets, not accuracy.

## Crop classifier (US, CDL labels)
Feature set C won spatial-block CV. Labelled field-years in La Paz and Maricopa 2019 to
2023: 17,605 perennial fodder, 7,051 seasonal, 5,125 fallow. Imperial hold-out: 13,545,
8,017 and 1,264.

| Evaluation | n test | A | B | C | Rule | Target |
|---|---|---|---|---|---|---|
| Spatial-block CV macro F1 | 29,781 | 0.870 | 0.882 | 0.896 | 0.765 | >= 0.85, met |
| 2024 temporal hold-out | 4,310 | 0.925 | 0.934 | 0.939 | 0.816 | reported |
| Imperial County hold-out | 22,826 | 0.832 | 0.826 | 0.869 | 0.804 | >= 0.80, met |

The final model uses set C on 56,917 field-years. A phenology-only fallback (set A)
covers years without an AlphaEarth layer (2026).

## ET model (US, OpenET)
Kc = 0.903 x NDVI + 0.093. Annual RMSE as a share of mean OpenET ET, one county held out:

| Held-out county | n field-years | RMSE mm | Bias mm | R2 | RMSE / mean | Target 15% |
|---|---|---|---|---|---|---|
| La Paz | 14,652 | 155.0 | 48.7 | 0.874 | 16.5% | missed |
| Maricopa | 31,580 | 137.0 | 36.1 | 0.877 | 15.3% | missed |
| Imperial | 35,998 | 139.5 | -37.6 | 0.822 | 13.7% | met |

The Arizona counties miss the target by 0.3 and 1.5 points.

## Saudi agreement checks

| Check | Al Jawf | Tabuk | Hail | Wadi Ad-Dawasir | Target |
|---|---|---|---|---|---|
| Pivots vs FTW 2024, mixed F1 | 0.685 | 0.726 | 0.605 | 0.660 | >= 0.85 |
| WorldCereal 2021 winter cereals not perennial | 85.4% | 90.0% | 86.3% | 76.2% | >= 90% |
| Optical vs Sentinel-1 perennial agreement | 32.4% | 36.9% | 43.8% | 35.9% | >= 85% |
| Cohen's kappa, optical vs Sentinel-1 | -0.196 | -0.137 | -0.093 | -0.109 | reported |

Only Tabuk meets the WorldCereal target. No region meets the FTW or Sentinel-1 targets.

Al Jawf count: 3,749 fields mapped in 2017, against "more than 5,000" in 2015 (Lopez
Valencia et al. 2020). Difference -25.0%; target within 15%. Their study area may be
larger than this AOI, and 5,000 is a lower bound.

The Sentinel-1 proxy has never been calibrated (no VH in the US tables). A negative
kappa means it disagrees with the classifier, but it does not show which one is wrong.

## Water ledger (gross irrigation = ET / 0.85, rainfall ignored)

| Region | 2017 mcm | 2024 mcm | 2026 mcm | Change 2017 to 2026 | Perennial share 2026 |
|---|---|---|---|---|---|
| Al Jawf | 1,778.6 | 1,754.8 | 1,063.3 | -40.2% | 69% |
| Tabuk | 390.0 | 285.4 | 211.0 | -45.9% | 73% |
| Hail | 834.5 | 578.3 | 477.2 | -42.8% | 70% |
| Wadi Ad-Dawasir | 1,073.6 | 847.6 | 732.3 | -31.8% | 77% |
| All 4 | 4,076.7 | 3,466.1 | 2,483.8 | -39.1% | 72% |

Perennial fodder volume, 2017 to 2026: Al Jawf 1,613.1 to 735.9 mcm (-54%), Tabuk 327.0
to 153.4 (-53%), Hail 647.1 to 333.3 (-48%), Wadi Ad-Dawasir 740.8 to 566.8 (-23%).
Wadi Ad-Dawasir perennial volume rose from 447.3 mcm in 2025 to 566.8 in 2026.

These are model estimates. 2026 is mapped before the ban takes effect on 2026-11-16, so
the change is not a ban effect.

Cross-check: Lopez Valencia et al. report about 5.5 billion m3 abstraction for Al Jawf in
2015. This ledger gives 1.78 billion m3 for the Al Jawf AOI in 2017, about 0.47 million m3
per field against about 1.1 million m3 in the paper. The areas differ, but the gap
suggests the ledger may be low. The likely cause is Kc from Arizona NDVI applied to
Saudi fields.

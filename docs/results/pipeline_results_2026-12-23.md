# Crop, ET and water ledger results (preliminary, 2026-12-23)

Preliminary. Exports still missing on 2026-12-23: all Wadi Ad-Dawasir tables (28), Hail
2026 crop features (1), and 21 of 24 Imperial tables. Numbers below will be re-run when
they arrive.

Saudi Arabia: no field-level ground truth exists. Saudi rows are agreement with
independent datasets, not accuracy.

## Crop classifier (US, CDL labels)
Feature set C won spatial-block CV. Labelled field-years in La Paz and Maricopa 2019 to
2023: 17,605 perennial fodder, 7,051 seasonal, 5,125 fallow.

| Evaluation | A | B | C | Rule | Target |
|---|---|---|---|---|---|
| Spatial-block CV macro F1 | 0.870 | 0.882 | 0.896 | 0.765 | >= 0.85 |
| 2024 temporal hold-out | 0.925 | 0.934 | 0.939 | 0.816 | reported |
| Imperial hold-out (1,648 field-years) | 0.770 | 0.746 | 0.814 | 0.790 | >= 0.80 |

The final model uses set C on 35,739 field-years. A phenology-only fallback (set A)
covers years without an AlphaEarth layer (2026).

## ET model (US, OpenET)
Kc = 0.901 x NDVI + 0.088. Annual RMSE as a share of mean OpenET ET, one county held out:

| Held-out county | n field-years | RMSE mm | Bias mm | R2 | RMSE / mean | Target |
|---|---|---|---|---|---|---|
| La Paz | 14,652 | 154.0 | 37.6 | 0.876 | 16.4% | missed |
| Maricopa | 31,580 | 132.3 | 21.9 | 0.885 | 14.8% | met |
| Imperial | 6,000 | 134.3 | -33.6 | 0.823 | 13.7% | met |

## Saudi agreement checks

| Check | Al Jawf | Tabuk | Hail | Target |
|---|---|---|---|---|
| Pivots vs FTW 2024, mixed F1 | 0.685 | 0.726 | 0.605 | >= 0.85 |
| WorldCereal 2021 winter cereals not perennial | 85.7% | 90.2% | 87.8% | >= 90% |
| Optical vs Sentinel-1 perennial agreement | 32.9% | 36.8% | 43.2% | >= 85% |
| Cohen's kappa, optical vs Sentinel-1 | -0.200 | -0.141 | -0.108 | reported |

Al Jawf count: 3,749 fields mapped in 2017, against "more than 5,000" in 2015 (Lopez
Valencia et al. 2020). Difference -25.0%; target within 15%. Their study area may be
larger than this AOI, and 5,000 is a lower bound.

The Sentinel-1 proxy has never been calibrated (no VH in the US tables). A negative
kappa means it disagrees with the classifier, but it does not show which one is wrong.

## Water ledger (gross irrigation = ET / 0.85, rainfall ignored)

| Region | 2017 mcm | 2024 mcm | 2026 mcm | Perennial share 2026 |
|---|---|---|---|---|
| Al Jawf | 1,761.3 | 1,737.2 | 1,050.7 | 70% |
| Tabuk | 386.5 | 282.4 | 209.0 | 73% |
| Hail | 825.9 | 570.8 | 2026 missing | 2025: 61% |

Perennial fodder volume fell from 2017 to 2026 by 54% in Al Jawf (1,585.1 to 736.3 mcm)
and by 53% in Tabuk (322.2 to 151.8 mcm). Hail fell 51% from 2017 to 2025 (628.2 to
307.3 mcm). These are model estimates. 2026 is mapped before the ban takes effect on
2026-11-16, so the change is not a ban effect.

Cross-check: Lopez Valencia et al. report about 5.5 billion m3 abstraction for Al Jawf in
2015. This ledger gives 1.76 billion m3 for the Al Jawf AOI in 2017, about 0.47 million m3
per field against about 1.1 million m3 in the paper. The areas differ, but the gap
suggests the ledger may be low. The likely cause is Kc from Arizona NDVI applied to
Saudi fields.

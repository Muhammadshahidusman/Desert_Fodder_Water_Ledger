# Pivot detection results (2026-12-22)

Detector: tiled Hough on HLS max-NDVI (30 m), min radius 250 m, ring contrast 0.5,
NMS (config/settings.yaml `pivots`). Tuned on La Paz 2023 only.

Reference: Fields of The World (FTW) 2024 and 2025, nearest year. FTW is a model
output, so every number below is agreement with FTW, not accuracy. No field-level
ground truth exists for Saudi Arabia.

Metrics at IoU >= 0.5. Recall: share of circular FTW fields (circularity >= 0.85,
5 to 260 ha) matched. Precision: share of detections that match any FTW field in
5 to 260 ha. F1 combines the two.

## Same-year agreement (detection year = FTW year)

| AOI | Year | Detected | FTW circles | Matched | Recall | Precision | F1 | Area error % |
|---|---|---|---|---|---|---|---|---|
| az_la_paz (tuned) | 2023 vs 2024 | 70 | 22 | 7 | 0.32 | 0.29 | 0.30 | 11.5 |
| az_maricopa | 2023 vs 2024 | 162 | 56 | 18 | 0.32 | 0.28 | 0.30 | 10.2 |
| ca_imperial (hold-out) | 2023 vs 2024 | 93 | 56 | 0 | 0.00 | 0.43 | 0.00 | n/a |
| sa_al_jawf | 2024 | 4,009 | 675 | 479 | 0.71 | 0.66 | 0.69 | 8.5 |
| sa_al_jawf | 2025 | 3,404 | 595 | 377 | 0.63 | 0.61 | 0.62 | 6.5 |
| sa_tabuk | 2024 | 927 | 400 | 321 | 0.80 | 0.66 | 0.73 | 9.2 |
| sa_tabuk | 2025 | 813 | 364 | 279 | 0.77 | 0.68 | 0.72 | 11.5 |
| sa_hail | 2024 | 2,882 | 2,294 | 1,262 | 0.55 | 0.67 | 0.61 | 16.1 |
| sa_hail | 2025 | 2,616 | 2,249 | 1,220 | 0.54 | 0.68 | 0.60 | 16.9 |
| sa_wadi_ad_dawasir | 2024 | 2,524 | 917 | 610 | 0.67 | 0.65 | 0.66 | 9.9 |
| sa_wadi_ad_dawasir | 2025 | 2,336 | 838 | 580 | 0.69 | 0.60 | 0.64 | 11.6 |

Imperial: FTW circles have median 10.8 ha (radius 186 m), below the 250 m minimum
radius, so most cannot be matched. Not retuned (hold-out).

## Detected pivots per year (Saudi AOIs)

| AOI | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| sa_al_jawf | 3,749 | 3,737 | 3,475 | 3,177 | 3,456 | 3,718 | 4,074 | 4,009 | 3,404 | 3,167 |
| sa_tabuk | 1,072 | 1,059 | 928 | 861 | 978 | 993 | 1,003 | 927 | 813 | 693 |
| sa_hail | 3,026 | 3,117 | 2,823 | 2,613 | 2,750 | 2,986 | 3,093 | 2,882 | 2,616 | 2,461 |
| sa_wadi_ad_dawasir | 2,966 | 2,940 | 2,715 | 2,674 | 2,756 | 2,842 | 2,874 | 2,524 | 2,336 | 2,267 |

Notes:
* A pivot is detected only if it is vegetated in that year's max-NDVI, so counts track
  active pivots, not installed ones.
* Counts fall in all 4 AOIs from 2023 or 2024 to 2026. The 2026 composite ends at the
  export date and the ban starts 2026-11-16, so the drop cannot be read as a ban effect.
* Literature: Lopez Valencia et al. 2020 report more than 5,000 pivots in Al Jawf in
  2015. Detected: 3,167 to 4,074 in 2017 to 2026. FTW keeps 595 to 675 circles.
* Years before 2024 are scored against FTW 2024 (stable pivots assumed); scores for those
  years are in outputs/tables/pivot_score_<aoi>_<year>.json.

## Active pivot area and turnover (`dfwl pivot-summary`)

Area = sum of detected circle areas (UTM). Radii are whole 30 m pixels, so single-pivot
areas step by about 7% (median stays 47.8 ha in Al Jawf). Kept = centre inside a pivot of
the previous year; new and lost are relative to the previous year.

| AOI | 2017 area ha | 2023 area ha | 2026 area ha | 2026 vs 2023 | Lost 2024 to 2025 |
|---|---|---|---|---|---|
| sa_al_jawf | 182,237 | 194,031 | 141,286 | -27% | 1,035 |
| sa_tabuk | 43,179 | 39,161 | 25,067 | -36% | 206 |
| sa_hail | 90,397 | 84,624 | 63,205 | -25% | 807 |
| sa_wadi_ad_dawasir | 109,724 | 104,345 | 80,119 | -23% | 531 |

All 4 AOIs lose active pivot area from 2023 to 2026 (-23% to -36%). 2025 has the largest
losses in Al Jawf, Tabuk and Hail. Detection only, so the cause (rotation, fallowing ahead
of the ban, water limits) is not identified; the crop classifier step addresses it.

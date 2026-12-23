# Counting the water behind desert fodder: an open-data GeoAI ledger

## The question
Saudi Arabia grows alfalfa and Rhodes grass under center pivots that draw on fossil
groundwater. These perennial fodder crops use water all year. From 2026-11-16, their
cultivation is banned on the sedimentary shelf. Policy teams need answers to three
questions. How many pivots are active? Which of them grow perennial fodder? How much
water do they use, and how has that changed?

This project builds a regional water ledger to answer those questions. It uses open data
only. It trains and checks every model in Arizona and California, where ground truth
exists. It then transfers the models to four Saudi regions: Al Jawf, Tabuk, Hail and
Wadi Ad-Dawasir. The framing is water productivity at regional scale. The project never
names farm owners and never targets individual farms. The app aggregates results to a
5 km grid.

One rule shapes every result below. No field-level ground truth exists for Saudi
Arabia. Saudi numbers are agreement with independent datasets, not accuracy.

## Why train in the US
Arizona and California have what Saudi Arabia lacks: open, field-level labels. The USDA
Cropland Data Layer (CDL) gives a crop class per 30 m pixel every year. OpenET gives
monthly field evapotranspiration (ET) from an ensemble of six satellite models. Fields
of The World (FTW) gives field boundaries. La Paz and Maricopa counties in Arizona are
the training regions. Imperial County in California is a spatial hold-out. It never
enters model selection. The year 2024 is a temporal hold-out.

The US desert counties are a fair proxy. They are hot, dry and irrigated, and alfalfa is
their main perennial crop. They are not identical: Saudi alfalfa is often cut more times
a year, and dust and haze differ. The Saudi agreement checks exist to catch the
differences that matter.

## Data
All inputs are open and listed with licences in `docs/data_licences.md`. Rasters come
through Google Earth Engine:

* Harmonized Landsat Sentinel-2 (HLS v2.0, 30 m) for NDVI.
* Sentinel-1 GRD for radar backscatter.
* AlphaEarth annual 64-band embeddings.
* USDA CDL, OpenET, gridMET, ERA5-Land, CHIRPS, GRACE/GRACE-FO, ESA WorldCereal 2021.

Vector references come from FTW (2024 and 2025 predictions) and USDA Crop Sequence
Boundaries. In total, 21 Earth Engine datasets are checked by `dfwl check-assets`.

The heavy work runs as Earth Engine batch exports. Each export is a per-field table:

* crop features (fy), with 10-day NDVI composites, embeddings, and, outside the US,
  Sentinel-1 and WorldCereal columns;
* monthly ET;
* daily ERA5-Land weather.

The final run used 206 tables: 83 crop, 83 ET and 40 weather. Everything after export is
plain Python (numpy, pandas, GeoPandas, LightGBM) and runs offline. It has 60 tests.

## Stage 1: finding the pivots
A pivot shows as a bright green disk on a seasonal maximum NDVI image. The detector runs
a Hough circle transform on HLS max-NDVI at 30 m:

1. Mask pixels with NDVI of 0.45 or more.
2. Find Canny edges.
3. Search radii from 250 to 900 m, keeping peaks above 0.35.

Hough alone finds circles everywhere. The first version found 1,929 circles in La Paz,
nearly all false. Two filters fixed this. A ring-contrast test keeps a circle only if
its vegetated share exceeds the share in the ring from 1.1 to 1.3 radii by at least 0.5.
Non-maximum suppression then removes overlapping circles. The radius and contrast
thresholds were tuned on La Paz 2023 only.

The scoring needed care. USDA Crop Sequence Boundaries hold only 7 to 44 circular fields
per county, too few to score. FTW was used instead. A detected pivot often sits inside a
square FTW field, where the best possible IoU is 0.785. So recall is measured against
circular FTW fields (circularity of 0.85 or more). Precision is measured against all FTW
fields of 5 to 260 ha. The F1 reported here combines the two at IoU 0.5.

Results:

| Region | Role | F1 |
|---|---|---|
| La Paz 2023 | tuning | 0.30 |
| Maricopa 2023 | training | 0.30 |
| Imperial 2023 | hold-out | 0.00 |

The PRD target was 0.90, so the detector misses it by a wide margin. Imperial fails for
a clear reason: its FTW circles have a median area of 10.8 ha, a radius of about 186 m,
below the 250 m minimum. The radius limit was not lowered after seeing Imperial, since
that would leak the hold-out into tuning.

In Saudi Arabia the pivots are larger and cleaner. Agreement with FTW 2024 was:

| Region | F1 |
|---|---|
| Al Jawf | 0.685 |
| Tabuk | 0.726 |
| Hail | 0.605 |
| Wadi Ad-Dawasir | 0.660 |

Median area error for matched pivots was 8.5% in Al Jawf. A U-Net is the planned upgrade.

## Stage 2: what each pivot grows
Each field-year gets one of three classes: perennial fodder, seasonal crop, or fallow.
US labels come from the CDL without any manual work:

* the majority class must cover at least 70% of the field;
* CDL alfalfa (36) is perennial fodder;
* CDL fallow (61) is fallow;
* any crop field-year with peak NDVI below 0.3 is also fallow.

The training set held 17,605 perennial, 7,051 seasonal and 5,125 fallow field-years from
2019 to 2023.

Three feature sets competed:

* **A, phenology:** harmonics and peak counts from 10-day NDVI composites. Alfalfa shows
  a saw-tooth of cuts; wheat shows one winter peak.
* **B, AlphaEarth:** the 64-band annual embedding.
* **C:** both A and B.

A simple rule (green most of the year with four or more NDVI peaks) served as baseline.
The classifier is LightGBM.

Validation used 20 km spatial blocks, never random pixel folds. Neighbouring fields
share soils, water and farm practice, so random folds overstate skill.

| Evaluation | A | B | C | Rule |
|---|---|---|---|---|
| Spatial-block CV macro F1 | 0.870 | 0.882 | 0.896 | 0.765 |
| 2024 temporal hold-out | 0.925 | 0.934 | 0.939 | 0.816 |
| Imperial hold-out (22,826 field-years) | 0.832 | 0.826 | 0.869 | 0.804 |

Set C met both PRD targets: 0.85 for spatial CV and 0.80 for Imperial. AlphaEarth
embeddings alone did slightly worse than phenology on Imperial. Combined, they gained
3.7 points there. AlphaEarth has no 2026 layer yet, so 2026 uses a phenology-only
fallback model.

## Stage 3: how much water
The ET model is deliberately simple, so it can transfer. A crop coefficient (Kc) is a
linear function of NDVI, and actual ET is Kc times reference ET (ETo). Fitted on all US
field-months against OpenET:

Kc = 0.903 x NDVI + 0.093

Each county was held out in turn:

| Held-out county | RMSE / mean annual ET | Bias |
|---|---|---|
| La Paz | 16.5% | +48.7 mm |
| Maricopa | 15.3% | +36.1 mm |
| Imperial | 13.7% | -37.6 mm |

The PRD target was 15%. Two of three counties miss it, by 0.3 and 1.5 points. The figure
`outputs/figures/et_heldout_annual.png` shows the scatter per county.

In Saudi Arabia, ETo comes from ERA5-Land through FAO-56 Penman-Monteith. The ledger
converts ET to gross irrigation: 1 mm over 1 ha is 10 m3. It divides by an application
efficiency of 0.85, with 0.75 and 0.90 as sensitivity cases. Rainfall is ignored in this
hyper-arid setting.

## Saudi agreement checks
Four independent checks stand in for ground truth.

| Check | Al Jawf | Tabuk | Hail | Wadi Ad-Dawasir | Target |
|---|---|---|---|---|---|
| WorldCereal 2021 winter cereals not mapped perennial | 85.4% | 90.0% | 86.3% | 76.2% | >= 90% |
| Optical vs Sentinel-1 perennial agreement | 32.4% | 36.9% | 43.8% | 35.9% | >= 85% |

* **WorldCereal 2021:** only Tabuk meets the target. Wadi Ad-Dawasir has the most
  conflict with WorldCereal.
* **Sentinel-1 cut counts:** a field counts as perennial on radar if its VH backscatter
  drops by 2 dB or more at least four times a year. Agreement with the optical
  classifier is low, and Cohen's kappa is below zero everywhere. This needs a careful
  reading. The radar proxy was never calibrated: the US tables carry no VH, so its skill
  against CDL is unknown. Irrigation also wets the soil and moves VH. The check is
  inconclusive. It does not show which side is wrong.
* **Literature:** Lopez Valencia et al. (2020) counted more than 5,000 fields in Al Jawf
  in 2015. This project maps 3,749 in 2017, 25.0% fewer. Their study area may be larger,
  and their count is a lower bound.
* **GRACE/GRACE-FO:** water storage fell from 2002 to 2024 in all four regions, by 0.57
  to 1.23 cm per year. At about 300 km resolution, this is regional context only.

## The ledger
Estimated gross irrigation in the four regions fell from 4,076.7 million m3 (mcm) in
2017 to 2,483.8 mcm in 2026, a drop of 39.1%.

| Region | 2017 mcm | 2026 mcm | Change |
|---|---|---|---|
| Al Jawf | 1,778.6 | 1,063.3 | -40.2% |
| Tabuk | 390.0 | 211.0 | -45.9% |
| Hail | 834.5 | 477.2 | -42.8% |
| Wadi Ad-Dawasir | 1,073.6 | 732.3 | -31.8% |

Perennial fodder volume fell further, by 23% in Wadi Ad-Dawasir up to 54% in Al Jawf. It
is still 72% of the 2026 total.

These numbers predate the ban. The 2026 season was mapped before 2026-11-16, so the
decline is not a ban effect. A true before-and-after needs at least the 2027 season.

There is one warning sign. Lopez Valencia et al. report about 5.5 billion m3 abstraction
in Al Jawf in 2015, about 1.1 mcm per field. This ledger gives about 0.47 mcm per field in
2017. The study areas differ, but the gap suggests the ledger runs low. The likely cause
is the Kc model: fitted on Arizona NDVI, it may under-predict ET for dense Saudi alfalfa
under higher ETo.

## What I would do next
1. Replace the Hough detector with a U-Net trained on FTW polygons, to fix the small-pivot
   gap.
2. Calibrate the Sentinel-1 cut proxy in Arizona against CDL, before using it as a Saudi
   check.
3. Cross-check Saudi ET against FAO WaPOR and a thermal model, and refit Kc with a
   per-region ETo correction.
4. Map the 2027 season to measure the ban's first year.

## Engineering notes
The pipeline is a Typer CLI (`dfwl`) managed with uv:

* Earth Engine code lives in one module.
* Everything else is tested offline on synthetic data.
* Thresholds, dates and dataset IDs live in YAML, not code.
* Export commands skip tables already downloaded and can list what is missing. This
  saved a run when one Earth Engine project hit its monthly noncommercial quota.
* Decisions, such as switching the US pivot reference from CSB to FTW, are recorded as
  ADRs in `docs/decisions/`.
* The model card lists every target, including the ones missed.

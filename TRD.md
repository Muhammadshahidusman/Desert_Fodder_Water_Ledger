# Technical Requirements Document: Desert Fodder Water Ledger

| Field | Value |
|---|---|
| Owner | Muhammad Shahid Usman |
| Version | 0.1 (draft) |
| Date | 14 December 2026 |
| Companion | PRD.md (scope, metrics) |

## 1. Architecture

```
            config/*.yaml  (AOIs, dataset IDs, thresholds, years)
                   |
   +---------------v----------------+        Google Earth Engine (server side)
   | dfwl.gee                        |  --->  HLS, S2+CloudScore+, S1, Landsat,
   |  auth / aoi / collections /     |        AlphaEarth, CDL, OpenET, gridMET,
   |  composites / export / assets   |        ERA5-Land, WaPOR, GRACE
   +---------------+----------------+
                   | batch exports (GeoTIFF COG, CSV) -> data/raw
                   v
   +--------------------------------------------------------------+
   | Local science layer (no `ee` imports, fully unit tested)     |
   |  pivots.hough -> pivots.vectorize -> fields GeoParquet        |
   |  crops.phenology + embeddings -> crops.classify (LightGBM)    |
   |  et.eto (FAO-56) + et.kc_model (Kc x ETo, OpenET calibrated)  |
   |  ledger.water_ledger (volumes, regional ledger, scenario)     |
   |  validation.area_accuracy / sampling                          |
   +----------------------------+---------------------------------+
                                v
          outputs/tables/*.parquet, outputs/maps, outputs/figures
                                v
                 app/streamlit_app.py   and   reports
```

Decision record: `docs/decisions/ADR-0001-gee-prototype-cog-production.md`.

## 2. Environment
| Item | Requirement |
|---|---|
| OS | Windows 11 (primary), Linux for CI |
| Python | 3.11 pinned via `.python-version` (supported range 3.11 to 3.12) |
| Package manager | uv; `uv.lock` committed; no pip, no conda |
| Earth Engine | `earthengine-api` >= 1.4, Cloud project registered for EE, `EE_PROJECT` in `.env` |
| Optional extras | `app` (streamlit, folium, streamlit-folium), `dl` (torch, torchgeo, segmentation-models-pytorch) |
| Dev group | pytest, pytest-cov, ruff, mypy, pre-commit, jupyterlab, jupytext |
| Hardware | HP ZBook G5 class laptop is enough; DL training optional on Colab or Kaggle GPU |

Setup:
```powershell
uv python install 3.11
uv sync --all-extras --group dev
copy .env.example .env   # set EE_PROJECT
uv run earthengine authenticate
uv run dfwl check-auth
uv run dfwl check-assets
```

## 3. Configuration contracts
* `config/settings.yaml`: CRSs, scales, train/test/transfer years, ban date, cloud thresholds, pivot radius range, irrigation efficiency, seed.
* `config/aois.yaml`: `training` (TIGER GEOIDs 04012, 04013, 06025) and `transfer` (Saudi bboxes, refined polygons override from `data/external/aois/<id>.geojson`). Each AOI has `utm_epsg` for area and length maths: 32612 (La Paz, Maricopa), 32611 (Imperial), 32637 (Al Jawf, Tabuk, Hail), 32638 (Wadi Ad-Dawasir).
* `config/downloads.yaml`: reference polygons outside Earth Engine (CSB, FTW), read by `dfwl.reference` (ADR-0002).
* `config/datasets.yaml`: `ee_id`, `type`, `licence`, `verified`. Modules call `dfwl.config.dataset_id(key)`; no literal asset IDs in code.

## 4. Data processing specification

### 4.1 Optical time series
* HLS L30 bands B2,B3,B4,B5,B6,B7 and S30 bands B2,B3,B4,B8A,B11,B12 renamed to `blue, green, red, nir, swir1, swir2`.
* Mask Fmask bits 1 (cloud), 2 (adjacent), 3 (shadow), 4 (snow).
* Sentinel-2 SR harmonized masked with Cloud Score+ `cs_cdf >= 0.60`, divided by 10,000.
* Indices: NDVI, EVI, NDMI. HLS bands are already reflectance in Earth Engine (scale factor 1.0, see section 9).
* Agricultural year: October to September.

### 4.2 Pivot detection
* Input: seasonal max-NDVI at 30 m (HLS) or 10 m (S2), exported in UTM.
* Baseline: binarise NDVI >= 0.45, Canny (sigma 2), Hough circles for radius 150 to 900 m, peak threshold 0.35, minimum spacing = minimum radius. Reject circles with vegetated fraction < 0.5.
* DL option (only if Hough F1 < 0.90): U-Net (ResNet-34 encoder) on 256 x 256 chips, trained on auto-labels (Hough circles with >= 70% CDL cropland and circularity > 0.85); spatial split by tile.
* Output: `fields.parquet` with `pivot_id, region, year, radius_m, area_ha, hough_score, geometry` (EPSG:4326 stored, area computed in UTM).
* Reference (no hand labels): USDA Crop Sequence Boundaries polygons in the Arizona AOIs with circularity 4*pi*A/P^2 > 0.85 and area 5 to 260 ha.
* Metric: object F1 at IoU >= 0.5; area error (%).

### 4.3 Crop classification
* Classes: `perennial_fodder` (CDL 36 alfalfa, 37 other hay as check), `seasonal_crop` (CDL 22, 24 and other annuals), `fallow` (CDL 61 or max NDVI < 0.3).
* Label rule: a field gets the CDL class covering >= 70% of its pixels; else excluded.
* Feature set A: per-field phenology (mean, max, min, amplitude, green fraction, cut peaks per year, diff std) plus harmonic coefficients (3 harmonics).
* Feature set B: per-field mean of 64 AlphaEarth bands (A00 to A63).
* Feature set C: A + B. Optional D: Presto or Prithvi-EO-2.0 embeddings.
* Model: LightGBM (400 trees, learning rate 0.05, seed 42); baseline: transparent rule (`green_fraction >= 0.7 and peaks >= 4`).
* Validation: GroupKFold (5 folds) on 20 km spatial blocks; temporal hold-out 2024; spatial hold-out Imperial County.

### 4.4 Evapotranspiration
* US reference ET: gridMET `eto` (mm/day). Outside US: FAO-56 Penman-Monteith from ERA5-Land daily (Tmax, Tmin, dewpoint, net radiation, 10 m wind converted to 2 m) in `dfwl.et.eto`.
* Model: `ETa = clip(a * NDVI + b, 0, 1.25) * ETo`, fitted on monthly field means where ETo > 0.5 mm/day, target OpenET `et_ensemble_mad`.
* Challenger: LightGBM regressor on NDVI, NDMI, ETo, AlphaEarth bands.
* Metrics: RMSE, bias, MAE, R2 at monthly and annual scale; leave-one-county-out.
* Saudi cross-checks: WaPOR v2 AETI dekadal, Landsat thermal SSEBop-style estimate; report the spread as uncertainty.

### 4.5 Water ledger
* `volume_m3 = et_mm_year * area_ha * 10 / efficiency`, efficiency 0.85 (sensitivity 0.75, 0.90). Rainfall ignored where CHIRPS annual < 100 mm; otherwise subtract effective rainfall.
* Aggregation: region x year x crop class: `n_fields, area_ha, volume_m3, volume_mcm, m3_per_ha`.
* Scenario: savings if perennial area switches to seasonal fodder at 9,000 m3/ha reference.
* Ban analysis: baseline mean 2023 to 2025 vs 2027 onward (`ban.first_post_ban_year`). 2026 is pre-ban (see section 9) and reported on its own. A single post-ban season is flagged preliminary.
* Context: GRACE/GRACE-FO terrestrial water storage trend per region (about 300 km resolution, not field level).

### 4.6 Saudi validation (zero manual labels)
No manual labelling is done in this project. Saudi results are validated by agreement
with independent sources, each computed automatically:
* Pivot detection vs Fields of The World 2024 to 2025 global boundaries (CC-BY): keep FTW polygons with circularity > 0.85; object F1 at IoU >= 0.5.
* Crop class vs ESA WorldCereal 2021 seasonal products: share of WorldCereal winter or spring cereal pixels inside fields mapped as `perennial_fodder` (should be low).
* Optical vs radar: Sentinel-1 VH time series per field; count backscatter drops >= 2 dB between consecutive acquisitions as cut events; fields with >= 4 cut events a year are SAR-perennial; report agreement and Cohen's kappa with the optical class.
* Literature: Al Jawf pivot count and abstraction volume vs Lopez Valencia et al. (2020).
* Context: regional GRACE/GRACE-FO storage trend direction vs ledger volume trend.
* Output: `outputs/tables/agreement_<region>.csv`; every report carries the limitation statement from PRD section 9.
* `dfwl.validation.area_accuracy.olofsson` stays in the codebase, unused, for a future field-verified sample.

## 5. Interfaces

### 5.1 CLI (`uv run dfwl ...`)
| Command | Purpose | Status |
|---|---|---|
| `info` | List AOIs and key settings | Implemented |
| `check-auth` | Initialise EE and run a test call | Implemented |
| `check-assets` | Verify every dataset ID and its band names | Implemented, all green |
| `check-hls-scale AOI YEAR` | Raw HLS red percentiles (scale factor) | Implemented |
| `refine-aois` | Saudi AOI polygons from vegetation clusters, edge-ring check | Implemented |
| `fetch-reference` | CSB (US) and FTW (Saudi) circular reference fields | Implemented |
| `grace-trend` | Regional GRACE/GRACE-FO storage trend | Implemented |
| `export-max-ndvi AOI YEAR` | Export max-NDVI COG to Drive | Implemented |
| `detect-pivots TIF AOI YEAR` | Tiled Hough on an exported tile, write fields GeoParquet | Implemented |
| `score-pivots AOI YEAR` | Object F1 at IoU >= 0.5 vs circular reference fields | Implemented |
| `prepare-fields AOI` | Field polygons for feature extraction (CSB or pivots) | Implemented |
| `export-features AOI YEAR` | Field-year and monthly ET tables to Drive (batch) | Implemented |
| `export-era5 AOI YEAR` | AOI-mean daily ERA5-Land plus SRTM elevation | Implemented |
| `train-classifier` | Benchmark A, B, C and rule; save the best model | Implemented |
| `predict` | Saudi crop class and p_perennial per field-year | Implemented |
| `fit-et` / `apply-et` | Kc model with leave-one-county-out scores; Saudi ET | Implemented |
| `report-us` | US metrics against PRD targets (`accuracy_us.csv`) | Implemented |
| `validate-saudi` | Agreement tables (Sentinel-1, WorldCereal, FTW, literature) | Implemented |
| `build-ledger` | Regional ledger, scenario, ban comparison, sensitivity, 5 km grid | Implemented |

Exported tables land in `data/raw/tables/` as `fy_<aoi>_<year>_c<k>.csv`,
`et_<aoi>_<year>_c<k>.csv` and `era5_<aoi>_<year>.csv` (see `dfwl.tables`).

### 5.2 Output schemas
* `outputs/tables/fields.parquet`: `pivot_id, region, year, area_ha, crop_class, p_perennial, et_mm_year, volume_m3, geometry`.
* `outputs/tables/regional_ledger.parquet`: `region, year, crop_class, n_fields, area_ha, volume_m3, volume_mcm, m3_per_ha` (read by the app).
* `outputs/tables/agreement_<region>.csv`: Saudi multi-source agreement table.
* `outputs/tables/accuracy_us.csv`: pivot F1, crop CV and hold-out scores, ET scores.
* `outputs/tables/crop_benchmark.csv`: feature set x evaluation, macro F1 and class counts.
* `outputs/tables/et_scores.csv`: Kc model scores per held-out county, monthly and annual.
* `outputs/tables/ban_comparison.csv`, `switch_scenario.csv`, `efficiency_sensitivity.csv`.
* `outputs/tables/grid_5km.parquet`: app map, fields aggregated to a 5 km grid.
* `outputs/tables/grace_trend.csv`: storage trend per region (cm per year).

## 6. Quality, testing and CI
* Unit tests (offline): config, Hough on synthetic disks, phenology on synthetic saw-tooth vs wheat curves, FAO-56 magnitude, Kc fit, ledger units, Olofsson identities.
* Live tests marked `@pytest.mark.gee`, run only with `RUN_GEE_TESTS=1`.
* `ruff` lint and format, `mypy` advisory, pre-commit hooks (including private-key detection and a 2 MB file limit).
* GitHub Actions: `uv sync`, `ruff check`, `pytest --cov`.
* Reproducibility: fixed seed 42, `uv.lock`, every output produced by a CLI command or a numbered notebook.

## 7. Performance and quotas
* Use batch exports for anything larger than a few thousand features; avoid `getInfo()` on large objects.
* Export tiles per AOI and year; at 30 m an AOI of 100 x 100 km is about 11 million pixels per band.
* Sample features with `sampleRegions` on field centroids or reduced field polygons (`reduceRegions`, scale 30) rather than pixel dumps.

## 8. Security and licensing
* `.env` and service account keys are gitignored; pre-commit `detect-private-key`.
* Every dataset in `docs/data_licences.md`; GADM excluded.
* Earth Engine free tier is non-commercial; keep science code `ee`-free so a COG/STAC backend (Planetary Computer, CDSE) can replace it for paid work.

## 9. Open technical questions
1. Resolved (2026-12-14): HLS v002 in Earth Engine is already reflectance. Bands are
   doubles (-3.2768 to 3.2767). La Paz County 2023 red band, cloud-masked annual median at
   300 m: L30 (453 scenes) p5 0.124, p50 0.200, p95 0.302; S30 (783 scenes) p5 0.122,
   p50 0.198, p95 0.302. `scale_factor` stays 1.0 (`hls.scale_factor` in settings.yaml).
2. Resolved (2026-12-14): all 20 IDs and their bands pass `dfwl check-assets`. OpenET moved to `projects/openet/assets/ensemble/conus/gridmet/monthly/v2_0`.
3. Best proxy for the sedimentary shelf boundary.
4. Whether Saudi alfalfa cut frequency (often 8 to 10 cuts) shifts the phenology thresholds; check against Sentinel-1 cut counts and the literature (no labelled sample exists).
5. CSB as the US pivot reference. CSB 2018-2025 polygons are traced from 30 m CDL pixels.
   After simplifying the perimeter at 30 m, polygons with circularity >= 0.85 and 5 to 260 ha
   number 7 in La Paz (of 5,538 CSB polygons), 29 in Maricopa (of 13,437) and 44 in Imperial
   (of 25,117). Most pivots seem to sit inside square or merged CSB polygons. That is too few
   for a stable F1. Options for Week 2: a relaxed shape rule, FTW polygons in the US, or
   Hough circles confirmed by CDL. Changing the reference changes a PRD metric definition,
   so it needs the owner's approval. Proposed: FTW state files (ADR-0004), default in
   config while the owner decides.
6. FTW Saudi read. HTTP range reads from source.coop failed after 20 minutes (connection
   drops). The full Saudi file (1,454,016,796 bytes) is downloaded once with resume and
   queried locally (`local_path` in config/downloads.yaml).
7. Ban timing (2026-12-14). The ban takes effect on 16 November 2026. The 2026 crop year ended
   in September 2026, so no post-ban season exists yet. PRD F10 says "after (2026 onward)";
   the code uses 2027. Owner to confirm.
8. AlphaEarth has layers for 2017 to 2025 only. 2026 field-years use the phenology-only
   fallback model (`model_set = A_fallback`).
9. ERA5-Land ETo uses the daily mean wind vector, which understates daily mean wind speed,
   and the Kc model is calibrated against gridMET ETo. Compare both ETo sources over
   Arizona before reporting Saudi volumes.
10. CHIRPS gives 140 mm for 2023 over an Al Jawf test box (38.0 to 38.6 E, 29.6 to 30.2 N).
    That is above the 100 mm threshold, so effective rain (0.8 x 140 = 112 mm) is subtracted
    there. Check CHIRPS against a station or ERA5 before reporting volumes.
11. FTW circular fields (2024 / 2025): Al Jawf 675 / 595, Tabuk 400 / 364, Hail 2,294 / 2,249,
    Wadi Ad-Dawasir 917 / 838. Al Jawf is far below the more than 5,000 fields Lopez Valencia
    et al. report for 2015, so the "within 15%" count check is at risk. Years, shape filter and
    study area differ.

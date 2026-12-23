# Product Requirements Document: Desert Fodder Water Ledger

| Field | Value |
|---|---|
| Owner | Muhammad Shahid Usman |
| Version | 0.1 (draft) |
| Date | 14 December 2026 |
| Status | Approved for build |
| Related | TRD.md, research/ (market research report) |

## 1. Summary
Desert Fodder Water Ledger (DFWL) is an open-data GeoAI system that finds every
active center-pivot field in a region, identifies which fields grow perennial
fodder (alfalfa) versus seasonal crops, estimates how much water each field uses,
and rolls this into a regional water ledger. The model is trained and validated in
Arizona, where USDA crop labels and OpenET evapotranspiration provide free ground
truth, and then transferred to Saudi Arabia, where perennial fodder was banned on
the groundwater-rich sedimentary shelf from 16 November 2026.

## 2. Problem
* Agriculture accounts for about 80% of Saudi water use, mostly non-renewable groundwater ([Springer 2026](https://link.springer.com/article/10.1007/s43995-026-00296-4)).
* Estidama estimates perennial fodder consumes about 32,000 m3 per hectare per year; MEWA puts seasonal fodder at no more than 9,000 m3 ([Arab News](https://www.arabnews.com/saudi-arabia/saudi-arabia-tightens-curbs-on-water-intensive-fodder-cultivation-3015556)).
* Council of Ministers Resolution No. 66 extends the ban to parts of 6 regions: Al-Jouf, Riyadh, Hail, the Eastern Province, Al-Qassim and Tabuk ([Arab News](https://www.arabnews.pk/saudi-arabia/saudi-arabia-tightens-curbs-on-water-intensive-fodder-cultivation-3009742)).
* Global cropland products miss desert pivots: a 2026 GRACE study found MODIS MCD12Q1 shows no measurable sensitivity to Saudi center-pivot agriculture ([Frontiers 2026](https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2026.1975725/full)).
* No open, field-level, repeatable product answers: which pivots still grow perennial fodder, and how much water do they use, before and after the ban?

The same alfalfa and groundwater question exists in the US Southwest, which gives a
ground-truthed training domain and a US hiring story.

## 3. Users and buyers
| Persona | Need | What DFWL gives them |
|---|---|---|
| GCC water / agriculture agency analyst (MEWA, Estidama type) | Track compliance trends and water savings by region | Region-year pivot inventory, perennial share, abstraction volumes, before/after ban view |
| GCC consultancy or food-security investor | Quick, defensible baseline for a study or tender | Reproducible pipeline, accuracy report, exportable GeoParquet |
| US water district / ag-analytics team | Field-level crop and ET mapping | Validated crop classifier and ET model against CDL and OpenET |
| Hiring manager (John Deere, Bayer, Regrow type roles) | Evidence of end-to-end RS + ML skill | Repo, tests, model card, deployed app, write-up |

## 4. Goals
1. G1: Detect active center pivots with F1 >= 0.90 in Arizona against circular fields from USDA Crop Sequence Boundaries (no hand labels).
2. G2: Classify perennial fodder vs seasonal vs fallow with macro F1 >= 0.85 under spatial-block CV in Arizona, and report the 2024 temporal hold-out.
3. G3: Estimate annual field ET with RMSE <= 15% of mean annual OpenET ET in Arizona.
4. G4: Produce a Saudi inventory for 4 regions, 2017 to 2026, validated by agreement with independent sources (Fields of The World boundaries, ESA WorldCereal, Sentinel-1 cut detection, Lopez Valencia et al. 2020, GRACE). No manual labels.
5. G5: Publish a regional water ledger and a "switch to seasonal" savings scenario.
6. G6: Ship a public repo, Streamlit app, 2,000-word write-up, 2-page client brief and a short demo video.

## 5. Non-goals
* No enforcement against named farms; no farm-owner data.
* No commercial imagery (Planet, Maxar) and no paid APIs.
* No real-time monitoring service in v1; annual and seasonal products only.
* No soil-moisture downscaling or groundwater modelling beyond GRACE context.

## 6. Functional requirements
| ID | Requirement | Priority |
|---|---|---|
| F1 | Configurable AOIs (US counties by GEOID, Saudi polygons) | Must |
| F2 | Cloud-masked HLS and Sentinel-2 time series with NDVI, EVI, NDMI | Must |
| F3 | Pivot detection: Hough baseline on max-NDVI, output polygons with radius and area | Must |
| F4 | Optional deep-learning pivot segmentation (U-Net) trained on auto-labels (CDL-filtered Hough circles); only if Hough F1 < 0.90 | Could |
| F5 | Crop classifier on 3 feature sets: phenology harmonics, AlphaEarth embeddings, combined | Must |
| F6 | Foundation-model comparison (Presto or Prithvi-EO-2.0) | Could |
| F7 | ET model: Kc(NDVI) x ETo calibrated on OpenET; FAO-56 ETo from ERA5-Land outside US | Must |
| F8 | Cross-checks in Saudi: WaPOR AETI and Landsat thermal; GRACE storage trend as context | Should |
| F9 | Ledger: volumes by region, year, crop class; pivot efficiency 0.85 with 0.75 to 0.90 sensitivity | Must |
| F10 | Ban scenario: before (2023 to 2025 baseline) vs after (2026 onward) and switch savings | Must |
| F11 | Validation: spatial CV, temporal hold-out, Imperial County hold-out (US); multi-source agreement checks (Saudi) | Must |
| F12 | Streamlit app with region filter, metrics, map, CSV/GeoParquet export | Must |
| F13 | CLI `dfwl` for every pipeline step | Must |
| F14 | Data licence table and model card | Must |

## 7. Data (all open)
HLS L30/S30, Sentinel-2 L2A + Cloud Score+, Sentinel-1 GRD, Landsat 8/9 L2
thermal, AlphaEarth annual embeddings, USDA CDL, OpenET ensemble monthly,
gridMET ETo, ERA5-Land, CHIRPS, FAO WaPOR, GRACE/GRACE-FO, ESA WorldCover,
Dynamic World, ESA WorldCereal 2021, TIGER counties, geoBoundaries. Raster and
catalogue data come through the Google Earth Engine Python API. Two reference
polygon sets are fetched per AOI outside Earth Engine (ADR-0002): USDA Crop
Sequence Boundaries and Fields of The World. Full licence table:
`docs/data_licences.md`.

## 8. Success metrics
| Metric | Target | Where measured |
|---|---|---|
| Pivot F1 (IoU >= 0.5) | >= 0.90 | Arizona, circular CSB fields (circularity > 0.85) |
| Crop macro F1, spatial CV | >= 0.85 | Arizona + California |
| Crop macro F1, Imperial hold-out | >= 0.80 | Imperial County |
| ET RMSE / mean ET (annual) | <= 15% | OpenET, Arizona fields |
| Saudi pivot agreement with FTW boundaries | F1 >= 0.85 | FTW 2024 to 2025 polygons |
| Saudi WorldCereal consistency | >= 90% of WorldCereal winter-cereal fields not mapped as perennial | WorldCereal 2021 |
| Saudi optical vs SAR agreement | >= 85% agreement on perennial class | Sentinel-1 cut detection |
| Al Jawf pivot count vs Lopez Valencia et al. 2020 | Within 15% | Published figures |
| Test suite | 100% pass, CI green | GitHub Actions |
| Outreach | 10 targeted messages to GCC consultancies and US ag recruiters | Week 8 |

## 9. Timeline (8 weeks) and status
| Week | Milestone | Exit criteria | Status |
|---|---|---|---|
| 1 | Setup, AOIs, data checks | `dfwl check-assets` all green; Saudi AOIs refined; HLS scale confirmed | Done |
| 2 | Pivot detection | Hough baseline; F1 vs circular CSB fields reported | Done: F1 0.30 vs FTW (target missed); FTW as US reference pending owner (ADR-0004) |
| 3 | Crop classification | Benchmark table: phenology vs AlphaEarth vs combined | Done: set C, spatial CV 0.896, Imperial 0.869, 2024 hold-out 0.939 |
| 4 | ET model | Kc model vs OpenET with RMSE, bias, R2 plots | Done: annual RMSE 13.7% to 16.5% of mean (2 of 3 counties miss 15%); figure outputs/figures/et_heldout_annual.png |
| 5 | Saudi transfer | 2017 to 2026 inventory; agreement table (FTW, WorldCereal, S1, literature) | Done: agreement tables for 4 regions (docs/results/pipeline_results_2026-12-23.md) |
| 6 | Water ledger | Regional ledger, ban before/after, WaPOR and GRACE cross-checks | Mostly done: ledger 2017 to 2026 and GRACE trend; WaPOR cross-check not started; post-ban season not yet observed |
| 7 | App and hardening | Streamlit app deployed; tests and CI; model card | Done: public dashboard on GitHub Pages; CI green on GitHub; Streamlit app runs locally (needs outputs/, not hosted) |
| 8 | Launch | Write-up, client brief (with Arabic summary), video, outreach | In progress: docs/writeup.md and docs/client_brief.md drafted; video and outreach (owner) |

Fallback for a 4 to 5 week budget: drop F4, F6 and Sentinel-1 features; keep the
CDL and OpenET validation, which is what makes the result credible.

**Labeling policy: zero manual labels.** All training and validation labels come from
existing open datasets (USDA CDL, USDA Crop Sequence Boundaries, OpenET, Fields of
The World, ESA WorldCereal) or from automatic rules. Saudi accuracy is therefore
reported as agreement with independent sources, not as a sample-based accuracy
estimate. Every report states: "No field-level ground truth exists for Saudi
Arabia; accuracy there is estimated from agreement with independent datasets."

## 10. Risks and mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| No official Saudi field-level ground truth, no manual labels | Accuracy questioned | Multi-source agreement table, explicit limitation statement; Olofsson module kept ready if a field sample ever becomes available |
| Ban boundary not published as GIS | Wrong in/out attribution | Approximate from public geological maps; state assumption; report both regional and in-shelf figures |
| Domain shift Arizona to Saudi (soils, dust, cut schedule) | Lower transfer accuracy | Domain-shift diagnostics; per-region threshold checks against FTW, Sentinel-1 cut counts and WorldCereal (no labelled sample) |
| ET models in hyper-arid settings | Biased volumes | Cross-model spread (Kc, WaPOR, thermal), uncertainty bands |
| Earth Engine non-commercial terms | Limits paid reuse | ADR-0001: science code free of `ee`; COG/STAC path later |
| Political sensitivity | Reputation | Aggregate reporting; water-productivity framing |

## 11. Deliverables
1. Public GitHub repository (this project) with tests and CI.
2. Streamlit app.
3. Technical write-up (about 2,000 words) and 2-page client brief.
4. Model card and data licence table.
5. Demo video (2 to 3 minutes) and LinkedIn post.

## 12. Sources
* Arab News, Saudi Arabia tightens curbs on water-intensive fodder cultivation: https://www.arabnews.com/saudi-arabia/saudi-arabia-tightens-curbs-on-water-intensive-fodder-cultivation-3015556
* Arab News PK (same story): https://www.arabnews.pk/saudi-arabia/saudi-arabia-tightens-curbs-on-water-intensive-fodder-cultivation-3009742
* Springer 2026, Saudi agricultural water use: https://link.springer.com/article/10.1007/s43995-026-00296-4
* Frontiers 2026, GRACE and Saudi center pivots: https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2026.1975725/full
* Lopez Valencia et al. 2020 (HESS), groundwater abstraction in Al Jawf: https://www.researchgate.net/publication/346847300
* AlphaEarth Foundations on GCS: https://developers.google.com/earth-engine/guides/aef_on_gcs_readme
* OpenET overview: https://www.researchgate.net/publication/355881557
* Market research report: research/ folder

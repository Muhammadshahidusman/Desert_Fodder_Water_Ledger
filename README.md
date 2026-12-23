# Desert Fodder Water Ledger

Which center-pivot fields in Saudi Arabia still grow perennial fodder, and how much
groundwater do they use, before and after the November 2026 ban?

This repo answers that with open data only. It learns in Arizona and California,
where USDA crop labels and OpenET give free ground truth, then transfers to Al Jawf,
Tabuk, Hail and Wadi Ad-Dawasir. No field is labelled by hand.

**Status:** pipeline code complete and tested (Weeks 1 to 7 of `PRD.md`). Real results
wait for the Earth Engine batch exports. See the status table in `PRD.md` section 9.

## Quick start (Windows, PowerShell)
```powershell
# install uv once: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv python install 3.11
uv sync --all-extras --group dev
copy .env.example .env      # then set EE_PROJECT
uv run earthengine authenticate
uv run dfwl check-auth
uv run dfwl check-assets
uv run pytest
```

## Pipeline
| Step | Commands |
|---|---|
| Checks and AOIs | `check-assets`, `check-hls-scale`, `refine-aois`, `grace-trend` |
| Reference fields (no hand labels) | `fetch-reference` (USDA Crop Sequence Boundaries, Fields of The World) |
| Pivot detection | `export-max-ndvi`, `detect-pivots`, `score-pivots` |
| Crop classes | `prepare-fields`, `export-features`, `train-classifier`, `predict` |
| Water use | `export-era5`, `fit-et`, `apply-et` |
| Validation and ledger | `validate-saudi`, `build-ledger` |
| App | `uv run --extra app streamlit run app/streamlit_app.py` |

Every command is `uv run dfwl <command> --help`.

## How it is validated
* US: crop classes from the USDA Cropland Data Layer, scored with 20 km spatial block
  cross validation, a 2024 temporal hold-out and an Imperial County hold-out. ET is
  scored against OpenET with leave-one-county-out.
* Saudi Arabia: no field-level ground truth exists. Results are reported as agreement
  with independent datasets: Fields of The World boundaries, ESA WorldCereal 2021,
  Sentinel-1 cut detection, the literature and GRACE/GRACE-FO.

## Dashboard
Public dashboard (regional totals and validation): https://muhammadshahidusman.github.io/Desert_Fodder_Water_Ledger/
Rebuild its data with `uv run dfwl export-dashboard` (writes `docs/dashboard/data.json`).

## First results
* All 21 Earth Engine datasets and their bands resolve (`dfwl check-assets`).
* HLS v002 in Earth Engine is already reflectance: La Paz County 2023 red band p50 is
  0.20 (L30 and S30).
* GRACE/GRACE-FO water storage fell in all 4 regions from April 2002 to September 2024:
  Al Jawf -1.02, Tabuk -0.93, Hail -1.23, Wadi Ad-Dawasir -0.57 cm per year.
* Pivot detection, 2023 to 2025, agreement with Fields of The World at IoU >= 0.5:
  F1 0.30 in La Paz and Maricopa, 0.60 to 0.73 in the 4 Saudi regions. Active pivot area
  fell 23% to 36% from 2023 to 2026 in all 4 Saudi regions (detection only, cause not
  identified). Details: docs/results/pivot_detection_2026-12-22.md.
* Crop classes: macro F1 0.896 in spatial-block CV, 0.869 on the Imperial County hold-out,
  0.939 on the 2024 hold-out. ET: annual RMSE 13.7% to 16.5% of mean OpenET ET. Estimated
  irrigation water use in the 4 Saudi regions fell 39.1% from 2017 to 2026 (4,077 to 2,484
  mcm); perennial fodder volume fell 23% to 54% by region. 2026 is before the ban.
  No field-level ground truth exists in Saudi Arabia. Details:
  docs/results/pipeline_results_2026-12-23.md.

## Data
All open. Licences: `docs/data_licences.md`. Earth Engine for rasters; two reference
polygon sets fetched per AOI (`docs/decisions/ADR-0002-reference-fields-by-aoi-query.md`).

## Framing
Water-productivity analytics, not enforcement. Maps are aggregated to a 5 km grid and
no farm-owner data is used.

## Author
Muhammad Shahid Usman, GIS Analyst and GeoAI developer, Lahore.

# Runbook: from exports to the ledger

All code is in place and tested. Real results need Earth Engine batch exports. They
run on Google's servers and write to the Google Drive folder `dfwl_exports`. After each
stage, download the folder's new files into the local paths shown.

## Stage 1. Max-NDVI rasters for pivot detection (Weeks 2 and 5)
| Exports | Command | Size (30 m, UTM) |
|---|---|---|
| 1 | `uv run dfwl export-max-ndvi az_la_paz 2023` | about 13 million pixels |
| 2 | `export-max-ndvi az_maricopa 2023`, `export-max-ndvi ca_imperial 2023` | about 27 and 13 million pixels |
| 40 | `export-max-ndvi <sa_aoi> <year>` for 4 Saudi AOIs x 2017 to 2026 | refined polygons, 9,546 km2 in Al Jawf |

Download to `data/raw/ndvimax_<aoi>_<year>.tif`, then:
```powershell
uv run dfwl detect-pivots data/raw/ndvimax_az_la_paz_2023.tif az_la_paz 2023
uv run dfwl score-pivots az_la_paz 2023
```

## Stage 2. Field tables for crop classes and ET (Weeks 3 to 5)
```powershell
uv run dfwl prepare-fields az_la_paz            # CSB, up to 6,000 fields
uv run dfwl export-features az_la_paz 2019      # repeat for 2019 to 2024, 3 counties
uv run dfwl prepare-fields sa_al_jawf --year 2023   # that year's detected pivots
uv run dfwl export-features sa_al_jawf 2023     # repeat both lines per Saudi AOI and year
uv run dfwl export-era5 sa_al_jawf 2023         # repeat per Saudi AOI and year
```
US: 3 counties x 6 years x 2 chunks x 2 tables = about 72 table exports.
Saudi: 4 AOIs x 10 years x (1 to 2 chunks x 2 tables + 1 ERA5) = about 120 exports.
Download CSVs to `data/raw/tables/`.

## Stage 3. Local steps (no Earth Engine)
```powershell
uv run dfwl train-classifier
uv run dfwl predict
uv run dfwl fit-et
uv run dfwl apply-et
uv run dfwl validate-saudi
uv run dfwl build-ledger
uv run dfwl report-us
uv run --extra app streamlit run app/streamlit_app.py
```

## Notes
* Earth Engine's free tier is non-commercial (ADR-0001).
* Exports queue on Earth Engine; check progress at https://code.earthengine.google.com/tasks.
* No export downloads individual farm data beyond field geometry and spectral values.
  Reports and the app aggregate to regions and a 5 km grid.

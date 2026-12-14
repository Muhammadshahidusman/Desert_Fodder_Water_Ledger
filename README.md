# Desert Fodder Water Ledger

Which center-pivot fields in Saudi Arabia still grow perennial fodder, and how much
groundwater do they use, before and after the November 2026 ban?

This repo answers that with open data only. It learns in Arizona, where USDA crop
labels and OpenET give free ground truth, then transfers to Al Jawf, Tabuk, Hail
and Wadi Ad-Dawasir.

**Status:** scaffold (Week 0). See `PRD.md` for the plan and `TRD.md` for the design.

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
1. Detect pivots on max-NDVI (Hough baseline, optional U-Net).
2. Classify perennial fodder vs seasonal crop vs fallow (phenology + AlphaEarth embeddings).
3. Estimate ET with an NDVI crop coefficient model calibrated on OpenET.
4. Convert to volumes and build the regional water ledger.
5. Validate with CDL, Crop Sequence Boundaries and OpenET in the US, and by agreement with independent datasets in Saudi Arabia. No manual labeling.

## Data
All open. Licences: `docs/data_licences.md`. Access through the Google Earth Engine Python API.

## Author
Muhammad Shahid Usman, GIS Analyst and GeoAI developer, Lahore.

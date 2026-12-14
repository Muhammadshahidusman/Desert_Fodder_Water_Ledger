# ADR-0001: Earth Engine for prototyping, COG/STAC path kept open for production

Status: accepted (2026-12-14)

## Context
The user wants the Earth Engine Python API. Earth Engine's free tier is
non-commercial; consulting deliverables may later need a commercial path.

## Decision
All extraction for the portfolio version runs through `dfwl.gee`. Downstream code
(`pivots`, `crops`, `et`, `ledger`, `validation`) only consumes numpy arrays,
pandas or GeoPandas objects, so it never imports `ee`. A later `dfwl.stac` module
can replace `dfwl.gee` without touching the science code.

## Consequences
* Unit tests run without Earth Engine credentials.
* Exports go to Drive or EE assets, then land in `data/raw/`.

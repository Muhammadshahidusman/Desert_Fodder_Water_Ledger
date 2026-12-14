# ADR-0002: Reference field polygons fetched per AOI, not as bulk files

Status: accepted (2026-12-14)

## Context
Pivot F1 needs reference polygons with no hand labels (PRD section 9, TRD 4.2 and 4.6).
The bulk files are large:

* USDA CSB 2018-2025 rev23 national zip: 3,758,023,527 bytes (file geodatabase).
* FTW global predictions, Saudi Arabia partition: 1,454,016,796 bytes (GeoParquet).

The project only needs 3 US counties and 4 Saudi bboxes.

## Decision
* CSB: query the official NASS ArcGIS FeatureServer of the same release
  (`Crop_Sequence_Boundaries_2025`) by `statefips` and `cntyfips`, 2,000 records a page,
  GeoJSON in EPSG:4326. The bulk zip URL stays in `config/downloads.yaml` as a fallback.
* FTW: read the Saudi GeoParquet with DuckDB over HTTP and filter on its `bbox`
  column, so only overlapping row groups are transferred. Keep polygons with
  `confidence >= 69` or null, the FTW recommended cut.
* Both go through `dfwl.reference.circular_fields` (circularity >= 0.85, 5 to 260 ha,
  computed in the AOI UTM zone from `config/aois.yaml`).
* For US scoring, a CSB field counts as a reference pivot in year Y only if its CDL
  code that year is a crop (`reference.csb_inactive_codes` in settings.yaml).
  Fallow pivots have no vegetation signal, so the Hough detector cannot see them.

## Consequences
* No download over 2 GB. A few MB per AOI.
* Depends on two web services staying up. The bulk URLs are the fallback.
* `duckdb` is a runtime dependency.
* FTW is model output, not ground truth. Saudi F1 against FTW is an agreement
  score, reported as such.

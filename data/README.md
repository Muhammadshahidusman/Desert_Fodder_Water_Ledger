# Data layout

| Folder | Contents | In git? |
|---|---|---|
| raw/ | Untouched downloads and Earth Engine exports (GeoTIFF, CSV) | No |
| interim/ | Cleaned, reprojected, tiled intermediates | No |
| processed/ | Model-ready tables (GeoParquet) and final rasters | No |
| external/ | Third-party vectors, refined AOIs (`external/aois/<id>.geojson`) | No |
| labels/pivots | Auto-derived pivot references (circular CSB / FTW polygons) | Yes |
| labels/crops | Auto-derived crop labels from CDL per field | Yes |
| labels/validation | Agreement-check inputs for Saudi Arabia (no manual labels) | Yes |

Every file written by code must be reproducible from a CLI command or notebook.
Licences: see `docs/data_licences.md`.

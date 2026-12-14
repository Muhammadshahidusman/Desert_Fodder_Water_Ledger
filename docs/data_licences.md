# Data licences

Every dataset used must appear here before it is used in code. Re-check terms
before any commercial or consulting delivery. Earth Engine's free tier is for
non-commercial use; the production path for paid work is COG/STAC access
(Microsoft Planetary Computer, AWS Open Data, Copernicus Data Space).

| Dataset | Earth Engine ID | Licence | Attribution / notes |
|---|---|---|---|
| HLS L30 / S30 v2.0 | NASA/HLS/HLSL30/v002, NASA/HLS/HLSS30/v002 | NASA open data | Cite HLS v2.0 (Masek et al.) |
| Sentinel-2 L2A | COPERNICUS/S2_SR_HARMONIZED | Copernicus free and open | "Contains modified Copernicus Sentinel data [year]" |
| Cloud Score+ | GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED | CC-BY 4.0 | Pasquarella et al. 2023 |
| Sentinel-1 GRD | COPERNICUS/S1_GRD | Copernicus free and open | As Sentinel-2 |
| Landsat 8/9 C2 L2 | LANDSAT/LC08/C02/T1_L2, LANDSAT/LC09/C02/T1_L2 | Public domain | "Landsat imagery courtesy of USGS" |
| AlphaEarth embeddings | GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL | CC-BY 4.0 | Attribute Google and Google DeepMind |
| USDA CDL | USDA/NASS/CDL | Public domain | USDA NASS Cropland Data Layer |
| OpenET ensemble | projects/openet/assets/ensemble/conus/gridmet/monthly/v2_0 | CC-BY 4.0 (verify on openetdata.org) | Melton et al. 2022 |
| gridMET | IDAHO_EPSCOR/GRIDMET | Public domain | Abatzoglou 2013 |
| ERA5-Land | ECMWF/ERA5_LAND/DAILY_AGGR | Copernicus C3S licence | Munoz-Sabater et al. 2021 |
| CHIRPS | UCSB-CHG/CHIRPS/DAILY | Verify (CHC) | Funk et al. 2015 |
| FAO WaPOR v2 | FAO/WAPOR/2/L1_AETI_D | Verify (FAO open data) | FAO WaPOR |
| GRACE/GRACE-FO mascons | NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI | NASA open data | Wiese et al. |
| ESA WorldCover v200 | ESA/WorldCover/v200 | CC-BY 4.0 | Zanaga et al. 2022 |
| Dynamic World | GOOGLE/DYNAMICWORLD/V1 | CC-BY 4.0 | Brown et al. 2022 |
| ESA WorldCereal 2021 | ESA/WorldCereal/2021/MODELS/v100 | CC-BY 4.0 | Van Tricht et al. 2023; Saudi crop consistency check |
| USDA Crop Sequence Boundaries 2018-2025 rev23 | not in EE; NASS FeatureServer `Crop_Sequence_Boundaries_2025` (see config/downloads.yaml) | Public domain ("free to redistribute", NASS metadata) | USDA NASS Crop Sequence Boundaries; US pivot reference polygons |
| Fields of The World global predictions (PRUE, 2024 and 2025) | not in EE; Source Cooperative `ftw/global-data` Saudi GeoParquet and US state files `US_AZ`, `US_CA` | CC-BY 4.0 | Taylor Geospatial Institute and Microsoft AI for Good Research Lab; Saudi pivot agreement check and US pivot F1 reference |
| SRTM 1 arc-second DEM | USGS/SRTMGL1_003 | Public domain | NASA JPL SRTM v3; AOI elevation for FAO-56 air pressure |
| TIGER counties | TIGER/2026/Counties | Public domain | US Census Bureau |
| geoBoundaries ADM1 | WM/geoLab/geoBoundaries/600/ADM1 | CC-BY 4.0 | Runfola et al. 2020 |

Not allowed: GADM (non-commercial redistribution terms), any Planet or Maxar
imagery, Google basemap tiles inside exported products.

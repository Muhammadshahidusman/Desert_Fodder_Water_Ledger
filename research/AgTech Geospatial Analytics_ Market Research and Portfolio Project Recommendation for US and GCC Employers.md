# AgTech Geospatial Analytics: Market Research and a Portfolio Project Recommendation for a GeoAI Developer Targeting US and GCC Employers

The single strongest agriculture portfolio project for you is a **"Desert Fodder Water Ledger"**: an open-data GeoAI system that detects active center-pivot fields, classifies perennial fodder (alfalfa) versus seasonal crops, and estimates field-level water use. You train and validate it in Arizona, where USDA crop labels and OpenET evapotranspiration give you free ground truth. You then transfer it to Saudi Arabia, where a perennial-fodder ban on the groundwater-rich sedimentary shelf took effect on 16 November 2026.\[1\]\[2\] That one project speaks to US water and ag-analytics employers (John Deere, Bayer and Regrow-type roles) and to Gulf buyers such as water regulators, food-security agencies and consultancies. It fills the obvious agriculture gap in your current portfolio, and it is fully buildable with openly licensed data in 6–8 weeks.

## TL;DR

- **The market is real but it is a niche, and the estimates disagree a lot.** Agriculture-specific remote sensing is about a $2–3B market (Data Bridge: $1.81B in 2022 → $3.28B by 2030; The Business Research Company: $2.28B in 2026 → $3.28B by 2030).\[3\]\[4\] Broader "precision farming" estimates cluster at $10–13B for 2025, with CAGRs from 6.6% to 12.8% depending on the firm. Value is moving to analytics embedded in lending, insurance, carbon MRV, compliance and machinery. Stand-alone data platforms are struggling: Gro Intelligence shut down in 2024 after raising $117M, including an $85M Series B, per AgFunderNews. Planet's documentation says sales of its Field Boundaries product have been discontinued, with the core infrastructure sunsetting in January 2028.
- **Demand in the Gulf is about water, not "farm apps".** Agriculture uses about 80% of Saudi Arabia's water, mostly from non-renewable groundwater.\[5\] Riyadh has phased out green fodder since 2018. In November 2026 it extended the perennial-fodder ban to parts of six regions, including Al-Jouf, Hail, Al-Qassim and Tabuk. The UAE's National Food Security Strategy 2051 targets 50% domestic production and the top global ranking in the Global Food Security Index.\[6\]\[7\] US employers advertise senior ag remote sensing roles at $124K–$207K. John Deere's two December 2026 postings ask for crop-type mapping, residue and tillage detection, irrigation mapping, SAR, and crop-model or data-assimilation skills.\[8\]\[9\]
- **Build the center-pivot fodder and water-use project.** Validate it on USDA CDL and OpenET in Arizona, transfer it to Saudi Arabia, use AlphaEarth embeddings (CC-BY 4.0) plus HLS/Sentinel time series, and ship a web app, a reproducible repo and a decision-oriented write-up. The runner-up is a Pakistan Punjab rice-residue burned-area versus active-fire "undercount" study. It is the strongest South Asia story, and it maps directly onto Deere's "residue detection" requirement.

---

## Key Findings

### 1. Market size and growth: estimates disagree, so treat them as rough bounds

All figures below come from paid market-research firms. **They are vendor estimates, not audited data.** Definitions differ ("remote sensing for agriculture" vs "precision farming" vs "digital farming"), and even regional totals from the same firm can be inconsistent.

| Segment | Firm (report year) | Base value | Forecast | CAGR |
|---|---|---|---|---|
| Remote sensing technology for agriculture | Data Bridge Market Research | $1.81B (2022) | $3.28B (2030) | 7.7%\[3\] |
| Remote sensing technology for agriculture | The Business Research Company (2026) | $2.28B (2026) | $3.28B (2030) | 9.5%\[4\] |
| Precision farming | MarketsandMarkets (latest) | $11.40B (2025) | $23.07B (2033) | 9.8%\[10\] |
| Precision farming | MarketsandMarkets (June 2025 release) | $11.38B (2025) | $21.45B (2032) | 9.5%\[11\] |
| Precision farming | Global Market Insights | $11.71B (2025) | $34.77B (2035) | 11.5%\[12\] |
| Precision agriculture | Fortune Business Insights | $12.86B (2025) | $22.74B (2034) | 6.6%\[13\] |
| Precision agriculture | ResearchAndMarkets (Aug 2025) | $10.1B (2025) | $29.7B (2034) | 12.8%\[14\] |
| Precision agriculture | ResearchAndMarkets (Mar 2026) | $10.2B (2025) | $22.5B (2034) | 9.18%\[15\] |
| Precision agriculture | Emergen Research | $12.40B (2025) | $39.80B (2035) | 12.4%\[16\] |
| Digital farming | Fortune Business Insights | $29.85B (2025) | $84.22B (2034) | 12.2%\[17\] |
| Digital agriculture | Market Research Future | $26.15B (2025) | $68.42B (2035) | 11.28%\[18\] |
| Agriculture sensing & monitoring devices | ResearchAndMarkets | $1.3B (2024) | $2.1B (2030) | 7.5%\[19\] |

**Regional breakdowns**

| Region | Estimate |
|---|---|
| North America | Holds the largest share of every major estimate: 36.63% of precision agriculture (Fortune BI, 2025), 38.9% (Emergen), 39.3% of digital farming (Fortune BI).\[13\]\[16\]\[17\] MarketsandMarkets sizes North American precision farming at $4.10B in 2025 → $6.46B by 2032 (6.7% CAGR).\[20\] |
| United States | Estimates conflict sharply: MarketsandMarkets' US page gives $1,315.4M (2025) → $2,357.8M (2030, 8.7% CAGR), while Global Market Insights puts the US at $3.71B in 2025.\[12\]\[21\] MarketsandMarkets' own US figure is hard to reconcile with its $4.10B North America figure, which shows how loosely these numbers are built. |
| Middle East & Africa | Fortune BI: MEA digital farming $2.41B in 2025 (7.9% of global).\[17\] Market Research Future calls MEA the fastest-growing digital agriculture region (11.92% CAGR 2026–2035).\[18\] Market Data Forecast: MEA agriculture analytics $1,273M (2025) → $4,880M (2034), 16.1% CAGR.\[22\] Grand View Research: MEA smart agriculture $1,055M (2025) → $2,599.9M (2033), 12.1% CAGR.\[23\] Lower-tier publishers attribute roughly 30% of MEA smart-agriculture spend to Saudi Arabia and roughly 23–24% to the UAE.\[24\]\[25\] Treat those country splits as indicative only. |
| South Asia | No credible stand-alone figure was found. Market Research Future sizes the global "space agriculture" market at $4.99B (2023) → $11.51B (2032) and says India is growing fastest in Asia-Pacific. Deloitte (as reported) puts the market potential for satellite data in Indian crop insurance and horticulture at about $1.35B over five years.\[26\] |

**What the numbers mean for you.** Pure satellite-analytics-for-agriculture is a low-single-digit-billion market. The bigger precision-farming totals are dominated by hardware: Global Market Insights attributes $4.63B of its $11.71B 2025 total to guidance technology.\[12\] So the realistic employer pool is (a) equipment and input majors (Deere, Bayer), (b) ag-finance, insurance and carbon-MRV firms, (c) government and multilateral programs, and (d) consultancies serving water and food-security agencies. Generic "crop health dashboards" sell poorly. According to AgFunderNews, Gro Intelligence raised $117M, including an $85M Series B from Intel Capital and Africa Internet Ventures, and closed in 2024 after failing to secure further investment. Reports cite a product that did not meet market needs, unsuccessful attempts to sell itself as a food-security platform to an Asian country and a Middle Eastern oil exporter, and "bespoke consultancy work as opposed to something that would generate replicable revenue streams."\[27\]\[28\] That lesson applies directly to your consulting venture: package a repeatable analytic tied to a regulatory or financial decision.

### 2. Demand drivers and trends, 2024–2026

**GCC water scarcity and food security (the strongest Gulf driver)**
- **Saudi Arabia.** Agriculture accounts for about 80% of national water consumption, historically 73–84%, mostly from non-renewable groundwater (Springer, 2026).\[5\] Policy has moved in steps:
  - Wheat production was suspended between 2015 and 2018.\[29\]
  - Green fodder was phased out by the end of 2018.\[29\]
  - Exports of water-intensive crops were banned, and smart meters were installed on farm wells.\[29\]
  - Since 16 November 2026, alfalfa and other perennial fodder are banned on the sedimentary shelf, where much of the non-renewable groundwater sits (Arab News). The ban, under Council of Ministers Resolution No. 66, covers parts of six regions; MEWA names them as Al-Jouf, Riyadh, Hail, the Eastern Province, Al-Qassim and Tabuk.
  - Estidama, the National Center for Sustainable Agriculture Research, told Arab News that each hectare of perennial fodder consumes about 32,000 m³ of water a year. MEWA says seasonal fodder uses no more than 9,000 m³ per hectare, and Estidama's field trials suggest switching can halve agricultural water use.
  - According to UN trade data cited by Arab News, the US supplied 59% of the roughly 815,000 t of hay and forage Saudi Arabia imported in 2025.

  Together these create a direct need to monitor which pivots are growing what, and how much water they use.
- **UAE.** The National Food Security Strategy 2051 was launched in November 2018 with 38 initiatives. It aims for the top global ranking in the Global Food Security Index by 2051 and 50% domestic food production;\[6\]\[30\]\[31\] the UAE imports over 90% of its food today.\[32\] An earlier UAE Ministry of Economy AgriTech heat-map lists a target to cut agricultural water supply from 8.2M (2016) to 7.1M (2036), with units not stated in the source.\[33\] Gulf private agtech money goes mostly to controlled-environment agriculture (CEA), not open-field remote sensing:
  - Pure Harvest Smart Farms raised a $180.5M round in 2022 and $50M in May 2025 (led by SHUAA Capital), and acquired Red Sea Farms' Saudi operations.\[34\]\[35\]
  - In December 2020 ADIO folded its AgTech programme into a cross-sector Innovation Programme with an incentive pool of AED 2 billion (USD 545 million). The original 2019 AgTech pool was AED 1 billion (USD 272 million).

  **Implication:** in the GCC, open-field geospatial work is bought by government water and agriculture bodies, sovereign farmland investors and consultancies, not by greenhouse startups.

**Crop insurance and agri-credit (strongest South Asia driver).** India's PMFBY crop-insurance scheme and bank lending created SatSure's market. SatSure's SILVAR product lets banks assess farm loans from satellite crop data.\[36\] Its partners and investors include ICICI, HDFC, Kotak and TransUnion (minority stake in 2024).\[37\]\[38\] It recently raised Rs 60 crore at a Rs 870 crore post-money valuation and built roughly 300,000 ground-truth points through bank data-barter arrangements.\[38\]\[39\] Pakistan has no comparable open, scaled program, which is both a gap and an opportunity for consulting.

**Carbon / regenerative agriculture MRV.** Indigo Ag's 16 April 2025 press release reports its fourth "carbon crop" of over half a million credits issued through the Climate Action Reserve, nearly 1M credits across four harvests. On 27 May 2025 Indigo announced that Microsoft had committed to buy 60,000 credits, building on an initial 40,000 bought in June 2024. Remote-sensing detection of tillage, cover crops and residue is core MRV input, which is why Deere and Regrow job ads list it.

**EUDR deforestation-free supply chains.** Regulation (EU) 2025/2650 postponed application to **30 December 2026** for large and medium operators and to 30 June 2027 for micro and small ones.\[40\]\[41\] The Commission's 4 May 2026 simplification package (COM(2026) 191) confirmed there will be no further delay.\[42\]\[43\] Demand for plot-level geolocation and deforestation screening (cocoa, coffee, palm, soy, cattle, rubber, wood) therefore peaks now. Google's Forest Data Partnership has released annual pan-tropical coffee, cocoa, oil palm and rubber maps built on AlphaEarth embeddings under CC BY 4.0, which lowers the barrier for everyone.\[44\] That is also why an EUDR portfolio project is now crowded.

**Earth-observation foundation models.** Google DeepMind's AlphaEarth Foundations (AEF) publishes a 64-dimensional embedding for every 10 m land pixel, annually from 2017, under CC-BY 4.0. It is available in Earth Engine, as COGs in a public GCS bucket, and through a Source Cooperative mirror. The model weights are not released.\[45\]\[46\]\[47\] The AEF paper evaluates crop-type classification and OpenET evapotranspiration.\[48\] Other options include NASA/IBM Prithvi-EO-2.0, Clay, SatMAE and NASA Harvest's Presto. ESA WorldCereal reports lessons from deploying a geospatial foundation model operationally.\[49\] Hiring managers increasingly expect you to benchmark embeddings or foundation models against classical baselines.

**Commodities and yield forecasting.** Planet sells "Planetary Variables" such as Crop Biomass (3 m and 10 m, a fusion of microwave and optical data, with yield-forecast use cases), Soil Water Content and Land Surface Temperature.\[50\]\[51\] The commercial yield-forecast market is real but crowded, and the attempt to build it as a stand-alone platform (Gro) failed.

### 3. Key players and what actually generates revenue

| Player | Status / what they sell | Revenue logic |
|---|---|---|
| Planet | PlanetScope/SkySat imagery plus Planetary Variables (Crop Biomass, Soil Water Content, LST). **Field Boundaries sales discontinued; core infrastructure sunsets January 2028 (Planet docs)**. | Subscriptions to data feeds; ag-insurance and commodity clients |
| Gro Intelligence | **Closed 2024** after $117M raised (AgFunderNews); relied heavily on its major client, Unilever | Cautionary tale: bespoke consulting, no repeatable product |
| Indigo Ag | Carbon by Indigo (registry-issued soil carbon credits), biologicals\[52\] | Credit sales (about 75% paid to farmers per Indigo) and scope 3 programs; needs MRV remote sensing\[53\] |
| Regrow Ag | MRV and sustainability analytics for food companies\[54\]\[55\] | SaaS for scope 3 / regenerative programs; hires geospatial deep-learning staff\[56\] |
| Bayer – Climate FieldView | Farm data platform | Platform subscriptions tied to seed/inputs; geospatial data science teams\[57\] |
| John Deere (Intelligent Solutions Group) | Machine and remote-sensing data fusion\[58\] | Precision-ag subscriptions bundled with equipment; actively hiring RS scientists (Dec 2026)\[8\]\[58\] |
| SatSure (India) | SILVAR loan-risk analytics, crop insurance claims, own satellites via KaleidEO; US entry via Old City Innovations acquisition (2022)\[37\] | Per-assessment fees from banks and insurers |
| Cropin (India) | SmartFarm SaaS, satellite + ML farm intelligence; backed by Google and the Gates Foundation; AWS partnership\[26\]\[59\] | Agribusiness and government SaaS; state governments use it for PMFBY-related monitoring\[59\] |
| Pure Harvest / Red Sea Farms (GCC) | Controlled-environment agriculture\[60\] | Produce sales, not geospatial analytics |
| EOSDA, OneSoil, Farmers Edge, Taranis, Agremo, Descartes Labs | Crop-monitoring SaaS, drone/aerial scouting, imagery analytics | Not independently re-verified for this report; check each company's current status before citing in interviews |
| Public programs | NASA Harvest (UMD), GEOGLAM Crop Monitor, FAO WaPOR, USDA NASS (CDL, Quick Stats), ESA WorldCereal, OpenET | Free data and labels you can build on; also employers (UMD/NASA Harvest roles)\[61\] |

**Pattern:** revenue sits where a satellite signal changes a financial or regulatory decision: a loan, a claim, a carbon credit, an import compliance statement, a water allocation. Your portfolio project should end in a decision metric, not a map.

### 4. Use cases ranked by commercial demand and by open-data feasibility

Scores are 1–5 (5 = highest), based on the evidence above: job-ad requirements, company revenue models and data availability.

| Use case | Commercial demand (US/GCC) | Open-data feasibility | Differentiation for you | Notes |
|---|---|---|---|---|
| Irrigation / ET / water productivity (incl. center-pivot desert agriculture) | 5 (GCC), 4 (US West) | 5 | 5 | OpenET gives 30 m ET ground truth in the US; strong Saudi policy hook\[62\] |
| Crop-type mapping | 4 | 5 | 2 | CDL and WorldCereal make labels easy, so it is common; differentiate with transfer learning |
| Residue / tillage / burning detection | 4 (MRV, Deere) | 4 | 4 | Explicitly named in Deere's 2026 ads; Pakistan Punjab smog story\[9\] |
| Yield forecasting (county/district) | 4 (commodities, insurance) | 4 | 2 | Crowded; NASS yields make it easy, so many people have done it |
| Drought / index-insurance triggers | 4 (insurance, South Asia) | 4 | 3 | Basis-risk analysis is the differentiator |
| Field boundary delineation | 3 | 5 | 1 | Commoditized: FTW released 3.17B global polygons (CC-BY)\[63\] |
| Soil moisture | 3 | 3 | 3 | SMAP 9–36 km is coarse; downscaling is research-heavy |
| Soil organic carbon / MRV | 4 | 2 | 3 | Hard to validate with open data; risky in 4–8 weeks |
| Groundwater depletion (GRACE) + agriculture | 4 (GCC) | 4 | 4 | Coarse (~300 km), best as context layer |
| Flood crop-damage assessment | 3 (insurance) | 4 | 3 | Overlaps your flood work; less new signal |
| Date palm mapping (Gulf) | 3 | 2 | 4 | Lacks open labels; needs manual labeling |
| Cropland abandonment | 2 | 4 | 3 | Policy interest, weak buyer |
| Pest / disease risk | 3 | 2 | 2 | Needs field observations rarely open |
| EUDR commodity deforestation screening | 5 (Dec 2026 deadline) | 5 | 2 | Very crowded; open CC-BY commodity maps already exist\[44\] |

### 5. Job-market signals: what US and GCC employers ask for

**Confirmed current US postings (December 2026):**
- **Senior Staff Remote Sensing Scientist, John Deere (req 126517), remote/Iowa: $138,144–$207,216.** Asks for 7+ years and a PhD-level background. Fundamentals: radiometry, atmospheric correction, spectral indices, SAR basics, projections. Ag experience: crop-type mapping, tillage and residue detection, cover crops, crop stress, yield estimation, soil moisture, drainage and irrigation mapping. Also data fusion through spatio-temporal modelling, data assimilation or crop models, and end-to-end ownership "from framing and prototyping through deployment and production support." Aggregator tags include Google Earth Engine, SAR and ML.\[9\]\[64\]
- **Staff Remote Sensing Scientist, John Deere (req 126477): $123,804–$185,700.** 5+ years; builds, validates and deploys remote sensing and ML for field- and sub-field-level insight.\[8\]\[58\]
- **Assistant Professor of AI, University of Maryland College of Agriculture & Natural Resources: $95,000–$110,000** (9-month). AI/ML integrated with geospatial analysis and remote sensing.\[65\]

**Older but informative postings (probably closed; use for skills and pay bands):**
- Climate LLC (Bayer) Geospatial Data Scientist, San Francisco: $119,573–$197,407 base. MS + 2 years or PhD; geospatial ML pipelines; AWS/Azure/GCP; git.\[57\]\[66\]
- Climate (Bayer) Geospatial Data Engineer, Seattle: $91,517–$162,370. Python, GitHub, open-source geospatial contributions, ML at scale.\[67\]
- Regrow Ag geospatial data scientists: deep learning for image time-series classification and segmentation; multispectral and SAR fused with weather, soil and machinery data; PyTorch/TensorFlow; Google Earth Engine; MLOps.\[54\]\[55\]\[68\]

**Benchmarks:**
- BLS: geographers' median pay was $97,200 (May 2024).\[69\]
- Glassdoor: "Geospatial Data Scientist" averages $108,974 (25th–75th percentile $85,776–$139,520, n=25).\[70\]
- Aggregators such as ZipRecruiter show far lower "remote sensing agriculture" averages (about $68,000) because technician and part-time roles skew them.\[71\]

**GCC:** current, verifiable ag-geospatial postings are scarce. The visible openings are academic, for example the KAUST HALO lab postdoc in remote sensing, UAVs and precision agriculture, which wants agro-hydrological modelling, ML and high-resolution remote sensing.\[72\] In the Gulf, expect to reach clients through consultancies, government tenders, and research institutes (KAUST, Estidama) more than through job boards.

**Portfolio signals hiring managers value (from these ads):**
1. A full pipeline from raw imagery to a deployed product, not a notebook.
2. Physically grounded remote sensing (atmospheric correction, SAR, ET physics), not only CNNs.
3. Fusing remote sensing with weather, soil and in-field data, including crop or water models.
4. Rigorous validation against independent ground truth, with spatial cross-validation.
5. Cloud-native tooling: Python, Earth Engine, cloud COG/STAC workflows, git, and open-source contributions.
6. Ag domain vocabulary such as irrigation, residue, phenology and yield.

### 6. Open-data inventory for agriculture

Licences change, so verify each before commercial use. Entries marked "verify" could not be re-confirmed for this report.

| Dataset | What / resolution / coverage | Licence | Access |
|---|---|---|---|
| Sentinel-2 L2A | 10–60 m optical, 5-day revisit, global | Copernicus free & open (attribution) | Copernicus Data Space (STAC/openEO), GEE, Microsoft Planetary Computer (MPC), AWS |
| Sentinel-1 GRD | C-band SAR 10 m, all-weather | Copernicus free & open | CDSE, GEE, MPC, AWS |
| Landsat 8/9 (incl. thermal) | 30 m (thermal 100 m), 16-day each | USGS public domain | USGS, GEE, MPC, AWS |
| HLS (Harmonized Landsat Sentinel-2) | 30 m harmonized, ~2–3-day revisit | NASA open | NASA LP DAAC/Earthdata STAC, MPC |
| MODIS (MOD13Q1 etc.) | 250 m–1 km, daily/16-day, 2000– | NASA public domain | GEE, LP DAAC, MPC |
| VIIRS active fire (FIRMS) | 375 m fire detections, daily | NASA open | FIRMS API/downloads, GEE |
| SMAP | 9–36 km soil moisture | NASA open | NSIDC, GEE |
| ERA5 / ERA5-Land | Reanalysis, ~31 km / ~9 km, hourly | Copernicus licence (free, attribution) | Copernicus Climate Data Store, GEE, MPC |
| CHIRPS | ~5 km daily rainfall, 50°S–50°N, 1981– | Free/open (Climate Hazards Center; verify) | CHC, GEE |
| OpenET | 30 m ET; ensemble of 6 models (ALEXI/DisALEXI, eeMETRIC, geeSEBAL, PT-JPL, SIMS, SSEBop); western US, expanded toward CONUS\[62\] | Free; CONUS monthly ensemble reported as CC-BY 4.0; bulk API access for large users\[73\]\[74\] | Data Explorer, API (launched Oct 2023), GEE\[75\]\[76\] |
| FAO WaPOR | ET, biomass, water productivity (Africa & Near East plus global v3 layers) | FAO open data (verify) | WaPOR portal/API, GEE |
| GRACE / GRACE-FO | Terrestrial water storage, ~300 km, monthly, 2002– | NASA open | JPL/PO.DAAC, GEE |
| SoilGrids | 250 m soil properties incl. SOC | CC-BY 4.0 (ISRIC) | ISRIC WebDAV/WCS, GEE |
| ESA WorldCover | 10 m land cover, 2020/2021 | CC-BY 4.0 | ESA, GEE, MPC |
| ESA WorldCereal | 10 m cropland, crop type, irrigation (2021 global; 2024/2025 in production); open MIT-licensed processing system on CDSE/openEO; reference-data module\[49\]\[77\] | CC-BY 4.0 (products)\[78\] | WorldCereal portal, Processing Hub, GEE, openEO\[49\]\[77\] |
| Dynamic World | 10 m near-real-time land cover | CC-BY 4.0 | GEE |
| AlphaEarth Satellite Embeddings | 64-d embeddings, 10 m, annual 2017–\[47\] | CC-BY 4.0 (Google/DeepMind attribution)\[79\] | GEE, gs://alphaearth_foundations COGs, Source Cooperative mirror\[45\]\[47\] |
| USDA Cropland Data Layer (CDL) | 30 m crop type, CONUS, annual | Public domain | NASS CropScape, GEE |
| USDA NASS Quick Stats | County/state yields, acreage | Public domain | NASS API |
| USDA Crop Sequence Boundaries | Field-like polygons with crop history | Public domain | NASS |
| Fields of The World (FTW) | 1.6M+ labeled parcels, 24 countries; global 10 m field boundaries 2024–2025 (3.17B polygons, 241 countries)\[63\] | Benchmark: mixed source licences (CC-BY subset available); global product CC-BY\[80\]\[81\] | Source Cooperative, ftw-tools, TorchGeo\[81\] |
| AI4Boundaries, EuroCrops | EU field boundaries / crop-type parcels | Open (verify per release) | JRC / Zenodo, TorchGeo |
| Radiant MLHub ag labels | Legacy crop-type labels (e.g., Africa) | Mostly CC-BY (verify); now hosted on Source Cooperative | Source Cooperative |
| CropHarvest | Global crop/non-crop and crop-type labelled points (NASA Harvest) | Open (verify) | GitHub/Zenodo, TorchGeo |
| Pakistan Bureau of Statistics; Crop Reporting Service Punjab | District crop area/production (wheat, rice, cotton, sugarcane) | Publicly published; no formal open licence | PDF/Excel reports (manual extraction) |
| GEOGLAM Crop Monitor | Monthly crop-condition assessments | Public reports | cropmonitor.org |
| GADM | Admin boundaries | **Non-commercial restriction** for redistribution, so avoid for consulting deliverables | gadm.org |
| geoBoundaries | Admin boundaries | Mostly CC-BY 4.0 / ODbL | geoboundaries.org, GEE |
| OpenStreetMap | Roads, canals, landuse | ODbL (share-alike on derived databases) | Geofabrik, Overpass |

**Platform licensing note.** Earth Engine's free tier is for non-commercial use, and commercial plans were reported at $500/month for Basic in October 2026.\[82\] For consulting deliverables, run production on Microsoft Planetary Computer, AWS or CDSE, and pull AlphaEarth from the GCS or Source Cooperative COGs. Keep Earth Engine for prototyping.

### 7. Gap analysis: five candidate projects

Your portfolio already covers change detection, methane, floods, urban heat and informal settlements, all urban or hazard topics. Agriculture, water accounting, time-series phenology and an explicit US↔Gulf transfer story are all missing.

| # | Project | Buyer / employer | Open-data buildability | 4–8 week feasibility | Differentiation | Overall |
|---|---|---|---|---|---|---|
| 1 | **Desert Fodder Water Ledger** (center-pivot detection + alfalfa classification + ET, Arizona → Saudi Arabia) | Saudi MEWA/Estidama-type agencies, GCC water consultancies, SALIC-type investors; US water districts; Deere/Bayer/Regrow | High (CDL, OpenET, HLS, AEF, GRACE) | Yes (8 weeks) | Very high | **Best** |
| 2 | **Punjab Rice-Residue Burn Undercount** (Sentinel-2 burned area vs VIIRS active-fire counts, Pakistan vs India Punjab) | Punjab EPD/smog programs, air-quality NGOs, MRV firms, Deere (residue detection) | High (S2, FIRMS, CREAMS events for India side) | Yes (6 weeks) | High | Strong runner-up |
| 3 | **Wheat drought index-insurance trigger with basis-risk audit** (Pakistan Punjab or US Plains) | Insurers, reinsurers, microfinance, World Bank-type programs | Medium (CHIRPS, ERA5, SMAP, NDVI; Pakistan district yields are PDF-only) | Yes | Medium-high | Good |
| 4 | **County corn/soy yield nowcast with EO embeddings vs USDA forecasts** | Commodity traders, ag-finance | High (NASS, HLS, ERA5, AEF) | Yes | Low-medium (crowded) | OK |
| 5 | **EUDR plot screening toolkit** (cocoa/coffee plots vs 2020 forest baseline) | Importers, compliance SaaS | High | Yes | Low (crowded; open commodity maps exist) | Timely but commoditized |

**Idea 1: Desert Fodder Water Ledger (recommended; full design below).**

**Idea 2: Punjab Rice-Residue Burn Undercount.**
- *Problem.* Active-fire counts are the official metric, but farmers have shifted burning towards the hours between satellite overpasses. In Indian Punjab, VIIRS detections fell from 87,883 (2016) to 4,235 (2025), and the night-pass share rose from 1.8% to 8.7% (Stubble Fire Watch analysis of NASA FIRMS).\[83\] iFOREST's Stubble Burning Status Report 2025 says burnt area has fallen far more slowly than fire counts.\[84\] Pakistani Punjab, by contrast, had 12,364 VIIRS fire spots in 2025 versus 3,714 in Indian Punjab, according to HamariHawa as reported by Daily Times.\[85\] A separate open analysis counts 13,674, so the totals depend on the time window and sensor.\[83\] The Pakistan Air Quality Initiative counted 18,825 detections from 1 October to 9 November 2026, about 16,714 of them likely crop-residue fires. Rice covers about 6.8 million acres of Pakistani Punjab,\[86\] and Daily Times reports Pakistan has no comparable official public daily fire-count series.\[85\]
- *Methods.* Map the rice area (Sentinel-1 SAR backscatter time series plus Sentinel-2), map burned area with Sentinel-2 dNBR/BAIS2 and a U-Net trained on manually labeled scars, then compute a "burned hectares per fire detection" undercount ratio by district and year.
- *Validation.* Use CREAMS geolocated events for the Indian side, manual photo-interpretation samples, and MODIS MCD64A1 burned area.
- *Deliverables.* District dashboard, smog-season early-warning notebook, write-up.
- *Risks.* Cloud and haze in October–November (mitigate with SAR); the story is weaker for US/GCC buyers.

**Idea 3: Drought index-insurance trigger with basis-risk audit.**
- *Problem.* Index insurance fails when the payout index diverges from actual losses (basis risk).
- *Methods.* Build candidate indices (CHIRPS SPI, ERA5-Land soil moisture, SMAP, HLS NDVI anomaly) and simulate payouts.
- *Validation.* Quantify basis risk against district yields (PBS/CRS Punjab, or NASS counties for a US version).
- *Deliverables.* Pricing notebook plus an interactive trigger explorer.
- *Risks.* Pakistani district yields must be extracted manually from PDFs, and actuarial framing needs care.

**Idea 4: County yield nowcast.**
- *Methods.* Compare AEF embeddings, an HLS phenology model and an ERA5 weather model against USDA's in-season forecasts.
- *Value and risk.* Good for commodity-trading roles, but the most crowded idea; differentiation comes only from rigorous out-of-year validation.

**Idea 5: EUDR screening.**
- *Approach.* Point-in-polygon screening of farm plots against 2020 forest baselines and Forest Data Partnership commodity maps.
- *Risk.* Very timely, but low differentiation because open CC-BY maps and many SaaS vendors already exist.

---

## Recommendation: Build the "Desert Fodder Water Ledger"

### Why this project wins
1. **Policy timing.** Saudi Arabia's perennial-fodder ban on the sedimentary shelf started on 16 November 2026, extending the 2018 phase-out.\[1\] Smart meters on wells already show the state wants data-driven enforcement.\[29\] A tool that maps which pivots still grow perennial fodder, and estimates their water use, is a concrete product for agencies and consultancies.
2. **US–Gulf bridge.** The same alfalfa–groundwater issue exists in the US Southwest. UN trade data cited by Arab News show the US supplied 59% of Saudi hay and forage imports in 2025, and Saudi-owned alfalfa operations in Arizona (Almarai's Fondomonte) have been at the centre of a groundwater controversy. You validate where ground truth is free (Arizona: CDL crop labels plus 30 m OpenET ET) and transfer to where buyers are (Saudi Arabia). Transfer learning with explicit domain-shift checks is exactly what senior hiring managers probe.
3. **It matches job-ad keywords exactly:** irrigation mapping, crop-type mapping, yield/biomass-proxy reasoning, data fusion, ET physics, foundation-model embeddings and deployment.
4. **It complements your portfolio.** Your Riyadh UHI and Makkah flood projects give you Saudi credibility, and this adds agriculture and water accounting.
5. **There is prior science to cite but no open product.** López Valencia et al. (HESS, 2020) estimated groundwater abstraction for more than 5,000 center-pivot fields in Al Jawf.\[87\]\[88\] A 2026 Frontiers GRACE study found the MODIS MCD12Q1 cropland product "shows no measurable sensitivity to the Kingdom's center-pivot" agriculture.\[89\] Coarse global products miss this, which is the gap you fill.

### Design

- **Problem statement.** "Which center-pivot fields in Saudi Arabia's sedimentary-shelf regions are growing perennial fodder, and how much groundwater do they consume, before and after the November 2026 ban?"
- **Study areas.**
  - *Training/validation:* Arizona (e.g., La Paz and Maricopa county alfalfa belts) and optionally California's Imperial Valley.
  - *Transfer:* Saudi Al Jawf, Tabuk, Hail and Wadi Ad-Dawasir.
- **Data.**
  - HLS and Sentinel-2 time series (MPC/CDSE STAC)
  - Sentinel-1 (to detect irrigation and moisture through clouds or dust)
  - AlphaEarth annual embeddings (GCS/Source Cooperative COGs)
  - USDA CDL (alfalfa vs other crops)
  - OpenET monthly ensemble (ET ground truth, Arizona)
  - ERA5-Land reference ET and weather
  - Landsat thermal (for a simple energy-balance/SSEBop-style ET in Saudi Arabia)
  - FAO WaPOR (cross-check ET in Saudi Arabia)
  - GRACE/GRACE-FO (regional groundwater-storage context)
  - geoBoundaries (admin units; avoid GADM)
  - ESA WorldCereal / WorldCover (cropland masks)
- **Methods.**
  1. *Pivot detection.* A fast baseline (Hough circle transform on max-NDVI composites), then a U-Net or Mask R-CNN instance segmentation trained on about 500 hand-labeled pivots plus CDL-masked circles. Optionally use SAM-style prompting to speed up labelling.
  2. *Crop classification* (perennial alfalfa vs seasonal wheat/fodder vs fallow). Compare three feature sets: (a) harmonic NDVI/EVI phenology features plus LightGBM, (b) AlphaEarth embeddings plus logistic regression or LightGBM, and (c) a pixel-time-series foundation model (Presto or Prithvi-EO-2.0 via TerraTorch). Alfalfa's signature is multiple harvest cycles a year (a saw-tooth NDVI pattern), which is physically interpretable.
  3. *Water use.* In Arizona, fit field-level ET models (ERA5 reference ET × NDVI-based crop coefficient, plus embeddings) against OpenET. In Saudi Arabia, apply the model, cross-check against WaPOR and a Landsat thermal SSEBop-style estimate, and convert to volume with an irrigation-efficiency assumption for center pivots.
  4. *Policy analytics.* Per-region inventory of active pivots (2017–2026), perennial-fodder share, estimated m³/year, and the "switch to seasonal" savings scenario based on Estidama's claim of roughly 50% water savings.\[1\]
- **Validation (all open).**
  - Arizona: classification against CDL, using spatially blocked cross-validation by county or tile; ET against OpenET (RMSE, bias, R²).
  - Saudi Arabia: a stratified random sample of about 300 pivots labeled by visual time-series interpretation, with confusion matrix and area-adjusted accuracy following good-practice area estimation. Compare pivot counts and abstraction volumes against López Valencia et al.'s Al Jawf numbers and the GRACE storage trend.
- **Deliverables.**
  1. A public GitHub repo: a pip-installable package, STAC-based pipeline, tests, a model card and a data-licence table.
  2. A web app (Streamlit or Leafmap/Solara with COG/PMTiles tiles) showing pivots coloured by crop class and water use, with a before/after-ban toggle and a CSV/GeoParquet export.
  3. A 2,000-word technical write-up plus a 2-page "client brief" for GCC water and agriculture agencies (consider an Arabic summary).
  4. A short Loom demo video.
- **Risks and mitigations.**
  - No official Saudi pivot-level ground truth → transparent sampling-based accuracy assessment.
  - The "sedimentary shelf" ban boundary may not be published as open GIS → approximate from public geological maps and state the assumption.
  - ET models in hyper-arid settings → report uncertainty bands and cross-model spread.
  - Political sensitivity → frame as water-productivity analytics, not enforcement.
  - Earth Engine licensing for commercial reuse → keep the production pipeline on MPC/CDSE with COGs.

### Week-by-week plan (8 weeks)

| Week | Work | Output |
|---|---|---|
| 1 | Scope AOIs; build STAC loaders (HLS, S1, S2), CDL and OpenET extraction; licence table | Repo skeleton, data README |
| 2 | Pivot detection: Hough baseline, label about 500 pivots, train U-Net/instance model; evaluate IoU/F1 in Arizona | Pivot detector v1 |
| 3 | Crop classification in Arizona: phenology+LightGBM vs AEF embeddings vs Presto/Prithvi; spatial CV | Benchmark table |
| 4 | ET modelling vs OpenET; uncertainty; feature importance | ET model + validation plots |
| 5 | Transfer to Saudi regions (2017–2026); domain-shift diagnostics; label a 300-pivot validation sample | Saudi inventory v1 + accuracy report |
| 6 | Water accounting, ban before/after analysis, WaPOR/thermal cross-checks, GRACE context | Regional water ledger |
| 7 | Web app, API/export, tests, CI, model card | Deployed demo |
| 8 | Write-up, client brief, video, LinkedIn/blog post; outreach to GCC consultancies and US ag-analytics recruiters | Launch package |

If you only have 4–5 weeks, drop the foundation-model comparison and the SAR features, and keep the CDL/OpenET validation. That validation is what makes the project credible.

---

## Benchmarks, competitions and open-source projects to learn from

- **Fields of The World (FTW).** Benchmark, baselines (ftw-baselines), ftw-tools CLI, TorchGeo loaders, and a global 2024–2025 CC-BY field-boundary product.\[63\]\[81\] Use it for field polygons rather than rebuilding delineation.
- **ESA WorldCereal.** Open MIT-licensed processing system (openEO on CDSE), Processing Hub, custom crop-model training since March 2025, harmonized reference data on Zenodo.\[49\]\[90\]\[91\] A good model for how a "product" is packaged.
- **NASA Harvest.** CropHarvest dataset and Presto pixel-time-series model (open repos), plus GEOGLAM Crop Monitor reports.
- **TorchGeo datasets.** CDL, EuroCrops, FTW, AgriFieldNet, South Africa crop type, CropHarvest. Use them to benchmark your classifier quickly.
- **Competitions.** Zindi/Radiant Earth agriculture challenges (e.g., Spot the Crop, AgriFieldNet India), CGIAR crop-yield challenges and similar Kaggle/DrivenData events. Read the winning solutions for phenology-feature engineering and spatial-validation tricks.
- **Stubble Fire Watch (GitHub).** An open dataset and analysis of FIRMS fires, burned area and CREAMS events for the Indo-Gangetic Plain.\[83\] It is the ideal starting point if you choose Idea 2.
- **AlphaEarth tutorials** (Google Earth Engine docs, Source Cooperative mirror) and the AEF paper, which includes crop-type and OpenET evaluations.

---

## Caveats

- **Market-size figures** come from commercial research firms with opaque methods. They disagree by up to 3× on 2034–2035 forecasts and are internally inconsistent in places (MarketsandMarkets' US vs North America figures). Use ranges and cite them as estimates.
- **GCC hiring evidence is thin.** Gulf demand is inferred from policy (water bans, NFSS 2051) and investment flows, not from many visible job postings. Expect consulting and tender routes rather than job boards.
- **The older Bayer/Climate and Regrow postings** are probably closed. They show skills and pay bands, not open roles. Some salary data come via aggregators.
- **Pakistani Punjab fire-count totals** differ between sources (12,364 vs 13,674 for 2025, and 2026 counts by window) because time windows, sensors and land masks differ. Satellite overpass timing also biases all active-fire counts downward.\[84\]
- **Licences need checking before commercial use**, especially those marked "verify" (CHIRPS, WaPOR, AI4Boundaries/EuroCrops, CropHarvest, Radiant legacy labels), the FTW benchmark's per-country licences, GADM's non-commercial terms, and Earth Engine's non-commercial free tier.
- **Status of some named vendors was not re-verified** for this report (EOSDA, OneSoil, Farmers Edge, Taranis, Agremo, Descartes Labs). Check their current status before referencing them in interviews or proposals.

## Sources

1. [Saudi Arabia tightens curbs on water-intensive fodder cultivation](https://www.arabnews.pk/saudi-arabia/saudi-arabia-tightens-curbs-on-water-intensive-fodder-cultivation-3009742)
2. [Arab News](https://www.arabnews.com/saudi-arabia/saudi-arabia-tightens-curbs-on-water-intensive-fodder-cultivation-3015556)
3. [Remote Sensing Technology for Agriculture Market Size, Share, and Industry Report 2030](https://www.databridgemarketresearch.com/reports/global-remote-sensing-technology-for-agriculture-market)
4. [Remote Sensing Technology for Agriculture Market Share Report 2026-2030](https://www.thebusinessresearchcompany.com/report/remote-sensing-technology-for-agriculture-global-market-report)
5. [How did the Kingdom of Saudi Arabia reduce the gap between water demand and supply: lessons for future sustainable water resource planning](https://link.springer.com/article/10.1007/s43995-026-00296-4)
6. [Bridging Farm and Table: AgriFoodTech in the UAE](https://www.orfonline.org/research/bridging-farm-and-table-agrifoodtech-in-the-uae)
7. [Roundtable Roundup : AgriFoodTech in the UAE - ORF Middle East](https://orfme.org/research/roundtable-roundup-agrifoodtech-in-the-uae/)
8. [Staff Remote Sensing Scientist — John Deere · freehire](https://freehire.me/jobs/staff-remote-sensing-scientist-john-deere-h4eh6cfc)
9. [Senior Staff Remote Sensing Scientist — John Deere · freehire](https://freehire.me/jobs/senior-staff-remote-sensing-scientist-john-deere-7hlvzm47)
10. [Precision Farming Market Size, Share & Forecast 2026-2033](https://www.marketsandmarkets.com/Market-Reports/precision-farming-market-1243.html)
11. [Precision Farming Market worth \$21.45 billion by 2032 - Exclusive Report by MarketsandMarkets™](https://www.prnewswire.com/news-releases/precision-farming-market-worth-21-45-billion-by-2032---exclusive-report-by-marketsandmarkets-302489347.html)
12. [Precision Farming Market Size, Forecasts Report 2026-2035](https://www.gminsights.com/industry-analysis/precision-farming-market)
13. [Precision Agriculture Market Size, Growth & Industry Report, 2034](https://www.fortunebusinessinsights.com/precision-agriculture-market-102431)
14. [Precision Agriculture Market Size, Share, Trends, Analysis, and Forecast 2025-2034](https://www.researchandmarkets.com/reports/6088243/precision-agriculture-market-size-share)
15. [Precision Agriculture Market Size, Share & Forecast to 2034](https://www.researchandmarkets.com/report/precision-agriculture?utm_code=rl_4h9cvj&utm_exec=jamu273prd)
16. [Precision Agriculture Market Size, Share & Trends](https://www.emergenresearch.com/industry-report/precision-agriculture-market)
17. [Digital Farming Market Share, Size](https://www.fortunebusinessinsights.com/digital-farming-market-106784)
18. [Digital Agriculture Market Size, Trends, Opportunities - 2035](https://www.marketresearchfuture.com/reports/digital-agriculture-market-10695)
19. [Agriculture Sensing and Monitoring Devices Market - Global Strategic Business Report](https://www.researchandmarkets.com/reports/6094604/agriculture-sensing-monitoring-devices-market)
20. [North America Precision Farming Market report 2025- 2032 \[294 Pages & 177 Tables\]](https://www.marketsandmarkets.com/Market-Reports/north-america-precision-farming-market-66054106.html)
21. [US Precision Farming Market Size, Share,Trends, Growth Analysis Report, 2030](https://www.marketsandmarkets.com/Market-Reports/geography/precision-farming-market/US)
22. [Middle East And Africa Agriculture Analytics Market Report](https://www.marketdataforecast.com/market-reports/middle-east-and-africa-agriculture-analytics-market)
23. [Middle East & Africa Smart Agriculture Market Size & Outlook](https://www.grandviewresearch.com/horizon/outlook/smart-agriculture-market/mea)
24. [Smart Agriculture and Farming Market Size, Share, Trends](https://www.marketgrowthreports.com/market-reports/smart-agriculture-and-farming-market-117517)
25. [Digital Agriculture Market Size, Growth](https://www.industryresearch.biz/market-reports/digital-agriculture-market-105500)
26. [Business Reporter - News - Space data fuels India's farming innovation drive](https://www.business-reporter.co.uk/news/space-data-fuels-indias-farming-innovation-drive-10452)
27. [Agricultural Data Platform Gro Intelligence Shuts Down After Financial Struggles : TechMoran](https://techmoran.com/2024/06/03/agricultural-data-platform-gro-intelligence-shuts-down-after-financial-struggles/)
28. [Agriculture Insights Platform Gro Intelligence To Shut Down](https://techlabari.com/agriculture-insights-platform-gro-intelligence-to-shut-down/)
29. [The water–energy nexus in Saudi Arabia’s agriculture sector: Water demand forecasts and policy implications - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2352484726007213)
30. [FOOD SECURITY IN THE UAE: AGTECH OPPORTUNITIES SUMMARY](https://www.s-ge.com/sites/default/files/publication/free/s-ge-20204-c7-uae-food-security-agtech.pdf)
31. [UNITED ARAB EMIRATES (UAE)](https://vm.ee/sites/default/files/documents/2024-10/UAE%20Food%20&%20FoodTech.pdf)
32. [AgTech Sector In The UAE: An Ambitious Goal To Boost Local Food Production](https://igrownews.com/agtech-sector-in-the-uae-an-ambitious-goal-to-boost-local-food-production/)
33. [AGRITECH SECTOR HEAT MAP](<https://www.moet.gov.ae/documents/20121/0/2021+06+21+Agritech+Sector+Heatmap+(1).pdf/3a45d221-4d83-8be7-a7f2-bcc6754ae9a8?t=1654764810701>)
34. [Pure Harvest Smart Farms, Ltd. Asset Profile](https://www.preqin.com/data/profile/asset/pure-harvest-smart-farms--ltd-/213249)
35. [UAE-based agtech to raise at least \$100mln by year-end](https://www.zawya.com/en/wealth/alternative-investments/uae-based-agtech-to-raise-at-least-100mln-by-year-end-report-u17suhch)
36. [SatSure Funding 2026: \$15 million Raised](https://www.netfigo.com/startup/satsure/)
37. [SatSure: Satellite data analytics for banks and farms](https://spacebandits.io/startups/satsure)
38. [How Prateep Basu and SatSure Are Turning Satellite Pixels Into Farm Loans](https://www.founderthesis.com/p/how-prateep-basu-and-satsure-are)
39. [Satellite data for farm loans: SatSure raises Rs 60 crore from IN-SPACe-anchored fund](https://indianstartupnews.com/funding/satellite-data-for-farm-loans-satsure-raises-rs-60-crore-from-in-space-anchored-fund-12829119)
40. [EU Regulation on Deforestation-free products](https://en.wikipedia.org/wiki/EU_Regulation_on_Deforestation-free_products)
41. [Is the EUDR delayed? Current status and every confirmed date](https://konstata.com/eudr/is-the-eudr-delayed)
42. [EU Deforestation Regulation: Commission publishes simplification package ahead of December 2026 application date](https://www.hlc.com/en/publications/eu-deforestation-regulation-commission-publishes-simplification-package-ahead-of-december-2026)
43. [EUDR: Agreement on Postponement of Application Date](https://www.maak-law.com/product-compliance-netherlands/eudr-agreement-postponement-application-date/)
44. [Scaling Transparency: Annual, Pan-Tropical Commodity Maps Powered by AlphaEarth Foundations](https://medium.com/google-earth/scaling-transparency-annual-pan-tropical-commodity-maps-powered-by-alphaearth-foundations-5f4066b5dd13)
45. [AlphaEarth Foundations Satellite Embeddings: Now Available on Google Cloud Storage](https://medium.com/google-earth/alphaearth-foundations-satellite-embeddings-now-available-on-google-cloud-storage-f9ab0f7252d6)
46. [AlphaEarth Foundations — Scientific AI models — Open Source AI Map](https://www.aipotluck.org/product/alphaearth-foundations)
47. [AlphaEarth satellite embeddings in Python](https://www.technicalgis.com/tutorials/alphaearth-satellite-embeddings-python/)
48. [2025-7-29 AlphaEarth Foundations: An embedding field model for accurate and](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphaearth-foundations-helps-map-our-planet-in-unprecedented-detail/alphaearth-foundations.pdf)
49. [Deploying Geospatial Foundation Models in the Real World: Lessons from WorldCereal](https://arxiv.org/pdf/2508.00858)
50. [Technical Specification](https://docs.planet.com/data/planetary-variables/crop-biomass/techspec/)
51. [Planet’s Newest Planetary Variable, Automated Field Boundaries](https://www.planet.com/pulse/planets-newest-planetary-variable-automated-field-boundaries/)
52. [Indigo approaches a megaton of carbon removals stored in US cropland](https://www.indigoag.com/pages/news/indigo-approaches-a-megaton-of-carbon-removals-stored-in-us-cropland)
53. [Indigo accelerates soil carbon removals for Microsoft in second collaboration](https://www.altitudelsv.com/post/indigo-accelerates-soil-carbon-removals-for-microsoft-in-second-collaboration)
54. [Remote Regrow Ag Inc./ML Data Scientist Job](https://careervault.io/remote/regrow-ag-inc-34928/data/ml-data-scientist-remote-canada-5193272)
55. [Senior Geospatial Data Scientist at Regrow](https://goodgigs.app/job/senior-geospatial-data-scientist-at-regrow)
56. [Jr Data Scientist at Regrow Ag Inc.](https://startup.jobs/jr-data-scientist-regrow-ag-inc-4263617)
57. [Climate hiring Geospatial Data Scientist in San Francisco, California, United States](https://www.linkedin.com/jobs/view/geospatial-data-scientist-at-climate-3511007703)
58. [Staff Remote Sensing Scientist](https://virtualjobs.usnlx.com/atlanta-ga/staff-remote-sensing-scientist/8094DCE362214E37B6C7F77946BA0B4F/job/)
59. [AI In Agriculture India 2026](https://www.agrijob.in/ai-agriculture-india-2026-startups-machine-learning-crop-yield/)
60. [Saudi Arabia AgriTech Sector — SALIC, Food Security, Indoor Farming, Aquaculture, and Desert Agriculture — Invest Riyadh](https://investriyadh.ai/sectors/agritech-sector/)
61. [NASA Harvest Africa's Public-Private Partnership; FoodShot Global's GroundBreaker Prize; Planet and Harvest Sign New Partnership; and more!](https://myemail.constantcontact.com/NASA-Harvest-Africa-s-Public-Private-Partnership--FoodShot-Global-s-GroundBreaker-Prize--Planet-and-Harvest-Sign-New-Partnership.html?soid=1130191479667&aid=y6xJMsYMhQ4)
62. [(PDF) OpenET: Filling a Critical Data Gap in Water Management for the Western United States](https://www.researchgate.net/publication/355881557_OpenET_Filling_a_Critical_Data_Gap_in_Water_Management_for_the_Western_United_States)
63. [Fields of The World: A Global Field Boundary Ecosystem](https://fieldsofthe.world/)
64. [Remote Google Earth Engine Jobs](https://remote.recruit.net/search-google-earth-engine-jobs)
65. [Flexible Remote Sensing GIS Professor Jobs](https://www.indeed.com/q-remote-sensing-gis-professor-jobs.html)
66. [Climate is looking for Geospatial Data Scientist.](https://jobs.jobvite.com/the-climate-corporation/job/oDthjfwq)
67. [Geospatial Data Engineer at The Climate Corporation (Bayer Crop Science)](https://echojobs.io/job/the-climate-corporation-bayer-crop-science-geospatial-data-engineer-rpum2)
68. [ML Data Scientist with Regrow Ag](https://www.escapethecity.org/opportunity/36009-ml-data-scientist-at-regrow-ag)
69. [Geographers : Occupational Outlook Handbook: : U.S. Bureau of Labor Statistics](https://www.bls.gov/OOH/life-physical-and-social-science/geographers.htm)
70. [Geospatial Data Scientist: Average Salary & Pay Trends 2026](https://www.glassdoor.com/Salaries/geospatial-data-scientist-salary-SRCH_KO0,25.htm)
71. [\$30-\$35/hr Remote Sensing Agriculture Jobs Hiring Now May 26](https://www.ziprecruiter.com/Jobs/Remote-Sensing-Agriculture)
72. [Postdoctoral Research Fellow in King Abdullah University, Saudi Arabia](https://researchersjob.com/postdoctoral-research-fellow-king-abdullah-university/)
73. [OpenET: Satellite Evapotranspiration Data — CASRAI](https://casrai.org/guides/openet)
74. [agencies announce bold initiative fill water management data gap western us](https://www.usgs.gov/news/agencies-announce-bold-initiative-fill-water-management-data-gap-western-us)
75. [NASA: OpenET Launches a New API \~ MAVEN'S NOTEBOOK](https://mavensnotebook.com/2023/10/04/nasa-openet-launches-a-new-api/)
76. [OpenET](https://water.usgs.gov/catalog/datasets/d3f21635-253a-4254-9ca3-12c0df92fcc4/)
77. [ESA WorldCereal 10m (ESA Consortium) · Sources · UFFDA](https://uffda.ag/sources/esa-worldcereal/)
78. [WorldCereal 10m Cereal Crops](https://geodataviewer.com/datasets/agriculture/worldcereal/)
79. [AlphaEarth Foundations GCS data | Google for Developers](https://developers.google.com/earth-engine/guides/aef_on_gcs_readme)
80. [The first global agricultural field boundary map at 10 m resolution Caleb](https://www.microsoft.com/en-us/research/wp-content/uploads/2026/04/FTW_Global_Map_v1.1.pdf)
81. [agricultural-monitoring-ftw/datasheet.md at main · climatechange-ai-tutorials/agricultural-monitoring-ftw · GitHub](https://github.com/climatechange-ai-tutorials/agricultural-monitoring-ftw/blob/main/datasheet.md)
82. [Free Satellite Model That Makes Per-Scene Pricing Look Like a Scam](https://www.beri.net/article/alphaearth-vs-prithvi-vs-clay-geospatial-foundation-models-pinned-embeddings-per-scene-imagery-cost)
83. [GitHub - reclaimchennai/stubble-fire-watch: Crop-residue fires, burned area, smoke and air quality over Punjab, Haryana and the Indo-Gangetic Plain, 2003-2026: live map, analysis and open data (NASA FIRMS, MODIS, GEOS-FP, ICAR-IARI CREAMS, CPCB) · GitHub](https://github.com/reclaimchennai/stubble-fire-watch)
84. [satellites miss majority of stubble fires delhi air pollution underestimated report](https://www.tribuneindia.com/news/delhi/satellites-miss-majority-of-stubble-fires-delhi-air-pollution-underestimated-report)
85. [Crop fires in Pakistan's Punjab exceed India's Punjab by four times - Daily Times](https://dailytimes.com.pk/1574971/crop-fires-in-pakistans-punjab-exceed-indias-punjab-by-four-times/)
86. [The burning question - Newspaper - DAWN.COM](https://www.dawn.com/news/2044803/the-burning-question)
87. [(PDF) Mapping groundwater abstractions from irrigated agriculture: big data, inverse modeling, and a satellite–model fusion approach](https://www.researchgate.net/publication/346847300_Mapping_groundwater_abstractions_from_irrigated_agriculture_big_data_inverse_modeling_and_a_satellite-model_fusion_approach)
88. [(PDF) Mapping groundwater abstractions from irrigated agriculture: big data, inverse modeling and a satellite-model fusion approach](https://www.researchgate.net/publication/339486255_Mapping_groundwater_abstractions_from_irrigated_agriculture_big_data_inverse_modeling_and_a_satellite-model_fusion_approach)
89. [Frontiers](https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2026.1975725/full)
90. [WorldCereal harmonized reference datasets - extended and updated](https://pure.iiasa.ac.at/id/eprint/21207/)
91. [WorldCereal: Empowering Global Crop Mapping with Custom Data and Cloud Tools](https://remotesensing.vito.be/news/worldcereal-empowering-global-crop-mapping-custom-data-and-cloud-tools)

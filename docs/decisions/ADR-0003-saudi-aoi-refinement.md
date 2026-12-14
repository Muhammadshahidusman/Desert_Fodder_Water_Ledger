# ADR-0003: Saudi AOIs refined from multi-year vegetation clusters

Status: accepted (2026-12-14)

## Context
The Saudi AOIs in `config/aois.yaml` started as rough bboxes. Week 1 asked for a
tighter polygon: the convex hull of the HLS max-NDVI >= 0.45 mask, buffered 2 km.
Checks at 300 m on the 2023 max-NDVI showed two problems.

1. The convex hull hardly tightens the box. It covered 72% (Al Jawf), 50% (Tabuk),
   95% (Hail) and 78% (Wadi Ad-Dawasir) of the bbox, even after dropping clusters
   smaller than 4 pixels (36 ha). Pivot farms are scattered across each region.
2. Three bboxes cut off vegetation. A 20 km ring outside the box held 19% (Tabuk),
   49% (Hail) and 19% (Wadi Ad-Dawasir) as many vegetated pixels as the box itself.
   Al Jawf: 3%.

## Decision
* Bboxes widened toward the side with the spill (counts of vegetated 300 m pixels in
  20 km strips outside the old box):
  * Tabuk east 37.4 to 37.8 and north 28.9 to 29.1 (east 606, north 189).
  * Hail east 42.6 to 43.0 and north 28.0 to 28.2 (east 3,827, north 1,456).
  * Wadi Ad-Dawasir south 19.9 to 19.7 (south 2,290).
* Refined polygon = union of vegetation clusters (>= 4 pixels at 300 m), each buffered
  2 km (`aoi_refine.method: clusters`). The convex hull stays available
  (`--method convex_hull`).
* The mask is the max NDVI over the sample years 2017, 2020, 2023 and 2025, not one
  year, so a field fallow in one year still falls inside the AOI for the 2017 to 2026
  inventory. All of 2017 to 2025 in one request (about 10,000 HLS scenes per AOI)
  exceeds Earth Engine's interactive memory limit. In Al Jawf the sample years add
  24% vegetated pixels over 2023 alone (40,992 against 32,978).
* Every run reports vegetated pixels in a 20 km ring outside the bbox and flags the
  AOI when the ring holds more than 10% of the inside count.

## Result (2026-12-14, sample years, 300 m)
| AOI | Vegetated pixels | Refined km2 | Bbox km2 | Outside-ring share |
|---|---|---|---|---|
| sa_al_jawf | 40,992 | 9,546 | 20,521 | 4% |
| sa_tabuk | 10,005 | 3,995 | 23,444 | 9% |
| sa_hail | 24,349 | 8,212 | 28,496 | 21% (flagged) |
| sa_wadi_ad_dawasir | 21,581 | 7,057 | 21,022 | 3% |

## Consequences
* Earth Engine exports shrink by 2 to 6 times compared with the bbox.
* Hail still spills east into the Al-Qassim pivot belt after widening (21% in the 2023
  check). Clipping Hail to its geoBoundaries ADM1 polygon is a Week 2 decision.
* The AOIs remain regional study windows, not the legal ban boundary.

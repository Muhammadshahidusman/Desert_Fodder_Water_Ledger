# ADR-0004: FTW, not CSB circles, as the US pivot reference

Status: proposed (2026-12-14), used as default pending owner confirmation. TRD 9.5.
Revert with `reference.us_source: csb` in config/settings.yaml.

## Context
Pivot F1 in the US used CSB polygons with circularity >= 0.85. CSB traces 30 m CDL
pixels and merges neighbouring fields, so very few circles survive: 7 active circles in
La Paz 2023 (13 to 16 ha each). Typical La Paz pivots are about 50 ha. A reference of
7 small fields cannot measure detector F1.

The first La Paz 2023 run gave 1,929 detections, 0 matches, F1 0.0. The median
detection was 7.07 ha, the minimum radius. Most detections were Hough artefacts at
rectangle corners and inside large vegetated blocks.

## Decision
1. US pivot reference = Fields of The World (FTW) state files `US_AZ` (422,878,951
   bytes) and `US_CA` (629,136,095 bytes), clipped to the TIGER county polygon, with
   the same circle filter as Saudi Arabia. CSB stays available (`--us-source csb`).
2. One reference source for the US and Saudi Arabia, so US F1 and Saudi agreement
   measure the same thing.
3. Detector: keep a circle only if the vegetated share inside exceeds the share in the
   ring 1.1r to 1.3r by `min_ring_contrast`, then apply non-maximum suppression.
   Thresholds are calibrated with `dfwl tune-pivots` on training AOIs only.

## Consequences
* FTW is itself a model output (2024 and 2025). US F1 is agreement with FTW, not
  accuracy against ground truth. Reports say so.
* FTW years differ from detection years; the nearest FTW year is used. Pivots are
  stable over 1 to 2 years, but fallow pivots in the detection year count as misses.
* Imperial County stays a hold-out: no tuning there.

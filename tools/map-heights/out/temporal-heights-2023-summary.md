# Temporal building heights 2023 — summary

Derived by `tools/map-heights/extract_heights.py` from Google Open Buildings 2.5D Temporal (2023-06-30, S2 token 39, EPSG:32643).
All counts are unique OSM `way/<id>` buildings; per-slug counts sum above the unique total because buildings on chunk boundaries are members of several slugs.

## Overall

| Metric | Value |
| --- | ---: |
| Raw snapshots | 20 |
| Raw building occurrences | 6911 |
| Unique buildings | 6814 |
| Duplicate occurrences deduped | 97 |
| Tiles accessed | 2 |
| Raster windows read | 42 |
| 512 px blocks in read windows | 380 |
| Status ok (no flags) | 6381 (93.6%) |
| Status flagged | 433 (6.4%) |
| With ≥1 valid height pixel | 6682 |
| Support pass (≥25% presence) | 6394 (93.8%) |
| Usable estimate | 6387 (93.7%) |
| Usable buckets (p75): low <15 m / mid 15–<40 m / high ≥40 m | 5894 / 469 / 24 |

### Usable building-height distribution (metres, p75 per building)

| n | min | p25 | median | p75 | p90 | max | mean |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6387 | 2.0 | 8.5 | 10.0 | 12.0 | 14.0 | 82.0 | 10.6 |

### Usable building-height distribution (metres, p50 per building)

| n | min | p25 | median | p75 | p90 | max | mean |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6387 | 1.5 | 7.5 | 9.5 | 11.0 | 13.5 | 77.0 | 9.9 |

### Flag counts (a building can carry several flags)

| Flag | Buildings |
| --- | ---: |
| `levels_mismatch` | 7 |
| `low_support` | 420 |
| `no_footprint_pixels` | 0 |
| `no_valid_heights` | 132 |
| `outside_coverage` | 0 |
| `p75_gt_90m` | 8 |

Flag rules: `low_support` = presence>0.5 on <25% of footprint pixels; `p75_gt_90m` = p75 > 90 m (dataset saturation artefact); `levels_mismatch` = |p75 − 3.2 × building:levels| > max(8 m, 0.5 × 3.2 × levels); `no_footprint_pixels`, `no_valid_heights`, `outside_coverage` are hard failures. `usable` = valid heights, support ≥25% and p75 ≤ 90 m (levels mismatch does not affect usability). Buckets and distributions use usable records only.

## Per slug

| Slug | Buildings | Ok | Flagged | Usable | Support pass | Low | Mid | High | p50 median | p75 median | p75 p90 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `corridor-18-125-a` | 107 | 95 | 12 | 95 | 95 (88.8%) | 94 | 1 | 0 | 8.5 | 9.5 | 11.8 |
| `corridor-18-125-b` | 67 | 51 | 16 | 51 | 51 (76.1%) | 51 | 0 | 0 | 8.0 | 8.5 | 11.4 |
| `corridor-18-125-c` | 7 | 1 | 6 | 1 | 1 (14.3%) | 1 | 0 | 0 | 6.0 | 6.5 | 6.5 |
| `corridor-18-125-d` | 52 | 32 | 20 | 32 | 34 (65.4%) | 29 | 3 | 0 | 7.5 | 8.2 | 14.5 |
| `corridor-18-125-e` | 276 | 241 | 35 | 241 | 243 (88.0%) | 234 | 7 | 0 | 7.5 | 8.5 | 10.5 |
| `corridor-18-15` | 558 | 495 | 63 | 495 | 496 (88.9%) | 468 | 27 | 0 | 8.5 | 9.0 | 13.0 |
| `corridor-18-52-f` | 672 | 656 | 16 | 657 | 657 (97.8%) | 619 | 34 | 4 | 10.0 | 10.5 | 14.0 |
| `corridor-18-62-a` | 483 | 456 | 27 | 456 | 456 (94.4%) | 448 | 8 | 0 | 8.0 | 9.0 | 11.5 |
| `corridor-18-62-b` | 144 | 137 | 7 | 137 | 137 (95.1%) | 130 | 4 | 3 | 7.5 | 8.0 | 11.5 |
| `corridor-18-62-c` | 104 | 92 | 12 | 92 | 92 (88.5%) | 74 | 17 | 1 | 9.5 | 10.0 | 22.4 |
| `corridor-18-62-f` | 100 | 95 | 5 | 95 | 95 (95.0%) | 66 | 29 | 0 | 11.5 | 12.0 | 23.6 |
| `corridor-18-63-d` | 338 | 327 | 11 | 327 | 327 (96.7%) | 318 | 9 | 0 | 9.0 | 10.0 | 12.0 |
| `corridor-18-63-e` | 307 | 300 | 7 | 300 | 300 (97.7%) | 265 | 34 | 1 | 9.5 | 10.5 | 15.5 |
| `corridor-18-63-f` | 79 | 67 | 12 | 67 | 67 (84.8%) | 56 | 11 | 0 | 10.5 | 11.0 | 16.6 |
| `sector125` | 55 | 50 | 5 | 50 | 50 (90.9%) | 17 | 28 | 5 | 18.5 | 19.5 | 39.9 |
| `sector15` | 1175 | 1069 | 106 | 1069 | 1069 (91.0%) | 1041 | 28 | 0 | 9.5 | 10.0 | 12.5 |
| `sector18` | 175 | 142 | 33 | 145 | 146 (83.4%) | 126 | 16 | 3 | 9.5 | 10.0 | 16.8 |
| `sector52` | 952 | 919 | 33 | 919 | 920 (96.6%) | 880 | 33 | 6 | 9.5 | 10.0 | 13.5 |
| `sector62` | 418 | 412 | 6 | 414 | 414 (99.0%) | 299 | 113 | 2 | 11.5 | 12.5 | 19.5 |
| `sector63` | 842 | 831 | 11 | 831 | 831 (98.7%) | 750 | 81 | 0 | 10.0 | 11.0 | 14.5 |

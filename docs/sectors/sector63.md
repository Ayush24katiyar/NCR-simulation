# Sector 63 — Industrial Estate

Playable map slice for the Sector 63 industrial estate, Noida, built by `tools/map-pipeline`.

## Source snapshot

- Raw snapshot: `tools/map-pipeline/data/sector63.raw.json`, copied byte-for-byte
  from the verified snapshot; Overpass was not refetched for either build.
- `fetchedAt`: 2026-12-29T13:05:41.503Z · 992 elements (990 ways, 2 nodes) · `source`: https://overpass-api.de/api/interpreter

## Config

| | |
| --- | --- |
| Slug / sectorId | `sector63` / 63 |
| Bbox | south 28.6125, west 77.38, north 28.6245, east 77.3935 |
| Origin | lat 28.6185, lon 77.38675 |
| Spawn | lat 28.61454, lon 77.38054, heading 0 — "Sector 63 Road x B Block Road junction" |
| Projected spawn | x -598.61, z 451.02 |
| Bounds | x -704..704, z -709..709 (metres; 1408 × 1418 m) |
| Routing | routeCount 5, minRouteLengthM 120, laneOffsetM 2, speedMin 6, speedMax 9, strategy `in-bounds`, maxCenterlineM 450, excludeService true |
| Quality flags | `inferKindsFromLanduse: true`, `polygonOverhangMaxM: 30` |

## Counts (payload 196,547 bytes)

| Buildings | Roads | POIs | Parks | Routes |
| --- | --- | --- | --- | --- |
| 842 | 126 | 3 | 4 | 5 |

- **Buildings:** kinds `industrial` 760, `commercial` 81, `other` 1
  (way/351330345). Height source `temporal-2023` 816, `height` tag 13,
  `fallback` 11, `reference` 2 (SBE Noida, Sector 63 large shed); heights
  4.0–22.0 m. 0 buildings skipped, no footprint overhangs bounds.
- **Roads:** classes `local` 102, `major` 21, `foot` 3 (6 skipped). Named ways:
  Sector 63 Road, B Block Road, Dharampal Satyapal Road (major); Lohia Road,
  A Block Road (local). 49 of 636 road points sit outside the bounds but within
  the 80 m keep margin.
- **POIs (3):** Brandconn Digital (node/10811810966, `company`); Corporate
  dhabba (node/13787692503, `kitchen`); Social Cults Pvt Ltd (way/350768867,
  `advertising_agency`). 8 unnamed/outside candidates skipped.
- **Parks (4):** way/71834200, way/71834254, way/71834290, way/71834312 (4
  skipped). All four footprints lie fully inside bounds.

## Routes

| Route id | Points | Loop length | Speed (m/s) | Edge points |
| --- | --- | --- | --- | --- |
| route/way/71686901/1 | 20 | 908.0 m | 8.57 | 0 |
| route/way/71686812/1 | 16 | 908.0 m | 6.36 | 0 |
| route/way/71686840/1 | 18 | 908.0 m | 8.56 | 0 |
| route/way/71686861/1 | 8 | 908.0 m | 7.73 | 0 |
| route/way/71686861/2 | 18 | 908.0 m | 6.79 | 0 |

All loops are in-bounds trimmed centerlines split at 450 m (2 × 450 m + 8 m
lane offset = 908 m); 0 points on any bounds edge.

## Data quality notes

- Quality rebuild changed: kinds `other` 761 / `commercial` 81 → `industrial`
  760 / `commercial` 81 / `other` 1 (landuse inference); parks 6 → 4 (overhang
  guard dropped way/71834270, 71.33 m past `minZ`, and way/864271196, 31.78 m
  past `minZ`); routes 2348–2851 m with 8 edge points → five 908 m in-bounds
  loops with 0 edge points. Roads and POIs unchanged.
- POI-sparse (3 POIs); heights are mostly temporal-2023 (816) plus 13 `height` tags, 11 fallbacks and 2 reference landmarks.
- Spawn is not inside any building collider expanded by 1.1 m (0 hits).
- Unverified: per-way skip reasons for the 6 roads and 4 parks (build reports
  skip counts only). Built offline from the committed snapshot, opt-in flags above.

## Attribution

© OpenStreetMap contributors · ODbL 1.0

## Verification

```sh
node tools/map-pipeline/verify-map.mjs apps/web/public/maps/sector63.json \
  --min-buildings 700 --min-roads 100 --min-pois 1 --min-parks 4
# [map:verify] PASS apps/web/public/maps/sector63.json
# [map:verify] counts: buildings 842, roads 126, pois 3, routes 5, parks 4
# [map:verify] info: 0 route point(s) on bounds edges (informational, not a failure)
```

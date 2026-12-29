# Noida Travel Corridors

Fourteen real OSM chunks that fill the road gaps between Sector 18 and Sectors
15, 52, 62, 63 and 125, so the six playable sectors sit in one coherent 1:1
Noida world instead of five isolated islands. Each chunk covers the real
intermediate area along an OSRM driving route (Sector 17/19/16 strip, Sectors
27–33, 53, 61, Sector 37 metro junction, Mahamaya Flyover, Amity Road), not
abstract connector geometry.

All chunks use the committed configs in `tools/map-pipeline/sectors/corridor-*.json`
(`kind: "corridor"`, `routing.strategy: "in-bounds"`, `maxCenterlineM: 450`,
`excludeService: true`, `inferKindsFromLanduse: true`, `polygonOverhangMaxM: 30`),
raw snapshots in `tools/map-pipeline/data/corridor-*.raw.json`, and built maps
in `apps/web/public/maps/corridor-*.json`. No vehicle, game, asset or existing
sector-map code was changed; Sector 18 remains the quality rebuild (now
173 buildings, 79,833 bytes after reference/temporal height integration).

## Source snapshots

- Fetched sequentially with `tools/map-pipeline/fetch-map.mjs` (10 s gap between
  chunks, one chunk at a time) on 2026-12-29, all from
  `https://overpass-api.de/api/interpreter`.
- Element counts match the planner's per-bbox count probes for all 14 chunks;
  all 14 snapshots finished on the first CLI run except `corridor-18-63-e`,
  whose first round failed (connection failures on the main endpoint, HTTP 504
  on the kumi fallback) and succeeded on the retry after a 75 s wait. No
  other retries were needed.
- Attribution: © OpenStreetMap contributors, Open Database License (ODbL) 1.0.

## Chunks

Bbox order is south, west, north, east. Counts are built-map array lengths;
payload bytes are the on-disk map JSON size.

| Slug | Bbox (S, W, N, E) | OSM elements (probe / fetched) | Raw bytes | Buildings | Roads | POIs | Parks | Routes | Map bytes | Verify |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `corridor-18-15` | 28.5726, 77.316, 28.5812, 77.3235 | 756 / 756 | 302,658 | 556 | 169 | 11 | 3 | 5 | 153,428 | PASS |
| `corridor-18-62-a` | 28.5699, 77.329, 28.579, 77.337 | 749 / 749 | 326,080 | 481 | 215 | 17 | 13 | 5 | 161,759 | PASS |
| `corridor-18-62-b` | 28.5758, 77.337, 28.5849, 77.345 | 330 / 330 | 133,948 | 144 | 141 | 22 | 8 | 5 | 59,648 | PASS |
| `corridor-18-62-c` | 28.5817, 77.345, 28.5908, 77.353 | 244 / 244 | 112,886 | 102 | 113 | 12 | 1 | 5 | 47,113 | PASS |
| `corridor-18-63-d` | 28.5876, 77.353, 28.5968, 77.361 | 495 / 495 | 216,418 | 338 | 123 | 9 | 5 | 5 | 105,068 | PASS |
| `corridor-18-63-e` | 28.5939, 77.361, 28.6026, 77.369 | 459 / 459 | 187,130 | 307 | 127 | 2 | 11 | 5 | 92,953 | PASS |
| `corridor-18-52-f` | 28.5939, 77.369, 28.6028, 77.379 | 923 / 923 | 348,241 | 672 | 215 | 12 | 10 | 5 | 182,861 | PASS |
| `corridor-18-62-f` | 28.6028, 77.3695, 28.612, 77.376 | 265 / 265 | 125,175 | 100 | 143 | 6 | 0 | 5 | 55,922 | PASS |
| `corridor-18-63-f` | 28.5975, 77.379, 28.6135, 77.381 | 170 / 170 | 71,380 | 79 | 78 | 4 | 1 | 5 | 29,754 | PASS |
| `corridor-18-125-a` | 28.5634, 77.329, 28.5699, 77.3355 | 290 / 290 | 159,313 | 107 | 126 | 32 | 2 | 5 | 64,001 | PASS |
| `corridor-18-125-e` | 28.5593, 77.3355, 28.5664, 77.3412 | 462 / 462 | 193,927 | 276 | 158 | 11 | 2 | 5 | 90,215 | PASS |
| `corridor-18-125-b` | 28.5566, 77.329, 28.5618, 77.3355 | 117 / 117 | 50,207 | 67 | 39 | 5 | 1 | 5 | 21,204 | PASS |
| `corridor-18-125-c` | 28.5542, 77.322, 28.5592, 77.329 | 90 / 90 | 51,522 | 7 | 68 | 2 | 0 | 5 | 17,225 | PASS |
| `corridor-18-125-d` | 28.5491, 77.322, 28.5542, 77.3335 | 132 / 132 | 64,364 | 51 | 67 | 0 | 0 | 5 | 25,928 | PASS |
| **Total** | | **5,482** | **2,343,249** | **3,287** | **1,782** | **145** | **57** | **70** | **1,107,079** | 14/14 |

- **Verification.** Every chunk ran
  `node tools/map-pipeline/verify-map.mjs apps/web/public/maps/<slug>.json --min-buildings 0 --min-roads 10 --min-pois 0 --min-parks 0`
  and printed `PASS` (14/14), with 0 route points on bounds edges.
- **Spawn anchors.** No config spawn was moved: all 14 OSRM route-anchor spawn
  points passed the collider + 1.1 m check and built without the
  "inside a building collider" warning.
- **Small chunks.** `corridor-18-125-c` (7 buildings), `corridor-18-125-b`
  (39 roads), `corridor-18-125-d` (0 POIs, 0 parks) and `corridor-18-62-f`
  (0 parks) are sparse in OSM; their road counts still meet the `--min-roads 10`
  check.

## Travel links

`tools/map-pipeline/world.links.json` holds the five chains (schema:
`fromSlug`, `toSlug`, `via`, `roadNames`, `routeSlugChain`, `distanceM`,
`source`). Distances come from OSRM demo routing and are approximate driving
distances, not surveyed lengths.

| Link | Chain | Road names | OSRM distance |
| --- | --- | --- | ---: |
| sector18 → sector15 | `sector18, corridor-18-15, sector15` | Lieutenant Vijyant Thapar Marg | 2,117 m |
| sector18 → sector52 | `sector18, 62-a, 62-b, 62-c, 63-d, 63-e, 52-f, sector52` | Lieutenant Vijyant Thapar Marg, Maharaja Agrasen Marg, Vishwakarma Road | 8,441 m |
| sector18 → sector62 | `sector18, 62-a, 62-b, 62-c, 63-d, 63-e, 52-f, 62-f, sector62` | Lieutenant Vijyant Thapar Marg, Maharaja Agrasen Marg, Shaheed Hawaldar Padam Singh Dharma Marg, Vishwakarma Road | 8,713 m |
| sector18 → sector63 | `sector18, 62-a, 62-b, 62-c, 63-d, 63-e, 52-f, 63-f, sector63` | Lieutenant Vijyant Thapar Marg, Maharaja Agrasen Marg, Sector 63 Road, B Block Road | 8,508 m |
| sector18 → sector125 | `sector18, 125-a, 125-e, 125-b, 125-c, 125-d, sector125` | Lieutenant Vijyant Thapar Marg, Shaheed Captain Shashikant Sharma Marg, Dadri Road, Mahamaya Flyover, Amity Road | 6,273 m |

(Chain entries `62-a`, `52-f`, etc. are shorthand for `corridor-18-*` in the
JSON.) Routes to 52, 62 and 63 share the trunk `corridor-18-62-a` through
`corridor-18-63-e` and the hub `corridor-18-52-f`.

## World manifest

`node tools/map-pipeline/build-world.mjs` rebuilt
`apps/web/public/maps/world.json` (28,823 bytes):

- **Chunks:** 20 — 6 sectors (`sector15`, `sector18`, `sector52`, `sector62`,
  `sector63`, `sector125`) and 14 corridors, all with current sizes and counts.
- **Anchor:** lat 28.58, lon 77.345 (unchanged).
- **Links:** 5, embedded verbatim from `world.links.json`.
- **Islands:** one connected component containing all 20 chunks (previously
  five islands).
- **Neighbor pairs (24, all `overlap` within the 2 m tolerance):**

  - `corridor-18-15` ↔ `sector18`, `sector15`
  - `corridor-18-62-a` ↔ `sector18`, `corridor-18-125-a`, `corridor-18-62-b`
  - `corridor-18-62-b` ↔ `corridor-18-62-a`, `corridor-18-62-c`
  - `corridor-18-62-c` ↔ `corridor-18-62-b`, `corridor-18-63-d`
  - `corridor-18-63-d` ↔ `corridor-18-62-c`, `corridor-18-63-e`
  - `corridor-18-63-e` ↔ `corridor-18-63-d`, `corridor-18-52-f`,
    `corridor-18-62-f`, `sector52`
  - `corridor-18-52-f` ↔ `corridor-18-63-e`, `corridor-18-62-f`,
    `corridor-18-63-f`, `sector52`
  - `corridor-18-62-f` ↔ `corridor-18-52-f`, `corridor-18-63-e`, `sector62`
  - `corridor-18-63-f` ↔ `corridor-18-52-f`, `sector62`, `sector63`
  - `corridor-18-125-a` ↔ `sector18`, `corridor-18-62-a`, `corridor-18-125-e`
  - `corridor-18-125-e` ↔ `corridor-18-125-a`, `corridor-18-125-b`
  - `corridor-18-125-b` ↔ `corridor-18-125-e`, `corridor-18-125-c`
  - `corridor-18-125-c` ↔ `corridor-18-125-b`, `corridor-18-125-d`
  - `corridor-18-125-d` ↔ `corridor-18-125-c`, `sector125`
  - `sector62` ↔ `sector63` (pre-existing overlap)

## Overlaps and seams

Chunk bboxes touch at their edges and every bbox carries the pipeline's 30 m
bounds margin, so adjacent maps overlap by roughly 60–100 m on each seam (for
example `corridor-18-63-e` / `corridor-18-52-f` overlap 79.85 m × 1,024.48 m).
OSM ways and buildings whose footprint straddles a seam therefore appear in
both neighbouring maps as duplicate geometry; `corridor-18-63-f` also overlaps
the Sector 62/63 corner. This is expected and documented in the manifest as
`overlap` neighbors; de-duplicating or stitching geometry at render time is
left to the game renderer and was not changed here. Local map coordinates and
`meta.origin` are untouched.

## Rebuild

```sh
node tools/map-pipeline/build-map.mjs corridor-18-15   # offline from committed raw
node tools/map-pipeline/verify-map.mjs apps/web/public/maps/corridor-18-15.json \
  --min-buildings 0 --min-roads 10 --min-pois 0 --min-parks 0
node tools/map-pipeline/build-world.mjs
```

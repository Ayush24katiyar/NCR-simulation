# Map pipeline

Turns OpenStreetMap snapshots of playable areas (Noida sectors) into the static
map JSON the game loads. The pipeline has no npm dependencies; all scripts are
plain Node ESM and run from the repo root.

Each sector is described by a JSON config at
`tools/map-pipeline/sectors/<slug>.json`. One sector can be fetched and built
without touching the others:

| Artifact | Path |
| --- | --- |
| Sector config | `tools/map-pipeline/sectors/<slug>.json` |
| Raw OSM snapshot | `tools/map-pipeline/data/<slug>.raw.json` |
| Built map JSON | `config.output` (default `apps/web/public/maps/<slug>.json`) |

Sector 18 (`sectors/sector18.json`) is the first playable slice and keeps the
existing outputs. New sectors are added as `sectors/<slug>.json` by parallel
workers; do not share a raw snapshot or built map between sectors.

## Sector config

Example (`tools/map-pipeline/sectors/sector18.json`):

```json
{
  "slug": "sector18",
  "sectorId": 18,
  "name": "Sector 18 / Atta Market",
  "bbox": { "south": 28.5675, "west": 77.323, "north": 28.5735, "east": 77.329 },
  "origin": { "lat": 28.5705, "lon": 77.326 },
  "spawn": { "name": "Sector 18 metro gate", "lat": 28.57076, "lon": 77.32608, "heading": 0 },
  "output": "apps/web/public/maps/sector18.json",
  "routing": { "routeCount": 5, "minRouteLengthM": 120, "laneOffsetM": 2, "speedMin": 6, "speedMax": 9 }
}
```

- Required: `slug`, `name`, `bbox`, `origin`, `spawn` (`lat`, `lon`;
  `heading` optional, default `0`).
- `slug` must match `^[a-z0-9][a-z0-9-]*$`.
- `bbox` must have finite values with `south < north` and `west < east`.
  A side longer than 2500 m is allowed but prints a warning.
- `origin` and `spawn` must lie inside `bbox`; `heading` must be finite.
- Optional `sectorId` (finite number) only labels logs.
- Optional `output` defaults to `apps/web/public/maps/<slug>.json` and is
  resolved relative to the repo root.
- Optional `routing` fields default to
  `{ routeCount: 5, minRouteLengthM: 120, laneOffsetM: 2, speedMin: 6, speedMax: 9, strategy: "legacy" }`.
  - `routing.strategy`: `"legacy"` (default) or `"in-bounds"`. `"legacy"`
    keeps the original routing behavior; `"in-bounds"` trims centerlines to
    the map bounds, chunks them and never clamps loops to the bounds edges.
  - `routing.maxCenterlineM`: optional positive number, only used by
    `"in-bounds"`. Centerlines longer than this are split into consecutive
    chunks of at most this length; omit it for no chunking (recommended
    starting value for new sectors: `450`).
  - `routing.excludeService`: optional boolean; defaults to `true` for
    `"in-bounds"` and is ignored for `"legacy"`. When true, `highway=service`
    candidates are only used if fewer than `routeCount` non-service candidates
    exist; otherwise non-service candidates are preferred first.
- Optional `parkMaxAreaM2` defaults to `250000`; park polygons larger than this
  are skipped so huge landuse polygons do not bloat the map JSON.
- Optional `inferKindsFromLanduse` (boolean, default `false`). When `true`,
  buildings whose tag-derived kind is `other` and that have no `shop` tag
  inherit a kind from the smallest-area closed `way["landuse"]` polygon (from
  the raw snapshot) containing the building centroid: `residential` ->
  `residential`, `industrial` -> `industrial`, `commercial`/`retail` ->
  `commercial`; any other landuse value leaves the kind as `other`. Explicit
  building tags and `shop` tags always win, and the inferred kind is used for
  the height fallback (`heightSource` stays `fallback`).
- Optional `polygonOverhangMaxM` (finite number `>= 0`, or `null`; default
  `null`). When set, buildings and parks are skipped if any footprint vertex
  lies outside the map bounds expanded by this many metres. Recommended for
  new sectors: `30`. `null` keeps the legacy behavior.
- Defaults preserve the Sector 18 output byte-for-byte (apart from
  `meta.generatedAt`); the data-quality flags are opt-in.

Recommended opt-in settings for new dense sectors:

```json
{
  "routing": {
    "routeCount": 5,
    "minRouteLengthM": 120,
    "laneOffsetM": 2,
    "speedMin": 6,
    "speedMax": 9,
    "strategy": "in-bounds",
    "maxCenterlineM": 450
  },
  "inferKindsFromLanduse": true,
  "polygonOverhangMaxM": 30
}
```
- Config errors are reported with a clear message and a non-zero exit code.
- `<slug-or-config>` arguments accept `sector18`, `sector-18`, or a path to a
  JSON config such as `tools/map-pipeline/sectors/sector18.json`.

## Commands

```sh
# Fetch raw snapshot -> tools/map-pipeline/data/<slug>.raw.json
node tools/map-pipeline/fetch-map.mjs sector18
# optional: --out <path> writes the raw snapshot elsewhere
# optional: --dry-run prints the resolved config/query/target without network

# Build raw snapshot -> config.output (apps/web/public/maps/sector18.json by default)
node tools/map-pipeline/build-map.mjs sector18

# Independently validate a built map JSON
node tools/map-pipeline/verify-map.mjs apps/web/public/maps/sector18.json
node tools/map-pipeline/verify-map.mjs apps/web/public/maps/sector18.json \
  --min-buildings 100 --min-roads 80 --min-pois 50 --min-parks 1
```

`verify-map.mjs` prints a PASS/FAIL summary with counts and exits non-zero on
failure. It checks meta attribution (`© OpenStreetMap contributors`), license
(`ODbL 1.0`) and counts, finite bounds straddling the origin, unique ids,
building kinds/heights (3..350 m), `heightSource` values
(`height|levels|temporal-2023|reference|fallback`), optional reference fields
(`storeys` positive finite, `archetype` string, `heightConfidence`
`high|medium|low`), footprints/colliders, road classes/widths/points and
80 m keep margin, named POIs inside bounds, route loops (3+ points, closing gap
<= max(12, 2 * laneOffset + 2) m, length > minRouteLength, speed in range),
park polygons, spawn placement (inside bounds and not inside any building
collider expanded by 1.1 m) and rejects NaN/Infinity anywhere. Optional flags
`--min-route-length`, `--speed-min`, `--speed-max` and `--lane-offset` override
the route defaults (120, 6, 9, 2) for sectors with custom routing.
`verify-map.mjs` also prints an informational count of route points sitting on
the bounds edges; it does not affect PASS/FAIL.

Sector 18 wrappers and npm scripts are unchanged:

```sh
npm run map:fetch   # node tools/map-pipeline/fetch-sector18.mjs -> sector18
npm run map:build   # node tools/map-pipeline/build-sector18.mjs -> sector18
```

`map:build` is fully offline: it reads the committed raw snapshot, the curated
reference file and the committed temporal-heights lookup, so a network outage or
an Overpass rate limit never blocks a rebuild. `map:fetch` is only needed to
refresh or re-run a snapshot.

Rebuild all 20 chunks (6 sectors + 14 corridors) and the world manifest offline:

```sh
node tools/map-pipeline/build-map.mjs <slug>
# or, for every config in tools/map-pipeline/sectors/:
Get-ChildItem tools/map-pipeline/sectors -Filter *.json | ForEach-Object {
  node tools/map-pipeline/build-map.mjs $_.BaseName
}
node tools/map-pipeline/build-world.mjs
```

The build CLI reads `tools/map-pipeline/reference/buildings.json` and
`tools/map-heights/out/temporal-heights-2023.json` once per chunk and passes
them to `buildMapWithStats(raw, config, { reference, temporal })`. Neither input
is bundled into the built map; only the resulting heights and height sources
are stored. `buildMapWithStats(raw, config)` and `buildMap(raw, config)` remain
callable without the optional third argument. When temporal heights contribute,
surfaces should credit “Building heights: Google Research Open Buildings 2.5D
Temporal Dataset (CC BY 4.0/ODbL)”.

## Sector 18 / Atta Market slice

| | |
| --- | --- |
| Area | Sector 18 metro / Atta Market, Noida |
| Bounding box | 28.5675 N, 77.3230 E to 28.5735 N, 77.3290 E |
| Origin | lat 28.5705, lon 77.3260 |
| Spawn | lat 28.57076, lon 77.32608 (Sector 18 metro gate), heading 0 |
| Projection | WGS84 to UTM zone 43N (EPSG:32643), then local metres: `x = easting - originEasting`, `z = -(northing - originNorthing)` (+X east, -Z north) |

## Global world coordinates and world manifest

Every built map keeps its existing local coordinates and `meta.origin`; chunks
are placed in one shared Noida world frame (UTM zone 43N, EPSG:32643) by the
world manifest. Local maps are never translated on disk, and named sector
chunks are only adjacent when their world bounds actually touch or overlap.

- **Anchor and config.** `tools/map-pipeline/world.config.json`:

  ```json
  {
    "anchor": { "lat": 28.58, "lon": 77.345 },
    "tileSizeM": 1200,
    "overlapM": 80,
    "output": "apps/web/public/maps/world.json"
  }
  ```

  `anchor` is a central Noida reference shared by all chunks. `tileSizeM` and
  `overlapM` record the nominal tiling grid; they do not move any chunk.
  `output` is the manifest path relative to the repo root (default
  `apps/web/public/maps/world.json`).

- **Offset formula.** `lib/world.mjs` reuses the UTM 43N math in `lib/geo.mjs`:
  for a chunk config `origin` and the world `anchor`,
  `worldOffset = { x: easting(origin) - easting(anchor), z: -(northing(origin) - northing(anchor)) }`,
  rounded to 2 decimals for JSON. A local map point `(x, z)` is at world point
  `(x + worldOffset.x, z + worldOffset.z)`. `worldBounds` are `localBounds`
  shifted by the same rounded `worldOffset`, so
  `worldPoint = localMapPoint + chunk.worldOffset (x,z)` holds exactly in the
  manifest. The manifest `meta` also records this rule and the projection.

- **Build command.**

  ```sh
  node tools/map-pipeline/build-world.mjs
  # optional: --out <path> writes the manifest elsewhere (resolved from cwd)
  ```

  The CLI scans `tools/map-pipeline/sectors/*.json` (any slug), reads each
  config's `output` map JSON (resolved relative to the repo root, default
  `apps/web/public/maps/<slug>.json`), and takes `bounds`, counts and payload
  size from the built map. While sector builders are rewriting maps
  concurrently, a missing, partial or invalid map JSON is retried up to 5 times
  with a 1500 ms delay before failing non-zero. A map whose `meta.origin`
  differs from its config `origin` is rejected (rebuild the map) so stale maps
  are never placed with the wrong offset.

  Chunk `kind` comes from the optional `kind` field in the raw sector config
  (`"sector"` or `"corridor"`; default `"sector"`). Optional `name`,
  `sectorId`, `role`, `travelGroup` and `segment` fields are copied when
  present; unknown config fields are ignored.

- **Manifest schema** (`apps/web/public/maps/world.json`, chunks sorted by slug):

  ```json
  {
    "meta": {
      "name": "Noida NCR — World Manifest",
      "anchor": { "lat": 28.58, "lon": 77.345 },
      "projection": "WGS84 -> UTM 43N (EPSG:32643); world x = easting - anchorEasting; world z = -(northing - anchorNorthing); +X east, -Z north",
      "coordinateRule": "worldPoint = localMapPoint + chunk.worldOffset (x,z)",
      "tileSizeM": 1200,
      "overlapM": 80,
      "generatedAt": "2026-12-29T00:00:00.000Z",
      "attribution": "© OpenStreetMap contributors",
      "license": "ODbL 1.0"
    },
    "chunks": [
      {
        "slug": "sector62",
        "name": "Sector 62 — IT & Education Hub",
        "sectorId": 62,
        "kind": "sector",
        "map": "sector62.json",
        "bbox": { "south": 28.612, "west": 77.3675, "north": 28.624, "east": 77.38 },
        "origin": { "lat": 28.618, "lon": 77.37375 },
        "worldOffset": { "x": 2729.22, "z": -4267.24 },
        "localBounds": { "minX": -655, "minZ": -708, "maxX": 655, "maxZ": 708 },
        "worldBounds": { "minX": 2074.22, "minZ": -4975.24, "maxX": 3384.22, "maxZ": -3559.24 },
        "sizeBytes": 187163,
        "counts": { "buildings": 418, "roads": 358, "pois": 39, "routes": 5, "parks": 12 },
        "neighbors": [
          { "slug": "sector63", "overlapXm": 88.68, "overlapZm": 1336.27, "relation": "overlap" }
        ]
      }
    ],
    "links": []
  }
  ```

  `map` is the built map path relative to the maps directory (usually
  `<slug>.json`). `worldOffset`, `localBounds` and `worldBounds` are in metres;
  `counts` are array lengths from the built map (`buildings`, `roads`, `pois`,
  `routes`, `parks`) and `sizeBytes` is the map JSON size on disk.

- **Neighbor rule.** For every chunk pair, the CLI compares `worldBounds` as
  axis-aligned boxes. The pair is a border neighbor only if the boxes touch or
  overlap: the gap on both axes must be at most 2 m (a positive overlap on both
  axes is `relation: "overlap"`, zero gap or a gap up to 2 m on at least one
  axis is `relation: "touch"`). Distant chunks are never listed as neighbors no
  matter how they are named. Neighbor entries are symmetric and include
  `overlapXm` / `overlapZm` (negative means a gap in that axis). With the
  current maps, Sector 62 and Sector 63 overlap on their shared longitude
  77.38 edge, while Sector 18, 15, 52 and 125 are isolated islands. Later
  `kind: "corridor"` chunks fill real travel gaps between sectors.

- **Islands output.** After writing the manifest, the CLI prints each chunk's
  `worldOffset` and `worldBounds`, the neighbor pairs, and the connected
  components of the neighbor graph (for example
  `[sector125] [sector15] [sector18] [sector52] [sector62, sector63]`). It warns
  when the world has more than one connected island, listing chunks with no
  border neighbor, and fails non-zero when a chunk map cannot be read.

- **Optional travel links.** If `tools/map-pipeline/world.links.json` exists,
  its parsed array is embedded as `links`; otherwise `links` is `[]`. The
  schema is an array of objects with `fromSlug` and `toSlug` (chunk slugs) plus
  optional `via`, `roadNames` and `routeSlugChain` fields, which are preserved
  verbatim:

  ```json
  [
    {
      "fromSlug": "sector18",
      "toSlug": "sector62",
      "via": "NH-24 / Noida-Greater Noida link",
      "roadNames": ["Road A", "Road B"],
      "routeSlugChain": ["corridor-fill-1"]
    }
  ]
  ```

  Links are descriptive travel metadata, not adjacency claims; geometric
  neighbors still come only from `worldBounds`.

## Data source

- Source: OpenStreetMap via the Overpass API.
- Endpoints, in order:
  1. `https://overpass-api.de/api/interpreter`
  2. `https://overpass.kumi.systems/api/interpreter` (fallback)
- `fetch-map.mjs` retries up to 3 times per endpoint with exponential backoff
  starting at 5 s (5 s, then 10 s), switches to the fallback endpoint on failure,
  and exits non-zero with the collected errors if every attempt fails. HTTP 4xx
  responses other than 429 are not retried. An existing raw snapshot is left
  untouched unless a new fetch succeeds.
- Requests send `User-Agent: ncr-simulator-map-pipeline/0.1` and time out after
  120 s.
- Raw snapshots (`tools/map-pipeline/data/<slug>.raw.json`) are committed on
  purpose so derived data can be reproduced offline. Do not add them or
  `apps/web/public/maps/` to `.gitignore`.
- Attribution: © OpenStreetMap contributors. Data is available under the Open
  Database License (ODbL) 1.0. The built map JSON repeats this in `meta`.

## Overpass query

The query is the same for every sector with the sector's `bbox` substituted:

```overpassql
[out:json][timeout:90];
(
  way["building"](28.5675,77.323,28.5735,77.329);
  way["highway"](28.5675,77.323,28.5735,77.329);
  way["landuse"](28.5675,77.323,28.5735,77.329);
  way["leisure"](28.5675,77.323,28.5735,77.329);
  way["natural"](28.5675,77.323,28.5735,77.329);
  way["waterway"](28.5675,77.323,28.5735,77.329);
  nwr["amenity"](28.5675,77.323,28.5735,77.329);
  nwr["shop"](28.5675,77.323,28.5735,77.329);
  nwr["tourism"](28.5675,77.323,28.5735,77.329);
  nwr["railway"](28.5675,77.323,28.5735,77.329);
  nwr["office"](28.5675,77.323,28.5735,77.329);
  nwr["leisure"](28.5675,77.323,28.5735,77.329);
);
out geom tags;
```

The raw file wraps the Overpass response as
`{ source, bbox, fetchedAt, query, osm }`.

Reference counts from the architecture research for Sector 18 (2026-12-29):
about 175 buildings, 131 highway ways, 96 amenities and 130 shops. The snapshot
fetched by this pipeline had 183 elements tagged `building` (173 usable way
polygons after filtering), 131 highway ways, 96 amenities and 130 shops.

## Build rules

Output: `config.output`, `apps/web/public/maps/sector18.json` for Sector 18
(shape: `MapData` in `packages/shared/src/map-types.ts`).

- **Projection.** `lib/geo.mjs` duplicates the UTM 43N formulas from
  `packages/shared/src/geo.ts` so the script runs without a TypeScript build
  step. Keep the two in sync; `tests/map.test.ts` cross-checks the built spawn
  point against the TypeScript projection and every building collider against
  its footprint.
- **Bounds.** Bbox corners projected to world metres plus a 30 m margin on every
  side, rounded out to whole metres (Sector 18: x -330..330, z -369..369).
- **Buildings.** `building=*` ways with at least 4 unique coordinates.
  Consecutive points closer than 5 cm are merged and the closing point dropped;
  rings with fewer than 3 points or under 4 m² are skipped, as are buildings
  whose centroid falls outside the bounds. Kind: commercial (commercial, retail,
  supermarket, mall, kiosk, or any `shop` tag), residential (residential,
  apartments, house, dormitory), education (school, university, college,
  kindergarten), religious (church, temple, mosque, hindu_temple, muslim,
  religious), industrial (industrial, warehouse, garage), otherwise other.
  **Height precedence** (first match wins, all heights clamped to 3-350 m):
  1. **Reference override** (`tools/map-pipeline/reference/buildings.json`,
     keyed by OSM id `way/<id>`) → `heightSource: "reference"`; `heightM`
     clamped 3-350, optional `storeys`, `archetype` and `heightConfidence`
     (`high|medium|low`) copied onto the building. Reference buildings win over
     OSM tags and temporal heights and bypass `polygonOverhangMaxM` (so
     landmarks like GIP `way/44819871` are kept; the collider is still clipped
     to bounds and a degenerate ring/collider is still skipped).
  2. **OSM `height` tag** in metres (feet converted), accepted from 2-350 m →
     `heightSource: "height"`.
  3. **OSM `building:levels`** from 1-80 levels x 3.2 m → `heightSource:
     "levels"`.
  4. **Temporal 2023 p75** from `tools/map-heights/out/temporal-heights-2023.json`
     only when the record has `status: "ok"`, `usable: true`, no flags and a
     finite `p75` in 3-90 m → `heightSource: "temporal-2023"`, rounded to 0.1 m.
     Flagged, missing or out-of-range records fall through.
  5. **Kind fallback**: deterministic hash of the OSM id per kind —
     commercial 8-14 m, residential 9-16 m, education 10-16 m, religious
     9-16 m, industrial 6-10 m, other 7-12 m → `heightSource: "fallback"`.
  With `inferKindsFromLanduse: true`, `other` buildings without a `shop` tag
  take the kind of the smallest-area containing closed `way["landuse"]` polygon
  before the height fallback runs (explicit building tags and `shop` win). With
  `polygonOverhangMaxM` set, non-reference buildings and parks with any
  footprint vertex outside the bounds expanded by that limit are skipped.
  `collider` is the footprint bounding box clipped to the bounds; `footprint`
  keeps the full ring. Optional `storeys`/`archetype`/`heightConfidence` appear
  only on reference overrides.
  Reference file schema: an object keyed by OSM id (or an array of entries with
  `id`) where each entry has `{ id, name, slugs?, heightM, storeys, archetype,
  confidence, source, notes }`; `heightM` must be a positive finite number and
  `confidence` must be `high|medium|low`. Invalid entries fail the build.
- **Roads.** `highway=*` ways mapped to `major` (motorway, trunk, primary,
  secondary, tertiary and `_link` variants), `local` (residential, service,
  living_street, unclassified, road) or `foot` (footway, pedestrian, steps,
  path, cycleway). Proposed, construction, bus_stop, raceway, services,
  corridor and unknown highway values are skipped. Points more than 80 m outside
  the bounds are dropped, and ways with no point inside the bounds are skipped.
  Width: `width` tag if 1.5-40 m, else `lanes` x 3.2 + 2 m, else defaults
  (motorway/trunk/primary 14 m, secondary 12 m, tertiary 9 m, residential 7 m,
  service 5 m, living_street 5.5 m, unclassified/road 6 m, foot 2.2 m).
- **POIs.** Nodes, ways and relations with a name and an `amenity`, `shop`,
  `tourism`, `railway`, `office` or `leisure` tag, in that precedence order.
  Nodes use their lat/lon; ways and relations use the average of their
  geometry. `kind` is the tag value (for example `restaurant`, `station`).
  Unnamed or out-of-bounds POIs are skipped.
- **Routes.** Up to `routing.routeCount` (default 5) longest drivable
  (`major`/`local`) roads of at least `routing.minRouteLengthM` (default 120 m)
  become closed ambient-traffic loops: out along the right-hand lane offset by
  `routing.laneOffsetM` (default 2 m), then back along the opposite lane on the
  other side. Fewer eligible roads simply yield fewer routes. The right-hand
  normal for travel direction `(dx, dz)` is `(dz, -dx)`, consistent with the
  vehicle sim where positive steering turns from +Z toward +X. Loop speed is
  deterministic in `[routing.speedMin, routing.speedMax]` (default 6-9 m/s)
  from the road id. Routes are closed loops: the segment from the last point
  back to the first is implied.
  - `strategy: "legacy"` (default): loops are clamped to the bounds, as before.
  - `strategy: "in-bounds"`: each drivable road polyline is trimmed to the map
    bounds by segment/rectangle intersection (Liang-Barsky interpolation, not
    clamping); if a way leaves and re-enters, only its longest contiguous
    in-bounds run is used, and length is measured on that trimmed run. The
    trim rectangle is inset by `laneOffsetM + 1` m so lane-offset loops stay
    strictly inside the bounds without clamping and no loop point sits on a
    min/max edge. If `routing.maxCenterlineM` is set, trimmed centerlines
    longer than it are split into consecutive chunks of at most that length
    along the polyline; chunks shorter than `routing.minRouteLengthM` (including
    a short trailing remainder) are dropped, and multi-chunk roads get route
    ids `route/<road-id>/<chunk>` (1-based). Candidates below
    `routing.minRouteLengthM` are ignored. With `routing.excludeService` true
    (the default for this strategy), non-service candidates are ranked first
    by length and service candidates are only used to fill remaining slots
    when fewer than `routeCount` non-service candidates exist; with it false
    all candidates are ranked by length. `buildMapWithStats` returns per-route
    `routeStats` (id, point count, loop length, speed and count of points on
    the bounds edges).
- **Parks.** Ways tagged `leisure=park|garden|playground` or
  `landuse=grass|forest|recreation_ground` with a valid ring of at least 10 m²
  and at most `parkMaxAreaM2` (default 250000 m²) whose centroid is inside the
  bounds. With `polygonOverhangMaxM` set, parks with any footprint vertex
  outside the bounds expanded by that limit are skipped.
- Empty categories (no buildings, roads, POIs, routes or parks) produce empty
  arrays. Output is deterministic apart from `meta.generatedAt`.

## Files

- `lib/geo.mjs` — WGS84 -> UTM 43N formulas and `makeProjector(origin)`.
- `lib/overpass.mjs` — reusable Overpass fetch with retry/fallback and snapshot
  writing.
- `lib/config.mjs` — per-sector config loading, slug/path resolution,
  validation and reference/temporal input paths.
- `lib/build-map.mjs` — generic snapshot -> `MapData` conversion and height
  precedence (reference, OSM height, OSM levels, temporal 2023, fallback).
- `reference/buildings.json` — curated reference height overrides keyed by OSM
  id (see `docs/BUILDING_REFERENCES.md`).
- `sectors/<slug>.json` — per-sector configs (`sector18.json` for Sector 18).
- `fetch-map.mjs` — generic fetch CLI (`<slug-or-config>`, `--out`, `--dry-run`).
- `build-map.mjs` — generic build CLI (`<slug-or-config>`) and build report.
- `verify-map.mjs` — independent built-map validator with PASS/FAIL summary.
- `world.config.json` — global world anchor, tile size, overlap and manifest
  output path.
- `lib/world.mjs` — world config loading, UTM 43N world offsets, bounds
  shifting, border-neighbor/island helpers and optional links loading.
- `build-world.mjs` — world manifest CLI (`--out` optional).
- `world.links.json` — optional travel links embedded in the manifest (not
  required).
- `fetch-sector18.mjs` — thin Sector 18 wrapper for `npm run map:fetch`.
- `build-sector18.mjs` — thin Sector 18 wrapper for `npm run map:build`.
- `data/<slug>.raw.json` — committed per-sector raw snapshots
  (`data/sector18.raw.json` for Sector 18).
- Built outputs: `apps/web/public/maps/<slug>.json`
  (`apps/web/public/maps/sector18.json` for Sector 18) and the generated world
  manifest `apps/web/public/maps/world.json`.

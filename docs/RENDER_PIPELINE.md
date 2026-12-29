# World Streaming Render Pipeline

The viewer in `apps/web` streams the 20-chunk Noida world described by
`apps/web/public/maps/world.json` instead of loading one fixed map. One chunk is
resident and active when the first frame renders; travel corridors are fetched,
built, activated and later slept/evicted as the player moves. This is the
"world streaming slice": a vehicle-free debug marker traverses chunk seams so
streaming, ownership clipping and the debug hooks can be tested directly.

All code lives under `apps/web/src/world/` plus `features/debug/DebugMarker.ts`
and the HUD in `features/hud/`. Existing vehicle/traffic modules remain on disk
but are **not instantiated** in this viewer.

## Modules

| Module | Responsibility |
| --- | --- |
| `world/WorldManifest.ts` | Loads and validates `maps/world.json`; chunk lookup, chain neighbours, world/local conversion, AABB helpers and the ownership rule (`ownerAt(x, z)`). |
| `world/ChunkStore.ts` | Per-chunk state machine, fetch/parse/build pipeline, `AbortController` cancellation, 3 fetch attempts with backoff, timing and kept/dropped metrics. |
| `world/ChunkBuilder.ts` | Pure `MapData -> ChunkFragment`: meshes, world colliders, stats. Applies ownership clipping for buildings, roads and parks. |
| `world/SharedMaterials.ts` | Facade, roof, road, park and ground materials plus procedural textures created once per scene and shared by all chunks. |
| `world/StreamingDirector.ts` | Priority/preload requests, activation, sleep/evict, glow/shadow membership, single persistent ground and the marker frontier check. |
| `world/Environment.ts` | Authored presets (fog, sun, ambient, glow), shadow generator and GlowLayer (`excludeByDefault: true`). |
| `world/SceneController.ts` | Babylon engine, orbit camera, render loop with before- and after-render hooks. |
| `features/debug/DebugMarker.ts` | Capsule + forward pointer cone + pulsing ground ring + shadow blob. No vehicle. |
| `features/hud/` | Glass-panel HUD and world-scale minimap. |
| `app/App.ts` | Composition root, input, movement, camera follow, debug API and snapshots. |

## Chunk state machine

```
Unloaded -> Queued -> Fetching -> Parsed -> Building -> Ready -> Active -> Sleeping
                ^         |                              |         |          |
                +--retry--+ (<= 3 attempts)              +--Active-+          |
                                     Building/Ready/Fetching/Queued -> Evicting -> Unloaded
                                     Failed (terminal until next request/evict)
```

- `Unloaded -> Queued -> Fetching -> Parsed -> Building -> Ready` is the load
  path. Fetch is async (one request in flight at a time); `Building` is
  synchronous and runs at most once per frame.
- `Ready` means meshes exist but are disabled. `Active` means meshes are
  enabled and can be rendered. `Sleeping` means meshes are disabled but kept
  resident for quick re-activation. `Evicting -> Unloaded` disposes meshes and
  frees the record.
- Fetch failures retry up to 3 attempts with backoff (300 ms, 600 ms); after
  the third failure the chunk is `Failed` and records its error. A chunk that
  is evicted while fetching is aborted via `AbortController`.
- Per-chunk metrics recorded on the record: `fetchMs` (total across attempts),
  `buildMs`, `activateMs`, `activatedAt` (epoch ms), `attempts`, `error`, and
  kept/dropped counts for buildings, roads and parks.

## Startup, preload and activation timeline

1. Load and validate `maps/world.json` (`?chunk=<slug>` selects an optional
   start chunk; default `sector18`).
2. Fetch, parse and build **only** the start chunk (loading overlay shows the
   manifest/chunk state). Build failures are fatal and surface in the error
   overlay.
3. The start chunk is activated, its spawn is read from its own map file
   (`spawnWorld = chunk.worldOffset + map.spawn`), and the debug marker and
   camera target are placed there. Glow, shadow-caster membership and the
   persistent ground are bound to it.
4. The render loop starts. After the first rendered frame the debug snapshot is
   published, `window.__NCR_READY__` becomes `true`, and the loading overlay
   hides.
5. From the next frame on, the director tick requests the start chunk's travel
   chain neighbours (for `sector18`: corridors `-18-15`, `-18-62-a`, `-18-125-a`)
   regardless of distance, and they are fetched/built in the background.

Background build pacing (`ChunkStore.pump`): if the rolling frame time is
`<= 11 ms` a parsed chunk is built immediately; on slower frames builds are
spaced by `max(2 * frameMs, 150 ms)`. At most one chunk is built per frame, the
pump is skipped on any frame that activated a chunk, and it never runs before
the first frame has rendered.

## Visibility tiers and radii

| Constant | Value | Meaning |
| --- | --- | --- |
| `ENABLE_RADIUS_M` | 900 m | Built (`Ready`/`Sleeping`) chunks within this AABB distance of the marker become `Active`. |
| `SLEEP_RADIUS_M` | 950 m | Active chunks beyond this sleep (disabled, still resident). Hysteresis over 900 m. |
| `SHADOW_RADIUS_M` / `SHADOW_RELEASE_RADIUS_M` | 120 m / 140 m | Only active chunks this close contribute shadow casters. |
| `EVICT_RADIUS_M` | 2500 m | Built chunks beyond this are evicted unless current or chain neighbour. |
| `RESIDENT_CAP` | 12 | Maximum resident (built) chunks; farthest unprotected chunks are evicted above the cap. |
| Camera `maxZ` | 1400 m | Covers the 900 m enable radius plus the 80 m max orbit radius. |

Activation happens in the pre-movement director tick (before marker movement).
Sleep/evict happens in the post-render tick (after the frame is drawn), so a
chunk is never disabled in the frame that activated it. Current chunk and its
travel-chain neighbours are protected from eviction.

## Streaming director priorities

The director ticks at 4 Hz (`DIRECTOR_INTERVAL_MS = 250`) and also immediately
when the marker enters a different chunk.

1. **Priority 0** – the current chunk (highest-priority chunk whose
   `worldBounds` contain the marker; nearest chunk if outside all bounds).
   Always requested.
2. **Priority 1** – previous/next chunks around the current chunk in every
   travel chain (`links[].routeSlugChain`) that contains it. Preload when
   `distanceToAABB < max(200 m, speed * 8 s)`; on the first tick after startup
   they are requested regardless of distance.
3. **Priority 2** – manifest border neighbours (`chunk.neighbors`). Preload
   when `distanceToAABB < 450 m`.
4. **Priority 3** – all other chunks. Preload when `distanceToAABB < 450 m`.

Fetching is one-at-a-time in priority order. Activation re-enables all
`Ready`/`Sleeping` chunks inside the 900 m enable radius each tick.

## Ownership and seam clipping

Every world point is owned by exactly one chunk: the highest-priority chunk
whose `worldBounds` contain it. Priority is fixed by the manifest:

1. `kind: "sector"` beats `kind: "corridor"`.
2. Between sectors: slug order (e.g. `sector62` before `sector63`).
3. Between corridors: earliest index in any `routeSlugChain` (chunks absent
   from all chains last), then slug order.

The rule lives in `WorldManifest.ownerAt(x, z)` and is used identically by
geometry building and (for buildings/bounds) by the frontier check. A chunk
renders only geometry it owns:

- **Buildings** — kept only if `ownerAt(colliderCentreWorld) === chunk.slug`.
  Footprint, walls, roof and world-space collider follow the building; dropped
  buildings contribute no mesh and no collider.
- **Roads** — each polyline is subdivided to `<= 4 m` in world space. Every
  sample is assigned an owner, and each ownership transition is refined with
  a 16-step binary search so the crossing falls exactly on the shared AABB
  boundary. Tangents/left edges are computed across the whole (overhanging)
  road, so both neighbours derive the same edge vertices at the crossing. A
  ribbon quad is emitted only when the midpoint of the refined sub-segment is
  owned by this chunk. This clips an owner's 80 m overhang into its
  neighbour and keeps the neighbouring ribbons meeting at the seam.
- **Parks** — kept only if the footprint centroid is owned by this chunk
  (whole park polygon, no splitting).
- **Ground** — not per chunk. One persistent 4000 m plane at `y = -0.02`
  follows the marker snapped to a 200 m grid; there is no per-chunk ground.

Ownership is deterministic across reloads because it depends only on
`world.json`. The Node side of `tests/e2e/smoke.mjs` recomputes the rule over
all 20 maps and checks that no building is kept by more than one chunk, and
that the runtime `keptBuildings`/`droppedBuildings` for `sector18`,
`corridor-18-15` and `sector15` match the expected counts.

## Frontier and debug marker

Movement is 2D on the ground plane. Camera-relative WASD/Arrows move the
marker at speed presets `1 = 1.5 m/s` (walk), `2 = 6 m/s` (brisk, default),
`3 = 16 m/s` (fast); Shift multiplies by 2. Movement is axis-separated (X
then Z) and a step is accepted only if the destination is:

- inside at least one built chunk's `worldBounds` grown by 0.5 m, and
- outside every owned building collider of built chunks grown by 0.45 m
  (marker radius).

This keeps the marker out of the void while the next chunk is still fetching;
when that chunk finishes building its bounds extend the walkable frontier
automatically. Debug teleports bypass the frontier.

## Scene composition, glow and shadows

- One directional shadow map follows the marker (`Environment.focusOn`); only
  active chunks within 120 m add their wall/roof meshes as shadow casters
  (released past 140 m). The marker capsule/cone also cast.
- The GlowLayer is created with `excludeByDefault: true`. The director adds
  only the current chunk's facade meshes to the included-only list, so window
  glow comes from the chunk the marker is in and nothing else.
- Environment presets, fog, sun placement and shadow settings are unchanged
  from the single-chunk viewer.

## Materials and memory

`SharedMaterials` creates every material and procedural texture once per
scene: six facade materials (diffuse + emissive textures), roof, three road
classes sharing one road grain texture, park and ground. Chunks only create
geometry buffers. This removes the per-`MapMesh` texture recreation/leak and
keeps GPU material state constant as chunks stream.

## Manifest fields used

From `maps/world.json`: `meta.attribution/license` are displayed in the HUD
attribution; each chunk's `slug`, `name`, `kind`, `map`, `worldOffset`,
`worldBounds`, `neighbors`; each link's `routeSlugChain` (and chunk slugs).
`localBounds`, `bbox`, `origin`, `sizeBytes`, `counts` are validated but not
needed at runtime. Each chunk's own map provides `spawn`, `buildings`, `roads`
and `parks`; `pois` and `routes` are validated as arrays and currently unused.

## Debug hooks (`window`)

| Hook | Description |
| --- | --- |
| `__NCR_READY__` | `true` after the first rendered frame with the start chunk active. |
| `__NCR_WORLD_DEBUG__` | Published at >= 4 Hz: `currentSlug`, `startSlug`, `player{x,z,speed,heading}`, `chunks{slug:{state, active, resident, fetchMs, buildMs, activateMs, activatedAt, keptBuildings, droppedBuildings, keptRoads, droppedRoads, keptParks, droppedParks, attempts, error}}`, `activeChunks`, `readyChunks` (built chunks: Ready/Active/Sleeping), `residentCount`, `residentSlugs`, `drawCalls`, `fps`, `frameMs`, `frameMsP95`, `preset`, `presetName`, `vehicles` (always 0), `shadowChunks`, `glowChunk`. |
| `__NCR_TELEPORT__(x, z)` | Move the marker to world coordinates immediately (bypasses the frontier). |
| `__NCR_GOTO_CHUNK__(slug)` | Async; moves the marker to the chunk's spawn (`worldOffset + map.spawn`), reading the map once if the chunk has not been fetched yet. |
| `__NCR_SET_SPEED__(m/s)` | Override marker speed (non-negative, clamped to 200 m/s); keys 1/2/3 restore presets. |
| `__NCR_SET_PRESET__(i)` | Apply environment preset 0..3 (clamped); returns the applied index. |
| `__NCR_DEBUG__` | Compatibility snapshot: `fps`, `frameMs`, `preset`, `presetName`, `speedKmh`, `speedMs`, `x`, `z`, `buildings`, `roads` (totals across active chunks), `traffic: 0`, `vehicles: 0`, `chunk`, `drawCalls`, `activeChunks`. |

URL parameter: `?chunk=<slug>` starts on another manifest chunk (default
`sector18`).

## Limitations

- Ground movement is 2D: elevation, flyovers and bridges are visual only, and
  colliders are axis-aligned footprints in the XZ plane.
- No vehicles, traffic or gig gameplay are spawned in this slice by user
  decision; the marker is the only moving actor. Existing vehicle modules
  remain on disk unused.
- Ownership for parks is all-or-nothing at the centroid, and building
  footprints are not clipped (a building belongs entirely to one chunk).
- Road seam vertices are derived from each chunk's own overhanging geometry;
  tiny (<~0.1 m) edge mismatches are possible where tessellation differs at a
  curved boundary crossing.
- `frameMsP95`/FPS from the headless smoke run come from Chrome SwiftShader
  (single-digit fps) and are **not** representative of real-GPU performance;
  no real-hardware FPS is claimed.
- Road/roof/facade look is unchanged from the prototype; building heights are
  still fallback/estimates where OSM tags are missing.

## What's next

- Building height/reference pass and real glTF props/streetscape integration
  (replacing procedural placeholders), with per-chunk prop budgets.
- Elevation and walkable flyovers/bridges, replacing 2D-only colliders.
- Measured performance pass on reference hardware (frame-time p95, payload
  budgets, quality tiers / dynamic resolution) before adding NPCs and vehicles
  back on top of streaming.

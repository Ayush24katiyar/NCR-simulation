# NCR Simulation

A browser-first, single-player-first stylized NCR social sandbox. The long-term
vision is a shared, living slice of Delhi NCR that runs from a link with no
install, but the first playable slice is deliberately small: Sector 18 metro
and Atta Market in Noida. We are building a specific, recognisable place with
grounded everyday systems, not a generic open-world city.

## Status

As of 2026-12-29:

- **World-streaming viewer works (prototype visuals)**: the Babylon.js slice in
  `apps/web` now streams the 20-chunk Noida world from `maps/world.json` (six
  sectors plus fourteen real travel corridors) with preload, enable radii,
  ownership clipping at seams, shared materials and a free camera. The
  vehicle-free viewer uses a debug marker instead of the auto-rickshaw and
  traffic placeholders (those modules stay on disk unused), plus four lighting
  presets, a world-scale minimap and HUD. Meshes and textures are procedural
  placeholders; the Blender GLB kits are built and verified but **not wired
  into the viewer yet**. See [docs/RENDER_PIPELINE.md](docs/RENDER_PIPELINE.md).
  `npm run smoke` passes.
- **Tests**: 35 unit tests pass (`npm test`) across sim, shared code and map data.
- **Map data**: 6 sector datasets — `sector18`, `sector15`, `sector52`,
  `sector62`, `sector63`, `sector125` — built with the pipeline's opt-in quality
  flags and documented in [docs/sectors/](docs/sectors/).
- **Map pipeline and world manifest**: the multi-sector pipeline
  (`fetch-map.mjs`, `build-map.mjs`, `verify-map.mjs`, `build-world.mjs`) places
  every sector in one global Noida frame (anchor 28.58 N / 77.345 E) via
  `apps/web/public/maps/world.json`. It now has **20 chunks in one connected
  component**: six sectors and the fourteen real corridor chunks that bridge
  them, with five OSRM travel links (see `docs/CORRIDORS.md`).
- **Blender asset kits**: 19 original GLBs across `vehicles` (2), `props` (3),
  `street` (4), `streetscape` (6) and `vehicles_extra` (4), with `.blend`
  sources, generator scripts and preview renders (see
  [assets/CREDITS.md](assets/CREDITS.md)).
- FPS and payload numbers have **not** been measured on reference hardware yet.
  Budgets, tick rates and player caps in the docs are **starting targets**
  until a build produces real measurements.

## Quick start

Requires Node 24+ and npm.

```bash
npm install          # install workspaces (web, shared, sim, content)
npm run dev          # Vite dev server at http://127.0.0.1:5173/
npm test             # Vitest unit tests (sim, shared, map data)
npm run typecheck    # TypeScript project check
npm run build        # production build into apps/web/dist
npm run preview      # serve the build at http://127.0.0.1:4173/
npm run smoke        # browser smoke test; run while `npm run preview` is serving
```

`npm run smoke` uses `playwright-core` with an already-installed Chrome or Edge
(override with `CHROME_PATH`, or point `BASE_URL` at another server, e.g. the dev
server). It defaults to `http://127.0.0.1:4173/`; if Vite preview binds to
`localhost` only, run `BASE_URL=http://localhost:4173/ npm run smoke`. It waits
for streaming readiness, cycles presets, teleports from Sector 18 through
`corridor-18-15` to Sector 15, checks ownership counts against `world.json`,
and writes `artifacts/world-sector18.png` and
`artifacts/world-corridor-18-15.png`.

Viewer controls (no vehicles): **WASD / Arrows** move the debug marker,
**Shift** moves faster, **1 / 2 / 3** select walk (1.5 m/s), brisk (6 m/s) or
fast (16 m/s), **R** resets to the Sector 18 spawn, **T** cycles the four
lighting looks (morning haze, hot afternoon, dusk, monsoon night). Drag the
mouse to orbit, use the wheel to zoom; the camera follows the marker. Nearby
chunks stream in automatically and sleep/evict when far away; `?chunk=<slug>`
starts on another manifest chunk. The HUD always shows the OpenStreetMap
attribution (`© OpenStreetMap contributors · ODbL`), the current chunk
name and kind, world coordinates and chunk state; it shows the sample Sector 18
gig from `@ncr/content` only while the marker is in Sector 18. Debug hooks
(`__NCR_WORLD_DEBUG__`, `__NCR_TELEPORT__`, `__NCR_GOTO_CHUNK__`) are documented
in [docs/RENDER_PIPELINE.md](docs/RENDER_PIPELINE.md).

## Key decisions

| Area | Decision |
| --- | --- |
| Client | TypeScript + Vite + Babylon.js 9 in the browser. WebGL2 is the baseline; WebGPU is optional. |
| Simulation | A pure, engine-free TypeScript package shared by client (and later server). |
| Stage 0 | Offline single-player only. No accounts, backend, protocol or database. |
| Multiplayer | Optional Stage 1 via Colyseus 0.18, added without rewriting the sim. |
| Art pipeline | Blender 5.3.1 is the asset-prep tool only; it is not part of the game runtime. |

Read the detail in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and the evidence
behind the choices in [docs/RESEARCH.md](docs/RESEARCH.md).

## Repository and licences

| What | Licence / credit |
| --- | --- |
| Source code | [Apache License 2.0](LICENSE), Copyright 2026 Ayush Katiyar and NCR Simulation contributors. |
| Map data | Derived from OpenStreetMap via Overpass: © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Attribution and the ODbL notice are required when distributing derived data. |
| 3D assets | Original procedural assets generated in Blender 5.3.1 by the committed scripts; no third-party models, textures, HDRI, fonts, decals, logos or brands. See [assets/CREDITS.md](assets/CREDITS.md). |

## Verified local setup

Checked on the development machine on 2026-12-29:

- Windows, NVIDIA RTX 3050 Laptop 4 GB + Intel Iris Xe, i5-12500H, 15.7 GB RAM
- Node 24.8.0, npm 11.19.1, Python 3.13, git
- Blender 5.3.1 installed at
  `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`, verified headless
- Godot is **not** needed.

## Performance gate (summary)

The full budgets and QA notes are in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#3-performance-and-qa-gates).

- Reference laptop: RTX 3050 at 1080p, DPR 1.
- **Target:** 60 fps. **Floor:** 45 fps.
- **Hard rule:** never sustained below 30 fps on any supported tier.
- Integrated GPUs get a reduced-resolution tier (720-900p) with lower targets.
- Measure p95 frame time, not just average FPS. Dynamic resolution and quality
  tiers come before visible pop-in.
- First playable compressed payload target: <=15 MB desktop, <=10 MB mobile.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - decisions, Stage 0 scope,
  performance gates, rendering and animation recipe, folder tree, dependency
  rules, multiplayer path, pipeline, and next build steps.
- [docs/RESEARCH.md](docs/RESEARCH.md) - comparable games, browser stack
  evidence, OSM coverage measurements, licensing and backend research, with
  sources and open questions.
- [docs/sectors/](docs/sectors/) - per-sector notes for the six map datasets
  (`sector18`, `sector15`, `sector52`, `sector62`, `sector63`, `sector125`):
  snapshots, quality settings, counts and known limitations.
- [docs/CORRIDORS.md](docs/CORRIDORS.md) - the 14 real travel-corridor chunks,
  the five OSRM travel links and the single-island world manifest.
- [docs/RENDER_PIPELINE.md](docs/RENDER_PIPELINE.md) - world-streaming renderer:
  chunk state machine, enable radii, seam ownership clipping, streaming
  priorities, shared materials, debug hooks and current limitations.
- [tools/map-pipeline/README.md](tools/map-pipeline/README.md) - how the
  fetch/build/verify pipeline and the world coordinate manifest work, including
  the global anchor and how to add a sector or corridor chunk.
- [assets/CREDITS.md](assets/CREDITS.md) - asset-kit credits, OSM/ODbL data
  attribution and licensing.

## Next steps

The Stage 0 slice runs; next are wiring the real glTF vehicles and street props
into the viewer (replacing the procedural placeholders), corridor chunks and
travel links to join the five map islands into one continuous world, NPCs,
walkable player mode, playable gigs, and a measured performance pass (FPS and
payload on the reference laptop). Vehicle/character assets and the map pipeline
live in `assets/` and `tools/map-pipeline/`.

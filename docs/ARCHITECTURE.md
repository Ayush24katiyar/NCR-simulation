# Architecture

Noida NCR Simulator is a browser-first, single-player-first stylized social
sandbox set in Delhi NCR. This document records the decisions made during
research, the Stage 0 scope, the performance gates, the rendering and
animation recipe, the repository layout, dependency rules, the future
multiplayer path, the map pipeline, and the next build steps.

Anything marked **starting target** has not been measured in a build. Evidence
and source URLs live in [RESEARCH.md](RESEARCH.md).

## 1. Decisions at a glance

### Platform and workflow

- **Browser-first.** The game runs in a desktop or mobile browser from a link.
- **Single-player in Stage 0.** Offline only; multiplayer is an optional later
  stage.
- **Code-first workflow.** No visual editor dependency.
- **Stack:** TypeScript 7.1.x + Vite 8.4.x + Babylon.js 9.40.x.
- **Package manager:** npm workspaces. npm is built into Node 24 and pnpm is
  not installed here, so do not require pnpm.
- **Tests:** Vitest for unit tests, Playwright for browser smoke tests.
- **Import boundaries:** dependency-cruiser forbids cycles and illegal imports.
- **Simulation boundary:** `packages/sim` is pure TypeScript with no engine,
  DOM, Node or network APIs.

Versions verified via npm on 2026-12-29 (latest at that date):

| Package | Version |
| --- | --- |
| `@babylonjs/core` | 9.40.0 |
| `vite` | 8.4.6 |
| `typescript` | 7.1.2 |
| `colyseus` | 0.18.12 |
| `playcanvas` | 2.25.0 |
| `three` | 0.188.0 |

### Why Babylon.js

- Apache-2.0 licence.
- WebGL2 baseline with WebGPU support.
- Built-in PBR and IBL, clustered lights, glow, fog, reflection probes, thin
  instances, LOD, occlusion, retargeting and incremental loading.
- Code-first API, which fits our workflow, and the features we need for a
  dense street scene already exist as first-party modules.

### Why not Godot for the web

- Godot 4.8 web export is Compatibility/WebGL2 only, with no Forward+ or Mobile
  renderers.
- No C# in web exports.
- No volumetric fog, SDFGI, SSR or SSIL in Compatibility.
- Pauses in background tabs.
- Source: <https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html>

### Why not Unreal or Unity for the web

- No or experimental WebGPU support.
- Heavier payloads and workflows for a browser-first project.

### Fallback

PlayCanvas is the fallback if a visual editor matters more than a code-first
workflow. It is not part of Stage 0.

### Asset tools

- Blender 5.3.1 is the asset-prep tool only: headless `bpy` scripts prepare
  and export glTF. It is not a runtime dependency and Godot is not needed.
- OSM snapshot tools, Python, and Node scripts handle map preparation.

## 2. Stage 0 scope (single-player, no backend)

### First slice: Sector 18 metro / Atta Market, Noida

- Bounding box: 28.5675-28.5735 N, 77.3230-77.3290 E (about 0.6 x 0.7 km).
- Measured OSM content inside the bbox: 175 buildings, 131 highway ways,
  96 amenities, 130 shops.
- The slice is the first playable world and the benchmark scene for every
  performance gate.

### Target demo (starting targets, not yet built)

- Explore on foot as an avatar.
- Drive one arcade car.
- 20 pooled ambient traffic cars.
- 10 pedestrians.
- Day, dusk and night looks plus monsoon haze and rain.
- Three one-tap gigs: chai stall helper, e-rickshaw shuttle, market delivery.
- Local save.

### Explicitly out of scope in Stage 0

No accounts, server, network protocol or database. No multiplayer, chat,
moderation or cloud saves.

## 3. Performance and QA gates

These gates are the primary acceptance criteria for Stage 0. They are
starting points and must be confirmed by measurement before being quoted as
results.

### Frame-rate gates

| Tier | Resolution | Target | Floor | Hard rule |
| --- | --- | --- | --- | --- |
| Reference RTX 3050 laptop | 1080p, DPR 1 | 60 fps | 45 fps | Never sustained below 30 fps |
| Integrated GPU | 720-900p | 45 fps | >30 fps | Never sustained below 30 fps |
| Mobile browser (low tier) | 720p | 30+ fps | >30 fps | Never sustained below 30 fps |

"Never sustained below 30 fps" is the non-negotiable line on every supported
tier. If a device cannot hold it even on the lowest tier, that tier drops
content or resolution before it ships.

Frame-time equivalents:

| FPS | Frame budget |
| --- | --- |
| 60 | 16.7 ms |
| 45 | 22.2 ms |
| 30 | 33.3 ms |

### Starting budgets (targets, not measured)

| Budget | RTX 3050 tier | Integrated tier | Mobile tier |
| --- | --- | --- | --- |
| Draw calls | <=800-1000 | <=400-600 | <=200-300 |
| Visible triangles | <=1.5M | <=600-800k | <=300-400k |
| Skinned NPCs | 12-15 | 6-10 | 3-5 |
| Traffic cars | 20 | fewer, not yet fixed | fewer, not yet fixed |
| Clustered lights | 24 | 12-16 | <=8 |
| Shadows | 1 CSM + 1 local | 1 CSM, no local | not yet fixed |

Payload targets for the first playable: <=15 MB compressed on desktop,
<=10 MB on mobile.

### QA rules

- Dynamic resolution and quality tiers must react **before** visible pop-in:
  lower resolution, reduce shadow/light counts, thin the crowd and traffic
  before objects visibly appear or disappear at close range.
- Test forced WebGL2 and WebGPU where available; WebGPU is optional and must
  never be required.
- Measure **p95 frame time**, not just average FPS. A 60 fps average with
  40 ms spikes fails the floor.
- Record the device tier, resolution, DPR and test scene for every run.
- Monitor Blender and pipeline runs with `nvidia-smi` and RAM. Avoid heavy
  Cycles renders unless a render is intentional.
- Write down thresholds before tuning, and change them only with a measured
  reason.

## 4. Look and rendering recipe (browser-realistic, stylized)

### Art direction

"Stylized grounded Noida, not plastic, not photoreal." The goal is a place
that reads as Sector 18 and Atta Market at a glance: dense shopfronts, signage
in Hindi and English, awnings, wires, auto and e-rickshaw traffic, metro
infrastructure, monsoon light and water. A specific place, not a generic city.

### Lighting looks

Four authored lighting looks:

1. Morning haze
2. Hot afternoon
3. Dusk
4. Monsoon / night

Rules:

- One directional sun with 2-3 shadow cascades.
- Depth and height fog as the baseline atmosphere.
- Screen-space volumetric light scattering only as a hero effect, not
  everywhere.
- True volumetric fog only ever on a top tier with WebGPU, if at all.
- Clustered non-shadowing streetlights with tight ranges.
- At most 1-2 shadowed hero lights.
- Emissive window and sign atlas with GlowLayer at half resolution.
- ACES/filmic tone mapping.
- Reflection probes plus fake emissive streak cards, puddle masks and wet
  roughness on roads. SSR only on the top tier.
- Avoid on the baseline: full-resolution SSAO, SSR, DOF, motion blur, chromatic
  aberration and 4K textures.
- Prefer opaque or alpha-tested materials over transparent ones.
- Billboards and impostors beyond about 80 m.

### Cars

- No skeletal rigs.
- LOD0 6-10k triangles for the hero car, LOD1 2-3k, LOD2 billboard.
- Shared atlas and materials.
- Procedural animation: wheel spin derived from distance travelled, steering
  angle, body roll and suspension bob. No baked car clips.
- Ambient traffic is kinematic, follows the lane graph, and is pooled.
- Only the nearest 1-2 cars get real spotlight headlights; all others use
  emissive materials.
- Thin instances for parked and static cars. Regular instancing or merged
  batches for moving far cars.
- Havok physics is optional later and is not used for ambient traffic.

### Animation

- glTF 2.0 skeletal animation, one shared humanoid rig of 20-30 bones.
- 8-15k triangles near characters.
- 12-15 shared clips: idle, idle_phone, idle_chat, walk, jog, sit, stand_up,
  wave, talk_gesture, drink/eat, browse, vendor_call, dance.
- Crossfades between states, with layered one-shot gestures on top.
- Crowd LOD: skinned and full rate at 0-15 m, reduced rate or skipped frames
  at 15-40 m, frozen pose or billboard beyond 40 m.
- Unique motion is reserved for the player and 3-5 named NPCs.
- Procedural layers: head look-at, breathing, wheel rotation, flags and
  foliage shaders.

### Free and open sources

| Need | Source | Licence / note |
| --- | --- | --- |
| Humanoid rig + clips | Quaternius Universal Base Characters, Universal Animation Library | CC0; test retargeting in Babylon |
| Extra animation | Mixamo | Free commercial use with Adobe account; convert FBX via Blender; do not redistribute raw files |
| Cars | Kenney Car Kit, Quaternius Cars | CC0 |
| Textures / HDRIs | Poly Haven, ambientCG | CC0 |
| Pipeline test characters | KayKit Adventurers | CC0, fantasy style, pipeline tests only |
| Audio | Freesound | Per-sound licence; exclude NC |
| Fonts | Google Fonts | Per-family licence, including Devanagari |

Every asset is recorded in `assets/CREDITS.md`. If an asset's licence is not
clear, it does not go in the repo.

## 5. Repository layout for Stage 0

```text
ncrsimulator/
  package.json  tsconfig.base.json  README.md
  docs/ARCHITECTURE.md  docs/RESEARCH.md
  apps/web/
    index.html  public/maps/            # built chunks + manifest served statically
    src/
      main.ts                           # composition root only
      app/                              # game states, typed event bus, settings, save
      world/                            # Babylon scene, chunk loader, lighting/weather, road graph view
      features/player/ vehicle/ traffic/ npc/ jobs/ social/ hud/   # each with index.ts public API
      platform/                         # input, audio, storage, quality-tier detection
      net/                              # RESERVED: Colyseus adapter, Stage 1 only
  packages/
    sim/                                # pure TS fixed-step rules: vehicle, traffic lanes, jobs, economy
    content/                            # data + validation: POIs, jobs, vehicle stats, dialogue
    shared/                             # math, ids, geo/projection, seeded RNG
  tools/
    map-pipeline/                       # OSM snapshot -> chunks/GLB/road graph/POIs
    blender/                            # headless bpy asset-prep + glTF export scripts
  assets/
    source/  exported/  CREDITS.md
  tests/e2e/                            # Playwright smoke test
  # Stage 1 additions (NOT in Stage 0): server/ (Colyseus rooms), packages/protocol/
```

Only `apps/web/src/net/` exists as a reserved folder in Stage 0; it holds no
Colyseus code until Stage 1. The app boots from `main.ts` and `app/`; features
are wired there, not from the entry file directly.

## 6. Dependency rules (enforceable)

1. `sim` imports only `shared` and pure libraries. No Babylon, DOM, Node,
   Colyseus, `Date.now()` or `Math.random()`. Time steps and seeds are passed
   in by the caller.
2. `shared` imports nothing internal. `content` imports only `shared`.
   `protocol` (Stage 1) imports only `shared` and the schema library.
3. `apps/web` may import packages. Packages never import `apps/web`. `web` and
   `server` never import each other.
4. Each feature's `index.ts` is its only public surface. Cross-feature imports
   go only through `index.ts`. Only `main.ts` and `app` compose features.
   Features never import `app`.
5. Babylon objects never enter `sim`, `content`, save data or network code.
   Visual adapters map sim state to meshes.
6. Colyseus objects live only in `apps/web/src/net` and `server` (Stage 1).
7. One typed `EventBus` carries cross-feature events. Direct calls stay inside
   a feature. No stringly-typed global bus and no service locator.
8. In Stage 1 the server is the sole database writer. The browser stores
   settings only.
9. CI runs typecheck, Vitest and dependency-cruiser. dependency-cruiser
   forbids cycles and illegal imports. No dependency cycles anywhere.

These rules are not style preferences. The sim boundary is what lets Stage 1
run the same rules on a server, and the feature boundary is what keeps the
codebase readable as the slice grows.

## 7. Multiplayer upgrade path (do not build now)

Stage 0 stays offline. The upgrade path is designed now so we do not rewrite
later:

- `sim` takes plain input commands and returns events and snapshots.
- When multiplayer starts, add `packages/protocol`, `server/`, and
  `apps/web/src/net`.
- Server: Colyseus 0.18.12 (MIT). The server runs the same `sim` at a fixed
  tick; starting target 20 Hz, to be load-tested before we trust it.
- Client prediction and reconciliation for the player's own car.
- Interpolation with roughly 100 ms buffer for remote entities.
- StateView for area-of-interest filtering.
- 40-player sector rooms.
- Accounts, Postgres, auth and moderation come only after friend sessions
  work.
- Colyseus Cloud is a verified entry option from $15/month per location; self
  hosting comes later.

Do not add Nakama, PlayFab or Supabase in Stage 0. They are not needed for
single-player and would add weight without solving a Stage 0 problem.

## 8. Map and asset pipeline summary

1. **Snapshot.** Pull OSM data via Overpass or Geofabrik for the target bbox
   and keep the raw snapshot.
2. **Filter.** Keep the tags the game uses: buildings, highways, amenities,
   shops, railway stations, land use and named POIs.
3. **Project.** WGS84 to UTM 43N (EPSG:32643), then subtract a local origin so
   coordinates stay small and stable.
4. **Chunk.** 500 m default tiles; 250-350 m for dense Noida slices.
5. **Build.** Blender `bpy` scripts, Osmium and Python turn chunks into GLB.
   gltf-transform compresses output: meshopt by default, Draco as an
   alternative, KTX2/WebP for textures.
6. **Describe.** Emit JSON chunk metadata with OSM ids, bounds, road graph and
   POIs.
7. **Publish.** Copy chunks and a manifest to `apps/web/public/maps/`, served
   statically and loaded from the manifest.

Height-data reality: only 2.49% of buildings in the wider Noida bbox have
height or levels tags (2,405 of 96,607). Fallback massing by building type and
area is mandatory. Landmark footprints are replaced with hand-modelled Blender
assets.

Blender 5.3.1 is installed and headless-verified. The optional Blosm base add-on
is free/PWYW; the Pro version is about EUR 17.80 (verify at purchase).

Attribution: show "© OpenStreetMap contributors" and the ODbL notice in the
in-game credits. Keep raw snapshots and pipeline scripts in the repository so
derived data can be reproduced. Legal questions go to the user's lawyer; this
document is not legal advice.

## 9. Immediate next build steps after docs

Only proceed when the user says go:

1. Enable the npm workspace and the Vite/Babylon skeleton.
2. Load one static Sector 18 chunk.
3. Add player walk, camera and the 60 fps baseline test.
4. Then traffic, NPCs, fog and day/night.

Each step ends with the checks in section 6 and a measured frame-time note.

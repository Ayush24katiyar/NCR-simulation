# Research

Research date: 2026-12-29. This file condenses the evidence behind the choices
in [ARCHITECTURE.md](ARCHITECTURE.md). Live counts and vendor prices fluctuate;
re-check them before relying on them. Nothing here is legal advice; the user's
lawyer handles legal sign-off.

## 1. Similar games and what we can beat

Social sandboxes on Roblox show what retains players: self-expression in an
avatar and place, plus shared routines and schedules. Live counts below are a
snapshot from 2026-12-29 and will move.

| Game | Player cap | Live evidence (2026-12-29) | What it tells us |
| --- | --- | --- | --- |
| Brookhaven RP | 30 | 438k playing, 90.9B visits | Huge scale comes from role-play freedom, not simulation depth |
| Greenville | 30 | 1.51B visits | Everyday role-play with vehicles holds a mass audience |
| Southwest Florida | 40 | 791M visits | A specific regional identity works |
| Welcome to Bloxburg | 12 | 10.2B visits | Small caps with building and jobs can be enormous |
| Berry Avenue RP | 31 | 9.17B visits | Avatar and house expression drives retention |
| Gyeonil School | 66 | 13.9M visits | Shared timetable and campus routine create repeat play |

Sources:

- Roblox games API:
  <https://games.roblox.com/v1/games?universeIds=1686885941,371263894,1769712451,88070565,3240075297,10597249359,9625725940,10770805659>
- <https://en.wikipedia.org/wiki/List_of_Roblox_games>
- Game pages: <https://www.roblox.com/games/4924922222>,
  <https://www.roblox.com/games/891852901>,
  <https://www.roblox.com/games/5104202731>,
  <https://www.roblox.com/games/185655149>,
  <https://www.roblox.com/games/8481844229>,
  <https://www.roblox.com/games/87035032663611>

Campus note: the exact title "Campus Simulation" was not found. Closest campus
examples are Oakridge University
(<https://www.roblox.com/games/98572005312019>), Magnolia State University
(<https://www.roblox.com/games/130787464001625>) and Gyeonil School.

Takeaway: 30-75 player social sandboxes retain players through self-expression
and shared schedules. Our edge is zero-install, one-link browser play and a
specific Noida identity, not content volume. A 30 fps target is not acceptable;
see the performance gates in ARCHITECTURE.md.

## 2. Browser stack evidence

| Option | Licence | Evidence (2026-12-29) | Fit |
| --- | --- | --- | --- |
| Babylon.js 9.40 | Apache-2.0 | WebGL2 + WebGPU, PBR/IBL, clustered lights, thin instances, retargeting | **Chosen** |
| PlayCanvas 2.25 | MIT | Strong editor; free plan limits to public projects, Personal $15/mo, Org $50/seat/mo | Fallback if an editor matters more than code-first |
| Three.js 0.188 | MIT | Flexible, but more glue code for our feature list | Not chosen |
| Godot 4.8 web | MIT | Compatibility/WebGL2 only; no Forward+/Mobile; no C# on web; pauses in background tabs | Rejected |
| Unity 6 Web | Proprietary | WebGL2 baseline, WebGPU experimental; Personal free under threshold, Pro required above $200k funding/revenue at about $2,310/yr | Rejected |

Unity pricing is vendor pricing that changes; the $2,310/yr figure is a
snapshot, not a quote.

Sources:

- Babylon.js: <https://github.com/BabylonJS/Babylon.js>
- WebGPU support:
  <https://doc.babylonjs.com/setup/support/webGPU/>
- Specifications: <https://www.babylonjs.com/specifications/>
- Clustered lights:
  <https://doc.babylonjs.com/features/featuresDeepDive/lights/clusteredLighting/>
- Thin instances:
  <https://doc.babylonjs.com/features/featuresDeepDive/mesh/copies/thinInstances>
- Animation retargeting:
  <https://doc.babylonjs.com/features/featuresDeepDive/animation/animationRetargeting/>
- PlayCanvas engine: <https://github.com/playcanvas/engine>
- PlayCanvas plans: <https://playcanvas.com/plans>
- Three.js licence: <https://github.com/mrdoob/three.js/blob/dev/LICENSE>
- Godot web export:
  <https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html>
- Unity WebGPU:
  <https://docs.unity3d.com/6000.3/Documentation/Manual/WebGPU.html>
- Unity pricing: <https://unity.com/pricing>

Note: volumetric fog is not a baseline browser feature. Cheap fog plus
screen-space light shafts plus emissive materials and glow carry the look.

## 3. Map data and metrics

Wider bbox: 28.45-28.65 N, 77.25-77.50 E. Queried 2026-12-29 via
<https://overpass-api.de/api/interpreter>.

| Element | Count |
| --- | --- |
| Buildings | 96,607 (95,606 ways, 1,001 relations) |
| Buildings with `height` or `levels` | 2,405 (2.49%) |
| Highway ways | 57,986 |
| Amenity elements | 3,995 |
| Named POIs (union) | 5,041 |
| `railway=station` / `station=subway` | 90 elements, 79 distinct names |
| Waterway ways | 398 |
| `depth` / `maxdepth` elements | 0 |

First-slice micro bbox, Sector 18 metro (about 28.57076, 77.32608) and Atta
Market (about 28.57188, 77.32616), bbox 28.5675-28.5735 N, 77.3230-77.3290 E:

| Element | Count |
| --- | --- |
| Buildings | 175 |
| Highway ways | 131 |
| Amenities | 96 |
| Shops | 130 |

Licences:

- OpenStreetMap: ODbL 1.0. Attribution and share-alike on derivative
  databases. <https://www.openstreetmap.org/copyright>
- Overture Maps: per-theme licences. Base, Buildings, Divisions and
  Transportation are ODbL; Places is mostly CDLA-Permissive-2.0 and similar.
  <https://docs.overturemaps.org/attribution/>
- Copernicus DEM GLO-30: 30 m DSM, Noida tile N28_00_E077_00, free with
  attribution.
  <https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM>
- ESA WorldCover: 10 m, CC BY 4.0.
  <https://esa-worldcover.org/en/data-access>

The user's lawyer handles legal sign-off.

## 4. Google Earth / Maps technical reality

- Google Earth Pro has manual ruler, elevation profile and 3D building
  measurement where 3D geometry exists:
  <https://support.google.com/earth/answer/148134?hl=en>
- The Elevation API returns terrain elevation, not building height or river
  depth: <https://developers.google.com/maps/documentation/elevation/overview>
- Google 3D Maps JS documentation says regions without 3D mesh coverage "such
  as India" show 2D imagery draped on 3D terrain without extruded buildings:
  <https://developers.google.com/maps/documentation/javascript/3d/overview>
- Map Tiles 2D/3D coverage marks India available, so do not assume a usable
  Noida 3D mesh either way. Output has not been visually inspected.
- River depth: no public surveyed Yamuna or Hindon river-bed bathymetry was
  found. Google Earth underwater terrain is ocean-floor data, and OSM has zero
  depth tags. India-WRIS/CWC provide water level, discharge and flood
  forecasts, not bed depth:
  <https://cwc.gov.in/en/water-resources-information-system-wris>,
  <https://cwc.gov.in/en/flood-forecasting-hydrological-observation>,
  <https://cwc.gov.in/en/hydrological-data>

Use invented or gameplay river depth, or obtain survey data. Google Earth is a
manual visual sanity check for alignment and massing, not a bulk data source.

## 5. Export pipeline evidence

- Blosm: base free/PWYW, Pro about EUR 17.80 (verify at purchase), repository
  active 2026-12-10: <https://github.com/vvoovv/blosm>
- OSM2World 0.4.x exports glTF, code MIT, default style CC0:
  <https://osm2world.org/>
- pyrosm and osmium for extracting and filtering OSM data.
- Blender glTF exporter options: GLB, Y-up, Draco, WebP, GPU instances:
  <https://docs.blender.org/manual/en/5.1/addons/import_export/scene_gltf2.html>
- glTF-Transform CLI meshopt, Draco and KTX2 flags: <https://gltf-transform.dev/cli>
- 3D Tiles 1.1 uses glTF content: <https://github.com/CesiumGS/3d-tiles>
- Chunk sizes: 500 m default, 250-350 m for dense slices, coarser terrain.
- Projection EPSG:32643 (UTM 43N): <https://epsg.io/32643>

Format notes: meshopt is the default because it decodes fast. Draco compresses
harder but costs more decode time. KTX2 is for baked textures.

Density check: about 178 buildings/km2 on average. A 500 m tile averages about
44 buildings and 27 highway ways. The first slice is about four tiles of
roughly 300 m.

## 6. Animation and asset licences

| Asset | Facts | Licence | Source |
| --- | --- | --- | --- |
| Quaternius Universal Base Characters | 6 rigs, average about 13k triangles | CC0 | <https://quaternius.com/packs/universalbasecharacters.html> |
| Quaternius Universal Animation Library | 120+ clips; test retargeting in Babylon | CC0 | <https://quaternius.com/packs/universalanimationlibrary.html> |
| Quaternius Cars | Car set | CC0 | <https://quaternius.com/packs/cars.html> |
| Kenney Car Kit | Car set | CC0 | <https://kenney.nl/assets/car-kit>, <https://kenney.nl/support> |
| Poly Haven | Textures and HDRIs | CC0 | <https://polyhaven.com/license> |
| ambientCG | Textures | CC0 | <https://ambientcg.com/license> |
| Mixamo | Free with Adobe account, royalty-free commercial use, account required; do not redistribute raw files | Mixamo terms | <https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html> |
| KayKit Adventurers | Fantasy style, pipeline tests only | CC0 | <https://kaylousberg.itch.io/kaykit-adventurers> |
| Freesound | Per-sound licences; exclude NC | Varies | <https://freesound.org/help/faq/> |
| Google Fonts | Per-family licence, check Devanagari coverage | Varies (often OFL) | <https://github.com/google/fonts> |

Licence traps to avoid:

- Ripped game assets.
- Brand logos and car badges; use generic or fictional markings.
- AI-generated assets with unclear provenance.
- Redistributing raw Mixamo files.
- CC BY-NC audio.
- OFL Reserved Font Names when a font is modified.

Blender install check: winget package `BlenderFoundation.Blender` 5.3.1,
installed at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`,
headless run OK, no residual process.

## 7. Multiplayer / backend evidence (future)

| Option | Licence | Evidence (2026-12-29) | Verdict |
| --- | --- | --- | --- |
| Colyseus 0.18.12 | MIT | Authoritative rooms, state sync, matchmaking, 0.18 prediction/interpolation, StateView, official TypeScript SDK; Cloud from $15/mo per location | Use only when Stage 1 starts |
| Nakama | Apache-2.0 | All-in-one social backend; smallest Cloud calc about $600/mo | Not needed |
| PlayFab | Proprietary | Standard $99/mo, Premium $1,999/mo | Not needed |
| Supabase | Managed Postgres | Auth, Postgres, Realtime; not an authoritative game transport; Pro $25/mo | Not needed |

Sources: <https://docs.colyseus.io/>, <https://colyseus.io/pricing/>,
<https://heroiclabs.com/docs/nakama/>, <https://heroiclabs.com/pricing/>,
<https://playfab.com/pricing>, <https://supabase.com/pricing>.

Recommendation: no backend in Stage 0. Adopt Colyseus only when Stage 1
starts. Starting target is 40 players per sector room. Authorization and
moderation come later.

## 8. Open questions

- Actual FPS and payload have not been measured; no build exists yet.
- Quaternius rig retargeting in Babylon is untested.
- Google 3D output for Noida has not been visually inspected.
- River-bed depth needs a survey or a gameplay decision.
- Colyseus capacity at 40 players needs a load test.
- Vendor pricing and Roblox live counts change; re-verify before quoting.
- Legal sign-off belongs to the user's lawyer.

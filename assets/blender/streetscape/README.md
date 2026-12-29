# Low-poly streetscape and transit props

Six original, procedurally generated low-poly streetscape assets for the Noida browser game, authored from scratch in **Blender 5.3.1**: an elevated-metro viaduct module, a bus shelter, a mast-arm traffic signal, two street trees and a combined planter/bench. Every model uses solid-colour Principled BSDF materials, closed low-poly geometry, no textures, no alpha cards, no logos/brands and no readable text.

**Original-assets credit:** all six models, their generator scripts and their preview renders were created originally for this project with Blender 5.3.1. No third-party meshes, scans, textures, HDRIs, icon sets, logos or copied signage were used. The designs are generic streetscape typologies; no DMRC name, roundel, metro typography or other protected branding is reproduced.

## Files

All paths are relative to the repository root. Each asset has a runtime GLB in `assets/exported/streetscape/` and a `.blend`, generator, preview PNG and detailed notes in `assets/blender/streetscape/`.

| Asset | Runtime GLB (`assets/exported/streetscape/`) | Blender source (`assets/blender/streetscape/`) | Generator (`assets/blender/streetscape/`) | Preview (`assets/blender/streetscape/`, 960 x 640) |
| --- | --- | --- | --- | --- |
| Metro viaduct + pier | `metro_viaduct_pier.glb` (30,388 bytes) | `metro_viaduct_pier.blend` (97,876 bytes) | `generate_metro_viaduct_pier.py` | `metro_viaduct_pier_preview.png` (607,484 bytes) |
| Bus shelter | `bus_stop.glb` (34,736 bytes) | `bus_stop.blend` (102,827 bytes) | `generate_bus_stop.py` | `bus_stop_preview.png` (586,766 bytes) |
| Mast-arm traffic signal | `traffic_signal.glb` (25,796 bytes) | `traffic_signal.blend` (102,440 bytes) | `generate_traffic_signal.py` | `traffic_signal_preview.png` (533,825 bytes) |
| Broadleaf street tree | `tree_round.glb` (29,132 bytes) | `tree_round.blend` (100,483 bytes) | `generate_tree_round.py` | `tree_round_preview.png` (528,029 bytes) |
| Date/palm tree | `tree_palm.glb` (33,648 bytes) | `tree_palm.blend` (100,420 bytes) | `generate_tree_palm.py` | `tree_palm_preview.png` (581,877 bytes) |
| Planter + bench | `bench_planter.glb` (27,160 bytes) | `bench_planter.blend` (101,412 bytes) | `generate_bench_planter.py` | `bench_planter_preview.png` (573,274 bytes) |

Shared files: `streetscape_common.py` (mesh, material, export, preview helpers) and `verify_streetscape.py` (fresh-process GLB verification with built-in expected values for the six assets above).

## Conventions

- **Units / scale:** 1 unit = 1 metre.
- **Export format / axes:** glTF 2.0 binary (`.glb`), **+Y up**, front **+Z**, right-handed. Scripts author in Blender space (+Z up, front facing -Y); `export_yup=True` maps Blender `(X, Y, Z)` to glTF `(X, Z, -Y)`. All bounds in this README and in the verification output are in **glTF axes**.
- **Origins:** every mesh node has identity translation, rotation and scale; geometry is baked in world space. The origin of each asset is documented in its section (ground centre or pole/trunk base at `Y = 0`).
- **Materials:** Principled BSDF with solid base colours only (hex values below are authored sRGB). No image textures, UVs, tangents or vertex colours; raw primitives carry only `POSITION` and `NORMAL`. All materials are opaque and export with `doubleSided: true` (Blender's default, matching the existing props/vehicles).
- **Emission:** only materials prefixed `Emissive_` are emissive; every light-emitting material uses that prefix and every non-emissive material has zero emission. Emissive assets use only the `KHR_materials_emissive_strength` extension (`emissiveFactor` plus strength). Tree and planter GLBs use no extensions.
- **Selection:** GLBs contain only the prop meshes: no cameras, lights, preview ground, empties, animations, skins, morph targets, images, textures or samplers. Every GLB contains exactly the mesh nodes listed in its section.
- **Signage:** all sign faces are abstract colour blocks or bars drawn from rectangles. No real words, transit operators, logos, roundels, route numbers, brand marks or extruded text are present.
- **Previews:** each `_preview.png` is a 960 x 640 Blender Workbench solid-material render (studio light, shadows, cavity, 16x anti-aliasing). Workbench does not evaluate emission, so emissive parts show their bright base colours in the PNGs; the emission strengths are in the GLBs and verified in the raw JSON. Preview ground and camera are created **after** the `.blend` is saved, so they are absent from both the `.blend` and the GLB.
- **Source `.blend` files:** each contains only the prop mesh objects and their materials (verified: zero cameras, zero lights, zero preview objects, identity object locations/scales).

## Measured results (fresh re-import of each GLB in its own Blender process)

Numbers are from `verify_streetscape.py`; raw GLB triangle counts equal re-imported triangle counts and node transforms are identity for all six assets.

| Asset | Objects (triangles) | Total tris (target) | Raw verts | glTF bounds X / Y / Z (m) | W x H x D (m) | Materials | Raw emissive peaks |
| --- | --- | ---: | ---: | --- | --- | ---: | --- |
| `metro_viaduct_pier` | `Viaduct_Pier` 100, `Viaduct_Deck` 360 | **460** (400-900) | 912 | X `[-6, 6]`, Y `[0, 9]`, Z `[-2.5, 2.5]` | 12.000 x 9.000 x 5.000 | 5 | `Emissive_Strip` x3.0 |
| `bus_stop` | `BusStop_Frame` 240, `BusStop_BackPanel` 36, `BusStop_Bench` 108, `BusStop_RouteBoard` 72 | **456** (300-700) | 912 | X `[-2, 2]`, Y `[0, 2.5]`, Z `[-0.75, 0.75]` | 4.000 x 2.500 x 1.500 | 10 | `Emissive_Strip` x3.0, `Emissive_RouteHeader` x2.4 |
| `traffic_signal` | `Signal_Pole` 140, `Signal_Head` 126, `Signal_PedBox` 48, `Signal_StreetPlate` 18 | **332** (200-500) | 626 | X `[-0.175, 4.5]`, Y `[0, 5.5]`, Z `[-0.175, 0.33]` | 4.675 x 5.500 x 0.505 | 10 | `Emissive_LensGreen` x4.0, `Emissive_PedRed` x2.5 |
| `tree_round` | `Tree_Trunk` 142, `Tree_Canopy` 280 | **422** (300-700) | 896 | X `[-2.2224, 2.2613]`, Y `[0, 6.5]`, Z `[-1.6866, 1.6907]` | 4.4838 x 6.500 x 3.3773 | 6 | - |
| `tree_palm` | `Palm_Trunk` 172, `Palm_Crown` 376 | **548** (300-700) | 1,086 | X `[-2.0563, 3.2025]`, Y `[0, 7]`, Z `[-2.5851, 2.4607]` | 5.2588 x 7.000 x 5.0458 | 5 | - |
| `bench_planter` | `Planter_Concrete` 72, `Planter_Bench` 108, `Planter_Shrubs` 168 | **348** (200-500) | 752 | X `[-1.3, 1.3]`, Y `[0, 0.9]`, Z `[-0.35, 0.35]` | 2.600 x 0.900 x 0.700 | 9 | - |

Totals: **6 GLBs, 17 mesh nodes, 2,566 triangles, 45 material entries** (materials are self-contained per asset, so a few names recur with slightly different palettes). All previews are 960 x 640 PNGs; all `.blend` and GLB files exist and are non-empty; every GLB asset version is `2.0` (`Khronos glTF Blender I/O v5.3.43`).

---

## A. Metro viaduct + pier (`metro_viaduct_pier`)

A generic elevated-metro viaduct module: one chamfered concrete pier on a 2.2 m square footing, hammerhead pier cap with four steel bearings, two longitudinal trapezoidal box girders, deck slab, track bed, two rail strips, concrete parapets with a subtle generic blue fascia stripe and warm LED lines, plus steel parapet railings. It is unbranded (no DMRC roundel/name/typography; no text).

### Dimensions, origin and tiling (glTF axes, metres)

- **Overall exported bounds:** X `[-6.0, 6.0]`, Y `[0.0, 9.0]`, Z `[-2.5, 2.5]`; **12.0 wide (span) x 9.0 high x 5.0 deep**.
- **Origin `(0, 0, 0)`:** ground centre directly under the pier, at the centre of its 2.2 x 2.2 m footing and the X midpoint of the 12 m deck segment.
- **Footing (`ConcreteDark`):** 2.2 x 2.2 m at ground (X/Z `±1.10`), Y `0.00-0.52`, tapering to a 1.72 x 1.72 m top.
- **Pier shaft (`Concrete`):** 8-sided chamfered, tapered shaft, Y `0.48-6.32`; bottom half-extents 0.82 x 0.80 m, top half-extents 0.66 x 0.62 m; chamfer 0.11 m at base and 0.09 m at top.
- **Pier cap (`Concrete`):** Y `6.28-6.86`; flares from 2.04 x 1.96 m at the bottom to 3.32 x 3.32 m at the top.
- **Bearings (`Steel`):** four pads at X `±0.72`, Z `±1.25`, Y `6.86-7.02`, 0.42 x 0.50 m in plan.
- **Girders (`ConcreteDark`):** two full-span trapezoidal box girders at Z `±1.25`, Y `7.02-7.86`, bottom width 0.56 m and top width 0.88 m. Two cross diaphragms sit at X `±3.10`, 0.22 m thick, Z `[-1.275, 1.275]`, Y `7.16-7.72`.
- **Deck (`Concrete` / `ConcreteDark`):** slab X `[-6, 6]`, Z `[-2.38, 2.38]`, Y `7.86-8.18`; track bed X `[-6, 6]`, Z `[-1.15, 1.15]`, Y `8.18-8.24`. Running surface top is Y `8.18` (Y `8.24` on the track bed).
- **Rail strips (`Steel`):** two continuous strips 0.12 m wide at Z `±0.72` (1.44 m gauge), Y `8.24-8.34`.
- **Parapets (`Concrete`):** both sides, Z `±[2.22, 2.48]`, Y `8.18-8.62`.
- **Blue fascia stripe (`Fascia_Blue`):** generic dark-blue band, Y `8.31-8.47`, X `[-6, 6]`, flush with Z `±2.50` (outer module width 5.000 m). This is a plain band, not operator livery.
- **Emissive strips (`Emissive_Strip`):** warm lines under the parapet, X `[-5.85, 5.85]`, Z `±[2.38, 2.41]`, Y `8.02-8.065` (base `#FFD9A0`, emission `#FFC46B` x 3.0).
- **Steel railings (`Steel`):** along Z `±2.35`; top rail Y `8.90-9.00` (overall height 9.0), mid rail Y `8.72-8.78`, six posts per side at X `±5.40, ±3.24, ±1.08`, Y `8.62-8.94` (0.08 m square).

**Tiling notes**

- Repeat end-to-end every **12.0 m along X** with no overlap: the deck slab, track bed, rails, girders, parapets, blue stripe, emissive lines and railing rails all end exactly at X `±6.0` and abut the neighbouring module.
- Posts are set 0.60 m in from each end (`X = ±5.40`), so post spacing across a module joint is a regular 1.20 m.
- Pier spacing is therefore 12 m. Clearance under the girders is **7.02 m**; underside of the deck slab is 7.86 m; rail top is 8.34 m; railing top is 9.00 m.
- The module is symmetric front/back; a 180-degree yaw is safe for straight runs (fascia and LED lines are on both sides, railings on both parapets). Do not tile along Z.

**Collision footprint**

- **Pier only:** box **2.2 x 2.2 m** in X/Z, centred at the origin (`X = [-1.1, 1.1]`, `Z = [-1.1, 1.1]`), height about 6.9 m (pier cap top). This matches the requested collision footprint.
- The deck, girders, bearings and railings are overhead (clearance 7.02 m) and should not block ground movement or vehicles. If an overhead collision volume is needed, add a separate box X `[-6, 6]`, Z `[-2.5, 2.5]`, Y `7.02-9.00`.

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Viaduct_Pier` | 100 | `Concrete`, `ConcreteDark`, `Steel` |
| `Viaduct_Deck` | 360 | `Concrete`, `ConcreteDark`, `Steel`, `Fascia_Blue`, `Emissive_Strip` |
| **Total** | **460** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Concrete` | `#B6B0A3` | 0.00 / 0.90 | - |
| `ConcreteDark` | `#7F7C75` | 0.00 / 0.92 | - |
| `Steel` | `#8D9AA5` | 0.65 / 0.38 | - |
| `Fascia_Blue` | `#235688` | 0.00 / 0.50 | - |
| `Emissive_Strip` | `#FFD9A0` | 0.00 / 0.40 | `#FFC46B` x 3.0 |

---

## B. Bus stop / shelter (`bus_stop`)

A 4.0 m wide open-front bus shelter with four steel posts on concrete footings, a layered blue/cream canopy, a glazed back wall on a cream lower panel, a timber slat bench with steel frames, and a vertical route board at the negative-X front corner. All route rows and bars are abstract blocks.

### Dimensions, origin and layout (glTF axes, metres)

- **Overall exported bounds:** X `[-2.0, 2.0]`, Y `[0.0, 2.5]`, Z `[-0.75, 0.75]`; **4.0 wide x 2.5 high x 1.5 deep**.
- **Origin `(0, 0, 0)`:** centre of the nominal 4.0 x 1.5 m ground footprint.
- **Orientation:** the open side (bench access) faces **+Z**; the glazed/panelled back wall sits toward -Z.
- **Posts (`BusStop_Frame`):** four 0.10 m square steel posts at X `±1.78`, Z `±0.54`, from Y `0.07` to `2.34`, each on a 0.18 x 0.18 x 0.08 m concrete footing.
- **Roof / canopy (`BusStop_Frame`):** blue roof slab X `[-1.96, 1.96]`, Z `[-0.72, 0.72]`, Y `2.34-2.46`; raised cream crown X `[-1.78, 1.78]`, Z `[-0.56, 0.56]`, Y `2.46-2.50`; perimeter blue fascia at Y `2.22-2.40` reaching the 4.0 m width and +Z `0.72` / -Z `0.75` extents. Clear height under the fascia is about 2.22 m.
- **Front fascia details:** cream accent strip X `[-1.86, 1.86]`, Y `2.31-2.37`, Z `[0.72, 0.74]`; warm `Emissive_Strip` X `[-1.25, 1.25]`, Y `2.24-2.29`, Z `[0.72, 0.75]` (front-most plane of the asset).
- **Back wall frames (`BusStop_Frame`):** steel bottom rail Y `0.20-0.30`, top rail Y `2.22-2.30`, both X `[-1.74, 1.74]`, Z `[-0.63, -0.545]`; two mullions at X `±0.58`, Y `1.00-2.22`, Z `[-0.6075, -0.5425]`.
- **Back infill (`BusStop_BackPanel`):** cream lower panel X `[-1.72, 1.72]`, Y `0.28-1.00`, Z `[-0.61, -0.555]`, with an inner blue band at Y `0.86-0.96`, Z `[-0.558, -0.545]`; opaque dark `Glass_Tint` above, Y `1.00-2.22`, Z `[-0.605, -0.575]`.
- **Bench (`BusStop_Bench`):** three timber seat slats, each X `[-1.42, 1.42]` and Y `0.43-0.48`, at Z `[-0.400, -0.290]`, `[-0.265, -0.155]`, `[-0.130, -0.020]`; two backrest slats at Y `0.610-0.685` and `0.745-0.820`, Z `[-0.475, -0.420]`; steel leg frames at X `±1.02`, Y `0.00-0.43`, and backrest uprights at Y `0.43-0.83`.
- **Route board (`BusStop_RouteBoard`):** mounted on the negative-X front post. Steel frame X `[-1.96, -1.20]`, Y `0.88-2.26`, Z `[0.56, 0.63]`; cream face X `[-1.92, -1.22]`, Y `0.92-2.22`, Z `[0.63, 0.642]`; emissive header X `[-1.92, -1.22]`, Y `2.05-2.20`, Z `[0.642, 0.650]`; five route rows of coloured badge blocks (blue/green/ochre) and dark steel placeholder bars, plus three footer markers, all at Z `+0.646` (0.004 m proud of the face). No glyphs or readable characters.
- **Opaque glass note:** `Glass_Tint` is intentionally opaque dark teal (solid Principled BSDF, no alpha blend) to avoid transparency sorting issues and texture use. Override it in-engine if translucent glazing is wanted.

**Collision footprint**

- **Recommended single box:** **4.0 x 1.5 m** footprint, X `[-2.0, 2.0]`, Z `[-0.75, 0.75]`, height 2.5 m, centred on the origin.
- **Walk-under variant (optional):** four post boxes 0.18 x 0.18 m at `(X, Z)` = `(-1.78, -0.54)`, `(-1.78, 0.54)`, `(1.78, -0.54)`, `(1.78, 0.54)` from Y 0 to 2.3; a back-wall box X `[-1.74, 1.74]`, Z `[-0.63, -0.54]`, height 2.3; a bench box X `[-1.42, 1.42]`, Z `[-0.48, -0.02]`, height 0.82; a route-board box X `[-1.96, -1.20]`, Z `[0.56, 0.65]`, Y `0.88-2.26`. The canopy underside is at 2.22 m.

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `BusStop_Frame` | 240 | `Concrete_Base`, `Steel_Dark`, `Roof_Blue`, `Cream_Panel`, `Emissive_Strip` |
| `BusStop_BackPanel` | 36 | `Cream_Panel`, `Roof_Blue`, `Glass_Tint` |
| `BusStop_Bench` | 108 | `Wood_Slat`, `Steel_Dark` |
| `BusStop_RouteBoard` | 72 | `Steel_Dark`, `Cream_Panel`, `Emissive_RouteHeader`, `Roof_Blue`, `Route_Green`, `Route_Ochre` |
| **Total** | **456** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Concrete_Base` | `#918E86` | 0.00 / 0.92 | - |
| `Steel_Dark` | `#3D4954` | 0.55 / 0.45 | - |
| `Roof_Blue` | `#22578B` | 0.00 / 0.48 | - |
| `Cream_Panel` | `#E7E0D1` | 0.00 / 0.72 | - |
| `Glass_Tint` | `#1F3F4C` | 0.20 / 0.12 | - |
| `Wood_Slat` | `#AD7745` | 0.00 / 0.78 | - |
| `Route_Green` | `#3D8A6B` | 0.00 / 0.55 | - |
| `Route_Ochre` | `#D3983F` | 0.00 / 0.55 | - |
| `Emissive_Strip` | `#FFE1AC` | 0.00 / 0.40 | `#FFC978` x 3.0 |
| `Emissive_RouteHeader` | `#FFE9BA` | 0.00 / 0.40 | `#FFD089` x 2.4 |

---

## C. Mast-arm traffic signal (`traffic_signal`)

A 5.5 m mast-arm traffic signal: octagonal tapered steel pole on a 0.35 m square concrete base, 4.46 m horizontal arm reaching X `4.50`, a three-aspect signal head with visors, a small two-lens pedestrian signal box on the pole, and a cream street-name plate with abstract blue placeholder bars.

### Dimensions, origin and orientation (glTF axes, metres)

- **Overall exported bounds:** X `[-0.175, 4.500]`, Y `[0.000, 5.500]`, Z `[-0.175, 0.330]`; **4.675 wide x 5.500 high x 0.505 deep**.
- **Origin `(0, 0, 0)`:** centre of the pole base on the ground (`X = 0`, `Z = 0`). The arm extends along **+X** and all lenses/sign faces look toward **+Z**.
- **Base and pole (`Signal_Pole`):** concrete base X/Z `±0.175`, Y `0.00-0.24`; tapered 8-sided steel flange Y `0.24-0.42`, radius 0.170 -> 0.125 m; 8-sided pole Y `0.40-5.50`, radius 0.105 -> 0.065 m. A dark clamp band sits at Y `1.56-1.66` and the arm socket collar at Y `5.10-5.40`.
- **Mast arm and brace (`Signal_Pole`):** 6-sided tapered arm along X from `0.04` to `4.50` at Y `5.28`, radius 0.075 -> 0.055 m (4.46 m arm from the pole, 4.50 m max X as requested); 6-sided diagonal brace from near `(0.04, 4.58, 0)` to `(1.15, 5.20, 0)`.
- **Signal head (`Signal_Head`):** housing centred at X `4.10`, Y `4.64`, Z `0`, size 0.42 (X) x 1.14 (Y) x 0.30 (Z); hanger clamp wraps the arm up to Y `5.36`. Three octagonal lenses (radius 0.135 m, 0.05 m proud, front plane Z `+0.19`): **red at Y `4.97`** (`Lens_Red`, non-emissive), **amber at Y `4.64`** (`Lens_Amber`, non-emissive), **green at Y `4.31`** (`Emissive_LensGreen`, active, emission x 4.0). Rectangular brow visors cover each lens, extending to Z `+0.26`.
- **Active-phase note:** the shipped default shows green (`Emissive_LensGreen` with `KHR_materials_emissive_strength` 4.0). `Lens_Red` and `Lens_Amber` are separate materials, so an engine can swap/override the lens material or emission per phase. Head housing bottom clearance is Y `4.07` (lowest lens edge Y `4.175`).
- **Pedestrian signal box (`Signal_PedBox`):** on the front of the pole at Y `2.19-2.72`; housing 0.30 (X) x 0.22 (Z) centred at Z `+0.185`, a top hood reaching Z `+0.330`, and two 0.15 x 0.12 m lenses on the +Z face: upper red `Emissive_PedRed` at Y `2.48-2.60` (emission x 2.5) and lower dark green `Lens_PedGreen` at Y `2.30-2.42`.
- **Street-name plate (`Signal_StreetPlate`):** hung under the arm at X `[1.50, 2.74]`, Y `[4.93, 5.27]`, Z `[0.045, 0.115]`; cream blank plate with three abstract blue blocks/bars on its +Z face at Z `+0.117` (no letters).

**Collision footprint**

- **Pole only (recommended):** **0.35 x 0.35 m** footprint at the origin (`X = [-0.175, 0.175]`, `Z = [-0.175, 0.175]`), height 5.5 m. This covers the concrete base and pole.
- The arm, signal head, pedestrian box (above Y `2.19`) and street plate are overhead attachments and need no ground collider. For low clearances only, note the pedestrian box protrudes to Z `+0.33` between Y `2.19` and `2.72`, and the signal head bottom is Y `4.07`.

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Signal_Pole` | 140 | `Concrete_Base`, `Steel_Galvanized`, `Signal_Housing` |
| `Signal_Head` | 126 | `Signal_Housing`, `Lens_Red`, `Lens_Amber`, `Emissive_LensGreen` |
| `Signal_PedBox` | 48 | `Signal_Housing`, `Emissive_PedRed`, `Lens_PedGreen` |
| `Signal_StreetPlate` | 18 | `Panel_Sign`, `Plate_Accent` |
| **Total** | **332** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) | Notes |
| --- | --- | --- | --- | --- |
| `Concrete_Base` | `#8B877E` | 0.00 / 0.92 | - | 0.35 m base |
| `Steel_Galvanized` | `#8D9AA5` | 0.65 / 0.38 | - | Pole, flange, arm, brace |
| `Signal_Housing` | `#252C32` | 0.25 / 0.55 | - | Head, visors, clamps, ped housing |
| `Lens_Red` | `#6B201C` | 0.00 / 0.35 | - | Vehicle red, dark/inactive |
| `Lens_Amber` | `#7B5317` | 0.00 / 0.35 | - | Vehicle amber, dark/inactive |
| `Emissive_LensGreen` | `#3CD471` | 0.00 / 0.30 | `#1CFF68` x 4.0 | Vehicle green, active |
| `Lens_PedGreen` | `#23513B` | 0.00 / 0.40 | - | Pedestrian green, dark/inactive |
| `Emissive_PedRed` | `#FF5A48` | 0.00 / 0.35 | `#FF3A2C` x 2.5 | Pedestrian red, active |
| `Panel_Sign` | `#EFE9DA` | 0.00 / 0.62 | - | Blank street-name plate |
| `Plate_Accent` | `#2A5C8F` | 0.00 / 0.50 | - | Abstract plate bars |

---

## D. Broadleaf street tree (`tree_round`)

A generic neem/ashoka-like street tree: a faceted 7-sided trunk with three low root flares and three branches, carrying five overlapping faceted canopy lobes in four muted greens. Canopy lobes are separate closed facets, not a single sphere. No alpha cards or leaf textures.

### Dimensions, origin and structure (glTF axes, metres)

- **Overall exported bounds:** X `[-2.2224, 2.2613]`, Y `[0.0, 6.5]`, Z `[-1.6866, 1.6907]`; **4.4838 wide x 6.500 high x 3.3773 deep**.
- **Origin `(0, 0, 0)`:** centre of the trunk base on the ground.
- **Trunk (`Tree_Trunk`):** 7-sided tube with four joints at glTF `(0, 0, 0) -> (0, 0.46, 0) -> (0.07, 2.10, -0.02) -> (0.16, 4.30, 0)`, radii 0.30 -> 0.22 -> 0.18 -> 0.11 m; the base ring sits flat on Y = 0. Three 4-sided root flares reach out at ground level (to about X `+0.44`, X `-0.38`, Z `+0.44`). Three 6-sided branches leave the trunk between Y `3.05` and `3.25` and enter the side canopy lobes.
- **Canopy lobes (`Tree_Canopy`):** five 7-sided lobes, each with four latitude rings (56 triangles each). Approximate glTF centres and radii `(X, Y, Z)`:

| Lobe | Material | Centre (X, Y, Z) | Radii (X, Y, Z) | Triangles |
| --- | --- | --- | --- | ---: |
| Main top | `Leaf_Olive` | `(0.08, 5.25, -0.04)` | `(1.42, 1.25, 1.34)` | 56 |
| Negative-X | `Leaf_Sage` | `(-1.14, 4.52, -0.22)` | `(1.12, 0.93, 1.03)` | 56 |
| Positive-X | `Leaf_Green` | `(1.13, 4.62, 0.02)` | `(1.18, 1.02, 1.06)` | 56 |
| Front (+Z) | `Leaf_Deep` | `(0.03, 4.12, 0.82)` | `(0.98, 0.78, 0.90)` | 56 |
| Back (-Z) | `Leaf_Deep` | `(-0.28, 4.92, -0.82)` | `(1.06, 0.84, 0.92)` | 56 |

- Small deterministic vertex jitter breaks up the lobe silhouettes; the main lobe top sits exactly at Y `6.50`, and the front lobe bottom is around Y `3.34` (lowest foliage), giving roughly 3.3 m clearance below the canopy edge.

**Collision footprint (suggested)**

- **Trunk/root base:** **0.9 x 0.9 m** footprint centred on the origin covers the trunk and root flares (actual root tips reach about X `[-0.39, 0.44]`, Z `[-0.20, 0.45]`). A tighter 0.6 x 0.6 m collider covers the trunk alone if root-clipping is acceptable.
- **Canopy:** no ground collider; foliage is overhead from about Y `3.34`, spanning radius about 2.3 m. No default collision was specified for the trees.

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Tree_Trunk` | 142 | `Bark_Brown`, `Bark_Light` |
| `Tree_Canopy` | 280 | `Leaf_Olive`, `Leaf_Sage`, `Leaf_Green`, `Leaf_Deep` |
| **Total** | **422** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission |
| --- | --- | --- | --- |
| `Bark_Brown` | `#5A4634` | 0.00 / 0.92 | - |
| `Bark_Light` | `#735A42` | 0.00 / 0.90 | - |
| `Leaf_Olive` | `#6C7A47` | 0.00 / 0.88 | - |
| `Leaf_Deep` | `#46603A` | 0.00 / 0.90 | - |
| `Leaf_Sage` | `#7D8B59` | 0.00 / 0.86 | - |
| `Leaf_Green` | `#55713F` | 0.00 / 0.88 | - |

---

## E. Date/palm tree (`tree_palm`)

A stylised date palm: a gently curved, 8-sided trunk with alternating wide/narrow joints that read as stacked ring segments, a small faceted crown core, and ten folded low-poly fronds in green/olive with one straw-coloured dry frond. Fronds are closed thin solids, not alpha cards.

### Dimensions, origin and structure (glTF axes, metres)

- **Overall exported bounds:** X `[-2.0563, 3.2025]`, Y `[0.0, 7.0]`, Z `[-2.5851, 2.4607]`; **5.2588 wide x 7.000 high x 5.0458 deep**.
- **Origin `(0, 0, 0)`:** centre of the trunk base on the ground.
- **Trunk (`Palm_Trunk`):** 11 joints, 10 ring segments, 8 sides. The first segment is vertical; the trunk then bows toward +X and leans to its top at approximately `(0.66, 6.45, 0.0)`. Joint radii alternate wide/narrow from 0.34 m at the base (`Trunk_Palm`, `Trunk_Ring`, ...) to 0.20-0.225 m just under the crown, creating ring relief. Base cap sits exactly at Y `0.0`.
- **Crown core (`Palm_Crown`):** 6-sided frustum centred at X `0.66`, Y `6.30-6.78`, radius 0.235 -> 0.10 m (`Frond_Olive`), hiding the frond roots.
- **Fronds (`Palm_Crown`):** 10 fronds spaced around the crown with slight azimuth irregularity. Each has five cross-sections (four lofted segments) with a raised spine, drooping edges and a closed underside; each frond is 36 triangles including end caps (10 x 36 = 360 triangles). Profiles and materials:
  - **3 upright fronds** at azimuth indices 0, 4, 8 (green, olive, green): highest spine reaches **Y `7.00`** at radius 0.71-0.79 m, then arcs to drooping tips.
  - **4 mid fronds** at indices 1, 3, 5, 7 (olive, olive, green, olive): reach radius about 2.56-2.84 m and descend to about Y `5.83`.
  - **3 drooping fronds** at indices 2, 6, 9 (green, straw `Frond_Dry`, olive): reach radius about 2.68-2.97 m and descend to about Y `5.47`.
  - Crown spread is typically about 5.0-5.9 m across, biased toward +X because of the trunk lean.

**Collision footprint (suggested)**

- **Trunk base:** **0.7 x 0.7 m** footprint centred on the origin covers the 0.68 m base diameter. No default collision was specified for the trees.
- **Crown:** no ground collider; fronds occupy roughly Y `5.45-7.00` around the trunk top at X `0.66` (horizontal reach about 2.6-3.0 m from the trunk top).

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Palm_Trunk` | 172 | `Trunk_Palm`, `Trunk_Ring` |
| `Palm_Crown` | 376 | `Frond_Green`, `Frond_Olive`, `Frond_Dry` |
| **Total** | **548** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission |
| --- | --- | --- | --- |
| `Trunk_Palm` | `#6B5238` | 0.00 / 0.92 | - |
| `Trunk_Ring` | `#8C6E4C` | 0.00 / 0.90 | - |
| `Frond_Green` | `#4E6A3B` | 0.00 / 0.86 | - |
| `Frond_Olive` | `#6C7B46` | 0.00 / 0.88 | - |
| `Frond_Dry` | `#A08F55` | 0.00 / 0.90 | - |

---

## F. Planter + bench (`bench_planter`)

A compact street furniture piece: a concrete planter trough with a smart rim and recessed soil bed along the back, four faceted low shrub lobes on top, and a timber slat bench with steel legs/backrest supports on the front. The bench faces +Z.

### Dimensions, origin and layout (glTF axes, metres)

- **Overall exported bounds:** X `[-1.30, 1.30]`, Y `[0.00, 0.90]`, Z `[-0.35, 0.35]`; **2.60 wide x 0.90 high x 0.70 deep**.
- **Origin `(0, 0, 0)`:** centre of the nominal 2.6 x 0.7 m ground footprint.
- **Orientation:** bench and bench backrest are on the **+Z** side, facing +Z; planter trough and shrubs occupy the -Z side.
- **Planter body (`Planter_Concrete`):** X `[-1.24, 1.24]`, Y `0.00-0.40`, Z `[-0.35, -0.04]`; four rim rails forming a border at Y `0.40-0.48`, overall X `[-1.30, 1.30]`, Z `[-0.35, 0.00]` (front rail 0.09 m deep, back rail 0.08 m deep, 0.10 m wide end rails); recessed `Soil_Dark` bed X `[-1.20, 1.20]`, Z `[-0.27, -0.09]`, top at Y `0.445`.
- **Shrubs (`Planter_Shrubs`):** four 7-sided faceted lobes with three latitude rings (42 triangles each = 168), centres at Z `-0.18` and Y `0.65-0.665`:

| Lobe | Material | Centre (X, Y, Z) | Radii (X, Y, Z) | Top Y |
| --- | --- | --- | --- | ---: |
| 1 | `Shrub_Deep` | `(-0.88, 0.655, -0.18)` | `(0.36, 0.225, 0.155)` | 0.88 |
| 2 | `Shrub_Olive` | `(-0.32, 0.660, -0.18)` | `(0.40, 0.240, 0.160)` | 0.90 |
| 3 | `Shrub_Sage` | `(0.28, 0.650, -0.18)` | `(0.39, 0.230, 0.155)` | 0.88 |
| 4 | `Shrub_Green` | `(0.86, 0.665, -0.18)` | `(0.36, 0.235, 0.155)` | 0.90 |

  Small deterministic jitter stays inside the 2.6 x 0.7 m footprint; the shrub tops set the 0.90 m overall height.
- **Bench seat (`Planter_Bench`):** three timber slats, X `[-1.18, 1.18]`, Y `0.405-0.460`, Z `[0.000, 0.100]`, `[0.125, 0.225]`, `[0.250, 0.350]`.
- **Bench backrest (`Planter_Bench`):** two timber slats X `[-1.18, 1.18]`, Z `[-0.035, 0.025]`, Y `0.610-0.675` and `0.715-0.780`; steel supports at X `±0.96`, Z `[-0.045, 0.005]`, Y `0.44-0.80`; steel legs at X `±0.96`, 0.06 m thick, Z `[0.01, 0.30]`, Y `0.00-0.405`.

**Collision footprint**

- **Recommended single box:** **2.6 x 0.7 m** footprint, X `[-1.30, 1.30]`, Z `[-0.35, 0.35]`, height 0.90 m, centred on the origin. This is the requested collision footprint and covers planter, shrubs, bench and backrest.
- **Simplified step option:** one box 0.46 m high across the +Z bench half and one box 0.90 m high across the -Z planter half. This approximates bench-seat stepping, but the thin backrest (top 0.78 m, Z `[-0.035, 0.025]`) sits near Z = 0, so the single box above is safer for gameplay. Bench seat top is 0.46 m; backrest top is 0.78 m; shrub tops are 0.90 m.

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Planter_Concrete` | 72 | `Concrete`, `Concrete_Rim`, `Soil_Dark` |
| `Planter_Bench` | 108 | `Wood_Slat`, `Steel_Dark` |
| `Planter_Shrubs` | 168 | `Shrub_Deep`, `Shrub_Olive`, `Shrub_Sage`, `Shrub_Green` |
| **Total** | **348** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission |
| --- | --- | --- | --- |
| `Concrete` | `#B3ADA0` | 0.00 / 0.90 | - |
| `Concrete_Rim` | `#C8C2B5` | 0.00 / 0.86 | - |
| `Soil_Dark` | `#4B3C2D` | 0.00 / 0.96 | - |
| `Steel_Dark` | `#3E4A55` | 0.55 / 0.45 | - |
| `Wood_Slat` | `#AD7745` | 0.00 / 0.78 | - |
| `Shrub_Deep` | `#3F5A36` | 0.00 / 0.90 | - |
| `Shrub_Olive` | `#5B6F3E` | 0.00 / 0.88 | - |
| `Shrub_Sage` | `#70814E` | 0.00 / 0.88 | - |
| `Shrub_Green` | `#4E6A3B` | 0.00 / 0.88 | - |

---

## Regeneration

Run from the repository root (`C:\Users\Ayush\desktop\ncrsimulator`) in PowerShell. Use one Blender process at a time (the machine has limited free RAM). Each generator rebuilds its scene from factory startup, exports the GLB, saves the `.blend` before adding preview helpers, and renders a 960 x 640 Workbench preview. Existing outputs are overwritten; `save_version` is set to 0 so no `.blend1` backups are left. No npm or external packages are used.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/streetscape/generate_metro_viaduct_pier.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/streetscape/generate_bus_stop.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/streetscape/generate_traffic_signal.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/streetscape/generate_tree_round.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/streetscape/generate_tree_palm.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/streetscape/generate_bench_planter.py
```

Each generator resolves paths relative to `streetscape_common.py`: GLBs go to `assets/exported/streetscape/`, and `.blend`, preview PNG and sources stay in `assets/blender/streetscape/`. Each run prints `PROP_SUMMARY`, `GLB_WRITTEN`, `BLEND_WRITTEN`, `PREVIEW_WRITTEN`, and ends with `BUILD_OK <stem>`. The preview helpers use Blender Workbench only (no Cycles); expected elapsed time is roughly 5-15 s per asset. If your Python writes bytecode while importing `streetscape_common.py`, remove the local cache afterwards:

```powershell
Remove-Item -Recurse -Force assets/blender/streetscape/__pycache__ -ErrorAction SilentlyContinue
Get-ChildItem assets/blender/streetscape -Filter *.blend1 -ErrorAction SilentlyContinue | Remove-Item -Force
```

## Verification

Re-import each GLB in a **fresh headless Blender process** one at a time and check it against the built-in expectations in `verify_streetscape.py`:

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$stems = 'metro_viaduct_pier', 'bus_stop', 'traffic_signal', 'tree_round', 'tree_palm', 'bench_planter'

foreach ($stem in $stems) {
    & $blender --background --factory-startup --python-exit-code 1 `
        --python assets/blender/streetscape/verify_streetscape.py `
        -- "assets/exported/streetscape/$stem.glb"
}
```

`verify_streetscape.py` checks and prints JSON for:

- GLB header/JSON chunk, declared byte length, asset version `2.0`, zero cameras/images/textures/samplers/animations/skins, and only the optional `KHR_materials_emissive_strength` extension where expected;
- raw node names and absence of any node transform keys; exactly the expected materials, opaque base-colour factors, metallic/roughness values, emission presence/strength and `Emissive_*` naming; only `POSITION` and `NORMAL` attributes;
- raw glTF bounds in +Y-up axes, ground contact (`min Y = 0`), triangle range and per-object expected triangles;
- a fresh Blender import: expected mesh objects, triangle counts (total equals raw count), material slots, Principled BSDF inputs, zero non-mesh objects, identity world transforms;
- existence and non-zero size of the sibling `.blend`, and existence, non-zero size and 960 x 640 dimensions of the sibling `_preview.png`.

A passing run ends with `VERIFY_OK <stem> tris=<n> dims=[w, h, d] bytes=<n>`; any mismatch raises an assertion and exits non-zero (`--python-exit-code 1`). The expectation table lives at the top of `verify_streetscape.py`; update it if the assets are intentionally changed. If you edit an asset, regenerate its `.blend`/`.glb`/preview before verifying again.

## Integration notes and caveats

- **Opaque materials only:** there is no alpha blending; both `Glass_Tint` (bus stop) and all foliage use opaque solids. If translucent shelter glass is wanted, override `Glass_Tint` in-engine rather than expecting an alpha mode in the GLB.
- **Emission:** raw emissive peaks recorded in the GLBs are `Emissive_Strip` x3.0 (viaduct), `Emissive_Strip` x3.0 and `Emissive_RouteHeader` x2.4 (bus stop), `Emissive_LensGreen` x4.0 and `Emissive_PedRed` x2.5 (signal). Workbench previews show their base colours, not bloom.
- **Signal phases:** only the green vehicle lens and red pedestrian lens are emissive by default. `Lens_Red` / `Lens_Amber` and `Lens_PedGreen` are separate non-emissive materials so a phase switch can swap or emissive-override them per instance.
- **Trees:** canopy lobes and palm fronds are closed solids with flat shading; there are no billboards, alpha cut-outs or scan data. Both trees have identity node transforms with origin at the trunk base.
- **Tiling:** only the viaduct module is designed for regular tiling (every 12.0 m along X). The other assets are standalone placements. None of the six assets requires a specific engine collision mesh; the boxes in each section are suggestions for gameplay footprints.
- **No runtime code changes:** this delivery adds only the new files under `assets/blender/streetscape/**` and `assets/exported/streetscape/**`; shared engine code, tests, `package.json`, docs, `assets/CREDITS.md` and other asset folders were not modified.

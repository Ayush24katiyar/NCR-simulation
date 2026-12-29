# Low-poly props: Sector 18 / Atta Market

Original, procedurally generated low-poly props for the browser game. All geometry is authored from scratch in Blender 5.3.1 with solid-color Principled BSDF materials and no textures, logos, brand names, or readable text.

## Files

| Prop | Exported GLB (`assets/exported/props/`) | Blender source (`assets/blender/props/`) | Preview (`assets/blender/props/`) | Generator (`assets/blender/props/`) |
| --- | --- | --- | --- | --- |
| Metro gateway (hero) | `metro_gateway.glb` (70,008 bytes) | `metro_gateway.blend` (114,997 bytes) | `metro_gateway_preview.png` (960 x 640, 594,705 bytes) | `generate_metro_gateway.py` |
| Chai stall | `chai_stall.glb` (47,220 bytes) | `chai_stall.blend` (111,745 bytes) | `chai_stall_preview.png` (960 x 640, 614,008 bytes) | `generate_chai_stall.py` |
| Streetlight + utility pole | `streetlight_utility.glb` (37,372 bytes) | `streetlight_utility.blend` (105,587 bytes) | `streetlight_utility_preview.png` (960 x 640, 576,147 bytes) | `generate_streetlight_utility.py` |

Shared helpers live in `prop_common.py`; verification lives in `verify_glb.py`.

## Conventions

- **Units / scale:** 1 unit = 1 metre.
- **Export axes:** glTF 2.0 binary with `+Y` up and front facing `+Z`. In Blender model space the front is `-Y` and up is `+Z`; `export_yup=True` maps Blender `(X, Y, Z)` to glTF `(X, Z, -Y)`.
- **Origins:** every prop has a mesh origin at `(0, 0, 0)` on the ground plane. The origin placement relative to each footprint is documented below.
- **Transforms:** all geometry is baked in mesh space. Every imported mesh has identity translation/rotation/scale and the raw glTF nodes carry no transform keys.
- **Materials:** Principled BSDF, solid base colors, no image textures. Only `Emissive_*` materials have non-zero emission; the GLBs export them with `KHR_materials_emissive_strength`. Hex values below are sRGB base colors.
- **Selection:** GLBs contain only the prop meshes: no cameras, lights, preview ground, or image data.
- **Previews:** one 960 x 640 Blender Workbench solid-material render per prop, lit with the built-in studio light. Workbench does not evaluate emission, so emissive parts show their bright base colors in the PNGs; emission strengths are present in the GLBs. Preview camera and ground are created after the `.blend` is saved and are not in the source or exported files.
- **Signage:** text-like details are abstract rectangular blocks or icons drawn with quads. No real words, brand marks, DMRC roundel, or copyrighted characters are included.

## Summary (fresh re-import of each GLB)

| Prop | Objects | Total triangles (raw GLB = re-import) | glTF dimensions: width X x height Y x depth Z | Materials | Cameras / images |
| --- | ---: | ---: | --- | ---: | --- |
| `metro_gateway` | 7 | 1,012 | 10.50 x 5.00 x 8.20 m | 14 | 0 / 0 |
| `chai_stall` | 8 | 582 | 2.40 x 2.40 x 1.602 m | 12 | 0 / 0 |
| `streetlight_utility` | 5 | 572 | 12.57 x 8.985 x 3.22 m | 7 | 0 / 0 |

All three GLBs use glTF 2.0 (`Khronos glTF Blender I/O v5.3.43`), re-imported cleanly in fresh headless Blender processes, and use only the `KHR_materials_emissive_strength` extension.

---

## A. Metro gateway (hero)

Generic elevated-metro entrance in the Sector 18 / Atta Market visual language: cream panel walls, deep-blue fascia band, projecting steel canopy on three columns, dark glazing, an exposed nine-step stair flight up to a platform portal, and a 2 m wide illuminated sign pylon 0.30 m clear of the main block.

### Dimensions and footprint (glTF axes, metres)

- **Overall exported bounds:** X `[-5.25, 5.25]`, Y `[0.00, 5.00]`, Z `[-4.10, 4.10]`; width 10.50, height 5.00, depth 8.20.
- **Origin `(0, 0, 0)`:** centre of the combined overall ground footprint (entrance + forward canopy + pylon).
- **Entrance block:** 8.0 m wide x 6.0 m deep x 5.0 m high. Shell spans X `[-5.15, 2.85]`, Z `[-4.00, 2.00]`; the fascia/roof cap wrappers overhang slightly (X `[-5.25, 2.95]`, Z `[-4.10, 2.10]`).
- **Canopy:** steel slab with blue front trim projects 2.1 m in front of the facade, Z `[1.95, 4.10]`, X `[-5.21, 2.91]`, underside around Y `3.94-4.06`. Four `Emissive_CanopyLights` panels sit under the slab.
- **Three columns:** 8-sided steel columns at glTF `(X, Z)` = `(-4.70, 3.50)`, `(-1.10, 3.50)`, `(2.40, 3.50)`, with `0.38 x 0.38 x 0.42` m blue base sleeves. The stair bay is between the middle and right columns.
- **Stair flight:** 9 stair wedges, each 0.28 m rise x 0.55 m run, 2.72 m wide, from Z `+2.20` at ground to Z `-2.75` at the 2.52 m high landing; landing runs Z `-2.75` to `-4.00`. A wall-mounted steel handrail runs along the left side. The back wall has a deep-blue portal frame, dark glass, and an `Emissive_PlatformGlow` strip.
- **Sign pylon:** 2.0 m wide x 0.8 m deep x 5.0 m tall at X `[3.25, 5.25]`, Z `[-1.05, -0.25]`. Front and back carry warm `Emissive_NameLightbox` panels (Y 2.75-4.72 m); the lower front cream panel has route-style blocks. The warm `Emissive_FasciaStrip` runs under the station-name panel on the main fascia.
- **Fascia / station-name panel:** front fascia at glTF Z `+2.08` (shell front Z `+2.00`). The cream sign panel at Y 4.39-4.84 carries abstract bilingual placeholder blocks (rectangular quad marks, no legible text).

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Gateway_Shell` | 288 | `Concrete_Plinth`, `Cream_Panel`, `Cream_Trim`, `Deep_Blue` |
| `Gateway_Glazing` | 48 | `Glass_Dark` |
| `Gateway_Stairs` | 240 | `Stone_Step`, `Deep_Blue`, `Steel_Dark`, `Emissive_PlatformGlow` |
| `Gateway_Fascia` | 76 | `Deep_Blue`, `Cream_Trim`, `Emissive_FasciaStrip`, `Blue_Accent`, `Accent_Saffron` |
| `Gateway_Canopy` | 108 | `Steel_Galvanized`, `Deep_Blue`, `Steel_Dark`, `Emissive_CanopyLights` |
| `Gateway_Columns` | 120 | `Steel_Galvanized`, `Deep_Blue`, `Steel_Dark` |
| `Gateway_SignPylon` | 132 | `Concrete_Plinth`, `Deep_Blue`, `Accent_Saffron`, `Cream_Trim`, `Emissive_NameLightbox`, `Blue_Accent` |
| **Total** | **1,012** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Cream_Panel` | `#E7DDC7` | 0.00 / 0.78 | - |
| `Cream_Trim` | `#F4EEDF` | 0.00 / 0.62 | - |
| `Deep_Blue` | `#133C6D` | 0.00 / 0.50 | - |
| `Blue_Accent` | `#2B6CB0` | 0.00 / 0.45 | - |
| `Accent_Saffron` | `#E79A32` | 0.00 / 0.50 | - |
| `Steel_Galvanized` | `#8E9CA8` | 0.65 / 0.38 | - |
| `Steel_Dark` | `#3C4956` | 0.55 / 0.45 | - |
| `Glass_Dark` | `#18374D` | 0.25 / 0.12 | - |
| `Concrete_Plinth` | `#B5AFA2` | 0.00 / 0.90 | - |
| `Stone_Step` | `#D6CEBD` | 0.00 / 0.85 | - |
| `Emissive_CanopyLights` | `#FFE0A0` | 0.00 / 0.40 | `#FFD27A` x 5.0 |
| `Emissive_FasciaStrip` | `#FFC574` | 0.00 / 0.40 | `#FFA94A` x 4.0 |
| `Emissive_NameLightbox` | `#FFF0D2` | 0.00 / 0.40 | `#FFE1A8` x 3.0 |
| `Emissive_PlatformGlow` | `#FFE6B8` | 0.00 / 0.40 | `#FFD590` x 4.0 |

### Suggested collision

- **Main entrance block:** one box 8.0 x 6.0 m footprint, X `[-5.15, 2.85]`, Z `[-4.00, 2.00]`, height 5.0 m. This blocks the walls/roof while leaving the stair opening to be handled as a walkable surface (or use the fascia wrapper X `[-5.25, 2.95]`, Z `[-4.10, 2.10]` if overhangs should count).
- **Stair flight / landing:** walkable ramp collider inside X `[-0.80, 2.00]`, rising from (Z `+2.20`, Y `0.00`) to (Z `-2.75`, Y `2.52`), then a flat landing to Z `-4.00` at Y `2.52`. Side walls at X `-0.80` and X `+2.00`; treads are visual only.
- **Canopy columns:** three boxes 0.42 x 0.42 m footprint, height 4.0 m, at `(X, Z)` = `(-4.70, 3.50)`, `(-1.10, 3.50)`, `(2.40, 3.50)`. The canopy itself is overhead (underside Y ~4.0 m) and does not need a ground footprint.
- **Sign pylon:** box 2.0 x 0.8 m, X `[3.25, 5.25]`, Z `[-1.05, -0.25]`, height 5.0 m.
- **Single-box fallback:** overall AABB 10.50 x 8.20 m footprint, height 5.0 m (blocks under-canopy and stairs; not recommended for gameplay).

---

## B. Chai stall

Compact Atta Market tea stall with four timber posts, a red/yellow/blue tarp lean-to, wood counter, steel kettle and cutting-chai glasses, two stacked crates, a 1.2 x 0.4 m bench, warm emissive signboard and two hanging bulbs.

### Dimensions and footprint (glTF axes, metres)

- **Overall exported bounds:** X `[-1.20, 1.20]`, Y `[0.00, 2.40]`, Z `[-0.80, 0.802]`; width 2.40, height 2.40, depth 1.602.
- **Origin `(0, 0, 0)`:** centre of the nominal 2.4 x 1.5 m stall footprint on the ground. The tarp overhangs 0.05 m beyond the 1.5 m nominal depth at front and back; the 0.002 m valance skin gives the 1.602 m exported depth.
- **Tarp lean-to:** 2.40 m wide x 1.60 m deep; front eave Y `2.40` at glTF Z `+0.80`, back eave Y `2.07` at Z `-0.80`, three color strips (red / yellow / blue from -X to +X), shallow mid-span sag of 0.035 m, 0.012 m cloth thickness, and a 0.135 m deep front valance. A blue tarp curtain closes the back.
- **Four posts:** 0.075 x 0.075 m timber at `(X, Z)` = `(±1.12, +0.69)` (front, 2.30 m tall) and `(±1.12, -0.69)` (back, 2.01 m tall), tied by front/back beams and two sloping rafters.
- **Counter:** top slab 1.76 m wide x 0.52 m deep at Y `1.00`, X `[-0.60, 1.16]`, Z `[-0.21, +0.31]`; body X `[-0.55, 1.12]`, Z `[-0.16, +0.26]`, Y `0.00-0.94`; blue front band and three dark inset strips.
- **Steel kettle:** sits on a dark steel tray on the counter at about X `0.68`, Z `+0.06`; 8-sided faceted body and lid, box knob, 4-sided spout and squared arch handle; top of handle Y ~1.356. Two 4-sided steel cutting-chai glasses stand beside it.
- **Two crates:** stacked rear-left inside the frame. Bottom crate X `[-1.06, -0.66]`, Z `[-0.54, -0.14]`, Y `0.00-0.34`; top crate X `[-1.03, -0.67]`, Z `[-0.53, -0.17]`, Y `0.34-0.64`. Both use dark slat-gap quads on front and right faces.
- **Bench:** 1.20 m long x 0.40 m deep x 0.45 m high at front-left: X `[-1.18, 0.02]`, Z `[+0.335, +0.74]`, three seat slats on four legs.
- **Signboard:** 1.40 x 0.39 m dark wood backing at front, X `[-0.65, 0.75]`, Y `1.80-2.19`, glTF Z `+0.64-+0.70`; the `Emissive_Sign` face is 1.28 x 0.29 m. Painted marks: a steaming cup icon and abstract placeholder copy bars (no readable brand text).
- **Two hanging bulbs:** at X `-0.38` and `+0.72`, glTF Z `+0.735`, cord from the front beam, 6-sided socket, 6-sided faceted `Emissive_Bulb` diamond centered at Y `1.66`.

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Chai_Frame` | 96 | `Wood_Post`, `Wood_Dark` |
| `Chai_Tarp` | 44 | `Tarp_Red`, `Tarp_Yellow`, `Tarp_Blue` |
| `Chai_Counter` | 72 | `Wood_Counter`, `Wood_Light`, `Tarp_Blue`, `Wood_Dark` |
| `Chai_Bench` | 84 | `Wood_Counter`, `Wood_Post` |
| `Chai_Crates` | 40 | `Wood_Counter`, `Wood_Light`, `Wood_Dark` |
| `Chai_Kettle` | 106 | `Steel_Dark`, `Steel_Galvanized` |
| `Chai_Sign` | 68 | `Wood_Dark`, `Emissive_Sign`, `Tarp_Blue`, `Tarp_Red` |
| `Chai_Bulbs` | 72 | `Rubber_Black`, `Steel_Dark`, `Emissive_Bulb` |
| **Total** | **582** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Tarp_Red` | `#C63D32` | 0.00 / 0.86 | - |
| `Tarp_Yellow` | `#E9B83F` | 0.00 / 0.86 | - |
| `Tarp_Blue` | `#2F5FA6` | 0.00 / 0.86 | - |
| `Wood_Post` | `#9B6B3D` | 0.00 / 0.82 | - |
| `Wood_Counter` | `#B9814A` | 0.00 / 0.78 | - |
| `Wood_Light` | `#D2A26B` | 0.00 / 0.74 | - |
| `Wood_Dark` | `#5E432C` | 0.00 / 0.85 | - |
| `Steel_Galvanized` | `#8D9AA5` | 0.75 / 0.32 | - |
| `Steel_Dark` | `#47535E` | 0.60 / 0.45 | - |
| `Rubber_Black` | `#20252B` | 0.00 / 0.72 | - |
| `Emissive_Sign` | `#FFE8B4` | 0.00 / 0.45 | `#FFD27A` x 2.2 |
| `Emissive_Bulb` | `#FFD27A` | 0.00 / 0.35 | `#FFB24A` x 8.0 |

### Suggested collision

- **Simple full-footprint box (recommended):** 2.40 x 1.60 m footprint, X `[-1.20, 1.20]`, Z `[-0.80, +0.802]`, height 2.40 m. Centered on the origin. Use the nominal 2.40 x 1.50 m version if the 0.05 m tarp overhang and 0.002 m front valance projection are ignored.
- **Walkable-under-canopy variant:** four post boxes 0.08 x 0.08 m; counter box 1.76 x 0.52 m at X `[-0.60, 1.16]`, Z `[-0.21, +0.31]`, height 1.00 m; bench box 1.20 x 0.40 m at X `[-1.18, 0.02]`, Z `[+0.335, +0.74]`, height 0.45 m; crate stack box 0.40 x 0.40 m at X `[-1.06, -0.66]`, Z `[-0.54, -0.14]`, height 0.64 m. The tarp underside is above 2.0 m and needs no ground collider.

---

## C. Streetlight + utility pole pair

Paired roadside infrastructure: an 8 m six-sided concrete utility pole with two crossarms and four ceramic insulators, a 9 m six-sided steel streetlight with a curved 2 m reach and cobra-head lamp, and four sagging overhead cables (two pairs) spanning 12 m along X between the poles.

### Dimensions and origin (glTF axes, metres)

- **Overall exported bounds:** X `[-6.30, 6.27]`, Y `[0.00, 8.985]`, Z `[-0.65, 2.57]`; width 12.57, height 8.985, depth 3.22.
- **Origin `(0, 0, 0)`:** ground midpoint between the two pole centrelines. Utility pole centre is at `(X, Z)` = `(-6.0, 0.0)`; streetlight centre is at `(+6.0, 0.0)`. Cables run from X `-6.0` to X `+6.0` (12.0 m span).
- **Utility pole:** 8.00 m tall, 6-sided concrete frustum (base radius 0.21 m, top radius 0.13 m) on a 0.36 m high, 0.30 m radius concrete collar. Two horizontal steel crossarms along Z at Y `7.15` (1.30 m long) and Y `6.47` (1.10 m long), each with two 6-sided ceramic insulators at Z `±0.42`, plus front-side diagonal steel braces.
- **Streetlight pole:** 8.95 m tall, 6-sided tapered steel frustum (base radius 0.16 m, top radius 0.078 m) on a 0.55 m high, 0.27 m radius concrete collar, with a front access hatch and arm junction collar. Nominal height including the cobra head is 9.0 m (raw maximum Y `8.985`).
- **Arm and cobra lamp:** arm root leaves the pole near Y `8.26` and reaches Z `+2.00` (the root/elbow offsets give roughly 2.0 m forward projection), supporting a faceted 0.62 m long cobra head reaching Z `+2.57`. The warm `Emissive_StreetLamp` lens is a 0.19 x 0.34 x 0.05 m box under the head at Y ~8.82. A small diagonal brace stiffens the arm.
- **Cable brackets:** matching steel bracket arms on the streetlight at Y `7.15` and Y `6.47` with two ceramic insulators each anchor the far cable ends.
- **Four sagging cables:** two pairs at Z `±0.42`, each cable a 4-sided tube (radius 0.032 m) with 6 straight segments. Upper pair endpoints at Y `7.30`, mid-span sag 0.62 m (lowest Y `6.68`); lower pair endpoints at Y `6.615`, sag 0.72 m (lowest Y `5.895`).

### Objects

| Object | Triangles | Materials |
| --- | ---: | --- |
| `Utility_Pole` | 144 | `Concrete_Base`, `Concrete_Pole`, `Steel_Galvanized`, `Steel_Dark`, `Ceramic_Insulator` |
| `Streetlight_Pole` | 56 | `Concrete_Base`, `Steel_Galvanized`, `Steel_Dark` |
| `Streetlight_ArmLamp` | 76 | `Steel_Galvanized`, `Steel_Dark`, `Emissive_StreetLamp` |
| `Streetlight_CableBrackets` | 88 | `Steel_Galvanized`, `Ceramic_Insulator` |
| `Overhead_Cables` | 208 | `Cable_Black` |
| **Total** | **572** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Concrete_Pole` | `#A8A49B` | 0.00 / 0.90 | - |
| `Concrete_Base` | `#7F7C75` | 0.00 / 0.92 | - |
| `Steel_Galvanized` | `#8C99A4` | 0.65 / 0.40 | - |
| `Steel_Dark` | `#3E4A55` | 0.55 / 0.45 | - |
| `Cable_Black` | `#1F2329` | 0.00 / 0.65 | - |
| `Ceramic_Insulator` | `#E9E3D5` | 0.00 / 0.30 | - |
| `Emissive_StreetLamp` | `#FFE2A6` | 0.00 / 0.35 | `#FFC46B` x 8.0 |

### Suggested collision

- **Recommended (gameplay):** two pole boxes, each 0.60 x 0.60 m in X/Z and 9.0 m tall, centred at `(-6.0, 0.0)` and `(+6.0, 0.0)`. This covers the widest base collars (0.30 m and 0.27 m radius) and leaves the space between the poles walkable.
- **Crossarm / single-strip footprint:** 12.57 x 1.30 m strip, X `[-6.30, 6.27]`, Z `[-0.65, +0.65]`, if the 1.30 m long crossarms should be included in a ground shadow/collision footprint. Cables and the 2.1 m streetlight arm are overhead (arm/lamp underside near Y `8.3-8.8`) and do not need ground collision; if overhead collision is desired, the arm/lamp reaches Z `+2.57`.
- **Full AABB fallback:** 12.57 x 3.22 m footprint, height 8.985 m (not recommended: blocks the area under the cables and lamp arm).

---

## Regeneration

Run from the repository root (`C:\Users\Ayush\desktop\ncrsimulator`) in PowerShell. Each script rebuilds the scene from factory startup, exports its GLB, saves its `.blend` before adding preview helpers, and renders its PNG preview. Existing outputs are overwritten; Blender may leave `.blend1` backup files when overwriting.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/props/generate_metro_gateway.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/props/generate_chai_stall.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/props/generate_streetlight_utility.py
```

The generators resolve all output paths relative to their own location, so they should be invoked at the paths shown above. They use Workbench for the preview (960 x 640, 16x anti-aliasing, cavity and shadows enabled) and do not use Cycles.

## Verification

Re-import each GLB in a fresh headless Blender process and print both the raw GLB JSON checks and the imported Blender scene:

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
foreach ($prop in 'metro_gateway', 'chai_stall', 'streetlight_utility') {
    & $blender --background --factory-startup --python-exit-code 1 `
        --python assets/blender/props/verify_glb.py `
        -- "assets/exported/props/$prop.glb"
}
```

`verify_glb.py` checks the GLB header/JSON chunk, object/material names, raw glTF triangle count and accessor bounds, absence of nodes with transforms, absence of cameras/images, successful Blender import, total and per-object triangle counts, dimensions, and the existence and byte sizes of the sibling `.blend` and `_preview.png`.

Recorded fresh-process results for the current files:

| Prop | Raw glTF bounds X / Y / Z | Imported + raw tris | Object transforms | `.blend` | Preview PNG |
| --- | --- | ---: | --- | --- | --- |
| `metro_gateway` | X `[-5.25, 5.25]`, Y `[0, 5.0]`, Z `[-4.1, 4.1]` | 1,012 | identity | exists, 114,997 bytes | exists, 594,705 bytes |
| `chai_stall` | X `[-1.2, 1.2]`, Y `[0, 2.4]`, Z `[-0.8, 0.802]` | 582 | identity | exists, 111,745 bytes | exists, 614,008 bytes |
| `streetlight_utility` | X `[-6.3, 6.27]`, Y `[0, 8.985]`, Z `[-0.65, 2.57]` | 572 | identity | exists, 105,587 bytes | exists, 576,147 bytes |

Emissive materials confirmed in raw GLB data (`emissiveFactor` + `KHR_materials_emissive_strength`): `Emissive_CanopyLights` x5, `Emissive_FasciaStrip` x4, `Emissive_NameLightbox` x3, `Emissive_PlatformGlow` x4, `Emissive_Sign` x2.2, `Emissive_Bulb` x8, `Emissive_StreetLamp` x8.

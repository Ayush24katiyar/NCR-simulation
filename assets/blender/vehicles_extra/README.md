# Extra vehicle assets (procedurally generated in Blender 5.3.1)

Four original, game-ready low-poly vehicles for the Noida browser city slice.
Everything here lives in its own folders (`assets/blender/vehicles_extra/**`,
`assets/exported/vehicles_extra/**`) and was authored from scratch for this
project. The three required vehicles are `e_rickshaw`, `city_bus` and
`delivery_scooter`; `sedan` is the optional fourth.

| Vehicle | GLB (runtime) | Blend source | Generator script | Preview |
| --- | --- | --- | --- | --- |
| Electric rickshaw (e-rickshaw) | `assets/exported/vehicles_extra/e_rickshaw.glb` | `assets/blender/vehicles_extra/e_rickshaw.blend` | `assets/blender/vehicles_extra/build_e_rickshaw.py` | `assets/blender/vehicles_extra/previews/e_rickshaw.png` |
| Generic city bus | `assets/exported/vehicles_extra/city_bus.glb` | `assets/blender/vehicles_extra/city_bus.blend` | `assets/blender/vehicles_extra/build_city_bus.py` | `assets/blender/vehicles_extra/previews/city_bus.png` |
| Delivery scooter | `assets/exported/vehicles_extra/delivery_scooter.glb` | `assets/blender/vehicles_extra/delivery_scooter.blend` | `assets/blender/vehicles_extra/build_delivery_scooter.py` | `assets/blender/vehicles_extra/previews/delivery_scooter.png` |
| Compact sedan (optional) | `assets/exported/vehicles_extra/sedan.glb` | `assets/blender/vehicles_extra/sedan.blend` | `assets/blender/vehicles_extra/build_sedan.py` | `assets/blender/vehicles_extra/previews/sedan.png` |

Shared code lives in `assets/blender/vehicles_extra/kit.py` (bmesh helpers,
materials, wheel/lamp builders, preview/export/report runner), written for this
folder and modelled on the conventions of `assets/blender/vehicles/` (which it
does not modify or import). `assets/blender/vehicles_extra/verify_glb.py` is the
fresh-process GLB verifier.

All geometry is generated from code: solid-colour Principled BSDF materials,
no textures, no UVs, no third-party models, no logos/brands/badges/readable
text. Each generator rebuilds its `.glb`, `.blend` and preview PNG from
scratch.

## Measured results

Numbers below come from fresh headless Blender re-imports of each GLB
(`verify_glb.py`, 413 checks total, all passing). Triangles are the
triangulated counts stored in each GLB.

| | e_rickshaw | city_bus | delivery_scooter | sedan |
| --- | --- | --- | --- | --- |
| Length (glTF Z, front to rear) | 2.520 m | 10.510 m | 1.846 m | 4.359 m |
| Width (glTF X, incl. wheels/mirrors) | 1.156 m | 2.500 m | 0.690 m | 1.792 m |
| Height (glTF Y, ground to top) | 1.750 m | 3.033 m | 1.231 m | 1.480 m |
| Bounds, glTF space (x, y, z) | x ±0.578, y 0.000..1.750, z −1.270..+1.250 | x ±1.250, y 0.000..3.033, z −5.256..+5.254 | x ±0.345, y 0.000..1.231, z −0.930..+0.916 | x ±0.896, y 0.000..1.480, z ±2.180 |
| Triangles (total) | 2,342 | 3,448 | 1,572 | 2,972 |
| Triangles: `Body` node | 1,550 | 2,392 | 1,044 | 1,916 |
| Triangles per wheel | 264 (3 wheels = 792) | 264 (4 wheels = 1,056) | 264 (2 wheels = 528) | 264 (4 wheels = 1,056) |
| Vertices (as exported) | 2,799 + 3 × 362 = 3,885 | 4,656 + 4 × 362 = 6,104 | 1,980 + 2 × 362 = 2,704 | 3,162 + 4 × 362 = 4,610 |
| Target triangles | 1,500–3,000 | 2,000–4,500 | 700–1,600 | 1,800–3,200 |
| GLB size (uncompressed) | 118,188 bytes | 174,028 bytes | 82,648 bytes | 134,800 bytes |
| `.blend` size | 123,702 bytes | 129,935 bytes | 117,634 bytes | 124,932 bytes |
| Preview PNG (960×640, EEVEE) | 586,329 bytes | 599,516 bytes | 559,121 bytes | 572,168 bytes |
| Generator script size | 8,378 bytes | 10,096 bytes | 6,859 bytes | 8,245 bytes |
| glTF version / generator | 2.0 / Khronos glTF Blender I/O v5.3.43 | same | same | same |

All four GLBs contain only `nodes`, `meshes`, `materials`, `accessors`,
`bufferViews`, `buffers`, `scenes`, `scene`, `asset` — no images, textures,
samplers, animations, skins, cameras, lights or glTF extensions. Every
primitive has only `POSITION` + `NORMAL` attributes and `TRIANGLES` mode.

## Orientation and pivot conventions

- glTF 2.0 binary (`.glb`), metres, **+Y up**, **+Z forward** (vehicle front),
  **+X = vehicle's left** (so `Wheel_FL` sits at +X). Right-handed.
- Authoring space is Blender Z-up (-Y front, +X left, +Z up); the exporter
  (`export_yup=True`) maps Blender (x, y, z) → glTF (x, z, −y).
- Origin `(0, 0, 0)` is at **ground level, centred between the wheels**; the
  lowest vertex of every model is the tyre contact patch at y = 0.000.
- **Wheels are separate mesh nodes** with no parents/children, identity
  rotation and unit scale; each wheel node's `translation` is its axle centre
  (the pivot), and all geometry is built around local X, so the engine spins
  each wheel about its **local X axis** (right-side wheels are modelled with
  the hub facing −X). `Body` sits at the origin with identity transform. No
  other transform is left unapplied.
- Materials are shared by name across vehicles where the look is the same
  (`Trim`, `Chrome`, `Glass`, `Tire`, `Headlight`, `Taillight`), with slightly
  vehicle-specific constants as listed in the material tables below.

## Wheel axle positions (glTF space, metres)

| Vehicle | Node | glTF translation (axle/pivot) | Radius R | Width W | Rim radius / hub radius | Spin axis |
| --- | --- | --- | --- | --- | --- | --- |
| e_rickshaw | `Wheel_FL` (single front, centred at X = 0) | (0.000, 0.235, 0.930) | 0.235 | 0.105 | 0.140 / 0.048 | local X |
| e_rickshaw | `Wheel_RL` | (0.510, 0.260, −0.720) | 0.260 | 0.110 | 0.155 / 0.052 | local X |
| e_rickshaw | `Wheel_RR` | (−0.510, 0.260, −0.720) | 0.260 | 0.110 | 0.155 / 0.052 | local X |
| city_bus | `Wheel_FL` | (1.100, 0.500, 3.450) | 0.500 | 0.300 | 0.290 / 0.090 | local X |
| city_bus | `Wheel_FR` | (−1.100, 0.500, 3.450) | 0.500 | 0.300 | 0.290 / 0.090 | local X |
| city_bus | `Wheel_RL` | (1.100, 0.500, −2.950) | 0.500 | 0.300 | 0.290 / 0.090 | local X |
| city_bus | `Wheel_RR` | (−1.100, 0.500, −2.950) | 0.500 | 0.300 | 0.290 / 0.090 | local X |
| delivery_scooter | `Wheel_F` | (0.000, 0.210, 0.660) | 0.210 | 0.095 | 0.120 / 0.040 | local X |
| delivery_scooter | `Wheel_R` | (0.000, 0.210, −0.600) | 0.210 | 0.105 | 0.120 / 0.040 | local X |
| sedan | `Wheel_FL` | (0.785, 0.315, 1.320) | 0.315 | 0.200 | 0.195 / 0.062 | local X |
| sedan | `Wheel_FR` | (−0.785, 0.315, 1.320) | 0.315 | 0.200 | 0.195 / 0.062 | local X |
| sedan | `Wheel_RL` | (0.785, 0.315, −1.330) | 0.315 | 0.200 | 0.195 / 0.062 | local X |
| sedan | `Wheel_RR` | (−0.785, 0.315, −1.330) | 0.315 | 0.200 | 0.195 / 0.062 | local X |

Chassis numbers:

| Vehicle | Wheelbase | Track (wheel centres) | Front / rear overhang | Notes |
| --- | --- | --- | --- | --- |
| e_rickshaw | 1.650 m (axles z = +0.930 / −0.720) | front 0 (single), rear 1.020 m | 1.250 / 1.270 m to bounding box | `Wheel_FL` is the only front wheel; rotate around local X to roll; steer by yawing the node/own pivot |
| city_bus | 6.400 m (axles z = +3.450 / −2.950) | 2.200 m | 1.800 / 2.300 m to body | wheel outer faces sit at x = ±1.250 (the width limit); underside is open (no floor pan geometry) |
| delivery_scooter | 1.260 m (axles z = +0.660 / −0.600) | 0 (both centred) | 0.916 / 0.930 m to bounding box | wheels are single-track; front fender is part of `Body` |
| sedan | 2.650 m (axles z = +1.320 / −1.330) | 1.570 m | 0.830 / 0.850 m | wheel outer faces at x = ±0.885, arch lips at ±0.896 |

All wheel meshes use 12 circumferential segments, so with the tyre radius R the
lowest vertex sits exactly at y = 0 when the wheel node sits at y = R.

## Object and material-slot tables

`Body` is always at (0, 0, 0). Wheel nodes use the translations above. Slot
counts are triangles.

**`e_rickshaw.glb` — 3 nodes + Body**

| Node | Node triangles | Material slots (tris) |
| --- | --- | --- |
| `Body` | 1,550 | `Body` 284, `Canopy` 208, `Trim` 580, `Chrome` 152, `Glass` 12, `Seat` 176, `Headlight` 50, `Taillight` 88 |
| `Wheel_FL`, `Wheel_RL`, `Wheel_RR` | 264 each | `Tire` 144, `Chrome` 120 |

**`city_bus.glb` — 5 nodes + Body**

| Node | Node triangles | Material slots (tris) |
| --- | --- | --- |
| `Body` | 2,392 | `Body` 552, `Trim` 988, `Chrome` 464, `Glass` 168, `Headlight` 88, `Taillight` 88, `DestinationBoard` 44 |
| `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR` | 264 each | `Tire` 144, `Chrome` 120 |

**`delivery_scooter.glb` — 3 nodes + Body**

| Node | Node triangles | Material slots (tris) |
| --- | --- | --- |
| `Body` | 1,044 | `Body` 352, `Trim` 324, `Chrome` 148, `Glass` 24, `Seat` 44, `CargoBox` 44, `Headlight` 40, `Taillight` 44, `Indicator` 24 |
| `Wheel_F`, `Wheel_R` | 264 each | `Tire` 144, `Chrome` 120 |

**`sedan.glb` — 5 nodes + Body**

| Node | Node triangles | Material slots (tris) |
| --- | --- | --- |
| `Body` | 1,916 | `Body` 712, `Trim` 908, `Chrome` 96, `Glass` 24, `Headlight` 88, `Taillight` 88 |
| `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR` | 264 each | `Tire` 144, `Chrome` 120 |

## Materials

Principled BSDF, solid colours only (hex values are the authored sRGB colours;
glTF stores the linear equivalents as `baseColorFactor`). No textures, no UVs,
no vertex colours. Emissive materials use Emission Strength 1.0, so they are
plain `emissiveFactor` values and need no `KHR_materials_emissive_strength`
extension. All materials are opaque (`alphaMode` = `OPAQUE`).

| Material | Used in | Base (sRGB) | Metallic | Roughness | Emission (sRGB → emissiveFactor) | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `Body` | e_rickshaw | `#E3A81C` | 0.10 | 0.40 | – | Yellow lower body: nose cowl, tub, front mudguard. Tintable |
| `Canopy` | e_rickshaw | `#1F8F52` | 0.05 | 0.50 | – | Green canopy roof, mid/rear posts, rear valance. Tintable |
| `Body` | city_bus | `#5A8A96` | 0.15 | 0.38 | – | Neutral green-blue bus body paint (roof AC housing, mirrors, fairing). Tintable |
| `Body` | delivery_scooter | `#C9CDD2` | 0.20 | 0.36 | – | Neutral light-grey paint: leg shield, floorboard, rear body, nacelle. Tintable |
| `Body` | sedan | `#A9AFB8` | 0.20 | 0.36 | – | Neutral mid-grey paint. Tintable |
| `Trim` | all | `#161616` (rick, bus) / `#151515` (scooter) / `#141414` (sedan) | 0.00 | 0.62 (rick, scooter) / 0.60 (bus, sedan) | – | Black trim: frames, pillars, bumpers, wheel-arch sockets/wells, skirts, rubber, rack, door leaves |
| `Chrome` | all | `#C8CCD0` (rick) / `#C4C8CC` (bus, sedan) / `#C6CACE` (scooter) | 1.00 | 0.24 (rick, bus) / 0.22 (scooter, sedan) | – | Metallic rims, fork, handlebar, brackets, bezels, grab rails, slats, door handles, belt strips, plate strips |
| `Glass` | all | `#101E28` (rick) / `#0E1820` (bus) / `#0F1A22` (scooter) / `#0E161D` (sedan) | 0.10 | 0.08 (rick, bus, scooter) / 0.07 (sedan) | – | Opaque dark glazing; on the scooter only the mirror glass plates |
| `Tire` | all | `#151515` | 0.00 | 0.92 | – | Tyres |
| `Seat` | e_rickshaw | `#5E2C25` | 0.00 | 0.58 | – | Driver saddle + backrest, rear bench cushion + backrest |
| `Seat` | delivery_scooter | `#2B2727` | 0.00 | 0.60 | – | Saddle |
| `CargoBox` | delivery_scooter | `#59626E` | 0.05 | 0.55 | – | Plain delivery box on the rear rack (no markings). Tintable |
| `Headlight` | all | `#FFF2D2` | 0.00 | 0.25 | `#FFD08A` → (1.000, 0.631, 0.254) | Warm emissive lens (bezel is `Chrome` on the e-rickshaw/scooter, `Trim` on bus/sedan) |
| `Taillight` | all | `#E3221B` | 0.00 | 0.30 | `#FF2A1A` → (1.000, 0.023, 0.010) | Red emissive lens |
| `DestinationBoard` | city_bus | `#221704` | 0.00 | 0.40 | `#FFB13B` → (1.000, 0.440, 0.044) | Amber emissive front destination strip — abstract, no glyphs or text |
| `Indicator` | delivery_scooter | `#FF9B1F` | 0.00 | 0.35 | `#FF8A1E` → (1.000, 0.254, 0.013) | Amber emissive front indicator lenses on the leg shield |

## What is in each model

**e_rickshaw** (original electric rickshaw, Noida street staple): tapered
yellow nose cowl with one round headlight (chrome bezel) and black front
bumper; yellow front mudguard, chrome fork legs, handlebar with grips and
instrument pod behind the windshield; raked dark windshield in a black frame;
green domed canopy roof with a black rim slab; green mid and rear canopy posts
with open sides for passenger entry; green rear valance across the top; yellow
passenger tub with dark rear wheel-arch flares and chrome side grab rails;
driver saddle + backrest and a maroon rear bench (cushion + tilted backrest)
visible through the open sides; two red taillights in black surrounds, blank
plate recess and rear bumper. No `Wheel_FR` node: the single front wheel is
`Wheel_FL` at X = 0.

**city_bus** (original generic Indian city bus): 12-point chamfered-shell
lofted body with rounded nose and tail, continuous dark side window band split
by body-coloured pillars (7 per side), dark lower rub strip, rear quarter vent
panel; large framed windshield with two wipers; amber abstract destination
strip above the windshield; two rectangular headlights, intake slot, black
bumpers with chrome blank-plate strips; large framed rear window, engine hatch
panel with four chrome slats, two vertical red taillights, rear quarter vents;
four dark wheel-arch sockets around the wheels; roof AC unit with dark top
grille, roof hatch, front roof vent, small rear roof fairing; compact corner
mirrors kept inside the 2.5 m width envelope. No livery, route text, logos or
badges.

**Bus door side:** both door insets are on the **left side of the vehicle =
+X in glTF space** (Blender +X), which is the kerb side for left-hand traffic
as in India. Front door: glTF z = +1.60..+2.70 (just behind the front wheel
arch); rear door: glTF z = −1.85..−0.75 (just ahead of the rear wheel arch).
Each door is 1.10 m wide, 0.50..2.46 m high, built as a black rubber frame with
a dark lower leaf, a chrome belt strip, dark glass, a chrome handle, proud of
the flank (there is no boolean hole in the body shell — the door panels overlay
the flank, the glazing lines up with the window band).

**delivery_scooter** (original step-through delivery scooter, no rider):
rounded-column front leg shield with round headlight (chrome bezel), chrome
accent strip and two amber indicators; front mudguard over the front wheel,
chrome fork legs; floorboard with dark rubber mat; under-seat rear body that
clears the rear wheel, dark rear mudguard, motor block and right-side
swingarm; dark saddle; plain grey cargo box with a lid seam on a black rear
rack; tail light in a black surround. Steering stem, chrome handlebar, rubber
grips, body-coloured nacelle, two chrome mirror stalks and mirror heads with
small dark glass plates (plates face rearward). Neutral tintable `Body`.

**sedan** (optional, original generic compact sedan): three-box lofted lower
body (nose, hood, flanks, trunk, tail), tapered greenhouse with dark windshield,
side windows and rear window, body-coloured A/B/C pillars, dark wheel wells
with body-coloured arch lips, rocker skirts, four door handles (two per side),
door mirrors, rectangular headlights with dark bezels, black grille with a
chrome bar, lower intake and front lip, rear taillights with dark bezels, blank
plate recess, rear valance and two wiper bars. Neutral grey `Body`.

## Collision footprint suggestions

Box colliders centred on the model origin (half-extents in glTF X/Z, with an
optional box or capsule in Y if the engine needs height). Mirrors/arch flares
are included where cheap; use the "tight" values if kerb clearance matters.

| Vehicle | Suggested collider | Half-extents (X × Z) | Height (Y) | Notes |
| --- | --- | --- | --- | --- |
| e_rickshaw | Box, 1.12 × 2.46 m | 0.56 × 1.23 | 1.75 m (0..1.75) | Covers tub + canopy; rear arch flares (x = ±0.578) overhang 1.8 cm |
| city_bus | Box, 2.44 × 10.36 m | 1.22 × 5.18 | 2.86 m roof (3.03 m with AC) | Use 2.50 × 10.50 m if you want the full visual envelope; doors on +X |
| delivery_scooter | Box, 0.56 × 1.82 m | 0.28 × 0.91 | 1.23 m (0..1.23) | Handlebar is 0.60 m, mirrors 0.69 m wide; narrow body collider lets it squeeze past kerbs |
| sedan | Box, 1.76 × 4.28 m | 0.88 × 2.14 | 1.48 m (0..1.48) | Tight body box; visual envelope incl. arch lips/mirrors is 1.79 × 4.36 m |

For point/ground tests the origin is the footprint centre on the ground; the
vehicle faces +Z, so `length/2` is the front overhang and the rear overhang in
local Z.

## Regeneration and verification

Run from the repository root in PowerShell. Each generator takes roughly
6–12 s including the 960×640 EEVEE preview, creates missing output folders,
writes the preview, exports the GLB (vehicle objects only, `use_selection=True`,
`export_apply=True`, `export_yup=True`) and saves the `.blend` (overwrite
without `.blend1` backups). Exit code is non-zero on failure and the last
printed line is `BUILD_OK`.

```powershell
$exe = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/build_e_rickshaw.py
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/build_city_bus.py
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/build_delivery_scooter.py
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/build_sedan.py
```

Append `-- --skip-preview` after the script path for a geometry-only run (no
Preview collection, no render; the saved `.blend` then has no camera/lights —
re-run without the flag to restore the preview setup).

Verify each GLB in its own fresh Blender process (parses the GLB container +
JSON chunk, then re-imports the GLB and checks nodes, pivots, transforms,
triangles, bounds, materials, emissives and companion files):

```powershell
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/verify_glb.py -- e_rickshaw
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/verify_glb.py -- city_bus
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/verify_glb.py -- delivery_scooter
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles_extra/verify_glb.py -- sedan
# or all four in one process:  ... verify_glb.py -- all
```

Last verification run: `e_rickshaw` 103/103, `city_bus` 108/108,
`delivery_scooter` 100/100, `sedan` 102/102 checks passed (`VERIFY_OK`).

Exporter parameters used (all confirmed on Blender 5.3.1):
`export_format='GLB'`, `export_apply=True`, `export_yup=True`,
`use_selection=True`, `export_cameras=False`, `export_lights=False`,
`export_animations=False`, `export_skins=False`, `export_morph=False`,
`export_materials='EXPORT'`, `export_normals=True`, `export_texcoords=False`,
`export_tangents=False`, `export_vertex_color='NONE'`, `export_extras=False`,
`export_image_format='NONE'`, `check_existing=False`.

## Origins and credit statement

These four vehicles (`e_rickshaw`, `city_bus`, `delivery_scooter`, `sedan`)
are original assets created for this project. All geometry, materials and
previews are procedurally generated by the scripts in this folder using
Blender 5.3.1; no third-party models, textures, photographs, fonts, decals,
trademarks, brand styling or livery artwork were used or traced. Suggested
credit line for `assets/CREDITS.md` when the credits are merged:

> Extra vehicles (`e_rickshaw`, `city_bus`, `delivery_scooter`, `sedan`) —
> original procedural low-poly models, generated in Blender 5.3.1 from the
> scripts in `assets/blender/vehicles_extra/`. No third-party assets.

## Caveats and integration notes

- **Glass is opaque** (`alphaMode` = `OPAQUE`, dark navy base colour) on
  purpose to avoid transparency sorting costs in the browser engine and keep
  the GLBs extension-free. Override the `Glass` material in-engine if
  translucent windows are wanted.
- **Emission** is stored as `emissiveFactor` only (strength 1.0): add emissive
  intensity / bloom in-engine for night-time glow. `DestinationBoard` and
  `Indicator` are extra emissive materials beyond `Headlight`/`Taillight`.
- **Tinting**: each vehicle's `Body` (plus `Canopy` on the e-rickshaw,
  `CargoBox` on the scooter) is a neutral or easily replaced solid colour —
  override the albedo or swap the material per instance for traffic variety.
  Material names repeat across vehicles with vehicle-specific constants; in
  engines that merge materials by name, keep materials per-script/per-model
  import scope or clone before overriding.
- **Wheel pivots vs "apply transforms"**: rotation and scale are applied on
  every object; `Body` is also applied to the origin. Wheel `location` stays
  at the axle centre because it is the rotation pivot — do not apply location
  on wheels.
- **Fake insets**: the bus doors, bus wheel-arch sockets, body panels,
  pillars and lights are separate prisms/boxes overlaid on the closed
  lofted shells (no boolean cuts), offset apart so no coplanar faces z-fight.
  Parts interpenetrate as is normal for low-poly game assets.
- **`.blend` files** contain two collections: `Vehicle` (`Body` + wheels, the
  only objects exported to GLB) and `Preview` (`Preview_Camera`, `Preview_Sun`,
  `Preview_Fill`, `Preview_Rim`, `Preview_Ground`). The preview never reaches
  the GLB; `PreviewGround` exists only in the `.blend`.
- **Previews** are 960×640 EEVEE renders (Standard view transform) from the
  front-left (door / kerb side) three-quarter view: e-rickshaw camera at
  Blender (+3.05, −4.05, 2.30); city bus (+8.0, −11.6, 4.8) lens 46 mm
  (with boosted fill/rim lights for its size); delivery scooter (+2.05, −2.55,
  1.35); sedan (+4.15, −5.90, 2.35) lens 48 mm. Rear details (taillights, rear
  windows, engine hatch, bench backrest) were checked separately during
  authoring but are not all visible in the shipped previews.
- **Uncompressed**: nothing here uses Draco/Meshopt compression — the GLBs are
  plain uncompressed glTF 2.0, readable by any loader.

# Vehicle assets (procedurally generated in Blender 5.3.1)

Two original, game-ready low-poly vehicles for the browser city slice:

| Vehicle | GLB (runtime) | Blend source | Generator script | Preview |
| --- | --- | --- | --- | --- |
| Auto-rickshaw (player vehicle) | `assets/exported/vehicles/auto_rickshaw.glb` | `assets/blender/vehicles/auto_rickshaw.blend` | `assets/blender/vehicles/build_auto_rickshaw.py` | `assets/blender/vehicles/previews/auto_rickshaw.png` |
| Compact hatchback (ambient traffic) | `assets/exported/vehicles/car_hatchback.glb` | `assets/blender/vehicles/car_hatchback.blend` | `assets/blender/vehicles/build_car_hatchback.py` | `assets/blender/vehicles/previews/car_hatchback.png` |

Everything is generated from code: solid-colour Principled BSDF materials, no
textures, no third-party models, no logos/brands/text. The two scripts are
self-contained (they intentionally duplicate the small bmesh helper block) and
rebuild their `.blend`, `.glb` and preview PNG from scratch.

## Measured results

Numbers below are from a fresh headless Blender re-import of each GLB
(triangles are the triangulated counts stored in the GLB).

| | auto_rickshaw | car_hatchback |
| --- | --- | --- |
| Length (glTF Z, front to rear) | 2.700 m | 4.000 m |
| Width (glTF X, incl. wheels) | 1.300 m | 1.750 m |
| Height (glTF Y, ground to roof) | 1.750 m | 1.500 m |
| Bounds, glTF space (x, y, z) | x ±0.650, y 0.000..1.750, z ±1.350 | x ±0.875, y 0.000..1.500, z ±2.000 |
| Triangles (total) | 3,800 | 3,172 |
| Triangles: `Body` | 2,744 | 2,116 |
| Triangles per wheel | 352 (3 wheels) | 264 (4 wheels) |
| Vertices (as exported) | 4,472 + 3 × 482 | 3,337 + 4 × 362 |
| GLB size (uncompressed) | 175,780 bytes | 140,776 bytes |
| `.blend` size | 139,530 bytes | 127,730 bytes |
| Preview PNG (960×640, EEVEE) | 596,470 bytes | 573,452 bytes |
| glTF version / generator | 2.0 / Khronos glTF Blender I/O v5.3.43 | same |

`auto_rickshaw.glb`: 3,800 tris (target 2,000–6,000). `car_hatchback.glb`:
3,172 tris (target 1,200–3,500).

## Orientation and pivot conventions

- glTF 2.0 binary (`.glb`), metres, **+Y up**, **+Z forward** (vehicle front),
  **+X = vehicle's left** (so `Wheel_FL` sits at +X). Right-handed.
- Origin `(0, 0, 0)` is at **ground level, centred between the wheels**; every
  vertex has `y >= 0` (lowest point is the tyre contact patch at y = 0).
- Scripts author in Blender space (-Y front, +Z up, +X left) and export with
  `export_yup=True`, which maps Blender `(x, y, z)` to glTF `(x, z, -y)`.
- **Wheels are separate mesh nodes** with no parent/children. Each wheel node
  keeps its `translation` at the axle centre (that is its pivot), with identity
  rotation and unit scale, so the engine can spin it about its **local X axis**
  (all wheel geometry is built around local X; right-hand wheels are modelled
  with the hub facing -X). No other transform is left unapplied: `Body` sits at
  the origin with identity rotation/scale.

### Object names, pivots and material slots

`auto_rickshaw.glb`

| Node | glTF translation (axle/pivot) | Radius / width | Material slots (tris) |
| --- | --- | --- | --- |
| `Body` | (0, 0, 0) | – | BodyGreen 560, CanopyYellow 208, Trim 900, Chrome 512, Glass 56, Seat 324, Headlight 96, Taillight 88 |
| `Wheel_FL` | (0, 0.245, 0.930) — single centred front wheel | R 0.245, W 0.110 | Tire 192, Chrome 160 |
| `Wheel_RL` | (0.565, 0.265, -0.700) | R 0.265, W 0.150 | Tire 192, Chrome 160 |
| `Wheel_RR` | (-0.565, 0.265, -0.700) | R 0.265, W 0.150 | Tire 192, Chrome 160 |

`car_hatchback.glb`

| Node | glTF translation (axle/pivot) | Radius / width | Material slots (tris) |
| --- | --- | --- | --- |
| `Body` | (0, 0, 0) | – | Body 716, Trim 828, Chrome 296, Glass 28, Headlight 160, Taillight 88 |
| `Wheel_FL` | (0.775, 0.310, 1.250) | R 0.310, W 0.200 | Tire 144, Chrome 120 |
| `Wheel_FR` | (-0.775, 0.310, 1.250) | R 0.310, W 0.200 | Tire 144, Chrome 120 |
| `Wheel_RL` | (0.775, 0.310, -1.270) | R 0.310, W 0.200 | Tire 144, Chrome 120 |
| `Wheel_RR` | (-0.775, 0.310, -1.270) | R 0.310, W 0.200 | Tire 144, Chrome 120 |

Hatchback chassis numbers: wheelbase 2.52 m (axles at z = +1.25 / -1.27),
track 1.55 m, ground clearance 0.225 m. Rickshaw: front axle z = +0.93, rear
axle z = -0.70.

## Materials

Principled BSDF, solid colours only (hex values are the authored sRGB colours;
glTF stores the linear equivalents as `baseColorFactor`). No textures, no UVs,
no vertex colours, no tangents, no image buffers in either GLB.

| Material | Used in | Base (sRGB) | Metallic | Roughness | Emission (sRGB) | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `BodyGreen` | rickshaw | `#1E7A3C` | 0.15 | 0.36 | – | Lower body, nose cowl, mudguards, rear panel |
| `CanopyYellow` | rickshaw | `#F2B705` | 0.10 | 0.40 | – | Roof dome and rear canopy panel |
| `Body` | hatchback | `#A9AFB8` | 0.20 | 0.36 | – | Neutral mid-grey paint; tint/override in-engine |
| `Trim` | both | `#151515` (rick) / `#141414` (hatch) | 0.00 | 0.62 / 0.60 | – | Roof rim, pillars, frame bars, grille, skirts, seat frame parts |
| `Chrome` | both | `#CBCFD3` / `#C4C8CC` | 1.00 | 0.22 | – | Rims, handlebar, fork, bumper, headlight bezel, grille strip |
| `Glass` | both | `#0F1B24` / `#0E161D` | 0.10 | 0.08 / 0.07 | – | Opaque dark glass (see caveats) |
| `Tire` | both | `#161616` / `#151515` | 0.00 | 0.92 | – | Tyres |
| `Seat` | rickshaw | `#5E2C25` | 0.00 | 0.58 | – | Driver saddle + rear bench cushion/backrest |
| `Headlight` | both | `#FFF2D2` | 0.00 | 0.25 | `#FFD08A` → emissiveFactor [1.0, 0.631, 0.254] | Warm emissive lens |
| `Taillight` | both | `#E3221B` | 0.00 | 0.30 | `#FF2A1A` → emissiveFactor [1.0, 0.023, 0.010] | Red emissive lens |

`Headlight`/`Taillight` use Emission Strength 1.0 so the GLB needs no
`KHR_materials_emissive_strength` extension. `Chrome` has metallic 1.0 (the
glTF exporter omits `metallicFactor` when it equals the 1.0 default).

## What is in each model

**Auto-rickshaw** (inspired by the classic Indian three-wheeler): green nose
cowl with a single round headlight, chrome strip and front mudguard over the
centred front wheel with chrome fork and handlebar (grips + instrument pod);
black-framed raked windshield with dark glass; yellow domed canopy roof with a
black rim slab; slim black B-pillars; open sides showing the maroon driver
saddle, rubber floor mat and rear bench (cushion + leaning backrest); yellow
rear canopy panel with framed dark rear window; green lower back panel with two
red taillights, a blank plate recess, chrome bumper bar on brackets and an
exhaust tip; green rear wheel arches over the two rear wheels.

**Compact hatchback**: lofted lower body (lofted nose, hood, flanks, tail with
a subtle waist crease), tapered greenhouse with windshield, side windows and
hatch glass as `Glass` faces and a body-coloured roof, body-coloured A/B/C
pillars overlaying the glass band, dark upper wheel-well arches with
body-coloured arch lips, rocker skirts, two door handles per side, door
mirrors (housing + dark glass plate), round headlights with chrome bezels,
black grille slot with a chrome bar, lower intake and front lip, rear
taillights, blank plate recess and rear valance. No badges, no manufacturer
styling.

## Regeneration

Run from the repository root in PowerShell:

```powershell
$exe = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles/build_auto_rickshaw.py
& $exe --background --factory-startup --python-exit-code 1 --python assets/blender/vehicles/build_car_hatchback.py
```

Each run takes roughly 5–15 s (EEVEE preview included), creates any missing
output folders, writes the preview, exports the GLB (vehicle objects only,
`use_selection=True`, `export_apply=True`, `export_yup=True`) and saves the
`.blend` (overwrite without `.blend1` backups). Exit code is non-zero on
failure (`--python-exit-code 1`), and the last printed line is `BUILD_OK`.

Append `-- --skip-preview` after the script path for a geometry-only run (no
Preview collection, no render, ~3–4 s). The generated `.blend` then has no
camera/lights; re-run without the flag to restore the preview setup.

Exporter parameters used (all confirmed to exist on Blender 5.3.1):
`export_format='GLB'`, `export_apply=True`, `export_yup=True`,
`use_selection=True`, `export_cameras=False`, `export_lights=False`,
`export_animations=False`, `export_skins=False`, `export_morph=False`,
`export_materials='EXPORT'`, `export_normals=True`, `export_texcoords=False`,
`export_tangents=False`, `export_vertex_color='NONE'`, `export_extras=False`,
`export_image_format='NONE'`, `check_existing=False`.

## Caveats and integration notes

- **Glass is opaque** (`alphaMode` = `OPAQUE`, dark navy base colour) on
  purpose, to avoid transparency sorting artefacts in Babylon.js and keep the
  GLB extension-free. If translucent glass is wanted, override the `Glass`
  material in-engine (alpha + blend mode) or edit the two `Glass` entries in
  the scripts' `PALETTE` and re-run.
- **Emission** is stored as `emissiveFactor` only (strength 1.0). Add
  emissive intensity / bloom in-engine if the lights should glow at night.
- **Rickshaw wheel naming**: there is no `Wheel_FR`. The single front wheel is
  `Wheel_FL` (centred at x = 0, z = +0.930); the rear wheels are `Wheel_RL` and
  `Wheel_RR`. Spin all three around local X. The front wheel has no separate
  steering pivot: rotate the wheel node around its local Y axis for steering
  visual, or attach your own pivot in-engine if needed.
- **Hatchback paint**: the `Body` material is a neutral grey (`#A9AFB8`,
  metallic 0.20). Tint `Body`'s albedo or swap the material per instance for
  traffic variety; `Trim`, `Chrome`, `Glass`, `Tire`, `Headlight` and
  `Taillight` are shared by every vehicle.
- **No UVs / tangents / textures / animations / skins / cameras / lights** in
  the GLBs — only `POSITION` and `NORMAL` vertex attributes. The look relies on
  flat-shaded facets with selective smooth shading (tyres, rims, wheel-arch
  bands, rickshaw roof dome, black roof rim, lamp lenses, hatchback hood/deck
  strip) using split normals, which is why the vertex count exceeds the
  triangle count.
- **Uncompressed GLB**: no Draco or Meshopt, so any glTF 2.0 loader can read
  it. Most of the bytes are raw vertex/index buffers.
- **`.blend` files** contain two collections: `Vehicle` (`Body` + wheels, the
  only objects selected for GLB export) and `Preview` (`Preview_Camera`,
  `Preview_Sun`, `Preview_Fill`, `Preview_Rim`, `Preview_Ground`). The Preview
  collection never reaches the GLB; the `PreviewGround` material exists only in
  the `.blend`.
- **Wheel origins vs "apply transforms"**: rotation and scale are applied on
  every object; `Body` is also applied to the origin. Wheel `location` is
  deliberately kept at the axle centre because it is the rotation pivot — do
  not "apply location" on wheels or they will spin around the ground origin.
- **Previews** are 960×640 EEVEE renders (Standard view transform) from the
  front-left three-quarter side (camera at Blender (+3.05, -4.35, 2.40) for the
  rickshaw and (+4.05, -5.85, 2.55) for the hatchback), so taillights/rear
  details are not visible in the shipped previews even though they are modelled
  and verified in the GLB.
- Geometry is authored as closed, outward-facing bmesh parts merged per
  object; parts interpenetrate rather than being booleaned (normal for
  low-poly game assets — no z-fighting was observed in the previews because
  overlapping surfaces are offset, not coplanar).

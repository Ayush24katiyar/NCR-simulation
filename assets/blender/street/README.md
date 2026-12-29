# Low-poly street-commerce props

Four original, procedurally generated low-poly street-commerce props for the Noida browser game: a four-bay high-street shopfront row, an auto/e-rickshaw stand bay, a street paan cart with umbrella, and a roadside hoarding carrying an original abstract poster. All geometry is authored from scratch in Blender 5.3.1 with solid-colour Principled BSDF materials and no textures, image data, brand names, logos, real advertising, or readable text.

## Original-assets credit statement

All four assets in `assets/blender/street/` and `assets/exported/street/` are original work created for this project. They are generated entirely from the Python scripts in this folder (no third-party models, meshes, textures, fonts, images, or scanned artwork). Suggested credit line for merging into `assets/CREDITS.md`:

> Street-commerce props — `shopfront_row`, `auto_stand`, `paan_cart`, `hoarding`: original procedural Blender 5.3.1 assets generated from scratch for this project (no third-party content).

All sign boards and the hoarding poster use abstract coloured blocks or original geometric shapes only (no real words, brand marks, film, political, or religious content).

## Files

| Prop | Exported GLB (`assets/exported/street/`) | Blender source + preview (`assets/blender/street/`) | Generator (`assets/blender/street/`) |
| --- | --- | --- | --- |
| Shopfront row | `shopfront_row.glb` (113,804 bytes) | `shopfront_row.blend` (129,527 bytes), `shopfront_row_preview.png` (628,311 bytes) | `generate_shopfront_row.py` |
| Auto / e-rickshaw stand | `auto_stand.glb` (36,252 bytes) | `auto_stand.blend` (104,651 bytes), `auto_stand_preview.png` (565,928 bytes) | `generate_auto_stand.py` |
| Paan cart + umbrella | `paan_cart.glb` (60,212 bytes) | `paan_cart.blend` (111,965 bytes), `paan_cart_preview.png` (602,025 bytes) | `generate_paan_cart.py` |
| Hoarding | `hoarding.glb` (33,984 bytes) | `hoarding.blend` (108,798 bytes), `hoarding_preview.png` (578,818 bytes) | `generate_hoarding.py` |

Shared helpers live in `street_common.py`; fresh-process verification lives in `verify_glb.py`.

## Conventions

- **Units / scale:** 1 unit = 1 metre.
- **Export axes:** glTF 2.0 binary with `+Y` up, front facing `+Z`, `+X` to the viewer's right when looking at the front. Scripts author in Blender space (front `-Y`, up `+Z`); `export_yup=True` maps Blender `(x, y, z)` to glTF `(x, z, -y)`. All coordinates in this README are **glTF axes** unless marked Blender.
- **Origins:** every asset has mesh origins at `(0, 0, 0)` on the ground plane (`Y = 0` is the lowest vertex of every GLB). Origin placement per asset is documented below.
- **Transforms:** all geometry is baked in mesh space. Every node has identity translation/rotation/scale, and raw glTF nodes carry no transform keys.
- **Materials:** Principled BSDF with solid base colours, no image textures, no UVs, no vertex colours, no tangents. Only `Emissive_*` materials have non-zero emission; they export with `KHR_materials_emissive_strength` (the only extension used). Hex values in the tables are sRGB base colours; GLB stores their linear equivalents.
- **Glass:** opaque dark glass (`alphaMode` `OPAQUE`) to avoid transparency sorting issues. On the paan cart the display case keeps its front and one side open so the jar rows stay visible; its glass top, back and shelf still read as a glass case.
- **Selection:** GLBs contain only the prop meshes: no cameras, lights, animations, skins, preview ground, or images.
- **Previews:** one 960 x 640 Blender Workbench solid-material PNG per prop (16x anti-aliasing, studio light, cavity and shadows). Workbench does not evaluate emission, so emissive parts show their bright base colours in the PNGs; emission strengths are present in the GLBs. Preview camera, ground and `_PreviewGround` material are created after the `.blend` is saved and never reach the source `.blend` or exported files.
- **Signage / poster:** all lettering is replaced by abstract rectangular bars, squares and diamonds. The hoarding poster is an original geometric public-interest composition (sun, tiered tree, hills, skyline, copy bars).

## Summary (fresh re-import of each GLB)

| Prop | Objects | Triangles (raw GLB = re-import) | Imported verts | glTF dimensions: width X x height Y x depth Z | Materials | `.blend` / preview PNG |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| `shopfront_row` | 6 | 1,796 | 3,580 | 12.00 x 4.20 x 4.00 m | 21 | 960 x 640 PNG |
| `auto_stand` | 4 | 528 | 672 | 9.00 x 2.40 x 2.51 m | 6 | 960 x 640 PNG |
| `paan_cart` | 7 | 770 | 1,572 | 2.20 x 2.20 x 1.36 m | 10 | 960 x 640 PNG |
| `hoarding` | 3 | 439 | 853 | 7.16 x 7.58 x 1.36 m | 12 | 960 x 640 PNG |

All four GLBs use glTF 2.0 (Blender 5.3.1 exporter), embed a single binary buffer, contain zero cameras/images/textures/animations/skins, carry no node transforms, and re-import cleanly in fresh headless Blender processes. All triangle targets were met (`shopfront_row` 900-1,800, `auto_stand` 250-600, `paan_cart` 350-800, `hoarding` 250-450).

| Prop | glTF bounds X | glTF bounds Y | glTF bounds Z | Emissive materials (strength) |
| --- | --- | --- | --- | --- |
| `shopfront_row` | `[-6.000, 6.000]` | `[0.000, 4.200]` | `[-2.000, 2.000]` | `Emissive_Sign` x3.0, `Emissive_Tube` x6.0 |
| `auto_stand` | `[-4.500, 4.500]` | `[0.000, 2.400]` | `[-1.260, 1.250]` | `Emissive_Sign` x4.0 |
| `paan_cart` | `[-1.100, 1.100]` | `[0.000, 2.200]` | `[-0.680, 0.680]` | `Emissive_Sign` x3.2, `Emissive_Bulb` x8.0 |
| `hoarding` | `[-3.580, 3.580]` | `[0.000, 7.580]` | `[-0.750, 0.610]` | `Emissive_Lamp` x6.0, `Emissive_Poster` x1.8 |

---

## A. Shopfront row (`shopfront_row.glb`)

Generic Indian high-street shopfront row: four 2.5 m shutter bays separated by plaster columns on stone plinths, a terracotta entablature band, plaster parapet with light coping, three striped awnings projecting to the front of the footprint, four wall sign panels, three double-sided projecting sign boxes, two window AC units, and a roof water tank + vent pipe tucked behind the parapet.

### Dimensions and footprint (glTF axes, metres)

- **Overall bounds:** X `[-6.000, 6.000]`, Y `[0.000, 4.200]`, Z `[-2.000, 2.000]`; 12.00 wide x 4.20 high x 4.00 deep.
- **Origin `(0, 0, 0)`:** ground centre of the 12 x 4 m footprint; facade plane at Z `+0.80`, building back wall at Z `-2.00`, awning fronts at Z `+2.00`.
- **Main block:** X `[-6, 6]`, Z `[-2.00, +0.80]`, flat roof deck at Y `3.70`. Parapet walls rise to Y `4.14` with a coping band to Y `4.20` (front coping projects to Z `+0.80`, sides/coping flush with X `±6.00` and Z `-2.00`).
- **Columns:** five columns from Y `0.45` to `2.96` with Y `0-0.45` plinth bases and Y `2.96-3.12` capitals; three internal columns 0.50 m wide, depth to Z `+1.12` (plinths to Z `+1.16`), plus two 0.25 m edge piers at X `±6`. Terracotta entablature band X `[-6, 6]`, Y `3.12-3.30`, Z `[+0.80, +1.10]`.
- **Bays:** clear openings 2.50 m wide centred at X = `-4.50`, `-1.50`, `+1.50`, `+4.50` (opening Y `0.05-2.80` between guide rails, roller box Y `2.80-2.98`).
  - Bay 1 (X `-4.50`) and Bay 4 (X `+4.50`): closed ribbed shutters, Y `0.06-2.80`, with bottom rail and six horizontal ribs.
  - Bay 2 (X `-1.50`): half-drawn shutter down to Y `1.45`; dark glass display window Y `0.45-1.45` with two mullions on a 0.45 m stone stall riser.
  - Bay 3 (X `+1.50`): half-drawn shutter down to Y `1.95`; dark glass display window Y `0.45-1.95` with two mullions on a 0.45 m stone stall riser.
- **Awnings (3):** bays 1, 2 and 4; each 2.60 m wide, attached at Z `+0.82` / Y `2.98` and sloping to Z `+2.00` / Y `2.58` (1.18 m projection, 0.03 m cloth thickness, 0.22 m front valance, steel front bar and two under-awning arms). Six stripes each: red/cream (bay 1), yellow/cream (bay 2), green/cream (bay 4).
- **Wall signs (4):** metal backing + coloured panel at Z `+0.86..+0.886`, Y `3.14-3.68` (panel Y `3.18-3.64`). Bay 1 X `[-5.62, -4.62]` (blue), bay 2 X `[-2.65, -0.35]` (red, 0.80 x 0.26 m `Emissive_Sign` lightbox), bay 3 X `[0.35, 2.65]` (blue, 0.82 x 0.26 m `Emissive_Sign` lightbox), bay 4 X `[4.62, 5.62]` (green).
- **Projecting sign boxes (3):** over columns X = `-3.0`, `0.0`, `+3.0`; 0.14 m thick (X ±0.07 frame, ±0.093 with panels/marks), Z `[+1.02, +1.72]`, Y `2.98-3.72` (spans the column capital / entablature corner). Double-sided panels and icons; the centre box (X `0.0`) has an `Emissive_Sign` icon on both faces.
- **Emissive tubes (4):** one 1.24 x 0.10 x 0.06 m box tube in front of each roller box at Z `[+0.98, +1.04]`, Y `2.82-2.88`, on two metal mounts.
- **AC units (2):** at X `-4.05` (bay 1) and X `+4.05` (bay 4); 0.86 wide x 0.42 high x 0.32 deep, Y `3.15-3.57`, Z `[+0.82, +1.18]` including brackets; octagonal fan plate and four vent louvres.
- **Roof details:** 8-sided black water tank centred at `(X, Z) = (-3.30, -0.95)`, radius 0.50 (lid 0.54), Y `3.70-4.18`; 4-sided vent pipe at `(3.20, -1.00)`, Y `3.70-4.14`. Both sit behind the front parapet (max Y `4.18` < `4.20`).

### Objects

| Object | Triangles | Imported verts | Materials |
| --- | ---: | ---: | --- |
| `Shopfront_Shell` | 312 | 624 | `Plaster`, `Plaster_Trim`, `Plaster_Dark`, `Plinth` |
| `Shopfront_Shutters` | 696 | 1,392 | `Shutter`, `Shutter_Dark`, `Metal`, `Glass`, `Plinth`, `Emissive_Tube` |
| `Shopfront_Awnings` | 288 | 576 | `Awning_Red`, `Awning_Yellow`, `Awning_Green`, `Awning_Stripe`, `Metal` |
| `Shopfront_Signs` | 270 | 540 | `Sign`, `Sign_Red`, `Sign_Green`, `Sign_Cream`, `Sign_Yellow`, `Metal`, `Emissive_Sign` |
| `Shopfront_AC` | 180 | 352 | `Ac_White`, `Metal` |
| `Shopfront_Roof` | 50 | 96 | `Tank_Black`, `Metal` |
| **Total** | **1,796** | **3,580** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Plaster` | `#E3BE96` | 0.00 / 0.88 | - |
| `Plaster_Trim` | `#F4E9D6` | 0.00 / 0.80 | - |
| `Plaster_Dark` | `#B2634A` | 0.00 / 0.86 | - |
| `Plinth` | `#6C6863` | 0.00 / 0.90 | - |
| `Shutter` | `#75838D` | 0.35 / 0.55 | - |
| `Shutter_Dark` | `#4D5A63` | 0.30 / 0.60 | - |
| `Metal` | `#3B454D` | 0.55 / 0.50 | - |
| `Glass` | `#24404E` | 0.20 / 0.14 | - |
| `Awning_Red` | `#C63F34` | 0.00 / 0.85 | - |
| `Awning_Yellow` | `#E5AD32` | 0.00 / 0.85 | - |
| `Awning_Green` | `#2E8A62` | 0.00 / 0.85 | - |
| `Awning_Stripe` | `#F5EAD4` | 0.00 / 0.85 | - |
| `Sign` | `#1F4E79` | 0.00 / 0.60 | - |
| `Sign_Red` | `#B63B31` | 0.00 / 0.60 | - |
| `Sign_Green` | `#23734F` | 0.00 / 0.60 | - |
| `Sign_Cream` | `#F6E9CD` | 0.00 / 0.60 | - |
| `Sign_Yellow` | `#F0BE45` | 0.00 / 0.60 | - |
| `Ac_White` | `#DDE1E0` | 0.00 / 0.55 | - |
| `Tank_Black` | `#2B3136` | 0.00 / 0.65 | - |
| `Emissive_Sign` | `#FFE7B4` | 0.00 / 0.45 | `#FFC96A` x 3.0 |
| `Emissive_Tube` | `#FFF3D6` | 0.00 / 0.40 | `#FFE2A6` x 6.0 |

### Suggested collision

- **Recommended full box:** 12.0 x 4.0 m footprint, X `[-6, 6]`, Z `[-2, 2]`, height 4.2 m. Awnings are excluded from collision (they sit at Y `2.56-3.0` and project over the front 1.2 m of the footprint).
- **Walkable-under-awning alternative:** main block box X `[-6, 6]`, Z `[-2.0, +0.8]`, height 4.2 m, plus optional column boxes ~0.56 x 0.36 m at X = `-5.71`, `-3.0`, `0.0`, `+3.0`, `+5.71`, Z `[+0.80, +1.16]`, full height (or up to Y 3.0). The awnings, sign boxes and tubes are overhead (lowest underside ~Y 2.53) and need no ground collider.

---

## B. Auto / e-rickshaw stand (`auto_stand.glb`)

Auto and e-rickshaw stand bay furniture (no vehicle): a 9 m roof sign board at 2.40 m on two painted steel posts with knee braces, carrying a two-row yellow/black checker band and abstract sign blocks with an `Emissive_Sign` lightbox; a 3 m slatted bench under the board; three yellow/black bollards along the front; and a painted yellow bay line.

### Dimensions and footprint (glTF axes, metres)

- **Overall bounds:** X `[-4.500, 4.500]`, Y `[0.000, 2.400]`, Z `[-1.260, 1.250]`; 9.00 wide x 2.40 high x 2.51 deep (nominal 9 x 2.5 m bay; the 0.006-0.008 m proud front graphics give the 2.51 m raw depth).
- **Origin `(0, 0, 0)`:** ground centre of the 9.0 x 2.5 m bay footprint.
- **Sign board / gantry:** X `[-4.50, 4.50]`, Y `[1.55, 2.40]`, Z `[-1.25, -0.91]`; the graphic face is at Z `-0.91` and faces `+Z` (front), 0.91 m behind the origin. Two 0.14 x 0.14 m steel posts at X `±3.90`, Z `-1.08`, Y `0.06-1.55`, on 0.30 x 0.30 x 0.06 m base plates, with a knee brace on each post under the board.
- **Checker band (front):** two rows of 17 squares, each 0.50 x 0.20 m, X `[-4.25, 4.25]`, Y `1.60-2.00`, alternating `Sign_Yellow` / `Sign_Black` with the top-left square yellow.
- **Title band (front):** yellow field X `[-4.25, 4.25]`, Y `2.04-2.30` with `Emissive_Sign` lightbox X `[-2.25, -0.95]`, Y `2.07-2.27`, plus abstract black square icons and copy bars (no lettering). Back face carries a plain yellow band with two dark bars.
- **Bench:** 3.00 m wide, X `[-1.50, 1.50]`; two seat boards Y `0.42-0.46` at Z `[-0.82, -0.34]`; two backrest boards Y `0.58-0.69` and `0.73-0.84` at Z `[-0.815, -0.775]`; three steel frames at X `±1.22` and `0.0`; centre stretcher. Top of backrest Y `0.86`.
- **Bollards (3):** 8-sided, 0.20 m diameter, 0.85 m tall + 0.06 m cone cap (top Y `0.91`), with a 0.212 m black band at Y `0.56-0.70`; centred at `(X, Z) = (-3.80, +1.00)`, `(0.00, +1.00)`, `(+3.80, +1.00)`.
- **Bay line:** painted yellow strip X `[-4.50, 4.50]`, Y `0.000-0.018`, Z `[+1.07, +1.25]`.

### Objects

| Object | Triangles | Imported verts | Materials |
| --- | ---: | ---: | --- |
| `AutoStand_Gantry` | 192 | 384 | `Steel_Paint`, `Metal`, `Sign_Black`, `Sign_Yellow`, `Emissive_Sign` |
| `AutoStand_Bench` | 168 | 336 | `Bench_Wood`, `Metal` |
| `AutoStand_Bollards` | 156 | 312 | `Sign_Yellow`, `Sign_Black` |
| `AutoStand_BayMark` | 12 | 24 | `Sign_Yellow` |
| **Total** | **528** | **672** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Steel_Paint` | `#2E5C61` | 0.45 / 0.55 | - |
| `Metal` | `#46525C` | 0.55 / 0.50 | - |
| `Sign_Black` | `#22272C` | 0.00 / 0.62 | - |
| `Sign_Yellow` | `#F2B824` | 0.00 / 0.58 | - |
| `Bench_Wood` | `#C58B3C` | 0.00 / 0.78 | - |
| `Emissive_Sign` | `#FFE8B0` | 0.00 / 0.45 | `#FFC55A` x 4.0 |

### Suggested collision

- **Recommended (gameplay) pieces:**
  - Gantry posts: two 0.30 x 0.30 m boxes centred at `(X, Z) = (∓3.90, -1.08)`, height 2.40 m (covers post, base plate and board depth). The 9 m board itself is at Y `1.55-2.40` and needs no ground collider.
  - Bench: one box 3.00 x 0.50 m, X `[-1.50, 1.50]`, Z `[-0.86, -0.36]`, height 0.86 m.
  - Bollards: three 0.24 x 0.24 m boxes centred at `(±3.80, +1.00)` and `(0.00, +1.00)`, height 0.91 m.
  - Bay line: no collider (flat 0.018 m paint).
- **Single-box fallback:** 9.0 x 2.5 m footprint, X `[-4.5, 4.5]`, Z `[-1.25, +1.25]`, height 2.40 m. Blocks walking between bench and bollards, so it is only recommended if the whole bay must be solid.

---

## C. Paan cart (`paan_cart.glb`)

Street paan cart: red cabinet with green panels and yellow diamonds on a steel chassis, stainless-style steel counter, steel-framed glass display case with two rows of jars, two more jars, a leaf tray and a steel tin on the open counter, two 10-sided spoked-wheel-style hubs, rear push handle, green/yellow sign board with an `Emissive_Sign` panel and five warm `Emissive_Bulb` bulbs, and an 8-panel red/yellow umbrella canopy on a steel pole.

### Dimensions and footprint (glTF axes, metres)

- **Overall bounds:** X `[-1.100, 1.100]`, Y `[0.000, 2.200]`, Z `[-0.680, 0.680]`; 2.20 wide x 2.20 high x 1.36 deep.
- **Origin `(0, 0, 0)`:** ground centre of the 2.0 x 1.0 m cart body footprint (umbrella overhangs symmetrically to 2.20 m in X and 1.36 m in Z).
- **Cart body:** counter top X `[-1.00, 1.00]`, Z `[-0.50, 0.50]`, Y `0.80-0.86`; red cabinet X `[-0.94, 0.94]`, Z `[-0.45, 0.45]`, Y `0.44-0.80`; chassis X `[-0.86, 0.86]`, Y `0.36-0.44`; axle at Y `0.36`, Z `-0.02`.
- **Wheels (2):** 10-sided, radius 0.36 m (lowest point exactly Y `0.000`), width 0.08 m, tyre outer faces at X `±1.04`, 6-sided steel hubs to X `±1.075`, axle centre `(±1.00, 0.36, -0.02)`.
- **Push handle:** two raked steel tubes from `(±0.70, 0.80, -0.44)` to `(±0.70, 1.04, -0.58)` with a 1.48 m cross grip at Y `1.04`, Z `-0.58`.
- **Glass display case:** X `[-0.90, -0.06]`, Z `[-0.02, +0.46]`, Y `0.86-1.48`; steel base tray, four corner posts, steel top frame with inset `Glass` top, `Glass` back panel, `Glass` mid shelf at Y `1.14-1.156`. Front and right side are open so the jars show; jars: 2 levels x 3 jars, 6-sided, radius 0.065, height 0.15, at X `-0.74`, `-0.48`, `-0.22`, Z `+0.22`, bases at Y `0.90` and `1.156`.
- **Open counter (right side):** two jars at `(0.26, 0.86, -0.10)` and `(0.46, 0.86, -0.10)` (0.16 m tall, radius 0.07), a green leaf tray X `[0.10, 0.62]`, Z `[+0.14, +0.36]` with an amber block, and a steel tin X `[0.66, 0.88]`, Z `[+0.16, +0.36]`, Y `0.86-0.95`.
- **Umbrella:** 8-panel canopy, rim ellipse radius 1.10 m in X and 0.68 m in Z; rim at Y `1.92`, hanging valance skirt Y `1.83-1.92`, apex at `(0, 2.14, -0.04)`, 4-sided steel finial to Y `2.20`. Panels alternate `Cart_Red` / `Cart_Yellow` on top and underside; skirt alternates `Cart_Yellow` / `Cart_Green`. 6-sided steel pole at `(X, Z) = (0, -0.22)`, Y `0.86-2.04`, radius 0.026, with a steel hub at Y `1.96-2.03`.
- **Sign board:** X `[-0.95, 0.95]`, Y `1.50-1.80`, Z `[+0.42, +0.505]`; green frame board, yellow face panel X `[-0.90, 0.90]`, Y `1.535-1.765`, abstract green copy bars, a red diamond emblem and an `Emissive_Sign` light panel X `[0.05, 0.82]`, Y `1.60-1.70` carrying two red bars. Board is carried by two 0.04 x 0.04 m steel posts at X `±0.92` from the counter (Y `0.86-1.50`).
- **Bulbs (5):** at X = `-0.72`, `-0.36`, `0.00`, `+0.36`, `+0.72`, Z `+0.525`, cords from the sign bottom Y `1.50` to `1.425`, 6-sided diamond `Emissive_Bulb` centres at Y `1.40`.

### Objects

| Object | Triangles | Imported verts | Materials |
| --- | ---: | ---: | --- |
| `PaanCart_Body` | 136 | 268 | `Cart_Red`, `Cart_Green`, `Cart_Yellow`, `Steel`, `Steel_Dark` |
| `PaanCart_Wheels` | 104 | 180 | `Tire`, `Steel` |
| `PaanCart_Case` | 144 | 288 | `Steel`, `Glass` |
| `PaanCart_Jars` | 164 | 312 | `Cart_Amber`, `Cart_Green`, `Cart_Red`, `Cart_Yellow`, `Steel` |
| `PaanCart_Umbrella` | 60 | 140 | `Cart_Red`, `Cart_Yellow`, `Cart_Green`, `Steel`, `Steel_Dark` |
| `PaanCart_Sign` | 62 | 124 | `Cart_Green`, `Cart_Yellow`, `Cart_Red`, `Steel`, `Emissive_Sign` |
| `PaanCart_Bulbs` | 100 | 260 | `Steel_Dark`, `Emissive_Bulb` |
| **Total** | **770** | **1,572** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Cart_Red` | `#B8322C` | 0.00 / 0.62 | - |
| `Cart_Green` | `#1F7A4D` | 0.00 / 0.62 | - |
| `Cart_Yellow` | `#F0BE3A` | 0.00 / 0.60 | - |
| `Cart_Amber` | `#D98A1F` | 0.00 / 0.35 | - |
| `Steel` | `#B4BEC6` | 0.65 / 0.32 | - |
| `Steel_Dark` | `#4B5760` | 0.50 / 0.48 | - |
| `Glass` | `#274654` | 0.20 / 0.12 | - |
| `Tire` | `#1F2327` | 0.00 / 0.90 | - |
| `Emissive_Sign` | `#FFE8B2` | 0.00 / 0.45 | `#FFC95E` x 3.2 |
| `Emissive_Bulb` | `#FFD27A` | 0.00 / 0.35 | `#FFB24A` x 8.0 |

### Suggested collision

- **Recommended full box:** 2.20 x 1.36 m footprint, X `[-1.10, 1.10]`, Z `[-0.68, +0.68]`, height 2.20 m (covers the umbrella envelope so the cart cannot be walked through under the canopy edge).
- **Tighter variant (walk under umbrella rim):** cart body box X `[-1.08, 1.08]` (includes wheel hubs), Z `[-0.58, +0.505]` (handle to sign face), height 1.80 m. Umbrella rim/underside is overhead at Y `1.83-2.20`, so no ground collider is needed for it.

---

## D. Hoarding (`hoarding.glb`)

Roadside billboard: 7.0 x 3.5 m panel at Y `4.0-7.5` in a steel box frame with a 0.08 m lip and back stiffener grid, carried on two 8-sided steel posts bolted to concrete footings, with four tilt-up floodlights on the bottom rail and an original abstract geometric public-interest poster (teal sky, saffron sun with an emissive core, tiered tree, hills, leaf motif, clouds, skyline with cream windows, navy footer with abstract copy bars).

### Dimensions and footprint (glTF axes, metres)

- **Overall bounds:** X `[-3.580, 3.580]`, Y `[0.000, 7.580]`, Z `[-0.750, +0.610]`; 7.16 wide x 7.58 high x 1.36 deep.
- **Origin `(0, 0, 0)`:** ground midpoint between the two posts (posts at X `±2.55`, Z `-0.44`).
- **Panel:** 7.00 x 3.50 m, X `[-3.50, 3.50]`, Y `[4.00, 7.50]`, Z `[-0.04, +0.06]` (backing slab 0.10 m thick).
- **Frame:** 0.08 m lip around the panel, outer X `[-3.58, 3.58]`, Y `[3.92, 7.58]`, Z `[-0.26, +0.16]`; 3D box frame 0.42 m deep. Back stiffeners: two vertical ribs at X `±1.40` and two horizontal rails at Y `4.90` and `6.60` between panel back and frame rear.
- **Posts (2):** 8-sided steel, radius 0.15 m (0.30 m across), at X `±2.55`, Z `-0.44`, Y `0.36-7.25`; concrete footings 0.62 x 0.62 x 0.30 m (Z `[-0.75, -0.13]`); 0.42 x 0.42 x 0.06 m base plates at Y `0.30-0.36`; two bolted brackets per post at Y `4.55-4.75` and `6.85-7.05`, spanning Z `[-0.48, -0.22]` into the frame rear.
- **Floodlights (4):** at X = `-2.40`, `-0.80`, `+0.80`, `+2.40`; 0.34 x 0.26 x 0.12 m housings on 0.08 x 0.34 m arms under the bottom rail (arm Y `3.82-3.92`, Z `[+0.10, +0.44]`), tilted 50 degrees up toward the poster, housing centres at `(X, 3.85, +0.48)`. Each has an `Emissive_Lamp` lens quad (0.26 x 0.16 m) on the face pointing up/back at the panel; housings reach Z `+0.6095` and down to Y ~`3.71`.
- **Poster:** sheet quad at Z `+0.068` (recessed 0.09 m behind the frame's front lip), X `[-3.50, 3.50]`, Y `[4.00, 7.50]`, with flat art shapes in four layers up to Z `+0.080`. Composition: cream sheet, sky field Y `4.95-7.50`, navy footer band Y `4.00-4.42`; 10-gon saffron sun (radius 0.62) with emissive 10-gon core (radius 0.36) centred `(-2.05, 6.35)` and two rays; cream cloud bars; green leaf/diamond at `(0.35, 6.85)`; green and teal hills at Y `4.42-5.30`; navy-trunked tiered green/teal tree at X `-0.95`; five-block skyline at X `0.35-3.28`, Y `4.62-6.35` (navy / teal / terracotta) with five cream windows; footer copy bars and a saffron accent block.

### Objects

| Object | Triangles | Imported verts | Materials |
| --- | ---: | ---: | --- |
| `Hoarding_Posts` | 152 | 288 | `Frame_Steel`, `Frame_Steel_Dark`, `Concrete_Footing` |
| `Hoarding_Billboard` | 212 | 424 | `Frame_Steel`, `Frame_Steel_Dark`, `Emissive_Lamp` |
| `Hoarding_Poster` | 75 | 141 | `Poster_Cream`, `Poster_Sky`, `Poster_Navy`, `Poster_Teal`, `Poster_Green`, `Poster_Saffron`, `Poster_Terracotta`, `Emissive_Poster` |
| **Total** | **439** | **853** | |

### Materials

| Material | Base hex | Metallic / Roughness | Emission (hex x strength) |
| --- | --- | --- | --- |
| `Frame_Steel` | `#6A7680` | 0.55 / 0.45 | - |
| `Frame_Steel_Dark` | `#343D44` | 0.50 / 0.50 | - |
| `Concrete_Footing` | `#ADA9A1` | 0.00 / 0.90 | - |
| `Poster_Cream` | `#F3EAD6` | 0.00 / 0.70 | - |
| `Poster_Navy` | `#1E3A55` | 0.00 / 0.62 | - |
| `Poster_Teal` | `#2B7C86` | 0.00 / 0.62 | - |
| `Poster_Green` | `#3F9164` | 0.00 / 0.62 | - |
| `Poster_Saffron` | `#EFA13A` | 0.00 / 0.60 | - |
| `Poster_Terracotta` | `#D27449` | 0.00 / 0.62 | - |
| `Poster_Sky` | `#A9D3D6` | 0.00 / 0.70 | - |
| `Emissive_Poster` | `#FFE08A` | 0.00 / 0.45 | `#FFC24D` x 1.8 |
| `Emissive_Lamp` | `#FFF2CC` | 0.00 / 0.35 | `#FFD27A` x 6.0 |

### Suggested collision

- **Recommended (posts only):** two footing boxes 0.62 x 0.62 m, X `[±2.55 ∓ 0.31]`, Z `[-0.75, -0.13]`, height 0.30 m, plus two post shaft boxes 0.36 x 0.36 m centred at `(X, Z) = (±2.55, -0.44)`, height 7.58 m if full-height collision is wanted.
- **Billboard panel, frame and floodlights:** overhead only — panel/frame occupies Y `3.92-7.58`, Z `[-0.26, +0.16]`; floodlight housings hang to Y ~`3.71` and reach Z `+0.61`. No ground collider is needed; at most add an overhead AABB X `[-3.58, 3.58]`, Y `[3.70, 7.58]`, Z `[-0.26, +0.61]` if the engine supports raised colliders.
- **Single-box fallback (not recommended):** 7.16 x 1.36 m footprint, X `[-3.58, 3.58]`, Z `[-0.75, +0.61]`, height 7.58 m — blocks the walkable space under the panel.

---

## Regeneration

Run from the repository root (`C:\Users\Ayush\desktop\ncrsimulator`) in PowerShell. Each script rebuilds the scene from factory startup, exports its GLB, saves its `.blend` before adding preview helpers, and renders a 960 x 640 Workbench PNG preview. Existing outputs are overwritten; backups are disabled (`save_version = 0`). Run one Blender process at a time (each run needs roughly 150-250 MB RAM). Last line of each run is `BUILD_OK <stem>`; exit code is non-zero on failure.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/street/generate_shopfront_row.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/street/generate_auto_stand.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/street/generate_paan_cart.py

& $blender --background --factory-startup --python-exit-code 1 `
    --python assets/blender/street/generate_hoarding.py
```

The generators resolve all output paths relative to their own location (`street_common.py`), so invoke them at the paths shown above. Export parameters: `export_format='GLB'`, `export_apply=True`, `export_yup=True`, `use_selection=True`, `export_cameras=False`, `export_lights=False`, `export_animations=False`, `export_skins=False`, `export_morph=False`, `export_materials='EXPORT'`, `export_normals=True`, `export_texcoords=False`, `export_tangents=False`, `export_vertex_color='NONE'`, `export_extras=False`, `export_image_format='NONE'`, `check_existing=False`.

## Verification

Re-import each GLB in a fresh headless Blender process. `verify_glb.py` checks the raw GLB header/JSON chunk and a Blender re-import against the recorded expectations (node/object names, raw = imported triangle count, material set, emissive strengths, glTF-axis bounds, identity transforms, no cameras/images/textures/animations/skins, only `KHR_materials_emissive_strength` used, single embedded buffer, sibling `.blend` and 960 x 640 preview PNG present); it prints a JSON summary between `VERIFY_JSON_BEGIN`/`VERIFY_JSON_END`, ends with `VERIFY_OK <stem>` and exits non-zero on any mismatch.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
foreach ($prop in 'shopfront_row', 'auto_stand', 'paan_cart', 'hoarding') {
    & $blender --background --factory-startup --python-exit-code 1 `
        --python assets/blender/street/verify_glb.py `
        -- "assets/exported/street/$prop.glb"
}
```

Recorded fresh-process results for the current files:

| Prop | Raw glTF bounds X / Y / Z | Raw = imported tris | Objects / transforms | `.blend` | Preview PNG |
| --- | --- | ---: | --- | --- | --- |
| `shopfront_row` | X `[-6.0, 6.0]`, Y `[0.0, 4.2]`, Z `[-2.0, 2.0]` | 1,796 | 6 mesh objects, identity | exists, 129,527 bytes | exists, 628,311 bytes, 960 x 640 |
| `auto_stand` | X `[-4.5, 4.5]`, Y `[0.0, 2.4]`, Z `[-1.26, 1.25]` | 528 | 4 mesh objects, identity | exists, 104,651 bytes | exists, 565,928 bytes, 960 x 640 |
| `paan_cart` | X `[-1.1, 1.1]`, Y `[0.0, 2.2]`, Z `[-0.68, 0.68]` | 770 | 7 mesh objects, identity | exists, 111,965 bytes | exists, 602,025 bytes, 960 x 640 |
| `hoarding` | X `[-3.58, 3.58]`, Y `[0.0, 7.58]`, Z `[-0.75, 0.61]` | 439 | 3 mesh objects, identity | exists, 108,798 bytes | exists, 578,818 bytes, 960 x 640 |

Raw GLB checks confirmed for all four: single embedded buffer, zero cameras/images/textures/animations/skins, no transform keys on any raw node, `extensionsUsed = ["KHR_materials_emissive_strength"]`, and `emissiveFactor` + `emissiveStrength` on every `Emissive_*` material (strengths as listed in the per-asset tables).

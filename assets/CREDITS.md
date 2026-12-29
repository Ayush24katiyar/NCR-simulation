# Credits and licences

## 3D asset kits

All 3D models, materials and preview renders in this repository are **original
project assets**. They are generated procedurally in **Blender 5.3.1** by the
committed Python generator scripts in each kit folder, which rebuild the `.blend`
source, the runtime `.glb` and the preview PNG from scratch.

No third-party models, meshes, scans, textures, image maps, HDRI / environment
maps, fonts, decals, logos, brand names or brand styling are used anywhere in
these kits. Materials are solid-colour Principled BSDF shaders defined in the
scripts; sign faces and posters are abstract colour blocks or original geometric
compositions, never readable text or real marks.

There are **19 runtime GLB files** in total, all under `assets/exported/`
(one per asset, grouped by kit). Each kit folder holds the `.blend` sources,
generator scripts, a `README.md` with dimensions, pivots, materials and
regeneration commands, and preview renders.

### Vehicles — 2 GLBs → `assets/exported/vehicles/`

Kit details: [assets/blender/vehicles/README.md](blender/vehicles/README.md)
(previews in `assets/blender/vehicles/previews/`).

| Asset | Runtime `.glb` | Generator script | Notes |
| --- | --- | --- | --- |
| `auto_rickshaw` | `assets/exported/vehicles/auto_rickshaw.glb` | `assets/blender/vehicles/build_auto_rickshaw.py` | Original stylised auto-rickshaw (player vehicle), generic classic Indian three-wheeler layout. No manufacturer or brand markings. |
| `car_hatchback` | `assets/exported/vehicles/car_hatchback.glb` | `assets/blender/vehicles/build_car_hatchback.py` | Original generic compact hatchback (ambient traffic). No manufacturer styling or badges; neutral `Body` paint intended to be tinted in-engine. |

### Props — 3 GLBs → `assets/exported/props/`

Kit details: [assets/blender/props/README.md](blender/props/README.md)
(previews in `assets/blender/props/`).

| Asset | Runtime `.glb` | Generator script | Notes |
| --- | --- | --- | --- |
| `metro_gateway` | `assets/exported/props/metro_gateway.glb` | `assets/blender/props/generate_metro_gateway.py` | Generic elevated-metro entrance (hero prop) with stair flight, canopy and sign pylon; abstract signage blocks. |
| `chai_stall` | `assets/exported/props/chai_stall.glb` | `assets/blender/props/generate_chai_stall.py` | Atta Market tea stall with tarp lean-to, counter, kettle, crates, bench, signboard and bulbs. |
| `streetlight_utility` | `assets/exported/props/streetlight_utility.glb` | `assets/blender/props/generate_streetlight_utility.py` | Paired concrete utility pole and steel streetlight with sagging overhead cables. |

Shared helpers: `assets/blender/props/prop_common.py`; verification:
`assets/blender/props/verify_glb.py`.

### Street-commerce props — 4 GLBs → `assets/exported/street/`

Kit details: [assets/blender/street/README.md](blender/street/README.md)
(previews in `assets/blender/street/`).

| Asset | Runtime `.glb` | Generator script | Notes |
| --- | --- | --- | --- |
| `shopfront_row` | `assets/exported/street/shopfront_row.glb` | `assets/blender/street/generate_shopfront_row.py` | Four-bay high-street shopfront row with shutters, awnings and abstract sign panels. |
| `auto_stand` | `assets/exported/street/auto_stand.glb` | `assets/blender/street/generate_auto_stand.py` | Auto / e-rickshaw stand bay furniture: sign gantry, bench, bollards and painted bay line. |
| `paan_cart` | `assets/exported/street/paan_cart.glb` | `assets/blender/street/generate_paan_cart.py` | Street paan cart with glass display case, jars, bulbs and an umbrella canopy. |
| `hoarding` | `assets/exported/street/hoarding.glb` | `assets/blender/street/generate_hoarding.py` | Roadside hoarding carrying an original abstract geometric poster. |

Shared helpers: `assets/blender/street/street_common.py`; verification:
`assets/blender/street/verify_glb.py`.

### Streetscape and transit props — 6 GLBs → `assets/exported/streetscape/`

Kit details:
[assets/blender/streetscape/README.md](blender/streetscape/README.md)
(previews in `assets/blender/streetscape/`).

| Asset | Runtime `.glb` | Generator script | Notes |
| --- | --- | --- | --- |
| `metro_viaduct_pier` | `assets/exported/streetscape/metro_viaduct_pier.glb` | `assets/blender/streetscape/generate_metro_viaduct_pier.py` | Generic elevated-metro viaduct module (12 m tiling) on a chamfered pier; unbranded blue fascia band. |
| `bus_stop` | `assets/exported/streetscape/bus_stop.glb` | `assets/blender/streetscape/generate_bus_stop.py` | Open-front bus shelter with canopy, back wall, bench and abstract route board. |
| `traffic_signal` | `assets/exported/streetscape/traffic_signal.glb` | `assets/blender/streetscape/generate_traffic_signal.py` | Mast-arm traffic signal with three-aspect head, pedestrian box and abstract street-name plate. |
| `tree_round` | `assets/exported/streetscape/tree_round.glb` | `assets/blender/streetscape/generate_tree_round.py` | Broadleaf street tree with faceted trunk and canopy lobes. |
| `tree_palm` | `assets/exported/streetscape/tree_palm.glb` | `assets/blender/streetscape/generate_tree_palm.py` | Stylised date palm with ringed trunk and folded low-poly fronds. |
| `bench_planter` | `assets/exported/streetscape/bench_planter.glb` | `assets/blender/streetscape/generate_bench_planter.py` | Concrete planter with shrubs and an integrated timber-slat bench. |

Shared helpers: `assets/blender/streetscape/streetscape_common.py`;
verification: `assets/blender/streetscape/verify_streetscape.py`.

### Extra vehicles — 4 GLBs → `assets/exported/vehicles_extra/`

Kit details:
[assets/blender/vehicles_extra/README.md](blender/vehicles_extra/README.md)
(previews in `assets/blender/vehicles_extra/previews/`).

| Asset | Runtime `.glb` | Generator script | Notes |
| --- | --- | --- | --- |
| `e_rickshaw` | `assets/exported/vehicles_extra/e_rickshaw.glb` | `assets/blender/vehicles_extra/build_e_rickshaw.py` | Original electric rickshaw with yellow tub and green canopy. |
| `city_bus` | `assets/exported/vehicles_extra/city_bus.glb` | `assets/blender/vehicles_extra/build_city_bus.py` | Generic city bus with abstract destination strip; no livery, route text, logos or badges. |
| `delivery_scooter` | `assets/exported/vehicles_extra/delivery_scooter.glb` | `assets/blender/vehicles_extra/build_delivery_scooter.py` | Step-through delivery scooter with a plain cargo box. |
| `sedan` | `assets/exported/vehicles_extra/sedan.glb` | `assets/blender/vehicles_extra/build_sedan.py` | Generic compact sedan; neutral tintable paint. |

Shared helpers: `assets/blender/vehicles_extra/kit.py`; verification:
`assets/blender/vehicles_extra/verify_glb.py`.

## Map data

Map data is derived from **OpenStreetMap** via the Overpass API
(`tools/map-pipeline/`).

- © OpenStreetMap contributors. OpenStreetMap data is available under the
  **Open Database License (ODbL) 1.0**
  (<https://opendatacommons.org/licenses/odbl/1-0/>).
- **Attribution and the ODbL notice are required when distributing derived
  data** (the built maps and raw snapshots in this repository, or anything
  produced from them). The built map JSON repeats the attribution and licence in
  its `meta` block.
- Derived data in this repository: built maps in `apps/web/public/maps/`
  (`sector18.json`, `sector15.json`, `sector52.json`, `sector62.json`,
  `sector63.json`, `sector125.json`, and the `world.json` manifest) and raw
  Overpass snapshots in `tools/map-pipeline/data/`.
- Built-in game code and assets are original; only the derived map data carries
  the ODbL obligations described above.

Google Maps / Google Earth were consulted only as **manual visual reference**
while designing the look of the place. No Google data, imagery, geometry, tiles
or other content is included in this repository.

## Code

The project source code is licensed under the Apache License, Version 2.0; see
[`LICENSE`](../LICENSE).

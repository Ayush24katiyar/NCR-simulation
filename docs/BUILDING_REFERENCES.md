# Building reference heights

Curated, audited landmark heights plus the integrated build precedence used by
`tools/map-pipeline/lib/build-map.mjs`. Heights are **derived estimates, not
surveyed as-built measurements**; treat them as visual/massing data.

## Height precedence

Applied to every OSM `building=*` way in this order (first match wins; final
height clamped to **3–350 m**):

1. **Reference override** from `tools/map-pipeline/reference/buildings.json`
   (keyed by OSM id `way/<id>`) → `heightSource: "reference"`. Copies
   `storeys`, `archetype` and `heightConfidence` when present. Wins over OSM
   tags and temporal heights, and **bypasses `polygonOverhangMaxM`** (the
   footprint is kept, the collider is still clipped to bounds, and degenerate
   rings/colliders are still skipped).
2. **OSM `height` tag** (metres, feet converted), accepted from 2–350 m →
   `heightSource: "height"`.
3. **OSM `building:levels`** (1–80 levels × 3.2 m) → `heightSource: "levels"`.
4. **Temporal 2023 p75** from `tools/map-heights/out/temporal-heights-2023.json`
   when `status === "ok"`, `usable === true`, no flags and `p75` is finite in
   3–90 m → `heightSource: "temporal-2023"`, rounded to 0.1 m. Missing,
   flagged or out-of-range records fall through.
5. **Kind fallback**, deterministic hash of the OSM id: commercial 8–14 m,
   residential 9–16 m, education 10–16 m, religious 9–16 m, industrial 6–10 m,
   other 7–12 m → `heightSource: "fallback"`.

Temporal and reference JSON are read once by the build CLI and passed to
`buildMapWithStats(raw, config, { reference, temporal })`; they are not bundled
into the built maps. Rebuilds remain fully offline from the committed raw
snapshots, reference file and temporal lookup.

Temporal height attribution: “Building heights: Google Research Open Buildings
2.5D Temporal Dataset (CC BY 4.0/ODbL)” (arXiv:2310.11622).

## Reference file schema

`tools/map-pipeline/reference/buildings.json` is a JSON object keyed by OSM id
(an array of entries with `id` is also accepted by the loader). Each entry:

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | OSM id, e.g. `way/906721182` |
| `name` | yes | Audited name (raw OSM `tags.name` when present) |
| `slugs` | no | Slug hint list, e.g. `["sector18"]` |
| `heightM` | yes | Positive finite height in metres (clamped 3–350) |
| `storeys` | yes | Storey count (copied to `BuildingDef.storeys`) |
| `archetype` | yes | Massing archetype (copied to `BuildingDef.archetype`) |
| `confidence` | yes | `high` \| `medium` \| `low` (copied to `heightConfidence`) |
| `source` | yes | Reference URL or OSM tag basis |
| `notes` | yes | Caveats / audit notes |

## Applied reference overrides (29)

Every entry below was verified to exist as a `way["building"]` in at least one
of the 20 committed raw snapshots and is applied in the rebuilt maps.

| Name | OSM id | Height (m) | Storeys | Archetype | Confidence | Source |
| --- | --- | ---: | ---: | --- | --- | --- |
| The Great India Place | `way/44819871` | 22 | 4 | mall | medium | https://en.wikipedia.org/wiki/The_Great_India_Place |
| Wave One | `way/906721182` | 179 | 41 | office_tower | medium | https://www.skyscrapercenter.com/building/wave-one-noida/26243 |
| Wave Mall | `way/351047812` | 20 | 4 | mall | medium | OSM building:levels=4 |
| Wave Silver Tower | `way/351047825` | 54 | 15 | office_tower | medium | OSM building:levels=15 |
| Mosaic Hotel | `way/351047808` | 23 | 7 | hotel | low | https://mosaichotels.in |
| Kailash Hospital & Heart Institute | `way/352555201` | 30 | 8 | hospital | low | https://www.kailashhealthcare.com/Kailash-Hospital-Noida |
| Savitri Market | `way/351621708` | 15 | 4 | market | medium | OSM building:levels=4 |
| Chokhani Square | `way/351047778` | 30 | 8 | commercial_block | medium | OSM building:levels=9 |
| Krishna Apra Plaza | `way/351047788` | 30 | 8 | commercial_block | medium | OSM building:levels=9 |
| Vishal Chamber | `way/351047773` | 30 | 8 | commercial_block | medium | OSM building:levels=9 |
| Ocean Complex | `way/351047795` | 30 | 8 | commercial_block | medium | OSM building:levels=8 |
| Ocean Plaza | `way/1417726406` | 30 | 8 | commercial_block | medium | OSM building:levels=8 |
| Fortis Hospital | `way/71656932` | 26 | 6 | hospital | low | https://www.kmdarchitects.com/fortis-noida |
| Block A, Shramdeep Apartments | `way/1320447630` | 29 | 9 | office | high | OSM building:levels=9 |
| Block B, Shramdeep apartments | `way/1320447631` | 29 | 9 | office | high | OSM building:levels=9 |
| Sector 63 large shed | `way/351421093` | 10 | 2 | industrial_shed | low | OSM footprint 7,362 m2 |
| SBE Noida | `way/623443552` | 15 | 4 | office | high | OSM building:levels=4 |
| E-Block (Amity) | `way/351581911` | 21 | 6 | campus_academic_block | medium | https://auup.amity.edu/pdf/Amity-Map.pdf |
| K-Block (Amity) | `way/857355264` | 23 | 6 | campus_academic_block | medium | https://auup.amity.edu/pdf/Amity-Map.pdf |
| I-Block (Amity) | `way/351580690` | 18.5 | 5 | campus_academic_block | medium | https://auup.amity.edu/pdf/Amity-Map.pdf |
| J-Block (Amity) | `way/351580697` | 18.5 | 5 | campus_academic_block | medium | https://auup.amity.edu/pdf/Amity-Map.pdf |
| ISKCON Temple Noida | `way/351566991` | 45 | 7 | temple | medium | https://iskconnoida.org/ |
| Celeste Corona | `way/421790973` | 121 | 35 | residential_tower | high | OSM height=121 / building:levels=35 |
| Celeste Europa | `way/421790977` | 121 | 35 | residential_tower | high | OSM height=121 / building:levels=35 |
| Supernova Spira | `way/351621368` | 300 | 68 | supertall_mixed_use | high | https://en.wikipedia.org/wiki/Supernova_Spira |
| Botanical Garden metro station | `way/1182820256` | 18 | 3 | metro_station | medium | https://en.wikipedia.org/wiki/Botanical_Garden_metro_station |
| Noida Sector 52 metro station | `way/1466516018` | 18 | 2 | metro_station | medium | https://en.wikipedia.org/wiki/Noida_Sector_52_metro_station |
| Noida Sector 51 metro station | `way/1466516038` | 18 | 2 | metro_station | medium | https://en.wikipedia.org/wiki/Noida_Sector_51_metro_station |
| World Trade Tower | `way/369637477` | 128 | 35 | office_tower | medium | https://worldtradetower.in |

### Skipped candidate ids (7)

These audited candidates were **not** included because they are absent from the
20 raw snapshots (or are not building ways there):

| Candidate | OSM id | Reason |
| --- | --- | --- |
| DLF Mall of India | `way/351621425` | Absent from all raw snapshots |
| Radisson Blu MBD Hotel | `way/351047824` | Absent from all raw snapshots |
| Multi-Level Car Parking Sector 18 | `way/906721183` | Absent from all raw snapshots |
| Logix Cyber Park | `way/1360555824` | Absent from all raw snapshots |
| Stellar IT Park | `way/633207309` | Absent from all raw snapshots |
| iThum Tower B | `way/352775397` | Absent from all raw snapshots |
| Lykli Noida / IKEA-anchored mixed-use | `way/1463742383` | Present in `sector52` but has no `building` tag (`name=IKEA (u/c)`), so not a building way |

## Rebuild results (2026-12-29)

All 20 chunks (6 sectors + 14 corridors) were rebuilt offline from the committed
raw snapshots; raw snapshots/configs were not modified. The world manifest has
20 chunks, 5 links and 1 island.

### Height sources across all 20 chunks

| Height source | Buildings |
| --- | ---: |
| `temporal-2023` | 6,311 |
| `fallback` | 418 |
| `levels` | 127 |
| `reference` | 29 |
| `height` | 17 |
| **Total** | **6,902** |

### Height distribution across all 20 chunks

| Height range | Buildings |
| --- | ---: |
| < 10 m | 3,027 |
| 10–<20 m | 3,693 |
| 20–<40 m | 153 |
| 40–<100 m | 22 |
| ≥ 100 m | 7 |

Tallest mapped buildings: Supernova Spira 300 m (reference, on hold),
Wave One 179 m (reference), World Trade Tower 128 m (reference), Celeste
Corona / Europa 121 m (reference), Wave Silver Tower 54 m (reference), ISKCON
Temple Noida 45 m (reference).

### Sector 18 landmark restore

Sector 18 went from 172 to **173 buildings**: The Great India Place
(`way/44819871`) is back because its reference override bypasses
`polygonOverhangMaxM: 30` (its footprint overhangs the north bound by ~64.7 m).
Its footprint is kept, the collider is clipped to bounds, and its POI was
already present. Sector 18 now has 11 reference, 122 temporal-2023, 14 levels
and 26 fallback buildings; payload 79,833 bytes.

## Notes and caveats

- **Kailash Hospital 8 storeys is an estimate** (≥7 storeys confirmed); treat
  the 30 m height as low confidence.
- **Supernova Spira is on hold / incomplete**; 300 m / 68 storeys is the listed
  project height, not an as-built survey.
- **GIP was restored by a curatorial override** rather than an automatic rule;
  it is deliberately kept despite the overhang guard.
- **Heights are derived, not surveyed.** Reference values mix CTBUH/Wikipedia
  listings, operator/architect pages, OSM tags and audits; temporal p75 values
  are 2023 annual estimates (~4 m effective resolution) and saturate near
  100 m, which is why landmark towers use reference overrides.
- `Mosaic Hotel`, `Kailash Hospital & Heart Institute` and `Sector 63 large
  shed` are unnamed in the raw OSM ways; their names come from the curated
  audit. Raw OSM names were kept where present (`iskcon temple`, `Botanical
  Garden`, `Noida Sector 52`, etc.).

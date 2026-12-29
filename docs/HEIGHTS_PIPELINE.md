# Building heights pipeline — Google Open Buildings 2.5D Temporal (2023)

**Status:** extracted by the standalone extractor in `tools/map-heights/` and
**integrated** into `tools/map-pipeline/` on 2026-12-29 (see §8). Sections 1–6 record
the extractor method and results; §7 is the original proposal kept for history.

## 1. Data source, licence and attribution

- **Dataset:** Google Research Open Buildings 2.5D Temporal, `2023-06-30`, S2 level-2
  token `39`, tiles in `EPSG:32643` (UTM zone 43N), 25,000 × 25,000 px at 0.5 m/px
  (effective resolution ~4 m). Bands: `building_fractional_count`,
  `building_height` (metres relative to ground, 0–100 m), `building_presence`.
- **Manifest:** `https://storage.googleapis.com/open-buildings-temporal-data/v1/manifests/39_EPSG_32643_2023_06_30.json`
  (8,312 tile sources; cached as `tools/map-heights/cache/39_EPSG_32643_2023_06_30.json`).
- **Tile URL rule:** concatenate `uriPrefix` and the source URI literally; `uriPrefix`
  is a string prefix, not a directory. `…/v1/geotiffs/3` + `90cc_2023_06_30/tile_….tif`
  → `…/v1/geotiffs/390cc_2023_06_30/tile_….tif`. Inserting `/` gives HTTP 404.
- **Tiles covering the raw snapshots (2):**
  - `https://storage.googleapis.com/open-buildings-temporal-data/v1/geotiffs/390cc_2023_06_30/tile_01tQ-ZTLgco.tif`
    — x 725204..737704, y 3155792..3168292; covers 18 snapshots fully and the southern
    part of Sector 62/63.
  - `https://storage.googleapis.com/open-buildings-temporal-data/v1/geotiffs/390cc_2023_06_30/tile_vTdEVzKK_CU.tif`
    — x 725204..737704, y 3168292..3180792; covers the northern part of Sector 62/63.
    The Sector 63 area is therefore split by the y = 3168292 seam, not by a different
    manifest; 30 building ways with bboxes crossing the seam (29 unique) are sampled
    from both tiles.
- **Licence:** dual **CC BY 4.0 / ODbL 1.0**.
- **Citation:** Google Research, Open Buildings 2.5D Temporal Dataset, arXiv:2310.11622.
- **Required attribution string:** “Building heights: Google Research Open Buildings
  2.5D Temporal Dataset (CC BY 4.0/ODbL)”. It is embedded in
  `source.attribution` and must be surfaced in map credits when integrated.

## 2. Method

### 2.1 Inputs and deduplication

All `*.raw.json` files under `tools/map-pipeline/data/` (20: 6 sectors + 14 corridor
chunks) are read. A building is a `way` element whose tags contain `building`. A raw
occurrence count is 6,911; deduplicating by stable id `way/<id>` gives **6,814 unique
buildings** (97 duplicate occurrences). Duplicate geometry was identical in all cases;
the first snapshot in sorted filename order supplies tags/geometry and slug membership
is unioned (`slugs`). The extractor preserves `name`, `kind` (`building=*`),
`building:levels`, `height`/`building:height` (feet converted) and a WGS84 centroid.

### 2.2 Projection and sampling

1. Footprint rings are projected from `EPSG:4326` to `EPSG:32643` with `pyproj`
   (`always_xy=True`); invalid rings are repaired with `buffer(0)`.
2. The manifest maps each footprint bbox to intersecting tiles. Buildings are grouped
   into block-aligned 4 × 512 px cells (I/O grouping only). Per cell, rasterio reads
   only the union bbox of `building_height` (band 2) and `building_presence` (band 3)
   through `/vsicurl/` (HTTP range reads; no full tile is downloaded). 42 windows and
   380 COG blocks were read for this run across 2 tiles.
3. For each footprint, pixels whose **centre lies inside the polygon**
   (`rasterio.features.geometry_mask`, `all_touched=False`) are the footprint pixels.
   Each tile part is sampled separately, so seam-crossing footprints combine both
   parts.
4. A pixel is **present** when `presence > 0.5`; it is a **valid height** when present
   and `height > 0` (finite; `-99` missing and zero excluded).
5. Statistics over valid heights in metres: `p50`, `p75`, `p90` (linear interpolation,
   `numpy.percentile`), `mean`, `max`; `support = presence pixels / footprint pixels`.
   `presencePx` counts `presence > 0.5`; `validPx` counts valid heights and is the
   effective sample size.

GDAL/rasterio options that worked on Windows: `/vsicurl/` with
`GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR`, `CPL_VSIL_CURL_ALLOWED_EXTENSIONS=.tif`,
HTTP timeout 60 s + retries, `VSI_CACHE=TRUE`, `GDAL_CACHEMAX=512` (rasterio requires
native ints for `GDAL_CACHEMAX` and `VSI_CACHE_SIZE`). `rasterio 1.5.2` wheels bundle
GDAL 3.12.2 with curl support; no system GDAL install is needed.

### 2.3 Flags and usability

Flags are sorted; `status` is `ok` when the list is empty, otherwise `flagged`.

| Flag | Rule | Hard failure? |
| --- | --- | --- |
| `low_support` | `support < 0.25` (footprint px > 0) | clears `usable` |
| `p75_gt_90m` | `p75 > 90 m` — dataset saturation/cap artefact | clears `usable` |
| `levels_mismatch` | `building:levels` present and `abs(p75 − 3.2 × levels) > max(8 m, 0.5 × 3.2 × levels)` | no (review flag) |
| `no_footprint_pixels` | footprint has 0 pixel centres | clears `usable` |
| `no_valid_heights` | `validPx == 0` | clears `usable` |
| `outside_coverage` | footprint intersects no manifest tile | clears `usable` |

`usable = footprintPx > 0 and validPx > 0 and support >= 0.25 and p75 <= 90`.
A `levels_mismatch` is kept usable because OSM levels may be the wrong value; it should
be reviewed before using those tags for precedence.

Rise buckets use each usable building's `p75`: **low** `< 15 m`, **mid** `15–<40 m`,
**high** `>= 40 m`. Distributions in summaries use usable buildings only.

## 3. Output and schema

Generated files (deterministic; JSON keys sorted, no timestamps, UTF-8, one line):

| File | Size | Purpose |
| --- | ---: | --- |
| `tools/map-heights/out/temporal-heights-2023.json` | 1,882,569 B | per-building lookup + summary |
| `tools/map-heights/out/temporal-heights-2023-summary.md` | 4,067 B | overall + per-slug tables |
| `tools/map-heights/out/temporal-heights-2023-summary.csv` | 3,058 B | per-slug machine-readable summary |

Top-level JSON:

- `schema`: `"noida-map-heights/temporal-v1"`; `generatedBy`: script path.
- `source`: dataset, version (`2023_06_30`), S2 token, CRS, manifest URL, attribution,
  citation, licence.
- `method`: thresholds and sampling description (mirrors §2).
- `tiles[]`: accessed tiles with `uri`, `url`, tile-CRS `bounds [minx,miny,maxx,maxy]`,
  `size [px]`, candidate building count.
- `summary{}`: totals, status/flag counts, support pass, buckets, usable p50/p75
  distributions, and `perSlug{}` with the same aggregate fields for each snapshot.
- `buildings{}`: map keyed by `"way/<id>"` (lexicographically sorted).

Per-building record fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | string | `way/<OSM way id>` |
| `slugs` | string[] | raw snapshots containing the building (sorted) |
| `name` | string? | OSM `name`, omitted if absent |
| `kind` | string | OSM `building` tag value (e.g. `yes`, `apartments`, `office`) |
| `osmLevels` | number? | parsed `building:levels`, omitted if absent/invalid |
| `osmHeight` | number? | parsed `height` or `building:height` in metres, omitted if absent |
| `centroid` | [lon,lat]? | WGS84 centroid of the projected footprint (7 dp) |
| `footprintPx` | int | footprint pixels (pixel centres inside polygon) |
| `presencePx` | int | footprint pixels with `presence > 0.5` |
| `validPx` | int | footprint pixels with `presence > 0.5` and `height > 0` |
| `support` | number? | `presencePx / footprintPx`, 4 dp; null if no footprint pixels |
| `p50`, `p75`, `p90`, `mean`, `max` | number? | metres, 2 dp; null if `validPx == 0` |
| `flags` | string[] | sorted flag names from §2.3 |
| `status` | string | `"ok"` or `"flagged"` |
| `usable` | bool | passes support, validity and 90 m p75 gate |

Summary definitions: `ok` = status ok; `flagged` = any flag; `withHeights` =
`validPx > 0`; `supportPass` = `support >= 0.25`; `usable` = usable estimate; bucket
and p50/p75 distributions use usable buildings. Per-slug sums exceed 6,814 because
boundary buildings belong to multiple slugs.

## 4. How to rerun

Python 3.13.3 was used with a local venv (`.venv/` and `cache/` are git-ignored). Direct
dependencies are pinned in `tools/map-heights/requirements.txt`: `rasterio==1.5.2`,
`pyproj==3.8.0`, `shapely==2.2.0`, `numpy==2.6.0`; transitive pins: `affine==3.0.1`,
`attrs==26.1.0`, `certifi==2026.11.20`, `click==8.5.1`, `pyparsing==3.3.4`.

```powershell
cd C:\Users\Ayush\desktop\ncrsimulator
python -m venv tools/map-heights/.venv
tools/map-heights/.venv/Scripts/python.exe -m pip install -r tools/map-heights/requirements.txt

# manifest, CRS, bands and snapshot→tile coverage
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/inspect_manifest.py `
  --raw-dir tools/map-pipeline/data --cache-dir tools/map-heights/cache

# all 20 raw snapshots -> out/temporal-heights-2023.json + summary MD/CSV
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/extract_heights.py `
  --raw-dir tools/map-pipeline/data `
  --out tools/map-heights/out/temporal-heights-2023.json `
  --cache-dir tools/map-heights/cache

# known-sample checks
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/sanity_checks.py `
  --input tools/map-heights/out/temporal-heights-2023.json
```

- First manifest fetch is one ~3 MB GET; later runs hit `cache/`. `--refresh` /
  `--refresh-manifest` re-fetch it. `--quiet` suppresses extractor progress.
- The full run took **340.2 s** (42 windows, 380 blocks, 2 remote tiles) on the first
  pass; result comparisons are independent of timing. A repeat run produced
  byte-identical JSON.
- A sector-only smoke run (e.g. copy just `sector18.raw.json` to a temp dir and pass
  `--raw-dir <dir>`) takes ~23 s and reproduces GIP and Wave One exactly.

## 5. Results

### 5.1 Overall

| Metric | Value |
| --- | ---: |
| Raw snapshots | 20 |
| Raw building occurrences | 6,911 |
| Unique buildings | 6,814 |
| Duplicate occurrences merged | 97 |
| Tiles accessed / raster windows / 512 px blocks | 2 / 42 / 380 |
| Status ok (no flags) | 6,381 (93.6%) |
| Status flagged | 433 (6.4%) |
| With ≥1 valid height pixel | 6,682 |
| Support pass (≥25%) | 6,394 (93.8%) |
| Usable | 6,387 (93.7%) |
| Usable buckets low / mid / high | 5,894 / 469 / 24 |
| Usable p75 distribution (m) | min 2.0, p25 8.5, median 10.0, p75 12.0, p90 14.0, max 82.0, mean 10.6 |

Flag counts (a building may have several): `low_support` 420, `no_valid_heights` 132,
`p75_gt_90m` 8, `levels_mismatch` 7, `no_footprint_pixels` 0, `outside_coverage` 0.
The 8 capped buildings are mostly landmarks/high-rises (Wave One, World Trade Tower,
Nova East, Celeste Corona/Europa, Astralis and two unnamed towers) and must not be
trusted as literal heights.

### 5.2 Sanity checks against the researcher's verified samples

`tools/map-heights/sanity_checks.py` uses tolerance ±1.5 m. **16/16 metric checks pass;
14 are exact.** The only deviation is Fortis Hospital (+1.0 m on both metrics). The
researcher's `way/71656934` exists in `sector62.raw.json` only as a non-building
hospital way (it has no `building` tag and is not sampled); the sampled building
footprint is `way/71656932` (“Fortis Hospital”). The +1.0 m shift is therefore a
footprint mismatch, not a sampling disagreement with the same polygon.

| Sample | OSM id | Expected p50 / p75 (m) | Extracted p50 / p75 (m) | Δ p50 / Δ p75 | Flags / note |
| --- | --- | --- | --- | --- | --- |
| GIP / The Great India Place | `way/44819871` | 22.0 / 28.5 | 22.0 / 28.5 | 0 / 0 | none |
| Wave One | `way/906721182` | 94.0 / 96.5 | 94.0 / 96.5 | 0 / 0 | `levels_mismatch`, `p75_gt_90m`; real ~179 m → override |
| World Trade Tower | `way/369637477` | 96.0 / 97.5 | 96.0 / 97.5 | 0 / 0 | `p75_gt_90m`; capped |
| Fortis Hospital | `way/71656932` | 14.5 / 17.5 | 15.5 / 18.5 | +1.0 / +1.0 | ID `71656934` is a non-building way; footprint ID differs |
| Amity E-Block | `way/351581911` | — / 21.0 | 18.5 / 21.0 | — / 0 | p75 compared (researcher value is p75) |
| Amity K-Block | `way/857355264` | — / 23.5 | 21.5 / 23.5 | — / 0 | none |
| Amity I-Block | `way/351580690` | — / 18.5 | 16.0 / 18.5 | — / 0 | none |
| Amity J-Block | `way/351580697` | — / 18.5 | 17.0 / 18.5 | — / 0 | none |
| HCL Technologies | `way/167171872` | 15.0 / 15.5 | 15.0 / 15.5 | 0 / 0 | none |
| Adobe Systems India | `way/351558253` | 42.0 / 47.5 | 42.0 / 47.5 | 0 / 0 | none |

### 5.3 Per-slug coverage

`Usable` and buckets count unique buildings per slug (usable p75: low <15 m, mid
15–<40 m, high ≥40 m). Full distributions are in the JSON/CSV/Markdown outputs.

| Slug | Buildings | Usable | Support pass | Low / Mid / High | p75 median (m) |
| --- | ---: | ---: | ---: | --- | ---: |
| `corridor-18-125-a` | 107 | 95 | 95 (88.8%) | 94 / 1 / 0 | 9.5 |
| `corridor-18-125-b` | 67 | 51 | 51 (76.1%) | 51 / 0 / 0 | 8.5 |
| `corridor-18-125-c` | 7 | 1 | 1 (14.3%) | 1 / 0 / 0 | 6.5 |
| `corridor-18-125-d` | 52 | 32 | 34 (65.4%) | 29 / 3 / 0 | 8.2 |
| `corridor-18-125-e` | 276 | 241 | 243 (88.0%) | 234 / 7 / 0 | 8.5 |
| `corridor-18-15` | 558 | 495 | 496 (88.9%) | 468 / 27 / 0 | 9.0 |
| `corridor-18-52-f` | 672 | 657 | 657 (97.8%) | 619 / 34 / 4 | 10.5 |
| `corridor-18-62-a` | 483 | 456 | 456 (94.4%) | 448 / 8 / 0 | 9.0 |
| `corridor-18-62-b` | 144 | 137 | 137 (95.1%) | 130 / 4 / 3 | 8.0 |
| `corridor-18-62-c` | 104 | 92 | 92 (88.5%) | 74 / 17 / 1 | 10.0 |
| `corridor-18-62-f` | 100 | 95 | 95 (95.0%) | 66 / 29 / 0 | 12.0 |
| `corridor-18-63-d` | 338 | 327 | 327 (96.7%) | 318 / 9 / 0 | 10.0 |
| `corridor-18-63-e` | 307 | 300 | 300 (97.7%) | 265 / 34 / 1 | 10.5 |
| `corridor-18-63-f` | 79 | 67 | 67 (84.8%) | 56 / 11 / 0 | 11.0 |
| `sector125` | 55 | 50 | 50 (90.9%) | 17 / 28 / 5 | 19.5 |
| `sector15` | 1,175 | 1,069 | 1,069 (91.0%) | 1,041 / 28 / 0 | 10.0 |
| `sector18` | 175 | 145 | 146 (83.4%) | 126 / 16 / 3 | 10.0 |
| `sector52` | 952 | 919 | 920 (96.6%) | 880 / 33 / 6 | 10.0 |
| `sector62` | 418 | 414 | 414 (99.0%) | 299 / 113 / 2 | 12.5 |
| `sector63` | 842 | 831 | 831 (98.7%) | 750 / 81 / 0 | 11.0 |

## 6. Limitations and risks

- **High-rise bias / cap:** 8 buildings exceed the 90 m flag, including Wave One at
  96.5 m p75 vs a real ~179 m. The raster saturates near 100 m; dense high-rise areas
  are under-estimated. Always require reference overrides for audited landmarks.
- **Rise mix bias:** 92.3% of usable records are low-rise (<15 m), 469 mid-rise and only
  24 high-rise; the per-building median p75 is 10.0 m. Check this against independent
  reference audits before letting temporal heights replace current heuristics globally,
  especially for offices, malls and group housing.
- **Support failures are concentrated:** 420 buildings fail the 25% presence-support
  test and 132 have no valid height pixels. Small/sparse footprints (e.g.
  `corridor-18-125-c`: 14.3% support pass, 1 usable of 7) are least reliable.
- **Low-rise noise:** effective resolution is ~4 m, so individual houses/shops can be
  off by ±1–2 m or more; roof shape, tree cover, mixed pixels and footprint/registration
  errors matter. Temporal values are annual 2023, whereas the OSM snapshots are from
  2026: new buildings have no 2023 signal and demolished buildings can still appear.
- **OSM tag conflicts:** 7 `levels_mismatch` cases exist (e.g. Wave One, Wave Mall,
  Ocean Complex, Tower B). `building:levels` can be stale/understated; placing OSM
  levels unconditionally above temporal may preserve bad values.
- **Coverage edge:** Noida sits across two adjacent tiles only at Sector 62/63's
  northern boundary; pixels from both are combined per footprint. Future bbox changes
  must rerun `inspect_manifest.py` to catch any new tile seam or manifest update.
- **Scope:** only OSM `way` buildings from the current raw snapshots are keyed; no
  multipolygon relations or non-building elements are sampled. Band 1
  (`building_fractional_count`) is not used.
- **Attribution/licence:** any map or data product using these heights must carry the
  attribution in §1 and comply with CC BY 4.0/ODbL 1.0 obligations (ODbL share-alike
  applies to derived databases; get a licence review before shipping).

## 7. Proposed next pass — integration (not done yet)

Do this only after the reference audit; none of the files below are modified by this
change.

### 7.1 Resolution order and source labels

Replace the current three-step `buildingHeight()` in
`tools/map-pipeline/lib/build-map.mjs` with:

1. **Reference override** (curated lookup, e.g. `tools/map-pipeline/data/reference-heights.json`,
   keyed by `way/<id>` with optional `name` + centroid guard and a source URL/note) →
   `heightSource: "reference"`. Start with Wave One (`way/906721182` → 179 m) and any
   landmark flagged `p75_gt_90m`; add reference-audited buildings only.
2. **OSM `height`** (plausible range, feet-aware) → keep `heightSource: "height"`.
3. **OSM `building:levels`** (floor × 3.2 m) → keep `heightSource: "levels"`.
4. **Temporal 2023** `p75` if lookup record exists, `usable == true`, `support >= 0.25`
   and `p75 <= 90` → `heightSource: "temporal-2023"` (round to 0.1 m). Use p75, not
   p50, per the proposed policy. Otherwise skip to fallback.
5. **Footprint/landuse heuristic** (buckets below, using `kind`, tags and footprint
   area) → keep `heightSource: "fallback"` (or add `"heuristic"` if UI needs to
   distinguish it).
6. **Kind fallback** (current deterministic hash ranges) → `heightSource: "fallback"`.

Keep lookup failures safe: missing id, flagged record (`low_support`, `no_valid_heights`,
`p75_gt_90m`) or `usable == false` must fall through, never zero/NaN. Treat a
`levels_mismatch` + usable temporal record as a review signal: consider whether temporal
should outrank suspect OSM levels for those 6 usable cases, or force a reference entry.

### 7.2 Proposed heuristic buckets (fallback / reference audit)

Use only when steps 1–4 produce no accepted value; test against reference audits first.

| Building type | Recommended height (m) |
| --- | --- |
| High-street shops | 7–13 |
| Plotted houses | 6.5–10 |
| Group housing | 13–45 |
| Industrial sheds | 6–9 |
| Campus blocks | 14–22 |
| Malls | 20–35 |
| Office / IT | 22–50 |
| Landmarks / towers | explicit reference overrides, never heuristic |

### 7.3 Clamp, types, verifier and tests

- Raise the **40 m clamp** in `buildingHeight()` (currently `clamp(..., 3, 40)`) and
  any verifier bound to a shared limit of **3–300 m** so reference towers (Wave One
  179 m, Supernova Spira 300 m) are not flattened; document the new bound.
- `packages/shared/src/map-types.ts`: extend
  `HeightSource = 'height' | 'levels' | 'temporal-2023' | 'fallback' | 'reference'`.
- `tools/map-pipeline/verify-map.mjs`: add the two new source names to
  `HEIGHT_SOURCES` (and bounds checks) so generated maps pass validation.
- `tests/map.test.ts`: update the allowed `heightSource` expectation; add cases for
  reference > OSM height > levels > temporal usable > fallback, plus fall-through for
  flagged/missing temporal records and clamp checks.
- Add a `temporal-heights` lookup loader to the map pipeline (read the JSON once per
  build; do not fetch at runtime in the browser/sim).

### 7.4 Rebuild and verification runbook (later)

```powershell
# 1. regenerate heights if raw snapshots or reference overrides changed
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/extract_heights.py
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/sanity_checks.py

# 2. rebuild every map from raw snapshots, then the world manifest
Get-ChildItem tools/map-pipeline/sectors -Filter *.json | ForEach-Object {
  node tools/map-pipeline/build-map.mjs $_.BaseName
}
node tools/map-pipeline/build-world.mjs

# 3. verify all maps and run repo checks
Get-ChildItem apps/web/public/maps -Filter *.json | Where-Object { $_.Name -ne 'world.json' } | ForEach-Object {
  node tools/map-pipeline/verify-map.mjs $_.FullName
}
npm test
npm run typecheck
npm run build
```

- Re-fetch raw snapshots (`fetch-map.mjs`) before extracting whenever OSM changed;
  otherwise newly fetched buildings will not have lookup ids and will fall back.
- Update `tools/map-pipeline/README.md` and any generated-map/credits docs to include
  the attribution string from §1 and the new height sources.
- Keep this tool standalone until the reference audit passes; heights then feed the
  map pipeline as a generated lookup, not as a network call during map builds.

## 8. Integrated in pipeline (2026-12-29)

Heights are now applied during offline map builds. `build-map.mjs` loads
`tools/map-heights/out/temporal-heights-2023.json` (read-only, never bundled) and the
curated `tools/map-pipeline/reference/buildings.json` once per chunk and passes both to
`buildMapWithStats(raw, config, { reference, temporal })`.

**Precedence** (first match wins, clamped to 3–350 m):

1. Reference override (`heightSource: "reference"`) — wins over OSM tags and temporal;
   bypasses `polygonOverhangMaxM`, copies optional `storeys`/`archetype`/
   `heightConfidence`.
2. OSM `height` tag (feet converted, 2–350 m) → `heightSource: "height"`.
3. OSM `building:levels` (1–80 × 3.2 m) → `heightSource: "levels"`.
4. Temporal 2023 `p75` when `status === "ok"`, `usable === true`, no flags and
   `p75` in 3–90 m → `heightSource: "temporal-2023"`, rounded to 0.1 m.
5. Deterministic kind fallback: commercial 8–14, residential 9–16, education 10–16,
   religious 9–16, industrial 6–10, other 7–12 m → `heightSource: "fallback"`.

**Rebuild results (20 chunks, 6,902 building entries):** temporal-2023 6,311, fallback
418, levels 127, reference 29, height 17. Height ranges: <10 m 3,027; 10–<20 m 3,693;
20–<40 m 153; 40–<100 m 22; ≥100 m 7. Sector 18 gained The Great India Place back
(172 → 173 buildings) and contains Wave One at 179 m; all 20 maps pass `verify-map.mjs`
and the world manifest has 20 chunks, 5 links and 1 island. Full reference table,
skipped candidates and caveats are in [`BUILDING_REFERENCES.md`](BUILDING_REFERENCES.md).

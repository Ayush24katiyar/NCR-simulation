# map-heights — Open Buildings 2.5D Temporal height extractor

Standalone, reproducible extractor that samples **Google Open Buildings 2.5D Temporal
(2023-06-30)** at each OSM building footprint in the Noida raw snapshots. It writes
per-building height statistics keyed by OSM `way/<id>`, plus slug membership and
summary reports. Since 2026-12-29 the output JSON is consumed as a build-time lookup by
`tools/map-pipeline/build-map.mjs` (precedence: reference override, OSM `height`, OSM
`building:levels`, temporal 2023 p75, kind fallback); see
[`docs/HEIGHTS_PIPELINE.md`](../../docs/HEIGHTS_PIPELINE.md) §8 and
[`docs/BUILDING_REFERENCES.md`](../../docs/BUILDING_REFERENCES.md).

## Setup (Windows PowerShell)

```powershell
cd C:\Users\Ayush\desktop\ncrsimulator
python -m venv tools/map-heights/.venv
tools/map-heights/.venv/Scripts/python.exe -m pip install -r tools/map-heights/requirements.txt
```

`rasterio==1.5.2` ships GDAL with `/vsicurl/` support, so no system GDAL is needed.
`.venv/` and `cache/` are git-ignored.

## Run

From the repo root:

```powershell
# 1. Inspect the manifest and verify which tiles cover each raw snapshot bbox
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/inspect_manifest.py `
  --raw-dir tools/map-pipeline/data --cache-dir tools/map-heights/cache

# 2. Extract every unique building across all 20 raw snapshots
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/extract_heights.py `
  --raw-dir tools/map-pipeline/data `
  --out tools/map-heights/out/temporal-heights-2023.json `
  --cache-dir tools/map-heights/cache

# 3. Compare known landmarks against the researcher's verified samples
tools/map-heights/.venv/Scripts/python.exe tools/map-heights/sanity_checks.py `
  --input tools/map-heights/out/temporal-heights-2023.json
```

The scripts resolve default paths relative to this folder, so they also work from any
working directory when invoked by absolute/relative script path. The full extraction
took about **5 min 40 s** on the first run (42 window reads, 380 COG blocks, two remote
tiles). The manifest and window outputs are deterministic; stop timing is printed but
never written into the JSON.

### Options

- `inspect_manifest.py`: `--manifest-url`, `--raw-dir`, `--cache-dir`, `--refresh`, `--json`.
- `extract_heights.py`: `--raw-dir`, `--out`, `--manifest-url`, `--cache-dir`,
  `--refresh-manifest`, `--cell-blocks` (default 4, I/O grouping only), `--quiet`.
- `sanity_checks.py`: `--input`, `--tolerance` (default 1.5 m).

## What it does

1. Reads `*.raw.json` under `tools/map-pipeline/data/`; buildings are `way` elements
   with a `building` tag. Duplicates across snapshots are merged by `way/<id>` and
   slug membership is unioned.
2. Fetches/caches the S2 token 39 manifest (`39_EPSG_32643_2023_06_30.json`) and
   selects every intersecting 12.5 km COG tile. Noida needs two tiles: `tile_01tQ-ZTLgco.tif`
   (most of the city) and `tile_vTdEVzKK_CU.tif` (north edge; Sector 62/63 footprints
   crossing the y=3168292 tile seam).
3. Projects each footprint to `EPSG:32643` with `pyproj`, groups buildings into
   block-aligned windows, and reads `building_height` + `building_presence` over
   `/vsicurl/` with rasterio (HTTP range reads; no tile downloads). Each footprint is
   rasterized at pixel centres inside its bbox subwindow.
4. Computes `p50/p75/p90/mean/max` from footprint pixels with `presence > 0.5` and
   `height > 0` (metres above ground). `support = pixels(presence > 0.5) / footprint
   pixels`.
5. Writes deterministic, key-sorted JSON plus Markdown and CSV summaries.

See [`docs/HEIGHTS_PIPELINE.md`](../../docs/HEIGHTS_PIPELINE.md) for the exact flag
rules, JSON schema, results, sanity table and limitations.

## Files

```
tools/map-heights/
  inspect_manifest.py       manifest/tile coverage report
  extract_heights.py        main extractor
  sanity_checks.py          known-sample comparison
  map_heights/
    manifest.py             manifest parsing, gs:// -> https URL resolution, tile index
    raw.py                  raw snapshot loader, tag/number parsing
    sampling.py             /vsicurl/ windowed sampling + flag rules
    summary.py              deterministic aggregate MD/CSV summary
  requirements.txt          pinned Python dependencies
  out/
    temporal-heights-2023.json
    temporal-heights-2023-summary.md
    temporal-heights-2023-summary.csv
  cache/                    git-ignored manifest cache
```

## Data source and attribution

- **Dataset**: Google Open Buildings 2.5D Temporal, 2023-06-30 (S2 token 39), 0.5 m
  rasters (effective ~4 m), bands `building_fractional_count`, `building_height`,
  `building_presence`; 0–100 m height relative to ground.
- **License**: dual CC BY 4.0 / ODbL 1.0.
- **Citation**: arXiv:2310.11622.
- **Attribution**: “Building heights: Google Research Open Buildings 2.5D Temporal
  Dataset (CC BY 4.0/ODbL)”.

Manifest URL:
`https://storage.googleapis.com/open-buildings-temporal-data/v1/manifests/39_EPSG_32643_2023_06_30.json`.
Tile URL construction is a literal concatenation of the manifest `uriPrefix` with each
source URI (the prefix ends in `3` and the URI starts with `90cc_...`, forming `390cc_...`).

## Quick results (all 20 snapshots)

- 6,814 unique buildings from 6,911 occurrences (97 duplicate occurrences merged).
- 6,381 ok (93.6%), 433 flagged (6.4%), 6,387 usable (93.7%).
- Support pass (≥25%): 6,394 (93.8%).
- 2 remote tiles, 42 windows, 380 COG blocks; output JSON 1,882,569 bytes.
- Sanity checks: 16/16 metric checks pass at ±1.5 m; 14 of 16 are exact. Fortis
  Hospital differs by +1.0 m on both p50 and p75: the sampled footprint is
  `way/71656932`, while the researcher's `way/71656934` is a non-building hospital
  way (no `building` tag) in the raw snapshot.

#!/usr/bin/env python3
"""Extract per-building heights from Google Open Buildings 2.5D Temporal (2023)."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from map_heights.manifest import (
    DEFAULT_DATE,
    DEFAULT_S2_TOKEN,
    Manifest,
    default_manifest_url,
    load_manifest_json,
)
from map_heights.raw import load_raw_buildings
from map_heights.sampling import (
    DEFAULT_CELL_BLOCKS,
    FLOOR_HEIGHT_M,
    LEVELS_ABS_TOL_M,
    LEVELS_REL_TOL,
    MAX_P75_M,
    MIN_SUPPORT,
    PRESENCE_THRESHOLD,
    sample_buildings,
)
from map_heights.summary import (
    MID_MAX_M,
    LOW_MAX_M,
    build_summary,
    write_summary_csv,
    write_summary_markdown,
)

TOOL_DIR = Path(__file__).resolve().parent
DEFAULT_RAW_DIR = TOOL_DIR.parent / "map-pipeline" / "data"
DEFAULT_OUT = TOOL_DIR / "out" / "temporal-heights-2023.json"
DEFAULT_CACHE_DIR = TOOL_DIR / "cache"

SCHEMA = "noida-map-heights/temporal-v1"
ATTRIBUTION = (
    "Building heights: Google Research Open Buildings 2.5D Temporal Dataset "
    "(CC BY 4.0/ODbL)"
)
CITATION = "arXiv:2310.11622"
LICENSE = "CC BY 4.0 / ODbL 1.0 (dual)"


def build_document(
    records: list[dict],
    manifest: Manifest,
    manifest_url: str,
    sampling_meta: dict,
    summary: dict,
) -> dict:
    method = {
        "footprintPixels": "rasterio.features.geometry_mask, all_touched=false (pixel centres inside polygon)",
        "presenceThreshold": PRESENCE_THRESHOLD,
        "validHeight": "presence > 0.5 and finite height > 0 (metres above ground)",
        "presenceSupport": "pixels with presence > 0.5 divided by footprint pixels",
        "minSupport": MIN_SUPPORT,
        "p75CapM": MAX_P75_M,
        "levelsMismatch": (
            f"abs(p75 - {FLOOR_HEIGHT_M} * building:levels) > "
            f"max({LEVELS_ABS_TOL_M}, {LEVELS_REL_TOL} * {FLOOR_HEIGHT_M} * building:levels)"
        ),
        "percentiles": "numpy.percentile linear interpolation over valid footprint pixels",
        "usable": "valid heights, support >= 0.25 and p75 <= 90 m"
        " (levels_mismatch does not clear usable)",
        "buckets": {
            "basis": "usable p75 per building, metres",
            "low": f"< {LOW_MAX_M}",
            "mid": f">= {LOW_MAX_M} and < {MID_MAX_M}",
            "high": f">= {MID_MAX_M}",
        },
    }
    return {
        "schema": SCHEMA,
        "generatedBy": "tools/map-heights/extract_heights.py",
        "source": {
            "dataset": "Google Open Buildings 2.5D Temporal",
            "version": DEFAULT_DATE,
            "s2Token": DEFAULT_S2_TOKEN,
            "crs": manifest.crs,
            "manifestUrl": manifest_url,
            "attribution": ATTRIBUTION,
            "citation": CITATION,
            "license": LICENSE,
        },
        "method": method,
        "tiles": sampling_meta["tiles"],
        "summary": summary,
        "buildings": {record["id"]: record for record in records},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--manifest-url", default=default_manifest_url())
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--refresh-manifest", action="store_true")
    parser.add_argument(
        "--cell-blocks",
        type=int,
        default=DEFAULT_CELL_BLOCKS,
        help="COG blocks per spatial grouping cell (affects I/O windows only)",
    )
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    if args.cell_blocks < 1:
        parser.error("--cell-blocks must be >= 1")

    started = time.perf_counter()
    raw = load_raw_buildings(args.raw_dir)
    manifest_json, from_cache, cache_path = load_manifest_json(
        args.manifest_url, args.cache_dir, refresh=args.refresh_manifest
    )
    manifest = Manifest(manifest_json, args.manifest_url)
    if not args.quiet:
        print(f"Manifest cached: {cache_path} ({'hit' if from_cache else 'fetched'})")
        print(
            f"Loaded {len(raw.buildings)} unique buildings from {len(raw.snapshots)} "
            f"snapshots ({raw.raw_occurrences} occurrences)"
        )

    records, sampling_meta = sample_buildings(
        raw.buildings,
        manifest,
        cell_blocks=args.cell_blocks,
        progress=None if args.quiet else print,
    )
    raw_meta = {
        "rawSnapshots": len(raw.snapshots),
        "rawBuildingOccurrences": raw.raw_occurrences,
        "uniqueBuildings": len(raw.buildings),
    }
    summary = build_summary(records, raw_meta, sampling_meta)
    document = build_document(
        records=records,
        manifest=manifest,
        manifest_url=args.manifest_url,
        sampling_meta=sampling_meta,
        summary=summary,
    )

    out_path = args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = (
        json.dumps(
            document,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    )
    out_path.write_text(text, encoding="utf-8", newline="\n")
    md_path = out_path.with_name(out_path.stem + "-summary.md")
    csv_path = out_path.with_name(out_path.stem + "-summary.csv")
    write_summary_markdown(summary, md_path)
    write_summary_csv(summary, csv_path)

    elapsed = time.perf_counter() - started
    if not args.quiet:
        total = summary["buildings"]
        print(
            f"Result: {total} buildings, ok={summary['ok']} flagged={summary['flagged']} "
            f"usable={summary['usable']} supportPass={summary['supportPass']} "
            f"({summary['supportPassPct']}%)"
        )
        print(f"Flags: {summary['flags']}")
        print(f"Tiles={summary['tilesAccessed']} windows={summary['windowsRead']} blocks={summary['blocksInWindows']}")
        print(f"Wrote {out_path} ({len(text.encode('utf-8'))} bytes)")
        print(f"Wrote {md_path}")
        print(f"Wrote {csv_path}")
        print(f"Elapsed: {elapsed:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

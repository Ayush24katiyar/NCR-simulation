#!/usr/bin/env python3
"""Inspect the Open Buildings Temporal manifest and map raw snapshots to tiles."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pyproj import Transformer

from map_heights.manifest import (
    Manifest,
    default_manifest_url,
    load_manifest_json,
    unique_tiles,
)
from map_heights.raw import load_raw_snapshots

TOOL_DIR = Path(__file__).resolve().parent
DEFAULT_RAW_DIR = TOOL_DIR.parent / "map-pipeline" / "data"
DEFAULT_CACHE_DIR = TOOL_DIR / "cache"


def _project_bbox(bbox: dict[str, float], transformer: Transformer) -> tuple[float, float, float, float]:
    corners = [
        (bbox["west"], bbox["south"]),
        (bbox["east"], bbox["south"]),
        (bbox["east"], bbox["north"]),
        (bbox["west"], bbox["north"]),
    ]
    xs, ys = transformer.transform([p[0] for p in corners], [p[1] for p in corners])
    return min(xs), min(ys), max(xs), max(ys)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-url", default=default_manifest_url())
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--refresh", action="store_true", help="ignore cached manifest")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()

    manifest_json, from_cache, cache_path = load_manifest_json(
        args.manifest_url, args.cache_dir, refresh=args.refresh
    )
    manifest = Manifest(manifest_json, args.manifest_url)
    snapshots = load_raw_snapshots(args.raw_dir)
    transformer = Transformer.from_crs("EPSG:4326", manifest.crs, always_xy=True)

    snapshot_rows = []
    matched_tiles = []
    for snapshot in snapshots:
        minx, miny, maxx, maxy = _project_bbox(snapshot.bbox, transformer)
        tiles = manifest.tiles_covering_bounds(minx, miny, maxx, maxy)
        matched_tiles.extend(tiles)
        snapshot_rows.append(
            {
                "slug": snapshot.slug,
                "bboxWgs84": snapshot.bbox,
                "bboxTileCrs": [round(minx, 2), round(miny, 2), round(maxx, 2), round(maxy, 2)],
                "tiles": [tile.name for tile in tiles],
            }
        )
    relevant = unique_tiles(matched_tiles)

    tile_sizes = sorted({(tile.width, tile.height) for tile in manifest.tiles})
    pixel_widths = sorted({tile.pixel_width for tile in manifest.tiles})
    pixel_heights = sorted({tile.pixel_height for tile in manifest.tiles})
    payload = {
        "manifestUrl": manifest.url,
        "crs": manifest.crs,
        "dataType": manifest.data_type,
        "bands": manifest.band_order,
        "missingValues": manifest.missing_values,
        "uriPrefix": manifest.uri_prefix,
        "tilesetCount": 1,
        "tileCount": len(manifest.tiles),
        "tileSizesPx": [list(size) for size in tile_sizes],
        "pixelSizesM": pixel_widths if pixel_widths == pixel_heights else {
            "x": pixel_widths,
            "y": pixel_heights,
        },
        "startTime": manifest.start_time,
        "endTime": manifest.end_time,
        "rawSnapshots": snapshot_rows,
        "relevantTiles": [
            {
                "uri": tile.uri,
                "url": tile.url,
                "bounds": [tile.x0, tile.y0, tile.x1, tile.y1],
                "size": [tile.width, tile.height],
            }
            for tile in relevant
        ],
    }

    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0

    print(f"Manifest: {manifest.url}")
    print(f"Cache: {cache_path} ({'hit' if from_cache else 'fetched'})")
    print(f"S2 token: {manifest.properties.get('s2cell_token')} | CRS: {manifest.crs} | dataType: {manifest.data_type}")
    print(f"Imagery: {manifest.start_time} .. {manifest.end_time}")
    print(
        "Bands (1-based rasterio): "
        + ", ".join(f"{name}={index}" for name, index in sorted(manifest.band_order.items()))
    )
    print(f"Missing values: {manifest.missing_values}")
    print(f"Tiles: {len(manifest.tiles)}")
    print(f"Tile size: {tile_sizes} px at {pixel_widths} x {pixel_heights} m/px")
    print(f"uriPrefix: {manifest.uri_prefix}")
    example = manifest.tiles[0]
    print("URI resolution (literal prefix + source uri, no inserted slash):")
    print(f"  {manifest.uri_prefix} + {example.uri}")
    print(f"  -> {example.url}")

    print(f"\nRaw snapshots ({len(snapshots)}) -> manifest tiles:")
    for row, snapshot in zip(snapshot_rows, snapshots):
        bbox = snapshot.bbox
        text = ", ".join(row["tiles"])
        print(
            f"  {row['slug']:<20} bbox=({bbox['south']:.4f},{bbox['west']:.4f},"
            f"{bbox['north']:.4f},{bbox['east']:.4f})  tiles: {text}"
        )

    print(f"\nRelevant tiles for all raw snapshot bboxes: {len(relevant)}")
    for tile in relevant:
        count = sum(1 for row in snapshot_rows if tile.name in row["tiles"])
        print(f"  {tile.uri}")
        print(f"    url:    {tile.url}")
        print(
            f"    bounds: x={tile.x0:.0f}..{tile.x1:.0f} y={tile.y0:.0f}..{tile.y1:.0f} "
            f"({tile.width}x{tile.height} px, {tile.pixel_width} m/px, snapshots bbox={count})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

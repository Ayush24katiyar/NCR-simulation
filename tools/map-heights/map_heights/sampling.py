"""Windowed rasterio sampling of Google Open Buildings Temporal heights."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.crs import CRS
from rasterio.errors import RasterioIOError
from rasterio.features import geometry_mask
from rasterio.windows import Window, transform as window_transform
from shapely.geometry import Polygon, mapping
from shapely.geometry.base import BaseGeometry

from .manifest import Manifest, Tile
from .raw import Building

PRESENCE_THRESHOLD = 0.5
MIN_SUPPORT = 0.25
MAX_P75_M = 90.0
FLOOR_HEIGHT_M = 3.2
LEVELS_ABS_TOL_M = 8.0
LEVELS_REL_TOL = 0.5
DEFAULT_CELL_BLOCKS = 4

GDAL_ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_TIMEOUT": "60",
    "GDAL_HTTP_CONNECTTIMEOUT": "15",
    "GDAL_HTTP_MAX_RETRY": "3",
    "GDAL_HTTP_RETRY_DELAY": "2",
    "GDAL_HTTP_USERAGENT": "noida-map-heights/0.1 (offline Noida map research)",
    "VSI_CACHE": "TRUE",
    # rasterio's config wrapper requires native ints for these two options.
    "VSI_CACHE_SIZE": 134217728,
    "GDAL_CACHEMAX": 512,
}


@dataclass
class Accumulator:
    footprint_px: int = 0
    presence_px: int = 0
    height_chunks: list[np.ndarray] = field(default_factory=list)


@dataclass(frozen=True)
class ProjectedBuilding:
    building: Building
    geometry: BaseGeometry
    bounds: tuple[float, float, float, float]


def _clean_polygon(ring: list[tuple[float, float]], transformer: Transformer) -> BaseGeometry | None:
    if len(ring) < 3:
        return None
    lons = np.asarray([point[0] for point in ring], dtype=np.float64)
    lats = np.asarray([point[1] for point in ring], dtype=np.float64)
    try:
        xs, ys = transformer.transform(lons, lats)
        polygon = Polygon(zip(xs.tolist(), ys.tolist()))
    except Exception:
        return None
    if not polygon.is_valid:
        polygon = polygon.buffer(0)
    if polygon.is_empty or polygon.area <= 0:
        return None
    if polygon.geom_type not in ("Polygon", "MultiPolygon"):
        return None
    return polygon


def _finalise_record(
    building: Building,
    acc: Accumulator,
    centroid: list[float] | None,
    in_coverage: bool,
) -> dict:
    footprint_px = acc.footprint_px
    presence_px = acc.presence_px
    valid_px = sum(len(chunk) for chunk in acc.height_chunks)
    support = round(presence_px / footprint_px, 4) if footprint_px > 0 else None

    p50 = p75 = p90 = mean = maximum = None
    if valid_px > 0:
        heights = np.concatenate(acc.height_chunks).astype(np.float64, copy=False)
        q50, q75, q90 = np.percentile(heights, [50.0, 75.0, 90.0])
        p50 = round(float(q50), 2)
        p75 = round(float(q75), 2)
        p90 = round(float(q90), 2)
        mean = round(float(heights.mean()), 2)
        maximum = round(float(heights.max()), 2)

    flags: list[str] = []
    if not in_coverage:
        flags.append("outside_coverage")
    if footprint_px == 0:
        flags.append("no_footprint_pixels")
    if support is not None and support < MIN_SUPPORT:
        flags.append("low_support")
    if valid_px == 0:
        flags.append("no_valid_heights")
    if p75 is not None:
        if p75 > MAX_P75_M:
            flags.append("p75_gt_90m")
        if building.osm_levels is not None:
            expected = float(building.osm_levels) * FLOOR_HEIGHT_M
            tolerance = max(LEVELS_ABS_TOL_M, LEVELS_REL_TOL * expected)
            if expected > 0 and abs(p75 - expected) > tolerance:
                flags.append("levels_mismatch")
    flags.sort()

    usable = bool(
        footprint_px > 0
        and valid_px > 0
        and support is not None
        and support >= MIN_SUPPORT
        and p75 is not None
        and p75 <= MAX_P75_M
    )

    record: dict = {
        "id": building.id,
        "kind": building.kind,
        "slugs": list(building.slugs),
        "footprintPx": footprint_px,
        "presencePx": presence_px,
        "validPx": valid_px,
        "support": support,
        "p50": p50,
        "p75": p75,
        "p90": p90,
        "mean": mean,
        "max": maximum,
        "flags": flags,
        "status": "ok" if not flags else "flagged",
        "usable": usable,
    }
    if building.name:
        record["name"] = building.name
    if building.osm_levels is not None:
        record["osmLevels"] = building.osm_levels
    if building.osm_height is not None:
        record["osmHeight"] = building.osm_height
    if centroid is not None:
        record["centroid"] = centroid
    return record


def _read_bands(ds: rasterio.DatasetReader, band_indices: list[int], window: Window) -> np.ndarray:
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            return ds.read(band_indices, window=window)
        except RasterioIOError as exc:  # transient /vsicurl failure
            last_error = exc
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
    assert last_error is not None
    raise last_error


def _clipped_pixel_bbox(
    bounds: tuple[float, float, float, float],
    tile: Tile,
) -> tuple[int, int, int, int] | None:
    """Return (col0, row0, col1, row1), end-exclusive, clipped to the tile."""
    minx, miny, maxx, maxy = bounds
    col0 = max(0, math.floor((minx - tile.x0) / tile.pixel_width))
    col1 = min(tile.width, math.ceil((maxx - tile.x0) / tile.pixel_width))
    row0 = max(0, math.floor((tile.y1 - maxy) / tile.pixel_height))
    row1 = min(tile.height, math.ceil((tile.y1 - miny) / tile.pixel_height))
    if col0 >= col1 or row0 >= row1:
        return None
    return (col0, row0, col1, row1)


def _validate_raster(ds: rasterio.DatasetReader, tile: Tile, manifest: Manifest) -> None:
    expected_crs = CRS.from_user_input(manifest.crs)
    if ds.crs != expected_crs:
        raise ValueError(f"{tile.url}: CRS {ds.crs} != manifest CRS {manifest.crs}")
    if ds.width != tile.width or ds.height != tile.height:
        raise ValueError(
            f"{tile.url}: size {ds.width}x{ds.height} != manifest {tile.width}x{tile.height}"
        )
    transform = ds.transform
    expected = (tile.pixel_width, -tile.pixel_height, tile.x0, tile.y1)
    actual = (transform.a, transform.e, transform.c, transform.f)
    if (
        transform.b != 0
        or transform.d != 0
        or any(abs(a - e) > 1e-6 for a, e in zip(actual, expected))
    ):
        raise ValueError(f"{tile.url}: transform {transform} does not match manifest")
    needed = max(manifest.band_indices.values())
    if ds.count < needed:
        raise ValueError(f"{tile.url}: only {ds.count} bands, need {needed}")


def sample_buildings(
    buildings: list[Building],
    manifest: Manifest,
    cell_blocks: int = DEFAULT_CELL_BLOCKS,
    progress: Callable[[str], None] | None = None,
) -> tuple[list[dict], dict]:
    """Sample every building footprint against the manifest's COG tiles.

    Returns records sorted by numeric OSM way id and sampling metadata.
    """
    to_tile = Transformer.from_crs("EPSG:4326", manifest.crs, always_xy=True)
    to_wgs84 = Transformer.from_crs(manifest.crs, "EPSG:4326", always_xy=True)
    accumulators = {building.id: Accumulator() for building in buildings}
    centroids: dict[str, list[float] | None] = {}
    tile_buildings: dict[str, list[ProjectedBuilding]] = {}
    covered_ids: set[str] = set()

    for building in buildings:
        ring = building.ring_lonlat
        fallback_centroid = None
        if ring:
            fallback_centroid = [
                round(float(np.mean([p[0] for p in ring])), 7),
                round(float(np.mean([p[1] for p in ring])), 7),
            ]
        centroids[building.id] = fallback_centroid
        geometry = _clean_polygon(ring, to_tile)
        if geometry is None:
            continue
        center = geometry.centroid
        lon, lat = to_wgs84.transform(center.x, center.y)
        centroids[building.id] = [round(float(lon), 7), round(float(lat), 7)]
        bounds = tuple(float(value) for value in geometry.bounds)
        projected = ProjectedBuilding(building=building, geometry=geometry, bounds=bounds)
        for tile in manifest.tiles_covering_bounds(*bounds):
            tile_buildings.setdefault(tile.url, []).append(projected)
            covered_ids.add(building.id)

    height_band = manifest.band_indices["building_height"]
    presence_band = manifest.band_indices["building_presence"]
    windows_read = 0
    block_keys: set[tuple[str, int, int]] = set()
    tiles_meta: list[dict] = []

    with rasterio.Env(**GDAL_ENV):
        for tile in manifest.tiles:
            refs = tile_buildings.get(tile.url)
            if not refs:
                continue
            tile_windows = 0
            tile_blocks_before = len(block_keys)
            with rasterio.open("/vsicurl/" + tile.url) as ds:
                _validate_raster(ds, tile, manifest)
                block_rows, block_cols = ds.block_shapes[0]
                cell_cols = cell_blocks * block_cols
                cell_rows = cell_blocks * block_rows

                groups: dict[tuple[int, int], list[ProjectedBuilding]] = {}
                for ref in refs:
                    center = ref.geometry.centroid
                    px = (center.x - tile.x0) / tile.pixel_width
                    py = (tile.y1 - center.y) / tile.pixel_height
                    key = (math.floor(py / cell_rows), math.floor(px / cell_cols))
                    groups.setdefault(key, []).append(ref)

                for key in sorted(groups):
                    items = []
                    for ref in groups[key]:
                        bbox_px = _clipped_pixel_bbox(ref.bounds, tile)
                        if bbox_px is not None:
                            items.append((ref, bbox_px))
                    if not items:
                        continue
                    min_col = min(item[1][0] for item in items)
                    max_col = max(item[1][2] for item in items)
                    min_row = min(item[1][1] for item in items)
                    max_row = max(item[1][3] for item in items)
                    col0 = (min_col // block_cols) * block_cols
                    row0 = (min_row // block_rows) * block_rows
                    col1 = min(ds.width, ((max_col + block_cols - 1) // block_cols) * block_cols)
                    row1 = min(ds.height, ((max_row + block_rows - 1) // block_rows) * block_rows)
                    window = Window(col0, row0, col1 - col0, row1 - row0)

                    for br in range(row0 // block_rows, (row1 - 1) // block_rows + 1):
                        for bc in range(col0 // block_cols, (col1 - 1) // block_cols + 1):
                            block_keys.add((tile.url, br, bc))

                    bands = _read_bands(ds, [height_band, presence_band], window)
                    height_array = bands[0]
                    presence_array = bands[1]
                    windows_read += 1
                    tile_windows += 1

                    for ref, (b_col0, b_row0, b_col1, b_row1) in items:
                        local_row0 = b_row0 - row0
                        local_row1 = b_row1 - row0
                        local_col0 = b_col0 - col0
                        local_col1 = b_col1 - col0
                        subwindow = Window(b_col0, b_row0, b_col1 - b_col0, b_row1 - b_row0)
                        subtransform = window_transform(subwindow, ds.transform)
                        inside = geometry_mask(
                            [mapping(ref.geometry)],
                            out_shape=(local_row1 - local_row0, local_col1 - local_col0),
                            transform=subtransform,
                            invert=True,
                            all_touched=False,
                        )
                        if not inside.any():
                            continue
                        height_patch = height_array[
                            local_row0:local_row1, local_col0:local_col1
                        ]
                        presence_patch = presence_array[
                            local_row0:local_row1, local_col0:local_col1
                        ]
                        present = inside & (presence_patch > PRESENCE_THRESHOLD)
                        valid = present & np.isfinite(height_patch) & (height_patch > 0.0)
                        acc = accumulators[ref.building.id]
                        acc.footprint_px += int(inside.sum())
                        acc.presence_px += int(present.sum())
                        if valid.any():
                            acc.height_chunks.append(
                                height_patch[valid].astype(np.float64, copy=True)
                            )
            tiles_meta.append(
                {
                    "uri": tile.uri,
                    "url": tile.url,
                    "bounds": [tile.x0, tile.y0, tile.x1, tile.y1],
                    "size": [tile.width, tile.height],
                    "buildings": len(refs),
                }
            )
            if progress is not None:
                tile_blocks = len(block_keys) - tile_blocks_before
                progress(
                    f"tile {tile.name}: {len(refs)} buildings, "
                    f"{tile_windows} windows, {tile_blocks} blocks"
                )

    records = [
        _finalise_record(
            building=building,
            acc=accumulators[building.id],
            centroid=centroids.get(building.id),
            in_coverage=building.id in covered_ids,
        )
        for building in buildings
    ]
    meta = {
        "tilesAccessed": len(tiles_meta),
        "windowsRead": windows_read,
        "blocksInWindows": len(block_keys),
        "tiles": tiles_meta,
    }
    return records, meta

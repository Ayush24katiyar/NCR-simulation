"""Fetch, cache and parse Open Buildings Temporal manifests and resolve tile URLs."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

GCS_PUBLIC_BASE = "https://storage.googleapis.com/"
USER_AGENT = "noida-map-heights/0.1 (offline Noida map research)"
DEFAULT_S2_TOKEN = "39"
DEFAULT_CRS = "EPSG:32643"
DEFAULT_DATE = "2023_06_30"
REQUIRED_BANDS = ("building_height", "building_presence")


def default_manifest_url(
    s2_token: str = DEFAULT_S2_TOKEN,
    crs: str = DEFAULT_CRS,
    date: str = DEFAULT_DATE,
) -> str:
    return (
        "https://storage.googleapis.com/open-buildings-temporal-data/v1/manifests/"
        f"{s2_token}_{crs.replace(':', '_')}_{date}.json"
    )


def load_manifest_json(
    url: str | None = None,
    cache_dir: str | Path | None = None,
    refresh: bool = False,
    timeout: float = 60.0,
) -> tuple[dict[str, Any], bool, Path | None]:
    """Return (manifest JSON, came_from_cache, cache_path)."""
    url = url or default_manifest_url()
    cache_path: Path | None = None
    if cache_dir is not None:
        cache_path = Path(cache_dir) / url.rsplit("/", 1)[-1]
        if cache_path.exists() and not refresh:
            with cache_path.open("r", encoding="utf-8") as fh:
                return json.load(fh), True, cache_path

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
    data = json.loads(raw)

    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = cache_path.with_suffix(cache_path.suffix + ".tmp")
        tmp_path.write_bytes(raw)
        tmp_path.replace(cache_path)
    return data, False, cache_path


@dataclass(frozen=True)
class Tile:
    uri: str
    url: str
    x0: float
    y0: float
    x1: float
    y1: float
    width: int
    height: int
    pixel_width: float
    pixel_height: float

    @property
    def name(self) -> str:
        return self.uri.rsplit("/", 1)[-1]

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        return (self.x0, self.y0, self.x1, self.y1)

    def overlaps(self, minx: float, miny: float, maxx: float, maxy: float) -> bool:
        return minx < self.x1 and maxx > self.x0 and miny < self.y1 and maxy > self.y0


class Manifest:
    """Axis-aligned tile index for one temporal manifest tileset."""

    def __init__(self, raw: dict[str, Any], url: str | None = None):
        self.raw = raw
        self.url = url
        tilesets = raw.get("tilesets") or []
        if len(tilesets) != 1:
            raise ValueError(f"expected exactly one tileset, got {len(tilesets)}")
        tileset = tilesets[0]
        self.crs = tileset.get("crs")
        if not self.crs:
            raise ValueError("manifest tileset has no CRS")
        self.data_type = tileset.get("dataType")
        if self.data_type not in (None, "FLOAT"):
            raise ValueError(f"unsupported manifest dataType: {self.data_type!r}")

        bands = {band["id"]: band for band in raw.get("bands", [])}
        self.band_indices: dict[str, int] = {}
        missing_values: set[float] = {-99.0}
        for band_id in REQUIRED_BANDS:
            if band_id not in bands:
                raise ValueError(f"manifest is missing required band {band_id!r}")
            # tilesetBandIndex is zero-based; rasterio bands are one-based.
            band = bands[band_id]
            index = band.get("tilesetBandIndex", 0)
            if int(index) != index or index < 0:
                raise ValueError(f"invalid tilesetBandIndex for {band_id!r}: {index!r}")
            self.band_indices[band_id] = int(index) + 1
            missing = (band.get("missingData") or {}).get("values") or []
            missing_values.update(float(value) for value in missing)
        self.missing_values = sorted(missing_values)
        self.band_order = {
            band["id"]: int(band.get("tilesetBandIndex", 0)) + 1
            for band in raw.get("bands", [])
        }

        self.uri_prefix = raw.get("uriPrefix", "")
        if not self.uri_prefix.startswith("gs://"):
            raise ValueError(f"unsupported uriPrefix: {self.uri_prefix!r}")

        tiles: list[Tile] = []
        for source in tileset.get("sources", []):
            uris = source.get("uris") or []
            if len(uris) != 1:
                raise ValueError(f"expected one URI per tile source, got {uris!r}")
            affine = source["affineTransform"]
            dims = source["dimensions"]
            if set(affine) - {"scaleX", "translateX", "scaleY", "translateY"}:
                raise ValueError(f"unsupported rotated/skewed tile transform: {affine!r}")
            pixel_width = float(affine["scaleX"])
            pixel_height = float(affine["scaleY"])
            if pixel_width <= 0 or pixel_height >= 0:
                raise ValueError(f"unexpected tile scale: {affine!r}")
            x0 = float(affine["translateX"])
            y1 = float(affine["translateY"])
            width = int(dims["width"])
            height = int(dims["height"])
            x1 = x0 + pixel_width * width
            y0 = y1 + pixel_height * height
            uri = uris[0]
            tile = Tile(
                uri=uri,
                url=self.resolve_uri(uri),
                x0=x0,
                y0=y0,
                x1=x1,
                y1=y1,
                width=width,
                height=height,
                pixel_width=pixel_width,
                pixel_height=-pixel_height,
            )
            tiles.append(tile)
        if not tiles:
            raise ValueError("manifest has no tile sources")
        self.tiles = sorted(tiles, key=lambda tile: (tile.x0, -tile.y1, tile.uri))

    def resolve_uri(self, uri: str) -> str:
        """Build the public HTTPS URL for a manifest source URI.

        The manifest's ``uriPrefix`` is a *string* prefix, not a directory:
        ``gs://.../v1/geotiffs/3`` + ``90cc_2023_06_30/tile_...tif`` resolves to
        ``.../v1/geotiffs/390cc_2023_06_30/tile_...tif``. Inserting a slash
        between the two produces a 404.
        """
        gs_uri = self.uri_prefix + uri
        return GCS_PUBLIC_BASE + gs_uri[len("gs://") :]

    def tiles_covering_bounds(
        self, minx: float, miny: float, maxx: float, maxy: float
    ) -> list[Tile]:
        return [tile for tile in self.tiles if tile.overlaps(minx, miny, maxx, maxy)]

    @property
    def properties(self) -> dict[str, Any]:
        return self.raw.get("properties") or {}

    @property
    def start_time(self) -> str | None:
        return self.raw.get("startTime")

    @property
    def end_time(self) -> str | None:
        return self.raw.get("endTime")


def unique_tiles(tiles: Iterable[Tile]) -> list[Tile]:
    seen: dict[str, Tile] = {}
    for tile in tiles:
        seen.setdefault(tile.url, tile)
    return sorted(seen.values(), key=lambda tile: (tile.x0, -tile.y1, tile.uri))

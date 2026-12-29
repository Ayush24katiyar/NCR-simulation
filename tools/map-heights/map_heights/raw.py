"""Load building footprints and metadata from raw Overpass snapshots."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

RAW_SUFFIX = ".raw.json"
_NUMERIC_RE = re.compile(r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*(.*?)\s*$")


@dataclass(frozen=True)
class RawSnapshot:
    slug: str
    path: Path
    bbox: dict[str, float]


@dataclass
class Building:
    id: str
    osm_id: int
    slugs: list[str]
    tags: dict[str, Any]
    ring_lonlat: list[tuple[float, float]]
    name: str | None
    kind: str
    osm_levels: float | int | None
    osm_height: float | int | None


@dataclass
class RawDataset:
    buildings: list[Building]
    snapshots: list[RawSnapshot]
    raw_occurrences: int


def _normalise_number(value: float) -> float | int:
    if math.isfinite(value) and value.is_integer():
        return int(value)
    return round(value, 4)


def parse_levels(raw: Any) -> float | int | None:
    if raw is None:
        return None
    match = _NUMERIC_RE.match(str(raw))
    if not match or match.group(2):
        return None
    value = float(match.group(1))
    if not math.isfinite(value) or value <= 0:
        return None
    return _normalise_number(value)


def parse_height(raw: Any) -> float | int | None:
    if raw is None:
        return None
    match = _NUMERIC_RE.match(str(raw))
    if not match:
        return None
    value = float(match.group(1))
    unit = match.group(2).lower().replace(" ", "")
    if unit in ("ft", "feet", "foot", "'"):
        value *= 0.3048
    elif unit not in ("", "m", "meter", "metre", "meters", "metres"):
        return None
    if not math.isfinite(value) or value <= 0:
        return None
    return _normalise_number(value)


def load_raw_snapshots(raw_dir: str | Path) -> list[RawSnapshot]:
    raw_dir = Path(raw_dir)
    snapshots: list[RawSnapshot] = []
    for path in sorted(raw_dir.glob(f"*{RAW_SUFFIX}")):
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        bbox = data.get("bbox") or {}
        snapshots.append(
            RawSnapshot(
                slug=path.name[: -len(RAW_SUFFIX)],
                path=path,
                bbox={key: float(bbox[key]) for key in ("south", "west", "north", "east")},
            )
        )
    if not snapshots:
        raise FileNotFoundError(f"no *{RAW_SUFFIX} snapshots in {raw_dir}")
    return snapshots


def load_raw_buildings(raw_dir: str | Path) -> RawDataset:
    snapshots = load_raw_snapshots(raw_dir)
    buildings: dict[str, Building] = {}
    slug_sets: dict[str, set[str]] = {}
    raw_occurrences = 0

    for snapshot in snapshots:
        with snapshot.path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        elements = (data.get("osm") or {}).get("elements") or []
        for element in elements:
            if element.get("type") != "way":
                continue
            tags = element.get("tags") or {}
            if "building" not in tags:
                continue
            raw_occurrences += 1
            osm_id = int(element["id"])
            building_id = f"way/{osm_id}"
            slug_sets.setdefault(building_id, set()).add(snapshot.slug)
            if building_id in buildings:
                # Cross-chunk duplicates: keep the first snapshot's geometry and
                # tags (files are sorted) and only merge slug membership.
                continue
            ring = [
                (float(point["lon"]), float(point["lat"]))
                for point in (element.get("geometry") or [])
                if "lon" in point and "lat" in point
            ]
            name = tags.get("name")
            name = str(name).strip() if name is not None and str(name).strip() else None
            buildings[building_id] = Building(
                id=building_id,
                osm_id=osm_id,
                slugs=[],
                tags=dict(tags),
                ring_lonlat=ring,
                name=name,
                kind=str(tags.get("building", "yes")),
                osm_levels=parse_levels(tags.get("building:levels")),
                osm_height=parse_height(tags.get("height", tags.get("building:height"))),
            )

    for building_id, building in buildings.items():
        building.slugs = sorted(slug_sets[building_id])
    ordered = sorted(buildings.values(), key=lambda building: building.osm_id)
    return RawDataset(buildings=ordered, snapshots=snapshots, raw_occurrences=raw_occurrences)

"""Deterministic summary aggregation for temporal height records."""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from .sampling import MIN_SUPPORT

FLAG_ORDER = [
    "levels_mismatch",
    "low_support",
    "no_footprint_pixels",
    "no_valid_heights",
    "outside_coverage",
    "p75_gt_90m",
]

LOW_MAX_M = 15.0
MID_MAX_M = 40.0


def _round(value: float | None, digits: int = 2) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    return round(float(value), digits)


def _distribution(values: Iterable[float]) -> dict[str, Any]:
    data = sorted(float(value) for value in values)
    if not data:
        return {
            "n": 0,
            "min": None,
            "p25": None,
            "median": None,
            "p75": None,
            "p90": None,
            "max": None,
            "mean": None,
        }
    count = len(data)
    p25, median, p75, p90 = (
        float(v) for v in np.percentile(data, [25.0, 50.0, 75.0, 90.0])
    )
    return {
        "n": count,
        "min": _round(data[0]),
        "p25": _round(p25),
        "median": _round(median),
        "p75": _round(p75),
        "p90": _round(p90),
        "max": _round(data[-1]),
        "mean": _round(sum(data) / count),
    }


def _aggregate(records: list[dict]) -> dict[str, Any]:
    total = len(records)
    flag_counts = {flag: 0 for flag in FLAG_ORDER}
    for record in records:
        for flag in record["flags"]:
            flag_counts[flag] = flag_counts.get(flag, 0) + 1

    support_pass = sum(
        1
        for record in records
        if record["support"] is not None and record["support"] >= MIN_SUPPORT
    )
    usable_records = [record for record in records if record["usable"]]
    low = mid = high = 0
    for record in usable_records:
        p75 = record["p75"]
        if p75 < LOW_MAX_M:
            low += 1
        elif p75 < MID_MAX_M:
            mid += 1
        else:
            high += 1

    return {
        "buildings": total,
        "ok": sum(1 for record in records if record["status"] == "ok"),
        "flagged": sum(1 for record in records if record["status"] == "flagged"),
        "usable": len(usable_records),
        "withHeights": sum(1 for record in records if record["validPx"] > 0),
        "supportPass": support_pass,
        "supportPassPct": _round(100.0 * support_pass / total, 1) if total else 0.0,
        "lowRise": low,
        "midRise": mid,
        "highRise": high,
        "flags": {flag: flag_counts.get(flag, 0) for flag in sorted(flag_counts)},
        "p50": _distribution(record["p50"] for record in usable_records),
        "p75": _distribution(record["p75"] for record in usable_records),
    }


def build_summary(
    records: list[dict],
    raw_meta: dict[str, int],
    sampling_meta: dict[str, Any],
) -> dict[str, Any]:
    per_slug: dict[str, list[dict]] = {}
    for record in records:
        for slug in record["slugs"]:
            per_slug.setdefault(slug, []).append(record)

    aggregate = _aggregate(records)
    unique = raw_meta["uniqueBuildings"]
    summary: dict[str, Any] = {
        "rawSnapshots": raw_meta["rawSnapshots"],
        "rawBuildingOccurrences": raw_meta["rawBuildingOccurrences"],
        "uniqueBuildings": unique,
        "dedupedOccurrences": raw_meta["rawBuildingOccurrences"] - unique,
        "tilesAccessed": sampling_meta["tilesAccessed"],
        "windowsRead": sampling_meta["windowsRead"],
        "blocksInWindows": sampling_meta["blocksInWindows"],
    }
    summary.update(aggregate)
    summary["buckets"] = {
        "lowRise": aggregate["lowRise"],
        "midRise": aggregate["midRise"],
        "highRise": aggregate["highRise"],
    }
    summary["perSlug"] = {
        slug: _aggregate(sorted(slug_records, key=lambda r: int(r["id"].split("/")[1])))
        for slug, slug_records in sorted(per_slug.items())
    }
    return summary


def _fmt(value: Any, digits: int = 1) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def write_summary_markdown(summary: dict[str, Any], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = summary["flags"]
    lines = [
        "# Temporal building heights 2023 — summary",
        "",
        "Derived by `tools/map-heights/extract_heights.py` from Google Open Buildings "
        "2.5D Temporal (2023-06-30, S2 token 39, EPSG:32643).",
        "All counts are unique OSM `way/<id>` buildings; per-slug counts sum above the "
        "unique total because buildings on chunk boundaries are members of several slugs.",
        "",
        "## Overall",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Raw snapshots | {summary['rawSnapshots']} |",
        f"| Raw building occurrences | {summary['rawBuildingOccurrences']} |",
        f"| Unique buildings | {summary['uniqueBuildings']} |",
        f"| Duplicate occurrences deduped | {summary['dedupedOccurrences']} |",
        f"| Tiles accessed | {summary['tilesAccessed']} |",
        f"| Raster windows read | {summary['windowsRead']} |",
        f"| 512 px blocks in read windows | {summary['blocksInWindows']} |",
        f"| Status ok (no flags) | {summary['ok']} ({_fmt(100.0 * summary['ok'] / summary['buildings'])}%) |",
        f"| Status flagged | {summary['flagged']} ({_fmt(100.0 * summary['flagged'] / summary['buildings'])}%) |",
        f"| With ≥1 valid height pixel | {summary['withHeights']} |",
        f"| Support pass (≥25% presence) | {summary['supportPass']} ({_fmt(summary['supportPassPct'])}%) |",
        f"| Usable estimate | {summary['usable']} ({_fmt(100.0 * summary['usable'] / summary['buildings'])}%) |",
        f"| Usable buckets (p75): low <15 m / mid 15–<40 m / high ≥40 m | "
        f"{summary['lowRise']} / {summary['midRise']} / {summary['highRise']} |",
        "",
        "### Usable building-height distribution (metres, p75 per building)",
        "",
        "| n | min | p25 | median | p75 | p90 | max | mean |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        "| {n} | {min} | {p25} | {median} | {p75} | {p90} | {max} | {mean} |".format(
            **{key: _fmt(value) for key, value in summary["p75"].items()}
        ),
        "",
        "### Usable building-height distribution (metres, p50 per building)",
        "",
        "| n | min | p25 | median | p75 | p90 | max | mean |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        "| {n} | {min} | {p25} | {median} | {p75} | {p90} | {max} | {mean} |".format(
            **{key: _fmt(value) for key, value in summary["p50"].items()}
        ),
        "",
        "### Flag counts (a building can carry several flags)",
        "",
        "| Flag | Buildings |",
        "| --- | ---: |",
    ]
    for flag in FLAG_ORDER:
        lines.append(f"| `{flag}` | {flags.get(flag, 0)} |")
    lines += [
        "",
        "Flag rules: `low_support` = presence>0.5 on <25% of footprint pixels; "
        "`p75_gt_90m` = p75 > 90 m (dataset saturation artefact); "
        "`levels_mismatch` = |p75 − 3.2 × building:levels| > max(8 m, 0.5 × 3.2 × levels); "
        "`no_footprint_pixels`, `no_valid_heights`, `outside_coverage` are hard failures. "
        "`usable` = valid heights, support ≥25% and p75 ≤ 90 m (levels mismatch does not "
        "affect usability). Buckets and distributions use usable records only.",
        "",
        "## Per slug",
        "",
        "| Slug | Buildings | Ok | Flagged | Usable | Support pass | Low | Mid | High | p50 median | p75 median | p75 p90 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for slug, agg in summary["perSlug"].items():
        lines.append(
            f"| `{slug}` | {agg['buildings']} | {agg['ok']} | {agg['flagged']} | "
            f"{agg['usable']} | {agg['supportPass']} ({_fmt(agg['supportPassPct'])}%) | "
            f"{agg['lowRise']} | {agg['midRise']} | {agg['highRise']} | "
            f"{_fmt(agg['p50']['median'])} | {_fmt(agg['p75']['median'])} | "
            f"{_fmt(agg['p75']['p90'])} |"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def write_summary_csv(summary: dict[str, Any], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "slug",
        "buildings",
        "ok",
        "flagged",
        "usable",
        "withHeights",
        "supportPass",
        "supportPassPct",
        "lowRise",
        "midRise",
        "highRise",
        *[f"flag_{flag}" for flag in FLAG_ORDER],
    ]
    for prefix in ("p50", "p75"):
        columns += [f"{prefix}_{stat}" for stat in ("n", "min", "p25", "median", "p75", "p90", "max", "mean")]

    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(columns)
        for slug, agg in summary["perSlug"].items():
            row: list[Any] = [
                slug,
                agg["buildings"],
                agg["ok"],
                agg["flagged"],
                agg["usable"],
                agg["withHeights"],
                agg["supportPass"],
                agg["supportPassPct"],
                agg["lowRise"],
                agg["midRise"],
                agg["highRise"],
            ]
            row += [agg["flags"].get(flag, 0) for flag in FLAG_ORDER]
            for prefix in ("p50", "p75"):
                row += [agg[prefix][stat] for stat in ("n", "min", "p25", "median", "p75", "p90", "max", "mean")]
            writer.writerow(row)


__all__ = [
    "FLAG_ORDER",
    "build_summary",
    "write_summary_markdown",
    "write_summary_csv",
]

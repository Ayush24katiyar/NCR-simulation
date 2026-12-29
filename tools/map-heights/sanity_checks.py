#!/usr/bin/env python3
"""Compare extracted heights with the researcher's verified sanity samples."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = TOOL_DIR / "out" / "temporal-heights-2023.json"

# Researcher values, metres. Amity values are p75s; all other pairs are p50/p75.
EXPECTED = [
    ("GIP / The Great India Place", "way/44819871", {"p50": 22.0, "p75": 28.5}, ""),
    ("Wave One", "way/906721182", {"p50": 94.0, "p75": 96.5}, ""),
    ("World Trade Tower", "way/369637477", {"p50": 96.0, "p75": 97.5}, ""),
    (
        "Fortis Hospital",
        "way/71656932",
        {"p50": 14.5, "p75": 17.5},
        "researcher ID way/71656934 is a non-building hospital way (no building tag);"
        " the sampled footprint is way/71656932",
    ),
    ("Amity E-Block", "way/351581911", {"p75": 21.0}, ""),
    ("Amity K-Block", "way/857355264", {"p75": 23.5}, ""),
    ("Amity I-Block", "way/351580690", {"p75": 18.5}, ""),
    ("Amity J-Block", "way/351580697", {"p75": 18.5}, ""),
    ("HCL Technologies", "way/167171872", {"p50": 15.0, "p75": 15.5}, ""),
    ("Adobe Systems India", "way/351558253", {"p50": 42.0, "p75": 47.5}, ""),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--tolerance", type=float, default=1.5, help="metres")
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    buildings = data["buildings"]

    failures = 0
    notes = []
    print(f"Tolerance: +/-{args.tolerance:.2f} m")
    print(f"{'Sample':<28} {'ID':<16} {'Metric':<5} {'Exp':>6} {'Act':>7} {'Delta':>7}  Status")
    print("-" * 83)
    for label, building_id, expected, note in EXPECTED:
        record = buildings.get(building_id)
        if record is None:
            print(f"{label:<28} {building_id:<16} {'-':<5} {'-':>6} {'-':>7} {'-':>7}  MISSING")
            failures += 1
            continue
        for metric, expected_value in expected.items():
            actual = record.get(metric)
            if actual is None:
                status = "FAIL"
                actual_text = "null"
                delta_text = "-"
                failures += 1
            else:
                delta = actual - expected_value
                status = "ok" if abs(delta) <= args.tolerance + 1e-9 else "FAIL"
                actual_text = f"{actual:.2f}"
                delta_text = f"{delta:+.2f}"
                if status != "ok":
                    failures += 1
            print(
                f"{label:<28} {building_id:<16} {metric:<5} {expected_value:>6.2f} "
                f"{actual_text:>7} {delta_text:>7}  {status}"
            )
        if note:
            notes.append(f"- {label} ({building_id}): {note}")
        print(
            f"{'':28} {'':16} {'flags':<5} {'':>6} {'':>7} {'':>7}  "
            f"{','.join(record['flags']) or 'none'}"
        )
        if note:
            print(f"{'':28} note: {note}")
    if notes:
        print("\nNotes:")
        for note in notes:
            print(note)
    print(f"\nResult: {'PASS' if failures == 0 else 'FAIL'} ({failures} failing checks)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

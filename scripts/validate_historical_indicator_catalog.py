#!/usr/bin/env python3
"""Check the public historical indicator proposal catalog's basic invariants."""

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/historical-indicator-catalog.csv"
LIVE = ROOT / "config/indicators.json"
VALID_ROLES = {"leading", "outcome", "contextual"}


def main() -> int:
    with CATALOG.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    live_ids = {item["id"] for item in json.loads(LIVE.read_text(encoding="utf-8"))["indicators"]}
    ids = [row["indicator_id_candidate"] for row in rows]
    existing = [row for row in rows if row["indicator_id_candidate"] in live_ids]
    roles = Counter(row["signal_role"] for row in rows)
    errors = []
    if len(ids) != len(set(ids)):
        errors.append("candidate indicator IDs must be unique")
    if len(existing) != 26:
        errors.append(f"expected 26 live IDs, found {len(existing)}")
    if len(rows) != 60:
        errors.append(f"expected 60 catalog rows, found {len(rows)}")
    if any(row["signal_role"] not in VALID_ROLES for row in rows):
        errors.append("signal_role contains a value outside the existing enum")
    if any(not row.get("legacy_candidate_id") for row in rows):
        errors.append("every row must preserve its legacy candidate ID")
    summary = {
        "valid": not errors,
        "rows": len(rows),
        "existing_live_ids": len(existing),
        "new_candidates": len(rows) - len(existing),
        "signal_roles": dict(roles),
        "errors": errors,
    }
    print(json.dumps(summary, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

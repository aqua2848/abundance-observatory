"""Validate monthly snapshot JSON against its contract."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def main() -> int:
    if len(sys.argv) != 3:
        print(
            "usage: python -m pipeline.snapshot_check <schema.json> <snapshots.json>",
            file=sys.stderr,
        )
        return 2
    schema_path, data_path = map(Path, sys.argv[1:])
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    data_paths = sorted(data_path.glob("*.json")) if data_path.is_dir() else [data_path]
    if not data_paths:
        print(f"No snapshot files found: {data_path}", file=sys.stderr)
        return 1
    errors = []
    record_count = 0
    for snapshot_path in data_paths:
        data = json.loads(snapshot_path.read_text(encoding="utf-8"))
        records = data if isinstance(data, list) else [data]
        record_count += len(records)
        errors.extend(
            (snapshot_path, error)
            for record in records
            for error in validator.iter_errors(record)
        )
    if errors:
        for snapshot_path, error in errors:
            print(f"{snapshot_path}{error.json_path}: {error.message}", file=sys.stderr)
        return 1
    print(f"JSON Schema validated {record_count} snapshot record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

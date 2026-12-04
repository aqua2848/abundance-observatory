"""Validate observation JSON files against the checked-in JSON Schema."""

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def main() -> int:
    if len(sys.argv) != 3:
        print(
            "usage: python -m pipeline.schema_check <schema.json> <observations.json>",
            file=sys.stderr,
        )
        return 2
    schema_path, data_path = map(Path, sys.argv[1:])
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    data = json.loads(data_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    records = data if isinstance(data, list) else [data]
    errors = [error for record in records for error in validator.iter_errors(record)]
    if errors:
        for error in errors:
            print(f"{error.json_path}: {error.message}", file=sys.stderr)
        return 1
    print(f"JSON Schema validated {len(records)} observation record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

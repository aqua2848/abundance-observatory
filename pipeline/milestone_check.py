"""Validate milestone records and provenance against the JSON Schema."""

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def main() -> int:
    if len(sys.argv) != 3:
        print(
            "usage: python -m pipeline.milestone_check <schema.json> <records.json>",
            file=sys.stderr,
        )
        return 2
    schema_path, data_path = map(Path, sys.argv[1:])
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    records = json.loads(data_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [error for error in validator.iter_errors(records)]
    ids = [record.get("milestone_id") for record in records] if isinstance(records, list) else []
    if len(ids) != len(set(ids)):
        print("milestone_id values must be unique", file=sys.stderr)
        return 1
    if errors:
        for error in errors:
            print(f"{error.json_path}: {error.message}", file=sys.stderr)
        return 1
    by_id = set(ids)
    for record in records:
        relation = record["record_relation"]
        related_id = relation["milestone_id"]
        if related_id and related_id not in by_id:
            print(
                f"{record['milestone_id']}: related milestone {related_id} is missing",
                file=sys.stderr,
            )
            return 1
        if related_id == record["milestone_id"]:
            print(f"{record['milestone_id']}: a record cannot relate to itself", file=sys.stderr)
            return 1
    print(f"Validated {len(records)} milestone record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

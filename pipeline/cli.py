"""Small validation CLI used by CI and local checks."""

import json
import sys
from pathlib import Path

from pydantic import ValidationError

from pipeline.models import Observation


def validate_file(path: Path) -> int:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        records = payload if isinstance(payload, list) else [payload]
        for record in records:
            Observation.model_validate(record)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        print(f"Invalid observation data: {exc}", file=sys.stderr)
        return 1
    print(f"Validated {len(records)} observation record(s)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m pipeline.cli <observations.json>")
    raise SystemExit(validate_file(Path(sys.argv[1])))

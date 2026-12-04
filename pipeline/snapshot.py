"""Build append-only monthly scoring snapshots with explicit unavailability reasons."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from pipeline.scoring import latest_observation, observation_is_fresh, score_axis

AXES = ("technical", "economic", "social")
REGIONS = ("WLD", "JP", "US", "EU", "CN")


def _canonical_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _observation_id(record: dict[str, Any]) -> str:
    if record.get("observation_id"):
        return str(record["observation_id"])
    return ":".join(
        (
            str(record["indicator_id"]),
            str(record["region"]),
            str(record["observation_period"]),
            f"r{record.get('revision', 1)}",
        )
    )


def build_snapshot(
    observations: list[dict[str, Any]],
    indicator_catalog: dict[str, Any],
    scoring_config: dict[str, Any],
    month: str,
    calculated_at: datetime | None = None,
) -> dict[str, Any]:
    """Create one region-complete snapshot; missing score inputs remain unavailable."""
    if len(month) != 7 or month[4] != "-" or not month[:4].isdigit() or not month[5:].isdigit():
        raise ValueError("month must use YYYY-MM")
    if not 1 <= int(month[5:]) <= 12:
        raise ValueError("month must be a calendar month")

    calculated_at = calculated_at or datetime.now(UTC)
    current_year = calculated_at.year
    indicators = indicator_catalog.get("indicators", [])
    minimum_coverage = float(scoring_config["minimum_axis_coverage"])
    region_snapshots = []

    for region in REGIONS:
        current_observations = [
            record
            for indicator in indicators
            if (record := latest_observation(observations, indicator["id"], region)) is not None
        ]
        observation_freshness = []
        for record in current_observations:
            period = str(record["observation_period"])
            age = current_year - int(period)
            indicator_definition = next(
                indicator
                for indicator in indicators
                if indicator["id"] == record["indicator_id"]
            )
            per_indicator_limit = int(
                indicator_definition.get(
                    "freshness_limit_years", scoring_config["freshness_limit_years"]
                )
            )
            is_fresh = observation_is_fresh(period, current_year, per_indicator_limit)
            observation_freshness.append(
                {
                    "observation_id": _observation_id(record),
                    "indicator_id": record["indicator_id"],
                    "observation_period": period,
                    "age_years": age,
                    "freshness_limit_years": per_indicator_limit,
                    "status": "fresh" if is_fresh else "stale",
                }
            )

        axis_scores: dict[str, Any] = {}
        all_scoring_ids: list[str] = []
        for axis in AXES:
            result, observation_ids, eligible_count = score_axis(
                observations,
                indicators,
                axis,
                region,
                current_year,
                minimum_coverage,
            )
            all_scoring_ids.extend(observation_ids)
            axis_scores[axis] = {
                "score": result.score,
                "coverage": result.coverage,
                "eligible_indicator_count": eligible_count,
                "scoring_observation_ids": observation_ids,
                "unavailable_reason": result.reason,
            }

        score_values = tuple(axis_scores[axis]["score"] for axis in AXES)
        ati: float | None = None
        ati_reason = None
        if any(score is None for score in score_values):
            ati_reason = "All three axis scores are required; one or more axes are unavailable."
        else:
            from pipeline.scoring import geometric_ati

            ati = geometric_ati(score_values)
            if ati is None:
                ati_reason = "All three axis scores are required; one or more axes are unavailable."

        region_snapshots.append(
            {
                "region": region,
                "axis_scores": axis_scores,
                "ati": ati,
                "ati_unavailable_reason": ati_reason,
                "observation_freshness": observation_freshness,
                "input_observation_ids": [
                    _observation_id(record) for record in current_observations
                ],
                "scoring_observation_ids": sorted(set(all_scoring_ids)),
            }
        )

    config_hash = _canonical_hash({"indicators": indicator_catalog, "scoring": scoring_config})
    input_ids = sorted(
        _observation_id(record)
        for record in observations
        if record.get("status") == "observed" and record.get("is_demo") is not True
    )
    identity = {
        "month": month,
        "methodology_version": scoring_config["methodology_version"],
        "processor_version": scoring_config["processor_version"],
        "configuration_sha256": config_hash,
        "input_observation_ids": input_ids,
        "regions": region_snapshots,
    }
    return {
        "snapshot_id": _canonical_hash(identity)[:24],
        "month": month,
        "calculated_at": calculated_at.isoformat().replace("+00:00", "Z"),
        "methodology_version": scoring_config["methodology_version"],
        "processor_version": scoring_config["processor_version"],
        "configuration_sha256": config_hash,
        "input_observation_ids": input_ids,
        "regions": region_snapshots,
    }


def _validate(snapshot: dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = list(validator.iter_errors(snapshot))
    if errors:
        messages = "; ".join(f"{error.json_path}: {error.message}" for error in errors)
        raise ValueError(f"snapshot schema validation failed: {messages}")


def append_snapshot(path: Path, snapshot: dict[str, Any], schema_path: Path) -> bool:
    """Validate then append a new calculation; never rewrite prior snapshot entries."""
    _validate(snapshot, schema_path)
    existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    if not isinstance(existing, list):
        raise ValueError(f"snapshot history must be a list: {path}")
    if any(item.get("snapshot_id") == snapshot["snapshot_id"] for item in existing):
        return False
    updated = [*existing, snapshot]
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as temp_file:
            temp_path = Path(temp_file.name)
            json.dump(updated, temp_file, ensure_ascii=False, indent=2)
            temp_file.write("\n")
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", help="snapshot month (YYYY-MM); defaults to current UTC month")
    parser.add_argument(
        "--observations",
        type=Path,
        default=Path("data/observations/world_bank.json"),
    )
    parser.add_argument("--indicators", type=Path, default=Path("config/indicators.json"))
    parser.add_argument("--scoring", type=Path, default=Path("config/scoring.json"))
    parser.add_argument("--schema", type=Path, default=Path("schemas/snapshot.schema.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/snapshots"))
    args = parser.parse_args()
    try:
        calculated_at = datetime.now(UTC)
        month = args.month or calculated_at.strftime("%Y-%m")
        observations = json.loads(args.observations.read_text(encoding="utf-8"))
        indicator_catalog = json.loads(args.indicators.read_text(encoding="utf-8"))
        scoring_config = json.loads(args.scoring.read_text(encoding="utf-8"))
        snapshot = build_snapshot(
            observations,
            indicator_catalog,
            scoring_config,
            month,
            calculated_at,
        )
        added = append_snapshot(
            args.output_dir / f"{month}.json",
            snapshot,
            args.schema,
        )
    except (OSError, json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
        print(f"Snapshot failed; prior snapshots were preserved: {exc}", file=sys.stderr)
        return 1
    status = "appended" if added else "already recorded"
    print(f"Snapshot {snapshot['snapshot_id']} {status} for {month}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Validate append-only monthly hypothesis assessment records."""

from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]


def validate_assessment_file(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "schemas/hypothesis-assessments.schema.json").read_text())
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)
    if payload["assessment_month"] != path.stem:
        raise ValueError("assessment month must match immutable file name")
    ids = [item["hypothesis_id"] for item in payload["assessments"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate hypothesis assessment in monthly snapshot")
    for item in payload["assessments"]:
        if item["target_month"] != payload["assessment_month"]:
            raise ValueError("assessment target month does not match snapshot")
        if item["state"] == "insufficient_evidence" and not item["unknowns"]:
            raise ValueError("insufficient evidence must state what remains unknown")
        if item["state"] == "mixed" and not (
            item["supporting_evidence"] and item["contrary_evidence"]
        ):
            raise ValueError("mixed state requires both supporting and contrary evidence")
        if item["state"] == "early_signal":
            if not item["supporting_evidence"] or item["evidence_strength"] in {"none", "very_low"}:
                raise ValueError(
                    "early signal requires supporting evidence and at least low strength"
                )
            if item["data_freshness"] == "stale" or item["comparability"] == "insufficient":
                raise ValueError(
                    "early signal requires usable and at least partially comparable data"
                )
        if item["state"] in {"progressing", "stagnant", "regressing"}:
            if not item["supporting_evidence"] and not item["contrary_evidence"]:
                raise ValueError("a directional assessment requires recorded evidence")
            if item["evidence_strength"] in {"none", "very_low"}:
                raise ValueError("a directional assessment requires at least low evidence strength")
            if (
                item["comparability"] != "comparable"
                or item["data_freshness"] != "fresh"
                or item["indicator_coverage"]["status"] != "complete"
                or item["observation_period"] is None
            ):
                raise ValueError(
                    "directional assessment requires fresh, complete, comparable data and a period"
                )
        if item["review_status"] != "reviewed" and item["approved_milestone_ids"]:
            raise ValueError("unreviewed assessment cannot rely on approved milestones")
        milestone_path = ROOT / "data/milestones/records.json"
        if milestone_path.exists() and item["approved_milestone_ids"]:
            records = json.loads(milestone_path.read_text(encoding="utf-8"))
            approved_ids = {
                record["milestone_id"]
                for record in records
                if record.get("editorial_review", {}).get("status") == "reviewed"
            }
            if not set(item["approved_milestone_ids"]).issubset(approved_ids):
                raise ValueError(
                    "assessment references a milestone that is not editorially reviewed"
                )
    return payload


def write_monthly_snapshot(payload: dict, directory: Path) -> Path:
    """Create a new immutable month file; never overwrite an existing assessment."""
    directory.mkdir(parents=True, exist_ok=True)
    month = payload.get("assessment_month", "")
    target = directory / f"{month}.json"
    # Validate in memory using a temporary file in the target directory, then
    # use exclusive creation so a concurrent or repeat run cannot replace history.
    temp_directory = directory / ".validation"
    temp_directory.mkdir(exist_ok=True)
    temp = temp_directory / f"{month}.json"
    try:
        temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        validate_assessment_file(temp)
        with target.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    finally:
        temp.unlink(missing_ok=True)
        temp_directory.rmdir()
    return target


def validate_history(directory: Path = ROOT / "data/hypothesis_assessments") -> list[dict]:
    """Validate each immutable month file and prohibit duplicate month files."""
    records = [validate_assessment_file(path) for path in sorted(directory.glob("????-??.json"))]
    months = [record["assessment_month"] for record in records]
    if len(months) != len(set(months)):
        raise ValueError("assessment history contains duplicate months")
    return records


def validate_project_data() -> None:
    """Validate definitions, scenario separation, and dictionary references."""
    checker = FormatChecker()
    for schema_name, data_path in [
        ("hypotheses.schema.json", ROOT / "config/hypotheses.json"),
        ("scenarios.schema.json", ROOT / "data/scenarios/scenarios.json"),
    ]:
        payload = json.loads(data_path.read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "schemas" / schema_name).read_text(encoding="utf-8"))
        Draft202012Validator(schema, format_checker=checker).validate(payload)

    indicator_ids = {
        item["id"]
        for item in json.loads((ROOT / "config/indicators.json").read_text())["indicators"]
    }
    definitions = json.loads((ROOT / "config/hypotheses.json").read_text())
    for hypothesis in definitions["hypotheses"]:
        if any(link["indicator_id"] not in indicator_ids for link in hypothesis["indicator_links"]):
            raise ValueError(f"{hypothesis['id']} references an unknown indicator")
    history = validate_history()
    snapshot_ids: set[str] = set()
    for path in (ROOT / "data/snapshots").glob("*.json"):
        rows = json.loads(path.read_text(encoding="utf-8"))
        rows = rows if isinstance(rows, list) else [rows]
        snapshot_ids.update(row["snapshot_id"] for row in rows)
    for monthly in history:
        for assessment in monthly["assessments"]:
            if not set(assessment["used_observation_snapshot_ids"]).issubset(snapshot_ids):
                raise ValueError(
                    f"{assessment['hypothesis_id']} references a missing observation snapshot"
                )


def main() -> int:
    validate_project_data()
    files = validate_history()
    print(f"Validated {len(files)} immutable hypothesis assessment snapshot(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

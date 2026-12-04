from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from pipeline.hypothesis_assessments import (
    validate_assessment_file,
    validate_history,
    write_monthly_snapshot,
)

ROOT = Path(__file__).resolve().parents[1]


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def schema_check(schema_path: str, data: dict) -> None:
    schema = load(schema_path)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(data)


def test_hypothesis_definitions_cover_seven_ids_and_existing_indicators():
    hypotheses = load("config/hypotheses.json")
    schema_check("schemas/hypotheses.schema.json", hypotheses)
    assert {item["id"] for item in hypotheses["hypotheses"]} == {f"H{i}" for i in range(1, 8)}
    indicator_ids = {item["id"] for item in load("config/indicators.json")["indicators"]}
    indicator_catalog = {item["id"]: item for item in load("config/indicators.json")["indicators"]}
    for hypothesis in hypotheses["hypotheses"]:
        assert hypothesis["supporting_observations"] and hypothesis["contrary_observations"]
        assert all(link["indicator_id"] in indicator_ids for link in hypothesis["indicator_links"])
        assert all(link["evidence_relation"] in {"direct", "indirect", "contextual"}
                   for link in hypothesis["indicator_links"])
        for link in hypothesis["indicator_links"]:
            dictionary_links = indicator_catalog[link["indicator_id"]]["hypothesis_links"]
            assert {item["hypothesis_id"] for item in dictionary_links} >= {hypothesis["id"]}


def test_initial_assessment_is_insufficient_unreviewed_and_excludes_pending_milestones():
    assessment = load("data/hypothesis_assessments/2026-12.json")
    schema_check("schemas/hypothesis-assessments.schema.json", assessment)
    assert len(assessment["assessments"]) == 7
    assert all(row["state"] == "insufficient_evidence" for row in assessment["assessments"])
    assert all(row["review_status"] == "pending_review" for row in assessment["assessments"])
    assert all(not row["approved_milestone_ids"] for row in assessment["assessments"])
    assert len(validate_history()) == 1


def test_assessment_can_record_support_and_counterevidence_together(tmp_path):
    payload = load("data/hypothesis_assessments/2026-12.json")
    row = payload["assessments"][0]
    row.update({
        "state": "mixed",
        "supporting_evidence": ["support"],
        "contrary_evidence": ["counter"],
    })
    target = write_monthly_snapshot(payload, tmp_path)
    assert validate_assessment_file(target)["assessments"][0]["state"] == "mixed"


def test_monthly_assessment_snapshot_is_immutable(tmp_path):
    payload = load("data/hypothesis_assessments/2026-12.json")
    target = write_monthly_snapshot(payload, tmp_path)
    before = target.read_bytes()
    with pytest.raises(FileExistsError):
        write_monthly_snapshot(payload, tmp_path)
    assert target.read_bytes() == before


def test_scenarios_are_conditional_and_separate_from_observed_assessment():
    scenarios = load("data/scenarios/scenarios.json")
    schema_check("schemas/scenarios.schema.json", scenarios)
    assert {item["id"] for item in scenarios["scenarios"]} == {"A", "B", "C"}
    assert all("条件付き" in item["premise"]
               for item in scenarios["scenarios"])
    assert all(
        "probability" not in item and "forecast_year" not in item
        for item in scenarios["scenarios"]
    )


def test_progressing_assessment_without_evidence_is_rejected(tmp_path):
    payload = load("data/hypothesis_assessments/2026-12.json")
    payload["assessments"][0]["state"] = "progressing"
    path = tmp_path / "2026-12.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="requires recorded evidence"):
        validate_assessment_file(path)


def test_directional_assessment_needs_fresh_comparable_complete_coverage(tmp_path):
    payload = load("data/hypothesis_assessments/2026-12.json")
    row = payload["assessments"][0]
    row.update({
        "state": "progressing",
        "evidence_strength": "low",
        "supporting_evidence": ["support"],
    })
    path = tmp_path / "2026-12.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="requires fresh, complete, comparable"):
        validate_assessment_file(path)


def test_unreviewed_milestone_cannot_become_assessment_evidence(tmp_path):
    payload = load("data/hypothesis_assessments/2026-12.json")
    row = payload["assessments"][0]
    row.update({"review_status": "reviewed", "approved_milestone_ids": ["pending-record"]})
    path = tmp_path / "2026-12.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="not editorially reviewed"):
        validate_assessment_file(path)

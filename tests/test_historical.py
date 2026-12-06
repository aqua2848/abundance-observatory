"""Phase 8B tests use synthetic fixture data only; no historic facts are asserted."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from pipeline.historical import (
    REVIEW_SCHEMA,
    HistoricalError,
    _read_json,
    _safe_output_dir,
    _schema_errors,
    _sensitive_input_errors,
    _validate_store,
    evaluate_packet,
    import_packet,
    packet_fingerprint,
    validate_report,
)

FIXTURE = Path(__file__).parent / "fixtures/historical/synthetic-packet.json"


def packet() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def status(result: list[dict[str, str]], kind: str, record_id: str) -> tuple[str, str]:
    row = next(r for r in result if r["record_type"] == kind and r["record_id"] == record_id)
    return row["status"], row["reason_code"]


def test_t01_pre_cutoff_is_eligible_and_current_retrieval_is_separate() -> None:
    p = packet()
    assert _schema_errors(p) == []
    assert status(evaluate_packet(p), "evidence", "synthetic-evidence-1") == (
        "eligible",
        "AVAILABLE_BEFORE_CUTOFF",
    )
    assert p["source_versions"][0]["retrieved_at"].startswith("2026-")


@pytest.mark.parametrize(
    "case,expected,reason",
    [
        ("after", "ineligible", "PUBLICATION_AFTER_CUTOFF"),
        ("old_period_new_publication", "ineligible", "PUBLICATION_AFTER_CUTOFF"),
        ("unknown_publication", "uncertain", "UNKNOWN_PUBLICATION_DATE"),
        ("unknown_version", "uncertain", "MISSING_REQUIRED_EVIDENCE"),
        ("updated_version", "ineligible", "SOURCE_VERSION_AFTER_CUTOFF"),
        ("archive_only_after", "uncertain", "ARCHIVE_CAPTURE_AFTER_CUTOFF"),
        ("retrieved_now", "eligible", "AVAILABLE_BEFORE_CUTOFF"),
        ("revised", "ineligible", "RETROSPECTIVE_REVISION"),
        ("later_benchmark", "ineligible", "RETROSPECTIVE_BENCHMARK"),
        ("same_cutoff_date", "uncertain", "INSUFFICIENT_DATE_PRECISION"),
        ("year_before", "eligible", "AVAILABLE_BEFORE_CUTOFF"),
        ("month_before", "eligible", "AVAILABLE_BEFORE_CUTOFF"),
        ("date_before", "eligible", "AVAILABLE_BEFORE_CUTOFF"),
        ("utc_before_jst_end", "eligible", "AVAILABLE_BEFORE_CUTOFF"),
        ("utc_after_jst_end", "ineligible", "PUBLICATION_AFTER_CUTOFF"),
    ],
)
def test_t02_t14_temporal_boundaries(case: str, expected: str, reason: str) -> None:
    p = packet()
    v = p["source_versions"][0]
    e = p["evidence"][0]
    if case in {"after", "old_period_new_publication"}:
        v["available_at"] = {"value": "2021-01-02", "precision": "date"}
        e["available_at"] = {"value": "2021-01-02", "precision": "date"}
        if case == "old_period_new_publication":
            e["observation_period"] = "2018"
    elif case == "unknown_publication":
        v["first_published_at"] = {"value": None, "precision": "unknown"}
    elif case == "unknown_version":
        v["version_published_at"] = None
    elif case == "updated_version":
        v["version_published_at"] = {"value": "2021-02", "precision": "month"}
    elif case == "archive_only_after":
        v["availability_evidence_type"] = "archived_capture"
        v["available_at"] = {"value": "2020-02-01", "precision": "date"}
        v["archive_captured_at"] = {"value": "2021-01-10", "precision": "date"}
        e["available_at"] = {"value": "2020-02-01", "precision": "date"}
    elif case == "retrieved_now":
        v["retrieved_at"] = "2026-12-06T00:00:00Z"
    elif case in {"revised", "later_benchmark"}:
        mode = "retrospective_revised" if case == "revised" else "retrospective_evaluation"
        e["observation_mode"] = mode
        e["temporal_eligibility"] = "ineligible"
        p["quantitative_observations"][0]["observation_mode"] = mode
        p["quantitative_observations"][0]["temporal_eligibility"] = "ineligible"
    elif case == "same_cutoff_date":
        v["available_at"] = {"value": "2020-12-31", "precision": "date"}
        e["available_at"] = {"value": "2020-12-31", "precision": "date"}
    elif case == "year_before":
        v["available_at"] = {"value": "2019", "precision": "year"}
        e["available_at"] = {"value": "2019", "precision": "year"}
    elif case == "month_before":
        v["available_at"] = {"value": "2020-11", "precision": "month"}
        e["available_at"] = {"value": "2020-11", "precision": "month"}
    elif case == "date_before":
        v["available_at"] = {"value": "2020-12-30", "precision": "date"}
        e["available_at"] = {"value": "2020-12-30", "precision": "date"}
    elif case == "utc_before_jst_end":
        v["available_at"] = {"value": "2020-12-31T14:59:00Z", "precision": "datetime"}
        e["available_at"] = {"value": "2020-12-31T14:59:00Z", "precision": "datetime"}
    elif case == "utc_after_jst_end":
        v["available_at"] = {"value": "2020-12-31T15:00:00Z", "precision": "datetime"}
        e["available_at"] = {"value": "2020-12-31T15:00:00Z", "precision": "datetime"}
    assert status(evaluate_packet(p), "evidence", "synthetic-evidence-1") == (expected, reason)


def test_t07_archive_after_does_not_invalidate_independent_dated_release() -> None:
    p = packet()
    p["source_versions"][0]["archive_captured_at"] = {"value": "2026-12-06", "precision": "date"}
    assert status(evaluate_packet(p), "evidence", "synthetic-evidence-1")[0] == "eligible"


def test_temporal_eligibility_is_independent_of_claim_verification_status() -> None:
    p = packet()
    p["source_versions"][0]["verification_status"] = "unknown"
    assert status(evaluate_packet(p), "evidence", "synthetic-evidence-1")[0] == "eligible"


def test_hypothesis_directness_is_separate_from_relation_and_strength() -> None:
    p = packet()
    item = p["evidence"][0]
    item["hypothesis_evidence_links"] = [
        {
            "hypothesis_id": "H1",
            "directness": "indirect",
            "rationale": "Synthetic task signal, not a system-wide labor supply measure.",
        }
    ]
    assert item["evidence_relation"] == "contextual"
    assert item["evidence_strength"] == "unknown"
    assert _schema_errors(p) == []
    assert status(evaluate_packet(p), "evidence", "synthetic-evidence-1")[0] == "eligible"


def test_usable_claim_requires_content_confirmation_and_pit_eligibility() -> None:
    p = packet()
    evidence = p["evidence"][0]
    p["source_versions"][0]["acquisition_status"] = "original_source_retrieved"
    p["source_versions"][0]["retrieval_validation"] = "content_validated"
    evidence["hypothesis_evidence_links"] = [
        {
            "hypothesis_id": "H1",
            "directness": "indirect",
            "relation": "supporting",
            "rationale": "Narrow capability signal.",
            "admissibility": "usable",
            "admissibility_reason": "Directly relevant limited task evidence.",
        }
    ]
    results = evaluate_packet(p)
    assert any(
        row["status"] == "error" and "UNCONFIRMED_CLAIM_NOT_USABLE" in row["reason_code"]
        for row in results
    )
    evidence["content_review_status"] = "claim_supported_at_locator"
    evidence["content_review_method"] = "llm_assisted"
    assert not any(row["status"] == "error" for row in evaluate_packet(p))
    p["source_versions"][0]["retrieval_validation"] = "challenge_or_error"
    assert any(
        row["status"] == "error"
        and "SOURCE_CONTENT_NOT_VALIDATED_NOT_USABLE" in row["reason_code"]
        for row in evaluate_packet(p)
    )
    p["source_versions"][0]["retrieval_validation"] = "content_validated"
    evidence["temporal_eligibility"] = "uncertain"
    evidence["available_at"] = {"value": None, "precision": "unknown"}
    p["source_versions"][0]["available_at"] = {"value": None, "precision": "unknown"}
    assert any(
        row["status"] == "error" and "PIT_EVIDENCE_NOT_USABLE" in row["reason_code"]
        for row in evaluate_packet(p)
    )


def test_contextual_directness_cannot_be_admitted_as_usable() -> None:
    p = packet()
    p["evidence"][0]["hypothesis_evidence_links"] = [
        {
            "hypothesis_id": "H1",
            "directness": "contextual",
            "rationale": "Background only.",
            "admissibility": "usable",
            "admissibility_reason": "Synthetic invalid combination.",
        }
    ]
    p["evidence"][0]["content_review_status"] = "claim_supported_at_locator"
    assert any(
        row["status"] == "error" and "CONTEXTUAL_EVIDENCE_NOT_USABLE" in row["reason_code"]
        for row in evaluate_packet(p)
    )


def test_failed_or_missing_source_acquisition_cannot_be_usable() -> None:
    p = packet()
    p["evidence"][0]["content_review_status"] = "claim_supported_at_locator"
    p["evidence"][0]["hypothesis_evidence_links"] = [
        {
            "hypothesis_id": "H1",
            "directness": "indirect",
            "relation": "supporting",
            "rationale": "Synthetic checked claim.",
            "admissibility": "usable",
            "admissibility_reason": "Synthetic only.",
        }
    ]
    p["source_versions"][0]["acquisition_status"] = "retrieval_failed"
    assert any(
        row["status"] == "error" and "SOURCE_NOT_RETRIEVED_NOT_USABLE" in row["reason_code"]
        for row in evaluate_packet(p)
    )


def test_legacy_packet_without_admissibility_remains_structurally_valid() -> None:
    p = packet()
    assert _schema_errors(p) == []
    assert not p["evidence"][0].get("hypothesis_evidence_links")


def test_mixed_requires_usable_support_and_contradiction_in_new_methodology(tmp_path: Path) -> None:
    p = packet()
    evidence = p["evidence"][0]
    p["source_versions"][0]["acquisition_status"] = "original_source_retrieved"
    p["source_versions"][0]["retrieval_validation"] = "content_validated"
    evidence["related_hypotheses"] = ["H1"]
    evidence["hypothesis_evidence_links"] = [
        {
            "hypothesis_id": "H1",
            "directness": "direct",
            "relation": "supporting",
            "rationale": "Synthetic direct measure.",
            "admissibility": "usable",
            "admissibility_reason": "Synthetic content check.",
        }
    ]
    evidence["content_review_status"] = "claim_supported_at_locator"
    evidence["content_review_method"] = "human"
    import_packet(p, str(tmp_path / "store"), dry_run=False)
    store = json.loads((tmp_path / "store/store.json").read_text(encoding="utf-8"))
    report = {
        "report_id": "synthetic-report-mixed",
        "as_of_date": p["target_as_of_date"],
        "period_start": p["search_period"]["start"],
        "period_end": p["search_period"]["end"],
        "reconstructed_at": "2026-12-06T00:00:00Z",
        "observation_mode": "point_in_time_reconstruction",
        "methodology_version": "historical-assessment-2.0",
        "eligible_evidence_ids": [evidence["evidence_id"]],
        "excluded_evidence_ids": [],
        "historical_observation_ids": [],
        "historical_milestone_ids": [],
        "hypothesis_assessments": [
            {
                "hypothesis_id": "H1",
                "state": "mixed",
                "evidence_ids": [evidence["evidence_id"]],
                "evidence_links": [
                    {
                        "evidence_id": evidence["evidence_id"],
                        "directness": "direct",
                        "relation": "supporting",
                        "admissibility": "usable",
                        "admissibility_reason": "test",
                        "rationale": "Synthetic only.",
                    }
                ],
                "review_status": "unreviewed",
                "methodology_version": "historical-assessment-2.0",
            }
        ],
        "coverage": {},
        "source_coverage": {},
        "limitations": [],
        "review_status": "unreviewed",
        "revision": 1,
        "supersedes_id": None,
        "correction_history": [],
        "notes": None,
    }
    assert any(
        "MIXED_REQUIRES_USABLE_COUNTERDIRECTIONS" in e for e in validate_report(report, store)
    )
    report["hypothesis_assessments"][0]["state"] = "early_signal"
    assert validate_report(report, store) == []
    report["hypothesis_assessments"][0]["evidence_links"][0]["admissibility"] = "context_only"
    assert any("PROGRESSION_REQUIRES_USABLE_SUPPORT" in e for e in validate_report(report, store))


def test_hypothesis_directness_link_must_match_declared_hypothesis() -> None:
    p = packet()
    p["evidence"][0]["hypothesis_evidence_links"] = [
        {"hypothesis_id": "H2", "directness": "direct", "rationale": "Synthetic only."}
    ]
    results = evaluate_packet(p)
    assert any(
        row["status"] == "error" and "HYPOTHESIS_EVIDENCE_LINK_MISMATCH" in row["reason_code"]
        for row in results
    )


def test_hypothesis_directness_links_cover_each_declared_hypothesis() -> None:
    p = packet()
    p["evidence"][0]["related_hypotheses"] = ["H1", "H2"]
    p["evidence"][0]["hypothesis_evidence_links"] = [
        {"hypothesis_id": "H1", "directness": "indirect", "rationale": "Synthetic only."}
    ]
    results = evaluate_packet(p)
    assert any(
        row["status"] == "error"
        and "HYPOTHESIS_EVIDENCE_LINK_COVERAGE_MISMATCH" in row["reason_code"]
        for row in results
    )


def test_report_evidence_link_must_match_packet_directness(tmp_path: Path) -> None:
    p = packet()
    evidence = p["evidence"][0]
    evidence["hypothesis_evidence_links"] = [
        {
            "hypothesis_id": "H1",
            "directness": "indirect",
            "rationale": "Synthetic narrow task evidence.",
        }
    ]
    import_packet(p, str(tmp_path / "store"), dry_run=False)
    store = json.loads((tmp_path / "store/store.json").read_text(encoding="utf-8"))
    report = {
        "report_id": "synthetic-report-directness",
        "as_of_date": p["target_as_of_date"],
        "period_start": p["search_period"]["start"],
        "period_end": p["search_period"]["end"],
        "reconstructed_at": "2026-12-06T00:00:00Z",
        "observation_mode": "point_in_time_reconstruction",
        "methodology_version": "synthetic-test",
        "eligible_evidence_ids": [evidence["evidence_id"]],
        "excluded_evidence_ids": [],
        "historical_observation_ids": [],
        "historical_milestone_ids": [],
        "hypothesis_assessments": [
            {
                "hypothesis_id": "H1",
                "state": "insufficient_evidence",
                "evidence_ids": [evidence["evidence_id"]],
                "evidence_links": [
                    {
                        "evidence_id": evidence["evidence_id"],
                        "directness": "indirect",
                        "relation": "contextual",
                        "rationale": "Synthetic only.",
                    }
                ],
                "rationale": "Synthetic only.",
                "review_status": "unreviewed",
                "methodology_version": "synthetic-test",
            }
        ],
        "coverage": {},
        "source_coverage": {},
        "limitations": [],
        "review_status": "unreviewed",
        "revision": 1,
        "supersedes_id": None,
        "correction_history": [],
        "notes": None,
    }
    assert validate_report(report, store) == []
    report["hypothesis_assessments"][0]["evidence_links"][0]["directness"] = "direct"
    assert any("ASSESSMENT_EVIDENCE_LINK_MISMATCH" in e for e in validate_report(report, store))


def test_t15_vintages_and_t16_modes_remain_distinct() -> None:
    p = packet()
    second = copy.deepcopy(p["quantitative_observations"][0])
    second.update(
        historical_observation_id="synthetic-observation-vintage-2",
        vintage="synthetic-v2",
        revision=1,
    )
    p["quantitative_observations"].append(second)
    assert _schema_errors(p) == []
    p["evidence"][0]["observation_mode"] = "retrospective_revised"
    assert status(evaluate_packet(p), "evidence", "synthetic-evidence-1")[0] == "ineligible"


def test_milestone_event_and_first_publication_dates_are_separate() -> None:
    p = packet()
    milestone = {
        "milestone_id": "synthetic-milestone",
        "event_date": {"value": "2020-02", "precision": "month"},
        "first_published_at": {"value": "2020-03-01", "precision": "date"},
        "available_at": {"value": "2020-03-01", "precision": "date"},
        "as_of_date": "2020-12-31",
        "reconstructed_at": "2026-12-06T00:00:00Z",
        "title": "Synthetic candidate",
        "summary": "Synthetic test only",
        "region": "JP",
        "domain": "intellectual-labor",
        "related_hypotheses": ["H1"],
        "evidence_ids": ["synthetic-evidence-1"],
        "evidence_relation": "contextual",
        "maturity": "unknown",
        "contemporaneous_importance": "unknown",
        "retrospective_importance": "unknown",
        "evidence_strength": "unknown",
        "observation_mode": "point_in_time_reconstruction",
        "temporal_eligibility": "eligible",
        "review_status": "unreviewed",
        "limitations": [],
    }
    p["milestone_candidates"].append(milestone)
    assert _schema_errors(p) == []
    assert status(evaluate_packet(p), "milestone", "synthetic-milestone")[0] == "eligible"
    milestone["event_date"] = {"value": "2021-02", "precision": "month"}
    milestone["temporal_eligibility"] = "ineligible"
    assert status(evaluate_packet(p), "milestone", "synthetic-milestone")[0] == "ineligible"


def test_t17_import_idempotence_ignores_generated_and_retrieval_times(tmp_path: Path) -> None:
    p = packet()
    first = import_packet(p, str(tmp_path / "store"), dry_run=False)
    before = (tmp_path / "store/store.json").read_bytes()
    changed_clock = copy.deepcopy(p)
    changed_clock["generated_at"] = "2026-12-07T00:00:00Z"
    changed_clock["source_versions"][0]["retrieved_at"] = "2026-12-07T00:00:00Z"
    assert packet_fingerprint(changed_clock) == first["fingerprint"]
    assert (
        import_packet(changed_clock, str(tmp_path / "store"), dry_run=False)["status"]
        == "no_change"
    )
    assert (tmp_path / "store/store.json").read_bytes() == before


def test_t18_same_packet_id_changed_content_collides(tmp_path: Path) -> None:
    p = packet()
    import_packet(p, str(tmp_path / "store"), dry_run=False)
    changed = copy.deepcopy(p)
    changed["evidence"][0]["claim"] = "Different claim"
    with pytest.raises(HistoricalError, match="ID_COLLISION"):
        import_packet(changed, str(tmp_path / "store"), dry_run=False)


def test_t19_revision_is_append_only_and_requires_previous_record(tmp_path: Path) -> None:
    p = packet()
    import_packet(p, str(tmp_path / "store"), dry_run=False)
    revised = copy.deepcopy(p)
    revised["packet_id"] = "synthetic-revision-packet"
    revised["quantitative_observations"][0]["historical_observation_id"] = "synthetic-observation-2"
    revised["quantitative_observations"][0]["revision"] = 2
    revised["quantitative_observations"][0]["supersedes_id"] = "synthetic-observation-1"
    import_packet(revised, str(tmp_path / "store"), dry_run=False)
    assert (
        json.loads((tmp_path / "store/store.json").read_text())["packets"][-1][
            "quantitative_observations"
        ][0]["revision"]
        == 2
    )


def test_t20_broken_reference_is_reported() -> None:
    p = packet()
    p["evidence"][0]["source_version_id"] = "missing"
    results = evaluate_packet(p)
    assert any(x["status"] == "error" and "BROKEN_REFERENCE" in x["reason_code"] for x in results)


def test_t21_mixed_eligible_and_ineligible_evidence_is_retained_but_claim_uncertain() -> None:
    p = packet()
    second = copy.deepcopy(p["evidence"][0])
    second.update(
        evidence_id="synthetic-evidence-later",
        available_at={"value": "2021-01-01", "precision": "date"},
        temporal_eligibility="ineligible",
    )
    p["evidence"].append(second)
    p["quantitative_observations"][0]["evidence_ids"].append("synthetic-evidence-later")
    p["quantitative_observations"][0]["temporal_eligibility"] = "uncertain"
    result = evaluate_packet(p)
    assert status(result, "evidence", "synthetic-evidence-1")[0] == "eligible"
    assert status(result, "evidence", "synthetic-evidence-later")[0] == "ineligible"
    assert status(result, "observation", "synthetic-observation-1") == (
        "uncertain",
        "MIXED_EVIDENCE_REQUIRES_REVIEW",
    )


def test_t22_pit_report_cannot_reference_ineligible_evidence(tmp_path: Path) -> None:
    p = packet()
    store_path = tmp_path / "store/store.json"
    import_packet(p, str(store_path.parent), dry_run=False)
    store = json.loads(store_path.read_text())
    report = {
        "report_id": "synthetic-report",
        "as_of_date": "2020-12-31",
        "period_start": "2020-01-01",
        "period_end": "2020-12-31",
        "reconstructed_at": "2026-12-06T00:00:00Z",
        "observation_mode": "point_in_time_reconstruction",
        "methodology_version": "test",
        "eligible_evidence_ids": ["missing-evidence"],
        "excluded_evidence_ids": [],
        "historical_observation_ids": [],
        "historical_milestone_ids": [],
        "hypothesis_assessments": [],
        "coverage": {},
        "source_coverage": {},
        "limitations": [],
        "review_status": "unreviewed",
        "revision": 1,
        "correction_history": [],
    }
    assert any("REPORT_MISSING_EVIDENCE" in err for err in validate_report(report, store))


def test_t22_pit_report_rejects_mixed_or_future_evidence(tmp_path: Path) -> None:
    p = packet()
    store_path = tmp_path / "store/store.json"
    import_packet(p, str(store_path.parent), dry_run=False)
    store = json.loads(store_path.read_text())
    report = {
        "report_id": "synthetic-report",
        "as_of_date": "2020-12-31",
        "period_start": "2020-01-01",
        "period_end": "2020-12-31",
        "reconstructed_at": "2026-12-06T00:00:00Z",
        "observation_mode": "point_in_time_reconstruction",
        "methodology_version": "test",
        "eligible_evidence_ids": ["synthetic-evidence-1"],
        "excluded_evidence_ids": [],
        "historical_observation_ids": ["synthetic-observation-1"],
        "historical_milestone_ids": [],
        "hypothesis_assessments": [
            {
                "hypothesis_id": "H1",
                "state": "insufficient_evidence",
                "evidence_ids": ["synthetic-evidence-1"],
                "review_status": "unreviewed",
                "methodology_version": "test",
            }
        ],
        "coverage": {},
        "source_coverage": {},
        "limitations": [],
        "review_status": "unreviewed",
        "revision": 1,
        "correction_history": [],
    }
    assert validate_report(report, store) == []
    report["observation_mode"] = "retrospective_evaluation"
    assert any("MODE_OR_DATE_MISMATCH" in err for err in validate_report(report, store))


def test_t23_schema_preserves_unreviewed_only() -> None:
    p = packet()
    p["evidence"][0]["review_status"] = "reviewed"
    assert _schema_errors(p)


def test_t24_dry_run_has_no_files(tmp_path: Path) -> None:
    result = import_packet(packet(), str(tmp_path / "dry-store"), dry_run=True)
    assert result["status"] == "dry_run"
    assert not (tmp_path / "dry-store").exists()


def test_t25_invalid_packet_cannot_partially_import(tmp_path: Path) -> None:
    p = packet()
    p["evidence"][0]["source_version_id"] = "absent"
    with pytest.raises(HistoricalError):
        import_packet(p, str(tmp_path / "bad-store"), dry_run=False)
    assert not (tmp_path / "bad-store").exists()


@pytest.mark.parametrize(
    "path",
    [
        str(Path(__file__).parents[1] / "data/observations"),
        str(Path(__file__).parents[1] / "data"),
        "/tmp/safe/../escape",
    ],
)
def test_t26_t27_realtime_and_traversal_paths_are_rejected(path: str) -> None:
    with pytest.raises(HistoricalError, match="OUTPUT_PATH_FORBIDDEN"):
        _safe_output_dir(path)


def test_t28_unsafe_url_scheme_is_rejected() -> None:
    p = packet()
    p["sources"][0]["canonical_url"] = "file:///etc/passwd"
    assert any(
        "UNSAFE_URL" in x["reason_code"] for x in evaluate_packet(p) if x["status"] == "error"
    )


@pytest.mark.parametrize(
    "sensitive",
    [
        "contact person@example.org",
        "ghp_abcdefghijklmnopqrstuvwxyz123456",
        "sk-abcdefghijklmnopqrstuvwxyz012345",
    ],
)
def test_sensitive_personal_or_secret_strings_are_rejected(sensitive: str) -> None:
    assert _sensitive_input_errors({"claim": sensitive})


def test_credential_query_url_is_rejected() -> None:
    p = packet()
    p["sources"][0]["canonical_url"] = "https://example.org/report?api_key=secret"
    assert any(
        "UNSAFE_URL" in row["reason_code"] for row in evaluate_packet(p) if row["status"] == "error"
    )


def test_t29_missing_value_is_null_while_zero_is_valid() -> None:
    p = packet()
    obs = p["quantitative_observations"][0]
    assert obs["value"] == 0
    obs["value"] = None
    assert _schema_errors(p) == []


def test_t30_import_does_not_touch_realtime_observations(tmp_path: Path) -> None:
    live_data = Path(__file__).parents[1] / "data/observations"
    before = {path.name: path.read_bytes() for path in live_data.glob("*.json")}
    assert before
    import_packet(packet(), str(tmp_path / "isolated"), dry_run=False)
    after = {path.name: path.read_bytes() for path in live_data.glob("*.json")}
    assert before == after


def test_review_event_schema_accepts_auditable_event_but_does_not_mutate_packet(
    tmp_path: Path,
) -> None:
    from jsonschema import Draft202012Validator, FormatChecker

    p = packet()
    import_packet(p, str(tmp_path / "store"), dry_run=False)
    store_path = tmp_path / "store/store.json"
    store = json.loads(store_path.read_text(encoding="utf-8"))
    event = {
        "event_id": "synthetic-review-event-1",
        "record_type": "evidence",
        "record_id": "synthetic-evidence-1",
        "decision": "request_correction",
        "reviewer": "synthetic reviewer",
        "reviewed_at": "2026-12-06T00:00:00Z",
        "rationale": "Synthetic test event only",
        "evidence_ids": ["synthetic-evidence-1"],
        "methodology_version": "test",
    }
    validator = Draft202012Validator(
        _read_json(REVIEW_SCHEMA, 1024 * 1024), format_checker=FormatChecker()
    )
    assert not list(validator.iter_errors(event))
    store["review_events"].append(event)
    assert _validate_store(store) == []
    store["review_events"].append(event)
    assert any("DUPLICATE_REVIEW_EVENT" in error for error in _validate_store(store))

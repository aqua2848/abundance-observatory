from collections import Counter
from copy import deepcopy

from pipeline import monthly_report
from pipeline.monthly_report import (
    REPORT_SCHEMA,
    TEMPORAL_SCHEMA,
    append_classification_events,
    build_report,
    temporal_classifications,
    validate,
)
from pipeline.signals import _read_json


def test_initial_time_classes_separate_historical_and_revision_signals():
    signals = _read_json(__import__("pathlib").Path("data/signals/history.json"))["signals"]
    result = temporal_classifications(signals, "2026-12-05T00:00:00Z")
    validate(TEMPORAL_SCHEMA, result)
    counts = Counter(item["classification"] for item in result["events"])
    assert counts == {"BASELINE": 13, "REVISION": 6}
    assert all(item["event_date"] is None for item in result["events"])
    assert all(item["detected_at"] != item.get("published_at") for item in result["events"])


def test_december_report_is_baseline_and_comparison_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(monthly_report, "REPORT_DIR", tmp_path)
    report = build_report("2026-12", "2026-12-05T00:00:00Z")
    validate(REPORT_SCHEMA, report)
    assert report["report_type"] == "baseline"
    assert report["period_status"] == "in_progress"
    assert report["comparison"]["available"] is False
    assert report["comparison"]["observation_changes"] == []
    assert len(report["coverage"]) == 10
    assert all(item["previous_state"] is None for item in report["hypotheses"])


def test_same_inputs_make_stable_report_identity():
    a = build_report("2026-12", "2026-12-05T00:00:00Z")
    b = build_report("2026-12", "2026-12-05T00:00:00Z")
    assert a["report_id"] == b["report_id"]


def test_initial_baseline_transitions_to_monthly_final_after_period_closes(tmp_path, monkeypatch):
    monkeypatch.setattr(monthly_report, "REPORT_DIR", tmp_path)
    monkeypatch.setattr(monthly_report, "TEMPORAL_PATH", tmp_path / "temporal.json")
    initial = monthly_report.generate(
        "2026-12", apply=True, generated_at="2026-12-05T00:00:00Z"
    )
    assert initial["report"]["report_type"] == "baseline"
    assert initial["report"]["period_status"] == "in_progress"

    final = monthly_report.generate(
        "2026-12", apply=True, generated_at="2027-01-03T12:00:00Z"
    )
    assert final["report"]["report_type"] == "monthly_final"
    assert final["report"]["period_status"] == "complete"
    assert final["report"]["supersedes_report_id"] == initial["report"]["report_id"]
    envelope = _read_json(tmp_path / "2026-12.json")
    assert len(envelope["revisions"]) == 2

    repeated = monthly_report.generate(
        "2026-12", apply=True, generated_at="2027-01-04T12:00:00Z"
    )
    assert repeated["changed"] is False
    assert len(_read_json(tmp_path / "2026-12.json")["revisions"]) == 2


def test_closed_month_before_configured_initial_month_is_monthly_final(tmp_path, monkeypatch):
    monkeypatch.setattr(monthly_report, "REPORT_DIR", tmp_path)
    report = build_report("2026-11", "2026-12-05T00:00:00Z")
    assert report["report_type"] == "monthly_final"
    assert report["period_status"] == "complete"


def test_metr_revisions_are_kept_as_distinct_series_and_price_records_count():
    rows = monthly_report._all_observations()
    latest = monthly_report._latest_observation_map(rows)
    metr_rows = [row for row in latest.values() if row.get("indicator_id") == "metr_time_horizon"]
    assert len(metr_rows) == 112
    assert {row["region"] for row in metr_rows} == {"benchmark_tasks"}
    report = build_report("2026-12", "2026-12-05T00:00:00Z")
    intelligence = next(row for row in report["coverage"] if row["domain_id"] == "intelligence")
    assert intelligence["measured_indicator_count"] == 2
    assert intelligence["latest_model_release_date"] == "2026-04-07"
    work = next(row for row in report["coverage"] if row["domain_id"] == "work")
    assert work["latest_observation_period"] == "2026-09"
    assert "real_wage_index" not in work["unobserved_major_indicators"]
    price_count = sum(
        row["indicator_id"] == "ai_inference_token_price"
        for row in report["observation_values"]
    )
    metr_count = sum(
        row["indicator_id"] == "metr_time_horizon" for row in report["observation_values"]
    )
    assert price_count == 5
    assert metr_count == 112


def test_future_retrieval_times_are_not_used_as_coverage_freshness():
    generated_at = "2026-12-05T04:45:00Z"
    report = build_report("2026-12", generated_at)
    assert all(
        item["last_retrieved_at"] is None or item["last_retrieved_at"] <= generated_at
        for item in report["coverage"]
    )


def test_closed_month_with_prior_report_is_monthly_final(tmp_path, monkeypatch):
    monkeypatch.setattr(monthly_report, "REPORT_DIR", tmp_path)
    (tmp_path / "2026-12.json").write_text(
        '{"revisions":[{"report_id":"prior","methodology_version":"monthly-report-1.0.0",'
        '"observation_values":[],"signal_ids":[],"hypotheses":[],"coverage":[{"domain_id":"intelligence",'
        '"last_retrieved_at":"2026-12-01T00:00:00Z"}]}]}'
    )
    report = build_report("2027-01", "2027-02-03T12:00:00Z")
    assert report["report_type"] == "monthly_final"
    assert report["period_status"] == "complete"
    assert report["comparison"]["available"] is True
    assert report["comparison"]["freshness_changes"]
    assert report["comparison"]["collector_status_changes"][0]["status"] == "unavailable"


def test_future_recorded_retrieval_is_not_classified_as_new():
    signals = _read_json(__import__("pathlib").Path("data/signals/history.json"))["signals"]
    result = temporal_classifications(signals, "2026-12-05T04:45:00Z", "2026-12-04T00:00:00Z")
    future_retrieval_events = [
        item
        for item in result["events"]
        if any(
            date["retrieved_at"] and date["retrieved_at"] > "2026-12-05T04:45:00Z"
            for date in item["source_dates"]
        )
    ]
    assert future_retrieval_events
    assert all(item["classification"] != "NEW" for item in future_retrieval_events)


def test_temporal_reclassification_appends_and_links_prior_event():
    original = {
        "event_id": "tc_initial",
        "signal_id": "sig_123",
        "classification": "BASELINE",
    }
    revised = {
        "event_id": "tc_new",
        "signal_id": "sig_123",
        "classification": "NEW",
        "supersedes_event_id": None,
    }
    history = {"events": [original]}
    assert append_classification_events(history, [deepcopy(revised)])
    assert history["events"][0] == original
    assert history["events"][1]["supersedes_event_id"] == "tc_initial"
    assert not append_classification_events(history, [deepcopy(revised)])


def test_temporal_reclassification_can_return_to_an_earlier_class():
    baseline = {"event_id": "tc_baseline", "signal_id": "sig_123", "classification": "BASELINE"}
    erroneous_new = {
        "event_id": "tc_new",
        "signal_id": "sig_123",
        "classification": "NEW",
    }
    history = {"events": [baseline, erroneous_new]}
    corrected = deepcopy(baseline)
    corrected["classified_at"] = "2026-12-05T05:30:00Z"

    assert append_classification_events(history, [corrected])
    assert len(history["events"]) == 3
    assert history["events"][-1]["classification"] == "BASELINE"
    assert history["events"][-1]["event_id"] != baseline["event_id"]
    assert history["events"][-1]["supersedes_event_id"] == "tc_new"
    assert not append_classification_events(history, [corrected])

import json
import shutil
from datetime import date
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from pipeline import signal_reviews, signals

ROOT = Path(__file__).resolve().parents[1]


def _inputs():
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    observations = [
        row for name in signals.OBSERVATION_FILES for row in read(ROOT / "data/observations" / name)
    ]
    return {
        "observations": observations,
        "metr": read(ROOT / "data/observations/metr_time_horizons.json"),
        "prices": read(ROOT / "config/inference_prices.json"),
        "manual_registry": read(ROOT / "config/manual_update_registry.json"),
        "rules_payload": read(ROOT / "config/signal_rules.json"),
        "as_of": date(2026, 12, 5),
        "detected_at": "2026-12-05T00:00:00Z",
    }


def test_real_data_dry_run_is_bounded_and_schema_valid():
    candidates, evaluations = signals.detect_signals(**_inputs())
    schema = json.loads((ROOT / "schemas/observation-signal.schema.json").read_text())
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    assert len(candidates) == 19
    assert {item["notification_level"] for item in candidates} <= {"INFO", "WATCH"}
    assert sum(item["notification_level"] == "WATCH" for item in candidates) == 4
    assert len({item["signal_id"] for item in candidates}) == len(candidates)
    assert all(not list(validator.iter_errors(item)) for item in candidates)
    assert all(
        item["state"] in {"evaluated", "insufficient_data", "not_comparable"}
        for item in evaluations
    )


def test_metr_series_keep_benchmark_and_success_probability_separate():
    inputs = _inputs()
    candidates, _ = signals.detect_signals(**inputs)
    metr = [item for item in candidates if item["indicator_id"] == "metr_time_horizon"]
    assert {(item["title"].split()[1], item["title"].split()[2]) for item in metr} == {
        ("TH1.0", "p50"),
        ("TH1.0", "p80"),
        ("TH1.1", "p50"),
        ("TH1.1", "p80"),
    }
    assert all(item["notification_level"] == "INFO" for item in metr)  # stale official releases
    assert all("連続自律稼働時間ではありません" in item["uncertainty"] for item in metr)


def test_cpi_only_compares_same_calendar_month_and_revision():
    inputs = _inputs()
    candidates, _ = signals.detect_signals(**inputs)
    cpi = [item for item in candidates if item["rule_id"] == "cpi-year-over-year"]
    assert len(cpi) == 5
    assert all(item["comparison_period"]["to"] == "2026-10" for item in cpi)
    assert all(item["comparison_period"]["from"] == "2025-10" for item in cpi)
    assert all(item["hypothesis_links"] for item in cpi)
    assert all(
        link["relation"] == "contextual" for item in cpi for link in item["hypothesis_links"]
    )


def test_failed_collector_is_data_quality_only_and_idempotent():
    inputs = _inputs()
    inputs["collector_status"] = {"japan_cpi": "failure"}
    inputs["workflow_run_id"] = "12345"
    first, _ = signals.detect_signals(**inputs)
    failed = next(item for item in first if item["rule_id"] == "collector-fetch-failure")
    assert failed["category"] == "data_quality"
    assert failed["hypothesis_links"] == []
    assert failed["observation_ids"] == []
    assert failed["event_references"] == ["workflow_run:12345"]
    second_run = dict(inputs, workflow_run_id="67890")
    again, _ = signals.detect_signals(**second_run)
    second_failure = next(item for item in again if item["rule_id"] == "collector-fetch-failure")
    assert second_failure["signal_id"] == failed["signal_id"]
    history = {"signals": []}
    assert len(signals.append_new_signals(history, first)) == len(first)
    assert signals.append_new_signals(history, first) == []


def test_collector_status_coverage_does_not_change_on_successful_subset():
    inputs = _inputs()
    inputs["collector_status"] = {
        "metr": "success",
        "japan_cpi": "success",
        "japan_labor": "success",
    }
    _, three = signals.detect_signals(**inputs)
    inputs["collector_status"] = {"world_bank": "success", "gini": "success"}
    _, two = signals.detect_signals(**inputs)
    def evaluation(rows):
        return next(row for row in rows if row["rule_id"] == "collector-fetch-failure")

    assert evaluation(three) == evaluation(two)


def test_run_dry_run_has_no_filesystem_side_effects(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "schemas", tmp_path / "schemas")
    shutil.copytree(ROOT / "config", tmp_path / "config")
    (tmp_path / "data/observations").mkdir(parents=True)
    (tmp_path / "data/signals").mkdir(parents=True)
    for name in signals.OBSERVATION_FILES:
        (tmp_path / "data/observations" / name).write_text("[]\n")
    (tmp_path / "data/observations/metr_time_horizons.json").write_text("[]\n")
    (tmp_path / "data/signals/history.json").write_text(
        '{"schema_version":"1.0.0","ruleset_version":"1.0.0","signals":[]}\n'
    )
    (tmp_path / "data/signals/rule-status.json").write_text(
        '{"schema_version":"1.0.0","ruleset_version":"1.0.0","rule_evaluations":[]}\n'
    )
    before = {p: p.read_bytes() for p in (tmp_path / "data/signals").iterdir()}
    monkeypatch.setattr(signals, "ROOT", tmp_path)
    report = signals.run_detection(apply=False, as_of=date(2026, 12, 5))
    assert report["mode"] == "dry_run"
    assert all(p.read_bytes() == body for p, body in before.items())
    assert {p.name for p in (tmp_path / "data/signals").iterdir()} == {p.name for p in before}


def test_data_quality_events_do_not_claim_social_direction():
    inputs = _inputs()
    inputs["collector_status"] = {"world_bank": "failure"}
    candidates, _ = signals.detect_signals(**inputs)
    event = next(item for item in candidates if item["rule_id"] == "collector-fetch-failure")
    assert event["direction"] == "failure"
    assert event["notification_level"] == "INFO"
    assert event["hypothesis_links"] == []


def test_reviews_are_append_only_and_idempotent(tmp_path, monkeypatch):
    (tmp_path / "schemas").mkdir()
    shutil.copy(ROOT / "schemas/signal-reviews.schema.json", tmp_path / "schemas")
    (tmp_path / "data/signals").mkdir(parents=True)
    (tmp_path / "data/signals/history.json").write_text(
        json.dumps({"signals": [{"signal_id": "sig_" + "a" * 24}]})
    )
    review_path = tmp_path / "data/signals/reviews.json"
    review_path.write_text('{"schema_version":"1.0.0","events":[]}\n')
    monkeypatch.setattr(signal_reviews, "ROOT", tmp_path)
    original = (tmp_path / "data/signals/history.json").read_bytes()
    event, created = signal_reviews.append_review(
        "sig_" + "a" * 24,
        event_type="review",
        decision="reviewed",
        reviewer="human",
        notes="一次資料と測定条件を確認",
        reviewed_at="2026-12-05T00:00:00Z",
    )
    assert created is True
    assert (
        signal_reviews.append_review(
            "sig_" + "a" * 24,
            event_type="review",
            decision="reviewed",
            reviewer="human",
            notes="一次資料と測定条件を確認",
            reviewed_at="2026-12-05T00:00:00Z",
        )[1]
        is False
    )
    assert json.loads(review_path.read_text())["events"][0]["event_id"] == event["event_id"]
    assert (tmp_path / "data/signals/history.json").read_bytes() == original


def test_review_correction_requires_superseding_signal(tmp_path, monkeypatch):
    (tmp_path / "schemas").mkdir()
    shutil.copy(ROOT / "schemas/signal-reviews.schema.json", tmp_path / "schemas")
    (tmp_path / "data/signals").mkdir(parents=True)
    (tmp_path / "data/signals/history.json").write_text(
        json.dumps({"signals": [{"signal_id": "sig_" + "a" * 24}]})
    )
    monkeypatch.setattr(signal_reviews, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="correction events"):
        signal_reviews.append_review(
            "sig_" + "a" * 24,
            event_type="correction",
            decision="corrected",
            reviewer="human",
            notes="訂正",
        )


@pytest.mark.parametrize(
    "path",
    [
        "schemas/observation-signal.schema.json",
        "schemas/signal-history.schema.json",
        "schemas/signal-reviews.schema.json",
        "schemas/signal-rule-status.schema.json",
        "schemas/signal-rules.schema.json",
    ],
)
def test_signal_schemas_are_valid_json(path):
    json.loads((ROOT / path).read_text(encoding="utf-8"))

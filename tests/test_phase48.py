from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from pipeline.collectors.japan_cpi import collect as collect_cpi
from pipeline.collectors.japan_cpi import normalize as normalize_cpi
from pipeline.manual_updates import load_registry
from pipeline.milestone_candidates import merge_queue
from pipeline.milestone_digest import build_digest, stable_candidate_id


def candidate(number: int, importance: str = "unknown") -> dict:
    return {
        "title": f"Candidate {number}",
        "source_url": f"https://example.gov/item/{number}",
        "source_id": "official_feed",
        "source_date": f"2026-12-{(number % 28) + 1:02d}",
        "candidate_domains": ["energy" if number % 2 else "work"],
        "tentative_importance": importance,
        "importance_reason": "unverified test classification",
        "review_status": "pending_review",
    }


def test_digest_is_stable_bounded_and_carries_candidates_forward():
    rows = [candidate(i, "high" if i < 4 else "unknown") for i in range(17)]
    first = build_digest(rows, "2026-12-05T00:00:00Z")
    second = build_digest(rows, "2026-12-05T00:00:00Z")
    assert first == second
    assert first["candidate_count"] == 17
    assert first["selected_count"] == 10
    assert len(first["priority_review"]) == 3
    assert first["deferred_count"] == 7
    carried = first["review_items"] + first["retained_for_next"]
    assert len({r["candidate_id"] for r in carried}) == 17
    assert all(r["review_status"] == "pending_review" for r in first["review_items"])
    assert first["side_effects"] == {"issues_created": 0, "milestones_published": 0}
    selected_ids = {item["candidate_id"] for item in first["review_items"]}
    next_queue = [
        {**row, "last_digest_at": "2026-12-05T00:00:00Z"}
        if stable_candidate_id(row) in selected_ids else row
        for row in rows
    ]
    next_week = build_digest(next_queue, "2026-12-12T00:00:00Z")
    # Ten candidates per week means three of this week's ten must be repeated
    # while only seven never-seen candidates remain; priority order can resurface them.
    assert len({r["candidate_id"] for r in first["review_items"]}
               & {r["candidate_id"] for r in next_week["review_items"]}) == 3


def test_digest_preserves_reviewed_records_and_legacy_ids():
    legacy = {"title": "old", "url": "https://example.gov/old", "source_id": "legacy"}
    candidate_id = stable_candidate_id(legacy)
    legacy["candidate_id"] = candidate_id
    refreshed = {**legacy, "source_date": "2026-12-01", "retrieved_at": "now"}
    enriched = merge_queue([legacy], [refreshed])[0][0]
    assert enriched["candidate_id"] == candidate_id
    assert enriched["review_status"] == "pending_review"
    assert enriched["source_date_type"] == "legacy_published_at_semantics_unknown"
    reviewed = {**enriched, "review_status": "reviewed_keep", "reviewed_by": "human"}
    merged, _ = merge_queue([reviewed], [{**legacy, "source_date": "2026-12-02"}])
    assert merged[0]["review_status"] == "reviewed_keep"
    assert merged[0]["reviewed_by"] == "human"


def test_manual_update_deadline_status_is_date_based_and_validated(tmp_path):
    path = tmp_path / "registry.json"
    path.write_text(json.dumps({"indicators": [
        {"indicator_id": "due", "last_checked": "2026-12-01", "next_check_due": "2026-12-05"},
        {"indicator_id": "future", "last_checked": "2026-12-01", "next_check_due": "2026-12-06"},
    ]}))
    rows = load_registry(path, date(2026, 12, 5))
    assert [row["overdue"] for row in rows] == [False, False]
    assert load_registry(path, date(2026, 12, 6))[0]["overdue"] is True


def test_manual_update_registry_has_no_duplicate_ids():
    rows = load_registry(Path("config/manual_update_registry.json"), date(2026, 12, 5))
    assert len(rows) >= 8
    assert len({row["indicator_id"] for row in rows}) == len(rows)


def test_every_manual_indicator_has_a_deadline_record():
    catalog = json.loads(Path("config/indicators.json").read_text())
    manual_ids = {row["id"] for row in catalog["indicators"] if row["update_mode"] == "manual"}
    registry_ids = {
        row["indicator_id"]
        for row in load_registry(Path("config/manual_update_registry.json"), date(2026, 12, 5))
    }
    assert manual_ids == registry_ids


def test_cpi_csv_normalization_uses_official_categories_and_period():
    # Minimal fixture from the observed official 2025-base CSV layout: six
    # metadata/header rows followed by rows keyed YYYYMM; CP932, no BOM.
    rows = [
        ["類・品目", "食料", "住居", "光熱・水道", "保健医療", "交通・通信"],
        ["Group/Item", "Food", "Housing", "Fuel, light & water charges",
         "Medical care", "Transportation & communication"],
        ["類・品目符号(Group/Item code)", "0002", "0045", "0054", "0107", "0111"],
        ["含類総連番(Serial number)", "001", "002", "003", "004", "005"],
        ["ウエイト(Weight)", "1", "1", "1", "1", "1"],
        ["ウエイト１万分比(Weight per 10000)", "1", "1", "1", "1", "1"],
        ["202501", "99.010", "99.587", "102.217", "98.702", "98.777"],
        ["202610", "104.299", "101.415", "100.375", "103.550", "103.857"],
    ]
    payload = "\r\n".join(",".join(row) for row in rows).encode("cp932")
    records = normalize_cpi(payload, "2026-12-05T00:00:00Z")
    assert len(records) == 10
    assert {row.observation_period for row in records} == {"2025-01", "2026-10"}
    assert {row.unit for row in records} == {"index (2025=100)"}
    assert all(row.published_at is None for row in records)
    food_latest = next(
        row.value for row in records
        if row.indicator_id == "cpi_food" and row.observation_period == "2026-10"
    )
    assert food_latest == 104.299


def test_cpi_failed_download_preserves_existing_file(tmp_path):
    output = tmp_path / "cpi.json"
    original = '[{"observation_id":"existing","revision":1}]\n'
    output.write_text(original)
    try:
        collect_cpi(output, fetcher=lambda _url: b"unrecognized source format")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid CSV must fail")
    assert output.read_text() == original


def test_cpi_collection_is_idempotent_after_history_append(tmp_path):
    rows = [
        ["類・品目", "食料", "住居", "光熱・水道", "保健医療", "交通・通信"],
        ["Group/Item", "Food", "Housing", "Fuel, light & water charges",
         "Medical care", "Transportation & communication"],
        ["類・品目符号(Group/Item code)", "0002", "0045", "0054", "0107", "0111"],
        ["含類総連番(Serial number)", "001", "002", "003", "004", "005"],
        ["ウエイト(Weight)", "1", "1", "1", "1", "1"],
        ["ウエイト１万分比(Weight per 10000)", "1", "1", "1", "1", "1"],
        ["202501", "99.010", "99.587", "102.217", "98.702", "98.777"],
        ["202610", "104.299", "101.415", "100.375", "103.550", "103.857"],
    ]
    payload = "\r\n".join(",".join(row) for row in rows).encode("cp932")
    output = tmp_path / "cpi.json"
    assert collect_cpi(output, lambda _url: payload, "2026-12-05T00:00:00Z") == 10
    assert collect_cpi(output, lambda _url: payload, "2026-12-06T00:00:00Z") == 0
    assert len(json.loads(output.read_text())) == 10


def test_issue_draft_generation_never_calls_github_write_api(monkeypatch):
    import pipeline.milestone_candidates as candidates

    def forbidden(*_args, **_kwargs):
        raise AssertionError("dry-run must not call the GitHub API")

    monkeypatch.setattr(candidates, "_github_api", forbidden)
    record = candidate(1)
    record["candidate_id"] = stable_candidate_id(record)
    report = candidates.dry_run([record])
    assert report["dry_run"] is True
    assert len(report["issue_drafts"]) == 1
    assert report["weekly_digest"]["side_effects"]["issues_created"] == 0

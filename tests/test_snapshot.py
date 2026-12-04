import json
from datetime import UTC, datetime
from pathlib import Path

from pipeline.snapshot import append_snapshot, build_snapshot


def repository_data() -> tuple[list[dict], dict, dict, Path]:
    root = Path(__file__).parents[1]
    observations = json.loads((root / "data/observations/world_bank.json").read_text())
    indicators = json.loads((root / "config/indicators.json").read_text())
    scoring = json.loads((root / "config/scoring.json").read_text())
    schema = root / "schemas/snapshot.schema.json"
    return observations, indicators, scoring, schema


def test_snapshot_keeps_scores_unavailable_and_records_freshness() -> None:
    observations, indicators, scoring, _ = repository_data()
    snapshot = build_snapshot(
        observations,
        indicators,
        scoring,
        "2026-12",
        datetime(2026, 12, 4, tzinfo=UTC),
    )

    world = next(region for region in snapshot["regions"] if region["region"] == "WLD")
    assert world["ati"] is None
    assert world["ati_unavailable_reason"]
    assert world["axis_scores"]["technical"]["score"] is None
    assert world["axis_scores"]["technical"]["coverage"] is None
    assert world["axis_scores"]["technical"]["unavailable_reason"]
    assert world["scoring_observation_ids"] == []
    assert len(world["observation_freshness"]) == 3
    assert {item["status"] for item in world["observation_freshness"]} == {"fresh"}


def test_snapshot_history_is_append_only_and_idempotent(tmp_path: Path) -> None:
    observations, indicators, scoring, schema = repository_data()
    timestamp = datetime(2026, 12, 4, tzinfo=UTC)
    first = build_snapshot(observations, indicators, scoring, "2026-12", timestamp)
    path = tmp_path / "2026-12.json"

    assert append_snapshot(path, first, schema) is True
    assert append_snapshot(path, first, schema) is False
    history = json.loads(path.read_text(encoding="utf-8"))
    assert [item["snapshot_id"] for item in history] == [first["snapshot_id"]]

    corrected = [dict(item) for item in observations]
    revised = dict(corrected[0])
    revised["revision"] = 2
    revised["observation_id"] = revised["observation_id"].replace(":r1", ":r2")
    revised["value"] = revised["value"] - 0.1
    corrected.append(revised)
    second = build_snapshot(corrected, indicators, scoring, "2026-12", timestamp)

    assert second["snapshot_id"] != first["snapshot_id"]
    assert append_snapshot(path, second, schema) is True
    history = json.loads(path.read_text(encoding="utf-8"))
    assert len(history) == 2
    assert history[0]["snapshot_id"] == first["snapshot_id"]
    assert history[1]["snapshot_id"] == second["snapshot_id"]

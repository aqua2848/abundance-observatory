import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from jsonschema import Draft202012Validator

from pipeline import signals, snapshot

ROOT = Path(__file__).resolve().parents[1]


def _git(path: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=path, text=True).strip()


def test_synthetic_observation_change_validates_and_pushes_only_in_isolated_repo(tmp_path):
    """Exercise the change path without writing synthetic data into public repo data."""
    original = (ROOT / "data/observations/world_bank.json").read_bytes()
    observations = json.loads(original)
    observations[0] = {**observations[0], "value": observations[0]["value"] + 0.01}
    catalog = json.loads((ROOT / "config/indicators.json").read_text())
    scoring_config = json.loads((ROOT / "config/scoring.json").read_text())

    generated_snapshot = snapshot.build_snapshot(
        observations,
        catalog,
        scoring_config,
        "2026-12",
        calculated_at=datetime(2026, 12, 5, tzinfo=UTC),
    )
    snapshot._validate(generated_snapshot, ROOT / "schemas/snapshot.schema.json")

    inputs = {
        "observations": [
            row
            for name in signals.OBSERVATION_FILES
            for row in json.loads((ROOT / "data/observations" / name).read_text())
        ],
        "metr": json.loads((ROOT / "data/observations/metr_time_horizons.json").read_text()),
        "prices": json.loads((ROOT / "config/inference_prices.json").read_text()),
        "manual_registry": json.loads((ROOT / "config/manual_update_registry.json").read_text()),
        "rules_payload": json.loads((ROOT / "config/signal_rules.json").read_text()),
        "as_of": datetime(2026, 12, 5).date(),
        "detected_at": "2026-12-05T00:00:00Z",
    }
    food = next(
        row
        for row in inputs["observations"]
        if row.get("indicator_id") == "cpi_food"
        and row.get("observation_period") == "2026-10"
        and row.get("status") == "observed"
    )
    food["value"] += 1.0
    candidates, _ = signals.detect_signals(**inputs)
    changed = next(
        row
        for row in candidates
        if row["rule_id"] == "cpi-year-over-year" and row["indicator_id"] == "cpi_food"
    )
    signal_schema = json.loads((ROOT / "schemas/observation-signal.schema.json").read_text())
    Draft202012Validator(signal_schema).validate(changed)

    bare = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    _git(tmp_path, "init", "--bare", str(bare))
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.name", "Isolated integration test")
    _git(repo, "config", "user.email", "test@example.invalid")
    (repo / "data/snapshots").mkdir(parents=True)
    (repo / "data/signals").mkdir(parents=True)
    history = {"schema_version": "1.0.0", "ruleset_version": "1.0.0", "signals": [changed]}
    history_schema = json.loads((ROOT / "schemas/signal-history.schema.json").read_text())
    Draft202012Validator(history_schema).validate(history)
    (repo / "data/snapshots/2026-12.json").write_text(json.dumps([generated_snapshot]))
    (repo / "data/signals/history.json").write_text(json.dumps(history))
    _git(repo, "add", "data")
    _git(repo, "commit", "-m", "synthetic isolated publish-path test")
    _git(repo, "remote", "add", "origin", str(bare))
    _git(repo, "push", "origin", "main")
    published = _git(
        tmp_path,
        "--git-dir",
        str(bare),
        "show",
        "refs/heads/main:data/signals/history.json",
    )
    assert changed["signal_id"] in published
    assert (ROOT / "data/observations/world_bank.json").read_bytes() == original

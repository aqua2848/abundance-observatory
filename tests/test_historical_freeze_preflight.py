from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.historical_archive_freeze import finalize


@pytest.mark.parametrize(
    ("validation", "message"),
    [
        (
            {
                "run_id": "run-a",
                "status": "PASS",
                "execution_commit": "b" * 40,
                "regression_results": {"run_id": "run-a"},
            },
            "execution commit",
        ),
        (
            {
                "run_id": "run-a",
                "status": "PASS",
                "execution_commit": "a" * 40,
                "regression_results": {"run_id": "run-b"},
            },
            "regression evidence run ID",
        ),
    ],
)
def test_strict_freeze_rejects_unbound_validation_before_publication(
    tmp_path: Path, validation: dict, message: str
) -> None:
    run = tmp_path / "run-a"
    run.mkdir()
    (run / "validation").mkdir()
    (run / "validation/final.json").write_text(json.dumps(validation), encoding="utf-8")
    registry = tmp_path / "registry" / "run-a.json"
    registry.parent.mkdir()

    with pytest.raises(ValueError, match=message):
        finalize(
            run,
            registry,
            phase="8D-4C2",
            repository_commit="a" * 40,
            predecessor_run_id=None,
            schema_methodology_version="test",
            validation_status="PASS",
            validation_artifact="validation/final.json",
            execution_commit="a" * 40,
            strict_execution_binding=True,
        )

    assert not registry.exists()
    assert not (run / "SHA256SUMS").exists()

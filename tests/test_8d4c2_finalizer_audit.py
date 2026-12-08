from __future__ import annotations

import hashlib
from pathlib import Path

from scripts.finalize_8d4c2_review import audit_run_payload


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_audit_accepts_legacy_absolute_paths_contained_in_run(tmp_path: Path) -> None:
    run = tmp_path / "legacy-run"
    run.mkdir()
    artifact = run / "reports" / "report.json"
    artifact.parent.mkdir()
    artifact.write_text("{}\n", encoding="utf-8")
    sums = run / "SHA256SUMS"
    sums.write_text(f"{_sha(artifact)}  {artifact}\n", encoding="utf-8")

    result = audit_run_payload(run, _sha(sums), 1)

    assert result["status"] == "PASS"
    assert result["entry_count"] == 1


def test_audit_rejects_absolute_path_outside_run(tmp_path: Path) -> None:
    run = tmp_path / "run"
    run.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("not part of run\n", encoding="utf-8")
    sums = run / "SHA256SUMS"
    sums.write_text(f"{_sha(outside)}  {outside}\n", encoding="utf-8")

    result = audit_run_payload(run, _sha(sums), 1)

    assert result["status"] == "FAIL"
    assert any("absolute path escapes run" in error for error in result["errors"])

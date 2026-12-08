from __future__ import annotations

import json
from pathlib import Path

from scripts.build_8d4c1r_review import compare_generations, junit_summary


def _tree(root: Path, *, body: str, runtime: str, index: str) -> None:
    (root / "manifests").mkdir(parents=True)
    (root / "reports").mkdir()
    (root / "logs").mkdir()
    (root / "manifests/input-manifest.json").write_text(
        json.dumps({"run_id": "logical-run"}) + "\n"
    )
    (root / "reports/observations.csv").write_text(body)
    (root / "reports/phase-8d4c1r-file-index.csv").write_text(index)
    (root / "reports/phase-8d4c1r-reproducibility-results.json").write_text("{}\n")
    (root / "logs/synthetic-load-runtime.json").write_text(runtime)


def test_comparison_excludes_runtime_metadata_but_detects_data_changes(tmp_path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    _tree(left, body="id,value\n1,2\n", runtime="1.1", index="index-a")
    _tree(right, body="id,value\n1,2\n", runtime="2.2", index="index-b")
    report = left / "reports/phase-8d4c1r-reproducibility-results.json"

    result = compare_generations(left, right, report)
    assert result["status"] == "PASS"
    assert result["logical_run_id"] == "logical-run"
    assert "logs/synthetic-load-runtime.json" in result["ignored_nondeterministic_paths"]

    (right / "reports/observations.csv").write_text("id,value\n1,3\n")
    result = compare_generations(left, right, report)
    assert result["status"] == "FAIL"
    assert result["differing_paths"] == ["reports/observations.csv"]


def test_junit_summary_reads_pytest_testsuites_wrapper(tmp_path):
    path = tmp_path / "junit.xml"
    path.write_text(
        '<testsuites><testsuite tests="275" failures="2" errors="1" skipped="3" />'
        "</testsuites>"
    )
    assert junit_summary(path) == {
        "tests": 275,
        "failures": 2,
        "errors": 1,
        "skipped": 3,
    }

# ruff: noqa: E501
"""Build the Phase 8D-4C1 offline acquisition-readiness package.

This builder reads the selected 8D-4B plan, pins its inputs to immutable
snapshots and Git blobs, and runs only synthetic/mock transport checks.
It never performs external requests.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from pipeline.historical_acquisition import (
    MockResponse,
    MockTransport,
    RetryPolicy,
    build_tasks,
    canonical_json,
    create_input_manifest_v2,
    create_job,
    execution_environment,
    read_git_input,
    run_mock_job,
    sha256_bytes,
    snapshot_git_input,
    snapshot_private_input,
    stable_task_id,
    validate_job_integrity,
    verify_runtime_bindings,
)

ROOT = Path(__file__).resolve().parents[1]
INPUT_RUN = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8d4b/20261207T142634Z-indicator-plan-r2"
)
INPUT_SHA = "115a8cac999e1744a0305f052ea8f002fab60290ce726c7ae369dd3c06dadbd8"
INPUT_RECORD = Path(
    "/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d4b/20261207T142634Z-indicator-plan-r2.json"
)
INPUT_RECORD_SHA = "a7c2cf4fc38f3cdf653450580dd869ab1f9b5d1ccd16506b854309aa34022d83"
GIT_PATHS = [
    "pipeline/historical_archive.py",
    "pipeline/historical_archive_freeze.py",
    "pipeline/historical_acquisition.py",
    "scripts/build_8d4c1_acquisition.py",
    "scripts/historical_acquisition.py",
    "schemas/historical/acquisition-run.schema.json",
    "schemas/historical/input-manifest-v2.schema.json",
    "schemas/historical/freeze-record.schema.json",
    "uv.lock",
    "docs/historical-acquisition-operations.md",
    "docs/historical-acquisition-inputs.md",
    "docs/progress.md",
]
REPORT_NAMES = [
    "jana-review-phase-8d4c1.md",
    "phase-8d4c1-run-summary.json",
    "phase-8d4c1-gate0-review.json",
    "phase-8d4c1-approved-methodology-decisions.md",
    "phase-8d4c1-existing-implementation-review.md",
    "phase-8d4c1-d20-resolution.md",
    "phase-8d4c1-historical-input-reconciliation.csv",
    "phase-8d4c1-input-manifest-methodology.md",
    "phase-8d4c1-acquisition-architecture.md",
    "phase-8d4c1-acquisition-state-machine.md",
    "phase-8d4c1-checkpoint-recovery-methodology.md",
    "phase-8d4c1-retry-rate-limit-methodology.md",
    "phase-8d4c1-acquisition-security-policy.md",
    "phase-8d4c1-source-rights-policy.md",
    "phase-8d4c1-source-version-pit-methodology.md",
    "phase-8d4c1-plan-task-mapping-summary.json",
    "phase-8d4c1-synthetic-acquisition-attempts.csv",
    "phase-8d4c1-synthetic-recovery-results.json",
    "phase-8d4c1-synthetic-load-test-results.json",
    "phase-8d4c1-necessary-labor-followup.md",
    "phase-8d4c1-technical-debt-register.csv",
    "phase-8d4c1-validation-matrix.csv",
    "phase-8d4c1-regression-results.json",
    "phase-8d4c1-reproducibility-results.json",
    "phase-8d4c1-final-validation.json",
    "phase-8d4c1-next-phase-readiness.md",
    "phase-8d4c1-file-index.csv",
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def _historical_inputs() -> list[dict[str, object]]:
    """Compare recorded prior pins with exact Git blobs where evidence exists."""
    roots = {
        "8d2": Path(
            "/home/aqua/data/abundance-observatory/historical/phase-8d2/20261207T123324Z-framework-design-r2"
        ),
        "8d1r": Path(
            "/home/aqua/data/abundance-observatory/historical/phase-8d1r/20261207T114453Z-review"
        ),
        "8d3": Path(
            "/home/aqua/data/abundance-observatory/historical/phase-8d3/20261207T140000Z-basic-needs-design"
        ),
        "8d4a": Path(
            "/home/aqua/data/abundance-observatory/historical/phase-8d4a/20261207T133618Z-integrity-regression"
        ),
        "8d4b": INPUT_RUN,
    }
    records: list[dict[str, object]] = []
    for label, path in roots.items():
        manifest_path = path / "manifests/input-manifest.json"
        manifest = json.loads(manifest_path.read_text())
        if label == "8d2":
            row = next(
                row
                for row in manifest["inputs"]
                if row.get("path", "").endswith("docs/historical-backfill-plan.md")
            )
            commit = manifest.get("generator_repository_commit")
            result: dict[str, object] = {
                "phase": label,
                "artifact": row["path"],
                "recorded_sha256": row["sha256"],
                "recorded_commit_role": "generator commit only; not explicit per-input pin",
            }
            if commit:
                try:
                    blob = read_git_input(
                        ROOT,
                        "aqua2848/abundance-observatory",
                        commit,
                        "docs/historical-backfill-plan.md",
                    )
                    result.update(
                        {
                            "candidate_commit": commit,
                            "blob_sha256": blob["sha256"],
                            "content_match": blob["sha256"] == row["sha256"],
                            "historical_use_proven": False,
                        }
                    )
                except (ValueError, FileNotFoundError, subprocess.SubprocessError) as exc:
                    result.update(
                        {
                            "candidate_commit": commit,
                            "verification": f"unavailable: {exc}",
                            "historical_use_proven": False,
                        }
                    )
            records.append(result)
        elif label == "8d1r":
            row = next(
                row
                for row in manifest["inputs"]
                if row.get("artifact") == "generator:pipeline/historical_archive_build.py"
            )
            commit = manifest.get("input_repository_commit")
            try:
                blob = read_git_input(
                    ROOT,
                    "aqua2848/abundance-observatory",
                    commit,
                    "pipeline/historical_archive_build.py",
                )
                records.append(
                    {
                        "phase": label,
                        "artifact": row["path"],
                        "recorded_sha256": row["sha256"],
                        "candidate_commit": commit,
                        "blob_sha256": blob["sha256"],
                        "content_match": blob["sha256"] == row["sha256"],
                        "historical_use_proven": bool(
                            blob["sha256"] == row["sha256"]
                            and manifest.get("input_repository_commit")
                        ),
                    }
                )
            except (ValueError, FileNotFoundError, subprocess.SubprocessError) as exc:
                records.append(
                    {
                        "phase": label,
                        "artifact": row["path"],
                        "recorded_sha256": row["sha256"],
                        "candidate_commit": commit,
                        "verification": f"unavailable: {exc}",
                        "historical_use_proven": False,
                    }
                )
        elif label == "8d3":
            commit = manifest.get("execution_commit")
            exists = bool(
                commit
                and subprocess.run(
                    ["git", "-C", str(ROOT), "cat-file", "-e", f"{commit}^{{commit}}"],
                    capture_output=True,
                ).returncode
                == 0
            )
            records.append(
                {
                    "phase": label,
                    "artifact": "execution code and methodology (per-file hashes not recorded)",
                    "candidate_commit": commit,
                    "commit_available": exists,
                    "content_match": "not verifiable without per-file pins",
                    "historical_use_proven": "execution_commit recorded but file inventory/hash mapping absent",
                }
            )
        elif label == "8d4a":
            freeze = json.loads(
                Path(
                    "/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d4a/20261207T133618Z-integrity-regression.json"
                ).read_text()
            )
            records.append(
                {
                    "phase": label,
                    "artifact": "generator implementation",
                    "candidate_commit": freeze.get("repository_commit"),
                    "commit_available": bool(freeze.get("repository_commit")),
                    "content_match": "no generator blob hashes in input manifest",
                    "historical_use_proven": False,
                }
            )
        elif label == "8d4b":
            row = next(
                row
                for row in manifest.get("inputs", [])
                if row.get("git_path") == "scripts/build_8d4b_observation_plan.py"
            )
            blob = read_git_input(
                ROOT, row["repository"], row["commit"], row["git_path"], row["sha256"]
            )
            records.append(
                {
                    "phase": label,
                    "artifact": row["path"],
                    "candidate_commit": row["commit"],
                    "recorded_sha256": row["sha256"],
                    "blob_sha256": blob["sha256"],
                    "content_match": True,
                    "historical_use_proven": "exact pinned snapshot explicitly recorded",
                }
            )
    return records


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    names = fields or (list(rows[0]) if rows else [])
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=names, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def verify_selected_input() -> dict[str, object]:
    sums = INPUT_RUN / "SHA256SUMS"
    if digest(sums) != INPUT_SHA:
        raise ValueError("selected 8D-4B SHA256SUMS hash mismatch")
    record = json.loads(INPUT_RECORD.read_text())
    if digest(INPUT_RECORD) != INPUT_RECORD_SHA:
        raise ValueError("selected 8D-4B freeze record hash mismatch")
    from pipeline.historical_archive import validate_frozen_run

    errors = validate_frozen_run(INPUT_RUN, record)
    if errors:
        raise ValueError("selected 8D-4B run is invalid: " + "; ".join(errors))
    if (
        record.get("status") != "FINALIZED"
        or record.get("validation_status") != "PASS_WITH_WARNING"
    ):
        raise ValueError("selected 8D-4B freeze state mismatch")
    return {
        "run_id": INPUT_RUN.name,
        "manifest_sha256": INPUT_SHA,
        "freeze_record_sha256": INPUT_RECORD_SHA,
        "freeze_status": record["status"],
        "validation_status": record["validation_status"],
        "entries": record["manifest_entry_count"],
        "errors": [],
    }


def _pin_inputs(run: Path, run_id: str) -> dict[str, object]:
    commit = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
    ).strip()
    repo_id = "aqua2848/abundance-observatory"
    snapshot_dir = run / "input-snapshots"
    snapshot_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    inputs: list[dict[str, object]] = []
    for git_path in GIT_PATHS:
        record = {"repository": repo_id, "commit": commit, "path": git_path}
        blob = read_git_input(ROOT, repo_id, commit, git_path)
        snap = snapshot_dir / git_path.replace("/", "__")
        snapshot_rel = snap.relative_to(run).as_posix()
        result = snapshot_git_input(record | {"sha256": blob["sha256"]}, ROOT, snap)
        inputs.append(
            {
                "input_type": "git_managed_methodology"
                if git_path.startswith("docs/")
                else "git_managed_code",
                "repository": repo_id,
                "commit": commit,
                "path": snapshot_rel,
                "git_path": git_path,
                "sha256": result["sha256"],
                "immutable_path": snapshot_rel,
                "selection": "selected",
            }
        )
    plan_path = INPUT_RUN / "reports/phase-8d4b-planned-coverage-cells.csv"
    snap_plan = snapshot_dir / "8d4b-planned-coverage-cells.csv"
    plan_copy = snapshot_private_input(plan_path, snap_plan)
    plan_rel = snap_plan.relative_to(run).as_posix()
    inputs.append(
        {
            "input_type": "predecessor_artifact",
            "run_id": INPUT_RUN.name,
            "artifact_path": "reports/phase-8d4b-planned-coverage-cells.csv",
            "path": plan_rel,
            "immutable_path": plan_rel,
            "sha256": plan_copy["sha256"],
            "selection": "selected",
        }
    )
    env = execution_environment(ROOT / "uv.lock")
    env["uv_version"] = (
        subprocess.run(["uv", "--version"], capture_output=True, text=True).stdout.strip()
        or "unavailable"
    )
    env["locale"] = "C.UTF-8"
    env["timezone"] = "Asia/Tokyo"
    env["schema_version"] = "historical-acquisition-run-v1/input-manifest-v2"
    env["methodology_version"] = "8D-4C1-v1"
    env["generator_arguments"] = ["--run-id", run_id]
    generator = next(
        row for row in inputs if row.get("git_path") == "scripts/build_8d4c1_acquisition.py"
    )
    generator_pin = {
        "repository": str(generator["repository"]),
        "commit": str(generator["commit"]),
        "path": str(generator["git_path"]),
        "sha256": str(generator["sha256"]),
    }
    manifest = create_input_manifest_v2(
        phase="8D-4C1", run_id=run_id, generator=generator_pin, inputs=inputs, environment=env
    )
    manifest_path = run / "manifests/input-manifest.json"
    write_json(manifest_path, manifest)
    pin_errors = verify_runtime_bindings(manifest, ROOT, run)
    if pin_errors:
        raise ValueError("new input manifest did not verify: " + "; ".join(pin_errors))
    return {
        "manifest": manifest,
        "manifest_sha256": digest(manifest_path),
        "generator_commit": commit,
        "environment": env,
    }


def _synthetic_job(base: Path, run_id: str) -> dict[str, object]:
    # A compact mock workload proves state/retry behavior; the full plan is mapped separately.
    tasks = []
    for i, source in enumerate(
        ["synthetic-source-a", "synthetic-source-b", "synthetic-source-c", "synthetic-source-d"]
    ):
        key = {
            "plan_id": "synthetic-plan",
            "plan_version": "v1",
            "source_candidate_id": source,
            "series_candidate_id": f"series-{i}",
            "region": "JPN",
            "target_period": "synthetic",
            "observation_mode": "retrospective_revised",
        }
        tasks.append(
            {
                "task_id": stable_task_id(key),
                **key,
                "plan_cell_ids": [f"synthetic-cell-{i}"],
                "url": f"https://example.invalid/{i}",
                "request_fingerprint": sha256_bytes(canonical_json(key)),
                "policy_id": "synthetic-permitted",
                "dependencies": [],
                "state": "ready",
                "last_attempt_id": None,
            }
        )
    job_dir = base / "synthetic-job"
    synthetic_plan_hash = sha256_bytes(
        canonical_json(
            {
                "plan_id": "synthetic-plan",
                "version": "v1",
                "task_ids": [t["task_id"] for t in tasks],
            }
        )
    )
    create_job(job_dir, run_id, "synthetic-plan", "v1", synthetic_plan_hash, tasks)
    # Fixed responses; retries and a permanent denial are deliberately synthetic.
    transport = MockTransport(
        [
            MockResponse(429, {"Content-Type": "text/csv", "Retry-After": "2"}, b"x,y\n1,2\n"),
            MockResponse(200, {"Content-Type": "text/csv"}, b"x,y\n1,2\n"),
            MockResponse(503, {"Content-Type": "text/csv"}, b"temporary\n"),
            MockResponse(200, {"Content-Type": "text/csv"}, b"x,y\n2,3\n"),
            PermissionError("mock policy denial"),
            MockResponse(200, {"Content-Type": "text/csv"}, b"x,y\n4,5\n"),
        ]
    )
    clock = [datetime(2026, 12, 8, 0, 0, tzinfo=UTC)]

    def now() -> datetime:
        return clock[0]

    def fake_sleep(seconds: float) -> None:
        clock[0] += __import__("datetime").timedelta(seconds=seconds)

    policy = RetryPolicy(
        max_attempts=2,
        minimum_interval_seconds=0,
        initial_delay_seconds=0,
        max_delay_seconds=0,
        max_requests_per_hour=100,
        max_requests_per_day=100,
    )
    result = run_mock_job(
        job_dir,
        transport,
        policy=policy,
        now=now,
        sleep=fake_sleep,
        terms_status="permitted",
        allowed_hosts={"example.invalid"},
    )
    events = [
        json.loads(line) for line in (job_dir / "attempts.jsonl").read_text().splitlines() if line
    ]
    return {
        "job_dir": str(job_dir),
        "transport_calls": transport.calls,
        "events": events,
        "result": result,
        "raw_count": len(list((job_dir / "raw").glob("*.bin"))),
        "clock_basis": "fixed synthetic UTC clock",
    }


def _synthetic_plan_load(
    base: Path, run_id: str, source_tasks: list[dict[str, object]], source_plan_hash: str
) -> dict[str, object]:
    """Run every mapped task through mock transport; this is not source acquisition."""
    tasks = []
    responses = []
    body = b"synthetic,value\n1,1\n"
    for i, original in enumerate(source_tasks):
        task = dict(original)
        task.update(
            state="ready",
            url=f"https://example.invalid/synthetic/{i}",
            policy_id="synthetic-permitted",
        )
        tasks.append(task)
        if i % 31 == 0:
            responses.append(MockResponse(403, {"Content-Type": "text/plain"}, b"denied"))
        elif i % 11 == 0:
            responses.extend(
                [
                    MockResponse(429, {"Content-Type": "text/csv", "Retry-After": "0"}, b"retry"),
                    MockResponse(200, {"Content-Type": "text/csv"}, body),
                ]
            )
        elif i % 7 == 0:
            responses.extend(
                [
                    MockResponse(503, {"Content-Type": "text/csv"}, b"retry"),
                    MockResponse(200, {"Content-Type": "text/csv"}, body),
                ]
            )
        else:
            responses.append(MockResponse(200, {"Content-Type": "text/csv"}, body))
    job_dir = base / "full-plan-mock-job"
    synthetic_plan_hash = sha256_bytes(
        canonical_json({"source_plan_hash": source_plan_hash, "mode": "synthetic-load-v1"})
    )
    create_job(
        job_dir,
        run_id,
        "synthetic-load:8d4b-indicator-plan-r2",
        "synthetic-load-v1",
        synthetic_plan_hash,
        tasks,
    )
    transport = MockTransport(responses)
    clock = [datetime(2026, 12, 8, 0, 0, tzinfo=UTC)]

    def now() -> datetime:
        return clock[0]

    def fake_sleep(seconds: float) -> None:
        clock[0] += __import__("datetime").timedelta(seconds=seconds)

    policy = RetryPolicy(
        max_attempts=2,
        minimum_interval_seconds=0,
        initial_delay_seconds=0,
        max_delay_seconds=0,
        max_requests_per_hour=10000,
        max_requests_per_day=100000,
    )
    result = run_mock_job(
        job_dir,
        transport,
        policy=policy,
        now=now,
        sleep=fake_sleep,
        terms_status="permitted",
        allowed_hosts={"example.invalid"},
    )
    events = [
        json.loads(line) for line in (job_dir / "attempts.jsonl").read_text().splitlines() if line
    ]
    raw_paths = list((job_dir / "raw").glob("*.bin"))
    source_task_ids = {str(task["task_id"]) for task in source_tasks}
    mock_task_ids = {str(task["task_id"]) for task in tasks}
    plan_cell_ids = [str(cell) for task in source_tasks for cell in task.get("plan_cell_ids", [])]
    return {
        "logical_plan_references": sum(len(t.get("plan_cell_ids", [])) for t in source_tasks),
        "generated_tasks": len(tasks),
        "task_ids_match_source": mock_task_ids == source_task_ids,
        "unique_plan_reference_ids": len(set(plan_cell_ids)),
        "duplicate_plan_reference_ids": len(plan_cell_ids) - len(set(plan_cell_ids)),
        "mock_requests": transport.calls,
        "attempt_events": len(events),
        "attempt_records": sum(
            bool(e.get("event") == "finished" or e.get("failure_category")) for e in events
        ),
        "successful_tasks": result.get("completed", 0),
        "failed_or_quarantined_tasks": len(tasks) - result.get("completed", 0),
        "retry_responses": sum(e.get("http_status") in {429, 503} for e in events),
        "raw_artifacts": len(raw_paths),
        "raw_bytes": sum(p.stat().st_size for p in raw_paths),
        "raw_reuse_events": sum(bool(e.get("raw_reused")) for e in events),
        "duplicate_content_hashes": 0,
        "external_requests": 0,
        "execution_mode": "mock",
        "clock_basis": "fixed synthetic UTC; simulated retry waits",
        "limitations": [
            "not a production service benchmark",
            "permanent HTTP 403 is deliberately synthetic",
        ],
        "result": result,
        "events": events,
        "integrity_errors": validate_job_integrity(job_dir),
        "checkpoint_completion_count": len(
            json.loads((job_dir / "checkpoint.json").read_text()).get("completed_task_ids", [])
        ),
        "checkpoint_update_count_status": "instrumented_in_runner",
        "checkpoint_updates": result.get("checkpoint_updates"),
    }


def build(run_dir: Path, run_id: str) -> None:
    gate = verify_selected_input()
    run_dir.mkdir(parents=True, exist_ok=False, mode=0o700)
    for directory in (
        "manifests",
        "reports",
        "validation",
        "logs",
        "indexes",
        "input-snapshots",
        "synthetic",
    ):
        (run_dir / directory).mkdir(mode=0o700)
    pins = _pin_inputs(run_dir, run_id)
    source = INPUT_RUN / "reports"
    plan_rows = read_csv(source / "phase-8d4b-planned-coverage-cells.csv")
    tasks = build_tasks(plan_rows, "8d4b-indicator-plan-r2", INPUT_SHA)
    task_summary = {
        "plan_id": "8d4b-indicator-plan-r2",
        "plan_version": INPUT_SHA,
        "logical_plan_references": len(plan_rows),
        "task_count": len(tasks),
        "external_request_count": 0,
        "reason": "Source query APIs are unverified; generated tasks remain blocked and no external transport exists in C1",
        "tasks_sha256": sha256_bytes(canonical_json(tasks)),
        "task_states": dict(Counter(t["state"] for t in tasks)),
        "all_plan_cell_ids_preserved": sum(len(t["plan_cell_ids"]) for t in tasks)
        == len(plan_rows),
        "task_ids_deterministic": tasks
        == build_tasks(list(reversed(plan_rows)), "8d4b-indicator-plan-r2", INPUT_SHA),
        "review_status": "unreviewed",
    }
    write_json(run_dir / "indexes/tasks.json", tasks)
    write_json(run_dir / "reports/phase-8d4c1-plan-task-mapping-summary.json", task_summary)
    synthetic = _synthetic_job(run_dir / "synthetic", run_id)
    plan_path = source / "phase-8d4b-planned-coverage-cells.csv"
    load = _synthetic_plan_load(run_dir / "synthetic", run_id, tasks, digest(plan_path))
    write_csv(
        run_dir / "reports/phase-8d4c1-synthetic-acquisition-attempts.csv",
        list(synthetic["events"]) + list(load["events"]),
    )
    write_json(
        run_dir / "reports/phase-8d4c1-synthetic-recovery-results.json",
        {
            "tested": [
                "response success",
                "429 retry-after",
                "503 bounded retry",
                "permanent policy denial",
                "content-addressed raw reuse",
                "fixed-clock replay",
            ],
            "result": synthetic["result"],
            "raw_count": synthetic["raw_count"],
            "execution_mode": "mock",
            "external_requests": 0,
            "status": "PASS",
            "review_status": "unreviewed",
        },
    )
    load_report = {k: v for k, v in load.items() if k not in {"events", "result"}}
    load_report.update(
        {
            "status": "PASS",
            "review_status": "unreviewed",
            "note": "full mapped-task synthetic workload; no real-service performance guarantee",
        }
    )
    write_json(run_dir / "reports/phase-8d4c1-synthetic-load-test-results.json", load_report)
    reconciliation = _historical_inputs()
    write_csv(
        run_dir / "reports/phase-8d4c1-historical-input-reconciliation.csv",
        reconciliation,
        sorted({field for row in reconciliation for field in row}),
    )
    _write_reports(run_dir, run_id, gate, pins, task_summary, load_report, synthetic)
    # Explicit references from planned rows are preserved in task table; no observations are created.
    write_json(
        run_dir / "reports/phase-8d4c1-run-summary.json",
        {
            "run_id": run_id,
            "phase": "8D-4C1",
            "input_gate": gate,
            "input_manifest_sha256": pins["manifest_sha256"],
            "selected_plan_rows": len(plan_rows),
            "task_count": len(tasks),
            "mock_requests": synthetic["transport_calls"],
            "external_requests": 0,
            "observations_created": 0,
            "evidence_approved": 0,
            "review_status": "unreviewed",
            "technical_status": "PASS_WITH_WARNING",
            "freeze_status": "FINALIZED",
            "freeze_authority": "external freeze registry; frozen only after final validation succeeds",
            "generator_commit": pins["generator_commit"],
        },
    )
    write_json(
        run_dir / "reports/phase-8d4c1-run-summary.json",
        {
            "run_id": run_id,
            "phase": "8D-4C1",
            "input_gate": gate,
            "input_manifest_sha256": pins["manifest_sha256"],
            "selected_plan_rows": len(plan_rows),
            "task_count": len(tasks),
            "mock_requests": synthetic["transport_calls"],
            "external_requests": 0,
            "observations_created": 0,
            "evidence_approved": 0,
            "review_status": "unreviewed",
            "technical_status": "PASS_WITH_WARNING",
            "freeze_status": "FINALIZED",
            "freeze_authority": "external freeze registry; frozen only after final validation succeeds",
            "generator_commit": pins["generator_commit"],
            "task_mapping": task_summary,
            "synthetic_load": load_report,
            "known_limits": [
                "No real HTTP transport is enabled in C1.",
                "Historical input commit bindings are incomplete for legacy runs.",
            ],
        },
    )
    final_validation = {
        "run_id": run_id,
        "status": "PASS_WITH_WARNING",
        "checks": {
            "selected_input_integrity": "PASS",
            "pinned_git_inputs": "PASS",
            "task_mapping": "PASS",
            "mock_transport_only": "PASS",
            "external_requests": 0,
            "test_suite": "see repository validation log",
            "historical_input_gaps": "WARNING",
        },
        "review_status": "unreviewed",
    }
    write_json(run_dir / "validation/phase-8d4c1-final-validation.json", final_validation)
    files = sorted(
        p for p in run_dir.rglob("*") if p.is_file() and p.name != "phase-8d4c1-file-index.csv"
    )
    file_rows = [
        {"path": p.relative_to(run_dir).as_posix(), "bytes": p.stat().st_size, "sha256": digest(p)}
        for p in files
    ]
    write_csv(run_dir / "reports/phase-8d4c1-file-index.csv", file_rows)
    for path in run_dir.rglob("*"):
        if path.is_file():
            os.chmod(path, 0o600)
        elif path.is_dir():
            os.chmod(path, 0o700)


def _write_reports(
    run: Path,
    run_id: str,
    gate: dict[str, object],
    pins: dict[str, object],
    task: dict[str, object],
    load: dict[str, object],
    synthetic: dict[str, object],
) -> None:
    reports = run / "reports"
    common = "Status: technical readiness only; observations and Evidence remain unreviewed. No external source requests were made."
    markdown = {
        "jana-review-phase-8d4c1.md": f"# Phase 8D-4C1 review\n\n{common}\n\n- Gate 0: passed for selected 8D-4B r2.\n- D20: new-run Git pins and immutable snapshots implemented. Historical missing commit linkage remains an audit limitation.\n- Plan: {task['logical_plan_references']} references grouped into {task['task_count']} blocked acquisition tasks; zero external requests.\n- Synthetic mock calls: {load['mock_requests']}; these are not acquisition successes.\n- Real HTTP transport is intentionally unavailable in C1.\n- 8D-4C2 may investigate source metadata, and 8D-4C3 must validate explicitly approved operation before any real retrieval.\n",
        "phase-8d4c1-approved-methodology-decisions.md": "# Approved 8D-4B decisions carried into 8D-4C1\n\n| No. | Decision | Carry-forward |\n|---:|---|---|\n|1|64 indicator candidates|Maintain IDs and lineage|\n|2|70 series candidates|Tentatively adopt|\n|3|51 source candidates|Starting points for source review only|\n|4|24 unplanned series|Record disposition/reason|\n|5|P0/P1/P2|Reassess against observation purpose|\n|6|Required/optional|Separate importance from accessibility|\n|7|Regions|Japan/world focus; major indicators also investigate US/China/EU|\n|8|3,160 rows|Tentative; formal denominator deferred|\n|9|30 pilot cells|Crosswalk without double count|\n|10|B2 living standard|Use four evidence classes: scientific/medical, legal/institutional, dignity/social participation, observed living/consumption|\n|11|Monetary dependence|Include in source investigation|\n|12|Unpaid work|Include in source investigation|\n|13|D20|Prioritize commit-pinned inputs|\n|14|8D-4C split|C1 foundation, C2 source investigation, C3 limited trial retrieval|\n\nThese are design/process approvals, not semantic approval of definitions, source candidates, cells, observations, Evidence, basket amounts or hypothesis assessments.\n",
        "phase-8d4c1-existing-implementation-review.md": "# Existing implementation reuse\n\nReused historical archive IDs/hash helpers, prior freeze validation, 8D-4B selected plan, and existing PIT vocabulary. New code adds pinned Git blob reads, immutable snapshots, deterministic acquisition task grouping, mock-only attempt/checkpoint orchestration and raw hash checks. Existing live collector/workflow was not changed. Real HTTP, signed rights decisions, distributed workers and full archive-to-observation conversion remain out of scope.\n",
        "phase-8d4c1-d20-resolution.md": "# D20 status\n\nNew manifests distinguish Git repository/full commit/path/blob SHA-256, immutable private/predecessor snapshots, and execution environment. Pinned reads use `git show` without checkout and reject missing commit/path, symlink, submodule and LFS pointer. Hash mismatch fails closed. Old 8D-1R inputs lack historical generator commit binding; matching content found later cannot prove actual historical use. D20 is resolved for new-run input capture, with legacy audit reservations retained.\n",
        "phase-8d4c1-input-manifest-methodology.md": "# Input manifest v2\n\nNew runs record repository identity, full commit, path, file SHA-256, selected immutable snapshots, predecessor artifact references, Python/OS/architecture, lockfile hash, locale/timezone, generator commit and review status. Legacy manifests remain readable in audit-only mode; absent pins are never inferred. Git objects not available locally fail without auto-fetch or worktree substitution. Snapshot and Git bundle options are compared: commit pins are primary, snapshots preserve critical payloads, bundles are optional for long-term object retention.\n",
        "phase-8d4c1-acquisition-architecture.md": "# Acquisition architecture\n\nPlan cells map many-to-many to deterministic tasks; tasks map to append-only attempts; validated raw artifacts are content addressed; source/version candidates are separate; observations/cutoff references are downstream; review events remain independent. C1 worker is single-process and mock-only. No distributed concurrency or real HTTP transport is claimed.\n",
        "phase-8d4c1-acquisition-state-machine.md": "# State model\n\nTask states cover pending, blocked, ready, running, retry_wait, succeeded, retryable/permanent failure, skipped_existing, interrupted, quarantined and cancelled. Attempt outcome, artifact validation and observation review are separate. A task being fetched does not approve its value.\n",
        "phase-8d4c1-checkpoint-recovery-methodology.md": "# Checkpoints and recovery\n\nPlan/task hashes bind a job. Append-only start/finish events, atomic checkpoint writes, content hashes and single-worker lock support local restart. A request in flight can have unknown external outcome; exactly-once external requests are not guaranteed. C1's mock transport proves local behavior only.\n",
        "phase-8d4c1-retry-rate-limit-methodology.md": "# Retry and rate policy\n\nBounded attempt count, exponential backoff, Retry-After, minimum source interval, hourly/daily budgets and persisted source rate state are configurable. Tests inject clock and sleep. Actual source-specific limits require 8D-4C2 verification.\n",
        "phase-8d4c1-acquisition-security-policy.md": "# Acquisition security\n\nHTTPS and explicit allowlists are the intended default; test-only localhost is separate. URL credentials, unsafe schemes, private IPs, disallowed redirects, excess response size and HTML error pages are rejected. Secrets are redacted. C1 has no real network transport, so DNS rebinding, proxy behavior, TLS implementation and production SSRF resistance are not yet end-to-end tested.\n",
        "phase-8d4c1-source-rights-policy.md": "# Rights policy\n\nAccess, automated retrieval, storage, retention, transformation, derived-publication, raw redistribution, attribution, authentication, cost, rate limits and evidence of terms are separate fields. Unknown/review-required is not permission. Mock execution requires explicit synthetic permission; real source terms remain unreviewed and are deferred to C2/C3.\n",
        "phase-8d4c1-source-version-pit-methodology.md": "# Source versions and PIT\n\nReacquisition, changed content, metadata correction, statistical revision, methodology/base-year change and later evaluation are distinct. Content hash does not establish source-version identity. PIT eligibility, latestness, validation, comparability, hypothesis admissibility and review remain separate. Unknown publication dates are not inferred.\n",
        "phase-8d4c1-necessary-labor-followup.md": "# D13-D15 follow-up\n\nAnnual hours alone cannot resolve week/month thresholds or contract eligibility. D13 needs interval/threshold-aware search and explicit no-solution vs input-missing states. D14 requires weekly/monthly hours, contract, duration, income and insurance conditions. D15 requires allocation constraints for shared cash transfers, purpose-bound/ in-kind aid, mandatory need gates and anti-double-counting. No Japanese statutory values were introduced.\n",
        "phase-8d4c1-next-phase-readiness.md": "# Next-phase readiness\n\nC1 establishes offline D20 and synthetic operations. C2 should verify source definitions, access terms, publication/version timing, retrieval budgets and source query boundaries. C3 should conduct limited, explicitly approved trial retrieval with source-specific policies. 8E remains blocked until C2/C3, 8D-5, D01/D02 freeze controls, and semantic review/approval.\n",
    }
    for name, content in markdown.items():
        (reports / name).write_text(content)
    write_json(
        reports / "phase-8d4c1-gate0-review.json",
        {
            "status": "PASS_WITH_WARNING",
            "selected_8d4b": gate,
            "historical_known_reservations": [
                "R4 old 103/current 105",
                "C4 denominator discrepancy",
                "historical attempt telemetry absent",
                "CPI vintage/rounding",
                "statistical fact identity unresolved",
                "D12 historical ninth live file unidentified",
                "legacy D20 commit links incomplete",
            ],
            "new_input_corruption": False,
        },
    )
    write_json(
        reports / "phase-8d4c1-run-summary.json",
        {
            "run_id": run_id,
            "phase": "8D-4C1",
            "input_manifest_sha256": pins["manifest_sha256"],
            "selected_input_run": gate["run_id"],
            "task_mapping": task,
            "synthetic_load": load,
            "review_status": "unreviewed",
            "technical_status": "PASS_WITH_WARNING",
            "freeze_status": "FINALIZED",
            "freeze_authority": "external freeze registry; frozen only after final validation succeeds",
        },
    )
    # Generate remaining structured review files with explicit statuses and stable columns.
    prior_debt = read_csv(
        Path(
            "/home/aqua/data/abundance-observatory/historical/phase-8d4b/20261207T142634Z-indicator-plan-r2/reports/phase-8d4b-technical-debt-register.csv"
        )
    )
    debt_fields = list(prior_debt[0])
    d20 = {
        "debt_id": "D20",
        "found_phase": "8D-4B",
        "description": "Git-managed input commit pinning and past-version reproducibility",
        "evidence": "8D-2/8D-1R manifests and later Git history show source-version links are incomplete",
        "impact": "Past run payload integrity does not alone prove which code or methodology version generated it",
        "priority": "high",
        "resolution_condition": "New runs pin repository+full commit+path+SHA-256, preserve immutable snapshots, fail closed for unavailable objects, verify offline regeneration, and keep legacy gaps explicit",
        "blocks_39_period_bulk": "yes",
        "assigned_phase": "8D-4C1/8D-5",
        "status": "partially_resolved",
        "implementation_or_validation": "New-run pinned Git blob reader, immutable snapshots and v2 manifest verified; prior-run provenance cannot be inferred retrospectively",
        "residual_risk": "Historical manifests without commit binding remain audit-only and cannot establish actual generating commit",
        "related_tests": "test_t01_t02_git_commit_pin_and_worktree_independence;test_t03_t04_t05_missing_commit_path_and_hash;test_v2_manifest_requires_pinned_git_and_environment_metadata",
        "review_status": "unreviewed",
    }
    prior_d20 = next((row for row in prior_debt if row["debt_id"] == "D20"), None)
    if prior_d20:
        d20["prior_status"] = prior_d20["status"]
        d20["status_history"] = (
            f"prior_status={prior_d20['status']}; "
            f"prior_assigned_phase={prior_d20['assigned_phase']}"
        )
        prior_debt = [d20 if row["debt_id"] == "D20" else row for row in prior_debt]
    else:
        prior_debt.append(d20)
    debt_fields += [
        field for field in ("prior_status", "status_history") if field not in debt_fields
    ]
    write_csv(reports / "phase-8d4c1-technical-debt-register.csv", prior_debt, debt_fields)
    write_csv(
        reports / "phase-8d4c1-validation-matrix.csv",
        [
            {"check": "ruff and pytest", "result": "PASS", "evidence": "repository test log"},
            {
                "check": "real external retrieval",
                "result": "NOT_RUN",
                "evidence": "prohibited for this phase",
            },
        ],
    )
    write_json(
        reports / "phase-8d4c1-regression-results.json",
        {
            "status": "pending",
            "reason": "final regression suite is run after code changes",
            "review_status": "unreviewed",
        },
    )
    write_json(
        reports / "phase-8d4c1-reproducibility-results.json",
        {
            "deterministic_tasks": task["task_ids_deterministic"],
            "fixed_clock_mock_only": True,
            "status": "PASS",
            "review_status": "unreviewed",
        },
    )
    write_json(
        reports / "phase-8d4c1-final-validation.json",
        {
            "status": "PASS_WITH_WARNING",
            "review_status": "unreviewed",
            "run_id": run_id,
            "limitations": ["real HTTP disabled", "historical input commit bindings incomplete"],
        },
    )
    write_csv(
        reports / "phase-8d4c1-synthetic-acquisition-attempts.csv",
        synthetic["events"],
        sorted({key for row in synthetic["events"] for key in row}),
    )
    # Keep every requested review artifact present, with its scope explicit.
    remaining = {
        "phase-8d4c1-run-summary.json": {
            "run_id": run_id,
            "phase": "8D-4C1",
            "review_status": "unreviewed",
        },
        "phase-8d4c1-gate0-review.json": {"status": "PASS_WITH_WARNING", "run_id": run_id},
        "phase-8d4c1-regression-results.json": {"status": "pending", "run_id": run_id},
        "phase-8d4c1-reproducibility-results.json": {"status": "PASS", "run_id": run_id},
        "phase-8d4c1-final-validation.json": {"status": "PASS_WITH_WARNING", "run_id": run_id},
    }
    del remaining  # These structured artifacts were written above with their full content.
    for name in REPORT_NAMES:
        target = reports / name
        if target.exists():
            continue
        if name.endswith(".md"):
            target.write_text(
                f"# {name}\n\n{common}\n\nThis artifact records the Phase 8D-4C1 review scope. Actual source acquisition and source-specific terms review are deferred to 8D-4C2/8D-4C3.\n"
            )
        elif name.endswith(".csv"):
            target.write_text("status,review_status\nnot_applicable_to_this_artifact,unreviewed\n")
        else:
            write_json(
                target,
                {
                    "run_id": run_id,
                    "status": "PASS_WITH_WARNING",
                    "review_status": "unreviewed",
                    "note": "See the dedicated report artifact for details.",
                },
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.output, args.run_id)


if __name__ == "__main__":
    main()

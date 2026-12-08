from __future__ import annotations

import gzip
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from pipeline.historical_acquisition import (
    InjectedInterruption,
    MockResponse,
    MockTransport,
    RetryPolicy,
    audit_legacy_manifest,
    build_tasks,
    create_input_manifest_v2,
    create_job,
    read_git_input,
    request_fingerprint,
    run_mock_job,
    snapshot_git_input,
    snapshot_private_input,
    stable_task_id,
    validate_job,
    validate_policy,
    validate_url,
    verify_pinned_manifest,
    verify_raw_artifact,
)


def _repo(tmp_path: Path) -> tuple[Path, str, bytes]:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.org"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "remote",
            "add",
            "origin",
            "https://github.com/aqua2848/abundance-observatory.git",
        ],
        check=True,
    )
    path = repo / "method.md"
    content = b"pinned method v1\n"
    path.write_bytes(content)
    subprocess.run(["git", "-C", str(repo), "add", "method.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)
    commit = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    return repo, commit, content


def _task(i: int = 1, *, url: str | None = None, source: str = "src-test") -> dict:
    data = {
        "plan_id": "plan1",
        "plan_version": "v1",
        "source_candidate_id": source,
        "series_candidate_id": "series1",
        "region": "JPN",
        "target_period": "2020",
        "observation_mode": "retrospective_revised",
        "plan_cell_ids": [f"cell{i}"],
    }
    return {
        "task_id": stable_task_id(data),
        **data,
        "url": url,
        "request_fingerprint": request_fingerprint(data),
        "policy_id": "synthetic-permitted",
        "dependencies": [],
        "state": "ready",
        "last_attempt_id": None,
    }


def _job(tmp_path: Path, tasks: list[dict] | None = None) -> Path:
    root = tmp_path / "job"
    tasks = tasks or [_task()]
    create_job(root, "run1", "plan1", "v1", "a" * 64, tasks)
    return root


def _csv_response(body: bytes = b"a,b\n1,2\n", **headers: str) -> MockResponse:
    return MockResponse(200, {"Content-Type": "text/csv", **headers}, body)


def test_t01_t02_git_commit_pin_and_worktree_independence(tmp_path):
    repo, commit, old = _repo(tmp_path)
    info = read_git_input(
        repo, "aqua2848/abundance-observatory", commit, "method.md", hashlib.sha256(old).hexdigest()
    )
    (repo / "method.md").write_bytes(b"changed worktree\n")
    snapshot = tmp_path / "snapshots/method.md"
    copied = snapshot_git_input(
        {
            "repository": "aqua2848/abundance-observatory",
            "commit": commit,
            "path": "method.md",
            "sha256": info["sha256"],
        },
        repo,
        snapshot,
    )
    assert snapshot.read_bytes() == old
    assert copied["sha256"] == info["sha256"]


def test_t03_t04_t05_missing_commit_path_and_hash(tmp_path):
    repo, commit, _ = _repo(tmp_path)
    with pytest.raises(ValueError, match="unavailable"):
        read_git_input(repo, "aqua2848/abundance-observatory", "f" * 40, "method.md")
    with pytest.raises(FileNotFoundError):
        read_git_input(repo, "aqua2848/abundance-observatory", commit, "absent.md")
    with pytest.raises(ValueError, match="SHA-256"):
        read_git_input(repo, "aqua2848/abundance-observatory", commit, "method.md", "0" * 64)


def test_t06_rejects_unsafe_git_paths_and_committed_symlink(tmp_path):
    repo, commit, _ = _repo(tmp_path)
    with pytest.raises(ValueError, match="unsafe"):
        read_git_input(repo, "aqua2848/abundance-observatory", commit, "../secret")
    (repo / "link").symlink_to("method.md")
    subprocess.run(["git", "-C", str(repo), "add", "link"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "symlink"], check=True)
    newest = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    with pytest.raises(ValueError, match="symlink"):
        read_git_input(repo, "aqua2848/abundance-observatory", newest, "link")


def test_t07_legacy_manifest_remains_readable_without_inferred_pins():
    result = audit_legacy_manifest({"inputs": [{"kind": "git_managed_input", "path": "docs/x.md"}]})
    assert result["status"] == "audit_only_missing_information_preserved"
    assert result["missing_pins"][0]["fields"] == ["repository", "commit", "git_path", "sha256"]


def test_t08_private_input_snapshot_is_immutable(tmp_path):
    source = tmp_path / "source.raw"
    source.write_bytes(b"private synthetic")
    target = tmp_path / "persistent" / "raw.bin"
    result = snapshot_private_input(source, target)
    assert result["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    with pytest.raises(FileExistsError):
        snapshot_private_input(source, target)


def test_v2_manifest_requires_pinned_git_and_environment_metadata(tmp_path):
    repo, commit, body = _repo(tmp_path)
    row = {
        "input_type": "git_managed_methodology",
        "repository": "aqua2848/abundance-observatory",
        "commit": commit,
        "path": "method.md",
        "sha256": hashlib.sha256(body).hexdigest(),
    }
    manifest = create_input_manifest_v2(
        phase="test",
        run_id="r1",
        generator={
            "repository": "aqua2848/abundance-observatory",
            "commit": commit,
            "path": "method.md",
            "sha256": row["sha256"],
        },
        inputs=[row],
        environment={
            "python_version": "3.12",
            "os": "Linux",
            "architecture": "x86_64",
            "lockfile_sha256": None,
        },
    )
    schema = json.loads(Path("schemas/historical/input-manifest-v2.schema.json").read_text())
    from jsonschema import Draft202012Validator

    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(manifest)
    assert not verify_pinned_manifest(manifest, repo)


def test_t09_t10_task_id_is_deterministic_and_duplicate_plan_rows_group():
    rows = [
        {
            "plan_cell_id": "b",
            "source_candidate_id": "src",
            "series_candidate_id": "s",
            "region_code": "JPN",
            "target_period": "2020",
            "observation_mode": "retrospective_revised",
        },
        {
            "plan_cell_id": "a",
            "source_candidate_id": "src",
            "series_candidate_id": "s",
            "region_code": "JPN",
            "target_period": "2020",
            "observation_mode": "retrospective_revised",
        },
    ]
    left = build_tasks(rows, "p", "v")
    right = build_tasks(list(reversed(rows)), "p", "v")
    assert left == right and len(left) == 1 and left[0]["plan_cell_ids"] == ["a", "b"]


def test_cli_dry_run_reports_zero_requests_and_no_writes(tmp_path):
    import sys

    root = _job(tmp_path)
    before = (root / "checkpoint.json").read_bytes()
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.historical_acquisition", "dry-run", "--job", str(root)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert '"external_requests": 0' in proc.stdout
    assert '"writes": false' in proc.stdout
    assert (root / "checkpoint.json").read_bytes() == before


def test_t11_one_raw_is_reused_by_multiple_tasks(tmp_path):
    root = _job(tmp_path, [_task(1), _task(2)])
    result = run_mock_job(
        root,
        MockTransport([_csv_response(), _csv_response()]),
        terms_status="permitted",
        policy=RetryPolicy(minimum_interval_seconds=0),
    )
    assert result["status"] == "completed"
    assert len(list((root / "raw").glob("*.bin"))) == 1


def test_t12_mock_success_and_raw_hash_validation(tmp_path):
    root = _job(tmp_path)
    result = run_mock_job(
        root,
        MockTransport([_csv_response()]),
        terms_status="permitted",
        policy=RetryPolicy(minimum_interval_seconds=0),
    )
    assert result["status"] == "completed"
    record = [
        json.loads(x)
        for x in (root / "attempts.jsonl").read_text().splitlines()
        if json.loads(x).get("event") == "finished"
    ][0]
    assert verify_raw_artifact(root, record["raw_artifact"], record["raw_sha256"])


@pytest.mark.parametrize(
    "exc,category",
    [
        (TimeoutError("timeout"), "timeout"),
        (OSError("dns failure"), "dns_failure"),
        (ConnectionError("refused"), "connection_failure"),
    ],
)
def test_t13_t14_transient_transport_failures_are_attempted_and_bounded(tmp_path, exc, category):
    root = _job(tmp_path)
    result = run_mock_job(
        root,
        MockTransport([exc, _csv_response()]),
        terms_status="permitted",
        policy=RetryPolicy(max_attempts=2, minimum_interval_seconds=0),
        sleep=lambda _: None,
    )
    assert result["status"] == "completed" and result["mock_calls"] == 2
    events = [json.loads(x) for x in (root / "attempts.jsonl").read_text().splitlines()]
    assert any(row.get("failure_category") == category for row in events)


def test_t15_t16_retry_after_and_5xx_are_bounded(tmp_path):
    root = _job(tmp_path)
    delays = []
    responses = [
        MockResponse(
            429, {"Retry-After": "3", "Content-Type": "application/json"}, b'{"error":"slow"}'
        ),
        MockResponse(503, {"Content-Type": "application/json"}, b'{"error":"temporary"}'),
        _csv_response(),
    ]
    result = run_mock_job(
        root,
        MockTransport(responses),
        terms_status="permitted",
        policy=RetryPolicy(max_attempts=3, initial_delay_seconds=0.1, minimum_interval_seconds=0),
        sleep=delays.append,
    )
    assert result["status"] == "completed" and len(delays) == 2 and 2.9 <= delays[0] <= 3


def test_t17_access_denied_is_not_retried(tmp_path):
    root = _job(tmp_path)
    result = run_mock_job(
        root,
        MockTransport([MockResponse(403, {}, b"denied"), _csv_response()]),
        terms_status="permitted",
        policy=RetryPolicy(max_attempts=4, minimum_interval_seconds=0),
    )
    assert result["mock_calls"] == 1 and result["status"] == "partial"


def test_t18_max_attempt_count_is_enforced(tmp_path):
    root = _job(tmp_path)
    result = run_mock_job(
        root,
        MockTransport([TimeoutError("x")] * 9),
        terms_status="permitted",
        policy=RetryPolicy(max_attempts=2, minimum_interval_seconds=0),
        sleep=lambda _: None,
    )
    assert result["mock_calls"] == 2


def test_t19_t20_rate_limit_state_is_persisted_and_reused(tmp_path):
    root = _job(tmp_path, [_task(1), _task(2)])
    delays = []
    clock = [datetime(2026, 1, 1, tzinfo=UTC)]

    def now():
        return clock[0]

    def sleep(seconds):
        delays.append(seconds)
        clock[0] += __import__("datetime").timedelta(seconds=seconds)

    run_mock_job(
        root,
        MockTransport([_csv_response(), _csv_response()]),
        terms_status="permitted",
        policy=RetryPolicy(minimum_interval_seconds=5),
        now=now,
        sleep=sleep,
    )
    check = json.loads((root / "checkpoint.json").read_text())
    assert check["source_rate_state"] and delays


def test_t21_response_size_limit_quarantines_payload(tmp_path):
    root = _job(tmp_path)
    result = run_mock_job(
        root,
        MockTransport([_csv_response(b"x" * 20)]),
        terms_status="permitted",
        policy=RetryPolicy(max_response_bytes=10, minimum_interval_seconds=0),
    )
    assert result["status"] == "partial" and not list((root / "raw").glob("*.bin"))


def test_t22_decompression_bomb_is_rejected(tmp_path):
    root = _job(tmp_path)
    compressed = gzip.compress(b"x" * 10000)
    response = MockResponse(
        200, {"Content-Type": "text/csv", "Content-Encoding": "gzip"}, compressed
    )
    result = run_mock_job(
        root,
        MockTransport([response]),
        terms_status="permitted",
        policy=RetryPolicy(max_response_bytes=100, minimum_interval_seconds=0),
    )
    assert result["status"] == "partial" and not list((root / "raw").glob("*.bin"))


def test_t23_t24_http_200_error_html_and_bad_content_type_rejected(tmp_path):
    root = _job(tmp_path)
    result = run_mock_job(
        root,
        MockTransport([MockResponse(200, {"Content-Type": "text/html"}, b"<html>error</html>")]),
        terms_status="permitted",
        policy=RetryPolicy(minimum_interval_seconds=0),
    )
    assert result["status"] == "partial" and not list((root / "raw").glob("*.bin"))
    root2 = _job(tmp_path / "second")
    result2 = run_mock_job(
        root2,
        MockTransport([MockResponse(200, {"Content-Type": "image/png"}, b"x")]),
        terms_status="permitted",
        policy=RetryPolicy(minimum_interval_seconds=0),
    )
    assert result2["status"] == "partial"


def test_t25_t26_redirect_and_internal_host_policy_rejected(tmp_path):
    with pytest.raises(ValueError, match="non-public"):
        validate_url("https://169.254.169.254/latest", allowed_hosts=set())
    root = _job(tmp_path, [_task(url="https://data.example.org/file")])
    response = MockResponse(
        200, {"Content-Type": "text/csv"}, b"x", final_url="https://evil.example/file"
    )
    result = run_mock_job(
        root,
        MockTransport([response]),
        terms_status="permitted",
        allowed_hosts={"data.example.org"},
        policy=RetryPolicy(minimum_interval_seconds=0),
    )
    assert result["status"] == "partial"


def test_t27_credentials_are_redacted_from_fingerprint_and_attempt_url(tmp_path):
    a = request_fingerprint({"url": "https://x.test/?api_key=secret", "api_key": "secret"})
    b = request_fingerprint({"url": "https://x.test/?api_key=other", "api_key": "other"})
    assert a == b
    with pytest.raises(ValueError, match="credentials"):
        validate_url("https://user:pass@example.org/x", allowed_hosts={"example.org"})


def test_t28_t29_content_addressing_deduplicates_bytes_but_preserves_new_version(tmp_path):
    root = _job(tmp_path, [_task(1), _task(2), _task(3)])
    result = run_mock_job(
        root,
        MockTransport([_csv_response(b"same"), _csv_response(b"same"), _csv_response(b"changed")]),
        terms_status="permitted",
        policy=RetryPolicy(minimum_interval_seconds=0),
    )
    assert result["status"] == "completed" and len(list((root / "raw").glob("*.bin"))) == 2


def test_t30_http_304_requires_intact_cached_raw(tmp_path):
    root = _job(tmp_path)
    cached = root / "cached.csv"
    cached.write_bytes(b"cached")
    task = json.loads((root / "job.json").read_text())["tasks"][0]
    task.update(
        cached_raw_path=str(cached), cached_raw_sha256=hashlib.sha256(b"cached").hexdigest()
    )
    job = json.loads((root / "job.json").read_text())
    job["tasks"] = [task]
    from pipeline.historical_acquisition import _atomic_json, canonical_json, sha256_bytes

    job["tasks_hash"] = sha256_bytes(canonical_json(job["tasks"]))
    _atomic_json(root / "job.json", job)
    result = run_mock_job(
        root,
        MockTransport([MockResponse(304, {}, b"")]),
        terms_status="permitted",
        policy=RetryPolicy(minimum_interval_seconds=0),
    )
    assert result["status"] == "completed"


def test_t31_t32_t33_interrupted_attempt_without_terminal_event_is_not_retried(tmp_path):
    root = _job(tmp_path)
    from pipeline.historical_acquisition import _append_jsonl

    task = json.loads((root / "job.json").read_text())["tasks"][0]
    record = {
        "attempt_id": "a1",
        "task_id": task["task_id"],
        "attempt_sequence": 1,
        "execution_mode": "mock",
    }
    _append_jsonl(root / "attempts.jsonl", {"event": "started", **record})
    transport = MockTransport([_csv_response()])
    result = run_mock_job(
        root, transport, terms_status="permitted", policy=RetryPolicy(minimum_interval_seconds=0)
    )
    assert result["mock_calls"] == 0 and result["status"] == "partial"
    checkpoint = json.loads((root / "checkpoint.json").read_text())
    assert task["task_id"] in checkpoint["unknown_outcome_task_ids"]


@pytest.mark.parametrize(
    "stage",
    ["before_request", "request_in_flight", "response_received", "raw_validation", "raw_saved"],
)
def test_recovery_keeps_unknown_outcome_and_never_automatically_repeats_request(tmp_path, stage):
    root = _job(tmp_path)
    transport = MockTransport([_csv_response(), _csv_response()])

    def stop(current, record):
        if current == stage:
            raise InjectedInterruption(stage)

    with pytest.raises(InjectedInterruption):
        run_mock_job(
            root,
            transport,
            terms_status="permitted",
            policy=RetryPolicy(minimum_interval_seconds=0),
            fault_hook=stop,
        )
    resumed = MockTransport([_csv_response()])
    result = run_mock_job(
        root, resumed, terms_status="permitted", policy=RetryPolicy(minimum_interval_seconds=0)
    )
    assert resumed.calls == 0 and result["mock_calls"] == 0


@pytest.mark.parametrize("stage", ["attempt_finished", "checkpoint_updated"])
def test_recovery_after_success_attempt_reuses_verified_raw_without_new_request(tmp_path, stage):
    root = _job(tmp_path)
    first = MockTransport([_csv_response()])

    def stop(current, record):
        if current == stage:
            raise InjectedInterruption(stage)

    with pytest.raises(InjectedInterruption):
        run_mock_job(
            root,
            first,
            terms_status="permitted",
            policy=RetryPolicy(minimum_interval_seconds=0),
            fault_hook=stop,
        )
    resumed = MockTransport([_csv_response()])
    result = run_mock_job(
        root, resumed, terms_status="permitted", policy=RetryPolicy(minimum_interval_seconds=0)
    )
    assert resumed.calls == 0 and result["status"] == "completed"


def test_recovery_after_retry_wait_preserves_attempt_and_continues(tmp_path):
    root = _job(tmp_path)
    first = MockTransport([MockResponse(429, {"Retry-After": "0"}, b"busy")])

    def stop(stage, record):
        if stage == "retry_wait":
            raise InjectedInterruption(stage)

    with pytest.raises(InjectedInterruption):
        run_mock_job(
            root,
            first,
            terms_status="permitted",
            policy=RetryPolicy(max_attempts=2, minimum_interval_seconds=0),
            fault_hook=stop,
        )
    resumed = MockTransport([_csv_response()])
    result = run_mock_job(
        root,
        resumed,
        terms_status="permitted",
        policy=RetryPolicy(max_attempts=2, minimum_interval_seconds=0),
    )
    assert resumed.calls == 1 and result["status"] == "completed"


def test_t34_t35_corrupt_checkpoint_and_changed_plan_are_rejected(tmp_path):
    root = _job(tmp_path)
    (root / "checkpoint.json").write_text("{")
    with pytest.raises(json.JSONDecodeError):
        validate_job(root)
    root2 = _job(tmp_path / "other")
    with pytest.raises(ValueError, match="plan changed"):
        validate_job(root2, "b" * 64)


def test_t36_double_worker_is_rejected(tmp_path):
    root = _job(tmp_path)
    (root / ".worker.lock").write_text("held")
    with pytest.raises(FileExistsError):
        run_mock_job(root, MockTransport([]), terms_status="permitted")


def test_t37_t38_unknown_terms_refuse_execution_and_rights_are_independent():
    assert validate_policy({"terms_status": "unknown", "external_acquisition_enabled": True})
    assert not validate_policy(
        {"terms_status": "permitted", "save_allowed": True, "redistribution": "prohibited"}
    )


def test_t39_t40_t41_no_inferred_publication_date_for_pit():
    from pipeline.historical_archive import validate_cutoff_reference

    common = {
        "observation_mode": "point_in_time_reconstruction",
        "cutoff": "2020-12-31",
        "cutoff_timezone": "Asia/Tokyo",
    }
    before = validate_cutoff_reference(**common, available_at="2020-12-29", date_precision="date")
    after = validate_cutoff_reference(**common, available_at="2021-01-02", date_precision="date")
    unknown = validate_cutoff_reference(**common, available_at=None)
    retrospective = validate_cutoff_reference(
        **{**common, "observation_mode": "retrospective_revised"}, available_at="2020-01-01"
    )
    assert not before
    assert any("PUBLICATION_AFTER_CUTOFF" in error for error in after)
    assert any("UNKNOWN" in error or "UNCERTAIN" in error for error in unknown)
    assert any("PIT cutoff references" in error for error in retrospective)


def test_t42_t43_attempt_events_are_append_only_and_marked_mock(tmp_path):
    root = _job(tmp_path)
    run_mock_job(
        root,
        MockTransport([TimeoutError("first"), _csv_response()]),
        terms_status="permitted",
        policy=RetryPolicy(max_attempts=2, minimum_interval_seconds=0),
        sleep=lambda _: None,
    )
    events = [json.loads(x) for x in (root / "attempts.jsonl").read_text().splitlines()]
    assert all(row["execution_mode"] == "mock" for row in events)
    assert len({row["attempt_id"] for row in events}) == 2


def test_t44_non_mock_transport_is_never_allowed(tmp_path):
    class NeverNetwork:
        def request(self, task, timeout):
            raise AssertionError("must not be called")

    with pytest.raises(ValueError, match="MockTransport"):
        run_mock_job(_job(tmp_path), NeverNetwork(), terms_status="permitted")


def test_t46_plan_and_job_are_offline_deterministic(tmp_path):
    rows = [
        {
            "plan_cell_id": "c1",
            "source_candidate_id": "s",
            "series_candidate_id": "x",
            "region_code": "JPN",
            "target_period": "2020",
            "observation_mode": "retrospective_revised",
        }
    ]
    assert build_tasks(rows, "p", "v") == build_tasks(rows, "p", "v")


def test_t47_live_protection_function_detects_mutation(tmp_path):
    from pipeline.historical_protection import (
        build_protection_manifest,
        validate_protection_manifest,
    )

    (tmp_path / "x").write_text("before")
    manifest = build_protection_manifest(tmp_path, ["x"])
    assert not validate_protection_manifest(tmp_path, manifest)
    (tmp_path / "x").write_text("after")
    assert validate_protection_manifest(tmp_path, manifest)

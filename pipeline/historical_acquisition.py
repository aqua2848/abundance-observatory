"""Offline-first acquisition orchestration primitives for historical evidence.

The module deliberately has no production HTTP transport. Network policy and the
single-worker state machine are testable through an injected transport; enabling
real requests is deferred until a separately approved phase.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import platform
import re
import subprocess
import tempfile
import time
import urllib.parse
import uuid
import zlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Protocol

from pipeline.historical_archive import acquisition_attempt_identity, stable_id

HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
SECRET_KEYS = {"token", "access_token", "api_key", "key", "password", "secret", "auth"}
TASK_STATES = {
    "pending",
    "blocked",
    "ready",
    "running",
    "retry_wait",
    "succeeded",
    "failed_retryable",
    "failed_permanent",
    "skipped_existing",
    "interrupted",
    "quarantined",
    "cancelled",
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def stable_task_id(task_key: dict[str, Any]) -> str:
    return stable_id("acquisition-task-v1", task_key)


def request_fingerprint(request: dict[str, Any]) -> str:
    safe = {
        k: (sanitize_url(v) if k.casefold() in {"url", "source_url"} and isinstance(v, str) else v)
        for k, v in request.items()
        if k.casefold() not in SECRET_KEYS
    }
    return sha256_bytes(canonical_json(safe))


def sanitize_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    safe_query = [(k, "[REDACTED]" if k.casefold() in SECRET_KEYS else v) for k, v in query]
    host = parsed.hostname or ""
    netloc = host
    if parsed.port:
        netloc += f":{parsed.port}"
    return urllib.parse.urlunsplit(
        (parsed.scheme, netloc, parsed.path, urllib.parse.urlencode(safe_query), "")
    )


def validate_url(
    url: str, *, allowed_hosts: set[str], allowed_ports: set[int] = {443}, test_mode: bool = False
) -> str:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" and not (test_mode and parsed.scheme == "http"):
        raise ValueError("URL scheme is not allowed")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("credentials in URL are forbidden")
    host = (parsed.hostname or "").casefold().rstrip(".")
    if not host:
        raise ValueError("URL host is required")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    is_local = host in {"localhost", "127.0.0.1", "::1"}
    if is_local:
        if not test_mode:
            raise ValueError("localhost is allowed only in explicit test mode")
    else:
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            ip = None
        if ip and (not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local):
            raise ValueError("non-public IP destinations are forbidden")
        if host not in {h.casefold().rstrip(".") for h in allowed_hosts}:
            raise ValueError("host is not allowlisted")
    if port not in allowed_ports and not (test_mode and is_local and port > 0):
        raise ValueError("port is not allowlisted")
    return host


def redact(value: str) -> str:
    """Remove common credential forms before persistence or log output."""
    try:
        return sanitize_url(value)
    except Exception:
        return re.sub(
            r"(?i)(authorization|cookie|token|api[_-]?key|password)=([^&\s]+)",
            r"\1=[REDACTED]",
            value,
        )


def read_git_input(
    repo: Path, repository_id: str, commit: str, path: str, expected_sha256: str | None = None
) -> dict[str, Any]:
    """Read a regular Git blob from a full commit without changing the worktree."""
    if not HEX40.fullmatch(commit):
        raise ValueError("commit must be a full 40-character object ID")
    rel = Path(path)
    if rel.is_absolute() or ".." in rel.parts or not path or "\\" in path:
        raise ValueError("unsafe Git path")
    repo = repo.resolve(strict=True)
    origin = subprocess.run(
        ["git", "-C", str(repo), "remote", "get-url", "origin"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    normalized = (
        origin.removesuffix(".git")
        .replace("git@github.com:", "https://github.com/")
        .removesuffix(".git")
        .rstrip("/")
    )
    expected_repo = "https://github.com/" + repository_id.strip("/").removesuffix(".git")
    if normalized.casefold() != expected_repo.casefold():
        raise ValueError("repository identity mismatch")
    full = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", f"{commit}^{{commit}}"],
        capture_output=True,
        text=True,
    )
    if full.returncode or full.stdout.strip().casefold() != commit.casefold():
        raise ValueError("commit unavailable or not a commit object")
    tree = subprocess.run(
        ["git", "-C", str(repo), "ls-tree", "-z", commit, "--", rel.as_posix()], capture_output=True
    )
    if tree.returncode or not tree.stdout:
        raise FileNotFoundError(f"path absent at pinned commit: {path}")
    header, _, _name = tree.stdout.rstrip(b"\0").partition(b"\t")
    mode, kind, _oid = header.decode("ascii").split(" ", 2)
    if mode == "120000" or kind != "blob":
        raise ValueError("symlink, submodule, and non-blob Git objects are unsupported")
    blob = subprocess.run(
        ["git", "-C", str(repo), "show", f"{commit}:{rel.as_posix()}"], capture_output=True
    )
    if blob.returncode:
        raise ValueError("Git blob could not be read")
    content = blob.stdout
    if content.startswith(b"version https://git-lfs.github.com/spec/v1\n"):
        raise ValueError("Git LFS pointer is unsupported without the external LFS object")
    actual = sha256_bytes(content)
    if expected_sha256 and actual != expected_sha256:
        raise ValueError("pinned Git input SHA-256 mismatch")
    return {
        "repository": repository_id,
        "commit": commit.casefold(),
        "path": rel.as_posix(),
        "sha256": actual,
        "bytes": len(content),
        "content": content,
    }


def snapshot_git_input(
    input_record: dict[str, Any], repo: Path, destination: Path
) -> dict[str, Any]:
    blob = read_git_input(
        repo,
        input_record["repository"],
        input_record["commit"],
        input_record["path"],
        input_record.get("sha256"),
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("immutable snapshot destination already exists")
    fd, tmp_name = tempfile.mkstemp(prefix=".snapshot-", dir=destination.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(blob["content"])
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp_name, 0o600)
        os.replace(tmp_name, destination)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    return {k: v for k, v in blob.items() if k != "content"} | {"snapshot_path": str(destination)}


def snapshot_private_input(
    source: Path, destination: Path, expected_sha256: str | None = None
) -> dict[str, Any]:
    if source.is_symlink() or not source.is_file():
        raise ValueError("private input must be a regular file")
    content = source.read_bytes()
    digest = sha256_bytes(content)
    if expected_sha256 and digest != expected_sha256:
        raise ValueError("private input SHA-256 mismatch")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("immutable snapshot destination already exists")
    destination.write_bytes(content)
    os.chmod(destination, 0o600)
    return {
        "source_path": str(source),
        "snapshot_path": str(destination),
        "sha256": digest,
        "bytes": len(content),
        "kind": "private_immutable_copy",
    }


def audit_legacy_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Describe absent D20 fields without inferring them for legacy manifests."""
    if manifest.get("manifest_version", 0) >= 2:
        return {"legacy": False, "missing_pins": [], "status": "versioned_manifest"}
    missing = []
    for row in manifest.get("inputs", []):
        if row.get("kind", "").startswith("git_managed") and not all(
            row.get(k) for k in ("repository", "commit", "git_path", "sha256")
        ):
            missing.append(
                {
                    "path": row.get("path"),
                    "fields": [
                        k for k in ("repository", "commit", "git_path", "sha256") if not row.get(k)
                    ],
                }
            )
    return {
        "legacy": True,
        "missing_pins": missing,
        "status": "audit_only_missing_information_preserved",
    }


def execution_environment(lockfile: Path | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "python_version": platform.python_version(),
        "implementation": platform.python_implementation(),
        "os": platform.system(),
        "architecture": platform.machine(),
        "locale": os.environ.get("LC_ALL") or os.environ.get("LANG") or "unknown",
        "timezone": os.environ.get("TZ") or "system_default_unknown",
    }
    if lockfile and lockfile.is_file():
        result["lockfile_path"] = lockfile.name
        result["lockfile_sha256"] = sha256_bytes(lockfile.read_bytes())
    else:
        result["lockfile_path"] = None
        result["lockfile_sha256"] = None
    # Deliberately never enumerate or persist environment variable values.
    return result


def verify_pinned_manifest(
    manifest: dict[str, Any], repo: Path, manifest_root: Path | None = None
) -> list[str]:
    """Verify a versioned D20 manifest without fetching unavailable Git objects."""
    errors: list[str] = []
    if manifest.get("manifest_version") != 2:
        return ["manifest is legacy; use audit_legacy_manifest and do not infer missing pins"]
    if (
        not manifest.get("run_id")
        or not isinstance(manifest.get("inputs"), list)
        or not manifest["inputs"]
    ):
        return ["version-2 manifest requires run_id and nonempty inputs"]
    seen: set[tuple[str, str]] = set()
    for row in manifest["inputs"]:
        input_type = row.get("input_type")
        key = (str(input_type), str(row.get("path") or row.get("artifact_path")))
        if key in seen:
            errors.append(f"duplicate input record: {key}")
        seen.add(key)
        digest = row.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            errors.append(f"invalid input hash: {key}")
            continue
        if input_type in {"git_managed_code", "git_managed_methodology", "git_managed_config"}:
            required = ("repository", "commit", "path")
            if not all(row.get(name) for name in required):
                errors.append(f"incomplete Git pin: {key}")
                continue
            try:
                read_git_input(
                    repo,
                    row["repository"],
                    row["commit"],
                    row.get("git_path", row["path"]),
                    digest,
                )
            except (ValueError, FileNotFoundError, subprocess.SubprocessError) as exc:
                errors.append(f"Git pin invalid {key}: {redact(str(exc))}")
        elif input_type in {"external_raw", "private_config", "predecessor_artifact"}:
            value = row.get("immutable_path")
            if not value:
                errors.append(f"missing immutable_path: {key}")
                continue
            path = Path(value)
            if not path.is_absolute() and manifest_root is not None:
                path = manifest_root / path
            if path.is_symlink() or not path.is_file():
                errors.append(f"immutable input missing or symlinked: {key}")
            elif sha256_bytes(path.read_bytes()) != digest:
                errors.append(f"immutable input hash mismatch: {key}")
        elif input_type == "execution_environment":
            if not row.get("environment"):
                errors.append("execution environment record missing")
        else:
            errors.append(f"unknown input_type: {input_type}")
    if not manifest.get("generator", {}).get("commit"):
        errors.append("generator commit pin missing")
    else:
        generator = manifest["generator"]
        try:
            read_git_input(
                repo,
                generator["repository"],
                generator["commit"],
                generator["path"],
                generator["sha256"],
            )
        except (KeyError, ValueError, FileNotFoundError, subprocess.SubprocessError) as exc:
            errors.append(f"generator pin invalid: {redact(str(exc))}")
    if not manifest.get("execution_environment"):
        errors.append("execution environment metadata missing")
    return errors


def create_input_manifest_v2(
    *,
    phase: str,
    run_id: str,
    generator: dict[str, str],
    inputs: list[dict[str, Any]],
    environment: dict[str, Any],
) -> dict[str, Any]:
    manifest = {
        "manifest_version": 2,
        "phase": phase,
        "run_id": run_id,
        "generator": generator,
        "execution_environment": environment,
        "inputs": sorted(
            inputs,
            key=lambda row: (
                row.get("input_type", ""),
                row.get("path", row.get("immutable_path", "")),
            ),
        ),
        "review_status": "unreviewed",
    }
    if not manifest["inputs"]:
        raise ValueError("input manifest cannot be empty")
    return manifest


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 4
    initial_delay_seconds: float = 1.0
    max_delay_seconds: float = 60.0
    retry_statuses: frozenset[int] = frozenset({429, 500, 502, 503, 504})
    max_response_bytes: int = 5_000_000
    timeout_seconds: float = 20.0
    minimum_interval_seconds: float = 1.0
    max_task_seconds: float = 900.0
    max_run_seconds: float = 7200.0
    max_requests_per_hour: int = 60
    max_requests_per_day: int = 500


@dataclass(frozen=True)
class MockResponse:
    status: int
    headers: dict[str, str]
    body: bytes
    final_url: str | None = None


class Transport(Protocol):
    def request(self, task: dict[str, Any], timeout: float) -> MockResponse: ...


class MockTransport:
    """A deterministic transport used by tests and synthetic trial runs only."""

    def __init__(self, responses: list[MockResponse | Exception]):
        self.responses = list(responses)
        self.calls = 0

    def request(self, task: dict[str, Any], timeout: float) -> MockResponse:
        self.calls += 1
        if not self.responses:
            raise TimeoutError("mock response queue exhausted")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class InjectedInterruption(BaseException):
    """Synthetic process-stop signal for crash-boundary tests only."""


def build_tasks(
    plan_rows: list[dict[str, Any]], plan_id: str, plan_version: str
) -> list[dict[str, Any]]:
    """Group same source/series/region/mode/target range without inventing API batching."""
    groups: dict[bytes, dict[str, Any]] = {}
    for row in plan_rows:
        mode = row.get("observation_mode")
        # PIT cutoff rows are references to source vintages, not individual HTTP requests.
        # Until a source query range is verified, retain one unresolved native-range task
        # per source/series/region and preserve every cutoff cell as a reference.
        target_period = (
            "native_series_range_unknown"
            if mode == "point_in_time_reconstruction"
            else row.get("target_period")
        )
        scope = {
            "source_candidate_id": row.get("source_candidate_id"),
            "series_candidate_id": row.get("series_candidate_id"),
            "region": row.get("region_code"),
            "target_period": target_period,
            "observation_mode": mode,
            "policy_id": "unapproved_source_policy",
        }
        key = canonical_json(scope)
        group = groups.setdefault(
            key, {**scope, "plan_cell_ids": [], "cutoff_ids": [], "indicator_ids": []}
        )
        group["plan_cell_ids"].append(row["plan_cell_id"])
        if row.get("cutoff_id"):
            group["cutoff_ids"].append(row["cutoff_id"])
        if row.get("indicator_id"):
            group["indicator_ids"].append(row["indicator_id"])
    tasks = []
    for scope in groups.values():
        scope["plan_cell_ids"].sort()
        scope["cutoff_ids"] = sorted(set(scope["cutoff_ids"]))
        scope["indicator_ids"] = sorted(set(scope["indicator_ids"]))
        identity = {
            "plan_id": plan_id,
            "plan_version": plan_version,
            **{
                k: v
                for k, v in scope.items()
                if k not in {"plan_cell_ids", "cutoff_ids", "indicator_ids"}
            },
        }
        tid = stable_task_id(identity)
        tasks.append(
            {
                "task_id": tid,
                **identity,
                "plan_cell_ids": scope["plan_cell_ids"],
                "cutoff_ids": scope["cutoff_ids"],
                "indicator_ids": scope["indicator_ids"],
                "request_fingerprint": request_fingerprint(identity),
                "policy_id": scope["policy_id"],
                "priority": "candidate",
                "dependencies": [],
                "state": "blocked",
                "last_attempt_id": None,
            }
        )
    return sorted(tasks, key=lambda r: r["task_id"])


def create_job(
    root: Path,
    run_id: str,
    plan_id: str,
    plan_version: str,
    plan_hash: str,
    tasks: list[dict[str, Any]],
) -> None:
    root.mkdir(parents=True, exist_ok=False, mode=0o700)
    os.chmod(root, 0o700)
    payload = {
        "run_id": run_id,
        "plan_id": plan_id,
        "plan_version": plan_version,
        "plan_hash": plan_hash,
        "tasks_hash": sha256_bytes(canonical_json(tasks)),
        "tasks": tasks,
        "review_status": "unreviewed",
        "execution_mode": "mock_only",
    }
    _atomic_json(root / "job.json", payload)
    _atomic_json(
        root / "checkpoint.json",
        {
            "run_id": run_id,
            "plan_id": plan_id,
            "plan_version": plan_version,
            "plan_hash": plan_hash,
            "completed_task_ids": [],
            "updated_at": "synthetic-clock-not-set",
            "state": "initialized",
        },
    )
    (root / "attempts.jsonl").write_text("")
    os.chmod(root / "attempts.jsonl", 0o600)
    (root / "raw").mkdir(mode=0o700)


def _atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(canonical_json(data) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def validate_job(
    root: Path, expected_plan_hash: str | None = None
) -> tuple[dict[str, Any], dict[str, Any]]:
    if root.is_symlink() or (root / "raw").is_symlink():
        raise ValueError("job root or raw directory is symlinked")
    job = json.loads((root / "job.json").read_text())
    checkpoint = json.loads((root / "checkpoint.json").read_text())
    if expected_plan_hash and job["plan_hash"] != expected_plan_hash:
        raise ValueError("plan changed; resume refused")
    if (
        checkpoint["plan_id"] != job["plan_id"]
        or checkpoint["plan_version"] != job["plan_version"]
        or checkpoint["plan_hash"] != job["plan_hash"]
    ):
        raise ValueError("checkpoint and job plan identity mismatch")
    if sha256_bytes(canonical_json(job["tasks"])) != job["tasks_hash"]:
        raise ValueError("task set hash mismatch")
    if len({t["task_id"] for t in job["tasks"]}) != len(job["tasks"]):
        raise ValueError("duplicate task IDs")
    task_ids = {t["task_id"] for t in job["tasks"]}
    for task in job["tasks"]:
        if task.get("state") not in TASK_STATES:
            raise ValueError("invalid task state")
        if not set(task.get("dependencies", [])) <= task_ids:
            raise ValueError("task dependency references missing task")
    return job, checkpoint


def _failure(exc: Exception) -> tuple[str, bool]:
    if isinstance(exc, TimeoutError):
        return "timeout", True
    if isinstance(exc, OverflowError):
        return "response_too_large", False
    if isinstance(exc, PermissionError):
        return "policy_blocked", False
    if isinstance(exc, ValueError) and any(
        marker in str(exc).casefold()
        for marker in ("allowlisted", "credentials", "scheme", "non-public", "policy")
    ):
        return "policy_blocked", False
    name = type(exc).__name__.casefold()
    if "dns" in str(exc).casefold():
        return "dns_failure", True
    if "dns" in name:
        return "dns_failure", True
    if "ssl" in name or "tls" in name:
        return "tls_failure", False
    if "url" in name or "connection" in name or "connectionerror" in name:
        return "connection_failure", True
    return "unknown_failure", False


def _bounded_decompress(body: bytes, encoding: str, limit: int) -> int:
    if encoding.casefold() in {"", "identity"}:
        return len(body)
    if encoding.casefold() == "gzip":
        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    elif encoding.casefold() == "deflate":
        decoder = zlib.decompressobj()
    else:
        raise ValueError("unsupported content encoding")
    output = decoder.decompress(body, limit + 1)
    if len(output) > limit or decoder.unconsumed_tail:
        raise OverflowError("decompressed_response_too_large")
    output += decoder.flush(limit + 1 - len(output))
    if len(output) > limit:
        raise OverflowError("decompressed_response_too_large")
    return len(output)


def run_mock_job(
    root: Path,
    transport: Transport,
    *,
    policy: RetryPolicy = RetryPolicy(),
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    sleep: Callable[[float], None] = time.sleep,
    jitter: Callable[[], float] = lambda: 0.0,
    allowed_hosts: set[str] | None = None,
    terms_status: str = "unknown",
    test_mode: bool = False,
    stop_after_attempts: int | None = None,
    fault_hook: Callable[[str, dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    if not isinstance(transport, MockTransport):
        raise ValueError("only MockTransport is enabled in Phase 8D-4C1")
    if terms_status != "permitted":
        raise PermissionError("acquisition policy is not permitted")
    job, checkpoint = validate_job(root)
    lock = root / ".worker.lock"
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    attempts = []
    run_started = time.monotonic()
    try:
        job, checkpoint = validate_job(root)
        completed = set(checkpoint["completed_task_ids"])
        attempt_seq: dict[str, int] = {}
        attempt_log = root / "attempts.jsonl"
        for line in attempt_log.read_text().splitlines():
            if line:
                old = json.loads(line)
                if old.get("task_id") and isinstance(old.get("attempt_sequence"), int):
                    attempt_seq[old["task_id"]] = max(
                        attempt_seq.get(old["task_id"], 0), old["attempt_sequence"]
                    )
        events = [json.loads(line) for line in attempt_log.read_text().splitlines() if line]
        finishes = {r["attempt_id"] for r in events if r.get("event") == "finished"}
        for event in events:
            if event.get("event") != "finished" or event.get("outcome") not in {
                "response_received_raw_saved_unreviewed",
                "not_modified_cached_raw_verified",
            }:
                continue
            raw_path = event.get("raw_artifact")
            raw_hash = event.get("raw_sha256")
            if event["outcome"] == "not_modified_cached_raw_verified":
                task = next((t for t in job["tasks"] if t["task_id"] == event["task_id"]), None)
                raw_path = task.get("cached_raw_path") if task else None
                raw_hash = task.get("cached_raw_sha256") if task else None
                if raw_path and Path(raw_path).is_absolute():
                    recovered_ok = (
                        Path(raw_path).is_file()
                        and sha256_bytes(Path(raw_path).read_bytes()) == raw_hash
                    )
                else:
                    recovered_ok = False
            else:
                recovered_ok = bool(
                    raw_path and raw_hash and verify_raw_artifact(root, raw_path, raw_hash)
                )
            if recovered_ok:
                checkpoint["completed_task_ids"] = sorted(
                    set(checkpoint["completed_task_ids"]) | {event["task_id"]}
                )
        unknown_tasks = {
            r["task_id"]
            for r in events
            if r.get("event") == "started" and r["attempt_id"] not in finishes
        }
        if unknown_tasks:
            checkpoint.setdefault("unknown_outcome_task_ids", [])
            checkpoint["unknown_outcome_task_ids"] = sorted(
                set(checkpoint["unknown_outcome_task_ids"]) | unknown_tasks
            )
            checkpoint["state"] = "interrupted_unknown_outcome"
            _atomic_json(root / "checkpoint.json", checkpoint)
        elif checkpoint.get("completed_task_ids"):
            _atomic_json(root / "checkpoint.json", checkpoint)
        completed = set(checkpoint["completed_task_ids"])
        for task in job["tasks"]:
            if task["task_id"] in completed or task["state"] in {
                "blocked",
                "cancelled",
                "quarantined",
            }:
                continue
            if task["task_id"] in unknown_tasks:
                continue
            if time.monotonic() - run_started > policy.max_run_seconds:
                checkpoint["state"] = "interrupted"
                _atomic_json(root / "checkpoint.json", checkpoint)
                break
            url = task.get("url")
            if url:
                try:
                    validate_url(
                        url,
                        allowed_hosts=allowed_hosts or set(),
                        allowed_ports={443, 80},
                        test_mode=test_mode,
                    )
                except ValueError as exc:
                    _append_jsonl(
                        attempt_log,
                        {
                            "event": "policy_rejected",
                            "run_id": job["run_id"],
                            "task_id": task["task_id"],
                            "request_fingerprint": task["request_fingerprint"],
                            "sanitized_url": sanitize_url(url),
                            "external_request_executed": False,
                            "failure_category": "policy_blocked",
                            "reason": redact(str(exc)),
                            "execution_mode": "mock",
                            "review_status": "unreviewed",
                        },
                    )
                    checkpoint["state"] = "partial_policy_blocked"
                    _atomic_json(root / "checkpoint.json", checkpoint)
                    continue
            sequence = attempt_seq.get(task["task_id"], 0)
            last_failure = None
            task_started = time.monotonic()
            for retry in range(policy.max_attempts):
                if time.monotonic() - task_started > policy.max_task_seconds:
                    last_failure = "retry_exhausted"
                    break
                schedule = checkpoint.setdefault("source_rate_state", {})
                source_key = str(task.get("source_candidate_id") or "unknown-source")
                now_dt = now().astimezone(UTC)
                rate_state = schedule.get(source_key, {})
                if isinstance(rate_state, str):
                    rate_state = {"last_started_at": rate_state}
                last_time = rate_state.get("last_started_at")
                wait_for = 0.0
                if last_time:
                    wait_for = max(
                        wait_for,
                        policy.minimum_interval_seconds
                        - (now_dt - datetime.fromisoformat(last_time)).total_seconds(),
                    )
                next_allowed = rate_state.get("next_allowed_at")
                if next_allowed:
                    wait_for = max(
                        wait_for,
                        (datetime.fromisoformat(next_allowed) - now_dt).total_seconds(),
                    )
                if wait_for > 0:
                    sleep(wait_for)
                started_dt = now().astimezone(UTC)
                started = started_dt.isoformat()
                request_times = checkpoint.setdefault("source_request_times", {}).setdefault(
                    source_key, []
                )
                parsed_times = [datetime.fromisoformat(value) for value in request_times]
                one_hour_ago = started_dt - timedelta(hours=1)
                one_day_ago = started_dt - timedelta(days=1)
                parsed_times = [value for value in parsed_times if value > one_day_ago]
                hourly = [value for value in parsed_times if value > one_hour_ago]
                budget_wait = 0.0
                if len(hourly) >= policy.max_requests_per_hour:
                    budget_wait = max(
                        budget_wait, (hourly[0] + timedelta(hours=1) - started_dt).total_seconds()
                    )
                if len(parsed_times) >= policy.max_requests_per_day:
                    budget_wait = max(
                        budget_wait,
                        (parsed_times[0] + timedelta(days=1) - started_dt).total_seconds(),
                    )
                if budget_wait > 0:
                    sleep(budget_wait)
                    started_dt = now().astimezone(UTC)
                    started = started_dt.isoformat()
                request_times[:] = [value.isoformat() for value in parsed_times]
                request_times.append(started)
                schedule[source_key] = {"last_started_at": started}
                _atomic_json(root / "checkpoint.json", checkpoint)
                sequence += 1
                attempt_seq[task["task_id"]] = sequence
                attempt_id = acquisition_attempt_identity(
                    source_url=sanitize_url(url or "mock://no-url"),
                    request_started_at=started,
                    retry_number=sequence,
                    request_fingerprint=task["request_fingerprint"],
                )
                record: dict[str, Any] = {
                    "attempt_id": attempt_id,
                    "task_id": task["task_id"],
                    "attempt_sequence": sequence,
                    "run_id": job["run_id"],
                    "source_id": task.get("source_candidate_id"),
                    "request_fingerprint": task["request_fingerprint"],
                    "request_started_at": started,
                    "request_method": "GET",
                    "sanitized_url": sanitize_url(url) if url else "mock://synthetic",
                    "execution_mode": "mock",
                    "retry_allowed": False,
                    "review_status": "unreviewed",
                }
                _append_jsonl(attempt_log, {"event": "started", **record})
                try:
                    if fault_hook:
                        fault_hook("before_request", record)
                        fault_hook("request_in_flight", record)
                    response = transport.request(task, policy.timeout_seconds)
                    if fault_hook:
                        fault_hook("response_received", record)
                    finished = now().astimezone(UTC).isoformat()
                    body = response.body
                    content_type = response.headers.get("Content-Type", "")
                    if fault_hook:
                        fault_hook("raw_validation", record)
                    declared_length = response.headers.get("Content-Length")
                    if (
                        declared_length
                        and declared_length.isdigit()
                        and int(declared_length) > policy.max_response_bytes
                    ):
                        raise OverflowError("declared_response_too_large")
                    decompressed_bytes = _bounded_decompress(
                        body,
                        response.headers.get("Content-Encoding", "identity"),
                        policy.max_response_bytes,
                    )
                    record.update(
                        {
                            "request_finished_at": finished,
                            "http_status": response.status,
                            "redirect_url": sanitize_url(response.final_url)
                            if response.final_url
                            else None,
                            "content_type": content_type,
                            "bytes": len(body),
                            "body_sha256": sha256_bytes(body),
                            "etag": response.headers.get("ETag"),
                            "last_modified": response.headers.get("Last-Modified"),
                            "retry_after": response.headers.get("Retry-After"),
                            "timeout": False,
                        }
                    )
                    if response.final_url and url:
                        validate_url(
                            response.final_url,
                            allowed_hosts=allowed_hosts or set(),
                            allowed_ports={443, 80},
                            test_mode=test_mode,
                        )
                    if (
                        len(body) > policy.max_response_bytes
                        or decompressed_bytes > policy.max_response_bytes
                    ):
                        raise OverflowError("response_too_large")
                    if response.status in {401, 403}:
                        record.update(
                            failure_category=f"http_{response.status}",
                            retry_allowed=False,
                            retry_reason="access denied; no retry",
                        )
                        last_failure = "permanent"
                        _append_jsonl(attempt_log, record)
                        attempts.append(record)
                        break
                    if response.status == 429 or response.status >= 500:
                        if response.status not in policy.retry_statuses:
                            record.update(
                                failure_category=f"http_{response.status}", retry_allowed=False
                            )
                            last_failure = "permanent"
                            _append_jsonl(attempt_log, record)
                            attempts.append(record)
                            break
                        delay = min(
                            policy.max_delay_seconds, policy.initial_delay_seconds * (2 ** (retry))
                        ) + max(0.0, jitter())
                        retry_after = response.headers.get("Retry-After", "")
                        if retry_after.isdigit():
                            delay = min(policy.max_delay_seconds, float(retry_after))
                        elif retry_after:
                            try:
                                retry_time = parsedate_to_datetime(retry_after).astimezone(UTC)
                                delay = min(
                                    policy.max_delay_seconds,
                                    max(0.0, (retry_time - now()).total_seconds()),
                                )
                            except (TypeError, ValueError, OverflowError):
                                pass
                        record.update(
                            failure_category=f"http_{response.status}",
                            retry_allowed=retry + 1 < policy.max_attempts,
                            retry_reason="bounded transient retry",
                            next_attempt_at=(now() + timedelta(seconds=delay))
                            .astimezone(UTC)
                            .isoformat(),
                        )
                        checkpoint["source_rate_state"][source_key]["next_allowed_at"] = record[
                            "next_attempt_at"
                        ]
                        _atomic_json(root / "checkpoint.json", checkpoint)
                        _append_jsonl(attempt_log, record)
                        attempts.append(record)
                        if retry + 1 < policy.max_attempts:
                            if fault_hook:
                                fault_hook("retry_wait", record)
                            continue
                        last_failure = "retry_exhausted"
                        break
                    if response.status == 304:
                        cached = task.get("cached_raw_path")
                        if (
                            not cached
                            or not Path(cached).is_file()
                            or sha256_bytes(Path(cached).read_bytes())
                            != task.get("cached_raw_sha256")
                        ):
                            record.update(
                                failure_category="validation_failure",
                                retry_allowed=False,
                                retry_reason="304 without intact cached raw",
                            )
                            last_failure = "permanent"
                            _append_jsonl(attempt_log, record)
                            attempts.append(record)
                            break
                        record.update(
                            outcome="not_modified_cached_raw_verified",
                            retry_allowed=False,
                            raw_sha256=task["cached_raw_sha256"],
                        )
                        _append_jsonl(attempt_log, record)
                        attempts.append(record)
                        last_failure = "success"
                        break
                    if not 200 <= response.status < 300:
                        record.update(
                            failure_category=f"http_{response.status}", retry_allowed=False
                        )
                        last_failure = "permanent"
                        _append_jsonl(attempt_log, record)
                        attempts.append(record)
                        break
                    if "html" in content_type.casefold() or body.lstrip().startswith(
                        (b"<!doctype html", b"<html")
                    ):
                        record.update(
                            failure_category="malformed_response",
                            retry_allowed=False,
                            retry_reason="HTTP 200 error HTML is not data",
                        )
                        last_failure = "permanent"
                        _append_jsonl(attempt_log, record)
                        attempts.append(record)
                        break
                    if not any(
                        t in content_type.casefold()
                        for t in ("json", "csv", "pdf", "octet-stream", "text/plain")
                    ):
                        record.update(failure_category="content_type_mismatch", retry_allowed=False)
                        last_failure = "permanent"
                        _append_jsonl(attempt_log, record)
                        attempts.append(record)
                        break
                    artifact_hash = sha256_bytes(body)
                    artifact = root / "raw" / f"sha256-{artifact_hash}.bin"
                    if artifact.exists() and sha256_bytes(artifact.read_bytes()) != artifact_hash:
                        raise ValueError("existing content-addressed raw is corrupt")
                    raw_reused = artifact.exists()
                    if not raw_reused:
                        tmp = artifact.with_name(f".{artifact.name}.{uuid.uuid4().hex}.partial")
                        try:
                            with tmp.open("xb") as stream:
                                stream.write(body)
                                stream.flush()
                                os.fsync(stream.fileno())
                            os.chmod(tmp, 0o600)
                            os.replace(tmp, artifact)
                        finally:
                            if tmp.exists():
                                tmp.unlink()
                    if fault_hook:
                        fault_hook("raw_saved", record)
                    record.update(
                        event="finished",
                        outcome="response_received_raw_saved_unreviewed",
                        raw_artifact=str(artifact.relative_to(root)),
                        raw_sha256=artifact_hash,
                        raw_reused=raw_reused,
                        retry_allowed=False,
                        validation_status="content_type_and_hash_only_not_semantic",
                    )
                    last_failure = "success"
                    _append_jsonl(attempt_log, record)
                    attempts.append(record)
                    if fault_hook:
                        fault_hook("attempt_finished", record)
                    break
                except Exception as exc:
                    finished = now().astimezone(UTC).isoformat()
                    category, retryable = _failure(exc)
                    record.update(
                        event="finished",
                        request_finished_at=finished,
                        failure_category=category,
                        failure_message=redact(str(exc)),
                        retry_allowed=retryable and retry + 1 < policy.max_attempts,
                        retry_reason="bounded transient error"
                        if retryable
                        else "permanent or unknown error",
                        timeout=category == "timeout",
                    )
                    _append_jsonl(attempt_log, record)
                    attempts.append(record)
                    if retryable and retry + 1 < policy.max_attempts:
                        delay = min(
                            policy.max_delay_seconds, policy.initial_delay_seconds * (2**retry)
                        ) + max(0.0, jitter())
                        record["next_attempt_at"] = (
                            (now() + timedelta(seconds=delay)).astimezone(UTC).isoformat()
                        )
                        checkpoint["source_rate_state"][source_key]["next_allowed_at"] = record[
                            "next_attempt_at"
                        ]
                        _atomic_json(root / "checkpoint.json", checkpoint)
                        continue
                    last_failure = "permanent"
                    break
                if stop_after_attempts is not None and len(attempts) >= stop_after_attempts:
                    checkpoint["state"] = "interrupted"
                    _atomic_json(root / "checkpoint.json", checkpoint)
                    return {
                        "status": "interrupted",
                        "attempts": attempts,
                        "mock_calls": getattr(transport, "calls", None),
                    }
            if last_failure == "success":
                completed.add(task["task_id"])
                checkpoint["completed_task_ids"] = sorted(completed)
                checkpoint["state"] = "running"
                checkpoint["updated_at"] = now().astimezone(UTC).isoformat()
                _atomic_json(root / "checkpoint.json", checkpoint)
                if fault_hook:
                    fault_hook("checkpoint_updated", checkpoint)
            else:
                task["state"] = (
                    "failed_permanent" if last_failure == "permanent" else "failed_retryable"
                )
                checkpoint["state"] = "partial"
                _atomic_json(root / "checkpoint.json", checkpoint)
            completed_attempts = len({r["attempt_id"] for r in attempts})
            if stop_after_attempts is not None and completed_attempts >= stop_after_attempts:
                checkpoint["state"] = "interrupted"
                _atomic_json(root / "checkpoint.json", checkpoint)
                return {
                    "status": "interrupted",
                    "completed": len(completed),
                    "attempts": attempts,
                    "mock_calls": getattr(transport, "calls", None),
                }
        checkpoint["state"] = "completed" if len(completed) == len(job["tasks"]) else "partial"
        checkpoint["completed_task_ids"] = sorted(completed)
        checkpoint["updated_at"] = now().astimezone(UTC).isoformat()
        _atomic_json(root / "checkpoint.json", checkpoint)
        if fault_hook:
            fault_hook("checkpoint_updated", checkpoint)
        return {
            "status": checkpoint["state"],
            "completed": len(completed),
            "attempts": attempts,
            "mock_calls": getattr(transport, "calls", None),
        }
    finally:
        lock.unlink(missing_ok=True)


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    if "event" not in record:
        record = {"event": "finished", **record}
    with path.open("ab") as stream:
        stream.write(canonical_json(record) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


def verify_raw_artifact(root: Path, relative: str, expected_sha256: str) -> bool:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("unsafe raw artifact path")
    base = root.resolve(strict=True)
    target = base / path
    if any(parent.is_symlink() for parent in [target, *target.parents] if parent != base):
        return False
    if base not in target.resolve(strict=False).parents:
        return False
    return (
        not target.is_symlink()
        and target.is_file()
        and sha256_bytes(target.read_bytes()) == expected_sha256
    )


def validate_policy(policy: dict[str, Any]) -> list[str]:
    errors = []
    if policy.get("terms_status", "unknown") not in {
        "permitted",
        "prohibited",
        "restricted",
        "unknown",
        "review_required",
    }:
        errors.append("invalid terms status")
    if policy.get("external_acquisition_enabled"):
        required = ("terms_status", "access_status", "automatic_acquisition_status", "save_status")
        if any(policy.get(key) != "permitted" for key in required):
            errors.append(
                "external acquisition requires explicit permission for terms, access, "
                "automation, and saving"
            )
    if policy.get("external_acquisition_enabled"):
        errors.append("production HTTP transport is not implemented in this phase")
    return errors


def _cli() -> int:
    import argparse
    import csv

    parser = argparse.ArgumentParser(description="Offline-first historical acquisition tools")
    sub = parser.add_subparsers(dest="command", required=True)
    pin = sub.add_parser("pin-git-input")
    pin.add_argument("--repo", type=Path, required=True)
    pin.add_argument("--repository", required=True)
    pin.add_argument("--commit", required=True)
    pin.add_argument("--path", required=True)
    pin.add_argument("--sha256")
    pin.add_argument("--output", type=Path, required=True)
    legacy = sub.add_parser("audit-legacy-manifest")
    legacy.add_argument("manifest", type=Path)
    verify_manifest = sub.add_parser("verify-pinned-manifest")
    verify_manifest.add_argument("manifest", type=Path)
    verify_manifest.add_argument("--repo", type=Path, required=True)
    tasks_cmd = sub.add_parser("tasks-from-csv")
    tasks_cmd.add_argument("csv", type=Path)
    tasks_cmd.add_argument("--plan-id", required=True)
    tasks_cmd.add_argument("--plan-version", required=True)
    tasks_cmd.add_argument("--output", type=Path, required=True)
    init = sub.add_parser("init-mock-run")
    init.add_argument("--tasks", type=Path, required=True)
    init.add_argument("--run-id", required=True)
    init.add_argument("--plan-id", required=True)
    init.add_argument("--plan-version", required=True)
    init.add_argument("--plan-hash", required=True)
    init.add_argument("--output", type=Path, required=True)
    run = sub.add_parser("run-mock")
    run.add_argument("run_dir", type=Path)
    run.add_argument("--responses", type=Path, required=True)
    run.add_argument("--synthetic-terms-permitted", action="store_true")
    run.add_argument("--max-attempts", type=int, default=4)
    run.add_argument("--max-bytes", type=int, default=5_000_000)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("run_dir", type=Path)
    raw = sub.add_parser("verify-raw")
    raw.add_argument("run_dir", type=Path)
    raw.add_argument("relative_path")
    raw.add_argument("sha256")
    args = parser.parse_args()

    if args.command == "pin-git-input":
        result = snapshot_git_input(
            {
                "repository": args.repository,
                "commit": args.commit,
                "path": args.path,
                "sha256": args.sha256,
            },
            args.repo,
            args.output,
        )
        print(json.dumps({k: v for k, v in result.items()}, sort_keys=True))
        return 0
    if args.command == "audit-legacy-manifest":
        print(json.dumps(audit_legacy_manifest(json.loads(args.manifest.read_text())), indent=2))
        return 0
    if args.command == "verify-pinned-manifest":
        errors = verify_pinned_manifest(json.loads(args.manifest.read_text()), args.repo)
        print(json.dumps({"status": "PASS" if not errors else "FAIL", "errors": errors}, indent=2))
        return 0 if not errors else 1
    if args.command == "tasks-from-csv":
        rows = list(csv.DictReader(args.csv.open(encoding="utf-8", newline="")))
        tasks = build_tasks(rows, args.plan_id, args.plan_version)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(canonical_json(tasks) + b"\n")
        print(
            json.dumps(
                {"plan_rows": len(rows), "task_count": len(tasks), "output": str(args.output)}
            )
        )
        return 0
    if args.command == "init-mock-run":
        tasks = json.loads(args.tasks.read_text())
        create_job(args.output, args.run_id, args.plan_id, args.plan_version, args.plan_hash, tasks)
        print(
            json.dumps(
                {"run_id": args.run_id, "task_count": len(tasks), "execution_mode": "mock_only"}
            )
        )
        return 0
    if args.command == "run-mock":
        if not args.synthetic_terms_permitted:
            raise SystemExit("synthetic-only mode requires explicit --synthetic-terms-permitted")
        entries = json.loads(args.responses.read_text())
        responses = [
            MockResponse(int(row["status"]), row.get("headers", {}), row["body"].encode())
            for row in entries
        ]
        result = run_mock_job(
            args.run_dir,
            MockTransport(responses),
            policy=RetryPolicy(max_attempts=args.max_attempts, max_response_bytes=args.max_bytes),
            terms_status="permitted",
        )
        print(json.dumps({k: v for k, v in result.items() if k != "attempts"}, sort_keys=True))
        return 0 if result["status"] in {"completed", "partial", "interrupted"} else 1
    if args.command == "inspect":
        job, checkpoint = validate_job(args.run_dir)
        events = [
            json.loads(line)
            for line in (args.run_dir / "attempts.jsonl").read_text().splitlines()
            if line
        ]
        print(
            json.dumps(
                {
                    "run_id": job["run_id"],
                    "task_count": len(job["tasks"]),
                    "checkpoint": checkpoint,
                    "attempt_events": len(events),
                    "unique_attempts": len({e["attempt_id"] for e in events}),
                },
                sort_keys=True,
            )
        )
        return 0
    if args.command == "verify-raw":
        ok = verify_raw_artifact(args.run_dir, args.relative_path, args.sha256)
        print("verified" if ok else "mismatch")
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(_cli())

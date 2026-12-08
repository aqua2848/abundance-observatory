"""Finalize a new private historical run and write an external freeze record."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from pipeline.historical_archive import sha256_file, validate_frozen_run


def finalize(
    run_dir: Path,
    registry_record: Path,
    *,
    phase: str,
    repository_commit: str,
    predecessor_run_id: str | None,
    schema_methodology_version: str,
    validation_status: str,
    validation_artifact: str = "validation/phase-8d1r-final-validation.json",
    execution_commit: str | None = None,
    strict_execution_binding: bool = False,
) -> dict[str, object]:
    run_dir = run_dir.resolve()
    registry_record = registry_record.resolve(strict=False)
    if not run_dir.is_dir() or not registry_record.parent.is_dir():
        raise ValueError("run and pre-created external freeze registry directory must exist")
    if registry_record == run_dir or run_dir in registry_record.parents:
        raise ValueError("freeze registry must be outside the run directory")
    sums = run_dir / "SHA256SUMS"
    pending_sums = run_dir / "SHA256SUMS.pending"
    pending_record = registry_record.with_suffix(registry_record.suffix + ".pending")
    if registry_record.exists():
        try:
            existing_record = json.loads(registry_record.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            existing_record = {}
        pending_sums = run_dir / "SHA256SUMS.pending"
        if pending_record.exists() or pending_sums.exists():
            if not pending_record.is_file():
                raise ValueError("published freeze has incomplete transaction artifacts")
            pending_payload = json.loads(pending_record.read_text(encoding="utf-8"))
            if pending_payload != existing_record:
                raise ValueError("published and pending freeze records differ")
            if pending_sums.exists() and pending_sums.read_bytes() != sums.read_bytes():
                raise ValueError("published and pending SHA256SUMS differ")
            # Validate the committed pair before removing recovery evidence. If
            # validation fails, retain the pending files for audit/recovery.
            if not validate_frozen_run(run_dir, existing_record):
                pending_record.unlink()
                if pending_sums.exists():
                    pending_sums.unlink()
                return existing_record
            raise ValueError("published freeze is invalid; pending recovery artifacts preserved")
        raise FileExistsError("refusing to overwrite a run with an existing freeze record")
    if sums.exists() and not pending_record.exists():
        raise FileExistsError("run already has SHA256SUMS; refusing to overwrite")
    validation_relative = Path(validation_artifact)
    if (
        validation_relative.is_absolute()
        or ".." in validation_relative.parts
        or not validation_artifact
    ):
        raise ValueError("validation artifact path must be a safe run-relative path")
    validation_path = run_dir / validation_relative
    if validation_path.is_symlink() or not validation_path.is_file():
        raise ValueError("final structured validation result is required")
    validation_result = json.loads(validation_path.read_text(encoding="utf-8"))
    if validation_result.get("status") != validation_status:
        raise ValueError("freeze validation status differs from final validation artifact")
    if validation_result.get("run_id") != run_dir.name:
        raise ValueError("final validation artifact run_id differs from run directory")
    if strict_execution_binding:
        if validation_result.get("execution_commit") != execution_commit:
            raise ValueError("execution commit must match final validation and freeze binding")
        regression_ref = validation_result.get("regression_results", {})
        if regression_ref.get("run_id") != run_dir.name:
            raise ValueError("regression evidence run ID differs from final validation")
    manifest_path = run_dir / "manifests" / "input-manifest.json"
    if not manifest_path.is_file():
        raise ValueError("input manifest missing")
    from pipeline.historical_archive import verify_input_manifest

    manifest_errors = verify_input_manifest(manifest_path, require_selected=True)
    if manifest_errors:
        raise ValueError("input manifest failed verification: " + "; ".join(manifest_errors))
    strict_fields: dict[str, object] = {}
    if strict_execution_binding:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("manifest_version") != 2:
            raise ValueError("strict freeze requires pinned input-manifest v2")
        generator = manifest.get("generator", {})
        generator_commit = generator.get("commit")
        generator_path = generator.get("path")
        generator_sha = generator.get("sha256")
        repository = generator.get("repository")
        if not all((repository, generator_commit, generator_path, generator_sha, execution_commit)):
            raise ValueError("strict freeze requires repository, generator and execution pins")
        commits = (generator_commit, execution_commit, repository_commit)
        if any(not re.fullmatch(r"[0-9a-f]{40}", str(value)) for value in commits):
            raise ValueError("strict freeze commits must be full 40-character object IDs")
        if execution_commit != generator_commit:
            raise ValueError("execution commit must match the executed generator commit")
        repo_root = Path(__file__).resolve().parent.parent
        for commit in commits:
            check = subprocess.run(
                ["git", "-C", str(repo_root), "cat-file", "-e", f"{commit}^{{commit}}"],
                capture_output=True,
            )
            if check.returncode:
                raise ValueError(f"commit object does not exist: {commit}")
        remote = subprocess.run(
            ["git", "-C", str(repo_root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        normalized = remote.removesuffix(".git").removesuffix("/")
        normalized = normalized.replace("https://github.com/", "").replace("git@github.com:", "")
        if normalized.casefold() != str(repository).casefold():
            raise ValueError("manifest repository identity differs from execution repository")
        blob = subprocess.run(
            ["git", "-C", str(repo_root), "show", f"{generator_commit}:{generator_path}"],
            capture_output=True,
            check=True,
        ).stdout
        if hashlib.sha256(blob).hexdigest() != generator_sha:
            raise ValueError("generator path hash differs from pinned Git blob")
        regression_ref = validation_result.get("regression_results", {})
        regression_path = regression_ref.get("path")
        regression_sha = regression_ref.get("sha256")
        if not regression_path or not regression_sha:
            raise ValueError("strict freeze requires a hash-bound regression result")
        relative_regression = Path(regression_path)
        if relative_regression.is_absolute() or ".." in relative_regression.parts:
            raise ValueError("regression result path is unsafe")
        regression_file = run_dir / relative_regression
        if (
            regression_file.is_symlink()
            or not regression_file.is_file()
            or sha256_file(regression_file) != regression_sha
        ):
            raise ValueError("regression result missing or hash mismatch")
        regression = json.loads(regression_file.read_text(encoding="utf-8"))
        if (
            regression.get("status") not in {"PASS", "PASS_WITH_WARNING"}
            or regression.get("execution_status") != "completed"
        ):
            raise ValueError("regression result is pending, incomplete or failed")
        if (
            regression.get("run_id") != run_dir.name
            or regression.get("execution_commit") != execution_commit
        ):
            raise ValueError("regression result run/commit does not match freeze")
        if (
            regression.get("exit_code") != 0
            or regression.get("execution_status") != "completed"
            or regression.get("failure_count") != 0
            or regression.get("error_count") != 0
        ):
            raise ValueError("regression result is not a successful completed test run")
        for path_key, hash_key in (
            ("log_path", "log_sha256"),
            ("junit_path", "junit_sha256"),
        ):
            evidence_value = regression.get(path_key)
            expected_hash = regression.get(hash_key)
            evidence_path = Path(evidence_value) if isinstance(evidence_value, str) else Path("/")
            if not evidence_value or evidence_path.is_absolute() or ".." in evidence_path.parts:
                raise ValueError(f"regression {path_key} is missing or unsafe")
            evidence_file = run_dir / evidence_path
            if (
                evidence_file.is_symlink()
                or not evidence_file.is_file()
                or sha256_file(evidence_file) != expected_hash
            ):
                raise ValueError(f"regression {path_key} hash mismatch")
        matrix_ref = validation_result.get("validation_matrix", {})
        matrix_path = matrix_ref.get("path")
        matrix_sha = matrix_ref.get("sha256")
        if not matrix_path or not matrix_sha:
            raise ValueError("strict freeze requires hash-bound T01-T47 validation matrix")
        matrix_relative = Path(matrix_path)
        if matrix_relative.is_absolute() or ".." in matrix_relative.parts:
            raise ValueError("validation matrix path is unsafe")
        matrix_file = run_dir / matrix_relative
        if (
            matrix_file.is_symlink()
            or not matrix_file.is_file()
            or sha256_file(matrix_file) != matrix_sha
        ):
            raise ValueError("validation matrix missing or hash mismatch")
        import csv

        with matrix_file.open(encoding="utf-8", newline="") as stream:
            matrix_rows = list(csv.DictReader(stream))
        declared_ids = matrix_ref.get("requirement_ids")
        if declared_ids is None:
            # Backward compatibility for the original 8D-4C1R T01-T47 matrix.
            required_ids = {f"T{i:02d}" for i in range(1, 48)}
        else:
            if (
                not isinstance(declared_ids, list)
                or not declared_ids
                or any(not isinstance(value, str) or not value for value in declared_ids)
                or len(declared_ids) != len(set(declared_ids))
            ):
                raise ValueError(
                    "validation matrix requirement_ids must be unique non-empty strings"
                )
            required_ids = set(declared_ids)
        ids = [row.get("requirement_id") for row in matrix_rows]
        if set(ids) != required_ids or len(ids) != len(required_ids):
            raise ValueError(
                "validation matrix must contain exactly its declared unique requirement IDs"
            )
        if any(
            row.get("mandatory", "").casefold() != "true"
            or row.get("execution_status") != "PASS"
            or not row.get("test_case")
            or not row.get("evidence_sha256")
            for row in matrix_rows
        ):
            raise ValueError("mandatory T01-T47 validation row is incomplete or not PASS")
        for row in matrix_rows:
            evidence_path = Path(row["evidence_path"])
            if evidence_path.is_absolute() or ".." in evidence_path.parts:
                raise ValueError("validation matrix evidence path is unsafe")
            evidence_file = run_dir / evidence_path
            if (
                evidence_file.is_symlink()
                or not evidence_file.is_file()
                or sha256_file(evidence_file) != row["evidence_sha256"]
            ):
                raise ValueError(
                    f"validation matrix evidence missing or hash mismatch: {row['requirement_id']}"
                )
        strict_fields = {
            "integrity_version": 2,
            "repository_identity": repository,
            "generator_commit": generator_commit,
            "generator_path": generator_path,
            "generator_sha256": generator_sha,
            "execution_commit": execution_commit,
            "freeze_operation_commit": repository_commit,
        }

    # Recover an interrupted publication only when the pending pair is complete.
    if pending_sums.exists() or pending_record.exists():
        if not pending_record.is_file() or not (pending_sums.is_file() or sums.is_file()):
            raise ValueError("incomplete freeze transaction; preserve artifacts for audit")
        pending_payload = json.loads(pending_record.read_text(encoding="utf-8"))
        if pending_payload.get("run_id") != run_dir.name:
            raise ValueError("pending freeze record does not match run")
        if pending_sums.is_file():
            os.replace(pending_sums, sums)
        elif sha256_file(sums) != pending_payload.get("sha256sums_sha256"):
            raise ValueError("published SHA256SUMS does not match pending freeze record")
        errors = validate_frozen_run(run_dir, pending_payload)
        if errors:
            raise ValueError(
                "prepared freeze failed verification; registry not published and "
                "recovery artifacts preserved: " + "; ".join(errors)
            )
        _publish_exclusive(pending_record, registry_record)
        errors = validate_frozen_run(run_dir, pending_payload)
        if errors:
            raise ValueError("published freeze failed verification: " + "; ".join(errors))
        return pending_payload

    for path in run_dir.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"symlink is not permitted in finalized run: {path}")
    files = sorted(p for p in run_dir.rglob("*") if p.is_file() and p != sums)
    if not files:
        raise ValueError("cannot finalize an empty run")
    entries = []
    for path in files:
        rel = path.relative_to(run_dir).as_posix()
        entries.append(f"{sha256_file(path)}  {rel}")
    sums.parent.mkdir(parents=True, exist_ok=True)
    for path in files:
        os.chmod(path, 0o600)
    for directory in sorted((p for p in run_dir.rglob("*") if p.is_dir()), reverse=True):
        os.chmod(directory, 0o700)
    os.chmod(run_dir, 0o700)
    sums_text = "\n".join(entries) + "\n"
    payload = {
        "run_id": run_dir.name,
        "phase": phase,
        "finalized_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "input_manifest_sha256": sha256_file(manifest_path),
        "final_validation_path": validation_relative.as_posix(),
        "final_validation_sha256": sha256_file(validation_path),
        "sha256sums_sha256": hashlib.sha256(sums_text.encode()).hexdigest(),
        "manifest_entry_count": len(entries),
        "validation_status": validation_status,
        "repository_commit": repository_commit,
        "schema_methodology_version": schema_methodology_version,
        "predecessor_run_id": predecessor_run_id,
        "review_status": "unreviewed",
        "status": "AUDIT_ONLY" if validation_status == "FAIL" else "FINALIZED",
        **strict_fields,
    }
    schema_path = (
        Path(__file__).resolve().parent.parent / "schemas/historical/freeze-record.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)
    # Two-phase publication. A crash leaves detectable pending files for recovery.
    _atomic_write(pending_sums, sums_text)
    _atomic_write(pending_record, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    os.replace(pending_sums, sums)
    _publish_exclusive(pending_record, registry_record)
    os.chmod(sums, 0o600)
    for directory in sorted((p for p in run_dir.rglob("*") if p.is_dir()), reverse=True):
        os.chmod(directory, 0o700)
    os.chmod(run_dir, 0o700)
    errors = validate_frozen_run(run_dir, payload)
    if errors:
        raise ValueError("run verification failed: " + "; ".join(errors))
    return payload


def _atomic_write(path: Path, text: str) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, path)
        dir_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _publish_exclusive(pending: Path, target: Path) -> None:
    # Hard-link publication is atomic and refuses an existing registry record.
    os.link(pending, target)
    os.chmod(target, 0o600)
    pending.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--freeze-record", type=Path, required=True)
    parser.add_argument("--phase", default="8D-1")
    parser.add_argument("--commit", required=True)
    parser.add_argument("--predecessor-run-id", default="20261206T220000Z-quality-coverage-audit")
    parser.add_argument("--schema-methodology-version", default="historical-archive-index-1.0")
    parser.add_argument(
        "--validation-status",
        choices=["PASS", "PASS_WITH_WARNING", "FAIL"],
        default="PASS_WITH_WARNING",
    )
    parser.add_argument(
        "--validation-artifact",
        default="validation/phase-8d1r-final-validation.json",
    )
    parser.add_argument("--execution-commit")
    parser.add_argument("--strict-execution-binding", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            finalize(
                args.run,
                args.freeze_record,
                phase=args.phase,
                repository_commit=args.commit,
                predecessor_run_id=args.predecessor_run_id,
                schema_methodology_version=args.schema_methodology_version,
                validation_status=args.validation_status,
                validation_artifact=args.validation_artifact,
                execution_commit=args.execution_commit,
                strict_execution_binding=args.strict_execution_binding,
            ),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

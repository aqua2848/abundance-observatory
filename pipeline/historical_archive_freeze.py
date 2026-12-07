"""Finalize a new private historical run and write an external freeze record."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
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
    manifest_path = run_dir / "manifests" / "input-manifest.json"
    if not manifest_path.is_file():
        raise ValueError("input manifest missing")
    from pipeline.historical_archive import verify_input_manifest

    manifest_errors = verify_input_manifest(manifest_path, require_selected=True)
    if manifest_errors:
        raise ValueError("input manifest failed verification: " + "; ".join(manifest_errors))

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
            ),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

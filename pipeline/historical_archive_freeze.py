"""Finalize a new private historical run and write an external freeze record."""

from __future__ import annotations

import argparse
import json
import os
import stat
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
) -> dict[str, object]:
    run_dir = run_dir.resolve()
    registry_record = registry_record.resolve()
    if not run_dir.is_dir() or not registry_record.parent.is_dir():
        raise ValueError("run and pre-created external freeze registry directory must exist")
    sums = run_dir / "SHA256SUMS"
    if sums.exists() or registry_record.exists():
        raise FileExistsError("refusing to overwrite a finalized run or freeze record")
    files = sorted(p for p in run_dir.rglob("*") if p.is_file() and p != sums)
    if not files:
        raise ValueError("cannot finalize an empty run")
    entries = []
    for path in files:
        rel = path.relative_to(run_dir).as_posix()
        entries.append(f"{sha256_file(path)}  {rel}")
    sums.write_text("\n".join(entries) + "\n", encoding="utf-8")
    os.chmod(sums, 0o600)
    for path in files:
        os.chmod(path, 0o600)
    for directory in sorted((p for p in run_dir.rglob("*") if p.is_dir()), reverse=True):
        os.chmod(directory, 0o700)
    os.chmod(run_dir, 0o700)
    manifest = run_dir / "manifests" / "input-manifest.json"
    if not manifest.is_file():
        raise ValueError("input manifest missing")
    payload = {
        "run_id": run_dir.name,
        "phase": phase,
        "finalized_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "input_manifest_sha256": sha256_file(manifest),
        "sha256sums_sha256": sha256_file(sums),
        "manifest_entry_count": len(entries),
        "validation_status": validation_status,
        "repository_commit": repository_commit,
        "schema_methodology_version": schema_methodology_version,
        "predecessor_run_id": predecessor_run_id,
        "review_status": "unreviewed",
        "status": "FINALIZED",
    }
    schema_path = (
        Path(__file__).resolve().parent.parent / "schemas/historical/freeze-record.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)
    errors = validate_frozen_run(run_dir, payload)
    if errors:
        raise ValueError("run verification failed: " + "; ".join(errors))
    registry_record.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(registry_record.parent, 0o700)
    fd = os.open(registry_record, os.O_WRONLY | os.O_CREAT | os.O_EXCL, stat.S_IRUSR | stat.S_IWUSR)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    os.chmod(registry_record, 0o600)
    return payload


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
            ),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

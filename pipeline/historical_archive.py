"""Additive, deterministic helpers for the historical observation archive.

These helpers build indexes and validate provenance; they do not assert that
two records describe the same real-world fact without an explicit review.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

UNKNOWN = {"", "unknown", "null", "none", "n/a", "not_applicable"}


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def stable_id(prefix: str, identity: dict[str, Any]) -> str:
    digest = hashlib.sha256(canonical_json(identity).encode("utf-8")).hexdigest()[:20]
    return f"{prefix}-{digest}"


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def series_identity(attributes: dict[str, Any]) -> str:
    """Hash the complete measurement definition, retaining unknown vs N/A."""
    required = (
        "indicator_id",
        "region_code",
        "region_definition",
        "population",
        "measure",
        "method",
        "unit",
        "denominator",
        "base_year",
        "currency",
        "real_currency_base_year",
        "deflator",
        "seasonal_adjustment",
        "frequency",
        "aggregation",
        "quality_boundary",
        "methodology_version",
    )
    identity = {
        key: attributes.get(key) if attributes.get(key) not in (None, "") else "unknown"
        for key in required
    }
    identity["series_id_source"] = attributes.get("source_series_id", "unknown")
    return stable_id("series", identity)


def fact_candidate_identity(series_id: str, period: str, scope: str = "") -> str:
    return stable_id(
        "fact-candidate", {"series_id": series_id, "observation_period": period, "scope": scope}
    )


def observation_revision_identity(
    fact_candidate_id: str, source_version_id: str, release_status: str
) -> str:
    return stable_id(
        "observation-revision",
        {
            "fact_candidate_id": fact_candidate_id,
            "source_version_id": source_version_id,
            "release_status": release_status,
        },
    )


def validate_cutoff_reference(
    *, observation_mode: str, temporal_eligibility: str, cutoff: str, available_at: str | None
) -> list[str]:
    errors: list[str] = []
    if observation_mode != "point_in_time_reconstruction":
        errors.append("PIT cutoff references must use point_in_time_reconstruction")
    if temporal_eligibility != "eligible":
        errors.append("PIT cutoff reference is not temporally eligible")
    if not available_at:
        errors.append("availability date is unknown")
    elif available_at > cutoff:
        errors.append("source became available after cutoff")
    return errors


def validate_admissibility(
    *, temporal_eligibility: str, content_status: str, admissibility: str
) -> list[str]:
    errors: list[str] = []
    if temporal_eligibility != "eligible" and admissibility == "usable":
        errors.append("ineligible or uncertain evidence cannot be usable for PIT")
    if (
        content_status not in {"claim_confirmed", "partially_confirmed"}
        and admissibility == "usable"
    ):
        errors.append("unconfirmed content cannot be usable")
    return errors


def validate_unknowns(record: dict[str, Any], known_fields: set[str]) -> list[str]:
    return [
        f"unknown field {key} has an inferred value"
        for key, value in record.items()
        if key not in known_fields and value not in (None, "", "unknown", "not_applicable")
    ]


def decimal_equal(left: str, right: str) -> bool:
    try:
        return Decimal(left) == Decimal(right)
    except (InvalidOperation, TypeError):
        return left == right


def classify_acquisition(
    *,
    http_status: int | None,
    content_type: str | None,
    payload_kind: str,
    complete: bool,
    original_source: bool = True,
) -> str:
    """Classify transport and payload; HTTP success alone is insufficient."""
    if http_status is None:
        return "not_retrieved"
    if http_status < 200 or http_status >= 300:
        return "retrieval_failed"
    content = (content_type or "").lower()
    if payload_kind in {"challenge", "error_page"} or (
        "html" in content and payload_kind not in {"html_document", "official_summary"}
    ):
        return "retrieval_failed"
    if not complete or payload_kind == "partial":
        return "partial_retrieval"
    if not original_source:
        return "secondary_source_only"
    if payload_kind == "official_summary":
        return "official_summary_only"
    if payload_kind in {"pdf", "csv", "json", "html_document"}:
        return "original_source_retrieved"
    return "content_unverified"


def is_numeric_observation(value: Any, record_status: str) -> bool:
    if record_status in {"retrieval_failed", "not_retrieved", "unconfirmed", "missing"}:
        return False
    if value is None or value == "":
        return False
    try:
        Decimal(str(value))
    except InvalidOperation:
        return False
    return True


def validate_coverage_record(row: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    numerator, denominator = row.get("numerator"), row.get("denominator")
    if numerator is None or denominator is None:
        if row.get("coverage") is not None:
            errors.append("undefined count requires null coverage")
        return errors
    if numerator < 0 or denominator < 0 or numerator > denominator:
        errors.append("coverage counts must satisfy 0 <= numerator <= denominator")
    if denominator == 0 and row.get("coverage") is not None:
        errors.append("zero denominator requires null coverage")
    return errors


def repair_intercharacter_spacing(text: str) -> str:
    """Undo a known alternating-character whitespace corruption only."""
    if not text or "  " not in text:
        return text
    if all(index % 2 == 0 or char == " " for index, char in enumerate(text)):
        return "".join(char for index, char in enumerate(text) if index % 2 == 0)
    return text


def read_csv(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(
    path: str | Path, rows: list[dict[str, Any]], fields: list[str] | None = None
) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with target.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build_coverage_row(
    coverage_type: str,
    numerator: int | None,
    denominator: int | None,
    *,
    scope: str,
    exclusions: str = "none",
) -> dict[str, Any]:
    if numerator is None or denominator is None:
        return {
            "coverage_type": coverage_type,
            "scope": scope,
            "numerator": numerator,
            "denominator": denominator,
            "coverage": None,
            "zero_denominator_status": "undefined_frame",
            "exclusions": exclusions,
            "review_status": "unreviewed",
        }
    if numerator < 0 or denominator < 0 or numerator > denominator:
        raise ValueError("coverage counts must satisfy 0 <= numerator <= denominator")
    return {
        "coverage_type": coverage_type,
        "scope": scope,
        "numerator": numerator,
        "denominator": denominator,
        "coverage": (numerator / denominator) if denominator else None,
        "zero_denominator_status": "not_applicable" if denominator == 0 else "defined",
        "exclusions": exclusions,
        "review_status": "unreviewed",
    }


def validate_endpoint_rows(rows: Iterable[dict[str, str]], archive_refs: set[str]) -> list[str]:
    errors: list[str] = []
    for index, row in enumerate(rows, start=2):
        for endpoint in ("first", "last"):
            ref = row.get(f"{endpoint}_archive_ref", "")
            if not ref or ref not in archive_refs:
                errors.append(f"row {index}: unresolved {endpoint} archive reference {ref!r}")
    return errors


def validate_frozen_run(run_dir: str | Path, freeze_record: dict[str, Any]) -> list[str]:
    root = Path(run_dir)
    errors: list[str] = []
    sums = root / "SHA256SUMS"
    if not sums.is_file():
        return ["SHA256SUMS missing"]
    actual = sha256_file(sums)
    if actual != freeze_record.get("sha256sums_sha256"):
        errors.append("SHA256SUMS hash differs from freeze record")
    listed = 0
    listed_paths: set[str] = set()
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        relative = Path(rel)
        if relative.is_absolute() or ".." in relative.parts:
            errors.append(f"unsafe manifest path: {rel}")
            continue
        if rel in listed_paths:
            errors.append(f"duplicate manifest path: {rel}")
        listed_paths.add(rel)
        file_path = root / rel
        listed += 1
        if not file_path.is_file():
            errors.append(f"listed file missing: {rel}")
        elif sha256_file(file_path) != digest:
            errors.append(f"hash mismatch: {rel}")
    if listed != freeze_record.get("manifest_entry_count"):
        errors.append("manifest entry count differs from freeze record")
    actual_paths = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path != sums
    }
    if actual_paths != listed_paths:
        errors.append("run file set differs from the frozen manifest")
    if freeze_record.get("status") != "FINALIZED":
        errors.append("freeze record is not FINALIZED")
    return errors


def verify_input_manifest(manifest_path: str | Path) -> list[str]:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    errors: list[str] = []
    for item in manifest.get("inputs", []):
        path = Path(item["path"])
        if not path.is_file():
            errors.append(f"missing input: {path}")
        elif sha256_file(path) != item["sha256"]:
            errors.append(f"input hash mismatch: {path}")
    return errors

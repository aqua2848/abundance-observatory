"""Additive, deterministic helpers for the historical observation archive.

These helpers build indexes and validate provenance; they do not assert that
two records describe the same real-world fact without an explicit review.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import subprocess
from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UNKNOWN = {"", "unknown", "null", "none", "n/a"}
KNOWN_NOT_APPLICABLE = "not_applicable"
DEFAULT_COVERAGE_TOLERANCE = 1e-12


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


def _is_unknown(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip().casefold() in UNKNOWN)


def series_identity(attributes: dict[str, Any], *, provenance_scope: str | None = None) -> str:
    """Hash a measurement definition; incomplete definitions require provenance scope."""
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
    identity: dict[str, Any] = {}
    missing = []
    for key in required:
        value = attributes.get(key)
        if _is_unknown(value):
            identity[key] = "unknown"
            missing.append(key)
        else:
            identity[key] = value.strip() if isinstance(value, str) else value
    source_series_id = attributes.get("source_series_id")
    if _is_unknown(source_series_id):
        identity["series_id_source"] = "unknown"
        missing.append("source_series_id")
    else:
        identity["series_id_source"] = source_series_id.strip()
    if missing:
        if not provenance_scope:
            raise ValueError(
                "incomplete Series identity requires provenance_scope: " + ", ".join(missing)
            )
        identity["provenance_scope"] = provenance_scope
    else:
        identity["provenance_scope"] = None
    return stable_id("series", identity)


def fact_candidate_identity(
    series_id: str, period: str, scope: str = "", *, provenance_scope: str | None = None
) -> str:
    period_unknown = _is_unknown(period)
    series_unknown = _is_unknown(series_id)
    if (period_unknown or series_unknown) and not provenance_scope:
        raise ValueError("unknown Series or period requires fact provenance_scope")
    return stable_id(
        "fact-candidate",
        {
            "series_id": series_id if not series_unknown else "unknown",
            "observation_period": period if not period_unknown else "unknown",
            "scope": scope if not _is_unknown(scope) else "unknown",
            "provenance_scope": provenance_scope if period_unknown or series_unknown else None,
        },
    )


def observation_revision_identity(
    fact_candidate_id: str,
    source_version_id: str,
    release_status: str,
    *,
    provenance_scope: str | None = None,
) -> str:
    unresolved = _is_unknown(source_version_id) or _is_unknown(release_status)
    if unresolved and not provenance_scope:
        raise ValueError("unknown source version or release status requires provenance_scope")
    return stable_id(
        "observation-revision",
        {
            "fact_candidate_id": fact_candidate_id,
            "source_version_id": source_version_id
            if not _is_unknown(source_version_id)
            else "unknown",
            "release_status": release_status if not _is_unknown(release_status) else "unknown",
            "provenance_scope": provenance_scope if unresolved else None,
        },
    )


def validate_cutoff_reference(
    *,
    observation_mode: str,
    temporal_eligibility: str | None = None,
    cutoff: str,
    available_at: str | dict[str, Any] | None,
    date_precision: str | None = None,
    available_timezone: str | None = None,
    cutoff_timezone: str = "UTC",
) -> list[str]:
    errors: list[str] = []
    if observation_mode != "point_in_time_reconstruction":
        errors.append("PIT cutoff references must use point_in_time_reconstruction")
    try:
        zone = ZoneInfo(cutoff_timezone)
    except (ZoneInfoNotFoundError, TypeError):
        return errors + ["INVALID_CUTOFF_TIMEZONE"]
    try:
        cutoff_date = date.fromisoformat(cutoff[:10])
    except (TypeError, ValueError):
        return errors + ["INVALID_CUTOFF_DATE"]
    fact: dict[str, Any] | None
    if isinstance(available_at, dict):
        fact = dict(available_at)
        if fact.get("precision") == "datetime" and isinstance(fact.get("value"), str):
            try:
                parsed = datetime.fromisoformat(fact["value"].replace("Z", "+00:00"))
                if parsed.tzinfo is None and fact.get("timezone"):
                    fact["value"] = parsed.replace(tzinfo=ZoneInfo(fact["timezone"])).isoformat()
            except (ValueError, ZoneInfoNotFoundError):
                pass
    elif available_at is None or not isinstance(available_at, str) or not available_at.strip():
        fact = None
    else:
        value = available_at.strip()
        precision = date_precision
        if precision is None:
            if re.fullmatch(r"\d{4}", value):
                precision = "year"
            elif re.fullmatch(r"\d{4}-\d{2}", value):
                precision = "month"
            elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                precision = "date"
            else:
                precision = "datetime"
        fact = {"value": value, "precision": precision, "timezone": available_timezone}
        if precision == "datetime":
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                fact = {"value": value, "precision": "unknown", "timezone": available_timezone}
            else:
                if parsed.tzinfo is None and available_timezone:
                    try:
                        fact["value"] = parsed.replace(
                            tzinfo=ZoneInfo(available_timezone)
                        ).isoformat()
                    except ZoneInfoNotFoundError:
                        fact["value"] = value
                        fact["timezone"] = None
    if fact is None:
        computed, reason = "uncertain", "UNKNOWN_PUBLICATION_DATE"
    else:
        precision = fact.get("precision")
        value = fact.get("value")
        if precision not in {"datetime", "date", "month", "year", "unknown"}:
            computed, reason = "uncertain", "INVALID_DATE_PRECISION"
        elif precision == "datetime" and isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                computed, reason = "uncertain", "INVALID_DATE_VALUE"
            else:
                if parsed.tzinfo is None:
                    computed, reason = "uncertain", "MISSING_TIMEZONE"
                else:
                    from pipeline.historical import _fact_eligibility

                    computed, reason = _fact_eligibility(fact, cutoff_date, zone)
        else:
            from pipeline.historical import _fact_eligibility

            computed, reason = _fact_eligibility(fact, cutoff_date, zone)
    if computed != "eligible":
        errors.append(f"TEMPORAL_{computed.upper()}:{reason}")
    if temporal_eligibility is not None and temporal_eligibility != computed:
        errors.append(f"DECLARED_ELIGIBILITY_MISMATCH:{temporal_eligibility}!={computed}")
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


def is_numeric_observation(
    value: Any,
    record_status: str,
    *,
    record_role: str | None = None,
    revision_status: str | None = None,
) -> bool:
    if str(record_status or "").casefold() in {
        "retrieval_failed",
        "not_retrieved",
        "unconfirmed",
        "missing",
        "unknown",
        "not_checked",
    }:
        return False
    if record_role in {"cutoff_reference", "cutoff_reference_view_not_new_acquisition"}:
        return False
    if revision_status == "metadata_revision_of_3A_WDI_fact":
        return False
    if value is None or not str(value).strip() or str(value).strip().casefold() in UNKNOWN:
        return False
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return False
    return number.is_finite()


def acquisition_attempt_identity(
    *,
    source_url: str,
    request_started_at: str | None,
    retry_number: int,
    request_fingerprint: str | None = None,
) -> str:
    """Identify one transport attempt; retries are distinct even for identical URLs."""
    if retry_number < 0:
        raise ValueError("retry_number must be nonnegative")
    return stable_id(
        "acquisition-attempt",
        {
            "source_url": source_url,
            "request_started_at": request_started_at or "unknown",
            "retry_number": retry_number,
            "request_fingerprint": request_fingerprint or "unknown",
        },
    )


def validate_coverage_record(
    row: dict[str, Any], *, ratio_tolerance: float = DEFAULT_COVERAGE_TOLERANCE
) -> list[str]:
    errors: list[str] = []
    numerator, denominator = row.get("numerator"), row.get("denominator")
    coverage = row.get("coverage")
    if not math.isfinite(ratio_tolerance) or ratio_tolerance < 0:
        return ["ratio tolerance must be a finite nonnegative value"]
    for key, value in (("numerator", numerator), ("denominator", denominator)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            errors.append(f"{key} must be an integer or null")
    if any(
        value is not None and (isinstance(value, bool) or not isinstance(value, int))
        for value in (numerator, denominator)
    ):
        return errors
    for key, value in (("numerator", numerator), ("denominator", denominator)):
        if value is not None and value < 0:
            errors.append(f"{key} must be nonnegative")
    if coverage is not None:
        if isinstance(coverage, bool) or not isinstance(coverage, (int, float)):
            errors.append("coverage must be a finite number or null")
        elif not math.isfinite(float(coverage)) or not 0 <= coverage <= 1:
            errors.append("coverage must be finite and in [0, 1]")
    if numerator is None or denominator is None:
        if coverage is not None:
            errors.append("undefined count requires null coverage")
        return errors
    if numerator > denominator:
        errors.append("coverage counts must be integers satisfying 0 <= numerator <= denominator")
    if denominator == 0 and coverage is not None:
        errors.append("zero denominator requires null coverage")
    elif denominator > 0 and coverage is not None and isinstance(coverage, (int, float)):
        expected = numerator / denominator
        if math.isfinite(float(coverage)) and abs(float(coverage) - expected) > ratio_tolerance:
            errors.append("coverage ratio does not match numerator / denominator")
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
    errors = validate_coverage_record(
        {"numerator": numerator, "denominator": denominator, "coverage": None}
    )
    if errors:
        raise ValueError("; ".join(errors))
    if numerator is None or denominator is None:
        raise AssertionError("unreachable undefined coverage counts")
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


def resolve_reference_candidates(
    reference: dict[str, Any], candidates: Iterable[dict[str, Any]]
) -> dict[str, Any]:
    """Resolve only a unique legacy-ID match; keep candidate order irrelevant."""
    candidate_list = sorted(candidates, key=lambda row: str(row.get("archive_record_ref", "")))
    exact: list[str] = []
    conflicts: list[dict[str, Any]] = []
    temporal_exclusions: list[dict[str, Any]] = []
    for candidate in candidate_list:
        candidate_mode = candidate.get("observation_mode")
        declared_eligibility = candidate.get("temporal_eligibility")
        temporal_reason = None
        if reference.get("observation_mode") == "point_in_time_reconstruction":
            if candidate_mode in {"retrospective_revised", "retrospective_evaluation"}:
                temporal_reason = "retrospective mode cannot resolve a PIT cutoff reference"
            elif declared_eligibility == "ineligible":
                temporal_reason = "candidate is declared temporally ineligible"
            elif declared_eligibility == "uncertain":
                temporal_reason = "candidate temporal eligibility is uncertain"
            elif candidate.get("available_at") and reference.get("cutoff"):
                temporal_errors = validate_cutoff_reference(
                    observation_mode="point_in_time_reconstruction",
                    cutoff=str(reference["cutoff"]),
                    cutoff_timezone=str(reference.get("cutoff_timezone", "UTC")),
                    available_at=candidate["available_at"],
                    date_precision=candidate.get("date_precision"),
                    available_timezone=candidate.get("available_timezone"),
                )
                if temporal_errors:
                    temporal_reason = "; ".join(temporal_errors)
        if temporal_reason:
            temporal_exclusions.append(
                {
                    "archive_record_ref": candidate.get("archive_record_ref", ""),
                    "reason": temporal_reason,
                }
            )
            continue
        mismatch = []
        for key in (
            "legacy_observation_id",
            "source_id",
            "source_version_id",
            "value",
            "observation_mode",
        ):
            left = reference.get(key)
            right = candidate.get(key)
            if not _is_unknown(left) and not _is_unknown(right) and str(left) != str(right):
                mismatch.append(key)
        ref_dims = reference.get("dimensions", {}) or {}
        candidate_dims = candidate.get("dimensions", {}) or {}
        for key, left in ref_dims.items():
            right = candidate_dims.get(key)
            if not _is_unknown(left) and not _is_unknown(right) and left != right:
                mismatch.append(f"dimension:{key}")
        record_id = str(candidate.get("archive_record_ref", ""))
        if mismatch:
            conflicts.append({"archive_record_ref": record_id, "conflicts": sorted(mismatch)})
        else:
            exact.append(record_id)
    exact = sorted(set(exact))
    all_ids = sorted({str(row.get("archive_record_ref", "")) for row in candidate_list})
    if len(exact) == 1:
        status, selected, reason = (
            "resolved_exact",
            exact[0],
            "one candidate agrees on all known provenance and dimensions",
        )
    elif len(exact) > 1:
        status, selected, reason = (
            "ambiguous",
            "",
            "multiple candidates agree; no order-based selection",
        )
    elif candidate_list and len(temporal_exclusions) == len(candidate_list):
        status, selected, reason = (
            "temporally_ineligible",
            "",
            "all candidates are temporally unavailable for this PIT cutoff",
        )
    elif candidate_list:
        status, selected, reason = "conflicting", "", "all candidates conflict with known fields"
    else:
        status, selected, reason = "unresolved", "", "no candidate supplied"
    return {
        "resolution_status": status,
        "archive_record_ref": selected,
        "candidate_archive_record_refs": all_ids,
        "candidate_count": len(all_ids),
        "candidate_exclusion_reasons": sorted(
            conflicts + temporal_exclusions, key=lambda row: row["archive_record_ref"]
        ),
        "resolution_reason": reason,
    }


def validate_archive_indexes(
    *,
    archive_rows: list[dict[str, Any]],
    series_ids: set[str],
    fact_rows: list[dict[str, Any]],
    source_version_pairs: set[tuple[str, str]],
    cutoff_rows: list[dict[str, Any]],
    endpoint_rows: list[dict[str, Any]],
) -> list[str]:
    errors: list[str] = []
    archive_by_id = {row.get("archive_record_ref"): row for row in archive_rows}
    if len(archive_by_id) != len(archive_rows):
        errors.append("duplicate archive_record_ref")
    fact_ids = {row.get("fact_candidate_id") for row in archive_rows}
    revisions = {
        row.get("observation_revision_id")
        for row in archive_rows
        if row.get("observation_revision_id")
    }
    legacy_facts = {
        row.get("legacy_fact_candidate_id")
        for row in archive_rows
        if row.get("legacy_fact_candidate_id")
    }
    sources = {source_id for source_id, _ in source_version_pairs}
    for row in archive_rows:
        if row.get("series_id") not in series_ids:
            errors.append(f"archive {row.get('archive_record_ref')} has missing Series")
        if row.get("fact_candidate_id") not in fact_ids:
            errors.append(f"archive {row.get('archive_record_ref')} has missing fact candidate")
        if row.get("source_id") and row.get("source_id") not in sources:
            errors.append(f"archive {row.get('archive_record_ref')} has missing source")
        if (
            row.get("source_version_id")
            and (row.get("source_id"), row.get("source_version_id")) not in source_version_pairs
        ):
            errors.append(f"archive {row.get('archive_record_ref')} has missing source version")
        if row.get("review_status") != "unreviewed":
            errors.append(f"archive {row.get('archive_record_ref')} is not unreviewed")
        if (
            row.get("revision_status") == "metadata_revision_of_3A_WDI_fact"
            and row.get("numeric_observation") == "true"
        ):
            errors.append(
                f"metadata correction {row.get('archive_record_ref')} counted as a measurement"
            )
        if (
            row.get("record_role") == "cutoff_reference"
            and row.get("numeric_observation") == "true"
        ):
            errors.append(
                f"cutoff reference {row.get('archive_record_ref')} counted as a measurement"
            )
        if (
            row.get("legacy_fact_candidate_id")
            and row["legacy_fact_candidate_id"] not in legacy_facts
        ):
            errors.append(
                f"archive {row.get('archive_record_ref')} has missing legacy fact candidate"
            )
    for row in fact_rows:
        if (
            row.get("relation") != "cutoff_reference"
            and row.get("fact_candidate_id") not in fact_ids
        ):
            errors.append(
                f"crosswalk row {row.get('legacy_artifact_row_id')} has missing fact candidate"
            )
        if (
            row.get("relation") != "cutoff_reference"
            and row.get("observation_revision_id")
            and row["observation_revision_id"] not in revisions
        ):
            errors.append(f"crosswalk row {row.get('legacy_artifact_row_id')} has missing revision")
    valid_resolution = {
        "resolved_exact",
        "ambiguous",
        "unresolved",
        "conflicting",
        "temporally_ineligible",
    }
    for row in cutoff_rows:
        ref = row.get("archive_record_ref")
        status = row.get("resolution_status")
        if status not in valid_resolution:
            errors.append(f"cutoff {row.get('cutoff_reference_id')} has invalid resolution status")
        if status == "resolved_exact" and ref not in archive_by_id:
            errors.append(
                f"resolved cutoff {row.get('cutoff_reference_id')} points to missing archive"
            )
        if status != "resolved_exact" and ref:
            errors.append(
                f"unresolved cutoff {row.get('cutoff_reference_id')} has selected archive ref"
            )
        try:
            candidates = json.loads(row.get("candidate_archive_record_refs_json", "[]"))
        except json.JSONDecodeError:
            errors.append(f"cutoff {row.get('cutoff_reference_id')} has invalid candidates JSON")
            continue
        if not isinstance(candidates, list) or any(
            candidate not in archive_by_id for candidate in candidates
        ):
            errors.append(
                f"cutoff {row.get('cutoff_reference_id')} contains missing archive candidate"
            )
    for row in endpoint_rows:
        for end in ("first", "last"):
            ref = row.get(f"{end}_archive_ref", "")
            if not ref or ref not in archive_by_id:
                errors.append(f"endpoint {row.get('series_id')} {end} ref missing")
                continue
            archived = archive_by_id[ref]
            dims = archived.get("original_dimensions_json", "{}")
            try:
                parsed = json.loads(dims) if isinstance(dims, str) else dims
            except json.JSONDecodeError:
                errors.append(f"endpoint {row.get('series_id')} {end} has invalid dimensions")
                continue
            expected_year = str(row.get(f"{end}_year", ""))
            period = str(archived.get("observation_period", ""))
            if period[:4] != expected_year:
                errors.append(f"endpoint {row.get('series_id')} {end} period mismatch")
            value = str(row.get(f"{end}_value", ""))
            if not decimal_equal(str(archived.get("value", "")), value):
                errors.append(f"endpoint {row.get('series_id')} {end} value mismatch")
            if row.get("series_id") and parsed.get("series_id") != row.get("series_id"):
                errors.append(f"endpoint {row.get('series_id')} {end} Series mismatch")
            if row.get("region") and parsed.get("region_normalized_for_candidate_matching") not in (
                None,
                "",
                "unknown",
                row.get("region"),
            ):
                errors.append(f"endpoint {row.get('series_id')} {end} region mismatch")
            if row.get("unit") and parsed.get("unit") not in (None, "", "unknown", row.get("unit")):
                errors.append(f"endpoint {row.get('series_id')} {end} unit mismatch")
    return errors


def validate_frozen_run(run_dir: str | Path, freeze_record: dict[str, Any]) -> list[str]:
    root = Path(run_dir)
    errors: list[str] = []
    if root.is_symlink():
        return ["run root is a symlink"]
    root = root.resolve()
    if any(path.is_symlink() for path in root.rglob("*")):
        errors.append("run contains a symlink")
    sums = root / "SHA256SUMS"
    if sums.is_symlink() or not sums.is_file():
        return errors + ["SHA256SUMS missing"]
    actual = sha256_file(sums)
    if actual != freeze_record.get("sha256sums_sha256"):
        errors.append("SHA256SUMS hash differs from freeze record")
    input_manifest = root / "manifests" / "input-manifest.json"
    if input_manifest.is_symlink() or not input_manifest.is_file():
        errors.append("input manifest missing or symlinked")
    else:
        if sha256_file(input_manifest) != freeze_record.get("input_manifest_sha256"):
            errors.append("input manifest hash differs from freeze record")
        # Frozen legacy 8D-1 manifests may repeat a path as separate lineage references.
        errors.extend(verify_input_manifest(input_manifest, allow_duplicate_identical=True))
        if freeze_record.get("integrity_version") == 2:
            try:
                manifest = json.loads(input_manifest.read_text(encoding="utf-8"))
                generator = manifest.get("generator", {})
                pairs = {
                    "repository_identity": generator.get("repository"),
                    "generator_commit": generator.get("commit"),
                    "generator_path": generator.get("path"),
                    "generator_sha256": generator.get("sha256"),
                    "execution_commit": manifest.get("execution", {}).get("commit"),
                }
                for key, value in pairs.items():
                    if value != freeze_record.get(key):
                        errors.append(f"freeze record {key} differs from input manifest")
                if freeze_record.get("freeze_operation_commit") != freeze_record.get(
                    "repository_commit"
                ):
                    errors.append(
                        "freeze operation commit differs from legacy repository_commit field"
                    )
                for commit_field in (
                    "generator_commit",
                    "execution_commit",
                    "freeze_operation_commit",
                ):
                    commit = freeze_record.get(commit_field)
                    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
                        errors.append(f"freeze record has invalid {commit_field}")
                    else:
                        checked = subprocess.run(
                            [
                                "git",
                                "-C",
                                str(Path(__file__).resolve().parent.parent),
                                "cat-file",
                                "-e",
                                f"{commit}^{{commit}}",
                            ],
                            capture_output=True,
                        )
                        if checked.returncode:
                            errors.append(f"freeze record {commit_field} object is unavailable")
                if manifest.get("manifest_version") != 2:
                    errors.append("integrity v2 freeze requires input manifest v2")
                else:
                    from pipeline.historical_acquisition import verify_pinned_manifest

                    pinned_errors = verify_pinned_manifest(
                        manifest, Path(__file__).resolve().parent.parent, root
                    )
                    errors.extend(
                        f"pinned input verification: {message}" for message in pinned_errors
                    )
                    repository = generator.get("repository")
                    remote = subprocess.run(
                        [
                            "git",
                            "-C",
                            str(Path(__file__).resolve().parent.parent),
                            "remote",
                            "get-url",
                            "origin",
                        ],
                        capture_output=True,
                        text=True,
                    )
                    if remote.returncode:
                        errors.append("integrity v2 repository origin is unavailable")
                    else:
                        normalized = (
                            remote.stdout.strip()
                            .removesuffix(".git")
                            .removesuffix("/")
                            .replace("https://github.com/", "")
                            .replace("git@github.com:", "")
                        )
                        if normalized.casefold() != str(repository).casefold():
                            errors.append("integrity v2 repository identity mismatch")
            except (OSError, json.JSONDecodeError, AttributeError) as exc:
                errors.append(f"integrity v2 manifest binding cannot be checked: {exc}")
    validation_hash = freeze_record.get("final_validation_sha256")
    if validation_hash is not None:
        validation_relative = Path(
            freeze_record.get(
                "final_validation_path", "validation/phase-8d1r-final-validation.json"
            )
        )
        if validation_relative.is_absolute() or ".." in validation_relative.parts:
            errors.append("final validation artifact path is unsafe")
            validation_relative = Path("validation/phase-8d1r-final-validation.json")
        validation_path = root / validation_relative
        if validation_path.is_symlink() or not validation_path.is_file():
            errors.append("final validation artifact missing or symlinked")
        elif sha256_file(validation_path) != validation_hash:
            errors.append("final validation artifact hash differs from freeze record")
        else:
            try:
                validation = json.loads(validation_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                errors.append("final validation artifact is invalid JSON")
            else:
                if validation.get("run_id") != freeze_record.get("run_id"):
                    errors.append("final validation artifact run_id differs from freeze record")
                if validation.get("status") != freeze_record.get("validation_status"):
                    errors.append("final validation status differs from freeze record")
                if freeze_record.get("integrity_version") == 2:
                    if validation.get("execution_commit") != freeze_record.get("execution_commit"):
                        errors.append(
                            "final validation execution commit differs from freeze record"
                        )
                    regression = validation.get("regression_results", {})
                    if not regression.get("path") or not regression.get("sha256"):
                        errors.append("final validation lacks hash-bound regression evidence")
                    elif validation.get("run_id") != regression.get("run_id"):
                        errors.append("regression evidence run ID differs from final validation")
                    else:
                        regression_path = Path(regression["path"])
                        if regression_path.is_absolute() or ".." in regression_path.parts:
                            errors.append("regression evidence path is unsafe")
                        else:
                            regression_file = root / regression_path
                            if (
                                regression_file.is_symlink()
                                or not regression_file.is_file()
                                or sha256_file(regression_file) != regression["sha256"]
                            ):
                                errors.append(
                                    "regression evidence hash differs from final validation"
                                )
                            else:
                                try:
                                    regression_data = json.loads(
                                        regression_file.read_text(encoding="utf-8")
                                    )
                                except (OSError, json.JSONDecodeError):
                                    errors.append("regression result is invalid JSON")
                                else:
                                    if (
                                        regression_data.get("run_id") != freeze_record.get("run_id")
                                        or regression_data.get("execution_commit")
                                        != freeze_record.get("execution_commit")
                                        or regression_data.get("execution_status") != "completed"
                                        or regression_data.get("exit_code") != 0
                                        or regression_data.get("failure_count") != 0
                                        or regression_data.get("error_count") != 0
                                    ):
                                        errors.append(
                                            "regression result run/commit/status does not "
                                            "match freeze"
                                        )
                                    for path_key, hash_key in (
                                        ("log_path", "log_sha256"),
                                        ("junit_path", "junit_sha256"),
                                    ):
                                        raw = regression_data.get(path_key)
                                        evidence_path = (
                                            Path(raw) if isinstance(raw, str) else Path("/")
                                        )
                                        if (
                                            not raw
                                            or evidence_path.is_absolute()
                                            or ".." in evidence_path.parts
                                        ):
                                            errors.append(
                                                f"regression {path_key} is missing or unsafe"
                                            )
                                            continue
                                        evidence_file = root / evidence_path
                                        if (
                                            evidence_file.is_symlink()
                                            or not evidence_file.is_file()
                                            or sha256_file(evidence_file)
                                            != regression_data.get(hash_key)
                                        ):
                                            errors.append(f"regression {path_key} hash mismatch")
                    matrix = validation.get("validation_matrix", {})
                    if not matrix.get("path") or not matrix.get("sha256"):
                        errors.append("final validation lacks hash-bound validation matrix")
                    else:
                        matrix_path = Path(matrix["path"])
                        if matrix_path.is_absolute() or ".." in matrix_path.parts:
                            errors.append("validation matrix path is unsafe")
                        else:
                            matrix_file = root / matrix_path
                            if (
                                matrix_file.is_symlink()
                                or not matrix_file.is_file()
                                or sha256_file(matrix_file) != matrix["sha256"]
                            ):
                                errors.append(
                                    "validation matrix hash differs from final validation"
                                )
                            else:
                                import csv

                                try:
                                    with matrix_file.open(encoding="utf-8", newline="") as stream:
                                        rows = list(csv.DictReader(stream))
                                    declared_ids = matrix.get("requirement_ids")
                                    expected_ids = (
                                        set(declared_ids)
                                        if isinstance(declared_ids, list)
                                        else {f"T{index:02d}" for index in range(1, 48)}
                                    )
                                    ids = [row.get("requirement_id") for row in rows]
                                    if len(ids) != len(expected_ids) or set(ids) != expected_ids:
                                        errors.append(
                                            "validation matrix requirement IDs mismatch"
                                        )
                                    for row in rows:
                                        path_value = row.get("evidence_path", "")
                                        evidence_path = Path(path_value)
                                        if (
                                            evidence_path.is_absolute()
                                            or ".." in evidence_path.parts
                                            or not path_value
                                        ):
                                            errors.append(
                                                "validation matrix evidence path unsafe: "
                                                f"{row.get('requirement_id')}"
                                            )
                                            continue
                                        evidence_file = root / evidence_path
                                        if (
                                            evidence_file.is_symlink()
                                            or not evidence_file.is_file()
                                            or sha256_file(evidence_file)
                                            != row.get("evidence_sha256")
                                        ):
                                            errors.append(
                                                "validation matrix evidence invalid: "
                                                f"{row.get('requirement_id')}"
                                            )
                                        if (
                                            row.get("mandatory", "").casefold() == "true"
                                            and row.get("execution_status") != "PASS"
                                        ):
                                            errors.append(
                                                "mandatory validation requirement not passed: "
                                                f"{row.get('requirement_id')}"
                                            )
                                except (OSError, csv.Error):
                                    errors.append("validation matrix CSV is unreadable")
    listed = 0
    listed_paths: set[str] = set()
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            digest, rel = line.split("  ", 1)
        except ValueError:
            errors.append("malformed SHA256SUMS entry")
            continue
        relative = Path(rel)
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or not rel
            or len(digest) != 64
            or any(c not in "0123456789abcdef" for c in digest)
            or rel == "SHA256SUMS"
        ):
            errors.append(f"unsafe manifest path: {rel}")
            continue
        if rel in listed_paths:
            errors.append(f"duplicate manifest path: {rel}")
        listed_paths.add(rel)
        file_path = root / rel
        listed += 1
        try:
            beneath_root = file_path.resolve(strict=False).is_relative_to(root)
        except OSError:
            beneath_root = False
        if not beneath_root or file_path.is_symlink() or not file_path.is_file():
            errors.append(f"listed file missing: {rel}")
        elif sha256_file(file_path) != digest:
            errors.append(f"hash mismatch: {rel}")
    if listed != freeze_record.get("manifest_entry_count"):
        errors.append("manifest entry count differs from freeze record")
    actual_paths = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path not in {sums, root / "SHA256SUMS.pending"}
    }
    if actual_paths != listed_paths:
        errors.append("run file set differs from the frozen manifest")
    if freeze_record.get("status") not in {"FINALIZED", "AUDIT_ONLY"}:
        errors.append("freeze record has no recognized frozen status")
    if (
        freeze_record.get("status") == "FINALIZED"
        and freeze_record.get("validation_status") == "FAIL"
    ):
        errors.append("failed validation run cannot be a finalized input")
    return errors


def verify_input_manifest(
    manifest_path: str | Path,
    *,
    allow_duplicate_identical: bool = False,
    require_selected: bool = False,
) -> list[str]:
    errors: list[str] = []
    try:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid input manifest: {exc}"]
    if not isinstance(manifest, dict) or not isinstance(manifest.get("inputs"), list):
        return ["manifest must contain an inputs array"]
    if require_selected and not manifest["inputs"]:
        errors.append("input manifest must not be empty")
    if require_selected and not any(
        isinstance(item, dict)
        and (item.get("required_for_build") is True or item.get("selection") == "selected")
        for item in manifest["inputs"]
    ):
        errors.append("input manifest must contain at least one selected input")
    seen_paths: dict[str, str | None] = {}
    for index, item in enumerate(manifest["inputs"]):
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            errors.append(f"input {index}: path is required")
            continue
        raw_path = item["path"]
        path = Path(raw_path)
        if manifest.get("manifest_version") == 2 and not path.is_absolute():
            # Version-2 paths are safe run-relative references. The manifest is
            # stored in manifests/, so resolve from the run root without `..`.
            path = Path(manifest_path).resolve().parent.parent / path
        if not raw_path or ".." in path.parts or "\x00" in raw_path:
            errors.append(f"unsafe input path: {path}")
            continue
        key = str(path.resolve(strict=False))
        digest = item.get("sha256")
        required = item.get("required_for_build", item.get("selection") == "selected")
        if key in seen_paths:
            if allow_duplicate_identical and seen_paths[key] == digest:
                continue
            errors.append(f"duplicate manifest input path: {path}")
            continue
        seen_paths[key] = digest
        if any(parent.is_symlink() for parent in (path, *path.parents)):
            errors.append(f"input path contains a symlink: {path}")
        elif not path.is_file():
            if required:
                errors.append(f"required input missing: {path}")
            elif item.get("exists_at_source_audit") is not False:
                errors.append(f"optional missing input lacks prior inventory evidence: {path}")
            elif digest not in (None, ""):
                errors.append(f"missing optional input has an unexpected hash: {path}")
        elif (
            not isinstance(digest, str)
            or len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest.lower())
        ):
            errors.append(f"invalid SHA-256 for input: {path}")
        elif sha256_file(path) != digest.lower():
            errors.append(f"input hash mismatch: {path}")
    return errors

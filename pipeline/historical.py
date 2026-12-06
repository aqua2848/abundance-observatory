"""Isolated historical evidence packet validation and append-only import tools."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
PACKET_SCHEMA = ROOT / "schemas/historical/evidence-packet.schema.json"
STORE_SCHEMA = ROOT / "schemas/historical/store.schema.json"
REPORT_SCHEMA = ROOT / "schemas/historical/report.schema.json"
REVIEW_SCHEMA = ROOT / "schemas/historical/review-event.schema.json"
MAX_PACKET_BYTES = 5 * 1024 * 1024
MAX_STORE_BYTES = 25 * 1024 * 1024
MAX_RECORDS = 5000
SENSITIVE_PATTERNS = (
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~-]{20,}"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
)
MODES = {
    "contemporaneous",
    "point_in_time_reconstruction",
    "retrospective_revised",
    "retrospective_evaluation",
}


class HistoricalError(ValueError):
    """An invalid, unsafe, conflicting, or unprocessable historical input."""


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise HistoricalError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _read_json(path: Path, max_bytes: int) -> Any:
    try:
        resolved = path.resolve(strict=True)
        if not resolved.is_file() or resolved.stat().st_size > max_bytes:
            raise HistoricalError(f"input must be a file no larger than {max_bytes} bytes")
        return json.loads(
            resolved.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_keys
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise HistoricalError(f"cannot read JSON input: {exc}") from exc


def _schema_errors(payload: Any) -> list[str]:
    schema = _read_json(PACKET_SCHEMA, 2 * 1024 * 1024)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [
        f"/{'/'.join(map(str, err.absolute_path))}: {err.message}"
        for err in validator.iter_errors(payload)
    ]


def _unique(
    items: list[dict[str, Any]], key: str, label: str, errors: list[str]
) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for item in items:
        value = item[key]
        if value in found:
            errors.append(f"DUPLICATE_ID: duplicate {label} {value}")
        found[value] = item
    return found


def _url_is_safe(url: str, where: str, errors: list[str]) -> None:
    parts = urlsplit(url)
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.username
        or parts.password
    ):
        errors.append(f"UNSAFE_URL: {where} must be an http(s) URL without embedded credentials")
    secret_query_keys = {"token", "access_token", "api_key", "key", "password", "secret"}
    query_keys = {part.split("=", 1)[0].lower() for part in parts.query.split("&") if part}
    if query_keys & secret_query_keys:
        errors.append(f"UNSAFE_URL: {where} contains a credential-like query parameter")


def _sensitive_input_errors(value: Any, path: str = "$") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, nested in value.items():
            errors.extend(_sensitive_input_errors(nested, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            errors.extend(_sensitive_input_errors(nested, f"{path}[{index}]"))
    elif isinstance(value, str) and any(pattern.search(value) for pattern in SENSITIVE_PATTERNS):
        errors.append(f"POTENTIAL_SECRET_OR_PERSONAL_DATA: {path}")
    return errors


def _parse_fact(fact: dict[str, Any] | None) -> tuple[date | datetime | None, str]:
    if fact is None:
        return None, "MISSING_REQUIRED_EVIDENCE"
    precision = fact["precision"]
    value = fact["value"]
    if precision == "unknown" or value is None:
        return None, "UNKNOWN_PUBLICATION_DATE"
    try:
        if precision == "datetime":
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                return None, "MISSING_TIMEZONE"
            return parsed, ""
        if precision == "date":
            return date.fromisoformat(value), ""
        if precision == "month":
            return date.fromisoformat(value + "-01"), ""
        if precision == "year":
            return date(int(value), 1, 1), ""
    except (TypeError, ValueError):
        return None, "INVALID_DATE_VALUE"
    return None, "UNKNOWN_PUBLICATION_DATE"


def _fact_eligibility(fact: dict[str, Any] | None, cutoff: date, zone: ZoneInfo) -> tuple[str, str]:
    parsed, parse_reason = _parse_fact(fact)
    if parsed is None:
        return "uncertain", parse_reason
    next_day = datetime.combine(cutoff + timedelta(days=1), time.min, tzinfo=zone)
    if isinstance(parsed, datetime):
        local = parsed.astimezone(zone)
        if local >= next_day:
            return "ineligible", "PUBLICATION_AFTER_CUTOFF"
        return "eligible", "AVAILABLE_BEFORE_CUTOFF"
    # Keep the supplied precision. A date/month/year interval that touches the
    # cutoff date is ambiguous; never invent 00:00 or 23:59 timestamps.
    precision = fact["precision"]  # type: ignore[index]
    if precision == "date":
        upper = parsed
    elif precision == "month":
        upper = date(parsed.year + (parsed.month == 12), parsed.month % 12 + 1, 1) - timedelta(
            days=1
        )
    elif precision == "year":
        upper = date(parsed.year, 12, 31)
    else:
        return "uncertain", "INSUFFICIENT_DATE_PRECISION"
    if upper < cutoff:
        return "eligible", "AVAILABLE_BEFORE_CUTOFF"
    if parsed > cutoff:
        return "ineligible", "PUBLICATION_AFTER_CUTOFF"
    return "uncertain", "INSUFFICIENT_DATE_PRECISION"


def _combine_eligibility(
    facts: list[dict[str, Any] | None], cutoff: date, zone: ZoneInfo
) -> tuple[str, str]:
    statuses = [_fact_eligibility(fact, cutoff, zone) for fact in facts]
    for status, reason in statuses:
        if status == "ineligible":
            return status, reason
    for status, reason in statuses:
        if status == "uncertain":
            return status, reason
    return "eligible", "AVAILABLE_BEFORE_CUTOFF"


def evaluate_packet(packet: dict[str, Any]) -> list[dict[str, str]]:
    """Recompute PIT eligibility from source-version evidence; never trust input labels."""
    issues: list[dict[str, str]] = []
    errors: list[str] = []
    sources = _unique(packet["sources"], "source_id", "source", errors)
    versions = _unique(packet["source_versions"], "source_version_id", "source version", errors)
    evidence = _unique(packet["evidence"], "evidence_id", "evidence", errors)
    observations = _unique(
        packet["quantitative_observations"], "historical_observation_id", "observation", errors
    )
    milestones = _unique(packet["milestone_candidates"], "milestone_id", "milestone", errors)
    counter = packet["counterevidence"]
    all_evidence = set(evidence)

    try:
        zone = ZoneInfo(packet.get("cutoff_timezone", ""))
    except (ZoneInfoNotFoundError, ValueError):
        zone = None
        errors.append("INVALID_CUTOFF_TIMEZONE: cutoff_timezone must be a valid IANA timezone")
    cutoff = date.fromisoformat(packet["target_as_of_date"])

    for source in sources.values():
        _url_is_safe(source["canonical_url"], f"source {source['source_id']}", errors)
        if source.get("archived_url"):
            _url_is_safe(source["archived_url"], f"archive {source['source_id']}", errors)
    for version in versions.values():
        if version["source_id"] not in sources:
            errors.append(
                f"MISSING_SOURCE: {version['source_version_id']} references {version['source_id']}"
            )
        if version.get("availability_evidence") is None:
            errors.append(f"MISSING_AVAILABILITY_EVIDENCE: {version['source_version_id']}")

    def check_ref(owner: str, ref: str, known: set[str], kind: str) -> None:
        if ref not in known:
            errors.append(f"BROKEN_REFERENCE: {owner} references unknown {kind} {ref}")

    evidence_results: dict[str, tuple[str, str]] = {}
    for item in evidence.values():
        check_ref(item["evidence_id"], item["source_version_id"], set(versions), "source_version")
        version = versions.get(item["source_version_id"])
        mode = item["observation_mode"]
        if mode == "retrospective_revised":
            result = ("ineligible", "RETROSPECTIVE_REVISION")
        elif mode == "retrospective_evaluation":
            result = ("ineligible", "RETROSPECTIVE_BENCHMARK")
        elif zone is None:
            result = ("uncertain", "INVALID_CUTOFF_TIMEZONE")
        elif version is None:
            result = ("uncertain", "UNVERIFIED_SOURCE_VERSION")
        else:
            result = _source_version_eligibility(version, item, cutoff, zone)
            if (
                result[0] == "eligible"
                and version.get("availability_evidence_type") == "archived_capture"
                and version.get("archive_captured_at")
            ):
                archive_status, _ = _fact_eligibility(
                    version.get("archive_captured_at"), cutoff, zone
                )
                if archive_status == "ineligible":
                    result = ("uncertain", "ARCHIVE_CAPTURE_AFTER_CUTOFF")
        evidence_results[item["evidence_id"]] = result
        issues.append(
            {
                "record_type": "evidence",
                "record_id": item["evidence_id"],
                "status": result[0],
                "reason_code": result[1],
            }
        )
        if item.get("as_of_date") != packet["target_as_of_date"]:
            errors.append(f"AS_OF_DATE_MISMATCH: evidence {item['evidence_id']}")
        if item.get("temporal_eligibility") != result[0]:
            errors.append(
                f"ELIGIBILITY_LABEL_MISMATCH: evidence {item['evidence_id']} label must be "
                f"recomputed as {result[0]}"
            )
        hypothesis_links = item.get("hypothesis_evidence_links", [])
        linked_hypotheses = [link["hypothesis_id"] for link in hypothesis_links]
        if len(linked_hypotheses) != len(set(linked_hypotheses)):
            errors.append(f"DUPLICATE_HYPOTHESIS_EVIDENCE_LINK: {item['evidence_id']}")
        if hypothesis_links and set(linked_hypotheses) != set(item["related_hypotheses"]):
            errors.append(f"HYPOTHESIS_EVIDENCE_LINK_COVERAGE_MISMATCH: {item['evidence_id']}")
        for link in hypothesis_links:
            if link["hypothesis_id"] not in item["related_hypotheses"]:
                errors.append(
                    f"HYPOTHESIS_EVIDENCE_LINK_MISMATCH: {item['evidence_id']} "
                    f"does not declare {link['hypothesis_id']} in related_hypotheses"
                )
            admissibility = link.get("admissibility")
            link_relation = link.get("relation", item["evidence_relation"])
            if admissibility == "usable":
                source_version = versions.get(item["source_version_id"], {})
                if link["directness"] == "contextual":
                    errors.append(f"CONTEXTUAL_EVIDENCE_NOT_USABLE: {item['evidence_id']}")
                if item.get("content_review_status") != "claim_supported_at_locator":
                    errors.append(f"UNCONFIRMED_CLAIM_NOT_USABLE: {item['evidence_id']}")
                if source_version.get("acquisition_status") in {
                    None,
                    "partial_retrieval",
                    "retrieval_failed",
                    "not_retrieved",
                }:
                    errors.append(f"SOURCE_NOT_RETRIEVED_NOT_USABLE: {item['evidence_id']}")
                if source_version.get("retrieval_validation") != "content_validated":
                    errors.append(f"SOURCE_CONTENT_NOT_VALIDATED_NOT_USABLE: {item['evidence_id']}")
                if (
                    item["observation_mode"] in {"contemporaneous", "point_in_time_reconstruction"}
                    and result[0] != "eligible"
                ):
                    errors.append(f"PIT_EVIDENCE_NOT_USABLE: {item['evidence_id']}")
                if link_relation not in {"supporting", "contradicting"}:
                    errors.append(f"NON_DIRECTIONAL_EVIDENCE_NOT_USABLE: {item['evidence_id']}")
            if admissibility == "context_only" and link_relation in {"supporting", "contradicting"}:
                errors.append(f"CONTEXT_ONLY_DIRECTION_CONFLICT: {item['evidence_id']}")
        for ref in item.get("counterevidence_ids", []):
            check_ref(item["evidence_id"], ref, all_evidence, "counterevidence")

    for item in counter:
        check_ref(item["evidence_id"], item["evidence_id"], set(evidence), "counterevidence")
        check_ref(item["evidence_id"], item["target_evidence_id"], set(evidence), "evidence")

    for item in observations.values():
        check_ref(
            item["historical_observation_id"],
            item["source_version_id"],
            set(versions),
            "source_version",
        )
        for ref in item["evidence_ids"]:
            check_ref(item["historical_observation_id"], ref, set(evidence), "evidence")
        result = _record_eligibility(item, item["evidence_ids"], evidence_results, cutoff, zone)
        if item.get("as_of_date") != packet["target_as_of_date"]:
            errors.append(f"AS_OF_DATE_MISMATCH: observation {item['historical_observation_id']}")
        if (
            _period_end(item["observation_period"])
            and _period_end(item["observation_period"]) > cutoff
        ):
            result = ("ineligible", "OBSERVATION_PERIOD_AFTER_CUTOFF")
        if item["observation_mode"] in {"contemporaneous", "point_in_time_reconstruction"} and any(
            evidence.get(ref, {}).get("observation_mode") != item["observation_mode"]
            for ref in item["evidence_ids"]
        ):
            result = ("ineligible", "INCOMPATIBLE_OBSERVATION_MODE")
        issues.append(
            {
                "record_type": "observation",
                "record_id": item["historical_observation_id"],
                "status": result[0],
                "reason_code": result[1],
            }
        )
        if item["temporal_eligibility"] != result[0]:
            errors.append(
                f"ELIGIBILITY_LABEL_MISMATCH: observation {item['historical_observation_id']} "
                f"label must be recomputed as {result[0]}"
            )

    for item in milestones.values():
        for ref in item["evidence_ids"]:
            check_ref(item["milestone_id"], ref, set(evidence), "evidence")
        result = _record_eligibility(item, item["evidence_ids"], evidence_results, cutoff, zone)
        if item["observation_mode"] in {"contemporaneous", "point_in_time_reconstruction"}:
            if item.get("as_of_date") != packet["target_as_of_date"]:
                errors.append(f"AS_OF_DATE_MISMATCH: milestone {item['milestone_id']}")
            if any(
                evidence.get(ref, {}).get("observation_mode") != item["observation_mode"]
                for ref in item["evidence_ids"]
            ):
                result = ("ineligible", "INCOMPATIBLE_OBSERVATION_MODE")
            elif zone is not None:
                event_status, event_reason = _fact_eligibility(item.get("event_date"), cutoff, zone)
                published_status, published_reason = _fact_eligibility(
                    item.get("first_published_at"), cutoff, zone
                )
                if event_status == "ineligible":
                    result = ("ineligible", "EVENT_AFTER_CUTOFF")
                else:
                    result = _combine_statuses(
                        [result, (event_status, event_reason), (published_status, published_reason)]
                    )
        issues.append(
            {
                "record_type": "milestone",
                "record_id": item["milestone_id"],
                "status": result[0],
                "reason_code": result[1],
            }
        )
        if item["temporal_eligibility"] != result[0]:
            errors.append(
                f"ELIGIBILITY_LABEL_MISMATCH: milestone {item['milestone_id']} label must be "
                f"recomputed as {result[0]}"
            )

    for item in packet["excluded_evidence"]:
        check_ref(item["evidence_id"], item["evidence_id"], all_evidence, "excluded evidence")
    if len(issues) > MAX_RECORDS:
        errors.append("RECORD_LIMIT_EXCEEDED")
    if errors:
        issues.append(
            {
                "record_type": "packet",
                "record_id": packet["packet_id"],
                "status": "error",
                "reason_code": "|".join(sorted(set(errors))),
            }
        )
    return issues


def _source_version_eligibility(
    version: dict[str, Any], evidence: dict[str, Any], cutoff: date, zone: ZoneInfo
) -> tuple[str, str]:
    checks = [
        _fact_eligibility(version.get("first_published_at"), cutoff, zone),
        _fact_eligibility(version.get("version_published_at"), cutoff, zone),
        _fact_eligibility(version.get("available_at"), cutoff, zone),
        _fact_eligibility(evidence.get("available_at"), cutoff, zone),
    ]
    if checks[0][0] == "ineligible":
        return "ineligible", "PUBLICATION_AFTER_CUTOFF"
    if checks[1][0] == "ineligible":
        return "ineligible", "SOURCE_VERSION_AFTER_CUTOFF"
    combined = _combine_statuses(checks)
    if combined[0] == "eligible" and (
        not version.get("availability_evidence")
        or version.get("availability_evidence_type") == "unknown"
    ):
        return "uncertain", "UNVERIFIED_SOURCE_VERSION"
    return combined


def _combine_statuses(statuses: list[tuple[str, str]]) -> tuple[str, str]:
    for status, reason in statuses:
        if status == "ineligible":
            return status, reason
    for status, reason in statuses:
        if status == "uncertain":
            return status, reason
    return "eligible", "AVAILABLE_BEFORE_CUTOFF"


def _period_end(period: str) -> date | None:
    """Parse only unambiguous ISO year/month/date or inclusive year range ends."""
    try:
        if re.fullmatch(r"\d{4}", period):
            return date(int(period), 12, 31)
        if re.fullmatch(r"\d{4}-\d{2}", period):
            year, month = map(int, period.split("-"))
            return date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
            return date.fromisoformat(period)
        if re.fullmatch(r"\d{4}/\d{4}", period):
            return date(int(period.split("/")[1]), 12, 31)
    except ValueError:
        return None
    return None


def _record_eligibility(
    item: dict[str, Any],
    evidence_ids: list[str],
    results: dict[str, tuple[str, str]],
    cutoff: date,
    zone: ZoneInfo | None,
) -> tuple[str, str]:
    mode = item["observation_mode"]
    if mode == "retrospective_revised":
        return "ineligible", "RETROSPECTIVE_REVISION"
    if mode == "retrospective_evaluation":
        return "ineligible", "RETROSPECTIVE_BENCHMARK"
    if zone is None:
        return "uncertain", "INVALID_CUTOFF_TIMEZONE"
    if not evidence_ids:
        return "uncertain", "MISSING_REQUIRED_EVIDENCE"
    result = _combine_eligibility([item.get("available_at")], cutoff, zone)
    if result[0] == "ineligible":
        return result
    statuses = [
        results.get(ref, ("uncertain", "MISSING_REQUIRED_EVIDENCE")) for ref in evidence_ids
    ]
    if any(status == "ineligible" for status, _ in statuses):
        # Keep individually eligible evidence. A claim using mixed evidence is
        # uncertain until a reviewer confirms the eligible subset is sufficient.
        if any(status == "eligible" for status, _ in statuses):
            return "uncertain", "MIXED_EVIDENCE_REQUIRES_REVIEW"
        return "ineligible", next(reason for status, reason in statuses if status == "ineligible")
    if result[0] == "uncertain":
        return result
    if any(status == "uncertain" for status, _ in statuses):
        return "uncertain", next(reason for status, reason in statuses if status == "uncertain")
    return "eligible", "AVAILABLE_BEFORE_CUTOFF"


def validate_packet(path: Path) -> tuple[dict[str, Any] | None, list[str], list[dict[str, str]]]:
    try:
        payload = _read_json(path, MAX_PACKET_BYTES)
    except HistoricalError as exc:
        return None, [str(exc)], []
    errors = _schema_errors(payload)
    if errors:
        return payload if isinstance(payload, dict) else None, errors, []
    errors.extend(_sensitive_input_errors(payload))
    if errors:
        return payload, errors, []
    results = evaluate_packet(payload)
    semantic = [r["reason_code"] for r in results if r["status"] == "error"]
    return payload, semantic, results


def _stable_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )


def _stable_packet(packet: dict[str, Any]) -> dict[str, Any]:
    clone = json.loads(_stable_json(packet))
    clone.pop("generated_at", None)
    for item in clone.get("source_versions", []):
        item.pop("retrieved_at", None)
    for field in ("evidence", "quantitative_observations", "milestone_candidates"):
        for item in clone.get(field, []):
            item.pop("retrieved_at", None)
            item.pop("reconstructed_at", None)
    return clone


def _stable_record(record: dict[str, Any]) -> str:
    clone = json.loads(_stable_json(record))
    clone.pop("retrieved_at", None)
    clone.pop("reconstructed_at", None)
    return _stable_json(clone)


def packet_fingerprint(packet: dict[str, Any]) -> str:
    return hashlib.sha256(_stable_json(_stable_packet(packet)).encode("utf-8")).hexdigest()


def _validate_store(store: Any) -> list[str]:
    schema = _read_json(STORE_SCHEMA, 1024 * 1024)
    errors = [
        err.message
        for err in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(store)
    ]
    if errors:
        return errors
    ids_seen: dict[tuple[str, str], str] = {}
    packet_ids: set[str] = set()
    for packet in store["packets"]:
        if packet.get("packet_id") in packet_ids:
            errors.append(f"DUPLICATE_PACKET_ID: {packet.get('packet_id')}")
        packet_ids.add(packet.get("packet_id"))
        packet_errors = _schema_errors(packet)
        if packet_errors:
            errors.extend(f"packet {packet.get('packet_id')}: {err}" for err in packet_errors)
            continue
        packet_issues = evaluate_packet(packet)
        packet_errors = [x["reason_code"] for x in packet_issues if x["status"] == "error"]
        errors.extend(f"packet {packet.get('packet_id')}: {err}" for err in packet_errors)
        for field, id_key in (
            ("sources", "source_id"),
            ("source_versions", "source_version_id"),
            ("evidence", "evidence_id"),
            ("quantitative_observations", "historical_observation_id"),
            ("milestone_candidates", "milestone_id"),
        ):
            for record in packet[field]:
                key = (field, record[id_key])
                stable = _stable_record(record)
                if key in ids_seen and ids_seen[key] != stable:
                    errors.append(f"ID_COLLISION: conflicting {field} {record[id_key]}")
                ids_seen[key] = stable
    report_validator = Draft202012Validator(
        _read_json(REPORT_SCHEMA, 1024 * 1024), format_checker=FormatChecker()
    )
    review_validator = Draft202012Validator(
        _read_json(REVIEW_SCHEMA, 1024 * 1024), format_checker=FormatChecker()
    )
    known_evidence = {item["evidence_id"]: item for p in store["packets"] for item in p["evidence"]}
    known_observations = {
        item["historical_observation_id"]: item
        for p in store["packets"]
        for item in p["quantitative_observations"]
    }
    known_milestones = {
        item["milestone_id"]: item for p in store["packets"] for item in p["milestone_candidates"]
    }
    known_observation_ids = set(known_observations)
    for observation_id, observation in known_observations.items():
        supersedes = observation.get("supersedes_id")
        if supersedes and supersedes not in known_observation_ids:
            errors.append(f"MISSING_SUPERSEDED_RECORD: {observation_id} -> {supersedes}")
    for report in store["reports"]:
        errors.extend(
            f"report {report.get('report_id')}: {err.message}"
            for err in report_validator.iter_errors(report)
        )
        for evidence_id in report.get("eligible_evidence_ids", []):
            evidence_record = known_evidence.get(evidence_id)
            if evidence_record is None:
                errors.append(f"REPORT_MISSING_EVIDENCE: {evidence_id}")
            elif (
                report.get("observation_mode")
                in {"contemporaneous", "point_in_time_reconstruction"}
                and evidence_record.get("temporal_eligibility") != "eligible"
            ):
                errors.append(f"PIT_REPORT_INELIGIBLE_EVIDENCE: {evidence_id}")
        for excluded in report.get("excluded_evidence_ids", []):
            if excluded["evidence_id"] not in known_evidence:
                errors.append(f"REPORT_MISSING_EVIDENCE: {excluded['evidence_id']}")
        for observation_id in report.get("historical_observation_ids", []):
            if observation_id not in known_observations:
                errors.append(f"REPORT_MISSING_OBSERVATION: {observation_id}")
            elif (
                report.get("observation_mode")
                in {"contemporaneous", "point_in_time_reconstruction"}
                and known_observations[observation_id].get("temporal_eligibility") != "eligible"
            ):
                errors.append(f"PIT_REPORT_INELIGIBLE_OBSERVATION: {observation_id}")
        for milestone_id in report.get("historical_milestone_ids", []):
            if milestone_id not in known_milestones:
                errors.append(f"REPORT_MISSING_MILESTONE: {milestone_id}")
            elif (
                report.get("observation_mode")
                in {"contemporaneous", "point_in_time_reconstruction"}
                and known_milestones[milestone_id].get("temporal_eligibility") != "eligible"
            ):
                errors.append(f"PIT_REPORT_INELIGIBLE_MILESTONE: {milestone_id}")
        for assessment in report.get("hypothesis_assessments", []):
            if report.get("observation_mode") in {
                "contemporaneous",
                "point_in_time_reconstruction",
            }:
                if any(
                    known_evidence.get(ref, {}).get("temporal_eligibility") != "eligible"
                    for ref in assessment.get("evidence_ids", [])
                ):
                    errors.append(
                        f"PIT_ASSESSMENT_INELIGIBLE_EVIDENCE: {assessment.get('hypothesis_id')}"
                    )
    report_ids = [r.get("report_id") for r in store["reports"]]
    if len(report_ids) != len(set(report_ids)):
        errors.append("DUPLICATE_REPORT_ID")
    event_ids = [event.get("event_id") for event in store["import_events"]]
    if len(event_ids) != len(set(event_ids)):
        errors.append("DUPLICATE_IMPORT_EVENT")
    for event in store["import_events"]:
        if event.get("packet_id") not in packet_ids:
            errors.append(f"IMPORT_EVENT_MISSING_PACKET: {event.get('packet_id')}")
    review_ids: set[str] = set()
    known_records = set(ids_seen_key[1] for ids_seen_key in ids_seen)
    known_records.update(report_ids)
    known_evidence_ids = set(known_evidence)
    for event in store["review_events"]:
        errors.extend(err.message for err in review_validator.iter_errors(event))
        if event.get("event_id") in review_ids:
            errors.append(f"DUPLICATE_REVIEW_EVENT: {event.get('event_id')}")
        review_ids.add(event.get("event_id"))
        if event.get("record_id") not in known_records:
            errors.append(f"REVIEW_EVENT_TARGET_MISSING: {event.get('record_id')}")
        for evidence_id in event.get("evidence_ids", []):
            if evidence_id not in known_evidence_ids:
                errors.append(f"REVIEW_EVENT_EVIDENCE_MISSING: {evidence_id}")
    for report in store["reports"]:
        errors.extend(validate_report(report, store))
    return errors


def validate_report(report: Any, store: Any) -> list[str]:
    schema = _read_json(REPORT_SCHEMA, 1024 * 1024)
    errors = [
        err.message
        for err in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(report)
    ]
    if errors:
        return errors
    packets = store.get("packets", [])
    known_evidence = {
        item["evidence_id"]: item for packet in packets for item in packet.get("evidence", [])
    }
    known_observations = {
        item["historical_observation_id"]: item
        for packet in packets
        for item in packet.get("quantitative_observations", [])
    }
    known_milestones = {
        item["milestone_id"]: item
        for packet in packets
        for item in packet.get("milestone_candidates", [])
    }
    known_source_versions = {
        item["source_version_id"]: item
        for packet in packets
        for item in packet.get("source_versions", [])
    }
    pit_mode = report["observation_mode"] in {"contemporaneous", "point_in_time_reconstruction"}
    allowed_modes = {report["observation_mode"]}
    for evidence_id in report["eligible_evidence_ids"]:
        item = known_evidence.get(evidence_id)
        if item is None:
            errors.append(f"REPORT_MISSING_EVIDENCE: {evidence_id}")
        elif (
            item["as_of_date"] != report["as_of_date"]
            or item["observation_mode"] not in allowed_modes
        ):
            errors.append(f"REPORT_MODE_OR_DATE_MISMATCH: {evidence_id}")
        elif pit_mode and item["temporal_eligibility"] != "eligible":
            errors.append(f"PIT_REPORT_INELIGIBLE_EVIDENCE: {evidence_id}")
    for observation_id in report["historical_observation_ids"]:
        item = known_observations.get(observation_id)
        if item is None:
            errors.append(f"REPORT_MISSING_OBSERVATION: {observation_id}")
        elif (
            item["as_of_date"] != report["as_of_date"]
            or item["observation_mode"] not in allowed_modes
        ):
            errors.append(f"REPORT_MODE_OR_DATE_MISMATCH: {observation_id}")
        elif pit_mode and item["temporal_eligibility"] != "eligible":
            errors.append(f"PIT_REPORT_INELIGIBLE_OBSERVATION: {observation_id}")
    for milestone_id in report["historical_milestone_ids"]:
        item = known_milestones.get(milestone_id)
        if item is None:
            errors.append(f"REPORT_MISSING_MILESTONE: {milestone_id}")
        elif (
            item["as_of_date"] != report["as_of_date"]
            or item["observation_mode"] not in allowed_modes
        ):
            errors.append(f"REPORT_MODE_OR_DATE_MISMATCH: {milestone_id}")
        elif pit_mode and item["temporal_eligibility"] != "eligible":
            errors.append(f"PIT_REPORT_INELIGIBLE_MILESTONE: {milestone_id}")
    for assessment in report["hypothesis_assessments"]:
        strict_assessment = report["methodology_version"].startswith("historical-assessment-2")
        assessment_evidence_ids = set(assessment["evidence_ids"])
        for evidence_id in assessment["evidence_ids"]:
            item = known_evidence.get(evidence_id)
            if item is None:
                errors.append(f"REPORT_MISSING_EVIDENCE: {evidence_id}")
            elif (
                item["as_of_date"] != report["as_of_date"]
                or item["observation_mode"] not in allowed_modes
            ):
                errors.append(f"REPORT_MODE_OR_DATE_MISMATCH: {evidence_id}")
            elif pit_mode and item["temporal_eligibility"] != "eligible":
                errors.append(f"PIT_ASSESSMENT_INELIGIBLE_EVIDENCE: {assessment['hypothesis_id']}")
        seen_link_ids: set[str] = set()
        for link in assessment.get("evidence_links", []):
            evidence_id = link["evidence_id"]
            item = known_evidence.get(evidence_id)
            if evidence_id in seen_link_ids:
                errors.append(
                    f"DUPLICATE_ASSESSMENT_EVIDENCE_LINK: "
                    f"{assessment['hypothesis_id']}:{evidence_id}"
                )
            seen_link_ids.add(evidence_id)
            if evidence_id not in assessment_evidence_ids:
                errors.append(
                    f"ASSESSMENT_EVIDENCE_LINK_NOT_IN_ASSESSMENT: "
                    f"{assessment['hypothesis_id']}:{evidence_id}"
                )
            if item is None:
                errors.append(f"REPORT_MISSING_EVIDENCE: {evidence_id}")
                continue
            packet_link = next(
                (
                    candidate
                    for candidate in item.get("hypothesis_evidence_links", [])
                    if candidate["hypothesis_id"] == assessment["hypothesis_id"]
                ),
                None,
            )
            if packet_link is None:
                errors.append(
                    f"ASSESSMENT_HYPOTHESIS_LINK_MISSING: "
                    f"{assessment['hypothesis_id']}:{evidence_id}"
                )
            elif link["directness"] != packet_link["directness"] or link[
                "relation"
            ] != packet_link.get("relation", item["evidence_relation"]):
                errors.append(
                    f"ASSESSMENT_EVIDENCE_LINK_MISMATCH: "
                    f"{assessment['hypothesis_id']}:{evidence_id}"
                )
            if strict_assessment:
                admissibility = link.get("admissibility")
                assessment_ref = f"{assessment['hypothesis_id']}:{evidence_id}"
                if admissibility is None:
                    errors.append(f"ASSESSMENT_ADMISSIBILITY_MISSING: {assessment_ref}")
                elif admissibility != packet_link.get("admissibility"):
                    errors.append(f"ASSESSMENT_ADMISSIBILITY_MISMATCH: {assessment_ref}")
                elif admissibility == "usable":
                    if packet_link["directness"] == "contextual":
                        errors.append(f"CONTEXTUAL_EVIDENCE_NOT_USABLE: {assessment_ref}")
                    if item.get("content_review_status") != "claim_supported_at_locator":
                        errors.append(f"UNCONFIRMED_CLAIM_NOT_USABLE: {assessment_ref}")
                    acquisition = known_source_versions.get(item["source_version_id"], {}).get(
                        "acquisition_status"
                    )
                    if acquisition in {
                        None,
                        "partial_retrieval",
                        "retrieval_failed",
                        "not_retrieved",
                    }:
                        errors.append(f"SOURCE_NOT_RETRIEVED_NOT_USABLE: {assessment_ref}")
                    if known_source_versions.get(item["source_version_id"], {}).get(
                        "retrieval_validation"
                    ) != "content_validated":
                        errors.append(f"SOURCE_CONTENT_NOT_VALIDATED_NOT_USABLE: {assessment_ref}")
                    if pit_mode and item["temporal_eligibility"] != "eligible":
                        errors.append(f"PIT_EVIDENCE_NOT_USABLE: {assessment_ref}")
                    if link["relation"] not in {"supporting", "contradicting"}:
                        errors.append(f"NON_DIRECTIONAL_EVIDENCE_NOT_USABLE: {assessment_ref}")
        if strict_assessment:
            linked = [
                link
                for link in assessment.get("evidence_links", [])
                if link.get("admissibility") == "usable"
            ]
            supporting = any(link["relation"] == "supporting" for link in linked)
            contradicting = any(link["relation"] == "contradicting" for link in linked)
            if assessment["state"] == "mixed" and not (supporting and contradicting):
                errors.append(
                    f"MIXED_REQUIRES_USABLE_COUNTERDIRECTIONS: {assessment['hypothesis_id']}"
                )
            if assessment["state"] in {"progressing", "early_signal"} and not supporting:
                errors.append(f"PROGRESSION_REQUIRES_USABLE_SUPPORT: {assessment['hypothesis_id']}")
            if assessment["state"] == "regressing" and not contradicting:
                errors.append(
                    f"REGRESSION_REQUIRES_USABLE_CONTRADICTION: {assessment['hypothesis_id']}"
                )
    return errors


def _safe_output_dir(raw: str) -> Path:
    if ".." in Path(raw).parts:
        raise HistoricalError("OUTPUT_PATH_FORBIDDEN: parent-directory traversal is not allowed")
    target = Path(raw).expanduser().resolve()
    live = (ROOT / "data/observations").resolve()
    if target == live or live in target.parents or target in live.parents:
        raise HistoricalError(
            "OUTPUT_PATH_FORBIDDEN: output may not be or contain the realtime "
            "observations directory"
        )
    if target == ROOT or target in ROOT.parents:
        raise HistoricalError(
            "OUTPUT_PATH_FORBIDDEN: repository root/parent is not a valid store directory"
        )
    return target


def import_packet(packet: dict[str, Any], output_dir: str, dry_run: bool) -> dict[str, Any]:
    packet_errors = _schema_errors(packet)
    packet_errors.extend(_sensitive_input_errors(packet))
    if not packet_errors:
        packet_errors.extend(
            x["reason_code"] for x in evaluate_packet(packet) if x["status"] == "error"
        )
    if packet_errors:
        raise HistoricalError("INVALID_PACKET: " + "; ".join(packet_errors))
    if dry_run and not output_dir:
        return {
            "status": "dry_run",
            "packet_id": packet["packet_id"],
            "fingerprint": packet_fingerprint(packet),
            "writes": 1,
        }
    target = _safe_output_dir(output_dir)
    store_path = target / "store.json"
    if store_path.exists():
        store = _read_json(store_path, MAX_STORE_BYTES)
        store_errors = _validate_store(store)
        if store_errors:
            raise HistoricalError("INVALID_EXISTING_STORE: " + "; ".join(store_errors))
    else:
        store = {
            "store_version": "1.0",
            "packets": [],
            "reports": [],
            "import_events": [],
            "review_events": [],
        }
    fingerprint = packet_fingerprint(packet)
    prior = next((p for p in store["packets"] if p["packet_id"] == packet["packet_id"]), None)
    if prior:
        if packet_fingerprint(prior) != fingerprint:
            raise HistoricalError(
                f"ID_COLLISION: packet_id {packet['packet_id']} already exists "
                "with different content"
            )
        return {
            "status": "no_change",
            "packet_id": packet["packet_id"],
            "fingerprint": fingerprint,
            "writes": 0,
        }
    new_store = json.loads(_stable_json(store))
    new_store["packets"].append(packet)
    new_store["import_events"].append(
        {
            "event_id": f"import:{packet['packet_id']}:{fingerprint[:16]}",
            "packet_id": packet["packet_id"],
            "fingerprint": fingerprint,
            "imported_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        }
    )
    errors = _validate_store(new_store)
    if errors:
        raise HistoricalError("STORE_CONFLICT: " + "; ".join(errors))
    if dry_run:
        return {
            "status": "dry_run",
            "packet_id": packet["packet_id"],
            "fingerprint": fingerprint,
            "writes": 1,
        }
    target.mkdir(parents=True, exist_ok=True)
    payload = (
        json.dumps(new_store, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    fd, temp_name = tempfile.mkstemp(prefix=".historical-store-", suffix=".tmp", dir=target)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, store_path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return {
        "status": "imported",
        "packet_id": packet["packet_id"],
        "fingerprint": fingerprint,
        "writes": 1,
    }


def _print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="historical", description="Validate and import isolated historical evidence packets"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("validate-packet", "check-eligibility", "import-packet"):
        cmd = sub.add_parser(name)
        cmd.add_argument("packet_path", type=Path)
        if name == "import-packet":
            cmd.add_argument("--dry-run", action="store_true")
            cmd.add_argument("--output-dir")
    report_cmd = sub.add_parser("validate-report")
    report_cmd.add_argument("report_path", type=Path)
    report_cmd.add_argument("--store", required=True, type=Path)
    store_cmd = sub.add_parser("validate-store")
    store_cmd.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "validate-store":
            payload = _read_json(args.path, MAX_STORE_BYTES)
            errors = _validate_store(payload)
            _print_json({"valid": not errors, "errors": errors})
            return 0 if not errors else 1
        if args.command == "validate-report":
            report = _read_json(args.report_path, MAX_PACKET_BYTES)
            store = _read_json(args.store, MAX_STORE_BYTES)
            errors = validate_report(report, store)
            _print_json(
                {"valid": not errors, "report_id": report.get("report_id"), "errors": errors}
            )
            return 0 if not errors else 1
        packet, errors, eligibility = validate_packet(args.packet_path)
        if errors or packet is None:
            _print_json({"valid": False, "errors": errors, "eligibility": eligibility})
            return 1
        if args.command == "validate-packet":
            _print_json(
                {
                    "valid": True,
                    "packet_id": packet["packet_id"],
                    "record_counts": {
                        k: len(packet[k])
                        for k in (
                            "sources",
                            "source_versions",
                            "evidence",
                            "quantitative_observations",
                            "milestone_candidates",
                        )
                    },
                }
            )
        elif args.command == "check-eligibility":
            _print_json(
                {"valid": True, "packet_id": packet["packet_id"], "eligibility": eligibility}
            )
        else:
            if not args.dry_run and not args.output_dir:
                parser.error("import-packet requires --dry-run or --output-dir")
            result = import_packet(packet, args.output_dir or "", args.dry_run)
            _print_json(result)
        return 0
    except (HistoricalError, OSError, ValueError) as exc:
        print(f"historical: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

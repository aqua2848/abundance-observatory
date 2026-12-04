"""Build a bounded weekly review digest without publishing or dropping candidates."""

from __future__ import annotations

import hashlib
from collections import Counter
from datetime import UTC, datetime
from typing import Any

REVIEW_LIMIT = 10
PRIORITY_LIMIT = 3
IMPORTANCE_ORDER = {"high": 0, "medium": 1, "low": 2, "unknown": 3}


def stable_candidate_id(candidate: dict[str, Any]) -> str:
    """Keep existing IDs; derive a stable URL-based ID for legacy records if absent."""
    existing = candidate.get("candidate_id")
    if isinstance(existing, str) and existing:
        return existing
    url = str(candidate.get("source_url") or candidate.get("url") or "").split("#", 1)[0]
    identity = str(
        candidate.get("doi") or url or candidate.get("title") or "unknown"
    ).strip().lower()
    return hashlib.sha256(identity.encode()).hexdigest()[:20]


def _normalize(candidate: dict[str, Any]) -> dict[str, Any]:
    row = dict(candidate)
    row["candidate_id"] = stable_candidate_id(row)
    row.setdefault("source_url", row.get("url"))
    row.setdefault("source_date", row.get("published_at"))
    row.setdefault("source_date_type", "legacy_date_semantics_unverified")
    row.setdefault("event_date", None)
    row.setdefault("planned_date", None)
    row.setdefault("event_status", "unverified")
    row.setdefault("verified_outcome", False)
    row.setdefault(
        "candidate_domains",
        row.get("domains") or ([row["domain"]] if row.get("domain") else []),
    )
    row.setdefault("tentative_importance", "unknown")
    row.setdefault("importance_reason", "旧形式の記録。根拠を再確認するまで重要度不明。")
    row.setdefault("review_status", "pending_review")
    row.setdefault("unverified_questions", [
        "一次情報源と公開日を再確認する",
        "事実、独立検証、社会的影響を確認する",
    ])
    return row


def build_digest(
    candidates: list[dict[str, Any]], retrieved_at: str | None = None
) -> dict[str, Any]:
    """Return up to ten pending items and retain every other item for a later run."""
    normalized: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        row = _normalize(candidate)
        normalized.setdefault(row["candidate_id"], row)
    pending = [
        row for row in normalized.values()
        if row.get("review_status", "pending_review") == "pending_review"
    ]
    # Give never-digested items a turn before re-surfacing candidates already in a prior digest.
    pending.sort(key=lambda row: (bool(row.get("last_digest_at")),
                                  IMPORTANCE_ORDER.get(row.get("tentative_importance"), 3),
                                  str(row.get("source_date") or "")))
    selected, deferred = pending[:REVIEW_LIMIT], pending[REVIEW_LIMIT:]
    domains = Counter(domain for row in pending for domain in row.get("candidate_domains", []))
    sources = Counter(row.get("source_id", "unknown") for row in pending)
    importance = Counter(row.get("tentative_importance", "unknown") for row in pending)
    return {
        "schema_version": "1.0.0",
        "retrieved_at": retrieved_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "dry_run": True,
        "review_limit": REVIEW_LIMIT,
        "priority_limit": PRIORITY_LIMIT,
        "candidate_count": len(normalized),
        "pending_count": len(pending),
        "selected_count": len(selected),
        "deferred_count": len(deferred),
        "source_counts": dict(sorted(sources.items())),
        "domain_counts": dict(sorted(domains.items())),
        "importance_counts": {level: importance.get(level, 0) for level in IMPORTANCE_ORDER},
        "priority_review": selected[:PRIORITY_LIMIT],
        "review_items": selected,
        "retained_for_next": deferred,
        "non_pending_count": len(normalized) - len(pending),
        "side_effects": {"issues_created": 0, "milestones_published": 0},
    }

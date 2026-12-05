"""Deterministic monthly observation reports and append-only signal time classes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
TEMPORAL_PATH = ROOT / "data/signals/temporal-classifications.json"
TEMPORAL_SCHEMA = ROOT / "schemas/temporal-classifications.schema.json"
REPORT_SCHEMA = ROOT / "schemas/monthly-report.schema.json"
REPORT_DIR = ROOT / "data/reports"


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, payload: Any) -> bool:
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == encoded:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(encoded)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)
    return True


def validate(schema_path: Path, payload: Any) -> None:
    Draft202012Validator(read(schema_path), format_checker=FormatChecker()).validate(payload)


def temporal_classifications(
    signals: list[dict], classified_at: str, previous_cutoff: str | None = None
) -> dict:
    """First pass: historic observations are baseline; source corrections are revisions."""
    events = []
    source_rows = _all_observations()
    source_by_id = {
        row.get("observation_id"): row for row in source_rows if row.get("observation_id")
    }
    metr_file = ROOT / "data/observations/metr_time_horizons.json"
    if metr_file.exists():
        source_by_id.update(
            {row.get("observation_id"): row for row in read(metr_file) if row.get("observation_id")}
        )
    for signal in signals:
        is_revision = signal["direction"] == "revision"
        referenced = [
            source_by_id.get(observation_id, {})
            for observation_id in signal.get("observation_ids", [])
        ]
        retrieved_dates = [
            row.get("retrieved_at")
            for row in referenced
            if row.get("retrieved_at") and row["retrieved_at"] <= classified_at
        ]
        is_new_observation = bool(
            previous_cutoff and retrieved_dates and max(retrieved_dates) > previous_cutoff
        )
        classification = "REVISION" if is_revision else "NEW" if is_new_observation else "BASELINE"
        events.append(
            {
                "event_id": "tc_"
                + hashlib.sha256(
                    f"{signal['signal_id']}|{classification}|1.0.0".encode()
                ).hexdigest()[:20],
                "signal_id": signal["signal_id"],
                "classification": classification,
                "classification_status": "classified",
                "observation_period": signal["comparison_period"]["to"],
                "event_date": None,
                "source_dates": [
                    {
                        "observation_id": observation_id,
                        "observation_period": source_by_id.get(observation_id, {}).get(
                            "observation_period"
                        ),
                        "published_at": source_by_id.get(observation_id, {}).get("published_at"),
                        "retrieved_at": source_by_id.get(observation_id, {}).get("retrieved_at"),
                        "model_release_date": source_by_id.get(observation_id, {}).get(
                            "model_release_date"
                        ),
                        "evaluation_date": source_by_id.get(observation_id, {}).get(
                            "evaluation_date"
                        ),
                    }
                    for observation_id in signal.get("observation_ids", [])
                ],
                "detected_at": signal["detected_at"],
                "classified_at": classified_at,
                "rule_id": "initial-history-review",
                "rule_version": "1.0.0",
                "review_status": "pending_review",
                "rationale": (
                    "過去観測の訂正・revisionを示すデータ品質イベント。"
                    if is_revision
                    else "前回締切以降に取得された新しい観測結果。発生日が新しいことは示さない。"
                    if is_new_observation
                    else "初回レポート生成時に参照した既存の過去傾向。新規社会変化を意味しない。"
                ),
                "supersedes_event_id": None,
            }
        )
    return {"schema_version": "1.0.0", "events": events}


def append_classification_events(existing: dict, candidates: list[dict]) -> bool:
    """Append changed classifications without rewriting the prior event."""
    latest_by_signal: dict[str, dict] = {}
    for event in existing["events"]:
        latest_by_signal[event["signal_id"]] = event
    known_ids = {event["event_id"] for event in existing["events"]}
    additions = []
    for event in candidates:
        previous = latest_by_signal.get(event["signal_id"])
        if previous and previous["classification"] == event["classification"]:
            continue
        if event["event_id"] in known_ids:
            # A signal can return to an earlier class after a correction (for
            # example NEW -> BASELINE when its retrieval timestamp is future-dated).
            # Keep the history append-only by deriving a transition-specific ID.
            event = dict(event)
            prior_event_id = previous["event_id"] if previous else ""
            event["event_id"] = "tc_" + hashlib.sha256(
                f"{event['event_id']}|supersedes:{prior_event_id}".encode()
            ).hexdigest()[:20]
            if event["event_id"] in known_ids:
                continue
        event["supersedes_event_id"] = previous["event_id"] if previous else None
        additions.append(event)
        latest_by_signal[event["signal_id"]] = event
    if additions:
        existing["events"].extend(additions)
        return True
    return False


def _all_observations() -> list[dict]:
    rows: list[dict] = []
    for path in (ROOT / "data/observations").glob("*.json"):
        try:
            data = read(path)
        except (ValueError, OSError):
            continue
        if isinstance(data, list):
            for row in data:
                if not isinstance(row, dict):
                    continue
                if "indicator_id" in row:
                    rows.append(row)
                elif path.name == "metr_time_horizons.json" and row.get("observation_id"):
                    rows.append(
                        {**row, "indicator_id": "metr_time_horizon", "region": "benchmark_tasks"}
                    )
    return rows


def _previous_month(month: str) -> str:
    year, number = (int(part) for part in month.split("-"))
    return f"{year - 1:04d}-12" if number == 1 else f"{year:04d}-{number - 1:02d}"


def _observation_key(row: dict) -> tuple:
    if row.get("indicator_id") == "metr_time_horizon":
        return (
            "metr_time_horizon", row.get("region", "benchmark_tasks"),
            row.get("benchmark_version"), row.get("success_probability"),
            row.get("tasks_version"), tuple(row.get("scaffolds") or []),
            row.get("model_alias"), row.get("model_release_date"),
        )
    return (row.get("indicator_id", ""), row.get("region", ""), row.get("observation_period", ""))


def _latest_observation_map(rows: list[dict]) -> dict[tuple, dict]:
    latest: dict[tuple, dict] = {}
    for row in rows:
        key = _observation_key(row)
        prior = latest.get(key)
        rank = (row.get("revision", 1), row.get("retrieved_at") or "")
        if prior is None or rank > (prior.get("revision", 1), prior.get("retrieved_at") or ""):
            latest[key] = row
    return latest


def build_report(month: str, generated_at: str | None = None) -> dict:
    datetime.strptime(month, "%Y-%m")
    generated_at = generated_at or datetime.now(UTC).isoformat().replace("+00:00", "Z")
    current_month = generated_at[:7]
    month_file = REPORT_DIR / f"{month}.json"
    period_complete = month < current_month
    report_policy = read(ROOT / "config/monthly_report.json")["report_policy"]
    candidate_report_type = (
        "monthly_final"
        if period_complete
        else "baseline"
        if month == report_policy["initial_month"]
        else "preliminary"
    )
    signals = read(ROOT / "data/signals/history.json")["signals"]
    assessment_path = ROOT / f"data/hypothesis_assessments/{month}.json"
    assessments_doc = read(assessment_path) if assessment_path.exists() else {"assessments": []}
    assessments = assessments_doc["assessments"]
    snapshot_path = ROOT / f"data/snapshots/{month}.json"
    snapshots = read(snapshot_path) if snapshot_path.exists() else []
    snapshot_ids = [item["snapshot_id"] for item in snapshots]
    observations = _all_observations()
    latest_observations = _latest_observation_map(observations)
    valid_retrieval_times = [
        row["retrieved_at"]
        for row in observations
        if row.get("retrieved_at") and row["retrieved_at"] <= generated_at
    ]
    future_retrieval_rows = [
        row
        for row in observations
        if row.get("retrieved_at") and row["retrieved_at"] > generated_at
    ]
    data_cutoff_at = max(valid_retrieval_times, default=generated_at)
    catalog = read(ROOT / "config/indicators.json")["indicators"]
    manual_registry = read(ROOT / "config/manual_update_registry.json")["indicators"]
    manual_due_by_id = {item["indicator_id"]: item for item in manual_registry}
    latest: dict[str, str] = {}
    observed_ids: set[str] = set()
    periods: dict[str, set[str]] = {}
    retrieved: dict[str, str] = {}
    latest_model_release: dict[str, str] = {}
    for row in observations:
        iid = row.get("indicator_id")
        if not iid:
            continue
        observed_value = (
            row.get("horizon_hours")
            if iid == "metr_time_horizon"
            else row.get("value")
        )
        is_observed = row.get("status", "observed") == "observed" and observed_value is not None
        if is_observed:
            observed_ids.add(iid)
        period = str(row.get("observation_period", ""))
        if period and is_observed:
            latest[iid] = max(latest.get(iid, ""), period)
            periods.setdefault(iid, set()).add(period)
        if is_observed and row.get("retrieved_at") and row["retrieved_at"] <= generated_at:
            retrieved[iid] = max(retrieved.get(iid, ""), row["retrieved_at"])
        release = row.get("model_release_date")
        if release:
            latest_model_release[iid] = max(latest_model_release.get(iid, ""), release)
    prices = read(ROOT / "config/inference_prices.json")
    price_records = prices.get("records", []) if isinstance(prices, dict) else prices
    if price_records:
        observed_ids.add("ai_inference_token_price")
    domains = [
        "intelligence",
        "science",
        "robotics",
        "energy",
        "production",
        "work",
        "institutions",
        "living-cost",
        "distribution",
        "health",
    ]
    coverage = []
    for domain in domains:
        indicators = [item for item in catalog if item["domain_id"] == domain]
        observed = [item for item in indicators if item["id"] in observed_ids]
        coverage.append(
            {
                "domain_id": domain,
                "measured_indicator_count": len(observed),
                "automated_indicator_count": sum(
                    item["update_mode"] == "automated" for item in observed
                ),
                "manual_indicator_count": sum(item["update_mode"] == "manual" for item in observed),
                "latest_observation_period": max(
                    (latest[item["id"]] for item in observed if item["id"] in latest),
                    default=None,
                ),
                "latest_model_release_date": max(
                    (
                        latest_model_release[item["id"]]
                        for item in observed
                        if item["id"] in latest_model_release
                    ),
                    default=None,
                ),
                "last_retrieved_at": max(
                    (retrieved[item["id"]] for item in observed if item["id"] in retrieved),
                    default=None,
                ),
                "comparable_series_count": sum(
                    len(periods.get(item["id"], set())) >= 2 for item in observed
                ),
                "signal_detection_covered": any(
                    signal["domain_id"] == domain for signal in signals
                ),
                "unobserved_major_indicators": [
                    item["id"] for item in indicators if item["id"] not in observed_ids
                ][:8],
                "unobserved_reason": (
                    "定義済み指標に観測値がないものは未観測。"
                    "自動取得可能性だけでは観測済みとしない。"
                ),
                "manual_updates_overdue": [
                    item["id"]
                    for item in indicators
                    if item["update_mode"] == "manual"
                    and item["id"] in manual_due_by_id
                    and manual_due_by_id[item["id"]]["next_check_due"] < generated_at[:10]
                ],
                "collector_execution_history": "実行履歴はレポート入力に含まれず未確認。",
            }
        )
    fingerprint_payload = {
        "month": month,
        "period_status": "complete" if period_complete else "in_progress",
        "report_type": candidate_report_type,
        "signals": sorted(signal["signal_id"] for signal in signals),
        "assessments": assessments,
        "snapshots": snapshot_ids,
        "coverage": coverage,
        "observations": sorted(
            [
                (
                    row.get("observation_id", ""),
                    row.get("indicator_id", ""),
                    row.get("region", ""),
                    row.get("observation_period", ""),
                    row.get("value"),
                    row.get("revision"),
                    row.get("retrieved_at"),
                )
                for row in observations
            ],
            key=lambda item: json.dumps(item, sort_keys=True),
        ),
        "inference_prices": price_records,
    }
    fingerprint = hashlib.sha256(
        json.dumps(fingerprint_payload, sort_keys=True).encode()
    ).hexdigest()[:20]
    stable_report_id = f"report_{month}_{fingerprint}"
    existing_report = None
    if month_file.exists():
        revisions = read(month_file).get("revisions", [])
        existing_report = next(
            (entry for entry in revisions if entry.get("report_id") == stable_report_id), None
        )
    assessment_map = {item["hypothesis_id"]: item for item in assessments}
    assessment_fingerprint = hashlib.sha256(
        json.dumps(assessments, sort_keys=True).encode()
    ).hexdigest()[:16]
    hypothesis_rows = []
    for hid in [f"H{i}" for i in range(1, 8)]:
        item = assessment_map.get(hid, {})
        hypothesis_rows.append(
            {
                "hypothesis_id": hid,
                "current_state": item.get("state", "insufficient_evidence"),
                "previous_state": None,
                "new_supporting_signal_ids": [],
                "new_contradicting_signal_ids": [],
                "unknowns": item.get("unknowns", ["評価記録なし"]),
                "evidence_strength": item.get("evidence_strength", "none"),
                "change_reason": (
                    "初回月次レポートのため前月比較不可。個別シグナルから仮説状態を自動変更しない。"
                ),
                "review_status": item.get("review_status", "pending_review"),
            }
        )
    # Rank by evidence/review/freshness before magnitude; retain every source signal.
    review_rank = {"reviewed": 0, "pending_review": 1, "dismissed": 2}
    strength_rank = {"high": 0, "moderate": 1, "low": 2, "none": 3}
    level_rank = {"CRITICAL": 0, "ALERT": 1, "WATCH": 2, "INFO": 3}
    signal_order = sorted(
        signals,
        key=lambda s: (
            level_rank.get(s["notification_level"], 4),
            strength_rank.get(s["evidence_strength"], 4),
            0 if s["data_freshness"] == "fresh" else 1,
            0 if s["comparability"] == "comparable" else 1,
            review_rank.get(s["review_status"], 3),
            s["signal_id"],
        ),
    )
    time_classes_path = ROOT / "data/signals/temporal-classifications.json"
    temporal_doc = (
        read(time_classes_path)
        if time_classes_path.exists()
        else temporal_classifications(signals, generated_at)
    )
    time_class_by_signal = {
        item["signal_id"]: item["classification"] for item in temporal_doc["events"]
    }
    monthly_signals = [
        {
            "signal_id": s["signal_id"],
            "temporal_class": time_class_by_signal.get(s["signal_id"], "BASELINE"),
            "notification_level": s["notification_level"],
            "review_status": s["review_status"],
            "title": s["title"],
            "comparison_period": s["comparison_period"],
        }
        for s in signal_order[:10]
    ]
    axis_categories = {
        "technical": {"capability", "scientific_breakthrough", "adoption"},
        "economic": {"cost", "productivity", "distribution"},
        "social": {"labour", "living_standard", "institution"},
    }
    signals_by_axis = {
        axis: [
            {
                "signal_id": signal["signal_id"],
                "category": signal["category"],
                "region": signal["region"],
                "comparison_period": signal["comparison_period"],
                "temporal_class": time_class_by_signal.get(signal["signal_id"], "BASELINE"),
                "review_status": signal["review_status"],
                "title": signal["title"],
            }
            for signal in signals
            if signal["category"] in categories
        ]
        for axis, categories in axis_categories.items()
    }
    observation_values = [
        {
            "comparison_key": json.dumps(key, ensure_ascii=False, separators=(",", ":")),
            "observation_id": row.get("observation_id"),
            "indicator_id": row.get("indicator_id"),
            "region": row.get("region"),
            "observation_period": row.get("observation_period"),
            "value": row.get("value"),
            "unit": row.get("unit"),
            "revision": row.get("revision"),
            "retrieved_at": row.get("retrieved_at"),
            "published_at": row.get("published_at"),
            "model_alias": row.get("model_alias"),
            "model_release_date": row.get("model_release_date"),
            "evaluation_date": row.get("evaluation_date"),
            "benchmark_version": row.get("benchmark_version"),
            "success_probability": row.get("success_probability"),
            "tasks_version": row.get("tasks_version"),
            "scaffolds": row.get("scaffolds"),
        }
        for key, row in sorted(latest_observations.items())
    ]
    observation_values.extend(
        {
            "comparison_key": json.dumps(
                (
                    "ai_inference_token_price",
                    row.get("provider"),
                    row.get("model_version"),
                    row.get("pricing_tier"),
                ),
                ensure_ascii=False,
                separators=(",", ":"),
            ),
            "indicator_id": "ai_inference_token_price",
            "region": "GLOBAL",
            "observation_period": row.get("checked_at"),
            "value": None,
            "unit": "USD per million tokens",
            "revision": hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16],
            "retrieved_at": row.get("checked_at"),
            "published_at": row.get("price_applies_from"),
            "provider": row.get("provider"),
            "model_version": row.get("model_version"),
            "input_usd_per_million_tokens": row.get("input_usd_per_million_tokens"),
            "output_usd_per_million_tokens": row.get("output_usd_per_million_tokens"),
            "cached_input_usd_per_million_tokens": row.get("cached_input_usd_per_million_tokens"),
            "pricing_tier": row.get("pricing_tier"),
        }
        for row in price_records
    )
    prior_report = None
    prior_path = REPORT_DIR / f"{_previous_month(month)}.json"
    if prior_path.exists():
        prior_revisions = read(prior_path).get("revisions", [])
        if prior_revisions:
            prior_report = prior_revisions[-1]
    comparison_available = bool(
        prior_report
        and prior_report.get("methodology_version") == "monthly-report-1.0.0"
        and prior_report.get("observation_values") is not None
    )
    comparison = {
        "available": comparison_available,
        "reason": "前月レポートがないか、入力方法論・観測履歴が比較できません。"
        if not comparison_available
        else "同じ方法論版の前月レポートと比較しました。",
        "observation_changes": [],
        "new_signals": [],
        "continued_signals": [],
        "corrected_or_retracted_signals": [],
        "hypothesis_state_changes": [],
        "coverage_changes": [],
        "freshness_changes": [],
        "collector_status_changes": [],
    }
    if comparison_available and prior_report:
        prior_values = {
            item.get(
                "comparison_key",
                json.dumps(
                    (item.get("indicator_id"), item.get("region"), item.get("observation_period")),
                    separators=(",", ":"),
                ),
            ): item
            for item in prior_report["observation_values"]
            if item.get("indicator_id") != "metr_time_horizon" or item.get("comparison_key")
        }
        comparison["observation_changes"] = [
            {"key": key, "from": prior_values[key], "to": item}
            for item in observation_values
            if (key := item["comparison_key"]) in prior_values
            and (item["value"], item["revision"])
            != (prior_values[key]["value"], prior_values[key]["revision"])
        ]
        prior_signal_ids = set(prior_report["signal_ids"])
        current_signal_ids = {item["signal_id"] for item in signals}
        comparison["new_signals"] = sorted(current_signal_ids - prior_signal_ids)
        comparison["continued_signals"] = sorted(current_signal_ids & prior_signal_ids)
        review_events = read(ROOT / "data/signals/reviews.json").get("events", [])
        comparison["corrected_or_retracted_signals"] = sorted(
            {
                item["signal_id"]
                for item in review_events
                if item.get("event_type") in {"correction", "retraction"}
                and item.get("signal_id") in prior_signal_ids | current_signal_ids
            }
        )
        prior_hypotheses = {
            item["hypothesis_id"]: item["current_state"] for item in prior_report["hypotheses"]
        }
        comparison["hypothesis_state_changes"] = [
            {
                "hypothesis_id": item["hypothesis_id"],
                "from": prior_hypotheses[item["hypothesis_id"]],
                "to": item["current_state"],
            }
            for item in hypothesis_rows
            if item["hypothesis_id"] in prior_hypotheses
            and prior_hypotheses[item["hypothesis_id"]] != item["current_state"]
        ]
        prior_coverage = {item["domain_id"]: item for item in prior_report["coverage"]}
        comparison["coverage_changes"] = [
            {"domain_id": item["domain_id"], "from": prior_coverage[item["domain_id"]], "to": item}
            for item in coverage
            if item["domain_id"] in prior_coverage and prior_coverage[item["domain_id"]] != item
        ]
        comparison["freshness_changes"] = [
            {
                "domain_id": item["domain_id"],
                "from": prior_coverage[item["domain_id"]].get("last_retrieved_at"),
                "to": item.get("last_retrieved_at"),
            }
            for item in coverage
            if item["domain_id"] in prior_coverage
            and prior_coverage[item["domain_id"]].get("last_retrieved_at")
            != item.get("last_retrieved_at")
        ]
        comparison["collector_status_changes"] = [
            {
                "status": "unavailable",
                "reason": "GitHub Actionsのcollector実行履歴がレポート生成入力に未接続。",
            }
        ]
        comparison["freshness_changes"] = [
            {
                "domain_id": item["domain_id"],
                "from": prior_coverage[item["domain_id"]].get("last_retrieved_at"),
                "to": item.get("last_retrieved_at"),
            }
            for item in coverage
            if item["domain_id"] in prior_coverage
            and prior_coverage[item["domain_id"]].get("last_retrieved_at")
            != item.get("last_retrieved_at")
        ]
        comparison["collector_status_changes"] = [
            {"status": "unavailable", "reason": "Actions実行履歴はレポート生成入力に未接続。"}
        ]
    report_type = (
        existing_report.get("report_type")
        if existing_report
        else candidate_report_type
    )
    period_label = "月中" if not period_complete else "期間終了後"
    report_kind_label = (
        "月次確定"
        if report_type == "monthly_final"
        else "初回ベースライン"
        if report_type == "baseline"
        else "速報"
    )
    report = {
        "report_id": stable_report_id,
        "target_month": month,
        "report_type": report_type,
        "period_status": "complete" if period_complete else "in_progress",
        "data_cutoff_at": data_cutoff_at,
        "generated_at": generated_at,
        "methodology_version": "monthly-report-1.0.0",
        "review_status": "pending_review",
        "input_fingerprint": fingerprint,
        "snapshot_ids": snapshot_ids,
        "hypothesis_assessment_snapshot_ids": [f"assessment-{month}-{assessment_fingerprint}"],
        "signal_ids": [signal["signal_id"] for signal in signals],
        "approved_milestone_ids": [
            m["milestone_id"]
            for m in read(ROOT / "data/milestones/records.json")
            if m.get("editorial_review", {}).get("status") == "reviewed"
        ],
        "supersedes_report_id": None,
        "revision_relation": "original",
        "correction_history": [],
        "comparison": comparison,
        "executive_summary": [
            f"{month}を対象とする{period_label}の月次レポートです。種別: {report_kind_label}。",
            "ATIおよび軸スコアは算出不可です。観測カバレッジは社会進展度を表しません。",
            "既存シグナルは初回分類では過去傾向（BASELINE）またはデータ訂正（REVISION）であり、今月の発生を意味しません。",
        ],
        "important_signals": monthly_signals,
        "progress_by_axis": {
            **signals_by_axis,
            "comparability_note": "地域・期間・定義が異なる観測を直接比較しません。",
        },
        "hypotheses": hypothesis_rows,
        "bottlenecks": {
            "status": "not_identifiable",
            "candidates": [],
            "reason": "比較可能な複数領域の根拠が不足しています。",
        },
        "scenarios": {
            "status": "not_identifiable",
            "scenario_ids": ["A", "B", "C"],
            "reason": "発生確率や最有力シナリオを示す根拠はありません。",
        },
        "coverage": coverage,
        "observation_values": observation_values,
        "milestone_bias": {
            "record_count": len(read(ROOT / "data/milestones/records.json")),
            "candidate_queue": "実行Artifactの集計内訳は本レポート入力にありません。",
            "unreviewed_formal_records": sum(
                m.get("editorial_review", {}).get("status") == "pending_review"
                for m in read(ROOT / "data/milestones/records.json")
            ),
        },
        "data_quality": {
            "missing_or_late_data": [
                "生活費負担率",
                "同等品質AIタスク費用",
                "ロボット介入頻度",
                "基本生活維持労働時間",
            ],
            "caveats": [
                "METR評価時期と取得時期は別。一般的な公開日は不明として保持。",
                "長期LCOE比較は初回ベースラインで、直近の急落ではありません。",
                "未レビューシグナルは確定評価の根拠にしません。",
            ],
            "future_dated_retrieval_count": len(future_retrieval_rows),
            "future_dated_retrievals": sorted(
                {row["retrieved_at"] for row in future_retrieval_rows}
            ),
        },
        "next_observation_priorities": [
            "次回更新後に新規観測と過去傾向を切り分ける",
            "CPI・賃金・労働時間の比較可能な複数期間を確認する",
            "主要な未観測領域の更新期限と取得状態を確認する",
        ],
        "references": {
            "signal_ids": [s["signal_id"] for s in signals],
            "snapshot_ids": snapshot_ids,
            "observation_ids": sorted(
                row["observation_id"] for row in observations if row.get("observation_id")
            ),
            "assessment_month": month,
            "approved_milestone_ids": [],
        },
    }
    if future_retrieval_rows:
        report["data_quality"]["caveats"].append(
            "一部観測レコードの取得日時が生成時刻より未来です。"
            "その取得日時は締切・NEW判定に使わず、原記録の確認が必要です。"
        )
    return report


def generate(month: str, *, apply: bool = False, generated_at: str | None = None) -> dict:
    report = build_report(month, generated_at)
    validate(REPORT_SCHEMA, report)
    signals = read(ROOT / "data/signals/history.json")["signals"]
    destination = REPORT_DIR / f"{month}.json"
    # Keep the comparison cutoff anchored to the preceding reporting period.
    # Using the latest revision of this same month would flip stable NEW events
    # back to BASELINE on a second generation once its retrieval time became
    # the new cutoff.
    previous_cutoff = None
    if previous_cutoff is None:
        earlier = sorted(REPORT_DIR.glob("*.json")) if REPORT_DIR.exists() else []
        for prior_path in earlier:
            if prior_path.stem < month:
                prior_doc = read(prior_path)
                if prior_doc.get("revisions"):
                    previous_cutoff = prior_doc["revisions"][-1].get("data_cutoff_at")
    temporal = temporal_classifications(signals, report["generated_at"], previous_cutoff)
    validate(TEMPORAL_SCHEMA, temporal)
    envelope = {"schema_version": "1.0.0", "target_month": month, "revisions": []}
    if destination.exists():
        envelope = read(destination)
    previous = next(
        (item for item in envelope["revisions"] if item["report_id"] == report["report_id"]), None
    )
    if previous:
        report = previous
    elif envelope["revisions"]:
        report["supersedes_report_id"] = envelope["revisions"][-1]["report_id"]
        report["revision_relation"] = "update"
        envelope["revisions"].append(report)
    else:
        envelope["revisions"] = [report]
    changed = False
    if apply:
        changed = write(destination, envelope)
        if not TEMPORAL_PATH.exists():
            changed = write(TEMPORAL_PATH, temporal) or changed
        # Existing classifications are immutable; add only unseen signals in later runs.
        else:
            existing = read(TEMPORAL_PATH)
            if append_classification_events(existing, temporal["events"]):
                changed = write(TEMPORAL_PATH, existing) or changed
    return {"report": report, "changed": changed, "dry_run": not apply}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--month", default="2026-12")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    result = generate(args.month, apply=args.apply)
    report = result["report"]
    print(
        json.dumps(
            {
                "report_id": report["report_id"],
                "report_type": report["report_type"],
                "signal_count": len(report["signal_ids"]),
                "domain_count": len(report["coverage"]),
                "dry_run": result["dry_run"],
                "changed": result["changed"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

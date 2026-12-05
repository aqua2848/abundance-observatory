"""Rule-based, append-only observation signal detection.

Signals describe narrow measurements. They do not update hypothesis assessments.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
DOMAIN_BY_CATEGORY = {
    "capability": "intelligence",
    "cost": "energy",
    "living_standard": "living-cost",
    "labour": "work",
    "data_quality": "data_quality",
}
OBSERVATION_FILES = (
    "mvp.json",
    "world_bank.json",
    "japan_labor.json",
    "japan_cost_of_living.json",
    "energy_costs.json",
    "robotics.json",
    "distribution.json",
)
SIGNAL_SCHEMA = ROOT / "schemas/observation-signal.schema.json"
HISTORY_SCHEMA = ROOT / "schemas/signal-history.schema.json"
STATUS_SCHEMA = ROOT / "schemas/signal-rule-status.schema.json"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json_atomic(path: Path, payload: Any) -> bool:
    """Write deterministic JSON only when content changed; return whether changed."""
    rendered = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == rendered:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(rendered)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)
    return True


def _latest_rows(rows: list[dict]) -> list[dict]:
    """Keep the highest revision for each indicator/region/period, deterministically."""
    grouped: dict[tuple[str, str, str], dict] = {}
    for row in rows:
        key = (
            row.get("indicator_id", ""),
            row.get("region", ""),
            row.get("observation_period", ""),
        )
        current = grouped.get(key)
        if current is None or (row.get("revision", 1), row.get("retrieved_at") or "") > (
            current.get("revision", 1),
            current.get("retrieved_at") or "",
        ):
            grouped[key] = row
    return list(grouped.values())


def _ym(value: str) -> int | None:
    try:
        year, month = value.split("-", 1)
        y, m = int(year), int(month)
        return y * 12 + m - 1 if 1 <= m <= 12 else None
    except (ValueError, AttributeError):
        return None


def _ym_text(index: int) -> str:
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def _age_status(
    record: dict, max_days: int | None, as_of: date, *, use_event_date: bool = False
) -> str:
    fields = ("source_last_updated", "published_at", "model_release_date", "retrieved_at")
    value = None
    for field in fields:
        if use_event_date and field == "retrieved_at":
            continue
        value = record.get(field)
        if value:
            break
    if not value:
        period = record.get("observation_period")
        if period and len(period) == 7 and _ym(period) is not None:
            value = f"{period}-01"
        elif period and len(period) == 4 and period.isdigit():
            value = f"{period}-01-01"
    if not value or max_days is None:
        return "unknown"
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError:
        return "unknown"
    return "fresh" if (as_of - parsed).days <= max_days else "stale"


def _relation(hypothesis_id: str, category: str, direction: str) -> tuple[str, str]:
    if category == "data_quality":
        return "undetermined", "運用・データ品質のイベントであり、社会変化の方向を示しません。"
    if category == "capability":
        relation = (
            "supporting"
            if direction == "increase"
            else "contradicting"
            if direction == "decrease"
            else "undetermined"
        )
        return relation, "限定されたMETR評価系列上の変化であり、知的労働全体への波及は未確認です。"
    if category == "cost" and hypothesis_id in {"H3", "H4"}:
        if hypothesis_id == "H4":
            return (
                "contextual",
                "発電LCOEの変化であり、財・サービスの供給コストや生産能力を直接測定しません。",
            )
        relation = (
            "supporting"
            if direction == "decrease"
            else "contradicting"
            if direction == "increase"
            else "undetermined"
        )
        return (
            relation,
            "同一条件の発電LCOE系列の変化です。最終利用者価格や供給安定性は示しません。",
        )
    if category == "labour" and hypothesis_id == "H5":
        relation = (
            "supporting"
            if direction == "increase"
            else "contradicting"
            if direction == "decrease"
            else "undetermined"
        )
        return relation, "実質賃金前年同月比の単月観測です。所得分配全体や持続性は未確認です。"
    if category == "living_standard":
        return (
            "contextual",
            "消費者物価指数の品目別変化であり、実際の家計負担や生活水準の変化を直接測定しません。",
        )
    if category == "cost" and hypothesis_id in {"H1", "H4"}:
        return (
            "contextual",
            "AIトークン価格は同等品質のタスク完了費用や財・サービスの生産コストではありません。",
        )
    return "contextual", "この指標単独では仮説の支持・反証を判定できません。"


def _make_signal(
    *,
    rule: dict,
    indicator_id: str,
    category: str,
    region: str,
    period_from: str | None,
    period_to: str | None,
    observed: float | None,
    baseline: float | None,
    unit: str | None = None,
    references: list[str],
    direction: str,
    evidence_strength: str,
    freshness: str,
    comparability: str,
    level: str,
    title: str,
    summary: str,
    evidence: list[str],
    uncertainty: str,
    caveats: list[str],
    detected_at: str,
    supersedes: str | None = None,
    observation_ids: list[str] | None = None,
    event_references: list[str] | None = None,
    identity_event_references: list[str] | None = None,
) -> dict:
    change = observed - baseline if observed is not None and baseline is not None else None
    change_rate = (
        (change / abs(baseline) * 100) if change is not None and baseline not in (None, 0) else None
    )
    links = []
    for hypothesis_id in rule.get("hypotheses", []):
        relationship, rationale = _relation(hypothesis_id, category, direction)
        links.append(
            {"hypothesis_id": hypothesis_id, "relation": relationship, "rationale": rationale}
        )
    identity = {
        "rule_id": rule["rule_id"],
        "rule_version": rule["version"],
        "indicator_id": indicator_id,
        "observations": sorted(observation_ids if observation_ids is not None else references),
        "events": sorted(
            identity_event_references
            if identity_event_references is not None
            else event_references or []
        ),
        "period_to": period_to,
        "observed": observed,
        "baseline": baseline,
    }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:24]
    return {
        "signal_id": f"sig_{digest}",
        "indicator_id": indicator_id,
        "category": category,
        "hypothesis_links": links,
        "domain_id": DOMAIN_BY_CATEGORY.get(category, "other"),
        "region": region,
        "comparison_period": {"from": period_from, "to": period_to},
        "observed_value": observed,
        "baseline_value": baseline,
        "unit": unit,
        "change_amount": change,
        "change_percent": change_rate,
        "direction": direction,
        "notification_level": level,
        "evidence_strength": evidence_strength,
        "data_freshness": freshness,
        "comparability": comparability,
        "rule_id": rule["rule_id"],
        "rule_version": rule["version"],
        "observation_ids": observation_ids if observation_ids is not None else references,
        "event_references": event_references or [],
        "detected_at": detected_at,
        "review_status": "pending_review",
        "title": title,
        "summary": summary,
        "evidence": evidence,
        "uncertainty": uncertainty,
        "caveats": caveats,
        "record_relation": "correction" if supersedes else "original",
        "supersedes_signal_id": supersedes,
    }


def _rule(rules: list[dict], rule_id: str) -> dict:
    return next(rule for rule in rules if rule["rule_id"] == rule_id)


def detect_signals(
    *,
    observations: list[dict],
    metr: list[dict],
    prices: dict,
    manual_registry: dict,
    rules_payload: dict,
    as_of: date | None = None,
    detected_at: str | None = None,
    collector_status: dict[str, str] | None = None,
    workflow_run_id: str | None = None,
) -> tuple[list[dict], list[dict]]:
    """Return deterministic candidates and coverage report without side effects."""
    as_of = as_of or date.today()
    detected_at = detected_at or datetime.now(UTC).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )
    collector_status = collector_status or {}
    rules = rules_payload["rules"]
    current = _latest_rows([r for r in observations if r.get("is_demo") is not True])
    candidates: list[dict] = []
    evaluations: list[dict] = []

    def evaluation(
        rule_id: str,
        indicator_id: str | None,
        state: str,
        reason: str,
        count: int = 0,
        period: str | None = None,
    ) -> None:
        evaluations.append(
            {
                "rule_id": rule_id,
                "rule_version": _rule(rules, rule_id)["version"],
                "indicator_id": indicator_id,
                "state": state,
                "reason": reason,
                "available_observations": count,
                "latest_period": period,
            }
        )

    # Monthly CPI: exact same-month annual comparisons, same region/unit, highest revision.
    rule = _rule(rules, "cpi-year-over-year")
    for indicator_id in rule["indicator_ids"]:
        series = sorted(
            (
                r
                for r in current
                if r.get("indicator_id") == indicator_id
                and r.get("status") == "observed"
                and isinstance(r.get("value"), (int, float))
            ),
            key=lambda r: r.get("observation_period", ""),
        )
        latest = series[-1] if series else None
        if not latest:
            evaluation(
                rule["rule_id"], indicator_id, "insufficient_data", "利用可能な実測値がありません。"
            )
            continue
        period_idx = _ym(latest.get("observation_period", ""))
        baseline = (
            next(
                (
                    r
                    for r in series
                    if _ym(r.get("observation_period", "")) == period_idx - rule["period_months"]
                    and r.get("region") == latest.get("region")
                    and r.get("unit") == latest.get("unit")
                ),
                None,
            )
            if period_idx is not None
            else None
        )
        if baseline is None:
            evaluation(
                rule["rule_id"],
                indicator_id,
                "insufficient_data",
                "同一地域・単位・基準で12か月前の同月値がありません。",
                len(series),
                latest.get("observation_period"),
            )
            continue
        rate = (
            (latest["value"] - baseline["value"]) / abs(baseline["value"]) * 100
            if baseline["value"]
            else None
        )
        direction = (
            "increase"
            if latest["value"] > baseline["value"]
            else "decrease"
            if latest["value"] < baseline["value"]
            else "unchanged"
        )
        level = (
            "WATCH" if rate is not None and abs(rate) >= rule["watch_threshold_percent"] else "INFO"
        )
        fresh = _age_status(latest, rule["maximum_age_days"], as_of)
        candidates.append(
            _make_signal(
                rule=rule,
                indicator_id=indicator_id,
                category=rule["category"],
                region=latest["region"],
                period_from=baseline["observation_period"],
                period_to=latest["observation_period"],
                observed=latest["value"],
                baseline=baseline["value"],
                unit=latest.get("unit"),
                references=[baseline["observation_id"], latest["observation_id"]],
                direction=direction,
                evidence_strength="low",
                freshness=fresh,
                comparability="comparable",
                level=level,
                title=f"CPI前年同月比: {indicator_id}",
                summary=f"同一系列のCPIが前年同月比 {rate:+.2f}% です。",
                evidence=[
                    f"{baseline['observation_period']}: {baseline['value']} {latest['unit']}",
                    f"{latest['observation_period']}: {latest['value']} {latest['unit']}",
                ],
                uncertainty="品目別価格指数の変化であり、家計支出額、消費量、所得負担率、生活水準の変化は測定していません。",
                caveats=[
                    rule["threshold_basis"],
                    "原指数の同月比較。基準年・品目定義の変更をまたぐ比較は行いません。",
                ],
                detected_at=detected_at,
            )
        )
        evaluation(
            rule["rule_id"],
            indicator_id,
            "evaluated",
            "同月12か月差を比較しました。",
            len(series),
            latest["observation_period"],
        )

    # METR: adjacent releases only inside a fully matching evaluation series.
    rule = _rule(rules, "metr-within-series-release-comparison")
    dedup: dict[tuple, dict] = {}
    for row in metr:
        if row.get("status") != "observed" or row.get("horizon_hours") is None:
            continue
        key = (
            row.get("model_alias"),
            row.get("benchmark_version"),
            row.get("success_probability"),
            row.get("tasks_version"),
            tuple(row.get("scaffolds") or []),
        )
        if key not in dedup or row.get("revision", 1) > dedup[key].get("revision", 1):
            dedup[key] = row
    groups: dict[tuple, list[dict]] = {}
    for row in dedup.values():
        groups.setdefault(
            (
                row.get("benchmark_version"),
                row.get("success_probability"),
                row.get("tasks_version"),
                tuple(row.get("scaffolds") or []),
            ),
            [],
        ).append(row)
    base_groups: dict[tuple, list[tuple[tuple, list[dict]]]] = {}
    for group_key, group in groups.items():
        base_groups.setdefault((group_key[0], group_key[1]), []).append((group_key, group))
    for (benchmark_version, probability), choices in sorted(
        base_groups.items(), key=lambda item: str(item[0])
    ):
        eligible = [
            (key, group) for key, group in choices if len(group) >= rule["minimum_observations"]
        ]
        selected = max(
            eligible or choices,
            key=lambda item: max((r.get("model_release_date") or "") for r in item[1]),
        )
        group_key, group = selected
        latest_group = sorted(
            group, key=lambda r: (r.get("model_release_date") or "", r.get("model_alias") or "")
        )
        _version, _probability, tasks_version, _scaffolds = group_key
        scaffold_key = hashlib.sha256("|".join(_scaffolds).encode()).hexdigest()[:8]
        evaluation_key = (
            f"metr_time_horizon:TH{benchmark_version}:p{int(probability * 100)}:{scaffold_key}"
        )
        if len(latest_group) < rule["minimum_observations"]:
            evaluation(
                rule["rule_id"],
                evaluation_key,
                "insufficient_data",
                "同一ベンチマーク版・成功確率・タスク版・scaffoldで比較可能な複数モデルがありません。",
                len(latest_group),
            )
            continue
        previous, latest = latest_group[-2:]
        a, b = previous["confidence_interval_hours"], latest["confidence_interval_hours"]
        overlap = max(a["low"], b["low"]) <= min(a["high"], b["high"])
        direction = (
            "increase"
            if latest["horizon_hours"] > previous["horizon_hours"]
            else "decrease"
            if latest["horizon_hours"] < previous["horizon_hours"]
            else "unchanged"
        )
        level = "INFO" if overlap else "WATCH"
        ref_ids = [previous["observation_id"], latest["observation_id"]]
        freshness = _age_status(latest, rule["maximum_age_days"], as_of, use_event_date=True)
        if freshness == "stale":
            level = "INFO"
        candidates.append(
            _make_signal(
                rule=rule,
                indicator_id="metr_time_horizon",
                category=rule["category"],
                region="GLOBAL",
                period_from=previous.get("model_release_date"),
                period_to=latest.get("model_release_date"),
                observed=latest["horizon_hours"],
                baseline=previous["horizon_hours"],
                unit="hours",
                references=ref_ids,
                direction=direction,
                evidence_strength="low",
                freshness=freshness,
                comparability="partially_comparable" if overlap else "comparable",
                level=level,
                title=(
                    f"METR TH{latest['benchmark_version']} "
                    f"p{int(latest['success_probability'] * 100)} release comparison"
                ),
                summary=(
                    "同一評価系列の隣接リリースでtime horizonが "
                    f"{latest['horizon_hours'] / previous['horizon_hours'] * 100 - 100:+.1f}% "
                    "変化しました。信頼区間は"
                    f"{'重なっています' if overlap else '重なっていません'}。"
                ),
                evidence=[
                    (
                        f"{previous['model_alias']} ({previous['model_release_date']}): "
                        f"{previous['horizon_hours']:.3g}h, CI {a['low']:.3g}–{a['high']:.3g}h"
                    ),
                    (
                        f"{latest['model_alias']} ({latest['model_release_date']}): "
                        f"{latest['horizon_hours']:.3g}h, CI {b['low']:.3g}–{b['high']:.3g}h"
                    ),
                    (
                        f"benchmark=TH{latest['benchmark_version']}; "
                        f"success probability={latest['success_probability']}; "
                        f"tasks={latest['tasks_version']}"
                    ),
                ],
                uncertainty="異なるモデル間の限定されたベンチマーク比較です。人間タスク所要時間を基準にした成功確率別能力であり、連続自律稼働時間ではありません。",
                caveats=[
                    "TH1.0/TH1.1/TH2は混合せず、モデル公開日と評価日・取得日を区別します。",
                    "モデル公開時点での能力差であり、労働代替や外挿を意味しません。",
                ],
                detected_at=detected_at,
            )
        )
        evaluation(
            rule["rule_id"],
            evaluation_key,
            "evaluated",
            "同じ評価系列内の直近2モデルを比較しました。",
            len(latest_group),
            latest.get("model_release_date"),
        )

    # IRENA LCOE: only internally consistent published endpoints.
    rule = _rule(rules, "irena-long-run-lcoe-change")
    for indicator_id in rule["indicator_ids"]:
        series = sorted(
            (
                r
                for r in current
                if r.get("indicator_id") == indicator_id
                and r.get("status") == "observed"
                and isinstance(r.get("value"), (int, float))
            ),
            key=lambda r: r.get("observation_period", ""),
        )
        if len(series) < rule["minimum_observations"]:
            evaluation(
                rule["rule_id"],
                indicator_id,
                "insufficient_data",
                "比較可能な複数の観測期間がありません。",
                len(series),
                series[-1].get("observation_period") if series else None,
            )
            continue
        first, latest = series[0], series[-1]
        same = all(first.get(k) == latest.get(k) for k in ("region", "unit", "source_id"))
        notes = (first.get("notes") or "") + " " + (latest.get("notes") or "")
        expected = all(term.lower() in notes.lower() for term in rule["required_notes_terms"])
        try:
            years = int(latest["observation_period"]) - int(first["observation_period"])
        except (ValueError, TypeError):
            years = 0
        if not same or not expected or years < rule["minimum_period_years"]:
            why = (
                "地域・単位・出典・集計条件が一致しません。"
                if not (same and expected)
                else "期間差が10年未満です。"
            )
            evaluation(
                rule["rule_id"],
                indicator_id,
                "not_comparable",
                why,
                len(series),
                latest.get("observation_period"),
            )
            continue
        change_percent = (
            (latest["value"] - first["value"]) / abs(first["value"]) * 100
            if first["value"]
            else None
        )
        direction = (
            "decrease"
            if latest["value"] < first["value"]
            else "increase"
            if latest["value"] > first["value"]
            else "unchanged"
        )
        level = (
            "WATCH"
            if change_percent is not None
            and abs(change_percent) >= rule["watch_threshold_absolute_percent"]
            else "INFO"
        )
        freshness = _age_status(latest, rule["maximum_age_days"], as_of)
        candidates.append(
            _make_signal(
                rule=rule,
                indicator_id=indicator_id,
                category=rule["category"],
                region=latest["region"],
                period_from=first["observation_period"],
                period_to=latest["observation_period"],
                observed=latest["value"],
                baseline=first["value"],
                unit=latest.get("unit"),
                references=[first["observation_id"], latest["observation_id"]],
                direction=direction,
                evidence_strength="low",
                freshness=freshness,
                comparability="comparable",
                level=level,
                title=f"長期LCOE変化: {indicator_id}",
                summary=f"比較可能な{years}年間で発電LCOEが {change_percent:+.1f}% 変化しました。",
                evidence=[
                    f"{first['observation_period']}: {first['value']} {first['unit']}",
                    f"{latest['observation_period']}: {latest['value']} {latest['unit']}",
                ],
                uncertainty="2時点の世界加重平均比較で、地域差、設備条件、稼働率、統合・送電費、家庭向け料金を示しません。",
                caveats=[rule["threshold_basis"]],
                detected_at=detected_at,
            )
        )
        evaluation(
            rule["rule_id"],
            indicator_id,
            "evaluated",
            "同一条件の10年以上離れた端点を比較しました。",
            len(series),
            latest.get("observation_period"),
        )

    # Published real-wage YoY rate: report the source's computed rate without claiming persistence.
    rule = _rule(rules, "reported-real-wage-yoy")
    series = sorted(
        (
            r
            for r in current
            if r.get("indicator_id") == "real_wage_yoy"
            and r.get("status") == "observed"
            and isinstance(r.get("value"), (int, float))
        ),
        key=lambda r: r.get("observation_period", ""),
    )
    if series:
        latest = series[-1]
        direction = (
            "increase"
            if latest["value"] > 0
            else "decrease"
            if latest["value"] < 0
            else "unchanged"
        )
        candidates.append(
            _make_signal(
                rule=rule,
                indicator_id="real_wage_yoy",
                category=rule["category"],
                region=latest["region"],
                period_from=None,
                period_to=latest["observation_period"],
                observed=latest["value"],
                baseline=None,
                unit=latest.get("unit"),
                references=[latest["observation_id"]],
                direction=direction,
                evidence_strength="low",
                freshness=_age_status(latest, rule["maximum_age_days"], as_of),
                comparability="partially_comparable",
                level="INFO",
                title="実質賃金の前年同月比（単月観測）",
                summary=f"公式統計の実質賃金前年同月比は {latest['value']:+.2f}% です。",
                evidence=[
                    f"{latest['observation_period']}: {latest['value']} {latest['unit']} "
                    f"({latest.get('statistical_release_status', 'release status unknown')})"
                ],
                uncertainty="一時点の公表済み前年同月比で、継続傾向、賃金分配全体、労働時間や家計可処分所得は示しません。",
                caveats=[rule["threshold_basis"]],
                detected_at=detected_at,
            )
        )
        evaluation(
            rule["rule_id"],
            "real_wage_yoy",
            "evaluated",
            "公表済みの前年同月比を単月値として表示しました。",
            len(series),
            latest.get("observation_period"),
        )
    else:
        evaluation(
            rule["rule_id"],
            "real_wage_yoy",
            "insufficient_data",
            "公表済みの実質賃金前年同月比がありません。",
        )

    # Provider price tables are manual snapshots. Compare only exact like-for-like entries.
    rule = _rule(rules, "same-model-inference-price-change")
    price_groups: dict[tuple, list[dict]] = {}
    for row in prices.get("records", []):
        key = (
            row.get("provider"),
            row.get("model_version"),
            row.get("currency"),
            row.get("pricing_tier"),
            row.get("context_window_tokens"),
        )
        price_groups.setdefault(key, []).append(row)
    price_fields = (
        "input_usd_per_million_tokens",
        "output_usd_per_million_tokens",
        "standard_cached_input_usd_per_million_tokens",
        "batch_input_usd_per_million_tokens",
        "batch_output_usd_per_million_tokens",
    )
    for key, rows in sorted(price_groups.items(), key=lambda item: str(item[0])):
        distinct = {row.get("checked_at"): row for row in rows if row.get("checked_at")}
        versions = sorted(distinct.items())
        provider, model, currency, tier, context = key
        if len(versions) < rule["minimum_observations"]:
            evaluation(
                rule["rule_id"],
                f"{provider}:{model}",
                "insufficient_data",
                "同一モデル・価格条件の過去価格がなく、変化率を算出できません。",
                len(versions),
                versions[-1][0] if versions else None,
            )
            continue
        old_date, old = versions[-2]
        new_date, new = versions[-1]
        comparable = old.get("conditions") == new.get("conditions")
        if not comparable:
            evaluation(
                rule["rule_id"],
                f"{provider}:{model}",
                "not_comparable",
                "モデル価格条件が一致しません。",
                len(versions),
                new_date,
            )
            continue
        for field in price_fields:
            before, after = old.get(field), new.get(field)
            if (
                not isinstance(before, (int, float))
                or not isinstance(after, (int, float))
                or before == after
            ):
                continue
            direction = "increase" if after > before else "decrease"
            candidates.append(
                _make_signal(
                    rule=rule,
                    indicator_id="ai_inference_token_price",
                    category=rule["category"],
                    region="GLOBAL",
                    period_from=old_date,
                    period_to=new_date,
                    observed=after,
                    baseline=before,
                    unit=f"{currency}/1M tokens",
                    references=[
                        f"price:{provider}:{model}:{old_date}:{field}",
                        f"price:{provider}:{model}:{new_date}:{field}",
                    ],
                    observation_ids=[],
                    event_references=[
                        f"provider-price:{provider}:{model}:{old_date}",
                        f"provider-price:{provider}:{model}:{new_date}",
                    ],
                    direction=direction,
                    evidence_strength="low",
                    freshness="fresh",
                    comparability="comparable",
                    level="INFO",
                    title=f"AI価格表変更: {provider} {model} {field}",
                    summary=(
                        f"同一モデル・価格条件で {field} が {after - before:+g} "
                        f"{currency}/1M tokens 変化しました。"
                    ),
                    evidence=[
                        old.get("source_url", ""),
                        new.get("source_url", ""),
                        f"price tier={tier}; context={context}",
                    ],
                    uncertainty="価格表のトークン単価であり、能力・品質・キャッシュ利用条件を調整したタスク完了費用ではありません。",
                    caveats=[rule["threshold_basis"]],
                    detected_at=detected_at,
                )
            )
        evaluation(
            rule["rule_id"],
            f"{provider}:{model}",
            "evaluated",
            "同一モデル・同一価格条件の履歴を比較しました。",
            len(versions),
            new_date,
        )

    # Preserve explicit revision and failed-collection events as data-quality-only signals.
    rule = _rule(rules, "observation-revision-detected")
    groups: dict[tuple[str, str, str], list[dict]] = {}
    for row in observations:
        if row.get("is_demo") is True:
            continue
        groups.setdefault(
            (row.get("indicator_id", ""), row.get("region", ""), row.get("observation_period", "")),
            [],
        ).append(row)
    for (indicator_id, region, period), rows in groups.items():
        ordered = sorted(rows, key=lambda r: (r.get("revision", 1), r.get("retrieved_at") or ""))
        observed_rows = [r for r in ordered if r.get("status") == "observed"]
        if len(observed_rows) < rule["minimum_observations"] or max(
            r.get("revision", 1) for r in observed_rows
        ) <= min(r.get("revision", 1) for r in observed_rows):
            continue
        previous, latest = observed_rows[0], observed_rows[-1]
        existing_signature = f"{indicator_id}:{region}:{period}"
        supersedes = None
        title = f"データrevision更新: {indicator_id}"
        candidates.append(
            _make_signal(
                rule=rule,
                indicator_id=indicator_id,
                category="data_quality",
                region=region,
                period_from=period,
                period_to=period,
                observed=latest.get("value"),
                baseline=previous.get("value"),
                unit=latest.get("unit"),
                references=[
                    previous.get("observation_id", existing_signature),
                    latest.get("observation_id", existing_signature),
                ],
                direction="revision",
                evidence_strength="high",
                freshness="fresh",
                comparability="comparable",
                level="INFO",
                title=title,
                summary=f"{period} の記録にrevision {latest.get('revision')} が追加されています。",
                evidence=[
                    f"revision {previous.get('revision')}: {previous.get('value')}",
                    f"revision {latest.get('revision')}: {latest.get('value')}",
                ],
                uncertainty="訂正の意味と影響は元の公式資料を確認してください。これは品質イベントで、社会変化ではありません。",
                caveats=["過去revisionは削除・上書きしていません。"],
                detected_at=detected_at,
                supersedes=supersedes,
            )
        )
    evaluation(
        rule["rule_id"], None, "evaluated", "同じ期間のrevision履歴を確認しました。", len(groups)
    )

    rule = _rule(rules, "collector-fetch-failure")
    for collector, outcome in sorted(collector_status.items()):
        if outcome.lower() not in {"failure", "failed", "failure()", "cancelled", "timed_out"}:
            continue
        candidates.append(
            _make_signal(
                rule=rule,
                indicator_id=f"collector:{collector}",
                category="data_quality",
                region="JPN"
                if "cpi" in collector.lower() or "labor" in collector.lower()
                else "GLOBAL",
                period_from=None,
                period_to=as_of.isoformat(),
                observed=None,
                baseline=None,
                references=[f"collector:{collector}:{as_of.isoformat()}"],
                direction="failure",
                evidence_strength="high",
                freshness="fresh",
                comparability="insufficient",
                level="INFO",
                observation_ids=[],
                event_references=[
                    f"workflow_run:{workflow_run_id}"
                    if workflow_run_id
                    else f"collector:{collector}:{as_of.isoformat()}"
                ],
                identity_event_references=[f"collector-failure:{collector}:{as_of.isoformat()}"],
                title=f"collector取得失敗: {collector}",
                summary="collectorが失敗しました。既存の観測履歴は保持されています。",
                evidence=[f"workflow collector outcome={outcome}"],
                uncertainty="取得失敗は上流データの不存在や社会変化を意味しません。",
                caveats=[
                    "原因をログで確認し、再実行前に既存データが保持されていることを確認してください。"
                ],
                detected_at=detected_at,
            )
        )
    evaluation(
        rule["rule_id"],
        None,
        "evaluated",
        "Collector outcomes were evaluated; run-specific outcomes are stored as signals.",
        0,
    )

    rule = _rule(rules, "manual-review-overdue")
    overdue = 0
    for item in manual_registry.get("indicators", []):
        due = item.get("next_check_due")
        if item.get("status") != "manual" or not due or due >= as_of.isoformat():
            continue
        overdue += 1
        candidates.append(
            _make_signal(
                rule=rule,
                indicator_id=item["indicator_id"],
                category="data_quality",
                region="JPN"
                if item["indicator_id"].startswith(("real_", "industrial_"))
                else "GLOBAL",
                period_from=due,
                period_to=as_of.isoformat(),
                observed=None,
                baseline=None,
                references=[f"manual-review:{item['indicator_id']}:{due}"],
                direction="overdue",
                evidence_strength="high",
                freshness="stale",
                comparability="insufficient",
                level="INFO",
                observation_ids=[],
                event_references=[f"manual-review:{item['indicator_id']}:{due}"],
                title=f"手動確認期限超過: {item['indicator_id']}",
                summary=f"確認期限 {due} を過ぎています。",
                evidence=[item.get("procedure", "手順未登録")],
                uncertainty="期限超過は、情報源に新しい値が公開されたことや観測値が変化したことを意味しません。",
                caveats=[item.get("source_url", "情報源URL未登録")],
                detected_at=detected_at,
            )
        )
    evaluation(
        rule["rule_id"],
        None,
        "evaluated",
        f"{overdue} manual review(s) are overdue as of {as_of.isoformat()}.",
        len(manual_registry.get("indicators", [])),
    )

    # Expose currently unsupported target groups rather than implying that no change occurred.
    for indicator_id, reason in [
        ("total_actual_work_hours", "前年同月比には同じ定義で13か月以上の月次値が必要です。"),
        ("overtime_work_hours", "前年同月比には同じ定義で13か月以上の月次値が必要です。"),
    ]:
        rule_id = "japan-monthly-work-hours-trend"
        count = sum(
            1
            for r in current
            if r.get("indicator_id") == indicator_id and r.get("status") == "observed"
        )
        evaluation(
            rule_id, indicator_id, "insufficient_data" if count < 13 else "evaluated", reason, count
        )
    for indicator_id, reason in [
        (
            "battery_storage_cost",
            "セル/pack/systemの費用境界と設備条件が未統一のため比較しません。",
        ),
        (
            "battery_system_installed_cost_4h",
            "4時間定置システム費用の比較可能な時系列は単一観測です。",
        ),
    ]:
        rule_id = "battery-cost-comparability"
        count = sum(
            1
            for r in current
            if r.get("indicator_id") == indicator_id and r.get("status") == "observed"
        )
        evaluation(
            rule_id,
            indicator_id,
            "not_comparable" if count > 1 else "insufficient_data",
            reason,
            count,
        )

    return candidates, sorted(
        evaluations, key=lambda x: (x["rule_id"], x.get("indicator_id") or "")
    )


def _validate(path: Path, schema_path: Path) -> dict:
    payload = _read_json(path)
    schema = _read_json(schema_path)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)
    return payload


def append_new_signals(history: dict, candidates: list[dict]) -> list[dict]:
    """Add unseen immutable signal records to in-memory history and return additions."""
    known = {item["signal_id"] for item in history["signals"]}
    new = [item for item in candidates if item["signal_id"] not in known]
    history["signals"].extend(new)
    return new


def run_detection(
    *,
    apply: bool,
    as_of: date | None = None,
    collector_status: dict[str, str] | None = None,
    workflow_run_id: str | None = None,
) -> dict:
    rules = _read_json(ROOT / "config/signal_rules.json")
    observations = [
        row for name in OBSERVATION_FILES for row in _read_json(ROOT / "data/observations" / name)
    ]
    metr = _read_json(ROOT / "data/observations/metr_time_horizons.json")
    _prices = _read_json(ROOT / "config/inference_prices.json")
    manual = _read_json(ROOT / "config/manual_update_registry.json")
    candidates, evaluations = detect_signals(
        observations=observations,
        metr=metr,
        prices=_prices,
        manual_registry=manual,
        rules_payload=rules,
        as_of=as_of,
        collector_status=collector_status,
        workflow_run_id=workflow_run_id,
    )
    history_path = ROOT / "data/signals/history.json"
    status_path = ROOT / "data/signals/rule-status.json"
    history = (
        _validate(history_path, HISTORY_SCHEMA)
        if history_path.exists()
        else {"schema_version": "1.0.0", "ruleset_version": rules["ruleset_version"], "signals": []}
    )
    signal_schema = _read_json(SIGNAL_SCHEMA)
    observation_ids = {
        row.get("observation_id") for row in observations if row.get("observation_id")
    }
    observation_ids.update(row.get("observation_id") for row in metr if row.get("observation_id"))
    history_ids = [item["signal_id"] for item in history["signals"]]
    if len(history_ids) != len(set(history_ids)):
        raise ValueError("signal history contains duplicate signal IDs")
    for signal in history["signals"]:
        Draft202012Validator(signal_schema, format_checker=FormatChecker()).validate(signal)
        missing_refs = set(signal["observation_ids"]) - observation_ids
        if missing_refs:
            raise ValueError(
                f"signal {signal['signal_id']} references missing observations: "
                f"{sorted(missing_refs)}"
            )
    for candidate in candidates:
        if candidate["rule_id"] != "observation-revision-detected":
            continue
        previous = next(
            (
                item
                for item in reversed(history["signals"])
                if item["rule_id"] == candidate["rule_id"]
                and item["indicator_id"] == candidate["indicator_id"]
                and item["comparison_period"] == candidate["comparison_period"]
            ),
            None,
        )
        if previous:
            candidate["record_relation"] = "correction"
            candidate["supersedes_signal_id"] = previous["signal_id"]
    new_signals = append_new_signals(history, candidates)
    report = {
        "mode": "apply" if apply else "dry_run",
        "ruleset_version": rules["ruleset_version"],
        "candidates": candidates,
        "new_signal_ids": [item["signal_id"] for item in new_signals],
        "new_signal_count": len(new_signals),
        "rule_evaluations": evaluations,
        "notification_counts": {
            level: sum(s["notification_level"] == level for s in new_signals)
            for level in ("INFO", "WATCH", "ALERT", "CRITICAL")
        },
    }
    if apply:
        history["ruleset_version"] = rules["ruleset_version"]
        for signal in new_signals:
            Draft202012Validator(signal_schema, format_checker=FormatChecker()).validate(signal)
            missing_refs = set(signal["observation_ids"]) - observation_ids
            if missing_refs:
                raise ValueError(
                    f"signal {signal['signal_id']} references missing observations: "
                    f"{sorted(missing_refs)}"
                )
        _write_json_atomic(history_path, history)
        status_payload = {
            "schema_version": "1.0.0",
            "ruleset_version": rules["ruleset_version"],
            "rule_evaluations": evaluations,
        }
        _write_json_atomic(status_path, status_payload)
        _validate(history_path, HISTORY_SCHEMA)
        _validate(status_path, STATUS_SCHEMA)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--dry-run", action="store_true", help="print proposed signals only; no file writes"
    )
    mode.add_argument(
        "--apply", action="store_true", help="append new signals and update current rule coverage"
    )
    parser.add_argument("--as-of", help="UTC date YYYY-MM-DD, useful for reproducible validation")
    parser.add_argument("--collector-status", action="append", default=[], metavar="NAME=OUTCOME")
    parser.add_argument("--workflow-run-id")
    args = parser.parse_args()
    statuses = dict(value.split("=", 1) for value in args.collector_status)
    report = run_detection(
        apply=args.apply,
        as_of=date.fromisoformat(args.as_of) if args.as_of else None,
        collector_status=statuses,
        workflow_run_id=args.workflow_run_id,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

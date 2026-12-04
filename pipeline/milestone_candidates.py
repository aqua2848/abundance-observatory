"""Collect short metadata candidates only; untrusted content is never executed."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import UTC, date, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

from pipeline.milestone_digest import build_digest

SOURCES = Path("config/milestone_sources.json")
QUEUE = Path("data/milestone_candidates/queue.json")
ISSUE_LIMIT = 10
SOURCE_ENTRY_LIMIT = 30
INITIAL_DISCOVERY_DAYS = 90
KEYWORDS = {
    "progress": (
        "breakthrough",
        "demonstrate",
        "launch",
        "deploy",
        "approved",
        "achieve",
        "成功",
        "導入",
        "実証",
    ),
    "stagnation": ("delay", "paused", "halt", "stalled", "延期", "停止", "停滞"),
    "failure": ("failed", "failure", "did not", "terminated", "失敗", "中止"),
    "retraction": ("retract", "withdraw", "correction", "撤回", "訂正"),
    "social_impact": ("layoff", "displacement", "harm", "safety incident", "失業", "被害", "事故"),
}
IMPORTANCE_RULES = {
    "high": (
        "independently replicated discovery", "independently verified discovery",
        "commercial operation begins", "enters commercial operation", "benefit enacted",
        "benefit takes effect", "wage increase", "working hours reduced", "cost reduced",
        "retracted", "withdrawn", "shutdown", "layoff", "失業", "撤回", "運転開始",
        "制度施行", "実質賃金", "労働時間短縮", "費用低下", "第三者検証",
    ),
    "medium": (
        "demonstration", "demonstrated", "trial result", "clinical result", "validated",
        "third-party", "production deployment", "commercial deployment", "robot deployed",
        "実証", "検証", "臨床結果", "商用導入", "量産導入",
    ),
    "low": (
        "proposal", "plan", "roadmap", "funding", "partnership", "予定", "計画",
        "提携", "資金調達",
    ),
}


def _importance(title: str) -> tuple[str, str]:
    """Rule-based triage from title only; never represents a verified assessment."""
    lower = title.casefold()
    for level in ("high", "medium", "low"):
        matches = [
            term
            for term in IMPORTANCE_RULES[level]
            if (
                term in lower
                if any(ord(char) > 127 for char in term)
                else re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", lower)
            )
        ]
        if matches:
            reason = f"規則ベース暫定分類: タイトルに{matches[0]!r}を検出。"
            return level, reason + "本文・実績の検証は未実施。"
    return "unknown", "判断材料不足。タイトルのみでは関連性・成熟度を判定できない。"


def _date_semantics(source: dict) -> str:
    return source.get("date_semantics") or {
        "github_releases": "release_published_date",
        "crossref": "formal_publication_date",
        "clinicaltrials": "registry_first_post_date",
        "pubmed": "bibliographic_publication_date",
        "rss": "feed_published_or_updated_date",
    }.get(source.get("kind"), "source_date_unclassified")


def request(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AbundanceObservatory/1.0 (metadata collector)",
            "Accept": "application/rss+xml, application/atom+xml, application/json, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}: {url}")
        body = response.read(1_000_001)
        if len(body) > 1_000_000:
            raise RuntimeError("source response exceeds 1 MB limit")
        return body


def _publication_date(value: str | None) -> tuple[str | None, date | None]:
    if not value:
        return None, None
    value = str(value).strip()
    try:
        published = parsedate_to_datetime(value).date()
        return published.isoformat(), published
    except (TypeError, ValueError, OverflowError):
        pass
    try:
        published = date.fromisoformat(value[:10])
        return published.isoformat(), published
    except ValueError:
        pass
    for pattern in ("%Y %b %d", "%Y %B %d", "%Y %b", "%Y %B", "%Y-%m", "%Y"):
        try:
            parsed = datetime.strptime(value, pattern)
            if pattern in ("%Y %b", "%Y %B", "%Y-%m"):
                return parsed.strftime("%Y-%m"), date(parsed.year, parsed.month, 1)
            if pattern == "%Y":
                return parsed.strftime("%Y"), date(parsed.year, 1, 1)
            published = parsed.date()
            return published.isoformat(), published
        except ValueError:
            continue
    return value, None


def _candidate(
    source: dict, title: str, url: str, published: str | None, fetched_at: str
) -> dict | None:
    title = re.sub(r"\s+", " ", title).strip()[:300]
    parsed = urllib.parse.urlparse(url)
    if not title or parsed.scheme != "https" or not parsed.netloc:
        return None
    allowed = source.get("allowed_hosts", [])
    if allowed and not any(
        parsed.hostname == host or parsed.hostname.endswith(f".{host}") for host in allowed
    ):
        return None
    canonical = urllib.parse.urlunparse(parsed._replace(fragment="", query=""))
    published, _parsed_date = _publication_date(published)
    key = canonical.lower()
    domain = source["domain"]
    lower = title.lower()
    polarity = [kind for kind, words in KEYWORDS.items() if any(word in lower for word in words)]
    importance, importance_reason = _importance(title)
    return {
        "candidate_id": hashlib.sha256(key.encode()).hexdigest()[:20],
        "title": title,
        "source_id": source["id"],
        "source_name": source["name"],
        "source_url": canonical,
        "published_at": published,
        "source_date": published,
        "source_date_type": _date_semantics(source),
        "event_date": None,
        "planned_date": None,
        "event_status": "unverified",
        "verified_outcome": False,
        "retrieved_at": fetched_at,
        "candidate_domains": [domain],
        "tentative_event_types": polarity or ["unclassified"],
        "tentative_importance": importance,
        "importance_reason": importance_reason,
        "relevance_note": (
            "暫定分類。技術・価格・制度の変化が、生活上の充足や労働依存に"
            "どう関係するかをレビューしてください。"
        ),
        "unverified_questions": [
            "一次資料の主張・測定方法は確認済みか",
            "独立検証または反証はあるか",
            "社会的な影響と対象集団は確認できるか",
        ],
        "duplicate_check": (
            "URL/DOI/hashで候補集合内を確認。既存Issue照合はdry-run入力がある場合のみ。"
        ),
        "review_status": "pending_review",
    }


def _recent(candidate: dict, fetched_at: str) -> bool:
    if not candidate.get("published_at"):
        return True
    try:
        _normalized, observed = _publication_date(candidate["published_at"])
        if observed is None:
            return True
        retrieved = datetime.fromisoformat(fetched_at.replace("Z", "+00:00")).date()
        return retrieved - timedelta(days=INITIAL_DISCOVERY_DAYS) <= observed <= retrieved
    except ValueError:
        return True


def _future_dated(candidate: dict, fetched_at: str) -> bool:
    _normalized, published = _publication_date(candidate.get("published_at"))
    if published is None:
        return False
    retrieved = datetime.fromisoformat(fetched_at.replace("Z", "+00:00")).date()
    return published > retrieved


def _stale_at_discovery(candidate: dict) -> bool:
    """Quarantine candidates already outside the lookback when first found."""
    _normalized, published = _publication_date(candidate.get("published_at"))
    retrieved_at = candidate.get("retrieved_at")
    if published is None or not retrieved_at:
        return False
    try:
        discovered = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00")).date()
    except ValueError:
        return False
    return published < discovered - timedelta(days=INITIAL_DISCOVERY_DAYS)


def _rss(source: dict, payload: bytes, fetched_at: str) -> list[dict]:
    if re.search(rb"<!\s*(DOCTYPE|ENTITY)", payload, re.I):
        raise ValueError("DTD/entity declarations are rejected")
    root = ET.fromstring(payload)
    entries = root.findall(".//item") or root.findall(".//{*}entry")
    result = []
    for entry in entries:
        title_node = entry.find("title")
        if title_node is None:
            title_node = entry.find("{*}title")
        if title_node is None:
            continue
        link_node = entry.find("link")
        if link_node is None:
            link_node = entry.find("{*}link")
        url = (link_node.text or "").strip() if link_node is not None else ""
        if link_node is not None and not url:
            url = link_node.attrib.get("href", "")
        date_node = entry.find("pubDate")
        if date_node is None:
            date_node = entry.find("{*}published")
        if date_node is None:
            date_node = entry.find("{*}updated")
        item = _candidate(
            source,
            "".join(title_node.itertext()),
            url,
            (date_node.text or "").strip() if date_node is not None else None,
            fetched_at,
        )
        if item:
            result.append(item)
    return sorted(result, key=lambda item: item.get("published_at") or "", reverse=True)[
        :SOURCE_ENTRY_LIMIT
    ]


def fetch_source(source: dict, fetcher=request, now: str | None = None) -> list[dict]:
    fetched_at = now or datetime.now(UTC).isoformat().replace("+00:00", "Z")
    data = json.loads(fetcher(source["url"])) if source["kind"] != "rss" else fetcher(source["url"])
    if source["kind"] == "rss":
        return [item for item in _rss(source, data, fetched_at) if _recent(item, fetched_at)]
    if source["kind"] == "github_releases":
        rows = data if isinstance(data, list) else []
        return [
            candidate
            for row in rows[:SOURCE_ENTRY_LIMIT]
            if (
                candidate := _candidate(
                    source,
                    row.get("name") or row.get("tag_name", ""),
                    row.get("html_url", ""),
                    row.get("published_at"),
                    fetched_at,
                )
            )
            and _recent(candidate, fetched_at)
        ]
    if source["kind"] == "crossref":
        rows = data.get("message", {}).get("items", [])
        result = []
        for row in rows[:SOURCE_ENTRY_LIMIT]:
            title = (row.get("title") or [""])[0]
            doi = row.get("DOI")
            url = f"https://doi.org/{doi}" if doi else row.get("URL", "")
            date_parts = row.get("published", {}).get("date-parts", [[None]])[0]
            published = (
                "-".join(str(v).zfill(2) if index else str(v) for index, v in enumerate(date_parts))
                if date_parts and date_parts[0]
                else None
            )
            item = _candidate(source, title, url, published, fetched_at)
            if item:
                item["doi"] = doi
                if doi:
                    item["candidate_id"] = hashlib.sha256(
                        f"doi:{doi.strip().lower()}".encode()
                    ).hexdigest()[:20]
                if _recent(item, fetched_at):
                    result.append(item)
        return result
    if source["kind"] == "pubmed":
        ids = data.get("esearchresult", {}).get("idlist", [])
        if not ids:
            return []
        summary_url = (
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?"
            + urllib.parse.urlencode(
                {"db": "pubmed", "id": ",".join(ids[:SOURCE_ENTRY_LIMIT]), "retmode": "json"}
            )
        )
        summary = json.loads(fetcher(summary_url))
        results = summary.get("result", {})
        candidates = []
        for uid in results.get("uids", [])[:SOURCE_ENTRY_LIMIT]:
            record = results.get(uid, {})
            item = _candidate(
                source,
                record.get("title", ""),
                f"https://pubmed.ncbi.nlm.nih.gov/{uid}/",
                record.get("pubdate"),
                fetched_at,
            )
            if item and _recent(item, fetched_at):
                item["pubmed_id"] = uid
                doi = next(
                    (
                        identifier.get("value")
                        for identifier in record.get("articleids", [])
                        if identifier.get("idtype") == "doi"
                    ),
                    None,
                )
                if doi:
                    item["doi"] = doi
                    item["candidate_id"] = hashlib.sha256(
                        f"doi:{doi.strip().lower()}".encode()
                    ).hexdigest()[:20]
                candidates.append(item)
        return candidates
    if source["kind"] == "clinicaltrials":
        rows = data.get("studies", [])
        result = []
        for row in rows[:SOURCE_ENTRY_LIMIT]:
            protocol = row.get("protocolSection", {})
            ident = protocol.get("identificationModule", {})
            dates = protocol.get("statusModule", {})
            nct = ident.get("nctId")
            url = ident.get("studyUrl") or (
                f"https://clinicaltrials.gov/study/{nct}" if nct else ""
            )
            item = _candidate(
                source,
                ident.get("briefTitle", ""),
                url,
                dates.get("studyFirstPostDate"),
                fetched_at,
            )
            if item:
                item["registry_status"] = dates.get("overallStatus")
                item["unverified_questions"].append("試験登録状態は有効性・承認・普及を意味しない")
                if _recent(item, fetched_at):
                    result.append(item)
        return result
    raise ValueError(f"unsupported source kind: {source['kind']}")


def merge_queue(existing: list[dict], discovered: list[dict]) -> tuple[list[dict], list[dict]]:
    def enrich(item: dict) -> dict:
        result = dict(item)
        importance, reason = _importance(str(result.get("title", "")))
        result.setdefault("tentative_importance", importance)
        result.setdefault("importance_reason", reason)
        result.setdefault("source_date", result.get("published_at"))
        result.setdefault("source_date_type", "legacy_published_at_semantics_unknown")
        result.setdefault("event_date", None)
        result.setdefault("planned_date", None)
        result.setdefault("event_status", "unverified")
        result.setdefault("verified_outcome", False)
        result.setdefault("review_status", "pending_review")
        result.setdefault("reviewed_at", None)
        result.setdefault("reviewed_by", None)
        result.setdefault("review_note", None)
        return result

    by_id = {item["candidate_id"]: enrich(item) for item in existing}
    for item in discovered:
        candidate_id = item["candidate_id"]
        if candidate_id not in by_id:
            by_id[candidate_id] = enrich(item)
            continue
        # Refresh feed metadata while preserving a human's per-candidate review state.
        previous = by_id[candidate_id]
        refreshed = enrich(item)
        for key in (
            "review_status", "reviewed_at", "reviewed_by", "review_note", "last_digest_at"
        ):
            if key in previous:
                refreshed[key] = previous[key]
        by_id[candidate_id] = refreshed
    pending = sorted(
        by_id.values(),
        key=lambda item: {"high": 0, "medium": 1, "low": 2, "unknown": 3}.get(
            item.get("tentative_importance"), 3
        ),
    )
    # Keep priority ordering while preserving newest-first ordering within a class.
    pending.sort(key=lambda item: item.get("published_at") or "", reverse=True)
    pending.sort(
        key=lambda item: {"high": 0, "medium": 1, "low": 2, "unknown": 3}.get(
            item.get("tentative_importance"), 3
        )
    )
    return pending, pending[:ISSUE_LIMIT]


def dry_run(queue: list[dict], issue_candidate_ids: set[str] | None = None) -> dict:
    issue_candidate_ids = issue_candidate_ids or set()
    pending = [item for item in queue if item["candidate_id"] not in issue_candidate_ids]
    priority_review = [
        {
            "candidate_id": item["candidate_id"],
            "title": item.get("title"),
            "source_name": item.get("source_name"),
            "primary_source_url": item.get("source_url"),
            "source_date": item.get("source_date", item.get("published_at")),
            "source_date_type": item.get("source_date_type", "unknown"),
            "event_date": item.get("event_date"),
            "planned_date": item.get("planned_date"),
            "event_status": item.get("event_status", "unverified"),
            "verified_outcome": item.get("verified_outcome", False),
            "candidate_domains": item.get("candidate_domains", []),
            "tentative_importance": item.get("tentative_importance", "unknown"),
            "importance_reason": item.get("importance_reason", "判断材料不足"),
            "relevance_note": item.get("relevance_note"),
            "reported_fact": "タイトルと情報源メタデータのみ確認。本文の事実関係・成果は未検証。",
            "unverified_questions": item.get("unverified_questions", []),
            "duplicate_check": item.get("duplicate_check"),
            "recommended_review_result": "pending_review",
            "recommendation_reason": (
                "一次資料の本文、成果の成熟度、独立検証、社会的影響を確認できていないため、"
                "現時点では採択・棄却を判断しない。"
            ),
        }
        for item in pending[:ISSUE_LIMIT]
    ]
    digest = build_digest(pending)
    return {
        "dry_run": True,
        "issue_limit": ISSUE_LIMIT,
        "pending_total": len(pending),
        "importance_counts": {
            level: sum(item.get("tentative_importance", "unknown") == level for item in pending)
            for level in ("high", "medium", "low", "unknown")
        },
        "already_in_issue_queue": len(queue) - len(pending),
        "issue_drafts": [
            {
                "title": f"[観測候補] {item['title']}",
                "candidate_id": item["candidate_id"],
                "labels": ["milestone-candidate", "pending-review"],
                "body": item,
            }
            for item in pending[:ISSUE_LIMIT]
        ],
        "retained_for_next_run": pending[ISSUE_LIMIT:],
        "priority_review": priority_review,
        "weekly_digest": digest,
    }


def _github_api(method: str, url: str, payload: dict | None = None) -> tuple[dict | list, dict]:
    import os

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required only for explicit issue creation")
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AbundanceObservatory/1.0",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read()), dict(response.headers.items())


def existing_issue_candidates(repo: str) -> set[str]:
    """Read candidate markers from all repository Issues; this is read-only."""
    base = f"https://api.github.com/repos/{repo}"
    issues, headers = _github_api("GET", f"{base}/issues?state=all&per_page=100&page=1")
    if not isinstance(issues, list):
        raise RuntimeError("GitHub issues listing returned unexpected data")
    page = 1
    while 'rel="next"' in headers.get("Link", "") and page < 100:
        page += 1
        issues_page, headers = _github_api(
            "GET", f"{base}/issues?state=all&per_page=100&page={page}"
        )
        if not isinstance(issues_page, list):
            raise RuntimeError("GitHub issues pagination returned unexpected data")
        issues.extend(issues_page)
    existing_ids = {
        match.group(1)
        for issue in issues
        if not issue.get("pull_request")
        for match in [re.search(r"<!-- ao-candidate:([0-9a-f]{20}) -->", issue.get("body") or "")]
        if match
    }
    return existing_ids


def create_issue_drafts(report: dict, repo: str) -> dict:
    """Explicitly publish drafts from a user-selected previous dry-run artifact."""
    base = f"https://api.github.com/repos/{repo}"
    existing_ids = existing_issue_candidates(repo)
    labels, _ = _github_api("GET", f"{base}/labels?per_page=100")
    existing_labels = {item["name"] for item in labels}
    for name, color, description in (
        ("milestone-candidate", "1d76db", "自動収集された未確認の観測候補"),
        ("pending-review", "f9d0c4", "人間の根拠確認待ち"),
    ):
        if name not in existing_labels:
            _github_api(
                "POST", f"{base}/labels", {"name": name, "color": color, "description": description}
            )
    created, skipped = [], []
    for draft in report["issue_drafts"][:ISSUE_LIMIT]:
        item = draft["body"]
        candidate_id = draft["candidate_id"]
        if candidate_id in existing_ids:
            skipped.append(candidate_id)
            continue
        safe_title = re.sub(r"[\r\n\x00-\x1f]+", " ", str(item["title"]))[:180]
        escaped_title = re.sub(r"([\\`*_{}\[\]()#+.!|>~-])", r"\\\1", safe_title)
        safe_url = urllib.parse.quote(str(item["source_url"]), safe=":/%?=&#+-._~")
        body = (
            f"<!-- ao-candidate:{candidate_id} -->\n"
            "## 自動収集候補（未確認・未承認）\n\n"
            f"**候補タイトル:** {escaped_title}\n\n"
            f"**情報源:** {item['source_name']} (`{item['source_id']}`)\n\n"
            f"**一次情報源候補:** <{safe_url}>\n\n"
            f"**公開日:** {item.get('published_at') or '不明'}\n\n"
            f"**日付の意味:** {item.get('source_date_type', '不明')}。"
            "イベント発生日・予定日は未確認。\n\n"
            f"**観測領域候補:** {', '.join(item['candidate_domains'])}\n\n"
            f"**暫定重要度:** {item.get('tentative_importance', 'unknown')} — "
            f"{item.get('importance_reason', '判断材料不足')}\n\n"
            f"**暫定イベント分類:** {', '.join(item['tentative_event_types'])}\n\n"
            f"**関連性:** {item['relevance_note']}\n\n"
            f"**未確認事項:**\n"
            + "\n".join(f"- {question}" for question in item["unverified_questions"])
            + f"\n\n**重複判定:** {item['duplicate_check']}\n\n**レビュー状態:** pending_review\n\n"
            "人間のレビューとSchema検証を経るまで正式なマイルストーンや実証済み事実として公開しないでください。"
        )
        created_issue, _ = _github_api(
            "POST",
            f"{base}/issues",
            {
                "title": f"[観測候補] {safe_title}",
                "body": body,
                "labels": ["milestone-candidate", "pending-review"],
            },
        )
        created.append(created_issue.get("html_url"))
        existing_ids.add(candidate_id)
    return {"created": created, "skipped_duplicates": skipped}


def collect(queue_path: Path = QUEUE, fetcher=request, repo: str | None = None) -> dict:
    sources = json.loads(SOURCES.read_text())["sources"]
    old = json.loads(queue_path.read_text()) if queue_path.exists() else []
    found: list[dict] = []
    errors = []
    source_results = []
    for source in sources:
        try:
            items = fetch_source(source, fetcher=fetcher)
            found.extend(items)
            source_results.append({"source_id": source["id"], "status": "ok", "count": len(items)})
        except Exception as error:
            detail = {"source_id": source["id"], "error": str(error)[:300]}
            errors.append(detail)
            source_results.append({"source_id": source["id"], "status": "error", "count": 0,
                                   "error": str(error)[:300]})
    fetched_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    eligible_old = [
        item
        for item in old
        if not _future_dated(item, fetched_at) and not _stale_at_discovery(item)
    ]
    eligible_found = [item for item in found if not _future_dated(item, fetched_at)]
    merged, _drafts = merge_queue(eligible_old, eligible_found)
    eligible_ids = {item["candidate_id"] for item in merged}
    future_by_id = {
        item["candidate_id"]: item
        for item in [*old, *found]
        if _future_dated(item, fetched_at) and item["candidate_id"] not in eligible_ids
    }
    stale_ids = eligible_ids | set(future_by_id)
    stale_by_id = {
        item["candidate_id"]: item
        for item in [*old, *found]
        if _stale_at_discovery(item) and item["candidate_id"] not in stale_ids
    }
    retained_queue = [*merged, *future_by_id.values(), *stale_by_id.values()]
    existing_ids = existing_issue_candidates(repo) if repo else set()
    report = {
        **dry_run(merged, existing_ids),
        "new_candidates": len(eligible_found),
        "future_dated_quarantine": len(future_by_id),
        "stale_at_discovery_quarantine": len(stale_by_id),
        "source_results": source_results,
        "retrieved_at": fetched_at,
        "source_errors": errors,
    }
    report["weekly_digest"] = build_digest(merged, fetched_at)
    included_ids = {row["candidate_id"] for row in report["weekly_digest"]["review_items"]}
    for row in retained_queue:
        if row["candidate_id"] in included_ids:
            row["last_digest_at"] = fetched_at
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text(json.dumps(retained_queue, ensure_ascii=False, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only create a local JSON report; never call the GitHub Issues API",
    )
    parser.add_argument(
        "--create-issues",
        action="store_true",
        help="Create up to ten candidate Issues; requires explicit workflow input",
    )
    parser.add_argument(
        "--create-issues-from",
        type=Path,
        help="Create only drafts from a previously reviewed dry-run report",
    )
    parser.add_argument("--output", type=Path, default=Path("/tmp/milestone-issue-dry-run.json"))
    parser.add_argument(
        "--queue",
        type=Path,
        default=QUEUE,
        help="Candidate state path; Actions should restore its prior artifact first",
    )
    args = parser.parse_args()
    if args.create_issues_from:
        report = json.loads(args.create_issues_from.read_text())
        if report.get("dry_run") is not True:
            parser.error("issue creation input must be a dry-run report")
        if not os.environ.get("GITHUB_REPOSITORY"):
            parser.error("issue creation requires GITHUB_REPOSITORY")
        report["issue_creation"] = create_issue_drafts(report, os.environ["GITHUB_REPOSITORY"])
    else:
        report = collect(
            queue_path=args.queue,
            repo=os.environ.get("GITHUB_REPOSITORY") if os.environ.get("GITHUB_TOKEN") else None
        )
    if args.create_issues and not args.create_issues_from:
        if not os.environ.get("GITHUB_REPOSITORY"):
            parser.error("--create-issues requires GITHUB_REPOSITORY")
        report["issue_creation"] = create_issue_drafts(report, os.environ["GITHUB_REPOSITORY"])
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "dry_run",
                    "issue_limit",
                    "pending_total",
                    "new_candidates",
                    "source_errors",
                    "importance_counts",
                )
            },
            ensure_ascii=False,
            indent=2,
        )
    )

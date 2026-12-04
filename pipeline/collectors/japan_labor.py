"""Download MHLW's public monthly workbook and preserve revisions append-only."""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from openpyxl import load_workbook

INDEX = "https://www.mhlw.go.jp/toukei/list/30-1a.html"
OUTPUT = Path("data/observations/japan_labor.json")
LICENSE = "厚生労働省の公共データ利用規約（PDL1.0）。出典・加工表示を付す。"


def get(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "AbundanceObservatory/1.0 (public statistics)"})
    with urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"MHLW returned HTTP {response.status}: {url}")
        body = response.read(5_000_001)
        if len(body) > 5_000_000:
            raise RuntimeError("MHLW workbook/page exceeds 5 MB limit")
        return body


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href = None
        self.items = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")

    def handle_data(self, data):
        if self.href:
            self.items.append((self.href, data.strip()))

    def handle_endtag(self, tag):
        if tag == "a":
            self.href = None


def latest_workbook(fetcher=get) -> tuple[bytes, str, str, str]:
    def decode(page: bytes) -> str:
        try:
            return page.decode("utf-8")
        except UnicodeDecodeError:
            return page.decode("cp932", errors="replace")

    index = decode(fetcher(INDEX))
    links = Links()
    links.feed(index)
    pattern = re.compile(r"/toukei/itiran/roudou/monthly/r(\d{2})/(\d{4})([pr])/\d{4}[pr]\.html")
    reports = []
    for href, _text in links.items:
        match = pattern.search(href)
        if match:
            era_year, yymm, result_type = match.groups()
            reports.append((int(era_year), int(yymm), result_type, urljoin(INDEX, href)))
    if not reports:
        raise RuntimeError("Could not identify a monthly MHLW report")
    # Prefer the most recently published monthly report; choose final when both exist.
    era, yymm, kind, report_url = max(reports, key=lambda row: (row[0], row[1], row[2] == "r"))
    page = decode(fetcher(report_url))
    page_links = Links()
    page_links.feed(page)
    workbook_url = next(
        (
            urljoin(report_url, href)
            for href, _ in page_links.items
            if re.search(r"xls/\d{4}[pr]\.xlsx$", href)
        ),
        None,
    )
    if not workbook_url:
        raise RuntimeError("Could not find the official XLSX in the MHLW report")
    published = re.search(r"(20\d{2})（令和\d+）年\s*(\d{1,2})月\s*(\d{1,2})日", page)
    published_at = (
        f"{published.group(1)}-{int(published.group(2)):02d}-{int(published.group(3)):02d}"
        if published
        else None
    )
    return fetcher(workbook_url), report_url, workbook_url, published_at or ""


def normalize(
    workbook_bytes: bytes, report_url: str, workbook_url: str, published_at: str, retrieved_at: str
) -> list[dict]:
    from io import BytesIO

    workbook = load_workbook(BytesIO(workbook_bytes), data_only=True, read_only=True)
    try:
        wage_sheet = workbook["賃金指数"]
        hour_sheet = workbook["時間"]
        year, month = None, None
        publication_status = "preliminary" if re.search(r"/\d{4}p/", report_url) else "final"
        wage_row = hour_row = None
        current_year = None
        wage_section = None
        for row in wage_sheet.iter_rows(values_only=True):
            label = str(row[0] or "")
            compact_label = re.sub(r"\s+", "", label)
            if "現金給与総額" in compact_label:
                wage_section = "total"
            elif "きまって支給する給与" in compact_label:
                wage_section = "regular"
            elif "所定内給与" in compact_label:
                wage_section = "scheduled"
            year_match = re.search(r"(20\d{2})年", label)
            if year_match:
                current_year = int(year_match.group(1))
            month_match = re.search(r"(\d{1,2})月", label)
            if month_match and current_year and wage_section == "total":
                year, month = current_year, int(month_match.group(1))
                wage_row = row
        for row in hour_sheet.iter_rows(values_only=True):
            label = str(row[0] or "")
            if "調査産業計" in label or "調 査 産 業 計" in label:
                hour_row = row
                break
        if year is None or month is None or wage_row is None or hour_row is None:
            raise ValueError("MHLW workbook did not contain expected nationwide rows")
        # MHLW's table is 5+ employee establishments, all employment forms, all industries.
        # The wage table reports a nominal wage index and real year-over-year change,
        # not a directly published real-wage index; do not derive one here.
        values = [
            ("real_wage_yoy", wage_row[4], "%", "実質賃金（現金給与総額）の前年同月比"),
            ("total_actual_work_hours", hour_row[2], "hours/month", "総実労働時間"),
            ("scheduled_work_hours", hour_row[4], "hours/month", "所定内労働時間"),
            ("overtime_work_hours", hour_row[6], "hours/month", "所定外労働時間"),
        ]
        period = f"{year:04d}-{month:02d}"
        status_suffix = "速報" if publication_status == "preliminary" else "確報"
        output = []
        for indicator, value, unit, definition in values:
            if not isinstance(value, (int, float)):
                raise ValueError(f"MHLW value missing or invalid: {indicator}")
            output.append(
                {
                    "observation_id": f"{indicator}:JPN:{period}:{publication_status}",
                    "indicator_id": indicator,
                    "region": "JPN",
                    "observation_period": period,
                    "value": float(value),
                    "unit": unit,
                    "published_at": published_at or None,
                    "retrieved_at": retrieved_at,
                    "source_id": "mhlw_monthly_labor",
                    "source_url": workbook_url,
                    "source_organization": "厚生労働省 毎月勤労統計調査 全国調査",
                    "source_license": LICENSE,
                    "source_last_updated": published_at or None,
                    "status": "observed",
                    "verification_status": "primary",
                    "is_demo": False,
                    "revision": 1,
                    "statistical_release_status": publication_status,
                    "notes": (
                        f"{definition}。{period}の{status_suffix}値。"
                        "事業所規模5人以上、調査産業計、就業形態計。"
                        "実質賃金指数そのものとは別の前年同月比。"
                        "公開XLSXから加工して再配布。速報/確報を区別し、"
                        "改定は旧値を保持した別recordとして記録。"
                    ),
                }
            )
        return output
    finally:
        workbook.close()


def collect(output: Path = OUTPUT, fetcher=get, now: datetime | None = None) -> int:
    old = json.loads(output.read_text()) if output.exists() else []
    retrieved = (now or datetime.now(UTC)).isoformat().replace("+00:00", "Z")
    payload, report, workbook_url, published = latest_workbook(fetcher)
    incoming = normalize(payload, report, workbook_url, published, retrieved)
    by_identity = {
        (
            x["indicator_id"],
            x["region"],
            x["observation_period"],
            x.get("statistical_release_status"),
        ): x
        for x in old
    }
    finalized = []
    for item in incoming:
        key = (
            item["indicator_id"],
            item["region"],
            item["observation_period"],
            item["statistical_release_status"],
        )
        prior = by_identity.get(key)
        if prior:
            if prior["value"] == item["value"] and prior["source_url"] == item["source_url"]:
                finalized.append(prior)
            else:
                item["revision"] = prior["revision"] + 1
                item["observation_id"] += f":r{item['revision']}"
                finalized.append(item)
        else:
            finalized.append(item)
    incoming = finalized
    records = [
        x for x in old if x["observation_id"] not in {i["observation_id"] for i in incoming}
    ] + incoming
    serialized = json.dumps(records, ensure_ascii=False, indent=2) + "\n"
    if output.exists() and output.read_text() == serialized:
        return 0
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=output.parent, delete=False
    ) as stream:
        stream.write(serialized)
        temporary = stream.name
    os.replace(temporary, output)
    return len(incoming)


if __name__ == "__main__":
    print(f"Validated and saved {collect()} MHLW observations")

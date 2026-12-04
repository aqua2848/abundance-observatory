"""Collect latest national CPI categories from the Statistics Bureau's official CSV."""

from __future__ import annotations

import csv
import io
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

from pydantic import ValidationError

from pipeline.collectors.world_bank import merge_history, write_atomically
from pipeline.models import Observation

CSV_URL = "https://www.stat.go.jp/data/cpi/2025/csv/zmi2025aa.csv"
OUTPUT = Path("data/observations/japan_cost_of_living.json")
LICENSE = "総務省統計局の公開統計。PDL1.0。引用時に出典を表示。"
# The official monthly time-series CSV is a wide item-by-column table.  These
# stable official group codes identify the five series independently of labels.
CATEGORIES = {
    "0002": ("cpi_food", "食料"),
    "0045": ("cpi_housing", "住居"),
    "0054": ("cpi_utilities", "光熱・水道"),
    "0107": ("cpi_health", "保健医療"),
    "0111": ("cpi_transport_communications", "交通・通信"),
}


def get(url: str = CSV_URL) -> bytes:
    req = Request(url, headers={"User-Agent": "AbundanceObservatory/1.0 (public statistics)"})
    with urlopen(req, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"Statistics Bureau returned HTTP {response.status}")
        payload = response.read(2_000_001)
    if len(payload) > 2_000_000:
        raise RuntimeError("Statistics Bureau CPI CSV exceeds 2 MB limit")
    return payload


def _period(value: str) -> str | None:
    text = value.strip()
    if len(text) != 6 or not text.isascii() or not text.isdigit():
        return None
    year, month = int(text[:4]), int(text[4:])
    return f"{year:04d}-{month:02d}" if year >= 2025 and 1 <= month <= 12 else None


def normalize(payload: bytes, retrieved_at: str | None = None) -> list[Observation]:
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = payload.decode("cp932")
    rows = list(csv.reader(io.StringIO(text)))
    if len(rows) < 7 or not rows[0] or rows[0][0].strip() != "類・品目":
        raise ValueError("CPI CSV does not match official 2025-base monthly table header")
    if len(rows[2]) < 2 or rows[2][0].strip() != "類・品目符号(Group/Item code)":
        raise ValueError("CPI CSV is missing the official Group/Item code row")

    item_codes = rows[2]
    columns: dict[str, int] = {}
    for code in CATEGORIES:
        matches = [index for index, value in enumerate(item_codes) if value.strip() == code]
        if len(matches) != 1:
            raise ValueError(
                f"CPI CSV must contain one official group code {code}; found {len(matches)}"
            )
        columns[code] = matches[0]

    found: dict[str, dict[str, float]] = {indicator: {} for indicator, _ in CATEGORIES.values()}
    for row in rows[6:]:
        if not row:
            continue
        period = _period(row[0])
        if not period:
            continue
        for code, (indicator_id, _) in CATEGORIES.items():
            column = columns[code]
            if column >= len(row):
                raise ValueError(f"CPI row {period} is shorter than required group code {code}")
            value_text = row[column].strip().replace(",", "")
            if not value_text:
                continue
            try:
                value = float(value_text)
            except ValueError as error:
                raise ValueError(
                    f"invalid CPI value for {indicator_id}/{period}: {value_text}"
                ) from error
            if not 0 < value < 1000:
                raise ValueError(f"implausible CPI index for {indicator_id}/{period}: {value}")
            found[indicator_id][period] = value
    expected = {indicator for indicator, _ in CATEGORIES.values()}
    missing = sorted(indicator for indicator in expected if not found.get(indicator))
    if missing:
        raise ValueError(f"CPI CSV missing required 10-major-group rows: {missing}")

    now = retrieved_at or datetime.now(UTC).isoformat().replace("+00:00", "Z")
    return [
        Observation(
            observation_id=f"{indicator_id}:JPN:{period}:r1",
            indicator_id=indicator_id,
            region="JPN",
            observation_period=period,
            value=value,
            unit="index (2025=100)",
            published_at=None,
            retrieved_at=now,
            source_id="statistics_bureau_cpi",
            source_url=CSV_URL,
            source_organization="総務省統計局「2025年基準 消費者物価指数」",
            source_license=LICENSE,
            source_last_updated=None,
            status="observed",
            verification_status="primary",
            is_demo=False,
            revision=1,
            notes=(
                f"{next(label for key, label in CATEGORIES.values() if key == indicator_id)} CPI。"
                "全国・原指数・2025年基準。CSVに公表日が含まれないため、取得日と分離して未記録。"
                "CPIは価格指数で、家計支出額・利用量・所得負担率・生活水準を直接示さない。"
                "旧基準系列とは接続せず、基準変更後の別系列として扱う。"
            ),
        )
        for indicator_id, periods in found.items()
        for period, value in sorted(periods.items())
    ]


def collect(output: Path = OUTPUT, fetcher=get, retrieved_at: str | None = None) -> int:
    original = json.loads(output.read_text(encoding="utf-8")) if output.exists() else []
    existing = [Observation.model_validate(item) for item in original]
    incoming = normalize(fetcher(CSV_URL), retrieved_at)
    merged = merge_history(existing, incoming)
    if merged == existing:
        return 0
    write_atomically(output, merged)
    return len(merged) - len(existing)


def main() -> int:
    try:
        count = collect()
    except (OSError, ValueError, json.JSONDecodeError, ValidationError, RuntimeError) as error:
        print(f"CPI collection failed; existing data was preserved: {error}", file=sys.stderr)
        return 1
    print(f"Validated CPI latest period; appended {count} new revision(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

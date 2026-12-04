"""Collect latest national CPI categories from the Statistics Bureau's official CSV."""

from __future__ import annotations

import csv
import io
import json
import re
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
CATEGORIES = {
    "食料": ("cpi_food", "食料"),
    "住居": ("cpi_housing", "住居"),
    "光熱・水道": ("cpi_utilities", "光熱・水道"),
    "保健医療": ("cpi_health", "保健医療"),
    "交通・通信": ("cpi_transport_communications", "交通・通信"),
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
    match = re.search(r"(20\d{2})\s*(?:年|[-/])\s*(\d{1,2})\s*月?", text)
    if not match:
        match = re.fullmatch(r"(20\d{2})[-/](\d{1,2})", text)
    if not match:
        return None
    year, month = int(match.group(1)), int(match.group(2))
    return f"{year:04d}-{month:02d}" if 1 <= month <= 12 else None


def normalize(payload: bytes, retrieved_at: str | None = None) -> list[Observation]:
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = payload.decode("cp932")
    rows = list(csv.reader(io.StringIO(text)))
    header_index = max(
        (index for index, row in enumerate(rows)
         if sum(_period(cell) is not None for cell in row) >= 3),
        key=lambda index: sum(_period(cell) is not None for cell in rows[index]),
        default=-1,
    )
    if header_index < 0:
        raise ValueError("CPI CSV has no recognizable monthly-period header")
    header = rows[header_index]
    period_columns = [(index, _period(cell)) for index, cell in enumerate(header)]
    period_columns = [(index, period) for index, period in period_columns if period]
    found: dict[str, dict[str, float]] = {}
    for row in rows[header_index + 1:]:
        labels = {re.sub(r"\s+", "", cell) for cell in row[:4]}
        for label, (indicator_id, _) in CATEGORIES.items():
            if label not in labels:
                continue
            values = found.setdefault(indicator_id, {})
            for column, period in period_columns:
                if column >= len(row) or period is None:
                    continue
                value_text = row[column].strip().replace(",", "")
                try:
                    value = float(value_text)
                except ValueError:
                    continue
                if not 0 < value < 1000:
                    raise ValueError(f"implausible CPI index for {indicator_id}/{period}: {value}")
                values[period] = value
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

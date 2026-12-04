"""Collect selected World Development Indicators without rewriting history."""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import tempfile
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from pydantic import ValidationError

from pipeline.models import Observation, ObservationStatus, VerificationStatus

API_BASE = "https://api.worldbank.org/v2"
REGIONS = {"JPN": "JP", "USA": "US", "WLD": "WLD"}
SOURCE_LICENSE = "CC BY 4.0 with World Bank dataset additional terms"


class CollectionError(RuntimeError):
    """Raised when a complete, valid collection cannot be produced."""


def request_json(url: str, attempts: int = 3) -> list[Any]:
    """Fetch one API response, retrying transient network and server failures."""
    for attempt in range(attempts):
        started = time.monotonic()
        try:
            request = Request(
                url,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "AbundanceObservatory/0.2.0 (data collection)",
                },
            )
            with urlopen(request, timeout=30) as response:
                body = response.read()
                payload = json.loads(body)
                print(
                    "WDI request ok "
                    f"status={response.status} bytes={len(body)} "
                    f"redirected={response.geturl() != url} final_url={response.geturl()} "
                    f"elapsed_s={time.monotonic() - started:.2f} url={url}",
                    flush=True,
                )
            if not isinstance(payload, list) or len(payload) != 2:
                raise CollectionError(f"Unexpected World Bank API response: {url}")
            return payload
        except (OSError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            elapsed = time.monotonic() - started
            reason = getattr(exc, "reason", exc)
            phase = (
                "read_timeout"
                if isinstance(reason, TimeoutError) and "read operation timed out" in str(reason)
                else "socket_timeout_phase_unknown"
                if isinstance(reason, TimeoutError)
                else type(reason).__name__
            )
            print(
                f"WDI request error attempt={attempt + 1}/{attempts} phase={phase} "
                f"elapsed_s={elapsed:.2f} error={reason!r} url={url}",
                file=sys.stderr,
                flush=True,
            )
            if attempt + 1 == attempts:
                raise CollectionError(f"World Bank request failed: {url}: {exc}") from exc
            # Back off only for observed transient failures; keep retries bounded.
            delay = min(8.0, 2**attempt) + random.uniform(0.0, 0.5)
            print(f"WDI retry delay_s={delay:.2f}", flush=True)
            time.sleep(delay)
    raise AssertionError("unreachable")


def _api_url(path: str) -> str:
    return f"{API_BASE}/{path}?format=json"


def _metadata(code: str) -> dict[str, Any]:
    payload = request_json(_api_url(f"indicator/{quote(code, safe='.')}") + "&per_page=100")
    if not isinstance(payload[1], list) or not payload[1]:
        raise CollectionError(f"Indicator metadata missing for {code}")
    return payload[1][0]


def _values(code: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    region_codes = ";".join(REGIONS)
    path = f"country/{quote(region_codes, safe=';')}/indicator/{quote(code, safe='.') }"
    payload = request_json(_api_url(path) + "&per_page=1000")
    header, rows = payload
    if not isinstance(header, dict) or not isinstance(rows, list):
        raise CollectionError(f"Unexpected data payload for {code}")
    if header.get("pages", 0) > 1:
        raise CollectionError(f"Response is paginated; refusing partial collection for {code}")
    return header, rows


def fetch_observations(
    config_path: Path, source_id_filter: str | None = "world_bank_wdi"
) -> list[Observation]:
    """Fetch the latest non-null value per configured indicator and region."""
    config = json.loads(config_path.read_text(encoding="utf-8"))
    indicators = config.get("indicators")
    if isinstance(indicators, list) and source_id_filter:
        indicators = [item for item in indicators if item.get("source_id") == source_id_filter]
    if not isinstance(indicators, list) or not indicators:
        raise CollectionError("Indicator catalog is empty")

    retrieved_at = datetime.now(UTC)
    print(
        f"WDI collection start indicators={len(indicators)} "
        f"regions={len(REGIONS)} logical_requests={2 * len(indicators)} "
        "execution=sequential timeout_s=30",
        flush=True,
    )
    output: list[Observation] = []
    for indicator in indicators:
        code = indicator["source_indicator_id"]
        metadata = _metadata(code)
        if metadata.get("source", {}).get("value") != "World Development Indicators":
            raise CollectionError(f"{code} is not served from World Development Indicators")
        header, rows = _values(code)
        source_last_updated = header.get("lastupdated")
        last_updated_date = date.fromisoformat(source_last_updated) if source_last_updated else None
        source_org = metadata.get("sourceOrganization") or "World Development Indicators"
        configured_regions = indicator.get("regions", list(REGIONS))
        output_regions = indicator.get("output_regions", {})
        for iso3 in configured_regions:
            if iso3 not in REGIONS:
                raise CollectionError(f"Unsupported configured region {iso3!r} for {code}")
            region = output_regions.get(iso3, REGIONS[iso3])
            candidates = [
                row for row in rows
                if row.get("countryiso3code") == iso3 and row.get("value") is not None
            ]
            if not candidates:
                continue
            row = max(candidates, key=lambda item: int(item["date"]))
            value = row["value"]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise CollectionError(f"Non-numeric value for {code}/{iso3}/{row.get('date')}")
            period = str(row.get("date", ""))
            if not period.isdigit():
                raise CollectionError(
                    f"Unexpected observation period for {code}/{iso3}: {period!r}"
                )
            key = f"{indicator['id']}:{region}:{period}:r1"
            source_url = _api_url(
                f"country/{iso3}/indicator/{quote(code, safe='.') }"
            )
            output.append(
                Observation(
                    observation_id=key,
                    indicator_id=indicator["id"],
                    region=region,
                    observation_period=period,
                    value=float(value),
                    unit=indicator["unit"],
                    published_at=None,
                    retrieved_at=retrieved_at,
                    source_id=indicator["source_id"],
                    source_url=source_url,
                    source_organization=source_org,
                    source_license=indicator.get("source_license", SOURCE_LICENSE),
                    source_last_updated=last_updated_date,
                    status=ObservationStatus.OBSERVED,
                    verification_status=VerificationStatus.REPORTED,
                    is_demo=False,
                    revision=1,
                    notes=(
                        "World Bank WDI reported observation. Attribution: The World Bank: "
                        f"World Development Indicators: {source_org}. Retrieved via the "
                        "Indicators API; displayed without score normalization."
                    ),
                )
            )
    if not output:
        raise CollectionError("No non-missing observations returned; existing data was not changed")
    return output


def _key(record: Observation) -> tuple[str, str, str]:
    return record.indicator_id, record.region, record.observation_period


def merge_history(existing: list[Observation], fetched: list[Observation]) -> list[Observation]:
    """Append changed observations as revisions; never remove old records."""
    history = list(existing)
    for observation in fetched:
        matches = [record for record in history if _key(record) == _key(observation)]
        if not matches:
            history.append(observation)
            continue
        latest = max(matches, key=lambda record: record.revision)
        if (
            latest.value == observation.value
            and latest.source_organization == observation.source_organization
            and latest.source_last_updated == observation.source_last_updated
        ):
            continue
        revision = latest.revision + 1
        observation = observation.model_copy(
            update={
                "revision": revision,
                "observation_id": f"{observation.indicator_id}:{observation.region}:"
                f"{observation.observation_period}:r{revision}",
            }
        )
        history.append(observation)
    return history


def write_atomically(path: Path, observations: list[Observation]) -> None:
    """Validate the full candidate history then atomically replace the data file."""
    payload = [record.model_dump(mode="json") for record in observations]
    for record in payload:
        Observation.model_validate(record)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as temp_file:
            temp_path = Path(temp_file.name)
            json.dump(payload, temp_file, ensure_ascii=False, indent=2)
            temp_file.write("\n")
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()


def collect(
    output_path: Path,
    config_path: Path,
    source_id_filter: str | None = "world_bank_wdi",
) -> tuple[int, int]:
    """Fetch, validate, merge and atomically commit the complete observation set."""
    fetched = fetch_observations(config_path, source_id_filter)
    existing_payload = (
        json.loads(output_path.read_text(encoding="utf-8")) if output_path.exists() else []
    )
    if not isinstance(existing_payload, list):
        raise CollectionError(f"Existing observation history is not a list: {output_path}")
    existing = [Observation.model_validate(item) for item in existing_payload]
    merged = merge_history(existing, fetched)
    write_atomically(output_path, merged)
    return len(fetched), len(merged) - len(existing)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/observations/world_bank.json"))
    parser.add_argument("--config", type=Path, default=Path("config/indicators.json"))
    parser.add_argument(
        "--source-id", default="world_bank_wdi",
        help="Collect only this source_id from the indicator catalog",
    )
    args = parser.parse_args()
    try:
        fetched_count, appended_count = collect(args.output, args.config, args.source_id)
    except (OSError, json.JSONDecodeError, ValidationError, CollectionError, KeyError) as exc:
        print(f"Collection failed; existing data was preserved: {exc}", file=sys.stderr)
        return 1
    print(
        f"Fetched {fetched_count} latest observations; "
        f"appended {appended_count} new revision(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

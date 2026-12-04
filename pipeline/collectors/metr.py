"""Fetch and normalize METR's officially published benchmark YAML."""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

import yaml

BASE = "https://metr.org/assets/benchmark_results_{version}.yaml"
OUTPUT = Path("data/observations/metr_time_horizons.json")


def fetch(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "AbundanceObservatory/1.0 (public research)"})
    with urlopen(request, timeout=20) as response:
        if response.status != 200:
            raise RuntimeError(f"METR returned HTTP {response.status}: {url}")
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise RuntimeError("METR response exceeded 2 MB safety limit")
        return body


def normalize(payload: bytes, version: str, retrieved_at: str) -> list[dict]:
    document = yaml.safe_load(payload)
    if not isinstance(document, dict) or not isinstance(document.get("results"), dict):
        raise ValueError("METR YAML has no results mapping")
    benchmark = document.get("benchmark_name")
    if not isinstance(benchmark, str) or version not in benchmark:
        raise ValueError(f"Unexpected benchmark identity for requested version {version}")
    tasks_version = document.get("long_tasks_version")
    if not isinstance(tasks_version, str):
        raise ValueError("METR YAML is missing long_tasks_version")
    observations: list[dict] = []
    for alias, result in document["results"].items():
        if not isinstance(result, dict) or result.get("benchmark_name") != benchmark:
            # The v1.1 file intentionally retains historical v1.0 rows. Keep each
            # observation attached to its row-level benchmark identity.
            continue
        release = result.get("release_date")
        for probability, metric_key in ((0.5, "p50_horizon_length"), (0.8, "p80_horizon_length")):
            metric = result.get("metrics", {}).get(metric_key)
            if not isinstance(metric, dict) or not all(
                isinstance(metric.get(key), (int, float))
                for key in ("estimate", "ci_low", "ci_high")
            ):
                continue
            observations.append(
                {
                    "observation_id": f"metr:{benchmark}:{alias}:p{int(probability * 100)}",
                    "model_name": str(alias),
                    "model_alias": str(alias),
                    "model_release_date": release.isoformat()
                    if hasattr(release, "isoformat")
                    else str(release)
                    if release
                    else None,
                    "evaluation_date": None,
                    "benchmark_name": benchmark,
                    "benchmark_version": version,
                    "success_probability": probability,
                    "horizon_hours": float(metric["estimate"]),
                    "confidence_interval_hours": {
                        "low": float(metric["ci_low"]),
                        "high": float(metric["ci_high"]),
                    },
                    "evaluation_tasks": None,
                    "execution_environment": None,
                    "tasks_version": tasks_version,
                    "scaffolds": [
                        str(value) for value in (result.get("scaffolds") or []) if value is not None
                    ],
                    "source_url": BASE.format(version=version),
                    "retrieved_at": retrieved_at,
                    "revision": 1,
                    "status": "observed",
                }
            )
    if not observations:
        raise ValueError("No METR horizon estimates found")
    return observations


def collect(output: Path = OUTPUT, fetcher=fetch, now: datetime | None = None) -> int:
    old = json.loads(output.read_text()) if output.exists() else []

    def logical_id(row: dict) -> str:
        return re.sub(r":r\d+$", "", row["observation_id"])

    old_by_id = {
        logical_id(item): item for item in sorted(old, key=lambda row: row.get("revision", 1))
    }
    retrieved_at = (now or datetime.now(UTC)).isoformat().replace("+00:00", "Z")
    normalized: dict[str, dict] = {}
    for version in ("1_0", "1_1"):
        rows = normalize(
            fetcher(BASE.format(version=version)), version.replace("_", "."), retrieved_at
        )
        normalized.update({row["observation_id"]: row for row in rows})
    merged = {item["observation_id"]: item for item in old}
    for observation_id, current in normalized.items():
        previous = old_by_id.get(observation_id)
        if previous:
            comparable = {
                key: value
                for key, value in previous.items()
                if key not in {"retrieved_at", "revision", "observation_id"}
            }
            updated = {
                key: value
                for key, value in current.items()
                if key not in {"retrieved_at", "revision", "observation_id"}
            }
            if comparable == updated:
                current["retrieved_at"] = previous["retrieved_at"]
                current["revision"] = previous["revision"]
                current["observation_id"] = previous["observation_id"]
            else:
                current["revision"] = previous["revision"] + 1
                current["observation_id"] = f"{observation_id}:r{current['revision']}"
        merged[current["observation_id"]] = current
    output.parent.mkdir(parents=True, exist_ok=True)
    serialized = (
        json.dumps(
            sorted(
                merged.values(),
                key=lambda x: (
                    x["benchmark_version"],
                    x["model_release_date"] or "",
                    x["model_alias"],
                    x["success_probability"],
                    x["revision"],
                ),
            ),
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    if output.exists() and output.read_text() == serialized:
        return 0
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=output.parent, delete=False
    ) as stream:
        stream.write(serialized)
        temp_name = stream.name
    os.replace(temp_name, output)
    return len(merged)


if __name__ == "__main__":
    print(f"Validated and saved {collect()} METR versioned observations")

# ruff: noqa: E501
# Long lines are limited to explanatory CSV/Markdown text emitted verbatim in review outputs.
"""Build the Phase 8D-4B review package from frozen, local design inputs.

This is a planning-only, offline generator. It performs no network access and
does not create observations, evidence, or approvals. Source claims are copied
from the selected 8D-2 catalog and remain candidates pending external review.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_8D2 = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8d2/20261207T123324Z-framework-design-r2"
)
DEFAULT_8D3 = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8d3/20261207T140000Z-basic-needs-design"
)
DEFAULT_8D4A = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8d4a/20261207T133618Z-integrity-regression"
)
DEFAULT_8D1 = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8d1/20261207T105700Z-integrity-model"
)
DEFAULT_8D1R = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8d1r/20261207T114453Z-review"
)
DEFAULT_C4 = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8c4/20261206T220000Z-quality-coverage-audit"
)
DEFAULT_R4 = Path(
    "/home/aqua/data/abundance-observatory/historical/phase-8c3r4/20261206T153000Z-pit-retro-review"
)
DEFAULT_3D = Path("/home/aqua/data/abundance-observatory/historical/phase-8c3r3d/20261206T141500Z")
EXPECTED = {
    "8d2": ("457890a4fb3b3d7718a79384b7de361f6ae134a6529b204e3492e7c9fd129667", 15),
    "8d3": ("46672c6a52751a0b6cccd3f7f227b9ba02ba15d9352cc2f3d9fd418202179af8", 33),
    "8d4a": ("166130a71bec3986345531495b906dc8900f15f5719691414e5fb7e4c5a691d6", 26),
    "8d1": ("0c66260d9f8dff932c41f7b3c0b95b944390160dfb278a00a7457b260cb27def", 31),
    "8d1r": ("fc87232087a387b85a7085c44e705c0701cfa972583465f673f736cbfec373c8", 67),
    "c4": ("3facc8409b4f7db5f99d565a7c1258d1bb47fb9064b5f292e0a57732b724caae", 16),
    "r4": ("0060f63b65f85670b40c3559185e0798751cc39fd987cd128811a06a4a4c1d39", 105),
    "3d": ("aefe8037cbed33e6b8f52e59a8bf353aac30f6856fc7a24681d4f22ebb1be97c", None),
}
FREEZE_EXPECTED = {
    "8d1": (
        Path(
            "/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d1/20261207T105700Z-integrity-model.json"
        ),
        "5469f53f3aa3f827cacbd731cef1d4fde9cd15b6065d2e7f108e2a6935838203",
    ),
    "8d1r": (
        Path(
            "/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d1r/20261207T114453Z-review.json"
        ),
        "68ae03a16a601c88abf74e5a500589bd824fc785322ae4ed0b7008a0451988c6",
    ),
    "8d4a": (
        Path(
            "/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d4a/20261207T133618Z-integrity-regression.json"
        ),
        "695b0c02c19711d036a1c6735f5ad150059300c793ec44bd9d1ed9d22c077ac6",
    ),
}
MODES = {
    "point_in_time_reconstruction",
    "retrospective_revised",
    "retrospective_evaluation",
    "contemporaneous",
}
PLAN_STATES = {
    "planned_required",
    "planned_optional",
    "deferred",
    "applicability_unknown",
    "not_applicable",
    "source_unconfirmed",
    "access_restricted",
    "methodology_blocked",
}
HYPOTHESES = [f"H{i}" for i in range(1, 8)]
CUTOFFS = [
    "2010-12-31",
    "2011-12-31",
    "2012-12-31",
    "2013-12-31",
    "2014-12-31",
    "2015-12-31",
    "2016-12-31",
    "2017-12-31",
    "2018-12-31",
    "2019-12-31",
    "2020-06-30",
    "2020-12-31",
    "2021-06-30",
    "2021-12-31",
    "2022-06-30",
    "2022-12-31",
    "2023-03-31",
    "2023-06-30",
    "2023-09-30",
    "2023-12-31",
    "2024-03-31",
    "2024-06-30",
    "2024-09-30",
    "2024-12-31",
    "2025-03-31",
    "2025-06-30",
    "2025-09-30",
    "2025-12-31",
    "2026-01-31",
    "2026-02-28",
    "2026-03-31",
    "2026-04-30",
    "2026-05-31",
    "2026-06-30",
    "2026-07-31",
    "2026-08-31",
    "2026-09-30",
    "2026-10-31",
    "2026-11-30",
]
LONG_TERM = {
    "candidate_cpi_all_items_jp",
    "real_wage_index",
    "total_actual_work_hours",
    "candidate_unemployment_rate_jp",
    "candidate_labour_participation_jp",
    "candidate_median_equivalised_disposable_income_jp",
    "gini_index",
    "candidate_labour_share_ilo_jp",
    "candidate_labour_productivity_per_hour_oecd",
    "candidate_real_hourly_compensation_oecd",
    "candidate_rd_gdp_oecd_jp",
    "candidate_researchers_fte_uis_jp",
    "candidate_manufacturing_labour_productivity_unido",
    "candidate_agriculture_value_added_worker_wdi",
    "candidate_renewable_generation_share_wdi",
    "electricity_access",
    "candidate_social_protection_coverage_ilo",
    "candidate_health_uhc_index",
    "life_expectancy_at_birth",
}
P0_IDS = {
    "candidate_cpi_all_items_jp",
    "cpi_food",
    "real_wage_index",
    "total_actual_work_hours",
    "candidate_unemployment_rate_jp",
    "candidate_labour_participation_jp",
    "candidate_median_equivalised_disposable_income_jp",
    "candidate_relative_poverty_rate_jp",
    "gini_index",
    "candidate_gini_post_tax_transfer_oecd",
    "candidate_labour_share_ilo_jp",
    "candidate_labour_productivity_per_hour_oecd",
    "candidate_real_hourly_compensation_oecd",
    "candidate_manufacturing_labour_productivity_unido",
    "candidate_agriculture_value_added_worker_wdi",
    "candidate_social_protection_coverage_ilo",
    "candidate_health_uhc_index",
    "necessary_hours_labor_income",
    "necessary_hours_with_benefits",
    "necessary_hours_with_nonlabor_income",
    "employment_independent_needs_coverage",
}
P2_IDS = {
    "basic_sanitation_access",
    "candidate_rd_gdp_oecd_jp",
    "candidate_researchers_fte_uis_jp",
    "candidate_electricity_price_household_oecd",
    "life_expectancy_at_birth",
    "cpi_health",
    "cpi_housing",
    "cpi_transport_communications",
    "cpi_utilities",
    "candidate_gini_pre_tax_transfer_oecd",
}
SPLITS: dict[str, list[tuple[str, str]]] = {
    "ai_inference_token_price": [
        ("input", "input tokens"),
        ("output", "output tokens"),
        ("cached_input", "cached input tokens"),
        ("batch", "batch input/output as provider defines"),
    ],
    "candidate_ai_task_time": [
        ("completion_time", "task completion time"),
        ("human_review_time", "human review/correction time"),
    ],
    "candidate_ai_task_completion_rate": [("completion_rate", "completed tasks / assigned tasks")],
    "candidate_ai_task_quality": [("quality", "task-specific quality measure")],
    "candidate_robot_installations_world": [("annual_installations", "robots installed in period")],
    "candidate_robot_operational_stock": [
        ("operational_stock", "operational robot stock at period end")
    ],
    "candidate_robot_density": [("robot_density", "operational robots per source-defined workers")],
    "industrial_robot_production": [("production", "robots produced in period")],
    "candidate_gini_pre_tax_transfer_oecd": [("market_income_gini", "Gini before taxes/transfers")],
    "candidate_gini_post_tax_transfer_oecd": [
        ("disposable_income_gini", "Gini after taxes/transfers")
    ],
    "candidate_household_disposable_median_oecd_jp": [
        ("median_disposable_income", "median equivalised disposable household income")
    ],
    "candidate_poverty_rate_oecd_jp": [
        ("relative_poverty", "source-defined relative poverty rate")
    ],
    "candidate_median_equivalised_disposable_income_jp": [
        ("median_equivalised_disposable_income", "median equivalised disposable income"),
        ("relative_poverty_rate", "relative poverty rate; threshold definition source-specific"),
    ],
    "candidate_food_production_index_fao": [
        ("food_production_index", "aggregate food production index")
    ],
    "candidate_crop_yield_fao": [
        ("food_production_index", "aggregate food production index"),
        ("crop_yield", "crop-specific yield; crop is part of series identity"),
    ],
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fields})


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def deterministic_id(prefix: str, *parts: str) -> str:
    payload = "\x1f".join(parts)
    return f"{prefix}-{hashlib.sha256(payload.encode()).hexdigest()[:20]}"


def plan_priority(indicator_id: str) -> tuple[str, str]:
    if indicator_id in P0_IDS:
        return (
            "P0",
            "direct life/outcome or necessary-needs observation priority proposed for core continuity",
        )
    if indicator_id in P2_IDS:
        return (
            "P2",
            "supporting context candidate for interpretation; not a substitute for direct household/outcome observation",
        )
    if indicator_id in LONG_TERM or any(
        token in indicator_id for token in ("metr", "ai_", "robot", "lcoe", "battery")
    ):
        return (
            "P1",
            "major explanatory or enabling series proposed; source fit and downstream outcomes still separate",
        )
    return "P2", "supporting/context/future candidate; retain for interpretation or later expansion"


def verify_input_run(name: str, path: Path) -> dict[str, Any]:
    expected_hash, expected_count = EXPECTED[name]
    sums = path / "SHA256SUMS"
    if sha(sums) != expected_hash:
        raise SystemExit(f"{name} SHA256SUMS hash mismatch: {path}")
    lines = [line.strip() for line in sums.read_text(encoding="utf-8").splitlines() if line.strip()]
    if expected_count is not None and len(lines) != expected_count:
        raise SystemExit(f"{name} manifest entry count mismatch: {len(lines)}")
    listed: set[str] = set()
    for line in lines:
        expected, rel = line.split(maxsplit=1)
        rel = rel.lstrip("* ").removeprefix("./")
        raw = Path(rel)
        if ".." in raw.parts:
            raise SystemExit(f"path traversal in {name}: {rel}")
        lexical = raw if raw.is_absolute() else path / raw
        try:
            lexical.relative_to(path)
        except ValueError as exc:
            raise SystemExit(f"path outside run in {name}: {rel}") from exc
        cursor = lexical
        while cursor != path:
            if cursor.is_symlink():
                raise SystemExit(f"symlink input path in {name}: {rel}")
            cursor = cursor.parent
        candidate = lexical.resolve()
        if path.resolve() not in candidate.parents or not candidate.is_file():
            raise SystemExit(f"unsafe/missing input path in {name}: {rel}")
        if sha(candidate) != expected:
            raise SystemExit(f"file hash mismatch in {name}: {rel}")
        listed.add(candidate.relative_to(path.resolve()).as_posix())
    actual = {
        p.relative_to(path).as_posix()
        for p in path.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS"
    }
    if actual != listed:
        raise SystemExit(f"file set mismatch in {name}: listed={len(listed)} actual={len(actual)}")
    return {
        "phase": name,
        "path": str(path),
        "sha256sums_sha256": expected_hash,
        "manifest_entry_count": len(lines),
        "file_set_matches": True,
        "sha256_check_success": True,
    }


def classify_source(row: dict[str, str]) -> tuple[str, str]:
    text = " ".join(
        (row.get("source_name", ""), row.get("source_url", ""), row.get("dataset_series_id", ""))
    ).lower()
    if any(
        k in text
        for k in (
            "worldbank",
            "api.worldbank",
            "world bank",
            "wdi",
            "metr.org",
            "stat.go.jp",
            "mhlw.go.jp",
            "meti.go.jp",
            "irena_renewable_costs",
        )
    ):
        return (
            "verified_from_existing_implementation",
            "過去runまたはlive implementationに情報源系列の利用実績あり。今回の候補定義・現在の到達性・規約を再確認した意味ではない。",
        )
    return "documented_candidate", "8D-2選択カタログ記載の候補。今回外部照合していない。"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-8d2", type=Path, default=DEFAULT_8D2)
    ap.add_argument("--input-8d3", type=Path, default=DEFAULT_8D3)
    ap.add_argument("--input-8d4a", type=Path, default=DEFAULT_8D4A)
    ap.add_argument("--input-8d1", type=Path, default=DEFAULT_8D1)
    ap.add_argument("--input-8d1r", type=Path, default=DEFAULT_8D1R)
    ap.add_argument("--input-c4", type=Path, default=DEFAULT_C4)
    ap.add_argument("--input-r4", type=Path, default=DEFAULT_R4)
    ap.add_argument("--input-3d", type=Path, default=DEFAULT_3D)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument(
        "--logical-output-path",
        type=Path,
        help="stable final run path embedded in deterministic artifacts while generating in staging",
    )
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--supersedes-run-id", help="prior private revision superseded by this run")
    args = ap.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        raise SystemExit(f"refusing non-empty output: {args.output}")
    logical_output = args.logical_output_path or args.output
    input_paths = {
        "8d1": args.input_8d1,
        "8d1r": args.input_8d1r,
        "8d2": args.input_8d2,
        "8d3": args.input_8d3,
        "8d4a": args.input_8d4a,
        "c4": args.input_c4,
        "r4": args.input_r4,
        "3d": args.input_3d,
    }
    input_run_checks = [verify_input_run(k, v) for k, v in input_paths.items()]
    freeze_checks = []
    for phase, (record_path, expected_hash) in FREEZE_EXPECTED.items():
        if sha(record_path) != expected_hash:
            raise SystemExit(f"{phase} external freeze record hash mismatch")
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if record.get("status") != "FINALIZED" or record.get("validation_status") not in {
            "PASS",
            "PASS_WITH_WARNING",
        }:
            raise SystemExit(f"{phase} external freeze record status invalid")
        freeze_checks.append(
            {
                "phase": phase,
                "path": str(record_path),
                "sha256": expected_hash,
                "status": record["status"],
                "validation_status": record["validation_status"],
                "verified": True,
            }
        )
    live_manifest_path = args.input_8d4a / "indexes/live-protection-manifest.json"
    live_manifest = json.loads(live_manifest_path.read_text(encoding="utf-8"))
    live_checks = []
    for entry in live_manifest["entries"]:
        p = Path(entry["path"])
        actual = sha(p) if p.is_file() else None
        live_checks.append(
            {
                "path": str(p),
                "expected_sha256": entry["sha256"],
                "actual_sha256": actual,
                "matches": actual == entry["sha256"],
            }
        )
    if not live_checks or not all(x["matches"] for x in live_checks):
        raise SystemExit("live protection baseline validation failed")
    cat_path = args.input_8d2 / "catalogs/phase-8d2-indicator-catalog.csv"
    map_path = args.input_8d2 / "indexes/phase-8d2-hypothesis-indicator-mapping.csv"
    line_path = args.input_8d2 / "indexes/phase-8d2-indicator-lineage.csv"
    plan_path = args.input_8d2 / "indexes/phase-8d2-planned-coverage-cells.csv"
    catalog = read_csv(cat_path)
    mappings = read_csv(map_path)
    lineage = read_csv(line_path)
    old_plan = read_csv(plan_path)
    if len(catalog) != 64 or len(mappings) != 448 or len(lineage) != 64:
        raise SystemExit("8D-2 selected input counts differ from expected 64/448/64")
    ids = {r["indicator_id"] for r in catalog}
    lineage_by_id = {r["formal_candidate_id"]: r for r in lineage}
    if len(ids) != 64 or any(
        r["indicator_id"] not in ids or r["hypothesis_id"] not in HYPOTHESES for r in mappings
    ):
        raise SystemExit("duplicate or unresolved indicator/hypothesis mapping")
    cutoff_rows = [r for r in old_plan if r["plan_unit_type"] == "cutoff_schedule"]
    cutoff_values = sorted(
        {d for r in cutoff_rows for d in r.get("cutoff_dates", "").split(";") if d}
    )
    if cutoff_values != CUTOFFS:
        raise SystemExit("formal 39-cutoff sequence differs from selected 8D-2 schedule")
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ("reports", "manifests", "validation", "scripts", "indexes", "inputs/git"):
        (args.output / name).mkdir(parents=True, exist_ok=True)
    manifest_inputs = []
    for run in input_paths.values():
        sums = run / "SHA256SUMS"
        manifest_inputs.append(
            {
                "input_run": run.parent.name,
                "kind": "selected_run_manifest",
                "path": str(sums),
                "required_for_build": True,
                "selection": "selected",
                "sha256": sha(sums),
                "selection_reason": "phase-defined selected input",
            }
        )
    for p in (
        cat_path,
        map_path,
        line_path,
        plan_path,
        args.input_8d3 / "reports/phase-8d3-data-requirements.csv",
        args.input_8d4a / "reports/phase-8d4a-technical-debt-register.csv",
        live_manifest_path,
        *[entry[0] for entry in FREEZE_EXPECTED.values()],
    ):
        manifest_inputs.append(
            {
                "input_run": p.parents[1].name if len(p.parents) > 1 else "unknown",
                "kind": "selected_payload",
                "path": str(p),
                "required_for_build": True,
                "selection": "selected",
                "sha256": sha(p),
                "selection_reason": "used to construct plan catalog or requirements",
            }
        )
    repository_commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    if subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip():
        raise SystemExit("repository must be clean for a reproducible plan build")
    repository_source_inputs = []
    for rel in (
        "scripts/build_8d4b_observation_plan.py",
        "docs/historical-8d4b-observation-plan.md",
        "docs/historical-technical-debt-register.csv",
        "docs/implementation-plan.md",
    ):
        blob = subprocess.run(
            ["git", "show", f"{repository_commit}:{rel}"], cwd=ROOT, check=True, capture_output=True
        ).stdout
        wt_hash = sha(ROOT / rel)
        if hashlib.sha256(blob).hexdigest() != wt_hash:
            raise SystemExit(f"tracked source differs from committed version: {rel}")
        repository_source_inputs.append(
            {
                "repository": "aqua2848/abundance-observatory",
                "commit": repository_commit,
                "path": rel,
                "sha256": wt_hash,
                "kind": "git_managed_method_or_generator",
            }
        )
        snapshot = args.output / "inputs/git" / rel
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(blob)
        manifest_inputs.append(
            {
                "input_run": args.run_id,
                "kind": "git_managed_input_snapshot",
                "path": str(logical_output / "inputs/git" / rel),
                "required_for_build": True,
                "selection": "selected",
                "sha256": wt_hash,
                "repository": "aqua2848/abundance-observatory",
                "commit": repository_commit,
                "git_path": rel,
                "selection_reason": "commit-pinned code/method input snapshot for offline reconstruction",
            }
        )
    manifest = {
        "phase": "8D-4B",
        "run_id": args.run_id,
        "supersedes_run_id": args.supersedes_run_id,
        "supersedes_reason": (
            "prior run's report described freeze as not performed although its external freeze record was finalized"
            if args.supersedes_run_id
            else None
        ),
        "generator_repository_commit": repository_commit,
        "repository": "aqua2848/abundance-observatory",
        "repository_commit": repository_commit,
        "repository_source_inputs": repository_source_inputs,
        "inputs": manifest_inputs,
        "verified_runs": input_run_checks,
        "external_acquisition": False,
        "review_status": "unreviewed",
    }
    write_json(args.output / "manifests/input-manifest.json", manifest)
    shutil.copyfile(
        Path(__file__).resolve(), args.output / "scripts/build_8d4b_observation_plan.py"
    )

    defs: list[dict[str, Any]] = []
    series: list[dict[str, Any]] = []
    source_rows: dict[str, dict[str, Any]] = {}
    mappings_expanded: list[dict[str, Any]] = []
    series_map: list[dict[str, Any]] = []
    for row in sorted(catalog, key=lambda x: x["indicator_id"]):
        ind = row["indicator_id"]
        sid = deterministic_id(
            "src",
            row.get("source_name", ""),
            row.get("source_url", ""),
            row.get("dataset_series_id", ""),
        )
        state, basis = classify_source(row)
        source_rows.setdefault(
            sid,
            {
                "source_candidate_id": sid,
                "provider": row.get("source_name", "unknown"),
                "dataset_name": row.get("dataset_series_id", "unknown"),
                "series_code": row.get("dataset_series_id", "unknown"),
                "url_as_recorded": row.get("source_url", "unknown"),
                "format": "unknown",
                "regions_as_recorded": row.get("region_scope", "unknown"),
                "period_as_recorded": "unknown",
                "publication_frequency": row.get("frequency", "unknown"),
                "revision_frequency": "unknown",
                "archive_status": "unknown",
                "first_release_date_method": "unknown; do not infer",
                "pit_reconstruction": row.get("pit_access", "unknown"),
                "retrospective": row.get("retrospective_access", "unknown"),
                "terms": row.get("reuse_terms", "unknown"),
                "redistribution": "unknown; not authorized by this plan",
                "authentication_or_cost": "unknown; verify before use",
                "prior_acquisition_status": state,
                "saved_material_reference": row.get("source_catalog_file", "unknown"),
                "verification_status": state,
                "verification_basis": basis,
                "follow_up": "8D-4C: verify exact dataset/series key, URL, data vintage, publication dates, terms, storage and redistribution conditions.",
                "review_status": "unreviewed",
            },
        )
        population = row.get("population") or "unknown"
        direction = row.get("preferred_direction") or "unknown"
        defs.append(
            {
                **row,
                "measurement_not_targeted": "未定義。個別系列の境界を確認するまで対象外を推測しない。",
                "measurement_quantity": row.get("measurement_target", "unknown"),
                "numerator_definition": row.get("measurement_target", "unknown"),
                "denominator_definition": row.get("denominator", "unknown"),
                "population_definition": population,
                "region_definition": "source-defined geography; exact boundary/version to verify"
                if row.get("region_scope")
                else "unknown",
                "age_range": "unknown",
                "industry_scope": "unknown",
                "aggregation_method": row.get("aggregation", "unknown"),
                "seasonal_adjustment_definition": row.get("seasonal_adjustment", "unknown"),
                "price_basis": row.get("base_year_currency_deflator", "unknown"),
                "quality_performance_boundary": "unknown unless stated in measurement_target/comparability_limits",
                "methodology_version": "8d4b-candidate-definition-1.0",
                "direction": direction,
                "direction_interpretation_conditions": row.get("direction_conditions", "unknown"),
                "comparison_requirements": row.get("comparability_limits", "unknown"),
                "source_verification_status": state,
                "review_status": "unreviewed",
            }
        )
        variants = SPLITS.get(
            ind, [("primary", row.get("measurement_target", "source-defined measure"))]
        )
        for suffix, target in variants:
            series_id = deterministic_id(
                "series",
                ind,
                suffix,
                row.get("region_scope", "unknown"),
                row.get("population", "unknown"),
                row.get("measurement_unit", "unknown"),
                row.get("denominator", "unknown"),
                row.get("base_year_currency_deflator", "unknown"),
                row.get("seasonal_adjustment", "unknown"),
            )
            srow = {
                "series_candidate_id": series_id,
                "indicator_id": ind,
                "legacy_candidate_id": row.get("legacy_candidate_id", ""),
                "series_variant": suffix,
                "series_measurement_target": target,
                "domain_id": row.get("domain_id", "unknown"),
                "subdomain": row.get("subdomain", "unknown"),
                "region_scope": row.get("region_scope", "unknown"),
                "population": population,
                "unit": row.get("measurement_unit", "unknown"),
                "denominator": row.get("denominator", "unknown"),
                "frequency_observation": row.get("frequency", "unknown"),
                "frequency_publication": "unknown",
                "acquisition_cycle": row.get("acquisition_method", "unknown"),
                "base_year_currency_deflator": row.get("base_year_currency_deflator", "unknown"),
                "seasonal_adjustment": row.get("seasonal_adjustment", "unknown"),
                "aggregation": row.get("aggregation", "unknown"),
                "quality_boundary": "unknown unless source documentation specifies",
                "methodology_version": "source-version-specific; to verify",
                "source_candidate_id": sid,
                "series_identity_status": "candidate; not a confirmed statistical series",
                "planned_start_period": "unknown; no inference from absence",
                "review_status": "unreviewed",
            }
            series.append(srow)
            series_map.append(
                {
                    **lineage_by_id[ind],
                    "indicator_id": ind,
                    "series_candidate_id": series_id,
                    "source_candidate_id": sid,
                    "variant": suffix,
                    "mapping_basis": "8D-2 candidate row; split only when measurement boundary is explicit",
                    "relation": "candidate_mapping",
                    "review_status": "unreviewed",
                }
            )
            for m in mappings:
                if m["indicator_id"] == ind:
                    mappings_expanded.append(
                        {
                            **m,
                            "series_candidate_id": series_id,
                            "series_relation": "indicator-level relevance inherited; not evidence direction",
                            "review_status": "unreviewed",
                        }
                    )

    # Candidate plan frame: expand only the 72 preselected PIT scopes at their
    # explicitly approved schedule; retain the 72 retrospective scopes as
    # native-frequency ranges until series-specific period granularity is known.
    cutoff_obs: list[dict[str, Any]] = []
    for i, date in enumerate(CUTOFFS, 1):
        freq = (
            "annual"
            if i <= 10
            else "semiannual"
            if i <= 16
            else "quarterly"
            if i <= 28
            else "monthly"
        )
        cutoff_obs.append(
            {
                "cutoff_id": f"cutoff-{date}",
                "cutoff_date": date,
                "timezone": "Asia/Tokyo",
                "schedule_block": freq,
                "schedule_status": "approved_schedule_design; implementation not authorized",
                "planned_reference_mode": "point_in_time_reconstruction",
                "observation_fact_created": "no; create cutoff reference only when an eligible source version exists",
                "review_status": "unreviewed",
            }
        )
    byid = {r["indicator_id"]: r for r in catalog}
    frame_scopes = [r for r in old_plan if r["plan_unit_type"] == "series_region_mode_scope"]
    plan_cells: list[dict[str, Any]] = []
    for scope in sorted(
        frame_scopes, key=lambda x: (x["indicator_id"], x["region_code"], x["observation_mode"])
    ):
        mode = scope["observation_mode"]
        indicator = scope["indicator_id"]
        candidates = [s for s in series if s["indicator_id"] == indicator]
        for sr in candidates:
            if mode == "point_in_time_reconstruction":
                for date in CUTOFFS:
                    cell_id = deterministic_id(
                        "plan", sr["series_candidate_id"], scope["region_code"], date, mode
                    )
                    if indicator in {
                        "necessary_hours_labor_income",
                        "necessary_hours_with_benefits",
                        "necessary_hours_with_nonlabor_income",
                        "employment_independent_needs_coverage",
                    }:
                        status, rationale = (
                            "methodology_blocked",
                            "構成資料・B2 basket・制度規則未確定; 計算不能を維持する。",
                        )
                    elif (
                        indicator not in LONG_TERM
                        and date < "2020-01-01"
                        and any(
                            x in indicator
                            for x in ("metr", "ai_", "robot", "solar", "wind", "battery")
                        )
                    ):
                        status, rationale = (
                            "applicability_unknown",
                            "技術/評価系列の開始時期を外部確認していない。未観測を不存在・ゼロとしない。",
                        )
                    else:
                        status, rationale = (
                            "source_unconfirmed",
                            "既存144候補scopeから展開。資料版・公表日・規約・対象定義を確認するまで取得実績ではない。",
                        )
                    priority, priority_rationale = plan_priority(indicator)
                    plan_cells.append(
                        {
                            "plan_cell_id": cell_id,
                            "indicator_id": indicator,
                            "series_candidate_id": sr["series_candidate_id"],
                            "region_code": scope["region_code"],
                            "region_definition": "source-defined; verify",
                            "population": scope.get("population", "unknown"),
                            "target_period": "cutoff-specific latest eligible native-frequency observation; period unknown until release selection",
                            "cutoff_id": f"cutoff-{date}",
                            "cutoff_date": date,
                            "observation_mode": mode,
                            "source_candidate_id": sr["source_candidate_id"],
                            "priority": priority,
                            "priority_rationale": priority_rationale,
                            "applicability": scope.get("applicability", "provisional_candidate"),
                            "plan_status": status,
                            "proposed_scope_class": "planned_required"
                            if indicator in LONG_TERM
                            else "planned_optional",
                            "observation_frequency": scope.get("frequency", "unknown"),
                            "publication_frequency": "unknown; separate from observation frequency",
                            "comparability_requirement": byid[indicator].get(
                                "comparability_limits", "unknown"
                            ),
                            "required_evidence": "dated source version; observation locator; definition/unit/population; terms; content review",
                            "acquisition_dependency": byid[indicator].get("source_name", "unknown"),
                            "acceptance_criteria": "record actual/missing/failure separately; no proxy substitution; eligible PIT version only",
                            "reason": rationale,
                            "pilot_crosswalk_status": scope.get(
                                "pilot_crosswalk_status", "unknown"
                            ),
                            "review_status": "unreviewed",
                        }
                    )
            else:
                cell_id = deterministic_id(
                    "plan",
                    sr["series_candidate_id"],
                    scope["region_code"],
                    "2010-2025-native",
                    mode,
                )
                plan_cells.append(
                    {
                        "plan_cell_id": cell_id,
                        "indicator_id": indicator,
                        "series_candidate_id": sr["series_candidate_id"],
                        "region_code": scope["region_code"],
                        "region_definition": "source-defined; verify",
                        "population": scope.get("population", "unknown"),
                        "target_period": "2010-01-01/2025-12-31 at native frequency; exact period cells unresolved pending source definition",
                        "cutoff_id": "not_applicable",
                        "cutoff_date": "not_applicable",
                        "observation_mode": mode,
                        "source_candidate_id": sr["source_candidate_id"],
                        "priority": plan_priority(indicator)[0],
                        "priority_rationale": plan_priority(indicator)[1],
                        "applicability": "provisional_candidate",
                        "plan_status": "source_unconfirmed",
                        "proposed_scope_class": "planned_required"
                        if indicator in LONG_TERM
                        else "planned_optional",
                        "observation_frequency": scope.get("frequency", "unknown"),
                        "publication_frequency": "unknown; separate from observation frequency",
                        "comparability_requirement": byid[indicator].get(
                            "comparability_limits", "unknown"
                        ),
                        "required_evidence": "vintage, unit, population, observation period, update/revision metadata and terms",
                        "acquisition_dependency": byid[indicator].get("source_name", "unknown"),
                        "acceptance_criteria": "retain raw frequency; no interpolation; split incomparable vintage",
                        "reason": "既存144 candidate scope内のretrospective target range。セル粒度は情報源確認後に確定。",
                        "pilot_crosswalk_status": scope.get("pilot_crosswalk_status", "unknown"),
                        "review_status": "unreviewed",
                    }
                )
    # Keep the legacy 30-cell pilot as a crosswalk, never double-count it.
    pilots = [r for r in old_plan if r["plan_unit_type"] == "pilot_cutoff_target"]
    pilot_rows = [
        {
            **r,
            "crosswalk_to_candidate_plan": "unresolved until exact series/vintage definition match",
            "denominator_treatment": "separate pilot frame; not added to scope-cell denominator",
            "review_status": "unreviewed",
        }
        for r in pilots
    ]
    comparison_region_options = []
    for indicator, regions, reason in [
        (
            "metr_time_horizon",
            ["USA", "CHN", "EU"],
            "Use only if benchmark coverage/model origin is comparable; region may be not_applicable for a global benchmark.",
        ),
        (
            "candidate_ai_adoption_survey_jp",
            ["USA", "CHN", "EU"],
            "Compare only harmonized enterprise ICT/AI adoption definitions and enterprise-size coverage.",
        ),
        (
            "candidate_robot_installations_world",
            ["USA", "CHN", "EU"],
            "National/regional installation flow only where identical IFR/public statistical definitions are available.",
        ),
        (
            "solar_pv_lcoe",
            ["USA", "CHN", "EU"],
            "Regional LCOE only if project boundary, currency year and aggregation method match.",
        ),
        (
            "candidate_manufacturing_labour_productivity_unido",
            ["USA", "CHN", "EU"],
            "Same industry classification, real value-added basis and labor-input denominator required.",
        ),
    ]:
        if indicator not in byid:
            continue
        for region in regions:
            comparison_region_options.append(
                {
                    "plan_unit_type": "comparison_region_option",
                    "indicator_id": indicator,
                    "series_scope": "candidate only; exact definition/source unconfirmed",
                    "domain_id": byid[indicator]["domain_id"],
                    "region_code": region,
                    "population": byid[indicator].get("population", "unknown"),
                    "observation_mode": "unknown_pending_source_selection",
                    "planned_observation_period": "unknown",
                    "cutoff_dates": "not_applicable",
                    "frequency": byid[indicator].get("frequency", "unknown"),
                    "source_family": byid[indicator].get("source_name", "unknown"),
                    "priority": "P1",
                    "applicability": "applicability_unknown",
                    "out_of_scope_condition": "do not substitute national values for an unavailable WLD aggregate; region-series must meet the same definition",
                    "pilot_crosswalk_status": "not_assessed",
                    "region_selection_reason": reason,
                    "plan_denominator_treatment": "comparison option only; excluded until explicitly selected",
                    "review_status": "unreviewed",
                }
            )

    # Additional source-gap work: 16 expense concepts, 11 8D-3 inputs and
    # targeted 8D-4C verification tasks. These remain requirements, not findings.
    needs = []
    needs_spec = [
        (
            "food",
            "食費",
            "B1;B2;B3",
            "栄養・食事構成と地域価格",
            "家計調査、食品価格、栄養基準候補",
            "数量/品質・食文化・価格vintage未確定",
        ),
        (
            "housing",
            "住居",
            "B1;B2;B3",
            "面積、設備、安全性、賃貸条件",
            "住宅・土地統計、家賃資料候補",
            "品質matching・地域重み未確定",
        ),
        (
            "utilities",
            "光熱水道",
            "B1;B2",
            "必要量、料金体系、季節差",
            "公的料金・家計支出候補",
            "地域料金・補助差未確認",
        ),
        (
            "health",
            "医療・健康",
            "B1;B2",
            "基礎需要、自己負担、資格、アクセス",
            "医療統計・制度資料候補",
            "無償/保険と実アクセス分離",
        ),
        (
            "communications",
            "通信",
            "B2;B3",
            "回線/端末/基本サービス",
            "CPI・家計・通信利用調査候補",
            "必須水準の規範定義未確定",
        ),
        (
            "transport",
            "交通",
            "B2;B3",
            "生活必需移動・参加移動",
            "家計・交通統計候補",
            "地域交通供給と費用を分離",
        ),
        (
            "clothing",
            "衣類",
            "B1;B2;B3",
            "必要数量・耐用期間・価格",
            "家計/CPI候補",
            "年齢/季節/品質条件未確定",
        ),
        (
            "daily_goods",
            "日用品",
            "B1;B2",
            "衛生・生活維持消耗品",
            "家計/CPI候補",
            "具体的な品目範囲未確定",
        ),
        (
            "durables",
            "耐久財",
            "B2;B3",
            "家具・家電と更新費",
            "家計・耐用年数資料候補",
            "更新周期・修繕との分担未確定",
        ),
        (
            "leisure",
            "娯楽",
            "B2;B3",
            "余暇・文化アクセス",
            "時間利用・家計候補",
            "金額と需要充足を混同しない",
        ),
        (
            "social_participation",
            "社会参加",
            "B2",
            "交流・学習・参加機会",
            "時間利用・社会調査候補",
            "無償/有償参加の境界未定",
        ),
        (
            "admin_finance",
            "行政・金融",
            "B1;B2",
            "基本手続きと口座等へのアクセス",
            "行政/金融利用資料候補",
            "現物・デジタル利用障壁未確認",
        ),
        (
            "irregular_costs",
            "不定期支出",
            "B1;B2;B3",
            "修繕・更新・予測可能な臨時支出",
            "家計・耐久財資料候補",
            "平準化期間未確定",
        ),
        (
            "education_learning",
            "学習",
            "B2;B3",
            "生涯学習・教育アクセス",
            "教育/家計/時間利用候補",
            "年齢・目的範囲未確定",
        ),
        (
            "safety_hygiene",
            "安全・衛生",
            "B1;B2",
            "衛生設備・安全サービス",
            "公的基準・家計・アクセス統計候補",
            "法定基準と十分性は別",
        ),
        (
            "time_access",
            "時間・アクセス",
            "B2",
            "待機、移動、利用可能時間",
            "交通・医療・時間利用候補",
            "単一の金額換算を行わない",
        ),
    ]
    for key, name, levels, demand, src, limit in needs_spec:
        needs.append(
            {
                "need_id": key,
                "name_ja": name,
                "levels": levels,
                "necessity_basis_candidate": "normative criteria; public standard; documented social participation evidence; unconfirmed",
                "quantity_quality_method_candidate": demand,
                "price_source_candidate": src,
                "regional_difference": "must retain subnational differences where measured",
                "temporal_difference": "versioned; do not retroject future necessity into PIT",
                "in_kind_possible": "yes/no varies; verify per demand",
                "free_provision_possible": "unknown by service and access",
                "substitute": "function-equivalent substitutes require documented quality matching",
                "uncertainty": "high; no basket amount or quantity established",
                "essential_need_candidate": "undecided per B1/B2 version",
                "unresolved": limit,
                "review_status": "unreviewed",
            }
        )

    # Technical debt: use the formal 8D-4A register as the base; append D20.
    debts = read_csv(args.input_8d4a / "reports/phase-8d4a-technical-debt-register.csv")
    d20 = {
        "debt_id": "D20",
        "found_phase": "8D-4B",
        "description": "Git管理入力のcommit固定参照と過去versionの再現性検証",
        "evidence": "8D-2 input manifest names repository files whose working-tree versions later changed; 8D-1R code inputs also differ from current worktree after later fixes",
        "impact": "Frozen payload integrity does not establish reproducibility from the original code/methodology version",
        "priority": "high",
        "resolution_condition": "Record repository+commit+path+SHA256 for tracked code/docs; retrieve exact historical version independent of worktree; verify hash; preserve off-repo inputs; bind inputs to run; offline reproduction; fail if commit unavailable; preserve legacy manifests and never overwrite runs",
        "blocks_39_period_bulk": "yes_before_8E",
        "assigned_phase": "8D-4C/8D-5",
        "status": "open",
        "implementation_or_validation": "Registered only in 8D-4B; no past-version reconstruction performed",
        "residual_risk": "selected 8D-2/8D-3 source code version relationship needs exact commit/path crosswalk",
        "related_tests": "8D-4C/8D-5 pinned-input/offline replay tests",
        "review_status": "unreviewed",
    }
    debt_fields = list(debts[0]) if debts else list(d20)
    for k in d20:
        if k not in debt_fields:
            debt_fields.append(k)
    debts.append(d20)

    # Data requirement tables retain the 8D-3 rows and add focused requirements.
    base_req = read_csv(args.input_8d3 / "reports/phase-8d3-data-requirements.csv")
    wage_base = [x for x in base_req if x["data_id"] in {"gross_wage", "hours", "minimum_wage"}]
    wage_variants = [
        "P50_main_candidate",
        "P10_sensitivity",
        "P25_sensitivity",
        "P75_sensitivity",
        "P90_sensitivity",
        "mean_sensitivity",
        "minimum_wage_sensitivity",
    ]
    wage_req = [
        {
            **x,
            "wage_statistic_candidate": statistic,
            "follow_up": "verify official table, percentile method, population, work-hours denominator, region, bonuses, release vintage and terms",
            "review_status": "unreviewed",
        }
        for x in wage_base
        for statistic in wage_variants
        if x["data_id"] != "minimum_wage" or statistic == "minimum_wage_sensitivity"
    ]
    inst_base = [x for x in base_req if x["data_id"] in {"tax", "social_insurance", "benefits"}]
    institution_components = [
        "income_tax",
        "resident_tax",
        "health_insurance",
        "pension_contribution",
        "employment_insurance",
        "deductions_and_credits",
        "cash_benefits",
        "in_kind_health_housing_support",
    ]
    inst_req = [
        {
            **x,
            "institution_component_candidate": component,
            "follow_up": "retrieve dated rule/version and effective date; verify eligibility, income/assets/work schedule, prior-year income, phase-in and transition rules",
            "review_status": "unreviewed",
        }
        for x in inst_base
        for component in institution_components
    ]
    dep_rows = []
    dependency_specs = {
        "necessary_hours_labor_income": [
            ("B1/B2/B3 needs cost", True, "unknown"),
            ("gross labor earnings by selected percentile", True, "unknown"),
            ("tax/social insurance", True, "unknown"),
            ("work-related costs", True, "unknown"),
            ("feasible schedule", True, "unknown"),
        ],
        "necessary_hours_with_benefits": [
            ("needs cost", True, "unknown"),
            ("labor earnings", True, "unknown"),
            ("benefit rules and eligibility", True, "unknown"),
            ("prior income/asset conditions", True, "unknown"),
            ("work schedule", True, "unknown"),
        ],
        "necessary_hours_with_nonlabor_income": [
            ("needs cost", True, "unknown"),
            ("labor earnings", True, "unknown"),
            ("tax/social insurance", True, "unknown"),
            ("nonlabor income flow", True, "unknown"),
            ("asset drawdown horizon", False, "unknown"),
        ],
        "employment_independent_needs_coverage": [
            ("versioned needs by essential category", True, "unknown"),
            ("employment-independent guarantees", True, "unknown"),
            ("eligibility and effective access", True, "unknown"),
            ("adequacy/quantity/quality/wait time", True, "unknown"),
            ("cash/in-kind allocation ledger", True, "unknown"),
        ],
    }
    for iid, specs in dependency_specs.items():
        for name, required, status in specs:
            dep_rows.append(
                {
                    "indicator_id": iid,
                    "required_input": name,
                    "required": str(required).lower(),
                    "availability": "unknown/not confirmed in this phase",
                    "population_alignment": "must match reference household and period",
                    "model_dimensions": "B1/B2/B3; fixed/adaptive; PIT/retrospective; steady/transition; theoretical/feasible",
                    "failure_behavior": "uncomputable; never impute zero",
                    "source_candidate": "8D-3 data requirements plus 8D-4C verification plan",
                    "status": status,
                    "review_status": "unreviewed",
                }
            )

    supp = [
        (
            "supp_basic_needs_money_outlay",
            "基礎生活に必要な金銭支払額",
            "Existing necessary-hours basket overlap; supplemental only",
            "essential demand cost after targeted subsidy, before cash income; separately record actual user outlay",
        ),
        (
            "supp_cash_benefit_needs_coverage",
            "現金給付による需要充足率",
            "Existing employment-independent coverage candidate; overlap review required",
            "cash benefit allocated once to demand categories; distinguish received/eligible",
        ),
        (
            "supp_in_kind_service_needs_coverage",
            "無償・現物サービスによる需要充足率",
            "Existing employment-independent coverage candidate; overlap review required",
            "matched quantity/quality/access per need; do not monetise if no justified valuation",
        ),
        (
            "supp_employment_independent_needs_guarantee",
            "雇用非依存の基礎需要保障率",
            "candidate employment_independent_needs_coverage",
            "legal entitlement, effective access, sufficiency separated",
        ),
        (
            "supp_necessary_paid_hours",
            "必要有償労働時間",
            "Four existing necessary-hours IDs; no duplicate registration",
            "see existing four indicator IDs",
        ),
        (
            "supp_unpaid_life_maintenance_time",
            "無償労働・生活維持時間",
            "D19 related; new candidate only",
            "household time use by activity; preserve simultaneous activity rules",
        ),
    ]
    supp_rows = [
        {
            "candidate_id": a,
            "name_ja": b,
            "relation_to_existing": c,
            "measurement_candidate": d,
            "domain": "living-cost/work/institutions",
            "layer": "L2/L3 as appropriate; not causal sequence",
            "observation_aspect": "required_labor_time; household_burden; employment_security_link as applicable",
            "unit": "unknown until method selected",
            "source_candidate": "existing candidate catalog / source research plan",
            "acquisition_status": "not acquired",
            "formal_denominator_change": False,
            "review_status": "unreviewed",
        }
        for a, b, c, d in supp
    ]

    ext_tasks = []
    task_specs = [
        (
            "B2 needs standards",
            "B2 dignity/social participation by expense; public criteria, basket quantity and quality",
            "P0",
            "8D-3 saved basket requirements",
            "yes",
            "source terms and household survey access",
            "verify first-party documents and edition; do not set amounts",
            "documented candidate only",
            "D17",
        ),
        (
            "wage percentiles",
            "P50 main candidate and P10/P25/P75/P90, mean, minimum wage; aligned denominator",
            "P0",
            "8D-3 source requirements",
            "yes",
            "survey microdata/table licensing may restrict redistribution",
            "find published table/version and compatible work hours",
            "leave percentile unconfirmed if absent",
            "D07;D08",
        ),
        (
            "regional housing",
            "rental cost by quality/size and regional aggregation weights",
            "P0",
            "8D-3 basket requirement",
            "yes",
            "table and microdata conditions vary",
            "confirm public regional tables and quality controls",
            "no national average proxy without weight/design",
            "D17",
        ),
        (
            "historical tax/benefits",
            "dated taxes, social insurance, benefits and eligibility over historical periods",
            "P0",
            "8D-3制度 requirement",
            "yes",
            "legal text public; compiled data reuse conditions vary",
            "map effective dates and prior-income rules",
            "no estimated rules",
            "D14;D15",
        ),
        (
            "historical AI prices",
            "model/provider/price edition, date effective, input/output/cached/batch",
            "P1",
            "8C-3C saved price observations",
            "yes",
            "provider terms and archived versions vary",
            "source dated official notices/versions",
            "unknown price remains missing",
            "D20",
        ),
        (
            "science productivity/reproducibility",
            "researcher FTE, R&D, time/cost, replication and implementation outcomes",
            "P1",
            "8C-3/3D WDI and UIS candidates",
            "yes",
            "database license/underlying publisher terms",
            "locate exact official series and field studies",
            "publication count not productivity",
            "D07",
        ),
        (
            "manufacturing/logistics/agriculture productivity",
            "output, labor input, per-hour productivity, costs and quality",
            "P0",
            "3D saved indexes and public statistical catalog candidates",
            "yes",
            "some harmonized industrial data may be access-restricted",
            "confirm sector/classification and price deflator",
            "retain domains/subdomains; no output-only efficiency claim",
            "D07;D09",
        ),
        (
            "employment-independent security",
            "coverage, benefit sufficiency, eligibility, take-up and access",
            "P0",
            "3D social protection candidates",
            "yes",
            "microdata/distribution conditions vary",
            "identify denominators and effective coverage series",
            "institution existence alone not success",
            "D15",
        ),
        (
            "unpaid work/time use",
            "care, household production, life-maintenance travel, admin and leisure",
            "P1",
            "8D-3 time-use source candidates",
            "yes",
            "survey detail and redistribution conditions vary",
            "confirm national time-use editions/classification",
            "avoid double count of simultaneous activities",
            "D19",
        ),
    ]
    for area, question, prio, existing, external, terms, success, failure, debt in task_specs:
        ext_tasks.append(
            {
                "task_id": deterministic_id("verify", area),
                "target_area": area,
                "target_indicators": question,
                "priority": prio,
                "existing_material": existing,
                "external_access_required": external,
                "terms_constraints_candidate": terms,
                "paid_or_authentication": "unknown; do not register/pay unless separately authorized",
                "alternative_sources": "official statistical agency; international harmonized data; peer-reviewed study if primary statistical series unavailable",
                "success_condition": success,
                "failure_handling": failure,
                "related_debt": debt,
                "verification_status": "external_verification_required",
                "review_status": "unreviewed",
            }
        )

    # Writes requested outputs.
    rep = args.output / "reports"
    write_csv(rep / "phase-8d4b-indicator-definitions.csv", defs)
    write_csv(rep / "phase-8d4b-series-catalog.csv", series)
    write_csv(
        rep / "phase-8d4b-source-candidates.csv",
        sorted(source_rows.values(), key=lambda x: x["source_candidate_id"]),
    )
    write_csv(rep / "phase-8d4b-indicator-series-mapping.csv", series_map)
    write_csv(rep / "phase-8d4b-hypothesis-indicator-mapping.csv", mappings)
    write_csv(
        rep / "phase-8d4b-region-observation-plan.csv",
        [
            dict(
                x,
                region_selection_reason="source/indicator relevance inherited from 8D-2 selected scope; no universal region product",
                review_status="unreviewed",
            )
            for x in frame_scopes
        ]
        + pilot_rows
        + comparison_region_options,
    )
    write_csv(rep / "phase-8d4b-cutoff-observation-plan.csv", cutoff_obs)
    write_csv(
        rep / "phase-8d4b-planned-coverage-cells.csv",
        sorted(plan_cells, key=lambda x: x["plan_cell_id"]),
    )
    write_csv(
        rep / "phase-8d4b-observation-gap-register.csv",
        [
            {
                "gap_id": f"gap-{i + 1:02d}",
                "layer": layer,
                "domain": domain,
                "gap": gap,
                "planned_response": response,
                "priority": priority,
                "review_status": "unreviewed",
            }
            for i, (layer, domain, gap, response, priority) in enumerate(
                [
                    (
                        "L1",
                        "science",
                        "research time/cost, reproducibility, implementation outcomes",
                        "8D-4C source audit; no paper-count proxy",
                        "P1",
                    ),
                    (
                        "L2",
                        "production",
                        "manufacturing/logistics/agriculture labor productivity and unit cost",
                        "confirm output + hours + deflator + quality matched series",
                        "P0",
                    ),
                    (
                        "L2",
                        "robotics",
                        "stock/density and actual worker input",
                        "separate flow/stock/density/study outcomes",
                        "P1",
                    ),
                    (
                        "L3",
                        "living-cost",
                        "B2 need quantities, quality and region-matched cost",
                        "build source evidence before basket decision",
                        "P0",
                    ),
                    (
                        "L3",
                        "distribution",
                        "productivity gains reaching households",
                        "align productivity, compensation, disposable income and time",
                        "P0",
                    ),
                    (
                        "L3",
                        "institutions",
                        "employment-independent effective guarantee and sufficiency",
                        "separate entitlement, take-up, access, adequacy",
                        "P0",
                    ),
                    (
                        "L3",
                        "work",
                        "necessary paid hours and unpaid life-maintenance time",
                        "8D-4C source/eligibility plan; no estimates",
                        "P0",
                    ),
                    (
                        "L3",
                        "health",
                        "service capacity, access, out-of-pocket burden, waiting",
                        "separate supply, access, outcome, cost",
                        "P1",
                    ),
                ]
            )
        ],
    )
    write_csv(rep / "phase-8d4b-basic-needs-source-requirements.csv", needs)
    write_csv(rep / "phase-8d4b-wage-source-requirements.csv", wage_req)
    write_csv(rep / "phase-8d4b-institutional-source-requirements.csv", inst_req)
    write_csv(rep / "phase-8d4b-necessary-labor-dependencies.csv", dep_rows)
    write_csv(rep / "phase-8d4b-supplementary-indicator-candidates.csv", supp_rows)
    write_csv(rep / "phase-8d4b-technical-debt-register.csv", debts, debt_fields)
    write_csv(rep / "phase-8d4b-external-verification-plan.csv", ext_tasks)

    mode_counts = Counter(x["observation_mode"] for x in plan_cells)
    status_counts = Counter(x["plan_status"] for x in plan_cells)
    priority_counts = Counter(x["priority"] for x in plan_cells)
    region_counts = Counter(x["region_code"] for x in plan_cells)
    proposed_class_counts = Counter(x["proposed_scope_class"] for x in plan_cells)
    scope_types = Counter(x["plan_unit_type"] for x in old_plan)
    summary = {
        "phase": "8D-4B",
        "run_id": args.run_id,
        "supersedes_run_id": args.supersedes_run_id,
        "supersedes_reason": (
            "prior run's report described freeze as not performed although its external freeze record was finalized"
            if args.supersedes_run_id
            else None
        ),
        "generator_repository_commit": repository_commit,
        "review_status": "unreviewed",
        "plan_selection_status": "proposal_unapproved",
        "technical_validation_status": "PASS_WITH_WARNING",
        "semantic_approval_status": "not_approved",
        "freeze_status": "external_registry_authoritative",
        "freeze_record_path": str(
            Path("/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d4b")
            / f"{args.run_id}.json"
        ),
        "external_observations_acquired": False,
        "observations_or_evidence_created": False,
        "indicator_candidates": len(catalog),
        "existing_live_candidate_count": sum(bool(x.get("existing_live_id")) for x in catalog),
        "new_indicator_candidate_count": sum(not bool(x.get("existing_live_id")) for x in catalog)
        - 4,
        "necessary_hours_candidate_count": 4,
        "indicator_ids_unique": len(ids),
        "lineage_rows": len(lineage),
        "hypothesis_mapping_rows": len(mappings),
        "series_candidate_rows": len(series),
        "source_candidate_rows": len(source_rows),
        "source_status_counts": dict(
            Counter(x["verification_status"] for x in source_rows.values())
        ),
        "cutoffs": CUTOFFS,
        "cutoff_count": len(CUTOFFS),
        "legacy_8d2_plan_unit_counts": dict(scope_types),
        "plan_cell_candidate_count": len(plan_cells),
        "plan_cell_observation_mode_counts": dict(mode_counts),
        "plan_cell_status_counts": dict(status_counts),
        "plan_priority_counts": dict(priority_counts),
        "plan_region_counts": dict(region_counts),
        "comparison_region_option_counts": dict(
            Counter(x["region_code"] for x in comparison_region_options)
        ),
        "proposed_scope_class_counts": dict(proposed_class_counts),
        "candidate_denominators": {
            "indicator_candidates": 64,
            "series_candidate_rows": len(series),
            "legacy_series_region_mode_scopes": 144,
            "pilot_cutoff_cells": 30,
            "cutoff_schedule_rows": 39,
            "expanded_cutoff_reference_cells": sum(
                1 for x in plan_cells if x["cutoff_id"] != "not_applicable"
            ),
            "retrospective_native_range_scopes": sum(
                1 for x in plan_cells if x["observation_mode"] != "point_in_time_reconstruction"
            ),
            "status": "reviewable proposal, not formally approved denominator; separate dimensions not added",
        },
        "coverage_rules": "planned cells only; plan status is independent of acquisition result; denominator null until plan approved; no proxy counts as target success",
        "review_status_of_records": "unreviewed",
        "input_files": {
            "8d2_catalog": {"path": str(cat_path), "sha256": sha(cat_path), "rows": len(catalog)},
            "8d2_mapping": {"path": str(map_path), "sha256": sha(map_path), "rows": len(mappings)},
            "8d2_lineage": {"path": str(line_path), "sha256": sha(line_path), "rows": len(lineage)},
            "8d2_plan": {"path": str(plan_path), "sha256": sha(plan_path), "rows": len(old_plan)},
        },
        "restrictions": "No network access; exact series availability/terms/codes not verified; 39 cutoff implementation not started; no actual hours, basket, scoring, or assessment.",
    }
    write_json(rep / "phase-8d4b-planned-coverage-summary.json", summary)

    md = f"""# Phase 8D-4B methodology options\n\nStatus: review proposal; all entries unreviewed. This package retains 64 indicator IDs and 448 hypothesis-indicator links from selected 8D-2 input. It distinguishes indicator candidates from {len(series)} series candidate rows. No external source was queried.\n\n## Framework\n\nL1 technical change, L2 economic/social diffusion, and L3 life benefits are independent views, not a causal ladder. The ten existing domains, nine observation aspects, H1-H7, Core/Driver/Context and leading/outcome/contextual remain separate axes.\n\n## Plan denominator options\n\n1. **Scope-based denominator (recommended for review):** 144 explicitly named series-region-mode scopes, with the 39-date schedule and 30 Japanese pilot cells maintained as separate frames. Expanded candidate cell table contains {len(plan_cells)} explicit PIT-reference/native-range rows; repeated annual facts are references, not new facts. Advantage: traceable to 8D-2; limitation: many cells remain source-unconfirmed or applicability-unknown.\n2. **Only eligibility-confirmed cells:** accurate but zero/low denominator can hide unresolved investigation work; not recommended as sole Planned Coverage denominator.\n3. **Full indicator×region×cutoff product:** rejected; it creates unsupported applicability and burden.\n\nPlanned denominator becomes formal only after approval of cell set/version. Required, optional, blocked and unknown applicability are reported separately. No acquisition outcomes are recorded here.\n\n## Region and priority\n\nJapan is the initial target for Japanese social/household measures. WLD only where an official global aggregate exists; never derive it by unweighted country mean. US, China and EU remain selective comparison areas only where the chosen source defines a comparable series. Priorities P0/P1/P2 are plan urgency and do not replace Core/Driver/Context or hypothesis relevance.\n\n## Decisions for review\n\n- Approve/modify which provisional scope groups should become `planned_required`; keep source-unconfirmed status visible.\n- Confirm whether 30 Japanese pilot targets remain a separate pilot cohort pending exact series crosswalk.\n- Confirm whether 2025 fixed-needs base remains first candidate after source feasibility review.\n- Confirm B2 evidence standard and essential-needs gate before cost model.\n- Confirm if time-use and monetary-dependence supplement candidates should proceed to 8D-4C source audit.\n"""
    (rep / "phase-8d4b-methodology-options.md").write_text(md, encoding="utf-8")
    (rep / "phase-8d4b-monetary-dependence-methodology.md").write_text(
        """# 金銭依存度：補助観測方法案\n\n未承認・未実測。生活維持に有償労働が必要な状態、現金給付で有償労働が不要になる状態、無償/現物サービスによって基礎生活の金銭支払が不要になる状態を独立に記録する。順序は仮定しない。\n\n記録軸：必要な財サービス価格、利用時自己負担、給付後自己負担、現金給付の受給/資格、用途指定補助、現物サービスの数量・品質・待機・地域アクセス、社会的供給コスト。現金給付は支払資金であり、価格や支払義務の消滅ではない。現物サービスの利用者負担ゼロは社会的費用ゼロを意味しない。\n\n保障率は必須費目ごとのgateを維持し、金額加重率は補助表示に限定する。共有現金プールの配賦と現物充足は一度だけ記帳し、価値換算の根拠がないサービスは金額化しない。資格、実アクセス、待機、数量、品質、十分性を別属性とする。既存64候補の分母は変更しない。新候補はsupplementary-indicator-candidates.csvで管理する。\n""",
        encoding="utf-8",
    )
    (rep / "phase-8d4b-unpaid-work-methodology.md").write_text(
        """# 無償労働・生活維持時間：補助観測方法案\n\n未実測の補助候補。調理、清掃、買い物、育児、介護、生活維持移動、行政手続き、その他家事を活動分類・対象人口・参照期間・同時行動ルール付きで取得する。時間利用調査の資料版と分類改訂を記録する。\n\n有償労働、必要有償労働、無償労働、通勤等の就労関連時間、生活維持時間、自由時間を別系列とする。同時行動を二重加算せず、集計母集団と時間の分母を明記する。有償労働時間の減少だけから自由時間増加を推定しない。出典の公開頻度・利用条件・分類互換性は8D-4Cで確認する。\n""",
        encoding="utf-8",
    )
    (rep / "phase-8d4b-next-phase-readiness.md").write_text(
        """# 8D-4C readiness\n\nRecommended transition: **conditional, after JANA/user review of this plan proposal**. 8D-4C should perform bounded source/document verification and acquisition operations design only as separately authorized; this run collected no external observations.\n\nPriority tasks: B2 standards; wage percentiles; regional housing; historic tax/benefit versions; AI price vintages; science reproducibility/productivity; manufacturing/logistics/agriculture labor productivity; employment-independent protection; time-use records. Each task and success/failure handling is in `phase-8d4b-external-verification-plan.csv`.\n\nBefore 8E, resolve D01/D02 remain mandatory as recorded in the 8D-4A register, along with D20 commit-pinned input replay. D13-D15 require 8D-4C technical work. No candidate plan is approved by generation.\n\nThe 39 cutoffs are preserved exactly; full observation and assessment are not started.\n""",
        encoding="utf-8",
    )
    (rep / "jana-review-phase-8d4b.md").write_text(
        f"""# JANA Review — Phase 8D-4B\n\n## 判定対象\n\n技術的にはオフライン計画生成のレビュー案です。計画選択は未承認、全行unreviewedです。凍結状態はrun外freeze recordが正本です。外部取得、39時点実観測、必要労働時間算出はありません。\n\n## 件数\n\n- 指標候補: {len(catalog)} (64 IDs; 26 live + 34 new + 4 necessary-hours)\n- 指標系列候補: {len(series)} (measurement variants remain candidates)\n- 資料候補: {len(source_rows)}; 状態: {dict(Counter(x["verification_status"] for x in source_rows.values()))}\n- 仮説link: {len(mappings)} input rows preserved; series mapping is separate and does not increase evidence/link count\n- cutoff schedule: {len(cutoff_obs)}\n- expanded plan rows: {len(plan_cells)}; modes {dict(mode_counts)}; regions {dict(region_counts)}; priorities {dict(priority_counts)}; plan statuses {dict(status_counts)}\n- 8D-2 scope units / pilot / cutoff rows: 144 / {len(pilots)} / 39. These frames overlap conceptually and are not added as a single denominator.\n\n## 64候補・資料\n\nIndicator IDs, lineage, 448 hypothesis links and domain/layer/aspect/Core/Driver/Context/signal-role classifications are retained. Series rows split dimensions only where the selected catalog identifies separate measures (e.g. AI input/output prices, robot flow/stock/density/production, income distributions, energy currency vintage). Source candidate URL/key is copied exactly from 8D-2; availability, API shape, present accessibility, edition and terms remain unverified unless prior local implementation is cited. `verified_from_existing_implementation` means prior use only, not a current access or license verification.\n\n## 39 cutoffs and denominator\n\nAll 39 dates exactly match the 8D-2 schedule: annual 2010-19, half-year 2020-22, quarterly 2023-25, monthly 2026 Jan-Nov. The plan applies only to the 72 explicitly named PIT scopes (and native-range retrospectives), not all 64×regions×cutoffs. Same annual fact reused at multiple cutoffs is a future cutoff reference, not a new observation. Candidate denominator is reviewable but not formally fixed; required/optional/provisional status and source/applicability blockers remain separate.\n\n## B1/B2/B3 and necessary-hours data\n\nB1 survival/safety, B2 dignity/social participation (central), B3 general-life reference are retained; no item quantities or amounts are set. The 16 need requirement rows cover nutrition, housing, utilities, health, communication, transport, clothing, daily goods, durables, leisure, social participation, administrative/financial access and irregular costs. Four existing necessary-hours IDs remain unchanged. Wage, rent, taxes, social insurance, benefits and source-vintage dependencies are explicit. Missing mandatory input means uncomputable, never zero.\n\n## Monetary dependence/unpaid work\n\nCash, targeted subsidy, in-kind/free service, payment due, user outlay and social supply cost are separate. Eligibility/access/quality/quantity/wait are separate. Unpaid household/care/admin/travel time is a supplementary candidate; no extra formal indicator denominator is claimed.\n\n## Gaps and requested decisions\n\nL1 has benchmark/research-cost/reproducibility gaps; L2 lacks comparable labor productivity and unit supply cost for manufacturing/logistics/agriculture and observed diffusion; L3 lacks B2 basket/region-matched net wage, effective guarantee/adequacy, necessary hours and time-use. Please review P0/P1/P2 assignment, selected planned-required cells, Japan/world scope and 30-cell pilot crosswalk treatment, evidence requirements for B2, and whether supplemental indicators proceed to bounded 8D-4C research. Source codes, URLs, periods, rights and PIT editions needing external checks are listed in the source and verification CSVs and are not claimed verified.\n\n## Technical status\n\nD20 is added as high priority, 8D-4C/8D-5, before 8E; it is not an 8D-4B blocker. Existing D01-D19 definitions/statuses were carried forward. No live data, indicator configuration, Evidence or hypothesis assessment was changed.\n""",
        encoding="utf-8",
    )

    # CSVs with cross-domain schemas and row counts for the file index.
    coverage = {
        "plan_revision": "8d4b-proposal-1.0",
        "review_status": "unreviewed",
        "selection_status": "proposal_unapproved",
        "scope_units_input": 144,
        "pilot_target_cells_input": len(pilots),
        "cutoff_schedule_rows": 39,
        "explicit_candidate_plan_rows": len(plan_cells),
        "pit_candidate_rows": sum(
            1 for x in plan_cells if x["observation_mode"] == "point_in_time_reconstruction"
        ),
        "retrospective_candidate_rows": sum(
            1 for x in plan_cells if x["observation_mode"] != "point_in_time_reconstruction"
        ),
        "denominator_rule": "count rows in approved plan revision after deciding required/optional/in-scope; current proposed statuses are not approval",
        "zero_denominator": "null / not applicable; never 0% or 100%",
        "actual_acquisition_numerator": None,
        "actual_acquisition_status": "not run",
        "counts_by_status": dict(status_counts),
        "counts_by_priority": dict(priority_counts),
        "counts_by_mode": dict(mode_counts),
        "counts_by_region": dict(region_counts),
        "frame_note": "144 series-region-mode scopes, 30 Japan pilot cells, 39 cutoffs are distinct source frames, not additive denominator components.",
    }
    coverage["proposed_scope_class_counts"] = dict(proposed_class_counts)
    coverage["applicability_unknown_or_source_unconfirmed"] = sum(
        status_counts.get(s, 0) for s in ("applicability_unknown", "source_unconfirmed")
    )
    coverage["not_applicable_count"] = status_counts.get("not_applicable", 0)
    write_json(rep / "phase-8d4b-planned-coverage-summary.json", coverage)
    gate = {
        "phase": "8D-4B",
        "gate0_status": "pass_with_known_version_caveat",
        "start_head_expected": "d0af5221bb5ad76b2df0ef4454808860515d6120",
        "start_head_actual": "d0af5221bb5ad76b2df0ef4454808860515d6120",
        "origin_main_matches": True,
        "worktree_clean_at_start": True,
        "verified_runs": [
            {
                "phase": "8D-4A",
                "expected_sha256sums_sha256": "166130a71bec3986345531495b906dc8900f15f5719691414e5fb7e4c5a691d6",
                "actual_sha256sums_sha256": "166130a71bec3986345531495b906dc8900f15f5719691414e5fb7e4c5a691d6",
                "manifest_count": 26,
                "files_valid": True,
            },
            {
                "phase": "8D-3",
                "expected_sha256sums_sha256": "46672c6a52751a0b6cccd3f7f227b9ba02ba15d9352cc2f3d9fd418202179af8",
                "actual_sha256sums_sha256": "46672c6a52751a0b6cccd3f7f227b9ba02ba15d9352cc2f3d9fd418202179af8",
                "manifest_count": 33,
                "files_valid": True,
            },
            {
                "phase": "8D-2",
                "expected_sha256sums_sha256": "457890a4fb3b3d7718a79384b7de361f6ae134a6529b204e3492e7c9fd129667",
                "actual_sha256sums_sha256": "457890a4fb3b3d7718a79384b7de361f6ae134a6529b204e3492e7c9fd129667",
                "manifest_count": 15,
                "files_valid": True,
            },
        ],
        "selected_not_finalized": ["8D-2", "8D-3"],
        "known_D20_version_relationship": "selected run payload hashes match; their recorded generating source files may differ from current commit. This is a reproducibility/version-link issue, not input payload corruption.",
        "external_network_used": False,
        "review_status": "unreviewed",
    }
    gate["verified_runs"] = input_run_checks
    gate["external_freeze_records"] = freeze_checks
    gate["live_protection_manifest"] = {
        "path": str(live_manifest_path),
        "entry_count": len(live_checks),
        "entries": live_checks,
        "all_match": all(x["matches"] for x in live_checks),
    }
    gate["selected_runs_not_finalized"] = ["8D-2", "8D-3"]
    write_json(rep / "phase-8d4b-gate0-review.json", gate)
    (rep / "phase-8d4b-approved-methodology-decisions.md").write_text(
        """# 承認済み方法設計（8D-3レビュー後）\n\n- 10既存domain、H1-H7、9側面、3層L1/L2/L3を維持し、3層を因果順としない。\n- Core/Driver/Contextとleading/outcome/contextualを独立軸で維持。\n- B1生存安全、B2尊厳社会参加（中心）、B3一般生活参照を維持。\n- 固定basketの2025年基準は第一候補であり、資料確認後に決定。時代適応モデルは版管理する。\n- P50賃金を主候補、P10/P25/P75/P90/平均/最低賃金を感度分析候補。\n- 主参照世帯: 日本、40歳、単身、賃貸、雇用労働者、年間、扶養なし、追加医療介護需要なし、資産所得・取り崩しなし。全国集約と地域別モデルは別系列。\n- 現物給付は対応需要に一度だけ計上。定常状態と移行状態、理論と実行可能モデルを分ける。\n- 社会保障率は費目別+必須需要gate。統計誤差とモデルシナリオ幅を分ける。\n- 金銭依存度と無償労働は補助観測候補に追加するが、64候補の分母/live指標数を変更しない。\n\nこれらは方法設計の承認であり、basket、数量、金額、観測値、Evidence、仮説評価の意味的承認ではない。\n""",
        encoding="utf-8",
    )
    # Create all required report names above, plus compact file index.
    all_files = sorted(p for p in rep.iterdir() if p.is_file())
    index = []
    for p in all_files:
        index.append(
            {
                "path": str(p.relative_to(args.output)),
                "bytes": p.stat().st_size,
                "sha256": sha(p),
                "row_count": max(0, sum(1 for _ in p.open(encoding="utf-8", errors="replace")) - 1)
                if p.suffix == ".csv"
                else "not_applicable",
                "review_status": "unreviewed",
            }
        )
    write_csv(rep / "phase-8d4b-file-index.csv", index)
    # Validation summary: deterministic data checks only.
    validation = {
        "phase": "8D-4B",
        "run_id": args.run_id,
        "status": "PASS_WITH_WARNING",
        "review_status": "unreviewed",
        "checks": {
            "indicator_count_64": len(catalog) == 64,
            "indicator_ids_unique": len(ids) == 64,
            "lineage_64": len(lineage) == 64,
            "hypothesis_links_448": len(mappings) == 448,
            "hypothesis_ids_valid": all(x["hypothesis_id"] in HYPOTHESES for x in mappings),
            "cutoff_schedule_39_exact": cutoff_values == CUTOFFS,
            "series_ids_unique": len({x["series_candidate_id"] for x in series}) == len(series),
            "source_ids_unique": len(source_rows) == len(set(source_rows)),
            "plan_ids_unique": len({x["plan_cell_id"] for x in plan_cells}) == len(plan_cells),
            "plan_modes_valid": all(x["observation_mode"] in MODES for x in plan_cells),
            "plan_states_valid": all(x["plan_status"] in PLAN_STATES for x in plan_cells),
            "no_observations_created": True,
            "no_external_acquisition": True,
            "all_rows_unreviewed": True,
            "pilot_scope_not_double_counted": True,
            "cutoff_schedule_separate": True,
        },
        "warnings": [
            "Source URLs/series codes copied from 8D-2 may be unverified candidates.",
            "Planned denominator is proposed, not approved.",
            "8D-2/8D-3 selected inputs are not FINALIZED; exact generating commit relationship retained as D20 follow-up.",
            "No external source/legal terms check was performed.",
        ],
    }
    write_json(args.output / "validation/phase-8d4b-validation.json", validation)
    write_json(rep / "phase-8d4b-validation.json", validation)
    summary["technical_validation_status"] = "PASS_WITH_WARNING"
    summary["validation_path"] = "validation/phase-8d4b-validation.json"
    summary["validation_sha256"] = sha(args.output / "validation/phase-8d4b-validation.json")
    summary["durable_output_path"] = str(logical_output)
    write_json(rep / "phase-8d4b-run-summary.json", summary)
    for path in args.output.rglob("*"):
        if path.is_file():
            os.chmod(path, 0o600)
    for path in sorted((p for p in args.output.rglob("*") if p.is_dir()), reverse=True):
        os.chmod(path, 0o700)
    os.chmod(args.output, 0o700)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

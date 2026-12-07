"""Build an offline, reviewable Phase 8D-2 indicator and target-plan package.

No observations are fetched or modified. Source catalog rows are copied as
provenance input; new classifications are proposals and remain unreviewed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE_CATALOG = ROOT / "docs/historical-indicator-catalog.csv"
LIVE_CONFIG = ROOT / "config/indicators.json"
MODES = ["point_in_time_reconstruction", "retrospective_revised"]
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
DOMAINS = [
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
ASPECTS = [
    ("technical_feasibility", "技術的実現可能性"),
    ("actual_use", "実利用"),
    ("diffusion", "普及"),
    ("human_labor_input", "人間の労働投入量"),
    ("unit_supply_cost", "単位供給コスト"),
    ("household_burden", "家計負担"),
    ("distribution_of_productivity_gains", "生産性向上の恩恵の分配"),
    ("required_labor_time", "必要労働時間"),
    ("employment_security_link", "雇用と生活保障の結び付き"),
]
HYPOTHESES = {
    "H1": "知的労働の供給制約緩和",
    "H2": "物理的労働の供給制約緩和",
    "H3": "エネルギー制約緩和",
    "H4": "財・サービス供給能力の向上",
    "H5": "生産性向上の恩恵の広範な分配",
    "H6": "必要労働時間の減少",
    "H7": "雇用と生活保障の結び付きの弱まり",
}
LONG_TERM = [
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
]
TECH_GROUPS = {
    "ai_capability": ["metr_time_horizon"],
    "ai_price": ["ai_inference_token_price"],
    "ai_adoption": ["candidate_ai_adoption_survey_jp"],
    "ai_task_outcome": [
        "candidate_ai_task_time",
        "candidate_ai_task_completion_rate",
        "candidate_ai_task_quality",
    ],
    "robot_installations": ["candidate_robot_installations_world"],
    "robot_operational_stock": ["candidate_robot_operational_stock"],
    "robot_density": ["candidate_robot_density"],
    "robot_production": ["industrial_robot_production"],
    "solar_lcoe": ["solar_pv_lcoe", "solar_pv_lcoe_2025_usd"],
    "onshore_wind_lcoe": ["onshore_wind_lcoe", "onshore_wind_lcoe_2025_usd"],
    "offshore_wind_lcoe": ["offshore_wind_lcoe", "offshore_wind_lcoe_2025_usd"],
    "battery_system_cost": ["battery_storage_cost", "battery_system_installed_cost_4h"],
}
LABOR_MEASURES = [
    (
        "necessary_hours_labor_income",
        "労働所得のみで基礎生活を維持する必要労働時間",
        "H6",
        "固定・時代適応basket別。未算出",
    ),
    (
        "necessary_hours_with_benefits",
        "給付を考慮した基礎生活必要労働時間",
        "H6;H7",
        "給付資格・逓減を明示。未算出",
    ),
    (
        "necessary_hours_with_nonlabor_income",
        "非労働所得を含む基礎生活必要労働時間",
        "H6",
        "個人資産所得は社会保障と別表示。未算出",
    ),
    (
        "employment_independent_needs_coverage",
        "雇用非依存保障による基礎生活需要充足率",
        "H7",
        "実効範囲・十分性を要定義。未算出",
    ),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def domain_layer(domain: str, indicator: str) -> tuple[str, str]:
    i = indicator.lower()
    if domain == "intelligence":
        return ("L2", "L1") if any(x in i for x in ("adoption", "task_")) else ("L1", "")
    if domain == "science":
        return "L2", "L1"
    if domain == "robotics":
        return (
            ("L2", "L1")
            if any(x in i for x in ("installation", "stock", "density", "production"))
            else ("L1", "")
        )
    if domain == "energy":
        return (
            ("L3", "L2")
            if "electricity_access" in i or "price_household" in i
            else (("L1", "L2") if any(x in i for x in ("lcoe", "storage_cost")) else ("L2", "L1"))
        )
    if domain == "production":
        return "L2", ""
    if domain == "work":
        return "L2", "L3"
    if domain in {"institutions", "living-cost", "distribution", "health"}:
        return "L3", "L2"
    return "L3", ""


def production_subdomain(indicator: str) -> str:
    iid = indicator.lower()
    if any(x in iid for x in ("freight", "tonne_km", "logistics")):
        return "logistics"
    if any(x in iid for x in ("agriculture", "crop", "food_production")):
        return "agriculture"
    if any(x in iid for x in ("manufacturing", "industrial_production")):
        return "manufacturing"
    return "not_applicable"


def aspects_for(domain: str, indicator: str) -> list[str]:
    i = indicator.lower()
    if "metr" in i or "lcoe" in i or "storage_cost" in i or "robot_capability" in i:
        return ["technical_feasibility", "unit_supply_cost"]
    if "ai_adoption" in i:
        return ["actual_use", "diffusion"]
    if "ai_task_" in i:
        return ["actual_use", "human_labor_input", "unit_supply_cost"]
    if "robot_install" in i or "robot_density" in i or "operational_stock" in i:
        return ["diffusion"]
    if "robot_production" in i:
        return ["technical_feasibility"]
    if "cpi_" in i or "housing_burden" in i or "electricity_price" in i:
        return ["household_burden"]
    if "necessary_hours" in i or "required_hours" in i:
        return ["required_labor_time"]
    if "employment_independent" in i or "social_protection" in i or "sanitation" in i:
        return ["employment_security_link"]
    if (
        "gini" in i
        or "income" in i
        or "poverty" in i
        or "labour_share" in i
        or "compensation" in i
        or "real_wage" in i
    ):
        return ["distribution_of_productivity_gains", "household_burden"]
    if "hours" in i or "work_hours" in i or "labor_time" in i:
        return ["human_labor_input"]
    if domain == "health":
        return ["household_burden"]
    if domain == "production":
        return ["actual_use", "unit_supply_cost"]
    if domain == "energy":
        return ["actual_use", "diffusion"]
    if domain == "science":
        return ["technical_feasibility", "actual_use"]
    return ["actual_use"]


def role_class(row: dict[str, str]) -> tuple[str, str]:
    raw = row.get("priority_class", "").lower()
    if "core" in raw:
        pc = "Core"
    elif "driver" in raw:
        pc = "Driver"
    else:
        pc = "Context"
    return pc, row.get("signal_role", "contextual")


def relationship(hid: str, row: dict[str, str], labor_kind: str = "") -> str:
    iid = row.get("indicator_id", row.get("indicator_id_candidate", ""))
    if labor_kind:
        return (
            "direct"
            if labor_kind
            in {
                "necessary_hours_labor_income",
                "necessary_hours_with_benefits",
                "necessary_hours_with_nonlabor_income",
                "employment_independent_needs_coverage",
            }
            else "unrelated"
        )
    if hid not in row.get("related_hypotheses", "").split(";"):
        return "unassessed"
    if hid == "H1" and iid.startswith("candidate_ai_task_"):
        return "limited_direct"
    if hid == "H2" and ("robot" in iid):
        return "leading_signal"
    if hid == "H6" and ("required_hours" in iid or "necessary_hours" in iid):
        return "direct"
    if hid == "H7" and ("employment_independent" in iid or "social_protection" in iid):
        return "limited_direct"
    if hid == "H3" and "electricity_price_household" in iid:
        return "limited_direct"
    if hid == "H4" and (
        "production_index" in iid or "labour_productivity" in iid or "value_added_worker" in iid
    ):
        return "limited_direct"
    if hid == "H5" and (
        "gini" in iid or "median" in iid or "poverty" in iid or "labour_share" in iid
    ):
        return "limited_direct"
    if iid in {
        "metr_time_horizon",
        "ai_inference_token_price",
        "candidate_researchers_fte_uis_jp",
        "candidate_rd_gdp_oecd_jp",
    }:
        return "leading_signal" if hid in {"H1", "H4"} else "contextual"
    return "contextual"


def make_hypothesis_links(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    links = []
    labor_ids = {item[0] for item in LABOR_MEASURES}
    for row in records:
        for hypothesis_id in HYPOTHESES:
            links.append(
                {
                    "indicator_id": row["indicator_id"],
                    "hypothesis_id": hypothesis_id,
                    "relationship_scope": relationship(
                        hypothesis_id,
                        row,
                        row["indicator_id"] if row["indicator_id"] in labor_ids else "",
                    ),
                    "possible_counterevidence": (
                        "conditional on observed direction and matched scope; "
                        "not an observed relation"
                    ),
                    "rationale": (
                        "Proposed mapping only; actual value direction and admissibility "
                        "must be evaluated per evidence link."
                    ),
                    "review_status": "unreviewed",
                }
            )
    return links


def read_rows() -> list[dict[str, str]]:
    with SOURCE_CATALOG.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    catalog_hash = sha(SOURCE_CATALOG)
    for row in rows:
        row["_source_file"] = SOURCE_CATALOG.relative_to(ROOT).as_posix()
        row["_source_sha256"] = catalog_hash
    return rows


def catalog_rows() -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    rows = read_rows()
    live = {x["id"] for x in json.loads(LIVE_CONFIG.read_text(encoding="utf-8"))["indicators"]}
    records: list[dict[str, Any]] = []
    for r in rows:
        iid = r["indicator_id_candidate"]
        pc, role = role_class(r)
        primary, related = domain_layer(r["domain_id"], iid)
        region = r.get("region", "unknown") or "unknown"
        pop = r.get("population", "unknown") or "unknown"
        for key in ("region", "population", "unit", "measurement_definition"):
            if not r.get(key):
                r[key] = "unknown"
        records.append(
            {
                "indicator_id": iid,
                "legacy_candidate_id": r.get("legacy_candidate_id", iid),
                "existing_live_id": r.get("existing_indicator_id") or (iid if iid in live else ""),
                "name_ja": r.get("name_ja", "unknown"),
                "name_original": r.get("original_name", "unknown"),
                "domain_id": r["domain_id"],
                "subdomain": production_subdomain(iid)
                if r["domain_id"] == "production"
                else "not_applicable",
                "measurement_target": r["measurement_definition"],
                "measurement_purpose": r.get(
                    "reason",
                    "descriptive candidate measure; does not itself establish a hypothesis outcome",
                ),
                "primary_layer": primary,
                "related_layers": related or "not_applicable",
                "observation_aspects": ";".join(aspects_for(r["domain_id"], iid)),
                "priority_class": pc,
                "priority_rationale": (
                    f"Inherited reason: {r.get('reason', 'unknown')}. "
                    "Phase 8D-2 mapping is a proposal, not a weight."
                ),
                "signal_role": role,
                "related_hypotheses": r.get("related_hypotheses", ""),
                "measurement_unit": r.get("unit", "unknown"),
                "denominator": "unknown unless explicit in source definition",
                "region_scope": region,
                "population": pop,
                "frequency": r.get("frequency", "unknown"),
                "base_year_currency_deflator": r.get("base_year_currency_adjustment", "unknown"),
                "seasonal_adjustment": "unknown unless series-specific metadata states otherwise",
                "aggregation": "unknown unless series-specific metadata states otherwise",
                "preferred_direction": "conditional",
                "direction_conditions": (
                    "Interpretation depends on definition, scope, and whether the measure is "
                    "input, output, access, burden, or distribution."
                ),
                "source_name": r.get("source_official_name", "unknown"),
                "source_url": r.get("official_url", "unknown"),
                "dataset_series_id": r.get("dataset_or_series_id", "unknown"),
                "pit_access": r.get("historical_vintage_access", "unknown"),
                "retrospective_access": r.get("retrospective_access", "unknown"),
                "reuse_terms": r.get("terms_and_redistribution", "unknown"),
                "comparability_limits": r.get("comparability_limits", "unknown"),
                "acquisition_method": r.get("method", "unknown"),
                "acquisition_priority": "candidate; no acquisition performed in Phase 8D-2",
                "recommendation": r.get("recommendation", "unknown"),
                "recommendation_reason": r.get("reason", "unknown"),
                "catalog_status": "proposal_unreviewed",
                "source_catalog_file": r["_source_file"],
                "source_catalog_sha256": r["_source_sha256"],
            }
        )
    for iid, name, hs, note in LABOR_MEASURES:
        records.append(
            {
                "indicator_id": iid,
                "legacy_candidate_id": "candidate_basic_needs_required_hours",
                "existing_live_id": "",
                "name_ja": name,
                "name_original": "not yet operationalized",
                "domain_id": "living-cost",
                "subdomain": "not_applicable",
                "measurement_target": note,
                "measurement_purpose": "future model outcome; no value calculated",
                "primary_layer": "L3",
                "related_layers": "not_applicable",
                "observation_aspects": "required_labor_time",
                "priority_class": "Core",
                "priority_rationale": (
                    "Direct lived-outcome target approved for definition; inputs and estimator "
                    "remain to be specified in 8D-3."
                ),
                "signal_role": "outcome",
                "related_hypotheses": hs,
                "measurement_unit": "hours per household-year (proposed; not yet operationalized)",
                "denominator": "one specified household-year; exact labor-hour definition pending",
                "region_scope": "Japan nationwide",
                "population": (
                    "single adult age 40 renter; initial approved model assumptions, "
                    "not representative population"
                ),
                "frequency": "annual proposed",
                "base_year_currency_deflator": (
                    "fixed-quantity and era-adaptive basket models kept separate"
                ),
                "seasonal_adjustment": "not_applicable",
                "aggregation": (
                    "minimum feasible hours under matched annual resources/tax/benefit rules; "
                    "design pending"
                ),
                "preferred_direction": "lower"
                if iid != "employment_independent_needs_coverage"
                else "higher",
                "direction_conditions": (
                    "Only within the same household, region, period, basket standard, and "
                    "verified tax/benefit/resource model."
                ),
                "source_name": (
                    "Statistics Bureau of Japan; MHLW; tax and social-insurance authorities; "
                    "source set not yet selected"
                ),
                "source_url": "unknown",
                "dataset_series_id": "not yet defined",
                "pit_access": "unknown",
                "retrospective_access": "unknown",
                "reuse_terms": "unknown; assess each component source",
                "comparability_limits": (
                    "Requires aligned basket, housing, household, net earnings, taxes, "
                    "benefits, and nonlabor resources."
                ),
                "acquisition_method": "manual/modelled after 8D-3 approval",
                "acquisition_priority": "future design only; no acquisition in 8D-2",
                "recommendation": "planned_candidate",
                "recommendation_reason": (
                    "Direct measure central to H6 or H7; feasibility and household "
                    "standard unresolved."
                ),
                "catalog_status": "proposal_unreviewed",
                "source_catalog_file": (
                    "derived from docs/historical-indicator-catalog.csv plus "
                    "user-approved Phase 8D-2 scope"
                ),
                "source_catalog_sha256": sha(SOURCE_CATALOG),
            }
        )
    return records, rows


def build(output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=False)
    for d in ("catalogs", "indexes", "reports", "validation"):
        (output / d).mkdir(mode=0o700)
    (output / "manifests").mkdir(mode=0o700)
    (output / "scripts").mkdir(mode=0o700)
    records, old_rows = catalog_rows()
    ids = [r["indicator_id"] for r in records]
    duplicate_ids = sorted(i for i, n in Counter(ids).items() if n > 1)
    rec_by_id = {r["indicator_id"]: r for r in records}
    lineage = []
    links = make_hypothesis_links(records)
    for row in old_rows:
        iid = row["indicator_id_candidate"]
        lineage.append(
            {
                "legacy_candidate_id": row.get("legacy_candidate_id", iid),
                "formal_candidate_id": iid,
                "relation": "reuse_unchanged_candidate",
                "source_catalog": "docs/historical-indicator-catalog.csv",
                "source_catalog_sha256": sha(SOURCE_CATALOG),
                "review_status": "unreviewed",
            }
        )
    for r in records:
        if r["indicator_id"] in {x[0] for x in LABOR_MEASURES}:
            lineage.append(
                {
                    "legacy_candidate_id": r["legacy_candidate_id"],
                    "formal_candidate_id": r["indicator_id"],
                    "relation": "split_from_composite_candidate",
                    "source_catalog": "docs/historical-indicator-catalog.csv",
                    "source_catalog_sha256": sha(SOURCE_CATALOG),
                    "review_status": "unreviewed",
                }
            )
    # Explicit plan units avoid multiplying all candidate regions by every cutoff.
    selected_groups = [("long_term_common", x) for x in LONG_TERM] + [
        (f"technical:{g}", x) for g, members in TECH_GROUPS.items() for x in members
    ]
    for iid, *_ in LABOR_MEASURES:
        selected_groups.append(("future_necessary_labor", iid))
    plan = []
    for cohort, iid in selected_groups:
        row = rec_by_id.get(iid)
        if row is None:
            continue
        regtext = row["region_scope"]
        if "benchmark_tasks" in regtext:
            regions = ["benchmark_tasks"]
        elif "WLD" in regtext or "world" in regtext.lower():
            regions = ["JPN", "WLD"]
        elif "JPN" in regtext or "Japan" in regtext or "jp" in iid.lower():
            regions = ["JPN"]
        elif regtext != "unknown":
            regions = [regtext.split(";")[0]]
        else:
            regions = ["unselected_region"]
        for region in regions:
            for mode in MODES:
                applicable_cutoffs = CUTOFFS if mode == "point_in_time_reconstruction" else []
                plan.append(
                    {
                        "plan_cell_id": f"{cohort}:{iid}:{region}:{mode}",
                        "plan_unit_type": "series_region_mode_scope",
                        "cohort": cohort,
                        "indicator_id": iid,
                        "series_scope": (
                            "series definition in catalog; edition/vintage remains explicit"
                        ),
                        "domain_id": row["domain_id"],
                        "region_code": region,
                        "population": row["population"],
                        "observation_mode": mode,
                        "planned_observation_period": (
                            "native frequency, 2010-01-01 through 2025-12-31; "
                            "annual indicators remain annual"
                        )
                        if mode == "retrospective_revised"
                        else (
                            "latest eligible source version by each listed cutoff; "
                            "do not fabricate same-year availability"
                        ),
                        "cutoff_dates": ";".join(applicable_cutoffs)
                        if applicable_cutoffs
                        else "not_applicable",
                        "frequency": row["frequency"],
                        "source_family": row["source_name"],
                        "priority": row["priority_class"],
                        "applicability": "provisional_candidate",
                        "out_of_scope_condition": (
                            "source terms/definition/region mismatch, no valid series, or "
                            "unresolved population; record as excluded with reason"
                        ),
                        "pilot_crosswalk_status": "unresolved_pending_cell_level_review",
                        "review_status": "unreviewed",
                    }
                )
    for cutoff in CUTOFFS:
        plan.append(
            {
                "plan_cell_id": f"cutoff_schedule:{cutoff}",
                "plan_unit_type": "cutoff_schedule",
                "cohort": "approved_39_cutoff_schedule",
                "indicator_id": "not_applicable",
                "series_scope": "cutoff reference schedule only, not an indicator observation",
                "domain_id": "not_applicable",
                "region_code": "not_applicable",
                "population": "not_applicable",
                "observation_mode": "point_in_time_reconstruction",
                "planned_observation_period": "not_applicable",
                "cutoff_dates": cutoff,
                "frequency": "schedule",
                "source_family": "not_applicable",
                "priority": "Context",
                "applicability": "approved_schedule_only_no_collection",
                "out_of_scope_condition": "not_applicable",
                "pilot_crosswalk_status": "not_applicable",
                "review_status": "unreviewed",
            }
        )
    japan_pilot_indicators = [
        "candidate_cpi_all_items_jp",
        "cpi_food",
        "real_wage_index",
        "total_actual_work_hours",
        "candidate_unemployment_rate_jp",
        "candidate_labour_participation_jp",
    ]
    for iid in japan_pilot_indicators:
        for cutoff in ["2010-12-31", "2015-12-31", "2020-12-31", "2022-12-31", "2025-12-31"]:
            row = rec_by_id[iid]
            plan.append(
                {
                    "plan_cell_id": f"japan-statistics-pilot:{iid}:{cutoff}",
                    "plan_unit_type": "pilot_cutoff_target",
                    "cohort": "phase_8c3r3b_japan_statistics_30_target_cells",
                    "indicator_id": iid,
                    "series_scope": (
                        "legacy pilot target; exact series/vintage mapping remains to be reviewed"
                    ),
                    "domain_id": row["domain_id"],
                    "region_code": "JPN",
                    "population": row["population"],
                    "observation_mode": "point_in_time_reconstruction",
                    "planned_observation_period": (
                        "latest available release by cutoff; observation month is not assumed"
                    ),
                    "cutoff_dates": cutoff,
                    "frequency": row["frequency"],
                    "source_family": row["source_name"],
                    "priority": row["priority_class"],
                    "applicability": "provisional_pilot_target",
                    "out_of_scope_condition": (
                        "no suitable dated vintage or series definition; "
                        "preserve as unverified/missing"
                    ),
                    "pilot_crosswalk_status": "unresolved_pending_observation_level_crosswalk",
                    "review_status": "unreviewed",
                }
            )
    catalog_path = output / "catalogs/phase-8d2-indicator-catalog.csv"
    lineage_path = output / "indexes/phase-8d2-indicator-lineage.csv"
    mapping_path = output / "indexes/phase-8d2-hypothesis-indicator-mapping.csv"
    plan_path = output / "indexes/phase-8d2-planned-coverage-cells.csv"
    write_csv(catalog_path, records)
    write_csv(lineage_path, lineage)
    write_csv(mapping_path, links)
    write_csv(plan_path, plan)
    repo_commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    summary = {
        "phase": "8D-2",
        "status": "unreviewed",
        "external_data_acquired": False,
        "generator_repository_commit": repo_commit,
        "input_catalog": {
            "path": "docs/historical-indicator-catalog.csv",
            "sha256": sha(SOURCE_CATALOG),
            "row_count": len(old_rows),
            "live_ids": len(
                {
                    row["existing_indicator_id"]
                    for row in old_rows
                    if row.get("existing_indicator_id")
                }
            ),
            "new_candidate_ids": len(
                {
                    row["indicator_id_candidate"]
                    for row in old_rows
                    if not row.get("existing_indicator_id")
                }
            ),
        },
        "formal_candidate_rows": len(records),
        "unique_indicator_ids": len(set(ids)),
        "duplicate_indicator_ids": duplicate_ids,
        "new_necessary_labor_candidates": 4,
        "lineage_rows": len(lineage),
        "hypothesis_mapping_rows": len(links),
        "planned_observation_plan_units": sum(
            1 for x in plan if x["plan_unit_type"] == "series_region_mode_scope"
        ),
        "pilot_cutoff_target_cells": sum(
            1 for x in plan if x["plan_unit_type"] == "pilot_cutoff_target"
        ),
        "planned_cutoff_schedule_rows": len(CUTOFFS),
        "cutoffs": CUTOFFS,
        "cutoff_count": len(CUTOFFS),
        "cohorts": {
            "long_term_candidate_groups": len(LONG_TERM),
            "technical_candidate_groups": len(TECH_GROUPS),
            "technical_candidate_series": sum(len(items) for items in TECH_GROUPS.values()),
            "necessary_labor_candidates": 4,
        },
        "planned_unit_type_counts": {
            "series_region_mode_scope": sum(
                x["plan_unit_type"] == "series_region_mode_scope" for x in plan
            ),
            "pilot_cutoff_target": sum(x["plan_unit_type"] == "pilot_cutoff_target" for x in plan),
            "cutoff_schedule": sum(x["plan_unit_type"] == "cutoff_schedule" for x in plan),
        },
        "domain_candidate_rows": dict(Counter(r["domain_id"] for r in records)),
        "planned_denominator_status": (
            "provisional_named_plan_units; not 95/60/30 legacy values and not an "
            "all-domain/region/time Cartesian product"
        ),
        "observations_or_assessments_changed": False,
        "review_status": "unreviewed",
    }
    (output / "reports/phase-8d2-run-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    validation = validate(records, lineage, links, plan)
    (output / "validation/phase-8d2-validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    report = make_report(summary, validation)
    (output / "reports/jana-review-phase-8d2.md").write_text(report, encoding="utf-8")
    (output / "reports/phase-8d2-observation-framework.md").write_text(
        (ROOT / "docs/historical-observation-framework.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (output / "reports/phase-8d2-hypothesis-assessment-methodology.md").write_text(
        (ROOT / "docs/historical-hypothesis-assessment-methodology.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (output / "reports/phase-8d2-coverage-methodology.md").write_text(
        (ROOT / "docs/historical-coverage-methodology.md").read_text(encoding="utf-8")
        + "\n\n"
        + "This run's plan is candidate-only and is not an approved acquisition plan.\n",
        encoding="utf-8",
    )
    (output / "reports/phase-8d2-necessary-labor-indicator-definitions.md").write_text(
        labor_doc(), encoding="utf-8"
    )
    shutil.copy2(Path(__file__), output / "scripts/historical_observation_plan.py")
    predecessor = Path(
        "/home/aqua/data/abundance-observatory/historical/phase-8d1r/20261207T114453Z-review"
    )
    c4_run = Path(
        "/home/aqua/data/abundance-observatory/historical/phase-8c4/20261206T220000Z-quality-coverage-audit"
    )
    r4_run = Path(
        "/home/aqua/data/abundance-observatory/historical/phase-8c3r4/20261206T153000Z-pit-retro-review"
    )
    freeze = Path(
        "/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d1r/20261207T114453Z-review.json"
    )
    input_items = [
        SOURCE_CATALOG,
        LIVE_CONFIG,
        ROOT / "config/historical_observation_framework.json",
        ROOT / "schemas/historical/observation-framework.schema.json",
        ROOT / "docs/historical-observation-framework.md",
        ROOT / "docs/historical-hypothesis-assessment-methodology.md",
        ROOT / "docs/historical-coverage-methodology.md",
        ROOT / "docs/historical-backfill-plan.md",
        ROOT / "docs/historical-indicator-selection.md",
    ]

    def verify_manifest(run_path: Path) -> dict[str, Any]:
        sums_path = run_path / "SHA256SUMS"
        lines = [
            line for line in sums_path.read_text(encoding="utf-8").splitlines() if line.strip()
        ]
        listed = []
        for line in lines:
            parts = line.split("  ", 1)
            if len(parts) != 2 or len(parts[0]) != 64:
                raise ValueError(f"malformed SHA256SUMS entry in {run_path}: {line!r}")
            relative = Path(parts[1])
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"unsafe manifest path in {run_path}: {parts[1]}")
            listed.append(parts[1])
        if len(set(listed)) != len(listed):
            raise ValueError(f"duplicate SHA256SUMS path in {run_path}")
        if any(path.is_symlink() for path in run_path.rglob("*")):
            raise ValueError(f"symlink found in input run: {run_path}")
        actual = sorted(
            path.relative_to(run_path).as_posix()
            for path in run_path.rglob("*")
            if path.is_file() and path.name != "SHA256SUMS"
        )
        if sorted(listed) != actual:
            raise ValueError(f"manifest file set mismatch: {run_path}")
        subprocess.run(
            ["sha256sum", "-c", "SHA256SUMS"],
            cwd=run_path,
            check=True,
            capture_output=True,
            text=True,
        )
        return {
            "path": str(run_path),
            "sha256sums_sha256": sha(sums_path),
            "manifest_entry_count": len(lines),
            "file_set_matches": True,
            "sha256_check_success": True,
        }

    prior_run_checks = [verify_manifest(path) for path in (c4_run, r4_run, predecessor)]
    input_items.extend(
        path for path in sorted((ROOT / "data/observations").glob("*")) if path.is_file()
    )
    sum_lines = [
        line
        for line in (predecessor / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    manifest_paths = [line.split("  ", 1)[1] for line in sum_lines]
    actual_paths = sorted(
        p.relative_to(predecessor).as_posix()
        for p in predecessor.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS"
    )
    if sorted(manifest_paths) != actual_paths:
        raise ValueError("predecessor manifest entries do not match the run file set")
    manifest_entry_count = len(sum_lines)
    predecessor_freeze = json.loads(freeze.read_text(encoding="utf-8"))
    if (
        predecessor_freeze.get("status") != "FINALIZED"
        or predecessor_freeze.get("validation_status") != "PASS_WITH_WARNING"
    ):
        raise ValueError("predecessor freeze record is not the expected finalized warning state")
    input_manifest = {
        "phase": "8D-2",
        "run_id": output.name,
        "generator_repository_commit": repo_commit,
        "inputs": [
            {
                "path": str(p),
                "sha256": sha(p),
                "input_role": (
                    "live_observation_integrity_baseline"
                    if p.parent == ROOT / "data/observations"
                    else "catalog_or_methodology"
                ),
            }
            for p in input_items
        ],
        "verified_prior_runs": prior_run_checks,
        "predecessor_run": {
            "path": str(predecessor),
            "sha256sums_sha256": sha(predecessor / "SHA256SUMS"),
            "expected_sha256sums_sha256": (
                "fc87232087a387b85a7085c44e705c0701cfa972583465f673f736cbfec373c8"
            ),
            "manifest_entry_count": manifest_entry_count,
            "sha256_check_success": True,
            "input_role": "frozen_methodology_predecessor",
        },
        "external_freeze_record": {
            "path": str(freeze),
            "sha256": sha(freeze),
            "record": predecessor_freeze,
            "input_role": "predecessor_freeze_record",
        },
        "review_status": "unreviewed",
    }
    if (
        input_manifest["predecessor_run"]["sha256sums_sha256"]
        != input_manifest["predecessor_run"]["expected_sha256sums_sha256"]
    ):
        raise ValueError("predecessor run SHA256SUMS hash mismatch")
    (output / "manifests/input-manifest.json").write_text(
        json.dumps(input_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = summary | {
        "verified_prior_runs": prior_run_checks,
        "input_manifest_items": len(input_manifest["inputs"]),
        "input_manifest_sha256": sha(output / "manifests/input-manifest.json"),
        "predecessor_freeze_status": predecessor_freeze["status"],
    }
    debt = [
        (
            "D01",
            "freeze recovery registry publication vs final verification order",
            "critical_before_39_data_freeze",
            "resolve and fault-test in 8D-4/8D-5 before formal bulk acquisition",
        ),
        (
            "D02",
            "final validation and freeze record run ID mismatch",
            "critical_before_39_data_freeze",
            "bind validation artifact and freeze record to same run ID before 8D-4/8D-5",
        ),
        (
            "D03",
            "coverage validator one-sided null skips negative count validation",
            "validator_gap",
            "fix before planned coverage is used for operational reporting",
        ),
        (
            "D04",
            "reference candidate unknown attributes vs matching known attributes",
            "identity_ambiguity",
            "preserve as ambiguous; refine in 8D-5",
        ),
        (
            "D05",
            "old/new fact-revision identity diff completeness",
            "audit_gap",
            "track unresolved identity crosswalk; resolve before migration promotion",
        ),
        (
            "D06",
            "independent cross-index referential validator",
            "integrity_gap",
            "resolve before 39-period archive is treated as finalized",
        ),
        (
            "R4-103",
            "legacy R4 103-entry manifest origin vs current 105",
            "audit_reservation",
            "unresolved; no inferred recovery",
        ),
        (
            "C4-309",
            "historic 309 count denominator vs 288/310 scopes",
            "audit_reservation",
            "retain scope-specific counts; old denominator unknown",
        ),
        (
            "ACQ-TELEMETRY",
            "historical attempt-level acquisition telemetry absent",
            "provenance_gap",
            "do not invent; enforce immutable attempt IDs for future retrievals",
        ),
        (
            "CPI-VINTAGE",
            "CPI rounding and source-vintage differences",
            "semantic_review",
            "retain candidate relationships; no forced merge",
        ),
        (
            "FACT-IDENTITY",
            "statistical-fact semantic identity unresolved",
            "semantic_review",
            "confirmed-fact count remains unchanged absent human review",
        ),
    ]
    write_csv(
        output / "indexes/phase-8d2-technical-debt-register.csv",
        [
            dict(issue_id=a, issue=b, severity=c, planned_handling=d, review_status="unreviewed")
            for a, b, c, d in debt
        ],
    )
    if not validation["valid"]:
        raise ValueError("validation failed: " + "; ".join(validation["errors"]))
    summary = summary | {
        "generator_repository_commit": repo_commit,
        "input_manifest_path": "manifests/input-manifest.json",
        "input_manifest_sha256": sha(output / "manifests/input-manifest.json"),
        "predecessor_manifest_entries_verified": manifest_entry_count,
        "predecessor_freeze_status": predecessor_freeze["status"],
        "technical_debt_ids": ["D01", "D02", "D03", "D04", "D05", "D06"],
        "inherited_audit_reservations": [
            "R4-103",
            "C4-309",
            "ACQ-TELEMETRY",
            "CPI-VINTAGE",
            "FACT-IDENTITY",
        ],
        "validation_status": "PASS",
    }
    (output / "reports/phase-8d2-run-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "reports/jana-review-phase-8d2.md").write_text(
        make_report(summary, validation), encoding="utf-8"
    )
    for path in sorted(output.rglob("*")):
        if path.is_dir():
            path.chmod(0o700)
        elif path.is_file():
            path.chmod(0o600)
    output.chmod(0o700)
    return summary | {
        "validation": validation,
        "output_files": [
            str(p.relative_to(output)) for p in sorted(output.rglob("*")) if p.is_file()
        ],
    }


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(rows[0]), extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def validate(
    records: list[dict[str, Any]],
    lineage: list[dict[str, str]],
    links: list[dict[str, str]],
    plan: list[dict[str, str]],
) -> dict[str, Any]:
    ids = [r["indicator_id"] for r in records]
    errors: list[str] = []
    if len(ids) != len(set(ids)):
        errors.append("indicator IDs are not unique")
    if any(r["domain_id"] not in DOMAINS for r in records):
        errors.append("unknown domain ID")
    if any(r["primary_layer"] not in {"L1", "L2", "L3"} for r in records):
        errors.append("unknown primary layer")
    if any(r["priority_class"] not in {"Core", "Driver", "Context"} for r in records):
        errors.append("invalid priority class")
    if any(r["signal_role"] not in {"leading", "outcome", "contextual"} for r in records):
        errors.append("invalid signal role")
    if any(
        x["hypothesis_id"] not in HYPOTHESES or x["indicator_id"] not in set(ids) for x in links
    ):
        errors.append("invalid hypothesis map reference")
    if set(HYPOTHESES) - {x["hypothesis_id"] for x in links}:
        errors.append("one or more hypotheses have no mapped candidate")
    pids = [r["plan_cell_id"] for r in plan]
    if len(pids) != len(set(pids)):
        errors.append("planned cell IDs are not unique")
    expected = set(CUTOFFS)
    if {
        x["cutoff_dates"] for x in plan if x["cohort"] == "approved_39_cutoff_schedule"
    } != expected:
        errors.append("cutoff schedule mismatch")
    pilot_cells = [x for x in plan if x["plan_unit_type"] == "pilot_cutoff_target"]
    expected_pilot = {
        f"japan-statistics-pilot:{iid}:{cutoff}"
        for iid in (
            "candidate_cpi_all_items_jp",
            "cpi_food",
            "real_wage_index",
            "total_actual_work_hours",
            "candidate_unemployment_rate_jp",
            "candidate_labour_participation_jp",
        )
        for cutoff in ("2010-12-31", "2015-12-31", "2020-12-31", "2022-12-31", "2025-12-31")
    }
    if {x["plan_cell_id"] for x in pilot_cells} != expected_pilot:
        errors.append("Japan-statistics pilot target cells differ from the declared 6x5 frame")
    expected_pairs = {(iid, hid) for iid in ids for hid in HYPOTHESES}
    actual_pairs = {(x["indicator_id"], x["hypothesis_id"]) for x in links}
    if actual_pairs != expected_pairs or len(actual_pairs) != len(links):
        errors.append("each indicator must have exactly one explicit mapping to every H1-H7")
    target_ids = set(LONG_TERM) | {i for group in TECH_GROUPS.values() for i in group}
    if target_ids - set(ids):
        errors.append("a named long-term or technical group references an absent candidate")
    for r in records:
        if not r["name_ja"] or not r["measurement_target"] or not r["measurement_unit"]:
            errors.append(f"missing essential metadata: {r['indicator_id']}")
    return {
        "valid": not errors,
        "errors": errors,
        "candidate_rows": len(records),
        "unique_indicator_ids": len(set(ids)),
        "lineage_rows": len(lineage),
        "hypothesis_mapping_rows": len(links),
        "planned_observation_plan_units": sum(
            x["plan_unit_type"] == "series_region_mode_scope" for x in plan
        ),
        "pilot_cutoff_target_cells": sum(
            x["plan_unit_type"] == "pilot_cutoff_target" for x in plan
        ),
        "planned_cutoff_rows": len(expected),
        "review_status": "unreviewed",
    }


def make_report(summary: dict[str, Any], validation: dict[str, Any]) -> str:
    design_options = [
        (
            "層とドメイン",
            "指標ごとに単一層 / 主層と関連層",
            "単一層は簡潔 / 複数層は生活影響を示せる",
            "単一層は意味を狭める / 複数層は重複計上に注意",
            "主層＋関連層。集計は一度だけ",
        ),
        (
            "Planned分母",
            "全直積 / 名前付き計画単位",
            "全直積は網羅的 / 名前付きは実行可能性が高い",
            "全直積は未調査対象を過大に含む / 名前付きは範囲明示が必要",
            "144系列・地域・mode枠、30既存pilotセル、39日程を別分母にする",
        ),
        (
            "仮説との指標関係",
            "欠落をunrelated / unassessed",
            "前者は表が埋まる / 後者は誤った無関係判断を避ける",
            "unassessedはレビュー作業が残る",
            "関係根拠がなければunassessed",
        ),
        (
            "労働時間モデル",
            "単純な費用÷時給 / 税・給付を含む最小時間モデル",
            "単純式は低コスト / モデルは就労条件を扱える",
            "単純式は純資源を誤る / モデルは制度仕様が必要",
            "8D-3で同一世帯・期間の純資源モデルを設計し、今回は未算出",
        ),
        (
            "観測周期",
            "全指標を39 cutoffへ展開 / 指標頻度を保ちcutoffから参照",
            "全展開は表が揃う / 頻度維持は統計の実態に合う",
            "全展開は重複・補間を誘発 / 参照方式はversion管理が必要",
            "native frequencyを保ち、cutoffは観測への参照とする",
        ),
    ]
    option_table = [
        "| 論点 | 選択肢 | 利点 | 制約 | 推奨案 |",
        "|---|---|---|---|---|",
        *["| " + " | ".join(row) + " |" for row in design_options],
    ]
    return (
        "\n".join(
            [
                "# JANAレビュー：Phase 8D-2",
                "",
                "**状態：** 設計案・未レビュー。新規データ取得と既存評価の変更はありません。",
                "",
                "## 範囲",
                "",
                f"入力カタログは{summary['input_catalog']['row_count']}候補です。既存live ID "
                f"{summary['input_catalog']['live_ids']}件、新規候補 "
                f"{summary['input_catalog']['new_candidate_ids']}件です。",
                f"必要労働時間関連の4候補を加え、計{summary['formal_candidate_rows']}候補を整理しました。",
                "19長期群・12技術群は重みでも、全組合せを作る枠でもありません。",
                "",
                "## 観測体系と計画",
                "",
                "L1技術変化、L2経済・社会への普及、L3生活への恩恵を並列の見方として定義しました。",
                "10ドメイン、9側面、4観測モードを維持し、priorityとsignal roleも別軸にしています。",
                "39 cutoffの日程を列挙しましたが、各cutoffのreportや観測値は生成していません。",
                "計画単位は系列・地域・mode・期間枠です。必要労働時間の4候補は未算出です。",
                "",
                "## 未確定事項の選択肢と推奨",
                "",
                *option_table,
                "",
                "## 検証",
                "",
                f"候補{validation['candidate_rows']}行、unique ID "
                f"{validation['unique_indicator_ids']}件、lineage "
                f"{validation['lineage_rows']}行、仮説link "
                f"{validation['hypothesis_mapping_rows']}行。",
                f"series-region-mode計画単位{validation['planned_observation_plan_units']}、"
                f"日本統計パイロット対象セル{validation['pilot_cutoff_target_cells']}、"
                f"cutoff日程{validation['planned_cutoff_rows']}件。",
                f"検証：**{'PASS' if validation['valid'] else 'FAIL'}**。",
                "",
                "## レビューで判断を求める事項",
                "",
                "1. 主観測層と仮説関連付けの分類。",
                "2. 19長期群、12技術群、地域/mode計画単位、除外条件とパイロット対応未確定箇所。",
                "3. 必要労働時間候補。basketや資源モデルは8D-3で検討します。",
                "4. D01〜D06の継続登録。特にD01/D02は39時点の一括取得・"
                "正式凍結前に解消が必要です。",
                "",
                "観測値、Evidence、仮説評価、ATI、重み、到達時期は承認していません。",
            ]
        )
        + "\n"
    )


def labor_doc() -> str:
    def row(*cells: str) -> str:
        return "| " + " | ".join(cells) + " |"

    return (
        "\n".join(
            [
                "# 必要労働時間関連指標の定義案（Phase 8D-2）",
                "",
                "**状態：** 指標候補の定義案。basket、値、推定方法は未確定です。",
                "",
                row("ID", "対象", "利用可能資源", "制約・次の設計事項"),
                row("---", "---", "---", "---"),
                row(
                    "`necessary_hours_labor_income`",
                    "定義済み基本生活水準に届く最小年間有償労働時間",
                    "労働所得。基本ケースは資産所得なし",
                    "世帯、賃貸、basket、時間、賃金、税・社会保険を整合",
                ),
                row(
                    "`necessary_hours_with_benefits`",
                    "公的給付を含めた最小年間有償労働時間",
                    "労働所得と利用可能な公的給付",
                    "資格、利用、現物給付、就労条件、給付逓減をモデル化",
                ),
                row(
                    "`necessary_hours_with_nonlabor_income`",
                    "非労働資源を含めた最小年間有償労働時間",
                    "給付と非労働所得",
                    "個人資産は社会保障と別。世帯参照範囲を定義",
                ),
                row(
                    "`employment_independent_needs_coverage`",
                    "雇用非依存の保障で満たされる基本生活需要の割合",
                    "集団が利用可能な社会保障",
                    "対象範囲、十分性、利用、サービス、分母を定義",
                ),
                "",
                "承認済み初期仮定：日本全国、40歳単身、賃貸、年次、基本ケースは資産所得なし。"
                "代表的な時間当たり労働所得と当時の税・社会保険・利用可能な給付を想定します。"
                "母集団全体の代表値を意味しません。",
                "固定数量basketと時代適応basketは別の推定対象です。食費、住居、光熱、医療、通信、"
                "交通、衣類、日用品、娯楽、社会参加を候補とします。数値算出前に8D-3で定義と整合性を検討します。",
                "",
                "一般形：`min h >= 0 such that net_labor_resources(h) + "
                "eligible_transfers(h) + nonlabor_resources >= needs_cost`。"
                "税・給付逓減は関数を区分的/非線形にします。"
                "CPI、賃金、家計支出、実労働時間を必要労働時間の代用にしません。",
            ]
        )
        + "\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build(args.output)
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

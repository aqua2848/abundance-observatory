import json
from pathlib import Path

from jsonschema import validate

from pipeline.historical_observation_plan import (
    CUTOFFS,
    DOMAINS,
    HYPOTHESES,
    LONG_TERM,
    TECH_GROUPS,
    catalog_rows,
    domain_layer,
    make_hypothesis_links,
    make_report,
    production_subdomain,
    relationship,
)

ROOT = Path(__file__).resolve().parents[1]


def test_framework_vocabulary_schema_matches_config():
    schema = json.loads(
        (ROOT / "schemas/historical/observation-framework.schema.json").read_text(encoding="utf-8")
    )
    config = json.loads(
        (ROOT / "config/historical_observation_framework.json").read_text(encoding="utf-8")
    )
    validate(config, schema)
    assert set(config["domains"]) == set(DOMAINS)
    assert config["domain_layer_map"]["production"] == ["L2", "L3"]
    assert config["domain_layer_map"]["energy"] == ["L1", "L2", "L3"]
    assert all(set(layers) <= {"L1", "L2", "L3"} for layers in config["domain_layer_map"].values())
    assert len(config["aspects"]) == 9
    assert {item["id"] for item in config["hypotheses"]} == set(HYPOTHESES)


def test_catalog_preserves_existing_ids_and_adds_four_uncomputed_measures():
    rows, legacy = catalog_rows()
    assert len(legacy) == 60
    assert len(rows) == 64
    assert len({r["indicator_id"] for r in rows}) == 64
    assert sum(bool(r["existing_live_id"]) for r in rows) == 26
    assert {
        r["indicator_id"]
        for r in rows
        if r["indicator_id"].startswith("necessary_")
        or r["indicator_id"].startswith("employment_independent_")
    } == {
        "necessary_hours_labor_income",
        "necessary_hours_with_benefits",
        "necessary_hours_with_nonlabor_income",
        "employment_independent_needs_coverage",
    }
    assert all(r["catalog_status"] == "proposal_unreviewed" for r in rows)


def test_every_indicator_hypothesis_pair_is_explicit_and_missing_links_stay_unassessed():
    rows, _ = catalog_rows()
    links = make_hypothesis_links(rows)
    assert len(links) == len(rows) * len(HYPOTHESES)
    assert len({(x["indicator_id"], x["hypothesis_id"]) for x in links}) == len(links)
    gini = next(row for row in rows if row["indicator_id"] == "gini_index")
    assert relationship("H1", gini) == "unassessed"
    assert relationship("H5", gini) == "limited_direct"


def test_named_cohorts_and_39_cutoff_schedule_are_explicit_not_cartesian():
    assert len(LONG_TERM) == 19
    assert len(TECH_GROUPS) == 12
    assert len(CUTOFFS) == 39
    assert len(set(CUTOFFS)) == 39
    assert CUTOFFS[:10] == [f"{year}-12-31" for year in range(2010, 2020)]
    assert CUTOFFS[-11:] == [
        f"2026-{month:02d}-{__import__('calendar').monthrange(2026, month)[1]}"
        for month in range(1, 12)
    ]


def test_domain_layer_mapping_keeps_energy_multilayer_and_hypotheses_unscored():
    assert domain_layer("energy", "solar_pv_lcoe")[0] == "L1"
    assert domain_layer("energy", "electricity_access")[0] == "L3"
    assert domain_layer("production", "candidate_freight_tonne_km_oecd")[0] == "L2"
    assert (
        production_subdomain("candidate_manufacturing_labour_productivity_unido") == "manufacturing"
    )
    assert production_subdomain("candidate_freight_tonne_km_oecd") == "logistics"
    assert production_subdomain("candidate_crop_yield_fao") == "agriculture"
    assert set(HYPOTHESES) == {f"H{i}" for i in range(1, 8)}


def test_jana_report_exposes_unresolved_design_tradeoffs_and_recommendations():
    report = make_report(
        {
            "input_catalog": {"row_count": 60, "live_ids": 26, "new_candidate_ids": 34},
            "formal_candidate_rows": 64,
        },
        {
            "candidate_rows": 64,
            "unique_indicator_ids": 64,
            "lineage_rows": 64,
            "hypothesis_mapping_rows": 448,
            "planned_observation_plan_units": 144,
            "pilot_cutoff_target_cells": 30,
            "planned_cutoff_rows": 39,
            "valid": True,
        },
    )
    assert "選択肢" in report
    assert "利点" in report
    assert "制約" in report
    assert "推奨案" in report
    assert "native frequency" in report

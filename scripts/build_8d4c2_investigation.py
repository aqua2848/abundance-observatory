# ruff: noqa: E501
"""Build reproducible Phase 8D-4C2 investigation indexes from frozen planning inputs.

The generator does not access the network. External findings are supplied as a
separate, reviewed-unreviewed JSON evidence file and remain distinct from observations.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict], columns: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if columns is None:
        columns = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-run", required=True, type=Path)
    parser.add_argument("--findings", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    reports = args.input_run / "reports"
    sources = read_csv(reports / "phase-8d4b-source-candidates.csv")
    series = read_csv(reports / "phase-8d4b-series-catalog.csv")
    indicators = read_csv(reports / "phase-8d4b-indicator-definitions.csv")
    cells = read_csv(reports / "phase-8d4b-planned-coverage-cells.csv")
    cutoffs = read_csv(reports / "phase-8d4b-cutoff-observation-plan.csv")
    hypotheses = read_csv(reports / "phase-8d4b-hypothesis-indicator-mapping.csv")
    source_ids = [row["source_candidate_id"] for row in sources]
    series_ids = [row["series_candidate_id"] for row in series]
    indicator_ids = [row["indicator_id"] for row in indicators]
    cutoff_ids = {row["cutoff_id"] for row in cutoffs}
    if (len(sources), len(series), len(indicators), len(hypotheses), len(cells), len(cutoffs)) != (
        51,
        70,
        64,
        448,
        3160,
        39,
    ):
        raise ValueError("selected 8D-4B input counts do not match the frozen planning scope")
    for values, label in (
        (source_ids, "source candidate"),
        (series_ids, "series candidate"),
        (indicator_ids, "indicator"),
        ([row["plan_cell_id"] for row in cells], "plan cell"),
        ([row["cutoff_id"] for row in cutoffs], "cutoff"),
    ):
        if len(values) != len(set(values)):
            raise ValueError(f"duplicate {label} ID in selected input")
    if any(row["source_candidate_id"] not in set(source_ids) for row in series):
        raise ValueError("series references unknown source candidate")
    if any(row["indicator_id"] not in set(indicator_ids) for row in series):
        raise ValueError("series references unknown indicator")
    if any(row["series_candidate_id"] not in set(series_ids) for row in cells):
        raise ValueError("plan cell references unknown series")
    if any(row["source_candidate_id"] not in set(source_ids) for row in cells):
        raise ValueError("plan cell references unknown source candidate")
    if any(row["cutoff_id"] not in cutoff_ids | {"not_applicable", ""} for row in cells):
        raise ValueError("plan cell references unknown cutoff")
    findings = json.loads(args.findings.read_text(encoding="utf-8"))
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    (out / "reports").mkdir(exist_ok=True)
    (out / "indexes").mkdir(exist_ok=True)

    evidence = findings["evidence"]
    verified_hosts = set(findings["verified_candidate_hosts"])
    source_state = {}
    source_rows = []
    rights_rows = []
    for source in sources:
        url = source.get("url_as_recorded", "")
        host = (
            url.split("//", 1)[-1].split("/", 1)[0].split(":")[0] if url.startswith("http") else ""
        )
        if source["source_candidate_id"] in findings.get("source_overrides", {}):
            status = findings["source_overrides"][source["source_candidate_id"]]["status"]
            note = findings["source_overrides"][source["source_candidate_id"]]["note"]
        elif host and any(host == h or host.endswith("." + h) for h in verified_hosts):
            status = "verified_partial"
            note = "Official source family/catalog page verified; this exact dataset/series/terms still require row-level confirmation."
        elif source.get("verification_status") in {
            "verified_from_existing_implementation",
            "documented_candidate",
        }:
            status = "documented_not_rechecked"
            note = "Retained from selected 8D-4B planning input; not externally rechecked in this investigation."
        else:
            status = "not_investigated"
            note = "No official source confirmation performed; kept in denominator."
        source_state[source["source_candidate_id"]] = status
        evidence_ids = [
            e["evidence_id"]
            for e in evidence
            if e.get("source_candidate_id") == source["source_candidate_id"]
            or (host and host in e.get("url", ""))
        ]
        source_rows.append(
            {
                **source,
                "investigation_status": status,
                "existence": "official_family_seen_exact_resource_unconfirmed"
                if status == "verified_partial"
                else "unknown",
                "current_access": "landing_page_or_catalog_seen"
                if status == "verified_partial"
                else "unknown",
                "confirmed_acquisition_method": "unknown",
                "authentication": "unknown",
                "cost": "unknown",
                "region_history_frequency_release_delay": "as_candidate_recorded_only; exact series not verified",
                "revision_and_vintage": "unknown unless explicitly stated in evidence index",
                "machine_readability": "unknown",
                "rights_assessment_ref": source["source_candidate_id"],
                "investigation_evidence_ids": ";".join(evidence_ids),
                "investigated_at": findings["investigated_at"],
                "unresolved": note,
                "review_status": "unreviewed",
            }
        )
        rights_rows.append(
            {
                "source_candidate_id": source["source_candidate_id"],
                "provider": source["provider"],
                "view": "allowed_with_conditions"
                if host in findings.get("rights_hosts_conditional", [])
                else "unknown",
                "manual_download": "unknown",
                "automated_access": "unknown",
                "private_storage": "unknown",
                "transformation": "unknown",
                "derived_publication": "unknown",
                "raw_redistribution": "unknown",
                "attribution": "unknown",
                "retention": "unknown",
                "basis_url": next(
                    (e["url"] for e in evidence if host and host in e["url"]), "unknown"
                ),
                "scope": "specific resource/API terms not verified; source-family terms do not imply all rights",
                "review_status": "unreviewed",
            }
        )
    write_csv(out / "reports/phase-8d4c2-source-investigation.csv", source_rows)
    write_csv(out / "reports/phase-8d4c2-source-rights-assessment.csv", rights_rows)
    write_csv(out / "reports/phase-8d4c2-investigation-evidence-index.csv", evidence)

    indicator_map = {r["indicator_id"]: r for r in indicators}
    source_map = {r["source_candidate_id"]: r for r in sources}
    series_rows = []
    fit_rows = []
    for item in series:
        src = source_map.get(item["source_candidate_id"], {})
        status = source_state.get(item["source_candidate_id"], "not_investigated")
        code = src.get("series_code", "unknown")
        if (
            "confirm" in code.lower()
            or "not yet" in code.lower()
            or code in {"unknown", "not yet defined"}
        ):
            code = "unknown"
        series_rows.append(
            {
                **item,
                "candidate_series_code_as_recorded": code,
                "official_series_code": "unknown",
                "official_series_name": "unknown",
                "official_definition": item.get("series_measurement_target", "unknown"),
                "official_unit_numerator_denominator": item.get("unit", "unknown")
                + "; numerator/denominator unverified",
                "official_frequency_start_end": "unknown",
                "vintage_revision_definition_change": "unknown",
                "historical_availability": "partially_reconstructable_candidate"
                if status == "verified_partial"
                else "uncertain",
                "pit_feasibility": "uncertain",
                "retrospective_feasibility": "potentially_supported_candidate"
                if status in {"verified_partial", "documented_not_rechecked"}
                else "unknown",
                "fit": findings["fit_by_indicator"].get(item["indicator_id"], "unknown"),
                "investigation_status": status,
                "evidence_ids": ";".join(
                    e["evidence_id"]
                    for e in evidence
                    if e.get("source_candidate_id") == item.get("source_candidate_id")
                    or (
                        src.get("url_as_recorded", "").startswith("http")
                        and src["url_as_recorded"].split("//", 1)[-1].split("/", 1)[0].split(":")[0]
                        in e.get("url", "")
                    )
                ),
                "review_status": "unreviewed",
            }
        )
        ind = indicator_map.get(item["indicator_id"], {})
        fit_rows.append(
            {
                "indicator_id": item["indicator_id"],
                "series_candidate_id": item["series_candidate_id"],
                "source_candidate_id": item["source_candidate_id"],
                "direct_measurement_target": item.get("series_measurement_target", "unknown"),
                "fit_class": findings["fit_by_indicator"].get(item["indicator_id"], "unknown"),
                "directness_limit": ind.get(
                    "measurement_not_targeted",
                    "Exact official definition not verified; candidate wording is not evidence of measured construct.",
                ),
                "counterevidence_potential": "not_assessed_from_values; indicator may move in either direction",
                "hypothesis_relation": "preserve 8D-2 mapping; evidence direction not assessed",
                "review_status": "unreviewed",
            }
        )
    write_csv(out / "reports/phase-8d4c2-series-investigation.csv", series_rows)
    write_csv(out / "reports/phase-8d4c2-indicator-source-fit.csv", fit_rows)
    write_csv(
        out / "reports/phase-8d4c2-historical-availability.csv",
        [
            {
                "series_candidate_id": r["series_candidate_id"],
                "source_candidate_id": r["source_candidate_id"],
                "period_start_end": "unknown unless a source vintage is individually verified",
                "official_archive": "candidate/unknown",
                "contemporaneous_release": "not established",
                "original_release_date": "unknown",
                "historical_vintage": "unknown",
                "current_revised_series": r["retrospective_feasibility"],
                "definition_at_cutoff": "unknown",
                "pre-2010_material": "not checked",
                "assessment": r["historical_availability"],
                "evidence_ids": r["evidence_ids"],
                "review_status": "unreviewed",
            }
            for r in series_rows
        ],
    )
    write_csv(
        out / "reports/phase-8d4c2-pit-feasibility.csv",
        [
            {
                "series_candidate_id": r["series_candidate_id"],
                "source_candidate_id": r["source_candidate_id"],
                "mode": "point_in_time_reconstruction",
                "release_date": "unknown",
                "available_at": "unknown",
                "dataset_last_updated": "not treated as release date",
                "historical_vintage": "unknown",
                "cutoff_eligible": "not assessed for individual observations",
                "assessment": r["pit_feasibility"],
                "limitation": "source-family access does not prove publication vintage or point-in-time eligibility",
                "review_status": "unreviewed",
            }
            for r in series_rows
        ],
    )

    # Keep the 3,160 plan references byte-for-byte in their original order and add only an assessment view.
    source_by_id = {r["source_candidate_id"]: r for r in source_rows}
    series_by_id = {r["series_candidate_id"]: r for r in series_rows}
    feasible = []
    for cell in cells:
        src = source_by_id.get(cell["source_candidate_id"], {})
        ser = series_by_id.get(cell["series_candidate_id"], {})
        status = src.get("investigation_status", "not_investigated")
        rights = "unknown"
        if status == "not_investigated":
            state = "not_investigated"
        elif rights == "unknown":
            state = "rights_unconfirmed"
        elif status == "verified_partial":
            state = "partially_supported"
        else:
            state = "source_unconfirmed"
        feasible.append(
            {
                **cell,
                "source_existence_assessment": src.get("existence", "unknown"),
                "region_support": "unknown",
                "period_support": "unknown",
                "pit_feasibility": ser.get("pit_feasibility", "uncertain"),
                "retrospective_feasibility": ser.get("retrospective_feasibility", "unknown"),
                "rights_status": rights,
                "automated_access": "unknown",
                "manual_access": "candidate page only"
                if status == "verified_partial"
                else "unknown",
                "methodology_blocker": "exact series definition/vintage/period not verified",
                "overall_feasibility": state,
                "alternative_source_ref": "see alternative-source-candidates.csv",
                "actual_observation_acquired": "no",
                "review_status": "unreviewed",
            }
        )
    write_csv(out / "reports/phase-8d4c2-planned-cell-feasibility.csv", feasible)
    write_csv(out / "reports/phase-8d4c2-hypothesis-indicator-mapping.csv", hypotheses)
    write_csv(
        out / "reports/phase-8d4c2-cutoff-feasibility-summary.csv", findings["cutoff_summary"]
    )
    write_csv(
        out / "reports/phase-8d4c2-alternative-source-candidates.csv", findings["alternatives"]
    )
    write_csv(out / "reports/phase-8d4c2-new-indicator-proposals.csv", findings["new_indicators"])
    write_csv(
        out / "reports/phase-8d4c2-basket-source-requirements.csv", findings["basket_requirements"]
    )
    write_csv(out / "reports/phase-8d4c2-c3-pilot-candidates.csv", findings["c3_candidates"])
    write_csv(out / "reports/phase-8d4c2-technical-debt-register.csv", findings["technical_debt"])
    write_csv(
        out / "reports/phase-8d4c2-denominator-reconciliation.csv",
        [
            {
                "population": name,
                "input_count": count,
                "investigation_count": observed,
                "interpretation": note,
                "review_status": "unreviewed",
            }
            for name, count, observed, note in findings["denominators"]
        ],
    )
    (out / "reports/phase-8d4c2-source-investigation-budget.json").write_text(
        json.dumps(findings["budget"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out / "reports/phase-8d4c2-c3-acquisition-contract-proposals.json").write_text(
        json.dumps(findings["contracts"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for filename, text in findings["documents"].items():
        (out / "reports" / filename).write_text(text.rstrip() + "\n", encoding="utf-8")
    counts = {
        "source_candidates": len(sources),
        "series_candidates": len(series),
        "indicator_candidates": len(indicators),
        "hypothesis_mapping_rows": len(hypotheses),
        "plan_references": len(cells),
        "cutoffs": len(cutoffs),
        "source_status_counts": dict(Counter(r["investigation_status"] for r in source_rows)),
        "series_status_counts": dict(Counter(r["investigation_status"] for r in series_rows)),
        "plan_feasibility_counts": dict(Counter(r["overall_feasibility"] for r in feasible)),
        "mode_counts": dict(Counter(r["observation_mode"] for r in cells)),
        "region_counts": dict(Counter(r["region_code"] for r in cells)),
        "priority_counts": dict(Counter(r["priority"] for r in cells)),
        "plan_status_counts": dict(Counter(r["plan_status"] for r in cells)),
        "external_requests": 0,
        "research_search_queries": findings["budget"]["search_queries_counted"],
        "actual_http_requests": "unknown; research tool does not expose redirects/retries/host request telemetry",
    }
    summary_text = json.dumps(counts, ensure_ascii=False, indent=2) + "\n"
    (out / "reports/phase-8d4c2-generated-counts.json").write_text(
        summary_text, encoding="utf-8"
    )
    # Named separately so the provisional Planned Coverage denominator summary
    # is explicit and cannot be confused with observed coverage.
    (out / "reports/phase-8d4c2-planned-coverage-summary.json").write_text(
        summary_text, encoding="utf-8"
    )


if __name__ == "__main__":
    main()

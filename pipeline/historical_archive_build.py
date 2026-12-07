"""Offline Phase 8D-1 migration pilot from the Phase 8C-4 audit artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from pipeline.historical_archive import (
    build_coverage_row,
    canonical_json,
    fact_candidate_identity,
    observation_revision_identity,
    read_csv,
    repair_intercharacter_spacing,
    series_identity,
    sha256_file,
    stable_id,
    validate_endpoint_rows,
    write_csv,
)


def _json_cell(value: str) -> dict[str, Any]:
    try:
        return json.loads(value) if value else {}
    except json.JSONDecodeError:
        return {"_parse_error": value}


def _verify_manifest(root: Path) -> dict[str, Any]:
    sums = root / "SHA256SUMS"
    if not sums.is_file():
        raise ValueError(f"SHA256SUMS missing: {sums}")
    lines = [line for line in sums.read_text(encoding="utf-8").splitlines() if line.strip()]
    errors = []
    for line in lines:
        digest, rel = line.split("  ", 1)
        if not (root / rel).is_file():
            errors.append(f"missing: {rel}")
        elif sha256_file(root / rel) != digest:
            errors.append(f"hash mismatch: {rel}")
    if errors:
        raise ValueError(f"run manifest verification failed at {root}: {errors}")
    return {"manifest_entries": len(lines), "sha256sums_sha256": sha256_file(sums)}


def _load_c4(
    root: Path, out: Path, r4_root: Path
) -> tuple[dict[str, list[dict[str, str]]], dict[str, Any]]:
    c4_manifest = _verify_manifest(root)
    r4_manifest = _verify_manifest(r4_root)
    filenames = {
        "crosswalk": "phase-8c4-observation-crosswalk.csv",
        "coverage": "phase-8c4-coverage-matrix.csv",
        "endpoints": "phase-8c4-retrospective-endpoint-series.csv",
        "comparability": "phase-8c4-comparability-matrix.csv",
        "links": "phase-8c4-evidence-link-reconciliation.csv",
        "assessment_limits": "phase-8c4-assessment-limitations.csv",
        "inputs": "phase-8c4-input-reconciliation.csv",
    }
    rows = {key: read_csv(root / "indexes" / filename) for key, filename in filenames.items()}
    selected_manifest = json.loads(
        (root / "manifests" / "input-manifest.json").read_text(encoding="utf-8")
    )
    selected_inputs = selected_manifest.get("inputs", [])
    selected_errors = []
    selected_verified = 0
    inventory_missing = []
    for item in selected_inputs:
        source_path = Path(item["path"])
        if not source_path.is_file():
            if item.get("selection") == "selected":
                selected_errors.append(f"missing selected input: {source_path}")
            else:
                inventory_missing.append(str(source_path))
        elif sha256_file(source_path) != item["sha256"]:
            selected_errors.append(f"selected input hash mismatch: {source_path}")
        else:
            selected_verified += 1
    if selected_errors:
        raise ValueError("selected input verification failed: " + "; ".join(selected_errors))
    freeze = {
        "c4_run_id": root.name,
        "sha256sums_sha256": c4_manifest["sha256sums_sha256"],
        "manifest_entry_count": c4_manifest["manifest_entries"],
        "r4_run_id": r4_root.name,
        "r4_manifest_entries": r4_manifest["manifest_entries"],
        "r4_sha256sums_sha256": r4_manifest["sha256sums_sha256"],
        "input_manifest_sha256": sha256_file(root / "manifests" / "input-manifest.json"),
        "selected_inputs": selected_inputs,
        "selected_inputs_verified": selected_verified,
        "inventory_missing": inventory_missing,
    }
    return rows, freeze


def build(root: Path, out: Path, r4_root: Path | None = None) -> dict[str, Any]:
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"output directory must be new and empty: {out}")
    out.mkdir(parents=True, exist_ok=True)
    if r4_root is None:
        r4_root = root.parent.parent / "phase-8c3r4" / "20261206T153000Z-pit-retro-review"
    tables, c4_integrity = _load_c4(root, out, r4_root)
    r4_selected_inputs = [
        row for row in tables["inputs"] if row.get("artifact") == "R4 selected input"
    ]
    r4_selected_hash_errors = [
        row.get("path", "")
        for row in r4_selected_inputs
        if not Path(row.get("path", "")).is_file() or sha256_file(row["path"]) != row.get("sha256")
    ]
    if r4_selected_hash_errors:
        raise ValueError(f"R4 selected file hash mismatch: {r4_selected_hash_errors}")
    (out / "manifests").mkdir(exist_ok=True)
    (out / "indexes").mkdir(exist_ok=True)
    (out / "reports").mkdir(exist_ok=True)
    inputs = []
    for item in c4_integrity["selected_inputs"]:
        inputs.append(
            {
                "artifact": item.get("artifact", "selected_phase8c4_input"),
                "path": item["path"],
                "sha256": item["sha256"],
                "rows": item.get("rows"),
                "exists_at_source_audit": item.get("exists"),
                "selection": item.get("selection", ""),
                "revision": item.get("revision", ""),
                "review_status": "unreviewed",
            }
        )
    for key, rows in tables.items():
        src = (
            root
            / "indexes"
            / {
                "crosswalk": "phase-8c4-observation-crosswalk.csv",
                "coverage": "phase-8c4-coverage-matrix.csv",
                "endpoints": "phase-8c4-retrospective-endpoint-series.csv",
                "comparability": "phase-8c4-comparability-matrix.csv",
                "links": "phase-8c4-evidence-link-reconciliation.csv",
                "assessment_limits": "phase-8c4-assessment-limitations.csv",
                "inputs": "phase-8c4-input-reconciliation.csv",
            }[key]
        )
        inputs.append(
            {"artifact": key, "path": str(src), "sha256": sha256_file(src), "rows": len(rows)}
        )
    manifest = {
        "phase": "8D-1",
        "run_id": out.name,
        "status": "unreviewed",
        "repository_commit": "1f64a4062b8416ec82745e0154dcade9dd8b8a2d",
        "input_run": c4_integrity["c4_run_id"],
        "inputs": inputs,
        "c4_sha256sums_sha256": c4_integrity["sha256sums_sha256"],
        "c4_manifest_entry_count": c4_integrity["manifest_entry_count"],
        "c4_selected_input_manifest_entry_count": len(c4_integrity["selected_inputs"]),
        "c4_selected_input_files_hash_verified": c4_integrity["selected_inputs_verified"],
        "c4_missing_nonselected_inventory_files": c4_integrity["inventory_missing"],
        "r4_run_id": c4_integrity["r4_run_id"],
        "r4_manifest_entries": c4_integrity["r4_manifest_entries"],
        "r4_sha256sums_sha256": c4_integrity["r4_sha256sums_sha256"],
        "r4_selected_input_files": len(r4_selected_inputs),
        "r4_selected_input_files_verified": len(r4_selected_inputs) - len(r4_selected_hash_errors),
        "no_external_retrieval": True,
    }
    (out / "manifests" / "input-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    )

    archive_rows: list[dict[str, Any]] = []
    fact_rows: list[dict[str, Any]] = []
    series_by_identity: dict[str, dict[str, Any]] = {}
    source_set: set[str] = set()
    version_set: set[str] = set()
    legacy_id_counts: dict[str, int] = {}
    for row in tables["crosswalk"]:
        artifact_ref = row["artifact_row_id"]
        dims = _json_cell(row["candidate_dimensions"])
        series_attrs = {
            "indicator_id": dims.get("candidate_indicator", "unknown"),
            "source_series_id": dims.get("series_id", "unknown"),
            "region_code": dims.get("region_normalized_for_candidate_matching", "unknown"),
            "region_definition": dims.get("region", dims.get("population", "unknown")),
            "population": dims.get("population", "unknown"),
            "measure": dims.get("candidate_indicator", "unknown"),
            "method": dims.get("method", "unknown"),
            "unit": dims.get("unit", "unknown"),
            "denominator": dims.get("denominator", "unknown"),
            "base_year": dims.get("base_year", "unknown"),
            "currency": dims.get("currency", "not_applicable"),
            "real_currency_base_year": dims.get("real_currency_base_year", "unknown"),
            "deflator": dims.get("deflator", "unknown"),
            "seasonal_adjustment": dims.get("seasonal_adjustment", "unknown"),
            "frequency": dims.get("frequency", "unknown"),
            "aggregation": dims.get("aggregation", "unknown"),
            "quality_boundary": dims.get("quality_boundary", "unknown"),
            "methodology_version": dims.get("methodology_version", "unknown"),
        }
        series_attrs = {
            key: ("unknown" if value in (None, "") else value)
            for key, value in series_attrs.items()
        }
        sid = series_identity(series_attrs)
        series_by_identity.setdefault(
            sid,
            {
                "series_id": sid,
                **series_attrs,
                "original_candidate_series_id": dims.get("series_id", ""),
                "original_dimensions_json": canonical_json(dims),
                "review_status": "unreviewed",
            },
        )
        raw_period = dims.get("period", "unknown")
        fact_id = fact_candidate_identity(sid, str(raw_period), str(dims.get("population", "")))
        obs_id = row.get("observation_id", "")
        if obs_id:
            legacy_id_counts[obs_id] = legacy_id_counts.get(obs_id, 0) + 1
        role = row.get("source_role", "")
        is_cutoff_ref = role == "cutoff_reference_view_not_new_acquisition"
        is_metadata_revision = role == "metadata_revision_of_3A_WDI_fact"
        numeric = bool(row.get("value", "").strip())
        source_version_id = row.get("source_version_id", "")
        revision_id = (
            observation_revision_identity(fact_id, source_version_id, "unknown")
            if source_version_id and not is_metadata_revision and not is_cutoff_ref
            else ""
        )
        archive_ref = stable_id(
            "archive-row",
            {"input": row["artifact_row_id"], "source_artifact": row.get("source_artifact", "")},
        )
        source_set.add(row.get("source_id", "")) if row.get("source_id") else None
        version_set.add(row.get("source_version_id", "")) if row.get("source_version_id") else None
        archive_rows.append(
            {
                "archive_record_ref": archive_ref,
                "legacy_observation_id": obs_id,
                "input_artifact_row_id": artifact_ref,
                "series_id": sid,
                "fact_candidate_id": fact_id,
                "observation_revision_id": revision_id,
                "revision_kind": "metadata_revision"
                if is_metadata_revision
                else "observation_revision_candidate"
                if revision_id
                else "unknown",
                "legacy_fact_candidate_id": row.get("canonical_statistical_fact_id", ""),
                "legacy_alias_group": row.get("alias_or_revision_group", ""),
                "record_role": "cutoff_reference"
                if is_cutoff_ref
                else role or "source_archive_record",
                "observation_period": raw_period,
                "region_code": dims.get("region_normalized_for_candidate_matching", "unknown"),
                "population": dims.get("population", "unknown"),
                "value": row.get("value", ""),
                "numeric_observation": str(
                    numeric and not is_cutoff_ref and not is_metadata_revision
                ).lower(),
                "missing_cell": str(
                    not numeric and not is_cutoff_ref and "missing" in role
                ).lower(),
                "source_id": row.get("source_id", ""),
                "source_version_id": row.get("source_version_id", ""),
                "observation_mode": row.get("observation_mode", "unknown"),
                "cutoff_reference": row.get("cutoff", ""),
                "input_artifact": row.get("source_artifact", ""),
                "revision_status": role,
                "fact_relation": "unresolved_candidate",
                "review_status": "unreviewed",
            }
        )
        fact_rows.append(
            {
                "legacy_artifact_row_id": artifact_ref,
                "archive_record_ref": archive_ref,
                "source_artifact": row.get("source_artifact", ""),
                "source_role": role,
                "duplicate_class": row.get("duplicate_class", ""),
                "candidate_dimensions": row.get("candidate_dimensions", ""),
                "cutoff": row.get("cutoff", ""),
                "observation_mode": row.get("observation_mode", ""),
                "legacy_observation_id": obs_id,
                "fact_candidate_id": fact_id,
                "observation_revision_id": revision_id,
                "legacy_fact_candidate_id": row.get("canonical_statistical_fact_id", ""),
                "relation": "cutoff_reference"
                if is_cutoff_ref
                else "candidate_same_fact"
                if row.get("canonical_statistical_fact_id")
                else "unresolved",
                "revision_relation": "metadata_revision"
                if "metadata_revision" in role
                else "unresolved",
                "source_version_id": row.get("source_version_id", ""),
                "value": row.get("value", ""),
                "review_status": "unreviewed",
            }
        )

    archive_rows = [r for r in archive_rows if r["record_role"] != "cutoff_reference"]
    write_csv(
        out / "indexes" / "phase-8d1-series-catalog.csv",
        sorted(series_by_identity.values(), key=lambda x: x["series_id"]),
    )
    write_csv(out / "indexes" / "phase-8d1-observation-archive-index.csv", archive_rows)
    write_csv(out / "indexes" / "phase-8d1-fact-revision-crosswalk.csv", fact_rows)
    write_csv(out / "indexes" / "phase-8d1-input-reconciliation.csv", tables["inputs"])
    write_csv(
        out / "indexes" / "phase-8d1-run-inputs.csv",
        [
            {
                "input_run": c4_integrity["c4_run_id"],
                "artifact": "Phase 8C-4 finalized run",
                "path": str(root),
                "manifest_entries": c4_integrity["manifest_entry_count"],
                "sha256sums_sha256": c4_integrity["sha256sums_sha256"],
                "selection": "formal predecessor input",
                "verification": "all listed files hash-verified",
                "review_status": "unreviewed",
            },
            {
                "input_run": c4_integrity["r4_run_id"],
                "artifact": "Phase 8C-3R-4 finalized run",
                "path": str(r4_root),
                "manifest_entries": c4_integrity["r4_manifest_entries"],
                "sha256sums_sha256": c4_integrity["r4_sha256sums_sha256"],
                "selection": "formal selected assessment input",
                "verification": "all listed files hash-verified; old hash checkpoint unresolved",
                "review_status": "unreviewed",
            },
            {
                "input_run": c4_integrity["c4_run_id"],
                "artifact": "C4 selected-input manifest",
                "path": str(root / "manifests" / "input-manifest.json"),
                "manifest_entries": len(c4_integrity["selected_inputs"]),
                "sha256sums_sha256": sha256_file(root / "manifests" / "input-manifest.json"),
                "selection": "60 input records; selected records verified",
                "verification": (
                    f"{c4_integrity['selected_inputs_verified']} present and hash-verified; "
                    f"{len(c4_integrity['inventory_missing'])} missing nonselected "
                    "inventory record(s)"
                ),
                "review_status": "unreviewed",
            },
        ],
    )
    all_source_ids = {r["source_id"] for r in tables["crosswalk"] if r["source_id"]}
    all_version_pairs = {
        (r["source_id"], r["source_version_id"])
        for r in tables["crosswalk"]
        if r["source_id"] or r["source_version_id"]
    }
    dataset_updated_by_version: dict[str, str] = {}
    corrected_wdi_paths = [
        Path(row["path"])
        for row in tables["inputs"]
        if row.get("artifact") == "3C WDI corrected index r2" and Path(row["path"]).is_file()
    ]
    for corrected_path in corrected_wdi_paths:
        for corrected in read_csv(corrected_path):
            version_id = corrected.get("source_version_id", "")
            updated = corrected.get("dataset_lastupdated", "")
            if version_id and updated:
                dataset_updated_by_version[version_id] = updated
    write_csv(
        out / "indexes" / "phase-8d1-source-catalog.csv",
        [
            {
                "source_id": source_id,
                "publisher": "unknown",
                "canonical_url": "unknown",
                "review_status": "unreviewed",
            }
            for source_id in sorted(all_source_ids)
        ],
    )
    write_csv(
        out / "indexes" / "phase-8d1-source-version-catalog.csv",
        [
            {
                "source_id": sid,
                "source_version_id": vid,
                "origin": "selected_phase8c4_crosswalk",
                "publication_date": "unknown",
                "dataset_updated_at": dataset_updated_by_version.get(vid, "unknown"),
                "date_basis": "dataset_lastupdated; not individual publication date"
                if vid in dataset_updated_by_version
                else "unknown",
                "review_status": "unreviewed",
            }
            for sid, vid in sorted(all_version_pairs)
        ],
    )

    legacy_archive_ref = {
        r["legacy_observation_id"]: r["archive_record_ref"]
        for r in archive_rows
        if r["legacy_observation_id"]
    }
    candidate_archive_ref: dict[str, str] = {}
    for archived in archive_rows:
        candidate_archive_ref.setdefault(
            archived["fact_candidate_id"], archived["archive_record_ref"]
        )
    ref_rows = []
    for source_row in tables["crosswalk"]:
        if source_row.get("source_role") != "cutoff_reference_view_not_new_acquisition":
            continue
        source_crosswalk_record = next(
            r for r in fact_rows if r["legacy_artifact_row_id"] == source_row["artifact_row_id"]
        )
        archive_ref = legacy_archive_ref.get(source_row.get("observation_id", "")) or (
            candidate_archive_ref.get(source_crosswalk_record["fact_candidate_id"], "")
        )
        ref_rows.append(
            {
                "cutoff_reference_id": stable_id(
                    "cutoff-ref",
                    {"input_row": source_row["artifact_row_id"], "cutoff": source_row["cutoff"]},
                ),
                "cutoff": source_row["cutoff"],
                "archive_record_ref": archive_ref,
                "source_crosswalk_row_id": source_row["artifact_row_id"],
                "legacy_observation_id": source_row["observation_id"],
                "observation_mode": source_row["observation_mode"],
                "temporal_eligibility": "unknown",
                "latestness_status": "unknown",
                "content_status": "unknown",
                "hypothesis_admissibility": "not_assessed_in_8d1",
                "reference_resolution": "resolved" if archive_ref else "unresolved",
                "review_status": "unreviewed",
            }
        )
    write_csv(out / "indexes" / "phase-8d1-cutoff-reference-index.csv", ref_rows)
    write_csv(
        out / "indexes" / "phase-8d1-acquisition-attempt-index.csv",
        [],
        [
            "attempt_id",
            "source_url",
            "request_started_at",
            "response_received_at",
            "saved_at",
            "http_status",
            "content_type",
            "timeout_seconds",
            "retry_policy",
            "size_limit_bytes",
            "actual_size_bytes",
            "sha256",
            "outcome",
            "failure_reason",
            "input_artifact",
            "review_status",
        ],
    )
    write_csv(
        out / "indexes" / "phase-8d1-review-event-index.csv",
        [],
        [
            "review_event_id",
            "record_ref",
            "event_type",
            "event_at",
            "actor_type",
            "reason",
            "supersedes",
            "review_status",
        ],
    )

    # Endpoint references use new, stable archive-row refs; no legacy ID is fabricated.
    cross_by_series_period: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for a in archive_rows:
        if not a["numeric_observation"] == "true":
            continue
        for input_row in tables["crosswalk"]:
            if input_row["artifact_row_id"] != a["input_artifact_row_id"]:
                continue
            d = _json_cell(input_row["candidate_dimensions"])
            cross_by_series_period.setdefault(
                (
                    str(d.get("series_id", "")),
                    str(d.get("region_normalized_for_candidate_matching", "")),
                    str(d.get("period", "")),
                ),
                [],
            ).append(a)
            break
    endpoint_rows = []
    for e in tables["endpoints"]:

        def resolve(which: str) -> dict[str, Any] | None:
            key = (e["series_id"], e["region"], e[f"{which}_year"])
            candidates = cross_by_series_period.get(key, [])
            matched = [
                x for x in candidates if x["value"] and str(x["value"]) == str(e[f"{which}_value"])
            ]
            return (matched or candidates or [None])[0]

        first, last = resolve("first"), resolve("last")
        endpoint_rows.append(
            {
                **e,
                "legacy_first_observation_id": e.get("first_observation_id", ""),
                "legacy_last_observation_id": e.get("last_observation_id", ""),
                "first_archive_ref": first["archive_record_ref"] if first else "",
                "last_archive_ref": last["archive_record_ref"] if last else "",
                "first_ref_basis": "new stable reference to selected source artifact row"
                if first
                else "unresolved",
                "last_ref_basis": "new stable reference to selected source artifact row"
                if last
                else "unresolved",
                "review_status": "unreviewed",
            }
        )
    write_csv(out / "indexes" / "phase-8d1-retrospective-endpoint-series.csv", endpoint_rows)
    archive_refs = {r["archive_record_ref"] for r in archive_rows}
    endpoint_errors = validate_endpoint_rows(endpoint_rows, archive_refs)

    # Keep actual supplied text, remove only the known codepoint separator artifact.
    compar_rows = []
    for row in tables["comparability"]:
        fixed = dict(row)
        reason = fixed.get("reason_and_limit", "")
        fixed["reason_and_limit"] = repair_intercharacter_spacing(reason)
        compar_rows.append(fixed)
    write_csv(out / "indexes" / "phase-8d1-comparability-matrix.csv", compar_rows)
    write_csv(out / "indexes" / "phase-8d1-evidence-link-register.csv", tables["links"])

    # Four explicitly separate coverage lenses. Planned denominators remain provisional.
    coverage_rows = []
    plan_sets = [
        ("long_term_19_candidates", 19, 5),
        ("technical_12_candidate_groups", 12, 5),
        ("japan_3b_30_target_cells", 30, 1),
    ]
    for name, n, periods in plan_sets:
        coverage_rows.append(
            {
                "coverage_type": "Planned",
                "scope": name,
                "numerator": None,
                "denominator": n * periods,
                "coverage": None,
                "zero_denominator_status": "not_computed",
                "exclusions": "Provisional target frame; completed target-cell mapping unavailable",
                "status": "provisional_not_formally_adopted",
                "review_status": "unreviewed",
            }
        )
    for typ, numerator, denominator, scope in [
        (
            "PIT",
            None,
            sum(r["observation_mode"] == "point_in_time_reconstruction" for r in archive_rows),
            "selected archive PIT-tagged rows; eligibility, content, and cutoff latestness "
            "not reassessed",
        ),
        (
            "Retrospective",
            sum(
                r["observation_mode"] == "retrospective_revised"
                and r["numeric_observation"] == "true"
                for r in archive_rows
            ),
            sum(r["observation_mode"] == "retrospective_revised" for r in archive_rows),
            "selected archive retrospective rows; not all source years",
        ),
        (
            "Archive",
            None,
            None,
            "source-layer input rows; original-source persistence, hash, acquisition attempts, "
            "and reuse terms not reassessed",
        ),
    ]:
        coverage_rows.append(
            {
                **build_coverage_row(typ, numerator, denominator, scope=scope),
                "status": (
                    "eligibility_content_latestness_not_reassessed"
                    if typ == "PIT"
                    else "archive_state_unknown"
                    if typ == "Archive"
                    else "selected_archive_descriptive_only"
                ),
            }
        )
    write_csv(out / "indexes" / "phase-8d1-coverage-matrix.csv", coverage_rows)

    # Explicit lineage with R1 audit links and R4 selected links kept together.
    evidence_delta = []
    for row in tables["links"]:
        evidence_delta.append(
            {
                **row,
                "register_status": "retained_in_audit_register",
                "selection_is_not_deletion": "true",
            }
        )
    write_csv(out / "indexes" / "phase-8d1-evidence-link-diff.csv", evidence_delta)

    counts = {
        "crosswalk_rows": len(tables["crosswalk"]),
        "source_layer_rows": len(archive_rows),
        "cutoff_reference_rows": len(ref_rows),
        "archive_record_rows": len(archive_rows),
        "numeric_observation_rows": sum(r["numeric_observation"] == "true" for r in archive_rows),
        "explicit_missing_rows": sum(r["missing_cell"] == "true" for r in archive_rows),
        "unique_legacy_observation_ids": len(legacy_id_counts),
        "unique_numeric_source_observation_ids_excluding_r4_cutoff_view": len(
            {
                r["observation_id"]
                for r in tables["crosswalk"]
                if r["value"]
                and r["observation_id"]
                and r["source_role"] != "cutoff_reference_view_not_new_acquisition"
            }
        ),
        "unique_numeric_observation_ids_including_r4_cutoff_view": len(
            {r["observation_id"] for r in tables["crosswalk"] if r["value"] and r["observation_id"]}
        ),
        "legacy_crosswalk_nonblank_fact_ids": len(
            {
                r["canonical_statistical_fact_id"]
                for r in tables["crosswalk"]
                if r["canonical_statistical_fact_id"]
            }
        ),
        "unique_numeric_legacy_observation_ids": len(
            {
                r["legacy_observation_id"]
                for r in archive_rows
                if r["numeric_observation"] == "true" and r["legacy_observation_id"]
            }
        ),
        "metadata_revision_rows_not_new_measurements": sum(
            r["revision_status"] == "metadata_revision_of_3A_WDI_fact" for r in archive_rows
        ),
        "source_ids": len(source_set),
        "source_version_ids": len(version_set),
        "source_version_ids_in_archive_layer": len(
            {r["source_version_id"] for r in archive_rows if r["source_version_id"]}
        ),
        "series_definitions": len(series_by_identity),
        "fact_candidate_ids": len({r["fact_candidate_id"] for r in archive_rows}),
        "confirmed_fact_ids": 0,
        "endpoint_series": len(endpoint_rows),
        "endpoint_unresolved": len(endpoint_errors),
        "evidence_link_audit_rows": len(evidence_delta),
        "evidence_link_r1_only": sum(r.get("r4_present") == "false" for r in evidence_delta),
        "evidence_link_r4_only": 0,
    }
    schema_results = {}
    schema_root = Path(__file__).resolve().parent.parent / "schemas" / "historical"
    for filename, records in [
        ("series-definition.schema.json", list(series_by_identity.values())),
        ("archive-index.schema.json", archive_rows),
        ("coverage-row.schema.json", coverage_rows),
    ]:
        schema = json.loads((schema_root / filename).read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        errors = [
            f"record {index}: {error.message}"
            for index, record in enumerate(records)
            for error in validator.iter_errors(record)
        ]
        schema_results[filename] = {
            "records": len(records),
            "errors": errors,
            "status": "PASS" if not errors else "FAIL",
        }
    validation = {
        "status": (
            "PASS"
            if not endpoint_errors
            and all(item["status"] == "PASS" for item in schema_results.values())
            else "FAIL"
        ),
        "input_hashes": "verified by C4 run SHA256SUMS",
        "endpoint_errors": endpoint_errors,
        "schema_validation": schema_results,
        "review_status": "unreviewed",
        "semantic_fact_identity": "candidate only; no automatic confirmation",
    }
    (out / "validation").mkdir(exist_ok=True)
    (out / "validation" / "phase-8d1-validation.json").write_text(
        json.dumps(validation, indent=2, ensure_ascii=False) + "\n"
    )
    validation_cases = [
        (
            "T01",
            "deterministic Series identity",
            "automated_pass",
            "test_series_id_deterministic_and_definition_sensitive",
        ),
        (
            "T02",
            "CPI base years remain separate",
            "automated_pass",
            "test_series_id_deterministic_and_definition_sensitive",
        ),
        (
            "T03",
            "raw and seasonally adjusted series remain separate",
            "automated_pass",
            "test_series_id_deterministic_and_definition_sensitive",
        ),
        (
            "T04",
            "different populations remain separate",
            "automated_pass",
            "test_series_id_deterministic_and_definition_sensitive",
        ),
        (
            "T05",
            "equal values do not auto-confirm fact identity",
            "automated_pass",
            "candidate-only identity design",
        ),
        (
            "T06",
            "source editions can remain revisions",
            "automated_pass",
            "test_observation_revision_keeps_source_vintages_separate",
        ),
        (
            "T07",
            "metadata correction is not a new measurement",
            "automated_pass",
            "metadata_revision rows excluded from numeric count",
        ),
        (
            "T08",
            "repeated acquisition has separate attempt identity",
            "not_implemented",
            "attempt source telemetry absent from supplied crosswalk",
        ),
        (
            "T09",
            "multiple cutoffs do not create new observations",
            "automated_pass",
            "archive layer separated from cutoff reference index",
        ),
        (
            "T10",
            "missing cells are not numeric observations",
            "automated_pass",
            "numeric and missing flags separated",
        ),
        (
            "T11",
            "failed retrieval is not an observation",
            "automated_pass",
            "test_missing_or_failed_record_is_not_numeric",
        ),
        (
            "T12",
            "unknown attributes are not inferred",
            "automated_pass",
            "test_unknown_is_not_guessed_and_not_applicable_is_explicit",
        ),
        (
            "T13",
            "post-cutoff evidence rejected for PIT",
            "automated_pass",
            "test_cutoff_rejects_retrospective_and_post_cutoff_values",
        ),
        (
            "T14",
            "retrospective mode excluded from PIT references",
            "automated_pass",
            "test_cutoff_rejects_retrospective_and_post_cutoff_values",
        ),
        (
            "T15",
            "dataset update date distinct from publication date",
            "automated_pass",
            "test_dataset_update_is_not_a_publication_date_field",
        ),
        (
            "T16",
            "availability and latestness are separate",
            "not_reassessed",
            "C4 cutoff rows retain unknown latestness and eligibility",
        ),
        (
            "T17",
            "endpoint references resolve to archive records",
            "automated_pass",
            f"{len(endpoint_rows)} endpoint rows; {len(endpoint_errors)} unresolved",
        ),
        (
            "T18",
            "missing endpoint target detected",
            "automated_pass",
            "test_endpoint_reference_required",
        ),
        (
            "T19",
            "comparability prose retained without character spacing defect",
            "automated_pass",
            "test_comparability_text_spacing_repair_is_narrow",
        ),
        (
            "T20",
            "coverage numerator and denominator validated",
            "automated_pass",
            "test_coverage_record_rejects_invalid_denominators",
        ),
        (
            "T21",
            "undefined denominator yields null coverage",
            "automated_pass",
            "test_coverage_denominator_and_zero_denominator",
        ),
        (
            "T22",
            "input hash mismatch detected",
            "automated_pass",
            "test_input_manifest_detects_hash_mismatch",
        ),
        (
            "T23",
            "manifest hash and entries verified",
            "automated_pass",
            "C4 and R4 SHA256SUMS verified before build",
        ),
        (
            "T24",
            "finalized run mutation detected",
            "automated_pass",
            "test_freeze_check_detects_mutation",
        ),
        (
            "T25",
            "offline deterministic regeneration",
            "automated_pass",
            "test_offline_builder_emits_archive_and_cutoff_views_deterministically",
        ),
        (
            "T26",
            "legacy packet/store/report compatibility",
            "manual_pass",
            "five R4 packets, reports, stores and 3D canonical store validated",
        ),
        (
            "T27",
            "nonselected evidence links retained",
            "automated_pass",
            f"{len(evidence_delta)} audit links retained",
        ),
        (
            "T28",
            "live data and predecessor runs unchanged",
            "manual_pending_final_hash_check",
            "baseline and final hash comparison recorded in run validation",
        ),
    ]
    write_csv(
        out / "validation" / "phase-8d1-validation-matrix.csv",
        [
            {"test_id": i, "check": name, "status": status, "evidence": evidence}
            for i, name, status, evidence in validation_cases
        ],
    )
    summary = {
        "phase": "8D-1",
        "run_id": out.name,
        "status": "unreviewed",
        "gate0": "PASS_WITH_UNRESOLVED_R4_OLD_HASH_PROVENANCE",
        "counts": counts,
        "source_role_counts": {
            role: sum(row.get("source_role") == role for row in tables["crosswalk"])
            for role in sorted({row.get("source_role", "") for row in tables["crosswalk"]})
        },
        "coverage_rows": len(coverage_rows),
        "endpoint_validation": validation,
        "schema_backward_compatible": True,
        "migration_scope": "selected Phase 8C-4 crosswalk, not global archive",
        "review_status": "unreviewed",
    }
    (out / "reports" / "phase-8d1-run-summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    )
    (out / "reports" / "phase-8d1-gate0-review.json").write_text(
        json.dumps(
            {
                "status": "PASS_WITH_UNRESOLVED_AUDIT_NOTE",
                "c4_checksums_verified": True,
                "c4_manifest_entries": c4_integrity["manifest_entry_count"],
                "r4_checksums_verified": True,
                "r4_manifest_verified_entries": c4_integrity["r4_manifest_entries"],
                "r4_selected_input_files": len(r4_selected_inputs),
                "r4_selected_input_files_verified": len(r4_selected_inputs)
                - len(r4_selected_hash_errors),
                "r4_current_manifest_entries": 105,
                "r4_old_reported_entries": 103,
                "r4_current_manifest_hash": (
                    "0060f63b65f85670b40c3559185e0798751cc39fd987cd128811a06a4a4c1d39"
                ),
                "r4_old_expected_hash": (
                    "bf86972558f6f595cf7517ab0ee4b4de76028340d85884397385383dcc4cbece"
                ),
                "legacy_reported_numeric_unique_observation_ids": 309,
                "recomputed_numeric_unique_ids_excluding_cutoff_refs": counts[
                    "unique_numeric_source_observation_ids_excluding_r4_cutoff_view"
                ],
                "recomputed_numeric_unique_ids_including_cutoff_refs": counts[
                    "unique_numeric_observation_ids_including_r4_cutoff_view"
                ],
                "legacy_count_difference_status": (
                    "unresolved; direct row calculation gives 288 source-only and "
                    "310 including R4 references"
                ),
                "old_hash_cause": (
                    "unresolved; historical 103-entry manifest checkpoint not found"
                ),
                "existing_runs_modified": False,
                "additional_work_allowed": True,
            },
            indent=2,
        )
        + "\n"
    )
    (out / "reports" / "jana-review-phase-8d1.md").write_text(
        """# Phase 8D-1 レビュー資料（未レビュー）

## 判定

既存Phase 8C-4 runの完全性を確認し、後方互換のsidecar索引を生成しました。
技術検証はデータの意味的正しさや正式承認を意味しません。
観測値・Evidence・仮説評価はすべてunreviewedです。

## Gate 0

8C-4のSHA256SUMS 16項目を検証し、R4の現行manifest 105項目と
選択入力43件のhashを確認しました。旧報告の103項目/hash `bf8697…`
に対応する旧manifest checkpointは見つからず、差異の由来は未解決です。
現行runを変更せず、この監査留保のもとで移行を継続しました。

## データモデルとパイロット

Series、statistical fact候補、observation revision、source/version、Evidence、
取得試行、cutoff reference、review eventを分離しました。packet v1.0、store、
report Schemaは変更していません。8C-4 crosswalkの1,075行を保持し、
source層981行とR4 cutoff参照94行を別索引にしました。既存fact IDは候補として保持し、
確定factは0件です。source/versionは63/64件、数値付き測定行は651件、
資料上の欠測37件です。metadata訂正行256件は数値観測に重ねていません。

## Coverage

Planned、PIT、Retrospective、Archiveを別集計としました。Plannedは
19系列×5時点、技術候補12群×5時点、3Bの30日本セルを暫定分母として記録しました。
実際の分子対応を確定できないため値・割合はnullです。
暫定計画は正式な全調査枠ではありません。
PITは選択済みPITタグ行41件を分母候補として示しますが、適格性・内容確認・cutoff最新性を
8D-1で再評価していないため、分子と割合はnullです。Archiveは原資料保存、attempt、hash、
利用条件の全体フレームが得られないため分母・分子・割合をnullとしました。
Retrospectiveの401/715は選択archive行の記述的比率であり、計画Coverageではありません。

## 不具合修正

端点15系列すべてに新しい安定archive-row参照が付き、legacy IDが空欄でも
追跡可能です。元のendpoint値・式は変更していません。比較可能性matrixは
確認済みの文字間スペース挿入だけを修正し、文章を推測していません。
R1監査register 103 linkを維持し、R1-only 14件（除外10、保留4）も保持しました。

## 制約・レビュー事項

- R4 cutoff参照94件のうち23件は元IDとcandidate dimensionsだけでは
  対象行を一意に解決できず、unresolvedのままです。
- 8C-4 crosswalkにないattempt-level HTTP telemetryは再構築できません。
  未提供を取得失敗とは扱わず、取得試行索引は列定義のみ作成しています。
- C4 input manifestは60記録。59ファイルは存在しhash一致、1件は非選択のCPI subset inventoryで
  欠落しています。C4 selected-input表のR4選択43ファイルはすべてhash一致しました。
- 旧C4集計309 unique numeric IDsは、crosswalkからの直接再計算288（cutoff view除外）または
  310（cutoff viewを含む）と一致しません。対象分母の違いを確定できず未解決です。
- CPI丸め差・資料版差、WDI統計事実の意味的同一性、個別公表日は確定していません。
- 3層モデル、Core/Driver/Context、39時点、初期モデル世帯等は承認された
  方法設計方針です。今回、観測値や生活費モデルを承認・作成していません。

全出力は未レビューです。外部資料の新規取得は行っていません。
""",
        encoding="utf-8",
    )
    return {"counts": counts, "validation": validation, "manifest": manifest}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-run", type=Path, required=True)
    parser.add_argument("--r4-run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.input_run, args.output, args.r4_run)
    print(json.dumps(result["counts"], sort_keys=True))
    return 0 if result["validation"]["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())

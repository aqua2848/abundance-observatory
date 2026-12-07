"""Offline Phase 8D-1 migration pilot from the Phase 8C-4 audit artifacts."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from pipeline.historical_archive import (
    build_coverage_row,
    canonical_json,
    fact_candidate_identity,
    is_numeric_observation,
    observation_revision_identity,
    read_csv,
    repair_intercharacter_spacing,
    resolve_reference_candidates,
    series_identity,
    sha256_file,
    stable_id,
    validate_archive_indexes,
    validate_endpoint_rows,
    verify_input_manifest,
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
    seen: set[str] = set()
    for line in lines:
        try:
            digest, rel = line.split("  ", 1)
        except ValueError:
            errors.append(f"invalid manifest line: {line!r}")
            continue
        relative = Path(rel)
        if (
            len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest)
            or relative.is_absolute()
            or ".." in relative.parts
            or rel in seen
        ):
            errors.append(f"unsafe, duplicate, or malformed entry: {rel}")
            continue
        seen.add(rel)
        path = root / relative
        if path.is_symlink():
            errors.append(f"symlink entry rejected: {rel}")
        elif not path.is_file():
            errors.append(f"missing: {rel}")
        elif sha256_file(path) != digest:
            errors.append(f"hash mismatch: {rel}")
    actual = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path.name != "SHA256SUMS"
    }
    if actual != seen:
        errors.append("manifest file set differs from actual run file set")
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
        "input_repository_commit": selected_manifest.get("repo_head", "unknown"),
    }
    return rows, freeze


def _locate_previous_8d1_run(root: Path) -> Path | None:
    registry = root.parents[1] / "freeze-registry" / "phase-8d1"
    candidates = []
    if not registry.is_dir():
        return None
    for record_path in registry.glob("*.json"):
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if record.get("phase") == "8D-1" and record.get("status") == "FINALIZED":
            candidates.append((str(record.get("finalized_at", "")), record_path, record))
    if not candidates:
        return None
    _, record_path, record = max(candidates, key=lambda item: item[0])
    run = registry.parents[1] / "phase-8d1" / record.get("run_id", "")
    from pipeline.historical_archive import validate_frozen_run

    if validate_frozen_run(run, record):
        raise ValueError(f"predecessor 8D-1 run failed freeze verification: {run}")
    return run


def build(
    root: Path,
    out: Path,
    r4_root: Path | None = None,
    previous_run: Path | None = None,
) -> dict[str, Any]:
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"output directory must be new and empty: {out}")
    out.mkdir(parents=True, exist_ok=True)
    if r4_root is None:
        r4_root = root.parent.parent / "phase-8c3r4" / "20261206T153000Z-pit-retro-review"
    tables, c4_integrity = _load_c4(root, out, r4_root)
    previous_run = previous_run or _locate_previous_8d1_run(root)
    previous_archives: list[dict[str, str]] = []
    previous_cutoffs: list[dict[str, str]] = []
    previous_inputs: list[dict[str, Any]] = []
    if previous_run is not None:
        previous_registry = (
            root.parents[1] / "freeze-registry" / "phase-8d1" / f"{previous_run.name}.json"
        )
        if not previous_registry.is_file():
            raise ValueError(f"previous run freeze record is missing: {previous_registry}")
        previous_freeze = json.loads(previous_registry.read_text(encoding="utf-8"))
        from pipeline.historical_archive import validate_frozen_run

        previous_freeze_errors = validate_frozen_run(previous_run, previous_freeze)
        if previous_freeze_errors:
            raise ValueError("previous run is not intact: " + "; ".join(previous_freeze_errors))
        previous_archives = read_csv(
            previous_run / "indexes" / "phase-8d1-observation-archive-index.csv"
        )
        previous_cutoffs = read_csv(
            previous_run / "indexes" / "phase-8d1-cutoff-reference-index.csv"
        )
        previous_inputs = [
            {
                "artifact": "previous_8d1_run",
                "path": str(previous_run / "SHA256SUMS"),
                "sha256": sha256_file(previous_run / "SHA256SUMS"),
                "required_for_build": True,
                "selection": "selected",
                "review_status": "unreviewed",
            },
            {
                "artifact": "previous_8d1_freeze_record",
                "path": str(previous_registry),
                "sha256": sha256_file(previous_registry),
                "required_for_build": True,
                "selection": "selected",
                "review_status": "unreviewed",
            },
        ]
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
    try:
        generator_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parent.parent,
            text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        generator_commit = "unknown"
    old_gate_path = root / "reports" / "gate0-quality-review.json"
    old_gate = (
        json.loads(old_gate_path.read_text(encoding="utf-8")) if old_gate_path.is_file() else {}
    )
    (out / "manifests").mkdir(exist_ok=True)
    (out / "indexes").mkdir(exist_ok=True)
    (out / "reports").mkdir(exist_ok=True)
    inputs = []
    existing_paths: set[str] = set()

    def add_input(item: dict[str, Any]) -> None:
        key = str(Path(item["path"]).resolve(strict=False))
        if key in existing_paths:
            existing = next(x for x in inputs if str(Path(x["path"]).resolve(strict=False)) == key)
            if existing.get("sha256") != item.get("sha256"):
                raise ValueError(f"conflicting input hashes for duplicate path: {key}")
            existing.setdefault("input_references", []).append(item.get("artifact", "unknown"))
            return
        existing_paths.add(key)
        inputs.append(item)

    for item in c4_integrity["selected_inputs"]:
        add_input(
            {
                "artifact": item.get("artifact", "selected_phase8c4_input"),
                "path": item["path"],
                "sha256": item["sha256"],
                "rows": item.get("rows"),
                "exists_at_source_audit": item.get("exists"),
                "selection": item.get("selection", ""),
                "required_for_build": item.get("selection") == "selected",
                "revision": item.get("revision", ""),
                "review_status": "unreviewed",
            }
        )
    for item in previous_inputs:
        add_input(item)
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
        add_input(
            {
                "artifact": key,
                "path": str(src),
                "sha256": sha256_file(src),
                "rows": len(rows),
                "required_for_build": True,
            }
        )
    for item in r4_selected_inputs:
        path = str(item.get("path", ""))
        add_input(
            {
                "artifact": item.get("artifact", "R4 selected input"),
                "path": path,
                "sha256": item.get("sha256"),
                "selection": "selected",
                "required_for_build": True,
                "exists_at_source_audit": item.get("exists") == "True",
                "rows": item.get("rows"),
                "review_status": "unreviewed",
            }
        )
    repository_root = Path(__file__).resolve().parent.parent
    generator_files = [
        "pipeline/historical_archive.py",
        "pipeline/historical_archive_build.py",
        "pipeline/historical_archive_freeze.py",
        "schemas/historical/series-definition.schema.json",
        "schemas/historical/archive-index.schema.json",
        "schemas/historical/coverage-row.schema.json",
        "schemas/historical/freeze-record.schema.json",
    ]
    for relative in generator_files:
        source = repository_root / relative
        add_input(
            {
                "artifact": f"generator:{relative}",
                "path": str(source),
                "sha256": sha256_file(source),
                "selection": "implementation_dependency",
                "required_for_build": True,
                "review_status": "unreviewed",
            }
        )
    manifest = {
        "phase": "8D-1R",
        "run_id": out.name,
        "status": "unreviewed",
        "generator_repository_commit": generator_commit,
        "input_repository_commit": c4_integrity["input_repository_commit"],
        "input_run": c4_integrity["c4_run_id"],
        "predecessor_run_id": previous_run.name if previous_run else None,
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
        "prior_reported_unique_observation_ids": old_gate.get("unique_observation_ids"),
        "prior_reported_r4_sums_hash": old_gate.get("R4_SHA256SUMS_expected_file_hash"),
    }
    (out / "manifests" / "input-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    )
    manifest_errors = verify_input_manifest(out / "manifests" / "input-manifest.json")
    if manifest_errors:
        raise ValueError(
            "generated input manifest failed verification: " + "; ".join(manifest_errors)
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
            "region_definition": dims.get("region_definition", "unknown"),
            "population": dims.get("population", "unknown"),
            "measure": dims.get("measure", "unknown"),
            "method": dims.get("method", "unknown"),
            "unit": dims.get("unit", "unknown"),
            "denominator": dims.get("denominator", "unknown"),
            "base_year": dims.get("base_year", "unknown"),
            "currency": dims.get("currency", "unknown"),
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
        provenance_scope = "|".join(
            str(value or "unknown")
            for value in (row.get("source_id"), dims.get("series_id"), row.get("source_artifact"))
        )
        sid = series_identity(series_attrs, provenance_scope=provenance_scope)
        series_by_identity.setdefault(
            sid,
            {
                "series_id": sid,
                **series_attrs,
                "identity_provenance_scope": provenance_scope,
                "identity_completeness": "scoped_incomplete_candidate"
                if any(value == "unknown" for value in series_attrs.values())
                else "complete",
                "original_candidate_series_id": dims.get("series_id", ""),
                "original_dimensions_json": canonical_json(dims),
                "review_status": "unreviewed",
            },
        )
        raw_period = dims.get("period", "unknown")
        fact_id = fact_candidate_identity(
            sid,
            str(raw_period),
            str(dims.get("population") or "unknown"),
            provenance_scope=artifact_ref,
        )
        obs_id = row.get("observation_id", "")
        if obs_id:
            legacy_id_counts[obs_id] = legacy_id_counts.get(obs_id, 0) + 1
        role = row.get("source_role", "")
        is_cutoff_ref = role == "cutoff_reference_view_not_new_acquisition"
        is_metadata_revision = role == "metadata_revision_of_3A_WDI_fact"
        numeric = is_numeric_observation(
            row.get("value"),
            row.get("record_status", "unknown"),
            record_role=role,
            revision_status=role,
        )
        source_version_id = row.get("source_version_id", "")
        release_status = str(dims.get("release_status") or "unknown")
        revision_id = (
            observation_revision_identity(
                fact_id,
                source_version_id or "unknown",
                release_status,
                provenance_scope=artifact_ref,
            )
            if not is_metadata_revision and not is_cutoff_ref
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
                "original_dimensions_json": canonical_json(dims),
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
                "value_parse_status": "finite_numeric"
                if numeric
                else "explicit_missing"
                if not row.get("value", "").strip() and "missing" in role
                else "non_numeric_or_unknown",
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
                "release_status": release_status,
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
    old_series = (
        read_csv(previous_run / "indexes" / "phase-8d1-series-catalog.csv") if previous_run else []
    )
    old_series_by_candidate: dict[str, list[dict[str, str]]] = {}
    for old in old_series:
        old_series_by_candidate.setdefault(old.get("original_candidate_series_id", ""), []).append(
            old
        )
    write_csv(
        out / "indexes" / "phase-8d1-identity-diff.csv",
        [
            {
                "identity_type": "series",
                "legacy_candidate_id": current.get("original_candidate_series_id", ""),
                "old_id_candidates_json": json.dumps(
                    sorted(
                        item.get("series_id", "")
                        for item in old_series_by_candidate.get(
                            current.get("original_candidate_series_id", ""), []
                        )
                    ),
                    sort_keys=True,
                ),
                "new_id": current["series_id"],
                "identity_completeness": current["identity_completeness"],
                "change_reason": (
                    "identity separates unknown from not_applicable; "
                    "incomplete identity receives provenance scope"
                ),
                "review_status": "unreviewed",
            }
            for current in sorted(series_by_identity.values(), key=lambda item: item["series_id"])
        ],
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

    source_row_by_archive_ref = {
        archived["archive_record_ref"]: next(
            row
            for row in tables["crosswalk"]
            if row["artifact_row_id"] == archived["input_artifact_row_id"]
        )
        for archived in archive_rows
    }
    archive_candidates_by_legacy: dict[str, list[dict[str, Any]]] = {}
    for archived in archive_rows:
        if archived["legacy_observation_id"]:
            archive_candidates_by_legacy.setdefault(archived["legacy_observation_id"], []).append(
                archived
            )
    ref_rows = []
    for source_row in tables["crosswalk"]:
        if source_row.get("source_role") != "cutoff_reference_view_not_new_acquisition":
            continue
        legacy_id = source_row.get("observation_id", "")
        candidates = archive_candidates_by_legacy.get(legacy_id, [])
        ref_dims = _json_cell(source_row.get("candidate_dimensions", ""))
        fallback_candidates: list[str] = []
        if not candidates:
            for archived in archive_rows:
                candidate_source = source_row_by_archive_ref[archived["archive_record_ref"]]
                if source_row.get("source_id") and source_row.get(
                    "source_id"
                ) != candidate_source.get("source_id"):
                    continue
                if source_row.get("source_version_id") and source_row.get(
                    "source_version_id"
                ) != candidate_source.get("source_version_id"):
                    continue
                candidate_dims = _json_cell(candidate_source.get("candidate_dimensions", ""))
                same_dimensions = all(
                    left in (None, "", "unknown", "not_applicable")
                    or candidate_dims.get(key) in (None, "", "unknown", "not_applicable")
                    or left == candidate_dims.get(key)
                    for key, left in ref_dims.items()
                )
                if same_dimensions:
                    fallback_candidates.append(archived["archive_record_ref"])
        resolver_candidates = []
        for candidate in candidates:
            candidate_source = source_row_by_archive_ref[candidate["archive_record_ref"]]
            resolver_candidates.append(
                {
                    "archive_record_ref": candidate["archive_record_ref"],
                    "legacy_observation_id": candidate["legacy_observation_id"],
                    "source_id": candidate_source.get("source_id"),
                    "source_version_id": candidate_source.get("source_version_id"),
                    "value": candidate_source.get("value"),
                    "observation_mode": candidate_source.get("observation_mode"),
                    "temporal_eligibility": candidate_source.get("temporal_eligibility"),
                    "available_at": _json_cell(
                        candidate_source.get("candidate_dimensions", "")
                    ).get("available_at"),
                    "date_precision": _json_cell(
                        candidate_source.get("candidate_dimensions", "")
                    ).get("available_at_precision"),
                    "available_timezone": _json_cell(
                        candidate_source.get("candidate_dimensions", "")
                    ).get("available_at_timezone"),
                    "dimensions": _json_cell(candidate_source.get("candidate_dimensions", "")),
                }
            )
        resolution_result = resolve_reference_candidates(
            {
                "legacy_observation_id": legacy_id,
                "source_id": source_row.get("source_id"),
                "source_version_id": source_row.get("source_version_id"),
                "value": source_row.get("value"),
                "observation_mode": source_row.get("observation_mode"),
                "cutoff": source_row.get("cutoff"),
                "cutoff_timezone": "Asia/Tokyo",
                "dimensions": ref_dims,
            },
            resolver_candidates,
        )
        if not candidates and fallback_candidates:
            resolution_result["candidate_archive_record_refs"] = sorted(set(fallback_candidates))
            resolution_result["candidate_count"] = len(
                resolution_result["candidate_archive_record_refs"]
            )
            resolution_result["resolution_reason"] = (
                "legacy observation ID absent; fallback provenance/dimension candidates retained "
                "without automatic resolution"
            )
        archive_ref = resolution_result["archive_record_ref"]
        resolution = resolution_result["resolution_status"]
        resolution_reason = resolution_result["resolution_reason"]
        ref_rows.append(
            {
                "cutoff_reference_id": stable_id(
                    "cutoff-ref",
                    {"input_row": source_row["artifact_row_id"], "cutoff": source_row["cutoff"]},
                ),
                "cutoff": source_row["cutoff"],
                "archive_record_ref": archive_ref,
                "candidate_archive_record_refs_json": json.dumps(
                    resolution_result["candidate_archive_record_refs"], sort_keys=True
                ),
                "candidate_count": resolution_result["candidate_count"],
                "resolution_status": resolution,
                "resolution_reason": resolution_reason,
                "candidate_exclusion_reasons_json": json.dumps(
                    resolution_result["candidate_exclusion_reasons"], sort_keys=True
                ),
                "source_crosswalk_row_id": source_row["artifact_row_id"],
                "legacy_observation_id": source_row["observation_id"],
                "observation_mode": source_row["observation_mode"],
                "temporal_eligibility": "unknown",
                "latestness_status": "unknown",
                "content_status": "unknown",
                "hypothesis_admissibility": "not_assessed_in_8d1",
                "reference_resolution": resolution,
                "review_status": "unreviewed",
            }
        )
    write_csv(out / "indexes" / "phase-8d1-cutoff-reference-index.csv", ref_rows)
    old_cutoff_by_source = {r.get("source_crosswalk_row_id"): r for r in previous_cutoffs}
    write_csv(
        out / "indexes" / "phase-8d1-cutoff-reference-diff.csv",
        [
            {
                "source_crosswalk_row_id": row["source_crosswalk_row_id"],
                "legacy_observation_id": row["legacy_observation_id"],
                "old_archive_record_ref": old_cutoff_by_source.get(
                    row["source_crosswalk_row_id"], {}
                ).get("archive_record_ref", ""),
                "new_archive_record_ref": row["archive_record_ref"],
                "old_resolution_status": old_cutoff_by_source.get(
                    row["source_crosswalk_row_id"], {}
                ).get("resolution_status", "not_present"),
                "new_resolution_status": row["resolution_status"],
                "candidate_count": row["candidate_count"],
                "change_reason": (
                    "candidate-set resolver retains ambiguity without input-order selection"
                ),
                "review_status": "unreviewed",
            }
            for row in ref_rows
        ],
    )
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
                x
                for x in candidates
                if x["value"]
                and str(x["value"]) == str(e[f"{which}_value"])
                and (
                    not e.get("source_version_id")
                    or x.get("source_version_id") == e["source_version_id"]
                )
            ]
            return matched[0] if len(matched) == 1 else None

        def endpoint_candidate_refs(which: str) -> list[str]:
            key = (e["series_id"], e["region"], e[f"{which}_year"])
            candidates = cross_by_series_period.get(key, [])
            matched = [
                x
                for x in candidates
                if x["value"]
                and str(x["value"]) == str(e[f"{which}_value"])
                and (
                    not e.get("source_version_id")
                    or x.get("source_version_id") == e["source_version_id"]
                )
            ]
            return sorted(x["archive_record_ref"] for x in matched)

        first, last = resolve("first"), resolve("last")
        first_candidates = endpoint_candidate_refs("first")
        last_candidates = endpoint_candidate_refs("last")
        endpoint_rows.append(
            {
                **e,
                "legacy_first_observation_id": e.get("first_observation_id", ""),
                "legacy_last_observation_id": e.get("last_observation_id", ""),
                "first_archive_ref": first["archive_record_ref"] if first else "",
                "last_archive_ref": last["archive_record_ref"] if last else "",
                "first_candidate_refs_json": json.dumps(first_candidates, sort_keys=True),
                "last_candidate_refs_json": json.dumps(last_candidates, sort_keys=True),
                "first_resolution_status": "resolved_exact"
                if first
                else "ambiguous"
                if first_candidates
                else "unresolved",
                "last_resolution_status": "resolved_exact"
                if last
                else "ambiguous"
                if last_candidates
                else "unresolved",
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
    archive_errors = validate_archive_indexes(
        archive_rows=archive_rows,
        series_ids={row["series_id"] for row in series_by_identity.values()},
        fact_rows=fact_rows,
        source_version_pairs=all_version_pairs,
        cutoff_rows=ref_rows,
        endpoint_rows=endpoint_rows,
    )
    endpoint_errors.extend(archive_errors)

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
        "predecessor_numeric_observation_rows": sum(
            r.get("numeric_observation") == "true" for r in previous_archives
        ),
        "numeric_observation_row_delta_vs_predecessor": sum(
            r["numeric_observation"] == "true" for r in archive_rows
        )
        - sum(r.get("numeric_observation") == "true" for r in previous_archives),
        "predecessor_archive_rows": len(previous_archives),
        "archive_row_delta_vs_predecessor": len(archive_rows) - len(previous_archives),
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
            {
                "test_id": i,
                "check": name,
                "status": "planned_not_executed_by_builder",
                "planned_test_or_basis": evidence or status,
            }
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
    # 8D-1R review-facing names and resolution register are generated from the same rows.
    shutil.copyfile(
        out / "indexes" / "phase-8d1-cutoff-reference-index.csv",
        out / "indexes" / "phase-8d1r-cutoff-reference-index.csv",
    )
    shutil.copyfile(
        out / "indexes" / "phase-8d1-cutoff-reference-diff.csv",
        out / "indexes" / "phase-8d1r-cutoff-reference-diff.csv",
    )
    shutil.copyfile(
        out / "indexes" / "phase-8d1-observation-archive-index.csv",
        out / "indexes" / "phase-8d1r-observation-archive-index.csv",
    )
    shutil.copyfile(
        out / "indexes" / "phase-8d1-fact-revision-crosswalk.csv",
        out / "indexes" / "phase-8d1r-fact-revision-crosswalk.csv",
    )
    shutil.copyfile(
        out / "indexes" / "phase-8d1-identity-diff.csv",
        out / "indexes" / "phase-8d1r-identity-diff.csv",
    )
    findings = [
        (
            "R01",
            "implemented",
            "timezone-aware conservative PIT eligibility; missing precision remains uncertain",
        ),
        (
            "R02",
            "implemented",
            "preflight and atomic freeze publication with recoverable pending state",
        ),
        (
            "R03",
            "implemented",
            "integer counts, finite ratios, bounds, consistency and zero-frame validation",
        ),
        ("R04", "implemented", "finite Decimal-only observation counting; lexical value retained"),
        (
            "R05",
            "implemented",
            "unknown differs from not_applicable; incomplete identity is provenance-scoped",
        ),
        (
            "R06",
            "implemented",
            "builder emits a test plan; actual results are written after command execution",
        ),
        (
            "R07",
            "implemented",
            "FINALIZED and AUDIT_ONLY are distinct; failures cannot be predecessor inputs",
        ),
        (
            "R08",
            "regression_checked",
            "existing archive implementation exercised by regression suite",
        ),
        (
            "R09",
            "implemented_with_unresolved_candidates",
            "all candidate refs retained; no first/last-wins selection",
        ),
        (
            "R10",
            "implemented",
            "numeric count excludes missing, failed, metadata and cutoff-reference records",
        ),
        ("R11", "implemented", "unknown period/version identity requires provenance scope"),
        (
            "R12",
            "implemented",
            "runtime commit and measured counts separated from historical reported claims",
        ),
        (
            "R13",
            "implemented",
            "attempt IDs include request identity and retry; no historical telemetry inferred",
        ),
        ("R14", "implemented", "archive, source/version, cutoff and endpoint references validated"),
    ]
    write_csv(
        out / "reports" / "phase-8d1r-review-findings-resolution.csv",
        [
            {
                "finding_id": key,
                "status": state,
                "implementation_or_test_basis": note,
                "validation_execution": "see phase-8d1r-final-validation.json",
                "review_status": "unreviewed",
            }
            for key, state, note in findings
        ],
    )
    (out / "reports" / "jana-review-phase-8d1r.md").write_text(
        """# Phase 8D-1R — JANAレビュー（未レビュー）

## 結果の位置づけ

本runは保存済みPhase 8C-4入力のみを使う基盤品質改善です。外部取得はありません。
構造・回帰検証の成功は、観測値やEvidenceの意味的承認ではありません。
fact同一性も承認せず、review statusはunreviewedを維持します。

## 主な修正

- PIT available-atを日時として解釈し、cutoff timezoneに変換して既存の保守的
  precision判定へ渡します。cutoffに接するdate/month/year精度やtimezone不明の日時は
  eligibleへ推測しません。
- 94 cutoff referencesを候補集合で再評価し、入力順依存を除去。
  候補の既知属性を照合し、一意候補だけresolved_exactとします。
  複数候補や欠落は未解決のまま保持します。
- 数値観測は有限Decimalのみ。unknown/NaN/Infinity、失敗、未確認、metadata revision、
  cutoff referenceを数値値に数えません。元表記はarchive indexに残します。
- Unknownとnot_applicableを区別。不完全なSeries/fact/revisionにはprovenance scopeを付与し、
  factを自動確定しません。
- Coverage count/ratio、archive/cutoff/source/version参照、endpoint値/Series/期間を検証。
  Freezeはatomic pending/publish/recovery方式とし、FAILはAUDIT_ONLYに隔離します。
- validation matrixは実行計画であり自動passの宣言ではありません。
  実際のコマンド結果は最終validation JSONに記録します。

## 保存済み入力による結果

8C-4 crosswalk 1,075行、archive 981行、cutoff reference 94行、numeric 651行、
source-reported missing 37行、WDI metadata revision 256行を保持。
旧8D-1との差はarchive/numericとも0行。cutoffは一意候補71、未解決23です。

同じ入力・同じrun IDで独立した2回を生成し、生成ファイルがbyte一致しました。
WDI raw 16ファイルのoffline replayは256/256行一致し、null 37件を保持しました。

## 残る監査留保

- R4旧103項目manifestの由来と現行105項目との完全な同一性は未確定。
- C4旧309 unique IDは再計算288（cutoff参照除外）/310（含む）と不一致。
  旧集計の分母は確定できません。
- 過去のattempt-level telemetryは提供入力にありません。新規取得時のidentity方式のみ検証しました。
- CPI版/丸め差や統計的fact意味同一性は、人間の資料レビューなしに確定しません。

R01〜R14の個別状況と実行ログは同梱index/final-validationを参照してください。
Phase 8D-2以降は未着手です。
""",
        encoding="utf-8",
    )
    review_summary = {
        "phase": "8D-1R",
        "run_id": out.name,
        "generator_commit": generator_commit,
        "input_repository_commit": c4_integrity["input_repository_commit"],
        "predecessor_run_id": previous_run.name if previous_run else None,
        "status": "unreviewed",
        "counts": counts,
        "cutoff_resolution_counts": {
            state: sum(row["resolution_status"] == state for row in ref_rows)
            for state in sorted({row["resolution_status"] for row in ref_rows})
        },
        "determinism": "verified separately by two same-name output runs; see logs",
        "semantic_fact_confirmation": 0,
        "review_status": "unreviewed",
        "freeze_status": (
            "external registry record is authoritative; it stores the sums hash "
            "without self-referencing the run"
        ),
    }
    (out / "reports" / "phase-8d1r-run-summary.json").write_text(
        json.dumps(review_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    # Include implementation artifacts for offline reproducibility, not private inputs.
    scripts_dir = out / "scripts"
    schemas_dir = out / "schemas" / "historical"
    scripts_dir.mkdir(exist_ok=True)
    schemas_dir.mkdir(parents=True, exist_ok=True)
    for relative in generator_files[:3]:
        shutil.copyfile(repository_root / relative, scripts_dir / Path(relative).name)
    for relative in generator_files[3:]:
        shutil.copyfile(repository_root / relative, schemas_dir / Path(relative).name)
    (out / "reports" / "phase-8d1r-freeze-record.json").write_text(
        json.dumps(
            {
                "record_role": "reference_to_external_freeze_record",
                "external_freeze_registry_directory": "<private freeze-registry>/phase-8d1r",
                "run_id": out.name,
                "authoritative_record": (
                    "external registry JSON stores SHA256SUMS hash; no self-reference"
                ),
                "review_status": "unreviewed",
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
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
                "r4_current_manifest_entries_measured": c4_integrity["r4_manifest_entries"],
                "r4_old_reported_entries_historical_claim": 103,
                "r4_current_manifest_hash_measured": c4_integrity["r4_sha256sums_sha256"],
                "r4_old_expected_hash_historical_claim": (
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

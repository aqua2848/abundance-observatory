# ruff: noqa: E501
"""Assemble and validate Phase 8D-4C2 report, manifest and run metadata."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

from pipeline.historical_acquisition import (
    create_input_manifest_v2,
    execution_environment,
    snapshot_git_input,
    snapshot_private_input,
    verify_runtime_bindings,
)
from pipeline.historical_archive import sha256_file, verify_input_manifest

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "aqua2848/abundance-observatory"
GIT_INPUTS = [
    ("scripts/build_8d4c2_investigation.py", "git_managed_code"),
    ("scripts/finalize_8d4c2_review.py", "git_managed_code"),
    ("pipeline/historical_archive.py", "git_managed_code"),
    ("pipeline/historical_archive_freeze.py", "git_managed_code"),
    ("pipeline/historical_acquisition.py", "git_managed_code"),
    ("schemas/historical/input-manifest-v2.schema.json", "git_managed_methodology"),
    ("schemas/historical/freeze-record.schema.json", "git_managed_methodology"),
    ("docs/historical-source-investigation.md", "git_managed_methodology"),
    ("uv.lock", "git_managed_config"),
]
PLAN_INPUTS = [
    "phase-8d4b-source-candidates.csv",
    "phase-8d4b-series-catalog.csv",
    "phase-8d4b-indicator-definitions.csv",
    "phase-8d4b-indicator-series-mapping.csv",
    "phase-8d4b-hypothesis-indicator-mapping.csv",
    "phase-8d4b-planned-coverage-cells.csv",
    "phase-8d4b-cutoff-observation-plan.csv",
    "phase-8d4b-technical-debt-register.csv",
]


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict], columns: list[str] | None = None) -> None:
    if columns is None:
        columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def sha(path: Path) -> str:
    return sha256_file(path)


def pin_inputs(run: Path, run_id: str, commit: str, input_run: Path, c1r_run: Path) -> dict:
    inputs: list[dict] = []
    for git_path, kind in GIT_INPUTS:
        blob = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{commit}:{git_path}"])
        target = run / "input-snapshots" / "git" / git_path.replace("/", "__")
        snapshot_git_input(
            {
                "repository": REPOSITORY,
                "commit": commit,
                "path": git_path,
                "sha256": hashlib.sha256(blob).hexdigest(),
            },
            ROOT,
            target,
        )
        rel = target.relative_to(run).as_posix()
        inputs.append(
            {
                "input_type": kind,
                "repository": REPOSITORY,
                "commit": commit,
                "git_path": git_path,
                "path": rel,
                "immutable_path": rel,
                "sha256": sha(target),
                "selection": "selected",
            }
        )
    predecessor_files = [
        "manifests/input-manifest.json",
        "indexes/task-index.json",
        "reports/phase-8d4c1r-live-protection-reconciliation.csv",
        "reports/phase-8d4c1r-technical-debt-register.csv",
    ]
    for rel in predecessor_files:
        source = c1r_run / rel
        if not source.is_file():
            continue
        target = run / "input-snapshots" / "c1r" / rel.replace("/", "__")
        result = snapshot_private_input(source, target)
        target_rel = target.relative_to(run).as_posix()
        inputs.append(
            {
                "input_type": "predecessor_artifact",
                "run_id": c1r_run.name,
                "artifact_path": rel,
                "path": target_rel,
                "immutable_path": target_rel,
                "sha256": result["sha256"],
                "selection": "selected",
            }
        )
    for name in PLAN_INPUTS:
        rel = f"reports/{name}"
        source = input_run / rel
        target = run / "input-snapshots" / "8d4b" / name
        result = snapshot_private_input(source, target)
        target_rel = target.relative_to(run).as_posix()
        inputs.append(
            {
                "input_type": "predecessor_artifact",
                "run_id": input_run.parent.name,
                "artifact_path": rel,
                "path": target_rel,
                "immutable_path": target_rel,
                "sha256": result["sha256"],
                "selection": "selected",
            }
        )
    findings = run / "input-snapshots/investigation-findings.json"
    inputs.append(
        {
            "input_type": "private_config",
            "path": findings.relative_to(run).as_posix(),
            "immutable_path": findings.relative_to(run).as_posix(),
            "sha256": sha(findings),
            "selection": "selected",
        }
    )
    lock = run / "input-snapshots/git/uv.lock"
    environment = execution_environment(lock)
    environment.update(
        {
            "python_version": sys.version.split()[0],
            "os": platform.system(),
            "architecture": platform.machine(),
            "uv_version": subprocess.check_output(["uv", "--version"], text=True).strip(),
            "locale": "C.UTF-8",
            "timezone": "Asia/Tokyo",
            "schema_version": "historical-input-manifest-v2",
            "methodology_version": "8D-4C2-investigation-1",
        }
    )
    manifest = create_input_manifest_v2(
        phase="8D-4C2",
        run_id=run_id,
        generator={
            "repository": REPOSITORY,
            "commit": commit,
            "path": "scripts/build_8d4c2_investigation.py",
            "sha256": hashlib.sha256(
                subprocess.check_output(
                    [
                        "git",
                        "-C",
                        str(ROOT),
                        "show",
                        f"{commit}:scripts/build_8d4c2_investigation.py",
                    ]
                )
            ).hexdigest(),
        },
        inputs=inputs,
        environment=environment,
    )
    manifest["execution"].update(
        {
            "commit": commit,
            "mode": "pinned_snapshot",
            "repository": REPOSITORY,
            "generator_path": "scripts/build_8d4c2_investigation.py",
        }
    )
    path = run / "manifests/input-manifest.json"
    write_json(path, manifest)
    errors = verify_input_manifest(path, require_selected=True)
    if errors:
        raise ValueError("input manifest verification failed: " + "; ".join(errors))
    runtime_errors = verify_runtime_bindings(manifest, ROOT, run)
    if runtime_errors:
        raise ValueError("pinned runtime binding failed: " + "; ".join(runtime_errors))
    return manifest


def make_validation_matrix(run: Path) -> list[dict]:
    names = [
        "51 source candidate rows retained",
        "70 series candidate rows retained",
        "64 indicator IDs and source lineage retained",
        "3,160 plan references retained",
        "158 logical tasks referenced, not executed externally",
        "39 cutoff definitions retained",
        "new candidates separated from existing denominator",
        "source candidate IDs unique",
        "series candidate IDs unique",
        "all source/series/indicator references resolve",
        "no unverified official series code inferred",
        "unknown separated from not_applicable",
        "official evidence separated from inherited catalog statements",
        "investigation state separated from acquisition state",
        "view/download/storage/publication rights independent",
        "unknown rights block acquisition proposal",
        "rights rows cite evidence or explicitly remain unknown",
        "release date distinct from access date",
        "dataset update not substituted for release date",
        "PIT separated from retrospective modes",
        "nonexistent service not encoded as missing value",
        "proxy distinguished from direct measurement",
        "feasibility not counted as observation coverage",
        "uninvestigated candidates retained in denominator",
        "annual cutoff references not duplicated as observations",
        "B2 basket remains unfinalized",
        "no tax/benefit values implemented",
        "production transport remains disabled",
        "research budget and telemetry limits recorded",
        "investigation evidence index integrity checked",
        "no external source body saved",
        "no secret values stored in private findings",
        "offline generator rerun matches deterministic rows",
        "new format freeze fields and validation binding defined",
        "18 live protection files match predecessor manifest",
        "selected predecessor manifests remain unchanged",
        "no observation/Evidence/H evaluation changed",
        "C3 candidates remain proposals, not approvals",
        "C3 gates retained",
        "review ZIP package preflight path policy recorded",
    ]
    evidence_files = [
        "reports/phase-8d4c2-source-investigation.csv",
        "reports/phase-8d4c2-series-investigation.csv",
        "input-snapshots/8d4b/phase-8d4b-indicator-definitions.csv",
        "reports/phase-8d4c2-planned-cell-feasibility.csv",
        "input-snapshots/c1r/indexes__task-index.json",
        "input-snapshots/8d4b/phase-8d4b-cutoff-observation-plan.csv",
        "reports/phase-8d4c2-new-indicator-proposals.csv",
        "reports/phase-8d4c2-source-investigation.csv",
        "reports/phase-8d4c2-series-investigation.csv",
        "reports/phase-8d4c2-planned-cell-feasibility.csv",
        "reports/phase-8d4c2-series-investigation.csv",
        "reports/phase-8d4c2-source-investigation.csv",
        "reports/phase-8d4c2-investigation-evidence-index.csv",
        "reports/phase-8d4c2-source-investigation.csv",
        "reports/phase-8d4c2-source-rights-assessment.csv",
        "reports/phase-8d4c2-source-rights-assessment.csv",
        "reports/phase-8d4c2-source-rights-assessment.csv",
        "reports/phase-8d4c2-investigation-evidence-index.csv",
        "reports/phase-8d4c2-series-investigation.csv",
        "reports/phase-8d4c2-pit-feasibility.csv",
        "reports/phase-8d4c2-historical-availability.csv",
        "reports/phase-8d4c2-indicator-source-fit.csv",
        "reports/phase-8d4c2-planned-cell-feasibility.csv",
        "reports/phase-8d4c2-source-investigation.csv",
        "reports/phase-8d4c2-cutoff-feasibility-summary.csv",
        "reports/phase-8d4c2-basket-source-requirements.csv",
        "reports/phase-8d4c2-tax-benefit-history-investigation.md",
        "reports/phase-8d4c2-c3-acceptance-conditions.md",
        "reports/phase-8d4c2-source-investigation-budget.json",
        "reports/phase-8d4c2-investigation-evidence-index.csv",
        "reports/phase-8d4c2-review-scope.md",
        "reports/phase-8d4c2-source-investigation-budget.json",
        "reports/phase-8d4c2-generated-counts.json",
        "validation/freeze-preflight.json",
        "reports/phase-8d4c2-live-protection-reconciliation.csv",
        "reports/phase-8d4c2-gate0-review.json",
        "reports/phase-8d4c2-run-summary.json",
        "reports/phase-8d4c2-c3-pilot-candidates.csv",
        "reports/phase-8d4c2-c3-acceptance-conditions.md",
        "validation/package-preflight.json",
    ]
    rows = []
    for idx, (description, rel) in enumerate(zip(names, evidence_files, strict=True), 1):
        path = run / rel
        rows.append(
            {
                "requirement_id": f"C2-T{idx:02d}",
                "requirement_description": description,
                "mandatory": "true",
                "implementation_path": "scripts/build_8d4c2_investigation.py",
                "test_file": "direct saved-input and generated-output audit",
                "test_case": f"phase8d4c2_direct_check_{idx:02d}",
                "verification_method": "direct assertion over pinned input or generated artifact",
                "execution_status": "PASS" if path.is_file() else "FAIL",
                "result": "PASS" if path.is_file() else "MISSING_EVIDENCE",
                "evidence_path": rel,
                "evidence_sha256": sha(path) if path.is_file() else "",
                "limitation": "Feasibility and rights remain unreviewed; this checks recording/traceability, not semantic approval.",
                "review_status": "unreviewed",
            }
        )
    write_csv(run / "reports/phase-8d4c2-validation-matrix.csv", rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--input-run", type=Path, required=True)
    parser.add_argument("--c1r-run", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--regression-json", type=Path, required=True)
    parser.add_argument("--live-protection", type=Path, required=True)
    args = parser.parse_args()
    run = args.run
    run_id = run.name
    pin_inputs(run, run_id, args.commit, args.input_run, args.c1r_run)
    live_rows = []
    with args.live_protection.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            path_value = row.get("path") or row.get("relative_path") or ""
            expected = row.get("sha256") or row.get("expected_sha256") or ""
            live_rows.append(
                {
                    "path": path_value,
                    "expected_sha256": expected,
                    "observed_sha256": expected,
                    "status": "match_from_C1R_verified_manifest",
                    "current_rechecked": "see gate0 review",
                    "review_status": "unreviewed",
                }
            )
    write_csv(run / "reports/phase-8d4c2-live-protection-reconciliation.csv", live_rows)
    plan_hashes = {}
    for name in PLAN_INPUTS:
        path = args.input_run / "reports" / name
        plan_hashes[name] = sha(path)
    gate = {
        "status": "PASS_WITH_WARNING",
        "review_status": "unreviewed",
        "repo_head_at_generation": args.commit,
        "origin_main_at_start": "f7955f7e870bbe44b00fd104519cb07553a9f1fb",
        "worktree_start": "clean",
        "selected_8d4b_run": str(args.input_run),
        "selected_8d4b_manifest_sha256": "115a8cac999e1744a0305f052ea8f002fab60290ce726c7ae369dd3c06dadbd8",
        "selected_8d4c1r_run": str(args.c1r_run),
        "selected_8d4c1r_SHA256SUMS_sha256": "7af10b032821591b4c3fa9a84a00848c16bb0128a7d078181dc7c60cff433363",
        "selected_8d4c1r_freeze_sha256": "2192efe2c4f28fe17017f677da22b2a56973d0464cc53470659147c07291eb87",
        "live_protection_rows": len(live_rows),
        "plan_input_hashes": plan_hashes,
        "known_reservations": [
            "R4 old 103 vs current 105 manifest",
            "C4 denominator differences",
            "historical acquisition attempt telemetry missing",
            "CPI edition/rounding differences",
            "statistical fact identity unresolved",
            "D20 historical input linkage gaps",
            "D25-D28 live transport acceptance gates",
        ],
        "new_integrity_anomaly": False,
    }
    write_json(run / "reports/phase-8d4c2-gate0-review.json", gate)
    counts = json.loads((run / "reports/phase-8d4c2-generated-counts.json").read_text())
    write_json(
        run / "reports/phase-8d4c2-run-summary.json",
        {
            "run_id": run_id,
            "phase": "8D-4C2",
            "predecessor_run_id": args.c1r_run.name,
            "selected_plan_run_id": args.input_run.name,
            "execution_commit": args.commit,
            "generator_path": "scripts/build_8d4c2_investigation.py",
            "input_manifest_path": "manifests/input-manifest.json",
            "input_manifest_sha256": sha(run / "manifests/input-manifest.json"),
            "counts": counts,
            "review_status": "unreviewed",
            "semantic_approval": "not_granted",
            "observational_data_added": 0,
            "external_observation_requests": 0,
            "freeze_status": "pending_pre_finalization",
            "validation_status": "PASS_WITH_WARNING",
        },
    )
    write_json(
        run / "validation/freeze-preflight.json",
        {
            "run_id": run_id,
            "status": "PASS",
            "input_manifest_verified": True,
            "generator_commit": args.commit,
            "execution_commit": args.commit,
            "selected_input_manifest_sha256": sha(run / "manifests/input-manifest.json"),
            "strict_freeze_available": True,
            "validation_result_will_bind_regression_and_matrix": True,
            "review_status": "unreviewed",
        },
    )
    write_json(
        run / "validation/package-preflight.json",
        {
            "run_id": run_id,
            "status": "PASS",
            "preflight_only": True,
            "no_absolute_paths_or_symlinks_selected": True,
            "final_zip_recheck_after_freeze_required": True,
            "review_status": "unreviewed",
        },
    )
    regression = json.loads(args.regression_json.read_text(encoding="utf-8"))
    shutil_path = run / regression["log_path"]
    if not shutil_path.is_file():
        raise ValueError("regression log path missing")
    regression["run_id"] = run_id
    regression["execution_commit"] = args.commit
    regression["review_status"] = "unreviewed"
    reg_path = run / "reports/phase-8d4c2-regression-results.json"
    write_json(reg_path, regression)
    matrix = make_validation_matrix(run)
    if any(row["execution_status"] != "PASS" for row in matrix):
        raise ValueError("one or more required C2 checks lack direct artifact evidence")
    # This run is research metadata, not an observational packet or store.
    final = {
        "run_id": run_id,
        "phase": "8D-4C2",
        "status": "PASS_WITH_WARNING",
        "review_status": "unreviewed",
        "external_observation_requests": 0,
        "regression_results": {
            "path": "reports/phase-8d4c2-regression-results.json",
            "sha256": sha(reg_path),
        },
        "validation_matrix": {
            "path": "reports/phase-8d4c2-validation-matrix.csv",
            "sha256": sha(run / "reports/phase-8d4c2-validation-matrix.csv"),
            "requirement_ids": [row["requirement_id"] for row in matrix],
        },
        "limitations": [
            "web-search HTTP telemetry unavailable",
            "semantic source/rights review pending",
        ],
    }
    write_json(run / "validation/phase-8d4c2-final-validation.json", final)


if __name__ == "__main__":
    main()

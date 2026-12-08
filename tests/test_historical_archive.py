from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

from pipeline.historical_archive import (
    acquisition_attempt_identity,
    build_coverage_row,
    classify_acquisition,
    fact_candidate_identity,
    is_numeric_observation,
    observation_revision_identity,
    repair_intercharacter_spacing,
    resolve_reference_candidates,
    series_identity,
    validate_admissibility,
    validate_coverage_record,
    validate_cutoff_reference,
    validate_endpoint_rows,
    validate_frozen_run,
    validate_unknowns,
    verify_input_manifest,
)
from pipeline.historical_archive_build import build
from pipeline.historical_archive_freeze import finalize


def write_selected_input_manifest(run):
    source = run / "selected-input.txt"
    source.write_text("selected input\n", encoding="utf-8")
    (run / "manifests" / "input-manifest.json").write_text(
        json.dumps(
            {
                "inputs": [
                    {
                        "path": str(source),
                        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                        "selection": "selected",
                    }
                ]
            }
        )
        + "\n",
        encoding="utf-8",
    )


def attrs(**changes):
    base = dict(
        indicator_id="cpi",
        source_series_id="CPI",
        region_code="JPN",
        region_definition="Japan national",
        population="households",
        measure="all items",
        method="official index",
        unit="index",
        denominator="not_applicable",
        base_year="2020",
        currency="not_applicable",
        real_currency_base_year="not_applicable",
        deflator="not_applicable",
        seasonal_adjustment="not_seasonally_adjusted",
        frequency="monthly",
        aggregation="monthly index",
        quality_boundary="national CPI",
        methodology_version="v1",
    )
    return base | changes


def test_series_id_deterministic_and_definition_sensitive():
    assert series_identity(attrs()) == series_identity(attrs())
    assert series_identity(attrs(base_year="2005")) != series_identity(attrs())
    assert series_identity(attrs(seasonal_adjustment="seasonally_adjusted")) != series_identity(
        attrs()
    )
    assert series_identity(attrs(population="employees")) != series_identity(attrs())


def test_fact_candidate_does_not_depend_on_value_or_cutoff():
    assert fact_candidate_identity("s", "2020-11") == fact_candidate_identity("s", "2020-11")
    assert fact_candidate_identity("s", "2020-11") != fact_candidate_identity("s", "2020-12")


def test_coverage_denominator_and_zero_denominator():
    assert build_coverage_row("PIT", 2, 4, scope="x")["coverage"] == 0.5
    row = build_coverage_row("PIT", 0, 0, scope="empty")
    assert row["coverage"] is None
    assert row["zero_denominator_status"] == "not_applicable"
    with pytest.raises(ValueError):
        build_coverage_row("PIT", 2, 1, scope="invalid")


def test_endpoint_reference_required():
    row = {"first_archive_ref": "r1", "last_archive_ref": "r2"}
    assert validate_endpoint_rows([row], {"r1", "r2"}) == []
    assert validate_endpoint_rows([row], {"r1"})


def test_freeze_check_detects_mutation(tmp_path):
    artifact = tmp_path / "index.csv"
    artifact.write_text("x\n", encoding="utf-8")
    manifest = tmp_path / "manifests" / "input-manifest.json"
    manifest.parent.mkdir()
    manifest.write_text('{"inputs": []}\n', encoding="utf-8")
    import hashlib

    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    sums = tmp_path / "SHA256SUMS"
    manifest_digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    sums.write_text(
        f"{digest}  index.csv\n{manifest_digest}  manifests/input-manifest.json\n",
        encoding="utf-8",
    )
    record = {
        "sha256sums_sha256": hashlib.sha256(sums.read_bytes()).hexdigest(),
        "manifest_entry_count": 2,
        "input_manifest_sha256": manifest_digest,
        "status": "FINALIZED",
    }
    assert validate_frozen_run(tmp_path, record) == []
    artifact.write_text("changed\n", encoding="utf-8")
    assert validate_frozen_run(tmp_path, record)


def test_coverage_serializes_indeterminate_as_null():
    row = build_coverage_row("Archive", 0, 0, scope="unbounded")
    assert json.loads(json.dumps(row))["coverage"] is None


def test_observation_revision_keeps_source_vintages_separate():
    fact = fact_candidate_identity("s", "2022-11")
    assert observation_revision_identity(fact, "v1", "preliminary") != (
        observation_revision_identity(fact, "v2", "final")
    )


def test_cutoff_rejects_retrospective_and_post_cutoff_values():
    assert validate_cutoff_reference(
        observation_mode="retrospective_revised",
        temporal_eligibility="eligible",
        cutoff="2022-12-31",
        available_at="2022-01-01",
    )
    assert validate_cutoff_reference(
        observation_mode="point_in_time_reconstruction",
        temporal_eligibility="eligible",
        cutoff="2022-12-31",
        available_at="2023-01-01",
    )
    assert not validate_cutoff_reference(
        observation_mode="point_in_time_reconstruction",
        temporal_eligibility="eligible",
        cutoff="2022-12-31",
        available_at="2022-12-30",
    )


def test_admissibility_separates_time_and_content():
    assert validate_admissibility(
        temporal_eligibility="eligible", content_status="unconfirmed", admissibility="usable"
    )
    assert validate_admissibility(
        temporal_eligibility="uncertain",
        content_status="claim_confirmed",
        admissibility="usable",
    )
    assert not validate_admissibility(
        temporal_eligibility="eligible",
        content_status="claim_confirmed",
        admissibility="usable",
    )


def test_unknown_is_not_guessed_and_not_applicable_is_explicit():
    assert validate_unknowns({"publication_date": "2022-12-01"}, set())
    assert not validate_unknowns({"publication_date": "unknown"}, set())
    assert not validate_unknowns({"currency": "not_applicable"}, set())


def test_http_200_challenge_and_partial_download_are_not_success():
    assert (
        classify_acquisition(
            http_status=200,
            content_type="text/html",
            payload_kind="challenge",
            complete=True,
        )
        == "retrieval_failed"
    )
    assert (
        classify_acquisition(
            http_status=206,
            content_type="application/pdf",
            payload_kind="partial",
            complete=False,
        )
        == "partial_retrieval"
    )


def test_alternate_source_and_official_summary_are_distinct():
    assert (
        classify_acquisition(
            http_status=200,
            content_type="application/pdf",
            payload_kind="pdf",
            complete=True,
            original_source=False,
        )
        == "secondary_source_only"
    )
    assert (
        classify_acquisition(
            http_status=200,
            content_type="text/html",
            payload_kind="official_summary",
            complete=True,
        )
        == "official_summary_only"
    )


def test_missing_or_failed_record_is_not_numeric():
    assert not is_numeric_observation("", "missing")
    assert not is_numeric_observation("1.2", "retrieval_failed")
    assert is_numeric_observation("1.20", "confirmed")


def test_coverage_record_rejects_invalid_denominators():
    assert validate_coverage_record(build_coverage_row("PIT", 1, 2, scope="x")) == []
    assert validate_coverage_record({"numerator": None, "denominator": None, "coverage": 0.0})


def test_comparability_text_spacing_repair_is_narrow():
    assert repair_intercharacter_spacing("U s e   i d e n t i c a l") == "Use identical"
    ordinary = "Use identical series and unit."
    assert repair_intercharacter_spacing(ordinary) == ordinary


def test_dataset_update_is_not_a_publication_date_field():
    # The source/version catalog keeps distinct fields; no fallback is applied.
    version = {"publication_date": "unknown", "dataset_updated_at": "2026-11-11"}
    assert version["publication_date"] == "unknown"


def test_input_manifest_detects_hash_mismatch(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("before", encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {"inputs": [{"path": str(source), "sha256": hashlib.sha256(b"before").hexdigest()}]}
        ),
        encoding="utf-8",
    )
    assert verify_input_manifest(manifest) == []
    source.write_text("after", encoding="utf-8")
    assert verify_input_manifest(manifest)


def test_finalization_input_manifest_must_be_nonempty_and_selected(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"inputs": []}\n', encoding="utf-8")
    assert verify_input_manifest(manifest, require_selected=True)
    manifest.write_text('{"inputs": [{"path": "", "selection": "selected"}]}\n')
    assert verify_input_manifest(manifest, require_selected=True)


def test_finalize_records_external_hash_and_refuses_overwrite(tmp_path, monkeypatch):
    run = tmp_path / "run"
    (run / "manifests").mkdir(parents=True)
    write_selected_input_manifest(run)
    (run / "artifact.csv").write_text("value\n1\n", encoding="utf-8")
    (run / "validation").mkdir()
    (run / "validation" / "phase-8d4a-final-validation.json").write_text(
        json.dumps({"run_id": run.name, "status": "PASS"}) + "\n", encoding="utf-8"
    )
    registry = tmp_path / "registry"
    registry.mkdir(mode=0o700)
    record_path = registry / "run.json"
    record = finalize(
        run,
        record_path,
        phase="8D-1",
        repository_commit="test-commit",
        predecessor_run_id=None,
        schema_methodology_version="test-v1",
        validation_status="PASS",
        validation_artifact="validation/phase-8d4a-final-validation.json",
    )
    assert record["status"] == "FINALIZED"
    assert (
        record["final_validation_sha256"]
        == hashlib.sha256(
            (run / "validation" / "phase-8d4a-final-validation.json").read_bytes()
        ).hexdigest()
    )
    assert validate_frozen_run(run, record) == []
    with pytest.raises(FileExistsError):
        finalize(
            run,
            record_path,
            phase="8D-1",
            repository_commit="test-commit",
            predecessor_run_id=None,
            schema_methodology_version="test-v1",
            validation_status="PASS",
        )


def test_strict_freeze_binds_generator_execution_regression_and_rejects_commit_mismatch(tmp_path):
    import subprocess

    repo = Path(__file__).resolve().parents[1]
    commit = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    git_path = "pipeline/historical_archive_freeze.py"
    blob = subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:{git_path}"])
    digest = hashlib.sha256(blob).hexdigest()

    def prepare(run_id):
        run = tmp_path / run_id
        (run / "manifests").mkdir(parents=True)
        (run / "input-snapshots").mkdir()
        snap = run / "input-snapshots/freeze.py"
        snap.write_bytes(blob)
        manifest = {
            "manifest_version": 2,
            "run_id": run_id,
            "generator": {
                "repository": "aqua2848/abundance-observatory",
                "commit": commit,
                "path": git_path,
                "sha256": digest,
            },
            "execution": {
                "repository": "aqua2848/abundance-observatory",
                "commit": commit,
                "mode": "pinned_snapshot",
            },
            "execution_environment": {
                "python_version": "3.12",
                "os": "Linux",
                "architecture": "x86_64",
                "lockfile_sha256": None,
            },
            "inputs": [
                {
                    "input_type": "git_managed_code",
                    "repository": "aqua2848/abundance-observatory",
                    "commit": commit,
                    "path": "input-snapshots/freeze.py",
                    "git_path": git_path,
                    "immutable_path": "input-snapshots/freeze.py",
                    "sha256": digest,
                    "selection": "selected",
                }
            ],
            "review_status": "unreviewed",
        }
        (run / "manifests/input-manifest.json").write_text(json.dumps(manifest) + "\n")
        (run / "reports").mkdir()
        (run / "logs").mkdir()
        regression = {
            "run_id": run_id,
            "execution_commit": commit,
            "execution_status": "completed",
            "status": "PASS",
            "exit_code": 0,
            "failure_count": 0,
            "error_count": 0,
        }
        (run / "logs/pytest.log").write_text("274 passed\n")
        (run / "logs/pytest.xml").write_text("<testsuite tests='1' failures='0'/>\n")
        regression.update(
            {
                "log_path": "logs/pytest.log",
                "log_sha256": hashlib.sha256((run / "logs/pytest.log").read_bytes()).hexdigest(),
                "junit_path": "logs/pytest.xml",
                "junit_sha256": hashlib.sha256((run / "logs/pytest.xml").read_bytes()).hexdigest(),
            }
        )
        reg_path = run / "reports/regression.json"
        reg_path.write_text(json.dumps(regression) + "\n")
        reg_hash = hashlib.sha256(reg_path.read_bytes()).hexdigest()
        matrix_path = run / "reports/matrix.csv"
        (run / "logs/evidence.bin").write_bytes(b"evidence")
        matrix_header = (
            "requirement_id,mandatory,execution_status,test_case,evidence_path,evidence_sha256"
        )
        evidence = hashlib.sha256(b"evidence").hexdigest()
        matrix_rows = [
            f"T{i:02d},true,PASS,test_case,logs/evidence.bin,{evidence}" for i in range(1, 48)
        ]
        matrix_path.write_text(matrix_header + "\n" + "\n".join(matrix_rows) + "\n")
        matrix_hash = hashlib.sha256(matrix_path.read_bytes()).hexdigest()
        (run / "validation").mkdir()
        (run / "validation/final.json").write_text(
            json.dumps(
                {
                    "run_id": run_id,
                    "execution_commit": commit,
                    "status": "PASS",
                    "regression_results": {
                        "run_id": run_id,
                        "path": "reports/regression.json",
                        "sha256": reg_hash,
                    },
                    "validation_matrix": {
                        "path": "reports/matrix.csv",
                        "sha256": matrix_hash,
                    },
                }
            )
            + "\n"
        )
        return run

    good = prepare("strict-good")
    registry = tmp_path / "strict-registry"
    registry.mkdir()
    record = finalize(
        good,
        registry / "good.json",
        phase="8D-4C1R",
        repository_commit=commit,
        execution_commit=commit,
        strict_execution_binding=True,
        predecessor_run_id="prev",
        schema_methodology_version="v2",
        validation_status="PASS",
        validation_artifact="validation/final.json",
    )
    assert record["generator_commit"] == commit
    assert record["execution_commit"] == commit
    assert record["freeze_operation_commit"] == commit
    assert validate_frozen_run(good, record) == []
    (good / "logs/evidence.bin").write_bytes(b"changed")
    assert validate_frozen_run(good, record)
    bad = prepare("strict-bad")
    with pytest.raises(ValueError, match="execution commit must match"):
        finalize(
            bad,
            registry / "bad.json",
            phase="8D-4C1R",
            repository_commit=commit,
            execution_commit="f" * 40,
            strict_execution_binding=True,
            predecessor_run_id="prev",
            schema_methodology_version="v2",
            validation_status="PASS",
            validation_artifact="validation/final.json",
        )
    assert not (registry / "bad.json").exists()
    bad_log = prepare("strict-bad-log")
    (bad_log / "logs/pytest.log").unlink()
    with pytest.raises(ValueError, match="regression log_path hash mismatch"):
        finalize(
            bad_log,
            registry / "bad-log.json",
            phase="8D-4C1R",
            repository_commit=commit,
            execution_commit=commit,
            strict_execution_binding=True,
            predecessor_run_id="prev",
            schema_methodology_version="v2",
            validation_status="PASS",
            validation_artifact="validation/final.json",
        )
    assert not (registry / "bad-log.json").exists()

    phase_specific = prepare("strict-phase-specific-matrix")
    matrix_path = phase_specific / "reports/matrix.csv"
    matrix_text = matrix_path.read_text()
    for number in range(1, 48):
        matrix_text = matrix_text.replace(f"T{number:02d},", f"C2-T{number:02d},")
    matrix_path.write_text(matrix_text)
    final_path = phase_specific / "validation/final.json"
    final_validation = json.loads(final_path.read_text())
    final_validation["validation_matrix"]["requirement_ids"] = [
        f"C2-T{number:02d}" for number in range(1, 48)
    ]
    final_validation["validation_matrix"]["sha256"] = hashlib.sha256(
        matrix_path.read_bytes()
    ).hexdigest()
    final_path.write_text(json.dumps(final_validation) + "\n")
    phase_record = finalize(
        phase_specific,
        registry / "phase-specific.json",
        phase="8D-4C2",
        repository_commit=commit,
        execution_commit=commit,
        strict_execution_binding=True,
        predecessor_run_id="prev",
        schema_methodology_version="v2",
        validation_status="PASS",
        validation_artifact="validation/final.json",
    )
    assert phase_record["status"] == "FINALIZED"


def test_finalize_rejects_validation_from_another_run(tmp_path):
    run = tmp_path / "run-id-check"
    (run / "manifests").mkdir(parents=True)
    write_selected_input_manifest(run)
    (run / "artifact.csv").write_text("value\n1\n", encoding="utf-8")
    (run / "validation").mkdir()
    (run / "validation" / "phase-8d1r-final-validation.json").write_text(
        '{"run_id":"some-other-run","status":"PASS"}\n', encoding="utf-8"
    )
    registry = tmp_path / "registry-id-check"
    registry.mkdir()
    with pytest.raises(ValueError, match="run_id"):
        finalize(
            run,
            registry / "run.json",
            phase="8D-4A",
            repository_commit="test",
            predecessor_run_id=None,
            schema_methodology_version="test-v1",
            validation_status="PASS",
        )
    assert not (run / "SHA256SUMS").exists()


def test_frozen_run_rejects_symlinked_directory(tmp_path):
    from pipeline.historical_archive import validate_frozen_run

    run = tmp_path / "frozen-symlink"
    (run / "manifests").mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()
    (external / "payload.json").write_text("{}\n")
    (run / "linked").symlink_to(external, target_is_directory=True)
    errors = validate_frozen_run(run, {})
    assert "run contains a symlink" in errors


def test_freeze_recovers_interruption_after_sums_publication(tmp_path, monkeypatch):
    import pipeline.historical_archive_freeze as freeze_module

    run = tmp_path / "run-recover"
    (run / "manifests").mkdir(parents=True)
    write_selected_input_manifest(run)
    (run / "validation").mkdir()
    (run / "validation" / "phase-8d1r-final-validation.json").write_text(
        json.dumps({"run_id": run.name, "status": "PASS"}) + "\n", encoding="utf-8"
    )
    (run / "artifact.json").write_text('{"x":1}\n', encoding="utf-8")
    registry = tmp_path / "registry-recover"
    registry.mkdir(mode=0o700)
    target = registry / "run.json"
    publish = freeze_module._publish_exclusive

    def interrupt(pending, final):
        raise OSError("simulated crash before external record publication")

    monkeypatch.setattr(freeze_module, "_publish_exclusive", interrupt)
    with pytest.raises(OSError):
        finalize(
            run,
            target,
            phase="8D-1R",
            repository_commit="test",
            predecessor_run_id=None,
            schema_methodology_version="test-v1",
            validation_status="PASS",
        )
    assert (run / "SHA256SUMS").exists()
    assert target.with_suffix(".json.pending").exists()
    monkeypatch.setattr(freeze_module, "_publish_exclusive", publish)
    record = finalize(
        run,
        target,
        phase="8D-1R",
        repository_commit="test",
        predecessor_run_id=None,
        schema_methodology_version="test-v1",
        validation_status="PASS",
    )
    assert record["status"] == "FINALIZED"
    assert validate_frozen_run(run, record) == []


def test_freeze_does_not_delete_recovery_artifacts_before_validation(tmp_path):
    run = tmp_path / "run-invalid-recovery"
    (run / "manifests").mkdir(parents=True)
    write_selected_input_manifest(run)
    (run / "validation").mkdir()
    validation = run / "validation" / "phase-8d1r-final-validation.json"
    validation.write_text(json.dumps({"run_id": run.name, "status": "PASS"}) + "\n")
    artifact = run / "artifact.json"
    artifact.write_text('{"x":1}\n')
    registry = tmp_path / "registry-invalid-recovery"
    registry.mkdir()
    record_path = registry / "run.json"
    record = finalize(
        run,
        record_path,
        phase="8D-4A",
        repository_commit="test",
        predecessor_run_id=None,
        schema_methodology_version="test-v1",
        validation_status="PASS",
    )
    # Simulate an interruption leaving matching transaction sidecars, then
    # corrupt a listed file. Recovery must preserve evidence of the failure.
    pending_record = record_path.with_suffix(".json.pending")
    pending_sums = run / "SHA256SUMS.pending"
    pending_record.write_text(json.dumps(record))
    pending_sums.write_bytes((run / "SHA256SUMS").read_bytes())
    artifact.write_text('{"x":2}\n')
    with pytest.raises(ValueError, match="invalid"):
        finalize(
            run,
            record_path,
            phase="8D-4A",
            repository_commit="test",
            predecessor_run_id=None,
            schema_methodology_version="test-v1",
            validation_status="PASS",
        )
    assert pending_record.exists()
    assert pending_sums.exists()


def test_freeze_recovery_validates_before_registry_publication(tmp_path, monkeypatch):
    import pipeline.historical_archive_freeze as freeze_module

    run = tmp_path / "run-invalid-prepublication"
    (run / "manifests").mkdir(parents=True)
    write_selected_input_manifest(run)
    (run / "validation").mkdir()
    (run / "validation" / "phase-8d1r-final-validation.json").write_text(
        json.dumps({"run_id": run.name, "status": "PASS"}) + "\n"
    )
    artifact = run / "artifact.json"
    artifact.write_text('{"x":1}\n')
    registry = tmp_path / "registry-prepublication"
    registry.mkdir()
    target = registry / "run.json"
    publish = freeze_module._publish_exclusive
    monkeypatch.setattr(
        freeze_module,
        "_publish_exclusive",
        lambda pending, final: (_ for _ in ()).throw(OSError("simulated interruption")),
    )
    with pytest.raises(OSError):
        finalize(
            run,
            target,
            phase="8D-4A",
            repository_commit="test",
            predecessor_run_id=None,
            schema_methodology_version="test-v1",
            validation_status="PASS",
        )
    artifact.write_text('{"x":2}\n')
    with pytest.raises(ValueError, match="prepared freeze failed"):
        finalize(
            run,
            target,
            phase="8D-4A",
            repository_commit="test",
            predecessor_run_id=None,
            schema_methodology_version="test-v1",
            validation_status="PASS",
        )
    assert not target.exists()
    assert target.with_suffix(".json.pending").exists()
    monkeypatch.setattr(freeze_module, "_publish_exclusive", publish)


def test_offline_builder_emits_archive_and_cutoff_views_deterministically(tmp_path):
    c4 = tmp_path / "c4"
    r4 = tmp_path / "r4"
    for folder in (c4 / "indexes", c4 / "manifests", r4):
        folder.mkdir(parents=True, exist_ok=True)
    (r4 / "seed.txt").write_text("r4", encoding="utf-8")
    (r4 / "SHA256SUMS").write_text(
        f"{hashlib.sha256(b'r4').hexdigest()}  seed.txt\n", encoding="utf-8"
    )
    names = {
        "phase-8c4-coverage-matrix.csv": ["coverage_type"],
        "phase-8c4-retrospective-endpoint-series.csv": ["series_id"],
        "phase-8c4-comparability-matrix.csv": ["reason_and_limit"],
        "phase-8c4-evidence-link-reconciliation.csv": ["r4_present"],
        "phase-8c4-assessment-limitations.csv": ["cutoff"],
        "phase-8c4-input-reconciliation.csv": ["artifact"],
    }
    for filename, headers in names.items():
        with (c4 / "indexes" / filename).open("w", newline="", encoding="utf-8") as stream:
            csv.writer(stream).writerow(headers)
    dims = {
        "candidate_indicator": "cpi",
        "series_id": "CPI-X",
        "region_normalized_for_candidate_matching": "JPN",
        "population": "households",
        "period": "2020-11",
        "unit": "index",
        "base_year": "2020",
    }
    with (c4 / "indexes" / "phase-8c4-observation-crosswalk.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        fields = [
            "observation_id",
            "artifact_row_id",
            "canonical_statistical_fact_id",
            "alias_or_revision_group",
            "duplicate_class",
            "candidate_dimensions",
            "value",
            "source_id",
            "source_version_id",
            "observation_mode",
            "cutoff",
            "source_artifact",
            "source_role",
            "record_status",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerow(
            {
                "observation_id": "obs-a",
                "artifact_row_id": "source:row1",
                "canonical_statistical_fact_id": "legacy-fact",
                "candidate_dimensions": json.dumps(dims),
                "value": "101.2",
                "source_id": "src",
                "source_version_id": "v1",
                "observation_mode": "point_in_time_reconstruction",
                "source_artifact": "source.csv",
                "source_role": "measurement_or_missing_observation_record",
                "record_status": "unreviewed",
            }
        )
    (c4 / "manifests" / "input-manifest.json").write_text('{"inputs": []}\n', encoding="utf-8")
    entries = []
    for path in sorted(path for path in c4.rglob("*") if path.is_file()):
        entries.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(c4)}")
    (c4 / "SHA256SUMS").write_text("\n".join(entries) + "\n", encoding="utf-8")
    first, second = tmp_path / "one" / "same-run", tmp_path / "two" / "same-run"
    build(c4, first, r4)
    build(c4, second, r4)

    def hashes(root):
        return {
            path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*")
            if path.is_file()
        }

    assert hashes(first) == hashes(second)
    archive = list(
        csv.DictReader((first / "indexes" / "phase-8d1-observation-archive-index.csv").open())
    )
    assert len(archive) == 1
    source_versions = list(
        csv.DictReader((first / "indexes" / "phase-8d1-source-version-catalog.csv").open())
    )
    assert source_versions[0]["publication_date"] == "unknown"
    assert "dataset_updated_at" in source_versions[0]
    cutoffs = list(
        csv.DictReader((first / "indexes" / "phase-8d1-cutoff-reference-index.csv").open())
    )
    assert len(cutoffs) == 0


@pytest.mark.parametrize(
    "value,expected",
    [
        ("0", True),
        ("-2.5", True),
        ("NaN", False),
        ("sNaN", False),
        ("Infinity", False),
        ("-Infinity", False),
        ("", False),
        ("unknown", False),
        ("word", False),
        (None, False),
    ],
)
def test_numeric_observation_requires_finite_numeric_value(value, expected):
    assert is_numeric_observation(value, "confirmed") is expected


def test_numeric_observation_excludes_failed_roles():
    assert not is_numeric_observation("10", "retrieval_failed")
    assert not is_numeric_observation("10", "unconfirmed")
    assert not is_numeric_observation("10", "confirmed", record_role="cutoff_reference")
    assert not is_numeric_observation(
        "10", "confirmed", revision_status="metadata_revision_of_3A_WDI_fact"
    )


def test_cutoff_eligibility_parses_instants_and_keeps_date_precision_conservative():
    def check(available, precision="datetime"):
        return validate_cutoff_reference(
            observation_mode="point_in_time_reconstruction",
            cutoff="2020-12-31",
            available_at=available,
            date_precision=precision,
            cutoff_timezone="Asia/Tokyo",
        )

    assert not check("2020-12-31T14:59:59Z")
    assert check("2020-12-31T15:00:00Z")
    assert not check("2020-12-31T15:00:00+09:00")
    assert check("2021-01-01T00:00:00+09:00")
    assert check("2020-12-31", "date")
    assert check("2020-12", "month")
    assert check("2020", "year")
    assert check("2020-12-30T10:00:00")
    assert check("bad-value")
    assert validate_cutoff_reference(
        observation_mode="retrospective_revised", cutoff="2020-12-31", available_at="2019-01-01"
    )


def test_ambiguous_reference_is_order_independent_and_never_picks_first():
    ref = {"legacy_observation_id": "legacy", "source_id": "s", "value": "1"}
    candidates = [
        {
            "archive_record_ref": "b",
            "legacy_observation_id": "legacy",
            "source_id": "s",
            "value": "1",
        },
        {
            "archive_record_ref": "a",
            "legacy_observation_id": "legacy",
            "source_id": "s",
            "value": "1",
        },
    ]
    forward = resolve_reference_candidates(ref, candidates)
    reverse = resolve_reference_candidates(ref, list(reversed(candidates)))
    assert forward == reverse
    assert forward["resolution_status"] == "ambiguous"
    assert forward["archive_record_ref"] == ""


def test_pit_reference_cannot_resolve_to_retrospective_candidate():
    result = resolve_reference_candidates(
        {
            "legacy_observation_id": "legacy",
            "source_id": "s",
            "value": "1",
            "observation_mode": "point_in_time_reconstruction",
            "cutoff": "2022-12-31",
        },
        [
            {
                "archive_record_ref": "r1",
                "legacy_observation_id": "legacy",
                "source_id": "s",
                "value": "1",
                "observation_mode": "retrospective_revised",
            }
        ],
    )
    assert result["resolution_status"] == "temporally_ineligible"
    assert not result["archive_record_ref"]


def test_unknown_identity_requires_scope_and_not_applicable_is_distinct():
    incomplete = attrs(currency="unknown")
    assert series_identity(incomplete, provenance_scope="source-a") != series_identity(
        incomplete, provenance_scope="source-b"
    )
    assert series_identity(incomplete, provenance_scope="source-a") != series_identity(
        attrs(currency="not_applicable"), provenance_scope="source-a"
    )
    with pytest.raises(ValueError):
        series_identity(incomplete)
    with pytest.raises(ValueError):
        fact_candidate_identity("series", "unknown")
    with pytest.raises(ValueError):
        observation_revision_identity("fact", "unknown", "unknown")


def test_coverage_rejects_nonfinite_and_inconsistent_counts():
    assert validate_coverage_record({"numerator": 1.5, "denominator": 2, "coverage": 0.75})
    assert validate_coverage_record({"numerator": 1, "denominator": 2, "coverage": 0.9})
    assert validate_coverage_record({"numerator": 0, "denominator": 0, "coverage": 0})
    assert validate_coverage_record({"numerator": 0, "denominator": 0, "coverage": float("nan")})
    assert validate_coverage_record({"numerator": -1, "denominator": None, "coverage": None})
    assert validate_coverage_record({"numerator": None, "denominator": -1, "coverage": None})


def test_acquisition_retry_has_distinct_identity():
    first = acquisition_attempt_identity(
        source_url="https://example.test/data",
        request_started_at="2026-12-07T00:00:00Z",
        retry_number=0,
    )
    retry = acquisition_attempt_identity(
        source_url="https://example.test/data",
        request_started_at="2026-12-07T00:00:01Z",
        retry_number=1,
    )
    assert first != retry

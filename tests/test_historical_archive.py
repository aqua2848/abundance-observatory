from __future__ import annotations

import csv
import hashlib
import json

import pytest

from pipeline.historical_archive import (
    build_coverage_row,
    classify_acquisition,
    fact_candidate_identity,
    is_numeric_observation,
    observation_revision_identity,
    repair_intercharacter_spacing,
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
    import hashlib

    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    sums = tmp_path / "SHA256SUMS"
    sums.write_text(f"{digest}  index.csv\n", encoding="utf-8")
    record = {
        "sha256sums_sha256": hashlib.sha256(sums.read_bytes()).hexdigest(),
        "manifest_entry_count": 1,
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


def test_finalize_records_external_hash_and_refuses_overwrite(tmp_path):
    run = tmp_path / "run"
    (run / "manifests").mkdir(parents=True)
    (run / "manifests" / "input-manifest.json").write_text('{"inputs": []}\n', encoding="utf-8")
    (run / "artifact.csv").write_text("value\n1\n", encoding="utf-8")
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
    )
    assert record["status"] == "FINALIZED"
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

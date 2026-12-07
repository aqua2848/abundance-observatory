from __future__ import annotations

import pytest

from pipeline.historical_protection import build_protection_manifest, validate_protection_manifest


def test_protection_manifest_checks_each_file_and_exact_scope(tmp_path):
    (tmp_path / "observations").mkdir()
    (tmp_path / "observations" / "a.json").write_text("{}\n")
    manifest = build_protection_manifest(tmp_path, ["observations/a.json"])
    assert validate_protection_manifest(
        tmp_path, manifest, expected_paths=["observations/a.json"]
    ) == []
    (tmp_path / "observations" / "a.json").write_text('{"changed":true}\n')
    assert "protected file hash mismatch: observations/a.json" in validate_protection_manifest(
        tmp_path, manifest
    )


@pytest.mark.parametrize("path", ["../escape", "/absolute/path", ""])
def test_protection_manifest_rejects_unsafe_paths(tmp_path, path):
    with pytest.raises(ValueError, match="unsafe"):
        build_protection_manifest(tmp_path, [path])


def test_protection_manifest_rejects_symlink(tmp_path):
    target = tmp_path / "target.json"
    target.write_text("{}\n")
    (tmp_path / "link.json").symlink_to(target)
    with pytest.raises(ValueError, match="regular file"):
        build_protection_manifest(tmp_path, ["link.json"])


def test_validator_detects_missing_and_extra_protected_files(tmp_path):
    (tmp_path / "one").write_text("1")
    manifest = build_protection_manifest(tmp_path, ["one"])
    assert validate_protection_manifest(tmp_path, manifest, expected_paths=["one", "two"])

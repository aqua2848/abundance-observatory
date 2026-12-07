"""Create and verify explicit file-level protection manifests for historical runs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_protection_manifest(root: str | Path, paths: list[str]) -> dict[str, Any]:
    """Hash a declared set of files; paths must be relative and resolve within root."""
    base = Path(root).resolve(strict=True)
    entries: list[dict[str, str]] = []
    if len(paths) != len(set(paths)):
        raise ValueError("protected paths must be unique")
    for relative in sorted(paths):
        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts or not relative:
            raise ValueError(f"unsafe protected path: {relative}")
        path = base / candidate
        if path.is_symlink() or not path.is_file() or base not in path.resolve().parents:
            raise ValueError(f"protected path must be a regular file beneath root: {relative}")
        entries.append({"path": candidate.as_posix(), "sha256": _sha256(path)})
    if not entries:
        raise ValueError("protection manifest cannot be empty")
    return {"root": str(base), "entry_count": len(entries), "entries": entries}


def validate_protection_manifest(
    root: str | Path, manifest: dict[str, Any], *, expected_paths: list[str] | None = None
) -> list[str]:
    """Check entry shape, exact declared scope, file types, and hashes."""
    errors: list[str] = []
    base = Path(root).resolve(strict=True)
    entries = manifest.get("entries")
    if manifest.get("root") != str(base):
        errors.append("protection manifest root mismatch")
    if not isinstance(entries, list) or manifest.get("entry_count") != len(entries):
        return errors + ["protection manifest entry_count mismatch"]
    paths: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            errors.append("invalid protection entry")
            continue
        relative = entry["path"]
        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts or not relative:
            errors.append(f"unsafe protected path: {relative}")
            continue
        paths.append(candidate.as_posix())
        path = base / candidate
        if path.is_symlink() or not path.is_file():
            errors.append(f"protected file missing or symlinked: {relative}")
        elif _sha256(path) != entry.get("sha256"):
            errors.append(f"protected file hash mismatch: {relative}")
    if len(paths) != len(set(paths)):
        errors.append("duplicate protected path")
    if expected_paths is not None and sorted(paths) != sorted(expected_paths):
        errors.append("protected file set differs from explicit expected paths")
    return errors


def write_manifest(path: str | Path, manifest: dict[str, Any]) -> None:
    """Write deterministic JSON for a protection manifest."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )

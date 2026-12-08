# Historical acquisition inputs and version pins

## New-run input contract

New historical runs use a versioned input manifest. Git-managed code, methodology, and configuration require repository identity, a full commit object ID, repository-relative path, and SHA-256 of the blob. The generator itself is pinned the same way. Git object identity and file content hash are distinct checks. The reader uses the specified commit without changing the current worktree and refuses missing commits, missing paths, symlinks, submodules, and unresolved Git LFS pointers.

External raw files, private configuration, and predecessor-run artifacts are copied into immutable run-local snapshots and checked by SHA-256. The manifest retains the originating run/artifact or source path. A snapshot is refused if its destination already exists. Runtime metadata records Python, OS, architecture, locale/timezone, the dependency-lock hash, schema/methodology identifiers, and generator pin, without recording secret environment values.

The verifier does not fetch missing Git objects automatically and never substitutes a current worktree file. An unavailable pinned commit is a hard failure. Existing legacy manifests remain readable in audit-only mode; absent historical pins are reported as missing and are not inferred from later matching content.

## Long-term retention options

Full commit pins are the primary reproducibility reference while the repository object remains available. Immutable snapshots preserve the exact critical inputs used by a run. A Git bundle can additionally retain necessary history but adds storage and refresh management. A lockfile narrows dependency resolution but cannot guarantee future operating-system, compiler, package-index, or hardware equivalence. Runs should record these distinctions and avoid claiming bitwise environment restoration unless it was actually tested.

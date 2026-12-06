# Repository guidance

- Follow `docs/implementation-plan.md` and the requested phase boundaries. Do not start later phases without developer approval.
- Treat `data/observations/` as public historical records. Never replace missing values with zero, delete previously collected data on fetch failure, or rewrite old snapshots in place.
- Keep UI DEMO data explicitly labeled and outside the observation/scoring pipeline.
- Do not enable an indicator for scoring until its definition, unit, region, source, normalization evidence, weight, update cadence, freshness limit, and reuse terms are recorded.
- Keep source type separate from verification status. Preserve negative results, corrections, and retractions with provenance.
- Do not add API keys to source or frontend bundles. Use Actions secrets for approved collectors and least-privilege workflow permissions.
- Run the checks documented in `README.md` after code changes. Record outcomes and open questions in `docs/progress.md`.
- Do not create or publish a GitHub repository, push, or deploy without explicit approval.
- Do not leave expensive-to-recreate evidence, packets, stores, source versions, scripts, or validation logs only in `/tmp`. Persist private research artifacts outside the public repository and verify their hashes before ending the session.
- Decide publication permission and persistence needs independently. Unpublished or redistribution-restricted source material belongs in an access-restricted local data directory, never in Git.
- Preserve the original source files, HTTP headers, retrieval timestamps, generator scripts, packets, stores, validation results, and provenance manifests for historical backfill runs. Do not overwrite earlier runs.
- Before closing a session, confirm that durable copies are readable from the normal WSL2 environment and that `SHA256SUMS` verifies.
- A newly retrieved source version is not automatically the same as a previous version, even when its URL and reported values match. Record the new retrieval time, content hash, and edition separately.

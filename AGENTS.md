# Repository guidance

- Follow `docs/implementation-plan.md` and the requested phase boundaries. Do not start later phases without developer approval.
- Treat `data/observations/` as public historical records. Never replace missing values with zero, delete previously collected data on fetch failure, or rewrite old snapshots in place.
- Keep UI DEMO data explicitly labeled and outside the observation/scoring pipeline.
- Do not enable an indicator for scoring until its definition, unit, region, source, normalization evidence, weight, update cadence, freshness limit, and reuse terms are recorded.
- Keep source type separate from verification status. Preserve negative results, corrections, and retractions with provenance.
- Do not add API keys to source or frontend bundles. Use Actions secrets for approved collectors and least-privilege workflow permissions.
- Run the checks documented in `README.md` after code changes. Record outcomes and open questions in `docs/progress.md`.
- Do not create or publish a GitHub repository, push, or deploy without explicit approval.

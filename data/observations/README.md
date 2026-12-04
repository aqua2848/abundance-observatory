# Observation data

- `world_bank.json` contains WDI values collected on 2026-12-04 for three indicators in World/Japan/US. Records include source metadata, retrieval time, WDI update date, attribution and revision number.
- The file is append-only: unchanged observations are not duplicated; corrected values are appended with a higher revision. A failed or incomplete collection leaves this history untouched.
- `mvp.json` remains an empty data-contract fixture.
- UI-only DEMO chart points live in `frontend/src/data/demo.ts`; they are not observations and must never enter the observation or scoring pipeline.
- Collected indicators are descriptive only. They are not enabled for ATI or axis scoring.

# Historical acquisition operations (Phase 8D-4C1)

## Scope

Historical acquisition separates planning references, acquisition tasks, request attempts, immutable raw artifacts, source-version candidates, observations, cutoff references, validation, and human review. Many plan cells may point to one task, and one artifact may serve several tasks. Neither a plan row nor a successful request is an observation approval.

Phase 8D-4C1 enables only injected `MockTransport`. It intentionally has no production HTTP transport. External retrieval requires source-specific review of terms, request scope, rate policy, expected format, and an explicit later-phase authorization. A local test server is allowed only in explicit test mode.

## Task and attempt handling

Task identity is derived from canonicalized plan/version and source/series/region/mode scope. PIT cutoff cells remain references to potential source vintages; when query boundaries have not been verified they are grouped as a native-range-unknown blocked task, not expanded into invented requests. Attempts are append-only JSONL events. Request start, finish, HTTP metadata, body hash, retry reason, and raw-artifact reference are separate from the observation period, source publication date, and review state.

## Checkpoint and restart

The job binds `plan_id`, `plan_version`, `plan_hash`, and `tasks_hash`. A single-worker lock prevents accidental concurrent starts for the same job. Atomic local checkpoint updates and content-addressed raw files support restart. If a request may have reached an external service but no terminal event exists, its outcome is recorded as unknown and quarantined; exact-once external requests are not claimed. Verified raw content can be reused after a crash without creating another local artifact.

## Retry and source pacing

Retry limits, exponential backoff, `Retry-After`, a minimum source interval, hourly and daily budgets, task/runtime limits, and source pacing state are explicit. Retryable transport failures and selected HTTP statuses are bounded. Authorization/access denial and policy rejection do not trigger unrestricted retries. Production source-specific values must be established in 8D-4C2/4C3.

## Rights and validation

Access, automation, storage, retention, transformation, derived publication, raw redistribution, attribution, authentication, cost, rate limits, and evidence of terms are separate policy fields. Unknown is not permission. Raw content is not usable as validated input until size, media type, response status, body hash, and expected structure have been checked. Content-address deduplication does not establish semantic source-version identity.

## Limits

Current code does not send real HTTP requests. DNS rebinding, proxy behavior, and a production HTTP client's redirect/TLS behavior are therefore not end-to-end proven. The current worker is single-process; no distributed locking or parallel-worker safety is claimed. The offline tests establish local validation, policy checks, mock retry behavior, recovery boundaries, and deterministic plan/task mapping only.

## CLI examples

Run from the repository root:

```sh
uv run python -m scripts.historical_acquisition map-plan \
  --csv /path/to/phase-8d4b-planned-coverage-cells.csv \
  --plan-id 8d4b-indicator-plan-r2 --plan-version <plan-sha256> \
  --output /private/run/indexes/tasks.json
uv run python -m scripts.historical_acquisition dry-run --job /private/run/job
uv run python -m scripts.historical_acquisition inspect --job /private/run/job
uv run python -m scripts.historical_acquisition attempts --job /private/run/job
uv run python -m scripts.historical_acquisition validate-inputs \
  --manifest /private/run/manifests/input-manifest.json --repo .
```

`mock-run` additionally requires a response-fixture file and explicit `--terms-status permitted`; it accepts only the in-process mock transport. There is no external-request subcommand in this phase.

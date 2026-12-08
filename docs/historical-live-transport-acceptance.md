# Historical live transport acceptance gate

Phase 8D-4C1R keeps production HTTP disabled. Before C3 enables any live transport, all of these gates must pass for the specific source and operation:

- A reviewed source policy separately allows access, automation, storage, retention, transformation, derived publication, redistribution, attribution, authentication, and rate limits. `unknown` or `review_required` denies execution.
- HTTPS, approved host and port, verified TLS, explicit proxy policy, bounded connect/read/overall timeout, redirect count, and response/expanded-size budgets are configured.
- DNS answers are resolved and checked against loopback, private, link-local, multicast, reserved and metadata-service ranges at connection time. The connected address must be pinned or revalidated to prevent rebinding. Redirects repeat the same checks.
- Streaming writes use bounded temporary files, validate complete transfer and expected media format, fsync, hash, then atomically publish immutable content-addressed artifacts. Partial bodies remain quarantined.
- Retry-After is honored without shortening server delays. Source and host rate limits, hourly/daily request budgets, task/run budgets and pause state persist across restart.
- Secrets are supplied only through an approved secret store and never enter request fingerprints, URLs, headers in logs, exceptions, manifests, raw metadata or archives. Signed URLs and nested configuration are redacted.
- The HTTP client cannot bypass the policy layer. A production request requires explicit run authorization, source policy ID, request budget, and audit attempt creation before network access.
- Integration tests use a controlled test server and verify DNS/redirect/proxy/TLS/partial-response behavior. Public-internet access is not used for the safety test suite.
- Run an approved limited trial, inspect every attempt and raw artifact, verify terms and preservation conditions, then separately review content, source version, PIT eligibility and observations.

The current mock transport does not establish that these network-level guarantees are implemented. C3 remains blocked until the live client and the controlled integration tests exist and pass.

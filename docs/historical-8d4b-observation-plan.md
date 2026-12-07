# Historical observation plan design — Phase 8D-4B

**Status:** review proposal, unreviewed. This document operationalizes the existing indicator catalog for planning only. It does not confirm a dataset, series code, current access, publication terms, observation, evidence, or hypothesis assessment. No external source was queried in Phase 8D-4B.

## Retained framework

Keep the ten domain IDs, H1–H7 definitions, nine observation aspects, three parallel views (L1 technical change, L2 economic/social diffusion, L3 life benefits), and two independent indicator classifications: Core/Driver/Context and leading/outcome/contextual. The three layers are not a causal chain and a measurement in one layer does not establish a result in another. Preserve the existing 64 candidate IDs and lineage and the 448 indicator-to-hypothesis links.

## Candidate series and source references

An indicator is a conceptual measure; a series candidate fixes a proposed unit, population, region, frequency, price basis and method boundary. Editions, benchmark versions, currencies, denominators and seasonal adjustment can create separate series. The 8D-4B private package retains 64 indicators and derives series candidates only from definitions explicitly present in the selected catalog, including distinct known dimensions. Unknown attributes stay unknown; no candidate row represents an acquired or confirmed series.

Source candidates copy the provider, dataset/key, URL and terms text from the selected 8D-2 catalog. A label `verified_from_existing_implementation` only means that an earlier local implementation or saved run used that source family; it does not assert current accessibility, exact series fit, PIT vintage or permission to redistribute. Each source needs 8D-4C verification before use.

## Schedule and plan-cell frames

Preserve the 39 approved schedule dates from the selected 8D-2 run: annual 2010–2019, half-year 2020–2022, quarterly 2023–2025, and monthly January–November 2026. The schedule is independent of source observation and release frequency. A year or month of statistics is not available merely because a cutoff exists. An annual observation reused at later cutoffs is a cutoff reference, not a new fact.

The 8D-2 plan contains three distinct frames: 144 named series/region/mode scopes, 30 Japan pilot target combinations, and 39 schedule rows. Do not add these into one denominator. The 8D-4B proposal expands the preselected PIT scopes over the schedule and retains retrospective scopes at native-frequency ranges pending source-specific period granularity. The separate 30-cell pilot frame remains crosswalk-unresolved and is not added again. This is a candidate denominator, not an approved full investigation universe. Reviewers may accept, defer, or exclude cells only with a versioned reason; difficulty of retrieval alone is not a valid exclusion reason.

Plan-selection class (required/optional/deferred) is separate from readiness status (for example source-unconfirmed, applicability-unknown, access-restricted, or methodology-blocked) and from acquisition results. Planned, PIT, Retrospective and Archive Coverage have separate denominators. Undefined or zero denominators yield null/not-applicable; no percentage is inferred. Coverage is not an abundance score.

## Region selection

Japan is the primary region for Japanese labor, household cost, institutions and necessary-needs design. Use a WLD series only when an official global aggregate is available; do not construct it as an unweighted country mean. US, China and EU are selective comparison candidates when the same measure and population can be supported. EU boundary/vintage changes and subnational Japanese variation must remain explicit. Do not form a universal indicator-by-region-by-cutoff product.

## Basic-needs and necessary-hours planning

Retain B1 survival/safety, B2 dignity/social participation (central reference), and B3 general-life reference. B1/B2/B3 are conceptual standards, not completed baskets. The 2025 fixed standard remains a first candidate, not a confirmed base. Keep the fixed and era-adaptive models separate and version any need, quantity, quality or essential-gate changes. Households' observed mean spending is not itself a needs standard.

The four existing necessary-hours indicators remain unchanged. Inputs must align household, geography, period, wage denominator, tax/insurance rule and benefit eligibility. P50 hourly earnings is the main wage candidate; P10/P25/P75/P90, mean and minimum wage are sensitivity candidates only if observed from compatible sources. Missing mandatory inputs make the measure uncomputable, not zero.

Cash prices, out-of-pocket payments, targeted subsidies, cash benefits, in-kind service, social supply cost, legal eligibility, effective access and sufficiency are separate. Money transferred to a household can fund a payment; it does not make that payment disappear. In-kind services require a matched need and access/quality check and must not be counted again as cash. Unpaid household/care/admin/travel time is supplemental and distinct from paid, required-paid, commuting, life-maintenance and free time.

## Review status and boundaries

All 8D-4B rows remain `unreviewed`; the plan is not selected and the run is not a finalized observation run. No historical data or hypothesis assessments change. The next source checks are planned in `phase-8d4b-external-verification-plan.csv` for 8D-4C. D20 (commit-pinned input versions and offline replay) is registered as a high-priority blocker before Phase 8E full observation, but not a blocker for this plan proposal.

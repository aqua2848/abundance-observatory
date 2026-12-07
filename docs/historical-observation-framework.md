# Historical observation framework (Phase 8D-2)

**Status:** method and planning specification; no historical observation, evidence, or hypothesis assessment is approved by this document. **Version:** `historical-observation-framework-1.0`.

## Purpose and independent dimensions

The framework records the path from technical possibility to lived outcomes without assuming that one causes or precedes another. Three layers are parallel views, not maturity levels, scores, or an additive index.

| Layer | Scope | Examples | Does not establish |
|---|---|---|---|
| L1 Technical change | Feasibility, capability, technical performance/cost, scientific knowledge | AI task benchmark; robot capability trial; edition-specific LCOE | Adoption, labor saved, household benefit |
| L2 Economic/social diffusion | Use, diffusion, human labor input, productivity, supply capacity and delivered unit cost | AI use survey; robot operational stock; output per labor hour | Broad distribution or lower basic-needs burden |
| L3 Lived benefit | Household burden/resources, distribution, required hours, employment-independent security, access to services | matched disposable income; defined needs-hours model; effective health access | Causation by a particular technology |

Assign one primary layer and zero or more related layers to a measurement. A second display is a separate claim about what the measure means, not a second count. Do not infer movement in L2/L3 from L1.

## Ten domains and nine observation aspects

The formal domain IDs remain `intelligence`, `science`, `robotics`, `energy`, `production`, `work`, `institutions`, `living-cost`, `distribution`, and `health`. Domains can span layers. `production` has the subdomains manufacturing, logistics, and agriculture; it remains one formal domain.

The nine aspects remain independent: technical feasibility; actual use; diffusion; human labor input; delivered unit supply cost; household burden; distribution of productivity gains; required labor time; and the employment–security link. The machine-readable vocabulary is `config/historical_observation_framework.json`, validated by `schemas/historical/observation-framework.schema.json`.

## Priority and signal-role axes

`Core`, `Driver`, and `Context` are observation-priority classes. Core measures a lived or supply outcome central to the question; Driver measures a potentially enabling or limiting factor; Context supports interpretation. These are not weights. Existing `leading`, `outcome`, and `contextual` signal roles are retained independently; neither axis implies the other.

Each indicator has a rationale for its priority class. Its desired direction is `higher`, `lower`, `conditional`, or `not_directional`; conditional measures must state the conditions and are not mechanically scored.

## Observation modes and 39-cutoff schedule

Keep `contemporaneous`, `point_in_time_reconstruction`, `retrospective_revised`, and `retrospective_evaluation` separate. The approved schedule is 2010–2019 year-end (10), 2020–2022 half-year (6), 2023–2025 quarter-end (12), and January–November 2026 month-end (11): 39 cutoffs. This phase defines the plan only; it does not collect, evaluate, or generate 39 reports.

An observation is stored once per series/geography/population/period/vintage. Cutoff references select a version by availability and eligibility; they do not copy observations. Annual data referenced by several cutoffs remains one annual observation. PIT requires a dated, eligible vintage and separate latestness/content checks. Current revised history and later evaluations never enter PIT.

## Planned target frame and coverage

The pilot plan uses named cohorts and explicit series-region-mode target cells. It is **not** the Cartesian product of every candidate, region, cutoff, and mode. The provisional cohort names preserve the 19 long-term candidate groups and 12 technical groups; split measurement series can map to one group. Each plan cell records its applicability, requested periods/cutoffs, frequency, source family, priority, rationale, and status. A target that has not been reviewed remains provisional.

Planned Coverage denominator is the set of active, in-scope plan cells for the declared plan revision. Numerators are separately reported as researched, numeric observations found, source-reported missing, failed, not researched, and excluded/out of scope. Do not call a proxy success for the named target series. PIT, Retrospective, and Archive coverage use their own denominators and rules in `historical-coverage-methodology.md`. Undefined/zero denominators yield null, not 0% or 100%. Coverage is not progress.

The legacy 95/60/30 cell counts are provisional planning artifacts, not this plan's denominator. Exact pilot-to-plan cell matches are recorded only where established; otherwise the crosswalk is null/unresolved.

## Planned Japanese basic-needs measures

Register four future measures: (1) labor income only; (2) labor income plus available public benefits; (3) those resources plus nonlabor income; and (4) coverage of basic needs by employment-independent social guarantees. These are definitions to operationalize, not computed values. Initial household assumptions are Japan, nationwide, age 40, one adult, renter, annual basis, no asset income in the base case, and representative hourly labor earnings plus period-specific tax/social insurance/available benefits. Fixed-quantity and era-adaptive standards are separate models. Food, housing, utilities, health, communications, transport, clothing, daily goods, leisure, and social participation are candidate basket components. No amount, basket, benefit model, or hour estimate is set here.

Private asset income is not population-wide social security. Work-contingent benefits and taxes may require solving a piecewise/nonlinear minimum-hours model.

## Review and interpretation

Indicator-level links identify a hypothesis relationship (`direct`, `limited_direct`, `leading_signal`, `contextual`, `counterevidence`, `unrelated`, or `unassessed`) and rationale. A missing legacy link becomes `unassessed`, never `unrelated` by inference. This is not an observed evidence direction. Evidence direction, directness, strength, maturity, eligibility, content verification, latestness, admissibility, and review status stay separate. H1/H2 use symmetric standards. Indicators and assessments remain descriptive and unreviewed; no ATI, weighting, rank, or arrival date is produced.

Research publication counts are not research efficiency; output is not productivity; productivity is not distribution; CPI is not a needs basket; hours worked are not required hours; statutory eligibility is not effective benefit adequacy. Scientific reproducibility, research time/cost, manufacturing/logistics/agricultural productivity, quality-adjusted supply cost, and employment-independent security remain explicit gaps.

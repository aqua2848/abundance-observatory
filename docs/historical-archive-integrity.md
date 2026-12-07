# Historical archive identity, coverage, and run integrity

## Scope and compatibility

This document defines additive logical management units for historical backfill. The v1.0 packet/store/report schemas remain the interchange and import format; the archive indexes are derived sidecars and do not replace packet records. A structurally valid legacy record may still be semantically unverified. Missing new metadata is `unknown`, never inferred as verified or usable.

## Logical data model

| Unit | Identity and purpose |
|---|---|
| Series | Stable measurement definition: indicator, geography and definition, population, measure/method, unit and denominator, base/currency/deflator, adjustment, frequency, aggregation, quality boundary, methodology version. Preserve source wording beside normalized attributes. Unknown differs from not applicable. |
| Statistical fact | Candidate measurement target: Series plus observation period and scope. It excludes value, retrieval time, run, and cutoff. Identity is a candidate until reviewed. |
| Observation revision | A dated value or explicit source-reported missing cell for a fact candidate, tied to source version and release status (initial, preliminary, final, revised, metadata correction). |
| Source / source version | Publisher or dataset identity / immutable retrieved edition or dataset vintage. Dataset update timestamps are not individual publication dates. |
| Evidence | A claim and locator from a source version, with content verification and hypothesis-specific admissibility separately recorded. |
| Acquisition attempt | Append-only request attempt, including timestamps, response metadata, limits, outcome, and error. A failed request is not an observation. |
| Cutoff reference | A relation from cutoff and mode to an existing observation revision/source version. It does not duplicate an observation. |
| Review event | Append-only verification, correction, exclusion, and approval history. Approval is not inferred from a technical validation. |

Physical storage may use packets, nested stores, and sidecar CSV/JSON indexes. Store top-level packet counts must not be reported as nested record counts.

## Identity and relationship rules

Series IDs are deterministic hashes of canonical measurement attributes. Source-native IDs and original labels remain available. CPI base years, raw/seasonally adjusted values, populations, denominators, and per-worker/per-hour productivity are separate Series. A matching value alone never confirms fact identity. Candidate relations include `confirmed_same_fact`, `candidate_same_fact`, `distinct_fact`, `observation_revision`, `metadata_revision`, `reproduced_source`, `repeated_acquisition`, `cutoff_reference`, and `unresolved`; semantic confirmation requires review.

Missing, not applicable, unknown, source-reported null, retrieval failure, not checked, and out-of-scope are distinct states. Only numeric values count as numeric observations. Metadata corrections do not add measurement facts. Repeated acquisitions and cutoff references do not increase unique observation-revision counts.

Time fields are separate: observation period, first publication, source-version publication, revision, dataset update, request start/response, saved time, content review, and cutoff. Every date has precision, timezone where applicable, and basis. File mtime is not retrieval time. PIT eligibility, latest-version status, content check, and hypothesis admissibility are independent.

## Archive and cutoff views

The observation archive indexes all selected acquisition and measurement records available in the approved inputs. It is not a claim of global completeness. A cutoff view contains references into that archive. Reusing an annual value at several cutoffs creates several references but only one observation revision. Modes remain `contemporaneous`, `point_in_time_reconstruction`, `retrospective_revised`, and `retrospective_evaluation`; retrospective records cannot be silently promoted to PIT.

## Four coverage lenses

* **Planned:** explicitly declared candidate × geography × period target cells. The denominator must state the frame and exclusions. Provisional candidate sets are not an approved complete plan.
* **PIT:** planned or explicitly scoped cutoff cells with eligible source version, confirmed numeric value, content check, latestness, and admissibility reported separately.
* **Retrospective:** observation periods with a value, missing cell, and comparability status. The packet cutoff is not the observation year.
* **Archive:** acquisition attempts and source versions with success, original-file persistence/hash, content review, and reuse terms.

Every result states numerator, denominator, scope, and exclusions. A zero/undefined denominator yields indeterminate (`null`), not 0% or 100%. Coverage measures research coverage, never social progress or ATI.

## Comparison and endpoint references

Comparisons require matching definitions and vintages. Endpoint calculations must link to source rows even when old observation IDs are absent; a newly generated archive reference is explicitly labelled as new and is not backdated as a legacy ID. Calculation and reference validation are separate. Percentage indicators use percentage-point differences; Gini is reported in index points. Relative change is used only for suitable positive-level measures with an explicitly stated formula. Sparse endpoints are not a continuous trend.

## Immutable run procedure

1. Allocate a unique run directory and private permissions.
2. Write a hashed input manifest with explicit selection/revision decisions.
3. Generate deterministically from verified local inputs; sort outputs and retain source-row references.
4. Validate schemas, references, counts, mode separation, and domain-specific constraints.
5. Store structured validation and final summary, then create `SHA256SUMS` over run files (excluding itself).
6. Verify all listed hashes and record the sums-file hash in a separate freeze registry outside the run.
7. Mark the run `FINALIZED`. Corrections create a new run/revision; finalized paths are never rewritten.

Freeze records include run/phase, finalization time, input manifest hash, sums hash and entry count, validation result, repository commit, schema/methodology version, predecessor, and review state. Hashes and file modes support accidental-change detection and auditability; they do not guarantee protection against a malicious actor who can rewrite both data and freeze registry.

## Reproducibility

Generators accept explicit input run/files and output path, verify hashes before reading, use stable IDs and ordering, normalize numeric values without discarding source precision, and retain missingness. Run metadata such as generated-at is separated from deterministic data. Tests compare semantic rows and identify any intentionally variable metadata. Existing run paths must be rejected as output destinations.

### 8D-1R implementation notes

- Cutoff timestamps are parsed as instants and compared in the declared IANA cutoff zone using the existing conservative date-precision rules. Date/month/year-only publication dates that overlap the cutoff remain uncertain; timezone-naive instants remain uncertain. Retrospective modes cannot resolve PIT references.
- Cutoff references retain sorted candidate sets, exclusions, and a resolution status. A unique compatible candidate may be `resolved_exact`; multiple compatible candidates remain ambiguous. Incomplete known dimensions do not establish identity, and matching values alone never establish a fact.
- Numeric observation classification requires a finite decimal and excludes retrieval failures, explicit missing/unknown values, metadata corrections, and cutoff-reference rows. Original lexical values remain in the archive index.
- `unknown` and `not_applicable` are separate identity values. Incomplete Series/fact/revision identities require provenance scope, preventing unrelated unknown records from collapsing together. Confirmed fact counts remain zero absent review.
- Coverage validators require integer counts, `0 <= numerator <= denominator`, finite ratios in `[0,1]`, and consistency within `1e-12`; undefined frames use null ratios.
- Freeze publication uses pending files and atomic renames/links. Recovery is permitted only when pending metadata and the published checksum file match. Failed validation runs are frozen as `AUDIT_ONLY`, never accepted as finalized inputs. The external freeze record remains authoritative; freeze hashes detect unintended changes but do not provide protection against a writer able to alter both data and registry.
- The builder's validation matrix is a plan, not proof that tests ran. Actual pass/not-run results belong in a separate final validation artifact generated from command results.

## Phase boundaries

8D-1 formalizes integrity and sidecar indexing. 8D-2 will finalize indicator and assessment methods; 8D-3 will design the approved household/living-standard model; 8D-4 will design the 39-cutoff schedule; 8D-5 will integrate and accept the method. None is implicitly authorized by completing 8D-1.

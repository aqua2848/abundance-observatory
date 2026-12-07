# Phase 8D-4A integrity, review, and operation notes

## Freeze gate D01/D02

New finalization requires a structured validation artifact at
`validation/phase-8d1r-final-validation.json`. Its `run_id` must equal the run
directory name and its status must equal the requested status. The generated
external freeze record binds the validation file bytes using
`final_validation_sha256`; the validator checks that hash, run ID, and status.
The caller may specify a safe run-relative validation path, which is recorded
alongside the hash. New finalization also requires a nonempty input manifest
with at least one explicitly selected/required input; unsafe paths, symlinks,
duplicate references, and hash mismatches are rejected.
That property is optional when reading legacy records so existing 8D-1/8D-1R
freezes remain readable. This is integrity linkage, not semantic approval.

Freeze uses staged files and exclusive external publication. During recovery,
an already-published registry record is validated against the frozen run before
pending sidecars are cleaned up. Invalid state raises an error and keeps the
recovery evidence. The run's file-set validator ignores only the known
`SHA256SUMS.pending` transaction sidecar; recovery additionally requires its
bytes to match published `SHA256SUMS`. A pending registry record without the
expected transaction pair is not accepted. A filesystem and an external
registry cannot participate in one atomic transaction; the procedure detects
and preserves intermediate states for explicit recovery. `FAIL` remains
`AUDIT_ONLY`, never a valid later-phase input. Existing finalized runs are
read-only inputs and are not retroactively refrozen.

The SHA-256 manifest detects unintended changes under the recorded trust
boundary. It is not a guarantee against an attacker who can rewrite both a run
and its external registry.

## Explicit regression protection

`pipeline/historical_protection.py` creates a deterministic per-file manifest
for a declared protected path set and validates paths, symlinks, missing files,
hashes, and expected scope. Record the file list, not merely its count. For the
historical live-observation scope, distinguish the eight observation JSON
files from the adjacent static `README.md`; both may be protected, but only
the JSON files are observation data. The legacy count of nine is therefore not
evidence of a missing observation JSON. Keep the older phase-specific claims
separate when their exact historical hash list is unavailable.

## Necessary-hours calculator review

`pipeline/necessary_labor.py` is a generic synthetic helper, not a Japan tax,
benefit, wage, eligibility, or cost implementation. `minimum_hours` returns the
least value among the explicitly supplied finite candidate points, even for a
non-monotonic resource function. It does not prove a continuous-domain exact
minimum, discover institutional thresholds, or prove that the grid is dense
enough. Empty candidates fail; zero hours is distinct from no feasible point;
duplicate candidates are harmlessly de-duplicated. Thresholds and schedules
must be represented in the caller's candidate set. Results describe only that
set.

Annual total hours do not encode weekly/monthly schedules, contract duration,
monthly earnings, enrollment, or prior-year income rules. No Japanese
institutional eligibility inference is supported. D14 remains open for 8D-4C.

Employment-independent coverage accepts a per-need map of guarantees, excludes
private resources, clips per-need ratios at one, and requires an explicit
essential set before reporting full coverage. It does not model a shared cash
pool, prove eligibility/access/adequacy, encode quantities or quality, or
allocate a single cash benefit across needs. Callers must not reuse one cash
amount under multiple needs. Matched in-kind offsets belong on the need side
once and must not also be added as resources. Those limitations are D15 for
8D-4C; this phase does not implement a Japanese制度 calculator.

The 8D-3 T01–T24 tests cover the synthetic behaviors described by their test
names: simple wage/cost/benefit responses, zero-work states, progressive tax,
thresholds, taper/cliff, nonmonotonic finite-grid search, no solution, missing
versus zero, invalid numbers, in-kind and work-cost accounting, distinct fixed
and adaptive standards, PIT separation, prior-year input preservation, an
essential-needs gate, time-unit conversion, and deterministic execution.
They do not validate real-world tax law or a normative basket.

## Approved Phase 8D-3 method direction

See [`historical-8d4a-approved-decisions.md`](historical-8d4a-approved-decisions.md)
for the 16 approved choices. B1/B2/B3 remain conceptual; B2 is central, and
2025 is only the first candidate fixed-standard base year pending source
review. The approved reference household is a model, not a population estimate.
No empirical inputs or prior review statuses are changed.

## Phase boundary

8D-4A resolves the freeze linkage/order blockers and records D01/D02 as
resolved only after their tests pass. Indicator/cell selection is 8D-4B;
acquisition operation, schedules, and institutional input plans are 8D-4C;
integrated acceptance is 8D-5. No external data acquisition or 39-period
collection is part of this phase.

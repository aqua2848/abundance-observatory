# Historical source investigation method

This method records whether candidate sources and series can support historical
observation. It keeps technical access, measurement fit, historical availability,
point-in-time eligibility, and use rights as separate assessments.

## Evidence classes

- `verified_official` or `verified_partial` describes evidence from the official
  source. Partial means the source family was confirmed but exact series,
  release, or terms may remain unresolved.
- `documented_not_rechecked` preserves a prior catalog statement without
  claiming current verification.
- `not_investigated`, `unknown`, `restricted`, and other negative states remain
  in the denominator. They are not converted into source unavailability unless
  the evidence supports that conclusion.
- A source page or API existing does not prove a particular series exists,
  that every release is accessible, or that automated collection and
  redistribution are allowed.

## Separate assessment axes

For each source/series, retain: existence and current access; measurement fit;
period and geography; observation and publication frequency; revision/vintage;
release-date evidence; PIT reconstruction; retrospective use; view/download/API
rights; private storage; transformation; derived publication; raw
redistribution; and review status. Unknown permissions deny automated
acquisition until reviewed.

Keep observation period, release date/time, `available_at`, dataset update,
retrieval time, revision date, archive capture and cutoff distinct. A present
day dataset timestamp is not a historical release timestamp. Current revised
values and later evaluations belong to retrospective modes unless release
availability at a cutoff is independently established.

## Feasibility and denominators

Candidate counts, series counts, plan references, logical tasks, cutoffs and
new proposals have different units. Feasibility assessment is not observation
coverage. Keep the approved planning rows unchanged and add a versioned
assessment overlay. A yearly observation referenced by multiple cutoffs remains
one archived fact with several cutoff references.

## Research traceability

Store the search/access method, access date, URL, source location, claim checked,
unknown fields and whether a document was saved. If the research interface does
not expose HTTP status, redirects, byte count, or request timing, record those
as unknown. Do not create a hash for a document that was not saved. Keep source
documents outside the repository unless their reuse and redistribution terms
permit publication.

## C3 gate

No candidate is automatically approved for acquisition. Before a limited live
trial, confirm source-specific access and use terms, exact series, version and
release evidence, parser/content validation, request policy, rate/size budgets,
and PIT rules. Complete the acquisition-foundation crash recovery, persistent
rate-limit, diverse-format, and production transport safety gates first.

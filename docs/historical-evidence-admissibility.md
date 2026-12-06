# Historical evidence: admissibility and review

**Methodology:** `historical-assessment-2.0` (draft; all historical records remain unreviewed)

This document separates four independent questions. A positive answer to one does not imply a positive answer to another.

1. **Temporal eligibility:** was this specific source version available by the observation cutoff? (`eligible`, `ineligible`, `uncertain`)
2. **Acquisition state:** what was actually retrieved? (`original_source_retrieved`, `official_summary_or_abstract_retrieved`, `secondary_source_only`, `partial_retrieval`, `retrieval_failed`, `not_retrieved`)
3. **Claim content check:** was the cited location checked against the claim? (`claim_supported_at_locator`, `partially_checked`, `not_checked`, `source_conflict`, `unable_to_check`)
4. **Hypothesis-link admissibility:** may this particular claim–hypothesis relationship be used in a provisional assessment? (`usable`, `context_only`, `pending_verification`, `excluded`)

A source version may also record `retrieval_validation` (`content_validated`, `challenge_or_error`, `partial_or_truncated`, `not_checked`) separately from acquisition type. A usable link requires a content-validated retrieval; HTTP 200 alone or an uninspected MIME/body is insufficient. Acquisition belongs to a source version; content checking belongs to a claim; admissibility belongs to a claim–hypothesis link. A source can therefore be context for H5 and usable for a narrowly scoped H1 question, provided each link has a separate rationale and passes the relevant checks.

HTTP success alone is insufficient. Confirm MIME type and file signature, distinguish PDF/HTML/JSON from bot challenges or error pages, check for truncation and the cited locator, and record whether the original, an official abstract, or a secondary account was actually read. Retrieval does not prove a claim. LLM-assisted reading is not human approval or independent reproduction.

For a PIT assessment, a link marked `usable` must reference eligible evidence, a retrieved source (complete original, official summary/abstract, or secondary source as appropriate to the claim) whose body/format has been validated, a checked claim location, a non-contextual directness, and a directional relation (`supporting` or `contradicting`). Failed, partial, or absent source acquisition cannot be marked usable. Uncertain/ineligible claims remain in the packet and may be listed as pending/excluded, but cannot establish a direction. A later source may verify that an older event occurred; it does not make that later version PIT-eligible. A separate contemporaneous source can independently support the same claim.

`context_only` is appropriate for CPI, unemployment, policy adoption, or other environmental facts whose relationship to a hypothesis is not directly demonstrated. `pending_verification` means a plausible link still needs source/version/locator/content checking. `excluded` means it must not contribute to that assessment, with a reason retained. Missing fields in legacy packets mean **unassessed**, never `usable`.

The validator checks structure, references, selected state combinations, and PIT eligibility. It cannot certify source authenticity, claim truth, scientific validity, causal inference, methodological quality, or human review. A valid packet is not an approved finding.

## Acquisition and content status guidance

| Situation | Acquisition | Content check |
|---|---|---|
| Complete original report retrieved and cited table checked | original source retrieved | claim supported at locator or partially checked |
| Official press summary only | official summary/abstract retrieved | checked only for what the summary says |
| Independent secondary account only | secondary source only | checked against that secondary account, not the unretrieved original |
| Truncated PDF or selected pages unavailable | partial retrieval | partial/unable to check |
| HTTP 200 challenge page, HTML where PDF expected | retrieval failed | unable to check |
| No fetch attempted | not retrieved | not checked |

## Revision policy

Keep original packet/store/report immutable. Record a new run or revision with old/new IDs, reason, methodology version, changed evidence links and assessment states. A changed provisional assessment reflects changed method/evidence eligibility, not a newly observed historical social change. Do not promote historical records through this process.

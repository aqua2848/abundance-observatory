# Historical coverage methodology

**Phase 8D-2 version:** `historical-coverage-2.0`.

Maintain four independent views. A coverage row must name its plan/run, population frame, numerator, denominator, exclusions, mode and provisional status. Counts are not an abundance score.

| View | Denominator | Separate numerator/statuses |
|---|---|---|
| Planned | Active, explicit, in-scope cells in a named plan revision (series/geography/mode/period or cutoff request); not every possible Cartesian combination | researched; numeric found; source-reported missing; failed; unresearched; out of scope |
| PIT | Declared eligible PIT target references for a cutoff and geography | time-eligible; numeric; content-checked; latest-version checked; hypothesis-admissible; uncertain/ineligible/excluded |
| Retrospective | Declared target observation periods for a series, geography and retrospective mode | numeric; explicit missing; comparable; non-comparable; version unknown |
| Archive | Acquisition attempts in the named acquisition frame | successful valid payload; original retained; hash verified; content checked; terms reviewed; failed/partial/challenge/unknown |

An annual fact referenced by several cutoffs remains one unique observation and multiple cutoff references. Retrospective coverage keys on the observation period, not packet cutoff. A dataset update date is not an observation publication date. An HTTP 200 is not proof of successful source acquisition.

For each metric publish the exact numerator and denominator and what is excluded. Undefined or zero denominators yield `null` and `not_applicable`/`unknown`, never 0% or 100%. The legacy provisional 95/60/30 cells must not be represented as the complete formal investigation universe. In Phase 8D-2 the 19 long-term groups, 12 technical groups, 30 Japan-statistic pilot target combinations, and the 39-cutoff schedule are distinct planning inputs with separate unit types; do not sum them into one denominator. The 30 pilot cells are the six named Japan measures crossed with five historic cutoffs; their exact series/vintage crosswalk remains unresolved. The 39 dates are schedule rows, not indicator targets. Planned cells are versioned and reviewed separately from actual observations.

# Historical coverage reporting

Report Planned, PIT, Retrospective, and Archive coverage as separate views. Every row must identify its population/frame, numerator, denominator, exclusions, and whether the plan is provisional. Undefined or zero denominators produce `null` and an explicit not-applicable status.

Planned coverage counts declared target cells only; it does not imply that all combinations are applicable. PIT coverage is keyed to cutoff and source version, with eligibility, content verification, latestness, and admissibility separate. Retrospective coverage is keyed to the actual observation period and vintage, not the packet cutoff. Archive coverage is keyed to acquisition attempts, persisted original sources, hashes, content checks, and reuse terms.

Counts distinguish stored rows, acquisition attempts, target cells, numeric observations, unique revisions, fact candidates, confirmed facts, source-reported missing cells, sources, source versions, evidence, and cutoff references. Duplicated references do not increase unique fact or observation counts. Coverage is not a progress score.

# Historical H1–H7 assessment method (Phase 8D-2)

**Status:** formal method proposal for review; existing assessments are not modified. **Version:** `historical-assessment-2.1`.

## Keep link dimensions separate

For every indicator/evidence-to-hypothesis link, record the relationship scope, observed direction (only when measured), directness, strength, target population/region/period, comparability, PIT eligibility, content verification, source-version/latestness, admissibility, independence, and review status separately. An indicator mapping is not evidence that a value supports a hypothesis. Contextual data can be a valid quantitative observation while remaining unusable as directional hypothesis evidence.

Use `direct`, `limited_direct`, `leading_signal`, `contextual`, `counterevidence`, `unrelated`, or `unassessed` for the *planned indicator relationship*, with a rationale. Missing legacy mappings are `unassessed`, not assumed unrelated. Actual evidence links retain their own supporting/contradicting/contextual/undetermined direction and usable/context-only/pending/excluded status.

## Six assessment states

| State | Required basis | Do not assign when |
|---|---|---|
| `insufficient_evidence` | No admissible, adequately verified, comparable directional evidence at the scope required by the claim; default for gaps | Do not interpret lack of records as stagnation |
| `early_signal` | At least one checked, eligible and admissible finding with a defensible, bounded link to the hypothesis; identify task/population/region/period | Capability alone without a reasonable link to the hypothesized constraint; unverified source; contextual-only result |
| `progressing` | Sustained or robust comparable evidence at the outcome level named by the hypothesis; quality, scope and population are explicit | One point, launch, forecast, benchmark, cost input, or unrelated region |
| `mixed` | Meaningful admissible supporting and contradicting evidence for the same hypothesis at sufficiently comparable scope | Support plus context; unrelated favorable/adverse events; unlike populations or boundaries; pending evidence |
| `stagnant` | Adequate duration and measurement sensitivity show no meaningful change in the specific outcome | Sparse observations, missing data, or no new records |
| `regressing` | Comparable checked evidence demonstrates sustained deterioration in the hypothesized outcome | CPI/unemployment alone, a temporary disruption, or an unverified forecast |

No state uses record counts, points, weights, or numeric thresholds. The old 35 assessments remain unchanged. Every new or revised assessment remains `unreviewed` until a human review event.

## Symmetric H1/H2 evidence ladder

Apply the same standards to intellectual and physical work: capability → bounded task performance → deployment/use → quality-adjusted human labor input → unit task cost → relevant supply constraint. These are observation topics, not an assumed causal chain. AI benchmark scores and robot installation counts are not labor saved. A narrow controlled task study can support a bounded early signal if it measures a real task outcome and quality; it cannot establish economy-wide supply relief. Explain domain-specific measurement limits without relaxing standards for AI or tightening them for robotics.

## Hypothesis-specific direct outcomes and examples

| Hypothesis | Direct observation target | Possible early signal | Progressing needs | Context only | Possible contradiction | Insufficient case |
|---|---|---|---|---|---|---|
| H1 intellectual labor constraint | Comparable quality-adjusted human time/cost and task supply | Controlled AI-assisted task improves completion time at maintained quality | Repeated relevant tasks/deployments and sustained labor or capacity result | Token price, benchmark score, adoption alone | Comparable task time/cost or failure burden worsens | Model capability with no task/labor link |
| H2 physical labor constraint | Comparable safe/quality-adjusted human intervention time and task capacity | Bounded robot trial completes specified physical task with measured intervention | Repeated deployments and sustained labor/capacity result | Robot production/installations alone | Comparable deployments increase human input or reduce usable capacity | One production/install number |
| H3 energy constraint | Reliable available supply/constraint or matched system/consumer cost | Comparable technology deployment changes usable supply in bounded system | Sustained supply/constraint or complete-boundary cost outcome | Project LCOE, target gain, forecast | Comparable supply reliability worsens or system cost rises persistently | Incompatible LCOE and household tariffs |
| H4 goods/services supply | Quantity, quality, availability, and capacity for a defined service/good | A bounded measured output/capacity improvement | Repeated scope-matched supply/access outcome | Trade forecast, input or productivity alone | Persistent comparable shortages, quality loss, or output decline | Technology plus unrelated supply risk |
| H5 broad distribution | Productivity gains and same-population real compensation/disposable distribution | Direct linked evidence for a bounded worker group | Sustained matched productivity and broad distribution outcomes | CPI, mean income, jobs, wage absent productivity linkage | Productivity rises while same-scope distribution demonstrably worsens | Aggregate income or price alone |
| H6 required work for basic needs | Defined basket and aligned household net resources/minimum feasible hours | Verified component suggests a bounded modeled input change, not final hours | Repeated comparable required-hours outcome | Actual work hours, CPI, average wage alone | Matched required-hours measure rises | Unaligned household, basket, and wage data |
| H7 employment-security link | Delivered, adequate security independent of employment, with effective coverage | Implemented entitlement reaches a specified group independent of work | Coverage and adequacy sustained across populations | Policy proposal, legal existence, social expenditure | Access/adequacy contracts or employment conditions expand | Announcement or statutory scope alone |

An indicator may be linked to more than one hypothesis, but its rationale and relationship type are hypothesis-specific. These examples guide review; they are not automatic classifications or conclusions.

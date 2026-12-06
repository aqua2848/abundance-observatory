# Historical H1–H7 provisional assessment rubric

**Methodology version:** `historical-assessment-2.0`. This is a reviewable rubric, not a scoring algorithm. Every historical assessment remains `unreviewed` until a human records a review event.

## Evidence link dimensions

Each hypothesis link records separately:

- **Relation:** supporting, contradicting, contextual, undetermined.
- **Directness:** direct measurement of the hypothesis, indirect component/leading factor, or contextual environment.
- **Strength:** strong/moderate/weak/unknown based on source and method quality.
- **Maturity:** research, demonstration, independent verification, pilot, commercial operation, diffusion, or unknown.
- **Admissibility:** usable, context_only, pending_verification, excluded.

These dimensions do not substitute for one another. A strong source may offer only contextual information. A technically direct measurement may be weak or incomparable. Direction is per hypothesis: the same CPI observation can be contextual for H5 and H6 even if a record-level summary notes inflation.

## States

| State | Minimum rationale | Do not use when |
|---|---|---|
| `insufficient_evidence` | Evidence is absent, incomparable, contextual-only, unverified, or too narrow to support the hypothesis-level claim. This is the default under uncertainty. | Never reinterpret missing data as stagnation. |
| `early_signal` | At least one checked, PIT-eligible, admissible directional finding has a reasonable and explicitly bounded relationship to the hypothesis. State the task/population/region/period it concerns. It may be a limited trial or early deployment; it need not establish broad effects. | A technical achievement with no demonstrated relation to the hypothesis; one unverified press claim; an isolated adoption count with no comparison; contextual-only evidence. |
| `progressing` | Multiple comparable observations or robust evidence demonstrate sustained change at the level named by the hypothesis, with relevant quality, population, region, and period specified. For claims about social return, evidence must reach the social outcome, not stop at capability. | A single point, forecast, product launch, benchmark score, input cost alone, or unrelated regional evidence. |
| `mixed` | Meaningful, admissible, checked supporting **and** contradicting evidence address the same hypothesis at sufficiently comparable scope. Explain why neither side can be discarded. | Supporting plus contextual items; technology advance plus unrelated recession; different populations/regions without a defensible relationship; pending evidence. |
| `stagnant` | A sufficiently long and adequately observed comparable period shows no meaningful change in the specific hypothesized outcome, with measurement sensitivity and coverage adequate to detect change. | No new observations, sparse series, a one-year installation count, or missing data. |
| `regressing` | Comparable, checked, admissible evidence shows sustained deterioration in the hypothesized outcome. Explain whether the evidence measures the hypothesized mechanism or only a contextual headwind. | CPI alone, unemployment alone, temporary disruption, or an unverified forecast. |

`early_signal` and `progressing` are not assigned by evidence counts or thresholds. For `early_signal`, a narrow task study can support a bounded statement when it measures a real task outcome, but does not establish economy-wide labor supply. A benchmark capability result alone is normally a leading indicator and may leave H1 insufficient if the link to labor supply is too indirect. Apply the same logic to H2 robotics.

## Symmetric H1/H2 ladder

For both intellectual and physical work, examine: (1) capability, (2) demonstrated task performance, (3) deployment, (4) quality-adjusted human labor input, (5) unit task cost, and (6) change in the relevant supply constraint. Evidence at steps 1–3 can be a bounded leading signal; it is not direct proof of steps 4–6. Differences in task environments and measurement availability must be documented, not compensated for by looser evidence standards for AI or stricter standards for robots.

Examples:

| Hypothesis | Early signal candidate | Progressing needs | Context only | Contradicting candidate | Insufficient case |
|---|---|---|---|---|---|
| H1 | Checked controlled study shows an AI tool reduces time for a defined knowledge task at maintained quality | repeated, comparable quality-adjusted labor/cost or supply-constraint evidence across relevant tasks | parameter count, benchmark score, token price, product release | comparable task quality falls or human time/cost rises persistently | benchmark only, no task outcome or uncertain source |
| H2 | Robot demonstration completes a defined physical task with bounded intervention | sustained deployments plus measured quality-adjusted labor input/cost and capacity effects | robot units produced/installed alone | comparable deployment increases labor input or fails operationally | one installation flow without labor or operational data |
| H3 | independently checked change in comparable generation/storage cost or available supply | sustained comparable system-level supply/price/capacity change | project LCOE, forecast, target-level fusion gain | persistent comparable shortage/cost deterioration | one project or incompatible cost bases |
| H4 | measured output/cost improvement for a defined good/service | repeated output/access/cost evidence with quality and scope | capability or input availability | sustained comparable supply/output deterioration | technology and unrelated trade risk juxtaposed |
| H5 | measured productivity gain tied to wage/disposable-income/distribution outcome in same population | sustained, comparable gains reaching broad distribution | CPI, household income without productivity link, employment recovery | productivity gains alongside demonstrated worsening distribution in comparable population | macro indicators with no productivity linkage |
| H6 | harmonized basic-needs basket and matched net hourly labor income show reduced required hours | repeated same household/region methods with adequate living-standard safeguards | CPI or average real wage alone | matched required-hours measure rises | unmatched basket, wages, and work hours |
| H7 | enacted and delivered entitlement demonstrably maintains living needs independent of employment | coverage and adequacy data show sustained employment-independent security | policy adoption, pilot, proposal, SDG goal | eligibility/benefit access materially contracts or work conditionality increases | announcement without implementation/coverage data |

## Revised statistics

Use `point_in_time_reconstruction` only for information available by cutoff. `retrospective_revised` can answer what current historical statistics now indicate, with vintage and first-release status explicit. A first release published after the cutoff remains unavailable to the PIT question even if it is not a later revision. Do not mix modes or infer identical usability from the same numeric value.

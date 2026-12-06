# Historical basic-needs labor-time design

**Status:** indicator design only; no model household or numeric value is adopted.

## Target quantity

For a specified region, household composition, housing tenure, period, and explicit basic-needs standard, define required hours as the smallest feasible paid-work hours `h` for which the household can meet that standard from net labor income, nonlabor income, and public benefits:

`h* = inf { h ≥ 0 : Y_net(h; wage distribution, taxes, social contributions, benefit rules, nonlabor income, household) ≥ B(region, household, tenure, period, needs_standard) }`.

Here `Y_net(h)` must account for tax brackets, social insurance contributions, benefit eligibility and taper, household earnings, and any work-related costs. `B` must be a transparent needs basket or normative standard, not simply observed average spending. If the tax/benefit schedule and wage vary with hours, solving a household microsimulation or a sufficiently detailed piecewise model is preferable to dividing by a single hourly wage.

The simpler expression `(B − stable nonlabor resources) / net hourly labor earnings` is only valid if all terms refer to the same household, place, period, price basis and work-hour concept, and benefits/taxes do not change materially as hours change. It is a candidate identity, not an approved estimator.

## Required aligned inputs

1. Defined essential goods/services basket and adequacy threshold, with housing tenure/location and household composition.
2. Basket prices or expenditure schedule for the same observation period.
3. Gross earnings by hours and household members; work-related costs where material.
4. Income tax and social contribution rules; treatment of in-kind/public services.
5. Cash and near-cash transfers, eligibility, take-up and phase-out rules.
6. Nonlabor income, with a clearly defined reference population.
7. Labor hours denominator and reference period, harmonized to the earnings observations.
8. Vintage and release dates for every input, and a consistent historical mode.

Missing inputs remain missing. CPI inflation, average real wages, mean household spending, or actual work hours are not substitute estimates of `h*`.

## Japanese household candidates (no selection made)

| Candidate | What it helps control | Major limits / decision needed |
|---|---|---|
| One working-age adult | A comparatively simple tax/benefit and household composition baseline. | Regional rent, owner/renter, age/disability, transport and public-service access; not representative of all households. |
| Two working-age adults | Sharing costs and one/two earners; allows household labor supply scenarios. | Split of paid work/care, partner earnings and joint taxation/benefits; one aggregate hourly wage is insufficient. |
| One/two adults with child(ren), age specified | Child-related needs and benefits, childcare and schooling costs. | Child age, number, childcare availability and care hours strongly affect basket and feasible paid hours. |

Every candidate should be crossed, where data permit, with renter/owner and urban/nonurban or region-specific variants. A fixed real needs basket (same real quantity standard through time) answers “cost of maintaining this specified bundle”; a contemporaneous adequacy standard answers “cost of the era’s socially accepted minimum.” They are different estimands and should not be combined.

Potential sources include Statistics Bureau household surveys and CPI, MHLW public assistance standards and social statistics, tax/insurance rules, and wage/hours distributions. Average observed family expenditure is not automatically a minimum-needs budget. Historical comparable inputs and release-vintage coverage have not yet been assembled.

## Use in the migration hypothesis

`h*` is a central candidate outcome for H6 and may inform H5/H7 only alongside separate distribution/institutional evidence. A direct estimate requires a comparable basket, net resources, household, and period. Until those are aligned and reviewed, report “not calculable.” No value is produced in Phase 8C-3R-2. User approval is required before selecting a Japanese model household, needs standard, or estimator.
# Phase 8C-3R-3 data availability update

No required-labor-hours value was calculated. The current trial acquired monthly Japan CPI indices (2020-base All items and Food) and WDI context series, but this does not provide a locally defined minimum basket, housing tenure and region matched to the household, tax/social-insurance liability, benefit receipt, non-labor resources, and net hourly earnings for the same household/time. CPI is only an input to price change; it is not a cost-of-minimum-living basket.

The first practical data path to investigate is the Statistics Bureau Family Income and Expenditure Survey / National Survey of Family Income, Consumption and Wealth for household expenditure components, paired with official tax/insurance/benefit rules and MHLW wage/hour micro- or tabular data. The crosswalk must state household composition, region, age, renter status, survey year, cash/non-cash benefits, and whether the basket is fixed in real composition or adapts to each era's participation standard. We have not verified that historical tables support this full match, so feasibility remains unknown.

Candidate resource-floor formulation (design only): for household `h` and period `t`, find the minimum paid hours `H` such that `net_labor_resources(h,t,H) + eligible_transfers(h,t,H) + nonlabor_resources(h,t) >= needs_cost(h,t)`. Taxes, social insurance, means-tested benefits, and work-contingent transfers can make this a piecewise/nonlinear constraint; do not replace it with `needs_cost / gross_hourly_wage` unless a validated case demonstrates equivalence. Report the result only for a defined household, locale, period, basket, hours definition, and policy rules. Compare household private assets/investment income separately from collectively accessible social protection; the former is not population-wide abundance.

Model-household options remain unselected: single adult renter; two adults renting; two adults with child(ren) renting. Geographic area, age, disability, work status, housing standard, and fixed-vs-era-adaptive needs standard require review and user decision before any calculation.

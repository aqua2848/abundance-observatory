# 参照世帯モデルと未確定条件（8D-3）

**Status:** design proposal, unreviewed; no household is a national representative.

## Approved starting assumptions

Japan-wide; one adult age 40; renter; annual accounting period; no asset income in the base case; representative hourly labor earnings; period-specific taxes, social insurance and available benefits. The profile is an analytic reference case, not a statistical average or a claim about everyone in Japan.

## Open choices

| Dimension | Options | Tradeoff | Proposed handling for review |
|---|---|---|---|
| Work arrangement | employee, self-employed, multiple jobs, not employed | tax, insurance, paid hours and income volatility differ | employee main case, distinct sensitivity profiles; never pool them silently |
| Sex | common profile; sex-specific rules where legally/statistically relevant | one profile is simpler; sex-specific rules may materially change eligibility/pay | neutral base where rules permit; separate rule-specific variants |
| Health | no additional needs; specified health/disability needs | healthy baseline is reproducible but not universally adequate | state baseline explicitly and model additional needs as separate household cases |
| Dependents | none; dependent adult/child profiles | changes equivalence, care and benefits | none in initial approved household; later add explicit profiles |
| Dwelling size | fixed floor-area/room standard; observed median; norm-based | fixed size supports comparability; median reflects conditions, not adequacy | leave quantity unresolved; test separately selected standards |
| National rent aggregation | population-weighted regional rent; separate regional profiles; national median | one mean obscures regional affordability and household distribution | retain region-level series then predeclare a population-weighted aggregation if data permits |
| Insurance eligibility | employee insurance; national health/pension; other | eligibility depends on work hours, employer and year | explicit work-regime cases and time-valid thresholds |
| Previous-year income | steady-state/current-year; transition with lagged income | annual steady state misses benefit/tax lags | report separately; require prior-year input for transition model |
| Assets | none; specified asset income; drawdown; means-tested assets | returns, principal and public eligibility are distinct | no asset income base; separate income, drawdown and asset-test cases |
| Feasible work hours | theoretical 0–cap; schedule/employer constrained; health-constrained | desired hours need not be offered or feasible | report theoretical and feasible sets separately; cap remains unspecified |

Future household cases include two adults, households with children, owners, older adults, and regional profiles. They require separate definitions rather than automatic equivalence scaling.

# Historical indicator catalog (candidate series)

This is a proposal catalog. It does not edit or extend `config/indicators.json`, activate collection, or make a metric score-eligible. The actual live catalog contains **26 indicator definitions** across the eight domain IDs currently represented there. The formal 10-domain IDs, as used by the application, are `intelligence`, `science`, `robotics`, `energy`, `production`, `work`, `institutions`, `living-cost`, `distribution`, and `health`.

The corrected catalog revision contains **60 series candidates**: the same 26 existing live indicator IDs and 34 new candidate series. Revision 2 is retained as [`historical-indicator-catalog-r2.csv`](historical-indicator-catalog-r2.csv); the current [`CSV catalog`](historical-indicator-catalog.csv) adds the old-ID crosswalk and splits composite measurement candidates. The counts are generated/checked against the CSV by `scripts/validate_historical_indicator_catalog.py`. These are proposal rows, not adopted or score-eligible indicators.

The `signal_role` column now uses only the existing `leading`, `outcome`, and `contextual` values. Hypothesis directness belongs to the claim-to-hypothesis relationship and is not inferred from `signal_role`. CSV rows are separate series contracts; robot operational stock and density, income median and poverty, food production and crop yield, gross and net Gini, and AI task time, quality, and completion rate are split. The legacy candidate ID is preserved in `legacy_candidate_id`.

For acquisition evidence, restrictions, automation and five-date PIT/retrospective fields, see the [source audit](historical-indicator-source-audit.md) and [Phase 8C-3R-3 acquisition results](historical-indicator-acquisition-results.md). CSV entries keep geography, population, base, source edition, frequency and measurement definition distinct.

## Existing live definitions (26; preserve as-is)

| Existing ID | Domain | Candidate use / issue |
|---|---|---|
| `electricity_access` | energy | Core/context outcome; WDI current-vintage revisions; near-ceiling Japan series. |
| `basic_sanitation_access` | institutions | Basic-service access outcome; WDI/JMP source and definition vintage. |
| `life_expectancy_at_birth` | health | Outcome/context only; not healthcare capacity itself. |
| `metr_time_horizon`, `ai_inference_token_price` | intelligence | Driver only; task suites/model price conditions cannot be joined across definitions. |
| `real_wage_yoy`, `real_wage_index`, `real_wage_index_ex_imputed_rent` | work | Wage outcomes; different deflators/index bases remain separate. |
| `total_actual_work_hours`, `scheduled_work_hours`, `overtime_work_hours` | work | Work outcomes; not required-hours-to-live or leisure. |
| `solar_pv_lcoe`, `onshore_wind_lcoe`, `offshore_wind_lcoe`, `battery_storage_cost` | energy | Driver series; retain exact currency/base/system boundary/version. |
| `industrial_robot_production` | robotics | Japan production flow only; not installations, operational stock, density, or displacement. |
| `cpi_food`, `cpi_housing`, `cpi_utilities`, `cpi_health`, `cpi_transport_communications` | living-cost | CPI subindices; not a household's necessary spending level. Current base is 2025=100; do not mix historical bases. |
| `gini_index` | distribution | Irregular household survey point; survey year, vintage, equivalence and pre/post-transfer definition required. |
| `solar_pv_lcoe_2025_usd`, `onshore_wind_lcoe_2025_usd`, `offshore_wind_lcoe_2025_usd`, `battery_system_installed_cost_4h` | energy | Separate current-price-base editions; not interchangeable with prior USD-base series. |

## Candidate series by domain

The selection is not a one-domain-one-metric score. In the eventual compact panel, the most important gap is a directly comparable basic-needs affordability/required-hours outcome. Scientific and industrial output measures also remain weakly linked to social outcomes. See the detailed CSV for each candidate's five-date PIT and retrospective feasibility status.

| Domain | Candidate family | Selection class | Existing relationship |
|---|---|---|---|
| intelligence | METR same-suite task completion / task horizon; provider list prices by model and condition; official AI adoption survey | Driver | reuse existing METR/prices; task-cost and adoption are new candidates. |
| science | R&D expenditure (% GDP); researchers FTE; research-output metadata as context | Driver / Context | new; OECD/UIS national estimates and sparse survey years. |
| robotics | annual installations; year-end operational stock; density; task-level labor/intervention | Driver, then future Core | existing Japan production is distinct; IFR detailed data may be paid. |
| energy | renewable generation; electricity retail prices; generation capacity; LCOE/storage cost by edition | Driver + outcome/context | reuse existing LCOE/storage; add supply/retail measures. |
| production | manufacturing value added/hour; manufacturing index; freight tonne-km/hour; agricultural output/worker/yield | Core candidates + Context | all new; separate industry, logistics and agriculture. |
| work | annual hours; real hourly compensation; participation, unemployment, underemployment | Core/context | reuse MHLW wage/hours; add cross-country OECD/ILO and Japan LFS. |
| institutions | effective social protection coverage; benefit adequacy/receipt | Core candidates | new; legal coverage, actual use and benefit adequacy are separate. |
| living-cost | CPI categories; household housing/food burdens; basic-needs basket | Context/Core candidate | reuse CPI; new burden measure needs compatible household data. |
| distribution | median equivalised disposable income; net/gross Gini; labor share; productivity/compensation gap | Core | reuse Gini; add OECD/ILO series. |
| health | UHC service coverage; out-of-pocket/catastrophic spending; healthy life expectancy | Core | reuse life expectancy; other series new and separately defined. |

## Selection guardrails

- `Core`, `Driver`, `Context` describe review priority only. Existing `leading` / `outcome` / `contextual` continue unchanged and neither classification encodes a weight.
- H1/H2 technical evaluations must use symmetric evidence standards: capability, demonstrated task performance, deployment, quality-adjusted human labor input, unit cost and supply effects. Neither AI benchmark performance nor robot units alone establish broad labor constraint relief.
- A valid observation may be usable as a series value even when its link to an H hypothesis is contextual or excluded. CPI is the clearest example: retain accurate CPI as CPI; do not convert it into required work hours or an H6 direction.
- Do not make retrospective API vintages PIT. Do not infer daily/monthly values from annual measures or fill missing values.
- Selection is not adoption. Future workflow, collector, schema and scoring changes require separate authorization.

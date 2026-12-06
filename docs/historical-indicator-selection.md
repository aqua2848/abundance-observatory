# Historical quantitative indicator selection (Phase 8C-3R-2)

**Status:** proposal for JANA and user review; no live indicator definition or collector is changed.
**Methods version:** `historical-indicator-selection-0.1.0`
**Reference dates:** 2010-12-31, 2015-12-31, 2020-12-31, 2022-12-31, 2025-12-31.

## Selection principles

The historical program has two complementary tracks: (A) recurring quantitative series with stable definitions, and (B) qualitative event evidence. Counts of indicators, documents, claims, or milestones are research coverage only; they are not progress scores. Existing `leading` / `outcome` / `contextual` signal roles remain intact. This document uses **Core**, **Driver**, and **Context** only to prioritize observation effort; they are not weights, normalization rules, or ATI inputs.

Each row is a series contract: one geography, population, definition, unit, and vintage family. A similarly named series with a different denominator, base year, deflator, survey population, or reporting mode is a separate series. PIT availability means a dated release version may be reconstructable; it does not mean that this audit obtained the value for that date. Retrospective availability means current historical data may be queryable; it does not establish a contemporaneous vintage.

Hypothesis directness is about the claim-to-hypothesis link, not general data quality. A record can be a sound quantitative observation and still be contextual for a particular hypothesis. In particular CPI, headline unemployment, robot production, broad research counts, life expectancy, and LCOE do not directly measure the central societal outcomes by themselves.

## Proposed sets

### A. Minimal practical set (candidate, not adopted)

These 19 distinct series offer a defensible starting cross-section, not complete coverage or an index:

1. Japan CPI all-items (new candidate; selected food / housing / utilities subindices are optional expanded series).
2. Japan MHLW real-wage index (existing).
3. Japan MHLW total actual monthly hours, with preliminary/final releases separate (existing).
4. Japan unemployment rate (Statistics Bureau Labour Force Survey; new).
5. Japan labour-force participation (Statistics Bureau Labour Force Survey; new).
6. Japan median equivalised disposable household income (OECD IDD; new, irregular survey years).
7. Japan Gini after taxes/transfers, with survey/vintage attached (existing `gini_index`; irregular).
8. Japan labour income share (ILOSTAT SDG 10.4.1; new candidate; PIT release versions unverified).
9. Labour productivity per hour for a fixed economy/sector (OECD; new).
10. Real hourly compensation for the same economy/sector and period (OECD; new).
11. Japan / OECD R&D expenditure (% GDP; OECD/UIS; new).
12. Researchers (FTE per million people; OECD/UIS; new).
13. Manufacturing value added per hour or worker using a fixed ISIC revision (UNIDO; new, definition bridge required).
14. Agricultural value added per worker (World Bank WDI; new, current-vintage retrospective only unless archived release found).
15. Renewable electricity share of total generation (WDI/IEA; new, a supply-mix measure, not cost or reliability).
16. Japan electricity access (existing WDI; near ceiling and therefore a limited outcome measure).
17. Social-protection effective coverage (ILO SDG 1.3.1; new; distinguish statutory coverage from effective receipt).
18. UHC service coverage index (WHO; new candidate).
19. Life expectancy (existing WHO/WDI; separate health outcome, not healthcare capacity itself).

Industrial robot operational stock or density is desirable, but excluded from the initial minimum if the only detailed comparable series requires paid IFR data; Japan robot production is retained as a Driver/context series, not substituted for labour displacement.

The set remains short of a direct basic-needs affordability/required-hours measure and of broad AI/robot task-level labour-input measures. Those are not silently proxied with CPI, wages, or installed-unit counts.

### B. Expanded set

Add the full existing Japan CPI category family; scheduled/overtime hours; real wage excluding imputed rent as a separate deflator definition; household disposable-income median and poverty; Gini and labour share; energy household/industry prices; generation and capacity by technology; IRENA project LCOE and four-hour storage cost as edition-specific Driver series; IFR installation flow, operational stock and density as three separate paid-data concepts if terms permit; manufacturing production index, value-added productivity and unit labour cost; freight tonne-km and freight productivity; FAOSTAT food production/yield and agricultural labour productivity; researchers FTE/R&D; social protection coverage and benefit adequacy; UHC coverage, out-of-pocket spending, life expectancy and health-adjusted life expectancy where compatible.

### C. Future observation set

Develop standardized task-completion cost/quality and human oversight time for AI; quality-adjusted robot task output, intervention time and labour hours saved; comparable basic-needs basket and net household resources under tax/benefit schedules; same-scope productivity/real-compensation/median-disposable-income distributions; logistics and agricultural unit labour/cost; verified research-cycle time and replication outcomes; social protection adequacy independent of employment; healthcare waiting time and cost-adjusted access. These require new measurement protocols or linked microdata and are not currently reliable long-run series.

## Domain coverage and proposal

| Formal domain ID | Priority series | Main source family | Expected role / known gap |
|---|---|---|---|
| `intelligence` | METR task-suite success/time horizon; official model prices by model and input/output conditions; occupational AI use surveys | METR, dated provider tariffs, official ICT surveys | Driver; benchmark changes and task-completion outcomes are not one series. |
| `science` | R&D expenditure/GDP; researchers FTE; optionally publication metadata | OECD/UIS, Crossref/OpenAlex metadata | Drivers/context; spending or paper counts are not research efficiency or social value. |
| `robotics` | IFR annual installations, operational stock, density separately; Japan production only as existing flow | IFR (detailed product access may be paid), METI | Driver; labour substitution and quality-adjusted unit cost remain unmeasured. |
| `energy` | Renewable generation share/actual generation; household electricity prices; edition-specific LCOE/storage cost | IEA, WDI, METI/ANRE, IRENA | Mixed Driver/outcome/context. Project LCOE excludes full-system and retail costs. |
| `production` | Manufacturing value added/hour, production index; freight tonne-km/productivity; agricultural output and value added/worker | UNIDO, OECD/MLIT, FAOSTAT/MAFF | Core candidates for supply outcomes, but sector definitions and labour inputs need harmonization. |
| `work` | Real hourly compensation, annual hours, participation, unemployment, underemployment | OECD, ILOSTAT, Statistics Bureau, MHLW | Outcomes/context; employment and hours do not measure required hours for basic needs. |
| `institutions` | Effective social-protection coverage; benefit eligibility/adequacy and delivery | ILO, OECD SOCX, MHLW/official legal sources | Core candidate; spending and legal existence alone do not establish access or adequacy. |
| `living-cost` | Japan CPI by category; household housing/food burden; a defined basic-needs basket | Statistics Bureau, household surveys | Outcomes/context; CPI is price change, not minimum living cost. |
| `distribution` | Median equivalised disposable income, Gini net/gross, labour share, productivity/compensation gap | OECD IDD, World Bank PIP, ILOSTAT | Core outcomes; scope, tax treatment and survey-vintage differences matter. |
| `health` | UHC service coverage, out-of-pocket catastrophic spending, healthy life expectancy, life expectancy | WHO, WDI, OECD/MHLW | Core access/outcomes, separate from AI/medical technical capability. |

## PIT and retrospective interpretation

For each date, use only source versions demonstrably public by the Asia/Tokyo cutoff in `point_in_time_reconstruction`. A year-end date does not make that year's unpublished annual statistic available. Current APIs and current releases belong in `retrospective_revised` unless the exact contemporaneous edition is established. Retrospective evaluation (for example a later benchmark test of an older model) remains separate. No values are interpolated to the historical report cadence.

See [`historical-indicator-catalog.md`](historical-indicator-catalog.md) for the candidate-series contract and [`historical-indicator-source-audit.md`](historical-indicator-source-audit.md) for acquisition evidence, terms and uncertainty. The 8C-3R-3 bounded acquisition outcomes are in [`historical-indicator-acquisition-results.md`](historical-indicator-acquisition-results.md); its actual values and private packets are not part of this public document.

## Phase 8C-3R-3 acquisition note

The WDI current-vintage API yielded annual Japan/World data for life expectancy, electricity access, renewable electricity output, R&D expenditure, labor-force participation, unemployment, Gini, and GDP per person employed. Japan/World UHC and agriculture value-added-per-worker API requests returned deleted/archived indicator errors, so no replacement codes were guessed. Japan Gini is sparse and World Gini is all null in this query window. The official Statistics Bureau national CPI 2020-base CSV yielded monthly all-items and food indices for 2020-01–2025-12. Both inputs are retrospective revised, not five-cutoff PIT vintages.

The current-vintage WDI API's `lastupdated` is not an observation-specific publication date. The CPI page separates 2010-, 2015-, 2020-, and 2025-base products and reports a linked long-run series with conversion/connection rules; CPI base series must remain separate unless the documented official linking method and vintage are retained. The 2022 CPI 2020-base November PIT record and MHLW October preliminary real-wage observation already in the prior packet remain unchanged. Detailed retrieval, values, missingness, limitations, and provenance are summarized in the acquisition-results document and preserved in the private run.

Eight WDI indicator codes were successfully parsed across two regions (16 valid responses); the chosen but archived UHC and agricultural productivity codes failed in both regions. There are 256 WDI year rows, of which 219 are numeric and 37 null, plus 144 non-null CPI observations. These are observation counts, not coverage or progress scores. No PIT value was newly admitted in this run.

## Decision gate

This proposal does not alter `config/indicators.json`, scoring eligibility, live collection, snapshots, or assessments. Before Phase 8C-3R-3, JANA/user review should decide which candidate series enter a common 5-date acquisition matrix, whether a minimal set is feasible despite the missing direct societal outcomes, and what documentation threshold is required for dated source vintages. No final Japanese model household is selected by this phase.

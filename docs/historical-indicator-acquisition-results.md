# Phase 8C-3R-3: official indicator acquisition pilot

**Status:** limited acquisition completed; all packet/store records remain unreviewed and private. This work does not alter live indicators, observations, collectors, workflows, hypothesis assessments, or the public dashboard.

## Scope and counts

The corrected current catalog has 60 rows: 26 IDs already present in the live catalog and 34 additional candidate series. The candidate count differs from the 28 new rows in revision 2 because five compound candidates were split into independent series contracts (the AI task-outcome family became three series, and four other compound rows became two each). The former candidate ID is retained in `legacy_candidate_id`. `signal_role` is restricted to the existing `leading`, `outcome`, `contextual` enum. Directness remains hypothesis-link-specific.

The acquisition pilot fetched a bounded selection; it did not attempt all 60 candidates or all five point-in-time vintages.

| Acquisition | Attempts | Valid parsed values/records | Missing/failed | Notes |
|---|---:|---:|---:|---|
| WDI API | 20 country/indicator requests | 16 valid JSON responses; 219 non-null annual values among 256 rows | 37 nulls; 4 HTTP 200 JSON API errors | 2010–2025, Japan and World. Current vintage (`lastupdated=2026-11-11`), all `retrospective_revised`. |
| Japan Statistics Bureau CPI CSV | 1 official CSV, 537,956 bytes | 144 monthly observations, 2020-01–2025-12, All items and Food | 0 missing in selected columns | 2020=100; current file retrieved 2026-12-06; exact source-version publication date unknown; terms unknown, private only. |
| Other providers | No new bulk acquisition in this run | Prior R2 probes only | OECD/ILOSTAT/FAOSTAT/UNIDO/IFR and others remain as documented in source audit | No access restriction was bypassed or account created. |

The WDI 219 count is a record count, not 219 distinct series: it represents annual observations in 16 country-series responses. The 37 nulls include the World Gini aggregate (16 null years), latest-year gaps, and renewable-power gaps. These were retained as null. The four invalid responses were two each for `SH.UHC.SRVS.CV.XD` and `EA.PRD.AGRI.KD`; the API returned a JSON message saying that the indicator was deleted or archived. The codes were not silently replaced. The World Bank indicator metadata endpoint still returned names for these IDs, which is not evidence that country-year data remain queryable.

## Acquired retrospective series

The WDI current-vintage extract contains:

| Indicator ID | WDI series | Domain | Region | Unit/definition note |
|---|---|---|---|---|
| `life_expectancy_at_birth` | `SP.DYN.LE00.IN` | health | Japan, World | Years; World Bank API name `Life expectancy at birth, total`. |
| `electricity_access` | `EG.ELC.ACCS.ZS` | energy | Japan, World | Percent of population; Japan is at the ceiling in the selected years. |
| `renewable_electricity_output_share` | `EG.ELC.RNEW.ZS` | energy | Japan, World | Percent of total electricity output; current API has no value from 2022 onward for these aggregates. |
| `rd_expenditure_gdp_share` | `GB.XPD.RSDV.GD.ZS` | science | Japan, World | Percent GDP; latest years are missing. |
| `labour_force_participation_rate` | `SL.TLF.CACT.ZS` | work | Japan, World | Modeled ILO estimate, population ages 15+. |
| `unemployment_rate` | `SL.UEM.TOTL.ZS` | work | Japan, World | Modeled ILO estimate, total labor force. |
| `gini_index` | `SI.POV.GINI` | distribution | Japan, World | Survey-based; irregular Japan years; WLD request returned all-null rows. |
| `gdp_per_person_employed` | `SL.GDP.PCAP.EM.KD` | work | Japan, World | Constant 2021 PPP dollars; broad labor productivity proxy, not sector matched to compensation. |
| `cpi.general.all_items` | Statistics Bureau `zmi2020aa.csv` | living-cost | Japan, national | Monthly index, 2020=100; current file. |
| `cpi.food` | Statistics Bureau `zmi2020aa.csv` | living-cost | Japan, national | Monthly index, 2020=100; current file. |

Exact values and observation-level provenance are held in the unreviewed private observation index and Evidence Packets, not reproduced in this public catalog audit. The API reports `lastupdated=2026-11-11`; later revisions are possible. Modeled labor estimates, national survey Gini, and the broad GDP-per-employed measure have different sources/populations and are not a matched causal panel. Year 2025 appearing in a current API response would not prove availability on 2025-12-31; several queried series have nulls in recent years.

## PIT status across five cutoffs

No new dated release-vintage values were built from these current API/CSV files. Therefore the new WDI and CPI packet observations are all `retrospective_revised` and recomputed as temporally `ineligible` for PIT use. This is deliberate, not a claim that the underlying years were unavailable at the time.

| Cutoff | New PIT values from this run | Existing dated evidence carried from earlier run |
|---|---|---|
| 2010-12-31 | None confirmed | None from this acquisition. |
| 2015-12-31 | None confirmed | None from this acquisition. |
| 2020-12-31 | None confirmed | None from this acquisition. |
| 2022-12-31 | None newly added | Earlier 8C-2R packet has dated national CPI and MHLW preliminary real-wage observations; those records are not overwritten here. |
| 2025-12-31 | None confirmed | None from this acquisition. |

The current 2020-base CPI CSV includes 2022-12, but this row was first available after the 2022-12-31 cutoff and cannot be used as PIT. The earlier 2022-11 PIT release is a different dated release/vintage; its displayed precision differs from the current CSV. No difference between display precisions is interpreted as a revision. Exact values remain in the private, unreviewed packet/index.

## Other-source findings and deferrals

- World Bank: current API response is parseable and provides annual values, but `lastupdated` is a current dataset-vintage date, not each observation's first publication date. The API does not provide the five requested historical snapshots in this trial.
- WHO: prior R2 sample obtained a valid GHO OData record, but this run did not retrieve a multi-year UHC or matched coverage series. WDI UHC code returned deleted/archived API error.
- Japan CPI: official results page lists separate bases and current/old series. The CSV starts in 2020 and uses 2020=100; it cannot be joined directly to 2010/2015 base indices without an explicit official chain-link method. Statistics Bureau page also lists separate historical vintages and notes conversion to 2025-base for its long series.
- Japan MHLW / labor: earlier PIT observations are reused only as references. This run did not independently fetch dated 2010/2015/2020/2025 monthly release files; the current live Japan-labor series remains distinct from this private run.
- OECD and ILOSTAT: prior probes found endpoints that were unavailable/oversized or access limited. No speculative series-key requests or restriction bypass were performed in this phase.
- FAOSTAT: prior unauthenticated API request returned 401; no token/account was used. Public bulk download not retested in this run.
- UNIDO: prior request retrieved dataset metadata but not a comparable value series. IFR detailed stock/density remains paywalled/unclear; only public material was considered.
- IRENA: reuse existing edition-specific LCOE observations as candidates; no new long historical LCOE dataset was downloaded in this run. Distinct currency bases and project/system boundaries remain separate.

## Usage and storage

The WDI API responses are attributed to the World Bank, but original-provider notices and dataset-level terms should be checked before redistribution. The CPI CSV reuse conditions were not confirmed; the raw CSV is stored privately only. Private run path, packet/store validation, record counts, and hashes are in `/home/aqua/data/abundance-observatory/historical/phase-8c3r3/20261206T103946Z/`. No raw source file, observation index, packet, or store was added to Git.

This acquisition does not calculate required living hours, compare productivity with compensation as a matched series, update H1–H7, score progress, or infer social outcomes from capability/driver metrics.

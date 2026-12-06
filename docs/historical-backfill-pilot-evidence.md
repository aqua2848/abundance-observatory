# Historical Backfill 試験資料調査（Phase 8A）

**目的:** 8Cの完全reportではなく、資料が存在するか、当時のcutoffに間に合うか、肯定・反証双方を探せるかを限定確認する。  
**調査日:** 2026-12-06 JST。ここにある資料は正式milestone、observation、signal、仮説評価へ登録していない。数値seriesの新規値も作成していない。

`event/publication/availability/retrieval`は別の日付であり、特定できない日時はnullまたは精度を明記する。本表のリンク先は現在アクセスしたページであり、ページの現在表示を過去に遡及してPIT資料とみなさない。

## 2010-12-31 — 生成AI普及以前の基準

| 分野 | 候補資料と日付 | 確認できた事実/限界 | PIT可否 |
|---|---|---|---|
| 技術・エネルギー | IEA, *Technology Roadmap—Solar Photovoltaic Energy 2010*, publication year 2010: https://www.iea.org/reports/technology-roadmap-solar-photovoltaic-energy-2010 | 2010時点のPV技術の長期roadmapと2050年に関する当時予測資料。技術展開シナリオは実現事実でなく、reportは2025年の実測costでない。公開ページは2010 edition、License CC BY 4.0表記を確認。 | 年内に存在したことは確認できるが、公開日粒度はyearのため、cutoff直前追加・本文版の可能性は資料metadataで再検証。点推定でなく候補。 |
| 経済・労働・社会 | UN DESA, *Millennium Development Goals Report 2010*, 2010-06-23発表。https://www.un.org/millenniumgoals/pdf/MDG_A_Main.pdf | 当時、開発途上国の極度貧困率推計は1990年46%から2005年27%に下がったという報告値、経済危機によるjobs/incomes/hungerへの悪影響、進歩速度が目標達成には不十分との記述を確認。報告値の統計vintageは元source別に分解が必要。 | 日付と発表を一次資料で確認。報告内の数値定義/元提供者を追跡できる項目のみPIT候補。 |
| 制約・反証 | World Bank, *Global Economic Prospects Summer 2010*, 2010年夏版。https://www.worldbank.org/content/dam/Worldbank/GEP/GEParchives/GEP2010b/GEP2010bMainTextEN.pdf | 2010 Q1で工業生産が伸びる一方、一部途上国は潜在水準を10%以上下回り、失業が高い。景気回復の一部要因が弱まる可能性とstructural constraintsを記述。 | dated editionの報告時点を追跡できる候補。WDIの現在値で当時の表を置き換えない。 |

## 2015-12-31 — 深層学習の発展期

| 分野 | 候補資料と日付 | 確認できた事実/限界 | PIT可否 |
|---|---|---|---|
| 技術・エネルギー | IRENA, *Renewable Power Generation Costs in 2014*, report edition 2015: https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2015/IRENA_RE_Power_Costs_Summary.pdf | 2010-14 PV LCOEの低下とutility-scale競争力の向上を報告。WACC assumptions 7.5%/10%、project databaseに基づくと記載。2017 reportは同じ過去年のseriesを再集計しており、2015時点のeditionを後年値で置換しない根拠になる。 | 発行年の範囲は確認。厳密なavailable dateは原版metadata/Internet Archiveで確認前。report edition記載値に限定したB候補。 |
| 経済・制度 | World Bank press release, 2015-06-10: https://www.worldbank.org/en/news/press-release/2015/06/10/developing-countries-face-tough-transition-in-2015-with-higher-borrowing-costs-and-lower-prices-for-oil-other-commodities | 2015年の成長見通しが下方修正、途上国は4年連続の期待外れ成長、高い借入コストや一次産品価格低下の困難を報告。見通しは当時予測で、実現結果でない。 | dated primary press release。cutoff内。予測と実績は別field。 |
| 社会・制度進展 | UNFCCC Paris Agreement: https://unfccc.int/files/meetings/paris_nov_2015/application/pdf/paris_agreement_next_steps_post_adoption.pdf | official document says agreement adopted 2015-12-12. 国際的制度合意の存在を示すが、施行は2016-11-04で2015-12-31時点の実施実績と混同しない。 | adoption日確定。資料は「post-adoption」の文書で、当日公開・利用可能なtext editionは別の公式公開記録で再確認するまでavailability uncertain。PIT採用保留。 |

## 2020-12-31 — 大規模言語モデル発展期

| 分野 | 候補資料と日付 | 確認できた事実/限界 | PIT可否 |
|---|---|---|---|
| 技術 | OpenAI, “Language models are few-shot learners,” 2020-05-28: https://openai.com/index/language-models-are-few-shot-learners/ | GPT-3を175B parameter modelとして提示しfew-shot tasksで結果を報告する一方、難しいtask・web-training-corpus由来のmethodological issueも明記。企業・研究者の自己報告であり、独立再現/実社会task costではない。 | page dateが明示された一次source候補。original version/availability archived copyを確認後にeligible。 |
| 雇用・経済 | ILO, *WESO: Trends 2020*, 2020-01-20: https://www.ilo.org/global/research/global-reports/weso/2020/WCMS_734455/lang--en/index.htm | 公開時点では失業増加予測、decent work deficits/inequalitiesを記述。COVID-19以前のbaseline forecastであり、年末の実績評価ではない。 | 日付・source明確。report版のcurrent pageではなくPDF版を固定。 |
| 危機・社会保護 | ILO, 2020-04-09 social-protection response report: https://www.ilo.org/resource/news/ilo%E2%80%99s-report-social-protection-responses-covid-19-crisis-countries | 2020-02-01〜03-22に46 countries/territoriesで97 measureを発表とするinitial monitoring。後日updateされたMonitorと同値と扱わない。announce数は制度施行・coverage/effectivenessではない。 | 公開日確認。時点snapshotの原版/response listを保存できるか要確認。 |
| 制約・反証 | 同ILO reportの背景と2020-04-20 ILO social protection impact: https://www.ilo.org/resource/news/importance-strengthening-social-protection-systems-cope-impact-covid-19 | pandemicがproduction, worker income/consumption, unemployment, income securityへ影響という当時の危機記録。2021年以降の推計を2020年当時の既知値にしない。 | dated news release候補。独立した日本別seriesは別途要調査。 |

## 2022-12-31 — ChatGPT登場直後

| 分野 | 候補資料と日付 | 確認できた事実/限界 | PIT可否 |
|---|---|---|---|
| 技術 | ChatGPT public research preview, 2022-11-30 (OpenAI official source references date): https://openai.com/index/chatgpt/ | GPT-3.5 based public research preview start. Product release is adoption/access event, not proof of workforce productivity or general intelligence. Page rendering/current edits need old-version verification. | event date widely documented; date-specific original announcement capture before formal use required. |
| 技術/energy constraint | IEA, *Security of Clean Energy Transitions 2022*: https://www.iea.org/reports/security-of-clean-energy-transitions-2022 | 2022 global energy crisis, climate emergency, pandemic social/economic effects as a security context. Report is 2022 edition, exact publication day and source vintage must be captured. | Year-level candidate; likely cutoff eligible, version timestamp still needs confirmation. |
| 経済・社会 | World Bank, *Poverty and Shared Prosperity 2022: Correcting Course*: https://openknowledge.worldbank.org/handle/10986/37739 | Post-shock poverty landscape and first-year pandemic fiscal support analysis. Data years and release date differ; fiscal-policy coverage and survey points need source-specific date. | Report edition candidate; point values require cited tables and as-published version. |
| 制約・反証 | UNRISD, *Crises of Inequality* 2022: https://digitallibrary.un.org/record/4025447 | COVID-era crisis framed with both wealth gains among richest and extreme poverty increase. Authorial analysis, not a harmonized annual series; source underlying exact claims must be checked. | UN library record/year indicates issue, but date/version granularity insufficient for point-in-time until metadata fetch. |
| event date | ChatGPT launch date 2022-11-30 is before 2022-12-31 | Only about one month of exposure existed by cutoff. Do not infer uptake or societal results at year end from later usage studies. | event is temporally eligible if original public release version verified; later outcome claims are ineligible. |

## 2025-12-31 — 現在に近い比較基準

| 分野 | 候補資料と日付 | 確認できた事実/限界 | PIT可否 |
|---|---|---|---|
| AI capability methods | METR, “Measuring AI Ability to Complete Long Software Tasks,” 2025-03-19: https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/ | TH1 method and results released in 2025. The page’s trend continuation projection must not be reported as measured future ability. For 2025 cutoff, only data publicly released by Dec 31 qualify; later TH1.1/TH2 result versions are after cutoff. | page date explicit; exact raw release snapshot at cutoff still to recover from Git history/DVC. |
| Capability counterexample | METR, “Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity,” 2025-07-10: https://metr.org/research/ | Research summary reports its randomized controlled trial found early-2025 tools caused experienced developers to take 19% longer. Narrow sample, tasks and participants; this is a measured result under that study, not universal AI effect. | Dated research entry; paper version/method and publication timestamp to fix before use. |
| Economic/AI research | OpenAI, “Introducing deep research,” 2025-02-02: https://openai.com/index/introducing-deep-research/ | Company described an agent for multi-source research and analyst-style report generation. Capability and product claim; no independent quality/completion-cost inference. | Announcement date explicit; preserve contemporaneous version; classify source type company announcement. |
| Labor/social constraint | ILO, *World Employment and Social Outlook: Trends 2025*, 2025-01-16: https://www.ilo.org/publications/flagship-reports/world-employment-and-social-outlook-trends-2025 | Covers slowing recovery, youth unemployment, gender disparities. Global/regional conditions; not a direct estimate of AI-caused displacement. | dated primary report candidate. |
| Distribution/poverty constraint | World Bank Group, *Poverty & Inequality Update, October 2025*: https://thedocs.worldbank.org/en/doc/229ff18129687a785f08af7cfb28e5e1-0350012025/original/WBG-Poverty-and-Inequality-Update-Fall-2025.pdf | Report states poverty-reduction pace slowed in last decade and shows estimates/nowcasts; estimates incorporate current harmonization, not necessarily 2025-12 vintage of underlying national surveys. | report edition available by year-end, but as-published day and data table vintage must be fixed. Use report statement with caveat; do not swap in 2026 revision. |

## 5. 調査評価

- 5時点それぞれに当時資料候補があるが、sample setは意図的でない検索でもなく、完全な領域横断samplingでもない。2010/2015/2020/2022/2025に均等件数があるように見せない。
- 2010/2015は公式report/energy cost系の資料が見つかりやすい。AIモデル能力seriesは存在しない年代。2020からAI model releases/benchmarksが増える。科学・製造・ロボット・社会制度で時系列根拠に差がある。
- CPI/MHLW/WDIには過去seriesがあるが、当時公開vintageにアクセスできるかは別問題。現在の値だけでPIT reportを完成したふりをしない。
- ここでは正式イベント採用・仮説評価・数値記録をしない。Phase 8C pilotで使う場合もevidence packetを再検証し、1件ごとにsource versionを固定する。

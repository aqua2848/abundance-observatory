# Historical Backfill 情報源監査（Phase 8A）

**調査基準日:** 2026-12-06 JST  **状態:** 調査/限定サンプル。collector/schema/実測データの変更なし。  
この監査の分類は「当該sourceを使った過去記録の実現可能性」で、実測値をbackfillした意味ではない。

## 1. 実現可能性分類

| code | 判定 |
|---|---|
| A | 当時の公表版・公表日時を確認できる公式資料がある。対象pointごとにURL/vintage確認が必要。 |
| B | 検索・手動抽出で再構成できる資料はあるが、全系列/各時点の版固定は不完全。 |
| C | 現在の改訂済み過去統計は取れるが、historical vintageを当時どおり再現できない。 |
| D | 過去対象を後年の評価方法で測った結果のみ。PITの証拠ではない。 |
| E | 有料、再配布制約、または比較定義の重大制約。採用しないか周辺aggregateだけに限定。 |
| UNKNOWN | 今回の調査で利用可否/具体的versionを確定できない。 |

API/CSVの存在と取得可能性の根拠、利用条件は本文中で個別に記載する。シェルからの直接API接続試験は実行環境DNS失敗となったため未確認扱い。無料サイトの公式HTML/PDFと公式資料は調査ツール経由で閲覧し、repositoryへ原資料を複製していない。

## 2. 既存26 indicatorの監査

| indicator_id | source・対象・頻度/形式 | PIT・vintageと判定 | 利用条件/制約・推奨mode |
|---|---|---|---|
| electricity_access | World Bank WDI、WLD/JP/US、年次、Indicators API JSON/CSV | C: 50年以上の現行seriesは取得できるがWDI値はedition更新時に過去改訂される。旧editionのper-as-of取得は未確認。 | API無料、dataset/indicatorごとに元提供者条件を確認。CC BY 4.0 summary、third-party例外あり。現行値は`retrospective_revised`、保存済みdated editionがあればPIT候補。 |
| basic_sanitation_access | World Bank WDI、年次、同上 | C: 上記に同じ。定義変更・元提供者推計・gap fillingに注意。 | 上記。国別/世界集計と定義を保持。 |
| life_expectancy_at_birth | World Bank WDI、年次、同上 | C: 上記に同じ。過去値が推計改定される。 | 上記。health outcomeの一指標で充足度全体を代表しない。 |
| metr_time_horizon | METR TH1/TH1.1公開raw/evaluation code、モデルrelease単位 | D: 過去release modelを後年試験したrunは対象年の既知能力ではない。TH1は2025年公開、TH1.1は2026年公開。評価・suite・公開versionを分離する必要。 | 公開raw-data page/GitHub repositoryは確認。data files DVC/remote参照の場合があり、版単位の再取得性・各file licenseを次工程で精査。PITはcutoff以前に公開されたreleaseだけ。後年runは`retrospective_evaluation`。 |
| ai_inference_token_price | OpenAI/Anthropic/Google等の公式価格ページ・dated announcements、モデル/価格tier単位 | B/UNKNOWN: Wayback captureやdated rate cardがあれば価格point再構成可能。ただしcapture時点≠price start date、未archive期間・動的JS・仕様変更あり。 | 公式価格表は通常見られるがarchive本文再配布条件は別途確認。必要最小限の数値・URL・capture metadataのみ。価格同一モデル・同一条件以外を連結しない。`point_in_time_reconstruction`は証拠があるpointのみ。 |
| real_wage_yoy | MHLW Monthly Labour Survey、JP、月次、速報/確報CSV/XLS/PDF | B/C: 月報・公表履歴で該当時の公表点を手作業確認できる可能性。一括current seriesは改訂・benchmark済み。旧release archiveの全期間完全性は未確認。 | 調査結果の利用条件と出典表示を各表で確認。公表済み月報はAへ昇格可能、現系列はC。速報/確報を別vintage。 |
| real_wage_index | MHLW、JP、月次、base-specific index | B/C: 基準年/benchmark・推計改訂あり。基準年別公表表と月報のpoint-in-time版を確認する必要。 | 上記。index levelと前年同月比を混ぜない。 |
| total_actual_work_hours | MHLW、JP、月次、所定内外を含む実労働時間 | B/C: 月報の当時releaseはPIT候補、現在seriesは改訂の可能性。調査産業・事業所規模・一般/パート定義の固定必須。 | 速報/確報、季調有無を保持。値の減少=自由時間増加とは言わない。 |
| scheduled_work_hours | MHLW、JP、月次 | B/C: 同上。 | 既存source termsに従い帰属。母集団定義固定。 |
| overtime_work_hours | MHLW、JP、月次 | B/C: 同上。 | 同上。 |
| solar_pv_lcoe | IRENA annual renewable cost reports/database、global/region/project、年次報告・PDF/Excel | B: 年次reportに過去年project/weighted averagesを示す。発表時点は確認可能でも、2026年改訂databaseを2010年PITに使えない。 | IRENA reports often copyright with attribution/reuse statements and third-party exclusions; exact report terms check. Use published table extract/attribution and vintage, otherwise no redistributing raw project data. |
| onshore_wind_lcoe | IRENA同上 | B: 各editionの対象・WACC・project mixで比較可能性が変わる。 | LCOEはgrid balancing/transmission/retail tariffを含むとは限らない。 |
| offshore_wind_lcoe | IRENA同上 | B: 海域/設備成熟差が大きい。年・report editionを必須。 | 上記。地域・設備境界を揃える。 |
| battery_storage_cost | IRENA/BESS reports、system boundary・duration別、年次/不定期 | B/E: 過去費用の資料はあるがcell/pack/system/installed scopesやdurationが異なる。 | 定置system costだけに範囲固定。別reportを同系列として継がない。再配布条件reportごとに要確認。 |
| industrial_robot_production | METI Industrial Production/robot statistics、Japan、月次/年次Excel/CSV | C/B: 現在の長期統計は調査可能だが過去release vintageとclassification bridge未監査。国内生産は導入・稼働・労働代替ではない。 | e-Stat APIは登録/app ID要。公式公開ファイルは候補。利用条件/各tableは確認要。PIT可能な dated monthly bulletinsが特定されたpointだけB。 |
| cpi_food | Statistics Bureau Japan CPI, national monthly, CSV/Excel/reports, 2010/2015/2020/2025 base | A/C: 公式ページは複数基準のhistory、旧年報/月報、2020-base CSV、2025-base time seriesを提供。2025基準は2025-01へ遡及接続、旧基準系列/weightsも存在。 | 公的統計利用規約とsource attributionを確認。PITはcutoff前の当時bulletin (A候補)、現行接続値はC。 |
| cpi_housing | 同上、housing category | A/C: 上記。持家の帰属家賃を含む/除く、実家賃実支出で概念が異なる。 | 生計負担額そのものではない。品目変更・weight変更を保持。 |
| cpi_utilities | 同上、fuel/light/water | A/C: 上記。分類・税/補助制度の影響あり。 | CPI変化だけで生活水準を推定しない。 |
| cpi_health | 同上、medical care | A/C: 上記。公的保険、自己負担、利用量を示さない。 | 指数と実際の家計支出を分離。 |
| cpi_transport_communications | 同上、transport/communications | A/C: 上記。 | 構成品目・weightの基準改定を保持。 |
| gini_index | World Bank PIP/WDI, Japan, irregular household-survey years | C: current API free historical survey points; PIP vintages can change survey harmonization/PPP/series. 2025 PIP note documents revisions and 2021 PPP. | PIP catalog identifies CC BY 4.0, source-level exceptions and survey metadata remain. `retrospective_revised` default; as-published report extraction only B when evidence found. Survey year is not publication year. |
| real_wage_index_ex_imputed_rent | MHLW alternative real-wage index, monthly | B/C: same MHLW vintage constraints plus alternate CPI denominator must be preserved. | CPI denominator vintage/version must be paired to MHLW release; no mixed base. |
| solar_pv_lcoe_2025_usd | IRENA 2025 USD aggregate / current data input | C: current report was published after target year, so 2025 value cannot be considered known on 2025-12-31; only earlier release-edition values are eligible. | Must not back-date 2026 publication. Retrospective revised/current edition only. |
| onshore_wind_lcoe_2025_usd | IRENA same report | C: same as above; input project mix/weighted-average data edition. | Current edition not a 2025 PIT record. |
| offshore_wind_lcoe_2025_usd | IRENA same report | C: same; high uncertainty from small regional project samples. | Current edition not a 2025 PIT record. |
| battery_system_installed_cost_4h | IRENA same report, four-hour utility-scale system | C: report version published after observation year; exact 4h scope should remain distinct. | Never blend with cell/pack price; current-version backcast only. |

### 2.1 既存26系列の全般的な期間・頻度

対象年はsource마다異なるため、個別表とmetadataでpoint数を確定する。目安の最古値: WDIは系列により数十年、CPIはofficial tablesで2010年以前、MHLWは公表tableの範囲内で2010年前後、IRENA cost tablesは主に2010年以降、METRはモデルrelease/評価により2019年以降、PIP Giniは断続survey-year。これらは「取得可能な最古年」候補であり、1回のAPI応答で各年当時の公開値を復元できる証明ではない。歴史的公表遅延は統計別release calendarに依存。既存台帳にuniform historical vintage fieldはない。

## 3. 新規候補（実装推奨ではなく調査候補）

| 候補 / source | 期間・形式・利用条件 | 充足社会との関係 / PIT区分 / 主な制約 |
|---|---|---|
| 製造業の付加価値、従業者、労働生産性 / UNIDO INDSTAT, IIP | Official portal offers historical 1963–2024 data in CSV/Excel, free without registration; portal material CC BY 4.0 unless otherwise stated. API and CSV download page confirmed. | Production領域の実測候補。Current-vintage historical series=C; dated yearbooks/official release editions may enable B. ISIC revision/classification, value-added price basis, employment and industrial coverage matter. |
| 農業生産/投入/収量 / FAOSTAT | Public API/OpenAPI, CSV/JSON-like API access, historical annual datasets; FAO database terms specify CC BY 4.0 plus additional terms. | Production/food access contextual; farm output per land is not labour productivity. Revisions and standard codes; C absent dated releases. |
| 農業労働投入 / ILOSTAT + FAOSTAT | ILOSTAT bulk files are gzipped CSV with dictionaries, annual/monthly/quarterly metadata, update daily. | No fee/registration in reviewed bulk docs; terms and underlying national source must be checked. Dataset `last.update` available but old vintages not provided in reviewed docs. C. |
| OECD labour productivity / income distribution / social protection | OECD Data Explorer SDMX API, CSV, free under OECD Terms; SDMX supports `asOf`/includeHistory standard, but provider dataset implementation and actual vintage timestamp must be tested. | API vintage possible in principle, not assumed: C/UNKNOWN until provider test proves transaction-time history. Definitions, population, PPP, seasonal adjustments differ. |
| Science discovery / PubMed, Crossref, OpenAlex, institutional repositories | Crossref public REST API, no registration, JSON metadata; metadata generally reusable, some abstracts may be copyrighted; public query limits. PubMed E-utilities public; publisher text rights vary. | Publication metadata count is not verified discovery, quality or social output. Use for candidate discovery only; milestone fact requires primary paper, replication and impact chain. A/B for dated records, not result validation. |
| Scientific ability benchmarks / METR and papers | Public benchmark papers/data availability varies by task license and release; later test of earlier model=D. | Evaluate replication, independent verification, task definition and dated public versions; no generic numeric science metric selected. |
| Industrial robots installations/stock/density / IFR plus official national stats | IFR annual World Robotics detailed statistics are a paid product (excluded). Public reports/news releases provide selected aggregate charts/totals; Japan METI public production stats are not equivalent to installation/stock. | IFR point values from public press release can be B if the PDF is dated, but not full freely reusable series. Detailed dataset E (no purchase). Production ≠ deployment, operation, labor displacement. |
| Renewable capacity/generation / IRENA, IEA, Ember, national energy agencies | IRENA/IEA annual public reports, historical aggregates/CSV in some releases, licensing varies by report; IEA API/access terms per data product. | Generation/capacity are supply/adoption contextual, not cheap, reliable, dispatchable service. Report editions, base year, currency, definitions; B/C. |
| Household cost and income burden / Japan CPI + Family Income and Expenditure Survey + income/tax/benefit source | Official CPI tables and household survey public tables/API; e-Stat API requires registration/app ID, while CSV/Excel public downloads exist. | CPI vs spending vs need basket are separate; housing tenure, household composition, benefits, taxes and labor hours alignment currently blocks robust historical required-work-hours estimate. UNKNOWN/E until harmonized source/population established. |
| IT vacancy/occupation wages / MHLW Hello Work statistics, Labour Force Survey, ILOSTAT | Public statistical tables downloadable; e-Stat API requires app ID; current/back series definitions vary. | Jobs only within source coverage (e.g. public employment service) do not represent the full job market; occupation classification revisions. Current revision=C; dated annual reports=B possible. |
| Social protection/benefit schemes / ILO Social Protection Monitor, OECD SOCX, government gazettes | ILO reports and dated country official documents; database aggregate histories may be revised. | Distinguish announcement, bill, enactment, implementation, eligibility and actual receipt. A/B for dated legal/public announcement, effect estimates require further source. |
| Healthcare access/outcomes / WHO GHO, World Bank, MHLW | Public API/database and annual reports; country/year availability varies. | Access, spend and outcomes are distinct. Revised historical estimates=C; historic release reports potentially B. |

## 4. Source policy and point-in-time findings

- World Bank Indicator API documentation describes JSON/XML access and current WDI values; World Bank help explicitly states past WDI time-series can change with database update. General Data terms summary is CC BY 4.0 but source-provider terms can override. Use `[WDI API docs](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392)`, `[revisions](https://datahelpdesk.worldbank.org/knowledgebase/articles/114939-how-are-revisions-managed)`, `[terms](https://data.worldbank.org/summary-terms-of-use)`.
- e-Stat API requires a user registration and application ID; terms allow suspension/spec changes and prohibit burdensome access. We did not register or request a key. Official downloads are an alternative for tables that are directly downloadable. See [API terms](https://www.e-stat.go.jp/api/terms-of-use), [FAQ](https://www.e-stat.go.jp/api/api/api/index.php/api-dev/faq).
- Statistics Bureau CPI page lists 2025, 2020, 2015, 2010 and 2005 base data, annual/monthly historic reports, current-base time series, and CSV. 2025-base is retroactively produced from Jan 2025, while pre-Dec 2024 values are linked/converted; published rate changes are not recalculated on that linked index. This establishes series availability, not automatic vintage equality. [History page](https://www.stat.go.jp/data/cpi/1.htm), [2025-base revision details](https://www.stat.go.jp/english/data/cpi/2025plan.html).
- MHLW published survey material explicitly describes estimated time-series comparable values and retroactive benchmark updates; its release notes say preliminary and final results are generally released at 08:30. A current download is not proof of the value available at its observation month end. [MHLW example methodology PDF](https://www.mhlw.go.jp/toukei/itiran/roudou/monthly/r02/02cp/dl/pdf20cp.pdf).
- ILOSTAT bulk facility lists CSV.gz, dictionaries, coverage dates and dataset `last.update`, refreshed daily for changed tables. No as-of version API is described there. [Bulk docs](https://ilostat.ilo.org/data/bulk/).
- UNIDO database page states free without registration and historical period, CSV/Excel; official terms CC BY 4.0 absent exceptions. [Download](https://stat.unido.org/data/download), [API](https://stat.unido.org/unido-statistics-portal-api), [terms](https://stat.unido.org/terms-and-conditions).
- FAOSTAT API/OpenAPI is documented and statistical database terms specify CC BY 4.0 plus extra terms. [API docs](https://www.fao.org/faostat/en/docs/redoc-static.html), [database terms](https://www.fao.org/contact-us/terms/db-terms-of-use/).
- OECD SDMX is free under OECD terms; the SDMX standard defines asOf/includeHistory, but an endpoint advertising SDMX does not ensure historical vintages have trustworthy transaction-time timestamps. [OECD API](https://www.oecd.org/en/data/insights/data-explainers/2024/09/api.html), [SDMX history semantics](https://docs.sdmx.org/latest/rest_api/data/).
- Crossref has a free anonymous REST API and open bibliographic metadata; abstracts may carry separate copyright. From Dec 2025 the official public query rate is 1/s with concurrency 1; polite pool allows 3/s and concurrency 3. No Metadata Plus paid service is needed for modest candidate discovery. [REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api), [access/rates](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication).
- Epoch AI AI model CSV is stated free to use/distribute/reproduce with attribution under CC Attribution; dataset is curated from heterogeneous public sources and can include estimates with stated uncertainty, not a full contemporaneous measurement archive. [Dataset](https://epoch.ai/data/ai-models).
- METR public page links raw data/analysis repository, separate TH1 and TH1.1. METR explains TH1.1 includes changed task suite and may differ; neither family means continuous autonomous runtime. TH1.1 publication is 2026, outside 2025-12-31 PIT. [chart/data](https://metr.org/horizon-chart-embed), [TH1.1 release](https://metr.org/blog/2026-01-29-time-horizon-1-1/), [definition](https://metr.org/time-horizons/).
- IRENA report examples present cost time-series and method conditions; 2014 cost report (published 2015) shows 2010–2014 cost comparisons and WACC assumptions. IRENA 2017 report gives a later revised global weighted trend 2010–2017. This illustrates edition-specific retrospective revision. [2014 report](https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2015/IRENA_RE_Power_Costs_Summary.pdf), [2017 report](https://www.irena.org/-/media/files/irena/agency/publication/2018/jan/irena_2017_power_costs_2018.pdf). Report rights/third-party exclusions still apply; table-level point extraction and attribution preferred to file redistribution.
- IFR public source search found selected press-release PDFs/charts, while detailed World Robotics product is paid; no product will be bought. [IFR 2017 executive summary](https://ifr.org/downloads/press/Executive_Summary_WR_2017_Industrial_Robots.pdf), [IFR 2025 press conference](https://www.youtube.com/watch?v=w1xGp-S3Mf4). The press materials do not provide a uniform public dataset with all country-years.

## 5. 実取得テストの記録

| test | result | interpretation |
|---|---|---|
| Python urllib GET of one WDI API 2010 point | failed before HTTP: `Temporary failure in name resolution` | DNS in this local execution environment unavailable. No HTTP status/body/format or API-vintage response was observed. Not an upstream failure. |
| Python urllib GET ILOSTAT bulk landing page | same local DNS failure | Format/coverage confirmed from official documentation page only, not direct file response. |
| Python urllib GET official METR GitHub README | same local DNS failure | GitHub-hosted content confirmed via connected browsing, not a byte-level runner download. |
| Official Statistics Bureau CPI page opened via connected web fetch | page succeeded; lists historical base periods, annual/monthly reports and CSV links | Confirms official publication structure; this was not a downloaded CSV parser test. |
| Official dated reports/PDFs opened/search-indexed | UN 2010 report, World Bank 2010/2015 reports, IRENA/IEA/ILO/OpenAI/METR dated primary pages/PDF excerpts found | Metadata/selected text can support a sample; full page archive, specific value/table and complete historical version should be independently retrieved during 8C. |

現段階では「取得テスト成功」と報告できる機械可読data endpointはない。必要なAPI ID取得やアカウント登録は行っていない。8B/8Cでネットワーク利用可能なworkflow内にsmall immutable testを設ける場合は、入力、version、payload hash、termsを記録し、repositoryの本番観測へは保存しない。

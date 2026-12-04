# データソース台帳（MVP）

更新日: 2026-12-05。公式資料を参照。今回の実行ホストはDNS障害のため、新collectorのライブ取得テストは未完了です。採用候補はデータセットのライセンスと系列の元提供者を確認し、再配布条件が異なる場合は収録を保留します。

| Source ID | 情報源 | API/認証の確認 | 次の採用前確認 |
|---|---|---|---|
| world_bank | [Indicators API v2](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392) / [WDI catalog](https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators) | APIキー不要。WDIデータセットはCC BY 4.0（World Bank追加条件を含む）と表示。 | 採用3指標の定義・元提供者をAPIメタデータで記録。第三者の別ライセンス表示があれば値の収録を保留。 |
| united_nations | [UN Digital Library: A/RES/70/1](https://digitallibrary.un.org/record/3923923?ln=en) | 国連総会決議の一次資料。 | 決議の採択を記録。各国での実施や生活効果の証拠としては扱わない。 |
| oecd | [Data Explorer API](https://www.oecd.org/en/data/insights/data-explainers/2024/09/api.html) | SDMX API。無料だが規約・レート制限あり | データフロー/構造、対象国・定義、利用規約、系列の意味 |
| estat | [e-Stat API](https://www.e-stat.go.jp/api/en/api-info) | 登録とアプリケーションIDが必要。クレジット表示あり | ID発行、統計表と分類、更新予定、表示要件、利用条件 |
| fred | [FRED API](https://fred.stlouisfed.org/docs/api/fred/) | APIキー必須 | FREDの利用規約、第三者ソースの系列別権利、必須表示文言 |
| clinicaltrials | [ClinicalTrials.gov API](https://clinicaltrials.gov/data-api/api) | 公開試験レコードの取得手段あり | APIスキーマ、更新、地域範囲。登録状況と有効性・承認・普及を区別 |
| crossref | [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api) | 登録不要。polite poolと応答ヘッダーの制限あり | メタデータの範囲・ライセンス。論文書誌を成果の検証と誤認しない |
| metr | [METR公開解析データ](https://github.com/METR/eval-analysis-public) | GitHub公開リポジトリ | ライセンス、データ資産の取得方法、評価バージョン、ベンチマーク範囲 |
| metr_time_horizon | [METR Time Horizons](https://metr.org/time-horizons/) / 版別公式YAML | APIキー不要。TH1.0/TH1.1ファイルを取得テスト済み。CC BY 4.0、METR帰属。 | 評価日・評価対象タスク・実行環境は公開YAMLに含まれないためnull。ベンチマーク版別に保持 |
| mhlw_monthly_labor | [厚労省 毎月勤労統計調査](https://www.mhlw.go.jp/toukei/list/30-1a.html) | 公式XLSXを認証なしで取得テスト済み。PDL1.0対象表示を確認し、出典と加工を明記。 | 速報/確報別に月次取得。訂正/改訂はrevisionを追記。実質賃金の前年比と指数を区別 |
| inference_prices | [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) | 公式価格ページを人手で確認して日付付き登録。APIアクセスなし。 | 月次の手動更新候補。モデル・適用日が不明なら空欄。トークン単価と品質調整コストを区別 |
| milestone_sources | [METR](https://github.com/METR/eval-analysis-public)、[Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)、[ClinicalTrials.gov](https://clinicaltrials.gov/data-api/about-api)、[DOE](https://www.energy.gov/web-policies)、[arXiv](https://info.arxiv.org/help/api/user-manual.html)、[PubMed](https://www.ncbi.nlm.nih.gov/books/NBK25501/) | 6情報源を公開RSS/API/Release metadataのallowlistに登録。週次収集。本文は保存せず候補を人手レビュー待ちにする。 | 規約・取得方法は`config/milestone_sources.json`と[`indicator-research.md`](indicator-research.md)に記録。候補を実証済みマイルストーンへ自動登録しない |
| statistics_bureau_cpi | [CPI result CSV](https://www.stat.go.jp/data/cpi/1.html) | Official national monthly CSV, January 2025 onward; no API credential. Scheduled monthly with METR/MHLW workflow. | Statistics Bureau says PDL1.0 applies unless a different rights note is provided; source attribution is required. Parser fixture-tested; live CSV fetch not tested in this host. |
| world_bank_pip_gini | [WDI Indicators API](https://api.worldbank.org/v2/country/JPN/indicator/SI.POV.GINI?format=json) / [PIP source glossary](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SI.POV.GINI) | Public API; no app ID. Monthly Actions refresh to check for new irregular survey-year values. | World Bank Data Catalog lists CC BY 4.0 plus additional terms; PIP is the underlying source. Existing historical data retained; first new collector fetch pending. |

## 初回データ候補の優先順位

1. World Bank: 地域間で同定義の国/世界系列を確認できる少数の公的統計。
2. OECD: 労働時間または所得・分配の比較可能な系列。
3. e-Stat: 日本向けの家計/物価系列（アプリケーションIDを用意した後）。
4. METR: 知的労働の限定的なベンチマーク指標。一般業務の生産性としては解釈しない。

## Phase 2 — World Development Indicators採用系列

World Bank Data CatalogのWDI項目は2026-11-18更新のメタデータでPublic、CC BY 4.0、年次と記載されています。WDI全体が公式提供元だけの値で構成されるわけではないため、各指標のAPIメタデータに記載された元提供者も保持します。取得器が出力する帰属表示は`The World Bank: World Development Indicators: <WDI sourceOrganization>`形式です。変更・加工を示し、World Bankの推奨を示唆しません。

| Indicator ID | 地域 | API定義・単位 | 元提供者（WDI API metadata） | 更新/鮮度 | スコア扱い |
|---|---|---|---|---|---|
| `electricity_access` (`EG.ELC.ACCS.ZS`) | WLD, JPN, USA | 人口に占める電力アクセス率（%） | SDG 7.1.1 Electrification Dataset / ESMAP, World Bank | WDI年次。元資料の新しいTracking SDG7報告の公開時に更新。鮮度上限3年（暫定運用） | 対象外。SDG 7.1は手頃さ・信頼性・近代性も含むが、本指標はアクセスのみ。weight 1.0候補、norm候補0–100は採点無効 |
| `basic_sanitation_access` (`SH.STA.BASS.ZS`) | WLD, JPN, USA | 少なくとも基本的な衛生サービスを利用する人口割合（%） | WHO/UNICEF Joint Monitoring Programme (JMP) | WDI年次。元系列の改訂・更新を反映。鮮度上限3年（暫定運用） | 対象外。SDG 6.2の適切・公平なアクセスおよび安全管理済み衛生の定義と一致しない。weight 1.0候補、正規化未設定 |
| `life_expectancy_at_birth` (`SP.DYN.LE00.IN`) | WLD, JPN, USA | 出生時平均余命（年） | UN World Population Prospects、各国統計局、Eurostatの人口統計等 | WDI年次。元資料・推計の更新を反映。鮮度上限3年（暫定運用） | 対象外。観測値をAI起因の効果や充足度の点数とは解釈しない。weight 1.0候補、根拠ある正規化目標なし |

実取得（2026-12-04）では3指標すべてでWorld/Japan/USの最新非欠損値が2024年、WDI `lastupdated`は2026-11-11でした。これは取得時点の値であり、次回のAPI応答で更新されます。EU/CNは未取得で、表示上も空欄とします。

Phase 3で、完全カバレッジ（軸に設定された全採点指標が鮮度内で観測済み）と等重みを構成しました。鮮度上限3年は取得日と観測年を混同しないための暫定運用判断で、データ提供元の基準ではありません。norm/axis根拠が整っていないため、指標の`score_eligible`はすべてfalseのままです。

## 参照

- [World Development Indicators catalog metadata](https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators): Public、CC BY 4.0、periodicity annual、カタログの最終更新日を確認。
- [Data Access and Licensing](https://datacatalog.worldbank.org/public-licenses): CC BY 4.0と、データに付随する追加条件、出典提供元が異なるケースを確認。
- [Indicators API documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392) と [API call structures](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581): JSON形式および指標・国コードの呼び出し構造を確認。
- 指標名、説明、source note、source organizationは取得器が各指標APIメタデータから記録。値は指標・地域APIから取得。

FREDはAPIキーと第三者系列の権利条件、OECD/e-Stat APIは登録条件があるため候補のままです。METR time horizonとMHLW月次統計は確認済みの別source IDで取得しています。

## Phase 4.7 additional public observations

| Source ID | Observation | Scope / update | Access and reuse | Caveat |
|---|---|---|---|---|
| `irena_renewable_costs` | Solar/onshore/offshore LCOE and battery-storage cost | Global; 2010 and 2024 annual points; manual report transcription | IRENA 2024 cost report permits reuse with attribution unless otherwise noted; separately attributed third-party content excluded | Generation LCOE is not retail tariff. Battery metric is not known to be directly equivalent to cell/pack/installed system costs. |
| `statistics_bureau_cpi` | Food, housing, utilities, health, transport/communications CPI | Japan; official monthly CSV starts 2025-01; 2025 base; scheduled monthly | Statistics Bureau reuse policy references PDL 1.0, source attribution; collector reads official CSV only | Parser uses synthetic tests; live retrieval is pending DNS recovery. CPI is price movement, not household spending or affordability. Housing includes imputed rent. The 2025-base series is separate from old base products. |
| `meti_iip` | Industrial robots produced | Japan; 2026-01; manual official table transcription | METI official statistics; attribution recorded. No recurring collector configured. | Production is not installation, operational stock, robot density or human-intervention rate. IFR paid statistics were not used. |
| `world_bank_pip_gini` | Gini index | Japan; latest published observation currently stored is 2020; scheduled monthly refresh checks for new survey-year values | WDI terms: CC BY 4.0 plus dataset terms and underlying PIP source attribution | Survey income definitions vary; monthly checks do not imply monthly observations. First collector execution is pending. |
| `mhlw_monthly_labor` | Real wage index with CPI all items and CPI excluding imputed rent | Japan; 2026-09 final; manual transcription from MHLW release | Direct official table/PDF download does not require an API app ID; public data attribution recorded | The existing monthly collector does not yet parse these index columns; do not label these two series automatically refreshed. API use would require e-Stat app registration; no registration was performed. |

Manual entries and deadlines are listed in `config/manual_update_registry.json`. CPI/Gini are now scheduled collectors; their source freshness and successful execution remain distinct. METR, MHLW earnings/hours, CPI, and Gini are checked by the monthly technology/labour workflow (UTC `09:00` on the first day = `18:00` JST); WDI core and Gini are checked by the WDI workflow (UTC `07:20` on the first = `16:20` JST). Candidate digest runs weekly Monday `08:30` UTC = `17:30` JST. Actual last success/failure must be read from Actions run history; no run is claimed solely from these schedules.
# Phase 5追加確認：総務省CPI公式CSV

- 取得先: `https://www.stat.go.jp/data/cpi/2025/csv/zmi2025aa.csv`（全国、2025年基準、品目別価格指数、月次時系列）。
- 2026-12-05の実取得はHTTP 200、173,489 bytes。BOMなし、UTF-8ではなくCP932、カンマ区切り。先頭6行は日本語/英語の項目名、公式Group/Item code、連番、ウェイト等。7行目以降は行方向に`YYYYMM`、列方向に品目コード別の指数。
- 公式コード: 食料`0002`、住居`0045`、光熱・水道`0054`、保健医療`0107`、交通・通信`0111`。名称文字列や月列見出しの検索は使わない。
- 実際のファイルで2025-01〜2026-10の5系列を取得できることを確認。公表日はCSV自体に含まれないため`published_at`に推測値を設定せず、取得日時と分離する。全国・原指数・2025年=100。基準改定系列は旧基準と無条件で接続しない。
- 統計局利用規約はPDL1.0準拠、数値データは著作権対象外として自由利用可能と明記。出典の記載と加工した場合の表示を付す。数値のみを必要最小限のfixtureに利用し、CSV本体はリポジトリに保存しない。
- 取得テストでカテゴリー列/年月行を取り違えた旧parserの不具合を再現し、実形式fixtureに置換した。回帰テストと欠損/異常時の既存ファイル保護テストを追加。

## Phase 5 — 総務省CPI CSV実形式の確認

2026-12-05に公式の[全国・月次、品目別価格指数CSV](https://www.stat.go.jp/data/cpi/2025/csv/zmi2025aa.csv)を取得した。応答200、173,489 bytes、BOMなし、CP932、カンマ区切り。先頭6行は日本語・英語の項目名、公式Group/Item code、連番、ウェイトのメタデータであり、7行目以後は`YYYYMM`を第1列、指数系列を品目コード列に配置する。旧parserは行/列の向きを逆に解釈していた。

食料`0002`、住居`0045`、光熱・水道`0054`、保健医療`0107`、交通・通信`0111`を公式コードで特定し、2025-01〜2026-10の時系列を確認した。CSVに公表日は含まれないため、取得日時と分離し`published_at`は未設定にする。基準年は2025=100、全国原指数であり、価格指数を家計支出・利用量・負担率と同一視しない。2025年基準系列は旧基準と無条件に連結しない。

統計局の[サイト利用条件](https://www.stat.go.jp/info/riyou.html)はPDL1.0準拠と出典表示を定め、数値データは自由利用可能としている。回帰fixtureは実形式を模した5コード・2期間の最小CSVとし、公式CSV全体はリポジトリへ保存しない。

# Abundance Observatory 実装計画（Phase 0）

- 作成日: 2026-11-30
- 仕様書: v1.0.0
- 状態: Phase 0〜3完了、Phase 4は編集レビュー待ち、Phase 4.6〜4.8受入済み、Phase 5完了、Phase 6実装・公開確認済み（ユーザー受入待ち、2026-12-05）。

## Historical Phase 8D status

Phase 8D-4B formalizes indicator-series candidates and proposes a 39-cutoff plan from the selected Phase 8D-2 design input. It is planning-only: no external data acquisition, historical hours calculation, assessment, or live-data change. All plan rows remain unreviewed and the denominator proposal awaits JANA/user review. Phase 8D-4C is not authorized until that review; D20 commit-pinned input replay is required before Phase 8E bulk observation. See [`historical-8d4b-observation-plan.md`](historical-8d4b-observation-plan.md).

## 1. 仕様の理解と実装方針

本ダッシュボードは、技術的な能力の伸びだけで充足社会への進展を判断せず、経済的に利用できるか、生活上の恩恵が広く届いているかを別々に観測する。技術・経済・社会の3軸を並列に扱い、いずれかの軸が未観測または低調なら、その不確かさを隠さない。

初期版は、静的なReactサイトとバージョン管理されたJSONデータを中心に構成する。サンプルは全て「DEMO」と表示し、実測値・予測値・サンプルをデータ上でも分離する。根拠ある基準値と目標値が定義できる指標だけを正規化し、最低カバレッジを満たさない軸・指数は算出不可とする。Stageは総合点から自動決定せず、地域ごとに到達条件と出典を個別に管理する。

まずPhase 1で情報設計、アクセシビリティ、表示状態、サンプルデータを整え、その後Phase 2で採用データソースと指標を少数から追加する。API利用条件や系列定義の確認をデータ採用前の必須作業にする。取得ワークフローは原データを直接上書きせず、検証を通過した変更だけを履歴へ追加する。

## 2. 確認が必要な事項

### Historical Phase 8D approvals and sequencing (2026-12-07)

The approved method-design choices are retained: ten existing domains, H1–H7, nine observation aspects, parallel three-layer views, Core/Driver/Context as an axis independent of leading/outcome/contextual, PIT and retrospective separation, the 39-cutoff schedule, distinct series/fact/revision/source/cutoff references, explicit planned coverage, and four necessary-labor candidate measures. The initial model assumptions are Japan nationwide, age 40, one adult renter, annual basis, no asset income in the baseline; fixed-quantity and era-adaptive needs standards remain separate. This does not approve observations, evidence, assessments, a numeric basket, or calculations.

Phase 8D is split into 8D-1 data integrity (completed with warning), 8D-2 observation framework and indicator/assessment method, 8D-3 necessary-labor model, 8D-4 39-cutoff operations design, and 8D-5 integrated acceptance. Each requires its own phase authorization. Known 8D-1R items D01/D02 are mandatory to resolve before bulk 39-period acquisition or formal freeze. Phase 8D-3 designs the four basic-needs measures and tests generic calculations with synthetic inputs only; it does not collect external data or calculate historical hours. No 39-period collection is authorized by the 8D-2 design work.

## Phase 4.7 — 観測領域拡充・継続観測体制

2026-12-04に作業承認。Phase 4.6を受け入れ、知的労働以外の実測系列を追加し、定期取得状況・観測領域カバレッジ・レビュー候補運用を整備する。先行/結果/背景指標の区分はATIの計算に使わず、ATIは算出不可のまま維持する。今回の範囲で取得条件を検証できない指標は調査のみとし、観測値を推定しない。無料運用を継続し、Issue作成・未承認情報の公開・Phase 5着手は行わない。

優先対象は (1) METRのTH1.1/TH2データ鮮度と別系列管理、(2) IRENA LCOE/蓄電コスト、(3) 総務省CPI、(4) METI産業用ロボット生産統計、(5) World Bankの所得分配指標、(6) 複数プロバイダーの公式API定価。自動取得可能であっても、Actionsの頻度が設定されていないcollectorは「定期自動更新」と数えない。レビュー候補のIssue運用は方式比較までとする。

受入条件は、出典・利用条件・定義・単位・観測期間・改訂/比較可能性をデータ辞書に残し、欠損・失敗で既存レコードを消さないこと、ソース/フロント/パイプライン/テスト/Actions/Pagesを検証し、残課題を`docs/progress.md`に記録すること。Phase 4の編集レビュー状態と完了条件は変更しない。

Phase 5は別途ユーザー承認が得られるまで未着手とする。

## Phase 4.8 — 継続観測体制の完成

2026-12-05に作業承認。週次digestは1件にまとめ、候補ID・候補別状態・掲載履歴を保ち、1回最大10件・優先3件を表示する。未処理候補を後続へ持ち越し、未レビュー候補を正式マイルストーンへ公開しない。dry-runではIssueを作成しない。

情報源の偏りと過去候補キューの件数差を監査し、利用条件・一次情報源・自動取得の実測検証が揃う領域から拡張する。公式CSVやAPIの存在だけではcollectorを定期稼働済みと見なさず、取得/正規化/異常時保護/スケジュールを確認する。手動指標は確認日・期限・手順・作業見積もりを記録し、予定と実行履歴を分離して表示する。

基本生活維持労働時間は、最低生活費と世帯/個人の所得・労働時間の母集団整合が得られるまで試算しない。方法論とデータギャップを提示し、ATIへ接続しない。科学・製造・物流・農業等の未観測理由と代替観測を記録する。

Phase 5への移行条件を評価する。ただしPhase 4の編集レビュー待ち・完了条件は変更せず、Phase 5の実装へ着手しない。

以下は実装を進める前に開発者と決める。Phase 1の実装計画では暫定案を置くが、数値や評価基準を事実として断定しない。

1. **公開先と所有者**: GitHub Pagesの`<owner>.github.io/abundance-observatory/`を前提とする。所有者名、公開リポジトリ作成、公開、pushは別途承認後に行う。
2. **指数の初期表示**: MVP/Phase 3方針としてATIは3軸すべてが算出可能な場合だけ表示し、現在は算出不可とする。各軸も独立して算出可否を記録する。
3. **指数の最低カバレッジ**: Phase 3初期値は軸に設定した採点対象指標の100%（`minimum_axis_coverage: 1.0`）。部分カバレッジから軸値を推定しない。指標セット変更時は方法論版とともに見直す。
4. **「欧州」の地域コード**: EU加盟国集計、欧州地理地域、Eurostat対象国のどれを指すかを定義する。定義が異なる系列は同一の欧州値として合成しない。
5. **基本生活費の標準世帯条件**: 世帯人数、居住地、住居条件、税・給付、所得の対象期間を定義するまで労働時間を算出しない。
6. **公開データのライセンス・再配布条件**: 収録済み3系列はWorld Bank Data CatalogのWDIレコードにCC BY 4.0と追加条件の表示を確認済み。今後の系列はAPI提供と再配布許諾を個別に確認し、権利表示が不明なら値を含めない。
7. **言語・ライセンス**: 初期UIは日本語。WDIデータ条件は記録済みだが、コードおよびリポジトリ全体のライセンスは未選定。

## 3. 技術選定と理由

| 領域 | 選定 | 理由・注意点 |
|---|---|---|
| UI | React + TypeScript + Vite | 仕様指定に沿い、GitHub Pages向けの静的ビルドに適する。`base`はリポジトリパスを考慮する。 |
| グラフ | Recharts | 仕様指定。軸・単位・期間、欠損、系列の出典を読み取れる設計を優先する。 |
| データ処理 | Python + uv + Pydantic + pytest + Ruff | 型付きの入力検証と再現可能な依存管理に向く。取得、変換、検証、採点を分離する。 |
| 保存形式 | JSONを正本、必要な表形式はCSV | 差分をレビューしやすく、静的サイトで読み込みやすい。CSVは出力・分析向けとし、履歴の意味情報はJSON Schemaで保持する。 |
| CI/CD | GitHub Actions | PR検査、手動更新、定期取得、Pagesデプロイを分離して権限を最小化する。 |
| ルーティング | MVPでは単一ページのタブ/セクション、必要なら静的ルート | Pages直アクセス時の404対策を簡素化する。詳細画面が増えたら hash routing などを検討する。 |
| テーマ | CSS変数と`prefers-color-scheme`、手動切替 | ライト/ダークを共通トークンで管理し、色だけに依存しない状態ラベルを付ける。 |

開発・CIはPython 3.12、uv 0.13.7、Node.js 24を使用する。Vite 8の最低要件を満たすNode.jsを用い、npmとuvのlockfileに依存バージョンを固定する。

## 4. ディレクトリ構成案

```text
abundance-observatory/
├── .github/workflows/       # CI、手動/定期データ更新、Pages deploy
├── frontend/
│   ├── public/data/         # ビルド時に配信する生成済み公開データ
│   └── src/                 # React画面、グラフ、型、表示状態
├── pipeline/
│   ├── collectors/          # 情報源ごとの取得処理
│   ├── transforms/          # 標準形式への変換
│   ├── validation/          # スキーマ・品質・鮮度検査
│   └── scoring/             # 正規化、軸スコア、ATI
├── config/                  # 指標、情報源、採点、ロードマップ定義
├── data/
│   ├── observations/        # 出典付き観測値
│   ├── snapshots/           # 追記型の月次指数スナップショット
│   ├── milestones/           # 人手レビュー済みの出来事
│   ├── scenarios/            # シナリオと改訂履歴
│   └── generated/            # サイト表示用データ
├── schemas/                 # JSON Schema
├── tests/                   # pipelineとデータ契約のテスト
├── docs/                    # 仕様、方法論、運用、判断、進捗
├── pyproject.toml
├── uv.lock
├── README.md
└── LICENSE                  # ライセンス決定後
```

フロントエンドの`public/data`は`data/generated`から生成する成果物とし、正本を二重管理しない。MVPの初期化時は仕様書どおり`frontend/src`, `pipeline`, `config`等を作り、静的ホスト制約に合わせてデータのコピー/生成手順を明記する。決定理由は`docs/decisions.md`に残す。

## 5. 初期データソース調査

調査日は2026-11-30。以下は公式ドキュメントの記述を確認した結果であり、APIへの実リクエスト、取得した値の検証、個々の系列の利用許諾確認は未実施。

| 情報源 | 確認できた提供条件 | 初期適性と制約 |
|---|---|---|
| World Bank Indicators API v2 | 公式ヘルプは約16,000系列を案内し、APIキー不要と説明。JSON等で取得可能。 | **初期候補**。貧困、所得、エネルギー等の国・世界系列を探索しやすい。ただし指標ごとに定義・年次・欠測・更新・元データ出典が異なる。世界値を国値で代用しない。 |
| OECD Data Explorer SDMX API | OECD公式案内は無料、SDMXベース、利用規約とレート制限ありと説明。クエリビルダーからデータ/構造クエリを得られる。 | **初期候補**。労働、所得、生活条件、労働時間等。データセット選択、SDMX構造の理解、規約確認が必要。 |
| e-Stat API | 公式ガイドはアカウント登録とアプリケーションIDが必要とする。機械可読データ/APIを提供し、利用時にクレジット表示が必要。 | **日本の有力候補**。家計、物価、労働等。API IDの発行が必要で、どの統計表が系列条件に合うか個別調査が必要。フロントにIDを含めず、Actionsでの取得または手動データ更新を想定する。 |
| FRED API | 公式資料でAPIキー必須。米国中心の時系列に加え一部地域系列を集約。第三者データの著作権・条件は系列ごとに別途確認が必要。API利用時の表示文言と利用規約へのリンクが必要。 | **条件付き候補**。米国の失業、賃金、物価等には便利だが、キー管理と再配布条件の確認が要る。初期MVPではキーを使わず、採用時期を後ろにする。 |
| ClinicalTrials.gov API v2 | 公式APIと機械可読データ提供を確認。全登録研究記録の公開情報を取得できる。 | **領域限定候補**。臨床試験の登録・状態を追う用途に適するが、登録件数やステータスは医療の有効性・承認・普及を直接示さない。国別網羅性とAPI仕様、更新頻度を実装時に確認する。 |
| Crossref REST API | 公式案内は登録不要の公開API、メールアドレスを示すpolite pool、応答ヘッダーのレート制限を説明。メタデータ中心。 | **補助候補**。論文・DOIの発見や書誌情報の補助に使う。査読、第三者検証、科学的発見の成立をCrossrefメタデータだけで判定しない。 |
| METR公開データ | METRの公開GitHubリポジトリに解析コードとタスク実行データがある。タスクの人間所要時間とAI成否から時間 horizonを推定する方法を説明。 | **知的労働の限定候補**。特定のベンチマーク群とエージェント設定での性能指標であり、一般の知的労働全体や現場の生産性へ外挿しない。公開リポジトリ内データの利用条件、DVC等の取得経路、改訂履歴を確認する。 |

## 6. 指標の取得可能性と制約

指標候補は領域により取得頻度と定義の安定性が異なる。Phase 2では「APIがあるか」だけで採用せず、対象集団、分母、通貨・物価調整、地域、期間、改訂、原出典、利用条件まで1指標ずつ固定する。

| 領域 | 初期に取得を検討する観測 | 主な制約 |
|---|---|---|
| 知的労働 | METRの時間horizon、AI推論価格の定点観測 | ベンチマーク代表性、モデル/評価設定の変更、価格比較の条件差。業務導入率は統計調査が必要。 |
| 科学研究 | Crossref書誌メタデータ、個別に検証した成果マイルストーン | 論文数は発見の質やAI因果を測らない。引用・索引の遅れと重複、撤回を扱う必要。 |
| ロボティクス | IFR等の年次ロボット導入・密度統計を調査 | 公開表のアクセス/再配布条件を要確認。台数だけでは汎用性、稼働率、労働代替を示さない。 |
| エネルギー | World Bank/OECD/公的統計の電力アクセス・発電構成、国別価格系列 | LCOEと小売価格、補助金、送電・蓄電込みコストを混同しない。核融合は段階別の定性マイルストーンで扱う。 |
| 製造・物流・農業 | 生産性、農業生産、食料価格などの公的系列 | 産業分類と価格調整、品質変化、地域ごとの差。自動化率に共通定義がない可能性。 |
| 雇用・労働 | OECD/World Bank/e-Statの雇用、失業、労働時間、実質賃金 | 失業増を自動加点しない。統計定義、季節調整、就業の質、制度差を併記する。 |
| 社会制度 | 法令・政策・制度の人手確認済みマイルストーン | 提案、成立、施行、対象人口、給付実績、効果検証を別イベント/状態として持つ。 |
| 生活コスト | CPI構成品目や家計調査、住宅・エネルギー価格系列 | 世帯属性と地域で負担が異なる。CPI指数を実際の基本生活費と同一視しない。 |
| 富の分配 | OECD/World Bankの中央値所得、貧困、ジニ等 | 定義・収録年の不一致、上位所得捕捉、改訂。地域をまたぐ単純比較に注意。 |
| 医療・生命科学 | ClinicalTrials.gov登録状況、健康寿命/医療アクセスの公的統計 | 登録試験は有効性や承認ではない。前臨床、臨床、承認、普及を分けて記録。 |

初期の3〜5系列候補は次の順に絞り込む。

1. World Bankから日本・米国・世界で同一定義のマクロ系列を選び、指標ごとの原出典と利用条件を確認。
2. OECDから労働時間または所得・分配のSDMX系列を1〜2件選定。
3. e-Statで日本の生活コストまたは家計関連系列を1件選定（API ID取得後）。
4. 数値指数と混ぜない補助データとしてMETRの特定バージョンを候補化。

これは採用決定ではない。具体的な系列コード、基準値・目標値、正規化方向は、メタデータと利用条件を確認してから設定する。

## 7. データモデル案

### 7.1 観測レコード

仕様例を拡張し、値がない状態と取得に失敗した状態を区別する。値を持たないレコードを0として扱わない。

```json
{
  "observation_id": "wb:SP.DYN.LE00.IN:JP:2024",
  "indicator_id": "life_expectancy_at_birth",
  "region": "JP",
  "observation_period": "2024",
  "value": 84.0,
  "unit": "years",
  "published_at": "2026-01-01",
  "retrieved_at": "2026-11-30T00:00:00Z",
  "source_id": "world_bank",
  "source_url": "https://api.worldbank.org/v2/country/JPN/indicator/SP.DYN.LE00.IN",
  "status": "observed",
  "verification_status": "primary",
  "is_demo": true,
  "revision": 1,
  "notes": "形式例。実測データとして使用しない。"
}
```

上の数値は構造例のための架空値であり、公開用データには入れない。Schemaでは`status`を`observed`, `not_collected`, `missing`, `fetch_failed`, `invalid`などの列挙値にし、`value`のnull許容、取得日時、単位、対象期間、出典、検証状況を検査する。対象地域、統計上の母集団、変換履歴、ライセンス情報は系列メタデータに持たせる。

### 7.2 指標定義

`indicator_id`, 日本語/英語名, 領域, 軸, 定義, 単位, 方向, 正規化方式, 基準値/目標値と根拠, 重み, 地域, 更新頻度, 許容鮮度, 出典ID, 取得方法, 制約, 方法論バージョンを管理する。正規化値を定義できない指標はスコア対象外にする。

### 7.3 情報源・マイルストーン

情報源は提供主体、種別（政府統計/企業/論文等）、URL、API条件、取得方法、ライセンス/再配布メモ、確認日を管理する。検証状態（Verified/Primary/Reported/Speculative/Unknown）は情報源種別と独立させる。

マイルストーンは発生日、地域、領域、進展/後退/中立、成熟度、検証状況、根拠URL、レビュー者/レビュー日、訂正・撤回との関係を持ち、指数に直接加算しない。

### 7.4 スナップショット

月次スナップショットは追記型で、対象年月、算出日時、方法論版、設定ハッシュ、各軸スコア、ATIまたは算出不可理由、軸別カバレッジ、採用観測ID、情報源、鮮度、処理バージョンを保存する。過去計算を改訂する場合は新しい計算版を追加し、旧スナップショットを残す。

## 8. Phase 1以降の実装計画

| フェーズ | 作業 | 完了条件 |
|---|---|---|
| Phase 1: MVP | リポジトリ初期化、React/TS/Vite、トップ、10領域、3軸、ロードマップ、デモ時系列グラフ、方法論/出典説明、レスポンシブとテーマ、CI、Pages向けビルド、README/運用文書 | 受け入れ条件を満たし、デモ/欠損/算出不可が判別できる。必要な自動テストを実装しCIが通る。 |
| Phase 2: 実データ | 3〜5系列の出典・定義・利用条件を確定、取得器、変換、品質検証、履歴保存、日本/世界表示 | 取得条件が再現可能で、失敗時も既存データを保持し、取得日時を正しく表示する。 |
| Phase 3: 指数・更新 | 正規化根拠、等重み初期設定、最低カバレッジ、鮮度、ATI、月次スナップショット、週次/手動Actions | 欠損を補完せず算出可否が決まり、スナップショット履歴が保護され、失敗時の既存データが維持される。 |
| Phase 4: 定性観測 | 人手レビュー済みマイルストーン、時系列表示と絞り込み、Stage条件とのリンク、編集手順 | 進展/後退、成熟度、根拠、検証状況が追跡可能。撤回/訂正を残せる。 |
| Phase 4.6: 本格観測開始 | 指標のleading/outcome/contextual分類、METR time horizon、推論価格台帳、日本の賃金・労働時間、週次マイルストーン候補収集とIssuesレビューキューdry-run、実測状況表示、Actions更新 | 公式出典・取得条件を記録し、テストデータと実測を分離。自動収集候補は未確認と明記し承認前に公開マイルストーン化しない。既存pending_reviewを維持。Actions・ブラウザー表示を検証する。 |
| Phase 5: シナリオ/高度化 | 3シナリオと対象年、半年レポート、地域比較、基本生活労働時間、英語、ダウンロード、LLM補助の検討 | 予測と実績が分離され、前提・根拠・反証・見直し日が保存される。LLM候補を未検証事実として自動公開しない。 |

### Phase 2 実施内容・完了基準（2026-12-04）

- World Development Indicators（WDI）から、電力アクセス（`EG.ELC.ACCS.ZS`）、基本的な衛生サービス利用（`SH.STA.BASS.ZS`）、出生時平均余命（`SP.DYN.LE00.IN`）の3系列を採用候補として調査・収集する。
- 地域はWorld Bank APIの集計値`WLD`、日本`JPN`、米国`USA`に限定する。欧州・中国はこの取得器の対象外であり、UIで値がない場合に他地域の値を代用しない。
- 定義、単位、原出典、WDI更新日、観測期間、取得日時、利用条件と帰属を指標台帳・各観測レコードへ記録する。WDIのデータセットライセンスを確認し、属性ごとの元提供者も表示する。
- 取得器は最新の非欠損値を取得し、全リクエストとスキーマ検証に成功した場合だけ追記する。同一系列・地域・期間の値に訂正があれば新revisionを追加する。失敗・欠損で既存記録を削除・上書きしない。
- 3系列は観測・表示用であり、スコア対象にはしない。基準値/目標値と根拠、正規化方式、重み、最低カバレッジ、鮮度上限が決まるまではATI・軸スコアへ接続しない。
- 公開UIでは選択地域の観測値・期間・取得日・出典を独立した一覧として表示する。デモ指数チャートはDEMOと表示したまま、実測値と混ぜない。

Phase 2の採用判断は、個々のWDI系列についてWDIのライセンス表示と指標メタデータを確認することを条件とする。World Bankの一般API利用説明だけを再配布許諾の根拠にしない。第三者提供元が異なる利用条件を明示した場合は、その系列を公開データに含めず、メタデータと保留理由を記録する。

2026-12-04に3系列の定義・元提供者・WDIデータセットのCC BY 4.0表示と追加条件を確認し、World/Japan/USの9観測を収集・検証した。フロントエンドで地域ごとの値と出典を表示し、ATI・軸スコアからは分離した。Phase 2の完了条件を満たす。定期更新、鮮度判定、指数枠組みはPhase 3で実装した。スコア有効化に足る正規化根拠がないため、値は引き続き算出不可。

### Phase 3 実装完了（2026-12-04）

- 等重み、軸ごとの完全カバレッジ（100%）、年次観測年を基準とした3年の暫定鮮度上限、線形正規化関数、幾何平均ATIを構成可能にする。
- 3系列の正規化候補を調べる。電力アクセスはSDG 7.1の目標をすべて表さず、基本衛生サービスはSDG 6.2の安全管理済み定義と異なり、平均余命には移行指標としての根拠ある目標値がない。よって現在はどの指標も採点有効化しない。
- 月次snapshotを追記型で生成し、設定ハッシュ、入力観測ID、鮮度、地域別の算出不可理由を保存する。週次/手動WDI取得Actionを追加する。
- Phase 3の数値スコア公開は、各軸を代表する系列と各系列の正規化・重み根拠が揃うまで行わない。スナップショット/鮮度/更新機能は実装するが、ATIは引き続き算出不可。

Python/frontend検査とsnapshot契約検査に成功。GitHub Actionsの実行はremote未設定のため未確認。実スコアは採点有効化条件が揃わないことによる算出不可状態。

Phase 1では外部API・秘密情報・公開リポジトリを必要としない構成にする。GitHub Pagesの公開やpushは、リポジトリ所有者と公開先が決まった後の明示的承認を得てから行う。

### Phase 4 実施中（2026-12-04）

- マイルストーンのJSON Schemaと検証CLIを追加し、方向（進展/後退/中立）、領域、地域、成熟度、出典種別、検証状態、編集レビュー、Stage関連、訂正・撤回の関連を独立して記録する。
- 一次資料で確認できる国連総会決議A/RES/70/1の採択を記録。採択イベントを実施・効果と混同しない。出典の検証区分は`primary`、人手編集レビューは`pending_review`と明示。
- UIに地域・方向・領域のフィルタ付きマイルストーン画面を追加。Stageとの関係は文脈上の関連に留め、到達判定に使わない。
- 人手レビュー待ちの初期レコードがあるため、Phase 4は人手レビューと訂正・撤回の運用確認後に完了とする。レビュー済みのふりをした記録は作らない。

## 9. リスクと対策

| リスク | 対策 |
|---|---|
| 技術性能を社会的進展と誤認 | 3軸を独立表示し、総合指数には最低カバレッジを要求する。 |
| 指数が科学的確立度を誤解させる | 暫定モデル、非達成率であること、算出式、使用指標、根拠を常時公開する。 |
| 比較不能な地域・時点の混在 | 地域コードと統計条件を保持し、異なる定義を単純結合しない。改訂値・公表日・取得日を保存する。 |
| データの欠損や古さを好転として扱う | 欠損はnull/状態で保持し、鮮度上限を設け、古い値は明示する。 |
| 自動取得失敗で履歴を壊す | 一時領域に取得し、スキーマ/品質検証後に差分適用。失敗時は前回正常データを保持する。 |
| 利用条件違反やAPIキー漏えい | 系列単位の利用条件確認、APIキーはActions Secretsのみ、フロントへキーを埋め込まない。再配布不可なら値を含めない。 |
| 公開Actionsの権限・供給網リスク | 最小権限、依存バージョン固定、読み取りと書き込みワークフロー分離、PRで生成差分をレビューする。 |
| GitHub Pagesのbase/直アクセス問題 | Vite baseをPagesパスに合わせ、MVPはSPAサーバーrewriteに依存しないルーティングにする。 |
| 技術・政策マイルストーンの誤判定 | 数値指数に入れず、出典付きで人がレビュー。撤回・否定的結果を履歴に残す。 |
| 長期運用の担当交代 | docsに更新・復旧手順、方法論変更、データ源の移行履歴を記録する。 |

## 10. 再現可能な開発環境

- Python 3.12とuv 0.13.7。依存は`uv.lock`に固定。
- Node.js 24とnpm。依存は`frontend/package-lock.json`に固定。
- CIでPython/frontend検査、観測・マイルストーン・snapshot契約検査、Pagesビルドを実行する。
- ローカル依存物、ビルド成果物、環境変数ファイル、秘密鍵は`.gitignore`で除外する。

## 11. 参照資料

- [World Bank Indicators API documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392)
- [OECD data via API](https://www.oecd.org/en/data/insights/data-explainers/2024/09/api.html)
- [e-Stat API overview](https://www.e-stat.go.jp/api/en/api-info)
- [e-Stat API user guide](https://www.e-stat.go.jp/api/api/api/index.php/en/api-info/api-guide)
- [FRED API documentation](https://fred.stlouisfed.org/docs/api/fred/)
- [FRED API terms of use](https://fred.stlouisfed.org/docs/api/terms_of_use.html)
- [ClinicalTrials.gov API](https://clinicaltrials.gov/data-api/api)
- [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api)
- [Crossref access and authentication](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication)
- [METR public analysis repository](https://github.com/METR/eval-analysis-public)
- [METR time horizons and methodology overview](https://epoch.ai/benchmarks/metr-time-horizons)

### Phase 5 — 充足社会移行仮説・評価方法論

**目的:** ATI算出より先に、7つの移行仮説について支持・反証・不足を比較可能な形で記録する。既存3軸・10領域は維持し、仮説は追加レイヤーとする。

**順序:** (1) CPI official CSV parserの実データ形式修正と回帰fixture、(2) 仮説・証拠関係をデータ辞書とSchemaに定義、(3) 評価状態/証拠強度/鮮度/比較可能性/coverage/review状態、(4) 初回の未レビュー評価snapshot、(5) 仮説評価・条件付きシナリオ・ボトルネック画面、(6) H6実測不可の理由表示、(7) テストとPages確認。

**判定の制約:** 観測不足を停滞としない。進展/停滞/逆行には指標別の事前基準と比較可能な複数時点を要する。`mixed`には支持・反証双方を必要とする。未承認マイルストーンは使用しない。ATI/将来確率/到達年は算出しない。

**完了条件:** CPI実CSVの取得・正規化・品質検証がActionsで成功するか、未完了理由を明記していること。7仮説のSchema/辞書対応が検証され、初回評価がpending_reviewで履歴保護されること。公開画面で状態・限界・条件付きscenarioとH6算出不可が分かること。既存の3軸/10領域、Phase 4編集レビュー条件、pending_review milestoneが維持され、CI/CDが成功すること。

### Phase 6 — Abundance Radar

**目的:** 既存の観測領域・3軸・H1〜H7を維持し、指標単位の変化検知を仮説全体の評価と分離する。シグナルをレビュー可能な追記履歴として保存し、INFO/WATCH中心にダッシュボードへ表示する。

**順序・結果:** (1) CPI GitHub-hosted run確認、(2) signal schema/ruleと比較可能性、(3) 実測dry-run/append-only signal・review履歴、(4) Radar画面・overview preview、(5) collector完了後の検知workflow接続、(6) Codexレビュー手順と通知方式文書、(7) Python/frontend/ブラウザーテスト、(8) commit/push/Pages確認。全項目を実装し、GitHub-hosted CIおよび公開URL上のPlaywright確認まで完了。最終受入後にPhase 7へ進む。

**完了条件:** シグナルが仮説評価や未承認マイルストーンを変更せず、異なる系列を混合せず、dry-runに副作用がなく、workflow実行が冪等であること。既存観測値、snapshot、Phase 4編集レビュー条件を保持し、CI/CDと公開画面で履歴・不足・限界が確認できること。

**対象外:** ATI算出、到達年・シナリオ確率、課金API、実Issue作成、正式マイルストーン承認、外部通知、Phase 7。Phase 7は本Phaseのレビュー後に別途承認を得る。

### Phase 7 — 定期観測レポート・変化速度の観測

**目的:** 個別signalの時間性と月次の全体像を分けて示し、初回・過去傾向、取得後の新観測、訂正、速度変化を混同しない。10領域、3軸、H1〜H7、ATI基盤は維持する。

**実装:** append-only temporal classification events、revision-envelope monthly reports、JSON Schema、決定的レポートgenerator、2026-12月中baseline、coverage監査、レポート画面、毎月3日12:00 UTCの月次workflow（collector翌々日）、月次人手レビュー手順を追加する。初回既存19件は13 BASELINE/6 REVISION。時系列の比較数・閾値の根拠が不足するため加速・鈍化・反転を推定しない。

**判定の制約:** NEWは新規取得結果を示すだけで発生日の新しさを意味しない。イベント、公表、評価、取得、検知日を分離し、不明値はnull。異なる地域・期間・定義を比較しない。初回レポートは前月比較不能、ATI/到達年/シナリオ確率なし、未レビュー情報を承認済み根拠に使わない。

**完了条件:** 生成がSchema検証を通過し、同じ入力で冪等、履歴を保持し、月中と確定を区別すること。coverage・データ品質・H1〜H7・signalへの参照が閲覧できること。定期実行が失敗時に既存レポートを保持し、差分時のみdeployすること。Phase 6のcollector→signal実環境E2Eは独立の継続課題として記録する。

### Phase 8案（未承認・着手禁止）

人間レビューの運用結果を踏まえ、比較可能な複数月レポート、訂正追補、レビュー負担を評価する。ATIや予測を自動化しない。Phase 4編集レビュー完了条件を変更しない。

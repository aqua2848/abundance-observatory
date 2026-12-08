# 作業進捗

## 2026-12-08 — Phase 8D-4C1R 取得基盤の修正・再検証（JANAレビュー待ち）

- Gate 0で開始HEAD/originを確認し、C1R訂正版の53項目、8D-4A/3/2/1R/1、8C-4/R4/3Dの保存manifest、指定freeze recordおよび3D canonical storeを読み取り検証。C1R前任runのmanifest-generator commitとfreeze record commitの不一致は既知のD21として再現。既存run・freeze recordは変更していない。
- 新形式のstrict freezeに、repository identity、generator commit/path/hash、execution commit、freeze-operation commitの分離と照合を追加。固定Git blob、保存snapshot、lockfile、実行時importの検証と、T01-T47のJUnit証跡hash結合を強化。旧manifest/freeze recordはaudit-only後方互換。
- acquisition jobのcheckpoint/attempt/raw整合性、mock retry・host rate state、秘密情報redaction、合成メディア多様性の検証を拡張。production HTTPは無効のまま。D25/D26のprocess-kill・包括的予算試験、D28の実通信受入は残課題として保持。
- ローカル品質検証: Ruff成功、pytest 274件成功、compileall成功、`git diff --check`成功。README回帰（signals/月次report/Observation・Milestone・Snapshot Schema/WDI CLI/隔離Snapshot）、選択済み5 cutoff Packet、3D canonical store検証も成功。保存raw 16ファイルからWDI 256件を再構築し、欠測37件とPacket値の一致を確認。実行ログ、行単位検証マトリクス、2回独立生成、private run freeze、展開検証済みJANA ZIPを作成する。すべて未レビュー。外部観測取得requestは0。
- 生成器の独立実行で入力snapshot用ディレクトリが既に存在するケースを確認し、既存出力を上書きせず再利用できるよう初期化を修正。修正後もRuffとpytest 274件成功。
- 独立生成の比較処理を追加し、論理成果物を比較対象、実処理時間とfile indexを非決定的記録として分離。比較処理テストを追加し、Ruff成功・pytest 275件成功。
- レビューpacketの必要ファイルを照合し、取得アーキテクチャ、状態機械、checkpoint/recovery、retry/rate-limit、security、source rights、source-version/PITの説明とplan-task対応・合成回復summaryを生成器へ追加。報告書はmock実装の保証範囲を明記し、実HTTPや意味検証を主張しない。
- JUnitが`<testsuites>` wrapperを持つ実pytest出力でsummaryが0件と誤読される生成器不具合を検出・修正。wrapper配下のsuite件数を集計するテストを追加し、pytest 276件、Ruff、compileall、diff checkが成功。訂正前の未凍結試行`20261208T124500Z-c1r-integrity-review`は削除せずprivate historical領域に保持し、正式選択runとして扱わない。正式凍結runは`20261208T124700Z-c1r-integrity-review`。

## 2026-12-07 — Phase 8D-4B 観測計画（JANAレビュー待ち）

- Gate 0: 開始HEAD/origin `d0af5221bb5ad76b2df0ef4454808860515d6120`、開始worktree clean。8D-4A finalized run (26 entries), 8D-3 selected (33), 8D-2 selected (15), 8D-1R/8D-1 finalized, C4/R4/3D canonical inputs were checked against the supplied SHA256SUMS hashes. 8D-1/1R/4A external freeze records and the 8D-4A 18-file protection manifest were verified. 8D-2/8D-3 remain selected but not finalized. Their payloads match; historical generator commit linkage remains a D20 issue, not new payload corruption.
- The 8D-2 catalog was read directly: 64 unique indicator candidates (26 live, 34 new, 4 necessary-hours), 64 lineage rows, 448 hypothesis-indicator links, 144 named series/region/mode scopes, 30 Japan pilot targets and 39 explicit cutoff dates. They are separate frames, not a summed coverage denominator. The 39-date schedule was retained verbatim.
- This phase adds an offline-only plan generator and test, a method document, and D20 in the canonical debt register. No external requests, new observations, basket amounts, necessary-hours calculations, hypothesis changes, live data/config/collector/workflow/UI changes. Source URLs/keys and legal terms remain candidates unless prior local implementation evidence is labeled narrowly; no current accessibility or permission is inferred.
- The plan generator produced the 26 requested review files plus input snapshots, manifests, logs and validation. It preserved 64 indicators (26 live/34 new/4 necessary-hours), 64 lineage rows, 448 hypothesis links, 70 series candidates, 51 source candidates and all 39 cutoff dates. Expanded proposal: 3,160 rows (3,081 PIT references + 79 retrospective ranges), with 1,480 proposed required, 1,680 optional; denominator remains unapproved. Priority counts P0/P1/P2 = 1,240/1,680/240. Acquisition/source rights remain unverified where not documented in saved inputs.
- First private run `20261207T142129Z-indicator-plan` was finalized but had contradictory summary language (`freeze not performed` while its external registry was FINALIZED). It was not modified. Corrected superseding run `20261207T142634Z-indicator-plan-r2` records the supersession and names the external registry as authoritative. The superseding run is FINALIZED/PASS_WITH_WARNING with 34 manifest entries; SHA256SUMS hash `115a8cac999e1744a0305f052ea8f002fab60290ce726c7ae369dd3c06dadbd8`, external freeze record hash `a7c2cf4fc38f3cdf653450580dd869ab1f9b5d1ccd16506b854309aa34022d83`. `validate_frozen_run` returned no errors. Two independent offline builds were byte-identical before freezing.
- Final local regression: Ruff passed; pytest 215 passed; compileall and `git diff --check` passed; Observation/Milestone/Snapshot schemas, WDI CLI, signals dry-run, monthly report dry-run, isolated snapshot generation/check all passed. All 18 file-level live protection hashes match. Existing observations/evidence/assessments were not changed. Frontend/browser and GitHub CI/Pages checks are pending push. All planning records remain unreviewed; the denominator and semantics await JANA/user review.

## 2026-12-07 — Phase 8D-4A 基盤品質改善（未レビュー）

- 開始HEAD/origin/mainは`1de7f89a591dc563084ec672dba52d4639f0fb96`でworktree clean。8D-3(33 entries)、8D-2(15)、8D-1R(67)、8D-1(31)、C4(16)のSHA256SUMS期待値を確認。1D/1R frozen validation成功。3D canonical storeも期待hash一致。8D-2は後続の`historical-backfill-plan.md`変更でinput manifest hash差異が1件あるが、選択run自身のmanifest列挙成果物は正常。8D-2/8D-3は選択済みだが未凍結として扱う。
- 8D-3設計方針16項目と、労働必須/現金給付で有償労働不要/現物・無償サービスで基礎需要の金銭支払不要、の3状態を方法論に記録。B1/B2/B3は概念定義、B2中心、2025固定基準は第一候補、basket・金額・制度値は未確定。金銭依存度と無償労働の補助候補を既存ID/分母/live指標数を変えず登録。
- D01原因: freeze recoveryが外部registry公開前にrun全体を検証せず、published record回復では検証前にpending証跡を削除し得た。修正後は公開前後に検証、失敗時はpendingを保持。D02原因: final validationにrun ID照合がなかった。新規finalizeはvalidation `run_id`一致を要求し、validation JSON SHA-256をfreeze recordに結合・検証。古いfreeze recordはhash項目なしでも読み取り可能。
- D03のone-sided-null時の負数見逃しも回帰テストで確認し修正。D12は8D-2 summaryが9件と記録する一方、ファイル単位の一覧がなく、8D-3 manifestは8 observation JSONを列挙。現行ファイルのhashを明示可能にしたが、第9件の歴史的パス・hashと当時baselineは確定不能のためpartially_resolved。
- `pipeline/historical_protection.py`と合成テストを追加し、ファイル単位hash、正確な対象path集合、symlink・path traversal・欠落・変更検知を実装。D04-D06、D13-D19およびR4/C4/telemetry/CPI/fact identity監査留保を保持し、担当phase・blocker・解消条件をregister化。
- 必要労働時間計算器は合成専用の有限候補grid solverであり、連続領域の厳密解、制度閾値発見、週/月の就労資格判定、共有現金給付配分、現物給付の品質/アクセスを保証しないことをstatic reviewで明記。日本の実制度計算器や実測値は追加していない。
- 保存済みC4/R4入力から8D-1R archiveを2つの独立出力へオフライン再生成。双方byte一致し、crosswalk 1,075、archive 981、cutoff refs 94、metadata revisions 256、missing 37、numeric rows 651、source IDs 63、source versions 64、endpoint 15/15を一致確認。外部取得なし。
- 8D-4A対象テストとRuffを実行済み。全体ruff、pytest（210 passed）、compileall、signals dry-run、monthly report dry-run、Observation/Milestone Schema、隔離snapshot生成/検証、git diff --checkも成功。残る回帰検証およびprivate runの最終成果物はこの作業中に記録する。
- 全結果はunreviewed。8D-4B以降・39時点取得・実データ取得・仮説評価変更なし。
- D01追加確認: recoveryはpending SUMSを所定位置へ準備後、外部freeze recordを公開する前にrun全体を検証する。検証失敗時はregistry未公開のままpending証跡を保持。既存recordがある異常回復も、検証後にのみsidecarを削除。新規finalizeでは空manifestを拒否し、選択入力を必須化。
- freeze CLIでPhase固有の安全なrun相対validation artifact pathを指定可能とし、new recordへpathとSHA-256を結合。legacy recordは従来の8D-1R pathをfallbackとして読む。D01/D02回帰テスト込み全pytest 212 passed、Ruff・compileall・diff check successful。
- Commit `bf95dc89ae7f517bab277409a5fa059b1266a66b` のCI run 47832602638とPages deploy run 47832602522はsuccess。Phase固有validation-pathおよび必須選択入力の追加修正はcommit `dc4ba1b0254c4d2051a1eba07dbec40620aeaafc`後に継続。
- 最終実装commit `1e26d838da98d29e83b97438b03eb2b30438d84f` をpush。CI run 47833438389（pipeline/frontend両job success）、Pages deploy run 47833438414 success。公開homepageはHTTP/2 200。ローカルinteractive browser checkはfrontend/browser依存未導入のためNOT_RUN。ローカルruff、pytest 212件、compileall、Schema、dry-run、隔離snapshot検証はsuccess。
- 新規private run `/home/aqua/data/abundance-observatory/historical/phase-8d4a/20261207T133618Z-integrity-regression/` をPASS_WITH_WARNINGでFINALIZED。15 JANA report files、selected input manifest 28件、protected live file list、code/scripts/logsを保持。外部freeze record `/home/aqua/data/abundance-observatory/historical/freeze-registry/phase-8d4a/20261207T133618Z-integrity-regression.json`、SHA256SUMS hash `166130a71bec3986345531495b906dc8900f15f5719691414e5fb7e4c5a691d6`、26 manifest entries、validation hash結合済み。`validate_frozen_run` errorなし。全ディレクトリ700・ファイル600、WSL読込を確認。
- D01/D02は解消。D03も解消。D12はcurrent file-level manifestを作成したが、旧8D-2の9番目のパス/hashが残存成果物から再構成できずpartially_resolved。8D-4B以降は未着手。データ、Evidence、仮説評価はunreviewedのまま。

## 2026-12-07 — Phase 8D-3 必要労働時間・基礎生活水準モデル設計

- 開始HEAD `e401b98dcd1898615d1c4b6bf360ba32588265a5`、origin/main一致、worktree clean。8D-2選択runの期待SHA256SUMS hashと15 manifest filesを検証し、C4/R4/8D-1R freeze/hashおよびlive observation hashesも一致。外部取得なし。
- 4指標の測定境界、承認済み参照世帯、固定/時代適応standard、費目候補、賃金選択肢、税・保険・給付ルール、PIT/retrospective分離、実行可能時間と非単調resource関数を文書化。実制度値、basket金額、実際の必要時間は設定・算出しない。
- `pipeline/necessary_labor.py`は有限値検証、単位明示の年換算、合成累進税/閾値控除/逓減・給付cliff、就労費用、候補時間集合上の最小解、費目別雇用非依存coverageを実装。格子上の答えを連続時間の厳密解とは扱わない。
- 必要労働モデル、世帯、basket、制度ルール、結果SchemaとT01–T24の合成テストを追加。全記録は設計案/unreviewed。D01–D06および既存監査留保を維持し、D07–D11を後続8D-4/8D-5向けに登録。
- ローカル検証: Ruff passed、pytest 201 passed、5 JSON Schema `check_schema` passed、Observation/Milestone/Snapshot Schema checks passed、signals dry-run passed、monthly report dry-run `changed=false`、Snapshotは/tmp隔離出力に生成・検証。`git diff --check` passed。Frontend/browserは今回UI変更がなく実行対象外。
- private review run `/home/aqua/data/abundance-observatory/historical/phase-8d3/20261207T140000Z-basic-needs-design/` に入力manifest、14のレビュー成果物、5 schema、生成script、validation/logs、SHA256SUMSを保存。SHA256SUMS全件検証成功、700/600権限、8D-2/C4/R4/8D-1R入力とlive観測hash一致。正式freezeは主張しない。
- commit `87799ee5375d4e6eb34b8909ef20feb1b6afbc2b` をpush。GitHub CI run 80、Pages deploy run 86、公開browser check run 80はいずれもsuccess。公開UI・liveデータの差分なし。8D-4は開始していない。

## 2026-12-07 — Phase 8D-1R 品質改善（未レビュー）

- PIT時刻判定を既存の保守的なprecision/timezone判定へ接続し、cutoff直前・cutoff当日・cutoff後・timezone offset・日時精度不足を検査。内容確認・最新性・採用可否は独立のまま。
- cutoff参照は順序依存の単一辞書を廃止し、候補集合・候補数・除外理由・解決状態を出力する。入力順を変えても解決結果は不変。保存済み94参照を再検査し、71件は一意候補、23件は未解決のまま。
- 数値判定は有限Decimalに限定し、取得失敗・未確認・metadata訂正・cutoff参照を数値観測から除外。unknownとnot_applicableを分離し、identity不完全時はprovenance scopeを要求。確定factは自動増加させない。
- Coverageのcount/ratio、index参照、endpoint値/Series/期間を追加検証。Freezeをpending + atomic publication/recoveryへ分割し、構造化final-validationを必須化。失敗runはAUDIT_ONLYで後続入力にしない。旧freeze record形式は引き続き読み取り可能。
- 保存済み8C-4 crosswalk 1,075行からオフライン再生成し、archive 981行、cutoff references 94行、finite numeric 651行、explicit missing 37行、metadata revisions 256行を維持。先行8D-1との差は数値行0、archive行0。WDI入力・R4/C4は再利用し、外部取得なし。
- 旧C4 309件と現行288/310件、R4旧103項目manifest/hashの由来、attempt-levelの過去通信記録、fact意味同一性は未解決の監査留保として維持。

## 2026-12-07 — Phase 8D-1 データ管理・完全性・再現性の正式化

- **状態:** 方法論と追加索引の移行パイロットを実施。全成果物unreviewed、JANA/ユーザー確認待ち。8D-2以降は未着手。
- 既存Phase 8C-4 runのSHA256SUMS全16項目とR4選択入力43件を検証。現行R4 manifestは105項目/hash `0060f63b…`、過去報告は103項目/hash `bf869725…`。旧manifest checkpointを発見できず、差異原因は未解決として保持。旧runは変更していない。
- Series、fact候補、observation revision、source/version、Evidence、取得試行、cutoff参照、review eventの論理モデルを追加文書化。旧packet/store Schemaは置換せず、sidecar indexとして追加。
- 8C-4 crosswalk 1,075行から、全元行を保持するarchive/crosswalk、cutoff参照、catalog、coverage、endpoint参照、Evidence audit registerをオフライン生成。既存candidate IDを確定factと扱わず、fact確定数は0。PIT/Retrospective/Archive/暫定Planned coverageを分離。
- WDIのmetadata revisionはmeasurement countへ加算しない設計。R4の旧hash由来、全資料のattempt-level transport telemetry、意味的fact統合は未解決として記録。
- 新設のhash/identity/coverage/endpoint/freeze helperと合成テストを追加。入力から決定的に再生成し、run外freeze registryでSHA256SUMS hashを固定する手順を整備。
- 2026-12-07時点の実装検証: Ruff passed、pytest 146 passed、signals dry-run passed、monthly report dry-run `changed=false`、Observation/Milestone/Snapshot Schema checks passed。Snapshot生成は一時出力先を指定し、公開データへ書き込んでいない。Frontend依存は未導入で、Node 18.19.1のためローカルfrontend checksは未実行。Node更新・依存導入はしていない。
- 既存5 cutoffのR4 packet/report/storeと8C-3R-3D canonical storeを再検証済み。R4旧manifest hash由来および309件旧集計との不一致は未解決のまま維持。CoverageのPIT/Archive分子を未確認状態から推定せずnullにした。
- 非公開runは`/home/aqua/data/abundance-observatory/historical/phase-8d1/<run-id>/`に新規保存し、run外freeze registryとSHA256SUMSで凍結する。GitHub CI/Pages結果はpush後に追記する。既存run/liveデータの取得前後hash比較もrun検証記録に含める。

## 2026-12-06 — Phase 8C-3R-3B 日本公的統計PIT重点取得

- **状態:** 取得・隔離検証を完了。全記録unreviewed、JANA/ユーザー確認待ち。Phase 8C-3R-3C以降は未着手。
- 正式cloneは開始時 `befaca0e22c83afdaa8e9a851b4770ea1d743bff`、`main == origin/main`、clean。既存Phase 8C-3R-3A、8C-2のhash manifestとlive `data/observations/` の前後hash一致を確認。
- 6指標×5 cutoffの30組を台帳化。新規に値・locatorを確認してPIT packetに収録した値12、既存2022記録への参照4、資料版/値等が未確認の組14。2022既存値は二重取込せず、旧observation IDを参照。CPI食料系列は5時点とも未確認。新規観測値は2010年CPI総合・失業率・労働力率、2015年実質賃金・総実労働時間・失業率・労働力率、2020年CPI総合・失業率、2025年CPI総合・実質賃金・失業率。
- CPIの2005/2015/2020基準の定義を区別（今回の実測CPIは2005/2015/2020基準から2010/2020/2025年の3値）、MHLW速報値とデフレーター、LFS季節調整完全失業率と原数値労働力率は別系列として保持。2015年CPI、2010/2020年MHLW、2020/2025年労働力率等、未確認セルは補間・ゼロ埋めせず保留。現在の汎用CPI endpointやHTMLエラーレスポンスを歴史資料として採用していない。
- Packet 5件を正式Historical CLIでvalidate/check-eligibility/dry-runし、隔離review storeへ取込。収録12観測、12 evidence、12 source/version。store検証成功。同一packet再取込は`no_change`, 0 writes。全データunreviewed。既存live仮説評価、historical旧run、公開観測値は変更なし。
- 非公開run: `/home/aqua/data/abundance-observatory/historical/phase-8c3r3b/20261206T112447Z/`。原資料・HTTP headers・packet・store・索引・manifest・validation logs・生成処理を保持。詳細はrun内の`reports/jana-review-phase-8c3r3b.md`、`phase-8c3r3b-observation-index.csv`、`phase-8c3r3b-run-summary.json`、`packet-store-validation.json`を参照。再配布条件を確認できない資料は公開Gitに含めない。
- Ruff成功、pytest 127 passed、観測JSON Schema 0/9件、WDI 9件、milestone 1件、snapshot 10件の検証成功。signals dry-runとmonthly report dry-run成功（生成差分なし）。初回uv cacheの書込み制限は`UV_CACHE_DIR=/tmp/abundance-uv-cache`で回避、lockfile変更なし。frontend/Pages変更なし。
- **判定:** WARNING。PIT値は12/30に限られ、CPI食料5時点と残りのMHLW/LFS値、各資料の再配布条件の確認が残る。次はJANAとユーザーのレビュー後に限りPhase 8C-3R-3Cを検討する。

## 2026-12-06 — Phase 8C-3R-1 方法論改善

- **状態:** 方法論・Schema・validator改善は技術完了。成果物は未レビューで、JANA/ユーザー確認待ち。8C-3R-2以降は未着手。
- 時間的適格性、資料取得状態、claim内容確認、仮説別評価採用可否を分離する任意フィールドを追加。直接性、仮説別根拠方向、採用可否を相互に独立させる。
- H1〜H7評価ルーブリック、H1/H2対称基準、技術的先行シグナルと9つの独立した波及観点の扱いを文書化。
- 旧Schemaデータの読み取りを維持し、欠落フィールドを確認済み/usableと推定しない。新方法論版のみsemantic checksを適用。
- 対象は既存5時点runの非公開・未レビュー再評価。live data、collector、workflow、dashboardは変更しない。
- 仮説再評価は、2010/2015/2020/2025年のH1–H7を全て`insufficient_evidence`維持。2022年はH1の限定されたCopilot課題研究を根拠に`early_signal`、H2–H7は`insufficient_evidence`維持。2022 revision 2のH3 `mixed`は、異なるシステム境界の資料を合わせていたため`insufficient_evidence`へ再評価。これは方法論上の判定で、歴史的状況の変化ではない。
- 5時点・35仮説評価を新しい隔離runへ追記。採用可能根拠は2022 H1の1リンクのみ。旧revisionと本番historical/liveデータは変更なし。run `20261206T093505Z-assessment`を`/home/aqua/data/abundance-observatory/historical/phase-8c3r1/`に保存し、packet/store/report・冪等性・SHA-256を再検証。未レビューを維持。
- 検証: Ruff成功、pytest 127件成功、既存観測/Milestone/snapshot schema、signals dry-run、monthly report dry-run、snapshotを`/tmp`出力で確認。live観測SHA-256一致、`git diff --check`成功。frontend依存は存在せず、Node 18のためfrontend checksは未実行。UI変更なし。
- 次の作業は8C-3R-2以降の個別承認後に限る。

# 2026-12-07 — Phase 8D-2観測体系・指標・評価方法の正式化

## 範囲

- 8D-2のみ。新規外部データ取得、39時点の観測生成、仮説評価変更、ATI、必要労働時間の実測は行わない。
- 開始HEAD/origin/mainは`78d4d08478703a719468073613e41febc1749678`、clean。
- 先行8D-1R runの67 manifest entriesとSHA256SUMS自身のhashを検証し、外部freeze recordとの状態を確認。C4/R4/既存live観測値は入力として変更しない。

## 設計

- 3層L1技術変化、L2経済・社会への普及、L3生活への恩恵を、順序や因果を含まない並列viewとして文書化。
- 既存10 domain ID、9 observation aspects、4 observation mode、H1–H7、6 assessment statesを維持。
- Core/Driver/Contextをleading/outcome/contextualと独立させ、指標linkの関係を実Evidenceの方向・採用可否から分離。
- 既存候補カタログ60行（live ID 26、新候補34）を読み取り、4つの必要労働時間候補を追加した64候補案を生成するオフラインbuilderを追加。19 long-term groups、12 technology groups、39 cutoff scheduleを個別に管理し、暫定95/60/30を正式母集団と扱わない。
- 承認済み日本単身40歳賃貸の初期モデル条件を記録。生活費basket、税/給付推定、価格、必要時間は未確定・未算出。
- D01–D06および既存R4/C4、attempt telemetry、CPI版差、semantic fact identityの留保をregisterする。

## 成果・検証

- 追加方法論文書、framework vocabulary/schema、オフラインcatalog/plan generator、合成テストを追加。
- 生成結果は64候補（既存live ID 26、新候補34、必要労働時間候補4を含む）、lineage 64行、H1–H7 mapping 448行、系列・地域・modeの暫定計画144単位、既存日本統計pilot 30セル、cutoff schedule 39行。計画単位種別は別々に集計し、coverageの進展指標化はしない。
- 生成器はC4/R4/8D-1Rの入力run SHA256SUMSを検証し、8D-1Rの67項目とfreeze recordを照合する。2つの独立出力先へのオフライン再生成で、14ファイルの内容SHA-256が一致。
- 検証: Ruff成功、pytest 170件成功、framework JSON Schemaとindicator catalog validator成功、signals dry-run、monthly report dry-run、Observation/Milestone/Snapshot Schema検証成功。Snapshotは`/tmp`に出力し、既存snapshot 10件も検証。`git diff --check`成功。frontend依存がなくNode 18環境のためローカルfrontend lint/typecheck/test/buildは未実行。commit `3e424337ea6d4b5bb8cacb4e889e3435801742c9`のGitHub CI、Pages deploy、browser checkはすべて成功。
- 全定義・計画・出力はunreviewed。live values, collectors, workflows, UI, assessmentsは変更しない。
- 残課題: D01/D02はbulk 39-period acquisition/finalization前に解決必須。D03–D06と歴史的監査留保は引継ぎ。

## 2026-12-06 — Maintenance 01完了・Phase 8C-1再取得パイロット

### 作業環境とネットワーク

- 正式cloneは`/home/aqua/work/abundance-observatory`。HEADと`origin/main`は`aca64c127c16eff79d760422a358ce72fc8d390d`で一致、origin URLは`https://github.com/aqua2848/abundance-observatory.git`、作業ツリーは検証開始時clean。旧パス`abundance-observatory-main`は不在。
- 旧cloneは`~/backups/abundance-observatory-legacy-20261206/abundance-observatory`に保全。HEAD `41be1d949ad80db978ae76ec4df3ff35263f93af`、tracked変更23、untracked 18、mainのみ、stashなし、origin/mainより53 commit behind。旧cloneには変更を加えていない。
- 通常sandboxでPyPI/GitHub/World BankのDNSが解決し、PyPI/GitHubはHTTPS HTTP 200。World Bank APIもHTTP 200・正しいJSON envelopeを返す要求を確認。ただし最新行は2025年でvalue=null。ネットワーク設定変更なし。Gini APIはTLS後read timeout、別要求はHTTP 502 Cloudflare interstitialとなり、API障害とsandbox DNS問題は区別して記録。

### Python環境・回帰確認

- Python 3.12.3、uv 0.13.7。`uv sync`の初回は既定cacheがread-onlyで失敗したため、`UV_CACHE_DIR=/tmp/abundance-uv-cache uv sync --locked --extra dev`で既存`uv.lock`から環境を再構築。lockfile hash不変。旧cloneの`.venv`は流用せず、Node.jsや認証設定は変更していない。
- Ruff成功、pytest 118 passed。signals dry-run、2026-12 monthly report dry-run、mvp/WDI observation schema、existing CLI、milestone schema、snapshot generation/check、Historical `validate-packet`/`check-eligibility`/`import-packet --dry-run`が成功。snapshotは既存記録を検出して追加なし。
- `data/observations/`の9ファイルは検証前後のSHA-256が一致。realtime observation、snapshot、collector、定期workflowは変更していない。

### Phase 8C-1実資料の新規取得run

- 前回`/tmp/abundance-historical-8c1/`の実資料・packet・storeは後続セッションから所在確認できず、完全復元できなかった。今回の成果は新しい取得runであり、前回packet/storeの復元ではない。
- 今回取得したCPI Nov/Dec PDF、MHLW Oct速報・年報PDF、METR YAMLのうち、複数のファイルhashは前回記録と一致。CPI 2025基準長期seriesをe-Statから再取得し、2022-11 92.8、2022-12 93.0（2025=100）を確認。これは後年改訂seriesとして分離。
- CPI/MHLW PDFはfresh text extractionできず、byte-identicalなファイルに限り前回の抽出値を再利用した。独立した再抽出・内容レビューとは報告しない。MHLW速報・CPIは未レビュー。
- METR TH1.0 YAMLから2022年以前公開3モデルのp50/p80値を後年評価として隔離。評価日時不明、PIT不適格。World Bank Gini値は取得できず、IRENA 45.7 MB PDFはサイズ上限により本文未取得。
- Packet `phase8c1-rerun-20261206t061228z`: source 6 / source version 6 / evidence 9 / quantitative observation 15 / milestone 0。Validatorはeligible 9 / ineligible 15 / uncertain 0。すべてunreviewed。明示した非公開storeに初回import 1、validate-store成功、再取込`no_change`, writes 0。追加の再取込前後store hashも一致。
- 原資料・HTTP headers・generator scripts・packet・store・validation logs・manifestを`~/data/abundance-observatory/historical/phase-8c1/20261206T061228Z/`へ保管。ディレクトリ700、ファイル600、`SHA256SUMS`全件検証済み。公開Gitへの原資料・packet・storeの追加なし。

### 運用・承認ゲート

- 正式clone運用パスへ`docs/operator-guide.md`を更新し、AGENTS.mdへ一時成果物の永続化・公開可否分離・hash確認ルールを追加。
- 更新した調査・検証文書は初回runと再実行runを別々に記録。Phase 8C-1再実行のhash一致は原資料単位に限り、packet/storeの同一性を主張しない。
- Phase 8C-2には着手していない。H1〜H7、ATI、承認済みマイルストーン、公開データに変更なし。
- GitHub push/CI/Pages確認は文書変更commit後に実施する。

## 2026-12-06 — Phase 8C-1 Historical backfill実資料パイロット

### 範囲

- 8C-1のみ実施。観測基準日は2022-12-31、定性調査範囲は2022-01-01〜2022-12-31。8C-2の完全レポート、残り時点、Historical UI、本番historical store登録は行っていない。
- 開始時の正式cloneは`main == origin/main == 34e41b2f53852eaccedf3ca95016183cdc2cadeb`、clean。旧共有checkoutは変更なし。

### 実取得・判定

- sandbox内DNSは失敗。承認された拡張実行ではstat.go.jp/e-stat.go.jp、mhlw.go.jp、METRから取得でき、IRENAの公式Web報告内容を確認。WSL全体のDNS障害とは判定していない。World Bank APIはTLS後HTTP 502 challenge HTMLを返し、JSON取得失敗。
- 当時版候補: CPI 2022-11（2022-12-23公表）、MHLW 2022-10速報（2022-12-06公表）、IRENA 2021費用報告（2022年7月）。cutoff後: CPI 2022-12（2023-01-20公表）、MHLW 2022 annual confirmed（2023-02-24公表）。現在の2025基準CPI接続系列は2026-11-20版、後年改訂モード。METR TH1.0は2022年公開モデルに関する後年評価だが評価日なし・再利用条件不明のためPIT外。
- CPI当時版は総合103.9、前年比+3.8%、生鮮食品除く103.8/+3.7%、生鮮食品・エネルギー除く102.0/+2.8%（2020=100）。2025基準の現在接続値は2022-11 92.8、2022-12 93.0（2025=100）。基準差による数値水準を改訂や価格変化として比較しない。
- MHLW 2022-10速報: 実質賃金前年比-2.6%、総実労働137.2h、所定内126.8h、所定外10.4h。5人以上事業所・全産業・就業形態計。速報は確報と別vintage。
- IRENA公式集計はglobal utility-scale solar PV weighted-average LCOE 0.048 real 2021 USD/kWhを報告。45.7MB PDFはサイズ上限でダウンロードせず、公式Web内容を確認。ページlocatorと再利用条件は人手で再確認が必要。

### Packet・隔離取込

- 正式Schema packet: sources 7 / versions 7 / evidence 13 / quantitative observations 12。validator判定はeligible 16 / ineligible 9 / uncertain 0（evidenceとquantitative observation合計）。対象claimと観測はすべて未レビュー、正式milestone 0。
- `validate-packet`, `check-eligibility`, `import-packet --dry-run`, 明示された`/tmp/abundance-historical-8c1/store`へのimport、`validate-store`が成功。同一packet再取込は`no_change`, writes 0。store再取込前後byte比較一致。
- `data/observations/`全ファイルのSHA-256を前後比較し一致。本番historical namespace・定期workflow・公開データは変更なし。実資料packetとstoreはtmpのみでGit登録しない。
- JANA用の完成版promptとJSONサンプルを作成。fixtureは`tests/fixtures/historical/jana-minimum-synthetic.json`でvalidator成功、合成であることを明記。

### 残課題・次フェーズゲート

- 公式資料の日付・内容・利用条件の人間レビューを完了していない。特にIRENA PDFのlocator、METR assetの再配布、MHLW/CPIの個別ファイル条件、WDI API取得を継続確認。
- validatorは日時・参照整合を判定するが、claimの真実性や独立検証を保証しない。
- 8C-1技術的な取得・変換・検証・隔離取込は完了。2022年末の完全な観測レポートを作成するPhase 8C-2は、別途ユーザー承認待ち。H1〜H7、ATI、既存観測値は変更なし。

### 成果物・検証

- 新規: `docs/historical-pilot-acquisition-results.md`, `docs/historical-pilot-validation-results.md`, `docs/historical-jana-handoff.md`, `tests/fixtures/historical/jana-minimum-synthetic.json`。
- 更新: `docs/historical-backfill-plan.md`, `docs/prompts/historical-evidence-research.md`, `docs/progress.md`。
- READMEのPython検証: `uv sync --extra dev`成功、Ruff成功（cacheを/tmpへ指定）、pytest 118件成功、signals dry-run・monthly report dry-run・観測JSON Schema・CLI・milestone schema・隔離snapshot・snapshot schema検証は成功。既存snapshotは変更なし。
- 合成JANA fixtureの正式packet validatorも成功。隔離実資料storeのvalidate-store成功。
- Frontendローカル確認は未完了。正式cloneに`frontend/node_modules`がなく、Node 24は利用可能だがeslint/tsc/vitestが導入されていない。`npm install`等の環境変更は行っていない。GitHub CIで確認する。
- `git diff --check`成功。commit `ace6907c075f204307e92577f1292e41c680174d` を作成し`main`へpush。
- GitHub Actions: CI run [47613173527](https://github.com/aqua2848/abundance-observatory/actions/runs/47613173527)、Pages deploy run [47613173545](https://github.com/aqua2848/abundance-observatory/actions/runs/47613173545)、Public site browser check run [47613221984](https://github.com/aqua2848/abundance-observatory/actions/runs/47613221984) がすべてsuccess。CIでfrontend lint/typecheck/test/buildとPython全suiteが成功。Playwright E2E成功、Artifact `public-site-browser-screenshots`（14,494,384 bytes、未期限切れ）を確認。
- 公開URL `https://aqua2848.github.io/abundance-observatory/` と生成JS/CSS、`data/observations/world_bank.json`、`data/reports/2026-12.json` はHTTP 200。Pagesの再デプロイを確認。
- ローカルNode品質コマンドは依存未導入により未実行。CIで同等項目が成功したため、環境変更はしていない。

## 2026-11-30 — Phase 0: 設計・実装計画

### 完了

- 仕様書v1.0.0を確認し、3軸モデル、欠損データ方針、ロードマップ、10領域、マイルストーン、段階的な実装方針を計画に反映。
- プロジェクトを独立したワークスペースに用意し、他のプロジェクトと成果物を分離した。
- World Bank、OECD、e-Stat、FRED、ClinicalTrials.gov、Crossref、METRについて公式資料を調査し、認証・提供条件・適用範囲・制約を記録。
- 指標候補の取得可能性、データモデル、構成案、後続フェーズ、主要リスクを`implementation-plan.md`に記録。
- データ再配布、地域定義、カバレッジ、基本生活費の世帯条件など、実装前に確認が必要な事項を列挙。

### 判断・制約

- APIに対するライブリクエスト、実データ採用、APIキー発行、コード実装、GitHub操作は未実施。
- 数値やサンプル観測を実データとして追加しない。
- ATI/軸スコアの基準値とカバレッジが未定義のため、MVP上は算出不可を基本とする暫定方針を記録。
- Phase 1は2026-11-30に開発者から承認を受領。

## 2026-11-30 — Phase 1: MVP

### 実装済み

- React/TypeScript/Vite/Rechartsの静的フロントエンド。日本語、10領域、3軸、地域切替、ライト/ダークテーマ、モバイルナビを実装。
- ダッシュボード、領域一覧と詳細パネル、Stage 0〜5の判定不能ロードマップ、方法論・データソース表示を実装。
- 最終データ更新、ATI/軸スコア、前月比等の算出不可状態を表示し、ギャップ・基本生活労働時間・カバレッジを未算出として明示。マイルストーンもレビュー済み登録がない空状態を表示。
- チャートはDEMOの概念値と明示し、ATIと軸スコアはデータ未収集のため算出不可と表示。
- Pydantic観測モデル、欠損/DEMO検証、スコア計算補助、JSON Schema、指標・情報源・採点・Stage設定の初期ファイルを追加。
- Frontend/PythonのCIとGitHub Pages向けworkflow、README、方法論、データソース、運用文書を追加。
- ページの外部フォント取得を避け、OS標準フォントで表示。
- `AGENTS.md`に継続開発時のデータ保全、Phase境界、秘密情報、進捗記録ルールを追加。
- Vite/Nodeの公式サポート情報を再確認し、Node 18/20前提の初期案からNode 24 LTS + Vite 8 + React 19系へ更新。

### 検証

- npm registryが`EAI_AGAIN`で解決できず、npm依存導入と`package-lock.json`作成は未完了。uvオフラインlockもPydantic/jsonschema未キャッシュで作成できていない。
- Python標準の構文コンパイルとスコア関数の依存不要な動作チェック、全JSONのパース、Git whitespace検査は通過。
- pytest/Ruff、TypeScript型チェック、フロントテスト、Vite buildは依存パッケージ未導入のため未実行。
- ローカルNode.jsは18.19.1で、採用したVite 8のNode要件を満たさない。Vite公式要件は20.19+または22.12+であり、CIはNode 24を使う設定。
- 追加調査でVS Code Server付属Node.js 24.22.1を発見し、作業用にこの実行ファイルをPATH先頭に置いてバージョン確認。`.nvmrc`に24を記録した。システム既定の`/usr/bin/node`は18のまま。
- Node 24.22.1 + npm 9.2.0で`npm install`を再試行したが、`registry.npmjs.org`のDNS解決が`EAI_AGAIN`で失敗。依存パッケージ未導入のため、型チェック/テスト/ビルドには進めていない。
- Pythonファイル構文、スコア計算の依存不要なケース、JSON構文、空白検査は再実行して通過。
- GitHub Pagesへの公開、GitHubリポジトリ作成、pushは未実施。

### 2026-11-30 追記: Node依存導入とフロントエンド検証

- 通常のWSLターミナルでNode 24.22.1 / npm 9.2.0を使って`npm install`が完了（271 packages追加、監査で脆弱性0件）。npm非推奨警告は表示されたが、インストールは成功。
- `src/vite-env.d.ts`を追加し、TypeScript 6でCSS副作用importが解決できるようViteの型を参照。
- Vitestの各テスト後にDOM cleanupが実行されない問題を修正し、画面要素の重複に依存しない選択へ修正。
- Node 24.22.1で型チェック、ESLint、Vitest（9件）、Vite本番ビルドがすべて成功。
- ビルドはJSバンドル約674 kBでサイズ警告あり。初期MVPの動作を妨げないが、将来はコード分割を検討。

### 2026-11-30 追記: Codexネットワーク許可後のPython環境・全体検証

- Python package indexへのDNS解決とHTTPS接続が回復し、依存導入・検証を完了。
- `uv lock`で`uv.lock`を作成し、`uv sync --extra dev`でPydantic、jsonschema、pytest、Ruffを含む16パッケージを`.venv`へ導入。
- Python検証でLintの行長違反、pytestのリポジトリimport path不足、空配列のMVPデータをJSON Schemaが許容しない不整合を発見して修正。
- Python: Ruff通過、pytest 12件通過、CLIとJSON Schemaで観測0件のMVPデータ検証通過。
- Frontend再検証: 型チェック、ESLint、Vitest 9件、本番ビルドすべて通過。約674 kBのJSバンドル警告は継続。
- GitHub Actions自体の実行とPages公開は、リモートリポジトリ未作成・未pushのため未確認。

### 残課題

- 方法論の最低カバレッジ、正規化基準、指標の重み、再配布条件を未設定。
- 実データ/API取得、マイルストーン、将来シナリオ、地域定義の精緻化はPhase 2以降。
- ライセンス、実際のGitHub Pages owner/base URL、公開時の必須クレジットを確定する必要がある。

## 2026-12-04 — Phase 2: World Bank WDI実データ

### 実装済み

- Phase 1の完了と承認記録に合わせて`docs/implementation-plan.md`の状態を修正し、Phase 2の範囲と完了記録を追記。
- World Development Indicatorsから、電力アクセス、基本的な衛生サービス、出生時平均余命の3系列を選定。WLD/JPN/USAの地域集計に限定し、データ辞書に定義、単位、対象地域、元提供者、更新頻度、鮮度上限未設定、正規化根拠未設定、重み未設定、ライセンス・帰属を記録。
- World Bank Data CatalogのWDIレコードにCC BY 4.0、年次、公開データの表示があることを確認。WDI元提供者の帰属を観測ごとに保持し、別個の制限が明示された系列は収録を止める運用条件を追加。
- `pipeline.collectors.world_bank`を追加。指標メタデータと値の全取得・型検証が成功してからアトミックに保存し、同一値の重複を避け、値の訂正は旧レコードを保ったrevisionとして追記。欠損値は0へ変換せず、取得失敗ではファイルを変更しない。
- WDI APIから最新非欠損値を取得。9レコードすべて観測年2024、APIの`lastupdated`は2026-11-11。取得日時、出典、元提供者、WDIライセンス、検証区分を保存。
- ダッシュボードに地域別の3指標、観測年、WDI更新日、元提供者、出典ページと利用条件を表示。WDI観測値はDEMO指数チャートから分離し、スコアへ接続していない。データJSONと台帳はビルド時に公開用ディレクトリへコピーし、生成コピーはGit管理対象外。
- README、データソース台帳、運用手順、CIの観測検証を更新。

### 検証

- `uv sync --extra dev`: 成功。
- `uv run ruff check pipeline tests`: 成功。
- `uv run pytest`: 15件成功。revision追記、同値重複抑止、欠損時の値保持、取得失敗時のファイル保持を含む。
- MVP空データとWDI観測JSONの両方でPydantic CLIおよびJSON Schema検証が成功。WDIは9件を検証。
- Frontend ESLint、TypeScript型チェック: 成功。
- Vitest: Node 24.22.3で10件成功。既定Node 18.19.1の`npm test -- --run`はVitest/Rolldownが必要とする`node:util.styleText`を読み込めず失敗したため、Node 24を直接指定して同一テストCLIを実行。
- Vite 8.4.0本番ビルド: Node 24.22.3で成功し、WDI JSONと指標台帳が`dist/data/`に含まれることを確認。約678 kBのJSバンドルサイズ警告は継続。
- 初回テストで変更したDrawer文言に古い期待値が残って失敗したため期待値を更新し、再実行して10件成功。

### 制約・次の作業

- 今回は3系列・World/Japan/USのみ。Europe/Chinaを含む他地域の値は未収録で、UIでも代替値を表示しない。
- WDI年次データの鮮度上限、指標の正規化基準・目標・重み、最低カバレッジは未設定。ATIと各軸スコアは引き続き算出不可。
- 元提供者が公表する個別条件にWDIのデータセット条件より厳しい制限が見つかった場合は、該当値の配布を止めて保留状態と出典を記録する。
- Phase 3では方法論の根拠が未確定な指標をスコアに有効化せず、承認されたPhase 3作業で指数枠組みと更新機能を実装した。

## 2026-12-04 — Phase 3: 指数・鮮度・月次更新

### 実装済み

- 等重み、完全カバレッジ（100%）、年次観測の3年鮮度上限（暫定）、線形min-max正規化、3軸の幾何平均ATIを構成として記録。鮮度上限は統計提供元の基準ではなく、運用上の暫定値と明記。
- 現在のWDI 3系列はSDGターゲットとの定義差、または移行指標としての目標値根拠不足があるため、すべて`score_eligible=false`を維持。数値の軸スコア・ATIは公開しない。
- 採点関数に鮮度・メタデータ・正規化根拠の検査を実装。採点対象がない場合のカバレッジはnullとし、欠損をゼロに扱わない。
- 地域別の月次算出状態を追記型snapshotに保存。設定ハッシュ、入力ID、軸ごとの算出不可理由、鮮度、処理バージョンを記録し、同一計算は重複追加しない。既存の旧形式snapshotも書き換えず検証可能にした。
- 週次/手動WDI更新Actionsを追加。権限は収集jobのcontents:writeに限定し、デフォルトブランチ以外では実行せず、取得・検証後にデータ差分のみcommit/pushする。
- 方法論、運用手順、指標台帳、実装計画、README、CI、UIのカバレッジ表現を更新。

### 検証

- Python Ruff通過、pytest 20件通過、MVP観測0件/WDI観測9件のCLI・Schema検証通過、snapshot 2件のSchema検証通過。
- Frontend ESLint、TypeScript型チェック、Vitest 10件、本番ビルド通過。Node 24.22.3で実行。Viteの約678 kB JSバンドル警告は継続。
- 最初のuv実行はCodex sandbox内でユーザーキャッシュへの一時ファイル作成が拒否されたため、承認された拡張実行で同じ検査を再実行して通過。
- GitHub Actions実行はGitHub remote未設定のため未確認。Push先のremoteも未指定で、リポジトリ作成・pushは保留。

### 未解決事項

- 実測指標を3軸すべてに配置できるだけの根拠付き系列が不足しており、スコアは算出不可。採点対象を有効化する際は指標定義・単位・地域・出典・正規化根拠・重み・更新頻度・鮮度・再利用条件を揃える。
- GitHub remoteがなく、既存の`aqua2848/abundance-observatory`も見つかっていない。Push先またはリポジトリ作成先/公開範囲の回答待ち。

## 2026-12-04 — Phase 4: 定性マイルストーン（実施中）

### 実装済み

- `schemas/milestone.schema.json`と`pipeline.milestone_check`を追加し、必須メタデータ、URL/date形式、ID重複、訂正・撤回の参照先を検証する。
- `data/milestones/records.json`に国連総会決議A/RES/70/1の採択を1件記録。国連デジタルライブラリの一次資料で2015-09-25の採択を確認し、source_typeとverification_statusを分離。採択が実施・効果を意味しない説明を記載。
- 人手レビューを実施していないため初期レコードは`pending_review`。Stage 4は文脈的関連として記録し、到達判定には使わない。
- UIにマイルストーン画面を追加し、地域は共通セレクタ、方向と領域で絞り込み。レビュー状態、出典、成熟度、Stage関連、訂正/撤回関係を表示。レビュー待ちをレビュー済み表示に混ぜない。
- CI、README、運用手順、データソース台帳を更新。UIテストを追加。

### 検証

- Ruff通過、pytest 20件通過、マイルストーン1件・WDI観測9件・月次snapshot 2件のSchema/CLI検証通過。
- Frontend ESLint、TypeScript型チェック、Vitest 11件、本番ビルド通過（Node 24.22.3）。JS bundle約682 kBの警告は継続。
- `git diff --check`通過。

### 未完了

- Phase 4の完了条件にある人手レビュー済みレコードはまだない。採択記録を編集者がレビューし、記録を承認するまではPhase 4を実施中とする。
- Phase 5には着手していない。

## 2026-12-04 — Public初回公開・GitHub Pages

### 公開前確認と公開結果

- GitHub CLI認証は個人アカウント`aqua2848`（User）。`aqua2848/abundance-observatory`は存在しなかったため、承認条件どおりPublicで新規作成。Default branchは`main`。
- `.gitignore`に`.env`・秘密鍵形式・依存物・ビルド生成物の除外を確認/追加。秘密鍵/API tokenらしい値のパターンスキャンは該当なし。個人メールはコミットに使わず、GitHub noreplyを使用。
- WDIはData Catalog上でCC BY 4.0とWorld Bank追加条件を表示。属性・元提供者を各値に保持し、個別権利表示が異なる値は配布停止する既存ルールを維持。コード/リポジトリのライセンスは未選定のため注意書きを維持。
- リポジトリ: `https://github.com/aqua2848/abundance-observatory`。Pages build_type=workflow、HTTPS有効。公開URL: `https://aqua2848.github.io/abundance-observatory/`。
- 初回コミット`d896b1bbb862337762e9bb1615a1186cf0bced1b`と公開後確認用のfollow-up commit`7d5c8a067301f7e7a448ecb8f3d703556059e69f`をpush。両コミット起点のCIとPages build/deployは成功。
- 手動Deploy workflowもworkflow_dispatchから成功（run `47337427101`）。公開ページ再確認でHTMLとroot再読込はHTTP 200。

### 動作・運用確認

- 公開URL、JS 682,440 bytes、CSS 43,167 bytes、WDI JSON 15,253 bytes、指標JSON 5,963 bytes、マイルストーンJSON 1,143 bytesはすべてHTTP 200。
- サイトは単一ページ内の状態遷移で、直リンク用の別パスを持たない。トップページの再読込はHTTP 200。JSチャンクはminify後500 kB警告閾値を超えるが、gzipは約201 kB。サイト取得と初回deployは成功。
- headless Chromiumによる1440px/390pxの画面確認を試みたが、環境に`libnspr4`がなくブラウザーを起動できなかった。CSSのモバイルブレークポイントとVitestは確認済みだが、実際の画面幅確認は未実施。
- `npm audit --omit=dev`: 脆弱性0件。Pagesは静的ホスティング、WDIは公開API。専用Secrets、有料API、契約は不要。
- 更新workflowは月曜07:20 UTC（16:20 JST）、workflow_dispatch。`GITHUB_TOKEN`の通常pushが他workflowを起動しない制約には、データ差分push後のworkflow_dispatchで対応。`contents:write`/`actions:write`は収集jobのみ。
- WDI手動更新は2回とも一部指標APIのread timeoutで失敗（世界銀行APIの異なる指標URL）。ローカルcurlでは対象URLがHTTP 200。収集器は各リクエストを3回まで試行し、失敗時に既存履歴を変更しない。2回ともremote mainは初回コミットのままで、既存データは保護された。snapshot/差分push/dispatch連鎖の実Action確認は未達。
- GitHub Actions上のCIは成功。Node 20 runtime非推奨の警告がActions runnerログにある（既存actions major tagがNode 20対象で、runnerがNode 24へ強制切替）。実行は成功。
- 公開後の欠損UIを回帰確認するVitestを追加し、EUの未収録3系列が0ではなく未収録表示となることを検査。

### 未解決

- フロントエンドbundle分割、Chromium実画面でのPC/スマートフォン幅確認。
- GitHub-hosted runnerからWorld Bank APIへの通信が不安定で、定期更新の成功を実runで確認できていない。失敗時の保全動作は確認済み。
- Phase 4のマイルストーン編集レビューは引き続き`pending_review`。Phase 4の完了条件を変更せず、Phase 5には着手しない。

## 2026-12-04 — Phase 4.5: 運用安定化・観測指標拡充準備（実施中）

### 調査・変更

- World Bank workflowの過去2回の手動runを確認。異なるWDI indicator value URLでPython `urlopen`のread timeoutが起き、ローカルcurlは200だった。各試行30秒×最大3回、指標3系列につきmetadata+valueの計6回を逐次実行。並列fan-outはない。失敗時はcollectorのアトミック保存前で止まり、既存JSONを保護した。DNS/TCP/TLS/HTTPやAPI障害を実測で識別できるログが当時なく、API側障害・runner経路・IPv4/IPv6のどれが原因かは確定していない。
- 次のrun向けにWDI collectorの論理要求数/逐次性、取得時間、応答bytes/status/final URL、失敗phase/試行時間を出力し、待ち時間を指数バックオフ+小ジッターとした。30秒timeoutは証拠なしに伸ばしていない。workflowにDNS、IPv4/IPv6別curl、HTTP/TLS各区間時間、HTTP status、redirect数、応答量、HEAD確認を追加した。
- データは年次観測・月次snapshotであるため週次から毎月1日07:20 UTC（16:20 JST）へ定期頻度を変更。失敗時にデータを更新せず、成功した差分だけcommit/pushし、`GITHUB_TOKEN`制約を避けるworkflow_dispatchでPages deployを起動する既存設計を維持。
- Playwright browser test workflowを追加。公開deploy成功後または手動実行で1440/768/390pxを確認し、画面遷移、reload、overflow、DEMO/実測の識別、未収録表示、theme、console/network errors、ロード時間、chart数を検査してscreenshotsを7日間のActions Artifactへ保存する。ソースコードに画面キャプチャを追加しない。
- `docs/indicator-research.md`に優先14候補の定義、関係、一次資料、形式、更新、遅延、履歴、認証/費用/規約、再配布、自動取得制約、品質、ATI適性、難易度、METR評価版比較可能性を記録。METRのtime horizonは連続稼働時間と誤認しないこと、TH1/TH1.1/TH2は版別保持が必要。無料運用原則に従い、IFR有料製品や有料LLM/APIは契約しない。
- 同文書にマイルストーン収集設計案を追加。公式ソース/RSS/API候補からの取り込み、規則分類、重複・一次ソース特定、Issue/PRレビュー、承認PRのみ公開、進展/停滞/失敗/撤回/有害影響、履歴保全を設計した。実装は未承認のため行わない。
- Node 20警告は現行CIの`actions/checkout@v4`、`actions/setup-node@v4`、`actions/setup-python@v5`等のNode 20 targetに由来。GitHub公式告知では2026-09-23にNode 20 runner supportが撤去済みで、現在はNode 24へ強制される。すぐ壊れる警告ではないが、workflow action更新が必要。コードライセンス比較はMIT（寛容・特許付与なし）、Apache-2.0（特許許諾/明示）、GPLv3（派生配布に同一ライセンス要求）を次タスクとして整理する。今回は選定しない。

### 別タスク候補（未変更）

- MIT: 条件が比較的簡潔なpermissive license。明示的な特許許諾条項はない。
- Apache-2.0: permissive。明示的特許ライセンスと侵害訴訟時の特許許諾終了条項、NOTICE等の要件がある。推奨案はApache-2.0（第三者コントリビューションと特許関連条件を明文化できるため）だが、リポジトリコードへの適用は未承認で未確定。
- GPL-3.0: 派生物を配布する際にソース提供/同一ライセンス等のcopyleft条件を求める。共有を促進する一方、再利用側の条件が厳しい。
- GitHub Actions allowlistはGitHub設定上`allowed_actions=all`を確認済み。workflowでは主要ActionsをSHA pinしているが、許可元制限自体は別の設定変更タスクとして残す。

### マイルストーン/Phase境界

- 既存の国連採択マイルストーンは`pending_review`を維持。Phase 4の完了条件を変更しない。Phase 5には着手しない。
- JavaScript約682 kB警告はRechartsを含む初期バンドルがVite既定500 kB閾値超過。gzip約201 kB。初回公開は動作しており、最適化は別タスク。

### 未完了の検証

- Codex環境のDNSも現在npm registry/API.github.comで`EAI_AGAIN`。npm installの通常sandbox実行は失敗し、承認済み拡張実行でPlaywrightのlock更新は成功。ローカルChromiumは以前の確認で`libnspr4.so`不足により起動不可。
- GitHub-hosted runnerで2026-12-04に診断付き手動run `47341491727` 成功。DNSはA/AAAA両方を返した。IPv4 API GETはHTTP 200、redirect 0、DNS 0.0004s、connect 0.007s、TLS 0.017s、first byte/total 0.167s、968 bytes。IPv6はrunnerから443へ即時接続不可。HEADは200とJSON content-type。Python collectorの6 GETすべて200、redirectなし、0.08〜0.35s、各レスポンス44KB未満、WDI API `lastupdated`の変化なし。snapshotは同一hashのため既存2026-12 snapshotがそのまま、Git diffなしでcommit/push/deploy dispatchなし。以上から現在のrunner DNS/IPv4/TLS/HTTP/ペイロード/逐次リクエストに問題は観測されず、API制限や恒常的な過負荷も確認されない。過去read timeoutの起点はログがなく断定できない。IPv6はrunner経路上で不通だがIPv4で6/6成功し、過去エラーがread timeoutなので今回の診断だけでは因果関係を証明できない。今回の変更は有界指数バックオフ+ジッターと月次ポーリングで、timeoutを拡大していない。
- GitHub-hosted browser run `47341549919` は、テストの`page.goto('/')`がPages project base pathを外れてドメインrootのGitHub Pages 404を開くため失敗した。失敗ArtifactでDOMが404と確認でき、同時刻の実際のproject URLはHTTP 200。テストを`page.goto('./')`へ修正し、再push後に各幅を再検証する。
- commit `de4d8ed1ba0f8ec486a329b19cc31c347544ea4f` はpush済み。CI run `47341443133`成功、Pages deploy run `47341443027`成功、WDI runは上記成功、browser runのみlocator/base path修正後の再実行待ち。
- ローカルChromiumテストはbrowser executable未導入で起動できないため、PlaywrightをActions runnerで実行している。成果物はArtifact（保持7日）に保存。
- `page.goto('./')`修正後のbrowser run `47342251851`では1440px/390pxが成功。初回表示は1.28s/1.23s、chart 1、横幅overflowなし（document width=viewport width）、console/network errorなし。768pxはCSSのモバイルナビbreakpoint 680pxに対し、テストが800px以下でmobile menuを期待していたため失敗。768pxはtablet用に常時表示のsidebarを使うので、テスト条件を実際の680px breakpointに合わせて再実行する。
- 最終版browser run `47342874112`成功（1440/768/390px各1件）。初期表示完了まで1,236ms/957ms/876ms、chart各1、document widthはviewportと一致、console error/failed network requestは0。5画面を遷移し各幅でscreenshotを保存。EUの未収録表示、DEMOとOBSERVED表示、light/dark切替、reload後の初期画面を検査。15 PNG（3幅×5画面、合計約3.6MB）をActions Artifact `public-site-browser-screenshots`、artifact ID `15847001146`に7日間保存。ダウンロードした各幅のdashboardを視認し、幅に沿ったレイアウトと欠損/DEMO/実測表示を確認。
- Actions上の最終CI run `47342744063`成功、Pages deploy `47342744035`成功。公開HTML、WDI JSON、指標JSON、milestone JSONをdeploy後にGETしすべてHTTP 200（サイズ668/15,253/5,963/1,143 bytes）。
- WDI手動更新runは取得、正規化（Observation model）、品質/Schema検証、snapshot検証まで成功。既存snapshot hashとAPI更新日が不変で、入力差分なし。collectorは`No WDI data or snapshot changes.`で終了しcommit/push/更新起因のdeploy dispatchをしなかった。よって更新によるcommit/push/deployを無差分のため行わなかったことを確認。Pages自体は承認されたソースコードpushで再deploy済み。

### Phase 4.5終了時点

- 定期更新のrunner通信は再現確認時点で正常。過去の一過性read timeoutを誘発した要因は未確定なので、monthly/manual runに新しい診断を保持し、障害を再観測した際に対応できる状態にした。
- 今回のGitHub updates: `de4d8ed`（Phase 4.5 implementation/research）、`76379b5`（Pages subpath修正）、`f9810a1`（tablet nav breakpoint修正）。以降の進捗結果を記録するcommitを作成する。
- Phase 4の既存milestoneは`pending_review`のまま。完了条件は変更せず、Phase 5は未着手。
- 指標調査は公式一次資料に基づく実現性評価を完了。API credentialが未発行のもの、有料製品、民間情報の個別ライセンスは実取得していない。個別fileのHTTP機械取得確認が未実施な場合は候補と明記しており、採点には接続しない。
- ATI/3軸の算出不可、coverage null。指標調査は得点の根拠ではない。

## 2026-12-04 — Phase 4.6: 本格観測開始（実施中）

### 計画・指標・収集の実装

- `docs/implementation-plan.md`へPhase 4.6を追加。Phase 4は引き続き編集レビュー待ち、既存マイルストーンも`pending_review`のまま。Phase 5は未着手。
- 指標辞書をv0.3.0へ更新し、各指標に`leading` / `outcome` / `contextual`と分類理由を追加。先行/結果分類をATIの重み付けには使用せず、全指標`score_eligible=false`。
- METRの公式TH1.0/TH1.1 YAMLを実取得済み。ファイル単位で版を分け、YAML行レベルで版を検証し、1.1ファイルに含まれる1.0履歴行を無条件で連結しない。p50/p80、CI、model alias、公開日、タスク版、scaffold、出典と取得日時を保持。評価日、個別タスク名、実行環境など非提供項目はnull。既存記録をrevision append-onlyで保持し、取得失敗時の置換禁止テストを追加。
- AI推論価格は公式料金表を確認日付きで手動台帳化。standard、cache、batch価格を別項目に記録し、適用日/model version不明はnull。実際のAPI呼び出しなし。単純token単価と品質調整済みタスク完了費用を別扱い。
- 厚労省の毎月勤労統計ページから最新月の公式XLSXを取得し、速報/確報・対象期間・公表日を抽出するcollectorを追加。2026-09確報（2026-11-25公表）の実質賃金前年同月比+2.0%、総実労働時間132.7時間、所定内123.0時間、所定外9.7時間を記録。実質賃金指数そのものは抽出できず、別の未観測null recordとし前年同月比から推定しない。過去月訂正の全件巡回は今後の課題。
- e-Stat APIはユーザー登録/app IDを要求するため今回使用せず、登録も行っていない。公開・認証不要の厚労省XLSXを優先。将来e-Statへ移行する場合のSecret候補は`ESTAT_APP_ID`だが、アカウント登録とSecret設定は別途承認事項。
- `config/milestone_sources.json`に規約/取得方法を確認できた6公式source（METR releases、Crossref、ClinicalTrials.gov、DOE RSS、arXiv、PubMed）をallowlist。記事本文を保存せず、タイトル/URL/公開日/取得日時/暫定分類/未確認事項/重複判定を候補queueへ保存。DTD/ENTITY拒否・URL host allowlist・1MB応答上限・固定語彙分類を実装。
- 1回最大10件のIssue draftをdry-runし、上限超過分は次回queueへ保持。既存Issue hash markerとの読み取りdedupeを追加。collection jobはIssue readだけ、作成jobは明示手動dispatchと既存dry-run artifactの指定が必要。Issue作成は未実行・今回作成しない。既存正式マイルストーンは変更しない。
- Dashboardに版選択・p50/p80・CI・対数軸・方法論リンクと、賃金/時間の速報確報・欠損・出典・採点外の表示、価格台帳を追加。実測値とDEMO、leading/outcome表示を分離し、値を合算しない。
- Actionsでcheckout/setup-node/setup-python/configure-pages/deploy-pages/upload-artifact群をNode 24対応版へ更新し、確認したコミットSHAでpin。月次観測更新workflowと、週次月曜17:30 JST候補dry-run workflowを新設。更新時はSchema検証後、データ差分がある場合だけcommit/deploy dispatchする。無料の公開データとActionsのみで有料依存なし。

### 初期検証結果

- `pytest`: 最終30件通過。METR version isolation/revision・通信失敗時保護、指標role、厚労省速報/確報の分離・訂正revision append/no-op冪等性、候補上限・重複、XML DTD拒否・未信頼titleの文字列処理、dry-runのGitHub副作用なしを検査。`ruff check pipeline tests`も通過。
- Python Schema: METR 224 records、厚労省5 records（4実測+1未観測）、WDI 9 recordsが通過。Milestone 1 recordとsnapshot 3件もSchema検証通過。月次snapshotはカタログ変更の新計算を2026-12履歴へ追記し、既存計算を上書きしていない。
- `ruff check`: 追加コードの初回で行長/format指摘を確認して修正中。
- Frontend lintとtypecheck通過。typecheckで厚労省`published_at`型不足を検出し修正。Vitest/buildはCodex端末のNode.js v18.19.1では依存が要求する`node:util.styleText`がなく起動失敗。README/CI対象はNode 24。GitHub Actions CI（Node 24）でlint/typecheck/unit/build/E2Eを実行する。
- Codex runnerのDNSは再び一時的に失敗し、Phase 4.6 collectorからMETRを更新するテストをローカルで完遂できなかった。既に取得済み公開データのSchema/normalizationとunit testsを行った。Actions runnerでの手動collector/E2Eはソース変更をpushしてから実行予定。
- Actions dry-run結果、browser screenshots（1440/768/390）、Pagesアクセス、CI runの結果はpush後に確認して本節へ追記する。Issue作成は行わない。

### 初回push後のActions診断・修正

- commit `bc49ccea7a162142ff3aa280f076b64206bcbf7a`をmainへpush。Pages build/deploy run `47351746101`は成功。
- CI run `47351746209`はVitestで2件失敗。テスト用fetch mockが新設したMETR/Japan labor URLに対してWDI fixtureを返していたため、`observation_id`未定義で画面が停止していた。新指標fixtureを追加してmockをURL別に分離。
- browser run `47351862118`は全3幅で欠損指標ラベルを待ち続けて失敗。`real_wage_index`の日本語表示名を追加し、同じUI状態をテストで検査する。
- milestone dry-run run `47351833401`はCLIの`os` import漏れで失敗。module importへ修正して再dispatchする。Issueは作成されていない。
- 手動観測更新 run `47351828677`は取得（METR/MHLW）・normalization・Schema/role検証・差分判定すべて成功。データ差分なしでcommit/push/deploy dispatchなし。現行データの保持と不要な更新抑止を確認。
- これらのActionログから見つけた不具合を修正したcommitを追ってpushし、CI/browser/dry-runを再実行する。
- 修正commit `ee1245aa7702f2ff4dd5aa46446791883483165e`のCI run `47352333594`、Pages run `47352333553`が成功。Frontend lint/typecheck/Vitest/build、pipeline lint/pytest/Schema/snapshot検証が全通過。
- Browser run `47352447286`が成功。1440/768/390pxの初期表示は1,419/1,206/1,102ms、document widthはviewportと一致、chart 2個、console error/network error 0。5画面×3幅の15 PNGをActions Artifactへ保存。METRの版/p50/p80切替、未収録の表示、DEMO/実測の識別、theme、画面遷移とreloadを確認。
- 候補dry-run run `47352359614`は成功。取得APIのsource error 0、候補72件（PubMed20、arXiv20、Crossref12、ClinicalTrials.gov20。DOE/METR releasesは今回該当期間の候補なし）、最大10件をdraftとしてartifactへ出し、残り62件をqueueに維持。既存Issue重複照合はread-onlyで実施し、`create-issues` jobはskipped、Issue 0件作成。
- artifactのタイトル/date確認でPubMed 20件すべてが未来の2027年公開日と表示される異常を発見。現行日（2026-12-04）との矛盾を特定したので、年月/年形式の日付をparseして未来公開候補をdraftから除外し、内容は破棄せず隔離queueに保持する修正・テストを追加中。候補件数の初回値72はレビュー用最終件数として採用せず、修正後Actions dry-runを改めて確認する。
- 再検証artifactでは未来日20件が除外され隔離されたが、過去の日付を取得初回に見逃したCrossref 12件のうち、初回90日探索窓より古いものもqueueに残っていた。発見時点ですでに90日より古かった項目も破棄せずstale隔離し、新しいレビューdraftから除外する処理とテストを追加する。

### Phase 4.6 最終確認

- 最終実装commit `8d3b860d5503eb0a7997e70d45e772d75b9fae6d`。CI run `47353938509`、Pages deploy run `47353938202`、Playwright run `47354060024`、milestone dry-run run `47353964203`が成功。
- 最終Playwright: 1440/768/390pxの初期表示1,732ms/1,350ms/1,242ms。各画面でchart 2個、document width=viewport、console error 0、HTTP/network failure 0。5画面を遷移し、再読み込み、DEMO/OBSERVED、欠損表示、METR版/p50/p80 selector、themeを確認。15枚のPNGをActions Artifact `public-site-browser-screenshots`（ID `15852780078`、約4.35MB、2026-12-11まで保存）に格納。リポジトリには画像を追加しない。
- GitHub Pages直接取得: HTML HTTP 200（668 bytes）、JS HTTP 200（713,696 bytes）、CSS 200（44,494 bytes）、WDI JSON 200（15,253 bytes）、METR JSON 200（188,057 bytes）、日本労働JSON 200（5,342 bytes）、indicator JSON 200（15,820 bytes）、price JSON 200（1,387 bytes）、milestone JSON 200（1,143 bytes）。サイトは`https://aqua2848.github.io/abundance-observatory/`。ページ再読込、画面遷移と全JSON取得はPlaywrightでnetwork error 0。
- 最終candidate dry-run: source errors 0、候補40件、draft最大10件、次回backlog30件、既存Issue marker一致0件。初回90日探索窓より古い候補12件と公開日が現在より未来の候補20件を削除せず隔離し、72件queueに保持。12件は古いCrossref metadata、20件はPubMed metadataに2027年公開とされる記録だった。最終10 draftはすべて`pending_review`。`create-issues` jobはskipped、GitHub Issue作成0件。ユーザー確認前のIssue作成はしていない。
- 手動観測更新run `47351828677`: runnerからMETR/MHLWデータ取得、正規化、品質/Schema検証成功。値の差分なしでcommit/push/deploy dispatchなし。Actions側のCIはRuff/pytest/schema/既存CLI/snapshotを成功。最終`pytest`は31件、`ruff check`全通過、Frontend lint/typecheck/build/Vitest成功。
- GitHub ActionsのNode 20対象Actionを更新し、checkout v7.0.1、setup-node v7.1.0、setup-python v7.0.0、configure-pages v6.0.0、deploy-pages v5.0.0、upload-artifact v6.0.0等を検証済SHAで固定。Actions実runで全job成功。
- METR最新版は54 model aliases（TH1.0 33、TH1.1 23）、版とp50/p80を分離しlatest logical record 112件、履歴込み224行。TH1.0/TH1.1を混合しない。
- 日本の確報は2026-09、公開日2026-11-25。実質賃金前年同月比2.0%、総実労働132.7h/月、所定内123.0h/月、所定外9.7h/月。実質賃金指数は未観測。WDIは3指標×World/Japan/USの9値、すべて対象年2024、WDI更新日2026-11-11。
- 実測指標はATIへの加点に使わず、ATI/3軸スコアは引き続き算出不可。AI推論価格台帳は公式料金表の確認記録で、API利用なし。
- Phase 4は編集レビュー待ち・既存記録`pending_review`を維持。Phase 4の完了条件は変更せず、Phase 5は未着手。JavaScriptは713,696 bytesでRechartsを含む単一bundleが大きい状態。初期表示は上記範囲だがコード分割は別タスク。GitHub Actions許可元制限、コードライセンス選定も別タスクで、licenseは未選定。

### 判断・未解決

- WDIの既往のrunner timeout根本原因はPhase 4.5から継続監視し、断定しない。2026-12-04の診断runではDNS/IPv4/TLS/HTTP/逐次6 GETは成功し、IPv6 443はrunnerから接続不可だった。今回のMETR/MHLWも更新失敗時は既存データを保持する。
- Node 20警告へのActions runtime更新と、許可元制限・コードライセンス選定・Recharts bundle分割（約682 kB、gzip約201 kB）は別タスクのまま。ライセンスは未決定。
- ATIは算出不可のまま。実測指標を採点へ有効化しない。Phase 5へは着手しない。

## 2026-12-04 — Phase 4.7: 観測領域拡充・継続観測体制（実装・検証中）

### 実装と判断

- Phase 4.7として進め、Phase 5は未着手。Phase 4の編集レビュー待ち状態と既存マイルストーンの承認状態は変更しない。今回の観測値はATIへ使用しない。
- METRの公開TH1.1 YAMLの最終モデル公開日が2026-04であること、公式time-horizonsページが2026-09-08以降の更新停止を告知していることを記録。2026-11-20の公式Q4記事にはTH1.1+TH2をまとめた新しい可視化があるが、ベンチマークの異なる系列を連結しない。記事由来の生データの再配布条件とTH2-onlyの互換性を確定できなかったのでインポートせず、画面に鮮度制約を明示した。
- 無料の公式資料を手作業で確認し、IRENAの2010/2024年グローバル加重発電LCOE（太陽光・陸上風力・洋上風力）と蓄電池コスト、日本の2026-10 CPI 5区分、METIの2026-01産業用ロボット生産、日本のWDI Gini 2020値を追加した。資料の定義どおり観測し、電気料金/発電原価、CPI/家計負担、ロボット生産/設置・稼働を区別した。いずれも自動collectorではなくmanualと記録。
- 厚労省2026-09確報資料から実質賃金指数（総合CPI 85.2、持家帰属家賃除くCPI 83.5、2020=100）を追記。以前の`not_collected`履歴は保持。画面では指標ごとの最新観測period/revisionを表示し、後の観測がある同一指標の古いunknown placeholderのみ重複表示しない。実質賃金前年比+2.0%とは別系列。
- AI推論価格台帳をOpenAI/Anthropic/Googleの公式価格表で拡張。確認日2026-12-04、価格適用開始日不明はnullのまま。キャッシュ、Batch、長文コンテキスト/価格階層を分け、推定した過去価格やAPI利用実績を作らず、有料APIは呼び出していない。
- 候補収集に規則ベース暫定importanceとsource date種別/event/planned日付を追加。規則理由を記録し、成果は未検証。候補を削除せず、最大10件のレポートに優先レビュー一覧を付ける。Issue作成方式は変更せず、Issueは作らない。週次digestを正本としてhigh候補だけ人手レビュー後に個別Issueを補うハイブリッド案を比較記録。
- トップ画面に観測領域別の実測件数・取得頻度区分・最新観測/取得時刻・失敗・leading/outcome有無・主要未観測項目を表示。これはデータ充実度であって社会進展度ではないとラベルした。
- 調査と出典条件を`docs/indicator-research.md`、`docs/data-sources.md`、`docs/methodology.md`へ記録。collector一覧の暫定棚卸: WDI (月次Actions、対象はWDI core series、月次/Source latest variable); METR (月次Actions、TH1.0/1.1 YAML、上流公開待ち); MHLW wage/work-hour subset (月次Actions、速報/確報収集、実質賃金指数は今回手動でcollector対象外); milestone metadata (週次 dry-run artifact、Issue作成なし); IRENA/CPI/METI/Gini/index extras/pricing (manual、定期更新なし)。いずれも既存ファイル保護のテスト/merge policyの対象範囲を個別に確認する。

### 既知の制約・次の検証

- 取得可能値の追加は4領域を満たすが、複数は単一時点または年2点であり、継続系列ではない。新規collectorは実装していない。特にIRENAは年次レポート、METI/CPIは公開表があるが現行の定期Actionsに未接続。Giniの最新値は2020年で古い。
- 公式資料からの手動確認はブラウザーソースで行ったが、Codex端末のDNSが不安定なため、ライブAPI/CSVを使った独立した自動取得テストは未実施。認証不要e-Stat downloadは確認でき、API登録は不要だが、ユーザー登録/app IDを必要とするAPIは使っていない。e-Stat APIを今後使う場合のSecret候補は`ESTAT_APP_ID`。
- local frontendはNode18のためNode24を要求するViteのlint/build/E2E実行制約がある。GitHub Actions上の全CI、Pages deploy、Playwright 1440/768/390の結果をpush後に確認する。候補dry-runで10優先候補を取得し、artifactの中身を確認してから最終報告へ転記する。Issue作成は承認外であり実施しない。

### Phase 4.7 検証状況（本作業）

- `UV_CACHE_DIR=/tmp/uvcache uv run ruff check pipeline tests`: 成功。`uv run pytest`: 33件すべて成功。新設の手動観測記録に対するSchemaチェック（IRENA 8、CPI 5、METI 1、Gini 1、MHLW labor 7）、milestone schema、snapshot schema（4件）、既存WDI 9/METR 224/MVP observation、`pipeline.cli`、`git diff --check`も成功。
- Frontend `npm run lint`と`npm run typecheck`は成功。Vitest/buildはローカルNode v18.19.1で失敗し、Vite/RolldownがNode `node:util.styleText`をimportできないため実行不能。ローカルにNode 24実行ファイルはなく、GitHub Actions Node 24検証が必要。公開サイトの新変更に対するブラウザーテストとPages更新は未確認。
- 既存のPhase 4.6 candidate queue 62件を新しい分類規則でread-only再dry-runした。暫定重要度high 0/medium 0/low 2/unknown 60、review preview最大10、キュー未変更、Issue作成0。全候補は旧フォーマット由来で日付意味`legacy_published_at_semantics_unknown`、イベント日/予定日未確認、本文の事実確認なし。新規source fetchも既存Issue照合もできていないので、これは最新のlive収集結果ではない。冒頭10件は後続報告にタイトル、元URL、分類、暫定レビュー判断を示す。
- 候補規則のテストで部分一致「plan」が「planets」に誤検知することを発見。英語語句を単語境界で評価し、日本語語句は語句一致とする修正を行い、`Searching for distant planets with Astra`は`unknown`になる回帰テストを追加。
- ローカル`gh auth status`は個人アカウント`aqua2848`の保存tokenがinvalidと報告し、GitHub API接続も失敗。GitHub接続のread権限では公開repository metadataを確認できたが、ここで使えるGitHub connectorにActions workflow dispatch APIはない。手動候補取得、push後のActions、Pages deploy/browser artifactの最終確認に影響する。pushを完了できる方法を引き続き確認し、ローカル認証復旧が必要なら最終報告で明示する。
- コードライセンス未選定、Phase 4編集レビュー待ち維持、既存pending_review維持、ATI算出不可、Phase 5未着手を再確認。
- Remote push `4470fb8b0c1b5a7fcab0729b333b4fb6128ebee2`を検知したGitHub Actions: pipeline job success（Ruff/33 pytest/WDI CLI/schema/snapshot）、Pages build+deploy success（run `47360392278`）。CI Frontend unit jobは新表示とfixture差分で2件失敗（領域ラベルの複数表示、test catalogに`source_id`欠落）。Pages後のPlaywright 3幅は賃金カードの重複テキストselectorで失敗。いずれもコード検査で原因を特定し、Vitest fixtureとselectorを修正、再pushして再検証する。CI frontend lint/typecheckおよびローカルlint/typecheckは成功。更新後のActions結果を最終報告に記録する。
- 修正commit `b136555eb831c1461d0c7c0deee31181283b702c`のCI pipelineは成功、Frontend unitは引き続きfixture共通fallbackにより2件失敗。Playwrightでは追加観測14カードを既存3枚のWDIカードと誤って一括集計していたこと、タブレット768pxで実際に横幅792pxとなるオーバーフローを確認。fixtureを個別分離し、テスト対象をWDI sectionに限定。次の実行で横はみ出し要素のセレクター情報も記録して原因を特定する。
- 続くcommit `7dfbb608ee69fbaf8bcfcc5df2efbc4d92fef8ef`でPython pipeline・Frontend lint/typecheck/Vitestが成功、Pages deployも成功。Playwrightで768pxの24pxオーバーフローを確認し、1440/390pxでは同じ横幅エラーなし。768px時のoverflow要素をログ化する診断とWDI card selector修正を追加し、追加CSSを最小にして原因特定後にレイアウトを修正する。
- PlaywrightのDOM診断では768px overflowのviewport右端要素に、900px以下で`right:-65px`指定された装飾用`hero-graphic`が含まれていた。タブレット表示ではこの非情報要素を非表示にして画面幅内へ収める修正を追加。METRテーブル自体は`.metr-table-wrap`内の横スクロール領域に限定し、データ表の可読性を維持する。再デプロイ後に幅3種すべてで検証する。
- hero graphicをtablet幅で隠した後もPlaywrightでdocument width 792pxが続き、METR表は横スクロールwrapper内に限定されていた。原因をmain shellの横幅制約不足と特定したので、固定sidebarの幅を差し引く`calc(100% - sidebar)`をdesktop/tablet各breakpointに明示し、mobileはviewport幅に戻す修正を追加。画面幅をCIで再確認する。

### 2026-12-04追記 — Phase 4.7 最終検証

- 最新のIRENA公式2025年報告（2026-07-02公表、©IRENA 2026、出典表示付き再利用可・別掲第三者資料は除外）を追加調査。2025 USD建ての世界加重平均LCOE（新設utility-scale）は太陽光44、陸上風力33、洋上風力78 USD/MWh。4時間utility-scale蓄電池システム導入費は約140 USD/kWh。従来の2024 USD系列や蓄電池のセル/パック価格と混合しないよう、2025価格基準の別指標および別の蓄電池システム境界として手動記録した。2024年以前の観測とsnapshotは変更していない。
- 2025年エネルギー観測の追加後、月次snapshotをappend-onlyで追記。indicator source metadataを修正した後に設定hashが変化したため、同じ月のsnapshotをもう1件追記（最終snapshot ID `68050fe9576b8618ad5b7d54`）。旧snapshotは変更せず、snapshot Schema 6件で検証。ruff通過、version/source metadata期待値の2件を修正した後のpytestは33件成功。
- Playwright公開サイト検査で1440px、390pxは通過したが、768pxは横幅792pxと失敗。診断でMETR表のscroll wrapper（485px、overflow-x:auto）自体は正しい一方、親の`.advanced-observations`がscrollWidth 565pxとなり24px相当の超過が文書へ伝播することを特定した。親セクションでoverflow-xをclipし表内のスクロールを保持する修正を実施。
- 修正commit `79706a94573de4b4ad890b04edf7dfcc622170a4`でCI run `47365368850`成功、Pages run `47365368893`成功。Playwright run `47365513188`成功。1440/768/390pxのdocument widthはいずれもviewportと一致、初期表示1891/1674/1545ms、チャート2個、console error 0、failed network request 0。各幅で5画面の遷移/スクリーンショット、初期画面再読込、METR版と成功確率切替、DEMO/実測/欠損値、light/darkを確認。15枚をActions artifact `15856683323`（約5.46MB、2026-12-11まで）に保存。
- 最終実装・調査・データcommit `d1a8608f89a42320c370ee1706ce94e3f7f0df05`でCI `47366414022`、Pages deploy `47366414080`、公開サイトPlaywright `47366567856`がすべて成功。Playwright最終表示は1440/768/390pxで1,865/1,393/1,381ms、document widthは各viewportと一致、console/network error 0、chart 2個。15枚のスクリーンショットをArtifact `15856769504`（約5.55MB、2026-12-11まで）へ保存。
- 最新候補キューは今回live取得していない。GitHub connectorにworkflow_dispatch機能がなく、候補収集workflowのscheduleは週次、pushでは起動しないため、保持済み候補queue 62件をoffline read-onlyで表示したPhase4.6継続結果をlive dry-runと表記しない。Issue作成と正式承認は0件。次回承認時にGitHub Actions workflow_dispatchで新規source取得し、artifactをレビューする。


### Phase 4.7 完了時の運用・Git状態

- 最終CIでPython lint/33 tests/schema/milestone/snapshot検証、およびFrontend lint/typecheck/Vitest/buildが成功。ローカルNode 18ではVite build/Vitestの`node:util.styleText`要件を満たせず、GitHub Actions Node 24の実行結果を最終判定に使用した。ローカルfrontend lint/typecheckは成功。
- 新しいIRENA 2025指標を含む最終公開サイトでブラウザー検査済み。Pages公開URLは`https://aqua2848.github.io/abundance-observatory/`。Artifactsは一時保存で、2026-12-11に期限切れ。
- GitHub connectorを通じて`main`へcommit/pushした。ローカル`gh auth status`の資格情報は無効で、workspaceの`.git`も書込不可のため、GitHub APIのGit Data経由でcommit objectを作成し、fast-forward ref更新した。Phase実装commitは`d1a8608f89a42320c370ee1706ce94e3f7f0df05`で、後続にこの進捗記録の更新commitを追加。
- weekly candidate workflowはschedule/dispatch専用でpushでは動かず、現接続からworkflow_dispatchが提供されていないため今回fresh live dry-runは未実施。保持した旧queueのoffline再表示のみ。Issue作成・正式マイルストーン承認はいずれも0件。候補10件の内容を最終報告に明記し、live取得結果ではないことを各件に付す。
- ATIおよび3軸スコアは算出不可。Phase 4編集レビュー待ち状態、Phase 4完了条件、既存pending_review状態を維持。Phase 5は未着手。

## 2026-12-05 — Phase 4.8: 継続観測体制の完成（実装・検証中）

### 目的と状態

- Phase 4.7は受入済み。Phase 4.8に着手し、Phase 5には着手しない。Phase 4の編集レビュー待ちと既存の`pending_review`マイルストーン状態、Phase 4の完了条件は変更しない。
- 技術の進展と社会への還元を別々に観測し、根拠の不足するATI・軸スコア・到達年は算出しない。新規データは記述・追跡用で、採点対象はすべてfalseのまま。

### 候補収集の監査・改善

- 現行allowlistはMETR Releases、Crossref、ClinicalTrials.gov、DOE RSS、arXiv Atom、PubMed E-utilitiesの6ソース。前回成功run `47352359614`は72件（PubMed20、arXiv20、Crossref12、ClinicalTrials.gov20、METR/DOE各0）、報告内訳は40件採択可能・20件未来日隔離・12件初回取得時点で古い候補。
- 現在のローカル保持queueは62件（OpenAI News30、ClinicalTrials.gov20、Crossref12）。OpenAI Newsは現行6ソースに含まれない。arXiv/PubMed候補はqueueに見当たらず、現行source構成ともPhase 4.6の72件記録とも一致しない。正確に追跡できない候補履歴差（報告数より10件少ない）を確認したが、旧artifact本体をこの実行環境で展開できず、削除/重複排除/取得対象変更のどれかに断定できない。候補を補作・削除して一致させていない。この候補履歴整合性を未解決リスクとして管理する。
- 保持queueの領域は知的労働30、健康20、科学12。ロボティクス、エネルギー、製造、雇用、所得保障、生活費、分配、社会制度には0件。前回採用40件も科学/健康/知的労働の結果上限に偏り、20件/ソース制限と広いAI検索queryが理由と確認した。情報源の配布条件や取得継続性を確かめられないRSSを数合わせで追加しない。
- `pipeline.milestone_digest`を追加。1件の週次digest、安定candidate ID、最大10レビュー候補・優先3件、ソース/領域/重要度集計、レビュー状態、前回掲載日、候補queueへの繰越しを実装。新規未掲載候補を先に回し、レビュー済状態をsource refreshで上書きしない。低/不明候補も削除しない。候補の記載・Issue draftは検証・正式公開と独立。
- 暫定重要度はタイトルの限定語彙でhigh/medium/low/unknownを分類し理由を記録する。費用低下、労働時間変化、実稼働、独立検証、撤回/失敗/失業等の語を優先分類へ追加。話題性・タイトルのみの誤分類を避けられないので最終判断には使わない。
- 週次digest unit dry-runは62件保持候補から最大10件、優先3件を構成し、60 unknown/2 low/0 medium/0 high。未掲載候補の優先ローテーションをfixtureで検証。前回offline候補例はOpenAIの企業提携見出し2件（low）、CT.govのAI医療試験登録8件（unknown）。本文・結果・独立検証・社会効果は未確認であり、レビュー採択は推奨していない。これは旧queueのoffline再生であってfresh live runではない。
- 今回の環境で`api.worldbank.org`、`api.crossref.org`、`www.stat.go.jp`がDNS名前解決に失敗。GitHub接続はartifact読取/再実行を提供するがworkflow_dispatchは提供しない。Fresh live dry-run未実施。GitHub UIで**Actions → Collect milestone candidates (review required) → Run workflow → main → create_issuesをfalse/未選択 → report_run_id空欄 → Run workflow**を実行し、collect成功、create-issues skipped、artifact内の`report.json`/`queue.json`を確認する手順を追加。Issue作成は実行していない。

### 自動更新と手動更新台帳

- CPI: 統計局公式結果ページの[全国月次CSV（2025-01〜）](https://www.stat.go.jp/data/cpi/1.html)を機械取得し、PDL1.0と出典表示を記録する方針を確認。[公式利用規約](https://www.stat.go.jp/info/riyou.html)による。食品・住居・光熱水道・保健医療・交通通信の5系列について2025基準の月次時系列を正規化し、欠損行があれば全体を失敗させ、成功時は旧記録に追記/訂正revisionを追加する`japan_cpi` collectorを追加。毎月1日18:00 JSTのobservation workflowに接続。試験CSV fixtureで正常系・欠損時保護を検査したが、DNS失敗のため実CSV parsingと取得は未確認。2025-01より前の新基準系列は未追加。旧基準値と連結しない。
- Gini: [WDIのSI.POV.GINI metadata](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SI.POV.GINI)はPoverty and Inequality Platformを元提供者として記録し、[World Bank Data Catalogのreuse terms](https://datacatalog.worldbank.org/public-licenses)はWorld Bank datasetにCC BY 4.0と追加条件を示す。指標APIにapp ID不要の既存取得方式を再利用するsource別collectorを追加、`distribution.json`への月次確認をWDI Actionsへ接続。更新があっても観測年は不定期survey年であり、月次観測ではない。Gini step失敗はcontinue-on-errorとして既存履歴を保護。今回ネットワーク実取得はできておらず、初回runner成功は未確認。
- 既存World Bank collectorは指標台帳全件を回さず、指定`source_id`だけを取得する形に整理。これによりWDI coreとPIP Giniを別呼出・別観測JSONへ分離。
- `config/manual_update_registry.json`に全13手動指標（METR、provider価格、MHLW実質賃金指数2系列、METIロボット生産、IRENAの2024/2025 LCOEと4時間蓄電池費用）を記録。最終確認日、次回期限、確認頻度、手順、目安時間、出典を含む。予定は取得成功を示さない。自動collectorの成功・失敗ログはGitHub Actionsにあり、dashboardとは未連携のためUIでは未連携と表示。
- 公式HTML/XLSX/CSV取得できる可能性だけで実測成功と報告しない。World Bank GiniとCPIのlive fetchは今回未完了。日本実質賃金indexの直接系列、ロボット生産、IRENA costs、公式AI token pricesは手動更新を維持。

### 方法論・未観測領域

- 基本生活維持の仮式は月間の明示的な最低必要basket費用÷手取り時給。家計調査の実支出平均は最低生活費ではなく、世帯可処分所得・就業者数とMHLW 5人以上事業所の個人労働時間は母集団が揃わない。最低生活basket、税・社会保険・給付、所得/時間の分母、世帯構成、地域を一致できるまで定量値を出さず、ATIにも接続しない。公開方法論に仮定・データ欠損と将来の単身賃貸モデル案を記録。
- IT求人はハローワーク職業分類で公的集計を作れる可能性がある一方、市場全体を代表せず職業分類改定/職種対応を要する。今回、職種分類と時系列の実取得・利用条件を確認できず、数値系列は追加しない。求人減少をAI代替とみなさない。
- 科学研究の論文量は発見の質/再現/社会実装を示さないため、再現・独立検証付きの人レビュー済みマイルストーン優先。製造/物流/農業は生産量と労働投入を同じ定義・母集団で割れる公的系列を確認できず、代理値を追加せず未観測とする。
- METR公式time horizonページは2026-09-08を最終更新日として更新停止を明記する一方、収録TH1.1ファイルの最新モデル公開日は2026-04。異なる日付の意味を画面/方法論で分離した。2026-11-20公式[能力更新](https://metr.org/blog/2026-11-20-q4-2026-capability-update/)はTH2 verifiable、MirrorCodeとTH1.1を異なるtask distributionで扱うため、TH2値をTH1.1へ連結しない。SWE-bench Verifiedはmini-SWE-agent固定環境のsolve rateとして別のleading series候補だが、agent/scaffold/benchmark releaseと学習汚染の影響があり社会的代替実績ではない。
- CPI/Giniの自動collectorは実データを追加しておらず、前回実測系列を保持。エネルギーはIRENA 2024/2025 LCOE・4h蓄電池、ロボティクスはMETIロボット生産、生活費はCPI、分配はWorld Bank Giniの既存実測を引き継ぐ。

### UI・検証・Phase 5判定

- ダッシュボードに運用表示を追加: 指標台帳上の自動/手動設定数、期限超過、次の手動確認日、月次・週次schedule、Actions成功/失敗履歴とcandidate queue件数が未連携であることを表示。観測充実度や運用成功をATI/進捗と混同しない。`frontend/scripts/sync-data.mjs`で手動更新台帳をPages用public dataへ同期。
- METR表示にデータ鮮度・TH1.1最新モデル公開日と公式最終ページ更新日を追記。TH2系は別測定のため非連結、time horizonは連続自律稼働時間でないことを明示。
- `uv run --extra dev pytest -q`: 40件成功。`ruff check pipeline tests`成功。world_bank/WDI、distribution、MVP observation、milestone、全snapshot schema検証成功。snapshot CLIは同一月の既存JSONを上書きせず、変更設定hashの2026-12 snapshotを追記し、全7件有効。
- Frontend `npm run lint`, `npm run typecheck`成功。ローカルNode `v18.19.1`ではVitestがNode `node:util.styleText` APIを読み込めず起動前に失敗。Vite 8の推奨Node 24が必要。push後のCI Node24とPlaywrightで再検証予定。今回はまだActions/Pagesの再実行前。
- Phase 5条件: 手動期限台帳・role分類・欠損/鮮度表示・生活労働時間方法論案・未観測領域の明示は満たす。自動collectorの初回live実行、fresh weekly digest、候補72→62 queue経路の復元、Node24 CI/公開Playwright、Actions実行履歴UI連携は未完。Phase 5移行は現時点で保留（fresh candidate dry-run/queue整合とCI/CD確認が移行ゲート、live CPI/Giniはscheduled collector初回成功の確認が必要）。
- Issue作成、正式マイルストーン承認、ATI/到達年、ライセンス決定、有料サービス、アカウント登録は実施しない。

### Phase 4.8 push後の初回remote検証

- 実装commit `a6ef43e8964804f3b6347d95172f991c8c5097b5`をGitHub `main`へfast-forward push。Pages build/deploy `47375672219`の両jobは成功。
- CI `47375672208`: Python pipeline job成功（Ruff、43 pytest、observation/milestone/snapshot検証）。Frontend lint/typecheck/build成功。Vitestは追加した運用status testの「未連携」テキストが複数表示されるため`getByText`が曖昧になり1件失敗。テストを複数一致対応に修正し、追修正commitで再検証する。
- Pages buildは成功し新しい静的成果物をdeploy。公開サイトPlaywright run `47375882534`は初回push SHAで実行中。追修正後のdeploy/browser runの成功を最終確認して追記する。
- CPI/Giniの新規live collector、candidate weekly live dry-runはmanual workflow dispatchが未実施。Actions workflow上の予定実行と実成功を混同しない。

### Phase 4.8 remote再検証・完了記録

- 追修正commit `a81972895f3b484c5f88f62e78e519b9d1a0bfbf`を`main`へpush。CI run `47376146840`はfrontend（lint/typecheck/Vitest/build）とpipeline（Ruff、43 pytest、観測/マイルストーン/snapshot schema）がすべて成功。初回runのUIテスト失敗は複数表示のassertionを修正して解消。
- Pages run `47376146717`はbuild/deploy両jobが成功。実公開サイトを対象としたPlaywright run `47376346662`も成功。1440/768/390pxの初期表示はそれぞれ2115/1457/1398ms、document scrollWidthは各viewportと一致、グラフ各2個、console error 0、failed request 0。3画面幅のスクリーンショットArtifact `15861669229`（約5.77MB、7日で期限切れ）を保存。
- 公開サイトの幅3種ブラウザー検証とPages反映を確認したため、Phase 4.8の実装・検証は完了。ローカルDNS制約によるCPI/Giniの新規live収集、fresh milestone source dry-run、およびPhase 4.6報告72件から保持queue62件への完全な来歴復元は未解決のまま継続管理し、成功済みとして扱わない。Actions実行履歴はdashboardへ連携されず「未連携」のまま表示する。
- Phase 5の判定は保留。fresh digest live dry-runと候補履歴の整合、およびCPI/Gini collectorのGitHub-hosted runner上での初回成功を確認してから移行条件を再判定する。手動更新期限台帳、leading/outcome分類、欠損・鮮度表示、基本生活労働時間の方法論案、未観測理由、CI/CDと公開サイト表示は整備済み。Phase 4の編集レビュー待ち・完了条件・既存pending_reviewは変更せず、Issue作成・正式承認・ATI/到達年の算出も行っていない。


## 2026-12-05 — Phase 4.8 最終受入検証

### Fresh milestone dry-run

- GitHub Actions run [47379942084](https://github.com/aqua2848/abundance-observatory/actions/runs/47379942084)は2026-12-04 16:47:43 UTC（2026-12-05 01:47:43 JST）開始。collect成功、create-issuesはskip。report取得時刻は16:48:00 UTC、Artifact [15863723001](https://github.com/aqua2848/abundance-observatory/actions/runs/47379942084/artifacts/15863723001)にreport.jsonとqueue.jsonを90日保存。
- 情報源6件はすべてstatus=ok: METR 0、Crossref 0、ClinicalTrials.gov 20、DOE RSS 0、arXiv 20、PubMed 0。エラー0。取得40件の候補IDはすべて前回queue IDと一致し、ID追加0。前回Artifact [15849569145](https://github.com/aqua2848/abundance-observatory/actions/runs/47352359614/artifacts/15849569145)の72 IDsと今回72 IDsを比較し、ID追加0/削除0。40レコードにメタデータ・分類・取得時刻等の差分があり32レコードは不変。レビュー状態変更0、既存Issue一致0。
- quarantine: 将来日20、初回発見時点で古い候補12。最終queue 72件（ClinicalTrials 20、arXiv 20、PubMed 20、Crossref 12）、領域health 40/science 32。digest eligible 40件（ClinicalTrials 20、arXiv 20）、importance unknown 40件、high/medium/low各0。最大10件を選択、30件を繰越し、優先表示は最大3件。Issue作成0、milestone公開0。
- digest優先10件はすべてClinicalTrials.gov登録メタデータ（health/unknown）。source_dateは全件null、date typeはregistry_first_post_date、event_date/planned_dateなし。確認済み事実はタイトル・登録ID・登録状態等のメタデータのみ。本文、試験結果、有効性、独立検証、実用化、社会的影響は未確認。優先3件はレビューリスト先頭3件で、確証やhigh importanceによる選定ではない。候補はrun Artifactを参照。
- レポート直前時点のローカル保持queueは62件だったが、前回成功Actions Artifactと今回Artifactはいずれも72件。workflow Artifact chain内の72→72連続性は確認した一方、ローカル62件との差が生じた経路は復元できず、既知の履歴不整合として継続管理する。候補の推測復元・削除なし。

### CPI・Gini実環境run

- [Update technology and Japan labour observations run 47380109015](https://github.com/aqua2848/abundance-observatory/actions/runs/47380109015)は全体successだが、CPI stepは失敗。CSVの取得後に`CPI CSV has no recognizable monthly-period header`となった。continue-on-errorによりworkflow全体のsuccessとcollector失敗を区別する。collectorは保存処理前に終了しCPI既存5件を保持。CPIの更新・snapshot・commitなし。METRは0件、厚労省は4観測を保存し、commit `5cdba723f4f0a8579b4c44609fcea3784927f55a`で労働データ更新。
- [Update WDI observations run 47380147403](https://github.com/aqua2848/abundance-observatory/actions/runs/47380147403)の診断ではWorld Bank APIのIPv4 HTTP 200、DNS/TCP/TLS成功、redirectなし。IPv6接続は利用不可。WDIは逐次6 requestすべてHTTP 200、9観測取得/revision追加0。Giniは1観測を取得し、観測年2020・値32.3の上流metadata変更をrevision 2（source last updated 2026-11-11）として追加。Observation SchemaはWDI9/Gini2件で成功。
- snapshotは2026-12の既存ID `62899d2b0f8e57368cba1e24`を再利用し、新規追加なし。7 snapshotを検証。Gini provenance/revision差分のみをcommit `d2d1c9ec886c8123bcc0e692a518006b296073a2`でpush。不要なWDI更新・snapshot・空commitなし。
- [Pages deploy run 47380256950](https://github.com/aqua2848/abundance-observatory/actions/runs/47380256950) build/deploy成功。公開URLはHTTP 200。公開JSON `data/observations/distribution.json`はHTTP 200でGini revision 2を返し、`japan_cost_of_living.json`もHTTP 200で既存CPI5系列・2026-10を返した。データcommit後のPlaywrightは未実行のため、HTTP asset確認とブラウザー確認を区別する。

### 候補履歴・運用・テスト

- 安定candidate IDと前回Artifact復元を確認し、今回の候補消失は0。Artifactは90日保持。report自体にはbefore/after差分台帳がなく、現在のdeltaはArtifact比較で復元した。将来のrunでは前回数、新規ID、重複、隔離、状態変更、削除、最終数を記録し、意図しない削除時は処理を止める。
- [docs/operator-guide.md](operator-guide.md)を追加。通常確認の月30分はdashboard/Actions約10分、週次digest約5分×4を想定。13の手動指標すべての確認・更新を月30分で処理できる運用には未達で、値更新がある月は超過する。
- Ruff成功、pytest 43件成功。MVP/WDI/CPI/Gini observation、milestone、snapshot CLI・7 snapshot schema検証成功。異常系データ保持テストもpass。
- Frontend lint/typecheck成功。ローカルNode18ではVitest/buildが`node:util.styleText`をimportできず起動前に失敗。直近のNode24 CI [47376801918](https://github.com/aqua2848/abundance-observatory/actions/runs/47376801918)はVitest/buildを含め成功。公開サイトの最新データJSONはHTTP確認したが、その後のPlaywright画面確認は未確認。
- Phase 5評価: 継続取得WARNING、CPI実環境FAIL（collector形式エラー）、Gini PASS、fresh milestone PASS、週次digest PASS、候補履歴WARNING、未承認情報の公開防止PASS、既存データ保護PASS、手動期限管理PASS、CI/CD PASS、公開サイトWARNING（JSON公開確認済、最新データ後のbrowser未確認）、運用手順PASS。
- Phase 5は保留。現在の運用に直接影響する課題はCPI公式CSVの期間列解析。ローカル62対Artifact72の差は履歴上の不整合だが、Actions Artifact chainは72件を維持。Phase 4編集レビュー待ち・完了条件・既存pending_reviewを維持し、Issue作成・正式承認・ATI算出・Phase 5着手なし。

- 進捗記録commit `e3b154d40aec6db5c96d31f1c01b55ba83c148d5`後の公開ブラウザーrun [47382874453](https://github.com/aqua2848/abundance-observatory/actions/runs/47382874453)も成功。1440/768/390px初期表示2,414/2,162/1,636ms、scrollWidth=viewport、chart各2、console/network error 0。スクリーンショットArtifact [15862404834](https://github.com/aqua2848/abundance-observatory/actions/runs/47382874453/artifacts/15862404834)（約5.79MB、2026-12-11まで）を保存。最新データdeploy後のPlaywrightは成功し、Phase 5評価の公開サイトはPASSへ更新。
## 2026-12-05 — Phase 5 仮説評価方法論・CPI修正

- Phase 5を承認範囲内で開始。既存の3軸・10観測領域を維持し、その上にH1〜H7の移行仮説を追加する方法論を`docs/methodology.md`に記録。仮説定義、支持/反証条件、指標とのdirect/indirect/contextual関係、必要データ、関連マイルストーン、相互関係、評価条件と限界は`config/hypotheses.json`、指標台帳の`hypothesis_links`にも反映。採点設定・ATIへは接続しない。
- CPI失敗run `47380109015`の実形式を確認するため、統計局の公式URLからCSV全体を読み取り検査した。HTTP 200、173,489 bytes、BOMなし、CP932、カンマ区切り、先頭6行がヘッダー/メタデータ、以後は行方向にYYYYMM、列方向に品目コード。旧処理が月次横ヘッダー・系列縦行を仮定していたためheader検出に失敗していた。食料0002/住居0045/光熱水道0054/保健医療0107/交通通信0111を公式Group/Item codeで抽出するよう修正。
- 実データの最小fixtureを追加（CP932、BOMなし、公式形式の6 metadata rows、2 periods、5 codes）。既存データ保護、異常形式失敗、冪等性テストを合わせて検証。実取得した公式CSVはリポジトリに保存しない。統計局PDL1.0の出典・加工表示条件を確認し`docs/data-sources.md`に記録。
- 公式データの手元検査で2025-01〜2026-10、5系列110値を正規化し、Schema検証成功。既存の2026-10 5観測は削除せず、公式CSVの精度・出典URLへの訂正revisionを追加し、各系列で23記録（旧revisionを含む）、計115レコード。`published_at`はCSVにないため推定せずnull、取得時刻とは分離。実際のGitHub Actions取得・commit・Pages配信は変更push後に検証する。
- H1〜H7の初期月次評価を`data/hypothesis_assessments/2026-12.json`へ作成。比較可能な期間や指標coverageが足りないため全件`insufficient_evidence`、証拠強度none、review_status pending_review、承認済みマイルストーンなし。観測snapshot `27e0083f785080d75a2629f2`を参照。月次ファイルを上書きしない書き込みhelperとSchema/history検証を実装。
- Scenario A/B/Cを条件付きシナリオとして分離し、支持/反証、監視指標、条件、不確実性、見直し日を保存。発生確率・到達年・将来数値なし。Dashboardに7仮説の評価・証拠強度・支持/反証/不足・観測指標値・鮮度/比較可能性、ボトルネック候補、Scenario、H6の実測算出不可理由を表示する仮説ページを追加。Phase 4の10領域・pending_review milestoneは維持。
- 検査: 51 pytest成功、Ruff成功、仮説・scenario・assessment schema/history検証成功、snapshot 8件検証成功、frontend ESLintとTypeScript typecheck成功。ローカルNode 18ではVitestが`node:util.styleText`不足で起動せず、frontend test/buildとブラウザーは未実行（GitHub Actions Node 24で再確認する）。
- 未完: CPI修正後のGitHub-hosted runnerによるHTTP取得・正規化・Schema/品質検証・差分/snapshot・Pages公開・browser確認。`gh auth status`でローカルGitHub tokenがinvalid、GitHub connectorにworkflow_dispatch操作がない。ユーザーがGitHub Actionsから手動実行した場合はそのrun結果を確認する。`update-observations` workflowにはappend-only snapshot生成/全snapshot検証を追加。
- ATIは算出不可のまま。H6も最低生活basket、同一世帯条件の手取り所得/給付/労働時間が不足するため実測値なし。Phase 6は計画案のみで着手しない。マイルストーンIssue作成・正式承認なし。

### Phase 5 push・CI/CD確認

- commit `3041020a9fecb5a9a201f463794b142f017f1c39`をmainへpush。CI run [47390184408](https://github.com/aqua2848/abundance-observatory/actions/runs/47390184408) success。Python/Ruff、仮説評価データと全snapshot検証、Node 24でfrontend lint/typecheck/Vitest/buildが成功。
- Pages deploy run [47390184280](https://github.com/aqua2848/abundance-observatory/actions/runs/47390184280) success。公開トップページ、`data/hypotheses.json`、`data/hypothesis_assessments.json`、`data/scenarios.json`がHTTP 200。CPIデータは公開JSON `data/observations/japan_cost_of_living.json`内に反映。
- 仮説画面の回遊確認をPlaywright対象へ追加した追補commit `d2521971ed1dc81be30043a9b8bf498939f91a75`をpush。CI run [47390626793](https://github.com/aqua2848/abundance-observatory/actions/runs/47390626793)、Pages deploy run [47390626035](https://github.com/aqua2848/abundance-observatory/actions/runs/47390626035)ともsuccess。
- 追補後の公開画面Playwright run [47390746661](https://github.com/aqua2848/abundance-observatory/actions/runs/47390746661) success。1440/768/390pxそれぞれで仮説画面を含む全画面の遷移、再読込、横幅チェック、コンソール/ネットワークエラー検査を完了。Artifact [15870173108](https://github.com/aqua2848/abundance-observatory/actions/runs/47390746661/artifacts/15870173108)（約10.9MB、7日保持）に画面キャプチャ保存。
- CPI collectorを実データ付きでGitHub-hosted `update-observations` workflowから再実行する方法はconnectorにworkflow dispatch APIがなく、ローカル`gh auth`も無効だったため未実施。手元では公式CSV取得/正規化/schema/品質/差分/snapshotを検証済み。ユーザーはGitHub Actions → “Update technology and Japan labour observations” → Run workflow → branch `main` → Run workflow で手動実行可能。CPI stepの結論はそのrunで確認する。

## 2026-12-05 — Phase 5 CPI runner確認の追記・Phase 6 Abundance Radar

### CPI最終runner確認（Phase 5継続項目）

- ユーザー手動実行のworkflow run `47394384593`（job `145255895445`）はsuccess。公式MHLW/METR取得、統計局CPI CSV取得、正規化、CPI 115行を含む観測validation、snapshot validationまで成功。CPI collectorは「Validated CPI latest period; appended 0 new revision(s).」を出力。
- 2026-12 snapshotはすでに登録済みで、8件のsnapshotを検証。git差分なしのためcommit・deployは発生しなかった。既存CPI revisionは保持され、不要な変更がないことを確認。従来の「runner未確認」というPhase 5時点の記録は当時の履歴として残し、この追記で解消する。

### 実装

- `config/signal_rules.json`とsignal/rule-status/review/history JSON Schemaを追加。CPI同月前年比較、系列内METR比較、同条件IRENA長期比較、実質賃金の単月公表値、データrevision/collector failure/手動期限通知を定義。
- `pipeline.signals`を実装。決定的signal ID、同じベンチマーク版・成功確率・タスク版・scaffoldの比較、data-qualityと社会変化の分離、coverage表示、append-only履歴、atomic/no-op書き込みを採用。`--dry-run`には書き込み副作用がない。
- 現行実測データの初回dry-run（as-of 2026-12-05）は候補19件：INFO 15、WATCH 4、ALERT/CRITICAL 0。WATCHはCPI utilities前年同月比+3.42%、IRENA太陽光LCOE 2010–2024 -89.69%、陸上風力 -69.91%、洋上風力 -62.02%。探索用しきい値であり、生活水準や最終需要者料金を示さない。METR 4系列比較は2025/2026年春の古いデータのためINFOに抑制。実質賃金+2.0%は単月INFO。観測revisionは別の品質通知。
- Radar画面、overview要約、6フィルター、根拠・値単位・参照ID・不足coverage表示を追加。シグナルはH1〜H7全体の評価を変更せず、未レビュー状態を保持。
- WDI/Gini、技術・日本労働・CPI collectorの検証後に検知を実行するようActionsを接続。収集失敗は品質通知として渡し、観測検証が落ちた場合は処理を停止する。候補検知とcoverageの差分もデータ変更としてcommit対象に含める。
- `docs/milestone-review-guide.md`、`docs/prompts/milestone-review.md`、`docs/notification-comparison.md`を追加し、方法論、運用手順、実装計画、README、データ辞書を更新。

### 検証・未完了

- Python tests: 62 passed。Ruffは初回で新規ファイルの長行を検出したため整形・修正し、再実行予定。
- GitHub-hosted runnerと公開PagesのPhase 6変更後確認、3画面幅のPlaywright、commit/push/deployはまだ。frontend Node modulesはネットワークに依存せずローカルキャッシュを使って検証する。
- 初回dry-run結果をレビュー前signalとして保存する処理は、最終検証・ワークフロー接続後に実行する。Issue作成、マイルストーン承認、外部通知は行わない。
- ルールはINFO/WATCHのみ。CPI 3%、IRENA decade-change 50%は探索設定であり、統計的有意性を表さない。METR公式系列は鮮度制約があり、AI単価の過去履歴・同等品質費用、比較可能な蓄電池費用、労働時間トレンドは観測不足。

### Phase 6 初回公開後の修正

- Commit `dfc9363503e3d2a8bbc8f2984c1f021692099fba`をmainへpush。Python/Ruff、signal dry-run、schema、既存データ検査はCI成功。Pages build/deployも成功。
- CIのfrontend Vitestが既存App.test fetch mockにsignal history/status/review応答がなく、配列応答をRadarBundleとして扱いRadarPreviewで例外となった。Node 24 lint/typecheckは成功。テストfixtureを空履歴・空coverage・空レビューの明示応答へ修正し、再CI/公開browser checkを行う。

### Phase 6 最終検証

- 初回commitのCI run [47478058022](https://github.com/aqua2848/abundance-observatory/actions/runs/47478058022)はfrontendの旧fetch mock不足で失敗、pipeline jobはsuccess。mockを修正した追補commit `80683b8bb62ff546550676b35ac7e0209a57bd8a`のCI run [47478206022](https://github.com/aqua2848/abundance-observatory/actions/runs/47478206022)はfrontend/pipeline両job success。
- Pages deploy run [47478206029](https://github.com/aqua2848/abundance-observatory/actions/runs/47478206029) success。
- 公開URL `https://aqua2848.github.io/abundance-observatory/` に対するChromium Playwright run [47478261019](https://github.com/aqua2848/abundance-observatory/actions/runs/47478261019) success。1440/768/390pxで全画面遷移、Radar表示・filter、再読込、横幅、テーマ、コンソール/Network errorを検証。各幅のscroll widthはviewportと一致し、console/network errorは0。初期表示は約2.13秒/1.53秒/1.55秒。スクリーンショットArtifact [15915635684](https://github.com/aqua2848/abundance-observatory/actions/runs/47478261019/artifacts/15915635684)（15.4 MB、2026-12-12まで保持）。
- ローカルcurlはDNS解決できなかったが、公開URLをbaseURLとするGitHub-hosted Playwrightが公開ページを実際に読み込み、全テスト成功。これを公開サイトの実環境確認とした。
- Phase 7は未承認案として計画書にのみ記載。Phase 4の編集レビュー待ち条件、未承認マイルストーン状態は変更していない。

## Phase 7 — 定期観測レポート・変化速度の観測（2026-12-05）

### Phase 6の実環境確認

- GitHub Actions read経由で既存実行を照合。`update-observations`相当の手動run 47394384593（job 145255895445）はMETR/MHLW/CPI取得、公式CPI CSV処理、正規化/schema/品質、snapshot検証に成功。差分なしでcommit/deployなし。ただしこれは現行のシグナル検知接続以前の実行で、定量更新からシグナル検知までの実環境E2E成功とはみなさない。
- `update-wdi` run 47380147403（job 145205753746）はWDI/Gini取得、検証、snapshot成功。差分なし、commit/deployなし。runは現行detector前のため同様に検知E2Eは未確認。
- 新規dispatchは接続ツールに実行機能がなく、cloneの`gh auth status`も認証無効。再認証を行わず保留。両workflowともGitHub Actions > 対象workflow > Run workflow > Branch `main` > Run workflowから手動実行し、成功後各stepに`Detect observation signals`を含むrunを確認する。
- 既存runには実測変更がなく、変更データによるcommit→push→Pages反映経路は未検証。no-diffで不要commitをしない条件はログとworkflowコードで確認。workflow内のsignal処理はcollector failureをdata-qualityとして区別し、観測失敗データを上書きしない設計。

### 実装・初回report

- `pipeline.monthly_report`、report/temporal schema、追記型`data/reports/YYYY-MM.json` revision envelope、時間分類イベントを追加。初期2026-12 reportは`baseline`、`in_progress`、`pending_review`、19 signal ID参照、10領域coverage、H1-H7、ボトルネック/シナリオの特定不能、データ品質と次回確認項目を保持。前月比較は利用不可で、変化ゼロとは扱わない。
- 既存19 signalは13件BASELINE、6件REVISION。長期LCOE低下は初回に見えた過去傾向であり、今月の低下ではない。評価日/モデル公開日/取得日など出典日時を分離し、イベント日や一般の公表日が不明な箇所はnull。加速・鈍化・反転を現データで判定していない。
- 重要signalは通知レベル、証拠、鮮度、比較可能性、レビュー状態を優先して表示。未レビューsignalを評価根拠として採用せず、H1-H7状態を自動変更しない。技術・社会側の直接比較、前月比較はデータが合わないため行わず、観測課題として提示。
- レポート画面、overview導線、月次workflow（毎月3日12:00 UTC、月初collectorの後、手動dry-run既定）、30分目標の月次レビュー手順/依頼templateを追加。Phase 4編集レビュー条件、pending milestone、ATI不可の状態は維持。
- Fresh milestone digest artifactの領域/情報源/重要度別内訳は実行環境から取得できず、このレポートではformal record 1件の範囲しか監査できない。候補キュー全体の偏りは未確認。
- データ検査で110件の観測レコードに`retrieved_at=2026-12-05T06:15:00Z`があり、作業環境の生成時刻（04:45Z前後）より未来だった。元データを改変せず品質警告としてレポートに明示し、この値をdata cutoffまたはNEW判定に使わない。今後の取得記録で原因を確認する必要がある。

### 検証・GitHub公開

- 初回report生成dry-run: `report_2026-12_e0c5f12ccf35a2380166`、baseline/in-progress、19 signal、10領域、観測141件参照。前月比較不可。2回目は同report_idで`changed=false`。初回の時間分類は13 BASELINE/6 REVISION。取得時刻110件が生成時刻より未来のため品質警告を記録し、cutoff/NEW判定から除外。
- pytest 70 passed、Ruff check passed。最終ソースcommit `58e0995d1ad2cee6d46ee00556fe57da4f39de1b`のCI run [47482358942](https://github.com/aqua2848/abundance-observatory/actions/runs/47482358942)でpipelineとfrontend両job success。Node 24 lint/typecheck/Vitest/buildを完了。
- 最初のCI run [47481413082](https://github.com/aqua2848/abundance-observatory/actions/runs/47481413082)は新規テストが同じ見出しと要約の複数一致を考慮せず失敗。assertionを複数一致対応に直し、比較不可の文言もUI表現に合わせて追補commit `4bef0663a178f93269a263728dcc1f111b40c91e`で再実行、全検査成功。
- Pages deploy run [47482358918](https://github.com/aqua2848/abundance-observatory/actions/runs/47482358918) success。公開URLに対する最終Playwright run [47482419024](https://github.com/aqua2848/abundance-observatory/actions/runs/47482419024) success。1440/768/390pxの3件pass、scroll widthは各viewportと同値、chart 2件、console error/failed requestは0。初期表示は2,204ms/1,751ms/1,804ms。Screenshots artifact [15916713072](https://github.com/aqua2848/abundance-observatory/actions/runs/47482419024/artifacts/15916713072) 15.5 MB、7日保持。
- 公開後の実データ差分によるcommit・再deployは未検証（既存collector runは差分なし）。Phase 6の現行signal検知込みcollector E2Eも未確認。Actions再実行が必要な場合はGitHub Actionsで`update-observations`と`update-wdi`を手動実行する。
- 月次workflowは未scheduled実行。毎月3日12:00 UTC（21:00 JST）に前月分を作成。暦月終了後の次回月次レポートは`monthly_final`（未レビュー・欠損あり得ることは別表示）、対象月中の速報は`preliminary`。初回2026-12 baselineは月中状態を維持。
- 前月レポートがある場合は観測値revision/値、signal追加・継続、評価状態、領域カバレッジ、最終取得時刻の差を比較する。Actionsのcollector成功/失敗履歴は未連携のため比較欄で未取得と明記する。
- 2026-12のレポートは`data/reports/2026-12.json`、時間分類履歴は`data/signals/temporal-classifications.json`。Issue作成、正式milestone承認、ATI算出、Phase 8着手はなし。Phase 4編集レビュー条件は変更していない。
- Python仮説評価/シグナル履歴はすべて未レビュー。月30分のレビュー目標は手順化したが、実所要時間はまだ測定していない。Fresh candidate Artifactの領域/情報源別偏りは未取得。

### Phase 7最終回帰修正（2026-12-05）

- 月次fingerprintに対象月の完了状態と候補レポート種別を含めた。初回2026-12 baselineは月中に維持し、月終了後の再生成では`monthly_final`を新revisionとして追加する。既存レポートを上書きしない。
- テストでbaseline→monthly_finalの移行、`supersedes_report_id`、再実行のno-op（revisionが増えない）を確認。`pytest`: 71 passed、`ruff check .`: passed。report envelope内の両revisionと時間分類Schemaを検証。月次dry-runは同じreport ID、`changed=false`。
- 同一観測入力ながらfingerprintの欠落項目を補う修正なので、修正版baselineをappend-only履歴へ追加した。既存baselineは保持。今回の時間分類履歴も未確認signalを承認扱いにせず、既存履歴へ追記した。
- 月終了後の確定版遷移修正commit `8fd25d0b9f42e16dc4638bd8f2dfb8bbbb6cf5a5`をpush。CI run [47483062715](https://github.com/aqua2848/abundance-observatory/actions/runs/47483062715)、Pages deploy [47483062721](https://github.com/aqua2848/abundance-observatory/actions/runs/47483062721)、公開ブラウザーrun [47483109222](https://github.com/aqua2848/abundance-observatory/actions/runs/47483109222)はすべてsuccess。3画面幅のスクリーンショットArtifact [15917216956](https://github.com/aqua2848/abundance-observatory/actions/runs/47483109222/artifacts/15917216956)（約14.8 MiB、7日保持）。
- 最終進捗記録commit `4b3a21f1d36ff9876ab6dbb6596c97d2a45dd1a6`でもCI [47483231904](https://github.com/aqua2848/abundance-observatory/actions/runs/47483231904)、Pages deploy [47483231853](https://github.com/aqua2848/abundance-observatory/actions/runs/47483231853)、公開Playwright [47483295101](https://github.com/aqua2848/abundance-observatory/actions/runs/47483295101)がsuccess。月次JSONの表示・各画面幅での横はみ出しなしを再確認した。
- 最終監査で既存時間分類履歴の19 signal中5件に、future-dated取得時刻を含みながら過去の実行が`NEW`と記録した履歴を確認。原イベントは削除せず保持し、現在の取得日時・締切条件に照らした`BASELINE`訂正イベント5件を`supersedes_event_id`付きで追記した。現在の最新状態は19 signal中13 BASELINE/6 REVISION、履歴総数29（訂正前イベントを含む）。同一クラスへ戻る分類訂正でも一意IDでappendできるよう修正。月次生成テストが本番の時間分類ファイルへ書かないようTEMPORAL_PATHも隔離した。全72テスト、Ruff成功。

## Phase 7.1 — 最終受入検証・運用移行（2026-12-05）

### 実環境E2E監査

- `update-observations` run [47484147887](https://github.com/aqua2848/abundance-observatory/actions/runs/47484147887)、対象SHA `14b276f9557b1a13f6a7ba0a96652595b9b22769`、success。METR/厚労省/総務省CSV取得、正規化、Schema/品質検査、snapshot検証、signal検知が実行された。データ差分なし、新規signal 0。ただし`rule-status.json`にcollector入力件数が記録され、不要commit `cb1069f`とdeploy dispatchが発生した。
- `update-wdi` run [47484203807](https://github.com/aqua2848/abundance-observatory/actions/runs/47484203807)、対象SHA `cb1069f...`、success。WDI 9件とGini 1件を取得、revision追加なし、snapshot検証とsignal検知成功、新規signal 0。IPv4 APIはHTTP 200、IPv6はrunner経路なし。観測差分はなく、collector outcome件数の変更だけを含むcommit `dbfe054`が作られた。Pages deploy run [47484226548](https://github.com/aqua2848/abundance-observatory/actions/runs/47484226548)はsuccess。
- `monthly-report` run [47484293571](https://github.com/aqua2848/abundance-observatory/actions/runs/47484293571)、対象SHA `dbfe054...`、success。dry-runで対象は前月`2026-11`、19 signals/10領域のpreview。保存・永続Schema検証・commit/deployはdry-run仕様でskipされ、新規reportは作成されていない。
- no-diff runでも`rule-status.json`に2件/3件と入力workflowごとの個数を保存する実装が不要変更の原因。失敗signalはrun IDをsignal IDのハッシュに含めるため、同一日の再実行でも重複作成される問題も確認した。

### 最小修正

- collector statusの評価要約をworkflow構成に依存しない固定値にした。個別失敗signalは実run IDを根拠として保持し、同一collector・同一日でsignal identityを安定化して重複防止。
- 更新系3 workflow（WDI、technology/labour、monthly report）のconcurrency groupを共有化し、mainへの同時pushを避ける。
- 期間終了済みのレポートを`monthly_final`として分類。初期対象月2026-12のみ月中の初回`baseline`を維持。
- 月次集計でMETR評価方式・成功確率・tasks/scaffold・モデルreleaseを別系列として保持。revisionをまとめた最新METRは112件（旧集計では1件にcollapse）。`latest_model_release_date`を専用表示し、通常の観測期間へ偽装しない。AI価格5レコードも各モデル・価格条件を区別してレポートに含める。
- カタログ上のMETRはmonthly Actions collectorにより自動対象とし、手動期限台帳から除外。自動14/手動12へ更新。
- future `retrieved_at`をcoverageの最新取得日時に使わない。既存の110 CPI日時は裏付けのある訂正日時が不明なため、履歴を保持したまま未解決の品質問題として扱う。

### 集計・履歴監査

- Phase 4.8 commit `a6ef43e`のJSON観測行数をgit履歴から再集計し、259=224 METR+35その他を確認。Phase 7 reportの141は140通常series-key（うち`not_collected`のreal-wage placeholderを含む）+METR 1行であり、保存record総数とは違う。またMETRを1行にcollapseしていた。現mainの保存行370、通常series latest 140、METR latest 112、合計252。値が有効な最新観測は通常139+METR112=251。価格台帳5件は観測JSON行には含めず別集計。
- `intelligence`はMETRと5件のAI価格記録、`science`と`production`は指標定義自体なし。労働統計の`real_wage_index`はperiod=`unknown`・`not_collected`のplaceholderが1件あり、実質賃金前年同月比は2026-09。METrの最新model release dateは2026-04-07で、別の観測期間がないため空期間は欠損ではなくデータ形式上の違い。
- 最新milestone Artifactはrun [47379942084](https://github.com/aqua2848/abundance-observatory/actions/runs/47379942084)、Artifact ID `15863723001`、2027-03-04期限。run logでpending 40、新規40、unknown 40、source errors 0、Issue job skippedを確認。Artifact本体はzipとして返り、現在の接続では読めず、領域/情報源/レビュー別内訳や差分は確認不能。90日保存期限と72/62件の既知履歴欠損は継続リスク。

### ローカルGit監査

- 作業は隔離clone `/tmp/abundance-phase6`（GitHub main `dbfe054`、監査開始時clean）で継続し、共有checkoutは変更しない。
- 共有checkout `/home/aqua/work/abundance-observatory`はbranch `main`、HEAD `41be1d949ad80db978ae76ec4df3ff35263f93af`。GitHub mainに対して40 commit behind/0 ahead。stagedなし、23 tracked modified、18 untracked paths。Phase 4.6〜4.8の作業ファイルが含まれるため破棄・一括commitしない。

### 検証・未完了確認

- Python/Ruff: `ruff check pipeline tests` passed、pytest 76 passed。synthetic changeのschema/snapshot/signal/一時bare remote push経路をtmp環境で1件pass。signal dry-runは実測入力から19候補を生成し、永続化しない。2026-11 report previewは`monthly_final`、changed=false。2026-12は月中baseline。
- observation schemaを全JSONごとに適切なschema（METRは専用schema）で検証、snapshot 9件を検証。最初の試行でMETRへ汎用schemaを適用したCLIは失敗したが、専用schemaで成功。データ問題ではない。
- Frontend lint/typecheckはlocal Node 18でpass。VitestはNode 18にない`node:util.styleText`を必要として起動失敗、Vite 8/Vitest 5の要求runtime未達。Node 24はGitHub Actionsで検証予定。Actionsでブラウザーを再実行し1440/768/390の表示を確認する。
- Pages上の本番観測データに差分がなかった。変更観測値からsnapshot/signal/commit/deployへ至る実データの公開経路は未検証。今回、合成値を本番観測データへ追加していない。隔離統合テストを行い、本番経路とは区別して結果を記録する。

### 運用基準・次の手順

- [`operations-baseline.md`](operations-baseline.md)にcommit、record/series数、10領域coverage、signals、仮説、月次report、candidate、既知日時問題、未検証経路を保存。
- [`operator-guide.md`](operator-guide.md)に月次collector、レポート、週次候補workflowのUTC/JST時刻、前月締切と`monthly_final`の意味、手動実行方法、既知の運用注意を追加。
- 変更差分の統合テスト、全CI、Pages公開、Playwrightの順で完了後にcommit/pushする。commit/pushはユーザー承認済みだが、確認されていないローカル変更は含めない。
- Phase 8には着手しない。運用開始可否はActionsとPagesの修正後runを確認してから判定する。

### 修正版公開・最終受入結果

- Commit [`be575ef`](https://github.com/aqua2848/abundance-observatory/commit/be575efd77000b70f7e1a560b6f544911cf5b605)をmainへpush。GitHub CI [47487105070](https://github.com/aqua2848/abundance-observatory/actions/runs/47487105070)はpipeline/frontend両job success。GitHub Pages deploy [47487105065](https://github.com/aqua2848/abundance-observatory/actions/runs/47487105065) success。
- 公開ブラウザーチェック [47487171704](https://github.com/aqua2848/abundance-observatory/actions/runs/47487171704) success。Playwright 3/3: 1440px初期表示1861ms、768px1397ms、390px1378ms。横幅overflowなし、チャート2個を検出、console error/failed requestなし。画面幅ごとの21 screenshot artifact [`15919345350`](https://github.com/aqua2848/abundance-observatory/actions/runs/47487171704/artifacts/15919345350) (約15.5MB、12/12期限)を保存。
- Pages URLへHTTP GET 200。公開JS 756,822 bytes、CSS 58,265 bytes。WDI/METR/価格/Radar履歴/レポートindexの公開JSONもすべて200。
- 更新後ローカル検証はRuff pass、pytest 77 passed、専用METR/通常観測Schemaとsnapshot 9件pass。未来取得日時をcoverageの最終取得時刻に使わない回帰テストを追加。2026-11のdeterministic report previewは`monthly_final`、19 signals、10 domains、`changed=false`。2026-12はbaseline/in-progress。
- 合成変更のisolated testはsnapshot/schema/signal/一時bare remoteへのcommit-pushを通過し、公開観測ファイルの内容が不変であることを確認。これはGitHub Pagesの変更データ反映確認の代替ではない。今回の実観測データはno-diffであり、本番差分経路は未検証。
- GitHub Actions dispatcherは使用できなかった。`gh auth status`は構成済みaccountのtoken invalidを返し、GitHub connectorにはworkflow dispatchのwrite toolがない。repo pushは既存Git credentialで成功した。従って、修正後collectorの実行によるno-diff/no-commit結果は未確認。CI単体テストではcollector outcome構成に依存しないrule evaluationを確認済み。
- 運用基準ファイルのHEADを修正版commitへ更新。Phase 4.8の編集レビュー状態やpending milestone承認は変更していない。Phase 8にも着手していない。

## 2026-12-05 — Phase 7.1最終受入・Abundance Observatory v1.0運用開始

### 最終collector確認

- `Update technology and Japan labour observations` run [47488247600](https://github.com/aqua2848/abundance-observatory/actions/runs/47488247600) は成功。対象commit `e43663740048572f3f87fd1fdbbfe82709b2dfd2`。METR/MHLWの追加0、CPI公式CSVの検証成功・revision追加0。観測Schema（METR 224、労働7、CPI 115）とsnapshot（10件）の検証成功。2026-12の設定hash snapshotを追加し、signal検知は新規0。
- 同runは観測値差分ではないものの、METR自動更新設定のsnapshotとcollector運用状態の変化を`rule-status.json`へ記録したためcommitが必要だった。手動更新対象13→12、collector failure評価2→0。commit `c422299fef1a35da26106d5a7215b091d109ac50`、Pages deploy run [47488273712](https://github.com/aqua2848/abundance-observatory/actions/runs/47488273712) 成功。
- `Update WDI observations` run [47488384465](https://github.com/aqua2848/abundance-observatory/actions/runs/47488384465) は成功。c422299上でWDI 9件、Gini 1件を取得し、正規化・Schema/品質・snapshot・signal検知成功。revision/signal追加なし。IPv4 HTTP 200、IPv6 runner経路なし。データ・snapshot・signal・rule-statusに差分がなく、commit/deployを行わなかった。
- 月次レポートworkflowはこの最終受入run群では実行していない。既存の2026-11 baseline dry-run記録と混同しない。

### 正式作業環境と運用状態

- `/home/aqua/work/abundance-observatory-main`にGitHub mainをclone。remoteは`https://github.com/aqua2848/abundance-observatory.git`、main/HEAD/origin-mainはc422299で一致しclean。従来の共有checkoutは変更・削除せず保持。
- Python 3.12.3 / uv 0.13.7を確認。ローカルNode 18.19.1はNode 24 LTS要件を満たさず、環境変更なし。GitHub CLI保存認証は無効で、再設定なし。
- Phase 7.1を完了し、2026-12-05 JSTをAbundance Observatory v1.0の継続運用開始日として記録。Git tag/Releaseは作成しない。Pages: https://aqua2848.github.io/abundance-observatory/
- 運用基準: 26指標定義（自動14/手動12）、保存観測370、系列レコード252、最新有効251、AI価格台帳5、signal 19、H1〜H7はすべて未レビュー`insufficient_evidence`。2026-12 reportは未レビューbaseline。候補は最新取得可能Artifactで40件・importance unknown 40、Issue作成なし。
- Phase 4の編集レビュー完了条件は維持し、未承認マイルストーンは承認済みへ変更していない。ATIは算出不可。

### 継続管理する既知課題

- CPI 110件の未来`retrieved_at`の由来は未確定。根拠がなく訂正しない。鮮度評価から除外する対策は実装済み。
- 実データ変更がないため、実変更を本番Pagesへ反映する全経路は未検証。隔離統合テストは成功済み。
- milestone 72/62件の過去履歴差、90日Artifact期限、重要度評価・情報源/領域偏り、編集レビュー未完了を維持管理。
- collector実行履歴の永続化、手動更新期限、月次レビュー時間測定は継続課題。
- 科学、製造/物流/農業、ロボット商用稼働、AI価格履歴、AI能力鮮度、日本IT雇用、必要生活労働時間は将来の観測拡充候補。
- 次回予定: milestone digest 2026-12-07 17:30 JST、WDI 2027-01-01 16:20 JST、technology/labour 2027-01-01 18:00 JST、2026-12月次report 2027-01-03 21:00 JST。

### 文書更新と検証

- README、運用ベースライン、operator guideにv1.0の状態、最終run、正式clone、残課題、次回予定を反映。Phase 8や新規機能には着手していない。
- 文書commit `0b901dffb816728728ed8cb3456c8d7563252936`のCI run [47489122282](https://github.com/aqua2848/abundance-observatory/actions/runs/47489122282)、Pages deploy run [47489122416](https://github.com/aqua2848/abundance-observatory/actions/runs/47489122416)、実サイトのPlaywright run [47489175931](https://github.com/aqua2848/abundance-observatory/actions/runs/47489175931)はいずれもsuccess。browser workflowはNode 24、依存install、Chromium、E2E、Artifact保存まで成功した。ローカル環境ではNode 18のためNode品質コマンドを実行せず、GitHub-hosted CIを確認した。

## 2026-12-06 — Phase 8A Historical Backfill 方法論・情報源調査

### 範囲と既存運用

- Phase 8Aのみ実施。正式作業clone `/home/aqua/work/abundance-observatory-main` は開始時点で`HEAD == origin/main == f4dd2f3cce1152320573b356abe8d2e31ffe4c83`、clean。旧共有checkoutは読み取り専用のままとし、変更していない。
- 既存26指標、10観測領域、T/E/S、H1〜H7、観測・revision/snapshot・signal・仮説評価・月次reportと方法論を監査。過去データ用namespace/schema、as-of eligibility、観測モードは未実装。現行観測・snapshot・reportは変更せず、collector、workflow、公開dataも変更していない。
- 実装案は現行v1.0のdata pathから分離し、過去情報を既存のリアルタイム系列/ATIへ混在させない方針。Phase 8B以降は未着手であり、本記録後も別途承認が必要。

### 調査成果と制約

- `docs/historical-backfill-methodology.md`、`docs/historical-source-audit.md`、`docs/historical-backfill-pilot-evidence.md`、`docs/historical-backfill-plan.md`を作成。過去基準日と出来事日・統計対象期間・初回公表・版公開・利用可能・今回取得・再構成日時を分離し、PIT、改訂済み過去分析、後年評価を別modeとする案を記録した。
- 既存26 indicatorごとの過去範囲・頻度・改訂/vintage・配布条件・比較性・分類を棚卸し。WDI、Giniなど現行APIが返す長期系列は過去vintageと同一ではなく主にC。METRの後年benchmarkはD。CPI/MHLWの当時公表資料が固定できるpointはPIT候補だが、現行接続系列やbenchmark改訂値を当時既知値に代用しない。AI価格、IFRロボット詳細などは過去版/条件の確証に制約がある。
- 公式sourceの少量ライブ取得をローカルから試行したが、World Bank API、ILOSTAT、METR GitHubいずれもHTTP前にローカル実行環境のDNS名前解決で失敗。これは上流サービス障害ではない。接続済みの情報調査で公式HTML/PDF・規約ページを限定閲覧したが、raw API/CSVの直接取得、ファイルbyte確認、再配布用fixture作成はしていない。公開データをrepositoryへコピーしていない。
- 5基準日（2010/2015/2020/2022/2025年末）について技術、経済・社会、制約/反証を含む公式資料候補を限定調査。PIT確定資料として登録せず、各候補のpublication granularity、版固定、当時の利用可能性の未確認点を記録した。正式milestone、historical observation、仮説評価は作成していない。
- 当時資料のデジタル保存状況、英語/大規模機関の偏り、生存者バイアス、後年のLLM内部知識、source editionの欠落を主要リスクとして整理。JANA等からの入力はclaimごとにsource/version/date、counterevidence、mode、eligibility根拠等を含む構造化evidence packetが必要との案。
- 2010年までの遡及は一部macro/statistical/energy領域なら可能性があるが、全26指標の当時vintageや全領域の同密度再現は現実的でない。5時点pilotは手法/レビュー工数を検証する価値がある。39時点はreport shellsとしては可能でも、証拠密度の均一性や等間隔seriesを意味せず、pilot評価後に対象範囲を再判断する。
- 基本生活維持労働時間の過去算出は、家計basket・世帯構成・地域・税/給付後所得・実労働時間の母集団と期間を揃えられる証拠が未確認のため、算出不可を維持する。

### 検証・判断

- 調査資料は設計文書のみ。v1.0の定期運用、data、workflow、Pagesを変更しない。5時点のサンプルは方法論確認用であり、公式評価ではない。
- 文書差分は`git diff --check`成功。READMEのPython検証は正式cloneが実行環境上read-onlyのため`.venv`を`/tmp`へ分離して再試行したが、依存wheel取得時にPyPI DNSが失敗し、ruff/pytest/schema/milestone/snapshot CLIはローカル実行未完了。Python/Node環境やGitHub CLI認証は変更していない。
- 文書5ファイルのみcommit [07fec71](https://github.com/aqua2848/abundance-observatory/commit/07fec71cffb64245a470066c985ef29229a2f6e2)し、`main`へpush。GitHub CI run [47603906220](https://github.com/aqua2848/abundance-observatory/actions/runs/47603906220) success、Pages deploy run [47603905902](https://github.com/aqua2848/abundance-observatory/actions/runs/47603905902) success。コード/データ変更がないため、機能E2Eは本Phaseの検証対象外。
- **Phase 8A判定:** 方法論・調査・計画の成果を提示。5時点のPIT適格性を確定したものではない。Phase 8Bへは自動移行せず、ユーザー承認待ち。

## 2026-12-06 — Phase 8B Historical data model・packet validator

### 実装

- Phase 8B承認後、正式cloneが`main`/`origin/main`一致・cleanであることを再確認。旧共有checkout、v1.0のobservations、snapshots、signals、monthly reports、collector、定期workflow、frontendには変更を加えていない。
- `schemas/historical/`にpacket、store、historical report、review eventのDraft 2020-12 Schemaを追加。source/source version、claim evidence、定量観測、milestone candidate、historical H1-H7 assessment/report、review status、mode/vintage/版/日時/参照を分けた。synthetic fixtureのみ`tests/fixtures/historical/`にあり、本番historical namespaceは作成・投入していない。
- `pipeline/historical.py`に`validate-packet`, `check-eligibility`, `import-packet --dry-run/--output-dir`, `validate-report --store`, `validate-store`を実装。外部URLはfetchしない。JSON重複key、サイズ・件数、http(s) scheme/credential、timezone、参照、ID衝突、PIT mode/statusの不一致、許可しないoutput pathを検査。importは全packet/store検証後に単一JSONへatomic replaceし、時計情報を除くfingerprintで同一内容をno-op、同一IDの異内容をcollisionにする。既存real-time observation path/その親への出力は拒否。
- 日時は`datetime/date/month/year/unknown`の粒度を保持。date-only cutoff当日は`uncertain`、date-timeはcutoff timezoneへ変換。後年改訂・後年評価は保存可能だがPITでは不適格。後年archive captureだけは当時のavailability証拠にしない。複数証拠のうち不適格なものがある場合、適格な個々のevidenceは保持し、合成claimはレビューまでuncertain。
- JANA向け最終packet仕様、取込/検証ガイド、調査promptを追加。`docs/historical-backfill-plan.md`と本progressを更新。

### 検証

- 新規合成テストを含む全Python tests: **118 passed**。Ruff: **All checks passed**。歴史packet Schema/validator/eligibility/CLI dry-run、README記載の観測・milestone・snapshot Schema検証、既存signals dry-runと2026-12 report dry-runも成功。dry-runは合成fixtureのみで、本番データに書いていない。
- Snapshot生成のappend commandは既存記録を変える可能性があるためローカルでは実行せず、push後CI上でのみ確認する。フロントエンドコード変更なし。GitHub-hosted CIでNode 24 frontend checksも実行する。
- 新規schema JSON parseとPython compile成功。作業中のローカルPython環境と仮想環境は`/tmp`のみ使用。

### Phase 8C取得環境の確認

- 今回のローカル環境はWSL2。`/etc/resolv.conf`はnameserver `10.255.255.254`、`getent hosts`はWorld Bank/統計局/PyPIの名前を返さず、World Bank `curl`はHTTP開始前に`Could not resolve host`で終了。DNSより後のTCP/TLS/HTTP状態、原因がCodex sandboxかWSL host resolverか、独立WSL経路の挙動は未確認。設定変更は行っていない。
- 既存GitHub-hosted collectorの履歴を確認。WDI run [47488384465](https://github.com/aqua2848/abundance-observatory/actions/runs/47488384465)はDNS diagnosis、WDI/Gini取得、schema/snapshot/signal検知各step success。Technology/Labour run [47488247600](https://github.com/aqua2848/abundance-observatory/actions/runs/47488247600)はMETR、MHLW、公式CPI CSV取得、正規化・Schema/snapshot/signal各step success。これは2026-12-05時点のrunner経路実績であり、今回のsandbox DNS成功ではない。認証/サービス障害の証拠なし。新workflow/外部接続サービスは追加していない。

### 状態・未完了

- 合成fixtureで一時directoryへのimport/no-op/store validationを確認。実際のhistorical dataは取り込んでいない。レビューeventの記録Schemaはあるが、review承認を書き込むCLI/UIは用意していない。assessment/report生成・UI・public deployment連携も未実装。
- 初回push `ac76b3aa80fc55e992c532e57b1c53176b3c232b`のCI run [47607168299](https://github.com/aqua2848/abundance-observatory/actions/runs/47607168299)ではRuffとfrontend jobは成功したが、pytest 2件が失敗した。テストがローカル絶対パス`/home/aqua/...`を固定し、GitHub runner上のcheckout pathと異なったため。実装のROOT基準path guardに合わせ、テストを現在のrepo rootからパス生成するよう修正した。Pages run [47607168301](https://github.com/aqua2848/abundance-observatory/actions/runs/47607168301)のbuild/deploy自体は成功した。
- path test修正commit `3ace003b04beaf985b19dd96cdcb623706ba9e76`ではCI run [47607282645](https://github.com/aqua2848/abundance-observatory/actions/runs/47607282645)のpipeline/frontend両job成功（Ruff、118 pytest、既存signals/monthly/schema/snapshot検査、Node 24 lint/typecheck/Vitest/build）。Pages run [47607282592](https://github.com/aqua2848/abundance-observatory/actions/runs/47607282592)のbuild/deploy成功。続くPlaywright公開サイトrun [47607342374](https://github.com/aqua2848/abundance-observatory/actions/runs/47607342374)も成功し、Artifact `public-site-browser-screenshots`（7日保持）を保存した。初回runner固有テスト不一致はrepo-root基準のfixture pathで解消。ブラウザー確認は公開site E2E workflowであり、Phase 8BにUI変更はない。
- CIで`pipeline.snapshot`がrunnerの一時checkout上で成功した。ローカルの本番dataにはsnapshot追記していない。実データによるhistorical取得・取込は行っていない。
- **Phase 8Bは完了。Phase 8C以降は未着手で、別途ユーザー承認が必要。**

## 2026-12-06 — Phase 8C-2R JANAレビュー反映（非公開historical revision）

### 変更と判断

- JANAのWARNINGを受け、`evidence_relation`（支持/反証/背景）、`evidence_strength`（確からしさ）、`maturity`（個別成果の実装成熟度）と、仮説別の根拠直接性（`direct`/`indirect`/`contextual`）を別属性として整理。Evidence packet schemaに任意・後方互換の`hypothesis_evidence_links`を追加し、report assessmentに任意の根拠link/理由を追加した。旧packet/reportの必須項目は変えていない。
- Historical CLIはdirectnessリンクの仮説参照・一意性・宣言済み仮説のcoverageを確認し、reportのevidence linkがpacketのdirectnessとrelationに一致するか検証する。単なる`mixed`を避け、同一仮説に対する比較可能で意味のある対立根拠がない場合は`insufficient_evidence`を優先する。
- Historical methodologyへ技術実現性、実用化、普及、労働投入、単位供給費用、生活者負担、成果分配、必要労働時間、雇用と保障の結びつきの9観点を追記。順序・因果・スコアを意味せず、欠測を前段から推論しない。
- 2022年レポートの新しい未レビューrevisionではH1 `early_signal`（Copilotの限定実験のみ）、H2 `insufficient_evidence`、H3 `mixed`（LCOE費用側と市場危機の別尺度。直接比較不可）、H4/H5/H6/H7 `insufficient_evidence`。H4は技術能力・食料・貿易・医療を総供給の同一指標として合算せず、H5は臨時給付/雇用を生産性益の広範分配根拠としない。既存live仮説評価は不変。
- ChatGPT現行ページに後年の編集表示があり、2022年版を固定できないためuncertainを維持。Copilot研究の95人・単一JavaScript HTTP server課題・78%対70%完了・55%短縮と発行主体を明記し、maturityをresearchへ下げverificationをreportedとした。AlphaFoldの200m超は予測構造数と明記。IFR設置数/稼働stockを区別。NIFは標的2.05 MJ→核融合3.15 MJで、施設全体電力や商用発電ではないと明記。IRENAは2021実質USD/kWh・世界加重平均新規案件・page 15を確認したがPDF本体の直接取得は引き続き未確認。ILOの2022年前半対象・高所得52か国集計の差分を分離。保存済み当時PDFからCPI/MHLW/LFS値を再抽出した。
- PIT適格性は変更していない。12月CPI、MHLW年確報、UNIDO Q3のcutoff後公表値は引き続き除外。全recordは`unreviewed`。旧packet/report/storeとraw資料は保持し、新run `phase-8c2r/20261206T073100Z`へappend-onlyで保存している。

### 検証・未完了

- 既存packet・新revisionのSchema検証、Historical CLI packet/store/report検証、冪等性、Ruff、**122 pytest**が成功。再検証時のimportは`no_change`, `writes=0`。PIT適格性とレビュー状態の差分なし。
- コード/schema/方法論/test/progress変更はあり。live観測データ、公開画面、collector、定期workflow、本番historical storeは変更していない。commit `79528aeff19525a8d0b953cf5ceb952d9c545db2`をpushし、CI run [47624148033](https://github.com/aqua2848/abundance-observatory/actions/runs/47624148033)のpipeline/frontend両job成功、Pages run [47624147990](https://github.com/aqua2848/abundance-observatory/actions/runs/47624147990)のbuild/deploy成功を確認。Pages runには既存`upload-artifact`のNode.js 20非推奨警告あり。公開historical結果は登録・公開しない。
- ChatGPT当時版は確定できない。IRENA本体PDFは直接取得できず、公式publication entryとPDF検索可能箇所に依存。H1・H3も広い社会仮説の成立を意味しない。全結果はJANA/人間レビュー待ち。
- **Phase 8C-3には着手しない。レビューと別途承認待ち。**

## 2026-12-06 — Phase 8C-3 4時点Historical PITパイロット（未レビュー）

### 実施範囲・結果

- 2010-12-31、2015-12-31、2020-12-31、2025-12-31の4時点を独立した`point_in_time_reconstruction` runとして生成。2022-12-31 revision 2は別runのまま維持し、統合・年代間比較は行っていない。
- 選択した最終runはそれぞれ`2010/20261206T080540.228678Z`、`2015/20261206T080256.259089Z`、`2020/20261206T080319.554558Z`、`2025/20261206T080856.816615Z`。非公開領域`/home/aqua/data/abundance-observatory/historical/phase-8c3/`にpacket、隔離store、JSON/Markdown report、evidence index、取得manifest、raw取得物、ログ、SHA256SUMSを保存。全recordは`unreviewed`で、本番store・公開サイトには取り込んでいない。
- 4時点合計でsource 23件、evidence 26件（eligible 24、uncertain 1、ineligible 1）、定量レコード11件、milestone candidate 7件。直接HTTP取得は23 URL中19成功。これは限定検索の取得状況であり、進展度・領域カバレッジの十分性を表さない。
- 2010のILO Social Security Reportは正確な公表日を確認できなかったため、暫定的に付けていた日付を訂正した別runで`uncertain`とした。旧runは保持し、選択runから除外。2025年JILPT速報値も公式ページを再確認し、実質賃金のデフレーター区分を原資料に合わせた独立runを作成。具体的な未レビュー値は非公開review packet内に限定し、誤記を含む旧runは保持して選択runから除外。
- 最終選択run内に未レビューreport revision 2を追記し、波及9段階をEvidence IDと観測範囲に結び付けた。初期Markdownの単純な領域ベース割当は実証のない段階を限定的証拠と読ませるため、旧版を残してsupersedeした。各report-r2はHistorical CLIのreport/store参照検証に成功。
- 2015 IRENA PDFはHTTP 502、2025 IRENA PDFは12 MiB上限で取得を停止、OECD 2025ページはHTTP 403。これらの根拠は取得・内容確認上の制約を保持し、ダウンロード済み原資料と同等に扱わない。2015 IFR 2015年導入数は2016年公表のためPIT不適格として除外。
- 10正式領域は全て対象としたが、各runで実証できた領域は限定的。知的労働・エネルギーの間接的兆候を除き、H1〜H7は主に`insufficient_evidence`。2022 revision 2の評価を転用せず、正式live評価も変更していない。基本生活維持労働時間は整合した家計basket・税給付後所得・同一母集団の労働時間がないため算出不可。

### 検証・制約

- 4選択runすべてでpacket / eligibility / isolated store / report Schema検証、同一packet再取込no-op、run SHA256SUMS検証を確認。2022-12-31 revision 2のpacket/store/reportも引き続きvalid。live観測・collector・workflow・公開画面への書込みなし。
- Ruff、122 pytest、live observation schema、milestone schema、snapshot schemaの検証に成功。`uv run`はsandboxから`~/.cache/uv`へ一時書込みできず失敗したため、既存`.venv`の直接実行へ切替。Frontend testはrepo rootにpackage.jsonがなく実行不能、`frontend/node_modules`もなく依存導入は行っていない。コード/UI変更なしのためPages deployなし。Node 18を確認したが変更なし。
- 失敗した試行runは8件を非公開領域に保持。正常完了run以外を選択報告に含めない。正確な検索クエリの機械記録と検索範囲は不十分で、英語・国際機関・公開webページに偏りがある。eligibleは時間的適格性だけを示し、主張の正確性を承認しない。
- JANA用集約物：`jana-review-phase-8c3.md`（各時点の波及9段階を追加）、`phase-8c3-evidence-index.csv`（43行、仮説link単位）、`phase-8c3-run-summary.json`（report revision 2を選択）。全て同じ非公開historical領域に保存し、集約ファイルSHA256SUMSを作成。Phase 8C-3のraw資料・packet・reportを公開Gitへ登録していない。
- Phase 8C-3に伴うliveコード・データ・workflowの変更なし。公開用の進捗記録のみを更新。Phase 8C-4は未着手。JANA・ユーザーのレビュー待ち。

## 2026-12-06 — Phase 8C-3R-2 共通定量指標・取得元選定

### 実施内容

- 開始時点は`main`/`origin/main`とも`93e7533d2cffd00e8fcfaf28d9a506033a85ae6f`、worktree clean。`config/indicators.json`を実査し、live指標定義26件を確認。formal 10 domainsのうちlive定義は8 IDsに存在し、`science`と`production`は未定義。live定義・観測値・collector・workflowは変更していない。
- 定量的定点観測と定性的event観測を分離した補完設計を作成。既存leading/outcome/contextualは維持し、Core/Driver/Contextは選定優先度の文書上の提案に限定。ATI weight・score・schema fieldではない。
- 既存26件と追加候補28件、合計54 series candidate rowsを`docs/historical-indicator-catalog.csv`に整理。候補は地域/定義/単位がひとつのseries contractになるよう記録。最小実用セットは19系列の提案であり採択済みではない。セット数を達成するためのproxy採用はしていない。
- 公式source trial: WDI Japan life-expectancyのAPI応答を2要素JSONとしてparseし2020観測行1件を確認（APIのcurrent vintageでありPIT値ではない）。WHO GHO ODataは1 rowのJSONを確認。UNIDO INDSTAT Rev.4はcurrent `INDSTAT 2026` dataset metadataをJSONとして取得。統計局CPI pageはHTML 200 / Shift_JIS宣言で取得。UIS bulk pageはHTML取得。OECD dataflow APIはJSON 200だが64KiB上限を超え本文保存なし、特定flow試験はHTTP 500。ILOSTAT page 403/API query 400。FAOSTAT unauthenticated query 401（token/accountなし）。IFR product page HTML取得、詳細DBは有料可能性ありとして採用しない。MHLW official pageは公表時速報/確報と改訂注意を確認したが新ファイルは取得していない。
- 調査試験はAPI availability / response format / sample record existenceを示すのみ。時点別PIT vintage、全期間系列、利用条件、claim内容の独立検証を完了した意味ではない。大容量データ・有料アクセス・登録・制限回避なし。
- 5基準日についてPIT vintage確認とcurrent retrospective series availabilityを別列で整理。PITで当時版未確認なら未確認とし、現在APIの過去値を当時版へ昇格しない。必要労働時間は税・給付・net earningsに応じた世帯resource constraintとして設計案を記載したが、数値・モデル世帯選定なし。
- 非公開調査run `20261206T095757Z`に小規模source responses/manifest/headers/hashを保存。public docsに大容量・非公開dataは含めない。

### 成果文書

- [`historical-indicator-selection.md`](historical-indicator-selection.md)
- [`historical-indicator-catalog.md`](historical-indicator-catalog.md) / [CSV](historical-indicator-catalog.csv)
- [`historical-indicator-source-audit.md`](historical-indicator-source-audit.md)
- [`historical-necessary-labor-time-design.md`](historical-necessary-labor-time-design.md)
- [`historical-backfill-plan.md`](historical-backfill-plan.md) Phase 8C-3R-2追記

### 未解決・次の承認待ち

- PITに必要な版別公開日時・発表値は指標/sourceごとに検証が必要。現行APIが過去値を返しても過去vintageを証明しない。
- FAOSTAT token-protected endpointの代わりに利用可能な公開downloadの小規模テスト、OECD/ILOSTATの正確なflow/series ID検証、IFRの無償代替、利用条件のファイル別確認が必要。
- Japan model household（単身/成人2人/子ども世帯、賃貸/持家、地域）とneeds standardはユーザー承認待ち。
- 8C-3R-3のseries acquisition、5時点共通実測収集、8C-3R-4改訂統計再評価は未着手。JANA/ユーザーの指標選定レビューと別承認を待つ。
- 非公開run pathは`/home/aqua/data/abundance-observatory/historical/phase-8c3r2/20261206T095757Z/`。全成果物にSHA256SUMSを生成後、Gitに非公開rawデータを追加しない。
# 2026-12-06 — Phase 8C-3R-3 共通指標取得・欠測領域調査

- 開始時HEADは`d671bbe806a828e60847e9da0ab3e56e5c8fb4fc`、`origin/main`同一、worktree clean。既存live観測ファイルのSHA256を取得前に記録した。既存歴史runの保全確認を継続し、今回も既存packet/store/reportsを編集しない。
- R2カタログの不整合を新revisionとして整理。CSV実数は60行＝既存26 ID＋新候補34 series（旧R2 CSVは`docs/historical-indicator-catalog-r2.csv`に保持）。複合候補をAI task time/quality/completion、robot operational stock/density、median income/poverty、food production/yield、pre/post-transfer Giniに分割し、`legacy_candidate_id`で対応保持。signal_roleはleading/outcome/contextualの既存enumに統一。`scripts/validate_historical_indicator_catalog.py`を追加。
- 実取得: World Bank WDIの20 country-series requests（2010–2025、JPN/WLD）。16件が有効JSON、219 numeric rows、37 null rows。UHC (`SH.UHC.SRVS.CV.XD`)とagriculture value-added per worker (`EA.PRD.AGRI.KD`)は両地域ともHTTP 200 JSON内のdeleted/archived API errorで取得失敗。current vintage lastupdated 2026-11-11。全てretrospective_revisedでPITに使用しない。
- Statistics Bureau公式2020-base CPI national CSVを取得（537,956 bytes、HTTP 200 application/octet-stream、CP932、SHA256記録）。2020-01〜2025-12のAll items/Food 144値を抽出。source versionの公表日不明、2026-11-19 Last-Modified。利用条件は今回未確認のため原CSV・値・packetは非公開。
- `wdi-retrospective-pilot.json`（16 source/version/evidence、256 annual rows、219 non-null/37 null）と`cpi-retrospective-pilot.json`（1 source/version/evidence、144 monthly values）を正式Historical packet Schemaで検証。Eligibility結果はそれぞれ全272件、145件がmodeによるRETROSPECTIVE_REVISION/ineligibleで、PITと改訂系列の分離を確認。dry-run後の隔離store import、validate-store、再import no-op成功。結合storeは17 packets/source versions/evidence（2 packets）および400 observation rows。全unreviewed。
- 非公開run: `/home/aqua/data/abundance-observatory/historical/phase-8c3r3/20261206T103946Z/`。raw JSON/CSV、header/取得manifest、packets、series CSV、store、CPI packet生成script、カタログchecker、validation logsを保管。WDI packetはsession内取得scriptで生成したがその取得generatorのrun内コピーはない。再現には保存したraw WDI JSONとpacket・manifestを使用でき、次回実行前に永続化済みgeneratorを整備する。R2 run・既存live observationは更新しない。
- 5 cutoffの新規PIT値は未取得。2022 CPI・MHLWのdated PIT recordsは8C-2R既存packetを参照するのみで、上書きしていない。2020-base current CPI CSVの2022-12はcutoff後公表のため2022 PITに入れない。個別の未レビュー値はprivate review packet内に限定。
- 取得制約: OECD/ILOSTAT/FAOSTAT/UNIDO/IFR/UISの前run結果を引き継ぎ、制限回避・新規登録なし。科学・production候補はWDI R&Dが取得された一方、農業value-added indicatorはAPI archived、製造・物流は値取得なし。技術指標はMETR/AI価格/IRENA/roboticsの既存live記録を候補として再利用可能性を確認するに留まり、新規長期series取得なし。
- 必要労働時間は計算せず、家計バスケット、地域・世帯特性、税・保険・給付、非労働所得、同一母集団の手取り時給が不足。モデル世帯未確定を維持。
- 検証: direct `.venv/bin/pytest -q` 127 passed、`.venv/bin/ruff check pipeline tests scripts/validate_historical_indicator_catalog.py` passed。catalog checkerは60 rows（既存26・新規34）とrole enumを確認。live observation（mvp 0、WDI 9、Japan labor 7）、milestone 1、snapshot 10件のschema検証とsnapshot checkに成功。signals dry-run成功、2026-12 monthly report dry-runは`changed:false`。既存live observation 9ファイルの取得前後SHA256一致、選択済みPhase 8C-2/3R1/3R2/3の既存manifest SHA256検証、Historical packet/store・冪等性・`git diff --check`に成功。`uv run`はuv cache lockのread-only filesystemにより起動失敗したため、既存`.venv`の直接実行で代替。UI変更なしのためブラウザーテストは対象外。
- 次段階8C-3R-4（PITと改訂統計の再評価）は未着手。JANA/userの8C-3R-3指標・データ取得レビューおよび別承認待ち。
# 2026-12-06 — Phase 8C-3R-3C AI・ロボット・エネルギー技術観測（未レビュー）

### 調査結果

- 開始時HEADは`eace691fc29b737bfd65bd00ee776002321c32a5`で`origin/main`と一致し、worktreeはclean。既存live観測値、定期workflow、公開UI、仮説評価は変更していない。
- 新しい非公開run `/home/aqua/data/abundance-observatory/historical/phase-8c3r3c/20261206T115419Z/`に3 packet（2022 PIT、2025 PIT、2026 retrospective evaluation）、隔離store、raw、取得・生成スクリプト、WDI再構築物、レビュー用集約物、ログ、SHA256SUMSを保存。全レコードは`unreviewed`。
- 2022年のGitHub Copilot公式告知は個人向け月額USD 10・年額USD 100を明記。2023年3月のGPT-4公式告知はprompt USD 0.03/1,000 tokens、completion USD 0.06/1,000 tokensを明記。別商品・別課金単位の価格点であり、品質調整・業務完了費用・生産性系列へは接続していない。
- IFR 2025公式HTML発表は2024年の産業用ロボット年間設置を約542,000台と報告。丸めた年間flowとして保存し、stock・密度・人間の労働削減とは区別。IFR詳細統計の有料製品は取得せず、4MB上限を超えるExecutive Summary PDFの応答は部分取得として採用しなかった。
- IRENA 2024年報告の公式summary PDF（2,593,567 bytes、PDF signature、SHA-256確認）を取得。既存liveの8観測（2010/2024の太陽光・陸上風力・洋上風力LCOEおよび蓄電費用）を元IDのままレビューindexへ再参照し、packet/storeへ二重登録していない。LCOEは新設発電案件のglobal weighted averageで小売料金ではない。通貨基準年はUSD 2024。蓄電費用の技術・システム境界および2010値の推定方法を要レビューとする。
- 既存METR TH1.0 132行・TH1.1 92行（revision行を含む）は既存ID参照に留め、評価日nullのためPIT能力値には使わず`retrospective_evaluation`として扱った。TH1.0/1.1は接続していない。METR Q4 2026 HTMLとlinked JSONは別source versionとして保存。公式記事はTH2を36 tasks/12 familiesと説明し、JSONは250 task-score rows中81行がTH2 labelだがmodel IDを持たないため、モデル別time-horizon値へ変換していない。
- Phase 8C-2のCopilot限定課題研究（95人、単一JavaScript HTTP server課題）は旧Evidence IDを参照し、重複登録していない。職種全体の労働削減へ外挿しない。
- 新規定量観測5件（Copilot価格2、GPT-4 input/output価格2、IFR設置flow1）と既存record参照を合わせたJANA indexは240行。ここに既存METR 224点、IRENA 8点、METI生産1点、Copilot研究1件、METRデータ構造メモ1件を含み、重複登録しない。H1〜H7は再評価していない。

### WDI再現性・検証

- WDI raw 16ファイルのみを使う新規offline rebuild scriptで256行を再構築。indicator series、地域、年、値/nullが既存packetと256/256一致し、null 37件を保持。API rawの`unit`は空欄で、単位/source version/modeは既存packet metadataを再利用したことを明示。
- 旧WDI index 256行は保持し、private R2 index 256行を新規作成。個々の観測の`publication_date`はunknown、API `lastupdated=2026-11-11`はdataset vintage metadataとして別列に記録。`lastupdated`を統計の公表日とみなさない。
- 新規3 packetはすべてSchema/eligibility/dry-run/import/store検証に成功。eligibleは2022/2025 PIT記録、METR 2026評価は`RETROSPECTIVE_BENCHMARK`でPIT不適格。全3件の再取込は`no_change`, writes 0でstore hash不変。
- Phase 8C-3Bの既存5 packetを新しい隔離storeに各1回取込後、再取込は5/5 `no_change`, writes 0。隔離store検証成功、前後SHA256一致。
- 過去runの48 SHA256SUMS、計1,106ファイルを再検証し全件成功。live observation JSONの取得前・取得後SHA256一致。今回のprivate runは最終SHA256SUMSを作成。
- Ruff成功、pytest 127件成功、一般Observation/MVP/WDI/日本労働Schema、METR専用Schema（224件）、milestone（1件）、snapshot（10件）、signals dry-run成功。月次report dry-runは`changed:false`。`.venv`を直接使用（uv cacheはread-only制約）。Node 18かつ`frontend/node_modules`なしのためfrontend/browserは実行せず、依存導入も行っていない。

### 制約・次の承認待ち

- 新規source retrieval manifestの再実行時に最初のIRENA response timestamp metadataが上書きされた。原PDFは保持し、同じhashの別コピーを再取得して開始・完了時刻/Content-Type/hashを保存。元の成功responseの正確な取得時刻は復元していない。mtimeは取得時刻として使わない。
- IFRの詳細stock/density、IFR exact unit values、ロボット作業当たり費用/労働投入、同条件AI model capability、品質調整済みタスク価格、IRENA全版seriesは取得不足。METR TH2はモデル別seriesとして取得不能。source termsがunknownの資料は非公開のままにする。
- 公開方法論・既存データを変えず、進捗記録と汎用検証記述のみを更新。private source bodies, packet, store, reportはGit対象外。Phase 8C-3R-3Dと仮説再評価は未着手、JANA・ユーザーのレビュー/承認待ち。
# Phase 8D-4C1 — acquisition operations and D20

- Implemented an offline-only acquisition module with commit-pinned Git inputs, immutable snapshots, deterministic task grouping, append-only mock attempt records, bounded retry/rate state, raw hash validation, and checkpoint recovery.
- Added versioned input and acquisition-run schemas plus synthetic tests. Real external HTTP remains disabled; this phase performs no external dataset retrieval.
- D20 is addressed for new runs. Legacy manifests without a proven generator commit remain audit-only; later content matches do not establish historical use.
- The selected 8D-4B r2 plan remains unreviewed and unchanged. Its 3,160 cells are plan references, not request or observation counts.
- Detailed verification and any residual technical blockers will be recorded in the private 8D-4C1 run report after the complete regression suite.

## 2026-12-08 — Phase 8D-4C1 verification and freeze

- Selected 8D-4B r2 was verified as FINALIZED/PASS_WITH_WARNING. Its 3,160 plan references were retained and grouped into 158 blocked tasks; this is not 158 approved external requests. The synthetic-only job made 6 mock requests, created 3 raw artifacts, retained one expected policy denial, and made zero external requests.
- D20 new-run input binding uses full Git commit + path + blob SHA-256 and run-local immutable snapshots. Two independent builds with the same logical run ID compared byte-identically. Legacy 8D-1R still reports three Git-input hash mismatches against the current worktree; those historical pins are not inferred or repaired.
- Regression: Ruff passed; pytest 256 passed; compileall, git diff --check, observation/milestone/snapshot schemas, WDI CLI, signals/monthly dry-runs, isolated snapshot, all three 3D packets and canonical store passed. Saved-raw WDI rebuild used 16 JSON files, reconstructed 256 rows including 37 nulls, and matched all old observation content. Live protection manifest matched 18/18 files.
- Frontend local checks were NOT_RUN because dependencies were unavailable and system ESLint 6.4.0 could not consume the repository flat configuration; no package installation/network was attempted. GitHub CI, Pages deploy, and public browser workflow succeeded for the implementation commit.
- Private run `20261208T111402Z-acquisition-foundation` is FINALIZED/PASS_WITH_WARNING, 53 manifest entries. SHA256SUMS hash `c2c1d25d74c89633203cea88002c5f0c1278f49859bf7ee1cda0f138e3f66200`; freeze-record SHA-256 `c787e7cf4ab71cdfc4582599270c7d2f38a459296c05adf323461496fa671525`. The report file index omits one subsequently added validation-notes log; the immutable SHA256SUMS includes it. This is an index completeness limitation, not an unprotected run file.
- No real source was fetched; source terms and external network behavior remain for 8D-4C2/C3. No observations, Evidence approvals, hypothesis states, public observation records, live collectors, workflows, or UI were changed.

### 2026-12-08 — 8D-4C1 load-test correction (new immutable revision)

- Review of the first run found the full 3,160-reference plan had been mapped, but mock execution covered only a four-task smoke scenario. The first FINALIZED run is retained unchanged and superseded for load-test coverage by `20261208T113319Z-acquisition-foundation-r2`.
- The corrected synthetic load ran 158 mapped tasks through 192 mock requests: 152 completed, 6 stopped on deliberately generated HTTP 403, 34 transient 429/503 responses were retried, 151 response events reused the same content-addressed raw, and one physical raw artifact (20 bytes) was stored. External requests: 0. This is not a production-service performance guarantee. Checkpoint write count was not instrumented and is reported as null.
- Two independent builds with the same logical run ID produced byte-identical 53-file outputs. Full pytest (256), Ruff, compileall and diff check passed before finalization. The corrected private run is FINALIZED/PASS_WITH_WARNING with 53 manifest entries; SHA256SUMS hash `aa7cd5af99ad006be0c24c54a1673da10f5b595ffbf26a9306e8afe55bcee992`, external freeze-record hash `212fa5f82783795b60f2d50073910855eccae29271bd1cb42fe8de983f43d431`. Frozen-run validator returned no errors.
- Correction commit: `e2f132f34febbcceac3a4b8f4a48b2d39b9944fa`; repository progress-only follow-up will have a separate commit. This correction changes only the private synthetic report generation; no source acquisition or observation data was added.

## 2026-12-08 — Phase 8D-4C2 source and series feasibility investigation

- Gate 0 verified the selected 8D-4C1R run (68 entries, SHA256SUMS SHA-256 `7af10b032821591b4c3fa9a84a00848c16bb0128a7d078181dc7c60cff433363`, external record SHA-256 `2192efe2c4f28fe17017f677da22b2a56973d0464cc53470659147c07291eb87`) and selected 8D-4B r2 (34 entries, SHA-256 `115a8cac999e1744a0305f052ea8f002fab60290ce726c7ae369dd3c06dadbd8`). The selected plan remains unreviewed and unchanged.
- Preserved 51 source candidates, 70 series candidates, 64 indicator candidates, 448 H1–H7 links, 3,160 plan references, 158 logical tasks and 39 cutoffs. Source-family investigation status: 44 `verified_partial`, 7 `documented_not_rechecked`; series-family status: 56 `verified_partial`, 14 `documented_not_rechecked`. “Partial” confirms a source family or catalog entry, not an exact official series, license, PIT vintage or semantic fit. Exact official series codes remain unknown where not directly confirmed. All 3,160 plan references retain unresolved rights; feasibility is not observed coverage.
- Counted 40 web-search queries over 10 serial tool calls. The search interface does not expose underlying HTTP request counts, per-host intervals, redirect/retry counts, bytes or status; strict wire-level budget compliance therefore cannot be certified. Observation-data downloads and saved external page bodies: 0; paid spend and credentials: 0. Official source notes retain URLs, access date, claims and the unknown telemetry fields. No individual observation, Evidence, indicator definition, assessment or hypothesis state changed.
- Confirmed official documentation for CPI monthly histories and 2010/2015/2020/2025 bases, the 2025-base backcast and item/weight changes; five-year Japanese time-use surveys with two-day 15-minute diaries; five-year Housing and Land Survey rent series; one-person household expenditure tables; hourly scheduled-wage material; and historical pension/employment insurance materials. These support candidate source families, not a claim that every cutoff has a contemporaneous vintage. B2 is still unbasketed: MHLW’s current committee materials distinguish social-needs/deprivation evidence from statutory assistance and do not treat MIS, subjective minima or dietary standards as immediately sufficient by themselves.
- Cutoff plan overlay: 3,081 PIT references and 79 retrospective-native-range rows. Region rows: JPN 1,640, WLD 1,320, provider-condition 160, benchmark-task 40; there are no USA/CHN/EU cells in the selected plan. Plan priorities: P0 1,240, P1 1,680, P2 240. Feasibility states: 2,624 source-unconfirmed, 380 applicability-unknown, 156 methodology-blocked. These are plan attributes, not measured coverage or new requests.
- C3 candidates remain six source-family proposals (CPI, hourly wage, time-use, one WDI endpoint, ILOSTAT metadata, OECD metadata); exact URLs/contracts, rights, and series-level acceptance remain conditional or unknown. Before any C3 external request, D25–D28, source-specific use terms, parser/content checks and explicit JANA/user approval remain required. Production transport remains disabled.
- Final private run: `/home/aqua/data/abundance-observatory/historical/phase-8d4c2/20261208T163000Z-source-investigation-r7/`, FINALIZED/PASS_WITH_WARNING, 113 entries. SHA256SUMS SHA-256 `f4647bd41aca0aeadf94fccf869f8fd7efd94c7776c9f508ea7bcb28aa4fa628`; external record SHA-256 `5a776a07b50c2d0dc9f7f234ac4cbb8cb8442298673a81447bda03c35e1326fd`. C2 direct matrix: 40/40 PASS; full pytest 280 passed; Ruff, compileall and diff check passed; two independent offline generations matched 37/37 deterministic artifacts. WDI reconstruction from historical raw was NOT_RUN because its original builder is absent; no replacement reconstruction was inferred.
- During finalization, an earlier new run (`20261208T160000Z-source-investigation-r5`) was published with a `FINALIZED` record before post-publication validation reported missing validation execution-commit and regression-run binding. The run and registry entry are preserved unchanged and are invalid under `validate_frozen_run`; they are not selected inputs. D30 records this freeze prepublication-validation defect as fixed in `2f7d05dbe7afea78e7db264cc1c68b6a9ba61735` and `686dd154d6059fa57c8a37b83398bfd898439c05`; regression tests confirm those errors are rejected before registry publication. This failed attempt is separate from the selected r7 run.
- No external source material was saved, so investigation reproducibility is limited to saved notes and URLs; future availability and terms may change. All 8D-4C2 outputs remain `unreviewed`; semantic source/series fit, rights, B2 basket, tax/benefit models and observation planning remain pending review. Do not begin 8D-4C3 automatically.

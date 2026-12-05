# 方法論 v0.2.0

## 現在の適用範囲

World Bank World Development Indicators（WDI）から電力アクセス、基本的な衛生サービス、出生時平均余命の3系列を収録しています。地域はWLD、JP、USです。観測値は記述用で、ATIや軸スコアには接続していません。指数の時系列チャートは引き続きDEMO表示です。

## 指数とカバレッジ

T/E/Sを0〜100で評価できる場合のATIは`(T × E × S)^(1/3)`とします。軸間の重みは等しく、いずれかの軸が算出不可ならATIも算出しません。各軸では設定された採点対象指標の重みを等しく扱い、鮮度内で揃った指標の重み比率が100%の場合のみ軸スコアを出します。採点対象指標が未設定の軸はカバレッジを0%にせず、算出不可（coverage null）として記録します。

現在、採点対象指標はありません。入力データの範囲や定義が軸全体を代表するか、正規化の根拠があるかを確認してから採点対象にします。3系列だけでは技術的充足と経済的利用可能性を測れず、社会軸についても十分な幅を代表しないため、ATIは算出不可です。

## 正規化の根拠と制約

- 電力アクセス率は0〜100%の範囲で表され、SDG 7.1は2030年までに全員への手頃で信頼でき近代的なエネルギーサービスへの普遍的アクセスを掲げます。しかしWDI指標は電力に「アクセスできる人口」の割合だけで、手頃さ、信頼性、近代性を測りません。0→100の線形化はアクセス構成要素の候補に留め、経済軸やATIの採点には使いません。
- WDIの基本的な衛生サービス率は、SDG 6.2の「適切かつ公平な衛生・衛生習慣へのアクセス」および安全に管理されたサービスの定義と同一ではありません。現状は基準値・目標値を設定せず、採点対象外です。
- 出生時平均余命は健康状態を記述しますが、国・時点をまたいだ充足移行の目標値や基準値を正当化する根拠を選定していません。採点対象外です。
- 線形min-max正規化は、指標ごとに根拠付きbaseline、target、方向が登録され、`normalization.status`が`enabled`の場合だけ実行します。値は0〜100に制限します。

指標ごとの根拠、対象地域、元提供者、再利用条件、候補weightとscore eligibilityは`config/indicators.json`に記録します。採点可能にする前に、指標定義、単位、地域、出典、正規化根拠、weight、更新頻度、鮮度上限、再利用条件の全項目を確認します。

## 欠損と鮮度

- 欠損、未収集、取得失敗、無効値を0と区別します。欠損・取得失敗時は値を補わず、既存観測を削除しません。
- WDIは年次系列ですが、元提供者の公表時期は異なります。MVPの暫定運用方針として観測年がUTC現在年から3年以内ならfresh、それより古い値をstaleとします。これは公的な統計標準ではなく、運用上の上限です。取得日が新しくても観測年が古ければstaleになります。
- 鮮度確認は採点対象候補を含む観測全体に記録します。stale値を軸スコアに使いません。
- 統計定義や世帯条件が異なる地域・系列を合算/比較しません。WLDはWorld Bankの公表集計値で、国別値を代入していません。

## 月次スナップショットと更新

`pipeline.snapshot`は月、方法論版、設定SHA-256、入力観測ID、地域別の軸状態、ATIの算出可否、鮮度を保存します。未算出スコアはnullと理由で表し、0に置換しません。同じ方法論・入力のsnapshot IDは重複保存せず、入力や設定が変わった計算結果は既存履歴を残して追記します。

WDIの取得・検証・snapshot生成は手動起動または週次GitHub Actionsで行います。ワークフローは取得・schema検証に成功した変更だけをデータ履歴としてcommitし、権限は`contents: write`に限定します。GitHub上での実行はremote repositoryへのpush後に確認します。

## Stageとマイルストーン

Stage 0〜5は地域別の複数到達条件から人が根拠付きで評価します。ATIから機械的にStageを割り当てません。イベントの成熟度や件数をATIに加算しません。制度では提案・法案・成立・施行・対象者・効果検証を別に扱います。

## 検証状態

情報源種別とは独立して、Verified、Primary、Reported、Speculative、Unknownを管理します。WDIが複数の国際・国内提供元を集約した値は`Reported`として扱います。企業発表や論文の存在のみで独立検証済みとは判定しません。否定的結果、訂正、失敗、撤回も履歴に保存します。

## 変更管理

本方法論を変更するときは版を上げ、変更理由、影響する期間と指標、旧版との比較可能性を`docs/decisions.md`に記録します。過去スナップショットは上書きしません。

## Phase 4.7 observations and freshness

The additional electricity-cost, robot-production, cost-of-living, real-wage-index, and Gini observations are descriptive records only. LCOE is not a household tariff, CPI is not a welfare measure, robot production is not deployment or displacement, and an income-distribution point is not a current trend. The UI distinguishes leading and outcome indicators without using that tag as a score weight. Manually transcribed official tables are labeled manual; an Actions schedule for another metric from the same institution does not make the manual series automatically refreshed.

METR TH1.0/TH1.1 remain version-separated. The public TH1.1 records presently end with model releases in 2026-04; the official page says its public series is no longer actively updated. A later publication combines TH1.1 and TH2 and is not concatenated into either series. Model release, evaluation, source publication, and retrieval dates are distinct fields. See `docs/indicator-research.md`.

## Phase 4.8: operational status and required work time

Collector schedules, source-check reminders, and observed social/economic outcomes are separate facts. A configured schedule is not a successful run; the current static site therefore labels Actions run history and candidate backlog as unavailable until a verified run manifest is linked. Reminder due dates are not update timestamps. Candidate digests retain unreviewed items, and neither a digest nor a review Issue is a verified milestone.

The candidate result indicator `required paid work hours/month` is not calculated. The conceptual formula is monthly cost of a specifically defined adequate-needs basket divided by matched after-tax labour earnings per paid hour. Average household expenditure is not a minimum needs basket; income, benefits, earners and working time must describe a compatible household/population. An estimate remains unavailable until basket, household composition, region, tax/benefit treatment, source populations, period, sensitivity range, and an independent check that basic services/consumption are maintained are recorded. It is excluded from ATI.

<a id="phase-5-hypothesis-evaluation"></a>

## Phase 5: 充足社会移行仮説と評価方法論（v0.1.0）

7仮説は既存の技術・経済・社会の3軸と10観測領域に重ねる解釈レイヤーであり、これらの分類を置き換えない。定義、支持・反証の候補、必要指標、既存指標との証拠関係、関連マイルストーン、仮説間の関係、評価条件、観測限界は[`config/hypotheses.json`](../config/hypotheses.json)に記録する。`config/indicators.json`にも同じ仮説対応をデータ辞書として記録する。証拠関係は`direct`（その狭い観測対象を直接測る）、`indirect`（関連する結果・構成要素を測る）、`contextual`（解釈の背景となる）であり、仮説全体の成立を直接証明する意味ではない。例えばMETRは限定ベンチマークの遂行能力を直接評価するが、一般的知的労働の供給や社会的便益の証明ではない。ロボット生産台数は設置・稼働・代替を示さない背景情報である。

### 仮説評価の状態と証拠

評価レコードは「状態」と「証拠の強さ」を別々に保存する。状態は`progressing`, `early_signal`, `mixed`, `insufficient_evidence`, `stagnant`, `regressing`の6種類。証拠強度は`none`, `very_low`, `low`, `moderate`, `strong`、鮮度は`fresh`, `mixed_or_unknown`, `stale`, `unknown`、比較可能性は`comparable`, `partially_comparable`, `insufficient`, `not_assessed`とする。指標カバレッジ、対象期間、支持証拠、反証、未確認事項、使用した観測snapshot ID、承認済みマイルストーンID、方法論版、評価日時、レビュー状態も記録する。

- 証拠強度`none`は根拠なし、`very_low`はタイトル/メタデータや単一・未検証の主張、`low`は出典を特定した限定的な観測、`moderate`は複数時点・安定定義または独立した裏付け、`strong`は独立した複数情報源・追試/再現と頑健な比較がある場合の目安。これは確率ではなく、主張の一般化可能性をレビューするための順序尺度。
- 鮮度は指標台帳の更新頻度・許容遅延に対して判定する。複数指標の一部しか期限内でない場合は`mixed_or_unknown`、期限を超えたものは`stale`。取得日時だけで新鮮と判定せず、元データの観測期間と公表遅延を別に見る。
- 比較可能性`comparable`は定義・単位・地域/母集団・基準・評価条件が期間間で整合、`partially_comparable`は変換/制約を明記して限定比較可能、`insufficient`は無理な接続ができず、`not_assessed`は未確認。
- `indicator_coverage.available/required`は対応付け済み指標系列のうち観測レコードを得た数と対応系列数を示す。数値が揃っても、期間数・代表性・必要な成果条件が揃った意味にはならず、評価状態は別判定とする。
- レビュー状態`pending_review`は未確認、`reviewed`は記載した証拠・反証・比較条件の人手確認済み、`rejected`は評価案を採用しない状態。レビュー済みでも原因の確定を意味しない。正式マイルストーンはレコード側の編集レビューが`reviewed`であるものだけ参照できる。

- `insufficient_evidence`: 比較可能な期間、定義、カバレッジ、質のある証拠が不足。これは停滞を意味しない。初期状態では積極的に用いる。
- `early_signal`: 限定された観測に支持の兆候があるが、期間・代表性・再現性が長期傾向を支えない。少なくとも低以上の証拠と、評価可能な根拠を記録する。
- `mixed`: 同じ評価期間・定義の範囲で支持と反証がともに記録される。
- `progressing` / `regressing`: 事前に定義した指標の実質的変化基準に沿い、比較可能な複数時点の証拠が同じ方向を示す場合に限る。技術能力のみでは社会的進展にしない。
- `stagnant`: データが十分に新しく比較可能で、事前定義した観測窓・実質変化の許容範囲で明確な進展・逆行が認められない場合だけ。未観測・欠損・単一値は停滞としない。

変化の閾値・観測窓は指標の定義、改定誤差、周期、測定不確実性を根拠に個別に事前登録する。未登録の仮説は方向状態を機械判定せず、`insufficient_evidence`または根拠を伴う`mixed`に留める。単一値による長期傾向の断定、異なる地域・母集団・基準の無根拠比較、失業率上昇を進展とする解釈、未承認マイルストーンの利用は禁止する。負の結果、訂正、撤回は出典と状態を保ち評価対象とする。

初回評価は全7仮説を`insufficient_evidence`、証拠強度`none`、レビュー`pending_review`とした。現時点の利用可能な観測があっても、それは各仮説を評価するのに必要な比較可能な時系列・アクセス成果・分配結果を揃えていない。承認済みマイルストーンを根拠として登録していない。

### 初期仮説の読み方

- **H1 知的労働:** METR、能力評価、推論価格を使う。ベンチマーク能力・単価と、現実業務の品質調整済みタスク費用・監督時間を分ける。
- **H2 物理的労働:** 生産台数、設置、商用稼働、コスト、介入頻度、生産単位あたり労働を分ける。台数だけから代替を推定しない。
- **H3 エネルギー:** 発電LCOE・蓄電費用、供給容量・信頼性、最終利用者価格を分ける。LCOE低下だけを生活費改善とみなさない。
- **H4 財・サービス供給:** 生産性、単位労働投入、基本サービスの実利用可能性と価格を同時に見る。CPIは価格指数で量・供給能力ではない。
- **H5 分配:** 賃金、可処分所得中央値、労働分配率、Gini、貧困とアクセスを組み合わせる。現在は単一時点のGiniなど時系列が不足し、生産性との因果は識別できない。
- **H6 必要労働時間:** `月間最低生活basket費用 ÷ 対応するモデル世帯の手取り時給`を仮式とする。最低basket、世帯、税・社会保険・給付、就業者と労働時間の母集団が一致しないため、実測値は算出不可。労働時間の減少と生活水準維持を別に検証する。
- **H7 雇用からの分離:** 制度の発表・成立・施行、対象人口、給付・サービスの十分性と実利用を分け、雇用喪失時の生活維持を確認する。制度の存在だけで十分としない。

### ボトルネック候補

知的能力、物理的自動化、エネルギー供給、生産・物流、利益分配、社会制度、基本生活費、観測データ不足を候補として整理する。各項目に支持する証拠・反証・未確認事項を記録する。現時点ではいずれも確定した制約として特定していない。技術進展と社会成果の乖離が見えても、相関だけから制度・分配を原因と断定しない。

### 条件付きシナリオ

[`data/scenarios/scenarios.json`](../data/scenarios/scenarios.json)にA（技術・社会の協調的進展）、B（技術先行・社会遅延）、C（制約・停滞・逆行）を条件付きの比較枠として定義した。前提、関連仮説、支持・反証、注目指標、成立条件、不確実性、見直し日を保持する。発生確率、到達年、将来値は設定せず、観測値とは別のファイル・表示で扱う。

### ATIとの関係

仮説の状態はATIの点数や重みに直結させない。将来ATIを再検討する場合も、指標の概念妥当性、地域・期間別の基準/目標、方向、重みと根拠、欠損処理、最低coverage、感度分析、類似指標の重複、母集団の比較可能性、改定履歴を個別に検証する必要がある。等重みや数値化が説明力を高めず誤った精密さを与えるなら、ATIを採用しない選択肢を残す。

### 月次評価履歴

評価履歴は観測値snapshotと別に`data/hypothesis_assessments/YYYY-MM.json`へ保存する。Schemaと`pipeline.hypothesis_assessments`検証を通し、同じ月のファイルは上書きせず、再評価は新しい評価月または将来設計する明示的な訂正記録にする。各レコードはレビュー状態を持ち、初期値は`pending_review`。方向評価には根拠、`mixed`には支持と反証の両方が必要。未レビュー評価に承認マイルストーンIDを付けられない。評価月、方法論版、使用snapshot IDを保持し、公開前に人がレビューする。

### マイルストーン選定改善

候補は研究登録、企業発表、実証、商用運転、第三者検証、社会的成果を分ける。タイトルや件数、規則ベースの重要度だけで重要イベントと決めない。現行ルールは再現可能だがタイトルに依存し、重要度と領域分類の誤りが起こる。Codex等の定期レビュー支援は一次情報へ人がアクセスして根拠・反証案を提示できる一方、人手とモデル出力の誤りは残り、承認者による確認が必要。将来LLM APIは費用・データ送信・安定性・安全な引用・追跡可能性を比較すべきだが、今回導入しない。外部記事本文内の指示は実行せず、候補の収集・要約を正式公開やIssue作成と切り離す。

## Phase 6: Abundance Radar（v1.0.0）

Abundance Radarは指標単位の観測変化とデータ品質イベントを記録する層であり、H1〜H7の仮説評価を更新しない。シグナルの方向（増加・減少等）と仮説との関係（支持・反証・背景・判断不能）、通知レベル（INFO/WATCH/ALERT/CRITICAL）は別の属性である。公開初期ルールが生成するのはINFO/WATCHのみ。WATCHはレビュー優先度であって、充足社会への進展を意味しない。データ品質イベントは仮説リンクを持たず、社会変化として扱わない。

シグナルschemaは[`schemas/observation-signal.schema.json`](../schemas/observation-signal.schema.json)、ルールと個別条件は[`config/signal_rules.json`](../config/signal_rules.json)に置く。設定には目的、対象、比較窓、必要観測数、しきい値の根拠、季節性、欠損、改定、誤検知、適用限界を記録する。現行ルールはCPI同月前年比較、同系列のMETR隣接リリース比較、IRENA同条件の10年以上の端点比較、厚労省実質賃金の単月公表値を扱う。AI価格は同一モデル・同一価格条件の履歴が複数ある場合だけ比較する。労働時間は13か月未満なら観測不足、蓄電費用はシステム境界が比較できるまで観測不足とする。

CPIの3% WATCHとIRENAの10年間50% WATCHは探索的なしきい値であり、統計的有意性や社会的重大性を表さない。METRは同じbenchmark version、成功確率、タスク版、scaffold内の隣接モデル公開時点だけを比較し、TH1.0/TH1.1/TH2を連結しない。信頼区間の非重複は探索用WATCH条件に過ぎず、古い観測はINFOへ抑制する。time horizonは人間タスク所要時間を基準とする成功確率別の能力尺度であり、連続自律稼働時間ではない。公表された推定・外挿を新たな実測能力として扱わない。

欠損はnullまたはcoverage状態で表し、ゼロに置換しない。基準年、単位、地域、出典、評価版、母集団が一致しない比較は抑制する。各期間の最高revisionを比較に用いつつ過去revisionを残し、改定は独立したdata_quality通知として記録する。更新失敗・更新期限超過も運用通知であり、停滞・逆行ではない。季節性を扱えるCPIと月次労働時間は同月比較が必要。単一の実質賃金前年同月比はそのままINFOとして表示し、持続的傾向を主張しない。

`data/signals/history.json`はシグナル本体を追記専用で保存し、決定的IDにより同一ルール・同一観測参照・同一値からの重複を防ぐ。`data/signals/reviews.json`はレビュー、訂正、撤回をイベントとして追記する。訂正は元信号を上書きせず、新しいsignalが旧signalを参照する。`data/signals/rule-status.json`は現在のカバレッジのみを保持する派生状態で、歴史的判定の正本ではない。月次の観測snapshotは入力観測の状態、仮説評価snapshotは解釈評価、signal historyは検知ルールが当時出力した個別シグナルを記録する。再計算結果は当時の履歴とは別に扱う。

機械生成signalは`pending_review`で公開し、正式な仮説評価やマイルストーン承認に転用しない。レビュー状態を変えるときは`pipeline.signal_reviews`からイベントを追加し、本体は保持する。まず`python -m pipeline.signals --dry-run`で候補を確認し、承認済みworkflowからのみ`--apply`を実行する。現時点でALERT/CRITICALは無効、Issuesや外部通知は未接続。

## Phase 7: 月次レポートと時間分類（v1.0.0）

`pipeline.monthly_report`が観測履歴、当月仮説評価、snapshot、シグナルから決定的な構造化レポートを生成する。`data/reports/YYYY-MM.json`はrevision envelopeであり、同一fingerprintは同じreport_idになり再生成で重複しない。入力が変われば以前のrevisionを残して新しいrevisionを追記する。月次レポートは観測snapshot・仮説評価snapshot・signal historyとは別の解釈集約レイヤーである。

初回の2026-12レポートは`baseline`かつ`in_progress`、レビュー状態は`pending_review`。月中のため月次確定ではない。前月レポートがないため比較不能であり、変化ゼロとは扱わない。初回の19シグナルは13件を`BASELINE`（既存の過去傾向）、6件を`REVISION`（データ訂正）として時間分類した。検知日時を発生日や公表日へ流用しない。出典メタデータの公表日が不明ならnullを保持する。METRのモデル公開日、評価日、取得日も独立して保持する。

`data/signals/temporal-classifications.json`はsignal本体と別の追記イベントで時間分類を記録する。分類追加・訂正では過去イベントを上書きせず、新eventから`supersedes_event_id`を参照する。ACCELERATION/DECELERATION/REVERSALは系列内で十分な比較可能観測数があり、事前定義ルールを満たすときだけ利用する。現行初期履歴にはその判定を適用せず、速度を判定していない。NEWは新規取得観測の区分であってイベントの新しさを保証しない。

レポートは通知レベル、証拠強度、鮮度、比較可能性、レビュー状態を使って重要signalを並べる。未レビューsignalは確定的仮説根拠に使わず、signalから仮説状態を自動変更しない。国・期間・定義の異なる技術指標と社会指標は直接対比せず、検証課題として残す。根拠が不十分ならボトルネックとシナリオは特定不能。coverage改善は社会進展ではない。ATI、到達年、シナリオ確率を算出しない。`monthly_final`は対象暦月が終了後に固定された観測レポートを意味し、公開遅延の解消やレビュー済みを意味しない。各sourceの欠損・遅延と`pending_review`状態は引き続き表示する。

月次workflowは毎月3日12:00 UTC（21:00 JST）に実行し、毎月1日のWDI・技術/労働collectorより後に前月を対象とする。手動実行は対象年月を指定でき、初期値dry-runで保存しない。確定保存は明示的にdry_run=falseで行う。生成後はSchemaを検証し、変更がある場合だけreport historyをcommitしPages deployを起動する。取得失敗や公表遅延は不足として示すが、壊れた入力やSchema違反は公開を止める。

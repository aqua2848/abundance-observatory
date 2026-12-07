# Historical Backfill 実装計画案（Phase 8A成果）

**状態:** Phase 8B実装・CI検証完了。Phase 8C-1は初回runとMaintenance 01再実行を完了。Phase 8C-2以降は個別承認待ち。
**目的:** v1.0の定期collector、観測・signal・hypothesis・monthly reportを壊さず、履歴再構成を隔離・再現・レビュー可能にする。

## 1. 設計原則と保存分離

- 既存`data/observations/`, `data/snapshots/`, `data/signals/`, `data/hypothesis_assessments/`, `data/reports/YYYY-MM.json`は変更・上書きしない。
- 新しいnamespace案: `data/historical/observations/`, `data/historical/milestones/`, `data/historical/reports/YYYY-MM-DD.json`, `data/historical/snapshots/`; `schemas/historical-*.schema.json`; `config/historical-sources.json`。現行のindicator IDを再利用しても、recordは別namespace/schema/modeを必須化。
- Historical pipelineは初期はローカル/CI validation + artifact、レビュー済みの明示的公開後にのみPagesへ同期。自動collectorや定期workflowの権限・cronをPhase 8Bで変更しない。
- `point_in_time_reconstruction`, `retrospective_revised`, `retrospective_evaluation`, `contemporaneous`は必須enum。mode omission、unknown temporal eligibility、未レビューをUIで隠さない。
- `as_of_date`のほか `cutoff_timezone`, `as_of_cutoff_at`を記録。各source dateはprecision (`timestamp|date|month|year|unknown`)を保持。retrieved timeはUTC、never rewritten.
- PITと改訂seriesが同じ対象指標/期間でも別record。edition/revisionごとにimmutable ID/hashを付与する。

## 2. データモデル案

### Historical observation

既存Observation schemaを参照しつつ別schemaとして、最低限:

`historical_observation_id`, `indicator_id`, `region`, `observation_period`, `value`, `unit`, `definition_version`, `as_of_date`, `as_of_cutoff_at`, `cutoff_timezone`, `first_published_at`, `source_version_published_at`, `available_at`, `date_precision`, `retrieved_at`, `reconstructed_at`, `observation_mode`, `vintage`, `source_id`, `source_url`, `archived_url`, `source_version`, `source_content_hash`, `methodology_version`, `verification_status`, `review_status`, `evidence_strength`, `comparability_status`, `temporal_eligibility`, `uncertainty`, `limitations`, `revision`, `correction_history`, `notes`.

`value`はnull可、ゼロ代用禁止。訂正はappend-only event。As-of dateと観測対象period endを別フィールドにする。

### Historical milestone

既存milestone recordを拡張する場合も別schema/namespace。`event_date`, `first_published_at`, `available_at`, `as_of_date`, `reconstructed_at`, `title`, `independent_summary`, `region`, `domain`, `related_hypotheses`, `evidence_relation`, `maturity`, `contemporaneous_importance`, `retrospective_importance`, `evidence_strength`, `source_references[]`, `observation_mode`, `temporal_eligibility`, `counterevidence`, `limitations`, `review_status`, `revision`, `correction_history`を持つ。当時importanceはPIT evidenceのみ、retrospective importanceは分離。

### Historical report/snapshot

既存`MonthlyReport`を変更しない。`historical_report_id`, `as_of_date`, `period_start/end`, `reconstructed_at`, `report_type`, `observation_mode`, `methodology_version`, `observation_snapshot_id`, `eligible_observation_ids`, `eligible_milestone_ids`, `excluded_evidence_ids`と除外理由、hypothesis assessment status/reasons、domain coverage、source coverage、search log、data quality, limitations, review state, revision/correction historyを保存。PIT/retrospective mode混載はreport validatorで禁止または明確な別section referenceに限定。

## 3. 時間的適格性・検証ルール

1. `available_at <= as_of_cutoff_at`かつdate precision・version evidenceがあり、source hash/citationがある時だけPIT eligible。
2. `first_published_at > cutoff`、またはsource versionがcutoff後ならPITからexclude。観測対象年が古いことは例外にしない。
3. 公表日不明は`unverified_date`、境界日でdate-onlyは`ambiguous_cutoff`へ隔離。
4. 現在取得された旧統計はretrieved dateを今日として受け入れるがmode=C/Dとvintageを強制。現行値のPIT昇格は禁止。
5. 後年benchmark evaluationはモデルのrelease dateとevaluation/publication dateを別にし、mode=D。
6. 後日更新されたページ本文は過去版を確認できなければ不適格。
7. まとめ記事/LLM要約にcutoff後情報がある場合、source単位のclaim linkがない要約をPITから除外。
8. `annualized rate`や速度を計算する前に期間長、母集団、定義、unit/base、改訂、季節性、最低観測点をvalidate。
9. 欠損/不適格を0や停滞とみなさない。report coverageと調査不能理由を出す。
10. 検査の全判定とレビュー者/日時を履歴保存。Rule versionをrecord。

## 4. 過去reportの標準構成

1) as-of/cutoff/timezone/reconstructed date/mode/version  2) Executive summary（確認済みfactsのみ）  3) cutoff内の新規イベント  4) cutoffまでの累積状態  5) 技術・経済・社会の別section  6) 停滞/反証/負の影響  7) H1–H7の未レビュー評価またはinsufficient  8) 10領域coverageと未観測理由  9) source coverage/search log/bias  10) bottleneck candidates/evidence/counterevidence  11) 当時の情報だけで条件付けたscenario（後年結果を一切参照しない）  12) quant series valuesとvintage  13) milestonesとcontemporaneous/retrospective importanceの分離  14) excluded-after-cutoff evidence  15) data quality/comparability  16) references/review status.

初期Report typeは`historical_draft` / `historical_reviewed`等を現行`baseline|preliminary|monthly_final`と区別する。

## 5. 長期分析

- Raw seriesはnative frequencyを保持。異なる間隔のレポート39件を等間隔のdata pointとして扱わない。
- Annualized rate計算はperiod durationから行い、単純にevent count ÷ report countを用いない。
- 年次/半年/四半期/月次の比較では、共通重複期間にresampleするか、対象期間ごとのexposure/coverageを表示。補間はしない。
- acceleration/deceleration/change-pointには同一definition/vintage、最低観測数、sensitivity analysis、multiple testing注意が必要。閾値は別methodology version。
- technology-to-social-returnは段階別日付と別指標のタイムラグとして記述し、因果証明としない。異地域・期間・母集団seriesを並列表示して直接差分を取らない。
- H1–H7 trendは同一methodology/evidence thresholdで比較可の時だけ。coverage増は観測方法の変化として分離。
- 必要生活労働時間はモデル世帯/生活basket/可処分労働所得/時間の母集団整合なしに算出しない。現時点では歴史series算出不可が第一仮説。

## 6. Phase 8B〜8G計画と受入条件

### Phase 8D-2 status note (2026-12-07)

The approved Phase 8D-2 framework formalizes the parallel L1/L2/L3 observation views, the existing ten domains, nine independent aspects, Core/Driver/Context priority, retained leading/outcome/contextual roles, H1–H7 links, explicit planned target cells and four coverage views. It preserves the approved 39-cutoff calendar as a schedule only; this note does not authorize data collection or create 39 reports. Indicator definitions and plan cells remain reviewable proposals until JANA/user review. See `historical-observation-framework.md`, `historical-hypothesis-assessment-methodology.md`, and `historical-coverage-methodology.md`.

Historical observations and assessment records remain unreviewed. Phase 8D-1R debt D01/D02 remains a gate before bulk 39-period acquisition/finalization; D03–D06 and the inherited R4/C4/provenance/semantic-identity audit reservations remain registered. Necessary-labor definitions use the approved initial household assumptions but set no basket, price, estimator, or measured hours. Phase 8D-3 onward is not started by this status note.

工数は概算person-daysで、データ取得・レビュー時間は別。8C以降の工数はpilotで更新する。

| phase | scope / dependency | deliverables | acceptance gate | rough effort / risk |
|---|---|---|---|---|
| 8B Data model/validator | 今回methodology承認後 | historical schemas, isolated storage, eligibility validator, source/version manifest, unit tests, no-production-mutation proof | date leakage cases、mode separation、append-only revisions、existing CI/collector unchanged、no draft data in Pages | 4–7日。risk: schema/legacy mix-up; namespace separation |
| 8C Five-date pilot | 8B accepted | 5 as-of evidence packs/reports; stratified indicator subset; dated source archive links; both supporting and negative evidence | each fact linked to eligible source version; unknown dates excluded; independent human review; no formal milestones/hypotheses | 5–10日＋research; 2010 vintage gaps, source acquisition burden |
| 8D Quality evaluation | 8C | leakage audit, source/domain/region/language coverage, reviewer agreement, exclusion/error log, methodology v0.2 proposal | blind reviewer can reproduce eligibility; all post-cutoff/uncertain cases fail closed; lessons documented | 3–6日; retrospective selection bias and low inter-reviewer agreement |
| 8E Expand to 39 periods | 8D accepted and explicit approval | period matrix, prioritized feasible series, eligible/retrospective records separated, coverage gaps | no lost candidates; repeatable QC; 39 report shells only if evidence sufficient; no interpolation | 8–20+日 software/data, qualitative research additional; completeness may be infeasible |
| 8F Long-series analysis/UI | 8E selected dataset accepted | Historical Observatory route, mode/vintage filters, comparisons, trend limits, references and coverage chart | browser breakpoints; no mixing with realtime; no unreviewed official assessment; explain irregular sampling | 5–9日; UI false comparability risk |
| 8G Operations/acceptance | 8F | source refresh/update policy, reviewed release workflow, docs/operator guide, acceptance report | v1.0 schedules unchanged; repeatability, provenance, restoration/no-loss, review approval; close gate | 3–5日; ongoing manual research costs |

### Phase dependency diagram

```mermaid
flowchart LR
  A[8A approved method/source audit] --> B[8B isolated schema + validator]
  B --> C[8C five-date pilot]
  C --> D[8D quality/leakage review]
  D --> E[8E expand to 39 periods]
  E --> F[8F Historical Observatory UI]
  F --> G[8G operations and acceptance]
```

## 7. 39時点構成の妥当性

算術上は10 + 6 + 12 + 11 = 39時点で範囲をカバーする。ただし期間間隔が不等で、2026年は11月まで、対象資料の公表遅延も異なる。39個を等間隔のtrend samplesとみなすのは不適切。2010–19 annual、2020–22 semiannual、2023–25 quarterly、2026 monthlyというreport shellsは運用上あり得るが、evidence densityのない時点を空想で埋めるのではなく`insufficient evidence`にする。

推奨: 8Cでまず5つの候補日の小さな共通指標subset（CPI/労働/WDI/energy costsのうちvintage根拠が取れるもの）と2–3領域の資料調査を試す。8Dで再現性・review時間・source availabilityを測り、39件をそのまま拡張するか、期間数/深さを調整するかを改めて判断する。9点/39点への減数は今回決定しない。

## 8. Phase 8F dashboard案

`Historical Observatory`を別routeに追加。Headerで`PIT reconstruction` / `retrospective revised` / `retrospective evaluation`を常時区別。対象日選択・period coverage・signal/episode chronology・H1–H7の未レビュー推移・T/E/S descriptive panels・10-domain coverage・source version/first publication/availability/retrieval dates・excluded future evidence・change/revision logを提供。

実時間dashboardとのdataset/APIを分離。DEMO dataもhistorical recordへ混入しない。未レビューhistorical assessmentはdraft/badge付き、公式仮説評価やATIへつながらない。時間軸でreport intervalsが不均一なことを視覚化し、期間別report event countを速度の代用にしない。

## 9. Review運用

自動収集候補からsource/version evidence packetを生成し、eligibility validatorで初期判定。Codex/JANAがresearch assistantとして候補検索・矛盾・引用元対応を支援する場合も、人が各factのsource page/version/dateを確定する。承認PRまたは明示的review event後にのみ`historical_reviewed`表示。Issue作成・未承認milestone登録はPhase 8A/次phase scope外。記事本文をarchiveしない。

## 10. Phase 8Aで未確定の判断

- cutoff timezone default（推奨: report-scope timezoneを必須、globalはUTC）
- どの定量指標を8Cの最小共通subsetとするか
- IRENA/IFR source reuseをどこまで転載可能とするか
- point-in-time dated documentsを恒久source archiveとしてどう参照するか（link/hash metadata vs. external archive）
- research packetsにLLM/JANA outputを含める際の保存/attribution policy
- 39報の調査人時・review staffingの現実的範囲

## 11. 受入条件一覧

Phase 8B onward starts only after separate user approval. 8B requires isolated schemas and leakage validator, zero mutation of live observations/reports/workflows, append-only history, mode/vintage distinction, plus tests for future-published values, revised values, date-only ambiguity, later AI benchmark, revised web page, archived version, separate retrieval date, malformed source and no-data-loss. 8C must keep draft results out of official milestone/hypothesis/ATI outputs. Each later phase has the gates in the table above and requires separate review before the next phase.

## 12. Phase 8B実装の受入チェック

- [x] historical namespaceの独立SchemaとJSON packet/store/report/review-event形式
- [x] source version・claim/evidence・定量観測・milestone candidateのID/参照/mode/review保持
- [x] timezone-aware cutoffに基づくeligible/ineligible/uncertainとmachine reason code
- [x] 後年改訂・評価は保存可能だがPIT report根拠から排除
- [x] JANA packetのschema/semantic validation、明示path import、dry-run/no-op/collision/atomic write
- [x] 合成fixtureとT01–T30相当の境界検査
- [x] v1.0 collector・定期workflow・既存dataは無変更
- [x] GitHub Actions CIの合格確認
- [x] Phase 8C実取得可能性に必要なネットワーク状態の追加確認（ローカルDNS制約と既存runner実績を区別）

チェック完了後も8Cは別承認が必要。公式データ実測の本番取込やHistorical UIは含まない。

## 13. Phase 8C-1実資料パイロット

2026-12-06にユーザー承認の範囲で8C-1のみ実施。完全な2022年末レポート・8C-2以降には着手していない。詳細は[`historical-pilot-acquisition-results.md`](historical-pilot-acquisition-results.md)、[`historical-pilot-validation-results.md`](historical-pilot-validation-results.md)、JANA手順は[`historical-jana-handoff.md`](historical-jana-handoff.md)。

- 2022-11 CPI（2020=100、12/23公表）、MHLW 2022-10速報（12/06公表）、IRENA 2021費用レポート（2022年7月版）をPIT候補として別個に記録。
- 2022-12 CPI（2023-01-20公表）はPITから除外。MHLW 2022年確報（2023-02-24）、現在取得した2025基準CPI接続系列は`retrospective_revised`、METR TH1.0の2022年モデルに関する現行測定は`retrospective_evaluation`として分離。
- World Bank Gini APIはHTTP 502 interstitialでJSON取得に失敗。値を記録せず、取得不能を保持。
- 実資料packetはsources 7 / versions 7 / evidence 13 / quantitative observations 12。validatorはeligible 16 / ineligible 9 / uncertain 0（evidenceと観測値の合計）を再計算。全て未レビュー。
- packet/storeは`/tmp/abundance-historical-8c1/`にのみ保存。本番historical store、realtime観測、workflowには変更なし。明示的な一時storeへimport後validate-store成功。同じpacket再importは`no_change`, writes 0。既存realtime observationsのSHA-256一覧は前後一致。
- 一時領域の成果物は後続セッションで所在を確認できなかった。Maintenance 01で資料を再取得し、別runとして`~/data/abundance-observatory/historical/phase-8c1/20261206T061228Z/`へ永続化した。今回のpacket/storeは初回runの復元・同一再生成ではない。旧hashは、再取得できた複数の原資料が偶然同一bytesだった範囲のみ比較可能。
- 再実行packetはsources 6 / versions 6 / evidence 9 / quantitative observations 15。eligibilityはeligible 9 / ineligible 15 / uncertain 0。World Bank Giniは取得できず、IRENAの45.7 MB PDFは上限により本文取得を中止。MHLW/CPI PDFの抽出値は前回hashと一致した資料に限り前回の抽出ノートから引用し、fresh PDF extractionとは扱わない。
- `SHA256SUMS`、source-copy hash check、schema/eligibility、隔離store no-op再取込、realtime observation不変性を確認。未レビュー状態を維持し、正式評価・ATI・公開データには接続していない。
- 2025基準接続CPIの取得時点は2026-11-20更新のCSV。2022年11月の当時値103.9（2020=100）と現行接続値92.8（2025=100）は単純比較できない。後年の接続指数を当時公表値や改訂差と扱わない。
- WDI、METR再配布条件、IRENA全PDF/正確なlocator、MHLW個別ファイルの再配布条件に未確認事項が残る。詳細を推測で埋めず、8C-2受入前にレビューする。

Phase 8C-1は実資料取得・変換・validator・隔離store取込を実行したため、技術パイロットとして完了。ただし対象資料の人間レビューと再利用条件確認は未完了であり、8C-2へ自動移行しない。8C-2はこの報告確認後、別途承認を要する。

## 14. Phase 8C-3R-1 評価方法の改善

現行の評価規則と後方互換拡張は以下で定義する。

- [`historical-evidence-admissibility.md`](historical-evidence-admissibility.md): cutoff適格性、取得状態、claim内容確認、仮説別採用可否を分離。
- [`historical-hypothesis-assessment-rubric.md`](historical-hypothesis-assessment-rubric.md): H1–H7の6状態、mixed/early_signalの条件、H1/H2対称基準。
- [`historical-leading-signals.md`](historical-leading-signals.md): 9観点を非因果・非数値スコアとして記録。

Evidence packetではsource versionに任意の`acquisition_status`/`retrieval_validation`、claimに任意の`content_review_status`/`content_review_method`を追加。`hypothesis_evidence_links`は任意の仮説別`relation`、`admissibility`、`admissibility_reason`を保持できる。reportのhypothesis evidence linkも採用状態を引き継げる。旧packet/reportは従来どおり構造検証可能で、新方法論フィールドの欠落を確認済み・usableと推定しない。`historical-assessment-2` method versionではPIT eligibility、checked locator、directional usable evidence、およびmixedの相反方向をsemantic validatorが検査する。これは内容の真偽を証明しない。

PITと`retrospective_revised`を別modeとして保つ。後者では後年の初回確報・改訂値を当時の知識と混同せず利用できるが、取得値とvintageを明示する。8C-3R-2で共通指標を選定し、8C-3R-3で取得、8C-3R-4でPITと改訂済み系列を分けて再評価する。本作業では大規模な資料調査・改訂系列取得を行わない。

## 2026-12-06 — Phase 8C-3R-2 共通定量指標選定（提案）

- 現行`config/indicators.json`を実査し、26 definitionsを確認。現行definitionは既存8 domain IDに分布し、UIの正式10 domain (`intelligence`, `science`, `robotics`, `energy`, `production`, `work`, `institutions`, `living-cost`, `distribution`, `health`)のうちscienceとproductionはlive measurementが未定義。変更はしていない。
- 定量定点観測と定性event観測を補完関係として整理。existing `leading/outcome/contextual`は不変。`Core/Driver/Context`はレビュー優先分類として文書で提案し、ATIのweightやSchema fieldにはしていない。
- 全10領域のseries候補と既存ID再利用関係をCSVに整理。最小実用案は19系列の候補で、分母や地域/基準年別に別seriesを持つ。必要労働時間、quality-adjusted AI/robot task cost等は直接系列が確立せず、代替proxyで穴を隠さない。
- 5時点についてPIT availabilityとretrospective availabilityを別欄で保守的に記述。利用可能性matrixは観測取得済みを意味しない。PITはdated vintage未確認を基本とし、CPIのbase changes、WDI/WHO/ILO等current vintage、年次の公表遅延を分離。
- source trial: WDI Japan life expectancy endpoint returned valid two-part JSON with one row; WHO OData returned valid JSON with one row; UNIDO INDSTAT4 dataset metadata parsed (current `INDSTAT 2026`, ISIC Rev.4); Statistics Bureau CPI official listing returned HTML declaring Shift_JIS; UIS bulk resources page returned HTML. OECD dataflow endpoint returned HTTP 200 JSON but exceeded 64 KiB capture limit without saving body; narrower trial endpoint returned HTTP 500. ILOSTAT page returned 403 and unverified API query 400. FAOSTAT unauthenticated endpoint returned 401; no token/account requested. IFR World Robotics page returned HTML; detailed series may require paid product. These are endpoint tests only, not all observation values or PIT vintages.
- source terms/reuse are per dataset/file. WHO/World Bank current data do not themselves establish old vintages. UNIDO current metadata is not a historical release. No raw high-volume dataset was acquired.
- `docs/historical-necessary-labor-time-design.md` defines a household net-resource constraint model and leaves one adult/two adults/child household choices pending. No value, model household, ATI, or T/E/S score was selected.
- public docs and private run `historical/phase-8c3r2/20261206T095757Z/` retain the audit. R-1 acquisition/content/admissibility distinctions remain explicit. R-3 common-series collection, R-4 revised series, and cross-date comparison require separate approval.

## Phase 8D roadmap (approved method direction; staged execution)

- **8D-1:** Formalize historical identity, archive/cutoff views, coverage, reproducibility, and freeze records. Existing packet/store records remain compatible; no observation approval is implied.
- **8D-2:** Finalize the observation system, indicator selection, and hypothesis assessment method.
- **8D-3:** Design four basic-needs labor-time measures and the living-standard model. The approved initial reference household is Japan-wide, single adult, age 40, renting; fixed-bundle and era-adaptive standards are both in scope. The needs concept includes food, housing, health, communications, mobility, some recreation, and social participation. This direction does not approve a cost basket or numerical estimate.
- **8D-3 status:** Generic necessary-hours and employment-independent coverage methods plus synthetic-only validation are documented in `historical-necessary-labor-model.md`. No real household costs, Japanese tax/benefit parameters, historical hours, or live observations are created. Basket standard, reference wage, rent aggregation and related model choices remain for JANA/user review.
- **8D-4:** Design the 39 cutoff schedule and operating procedure; do not infer that each cutoff requires fresh source retrieval.
- **8D-5:** Integrate and conduct final methodological acceptance.

The approved display model has three independent layers: (1) technical change, (2) economic/social diffusion, and (3) household-life outcomes. These layers are not a causal staircase. Core/Driver/Context is a prioritization dimension separate from the retained leading/outcome/contextual signal role. Neither classification creates a score or ATI weighting.

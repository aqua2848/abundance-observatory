# Historical Backfill データモデル（Phase 8B）

**Version:** `historical-schema-1.0`  **状態:** 実装済み、すべて候補は未レビュー。
**分離:** リアルタイム`data/observations/`、既存signals/assessments/monthly reports、Pagesの公開データとは独立。Historical storeは明示出力先にのみ作成する。

## 1. Schemaと保存

- Packet: [`schemas/historical/evidence-packet.schema.json`](../schemas/historical/evidence-packet.schema.json)
- Store envelope: [`schemas/historical/store.schema.json`](../schemas/historical/store.schema.json)
- 過去report: [`schemas/historical/report.schema.json`](../schemas/historical/report.schema.json)
- 追記型review event: [`schemas/historical/review-event.schema.json`](../schemas/historical/review-event.schema.json)
- Synthetic fixture: [`tests/fixtures/historical/synthetic-packet.json`](../tests/fixtures/historical/synthetic-packet.json)。実データではなく本番用storeにも置かない。
- 保存案: `data/historical/store.json`（今回のCLIは明示指定されない限りここへ書かず、実運用storeへの取込もしない）。一つのJSONファイルを同一filesystem上でatomic replaceし、パケット追加の部分書込みを防ぐ。

Storeは`packets`, `reports`, `import_events`, `review_events`を保持する。packetはsource/source version/claim evidence/quant observation/milestone candidateを束ねる。IDはpacketのcategoryごとに安定し、同一ID・異なる内容は衝突とする。再取込のfingerprintから`generated_at`, `retrieved_at`, `reconstructed_at`を除くため時計差だけで新revisionにしない。実際のimport時刻は`import_events`へ記録される。Review event Schemaはaccept/reject/correction/retractの追記eventを定義するが、今回それを書き込む承認CLIは設けず、候補を自動承認しない。

## 2. フィールドの意味

| object | 主フィールド | 意味・注意 |
|---|---|---|
| source | `source_id`, publisher/title/type, canonical/archive URL, terms | 発行元・資料の識別。source種別とverificationを分離。URLはmetadataのみで自動取得しない。 |
| source version | `source_version_id`, document version, publication/version/available dates + precision, archive capture, retrieval, hash, license/reuse | 同じcanonical URLの異なる版を分ける。archive capture/hashは内容同一性・保存の補助で、当時の公表/利用可能性の証明ではない。 |
| evidence | `evidence_id`, source version, claim, locator, mode/as-of, relation/strength/maturity, temporal status, review | 出典が支える最小claim。`evidence_relation`は支持/反証/背景/不明、`evidence_strength`は確からしさ、`maturity`は成果の実装段階を表し、別概念。1資料から複数claim可。 |
| quantitative observation | indicator/region/period/value/unit, series definition/version/base/vintage, source/evidence refs, mode/as-of/revision | `value: null`は欠測、`0`は実測ゼロ。異なるmode/vintage/seriesは別record。訂正は新ID・`supersedes_id`で追加。 |
| milestone candidate | event/publication/availability dates, contemporaneous and retrospective importance, maturity, evidence | 当時重要性と後年重要性を分離。未レビュー候補は正式milestoneではない。 |
| report | as-of/period/mode, evidence/observation/milestone refs, H1-H7 assessments, coverage, review, revision | 適格根拠へ追跡可能。PIT reportはeligibleで同modeの根拠だけを参照する。現行MonthlyReportとは別Schema。 |
| review event | record, reviewer, decision, time, rationale, refs, method version | accept/reject/correction/retractをappend-onlyで記録する設計。過去イベントを編集せず追記。 |

### 仮説との根拠の直接性（schema 1.0後方互換拡張）

Evidenceの任意field `hypothesis_evidence_links` は、各仮説との関係について`hypothesis_id`、`directness`、`rationale`を記録します。`directness`は`direct`（仮説の対象を直接観測）、`indirect`（関連する一部分・先行要因を観測）、`contextual`（周辺条件）です。仮説ごとに異なる直接性を指定できます。既存の`evidence_relation`（支持/反証等の方向）、`evidence_strength`（確からしさ）、`maturity`（成果の実装段階）とは独立です。directnessリンクを使うpacketでは、`related_hypotheses`の各IDについて一つずつ重複なく指定します。reportの各仮説評価は任意の`evidence_links`でこの直接性と方向を引き継ぎ、validatorがpacketとの一致を検査します。古いpacket/reportにはfield追加を要求しません。

各日付値は`{value, precision, timezone, evidence}`を持ち、精度を`datetime/date/month/year/unknown`で表現します。存在しない時刻を補完しません。実際の取得時刻と再構成時刻はUTCのtimezone-aware timestampです。

Phase 8C-3R-1では任意の後方互換フィールドとしてsource-versionの`acquisition_status`と`retrieval_validation`、evidenceの`content_review_status`/`content_review_method`、仮説リンクの`relation`/`admissibility`/`admissibility_reason`を追加。各段階の欠損はunknown/unassessedであり、usableを推定しません。運用判断は[証拠採用方針](historical-evidence-admissibility.md)を参照してください。

## 3. 観測モード

- `contemporaneous`: 当時作成された観測記録。
- `point_in_time_reconstruction`: 当時利用可能な資料で現在から再構成。
- `retrospective_revised`: 現在の改訂済み統計を使う過去分析。
- `retrospective_evaluation`: 後年のベンチマーク・評価法を過去対象へ適用。

同じ期間でもrecordを混ぜません。後二者はPITレポートの根拠になれませんが、削除せず独立分析用に保存可能です。既存live observationsにmodeを後付けしていません。

## 4. Revision・訂正・レビュー

通常の同一packet再取込はno-op。packet IDが同じで内容が異なる場合、record IDが同じで安定内容が異なる場合は衝突エラー。正当な訂正は新record IDとrevision、`supersedes_id`を追加します。Source versionはcontent hashの違いで別IDにし、古い版を保持します。撤回はreview eventに残す設計です。schema/validatorは内容の事実性を承認しません。初期値はすべて`unreviewed`です。

## 5. 実装CLI

```bash
uv run python -m pipeline.historical validate-packet packet.json
uv run python -m pipeline.historical check-eligibility packet.json
uv run python -m pipeline.historical import-packet packet.json --dry-run
uv run python -m pipeline.historical import-packet packet.json --output-dir /tmp/historical-review-store
uv run python -m pipeline.historical validate-report report.json --store /tmp/historical-review-store/store.json
uv run python -m pipeline.historical validate-store /tmp/historical-review-store/store.json
```

Importにはdry-runか明示出力先のどちらかが必須。既存のrealtime observation pathまたはその親を拒否し、`..`を拒否します。JSON重複key、size/record上限、URL scheme/credential、参照切れ、ID衝突、Schema違反は拒否。packet全体を検証してから一つのstore fileをatomic writeします。CLIはURLをfetchせず、外部本文の指示も実行しません。

## 6. 現段階の限界

validatorが確認するのは入力形式・参照・日時からの暫定適格性だけで、URL内容、資料の真正性、claimの正確性、利用条件の正しさを自動証明しません。`verification_status`と`review_status`は別。PIT日時適格性がeligibleでも承認済み観測・仮説評価ではありません。利用条件不明の情報はmetadata/短い独自要約に制限し、原文/データ本文を保存しないでください。

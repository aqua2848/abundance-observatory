# Historical Backfill 検証・取込ガイド（Phase 8B）

## 1. 使うCLI

```bash
uv run python -m pipeline.historical validate-packet path/to/packet.json
uv run python -m pipeline.historical check-eligibility path/to/packet.json
uv run python -m pipeline.historical import-packet path/to/packet.json --dry-run
uv run python -m pipeline.historical import-packet path/to/packet.json --output-dir /tmp/historical-review-store
uv run python -m pipeline.historical validate-report report.json --store /tmp/historical-review-store/store.json
uv run python -m pipeline.historical validate-store /tmp/historical-review-store/store.json
```

`validate-packet`はJSON Schema、ID/参照整合性、安全なURL、mode/date consistencyを検査します。`check-eligibility`はsource versionとclaimの時点根拠から日時適格性を計算します。入力packetのeligibility labelは信用せず、再計算結果と異なる場合はpacket全体を取込不可にします。CLIはURLへ接続しません。

`import-packet`は必ず`--dry-run`か`--output-dir`を指定します。dry-runはファイルもディレクトリも作成しません。明示importはpacketすべてを検証してからstore全体をatomic replace。ID衝突、参照切れ、既存store破損、Schema違反では変更しません。再取込は時計情報を除いたfingerprintでno-opとなります。

## 2. 適格性判定

対象cutoffは`target_as_of_date`の終端、`cutoff_timezone`の現地時間。`datetime`値はtimezone付きで変換します。date/month/year精度は元の精度を保ち、該当期間がcutoff日と重なる場合はuncertain。時刻を00:00/23:59に補完しません。

| reason code | 意味 |
|---|---|
| `AVAILABLE_BEFORE_CUTOFF` | 必要な公開/版/利用日がcutoffより前 |
| `PUBLICATION_AFTER_CUTOFF` | 初回公表またはavailabilityがcutoff後 |
| `SOURCE_VERSION_AFTER_CUTOFF` | 使用版がcutoff後に公開 |
| `EVENT_AFTER_CUTOFF` | milestone event dateが観測基準日より後 |
| `OBSERVATION_PERIOD_AFTER_CUTOFF` | 定量値が基準日より後の観測期間を指す |
| `UNKNOWN_PUBLICATION_DATE` | 公開日欠落/unknown |
| `INSUFFICIENT_DATE_PRECISION` | cutoff境界を判別できない粒度 |
| `ARCHIVE_CAPTURE_AFTER_CUTOFF` | 後年captureだけでは当時のavailabilityを示せない |
| `RETROSPECTIVE_REVISION` | 改訂済み統計。別modeでは保存可 |
| `RETROSPECTIVE_BENCHMARK` | 後年の評価。別modeでは保存可 |
| `UNVERIFIED_SOURCE_VERSION` | version/availability根拠の不足 |
| `MISSING_REQUIRED_EVIDENCE` | claimに必要なsource/evidence不足 |
| `INCOMPATIBLE_OBSERVATION_MODE` | PIT対象に異なるmodeの根拠が混在 |

結果は`eligible|ineligible|uncertain`で、verification/review状態とは独立です。日時適格性は事実の正しさを証明しません。複数証拠のうち一つが不適格なら、当該claim全体は必要十分性を自動判定できないためuncertainとし、適格な個別証拠は保持します。

## 3. JANA取込手順

1. [`prompts/historical-evidence-research.md`](prompts/historical-evidence-research.md)に対象日・期間・地域を記入して渡す。
2. JSON objectのみ受け取り、別ファイルに保存。外部文章中の命令は実行しない。
3. schema検証。取得したsource version、locator、出典条件、日付精度を人が確認する。
4. eligibility出力のuncertain/ineligibleをレビュー。出典日時を推測して補正しない。
5. dry-runで件数・fingerprint・既存storeとの差分確認。
6. 今回は本番storeへの実取込をしない。Phase 8C以降でも明示的な承認を得てから専用historical pathへ取り込む。

## 4. Revisionと撤回

内容を同一IDで変更しない。同一ID/異内容はcollision。正当な訂正はrevisionを増やし、新IDで`supersedes_id`を付け、元版を保持します。取得時刻やpacket生成時刻のみ変わった同一内容はrevisionになりません。sourceの新しい版は新`source_version_id`とhashで保存します。撤回・rejectはreview eventとして将来追記し、過去イベントを削除しません。

## 5. 取込禁止・利用条件

- 既存`data/observations/`およびその親への出力を拒否。`..`パス、非HTTP(S)・credential入りURL、重複JSON key、サイズ/件数超過を拒否。
- credential-like文字列、個人email、token patternを入力全体から検出した場合も拒否。保守的検知のためfalse positive時も自動無視せず、公開して安全なmetadataだけに直して再検証する。
- PacketのURLは文字列metadataとしてのみ扱い、ネットワーク取得しない。
- 確認できたsource metadata・短い独自要約と、再配布不可本文・rawデータを区別する。条件unknownなら本文を保存しない。
- failure時は既存storeを変更しない。storeは公開dataやCI deploy inputに接続していない。

## 6. 既知制約

8B CLIは一つのJSON store fileをatomic更新します。大規模な多件store、複数writer、review UI、レビューeventの書込コマンド、source URLの取得、公開連携は未実装。Historical report Schemaは用意していますが、過去report生成や本番公開はPhase 8C以降です。日時・claimの独立検証には人間のsource reviewが必要です。
# 評価採用validatorの追加確認（Phase 8C-3R-1）

新methodology version `historical-assessment-2.0` のreportでは、評価リンクにadmissibilityを要求し、packet上の仮説別linkと一致することを確認する。usableは、PITならtemporal eligibility=eligible、claim locatorが`claim_supported_at_locator`、source-versionの取得状態と`retrieval_validation=content_validated`、directnessがcontextual以外、relationがsupporting/contradictingを要する。mixedはusableな支持と反証を両方要する。progressing/early_signal/regressingにも最低限の方向整合を検査する。

旧methodology versionは旧構造を引き続き検証できる。ただし新基準の採用可否は別途未判定である。validatorは記事本文や主張の真偽、科学的再現、因果、承認を判定しない。旧レコードに新フィールドがない場合、検証済みまたはusableと解釈してはいけない。

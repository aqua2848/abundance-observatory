# Historical Evidence Packet 仕様

Schema version `1.0`。機械判定の正本は[`schemas/historical/evidence-packet.schema.json`](../schemas/historical/evidence-packet.schema.json)、実装は`pipeline/historical.py`です。JANA向けpromptは[`docs/prompts/historical-evidence-research.md`](prompts/historical-evidence-research.md)。

## 1. Packet top-level

必須field: `packet_id`, `schema_version`, `target_as_of_date`, `search_period`, `target_regions`, `target_domains`, `search_strategy`, `search_queries`, `searched_sources`, `unavailable_sources`, `sources`, `source_versions`, `evidence`, `quantitative_observations`, `milestone_candidates`, `counterevidence`, `excluded_evidence`, `limitations`, `generated_at`, `generator_type`, `review_status`。Optional `cutoff_timezone` は時間検証のため実運用では必須相当で、IANA timezoneである必要があります。

`generator_type`: `human|llm_assisted|collector|codex_assisted|other`。`review_status`はpacket取込段階では`unreviewed`固定。調査主体がLLMでも強い証拠とは見なしません。

## 2. Sourceと版

`sources`はsource IDごとのpublisher/title/source type/canonical URL/archived URL/license/redistribution/attribution/verification/review/limitationsを含みます。`source_versions`は`source_version_id`とsource IDを結び、document version、初回公開・当該版公開・利用可能日時、各date precision、timezone、今回の`retrieved_at`、archive capture日時、availability根拠の説明・種類、SHA-256、利用条件、verification/reviewを保持します。

Archive captureがcutoff後で、そのcaptureのみをavailability根拠とするsource versionは`uncertain`です。capture後に得たhashが過去の公開日を証明することはありません。`availability_evidence_type`はdated release, archived capture, publication metadata, external citation, other, unknownから選びます。

## 3. Claim evidence

各`evidence`は1つの狭いclaim、`source_version_id`、`evidence_locator`（ページ・表・節・図・dataset series key等）、event date、対象期間、available date、as-of、mode、地域/領域、H1-H7候補、relation、strength、maturity、temporal eligibility/reason、comparability、verification/review、limitations/uncertainty、counterevidence IDs、取得/再構成日時を持ちます。

出典に明記された事実と分析者による解釈を混ぜません。H1-H7 linkは仮説の確定評価ではありません。`counterevidence`は独立claimとして証拠IDと対象claimを参照します。

## 4. 数値とmilestone candidate

数値はindicator、region、observation period、nullable value、unit、series definition/version、base year、vintage、source/evidence refs、as-of/mode/availability/retrieval/reconstruction、method version、eligibility、comparability、verification/review、revision/supersedes/limitationsを記録します。`null`をゼロへ変換しません。現行改訂系列や後年評価はそのmodeを維持します。

Milestone candidateはevent date、初回公開/available date、as-of/reconstructed time、title/independent summary、region/domain、hypotheses/evidence、relation/maturity、`contemporaneous_importance`と`retrospective_importance`の別値、strength/mode/eligibility/review/limitationsを保持します。すべて未レビューであり、正式公開対象ではありません。

## 5. 利用

1. JANAのJSON出力をテキストとして保存する。取得していない資料をURLだけで確認済みにしない。
2. `historical validate-packet`で構造・参照・安全性を確認。
3. `historical check-eligibility`で各claim/recordの再計算結果とreasonを確認。入力ラベルと一致しない場合は修正ではなく出典根拠を再確認。
4. 調査者がsource version・利用条件・claim・反証を手動review。
5. `historical import-packet --dry-run`。実データの書き込みは別承認後、明示store pathのみ。

Packetは出典ページを自動取得せず、データの正確さを保証せず、milestone/hypothesis assessmentを承認しません。

# Phase 8C-1 パイロット検証結果

## 実行結果

実資料packet `/tmp/abundance-historical-8c1/packet.json` は正式Schemaを通過した。過去観測本番namespaceには書き込まず、専用の`/tmp/abundance-historical-8c1/store/`でのみ検証した。

| 項目 | 結果 |
|---|---|
| validate-packet | PASS、sources 7 / versions 7 / evidence 13 / observations 12 / milestone candidates 0 |
| check-eligibility | PASS。証拠と定量レコード計25件のうちeligible 16、ineligible 9、uncertain 0 |
| import-packet --dry-run | PASS、書込みなし |
| 明示した隔離先へimport | PASS、1 packet追加 |
| validate-store | PASS、errors 0 |
| 同一packet再取込 | PASS、`no_change`, writes 0 |
| 再取込前後store比較 | byte単位で一致 |
| `data/observations/`前後hash | 全ファイル一致 |

不適格9件の内訳は、後年改訂6、後年ベンチマーク評価2、cutoff後公表1。8つのPIT定量レコード（CPI 3、MHLW 4、IRENA 1）はeligible。改訂系列3レコードと後年評価1レコードは後年分析モードとして保管され、PITには不適格。月別CPI 2022-12は時期検証claimのみで数値観測としては登録していない。

全記録の`review_status`は`unreviewed`。H1〜H7の正式評価、milestone登録、ATI算出、公開画面反映は行っていない。World Bank API失敗はpacketの`unavailable_sources`へ記録。

## Maintenance 01 再実行の検証結果（2026-12-06）

前回 `/tmp/abundance-historical-8c1/` に保存したpacket/store等は後続セッションから確認できず、今回のrunを一意なID `20261206T061228Z` で新規生成した。保存先は非公開領域`~/data/abundance-observatory/historical/phase-8c1/20261206T061228Z/`。本番historical namespace、realtime observations、正式仮説評価、ATI、公開ページは対象にしていない。

| 検証 | 今回の結果 |
|---|---|
| validate-packet | PASS。source 6 / version 6 / evidence 9 / quantitative observation 15 / milestone candidate 0 |
| check-eligibility | PASS。evidenceと定量観測の合計24件: eligible 9 / ineligible 15 / uncertain 0（evidence: eligible 2, ineligible 7。observation: eligible 7, ineligible 8） |
| import-packet --dry-run | PASS。書込みなし。fingerprint `42bba4ed…9807f63` |
| 明示した非公開storeへの取込 | PASS。初回 `imported`, writes 1 |
| validate-store | PASS、errors 0 |
| 同一packet再取込 | PASS。`no_change`, writes 0。追加確認でもstoreのSHA-256前後一致 |
| packet review state | 全record `unreviewed` |
| 本番historical/liveデータ | 取込・変更なし |
| live observations SHA-256 | 9ファイルすべて事前取得hashと一致 |
| lockfile / snapshot | `uv.lock` hash不変。snapshot生成は既存2026-12 snapshotを検出し追加なし |

今回のpacketは前回と構成が異なる。METRは2022年以前に公開された3モデルのp50/p80を`retrospective_evaluation`として6レコード記録したが、評価日がデータにないため、当時の能力やPIT根拠として扱わない。current linked CPIは2022-11/12を2025=100で記録し、前回の当時版・改訂版分離を再現できた。World Bank Giniは数値を取得できず、別の有効JSON応答もvalue=nullだった。IRENA本文は5 MB取得上限超過で未取得。曖昧・不確かな日時を作らず、取得失敗と未観測をそのまま保持した。

成果物内に原資料・HTTP headers・packet・store・generator scripts・validation logs・inventoryを保存し、`SHA256SUMS`でrun内ファイルの完全性を検証した。資料の公開可否と非公開の再検証用保存を分け、原資料はGitへ追加しない。

## 実資料に対する期待判定との照合

| ケース | 実資料 | 人間の期待 | Validator | 判定 |
|---|---|---|---|---|
| cutoff前の当時資料 | 2022年11月CPI (12/23)、MHLW 10月速報 (12/06)、IRENA 2021 report (2022年7月) | eligible候補 | eligible | 一致。ただし内容の独立検証・review承認とは別 |
| 対象月は過去だが公表後 | 2022年12月CPI (2023/01/20) | PIT除外 | ineligible / `PUBLICATION_AFTER_CUTOFF` | 一致 |
| 現行CPI接続系列 | 2025=100 long series, update 2026/11/20 | revised modeに分離 | ineligible / `RETROSPECTIVE_REVISION` | 一致 |
| 後年改訂労働統計 | 2022 annual confirmed (2023/02/24) | PIT除外、改訂モード保管 | ineligible / `RETROSPECTIVE_REVISION` | 一致 |
| 後年AI評価 | METR TH1.0 current raw row for 2022 model, evaluation date absent | 後年評価・PIT不適格 | ineligible / `RETROSPECTIVE_BENCHMARK` | 一致 |
| 資料日・版日不明 | 実資料packetでは発見なし | uncertain | 既存合成境界テストの対象 | 実資料パイロットでは未実証 |

Validatorは日時メタデータを機械照合する。PDF内容や数値の正しさ、当時一般にアクセス可能だった事実、claimの十分な裏付けを自動証明しない。IRENA reportの正確な日付とページlocator、MHLWの利用規約の個別適用、METR再配布条件はレビュー課題。

## CPI系列の比較注意

当時の2022年11月総合指数は2020=100で103.9。現行接続系列は2025=100で92.8。同じ商品バスケットの単純な指数基準換算を含むため、この差は価格低下でも統計改訂量でもない。2022年12月値104.1（2020=100）は2023年1月20日公表で、PIT適格ではない。一方、現在系列に表示される2022年12月値93.0（2025=100）は後年の接続値。指数水準ではなく、各基準で公表された前年同月比を利用する場合も、どの公表版の変化率か保持する。

総務省は2025年基準系列で2024年12月以前の旧基準指数を2025=100へ接続し、接続指数から変化率を再計算しないとしている。よって本packetは当時版と現行接続系列を独立mode・seriesとして記録した。

## Coverage（調査状況のみ）

| 分類 | 件数 |
|---|---:|
| 領域別evidence: living-cost-access / employment / energy / intellectual-labor | 6 / 5 / 1 / 1 |
| H1〜H7別証拠参照 | H1:1, H2:0, H3:1, H4:7, H5:2, H6:11, H7:0 |
| 地域別 | JP:11, World:2 |
| mode別evidence | PIT reconstruction:9, retrospective_revised:3, retrospective_evaluation:1 |
| 関係 | supporting:1, contradicting:1, contextual:11, undetermined:0 |
| 未確認/取得失敗 | WDI API 1件。IRENA全PDF取得未実施 |
| 再配布制約 | metadata_only/unknownの資料7版。原文バイナリは保存・公開していない |

この件数は検索した資料の偏りを示し、社会進展や仮説状態を表すスコアではない。

## 限界と次のレビュー

- 日本CPIは当時版のPDFを確認したが、同一対象系列での現行接続データは後年データとして分離済み。基準値間の再計算・改定の詳細分析は未実施。
- MHLW速報/確報の項目定義・調査対象に注意し、同じ母集団/系列かを追加照合する。
- IRENA資料の完全なPDFを取得していない。該当表のlocatorと再利用条件を人手で再確認する。
- METR評価日の欠落とデータ利用条件が残る。数値は隔離packet内だけにある。
- WDIは応答がJSONでなかったため、値は未取得。
- 未確認・未レビューのclaimを正式な過去評価に流用しない。

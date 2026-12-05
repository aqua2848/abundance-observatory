# 運用開始ベースライン

基準日時: 2026-12-05 (JST)

この記録は継続運用開始時点の状態を固定するためのものです。観測カバレッジは運用状況であり、充足社会への進展度ではありません。

## 基準状態

| 項目 | 基準値 |
|---|---|
| GitHub main / 運用開始基準commit | `c422299fef1a35da26106d5a7215b091d109ac50` |
| 指標定義 | 26（自動更新対象14、手動更新対象12） |
| 保存済み観測レコード | 370（JSON観測ファイル、revisionを含む） |
| 最新系列レコード | 252（通常系列140、METR系列112。通常系列には`not_collected` 1件を含む） |
| 最新有効観測レコード | 251（通常系列139、METR系列112） |
| AI公式価格記録 | 5（手動確認台帳。JSON観測レコード数には含めない） |
| 観測シグナル | 19（自動生成・未レビューを含む） |
| 仮説評価 | H1〜H7すべて`insufficient_evidence`、未レビュー |
| 月次レポート | 2026-12 `baseline`、未レビュー。今回の最終collector確認ではレポートworkflowを実行していない |
| マイルストーン候補 | 最新Artifactログ上40件、すべて重要度`unknown`、Issue作成なし。個別内訳はArtifact本体を取得できず未確認 |

## 10領域のcoverage

「定義済み」は指標カタログ、「観測済み」は保存データに定義された系列があることを示します。`intelligence`のMETRは112系列のモデル・評価条件を個別保持します。AI価格5件は別台帳です。

| 領域 | 定義済み | 観測済み定義 | 自動更新設定 | 手動更新設定 | 注記 |
|---|---:|---:|---:|---:|---|
| intelligence | 2 | 2 | 1 | 1 | METR、AI推論価格 |
| science | 0 | 0 | 0 | 0 | 定量指標未定義 |
| robotics | 1 | 1 | 0 | 1 | 産業用ロボット生産 |
| energy | 9 | 9 | 1 | 8 | 手動のLCOE・蓄電費用を含む |
| production | 0 | 0 | 0 | 0 | 定量指標未定義 |
| work | 6 | 6 | 4 | 2 | 労働関連。実質賃金の直接指数系列は未観測 |
| institutions | 1 | 1 | 1 | 0 | 所得保障制度の情報源を観測 |
| living-cost | 5 | 5 | 5 | 0 | CPI、2026-10まで |
| distribution | 1 | 1 | 1 | 0 | Gini等。国・年別の公表遅延あり |
| health | 1 | 1 | 1 | 0 | 公開統計の観測系列 |

領域別の指標定義数は合計26。更新方式別の14/12はカタログ上の対象数であり、各collectorの全回の成功を意味しません。実行履歴の永続的な一覧は現在ありません。

## v1.0運用開始時の最終実環境実行

- `Update technology and Japan labour observations`: [run 47488247600](https://github.com/aqua2848/abundance-observatory/actions/runs/47488247600) 成功、対象commit `e43663740048572f3f87fd1fdbbfe82709b2dfd2`。METR/MHLWは0件追加、公式CPI CSVは最新期間を検証しrevision追加0。Schema検証（METR 224、労働7、CPI 115）と10件のsnapshot schema検証が成功。2026-12 snapshot `79a1c19093ef93fdee964b20`を追加し、signal検知は新規0。
- 上記runのcommit [c422299](https://github.com/aqua2848/abundance-observatory/commit/c422299fef1a35da26106d5a7215b091d109ac50)は観測値やsignalの追加ではないが、METRの自動更新設定に伴う設定hash snapshotと、安定化したcollector運用状態の`rule-status.json`差分（手動更新対象13→12、失敗評価件数2→0）を記録したため妥当。Pages deploy [run 47488273712](https://github.com/aqua2848/abundance-observatory/actions/runs/47488273712) 成功。
- `Update WDI observations`: [run 47488384465](https://github.com/aqua2848/abundance-observatory/actions/runs/47488384465) 成功、対象commit c422299。WDI 9件、Gini 1件を取得し、正規化・品質/Schema検証、snapshot検証、signal検知が成功。新規revision・signalなし。IPv4 World Bank APIはHTTP 200、IPv6はrunnerから経路なし。完全な差分なしのためcommit・deployなし。
- Pagesはc422299を対象にdeploy成功。WDI runで不要commitが発生しないことを確認。technology/labour runは生成物差分があったためcommitが必要だった。
- 今回の最終確認では月次レポートworkflowを新規実行していない。直近記録済みのrun `47484293571`は2026-11向けbaseline previewのdry-runであり、今回のE2E検証とは区別する。
- v1.0基準時のPages URLはHTTP 200。最新deployment runは上記参照。公開サイトの最新表示確認はdeployment後のCI/Pages確認で記録する。

## 未解決のデータ品質事項

- CPIの110レコード（2025-01〜2026-10、5品目系列）に、生成日時より未来の`retrieved_at`がある。発生元を確定できていない。既存日時は削除・改変せず、裏付け資料もないため訂正を保留する。
- METRの最新release dateは2026-04-07。これは評価日・公開日・取得日ではない。METRの更新停止状態を表示し、以降の最新データを得られたという扱いにしない。
- Phase 4.8の259件はその時点の保存行数。Phase 7の141件は当時のレポートのユニーク化結果で、140件の通常キーとMETRを誤って1件に集約した値。現在はrevision/評価条件を分けて252系列行を識別する。
- Phase 4.6候補72件とPhase 4.7の保持62件の差は、元履歴を確認できず原因不明。既知の履歴欠損として維持する。
- 最新milestone Artifactは90日で期限切れ。現在のログで確認可能なのは総数40・重要度unknown 40まで。恒久履歴の内訳は未確認。
- 実データの差分がなかったため、変更観測値からsignal、commit、Pagesまでの本番経路は未検証。
- 共有checkout `/home/aqua/work/abundance-observatory` はHEAD `41be1d9`でGitHub mainより40コミット遅れ、23 tracked modified / 18 untracked、stagedなし。既存作業を保存し、本監査の変更には使用しない。
- 正式作業cloneは`/home/aqua/work/abundance-observatory-main`。運用基準時点ではorigin/mainとHEADがc422299で一致しclean。GitHub CLIの保存認証は無効。Node 18.19.1はNode 24 LTS要件を満たさず、環境変更は行っていない。

## 次回確認

- 次の月次collector後にCPI/WDI/Gini no-diffとsignal rule-statusの安定性を確認。
- 2027-01-03 12:00 UTC (21:00 JST)に予定される月次レポートで、2026-12を締める。`monthly_final`はカレンダー月終了を示し、全統計が確報である保証ではない。
- CPI将来日時110件は根拠が得られた場合のみ、追記訂正を計画。
- milestone Artifactが期限切れになる前に、候補台帳の恒久保存方式を決定。
- 次回予定: weekly milestone digest 2026-12-07 08:30 UTC / 17:30 JST、WDI 2027-01-01 07:20 UTC / 16:20 JST、technology/labour 2027-01-01 09:00 UTC / 18:00 JST、2026-12月次レポート 2027-01-03 12:00 UTC / 21:00 JST。
- 運用開始状態はPhase 7.1完了・Abundance Observatory v1.0（2026-12-05 JST）。これは運用ラベルであり、Git tag/Releaseではない。Phase 4の編集レビュー条件と未承認マイルストーン状態は維持。

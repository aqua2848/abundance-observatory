# 運用開始ベースライン

基準日時: 2026-12-05 (JST)

この記録は継続運用開始時点の状態を固定するためのものです。観測カバレッジは運用状況であり、充足社会への進展度ではありません。

## 基準状態

| 項目 | 基準値 |
|---|---|
| GitHub main | `be575efd77000b70f7e1a560b6f544911cf5b605` |
| 指標定義 | 26（自動更新対象14、手動更新対象12） |
| 保存済み観測レコード | 370（JSON観測ファイル、revisionを含む） |
| 最新系列レコード | 252（通常系列140、METR系列112。通常系列には`not_collected` 1件を含む） |
| 最新有効観測レコード | 251（通常系列139、METR系列112） |
| AI公式価格記録 | 5（手動確認台帳。JSON観測レコード数には含めない） |
| 観測シグナル | 19（自動生成・未レビューを含む） |
| 仮説評価 | H1〜H7すべて`insufficient_evidence`、未レビュー |
| 月次レポート | 2026-12 `baseline`、未レビュー。workflow実行はdry-runのため新規永続化なし |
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

## 最新の実環境実行

- `update-observations`: run `47484147887` 成功。METR・厚労省・総務省CSV取得、Schema/品質、snapshot、signal検知成功。観測差分なし、signal新規0。
- `update-wdi`: run `47484203807` 成功。WDI 9件、Gini 1件を取得、revision追加なし、snapshot検証・signal検知成功。IPv4 API応答200。IPv6はrunner経路なし。
- `monthly-report`: run `47484293571` 成功。2026-11のbaseline previewのみ。dry-runのため永続化・検証step・commit/deployはスキップ。
- no-diffであっても、両collector runは`rule-status.json`内のcollector入力件数の違いだけでcommitを生成した。評価要約を安定化し、failure signalを同一collector・同日でdedupeする修正をpushした。単体テストとCIはpassしたが、修正後のcollector実行によるno-diff確認は未実施。
- 修正版commit `be575efd77000b70f7e1a560b6f544911cf5b605`のCI、Pages deploy、public browser checkは成功。Playwrightは1440/768/390pxで3/3、scroll width一致、console/network errorなし。Browser Artifact [15919345350](https://github.com/aqua2848/abundance-observatory/actions/runs/47487171704/artifacts/15919345350)は7日保持。
- Pages URLはHTTP 200。参照JS 756,822 bytes、CSS 58,265 bytes。World Bank/METR/価格/Radar/レポート一覧の公開JSONもHTTP 200。

## 未解決のデータ品質事項

- CPIの110レコード（2025-01〜2026-10、5品目系列）に、生成日時より未来の`retrieved_at`がある。発生元を確定できていない。既存日時は削除・改変せず、裏付け資料もないため訂正を保留する。
- METRの最新release dateは2026-04-07。これは評価日・公開日・取得日ではない。METRの更新停止状態を表示し、以降の最新データを得られたという扱いにしない。
- Phase 4.8の259件はその時点の保存行数。Phase 7の141件は当時のレポートのユニーク化結果で、140件の通常キーとMETRを誤って1件に集約した値。現在はrevision/評価条件を分けて252系列行を識別する。
- Phase 4.6候補72件とPhase 4.7の保持62件の差は、元履歴を確認できず原因不明。既知の履歴欠損として維持する。
- 最新milestone Artifactは90日で期限切れ。現在のログで確認可能なのは総数40・重要度unknown 40まで。恒久履歴の内訳は未確認。
- 実データの差分がなかったため、変更観測値からsignal、commit、Pagesまでの本番経路は未検証。
- 共有checkout `/home/aqua/work/abundance-observatory` はHEAD `41be1d9`でGitHub mainより40コミット遅れ、23 tracked modified / 18 untracked、stagedなし。既存作業を保存し、本監査の変更には使用しない。

## 次回確認

- 次の月次collector後にCPI/WDI/Gini no-diffとsignal rule-statusの安定性を確認。
- 2027-01-03 12:00 UTC (21:00 JST)に予定される月次レポートで、2026-12を締める。`monthly_final`はカレンダー月終了を示し、全統計が確報である保証ではない。
- CPI将来日時110件は根拠が得られた場合のみ、追記訂正を計画。
- milestone Artifactが期限切れになる前に、候補台帳の恒久保存方式を決定。

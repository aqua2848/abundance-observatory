# 運用手順書

この手順書は通常確認を月30分程度に収めることを目標にする。ここでいう通常確認はダッシュボード、Actionsの結果、週次digestの確認を指す。手動指標の公式値が更新され、調査・記録が必要になった月は追加作業が発生する。現状は手動指標が13項目あり、すべての情報源を毎月詳しく確認する運用は30分を超えるため、期限台帳に従って対象を絞る。

## 1. ダッシュボード

1. [公開ダッシュボード](https://aqua2848.github.io/abundance-observatory/)を開く。
2. Overviewで最新の実測値、鮮度、未観測、更新状態を確認する。
3. 画面上の「未連携」はActions履歴が画面に取り込まれていない意味で、更新成功を示さない。ATIは算出不可のまま扱う。
4. 領域画面では、DEMO・実測・未観測を見分け、CPIを生活費や生活水準そのものと解釈しない。

目安: 月5分。

## 2. 自動更新の成功・失敗

1. GitHubの[Actions](https://github.com/aqua2848/abundance-observatory/actions)を開く。
2. 次のworkflowを確認する。
   - `Update WDI observations`: 月次のWDIとGini
   - `Update technology and Japan labour observations`: METR、厚労省労働統計、CPI
   - `Collect milestone candidates (review required)`: 週次digest
   - `Deploy to GitHub Pages`: 公開反映
3. Runの結論だけでなく、各stepを開く。collector stepの`continue-on-error`により、CPI取得が失敗してもworkflow全体が成功する場合がある。
4. データ差分がないrunはcommitされない。snapshotが同月・同入力で既にある場合も新規追加されない。
5. データcollectorがcommitした場合は、そのcommit後に起動したPages deployが成功していることを確認する。Public browser checkが起動している場合はその結果も確認する。

目安: 月5分。失敗時の調査時間は別。

## 3. 手動更新指標

確認対象、次回期限、頻度、出典、手順、所要時間は[`config/manual_update_registry.json`](../config/manual_update_registry.json)が正本で、Overviewにも期限状況が表示される。

1. 次回期限を超えた指標と、30日以内に期限を迎える指標だけを確認する。
2. 同じ情報源の指標はまとめて公式ページを確認する。METR評価版、厚労省の速報/確報、ロボット生産、IRENA価格表、AI各社の価格条件を混同しない。
3. 値や定義に更新があった場合は、Codexに出典ページとともに更新を依頼する。記録は追記し、値の欠損を0にせず、過去値を書き換えない。
4. CPI collectorは統計局の2025年基準CSVを対象とし、CP932・先頭6行のメタデータ・公式品目コード・YYYYMM形式の実データを処理する。修正版のGitHub Actions実行が成功し、Pages反映まで確認できるまでは、予定スケジュールを更新成功とみなさない。

目安: 定例確認は月10分以内を目指す。値が更新された場合はデータ検証と追記の時間が追加される。すべての手動指標を台帳の推定時間どおり確認すると月30分を超えるため、期限と実際の公表更新を優先する。

## 4. 週次digest

1. Actionsから`Collect milestone candidates (review required)`の最新成功runを開く。
2. `milestone-candidate-state` Artifactから`report.json`と`queue.json`を取得する（Artifact保持は90日）。
3. 前回成功runのArtifactも90日以内に取得できる場合、candidate ID集合とreview_statusを比較する。意図しない削除、件数不一致、レビュー状態の変化があれば、採用前にCodexへ確認を依頼する。
4. `weekly_digest`の優先3件を先に確認し、続いて最大10件のレビュー対象を見る。残りは次回へ繰り越される。
5. `source_date`、`source_date_type`、`event_date`、`planned_date`を分ける。日付がnullまたは予定日なら、実績扱いしない。
6. タイトル・登録情報だけの候補は「メタデータ確認」とする。本文、結果、独立検証、実用化、社会的影響を確認したとは扱わない。

仮説評価画面では評価状態と証拠強度を分けて確認する。`観測不足`は停滞を意味しない。初回評価は人手レビュー待ちで、未承認マイルストーンは根拠に使用しない。

仮説評価画面では評価状態と証拠強度を別々に確認する。`観測不足`は停滞を意味しない。初回評価は人手レビュー待ちで、未承認マイルストーンを根拠にしない。

## 5. 候補のレビューと正式マイルストーン

候補のURLから一次情報を確認し、主張、測定方法、公開/イベント日、独立検証、成熟度、対象集団、進展・停滞・失敗・撤回・社会的影響を記録する。重要度と領域は暫定分類として再評価する。

候補が重要と判断されたらCodexに、candidate ID、根拠URL、確認結果、レビュー判断を伝え、記録の更新案を依頼する。正式公開はSchema検証とレビュー根拠を伴う別の変更として扱う。digest掲載、Issue作成、ラベルだけでは承認済みにしない。Issueを使う場合も、候補Issue作成が明示承認されるまでは作成しない。

## 6. 更新失敗時

1. 該当runの失敗step、HTTP/DNSログ、collectorのエラーを確認する。
2. 取得失敗時は既存データが保持されたか確認し、値を手で推測して埋めない。
3. 同じ失敗が続く場合は、run URL、workflow名、失敗step、直近成功日時をCodexに渡す。
4. collectorの修正後はテストとdry-run/手動workflowで検証する。差分がなければ空コミットを作らない。

## 7. Codexへの依頼方法

以下を含めて依頼する。

- Actions run URLまたはrun ID
- 失敗したworkflow/stepと発生日時
- 期待した結果と実際の結果
- 取得対象の指標またはcandidate ID
- 希望する対応範囲（調査のみ、最小修正、再検証、push/deploy）

例: 「run `...`のCPI collectorで期間ヘッダー解析が失敗しました。公式CSVの現在の形式と原因を調べ、既存値保持テストを含む最小修正を行い、Actionsと公開データまで確認してください。」

## 8. 月間時間の目安

- Overviewと更新run確認: 約10分/月
- 週次digestの候補確認: 約5分×週1回（約20分/月）
- 合計: 通常時約30分/月

公式情報源に新しい値があり、手動指標を追記する月はこの目安を超える。手動指標13項目すべての定期確認を月30分で完了する状態にはまだ達していない。

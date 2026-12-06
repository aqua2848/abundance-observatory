# 運用手順書

## 正式な作業環境

唯一の正式なローカル作業cloneは`/home/aqua/work/abundance-observatory`です。remoteは`https://github.com/aqua2848/abundance-observatory.git`、branchは`main`です。以前のcloneは`/home/aqua/backups/abundance-observatory-legacy-20261206/abundance-observatory`へ退避し、変更・履歴を保持しています。作業前に正式cloneで`git status`を確認し、必要なら`git pull --ff-only`で同期します。退避cloneを編集・統合・削除しないでください。

ローカル確認にはNode.js 24 LTS、Python 3.12+、uvが必要です。確認時のローカルNodeは18.19.1で要件外でした。Nodeの変更は行っていません。Actions runnerではNode 24を使用しています。ローカルNode変更やGitHub CLI認証の再設定が必要な場合は、ユーザーの承認後に行います。GitHub CLIの保存認証は現時点で無効です。

この手順書は通常確認を月30分程度に収めることを目標にする。ここでいう通常確認はダッシュボード、Actionsの結果、週次digestの確認を指す。手動指標の公式値が更新され、調査・記録が必要になった月は追加作業が発生する。現状は手動指標が12項目あり、すべての情報源を毎月詳しく確認する運用は30分を超えるため、期限台帳に従って対象を絞る。

## 非公開の調査成果物

歴史的バックフィルの原資料、HTTPヘッダー、Evidence packet、検証store、生成スクリプト、検証ログは、公開リポジトリとは別の`~/data/abundance-observatory/`に保管する。資料の公開可否と、再検証用にローカル保存する必要性は別々に判断する。再配布条件が未確認または限定的な資料はGitへ追加しない。

Phase 8C-1の再実行成果物は`~/data/abundance-observatory/historical/phase-8c1/20261206T061228Z/`に保存した。セッション終了前に通常WSL2ターミナルからファイルが見えること、ディレクトリ権限が`700`であること、`SHA256SUMS`が通ることを確認する。再取得は元成果物の復元ではなく、新しい資料版・取得時刻として記録する。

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

公式情報源に新しい値があり、手動指標を追記する月はこの目安を超える。手動指標12項目すべての定期確認を月30分で完了する状態にはまだ達していない。

## 9. Abundance Radar

1. ダッシュボードの「Abundance Radar」を開き、期間・領域・仮説・通知レベル・方向・レビュー状態を選んで確認する。
2. `WATCH`は人が先に確認する目安で、充足社会への進展評価ではない。自動生成signalはレビュー待ちとして表示される。
3. 詳細を開き、根拠、参照観測ID、比較可能性、鮮度、不確実性、注意事項を読む。METRはベンチマーク系列内の限定比較で、連続自律稼働時間ではない。
4. シグナルがない場合やcoverageに不足がある場合も、重要な変化がないとは結論しない。データ品質通知は社会の停滞/逆行と別に扱う。
5. レビュー・訂正・撤回はsignal本文を編集せず、Codexにsignal ID、根拠、希望する判断を伝える。正式マイルストーンや仮説評価への採用は別途レビューする。

## 10. シグナル検知の運用

定量観測workflowはsnapshot検証後に検知を実行し、観測履歴・signal履歴・coverageに差分がある場合だけcommitし、Pages deployを起動する。collector失敗時は旧観測を保持し、失敗イベントを運用通知として記録する。データ検証自体が失敗したrunでは検知・公開まで進めず、Actionsログで原因を調べる。

手元で候補だけ確認する場合は`uv run python -m pipeline.signals --dry-run`を実行する。公開ファイルは変更されない。履歴への`--apply`は承認済みActionsから実行する。人間レビューは追記イベントを使い、過去signalを直接書き換えない。

通常運用は月次Actionsと週次digestを合わせて約30分/月を目標とする。候補の一次情報確認には別途時間が必要で、収集品質が安定するまでは目標を超える可能性がある。

## 11. 定期workflowの時刻と締め切り

GitHub ActionsのスケジュールはUTCです。手動実行はGitHubの`Actions`からworkflowを開いて`Run workflow`を選び、ブランチ`main`を指定します。月次レポートは通常dry-runで内容を確かめ、永続化が必要な場合だけ承認済みの`dry_run=false`実行を選択します。

| Workflow | 目的 | UTC | JST | 依存・失敗時 |
|---|---|---:|---:|---|
| Update WDI observations | WDI/Gini取得、snapshot、signal | 毎月1日 07:20 | 16:20 | 既存値保護。成功時に変更があればcommit/deploy |
| Update technology and Japan labour observations | METR/CPI/労働統計、snapshot、signal | 毎月1日 09:00 | 18:00 | 既存値保護。成功時に変更があればcommit/deploy |
| Generate monthly observation report | 前月分の月次レポート | 毎月3日 12:00 | 21:00 | 前月カレンダー月の締め。取得遅延があれば不足を表示 |
| Collect milestone candidates | 週次digest Artifact | 毎週月曜 08:30 | 17:30 | dry-runのみ。Issue作成なし。Artifact保持90日 |

観測更新workflowどうしと月次レポートは、mainへの同時書き込みを避ける共通concurrency groupを設定しています。`monthly_final`は対象月が終了したことを示します。厚労省・国際機関等の統計が確報になったことを意味しません。更新失敗時は以前の観測データを保持し、run詳細の失敗stepを確認してください。

実行履歴を一元保存するcollector台帳はまだありません。成功・失敗日時や取得件数は各runのログから確認し、レポート上で履歴が見えない場合は未取得と扱います。no-diff実行が新たな公開commitを生まないことは、Phase 7.1の修正後Actionsでも確認します。

## 12. 既知の運用上の注意

- 観測レコードの`retrieved_at`がレポート生成日時より未来になっているCPIデータが110件あります。正しい日時を裏付ける証拠がないため、手作業で時刻を書き換えないでください。
- Phase 4.6の72候補とPhase 4.7の62候補の差は原因未確定の既知履歴欠損です。現状の最新Artifactは90日で期限切れになるため、内訳の恒久保存方法は未解決です。
- METRは評価系列として取得され、連続自律稼働時間ではありません。最新モデルrelease dateとデータ取得日時を分けて確認してください。
- 運用基準値、件数定義、最新実行runは[`operations-baseline.md`](operations-baseline.md)を参照してください。

## v1.0開始時の確認記録

2026-12-05 JSTにPhase 7.1の最終collector確認を実施しました。technology/labour run `47488247600`では新規観測・signalはありませんでしたが、設定hash snapshotと`rule-status.json`に正当な差分がありcommit/deploy済みです。WDI run `47488384465`は完全なno-diffでcommitなしです。run内容と残課題は[`operations-baseline.md`](operations-baseline.md)を参照してください。

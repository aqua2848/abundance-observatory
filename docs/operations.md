# 運用手順（MVP）

## ローカル開発

READMEの手順で`frontend`のVite開発サーバーを起動します。Pythonの検証CLIは`uv sync --extra dev`後、次のように実行します。

```bash
uv run python -m pipeline.cli data/observations/mvp.json
```

`data/observations/world_bank.json`にはWorld/Japan/USのWDI観測値を保存します。`mvp.json`は空のデータ契約fixtureです。DEMOチャート値は`frontend/src/data/demo.ts`にあり、観測データファイルへコピーしないでください。

## CI

Pull RequestとmainへのpushでフロントエンドのLint、型チェック、テスト、ビルドと、PythonのLint、テスト、観測・snapshot契約チェックを実施します。

## GitHub Pages公開

PagesのBuild and deployment sourceはGitHub Actionsに設定します。`main`へのpushまたはDeploy workflowの手動起動で静的ビルドをアップロードします。Viteのbaseはリポジトリ名`/abundance-observatory/`です。公開URLは`https://aqua2848.github.io/abundance-observatory/`を想定します。

## World Bank WDIデータ更新

選定済みの3系列（電力アクセス、基本的な衛生サービス、出生時平均余命）を手動で取得するには、リポジトリルートから実行します。

```bash
uv run python -m pipeline.collectors.world_bank
```

取得器は指標メタデータとWorld/Japan/USの値を取得し、すべてのリクエストと型検証に成功してから`data/observations/world_bank.json`へアトミックに反映します。同じ値は重複追加せず、訂正値は過去のレコードを残してrevisionを増やします。APIエラー、JSONエラー、スキーマ不整合時は出力ファイルを変更しません。空値を0に変換しません。

WDIデータセットのCC BY 4.0表示とWorld Bank追加条件を守り、各観測に元提供者、更新日、出典URLと帰属を記録します。利用条件が異なる旨の表示を確認した場合は、その系列の値を追加・配布せずに保留してください。収録済みの値はATI/軸スコアに使いません。

フロントエンドの`npm run dev`および`npm run build`は、ルートの観測JSONと指標台帳を`frontend/public/data/`へコピーします。この公開用コピーは生成物で、Gitには追加しません。データ更新後はREADMEの全品質確認を実行し、変更した観測JSON・設定と進捗記録をレビューします。

## 月次snapshot

月次の算出状態を生成・追記するには、リポジトリルートで実行します。

```bash
uv run python -m pipeline.snapshot
uv run python -m pipeline.snapshot_check schemas/snapshot.schema.json data/snapshots
```

現在はscore eligibleな指標がなく、各地域の軸スコアとATIはnullになります。snapshotにはその理由、入力観測ID、鮮度判定、方法論版と設定ハッシュを保存します。同じ月・同じ入力・同じ設定の再計算は重複記録せず、異なる計算結果は既存snapshotを残して追記します。

`.github/workflows/update-wdi.yml`は毎週月曜16:20 JST（07:20 UTC）または手動で収集とsnapshot生成を行い、検証後に差分がある場合のみdefault branchへcommitします。`contents: write`と`actions: write`はこの収集jobにだけ付与し、データ差分のpush後は`workflow_dispatch`でPagesデプロイを起動します。GitHubは`GITHUB_TOKEN`による通常のpushで別workflowを起動しないため、workflow_dispatchを明示的に使います。WDI取得と静的Pages配信に専用Secretsや有料APIは不要です。

## マイルストーンの追加・訂正

`data/milestones/records.json`へ新しいレコードを追加し、一次資料のURL、発生日、対象地域、方向、成熟度を確認します。政策の採択は実施や効果の証拠と同一視せず、Stageとのリンクも到達判定を意味しない説明を付けます。`source_type`（資料の種類）、`verification_status`（根拠の検証区分）、`editorial_review.status`（編集レビュー）は別々に記録してください。

```bash
uv run python -m pipeline.milestone_check schemas/milestone.schema.json data/milestones/records.json
```

人手レビュー後にのみ`editorial_review.status`を`reviewed`へ変更し、レビュー担当とUTC日時を記録します。誤りの訂正や撤回では既存行を削除・上書きせず、関連する新しい記録を追加して`record_relation`に元の`milestone_id`を残します。対象地域や方向を絞り込む画面表示も、レビュー待ち記録を「レビュー済み」とは扱いません。

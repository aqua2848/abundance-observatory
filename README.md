# Abundance Observatory / 充足社会観測所

充足社会への移行を、技術・経済・社会の3軸と10の観測領域から継続的に記録する、静的ダッシュボードです。

> **MVP preview:** 指数チャートの値はUI確認用のDEMOデータです。実測値は別の観測一覧に出典付きで表示し、ATIと各軸スコアは算出していません。

## 運用状態: Abundance Observatory v1.0

2026-12-05（JST）から継続観測を開始しました。運用開始基準commitは `c422299fef1a35da26106d5a7215b091d109ac50` です。公開ダッシュボードは https://aqua2848.github.io/abundance-observatory/ 。この名称は運用開始時点の記録であり、Git tagやGitHub Releaseは作成していません。

ATI・3軸スコアは算出不可、H1〜H7はすべて未レビューの `insufficient_evidence` です。未承認マイルストーンは承認済みとして公開していません。Phase 4の編集レビュー完了条件は未完了のまま維持します。運用数値と既知課題は[`docs/operations-baseline.md`](docs/operations-baseline.md)、日常手順は[`docs/operator-guide.md`](docs/operator-guide.md)を参照してください。

Abundance Radarでは、比較可能な観測値から生成した個別シグナルをレビュー待ちで表示します。シグナルは仮説全体の評価を自動変更しません。検知範囲と限界は画面と[`docs/methodology.md`](docs/methodology.md)に記録しています。

月次レポートは「月次レポート」画面から確認できます。初回の2026-12は月中baselineであり、前月比較はできません。シグナルの検知日とイベント日を分離し、未レビュー情報を正式評価として扱いません。詳しくは[`docs/monthly-review-guide.md`](docs/monthly-review-guide.md)を参照してください。

## 開発環境

- Node.js 24 LTSを推奨（Vite 8が必要とするNode.js 20.19+ / 22.12+を満たす）。Node 18ではこの環境要件を満たしません。
- npm 9以上
- Python 3.12以上、uv

```bash
cd frontend
npm install
npm run dev
```

ブラウザーでViteが表示するローカルURLを開きます。

## 品質確認

```bash
cd frontend
npm run lint
npm run typecheck
npm test -- --run
npm run build

cd ../
uv sync --extra dev
uv run ruff check pipeline tests
uv run pytest
uv run python -m pipeline.signals --dry-run
uv run python -m pipeline.monthly_report --month 2026-12
uv run python -m pipeline.schema_check schemas/observation.schema.json data/observations/mvp.json
uv run python -m pipeline.cli data/observations/world_bank.json
uv run python -m pipeline.schema_check schemas/observation.schema.json data/observations/world_bank.json
uv run python -m pipeline.milestone_check schemas/milestone.schema.json data/milestones/records.json
uv run python -m pipeline.snapshot
uv run python -m pipeline.snapshot_check schemas/snapshot.schema.json data/snapshots
```

## GitHub Pages

Viteの`base`は`/abundance-observatory/`です。`main`へのpushまたはdeploy workflowの手動実行で`.github/workflows/deploy.yml`がGitHub Pagesへ公開します。WDI更新workflowは更新差分がある場合、`GITHUB_TOKEN`によるpushの後に`workflow_dispatch`でPagesデプロイを起動します。

公開サイト: https://aqua2848.github.io/abundance-observatory/

## データと方法論

- UIサンプルは`frontend/src/data/demo.ts`にあり、各画面でDEMO表示を行います。
- `data/observations/world_bank.json`にWorld Bank WDIの3系列（電力アクセス、基本的な衛生サービス、出生時平均余命）をWorld/Japan/USで収録しています。各表示に観測期間、WDI更新日、元提供者、帰属を記録しています。
- `data/observations/metr_time_horizons.json`はMETR TH1.0/TH1.1を別系列として保存します。METR公式公開ページは人間専門家のタスク所要時間に対するp50/p80成功確率での評価と説明しており、AIの連続稼働時間ではありません。版、信頼区間、モデル公開日、取得日を確認できます。
- `data/observations/japan_labor.json`は厚労省の毎月勤労統計から実質賃金前年同月比・指数と月次労働時間を収録します。速報/確報、2020年基準、CPI系列を記録し、今回追記した指数値は手動確認で現行collectorの自動更新対象外です。
- `config/hypotheses.json`は7つの充足社会移行仮説を既存の3軸・10領域に重ねる解釈レイヤーとして定義します。月次評価は`data/hypothesis_assessments/`に追記し、初期状態は未レビューの`insufficient_evidence`です。条件付きシナリオは`data/scenarios/scenarios.json`に分離し、予測確率や到達年は置きません。
- `data/observations/energy_costs.json`, `robotics.json`, `japan_cost_of_living.json`, `distribution.json`はIRENA発電LCOE/蓄電池費用、METIロボット生産、総務省CPI、World Bank Giniの出典付き実測記録です。CPIは公式CSV、GiniはWorld Bank Indicators APIから月次確認するcollectorを追加しました。IRENA費用、METIロボット統計は手動更新です。現行collectorが自動取得可能でも、成功履歴と実測期間を別々に確認し、観測領域の充実度を社会進展度と混同しません。
- `config/inference_prices.json`はOpenAI、Anthropic、Googleの公式料金表の手動確認記録です。トークン単価は品質調整済みのタスク完了コストではありません。API呼び出しはしていません。
- `config/milestone_sources.json`の公式RSS/APIから週次で候補metadataを収集し、最大10件・優先3件のdigestと候補状態をActions Artifactに保存します。未選定候補も次回へ保持します。候補は未確認のままで、Issue作成は人手でレポートを確認した後の明示的な手動実行に限ります。
- `config/manual_update_registry.json`とPages上のコピーに、手動更新指標の最終確認日、次回期限、出典、手順、目安時間を記録します。期限はリマインダーであり、更新の成功履歴を意味しません。ダッシュボードはGitHub Actions実行履歴と候補digest件数を未連携として表示します。
- これらの観測値は記述目的のみで、ATIや軸スコアには使いません。各軸は採点対象指標の100%カバレッジを要求します。年次系列の鮮度上限は観測年から3年以内という暫定運用方針です。欧州と中国の値は未収録です。
- APIの系列定義・元提供者・利用条件は[`docs/data-sources.md`](docs/data-sources.md)と`config/indicators.json`を参照してください。
- 欠損値は補完せず、未観測として扱います。算出根拠がないため、現在ATIは「算出不可」です。
- World Bank値を更新する場合は`uv run python -m pipeline.collectors.world_bank`を実行します。取得失敗時は既存の観測履歴を保持します。
- `data/snapshots/`には月ごとの方法論版・設定ハッシュ・観測ID・鮮度・算出不可理由を追記します。同じ入力の再計算は重複追加しません。
- `data/reports/YYYY-MM.json`は月次レポートのrevision履歴、`data/signals/temporal-classifications.json`はsignal時間分類イベントを保持します。初期レポートは未レビューで、初回/過去傾向と訂正を識別します。
- `data/milestones/records.json`には日付、地域、領域、方向、成熟度、根拠URL、出典種別、検証状況、編集レビュー状態、Stageとの関連、訂正・撤回関係を記録します。一次資料であることと人手レビュー済みであることは別に表示し、マイルストーンは指数へ加点しません。
- `.github/workflows/update-wdi.yml`は毎月1日または手動でWDI取得と月次snapshotを行い、検証に成功した差分だけをdefault branchへcommitします。取得失敗では既存データを保持し、データ差分がある場合のみPages deployを起動します。
- 設計・指標の制約・次フェーズは[`docs/implementation-plan.md`](docs/implementation-plan.md)と[`docs/progress.md`](docs/progress.md)を参照してください。
- Historical Backfillの観測枠組み、H1〜H7評価法、Planned/PIT/Retrospective/Archive Coverageは[`docs/historical-observation-framework.md`](docs/historical-observation-framework.md)、[`docs/historical-hypothesis-assessment-methodology.md`](docs/historical-hypothesis-assessment-methodology.md)、[`docs/historical-coverage-methodology.md`](docs/historical-coverage-methodology.md)を参照してください。Phase 8D-2は方法・計画の候補整理のみで、履歴データ取得や評価の承認は行いません。

## ライセンス

未選定。公開前にコードおよびデータのライセンスを決定してください。

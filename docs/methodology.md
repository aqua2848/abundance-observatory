# 方法論 v0.2.0

## 現在の適用範囲

World Bank World Development Indicators（WDI）から電力アクセス、基本的な衛生サービス、出生時平均余命の3系列を収録しています。地域はWLD、JP、USです。観測値は記述用で、ATIや軸スコアには接続していません。指数の時系列チャートは引き続きDEMO表示です。

## 指数とカバレッジ

T/E/Sを0〜100で評価できる場合のATIは`(T × E × S)^(1/3)`とします。軸間の重みは等しく、いずれかの軸が算出不可ならATIも算出しません。各軸では設定された採点対象指標の重みを等しく扱い、鮮度内で揃った指標の重み比率が100%の場合のみ軸スコアを出します。採点対象指標が未設定の軸はカバレッジを0%にせず、算出不可（coverage null）として記録します。

現在、採点対象指標はありません。入力データの範囲や定義が軸全体を代表するか、正規化の根拠があるかを確認してから採点対象にします。3系列だけでは技術的充足と経済的利用可能性を測れず、社会軸についても十分な幅を代表しないため、ATIは算出不可です。

## 正規化の根拠と制約

- 電力アクセス率は0〜100%の範囲で表され、SDG 7.1は2030年までに全員への手頃で信頼でき近代的なエネルギーサービスへの普遍的アクセスを掲げます。しかしWDI指標は電力に「アクセスできる人口」の割合だけで、手頃さ、信頼性、近代性を測りません。0→100の線形化はアクセス構成要素の候補に留め、経済軸やATIの採点には使いません。
- WDIの基本的な衛生サービス率は、SDG 6.2の「適切かつ公平な衛生・衛生習慣へのアクセス」および安全に管理されたサービスの定義と同一ではありません。現状は基準値・目標値を設定せず、採点対象外です。
- 出生時平均余命は健康状態を記述しますが、国・時点をまたいだ充足移行の目標値や基準値を正当化する根拠を選定していません。採点対象外です。
- 線形min-max正規化は、指標ごとに根拠付きbaseline、target、方向が登録され、`normalization.status`が`enabled`の場合だけ実行します。値は0〜100に制限します。

指標ごとの根拠、対象地域、元提供者、再利用条件、候補weightとscore eligibilityは`config/indicators.json`に記録します。採点可能にする前に、指標定義、単位、地域、出典、正規化根拠、weight、更新頻度、鮮度上限、再利用条件の全項目を確認します。

## 欠損と鮮度

- 欠損、未収集、取得失敗、無効値を0と区別します。欠損・取得失敗時は値を補わず、既存観測を削除しません。
- WDIは年次系列ですが、元提供者の公表時期は異なります。MVPの暫定運用方針として観測年がUTC現在年から3年以内ならfresh、それより古い値をstaleとします。これは公的な統計標準ではなく、運用上の上限です。取得日が新しくても観測年が古ければstaleになります。
- 鮮度確認は採点対象候補を含む観測全体に記録します。stale値を軸スコアに使いません。
- 統計定義や世帯条件が異なる地域・系列を合算/比較しません。WLDはWorld Bankの公表集計値で、国別値を代入していません。

## 月次スナップショットと更新

`pipeline.snapshot`は月、方法論版、設定SHA-256、入力観測ID、地域別の軸状態、ATIの算出可否、鮮度を保存します。未算出スコアはnullと理由で表し、0に置換しません。同じ方法論・入力のsnapshot IDは重複保存せず、入力や設定が変わった計算結果は既存履歴を残して追記します。

WDIの取得・検証・snapshot生成は手動起動または週次GitHub Actionsで行います。ワークフローは取得・schema検証に成功した変更だけをデータ履歴としてcommitし、権限は`contents: write`に限定します。GitHub上での実行はremote repositoryへのpush後に確認します。

## Stageとマイルストーン

Stage 0〜5は地域別の複数到達条件から人が根拠付きで評価します。ATIから機械的にStageを割り当てません。イベントの成熟度や件数をATIに加算しません。制度では提案・法案・成立・施行・対象者・効果検証を別に扱います。

## 検証状態

情報源種別とは独立して、Verified、Primary、Reported、Speculative、Unknownを管理します。WDIが複数の国際・国内提供元を集約した値は`Reported`として扱います。企業発表や論文の存在のみで独立検証済みとは判定しません。否定的結果、訂正、失敗、撤回も履歴に保存します。

## 変更管理

本方法論を変更するときは版を上げ、変更理由、影響する期間と指標、旧版との比較可能性を`docs/decisions.md`に記録します。過去スナップショットは上書きしません。

## Phase 4.7 observations and freshness

The additional electricity-cost, robot-production, cost-of-living, real-wage-index, and Gini observations are descriptive records only. LCOE is not a household tariff, CPI is not a welfare measure, robot production is not deployment or displacement, and an income-distribution point is not a current trend. The UI distinguishes leading and outcome indicators without using that tag as a score weight. Manually transcribed official tables are labeled manual; an Actions schedule for another metric from the same institution does not make the manual series automatically refreshed.

METR TH1.0/TH1.1 remain version-separated. The public TH1.1 records presently end with model releases in 2026-04; the official page says its public series is no longer actively updated. A later publication combines TH1.1 and TH2 and is not concatenated into either series. Model release, evaluation, source publication, and retrieval dates are distinct fields. See `docs/indicator-research.md`.

## Phase 4.8: operational status and required work time

Collector schedules, source-check reminders, and observed social/economic outcomes are separate facts. A configured schedule is not a successful run; the current static site therefore labels Actions run history and candidate backlog as unavailable until a verified run manifest is linked. Reminder due dates are not update timestamps. Candidate digests retain unreviewed items, and neither a digest nor a review Issue is a verified milestone.

The candidate result indicator `required paid work hours/month` is not calculated. The conceptual formula is monthly cost of a specifically defined adequate-needs basket divided by matched after-tax labour earnings per paid hour. Average household expenditure is not a minimum needs basket; income, benefits, earners and working time must describe a compatible household/population. An estimate remains unavailable until basket, household composition, region, tax/benefit treatment, source populations, period, sensitivity range, and an independent check that basic services/consumption are maintained are recorded. It is excluded from ATI.

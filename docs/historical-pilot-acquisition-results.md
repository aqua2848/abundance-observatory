# Phase 8C-1 実資料取得結果

## 範囲と判定

対象as-ofは2022-12-31、主な定性調査期間は2022-01-01〜2022-12-31。実データpacketは`/tmp/abundance-historical-8c1/packet.json`、検証用storeは`/tmp/abundance-historical-8c1/store/store.json`に隔離した。どちらもリポジトリへ登録せず、本番historical storeにも取り込んでいない。全recordは未レビュー。

| 情報源・版 | 実取得/確認 | PIT判定・利用 |
|---|---|---|
| 総務省統計局/e-Stat、2022年11月CPI、2020年基準 | 公式PDFを一時取得、334,980 bytes、SHA-256 `7ac033b1174b29a0104378f4095ad5e5dd09ec75446af494fa071107048a90bc`。2022-12-23公表 | 2022-12-31 cutoff前。指数・前年比を当時版として別系列候補に記録 |
| 総務省統計局/e-Stat、2022年12月CPI、2020年基準 | 公式発表ページ/ファイルを確認。2023-01-20公表 | PITでは除外。対象月が2022年でも公表がcutoff後 |
| 総務省統計局/e-Stat、2025年基準接続長期系列 | CSVを一時取得、2,160,972 bytes、CP932、2026-11-20更新表示。2022年11月総合92.8、12月93.0（2025=100）を読み取り | `retrospective_revised`。当時の2020=100値103.9/104.1とは基準が異なるため差を統計改訂と解釈しない |
| 厚生労働省、毎月勤労統計2022年10月速報 | 公式PDFを一時取得、1,307,646 bytes、SHA-256 `56cb118e5b2acb7e9917b8b55001047dd35607b67d3940c58f44b46497f6ac50`。2022-12-06公表 | PIT eligible候補。速報・事業所規模5人以上・全産業・就業形態計を明記 |
| 厚生労働省、2022年確報年報 | 公式PDFを一時取得、1,127,012 bytes、SHA-256 `afb36f04e9d48acc32dfa14287ac18d3fa918d7f6b4333de90fd5fc2b40bcecb`。2023-02-24公表 | 当時は未公表。現行改訂分析として隔離し、PIT根拠には不使用 |
| IRENA、Renewable Power Generation Costs in 2021 | 公式報告と該当サマリーをWebで確認。PDFは45,673,553 bytesのため上限により取得を中止 | 2022年7月刊行のglobal weighted-average utility-scale PV LCOE 0.048 real 2021 USD/kWhをPIT候補。PDFの完全ローカル確認とページlocatorは人間レビュー要 |
| METR、TH1.0 raw YAML | 公式ファイルを取得、SHA-256 `f15fd2f13cd8d28f06f5430fabf21dcd1284193ec152bdedc34e11dcc525df66` | 2022年公開モデルに対する後年評価の記録を確認。評価日は欠落、再配布条件不明。`retrospective_evaluation`のみ、隔離store限定 |
| World Bank WDI Gini API | DNS/TLS後、API呼出しはHTTP 502 Cloudflare interstitial HTMLを返しJSONを取得できず | 数値未取得。公式APIの一般的利用不能とは判断しない。値をpacketに捏造・転記していない |

## 日本CPIの当時版と現行系列

2022年11月の当時公表値は、全国総合103.9、前年比+3.8%、生鮮食品を除く総合103.8、+3.7%、生鮮食品及びエネルギーを除く総合102.0、+2.8%（2020=100）。11月分の公表日は2022-12-23で、cutoff以前である。

2022年12月分は2023-01-20公表のため、2022年末PITでは使用できない。現在の統計局/e-Stat長期系列は2025=100に接続された過去指数を含み、2022年11月92.8、12月93.0を確認した。これは現在公表されている比較用接続系列で、当時版の置換ではない。旧基準で公表された前年比と接続指数から再計算する前年比を混同しない。CPIの基準改定は接続・ウエイト変更等を含むため、103.9対92.8の差を物価変化と呼ばない。

## 労働統計の当時版

2022年10月速報（12月6日公表）で確認した値は、実質賃金前年同月比-2.6%、総実労働時間137.2時間、所定内126.8時間、所定外10.4時間。対象は事業所規模5人以上、全産業、就業形態計。速報値は後日の確報で改定され得るため、2023年2月の確報年報を同じPIT系列として扱わない。

## 利用条件・再配布

公式統計の数値・短い独自要約と原資料ファイルの再配布可否を分離した。総務省の現行利用案内はPDL 1.0・出典表示等を案内するが、2022年個別ファイルに当時適用された条件まで確定したわけではない。MHLW PDFの個別ファイル条件も本調査では完全確認できず、packetは保守的に`metadata_only`とした。IRENAレポートは出典表示付き利用を認める記載を確認したが、第三者コンテンツ条件は別。METR raw YAMLは利用条件が不明。原資料のバイナリはGitに含めない。

## 取得環境

Codex sandbox内のDNS解決は失敗したが、承認された拡張実行ではstat.go.jp、e-stat.go.jp、mhlw.go.jp、irena.org、metr.orgの名前解決とHTTPS取得が成功した。従って、sandbox内の制限をWSL2全体のDNS障害とみなさない。World Bank APIだけは当該呼出しでHTTP 502 challengeを返した。設定変更なし。GitHub-hosted runnerの既存実績はPhase 8B run 47488384465/47488247600の成功履歴まで確認できたが、今回のPITデータ版検証とは別。

## 根拠リンク

- [統計局 2025年基準改定・遡及結果](https://www.stat.go.jp/data/cpi/2025/sokyu.html)
- [統計局 CPI結果・時系列と過去基準の案内](https://www.stat.go.jp/data/cpi/1.htm)
- [2022年11月CPI報告書（e-Stat）](https://www.e-stat.go.jp/stat-search/file-download?fileKind=2&statInfId=000032261374)
- [2022年12月CPI報告書（e-Stat、2023-01-20公表）](https://www.e-stat.go.jp/stat-search/file-download?fileKind=2&statInfId=000040002026)
- [厚労省 2022年10月毎月勤労統計速報](https://www.mhlw.go.jp/toukei/itiran/roudou/monthly/r04/2210p/dl/pdf2210p.pdf)
- [厚労省 2022年毎月勤労統計確報年報](https://www.mhlw.go.jp/toukei/itiran/roudou/monthly/r04/22cr/dl/pdf22cr.pdf)
- [IRENA Renewable Power Generation Costs in 2021](https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2022/Jul/IRENA_Power_Generation_Costs_2021.pdf?rev=34c22a4b244d434da0accde7de7c73d8)
- [METR TH1.0 raw results](https://metr.org/assets/benchmark_results_1_0.yaml)
- [World Bank Gini API request](https://api.worldbank.org/v2/country/JPN/indicator/SI.POV.GINI?date=2020&format=json)

## 件数・作業量

調査した公式情報源7件、うち本文・ファイル取得または内容確認6件、API取得失敗1件。資料版7件、PIT候補の当時版claim 8件、後年改訂claim 3件、後年評価claim 1件。packetにはsource 7、source version 7、evidence 13、定量レコード12。数値は作業量であって進展スコアではない。

実取得を含む作業時間は概算約2〜3時間。版の公表日と統計定義の確認、根拠箇所の照合に人手が必要だった。HTTP取得・hash・schema検証・eligibility判定・store冪等性は自動化できる。claimの正確さ、版が当時利用可能だったこと、比較可能性、利用条件の最終判断は人間レビューを要する。これを39時点へ単純外挿しない。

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

## Maintenance 01 再実行記録（2026-12-06）

前回の一時保存先が通常WSL2・承認付きCodex実行の双方で見つからず、前回のpacket/storeそのものは復元できなかった。以下は**新しい取得・検証run**であり、前回の生成物の復元ではない。通常WSL2から参照できる非公開領域`~/data/abundance-observatory/historical/phase-8c1/20261206T061228Z/`に保存し、原資料・HTTP header・生成スクリプト・packet・store・ログ・manifestを分離した。directoryは700、各ファイルは600で、公開Gitには含めない。

| 資料 | 今回の取得結果 | 時点・利用モード | SHA-256先頭 |
|---|---|---|---|
| CPI 2022年11月PDF | HTTP 200、334,980 B。前回記録hashと一致 | 2022-12-23公表、PIT候補 | `7ac033b1…48a90bc` |
| CPI 2022年12月PDF | HTTP 200、357,847 B | 2023-01-20公表、2022-12-31 cutoff後 | `a3875bee…daf618b4` |
| CPI 2025基準長期時系列CSV（e-Stat table 000040482945） | HTTP 200、2,160,972 B。前回hashと一致。CP932でstrict decode可、BOMなし。HTTP charset表示はUTF-8だったため、headerと実デコード結果の不一致も記録 | e-Statは2026-11-20更新。2022-11 92.8、2022-12 93.0（2025=100）。`retrospective_revised`のみ | `008a01c5…0b919ca17b` |
| CPI 2025年1月以降CSV | HTTP 200、173,489 B | 現行月次系列。2022年の値を含む長期系列ではない | `8246d99a…407a0327` |
| MHLW 2022年10月速報PDF | HTTP 200、1,307,646 B。前回hashと一致 | 2022-12-06公表、PIT候補 | `56cb118e…97f6ac50` |
| MHLW 2022年確報年報PDF | HTTP 200、1,127,012 B。前回hashと一致 | 2023-02-24公表、PIT cutoff後 | `afb36f04…40bcecb` |
| METR TH1.0 YAML | HTTP 200、14,328 B。前回hashと一致 | davinci_002、GPT-2、GPT-3.5-turbo-instruct等の公開日は記録されるが評価日は記載なし。後年評価として別系列 | `f15fd2f1…525df66` |
| World Bank Gini API | DNS/TLS後に読取timeout（30秒と45秒）、有効なGini JSONなし | Gini数値を作成・登録せず | — |
| World Bank APIの接続確認 | HTTP 200、306 BのJSON。schema形状は有効だが返された最新行は2025、value=null | API接続確認のみ。観測値としては登録せず | run manifestに記録 |
| World Bank 2022年life expectancy要求 | DNS/TLS後HTTP 502、54,076 BのCloudflare interstitial。World Bank JSONではない | 取得失敗として隔離 | run manifestに記録 |
| IRENA 2021費用報告PDF | HEAD HTTP 200、Content-Length 45,673,553 B。5 MB取得上限を超えるため本文取得を中止。公式landing pageはHTTP 403 | 本文・LCOE値は今回再確認せず、観測値を追加しない | headerのみ保全 |

CPI・MHLW PDFの値は、今回ダウンロードしたバイト列が前回記録のhashと一致したため、前回の抽出記録から引き継いだ。ローカルにPDFテキスト抽出器がなく、**今回PDF本文を再抽出した結果ではない**。したがって独立した再検証ではない。CPI当時版は103.9（2020=100）、前年比+3.8%、生鮮食品を除く総合の前年比+3.7%。MHLW速報は実質賃金前年比-2.6%、総実労働137.2h、所定内126.8h、所定外10.4h。すべて未レビューである。

2025基準の遡及・接続指数は2020基準の当時値と水準を直接比較しない。総務省は接続指数の変化率を接続後の指数から再計算せず、各基準の公表変化率を用いると説明している（[2025年基準改定](https://www.stat.go.jp/data/cpi/2025/sokyu.html)、[e-Stat長期時系列CSV](https://www.e-stat.go.jp/stat-search/file-download?fileKind=1&statInfId=000040482945)）。統計局の利用案内は出典表示を伴う公的データ利用を案内する（[利用案内](https://www.stat.go.jp/info/riyou.html)）。MHLW個別PDFとMETR YAMLの再配布条件は確定していないため、本文・生データは公開しない。World Bank APIから有効なGiniレコードを得られていないため、データ利用条件の評価対象となる観測値はない。

新packetはsources 6 / source versions 6 / evidence 9 / quantitative observations 15 / milestone candidates 0。取得した事実、解釈、cutoff後資料、改訂統計、後年評価を分離した。前回のsources 7 / versions 7 / evidence 13 / observations 12とは調査対象と構成が異なり、今回分を前回成果物の復元・同一再生成とはみなさない。

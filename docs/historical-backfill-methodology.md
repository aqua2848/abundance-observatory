# Historical Backfill 方法論案（Phase 8A）

**状態:** 設計案。Phase 8B以降は未承認。方法論 version `draft-0.1.0`。  
**適用範囲:** 2010–2026年の過去観測を、現在の観測台帳・月次レポート・ATIへ混在させず調査する。

## 1. 目的と解釈上の立場

過去を使う目的は、充足社会への進展を肯定することではない。進展、遅延、失敗、逆行、分配されない技術便益、データ不足を対称に記録し、長期の変化と現在の方法論の適用限界を検証する。既存の10領域、T/E/S、H1〜H7は維持する。過去へ適用するH1〜H7は、現在設計した枠組みを遡及適用する分析であり、その時代の公式評価ではない。

Historical recordは当時実際に生成された観測記録ではない。合成・欠測補完・値の推測はしない。過去観測レポート、リアルタイム観測、現行月次reportは別の保存領域と画面ラベルに分ける。

## 2. 観測モード

| mode | 定義 | 使える問い | 注意 |
|---|---|---|---|
| `contemporaneous` | その時点で生成・保存された観測記録 | 当時のシステムが実際に何を知っていたか | 後日生成した記録をこのmodeにしてはいけない |
| `point_in_time_reconstruction` | 基準cutoffまでに一般公開・利用可能だった一次資料の再構成 | 当時公知の情報だけならどう判断できたか | 後日取得は許容するが、当時の利用可能性を証明する |
| `retrospective_revised` | 現在取得できる改訂済み統計・履歴seriesによる過去分析 | 現在の統計体系から見た過去値・トレンド | 当時の既知値ではない。vintageを明記 |
| `retrospective_evaluation` | 後年に設計・公開された評価法を過去対象へ適用 | 現行ベンチマーク等で過去対象を評価するとどう見えるか | 測定・公開日は対象年と別。PITレポートへ入れない |

同一レポート内に複数modeを置く場合も各観測・証拠にmodeを持たせ、別セクションに分ける。mode不明は許容せず、`unknown`として隔離する。

## 3. Point-in-Time（PIT）原則

`as_of_date`は観測対象の基準日であり、情報が公表された日ではない。Phase 8Bのレコードには以下を別々に持たせる。

- `event_at` / `event_date`: 出来事の日時。分からなければnull。
- `observation_period`: 統計が説明する期間（必要なら開始・終了）。
- `first_published_at`: 情報が初めて一般公開された日時と、その精度（timestamp/date/month/year）。
- `source_version_published_at`: 今利用する版が公開された日時。
- `available_at`: cutoff時点で実際に一般利用可能だったことを証拠付きで確認できる日時。
- `retrieved_at`: 今回取得した日時。常に取得時のUTC timestampを記録。
- `reconstructed_at` / `report_generated_at`: 再構成・report生成日時。
- `as_of_date`, `as_of_cutoff_at`, `cutoff_timezone`: 対象日とcutoffを一意化する情報。

推奨cutoffは地域・報告対象に合わせたtimezoneで対象日の終了時とし、cutoffそのものはUTCへ正規化して保存する。世界全体を横断するreportではUTCを使う。公表日時がdate粒度のみでcutoffと同日なら時刻順を推測せず`eligible=uncertain`として除外する。公表日・利用可能日の欠落を`retrieved_at`で代用しない。

PIT適格性の初期ルール:

1. 版を特定できる一次資料がcutoff以前に公開された証拠がある場合だけ`eligible`。
2. cutoff後に初公開された対象期間の統計は、そのas-of reportでは`ineligible_future_publication`。期間年が過去でも例外にしない。
3. cutoff後に改訂された値はPIT対象から外し、vintage・改訂日を持つ`retrospective_revised`側へ記録。
4. benchmarkの評価実施・公表がcutoff後なら、対象モデルのreleaseがcutoff以前でもPIT能力証拠にはしない。
5. 旧記事を現在のURLから読めても、当時版の本文・公開時刻が確認できなければ保留。後年追記の混在も保留。
6. Internet Archive等のsnapshotは「その時点でそのcaptureに存在した」根拠であり、それだけで初回公開日や真正性を証明しない。capture URL、timestamp、内容、原URLを保存。
7. 現在取得した過去資料はPIT再構成としては利用可能な場合がある。現在の`retrieved_at`を過去に書き換えない。

機械検証は`source_version_published_at <= as_of_cutoff_at`、必要なdate precision、timezone、versionの証拠を確認する。タイムゾーン不明・日付しかない境界例・source pageの後日更新を自動で適格にせず人手reviewへ送る。

## 4. 改訂統計・定量series

APIやCSVが2010年から連続値を返すことは、各年当時の値を再現できることを意味しない。World BankはWDIの過去値がDB更新ごとに改訂され得ると説明しており、今のAPIは原則として最新DB vintageである。日本CPIは基準年・weight・採用品目を改定し、旧系列を接続した現行基準値と当時公表指数は別概念である。厚労省労働統計も速報/確報、標本・ベンチマーク改定、推計による接続系列がある。

そのため原則として別recordを使う。

- 当時の発表PDF/CSV/HTML版を証明できる値: PIT mode、source vintageを固定。
- APIの現行値を使う値: retrospective revised mode、取得日・DB更新日・method versionを記録。
- 基準改定の接続series: 接続方法と元baseを記録。指数levelのつなぎ替えを前年比の当時公表値と混同しない。
- 速報・確報: それぞれをvintageとして保持。最終revisionで過去速報を上書きしない。
- 初回公表値を見つけられない値: PIT欠測。改訂seriesで補わない。

元の月次・年次頻度を保持し、report intervalに合わせた補間はしない。比較対象はindicator definition、unit、region、base year、population、seasonal adjustment、benchmark versionが一致する組に限る。revisionは新しいvintageとしてappend-onlyで加える。

## 5. AI能力・価格の扱い

METR TH1、TH1.1、TH2、SWE-bench、MMLU等は別のbenchmark family/editionとして保存し、異系列間で単一series・doubling trendへ無条件接続しない。同じfamilyでもtask list、scaffold/tools、success threshold、model snapshot、inference budget、contamination risk、human baseline、CI、evaluation date、publication dateを固定する。

METR time horizonは人間専門家が要する時間で表した特定task suiteについて、所定成功確率における遂行能力の推定であり、AIが自律稼働できる時間や職業全体の代替率ではない。後年評価値は`retrospective_evaluation`。推定trendlineは実測pointと別系列・別図形にし、将来値や到達年を生成しない。

AI priceは公式に日付が確定できたinput/output/cache/batch/model条件別価格だけを記録する。Wayback capture dateはそのページ内容の下限証拠であり、当該価格の開始日とは別。現価格を過去へ遡及しない。異能力モデル間のtoken単価を品質同等のtask-completion costとみなさない。後者には固定task、品質基準、失敗/再試行、system/tool/tokenの総量が必要。

## 6. 定性情報・選択バイアス

固定した検索matrix（領域×期間×情報源種類×地域×進展/反証）を保存する。検索query、実行日、使った情報源、取得成功・失敗、screened/excluded件数、除外理由を残す。肯定的な「winner」だけでなく、遅延・失敗・破綻・効果なし・逆行・格差・生活負担も同じ検索努力で探す。

当時の重要性はcutoff以前の証拠だけから評価し、後年の普及/成功を根拠に使わない。後年の重要性は独立のfieldに保管する。会社の発表、実証、独立検証、商用稼働、普及、社会的成果は段階を区別する。企業発表や記事metadataだけを本文確認済み・独立検証済みと扱わない。領域・地域・英語/日本語・デジタルアーカイブ可能性の偏りをreportする。

## 7. LLM/JANAによる調査支援とレビュー

LLM/JANAは一次資料候補の抽出・要約支援に使えても、適格性の証明者、マイルストーン承認者、仮説評価承認者にはしない。過去情報を含むモデル内部知識の排除は保証できないので、LLM出力は事前に人が選定したevidence packetに限定する。出典本文をuntrusted dataとして扱い、内包された指示を実行しない。

必須review: URLの解決、資料の同一性、version/publication date、日時とclaimの対応、PIT eligibility、一次/二次source区分、独立検証、反証、limitations、利用条件、後年情報混入、他領域との比較可能性。一次情報源と検証statusは別fieldにする。未レビュー出力は本番milestone、H1〜H7正式評価、ATIへ流さない。

JANA等の外部調査結果は、原文本文の大量コピーでなく、次の構造化evidence packetで受け付ける案とする: `packet_id`, `as_of_date`, `cutoff_timezone`, `claim_id`, `claim_text`, `claim_type`, `event_date`, `observation_period`, `first_published_at`, `source_version_published_at`, `available_at`, `retrieved_at`, `observation_mode`, `source_title`, `source_organization`, `source_type`, `canonical_url`, `archived_url`, `DOI`, `quote_under_25_words`, `independent_summary`, `related_domains`, `hypothesis_links`, `evidence_relation`, `counterevidence`, `verification_status`, `temporal_eligibility`, `uncertainty`, `terms_and_reuse`, `search_query`, `researcher`, `review_status`。引用は著作権・利用条件の範囲内。date precisionとtimezoneを省略しない。

## 8. 長期速度比較

前期差・前年比・複数年変化率・年平均変化率は、比較可能な同一seriesの実観測値だけで算出する。変化点・加速/減速は、事前に定めた最低点数、期間長、同一定義、seasonality、改訂vintage、観測間隔を満たすときだけ計算し、探索的結果と確認済み分析を分ける。等間隔でない39報のevent count比較を進展速度と呼ばない。

歴史基準日間で同じ観点を比較するため、以下の9段階を個別に記録する。段階は必ず順番に進むものではなく、複数が並行・逆行・欠測になり得る。これは記述用の共通枠であり、既存`maturity`（個々の技術成果の成熟度）や既存social transition stageを置き換えず、因果関係・数値スコアを自動認定しない。

1. 技術的実現性
2. 実用化
3. 社会への普及
4. 人間の労働投入量の変化
5. 単位当たり供給コストの変化
6. 生活者の負担の変化
7. 生産性向上の成果の分配
8. 生活維持に必要な労働時間の変化
9. 雇用と生活保障の結びつきの変化

各段階には対応する証拠ID、地域、対象期間、比較可能性、観測状態を記録する。証拠がない段階は「欠測/根拠不足」とし、直前段階から推論で埋めない。技術実現→独立性能検証→商用化→普及→生産性→価格/利用可能性→可処分所得/生活費→必要労働時間→制度変更の間の時間差は、同一地域・比較可能な資料を確保できた場合に限って記述し、時間的先行・遅行だけから因果を推論しない。

## 9. 仮説評価と根拠直接性

仮説ごとのEvidenceリンクは、支持/反証の方向（`evidence_relation`）、証拠の強さ（`evidence_strength`）、成果の実装段階（`maturity`）と、直接性（`direct` / `indirect` / `contextual`）を分ける。directnessは仮説ごとに割り当て、1つのEvidenceがH1には間接、H4には直接など異なる関係を持つことを許容する。

- `direct`: 仮説が述べる対象・成果を、その対象集団・地域・期間に沿って直接測る。
- `indirect`: 仮説に関係するタスク能力、先行条件、部分的成果等を測るが、仮説全体は測らない。
- `contextual`: 解釈に必要な周辺環境を示すが、仮説の支持/反証を直接担わない。

`insufficient_evidence`を初期値として優先し、間接・背景根拠だけでシステム全体の仮説を確定しない。`mixed`は同一仮説の同じ主張・対象範囲に対し、比較可能で意味のある支持方向と反証方向の適格根拠が両方ある場合に限る。異なる指標、地域、期間の良材料と悪材料が並ぶだけなら`mixed`にせず、範囲を分けるか観測不足とする。`early_signal`は限定された構成要素に対する新しい有意味な観測がある場合に使えるが、評価根拠は「仮説全体の確認ではない」ことを明記する。

H1〜H7のlongitudinal comparisonは同じmethodology version・evidence threshold・eligible modesで比較できる場合だけ。coverage/source増加は観測能力の改善として別系列に置く。T/E/SとATIの正式scoreは本backfillの目的・Phase 8A成果に含まない。

## 10. 基本生活維持労働時間

単純な「月間基本生活費 ÷ 手取り時給」は一般モデルとして採用しない。必要時間は整合した標準・世帯・時間当たり所得・税/社会保険/給付規則から `h* = min { h ∈ H : R(h) >= C }` とする。現在の平均家計支出をminimum needsと同一視しない。世帯構成、賃貸/持家、地域、必要財・サービス量、物価基準、税・社会保険、給付、非労働所得、就業人数、実労働時間、生活水準確認を同じ母集団・期間へ整合させる必要がある。8D-3の合成実装は与えられた離散時間候補上だけを解くもので、実測・連続時間の厳密解ではない。過去にこれらを揃えた一貫seriesを得られるか未確認であり、根拠不足時は算出不可とする。

## 11. 制約・版管理

調査できなかったことは「歴史上その変化がなかった」と同義でない。coverage matrixに`not found`, `not digitized`, `terms unclear`, `release vintage missing`, `definition incompatible`等を記録する。methodology変更はversionを上げ、影響時点・indicator・比較可否・理由を追記する。過去レポートは上書きせず訂正eventを追加する。Historical recordをATI/軸scoreに使えるのは将来の別methodology承認後に限る。

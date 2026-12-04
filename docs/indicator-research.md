# Phase 4.5 — 観測指標データソース調査

調査日: 2026-12-04。ここにある候補は採点指標として有効化していない。公式ページ上の提供形式を確認したものと、取得コードを実行して再現確認したものを区別する。**自動取得「候補」**は定期取得の実証済みを意味しない。料金・規約は変更され得るため、導入前に対象ファイルの個別条件を再確認する。

## 判定の基準

- 難易度: 低=公開API/安定CSVで定義が明瞭、中=版・構造確認が必要、高=個別条件/人手判定/民間データが必要。
- ATI適性は充足状態との直接性、地域比較可能性、時系列定義の安定性を評価する。単独の技術性能や社会統計だけからATIを算出しない。
- 正式な自動取得の採用前に、取得先、HTTP/APIの実行テスト、形式・更新頻度、利用条件、失敗時保全をcollectorテストと台帳に記録する。

## 候補一覧

|候補|定義・充足社会との関係|一次情報源と機械取得|更新・遅延・履歴|認証・料金・再配布|品質・ATI適性・難易度|
|---|---|---|---|---|---|
|AI自律タスク遂行時間|人間の熟練者が要するタスク所要時間を用い、AI agent成功率が50/80%となる時間。人間の監督・労働代替可能性の先行代理。|METR Time Horizon公開ページ、GitHub分析/データ。レポート単位のCSV/JSONL。**候補取得を自動化可能**。|不定期のベンチマーク版更新、評価実施から公表まで数週〜数月。TH1/TH1.1/TH2データは各版別に存在。|APIキー不要・公開ページは無料。個々のリポジトリ/データ資産のLICENSEとタスク素材条件を分けて確認。|タスク群、評価器、agent scaffold、human時間推定に依存。版をまたいだ単純接続は禁止。適性は技術軸の強い先行指標。中〜高。|
|AI推論コスト|固定品質または固定ベンチマーク性能あたりの推論費用（例: 1M tokensの価格、成功タスク当たり費用）。技術へのアクセス可能性・労働置換コスト。|Epoch AI Models/ECI公開データ、モデル提供者の公式価格表。Epoch CSVは掲載、公式価格はHTML/API差あり。|モデル発売・価格改定時。履歴は各観測時の価格保存が必要。|Epochのデータ配布は出典表示付きCC BY。提供者価格表は通常無料閲覧だが、転載条件は各社個別確認。API課金は本プロジェクトでは行わない。|入力/出力、キャッシュ、推論量、品質を揃えない価格比較は誤解を招く。ATIへの直接利用はせずコスト補助系列。中。|
|AIソフトウェア開発能力|固定タスクセットでのissue解決率、成功時間、再現性（SWE-bench等）。知的労働の自動化能力。|Epoch AI benchmark CSV（ベンチマーク結果CSVと方法論）、各ベンチマーク管理者の公式repo。|データベースは継続更新、公開スコアはモデル評価後。数週〜数月遅延。|Epoch公開データCC BY・無料。元ベンチマークに別ライセンス/評価制約があり、ソースごとの権利を確認。|データ汚染、モデル自己申告、実行環境、試行回数、ベンチ版変更が比較を歪める。suite別系列を保持。技術軸の代理。中。|
|AIによる科学的発見・第三者検証|AIが提出した新規仮説/定理/実験結果について、独立機関が再現・査読・追試した件数/割合。知識労働と科学的生産力の変化。|論文・プレプリント（Crossref/OpenAlex metadata API）、原著論文と著者機関の追試報告、分野別ベンチマークの公式データ。OpenAlex APIは無料で低頻度利用可能、CC0 metadata。|論文APIは随時/日次。追試は数月〜数年遅れる。可能な限り永続的なDOI履歴。|OpenAlexはCC0、APIキー不要の基本利用（高頻度では無料キー）。論文本文/図表は出版社・著者の権利で別扱い。|自動分類は誤帰属を生みやすく「発見」と追試成功は別記録。査読済みでも再現保証ではない。マイルストーン向け、人手レビュー必須。高。|
|汎用ロボット商用導入|有償顧客環境での稼働台数、稼働時間、作業完了率、安全事故率を用途別に計測。物理的な生活必需作業の自動化。|メーカー/顧客の契約・導入発表（一次情報）、METI生産動態統計、IFR World Robotics。IFRはオンライン照会/Excel exportだが有料（2026商品ページ掲載価格 EUR 2,500〜）。METIは月次調査票/統計表公開。|METI月次、報告翌月15日を目安。顧客導入情報は随時/非体系。IFR年次、数か月遅れ。|METI統計は政府統計利用条件を確認。IFR系列データは有料で利用許諾も要確認。費用をかけず公開資料のみ。|汎用ロボットと産業ロボットを混同しない。出荷・発表数は実稼働や生産性を意味しない。現在は記述的マイルストーン中心。高。|
|ロボット導入・運用コスト|取得、設置、保守、電力、稼働率、労務監督を含む単位作業当たり総費用。自動化の経済的到達可能性。|公開入札/調達契約、政府実証の原価資料、メーカー価格、企業導入事例。統一API/CSVは未確認。|案件単位で不定期、価格表は変更時。比較履歴は構成・人手介入込みで保存。|政府調達公開資料と各企業条件を確認。市場調査会社データは有料の可能性があり不採用。|価格のみではtotal cost of ownershipにならず、稼働時間と作業量が必要。現状は自動集計不可、低信頼な推定値を作らない。ATI補助/高。|
|発電コスト|発電技術別のLCOE（USD/MWh等）、新設utility-scaleプロジェクトの設備費・容量係数。安価で豊富なエネルギーへの制約。|IRENA Renewable Cost Database由来の年次報告/Chart Data CSV。IEAの公開データ製品は製品ごとに規約・無料範囲が異なる。|IRENA年次、公表までおおむね半年〜1年。レポートは2010年以降の時系列を含む。|IRENA chart dataの個別ライセンスを取得時に確認。IEAは無料DatasetでもCC BY-NC-SA等の製品条件と第三者データ制限あり。有料製品を使わない。|加重平均、金利、技術/地域構成で変わり、発電単価と家計の利用可能電力は異なる。エネルギー先行指標。中。|
|蓄電池コスト|電池pack価格（USD/kWh）と系統用設備導入費・寿命・往復効率。時間/地域を越えたエネルギー利用可能性。|IEA chart CSV（素材価格とLi-ion pack価格）、IRENA utility BESS設置費の年次報告。|年次程度、数か月遅延。IEA公開系列は2015年以降のチャート例。|IEA当該chartはCC BY 4.0表記、出典のBloomberg/BNEF基礎データの権利は別途確認。IRENA資料もファイル別条件確認。|価格はEV/定置用、容量、化学系で異なる。USD/kWhの電池単価と設備・系統費を分離。エネルギー軸候補、中。|
|核融合発電の実証|実験装置のプラズマ条件、核融合出力、投入エネルギー、連続運転、発電端正味電力、系統接続を段階別に記録。将来の豊富なエネルギー。|ITER milestone timeline、各実験施設（JET等）の論文/運営機関、DOE Fusion Roadmap。HTML/PDF中心、統一APIなし。|達成/予定変更時。履歴は公表イベントごと。発表から独立検証まで遅延あり。|公開ページ/論文は無料閲覧でも図表・PDF再配布は個別条件。DOE公開文書は各表示ライセンス確認。|プラズマ科学上のQと発電所ネット電力を混同しない。計画日程は実績でなく、成功・延期・中止を分離。イベント記録、高。|
|日本ITエンジニア求人動向|職業分類別の新規求人/有効求人倍率/求人賃金、IT職種の募集件数。AI自動化需要と雇用移行の両方を測る。|厚労省職業安定業務統計/e-Stat、ハローワーク求人情報提供サービス。e-StatはAPI/CSV、API IDが必要。ハローワークの求人API/CSVは利用団体承認・規約・トークンの制約があり公開サイト転載用の一般APIではない。|業務統計は月次、翌月公表が目安。過去はe-Stat表の収録範囲。|e-Stat登録/API ID無料。政府統計利用規約・クレジット必要。ハローワーク情報は提供主体の承認・用途制限を確認。|職業分類改定、求人票のオンライン同意、重複求人、求人倍率の分母定義に注意。e-Statの職種別系列候補は中、求人票クロールは不可。|
|日本の実質賃金|毎月勤労統計の実質賃金指数（名目賃金をCPIで実質化）。生活費に対する労働所得の購買力。|厚労省毎月勤労統計/e-Stat API・CSV、長期時系列CSV。|月次、速報/確報は翌月以降。改訂・訂正あり。長期系列あり。|e-Stat/API登録不要データはCSV、API利用は無料app IDとクレジット、統計利用規約。|抽出替え、標本、CPI基準/帰属家賃、対象事業所規模で系列差。実質購買力の文脈指標。低〜中。|
|日本の年間労働時間|毎月勤労統計の月間総実労働時間×12等。ただし休業・就業者構成を含む平均。個人の生活維持に必要な労働負担を示す。|厚労省毎月勤労統計/e-Stat、労働力調査・社会生活基本調査。API/CSV/XLSXあり。|月次速報/確報、数週遅れ。長期統計表あり。|政府統計。API app IDは無料・クレジット要。|年間換算、事業所規模、産業、正規/非正規の定義を固定。無償労働/家事ケアが除外される。労働軸候補。低〜中。|
|基本生活維持に必要な労働時間|定義した世帯構成/地域/必需品バスケットの月額費用÷税・社会保険後の賃金。個人/世帯の「賃金労働依存」を直接近似。|総務省家計調査（費目別消費）、CPI、厚労省最低賃金、税社保公式表。公開CSV/XLSX/e-Stat API。|家計調査月次、最低賃金年次、CPI月次。数週〜数か月遅延。長期履歴あり。|公的統計の利用条件に従う。e-Stat API ID無料。|「最低限」バスケット、世帯員・住居費・地域・税・給付の仮定が規範選択。公的貧困線/生活保護基準と混同しない。透明なシナリオ指標、ATI中〜高。|
|ベーシックインカム等所得保障|無条件/条件付き給付の制度有無、対象範囲、給付額、受給者、可処分所得の貧困ギャップへの効果。生活の労働所得依存度を制度面から補足。|OECD SOCR/SOCX/TaxBEN、各国法令・政府給付資料。SOCRは国別XLSX等、APIなし。|制度変更時/データベース不定期。SOCR historicalは主に2007–2018で、現在更新停止中。|OECD公開資料は再利用条件別に確認、加盟国の法令・政府資料は個別表示確認。料金なし。|制度名だけでは実効給付、受給率、給付不足を示さない。OECD SOCRの陳腐化に注意。制度定性はマイルストーン、給付額/coverageは別の定量系列。中〜高。|

## 取得実現性の確認と時系列比較

- METR公式説明では、time horizonは「AIがその時間だけ連続稼働できる」という意味ではなく、既知の人間所要時間を持つタスクに対する成功確率の閾値である。TH1.1はタスク群・評価基盤を更新し、METR自身がTH1とTH1.1を直接結合できないと説明している。共通モデルの重複期間で並行系列を作り、版を別系列として保存する。TH1.1の過去不足分をTH1で補う場合はhybridと明示し、連続観測とみなさない。
- Epoch ECIは、異なるベンチマーク飽和を避ける能力尺度だが、方法論更新があるため、取得日・CSV版・方法論バージョン・信頼区間・含まれるベンチマーク数を一緒に記録する。
- METR / Epochの公式ページにデータファイルが掲載されていること、e-StatのAPI/CSVと必要なapp ID、IEA/IRENA/IFRの配布条件を確認した。**この調査では取得APIキー未発行のe-StatやIFR有料製品の実取得は行っておらず、公開ページ記載に基づく「取得可能性」評価である。**次の指標実装前に、無料公開された個別ファイルのURL/HTTP status/形式/サイズをworkflowで試験し、取得テスト結果を記録する。
- IRENAは公式説明上、再エネコストDBのプロジェクト標本は網羅的ではなく、推計/仮定差が他機関と生じ得る。IFRは一般ロボット統計が有料であり、無料取得の前提にはできない。日本のMETI産業ロボット生産系列は生産であり、汎用ロボットの商用稼働とは違う。
- OpenAlexのAPI metadataから「科学的発見」を自動認定することはできない。論文発表、独立再現、査読、撤回は別イベントとして関連付ける。

## マイルストーン自動収集の設計案（未実装）

1. **入力**: allowlistした公式RSS/Atom、研究機関・統計機関の公開API/リリースフィード、METR/Epoch/ITER/DOE等の公式更新ページを週次で取得する。各sourceに担当領域、取得方式、頻度、規約、失敗時方針を設定。サイトを無差別crawlせず、robots/規約に従う。
2. **候補化**: title/URL/公開日/本文抜粋/取得日時/content hashを保存。ルール語彙とURLドメインで領域候補を割当て、失敗・延期・停滞・撤回・社会的害/事故の語彙も対象にする。自動分類は`source_type`や`verification_status`を変更しない。
3. **重複排除/一次ソース**: canonical URL、DOI、発表主体+日付+タイトルのfingerprintを併用。ニュース記事は発見トリガーとしてのみ保存し、本文の引用先/リンクを遡って元発表・論文・行政文書へ解決。解決不能は候補のまま。
4. **レビューキュー**: 1候補1件のGitHub Issueをprivate-by-defaultの下書き運用または`candidate`ラベル付きPRで作成。Issue本文に要約、一次根拠候補、独立検証リンク、方向（候補）、確度の理由、重複候補、訂正/撤回対象、ライセンス、未確認項目をテンプレートで提示。自動投稿前に公開範囲を確認する。
5. **人手レビュー**: reviewerが一次資料と日付/単位/地域/結果を照合し、必要なら独立追試・撤回を検索。承認操作はIssueチェックリスト/PR reviewで明示し、データ生成は承認ラベルの付いたPRのみを対象にする。未レビュー情報は静的サイト/APIへ配布しない。
6. **公開**: reviewed PRに検証者、日付、根拠URL、データ由来、訂正履歴を記録してmerge後に静的データを公開。後日撤回があっても原記録を削除/上書きせず、撤回・訂正イベントを追加して相互参照する。

初期版はLLM不要。RSS parser、HTTP、hash、固定語彙、SQLite/JSONL候補キュー、GitHub Issues/PRを使う。GitHub API tokenはActionsの短命`GITHUB_TOKEN`と最小`issues:write`または`pull-requests:write`に絞る。Issueを作るだけでmerge/deploy権限を与えない。Issue本文や取得ページは未信頼入力として扱い、コマンド/HTMLを実行しない。候補作成や分類の誤り、フィード変更、API停止を監視し、失敗時には既存公開データを維持する。

## 優先候補（採点有効化ではなく次の実装候補）

1. METR time horizon（技術能力の直接性が高く、公的に版別データ・方法論が公開。ただし版間断絶を保持する）。
2. 日本の実質賃金・労働時間（公的で定期的、制度化された時系列。賃金の購買力と労働投入の実測）。
3. 発電/蓄電池コスト（生活・生産費用の基盤で、公式データに歴史系列がある。対象/費用定義と再配布権を個別検査）。
4. 日本IT求人（社会移行の需要側を観察する補助指標。公開求人票の再配布条件が未解決なので先に統計集計値を使う）。
5. AIソフトウェア能力/Epoch ECI（時系列拡充に有効、ただし合成指標の方法論改訂を版として保存）。

初期実装でもスコアには直結させず、観測台帳でデータ定義/単位/地域/出典/正規化証拠/重み/頻度/鮮度/再利用条件の要件を満たすまで`score_eligible=false`を維持する。

## Phase 4.6 — 取得テストと実装判断（2026-12-04）

前節の候補調査から、利用条件と取得方法を確認できた6情報源で候補収集を実装した。候補は検証済みデータではなく、公開マイルストーン・ATI採点には使わない。収集ソースは`config/milestone_sources.json`を正とする。候補の本文・全文・要約は保存せず、タイトル、日付、URL、取得日時とレビュー用メタデータだけを保存する。

|実装対象|定義・観測単位|取得/更新/履歴|利用条件・認証|品質上の注意・ATI利用|難易度|
|---|---|---|---|---|---|
|METR time horizon|人間専門家のタスク所要時間を基準に、AI agentが成功する確率がp50/p80となる時間。単位時間。モデルalias、公開日、評価日、版、タスク版、CIを保存。|公式版別YAML `benchmark_results_1_0.yaml` / `benchmark_results_1_1.yaml` をHTTP GET。2026-12-04の取得テストはいずれもHTTP 200。ページに掲載される評価は不定期で、ページ自体は2026-09-08以降更新なし。YAMLは公表されているモデル分の履歴。評価日、個別タスク名、実行環境は項目にないためnull。各行の版識別を確認し、同じファイルに残る1.0行を1.1系列へ混ぜない。変更はrevision追記、取得失敗時は既存ファイル保持。|公開データ・APIキー不要。ページ上の図表/データはCC BY 4.0、METR帰属を表示。商用API・料金なし。|人間タスク所要時間に対する成功確率であり、AIの連続自律稼働時間ではない。16時間超は現行タスクセットで不確かさが大きい。ベンチマーク版を越えた単純結合・将来外挿はしない。先行指標として表示のみ、採点不可。中。|
|AI推論価格|提供者が掲載するモデルの入出力トークン単価。価格の実績であり、品質あたりタスク完了費用ではない。|公式価格ページを手動で照合して日付付きJSON台帳へ登録。月次に再確認する運用候補。適用開始日・モデルバージョンが明記されなければnull。価格改定時は旧recordを残して追記。|APIキー不要の料金表を閲覧。取得やAPI呼び出しは行わない。価格表記の出典リンク付き。表示金額は適用条件・地域・モデル/モードの条件を持つ。|単価の差は品質、context長、Fast/Batch/cache、地域別条件の差を含み、能力比較や実利用コストと同一視しない。leadingの文脈指標、ATI採点不可。低（手動）。|
|日本の実質賃金・労働時間|毎月勤労統計調査の実質賃金（現金給与総額）の前年同月比、総実労働時間、所定内、所定外。日本、調査産業計、事業所5人以上、雇用形態計。時間は月あたり。|厚労省の各月ページから最新XLSXをHTTP取得し、速報/確報ページとシートを正規化。2026-09確報の公開日2026-11-25、対象期間2026-09。月次、複数年の月次履歴は公式サイト掲載分。API認証なしのXLSXを実取得。更新/訂正は既存値を消さずrevisionで保存。|厚労省ウェブの公共データ利用規約（PDL1.0）を適用し、出典と加工を明記。利用可能な系列・ページ個別表示を再確認。e-Stat APIはユーザー登録とapp IDが必要なので使わず、秘密情報も要求しない。|抽出した実質賃金前年比は実質賃金指数そのものではない。直接値を得られない実質賃金指数は未観測のまま表示。速報/確報、標本替え、訂正、基準年、季節調整差を区別する。結果指標、ATI採点不可。中。|

### 取得した実測結果

- METRの2つの公式YAMLを取得・正規化。取得ファイル内の行レベルbenchmark名でTH1.0とTH1.1を分離し、p50/p80・推定値・信頼区間・モデル公開日・タスクセット版・scaffold・出典URL・取得日時を保持する。公式ファイルにないevaluation date、individual task list、execution environmentはnullで、推測補完しない。
- 厚労省の2026年9月確報XLSXで、実質賃金前年同月比+2.0%、総実労働時間132.7時間、所定内123.0時間、所定外9.7時間を確認。実質賃金指数はこの抽出位置から得られなかったため`not_collected`のnull記録を別に保持し、前年同月比で代用しない。
- e-Stat APIを使用するにはe-Statのユーザー登録後、アプリケーションID発行が必要。利用規約は高頻度の大量アクセスを禁じ、負荷に応じたアクセス制限を認める。今回アカウント登録・ID発行は行わない。将来APIへ切り替える場合のSecret名候補は`ESTAT_APP_ID`。GitHub Actionsへ登録するかは別途承認後に行う。匿名で取得できる厚労省公式XLSXを優先する。
- AI価格台帳は料金ページ掲載内容の手動記録であり、推論APIを呼んでいない。価格単位はUSD/100万token。model versionと適用開始日が明示されない項目はnull。月次点検対象。

### 無償候補収集source allowlist

1. METR public GitHub Releases API（公式データrepo metadata）
2. Crossref REST metadata API（DOIを一次論文ページへのlinkとして保持）
3. ClinicalTrials.gov v2 API（試験登録は有効性/承認を意味しない）
4. US Department of Energy公式RSS（本文でなくfeed metadataのみ）
5. arXiv Atom API（論文ページmetadataのみ）
6. PubMed E-utilities（低頻度public metadata query、タイトル・日付・論文link）

公式RSSの再配布条件が不明確なOpenAIニュースは採用しない。厚労省RSSも同省の再配布制限を踏まえず、公式XLSXの統計取得に限定する。各source metadataの利用規約、機械取得方法、対象領域、再配布注意はsource allowlistに記録。要求を個別逐次に限定し、応答サイズを上限管理し、外部XMLのDTD/ENTITYを拒否する。候補タイトルは命令でなく未信頼文字列として保存し、内容の解釈/実行はしない。候補はURL/DOI hashで重複排除し、1run最大10件、超過は永続queueに残す。公開日が取得時より未来、または発見時点ですでに初回90日探索窓より古い既存queue候補は、候補を捨てず隔離queueへ保持しIssue draftから除外する。マイルストーン候補Issue作成はdry-run artifactを確認してから専用手動workflowを明示的に動かす方式とし、collection jobは`issues:read`のみ。今回Issueは作らない。

### 実装後の制約・残課題

- Candidate classifierはタイトルの固定語彙による暫定分類で、意味理解・検証・一次情報保証はしない。出典リンクが一次資料か、独立検証、社会影響、撤回情報をレビューする必要がある。
- MHLW自動更新は最新月を取得する。最新月確報の訂正はrevision保存するが、過去月全体の遡及訂正巡回は未実装。季節調整値は現行レコードに含めない。
- MHLW公式ファイル改変時にXLSXの列構造を見失う場合はcollectorが失敗し、既存値を維持する。実質賃金指数、IT求人、生活必需費、所得保障、電力/電池費用等は追加実装が必要。
- METR公式ページは現在更新停止を明記しているため、データ系列が定期的に増える保証はない。workflowは月次確認を続けるが、No changeで履歴改変や不要commit/deployをしない。

### 参照したPhase 4.6一次資料

- [METR公式time horizon定義、版、CC BY 4.0、16時間の信頼性注意](https://metr.org/time-horizons/)
- [METR公式TH1.0 YAML](https://metr.org/assets/benchmark_results_1_0.yaml)、[TH1.1 YAML](https://metr.org/assets/benchmark_results_1_1.yaml)、[METR公開分析repo](https://github.com/METR/eval-analysis-public)
- [厚労省毎月勤労統計調査](https://www.mhlw.go.jp/toukei/list/30-1a.html)、[2026年9月確報ページ](https://www.mhlw.go.jp/toukei/itiran/roudou/monthly/r08/2609r/2609r.html)、[厚労省著作権・PDL案内](https://www.mhlw.go.jp/chosakuken/)
- [e-Stat API利用ガイド](https://www.e-stat.go.jp/api/api-info/api-guide)、[API利用規約](https://www.e-stat.go.jp/api/terms-of-use)
- [OpenAI公式API料金表](https://developers.openai.com/api/docs/pricing)
- [Crossref REST metadata access](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication)、[ClinicalTrials.gov API](https://clinicaltrials.gov/data-api/about-api)、[arXiv API user manual](https://info.arxiv.org/help/api/user-manual.html)、[NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25501/)、[DOE web reuse policy](https://www.energy.gov/web-policies)

## 参照した一次・公式資料

- [METR Time Horizon](https://metr.org/time-horizons/)、[METR公開分析repo](https://github.com/METR/eval-analysis-public)、[METR Time Horizon 1.1の方法論変更](https://metr.org/blog/2026-01-29-time-horizon-1-1/)
- [Epoch AI ECI downloads/methodology](https://epoch.ai/eci)、[Epoch AI benchmark database](https://epoch.ai/benchmarks)
- [e-Stat API利用ガイド](https://www.e-stat.go.jp/api/api-info/api-guide)、[API利用規約](https://www.e-stat.go.jp/api/terms-of-use)
- [厚労省 毎月勤労統計](https://www.mhlw.go.jp/toukei/list/30-1a.html)、[厚労省実質賃金の定義/説明](https://www.mhlw.go.jp/toukei/itiran/roudou/roukei/0110/sankou3.html)
- [総務省 家計調査](https://www.stat.go.jp/english/data/kakei/)、[統計局 家計調査FAQ](https://www.stat.go.jp/english/data/kakei/1564.htm)
- [METI産業用ロボット資料](https://www.meti.go.jp/statistics/toppage/topics/jisshinaiyou/chosakeikakufiles/34_seisandoutai.pdf)、[IFR World Roboticsデータ商品と価格](https://ifr.org/worldrobotics/data)
- [IRENA Renewable Power Generation Costs](https://www.irena.org/Publications/2025/Jul/Renewable-Power-Generation-Costs-in-2024)、[IRENA cost data overview](https://www.irena.org/Energy-Transition/Technology/Power-generation-costs)
- [IEA lithium-ion battery price CSV chart](https://www.iea.org/data-and-statistics/charts/price-of-selected-battery-metals-and-lithium-ion-battery-packs-2015-2025)
- [ITER roadmap/milestones](https://www.iter.org/project/road-iter)、[DOE fusion roadmap](https://www.energy.gov/fusion/office-fusion)
- [OpenAlex API/authentication and CC0](https://help.openalex.org/api/authentication/)、[OECD Social Benefit Recipients Database](https://www.oecd.org/en/data/datasets/social-benefit-recipients-socr-database.html)
- [ハローワーク求人情報提供サービス利用案内](https://www.hellowork.mhlw.go.jp/doc/service_manual_chiho.pdf)


# Phase 4.7 data-source research (2026-12-04)

This document records the source and implementation choices for measured observations added in Phase 4.7. Values are descriptive only: none are ATI inputs. “Manual” means the value was read from an official published table/report and source-attributed; it does not imply a tested recurring downloader.

## METR freshness and comparability

The repository collector reads METR's public TH1.0/TH1.1 YAML artifacts. The TH1.1 file currently ends with model releases dated 2026-04. METR's [Time Horizons page](https://metr.org/time-horizons/) says the page/series is no longer actively updated (last page update 2026-09-08). That is a source publication/scope limitation, not evidence that the collector's network request timed out. A METR repository [issue #43](https://github.com/METR/eval-analysis-public/issues/43) opened 2026-10-05 asks to resume updates to `runs.jsonl`; this also signals a publication gap, not a new TH1.1 observation.

METR's [2026 Q4 capability post](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) published a chart/data series labeled “TH1.1 and TH2”, including models released after April. It combines methodologies and cannot be appended to the existing TH1.1 series. The post describes a distinct TH2 suite, different task count/families and partially different baselining. A reusable raw TH2-only series and the chart asset's redistribution terms were not established here, so no values were imported. We did not find a separately published, licensed TH2 observation file with task-level records in the collector's allowlist. The existing monthly workflow continues checking the official YAML but cannot manufacture observations METR has not published.

Keep dates separate: `model_release_date` is model release, `evaluation_date` is absent where METR omits it, METR post/page date is public posting, and `retrieved_at` is the collector's fetch date. The latest TH1.1 model release is not necessarily the latest evaluation or publication. The UI now states the series freshness limit and labels values as benchmark task-duration capability at a specified success probability, never continuous autonomous runtime. TH1.0, TH1.1 and any future TH2-only observations must remain separate series.

Source terms: METR's [time-horizons page](https://metr.org/time-horizons/) states its displayed/raw series are CC BY 4.0; attribution is retained. The Q4 blog/chart is not imported pending a clear dataset license and comparability review. Collector automation is monthly; updates depend on upstream publication.

## Added measured series

| Indicator(s) | Current observation and scope | Official source / format | Terms and automation | Limits / ATI |
|---|---|---|---|---|
| Solar, onshore wind, offshore wind LCOE | Global weighted average of newly commissioned projects, 2010 and 2024; USD 2024/kWh | IRENA, *Renewable Power Generation Costs in 2024*, report/executive summary | Report says reuse with attribution unless otherwise stated; third-party content excluded. Manually transcribed, not scheduled | LCOE is not household tariffs; aggregate global weighted project estimates are not Japan-specific. Context/leading technology cost; score disabled. Report's 2025 vintage is a lagged annual estimate. |
| Battery storage cost | Global series, 2010 and 2024; USD 2024/kWh, as summarized by IRENA | Same IRENA report | Same attribution conditions; manually transcribed | Report summary's boundary is not safely interchangeable with cell, pack, or installed system cost. Retain as “storage cost”; do not infer system configuration. Score disabled. |
| Industrial robot production | Japan, 2026-01: 16,496 units produced | METI Indexes of Industrial Production monthly official PDF/table | Public official table; manually read; no recurring collector configured | Production is not installed units, operating stock, robot density, commercial use, or reduced human intervention. Industry survey coverage applies. Score disabled. IFR paid products not used. |
| CPI food, housing, utilities, health, transport/communications | Japan national index, 2026-10, 2025=100: 104.3, 101.4, 100.4, 103.6, 103.9 | Statistics Bureau of Japan, monthly CPI release PDF; 2025-base series | [Statistics Bureau reuse terms](https://www.stat.go.jp/info/riyou.html): public data under PDL 1.0 with source and processing attribution unless third-party material excluded. Values read from official PDF; not scheduled | CPI measures fixed-basket price movement, not spending, quantities, income burden, or welfare. Housing includes imputed rent and is not market rent. New base started in 2025; 2020-base files are separate and must not be spliced without official linking. Score disabled. |
| Japan Gini | 2020: 32.3 (World Bank scale 0–100) | World Bank WDI API/download, Japan series `SI.POV.GINI` | Public WDI under CC BY 4.0 plus World Bank dataset terms; manual observation record | Based on household survey harmonization/Poverty and Inequality Platform; latest available year is 2020, so stale for current distribution. Survey income concepts differ. Score disabled. |
| Japan real wage index (CPI all items) | 2026-09 final, 2020=100: 85.2; year-on-year +2.0% is a separate existing series | MHLW Monthly Labour Survey final table and e-Stat downloadable official XLSX | MHLW/e-Stat table download is available without API credentials; current value was transcribed from official final results. PDL/public-stat attribution applies. No collector for this table is currently configured. | Establishment size 5+, all industries, total workers; the real-wage-index table's CPI adjustment must be identified. Preliminary and final releases/revisions remain distinct. Do not infer index from the YoY rate. |

### Source/API notes and deferred candidates

- **MHLW/e-Stat**: the e-Stat website provides official table files (including XLSX) for direct download without an app ID; the e-Stat API requires user registration and an application ID. We did not register. If an API collector is later approved, use GitHub Actions secret `ESTAT_APP_ID`, honor the API terms, request limits and attribution requirements, and keep direct file download as the no-secret alternative. Current work used official MHLW/e-Stat downloadable table data; a recurring automated file collector and checksum/revision policy remain unimplemented.
- **IRENA**: public annual report/PDF supports a long retrospective series. It is not a stable live API; extraction requires preserving table definitions and report vintage. IEA/EIA/ANRE alternatives need series-specific rights and country definitions reviewed before adoption.
- **IFR**: annual installation and operational-stock statistics are sold as products; not purchased or copied. Government production statistics provide a narrower proxy only.
- **Basic living costs**: CPI categories are available monthly, with historical files and linked base-year products. Household expenditure, service quantity and income burden need separate Household Survey series; no spending observations were added in this increment.
- **OECD income distribution/productivity**: public SDMX access exists for some series, but dataset/table definitions and reuse conditions must be verified per series before automation. No e-Stat API secret was available.
- **IT jobs, employment, unemployment, working hours, productivity, labour share, median disposable income and poverty**: official series are candidates, not newly added observations in this increment. Unemployment or fewer hours alone are not evidence of abundance; distinguish voluntary time, joblessness, participation and real income.

## Inference pricing observations

`config/inference_prices.json` now records current official list prices from [OpenAI](https://developers.openai.com/api/docs/pricing), [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), and [Google Gemini](https://ai.google.dev/gemini-api/docs/pricing). Records include provider/model version, checked date (2026-12-04), USD per million input/output tokens, available cached and batch rates, context/tier conditions, and `price_applies_from: null` where official effective dates were not stated. These are manual snapshots, not a history reconstructed from current prices. No paid API request was made. Differences in model capability, context, tokenizer, cache, batch, preview status and inference tokens make raw token prices non-equivalent; task completion cost at equal quality remains unmeasured. A future updater should use a reviewed JSON entry template/CLI rather than scrape pages whose terms and structure may change.

## Milestone candidate dates and importance

Candidate `source_date` is now distinct from `event_date` and `planned_date`; source-date semantics identify RSS publication/update, formal publication, registry first-post or release date where known. Events and outcomes stay `unverified`; future planned dates are not represented as completed events. Importance (`high`, `medium`, `low`, `unknown`) is title-only rules-based triage with an explicit reason, never a verified assessment. No candidate is deleted for low/unknown priority. The Phase 4.6 artifact's 20 future dates were PubMed metadata dates for 2027 and were quarantined as future-source-date records; they were not evidence of future outcomes. Stale records remain retained separately. The latest Phase 4.7 dry-run report must be reviewed before any Issue creation; this phase does not create Issues or approve milestones.

## Review queue mode comparison

| Mode | Review convenience | Duplicates / backlog | Approval history | Issue/notification burden | Assessment |
|---|---|---|---|---|---|
| One Issue per candidate | Focused discussion and assignment | Strong per-item dedupe, but cross-run backlog can be scattered | Good per candidate | High volume | Useful only for exceptional/high-impact items |
| One weekly digest Issue | Efficient batch review, one notification | Requires stable candidate IDs and explicit checked/accepted/rejected state in the body or artifact | Changes are harder to attribute per row | Low | Best for small teams if edits retain durable audit trail |
| Hybrid digest + high-priority individual issues | Batch review for ordinary items; focused thread for consequential events | Digest carries all IDs/status; individual issue links back to same ID | Good when cross-linked and decision is recorded in data | Moderate | **Recommended**: weekly digest as queue of record; individual issues only for human-reviewed high-priority candidates. Keep `pending_review` in canonical data until a reviewed record is committed. |

No workflow change to Issue creation mode is made here; no Issues are created. Labels alone cannot approve a milestone.

## IRENA 2025 report update (reviewed 2026-12-04)

The official *Renewable power generation costs in 2025* report was published 2026-07-02. The executive summary states global weighted-average LCOE for newly commissioned utility-scale projects in 2025 at 44 USD/MWh for solar PV, 33 USD/MWh for onshore wind, and 78 USD/MWh for offshore wind; it labels these as 2025 USD. The report also estimates approximately 140 USD/kWh installed cost for a four-hour utility-scale battery. These are manual transcriptions from the official report, not a machine-readable API feed. The report permits reuse with acknowledgement, except separately attributed third-party content, which is excluded. See the [report and download](https://www.irena.org/Publications/2026/Jul/Renewable-Power-Generation-Costs-in-2025) and [official executive summary PDF](https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2026/Jul/IRENA_TEC_RPGC_2025_Executive_summary_2026.pdf).

To preserve currency basis and cost boundary, these are separate indicators from the pre-existing 2024 USD/kWh series: 2025 USD/MWh values are stored in kWh units by the explicit MWh-to-kWh unit conversion (44→0.044, 33→0.033, 78→0.078); the four-hour battery system installed cost is a separate approximate metric and must not be merged with cell, pack, or unspecified storage cost. No earlier values or snapshots were overwritten. All remain manual, descriptive, and excluded from ATI scoring.

## Phase 4.8 source and queue audit (2026-12-05)

### Existing candidate source coverage

The 6 currently configured sources are METR release API, Crossref, ClinicalTrials.gov, DOE RSS, arXiv Atom, and PubMed E-utilities. Prior successful collection (`47352359614`) reported 72 discovered records: PubMed 20, arXiv 20, Crossref 12, ClinicalTrials.gov 20; METR and DOE 0. The final report said 40 eligible plus 32 quarantined (20 future-dated PubMed metadata and 12 stale-at-first-discovery Crossref records).

The currently retained local queue is 62 rows: OpenAI News 30, ClinicalTrials.gov 20, Crossref 12. All are pending review; the 30 OpenAI items are not in the active six-source registry. The queue has no arXiv or PubMed items and no records for robotics, work/labour, living cost, distribution, or social institutions. Its retained count is therefore 10 below the Phase 4.6 report, and its source composition does not match that report's stated final queue. The Phase 4.6 Actions artifact was listed but its contents could not be materialized in this host; the exact transition and the missing records cannot be attributed to deletion, dedupe, or a source switch with available evidence. Treat this as an unresolved candidate-history integrity gap. No row was removed or altered to force the counts to match.

Candidate inclusion was a query/output property, not balanced coverage: only recent results were retained, each source had a 20-row query/page limit, and `arxiv_ai`, `crossref_ai`, PubMed, and ClinicalTrials queries searched broad AI-related metadata. The 20-item ceiling per source and the use of current query output caused science/health/intellectual-work bias. Candidate priority must not be interpreted as a measure of actual domain activity. The previous top ten were the first ten by rules-based priority/date; no cross-domain relevance score existed.

### Digest and review state

`pipeline.milestone_digest` now creates a single weekly digest with stable candidate IDs, at most 10 pending candidates and at most 3 priority slots. It records source/domain/importance counts, a candidate's review status and last digest date, carries the remaining candidates, and rotates candidates not previously included before resurfacing already-digested ones. A source refresh updates metadata but preserves `review_status`, reviewer, review date/note and prior digest date. `dry_run` still creates only JSON draft material; it does not call the GitHub Issues write API or publish milestone records. Existing individual Issue creation remains gated behind an explicit workflow input and is not run in this phase.

Importance is title-only triage with a rationale. The rules now emphasize evidenced outcomes/harms (verified discovery, actual commercial operation, enacted benefits, reduced costs/hours, retraction, shutdown, layoffs) as high and demonstrations/results as medium; proposals and partnerships remain low. This is not a verified or calibrated classifier. It can miss important events expressed in other language and can misclassify headlines. High-priority results still require a human source, evidence, maturity, independence, and social-impact review.

### Live dry-run limitation

The local host could not resolve `api.worldbank.org`, `api.crossref.org`, or `www.stat.go.jp` on 2026-12-05 (`Temporary failure in name resolution`). The available GitHub connector supports reading runs/artifacts and reruns but provides no workflow-dispatch operation. Therefore no live collection/digest is reported here. The local offline queue replay is only a stale-state test, not a fresh run. To perform the approved dry-run in GitHub UI: open **Actions → Collect milestone candidates (review required) → Run workflow → branch `main` → leave `create_issues` unchecked/false and `report_run_id` blank → Run workflow**. Verify only the `collect` job runs and `create-issues` is skipped; inspect the `milestone-candidate-state` artifact's `report.json`/`queue.json`. Do not set `create_issues` to true.

### Manual update tracking and scheduled collectors

`config/manual_update_registry.json` (mirrored into the Pages data folder) tracks manual METR review, official inference-price review, the MHLW real-wage index gap, METI robot-production transcription, and IRENA LCOE/storage cost records. It gives last check, reminder due date, steps, source URL, cadence and estimated minutes. Reminder dates are operational plans, not proof of a successful source check. The dashboard shows automated/manual counts, due reminders and explicitly labels Actions run history and candidate queue counts as not linked rather than reporting invented success.

The Statistics Bureau CPI result page links a national monthly CSV from January 2025 onward. The official site states PDL 1.0 applies absent a different rights notice and requests source attribution. `pipeline.collectors.japan_cpi` parses the official 2025-base national CSV for food, housing, utilities, medical care, and transportation/communications, keeps only the latest period per category, preserves old revisions, and rejects missing categories. It is wired to the existing monthly observation workflow. CPI remains a price index; it is not household spending, consumption volume, income burden, or a living-standard score. The CSV itself does not give a verified publication date in the collector, so `published_at` remains null. The parser has synthetic fixture tests, but the current DNS failure prevented a live CSV parse; first Actions execution is required to validate the upstream layout.

The World Bank `SI.POV.GINI` indicator is documented in WDI with the Poverty and Inequality Platform as source; the Data Catalog lists its dataset under CC BY 4.0. The existing public Indicators API path needs no app ID and is now an optional monthly source-filtered collector into `distribution.json`. Its failure is isolated with `continue-on-error`; previous distribution history is validated and committed unchanged. Observation years remain survey-based/irregular despite monthly refresh, and the source data do not provide a monthly social trend. First live Gini fetch remains unverified in this host because DNS resolution failed. The next successful monthly Actions run will be the first execution check.

METI's current production pages provide preliminary/revised XLSX/PDF tables; the existing robot-series record is one manually transcribed monthly production value. No stable machine-readable series endpoint has been tested here, so it remains manual. IRENA LCOE and battery system costs are annual report transcriptions, while provider token prices are changing official HTML pages with differing terms and pricing conditions; all remain manual. No paid data/API was used.

### Basic living time and uncovered areas

The conceptual result indicator is `required paid work hours/month = defined basic-needs basket cost/month ÷ take-home hourly labour income`. No numeric value is emitted. A Japan Household Survey average expense is a revealed consumption amount, not the minimum adequate basket; a relative-poverty line is a distributional threshold, not a priced needs basket. Household disposable income and number of earners can be obtained from official household surveys, while MHLW wage/hours averages describe establishments with 5+ employees across industries and employment forms. These samples cannot be divided without a matched household/work-income definition, tax/benefit treatment, hours denominator, regional cost basis, and household composition. A future trial should begin with a transparent, priced single-adult rental basket and a matched official worker earnings/hours series, then show scenario/sensitivity ranges; if no consistent source exists, report unavailable rather than an estimate. Decreases in hours must be accompanied by independent evidence that basic consumption/access is maintained.

IT jobs: MHLW Hello Work occupational job openings/ratios can be machine-readable in official tables, but represent only the public employment service; occupation-code revisions and classified IT job categories need a documented concordance. A decline alone does not identify AI displacement. The monthly labour survey can supply wages/hours but is not an IT occupation employment count. No IT-job series was added because an authenticated, comparable long-run source was not validated during this host's DNS failure.

Science: publication volume is not verified discovery. Prefer reviewed milestone records with independent reproduction, methods, and retractions; no single defensible recurring quantitative series was found for AI-discovered science, research duration reduction, or practical adoption. Manufacturing/robot production is not productivity, labor per unit, or commercial deployment. METI industrial output and labour productivity can be explored as contextual indicators, but official series definitions and sector concordance are required. Logistics and agriculture labor-input-per-output series were not validated for common denominators; these remain unobserved rather than represented by unrelated proxy data.

AI capability: the official METR time-horizon page says its TH1.1 series stopped being updated and has a last-updated date of 2026-09-08; the collected TH1.1 model-release range still ends 2026-04. METR's 2026-11-20 capability update discusses TH2 (verifiable) and MirrorCode alongside TH1.1 using distinct task distributions and estimates trends from noisy data. No raw TH2 candidate was joined to TH1.1. A separate dataset/version and data-quality review is needed before collecting a TH2 series. SWE-bench Verified provides a same mini-SWE-agent environment default view and task solve rate, but scores are environment-, agent-scaffold-, and benchmark-release-dependent; training contamination and issue memorization limit between-model causal interpretation. Treat benchmark scores as leading measures only, never realized labor substitution.

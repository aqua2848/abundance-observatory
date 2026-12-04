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

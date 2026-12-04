export type Region = 'World' | 'JP' | 'US' | 'EU' | 'CN'
export type AxisKey = 'technical' | 'economic' | 'social'
export type DataStatus = 'not_collected' | 'observed' | 'demo'

export type Domain = {
  id: string
  number: string
  title: string
  english: string
  axis: AxisKey
  description: string
  candidates: string[]
  status: DataStatus
}

export const regions: { id: Region; label: string }[] = [
  { id: 'World', label: '世界' },
  { id: 'JP', label: '日本' },
  { id: 'US', label: '米国' },
  { id: 'EU', label: '欧州' },
  { id: 'CN', label: '中国' },
]

export const domains: Domain[] = [
  { id: 'intelligence', number: '01', title: '知的労働', english: 'Knowledge work', axis: 'technical', description: 'AIは知的タスクをどこまで自律して担えるか。', candidates: ['自律タスク完遂時間', 'AI推論コスト', '人間の監督・修正時間'], status: 'not_collected' },
  { id: 'science', number: '02', title: '科学研究', english: 'Scientific research', axis: 'technical', description: '研究の発見と検証に、AIがどのように貢献しているか。', candidates: ['第三者検証済み成果', '研究開発期間', '実験確認済み新材料'], status: 'not_collected' },
  { id: 'robotics', number: '03', title: 'ロボティクス', english: 'Robotics', axis: 'technical', description: 'ロボットが現実の作業環境で代替できる仕事の範囲。', candidates: ['労働者あたりロボット密度', '商用稼働実績', '人間の介入なしの稼働時間'], status: 'not_collected' },
  { id: 'energy', number: '04', title: 'エネルギー', english: 'Energy', axis: 'economic', description: '生産活動を支えるエネルギーの供給能力と費用。', candidates: ['実質小売電力価格', '蓄電池コスト', '発電構成と安定性'], status: 'not_collected' },
  { id: 'production', number: '05', title: '製造・物流・農業', english: 'Production & logistics', axis: 'economic', description: '生活に必要な財の供給量と生産にかかる費用。', candidates: ['労働生産性', '食料の実質価格', '単位生産あたり労働時間'], status: 'not_collected' },
  { id: 'work', number: '06', title: '雇用・労働', english: 'Employment & work', axis: 'social', description: '技術変化とともに、雇用・所得・労働時間がどう変わるか。', candidates: ['年間労働時間', '実質賃金', '失業率と所得保障'], status: 'not_collected' },
  { id: 'institutions', number: '07', title: '社会制度', english: 'Social institutions', axis: 'social', description: '労働に依存しない生活を支える制度がどう整うか。', candidates: ['所得保障の対象人口', '制度の成立・施行', '効果検証'], status: 'not_collected' },
  { id: 'living-cost', number: '08', title: '生活コスト', english: 'Cost of living', axis: 'economic', description: '基本的な生活を維持するための経済的負担。', candidates: ['基本生活費の所得比', '住宅費', '生活費に必要な労働時間'], status: 'not_collected' },
  { id: 'distribution', number: '09', title: '富の分配', english: 'Wealth distribution', axis: 'social', description: '生産性向上の恩恵が一般市民にも届いているか。', candidates: ['実質可処分所得の中央値', '労働分配率', '貧困率・アクセス率'], status: 'not_collected' },
  { id: 'health', number: '10', title: '医療・生命科学', english: 'Health & life sciences', axis: 'social', description: '健康維持の技術、費用、サービスへのアクセス。', candidates: ['医薬品の承認・普及', '健康寿命', '医療アクセスと自己負担'], status: 'not_collected' },
]

export const axisMeta: Record<AxisKey, { title: string; english: string; short: string; color: string; description: string }> = {
  technical: { title: '技術的充足', english: 'Technical abundance', short: 'TECH', color: 'mint', description: '労働への依存を減らしながら提供できる技術的能力' },
  economic: { title: '経済的充足', english: 'Economic abundance', short: 'ECON', color: 'blue', description: '財やサービスが経済的に利用可能になる度合い' },
  social: { title: '社会的充足', english: 'Social abundance', short: 'SOCIAL', color: 'amber', description: '生産性の恩恵が広く生活へ還元される度合い' },
}

export const roadmap = [
  { stage: 0, title: '労働依存社会', description: '生活維持に多くの人の労働が必要', criteria: ['基本生活費を得るための労働時間', '所得と雇用の分布'] },
  { stage: 1, title: '知的労働の自動化', description: 'AIが多くの知的労働を自律的に遂行', criteria: ['タスクの自律完遂率', '長時間稼働の信頼性'] },
  { stage: 2, title: '物理的労働の自動化', description: 'ロボットが物理作業を広範囲に代替', criteria: ['商用環境の稼働実績', '人間の介入頻度'] },
  { stage: 3, title: '生産コストの大幅低下', description: '基礎的な供給コストが大きく低下', criteria: ['エネルギー・食料の実質価格', '生産性と労働投入'] },
  { stage: 4, title: '基本生活の保障', description: '労働の有無にかかわらず基本生活を維持', criteria: ['所得保障の対象範囲', '基本サービスへのアクセス'] },
  { stage: 5, title: '金銭依存からの解放', description: '基本財・サービス利用で金銭が必須でない', criteria: ['無償または普遍的サービスの範囲', '実際の利用可能性'] },
]

export const demoTrend = [
  { period: '2021', signal: 22 },
  { period: '2022', signal: 28 },
  { period: '2023', signal: 31 },
  { period: '2024', signal: 43 },
  { period: '2025', signal: 49 },
  { period: '2026', signal: 61 },
]

export const dashboardStats = [
  { label: '公開中の実測指標', value: '0', unit: '件', note: '収集前' },
  { label: 'スコア対象カバレッジ', value: '未算出', unit: '', note: '指標定義なし' },
  { label: '技術・社会ギャップ', value: '—', unit: '', note: '軸スコア未算出' },
  { label: '基本生活労働時間', value: '—', unit: '', note: '条件データなし' },
  { label: '観測領域', value: '10', unit: '領域', note: '定義済み' },
  { label: '評価軸', value: '03', unit: '軸', note: '独立して評価' },
  { label: '次回見直し', value: '—', unit: '', note: '日程未設定' },
]

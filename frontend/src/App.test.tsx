import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'

afterEach(cleanup)
afterEach(() => vi.unstubAllGlobals())

const demoApiRecords = [
  { indicator_id: 'electricity_access', region: 'WLD', observation_period: '2024', value: 91.926, unit: '% of population', source_last_updated: '2026-11-11', source_organization: 'ESMAP', status: 'observed' },
  { indicator_id: 'basic_sanitation_access', region: 'WLD', observation_period: '2024', value: 82.161, unit: '% of population', source_last_updated: '2026-11-11', source_organization: 'WHO/UNICEF JMP', status: 'observed' },
  { indicator_id: 'life_expectancy_at_birth', region: 'WLD', observation_period: '2024', value: 73.481, unit: 'years', source_last_updated: '2026-11-11', source_organization: 'UN WPP', status: 'observed' },
]

const demoApiCatalog = {
  indicators: demoApiRecords.map((record) => ({
    id: record.indicator_id,
    source_indicator_id: 'TEST.CODE',
    source_id: 'world_bank_wdi',
    name_ja: record.indicator_id,
    unit: record.unit,
    reuse: { license: 'CC BY 4.0', attribution: record.source_organization },
    score_eligible: false,
    signal_role: 'outcome',
    signal_role_reason: 'fixture',
    domain_id: 'energy',
    source_organization: record.source_organization,
    update_cadence: 'fixture',
    update_mode: 'automated',
  })),
}

const demoMilestones = [{
  milestone_id: 'sample-resolution', date: '2015-09-25', title: 'テスト用の制度上の節目', summary: '実施や効果とは区別した説明です。',
  direction: 'progress', domain_id: 'institutions', region: 'WLD', maturity: 'adopted', source_type: 'intergovernmental_resolution',
  verification_status: 'primary', editorial_review: { status: 'pending_review', reviewer: null, reviewed_at: null, notes: '' },
  stage_links: [4], source_title: '一次資料', source_url: 'https://example.org/source', record_relation: { type: 'original', milestone_id: null },
}]

const demoMetr = [{ observation_id: 'metr:fixture', model_name: 'fixture-model', model_alias: 'fixture-model', model_release_date: '2026-09-01', evaluation_date: null, benchmark_name: 'METR-Horizon-v1.1', benchmark_version: '1.1', success_probability: 0.5, horizon_hours: 1.5, confidence_interval_hours: { low: 1, high: 2 }, evaluation_tasks: null, execution_environment: null, tasks_version: 'fixture', scaffolds: [], source_url: 'https://metr.org/time-horizons/', retrieved_at: '2026-12-04T00:00:00Z', revision: 1, status: 'observed' }]
const demoJapanLabor = [{ observation_id: 'real_wage_yoy:JPN:2026-09:final', indicator_id: 'real_wage_yoy', region: 'JPN', observation_period: '2026-09', value: 2, revision: 1, unit: '%', retrieved_at: '2026-12-04T00:00:00Z', published_at: '2026-11-25', source_url: 'https://example.org/labor', source_organization: 'MHLW', source_license: 'PDL1.0', source_last_updated: null, status: 'observed', statistical_release_status: 'final' }]
const hypothesisFixture = { hypotheses: [
  { id: 'H1', name: '知的労働の供給制約が緩和される', description: 'fixture', relevance: 'fixture', supporting_observations: ['support pattern'], contrary_observations: ['counter pattern'], needed_indicators: ['AI capability'], indicator_links: [{ indicator_id: 'metr_time_horizon', evidence_relation: 'direct', reason: 'benchmark only' }], related_milestones: [], hypothesis_relations: 'not causal', evaluation_conditions: 'fixture', current_limits: 'fixture' },
  { id: 'H7', name: '生活と雇用の結びつきが弱くなる', description: 'fixture', relevance: 'fixture', supporting_observations: [], contrary_observations: [], needed_indicators: ['income support'], indicator_links: [{ indicator_id: 'electricity_access', evidence_relation: 'indirect', reason: 'access only' }], related_milestones: [], hypothesis_relations: 'not causal', evaluation_conditions: 'fixture', current_limits: 'fixture' },
] }
const assessmentFixture = { assessments: [
  { target_month: '2026-12', hypothesis_id: 'H1', state: 'mixed', evidence_strength: 'low', data_freshness: 'fresh', observation_period: '2025-2026', comparability: 'partially_comparable', indicator_coverage: { available: 1, required: 2, status: 'partial_or_unavailable' }, rationale: 'support and counterevidence coexist', supporting_evidence: ['support item'], contrary_evidence: ['counter item'], unknowns: ['task evaluation missing'], used_observation_snapshot_ids: [], approved_milestone_ids: [], methodology_version: '0.1.0', evaluated_at: '2026-12-05T00:00:00Z', review_status: 'pending_review' },
  { target_month: '2026-12', hypothesis_id: 'H7', state: 'insufficient_evidence', evidence_strength: 'none', data_freshness: 'unknown', observation_period: null, comparability: 'insufficient', indicator_coverage: { available: 1, required: 4, status: 'partial_or_unavailable' }, rationale: 'not enough', supporting_evidence: [], contrary_evidence: [], unknowns: ['income support missing'], used_observation_snapshot_ids: [], approved_milestone_ids: [], methodology_version: '0.1.0', evaluated_at: '2026-12-05T00:00:00Z', review_status: 'pending_review' },
] }
const scenarioFixture = { scenarios: [] }
const reportFixture = { revisions: [{
  report_id: 'report-fixture', target_month: '2026-12', report_type: 'baseline', period_status: 'in_progress', review_status: 'pending_review',
  executive_summary: ['初回ベースラインです。'], important_signals: [{ signal_id: 'sig-fixture', temporal_class: 'BASELINE', title: '過去傾向', notification_level: 'INFO', review_status: 'pending_review' }],
  progress_by_axis: { technical: [], economic: [], social: [], comparability_note: 'fixture' },
  hypotheses: [{ hypothesis_id: 'H1', current_state: 'insufficient_evidence', previous_state: null, review_status: 'pending_review' }],
  coverage: [{ domain_id: 'intelligence', measured_indicator_count: 1, automated_indicator_count: 0, manual_indicator_count: 1, latest_observation_period: '2026-04' }],
  data_quality: { missing_or_late_data: ['基本生活労働時間'], caveats: ['比較不能です。'] }, comparison: { available: false, reason: '前月なし' },
}] }

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn((url: string) => Promise.resolve({
    ok: true,
    json: async () => url.includes('/reports/index') ? { months: ['2026-12'] } : url.includes('/reports/') ? reportFixture : url.includes('manual_update_registry') ? { indicators: [] } : url.includes('signals/history') ? { signals: [] } : url.includes('signals/rule-status') ? { rule_evaluations: [] } : url.includes('signals/reviews') ? { events: [] } : url.includes('hypotheses.json') ? hypothesisFixture : url.includes('hypothesis_assessments') ? assessmentFixture : url.includes('scenarios.json') ? scenarioFixture : url.includes('indicators.json') ? demoApiCatalog : url.includes('milestones/') ? demoMilestones : url.includes('metr_time_horizons') ? demoMetr : url.includes('japan_labor') ? demoJapanLabor : url.includes('inference_prices') ? { records: [] } : /energy_costs|robotics|japan_cost_of_living|distribution/.test(url) ? [] : demoApiRecords,
  })))
})

describe('Abundance Observatory MVP', () => {
  it('shows all ten observation areas and marks demo data clearly', () => {
    render(<App />)
    expect(screen.getByRole('heading', { name: /充足社会への移行を/ })).toBeInTheDocument()
    expect(screen.getByText('DEMO / 概念表示')).toBeInTheDocument()
    expect(screen.getAllByText('知的労働').length).toBeGreaterThan(0)
    expect(screen.getAllByText('医療・生命科学').length).toBeGreaterThan(0)
    expect(screen.getAllByText('算出不可')).toHaveLength(3)
    expect(screen.getByText('技術・社会ギャップ')).toBeInTheDocument()
    expect(screen.getByText('基本生活労働時間')).toBeInTheDocument()
    expect(screen.getByText('レビュー済みの出来事はまだありません。')).toBeInTheDocument()
  })

  it('shows source-backed observations separately from the demo index chart', async () => {
    render(<App />)
    expect(await screen.findByText('出典付きの実測値。')).toBeInTheDocument()
    expect(await screen.findByText(/73\.48/)).toBeInTheDocument()
    expect(screen.getByText('DEMO / 概念表示')).toBeInTheDocument()
    expect(screen.getByText(/スコア対象外/)).toBeInTheDocument()
  })

  it('distinguishes configured schedules from unlinked run history', async () => {
    render(<App />)
    expect(await screen.findByRole('heading', { name: '観測システムの運用状況。' })).toBeInTheDocument()
    expect(screen.getByText('collector実行履歴')).toBeInTheDocument()
    expect(screen.getAllByText('未連携').length).toBeGreaterThan(0)
  })

  it('shows METR method and outcome data with version and release status', async () => {
    render(<App />)
    expect(await screen.findByRole('img', { name: /METR-Horizon-v1\.1 p50 time horizon/ })).toBeInTheDocument()
    expect(screen.getByText(/AIが連続して自律稼働できる時間を意味しません/)).toBeInTheDocument()
    expect(screen.getByText(/実質賃金の前年同月比/)).toBeInTheDocument()
    expect(screen.getByText('確報')).toBeInTheDocument()
  })

  it('lets visitors inspect a domain and its measurement candidates', () => {
    render(<App />)
    fireEvent.click(screen.getAllByRole('button', { name: /知的労働/ })[0])
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(screen.getByText('AI推論コスト')).toBeInTheDocument()
    expect(screen.getByText('採点可能な時系列はありません')).toBeInTheDocument()
  })

  it('navigates to roadmap and explains that stages are not inferred from a score', () => {
    render(<App />)
    fireEvent.click(screen.getAllByRole('button', { name: '社会ロードマップ' })[0])
    expect(screen.getByText(/Stageは単一の総合スコアから決定しません。世界の条件と根拠を確認します。/)).toBeInTheDocument()
    expect(screen.getAllByText('判定不能').length).toBeGreaterThan(1)
  })

  it('shows provenance and pending editorial review in the milestone timeline', async () => {
    render(<App />)
    fireEvent.click(screen.getByRole('button', { name: 'マイルストーン' }))
    expect(await screen.findByRole('heading', { name: 'テスト用の制度上の節目' })).toBeInTheDocument()
    expect(screen.getByText('人手レビュー待ち')).toBeInTheDocument()
    expect(screen.getByText(/関連付けは達成の証拠を意味しません/)).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('方向で絞り込み'), { target: { value: 'regression' } })
    expect(screen.getByText(/この条件に一致する記録はありません/)).toBeInTheDocument()
  })

  it('shows hypothesis assessment as insufficient evidence and separates scenario data', async () => {
    render(<App />)
    fireEvent.click(screen.getByRole('button', { name: '移行仮説' }))
    expect(await screen.findByRole('heading', { name: '生活と雇用の結びつきが弱くなる' })).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: '知的労働の供給制約が緩和される' })).toBeInTheDocument()
    expect(screen.getByText('観測不足')).toBeInTheDocument()
    expect(screen.getByText('混在')).toBeInTheDocument()
    expect(screen.getByText(/fixture-model · 1.5 h · TH1.1/)).toBeInTheDocument()
    expect(screen.getByText('support pattern')).toBeInTheDocument()
    expect(screen.getByText('support item')).toBeInTheDocument()
    expect(screen.getByText('counter item')).toBeInTheDocument()
    expect(screen.getByText(/未承認マイルストーンは評価根拠に使用していません/)).toBeInTheDocument()
    expect(screen.getByText('実測値は算出不可')).toBeInTheDocument()
  })

  it('switches the region and color theme accessibly', () => {
    render(<App />)
    fireEvent.change(screen.getAllByLabelText('対象地域')[0], { target: { value: 'JP' } })
    expect(screen.getByText('日本の観測')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'ライトモードに切り替え' }))
    expect(screen.getByRole('button', { name: 'ダークモードに切り替え' })).toBeInTheDocument()
  })

  it('shows unavailable-region data as missing instead of zero', async () => {
    render(<App />)
    fireEvent.change(screen.getAllByLabelText('対象地域')[0], { target: { value: 'EU' } })
    expect(await screen.findAllByText('この地域の系列は未収録です')).toHaveLength(3)
    expect(screen.queryByText(/0\.00/)).not.toBeInTheDocument()
  })

  it('renders the initial monthly baseline and states that previous-month comparison is unavailable', async () => {
    render(<App />)
    fireEvent.click(screen.getByRole('button', { name: '月次レポート' }))
    expect(await screen.findByRole('heading', { name: 'H1〜H7' })).toBeInTheDocument()
    expect(screen.getAllByText(/初回ベースライン/).length).toBeGreaterThan(0)
    expect(screen.getByText(/変化ゼロとは扱いません/)).toBeInTheDocument()
    expect(screen.getByText('初回・過去傾向')).toBeInTheDocument()
  })
})

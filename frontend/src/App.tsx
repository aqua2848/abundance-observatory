import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Activity, Atom, BarChart3, BookOpen, Bot,
  ChevronDown, CircleHelp, Clock3, Command, Cpu, Globe2, Grid2X2,
  HeartPulse, Layers3, Leaf, Menu, Moon, Search, ShieldCheck, Sun, TrendingUp,
  Users, X,
} from 'lucide-react'
import {
  Area, AreaChart, CartesianGrid, ErrorBar, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { axisMeta, dashboardStats, demoTrend, domains, regions, roadmap, type AxisKey, type Region } from './data/demo'
import { geometricAti } from './lib/scoring'

type View = 'overview' | 'domains' | 'roadmap' | 'milestones' | 'hypotheses' | 'radar' | 'reports' | 'method'
type MonthlyReport = { report_id: string; target_month: string; report_type: string; period_status: string; review_status: string; executive_summary: string[]; important_signals: Array<{signal_id: string; temporal_class: string; title: string; notification_level: string; review_status: string}>; progress_by_axis: {technical: Array<{signal_id: string; title: string; temporal_class: string; review_status: string}>; economic: Array<{signal_id: string; title: string; temporal_class: string; review_status: string}>; social: Array<{signal_id: string; title: string; temporal_class: string; review_status: string}>}; hypotheses: Array<{hypothesis_id: string; current_state: string; previous_state: string | null; review_status: string}>; coverage: Array<{domain_id: string; measured_indicator_count: number; manual_indicator_count: number; automated_indicator_count: number; latest_observation_period: string | null}>; data_quality: {missing_or_late_data: string[]; caveats: string[]}; comparison: {available: boolean; reason: string; new_signals?: string[]; continued_signals?: string[]; observation_changes?: unknown[]; hypothesis_state_changes?: unknown[]; coverage_changes?: unknown[]; corrected_or_retracted_signals?: string[]} }
type SignalRelation = 'supporting' | 'contradicting' | 'contextual' | 'undetermined'
type RadarSignal = {
  signal_id: string; indicator_id: string; category: string; hypothesis_links: Array<{ hypothesis_id: string; relation: SignalRelation; rationale: string }>
  domain_id: string; region: string; comparison_period: { from: string | null; to: string | null }
  observed_value: number | null; unit: string | null; baseline_value: number | null; change_amount: number | null; change_percent: number | null
  direction: string; notification_level: 'INFO' | 'WATCH' | 'ALERT' | 'CRITICAL'; evidence_strength: string
  data_freshness: string; comparability: string; rule_id: string; rule_version: string; observation_ids: string[]; event_references: string[]
  detected_at: string; review_status: string; title: string; summary: string; evidence: string[]; uncertainty: string; caveats: string[]
  record_relation: string; supersedes_signal_id: string | null
}
type RadarRuleStatus = { rule_id: string; rule_version: string; indicator_id: string | null; state: string; reason: string; available_observations: number; latest_period: string | null }
type SignalReview = { event_id: string; signal_id: string; event_type: string; decision: string; reviewer: string; reviewed_at: string; notes: string; supersedes_signal_id: string | null }
type RadarBundle = { signals: RadarSignal[]; evaluations: RadarRuleStatus[]; reviews: SignalReview[] }
type Hypothesis = { id: string; name: string; description: string; relevance: string; supporting_observations: string[]; contrary_observations: string[]; needed_indicators: string[]; indicator_links: Array<{ indicator_id: string; evidence_relation: 'direct' | 'indirect' | 'contextual'; reason: string }>; related_milestones: string[]; hypothesis_relations: string; evaluation_conditions: string; current_limits: string }
type HypothesisAssessment = { target_month: string; hypothesis_id: string; state: 'progressing' | 'early_signal' | 'mixed' | 'insufficient_evidence' | 'stagnant' | 'regressing'; evidence_strength: string; data_freshness: string; observation_period: string | null; comparability: string; indicator_coverage: { available: number; required: number; status: string }; rationale: string; supporting_evidence: string[]; contrary_evidence: string[]; unknowns: string[]; used_observation_snapshot_ids: string[]; approved_milestone_ids: string[]; methodology_version: string; evaluated_at: string; review_status: string }
type Scenario = { id: string; name: string; premise: string; related_hypotheses: string[]; supporting_observations: string[]; contrary_observations: string[]; watch_indicators: string[]; conditions: string[]; uncertainty: string; last_reviewed: string }
type Milestone = {
  milestone_id: string; date: string; title: string; summary: string
  direction: 'progress' | 'regression' | 'neutral'; domain_id: string; region: string
  maturity: string; source_type: string; verification_status: string
  editorial_review: { status: 'pending_review' | 'reviewed' | 'rejected'; reviewer: string | null; reviewed_at: string | null; notes: string }
  stage_links: number[]; source_title: string; source_url: string
  record_relation: { type: 'original' | 'correction' | 'retraction'; milestone_id: string | null }
}
type ObservationRecord = {
  observation_id?: string
  indicator_id: string
  region: string
  observation_period: string
  value: number | null
  revision: number
  unit: string
  retrieved_at: string | null
  source_url: string | null
  source_organization: string | null
  source_license: string | null
  source_last_updated: string | null
  is_demo?: boolean
  notes?: string
  published_at?: string | null
  status: 'observed' | 'not_collected' | 'missing' | 'fetch_failed' | 'invalid'
  statistical_release_status?: 'preliminary' | 'final'
}
type IndicatorDefinition = {
  id: string
  source_indicator_id: string
  name_ja: string
  unit: string
  reuse: { license: string; attribution: string }
  score_eligible: boolean
  signal_role: 'leading' | 'outcome' | 'contextual'
  signal_role_reason: string
  domain_id: string
  source_id: string
  source_organization: string
  update_cadence: string
  update_mode: 'automated' | 'manual' | 'not_scheduled'
}
type MetrObservation = { observation_id: string; model_name: string; model_alias: string; model_release_date: string | null; evaluation_date: string | null; benchmark_name: string; benchmark_version: string; success_probability: number; horizon_hours: number; confidence_interval_hours: { low: number; high: number }; evaluation_tasks: string[] | null; execution_environment: string | null; tasks_version: string; scaffolds: string[]; source_url: string; retrieved_at: string; revision: number; status: string }
type ObservationBundle = { observations: ObservationRecord[]; indicators: IndicatorDefinition[]; metr: MetrObservation[]; japanLabor: ObservationRecord[]; extra: ObservationRecord[] }
const domainIcons = [Cpu, Atom, Bot, Activity, Layers3, Users, ShieldCheck, BarChart3, TrendingUp, HeartPulse]

function App() {
  const [view, setView] = useState<View>('overview')
  const [region, setRegion] = useState<Region>('World')
  const [dark, setDark] = useState(true)
  const [mobileNav, setMobileNav] = useState(false)
  const [query, setQuery] = useState('')
  const [selectedDomain, setSelectedDomain] = useState<string | null>(null)
  const [observationBundle, setObservationBundle] = useState<ObservationBundle>({ observations: [], indicators: [], metr: [], japanLabor: [], extra: [] })
  const [milestones, setMilestones] = useState<Milestone[]>([])
  const [hypotheses, setHypotheses] = useState<Hypothesis[]>([])
  const [assessments, setAssessments] = useState<HypothesisAssessment[]>([])
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [radar, setRadar] = useState<RadarBundle>({ signals: [], evaluations: [], reviews: [] })
  const [radarState, setRadarState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [monthlyReport, setMonthlyReport] = useState<MonthlyReport | null>(null)
  const [reportMonths, setReportMonths] = useState<string[]>([])
  const [selectedReportMonth, setSelectedReportMonth] = useState<string>('')
  const [milestoneState, setMilestoneState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [observationState, setObservationState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [metrState, setMetrState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [laborState, setLaborState] = useState<'loading' | 'ready' | 'error'>('loading')
  const drawerCloseRef = useRef<HTMLButtonElement>(null)
  const ati = geometricAti([null, null, null])
  const filteredDomains = useMemo(() => domains.filter((domain) => `${domain.title} ${domain.english}`.toLowerCase().includes(query.toLowerCase())), [query])
  const selected = domains.find((domain) => domain.id === selectedDomain)

  useEffect(() => {
    let active = true
    Promise.all([
      fetch(`${import.meta.env.BASE_URL}data/observations/world_bank.json`),
      fetch(`${import.meta.env.BASE_URL}data/indicators.json`),
    ]).then(async ([observationsResponse, indicatorsResponse]) => {
      if (!observationsResponse.ok || !indicatorsResponse.ok) throw new Error('観測データを読み込めません')
      const [observations, catalog] = await Promise.all([
        observationsResponse.json() as Promise<ObservationRecord[]>,
        indicatorsResponse.json() as Promise<{ indicators: IndicatorDefinition[] }>,
      ])
      if (active) {
        setObservationBundle((previous) => ({ ...previous, observations, indicators: catalog.indicators }))
        setObservationState('ready')
      }
    }).catch(() => {
      if (active) setObservationState('error')
    })
    fetch(`${import.meta.env.BASE_URL}data/observations/metr_time_horizons.json`).then(async (response) => {
      if (!response.ok) throw new Error('METR data unavailable')
      return response.json() as Promise<MetrObservation[]>
    }).then((metr) => { if (active) { setObservationBundle((previous) => ({ ...previous, metr })); setMetrState('ready') } }).catch(() => { if (active) setMetrState('error') })
    fetch(`${import.meta.env.BASE_URL}data/observations/japan_labor.json`).then(async (response) => {
      if (!response.ok) throw new Error('Japan labour data unavailable')
      return response.json() as Promise<ObservationRecord[]>
    }).then((japanLabor) => { if (active) { setObservationBundle((previous) => ({ ...previous, japanLabor })); setLaborState('ready') } }).catch(() => { if (active) setLaborState('error') })
    Promise.all(['energy_costs.json', 'robotics.json', 'japan_cost_of_living.json', 'distribution.json'].map(async (name) => {
      const response = await fetch(`${import.meta.env.BASE_URL}data/observations/${name}`)
      if (!response.ok) throw new Error(`observation unavailable: ${name}`)
      return response.json() as Promise<ObservationRecord[]>
    })).then((sets) => { if (active) setObservationBundle((previous) => ({ ...previous, extra: sets.flat() })) }).catch(() => {
      if (active) setObservationBundle((previous) => ({ ...previous, extra: [] }))
    })
    fetch(`${import.meta.env.BASE_URL}data/milestones/records.json`).then(async (response) => {
      if (!response.ok) throw new Error('マイルストーンを読み込めません')
      return response.json() as Promise<Milestone[]>
    }).then((records) => {
      if (active) { setMilestones(records); setMilestoneState('ready') }
    }).catch(() => { if (active) setMilestoneState('error') })
    fetch(`${import.meta.env.BASE_URL}data/reports/index.json`).then(async (response) => {
      if (!response.ok) throw new Error('monthly report index unavailable')
      return response.json() as Promise<{months: string[]}>
    }).then(async (index) => {
      if (!active) return
      const months = index.months.sort()
      setReportMonths(months)
      const latest = months.at(-1)
      if (!latest) return
      setSelectedReportMonth(latest)
      const response = await fetch(`${import.meta.env.BASE_URL}data/reports/${latest}.json`)
      if (!response.ok) throw new Error('monthly report unavailable')
      const payload = await response.json() as {revisions: MonthlyReport[]}
      if (active) setMonthlyReport(payload.revisions.at(-1) ?? null)
    }).catch(() => { if (active) setMonthlyReport(null) })
    Promise.all([
      fetch(`${import.meta.env.BASE_URL}data/hypotheses.json`),
      fetch(`${import.meta.env.BASE_URL}data/hypothesis_assessments.json`),
      fetch(`${import.meta.env.BASE_URL}data/scenarios.json`),
    ]).then(async ([hypothesisResponse, assessmentResponse, scenarioResponse]) => {
      if (!hypothesisResponse.ok || !assessmentResponse.ok || !scenarioResponse.ok) throw new Error('hypothesis data unavailable')
      const [hypothesisPayload, assessmentPayload, scenarioPayload] = await Promise.all([
        hypothesisResponse.json() as Promise<{ hypotheses: Hypothesis[] }>,
        assessmentResponse.json() as Promise<{ assessments: HypothesisAssessment[] }>,
        scenarioResponse.json() as Promise<{ scenarios: Scenario[] }>,
      ])
      if (active) { setHypotheses(hypothesisPayload.hypotheses); setAssessments(assessmentPayload.assessments); setScenarios(scenarioPayload.scenarios) }
    }).catch(() => { if (active) { setHypotheses([]); setAssessments([]); setScenarios([]) } })
    Promise.all([
      fetch(`${import.meta.env.BASE_URL}data/signals/history.json`),
      fetch(`${import.meta.env.BASE_URL}data/signals/rule-status.json`),
      fetch(`${import.meta.env.BASE_URL}data/signals/reviews.json`),
    ]).then(async ([historyResponse, statusResponse, reviewResponse]) => {
      if (!historyResponse.ok || !statusResponse.ok || !reviewResponse.ok) throw new Error('radar data unavailable')
      const [history, status, review] = await Promise.all([
        historyResponse.json() as Promise<{ signals: RadarSignal[] }>,
        statusResponse.json() as Promise<{ rule_evaluations: RadarRuleStatus[] }>,
        reviewResponse.json() as Promise<{ events: SignalReview[] }>,
      ])
      if (active) { setRadar({ signals: history.signals, evaluations: status.rule_evaluations, reviews: review.events }); setRadarState('ready') }
    }).catch(() => { if (active) { setRadar({ signals: [], evaluations: [], reviews: [] }); setRadarState('error') } })
    return () => { active = false }
  }, [])

  const latestRetrievedAt = observationBundle.observations.reduce<string | null>((latest, item) => {
    if (!item.retrieved_at) return latest
    return !latest || item.retrieved_at > latest ? item.retrieved_at : latest
  }, null)
  const lastUpdatedLabel = latestRetrievedAt ? new Date(latestRetrievedAt).toLocaleDateString('ja-JP') : '未更新'
  const indicatorCount = new Set(observationBundle.observations.map((item) => item.indicator_id)).size

  useEffect(() => {
    if (!selectedDomain) return
    const previousFocus = document.activeElement as HTMLElement | null
    drawerCloseRef.current?.focus()
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setSelectedDomain(null)
      if (event.key !== 'Tab') return
      const drawer = drawerCloseRef.current?.closest('.domain-drawer')
      const focusable = drawer?.querySelectorAll<HTMLElement>('button:not([disabled]), a[href], input, select')
      if (!focusable?.length) return
      const first = focusable[0]
      const last = focusable[focusable.length - 1]
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault()
        first.focus()
      }
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => {
      window.removeEventListener('keydown', closeOnEscape)
      previousFocus?.focus()
    }
  }, [selectedDomain])

  const navigate = (target: View) => { setView(target); setMobileNav(false); window.scrollTo({ top: 0, behavior: 'smooth' }) }

  return (
    <div className={dark ? 'app theme-dark' : 'app theme-light'}>
      <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
        <div className="brand-lockup">
          <div className="brand-mark"><Atom size={21} strokeWidth={1.5} /></div>
          <div><div className="brand-name">ABUNDANCE</div><div className="brand-sub">OBSERVATORY <span>↗</span></div></div>
          <button className="icon-button mobile-close" aria-label="メニューを閉じる" onClick={() => setMobileNav(false)}><X size={18} /></button>
        </div>
        <div className="workspace-label">観測ワークスペース</div>
        <nav className="main-nav" aria-label="メインメニュー">
          <NavButton active={view === 'overview'} onClick={() => navigate('overview')} icon={<Grid2X2 size={17} />}>ダッシュボード</NavButton>
          <NavButton active={view === 'domains'} onClick={() => navigate('domains')} icon={<BarChart3 size={17} />}>観測領域 <span className="nav-count">10</span></NavButton>
          <NavButton active={view === 'roadmap'} onClick={() => navigate('roadmap')} icon={<Layers3 size={17} />}>社会ロードマップ</NavButton>
          <NavButton active={view === 'milestones'} onClick={() => navigate('milestones')} icon={<Clock3 size={17} />}>マイルストーン</NavButton>
          <NavButton active={view === 'hypotheses'} onClick={() => navigate('hypotheses')} icon={<Activity size={17} />}>移行仮説</NavButton>
          <NavButton active={view === 'radar'} onClick={() => navigate('radar')} icon={<Search size={17} />}>Abundance Radar</NavButton>
          <NavButton active={view === 'reports'} onClick={() => navigate('reports')} icon={<BookOpen size={17} />}>月次レポート</NavButton>
          <NavButton active={view === 'method'} onClick={() => navigate('method')} icon={<BookOpen size={17} />}>方法論・データ</NavButton>
        </nav>
        <div className="sidebar-divider" />
        <div className="workspace-label">いまの観測</div>
        <div className="sidebar-status"><span className="status-ring" /><div><strong>{observationState === 'error' ? '観測データ読込失敗' : observationState === 'loading' ? '観測データを読込中' : `${indicatorCount}指標の実測値を収録`}</strong><small>ATI・各軸スコアは算出不可</small></div></div>
        <div className="sidebar-bottom">
          <div className="update-card"><div className="update-card-icon"><Clock3 size={15} /></div><div><span>最終データ取得</span><strong>{lastUpdatedLabel}</strong></div><span className="demo-pill">WDI</span></div>
          <div className="profile-row"><div className="profile-avatar">AO</div><div><strong>観測チーム</strong><small>公開プレビュー</small></div><ChevronDown size={15} className="profile-chevron" /></div>
        </div>
      </aside>

      <main className="main-shell">
        <header className="topbar">
          <button className="icon-button mobile-menu" aria-label="メニューを開く" onClick={() => setMobileNav(true)}><Menu size={20} /></button>
          <div className="breadcrumbs"><span>観測所</span><span className="crumb-slash">/</span><strong>{viewTitle(view)}</strong></div>
          <div className="topbar-actions">
            <label className="region-picker"><Globe2 size={15} /><span className="region-prefix">地域</span><select aria-label="対象地域" value={region} onChange={(event) => setRegion(event.target.value as Region)}>{regions.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}</select><ChevronDown size={13} className="select-chevron" /></label>
            <span className="topbar-separator" />
            <button className="icon-button theme-toggle" aria-label={dark ? 'ライトモードに切り替え' : 'ダークモードに切り替え'} onClick={() => setDark(!dark)}>{dark ? <Sun size={17} /> : <Moon size={17} />}</button>
            <div className="avatar-small" aria-hidden="true">AO</div>
          </div>
        </header>

        <div className="page-content">
          {view === 'overview' && <Overview region={region} ati={ati} bundle={observationBundle} dataState={observationState} metrState={metrState} laborState={laborState} lastUpdatedLabel={lastUpdatedLabel} radar={radar} radarState={radarState} report={monthlyReport} onNavigate={navigate} onSelectDomain={setSelectedDomain} />}
          {view === 'domains' && <DomainsPage items={filteredDomains} query={query} setQuery={setQuery} onSelect={setSelectedDomain} />}
          {view === 'roadmap' && <RoadmapPage region={region} />}
          {view === 'milestones' && <MilestonesPage region={region} records={milestones} state={milestoneState} />}
          {view === 'hypotheses' && <HypothesesPage hypotheses={hypotheses} assessments={assessments} scenarios={scenarios} bundle={observationBundle} />}
          {view === 'radar' && <RadarPage radar={radar} state={radarState} />}
          {view === 'reports' && <MonthlyReportPage report={monthlyReport} months={reportMonths} selectedMonth={selectedReportMonth} onSelectMonth={async (month) => {
            setSelectedReportMonth(month)
            try {
              const response = await fetch(`${import.meta.env.BASE_URL}data/reports/${month}.json`)
              if (!response.ok) throw new Error('report unavailable')
              const payload = await response.json() as {revisions: MonthlyReport[]}
              setMonthlyReport(payload.revisions.at(-1) ?? null)
            } catch { setMonthlyReport(null) }
          }} onNavigate={navigate} />}
          {view === 'method' && <MethodPage />}
          <footer className="page-footer"><span>ABUNDANCE OBSERVATORY <span className="footer-dot">·</span> 方法論 v0.2</span><span>データの正確さは、結論の確かさに先立つ。</span></footer>
        </div>
      </main>

      {selected && <DomainDrawer domain={selected} onClose={() => setSelectedDomain(null)} closeRef={drawerCloseRef} />}
    </div>
  )
}

function viewTitle(view: View) { return ({ overview: 'ダッシュボード', domains: '観測領域', roadmap: '社会ロードマップ', milestones: 'マイルストーン', hypotheses: '移行仮説', radar: 'Abundance Radar', reports: '月次観測レポート', method: '方法論・データ' })[view] }

function NavButton({ active, onClick, icon, children }: { active: boolean; onClick: () => void; icon: React.ReactNode; children: React.ReactNode }) {
  return <button className={`nav-button ${active ? 'nav-active' : ''}`} onClick={onClick}>{icon}<span>{children}</span>{active && <span className="nav-active-bar" />}</button>
}

function Overview({ region, ati, bundle, dataState, metrState, laborState, lastUpdatedLabel, radar, radarState, report, onNavigate, onSelectDomain }: { region: Region; ati: number | null; bundle: ObservationBundle; dataState: 'loading' | 'ready' | 'error'; metrState: 'loading' | 'ready' | 'error'; laborState: 'loading' | 'ready' | 'error'; lastUpdatedLabel: string; radar: RadarBundle; radarState: 'loading' | 'ready' | 'error'; report: MonthlyReport | null; onNavigate: (view: View) => void; onSelectDomain: (id: string) => void }) {
  const regionLabel = regions.find((item) => item.id === region)?.label
  const indicatorCount = new Set(bundle.observations.map((item) => item.indicator_id)).size
  const stats = dashboardStats.map((stat, index) => index === 0
    ? { ...stat, value: dataState === 'ready' ? String(indicatorCount) : '—', unit: dataState === 'ready' ? '件' : '', note: dataState === 'error' ? '読込失敗' : dataState === 'loading' ? '読み込み中' : 'WDI / スコア対象外' }
    : stat)
  return <>
    <section className="hero-head">
      <div className="hero-copy"><div className="eyebrow"><span className="eyebrow-line" /> ABUNDANCE TRANSITION INDEX <span className="version-tag">MVP / 0.2</span></div><h1>充足社会への移行を、<br /><span>観測する。</span></h1><p>技術の進歩が、暮らしの充足へ届いているか。<br className="desktop-break" />希望ではなく、データと根拠から継続的に見つめます。</p><div className="hero-meta"><span><Globe2 size={14} /> {regionLabel}の観測</span><i /> <span><Clock3 size={14} /> 最終取得: {lastUpdatedLabel}</span></div></div>
      <div className="hero-graphic" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" /><div className="orbit-core"><span>AO</span></div><div className="orbit-point point-one" /><div className="orbit-point point-two" /><div className="orbit-point point-three" /><span className="graphic-label label-a">T / 技術</span><span className="graphic-label label-b">E / 経済</span><span className="graphic-label label-c">S / 社会</span></div>
    </section>

    {report && <section className="report-preview"><div><span className="section-kicker">MONTHLY REPORT · {report.target_month}</span><h2>今月の観測をまとめて確認。</h2><p>{report.executive_summary[0]}</p></div><button className="outline-button" onClick={() => onNavigate('reports')}>レポートを開く</button></section>}
    <RadarPreview radar={radar} state={radarState} onOpen={() => onNavigate('radar')} />

    <section className="index-panel">
      <div className="index-panel-top"><div className="section-kicker"><span className="pulse-dot" /> CURRENT OBSERVATION <span className="demo-pill">SCORE NOT CONFIGURED</span></div><div className="snapshot-date">指数は未算出 <span>·</span> 実測値は下記に表示</div></div>
      <div className="index-main-row"><div className="index-value-block"><div className="index-number">{ati === null ? '—' : ati.toFixed(1)}<small>/ 100</small></div><div className="index-label">充足社会移行指数 <span>ATI</span></div><div className="unavailable-note"><CircleHelp size={14} /> 正規化可能な実測指標が揃うまで算出しません</div></div><div className="index-chart-block"><div className="chart-heading"><div><strong>移行の観測推移</strong><span>指数の時系列</span></div><div className="chart-legend"><i /> DEMO / 概念表示</div></div><div className="chart-demo-wrap"><div className="chart-demo-watermark">DEMO</div><ResponsiveContainer width="100%" height="100%"><AreaChart data={demoTrend} margin={{ top: 10, right: 0, left: -24, bottom: 0 }}><defs><linearGradient id="demoFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#b2e5a3" stopOpacity={0.2} /><stop offset="100%" stopColor="#b2e5a3" stopOpacity={0} /></linearGradient></defs><CartesianGrid vertical={false} stroke="var(--chart-grid)" strokeDasharray="3 5" /><XAxis dataKey="period" tickLine={false} axisLine={false} tick={{ fill: 'var(--muted-2)', fontSize: 10 }} dy={9} /><YAxis domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} tickLine={false} axisLine={false} tick={{ fill: 'var(--muted-2)', fontSize: 10 }} /><Tooltip content={<DemoTooltip />} /><Area type="monotone" dataKey="signal" stroke="#acd99d" strokeWidth={2} fill="url(#demoFill)" activeDot={{ r: 4, fill: '#acd99d', stroke: 'var(--surface)' }} /></AreaChart></ResponsiveContainer></div></div></div>
      <div className="axis-row">{(Object.keys(axisMeta) as AxisKey[]).map((key) => <div className={`axis-card axis-${axisMeta[key].color}`} key={key}><div className="axis-card-head"><span className="axis-icon"><AxisIcon axis={key} /></span><span className="axis-code">{axisMeta[key].short}</span></div><div className="axis-title">{axisMeta[key].title}</div><div className="axis-score">算出不可</div><div className="axis-foot"><span className="tiny-dash" /> 採点可能な指標なし</div></div>)}</div>
      <div className="index-foot"><span><CircleHelp size={14} /> ATIは移行の完了率ではありません。詳細な算出方法と制約を公開しています。</span><button className="text-link" onClick={() => onNavigate('method')}>方法論を見る</button></div>
    </section>

    <DomainCoverage bundle={bundle} />
    <CollectorOperations indicators={bundle.indicators} />
    <ObservedIndicators region={region} bundle={bundle} dataState={dataState} />
    <ExtendedObservedIndicators records={bundle.extra} indicators={bundle.indicators} />
    <AdvancedObservedIndicators metr={bundle.metr} japanLabor={bundle.japanLabor} metrState={metrState} laborState={laborState} />

    <section className="stat-strip">{stats.map((stat, i) => <div className="stat-item" key={stat.label}><div className="stat-index">0{i + 1}</div><div><div className="stat-label">{stat.label}</div><div className="stat-value">{stat.value}<small>{stat.unit}</small></div><div className="stat-note"><span className="stat-state-dot" />{stat.note}</div></div></div>)}</section>

    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">OBSERVATION AREAS <span className="heading-count">10</span></div><h2>10の領域から見る、<br className="mobile-only" />暮らしの変化。</h2><p>技術的な実現と、経済的な利用可能性。社会全体への還元を分けて観測します。</p></div><button className="outline-button" onClick={() => onNavigate('domains')}>領域一覧</button></div>
      <div className="domain-grid">{domains.map((domain, index) => { const Icon = domainIcons[index]; return <button className="domain-card" key={domain.id} onClick={() => onSelectDomain(domain.id)}><div className="domain-card-top"><div className={`domain-icon icon-${axisMeta[domain.axis].color}`}><Icon size={17} strokeWidth={1.6} /></div><span className="domain-index">{domain.number}</span></div><div className="domain-title-row"><h3>{domain.title}</h3><span className={`axis-mini mini-${axisMeta[domain.axis].color}`} title={axisMeta[domain.axis].title}>{axisMeta[domain.axis].short}</span></div><p>{domain.description}</p><div className="domain-card-foot"><span className="not-collected"><i /> 評価未設定</span><span className="card-open">詳細</span></div></button> })}</div>
    </section>

    <section className="lower-grid"><div className="roadmap-preview"><div className="section-kicker">TRANSITION ROADMAP</div><div className="lower-title-row"><div><h2>移行の道筋</h2><p>段階は順番に進むとは限りません。</p></div><button className="icon-button" aria-label="ロードマップを開く" onClick={() => onNavigate('roadmap')}><Layers3 size={16} /></button></div><div className="roadmap-line">{roadmap.map((step, index) => <div className="roadmap-node" key={step.stage}><div className="node-circle">{step.stage}</div><div className="node-copy"><strong>{step.title}</strong><span>判定不能</span></div>{index < roadmap.length - 1 && <div className="node-connector" />}</div>)}</div><button className="text-link roadmap-link" onClick={() => onNavigate('roadmap')}>到達条件と根拠</button></div>
      <div className="friction-panel"><div className="section-kicker">OPEN QUESTIONS <span className="friction-count">03</span></div><h2>未検証の問い。</h2><p className="friction-intro">以下は観測設計上の論点です。地域差や変化の判定はまだ行っていません。</p><div className="friction-list"><div><span className="friction-number">01</span><span>自動化の利益が誰に届くか</span><span className="friction-unranked">未評価</span></div><div><span className="friction-number">02</span><span>基本サービスへのアクセス</span><span className="friction-unranked">未評価</span></div><div><span className="friction-number">03</span><span>エネルギー供給の制約</span><span className="friction-unranked">未評価</span></div></div><div className="friction-note">出典付きデータの収集後に検証します。</div></div></section>
    <section className="milestone-empty"><div className="milestone-icon"><Clock3 size={17} /></div><div className="milestone-copy"><div className="section-kicker">RECENT MILESTONES</div><strong>レビュー済みの出来事はまだありません。</strong><span>重要な進展や後退を出典とともに確認した後、ここに記録します。</span></div><span className="milestone-count">0 RECORDS</span></section>
    <section className="bottom-banner"><div className="banner-icon"><Leaf size={20} /></div><div><strong>希望を数値に変えるのではなく、変化をそのまま記録する。</strong><span>進展、停滞、後退。どの結果も同じ透明性で扱います。</span></div><span className="banner-mark">AO / FIELD NOTE 001</span></section>
  </>
}

const signalCategoryLabel: Record<string, string> = {
  capability: '能力', cost: 'コスト', adoption: '普及・導入', productivity: '生産性', labour: '労働',
  distribution: '分配', living_standard: '生活水準', institution: '制度', scientific_breakthrough: '科学的進展', data_quality: 'データ品質',
}
const signalLevelLabel: Record<string, string> = { INFO: '通常更新', WATCH: '注目', ALERT: '重要', CRITICAL: '重大' }
const signalDirectionLabel: Record<string, string> = { increase: '上昇', decrease: '低下', unchanged: '変化なし', revision: '訂正・改定', failure: '取得失敗', overdue: '期限超過', unknown: '不明' }
const reviewLabel: Record<string, string> = { pending_review: '未レビュー', reviewed: 'レビュー済み', dismissed: '対象外', corrected: '訂正あり', retracted: '撤回' }
const relationLabel: Record<SignalRelation, string> = { supporting: '支持方向', contradicting: '反証方向', contextual: '背景情報', undetermined: '判断不能' }

function latestSignalReview(signal: RadarSignal, reviews: SignalReview[]) {
  return reviews.filter((event) => event.signal_id === signal.signal_id).sort((a, b) => b.reviewed_at.localeCompare(a.reviewed_at))[0]
}

function RadarPreview({ radar, state, onOpen }: { radar: RadarBundle; state: 'loading' | 'ready' | 'error'; onOpen: () => void }) {
  const latest = radar.signals.filter((signal) => signal.notification_level !== 'INFO').sort((a, b) => b.detected_at.localeCompare(a.detected_at)).slice(0, 3)
  const watchCount = radar.signals.filter((signal) => signal.notification_level === 'WATCH').length
  const reviewCount = radar.signals.filter((signal) => (latestSignalReview(signal, radar.reviews)?.decision ?? signal.review_status) === 'pending_review').length
  return <section className="radar-preview" aria-labelledby="radar-preview-title">
    <div className="radar-preview-head"><div><div className="section-kicker">ABUNDANCE RADAR / OBSERVATION SIGNALS</div><h2 id="radar-preview-title">個別の変化を、仮説評価と分けて追跡。</h2><p>検知シグナルは観測範囲に限られ、H1〜H7全体の評価を自動変更しません。</p></div><button className="outline-button" onClick={onOpen}>Radarを開く</button></div>
    {state === 'error' ? <p className="radar-empty" role="alert">シグナル履歴を読み込めません。重要な変化がないという意味ではありません。</p> : state === 'loading' ? <p className="radar-empty" role="status">シグナル履歴を読み込み中です。</p> : <>
      <div className="radar-preview-stats"><span><strong>{watchCount}</strong> WATCH</span><span><strong>{reviewCount}</strong> 未レビュー</span><span>レベルは重大性、方向は変化の種類を示します</span></div>
      {latest.length ? <div className="radar-preview-list">{latest.map((signal) => <article key={signal.signal_id}><span className={`signal-level level-${signal.notification_level.toLowerCase()}`}>{signalLevelLabel[signal.notification_level]}</span><div><strong>{signal.title}</strong><small>{signal.summary}</small></div><span className="signal-period">{signal.comparison_period.to ?? '期間不明'}</span></article>)}</div> : <p className="radar-empty">現在、WATCH以上の記録はありません。これは重要な変化が起きていないことを意味しません。</p>}
    </>}
  </section>
}

function RadarPage({ radar, state }: { radar: RadarBundle; state: 'loading' | 'ready' | 'error' }) {
  const [period, setPeriod] = useState('')
  const [domain, setDomain] = useState('')
  const [hypothesis, setHypothesis] = useState('')
  const [level, setLevel] = useState('')
  const [direction, setDirection] = useState('')
  const [review, setReview] = useState('')
  const effectiveReview = (signal: RadarSignal) => latestSignalReview(signal, radar.reviews)?.decision ?? signal.review_status
  const filtered = radar.signals.filter((signal) => {
    const matchedPeriod = !period || Boolean(signal.comparison_period.to?.startsWith(period))
    const matchedDomain = !domain || signal.domain_id === domain
    const matchedHypothesis = !hypothesis || signal.hypothesis_links.some((link) => link.hypothesis_id === hypothesis)
    return matchedPeriod && matchedDomain && matchedHypothesis && (!level || signal.notification_level === level) && (!direction || signal.direction === direction) && (!review || effectiveReview(signal) === review)
  }).sort((a, b) => b.detected_at.localeCompare(a.detected_at))
  const important = radar.signals.filter((signal) => signal.notification_level !== 'INFO')
  const currentMonth = new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Tokyo' }).slice(0, 7)
  const monthNew = radar.signals.filter((signal) => signal.detected_at.startsWith(currentMonth)).length
  const supporting = radar.signals.reduce((n, signal) => n + signal.hypothesis_links.filter((link) => link.relation === 'supporting').length, 0)
  const contradicting = radar.signals.reduce((n, signal) => n + signal.hypothesis_links.filter((link) => link.relation === 'contradicting').length, 0)
  const undetermined = radar.signals.reduce((n, signal) => n + signal.hypothesis_links.filter((link) => link.relation === 'undetermined').length, 0)
  const quality = radar.signals.filter((signal) => signal.category === 'data_quality').length
  const coverage = radar.evaluations.filter((item) => item.state !== 'evaluated')
  const domainsById = Object.fromEntries(domains.map((item) => [item.id, item.title]))
  return <>
    <PageIntro kicker="ABUNDANCE RADAR / SIGNALS" title={<>観測された変化を、<br />根拠と限界とともに見る。</>} description="個別指標の変化、品質上の通知、仮説との関係を分けて表示します。シグナルは仮説全体の評価を置き換えません。" />
    <div className="radar-boundary"><ShieldCheck size={17} /><div><strong>シグナルと仮説評価は別レイヤーです。</strong><span>WATCHは確認の優先度で、充足社会への進展を意味しません。自動生成記録は未レビューです。</span></div><a href={`${import.meta.env.BASE_URL}docs/methodology.html#phase-6-abundance-radar`}>検知方法</a></div>
    <div className="radar-summary-grid">
      <article><span>今月の新規シグナル</span><strong>{state === 'ready' ? monthNew : '—'}</strong><small>検知日にもとづく記録数</small></article>
      <article><span>重要度 WATCH以上</span><strong>{state === 'ready' ? important.length : '—'}</strong><small>INFO / WATCH / ALERT / CRITICALは重大性の順序です</small></article>
      <article><span>仮説支持方向</span><strong>{supporting}</strong><small>指標固有の関連で、仮説全体の判定ではありません</small></article>
      <article><span>仮説反証方向</span><strong>{contradicting}</strong><small>異なる仮説との関係は個別に表示します</small></article>
      <article><span>判断不能</span><strong>{undetermined}</strong><small>背景情報は別に記録します</small></article>
      <article><span>データ品質通知</span><strong>{quality}</strong><small>社会変化の方向を示しません</small></article>
    </div>
    <section className="section-block radar-filters" aria-label="シグナル絞り込み"><div className="section-heading"><div><div className="section-kicker">FILTERS</div><h2>シグナルを絞り込む。</h2></div><span className="toolbar-count">{filtered.length} / {radar.signals.length}件</span></div>
      <div className="radar-filter-grid">
        <label>期間<input aria-label="シグナル期間" type="month" value={period} onChange={(e) => setPeriod(e.target.value)} /></label>
        <label>観測領域<select aria-label="シグナル観測領域" value={domain} onChange={(e) => setDomain(e.target.value)}><option value="">すべて</option>{domains.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}<option value="data_quality">データ品質</option></select></label>
        <label>関連仮説<select aria-label="関連仮説" value={hypothesis} onChange={(e) => setHypothesis(e.target.value)}><option value="">すべて</option>{['H1','H2','H3','H4','H5','H6','H7'].map((item) => <option key={item}>{item}</option>)}</select></label>
        <label>通知レベル<select aria-label="通知レベル" value={level} onChange={(e) => setLevel(e.target.value)}><option value="">すべて</option>{['INFO','WATCH','ALERT','CRITICAL'].map((item) => <option key={item}>{item}</option>)}</select></label>
        <label>変化方向<select aria-label="変化方向" value={direction} onChange={(e) => setDirection(e.target.value)}><option value="">すべて</option>{Object.entries(signalDirectionLabel).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
        <label>レビュー状態<select aria-label="シグナルレビュー状態" value={review} onChange={(e) => setReview(e.target.value)}><option value="">すべて</option>{Object.entries(reviewLabel).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
      </div>
    </section>
    <section className="section-block radar-results" aria-labelledby="radar-results-title"><div className="section-heading"><div><div className="section-kicker">OBSERVED SIGNALS</div><h2 id="radar-results-title">記録された観測シグナル。</h2><p>検知対象外、期間不足、比較不能な系列は下のカバレッジ欄に示します。</p></div></div>
      {state === 'error' ? <p className="radar-empty" role="alert">シグナル履歴を読み込めません。</p> : state === 'loading' ? <p className="radar-empty" role="status">読み込み中です。</p> : filtered.length ? <div className="radar-signal-list">{filtered.map((signal) => {
        const reviewStatus = effectiveReview(signal)
        return <article className="radar-signal-card" key={signal.signal_id}>
          <header><div><span className={`signal-level level-${signal.notification_level.toLowerCase()}`}>{signalLevelLabel[signal.notification_level]}</span><span className="signal-category">{signalCategoryLabel[signal.category] ?? signal.category}</span><span className="signal-direction">{signalDirectionLabel[signal.direction] ?? signal.direction}</span><h3>{signal.title}</h3></div><span className={`review-state review-${reviewStatus}`}>{reviewLabel[reviewStatus] ?? reviewStatus}</span></header>
          <p className="radar-signal-summary">{signal.summary}</p>
          <div className="radar-signal-meta"><span>領域: {domainsById[signal.domain_id] ?? '観測システム'}</span><span>地域: {signal.region}</span><span>期間: {signal.comparison_period.from ?? '—'} → {signal.comparison_period.to ?? '—'}</span><span>方向: {signalDirectionLabel[signal.direction] ?? signal.direction}</span><span>鮮度: {signal.data_freshness}</span><span>比較可能性: {signal.comparability}</span><span>証拠強度: {signal.evidence_strength}</span><span>検知 {new Date(signal.detected_at).toLocaleString('ja-JP')}</span></div>
          {(signal.observed_value !== null || signal.baseline_value !== null) && <div className="radar-values"><span>基準値 <strong>{signal.baseline_value === null ? '—' : `${signal.baseline_value}${signal.unit ? ` ${signal.unit}` : ''}`}</strong></span><span>観測値 <strong>{signal.observed_value === null ? '—' : `${signal.observed_value}${signal.unit ? ` ${signal.unit}` : ''}`}</strong></span><span>変化量 <strong>{signal.change_amount === null ? '—' : `${signal.change_amount.toPrecision(4)}${signal.unit ? ` ${signal.unit}` : ''}`}</strong></span><span>変化率 <strong>{signal.change_percent === null ? '—' : `${signal.change_percent >= 0 ? '+' : ''}${signal.change_percent.toFixed(2)}%`}</strong></span></div>}
          {signal.hypothesis_links.length > 0 && <div className="radar-hypothesis-links"><strong>仮説との関連（この指標に限る）</strong>{signal.hypothesis_links.map((link) => <span key={link.hypothesis_id}><b>{link.hypothesis_id}</b> {relationLabel[link.relation]} — {link.rationale}</span>)}</div>}
          <details><summary>根拠・不確実性・参照ID</summary><ul>{signal.evidence.map((item, i) => <li key={`${signal.signal_id}-e${i}`}>{item}</li>)}</ul><p><strong>不確実性:</strong> {signal.uncertainty}</p><ul>{signal.caveats.map((item, i) => <li key={`${signal.signal_id}-c${i}`}>{item}</li>)}</ul><small>rule {signal.rule_id} v{signal.rule_version} · observation IDs: {signal.observation_ids.join(', ') || 'なし'} · event refs: {signal.event_references.join(', ') || 'なし'}</small></details>
          {signal.supersedes_signal_id && <small>関連する以前のsignal: {signal.supersedes_signal_id}</small>}
        </article>
      })}</div> : <p className="radar-empty">条件に合う記録はありません。重要な変化が起きていないことを意味するものではありません。</p>}
    </section>
    <section className="section-block radar-coverage" aria-labelledby="radar-coverage-title"><div className="section-heading"><div><div className="section-kicker">RULE COVERAGE / KNOWN GAPS</div><h2 id="radar-coverage-title">検知対象と、まだ検知できない項目。</h2><p>観測不足や比較不能は「変化なし」ではありません。</p></div></div><div className="radar-coverage-list">{coverage.length ? coverage.map((item, index) => <article key={`${item.rule_id}-${item.indicator_id}-${index}`}><strong>{item.indicator_id ?? item.rule_id}</strong><span>{item.state === 'insufficient_data' ? '観測不足' : '比較不能'}</span><small>{item.reason}</small><small>観測数 {item.available_observations} · 最新期間 {item.latest_period ?? 'なし'}</small></article>) : <p>現在のルールにカバレッジ不足は記録されていません。検知対象外が残っている可能性はあります。</p>}</div></section>
    <p className="radar-footer-note">検知ルールとしきい値は実験的です。ALERT・CRITICALの判定は無効で、外部通知は送信していません。</p>
  </>
}

function CollectorOperations({ indicators }: { indicators: IndicatorDefinition[] }) {
  const [manual, setManual] = useState<Array<{ indicator_id: string; last_checked: string; next_check_due: string; review_cadence: string; status: string; source_url: string }>>([])
  const [registryState, setRegistryState] = useState<'loading' | 'ready' | 'error'>('loading')
  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/manual_update_registry.json`)
      .then(async (response) => {
        if (!response.ok) throw new Error('manual update registry unavailable')
        return response.json() as Promise<{ indicators: typeof manual }>
      })
      .then((payload) => { setManual(payload.indicators); setRegistryState('ready') })
      .catch(() => setRegistryState('error'))
  }, [])
  const today = new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Tokyo' })
  const overdue = manual.filter((item) => item.next_check_due < today)
  const automated = indicators.filter((item) => item.update_mode === 'automated').length
  const queued = manual.filter((item) => item.status === 'manual_pending_automation').length
  const nextDue = manual.map((item) => item.next_check_due).filter((date) => date >= today).sort()[0]
  return <section className="section-block operations-section" aria-labelledby="operations-title">
    <div className="section-heading"><div><div className="section-kicker">OBSERVATORY OPERATIONS</div><h2 id="operations-title">観測システムの運用状況。</h2><p>取得予定と実行履歴を分けて表示します。予定日は更新成功を意味しません。</p></div></div>
    <div className="operations-grid">
      <article><span>自動取得設定</span><strong>{automated}指標</strong><small>公表頻度に応じた定期実行を設定済み</small></article>
      <article><span>手動確認対象</span><strong>{registryState === 'ready' ? manual.length : '—'}指標</strong><small>{queued}系列は自動化候補</small></article>
      <article><span>確認期限超過</span><strong className={overdue.length ? 'operations-overdue' : ''}>{registryState === 'ready' ? overdue.length : '—'}指標</strong><small>{overdue.slice(0, 3).map((row) => row.indicator_id).join('、') || '期限超過なし'}</small></article>
      <article><span>次の確認予定</span><strong>{nextDue ?? '未設定'}</strong><small>運用記録の次回期限</small></article>
      <article><span>定期実行スケジュール</span><strong>月次 / 週次</strong><small>WDI: 毎月1日16:20 JST · METR/CPI/MHLW: 18:00 · digest: 月曜17:30</small></article>
      <article><span>collector実行履歴</span><strong>未連携</strong><small>成功・失敗時刻はActions履歴で確認</small></article>
      <article><span>候補レビュー</span><strong>未連携</strong><small>digest artifactの未処理件数は公開サイトへ連携していません</small></article>
    </div>
  </section>
}

function DomainCoverage({ bundle }: { bundle: ObservationBundle }) {
  const allRecords = [...bundle.observations, ...bundle.japanLabor, ...bundle.extra]
  const domainFor = (domainId: string) => domainId === 'employment' ? 'work' : domainId
  const roleName = (role: IndicatorDefinition['signal_role']) => role === 'leading' ? '先行' : role === 'outcome' ? '結果' : '背景'
  return <section className="section-block coverage-section" aria-labelledby="coverage-title">
    <div className="section-heading"><div><div className="section-kicker">OBSERVATION COVERAGE / DATA STATUS</div><h2 id="coverage-title">観測領域ごとのデータ充実状況。</h2><p>データ量・取得状況は、充足社会への進展度を示しません。未観測値を0として扱いません。</p></div></div>
    <div className="coverage-grid">{domains.map((domain) => {
      const definitions = bundle.indicators.filter((indicator) => domainFor(indicator.domain_id) === domain.id)
      const records = allRecords.filter((record) => definitions.some((indicator) => indicator.id === record.indicator_id))
      const measured = new Set(records.filter((record) => record.status === 'observed' && record.value !== null && !record.is_demo).map((record) => record.indicator_id)).size
      const automated = definitions.filter((indicator) => indicator.update_mode === 'automated').length
      const manual = definitions.filter((indicator) => indicator.update_mode === 'manual').length
      const latestPeriod = records.filter((record) => record.status === 'observed').map((record) => record.observation_period).sort().at(-1)
      const lastRetrieved = records.map((record) => record.retrieved_at).filter((value): value is string => Boolean(value)).sort().at(-1)
      const failed = records.some((record) => record.status === 'fetch_failed' || record.status === 'invalid')
      const hasLeading = definitions.some((indicator) => indicator.signal_role === 'leading')
      const hasOutcome = definitions.some((indicator) => indicator.signal_role === 'outcome')
      const unobserved = definitions.filter((indicator) => !records.some((record) => record.indicator_id === indicator.id && record.status === 'observed')).slice(0, 2)
      return <article className="coverage-card" key={domain.id}>
        <div className="coverage-card-head"><strong>{domain.title}</strong><span>{measured} 実測系列</span></div>
        <div className="coverage-card-meta"><span>自動設定 {automated}</span><span>手動更新 {manual}</span></div>
        <div className="coverage-card-meta"><span>最新期間 {latestPeriod ?? '未観測'}</span><span>取得 {lastRetrieved ? new Date(lastRetrieved).toLocaleDateString('ja-JP') : '記録なし'}</span></div>
        <div className="coverage-card-meta"><span className={failed ? 'coverage-failed' : ''}>{failed ? '更新失敗記録あり' : '失敗記録なし'}</span><span>先行 {hasLeading ? 'あり' : 'なし'} / 結果 {hasOutcome ? 'あり' : 'なし'}</span></div>
        <div className="coverage-tags">{definitions.filter((indicator) => allRecords.some((record) => record.indicator_id === indicator.id && record.status === 'observed')).slice(0, 3).map((indicator) => <span key={indicator.id}>{roleName(indicator.signal_role)}: {indicator.name_ja}</span>)}</div>
        {unobserved.length > 0 && <small>主要未観測: {unobserved.map((indicator) => indicator.name_ja).join('、')}{definitions.length > unobserved.length ? ' ほか' : ''}</small>}
      </article>
    })}</div>
  </section>
}

function ExtendedObservedIndicators({ records, indicators }: { records: ObservationRecord[]; indicators: IndicatorDefinition[] }) {
  const names: Record<string, string> = {
    solar_pv_lcoe: '太陽光 LCOE', onshore_wind_lcoe: '陸上風力 LCOE', offshore_wind_lcoe: '洋上風力 LCOE', battery_storage_cost: '蓄電池ストレージ費用',
    industrial_robot_production: '産業用ロボット国内生産', cpi_food: '食料 CPI', cpi_housing: '住居 CPI', cpi_utilities: '光熱・水道 CPI', cpi_health: '保健医療 CPI', cpi_transport_communications: '交通・通信 CPI', gini_index: 'ジニ係数',
  }
  const definitions = new Map(indicators.map((indicator) => [indicator.id, indicator]))
  const latest = new Map<string, ObservationRecord>()
  for (const record of records) {
    const previous = latest.get(record.indicator_id)
    if (!previous || record.observation_period > previous.observation_period || (record.observation_period === previous.observation_period && record.revision > previous.revision)) latest.set(record.indicator_id, record)
  }
  return <section className="observed-section extended-observations" aria-labelledby="extended-observations-title">
    <div className="section-heading"><div><div className="section-kicker">ENERGY · ROBOTICS · LIVING COST · DISTRIBUTION</div><h2 id="extended-observations-title">追加した実測系列。</h2><p>発電原価と家計料金、ロボット生産と設置、物価指数と支出額は異なる指標です。</p></div></div>
    <div className="observed-grid">{[...latest.values()].map((record) => {
      const indicator = definitions.get(record.indicator_id)
      const role = indicator?.signal_role ?? 'contextual'
      const roleLabel = role === 'leading' ? '先行指標' : role === 'outcome' ? '結果指標' : '背景・補助指標'
      const source = record.source_url ?? '#'
      return <article className="observed-card" key={record.indicator_id}>
        <div className="observed-card-title"><h3>{names[record.indicator_id] ?? indicator?.name_ja ?? record.indicator_id}<span className={`signal-tag ${role}`}>{roleLabel}</span></h3><span>{record.status === 'observed' ? '実測値' : '未観測'}</span></div>
        <div className="observed-value">{record.value === null ? '—' : new Intl.NumberFormat('ja-JP', { maximumFractionDigits: 3 }).format(record.value)}<small>{record.unit}</small></div>
        <div className="observed-period">{record.region} · {record.observation_period} · 公表 {record.published_at ?? '—'} · 取得 {record.retrieved_at?.slice(0, 10) ?? '—'}</div>
        <details className="observed-source"><summary>定義・利用条件</summary><p>{record.notes}</p><p>{record.source_license}</p><a href={source} target="_blank" rel="noreferrer">{record.source_organization ?? '情報源'}を確認 ↗</a></details>
      </article>
    })}</div>
  </section>
}

function ObservedIndicators({ region, bundle, dataState }: { region: Region; bundle: ObservationBundle; dataState: 'loading' | 'ready' | 'error' }) {
  const apiRegion = region === 'World' ? 'WLD' : region
  return <section className="observed-section" aria-labelledby="observed-title">
    <div className="section-heading"><div><div className="section-kicker">WORLD DEVELOPMENT INDICATORS <span className="heading-count">OBSERVED</span></div><h2 id="observed-title">出典付きの実測値。</h2><p>地域の基本サービスと健康状態を記録します。指数・軸スコアには使っていません。</p></div></div>
    {dataState === 'loading' && <p className="observed-empty" role="status">観測データを読み込み中です。</p>}
    {dataState === 'error' && <p className="observed-empty" role="alert">観測データを読み込めません。再読み込みしてください。</p>}
    {dataState === 'ready' && <div className="observed-grid">{bundle.indicators.filter((item) => item.source_id === 'world_bank_wdi' && bundle.observations.some((record) => record.indicator_id === item.id)).map((indicator) => {
      const record = bundle.observations
        .filter((item) => item.indicator_id === indicator.id && item.region === apiRegion && item.status === 'observed' && item.value !== null)
        .sort((a, b) => b.observation_period.localeCompare(a.observation_period) || b.revision - a.revision)[0]
      const sourcePage = `https://data.worldbank.org/indicator/${indicator.source_indicator_id}`
      return <article className="observed-card" key={indicator.id}>
        <div className="observed-card-title"><h3>{indicator.name_ja} <span className={`signal-tag ${indicator.signal_role}`}>{indicator.signal_role === 'leading' ? '先行指標' : indicator.signal_role === 'outcome' ? '結果指標' : '背景・補助指標'}</span></h3><span>{indicator.source_indicator_id}</span></div>
        {record ? <>
          <div className="observed-value">{record.value === null ? '—' : new Intl.NumberFormat('ja-JP', { maximumFractionDigits: 2 }).format(record.value)}<small>{record.unit}</small></div>
          <div className="observed-period">対象年 {record.observation_period} <span>·</span> WDI更新 {record.source_last_updated ?? '—'}</div>
          <details className="observed-source"><summary>出典・利用条件</summary><p>{record.source_organization}</p><p>{indicator.reuse.attribution}</p><p>{indicator.reuse.license}</p><a href={sourcePage} target="_blank" rel="noreferrer">World Bankの系列ページを開く</a></details>
        </> : <div className="observed-no-value">{region === 'EU' || region === 'CN' ? 'この地域の系列は未収録です' : 'この地域の値は未収録です'}</div>}
      </article>
    })}</div>}
    <p className="observed-footnote">表示値はWorld Bank WDI APIから取得した報告値です。World Bankによる推奨を示すものではありません。利用条件と元提供者は各カードで確認できます。</p>
  </section>
}

function AdvancedObservedIndicators({ metr, japanLabor, metrState, laborState }: { metr: MetrObservation[]; japanLabor: ObservationRecord[]; metrState: 'loading' | 'ready' | 'error'; laborState: 'loading' | 'ready' | 'error' }) {
  const [benchmarkVersion, setBenchmarkVersion] = useState('1.1')
  const [threshold, setThreshold] = useState(0.5)
  const [prices, setPrices] = useState<Array<{ provider: string; model: string; checked_at: string; input_usd_per_million_tokens: number; output_usd_per_million_tokens: number; cached_input_usd_per_million_tokens: number | null; batch_input_usd_per_million_tokens: number | null; batch_output_usd_per_million_tokens: number | null; source_url: string; conditions: string }>>([])
  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/inference_prices.json`).then(async (response) => {
      if (!response.ok) throw new Error('pricing unavailable')
      const data = await response.json() as { records: typeof prices }
      setPrices(Array.isArray(data.records) ? data.records : [])
    }).catch(() => setPrices([]))
  }, [])
  const latestByObservation = new Map<string, MetrObservation>()
  metr.forEach((item) => {
    const logicalId = item.observation_id.replace(/:r\d+$/, '')
    const previous = latestByObservation.get(logicalId)
    if (!previous || item.revision > previous.revision) latestByObservation.set(logicalId, item)
  })
  const series = [...latestByObservation.values()].filter((item) => item.benchmark_version === benchmarkVersion && item.success_probability === threshold && item.status === 'observed' && item.horizon_hours > 0)
    .sort((a, b) => (a.model_release_date ?? '').localeCompare(b.model_release_date ?? ''))
    .map((item) => ({ ...item, errors: [Math.max(0, item.horizon_hours - item.confidence_interval_hours.low), Math.max(0, item.confidence_interval_hours.high - item.horizon_hours)] }))
  const laborNames: Record<string, string> = { real_wage_index: '実質賃金指数', real_wage_yoy: '実質賃金の前年同月比', total_actual_work_hours: '総実労働時間', scheduled_work_hours: '所定内労働時間', overtime_work_hours: '所定外労働時間' }
  const laborByIndicator = new Map<string, ObservationRecord>()
  japanLabor.filter((item) => item.region === 'JPN').forEach((item) => {
    const key = item.indicator_id ?? item.observation_id
    const previous = laborByIndicator.get(key)
    if (!previous || `${item.observation_period}:${item.revision}` > `${previous.observation_period}:${previous.revision}`) laborByIndicator.set(key, item)
  })
  const labor = [...laborByIndicator.values()].sort((a, b) => (a.indicator_id ?? '').localeCompare(b.indicator_id ?? ''))
  return <section className="observed-section advanced-observations" aria-labelledby="advanced-observed-title">
    <div className="section-heading"><div><div className="section-kicker">TECHNOLOGY & LABOUR / OBSERVED</div><h2 id="advanced-observed-title">技術の先行変化と、働く人の結果。</h2><p>いずれも実測・公表値です。相互に合算せず、採点にも使用していません。</p></div></div>
    <>
      <article className="observed-card metr-card">
        <div className="observed-card-title"><h3>METR time horizon <span className="signal-tag leading">先行指標</span></h3><a href="https://metr.org/time-horizons/" target="_blank" rel="noreferrer">方法論 ↗</a></div>
        <p className="observed-footnote">人間専門家が通常要するタスク時間を基準に、指定成功確率でAIが遂行する能力を推定した指標です。AIが連続して自律稼働できる時間を意味しません。評価日が提供されない場合は空欄です。16時間を超える推定は公式方法論で信頼性への注意が示されています。</p>
        <p className="observed-footnote" role="status">データ鮮度: 収録したTH1.1の最新モデル公開日は2026-04です。METRのtime-horizonsページは2026-09-08を最終更新日とし、更新停止を告知しています。2026-11-20の能力分析はTH2等を別タスク分布で扱うため、この系列へ連結していません。いずれも連続自律稼働時間ではありません。</p>
        <div className="metr-controls"><label>ベンチマーク版<select aria-label="METRベンチマーク版" value={benchmarkVersion} onChange={(event) => setBenchmarkVersion(event.target.value)}><option value="1.1">METR-Horizon-v1.1</option><option value="1.0">METR-Horizon-v1.0</option></select></label><label>成功確率<select aria-label="成功確率" value={threshold} onChange={(event) => setThreshold(Number(event.target.value))}><option value={0.5}>p50</option><option value={0.8}>p80</option></select></label><span className="demo-pill">先行指標 / 採点対象外</span></div>
        {metrState === 'error' ? <p className="observed-empty" role="alert">METRデータの取得に失敗しました。前回成功データが存在する場合は、その値を別途確認してください。</p> : metrState === 'loading' ? <p className="observed-empty" role="status">METRデータを読み込み中です。</p> : series.length ? <><div className="metr-chart" role="img" aria-label={`METR-Horizon-v${benchmarkVersion} ${threshold === 0.5 ? 'p50' : 'p80'} time horizon 時系列グラフ`}><ResponsiveContainer width="100%" height="100%"><LineChart data={series} margin={{ top: 12, right: 16, bottom: 24, left: 0 }}><CartesianGrid vertical={false} stroke="var(--chart-grid)" strokeDasharray="3 5"/><XAxis dataKey="model_release_date" tickLine={false} axisLine={false} tick={{ fill: 'var(--muted-2)', fontSize: 10 }} angle={-35} textAnchor="end" interval="preserveStartEnd"/><YAxis scale="log" domain={[0.01, 'auto']} tickLine={false} axisLine={false} tick={{ fill: 'var(--muted-2)', fontSize: 10 }} label={{ value: '人間タスク時間換算（時間、対数）', angle: -90, position: 'insideLeft', fill: 'var(--muted-2)', fontSize: 10 }}/><Tooltip formatter={(value) => [`${Number(value).toFixed(2)} h`, 'time horizon']}/><Line type="monotone" dataKey="horizon_hours" name="推定値" stroke="#7cc9ad" strokeWidth={2} dot={{ r: 3 }} activeDot={{ r: 5 }}><ErrorBar dataKey="errors" direction="y" width={4} strokeWidth={1}/></Line></LineChart></ResponsiveContainer></div>
          <p className="observed-footnote">最新モデル公開日: {series.at(-1)?.model_release_date ?? '未提供'} · 取得日: {series.at(-1)?.retrieved_at.slice(0, 10) ?? '—'} · 評価日: 公式データに未提供 · タスクセット版: {series.at(-1)?.tasks_version ?? '—'}</p>
          <p className="observed-footnote">各点はモデル別です。表示名は公式aliasです。METR公式データに個々の評価対象タスク名・実行環境は記載されていないため、推測していません。各recordのscaffold情報は出典ファイルを参照してください。</p>
          <div className="metr-table-wrap"><table className="metr-table"><thead><tr><th>モデルalias / 公開日</th><th>time horizon</th><th>信頼区間</th><th>評価日・タスク</th></tr></thead><tbody>{[...series].reverse().slice(0, 10).map((item) => <tr key={item.observation_id}><td>{item.model_name}<small>{item.model_release_date ?? '公開日不明'}</small></td><td>{item.horizon_hours.toFixed(2)} h</td><td>{item.confidence_interval_hours.low.toFixed(2)}–{item.confidence_interval_hours.high.toFixed(2)} h</td><td>{item.evaluation_date ?? '日付未提供'}<small>{item.evaluation_tasks?.join(', ') ?? 'タスク名・実行環境は未提供'}</small></td></tr>)}</tbody></table></div>
        </> : <div className="observed-no-value">このベンチマーク版・確率閾値の系列は未観測です。</div>}
      </article>
      {laborState === 'error' ? <p className="observed-empty" role="alert">日本の労働統計ファイルを読み込めません。</p> : laborState === 'loading' ? <p className="observed-empty" role="status">日本の労働統計を読み込み中です。</p> : <div className="observed-grid labor-grid">{labor.map((item) => <article className="observed-card" key={item.observation_id}><div className="observed-card-title"><h3>{laborNames[item.indicator_id] ?? item.indicator_id}<span className="signal-tag outcome">結果指標</span></h3><span>{item.status !== 'observed' ? '未観測' : item.statistical_release_status === 'preliminary' ? '速報' : '確報'}</span></div><div className="observed-value">{item.value === null ? '—' : new Intl.NumberFormat('ja-JP', { maximumFractionDigits: 2 }).format(item.value)}<small>{item.unit}</small></div><div className="observed-period">日本・{item.observation_period === 'unknown' ? '観測期間未設定' : item.observation_period} · 公表 {item.published_at ?? '—'}</div>{item.status !== 'observed' && <p className="observed-footnote">直接値を確認できていません。推定・補完は行っていません。</p>}<details className="observed-source"><summary>統計の範囲・出典</summary><p>事業所規模5人以上、調査産業計、就業形態計。速報・確報を区別し、訂正や基準改定は別revisionに保存します。</p><p>{item.source_license}</p><a href={item.source_url ?? undefined} target="_blank" rel="noreferrer">厚生労働省の統計表</a></details></article>)}</div>}
      <div className="observed-grid pricing-grid">{prices.map((price) => <article className="observed-card" key={`${price.provider}-${price.model}`}><div className="observed-card-title"><h3>AI推論の公表トークン価格 <span className="signal-tag leading">先行指標</span></h3><span>価格表 / 実測コストではない</span></div><p>{price.provider} · {price.model} · 確認 {price.checked_at}</p><div className="price-pair"><span>Standard 入力<b>${price.input_usd_per_million_tokens}</b> / 100万token</span><span>出力<b>${price.output_usd_per_million_tokens}</b> / 100万token</span></div><p className="observed-footnote">キャッシュ入力 ${price.cached_input_usd_per_million_tokens ?? '未確認'} · Batch 入力 ${price.batch_input_usd_per_million_tokens ?? '未確認'} / 出力 ${price.batch_output_usd_per_million_tokens ?? '未確認'}。モデル能力や条件が異なるため単純比較できません。タスク品質あたりの完了コストとは別指標です。</p><a href={price.source_url} target="_blank" rel="noreferrer">公式料金表 ↗</a><small>{price.conditions}</small></article>)}</div>
    </>
  </section>
}

function DemoTooltip({ active, payload, label }: { active?: boolean; payload?: readonly { value?: unknown }[]; label?: unknown }) {
  if (!active || !payload?.length) return null
  return <div className="chart-tooltip"><span>{String(label)} / DEMO</span><strong>{String(payload[0].value ?? '—')}<small> 概念値</small></strong><span>実測指標ではありません</span></div>
}

function AxisIcon({ axis }: { axis: AxisKey }) { if (axis === 'technical') return <Cpu size={14} />; if (axis === 'economic') return <BarChart3 size={14} />; return <Users size={14} /> }

function DomainsPage({ items, query, setQuery, onSelect }: { items: typeof domains; query: string; setQuery: (value: string) => void; onSelect: (id: string) => void }) {
  return <><PageIntro kicker="OBSERVATION AREAS" title={<>観測領域</>} description="10の領域を通じて、技術的な能力と、暮らしへ届くまでの変化を追います。" />
    <div className="domain-toolbar"><div className="search-box"><Search size={16} /><input aria-label="領域を検索" placeholder="領域を検索" value={query} onChange={(event) => setQuery(event.target.value)} />{query && <button aria-label="検索をクリア" onClick={() => setQuery('')}><X size={15} /></button>}</div><span className="toolbar-count">{items.length} / 10 領域</span><span className="demo-pill">DOMAIN SCORES NOT CONFIGURED</span></div>
    <div className="domain-list">{items.map((domain) => { const index = domains.findIndex((item) => item.id === domain.id); const Icon = domainIcons[index]; return <button className="domain-row" key={domain.id} onClick={() => onSelect(domain.id)}><span className="row-index">{domain.number}</span><span className={`domain-icon icon-${axisMeta[domain.axis].color}`}><Icon size={18} /></span><span className="row-main"><strong>{domain.title}</strong><small>{domain.description}</small></span><span className={`axis-mini mini-${axisMeta[domain.axis].color}`}>{axisMeta[domain.axis].short}</span><span className="row-status"><i /> 評価未設定</span><span className="row-open-label">詳細</span></button> })}</div>
    <div className="note-panel"><CircleHelp size={17} /><div><strong>評価未設定は、変化がないという意味ではありません。</strong><span>出典付き観測値の一部を収録しましたが、領域別の評価方法は未設定です。</span></div></div>
  </>
}

function RoadmapPage({ region }: { region: Region }) {
  const regionLabel = regions.find((item) => item.id === region)?.label
  return <><PageIntro kicker="TRANSITION ROADMAP" title={<>到達条件から、<br />移行を見つめる。</>} description={`Stageは単一の総合スコアから決定しません。${regionLabel}の条件と根拠を確認します。`} />
    <div className="roadmap-intro-note"><CircleHelp size={17} /><span>全ステージの現在状態は <strong>判定不能</strong> です。評価条件に対応する検証済みデータがまだありません。これはStage 0への断定を意味しません。</span></div>
    <div className="stage-list">{roadmap.map((step) => <article className="stage-card" key={step.stage}><div className="stage-number">{String(step.stage).padStart(2, '0')}<span>STAGE</span></div><div className="stage-body"><div className="stage-title-row"><h2>{step.title}</h2><span className="status-unknown"><CircleHelp size={13} /> 判定不能</span></div><p>{step.description}</p><div className="stage-criteria"><span>到達条件の観測候補</span><ul>{step.criteria.map((criterion) => <li key={criterion}>{criterion}</li>)}</ul></div><div className="stage-evidence"><span>根拠データ</span><strong>未登録</strong></div></div><div className="stage-mark"><span>0{step.stage}</span><div /></div></article>)}</div>
    <div className="note-panel"><ShieldCheck size={17} /><div><strong>Stageの評価は地域ごとに記録します。</strong><span>達成・一部達成・未達成・判定不能の根拠と情報源をセットで保存します。</span></div></div>
  </>
}

function MilestonesPage({ region, records, state }: { region: Region; records: Milestone[]; state: 'loading' | 'ready' | 'error' }) {
  const [direction, setDirection] = useState('all')
  const [domain, setDomain] = useState('all')
  const regionCode = ({ World: 'WLD', JP: 'JP', US: 'US', EU: 'EU', CN: 'CN' } as const)[region]
  const visible = records.filter((record) => record.region === regionCode
    && (direction === 'all' || record.direction === direction)
    && (domain === 'all' || record.domain_id === domain))
  const domainNames = Object.fromEntries(domains.map((item) => [item.id, item.title]))
  const directionNames = { progress: '進展', regression: '後退', neutral: '中立' }
  const maturityNames: Record<string, string> = { proposal: '提案', adopted: '採択', in_force: '発効', implemented: '実施', evaluated: '効果評価', retracted: '撤回' }
  return <>
    <PageIntro kicker="MILESTONE RECORD" title={<>節目と根拠を、<br />履歴に残す。</>} description="制度・技術の出来事を、出典、検証状況、編集レビューと分けて記録します。マイルストーンはATIやStageを自動加点しません。" />
    <div className="milestone-toolbar">
      <label>方向<select aria-label="方向で絞り込み" value={direction} onChange={(event) => setDirection(event.target.value)}><option value="all">すべて</option><option value="progress">進展</option><option value="regression">後退</option><option value="neutral">中立</option></select></label>
      <label>領域<select aria-label="領域で絞り込み" value={domain} onChange={(event) => setDomain(event.target.value)}><option value="all">すべて</option>{domains.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
      <span>{regions.find((item) => item.id === region)?.label} · {visible.length}件</span>
    </div>
    {state === 'loading' && <div className="milestone-empty">記録を読み込んでいます。</div>}
    {state === 'error' && <div className="milestone-empty">記録を読み込めませんでした。</div>}
    {state === 'ready' && visible.length === 0 && <div className="milestone-empty">この条件に一致する記録はありません。未収録の地域・領域に他の地域の出来事を代用しません。</div>}
    <div className="milestone-list">{visible.map((record) => <article className="milestone-card" key={record.milestone_id}>
      <div className="milestone-date"><strong>{record.date.slice(0, 4)}</strong><span>{record.date.slice(5)}</span></div>
      <div className="milestone-content">
        <div className="milestone-tags"><span className={`milestone-direction direction-${record.direction}`}>{directionNames[record.direction]}</span><span>{domainNames[record.domain_id] ?? record.domain_id}</span><span>{maturityNames[record.maturity] ?? record.maturity}</span></div>
        <h2>{record.title}</h2><p>{record.summary}</p>
        <div className="milestone-provenance"><span>出典種別: {record.source_type}</span><span>検証: {record.verification_status}</span><span className={record.editorial_review.status === 'reviewed' ? 'review-state reviewed' : 'review-state'}>{record.editorial_review.status === 'reviewed' ? `レビュー済み · ${record.editorial_review.reviewer}` : '人手レビュー待ち'}</span></div>
        {record.stage_links.length > 0 && <div className="milestone-stage">関連Stage: {record.stage_links.map((stage) => `Stage ${stage}`).join('・')} <small>関連付けは達成の証拠を意味しません</small></div>}
        {record.record_relation.type !== 'original' && <div className="milestone-relation">記録関係: {record.record_relation.type} ({record.record_relation.milestone_id})</div>}
        <a className="milestone-source" href={record.source_url} target="_blank" rel="noreferrer">{record.source_title} ↗</a>
      </div>
    </article>)}</div>
    <div className="note-panel"><ShieldCheck size={17} /><div><strong>一次資料の確認と編集レビューは別状態です。</strong><span>出典が一次資料でも、編集レビューが未完了の記録は「レビュー待ち」と表示します。訂正・撤回は元記録を消さず、関連記録として追記します。</span></div></div>
  </>
}

function HypothesesPage({ hypotheses, assessments, scenarios, bundle }: { hypotheses: Hypothesis[]; assessments: HypothesisAssessment[]; scenarios: Scenario[]; bundle: ObservationBundle }) {
  const [prices, setPrices] = useState<Array<{ provider: string; model: string; input_usd_per_million_tokens: number; output_usd_per_million_tokens: number; checked_at: string }>>([])
  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/inference_prices.json`).then(async (response) => {
      if (!response.ok) throw new Error('pricing data unavailable')
      const payload = await response.json() as { records: typeof prices }
      setPrices(Array.isArray(payload.records) ? payload.records : [])
    }).catch(() => setPrices([]))
  }, [])
  const values = [...bundle.observations, ...bundle.extra, ...bundle.japanLabor]
  const names = Object.fromEntries(bundle.indicators.map((item) => [item.id, item.name_ja]))
  const labels: Record<string, string> = { progressing: '進展', early_signal: '初期兆候', mixed: '混在', insufficient_evidence: '観測不足', stagnant: '停滞', regressing: '逆行' }
  const state = (value: string) => labels[value] ?? value
  const relation = { direct: '直接的な証拠', indirect: '間接的な証拠', contextual: '背景情報' }
  const evidence = (rows: string[]) => rows.length ? <ul>{rows.map((row) => <li key={row}>{row}</li>)}</ul> : <p>現時点で評価根拠として登録された項目はありません。</p>
  return <>
    <PageIntro kicker="TRANSITION HYPOTHESES" title={<>移行を支える仮説を、<br />証拠と反証で評価する。</>} description="7つの仮説は観測結果を解釈するための追加レイヤーです。既存の3軸・10領域を置き換えず、因果関係や総合点を確定しません。" />
    <div className="hypothesis-notice"><ShieldCheck size={18} /><div><strong>初期評価: すべて「観測不足」・未レビュー</strong><span>単一観測や欠損を進展・停滞とみなしません。未承認マイルストーンは評価根拠に使用していません。</span></div><span>方法論 v0.1.0</span></div>
    <div className="hypothesis-list">{hypotheses.map((hypothesis) => {
      const assessment = assessments.find((item) => item.hypothesis_id === hypothesis.id)
      const linked = hypothesis.indicator_links.map((link) => {
        const matching = values
          .filter((item) => item.indicator_id === link.indicator_id && item.status === 'observed' && item.value !== null)
          .sort((a, b) => b.observation_period.localeCompare(a.observation_period) || b.revision - a.revision)
        const latest = matching[0]
        const metrRows = link.indicator_id === 'metr_time_horizon' ? [...bundle.metr].sort((a, b) => (b.model_release_date ?? '').localeCompare(a.model_release_date ?? '')).slice(0, 1) : []
        const priceRows = link.indicator_id === 'ai_inference_token_price' ? prices : []
        const specialValue = metrRows[0]
          ? `${metrRows[0].model_name} · ${metrRows[0].horizon_hours} h · TH${metrRows[0].benchmark_version} · 公開 ${metrRows[0].model_release_date ?? '不明'}`
          : priceRows.length
            ? `${priceRows.length}モデルの公式価格表 · 最終確認 ${priceRows.map((item) => item.checked_at).sort().at(-1)}`
            : null
        return <div className="hypothesis-indicator" key={`${hypothesis.id}-${link.indicator_id}`}><div><strong>{names[link.indicator_id] ?? link.indicator_id}</strong><span className={`evidence-relation relation-${link.evidence_relation}`}>{relation[link.evidence_relation]}</span></div><small>{link.reason}</small><span className="hypothesis-value">{latest ? `${latest.value} ${latest.unit} · ${latest.region} · ${latest.observation_period}` : specialValue ?? '利用可能な実測値なし'}</span></div>
      })
      return <article className="hypothesis-card" key={hypothesis.id}>
        <header><div><span className="section-kicker">{hypothesis.id} / HYPOTHESIS</span><h2>{hypothesis.name}</h2></div><span className="hypothesis-state">{state(assessment?.state ?? 'insufficient_evidence')}</span></header>
        <p>{hypothesis.description}</p><p className="hypothesis-relevance">{hypothesis.relevance}</p>
        <div className="hypothesis-meta"><span>証拠の強さ <b>{assessment?.evidence_strength ?? 'none'}</b></span><span>指標series <b>{assessment ? `${assessment.indicator_coverage.available}/${assessment.indicator_coverage.required}` : '—'}</b></span><span>期間 <b>{assessment?.observation_period ?? '不足'}</b></span><span>比較可能性 <b>{assessment?.comparability ?? '未評価'}</b></span><span>鮮度 <b>{assessment?.data_freshness ?? '未評価'}</b></span><span>レビュー <b>{assessment?.review_status === 'pending_review' ? '未レビュー' : assessment?.review_status ?? '未記録'}</b></span><span>評価日時 <b>{assessment?.evaluated_at ?? '未記録'}</b></span></div>
        <p className="hypothesis-rationale">{assessment?.rationale ?? '初期評価記録が読み込めません。'}</p>
        <div className="hypothesis-columns"><section><h3>関連する観測指標</h3><div className="hypothesis-indicators">{linked}</div></section><section><h3>支持する観測</h3>{evidence(assessment?.supporting_evidence ?? [])}<h3>反証・懸念</h3>{evidence(assessment?.contrary_evidence ?? [])}<h3>未確認事項</h3>{evidence(assessment?.unknowns ?? [hypothesis.current_limits])}</section></div>
        <details className="hypothesis-details"><summary>評価条件・仮説間の関係・観測限界</summary><p><b>支持を検討する観測パターン（評価基準案）:</b></p><ul>{hypothesis.supporting_observations.map((item) => <li key={item}>{item}</li>)}</ul><p><b>反証を検討する観測パターン（評価基準案）:</b></p><ul>{hypothesis.contrary_observations.map((item) => <li key={item}>{item}</li>)}</ul><p><b>評価条件:</b> {hypothesis.evaluation_conditions}</p><p><b>関連:</b> {hypothesis.hypothesis_relations}</p><p><b>必要な指標:</b> {hypothesis.needed_indicators.join('、')}</p><p><b>関連マイルストーン:</b> {hypothesis.related_milestones.join('、') || '未登録。レビュー済みの記録のみ将来の評価根拠にできます。'}</p><p><b>観測限界:</b> {hypothesis.current_limits}</p></details>
      </article>
    })}</div>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">BOTTLENECK REVIEW</div><h2>移行を妨げる要因の候補。</h2><p>候補を整理する枠組みです。相関やデータ不足から原因を断定しません。</p></div></div><div className="bottleneck-grid">{['知的能力の制約','物理的自動化の制約','エネルギー供給の制約','生産・物流能力の制約','経済的利益の分配','社会制度','基本生活費','観測データ不足'].map((item) => <article key={item}><strong>{item}</strong><span>現時点で特定できる証拠が不足</span><small>支持・反証・未確認事項を仮説別に整理。原因の確定ではありません。</small></article>)}</div></section>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">CONDITIONAL SCENARIOS</div><h2>条件付きの将来シナリオ。</h2><p>到達年・発生確率・将来値は設定していません。</p></div></div><div className="scenario-grid">{scenarios.map((scenario) => <article className="scenario-card" key={scenario.id}><span className="section-kicker">SCENARIO {scenario.id}</span><h3>{scenario.name}</h3><p>{scenario.premise}</p><h4>支持し得る観測</h4>{evidence(scenario.supporting_observations)}<h4>反する観測</h4>{evidence(scenario.contrary_observations)}<h4>注目指標</h4><p>{scenario.watch_indicators.join('、')}</p><small>不確実性: {scenario.uncertainty} · 最終見直し {scenario.last_reviewed}</small></article>)}</div></section>
    <section className="work-hours-panel"><div className="section-kicker">OUTCOME INDICATOR / H6</div><h2>基本生活維持に必要な労働時間</h2><div className="formula">月間最低生活basket費用 ÷ 手取り時給</div><strong>実測値は算出不可</strong><p>取得できているCPIは価格指数であり、最低生活費ではありません。同じモデル世帯について最低限の費用、税・社会保険後の労働所得、労働時間、給付を整合させた入力が不足しています。</p><div className="work-hours-columns"><span><b>取得済:</b> 一部CPI、賃金・労働時間統計</span><span><b>不足:</b> 最低生活basket、世帯条件に合う手取り所得・給付・時間</span><span><b>限界:</b> 労働時間減少だけでは生活維持を確認できない</span></div></section>
    <div className="note-panel"><BookOpen size={17} /><div><strong>方法論と評価履歴</strong><span>仮説評価の判定条件、証拠強度、鮮度、カバレッジ、ATIとの関係は方法論に記載しています。現在の月次記録はpending_reviewです。</span></div><a href="https://github.com/aqua2848/abundance-observatory/blob/main/docs/methodology.md#phase-5-hypothesis-evaluation" target="_blank" rel="noreferrer">方法論を見る ↗</a></div>
  </>
}

function MonthlyReportPage({ report, months, selectedMonth, onSelectMonth, onNavigate }: { report: MonthlyReport | null; months: string[]; selectedMonth: string; onSelectMonth: (month: string) => void; onNavigate: (view: View) => void }) {
  if (!report) return <><PageIntro kicker="MONTHLY OBSERVATION REPORT" title={<>観測レポート</>} description="構造化された月次観測の読み込み状態を確認します。" /><p className="report-empty">レポートデータを読み込めません。</p></>
  const stateLabels: Record<string, string> = { progressing: '進展', early_signal: '初期兆候', mixed: '混在', insufficient_evidence: '観測不足', stagnant: '停滞', regressing: '逆行' }
  const temporalLabels: Record<string, string> = { BASELINE: '初回・過去傾向', NEW: '新規観測', ACCELERATION: '加速', DECELERATION: '鈍化', REVERSAL: '反転', REVISION: 'データ訂正' }
  return <><PageIntro kicker="MONTHLY OBSERVATION REPORT" title={<>観測の変化を、<br />根拠と一緒に読む。</>} description="決定的なテンプレートで生成された未レビューの月次レポートです。" />
    <label className="report-month-select">対象年月<select aria-label="レポート対象年月" value={selectedMonth} onChange={(event) => onSelectMonth(event.target.value)}>{months.map((month) => <option key={month} value={month}>{month}</option>)}</select></label>
    <div className="report-status"><strong>{report.target_month} · {report.report_type === 'baseline' ? '初回ベースライン' : report.report_type}</strong><span>期間状態: {report.period_status === 'in_progress' ? '月中・速報' : '月次確定'}</span><span>レビュー: {report.review_status === 'pending_review' ? '未レビュー' : 'レビュー済み'}</span><span>前月比較: {report.comparison.available ? '利用可能' : `比較不可 — ${report.comparison.reason}`}</span></div>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">EXECUTIVE SUMMARY</div><h2>今月の要点</h2></div></div><ul className="report-bullets">{report.executive_summary.map((item) => <li key={item}>{item}</li>)}</ul></section>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">MONTH-OVER-MONTH</div><h2>前月からの変化</h2><p>{report.comparison.reason}</p></div></div>{report.comparison.available ? <div className="report-status"><span>観測値の変更 {report.comparison.observation_changes?.length ?? 0}</span><span>新規シグナル {report.comparison.new_signals?.length ?? 0}</span><span>継続シグナル {report.comparison.continued_signals?.length ?? 0}</span><span>仮説状態の変更 {report.comparison.hypothesis_state_changes?.length ?? 0}</span><span>カバレッジ変更 {report.comparison.coverage_changes?.length ?? 0}</span><span>訂正・撤回 {report.comparison.corrected_or_retracted_signals?.length ?? 0}</span></div> : <p className="report-empty">比較対象がないため、変化ゼロとは扱いません。</p>}</section>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">IMPORTANT SIGNALS</div><h2>重要シグナル</h2><p>検知日は社会変化の発生日とは限りません。レビュー待ち情報を確定評価に使っていません。</p></div><button className="outline-button" onClick={() => onNavigate('radar')}>Radarへ</button></div><div className="report-list">{report.important_signals.map((signal) => <article key={signal.signal_id}><span>{temporalLabels[signal.temporal_class] ?? signal.temporal_class}</span><div><strong>{signal.title}</strong><small>{signal.notification_level} · {signal.review_status === 'pending_review' ? '未レビュー' : signal.review_status}</small></div></article>)}</div></section>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">TECHNOLOGY & SOCIAL RETURN</div><h2>技術側と社会側を分けて観測</h2><p>軸間の同時変化や因果関係は判定せず、同じ地域・期間・定義の比較可能性を確認します。</p></div></div><div className="report-axis-grid">{([['technical', '技術的進展'], ['economic', '経済的進展'], ['social', '社会的進展']] as const).map(([axis, title]) => <article key={axis}><strong>{title}</strong><span>{report.progress_by_axis[axis].length}件の関連シグナル</span><small>{report.progress_by_axis[axis].length ? report.progress_by_axis[axis].map((item) => `${item.temporal_class}: ${item.title}`).join(' · ') : '比較可能なシグナルなし'}</small></article>)}</div></section>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">HYPOTHESIS REVIEW</div><h2>H1〜H7</h2><p>個別シグナルは仮説状態を自動変更しません。</p></div><button className="outline-button" onClick={() => onNavigate('hypotheses')}>仮説評価へ</button></div><div className="report-hypotheses">{report.hypotheses.map((item) => <article key={item.hypothesis_id}><strong>{item.hypothesis_id}</strong><span>{stateLabels[item.current_state] ?? item.current_state}</span><small>{item.previous_state ? `前月: ${item.previous_state}` : '前月比較なし'} · {item.review_status === 'pending_review' ? '未レビュー' : item.review_status}</small></article>)}</div></section>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">OBSERVATION COVERAGE</div><h2>10領域のカバレッジ</h2><p>カバレッジは充足社会への進展度を示しません。</p></div></div><div className="report-coverage">{report.coverage.map((item) => <article key={item.domain_id}><strong>{item.domain_id}</strong><span>実測指標 {item.measured_indicator_count} · 自動 {item.automated_indicator_count} · 手動 {item.manual_indicator_count}</span><small>最新期間 {item.latest_observation_period ?? '未観測'}</small></article>)}</div></section>
    <section className="section-block"><div className="section-heading"><div><div className="section-kicker">LIMITS & NEXT</div><h2>観測不足・次回注目</h2></div></div><p>{report.data_quality.caveats.join(' ')}</p><ul className="report-bullets">{report.data_quality.missing_or_late_data.map((item) => <li key={item}>未取得・遅延: {item}</li>)}</ul></section>
  </>
}

function MethodPage() {
  return <><PageIntro kicker="METHODOLOGY & DATA" title={<>方法論を開き、<br />不確かさも見せる。</>} description="算出式、観測データ、そしてまだ分からないことを公開します。" />
    <div className="method-callout"><div className="callout-icon"><CircleHelp size={20} /></div><div><span className="section-kicker">CURRENT STATUS</span><strong>ATIは現在、算出不可です。</strong><p>WDIの実測値を3系列収録しましたが、正規化根拠・重み・最低カバレッジが未設定のためスコアには使っていません。</p></div><span className="unavailable-chip">NO SCORE</span></div>
    <div className="method-grid"><MethodCard index="01" title="3軸の評価" icon={<Layers3 size={18} />}><p>技術・経済・社会の各軸を独立して評価します。技術進歩だけでは充足社会への進展とみなしません。</p><div className="method-axis-list">{(Object.keys(axisMeta) as AxisKey[]).map((key) => <span key={key} className={`mini-${axisMeta[key].color}`}>{axisMeta[key].short} <b>{axisMeta[key].title}</b></span>)}</div></MethodCard>
      <MethodCard index="02" title="指数の計算" icon={<Command size={18} />}><div className="formula">ATI = ∛(T × E × S)</div><p>3軸の幾何平均を初期方式とします。どれかの軸が算出不可なら、ATIも算出しません。</p><div className="method-caveat">ATIの値は移行の完了率ではありません。</div></MethodCard>
      <MethodCard index="03" title="正規化と重み" icon={<BarChart3 size={18} />}><p>根拠ある基準値・目標値を設定できる指標だけ正規化します。初期は設定ファイルで変更できる等重みを基本案とします。</p><div className="method-caveat">現時点で基準値・目標値・重みは未設定です。</div></MethodCard>
      <MethodCard index="04" title="欠損とカバレッジ" icon={<CircleHelp size={18} />}><p>欠損は0として扱わず、未観測・欠損・取得失敗を区別します。採点対象の全指標が鮮度内で揃うまで、その軸は算出不可です。</p><div className="coverage-visual"><div><span>採点対象指標</span><i style={{ width: '0%' }} /></div><strong>未設定</strong></div></MethodCard>
      <MethodCard index="05" title="検証と出典" icon={<BookOpen size={18} />}><p>情報源の種類と、情報の検証状況は別々に記録します。取得日、出典URL、定義と制約を公開します。</p><div className="verification-tags"><span>Verified</span><span>Primary</span><span>Reported</span><span>Speculative</span><span>Unknown</span></div></MethodCard>
      <MethodCard index="06" title="履歴と訂正" icon={<Clock3 size={18} />}><p>月次スナップショットは追記型で保存します。データ訂正や方法変更時も、以前の算出結果と方法論版を保持します。</p><div className="history-line"><span>データ取得</span><i /><span>検証</span><i /><span>スナップショット</span></div></MethodCard></div>
    <section className="source-section"><div className="section-kicker">SOURCE REGISTER <span className="heading-count">07</span></div><h2>初期調査したデータソース</h2><p>採用系列は定義、元提供者、利用条件を確認し、ATIの採点から分離して表示します。</p><div className="source-table"><div className="source-head"><span>情報源</span><span>想定用途</span><span>利用条件</span><span>状態</span></div>{[['World Bank WDI', '電力・衛生・平均余命の3系列', 'CC BY 4.0 + World Bank追加条件 / 出典を記録', '3系列取得済み', 'https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators'], ['OECD Data Explorer', '労働・所得・生活条件', '無料 / 規約・レート制限あり', '調査済み', 'https://www.oecd.org/en/data/insights/data-explainers/2024/09/api.html'], ['e-Stat', '日本の政府統計', 'アプリケーションIDが必要', '登録前', 'https://www.e-stat.go.jp/api/en/api-info'], ['FRED', '米国の経済系列', 'APIキー・表示条件あり', '保留', 'https://fred.stlouisfed.org/docs/api/fred/'], ['ClinicalTrials.gov', '臨床試験の登録状況', '公開API / 承認と区別', '候補', 'https://clinicaltrials.gov/data-api/api'], ['Crossref', '論文書誌情報', '公開API / レート制限', '候補', 'https://www.crossref.org/documentation/retrieve-metadata/rest-api'], ['METR', 'AIタスク評価', '公開データ / 範囲限定', '候補', 'https://github.com/METR/eval-analysis-public']].map((row) => <div className="source-row" key={row[0]}><strong><a href={row[4]} target="_blank" rel="noreferrer">{row[0]}</a></strong><span>{row[1]}</span><span>{row[2]}</span><span className="source-state">{row[3]}</span></div>)}</div><p className="source-footnote">World Bank WDIは2026-12-04にAPI接続し、取得値と指標メタデータを収録しました。他の候補はライブ接続・系列採用前です。</p></section>
    <div className="disclaimer"><BookOpen size={16} /><p><strong>方法論上の注意</strong><br />充足社会移行指数（ATI）は暫定的な観測モデルです。社会の価値判断や科学的に確立された評価指標を示すものではありません。予測と実績を分け、否定的な情報も同じ基準で記録します。</p></div>
  </>
}

function PageIntro({ kicker, title, description }: { kicker: string; title: React.ReactNode; description: string }) { return <section className="page-intro"><div className="eyebrow"><span className="eyebrow-line" /> {kicker}</div><h1>{title}</h1><p>{description}</p><div className="intro-orbit" aria-hidden="true"><div /><div /><span>AO</span></div></section> }

function MethodCard({ index, title, icon, children }: { index: string; title: string; icon: React.ReactNode; children: React.ReactNode }) { return <article className="method-card"><div className="method-card-head"><div className="method-icon">{icon}</div><span>{index}</span></div><h3>{title}</h3>{children}</article> }

function DomainDrawer({ domain, onClose, closeRef }: { domain: (typeof domains)[number]; onClose: () => void; closeRef: React.Ref<HTMLButtonElement> }) {
  return <div className="drawer-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}><aside className="domain-drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title"><div className="drawer-head"><span className="section-kicker">DOMAIN / {domain.number}</span><button className="icon-button" aria-label="詳細を閉じる" onClick={onClose}><X size={18} /></button></div><div className="drawer-domain-en">{domain.english}</div><h2 id="drawer-title">{domain.title}</h2><p className="drawer-description">{domain.description}</p><div className="drawer-state"><i /><span>評価未設定</span><small>観測値は一部収録していますが、領域別の採点は未設定です</small></div><div className="drawer-block"><span>対応する評価軸</span><strong>{axisMeta[domain.axis].title}</strong><p>{axisMeta[domain.axis].description}</p></div><div className="drawer-block"><span>指標候補</span><ul>{domain.candidates.map((candidate) => <li key={candidate}>{candidate}</li>)}</ul></div><div className="drawer-block drawer-empty"><span>スコア用時系列</span><div><BarChart3 size={20} /><strong>採点可能な時系列はありません</strong><small>出典付き実測値はダッシュボードの観測一覧に表示しています。</small></div></div><button ref={closeRef} className="drawer-close-button" onClick={onClose}>閉じる</button></aside></div>
}

export default App

import { useCallback, useEffect, useMemo, useState } from 'react'

interface TaskSummary {
  slug: string
  task_id: string
  category: string
  title: string
  work_type: string
  tags: string[]
  instructions: string
  deliverables: string[]
  documents_dir: string
  doc_count: number
  total_mb: number
  extensions: Record<string, number>
  criteria_count: number
  issue_criteria: number
  distractor_criteria: number
  has_cached_manifest: boolean
  mode: 'single_tier' | 'two_tier_vdr'
  est_triggered_docs: number
  est_triage_usd: number
}

interface BatchRecord {
  batch_id: number
  doc_count: number
  windows: number
  est_usd: number
  actual_usd: number
  status: string
  cards_found: number
  red_flags: number
  cross_checks: number
  cleared: number
  heartbeat_note: string
  error: string
}

interface TriageEvent {
  ts: string
  type: string
  detail: string
}

interface TriageRunState {
  run_id: string
  task_id: string
  workflow_name: string
  engine: string
  temporalio_installed: boolean
  status: string
  total_docs: number
  candidate_docs: number
  skipped_routine_docs: number
  total_windows: number
  est_total_usd: number
  spent_usd: number
  remaining_budget_usd: number
  batches_total: number
  batches_completed: number
  batches_skipped_budget: number
  batches_cancelled: number
  cards_found: number
  red_flags: number
  cross_checks: number
  cleared: number
  config: {
    batch_size: number
    max_concurrency: number
    max_budget_usd: number
    use_trigger_filter: boolean
    dry_run: boolean
    model: string
  }
  batches: BatchRecord[]
  events: TriageEvent[]
  error: string
}

interface TaskDetail {
  slug: string
  task_id: string
  title: string
  instructions: string
  deliverables: string[]
  criteria_count: number
  criteria_preview: Array<{ id: string; title: string; deliverables: string[]; kind: string }>
  manifest: { compact_markdown: string; estimated_tokens: number; from_cache: boolean } | null
  runs: Array<Partial<TriageRunState>>
}

interface EstimateResult {
  total_docs: number
  use_trigger_filter: boolean
  candidate_count: number
  skipped_routine_count: number
  total_windows: number
  est_input_tokens: number
  est_output_tokens: number
  est_usd: number
}

type TabKey = 'triage' | 'manifest' | 'rubric'

export default function App() {
  const [tasks, setTasks] = useState<TaskSummary[]>([])
  const [engineInfo, setEngineInfo] = useState<{ active_engine: string; temporalio_installed: boolean } | null>(null)
  const [ledgerUsd, setLedgerUsd] = useState<number>(0)
  const [filterText, setFilterText] = useState('')
  const [selectedSlug, setSelectedSlug] = useState<string>('')
  const [detail, setDetail] = useState<TaskDetail | null>(null)
  const [tab, setTab] = useState<TabKey>('triage')

  // Triage Workflow Controls
  const [batchSize, setBatchSize] = useState(5)
  const [maxConcurrency, setMaxConcurrency] = useState(4)
  const [maxBudgetUsd, setMaxBudgetUsd] = useState(1.5)
  const [useTriggerFilter, setUseTriggerFilter] = useState(true)
  const [dryRun, setDryRun] = useState(true)
  const [modelName, setModelName] = useState('openai/gpt-4.1-mini')

  const [estimate, setEstimate] = useState<EstimateResult | null>(null)
  const [estimating, setEstimating] = useState(false)
  const [activeRun, setActiveRun] = useState<TriageRunState | null>(null)
  const [manifestLoading, setManifestLoading] = useState(false)
  const [manifestData, setManifestData] = useState<{ compact_markdown: string; estimated_tokens: number; from_cache: boolean } | null>(null)
  const [errMsg, setErrMsg] = useState<string>('')

  const loadTasks = useCallback(async () => {
    const res = await fetch('/api/tasks')
    const data = await res.json()
    setTasks(data.tasks || [])
    setEngineInfo(data.engine || null)
    setLedgerUsd(data.ledger_total_usd || 0)
    if (!selectedSlug && data.tasks?.length) {
      setSelectedSlug(data.tasks[0].slug)
    }
  }, [selectedSlug])

  useEffect(() => {
    loadTasks().catch((e) => setErrMsg(String(e)))
  }, [loadTasks])

  useEffect(() => {
    if (!selectedSlug) return
    setErrMsg('')
    setEstimate(null)
    setDetail(null)
    setManifestData(null)
    setActiveRun(null)
    fetch(`/api/tasks/${encodeURIComponent(selectedSlug)}/detail`)
      .then((r) => r.json())
      .then((d: TaskDetail) => {
        setDetail(d)
        setManifestData(d.manifest || null)
        // Load latest run if present
        if (d.runs && d.runs.length > 0 && d.runs[0].run_id) {
          fetch(`/api/triage/runs/${encodeURIComponent(d.runs[0].run_id)}`)
            .then((rr) => rr.json())
            .then((rs) => setActiveRun(rs))
            .catch(() => {})
        }
      })
      .catch((e) => setErrMsg(String(e)))
  }, [selectedSlug])

  // Poll active workflow while scanning/running/paused
  useEffect(() => {
    if (!activeRun) return
    if (!['scanning', 'running', 'paused'].includes(activeRun.status)) return
    const timer = setInterval(() => {
      fetch(`/api/triage/runs/${encodeURIComponent(activeRun.run_id)}`)
        .then((r) => r.json())
        .then((rs: TriageRunState) => setActiveRun(rs))
        .catch(() => {})
    }, 600)
    return () => clearInterval(timer)
  }, [activeRun])

  const selectedTask = useMemo(
    () => tasks.find((t) => t.slug === selectedSlug) || null,
    [tasks, selectedSlug]
  )

  const filteredTasks = useMemo(() => {
    const q = filterText.trim().toLowerCase()
    if (!q) return tasks
    return tasks.filter(
      (t) =>
        t.task_id.toLowerCase().includes(q) ||
        t.title.toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q)
    )
  }, [tasks, filterText])

  const runEstimate = async () => {
    if (!selectedTask) return
    setEstimating(true)
    setErrMsg('')
    try {
      const res = await fetch(`/api/tasks/${encodeURIComponent(selectedTask.slug)}/estimate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ use_trigger_filter: useTriggerFilter }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'Estimate failed')
      setEstimate(data)
    } catch (e) {
      setErrMsg(String(e))
    } finally {
      setEstimating(false)
    }
  }

  const startWorkflow = async () => {
    if (!selectedTask) return
    setErrMsg('')
    try {
      const res = await fetch('/api/triage/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug: selectedTask.slug,
          batch_size: batchSize,
          max_concurrency: maxConcurrency,
          max_budget_usd: maxBudgetUsd,
          use_trigger_filter: useTriggerFilter,
          dry_run: dryRun,
          model: modelName,
        }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'Start failed')
      setActiveRun(data)
    } catch (e) {
      setErrMsg(String(e))
    }
  }

  const sendSignal = async (action: 'pause' | 'resume' | 'cancel') => {
    if (!activeRun) return
    try {
      const res = await fetch(`/api/triage/runs/${encodeURIComponent(activeRun.run_id)}/signal`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action }),
      })
      const data = await res.json()
      if (res.ok) setActiveRun(data)
    } catch (e) {
      setErrMsg(String(e))
    }
  }

  const loadManifest = async (refresh = false) => {
    if (!selectedTask) return
    setManifestLoading(true)
    setErrMsg('')
    try {
      const res = await fetch(`/api/tasks/${encodeURIComponent(selectedTask.slug)}/manifest?refresh=${refresh ? '1' : '0'}`)
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'Manifest failed')
      setManifestData(data)
    } catch (e) {
      setErrMsg(String(e))
    } finally {
      setManifestLoading(false)
    }
  }

  const budgetPct = activeRun
    ? Math.min(100, (activeRun.spent_usd / Math.max(0.0001, activeRun.config.max_budget_usd)) * 100)
    : 0

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h1>Dealroom Tasks ({tasks.length})</h1>
          <div className="sub">
            Engine: {engineInfo?.active_engine || 'loading...'} · Ledger ${ledgerUsd.toFixed(4)}
          </div>
          <input
            className="search-input"
            placeholder="Filter 12 task.json benchmarks..."
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
          />
        </div>
        <div className="task-list">
          {filteredTasks.map((t) => (
            <button
              key={t.slug}
              className={`task-item ${t.slug === selectedSlug ? 'active' : ''}`}
              onClick={() => setSelectedSlug(t.slug)}
            >
              <div className="tid">
                <span>{t.task_id.split('/')[1]}</span>
                <span className={`badge ${t.mode === 'single_tier' ? 'small' : 'vdr'}`}>
                  {t.mode === 'single_tier' ? '13-doc' : 'VDR'}
                </span>
              </div>
              <div className="tmeta">
                <span>{t.doc_count.toLocaleString()} docs</span>
                <span>{t.criteria_count} criteria</span>
                <span>est ${t.est_triage_usd.toFixed(2)}</span>
              </div>
            </button>
          ))}
        </div>
      </aside>

      <main className="main">
        {selectedTask ? (
          <>
            <header className="topbar">
              <div>
                <h2>{selectedTask.title}</h2>
                <div className="path">{selectedTask.task_id}/task.json · {selectedTask.total_mb} MB</div>
              </div>
              <div className="btn-row">
                <span className="badge accent">
                  {selectedTask.deliverables.join(' · ')}
                </span>
                {selectedTask.has_cached_manifest && (
                  <span className="badge small">manifest cached</span>
                )}
              </div>
            </header>

            <nav className="tabs">
              <button className={`tab-btn ${tab === 'triage' ? 'active' : ''}`} onClick={() => setTab('triage')}>
                Temporal Triage (Batch + Concurrency + $ Cap)
              </button>
              <button
                className={`tab-btn ${tab === 'manifest' ? 'active' : ''}`}
                onClick={() => {
                  setTab('manifest')
                  if (!manifestData && !manifestLoading) loadManifest(false)
                }}
              >
                Turn-0 Manifest Map
              </button>
              <button className={`tab-btn ${tab === 'rubric' ? 'active' : ''}`} onClick={() => setTab('rubric')}>
                Deliverables & Rubric ({selectedTask.criteria_count})
              </button>
            </nav>

            <div className="content">
              {errMsg && (
                <div className="card" style={{ borderColor: '#f87171', color: '#fca5a5' }}>
                  {errMsg}
                </div>
              )}

              <div className="kpi-grid">
                <div className="card" style={{ marginBottom: 0 }}>
                  <div className="kpi-label">Documents</div>
                  <div className="kpi-val">{selectedTask.doc_count.toLocaleString()}</div>
                </div>
                <div className="card" style={{ marginBottom: 0 }}>
                  <div className="kpi-label">Grading Criteria</div>
                  <div className="kpi-val">{selectedTask.criteria_count.toLocaleString()}</div>
                </div>
                <div className="card" style={{ marginBottom: 0 }}>
                  <div className="kpi-label">Est. Triggered Docs</div>
                  <div className="kpi-val">
                    {estimate ? estimate.candidate_count.toLocaleString() : `~${selectedTask.est_triggered_docs.toLocaleString()}`}
                  </div>
                </div>
                <div className="card" style={{ marginBottom: 0 }}>
                  <div className="kpi-label">Est. Triage Cost</div>
                  <div className="kpi-val" style={{ color: '#34d399' }}>
                    ${estimate ? estimate.est_usd.toFixed(4) : selectedTask.est_triage_usd.toFixed(2)}
                  </div>
                </div>
              </div>

              <div style={{ height: 14 }} />

              {tab === 'triage' && (
                <>
                  <div className="card">
                    <div className="section-title">
                      <span>TriageDealWorkflow Controls</span>
                      <span className="badge accent">
                        {engineInfo?.temporalio_installed ? 'temporalio active' : 'local_temporal_compatible'}
                      </span>
                    </div>
                    <div className="controls-grid">
                      <div className="field">
                        <label>Batch Size (docs / activity)</label>
                        <input
                          type="number"
                          min={1}
                          max={100}
                          value={batchSize}
                          onChange={(e) => setBatchSize(Math.max(1, Number(e.target.value) || 1))}
                        />
                      </div>
                      <div className="field">
                        <label>Max Concurrency (workers)</label>
                        <input
                          type="number"
                          min={1}
                          max={16}
                          value={maxConcurrency}
                          onChange={(e) => setMaxConcurrency(Math.max(1, Number(e.target.value) || 1))}
                        />
                      </div>
                      <div className="field">
                        <label>Per-Deal Dollar Cap ($ USD)</label>
                        <input
                          type="number"
                          min={0}
                          step={0.05}
                          value={maxBudgetUsd}
                          onChange={(e) => setMaxBudgetUsd(Math.max(0, Number(e.target.value) || 0))}
                        />
                      </div>
                      <div className="field">
                        <label>Triage Model (aux_lm)</label>
                        <select value={modelName} onChange={(e) => setModelName(e.target.value)}>
                          <option value="openai/gpt-4.1-mini">openai/gpt-4.1-mini</option>
                          <option value="openai/gpt-4.1-nano">openai/gpt-4.1-nano</option>
                          <option value="deepseek/deepseek-chat">deepseek/deepseek-chat</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Options</label>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 4, paddingTop: 2 }}>
                          <label style={{ display: 'flex', alignItems: 'center', gap: 6, margin: 0, color: '#e5e7eb' }}>
                            <input
                              type="checkbox"
                              checked={useTriggerFilter}
                              onChange={(e) => setUseTriggerFilter(e.target.checked)}
                            />
                            Hop-0 Trigger Filter ($0)
                          </label>
                          <label style={{ display: 'flex', alignItems: 'center', gap: 6, margin: 0, color: '#e5e7eb' }}>
                            <input type="checkbox" checked={dryRun} onChange={(e) => setDryRun(e.target.checked)} />
                            Dry-Run ($0 simulation)
                          </label>
                        </div>
                      </div>
                    </div>

                    <div className="btn-row">
                      <button className="btn" disabled={estimating} onClick={runEstimate}>
                        {estimating ? 'Scanning Hop-0...' : 'Estimate Cost ($0 Hop-0 Scan)'}
                      </button>
                      <button className="btn primary" onClick={startWorkflow}>
                        Start Triage Workflow
                      </button>
                      {activeRun && activeRun.status === 'running' && (
                        <button className="btn warn" onClick={() => sendSignal('pause')}>
                          Signal: Pause
                        </button>
                      )}
                      {activeRun && activeRun.status === 'paused' && (
                        <button className="btn primary" onClick={() => sendSignal('resume')}>
                          Signal: Resume
                        </button>
                      )}
                      {activeRun && ['running', 'paused', 'scanning'].includes(activeRun.status) && (
                        <button className="btn danger" onClick={() => sendSignal('cancel')}>
                          Signal: Cancel
                        </button>
                      )}
                    </div>
                  </div>

                  {activeRun && (
                    <>
                      <div className="card">
                        <div className="section-title">
                          <span>
                            Run <code>{activeRun.run_id}</code> · {activeRun.batches_completed}/{activeRun.batches_total} batches completed
                          </span>
                          <span
                            className={`badge ${
                              activeRun.status === 'completed'
                                ? 'small'
                                : activeRun.status === 'budget_cap_reached'
                                ? 'warn'
                                : activeRun.status === 'failed' || activeRun.status === 'cancelled'
                                ? 'err'
                                : 'accent'
                            }`}
                          >
                            {activeRun.status}
                          </span>
                        </div>
                        <div className="meter-wrap">
                          <div
                            className={`meter-fill ${
                              activeRun.status === 'budget_cap_reached' || budgetPct >= 95
                                ? 'cap'
                                : budgetPct >= 75
                                ? 'warn'
                                : ''
                            }`}
                            style={{ width: `${budgetPct}%` }}
                          />
                        </div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#94a3b8' }}>
                          <span>
                            Spent: <strong>${activeRun.spent_usd.toFixed(4)}</strong> / Cap: <strong>${activeRun.config.max_budget_usd.toFixed(4)}</strong>
                          </span>
                          <span>
                            Candidates: {activeRun.candidate_docs}/{activeRun.total_docs} (skipped {activeRun.skipped_routine_docs} routine) · Red Flags: {activeRun.red_flags} · Cross-Checks: {activeRun.cross_checks} · Cleared: {activeRun.cleared}
                          </span>
                        </div>
                      </div>

                      <div className="card">
                        <div className="section-title">
                          <span>Fan-Out Batch Grid (concurrency={activeRun.config.max_concurrency}, skipped_budget={activeRun.batches_skipped_budget})</span>
                        </div>
                        <div className="batch-grid">
                          {activeRun.batches.map((b) => (
                            <div key={b.batch_id} className={`batch-card ${b.status}`}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                                <span>Batch #{b.batch_id}</span>
                                <span>{b.status}</span>
                              </div>
                              <div style={{ color: '#94a3b8', marginTop: 4 }}>
                                {b.doc_count} docs · {b.windows} win
                              </div>
                              <div style={{ marginTop: 3 }}>
                                ${b.actual_usd > 0 ? b.actual_usd.toFixed(4) : b.est_usd.toFixed(4)} · {b.cards_found} cards
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="card">
                        <div className="section-title">Temporal Workflow Event History</div>
                        <div className="events-log">
                          {activeRun.events.map((ev, i) => (
                            <div key={i}>
                              <span style={{ color: '#64748b' }}>{ev.ts}</span>{' '}
                              <span style={{ color: '#38bdf8' }}>{ev.type}</span>{' '}
                              <span>{ev.detail}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </>
                  )}
                </>
              )}

              {tab === 'manifest' && (
                <div className="card">
                  <div className="section-title">
                    <span>
                      Turn-0 Data Room Manifest {manifestData ? `(${manifestData.estimated_tokens} tokens, cache=${String(manifestData.from_cache)})` : ''}
                    </span>
                    <button className="btn" disabled={manifestLoading} onClick={() => loadManifest(true)}>
                      {manifestLoading ? 'Building...' : 'Refresh Manifest'}
                    </button>
                  </div>
                  {manifestData ? (
                    <pre className="manifest-pre">{manifestData.compact_markdown}</pre>
                  ) : (
                    <div style={{ color: '#94a3b8' }}>
                      {manifestLoading ? 'Generating manifest...' : 'Click Refresh Manifest to generate.'}
                    </div>
                  )}
                </div>
              )}

              {tab === 'rubric' && detail && (
                <div className="card">
                  <div className="section-title">
                    <span>Task Instructions & Criteria Preview (first {detail.criteria_preview.length} of {detail.criteria_count})</span>
                  </div>
                  <p style={{ color: '#cbd5e1', marginTop: 0 }}>{detail.instructions}</p>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Type</th>
                        <th>Criterion Title</th>
                        <th>Deliverable</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.criteria_preview.map((c) => (
                        <tr key={c.id}>
                          <td><code>{c.id}</code></td>
                          <td>
                            <span className={`badge ${c.kind === 'distractor' ? 'warn' : c.kind === 'issue' ? 'accent' : 'small'}`}>
                              {c.kind}
                            </span>
                          </td>
                          <td>{c.title}</td>
                          <td style={{ color: '#94a3b8' }}>{c.deliverables.join(', ')}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="content" style={{ color: '#94a3b8' }}>Loading tasks...</div>
        )}
      </main>
    </div>
  )
}

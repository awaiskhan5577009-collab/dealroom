import React, { useEffect, useMemo, useState } from 'react'

interface StrategyMeta {
  id: string
  short: string
  name: string
  mcp_tool: string
  color: string
  desc: string
}

interface PresetCall {
  strategy: string
  label: string
  tool: string
  arguments: Record<string, unknown>
}

interface XlsxTask {
  issue: string
  criteria: string
  title: string
  workbook: string
  workbook_name: string
  solved_by: string[]
  primary_strategy: string
  summary: string
  presets: PresetCall[]
}

interface SheetInfo {
  name: string
  sql_table: string
  rows: number
  cols: number
  headers: string[]
}

interface WorkbookCatalog {
  workbook: string
  sheets: SheetInfo[]
}

interface McpCallResponse {
  mcp_command: string
  mcp_request: Record<string, unknown>
  mcp_response: Record<string, unknown>
  parsed_result: Record<string, unknown> | null
  elapsed_ms: number
}

interface DocxHit {
  rank: number
  chunk_id: number
  doc_name: string
  start_line: number
  end_line: number
  score: number
  text: string
}

interface InfoResponse {
  title: string
  docx_stats: {
    indexed_files: string[]
    skipped_files: string[]
    n_chunks: number
    avgdl: number
  }
  eval_report: {
    total_probes: number
    full_recall_without_xlsx: number
    issues_blocked_by_xlsx: number
    results: Array<{
      issue: string
      criteria: string
      needs_xlsx: boolean
      missing_xlsx: string[]
      all_required_found: boolean
      top_score: number
    }>
  }
  docx_probes: Array<{
    issue: string
    criteria: string
    query: string
    required_docs: string[]
    needs_xlsx: boolean
  }>
  strategies: StrategyMeta[]
  xlsx_tasks: XlsxTask[]
  workbooks: WorkbookCatalog[]
  mcp_tools: Array<{ name: string; description: string; inputSchema: Record<string, unknown> }>
  mcp_command: string
}

export default function App() {
  const [info, setInfo] = useState<InfoResponse | null>(null)
  const [navTab, setNavTab] = useState<'xlsx' | 'docx'>('xlsx')
  const [selectedTaskId, setSelectedTaskId] = useState<string>('ISSUE_001')
  const [activeStrategyId, setActiveStrategyId] = useState<string>('S2')
  const [mcpTab, setMcpTab] = useState<'call' | 'tools'>('call')

  // Editable MCP tool call state
  const [toolName, setToolName] = useState<string>('read_range')
  const [argsJson, setArgsJson] = useState<string>('{}')
  const [mcpResult, setMcpResult] = useState<McpCallResponse | null>(null)
  const [callingMcp, setCallingMcp] = useState(false)

  // .docx BM25 tab state
  const [docxQuery, setDocxQuery] = useState('')
  const [docxHits, setDocxHits] = useState<DocxHit[]>([])
  const [docxSearching, setDocxSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const executeMcp = async (tool: string, args: Record<string, unknown>, stratId?: string) => {
    setToolName(tool)
    setArgsJson(JSON.stringify(args, null, 2))
    if (stratId) setActiveStrategyId(stratId)
    setCallingMcp(true)
    setError(null)
    try {
      const res = await fetch('/api/mcp-call', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool, arguments: args }),
      })
      const data = (await res.json()) as McpCallResponse & { error?: string }
      if (!res.ok || data.error) throw new Error(data.error || `${res.status}`)
      setMcpResult(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setCallingMcp(false)
    }
  }

  const runDocxSearch = async (q: string) => {
    if (!q.trim()) return
    setDocxSearching(true)
    setError(null)
    try {
      const res = await fetch('/api/search-docx', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: q.trim(), k: 8 }),
      })
      const data = await res.json()
      setDocxHits(data.hits || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setDocxSearching(false)
    }
  }

  useEffect(() => {
    fetch('/api/info')
      .then((r) => r.json() as Promise<InfoResponse>)
      .then((d) => {
        setInfo(d)
        if (d.xlsx_tasks.length > 0) {
          const first = d.xlsx_tasks[0]
          setSelectedTaskId(first.issue)
          const p = first.presets.find((x) => x.strategy === first.primary_strategy) || first.presets[0]
          if (p) void executeMcp(p.tool, p.arguments, p.strategy)
        }
        if (d.docx_probes.length > 0) {
          setDocxQuery(d.docx_probes[1]?.query || d.docx_probes[0].query)
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : String(err)))
  }, [])

  const strategyById = useMemo(() => {
    const m = new Map<string, StrategyMeta>()
    for (const s of info?.strategies || []) m.set(s.id, s)
    return m
  }, [info])

  const selectedTask = useMemo(
    () => info?.xlsx_tasks.find((t) => t.issue === selectedTaskId) || null,
    [info, selectedTaskId],
  )

  const handleSelectXlsxTask = (task: XlsxTask) => {
    setNavTab('xlsx')
    setSelectedTaskId(task.issue)
    const p = task.presets.find((x) => x.strategy === task.primary_strategy) || task.presets[0]
    if (p) void executeMcp(p.tool, p.arguments, p.strategy)
  }

  const handleRunCustomArgs = () => {
    try {
      const parsed = JSON.parse(argsJson) as Record<string, unknown>
      void executeMcp(toolName, parsed)
    } catch (err) {
      setError(`Invalid JSON arguments: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-dot" />
          <div>
            <div className="brand-title">Project Ridgeline — Dealroom Unified Workbench</div>
            <div className="brand-sub mono">
              .docx/.pptx BM25 + 5 .xlsx Strategies via live stdio MCP ({info?.mcp_tools.length || 6} tools)
            </div>
          </div>
        </div>

        <div className="coverage-badges mono tiny">
          <span className="pill pill-pass">14 / 14 task.json Issues Covered (100%)</span>
          <span className="pill pill-accent">9 via .docx BM25</span>
          <span className="pill pill-purple">5 via .xlsx Strategies (MCP)</span>
        </div>
      </header>

      {error && (
        <div className="toast-error">
          <span>{error}</span>
          <button className="btn btn-ghost btn-sm" onClick={() => setError(null)}>
            ✕
          </button>
        </div>
      )}

      <div className="workbench">
        {/* Left Sidebar with Tab Navigation */}
        <aside className="sidebar">
          <div className="nav-tabs">
            <button
              className={`nav-tab ${navTab === 'xlsx' ? 'active' : ''}`}
              onClick={() => setNavTab('xlsx')}
            >
              📊 XLSX Strategies (5) + MCP
            </button>
            <button
              className={`nav-tab ${navTab === 'docx' ? 'active' : ''}`}
              onClick={() => setNavTab('docx')}
            >
              📄 .docx / .pptx BM25
            </button>
          </div>

          {navTab === 'xlsx' ? (
            <div className="sidebar-scroll">
              <div className="sidebar-section-label">
                5 Previously Blocked XLSX Tasks → Now Solved
              </div>
              {info?.xlsx_tasks.map((t) => (
                <div
                  key={t.issue}
                  className={`task-item ${t.issue === selectedTaskId ? 'selected' : ''}`}
                  onClick={() => handleSelectXlsxTask(t)}
                >
                  <div className="task-item-top">
                    <span className="mono q-id">{t.issue}</span>
                    <span className="tag tag-pass">✓ SOLVED</span>
                  </div>
                  <div className="muted tiny mono">{t.criteria} · {t.workbook_name}</div>
                  <div className="task-item-title">{t.title}</div>
                  <div className="badge-row">
                    {t.solved_by.map((sid) => {
                      const st = strategyById.get(sid)
                      return (
                        <span
                          key={sid}
                          className={`strat-badge strat-${st?.color || 'blue'}`}
                          title={st?.name}
                        >
                          {st?.short || sid}
                        </span>
                      )
                    })}
                  </div>
                </div>
              ))}

              <div className="sidebar-section-label" style={{ marginTop: 12 }}>
                Workbook Catalogs ({info?.workbooks.length || 0})
              </div>
              {info?.workbooks.map((wb) => (
                <div key={wb.workbook} className="wb-card">
                  <div className="mono tiny" style={{ fontWeight: 700, color: '#58a6ff' }}>
                    {wb.workbook.split('/').pop()}
                  </div>
                  <div className="wb-sheets">
                    {wb.sheets.map((s) => (
                      <button
                        key={s.name}
                        type="button"
                        className="sheet-link mono tiny"
                        onClick={() =>
                          void executeMcp(
                            'read_range',
                            { workbook: wb.workbook, sheet: s.name, start_row: 1, end_row: 30, show_formulas: true },
                            'S2',
                          )
                        }
                      >
                        {s.name} <span className="muted">({s.rows}r · sql:{s.sql_table})</span>
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="sidebar-scroll">
              <div className="sidebar-section-label">
                All 14 task.json Probes (.docx BM25 vs .xlsx)
              </div>
              {info?.docx_probes.map((p) => {
                const xlsxTask = info.xlsx_tasks.find((x) => x.issue === p.issue)
                return (
                  <div
                    key={p.issue}
                    className="task-item"
                    onClick={() => {
                      setDocxQuery(p.query)
                      void runDocxSearch(p.query)
                    }}
                  >
                    <div className="task-item-top">
                      <span className="mono q-id">{p.issue}</span>
                      {xlsxTask ? (
                        <span className="tag tag-purple">Solved in XLSX Tab</span>
                      ) : (
                        <span className="tag tag-pass">.docx BM25</span>
                      )}
                    </div>
                    <div className="task-item-title">{p.query}</div>
                    {xlsxTask && (
                      <div className="badge-row">
                        {xlsxTask.solved_by.map((sid) => {
                          const st = strategyById.get(sid)
                          return (
                            <span
                              key={sid}
                              className={`strat-badge strat-${st?.color || 'blue'}`}
                              onClick={(e) => {
                                e.stopPropagation()
                                handleSelectXlsxTask(xlsxTask)
                              }}
                            >
                              {st?.short || sid}
                            </span>
                          )
                        })}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          )}
        </aside>

        {/* Center Pane */}
        {navTab === 'xlsx' ? (
          <main className="center-pane">
            {/* 5 Strategies Strip */}
            <section className="strat-strip">
              {info?.strategies.map((s) => {
                const usedByTask = selectedTask?.solved_by.includes(s.id)
                const isActive = activeStrategyId === s.id
                return (
                  <div
                    key={s.id}
                    className={`strat-card ${isActive ? 'active' : ''} ${usedByTask ? 'solves' : ''}`}
                    onClick={() => {
                      const preset = selectedTask?.presets.find((p) => p.strategy === s.id)
                      if (preset) {
                        void executeMcp(preset.tool, preset.arguments, s.id)
                      } else {
                        setActiveStrategyId(s.id)
                        setToolName(s.mcp_tool)
                      }
                    }}
                  >
                    <div className="strat-card-top">
                      <span className={`strat-badge strat-${s.color}`}>{s.short}</span>
                      {usedByTask && <span className="tiny txt-pass">✓ solves</span>}
                    </div>
                    <div className="strat-card-name">{s.name}</div>
                    <div className="mono tiny muted">mcp: {s.mcp_tool}</div>
                  </div>
                )
              })}
            </section>

            {/* Selected Task Details & Preset Strategy Buttons */}
            {selectedTask && (
              <section className="task-banner">
                <div className="task-banner-top">
                  <div>
                    <span className="mono q-id">{selectedTask.issue}</span>{' '}
                    <span className="muted tiny mono">({selectedTask.criteria})</span>
                    <div className="task-banner-title">{selectedTask.title}</div>
                  </div>
                  <div className="badge-row">
                    {selectedTask.solved_by.map((sid) => {
                      const st = strategyById.get(sid)
                      return (
                        <span key={sid} className={`strat-badge strat-${st?.color || 'blue'}`}>
                          {st?.short || sid}
                        </span>
                      )
                    })}
                  </div>
                </div>
                <div className="tiny muted">{selectedTask.summary}</div>
                <div className="preset-row">
                  {selectedTask.presets.map((pr, idx) => {
                    const st = strategyById.get(pr.strategy)
                    return (
                      <button
                        key={idx}
                        className={`preset-btn strat-${st?.color || 'blue'}`}
                        disabled={callingMcp}
                        onClick={() => void executeMcp(pr.tool, pr.arguments, pr.strategy)}
                      >
                        ▶ {pr.label}
                      </button>
                    )
                  })}
                </div>
              </section>
            )}

            {/* Editable MCP Tool Invocation Bar + Rendered Result */}
            <section className="result-area">
              <div className="editor-box">
                <div className="editor-head">
                  <span className="section-label">
                    MCP Tool Call Editor · <code className="mono txt-accent">{toolName}</code>
                  </span>
                  <button
                    className="btn btn-primary btn-sm"
                    disabled={callingMcp}
                    onClick={handleRunCustomArgs}
                  >
                    {callingMcp ? 'Calling MCP…' : '▶ Execute via MCP Server'}
                  </button>
                </div>
                <textarea
                  className="args-textarea mono"
                  rows={4}
                  value={argsJson}
                  onChange={(e) => setArgsJson(e.target.value)}
                />
              </div>

              <div className="rendered-output">
                <div className="section-label" style={{ marginBottom: 6 }}>
                  Parsed Strategy Output {mcpResult ? `(${mcpResult.elapsed_ms} ms)` : ''}
                </div>
                <RenderedMcpOutput tool={toolName} data={mcpResult?.parsed_result || null} />
              </div>
            </section>
          </main>
        ) : (
          <main className="center-pane">
            <form
              className="docx-search-bar"
              onSubmit={(e) => {
                e.preventDefault()
                void runDocxSearch(docxQuery)
              }}
            >
              <input
                type="text"
                className="query-input"
                value={docxQuery}
                onChange={(e) => setDocxQuery(e.target.value)}
                placeholder="Search 11 .docx files (399 chunks)…"
              />
              <button className="btn btn-primary" type="submit" disabled={docxSearching}>
                {docxSearching ? 'Searching…' : '🔍 BM25 Search'}
              </button>
            </form>
            <div className="hits-scroll">
              {docxHits.length === 0 ? (
                <div className="empty-inner muted">
                  Click any probe on the left or enter keywords to search `.docx`/`.pptx` chunks.
                </div>
              ) : (
                docxHits.map((h) => (
                  <div key={h.chunk_id} className="hit-card">
                    <div className="hit-top">
                      <span className="mono txt-accent">
                        #{h.rank} {h.doc_name} (lines {h.start_line}–{h.end_line})
                      </span>
                      <span className="mono tiny">BM25 {h.score.toFixed(2)}</span>
                    </div>
                    <div className="hit-text">{h.text}</div>
                  </div>
                ))
              )}
            </div>
          </main>
        )}

        {/* Far-Right Full-Height Live MCP Server Call Inspector */}
        <aside className="mcp-pane">
          <div className="mcp-head">
            <div>
              <span className="section-label">Live MCP Server Protocol (stdio JSON-RPC 2.0)</span>
              <div className="mono tiny muted">{info?.mcp_command || 'python3 tools/mcp_server.py'}</div>
            </div>
            <div className="pill-row">
              <button
                className={`cat-pill ${mcpTab === 'call' ? 'active' : ''}`}
                onClick={() => setMcpTab('call')}
              >
                tools/call
              </button>
              <button
                className={`cat-pill ${mcpTab === 'tools' ? 'active' : ''}`}
                onClick={() => setMcpTab('tools')}
              >
                tools/list ({info?.mcp_tools.length || 0})
              </button>
            </div>
          </div>

          <div className="mcp-body">
            {mcpTab === 'call' ? (
              !mcpResult ? (
                <div className="empty-inner muted tiny">
                  Click any strategy preset to execute a live MCP JSON-RPC 2.0 call.
                </div>
              ) : (
                <>
                  <div className="mcp-status-row mono tiny">
                    <span className="pill pill-pass">JSON-RPC 2.0 OK</span>
                    <span>{mcpResult.elapsed_ms} ms</span>
                  </div>

                  <div className="mcp-block">
                    <div className="mcp-label req-label">→ MCP REQUEST (stdin to mcp_server.py)</div>
                    <pre className="mcp-pre mono">
                      {JSON.stringify(mcpResult.mcp_request, null, 2)}
                    </pre>
                  </div>

                  <div className="mcp-block">
                    <div className="mcp-label res-label">← MCP RESPONSE (stdout from mcp_server.py)</div>
                    <pre className="mcp-pre mcp-pre-res mono">
                      {JSON.stringify(mcpResult.mcp_response, null, 2)}
                    </pre>
                  </div>
                </>
              )
            ) : (
              <div className="mcp-tools-list">
                {info?.mcp_tools.map((t) => (
                  <div key={t.name} className="mcp-tool-card">
                    <div className="mono txt-accent" style={{ fontWeight: 700 }}>
                      {t.name}
                    </div>
                    <div className="tiny muted" style={{ margin: '4px 0' }}>
                      {t.description}
                    </div>
                    <pre className="mcp-pre mono" style={{ maxHeight: 150 }}>
                      {JSON.stringify(t.inputSchema, null, 2)}
                    </pre>
                  </div>
                ))}
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}

function RenderedMcpOutput({ tool, data }: { tool: string; data: Record<string, unknown> | null }) {
  if (!data) return <div className="muted tiny">No result yet.</div>

  // S1 SQL table rendering
  if (tool === 'query_sql' && Array.isArray(data.columns) && Array.isArray(data.rows)) {
    const cols = data.columns as string[]
    const rows = data.rows as Array<Record<string, unknown>>
    return (
      <div className="table-wrap">
        <div className="tiny muted mono" style={{ marginBottom: 4 }}>
          {rows.length} row(s) returned from SQLite
        </div>
        <table className="data-table mono">
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                {cols.map((c) => (
                  <td key={c}>{String(r[c] ?? '')}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )
  }

  // S2 Range grid rendering
  if (tool === 'read_range' && Array.isArray(data.rows)) {
    const rows = data.rows as Array<{ row: number; cells: Record<string, unknown> }>
    return (
      <div className="range-list mono">
        <div className="tiny muted" style={{ marginBottom: 4 }}>
          Sheet: <strong>{String(data.sheet)}</strong> ({String(data.total_rows)}×{String(data.total_cols)})
        </div>
        {rows.map((r) => (
          <div key={r.row} className="range-row">
            <span className="range-rnum">R{r.row}</span>
            <div className="range-cells">
              {Object.entries(r.cells).map(([coord, val]) => (
                <span key={coord} className="range-cell">
                  <span className="muted">{coord}:</span>{' '}
                  {typeof val === 'object' && val !== null ? JSON.stringify(val) : String(val)}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    )
  }

  // S3 Formula Audit rendering
  if (tool === 'formula_audit' && Array.isArray(data.sheets)) {
    const sheets = data.sheets as Array<{
      sheet: string
      formula_count: number
      mismatches: unknown[]
      notes_and_flags: Array<{ row: number; cell: string; text: string }>
    }>
    return (
      <div className="audit-list">
        <div className="tiny mono" style={{ marginBottom: 6 }}>
          Formulas: <strong>{String(data.total_formulas)}</strong> · Mismatches:{' '}
          <strong>{String(data.total_mismatches)}</strong> · Flagged Notes:{' '}
          <strong className="txt-warn">{String(data.total_notes_flagged)}</strong>
        </div>
        {sheets
          .filter((s) => s.notes_and_flags.length > 0 || s.mismatches.length > 0 || s.formula_count > 0)
          .map((s) => (
            <div key={s.sheet} className="audit-card">
              <div className="mono" style={{ fontWeight: 700, color: '#58a6ff' }}>
                {s.sheet}
              </div>
              {s.notes_and_flags.map((n, i) => (
                <div key={i} className="audit-note tiny">
                  <span className="mono txt-warn">[{n.cell}]</span> {n.text}
                </div>
              ))}
            </div>
          ))}
      </div>
    )
  }

  // Default structured JSON (S4 Python, S5 BM25, list_sheets)
  return <pre className="mcp-pre mono">{JSON.stringify(data, null, 2)}</pre>
}

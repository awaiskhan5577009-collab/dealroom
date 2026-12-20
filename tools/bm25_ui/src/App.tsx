import React, { useEffect, useMemo, useState } from 'react'

interface TermInfo {
  term: string
  df: number
  idf: number
  in_corpus: boolean
}

interface MatchedTerm {
  term: string
  tf: number
  idf: number
  score: number
}

interface ChunkHit {
  rank: number
  chunk_id: number
  doc_name: string
  doc_type: string
  start_line: number
  end_line: number
  score: number
  matched_terms: MatchedTerm[]
  text: string
}

interface SearchResponse {
  query: string
  k: number
  ms: number
  terms: TermInfo[]
  hits: ChunkHit[]
}

interface Probe {
  issue: string
  criteria: string
  query: string
  required_docs: string[]
  needs_xlsx: boolean
}

interface EvalRow {
  issue: string
  criteria: string
  needs_xlsx: boolean
  missing_xlsx: string[]
  docx_required: string[]
  docx_found: string[]
  all_docx_found: boolean
  all_required_found: boolean
  top_docs: string[]
  top_score: number
}

interface Criterion {
  id: string
  title: string
  deliverables: string[]
  match_criteria: string
}

interface InfoResponse {
  title: string
  stats: {
    indexed_files: string[]
    skipped_files: string[]
    n_chunks: number
    avgdl: number
  }
  build_seconds: number
  k1: number
  b: number
  probes: Probe[]
  eval_report: {
    k: number
    total_probes: number
    full_recall_without_xlsx: number
    docx_only_issues_covered: number
    issues_blocked_by_xlsx: number
    results: EvalRow[]
  }
  criteria: Criterion[]
}

function escapeRegExp(s: string) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function Highlight({ text, terms }: { text: string; terms: string[] }) {
  const clean = terms.filter((t) => t.length >= 2)
  if (!clean.length) return <>{text}</>
  const rx = new RegExp(`(${clean.map(escapeRegExp).join('|')})`, 'gi')
  const parts = text.split(rx)
  const lower = new Set(clean.map((t) => t.toLowerCase()))
  return (
    <>
      {parts.map((p, i) =>
        lower.has(p.toLowerCase()) ? (
          <mark key={i} className="hl">
            {p}
          </mark>
        ) : (
          <React.Fragment key={i}>{p}</React.Fragment>
        ),
      )}
    </>
  )
}

export default function App() {
  const [info, setInfo] = useState<InfoResponse | null>(null)
  const [sidebarTab, setSidebarTab] = useState<'issues' | 'criteria'>('issues')
  const [query, setQuery] = useState('')
  const [topK, setTopK] = useState(8)
  const [docFilter, setDocFilter] = useState('')
  const [activeIssue, setActiveIssue] = useState<string | null>(null)
  const [result, setResult] = useState<SearchResponse | null>(null)
  const [selectedHit, setSelectedHit] = useState<ChunkHit | null>(null)
  const [searching, setSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const runSearch = async (q: string, k = topK, df = docFilter) => {
    const trimmed = q.trim()
    if (!trimmed) return
    setSearching(true)
    setError(null)
    try {
      const res = await fetch('/api/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: trimmed, k, doc_filter: df || null }),
      })
      if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
      const data = (await res.json()) as SearchResponse
      setResult(data)
      setSelectedHit(data.hits[0] || null)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setSearching(false)
    }
  }

  useEffect(() => {
    fetch('/api/info')
      .then((r) => r.json() as Promise<InfoResponse>)
      .then((d) => {
        setInfo(d)
        if (d.probes.length > 0) {
          setActiveIssue(d.probes[0].issue)
          setQuery(d.probes[0].query)
          void runSearch(d.probes[0].query, 8, '')
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : String(err)))
  }, [])

  const evalByIssue = useMemo(() => {
    const m = new Map<string, EvalRow>()
    for (const r of info?.eval_report.results || []) m.set(r.issue, r)
    return m
  }, [info])

  const activeEval = activeIssue ? evalByIssue.get(activeIssue) || null : null
  const activeProbe = useMemo(
    () => info?.probes.find((p) => p.issue === activeIssue) || null,
    [info, activeIssue],
  )
  const highlightTerms = useMemo(
    () => (result ? result.terms.filter((t) => t.in_corpus).map((t) => t.term) : []),
    [result],
  )
  const maxScore = result && result.hits.length > 0 ? Math.max(...result.hits.map((h) => h.score), 0.001) : 1

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-dot" />
          <div>
            <div className="brand-title">Dealroom BM25 Search</div>
            <div className="brand-sub mono">
              {info
                ? `${info.stats.indexed_files.length} .docx/.pptx → ${info.stats.n_chunks} chunks · skipped ${info.stats.skipped_files.length} .xlsx`
                : 'Loading BM25 index…'}
            </div>
          </div>
        </div>

        <form
          className="search-bar"
          onSubmit={(e) => {
            e.preventDefault()
            void runSearch(query, topK, docFilter)
          }}
        >
          <input
            type="text"
            className="query-input"
            placeholder="Search Project Ridgeline .docx / .pptx…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <select
            className="doc-select"
            value={docFilter}
            onChange={(e) => {
              setDocFilter(e.target.value)
              void runSearch(query, topK, e.target.value)
            }}
          >
            <option value="">All 11 .docx/.pptx</option>
            {info?.stats.indexed_files.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
          <label className="topk-box">
            <span className="muted tiny">Top-K</span>
            <input
              type="number"
              min={1}
              max={40}
              value={topK}
              onChange={(e) => setTopK(Math.max(1, Math.min(40, Number(e.target.value) || 8)))}
            />
          </label>
          <button className="btn btn-primary" type="submit" disabled={searching || !query.trim()}>
            {searching ? 'Searching…' : '🔍 BM25 Search'}
          </button>
        </form>
      </header>

      {info && (
        <div className="coverage-strip mono tiny">
          <span>
            <strong>task.json Coverage (docx/pptx only, Top-8):</strong>{' '}
            <span className="txt-pass">{info.eval_report.full_recall_without_xlsx}/{info.eval_report.total_probes}</span>{' '}
            issues have all required docs in Top-8 ·{' '}
            <span className="txt-warn">{info.eval_report.issues_blocked_by_xlsx}</span> issues blocked by excluded{' '}
            <code>.xlsx</code> ({info.stats.skipped_files.join(', ')})
          </span>
          <span className="muted">
            k1={info.k1} · b={info.b} · avgdl={info.stats.avgdl}
          </span>
        </div>
      )}

      {error && <div className="toast-error">{error}</div>}

      <div className="workbench">
        {/* Left Sidebar: Issues & Criteria */}
        <aside className="sidebar">
          <div className="sidebar-head">
            <div className="pill-row">
              <button
                className={`cat-pill ${sidebarTab === 'issues' ? 'active' : ''}`}
                onClick={() => setSidebarTab('issues')}
              >
                Issues ({info?.probes.length || 0})
              </button>
              <button
                className={`cat-pill ${sidebarTab === 'criteria' ? 'active' : ''}`}
                onClick={() => setSidebarTab('criteria')}
              >
                All Criteria ({info?.criteria.length || 0})
              </button>
            </div>
          </div>

          <div className="sidebar-list">
            {sidebarTab === 'issues'
              ? info?.probes.map((p) => {
                  const ev = evalByIssue.get(p.issue)
                  const badge = ev?.all_required_found
                    ? { txt: 'SOLVABLE', cls: 'tag-pass' }
                    : ev?.needs_xlsx
                      ? { txt: 'NEEDS XLSX', cls: 'tag-warn' }
                      : { txt: '2-HOP', cls: 'tag-accent' }
                  return (
                    <div
                      key={p.issue}
                      className={`list-item ${activeIssue === p.issue ? 'selected' : ''}`}
                      onClick={() => {
                        setActiveIssue(p.issue)
                        setQuery(p.query)
                        void runSearch(p.query, topK, docFilter)
                      }}
                    >
                      <div className="list-item-top">
                        <span className="mono q-id">{p.issue}</span>
                        <span className={`tag ${badge.cls}`}>{badge.txt}</span>
                      </div>
                      <div className="muted tiny mono">{p.criteria}</div>
                      <div className="list-item-text">{p.query}</div>
                    </div>
                  )
                })
              : info?.criteria.map((c) => (
                  <div
                    key={c.id}
                    className="list-item"
                    onClick={() => {
                      setActiveIssue(null)
                      setQuery(c.title)
                      void runSearch(c.title, topK, docFilter)
                    }}
                  >
                    <div className="list-item-top">
                      <span className="mono q-id">{c.id}</span>
                    </div>
                    <div className="list-item-text">{c.title}</div>
                  </div>
                ))}
          </div>
        </aside>

        {/* Center: Terms + Top-K Chunks */}
        <main className="center-pane">
          {result && (
            <div className="terms-bar">
              <div className="terms-head">
                <span className="section-label">
                  Tokenized BM25 Terms ({result.terms.length}) · {result.ms}ms
                </span>
                <span className="muted tiny">
                  Showing Top-{result.k} of {info?.stats.n_chunks} chunks
                </span>
              </div>
              <div className="terms-grid">
                {result.terms.map((t) => (
                  <span
                    key={t.term}
                    className={`term-chip mono ${t.in_corpus ? 'term-hit' : 'term-miss'}`}
                  >
                    <strong>{t.term}</strong>
                    <span className="muted tiny">
                      {t.in_corpus ? `IDF ${t.idf.toFixed(2)} · df ${t.df}` : 'OOV'}
                    </span>
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="hits-scroll">
            {!result || result.hits.length === 0 ? (
              <div className="empty-inner muted">No matching chunks found.</div>
            ) : (
              result.hits.map((hit) => {
                const pct = Math.max(4, Math.round((hit.score / maxScore) * 100))
                const isReq = activeProbe?.required_docs.includes(hit.doc_name)
                return (
                  <div
                    key={hit.chunk_id}
                    className={`hit-card ${selectedHit?.chunk_id === hit.chunk_id ? 'selected' : ''} ${
                      isReq ? 'is-req' : ''
                    }`}
                    onClick={() => setSelectedHit(hit)}
                  >
                    <div className="hit-top">
                      <div className="hit-left">
                        <span className="mono muted">#{hit.rank}</span>
                        <span className="doc-name mono">{hit.doc_name}</span>
                        <span className="tag mono">
                          lines {hit.start_line}–{hit.end_line}
                        </span>
                        {isReq && <span className="tag tag-pass">★ REQUIRED DOC</span>}
                      </div>
                      <div className="score-wrap">
                        <div className="score-bar-bg">
                          <div className="score-bar-fill" style={{ width: `${pct}%` }} />
                        </div>
                        <span className="mono score-num">{hit.score.toFixed(2)}</span>
                      </div>
                    </div>

                    <div className="contrib-row">
                      {hit.matched_terms.slice(0, 10).map((m) => (
                        <span key={m.term} className="contrib-chip mono">
                          {m.term} <span className="muted">×{m.tf}</span>{' '}
                          <span className="txt-accent">+{m.score.toFixed(2)}</span>
                        </span>
                      ))}
                    </div>

                    <div className="hit-snippet">
                      <Highlight
                        text={hit.text.slice(0, 280) + (hit.text.length > 280 ? '…' : '')}
                        terms={highlightTerms}
                      />
                    </div>
                  </div>
                )
              })
            )}
          </div>
        </main>

        {/* Right: Issue Verdict + Full Chunk Inspector */}
        <aside className="right-pane">
          {activeEval && (
            <div className="verdict-card">
              <div className="verdict-top">
                <strong className="mono">{activeEval.issue}</strong>
                <span className="muted tiny mono">{activeEval.criteria}</span>
              </div>
              <div className="tiny">
                Required <code>.docx</code>:{' '}
                <span className="mono">
                  {activeEval.docx_found.length}/{activeEval.docx_required.length} hit
                </span>{' '}
                ({activeEval.docx_required.join(', ')})
              </div>
              {activeEval.missing_xlsx.length > 0 && (
                <div className="xlsx-warn tiny">
                  Blocked by excluded spreadsheet: <code className="mono">{activeEval.missing_xlsx.join(', ')}</code>{' '}
                  — use <code>tools/xlsx_tools.py</code> (SQL / <code>read_range</code>) for this half.
                </div>
              )}
            </div>
          )}

          <div className="chunk-viewer">
            <div className="section-label" style={{ marginBottom: 8 }}>
              Chunk Inspector
            </div>
            {!selectedHit ? (
              <div className="muted tiny">Click any Top-K chunk to inspect full text.</div>
            ) : (
              <>
                <div className="chunk-meta mono tiny">
                  <strong>{selectedHit.doc_name}</strong> · lines {selectedHit.start_line}–{selectedHit.end_line} · BM25{' '}
                  {selectedHit.score.toFixed(4)}
                </div>
                <div className="chunk-body">
                  <Highlight text={selectedHit.text} terms={highlightTerms} />
                </div>
              </>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}

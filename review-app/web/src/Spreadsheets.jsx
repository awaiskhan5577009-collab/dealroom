import { useEffect, useMemo, useState } from 'react'
import { useJson, fmt } from './api.js'
import ForceGraph from './ForceGraph.jsx'

const STATUS = { ok: 'Agrees with the number beside it', differs: 'Differs from the number beside it', computed: 'Computed, nothing to compare', unsupported: 'Not evaluated', text: 'Description, not a formula', error: 'Error when computed' }
const cell = v => (v == null ? '' : typeof v === 'boolean' ? (v ? 'TRUE' : 'FALSE') : typeof v === 'number' ? v.toLocaleString(undefined, { maximumFractionDigits: 6 }) : String(v))
const XCONF = { exact: 'Found: the section or schedule heading', file: 'Found: a schedule file', self: 'This workbook is that schedule', document: 'Document found, section not found', sheet: 'A sheet of this workbook', none: 'Not found' }
const isFormula = v => typeof v === 'string' && v.startsWith('=') && v.length > 1

export default function Spreadsheets({ deal, setDeal }) {
  const [text, setText] = useState('')
  const [q, setQ] = useState('')
  const [page, setPage] = useState(0)
  const [pick, setPick] = useState(null)          // { doc, idx }
  const url = q ? `/api/sheets/search?${new URLSearchParams({ q, deal, page })}` : null
  const { data, error } = useJson(url)
  useEffect(() => { setPick(null) }, [url])
  const stats = useJson('/api/sheets/stats?deal=')
  const allDeals = (stats.data?.deals ?? []).map(x => x.deal).sort()
  const hits = data?.hits ?? []
  const hit = pick ? hits.find(h => h.doc === pick.doc && h.idx === pick.idx) : hits[0]
  const pages = data?.matching ? Math.ceil(data.matching / 20) : 0
  const current = pick ?? (hit ? { doc: hit.doc, idx: hit.idx } : null)

  return (
    <main className="review">
      <form className="bar" role="search" onSubmit={e => { e.preventDefault(); setQ(text.trim()); setPage(0) }}>
        <input aria-label="Search the spreadsheets" autoFocus size={44} placeholder='Search sheets and rows, e.g. dissenting shares  or  "Reconciliation"  or  HO-14327' value={text} onChange={e => setText(e.target.value)} />
        <button type="submit">Search</button>
        <select aria-label="Deal" value={deal} onChange={e => { setDeal(e.target.value); setPage(0) }}>
          <option value="">{data?.hits ? `Deal: all (${fmt(data.total)})` : 'Deal: all'}</option>
          {allDeals.map(k => <option key={k} value={k}>{k}{data?.hits ? ` (${fmt(data.deals?.[k] ?? 0)})` : ''}</option>)}
        </select>
        {data?.hits && <span className="muted">{fmt(data.matching)} sheets, best match first (BM25: sheet name ×10, headers ×5, rows ×1)</span>}
      </form>
      {!q && <p className="note">Searches 8,795 workbooks sheet by sheet. A hit is one sheet with its matching rows, not a whole workbook. Each row is indexed as “column header: value”, so a search for <code>Shares: 1386412</code> or “dissenting shares” lands on the right row. The same words as the document search apply: words are ANDed, "quotes" for a phrase, <code>OR</code>, <code>-word</code>, <code>prefix*</code>.</p>}
      {error && <p className="empty">Could not search: {error}</p>}
      {data?.error && <p className="empty">{data.error}</p>}
      {data?.hits && !hits.length && <p className="empty">No sheets match.</p>}
      {hits.length > 0 && (
        <div className="panes risk">
          <ul className="leads results" style={{ width: '32%' }}>
            {hits.map(h => (
              <li key={h.id}>
                <button className={current && h.doc === current.doc && h.idx === current.idx ? 'on' : ''} onClick={() => setPick({ doc: h.doc, idx: h.idx })}>
                  <b>{h.sheet}</b>
                  <small>{h.workbook} · {h.deal}</small>
                  <small>{fmt(h.rows)} rows × {fmt(h.cols)} columns · {fmt(h.count)} matching {h.count === 1 ? 'row' : 'rows'}{h.formulas ? ` · ${fmt(h.formulas)} formulas` : ''}</small>
                  <span className="snip" dangerouslySetInnerHTML={{ __html: h.snippet }} />
                </button>
              </li>
            ))}
            <li className="pager">
              <button disabled={page === 0} onClick={() => setPage(page - 1)}>◀ Prev</button>
              <span className="muted"> page {page + 1} of {fmt(pages)} </span>
              <button disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>Next ▶</button>
            </li>
          </ul>
          {current && <SheetView key={`${current.doc}`} doc={current.doc} idx={current.idx} q={q} onOpen={idx => setPick({ doc: current.doc, idx })} />}
        </div>
      )}
    </main>
  )
}

function SheetView({ doc, idx, q, onOpen }) {
  const { data: s, error } = useJson(`/api/sheets/sheet?${new URLSearchParams({ doc, idx, q })}`)
  const [view, setView] = useState('rows')
  const [status, setStatus] = useState('')
  const [row, setRow] = useState(null)
  const [xfilter, setXfilter] = useState('')
  const [xpick, setXpick] = useState(null)
  useEffect(() => { setRow(null); setXpick(null); setXfilter('') }, [idx])
  const xr = useJson(view === 'xrefs' ? `/api/sheets/xrefs?${new URLSearchParams({ doc, idx })}` : null)
  const related = useJson(row ? `/api/sheets/related?${new URLSearchParams({ doc, idx, row })}` : null)
  const [preview, setPreview] = useState(null)
  const graph = useMemo(() => s && ({
    nodes: s.sheets.map(x => ({ id: `s${x.idx}`, type: 'Sheet', label: x.name, documents: x.rows, current: x.idx === s.idx })),
    edges: s.edges.map(e => ({ s: `s${e.src}`, t: `s${e.dst}`, rel: e.kind, n: e.n })),
  }), [s])
  const [node, setNode] = useState(null)
  if (error) return <section className="pane"><p className="empty">Could not load: {error}</p></section>
  if (!s) return <section className="pane"><p className="empty">Loading…</p></section>

  const counts = s.formula_counts
  const formulas = s.formulas.filter(f => !status || f.status === status)
  const Grid = ({ rows, hl }) => (
    <div className="members" style={{ maxHeight: 'none', overflow: 'auto', flex: 1 }}>
      <table>
        <thead><tr><th className="num">#</th>{s.headers.map((h, i) => <th key={i}>{h}</th>)}</tr></thead>
        <tbody>
          {rows.map(r => (
            <tr key={r.r} onClick={() => { setRow(r.r); setView('related') }} style={{ cursor: 'pointer', background: row === r.r ? 'color-mix(in srgb, var(--accent) 14%, transparent)' : undefined }} title="Click to find this row in the other documents">
              <td className="num muted">{r.r}</td>
              {r.cells.map((v, i) => <td key={i} className={typeof v === 'number' ? 'num' : ''} style={isFormula(v) ? { fontFamily: 'ui-monospace, monospace', fontSize: 11 } : undefined}>{cell(v)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )

  return (
    <section className="pane" style={{ flex: 1 }}>
      <div className="bar">
        <b style={{ whiteSpace: 'normal' }}>{s.name}</b>
        <span className="muted">{fmt(s.total_rows)} rows × {fmt(s.total_cols)} columns{s.total_cols > s.headers.length ? ` (first ${s.headers.length} shown)` : ''}</span>
        {[['rows', 'Rows'], ['formulas', `Formulas (${fmt(s.formulas.length)})`], ['graph', 'Workbook graph'], ['xrefs', `Cross-references (${s.sheets.find(x => x.idx === s.idx)?.xrefs ?? 0})`], ['related', 'Related documents']].map(([k, l]) => <button key={k} className={view === k ? 'on' : ''} onClick={() => setView(k)}>{l}</button>)}
      </div>
      <div className="bar" aria-label="Sheets in this workbook">
        <span className="muted">Sheets:</span>
        {s.sheets.map(x => <button key={x.idx} className={x.idx === s.idx ? 'on' : ''} onClick={() => onOpen(x.idx)} title={`${x.rows} rows${x.formulas ? `, ${x.formulas} formulas` : ''}`}>{x.name}{x.formulas ? ' ƒ' : ''}</button>)}
      </div>
      {view === 'rows' && (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          {q && <p className="note">{s.matched_total ? `${fmt(s.matched_total)} rows in this sheet match “${q}”${s.matched_total > s.matched.length ? ` (first ${s.matched.length})` : ''}:` : `No row in this sheet matches “${q}” (the sheet name or headers did).`}</p>}
          {s.matched.length > 0 && <div style={{ maxHeight: '34%', display: 'flex' }}><Grid rows={s.matched} /></div>}
          <p className="note">{s.matched.length ? 'The sheet from the top:' : 'The sheet from the top (formulas written as text are in monospace):'} click a row to find it in the other documents.</p>
          <Grid rows={s.rows} />
        </div>
      )}
      {view === 'formulas' && (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          <div className="bar">
            <button className={!status ? 'on' : ''} onClick={() => setStatus('')}>All ({s.formulas.length})</button>
            {Object.keys(STATUS).filter(k => counts[k]).map(k => <button key={k} className={status === k ? 'on' : ''} onClick={() => setStatus(k)}>{STATUS[k]} ({counts[k]})</button>)}
          </div>
          <p className="note">The formulas are text in the cells. Each was computed from the values stored in this workbook. A number is compared only where the formula sits in a “Formula / Source” column. “Differs” can mean an error in the workbook or that the sheet holds only a sample of the rows the formula covers; it is a lead, not a finding.</p>
          {!s.formulas.length ? <p className="empty">This sheet has no formulas.</p> : (
            <div className="members" style={{ maxHeight: 'none', overflow: 'auto', flex: 1 }}>
              <table>
                <thead><tr><th>Cell</th><th>Formula</th><th>Computed</th><th>Stated beside it</th><th>Result</th></tr></thead>
                <tbody>{formulas.map(f => (
                  <tr key={f.cell}>
                    <td>{f.cell}</td><td><code style={{ fontSize: 11, wordBreak: 'break-all' }}>{f.text}</code></td>
                    <td>{['unsupported', 'error'].includes(f.status) ? <span className="muted">{f.result}</span> : f.result}</td><td>{f.against}</td>
                    <td><span className="badge" style={f.status === 'differs' ? { color: '#d03b3b', borderColor: '#d03b3b' } : undefined}>{STATUS[f.status]}</span></td>
                  </tr>))}</tbody>
              </table>
            </div>
          )}
        </div>
      )}
      {view === 'graph' && (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          <div className="legend"><span><i style={{ background: 'var(--ink)' }} />This sheet</span><span><i style={{ background: 'var(--s1)' }} />Other sheet</span><span><b className="lk bad" />Formula refers to another sheet</span><span><b className="lk" />“Related Tab” column names it</span></div>
          <p className="note">Each line joins a sheet to one it refers to. {s.edges.length ? '' : 'No sheet in this workbook refers to another.'} Click a sheet, then open it.</p>
          <div style={{ flex: 1, minHeight: 280 }}>
            <ForceGraph data={graph} selected={node} onSelect={setNode} fill={n => (n.current ? 'var(--ink)' : 'var(--s1)')} edgeClass={l => (l.rel === 'formula' ? 'e bad' : 'e consent')} />
          </div>
          {node && <div className="detail"><b>{graph.nodes.find(n => n.id === node)?.label}</b> <button onClick={() => onOpen(Number(node.slice(1)))}>Open this sheet</button></div>}
        </div>
      )}
      {view === 'xrefs' && (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          {xr.error ? <p className="empty">Could not load: {xr.error}</p> : !xr.data ? <p className="empty">Loading…</p> : !xr.data.length ? <p className="empty">No cross-references (Section, Schedule, Exhibit or a named agreement) in this sheet’s cells.</p> : (() => {
            const counts = xr.data.reduce((m, x) => ({ ...m, [x.confidence]: (m[x.confidence] || 0) + 1 }), {})
            const shown = xr.data.filter(x => !xfilter || x.confidence === xfilter)
            const sel = xpick != null ? xr.data[xpick] : null
            return (
              <>
                <div className="bar">
                  <button className={!xfilter ? 'on' : ''} onClick={() => setXfilter('')}>All ({xr.data.length})</button>
                  {Object.keys(XCONF).filter(k => counts[k]).map(k => <button key={k} className={xfilter === k ? 'on' : ''} onClick={() => setXfilter(k)}>{XCONF[k]} ({counts[k]})</button>)}
                </div>
                <p className="note">Each reference written in a cell, linked to the document it cites in the same deal. The workbook’s parent agreement is used when a cell says only “Section 2.1(b)”. Click a row to open the target at the cited heading.</p>
                <div className="members" style={{ maxHeight: sel ? '38%' : 'none', flex: sel ? undefined : 1, overflow: 'auto' }}>
                  <table>
                    <thead><tr><th>Cell</th><th>Reference</th><th>Goes to</th><th>How sure</th></tr></thead>
                    <tbody>{shown.map(x => (
                      <tr key={`${x.cell}|${x.ref}`} onClick={() => setXpick(xr.data.indexOf(x))} style={{ cursor: 'pointer', background: sel === x ? 'color-mix(in srgb, var(--accent) 14%, transparent)' : undefined }}>
                        <td>{x.cell}</td><td><b>{x.ref}</b></td>
                        <td>{x.target_sheet != null && x.kind === 'sheet' ? <>sheet “{s.sheets.find(t => t.idx === x.target_sheet)?.name}”</> : x.target_name ? <>{x.target_name}{x.target_line ? <span className="muted"> · line {x.target_line}: {x.target_heading}</span> : null}</> : <span className="muted">{x.note || '—'}</span>}</td>
                        <td><span className="badge">{XCONF[x.confidence]}</span>{x.note && x.target_name ? <span className="muted"> {x.note}</span> : null}</td>
                      </tr>))}</tbody>
                  </table>
                </div>
                {sel && (sel.kind === 'sheet' ? <p className="note"><button onClick={() => onOpen(sel.target_sheet)}>Open that sheet</button></p>
                  : sel.target_doc != null ? <iframe key={`${sel.target_doc}|${sel.preview_q}`} title="Cited document" sandbox="allow-same-origin" src={`/view/${sel.target_doc}?${new URLSearchParams(sel.preview_q ? { q: sel.preview_q } : {})}`} style={{ flex: 1, minHeight: 240, border: '1px solid var(--line)', borderRadius: 6 }} />
                    : <p className="note">No document found for “{sel.ref}”{sel.note ? `: ${sel.note}` : ''}.</p>)}
              </>
            )
          })()}
        </div>
      )}
      {view === 'related' && (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0, overflow: 'auto' }}>
          {!row ? <p className="empty">Click a row in the Rows tab. Reference numbers, large numbers and company names in it are looked up in the other documents of the same deal.</p> : related.error ? <p className="empty">Could not load: {related.error}</p> : !related.data ? <p className="empty">Searching…</p> : (
            <div style={{ padding: '0 12px' }}>
              <p className="muted">Row {row} of “{s.name}”. {related.data.length ? '' : 'Nothing in it appears in another document of this deal.'}</p>
              {related.data.map(t => (
                <div key={t.token}>
                  <h3 style={{ margin: '8px 0 2px' }}>{t.token} <span className="badge">{fmt(t.documents)} {t.documents === 1 ? 'document' : 'documents'}</span></h3>
                  <ul className="edges">{t.found.map(f => <li key={f.id}><button className={preview?.id === f.id && preview.token === t.token ? 'on' : ''} onClick={() => setPreview({ id: f.id, token: t.token })}>{f.name}</button> <span className="badge">{f.type}</span><br /><span className="snip" dangerouslySetInnerHTML={{ __html: f.snippet }} /></li>)}</ul>
                </div>
              ))}
              {preview && <iframe key={`${preview.id}${preview.token}`} title="Document" sandbox="allow-same-origin" src={`/view/${preview.id}?${new URLSearchParams({ q: preview.token })}`} style={{ width: '100%', height: 380, border: '1px solid var(--line)', borderRadius: 6 }} />}
            </div>
          )}
        </div>
      )}
    </section>
  )
}

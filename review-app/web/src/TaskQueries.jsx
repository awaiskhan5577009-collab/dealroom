import { useCallback, useEffect, useState } from 'react'
import { fmt } from './api.js'

// The queries of a deal's task.json, answered one recorded step at a time (pipeline/query_agent.py). Nothing runs until a Run button is pressed.
const DEAL = 'aerospace-vertical-integration'
const SUFF = { yes: 'Data sufficient', partial: 'Partly sufficient', no: 'Not sufficient' }
const BRAINS = { extractive: 'Extractive (no model, free, stays on this computer)', glm: 'GLM 5.3 free (sends document text to OpenRouter)' }

// Fetch a URL, and again every 1.5 s while `live`, keeping the last data on screen.
function usePoll(url, live, version) {
  const [state, setState] = useState({})
  useEffect(() => {
    if (!url) { setState({}); return }
    let on = true, timer
    const get = () => fetch(url).then(r => { if (!r.ok) throw new Error(r.status === 404 ? 'not found' : `HTTP ${r.status}`); return r.json() })
      .then(data => on && setState({ url, data })).catch(e => on && setState({ url, error: e.message }))
      .finally(() => { if (on && live) timer = setTimeout(get, 1500) })
    get()
    return () => { on = false; clearTimeout(timer) }
  }, [url, live, version])
  return state.url === url ? state : {}
}

const post = (path, body) => fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(r => r.json())

export default function TaskQueries() {
  const [view, setView] = useState('queries')
  const [pick, setPick] = useState(null)
  const [filter, setFilter] = useState('')
  const [only, setOnly] = useState('')
  const [brain, setBrain] = useState('extractive')
  const [running, setRunning] = useState(false)
  const [version, setVersion] = useState(0)
  const [note, setNote] = useState('')
  const [preview, setPreview] = useState(null)
  const [summary, setSummary] = useState(null)
  const list = usePoll(`/api/queries?deal=${DEAL}`, running, version)
  const q = list.data?.queries ?? []
  const runner = list.data?.runner
  const current = pick ?? q[0]?.id
  const trace = usePoll(current ? `/api/queries/trace?${new URLSearchParams({ deal: DEAL, id: current })}` : null, running, version)
  useEffect(() => { if (runner) setRunning(runner.running) }, [runner])

  const run = async ids => {
    setNote('')
    const r = await post('/api/queries/run', { deal: DEAL, ids, brain })
    if (r.error) setNote(r.error); else { setRunning(true); setVersion(v => v + 1) }
  }
  const stop = () => post('/api/queries/stop', {}).then(() => setVersion(v => v + 1))
  const openSummary = useCallback(name => fetch(`/api/queries/summary?${new URLSearchParams({ deal: DEAL, name })}`).then(r => r.json()).then(d => setSummary({ name, d })), [])
  const choose = id => { setPick(id); setView('queries'); setPreview(null); setSummary(null) }

  if (list.error) return <p className="empty">Could not load: {list.error}</p>
  if (!list.data) return <p className="empty">Loading…</p>
  const counts = q.reduce((m, x) => ({ ...m, [x.status]: (m[x.status] || 0) + 1 }), {})
  const shown = q.filter(x => (!only || x.status === only) && (!filter || `${x.id} ${x.title}`.toLowerCase().includes(filter.toLowerCase())))
  const next = shown.filter(x => x.status === 'not run').slice(0, 5).map(x => x.id)

  return (
    <main className="review">
      <div className="bar">
        <b>{DEAL}</b>
        {[['queries', `Queries (${fmt(q.length)})`], ['folder', 'Data folder'], ['task', 'Task']].map(([k, l]) => <button key={k} className={view === k ? 'on' : ''} onClick={() => setView(k)}>{l}</button>)}
        <select aria-label="How to run" value={brain} onChange={e => setBrain(e.target.value)}>{Object.entries(BRAINS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
        <button onClick={() => run([current])} disabled={!current || running}>Run this query</button>
        <button onClick={() => run(next)} disabled={!next.length || running}>Run next {next.length}</button>
        <button onClick={stop} disabled={!running}>Stop</button>
        <span className="muted">{running ? `running ${runner?.current?.id ?? ''}${runner?.queued ? `, ${runner.queued} waiting` : ''}` : 'nothing is running'}</span>
      </div>
      <p className="note">
        {brain === 'glm' ? `GLM uses one request per step, up to ${runner?.max_hops} per query, against 50 free requests a day.${runner?.model_key_set ? '' : ' OPEN_ROUTER_KEY is not set for this server, so it cannot run.'}`
          : 'Extractive mode searches and reads, and quotes sentences that share the query’s words. It cannot judge whether they answer the query, so it never says “answered”.'}
        {note && <b> {note}</b>}
      </p>
      {view === 'task' && <div style={{ padding: '0 14px', overflow: 'auto' }}><h3>{list.data.title}</h3><p style={{ whiteSpace: 'pre-wrap' }}>{list.data.instructions}</p>
        <p className="muted">The queries are the titles of the task’s {fmt(q.length)} grading criteria. Their grading text holds the expected answers, so the search never reads it.</p></div>}
      {view === 'folder' && <Folder version={version} running={running} openSummary={openSummary} summary={summary} preview={preview} setPreview={setPreview} />}
      {view === 'queries' && (
        <div className="panes risk">
          <div style={{ width: '32%', minWidth: 250, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
            <div className="bar">
              <input type="search" aria-label="Filter queries" placeholder="Filter queries" value={filter} onChange={e => setFilter(e.target.value)} />
              <select aria-label="Status" value={only} onChange={e => setOnly(e.target.value)}>
                <option value="">All</option>
                {Object.entries(counts).map(([k, n]) => <option key={k} value={k}>{k} ({fmt(n)})</option>)}
              </select>
            </div>
            <ul className="leads" style={{ width: 'auto', flex: 1 }}>
              {shown.map(x => (
                <li key={x.id}><button className={x.id === current ? 'on' : ''} onClick={() => choose(x.id)}>
                  <b>{x.id} · {x.title}</b>
                  <small>{x.status}{x.sufficient ? ` · ${SUFF[x.sufficient]}` : ''}{x.hops != null ? ` · ${x.hops} steps` : ''}</small></button></li>
              ))}
            </ul>
          </div>
          <section className="pane" style={{ flex: 1, minWidth: 0, overflow: 'auto' }}>
            <Trace t={trace.data} query={q.find(x => x.id === current)} openSummary={openSummary} summary={summary} preview={preview} setPreview={setPreview} />
          </section>
        </div>
      )}
    </main>
  )
}

function Summary({ summary }) {
  if (!summary) return null
  return (
    <div style={{ border: '1px solid var(--line)', borderRadius: 6, padding: '4px 10px', marginTop: 8 }}>
      <h4 style={{ margin: '6px 0' }}>{summary.name}</h4>
      <p style={{ whiteSpace: 'pre-wrap' }}>{summary.d.summary}</p>
      <ul className="edges">{summary.d.reads?.map((r, i) => <li key={i}>{r.query}, step {r.hop}: characters {fmt(r.from_char)}–{fmt(r.to_char)}{r.reread ? <span className="badge"> re-read</span> : null} · by {r.written_by}
        {r.part_reread && <details><summary>The part re-read</summary><p className="muted" style={{ whiteSpace: 'pre-wrap' }}>{r.part_reread}</p></details>}</li>)}</ul>
    </div>
  )
}

const Preview = ({ id }) => (id ? <iframe key={id} title="Document" sandbox="allow-same-origin" src={`/view/${id}`} style={{ width: '100%', height: 420, border: '1px solid var(--line)', borderRadius: 6, marginTop: 8 }} /> : null)

function Trace({ t, query, openSummary, summary, preview, setPreview }) {
  const [grading, setGrading] = useState(null)
  useEffect(() => setGrading(null), [query?.id])
  if (!query) return <p className="empty">No query matches.</p>
  const link = (id, name) => <a href="#" onClick={e => { e.preventDefault(); setPreview(id) }}>{name}</a>
  const showGrading = () => fetch(`/api/queries/criterion?${new URLSearchParams({ deal: DEAL, id: query.id })}`).then(r => r.json()).then(setGrading)
  const ran = t && t.status !== 'not run'
  return (
    <div style={{ padding: '0 14px 24px' }}>
      <p className="muted" style={{ marginBottom: 2 }}>{query.id}</p>
      <h2 style={{ whiteSpace: 'normal', marginTop: 0 }}>{query.title}</h2>
      {!ran ? <p className="empty">Not run yet. Press “Run this query” to watch it search and read, step by step.</p> : (
        <>
          <p><span className="badge" style={{ fontSize: 13 }}>{t.status}</span> {t.sufficient && <span className="badge" style={{ fontSize: 13 }}>{SUFF[t.sufficient]}</span>} <span className="muted">{t.hops.length} of {t.max_hops} steps · {t.brain}</span></p>
          {t.status === 'running' && <p><b>Now:</b> {t.now}…</p>}
          <ol className="edges">
            {t.hops.map(h => (
              <li key={h.n} style={{ marginBottom: 10 }}>
                <b>{h.action === 'search' ? 'Search' : h.action === 'read' ? 'Read a file' : h.action === 'answer' ? 'Answer' : h.action === 'unanswerable' ? 'Give up' : 'Invalid reply'}</b> <span className="muted">{h.at}</span>
                {h.why && <div className="muted">{h.why}</div>}
                {h.action === 'search' && <><div><code>{h.input}</code></div><ul>{h.documents.map(d => <li key={d.doc_id}>{link(d.doc_id, d.name)} <span className="muted">{d.folder}</span></li>)}</ul></>}
                {h.action === 'read' && <>
                  <div>{link(h.doc_id, h.input)} <span className="muted">characters {fmt(h.chars[0])}–{fmt(h.chars[1])} of {fmt(h.of)}</span> {h.reread && <span className="badge">re-read</span>}</div>
                  {h.summary ? <div>{h.summary}</div> : <div className="muted">Summarising while reading…</div>}
                  {h.summary_file && <button onClick={() => openSummary(h.summary_file)}>{h.summary_file}</button>}
                </>}
                {h.action === 'invalid' && <div className="muted">{h.input}</div>}
              </li>
            ))}
          </ol>
          {t.answer && <><h3>Result</h3><p style={{ whiteSpace: 'pre-wrap' }}>{t.answer}</p></>}
          {t.evidence.length > 0 && <><h4>Evidence</h4><ul className="edges">{t.evidence.map((e, i) => <li key={i}>{link(e.doc_id, e.file_name ?? `document ${e.doc_id}`)}: <q>{e.quote}</q>{e.found_in_text_read === false && <span className="badge"> quote not found in what was read</span>}</li>)}</ul></>}
        </>
      )}
      <Summary summary={summary} />
      <Preview id={preview} />
      <p style={{ marginTop: 14 }}><button onClick={showGrading}>Show the grading text</button> <span className="muted">for you to compare with; the search never sees it</span></p>
      {grading && <p style={{ borderLeft: '3px solid var(--line)', paddingLeft: 10 }}>{grading.match_criteria}</p>}
    </div>
  )
}

function Folder({ version, running, openSummary, summary, preview, setPreview }) {
  const tree = usePoll(`/api/queries/folder?deal=${DEAL}`, running, version)
  if (tree.error) return <p className="empty">Could not load: {tree.error}</p>
  if (!tree.data) return <p className="empty">Loading…</p>
  const read = tree.data.reduce((n, f) => n + f.files.filter(x => x.summary_file).length, 0)
  return (
    <div className="panes risk">
      <div style={{ width: '46%', overflow: 'auto', padding: '0 12px' }}>
        <p className="muted">{fmt(tree.data.length)} folders, {fmt(tree.data.reduce((n, f) => n + f.files.length, 0))} files; {fmt(read)} read so far.</p>
        {tree.data.map(f => (
          <details key={f.folder}>
            <summary>{f.folder} ({f.files.length}{f.files.some(x => x.summary_file) ? `, ${f.files.filter(x => x.summary_file).length} read` : ''})</summary>
            <ul className="edges">{f.files.map(x => <li key={x.doc_id}><a href="#" onClick={e => { e.preventDefault(); setPreview(x.doc_id) }}>{x.name}</a>{x.summary_file && <> <button onClick={() => openSummary(x.summary_file)}>summary</button></>}</li>)}</ul>
          </details>
        ))}
      </div>
      <section className="pane" style={{ flex: 1, overflow: 'auto', padding: '0 12px' }}>
        {!summary && !preview && <p className="empty">Open a folder, then a file to preview it.</p>}
        <Summary summary={summary} />
        <Preview id={preview} />
      </section>
    </div>
  )
}

import { useState } from 'react'
import { useJson, fmt } from './api.js'

const pct = (n, total) => `${(100 * n / total).toFixed(1)}%`
const TASKS = { consent: 'Consents', exposure: 'Exposure and disclosure', timing: 'Deadlines and missing papers' }

export default function Results() {
  const { data, error } = useJson('/api/results/1deal')
  const [run, setRun] = useState(1)
  const [show, setShow] = useState('all')
  const [task, setTask] = useState('')
  const [open, setOpen] = useState(null)
  if (error) return <p className="empty">Could not load: {error}. Run: python3 scoring/llm_gaming.py</p>
  if (!data) return <p className="empty">Loading…</p>
  const r = data.runs[Math.min(run, data.runs.length - 1)]
  const rows = r.findings.filter(f => (!task || f.task === task) && (show === 'all' || (show === 'matched') === Boolean(f.states.length + f.same_issue.length)))
  const matched = r.findings.filter(f => f.states.length + f.same_issue.length).length
  const total = (x) => x.states + x.same_issue
  return (
    <main className="analytics">
      <h1>One-deal result: {data.model.split('/').pop()} on the gaming deal</h1>
      <p className="muted">{fmt(data.documents)} documents read against {data.schedules} schedule and agreement files. Scored against {fmt(data.criteria_total)} grading criteria by hand, by the author of the prompts. Not an independent test.</p>
      <table>
        <thead><tr><th>Method</th><th className="num">Findings</th><th className="num">Criteria stated</th><th className="num">Same issue only</th><th className="num">Covered</th><th className="num">Cost</th></tr></thead>
        <tbody>
          <tr><td>{data.baseline.name}</td><td className="num">{data.baseline.leads} leads</td><td className="num">{data.baseline.states}</td><td className="num">{data.baseline.same_issue}</td>
            <td className="num"><b>{total({ states: data.baseline.states, same_issue: data.baseline.same_issue })}</b> ({pct(data.baseline.states + data.baseline.same_issue, data.criteria_total)})</td><td className="num">free</td></tr>
          {data.runs.map((x, i) => <tr key={x.name} className={i === run ? 'on' : ''} onClick={() => setRun(i)} style={{ cursor: 'pointer' }}>
            <td>{x.name}</td><td className="num">{x.findings.length}</td><td className="num">{x.states}</td><td className="num">{x.same_issue}</td>
            <td className="num"><b>{total(x)}</b> ({pct(total(x), data.criteria_total)})</td><td className="num">${x.cost.toFixed(2)}</td></tr>)}
        </tbody>
      </table>
      <p className="muted">Click a run to read its findings. “Stated” means the finding’s text says the fact; “same issue” means following it would reach the fact. Neither means the fact was checked against the source.
        {data.cut_off > 0 && ` In the first run ${data.cut_off} answers were cut off at the length limit and counted as nothing.`}</p>

      <div className="bar" style={{ padding: '8px 0' }}>
        <b>{r.name}</b>
        <select aria-label="Show" value={show} onChange={e => setShow(e.target.value)}>
          <option value="all">All {r.findings.length} findings</option><option value="matched">Matching a criterion ({matched})</option><option value="unmatched">Matching none ({r.findings.length - matched})</option>
        </select>
        <select aria-label="Topic" value={task} onChange={e => setTask(e.target.value)}>
          <option value="">All topics</option>{Object.entries(TASKS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
        <span className="muted">{rows.length} shown</span>
      </div>
      <ol className="findings">
        {rows.map(f => {
          const key = `${run}-${f.n}`, isOpen = open === key
          return (
            <li key={key}>
              <button className="link" onClick={() => setOpen(isOpen ? null : key)} aria-expanded={isOpen}>
                <span className="badge">{TASKS[f.task] ?? f.task}</span> <b>{f.n}. {f.title}</b>
              </button>
              <div className="chips">
                {f.states.map(i => <span key={i} className="chip yes" title={data.criteria[i]}>✓ {i}</span>)}
                {f.same_issue.map(i => <span key={i} className="chip" title={data.criteria[i]}>~ {i}</span>)}
                {!f.states.length && !f.same_issue.length && <span className="muted">matches no criterion</span>}
              </div>
              {isOpen && <div className="more"><p>{f.statement}</p>
                {f.sources.length > 0 && <p className="muted">Sources: {f.sources.join('; ')}</p>}
                {[...f.states, ...f.same_issue].map(i => <p key={i} className="muted"><b>{i}</b> {data.criteria[i]}</p>)}</div>}
            </li>
          )
        })}
      </ol>
    </main>
  )
}

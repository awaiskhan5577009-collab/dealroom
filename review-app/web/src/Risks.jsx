import { useState } from 'react'
import { useJson, fmt } from './api.js'

const CHECKS = {
  forecast: 'Forecast vs actuals', speaker: 'Speaker payments', conflict: 'Sheets disagree', duplicate: 'Duplicate payment',
  outlier: 'Payment outlier', reserve: 'Reserve gap', accrual: 'Nothing accrued',
  consent: 'Consent not scheduled', expired: 'Expired licence', omitted: 'Dispute not scheduled', gap: 'Recorded gap',
}

// Scroll a workbook view to the flagged sheet (scripts are off inside the frame, so do it from here).
function showSheet(frame, sheet) {
  if (!sheet) return
  const heading = [...frame.contentDocument.querySelectorAll('h3')].find(h => h.textContent === sheet)
  heading?.scrollIntoView()
}

export default function Risks() {
  const { data, error } = useJson('/api/risks')
  const [filter, setFilter] = useState({ deal: '', check: '', status: '' })
  const [selected, setSelected] = useState(null)
  const [source, setSource] = useState(0)

  if (error) return <p className="empty">Could not load: {error}</p>
  if (!data) return <p className="empty">Loading…</p>
  if (!data.run) return <p className="empty">No results yet. Run: python3 pipeline/risks.py</p>

  const leads = data.leads.filter(l => Object.entries(filter).every(([k, v]) => !v || l[k] === v))
  const lead = leads.find(l => l.id === selected) ?? leads[0]
  const at = leads.indexOf(lead)
  const evidence = lead?.evidence[Math.min(source, lead.evidence.length - 1)]
  const open = id => { setSelected(id); setSource(0) }
  const options = key => [...new Set(data.leads.map(l => l[key]))].sort()
  const pick = (key, label, name = v => v) => (
    <select aria-label={label} value={filter[key]} onChange={e => { setFilter({ ...filter, [key]: e.target.value }); setSource(0) }}>
      <option value="">{label}: all</option>
      {options(key).map(v => <option key={v} value={v}>{name(v)} ({data.leads.filter(l => l[key] === v).length})</option>)}
    </select>
  )

  return (
    <main className="review">
      <div className="bar">
        {pick('deal', 'Deal')}{pick('check', 'Check', v => CHECKS[v])}{pick('status', 'Status')}
        <button onClick={() => open(leads[at - 1].id)} disabled={at <= 0}>◀ Prev lead</button>
        <button onClick={() => open(leads[at + 1].id)} disabled={at < 0 || at >= leads.length - 1}>Next lead ▶</button>
        <span className="muted">{lead ? `${fmt(at + 1)} of ${fmt(leads.length)}` : 'no leads match'}</span>
      </div>
      <p className="note">These are leads to check, not findings of fraud. Run <code>{data.run.run_id}</code> · still open after each round: {data.run.rounds.map(r => r.open_after).join(' → ')}</p>
      <div className="panes risk">
        <ul className="leads">
          {leads.map(l => (
            <li key={l.id}>
              <button className={l === lead ? 'on' : ''} onClick={() => open(l.id)}>
                <span className={`badge ${l.severity}`}>{l.severity === 'high' ? '▲ high' : 'review'}</span> <span className="badge">{CHECKS[l.check]}</span>
                <b>{l.title}</b>
                <small>{l.deal} · {l.status}</small>
                <small>{l.evidence[0].name}</small>
              </button>
            </li>
          ))}
        </ul>
        {lead && (
          <section className="pane">
            <div className="detail">
              <h2>{lead.title}</h2>
              <p>{lead.detail}</p>
              <ol>{lead.trace.map((t, i) => <li key={i}><b>Round {t.round}</b> · {t.action}: {t.result}</li>)}</ol>
            </div>
            <div className="sources">
                {lead.evidence.map((e, i) => (
                  <button key={`${e.doc}-${e.index}-${i}`} className={e === evidence ? 'on' : ''} onClick={() => setSource(i)} title={e.name}>
                    {e.name}{e.sheet ? ` › ${e.sheet}` : ''}
                  </button>
                ))}
            </div>
            {evidence && <iframe key={`${evidence.doc}-${evidence.index}`} title={evidence.name} sandbox="allow-same-origin"
              src={`/view/${evidence.doc}`} onLoad={e => showSheet(e.target, evidence.sheet)} />}
          </section>
        )}
      </div>
    </main>
  )
}

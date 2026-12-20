import { useState } from 'react'
import { useJson, fmt } from './api.js'

// Every deal's unaddressed consents: counterparties with a consent clause that are not on the schedule and have no consent request.
export default function Unaddressed({ onClose, onShow }) {
  const { data, error } = useJson('/api/kg/unaddressed')
  const [pick, setPick] = useState(null)      // { deal, company }
  const [doc, setDoc] = useState(0)
  const [only, setOnly] = useState('')

  if (error) return <p className="empty">Could not load: {error}</p>
  if (!data) return <p className="empty">Loading…</p>
  const deals = data.filter(d => !only || d.deal === only)
  const total = data.reduce((n, d) => n + d.items.length, 0)
  const item = pick && data.find(d => d.deal === pick.deal)?.items.find(i => i.company === pick.company)
  const ev = item?.evidence[Math.min(doc, item.evidence.length - 1)]
  const choose = (deal, company) => { setPick({ deal, company }); setDoc(0) }
  const mark = company => company.replace(/\b(inc|llc|ltd|corp|corporation|gmbh|co|plc|lp|llp|ag|sa)\b\.?/gi, '').replace(/[^\w\s&-]/g, ' ').trim().split(/\s+/).slice(0, 2).join(' ')

  return (
    <main className="review">
      <div className="bar">
        <button onClick={onClose}>◀ Back to graph</button>
        <select aria-label="Deal" value={only} onChange={e => setOnly(e.target.value)}>
          <option value="">All deals ({fmt(total)} unaddressed)</option>
          {data.map(d => <option key={d.deal} value={d.deal}>{d.deal} ({d.list_found ? d.items.length : 'no consent list'})</option>)}
        </select>
        <span className="muted">Needs consent in a contract · not in the schedule’s consent sections · no consent request in the data room</span>
      </div>
      <p className="note">These are leads to check, not findings: the schedule may name the company differently. Cybersecurity, restaurant and sports counts probably include customer and franchise contracts, where the counterparty holds the consent right.</p>
      <div className="panes risk">
        <div className="leads" style={{ width: '36%' }}>
          {deals.map(d => (
            <section key={d.deal}>
              <h3 style={{ margin: '8px 0 4px' }}>{d.deal} <span className="badge">{d.list_found ? `${d.items.length} unaddressed` : 'no consent list found'}</span></h3>
              {!d.list_found && <p className="muted">The schedules list no consents, so nothing can be compared{d.requested ? ` (${d.requested} consent requests exist)` : ''}.</p>}
              {d.list_found && !d.items.length && <p className="muted">None.</p>}
              <ul style={{ listStyle: 'none', margin: 0, padding: 0 }}>
                {d.items.map(i => (
                  <li key={i.company}>
                    <button className={pick?.deal === d.deal && pick.company === i.company ? 'on' : ''} style={{ display: 'block', width: '100%', textAlign: 'left', marginBottom: 4 }} onClick={() => choose(d.deal, i.company)}>
                      <b>{i.company}</b>
                      <small style={{ display: 'block', opacity: 0.75 }}>{fmt(i.documents)} {i.documents === 1 ? 'document' : 'documents'} with the clause · named in {fmt(i.named_in)}</small>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
        <section className="pane">
          {!item ? <p className="empty">Select a counterparty to see the clause behind it.</p> : (
            <div className="detail" style={{ maxHeight: '100%' }}>
              <h2 style={{ whiteSpace: 'normal' }}>{item.company}</h2>
              <p className="muted">{pick.deal} · <button onClick={() => onShow(pick.deal, item.company)}>Show in graph</button></p>
              <ul className="edges">
                {item.evidence.map((e, i) => (
                  <li key={i}><button className={e === ev ? 'on' : ''} onClick={() => setDoc(i)} title={e.name}>{e.name}</button> <span className="badge">{e.kind || 'document'}</span><br /><q>{e.sentence}</q></li>
                ))}
                {item.more > 0 && <li className="muted">and {item.more} more</li>}
              </ul>
              {ev && <iframe key={`${ev.doc}-${item.company}`} title={ev.name} sandbox="allow-same-origin" src={`/view/${ev.doc}?${new URLSearchParams({ q: mark(item.company) })}`}
                style={{ width: '100%', height: 420, border: '1px solid var(--line)', borderRadius: 6 }} />}
            </div>
          )}
        </section>
      </div>
    </main>
  )
}

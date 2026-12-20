import { useEffect, useMemo, useState } from 'react'
import { useJson, fmt } from './api.js'
import ForceGraph from './ForceGraph.jsx'

const LABEL = { scheduled: 'On the schedule (name variant)', granted: 'Consent given', not_required: 'Likely not required', requested: 'Requested, no reply found', conflicting: 'Conflicting evidence', withheld: 'Consent withheld or reserved', open: 'Open: nothing found' }
const ORDER = ['conflicting', 'requested', 'withheld', 'open', 'granted', 'scheduled', 'not_required']
const EVIDENCE_LABEL = { scheduled: 'schedule lists it', granted: 'grants', waived: 'waives', denied: 'not given', removed: 'removes clause', requested: 'requests' }
const mark = company => company.replace(/\b(inc|llc|ltd|corp|corporation|gmbh|co|plc|lp|llp|ag|sa|bv|pte)\b\.?/gi, '').replace(/[^\w\s&-]/g, ' ').trim().split(/\s+/).slice(0, 2).join(' ')
const verdictOf = c => c.override?.verdict || c.verdict
const colorOf = v => (['granted', 'waived', 'scheduled'].includes(v) ? 'var(--s2)' : ['requested', 'conflicting'].includes(v) ? 'var(--s3)' : 'var(--s1)')

export default function Consents() {
  const [deal, setDeal] = useState('')
  const [filter, setFilter] = useState('')
  const [tabs, setTabs] = useState([])        // [{deal, id, company}]
  const [active, setActive] = useState('list')
  const list = useJson(`/api/consents?deal=${deal}`)
  const [stale, setStale] = useState(0)
  const cases = list.data ?? []
  const counts = useMemo(() => { const c = {}; cases.forEach(x => { const v = verdictOf(x); c[v] = (c[v] || 0) + 1 }); return c }, [cases])
  const deals = useMemo(() => [...new Set(cases.map(c => c.deal))], [cases])
  const open = c => { const key = `${c.deal}|${c.id}`; if (!tabs.some(t => t.key === key)) setTabs([...tabs, { key, deal: c.deal, id: c.id, company: c.company }]); setActive(key) }
  const close = key => { setTabs(tabs.filter(t => t.key !== key)); if (active === key) setActive('list') }

  if (list.error) return <p className="empty">Could not load: {list.error}. Build the cases with: python3 pipeline/consent_loop.py --all</p>
  if (!list.data) return <p className="empty">Loading…</p>
  if (!cases.length && !deal) return <p className="empty">No consent cases yet. Run: python3 pipeline/consent_loop.py --all</p>
  const shown = cases.filter(c => !filter || verdictOf(c) === filter).sort((a, b) => ORDER.indexOf(verdictOf(a)) - ORDER.indexOf(verdictOf(b)) || b.documents_read - a.documents_read)
  const current = tabs.find(t => t.key === active)

  return (
    <main className="review">
      <div className="bar subtabs" role="tablist">
        <button role="tab" aria-selected={active === 'list'} className={active === 'list' ? 'tab on' : 'tab'} onClick={() => setActive('list')}>All cases ({fmt(cases.length)})</button>
        {tabs.map(t => (
          <span key={t.key} className="subtab">
            <button role="tab" aria-selected={active === t.key} className={active === t.key ? 'tab on' : 'tab'} onClick={() => setActive(t.key)} title={`${t.company} · ${t.deal}`}>{t.company.length > 26 ? t.company.slice(0, 25) + '…' : t.company}</button>
            <button aria-label={`Close ${t.company}`} onClick={() => close(t.key)}>×</button>
          </span>
        ))}
      </div>
      {active === 'list' ? (
        <>
          <div className="bar">
            <select aria-label="Deal" value={deal} onChange={e => { setDeal(e.target.value); setFilter('') }}>
              <option value="">All deals</option>
              {(deals.length ? deals : [deal]).map(d => <option key={d} value={d}>{d}</option>)}
            </select>
            <button className={!filter ? 'on' : ''} onClick={() => setFilter('')}>All ({cases.length})</button>
            {ORDER.filter(v => counts[v]).map(v => <button key={v} className={filter === v ? 'on' : ''} onClick={() => setFilter(v)}>{LABEL[v]} ({counts[v]})</button>)}
          </div>
          <p className="note">Each case is one counterparty with a consent clause that is neither on the schedule nor the subject of a consent request. A loop of BM25 searches and graph hops looked for a grant, a waiver, a request or a schedule entry. “Open” means nothing was found, which can mean the data room is incomplete. These are leads for a person to check, not findings.</p>
          <div className="members" style={{ maxHeight: 'none', flex: 1, overflow: 'auto' }}>
            <table>
              <thead><tr><th>Counterparty</th><th>Deal</th><th>Result</th><th>Why</th><th className="num">Documents read</th></tr></thead>
              <tbody>
                {shown.map(c => (
                  <tr key={`${c.deal}|${c.id}`} onClick={() => open(c)} style={{ cursor: 'pointer' }} tabIndex={0} onKeyDown={e => e.key === 'Enter' && open(c)}>
                    <td><b>{c.company}</b></td><td>{c.deal}</td>
                    <td><span className="badge">{LABEL[verdictOf(c)]}{c.override ? ' (set by a person)' : ''}</span></td>
                    <td className="muted">{c.reason}</td><td className="num">{fmt(c.documents_read)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : current && <Case key={current.key} tab={current} onChange={() => setStale(stale + 1)} />}
    </main>
  )
}

function Case({ tab, onChange }) {
  const [version, setVersion] = useState(0)
  const { data: c, error } = useJson(`/api/consents/case?${new URLSearchParams({ deal: tab.deal, id: tab.id })}&v=${version}`)
  const [view, setView] = useState('evidence')
  const [pick, setPick] = useState(0)
  const [node, setNode] = useState(null)
  const [verdict, setVerdict] = useState(null), [note, setNote] = useState(null), [saved, setSaved] = useState('')
  useEffect(() => { setPick(0) }, [c?.id])
  if (error) return <p className="empty">Could not load: {error}</p>
  if (!c) return <p className="empty">Loading…</p>

  const docs = [...c.clauses.map(x => ({ ...x, role: 'clause' })), ...c.evidence.map(x => ({ ...x, role: 'evidence' }))]
  const sel = docs[Math.min(pick, docs.length - 1)]
  const v = verdict ?? c.override?.verdict ?? '', n = note ?? c.override?.note ?? ''
  const save = async () => {
    setSaved('Saving…')
    try {
      const r = await fetch('/api/consents/override', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ deal: c.deal, id: c.id, verdict: v, note: n }) })
      if (!r.ok) throw new Error(r.status)
      setSaved('Saved'); setVersion(x => x + 1); setVerdict(null); setNote(null); onChange()
    } catch (e) { setSaved(`Could not save: ${e.message}`) }
  }
  const shownVerdict = c.override?.verdict || c.verdict
  const picked = node && c.graph.nodes.find(x => x.id === node)
  const fill = x => (x.type === 'Company' ? (x.id === c.id ? 'var(--ink)' : 'var(--ink2)')
    : x.role_in_case === 'evidence' ? colorOf(c.evidence.find(e => `Document:${e.doc}` === x.id)?.verdict) : x.role_in_case === 'clause' ? 'var(--s1)' : 'var(--line)')
  const edgeClass = l => (l.rel === 'NEEDS_CONSENT' ? 'e bad' : l.rel === 'EVIDENCE' ? 'e ok' : 'e')

  return (
    <div className="panes risk" style={{ flex: 1 }}>
      <section className="leads" style={{ width: '38%', padding: '8px 12px' }}>
        <h2 style={{ whiteSpace: 'normal', margin: '0 0 4px' }}>{c.company}</h2>
        <p className="muted" style={{ margin: 0 }}>{c.deal} · built {c.built}</p>
        <p><span className="badge" style={{ fontSize: 13 }}>{LABEL[shownVerdict]}{c.override ? ' (set by a person)' : ''}</span><br />
          <span className="muted">{c.override ? `Automatic result: ${LABEL[c.verdict]}. ` : ''}{c.reason}</span>{c.override?.note && <><br /><q>{c.override.note}</q></>}</p>
        <details>
          <summary>Set the result yourself</summary>
          <p><select aria-label="Result" value={v} onChange={e => setVerdict(e.target.value)}>
            <option value="">Use the automatic result</option>
            {ORDER.map(k => <option key={k} value={k}>{LABEL[k]}</option>)}
          </select></p>
          <p><input aria-label="Note" size={34} placeholder="Why (optional)" value={n} onChange={e => setNote(e.target.value)} maxLength={1000} /> <button onClick={save}>Save</button> <span className="muted">{saved}</span></p>
        </details>
        <h3>The clause</h3>
        <p className="muted" style={{ margin: 0 }}>Who can consent, as read from the sentence: {c.holder.map(h => ({ counterparty: 'this counterparty', other: 'the deal’s own side', unclear: 'unclear' }[h])).join(', ')}.</p>
        <ul className="edges">{c.clauses.map((x, i) => <li key={i}><button className={sel === docs[i] ? 'on' : ''} onClick={() => { setPick(i); setView('evidence') }}>{x.name}</button><br /><q>{x.sentence}</q></li>)}</ul>
        <h3>What the loop did</h3>
        <ol className="edges">
          {c.iterations.map(it => (
            <li key={it.iteration}><b>{it.plan}</b>: {fmt(it.new_documents)} new documents, {fmt(it.evidence_added)} sentences kept → {LABEL[it.verdict_after]}{it.stop ? ` · stopped: ${it.stop}` : ''}
              <details><summary>{it.queries.length} {it.queries.length === 1 ? 'search' : 'searches'}</summary>
                <ul>{it.queries.map((q, i) => <li key={i}><code>{q.q}</code> <span className="muted">{q.hits} hits{q.new != null ? `, ${q.new} new` : ''}</span></li>)}</ul></details>
            </li>
          ))}
        </ol>
        <p className="muted">Names searched: {c.aliases.join(', ')}{c.defined_terms.length ? ` · defined terms in the contract: ${c.defined_terms.join(', ')}` : ''}. {fmt(c.documents_read)} documents read.</p>
      </section>
      <section className="pane" style={{ flex: 1 }}>
        <div className="bar">
          {[['evidence', `Evidence (${c.evidence.length})`], ['graph', 'Knowledge graph']].map(([k, l]) => <button key={k} className={view === k ? 'on' : ''} onClick={() => setView(k)}>{l}</button>)}
        </div>
        {view === 'evidence' ? (
          <div className="panes risk" style={{ flex: 1 }}>
            <ul className="leads" style={{ width: '42%' }}>
              {!c.evidence.length && <li className="empty">No sentence about a consent for this company was found outside the clause.</li>}
              {docs.map((x, i) => (
                <li key={i}><button className={x === sel ? 'on' : ''} onClick={() => setPick(i)}>
                  <b>{x.name}</b>
                  <small>{x.role === 'clause' ? 'the clause' : `${EVIDENCE_LABEL[x.verdict]}${x.affiliate ? ' · an affiliate with a similar name' : ''} · found by ${x.via}`}</small>
                  <span className="snip">{x.sentence}</span>
                </button></li>
              ))}
            </ul>
            {sel && <section className="pane"><iframe key={`${sel.doc}-${c.id}`} title={sel.name} sandbox="allow-same-origin" src={`/view/${sel.doc}?${new URLSearchParams({ q: mark(c.company) })}`} /></section>}
          </div>
        ) : (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
            <div className="legend">
              <span><i style={{ background: 'var(--ink)' }} />This counterparty</span><span><i style={{ background: 'var(--ink2)' }} />Other company</span>
              <span><i className="sq" style={{ background: 'var(--s1)' }} />Clause document</span><span><i className="sq" style={{ background: 'var(--s2)' }} />Grants or lists it</span>
              <span><i className="sq" style={{ background: 'var(--s3)' }} />Requests</span><span><i className="sq" style={{ background: 'var(--line)' }} />Other document naming it</span>
            </div>
            <p className="note">The counterparty, its clause documents, the documents the loop used as evidence, other documents naming it, and the companies named alongside it. Click a node.</p>
            <div style={{ flex: 1, minHeight: 300 }}><ForceGraph data={c.graph} selected={node} onSelect={setNode} fill={fill} edgeClass={edgeClass} /></div>
            {picked && <div className="detail"><b>{picked.label}</b> <span className="muted">{picked.type}{picked.kind ? ` · ${picked.kind}` : ''}</span>
              {picked.type === 'Document' && <> · <button onClick={() => { const i = docs.findIndex(d => `Document:${d.doc}` === picked.id); if (i >= 0) { setPick(i); setView('evidence') } }} disabled={!docs.some(d => `Document:${d.doc}` === picked.id)}>Open in Evidence</button></>}</div>}
          </div>
        )}
      </section>
    </div>
  )
}

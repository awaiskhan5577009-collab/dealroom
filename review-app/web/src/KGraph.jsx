import { useEffect, useMemo, useRef, useState } from 'react'
import { forceSimulation, forceLink, forceManyBody, forceCenter, forceCollide, forceX, forceY } from 'd3-force'
import { useJson, fmt } from './api.js'
import { rootIds } from './ForceGraph.jsx'
import Unaddressed from './Unaddressed.jsx'

const VIEWS = [['consent', 'Consent gaps'], ['matters_gap', 'Matters not on a schedule'], ['dispute_contract', 'In a dispute and under contract'], ['concentration', 'Most-named counterparties'], ['sheets_links', 'Workbooks with linked sheets'], ['sheets_differ', 'Sheets whose formulas differ'], ['overview', 'Overview: counterparties named together'], ['matters', 'All matters and cases'], ['search', 'Search a name']]
const W = 900, H = 640
const color = n => (n.type === 'Sheet' ? 'var(--s2)' : n.type === 'Document' ? (n.kind === 'workbook' ? 'var(--s3)' : 'var(--s1)') : n.type === 'Company' ? (n.role === 'deal_party' ? 'var(--ink2)' : 'var(--s3)') : n.type === 'Matter' ? 'var(--s2)' : 'var(--line)')
const radius = n => (n.type === 'Company' ? 6 + Math.min(10, Math.sqrt(n.documents || 1)) : n.type === 'Document' ? 5 : 6)
const short = (s, k = 30) => (s.length > k ? s.slice(0, k - 1) + '…' : s)

function Shape({ n, selected }) {
  const r = radius(n), common = { fill: color(n), stroke: selected ? 'var(--ink)' : 'var(--surface)', strokeWidth: selected ? 2.5 : 1.5 }
  if (n.type === 'Document' && n.kind === 'dispute') return <polygon points={`0,${-r - 2} ${r + 2},${r + 1} ${-r - 2},${r + 1}`} {...common} />
  if (n.type === 'Document') return <rect x={-r} y={-r} width={2 * r} height={2 * r} rx="2" {...common} />
  if (n.type === 'Matter') return <polygon points={`0,${-r - 2} ${r + 2},0 0,${r + 2} ${-r - 2},0`} {...common} />
  if (n.type === 'Amount') return <polygon points={`0,${-r} ${r},${r} ${-r},${r}`} {...common} />
  return <circle r={r} {...common} />
}

export default function KGraph() {
  const deals = useJson('/api/kg/deals')
  const [deal, setDeal] = useState('')
  const [view, setView] = useState('consent')
  const [query, setQuery] = useState('')
  const [asked, setAsked] = useState('')
  const [selected, setSelected] = useState(null)
  const [tick, setTick] = useState(0)
  const [zoom, setZoom] = useState({ k: 1, x: 0, y: 0 })
  const [showTable, setShowTable] = useState(false)
  const [showList, setShowList] = useState(false)
  const [rootOnly, setRootOnly] = useState(false)
  const sim = useRef(null), nodesRef = useRef([]), linksRef = useRef([]), drag = useRef(null)

  const current = deal || deals.data?.[0]?.deal || ''
  const url = current && (view !== 'search' || asked) ? `/api/kg/graph?deal=${current}&view=${view}&q=${encodeURIComponent(asked)}` : null
  const graph = useJson(url)

  useEffect(() => {
    if (!graph.data) return
    const nodes = graph.data.nodes.map(n => ({ ...n }))
    const index = new Map(nodes.map(n => [n.id, n]))
    const links = graph.data.edges.filter(e => index.has(e.s) && index.has(e.t)).map(e => ({ ...e, source: index.get(e.s), target: index.get(e.t) }))
    nodesRef.current = nodes; linksRef.current = links
    setSelected(null); setZoom({ k: 1, x: 0, y: 0 })
    sim.current?.stop()
    sim.current = forceSimulation(nodes)
      .force('link', forceLink(links).distance(l => (l.rel === 'MENTIONS' ? 40 : 70)).strength(0.5))
      .force('charge', forceManyBody().strength(-110))
      .force('center', forceCenter(W / 2, H / 2))
      .force('x', forceX(W / 2).strength(0.06))
      .force('y', forceY(H / 2).strength(0.06))
      .force('collide', forceCollide(n => radius(n) + 3))
      .on('tick', () => setTick(t => t + 1))
    return () => sim.current?.stop()
  }, [graph.data])

  const nodes = nodesRef.current, links = linksRef.current
  const picked = nodes.find(n => n.id === selected)
  const neighbours = useMemo(() => {
    const set = new Set(selected ? [selected] : [])
    if (selected) links.forEach(l => { if (l.source.id === selected) set.add(l.target.id); if (l.target.id === selected) set.add(l.source.id) })
    return set
  }, [selected, tick === 0 ? 0 : links.length, links])

  const point = e => { const b = e.currentTarget.ownerSVGElement?.getBoundingClientRect() ?? e.currentTarget.getBoundingClientRect(); return [((e.clientX - b.left) / b.width * W - zoom.x) / zoom.k, ((e.clientY - b.top) / b.height * H - zoom.y) / zoom.k] }
  const startNode = (e, n) => { e.stopPropagation(); setSelected(n.id); drag.current = { n, moved: false }; e.currentTarget.setPointerCapture(e.pointerId); sim.current.alphaTarget(0.3).restart() }
  const moveNode = e => { if (!drag.current?.n) return; const [x, y] = point(e); drag.current.n.fx = x; drag.current.n.fy = y }
  const endNode = () => { if (!drag.current?.n) return; drag.current.n.fx = drag.current.n.fy = null; sim.current.alphaTarget(0); drag.current = null }
  const zoomBy = f => setZoom(z => { const k = Math.max(0.3, Math.min(4, z.k * f)); return { k, x: W / 2 - (W / 2 - z.x) * k / z.k, y: H / 2 - (H / 2 - z.y) * k / z.k } })
  const wheel = e => { const k = Math.max(0.3, Math.min(4, zoom.k * (e.deltaY < 0 ? 1.12 : 0.9))); setZoom({ ...zoom, k }) }
  const startPan = e => { drag.current = { pan: true, x: e.clientX, y: e.clientY, z: zoom }; e.currentTarget.setPointerCapture(e.pointerId) }
  const movePan = e => { const d = drag.current; if (!d?.pan) return; setZoom({ ...d.z, x: d.z.x + (e.clientX - d.x) * W / e.currentTarget.getBoundingClientRect().width, y: d.z.y + (e.clientY - d.y) * H / e.currentTarget.getBoundingClientRect().height }) }

  const roots = rootIds(nodes, links)
  const incident = picked ? links.filter(l => l.source.id === picked.id || l.target.id === picked.id) : []
  const meta = deals.data?.find(d => d.deal === current)
  const unscheduled = meta?.unscheduled ?? [], listFound = meta?.list_found ?? true

  if (deals.error) return <p className="empty">Could not load: {deals.error}. Build the graphs with: python3 pipeline/kg.py --all</p>
  if (!deals.data) return <p className="empty">Loading…</p>
  if (!deals.data.length) return <p className="empty">No graphs yet. Run: python3 pipeline/kg.py --all</p>
  if (showList) return <Unaddressed onClose={() => setShowList(false)} onShow={(d, c) => { setDeal(d); setView('search'); setQuery(c); setAsked(c); setSelected(null); setShowList(false) }} />
  return (
    <main className="review">
      <div className="bar">
        <button onClick={() => setShowList(true)}>Unaddressed consents, all deals</button>
        <select aria-label="Deal" value={current} onChange={e => setDeal(e.target.value)}>
          {deals.data.map(d => <option key={d.deal} value={d.deal}>{d.deal} ({fmt(d.counts.Document)} docs, {d.list_found ? `${d.unscheduled.length} unaddressed consents` : 'no consent list found'})</option>)}
        </select>
        <select aria-label="View" value={view} onChange={e => setView(e.target.value)}>{VIEWS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        {view === 'search' && <form onSubmit={e => { e.preventDefault(); setAsked(query) }}><input type="search" placeholder="Company, case number…" value={query} onChange={e => setQuery(e.target.value)} /> <button>Show</button></form>}
        <button onClick={() => setShowTable(!showTable)}>{showTable ? 'Hide' : 'Show'} table</button>
        <span className="muted">{graph.data ? `${nodes.length} nodes, ${links.length} edges shown of ${fmt(graph.data.total.nodes)} / ${fmt(graph.data.total.edges)}${graph.data.trimmed ? ' (trimmed to the best connected)' : ''}` : ''}</span>
      </div>
      <p className="note">{graph.data?.note} Scroll to zoom, drag the background to pan, drag a node to move it, click for details.</p>
      <div className="legend">
        <span><i className="sq" style={{ background: 'var(--s1)' }} />Document</span><span><i className="sq" style={{ background: 'var(--s3)' }} />Workbook</span><span><i style={{ background: 'var(--s2)' }} />Sheet</span><span><i className="tri" />Dispute document</span><span><i style={{ background: 'var(--s3)' }} />Counterparty</span>
        <span><i style={{ background: 'var(--ink2)' }} />Deal party</span><span><i className="dia" style={{ background: 'var(--s2)' }} />Matter</span>
        <span><b className="lk bad" />Needs consent, not on schedule and not requested</span><span><b className="lk" />Needs consent, on schedule or requested</span><span><b className="lk ok" />Listed in schedule</span><span><b className="lk ref" />Sheet refers to sheet</span>
      </div>
      {showTable && (
        <div className="members">
          {graph.data?.table ? (
            <table><thead><tr>{graph.data.table.columns.map((c, i) => <th key={c} className={i ? 'num' : ''}>{c}</th>)}</tr></thead>
              <tbody>{graph.data.table.rows.map(r => <tr key={r.id} onClick={() => nodes.some(n => n.id === r.id) && setSelected(r.id)} style={{ cursor: 'pointer' }}>
                {r.cells.map((c, i) => <td key={i} className={typeof c === 'number' ? 'num' : ''}>{typeof c === 'number' ? fmt(c) : c}</td>)}</tr>)}</tbody></table>
          ) : (
            <table><thead><tr><th>{listFound ? 'Counterparties with a consent clause, not on the schedule and with no consent request in the data room' : 'This deal’s schedules list no consents, so nothing can be compared'}</th></tr></thead>
              <tbody>{unscheduled.length ? unscheduled.map(n => <tr key={n}><td>{n}</td></tr>) : <tr><td>None</td></tr>}</tbody></table>)}
        </div>)}
      <div className="panes risk">
        <section className="pane" style={{ flex: 2, position: 'relative' }}>
          {nodes.length > 0 && <div className="zoom" role="group" aria-label="Zoom">
            <button aria-label="Zoom in" onClick={() => zoomBy(1.25)}>+</button><button aria-label="Zoom out" onClick={() => zoomBy(0.8)}>−</button><button aria-label="Reset zoom" onClick={() => setZoom({ k: 1, x: 0, y: 0 })}>Reset</button>
            <span className="muted">{Math.round(zoom.k * 100)}%</span>
            <button aria-pressed={rootOnly} className={rootOnly ? 'on' : ''} onClick={() => setRootOnly(!rootOnly)} title="Show only the name of the root node of each group (and the selected node)">{rootOnly ? 'Show labels' : 'Hide labels'}</button>
          </div>}
          {graph.error ? <p className="empty">Could not load: {graph.error}</p> : !graph.data ? <p className="empty">{url ? 'Loading…' : 'Type a name and press Show.'}</p> : !nodes.length ? <p className="empty">Nothing to show for this view.</p> : (
            <svg className="kg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Knowledge graph" onWheel={wheel} onPointerDown={startPan} onPointerMove={e => { moveNode(e); movePan(e) }} onPointerUp={() => { endNode(); drag.current = null }}>
              <rect width={W} height={H} fill="transparent" />
              <g transform={`translate(${zoom.x} ${zoom.y}) scale(${zoom.k})`}>
                {links.map((l, i) => {
                  const hot = selected && (l.source.id === selected || l.target.id === selected)
                  const cls = l.rel === 'REFERS_TO' ? 'e ref' : l.rel === 'NEEDS_CONSENT' ? (l.scheduled || l.requested || !listFound ? 'e consent' : 'e bad') : l.rel === 'LISTED_IN' ? 'e ok' : 'e'
                  return <line key={i} className={cls} style={{ opacity: selected && !hot ? 0.12 : 1 }} x1={l.source.x} y1={l.source.y} x2={l.target.x} y2={l.target.y} />
                })}
                {nodes.map(n => {
                  const dim = selected && !neighbours.has(n.id)
                  const label = rootOnly ? roots.has(n.id) || n.id === selected : n.type === 'Company' || ((n.type === 'Sheet' || n.kind === 'workbook') && nodes.length < 120) || n.id === selected || neighbours.has(n.id)
                  return (
                    <g key={n.id} transform={`translate(${n.x} ${n.y})`} style={{ opacity: dim ? 0.2 : 1, cursor: 'grab' }} onPointerDown={e => startNode(e, n)} tabIndex={0}
                      onKeyDown={e => e.key === 'Enter' && setSelected(n.id)} aria-label={`${n.type} ${n.label}`}>
                      <title>{n.type}: {n.label}</title>
                      <Shape n={n} selected={n.id === selected} />
                      {label && <text x={radius(n) + 4} y="4" className={roots.has(n.id) ? 'nl root' : 'nl'}>{short(n.label)}</text>}
                    </g>
                  )
                })}
              </g>
            </svg>
          )}
        </section>
        <section className="pane" style={{ flex: 1, minWidth: 260 }}>
          {!picked ? <p className="empty">Select a node.</p> : (
            <div className="detail" style={{ maxHeight: '100%' }}>
              <h2 style={{ whiteSpace: 'normal' }}>{picked.label}</h2>
              <p className="muted">{picked.type}{picked.role ? ` · ${picked.role.replace('_', ' ')}` : ''}{picked.kind ? ` · ${picked.kind}` : ''}{picked.documents ? ` · named in ${fmt(picked.documents)} documents` : ''}</p>
              <ul className="edges">
                {incident.slice(0, 40).map((l, i) => {
                  const out = l.source.id === picked.id, other = out ? l.target : l.source
                  return <li key={i}><b>{out ? '→' : '←'} {l.rel.replace('_', ' ').toLowerCase()}</b> {other.label}
                    {l.rel === 'NEEDS_CONSENT' && <><br /><span className={l.scheduled || l.requested || !listFound ? 'muted' : 'badge'}>{l.scheduled ? 'on the schedule' : l.requested ? 'consent requested in a letter' : listFound ? 'not on the schedule, no request found' : 'this deal has no consent list to compare with'}</span><br /><q>{l.evidence}</q></>}</li>
                })}
                {incident.length > 40 && <li className="muted">and {incident.length - 40} more</li>}
              </ul>
              {picked.type === 'Document' && <iframe title={picked.label} sandbox="allow-same-origin" src={`/view/${picked.doc}`} style={{ width: '100%', height: 320, border: '1px solid var(--line)', borderRadius: 6 }} />}
            </div>
          )}
        </section>
      </div>
    </main>
  )
}

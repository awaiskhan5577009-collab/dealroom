import { useEffect, useRef, useState } from 'react'
import { useJson, fmt } from './api.js'

const ZOOMS = [0.5, 0.67, 0.8, 1, 1.25, 1.5, 2, 2.5, 3]
const UNIT = { docx: ['pages', 'Pages'], pptx: ['slides', 'Slides'], xlsx: ['sheets', 'Sheets'], eml: ['attachments', 'Attachments'], txt: ['lines', 'Lines'] }
const MAX_OPTIONS = 1000

const describe = c => {
  const parts = ['exact', 'near', 'similar', 'related'].filter(k => c.rel[k]).map(k => `${c.rel[k]} ${k}`)
  return `#${c.n} · ${c.size} doc${c.size > 1 ? 's' : ''}${parts.length ? ` (${parts.join(', ')})` : ''} · ${c.name}`
}

function Doc({ title, doc, src, zoom }) {
  const frame = useRef(null)
  const apply = () => frame.current?.contentDocument?.documentElement?.style.setProperty('--z', zoom)
  useEffect(() => { apply() }, [zoom])
  return (
    <section className="pane">
      <h2 title={doc.path}><span className="badge">{title}</span> {doc.name}</h2>
      {/* no allow-scripts: document content must never execute */}
      <iframe key={src} ref={frame} src={src} title={`${title}: ${doc.name}`} sandbox="allow-same-origin" onLoad={apply} />
    </section>
  )
}

export default function Review({ type, level }) {
  const [singles, setSingles] = useState(false)
  const [filter, setFilter] = useState('')
  const [selected, setSelected] = useState(null)
  const [pos, setPos] = useState(1)
  const [zoom, setZoom] = useState(1)
  const [mode, setMode] = useState('doc')

  const list = useJson(`/api/clusters?type=${type}&level=${level}&singles=${singles ? 1 : 0}`)
  const q = filter.trim().toLowerCase()
  const clusters = (list.data ?? []).filter(c => !q || c.name.toLowerCase().includes(q) || c.deals.some(d => d.includes(q)))
  const at = Math.max(0, clusters.findIndex(c => c.n === selected))
  const current = clusters[at]
  const detail = useJson(current ? `/api/cluster?type=${type}&level=${level}&n=${current.n}` : null)
  const members = detail.data?.members
  const index = members ? Math.min(pos, members.length - 1) : 0
  const original = members?.[0]
  const doc = members?.[index]

  const goCluster = i => { const c = clusters[i]; if (c) { setSelected(c.n); setPos(1) } }
  const goDoc = step => members && setPos((index + step + members.length) % members.length)
  const stepZoom = d => setZoom(z => ZOOMS[Math.max(0, Math.min(ZOOMS.length - 1, ZOOMS.indexOf(z) + d))])

  useEffect(() => {
    const onKey = e => {
      if (['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName) || e.metaKey || e.ctrlKey) return
      const action = { ArrowLeft: () => goDoc(-1), ArrowRight: () => goDoc(1), '[': () => goCluster(at - 1), ']': () => goCluster(at + 1), '-': () => stepZoom(-1), '=': () => stepZoom(1) }[e.key]
      if (action) { e.preventDefault(); action() }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  // Keep the selected cluster inside the capped dropdown window.
  const start = Math.max(0, Math.min(at - MAX_OPTIONS / 2, clusters.length - MAX_OPTIONS))
  const [unit, unitLabel] = UNIT[type]

  return (
    <main className="review">
      <div className="bar">
        <select className="clusters" aria-label="Cluster" value={current?.n ?? ''} onChange={e => goCluster(clusters.findIndex(c => c.n === Number(e.target.value)))}>
          {clusters.slice(start, start + MAX_OPTIONS).map(c => <option key={c.n} value={c.n}>{describe(c)}</option>)}
        </select>
        <button onClick={() => goCluster(at - 1)} disabled={at <= 0}>⏮ Prev cluster</button>
        <button onClick={() => goCluster(at + 1)} disabled={at >= clusters.length - 1}>Next cluster ⏭</button>
        <span className="muted">{clusters.length ? `${fmt(at + 1)} of ${fmt(clusters.length)}` : ''}</span>
        <input type="search" placeholder="Filter by file or deal name" value={filter} onChange={e => { setFilter(e.target.value); setSelected(null); setPos(1) }} />
        <label><input type="checkbox" checked={singles} onChange={e => { setSingles(e.target.checked); setSelected(null) }} /> Include single-document clusters</label>
      </div>
      <div className="bar">
        <button onClick={() => goDoc(-1)} disabled={!members || members.length < 2}>◀ Prev doc</button>
        <button onClick={() => goDoc(1)} disabled={!members || members.length < 2}>Next doc ▶</button>
        <span className="muted">{members ? `Doc ${index + 1} of ${members.length}` : ''}</span>
        <span className="group">
          <button onClick={() => stepZoom(-1)} disabled={zoom === ZOOMS[0]} aria-label="Zoom out">−</button>
          <button onClick={() => setZoom(1)} title="Reset zoom">{Math.round(zoom * 100)}%</button>
          <button onClick={() => stepZoom(1)} disabled={zoom === ZOOMS.at(-1)} aria-label="Zoom in">+</button>
        </span>
        {members?.length > 1 && (
          <span className="group">
            <button className={mode === 'doc' ? 'on' : ''} onClick={() => setMode('doc')}>Document</button>
            <button className={mode === 'diff' ? 'on' : ''} onClick={() => setMode('diff')}>Text differences</button>
          </span>
        )}
      </div>

      {list.error || detail.error ? <p className="empty">Could not load: {list.error || detail.error}. Is server.py running?</p>
        : !list.data ? <p className="empty">Loading…</p>
        : !clusters.length ? <p className="empty">No clusters match. Try a looser match level, or include single-document clusters.</p>
        : !doc ? <p className="empty">Loading…</p>
        : (
          <>
            <div className="panes">
              <Doc title="Original" doc={original} src={`/view/${original.id}`} zoom={zoom} />
              {index > 0 && <Doc title={mode === 'diff' ? 'Differences' : `Doc ${index + 1}`} doc={doc} zoom={zoom}
                src={mode === 'diff' ? `/diff?a=${original.id}&b=${doc.id}` : `/view/${doc.id}`} />}
              {index === 0 && members.length > 1 && <p className="empty pane">You are on the original. Use “Next doc” to compare the others against it.</p>}
            </div>
            <div className="members">
              <table>
                <thead><tr><th>#</th><th>Document</th><th>Match</th><th className="num">Shared text</th><th className="num">{unitLabel}</th><th className="num">Words</th><th className="num">KB</th><th>Deal / folder</th></tr></thead>
                <tbody>
                  {members.map((m, i) => (
                    <tr key={m.id} className={i === index ? 'on' : ''} onClick={() => setPos(i)}>
                      <td>{i + 1}</td>
                      <td><button className="link" onClick={() => setPos(i)}>{m.name}</button></td>
                      <td><span className={`badge ${m.relation}`}>{m.relation}</span></td>
                      <td className="num">{i ? `${Math.round(m.score * 100)}%` : '—'}</td>
                      <td className="num">{fmt(m[unit])}</td>
                      <td className="num">{fmt(m.words)}</td>
                      <td className="num">{fmt(Math.round(m.bytes / 1024))}</td>
                      <td className="muted">{m.deal} / {m.folder}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="muted">Cluster: {Object.entries(detail.data.stats).filter(([, s]) => s).map(([k, s]) =>
                `${k === 'bytes' ? 'KB' : k} ${k === 'bytes' ? `${fmt(Math.round(s.min / 1024))}–${fmt(Math.round(s.max / 1024))}` : `${fmt(s.min)}–${fmt(s.max)} (median ${fmt(s.median)})`}`).join(' · ')}</p>
            </div>
          </>
        )}
    </main>
  )
}

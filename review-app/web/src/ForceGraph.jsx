import { useEffect, useRef, useState } from 'react'
import { forceSimulation, forceLink, forceManyBody, forceCenter, forceCollide, forceX, forceY } from 'd3-force'

const W = 700, H = 460
const short = (s, k = 28) => (s.length > k ? s.slice(0, k - 1) + '…' : s)
// The root of each connected group: the workbook if it has one, otherwise its best-connected node (e.g. the counterparty).
export function rootIds(nodes, links) {
  const parent = new Map(nodes.map(n => [n.id, n.id]))
  const find = x => { while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x) } return x }
  const degree = new Map()
  links.forEach(l => {
    const a = l.source.id, b = l.target.id
    degree.set(a, (degree.get(a) || 0) + 1); degree.set(b, (degree.get(b) || 0) + 1)
    parent.set(find(a), find(b))
  })
  const best = new Map()
  // a workbook is the root of its sheets; otherwise the best-connected node
  const weight = n => (degree.get(n.id) || 0) + (n.kind === 'workbook' ? 1e6 : 0)
  nodes.forEach(n => { const r = find(n.id), w = weight(n); if (!best.has(r) || w > best.get(r)[1]) best.set(r, [n.id, w]) })
  return new Set([...best.values()].filter(([id]) => degree.get(id) > 0).map(([id]) => id))
}

const radius = n => (n.type === 'Company' ? 7 + Math.min(9, Math.sqrt(n.documents || 1)) : 5)

// A small force-directed graph: drag a node, scroll to zoom, drag the background to pan, click to select.
export default function ForceGraph({ data, selected, onSelect, fill, edgeClass }) {
  const [, setTick] = useState(0)
  const [zoom, setZoom] = useState({ k: 1, x: 0, y: 0 })
  const [rootOnly, setRootOnly] = useState(false)
  const sim = useRef(null), nodes = useRef([]), links = useRef([]), drag = useRef(null)

  useEffect(() => {
    const ns = data.nodes.map(n => ({ ...n }))
    const index = new Map(ns.map(n => [n.id, n]))
    const ls = data.edges.filter(e => index.has(e.s) && index.has(e.t)).map(e => ({ ...e, source: index.get(e.s), target: index.get(e.t) }))
    nodes.current = ns; links.current = ls
    setZoom({ k: 1, x: 0, y: 0 })
    sim.current?.stop()
    sim.current = forceSimulation(ns)
      .force('link', forceLink(ls).distance(60).strength(0.5))
      .force('charge', forceManyBody().strength(-130))
      .force('center', forceCenter(W / 2, H / 2))
      .force('x', forceX(W / 2).strength(0.06)).force('y', forceY(H / 2).strength(0.06))
      .force('collide', forceCollide(n => radius(n) + 4))
      .on('tick', () => setTick(t => t + 1))
    return () => sim.current?.stop()
  }, [data])

  const point = e => { const b = e.currentTarget.ownerSVGElement?.getBoundingClientRect() ?? e.currentTarget.getBoundingClientRect(); return [((e.clientX - b.left) / b.width * W - zoom.x) / zoom.k, ((e.clientY - b.top) / b.height * H - zoom.y) / zoom.k] }
  const startNode = (e, n) => { e.stopPropagation(); onSelect(n.id); drag.current = { n }; e.currentTarget.setPointerCapture(e.pointerId); sim.current.alphaTarget(0.3).restart() }
  const move = e => {
    const d = drag.current
    if (d?.n) { const [x, y] = point(e); d.n.fx = x; d.n.fy = y }
    else if (d?.pan) { const r = e.currentTarget.getBoundingClientRect(); setZoom({ ...d.z, x: d.z.x + (e.clientX - d.x) * W / r.width, y: d.z.y + (e.clientY - d.y) * H / r.height }) }
  }
  const end = () => { const d = drag.current; if (d?.n) { d.n.fx = d.n.fy = null; sim.current.alphaTarget(0) } drag.current = null }
  const zoomBy = f => setZoom(z => { const k = Math.max(0.3, Math.min(4, z.k * f)); return { k, x: W / 2 - (W / 2 - z.x) * k / z.k, y: H / 2 - (H / 2 - z.y) * k / z.k } })
  const roots = rootIds(nodes.current, links.current)
  const linked = new Set(selected ? [selected] : [])
  if (selected) links.current.forEach(l => { if (l.source.id === selected) linked.add(l.target.id); if (l.target.id === selected) linked.add(l.source.id) })

  return (
    <div style={{ position: 'relative', height: '100%' }}>
    <div className="zoom" role="group" aria-label="Zoom">
      <button aria-label="Zoom in" onClick={() => zoomBy(1.25)}>+</button><button aria-label="Zoom out" onClick={() => zoomBy(0.8)}>−</button><button aria-label="Reset zoom" onClick={() => setZoom({ k: 1, x: 0, y: 0 })}>Reset</button>
      <span className="muted">{Math.round(zoom.k * 100)}%</span>
      <button aria-pressed={rootOnly} className={rootOnly ? 'on' : ''} onClick={() => setRootOnly(!rootOnly)} title="Show only the name of the root node of each group (and the selected node)">{rootOnly ? 'Show labels' : 'Hide labels'}</button>
    </div>
    <svg className="kg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Knowledge graph around this counterparty"
      onWheel={e => setZoom(z => ({ ...z, k: Math.max(0.3, Math.min(4, z.k * (e.deltaY < 0 ? 1.12 : 0.9))) }))}
      onPointerDown={e => { drag.current = { pan: true, x: e.clientX, y: e.clientY, z: zoom }; e.currentTarget.setPointerCapture(e.pointerId) }}
      onPointerMove={move} onPointerUp={end}>
      <rect width={W} height={H} fill="transparent" />
      <g transform={`translate(${zoom.x} ${zoom.y}) scale(${zoom.k})`}>
        {links.current.map((l, i) => <line key={i} className={edgeClass(l)} style={{ opacity: selected && l.source.id !== selected && l.target.id !== selected ? 0.12 : 1 }} x1={l.source.x} y1={l.source.y} x2={l.target.x} y2={l.target.y} />)}
        {nodes.current.map(n => {
          const r = radius(n), dim = selected && !linked.has(n.id)
          return (
            <g key={n.id} transform={`translate(${n.x} ${n.y})`} style={{ opacity: dim ? 0.2 : 1, cursor: 'grab' }} onPointerDown={e => startNode(e, n)} tabIndex={0} onKeyDown={e => e.key === 'Enter' && onSelect(n.id)} aria-label={`${n.type} ${n.label}`}>
              <title>{n.type}: {n.label}</title>
              {n.type === 'Document' ? <rect x={-r} y={-r} width={2 * r} height={2 * r} rx="2" fill={fill(n)} stroke={n.id === selected ? 'var(--ink)' : 'var(--surface)'} strokeWidth={n.id === selected ? 2.5 : 1.5} />
                : <circle r={r} fill={fill(n)} stroke={n.id === selected ? 'var(--ink)' : 'var(--surface)'} strokeWidth={n.id === selected ? 2.5 : 1.5} />}
              {(rootOnly ? roots.has(n.id) || n.id === selected : (n.type === 'Company' || n.type === 'Sheet' || n.id === selected || linked.has(n.id))) && <text x={r + 4} y="4" className={roots.has(n.id) ? 'nl root' : 'nl'}>{short(n.label)}</text>}
            </g>
          )
        })}
      </g>
    </svg>
    </div>
  )
}

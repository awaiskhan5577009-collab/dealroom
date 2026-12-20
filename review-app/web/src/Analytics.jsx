import { useState } from 'react'
import { useJson, fmt, TYPES } from './api.js'

function Bars({ title, unit, bins }) {
  const [hover, setHover] = useState(null)
  const max = Math.max(1, ...bins.map(b => b.n))
  return (
    <figure>
      <figcaption>{title}</figcaption>
      <div className="bars" onMouseLeave={() => setHover(null)}>
        {bins.map((b, i) => (
          <div key={b.label} className="col" tabIndex={0} onMouseEnter={() => setHover(i)} onFocus={() => setHover(i)} onBlur={() => setHover(null)}>
            {hover === i && <div className="tip"><b>{fmt(b.n)}</b> {unit}<br />{title}: {b.label}</div>}
            <div className="bar-fill" style={{ height: `${(b.n / max) * 100}%`, minHeight: b.n ? 2 : 0 }} />
          </div>
        ))}
      </div>
      <div className="axis">{bins.map(b => <span key={b.label}>{b.label}</span>)}</div>
      <details><summary>Table</summary><table><tbody>{bins.map(b => <tr key={b.label}><td>{b.label}</td><td className="num">{fmt(b.n)}</td></tr>)}</tbody></table></details>
    </figure>
  )
}

const COLS = [['docs', 'Documents'], ['clusters', 'Clusters'], ['multi', 'Clusters with 2+'], ['inMulti', 'Docs in those'], ['exact', 'Exact dups'], ['near', 'Near dups'], ['similar', 'Similar'], ['related', 'Related']]

export default function Analytics({ level }) {
  const { data, error } = useJson(`/api/summary?level=${level}`)
  if (error) return <p className="empty">Could not load: {error}. Is server.py running?</p>
  if (!data) return <p className="empty">Loading…</p>
  return (
    <main className="analytics">
      <h1>Clustering results</h1>
      <table>
        <thead><tr><th>Type</th>{COLS.map(([k, l]) => <th key={k} className="num">{l}</th>)}</tr></thead>
        <tbody>{TYPES.map(([t, label]) => <tr key={t}><td>{label}</td>{COLS.map(([k]) => <td key={k} className="num">{fmt(data[t][k])}</td>)}</tr>)}</tbody>
      </table>
      <p className="muted">Exact = identical text. Near ≥80%, similar ≥50%, related ≥20% of 5-word phrases shared with the cluster original (the longest document). “Related” usually means a shared template, not a duplicate.</p>
      {TYPES.map(([t, label]) => (
        <section key={t}>
          <h2>{label}</h2>
          <table>
            <thead><tr><th>Measure</th>{['Files', 'Min', 'Median', 'Mean', '90th pct', 'Max'].map(h => <th key={h} className="num">{h}</th>)}</tr></thead>
            <tbody>{data[t].measures.filter(m => m.stats).map(m => <tr key={m.key}><td>{m.label}</td>{['n', 'min', 'median', 'mean', 'p90', 'max'].map(k => <td key={k} className="num">{fmt(m.stats[k])}</td>)}</tr>)}</tbody>
          </table>
          <div className="charts">
            {data[t].measures.filter(m => m.stats).map(m => <Bars key={m.key} title={m.label} unit="files" bins={m.bins} />)}
            <Bars title="Documents per cluster" unit="clusters" bins={data[t].clusterSizes} />
          </div>
        </section>
      ))}
    </main>
  )
}

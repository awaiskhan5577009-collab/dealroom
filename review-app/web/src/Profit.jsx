import { useState } from 'react'
import { useJson } from './api.js'

const SERIES = [['production', 'Production costs (COGS)'], ['expenses', 'Expenses (R&D + SG&A)'], ['profit', 'Profit (product EBITDA)']]
const money = n => `$${n.toLocaleString(undefined, { maximumFractionDigits: 1 })}M`
const W = 440, H = 220, L = 58, B = 22, T = 8

function scale(values) {
  const lo = Math.min(0, ...values), hi = Math.max(1, ...values)
  const raw = (hi - lo) / 4, mag = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 2.5, 5, 10].find(s => s * mag >= raw) * mag
  const min = Math.floor(lo / step) * step, max = Math.ceil(hi / step) * step
  return { y: v => T + (H - T - B) * (max - v) / (max - min), ticks: Array.from({ length: Math.round((max - min) / step) + 1 }, (_, i) => min + i * step) }
}

// Bar with rounded data-end, square at the zero baseline (handles negative values).
function bar(x, width, zero, end) {
  const r = Math.min(4, Math.abs(end - zero)), s = end < zero ? 1 : -1
  return `M${x},${zero}V${end + s * r}Q${x},${end} ${x + r},${end}H${x + width - r}Q${x + width},${end} ${x + width},${end + s * r}V${zero}Z`
}

function Chart({ product, years, axis }) {
  const [hover, setHover] = useState(null)
  const names = Object.keys(years)
  const group = (W - L) / names.length, width = Math.min(20, (group - 14) / SERIES.length)
  const zero = axis.y(0)
  const h = hover && years[hover]
  return (
    <figure className="profit">
      <figcaption>{product}</figcaption>
      <div className="plot" onMouseLeave={() => setHover(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${product}: production costs, expenses and profit by year`}>
          {axis.ticks.map(t => <g key={t}><line x1={L} x2={W} y1={axis.y(t)} y2={axis.y(t)} className={t === 0 ? 'base' : 'grid'} /><text x={L - 6} y={axis.y(t) + 4} textAnchor="end">{money(t)}</text></g>)}
          {names.map((year, i) => {
            const x0 = L + i * group + (group - SERIES.length * (width + 2)) / 2
            return (
              <g key={year} tabIndex={0} onMouseEnter={() => setHover(year)} onFocus={() => setHover(year)} onBlur={() => setHover(null)}>
                <rect x={L + i * group} y={T} width={group} height={H - T - B} className={hover === year ? 'hit on' : 'hit'} />
                {SERIES.map(([k], j) => <path key={k} className={k} d={bar(x0 + j * (width + 2), width, zero, axis.y(years[year][k]))} />)}
                <text x={L + i * group + group / 2} y={H - 6} textAnchor="middle">{year}</text>
              </g>
            )
          })}
        </svg>
        {h && (
          <div className="tip" style={{ left: names.indexOf(hover) < names.length / 2 ? '55%' : '14%', top: 0, bottom: 'auto' }}>
            <b>{product} {hover}</b><br />Revenue {money(h.revenue)}
            {SERIES.map(([k, label]) => <div key={k}><i className={k} />{label} <b>{money(h[k])}</b></div>)}
            <div>Margin {Math.round(100 * h.profit / h.revenue)}%</div>
          </div>
        )}
      </div>
    </figure>
  )
}

export default function Profit() {
  const { data, error } = useJson('/api/profit')
  const [pick, setPick] = useState(0)
  if (error) return <p className="empty">Could not load: {error}</p>
  if (!data) return <p className="empty">Loading…</p>
  const f = data.forecasts[pick]
  if (!f) return <p className="empty">No product-line profit table was found in the saved scan.</p>
  const products = Object.entries(f.products)
  const lines = products.filter(([p]) => !/^total/i.test(p)) // totals would flatten the shared axis
  const axis = scale(lines.flatMap(([, y]) => Object.values(y).flatMap(v => SERIES.map(([k]) => v[k]))))
  const actuals = data.actuals.filter(a => a.deal === f.deal)
  return (
    <main className="analytics">
      <h1>Profit, expenses and production costs by product line</h1>
      {data.forecasts.length > 1 && <select value={pick} onChange={e => setPick(Number(e.target.value))}>{data.forecasts.map((x, i) => <option key={x.path} value={i}>{x.path}</option>)}</select>}
      <p className="muted">{f.deal} · <b>forecast figures</b> (E = estimate), $ millions · source: {f.path.split('/').pop()}, sheet {f.sheet} ·{' '}
        {f.mismatches.length ? `${f.mismatches.length} arithmetic mismatch(es)` : 'revenue − production − expenses = profit on every row'}</p>
      <div className="legend">{SERIES.map(([k, label]) => <span key={k}><i className={k} />{label}</span>)}</div>
      <div className="charts">{lines.map(([p, years]) => <Chart key={p} product={p} years={years} axis={axis} />)}</div>

      <h2>Table</h2>
      <table>
        <thead><tr><th>Product line</th><th>Year</th>{['Revenue', 'Production costs', 'Expenses', 'Profit', 'Margin'].map(h => <th key={h} className="num">{h}</th>)}</tr></thead>
        <tbody>{products.flatMap(([p, years]) => Object.entries(years).map(([y, v]) => (
          <tr key={p + y}><td>{p}</td><td>{y}</td>{['revenue', 'production', 'expenses', 'profit'].map(k => <td key={k} className="num">{money(v[k])}</td>)}<td className="num">{Math.round(100 * v.profit / v.revenue)}%</td></tr>
        )))}</tbody>
      </table>

      {actuals.length > 0 && <>
        <h2>Actual results do not match the forecast’s history</h2>
        <p className="muted">The actuals report has no R&D or SG&A by product, so it gives gross profit only and is not charted. Its revenue differs from the historical column in the forecast workbook. Resolve this before relying on any growth rate from the historical year.</p>
        <table>
          <thead><tr><th>Product line</th><th>Year</th>{['Revenue, actuals report', 'Revenue, forecast workbook', 'Production costs', 'Gross profit'].map(h => <th key={h} className="num">{h}</th>)}</tr></thead>
          <tbody>{actuals.map(a => {
            const prior = f.priorActuals[a.product]?.[a.year]
            return <tr key={a.product + a.year}><td>{a.product}</td><td>{a.year}</td><td className="num">{money(a.revenue)}</td><td className="num">{prior == null ? '—' : money(prior)}</td><td className="num">{money(a.production)}</td><td className="num">{money(a.grossProfit)}</td></tr>
          })}</tbody>
        </table>
      </>}
    </main>
  )
}

import { useMemo, useState } from 'react'
import { useJson, fmt } from './api.js'

// Workbooks grouped by company and year (pipeline/xlsx_clusters.py): the deals on the left, the groups of the chosen deal on the right.
// Sort by a column; ties go to the larger group, then the company name.
const compare = ({ key, dir }) => (a, b) => {
  const va = key === 'company' ? (a.company ?? '~').toLowerCase() : key === 'year' ? (a.year ?? 0) : a.workbooks
  const vb = key === 'company' ? (b.company ?? '~').toLowerCase() : key === 'year' ? (b.year ?? 0) : b.workbooks
  const c = va < vb ? -1 : va > vb ? 1 : 0
  return (dir === 'asc' ? c : -c) || b.workbooks - a.workbooks || String(a.company).localeCompare(String(b.company)) || (b.year ?? 0) - (a.year ?? 0)
}

export default function ExcelGroups({ deal, setDeal }) {
  const [merge, setMerge] = useState(true)      // company names that share a first word are one group
  const all = useJson(`/api/sheets/groups?${new URLSearchParams({ deal: '', merge: merge ? '1' : '0' })}`)
  const deals = useMemo(() => all.data?.deals ?? [], [all.data])   // all 12, the red-flag review set (2 workbooks) included
  const current = deal && deals.some(d => d.deal === deal) ? deal : deals[0]?.deal ?? ''
  const { data, error } = useJson(current ? `/api/sheets/groups?${new URLSearchParams({ deal: current, merge: merge ? '1' : '0' })}` : null)
  const [year, setYear] = useState('')
  const [text, setText] = useState('')
  const [multi, setMulti] = useState(false)
  const [pick, setPick] = useState(null)       // the chosen group
  const [sort, setSort] = useState({ key: 'workbooks', dir: 'desc' })
  const [book, setBook] = useState(null)

  const meta = deals.find(d => d.deal === current)
  const groups = useMemo(() => [...(data?.groups ?? [])].filter(g =>
    (!year || String(g.year ?? 'unknown') === year) && (!multi || g.workbooks > 1) &&
    (!text || (g.company ?? 'no company').toLowerCase().includes(text.toLowerCase()) || g.members.some(m => m.toLowerCase().includes(text.toLowerCase())))).sort(compare(sort)), [data, year, text, multi, sort])
  const group = pick && groups.includes(pick) ? pick : null
  const choose = d => { setDeal(d); setPick(null); setBook(null); setYear(''); setText('') }

  if (all.error) return <p className="empty">Could not load: {all.error}</p>
  if (!all.data) return <p className="empty">Loading…</p>
  if (all.data.error) return <p className="empty">{all.data.error}</p>

  return (
    <main className="review">
      <p className="note">Workbooks grouped by company and year. The company is the one a workbook is most about (names weighted by how rare they are in the deal, or taken from the file name); the year is the last 2015–2025 year in the file name, else the most common one in its dates. These are leads, not exact: a workbook can be about several companies.</p>
      <div className="panes risk">
        <ul className="leads" style={{ width: '24%', minWidth: 220 }}>
          {deals.map(d => (
            <li key={d.deal}>
              <button className={d.deal === current ? 'on' : ''} onClick={() => choose(d.deal)}>
                <b>{d.deal}</b>
                <small>{fmt(d.workbooks)} workbooks · {fmt(d.groups)} groups</small>
                <small>{d.no_company ? `${fmt(d.no_company)} with no company` : 'every workbook has a company'}{d.no_year ? ` · ${fmt(d.no_year)} with no year` : ''}</small>
              </button>
            </li>
          ))}
        </ul>
        <section className="pane" style={{ flex: 1, minWidth: 0 }}>
          <div className="bar">
            <b>{current}</b>
            <select aria-label="Year" value={year} onChange={e => { setYear(e.target.value); setPick(null) }}>
              <option value="">All years</option>
              {(meta?.years ?? []).map(([y, n]) => <option key={y} value={y}>{y} ({fmt(n)})</option>)}
              {meta?.no_year ? <option value="unknown">No year ({fmt(meta.no_year)})</option> : null}
            </select>
            <input type="search" aria-label="Filter by company" placeholder="Filter by company" value={text} onChange={e => { setText(e.target.value); setPick(null) }} />
            <label title="Company names in a deal that share a first word, three or more of them (Cottonwood Retail Operations, Cottonwood Companies, ...), are one group. Turn this off to keep every name as its own group."><input type="checkbox" checked={merge} onChange={e => { setMerge(e.target.checked); setPick(null); setBook(null) }} /> group names that share a first word</label>
            <label><input type="checkbox" checked={multi} onChange={e => { setMulti(e.target.checked); setPick(null) }} /> only groups of 2 or more</label>
            <span className="muted">{fmt(groups.length)} groups, {fmt(groups.reduce((n, g) => n + g.workbooks, 0))} workbooks</span>
          </div>
          {error && <p className="empty">Could not load: {error}</p>}
          {!data && !error && <p className="empty">Loading…</p>}
          {data && (
            <>
              <div className="members" style={{ maxHeight: group ? '42%' : 'none', flex: group ? undefined : 1, overflow: 'auto' }}>
                <table>
                  <thead><tr>
                    {[['company', 'Company', ''], ['year', 'Year', 'num'], ['workbooks', 'Workbooks', 'num']].map(([k, label, cls]) => (
                      <th key={k} className={cls} aria-sort={sort.key === k ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'}>
                        <button style={{ border: 0, background: 'none', padding: 0, font: 'inherit', fontWeight: sort.key === k ? 700 : 500, cursor: 'pointer', color: 'inherit' }}
                          onClick={() => setSort(sort.key === k ? { key: k, dir: sort.dir === 'asc' ? 'desc' : 'asc' } : { key: k, dir: k === 'company' ? 'asc' : 'desc' })}
                          title={`Sort by ${label.toLowerCase()}`}>{label}{sort.key === k ? (sort.dir === 'asc' ? ' ▲' : ' ▼') : ''}</button>
                      </th>
                    ))}
                    <th>Names in the group</th>
                  </tr></thead>
                  <tbody>
                    {groups.map((g, i) => (
                      <tr key={`${g.company}|${g.year}`} onClick={() => { setPick(g); setBook(null) }} style={{ cursor: 'pointer', background: g === group ? 'color-mix(in srgb, var(--accent) 14%, transparent)' : undefined }} tabIndex={0} onKeyDown={e => e.key === 'Enter' && setPick(g)}>
                        <td><b>{g.company ?? 'No company found'}</b></td><td className="num">{g.year ?? '—'}</td><td className="num">{fmt(g.workbooks)}</td>
                        <td className="muted">{g.members.join(', ')}{g.from_file_name ? ` · ${g.from_file_name} named from the file name` : ''}</td>
                      </tr>
                    ))}
                    {!groups.length && <tr><td colSpan={4} className="muted">No group matches.</td></tr>}
                  </tbody>
                </table>
              </div>
              {group ? (
                <div className="panes risk" style={{ flex: 1, minHeight: 0 }}>
                  <ul className="leads" style={{ width: '40%' }}>
                    <li className="muted" style={{ padding: '4px 0' }}>{group.company ?? 'No company found'} · {group.year ?? 'no year'} · {fmt(group.workbooks)} workbooks</li>
                    {group.docs.map(w => <li key={w.doc}><button className={book === w.doc ? 'on' : ''} onClick={() => setBook(w.doc)}>{w.name}</button></li>)}
                  </ul>
                  {book ? <section className="pane"><iframe key={book} title="Workbook" sandbox="allow-same-origin" src={`/view/${book}`} /></section>
                    : <p className="empty">Pick a workbook to preview it.</p>}
                </div>
              ) : <p className="empty">Pick a group to list its workbooks.</p>}
            </>
          )}
        </section>
      </div>
    </main>
  )
}

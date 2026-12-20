import { useState } from 'react'
import { useJson, fmt } from './api.js'

const STATUS = [
  ['ok', 'Agrees with a number in the same row'],
  ['computed', 'Computed, nothing stated to compare with'],
  ['differs', 'Differs from the number beside it (a lead)'],
  ['error', 'Error when computed (#VALUE!, #DIV/0!, …)'],
  ['unsupported', 'Not evaluated (a function or reference this reader does not handle)'],
  ['text', 'A sentence written after an equals sign, not a formula'],
]
const pct = (n, total) => (total ? `${((100 * n) / total).toFixed(n / total < 0.1 ? 1 : 0)}%` : '')

function Bars({ rows, total }) {
  const max = Math.max(1, ...rows.map(r => r.n))
  return (
    <table>
      <tbody>
        {rows.map(r => (
          <tr key={r.label}>
            <td style={{ width: 150 }}>{r.label}</td>
            <td className="num" style={{ width: 80 }}>{fmt(r.n)}</td>
            <td className="num muted" style={{ width: 50 }}>{pct(r.n, total)}</td>
            <td><div style={{ height: 10, width: `${(100 * r.n) / max}%`, background: 'var(--s1)', borderRadius: 2 }} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

const Tile = ({ n, label, note }) => (
  <div style={{ border: '1px solid var(--line)', borderRadius: 8, padding: '8px 12px', minWidth: 150 }}>
    <div style={{ fontSize: 22, fontWeight: 600 }}>{fmt(n)}</div>
    <div>{label}</div>{note && <div className="muted" style={{ fontSize: 11 }}>{note}</div>}
  </div>
)

export default function ExcelStats({ deal, setDeal }) {
  const { data: d, error } = useJson(`/api/sheets/stats?${new URLSearchParams({ deal })}`)
  const [deals, setDeals] = useState([])
  if (d?.deals && d.deals.length > deals.length) setDeals(d.deals.map(x => x.deal).sort())
  const bar = (
      <div className="bar" style={{ padding: '8px 0', borderBottom: 0 }}>
        <select aria-label="Deal" value={deal} onChange={e => setDeal(e.target.value)}>
          <option value="">All deals</option>
          {deals.map(x => <option key={x} value={x}>{x}</option>)}
        </select>
        <span className="muted">Counts over {deal ? `the workbooks of ${deal}` : 'every workbook'} in the index (data/sheets.db, built {d?.built} by <code>pipeline/sheets.py</code>). The table at the bottom always lists every deal; click a row to filter.</span>
      </div>
  )
  const wrap = body => <main className="review" style={{ overflow: 'auto', padding: '0 12px 24px' }}>{bar}{body}</main>
  if (error) return wrap(<p className="empty">Could not load: {error}</p>)
  if (!d) return wrap(<p className="empty">Loading…</p>)
  if (d.error) return wrap(<p className="empty">{d.error}</p>)
  const f = d.formula_status
  const noLinks = d.workbooks - d.linked_workbooks

  return (
    <main className="review" style={{ overflow: 'auto', padding: '0 12px 24px' }}>
      {bar}
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
        <Tile n={d.workbooks} label="workbooks" note={d.unreadable ? `${d.unreadable} unreadable` : 'all readable'} />
        <Tile n={d.sheets} label="sheets" note={`median ${d.median_sheet_rows} rows`} />
        <Tile n={d.rows} label="rows of data" />
        <Tile n={d.formulas} label="formulas" note={`in ${fmt(d.workbooks_with_formulas)} workbooks`} />
        <Tile n={d.linked_workbooks} label="workbooks with linked sheets" note={`${fmt(d.link_pairs)} sheet-to-sheet pairs`} />
        <Tile n={d.references} label="references between sheets" />
      </div>

      <h3>Sheets per workbook</h3>
      <Bars rows={d.sheets_per_workbook} total={d.workbooks} />

      <h3>Formulas</h3>
      <p className="muted" style={{ margin: 0 }}>Almost none are real spreadsheet formulas: they are text in cells, either the cell’s own content or in a “Formula / Source” column beside the number they describe. Each was computed from the values stored in its workbook.</p>
      <Bars rows={STATUS.map(([k, label]) => ({ label: k, n: f[k] || 0, title: label }))} total={d.formulas} />
      <table>
        <thead><tr><th>Result</th><th>Meaning</th></tr></thead>
        <tbody>{STATUS.map(([k, label]) => <tr key={k}><td>{k}</td><td className="muted">{label}</td></tr>)}</tbody>
      </table>
      <p className="muted">{fmt(d.workbooks_with_differs)} workbooks hold at least one formula that differs. Often the formula covers rows the workbook does not contain, so a difference is a lead, not an error in the workbook.</p>
      <h3>Most used functions</h3>
      <Bars rows={d.functions.map(([label, n]) => ({ label, n }))} total={d.formulas} />

      <h3>Links between sheets</h3>
      <p className="muted" style={{ margin: 0 }}>A link is drawn from a sheet to another sheet <b>of the same workbook</b> when a formula names it, or when a “Related Tab” column does. Nothing links one workbook to another, and sheets that merely share a column or values are not linked.</p>
      <table>
        <thead><tr><th>Source of the link</th><th className="num">Workbooks</th><th className="num">Sheet-to-sheet pairs</th><th className="num">References</th></tr></thead>
        <tbody>
          <tr><td>A formula names another sheet or table</td><td className="num">{fmt(d.links.formula?.workbooks)}</td><td className="num">{fmt(d.links.formula?.pairs)}</td><td className="num">{fmt(d.links.formula?.references)}</td></tr>
          <tr><td>A “Related Tab” column names another sheet</td><td className="num">{fmt(d.links.named?.workbooks)}</td><td className="num">{fmt(d.links.named?.pairs)}</td><td className="num">{fmt(d.links.named?.references)}</td></tr>
          <tr><td><b>Either</b></td><td className="num"><b>{fmt(d.linked_workbooks)}</b></td><td className="num"><b>{fmt(d.link_pairs)}</b></td><td className="num"><b>{fmt(d.references)}</b></td></tr>
        </tbody>
      </table>
      <p className="muted">{fmt(noLinks)} workbooks ({pct(noLinks, d.workbooks)}) have no sheet that refers to another. Links can be missed when a reference goes through a named range, <code>INDIRECT</code> or a <code>[@Column]</code> row reference that does not also name the sheet, and when the formula is written as a sentence.</p>

      {d.xrefs && (
        <>
          <h3>Cross-references to documents</h3>
          <p className="muted" style={{ margin: 0 }}>References written in cells (Section 2.1(b), Schedule 5.12, Exhibit C, “Merger Agreement Section 6.08”) linked to the document and place they cite in the same deal. See the Cross-references tab of a sheet in Spreadsheets.</p>
          <table>
            <thead><tr><th>Result</th><th className="num">References</th><th className="num">Share</th></tr></thead>
            <tbody>
              {[['exact', 'Found: the section or schedule heading'], ['file', 'Found: a schedule file'], ['self', 'This workbook is that schedule'], ['document', 'Document found, section not found'], ['sheet', 'A sheet of this workbook'], ['none', 'Not found']].map(([k, l]) => (
                <tr key={k}><td>{l}</td><td className="num">{fmt(d.xrefs.by_confidence[k] || 0)}</td><td className="num muted">{pct(d.xrefs.by_confidence[k] || 0, d.xrefs.references)}</td></tr>))}
              <tr><td><b>All references</b></td><td className="num"><b>{fmt(d.xrefs.references)}</b></td><td /></tr>
            </tbody>
          </table>
          <p className="muted">{fmt(d.xrefs.workbooks)} workbooks hold at least one reference, and they cite {fmt(d.xrefs.documents_cited)} different documents.</p>
        </>
      )}

      <h3>By deal</h3>
      <table>
        <thead><tr><th>Deal</th><th className="num">Workbooks</th><th className="num">Sheets</th><th className="num">Formulas</th><th className="num">Formulas that differ</th><th className="num">Workbooks with linked sheets</th><th className="num">Sheet-to-sheet pairs</th></tr></thead>
        <tbody>{d.deals.map(x => (
          <tr key={x.deal} onClick={() => setDeal(x.deal)} style={{ cursor: 'pointer', fontWeight: x.deal === deal ? 600 : undefined }}><td>{x.deal}</td><td className="num">{fmt(x.workbooks)}</td><td className="num">{fmt(x.sheets)}</td><td className="num">{fmt(x.formulas)}</td><td className="num">{fmt(x.differs)}</td><td className="num">{fmt(x.linked_workbooks)}</td><td className="num">{fmt(x.link_pairs)}</td></tr>
        ))}</tbody>
      </table>
    </main>
  )
}

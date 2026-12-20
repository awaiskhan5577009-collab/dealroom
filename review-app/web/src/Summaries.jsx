import { useMemo, useState } from 'react'
import { useJson, fmt } from './api.js'

// Cluster summaries of every folder (pipeline/folder_clusters.py): deals and folders on the left, the clusters of a folder, and a summary with links.
const path = u => (u ? u.replace(/^https?:\/\/[^/]+/, '') : u)

export default function Summaries({ deal, setDeal }) {
  const idx = useJson('/api/summaries/index')
  const [folder, setFolder] = useState(null)       // folder entry
  const [file, setFile] = useState(null)           // relative path of the summary shown
  const [text, setText] = useState('')
  const [q, setQ] = useState('')
  const [preview, setPreview] = useState(null)
  const search = useJson(q ? `/api/summaries/search?${new URLSearchParams({ q, deal: deal || '' })}` : null)
  const doc = useJson(file ? `/api/summaries/file?${new URLSearchParams({ path: file })}` : null)
  const deals = idx.data?.deals ?? []
  const current = deals.find(d => d.deal === (deal || deals[0]?.deal))
  const folders = useMemo(() => current?.folders ?? [], [current])
  const f = folder && folders.includes(folder) ? folder : null

  if (idx.error) return <p className="empty">Could not load: {idx.error}</p>
  if (!idx.data) return <p className="empty">Loading…</p>
  if (idx.data.error) return <p className="empty">{idx.data.error}</p>
  const open = rel => { setFile(rel); setPreview(null) }

  return (
    <main className="review">
      <form className="bar" role="search" onSubmit={e => { e.preventDefault(); setQ(text.trim()) }}>
        <select aria-label="Deal" value={current?.deal ?? ''} onChange={e => { setDeal(e.target.value); setFolder(null) }}>
          {deals.map(d => <option key={d.deal} value={d.deal}>{d.deal} ({fmt(d.folders.length)} folders)</option>)}
        </select>
        <input aria-label="Search the summaries" size={40} placeholder="Search clusters: compensation committee, transition services, $200,000,000…" value={text} onChange={e => setText(e.target.value)} />
        <button type="submit">Search</button>
        {q && <button type="button" onClick={() => { setQ(''); setText('') }}>Clear</button>}
        <span className="muted">{q ? (search.data?.matching != null ? `${fmt(search.data.matching)} clusters` : '') : `${fmt(folders.length)} folders, ${fmt(folders.reduce((n, x) => n + x.clusters.length, 0))} cluster summaries`}</span>
      </form>
      <div className="panes risk">
        <ul className="leads" style={{ width: '32%', minWidth: 240 }}>
          {q ? (
            search.error ? <li className="empty">Could not search: {search.error}</li> : search.data?.error ? <li className="empty">{search.data.error}</li> : !search.data ? <li className="empty">Searching…</li> :
            !search.data.hits.length ? <li className="empty">No cluster matches.</li> :
            search.data.hits.map(h => (
              <li key={h.id}><button className={file === h.file ? 'on' : ''} onClick={() => open(h.file)}>
                <b>{h.phrase}{h.parent ? ` (in ${h.parent})` : ''}</b><small>{h.deal} · {h.folder} · {fmt(h.members)} files</small><span className="snip">{h.headline}</span></button></li>))
          ) : !f ? folders.map(x => (
            <li key={x.dir}><button onClick={() => { setFolder(x); open(x.summary_file) }}>
              <b>{x.folder}</b><small>{fmt(x.files)} files · {fmt(x.clusters.filter(c => !c.parent).length)} clusters{x.unclustered ? ` · ${x.unclustered} alone` : ''}</small></button></li>
          )) : (
            <>
              <li><button onClick={() => { setFolder(null); setFile(null) }}>◀ All folders of {current.deal}</button></li>
              <li><button className={file === f.summary_file ? 'on' : ''} onClick={() => open(f.summary_file)}><b>{f.folder}</b><small>folder summary · {fmt(f.files)} files</small></button></li>
              {f.clusters.map(c => (
                <li key={c.id} style={{ marginLeft: c.parent ? 16 : 0 }}><button className={file === c.file ? 'on' : ''} onClick={() => open(c.file)}>
                  <b>{c.phrase}</b><small>{fmt(c.members)} files · {Object.entries(c.types).map(([t, n]) => `${n} ${t}`).join(', ')}{c.parent ? ` · in ${c.parent}` : ''}</small></button></li>
              ))}
            </>
          )}
        </ul>
        <section className="pane" style={{ flex: 1, minWidth: 0, overflow: 'auto' }}>
          {!file ? <p className="empty">Pick a folder, then a cluster, to read its summary. Each cluster is the files of a folder whose names share a phrase.</p> :
            doc.error ? <p className="empty">Could not load: {doc.error}</p> : !doc.data ? <p className="empty">Loading…</p> :
            <Detail d={doc.data} file={file} onPreview={u => setPreview(path(u))} preview={preview} />}
        </section>
      </div>
    </main>
  )
}

const L = ({ link, onPreview, children }) => (link ? <a href="#" onClick={e => { e.preventDefault(); onPreview(link.preview) }} title={`Document ${link.doc_id}${link.line ? `, line ${link.line}` : ''}`}>{children}</a> : children)

function Detail({ d, file, onPreview, preview }) {
  const isFolder = d.schema?.startsWith('folder')
  return (
    <div style={{ padding: '0 14px 24px' }}>
      <h2 style={{ whiteSpace: 'normal', marginBottom: 2 }}>{isFolder ? d.folder : d.cluster_phrase}</h2>
      <p className="muted" style={{ margin: 0 }}>{d.deal} · {isFolder ? 'folder' : d.folder}{d.parent_cluster ? ` · part of “${d.parent_cluster}”` : ''} · {fmt(isFolder ? d.file_count : d.member_count)} files · {Object.entries(d.document_types).map(([t, n]) => `${n} ${t}`).join(', ')} · <a href={`/api/summaries/file?${new URLSearchParams({ path: file })}`} target="_blank" rel="noreferrer">raw JSON</a></p>
      <p>{d.summary.text}</p>
      <p className="muted" style={{ fontSize: 11 }}>{d.summary.method}</p>
      {isFolder ? (
        <>
          <h3>Clusters</h3>
          <ul className="edges">{d.clusters.map(c => <li key={c.id}>{c.parent ? '↳ ' : ''}<b>{c.phrase}</b> · {fmt(c.members)} files<br /><span className="muted">{c.headline}</span></li>)}</ul>
          {d.unclustered_files.length > 0 && <><h3>Files that belong to no cluster ({d.unclustered_files.length})</h3><ul className="edges">{d.unclustered_files.map(u => <li key={u.doc_id}><a href="#" onClick={e => { e.preventDefault(); onPreview(`/view/${u.doc_id}`) }}>{u.file_name}</a></li>)}</ul></>}
        </>
      ) : (
        <>
          {d.summary.top_terms?.length > 0 && <p><b>Words most of them share:</b> {d.summary.top_terms.join(', ')}</p>}
          <details open><summary>Similarities</summary>
            {d.similarities.headings.length > 0 && <><h4>Headings in many of the documents</h4><ul className="edges">{d.similarities.headings.map((h, i) => <li key={i}><L link={h.link} onPreview={onPreview}>{h.heading}</L> <span className="badge">{h.documents} docs</span></li>)}</ul></>}
            {d.similarities.sentences.length > 0 && <><h4>Wording they share</h4><ul className="edges">{d.similarities.sentences.map((h, i) => <li key={i}><q>{h.text}</q> <span className="badge">{h.documents} docs</span> <L link={h.link} onPreview={onPreview}>open</L></li>)}</ul></>}
            {d.similarities.companies.length > 0 && <p><b>Companies named in many:</b> {d.similarities.companies.map(c => `${c.name} (${c.documents})`).join('; ')}</p>}
            {d.similarities.numbers.length > 0 && <><h4>Numbers that appear in several documents</h4><ul className="edges">{d.similarities.numbers.map((n, i) => <li key={i}><L link={n.link} onPreview={onPreview}><b>{n.text}</b></L> <span className="badge">{n.documents} docs</span> <span className="muted">{n.context}</span></li>)}</ul></>}
            {d.similarities.sheet_names?.length > 0 && <p><b>Sheets they share:</b> {d.similarities.sheet_names.map(s => `${s.name} (${s.workbooks})`).join('; ')}</p>}
            {d.similarities.column_headers?.length > 0 && <p><b>Column headers they share:</b> {d.similarities.column_headers.map(s => `${s.name} (${s.workbooks})`).join('; ')}</p>}
            {!d.similarities.headings.length && !d.similarities.sentences.length && !d.similarities.companies.length && !d.similarities.sheet_names?.length && <p className="muted">No heading, sentence or company is shared by enough of these documents.</p>}
          </details>
          <details><summary>Differences ({fmt(d.differences.documents_listed)} documents{d.differences.date_range ? `, ${d.differences.date_range[0]} to ${d.differences.date_range[1]}` : ''})</summary>
            <table><thead><tr><th>Document</th><th>What sets it apart</th></tr></thead><tbody>{d.differences.per_document.map(x => (
              <tr key={x.doc_id}><td><a href="#" onClick={e => { e.preventDefault(); onPreview(`/view/${x.doc_id}`) }}>{x.file_name}</a>{x.date ? <span className="muted"> · {x.date}</span> : null}</td>
                <td className="muted">{[x.distinct_terms.length ? `words: ${x.distinct_terms.join(', ')}` : '', x.only_in_this_document.headings.length ? `headings only here: ${x.only_in_this_document.headings.join('; ')}` : '', x.only_in_this_document.numbers.length ? `numbers only here: ${x.only_in_this_document.numbers.join(', ')}` : '',
                  x.only_in_this_document.companies.length ? `names only here: ${x.only_in_this_document.companies.join('; ')}` : '', x.only_in_this_document.sheets?.length ? `sheets only here: ${x.only_in_this_document.sheets.join('; ')}` : ''].filter(Boolean).join(' · ')}</td></tr>))}</tbody></table>
          </details>
          <details><summary>Numbers ({Object.entries(d.numbers.counts).map(([k, n]) => `${fmt(n)} ${k}`).join(', ') || 'none'})</summary>
            {d.numbers.largest_dollar_amounts.length > 0 && <><h4>Largest dollar amounts</h4><ul className="edges">{d.numbers.largest_dollar_amounts.map((n, i) => <li key={i}><L link={n.link} onPreview={onPreview}><b>{n.text}</b></L> <span className="muted">{n.context}</span></li>)}</ul></>}
            {d.numbers.common_percentages.length > 0 && <p><b>Common percentages:</b> {d.numbers.common_percentages.map(p => `${p.text} (${p.occurrences})`).join(', ')}</p>}
          </details>
          <details><summary>Tables ({fmt(d.tables.count)} in {fmt(d.tables.documents_with_tables)} documents)</summary>
            {d.tables.layouts_repeated_across_documents.length > 0 && <p><b>Layouts that repeat:</b> {d.tables.layouts_repeated_across_documents.map(l => `${l.header.join(' | ')} (${l.documents} docs)`).join('; ')}</p>}
            <ul className="edges">{d.tables.largest.map((t, i) => <li key={i}><L link={t.link} onPreview={onPreview}><b>{t.file_name}</b></L> · table {t.table_index + 1}: {t.summary}{t.introduced_by ? <span className="muted"> · after “{t.introduced_by.slice(0, 80)}”</span> : null}
              <br /><span className="muted">{t.first_rows.map(r => r.join(' | ')).join('  /  ')}</span></li>)}</ul>
          </details>
          <details><summary>Figures ({fmt(d.figures.images_in_documents)} images in {fmt(d.figures.documents_with_images)} documents)</summary>
            {d.figures.captions.length ? <ul className="edges">{d.figures.captions.map((c, i) => <li key={i}><L link={c.link} onPreview={onPreview}>{c.caption}</L> <span className="muted">{c.file_name}</span></li>)}</ul> : <p className="muted">No figure captions; images have no text.</p>}
          </details>
          {d.excel && (
            <details open><summary>Excel: {fmt(d.excel.workbooks)} workbooks, {fmt(d.excel.formulas)} formulas</summary>
              <p className="muted">{Object.entries(d.excel.formula_status).map(([k, n]) => `${fmt(n)} ${k}`).join(', ')}. {d.excel.note}</p>
              {d.excel.documents_cited_by_cells.length > 0 && <p><b>Documents their cells cite:</b> {d.excel.documents_cited_by_cells.map((c, i) => <span key={i}><L link={c.link} onPreview={onPreview}>document {c.doc_id}</L> ({c.refs}){i < d.excel.documents_cited_by_cells.length - 1 ? '; ' : ''}</span>)}</p>}
              <table><thead><tr><th>Workbook</th><th>Sheets</th><th>Formulas (example)</th></tr></thead><tbody>{d.excel.workbook_details.map(w => (
                <tr key={w.doc_id}><td><L link={{ doc_id: w.doc_id, preview: `/view/${w.doc_id}` }} onPreview={onPreview}>{w.file_name}</L></td><td className="muted">{w.sheets.map(s => `${s.name} (${s.rows})`).join(', ')}</td>
                  <td>{w.formulas.slice(0, 2).map((x, i) => <div key={i}><code style={{ fontSize: 11 }}>{x.sheet}!{x.cell} {x.formula}</code> <span className="badge">{x.status}</span> <a href={x.link.sheet_api} target="_blank" rel="noreferrer">sheet data</a></div>)}</td></tr>))}</tbody></table>
            </details>
          )}
          <details><summary>Documents in this cluster ({fmt(d.member_count)})</summary>
            <ul className="edges">{d.members.map(m => <li key={m.doc_id}><a href="#" onClick={e => { e.preventDefault(); onPreview(`/view/${m.doc_id}`) }}>{m.file_name}</a> <span className="badge">{m.type}</span></li>)}</ul>
          </details>
        </>
      )}
      {preview && <><h4>Preview</h4><iframe key={preview} title="Document" sandbox="allow-same-origin" src={preview} style={{ width: '100%', height: 460, border: '1px solid var(--line)', borderRadius: 6 }} /></>}
    </div>
  )
}

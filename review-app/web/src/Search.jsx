import { useEffect, useState } from 'react'
import { useJson, fmt } from './api.js'

const TYPE_NAMES = { docx: 'Word', xlsx: 'Excel', pptx: 'PowerPoint', txt: 'Text', eml: 'Email' }

export default function Search() {
  const [text, setText] = useState('')
  const [q, setQ] = useState('')           // the query that was submitted
  const [any, setAny] = useState(false)
  const [deal, setDeal] = useState('')
  const [type, setType] = useState('')
  const [page, setPage] = useState(0)
  const [selected, setSelected] = useState(null)

  const url = q ? `/api/search?${new URLSearchParams({ q, deal, type, page, ...(any ? { any: '1' } : {}) })}` : null
  const { data, error } = useJson(url)
  useEffect(() => { setSelected(null) }, [url])

  const submit = e => { e.preventDefault(); setQ(text.trim()); setDeal(''); setType(''); setPage(0) }
  const hit = data?.hits?.find(h => h.id === selected) ?? data?.hits?.[0]
  const pages = data ? Math.ceil(data.matching / 20) : 0
  const pick = (label, value, set, counts, name = v => v) => (
    <select aria-label={label} value={value} onChange={e => { set(e.target.value); setPage(0) }}>
      <option value="">{label}: all ({fmt(data?.total ?? 0)})</option>
      {Object.entries(counts ?? {}).sort((a, b) => b[1] - a[1]).map(([k, n]) => <option key={k} value={k}>{name(k)} ({fmt(n)})</option>)}
    </select>
  )

  return (
    <main className="review">
      <form className="bar" onSubmit={submit} role="search">
        <input aria-label="Search the data room" autoFocus size={44} placeholder='Search all documents, e.g. HO-14327  or  "thomson reuters"  or  ostmark -tax'
          value={text} onChange={e => setText(e.target.value)} />
        <button type="submit">Search</button>
        <label><input type="checkbox" checked={any} onChange={e => { setAny(e.target.checked); setPage(0) }} /> any word</label>
        {data?.hits && <>{pick('Deal', deal, setDeal, data.deals)}{pick('Type', type, setType, data.types, k => TYPE_NAMES[k] ?? k)}</>}
        {data?.hits && <span className="muted">{fmt(data.matching)} documents, best match first (BM25)</span>}
      </form>
      {!q && <p className="note">Searches the full text and file names of every document (37,636) with a BM25 index. Words are ANDed; use "quotes" for a phrase, <code>OR</code> between words, <code>*</code> for a prefix, <code>-word</code> to exclude. Stemming is on, so "payments" also finds "payment".</p>}
      {error && <p className="empty">Could not search: {error}</p>}
      {data?.error && <p className="empty">{data.error}</p>}
      {data?.hits && data.hits.length === 0 && <p className="empty">No documents match.</p>}
      {data?.hits?.length > 0 && (
        <div className="panes risk">
          <ul className="leads results">
            {data.hits.map(h => (
              <li key={h.id}>
                <button className={h === hit ? 'on' : ''} onClick={() => setSelected(h.id)}>
                  <b>{h.name}</b>
                  <small>{h.deal} · {TYPE_NAMES[h.type]} · score {h.score} · {fmt(h.count)} {h.count === 1 ? 'match' : 'matches'}</small>
                  <span className="snip" dangerouslySetInnerHTML={{ __html: h.snippet }} />
                </button>
              </li>
            ))}
            <li className="pager">
              <button disabled={page === 0} onClick={() => setPage(page - 1)}>◀ Prev</button>
              <span className="muted"> page {page + 1} of {fmt(pages)} </span>
              <button disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>Next ▶</button>
            </li>
          </ul>
          {hit && <section className="pane"><iframe key={hit.id} title={hit.name} sandbox="allow-same-origin" src={`/view/${hit.id}?${new URLSearchParams({ q })}`} /></section>}
        </div>
      )}
    </main>
  )
}

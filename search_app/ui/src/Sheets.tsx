import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'

type Cell = string | number | boolean | null | { value: string | number | null; formula: string }
type Hit = { place: number; book: string; folder: string; sheet: string; score: number; rows: number; found: { row: number; text: string }[]; right: boolean; right_book: boolean }
type Found = { sheets: number; words: { word: string; sheets: number }[]; hits: Hit[]; place: number | null; book_place: number | null; in_excel: boolean; known: boolean }
type Sheet = { name: string; sql_table: string; rows: number; cols: number; header_row: number; headers: string[]; formula_count: number }
type Range = { sheet: string; total_rows: number; range: [number, number]; rows: { row: number; cells: Record<string, Cell> }[] }
type Audit = { total_sheets: number; total_formulas: number; total_mismatches: number; total_notes_flagged: number; sheets: { sheet: string; mismatches: { cell: string; formula: string; cached: number; computed: number; diff: number }[]; excel_errors: { cell: string; error: string }[]; notes_and_flags: { cell: string; text: string }[] }[] }
type Q = { id: string; title: string; full: string; known: string }
type Ready = { id: string; title: string; full: string; known: string; excel: boolean; note?: string; query: { book: string; sheet: string; row: number; sql: string; result: unknown; place?: { title: number | null; full: number | null } } | null }
type Stage = 'S5' | 'S2' | 'S1' | 'S4' | 'S3'
const STAGES: [Stage, string, string][] = [
  ['S5', 'Find the sheet', 'BM25 over all sheets. The sheet name counts 10 times, the column headings 5 times.'],
  ['S2', 'Read cells', 'List the sheets of a workbook and read rows.'],
  ['S1', 'SQL', 'Sum, average and filter. Every sheet is a table.'],
  ['S4', 'Python', 'Other math on one workbook, in a few lines.'],
  ['S3', 'Check formulas', 'Finds totals that don’t add up, error cells and warning notes.']]
const run = <T,>(tool: string, args: object) => api<{ ms: number; out: T }>('/api/xlsx/tool', { tool, args }), num = (n: number) => n.toLocaleString('en-US')
const text = (v: unknown): string => v === null || v === undefined ? '' : typeof v === 'number' ? (Number.isInteger(v) && Math.abs(v) >= 10000 ? num(v) : String(v)) : typeof v === 'object' ? JSON.stringify(v) : String(v)

function Table({ rows, heads }: { rows: Record<string, unknown>[]; heads: string[] }) {
  return <div className="scroll tall" tabIndex={0} aria-label="Result"><table className="grid"><thead><tr>{heads.map(h => <th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((r, i) => <tr key={i}>{heads.map(h => <td key={h}>{text(r[h])}</td>)}</tr>)}</tbody></table></div>
}
const same = (rows: unknown): rows is Record<string, unknown>[] => Array.isArray(rows) && rows.length > 0 && rows.every(r => r && typeof r === 'object' && !Array.isArray(r))

export default function Sheets() {
  const [stage, setStage] = useState<Stage>('S5'), [books, setBooks] = useState<{ name: string; folder: string }[]>([]), [qs, setQs] = useState<Q[]>([]), [qid, setQid] = useState(''), [q, setQ] = useState('RSU grant exceeded plan reserve'), [found, setFound] = useState<Found | null>(null)
  const [book, setBook] = useState(''), [list, setList] = useState<Sheet[]>([]), [sheet, setSheet] = useState(''), [from, setFrom] = useState(1), [range, setRange] = useState<Range | null>(null)
  const [sql, setSql] = useState(''), [table, setTable] = useState<{ columns: string[]; rows: Record<string, unknown>[]; row_count: number } | null>(null), [code, setCode] = useState(''), [result, setResult] = useState<{ v: unknown } | null>(null), [audit, setAudit] = useState<Audit | null>(null)
  const [busy, setBusy] = useState(''), [err, setErr] = useState(''), opened = useRef(''), [ready0, setReady0] = useState<Ready[]>([]), [show, setShow] = useState('sql'), [word, setWord] = useState(''), [asked, setAsked] = useState<Ready | null>(null), top = useRef<HTMLDivElement>(null)
  useEffect(() => { api<{ books: { name: string; folder: string }[] }>('/api/xlsx/books').then(d => setBooks(d.books)).catch(e => setErr(e.message)); api<{ rows: Q[] }>('/api/try/questions').then(d => setQs(d.rows)).catch(() => {}); api<{ rows: Ready[] }>('/api/xlsx/queries').then(d => setReady0(d.rows)).catch(() => {}) }, [])
  const act = useCallback(async (say: string, f: () => Promise<void>) => { setBusy(say); setErr(''); try { await f() } catch (e) { setErr((e as Error).message) } finally { setBusy('') } }, [])
  const search = (t: string, id: string) => act(found ? 'Searching…' : 'Searching. The first time, all 893 workbooks are read, which takes about half a minute.', async () => setFound(await api<Found>(`/api/xlsx/search?q=${encodeURIComponent(t)}&id=${id}`)))
  const read = async (b: string, s: string, a: number) => { const d = (await run<Range>('read_range', { workbook: b, sheet: s, start_row: a, end_row: a + 49 })).out; setRange(d); setFrom(d.range[0]) }
  const pick = (s: Sheet) => { setSheet(s.name); setSql(`SELECT *\nFROM ${s.sql_table}\nLIMIT 20`); setCode(`rows = sheets[${JSON.stringify(s.name)}]\nresult = {"rows": len(rows), "columns": list(rows[0].keys()) if rows else []}`); setTable(null); setResult(null) }
  const open = (b: string, s = '', row = 1, go?: Stage) => act('Opening the workbook…', async () => {
    const l = (await run<{ sheets: Sheet[] }>('list_sheets', { workbook: b })).out.sheets; opened.current = b; setBook(b); setList(l); setAudit(null); setRange(null); if (go) setStage(go)
    const x = l.find(y => y.name === s) ?? l[0]; if (x) { pick(x); await read(b, x.name, Math.max(1, row)) } })
  const answer = (r: Ready) => { const x = r.query!; setAsked(r); top.current?.scrollIntoView({ block: 'start' }); act('Running the query…', async () => {
    if (opened.current !== x.book) { const l = (await run<{ sheets: Sheet[] }>('list_sheets', { workbook: x.book })).out.sheets; opened.current = x.book; setBook(x.book); setList(l); setAudit(null); setRange(null) }
    setSheet(x.sheet); setSql(x.sql); setCode(`rows = sheets[${JSON.stringify(x.sheet)}]\nresult = rows[:3]`); setResult(null); setTable((await run<{ columns: string[]; rows: Record<string, unknown>[]; row_count: number }>('query_sql', { workbook: x.book, sql: x.sql })).out); await read(x.book, x.sheet, 1) }) }
  const readyById = new Map(ready0.map(r => [r.id, r]))
  const pickQuestion = (id: string) => {
    const x = qs.find(y => y.id === id)
    setQid(id)
    if (!x) { setAsked(null); return }
    setQ(x.title)
    const r = readyById.get(id)
    if (r?.query) {
      setStage('S1')
      answer(r)
    } else {
      setAsked(null)
      setStage('S5')
      search(x.title, x.id)
    }
  }
  const made = ready0.filter(r => r.query), xl = ready0.filter(r => r.excel), rowsQ = ready0.filter(r => (show === 'sql' ? r.query : show === 'none' ? !r.query : true) && `${r.id} ${r.title} ${r.full} ${r.query?.book ?? ''}`.toLowerCase().includes(word.toLowerCase())), near = made.filter(r => r.query!.place?.full && r.query!.place.full <= 5).length
  const known = books.some(b => b.name === book), now = list.find(s => s.name === sheet), ready = known && opened.current === book && list.length > 0, cols = range ? [...new Set(range.rows.flatMap(r => Object.keys(r.cells).map(c => c.replace(/\d+/g, ''))))].sort((a, b) => a.length - b.length || a.localeCompare(b)) : [], question = qs.find(x => x.id === qid), activeReady = qid ? readyById.get(qid) : undefined
  return <>
    <fieldset className="stages"><legend>Which tool?</legend>{STAGES.map(([k, n, w]) => {
      const routed = activeReady?.query ? k === 'S1' : question ? (k === 'S5' && (!activeReady || activeReady.excel)) : false
      return <label key={k} className={stage === k ? 'on' : ''}><input type="radio" name="stage" value={k} checked={stage === k} onChange={() => { setStage(k); setErr('') }} /><span><b>{k} {n}</b>{routed && <small style={{ color: 'var(--teal)', fontWeight: 700, display: 'block' }}>Answered this query</small>}<small>{w}</small></span></label>
    })}</fieldset>

    <section>
      <div className="pick3"><label>Question with a known answer <select value={qid} onChange={e => pickQuestion(e.target.value)}><option value="">None, just search</option>{qs.map(x => {
        const r = readyById.get(x.id)
        const tag = r?.query ? '[S1 SQL] ' : r?.excel ? '[S5 Sheet] ' : ''
        return <option key={x.id} value={x.id}>{tag}{x.title}</option>
      })}</select></label></div>
      {question && <p>{question.full}<br /><small>Known answer: {question.known}</small></p>}
    </section>

    {stage === 'S5' ? <section>
      <form onSubmit={e => { e.preventDefault(); if (q.trim()) search(q, qid) }}><label className="wide">Search the sheets<input type="text" value={q} onChange={e => setQ(e.target.value)} /></label><button className="solid" disabled={!!busy || !q.trim()}>Search</button></form></section>
      : <section><form onSubmit={e => { e.preventDefault(); if (known) open(book) }}><label className="wide">Workbook<input type="text" list="books" value={book} onChange={e => setBook(e.target.value)} placeholder="Type a part of the name, or find one with S5" /></label><datalist id="books">{books.map(b => <option key={b.name} value={b.name}>{b.folder}</option>)}</datalist><button className="solid" disabled={!!busy || !known}>Open</button></form>
        {ready && stage !== 'S3' && <div className="pick3"><label>Sheet <select value={sheet} onChange={e => { const s = list.find(x => x.name === e.target.value)!; pick(s); act('Reading…', () => read(book, s.name, 1)) }}>{list.map(s => <option key={s.name} value={s.name}>{s.name} ({s.rows} rows)</option>)}</select></label></div>}
        {!ready && !busy && <p className="soft">Open a workbook first. {stage !== 'S2' && 'This tool works inside one workbook.'}</p>}</section>}

    <div ref={top} />{stage === 'S1' && asked && <div className="paper"><b>{asked.full}</b><br /><small>Known answer: {asked.known}</small></div>}
    {busy && <p className="note" role="status">{busy}</p>}{err && <p className="note bad errs" role="alert">{err}</p>}

    {stage === 'S5' && found && <section aria-live="polite">
      {found.known && <p className="verd">{!found.in_excel ? <b>No workbook is known to have this answer. Look for it in the Word files.</b> : found.place && found.place <= 5 ? <b className="yes">Found: the right sheet is at place {found.place}</b> : <b className="no">{found.place ? `The right sheet is only at place ${found.place}. The pipeline looks at 5` : 'The right sheet is not in the first 200'}</b>}{found.in_excel && found.book_place && found.book_place !== found.place && <span className="soft"> The right workbook appears at place {found.book_place}.</span>}</p>}
      <p>{found.words.map(w => <span key={w.word} className="chip wd1"><b>{w.word}</b> {w.sheets ? `${num(w.sheets)} sheets` : 'nowhere'}</span>)}</p>
      {found.hits.map(h => <div key={h.place} className={`paper sheethit${h.right ? ' good' : ''}`}><div><b>{h.place}. {h.sheet}</b> {h.right ? <span className="chip top">Right sheet</span> : h.right_book && <span className="chip deep">Right workbook, other sheet</span>}<br /><small>{h.book} · score {h.score} · {h.rows} rows</small></div><button onClick={() => open(h.book, h.sheet, 1, 'S2')} disabled={!!busy}>Open</button>
        <ul>{h.found.map(r => <li key={r.row}><small>Row {r.row}:</small> {r.text}</li>)}</ul></div>)}
      {!found.hits.length && <p className="soft">No sheet has any of these words.</p>}<p className="soft">The first 10 of {num(found.sheets)} sheets. The pipeline gives the model the first 5.</p></section>}

    {ready && stage === 'S2' && range && <section><h2>{range.sheet}</h2><div className="row"><button disabled={!!busy || range.range[0] <= 1} onClick={() => act('Reading…', () => read(book, sheet, Math.max(1, from - 50)))}>Earlier rows</button><button disabled={!!busy || range.range[1] >= range.total_rows} onClick={() => act('Reading…', () => read(book, sheet, range.range[1] + 1))}>Later rows</button><span className="soft">Rows {range.range[0]} to {range.range[1]} of {range.total_rows}</span></div>
      <div className="scroll tall" tabIndex={0} aria-label="Cells"><table className="grid"><thead><tr><th></th>{cols.map(c => <th key={c}>{c}</th>)}</tr></thead><tbody>{range.rows.map(r => <tr key={r.row} className={r.row === now?.header_row ? 'headrow' : ''}><th>{r.row}</th>{cols.map(c => { const v = r.cells[c + r.row]; return <td key={c}>{v && typeof v === 'object' ? <>{text(v.value)}<br /><code>={v.formula}</code></> : text(v)}</td> })}</tr>)}</tbody></table></div></section>}

    {ready && stage === 'S1' && <section><label className="area">SQL, reading only<textarea rows={5} spellCheck={false} value={sql} onChange={e => setSql(e.target.value)} /></label><p className="row"><button className="solid" disabled={!!busy || !sql.trim()} onClick={() => act('Running…', async () => setTable((await run<{ columns: string[]; rows: Record<string, unknown>[]; row_count: number }>('query_sql', { workbook: book, sql })).out))}>Run SQL</button></p>
      {table && <><p>{num(table.row_count)} {table.row_count === 1 ? 'row' : 'rows'}{table.row_count >= 200 && ', cut at 200'}</p><Table rows={table.rows} heads={table.columns} /></>}
      <details className="why"><summary>Tables in this workbook</summary><ul className="fly">{list.map(s => <li key={s.name}><button className="link" onClick={() => { setAsked(null); pick(s) }}>{s.sql_table}</button> <small>{s.name}, {s.rows} rows: {s.headers.join(', ')}</small></li>)}</ul><p className="soft">In SQL, a column name is in lower case with _ between the words. An error message lists the exact names.</p></details></section>}

    {stage === 'S1' && ready0.length > 0 && <section><h2>Number questions as SQL</h2><p><b>{made.length}</b> of the {xl.length} number questions with an answer in Excel have a query that returns the right number. The other {ready0.length - xl.length} number questions have their answer only in Word or text files.</p>
      <p className="soft">A script wrote them backwards: it looked for the known number and built the query that reads this cell. So they show that SQL can answer these questions, and they are the answer key for a model that has to write the SQL itself. That model also has to find the sheet first: with the full question, S5 has a right sheet in its first 5 for {near} of the {made.length}.</p>
      <div className="pick3"><label>Show <select value={show} onChange={e => setShow(e.target.value)}><option value="sql">With a query</option><option value="none">Without a query</option><option value="all">All number questions</option></select></label><label>Find <input value={word} onChange={e => setWord(e.target.value)} placeholder="rent, RSU, Cavalry…" /></label><span className="soft">{rowsQ.length} questions</span></div>
      <div className="scroll"><table className="allq sqls"><thead><tr><th>Question</th><th>Workbook</th><th>SQL</th><th>Result</th><th>Run it</th></tr></thead><tbody>{rowsQ.map(r => <tr key={r.id}><td><small>{r.id} · {r.title}</small><br />{r.full}</td>{r.query ? <><td><small>{r.query.book}</small></td><td><pre>{r.query.sql}</pre></td><td><b>{text(r.query.result).slice(0, 160)}</b></td><td><button disabled={!!busy} onClick={() => answer(r)}>Run</button></td></> : <td colSpan={4} className="soft">{r.excel ? r.note ?? 'The number is in a workbook, but no simple query reads it' : 'The answer is only in Word or text files'}</td>}</tr>)}</tbody></table></div></section>}

    {ready && stage === 'S4' && <section><label className="area">Python: put what you want to see into “result”<textarea rows={8} spellCheck={false} value={code} onChange={e => setCode(e.target.value)} /></label><p className="row"><button className="solid" disabled={!!busy || !code.trim()} onClick={() => act('Running…', async () => setResult({ v: (await run<{ result: unknown }>('run_analysis', { workbook: book, code })).out.result }))}>Run Python</button></p>
      {result && (same(result.v) ? <Table rows={result.v} heads={[...new Set(result.v.flatMap(r => Object.keys(r)))]} /> : <pre className="note">{typeof result.v === 'string' ? result.v : JSON.stringify(result.v, null, 2)}</pre>)}
      <p className="soft"><code>sheets["name"]</code> is a list of rows, each with its column headings. No files, no internet, and it stops after 20 seconds.</p></section>}

    {ready && stage === 'S3' && <section><p className="row"><button className="solid" disabled={!!busy} onClick={() => act('Checking…', async () => setAudit((await run<Audit>('formula_audit', { workbook: book })).out))}>Check this workbook</button></p>
      {audit && <><p className="verd">{audit.total_mismatches ? <b className="no">{audit.total_mismatches} totals don’t add up</b> : audit.total_formulas ? <b className="yes">All sums add up</b> : <b>This workbook has no formulas, so there are no sums to check</b>}</p><p>{num(audit.total_formulas)} formulas in {audit.total_sheets} sheets, {audit.total_notes_flagged} notes worth reading.</p>
        {audit.sheets.map(s => <div key={s.sheet} className="paper chg"><b>{s.sheet}</b><ul>{s.mismatches.map(m => <li key={m.cell}>{m.cell}: the file says {text(m.cached)}, the sum is {text(m.computed)} <code>={m.formula}</code></li>)}{s.excel_errors.map(e => <li key={e.cell}>{e.cell}: {e.error}</li>)}{s.notes_and_flags.map(n => <li key={n.cell}>{n.cell}: {n.text}</li>)}</ul></div>)}</>}</section>}
  </>
}

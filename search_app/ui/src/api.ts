let staticMode = false
const cache = new Map<string, unknown>()

async function loadStatic<T>(file: string): Promise<T> {
  if (cache.has(file)) return cache.get(file) as T
  const r = await fetch(`/static/${file}`)
  if (!r.ok) throw new Error(`Static snapshot not available (${file}). Run python3 search_app/server.py for live queries.`)
  const data = await r.json()
  cache.set(file, data)
  return data as T
}

async function staticApi<T>(url: string, body?: unknown): Promise<T> {
  if (body !== undefined) {
    throw new Error('Static demo mode — live runs and tool calls require the local server: python3 search_app/server.py')
  }
  const u = new URL(url, location.origin)
  const p = u.pathname

  if (p === '/api/state') return loadStatic<T>('state.json')
  if (p === '/api/benchmark') return loadStatic<T>('benchmark.json')
  if (p === '/api/summary') return loadStatic<T>('summary.json')
  if (p === '/api/failures') return loadStatic<T>('failures.json')
  if (p === '/api/questions') return loadStatic<T>('questions.json')
  if (p === '/api/extraction') return loadStatic<T>('extraction.json')
  if (p === '/api/rooms') return loadStatic<T>('rooms.json')
  if (p === '/api/excel') return loadStatic<T>('excel.json')
  if (p === '/api/lab') return loadStatic<T>('lab.json')
  if (p === '/api/agent') return loadStatic<T>('agent.json')
  if (p === '/api/try/questions') return loadStatic<T>('try_questions.json')
  if (p === '/api/xlsx/books') return loadStatic<T>('xlsx_books.json')
  if (p === '/api/xlsx/queries') return loadStatic<T>('xlsx_queries.json')
  if (p === '/api/bm25/example') return loadStatic<T>('bm25_example.json')

  if (p === '/api/bm25') {
    const q = u.searchParams.get('q') || ''
    const clue = u.searchParams.get('clue') || ''
    const steps = await loadStatic<Record<string, unknown>>('bm25_steps.json')
    const hit = steps[`${q}|${clue}`]
    if (hit) return hit as T
    throw new Error('Static demo mode — custom BM25 queries require the local server: python3 search_app/server.py')
  }
  if (p === '/api/bm25/clues') {
    const pid = u.searchParams.get('p') || ''
    const clues = await loadStatic<Record<string, unknown>>('bm25_clues.json')
    return (clues[pid] ?? []) as T
  }

  if (p === '/api/boxes') {
    const method = u.searchParams.get('method') || 'bm25'
    const key = u.searchParams.get('key') || `${method}|0|0|0`
    const answers = u.searchParams.get('answers') === '1'
    const idx = await loadStatic<Record<string, { keys: { key: string; answers: boolean; file: string }[] }>>('boxes/index.json')
    const entries = idx[method]?.keys ?? []
    const exact = entries.find(e => e.key === key && e.answers === answers)
      ?? entries.find(e => e.key === key)
      ?? entries[0]
    if (exact) return loadStatic<T>(`boxes/${exact.file}`)
    throw new Error('Static snapshot missing for this model combination.')
  }

  const runMatch = p.match(/^\/api\/run\/([\w-]+)$/)
  if (runMatch) {
    return loadStatic<T>(`runs/${runMatch[1]}.json`)
  }

  throw new Error('Static demo mode — this endpoint requires the local server: python3 search_app/server.py')
}

export async function api<T>(url: string, body?: unknown): Promise<T> {
  if (staticMode) return staticApi<T>(url, body)
  let r: Response
  try {
    r = await fetch(url, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  } catch {
    staticMode = true
    return staticApi<T>(url, body)
  }
  const ct = r.headers.get('content-type') || ''
  if (!ct.includes('application/json')) {
    staticMode = true
    return staticApi<T>(url, body)
  }
  const d = await r.json().catch(() => ({ error: `The server answered ${r.status}.` }))
  if (!r.ok) {
    if (r.status === 404 || r.status === 405) {
      staticMode = true
      return staticApi<T>(url, body)
    }
    throw new Error(d.error ?? `The server answered ${r.status}.`)
  }
  return d
}

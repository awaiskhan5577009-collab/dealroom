export async function api<T>(url: string, body?: unknown): Promise<T> {
  let r: Response
  try { r = await fetch(url, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }) }
  catch { throw new Error('The server isn’t answering. Start it with: python3 search_app/server.py') }
  const d = await r.json().catch(() => ({ error: `The server answered ${r.status}.` }))
  if (!r.ok) throw new Error(d.error ?? `The server answered ${r.status}.`)
  return d
}

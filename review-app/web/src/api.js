import { useEffect, useState } from 'react'

export function useJson(url) {
  const [state, setState] = useState({ url: null, data: null, error: null })
  useEffect(() => {
    if (!url) return
    let live = true
    fetch(url)
      .then(r => { if (!r.ok) throw new Error(`${r.status} ${r.statusText}`); return r.json() })
      .then(data => live && setState({ url, data, error: null }))
      .catch(e => live && setState({ url, data: null, error: e.message }))
    return () => { live = false }
  }, [url])
  return state.url === url ? state : { data: null, error: null }
}

export const fmt = n => (n == null ? '—' : n.toLocaleString())
export const TYPES = [['docx', 'Word'], ['xlsx', 'Excel'], ['pptx', 'PowerPoint'], ['txt', 'Text'], ['eml', 'Email']]
export const LEVELS = [['strict', 'Duplicates (≥80%)'], ['similar', 'Similar (≥50%)'], ['related', 'Related (≥20%)']]

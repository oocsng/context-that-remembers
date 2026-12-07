import createClient from 'openapi-fetch'
import { useEffect, useState } from 'react'
import type { components, paths } from './schema'

export const api = createClient<paths>({ baseUrl: '' })

/** openapi-fetch result -> data, or throw with the server's message (FastAPI's `detail` when it sent one) */
export async function unwrap<T>(p: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const r = await p
  if (r.error !== undefined) {
    const detail = (r.error as { detail?: unknown } | null)?.detail
    const message = typeof detail === 'string' ? detail : `${r.response.status} ${r.response.statusText}`
    throw Object.assign(new Error(message), { status: r.response.status })
  }
  return r.data as T // undefined for an empty 204
}

/** "yes" locks the suggested pair from the question's first page (earlier pages keep theirs); "no" only drops it */
export function answerProposal(sid: string, q: components['schemas']['ProposalOut'], yes: boolean) {
  const who = { speaker: q.speaker, addressee: q.addressee, scope: q.scope as 'present' | 'flashback' }
  const params = { path: { sid } }
  return yes
    ? unwrap(api.POST('/api/series/{sid}/locks', { params, body: { ...who, self_term: q.pair[0], target_term: q.pair[1], from_page: q.from_page } }))
    : unwrap(api.POST('/api/series/{sid}/proposals/dismiss', { params, body: { ...who, pair: q.pair } }))
}

/** the server answers 503 only when the redraw sidecar or its models are missing */
export const sidecarDown = (e: unknown) => (e as { status?: number }).status === 503

export function uploadForm(title: string, files: File[]): FormData {
  const form = new FormData()
  for (const f of files) form.append('files', f)
  form.append('title', title)
  return form
}

export function useApi<T>(load: () => Promise<T>, deps: unknown[]): { data?: T; error?: string; reload(): void } {
  const [state, setState] = useState<{ data?: T; error?: string }>({})
  const [tick, setTick] = useState(0)
  // an error belongs to the load that failed, not to the next one: clear it when a new load starts
  const key = [...deps, tick].join('|')
  const [seen, setSeen] = useState(key)
  if (key !== seen) {
    setSeen(key)
    setState((s) => ({ ...s, error: undefined }))
  }
  useEffect(() => {
    let live = true
    load().then(
      (data) => live && setState({ data }),
      (e: Error) => live && setState((s) => ({ ...s, error: e.message })),
    )
    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])
  return { ...state, reload: () => setTick((t) => t + 1) }
}

// Regions and patches depend only on the page image, and take seconds of CPU: asked for once per page, so StrictMode,
// toggling and coming back reuse them. A failed request is forgotten, so the next visit tries again.
// shortcut: never evicted, bound it if a tab ever holds hundreds of patched pages
const asked = new Map<string, Promise<unknown>>()
export function once<T>(key: string, load: () => Promise<T>): Promise<T> {
  let p = asked.get(key) as Promise<T> | undefined
  if (!p) {
    asked.set(key, (p = load()))
    p.catch(() => asked.delete(key))
  }
  return p
}

/** after the server dropped its caches: the next visit asks again */
export const forgetRedraws = () => asked.clear()

/** one page's answers changed on the server (a line was added): asked again on the next visit */
export const forget = (prefix: string) => [...asked.keys()].filter((k) => k.startsWith(prefix)).forEach((k) => asked.delete(k))

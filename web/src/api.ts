import createClient from 'openapi-fetch'
import { useEffect, useState } from 'react'
import type { paths } from './schema'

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

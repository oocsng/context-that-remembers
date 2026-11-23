import createClient from 'openapi-fetch'
import { useEffect, useState } from 'react'
import type { paths } from './schema'

export const api = createClient<paths>({ baseUrl: '' })

/** openapi-fetch result -> data, or throw with the server's message */
export async function unwrap<T>(p: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const r = await p
  if (r.data === undefined) throw new Error(`${r.response.status} ${r.response.statusText}`)
  return r.data
}

export function useApi<T>(load: () => Promise<T>, deps: unknown[]): { data?: T; error?: string; reload(): void } {
  const [state, setState] = useState<{ data?: T; error?: string }>({})
  const [tick, setTick] = useState(0)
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

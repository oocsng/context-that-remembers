import { useCallback, useEffect, useRef, useState } from 'react'
import { api, unwrap } from './api'
import type { components } from './schema'

export type JobOut = components['schemas']['JobOut']

/**
 * One of the server's two jobs (translation, upload): read once on mount, then every 500 ms while it runs. `version` changes when `done` or `state` does.
 * `onError` gets the message of a job that has just failed.
 */
export function useJob(onError: (message: string) => void, path: '/api/job' | '/api/upload' = '/api/job') {
  const [job, setJob] = useState<JobOut | null>(null)
  const [version, setVersion] = useState(0)
  const fails = useRef(0) // consecutive failed polls
  const seen = useRef<string | null>(null) // null until the first read: that one is not a change

  // `force`: the caller just changed server state (a reset leaves the job as it was)
  const apply = useCallback((j: JobOut | null, force: boolean) => {
    // a finished job's elapsed time tells it from the next one, which may end in the same state after the same count
    const key = j ? (j.state === 'running' ? `running:${j.done}` : `${j.state}:${j.done}:${j.elapsed_s}`) : ''
    const changed = seen.current !== key
    if (force || (seen.current !== null && changed)) setVersion((v) => v + 1)
    if (changed && j?.state === 'error' && j.error) onError(j.error)
    seen.current = key
    setJob(j)
  }, [onError])
  const get = useCallback(() => unwrap(api.GET(path)), [path])

  useEffect(() => {
    get().then((j) => apply(j, false), () => {}) // no server yet: the data hooks show their own error
  }, [get, apply])
  useEffect(() => {
    if (job?.state !== 'running') return
    let live = true
    let t: ReturnType<typeof setTimeout>
    fails.current = 0 // per job: the notice for a lost server shows again next time
    // one poll at a time: a slow answer never overlaps the next request
    const poll = () => get().then(
      (j) => {
        if (!live) return
        fails.current = 0
        apply(j, false)
      },
      () => {
        // the server died or the network dropped: without this the UI stays on "running" for good
        if (live && ++fails.current === 3) onError(`Mất kết nối với máy chủ: không cập nhật được tiến độ ${job.kind === 'upload' ? 'tải lên' : 'dịch'}.`)
      },
    ).finally(() => {
      if (live) t = setTimeout(poll, 500)
    })
    t = setTimeout(poll, 500)
    return () => {
      live = false
      clearTimeout(t)
    }
  }, [job?.state, job?.kind, get, apply, onError])

  return { job, version, refresh: () => get().then((j) => apply(j, true)) }
}

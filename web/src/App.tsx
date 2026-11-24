import { useEffect, useMemo, useState, useSyncExternalStore } from 'react'
import { flushSync } from 'react-dom'
import { CompareView } from './components/CompareView'
import { ContextView } from './components/ContextView'
import { Inspector } from './components/Inspector'
import { MetricsView } from './components/MetricsView'
import { PageCanvas } from './components/PageCanvas'
import { PageStrip } from './components/PageStrip'
import { SettingsSheet } from './components/SettingsSheet'
import { Sidebar } from './components/Sidebar'
import { Toolbar, type View } from './components/Toolbar'
import { TranslateButton, type Act } from './components/TranslateButton'
import { api, unwrap, useApi } from './api'
import { inReadingOrder, keyAction, lineHues, oneRowWidth, stepLine } from './logic'
import type { components } from './schema'
import { useJob } from './useJob'

const WIDE = '(min-width: 1200px)' // above it the sidebar is a column that collapses; below, an overlay
const useMedia = (query: string) =>
  useSyncExternalStore(
    (cb) => {
      const m = matchMedia(query)
      m.addEventListener('change', cb)
      return () => m.removeEventListener('change', cb)
    },
    () => matchMedia(query).matches,
  )

export interface AppState {
  seriesId: string | null
  pageIndex: Map<string, number> // per-series page index
  selected: string | null // bubble id
  view: View
  ledgerOn: boolean
  inspectorOpen: boolean
}

const translateBody = (a: Act, upto?: string): components['schemas']['TranslateIn'] =>
  a === 'all' ? {} : a === 'redo-all' ? { refresh: 'all' } : a === 'redo-page' ? { upto, refresh: 'page' } : { upto }

export default function App() {
  const [st, setSt] = useState<AppState>({
    seriesId: null, pageIndex: new Map(), selected: null, view: 'read', ledgerOn: true, inspectorOpen: true,
  })
  const wide = useMedia(WIDE)
  const [overlayOpen, setSidebarOpen] = useState(false) // overlay mode only
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem('sidebar') === 'off' // column mode only
    } catch {
      return false // storage blocked
    }
  })
  const sidebarOpen = !wide && overlayOpen
  const oneRow = useMedia(`(min-width: ${oneRowWidth(st.inspectorOpen, wide)}px)`)
  const [wasWide, setWasWide] = useState(wide)
  if (wide !== wasWide) {
    setWasWide(wide)
    if (wide) setSidebarOpen(false) // do not reopen the overlay when the window narrows again
  }
  const [settingsOpen, setSettingsOpen] = useState(false)
  useEffect(() => {
    if (!sidebarOpen) return
    // a dialog or popover on top owns Escape
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && !document.querySelector('dialog[open], :popover-open') && setSidebarOpen(false)
    addEventListener('keydown', esc)
    document.querySelector<HTMLElement>('.sidebar .row[aria-current="true"], .sidebar button')?.focus()
    return () => {
      removeEventListener('keydown', esc)
      document.getElementById('open-sidebar')?.focus() // the sidebar is about to hide with focus inside it
    }
  }, [sidebarOpen])

  const [notice, setNotice] = useState<string | null>(null) // a failed job or request, until the next action
  const jobs = useJob(setNotice) // jobs.version changes with the job's progress; data hooks list it as a dependency

  const sid = st.seriesId
  const series = useApi(() => unwrap(api.GET('/api/series')), [])
  const status = useApi(() => unwrap(api.GET('/api/status')), [])
  const info = series.data?.find((s) => s.id === sid)
  const state = useApi(
    () => (sid ? unwrap(api.GET('/api/series/{sid}', { params: { path: { sid } } })) : Promise.resolve(null)),
    [sid, jobs.version],
  )
  const strip = state.data && state.data.id === sid ? state.data.strip : undefined
  const index = Math.min(sid ? st.pageIndex.get(sid) ?? 0 : 0, Math.max(0, (strip?.length ?? 1) - 1))
  const pid = strip?.[index]?.page_id
  const loaded = useApi(
    () => (sid && pid ? unwrap(api.GET('/api/series/{sid}/pages/{pid}', { params: { path: { sid, pid } } })).then((page) => ({ sid, page })) : Promise.resolve(null)),
    [sid, pid, jobs.version],
  )
  // while the next page loads the previous one stays (no unmount, no flash); a failed load drops it so the error shows
  const page = loaded.data?.sid === sid && (loaded.data.page.page_id === pid || !loaded.error) ? loaded.data.page : undefined

  const hues = useMemo(() => lineHues(page?.lines, info?.speakers), [page?.lines, info?.speakers]) // one map for the canvas and the inspector
  const running = jobs.job?.state === 'running'
  const pageTranslated = !!strip?.[index]?.translated
  const act = async (a: Act) => {
    if (!sid) return
    setNotice(null)
    const path = { params: { path: { sid } } }
    try {
      const r = await (a === 'stop' ? api.POST('/api/job/stop')
        : a === 'reset' ? api.POST('/api/series/{sid}/reset', path)
        : api.POST('/api/series/{sid}/translate', { ...path, body: translateBody(a, pid) }))
      // 409: a job is already running (maybe started in another tab); showing its progress is the answer
      if (r.response.status !== 409) await unwrap(Promise.resolve(r))
      if (a === 'reset' && r.response.status !== 409) setSt((s) => ({ ...s, pageIndex: new Map(s.pageIndex).set(sid, 0), selected: null }))
      await jobs.refresh()
    } catch (e) {
      setNotice((e as Error).message)
    }
  }

  const setView = (view: View) => {
    const apply = () => setSt((s) => ({ ...s, view }))
    if ('startViewTransition' in document) document.startViewTransition(() => flushSync(apply)) // crossfade where supported
    else apply()
  }

  const goto = (i: number) => {
    if (!sid || !strip) return
    const to = Math.min(strip.length - 1, Math.max(0, i))
    if (to !== index) setSt((s) => ({ ...s, pageIndex: new Map(s.pageIndex).set(sid, to), selected: null }))
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const dialogOpen = !!document.querySelector('dialog[open], :popover-open')
      const a = keyAction(e as KeyboardEvent & { target: HTMLElement | null }, dialogOpen)
      if (a?.kind === 'page') {
        e.preventDefault()
        goto(index + a.delta)
      } else if (a?.kind === 'line' && page && st.view === 'read') { // elsewhere the arrows scroll
        e.preventDefault()
        const ids = page.lines ?? inReadingOrder(page).map((b) => ({ bubble_id: b.id }))
        setSt((s) => ({ ...s, selected: stepLine(ids, s.selected, a.delta) }))
      } else if (a?.kind === 'translate' && pid && !pageTranslated && !running) {
        e.preventDefault()
        act('page')
      } else if (a?.kind === 'settings' && !dialogOpen) {
        e.preventDefault()
        setSettingsOpen(true)
      }
    }
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  })

  const select = (id: string) => setSt((s) => ({ ...s, selected: id }))
  return (
    <div className={'app' + (st.inspectorOpen ? '' : ' no-inspector') + (wide && collapsed ? ' side-off' : '') + (oneRow ? '' : ' two-row')}>
      <Sidebar
        series={series}
        status={status}
        seriesId={sid}
        open={sidebarOpen}
        pages={strip?.length ?? 0}
        remaining={strip?.filter((p) => !p.translated).length ?? 0}
        translatable={!!info?.translatable}
        job={jobs.job}
        onAction={act}
        onSettings={() => setSettingsOpen(true)}
        onSelect={(seriesId) => {
          setSt((s) => ({ ...s, seriesId, selected: null }))
          setSidebarOpen(false)
        }}
      />
      <div className={'scrim' + (sidebarOpen ? ' open' : '')} onClick={() => setSidebarOpen(false)} />
      <div className="main">
        <Toolbar
          title={info?.title}
          index={index}
          total={strip?.length ?? 0}
          scene={strip?.[index]?.scene ?? null}
          view={st.view}
          ledgerOn={st.ledgerOn}
          inspectorOpen={st.inspectorOpen}
          onPage={(d) => goto(index + d)}
          onView={setView}
          onLedger={(ledgerOn) => setSt((s) => ({ ...s, ledgerOn }))}
          onInspector={() => setSt((s) => ({ ...s, inspectorOpen: !s.inspectorOpen }))}
          sidebarShown={wide ? !collapsed : sidebarOpen}
          onSidebar={() => {
            if (!wide) return setSidebarOpen(!sidebarOpen)
            setCollapsed(!collapsed)
            try {
              localStorage.setItem('sidebar', collapsed ? 'on' : 'off')
            } catch {} // not remembered, still toggles
          }}
        >
          {sid && (
            <TranslateButton
              translatable={!!info?.translatable}
              pages={strip?.length ?? 0}
              remaining={strip?.filter((p) => !p.translated).length ?? 0}
              pageTranslated={pageTranslated}
              hasPage={!!pid}
              job={jobs.job}
              onAction={act}
            />
          )}
        </Toolbar>
        <div className="notice" role="alert">{notice && <p>{notice}</p>}</div>
        <main className="canvas">
          {!sid && <p className="msg">Chọn một bộ truyện ở thanh bên.</p>}
          {sid && st.view === 'metrics' && <MetricsView sid={sid} strip={strip} version={jobs.version} />}
          {sid && st.view !== 'metrics' && !page && <p className="msg">{loaded.error ?? state.error ?? 'Đang tải trang…'}</p>}
          {sid && st.view === 'compare' && page && <CompareView page={page} />}
          {sid && st.view === 'context' && page && (
            <ContextView key={sid + page.page_id} page={page} sid={sid} locks={state.data?.id === sid ? state.data.locks : []} translated={state.data?.translated ?? 0} onChanged={jobs.refresh} />
          )}
          {sid && st.view === 'read' && page && <PageCanvas sid={sid} page={page} hues={hues} selected={st.selected} onSelect={select} />}
          {sid && st.view === 'read' && strip && <PageStrip strip={strip} index={index} labels={!!info?.flashback_labels} onJump={goto} />}
        </main>
      </div>
      <Inspector page={page} hues={hues} error={loaded.error ?? state.error} ledgerOn={st.ledgerOn} selected={st.selected} sid={sid} translated={state.data?.translated ?? 0} onSelect={select} onLocked={jobs.refresh} />
      <SettingsSheet
        open={settingsOpen}
        status={status.data}
        sid={sid}
        translated={state.data?.translated ?? 0}
        onClose={() => setSettingsOpen(false)}
        onApplied={() => {
          status.reload()
          jobs.refresh()
        }}
      />
    </div>
  )
}

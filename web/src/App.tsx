import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react'
import { flushSync } from 'react-dom'
import { CompareView } from './components/CompareView'
import { ConfirmDialog } from './components/ConfirmDialog'
import { ContextView } from './components/ContextView'
import { Inspector } from './components/Inspector'
import { MetricsView } from './components/MetricsView'
import { PageCanvas } from './components/PageCanvas'
import { PageStrip } from './components/PageStrip'
import { RedrawCanvas } from './components/RedrawCanvas'
import { SettingsSheet } from './components/SettingsSheet'
import { Sidebar } from './components/Sidebar'
import { Toolbar, type View } from './components/Toolbar'
import { TranslateButton, type Act } from './components/TranslateButton'
import { UploadDialog } from './components/UploadDialog'
import { UploadPreview } from './components/UploadPreview'
import type { ZoomView } from './components/Zoomable'
import { api, unwrap, useApi } from './api'
import { byPageNumber, inReadingOrder, keyAction, lineHues, oneRowWidth, openUpload, readSurface, stepLine, stepZoom } from './logic'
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
  showJa: boolean // translated pages show the Japanese original instead of the redrawn one
}

const translateBody = (a: Act, upto?: string): components['schemas']['TranslateIn'] =>
  a === 'all' ? {} : a === 'redo-all' ? { refresh: 'all' } : a === 'redo-page' ? { upto, refresh: 'page' } : { upto }

export default function App() {
  const [st, setSt] = useState<AppState>({
    seriesId: null, pageIndex: new Map(), selected: null, view: 'read', ledgerOn: true, inspectorOpen: true, showJa: false,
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
  const [wasWide, setWasWide] = useState(wide)
  if (wide !== wasWide) {
    setWasWide(wide)
    if (wide) setSidebarOpen(false) // do not reopen the overlay when the window narrows again
  }
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [zoom, setZoom] = useState(1)
  const panRef = useRef({ at: '', x: 1, y: 0 })
  const view: ZoomView = { zoom, onZoom: setZoom, panRef }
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
  const jobs = useJob(setNotice) // translate or replay
  const uploads = useJob(setNotice, '/api/upload') // its own track: ready pages can be read and translated meanwhile
  const version = jobs.version + uploads.version // changes with either one's progress; data hooks list it as a dependency
  const uploading = uploads.job?.state === 'running'

  const sid = st.seriesId
  // reloads when a job starts or ends, and as an upload's pages become ready
  const series = useApi(() => unwrap(api.GET('/api/series')), [jobs.job?.series_id, jobs.job?.state, uploads.job?.series_id, uploads.job?.state, uploads.job?.done])
  const [uploadOpen, setUploadOpen] = useState(false)
  // the upload this tab started; its series is listed once its first page is ready, and then it opens
  const [awaited, setAwaited] = useState<string | null>(null)
  // its raw pages, browsable until the one being looked at is ready. shortcut: lost on reload, and not shown again after opening another series
  const [preview, setPreview] = useState<{ sid: string; files: File[]; index: number } | null>(null)
  const arrived = series.data?.find((s) => s.id === awaited)
  const looking = preview?.sid === awaited ? preview.index : 0 // stay on the page being looked at
  if (awaited && openUpload(arrived?.pages, looking, uploading && uploads.job?.series_id === awaited)) {
    setAwaited(null)
    setPreview(null)
    const at = Math.min(looking, arrived!.pages - 1)
    setSt((s) => ({ ...s, seriesId: awaited, selected: null, pageIndex: new Map(s.pageIndex).set(awaited, at) }))
    setSidebarOpen(false)
  }
  // failed or stopped with no page ready: nothing is coming
  if (preview && uploads.job?.series_id === preview.sid && uploads.job.done === 0 && (uploads.job.state === 'error' || uploads.job.state === 'stopped')) {
    setPreview(null)
    setAwaited(null)
  }
  const peek = st.seriesId ? null : preview
  const previewPage = (i: number) => setPreview((p) => p && { ...p, index: Math.min(p.files.length - 1, Math.max(0, i)) })
  const status = useApi(() => unwrap(api.GET('/api/status')), [jobs.job?.state]) // a job's end may change the model state
  const [doomed, setDoomed] = useState<{ id: string; title: string } | null>(null) // the upload the dialog asks about
  const deleteDialog = useRef<HTMLDialogElement>(null)
  const info = series.data?.find((s) => s.id === sid)
  const state = useApi(
    () => (sid ? unwrap(api.GET('/api/series/{sid}', { params: { path: { sid } } })) : Promise.resolve(null)),
    [sid, version],
  )
  const strip = state.data && state.data.id === sid ? state.data.strip : undefined
  const index = Math.min(sid ? st.pageIndex.get(sid) ?? 0 : 0, Math.max(0, (strip?.length ?? 1) - 1))
  const pid = strip?.[index]?.page_id
  const loaded = useApi(
    () => (sid && pid ? unwrap(api.GET('/api/series/{sid}/pages/{pid}', { params: { path: { sid, pid } } })).then((page) => ({ sid, page })) : Promise.resolve(null)),
    [sid, pid, version],
  )
  // while the next page loads the previous one stays (no unmount, no flash); a failed load drops it so the error shows
  const page = loaded.data?.sid === sid && (loaded.data.page.page_id === pid || !loaded.error) ? loaded.data.page : undefined

  const nextPid = strip?.[index + 1]?.page_id
  useEffect(() => {
    if (sid && nextPid) new Image().src = `/api/series/${sid}/pages/${nextPid}/image` // the next page turn finds it in the browser cache
  }, [sid, nextPid])

  const hues = useMemo(() => lineHues(page?.lines, info?.speakers), [page?.lines, info?.speakers]) // one map for the canvas and the inspector
  const lang = st.view === 'read' && page?.lines ? (st.showJa ? 'ja' : 'vi') : undefined // no toggle without Vietnamese
  const oneRow = useMedia(`(min-width: ${oneRowWidth(st.inspectorOpen, wide, !!strip?.some((p) => p.translated))}px)`) // per series, so turning pages never flips the rows
  const toggleLang = () => {
    setNotice(null)
    setSt((s) => ({ ...s, showJa: !s.showJa }))
  }
  const running = jobs.job?.state === 'running'
  // the server keeps the ended job with its final time, until the next one starts; a reset leaves nothing it could describe
  const last = !running && jobs.job?.series_id === sid && strip?.some((p) => p.translated) ? jobs.job : null
  // pages an upload has yet to add: "translate all" follows them, and each one is billed
  const coming = uploading && uploads.job?.series_id === sid && strip ? Math.max(0, uploads.job.total - strip.length) : 0
  const pages = (strip?.length ?? 0) + coming
  const remaining = (strip?.filter((p) => !p.translated).length ?? 0) + coming
  const pageTranslated = !!strip?.[index]?.translated
  const act = async (a: Act) => {
    if (!sid && a !== 'stop') return
    setNotice(null)
    const path = { params: { path: { sid: sid! } } }
    try {
      const r = await (a === 'stop' ? api.POST('/api/job/stop')
        : a === 'reset' ? api.POST('/api/series/{sid}/reset', path)
        : api.POST('/api/series/{sid}/translate', { ...path, body: translateBody(a, pid) }))
      // 409: a job is already running (maybe started in another tab); showing its progress is the answer
      if (r.response.status !== 409) await unwrap(Promise.resolve(r))
      if (a === 'reset' && r.response.status !== 409) setSt((s) => ({ ...s, pageIndex: new Map(s.pageIndex).set(sid!, 0), selected: null }))
      await jobs.refresh()
    } catch (e) {
      setNotice((e as Error).message)
    }
  }

  const stopUpload = async () => {
    setNotice(null)
    try {
      await unwrap(api.POST('/api/upload/stop'))
      await uploads.refresh()
    } catch (e) {
      setNotice((e as Error).message)
    }
  }

  const remove = async (id: string) => {
    setNotice(null)
    try {
      await unwrap(api.DELETE('/api/series/{sid}', { params: { path: { sid: id } } }))
      setSt((s) => (s.seriesId === id ? { ...s, seriesId: null, selected: null } : s))
      series.reload()
      document.getElementById('upload-btn')?.focus() // the delete button goes away with its row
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
    if (peek) return previewPage(i)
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
        goto((peek?.index ?? index) + a.delta)
      } else if (a?.kind === 'line' && page && st.view === 'read') { // elsewhere the arrows scroll
        e.preventDefault()
        const ids = page.lines ?? inReadingOrder(page).map((b) => ({ bubble_id: b.id }))
        setSt((s) => ({ ...s, selected: stepLine(ids, s.selected, a.delta) }))
      } else if (a?.kind === 'translate' && pid && !pageTranslated && !running) {
        e.preventDefault()
        act('page')
      } else if (a?.kind === 'zoom' && page && st.view === 'read') {
        e.preventDefault()
        setZoom((z) => stepZoom(z, a.delta))
      } else if (a?.kind === 'lang' && lang) {
        e.preventDefault()
        toggleLang()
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
        pages={pages}
        remaining={remaining}
        translatable={!!info?.translatable}
        job={jobs.job}
        upload={uploads.job}
        last={last}
        onStopUpload={stopUpload}
        onAction={act}
        onSettings={() => setSettingsOpen(true)}
        onUpload={() => setUploadOpen(true)}
        onDelete={(it) => {
          setDoomed(it)
          deleteDialog.current?.showModal()
        }}
        onSelect={(seriesId) => {
          setAwaited(null) // do not jump back to the upload when its first page is ready
          setPreview(null)
          setSt((s) => ({ ...s, seriesId, selected: null }))
          setSidebarOpen(false)
        }}
      />
      <div className={'scrim' + (sidebarOpen ? ' open' : '')} onClick={() => setSidebarOpen(false)} />
      <div className="main">
        <Toolbar
          title={peek ? 'Đang tải lên' : info?.title}
          index={peek?.index ?? index}
          total={peek?.files.length ?? strip?.length ?? 0}
          scene={strip?.[index]?.scene ?? null}
          view={st.view}
          ledgerOn={st.ledgerOn}
          inspectorOpen={st.inspectorOpen}
          onPage={(d) => goto((peek?.index ?? index) + d)}
          onView={setView}
          onLedger={(ledgerOn) => setSt((s) => ({ ...s, ledgerOn }))}
          onInspector={() => setSt((s) => ({ ...s, inspectorOpen: !s.inspectorOpen }))}
          lang={lang}
          onLang={toggleLang}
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
              pages={pages}
              remaining={remaining}
              pageTranslated={pageTranslated}
              hasPage={!!pid}
              job={jobs.job}
              last={last}
              onAction={act}
            />
          )}
        </Toolbar>
        <div className="notice" role="alert">{notice && <p>{notice}</p>}</div>
        <main className="canvas">
          {!sid && !peek && <p className="msg">Chọn một bộ truyện ở thanh bên.</p>}
          {peek && <UploadPreview file={peek.files[peek.index]} label={`Trang ${peek.index + 1} / ${peek.files.length}, đang chờ đọc chữ`} />}
          {peek && <PageStrip strip={peek.files.map((_, i) => ({ page_id: String(i), translated: false, scene: null, truth: false }))} index={peek.index} labels={false} onJump={previewPage} />}
          {sid && st.view === 'metrics' && <MetricsView sid={sid} strip={strip} version={version} />}
          {sid && st.view !== 'metrics' && !page && <p className="msg">{loaded.error ?? state.error ?? 'Đang tải trang…'}</p>}
          {sid && st.view === 'compare' && page && <CompareView page={page} />}
          {sid && st.view === 'context' && page && (
            <ContextView key={sid + page.page_id} page={page} sid={sid} locks={state.data?.id === sid ? state.data.locks : []} translated={state.data?.translated ?? 0} onChanged={jobs.refresh} busy={running} />
          )}
          {sid && st.view === 'read' && page && (readSurface(!!page.lines, st.showJa) === 'redraw' ? (
            <RedrawCanvas
              sid={sid}
              page={page}
              selected={st.selected}
              ledgerOn={st.ledgerOn}
              view={view}
              onSelect={select}
              onUnavailable={(message) => {
                setNotice(message)
                setSt((s) => ({ ...s, showJa: true }))
              }}
            />
          ) : (
            <PageCanvas sid={sid} page={page} hues={hues} selected={st.selected} view={view} onSelect={select} />
          ))}
          {sid && st.view === 'read' && strip && <PageStrip strip={strip} index={index} labels={!!info?.flashback_labels} onJump={goto} />}
        </main>
      </div>
      <Inspector page={page} hues={hues} error={loaded.error ?? state.error} ledgerOn={st.ledgerOn} selected={st.selected} sid={sid} translated={state.data?.translated ?? 0} onSelect={select} onLocked={jobs.refresh} busy={running} />
      <ConfirmDialog ref={deleteDialog} title="Xoá bộ đã tải lên?" ok="Xoá" danger onOk={() => doomed && remove(doomed.id)}>
        Xoá "{doomed?.title}" cùng các ảnh đã tải lên khỏi máy này. Không hoàn tác được.
      </ConfirmDialog>
      <UploadDialog
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onStarted={(started, files) => {
          setNotice(null)
          setAwaited(started)
          setPreview({ sid: started, files: files.sort((a, b) => byPageNumber(a.name, b.name)), index: 0 })
          setSt((s) => ({ ...s, seriesId: null, selected: null }))
          uploads.refresh().catch((e: Error) => setNotice(e.message))
        }}
      />
      <SettingsSheet
        open={settingsOpen}
        status={status.data}
        sid={sid}
        busy={running}
        translated={state.data?.translated ?? 0}
        onClose={() => setSettingsOpen(false)}
        onApplied={() => {
          status.reload()
          jobs.refresh()
        }}
        onCleared={() => {
          status.reload()
          jobs.refresh() // a forced refresh: every page reloads without its translation
        }}
      />
    </div>
  )
}

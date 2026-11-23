import { useEffect, useState } from 'react'
import { Inspector } from './components/Inspector'
import { PageCanvas } from './components/PageCanvas'
import { PageStrip } from './components/PageStrip'
import { Sidebar } from './components/Sidebar'
import { Toolbar, type View } from './components/Toolbar'
import { api, unwrap, useApi } from './api'
import { inReadingOrder, keyAction, stepLine } from './logic'

export interface AppState {
  seriesId: string | null
  pageIndex: Map<string, number> // per-series page index
  selected: string | null // bubble id
  view: View
  ledgerOn: boolean
  inspectorOpen: boolean
  jobVersion: number // bumped by the job poller; data hooks list it as a dependency
}

export default function App() {
  const [st, setSt] = useState<AppState>({
    seriesId: null, pageIndex: new Map(), selected: null, view: 'read', ledgerOn: true, inspectorOpen: true, jobVersion: 0,
  })
  const [sidebarOpen, setSidebarOpen] = useState(false) // overlay mode only
  useEffect(() => {
    if (!sidebarOpen) return
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && setSidebarOpen(false)
    addEventListener('keydown', esc)
    return () => removeEventListener('keydown', esc)
  }, [sidebarOpen])

  const sid = st.seriesId
  const series = useApi(() => unwrap(api.GET('/api/series')), [])
  const info = series.data?.find((s) => s.id === sid)
  const state = useApi(
    () => (sid ? unwrap(api.GET('/api/series/{sid}', { params: { path: { sid } } })) : Promise.resolve(null)),
    [sid, st.jobVersion],
  )
  const strip = state.data && state.data.id === sid ? state.data.strip : undefined
  const index = Math.min(sid ? st.pageIndex.get(sid) ?? 0 : 0, Math.max(0, (strip?.length ?? 1) - 1))
  const pid = strip?.[index]?.page_id
  const loaded = useApi(
    () => (sid && pid ? unwrap(api.GET('/api/series/{sid}/pages/{pid}', { params: { path: { sid, pid } } })).then((page) => ({ sid, page })) : Promise.resolve(null)),
    [sid, pid, st.jobVersion],
  )
  const page = loaded.data?.sid === sid && loaded.data.page.page_id === pid ? loaded.data.page : undefined

  const goto = (i: number) => {
    if (!sid || !strip) return
    const to = Math.min(strip.length - 1, Math.max(0, i))
    if (to !== index) setSt((s) => ({ ...s, pageIndex: new Map(s.pageIndex).set(sid, to), selected: null }))
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const a = keyAction(e as KeyboardEvent & { target: HTMLElement | null }, !!document.querySelector('dialog[open]'))
      if (a?.kind === 'page') {
        e.preventDefault()
        goto(index + a.delta)
      } else if (a?.kind === 'line' && page) {
        e.preventDefault()
        const ids = page.lines ?? inReadingOrder(page).map((b) => ({ bubble_id: b.id }))
        setSt((s) => ({ ...s, selected: stepLine(ids, s.selected, a.delta) }))
      }
      // translate and settings: wired with the translate button and the settings sheet
    }
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  })

  const select = (id: string) => setSt((s) => ({ ...s, selected: id }))
  return (
    <div className={'app' + (st.inspectorOpen ? '' : ' no-inspector')}>
      <Sidebar
        series={series}
        seriesId={sid}
        open={sidebarOpen}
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
          onView={(view) => setSt((s) => ({ ...s, view }))}
          onLedger={(ledgerOn) => setSt((s) => ({ ...s, ledgerOn }))}
          onInspector={() => setSt((s) => ({ ...s, inspectorOpen: !s.inspectorOpen }))}
          onSidebar={() => setSidebarOpen(true)}
        />
        <main className="canvas">
          {!sid && <p className="msg">Chọn một bộ truyện ở thanh bên.</p>}
          {sid && st.view !== 'read' && <p className="msg">Chế độ xem này chưa có.</p>}
          {sid && st.view === 'read' && !page && <p className="msg">{loaded.error ?? state.error ?? 'Đang tải trang…'}</p>}
          {sid && st.view === 'read' && page && <PageCanvas key={sid + page.page_id} sid={sid} page={page} selected={st.selected} onSelect={select} />}
          {sid && st.view === 'read' && strip && <PageStrip strip={strip} index={index} labels={!!info?.flashback_labels} onJump={goto} />}
        </main>
      </div>
      {st.inspectorOpen && <Inspector page={page} error={loaded.error ?? state.error} ledgerOn={st.ledgerOn} selected={st.selected} onSelect={select} />}
    </div>
  )
}

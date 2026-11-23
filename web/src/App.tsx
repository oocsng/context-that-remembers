import { PanelLeft, PanelRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Sidebar } from './components/Sidebar'

export interface AppState {
  seriesId: string | null
  pageIndex: Map<string, number> // per-series page index
  selected: string | null // bubble id
  view: 'read' | 'compare' | 'context' | 'metrics'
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

  return (
    <div className={'app' + (st.inspectorOpen ? '' : ' no-inspector')}>
      <Sidebar
        seriesId={st.seriesId}
        open={sidebarOpen}
        onSelect={(seriesId) => {
          setSt((s) => ({ ...s, seriesId, selected: null }))
          setSidebarOpen(false)
        }}
      />
      <div className={'scrim' + (sidebarOpen ? ' open' : '')} onClick={() => setSidebarOpen(false)} />
      <div className="main">
        <header className="bar">
          <button className="icon-btn only-narrow" aria-label="Mở thanh bên" title="Mở thanh bên" onClick={() => setSidebarOpen(true)}>
            <PanelLeft size={16} strokeWidth={1.6} aria-hidden />
          </button>
          <span className="sp" />
          <button
            className="icon-btn"
            aria-label="Hiện bảng lời thoại"
            aria-pressed={st.inspectorOpen}
            title="Bảng lời thoại"
            onClick={() => setSt((s) => ({ ...s, inspectorOpen: !s.inspectorOpen }))}
          >
            <PanelRight size={16} strokeWidth={1.6} aria-hidden />
          </button>
        </header>
        <main className="canvas">Chọn một bộ truyện ở thanh bên.</main>
      </div>
      {st.inspectorOpen && (
        <aside className="inspector" aria-label="Lời thoại">
          <div className="head">Lời thoại</div>
          <p className="empty">Chưa có trang nào được mở.</p>
        </aside>
      )}
    </div>
  )
}

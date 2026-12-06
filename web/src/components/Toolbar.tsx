import { ChevronLeft, ChevronRight, PanelLeftClose, PanelLeftOpen, PanelRight } from 'lucide-react'
import type { ReactNode } from 'react'
import { sceneLabel } from '../logic'
import { Hint } from './Hint'
import type { components } from '../schema'

export type View = 'read' | 'compare' | 'context' | 'metrics'
const VIEWS: [View, string, string][] = [
  ['read', 'Đọc', 'Trang và lời dịch'],
  ['compare', 'So sánh', 'Bản có sổ cạnh bản không sổ'],
  ['context', 'Ngữ cảnh', 'Dữ liệu từng tầng của trang'],
  ['metrics', 'Số liệu', 'Độ chính xác của cả bộ'],
]

interface Props {
  title?: string
  index: number
  total: number
  scene: components['schemas']['PageOut']['scene']
  view: View
  ledgerOn: boolean
  inspectorOpen: boolean
  explore: boolean // explore mode: the views, the ledger switch and the inspector; off, a plain reader
  canCompare: boolean // the page has a version without the ledger to switch to
  onExplore(on: boolean): void
  sidebarShown: boolean
  lang?: 'vi' | 'ja' // what the page shows now; undefined: nothing to switch, no button
  onLang(): void
  onPage(delta: -1 | 1): void
  onView(v: View): void
  onLedger(on: boolean): void
  onInspector(): void
  onSidebar(): void
  children?: ReactNode // slot: the translate controls
}

export function Toolbar(p: Props) {
  return (
    <header className="bar">
      <button id="open-sidebar" className="icon-btn" aria-label={p.sidebarShown ? 'Đóng thanh bên' : 'Mở thanh bên'} title={p.sidebarShown ? 'Đóng thanh bên' : 'Mở thanh bên'} aria-controls="sidebar" aria-expanded={p.sidebarShown} onClick={p.onSidebar}>
        {p.sidebarShown ? <PanelLeftClose size={16} strokeWidth={1.6} aria-hidden /> : <PanelLeftOpen size={16} strokeWidth={1.6} aria-hidden />}
      </button>
      <button className="icon-btn" aria-label="Trang trước" title="Trang trước (←)" disabled={!p.total || p.index <= 0} onClick={() => p.onPage(-1)}>
        <ChevronLeft size={16} strokeWidth={1.6} aria-hidden />
      </button>
      <button className="icon-btn" aria-label="Trang sau" title="Trang sau (→)" disabled={!p.total || p.index >= p.total - 1} onClick={() => p.onPage(1)}>
        <ChevronRight size={16} strokeWidth={1.6} aria-hidden />
      </button>
      <div className="ttl">
        <h1>{p.title ?? 'Chưa chọn bộ truyện'}</h1>
        {p.total > 0 && (
          <span className="sub num">Trang {p.index + 1} / {p.total}{p.scene && ` · ${sceneLabel(p.scene)}`}</span>
        )}
      </div>
      <div className="tools">
        {p.explore && (
          <>
            <div className="seg" role="group" aria-label="Chế độ xem">
              {VIEWS.map(([v, label, what]) => (
                <button key={v} aria-pressed={p.view === v} title={what} onClick={() => p.onView(v)}>{label}</button>
              ))}
            </div>
            {/* off needs the version without the ledger, translated only on request (it costs a second call a page) */}
            <button className="switch" role="switch" aria-checked={p.ledgerOn} disabled={p.ledgerOn && !p.canCompare}
              title={p.ledgerOn && !p.canCompare ? 'Trang này chưa có bản không sổ: bật Dịch đối chiếu ở tab So sánh' : undefined}
              onClick={() => p.onLedger(!p.ledgerOn)}>
              <span className="track" aria-hidden />
              Sổ xưng hô
            </button>
            <Hint k="ledger" />
          </>
        )}
        {p.lang && (
          <button className="btn-quiet lang" aria-pressed={p.lang === 'ja'} title={p.lang === 'vi' ? 'Hiện chữ Nhật (J)' : 'Hiện tiếng Việt (J)'} onClick={p.onLang}>
            {p.lang === 'vi' ? 'Hiện chữ Nhật' : 'Hiện tiếng Việt'}
          </button>
        )}
        {p.children}
        <button className="switch explore" role="switch" aria-checked={p.explore} title="Chế độ khám phá: xem hệ thống làm việc thế nào" onClick={() => p.onExplore(!p.explore)}>
          <span className="track" aria-hidden />
          Khám phá
        </button>
      </div>
      {p.explore && (
        <button className="icon-btn" aria-label="Hiện bảng lời thoại" aria-pressed={p.inspectorOpen} title="Bảng lời thoại" onClick={p.onInspector}>
          <PanelRight size={16} strokeWidth={1.6} aria-hidden />
        </button>
      )}
    </header>
  )
}

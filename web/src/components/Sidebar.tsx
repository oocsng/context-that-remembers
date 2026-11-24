import { BookOpen, Settings } from 'lucide-react'
import { callsLabel, progressFraction, progressLabel } from '../logic'
import type { components } from '../schema'
import type { JobOut } from '../useJob'
import { Hint } from './Hint'
import type { Act } from './TranslateButton'

type SeriesOut = components['schemas']['SeriesOut']
type StatusOut = components['schemas']['StatusOut']

const NO_SPEAKERS = 'Chưa có nhãn người nói: chỉ chạy phát hiện'

interface Props {
  series: { data?: SeriesOut[]; error?: string }
  status: { data?: StatusOut; error?: string }
  seriesId: string | null
  open: boolean
  pages: number
  remaining: number // pages not translated yet
  translatable: boolean
  job: JobOut | null
  onAction(a: Act): void
  onSelect(id: string): void
  onSettings(): void
}

export function Sidebar({ series, status, seriesId, onSelect, open, pages, remaining, translatable, job, onAction, onSettings }: Props) {
  const groups = new Map<string, NonNullable<typeof series.data>>()
  for (const it of series.data ?? []) groups.set(it.group, [...(groups.get(it.group) ?? []), it])
  const s = status.data
  const running = job?.state === 'running'
  const blocked = !running && (!translatable || remaining === 0) // aria-disabled, so the title still shows why
  return (
    <nav id="sidebar" className={'sidebar' + (open ? ' open' : '')} aria-label="Bộ truyện">
      <div className="name">Manga Ja → Vi</div>
      <div className="list">
        {series.error && <p className="note">Không tải được danh sách: {series.error}</p>}
        {[...groups].map(([group, items]) => (
          <section key={group}>
            <h2>{group}</h2>
            {items.map((it) => (
              <button
                key={it.id}
                className={'row' + (it.translatable ? '' : ' dim')}
                aria-current={it.id === seriesId}
                title={it.translatable ? undefined : NO_SPEAKERS}
                onClick={() => onSelect(it.id)}
              >
                <BookOpen size={15} strokeWidth={1.6} aria-hidden />
                <span className="t">{it.title}</span>
                <span className="n num" aria-label={`${it.pages} trang`}>{it.pages}</span>
              </button>
            ))}
          </section>
        ))}
      </div>
      <div className="foot">
        {seriesId && (
          <div className="all">
            {job && running && <span className="prog num" aria-hidden>{progressLabel(job)}</span>}
            {/* one element for both states, so keyboard focus survives the job starting */}
            <button
              className="btn-quiet"
              aria-disabled={blocked || undefined}
              title={blocked ? (translatable ? 'Đã dịch hết các trang' : NO_SPEAKERS) : undefined}
              onClick={() => !blocked && onAction(running ? 'stop' : 'all')}
            >
              {job && running ? (
                <>Dừng<i className="fill" style={{ '--p': progressFraction(job) } as React.CSSProperties} aria-hidden /></>
              ) : (
                <>Dịch cả bộ {translatable && pages > 0 && <span className="hint">{remaining ? callsLabel(remaining) : 'đã dịch hết'}</span>}</>
              )}
            </button>
          </div>
        )}
        <div className="stat">
          <span className={'dot' + (!s || s.model_error ? ' bad' : '')} aria-hidden />
          <span className="st" title={s?.model_error ?? undefined}>
            {s ? `${s.settings.model === 'live' ? 'Remote API' : 'Local'} · ${s.settings.cache ? 'có cache' : 'không cache'}` : status.error ? 'Mất kết nối' : 'Đang tải'}
          </span>
          <Hint k="status" />
          <button className="icon-btn" aria-label="Mở cài đặt" title="Cài đặt (Ctrl+,)" onClick={onSettings}>
            <Settings size={16} strokeWidth={1.6} aria-hidden />
          </button>
        </div>
      </div>
    </nav>
  )
}

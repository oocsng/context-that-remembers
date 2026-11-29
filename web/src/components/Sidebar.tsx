import { BookOpen, Settings, Trash2 } from 'lucide-react'
import { useCallback, useRef } from 'react'
import { allButton, callsLabel, NO_SPEAKERS, progressFraction, progressLabel, uploadLabel } from '../logic'
import type { components } from '../schema'
import type { JobOut } from '../useJob'
import { ConfirmDialog } from './ConfirmDialog'
import { Hint } from './Hint'
import type { Act } from './TranslateButton'

type SeriesOut = components['schemas']['SeriesOut']
type StatusOut = components['schemas']['StatusOut']

const UPLOADING = 'Đang tải trang lên'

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
  onUpload(): void
  onDelete(it: SeriesOut): void
}

export function Sidebar({ series, status, seriesId, onSelect, open, pages, remaining, translatable, job, onAction, onSettings, onUpload, onDelete }: Props) {
  const groups = new Map<string, NonNullable<typeof series.data>>()
  for (const it of series.data ?? []) groups.set(it.group, [...(groups.get(it.group) ?? []), it])
  const s = status.data
  const running = job?.state === 'running'
  const uploading = running && job.kind === 'upload'
  const translating = running && !uploading
  const all = allButton({ job: running ? (uploading ? 'upload' : 'translate') : null, translatable, pages, remaining })
  const allRef = useRef<HTMLButtonElement>(null)
  const redoDialog = useRef<HTMLDialogElement>(null)
  // Stop also goes away when the job ends by itself: hand its focus on. Stable, so the cleanup runs only on removal
  const keepFocus = useCallback((el: HTMLButtonElement | null) => () => {
    if (document.activeElement === el) allRef.current?.focus()
  }, [])
  const uploadStatus = job && uploading ? uploadLabel(job) : ''
  return (
    <>
      <nav id="sidebar" className={'sidebar' + (open ? ' open' : '')} aria-label="Bộ truyện">
        <div className="name">Manga Ja → Vi</div>
        <div className="list">
          {series.error && <p className="note">Không tải được danh sách: {series.error}</p>}
          {[...groups].map(([group, items]) => (
            <section key={group}>
              <h2>{group}</h2>
              {items.map((it) => {
                const row = (
                  <button
                    key={it.id}
                    className={'row' + (it.translatable ? '' : ' dim')}
                    aria-current={it.id === seriesId}
                    title={it.translatable ? undefined : NO_SPEAKERS}
                    onClick={() => onSelect(it.id)}
                  >
                    <BookOpen size={15} strokeWidth={1.6} aria-hidden />
                    <span className="t">
                      {it.title}
                      {it.warning && <span className="warn">{it.warning}</span>}
                    </span>
                    <span className="n num" aria-label={`${it.pages} trang`}>{it.pages}</span>
                  </button>
                )
                if (it.group !== 'Tải lên') return row
                return (
                  <div key={it.id} className="rowline">
                    {row}
                    <button
                      className="icon-btn"
                      aria-label={`Xoá bộ ${it.title}`}
                      title={running ? 'Đang có một tác vụ chạy' : 'Xoá bộ đã tải lên'}
                      aria-disabled={running || undefined}
                      onClick={() => !running && onDelete(it)}
                    >
                      <Trash2 size={14} strokeWidth={1.6} aria-hidden />
                    </button>
                  </div>
                )
              })}
            </section>
          ))}
        </div>
        <div className="foot">
          <span className="sr-only" aria-live="polite">{uploadStatus}</span>
          <div className="all">
            {job && uploading && (
              <>
                <span className="prog num" aria-hidden>{uploadStatus}</span>
                <button
                  className="btn-quiet"
                  onClick={(e) => {
                    ;(e.currentTarget.nextElementSibling as HTMLElement).focus() // this button goes away when the job stops
                    onAction('stop')
                  }}
                >
                  Dừng<i className="fill" style={{ '--p': progressFraction(job) } as React.CSSProperties} aria-hidden />
                </button>
              </>
            )}
            <button
              id="upload-btn"
              className="btn-primary"
              aria-disabled={running || undefined}
              title={uploading ? UPLOADING : running ? 'Đang có một lượt dịch chạy' : undefined}
              onClick={() => !running && onUpload()}
            >
              {uploading ? 'Đang tải lên…' : 'Tải trang lên'}
            </button>
          </div>
          {seriesId && (
            <div className="all">
              {job && translating && (
                <>
                  <span className="prog num" aria-hidden>{progressLabel(job)}</span>
                  <button ref={keepFocus} className="btn-quiet" onClick={() => onAction('stop')}>
                    Dừng<i className="fill" style={{ '--p': progressFraction(job) } as React.CSSProperties} aria-hidden />
                  </button>
                </>
              )}
              {/* aria-disabled, not disabled: keyboard focus survives the job starting and the title still shows why */}
              <button
                ref={allRef}
                className="btn-primary"
                aria-disabled={all.disabled || undefined}
                title={all.title}
                onClick={() => {
                  if (all.disabled) return
                  if (all.redo) redoDialog.current?.showModal()
                  else onAction('all')
                }}
              >
                {all.label} {all.hint && <span className="hint">{all.hint}</span>}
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
      {/* outside the sidebar: its font size and button rules would reach the dialog */}
      <ConfirmDialog ref={redoDialog} title="Dịch lại cả bộ?" ok="Dịch lại cả bộ" onOk={() => onAction('redo-all')}>
        Bỏ câu trả lời đã lưu và dịch lại cả {pages} trang, {callsLabel(pages)}.
      </ConfirmDialog>
    </>
  )
}

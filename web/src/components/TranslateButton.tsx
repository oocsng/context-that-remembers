import { ChevronDown } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { callsLabel, duration, mainLabel, progressLabel, tookLabel, type Price } from '../logic'
import type { JobOut } from '../useJob'
import { ConfirmDialog } from './ConfirmDialog'

export type Act = 'page' | 'all' | 'redo-page' | 'redo-all' | 'reset' | 'stop'

interface Props {
  translatable: boolean
  pages: number
  remaining: number // pages not translated yet
  pageTranslated: boolean
  hasPage: boolean
  job: JobOut | null
  last: JobOut | null // the ended job, when it was this series'
  price: Price // calls a page and the measured cost of one
  onAction(a: Act): void
}

const ITEMS = '[role="menuitem"]'

export function TranslateButton(p: Props) {
  const menu = useRef<HTMLDivElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const pageDialog = useRef<HTMLDialogElement>(null)
  const byKeyboard = useRef(false)
  const trigger = useRef<HTMLButtonElement>(null)
  const wasRunning = useRef(false)
  const [open, setOpen] = useState(false)
  const [ended, setEnded] = useState('') // announced when a job finishes
  const running = p.job?.state === 'running' // a translate or replay job
  const anyTranslated = p.remaining < p.pages
  const redoPage = p.translatable && p.pageTranslated // nothing left to do but do it again
  const took = p.last && tookLabel(p.last, p.translatable)

  // The split unmounts while a job runs, so focus falls to <body>; bring it back when the job ends
  const state = p.job?.state
  const [was, setWas] = useState(running)
  if (running !== was) {
    setWas(running)
    const how = state === 'done' ? (p.translatable ? 'Đã dịch xong' : 'Đã phân tích xong') : state === 'stopped' ? 'Đã dừng' : ''
    setEnded(running || !how ? '' : `${how} · ${duration(p.job?.elapsed_s ?? 0)}`)
  }
  useEffect(() => {
    if (wasRunning.current && !running && (!document.activeElement || document.activeElement === document.body)) trigger.current?.focus()
    wasRunning.current = running
  }, [running])

  // aria-disabled keeps the item focusable, so a screen reader finds it and hears why it does nothing
  const item = (disabled: boolean, fn: () => void) => ({ 'aria-disabled': disabled || undefined, onClick: () => { if (!disabled) pick(fn) } })
  const items = () => Array.from(menu.current?.querySelectorAll<HTMLElement>(ITEMS) ?? [])
  const pick = (fn: () => void) => {
    menu.current?.hidePopover() // focus goes back to the trigger
    fn()
  }
  const move = (e: React.KeyboardEvent) => {
    const list = items()
    const at = list.indexOf(document.activeElement as HTMLElement)
    const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: list.length - 1 }[e.key]
    if (to === undefined) return
    e.preventDefault()
    list[(to + list.length) % list.length]?.focus()
  }

  return (
    <>
      {/* the visible text changes every second: screen readers get the page count only */}
      <span className="sr-only" aria-live="polite">{p.job && running ? `Đang dịch ${p.job.done} / ${p.job.total}` : ended}</span>
      {p.job && running ? (
        <>
          <button className="btn-primary progress num" disabled>{progressLabel(p.job)}</button>
          <button className="btn-quiet" onClick={() => p.onAction('stop')}>Dừng</button>
        </>
      ) : (
        <>
        {p.last && took && <span className="progress num" title={took}>Mất {duration(p.last.elapsed_s)}</span>}
          <div className="split">
            <button
              className="go"
              disabled={!p.hasPage || (p.pageTranslated && !redoPage)}
              onClick={() => (redoPage ? pageDialog.current?.showModal() : p.onAction('page'))}
            >
              {redoPage ? 'Dịch lại trang…' : mainLabel(p.translatable)}
            </button>
            <button
              id="translate-trigger"
              ref={trigger}
              className="chev"
              aria-label="Thêm tuỳ chọn dịch"
              aria-haspopup="menu"
              aria-expanded={open}
              popoverTarget="translate-menu"
              popoverTargetAction="toggle"
              onClick={(e) => { byKeyboard.current = e.detail === 0 }}
              onKeyDown={(e) => {
                if (e.key !== 'ArrowDown') return
                e.preventDefault()
                if (open) items()[0]?.focus()
                else e.currentTarget.click()
              }}
            >
              <ChevronDown size={14} strokeWidth={1.8} aria-hidden />
            </button>
            <div
              id="translate-menu"
              ref={menu}
              className="menu"
              popover="auto"
              role="menu"
              aria-labelledby="translate-trigger"
              onKeyDown={move}
              onToggle={(e) => {
                const isOpen = e.newState === 'open'
                setOpen(isOpen)
                if (isOpen && byKeyboard.current) items()[0]?.focus() // a pointer open leaves focus on the trigger
              }}
            >
              <button role="menuitem" type="button" {...item(!p.hasPage || p.pageTranslated, () => p.onAction('page'))}>
                {p.translatable ? 'Dịch trang này' : 'Phân tích trang này'} <span className="hint" aria-hidden>↵</span>
              </button>
              {p.translatable && (
                <>
                  <button role="menuitem" type="button" {...item(p.remaining === 0, () => p.onAction('all'))}>
                    Dịch cả bộ <span className="hint">{callsLabel(p.remaining, p.price)}</span>
                  </button>
                  <button role="menuitem" type="button" aria-disabled={!p.hasPage || !p.pageTranslated || undefined} onClick={() => p.hasPage && p.pageTranslated && pick(() => pageDialog.current?.showModal())}>
                    Dịch lại trang này… <span className="hint">bỏ câu đã lưu</span>
                  </button>
                  <button role="menuitem" type="button" aria-disabled={!p.hasPage || undefined} onClick={() => p.hasPage && pick(() => dialog.current?.showModal())}>
                    Dịch lại cả bộ…
                  </button>
                </>
              )}
              <hr />
              <button role="menuitem" type="button" {...item(!anyTranslated, () => p.onAction('reset'))}>
                Đọc lại từ trang đầu <span className="hint">xoá kết quả và khoá</span>
              </button>
            </div>
            <ConfirmDialog ref={dialog} title="Dịch lại cả bộ?" ok="Dịch lại cả bộ" onOk={() => p.onAction('redo-all')}>
              Bỏ câu trả lời đã lưu và dịch lại cả {p.pages} trang, {callsLabel(p.pages, p.price)}.
            </ConfirmDialog>
            <ConfirmDialog ref={pageDialog} title="Dịch lại trang này?" ok="Dịch lại trang này" onOk={() => p.onAction('redo-page')}>
              Bỏ câu trả lời đã lưu của trang này và dịch lại. Các trang sau trang này sẽ cần dịch lại.
            </ConfirmDialog>
          </div>
        </>
      )}
    </>
  )
}

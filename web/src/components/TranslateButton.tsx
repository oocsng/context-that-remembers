import { ChevronDown } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { callsLabel, mainLabel, progressLabel } from '../logic'
import type { JobOut } from '../useJob'

export type Act = 'page' | 'all' | 'redo-page' | 'redo-all' | 'reset' | 'stop'

interface Props {
  translatable: boolean
  pages: number
  remaining: number // pages not translated yet
  pageTranslated: boolean
  hasPage: boolean
  job: JobOut | null
  onAction(a: Act): void
}

// commandfor / command are not in @types/react yet; spread keeps them out of the excess-property check
const invoke = (target: string, command: string) => ({ commandfor: target, command })
const ITEMS = '[role="menuitem"]'

export function TranslateButton(p: Props) {
  const menu = useRef<HTMLDivElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const byKeyboard = useRef(false)
  const trigger = useRef<HTMLButtonElement>(null)
  const wasRunning = useRef(false)
  const [open, setOpen] = useState(false)
  const [ended, setEnded] = useState('') // announced when a job finishes
  const running = p.job?.state === 'running'
  const anyTranslated = p.remaining < p.pages

  // The split unmounts while a job runs, so focus falls to <body>; bring it back when the job ends
  const state = p.job?.state
  const [was, setWas] = useState(running)
  if (running !== was) {
    setWas(running)
    setEnded(running ? '' : state === 'done' ? (p.translatable ? 'Đã dịch xong' : 'Đã phân tích xong') : state === 'stopped' ? 'Đã dừng' : '')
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
          <span className="progress num" aria-hidden>{progressLabel(p.job)}</span>
          <button className="btn-quiet" onClick={() => p.onAction('stop')}>Dừng</button>
        </>
      ) : (
        <div className="split">
          <button className="go" disabled={!p.hasPage || p.pageTranslated} onClick={() => p.onAction('page')}>{mainLabel(p.translatable)}</button>
          <button
            id="translate-trigger"
            ref={trigger}
            className="chev"
            aria-label="Thêm tuỳ chọn dịch"
            aria-haspopup="menu"
            aria-expanded={open}
            {...invoke('translate-menu', 'toggle-popover')}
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
                  Dịch cả bộ <span className="hint">{callsLabel(p.remaining)}</span>
                </button>
                <button role="menuitem" type="button" {...item(!p.hasPage || !p.pageTranslated, () => p.onAction('redo-page'))}>
                  Dịch lại trang này
                </button>
                <button role="menuitem" type="button" aria-disabled={!p.hasPage || undefined} onClick={() => p.hasPage && pick(() => dialog.current?.showModal())}>
                  Dịch lại cả bộ…
                </button>
              </>
            )}
            <hr />
            <button role="menuitem" type="button" {...item(!anyTranslated, () => p.onAction('reset'))}>
              Đọc lại từ trang đầu
            </button>
          </div>
          {/* the safe button comes first, so the modal opens focused on it */}
          <dialog
            ref={dialog}
            className="confirm"
            aria-labelledby="redo-title"
            onClose={(e) => {
              const ok = e.currentTarget.returnValue === 'redo'
              e.currentTarget.returnValue = '' // Esc sets no value; do not let the last choice leak into it
              if (ok) p.onAction('redo-all')
            }}
          >
            <h2 id="redo-title">Dịch lại cả bộ?</h2>
            <p>Bỏ câu trả lời đã lưu và dịch lại cả {p.pages} trang, {callsLabel(p.pages)}.</p>
            <form method="dialog">
              <button className="btn-quiet" value="cancel">Huỷ</button>
              <button className="btn-primary" value="redo">Dịch lại cả bộ</button>
            </form>
          </dialog>
        </div>
      )}
    </>
  )
}

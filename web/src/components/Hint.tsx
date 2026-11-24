import { useEffect, useId, useState, type CSSProperties, type ReactNode } from 'react'
import { HINTS, type HintKey } from '../hints'

/**
 * A small "?" button with a tooltip: hover and keyboard focus show the same text. Not a popover on purpose, so the
 * app's key guard (dialog[open], :popover-open) never sees it. The tooltip is position: fixed, anchored to the button
 * in CSS, so no overflow clips it. `children` widens the hover target (a label, say).
 */
export function Hint({ k, children }: { k: HintKey; children?: ReactNode }) {
  const [name, text] = HINTS[k]
  const id = 'tip-' + useId().replace(/\W/g, '')
  const [hover, setHover] = useState(false)
  const [focus, setFocus] = useState(false)
  const [off, setOff] = useState(false) // Escape closed it; it stays closed until the pointer and focus have left
  const open = (hover || focus) && !off
  useEffect(() => {
    if (!open) return
    // capture phase: the tooltip takes the Escape, so an open dialog or sidebar overlay behind it keeps its own
    const esc = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      e.preventDefault()
      e.stopPropagation()
      setOff(true)
    }
    addEventListener('keydown', esc, true)
    return () => removeEventListener('keydown', esc, true)
  }, [open])
  return (
    <span
      className={'help' + (open ? ' open' : '')}
      style={{ '--a': '--' + id } as CSSProperties}
      onPointerEnter={() => setHover(true)}
      onPointerLeave={() => {
        setHover(false)
        if (!focus) setOff(false)
      }}
    >
      {children}
      <button
        type="button"
        className="help-btn"
        aria-label={'Giải thích: ' + name}
        aria-describedby={id}
        onFocus={() => setFocus(true)}
        onBlur={() => {
          setFocus(false)
          if (!hover) setOff(false)
        }}
      >
        ?
      </button>
      <span id={id} role="tooltip" className="tip">{text}</span>
    </span>
  )
}

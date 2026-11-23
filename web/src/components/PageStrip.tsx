import type { components } from '../schema'

type Item = components['schemas']['StripItem']

/** One tick per page; click jumps, dragging scrubs. Second row: the human flashback label. */
export function PageStrip({ strip, index, labels, onJump }: { strip: Item[]; index: number; labels: boolean; onJump(i: number): void }) {
  const at = (e: React.PointerEvent<HTMLElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    return Math.min(strip.length - 1, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * strip.length)))
  }
  return (
    <div className={'strip' + (labels ? ' labelled' : '')}>
      {labels && <span className="lbl">Hệ thống</span>}
      <div
        className="ticks"
        role="slider"
        tabIndex={0}
        aria-label="Trang"
        aria-valuemin={1}
        aria-valuemax={strip.length}
        aria-valuenow={index + 1}
        aria-valuetext={`Trang ${index + 1} / ${strip.length}`}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId)
          onJump(at(e))
        }}
        onPointerMove={(e) => {
          if (e.buttons !== 1) return
          const i = at(e)
          if (i !== index) onJump(i)
        }}
      >
        {strip.map((s, i) => (
          <i key={s.page_id} className={i === index ? 'cur' : s.scene === 'flashback' ? 'fb' : s.translated ? 'done' : ''} />
        ))}
      </div>
      {labels && <span className="lbl">Nhãn người</span>}
      {labels && (
        <div className="ticks thin" aria-hidden>
          {strip.map((s) => <i key={s.page_id} className={s.truth ? 'fb' : ''} />)}
        </div>
      )}
    </div>
  )
}

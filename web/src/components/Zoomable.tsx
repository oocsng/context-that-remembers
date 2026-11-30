import { useLayoutEffect, useRef, type ReactNode, type Ref, type RefObject } from 'react'
import { ZOOMS, stepZoom } from '../logic'

/** Held by App, so the zoom and the spot looked at survive swapping Japanese for Vietnamese. */
export interface ZoomView {
  zoom: number
  onZoom(zoom: number): void
  panRef: RefObject<{ at: string; x: number; y: number }> // centre of the view, as a fraction of what scrolls
}

/** The page layers in a box that grows with the zoom and scrolls; the zoom buttons float over it. */
export function Zoomable({ view: { zoom, onZoom, panRef }, at, page, sheet, children }: { view: ZoomView; at: string; page: { width: number; height: number }; sheet?: Ref<HTMLDivElement>; children: ReactNode }) {
  const scroller = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const el = scroller.current!
    if (panRef.current.at !== at) panRef.current = { at, x: 1, y: 0 } // a new page starts top right, where manga starts
    el.scrollLeft = panRef.current.x * el.scrollWidth - el.clientWidth / 2
    el.scrollTop = panRef.current.y * el.scrollHeight - el.clientHeight / 2
  }, [at, zoom, panRef])

  // at 100% the box is the stage itself; zoomed, each side is the fitted page times the zoom, so there is no blank margin to scroll into
  const ar = page.width && page.height ? page.width / page.height : 1
  const size = {
    width: `max(100cqw, min(100cqw, 100cqh * ${ar}) * ${zoom})`,
    height: `max(100cqh, min(100cqh, 100cqw * ${1 / ar}) * ${zoom})`,
  }
  return (
    <>
      <div
        className="scroll"
        ref={scroller}
        {...(zoom > 1 && { role: 'region', tabIndex: 0, 'aria-label': 'Trang đang phóng to' })}
        onScroll={(e) => {
          const el = e.currentTarget
          panRef.current = { at, x: (el.scrollLeft + el.clientWidth / 2) / el.scrollWidth, y: (el.scrollTop + el.clientHeight / 2) / el.scrollHeight }
        }}
      >
        <div className="zoom-box" ref={sheet} style={size}>{children}</div>
      </div>
      {/* text, not icons: .stage svg is the page overlay */}
      <div className="zoom" role="group" aria-label="Thu phóng">
        <button aria-label="Thu nhỏ" title="Thu nhỏ (-)" disabled={zoom <= ZOOMS[0]} onClick={() => onZoom(stepZoom(zoom, -1))}>−</button>
        <button className="num" aria-label={`Đang phóng ${zoom * 100}%, bấm để vừa khung`} title="Vừa khung (0)" onClick={() => onZoom(stepZoom(zoom, 0))}>{zoom * 100}%</button>
        <button aria-label="Phóng to" title="Phóng to (+)" disabled={zoom >= ZOOMS[ZOOMS.length - 1]} onClick={() => onZoom(stepZoom(zoom, 1))}>+</button>
      </div>
    </>
  )
}

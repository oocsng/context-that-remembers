import { useEffect, useRef, useState, type ReactNode } from 'react'
import { pairLabel, who } from '../logic'
import type { components } from '../schema'
import { Zoomable, type ZoomView } from './Zoomable'

type Page = components['schemas']['PageOut']

/** The page image with an SVG overlay in the image's own coordinates. Image and overlay letterbox identically.
 * plain: the original page as published, no boxes (the reader's "show the Japanese"). */
export function PageCanvas({ sid, page, hues, selected, view, onSelect, plain = false, overlay, dock }: { sid: string; page: Page; hues: Map<string, number>; selected: string[]; view: ZoomView; onSelect(id: string): void; plain?: boolean; overlay?: ReactNode; dock?: ReactNode }) {
  const sheet = useRef<HTMLDivElement>(null)
  const [scale, setScale] = useState(1) // screen px per image px, so badges and strokes keep their size
  const [failed, setFailed] = useState<string | null>(null)
  // stepping pages: the last settled image stays underneath while the new one (and its overlay) fades in over it
  const [shown, setShown] = useState(`/api/series/${sid}/pages/${page.page_id}/image`)
  const [ready, setReady] = useState<string | null>(null) // src whose image has loaded
  useEffect(() => {
    const el = sheet.current!
    const ro = new ResizeObserver(() => {
      const s = page.width && page.height ? Math.min(el.clientWidth / page.width, el.clientHeight / page.height) : 0
      if (s > 0) setScale(s) // a transient 0x0 box would make the badge radius infinite
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [page.width, page.height])
  // stepping lines while zoomed brings the line into view; not on mount, so switching languages stays put
  const key = selected.join()
  const was = useRef(key)
  useEffect(() => {
    if (was.current === key) return
    was.current = key
    if (view.zoom > 1) sheet.current!.querySelector('.bub.sel')?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  }, [key, view.zoom])

  const src = `/api/series/${sid}/pages/${page.page_id}/image`
  const fade = shown === src ? '' : ready === src ? ' fade-in' : ' wait'
  const line = new Map(page.lines?.map((l) => [l.bubble_id, l]))
  const r = 9 / scale
  const bubbles = [...page.bubbles.filter((b) => !selected.includes(b.id)), ...page.bubbles.filter((b) => selected.includes(b.id))] // selected on top
  return (
    <div className={'stage' + fade}>
      <Zoomable view={view} at={`${sid}/${page.page_id}`} page={page} sheet={sheet}>
        {fade && failed !== src && <img className="prev" src={shown} alt="" />}
        {failed !== src && <img key={src} src={src} alt="" onLoad={() => setReady(src)} onAnimationEnd={() => setShown(src)} onError={() => { setFailed(src); setShown(src) }} />}
        {failed === src && <p className="img-err">Không thấy ảnh {page.image_file}</p>}
        {!plain && <svg viewBox={`0 0 ${page.width} ${page.height}`} role="group" aria-label={`Trang ${page.index + 1}: ${page.bubbles.length} bóng thoại`}>
          {page.scene === 'flashback' && <rect className="fb-frame" width={page.width} height={page.height} />}
          {bubbles.map((b) => {
            const l = line.get(b.id)
            const cx = Math.max(r, b.x), cy = Math.max(r, b.y)
            const hue = hues.get(b.id)
            const pair = l && pairLabel(l)
            // the pair chip sits on the page above the box, right of the number badge, so it stays off the text; below the box when there is no room above
            const th = 18 / scale, tw = ((pair?.length ?? 0) * (selected.includes(b.id) ? 7.1 : 6.4) + 14) / scale // the selected chip is bold, so wider
            const tx = Math.max(0, Math.min(cx + r + 3 / scale, page.width - tw))
            const ty = b.y - th - 2 / scale >= 0 ? b.y - th - 2 / scale : Math.min(b.y + b.h + 2 / scale, page.height - th)
            return (
              <g key={b.id} className={'bub' + (selected.includes(b.id) ? ' sel' : '') + (hue === undefined ? '' : ' hue')} style={hue === undefined ? undefined : ({ '--h': `var(--h${hue})` } as React.CSSProperties)} onClick={() => onSelect(b.id)}>
                {l && <title>{who(l) + (pair ? ` · ${pair}` : '')}</title>}
                {hue !== undefined && <rect className="halo" x={b.x} y={b.y} width={b.w} height={b.h} rx={3 / scale} />}
                <rect x={b.x} y={b.y} width={b.w} height={b.h} rx={3 / scale} />
                {/* before the badge: when the chip is pushed left by the page edge, the badge stays on top of it */}
                {pair && (
                  <g className={'tag' + (l.needs_review ? ' rev' : '')} aria-hidden>
                    <rect x={tx} y={ty} width={tw} height={th} rx={4 / scale} />
                    <text x={tx + 7 / scale} y={ty + th / 2} fontSize={11 / scale}>{pair}</text>
                  </g>
                )}
                <circle cx={cx} cy={cy} r={r} />
                <text x={cx} y={cy} fontSize={11 / scale}>{b.n}</text>
              </g>
            )
          })}
        </svg>}
        {overlay}
      </Zoomable>
      {dock}
    </div>
  )
}

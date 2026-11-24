import { useEffect, useRef, useState } from 'react'
import { who } from '../logic'
import type { components } from '../schema'

type Page = components['schemas']['PageOut']

/** The page image with an SVG overlay in the image's own coordinates. Image and overlay letterbox identically. */
export function PageCanvas({ sid, page, selected, onSelect }: { sid: string; page: Page; selected: string | null; onSelect(id: string): void }) {
  const stage = useRef<HTMLDivElement>(null)
  const [scale, setScale] = useState(1) // screen px per image px, so badges and strokes keep their size
  const [failed, setFailed] = useState<string | null>(null)
  // stepping pages: the last settled image stays underneath while the new one (and its overlay) fades in over it
  const [shown, setShown] = useState(`/api/series/${sid}/pages/${page.page_id}/image`)
  const [ready, setReady] = useState<string | null>(null) // src whose image has loaded
  useEffect(() => {
    const el = stage.current!
    const ro = new ResizeObserver(() => page.width && page.height && setScale(Math.min(el.clientWidth / page.width, el.clientHeight / page.height)))
    ro.observe(el)
    return () => ro.disconnect()
  }, [page.width, page.height])

  const src = `/api/series/${sid}/pages/${page.page_id}/image`
  const fade = shown === src ? '' : ready === src ? ' fade-in' : ' wait'
  const line = new Map(page.lines?.map((l) => [l.bubble_id, l]))
  const r = 9 / scale
  const bubbles = [...page.bubbles.filter((b) => b.id !== selected), ...page.bubbles.filter((b) => b.id === selected)] // selected on top
  return (
    <div className={'stage' + fade} ref={stage}>
      {fade && failed !== src && <img className="prev" src={shown} alt="" />}
      {failed !== src && <img key={src} src={src} alt="" onLoad={() => setReady(src)} onAnimationEnd={() => setShown(src)} onError={() => { setFailed(src); setShown(src) }} />}
      {failed === src && <p className="img-err">Không thấy ảnh {page.image_file}</p>}
      <svg viewBox={`0 0 ${page.width} ${page.height}`} role="group" aria-label={`Trang ${page.index + 1}: ${page.bubbles.length} bóng thoại`}>
        {page.scene === 'flashback' && <rect className="fb-frame" width={page.width} height={page.height} />}
        {bubbles.map((b) => {
          const l = line.get(b.id)
          const cx = Math.max(r, b.x), cy = Math.max(r, b.y)
          return (
            <g key={b.id} className={'bub' + (b.id === selected ? ' sel' : '')} onClick={() => onSelect(b.id)}>
              {l && <title>{who(l) + (l.pair ? ` · ${l.pair[0]} – ${l.pair[1]}` : '')}</title>}
              <rect x={b.x} y={b.y} width={b.w} height={b.h} rx={3 / scale} />
              <circle cx={cx} cy={cy} r={r} />
              <text x={cx} y={cy} fontSize={11 / scale}>{b.n}</text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}

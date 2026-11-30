import type { Box, PatchData, TextRegion } from '@lt/core'
import { LETTERING_FONT, renderTranslation, type Ctx2D, type PatchImage } from '@lt/render'
import { useEffect, useRef, useState } from 'react'
import { api, sidecarDown, unwrap } from '../api'
import { fallbackIds, hitRegion, regionTranslations, wrapLines } from '../logic'
import type { components } from '../schema'
import { Zoomable, type ZoomView } from './Zoomable'

type Page = components['schemas']['PageOut']
type Target = { id: string; box: Box; bubble?: Box }
type Path = { sid: string; pid: string }

// Regions and patches depend only on the page image, and take seconds of CPU: asked for once per page, so StrictMode,
// toggling and coming back reuse them. A failed request is forgotten, so the next visit tries again.
// shortcut: never evicted, bound it if a tab ever holds hundreds of patched pages
const asked = new Map<string, Promise<unknown>>()
function once<T>(key: string, load: () => Promise<T>): Promise<T> {
  let p = asked.get(key) as Promise<T> | undefined
  if (!p) {
    asked.set(key, (p = load()))
    p.catch(() => asked.delete(key))
  }
  return p
}

async function loadImage(src: string) {
  const img = new Image()
  img.src = src
  await img.decode()
  return img
}

let font: Promise<unknown> | undefined // without it the page is lettered in the fallback font
const loadFont = () =>
  (font ??= new FontFace(LETTERING_FONT, 'url(/fonts/PatrickHand-Regular.ttf)')
    .load()
    .then((f) => document.fonts.add(f))
    .catch(() => (font = undefined)))

async function getRegions(path: Path) {
  const found = await unwrap(api.GET('/api/series/{sid}/pages/{pid}/regions', { params: { path } }))
  return found as unknown as TextRegion[]
}

async function getPatches(path: Path, ids: string[]): Promise<Record<string, PatchImage>> {
  const res = await unwrap(api.POST('/api/series/{sid}/pages/{pid}/patches', { params: { path }, body: { ids } }))
  const { patches } = res as unknown as { patches: PatchData[] }
  return Object.fromEntries(await Promise.all(patches.map(async (p) => [p.id, { ...p, image: await loadImage(p.dataUrl) }])))
}

/** The Vietnamese in a white rounded box over the region; the box grows rather than drop text. */
function boxText(ctx: CanvasRenderingContext2D, box: Box, text: string) {
  const pad = 4
  const measure = (s: string) => ctx.measureText(s).width
  for (let px = 28; ; px -= 2) {
    ctx.font = `${px}px "${LETTERING_FONT}", "Segoe UI", sans-serif`
    const lines = wrapLines(text, box.w - 2 * pad, measure)
    const w = Math.max(box.w, ...lines.map((l) => measure(l) + 2 * pad))
    const h = Math.max(box.h, lines.length * px * 1.2 + 2 * pad)
    if (px > 12 && (w > box.w || h > box.h)) continue
    const x = Math.max(0, Math.min(box.x - (w - box.w) / 2, ctx.canvas.width - w))
    const y = Math.max(0, Math.min(box.y - (h - box.h) / 2, ctx.canvas.height - h))
    ctx.fillStyle = '#fff'
    ctx.beginPath()
    ctx.roundRect(x, y, w, h, Math.min(12, w / 4, h / 4))
    ctx.fill()
    ctx.fillStyle = '#141414'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    lines.forEach((l, i) => ctx.fillText(l, x + w / 2, y + h / 2 + (i - (lines.length - 1) / 2) * px * 1.2))
    return
  }
}

/** `selected` is accepted but not drawn: the Vietnamese view has no boxes, the inspector shows the selection. */
interface Props {
  sid: string
  page: Page
  selected: string | null
  view: ZoomView
  onSelect(id: string): void
  onUnavailable(message: string): void
}

/** The page redrawn with its Vietnamese lettered in place. The original image shows until this page's drawing is ready. */
export function RedrawCanvas({ sid, page, view, onSelect, onUnavailable }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const at = `${sid}/${page.page_id}`
  const src = `/api/series/${sid}/pages/${page.page_id}/image`
  const [drawn, setDrawn] = useState<{ at: string; targets: Target[] } | null>(null) // what the canvas holds
  const [problem, setProblem] = useState<{ at: string; text: string } | null>(null)
  const [erasing, setErasing] = useState<string | null>(null) // page whose patches are still on the way
  const lines = JSON.stringify(page.lines) // the page object is replaced on every job poll; redraw only when the text changes

  useEffect(() => {
    let live = true // false once the page or its text changed: nothing late may draw or flip the view
    const path = { sid, pid: page.page_id }
    const translations = regionTranslations(page.lines ?? [])
    const run = async () => {
      setProblem(null)
      setErasing(null)
      const [image, found] = await Promise.all([
        loadImage(src).catch(() => {
          throw new Error(`Không thấy ảnh ${page.image_file}`)
        }),
        once(`regions|${at}`, () => getRegions(path)).catch((e: Error) => e),
        loadFont(),
      ])
      if (!live) return
      if (found instanceof Error && sidecarDown(found)) return onUnavailable(found.message)
      const regions = found instanceof Error ? [] : found
      // where each line sits: its balloon or text box, else (no regions) the page's own box for it
      const boxes = new Map<string, Box>([...page.bubbles.map((b) => [b.id, b] as const), ...regions.map((r) => [r.id, r.bubble ?? r.box] as const)])
      const unlettered = Object.keys(translations).filter((id) => !regions.some((r) => r.id === id))

      const paint = (patches: Record<string, PatchImage>, patchesTried: boolean) => {
        const off = document.createElement('canvas')
        off.width = image.naturalWidth
        off.height = image.naturalHeight
        const ctx = off.getContext('2d', { willReadFrequently: true })!
        const letter = (t: typeof translations) => {
          ctx.drawImage(image, 0, 0)
          return regions.length ? renderTranslation(ctx as unknown as Ctx2D, { w: off.width, h: off.height }, regions, t, { patches, exactText: true }) : []
        }
        const renders = letter(translations)
        // lettering that overflows would stick out around its box: letter the page again without it
        const over = new Set(renders.filter((r) => r.overflow).map((r) => r.id))
        if (over.size) letter(Object.fromEntries(Object.entries(translations).filter(([id]) => !over.has(id))))
        for (const id of [...fallbackIds(renders, patchesTried), ...unlettered]) {
          const box = boxes.get(id)
          if (box && translations[id]) boxText(ctx, box, translations[id].vi)
        }
        const on = canvas.current!
        on.width = off.width
        on.height = off.height
        on.getContext('2d')!.drawImage(off, 0, 0)
        setDrawn({ at, targets: [...boxes].filter(([id]) => translations[id]).map(([id, box]) => ({ id, box })) })
        return renders
      }

      const renders = paint({}, false)
      if (found instanceof Error) return setProblem({ at, text: found.message })
      const ids = renders.filter((r) => r.status === 'needs-inpaint').map((r) => r.id)
      if (!ids.length) return
      let patches: Record<string, PatchImage> = {}
      setErasing(at)
      try {
        patches = await once(`patches|${at}|${ids}`, () => getPatches(path, ids))
      } catch (e) {
        if (live && sidecarDown(e)) return onUnavailable((e as Error).message) // uploads: only /patches needs the sidecar
        if (live) setProblem({ at, text: (e as Error).message })
      }
      if (!live) return
      setErasing(null)
      paint(patches, true)
    }
    run().catch((e: Error) => live && setProblem({ at, text: e.message }))
    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [at, lines])

  const shown = drawn?.at === at
  return (
    <div className="stage">
      <Zoomable view={view} at={at} page={page}>
        {!shown && <img src={src} alt="" />}
        <canvas
          ref={canvas}
          hidden={!shown}
          role="img"
          aria-label={`Trang ${page.index + 1} vẽ lại bằng tiếng Việt`}
          onClick={(e) => {
            const c = e.currentTarget
            const r = c.getBoundingClientRect()
            const k = Math.min(r.width / c.width, r.height / c.height) // object-fit: contain
            const id = hitRegion(drawn!.targets, (e.clientX - r.left - (r.width - c.width * k) / 2) / k, (e.clientY - r.top - (r.height - c.height * k) / 2) / k)
            if (id) onSelect(id)
          }}
        />
      </Zoomable>
      <div className="notice" role="alert">{problem?.at === at && <p>{problem.text}</p>}</div>
      <div className="erasing" role="status">{erasing === at && <p>Đang xoá chữ Nhật…</p>}</div>
    </div>
  )
}

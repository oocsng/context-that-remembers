import type { Box, RegionTranslation } from '@lt/core'
import type { RegionRender } from '@lt/render'
import type { components } from './schema'

type Line = components['schemas']['LineOut']
type Page = components['schemas']['PageOut']
type Scene = Page['scene']
type Edge = components['schemas']['EdgeOut']

export const UNTRANSLATED = 'Trang này chưa dịch. Bấm Dịch trang: các trang trước cũng được dịch theo thứ tự để giữ ngữ cảnh.'

export type Action =
  | { kind: 'page'; delta: -1 | 1 }
  | { kind: 'line'; delta: -1 | 1 }
  | { kind: 'translate' }
  | { kind: 'settings' }
  | { kind: 'lang' }
  | { kind: 'zoom'; delta: -1 | 0 | 1 }

const TYPING = ['INPUT', 'SELECT', 'TEXTAREA']

export function keyAction(
  e: { key: string; ctrlKey: boolean; metaKey: boolean; altKey?: boolean; shiftKey?: boolean; target: { tagName?: string; isContentEditable?: boolean } | null },
  dialogOpen: boolean,
): Action | null {
  const t = e.target
  if (t && (t.isContentEditable || TYPING.includes(t.tagName ?? ''))) return null
  if (e.altKey) return null // Alt+arrows are the browser's back and forward
  const mod = e.ctrlKey || e.metaKey // Ctrl with +, - or 0 stays the browser's own zoom
  // before the shift check: + is Shift+= on most keyboards
  if (!mod && !dialogOpen) {
    if (e.key === '+' || e.key === '=') return { kind: 'zoom', delta: 1 }
    if (e.key === '-') return { kind: 'zoom', delta: -1 }
    if (e.key === '0') return { kind: 'zoom', delta: 0 }
  }
  if (e.shiftKey) return null
  if (mod) return e.key === ',' ? { kind: 'settings' } : null
  if (dialogOpen) return null
  switch (e.key) {
    case 'ArrowLeft': return { kind: 'page', delta: -1 }
    case 'ArrowRight': return { kind: 'page', delta: 1 }
    case 'ArrowUp': return { kind: 'line', delta: -1 }
    case 'ArrowDown': return { kind: 'line', delta: 1 }
    // a focused button keeps its own Enter
    case 'Enter': return t?.tagName === 'BUTTON' || t?.tagName === 'A' || t?.tagName === 'SUMMARY' ? null : { kind: 'translate' }
    case 'j': case 'J': return { kind: 'lang' } // J: Japanese on / off ('J' is Caps Lock, Shift returned above)
    default: return null
  }
}

export const ZOOMS = [1, 1.5, 2, 3, 4] // of the page fitted to the window

/** The next zoom level, clamped; 0 goes back to fit. */
export const stepZoom = (zoom: number, delta: -1 | 0 | 1) =>
  delta ? ZOOMS[Math.min(ZOOMS.length - 1, Math.max(0, ZOOMS.indexOf(zoom) + delta))] : 1

/** Clamped, no wrap; from no selection (or one not on this page) goes to the first line. `group`: the lines of the
 * selected balloon, stepped over as one. */
export function stepLine(lines: { bubble_id: string }[], selected: string | null, delta: -1 | 1, group: string[] = []): string | null {
  if (!lines.length) return null
  let i = lines.findIndex((l) => l.bubble_id === selected)
  if (i < 0) return lines[0].bubble_id
  do i += delta
  while (lines[i] && group.includes(lines[i].bubble_id))
  return lines[i]?.bubble_id ?? selected
}

export const sourceLabel = (source: NonNullable<Line['source']>) =>
  ({ locked: 'Khoá', ledger: 'Theo sổ', inferred: 'Suy luận', neutral: 'Cần xem lại' })[source]

/** Tier 2 speaker sources (annotation, heuristic, vision) are not the four ledger sources */
export const speakerSourceLabel = (source: string) => ({ annotation: 'Nhãn người gán', heuristic: 'Suy đoán', vision: 'Model đọc ảnh đoán', none: '—' })[source] ?? source

export const sceneLabel = (scene: NonNullable<Scene>) =>
  ({ present: 'Hiện tại', flashback: 'Hồi tưởng', return: 'Trở về hiện tại' })[scene]

export const HUES = 8 // palette size, --h0 .. --h7 in tokens.css

/**
 * Hue index (0..HUES-1) per bubble id, by speaker. The series' speaker ids, sorted, take hues 0, 1, 2 ... (wrapping after
 * HUES), so a speaker has the same hue on every page; a speaker the list lacks is sorted in with the rest.
 * Narration (the 'narrator' speaker of Manga109 included) and lines without a speaker are absent: they keep the neutral look.
 */
export function lineHues(lines: Line[] | null | undefined, speakers: readonly string[] = []): Map<string, number> {
  const ids = [...new Set([...speakers, ...(lines ?? []).map((l) => l.speaker)])].filter((s): s is string => !!s && s !== 'narrator').sort()
  const hue = new Map(ids.map((s, i) => [s, i % HUES]))
  const out = new Map<string, number>()
  for (const l of lines ?? []) {
    const h = l.narration || !l.speaker ? undefined : hue.get(l.speaker)
    if (h !== undefined) out.set(l.bubble_id, h)
  }
  return out
}

/** "tớ – cậu": the address pair of a line, on the page, in the inspector and in the tooltip */
export const pairLabel = (l: Pick<Line, 'pair'>) => (l.pair ? `${l.pair[0]} – ${l.pair[1]}` : null)

/** relationship questions the reader may see on this page (1-based): never one about a page not reached yet */
export const dueProposals = <T extends { from_number: number }>(qs: T[], page: number) => qs.filter((q) => q.from_number >= 1 && q.from_number <= page)

export const inReadingOrder = (p: Page) => [...p.bubbles].sort((a, b) => a.n - b.n)

/** "A → B", or why there is none */
export function who(l: Line): string {
  if (l.narration) return 'Dẫn chuyện'
  if (!l.speaker_name) return 'Chưa rõ người nói'
  return `${l.speaker_name} → ${l.addressee_name ?? 'chưa rõ người nghe'}`
}

export const mainLabel = (translatable: boolean) => (translatable ? 'Dịch trang' : 'Phân tích trang')

/** "42 s" under a minute, then m:ss */
export function duration(seconds: number) {
  const s = Math.round(seconds)
  return s < 60 ? `${s} s` : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export const progressLabel = (job: { done: number; total: number; elapsed_s: number }) =>
  `Đang dịch ${job.done} / ${job.total} · ${duration(job.elapsed_s)}`

/** What the last job did and how long it took, kept on screen after it ends. Nothing for a failed one: the notice says that. */
export function tookLabel(job: { kind: string; state: string; done: number; elapsed_s: number }, translatable = true): string | null {
  const time = duration(job.elapsed_s)
  if (job.state === 'stopped') return `Đã dừng · ${job.done} trang · ${time}`
  if (job.state !== 'done') return null
  const did = job.kind === 'upload' ? 'Tải xong' : !translatable ? 'Đã phân tích'
    : job.kind === 'replay' ? 'Đã dịch lại' : job.kind === 'compare' ? 'Đã dịch đối chiếu' : 'Đã dịch'
  return `${did} ${job.done} trang · ${time}`
}

/** an upload counts the pages that are ready: text read and speakers asked */
export const uploadLabel = ({ done, total }: { done: number; total: number }) => `Đang tải lên: xong ${done} / ${total} trang`

/** Leave the raw preview for the real series: once the page being looked at is ready, or nothing more is coming. */
export const openUpload = (readyPages: number | undefined, looking: number, uploading: boolean) =>
  readyPages !== undefined && (readyPages > looking || !uploading)

export const progressFraction = (job: { done: number; total: number }) => (job.total > 0 ? Math.min(1, job.done / job.total) : 0)

/**
 * Window width from which the toolbar (job running, the widest case) fits one row. `wide`: the sidebar is a column (>= 1200px).
 * The column is counted open or collapsed alike, so collapsing it never changes the rows (the toolbar would be squeezed while it slides).
 */
export const oneRowWidth = (inspector: boolean, wide: boolean, lang = false) => 1050 + (inspector ? 340 : 0) + (wide ? 220 : 0) + (lang ? 190 : 0) // lang: the toggle, and the time of the last job

/** the pipeline makes two model calls per page (ledger run and no-ledger run) */
/** What translating costs: model calls a page (2 while the comparison run is on), and the measured mean dollar
 * cost of one page call when the provider reports it. Cached pages cost nothing, so this is an upper bound. */
export interface Price { perPage: number; pageCost?: number | null }
export const READING: Price = { perPage: 1 }
export const usd = (x: number) => (x < 0.001 ? '<$0.001' : x < 0.01 ? `$${x.toFixed(3)}` : `$${x.toFixed(2)}`)
export const priceOf = (s?: { settings: { compare?: boolean }; page_cost_usd?: number | null }): Price =>
  ({ perPage: s?.settings.compare ? 2 : 1, pageCost: s?.page_cost_usd })
export const callsLabel = (pages: number, price: Price = READING) => {
  const calls = price.perPage * pages
  return `≈ ${calls} lượt gọi` + (price.pageCost && calls ? ` · ~${usd(calls * price.pageCost)}` : '')
}
/** the explore-mode offer: translate the pages read so far once more, without the ledger */
export const compareLabel = (pages: number, price: Price) =>
  `Dịch đối chiếu ${pages} trang` + (price.pageCost && pages ? ` · ~${usd(pages * price.pageCost)}` : '')

export const withReplay = (verb: string, translatedPages: number) => (translatedPages ? `${verb} · dịch lại ${translatedPages} trang` : verb)
export const applyLabel = (translatedPages: number) => withReplay('Áp dụng', translatedPages)
export const lockLabel = (translatedPages: number) => withReplay('Khoá', translatedPages)
export const unlockLabel = (translatedPages: number) => withReplay('Bỏ khoá', translatedPages)

/** header counters of the compare view: lines the ledger changed, lines with a locked pair */
export const compareStats = (lines: Line[]) => ({
  n: lines.length,
  diff: lines.filter((l) => l.vi !== l.vi_base).length,
  paired: lines.filter((l) => l.tokens.length > 0).length,
})

export interface Rate { accuracy: number; n: number }

/** like Python's %+.Nf, but never "-0.0" */
export const signed = (x: number | null, digits: number) => {
  if (x == null) return '—'
  const s = x.toFixed(digits)
  return Number(s) >= 0 ? '+' + s.replace('-', '') : s
}

export const ratePct = (r: Rate | null) => (r ? `${(r.accuracy * 100).toFixed(1)}% (n=${r.n})` : '—')

export const gainLabel = (on: Rate | null, off: Rate | null) =>
  on && off ? `${signed((on.accuracy - off.accuracy) * 100, 1)} điểm so với không sổ` : null

const NODE_R = 5 // arrows stop at the node's rim

/**
 * Ledger graph geometry. Nodes sit evenly on a circle (34% of the shorter side) from the top, clockwise.
 * Edge A to B is a quadratic curve whose control point `c` is 18% of the chord to the right of A to B (screen, y down),
 * so B to A bends the other way. `label` is the drawn curve's midpoint.
 */
export function ledgerLayout(edges: Edge[], w: number, h: number) {
  const names = [...new Set(edges.flatMap((e) => [e.speaker_name, e.addressee_name]))]
  const r = Math.min(w, h) * 0.34
  const nodes = names.map((name, i) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / names.length
    return { name, x: w / 2 + r * Math.cos(a), y: h / 2 + r * Math.sin(a) }
  })
  const at = new Map(nodes.map((n) => [n.name, n]))
  const toward = (from: { x: number; y: number }, to: { x: number; y: number }) => {
    const d = Math.hypot(to.x - from.x, to.y - from.y) || 1
    return { x: from.x + ((to.x - from.x) / d) * NODE_R, y: from.y + ((to.y - from.y) / d) * NODE_R }
  }
  const curves = edges.map((edge) => {
    const a = at.get(edge.speaker_name)!
    const b = at.get(edge.addressee_name)!
    const c = { x: (a.x + b.x) / 2 - 0.18 * (b.y - a.y), y: (a.y + b.y) / 2 + 0.18 * (b.x - a.x) }
    const s = toward(a, c)
    const e = toward(b, c)
    return {
      edge, c,
      d: `M${s.x} ${s.y}Q${c.x} ${c.y} ${e.x} ${e.y}`,
      label: { x: 0.25 * s.x + 0.5 * c.x + 0.25 * e.x, y: 0.25 * s.y + 0.5 * c.y + 0.25 * e.y },
    }
  })
  return { nodes, curves }
}

/** the read view of a page: redrawn in Vietnamese once translated, unless the Japanese original is asked for */
export const readSurface = (translated: boolean, showJa: boolean): 'canvas' | 'redraw' => (translated && !showJa ? 'redraw' : 'canvas')

/** the page's lines in the shape the lettering code takes, keyed by bubble id; the Vietnamese is passed through untouched */
export function regionTranslations(lines: Line[], ledgerOn = true): Record<string, RegionTranslation> {
  const text = (l: Line) => (ledgerOn ? l.vi : l.vi_base) // the same switch as the inspector
  return Object.fromEntries(lines.filter(text).map((l) => [l.bubble_id, {
    id: l.bubble_id, ja: l.ja, vi: text(l), role: l.narration ? 'narration' : 'dialogue',
    speaker: l.speaker_name ?? 'unknown', to: l.addressee_name ?? 'unknown', style: [], seq: l.n, fixes: [],
  }]))
}

/** regions that need their Vietnamese in a box: not erasable (once patches were tried) or not fitting */
export const fallbackIds = (renders: Pick<RegionRender, 'id' | 'status' | 'overflow'>[], patchesTried: boolean) =>
  renders.filter((r) => (patchesTried && r.status === 'needs-inpaint') || r.overflow).map((r) => r.id)

/** id of the smallest region (its balloon when it has one) under the point, in image pixels */
export function hitRegion(regions: { id: string; box: Box; bubble?: Box }[], x: number, y: number): string | null {
  const hit = regions
    .map((r) => ({ id: r.id, b: r.bubble ?? r.box }))
    .filter(({ b }) => x >= b.x && y >= b.y && x <= b.x + b.w && y <= b.y + b.h)
    .sort((p, q) => p.b.w * p.b.h - q.b.w * q.b.h)
  return hit[0]?.id ?? null
}

/** greedy word wrap; a word wider than the line gets its own line, nothing is dropped */
export function wrapLines(text: string, maxWidth: number, measure: (s: string) => number): string[] {
  const out: string[] = []
  for (const paragraph of text.split('\n')) {
    let line = ''
    for (const word of paragraph.split(/\s+/).filter(Boolean)) {
      const next = line ? `${line} ${word}` : word
      if (line && measure(next) > maxWidth) {
        out.push(line)
        line = word
      } else line = next
    }
    if (line) out.push(line)
  }
  return out
}

export const NO_SPEAKERS = 'Chưa có nhãn người nói: chỉ chạy phát hiện'

/** The sidebar's whole-series button: blue when it can be clicked, gray while a job runs or when it has nothing to do. */
export function allButton(s: { job: 'translate' | null; translatable: boolean; pages: number; remaining: number; price?: Price }): { label: string; disabled: boolean; redo: boolean; title?: string; hint?: string } {
  const off = (label: string, title?: string) => ({ label, title, disabled: true, redo: false })
  if (s.job === 'translate') return off('Đang dịch…')
  if (!s.translatable) return off('Dịch cả bộ', NO_SPEAKERS)
  if (!s.pages) return off('Dịch cả bộ') // the page list is still loading
  const redo = s.remaining === 0
  return { label: redo ? 'Dịch lại cả bộ…' : 'Dịch cả bộ', hint: callsLabel(redo ? s.pages : s.remaining, s.price), disabled: false, redo }
}

/** The server's page order for file names (2.png before 10.png), so the preview matches the saved series. */
export function byPageNumber(a: string, b: string): number {
  const x = a.split(/(\d+)/), y = b.split(/(\d+)/)
  for (let i = 0; i < Math.min(x.length, y.length); i++) {
    const p = x[i].toLowerCase(), q = y[i].toLowerCase()
    const d = i % 2 ? Number(p) - Number(q) : p < q ? -1 : p > q ? 1 : 0 // odd parts are the digit runs
    if (d) return d
  }
  return x.length - y.length
}

/** Why a word on the page was left untranslated: what the reader model took it for. Plain words, no tags. */
export const skippedReason = (role: string) =>
  ({
    sfx: 'Máy coi chữ này là hiệu ứng âm thanh vẽ trong tranh, nên để nguyên.',
    decorative: 'Máy coi chữ này là tên truyện hoặc chữ trang trí, nên để nguyên.',
    none: 'Máy không thấy chữ ở đây, nên để nguyên.',
  })[role] ?? 'Chữ này đang để nguyên, chưa dịch.'

/** "2 chữ để nguyên": the reader's count of words the page left untranslated */
export const skippedCount = (n: number) => `${n} chữ để nguyên`

/** The rectangle between two points of a drag, in image pixels, clipped to the page; null when too small to hold a glyph. */
export function dragBox(a: { x: number; y: number }, b: { x: number; y: number }, w: number, h: number, min = 8) {
  const x0 = Math.max(0, Math.min(a.x, b.x)), y0 = Math.max(0, Math.min(a.y, b.y))
  const x1 = Math.min(w, Math.max(a.x, b.x)), y1 = Math.min(h, Math.max(a.y, b.y))
  if (x1 - x0 < min || y1 - y0 < min) return null
  return { x: Math.round(x0), y: Math.round(y0), w: Math.round(x1 - x0), h: Math.round(y1 - y0) }
}

/** the reader's offer once a page has lines added after it was translated: what it costs comes first */
export const redoPageLabel = (price: Price = READING) => `Dịch lại trang này · ${callsLabel(1, price)}`

/** a line whose address terms the reader can change: both people known, and not narration */
export const canFixAddress = (l: Pick<Line, 'speaker' | 'addressee' | 'narration'>) => !!(l.speaker && l.addressee && !l.narration)

/** what replaying the read pages after a lock may cost at most: pages it does not change come back from the cache */
export const lockCostLabel = (translatedPages: number, price: Price = READING) =>
  translatedPages ? `Dịch lại ${translatedPages} trang đã đọc, ${callsLabel(translatedPages, price).replace('≈', 'tối đa')}` : null

/** the balloons that turn from Japanese into Vietnamese on this paint. One still waiting for its patch shows
 * Japanese, so it turns on the second paint. 40 ms apart in reading order, capped so a busy page does not drag. */
export function revealBoxes(targets: { id: string; box: Box }[], renders: Pick<RegionRender, 'id' | 'status'>[], patchesTried: boolean, seq: (id: string) => number) {
  const waiting = new Set(patchesTried ? [] : renders.filter((r) => r.status === 'needs-inpaint').map((r) => r.id))
  const boxes = targets.filter((t) => !waiting.has(t.id)).map(({ id, box }) => ({ ...box, id, delay: Math.min((seq(id) - 1) * 40, 320) }))
  return { boxes, done: !waiting.size }
}

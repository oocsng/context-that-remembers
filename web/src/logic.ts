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

const TYPING = ['INPUT', 'SELECT', 'TEXTAREA']

export function keyAction(
  e: { key: string; ctrlKey: boolean; metaKey: boolean; altKey?: boolean; shiftKey?: boolean; target: { tagName?: string; isContentEditable?: boolean } | null },
  dialogOpen: boolean,
): Action | null {
  const t = e.target
  if (t && (t.isContentEditable || TYPING.includes(t.tagName ?? ''))) return null
  if (e.altKey || e.shiftKey) return null // Alt+arrows are the browser's back and forward
  const mod = e.ctrlKey || e.metaKey
  if (mod) return e.key === ',' ? { kind: 'settings' } : null
  if (dialogOpen) return null
  switch (e.key) {
    case 'ArrowLeft': return { kind: 'page', delta: -1 }
    case 'ArrowRight': return { kind: 'page', delta: 1 }
    case 'ArrowUp': return { kind: 'line', delta: -1 }
    case 'ArrowDown': return { kind: 'line', delta: 1 }
    // a focused button keeps its own Enter
    case 'Enter': return t?.tagName === 'BUTTON' || t?.tagName === 'A' || t?.tagName === 'SUMMARY' ? null : { kind: 'translate' }
    default: return null
  }
}

/** Clamped, no wrap; from no selection (or one not on this page) goes to the first line. */
export function stepLine(lines: { bubble_id: string }[], selected: string | null, delta: -1 | 1): string | null {
  if (!lines.length) return null
  const i = lines.findIndex((l) => l.bubble_id === selected)
  if (i < 0) return lines[0].bubble_id
  return lines[Math.min(lines.length - 1, Math.max(0, i + delta))].bubble_id
}

export const sourceLabel = (source: NonNullable<Line['source']>) =>
  ({ locked: 'Khoá', ledger: 'Theo sổ', inferred: 'Suy luận', neutral: 'Cần xem lại' })[source]

/** Tier 2 speaker sources (annotation, heuristic) are not the four ledger sources */
export const speakerSourceLabel = (source: string) => ({ annotation: 'Nhãn người gán', heuristic: 'Suy đoán' })[source] ?? source

export const sceneLabel = (scene: NonNullable<Scene>) =>
  ({ present: 'Hiện tại', flashback: 'Hồi tưởng', return: 'Trở về hiện tại' })[scene]

export const HUES = 8 // palette size, --h0 .. --h7 in tokens.css

const hash = (s: string) => {
  let h = 2166136261 // FNV-1a
  for (const c of s) h = Math.imul(h ^ c.codePointAt(0)!, 16777619)
  return h >>> 0
}

/**
 * Hue index (0..HUES-1) per bubble id, by speaker (by address pair when the series has no speaker labels).
 * A speaker's preferred hue comes from its id alone, so it is the same on every page and every run; only when two
 * speakers of one page prefer the same hue does the later one (reading order) take the next free one.
 * Narration (the 'narrator' speaker of Manga109 included) and lines without a key are absent: they keep the neutral look.
 */
export function lineHues(lines: Line[] | null | undefined): Map<string, number> {
  const out = new Map<string, number>()
  const byKey = new Map<string, number>()
  const used = new Set<number>()
  for (const l of [...(lines ?? [])].sort((a, b) => a.n - b.n)) {
    const key = l.narration || l.speaker === 'narrator' ? null : l.speaker ?? l.pair?.join('|') ?? null
    if (!key) continue
    let h = byKey.get(key)
    if (h === undefined) {
      h = hash(key) % HUES
      for (let i = 0; i < HUES && used.has(h); i++) h = (h + 1) % HUES
      byKey.set(key, h)
      used.add(h)
    }
    out.set(l.bubble_id, h)
  }
  return out
}

/** "tớ – cậu": the address pair of a line, on the page, in the inspector and in the tooltip */
export const pairLabel = (l: Pick<Line, 'pair'>) => (l.pair ? `${l.pair[0]} – ${l.pair[1]}` : null)

export const inReadingOrder = (p: Page) => [...p.bubbles].sort((a, b) => a.n - b.n)

/** "A → B", or why there is none */
export function who(l: Line): string {
  if (l.narration) return 'Dẫn chuyện'
  if (!l.speaker_name) return 'Chưa rõ người nói'
  return `${l.speaker_name} → ${l.addressee_name ?? 'chưa rõ người nghe'}`
}

export const mainLabel = (translatable: boolean) => (translatable ? 'Dịch trang' : 'Phân tích trang')

export const progressLabel = (job: { done: number; total: number; elapsed_s: number }) =>
  `Đang dịch ${job.done} / ${job.total} · ${Math.round(job.elapsed_s)} s`

export const progressFraction = (job: { done: number; total: number }) => (job.total > 0 ? Math.min(1, job.done / job.total) : 0)

/**
 * Window width from which the toolbar (job running, the widest case) fits one row. `wide`: the sidebar is a column (>= 1200px).
 * The column is counted open or collapsed alike, so collapsing it never changes the rows (the toolbar would be squeezed while it slides).
 */
export const oneRowWidth = (inspector: boolean, wide: boolean) => 920 + (inspector ? 340 : 0) + (wide ? 220 : 0)

/** the pipeline makes two model calls per page (ledger run and no-ledger run) */
export const callsLabel = (pages: number) => `≈ ${2 * pages} lượt gọi`

const withReplay = (verb: string, translatedPages: number) => (translatedPages ? `${verb} · dịch lại ${translatedPages} trang` : verb)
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

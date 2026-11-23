import type { components } from './schema'

type Line = components['schemas']['LineOut']
type Page = components['schemas']['PageOut']
type Scene = Page['scene']

export type Action =
  | { kind: 'page'; delta: -1 | 1 }
  | { kind: 'line'; delta: -1 | 1 }
  | { kind: 'translate' }
  | { kind: 'settings' }

const TYPING = ['INPUT', 'SELECT', 'TEXTAREA']

export function keyAction(
  e: { key: string; ctrlKey: boolean; metaKey: boolean; target: { tagName?: string; isContentEditable?: boolean } | null },
  dialogOpen: boolean,
): Action | null {
  const t = e.target
  if (t && (t.isContentEditable || TYPING.includes(t.tagName ?? ''))) return null
  const mod = e.ctrlKey || e.metaKey
  if (mod) return e.key === ',' ? { kind: 'settings' } : null
  if (dialogOpen) return null
  switch (e.key) {
    case 'ArrowLeft': return { kind: 'page', delta: -1 }
    case 'ArrowRight': return { kind: 'page', delta: 1 }
    case 'ArrowUp': return { kind: 'line', delta: -1 }
    case 'ArrowDown': return { kind: 'line', delta: 1 }
    // a focused button keeps its own Enter
    case 'Enter': return t?.tagName === 'BUTTON' || t?.tagName === 'A' ? null : { kind: 'translate' }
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

export const sceneLabel = (scene: NonNullable<Scene>) =>
  ({ present: 'Hiện tại', flashback: 'Hồi tưởng', return: 'Trở về hiện tại' })[scene]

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

/** the pipeline makes two model calls per page (ledger run and no-ledger run) */
export const callsLabel = (pages: number) => `≈ ${2 * pages} lượt gọi`

const withReplay = (verb: string, translatedPages: number) => (translatedPages ? `${verb} · dịch lại ${translatedPages} trang` : verb)
export const applyLabel = (translatedPages: number) => withReplay('Áp dụng', translatedPages)
export const lockLabel = (translatedPages: number) => withReplay('Khoá', translatedPages)

import { describe, expect, it } from 'vitest'
import { HUES, applyLabel, lineHues, pairLabel, speakerSourceLabel, callsLabel, compareStats, gainLabel, ledgerLayout, lockLabel, keyAction, mainLabel, oneRowWidth, progressFraction, progressLabel, ratePct, sceneLabel, signed, sourceLabel, stepLine, unlockLabel } from './logic'
import type { components } from './schema'

const key = (k: string, extra: object = {}, target: object | null = null) =>
  ({ key: k, ctrlKey: false, metaKey: false, target, ...extra })

describe('keyAction', () => {
  it('maps arrows, Enter and Ctrl+,', () => {
    expect(keyAction(key('ArrowLeft'), false)).toEqual({ kind: 'page', delta: -1 })
    expect(keyAction(key('ArrowRight'), false)).toEqual({ kind: 'page', delta: 1 })
    expect(keyAction(key('ArrowUp'), false)).toEqual({ kind: 'line', delta: -1 })
    expect(keyAction(key('ArrowDown'), false)).toEqual({ kind: 'line', delta: 1 })
    expect(keyAction(key('Enter'), false)).toEqual({ kind: 'translate' })
    expect(keyAction(key(',', { ctrlKey: true }), false)).toEqual({ kind: 'settings' })
    expect(keyAction(key(',', { metaKey: true }), false)).toEqual({ kind: 'settings' })
    expect(keyAction(key(','), false)).toBeNull()
    expect(keyAction(key('ArrowLeft', { ctrlKey: true }), false)).toBeNull()
    expect(keyAction(key('x'), false)).toBeNull()
  })

  it('ignores inputs and open dialogs', () => {
    for (const tagName of ['INPUT', 'SELECT', 'TEXTAREA']) {
      expect(keyAction(key('ArrowLeft', {}, { tagName }), false)).toBeNull()
    }
    expect(keyAction(key('Enter', {}, { tagName: 'DIV', isContentEditable: true }), false)).toBeNull()
    expect(keyAction(key('ArrowLeft', {}, { tagName: 'DIV' }), false)).toEqual({ kind: 'page', delta: -1 })
    expect(keyAction(key('ArrowLeft'), true)).toBeNull()
    expect(keyAction(key('Enter'), true)).toBeNull()
  })

  it('leaves Alt and Shift chords to the browser', () => {
    expect(keyAction(key('ArrowLeft', { altKey: true }), false)).toBeNull()
    expect(keyAction(key('ArrowRight', { altKey: true }), false)).toBeNull()
    expect(keyAction(key('ArrowUp', { shiftKey: true }), false)).toBeNull()
    expect(keyAction(key('Enter', { shiftKey: true }), false)).toBeNull()
  })

  it('leaves Enter on a focused button to the button', () => {
    expect(keyAction(key('Enter', {}, { tagName: 'BUTTON' }), false)).toBeNull()
    expect(keyAction(key('Enter', {}, { tagName: 'SUMMARY' }), false)).toBeNull() // a disclosure toggle, not a translate
    expect(keyAction(key('ArrowRight', {}, { tagName: 'BUTTON' }), false)).toEqual({ kind: 'page', delta: 1 })
  })
})

describe('stepLine', () => {
  const lines = [{ bubble_id: 'a' }, { bubble_id: 'b' }, { bubble_id: 'c' }]
  it('clamps at both ends and starts at the first line', () => {
    expect(stepLine(lines, null, 1)).toBe('a')
    expect(stepLine(lines, null, -1)).toBe('a')
    expect(stepLine(lines, 'a', 1)).toBe('b')
    expect(stepLine(lines, 'c', 1)).toBe('c')
    expect(stepLine(lines, 'a', -1)).toBe('a')
    expect(stepLine(lines, 'gone', 1)).toBe('a')
    expect(stepLine([], null, 1)).toBeNull()
  })
})

describe('labels', () => {
  it('names sources and scenes', () => {
    expect(sourceLabel('locked')).toBe('Khoá')
    expect(sourceLabel('ledger')).toBe('Theo sổ')
    expect(sourceLabel('inferred')).toBe('Suy luận')
    expect(sourceLabel('neutral')).toBe('Cần xem lại')
    expect(speakerSourceLabel('annotation')).toBe('Nhãn người gán')
    expect(speakerSourceLabel('heuristic')).toBe('Suy đoán')
    expect(speakerSourceLabel('other')).toBe('other')
    expect(sceneLabel('present')).toBe('Hiện tại')
    expect(sceneLabel('flashback')).toBe('Hồi tưởng')
    expect(sceneLabel('return')).toBe('Trở về hiện tại')
  })
})

describe('translate labels', () => {
  it('names the main action by series kind', () => {
    expect(mainLabel(true)).toBe('Dịch trang')
    expect(mainLabel(false)).toBe('Phân tích trang')
  })

  it('shows progress with whole seconds', () => {
    expect(progressLabel({ done: 3, total: 9, elapsed_s: 12.4 })).toBe('Đang dịch 3 / 9 · 12 s')
    expect(progressLabel({ done: 0, total: 0, elapsed_s: 0.6 })).toBe('Đang dịch 0 / 0 · 1 s')
  })

  it('counts two model calls per page', () => {
    expect(callsLabel(5)).toBe('≈ 10 lượt gọi')
    expect(callsLabel(0)).toBe('≈ 0 lượt gọi')
  })
})

describe('applyLabel and lockLabel', () => {
  it('name the replay only when pages are translated', () => {
    expect(applyLabel(0)).toBe('Áp dụng')
    expect(applyLabel(3)).toBe('Áp dụng · dịch lại 3 trang')
    expect(lockLabel(0)).toBe('Khoá')
    expect(lockLabel(1)).toBe('Khoá · dịch lại 1 trang')
    expect(unlockLabel(0)).toBe('Bỏ khoá')
    expect(unlockLabel(2)).toBe('Bỏ khoá · dịch lại 2 trang')
  })
})

type Line = components['schemas']['LineOut']
const ln = (vi: string, vi_base: string, tokens: string[]) => ({ vi, vi_base, tokens }) as Line

describe('compareStats', () => {
  it('counts differing lines and lines with a pair', () => {
    const s = compareStats([ln('a', 'a', []), ln('b', 'x', ['em', 'anh']), ln('c', 'c', ['tôi', 'cậu'])])
    expect(s).toEqual({ n: 3, diff: 1, paired: 2 })
    expect(compareStats([])).toEqual({ n: 0, diff: 0, paired: 0 })
  })
})

const edge = (a: string, b: string, flashback = false) =>
  ({ speaker_name: a, addressee_name: b, self_term: 'x', target_term: 'y', source: 'ledger', flashback }) as components['schemas']['EdgeOut']

describe('ledgerLayout', () => {
  it('puts nodes on a circle of 34% of the shorter side, first at the top, clockwise', () => {
    const { nodes } = ledgerLayout([edge('A', 'B'), edge('B', 'C')], 200, 100)
    expect(nodes.map((n) => n.name)).toEqual(['A', 'B', 'C'])
    expect(nodes[0].x).toBeCloseTo(100)
    expect(nodes[0].y).toBeCloseTo(50 - 34)
    expect(nodes[1].x).toBeGreaterThan(100) // clockwise from the top is to the right first
    for (const n of nodes) expect(Math.hypot(n.x - 100, n.y - 50)).toBeCloseTo(34)
  })

  it('bends A to B to the right of its direction, and B to A the other way', () => {
    const { curves } = ledgerLayout([edge('A', 'B'), edge('B', 'A')], 100, 100) // A (50,16), B (50,84)
    const [ab, ba] = curves
    expect(ab.c.x).toBeCloseTo(50 - 0.18 * 68) // heading down, right is the screen's left
    expect(ab.c.y).toBeCloseTo(50)
    expect(ba.c.x).toBeCloseTo(50 + 0.18 * 68)
    expect(ab.label.x).toBeLessThan(50)
    expect(ba.label.x).toBeGreaterThan(50)
  })

  it('has no nodes without edges', () => {
    expect(ledgerLayout([], 100, 100)).toEqual({ nodes: [], curves: [] })
  })
})

describe('metrics labels', () => {
  it('signs a number, and never prints -0', () => {
    expect(signed(0.5, 3)).toBe('+0.500')
    expect(signed(-0.5, 3)).toBe('-0.500')
    expect(signed(-0.0004, 3)).toBe('+0.000')
    expect(signed(null, 3)).toBe('—')
  })

  it('prints a rate as a percentage with n, or a dash when nothing was scored', () => {
    expect(ratePct({ accuracy: 0.8, n: 20 })).toBe('80.0% (n=20)')
    expect(ratePct(null)).toBe('—')
  })

  it('gives the gain over the no-ledger run in points, only when both runs scored', () => {
    expect(gainLabel({ accuracy: 0.9, n: 10 }, { accuracy: 0.8, n: 10 })).toBe('+10.0 điểm so với không sổ')
    expect(gainLabel({ accuracy: 0.7, n: 10 }, { accuracy: 0.8, n: 10 })).toBe('-10.0 điểm so với không sổ')
    expect(gainLabel({ accuracy: 0.9, n: 10 }, null)).toBeNull()
    expect(gainLabel(null, { accuracy: 0.8, n: 10 })).toBeNull()
  })
})

describe('progressFraction', () => {
  it('is done over total, clamped to 0..1', () => {
    expect(progressFraction({ done: 3, total: 12 })).toBe(0.25)
    expect(progressFraction({ done: 0, total: 0 })).toBe(0)
    expect(progressFraction({ done: 15, total: 12 })).toBe(1)
  })
})

describe('oneRowWidth', () => {
  it('is 920 plus the inspector and the sidebar column; the column counts whether open or collapsed', () => {
    expect(oneRowWidth(false, false)).toBe(920)
    expect(oneRowWidth(true, false)).toBe(1260)
    expect(oneRowWidth(false, true)).toBe(1140)
    expect(oneRowWidth(true, true)).toBe(1480)
  })
})

describe('pairLabel', () => {
  it('joins the two terms, or is null without a pair', () => {
    expect(pairLabel({ pair: ['tớ', 'cậu'] })).toBe('tớ – cậu')
    expect(pairLabel({ pair: null })).toBeNull()
  })
})

describe('lineHues', () => {
  type L = components['schemas']['LineOut']
  const line = (n: number, speaker: string | null, extra: Partial<L> = {}) =>
    ({ bubble_id: 'b' + n, n, speaker, narration: false, pair: speaker ? ['tớ', 'cậu'] : null, ...extra }) as L

  it('gives one hue per speaker, in range, and the same hue to the same speaker', () => {
    const h = lineHues([line(1, 'ann'), line(2, 'bob'), line(3, 'ann')])
    expect(h.get('b1')).toBe(h.get('b3'))
    expect(h.get('b1')).not.toBe(h.get('b2'))
    for (const v of h.values()) expect(v >= 0 && v < HUES).toBe(true)
  })

  it('is deterministic, so a speaker keeps the hue across pages and reloads', () => {
    const alone = lineHues([line(1, 'ann')]).get('b1')
    expect(lineHues([line(1, 'ann')]).get('b1')).toBe(alone)
    const solo = (s: string) => lineHues([line(1, s)]).get('b1')
    const other = ['bob', 'cat', 'dan', 'eve'].find((s) => solo(s) !== alone)! // one that does not collide with ann
    const both = lineHues([line(1, other), line(2, 'ann')])
    expect(both.get('b2')).toBe(alone)
    expect(both.get('b1')).toBe(solo(other))
  })

  it('never gives two speakers of a page the same hue while hues remain', () => {
    const speakers = Array.from({ length: HUES }, (_, i) => 'who-' + i)
    const h = lineHues(speakers.map((s, i) => line(i + 1, s)))
    expect(new Set(h.values()).size).toBe(HUES)
    expect(lineHues(speakers.map((s, i) => line(i + 1, s)).reverse()).size).toBe(HUES)
  })

  it('reuses hues when a page has more speakers than hues', () => {
    const h = lineHues(Array.from({ length: HUES + 3 }, (_, i) => line(i + 1, 's' + i)))
    expect(h.size).toBe(HUES + 3)
  })

  it('leaves narration and lines without a speaker neutral (absent)', () => {
    const h = lineHues([line(1, null), line(2, 'ann', { narration: true }), line(3, 'ann'), line(4, 'narrator')]) // Manga109 labels every line 'narrator'
    expect([...h.keys()]).toEqual(['b3'])
  })

  it('falls back to the address pair when the series has no speaker', () => {
    const h = lineHues([line(1, null, { pair: ['tao', 'mày'] }), line(2, null, { pair: ['tao', 'mày'] }), line(3, null, { pair: ['tớ', 'cậu'] })])
    expect(h.get('b1')).toBe(h.get('b2'))
    expect(h.get('b1')).not.toBe(h.get('b3'))
  })

  it('is empty without lines', () => {
    expect(lineHues(undefined).size).toBe(0)
    expect(lineHues([]).size).toBe(0)
  })
})

import { describe, expect, it } from 'vitest'
import { revealBoxes, dueProposals, canFixAddress, dragBox, lockCostLabel, redoPageLabel, skippedCount, skippedReason, stepZoom, allButton, byPageNumber, compareLabel, duration, priceOf, tookLabel, openUpload, fallbackIds, hitRegion, readSurface, regionTranslations, uploadLabel, wrapLines, HUES, applyLabel, lineHues, pairLabel, speakerSourceLabel, callsLabel, compareStats, gainLabel, ledgerLayout, lockLabel, keyAction, mainLabel, oneRowWidth, progressFraction, progressLabel, ratePct, sceneLabel, signed, sourceLabel, stepLine, unlockLabel } from './logic'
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
  // zoom: + arrives with Shift on most keyboards; Ctrl is left to the browser's own zoom
  expect(keyAction(key('+', { shiftKey: true }), false)).toEqual({ kind: 'zoom', delta: 1 })
  expect(keyAction(key('='), false)).toEqual({ kind: 'zoom', delta: 1 })
  expect(keyAction(key('-'), false)).toEqual({ kind: 'zoom', delta: -1 })
  expect(keyAction(key('0'), false)).toEqual({ kind: 'zoom', delta: 0 })
  expect(keyAction(key('-', { ctrlKey: true }), false)).toBeNull()
  expect(keyAction(key('+'), true)).toBeNull()
  expect([stepZoom(1, 1), stepZoom(4, 1), stepZoom(1, -1), stepZoom(3, -1), stepZoom(3, 0)]).toEqual([1.5, 4, 1, 2, 1])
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
  it('steps over the other lines of the selected balloon', () => {
    expect(stepLine(lines, 'a', 1, ['a', 'b'])).toBe('c')
    expect(stepLine(lines, 'c', -1, ['b', 'c'])).toBe('a')
    expect(stepLine(lines, 'b', 1, ['b', 'c'])).toBe('b')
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
    expect(speakerSourceLabel('vision')).toBe('Model đọc ảnh đoán')
    expect(speakerSourceLabel('none')).toBe('—')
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
    expect(callsLabel(5)).toBe('≈ 5 lượt gọi') // reading: one call a page, the version with the ledger
    expect(callsLabel(5, { perPage: 2 })).toBe('≈ 10 lượt gọi') // explore mode also translates without it
    expect(callsLabel(0)).toBe('≈ 0 lượt gọi')
    expect(callsLabel(15, { perPage: 1, pageCost: 0.0004 })).toBe('≈ 15 lượt gọi · ~$0.006')
    expect(callsLabel(15, { perPage: 2, pageCost: 0.004 })).toBe('≈ 30 lượt gọi · ~$0.12')
    expect(callsLabel(1, { perPage: 1, pageCost: 0.0002 })).toBe('≈ 1 lượt gọi · ~<$0.001')
  })
  it('prices the comparison run from the status', () => {
    expect(priceOf({ settings: { compare: false }, page_cost_usd: 0.0004 })).toEqual({ perPage: 1, pageCost: 0.0004 })
    expect(priceOf({ settings: { compare: true }, page_cost_usd: null })).toEqual({ perPage: 2, pageCost: null })
    expect(compareLabel(12, { perPage: 1, pageCost: 0.0004 })).toBe('Dịch đối chiếu 12 trang · ~$0.005')
    expect(compareLabel(12, { perPage: 1 })).toBe('Dịch đối chiếu 12 trang')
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

describe('uploadLabel', () => {
  it('counts the pages that can be read already', () => {
    expect(uploadLabel({ done: 0, total: 4 })).toBe('Đang tải lên: xong 0 / 4 trang')
    expect(uploadLabel({ done: 3, total: 4 })).toBe('Đang tải lên: xong 3 / 4 trang')
  })
})

describe('openUpload', () => {
  it('leaves the raw preview once the page being looked at is ready, or nothing more is coming', () => {
    expect(openUpload(undefined, 0, true)).toBe(false) // not listed yet
    expect(openUpload(1, 0, true)).toBe(true)
    expect(openUpload(5, 20, true)).toBe(false) // looking further ahead: no jump back
    expect(openUpload(5, 20, false)).toBe(true)
    expect(openUpload(undefined, 0, false)).toBe(false)
  })
})

describe('duration and tookLabel', () => {
  const job = { kind: 'translate', state: 'done', done: 3, elapsed_s: 35.4 }
  it('is seconds under a minute, then minutes and seconds', () => {
    expect(duration(0.2)).toBe('0 s')
    expect(duration(59.4)).toBe('59 s')
    expect(duration(59.6)).toBe('1:00')
    expect(duration(492)).toBe('8:12')
  })
  it('says what the finished job did and how long it took', () => {
    expect(tookLabel(job)).toBe('Đã dịch 3 trang · 35 s')
    expect(tookLabel({ ...job, kind: 'replay' })).toBe('Đã dịch lại 3 trang · 35 s')
    expect(tookLabel({ ...job, kind: 'compare' })).toBe('Đã dịch đối chiếu 3 trang · 35 s')
    expect(tookLabel(job, false)).toBe('Đã phân tích 3 trang · 35 s')
    expect(tookLabel({ ...job, kind: 'upload', done: 40, elapsed_s: 228 })).toBe('Tải xong 40 trang · 3:48')
    expect(tookLabel({ ...job, state: 'stopped' })).toBe('Đã dừng · 3 trang · 35 s')
  })
  it('is nothing while the job runs or after it failed', () => {
    expect(tookLabel({ ...job, state: 'running' })).toBeNull()
    expect(tookLabel({ ...job, state: 'error' })).toBeNull()
  })
})

describe('oneRowWidth', () => {
  it('is 1050 plus the inspector and the sidebar column; the column counts whether open or collapsed', () => {
    expect(oneRowWidth(false, false)).toBe(1050)
    expect(oneRowWidth(true, false)).toBe(1390)
    expect(oneRowWidth(false, true)).toBe(1270)
    expect(oneRowWidth(true, true)).toBe(1610)
    expect(oneRowWidth(true, true, true)).toBe(1800) // room for the language toggle and the last job's time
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
  const cast = ['Bill', 'Don', 'Lene', 'Siora']

  it('numbers the sorted speakers of the series 0, 1, 2 ... (golden)', () => {
    const h = lineHues([line(1, 'Siora'), line(2, 'Bill'), line(3, 'Lene'), line(4, 'Don')], cast)
    expect([h.get('b2'), h.get('b4'), h.get('b3'), h.get('b1')]).toEqual([0, 1, 2, 3])
  })

  it('gives a speaker the same hue on every page, whatever else the page holds', () => {
    const a = lineHues([line(1, 'Lene')], cast).get('b1')
    expect(lineHues([line(1, 'Siora'), line(2, 'Lene'), line(3, 'Bill')], cast).get('b2')).toBe(a)
  })

  it('does not depend on the order of the speaker list or of the lines', () => {
    const one = lineHues([line(1, 'Don'), line(2, 'Bill')], ['Siora', 'Don', 'Bill', 'Lene'])
    const two = lineHues([line(2, 'Bill'), line(1, 'Don')], ['Lene', 'Bill', 'Siora', 'Don'])
    expect([...one].sort()).toEqual([...two].sort())
  })

  it('gives distinct speakers distinct hues up to HUES, then wraps', () => {
    const ids = Array.from({ length: HUES + 2 }, (_, i) => 'who-' + String(i).padStart(2, '0'))
    const h = lineHues(ids.map((s, i) => line(i + 1, s)), ids)
    expect(new Set(ids.slice(0, HUES).map((_, i) => h.get('b' + (i + 1)))).size).toBe(HUES)
    expect(h.get('b' + (HUES + 1))).toBe(h.get('b1'))
  })

  it('still colours a speaker the series list does not know', () => {
    expect(lineHues([line(1, 'zed')], cast).get('b1')).toBeDefined()
    expect(lineHues([line(1, 'Don')], cast).get('b1')).toBe(1) // the known ones keep their place (zed sorts after them)
  })

  it('leaves narration and lines without a speaker neutral (absent)', () => {
    const h = lineHues([line(1, null), line(2, 'Don', { narration: true }), line(3, 'Don'), line(4, 'narrator')], cast) // Manga109 labels every line 'narrator'
    expect([...h.keys()]).toEqual(['b3'])
  })

  it('is empty without lines', () => {
    expect(lineHues(undefined, cast).size).toBe(0)
    expect(lineHues([], cast).size).toBe(0)
  })
})

describe('redrawn read view', () => {
  const line = (n: number, extra: object = {}) =>
    ({ bubble_id: `b${n}`, n, ja: 'はい', vi: 'Vâng', narration: false, speaker_name: 'An', addressee_name: 'Bình', ...extra }) as components['schemas']['LineOut']

  it('draws only translated pages, unless Japanese is asked for', () => {
    expect(readSurface(false, false)).toBe('canvas')
    expect(readSurface(true, false)).toBe('redraw')
    expect(readSurface(true, true)).toBe('canvas')
  })

  it('turns lines into region translations with the Vietnamese untouched', () => {
    const t = regionTranslations([line(1), line(2, { narration: true, speaker_name: null, addressee_name: null }), line(3, { vi: '' })])
    expect(Object.keys(t)).toEqual(['b1', 'b2'])
    expect(t.b1).toEqual({ id: 'b1', ja: 'はい', vi: 'Vâng', role: 'dialogue', speaker: 'An', to: 'Bình', style: [], seq: 1, fixes: [] })
    expect(t.b2).toMatchObject({ role: 'narration', speaker: 'unknown', to: 'unknown' })
  })

  it('letters the no-ledger text when the ledger is off', () => {
    const t = regionTranslations([line(1, { vi: 'Cậu', vi_base: 'Bạn' }), line(2, { vi: 'Ừ', vi_base: '' })], false)
    expect(Object.keys(t)).toEqual(['b1'])
    expect(t.b1.vi).toBe('Bạn')
  })

  it('boxes what could not be erased (once patches were tried) and what overflows', () => {
    const renders = [{ id: 'a', status: 'needs-inpaint' as const }, { id: 'b', status: 'lettered' as const }]
    expect(fallbackIds(renders, true)).toEqual(['a'])
    expect(fallbackIds(renders, false)).toEqual([])
    expect(fallbackIds([{ id: 'c', status: 'lettered', overflow: true }], false)).toEqual(['c'])
  })

  it('hits the smallest region under the pointer, by balloon when there is one', () => {
    const regions = [
      { id: 'big', box: { x: 0, y: 0, w: 100, h: 100 } },
      { id: 'small', box: { x: 40, y: 40, w: 5, h: 5 }, bubble: { x: 10, y: 10, w: 30, h: 30 } },
    ]
    expect(hitRegion(regions, 15, 15)).toBe('small')
    expect(hitRegion(regions, 42, 42)).toBe('big')
    expect(hitRegion(regions, 200, 200)).toBeNull()
  })

  it('wraps words to the width and keeps every one', () => {
    const measure = (s: string) => s.length
    expect(wrapLines('một hai ba bốn', 7, measure)).toEqual(['một hai', 'ba bốn'])
    expect(wrapLines('a\nnghiêng b', 3, measure)).toEqual(['a', 'nghiêng', 'b'])
  })

  it('toggles the language with J', () => {
    expect(keyAction(key('j'), false)).toEqual({ kind: 'lang' })
    expect(keyAction(key('J'), false)).toEqual({ kind: 'lang' })
    expect(keyAction(key('j', { ctrlKey: true }), false)).toBeNull()
    expect(keyAction(key('j', {}, { tagName: 'INPUT' }), false)).toBeNull()
    expect(keyAction(key('j'), true)).toBeNull()
  })
})

describe('allButton', () => {
  const idle = { job: null, translatable: true, pages: 6, remaining: 6 } as const
  it('is clickable before and after, never while a job runs', () => {
    expect(allButton(idle)).toEqual({ label: 'Dịch cả bộ', hint: '≈ 6 lượt gọi', disabled: false, redo: false })
    expect(allButton({ ...idle, price: { perPage: 2 } })).toMatchObject({ hint: '≈ 12 lượt gọi' })
    expect(allButton({ ...idle, job: 'translate', remaining: 3 })).toMatchObject({ label: 'Đang dịch…', disabled: true })
    expect(allButton({ ...idle, remaining: 0 })).toEqual({ label: 'Dịch lại cả bộ…', hint: '≈ 6 lượt gọi', disabled: false, redo: true })
  })
  it('says why it is disabled', () => {
    expect(allButton({ ...idle, translatable: false })).toMatchObject({ disabled: true, title: 'Chưa có nhãn người nói: chỉ chạy phát hiện' })
    expect(allButton({ ...idle, pages: 0, remaining: 0 })).toMatchObject({ disabled: true, redo: false })
  })
})

describe('byPageNumber', () => {
  it('orders file names like the server does', () => {
    expect(['10.png', 'b.png', '2.png', 'A.jpg'].sort(byPageNumber)).toEqual(['2.png', '10.png', 'A.jpg', 'b.png'])
    expect(['p10.jpg', 'p9.jpg', 'p1.jpg'].sort(byPageNumber)).toEqual(['p1.jpg', 'p9.jpg', 'p10.jpg'])
  })
})

describe('reader tools', () => {
  it('says why a word was left, in plain words', () => {
    expect(skippedReason('sfx')).toMatch(/hiệu ứng âm thanh/)
    expect(skippedReason('decorative')).toMatch(/tên truyện/)
    expect(skippedReason('weird')).toBe('Chữ này đang để nguyên, chưa dịch.')
    expect(skippedCount(2)).toBe('2 chữ để nguyên')
  })

  it('turns a drag into a box on the page, whichever way it went', () => {
    expect(dragBox({ x: 50, y: 80 }, { x: 10.4, y: 20.6 }, 100, 100)).toEqual({ x: 10, y: 21, w: 40, h: 59 })
    expect(dragBox({ x: -20, y: 10 }, { x: 30, y: 140 }, 100, 100)).toEqual({ x: 0, y: 10, w: 30, h: 90 })
    expect(dragBox({ x: 5, y: 5 }, { x: 9, y: 40 }, 100, 100)).toBeNull() // a click, not a box
  })

  it('shows the cost of translating the page again before the reader asks', () => {
    expect(redoPageLabel({ perPage: 1, pageCost: 0.0004 })).toBe('Dịch lại trang này · ≈ 1 lượt gọi · ~<$0.001')
    expect(redoPageLabel({ perPage: 2, pageCost: 0.003 })).toBe('Dịch lại trang này · ≈ 2 lượt gọi · ~$0.006')
    expect(redoPageLabel()).toBe('Dịch lại trang này · ≈ 1 lượt gọi') // no measured cost yet: the calls still show
  })

  it('fixes address terms only between two known people', () => {
    expect(canFixAddress({ speaker: 'a', addressee: 'b', narration: false })).toBe(true)
    expect(canFixAddress({ speaker: 'a', addressee: null, narration: false })).toBe(false)
    expect(canFixAddress({ speaker: 'narrator', addressee: 'b', narration: true })).toBe(false)
  })

  it('bounds what a lock may cost', () => {
    expect(lockCostLabel(0)).toBeNull()
    expect(lockCostLabel(3, { perPage: 1, pageCost: 0.002 })).toBe('Dịch lại 3 trang đã đọc, tối đa 3 lượt gọi · ~$0.006')
  })
})

describe('dueProposals', () => {
  it('asks only once the reader has reached the page, and never for an unknown page (0)', () => {
    const qs = [{ from_number: 3 }, { from_number: 0 }]
    expect(dueProposals(qs, 2)).toEqual([])
    expect(dueProposals(qs, 3)).toEqual([{ from_number: 3 }])
    expect(dueProposals(qs, 4)).toEqual([{ from_number: 3 }])
  })
})

it('revealBoxes holds back balloons waiting for a patch, and caps the stagger', () => {
  const box = { x: 0, y: 0, w: 1, h: 1 }
  const targets = [{ id: 'a', box }, { id: 'b', box }]
  const renders = [{ id: 'a', status: 'drawn' as never }, { id: 'b', status: 'needs-inpaint' as const }]
  const seq = (id: string) => (id === 'a' ? 1 : 30)
  const first = revealBoxes(targets, renders, false, seq)
  expect(first.boxes.map((x) => [x.id, x.delay])).toEqual([['a', 0]])
  expect(first.done).toBe(false)
  const second = revealBoxes(targets, renders, true, seq)
  expect(second.boxes.map((x) => [x.id, x.delay])).toEqual([['a', 0], ['b', 320]])
  expect(second.done).toBe(true)
})

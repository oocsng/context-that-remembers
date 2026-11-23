import { describe, expect, it } from 'vitest'
import { applyLabel, callsLabel, lockLabel, keyAction, mainLabel, progressLabel, sceneLabel, sourceLabel, stepLine } from './logic'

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

  it('leaves Enter on a focused button to the button', () => {
    expect(keyAction(key('Enter', {}, { tagName: 'BUTTON' }), false)).toBeNull()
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
  })
})

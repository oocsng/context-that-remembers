import { expect, test } from 'vitest'
import { balloonOutline, inOutline } from './outline'

/** white 200x200 page; ink(x, y) paints black */
function page(ink: (x: number, y: number) => boolean) {
  const data = new Uint8ClampedArray(200 * 200 * 4).fill(255)
  for (let y = 0; y < 200; y++) for (let x = 0; x < 200; x++) if (ink(x, y)) data.fill(0, (y * 200 + x) * 4, (y * 200 + x) * 4 + 3)
  return { width: 200, height: 200, data }
}
const box = { x: 80, y: 80, w: 40, h: 40 }
const glyph = (x: number, y: number) => x > 90 && x < 110 && y > 90 && y < 110

test('follows a round balloon around its text', () => {
  const edge = balloonOutline(page((x, y) => Math.abs(Math.hypot(x - 100, y - 100) - 40) < 2 || glyph(x, y)), box)!
  for (const [x, y] of edge) expect(Math.abs(Math.hypot(x - 100, y - 100) - 40)).toBeLessThan(4)
})

test('gives up on text with no balloon', () => {
  expect(balloonOutline(page(glyph), box)).toBeNull()
})

const ring = (x: number, y: number, cx: number, cy: number, r: number) => Math.abs(Math.hypot(x - cx, y - cy) - r) < 2

test('stops at a small gap in the line instead of filling the white around it', () => {
  const edge = balloonOutline(page((x, y) => (ring(x, y, 100, 100, 40) && !(x > 135 && Math.abs(y - 100) < 3)) || glyph(x, y)), box)!
  for (const [x, y] of edge) expect(Math.hypot(x - 100, y - 100)).toBeLessThan(50)
})

test('a tinted ground as light as paper is not paper', () => {
  const img = page(glyph)
  for (let p = 0; p < 200 * 200; p++) if (img.data[p * 4] && Math.hypot((p % 200) - 100, Math.floor(p / 200) - 100) > 40) img.data.set([252, 232, 208], p * 4)
  for (const [x, y] of balloonOutline(img, box)!) expect(Math.hypot(x - 100, y - 100)).toBeLessThan(45)
})

test('balloons drawn together share one outline; a separate balloon stays out', () => {
  // two overlapping circles with the line between them left out, and a third circle apart
  const ink = (x: number, y: number) =>
    (ring(x, y, 65, 100, 35) && Math.hypot(x - 110, y - 100) > 35) || (ring(x, y, 110, 100, 35) && Math.hypot(x - 65, y - 100) > 35) || ring(x, y, 175, 100, 18)
  const left = { x: 50, y: 80, w: 20, h: 40 }, right = { x: 105, y: 80, w: 20, h: 40 }, apart = { x: 168, y: 90, w: 14, h: 20 }
  const edge = balloonOutline(page(ink), left)!
  expect([left, right, apart].map((b) => inOutline(edge, b))).toEqual([true, true, false])
})

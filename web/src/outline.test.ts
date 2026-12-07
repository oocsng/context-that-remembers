import { expect, test } from 'vitest'
import { balloonOutline } from './outline'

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

type Box = { x: number; y: number; w: number; h: number }
type Pixels = { width: number; height: number; data: Uint8ClampedArray }
export type Point = [number, number]

/** The edge of the balloon around a text box, from the page's own pixels; null when no closed light area holds it. */
export function balloonOutline(img: Pixels, box: Box): Point[] | null {
  const m = 2 * Math.max(box.w, box.h) + 8
  const left = Math.max(0, Math.floor(box.x - m)), top = Math.max(0, Math.floor(box.y - m))
  const w = Math.min(img.width, Math.ceil(box.x + box.w + m)) - left
  const h = Math.min(img.height, Math.ceil(box.y + box.h + m)) - top
  if (w < 16 || h < 16) return null
  const lum = new Uint8Array(w * h)
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = ((top + y) * img.width + left + x) * 4
      lum[y * w + x] = 0.299 * img.data[i] + 0.587 * img.data[i + 1] + 0.114 * img.data[i + 2]
    }
  const x0 = Math.max(0, Math.floor(box.x) - left), x1 = Math.min(w, Math.ceil(box.x + box.w) - left)
  const y0 = Math.max(0, Math.floor(box.y) - top), y1 = Math.min(h, Math.ceil(box.y + box.h) - top)
  const inBox: number[] = []
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) inBox.push(lum[y * w + x])
  const paper = inBox.sort((a, b) => a - b)[Math.floor(inBox.length * 0.85)] ?? 0
  if (paper < 170) return null

  /** 3x3 dilation (Math.max) or erosion (Math.min) of a 0/1 mask, one axis at a time */
  const morph = (mask: Uint8Array, pick: (...v: number[]) => number) => {
    const row = new Uint8Array(w * h), out = new Uint8Array(w * h)
    for (let p = 0; p < w * h; p++) row[p] = pick(mask[p], mask[p % w ? p - 1 : p], mask[p % w < w - 1 ? p + 1 : p])
    for (let p = 0; p < w * h; p++) out[p] = pick(row[p], row[p >= w ? p - w : p], row[p < w * (h - 1) ? p + w : p])
    return out
  }
  const near = morph(lum.map((l) => +(l < paper - 60)), Math.max) // 1 px off the ink, so hairline gaps in an outline stay shut
  const free = (p: number) => !near[p] && lum[p] >= paper - 40
  const flood = (seeds: number[], seen: Uint8Array, pass: (p: number) => boolean) => {
    const found: number[] = []
    const add = (p: number) => {
      if (!seen[p] && pass(p)) {
        seen[p] = 1
        found.push(p)
      }
    }
    seeds.forEach(add)
    for (let i = 0; i < found.length; i++) {
      const p = found[i], x = p % w
      if (x > 0) add(p - 1)
      if (x < w - 1) add(p + 1)
      if (p >= w) add(p - w)
      if (p < w * (h - 1)) add(p + w)
    }
    return found
  }

  // the paper: the largest closed light area under the text box
  const seen = new Uint8Array(w * h)
  const open = (p: number) => p % w === 0 || p % w === w - 1 || p < w || p >= w * (h - 1) // runs off the window
  let fill: number[] = []
  const inset = Math.floor(Math.min(x1 - x0, y1 - y0) / 10)
  for (let y = y0 + inset; y < y1 - inset; y++)
    for (let x = x0 + inset; x < x1 - inset; x++) {
      const part = flood([y * w + x], seen, free)
      if (part.length > fill.length && !part.some(open)) fill = part
    }
  if (fill.length < 0.15 * box.w * box.h) return null
  const paperMask = new Uint8Array(w * h)
  for (const p of fill) paperMask[p] = 1
  // the balloon: the paper and everything it encloses (the lettering)
  const border: number[] = []
  for (let x = 0; x < w; x++) border.push(x, w * (h - 1) + x)
  for (let y = 0; y < h; y++) border.push(y * w, y * w + w - 1)
  const outside = new Uint8Array(w * h)
  flood(border, outside, (p) => !paperMask[p])
  let mask = outside.map((o) => 1 - o)
  // close the notches of glyphs touching the outline, ending 2 px further out: on the drawn line
  for (let i = 0; i < 6; i++) mask = morph(mask, Math.max)
  for (let i = 0; i < 4; i++) mask = morph(mask, Math.min)

  // walk the edge clockwise (Moore neighbour tracing)
  const on = (x: number, y: number) => x >= 0 && y >= 0 && x < w && y < h && mask[y * w + x] === 1
  const step: Point[] = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]]
  const start = mask.indexOf(1)
  if (start < 0) return null
  const sx = start % w, sy = (start - sx) / w
  const edge: Point[] = []
  let x = sx, y = sy, dir = 0, first = -1
  while (edge.length < 4 * w * h) {
    let d = (dir + 6) % 8, tries = 0
    while (tries < 8 && !on(x + step[d][0], y + step[d][1])) {
      d = (d + 1) % 8
      tries++
    }
    if (tries === 8 || (x === sx && y === sy && d === first)) break
    if (first < 0) first = d
    edge.push([x, y])
    x += step[d][0]
    y += step[d][1]
    dir = d
  }
  const xs = edge.map((p) => p[0]), ys = edge.map((p) => p[1])
  const bw = Math.max(...xs) - Math.min(...xs), bh = Math.max(...ys) - Math.min(...ys)
  if (edge.length < 24 || bw * bh > 20 * box.w * box.h) return null // far bigger than its text: a panel, not a balloon

  // every third point, averaged with its neighbours: no pixel staircase
  const out: Point[] = []
  for (let k = 0; k < edge.length; k += 3) {
    let ax = 0, ay = 0
    for (let j = -3; j <= 3; j++) {
      const [px, py] = edge[(k + j + edge.length) % edge.length]
      ax += px
      ay += py
    }
    out.push([left + ax / 7 + 0.5, top + ay / 7 + 0.5])
  }
  let area = 0, around = 0
  out.forEach(([px, py], k) => {
    const [qx, qy] = out[(k + 1) % out.length]
    area += (px * qy - qx * py) / 2
    around += Math.hypot(qx - px, qy - py)
  })
  // a ragged shape is white art that leaked in, not a balloon (a circle scores 1)
  return around * around > 2.4 * 4 * Math.PI * Math.abs(area) ? null : out
}

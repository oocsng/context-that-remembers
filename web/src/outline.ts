type Box = { x: number; y: number; w: number; h: number }
type Pixels = { width: number; height: number; data: Uint8ClampedArray }
export type Point = [number, number]

const NECK = 3 // px: joins narrower than twice this are leaks, wider ones are balloons drawn together

/** The edge of the balloon around a text box, from the page's own pixels; null when no closed light area holds it. */
export function balloonOutline(img: Pixels, box: Box): Point[] | null {
  const m = 2 * Math.max(box.w, box.h) + 8
  const left = Math.max(0, Math.floor(box.x - m)), top = Math.max(0, Math.floor(box.y - m))
  const w = Math.min(img.width, Math.ceil(box.x + box.w + m)) - left
  const h = Math.min(img.height, Math.ceil(box.y + box.h + m)) - top
  if (w < 16 || h < 16) return null
  const n = w * h
  const at = (p: number) => ((top + Math.floor(p / w)) * img.width + left + (p % w)) * 4
  const lum = new Uint8Array(n)
  for (let p = 0; p < n; p++) {
    const i = at(p)
    lum[p] = 0.299 * img.data[i] + 0.587 * img.data[i + 1] + 0.114 * img.data[i + 2]
  }
  const x0 = Math.max(0, Math.floor(box.x) - left), x1 = Math.min(w, Math.ceil(box.x + box.w) - left)
  const y0 = Math.max(0, Math.floor(box.y) - top), y1 = Math.min(h, Math.ceil(box.y + box.h) - top)
  const inBox: number[] = []
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) inBox.push(y * w + x)
  inBox.sort((a, b) => lum[a] - lum[b])
  const light = inBox[Math.floor(inBox.length * 0.85)]
  if (light === undefined || lum[light] < 170) return null
  const paper = lum[light]
  const rgb = [0, 1, 2].map((c) => img.data[at(light) + c])

  /** 3x3 dilation or erosion (grow false) of a 0/1 mask, one axis at a time */
  const morph = (mask: Uint8Array, grow: boolean) => {
    const pick = grow ? (a: number, b: number, c: number) => a | b | c : (a: number, b: number, c: number) => a & b & c
    const row = new Uint8Array(w * h), out = new Uint8Array(w * h)
    for (let p = 0; p < w * h; p++) row[p] = pick(mask[p], mask[p % w ? p - 1 : p], mask[p % w < w - 1 ? p + 1 : p])
    for (let p = 0; p < w * h; p++) out[p] = pick(row[p], row[p >= w ? p - w : p], row[p < w * (h - 1) ? p + w : p])
    return out
  }
  const near = morph(lum.map((l) => +(l < paper - 60)), true) // 1 px off the ink, so hairline gaps in an outline stay shut
  // paper by colour, not just brightness: a cream or pastel ground is as light as paper
  const free = (p: number) => {
    const i = at(p)
    return !near[p] && rgb.every((c, k) => Math.abs(img.data[i + k] - c) <= 30)
  }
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

  // the paper: the light area covering most of the text box (not the largest one touching it: that is the neighbour's)
  const inText = (p: number) => p % w >= x0 && p % w < x1 && p >= y0 * w && p < y1 * w
  const mostText = (seeds: number[], pass: (p: number) => boolean) => {
    const seen = new Uint8Array(n)
    let best: number[] = [], score = 0
    for (const s of seeds) {
      const part = flood([s], seen, pass)
      const covered = part.filter(inText).length
      if (covered > score) [best, score] = [part, covered]
    }
    return best
  }
  const toMask = (pixels: number[]) => {
    const out = new Uint8Array(n)
    for (const p of pixels) out[p] = 1
    return out
  }
  const open = (p: number) => p % w === 0 || p % w === w - 1 || p < w || p >= w * (h - 1) // runs off the window
  const fill = mostText(inBox, free)
  if (fill.length < 0.15 * box.w * box.h) return null
  const drawn = toMask(fill)
  // lettering: holes no bigger than the text box (a bigger one is the balloon's own line with paper leaked all around it)
  const seen = new Uint8Array(n)
  for (let s = 0; s < n; s++) {
    if (drawn[s] || seen[s]) continue
    const hole = flood([s], seen, (p) => !drawn[p])
    let ax = w, bx = 0
    for (const p of hole) [ax, bx] = [Math.min(ax, p % w), Math.max(bx, p % w)]
    const tall = hole.reduce((m, p) => Math.max(m, p), 0) - hole.reduce((m, p) => Math.min(m, p), n)
    if (bx - ax <= box.w + 4 && tall / w <= box.h + 4 && !hole.some(open)) for (const p of hole) drawn[p] = 1
  }
  // cut off what only joins through a neck (a gap in the drawn line): shrink, keep the text's piece, grow back
  let core = drawn
  for (let i = 0; i < NECK; i++) core = morph(core, false)
  let piece = toMask(mostText(inBox, (p) => core[p] === 1))
  for (let i = 0; i < NECK; i++) piece = morph(piece, true).map((v, p) => v & drawn[p])
  if (piece.some((v, p) => v === 1 && open(p))) return null
  // the balloon: that piece and everything it encloses
  const border: number[] = []
  for (let x = 0; x < w; x++) border.push(x, w * (h - 1) + x)
  for (let y = 0; y < h; y++) border.push(y * w, y * w + w - 1)
  const outside = new Uint8Array(n)
  flood(border, outside, (p) => !piece[p])
  let mask = outside.map((o) => 1 - o)
  // close the notches of glyphs touching the outline, ending 2 px further out: on the drawn line
  for (let i = 0; i < 6; i++) mask = morph(mask, true)
  for (let i = 0; i < 4; i++) mask = morph(mask, false)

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
  // white art that leaked in is ragged and deeply notched; long or spiky balloons are only one of the two (a circle scores 1)
  const ragged = (around * around) / (4 * Math.PI * Math.abs(area))
  return ragged > 2.4 || (ragged > 1.8 && Math.abs(area) < 0.9 * hullArea(out)) ? null : out
}

/** Area of the convex hull (monotone chain). */
function hullArea(points: Point[]) {
  const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1])
  const half = (list: Point[]) => {
    const h: Point[] = []
    for (const p of list) {
      while (h.length > 1) {
        const [ax, ay] = h[h.length - 2], [bx, by] = h[h.length - 1]
        if ((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) > 0) break
        h.pop()
      }
      h.push(p)
    }
    return h.slice(0, -1)
  }
  const hull = [...half(sorted), ...half(sorted.reverse())]
  return Math.abs(hull.reduce((sum, [x, y], k) => {
    const [qx, qy] = hull[(k + 1) % hull.length]
    return sum + (x * qy - qx * y) / 2
  }, 0))
}

/** Whether most of a text box lies inside this outline, so its line is in the same balloon. */
export function inOutline(edge: Point[], box: Box): boolean {
  let inside = 0
  for (const fx of [0.25, 0.5, 0.75])
    for (const fy of [0.25, 0.5, 0.75]) {
      const x = box.x + box.w * fx, y = box.y + box.h * fy
      let odd = false
      edge.forEach(([ax, ay], k) => {
        const [bx, by] = edge[(k + 1) % edge.length]
        if (ay > y !== by > y && x < ax + ((y - ay) * (bx - ax)) / (by - ay)) odd = !odd
      })
      if (odd) inside++
    }
  return inside >= 5
}

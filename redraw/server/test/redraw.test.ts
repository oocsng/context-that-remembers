import { describe, expect, it } from "vitest";
import { darkGroundBoxes, snapToPaper } from "../src/redraw";

/** A 60x60 page of one grey level, with an empty 40x40 glyph job cropped around a 20x20 text box. */
function page(ground: number) {
  const w = 60, h = 60;
  const data = new Uint8ClampedArray(w * h * 4).fill(255);
  for (let p = 0; p < w * h; p++) data.fill(ground, p * 4, p * 4 + 3);
  const full = { width: w, height: h, data };
  const job = { crop: { x: 10, y: 10, w: 40, h: 40 }, hole: new Uint8Array(40 * 40), coverage: 0, rect: false, bold: false };
  return { full, job, box: { x: 20, y: 20, w: 20, h: 20 } };
}
const holes = (hole: Uint8Array) => hole.reduce((a, v) => a + v, 0);

describe("darkGroundBoxes", () => {
  it("makes the whole text box the hole on a plain black ground", () => {
    const { full, job, box } = page(5);
    const out = darkGroundBoxes(full, job, [box], 2);
    expect(holes(out.hole)).toBe(24 * 24);
    expect(out.hole[(box.y - job.crop.y) * 40 + (box.x - job.crop.x)]).toBe(1);
  });

  it("leaves white paper and textured art alone", () => {
    const white = page(250);
    expect(darkGroundBoxes(white.full, white.job, [white.box]).hole).toBe(white.job.hole);
    const art = page(5);
    for (let p = 0; p < 60 * 60; p += 2) art.full.data.fill(200, p * 4, p * 4 + 3); // hatching
    expect(darkGroundBoxes(art.full, art.job, [art.box]).hole).toBe(art.job.hole);
  });
});

describe("snapToPaper", () => {
  it("snaps a grey smudge in a hole on a black ground to the ground", () => {
    const { full, job } = page(5);
    job.hole.fill(1, 15 * 40 + 15, 15 * 40 + 20);
    const n = 40 * 40;
    const result = new Uint8Array(3 * n).fill(40);
    expect(snapToPaper(full, result, job)).toBe(5);
    expect(result[15 * 40 + 15]).toBe(5);
  });
});

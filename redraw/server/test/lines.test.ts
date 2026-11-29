import { describe, expect, it } from "vitest";
import { textRows } from "../src/lines";

/** White paper with black glyph blocks laid out on a grid. */
function grid(cols: number, rows: number, gapX: number, gapY: number) {
  const size = 10;
  const w = cols * (size + gapX), h = rows * (size + gapY);
  const data = new Uint8ClampedArray(w * h * 4).fill(255);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++)
      if (x % (size + gapX) < size && y % (size + gapY) < size) data.fill(0, (y * w + x) * 4, (y * w + x) * 4 + 3);
  return [data, w, h] as const;
}

describe("textRows", () => {
  it("splits a tall horizontal block into its lines", () => {
    const rows = textRows(...grid(8, 7, 1, 12));
    expect(rows).toHaveLength(7);
    expect(rows![1]).toEqual([22, 32]);
  });

  it("works for light text on black", () => {
    const [data, w, h] = grid(8, 7, 1, 12);
    for (let i = 0; i < data.length; i += 4) data.fill(255 - data[i], i, i + 3);
    expect(textRows(data, w, h)).toHaveLength(7);
  });

  it("leaves vertical text alone", () => {
    expect(textRows(...grid(8, 7, 12, 1))).toBeUndefined(); // columns apart, glyphs close within a column
    expect(textRows(...grid(1, 9, 1, 12))).toBeUndefined(); // one column
  });

  it("leaves a short block alone", () => {
    expect(textRows(...grid(8, 3, 1, 12))).toBeUndefined();
  });
});

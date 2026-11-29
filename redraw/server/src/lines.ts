import type { TextRegion } from "@lt/core";
import type { DecodedPage } from "./image";
import { readBox } from "./ocr";

/** Runs [start, end) of positions that carry ink. */
function runs(n: number, has: (k: number) => boolean): Array<[number, number]> {
  const out: Array<[number, number]> = [];
  let start = -1;
  for (let k = 0; k <= n; k++) {
    const ink = k < n && has(k);
    if (ink && start < 0) start = k;
    if (!ink && start >= 0) {
      out.push([start, k]);
      start = -1;
    }
  }
  return out;
}

const median = (v: number[]) => [...v].sort((a, b) => a - b)[v.length >> 1] ?? 0;
const size = ([a, b]: [number, number]) => b - a;
/** Median gap between runs, relative to the median run. */
const spacing = (r: Array<[number, number]>) => median(r.slice(1).map((q, i) => q[0] - r[i][1])) / median(r.map(size));

/** The ink lines of a block of horizontal text with at least six of them; undefined for anything else. */
export function textRows(rgba: Uint8ClampedArray, w: number, h: number): Array<[number, number]> | undefined {
  const dark = new Uint8Array(w * h);
  let count = 0;
  for (let i = 0; i < w * h; i++) count += dark[i] = 0.299 * rgba[4 * i] + 0.587 * rgba[4 * i + 1] + 0.114 * rgba[4 * i + 2] < 128 ? 1 : 0;
  const ink = count > (w * h) / 2 ? 0 : 1; // light text on black
  const rows = runs(h, (y) => {
    for (let x = 0; x < w; x++) if (dark[y * w + x] === ink) return true;
    return false;
  });
  const cols = runs(w, (x) => {
    for (let y = 0; y < h; y++) if (dark[y * w + x] === ink) return true;
    return false;
  });
  // vertical text: columns stand further apart than the glyphs down a column; a single column is narrow
  if (rows.length < 6 || w < 4 * median(rows.map(size)) || spacing(cols) >= spacing(rows)) return undefined;
  const tallest = Math.max(...rows.map(size));
  return rows.filter((r) => size(r) >= 0.55 * tallest); // drops furigana
}

/**
 * A tall block of horizontal text (a prologue, a letter) squeezed into the model's one square crop reads
 * as a short invented sentence. Where that happens, read it line by line instead.
 */
export async function rereadBlocks(page: DecodedPage, regions: TextRegion[], ja: Record<string, string>): Promise<void> {
  for (const r of regions) {
    if (r.kind !== "free") continue;
    const x = Math.max(0, Math.round(r.box.x)), y = Math.max(0, Math.round(r.box.y));
    const w = Math.min(page.w - x, Math.round(r.box.w)), h = Math.min(page.h - y, Math.round(r.box.h));
    if (w < 1 || h < 1) continue;
    const rows = textRows(page.canvas.getContext("2d").getImageData(x, y, w, h).data, w, h);
    if (!rows || ja[r.id].length >= 3 * rows.length) continue;
    let lines = "";
    for (const [top, bottom] of rows) lines += await readBox(page, { x, y: y + top, w, h: bottom - top });
    if (lines.length > 2 * ja[r.id].length) ja[r.id] = lines;
  }
}

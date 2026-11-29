import { describe, expect, it } from "vitest";
import {
  buildRegions,
  layoutText,
  xyCutOrder,
  type Detection,
} from "../src";

describe("reading order", () => {
  it("reads rows top to bottom and right to left inside a row", () => {
    const boxes = [
      { x: 0, y: 0, w: 10, h: 10 }, // top-left
      { x: 50, y: 0, w: 10, h: 10 }, // top-right
      { x: 50, y: 50, w: 10, h: 10 }, // bottom-right
    ];
    expect(xyCutOrder(boxes)).toEqual([1, 0, 2]);
  });
});

describe("buildRegions", () => {
  it("merges duplicate text boxes and attaches the containing bubble", () => {
    const dets: Detection[] = [
      { cls: "bubble", box: { x: 100, y: 100, w: 100, h: 160 }, score: 0.9 },
      { cls: "text_bubble", box: { x: 130, y: 120, w: 40, h: 120 }, score: 0.8 },
      { cls: "text_free", box: { x: 132, y: 122, w: 38, h: 115 }, score: 0.5 },
      { cls: "text_free", box: { x: 400, y: 50, w: 30, h: 90 }, score: 0.7 },
    ];
    const regions = buildRegions(dets);
    expect(regions).toHaveLength(2);
    const inBubble = regions.find((r) => r.bubble);
    expect(inBubble?.kind).toBe("bubble");
    expect(regions.map((r) => r.id)).toEqual(["r1", "r2"]);
    // the free text at x=400 is further right, so it is read first
    expect(regions[0].box.x).toBe(400);
  });

  const opts = { minScore: 0.3, minScoreInBubble: 0.1, lonelyBubble: 0.5 };

  it("keeps faint text that a confident bubble vouches for, not faint text on its own", () => {
    const dets: Detection[] = [
      { cls: "bubble", box: { x: 86, y: 852, w: 72, h: 89 }, score: 0.56 },
      { cls: "text_bubble", box: { x: 94, y: 862, w: 43, h: 62 }, score: 0.15 },
      { cls: "text_free", box: { x: 400, y: 50, w: 30, h: 90 }, score: 0.15 },
    ];
    const regions = buildRegions(dets, opts);
    expect(regions).toHaveLength(1);
    expect(regions[0]).toMatchObject({ kind: "bubble", box: { x: 94, y: 862 } });
  });

  it("drops a text box that repeats the whole balloon when a tighter one exists", () => {
    const bubble = { x: 340, y: 24, w: 114, h: 208 };
    const regions = buildRegions(
      [
        { cls: "bubble", box: bubble, score: 0.9 },
        { cls: "text_bubble", box: { ...bubble }, score: 0.4 },
        { cls: "text_bubble", box: { x: 350, y: 49, w: 70, h: 166 }, score: 0.9 },
      ],
      opts,
    );
    expect(regions).toHaveLength(1);
    expect(regions[0].members).toEqual([{ x: 350, y: 49, w: 70, h: 166 }]);
    expect(regions[0].box).toEqual({ x: 350, y: 49, w: 70, h: 166 });
  });

  it("turns a confident bubble with no text box into a region for the reader to check", () => {
    const regions = buildRegions([{ cls: "bubble", box: { x: 0, y: 0, w: 100, h: 100 }, score: 0.8 }], opts);
    expect(regions).toHaveLength(1);
    expect(regions[0].kind).toBe("bubble");
    expect(regions[0].box.x).toBeCloseTo(18);
    expect(buildRegions([{ cls: "bubble", box: { x: 0, y: 0, w: 100, h: 100 }, score: 0.4 }], opts)).toHaveLength(0);
  });
});

describe("layoutText", () => {
  const measure = (t: string, size: number) => t.length * size * 0.5;
  it("breaks a long hyphenated name after its hyphen instead of shrinking it to the minimum", () => {
    // AppareKappore-009 r3: one word, a name with a stretched honorific, in a tall narrow balloon.
    const area = { x: 0, y: 0, w: 60, h: 160, shape: "rect" as const };
    const l = layoutText("Moriguo-kuuun!", area, measure, { maxSize: 24, minSize: 8 });
    expect(l.overflow).toBe(false);
    expect(l.lines.map((x) => x.text)).toEqual(["Moriguo-", "kuuun!"]);
    expect(l.fontSize).toBeGreaterThanOrEqual(12);
    // A word that fits stays whole.
    expect(layoutText("Nana-chan", { x: 0, y: 0, w: 200, h: 60, shape: "rect" }, measure, { maxSize: 24 }).lines).toHaveLength(1);
  });

  it("fits text inside an ellipse and centers the lines", () => {
    const area = { x: 0, y: 0, w: 120, h: 120, shape: "ellipse" as const };
    const l = layoutText("Hôm nay cũng được một mẻ lớn đấy!", area, measure, { maxSize: 30 });
    expect(l.overflow).toBe(false);
    for (const line of l.lines) expect(measure(line.text, l.fontSize)).toBeLessThanOrEqual(120);
    const top = l.lines[0].top;
    const bottom = l.lines.at(-1)!.top + l.lineHeight;
    expect(Math.abs(top - (120 - bottom))).toBeLessThan(1);
  });

  it("reports overflow honestly instead of cutting text", () => {
    const area = { x: 0, y: 0, w: 30, h: 12, shape: "rect" as const };
    const l = layoutText("một câu rất dài không thể nào vừa", area, measure, { minSize: 9 });
    expect(l.overflow).toBe(true);
    expect(l.lines.join(" ")).not.toBe("");
    expect(l.lines.map((x) => x.text).join(" ")).toBe("một câu rất dài không thể nào vừa");
  });
});

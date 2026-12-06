import { createCanvas } from "@napi-rs/canvas";
import { describe, expect, it } from "vitest";
import { app, clipBox } from "../src/app";
import { env } from "../src/env";

const post = (path: string, body: unknown) => app.request(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
const png = createCanvas(32, 32).toBuffer("image/png").toString("base64");

describe("sidecar routes", () => {
  it("health reports which model files exist", async () => {
    const res = await app.request("/health");
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ ok: true, models: { detector: expect.any(Boolean), ocr: expect.any(Boolean), inpaint: expect.any(Boolean) } });
  });

  it("detect without image is 400", async () => {
    expect((await post("/detect", {})).status).toBe(400);
  });

  it("ocr on an undecodable image is 400", async () => {
    const res = await post("/ocr", { image: "AAAA" });
    expect(res.status).toBe(400);
    expect(await res.json()).toHaveProperty("error");
  });

  it("mark returns the numbered page", async () => {
    const res = await post("/mark", { image: png, regions: [] });
    expect(res.status).toBe(200);
    expect(((await res.json()) as { dataUrl: string }).dataUrl).toMatch(/^data:image\/jpeg;base64,/);
  });

  it("inpaint with a region that has no text boxes is 400, not 500", async () => {
    const res = await post("/inpaint", { image: png, regions: [{ id: "a", box: { x: 0, y: 0, w: 8, h: 8 }, members: [] }], ids: ["a"] });
    expect(res.status).toBe(400);
  });

  it("a missing model file is 503 naming it", async () => {
    const saved = env.detectorModel;
    env.detectorModel = "no-such-detector.onnx";
    try {
      const res = await post("/detect", { image: png });
      expect(res.status).toBe(503);
      expect(((await res.json()) as { error: string }).error).toMatch(/^model missing: .*no-such-detector\.onnx$/);
    } finally {
      env.detectorModel = saved;
    }
  });

  it("read checks the drawn box before any model runs", async () => {
    expect((await post("/read", { image: png })).status).toBe(400);
    expect((await post("/read", { image: png, box: { x: 0, y: 0, w: "8", h: 8 } })).status).toBe(400);
    expect((await post("/read", { image: png, box: { x: 40, y: 40, w: 8, h: 8 } })).status).toBe(400); // off the page
  });

  it("clipBox keeps the part of a box that is on the page", () => {
    expect(clipBox({ x: -5, y: 10, w: 20, h: 30 }, 32, 32)).toEqual({ x: 0, y: 10, w: 15, h: 22 });
    expect(() => clipBox({ x: 0, y: 0, w: 3, h: 30 }, 32, 32)).toThrow();
    expect(() => clipBox({ x: 0, y: 0, w: Infinity, h: 30 }, 32, 32)).toThrow();
  });
});

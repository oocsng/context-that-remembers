import { existsSync } from "node:fs";
import { Hono, type Context } from "hono";
import { bodyLimit } from "hono/body-limit";
import { HTTPException } from "hono/http-exception";
import type { Box, TextRegion } from "@lt/core";
import { detect, detectInCrop } from "./detector";
import { env } from "./env";
import { decodeImage, markedPageDataUrl } from "./image";
import { inpaintRegions, MIGAN_FILE, type Rejected } from "./inpaint";
import { rereadBlocks } from "./lines";
import { FILES, readBox, readRegions } from "./ocr";

const bad = (message: string) => new HTTPException(400, { message });

/** The JSON body and its decoded page; checked before any model is touched. */
async function read(c: Context) {
  const body = await c.req.json().catch(() => undefined);
  if (typeof body?.image !== "string") throw bad("missing image");
  const page = await decodeImage(Buffer.from(body.image, "base64")).catch(() => {
    throw bad("image not decodable");
  });
  return { body, page };
}

function array<T>(value: unknown, name: string): T[] {
  if (!Array.isArray(value)) throw bad(`${name} must be an array`);
  return value;
}

/** Regions the erase can work on: a region with no text boxes has nothing to find (and would be a 500). */
function regionsWithBoxes(value: unknown): TextRegion[] {
  const regions = array<TextRegion>(value, "regions");
  if (regions.some((r) => !Array.isArray(r?.members) || !r.members.length)) throw bad("every region needs a non-empty members array");
  return regions;
}

export const app = new Hono();

app.use(bodyLimit({ maxSize: 30 * 1024 * 1024, onError: (c) => c.json({ error: "body too large" }, 413) }));

app.onError((err, c) => {
  if (err instanceof HTTPException) return c.json({ error: err.message }, err.status);
  const { code, path } = err as NodeJS.ErrnoException;
  if (code === "ENOENT") return c.json({ error: `model missing: ${path}` }, 503);
  console.error(err);
  return c.json({ error: err.message }, 500);
});

app.get("/health", (c) =>
  c.json({
    ok: true,
    models: {
      detector: existsSync(env.detectorModel),
      ocr: Object.values(FILES).every((f) => existsSync(f.file)),
      inpaint: existsSync(MIGAN_FILE),
    },
  }),
);

app.post("/detect", async (c) => {
  const { page } = await read(c);
  const { detections, regions } = await detect(page);
  return c.json({ width: page.w, height: page.h, detections, regions });
});

app.post("/ocr", async (c) => {
  const { page } = await read(c);
  const { regions } = await detect(page);
  const ja = await readRegions(page, regions);
  await rereadBlocks(page, regions, ja);
  return c.json({ width: page.w, height: page.h, regions: [...regions].sort((a, b) => a.order - b.order).map((r) => ({ ...r, ja: ja[r.id] })) });
});

/** A finite {x, y, w, h} clipped to the page; 400 when it is not one or is smaller than a glyph. */
export function clipBox(value: unknown, w: number, h: number): Box {
  const b = value as Partial<Box> | undefined;
  if (![b?.x, b?.y, b?.w, b?.h].every((v) => typeof v === "number" && Number.isFinite(v))) throw bad("box must be {x, y, w, h}");
  const x = Math.max(0, b!.x!), y = Math.max(0, b!.y!);
  const out = { x, y, w: Math.min(w, b!.x! + b!.w!) - x, h: Math.min(h, b!.y! + b!.h!) - y };
  if (out.w < 4 || out.h < 4) throw bad("box is outside the page or smaller than 4 px");
  return out;
}

const union = (boxes: Box[]): Box => {
  const x = Math.min(...boxes.map((b) => b.x)), y = Math.min(...boxes.map((b) => b.y));
  return { x, y, w: Math.max(...boxes.map((b) => b.x + b.w)) - x, h: Math.max(...boxes.map((b) => b.y + b.h)) - y };
};
const overlap = (a: Box, b: Box) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

/**
 * Text the page pass missed, in a box the reader drew. The detector runs again on the zoomed box (as the eraser
 * does) for tight text boxes, the OCR reads them, and the smallest balloon covering 80% of them is attached, as
 * the web app does for annotated bubbles. Nothing is stored: the reader checks the text first.
 */
app.post("/read", async (c) => {
  const { body, page } = await read(c);
  const drawn = clipBox(body.box, page.w, page.h);
  const members = (await detectInCrop(page, drawn, 0.2)).map((d) => d.box);
  const box = members.length ? union(members) : drawn;
  const ja = await readBox(page, box);
  const balloons = (await detect(page, 0.3, false, false)).detections.filter((d) => d.cls === "bubble").map((d) => d.box);
  const bubble = balloons.filter((a) => overlap(a, box) >= 0.8 * box.w * box.h).sort((a, b) => a.w * a.h - b.w * b.h)[0];
  return c.json({ ja, box, members: members.length ? members : [drawn], bubble: bubble ?? null });
});

app.post("/mark", async (c) => {
  const { body, page } = await read(c);
  return c.json({ dataUrl: await markedPageDataUrl(page, array<TextRegion>(body.regions, "regions")) });
});

app.post("/inpaint", async (c) => {
  const { body, page } = await read(c);
  const regions = regionsWithBoxes(body.regions);
  const ids = array<string>(body.ids, "ids");
  const rejected: Rejected[] = [];
  const patches = await inpaintRegions(page, regions.filter((r) => ids.includes(r.id)), {}, rejected, regions);
  return c.json({ patches, rejected });
});

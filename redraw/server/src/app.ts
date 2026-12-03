import { existsSync } from "node:fs";
import { Hono, type Context } from "hono";
import { bodyLimit } from "hono/body-limit";
import { HTTPException } from "hono/http-exception";
import type { TextRegion } from "@lt/core";
import { detect } from "./detector";
import { env } from "./env";
import { decodeImage, markedPageDataUrl } from "./image";
import { inpaintRegions, MIGAN_FILE, type Rejected } from "./inpaint";
import { rereadBlocks } from "./lines";
import { FILES, readRegions } from "./ocr";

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

import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

/** The redraw/ folder (holds models/). No .env file is read. */
export const ROOT = resolve(process.env.LT_ROOT ?? resolve(dirname(fileURLToPath(import.meta.url)), "../.."));

export const env = {
  detectorModel: process.env.DETECTOR_MODEL || join(ROOT, "models", "detector", "detector-v4-s_int8.onnx"),
  port: Number(process.env.PORT || "8788"),
};

/**
 * Download the models the sidecar loads, each at a pinned revision and checked against its SHA-256
 * before it is kept. Nothing else downloads them.
 *
 *   npm run models
 */
import { createHash } from "node:crypto";
import { mkdir, readFile, rename, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { ROOT } from "./env";

const BABERU_REV = "b9868433dbda3ed9ba1357d008599ff4ada873d5";
const SETS: { repo: string; rev: string; dir: string; files: Record<string, string> }[] = [
  {
    repo: "genshiai-daichi/baberu-ocr",
    rev: BABERU_REV,
    dir: join("ocr", "baberu", BABERU_REV),
    files: {
      "onnx/vision_int4.onnx": "1967ecef502e4c1e1e7c512ea0a2e06396b39ded87a8a9cc77bd7db2e981a361",
      "onnx/decoder_prefill_int8.onnx": "187a59cb61d3870f1f97c9eb027eb34ff19d023fba801cda113a13870be0b724",
      "onnx/decoder_step_int8.onnx": "46640b0b3db77f0f0eef660bbe5dc9126a5e0fb49eb2786b2edba7b0371d9769",
      "tokenizer/vocab.json": "681de4eb83154a397af49e2ddae4705041b12a22e16fe00860b829e889e5f47c",
      LICENSE: "186332043e82fcfdbeb0b8e0e8d77b63d97ffa3dd9d91ccf7cef1377d8ab345b",
    },
  },
  {
    repo: "ogkalu/comic-text-and-bubble-detector",
    rev: "16e8a622f91fabc6b5b65c96d32d1183f8843546",
    dir: "detector",
    files: { "detector-v4-s_int8.onnx": "5fe9e4f576e49d4e7e8b0e029d6d3cdc252abd4694113e1cae120e62c931ea79" },
  },
  {
    repo: "andraniksargsyan/migan",
    rev: "406830d0fa60666da0071c342ad2fbc8f30c5c64",
    dir: "inpaint",
    files: { "migan_pipeline_v2.onnx": "6f1f3530a1a2324b19752018ce756088b07973cda8d7d890034ace5c8a48c40b" },
  },
];
const sha = (b: Uint8Array) => createHash("sha256").update(b).digest("hex");

for (const { repo, rev, dir, files } of SETS) {
  for (const [file, want] of Object.entries(files)) {
    const path = join(ROOT, "models", dir, file);
    const have = await readFile(path).catch(() => undefined);
    if (have && sha(have) === want) {
      console.log(`ok       ${file}`);
      continue;
    }
    const res = await fetch(`https://huggingface.co/${repo}/resolve/${rev}/${file}`);
    if (!res.ok) throw new Error(`${file}: HTTP ${res.status}`);
    const bytes = new Uint8Array(await res.arrayBuffer());
    if (sha(bytes) !== want) throw new Error(`${file}: checksum mismatch, not saved`);
    await mkdir(dirname(path), { recursive: true });
    await writeFile(`${path}.part`, bytes); // a killed download never leaves a half file under the real name
    await rename(`${path}.part`, path);
    console.log(`fetched  ${file} (${(bytes.length / 1e6).toFixed(1)} MB)`);
  }
}
console.log(`Models ready in ${join(ROOT, "models")}`);

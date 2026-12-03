// Run today's Tilawa model on a recording as a memorization session, with Tilawa's own (Hafs) reference or another
// one (a Warsh reference mapped to Tilawa's inventory: tools/build_reference.py --tilawa). Prints one JSON line.
// Usage: node scripts/compare_ref.mjs MODEL_DIR WAV SURAH FROM TO [REFERENCE_JSON]
import { readFile } from "node:fs/promises";
import { createTilawa, readWav } from "@tilawa/core/node";

const [modelDir, wav, surah, from, to, refPath] = process.argv.slice(2);
const reference = refPath ? JSON.parse(await readFile(refPath, "utf8")) : undefined;
const tilawa = await createTilawa({ modelDir, recordEvidence: true, ...(reference ? { reference } : {}) });
const session = tilawa.startMemorization({ surah: Number(surah), fromAyah: Number(from), toAyah: Number(to) });
const events = [];
session.subscribe((e) => events.push(e));
const { samples, sampleRate } = await readWav(wav);
for (let i = 0; i < samples.length; i += 4800) session.pushAudio(samples.subarray(i, i + 4800), sampleRate);
await session.end();
const last = new Map();
for (const e of events) if (e.type === "checker") last.set(e.id, e);
const warnings = [...last.values()].map((e) => ({
  state: e.state, kind: e.errorClass, at: `${e.location.surah}:${e.location.ayah}:${e.location.word}`,
  expected: e.expected ?? "", observed: e.observed ?? "", conf: Number(e.confidence.toFixed(2)),
}));
console.log(JSON.stringify({
  wav: wav.split("/").pop(), reference: refPath ? refPath.split("/").pop() : "tilawa-hafs",
  range: `${surah}:${from}-${to}`, confirmed: session.mistakes().length, warnings,
}));
await tilawa.dispose();

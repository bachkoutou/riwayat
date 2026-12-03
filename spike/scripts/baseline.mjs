// Run Tilawa v2 (Hafs) on a Warsh recitation and print what it hears and what it flags.
// Usage: node scripts/baseline.mjs MODEL_DIR WAV [fromAyah toAyah [surah]]
// With fromAyah/toAyah: a memorization session on that Hafs range (surah defaults to 1); otherwise free recitation.
import { createTilawa, readWav } from "@tilawa/core/node";

const [modelDir, wav, from, to, surah = "1"] = process.argv.slice(2);
const tilawa = await createTilawa({ modelDir, recordEvidence: true });
const session = from
  ? tilawa.startMemorization({ surah: Number(surah), fromAyah: Number(from), toAyah: Number(to) })
  : tilawa.startFreeRecitation();
const events = [];
session.subscribe((e) => events.push(e));
const { samples, sampleRate } = await readWav(wav);
for (let i = 0; i < samples.length; i += 4800) session.pushAudio(samples.subarray(i, i + 4800), sampleRate);
await session.end();

const heard = session.evidence().flatMap((e) => e.phonemes.map((p) => p.symbol ?? p.phoneme ?? p.p ?? JSON.stringify(p)));
console.log("HEARD:", heard.join(""));
const words = new Map();
for (const e of events) if (e.type === "position" && e.observed[0]) {
  const w = e.observed[0].word; words.set(`${w.surah}:${w.ayah}:${w.word}`, true);
}
console.log("WORDS FOLLOWED:", [...words.keys()].join(" "));
const last = new Map();
for (const e of events) if (e.type === "checker") last.set(e.id, e);
for (const e of last.values()) {
  const l = e.location;
  console.log(`${e.state.padEnd(9)} ${e.errorClass.padEnd(15)} ${l.surah}:${l.ayah}:${l.word}  expected=${e.expected ?? ""} observed=${e.observed ?? ""} conf=${e.confidence.toFixed(2)}`);
}
console.log("MISTAKES (confirmed):", session.mistakes().length);
await tilawa.dispose();

// Cuts a long Warsh recitation (a juz') into ayahs, then checks each cut ayah with the engine
// (docs/plans/2026-12-05-cut-per-ayah.md). Local only.
// Usage: node scripts/cut_juz.mjs MODEL_DIR WAV REFERENCE_JSON MUSHAF_JSON JUZ OUT_DIR   (JUZ "s12": one surah)
// (MUSHAF_JSON: out/tilawati-warsh/mushaf.json, whose `juz` gives each juz's first ayah in the reference's order.)
// Writes OUT_DIR/SSSAAA.wav (16 kHz mono) and OUT_DIR/manifest.tsv.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { createTilawa, readWav } from "@tilawa/core/node";
import { boundaries, cleanLocks, pauses, trimEdges } from "./cut-lib.mjs";
import { checkAyah, checkColumns, run as runAt } from "./check-clip.mjs";

const [modelDir, wav, refPath, mushafPath, juz, outDir] = process.argv.slice(2);
const reference = JSON.parse(await readFile(refPath, "utf8"));
const key = (s, a) => `${s}:${a}`;
const index = new Map(reference.ayahs.map((x, i) => [key(x.s, x.a), i]));
const words = new Map(reference.ayahs.map((x) => [key(x.s, x.a), x.w.length]));
const tilawa = await createTilawa({ modelDir, reference });
const { samples, sampleRate } = await readWav(wav);
const log = (...a) => console.error(new Date().toISOString().slice(11, 19), ...a);

const run = (session, audio) => runAt(session, audio, sampleRate);

// 1. Follow the whole recording.
log("following", wav, `${(samples.length / sampleRate / 60).toFixed(1)} min`);
const locks = [];
for (const e of await run(tilawa.startFreeRecitation(), samples)) {
  if (e.type !== "position" || e.state !== "locked" || !e.observed[0]) continue;
  const w = e.observed[0].word, prev = locks.at(-1);
  if (prev && prev.s === w.surah && prev.a === w.ayah && prev.w === w.word) continue;
  locks.push({ t: e.timeMs / 1000, s: w.surah, a: w.ayah, w: w.word });
}
const kept = cleanLocks(locks, (s, a) => index.get(key(s, a)));
log(`locks: ${locks.length}, kept in order: ${kept.length}`);

// 2. The juz's ayahs, and when each was seen. The recording's juz' may end a few ayahs off the mushaf's (his juz' 12
// begins at 11:1, the mushaf's at 11:6): EDGE neighbours either side are kept when heard.
// A recording of one surah (JUZ given as "s12"): exactly that surah's ayahs, no neighbours.
const surah = /^s(\d+)$/.exec(juz)?.[1];
const EDGE = surah ? 0 : 10;
const starts = JSON.parse(await readFile(mushafPath, "utf8")).juz;
const first = (n) => { const i = reference.ayahs.findIndex((x) => x.s === n); return i < 0 ? reference.ayahs.length : i; };
const from = surah ? first(+surah) : starts[juz - 1];
const to = surah ? first(+surah + 1) : starts[juz] ?? reference.ayahs.length, lo = Math.max(0, from - EDGE);
const wide = reference.ayahs.slice(lo, to + EDGE).map((x) => key(x.s, x.a));
const inJuz = new Set(wide);
const seen = new Map();
for (const l of kept) {
  const k = key(l.s, l.a), s = seen.get(k);
  if (!inJuz.has(k)) continue;
  if (s) s.last = l.t; else seen.set(k, { first: l.t, last: l.t });
}

// 3. The cuts.
const ps = pauses(samples, sampleRate);
const ayahs = trimEdges(wide, seen, from - lo, to - lo);
const cuts = boundaries(ayahs, seen, ps, { start: 0, end: samples.length / sampleRate });
log(`ayahs ${ayahs[0]} to ${ayahs.at(-1)}: ${ayahs.length}, seen ${seen.size}, pauses ${ps.length}`);

// 4. Write each ayah, and check it alone.
await mkdir(outDir, { recursive: true });
const rows = [["ayah", "start", "end", "seconds", "status", "reason", "first", "gap", "tail", "heard"].join("\t")];
let ok = 0;
for (const [n, c] of cuts.entries()) {
  const [s, a] = c.ayah.split(":").map(Number);
  const cutAt = async (start) => {
    const from = Math.max(0, Math.round((start - 0.1) * sampleRate)), to = Math.min(samples.length, Math.round((c.end + 0.15) * sampleRate));
    const clip = samples.subarray(from, to);
    const why = [];
    if (c.inferred) why.push("not followed: cut from the pauses");
    // Words of another ayah heard well inside the clip: it spills over.
    const others = [...new Set(kept.filter((l) => l.t > start + 1.0 && l.t < c.end && key(l.s, l.a) !== c.ayah).map((l) => key(l.s, l.a)))];
    if (others.length) why.push(`words of ${others.join(" ")} inside`);
    return { clip, from, to, r: await checkAyah(tilawa, clip, sampleRate, s, a, words.get(c.ayah), why) };
  };
  let cut = await cutAt(c.start);
  // A surah's recording opens with the isti'adha and the basmala: its first ayah starts where its first word is heard.
  const late = Number(cut.r.trace?.first);
  if (surah && n === 0 && late > 2) {
    const again = await cutAt(c.start + late - 0.6);
    if (again.r.status !== "check") [cut, c.start] = [again, c.start + late - 0.6];
  }
  const { clip, from, to, r } = cut;
  const file = `${String(s).padStart(3, "0")}${String(a).padStart(3, "0")}.wav`;
  await writeFile(path.join(outDir, file), wavBytes(clip, sampleRate));
  const status = r.status;
  if (status === "ok") ok++;
  rows.push([c.ayah, c.start.toFixed(2), c.end.toFixed(2), ((to - from) / sampleRate).toFixed(2), ...checkColumns(r)].join("\t"));
}
await writeFile(path.join(outDir, "manifest.tsv"), rows.join("\n") + "\n");
log(`done: ${ok} ok of ${cuts.length}; ${outDir}/manifest.tsv`);
await tilawa.dispose();

/** 16-bit PCM mono WAV. */
function wavBytes(x, rate) {
  const b = Buffer.alloc(44 + x.length * 2);
  b.write("RIFF", 0); b.writeUInt32LE(36 + x.length * 2, 4); b.write("WAVE", 8); b.write("fmt ", 12);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(rate, 24);
  b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write("data", 36); b.writeUInt32LE(x.length * 2, 40);
  for (let i = 0; i < x.length; i++) b.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(x[i] * 32767))), 44 + i * 2);
  return b;
}

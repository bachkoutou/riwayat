// Cuts a long Warsh recitation (a juz') into ayahs, then checks each cut ayah with the engine
// (docs/plans/2026-12-05-cut-per-ayah.md). Local only.
// Usage: node scripts/cut_juz.mjs MODEL_DIR WAV REFERENCE_JSON MUSHAF_JSON JUZ OUT_DIR
// (MUSHAF_JSON: out/tilawati-warsh/mushaf.json, whose `juz` gives each juz's first ayah in the reference's order.)
// Writes OUT_DIR/SSSAAA.wav (16 kHz mono) and OUT_DIR/manifest.tsv.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { createTilawa, readWav } from "@tilawa/core/node";
import { boundaries, cleanLocks, pauses, readTrace, trimEdges } from "./cut-lib.mjs";

const [modelDir, wav, refPath, mushafPath, juz, outDir] = process.argv.slice(2);
const reference = JSON.parse(await readFile(refPath, "utf8"));
const key = (s, a) => `${s}:${a}`;
const index = new Map(reference.ayahs.map((x, i) => [key(x.s, x.a), i]));
const words = new Map(reference.ayahs.map((x) => [key(x.s, x.a), x.w.length]));
const tilawa = await createTilawa({ modelDir, reference });
const { samples, sampleRate } = await readWav(wav);
const log = (...a) => console.error(new Date().toISOString().slice(11, 19), ...a);

/** Runs audio through a session; returns its events. */
async function run(session, audio) {
  const events = [];
  session.subscribe((e) => events.push(e));
  for (let i = 0; i < audio.length; i += 4800) await session.pushAudio(audio.subarray(i, i + 4800), sampleRate);
  await session.end();
  return events;
}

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
const EDGE = 10;
const starts = JSON.parse(await readFile(mushafPath, "utf8")).juz;
const from = starts[juz - 1], to = starts[juz] ?? reference.ayahs.length, lo = Math.max(0, from - EDGE);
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
for (const c of cuts) {
  const [s, a] = c.ayah.split(":").map(Number);
  const from = Math.max(0, Math.round((c.start - 0.1) * sampleRate)), to = Math.min(samples.length, Math.round((c.end + 0.15) * sampleRate));
  const clip = samples.subarray(from, to);
  const file = `${String(s).padStart(3, "0")}${String(a).padStart(3, "0")}.wav`;
  await writeFile(path.join(outDir, file), wavBytes(clip, sampleRate));
  const why = [];
  let trace = null;
  if (c.inferred) why.push("not followed: cut from the pauses");
  // Words of another ayah heard well inside the clip: it spills over.
  const others = [...new Set(kept.filter((l) => l.t > c.start + 1.0 && l.t < c.end && key(l.s, l.a) !== c.ayah).map((l) => key(l.s, l.a)))];
  if (others.length) why.push(`words of ${others.join(" ")} inside`);
  if (clip.length < 0.5 * sampleRate) why.push("too short");
  else {
    const session = tilawa.startMemorization({ surah: s, fromAyah: a, toAyah: a });
    const events = await run(session, clip);
    // Locked, or undecided between look-alikes (2:46 begins as 2:39) with this ayah among them.
    const here = (o) => o.word.surah === s && o.word.ayah === a;
    const locked = events.filter((e) => e.type === "position" && (e.state === "locked" || e.state === "ambiguous") && e.observed.some(here));
    const lastWord = Math.max(0, ...locked.flatMap((e) => e.observed.filter(here).map((o) => o.word.word)));
    // The word it is on, each time it changes.
    const points = [];
    for (const e of locked) {
      const w = Math.max(...e.observed.filter(here).map((o) => o.word.word));
      if (w !== points.at(-1)?.w) points.push({ t: e.timeMs / 1000, w });
    }
    if (points.length) trace = readTrace(points, words.get(c.ayah), clip.length / sampleRate);
    if (!locked.length) why.push("the engine did not find it");
    else if (lastWord < words.get(c.ayah)) why.push(`stops at word ${lastWord} of ${words.get(c.ayah)}`);
    if (locked.some((e) => e.observed.some((o) => here(o) && o.prefix === "basmala"))) why.push("a basmala before it");
    const mistakes = session.mistakes();
    if (mistakes.length) why.push(`${mistakes.length} mistake(s): ${mistakes.map((m) => `${m.errorClass}@${m.location.word}`).join(" ")}`);
  }
  // Going back over words alone is good recitation, kept apart: its text is the words heard, not the ayah's.
  const back = (trace?.reasons ?? []).filter((r) => r.startsWith("goes back"));
  why.push(...(trace?.reasons ?? []).filter((r) => !back.includes(r)));
  const status = why.length ? "check" : back.length ? "repeat" : "ok";
  why.push(...back);
  if (status === "ok") ok++;
  rows.push([c.ayah, c.start.toFixed(2), c.end.toFixed(2), ((to - from) / sampleRate).toFixed(2), status, why.join("; "), trace?.first ?? "", trace?.gap ?? "", trace?.tail ?? "", trace?.heard ?? ""].join("\t"));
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

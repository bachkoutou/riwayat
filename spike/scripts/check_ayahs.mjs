// Checks a folder of ayah-by-ayah recordings (EveryAyah: SSSAAA.mp3) with the engine, as the juz' cutter checks its
// cuts (check-clip.mjs). Local only. Resumes: ayahs already in OUT_TSV are skipped.
// Usage: node scripts/check_ayahs.mjs MODEL_DIR REFERENCE_JSON DIR OUT_TSV [HAFS_TO_WARSH_JSON]
// Numbering: our reference counts al-Fatiha's basmala as 1:1, so EveryAyah's 001AAA is our 1:(AAA+1) (001000, when
// there, is the basmala). Elsewhere the file's number is tried first; when the clip is not that Warsh ayah (a reciter
// numbered by Hafs's count), the engine listens freely and `span` says which words it holds. A folder numbered by
// Hafs's count (Al-Dosary, Al-Jazaery) is given HAFS_TO_WARSH_JSON (tools/hafs_to_warsh.py): each file is then the
// Warsh ayah it maps to (Hafs 1:1 is already the basmala); one that is part of a Warsh ayah, or two, is set aside.
import { execFile } from "node:child_process";
import { appendFile, readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { promisify } from "node:util";
import { createTilawa } from "@tilawa/core/node";
import { cleanLocks } from "./cut-lib.mjs";
import { checkAyah, checkColumns, run } from "./check-clip.mjs";

const RATE = 16000;
const [modelDir, refPath, dir, outPath, mapPath] = process.argv.slice(2);
const hafs = mapPath ? JSON.parse(await readFile(mapPath, "utf8")) : null;
const reference = JSON.parse(await readFile(refPath, "utf8"));
const key = (s, a) => `${s}:${a}`;
const index = new Map(reference.ayahs.map((x, i) => [key(x.s, x.a), i]));
const words = new Map(reference.ayahs.map((x) => [key(x.s, x.a), x.w.length]));
const tilawa = await createTilawa({ modelDir, reference });
const log = (...a) => console.error(new Date().toISOString().slice(11, 19), ...a);

/** 16 kHz mono float samples of any audio file. */
async function decode(file) {
  const { stdout } = await promisify(execFile)("/usr/local/bin/ffmpeg", ["-v", "error", "-i", file, "-f", "f32le", "-ac", "1", "-ar", String(RATE), "pipe:1"], { encoding: "buffer", maxBuffer: 1 << 30 });
  return new Float32Array(stdout.buffer, stdout.byteOffset, stdout.length / 4);
}

/** What a free listen hears: the first and last word, in reading order ("2:255:1-2:256:4"). */
async function span(clip) {
  const locks = [];
  for (const e of await run(tilawa.startFreeRecitation(), clip, RATE)) {
    if (e.type !== "position" || e.state !== "locked" || !e.observed[0]) continue;
    const w = e.observed[0].word;
    locks.push({ t: e.timeMs / 1000, s: w.surah, a: w.ayah, w: w.word });
  }
  const kept = cleanLocks(locks, (s, a) => index.get(key(s, a)));
  if (!kept.length) return "";
  const f = kept[0], l = kept.at(-1);
  return `${f.s}:${f.a}:${f.w}-${l.s}:${l.a}:${l.w}`;
}

let done = new Set();
try {
  done = new Set((await readFile(outPath, "utf8")).split("\n").slice(1).map((l) => l.split("\t")[0]).filter(Boolean));
} catch {
  await appendFile(outPath, ["file", "ayah", "seconds", "status", "reason", "first", "gap", "tail", "heard", "span"].join("\t") + "\n");
}
const files = (await readdir(dir)).filter((f) => /^\d{6}\.(mp3|wav)$/.test(f)).sort();
log(dir, `${files.length} files, ${done.size} done`);
let n = 0, ok = 0;
for (const file of files) {
  if (done.has(file)) continue;
  const s = Number(file.slice(0, 3)), a0 = Number(file.slice(3, 6));
  const ayah = hafs ? hafs[key(s, a0)] ?? null : key(s, s === 1 ? a0 + 1 : a0);
  const a = ayah && Number(ayah.split(":")[1]);
  const clip = await decode(path.join(dir, file));
  let r = { why: [], trace: null, status: "check" }, where = "";
  if (hafs && !ayah) r.why.push(key(s, a0) in hafs ? "part of a Warsh ayah, or two (Hafs count)" : "not an ayah");
  else if (!words.has(ayah)) r.why.push("no such ayah in the Warsh count");
  else r = await checkAyah(tilawa, clip, RATE, s, a, words.get(ayah));
  if (r.status === "check" && ayah && clip.length >= 0.5 * RATE) where = await span(clip);
  if (r.status === "ok") ok++;
  await appendFile(outPath, [file, ayah ?? "", (clip.length / RATE).toFixed(2), ...checkColumns(r), where].join("\t") + "\n");
  if (++n % 200 === 0) log(`${n} checked, ${ok} ok`);
}
log(`done: ${n} checked, ${ok} ok; ${outPath}`);
await tilawa.dispose();

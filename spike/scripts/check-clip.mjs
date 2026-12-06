// Checking one recorded ayah with the engine (docs/plans/2026-12-05-cut-per-ayah.md, step 4): shared by the juz'
// cutter and the check of ayah-by-ayah recordings (EveryAyah).
import { readTrace } from "./cut-lib.mjs";

/** Runs audio through a session; returns its events. */
export async function run(session, audio, rate) {
  const events = [];
  session.subscribe((e) => events.push(e));
  for (let i = 0; i < audio.length; i += 4800) await session.pushAudio(audio.subarray(i, i + 4800), rate);
  await session.end();
  return events;
}

/**
 * The clip recited back as a memorization of ayah s:a alone. Returns why to check it (empty: ok), the trace of what
 * was heard (readTrace), and the status: ok, repeat (he goes back over words, nothing else wrong) or check. `why`
 * may already hold reasons found before (a cut inferred from pauses, …).
 */
export async function checkAyah(tilawa, clip, rate, s, a, nWords, why = []) {
  let trace = null;
  if (clip.length < 0.5 * rate) why.push("too short");
  else {
    const session = tilawa.startMemorization({ surah: s, fromAyah: a, toAyah: a });
    const events = await run(session, clip, rate);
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
    if (points.length) trace = readTrace(points, nWords, clip.length / rate);
    if (!locked.length) why.push("the engine did not find it");
    else if (lastWord < nWords) why.push(`stops at word ${lastWord} of ${nWords}`);
    if (locked.some((e) => e.observed.some((o) => here(o) && o.prefix === "basmala"))) why.push("a basmala before it");
    const mistakes = session.mistakes();
    if (mistakes.length) why.push(`${mistakes.length} mistake(s): ${mistakes.map((m) => `${m.errorClass}@${m.location.word}`).join(" ")}`);
  }
  // Going back over words alone is good recitation, kept apart: its text is the words heard, not the ayah's.
  const back = (trace?.reasons ?? []).filter((r) => r.startsWith("goes back"));
  why.push(...(trace?.reasons ?? []).filter((r) => !back.includes(r)));
  const status = why.length ? "check" : back.length ? "repeat" : "ok";
  why.push(...back);
  return { why, trace, status };
}

/** The manifest columns after ayah…seconds: status, reason, first, gap, tail, heard. */
export const checkColumns = (r) => [r.status, r.why.join("; "), r.trace?.first ?? "", r.trace?.gap ?? "", r.trace?.tail ?? "", r.trace?.heard ?? ""];

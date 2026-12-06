// The pure parts of cutting a long recitation into ayahs (docs/plans/2026-12-05-cut-per-ayah.md): the pauses, the
// engine's locks in reading order, and where each ayah starts and ends. Times are seconds.

const FRAME = 0.01;
/** A pause: a quiet run at least this long. */
const MIN_PAUSE = 0.15;
/** A pause long enough to end an ayah (a breath inside one is shorter). */
export const LONG = 0.3;
/** How long after a word ends the engine may lock on it. */
export const LAG = 1.0;
/** A lock this many ayahs past the last one kept is still the reading going on; further is a look-alike elsewhere. */
const AHEAD = 3;

/** Quiet runs (at least MIN_PAUSE): the level every 10 ms, quiet below a point set from the file's own levels. */
export function pauses(samples, rate) {
  const n = Math.round(FRAME * rate), db = [];
  for (let i = 0; i + n <= samples.length; i += n) {
    let e = 0;
    for (let j = i; j < i + n; j++) e += samples[j] * samples[j];
    db.push(10 * Math.log10(e / n + 1e-12));
  }
  const sorted = [...db].sort((a, b) => a - b);
  const lo = sorted[Math.floor(sorted.length * 0.05)], hi = sorted[Math.floor(sorted.length * 0.95)];
  const quiet = lo + 0.3 * (hi - lo);
  const out = [];
  let from = -1;
  for (let k = 0; k <= db.length; k++) {
    if (k < db.length && db[k] < quiet) { if (from < 0) from = k; continue; }
    if (from >= 0 && (k - from) * FRAME >= MIN_PAUSE) out.push({ start: round(from * FRAME), end: round(k * FRAME) });
    from = -1;
  }
  return out;
}

const round = (x) => Math.round(x * 1000) / 1000;

/**
 * The locks in reading order: from the first one the next two follow, each lock at most AHEAD ayahs past the last
 * kept, never back (a word before the last in the same ayah, or an earlier ayah). `place(s, a)`: the ayah's index in
 * the mushaf.
 */
export function cleanLocks(locks, place) {
  const at = (l) => place(l.s, l.a);
  const follows = (a, b) => at(b) - at(a) >= 0 && at(b) - at(a) <= AHEAD;
  let start = locks.findIndex((l, i) => locks[i + 1] && locks[i + 2] && follows(l, locks[i + 1]) && follows(locks[i + 1], locks[i + 2]));
  if (start < 0) start = 0;
  const kept = [];
  for (const l of locks.slice(start)) {
    const prev = kept.at(-1);
    if (prev && (!follows(prev, l) || (at(l) === at(prev) && l.w < prev.w))) continue;
    kept.push(l);
  }
  return kept;
}

/**
 * Each ayah's start and end. `ayahs`: the ayahs in order (keys); `seen`: key → {first, last} lock times for those the
 * engine locked on; `ps`: the pauses; `span`: the recording's {start, end}.
 * A seen ayah ends at the first long pause after its last lock (less LAG), and starts after the last long pause
 * before its first lock: what is between two ayahs (a basmala, a pause) belongs to neither. Ayahs never seen, between
 * two cuts, share the stretch between them at its longest pauses, and are marked inferred.
 */
export function boundaries(ayahs, seen, ps, span) {
  const long = ps.filter((p) => p.end - p.start >= LONG);
  const cuts = ayahs.map((ayah) => ({ ayah, start: null, end: null, inferred: !seen.has(ayah) }));
  // The seen ones, from their locks.
  let floor = span.start;
  for (let i = 0; i < cuts.length; i++) {
    const s = seen.get(cuts[i].ayah);
    if (!s) continue;
    const before = long.filter((p) => p.start >= floor && p.end <= s.first);
    cuts[i].start = before.length ? before.at(-1).end : Math.max(floor, i === 0 ? span.start : floor);
    const nextSeen = cuts.slice(i + 1).map((c) => seen.get(c.ayah)).find(Boolean);
    const after = long.find((p) => p.start >= s.last - LAG && p.start > cuts[i].start && (!nextSeen || p.end <= nextSeen.first));
    cuts[i].end = after ? after.start : nextSeen ? nextSeen.first - LAG : span.end;
    floor = after ? after.end : cuts[i].end;
  }
  // The unseen ones: each run between the cuts around it, at its longest pauses.
  for (let i = 0; i < cuts.length; ) {
    if (!cuts[i].inferred) { i++; continue; }
    let j = i;
    while (j < cuts.length && cuts[j].inferred) j++;
    const from = i > 0 ? pauseEnd(long, cuts[i - 1].end) : span.start;
    const to = j < cuts.length ? pauseStart(long, cuts[j].start) : span.end;
    const inner = long.filter((p) => p.start > from && p.end < to).sort((a, b) => b.end - b.start - (a.end - a.start)).slice(0, j - i - 1).sort((a, b) => a.start - b.start);
    let at = from;
    for (let k = i; k < j; k++) {
      const p = inner[k - i];
      cuts[k].start = at;
      cuts[k].end = p ? p.start : to;
      at = p ? p.end : to;
    }
    i = j;
  }
  return cuts;
}

/** The end of the pause that starts at `t`, or `t`. */
const pauseEnd = (ps, t) => ps.find((p) => p.start === t)?.end ?? t;
/** The start of the pause that ends at `t`, or `t`. */
const pauseStart = (ps, t) => ps.find((p) => p.end === t)?.start ?? t;

/** Its first word heard later than this into the clip: something else is before it. */
const LATE = 5;
/** Longer than this between two of its words: something else is inside it (a reciter's pause is shorter). */
const GAP = 8;
/** Longer than this after its last word is heard (the engine hears a word up to LAG late, the cut adds a margin). */
const TAIL = 6;

/**
 * What the engine heard in one clip of one ayah. `points`: each time the word it is on changes, {t, w} (seconds,
 * 1-based word). Returns the reasons to check it, whether the reciter went back over words (good recitation, but its
 * text is then not the ayah's alone), the words heard in order ("1-4,2-5": he went back from 4 to 2), and the timings.
 */
export function readTrace(points, nWords, duration) {
  const runs = [];
  let gap = 0;
  points.forEach((p, i) => {
    if (i) gap = Math.max(gap, p.t - points[i - 1].t);
    const run = runs.at(-1);
    if (run && p.w > run.to) run.to = p.w;
    else if (!run || p.w < run.to) runs.push({ from: p.w, to: p.w, back: run?.to });
  });
  const kept = cleanRuns(runs);
  const first = points[0]?.t ?? 0, tail = duration - (points.at(-1)?.t ?? 0);
  const reasons = [];
  if (first > LATE) reasons.push(`starts late: its first word at ${first.toFixed(1)} s`);
  if (gap > GAP) reasons.push(`${gap.toFixed(1)} s without its words`);
  if (tail > TAIL) reasons.push(`goes on ${tail.toFixed(1)} s after its last word`);
  for (const r of kept.slice(1)) reasons.push(`goes back from word ${r.back} to ${r.from}`);
  return { reasons, repeats: kept.length > 1, heard: formatRuns(kept), first: round(first), gap: round(gap), tail: round(tail) };
}

/**
 * The runs of words heard, without the engine's blips: a word heard once and left at once (it jumps ahead a moment,
 * or back one word at the end) is not the reciter going back. What is left joins up where it reads on.
 */
function cleanRuns(runs) {
  const solid = runs.length > 1 ? runs.filter((r) => r.from !== r.to) : runs;
  const out = [];
  for (const r of solid.length ? solid : runs.slice(0, 1)) {
    const prev = out.at(-1);
    if (prev && r.from > prev.to) prev.to = Math.max(prev.to, r.to);
    else out.push({ ...r, back: prev?.to });
  }
  return out;
}

const formatRuns = (runs) => runs.map((r) => `${r.from}-${r.to}`).join(",");

/** The same cleaning on a manifest's `heard` column ("22-22,2-12,8-23" → "2-12,8-23"). */
export function cleanHeard(heard) {
  return formatRuns(cleanRuns(heard.split(",").map((x) => { const [from, to] = x.split("-").map(Number); return { from, to }; })));
}

/**
 * A recording's juz' may end a few ayahs before or after the mushaf's. `ayahs`: the juz' with some neighbours either
 * side, the juz' itself from `from` to `to` (exclusive). The neighbours the engine never heard are left out.
 */
export function trimEdges(ayahs, seen, from, to) {
  let a = 0, b = ayahs.length;
  while (a < from && !seen.has(ayahs[a])) a++;
  while (b > to && !seen.has(ayahs[b - 1])) b--;
  return ayahs.slice(a, b);
}

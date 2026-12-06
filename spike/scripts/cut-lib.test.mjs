import { test } from "node:test";
import assert from "node:assert/strict";
import { pauses, cleanLocks, boundaries, readTrace, trimEdges, cleanHeard } from "./cut-lib.mjs";

const RATE = 16000;
/** Sound and silence: [seconds, loud?] in turn. */
function signal(parts) {
  const out = [];
  for (const [secs, loud] of parts) for (let i = 0; i < secs * RATE; i++) out.push(loud ? 0.3 * Math.sin(i / 5) : 0.0005 * Math.sin(i));
  return Float32Array.from(out);
}

test("finds the pauses: quiet runs of at least 150 ms, in seconds", () => {
  const p = pauses(signal([[1, true], [0.5, false], [1, true], [0.1, false], [1, true], [0.8, false], [0.5, true]]), RATE);
  assert.equal(p.length, 2);
  assert.ok(Math.abs(p[0].start - 1) < 0.03 && Math.abs(p[0].end - 1.5) < 0.03);
  assert.ok(Math.abs(p[1].start - 3.6) < 0.03 && Math.abs(p[1].end - 4.4) < 0.03);
});

test("keeps the locks in reading order, dropping a stray one elsewhere", () => {
  const order = (s, a) => s * 1000 + a; // an ayah's place in the mushaf
  const locks = [
    { t: 1, s: 2, a: 1, w: 1 }, { t: 2, s: 2, a: 1, w: 2 }, { t: 3, s: 7, a: 40, w: 1 }, // a look-alike far away
    { t: 4, s: 2, a: 2, w: 1 }, { t: 5, s: 2, a: 1, w: 3 }, // a moment back
    { t: 6, s: 2, a: 3, w: 1 },
  ];
  assert.deepEqual(cleanLocks(locks, order).map((l) => `${l.a}:${l.w}`), ["1:1", "1:2", "2:1", "3:1"]);
});

test("ends an ayah at the first long pause after it, starts the next after the last one before it (a basmala between stays out), and fills the ones never locked from the pauses between", () => {
  const ayahs = ["1", "2", "3", "4"];
  // Locks: ayah 1 ends by 4.0 s, ayah 2 is never locked, ayah 3 from 9.0 s to 12 s, ayah 4 from 15 s.
  const seen = new Map([["1", { first: 1, last: 4.0 }], ["3", { first: 9.0, last: 12 }], ["4", { first: 15, last: 17 }]]);
  const p = [
    { start: 2.0, end: 2.3 }, // inside ayah 1
    { start: 4.2, end: 5.0 }, // after ayah 1
    { start: 7.0, end: 7.6 }, // after ayah 2
    { start: 8.1, end: 8.3 }, // a short breath inside ayah 3's start
    { start: 12.5, end: 13.0 }, { start: 13.6, end: 14.4 }, // after ayah 3, then after a basmala-like phrase
  ];
  const cuts = boundaries(ayahs, seen, p, { start: 0, end: 18 });
  assert.deepEqual(cuts.map((c) => [c.ayah, c.start, c.end, c.inferred]), [
    ["1", 0, 4.2, false],
    ["2", 5.0, 7.0, true],
    ["3", 7.6, 12.5, false], // its own start comes from its locks
    ["4", 14.4, 18, false],
  ]);
});

test("reads what the engine heard in one clip: late starts, long stretches without its words, a long tail, and the reciter going back", () => {
  const ok = readTrace([{ t: 1, w: 1 }, { t: 2, w: 2 }, { t: 4, w: 3 }], 3, 5.5);
  assert.deepEqual(ok, { reasons: [], repeats: false, heard: "1-3", first: 1, gap: 2, tail: 1.5 });
  // Another ayah's end before this one: its first word heard, then nothing for 30 s.
  assert.deepEqual(readTrace([{ t: 1, w: 1 }, { t: 31, w: 2 }, { t: 32, w: 3 }], 3, 33).reasons, ["30.0 s without its words"]);
  assert.deepEqual(readTrace([{ t: 9, w: 1 }, { t: 10, w: 2 }], 2, 11).reasons, ["starts late: its first word at 9.0 s"]);
  assert.deepEqual(readTrace([{ t: 1, w: 1 }, { t: 2, w: 2 }], 2, 12).reasons, ["goes on 10.0 s after its last word"]);
  // He stops at word 4, goes back to word 2, and carries on: fine recitation, but not the ayah's text alone.
  const back = readTrace([{ t: 1, w: 1 }, { t: 2, w: 2 }, { t: 3, w: 4 }, { t: 5, w: 2 }, { t: 6, w: 3 }, { t: 7, w: 5 }], 5, 8);
  assert.equal(back.heard, "1-4,2-5");
  assert.equal(back.repeats, true);
  assert.deepEqual(back.reasons, ["goes back from word 4 to 2"]);
});

test("keeps an ayah's place in the reading when the recording's juz' ends elsewhere: unseen ayahs beyond the juz' are left out", () => {
  const ayahs = ["a", "b", "c", "d", "e", "f"]; // the juz' is b..e; a and f are its neighbours
  assert.deepEqual(trimEdges(ayahs, new Set(["c", "d", "f"]), 1, 5), ["b", "c", "d", "e", "f"]);
  assert.deepEqual(trimEdges(ayahs, new Set(["a", "c"]), 1, 5), ["a", "b", "c", "d", "e"]);
});

test("a word heard once, then left (the engine jumping ahead a moment), is not the reciter going back", () => {
  // He starts at word 3; the engine first jumps to word 6 for one moment.
  const t = readTrace([{ t: 0.5, w: 6 }, { t: 1, w: 3 }, { t: 2, w: 4 }, { t: 3, w: 8 }], 8, 4);
  assert.equal(t.repeats, false);
  assert.equal(t.heard, "3-8");
  assert.deepEqual(cleanHeard("22-22,2-12,8-23"), "2-12,8-23"); // the real go-back stays
  assert.deepEqual(cleanHeard("1-4,3-3"), "1-4");
  assert.deepEqual(cleanHeard("1-9,6-17"), "1-9,6-17");
});

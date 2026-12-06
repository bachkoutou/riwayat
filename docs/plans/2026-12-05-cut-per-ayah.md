# Cutting a long recitation into ayahs (step 3, first part)

The user's go, 2026-12-05: build it and try it on juz' 1 of Abdelali Anoun's Warsh (`docs/sources.md`), then the rest.

## How

`spike/scripts/cut_juz.mjs`, on the Mac, with Tilawa's model (`spike/models`) and our Warsh reference
(`out/tilawati-warsh/reference-warsh.json`):

1. **Follow:** the whole file as one free recitation. Each word the engine locks on gives (time, ayah, word). Locks
   out of order (a look-alike ayah elsewhere) are dropped.
2. **Silences:** the sound's level every 10 ms; quiet runs of at least 150 ms are pauses.
3. **Boundaries:** between the last lock of ayah n and the first lock of ayah n+1, the reciter pauses: the cut goes
   in that pause (the latest of the long ones, so a basmala before a surah stays out of its first ayah). Ayahs the
   engine never locked on, between two it did, take the longest pauses in between, and are marked to check.
4. **Check each clip:** each cut ayah is recited back to the engine as a memorization of that ayah alone. It is **ok**
   when the engine finds no mistake, reaches its last word, and hears no basmala before it; otherwise it is
   **to check**, with the reason.
   It is also **to check** when its first word is heard more than 5 s in, when more than 8 s pass between two of its
   words, or when more than 6 s follow its last word: something else (often a neighbour's end) is in the clip. When
   the reciter goes back over words (he stops, then resumes a few words earlier: good tarteel), it is **repeat**:
   good recitation, but its text is the words heard (the `heard` column, e.g. `1-9,6-17`), not the ayah's alone.
   The recording's juz' may end a few ayahs off the mushaf's (his juz' 12 begins at 11:1, the mushaf's at 11:6): up
   to 10 neighbours either side are cut when heard, and the report keeps each ayah's best cut.
5. **Out:** `data/work/anoun/juzNN/SSSAAA.wav` (16 kHz mono) and `manifest.tsv` (ayah, start, end, seconds, status, reason, first, gap, tail, heard).
   Only ok clips go to training; the others are listened to (or sent to the reviewers).

The pure parts (pauses, cleaning the locks, choosing the cuts) are tested in `spike/scripts/cut-lib.test.mjs`
(`node --test`).

## Limits

- The model hears Hafs: on Warsh's own sounds it locks less surely, so some ayahs are found only by the pauses.
- An ayah joined to the next without a pause (wasl) has no silence to cut in: the lowest point is used, marked to
  check.
- His reading is Warsh via al-Azraq, as confirmed by the user (2026-12-05, `docs/sources.md`).

# Design: an experimental Tilawati for Warsh

Status: **draft** (2026-12-03), asked by the user: try our Warsh work in Tilawati now, while the reciters review the
rules, as an experimental copy only the user (and whoever they give the link to) uses. Step 5a of the design
(`2026-12-02-design.md` §4.5): today's model with our Warsh reference, here in a real app instead of on the Mac.

## 1. What it tests, and what it can't

- **The model:** Tilawa v2 as Tilawati uses it today, unchanged (trained on Hafs).
- **The reference ("answer sheet"):** ours, for the whole Quran, from the phonemizer: `tools/build_reference.py --all
  --tilawa --engine-basmala` (each Warsh sound replaced by the nearest one today's model knows; al-Fatiha with the
  basmala as the engine expects). Every rule is still a **draft**.
- **Should work:** following a Warsh reader word by word, and memorization warnings (a skipped ayah, a wrong word, an
  early stop), with Warsh's text and ayah numbering. Step 0 measured about 1 false alarm per 100 ayahs with the Hafs
  reference; ours should do better on Warsh's own words (ya al-idafa, the farsh).
- **Can't work yet:** telling Warsh's form from Hafs's (today's model hears «يؤمنون» with Hafs's hamza, has no sound
  for taqlil): a reader who slips into Hafs's form in those words gets no warning. Madd lengths aren't checked (as in
  Tilawati today). That is what training would add (step 5b), if the user decides it's needed.
- **Tilawati's harakat warnings** (the last vowels, the madd added) compare sounds with the reference word by word:
  with Warsh sounds mapped to the nearest Hafs ones, they would raise false warnings. **Off** in the experimental
  copy until checked.

## 2. Where it lives

- **Code:** the Tilawati repository, branch `experimental/warsh`, in a worktree `.worktrees/warsh` (Tilawati's own
  rules). Never merged into `main` without the user's yes.
- **Build:** a build setting `VITE_RIWAYAH=warsh` chooses the Warsh files; without it, Tilawati builds exactly as
  today. The experimental copy is Warsh only (Qalun the same way later): no switch inside one app, so the Hafs app
  can't be affected.
- **Address:** its own Worker, `tilawati-warsh` (`tilawati-warsh.anisberejebzaytouna.workers.dev`), public (the user's
  decision on the text, 2026-12-03), not linked from the public Tilawati at first. A link from Tilawati's settings can
  come once it works. Its own origin, so its offline cache and saved sessions never mix with the Hafs app's.
- **Name:** «تلاوتي · ورش (تجريبي)», with a line saying it is experimental and its rules are drafts awaiting the
  reciters.

## 3. What changes in Tilawati (on the branch)

| What | Hafs today | Warsh (experimental) |
|---|---|---|
| The engine's reference | Tilawa's ref-v3 (inside `@tilawa/core`) | ours, passed to `createTilawa` (the engine takes a reference: step 0 report §3) |
| The text shown (`quran.json`, `quran-text.txt`) | Tanzil, Hafs | KFGQPC Warsh, Madani numbering (50 surahs counted differently) |
| The mushaf's pages (`mushaf.json`) | Madani Hafs pages (Tanzil, quran.com lines) | the page of each ayah in the Madinah Warsh mushaf (KFGQPC's data); lines broken by Tilawati, as today |
| `phonemes.txt` (harakat) | from ref-v3 | from our reference (the warnings off, §1) |
| The Quran font | Tilawati's | Scheherazade New (draws every mark of the Warsh text); the KFGQPC Warsh font as an option later |
| Credits | Tilawa, Tanzil | + KFGQPC's Warsh text, quran-transcript, this project |

## 4. Who makes what

- **In this project** (`riwayat`): a tool `tools/tilawati_files.py` writes the Warsh files in Tilawati's formats
  (reference, text, pages, phonemes) from the KFGQPC text and the phonemizer, with tests that each file has the shape
  Tilawati reads and that the words agree between the text and the reference. The files are rebuilt whenever the
  rules change (after the reciters' corrections).
- **In Tilawati** (the branch): read the build setting, load the Warsh files, the banner, the font, harakat off; its
  tests pass in both builds (Hafs unchanged).

## 5. Steps

1. The Warsh files (here), tested.
2. The branch in Tilawati, run locally; the user tries it on the Mac.
3. **Deploy `tilawati-warsh`: needs the user's yes to that deploy.**
4. The user tries it on the iPhone (Tilawati's rule: microphone features aren't done until tried on the device);
   then the reciters, if the user wants.
5. In parallel, the same reference scored on the reciters' test recordings on the Mac (step 5a): the numbers behind
   what the user hears.

Cost: none (Cloudflare's free plan; no GPU).

# Report: step 1, the Warsh phonemizer on a sample

Plan: `docs/plans/2026-12-02-step1-phonemizer.md`. Step 0: `docs/reports/2026-12-02-step0-spike.md`.

## 1. In short

The program that turns the Warsh text into the sounds a reciter should say now works on the whole Warsh text, not
only on the sample. Its shared machinery agrees with Tilawa's Hafs reference on 99.9% of the Quran's words. Its Warsh
rules are drafts, written from the marks of the KFGQPC Warsh text; the reciters must check them. Two documents are
ready for them: the **review sheet** (every word of the sample, with how the program says it) and the **list of
differences** (every word of the sample where Hafs, Warsh and Qalun differ). A first run of today's Tilawa model with
the Warsh reference, before any training, removed the false alarms that came from Warsh's own forms.

## 2. What was built

| File | What it does |
|---|---|
| `phonemizer/core.py` | Word → sounds, in context (the next word, the previous word, the start and end of the ayah), for the KFGQPC Hafs and Warsh texts |
| `phonemizer/reference.py` | One ayah in the shape of Tilawa's reference `ref-v3`: sounds, word starts, doubled letters, madd classes, stopping forms, each word said alone |
| `rules/warsh.toml` | Every rule the program applies, with its Arabic name, what it does, examples and its status (all **draft**) |
| `inventory/riwayat-warsh-v0.json` | The sounds: Tilawa's 38 (same numbers) + 3 new ones (§4) |
| `tools/review_sheet.py` → `out/warsh-sample-review.html` | The review sheet for the reciters (§5) |
| `tools/differences.py` → `out/differences-sample.csv`, `.html` | The list of differences for the experts (§5) |
| `tools/build_reference.py` → `out/warsh-sample-ref.json` | The Warsh reference (sample, or `--all`); `--tilawa` maps the new sounds to the nearest old ones for today's model |
| `tools/hafs_check.py`, `tools/reference_check.py` | The checks against Tilawa's Hafs reference (§3) |
| `tools/mark_catalogue.py` → `docs/rules/marks.md` | Every character of the Warsh text, with its count and draft meaning |

76 automatic tests, Python standard library only. Files under `out/` are generated and not in git (the KFGQPC text
has no licence we could find: local use only).

## 3. How we know the machinery works

The same code, run on KFGQPC's **Hafs** text, is compared with Tilawa's own Hafs reference (built by quran-transcript),
which we did not write:

| What | Agreement |
|---|---|
| Sounds, word by word | 77,358 of 77,405 words (99.9%); the sample's 924 words: 100% |
| On the 6,189 ayahs whose sounds agree: word starts, doubled letters, the last word read on | 100% |
| Madd classes | 99.9% |
| Stopping forms; madd class when stopping | 99.6%; 99.5% |
| Each word said alone | 99.2% |

What's left is rare Hafs details (for example «يُحۡيِ» stopped on, which Tilawa says with a long *ii*) and a few
places where Tilawa's reference is itself inconsistent («يَٰٓأَيُّهَا»: munfasil in 2:21, muttasil in 12:43).

**Not produced yet:** the heaviness of letters (tafkheem: Warsh's ra and lam differ a lot from Hafs), ghunna and
qalqala. Today's engine reads only the doubled letters and the madd classes, to report durations; it needs the other
rows to exist, so they are zeros for now.

## 4. What the Warsh text taught us (drafts)

Reading the whole Warsh text (6,214 ayahs) found its conventions; each is a rule in `rules/warsh.toml`, status
draft. The most useful finds:

- **The marks on an initial alif** tell what happens to it: wasl, naql (the hamza drops and its vowel moves back), or
  the second of two hamzas meeting across words. The round zero `۟` without a vowel (119 words, «ا۟خْر۪ىٰ») is a hamza
  with damma dropped by naql; the low dot `۪` without a vowel (8 words, «اُ۬لدُّعَآءَ ا۪ذَا») is a softened hamza with
  kasra.
- **The text often leaves a vowel to the context:** the vowel of a tanwin's noon before wasl is written on the next
  alif; «اٰيَٰتِ» after «مِنَ» lengthens the fatha before it (naql of a hamza followed by a long *aa*).
- **«أَنَا»**: its alif is said before a hamza (where the text writes a madda) or at a stop, otherwise not.
- **Three single words** needed their own reading: 7:97 «أَوَاَمِنَ» (naql inside the word), 19:18 «لِاَهَبَ» (read
  «لِيَهَبَ», to confirm), 43:58 «جَدَلاَۖ بَلْ» (the only iqlab tanwin written without its small mim: probably a gap in
  the data).
- A test runs the program over the whole Warsh text and checks that every sound it writes is in the inventory: Tilawa's
  38 sounds plus **`e`/`E`** (a short/long vowel with imala or taqlil, one sound for both degrees for now) and **`ٴ`**
  (a softened hamza). Tilawa itself folds the softened hamza into the hamza.
- **Madd al-badal** («ءَامَنَ»: a long vowel after a hamza, which Warsh reads with 2, 4 or 6 counts) has its own madd
  class (8), so the lengths can be checked separately later.

## 5. For the reciters and the experts

- **Review sheet** `out/warsh-sample-review.html`: 910 words in 102 ayahs (al-Fatiha; al-Baqara 1–32; Taha 1–24;
  al-Mu'minun 1–11; an-Najm 1–18; al-Insan 1–10, Warsh numbering). For each word: the mushaf text, how the program says
  it (in vowelled Arabic letters), the rules applied, and three buttons (صحيح / خطأ / وجه آخر) with a note. One file,
  works on a phone without a server; answers stay on the reciter's device until they press «نسخ إجاباتي» and send the
  text themselves.
- **List of differences** `out/differences-sample.csv` (opens in a spreadsheet) and `.html`: 148 words where Hafs,
  Warsh and Qalun differ in the sample. For each word, each form, which of the three texts has it, and an **empty
  column for the experts**: which riwayat read this form. Qalun is still read with Warsh's rules (Qalun's own rules are
  step 7), so it shows only the differences its text spells.

**Questions for the reciters** (beyond checking each word):

1. **Imala and taqlil:** one sound for both for now. Should the app tell them apart (for example the *ha* of «طه»
   against «موسى»)?
2. **Madd al-badal:** 2, 4 or 6 counts: which do they teach, and should the app accept all three?
3. **Two hamzas across words** («هَٰٓؤُلَآءِ إِن»): the program has only one wajh (the second softened). Which others to
   accept?
4. 19:18 «لِيَهَبَ»; 20:11 «أَنَا رَبُّكَ» (alif not said); 43:58 «جَدَلًا بَلْ» (iqlab).
5. **Basmala:** do they start each surah with it? (It matters to the engine: §6.)
6. Does the review sheet's Arabic show correctly on their phone (the marks under the letters)?

## 6. Today's model with a Warsh reference (task 1.11)

Same recordings as step 0 §6 (EveryAyah Warsh, three reciters, ≈100 ayahs each, 15 files), same model, as
memorization sessions. Once with Tilawa's Hafs reference on the Hafs ayah ranges (as in step 0), once with the whole
Warsh reference on the Warsh ranges covering the same audio (Warsh's new sounds replaced by the nearest of today's:
`e`→`a`, `E`→`A`, `ٴ`→`ء`). Scripts: `spike/scripts/compare_all.sh`, `compare_ref.mjs`; raw results:
`spike/out/compare/` (not in git).

| Reference | Confirmed warnings | Suspected (then resolved, or left uncertain) |
|---|---|---|
| Tilawa's Hafs | 3 | 11 |
| Warsh, as built | 0 | 30 |
| Warsh, with the basmala as 1:1 (below) | **1** | **8** |

**The basmala.** Tilawa's engine takes the basmala from ayah 1:1 of its reference (`tracker.js`), a Hafs layout. In
the Madani count, 1:1 is «الحمد لله رب العالمين», so the only basmala left in the Warsh reference is the one inside
27:30: a reciter who starts with the basmala was placed in an-Naml, which caused most of the 30. For the run with
today's engine, `--engine-basmala` puts the basmala back as 1:1 (taken from 27:30 in the Warsh text) and moves
al-Fatiha's ayahs by one. This is an engine assumption to handle when integrating, not a fix for training data.

**What changed, warning by warning** (with the basmala as 1:1):

- **Gone, at Warsh's own forms:** 20:10 «لَعَلِّيَ» (ya al-idafa with fatha: was confirmed); 2:6 «ءَآنذَرْتَهُمْ» (was
  confirmed); 20:10 «بِقَبَسٍ اَوَ» and 20:21–22 «ءَايَةً اُ۟خْرَى» (naql: were suspected); 2:6 «لَمْ».
- **The same with both references:** 53:2 «مَا» omitted (confirmed with both: to check by ear, the recording or the
  reciter); «صُمٌّ», «إِن» (2:30), «طه», «إِلَىٰ» (20:23), «رَءَا», «وَاضْمُمْ» (suspected with both).
- **No new warning.** Abdul Basit: none with either reference.

**What it means:**

1. **A Warsh reference alone, with no training, removes the false alarms caused by Warsh's forms** in these
   recordings, and adds none, once the engine's Hafs assumptions (numbering, the basmala) are handled.
2. **It does not make the model hear Warsh.** Where today's model writes Hafs's hamza for Warsh's ibdal or naql
   («يُومِنُونَ»), the engine forgave the difference with either reference: its memorization checker is lenient with
   these sounds. Telling Warsh from Hafs (goal 2) still needs the fine-tuned model and a stricter comparison.
3. **The engine's Hafs assumptions** found so far: the basmala is 1:1 (new), plus the Hafs-specific parts listed in
   step 0 §3 (madd handling, phrase lists from the Hafs text, the Hafs mushaf's marks, the teacher model). The
   integration must cover each.

## 7. Known gaps

- One wajh per word: the alternatives (two hamzas, madd lengths, stopping with rawm and ishmam) aren't listed yet.
- Imala and taqlil share one sound.
- Heaviness (ra, lam), ghunna and qalqala not produced (§3).
- Naql across ayahs read joined isn't modelled (each ayah is read from its start).
- Qalun is read with Warsh's rules.

## 8. What next

1. **The user sends** the review sheet and the list of differences to the reciters and experts, with the questions in
   §5. Their answers turn rules from draft to confirmed, and become tests.
2. **Still waiting:** Tilawa's author (the trainable weights) and KFGQPC (the text licence). Without the weights,
   task 0.6 (rebuild a trainable checkpoint from the int8 file) is the fallback.
3. **Step 2** (design §6): the correction app, where reciters record and correct, so the training labels say what
   was really said.

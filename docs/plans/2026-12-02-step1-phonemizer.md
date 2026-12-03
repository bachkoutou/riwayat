# Plan: step 1, the Warsh phonemizer on a sample of passages

Design: `docs/specs/2026-12-02-design.md` §4.1–4.2. Step 0 findings: `docs/reports/2026-12-02-step0-spike.md`.

## Goal

From the KFGQPC Warsh text, produce for a **sample of passages chosen for Warsh's features**:

1. the expected sounds of every word, in Tilawa's reference format, with each accepted wajh;
2. a **review sheet** the reciters can read on a phone (Arabic first): each word, its sounds, the rules applied;
3. the first **list of differences**: each word where Hafs, Warsh and Qalun differ, with each form and an empty
   "riwayat that read it" column for the experts to fill in.

Every rule is **draft** until a reciter confirms it.

## The sample (Warsh numbering, ≈100 ayahs)

| Passage | Features (draft) |
|---|---|
| al-Fatiha 1:1–7 | farsh «ملك»; Madani numbering |
| al-Baqara 2:1–32 | ibdal, naql, tasheel/ibdal of two hamzas in a word «ءَآنذرتهم», across words «هؤلاء إن», the plural mim's vowel before hamza, madd al-badal «ءامنوا», heavy lam «الصلاة», taqlil «الهدى» |
| Taha 20:1–24 | imala «طه», taqlil at ayah ends, «موسى», ya al-idafa «لعلّيَ» |
| al-Mu'minun 23:1–11 | naql «قد افلح», ibdal «المومنون», heavy lam «صلاتهم» |
| an-Najm 53:1–18 | taqlil at ayah ends |
| al-Insan 76:1–10 | light ra «بصيرا», ra at ayah ends |

The EveryAyah audio for these passages is already downloaded (step 0), so the same passages test the result.

## What the text already tells us (from step 0; meanings are drafts)

| Mark | Count | Where | Draft meaning |
|---|---|---|---|
| `۪` (U+06EA) under a letter, mid-word | ≈1,100 | «موس۪ى», «الهد۪ى», «النّ۪ار», «أبصٰ۪رهم» | imala / taqlil |
| `۪` on an initial alif | 692 | «اُ۪هْدِنَا», «اَ۪شْتَرَوا» | hamzat al-wasl (some kind): to find out |
| `۬` (U+06EC) on an initial alif | ≈10,000 | «اِ۬لْحَمْدُ» | hamzat al-wasl |
| `۬` mid-word | ≈40 | «ءَاٰ۬مَنتُم», «يُوَ۬اخِذُكم», «لِيَ۬لَّا» | changed or softened hamza (tasheel / ibdal) |
| `۟` (U+06DF) on an initial alif | 280 | «اُ۟عْبُدُوا» | hamzat al-wasl (another kind): to find out |
| small waw `ۥ` after a mim | (in 2,142 words with small waw) | «عَلَيْهِمُۥٓ ءَآنذَرْتَهُمُۥٓ» | the plural mim's vowel (silah), with madd before hamza |
| spelling | | «يُومَرُونَ», «وَالَاصَالِ», «ءَآنذَرْتَهُمُ» | ibdal, naql and two hamzas written as read |

## Tasks

Code is Python 3 standard library only (`unittest`, `tomllib`, `json`): no packages to install. Each task starts
with a failing test.

| # | Task | Ends with |
|---|---|---|
| 1.1 | Project layout: `phonemizer/` package, `tests/`, run with `python3 -m unittest` | **done** |
| 1.2 | **Text reader**: KFGQPC JSON → surah, ayah, words; drop ayah numbers, ۞, ۩, the RTL mark; keep every other mark | **done**: 10 tests; ayahs across two pages (4) and KFGQPC's own mark order kept |
| 1.3 | **Mark catalogue** `docs/rules/marks.md`: every character the Warsh text uses, count, examples, draft meaning, status | **done**: `docs/rules/marks.md`; 3 marks still "to find out" |
| 1.4 | **Sound inventory** `riwayat-warsh-v0`: Tilawa's 38 tokens + the new ones (taqlil vowel, imala vowel, tasheel hamza), each with a test word | **done**: `inventory/riwayat-warsh-v0.json` (41 tokens: Tilawa's 38 with the same ids, then `e`, `E`, `ٴ`, each with examples and the nearest old sound), written by `tools/make_inventory.py`. A test checks that every sound written for the whole Warsh text is in it; that found three last spellings (7:97, 19:18, 43:58) |
| 1.5 | **Rules as data** `rules/warsh.toml`: id, Arabic and English description, how it's found (a mark, a spelling, a word list), its awjuh, exceptions, status, source | the rules for the sample, all `draft` |
| 1.6 | **Word → sounds**, word by word in context: letters and vowels, shadda, tanwin, hamzat al-wasl, the lam of «ال», madd (with Warsh's lengths), noon and tanwin rules, the plural mim, naql, ibdal, tasheel, imala/taqlil, ra and lam heaviness (in `aux`), waqf forms | tests per rule, on words from the sample |
| 1.7 | **Check the machinery against Hafs**: run the same code with Hafs settings on KFGQPC's Hafs text for the same passages and compare with Tilawa's `ref-v3` (built by quran-transcript): every difference explained (needs download D5) | **done**: sounds 100% of the sample's 924 words, 99.9% of the Quran's 77,405 (47 rare Hafs cases left: `tools/hafs_check.py --all`); the other fields: see 1.8 |
| 1.8 | **Output** in `ref-v3`'s shape, for the sample: words, sounds, word starts, `aux`, waqf forms, alternatives | **done** (one wajh per word for now): `tools/build_reference.py` → `out/warsh-sample-ref.json` (inventory riwayat-warsh-v0) and `out/warsh-sample-ref-tilawa.json` (new sounds mapped to the nearest old ones, for 1.11). Checked on Hafs against Tilawa's ref-v3 (`tools/reference_check.py`, 6,189 ayahs with the same sounds): word starts, doubled letters and `we` 100%, madd 99.9%, `waqf` 99.6%, `wm` 99.5%, `iso` 99.2%. The engine reads only `gem` and `madd` of `aux` (to measure durations); `tafkheem`, `ghunna`, `qalqalah` are zeros for now. Warsh's madd al-badal has its own class (8) |
| 1.9 | **Review sheet** (static HTML, Arabic first, works on a phone): per ayah, each word with its sounds in Arabic letters, the rules applied, and space for the reciter's verdict | **done**: `tools/review_sheet.py` → `out/warsh-sample-review.html` (910 words; answers stay in the reciter's browser until they copy them) |
| 1.10 | **List of differences** for the sample: Hafs vs Warsh vs Qalun forms per word (KFGQPC texts, with a Hafs ↔ Madani ayah map), the riwayat column left empty | **done**: `tools/differences.py` → `out/differences-sample.csv` and `.html`, 148 words. Qalun is read with Warsh's rules for now (draft), so Qalun forms that differ only by Warsh-specific rules are not separated yet. Reading the list found 5 more Warsh text conventions (tests `FromTheDifferences`) |
| 1.11 | **Effect of a Warsh reference alone**: map the new sounds to the nearest of today's, run today's model with this reference on the step 0 audio, compare false alarms with the Hafs reference | **done**: report `docs/reports/2026-12-03-step1-phonemizer.md` §6. Confirmed warnings 3 → 1, suspected 11 → 8, every one removed was at a Warsh form, none added; needs the basmala as 1:1 for today's engine (`--engine-basmala`) |

## Downloads

| | What | Source | Size | Licence |
|---|---|---|---|---|
| D5 | KFGQPC **Hafs** text JSON (for task 1.7 only) | github.com/thetruetruth/quran-data-kfgqpc, same commit as D1 | ≈3 MB | none found: local test only |

## Not in this step

The correction app (step 2), the whole Quran (step 3), Qalun's own rules (step 7; Qalun's text is used only in the
list of differences).

## Done when

The reciters have the review sheet and the list of differences; every rule used is in `rules/warsh.toml` with status
draft; the Hafs check (1.7) explains every difference; and task 1.11 says how much a Warsh reference alone reduces
false alarms.

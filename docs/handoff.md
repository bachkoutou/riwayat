# Handoff: from the Tilawati session (2026-12-02)

This project was discussed in the Tilawati session and moved here to be started in its own session. Nothing has been
built yet. This page is what was established.

## Why

Tilawati (an Arabic-first PWA: recite the Quran from memory, a beep on each mistake) supports only Hafs, because the
model behind it does. The user wants Warsh and Qalun, and can bring reciters of both to confirm the rules and correct
the data. This is a project in its own right: a model (and the data and tools to make it) that Tilawati, and maybe
others, can then use.

## What ties today's model to Hafs (checked)

Tilawa (`@tilawa/core` 2.x, github.com/yazinsai/tilawa) hears **sounds** (phonemes) and compares them with the
sounds each word should have, from a reference.

1. **The reference** (`ref-v3.json`, in `@tilawa/core/assets/`): phonemized from the Tanzil (Hafs) text by
   quran-transcript (obadx, MIT). In its code (`src/quran_transcript/phonetics/moshaf_attributes.py`) the reading is
   `rewaya: Literal["hafs"]`: Hafs only. The Quranic Phonemizer (another such tool) is Hafs-only too.
2. **The model's sounds:** 36 symbols: short and long a/i/u, the consonants, a nasal sound. No imala/taqlil vowel,
   no tasheel (softened hamza): Warsh uses both constantly.
3. **Training data:** mostly Hafs (Tarteel's tlog, everyayah and others, listed in Tilawa's NOTICE.md). Tarteel
   itself supports only Hafs.

What Warsh/Qalun change: some words' letters; hamza (ibdal, naql, tasheel); imala/taqlil (Warsh); madd lengths
(badal, lin); the ra lightened and the lam heavier (Warsh); the vowel after the plural mim (Warsh before hamza,
optional in Qalun); the Madani ayah count (6214, not 6236; the basmala isn't an ayah of al-Fatiha); and the mushaf's
own page layout. (Claude's summary: to be confirmed by the reciters.)

## Licences (the user asked: are we blocked? No)

- Tilawa's **code is MIT**; its **model weights are CC BY 4.0**: free to use, modify, fine-tune, publish, even sell,
  with attribution (Tilawa, and its training data's credits). No permission needed. Contacting Tilawa's author is
  optional: the user prefers to do it later, once there is something to show.
- To check as we go: the Warsh/Qalun text and mushaf data (King Fahd Complex files have their own terms; QUL may not
  have Warsh/Qalun layouts), and each public recording source.

## Decisions so far

- A separate project (this folder), not part of Tilawati.
- Warsh first, then Qalun. Reciters for both are available; their time is not a constraint.
- Fine-tune Tilawa's v2 model (not train from scratch), with a few new sounds added (imala vowel, softened hamza).
- The Tilawati side, later: a «الرواية: حفص / ورش / قالون» setting that loads the matching model, reference and mushaf.

## Proposed architecture (to settle in the design)

```
1. Phonemizer (Python)        Warsh/Qalun text → expected sounds for every word
                               (rules + word lists; reciters check each rule on samples, and every exception)
2. Correction app (web)       reciters: listen, check, correct, record; short sessions on a phone, Arabic-first
                               Cloudflare: Pages + D1 (corrections) + R2 (audio); access by invite (Cloudflare Access)
3. Data pipeline (Python)     public audio → cut per ayah → aligned with the expected sounds → doubtful spots to the app
4. Training (rented GPU)      Tilawa's model + Warsh data → fine-tuned model, exported in Tilawa's format
```

Unlike Tilawati (no backend), the correction app needs storage for the reciters' corrections and audio, with their
consent.

## Costs and accounts (as told to the user)

- GPU: ~$1.5–3/h; a fine-tuning run ~5–20 h, so ~$10–60 a run; ~10–20 runs per riwayah: ~$200–600 each.
  Realistic total for both: **$300–1,000**. Thousands only if training from scratch, which isn't the plan.
- Hosting the app and data on Cloudflare: free to a few dollars a month. Hugging Face (publishing): free.
- Accounts: GitHub and Cloudflare exist. To create: a GPU rental account (RunPod, Lambda or Vast.ai; pay as you go;
  a $100–200 prepaid credit suggested; the user enters the card). Hugging Face later, optional.

## Sources: see `docs/sources.md`

A survey of text, audio, datasets and models was done before the handoff: KFGQPC publishes the Warsh and Qaloon
text; QUL has Warsh word by word; EveryAyah has Warsh verse by verse (3 reciters); MP3Quran has 13 Warsh and 11 Qalun
reciters; Hugging Face already has Warsh and Qalun datasets (one with 12k Warsh clips) and Qalun Whisper models.
Most licences are unknown: checking them is now the main open question.

## Open questions

- Are Tilawa's exact training scripts public? If not, rebuild the fine-tuning from k2-fsa icefall (Apache-2.0), which
  Tilawa's models follow.
- The licences of the text (KFGQPC terms) and of each audio source and dataset (`docs/sources.md`).
- Warsh/Qalun mushaf page layouts: none found yet.
- Who the result is for in the end (the user; or a public app for Warsh/Qalun reciters): it decides how polished the
  correction app must be and whether the model is published.

## First steps (proposed to the user)

1. Write the design (`docs/specs/`): goals, what the reciters do, the four parts, Warsh then Qalun.
2. Spike, at no cost: run today's Tilawa model on one public Warsh recitation and see where it fails (download only
   after the user's yes, with source and size), and check what's public of Tilawa's training setup.
3. Prototype the phonemizer on al-Fatiha and the first page of al-Baqara, for one or two reciters to check.

## Useful places

- Tilawati: `/Users/aberejeb/tilawati` (read only). Its `node_modules/@tilawa/core` has the reference
  (`assets/ref-v3.json`), NOTICE.md and README. Use the worktree `/Users/aberejeb/tilawati/.worktrees/iphone-spike`.
- Tilawa: https://github.com/yazinsai/tilawa · quran-transcript: https://github.com/obadx/quran-transcript ·
  QUL: https://qul.tarteel.ai · King Fahd Complex (Warsh): https://qurancomplex.gov.sa/en/?p=2127

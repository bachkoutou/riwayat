# Sources for Warsh and Qalun (survey of 2026-12-02)

Found in the Tilawati session, starting from the list of sources an app the user uses credits (KFGQPC fonts,
Tanzil, Quran.com, EveryAyah, QuranicAudio, QUL, the Internet Archive, Tilawa, Quran-Lab, «تيسير القراءات»,
«الباحث القرآني», «مركز تفسير», «جمهرة العلوم», …). **Nothing was downloaded.** Every licence marked "unknown" must
be checked before use (CLAUDE.md), and the reciters have the last word on any text.

## Text (what the reciter should say)

| Source | What | Licence | Notes |
|---|---|---|---|
| King Fahd Complex (KFGQPC), via `github.com/thetruetruth/quran-data-kfgqpc` | Full Unicode Uthmani text for **Warsh** and **Qaloon** (also Shouba, Doori, Soosi, Bazzi, Qumbul), as CSV/JSON/SQL/XML, with each narration's font (Warsh v10) | KFGQPC terms (unknown): check https://qurancomplex.gov.sa/en/techquran/dev/ | The most promising text source: the Madinah mushaf's text for each riwayah. Prefer the official files over the mirror. |
| KFGQPC fonts site | Warsh font (https://fonts.qurancomplex.gov.sa/wp02/en/?p=1239), a Qaloon font announced | KFGQPC terms | Needed to display the text. |
| QUL (qul.tarteel.ai/resources/quran-script) | **Warsh script, ayah by ayah and word by word** (`qpc-warsh`), JSON / SQLite | QUL terms (unknown) | Word by word = word ids, useful to line up with audio. No Qaloon script seen. |
| QUL mushaf layouts | No Warsh/Qalun page layout seen (the list may load by script: recheck) | | The mushaf pages (page/line layout) are still an open question. |
| Tanzil, Quran.com | Hafs only | | Not usable for the text. |

## Audio (correct recitations)

| Source | What | Licence | Notes |
|---|---|---|---|
| EveryAyah (everyayah.com/recitations_ayat.html) | **Warsh, verse by verse**: Abdul Basit (128 kbps, 47 files missing), Ibrahim Al-Dosary (128 kbps), Yassin Al-Jazaery (64 kbps); ZIP per reciter | unknown | Verse by verse = already cut per ayah: the easiest audio to label. No Qalun there. |
| MP3Quran (mp3quran.net/api/v3) | Free API; per riwayah: **Warsh 13 reciters** (Al-Hussary, Al-Qaria Yassen, Ibrahim Aldosari, Benkirane, …), **Qalun 11** (Al-Hussary, Al-Trabulsi, Addokali, …), more under other turuq (Warsh al-Azraq 2, al-Asbahani 1; Qalun Abi Nasheet 1) | unknown | Whole-surah files: they need cutting per ayah (alignment). The widest choice of reciters, especially for Qalun. |
| QuranicAudio / QUL recitations | AbdulBaset [Warsh]; **Ali al-Huthaify [Qaloon]**, surah by surah (QUL publishes ayah timings for some recitations) | unknown | If QUL has timings for al-Huthaify's Qaloon, it's the first Qalun audio already cut per ayah. |
| Internet Archive | Many Warsh/Qalun recordings and qiraat books | varies | Case by case. |

## Datasets and models others already made (Hugging Face)

| Source | What | Licence | Notes |
|---|---|---|---|
| `benhadjermed/warsh-quran-multi-reciter` (and `warsh_quran_aligned`) | 12,472 Warsh ayah clips, 16 kHz, with text, surah, ayah, reciter (~2.7 GB) | none stated | Ready to train on, if the licence allows; probably built from EveryAyah. |
| `MoneerProject/warsh_quran_audio_*`, `MoneerProject/qaloon_dataset*` | Warsh (from EveryAyah) and **Qalun** datasets, train/test splits | none stated | The only Qalun dataset found besides one reciter (`vdem17/rami-aldhuwaybi-qalun`). |
| `moukal/warsh-recitation-dataset` | Warsh clips with voweled and normalized text | **MIT** | Small (under 10k), but clearly licensed. |
| `Mathani-Ayat/rattil-qaloon-v1…v4`, `rattil-qaloon-tajweed-v2` | **Qalun recognition models**: Whisper fine-tunes (text out, not sounds) | other | Not our approach (Tilawa compares sounds), but proof of interest, maybe a team to talk to, and a baseline to compare with. |
| Quran-Lab (`Quran-Lab/*`, `Muno459/*`) | Hafs models (zipformer, fastconformer, `tajweedformer`, `mfa-quran-hafs` for forced alignment) | per model | No Warsh/Qalun model seen. `mfa-quran-hafs` shows how a Montreal Forced Aligner setup for the Quran looks. |

## Rules (what changes from Hafs): for the phonemizer and the reciters

- No ready-made Warsh/Qalun phonemizer found: quran-transcript and the Quranic Phonemizer are Hafs only.
- «تيسير القراءات», «الباحث القرآني», «مركز تفسير», «جمهرة العلوم» and the Internet Archive host books on the usul and
  farsh of Warsh and Qalun (e.g. «سلسلة تيسير القراءات القرآنية من طريق طيبة النشر» on Qalun, «الجسر المأمون إلى رواية
  قالون»). They're references for writing the rules and for the reciters to point to, not machine-readable data.
- KFGQPC's Warsh/Qalun text already encodes much of the farsh (word differences) and some usul in its spelling and
  marks (e.g. its own marks for tasheel and imala): reading it carefully may give part of the rules for free.

## What this changes in the plan

- **Text: likely solved** (KFGQPC for both, QUL word by word for Warsh), subject to licence.
- **Audio: much more than expected**: Warsh verse by verse from EveryAyah and already packaged on Hugging Face;
  Qalun from MP3Quran (11 reciters), QUL/QuranicAudio (al-Huthaify) and MoneerProject's dataset. The reciters' time
  goes to checking, not to recording from scratch.
- **Licences are now the main open question**: most audio has none stated. Ask the publishers, or keep the public
  model trained only on clearly licensed or consented audio.
- **Still open:** Warsh/Qalun mushaf page layouts; how KFGQPC marks tasheel/imala in its text.

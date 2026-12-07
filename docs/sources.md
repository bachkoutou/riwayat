# Sources for Warsh and Qalun (survey of 2026-12-02)

Found in the Tilawati session, starting from the list of sources an app the user uses credits (KFGQPC fonts,
Tanzil, Quran.com, EveryAyah, QuranicAudio, QUL, the Internet Archive, Tilawa, Quran-Lab, «تيسير القراءات»,
«الباحث القرآني», «مركز تفسير», «جمهرة العلوم», …). **Nothing was downloaded.** Every licence marked "unknown" must
be checked before use (CLAUDE.md), and the reciters have the last word on any text.

## Text (what the reciter should say)

| Source | What | Licence | Notes |
|---|---|---|---|
| King Fahd Complex (KFGQPC), via `github.com/thetruetruth/quran-data-kfgqpc` | Full Unicode Uthmani text for **Warsh** and **Qaloon** (also Shouba, Doori, Soosi, Bazzi, Qumbul), as CSV/JSON/SQL/XML, with each narration's font (Warsh v10) | **None found (2026-12-02)**: KFGQPC's dev pages return 404; the mirror is third-party with no licence. Local use only until written permission | The most promising text source: the Madinah mushaf's text for each riwayah. Prefer the official files over the mirror. **2026-12-03:** the user decided not to ask KFGQPC: used locally and behind the app's login only; a publishable text is an open question for step 8. **Later, 2026-12-03, the user decided:** the text (and the fonts) may be published with credit to KFGQPC; if KFGQPC objects, the user will handle it. |
| KFGQPC fonts site | Warsh font (https://fonts.qurancomplex.gov.sa/wp02/en/?p=1239), a Qaloon font announced | KFGQPC terms | Needed to display the text. |
| QUL (qul.tarteel.ai/resources/quran-script) | **Warsh script, ayah by ayah and word by word** (`qpc-warsh`), JSON / SQLite | **None (2026-12-02)**: its licence tab says "We don't have copyright information for this resource" | Word by word = word ids, useful to line up with audio. No Qaloon script seen. |
| QUL mushaf layouts | No Warsh/Qalun page layout seen (the list may load by script: recheck) | | The mushaf pages (page/line layout) are still an open question. |
| Tanzil, Quran.com | Hafs only | | Not usable for the text. |

## Audio (correct recitations)

| Source | What | Licence | Notes |
|---|---|---|---|
| EveryAyah (everyayah.com/recitations_ayat.html) | **Warsh, verse by verse**: Abdul Basit (128 kbps, 47 files missing), Ibrahim Al-Dosary (128 kbps), Yassin Al-Jazaery (64 kbps); ZIP per reciter | unknown. **The user's decision, 2026-12-06:** used for training (public audio). Downloaded the three `000_versebyverse.zip` (1.98, 2.19 and 0.67 GB) to `data/raw/everyayah-warsh/`, kept as mp3. Each folder's `000_license.html` says use must follow http://www.versebyversequran.com/site/license (its timings ask for a link back): credit EveryAyah / VerseByVerseQuran in any model trained on them | Verse by verse = already cut per ayah: the easiest audio to label. No Qalun there. |
| EveryAyah, **Hafs** verse by verse: Husary (128 kbps), Alafasy (128 kbps), Minshawy murattal (128 kbps) | the same site's terms as the Warsh row (versebyversequran.com/site/license: credit EveryAyah / VerseByVerseQuran). **The user's decision, 2026-12-07:** downloaded for training 3 (Hafs labeled as Hafs, so the model tells the readings apart). A spread sample, not whole Quran: every 4th ayah of Husary and of Alafasy (1,559 each, different ayahs), every 20th of Minshawy (312, held out for testing); 1.1 GB in `data/raw/everyayah-hafs/` | Labels: Tilawa's Hafs reference `ref-v3.json` (from Tilawati's own copy), in `data/raw/tilawa-ref/`. |
| MP3Quran (mp3quran.net/api/v3) | Free API; per riwayah: **Warsh 13 reciters** (Al-Hussary, Al-Qaria Yassen, Ibrahim Aldosari, Benkirane, …), **Qalun 11** (Al-Hussary, Al-Trabulsi, Addokali, …), more under other turuq (Warsh al-Azraq 2, al-Asbahani 1; Qalun Abi Nasheet 1) | unknown | Whole-surah files: they need cutting per ayah (alignment). The widest choice of reciters, especially for Qalun. |
| QuranicAudio / QUL recitations | AbdulBaset [Warsh]; **Ali al-Huthaify [Qaloon]**, surah by surah (QUL publishes ayah timings for some recitations) | unknown | If QUL has timings for al-Huthaify's Qaloon, it's the first Qalun audio already cut per ayah. |
| Internet Archive | Many Warsh/Qalun recordings and qiraat books | varies | Case by case. |
| YouTube, channel «ففروا إلى الله .. مصاحف كاملة» | **Warsh, the whole Quran by Abdelali Anoun (عبدالعلى أعنون)**, one video per juz' (30, about 33 h). Audio only, as YouTube serves it (Opus ~110 kb/s), in `data/raw/youtube-anoun/juzNN.webm`; video ids in `list.tsv` there | **None stated. The user's decision, 2026-12-05:** used for training ("no problem for the rights"), downloaded with yt-dlp (`.venv`) | A new voice (Moroccan) besides EveryAyah's three. Whole juz': they need cutting per ayah (alignment). His reading is Warsh via al-Azraq: **confirmed by the user, 2026-12-05**. Publishing a model trained on it: the user's decision at that step. |
| YouTube, channel «The written Quran» (youtube.com/@ehabkanoo) | **Warsh, the whole Quran by Mohamed Sayed (محمد سايد)**, one video per surah (114, about 27 h), titled «برواية ورش عن نافع من طريق الازرق». Audio in `data/raw/youtube-sayed-warsh/SSS.webm`, ids in `list.tsv` (the playlist leaves surah order after 95: numbered by name) | **None stated. The user's pick, 2026-12-06** | Warsh via al-Azraq, as the titles say. A fourth Warsh voice for training. |
| YouTube, channel «رواية قالون عن نافع المدني» (youtube.com/channel/UC6FIq2QeAssM6It2qpoaXng, ~5300 videos) | **Qalun, the whole Quran by Mahmoud Khalil Al-Husary (محمود خليل الحصري)**, one video per surah (114, about 39 h; the user's playlist had 1–41, the channel has all). Audio only, as YouTube serves it, in `data/raw/youtube-husary-qalun/SSS.webm`; video ids in `list.tsv` there. The channel also has complete Qalun readings by about 14 other reciters (Khaled al-Turki, Mustafa Mitawa, Ali al-Yunsi, al-Dokali, Ahmad Issa al-Masrawi, Ali al-Huthaify, …) Also, recommended by the user: **Ahmad bin Salih Rajab (أحمد بن صالح رجب)**, 114 surahs, about 26 h, in `data/raw/youtube-rajab-qalun/`; **Ibrahim Shehata Al-Maghribi (إبراهيم شحاته المغربي)**, 114 surahs, about 28 h, in `data/raw/youtube-maghribi-qalun/` (playlists not in surah order: each video's surah is read from its title) | **None stated. The user's offer, 2026-12-06** ("in case we can enhance the model we have this recitation"), on the same footing as Anoun's | **The whole channel is Qalun 'an Nafi' (the user, 2026-12-06).** Each video's description states the reciter's choices for the whole reading: Al-Husary, Rajab and Al-Maghribi all read «بقصر المنفصل وسكون ميم الجمع» (munfasil short, mim al-jam' without sila); the targets must follow each reciter's. |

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

## Models and code we build on (checked 2026-12-02)

| Source | What | Licence | Notes |
|---|---|---|---|
| Tilawa (github.com/yazinsai/tilawa) | Engine (`@tilawa/core`), v2 models, training and export scripts (`modal/v2_student_*.py`) | Code MIT; v2 weights CC BY 4.0 (plus their training data's credits, NOTICE.md) | Only int8 ONNX weights are published for v2 (release `models-v2`); no fp32 or PyTorch checkpoint. See `docs/reports/2026-12-02-step0-spike.md` §1 |
| quran-transcript (github.com/obadx/quran-transcript) | Hafs phonemizer behind `ref-v3` | MIT | `rewaya: hafs` only |
| k2-fsa icefall | Zipformer2 architecture and recipe | Apache-2.0 | |
| EveryAyah Warsh al-Fatiha (3 reciters) | Spike test audio (step 0 only, not training) | unknown | Local use only |

## Decision of 2026-12-03: no outreach

The user decided not to contact Tilawa's author or KFGQPC (hard to reach). Consequences:

- **Weights:** we rebuild a trainable checkpoint from the published int8 v2 model ourselves (step 0 task 0.6, before
  the first training run). The CC BY 4.0 licence already allows fine-tuning; only the starting precision is at stake.
- **Text:** KFGQPC's Warsh and Qaloon text stays local, and is shown only to the invited reciters behind the app's
  login. Publishing a reference or a model built from it needs, by step 8, either a text with a clear licence or our
  own text checked word by word by the reciters.

## Qalun recordings for the app (survey of 2026-12-03, nothing downloaded)

For the Qalun check screen (docs/specs/2026-12-03-qalun-in-the-app.md §2, item 4). Sample passages: 1:1–7, 2:1–10,
20:1–8, 23:1–6, 53:1–10, 76:1–5.

| Source | What | Size | Licence | Fit |
|---|---|---|---|---|
| `vdem17/rami-aldhuwaybi-qalun` (Hugging Face) | One reciter (Rami al-Dhuwaybi), **whole surahs**, 51 files; has surahs 1, 23, 53, not 2, 20, 76 | 500 MB in all; the three useful: 1.7 + 21.6 + 7.8 ≈ **31 MB** | none stated | 3 of 7 passages; needs cutting per ayah (the aligner, step 4), or playing from the surah's start |
| QUL «Ali al-Huthaify [Qaloon]» (qul.tarteel.ai/resources/recitation/ali-al-huthaify-qaloon) | Surah files with **ayah timings** (JSON 1.5 KB; SQLite) | audio sizes not shown | "Not yet confirmed" | All passages, cut by the timings; **the download needs a free QUL account** (created by the user) |
| `MoneerProject/qaloon_dataset` (Hugging Face) | 6,057 ayah clips with text, no reciter or ayah number | 9.5 GB | none stated | Too big for the app; for training (step 7), after its licence |
| `MoneerProject/qaloon_dataset_test` | 1,388 clips, same shape | 1.0 GB | none stated | Same |

## The project page and the app's look (2026-12-03)

| Source | What | Licence | Use |
|---|---|---|---|
| Amiri Quran (copied from Tilawati's `site/fonts`) | The Quran font of the project page and the logo's «ر» | SIL Open Font License (`site/fonts/OFL-Amiri-Quran.txt`) | `site/` |
| IBM Plex Sans Arabic (copied from Tilawati's `site/fonts`) | The page's text font | SIL Open Font License (`site/fonts/OFL-IBM-Plex-Sans-Arabic.txt`) | `site/` |
| KFGQPC Warsh and Qalun fonts (`warsh/font/warsh.10.woff2` 90,700 bytes, `qaloon/font/qaloon.10.woff2` 91,112 bytes, from `github.com/thetruetruth/quran-data-kfgqpc` at commit 281dbbe, the same as the text) | The mushaf text of each riwayah in the review app, as in the printed Madinah mushaf | **None stated** (same as the text). Downloaded with the user's yes, 2026-12-03 | `data/raw/kfgqpc/fonts/` (git-ignored), copied by `tools/app_content.py` to the app's content: shown only behind the login, never on the public page or in git. They lack ٴ, ں (our green line) and ٱ, ۚ (Hafs): those keep the system font |
| Scheherazade New 4.500 by SIL (`github.com/silnrsi/font-scheherazade`, release zip 2,996,290 bytes, SHA-512 checked; downloaded with the user's yes, 2026-12-03) | The app's eastern Quran font (default in Settings), also for the green line and Hafs forms: draws every Quran character the app shows | SIL Open Font License (`app/public/fonts/OFL-Scheherazade-New.txt`) | Regular weight only: `app/public/fonts/scheherazade-new-regular.woff2` (124,783 bytes); the zip stays in `data/raw/scheherazade/` (git-ignored) |

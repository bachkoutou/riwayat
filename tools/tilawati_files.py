"""Write the Warsh (or Qalun) files Tilawati reads (docs/specs/2026-12-03-tilawati-warsh-experimental.md).

Usage: python3 -I tools/tilawati_files.py TEXT_JSON INVENTORY_JSON TILAWA_REF_JSON OUT_DIR [--mushaf=qaloon]

For Qalun (Tilawati's third mushaf), the same files from the KFGQPC Qaloon text, with reference-qalun.json.

Writes, in Tilawati's own shapes (its public/quran.json, quran-text.txt, mushaf.json, and a ref-v3 reference):
  quran.json            the KFGQPC Warsh text, Madani numbering, one entry per reference ayah
  quran-text.txt        the same text, one ayah a line
  mushaf.json           the first ayah of each of the 604 pages and 30 juz of the Madinah Warsh mushaf, and of each
                        eighth of a hizb it marks (۞)
  field.json            the surahs' names, their ayah counts and each ayah's word count
  reference-warsh.json  our reference, for today's model (tools/build_reference.py --all --tilawa --engine-basmala)

The text shown and the reference come from the same words, so the engine's word positions and the words on screen
always agree. Today's engine reads the basmala from 1:1: al-Fatiha has it as 1:1 and its ayahs move by one (as in
Hafs). Every rule in the reference is a draft awaiting the reciters. Text: KFGQPC, credited (docs/sources.md).
"""
import bisect
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_reference import build as build_reference  # noqa: E402

# The pages whose text Tilawati has at hand before the whole text loads: the same page numbers as its Hafs file
# (al-Fatiha and the start of al-Baqara, Maryam and Taha, an-Najm to al-Waqi'a, and the last pages).
PRELOADED_PAGES = [*range(1, 7), *range(309, 319), *range(527, 537), *range(591, 605)]

MARKS = re.compile("[ؐ-ًؚ-ٰٟۖ-ࣰۭ-ࣿ]")


def clean(text: str) -> str:
    """The text without vowels or marks, as Tilawati's text_clean."""
    return re.sub(r"\s+", " ", MARKS.sub("", text)).strip()


def _page(row) -> int:
    return int(str(row["page"]).split("-")[0])  # «85-86»: an ayah over two pages starts on the first


# Tilawati's name for each riwayah (its reference file is reference-<name>.json).
TILAWATI_NAME = {"warsh": "warsh", "qaloon": "qalun"}
TEXT_NAME = {"warsh": "Warsh", "qaloon": "Qaloon"}


def build(warsh_path, inventory_path, tilawa_ref_path, *, mushaf="warsh", taqlil=False) -> dict:
    """taqlil: the reference keeps taqlil (E), for training the taqlil model; the app's files stay without it."""
    ref = build_reference(warsh_path, inventory_path, tilawa_ref_path, sample=False, tilawa_inventory=True,
                          engine_basmala=True, mushaf=mushaf, taqlil=taqlil)
    with open(warsh_path, encoding="utf-8") as f:
        rows = {(r["sura_no"], r["aya_no"]): r for r in json.load(f)}
    basmala = " ".join(ref["ayahs"][0]["w"])
    quran, place, athman = [], [], []
    for a in ref["ayahs"]:
        s, n = a["s"], a["a"]
        # al-Fatiha's ayahs moved by one for the basmala: its text row is the one before.
        row = rows[(1, max(n - 1, 1))] if s == 1 else rows[(s, n)]
        text = " ".join(a["w"])
        if n == 1 and s not in (1, 9):
            text = f"{basmala} {text}"  # as Tilawati's quran.json, which carries the basmala on each first ayah
        quran.append({"surah": s, "ayah": n, "text_uthmani": text, "text_clean": clean(text),
                      "surah_name": "سُورَةُ " + row["sura_name_ar"].strip(), "surah_name_en": row["sura_name_en"].strip()})
        place.append((_page(row), int(row["jozz"])))
        if "\u06de" in row["aya_text"] and not (s == 1 and n == 1):
            athman.append(len(quran) - 1)  # ۞: an eighth of a hizb starts in this ayah
    first = lambda values, v: bisect.bisect_left(values, v)  # noqa: E731
    pages = [p for p, _ in place]
    juz = [j for _, j in place]
    pages_and_juz = {
        "source": f"KFGQPC {TEXT_NAME[mushaf]} v10 (page and juz of each ayah)",
        "pages": [first(pages, p) for p in range(1, 605)],
        "juz": [first(juz, j) for j in range(1, 31)],
        # The first ayah of each eighth of a hizb (thumn) the mushaf marks (۞), and of each juz' (Warsh and Qalun are
        # read by athman). Eighths that start a surah are unmarked in the text: not listed.
        "athman": sorted(set(athman) | {first(juz, j) for j in range(1, 31)}),
        "verses": {f"{v['surah']}:{v['ayah']}": v["text_uthmani"] for v, (p, _) in zip(quran, place)
                   if p in PRELOADED_PAGES},
    }
    names = {}
    for v in quran:
        names.setdefault(v["surah"], (v["surah_name_en"], v["surah_name"].removeprefix("سُورَةُ ")))
    counts = [0] * 114
    for v in quran:
        counts[v["surah"] - 1] = max(counts[v["surah"] - 1], v["ayah"])
    field = {"names": [names[s][0] for s in range(1, 115)], "namesAr": [names[s][1] for s in range(1, 115)],
             "ayahs": counts, "words": [len(a["w"]) for a in ref["ayahs"]]}
    return {"quran.json": quran, "quran-text.txt": "\n".join(v["text_uthmani"] for v in quran),
            "mushaf.json": pages_and_juz, "field.json": field, f"reference-{TILAWATI_NAME[mushaf]}.json": ref}


def main(warsh_path, inventory_path, tilawa_ref_path, out_dir, mushaf="warsh", taqlil=False):
    files = build(warsh_path, inventory_path, tilawa_ref_path, mushaf=mushaf, taqlil=taqlil)
    os.makedirs(out_dir, exist_ok=True)
    for name, data in files.items():
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            if isinstance(data, str):
                f.write(data)
            else:
                json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(files['quran.json'])} ayahs -> {out_dir}: {', '.join(files)}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(*args[:4], mushaf=next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--mushaf=")), "warsh"),
         taqlil="--taqlil" in sys.argv)

"""Write the sound inventory riwayat-warsh-v0: Tilawa's tilawa-atomic-v3 (MIT, from @tilawa/core's ref-v3.json),
ids unchanged, then the new Warsh sounds. Each new sound has examples, the nearest of Tilawa's sounds (used when
today's model is run with a Warsh reference, task 1.11) and a status: draft until the reciters confirm it.

Usage: python3 -I tools/make_inventory.py TILAWA_REF_JSON OUT_JSON
"""
import json
import sys

NEW = [
    {"symbol": "e", "char": "e", "category": "short_vowel", "nearest": "a",
     "meaning": "Short vowel with imala or taqlil (one sound for both, for now)",
     "examples": ["2:7 أَبْصٰ۪رِهِمْ (اَبْصَ۪ـ)", "20:9 ر۪ء۪ا (the ra)"]},
    {"symbol": "ee", "char": "E", "category": "long_vowel", "nearest": "A",
     "meaning": "Long vowel with imala or taqlil (one sound for both, for now)",
     "examples": ["20:8 مُوس۪ىٰٓ", "2:15 بِالْهُد۪ىٰ", "20:9 اَ۬لنّ۪ارِ"]},
    {"symbol": "tasheel", "char": "ٴ", "category": "consonant", "nearest": "ء",
     "meaning": "Softened hamza (tasheel bayna bayna); Tilawa folds it into the hamza (41:44)",
     "examples": ["2:5 ءَٰا۬نذَرْتَهُمْ (Qalun)", "2:30 هَٰٓؤُلَآءِ ان", "2:12 اُ۬لسُّفَهَآءُ اَ۬لَآ"]},
]


def main(ref_path, out_path):
    with open(ref_path, encoding="utf-8") as f:
        tilawa = json.load(f)["inventory"]
    vocab = [dict(v) for v in tilawa["vocab"]]
    for n in NEW:
        vocab.append({"id": len(vocab), **n, "status": "draft"})
    out = {
        "id": "riwayat-warsh-v0",
        "size": len(vocab),
        "extends": {"id": tilawa["id"], "size": tilawa["size"],
                    "credit": "Tilawa (@tilawa/core, MIT); its reference is built with quran-transcript (MIT)"},
        "vocab": vocab,
        "compact_tokens": tilawa["compact_tokens"] + "".join(n["char"] for n in NEW),
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(out["size"], "tokens ->", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:3])

"""Compare our phonemizer (Hafs mode, KFGQPC Hafs text) with Tilawa's ref-v3 (quran-transcript, Tanzil text), word by word.

Usage: python3 -I tools/hafs_check.py REF_V3 HAFS_JSON [--all] [--show N]
Without --all, only the step 1 sample passages (Hafs numbering). Prints the match rate and the first N differences.
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phonemizer.core import ayah_sounds  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402

SAMPLE = [(1, 1, 7), (2, 1, 33), (20, 1, 25), (23, 1, 12), (53, 1, 19), (76, 1, 10)]


def main():
    args = sys.argv[1:]
    ref_path, hafs_path = args[0], args[1]
    show = int(args[args.index("--show") + 1]) if "--show" in args else 40
    ref = {(a["s"], a["a"]): a for a in json.load(open(ref_path, encoding="utf-8"))["ayahs"]}
    hafs = load_kfgqpc(hafs_path)
    keys = sorted(ref) if "--all" in args else [(s, a) for s, f, t in SAMPLE for a in range(f, t + 1)]
    words = same = 0
    count_mismatch = []
    diffs = []
    kinds = Counter()
    for k in keys:
        r = ref[k]
        expected = r["p"].split("|")
        ours = ayah_sounds(hafs[k].words, mushaf="hafs")
        if len(ours) != len(expected):
            count_mismatch.append(k)
            continue
        for w, e, o in zip(hafs[k].words, expected, ours):
            words += 1
            if e == o:
                same += 1
            else:
                diffs.append((k, w, e, o))
    print(f"ayahs: {len(keys)}, word counts differ (Tanzil vs KFGQPC split): {len(count_mismatch)} {count_mismatch[:10]}")
    print(f"words compared: {words}, same: {same} ({100 * same / max(words, 1):.1f}%)")
    for k, w, e, o in diffs[:show]:
        print(f"  {k[0]}:{k[1]}  {w:20} ref={e:18} ours={o}")


if __name__ == "__main__":
    main()

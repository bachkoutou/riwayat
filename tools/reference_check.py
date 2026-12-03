"""Compare our ref-v3 entries (Hafs mode, KFGQPC Hafs text) with Tilawa's ref-v3, field by field, on the ayahs whose
sounds `p` already match (so positions line up).

Usage: python3 -I tools/reference_check.py REF_V3 HAFS_JSON [--show N]
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phonemizer.reference import ayah_entry  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402


def main():
    args = sys.argv[1:]
    show = int(args[args.index("--show") + 1]) if "--show" in args else 5
    ref = json.load(open(args[0], encoding="utf-8"))["ayahs"]
    hafs = load_kfgqpc(args[1])
    same, total, diffs = Counter(), 0, {}
    for r in ref:
        k = (r["s"], r["a"])
        ours = ayah_entry(*k, hafs[k].words, mushaf="hafs")
        if ours["p"] != r["p"]:
            continue
        total += 1
        for f in ("o", "gem", "madd", "waqf", "wm", "iso", "we"):
            a = ours["aux"][f] if f in ("gem", "madd") else ours[f]
            b = r["aux"][f] if f in ("gem", "madd") else r[f]
            if f in ("waqf", "iso"):
                b = [x[:1] for x in b]  # ours gives one form; Tilawa may list more
            if a == b:
                same[f] += 1
            else:
                diffs.setdefault(f, []).append((k, r["p"], b, a))
    print(f"ayahs with the same sounds: {total}")
    for f in ("o", "gem", "madd", "waqf", "wm", "iso", "we"):
        print(f"  {f:5} same in {same[f]} ({100 * same[f] / max(total, 1):.1f}%)")
    for f, d in diffs.items():
        for k, p, b, a in d[:show]:
            if f in ("gem", "madd"):
                where = [i for i in range(len(p)) if a[i] != b[i]]
                print(f"  {f} {k[0]}:{k[1]} " + "; ".join(f"..{p[max(0, i - 4):i]}[{p[i]}]{p[i + 1:i + 4]}.. ref={b[i]} ours={a[i]}" for i in where[:3]))
            elif isinstance(a, list):
                print(f"  {f} {k[0]}:{k[1]} " + "; ".join(f"#{i} ref={x} ours={y}" for i, (x, y) in enumerate(zip(b, a)) if x != y))
            else:
                print(f"  {f} {k[0]}:{k[1]} ref={b} ours={a}"[:300])


if __name__ == "__main__":
    main()

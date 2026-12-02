"""Compare ayah counts per surah: Hafs (Tilawa ref-v3) vs KFGQPC Warsh and Qaloon.

Usage: python3 -I ayah_counts.py REF_V3_JSON WARSH_JSON QALOON_JSON
"""
import json
import sys
from collections import Counter

ref, warsh, qaloon = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:4])
hafs = Counter(a["s"] for a in ref["ayahs"])
w = Counter(r["sura_no"] for r in warsh)
q = Counter(r["sura_no"] for r in qaloon)
print(f"totals: hafs {sum(hafs.values())}, warsh {sum(w.values())}, qaloon {sum(q.values())}")
print("surah | hafs | warsh | qaloon")
diff = 0
for s in range(1, 115):
    if not (hafs[s] == w[s] == q[s]):
        diff += 1
        print(f"{s} | {hafs[s]} | {w[s]} | {q[s]}")
print(f"surahs that differ: {diff}")
same_text = sum(1 for a, b in zip(warsh, qaloon) if a["aya_text"] == b["aya_text"])
print(f"ayahs with identical Warsh/Qaloon text (same numbering): {same_text} of {len(warsh)}")

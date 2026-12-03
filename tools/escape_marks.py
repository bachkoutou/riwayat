"""Rewrite invisible Arabic marks in Python source files as \\uXXXX escapes, so the code shows what it means.

Usage: python3 -I tools/escape_marks.py FILE...   (only inside string literals: marks never occur elsewhere in code)
Base letters (visible) are kept as they are.
"""
import sys
import unicodedata

for path in sys.argv[1:]:
    src = open(path, encoding="utf-8").read()
    out = []
    for ch in src:
        cat = unicodedata.category(ch)
        if ord(ch) > 0x7F and (cat.startswith("M") or cat in ("Cf", "Lm") or ch in "ٰـ"):
            out.append(f"\\u{ord(ch):04X}")
        else:
            out.append(ch)
    new = "".join(out)
    if new != src:
        open(path, "w", encoding="utf-8").write(new)
        print("escaped", path)

"""Make Arabic examples readable again in comments and docstrings (\\uXXXX -> the character); code strings keep
their escapes, so the code still shows exactly which mark it means.

Usage: python3 -I tools/readable_comments.py FILE...
"""
import io
import re
import sys
import tokenize

ESC = re.compile(r"\\u([0-9A-Fa-f]{4})")

for path in sys.argv[1:]:
    src = open(path, encoding="utf-8").read()
    lines = src.splitlines(keepends=True)
    edits = []  # (start, end, new text)
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        is_doc = tok.type == tokenize.STRING and tok.string.startswith(('"""', "'''"))
        if tok.type == tokenize.COMMENT or is_doc:
            new = ESC.sub(lambda m: chr(int(m.group(1), 16)), tok.string)
            if new != tok.string:
                edits.append((tok.start, tok.end, new))
    for (sl, sc), (el, ec), new in reversed(edits):
        first, last = lines[sl - 1], lines[el - 1]
        merged = first[:sc] + new + last[ec:]
        lines[sl - 1:el] = [merged]
    out = "".join(lines)
    if out != src:
        open(path, "w", encoding="utf-8").write(out)
        print("readable", path, len(edits))

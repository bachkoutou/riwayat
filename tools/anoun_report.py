"""Anoun's juz' cut into ayahs (docs/plans/2026-12-05-cut-per-ayah.md): a summary, and a page to listen to the
ayahs set aside to check, with their Warsh text and why. Local only.

Usage: python3 -I tools/anoun_report.py [WORK_DIR]   (default data/work/anoun; writes WORK_DIR/review.html)
"""
import csv
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_manifests(work):
    rows = []
    for name in sorted(os.listdir(work)):
        path = os.path.join(work, name, "manifest.tsv")
        if not (name.startswith("juz") and os.path.isfile(path)):
            continue
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                rows.append({**r, "juz": int(name[3:]), "seconds": float(r["seconds"])})
    return rows


RANK = {"ok": 0, "repeat": 1, "check": 2}


def best(rows):
    """Each ayah once: a recording's juz' may end past the mushaf's, so an ayah can be cut from two; keep the better."""
    chosen = {}
    for r in rows:
        if r["ayah"] not in chosen or RANK[r["status"]] < RANK[chosen[r["ayah"]]["status"]]:
            chosen[r["ayah"]] = r
    return [r for r in rows if chosen[r["ayah"]] is r]


def hours(rows):
    return sum(r["seconds"] for r in rows) / 3600


def summary(rows):
    out = []
    for juz in sorted({r["juz"] for r in rows}):
        mine = [r for r in rows if r["juz"] == juz]
        ok = sum(r["status"] == "ok" for r in mine)
        rep = sum(r["status"] == "repeat" for r in mine)
        out.append(f"juz {juz:02d}: {ok} ok" + (f", {rep} repeat" if rep else "") + f" of {len(mine)}")
    ok = [r for r in rows if r["status"] == "ok"]
    rep = [r for r in rows if r["status"] == "repeat"]
    out.append(f"ok: {len(ok)} of {len(rows)} ayahs, {hours(ok):.2f} h")
    out.append(f"repeat (he goes back over words): {len(rep)} ayahs, {hours(rep):.2f} h")
    reasons = {}
    for r in rows:
        if r["status"] == "check":
            for why in r["reason"].split("; "):
                kind = re.sub(r"\d+(\.\d+)?", "N", why.split(":")[0])
                reasons[kind] = reasons.get(kind, 0) + 1
    out += [f"  {n} × {k}" for k, n in sorted(reasons.items(), key=lambda x: -x[1])]
    return "\n".join(out)


def clip(r):
    s, a = (int(x) for x in r["ayah"].split(":"))
    return f"juz{r['juz']:02d}/{s:03d}{a:03d}.wav"


def review_page(rows, texts):
    items = []
    for r in rows:
        if r["status"] != "check":
            continue
        items.append(
            f'<li><p><b>{html.escape(r["ayah"])}</b> (juz {r["juz"]}, {r["seconds"]:.1f} s): {html.escape(r["reason"])}</p>'
            f'<p lang="ar" dir="rtl" class="t">{html.escape(texts.get(r["ayah"], ""))}</p>'
            f'<audio controls preload="none" src="{clip(r)}"></audio></li>'
        )
    return (
        '<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Anoun: ayahs to check</title>'
        "<style>body{font:15px system-ui;max-width:820px;margin:2em auto;padding:0 1em}li{margin:1.2em 0}"
        ".t{font-size:22px;font-family:serif}</style>"
        f"<h1>Anoun: ayahs to check ({len(items)})</h1><ol>{''.join(items)}</ol></html>\n"
    )


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "work", "anoun")
    rows = best(read_manifests(work))
    with open(os.path.join(ROOT, "out", "tilawati-warsh", "mushaf.json"), encoding="utf-8") as f:
        texts = json.load(f)["verses"]
    with open(os.path.join(work, "review.html"), "w", encoding="utf-8") as f:
        f.write(review_page(rows, texts))
    print(summary(rows))
    print(f"review page: {os.path.join(work, 'review.html')}")


if __name__ == "__main__":
    main()

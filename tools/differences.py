"""Write the list of differences for the experts: each word of the sample where Hafs, Warsh and Qalun differ, with
each form and an empty column for the riwayat that read it.

Usage: python3 -I tools/differences.py HAFS_JSON WARSH_JSON QALOON_JSON OUT_CSV OUT_HTML

How: each surah of the sample is read as one continuous passage in each text (so stopping forms at ayah ends,
which fall in different places, don't show as differences); the words are lined up across the texts by their
letters (no marks, hamza forms or alifs, so «ملك» and «مالك» line up); a pair differs when its sounds differ.
Qalun's sounds are a DRAFT: Qalun's own text read with the rules written for Warsh's text (no Qalun rules yet).
"""
import csv
import difflib
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phonemizer.core import ayah_detail  # noqa: E402
from phonemizer.text import letters, load_kfgqpc  # noqa: E402
from review_sheet import readable  # noqa: E402

# Warsh (Madani) ranges; the Hafs side takes the whole surah and is lined up.
SAMPLE = [(1, 1, 7), (2, 1, 32), (20, 1, 24), (23, 1, 11), (53, 1, 18), (76, 1, 10)]
RIWAYAT = ["حفص", "ورش", "قالون"]


def key(word: str) -> str:
    k = letters(word)
    for a, b in (("ؤ", "و"), ("ئ", "ي"), ("ے", "ي"), ("ى", "ي")):
        k = k.replace(a, b)
    return "".join(ch for ch in k if ch not in "اأإآٱءـ")


def surah_words(ayahs, s, mushaf):
    """[(ref "s:a:w", text, sounds, rules)] for a whole surah read as one passage."""
    refs, words = [], []
    for (ss, a), ay in sorted(ayahs.items()):
        if ss == s:
            for w, t in enumerate(ay.words, start=1):
                refs.append(f"{s}:{a}:{w}")
                words.append(t)
    detail = ayah_detail(words, mushaf=mushaf)
    return [(r, d["word"], d["sounds"], d["rules"]) for r, d in zip(refs, detail)]


def align(a, b):
    """Pairs (i, j) of words lined up by letters; unmatched words pair with None."""
    sm = difflib.SequenceMatcher(a=[key(x[1]) for x in a], b=[key(x[1]) for x in b], autojunk=False)
    pairs = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            pairs += list(zip(range(i1, i2), range(j1, j2)))
        else:
            pairs += [(i, None) for i in range(i1, i2)] + [(None, j) for j in range(j1, j2)]
    return pairs


def in_sample(ref):
    s, a, _ = map(int, ref.split(":"))
    return any(s == ss and a0 <= a <= a1 for ss, a0, a1 in SAMPLE)


def main(hafs_path, warsh_path, qaloon_path, out_csv, out_html):
    texts = {"hafs": load_kfgqpc(hafs_path), "warsh": load_kfgqpc(warsh_path), "qaloon": load_kfgqpc(qaloon_path)}
    rows = collect(texts)
    write_csv(rows, out_csv)
    write_html(rows, out_html)
    print(f"{len(rows)} differences -> {out_csv}, {out_html}")


def collect(texts):
    """Each Warsh word of the sample whose sounds differ across the three texts (or that one text lacks):
    [{"hafs": (ref, text, sounds, rules) or None, "warsh": ..., "qaloon": ...}]."""
    rows = []
    for s, _, _ in SAMPLE:
        h = surah_words(texts["hafs"], s, "hafs")
        w = surah_words(texts["warsh"], s, "warsh")
        q = surah_words(texts["qaloon"], s, "warsh")
        hw = {j: i for i, j in align(h, w) if j is not None}
        qw = {j: i for i, j in align(q, w) if j is not None}
        for j, wd in enumerate(w):
            if not in_sample(wd[0]):
                continue
            hd = h[hw[j]] if hw.get(j) is not None else None
            qd = q[qw[j]] if qw.get(j) is not None else None
            forms = {"hafs": hd, "warsh": wd, "qaloon": qd}
            sounds = {k: v[2] for k, v in forms.items() if v}
            if len(set(sounds.values())) > 1 or len(sounds) < 3:
                rows.append(forms)
    return rows


def distinct_forms(forms):
    """The different sounds, each with the texts (riwayat) it came from."""
    out = {}
    for name, v in forms.items():
        if v:
            out.setdefault(v[2], []).append((name, v))
    return out


LABEL = {"hafs": "حفص", "warsh": "ورش", "qaloon": "قالون"}


def write_csv(rows, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        out = csv.writer(f)
        out.writerow(["رقم", "موضع ورش", "موضع حفص", "الكلمة (حسب النص)", "النطق", "رمز النطق",
                      "مأخوذ من نص", "القواعد (آلي)", "الروايات التي تقرأ بهذا الوجه (للخبراء)", "ملاحظة"])
        for n, forms in enumerate(rows, start=1):
            for sound, srcs in distinct_forms(forms).items():
                texts = " / ".join(sorted({v[1] for _, v in srcs}))
                rules = " ".join(sorted({r for _, v in srcs for r in v[3]}))
                out.writerow([n, forms["warsh"][0], forms["hafs"][0] if forms["hafs"] else "", texts, readable(sound),
                              sound, "، ".join(LABEL[k] for k, _ in srcs), rules, "", ""])


def write_html(rows, path):
    items = []
    for n, forms in enumerate(rows, start=1):
        lines = []
        for sound, srcs in distinct_forms(forms).items():
            texts = " / ".join(sorted({v[1] for _, v in srcs}))
            lines.append(f"<tr><td class='t'>{html.escape(texts)}</td><td class='s'>{html.escape(readable(sound))}</td>"
                         f"<td>{'، '.join(LABEL[k] for k, _ in srcs)}</td><td class='fill'></td></tr>")
        href = forms["hafs"][0] if forms["hafs"] else "—"
        items.append(f"<section><h3>{n}. ورش {forms['warsh'][0]} · حفص {href}</h3><table>"
                     f"<tr><th>الكلمة</th><th>النطق</th><th>من نص</th><th>الروايات (للخبراء)</th></tr>{''.join(lines)}</table></section>")
    page = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>قائمة الفروق: حفص وورش وقالون (عينة)</title>
<style>body{{font-family:system-ui,"Geeza Pro",sans-serif;max-width:46rem;margin:auto;padding:1rem;line-height:1.7}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:.3rem .5rem}}.t,.s{{font-size:1.4rem}}
.s{{color:#0b5d3b}}.fill{{min-width:8rem}}.note{{background:#fff6df;padding:.7rem 1rem;border-radius:.5rem}}</style></head><body>
<h1>قائمة الفروق بين الروايات (عينة)</h1>
<div class="note"><p>لكل كلمة تختلف بين النصوص: كل وجه بنطقه، ومن أي نص أُخذ. <b>المطلوب من الخبراء</b>: أن تكتبوا في العمود الأخير
الروايات التي تقرأ بهذا الوجه، من هذه القائمة: {"، ".join(RIWAYAT)} (ويمكن إضافة غيرها).</p>
<p>هذه مسودة آلية: نطق قالون مأخوذ من نص قالون بقواعد ورش (لم تُكتب قواعد قالون بعد)، وقد يكون فيها أخطاء: صحّحوها.</p></div>
{''.join(items)}</body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)


if __name__ == "__main__":
    main(*sys.argv[1:6])

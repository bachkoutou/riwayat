"""Write the reciters' review sheet: one static HTML page (Arabic first, works on a phone, no server).

Usage: python3 -I tools/review_sheet.py WARSH_JSON RULES_TOML OUT_HTML

For each ayah of the step 1 sample: each word, how the phonemizer reads it (shown as vowelled Arabic letters), the
rules applied, and a place for the reciter's verdict. Answers are kept only in the reciter's own browser
(localStorage) until they press "copy my answers" and send the text themselves. Nothing is sent anywhere.
"""
import html
import json
import os
import sys
import tomllib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phonemizer.core import IMALA_LONG, IMALA_SHORT, TASHEEL, ayah_detail  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402

SAMPLE = [(1, 1, 7, "الفاتحة"), (2, 1, 32, "البقرة"), (20, 1, 24, "طه"), (23, 1, 11, "المؤمنون"),
          (53, 1, 18, "النجم"), (76, 1, 10, "الإنسان")]

FATHA, DAMMA, KASRA, SUKUN = chr(0x064E), chr(0x064F), chr(0x0650), chr(0x0652)
LOW_DOT = chr(0x06EA)
SHORT_MARK = {"a": FATHA, "i": KASRA, "u": DAMMA, IMALA_SHORT: FATHA + LOW_DOT}
LONG_LETTER = {"A": FATHA + "ا", "I": KASRA + "ي", "U": DAMMA + "و", IMALA_LONG: FATHA + LOW_DOT + "ا"}


SHADDA = chr(0x0651)


MADDA = chr(0x0653)


def readable(sounds: str, gem=(), madd=()) -> str:
    """Our sound notation as vowelled Arabic letters, for the reciters: «مUسE» → «مُوسَ۪ا». `gem` lists the
    positions of doubled consonants (the phonemizer's gem row), shown with a shadda; `madd` the positions of long
    vowels held longer than two counts, shown with a madda sign."""
    out = []
    for i, ch in enumerate(sounds):
        nxt = sounds[i + 1] if i + 1 < len(sounds) else ""
        if i in gem and ch not in SHORT_MARK and ch not in LONG_LETTER:
            out.append(ch + SHADDA)
            if nxt not in SHORT_MARK and nxt not in LONG_LETTER:
                out.append(SUKUN)
        elif ch in SHORT_MARK:
            out.append(SHORT_MARK[ch])
        elif ch in LONG_LETTER:
            out.append(LONG_LETTER[ch] + (MADDA if i in madd else ""))
        else:
            out.append(ch)
            if nxt not in SHORT_MARK and nxt not in LONG_LETTER:
                out.append(SUKUN)
    return "".join(out)


def main(warsh_path, rules_path, out_path):
    ayahs = load_kfgqpc(warsh_path)
    with open(rules_path, "rb") as f:
        rules = tomllib.load(f)["rules"]
    sections = []
    for s, a0, a1, name in SAMPLE:
        rows = []
        for a in range(a0, a1 + 1):
            detail = ayah_detail(ayahs[(s, a)].words, mushaf="warsh")
            words = []
            for w, d in enumerate(detail, start=1):
                wid = f"{s}:{a}:{w}"
                tags = "".join(
                    f'<span class="rule" title="{html.escape(rules[r].get("what_ar", rules[r]["what"]))}">{html.escape(rules[r]["name_ar"])}</span>'
                    for r in d["rules"] if r in rules)
                words.append(f"""
      <div class="word" data-id="{wid}">
        <div class="text">{html.escape(d["word"])}</div>
        <div class="said">{html.escape(readable(d["sounds"], d["gem"]))}</div>
        <div class="code" dir="ltr">{html.escape(d["sounds"])}</div>
        <div class="rules">{tags}</div>
        <div class="verdict">
          <button data-v="ok">صحيح</button><button data-v="wrong">خطأ</button><button data-v="also">وجه آخر</button>
        </div>
        <textarea placeholder="ملاحظة (اختياري)"></textarea>
      </div>""")
            text = html.escape(" ".join(ayahs[(s, a)].words))
            rows.append(f'<section class="ayah"><h3>{name} {a}</h3><p class="mushaf">{text}</p>{"".join(words)}</section>')
        sections.append(f'<h2>{name} ({s}: {a0}–{a1})</h2>' + "".join(rows))
    page = TEMPLATE.replace("{{BODY}}", "".join(sections))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", out_path)


TEMPLATE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>مراجعة النطق: رواية ورش (عينة)</title>
<style>
  body { font-family: system-ui, "Geeza Pro", "Noto Naskh Arabic", sans-serif; margin: 0; padding: 1rem; max-width: 46rem;
         margin-inline: auto; line-height: 1.7; color: #1d1d1f; background: #fbfaf7; }
  h1 { font-size: 1.4rem; } h2 { margin-top: 2rem; border-bottom: 2px solid #d9d3c3; } h3 { font-size: 1rem; color: #6b6150; }
  .note { background: #fff6df; border: 1px solid #ecd9a4; padding: .75rem 1rem; border-radius: .5rem; }
  .mushaf { font-size: 1.5rem; }
  .word { background: #fff; border: 1px solid #e5e0d5; border-radius: .6rem; padding: .6rem .8rem; margin: .5rem 0; }
  .text { font-size: 1.6rem; } .said { font-size: 1.4rem; color: #0b5d3b; }
  .code { font: .8rem ui-monospace, monospace; color: #999; }
  .rule { display: inline-block; font-size: .85rem; background: #eef3ff; border-radius: 1rem; padding: 0 .6rem; margin: .15rem; }
  .verdict button { font: inherit; padding: .35rem .8rem; margin: .2rem; border: 1px solid #ccc; border-radius: .4rem; background: #fafafa; }
  .verdict button.on[data-v=ok] { background: #d8f5e3; border-color: #3a9b63; }
  .verdict button.on[data-v=wrong] { background: #fde0e0; border-color: #c44; }
  .verdict button.on[data-v=also] { background: #e6ecff; border-color: #4a6fd1; }
  textarea { width: 100%; box-sizing: border-box; font: inherit; min-height: 2.2rem; margin-top: .3rem; }
  #bar { position: sticky; bottom: 0; background: #fbfaf7; padding: .6rem 0; border-top: 1px solid #ddd; }
  #bar button { font: inherit; padding: .5rem 1rem; }
</style>
</head>
<body>
<h1>مراجعة النطق: رواية ورش عن نافع (عينة)</h1>
<div class="note">
  <p>هذه <b>مسودة</b> كتبها برنامج: لكل كلمة نطقٌ مقترح والقواعد التي طُبّقت. المرجع في الحكم هو أنتم.</p>
  <p>لكل كلمة: <b>صحيح</b>، أو <b>خطأ</b> (واكتبوا الصواب في الملاحظة)، أو <b>وجه آخر</b> (النطق صحيح ويُقرأ أيضًا بوجه آخر تذكرونه).</p>
  <p>الرموز: <b>۪</b> تحت الحرف = إمالة أو تقليل؛ <b>ٴ</b> = همزة مسهّلة؛ <b>ں</b> = نون مخفاة. </p>
  <p>تبقى إجاباتكم على هذا الجهاز فقط، حتى تضغطوا «نسخ إجاباتي» وترسلوها بأنفسكم. لا يُرسَل شيء تلقائيًا.</p>
</div>
{{BODY}}
<div id="bar"><button id="copy">نسخ إجاباتي</button> <span id="count"></span></div>
<script>
  const KEY = "riwayat-review-warsh-sample-v1";
  const saved = JSON.parse(localStorage.getItem(KEY) || "{}");
  const save = () => { localStorage.setItem(KEY, JSON.stringify(saved)); count(); };
  const count = () => { document.getElementById("count").textContent = Object.keys(saved).length + " كلمة"; };
  for (const w of document.querySelectorAll(".word")) {
    const id = w.dataset.id, s = saved[id] || {};
    const buttons = w.querySelectorAll("button"), note = w.querySelector("textarea");
    const paint = () => buttons.forEach(b => b.classList.toggle("on", b.dataset.v === (saved[id] || {}).v));
    if (s.note) note.value = s.note;
    paint();
    buttons.forEach(b => b.onclick = () => { saved[id] = { ...(saved[id] || {}), v: b.dataset.v }; paint(); save(); });
    note.oninput = () => { saved[id] = { ...(saved[id] || {}), note: note.value }; save(); };
  }
  count();
  const label = { ok: "صحيح", wrong: "خطأ", also: "وجه آخر" };
  document.getElementById("copy").onclick = async () => {
    const lines = Object.entries(saved).map(([id, s]) => `${id} ${label[s.v] || ""} ${s.note || ""}`.trim());
    const text = "مراجعة ورش (عينة)\\n" + lines.join("\\n");
    try { await navigator.clipboard.writeText(text); alert("نُسخت " + lines.length + " إجابة"); }
    catch { prompt("انسخوا النص:", text); }
  };
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main(*sys.argv[1:4])

"""The training set: every Warsh, Qalun and Hafs clip the engine passed (ok, or repeat: he went back over words), as 16 kHz mono FLAC,
with its target sounds in Tilawa's inventory (tilawa-atomic-v3, our reference's `p`), its reciter and split.

Splits: whole reciters are held out for testing (design §4.4: scores on a voice never trained on); of the others, about
2% of the ayahs check the training as it goes (dev), the rest train. Each clip's split is fixed by its name.

Usage: python3 -I train/build_dataset.py OUT_DIR [--taqlil]   (--taqlil: targets keep taqlil, see ref_paths; reads the cut recitations of CUT, data/work/everyayah and the Hafs sample; writes
OUT_DIR/audio/RECITER/SSSAAA.flac and OUT_DIR/manifest.jsonl; resumes: clips already converted are kept)
"""
import csv
import glob
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_RECITERS = {"aljazaery", "hafs_minshawy", "qalun_maghribi"}
# Hafs, verse by verse (EveryAyah), labeled with Tilawa's Hafs reference: what was recited, never Warsh's text. So the
# model keeps hearing a hamza or a madd that is said, and the app can tell a Hafs reading from a Warsh one.
HAFS = {"hafs_husary": "Husary_128kbps", "hafs_alafasy": "Alafasy_128kbps", "hafs_minshawy": "Minshawy_Murattal_128kbps"}
HAFS_DIR = os.path.join(ROOT, "data/raw/everyayah-hafs")
HAFS_REF = os.path.join(ROOT, "data/raw/tilawa-ref/ref-v3.json")
EVERYAYAH = {
    "abdul_basit": "warsh_Abdul_Basit_128kbps",
    "aldosary": "warsh_ibrahim_aldosary_128kbps",
    "aljazaery": "warsh_yassin_al_jazaery_64kbps",
}


def target(ayah, heard):
    """The sounds of a clip of this ayah: the whole ayah, or (heard "1-9,6-17") the words he read, in order, each run
    ending where he stopped in its pausal form."""
    if not heard:
        return ayah["p"]
    offsets = [*ayah["o"], len(ayah["p"]) + 1]
    word = lambda i: ayah["p"][offsets[i - 1]:offsets[i] - 1]  # noqa: E731 (1-based; without its "|")
    runs = [tuple(int(x) for x in r.split("-")) for r in heard.split(",")]
    out = []
    for k, (a, b) in enumerate(runs):
        for i in range(a, b + 1):
            last_of_run = i == b and k < len(runs) - 1
            out.append(ayah["waqf"][i - 1][0] if last_of_run else word(i))
    return "|".join(out)


def split_of(reciter, ayah, test=TEST_RECITERS):
    if reciter in test:
        return "test"
    h = int(hashlib.sha1(f"{reciter}:{ayah}".encode()).hexdigest()[:8], 16)
    return "dev" if h % 50 == 0 else "train"


# Whole recitations cut into ayahs (spike/scripts/cut_juz.mjs, cut_surahs.sh): (manifests, the riwayah recited). Qalun's
# three were cut with Qalun's text (REF=reference-qalun.json); each reads munfasil short and the plural mim without
# silah, as our Qalun reference does.
CUT = {"anoun": ("data/work/anoun/juz*/manifest.tsv", "warsh"), "sayed": ("data/work/sayed/s*/manifest.tsv", "warsh"),
       "qalun_husary": ("data/work/qalun-husary/s*/manifest.tsv", "qalun"),
       "qalun_rajab": ("data/work/qalun-rajab/s*/manifest.tsv", "qalun"),
       "qalun_maghribi": ("data/work/qalun-maghribi/s*/manifest.tsv", "qalun")}
QALUN_REF = os.path.join(ROOT, "out/tilawati-qalun/reference-qalun.json")


def ref_paths(taqlil: bool) -> dict:
    """Each riwayah's reference: the app's (Tilawa's 38 sounds), or with --taqlil the ones keeping taqlil (E), written by
    `tools/tilawati_files.py ... out/taqlil-warsh --taqlil` (and out/taqlil-qalun); Hafs's is Tilawa's either way."""
    d = "taqlil" if taqlil else "tilawati"
    return {"warsh": os.path.join(ROOT, f"out/{d}-warsh/reference-warsh.json"),
            "qalun": os.path.join(ROOT, f"out/{d}-qalun/reference-qalun.json") if taqlil else QALUN_REF, "hafs": HAFS_REF}


def cut_clips(reciter, pattern):
    """A recitation cut into ayahs (folders of SSSAAA.wav and their manifest): each ayah passed ok or repeat, once,
    the clean take before one where he went back."""
    best = {}
    for path in sorted(glob.glob(pattern)):
        for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"):
            if r["status"] in ("ok", "repeat"):
                s, a = r["ayah"].split(":")
                rank = r["status"] != "ok"
                if r["ayah"] not in best or rank < best[r["ayah"]][0]:
                    best[r["ayah"]] = (rank, (reciter, r["ayah"], os.path.join(os.path.dirname(path), f"{int(s):03d}{int(a):03d}.wav"),
                                              float(r["seconds"]), r["heard"] if r["status"] == "repeat" else ""))
    yield from (v for _, v in best.values())


def clips():
    """(reciter, ayah, source audio path, seconds, heard, riwayah) for every clip passed ok or repeat."""
    for reciter, (pattern, riwayah) in CUT.items():
        yield from ((*c, riwayah) for c in cut_clips(reciter, os.path.join(ROOT, pattern)))
    for reciter, folder in EVERYAYAH.items():
        path = os.path.join(ROOT, "data/work/everyayah", f"{reciter}.tsv")
        if not os.path.exists(path):
            continue
        for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"):
            if r["status"] in ("ok", "repeat"):
                yield (reciter, r["ayah"], os.path.join(ROOT, "data/raw/everyayah-warsh", folder, r["file"]),
                       float(r["seconds"]), r["heard"] if r["status"] == "repeat" else "", "warsh")


def hafs_clips(root=HAFS_DIR, reciters=HAFS):
    """(reciter, ayah, source audio path) for every SSSAAA.mp3 of each Hafs reciter present."""
    for reciter, folder in reciters.items():
        for path in sorted(glob.glob(os.path.join(root, folder, "[0-9]" * 6 + ".mp3"))):
            n = os.path.basename(path)[:6]
            yield reciter, f"{int(n[:3])}:{int(n[3:])}", path


def seconds_of(path):
    out = subprocess.run(["/usr/local/bin/ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def main():
    out = sys.argv[1]
    paths = ref_paths("--taqlil" in sys.argv)
    load = lambda p: {f"{x['s']}:{x['a']}": x for x in json.load(open(p, encoding="utf-8"))["ayahs"]}  # noqa: E731
    refs = {"warsh": load(paths["warsh"])}
    for r in ("hafs", "qalun"):
        if os.path.exists(paths[r]):
            refs[r] = load(paths[r])
    every = list(clips())
    if "hafs" in refs:
        every += [(r, a, p, None, "", "hafs") for r, a, p in hafs_clips() if a in refs["hafs"]]
    rows, hours = [], {}
    for reciter, ayah, src, seconds, heard, riwayah in every:
        s, a = (int(x) for x in ayah.split(":"))
        rel = f"audio/{reciter}/{s:03d}{a:03d}.flac"
        dest = os.path.join(out, rel)
        if not os.path.exists(dest):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            subprocess.run(["/usr/local/bin/ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", "-c:a", "flac", dest + ".part.flac"], check=True)
            os.replace(dest + ".part.flac", dest)
        if seconds is None:
            seconds = seconds_of(dest)
        split = split_of(reciter, ayah)
        rows.append({"id": f"{reciter}/{s:03d}{a:03d}", "audio": rel, "seconds": seconds, "reciter": reciter, "ayah": ayah,
                     "split": split, "repeat": bool(heard), "riwayah": riwayah, "target": target(refs[riwayah][ayah], heard)})
        hours[(reciter, split)] = hours.get((reciter, split), 0) + seconds / 3600
    with open(os.path.join(out, "manifest.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for (reciter, split), h in sorted(hours.items()):
        print(f"{reciter:12s} {split:5s} {h:6.2f} h")
    print(f"{len(rows)} clips, {sum(hours.values()):.1f} h; {out}/manifest.jsonl")


if __name__ == "__main__":
    main()

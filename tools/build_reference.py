"""Write a Warsh reference in the shape of Tilawa's ref-v3 (a draft: every rule awaits the reciters).

Usage: python3 -I tools/build_reference.py WARSH_JSON INVENTORY_JSON TILAWA_REF_JSON OUT_JSON [--all] [--tilawa]

  --all      the whole text (default: the step 1 sample)
  --engine-basmala  for today's engine only: it takes the basmala from 1:1, so al-Fatiha gets the basmala (from
             27:30) as 1:1 and its ayahs move by one, as in Hafs. Not for training (Madani count: no basmala ayah).
  --tilawa   use Tilawa's inventory, each new sound replaced by its nearest old one, so today's model can be run
             with it (task 1.11); without it, the inventory riwayat-warsh-v0 (for training)

The KFGQPC text has no licence we could find: the output is for local tests only, not to publish (docs/sources.md).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phonemizer.reference import MADD_CLASSES, ayah_entry  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402
from review_sheet import SAMPLE  # noqa: E402

PROFILE = {"rewaya": "warsh", "tariq": "al-Azraq (draft: the reciters decide)", "status": "draft",
           "madd_monfasel_len": 6, "madd_mottasel_len": 6, "madd_mottasel_waqf": 6, "madd_aared_len": [2, 4, 6],
           "madd_badal_len": [2, 4, 6]}


def to_tilawa(entry: dict, mapping: dict) -> dict:
    """The entry with each new sound replaced by its nearest old one (one character for one: aux rows still fit)."""
    table = str.maketrans(mapping)
    out = dict(entry)
    out["p"] = entry["p"].translate(table)
    out["waqf"] = [[f.translate(table) for f in forms] for forms in entry["waqf"]]
    out["iso"] = [[f.translate(table) for f in forms] for forms in entry["iso"]]
    out["we"] = entry["we"].translate(table)
    return out


def build(warsh_path, inventory_path, tilawa_ref_path, *, sample=True, tilawa_inventory=False,
          engine_basmala=False) -> dict:
    with open(inventory_path, encoding="utf-8") as f:
        ours = json.load(f)
    with open(tilawa_ref_path, encoding="utf-8") as f:
        tilawa = json.load(f)
    ayahs = load_kfgqpc(warsh_path)
    keys = sorted(ayahs) if not sample else [(s, a) for s, a0, a1, _ in SAMPLE for a in range(a0, a1 + 1)]
    entries = [ayah_entry(s, a, ayahs[(s, a)].words, mushaf="warsh") for s, a in keys]
    if engine_basmala:
        for e in entries:
            if e["s"] == 1:
                e["a"] += 1
        basmala = ayah_entry(1, 1, ayahs[(27, 30)].words[-4:], mushaf="warsh")
        entries.insert(next(i for i, e in enumerate(entries) if e["s"] == 1), basmala)
    if tilawa_inventory:
        old = ours["extends"]["size"]
        mapping = {v["char"]: v["nearest"] for v in ours["vocab"][old:]}
        entries = [to_tilawa(e, mapping) for e in entries]
    schema = json.loads(json.dumps(tilawa["aux_schema"]))
    schema["madd"] = dict(MADD_CLASSES)
    return {
        "version": tilawa["version"],
        "license": "none: local tests only (the KFGQPC text has no licence we could find)",
        "source": "KFGQPC Warsh text (quran-data-kfgqpc @281dbbe) through the riwayat phonemizer: draft",
        "profile": PROFILE,
        "inventory": tilawa["inventory"] if tilawa_inventory else ours,
        "aux_schema": schema,
        "ayahs": entries,
    }


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ref = build(*args[:3], sample="--all" not in sys.argv, tilawa_inventory="--tilawa" in sys.argv,
                engine_basmala="--engine-basmala" in sys.argv)
    with open(args[3], "w", encoding="utf-8") as f:
        json.dump(ref, f, ensure_ascii=False, separators=(",", ":"))
    print(len(ref["ayahs"]), "ayahs ->", args[3])


if __name__ == "__main__":
    main()

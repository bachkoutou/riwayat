"""A small copy of the training set for a trial on Kaggle: N clips under 20 s (train and dev, spread over the
reciters), their audio and manifest. Usage: python3 -I train/kaggle/smoke_subset.py DATASET_DIR OUT_DIR N"""
import json
import os
import random
import shutil
import sys

src, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
rows = [json.loads(line) for line in open(os.path.join(src, "manifest.jsonl"), encoding="utf-8")]
rows = [r for r in rows if r["seconds"] <= 20 and r["split"] in ("train", "dev")]
random.Random(0).shuffle(rows)
dev = [r for r in rows if r["split"] == "dev"][: n // 8]
pick = dev + [r for r in rows if r["split"] == "train"][: n - len(dev)]
with open(os.path.join(out, "manifest.jsonl"), "w", encoding="utf-8") as f:
    for r in pick:
        os.makedirs(os.path.join(out, os.path.dirname(r["audio"])), exist_ok=True)
        shutil.copy(os.path.join(src, r["audio"]), os.path.join(out, r["audio"]))
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"{len(pick)} clips ({len(dev)} dev), {sum(r['seconds'] for r in pick) / 3600:.2f} h")

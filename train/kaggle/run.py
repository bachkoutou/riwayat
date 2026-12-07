"""Kaggle entry: the fine-tuning of train/finetune.py on Kaggle's GPU, resuming from the last session's checkpoint.

Uses every GPU the session has (Kaggle gives two T4s): one process each, by torchrun.

Inputs (private Kaggle datasets, uploaded by push.sh): riwayat-warsh-data (manifest.jsonl, audio/) and
riwayat-warsh-code (train/*.py, train/vendor/, tilawa-v2-full-rebuilt.pt). When this notebook's previous version is
attached too, its out/last.pt is where training resumes. Output: /kaggle/working/out (last.pt, best.pt, log.jsonl).
"""
import glob
import os
import shutil
import subprocess
import sys
import zipfile

INPUT = "/kaggle/input"
OUT = "/kaggle/working/out"


def find(pattern):
    hits = sorted(glob.glob(os.path.join(INPUT, "**", pattern), recursive=True))
    return hits[0] if hits else None


data = os.path.dirname(find("manifest.jsonl"))
if not os.path.isdir(os.path.join(data, "audio")):
    # Uploaded one folder per reciter (audio-RECITER/audio/RECITER/, so the Mac zips one at a time), zipped or
    # unpacked by Kaggle: gathered under one audio/ (links, no copy), zips unpacked once.
    tmp = "/kaggle/temp/data"
    os.makedirs(os.path.join(tmp, "audio"), exist_ok=True)
    for z in glob.glob(os.path.join(data, "*.zip")):
        if not os.path.isdir(os.path.join(tmp, "audio", os.path.basename(z)[len("audio-"):-len(".zip")])):
            zipfile.ZipFile(z).extractall(tmp)
    for d in glob.glob(os.path.join(data, "audio-*", "audio", "*")):
        link = os.path.join(tmp, "audio", os.path.basename(d))
        if not os.path.exists(link):
            os.symlink(d, link)
    shutil.copy(os.path.join(data, "manifest.jsonl"), tmp)
    data = tmp
code = os.path.dirname(find("finetune.py"))
init = find("tilawa-v2-full-rebuilt.pt")
os.makedirs(OUT, exist_ok=True)
previous = [p for p in glob.glob(os.path.join(INPUT, "**", "out", "last.pt"), recursive=True)]
if previous and not os.path.exists(os.path.join(OUT, "last.pt")):
    for name in ("last.pt", "best.pt", "log.jsonl"):
        src = os.path.join(os.path.dirname(previous[0]), name)
        if os.path.exists(src):
            shutil.copy(src, OUT)
    print("resuming from", previous[0], flush=True)
import torch  # noqa: E402

gpus = torch.cuda.device_count()
launch = [sys.executable, "-m", "torch.distributed.run", "--nproc_per_node", str(gpus)] if gpus > 1 else [sys.executable]
workers = str(max(1, (os.cpu_count() or 4) // max(1, gpus)))  # Kaggle: 4 CPUs, shared by the GPUs' processes
args = [*launch, os.path.join(code, "finetune.py"), "--data", data, "--init", init, "--out", OUT,
        "--batch-seconds", os.environ.get("BATCH_SECONDS", "120"), "--epochs", os.environ.get("EPOCHS", "5"),
        "--hours-limit", "11", "--workers", workers,
        "--max-clip-seconds", os.environ.get("MAX_CLIP_SECONDS", "90")]  # 40 left out 25 of 97 h (long ayahs)
if os.environ.get("RECITERS"):  # only these reciters train (comma-separated)
    args += ["--reciters", os.environ["RECITERS"]]
if os.environ.get("MAX_STEPS"):  # a short trial (push.sh smoke): how fast, and does it run at all
    args += ["--max-steps", os.environ["MAX_STEPS"], "--dev-clips", os.environ.get("DEV_CLIPS", "50")]
subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv"])
print(" ".join(args), flush=True)
subprocess.run(args, check=True)

"""Kaggle entry: the fine-tuning of train/finetune.py on Kaggle's GPU, resuming from the last session's checkpoint.

Uses every GPU the session has (Kaggle gives two T4s): one process each, by torchrun.

Inputs (private Kaggle datasets, uploaded by push.sh): riwayat-warsh-data (manifest.jsonl, audio/) and
riwayat-warsh-code (train/*.py, train/vendor/, tilawa-v2-full-rebuilt.pt). When this notebook's previous version is
attached too, its out/last.pt is where training resumes. Output: /kaggle/working/out (last.pt, best.pt, log.jsonl; init.pt when it started from another training).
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


# The manifest: the newest data's (MANIFEST names its dataset when several are attached, e.g. riwayat-qalun-data, which
# holds only the new reciters' audio; the others' audio comes from riwayat-warsh-data).
manifests = sorted(glob.glob(os.path.join(INPUT, "**", "manifest.jsonl"), recursive=True))
want = os.environ.get("MANIFEST", "")
manifest = next((m for m in manifests if want and want in m), manifests[0])
data = os.path.dirname(manifest)
if not os.path.isdir(os.path.join(data, "audio")) or len(manifests) > 1:
    # Uploaded one folder per reciter (audio-RECITER/audio/RECITER/, so the Mac zips one at a time), zipped or
    # unpacked by Kaggle, in one dataset or several: gathered under one audio/ (links, no copy), zips unpacked once.
    tmp = "/kaggle/temp/data"
    os.makedirs(os.path.join(tmp, "audio"), exist_ok=True)
    # The MANIFEST dataset's first, here and below: where a reciter is in two datasets (taqlil-data's whole Hafs voices,
    # the warsh data's sample of them), the newest data's copy is the one kept.
    newest_first = lambda d: want not in d  # noqa: E731
    for z in sorted(glob.glob(os.path.join(INPUT, "**", "audio-*.zip"), recursive=True), key=newest_first):
        if not os.path.isdir(os.path.join(tmp, "audio", os.path.basename(z)[len("audio-"):-len(".zip")])):
            zipfile.ZipFile(z).extractall(tmp)
    for d in sorted(glob.glob(os.path.join(INPUT, "**", "audio-*", "audio", "*"), recursive=True), key=newest_first):
        link = os.path.join(tmp, "audio", os.path.basename(d))
        if not os.path.exists(link):
            os.symlink(d, link)
    shutil.copy(manifest, tmp)
    data = tmp
code = os.path.dirname(find("finetune.py"))
init = find("tilawa-v2-full-rebuilt.pt")
os.makedirs(OUT, exist_ok=True)
# The previous notebook's output, when attached. With its init.pt it is this training's own last session: it resumes
# (and keeps the same starting weights, the teacher). Without, and START_FROM_PREVIOUS set (push.sh, FROM=another
# notebook): a new training starting from that one's best.pt (Qalun from Warsh's training 3), nothing resumed.
previous = [p for p in glob.glob(os.path.join(INPUT, "**", "out", "last.pt"), recursive=True)]
own = [p for p in previous if os.path.exists(os.path.join(os.path.dirname(p), "init.pt"))]
if os.environ.get("START_FROM_PREVIOUS") and previous and not own:
    if not os.path.exists(os.path.join(OUT, "init.pt")):
        shutil.copy(os.path.join(os.path.dirname(previous[0]), "best.pt"), os.path.join(OUT, "init.pt"))
    print("starting from", previous[0].replace("last.pt", "best.pt"), flush=True)
    previous = []
elif own:
    previous = own
if previous and not os.path.exists(os.path.join(OUT, "last.pt")):
    for name in ("last.pt", "best.pt", "log.jsonl", "init.pt"):
        src = os.path.join(os.path.dirname(previous[0]), name)
        if os.path.exists(src):
            shutil.copy(src, OUT)
    print("resuming from", previous[0], flush=True)
if os.path.exists(os.path.join(OUT, "init.pt")):
    init = os.path.join(OUT, "init.pt")
import torch  # noqa: E402

gpus = torch.cuda.device_count()
launch = [sys.executable, "-m", "torch.distributed.run", "--nproc_per_node", str(gpus)] if gpus > 1 else [sys.executable]
workers = str(max(1, (os.cpu_count() or 4) // max(1, gpus)))  # Kaggle: 4 CPUs, shared by the GPUs' processes
args = [*launch, os.path.join(code, "finetune.py"), "--data", data, "--init", init, "--out", OUT,
        "--batch-seconds", os.environ.get("BATCH_SECONDS", "120"), "--epochs", os.environ.get("EPOCHS", "5"),
        "--hours-limit", "11", "--workers", workers,
        "--max-clip-seconds", os.environ.get("MAX_CLIP_SECONDS", "90")]  # 40 left out 25 of 97 h (long ayahs)
if os.environ.get("TAQLIL"):  # learn taqlil too (E, id 38): the manifest from build_dataset.py --taqlil
    args += ["--taqlil"]
if os.environ.get("RECITERS"):  # only these reciters train (comma-separated)
    args += ["--reciters", os.environ["RECITERS"]]
if os.environ.get("MAX_STEPS"):  # a short trial (push.sh smoke): how fast, and does it run at all
    args += ["--max-steps", os.environ["MAX_STEPS"], "--dev-clips", os.environ.get("DEV_CLIPS", "50")]
subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv"])
print(" ".join(args), flush=True)
subprocess.run(args, check=True)

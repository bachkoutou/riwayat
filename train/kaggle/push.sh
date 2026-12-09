#!/bin/sh
# Uploads the training data and code to Kaggle as private datasets, and pushes the training notebook.
# Needs the user's Kaggle token in ~/.kaggle/access_token (placed by the user). Usage (from the repo root):
#   sh train/kaggle/push.sh KAGGLE_USERNAME data       first time, or when the data changed (large upload)
#   sh train/kaggle/push.sh KAGGLE_USERNAME code       first time, or when the code changed
#   sh train/kaggle/push.sh KAGGLE_USERNAME run        starts (or resumes) a training session on Kaggle's GPU
#   sh train/kaggle/push.sh KAGGLE_USERNAME fresh      a new training from Tilawa's weights (new data): the last
#                                                      session's checkpoint is not attached; run again resumes it
#   sh train/kaggle/push.sh KAGGLE_USERNAME smoke      a 300-step trial on ~400 clips (its own small dataset and
#                                                      notebook): checks Kaggle runs it, and measures the speed
#   sh train/kaggle/push.sh KAGGLE_USERNAME taqlil-data  the taqlil manifest (build_dataset.py --taqlil, in
#                                                      dataset-taqlil) and the Hafs voices' audio; the rest is the
#                                                      warsh and qalun data's
# The taqlil training (docs/plans/2026-12-08-taqlil.md), from training 3:
#   NAME=riwayat-taqlil-finetune FROM=riwayat-warsh-finetune EXTRA_DATA=riwayat-qalun-data,riwayat-taqlil-data \
#   MANIFEST=riwayat-taqlil-data TAQLIL=1 sh train/kaggle/push.sh KAGGLE_USERNAME fresh
set -eu
USER="$1"; WHAT="$2"
K=.venv-train/bin/kaggle
STAGE=data/work/kaggle
ROOT=$(pwd)   # absolute: data/work may link to an external disk, where ../.. would climb that disk
# Copy a reciter's audio as hard links. To the folder's real path: data/work links to the external disk, and the
# Mac's cpio refuses to write through a link (it skipped every file, and the taqlil dataset went up without audio).
link_audio() { # from-dir reciter dest-dir
  mkdir -p "$3"; T=$(cd "$3" && pwd -P)
  (cd "$1" && find "$2" -type f -print | cpio -pdl --quiet "$T")
  n=$(find "$T/$2" -type f 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" -gt 0 ] || { echo "no audio copied for $2" >&2; exit 4; }
}
meta() { # dir id title
  printf '{"title": "%s", "id": "%s/%s", "licenses": [{"name": "other"}]}\n' "$3" "$USER" "$2" > "$1/dataset-metadata.json"
}
push_dataset() { # dir id
  if $K datasets status "$USER/$2" >/dev/null 2>&1; then $K datasets version -p "$1" -m "update" -r zip -q
  else $K datasets create -p "$1" -r zip -q; fi
}
case "$WHAT" in
  data)
    # The test reciters' audio stays here (they are scored on the Mac): hard links, no copy. One folder per reciter
    # (audio-R/audio/R/): the CLI zips and sends one folder at a time, so the temp space is one reciter's, not all.
    D="$STAGE/data"; rm -rf "$D"; mkdir -p "$D"
    cp data/work/train/dataset/manifest.jsonl "$D/"
    for R in data/work/train/dataset/audio/*; do
      r=$(basename "$R"); [ "$r" = aljazaery ] && continue
      link_audio data/work/train/dataset/audio "$r" "$D/audio-$r/audio"
    done
    meta "$D" riwayat-warsh-data "riwayat-warsh-data"
    push_dataset "$D" riwayat-warsh-data ;;
  code)
    rm -rf "$STAGE/code"; mkdir -p "$STAGE/code"
    cp train/finetune.py "$STAGE/code/"; cp -R train/vendor "$STAGE/code/"
    cp data/work/train/tilawa-v2-full-rebuilt.pt "$STAGE/code/"
    meta "$STAGE/code" riwayat-warsh-code "riwayat-warsh-code"
    push_dataset "$STAGE/code" riwayat-warsh-code ;;
  taqlil-data)
    D="$STAGE/taqlil-data"; rm -rf "$D"; mkdir -p "$D"
    cp data/work/train/dataset-taqlil/manifest.jsonl "$D/"
    # The Hafs voices whole (the second taqlil training: each taqlil word's ayah read the Hafs way too, for contrast).
    for r in hafs_husary hafs_alafasy; do
      link_audio data/work/train/dataset-taqlil/audio "$r" "$D/audio-$r/audio"
    done
    meta "$D" riwayat-taqlil-data "riwayat-taqlil-data"
    push_dataset "$D" riwayat-taqlil-data ;;
  qalun-data)
    # Only the Qalun reciters' audio (but the test voice) and the whole manifest: the rest is in riwayat-warsh-data.
    D="$STAGE/qalun-data"; rm -rf "$D"; mkdir -p "$D"
    cp data/work/train/dataset/manifest.jsonl "$D/"
    for R in data/work/train/dataset/audio/qalun_*; do
      r=$(basename "$R"); [ "$r" = qalun_maghribi ] && continue
      link_audio data/work/train/dataset/audio "$r" "$D/audio-$r/audio"
    done
    meta "$D" riwayat-qalun-data "riwayat-qalun-data"
    push_dataset "$D" riwayat-qalun-data ;;
  run|smoke|fresh)
    # NAME: the notebook (riwayat-qalun-finetune for Qalun); FROM: the notebook whose best.pt a new training starts
    # from (its first session only; later ones resume their own); EXTRA_DATA: one more dataset (riwayat-qalun-data).
    NAME=${NAME:-riwayat-warsh-finetune}; DATA=riwayat-warsh-data
    rm -rf "$STAGE/kernel"; mkdir -p "$STAGE/kernel"
    if [ "$WHAT" = smoke ]; then
      NAME=riwayat-warsh-trial; DATA=riwayat-warsh-smoke
      rm -rf "$STAGE/smoke"; mkdir -p "$STAGE/smoke"
      python3 -I train/kaggle/smoke_subset.py data/work/train/dataset "$STAGE/smoke" 400
      meta "$STAGE/smoke" riwayat-warsh-smoke "riwayat-warsh-smoke"
      push_dataset "$STAGE/smoke" riwayat-warsh-smoke
      printf 'import os\nos.environ["MAX_STEPS"] = "300"\n' > "$STAGE/kernel/run.py"
    fi
    # Settings for this run from the Mac's environment (MAX_CLIP_SECONDS, EPOCHS, BATCH_SECONDS, RECITERS), written into the notebook.
    [ -n "${EXTRA_DATA:-}" ] && [ -z "${MANIFEST:-}" ] && export MANIFEST="${EXTRA_DATA##*,}"
    for V in MAX_CLIP_SECONDS EPOCHS BATCH_SECONDS RECITERS MANIFEST TAQLIL; do
      eval "X=\${$V:-}"; [ -n "$X" ] && printf 'import os\nos.environ["%s"] = "%s"\n' "$V" "$X" >> "$STAGE/kernel/run.py"
    done
    PREV=""   # (fresh: PREV stays empty, so nothing resumes)
    if [ "$WHAT" = run ] && $K kernels status "$USER/$NAME" >/dev/null 2>&1; then PREV="\"$USER/$NAME\""
    elif [ "$WHAT" != smoke ] && [ -n "${FROM:-}" ]; then PREV="\"$USER/$FROM\""; printf 'import os\nos.environ["START_FROM_PREVIOUS"] = "1"\n' >> "$STAGE/kernel/run.py"; fi
    cat train/kaggle/run.py >> "$STAGE/kernel/run.py"
    EXTRA=""   # one or more datasets, comma-separated (quoted here: a heredoc keeps the backslashes)
    for X in $(echo "${EXTRA_DATA:-}" | tr ',' ' '); do EXTRA="$EXTRA, \"$USER/$X\""; done
    cat > "$STAGE/kernel/kernel-metadata.json" <<JSON
{"id": "$USER/$NAME", "title": "$NAME", "code_file": "run.py", "language": "python",
 "kernel_type": "script", "is_private": true, "enable_gpu": true, "enable_internet": false, "machine_shape": "${MACHINE:-NvidiaTeslaT4}",
 "dataset_sources": ["$USER/$DATA", "$USER/riwayat-warsh-code"$EXTRA], "kernel_sources": [$PREV]}
JSON
    $K kernels push -p "$STAGE/kernel" ;;
  *) echo "usage: push.sh USER data|qalun-data|taqlil-data|code|run|fresh|smoke" >&2; exit 2 ;;
esac

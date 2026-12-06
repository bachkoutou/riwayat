#!/bin/sh
# Uploads the training data and code to Kaggle as private datasets, and pushes the training notebook.
# Needs the user's Kaggle key in ~/.kaggle/kaggle.json (placed by the user). Usage (from the repo root):
#   sh train/kaggle/push.sh KAGGLE_USERNAME data       first time, or when the data changed (large upload)
#   sh train/kaggle/push.sh KAGGLE_USERNAME code       first time, or when the code changed
#   sh train/kaggle/push.sh KAGGLE_USERNAME run        starts (or resumes) a training session on Kaggle's GPU
set -eu
USER="$1"; WHAT="$2"
K=.venv-train/bin/kaggle
STAGE=data/work/kaggle
meta() { # dir id title
  printf '{"title": "%s", "id": "%s/%s", "licenses": [{"name": "other"}]}\n' "$3" "$USER" "$2" > "$1/dataset-metadata.json"
}
push_dataset() { # dir id
  if $K datasets status "$USER/$2" >/dev/null 2>&1; then $K datasets version -p "$1" -m "update" -r zip -q
  else $K datasets create -p "$1" -r zip -q; fi
}
case "$WHAT" in
  data)
    D=data/work/train/dataset
    meta "$D" riwayat-warsh-data "riwayat-warsh-data"
    push_dataset "$D" riwayat-warsh-data ;;
  code)
    rm -rf "$STAGE/code"; mkdir -p "$STAGE/code"
    cp train/finetune.py "$STAGE/code/"; cp -R train/vendor "$STAGE/code/"
    cp data/work/train/tilawa-v2-full-rebuilt.pt "$STAGE/code/"
    meta "$STAGE/code" riwayat-warsh-code "riwayat-warsh-code"
    push_dataset "$STAGE/code" riwayat-warsh-code ;;
  run)
    rm -rf "$STAGE/kernel"; mkdir -p "$STAGE/kernel"
    cp train/kaggle/run.py "$STAGE/kernel/"
    PREV=""
    if $K kernels status "$USER/riwayat-warsh-finetune" >/dev/null 2>&1; then PREV="\"$USER/riwayat-warsh-finetune\""; fi
    cat > "$STAGE/kernel/kernel-metadata.json" <<JSON
{"id": "$USER/riwayat-warsh-finetune", "title": "riwayat-warsh-finetune", "code_file": "run.py", "language": "python",
 "kernel_type": "script", "is_private": true, "enable_gpu": true, "enable_internet": false,
 "dataset_sources": ["$USER/riwayat-warsh-data", "$USER/riwayat-warsh-code"], "kernel_sources": [$PREV]}
JSON
    $K kernels push -p "$STAGE/kernel" ;;
  *) echo "usage: push.sh USER data|code|run" >&2; exit 2 ;;
esac

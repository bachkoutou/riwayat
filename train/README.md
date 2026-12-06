# Training (step 4): fine-tuning Tilawa v2 for Warsh

Tilawa publishes its v2 model only as an int8 phone file (weights CC BY 4.0). Training starts from float weights,
rebuilt from that file here, on the Mac, free.

## Setup (Intel Mac: PyTorch 2.2 is the last for it)

    /usr/local/bin/python3.12 -m venv .venv-train
    .venv-train/bin/pip install torch==2.2.2 torchaudio==2.2.2 "numpy<2" "scipy<1.14" "pyarrow<17" onnx==1.16.2 onnxruntime==1.19.2 soundfile

Tilawa's model and export code (MIT; its Zipformer from k2-fsa icefall, Apache-2.0), read from github.com/yazinsai/tilawa
at commit `68e87c1ab1dccea536faa596fa9675af7abb6935` (`tools/`: `v2_student_model.py`, `v2_teacher_model.py`, `student.py`,
`v2_training_data.py`, `_icefall_zipformer/`; `modal/`: `v2_student_train.py`, `v2_student_export.py`), into
`data/raw/tilawa-src/` (not in git).

## Rebuild the float weights

    .venv-train/bin/python -I train/rebuild_float.py data/raw/tilawa-src spike/models/model.onnx data/work/train/tilawa-v2-full-rebuilt.pt
    .venv-train/bin/python -I train/check_rebuilt.py data/raw/tilawa-src data/work/train/tilawa-v2-full-rebuilt.pt spike/models/model.onnx CLIP.wav...

Checked 2026-12-06 on five of Anoun's ayahs: the rebuilt model reads the same sounds as the phone model (0 of 285
differ; 99.6% of frames give the same best sound, the rest is int8 rounding). Tests: `.venv-train/bin/python -I tests/test_rebuild_float.py`.

## Dataset, training, export

    python3 -I train/build_dataset.py data/work/train/dataset          # clips as FLAC + manifest.jsonl (resumes)
    python train/finetune.py --data DATASET --init REBUILT_PT --out OUT  # on Kaggle's GPU; --max-steps N to try on the Mac
    .venv-train/bin/python -I train/export_model.py data/raw/tilawa-src OUT/best.pt spike/models/manifest.json EXPORT_DIR MODEL_ID

`train/vendor/tilawa/` holds Tilawa's model code (see its SOURCE.md), so `finetune.py` needs nothing else.
The export was checked 2026-12-06 with the rebuilt (untrained) weights: the engine gives the same verdicts as with
Tilawa's own file.

## On Kaggle

The user's Kaggle token goes in `~/.kaggle/access_token` (placed by the user). Then, from the repo root:

    sh train/kaggle/push.sh KAGGLE_USERNAME data   # the dataset, private (large upload, once)
    sh train/kaggle/push.sh KAGGLE_USERNAME code   # code + rebuilt weights, private
    sh train/kaggle/push.sh KAGGLE_USERNAME smoke  # a 300-step trial on 400 clips: does it run, how fast
    sh train/kaggle/push.sh KAGGLE_USERNAME run    # a training session on the GPU (≤ 11 h); again to resume

`train/kaggle/run.py` is the notebook: it finds the two datasets, resumes from the previous session's `out/last.pt`
when attached, and writes `/kaggle/working/out/` (`last.pt`, `best.pt`, `log.jsonl`). Practice run on the Mac
(2026-12-06): 3 steps, then resumed to 5, exported and run in the engine.

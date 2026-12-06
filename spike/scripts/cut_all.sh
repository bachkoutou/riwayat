#!/bin/sh
# Cuts every juz' of Abdelali Anoun's Warsh into ayahs (docs/plans/2026-12-05-cut-per-ayah.md), two at a time.
# Usage (from spike/): sh scripts/cut_all.sh [JUZ...]   (all 30 by default)
set -eu
RAW=../data/raw/youtube-anoun
WORK=../data/work/anoun
one() {
  n=$(printf %02d "$1")
  [ -f "$WORK/juz$n/manifest.tsv" ] && { echo "juz $n: already cut"; return 0; }
  mkdir -p "$WORK"
  /usr/local/bin/ffmpeg -v error -y -i "$RAW/juz$n.webm" -ac 1 -ar 16000 -c:a pcm_s16le "$WORK/juz$n.wav"
  node scripts/cut_juz.mjs models "$WORK/juz$n.wav" ../out/tilawati-warsh/reference-warsh.json ../out/tilawati-warsh/mushaf.json "$1" "$WORK/juz$n" 2> "$WORK/juz$n.log"
  rm "$WORK/juz$n.wav"
  tail -1 "$WORK/juz$n.log"
}
if [ "${1:-}" = "--one" ]; then one "$2"; exit; fi
[ $# -gt 0 ] && list="$*" || list=$(seq 1 30)
for j in $list; do echo "$j"; done | xargs -P 2 -I{} sh "$0" --one {}

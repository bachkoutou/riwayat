#!/bin/sh
# Cuts a reciter's recording of each surah (one file per surah, SSS.webm) into ayahs, as cut_all.sh does a juz', two at
# a time. Usage (from spike/): sh scripts/cut_surahs.sh RAW_DIR WORK_DIR [SURAH...]   (all 114 by default)
# Qalun: REF=../out/tilawati-qalun/reference-qalun.json MUSHAF=../out/tilawati-qalun/mushaf.json (Warsh's by default).
set -eu
REF=${REF:-../out/tilawati-warsh/reference-warsh.json}; MUSHAF=${MUSHAF:-../out/tilawati-warsh/mushaf.json}
export REF MUSHAF
RAW=$1; WORK=$2; shift 2
one() {
  n=$(printf %03d "$1")
  [ -f "$WORK/s$n/manifest.tsv" ] && { echo "surah $n: already cut"; return 0; }
  mkdir -p "$WORK"
  /usr/local/bin/ffmpeg -v error -y -i "$(ls "$RAW/$n".* | head -1)" -ac 1 -ar 16000 -c:a pcm_s16le "$WORK/s$n.wav"
  node scripts/cut_juz.mjs models "$WORK/s$n.wav" "$REF" "$MUSHAF" "s$1" "$WORK/s$n" 2> "$WORK/s$n.log"
  rm "$WORK/s$n.wav"
  tail -1 "$WORK/s$n.log"
}
if [ "${1:-}" = "--one" ]; then one "$2"; exit; fi
[ $# -gt 0 ] && list="$*" || list=$(seq 1 114)
for s in $list; do echo "$s"; done | xargs -P 2 -I{} sh "$0" "$RAW" "$WORK" --one {}

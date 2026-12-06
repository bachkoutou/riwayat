#!/bin/sh
# Checks EveryAyah's three Warsh reciters with the engine (spike/scripts/check_ayahs.mjs), one process each.
# Usage (from spike/): sh scripts/check_everyayah.sh   Resumes where it stopped.
set -eu
RAW=../data/raw/everyayah-warsh
WORK=../data/work/everyayah
REF=../out/tilawati-warsh/reference-warsh.json
mkdir -p "$WORK"
[ -f "$WORK/hafs-to-warsh.json" ] || python3 -I ../tools/hafs_to_warsh.py ../../tilawati/.worktrees/ios-app/node_modules/@tilawa/core/assets/ref-v3.json "$REF" "$WORK/hafs-to-warsh.json"
node scripts/check_ayahs.mjs models "$REF" "$RAW/warsh_Abdul_Basit_128kbps" "$WORK/abdul_basit.tsv" 2> "$WORK/abdul_basit.log" &
node scripts/check_ayahs.mjs models "$REF" "$RAW/warsh_ibrahim_aldosary_128kbps" "$WORK/aldosary.tsv" "$WORK/hafs-to-warsh.json" 2> "$WORK/aldosary.log" &
node scripts/check_ayahs.mjs models "$REF" "$RAW/warsh_yassin_al_jazaery_64kbps" "$WORK/aljazaery.tsv" "$WORK/hafs-to-warsh.json" 2> "$WORK/aljazaery.log" &
wait
tail -n 1 "$WORK"/*.log

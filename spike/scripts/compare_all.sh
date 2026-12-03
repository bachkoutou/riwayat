#!/bin/sh
# Task 1.11: each step 0 recording with Tilawa's Hafs reference (Hafs ranges, as in step 0) and with the Warsh
# reference (the Warsh ranges covering the same audio). Output: out/compare/results.jsonl
# Usage: scripts/compare_all.sh [WARSH_REF [OUT [warsh-only]]]
set -e
cd "$(dirname "$0")/.."
REF=${1:-../out/warsh-ref-tilawa.json}
OUT=${2:-out/compare/results.jsonl}
: > "$OUT"
for r in warsh_Abdul_Basit_128kbps warsh_ibrahim_aldosary_128kbps warsh_yassin_al_jazaery_64kbps; do
  for s in 2 20 23 53 76; do
    case $s in 2) h=33;; 20) h=25;; 23) h=12;; 53) h=19;; 76) h=10;; esac
    w=$h
    if [ "$r" != warsh_Abdul_Basit_128kbps ]; then   # files in Hafs numbering: Hafs 2:33 = Warsh 2:32, 20:25 = 20:24
      case $s in 2) w=32;; 20) w=24;; esac
    fi
    [ "$3" = warsh-only ] || node scripts/compare_ref.mjs models "out/${r}_s$s.wav" $s 1 $h >> "$OUT"
    node scripts/compare_ref.mjs models "out/${r}_s$s.wav" $s 1 $w "$REF" >> "$OUT"
  done
done
echo done

#!/bin/sh
# Watches the training notebook until its session ends. A session still QUEUED after QUEUE_MINUTES (default 60) is
# sent again with the same settings (run 2b sat queued 10 hours; sent again, it ran within 2 minutes); after two
# re-sends it asks for the other free GPU (one P100). Prints the final status.
# Usage (from the repo root, with the same settings as the push, NAME and FROM included): sh train/kaggle/watch.sh KAGGLE_USERNAME run|fresh
set -u
USER="$1"; WHAT="$2"; LIMIT=$(( ${QUEUE_MINUTES:-60} * 60 ))
K=.venv-train/bin/kaggle; queued=0; resent=0
while :; do
  S=$($K kernels status "$USER/${NAME:-riwayat-warsh-finetune}" 2>&1)
  case "$S" in
    *QUEUED*)
      queued=$((queued + 300))
      if [ "$queued" -ge "$LIMIT" ]; then
        resent=$((resent + 1)); queued=0
        [ "$resent" -ge 3 ] && export MACHINE=NvidiaTeslaP100
        echo "$(date) queued too long: sent again ($resent${MACHINE:+, $MACHINE})"
        R=$(sh train/kaggle/push.sh "$USER" "$WHAT" 2>&1 | tail -1); echo "$R"
        case "$R" in *"session count"*)  # Kaggle counts 2 sessions open (one may be a stuck one): only its website stops them
          echo "$(date) BLOCKED: stop the old sessions on kaggle.com (profile > View Active Events)"; exit 3 ;; esac
      fi ;;
    *RUNNING*) queued=0 ;;
    *) echo "$(date) $S"; exit 0 ;;
  esac
  sleep 300
done

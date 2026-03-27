#!/usr/bin/env bash
set -euo pipefail

WORKDIR="/Users/maanasa.gadey/Documents/Newsflash"
LOG="$WORKDIR/newsflash_agent.log"
ERR="$WORKDIR/newsflash_agent.err"

# Set env vars (replace with your actual values)
export OPENAI_API_KEY="${OPENAI_API_KEY:-sk-YOUR_KEY_HERE}"
export TELEGRAM_TOKEN="${TELEGRAM_TOKEN:-YOUR_BOT_TOKEN_HERE}"
export TELEGRAM_CHAT_ID="${TELEGRAM_CHAT_ID:-YOUR_CHAT_ID_HERE}"

cd "$WORKDIR"
source venv/bin/activate

echo "[INFO] Running newsflash_agent.py once at $(date)"
python newsflash_agent.py --once >> "$LOG" 2>> "$ERR"

if [[ $? -eq 0 ]]; then
  echo "[INFO] Ran successfully."
  tail -n 20 "$LOG"
else
  echo "[ERROR] Run failed."
  tail -n 20 "$ERR"
fi

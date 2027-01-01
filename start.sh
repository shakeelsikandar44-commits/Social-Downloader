#!/usr/bin/env bash
# Sab kuch install karke app chalata hai: bash start.sh
set -e
cd "$(dirname "$0")/server"
python3 -m pip install -q -U -r requirements.txt
if [ -n "$CODESPACE_NAME" ]; then
  URL="https://$CODESPACE_NAME-8000.app.github.dev"
  (sleep 8; gh codespace ports visibility 8000:public -c "$CODESPACE_NAME" || echo "Ports tab mein 8000 ko Public karein") &
else
  URL="http://localhost:8000"
fi
printf '\n  APP LINK: %s\n\n' "$URL"
exec python3 -m uvicorn main:app --host 0.0.0.0 --port 8000

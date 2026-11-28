#!/usr/bin/env bash
# Regenerate frontend/Paul-Wesley_Jeanty_Resume.pdf (one-page edition) from /resume?onepage
# using the print stylesheet. The web page and its Print button keep the full resume.
# Needs Chrome/Chromium and a running local preview (scripts/dev_server.py) or any URL.
set -euo pipefail
URL="${1:-http://localhost:8000}/resume?onepage=1"
OUT="$(cd "$(dirname "$0")/.." && pwd)/frontend/Paul-Wesley_Jeanty_Resume.pdf"
CHROME="$(command -v google-chrome || command -v chromium || command -v chromium-browser)"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=4000 \
  --print-to-pdf="$OUT" "$URL" 2>/dev/null
echo "Wrote $OUT"

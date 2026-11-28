#!/usr/bin/env bash
# Regenerate frontend/Paul-Wesley_Jeanty_Resume.pdf from /resume using the print stylesheet.
# Needs Chrome/Chromium and a running local preview (scripts/dev_server.py) or any URL.
set -euo pipefail
URL="${1:-http://localhost:8000/resume}"
OUT="$(cd "$(dirname "$0")/.." && pwd)/frontend/Paul-Wesley_Jeanty_Resume.pdf"
CHROME="$(command -v google-chrome || command -v chromium || command -v chromium-browser)"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=4000 \
  --print-to-pdf="$OUT" "$URL" 2>/dev/null
echo "Wrote $OUT"

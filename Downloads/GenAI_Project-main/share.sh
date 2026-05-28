#!/usr/bin/env bash
# share.sh — expose the GoChina app to the internet via ngrok
# Usage: bash share.sh
set -e

# ── check ngrok ────────────────────────────────────────────────────────────────
if ! command -v ngrok &>/dev/null; then
  echo ""
  echo "ngrok is not installed. Install it first:"
  echo "  brew install ngrok/ngrok/ngrok"
  echo "  (or download from https://ngrok.com/download)"
  echo ""
  echo "After install, authenticate once:"
  echo "  ngrok config add-authtoken <your-token>   # free at ngrok.com"
  exit 1
fi

# ── start Python backend (if not already running) ──────────────────────────────
BACKEND_DIR="$(cd "$(dirname "$0")/../code/python" 2>/dev/null && pwd || echo "")"
if [ -n "$BACKEND_DIR" ] && [ -f "$BACKEND_DIR/api/app.py" ]; then
  echo "Starting Python backend on :8000 ..."
  (cd "$BACKEND_DIR" && source venv/bin/activate 2>/dev/null || true && python -m api.app &)
  sleep 3
fi

# ── start Next.js (if not already running) ────────────────────────────────────
if ! lsof -i:3000 -sTCP:LISTEN -t &>/dev/null; then
  echo "Starting Next.js on :3000 ..."
  npm run dev &
  sleep 5
fi

# ── open ngrok tunnel to the Next.js frontend ─────────────────────────────────
echo ""
echo "Opening ngrok tunnel → localhost:3000"
echo "Your public URL will appear below (share this with teammates):"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ngrok http 3000

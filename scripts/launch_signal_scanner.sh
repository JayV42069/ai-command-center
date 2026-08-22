#!/usr/bin/env bash
set -euo pipefail
LOG="/tmp/signal-scanner.log"
ROOT="/mnt/f/New AI project"
AI_CENTER="$ROOT/ai-command-center"

echo "[QuantCrawler] Launching AI Command Center (Signal Scanner page with reasoning engine)..."
: > "$LOG"

cd "$AI_CENTER"
"/mnt/f/New AI project/hermes-agent/venv/bin/python3" -m streamlit run app.py \
  --server.headless=true \
  --server.address 0.0.0.0 \
  --server.port 8503 \
  --server.fileWatcherType none \
  --logger.level error \
  2>&1 | tee -a "$LOG"

echo "Open http://localhost:8503 and select 'Signal Scanner' from the sidebar."

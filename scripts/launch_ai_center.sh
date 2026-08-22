#!/usr/bin/env bash
set -euo pipefail
LOG="/tmp/ai-command-center.log"
PROJECT="/mnt/f/New AI project/ai-command-center"
cd "$PROJECT"
: > "$LOG"
exec > >(tee -a "$LOG") 2>&1
"/mnt/f/New AI project/hermes-agent/venv/bin/python3" -m streamlit run "$PROJECT/app.py" --server.headless=true --server.address 0.0.0.0 --server.port 8502 --server.fileWatcherType none --logger.level error

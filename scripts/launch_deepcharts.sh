#!/usr/bin/env bash
set -euo pipefail
LOG="/tmp/deepchartspro.log"
PROJECT="/mnt/f/New AI project/deepchartspro"
cd "$PROJECT"
: > "$LOG"
exec > >(tee -a "$LOG") 2>&1
"/mnt/f/New AI project/hermes-agent/venv/bin/python3" -m streamlit run "$PROJECT/dashboard.py" --server.headless=true --server.address 0.0.0.0 --server.port 8501 --server.fileWatcherType none --logger.level error

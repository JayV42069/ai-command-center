#!/usr/bin/env bash
set -euo pipefail
ROOT="/mnt/f/New AI project"

echo "[LAUNCHER] starting DeepChartsPro..."
tmux kill-session -t deepchartspro >/dev/null 2>&1 || true
tmux new-session -d -s deepchartspro "cd '${ROOT}/deepchartspro' && python3 -m streamlit run dashboard.py --server.headless=true --server.address 127.0.0.1 --server.port 8501 --server.fileWatcherType none --logger.level error"

sleep 2

echo "[LAUNCHER] starting AI Command Center..."
tmux kill-session -t ai-command-center >/dev/null 2>&1 || true
tmux new-session -d -s ai-command-center "cd '${ROOT}/ai-command-center' && python3 -m streamlit run app.py --server.headless=true --server.address 0.0.0.0 --server.port 8502 --server.fileWatcherType none --logger.level error"

echo "[LAUNCHER] sessions:"
tmux list-sessions || true

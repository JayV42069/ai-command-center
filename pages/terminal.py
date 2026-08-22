"""Terminal page — Cinematic J.A.R.V.I.S. live log viewer."""
from __future__ import annotations
from pathlib import Path
import streamlit as st
from config import get_config
from jarvis_theme import apply_jarvis_theme

apply_jarvis_theme()

LOG_DIR = get_config().get("deepcharts_log_dir", "")

@st.cache_data(ttl=8, show_spinner=False)
def _get_log_files(log_dir: Path):
    if not log_dir.is_dir():
        return []
    files = list(log_dir.glob("*.log")) + list(log_dir.glob("logs/*.log"))
    if not files:
        files = list(log_dir.rglob("*.log"))[:20]
    return files

def render_terminal():
    st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
    st.markdown('<div class="jarvis-title">TERMINAL LOGS</div>', unsafe_allow_html=True)
    st.caption("Real-time system output from DeepChartsPro components")

    log_dir = Path(LOG_DIR) if LOG_DIR else Path(__file__).resolve().parent.parent.parent / "deepchartspro"

    if not log_dir.is_dir():
        st.warning("Log directory not found")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    log_files = _get_log_files(log_dir)

    if not log_files:
        st.info("No log files found")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    selected = st.selectbox("Select log file", log_files, format_func=lambda p: p.name)

    if selected and selected.exists():
        content = selected.read_text(encoding="utf-8", errors="replace")
        tail = st.checkbox("Show only last 200 lines", value=True)

        lines = content.splitlines()
        if tail:
            lines = lines[-200:]

        st.text_area(
            "Log Output",
            "\n".join(lines),
            height=620,
            key="log_viewer"
        )

    st.caption("Tip: Use `tail -f` in terminal for live streaming. This page shows snapshots.")
    st.markdown('</div>', unsafe_allow_html=True)

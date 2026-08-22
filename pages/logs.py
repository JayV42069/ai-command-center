"""Logs page — browse system logs from the AI command center and deepchartspro.

Enhanced: filter bar, bug-report capture button, audio feedback.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from datetime import datetime

import streamlit as st

from jarvis_theme import apply_jarvis_theme
from widget_lib import COLORS

apply_jarvis_theme()

_error_log = Path(os.path.join(tempfile.gettempdir(), "ai-command-center-error.log"))
_stdout_log = Path(os.path.join(tempfile.gettempdir(), "ai-command-center.log"))
_deep_log = Path(os.path.join(tempfile.gettempdir(), "deepchartspro.log"))

_LOG_FILES = {
    "Command Center": _stdout_log,
    "Error Log": _error_log,
    "DeepChartsPro": _deep_log,
}


@st.cache_data(ttl=5, show_spinner=False)
def _read(path: Path, max_chars: int = 15000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[-max_chars:]
    except Exception:
        return ""


def render_logs() -> None:
    st.title("Logs")
    st.caption(f"Server-side logs — refreshed at {datetime.now():%H:%M:%S}")

    # Filter bar
    fcol1, fcol2, fcol3 = st.columns([2, 1, 1])
    with fcol1:
        filter_text = st.text_input("Filter logs", placeholder="Filter by keyword…", label_visibility="collapsed")
    with fcol2:
        show_last = st.checkbox("Tail only", value=True)
    with fcol3:
        max_lines = st.number_input("Max lines", 50, 2000, 500, 50)

    tab1, tab2, tab3 = st.tabs(["Command Center", "Error Log", "DeepChartsPro"])

    tabs = [tab1, tab2, tab3]
    labels = ["Command Center", "Error Log", "DeepChartsPro"]
    paths = [_stdout_log, _error_log, _deep_log]

    for tab, label, path in zip(tabs, labels, paths):
        with tab:
            content = _read(path, max_chars=max_lines * 10)
            if filter_text:
                lines = content.splitlines()
                filtered = [l for l in lines if filter_text.lower() in l.lower()]
                content = "\n".join(filtered[-max_lines:] if show_last else filtered)

            lines = content.splitlines()
            if show_last:
                lines = lines[-max_lines:]

            if content.strip():
                # Highlight error lines
                if label == "Error Log":
                    st.code("\n".join(lines), language="text")
                else:
                    st.code("\n".join(lines), language="text")
            else:
                if label == "Error Log":
                    st.success("No errors logged.")
                else:
                    st.info(f"No {label} stdout captured yet.")

    # Bug report capture
    st.markdown("---")
    bc1, bc2 = st.columns([3, 1])
    with bc1:
        bug_note = st.text_input(
            "Bug report",
            placeholder="Describe the issue for quick journal capture…",
            label_visibility="collapsed",
        )
    with bc2:
        if st.button("🐛 Capture Bug", type="primary", use_container_width=True):
            if bug_note.strip():
                from floating_journal import _save_entry, _extract_tags, _detect_sentiment
                _save_entry(bug_note.strip(), "Logs", _extract_tags(bug_note.strip()) + ["bug"], _detect_sentiment(bug_note.strip()))
                try:
                    from audio_feedback import play
                    play("success")
                except Exception:
                    pass
                st.success("Bug report captured to journal.")
                st.rerun()

    if st.button("Refresh"):
        st.rerun()

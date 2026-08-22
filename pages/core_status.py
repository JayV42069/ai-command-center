"""Core Status page — wired to st4rboy_core.stats.system_status().

Enhanced: navigation hint, quick journal capture, audio feedback.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

from jarvis_theme import apply_jarvis_theme
from widget_lib import COLORS, status_pill

apply_jarvis_theme()


def _load_system_status():
    ws = Path(__file__).resolve().parent.parent.parent
    if str(ws) not in sys.path:
        sys.path.insert(0, str(ws))
    from st4rboy_core.stats import system_status, external_gate_stats
    from st4rboy_core.journal import read_recent, journal_stats
    from st4rboy_core.hive_runner import list_queued_tasks, process_queue
    return system_status, external_gate_stats, read_recent, journal_stats, list_queued_tasks, process_queue


def render_core_status() -> None:
    st.title("⚡ ST4RBOY Core Status")
    st.caption("Live spine: mode · pending · external gate · journal dual-write · Hermes · hive queue")

    # Navigation hint
    st.markdown(
        f'<div style="background:{COLORS["card"]}; border:1px solid {COLORS["border"]}; '
        f'border-radius:8px; padding:8px 14px; margin-bottom:14px; font-size:12px; '
        f'color:{COLORS["muted"]};">'
        f'💡 <b style="color:{COLORS["accent"]};">Pro tip:</b> Press '
        f'<kbd style="background:#1a2332; color:{COLORS["accent"]}; border:1px solid {COLORS["border"]}; '
        f'border-radius:3px; padding:1px 6px; font-size:10px;">⌘K</kbd> to jump anywhere · '
        f'<kbd style="background:#1a2332; color:{COLORS["accent"]}; border:1px solid {COLORS["border"]}; '
        f'border-radius:3px; padding:1px 6px; font-size:10px;">Ctrl+Shift+J</kbd> for quick journal</div>',
        unsafe_allow_html=True,
    )

    try:
        system_status, external_gate_stats, read_recent, journal_stats, list_queued_tasks, process_queue = (
            _load_system_status()
        )
    except Exception as e:
        st.error(f"Could not import st4rboy_core: {e}")
        return

    if st.button("🔄 Refresh", type="primary"):
        st.rerun()

    try:
        snap = system_status()
    except Exception as e:
        st.error(f"system_status() failed: {e}")
        return

    mode = snap.get("mode") or {}
    pending = snap.get("pending") or {}
    gate = snap.get("external_gate") or {}
    journal = snap.get("journal") or {}
    hermes = snap.get("hermes") or {}

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Strategy mode", mode.get("mode", "?"), mode.get("regime_profile") or "")
    c2.metric("Trading paused", "YES" if snap.get("trading_paused") else "NO")
    c3.metric("Preflight", "OK" if snap.get("preflight_ok") else "ISSUES")
    c4.metric(
        "External allow rate",
        f"{gate.get('allow_rate') if gate.get('allow_rate') is not None else 'n/a'}",
        f"A{gate.get('allowed', 0)} / B{gate.get('blocked', 0)}",
    )

    last_reg = snap.get("last_regime_decision") or {}
    if last_reg:
        st.info(
            f"Last regime pulse: **{last_reg.get('action')}** {last_reg.get('symbol')} · "
            f"regime={last_reg.get('regime')} ADX={last_reg.get('adx')} · "
            f"{(last_reg.get('reason') or '')[:120]}"
        )

    st.markdown("---")
    left, right = st.columns(2)

    with left:
        st.subheader("Pending bridge")
        st.write(
            {
                "exists": pending.get("exists"),
                "symbol": pending.get("symbol"),
                "action": pending.get("action"),
                "confidence": pending.get("confidence"),
                "source": pending.get("source"),
                "signal_id": pending.get("signal_id"),
                "path": pending.get("path"),
            }
        )
        st.subheader("Active symbols")
        st.write(mode.get("active_symbols") or [])

        st.subheader("Hermes")
        st.write({"mode": hermes.get("mode"), "detail": hermes.get("detail"), "data_home": hermes.get("data_home")})

    with right:
        st.subheader("Journal (local + Supabase)")
        sb = journal.get("supabase") or {}
        st.write(
            {
                "local_lines": journal.get("local_lines"),
                "mirror_failures_hist": journal.get("mirror_failures"),
                "supabase_configured": sb.get("configured"),
                "supabase_ready": sb.get("client_ready"),
                "table": sb.get("table"),
                "host": sb.get("url_host"),
            }
        )
        st.subheader("Event type counts (recent window)")
        st.json(journal.get("type_counts") or {})

        st.subheader("Top external block reasons")
        st.json(gate.get("top_block_reasons") or {})

    st.markdown("---")
    st.subheader("Hive queue")
    try:
        queued = list_queued_tasks()
        st.metric("Queued tasks", len(queued))
        if queued:
            st.caption(", ".join(p.name for p in queued[:12]))
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("▶ Process 1 task (dry-run)"):
                report = process_queue(max_tasks=1, dry_run=True)
                st.success(f"Dry-run processed: {report.get('processed_count', 0)}")
                st.json(report)
        with col_b:
            st.caption("Live Hermes dispatch: use CLI `python -m st4rboy_core hive-run --once` (can be slow via WSL).")
    except Exception as e:
        st.warning(f"Hive queue unavailable: {e}")

    st.markdown("---")
    st.subheader("Recent Core journal")
    try:
        recent = read_recent(15)
        st.json(recent)
    except Exception as e:
        st.warning(str(e))

    with st.expander("Raw system_status() JSON"):
        st.code(json.dumps(snap, indent=2, default=str))

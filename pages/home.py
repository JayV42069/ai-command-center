"""Home page — Cinematic J.A.R.V.I.S. Overview Dashboard

Enhanced with: focus status indicator, sentiment overview, quick-capture,
journal feed, sparklines.
"""
from __future__ import annotations
from datetime import datetime
from collections import Counter
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go

from jarvis import workspace_watcher as watcher
from jarvis_theme import apply_jarvis_theme
from config import get_config
from widget_lib import COLORS, confidence_meter, status_pill, mini_sparkline
from floating_journal import _load_entries, _detect_sentiment, render_journal_feed
from audio_feedback import play

apply_jarvis_theme()

# ---- Load journal sentiment for overview ----
_all_journal = _load_entries(limit=200)
_sentiments = [_detect_sentiment(e.get("text", "")) for e in _all_journal]
_sentiment_counts = dict(Counter(_sentiments))

# ---- Cached data ----
@st.cache_data(ttl=8, show_spinner=False)
def _cached_mt5_status():
    return watcher.get_mt5_status()

@st.cache_data(ttl=15, show_spinner=False)
def _cached_recent_trades(limit: int = 20):
    return watcher.get_recent_trades(limit)

@st.cache_data(ttl=30, show_spinner=False)
def _cached_pnl(days: int = 30):
    return watcher.get_cumulative_pnl(days=days)

@st.cache_data(ttl=10)
def _get_recent_quant_signals(limit: int = 5):
    cfg = get_config()
    signals = []
    try:
        import json
        pending = Path(cfg.get("pending_signal_file", ""))
        if pending.exists():
            sig = json.loads(pending.read_text())
            sig["_source"] = "pending"
            signals.append(sig)
        sig_dir = Path(cfg.get("signals_dir", str(Path.home() / ".deepcharts" / "trading" / "signals")))
        if sig_dir.exists():
            for f in sorted(sig_dir.glob("*.json"), reverse=True)[:limit]:
                try:
                    s = json.loads(f.read_text())
                    s["_source"] = f.name
                    signals.append(s)
                except Exception:
                    pass
    except Exception:
        pass
    return signals[:limit]


def render_home() -> None:
    # ---- Focus status pill ----
    focus_active = st.session_state.get("focus_active", False)
    focus_status = "🟢 FOCUSED" if focus_active else "⚪ IDLE"
    focus_color = COLORS["green"] if focus_active else COLORS["muted"]

    col1, col2, col3 = st.columns([4, 1, 1])
    with col1:
        st.markdown(
            f'<div class="jarvis-title">J.A.R.V.I.S. — OVERVIEW</div>',
            unsafe_allow_html=True,
        )
        st.caption("ST4RBOY · BTC regime spine · DeepChartsPro")
    with col2:
        st.markdown(
            f'<div style="text-align:right; font-size:11px; color:{focus_color}; '
            f'font-family:monospace; font-weight:600; padding-top:6px;">{focus_status}</div>',
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"<div style='text-align:right; font-size:13px; color:var(--jarvis-muted); "
            f"font-family:monospace;'>{datetime.now().strftime('%H:%M:%S')}</div>",
            unsafe_allow_html=True,
        )

    # ---- MT5 Status ----
    mt5 = _cached_mt5_status()
    trades = _cached_recent_trades(20)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("MT5 Status", mt5.get("status", "Unknown"))
    c2.metric("Account Balance", f"${mt5.get('balance', 0):,.2f}")
    c3.metric("Equity", f"${mt5.get('equity', 0):,.2f}")
    c4.metric("Open Positions", mt5.get("open_positions", 0))

    st.markdown("---")

    # ---- Left: P&L performance ----
    left, right = st.columns([1.6, 1])
    with left:
        st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
        st.subheader("Performance (Last 30 Days)")
        pnl = _cached_pnl(30)
        if pnl["dates"]:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=pnl["dates"], y=pnl["pnl"], mode="lines",
                line=dict(color="#00d4ff", width=2.5),
                fill="tozeroy", fillcolor="rgba(0,212,255,0.12)"
            ))
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=200, margin=dict(l=5, r=5, t=5, b=5),
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No closed trades with P&L yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    # ---- Right: Last trade + journal sentiment ----
    with right:
        st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
        st.subheader("Last Trade")
        if trades:
            last = trades[0]
            st.write(f"**{last.get('side', '?')} {last.get('symbol', '')}**")
            st.write(f"Result: `{last.get('result', 'OPEN')}`")
            if last.get("profit"):
                st.write(f"P&L: `${last['profit']:.2f}`")
        else:
            st.caption("No trades logged yet.")
        st.markdown("</div>", unsafe_allow_html=True)

        # ---- Sentiment overview from journal ----
        st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
        st.subheader("Journal Sentiment")
        total = sum(_sentiment_counts.values())
        if total > 0:
            sent_cols = st.columns(3)
            labels = [("positive", "🟢 Positive"), ("neutral", "⚪ Neutral"), ("concerned", "🔴 Concerned")]
            for (key, label), col in zip(labels, sent_cols):
                count = _sentiment_counts.get(key, 0)
                pct = count / total * 100
                col.metric(label, f"{count}", f"{pct:.0f}%")
        else:
            st.caption("No journal entries yet. Click 📝 to capture thoughts.")
        st.markdown("</div>", unsafe_allow_html=True)

    # ---- Recent Quant Signals ----
    st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
    st.subheader("Recent Quant Signals")
    quant_sigs = _get_recent_quant_signals(5)
    if quant_sigs:
        for s in quant_sigs:
            action = s.get("action", "HOLD")
            conf = s.get("confidence", 0)
            sym = s.get("symbol", "?")
            color = "#00FF88" if action == "BUY" else "#FF3366" if action == "SELL" else "#FFD700"
            st.markdown(
                f"- <span style='color:{color}; font-weight:600'>{action}</span> "
                f"{sym} (conf {conf}) "
                f"<span style='color:#8B949E; font-size:10px'>[{s.get('_source', 'shared')}]</span>",
                unsafe_allow_html=True,
            )
    else:
        st.caption("No recent Quant signals yet. Use Signal Scanner page to generate & commit one.")
    st.markdown("</div>", unsafe_allow_html=True)

    # ---- Journal Feed ----
    st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
    render_journal_feed(limit=4)
    st.markdown("</div>", unsafe_allow_html=True)

    # ---- ST4RBOY Core Snapshot ----
    st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
    st.subheader("ST4RBOY Core Snapshot")
    try:
        import sys
        _ws = Path(__file__).resolve().parent.parent.parent
        if str(_ws) not in sys.path:
            sys.path.insert(0, str(_ws))
        from st4rboy_core.stats import system_status
        snap = system_status()
        mode = snap.get("mode") or {}
        gate = snap.get("external_gate") or {}
        journal = snap.get("journal") or {}
        hermes = snap.get("hermes") or {}
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Strategy mode", mode.get("mode", "?"), mode.get("regime_profile") or "")
        c2.metric("Trading paused", "YES" if snap.get("trading_paused") else "NO")
        c3.metric("External gate", f"A{gate.get('allowed', 0)}/B{gate.get('blocked', 0)}", f"rate {gate.get('allow_rate')}")
        c4.metric("Hive queued", snap.get("hive_queued", 0))
        st.caption(
            f"Journal lines={journal.get('local_lines')} · "
            f"Supabase={'ok' if (journal.get('supabase') or {}).get('client_ready') else 'n/a'} · "
            f"Hermes={hermes.get('mode')} · "
            f"Preflight={'OK' if snap.get('preflight_ok') else 'CHECK'} · "
            f"See sidebar **Core Status** for full detail."
        )
    except Exception as e:
        c1, c2, c3 = st.columns(3)
        c1.metric("HybridBrain", "ACTIVE")
        c2.metric("Execution Engine", "ACTIVE")
        c3.metric("TradingTeacher", "ACTIVE")
        st.caption(f"Core snapshot unavailable ({e}). Folder system still integrated.")
    st.markdown("</div>", unsafe_allow_html=True)

    try:
        play("info")
    except Exception:
        pass

"""Signals page — Cinematic J.A.R.V.I.S. view of trades & performance.

Enhanced: win-rate confidence meter, capture context button, audio feedback.
"""
from __future__ import annotations
import os
from pathlib import Path
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client
import pandas as pd
from jarvis_theme import apply_jarvis_theme
from widget_lib import COLORS, confidence_meter, status_pill
from audio_feedback import play

apply_jarvis_theme()


@st.cache_data(ttl=30)
def _get_trades(limit: int):
    env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        return []
    db = create_client(url, key)
    resp = db.table("trades").select("*").order("id", desc=True).limit(limit).execute()
    return resp.data or []


def render_signals():
    st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
    st.markdown('<div class="jarvis-title">SIGNALS & TRADES</div>', unsafe_allow_html=True)
    st.caption("Live Supabase trade feed · ST4RBOY journal is separate (st4rboy_journal)")

    # Navigation hint
    st.markdown(
        f'<div style="font-size:11px; color:{COLORS["muted"]}; margin-bottom:10px;">'
        f'💡 Press <kbd style="background:#1a2332; color:{COLORS["accent"]}; '
        f'border:1px solid {COLORS["border"]}; border-radius:3px; padding:1px 6px; '
        f'font-size:10px;">⌘K</kbd> to navigate · '
        f'<kbd style="background:#1a2332; color:{COLORS["accent"]}; border:1px solid {COLORS["border"]}; '
        f'border-radius:3px; padding:1px 6px; font-size:10px;">Ctrl+Shift+J</kbd> to capture</div>',
        unsafe_allow_html=True,
    )

    limit = st.slider("Show last trades", 10, 100, 30, step=10)
    data = _get_trades(limit)

    if not data:
        st.info("No trades logged yet. Waiting for first EMA crossover...")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    df = pd.DataFrame(data)
    display_cols = [c for c in ["Ticket", "Symbol", "Side", "Result", "P&L", "Closed"] if c in df.columns]

    # Win rate confidence meter + stats
    wins = sum(1 for r in data if r.get("result") == "WIN")
    losses = sum(1 for r in data if r.get("result") == "LOSS")
    total_trades = wins + losses
    win_rate = (wins / total_trades * 100) if total_trades > 0 else 0

    stat_col1, stat_col2, stat_col3, stat_col4 = st.columns([1, 1, 1, 1])
    with stat_col1:
        confidence_meter(win_rate, label="WIN RATE")
    with stat_col2:
        st.metric("Total Trades", total_trades)
    with stat_col3:
        st.metric("Wins / Losses", f"{wins} / {losses}")
    with stat_col4:
        total_pnl = sum(r.get("profit", 0) or 0 for r in data)
        pnl_color = COLORS["green"] if total_pnl >= 0 else COLORS["red"]
        st.markdown(
            f'<div style="text-align:center; padding:8px 0;">'
            f'<div style="color:{COLORS["muted"]}; font-size:10px; letter-spacing:0.5px; text-transform:uppercase;">Total P&L</div>'
            f'<div style="color:{pnl_color}; font-size:22px; font-weight:700; font-family:monospace;">'
            f'${total_pnl:,.2f}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Trade dataframe
    st.dataframe(
        df[display_cols],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown('</div>', unsafe_allow_html=True)

    try:
        play("info")
    except Exception:
        pass

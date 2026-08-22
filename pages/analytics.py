"""Analytics Dashboard - Trade performance, equity curve, win rate, session heatmap."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

def render_analytics() -> None:
    """Analytics Dashboard - Trade performance, equity curve, win rate, session heatmap."""
    st.title("Analytics Dashboard")
    st.caption("Trade journal performance metrics and equity curve")

    JOURNAL_PATH = Path(__file__).resolve().parent.parent / "UnifiedTradingBot" / "logs" / "trades.jsonl"


    @st.cache_data(ttl=60)
    def load_trades() -> pd.DataFrame:
        if not JOURNAL_PATH.exists():
            return pd.DataFrame()
        rows = []
        with open(JOURNAL_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        df = pd.DataFrame(rows)
        if df.empty:
            return df
        if "exit_time" in df.columns:
            df["exit_dt"] = pd.to_datetime(df["exit_time"], errors="coerce")
            df = df.sort_values("exit_dt")
            df["cumulative_r"] = df["r_multiple"].cumsum()
            df["equity"] = 10000 + df["cumulative_r"] * 100
        return df


    df = load_trades()
    if df.empty:
        st.warning("No trades recorded yet. Start the bot to generate trade data.")
        st.stop()

    closed = df[df["status"] == "CLOSED"] if "status" in df.columns else df
    if closed.empty:
        st.warning("No closed trades yet.")
        st.stop()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Trades", len(closed))
    win_rate = (closed["r_multiple"] > 0).mean() if "r_multiple" in closed.columns else 0.0
    col2.metric("Win Rate", f"{win_rate*100:.1f}%")
    total_pnl = closed["pnl"].sum() if "pnl" in closed.columns else 0.0
    col3.metric("Total P&L", f"${total_pnl:.2f}")
    avg_r = closed["r_multiple"].mean() if "r_multiple" in closed.columns else 0.0
    col4.metric("Avg R Multiple", f"{avg_r:.2f}")

    st.markdown("---")
    st.subheader("Equity Curve")
    if "equity" in closed.columns:
        fig_equity = px.line(closed, x="exit_dt", y="equity", title="Account Equity Over Time")
        st.plotly_chart(fig_equity, use_container_width=True)

    st.subheader("Win Rate by Strategy")
    if "strategy" in closed.columns and "r_multiple" in closed.columns:
        strategy_stats = closed.groupby("strategy").agg(
            trades=("r_multiple", "count"),
            win_rate=("r_multiple", lambda x: (x > 0).mean()),
            avg_r=("r_multiple", "mean"),
        ).reset_index()
        fig_strategy = px.bar(strategy_stats, x="strategy", y="win_rate", color="avg_r",
                               title="Win Rate & Avg R by Strategy", labels={"win_rate": "Win Rate"})
        st.plotly_chart(fig_strategy, use_container_width=True)

    st.subheader("Trade Distribution by Session")
    if "session" in closed.columns:
        session_counts = closed["session"].value_counts().reset_index()
        session_counts.columns = ["Session", "Count"]
        fig_session = px.pie(session_counts, values="Count", names="Session", title="Trades per Session")
        st.plotly_chart(fig_session, use_container_width=True)

    st.subheader("R Multiple Distribution")
    if "r_multiple" in closed.columns:
        fig_r = px.histogram(closed, x="r_multiple", nbins=20, title="R Multiple Distribution")
        st.plotly_chart(fig_r, use_container_width=True)

    with st.expander("Raw Trade Data"):
        st.dataframe(closed.sort_values("exit_dt", ascending=False), use_container_width=True)

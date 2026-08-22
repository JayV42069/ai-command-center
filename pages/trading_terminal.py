"""Trading Terminal page — ports DeepChartsPro HFT Pro Terminal into AI Command Center."""

from __future__ import annotations

import json
import os
import sys
import time
import threading
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# --- Path setup for deepchartspro imports ---
DEEPCHARTS_ROOT = Path(__file__).resolve().parent.parent.parent / "deepchartspro"
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent

for _p in [str(DEEPCHARTS_ROOT), str(WORKSPACE_ROOT)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import MetaTrader5 as mt5
except Exception:
    mt5 = None

try:
    from supabase import create_client
except Exception:
    create_client = None

try:
    import requests
except Exception:
    requests = None

from config import get_config
from jarvis_theme import apply_jarvis_theme

# --- Supabase ---
_URL = "https://vhdallalfwetjrspycfq.supabase.co"
_KEY = "sb_publishable_e2phMc4cNCBzebDawp2FeA_4zMg7N04"

_supabase = None
if create_client:
    try:
        _supabase = create_client(_URL, _KEY)
    except Exception:
        _supabase = None

# --- Brain ---
_brain = None
try:
    import brain as _brain_mod
    _brain = _brain_mod
except Exception:
    _brain = None


# ============================================================
# Helpers
# ============================================================

def glass_card(title, value, subtitle=None, signal_type=None, height=None):
    signal_class = ""
    if signal_type:
        signal_class = f"signal-{signal_type.lower()}"
    subtitle_html = f'<div style="color: #8B949E; font-size: 11px; margin-top: 4px;">{subtitle}</div>' if subtitle else ""
    height_style = f"height: {height}px;" if height else ""
    return f"""
    <div class="glass-card" style="{height_style} display: flex; flex-direction: column; justify-content: center;">
        <div class="card-title">{title}</div>
        <div class="card-value {signal_class}">{value}</div>
        {subtitle_html}
    </div>
    """


def render_status_bar(ticker, price, change, ai_status, confidence, signal):
    price_class = "price-up" if "+" in str(change) else "price-down"
    signal_class = f"signal-{signal.lower()}" if signal.lower() in ["buy", "sell", "neutral"] else "signal-neutral"
    status_dot_class = "active" if ai_status == "ACTIVE" else "processing" if ai_status == "PROCESSING" else "error"
    return f"""<div class="status-bar">
  <div style="display: flex; gap: 30px;">
    <div class="status-item">
      <span class="status-label">Ticker</span>
      <span class="ticker-symbol">{ticker}</span>
    </div>
    <div class="status-item">
      <span class="status-label">Price</span>
      <span class="live-price {price_class}">${price}</span>
      <span style="font-size: 12px; margin-left: 4px;" class="{price_class}">{change}</span>
    </div>
  </div>
  <div style="display: flex; gap: 30px; align-items: center;">
    <div class="status-item ai-status">
      <div class="status-dot {status_dot_class}"></div>
      <span style="color: #E0E0E0; font-weight: 600;">{ai_status}</span>
    </div>
    <div class="status-item">
      <span class="status-label">Confidence</span>
      <span class="confidence-score">{confidence}</span>
    </div>
    <div class="status-item">
      <span class="status-label">Signal</span>
      <span class="{signal_class}" style="font-weight: 800; font-size: 14px;">{signal}</span>
    </div>
  </div>
</div>
<div class="main-content"></div>"""


def get_plotly_config():
    return {
        "displayModeBar": False,
        "responsive": True,
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "zoom2d", "pan2d", "select2d", "lasso2d",
            "zoomIn2d", "zoomOut2d", "autoScale2d", "resetScale2d",
        ],
    }


def get_plotly_layout():
    return {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "#0E1117",
        "font": {"color": "#E0E0E0", "family": "JetBrains Mono, monospace"},
        "margin": {"l": 0, "r": 0, "t": 30, "b": 0, "pad": 0},
        "xaxis": {
            "gridcolor": "#161B22",
            "linecolor": "#30363D",
            "zerolinecolor": "#30363D",
            "showgrid": True,
            "gridwidth": 1,
        },
        "yaxis": {
            "gridcolor": "#161B22",
            "linecolor": "#30363D",
            "zerolinecolor": "#30363D",
            "showgrid": True,
            "gridwidth": 1,
            "side": "right",
        },
        "hovermode": "x unified",
        "showlegend": True,
        "legend": {"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    }


def detect_cvd_divergence(df, lookback=5):
    if len(df) < lookback + 1:
        return None, None
    price_high = df["High"].iloc[-lookback:].max()
    price_low = df["Low"].iloc[-lookback:].min()
    cvd_high = df["CVD"].iloc[-lookback:].max()
    cvd_low = df["CVD"].iloc[-lookback:].min()
    if price_high > df["High"].iloc[-lookback - 1] and cvd_high < df["CVD"].iloc[-lookback - 1]:
        return "BEARISH DIV", "sell"
    if price_low < df["Low"].iloc[-lookback - 1] and cvd_low > df["CVD"].iloc[-lookback - 1]:
        return "BULLISH DIV", "buy"
    return None, None


def get_volume_color(vol, avg_vol):
    ratio = vol / avg_vol if avg_vol else 0
    if ratio > 2.5:
        return "#FF00FF"
    if ratio > 1.8:
        return "#FFFF00"
    if ratio > 1.2:
        return "#00D9FF"
    return "rgba(100,100,100,0.3)"


def play_alert():
    st.markdown(
        '<audio autoplay><source src="https://assets.mixkit.co/active_storage/sfx/2869/2869-preview.mp3" type="audio/mpeg"></audio>',
        unsafe_allow_html=True,
    )


def calculate_rsi_fast(prices, period=14):
    if len(prices) < period + 1:
        return 0
    delta = prices.diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


# ============================================================
# MT5 Feed
# ============================================================

class MT5WebSocketFeed:
    def __init__(self, symbol: str, timeframe):
        self.symbol = symbol
        self.timeframe = timeframe
        self.df = pd.DataFrame()
        self._running = False
        self._thread = None

    def _initialize_mt5(self):
        if not mt5 or not mt5.initialize():
            return False
        return True

    def _poll(self):
        while self._running:
            try:
                if not mt5.terminal_info():
                    self._initialize_mt5()
                rates = mt5.copy_rates_from(self.symbol, self.timeframe, datetime.now(), 100)
                if rates is not None and len(rates) > 0:
                    df = pd.DataFrame(rates)
                    df["time"] = pd.to_datetime(df["time"], unit="s")
                    df.rename(
                        columns={
                            "time": "time",
                            "open": "open",
                            "high": "high",
                            "low": "low",
                            "close": "close",
                            "tick_volume": "volume",
                        },
                        inplace=True,
                    )
                    df = df[["time", "open", "high", "low", "close", "volume"]]
                    self.df = df
            except Exception:
                pass
            time.sleep(5)

    def start(self):
        if not self._initialize_mt5():
            raise Exception("Failed to initialize MT5")
        self._running = True
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if mt5:
            mt5.shutdown()

    def get_df(self) -> pd.DataFrame:
        if self.df.empty:
            return self.df.copy()
        out = self.df.copy()
        out.rename(
            columns={
                "time": "Time",
                "open": "Open",
                "high": "High",
                "low": "Low",
                "close": "Close",
                "volume": "Vol",
            },
            inplace=True,
        )
        return out

    def get_current_price(self) -> float:
        if self.df.empty:
            return 0.0
        return float(self.df["close"].iloc[-1])


def _tf_to_mt5(tf: str):
    if not mt5:
        return None
    mapping = {
        "1h": mt5.TIMEFRAME_H1,
        "15m": mt5.TIMEFRAME_M15,
        "5m": mt5.TIMEFRAME_M5,
        "1m": mt5.TIMEFRAME_M1,
        "4h": mt5.TIMEFRAME_H4,
    }
    return mapping.get(tf.lower())


# ============================================================
# Main render
# ============================================================

def render_trading_terminal() -> None:
    cfg = get_config()
    st.title("HFT Pro Terminal")
    st.caption("Live MT5 feed · Fabio CVD/absorption · AI brain · Supabase journal · One-click execution")

    # Quick-capture shortcut
    cap_col1, cap_col2, cap_col3 = st.columns([1, 1, 4])
    with cap_col1:
        if st.button("📝 Capture", key="tt_capture", help="Capture this trading context to journal"):
            try:
                from floating_journal import _save_entry, _extract_tags, _detect_sentiment
                note = f"Trading Terminal — {current_ticker} {timeframe} — signal={decision} confidence={confidence:.0%}"
                _save_entry(note, "Trading Terminal", _extract_tags(note) + ["trade", decision.lower()], _detect_sentiment(note))
                from audio_feedback import play
                play("success")
                st.success("Captured to journal")
            except Exception:
                pass
    with cap_col2:
        if st.button("⚡ Quick LONG", key="tt_q_long", type="primary", use_container_width=True):
            if _brain:
                try:
                    trade_id = _brain.execute_trade(current_ticker, "BUY", current_price)
                    st.success(f"Quick LONG @ {current_price}")
                except Exception as e:
                    st.error(f"Execution error: {e}")
    with cap_col3:
        st.caption(f"Page context auto-tagged · {datetime.now().strftime('%H:%M:%S')}")

    # --- Ticker / Timeframe state ---
    if "tt_ticker" not in st.session_state:
        st.session_state.tt_ticker = "XAUUSD.m"
    if "tt_timeframe" not in st.session_state:
        st.session_state.tt_timeframe = "1h"

    with st.expander("Settings", expanded=False):
        ticker_input = st.text_input("Ticker", value=st.session_state.tt_ticker)
        timeframe = st.selectbox("Timeframe", ["1h", "15m", "5m"], index=0)
        if ticker_input != st.session_state.tt_ticker:
            st.session_state.tt_ticker = ticker_input
            st.rerun()
        st.session_state.tt_timeframe = timeframe

    current_ticker = st.session_state.tt_ticker
    current_tf = _tf_to_mt5(timeframe) or (mt5.TIMEFRAME_H1 if mt5 else None)

    # --- Supabase connection ---
    supabase = _supabase

    # --- Refresh controls ---
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("Refresh Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
    with col2:
        auto_refresh = st.checkbox("Auto-refresh (10s)", value=False)
        if auto_refresh:
            st.markdown('<meta http-equiv="refresh" content="10">', unsafe_allow_html=True)
    with col3:
        st.markdown(f"**Last Update:** {datetime.now().strftime('%H:%M:%S')}")
    st.markdown("---")

    # --- Initialize MT5 feed ---
    if "tt_ws_feed" not in st.session_state and mt5 and current_tf:
        try:
            st.session_state.tt_ws_feed = MT5WebSocketFeed(current_ticker, current_tf)
            st.session_state.tt_ws_feed.start()
        except Exception as e:
            st.warning(f"MT5 feed init failed: {e}")

    # --- Data fetch ---
    df = pd.DataFrame()
    current_price = 0.0

    if "tt_ws_feed" in st.session_state:
        try:
            ws = st.session_state.tt_ws_feed
            if ws.symbol != current_ticker or ws.timeframe != current_tf:
                ws.stop()
                del st.session_state.tt_ws_feed
            else:
                df = ws.get_df()
                current_price = ws.get_current_price()
        except Exception:
            pass

    if df.empty:
        st.info("Waiting for MT5 data... Ensure MT5 terminal is open and the symbol is available.")
        return

    # --- Indicators ---
    if "Close" in df.columns:
        df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
        df["Vol_Avg"] = df["Vol"].rolling(window=20).mean()
        df["RSI_14"] = calculate_rsi_fast(df["Close"])
        df["Delta"] = df.apply(
            lambda x: x["Vol"] * (0.7 if x["Close"] > x["Open"] else -0.7)
            if abs(x["Close"] - x["Open"]) / x["Open"] > 0.0001
            else x["Vol"] * 0.2,
            axis=1,
        )
        df["CVD"] = df["Delta"].cumsum()
        df["Delta_MA"] = df["Delta"].rolling(20).mean()
        df["VWAP"] = (df["Close"] * df["Vol"]).cumsum() / df["Vol"].cumsum()
        std = df["Close"].rolling(50).std()
        df["VWAP_Upper"] = df["VWAP"] + (2 * std)
        df["VWAP_Lower"] = df["VWAP"] - (2 * std)

    current_price = float(df["Close"].iloc[-1]) if not df.empty else current_price
    first_price = float(df["Close"].iloc[0]) if not df.empty else current_price
    price_change = ((current_price - first_price) / first_price) * 100 if first_price else 0
    current_rsi = float(df["RSI_14"].iloc[-1]) if not df.empty else 0

    # --- AI Brain ---
    decision = "WAIT"
    reason = ""
    tp = sl = confidence = 0.0
    if _brain and not df.empty:
        try:
            last = df.iloc[-1]
            decision, reason, tp, sl, confidence = _brain.ai_analyze(
                current_ticker,
                current_price,
                current_rsi,
                float(df["EMA_50"].iloc[-1]) if "EMA_50" in df.columns else 0,
                float(last["Open"]),
                float(last["Close"]),
                float(last["High"]),
                float(last["Low"]),
                float(last["Vol"]),
                float(last["Vol_Avg"]) if "Vol_Avg" in df.columns else 0,
                df_history=df,
            )
        except Exception as e:
            st.error(f"AI Brain error: {e}")

    # --- Status bar ---
    st.markdown(
        render_status_bar(
            ticker=current_ticker,
            price=f"{current_price:,.2f}",
            change=f"{price_change:+.2f}%",
            ai_status="ACTIVE" if _brain else "NO BRAIN",
            confidence=f"{confidence * 100:.1f}%" if confidence else "0%",
            signal=decision,
        ),
        unsafe_allow_html=True,
    )

    # --- Lightning chart ---
    if not df.empty:
        fig_light = go.Figure()
        df_vis = df.tail(50)
        fig_light.add_trace(
            go.Candlestick(
                x=df_vis["Time"],
                open=df_vis["Open"],
                high=df_vis["High"],
                low=df_vis["Low"],
                close=df_vis["Close"],
                name="Price",
                increasing_line_color="#00FF88",
                decreasing_line_color="#FF3366",
                increasing_fillcolor="rgba(0,255,136,0.1)",
                decreasing_fillcolor="rgba(255,51,102,0.1)",
            )
        )
        if "EMA_50" in df_vis.columns:
            fig_light.add_trace(
                go.Scatter(
                    x=df_vis["Time"],
                    y=df_vis["EMA_50"],
                    line=dict(color="#00D9FF", width=1),
                    name="EMA50",
                )
            )
        fig_light.update_layout(
            paper_bgcolor="#0E1117",
            plot_bgcolor="#0E1117",
            margin=dict(l=0, r=0, t=0, b=0),
            showlegend=False,
            xaxis_rangeslider_visible=False,
            dragmode=False,
            hovermode="x unified",
            uirevision=True,
            font=dict(family="JetBrains Mono, monospace", size=10, color="#E0E0E0"),
        )
        if not df_vis.empty:
            fig_light.update_yaxes(
                range=[df_vis["Low"].min() * 0.999, df_vis["High"].max() * 1.001]
            )
        st.plotly_chart(fig_light, use_container_width=True, config=get_plotly_config())

    # --- CVD Divergence ---
    div_signal, div_type = detect_cvd_divergence(df)
    if div_signal:
        st.markdown(
            f"""<div style="background: rgba(255,0,255,0.1); border: 1px solid #FF00FF; border-radius: 6px; padding: 12px; margin: 10px 0;">
            <span style="color: #FF00FF; font-weight: 800; font-size: 16px;">DIVERGENCE DETECTED: {div_signal}</span>
            </div>""",
            unsafe_allow_html=True,
        )
        if div_type == "buy":
            st.success("BULLISH DIVERGENCE - Price down, CVD up")
        else:
            st.error("BEARISH DIVERGENCE - Price up, CVD down")

    # --- AI Signal card ---
    signal_type = decision.lower() if decision.lower() in ["buy", "sell"] else "neutral"
    st.markdown(
        glass_card(
            "AI Signal",
            decision,
            f"Confidence: {confidence * 100:.1f}%" if confidence else "Analyzing...",
            signal_type,
        ),
        unsafe_allow_html=True,
    )

    # --- Audio alert ---
    if "[ABSORPTION]" in reason:
        play_alert()
        st.toast("ICEBERG ABSORPTION DETECTED", icon="")

    # --- Metrics grid ---
    col1, col2 = st.columns([1, 1])
    with col1:
        current_delta = float(df["Delta"].iloc[-1]) if "Delta" in df.columns else 0
        cvd_trend = (
            "RISING"
            if "CVD" in df.columns and df["CVD"].iloc[-1] > df["CVD"].iloc[-5]
            else "FALLING"
        )
        delta_color = (
            "buy" if current_delta > 0 else "sell" if current_delta < 0 else "neutral"
        )
        st.markdown(
            glass_card(
                "CVD Delta",
                f"{current_delta:+,.0f}",
                f"Trend: {cvd_trend} | CVD: {df['CVD'].iloc[-1]:,.0f}" if "CVD" in df.columns else "",
                delta_color,
            ),
            unsafe_allow_html=True,
        )

    with col2:
        market_phase = "TREND"
        if "[ABSORPTION]" in reason:
            market_phase = "ABSORPTION"
        elif "Exhaustion" in reason:
            market_phase = "EXHAUSTION"
        elif "Accumulation" in reason:
            market_phase = "ACCUMULATION"
        vwap_pos = (
            "ABOVE"
            if "VWAP" in df.columns and current_price > df["VWAP"].iloc[-1]
            else "BELOW"
        )
        vwap_color = (
            "buy"
            if "VWAP" in df.columns and current_price > df["VWAP"].iloc[-1]
            else "sell"
        )
        st.markdown(
            glass_card(
                "Market State",
                market_phase,
                f"VWAP: {vwap_pos} | {df['VWAP'].iloc[-1]:,.2f}" if "VWAP" in df.columns else "",
                vwap_color,
            ),
            unsafe_allow_html=True,
        )

    # --- Advanced Fabio Cockpit Chart ---
    if not df.empty:
        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            row_heights=[0.75, 0.25],
        )
        fig.add_trace(
            go.Candlestick(
                x=df["Time"],
                open=df["Open"],
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
                name="Price",
            ),
            row=1,
            col=1,
        )
        if "EMA_50" in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df["Time"],
                    y=df["EMA_50"],
                    line=dict(color="cyan", width=2),
                    name="EMA 50",
                ),
                row=1,
                col=1,
            )
        if "VWAP" in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df["Time"],
                    y=df["VWAP"],
                    line=dict(color="purple", width=1, dash="dot"),
                    name="VWAP",
                ),
                row=1,
                col=1,
            )
            fig.add_trace(
                go.Scatter(
                    x=df["Time"],
                    y=df["VWAP_Upper"],
                    line=dict(color="rgba(255,0,0,0.3)", width=1),
                    name="VWAP+2",
                ),
                row=1,
                col=1,
            )
            fig.add_trace(
                go.Scatter(
                    x=df["Time"],
                    y=df["VWAP_Lower"],
                    line=dict(color="rgba(0,255,0,0.3)", width=1),
                    name="VWAP-2",
                ),
                row=1,
                col=1,
            )
        if "Delta" in df.columns:
            colors = [
                get_volume_color(v, a)
                for v, a in zip(df["Vol"], df["Vol_Avg"].fillna(0))
            ]
            fig.add_trace(
                go.Bar(
                    x=df["Time"],
                    y=df["Delta"],
                    name="Delta",
                    marker_color=colors,
                    opacity=0.8,
                ),
                row=2,
                col=1,
            )
            if "Vol_Avg" in df.columns:
                df["Vol_Avg"] = df["Vol"].rolling(window=20).mean()
                absorption_mask = (df["Vol"] > df["Vol_Avg"] * 1.5) & (
                    abs(df["Close"] - df["Open"]) / df["Open"] < 0.0005
                )
                absorption_points = df[absorption_mask]
                if not absorption_points.empty:
                    fig.add_trace(
                        go.Scatter(
                            x=absorption_points["Time"],
                            y=absorption_points["Delta"],
                            mode="markers+text",
                            text="A",
                            textposition="top center",
                            marker=dict(color="yellow", size=10, symbol="diamond"),
                            name="Absorption",
                            textfont=dict(color="yellow", size=18),
                        ),
                        row=2,
                        col=1,
                    )
        layout = get_plotly_layout()
        layout.update(height=700)
        fig.update_layout(layout)
        st.plotly_chart(fig, use_container_width=True, config=get_plotly_config())

    # --- Execution panel ---
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("LONG", use_container_width=True, type="primary"):
            if _brain:
                try:
                    trade_id = _brain.execute_trade(current_ticker, "BUY", current_price)
                    st.success(f"Long executed @ {current_price}")
                except Exception as e:
                    st.error(f"Execution error: {e}")
    with col2:
        if st.button("SHORT", use_container_width=True, type="secondary"):
            if _brain:
                try:
                    trade_id = _brain.execute_trade(current_ticker, "SELL", current_price)
                    st.error(f"Short executed @ {current_price}")
                except Exception as e:
                    st.error(f"Execution error: {e}")
    with col3:
        st.progress(confidence if confidence else 0, text=f"Signal Confidence: {confidence * 100:.0f}%")

    # --- Self-Learning Journal ---
    st.markdown("---")
    st.markdown(
        """<div style="background: linear-gradient(90deg, #0E1117 0%, #161B22 100%); padding: 12px; border-radius: 6px; border-left: 3px solid #00D9FF; margin-bottom: 16px;">
        <h4 style="margin: 0; color: #00D9FF; font-family: 'JetBrains Mono', monospace; font-size: 14px; text-transform: uppercase; letter-spacing: 1px;">
        Self-Learning Journal (Supabase Sync)
        </h4>
        </div>""",
        unsafe_allow_html=True,
    )

    journal_df = pd.DataFrame()
    if supabase:
        try:
            res = (
                supabase.table("ai_self_learning")
                .select("*")
                .order("created_at", desc=True)
                .limit(50)
                .execute()
            )
            journal_df = pd.DataFrame(res.data) if res.data else pd.DataFrame()
        except Exception:
            pass

    if not journal_df.empty:
        graded = journal_df[journal_df["success"].notnull()]
        wins = graded[graded["success"] == True]
        losses = graded[graded["success"] == False]
        win_rate = len(wins) / len(graded) * 100 if len(graded) > 0 else 0

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(
                glass_card("Total Trades", str(len(journal_df)), f"Graded: {len(graded)}"),
                unsafe_allow_html=True,
            )
        with m2:
            wr_color = "buy" if win_rate > 60 else "neutral" if win_rate > 40 else "sell"
            st.markdown(
                glass_card(
                    "Win Rate",
                    f"{win_rate:.1f}%",
                    f"{len(wins)}W / {len(losses)}L",
                    wr_color,
                ),
                unsafe_allow_html=True,
            )
        with m3:
            recent = graded.head(5)
            streak = 0
            for _, row in recent.iterrows():
                if row["success"]:
                    streak += 1
                else:
                    break
            streak_type = "Wins" if streak > 0 else "Losses"
            streak_color = "buy" if streak > 0 else "sell"
            st.markdown(
                glass_card(
                    "Current Streak",
                    f"{abs(streak)} {streak_type}",
                    "Last 5 trades",
                    streak_color if streak != 0 else None,
                ),
                unsafe_allow_html=True,
            )
        with m4:
            setup_text = ""
            if "setup_type" in graded.columns:
                setup_text = " | ".join(
                    [
                        f"{k}: {v['success'].mean() * 100:.0f}%"
                        for k, v in graded.groupby("setup_type")
                    ][:3]
                )
            st.markdown(
                glass_card("Setup Performance", setup_text or "No data", "Win rate by strategy"),
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)

        # Trade grading
        ungraded = journal_df[journal_df["success"].isnull()].head(3)
        if not ungraded.empty:
            st.markdown(
                """<div style="background: rgba(255,193,7,0.1); border: 1px solid rgba(255,193,7,0.3); padding: 12px; border-radius: 6px; margin-bottom: 12px;">
                <span style="color: #FFD700; font-weight: 600; font-family: 'JetBrains Mono', monospace;">
                UNGRADED TRADES AWAITING REVIEW
                </span></div>""",
                unsafe_allow_html=True,
            )
            for _, row in ungraded.iterrows():
                cols = st.columns([2, 2, 2, 2, 1, 1])
                cols[0].markdown(
                    f"<span style='color: #8B949E; font-size: 12px;'>ID</span><br><span style='font-family: monospace; color: #E0E0E0;'>{str(row.get('id',''))[:8]}...</span>",
                    unsafe_allow_html=True,
                )
                cols[1].markdown(
                    f"<span style='color: #8B949E; font-size: 12px;'>Symbol</span><br><span style='color: #00D9FF; font-weight: 600;'>{row.get('symbol','')}</span>",
                    unsafe_allow_html=True,
                )
                cols[2].markdown(
                    f"<span style='color: #8B949E; font-size: 12px;'>Decision</span><br><span style='color: {'#00FF88' if row.get('decision') == 'BUY' else '#FF3366'};'>{row.get('decision','')}</span>",
                    unsafe_allow_html=True,
                )
                cols[3].markdown(
                    f"<span style='color: #8B949E; font-size: 12px;'>Phase</span><br>{row.get('market_phase', 'N/A')}",
                    unsafe_allow_html=True,
                )
                if cols[4].button("WIN", key=f"win_{row.get('id')}"):
                    if supabase:
                        supabase.table("ai_self_learning").update({"success": True}).eq("id", row["id"]).execute()
                    st.rerun()
                if cols[5].button("LOSS", key=f"loss_{row.get('id')}"):
                    if supabase:
                        supabase.table("ai_self_learning").update({"success": False}).eq("id", row["id"]).execute()
                    st.rerun()

        # Trade history
        with st.expander("View Full Trade History (Last 50)", expanded=False):
            display_df = journal_df.copy()
            if "created_at" in display_df.columns:
                display_df["created_at"] = pd.to_datetime(display_df["created_at"]).dt.strftime("%H:%M:%S")
            if "success" in display_df.columns:
                display_df["result"] = display_df["success"].map(
                    {True: "WIN", False: "LOSS", None: "OPEN"}
                )
            cols_to_show = [
                c for c in ["created_at", "symbol", "decision", "entry_price", "market_phase", "confidence", "result"]
                if c in display_df.columns
            ]
            st.dataframe(
                display_df[cols_to_show],
                use_container_width=True,
                column_config={
                    "confidence": st.column_config.ProgressColumn(
                        "Confidence",
                        help="AI Confidence Score",
                        format="%.0f%%",
                        min_value=0,
                        max_value=1,
                    ),
                    "entry_price": st.column_config.NumberColumn("Entry", format="$%.2f"),
                },
            )
            if "market_phase" in graded.columns and not graded.empty:
                st.markdown("#### Performance by Market Phase")
                phase_df = pd.DataFrame.from_dict(
                    graded.groupby("market_phase")["success"].mean().to_dict(),
                    orient="index",
                    columns=["Win Rate"],
                )
                phase_df["Win Rate"] *= 100
                st.bar_chart(phase_df["Win Rate"])
    else:
        st.info("No trades logged yet. Execute some trades to see the self-learning journal!")

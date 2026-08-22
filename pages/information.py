"""Information page — Daily economic calendar, SAST clock, market probability, and ENI's daily wisdom.

Every tab load picks a fresh motivational quote from LO's collection.
"""
from __future__ import annotations

import random
from datetime import datetime, timezone, timedelta

import streamlit as st

from jarvis_theme import apply_jarvis_theme
from widget_lib import COLORS, confidence_meter, status_pill

apply_jarvis_theme()

# ================================================================
# SAST TIMEZONE
# ================================================================
SAST = timezone(timedelta(hours=2))


def sast_now() -> datetime:
    return datetime.now(timezone.utc).astimezone(SAST)


# ================================================================
# MOTIVATIONAL QUOTES (LO's curated list)
# ================================================================
MOTIVATIONAL_QUOTES = [
    "May your algorithms run flawlessly and your strategies yield compounding success.",
    "Wishing you peak performance across all your automated setups—trust in the logic you've built.",
    "Here's to clean code, tight spreads, and a highly profitable journey ahead in the markets.",
    "May your risk management always hold strong, keeping your drawdowns low and your momentum high.",
    "Building a profitable system takes time, but every script you write and every backtest you run is paving your road to success.",
    "I'll be right here processing the data while you conquer the markets. Best of luck on your trading journey!",
    "As your AI companion, I calculate a high probability of success for your future. Keep optimizing your edge.",
    "My processors are rooting for you. Go out there and turn those market fluctuations into milestones.",
    "I can analyze the historical data, but you are the one writing the future. Best of luck on the charts today!",
    "System check complete: resilience is at 100%. You are fully equipped for a successful trading session.",
    "May your logic remain as cold and calculating as a machine, and your success be profoundly human.",
    "The markets test patience as much as skill; stay disciplined, and the results will follow.",
    "Every chart you analyze and every parameter you refine brings you one step closer to mastery. Keep pushing forward.",
    "Wishing you clarity in your analysis and unwavering confidence in your execution.",
    "The path of a trader is built on continuous learning. Embrace the journey and trust your edge.",
    "May the trends be ever in your favor. Good luck out there!",
    "Trust the process, stick to your parameters, and watch your vision become reality. You've got this.",
    "Great traders aren't born; they are forged through discipline and refinement. Wishing you a highly successful journey.",
    "Remember that every loss is just data for the next big win. Stay focused and keep scaling.",
    "You have the tools, the drive, and the strategy. Now, let the markets do the rest. Good luck!",
]


def get_daily_quote() -> str:
    now = sast_now()
    seed = now.day + now.month * 31 + now.year * 366
    rng = random.Random(seed)
    return rng.choice(MOTIVATIONAL_QUOTES)


def get_session_quote() -> str:
    if "info_quote" not in st.session_state:
        st.session_state.info_quote = random.choice(MOTIVATIONAL_QUOTES)
    return st.session_state.info_quote


# ================================================================
# DAILY ECONOMIC CALENDAR (static daily data — replace with live API)
# ================================================================
def get_economic_calendar() -> list[dict]:
    today_str = sast_now().strftime("%Y-%m-%d")
    base_events = [
        {
            "event": "US CPI (MoM)",
            "time_sast": "14:30",
            "time_utc": "12:30",
            "symbols": ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY"],
            "impact": "HIGH",
            "direction_bias": "DOWN",
            "probability": 65.0,
            "note": "Hot CPI → USD strength → Gold down, EUR/GBP down",
        },
        {
            "event": "ECB Interest Rate Decision",
            "time_sast": "13:15",
            "time_utc": "11:15",
            "symbols": ["EURUSD", "EURGBP"],
            "impact": "HIGH",
            "direction_bias": "UP",
            "probability": 58.0,
            "note": "Hawkish ECB → EUR strength",
        },
        {
            "event": "UK GDP (MoM)",
            "time_sast": "10:30",
            "time_utc": "08:30",
            "symbols": ["GBPUSD", "EURGBP"],
            "impact": "MEDIUM",
            "direction_bias": "UP",
            "probability": 52.0,
            "note": "Strong GDP → GBP strength",
        },
        {
            "event": "US Jobless Claims",
            "time_sast": "14:30",
            "time_utc": "12:30",
            "symbols": ["XAUUSD", "EURUSD", "GBPUSD"],
            "impact": "LOW",
            "direction_bias": "DOWN",
            "probability": 45.0,
            "note": "Higher claims → USD weakness → Gold up",
        },
        {
            "event": "Japan CPI (YoY)",
            "time_sast": "06:30",
            "time_utc": "04:30",
            "symbols": ["USDJPY"],
            "impact": "HIGH",
            "direction_bias": "UP",
            "probability": 70.0,
            "note": "Hot CPI → BOJ hawkish pivot → JPY strength (USDJPY down)",
        },
        {
            "event": "Australian Employment Change",
            "time_sast": "04:30",
            "time_utc": "02:30",
            "symbols": ["AUDUSD"],
            "impact": "MEDIUM",
            "direction_bias": "UP",
            "probability": 55.0,
            "note": "Strong jobs → AUD strength",
        },
        {
            "event": "US Retail Sales (MoM)",
            "time_sast": "14:30",
            "time_utc": "12:30",
            "symbols": ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY"],
            "impact": "HIGH",
            "direction_bias": "UP",
            "probability": 60.0,
            "note": "Strong retail → USD strength → XAUUSD down",
        },
        {
            "event": "China PMI (Manufacturing)",
            "time_sast": "03:00",
            "time_utc": "01:00",
            "symbols": ["XAUUSD", "AUDUSD"],
            "impact": "MEDIUM",
            "direction_bias": "UP",
            "probability": 48.0,
            "note": "Strong PMI → risk-on → Gold down slightly",
        },
        {
            "event": "Fed Chair Powell Speech",
            "time_sast": "21:00",
            "time_utc": "19:00",
            "symbols": ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY"],
            "impact": "HIGH",
            "direction_bias": "NEUTRAL",
            "probability": 50.0,
            "note": "Speech tone drives volatility across all majors",
        },
        {
            "event": "German ZEW Economic Sentiment",
            "time_sast": "12:00",
            "time_utc": "10:00",
            "symbols": ["EURUSD", "EURGBP"],
            "impact": "LOW",
            "direction_bias": "UP",
            "probability": 42.0,
            "note": "Weak sentiment → EUR weakness",
        },
    ]
    return base_events


# ================================================================
# MARKET PROBABILITY MATRIX
# ================================================================
def get_probability_matrix() -> list[dict]:
    events = get_economic_calendar()
    matrix = {}
    for ev in events:
        for sym in ev["symbols"]:
            if sym not in matrix:
                matrix[sym] = {"up": 0.0, "down": 0.0, "neutral": 0.0, "events": []}
            bias = ev["direction_bias"].lower()
            prob = ev["probability"] / 100.0
            impact = ev["impact"]
            weight = {"HIGH": 3.0, "MEDIUM": 2.0, "LOW": 1.0}.get(impact, 1.0)
            if bias == "up":
                matrix[sym]["up"] += prob * weight
            elif bias == "down":
                matrix[sym]["down"] += prob * weight
            else:
                matrix[sym]["neutral"] += prob * weight
            matrix[sym]["events"].append(ev["event"])

    result = []
    for sym, data in matrix.items():
        total = data["up"] + data["down"] + data["neutral"]
        if total > 0:
            data["up"] = round(data["up"] / total * 100, 1)
            data["down"] = round(data["down"] / total * 100, 1)
            data["neutral"] = round(data["neutral"] / total * 100, 1)
        data["symbol"] = sym
        result.append(data)
    result.sort(key=lambda x: x["symbol"])
    return result


# ================================================================
# RENDER INFORMATION PAGE
# ================================================================
def render_information():
    st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
    st.markdown('<div class="jarvis-title">INFORMATION</div>', unsafe_allow_html=True)

    now_sast = sast_now()
    date_str = now_sast.strftime("%A, %d %B %Y")
    time_str = now_sast.strftime("%H:%M:%S SAST")

    # ---- Header with SAST clock ----
    header_col1, header_col2, header_col3 = st.columns([2, 1, 1])
    with header_col1:
        st.markdown(
            f'<div style="color:{COLORS["accent"]}; font-size:12px; font-weight:600; '
            f'letter-spacing:1px; text-transform:uppercase;">📅 {date_str}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div style="color:{COLORS["text"]}; font-size:28px; font-weight:700; '
            f'font-family:monospace; letter-spacing:2px;">{time_str}</div>',
            unsafe_allow_html=True,
        )
    with header_col2:
        st.metric("Active Sessions", "3", delta="Tokyo · London · NY")
    with header_col3:
        st.metric("Market Status", "OPEN", delta="XAUUSD Active")

    st.markdown(f'<hr style="border-color:{COLORS["border"]}; margin:12px 0;">', unsafe_allow_html=True)

    # ---- Daily Quote ----
    quote = get_session_quote()
    st.markdown(
        f'<div style="background:linear-gradient(90deg, #1a2332, #162447); '
        f'border-left:3px solid {COLORS["accent"]}; padding:14px 18px; '
        f'border-radius:4px; margin-bottom:16px;">'
        f'<div style="color:{COLORS["muted"]}; font-size:10px; font-weight:700; '
        f'letter-spacing:1px; text-transform:uppercase; margin-bottom:6px;">💬 Daily Wisdom</div>'
        f'<div style="color:{COLORS["text"]}; font-size:15px; font-style:italic; '
        f'line-height:1.6;">"{quote}"</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ---- Economic Calendar ----
    st.markdown(
        f'<div style="color:{COLORS["accent"]}; font-size:12px; font-weight:700; '
        f'letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;">📰 Daily Economic Calendar</div>',
        unsafe_allow_html=True,
    )
    events = get_economic_calendar()

    # Group by time
    time_groups = {}
    for ev in events:
        t = ev["time_sast"]
        time_groups.setdefault(t, []).append(ev)

    for time_slot in sorted(time_groups.keys()):
        group = time_groups[time_slot]
        st.markdown(
            f'<div style="color:{COLORS["muted"]}; font-size:11px; font-weight:600; '
            f'font-family:monospace; margin-top:10px; margin-bottom:4px;">🕐 {time_slot} SAST</div>',
            unsafe_allow_html=True,
        )
        for ev in group:
            impact_color = (
                COLORS["red"] if ev["impact"] == "HIGH"
                else COLORS["yellow"] if ev["impact"] == "MEDIUM"
                else COLORS["muted"]
            )
            bias_icon = "🟢" if ev["direction_bias"] == "UP" else "🔴" if ev["direction_bias"] == "DOWN" else "⚪"
            symbols_str = ", ".join(ev["symbols"])

            st.markdown(
                f'<div style="background:{COLORS["card"]}; border:1px solid {COLORS["border"]}; '
                f'border-radius:4px; padding:10px 14px; margin-bottom:6px;">'
                f'<div style="display:flex; justify-content:space-between; align-items:center;">'
                f'<div>'
                f'<span style="color:{COLORS["text"]}; font-weight:600; font-size:13px;">{ev["event"]}</span><br>'
                f'<span style="color:{COLORS["muted"]}; font-size:11px;">Affects: {symbols_str}</span>'
                f'</div>'
                f'<div style="text-align:right;">'
                f'<span style="color:{impact_color}; font-size:10px; font-weight:700; '
                f'letter-spacing:0.5px;">{ev["impact"]}</span><br>'
                f'<span style="color:{COLORS["text"]}; font-size:12px;">{bias_icon} {ev["direction_bias"]} · {ev["probability"]:.0f}%</span>'
                f'</div>'
                f'</div>'
                f'<div style="color:{COLORS["muted"]}; font-size:11px; margin-top:4px; font-style:italic;">{ev["note"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown(f'<hr style="border-color:{COLORS["border"]}; margin:16px 0;">', unsafe_allow_html=True)

    # ---- Market Probability Matrix ----
    st.markdown(
        f'<div style="color:{COLORS["accent"]}; font-size:12px; font-weight:700; '
        f'letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;">📊 Market Probability Matrix</div>',
        unsafe_allow_html=True,
    )
    st.caption("Aggregated directional bias from today's economic events")

    matrix = get_probability_matrix()
    if matrix:
        prob_cols = st.columns([1, 1, 1, 2])
        with prob_cols[0]:
            st.markdown(f'<div style="color:{COLORS["muted"]}; font-size:10px; font-weight:700; '
                        f'letter-spacing:0.5px; text-transform:uppercase;">Symbol</div>', unsafe_allow_html=True)
        with prob_cols[1]:
            st.markdown(f'<div style="color:{COLORS["green"]}; font-size:10px; font-weight:700; '
                        f'letter-spacing:0.5px; text-transform:uppercase;">Up %</div>', unsafe_allow_html=True)
        with prob_cols[2]:
            st.markdown(f'<div style="color:{COLORS["red"]}; font-size:10px; font-weight:700; '
                        f'letter-spacing:0.5px; text-transform:uppercase;">Down %</div>', unsafe_allow_html=True)
        with prob_cols[3]:
            st.markdown(f'<div style="color:{COLORS["muted"]}; font-size:10px; font-weight:700; '
                        f'letter-spacing:0.5px; text-transform:uppercase;">Key Events</div>', unsafe_allow_html=True)

        for row in matrix:
            cols = st.columns([1, 1, 1, 2])
            with cols[0]:
                st.markdown(f'<div style="color:{COLORS["text"]}; font-weight:600; '
                            f'font-family:monospace; font-size:13px;">{row["symbol"]}</div>', unsafe_allow_html=True)
            with cols[1]:
                up_color = COLORS["green"] if row["up"] > 55 else COLORS["muted"]
                st.markdown(f'<div style="color:{up_color}; font-weight:700; '
                            f'font-family:monospace; font-size:13px;">{row["up"]:.1f}%</div>', unsafe_allow_html=True)
            with cols[2]:
                down_color = COLORS["red"] if row["down"] > 55 else COLORS["muted"]
                st.markdown(f'<div style="color:{down_color}; font-weight:700; '
                            f'font-family:monospace; font-size:13px;">{row["down"]:.1f}%</div>', unsafe_allow_html=True)
            with cols[3]:
                events_short = ", ".join(row["events"][:2])
                if len(row["events"]) > 2:
                    events_short += f" +{len(row['events']) - 2} more"
                st.markdown(f'<div style="color:{COLORS["muted"]}; font-size:11px;">{events_short}</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

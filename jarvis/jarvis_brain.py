"""J.A.R.V.I.S. — Full Cinematic HUD + Live Equity Curve + Proactive Mode."""
from __future__ import annotations
import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict
import streamlit as st
import plotly.graph_objects as go
from . import workspace_watcher as watcher
from . import system_actuator as actuator
from jarvis_theme import apply_jarvis_theme

apply_jarvis_theme()

try:
    import speech_recognition as sr
    HAS_SR = True
    _recognizer = sr.Recognizer()
except Exception:
    HAS_SR = False
    sr = None
    _recognizer = None

_tts_engine = None
try:
    import pyttsx3
    _tts_engine = pyttsx3.init()
    _tts_engine.setProperty("rate", 175)
    for v in _tts_engine.getProperty("voices"):
        if "david" in v.name.lower() or "male" in v.name.lower():
            _tts_engine.setProperty("voice", v.id)
            break
except Exception:
    pass




def build_quant_context(vision_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Builds rich, structured context for the Quant Analyst agent.
    Merges vision + live strategy_config + MT5 state via ST4RBOY mode-aware enricher.
    """
    config = watcher.get_strategy_config()
    mt5_status = watcher.get_mt5_status()
    try:
        import sys
        from pathlib import Path
        _ws = Path(__file__).resolve().parent.parent.parent
        if str(_ws) not in sys.path:
            sys.path.insert(0, str(_ws))
        from st4rboy_core.prompts import enrich_quant_context
        return enrich_quant_context(vision_result, config=config, mt5_status=mt5_status)
    except Exception:
        # Legacy fallback
        ema = config.get("ema_strategy", {})
        cooling = config.get("cooling_off", {})
        return {
            "mode": "unknown",
            "symbol": vision_result.get("symbol", "BTCUSD.m"),
            "timeframe": vision_result.get("timeframe", "H1"),
            "fast_period": ema.get("fast_period", 8),
            "slow_period": ema.get("slow_period", 30),
            "atr_period": ema.get("atr_period", 14),
            "sl_atr_mult": ema.get("sl_atr_mult", 1.8),
            "rr_ratio": ema.get("rr_ratio", 1.2),
            "multi_tf_enabled": config.get("multi_tf_filter", {}).get("enabled", True),
            "volatility_enabled": config.get("volatility_filter", {}).get("enabled", True),
            "detected_crossover": vision_result.get("crossover_detected", False),
            "crossover_direction": vision_result.get("direction", "none"),
            "crossover_price": vision_result.get("crossover_price"),
            "current_price": vision_result.get("current_price"),
            "atr_value": vision_result.get("atr"),
            "h1_trend": vision_result.get("h1_trend", "unknown"),
            "account_balance": mt5_status.get("balance", 0),
            "open_positions": mt5_status.get("open_positions", 0),
            "cooling_off_active": cooling.get("enabled", False),
        }


def get_quant_analyst_prompt(context: Dict[str, Any]) -> str:
    """Mode-aware analyst prompt (regime_btc / micro_grind / order_flow / assist)."""
    try:
        import sys
        from pathlib import Path
        _ws = Path(__file__).resolve().parent.parent.parent
        if str(_ws) not in sys.path:
            sys.path.insert(0, str(_ws))
        from st4rboy_core.prompts import get_quant_analyst_prompt as _core_prompt
        return _core_prompt(context)
    except Exception:
        return (
            f"You are a cautious quant. Mode={context.get('mode')}. "
            f"Symbol {context.get('symbol')} TF {context.get('timeframe')}. "
            "Prefer HOLD unless clear. Output SIGNAL/CONFIDENCE/RATIONALE/LEVELS/WARNINGS."
        )




def check_for_new_events() -> str | None:
    now = time.time()
    last = st.session_state.get("_proactive_last_check", 0)
    if now - last < 10:
        return None
    st.session_state._proactive_last_check = now
    if "last_trade_count" not in st.session_state:
        st.session_state.last_trade_count = len(watcher.get_recent_trades(10))
        st.session_state.last_position_count = watcher.get_mt5_status().get("open_positions", 0)
        return None
    new_trades = len(watcher.get_recent_trades(10))
    new_positions = watcher.get_mt5_status().get("open_positions", 0)
    msg = None
    if new_trades > st.session_state.last_trade_count:
        msg = "New trade detected by the system."
    elif new_positions != st.session_state.last_position_count:
        diff = new_positions - st.session_state.last_position_count
        msg = f"{'New position opened' if diff > 0 else 'Position closed'}. You now have {new_positions} open."
    st.session_state.last_trade_count = new_trades
    st.session_state.last_position_count = new_positions
    return msg


def process_command(command: str) -> str:
    cmd = command.lower().strip()
    if any(x in cmd for x in ["risk to", "increase risk", "set risk"]):
        match = re.search(r"([\d.]+)", cmd)
        if match:
            val = float(match.group(1))
            r = actuator.modify_strategy_param("risk_management.risk_per_trade_percent", val)
            speak(f"Risk set to {val} percent")
            return str(r)
    if "fast" in cmd and "ema" in cmd:
        match = re.search(r"(\d+)", cmd)
        if match:
            val = int(match.group(1))
            return str(actuator.modify_strategy_param("ema_strategy.fast_period", val))
    if "slow" in cmd and "ema" in cmd:
        match = re.search(r"(\d+)", cmd)
        if match:
            val = int(match.group(1))
            return str(actuator.modify_strategy_param("ema_strategy.slow_period", val))
    if "atr" in cmd and ("mult" in cmd or "multiplier" in cmd):
        match = re.search(r"([\d.]+)", cmd)
        if match:
            val = float(match.group(1))
            return str(actuator.modify_strategy_param("ema_strategy.sl_atr_mult", val))
    if "pause" in cmd or "stop trading" in cmd:
        r = actuator.pause_trading(60)
        speak("Trading paused for the next hour")
        return str(r)
    if "restart" in cmd and ("bot" in cmd or "main" in cmd or "trading" in cmd):
        return str(actuator.restart_process("jb_productions/main.py"))
    if "restart" in cmd and "orchestrator" in cmd:
        return str(actuator.restart_process("orchestrator.py"))
    if "backtest" in cmd or "sweep" in cmd:
        return str(actuator.trigger_backtest_sweep())
    if any(x in cmd for x in ["status", "summary", "how are we", "how are things"]):
        s = watcher.get_live_summary()
        speak("Here is the current situation")
        return s
    if "last trade" in cmd or "recent trade" in cmd:
        return json.dumps(watcher.get_recent_trades(3), indent=2)
    return ("I understand: '" + command + "'.\n\n" + watcher.get_live_summary()
            + "\n\nTry: 'status', 'risk to 1.5%', 'pause trading', 'restart bot'")


@st.cache_data(ttl=20, show_spinner=False)
def _cached_equity_data(days=30):
    return watcher.get_cumulative_pnl(days=days)

def render_equity_curve():
    data = _cached_equity_data(30)
    if not data["dates"]:
        st.info("No closed trades with P&L yet. Curve appears after first closed trades.")
        return
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data["dates"], y=data["pnl"], mode="lines",
        line=dict(color="#00d4ff", width=3),
        fill="tozeroy", fillcolor="rgba(0, 212, 255, 0.18)",
    ))
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=10, b=10), height=280,
        xaxis=dict(showgrid=True, gridcolor="#1a3a5c"),
        yaxis=dict(showgrid=True, gridcolor="#1a3a5c"),
        font=dict(color="#e0f7ff"), showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_jarvis_console():
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown('<div class="jarvis-title">J.A.R.V.I.S.</div>', unsafe_allow_html=True)
        st.caption("ST4RBOY — BTC regime spine · DeepChartsPro")
    with col2:
        st.markdown(f"<div style='text-align:right; font-size:26px; color:#00d4ff; font-family:monospace;'>{datetime.now().strftime('%H:%M:%S')}</div>", unsafe_allow_html=True)

    left, center, right = st.columns([1.1, 2.3, 1.1])

    with left:
        st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
        st.subheader("Tactical Controls")
        if st.button("Pause Trading 1h", use_container_width=True):
            r = actuator.pause_trading(60)
            speak("Trading paused for one hour")
            st.success(r.get("message", "Done"))
        if st.button("Restart Trading Bot", use_container_width=True):
            r = actuator.restart_process("jb_productions/main.py")
            speak("Restarting the trading bot")
            st.warning(r.get("message", "Done"))
        if st.button("Run Backtest Sweep", use_container_width=True):
            r = actuator.trigger_backtest_sweep()
            speak("Launching backtest sweep")
            st.info(r.get("message", "Done"))
        st.markdown("---")
        proactive = st.toggle("Proactive Voice Alerts", value=True, key="proactive_toggle")
        st.caption("Jarvis speaks on new trades & position changes")
        st.markdown("</div>", unsafe_allow_html=True)

    with center:
        st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
        st.subheader("Live Equity Curve")
        render_equity_curve()

        if "jarvis_history" not in st.session_state:
            st.session_state.jarvis_history = []

        if HAS_SR:
            recorded = st.button("🎤 Record (5s)", type="secondary")
        else:
            recorded = False
            st.info("Voice input requires: pip install speechrecognition pyaudio")

        user_input = st.chat_input("Type or click mic to speak")

        if recorded:
            st.session_state.jarvis_history.append(("user", "🎤 [recording...]"))
            with st.spinner("Listening..."):
                try:
                    with sr.Microphone() as source:
                        _recognizer.adjust_for_ambient_noise(source, duration=0.3)
                        audio = _recognizer.listen(source, phrase_time_limit=5)
                    text = _recognizer.recognize_google(audio)
                    st.session_state.jarvis_history[-1] = ("user", f"🎤 {text}")
                    with st.spinner("Jarvis is thinking..."):
                        response = process_command(text)
                    st.session_state.jarvis_history.append(("assistant", response))
                    speak(response[:200])
                except sr.WaitTimeoutError:
                    st.session_state.jarvis_history[-1] = ("user", "🎤 [no speech detected]")
                    st.session_state.jarvis_history.append(("assistant", "I didn't hear anything. Speak after clicking the mic."))
                except sr.UnknownValueError:
                    st.session_state.jarvis_history[-1] = ("user", "🎤 [could not understand]")
                    st.session_state.jarvis_history.append(("assistant", "Sorry, I couldn't understand that."))
                except Exception as e:
                    st.session_state.jarvis_history[-1] = ("user", "🎤 [error]")
                    st.session_state.jarvis_history.append(("assistant", f"Mic error: {e}"))
            st.rerun()

        if proactive:
            alert = check_for_new_events()
            if alert:
                speak(alert)
                st.info(f"Jarvis: {alert}")

        if user_input:
            st.session_state.jarvis_history.append(("user", user_input))
            with st.spinner("Jarvis is thinking..."):
                response = process_command(user_input)
            st.session_state.jarvis_history.append(("assistant", response))
            speak(response[:200])

        for role, message in st.session_state.jarvis_history:
            with st.chat_message(role):
                st.markdown(message)
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
        st.subheader("System Telemetry")
        mt5 = watcher.get_mt5_status()
        st.metric("MT5 Connection", mt5.get("status", "Unknown"))
        if mt5.get("balance"):
            st.metric("Account Balance", f"{mt5['balance']:,.2f}")
            st.metric("Equity", f"{mt5['equity']:,.2f}")
            st.metric("Open Positions", mt5.get("open_positions", 0))
        st.markdown("---")
        st.subheader("Recent Signals")
        trades = watcher.get_recent_trades(5)
        if trades:
            for t in trades[:4]:
                st.write(f"• {t.get('side', '?')} {t.get('symbol', '')}")
        else:
            st.caption("No recent trades yet")

        # Integrated folder system status (Quant + Hive)
        try:
            from config import get_config
            cfg = get_config()
            pending = Path(cfg.get("pending_signal_file", ""))
            if pending.exists():
                st.caption("📡 Pending Quant signal ready for trading engine")
            sig_dir = Path(cfg.get("signals_dir", ""))
            if sig_dir.exists():
                n = len(list(sig_dir.glob("*.json")))
                if n: st.caption(f"📁 {n} shared signals in folder system")
        except:
            pass
        st.markdown("</div>", unsafe_allow_html=True)

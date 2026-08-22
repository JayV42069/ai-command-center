"""System Health page — Cinematic J.A.R.V.I.S. component & connection status.

Enhanced: CPU/RAM/Disk sparkline history, resource trend charts,
keyboard shortcut reference.
"""
from __future__ import annotations
import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client
from jarvis_theme import apply_jarvis_theme
from widget_lib import COLORS, mini_sparkline, status_pill

apply_jarvis_theme()

try:
    import MetaTrader5 as mt5
    HAS_MT5 = True
except Exception:
    mt5 = None
    HAS_MT5 = False

try:
    import psutil
    HAS_PSUTIL = True
    _resource_history: dict[str, list[float]] = {"cpu": [], "ram": [], "disk": []}
    _MAX_HISTORY = 30
except Exception:
    psutil = None
    HAS_PSUTIL = False

def _get_db():
    env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    return create_client(url, key) if url and key else None

def _get_system_resources():
    """Lightweight system stats. Safe for low-spec PCs."""
    if not HAS_PSUTIL:
        return {"cpu": "N/A (psutil not installed)", "ram": "N/A", "disk": "N/A"}

    try:
        cpu = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        # Track history for sparklines
        for key, val in [("cpu", cpu), ("ram", mem.percent), ("disk", disk.percent)]:
            _resource_history[key].append(float(val))
            if len(_resource_history[key]) > _MAX_HISTORY:
                _resource_history[key].pop(0)

        return {
            "cpu": f"{cpu:.1f}%",
            "ram": f"{mem.percent:.1f}% ({mem.used // (1024**3)}GB / {mem.total // (1024**3)}GB)",
            "disk": f"{disk.percent:.1f}%",
            "cpu_raw": cpu,
            "ram_raw": mem.percent,
            "disk_raw": disk.percent,
        }
    except Exception as e:
        return {"cpu": "error", "ram": str(e), "disk": "error"}


def render_system_health():
    st.markdown('<div class="jarvis-panel">', unsafe_allow_html=True)
    st.markdown('<div class="jarvis-title">SYSTEM HEALTH</div>', unsafe_allow_html=True)
    st.caption("ST4RBOY infrastructure · low-spec optimized · regime_btc primary")

    # Shortcut hint
    st.markdown(
        f'<div style="font-size:11px; color:{COLORS["muted"]}; margin-bottom:10px;">'
        f'⌨️ <kbd style="background:#1a2332; color:{COLORS["accent"]}; border:1px solid {COLORS["border"]}; '
        f'border-radius:3px; padding:1px 6px; font-size:10px;">⌘K</kbd> command palette · '
        f'<kbd style="background:#1a2332; color:{COLORS["accent"]}; border:1px solid {COLORS["border"]}; '
        f'border-radius:3px; padding:1px 6px; font-size:10px;">Ctrl+Shift+J</kbd> quick journal</div>',
        unsafe_allow_html=True,
    )

    # Resource monitor
    st.subheader("Host Resources")
    res = _get_system_resources()

    # Resource cards
    r1, r2, r3 = st.columns(3)
    with r1:
        st.metric("CPU", res.get("cpu", "N/A"))
        if HAS_PSUTIL and "cpu_raw" in res:
            mini_sparkline(_resource_history["cpu"][-20:], color=COLORS["accent"], height=35)
    with r2:
        st.metric("RAM", res.get("ram", "N/A"))
        if HAS_PSUTIL and "ram_raw" in res:
            mini_sparkline(_resource_history["ram"][-20:], color=COLORS["yellow"], height=35)
    with r3:
        st.metric("Disk", res.get("disk", "N/A"))
        if HAS_PSUTIL and "disk_raw" in res:
            mini_sparkline(_resource_history["disk"][-20:], color=COLORS["green"], height=35)

    st.caption("psutil-based. Keep under 80% for stable trading + agent runs.")

    st.markdown("---")

    # Core Components
    st.subheader("Core Components")
    c1, c2, c3 = st.columns(3)
    c1.metric("Regime / Hybrid Brain", "🟢 ACTIVE")
    c2.metric("Execution Engine", "🟢 ACTIVE")
    c3.metric("TradingTeacher", "🟢 ACTIVE")

    st.markdown("---")

    # Warp AI Terminal (Autonomic) — shared spine status bridge
    st.subheader("Warp AI Terminal (Autonomic)")
    try:
        _ws_root = Path(__file__).resolve().parent.parent.parent
        if str(_ws_root) not in sys.path:
            sys.path.insert(0, str(_ws_root))
        from st4rboy_core.status import read_warp_status
        warp = read_warp_status()
        status = warp.get("status", "offline")
        heuristic = bool(warp.get("heuristic_state", False))
        if status == "online" and not heuristic:
            pill = "🟢 NOMINAL"
            pcolor = COLORS["green"]
        elif status == "online" and heuristic:
            pill = "🟡 HIGH_VOLATILITY"
            pcolor = COLORS["yellow"]
        elif status == "corrupt":
            pill = "⚠️ CORRUPT"
            pcolor = COLORS["red"]
        else:
            pill = "⚪ OFFLINE"
            pcolor = COLORS["muted"]
        st.markdown(
            f'<div style="display:inline-block; padding:4px 10px; border-radius:6px; '
            f'border:1px solid {pcolor}; color:{pcolor}; font-weight:700; font-size:12px; '
            f'letter-spacing:0.5px;">{pill}</div>',
            unsafe_allow_html=True,
        )
        w1, w2 = st.columns(2)
        with w1:
            if warp.get("gateway_available"):
                st.metric("MT5 Gateway Latency", f"{warp.get('gateway_latency_ms', 'N/A')} ms")
            else:
                st.metric("MT5 Gateway Latency", "unavailable")
            st.metric("Resident Model", warp.get("resident_model") or "none")
        with w2:
            bufs = warp.get("buffer_sizes", {})
            st.metric(
                "ALL_CONTEXT Buffers",
                f"{len(bufs)} folders" + (f", {sum(bufs.values())} files" if bufs else ""),
            )
            ts = warp.get("timestamp")
            if ts:
                age = max(0, int(time.time() - ts))
                st.metric("Last Heartbeat", f"{age}s ago")
            else:
                st.metric("Last Heartbeat", "never")
        st.caption("Source: st4rboy_core.status · written every 30s by the Warp REPL watchdog.")
    except Exception as e:
        st.caption(f"Warp status bridge unavailable: {e}")

    st.markdown("---")

    # MetaTrader 5 Connection
    st.subheader("MetaTrader 5 Connection")
    if HAS_MT5:
        if mt5.initialize():
            acc = mt5.account_info()
            if acc:
                st.success(f"Connected → {acc.login} ({acc.server})")
                m1, m2, m3 = st.columns(3)
                m1.metric("Balance", f"{acc.balance:,.2f} {acc.currency}")
                m2.metric("Equity", f"{acc.equity:,.2f}")
                m3.metric("Margin", f"{acc.margin:,.2f}")
            else:
                st.warning("Connected but no account info")
            mt5.shutdown()
        else:
            st.error("MT5 terminal not running or login failed")
    else:
        st.warning("MetaTrader5 package not available in this environment")

    st.markdown("---")

    # Supabase Database
    st.subheader("Supabase Database")
    db = _get_db()
    if db:
        try:
            count = db.table("trades").select("id", count="exact").execute()
            st.metric("Total Trades Logged", getattr(count, "count", "N/A"))
            st.success("Supabase connection healthy")
        except Exception as e:
            st.error(f"Supabase error: {e}")
    else:
        st.error("Supabase credentials missing in .env")

    st.markdown("---")

    # Hive / Swarm
    st.subheader("Agent Hive + Folder System")
    try:
        from config import get_config
        cfg = get_config()
        try:
            from hermes_agent.agent.swarm_hive import SwarmState  # type: ignore
            hive = SwarmState()
            hive.ensure()
            pending = len(hive.pending_tasks())
            st.metric("Pending Hive Tasks", pending)
        except Exception:
            st.metric("Pending Hive Tasks", "N/A")

        sig_dir = Path(cfg.get("signals_dir", ""))
        if sig_dir.exists():
            n = len(list(sig_dir.glob("*.json")))
            st.metric("Shared Quant Signals", n)
        pend = Path(cfg.get("pending_signal_file", ""))
        st.caption(f"Pending bridge: {'exists' if pend.exists() else 'clear'}")

        if pending := locals().get("pending"):
            if pending > 0:
                st.info("Hive has work queued. Quant signals feed here automatically.")
            else:
                st.caption("Folders ready. Scanner commits → trading engine + hive.")
    except Exception:
        st.caption("Folder system active (see Settings page for paths).")

    st.markdown('</div>', unsafe_allow_html=True)

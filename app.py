"""ai-command-center unified app — ENI's enhanced command center for LO."""
from __future__ import annotations

import logging
import os
import sys
import tempfile
import traceback
from datetime import datetime, timedelta

import streamlit as st
import streamlit.components.v1 as components

from config import get_config
from jarvis_theme import apply_jarvis_theme
from sidebar_ticker import render_sidebar_ticker
from floating_journal import render_floating_journal, render_journal_feed
from command_palette import render_command_palette_trigger, render_command_palette_listener
from eni_assistant import render_eni_assistant
from widget_lib import COLORS

cfg = get_config()

_log_path = os.path.join(tempfile.gettempdir(), "ai-command-center-error.log")
logging.basicConfig(filename=_log_path, level=logging.ERROR)
logger = logging.getLogger("ai-command-center")

st.set_page_config(
    page_title=cfg["app_name"],
    page_icon="⚡",
    layout=cfg["layout"],
    initial_sidebar_state=cfg["initial_sidebar_state"],
    menu_items=None,
)

apply_jarvis_theme()

# ---- Theme preset from session state ----
if "theme_preset" not in st.session_state:
    st.session_state.theme_preset = cfg.get("theme_preset", "Midnight J.A.R.V.I.S.")

# ---- Keyboard shortcut: Cmd+Shift+K for command palette ----
try:
    shortcut_js = """
    <script>
    (function(){
        window.addEventListener('keydown', e => {
            if (e.shiftKey && (e.key === 'k' || e.key === 'K')) {
                e.preventDefault();
                window.parent.postMessage({type:'streamlit:open_cmd'}, '*');
            }
            if (e.key === 'Escape') {
                window.parent.postMessage({type:'streamlit:close_cmd'}, '*');
            }
        });
    })();
    </script>
    """
    components.html(shortcut_js, height=0, width=0)
except Exception:
    pass

# ---- Command palette overlay (hidden in main area) ----
render_command_palette_listener()

# ---- ENI voice event listener (hidden in main area) ----
try:
    eni_listen_js = """
    <script>
    (function(){
        window.addEventListener('message', e => {
            if (!e.data || !e.data.type) return;
            if (e.data.type === 'streamlit:action' && e.data.action === 'eni_transcript') {
                const text = e.data.text || '';
                const input = window.parent.document.querySelector('[data-testid="stSidebar"] input');
                if (input) {
                    input.value = text;
                    input.dispatchEvent(new Event('input', {bubbles: true}));
                    const btns = window.parent.document.querySelectorAll('[data-testid="stSidebar"] button');
                    btns.forEach(b => { if (b.textContent.includes('Send')) b.click(); });
                }
            }
            if (e.data.type === 'streamlit:action' && e.data.action === 'eni_no_speech') {
                console.warn('ENI: Speech recognition not available');
            }
        });
    })();
    </script>
    """
    components.html(eni_listen_js, height=0, width=0)
except Exception:
    pass

# ---- Top status bar ----
top_col1, top_col2, top_col3 = st.columns([3, 1, 1])
with top_col1:
    st.markdown(
        f'<div class="jarvis-title">{cfg["dashboard_title"]}</div>',
        unsafe_allow_html=True,
    )
with top_col2:
    st.caption("ST4RBOY v1.0")
with top_col3:
    st.markdown(
        f"<div style='text-align:right; font-size:13px; color:var(--jarvis-muted); font-family:monospace;'>"
        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>",
        unsafe_allow_html=True,
    )

# ================================================================
# FOCUS TIMER HELPERS (defined before sidebar uses them)
# ================================================================
def _render_focus_timer() -> None:
    if "focus_active" not in st.session_state:
        st.session_state.focus_active = False
    if "focus_end" not in st.session_state:
        st.session_state.focus_end = None
    if "focus_duration" not in st.session_state:
        st.session_state.focus_duration = 25

    is_active = bool(st.session_state.focus_active)
    end_dt = st.session_state.focus_end
    duration = st.session_state.focus_duration

    if is_active and end_dt:
        remaining = max(0, int((end_dt - datetime.now()).total_seconds()))
        mins, secs = divmod(remaining, 60)
        remaining_str = f"{mins:02d}:{secs:02d}"
        progress_pct = max(0.0, min(100.0, 100.0 * (1 - remaining / (duration * 60))))
        status_color = COLORS["green"] if remaining > 60 else COLORS["red"]
        status_label = "FOCUSED" if remaining > 60 else "ENDING"
    else:
        remaining_str = f"{duration:02d}:00"
        progress_pct = 0.0
        status_color = COLORS["muted"]
        status_label = "IDLE"

    st.markdown(
        f'<div style="color:{COLORS["muted"]}; font-size:10px; font-weight:600;'
        f' letter-spacing:0.8px; text-transform:uppercase; margin-bottom:4px;">'
        f'⏱️ FOCUS · <span style="color:{status_color};">{status_label}</span></div>',
        unsafe_allow_html=True,
    )

    timer_id = "focus-timer-display"
    html = f"""
    <div id="{timer_id}" style="
        text-align:center; padding:6px 0;
        font-family:monospace; font-size:22px; font-weight:700;
        color:{status_color}; letter-spacing:2px;
    ">{remaining_str}</div>
    <div style="background:#1a2332; border-radius:3px; height:4px; margin-bottom:6px;">
      <div id="{timer_id}-bar" style="
          background:{status_color}; height:100%; border-radius:3px;
          width:{progress_pct:.0f}%; transition: width 1s linear;
      "></div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

    if is_active and end_dt:
        end_iso = end_dt.isoformat()
        dur_min = duration
        js_update = f"""
        <script>
        (function(){{
            const end = new Date("{end_iso}Z").getTime();
            const dur = {dur_min} * 60 * 1000;
            const el = document.getElementById("{timer_id}");
            const bar = document.getElementById("{timer_id}-bar");
            if (!el || !bar) return;
            function tick() {{
                const now = Date.now();
                const rem = Math.max(0, end - now);
                const m = Math.floor(rem / 60000);
                const s = Math.floor((rem % 60000) / 1000);
                el.textContent = String(m).padStart(2,'0') + ':' + String(s).padStart(2,'0');
                bar.style.width = ((1 - rem/dur) * 100) + '%';
                if (rem <= 0) {{
                    el.style.color = '#D29922';
                    el.textContent = 'DONE';
                    bar.style.background = '#D29922';
                    bar.style.width = '100%';
                }}
            }}
            tick();
            const iv = setInterval(tick, 1000);
            window._focusInterval = iv;
        }})();
        </script>
        """
        try:
            components.html(js_update, height=0, width=0)
        except Exception:
            pass

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        if not is_active:
            if st.button("▶", key="focus_start", use_container_width=True, help="Start focus timer"):
                _start_focus(duration)
        else:
            if st.button("⏸", key="focus_pause", use_container_width=True, help="Pause"):
                _pause_focus()
    with col_b:
        if st.button("↺", key="focus_reset", use_container_width=True, help="Reset"):
            _reset_focus()
    with col_c:
        if st.button("25", key="focus_25", use_container_width=True, help="Set 25 min"):
            _set_duration(25)
        if st.button("50", key="focus_50", use_container_width=True, help="Set 50 min"):
            _set_duration(50)


def _start_focus(duration: int) -> None:
    st.session_state.focus_active = True
    st.session_state.focus_duration = duration
    st.session_state.focus_end = datetime.now() + timedelta(minutes=duration)
    try:
        from audio_feedback import play
        play("special")
    except Exception:
        pass
    st.rerun()


def _pause_focus() -> None:
    if st.session_state.focus_end:
        remaining = max(0, (st.session_state.focus_end - datetime.now()).total_seconds())
        st.session_state.focus_active = False
        st.session_state._focus_remaining = remaining
        try:
            from audio_feedback import play
            play("neutral")
        except Exception:
            pass
        st.rerun()


def _reset_focus() -> None:
    st.session_state.focus_active = False
    st.session_state.focus_end = None
    st.session_state._focus_remaining = None
    st.rerun()


def _set_duration(mins: int) -> None:
    st.session_state.focus_duration = mins
    if not st.session_state.focus_active:
        st.session_state.focus_end = None
    st.rerun()


def _toggle_focus_mode() -> None:
    if "focus_mode" not in st.session_state:
        st.session_state.focus_mode = False
    st.session_state.focus_mode = not st.session_state.focus_mode
    try:
        from audio_feedback import play
        play("info")
    except Exception:
        pass
    mode = st.session_state.focus_mode
    js = f"""
    <script>
    if ({str(mode).lower()}) {{
        document.documentElement.classList.add('focus-mode-active');
    }} else {{
        document.documentElement.classList.remove('focus-mode-active');
    }}
    </script>
    """
    try:
        components.html(js, height=0, width=0)
    except Exception:
        pass
    st.rerun()


# ================================================================
# SIDEBAR
# ================================================================
with st.sidebar:
    # --- Brand header ---
    st.markdown(
        '<div style="text-align:center; padding:10px 0; border-bottom:1px solid var(--jarvis-border); margin-bottom:10px;">'
        '<span style="color:var(--jarvis-glow); font-size:17px; font-weight:800; letter-spacing:3px;">ST4RBOY</span><br>'
        '<span style="color:var(--jarvis-muted); font-size:10px; letter-spacing:1px;">COMMAND CENTER</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    # --- Market Ticker ---
    render_sidebar_ticker()

    st.markdown('<hr style="border-color:#1a3a5c; margin:8px 0;">', unsafe_allow_html=True)

    # --- Focus Timer ---
    _render_focus_timer()

    st.markdown('<hr style="border-color:#1a3a5c; margin:8px 0;">', unsafe_allow_html=True)

    # --- Page Navigation ---
    if "page" not in st.session_state:
        st.session_state.page = cfg["sidebar_pages"][0]

    st.markdown(
        f'<div style="color:{COLORS["muted"]}; font-size:10px; font-weight:600;'
        f' letter-spacing:0.8px; text-transform:uppercase; margin-bottom:6px;">Navigation</div>',
        unsafe_allow_html=True,
    )

    for section in cfg["sidebar_sections"]:
        st.markdown(
            f'<div style="color:{COLORS["accent"]}; font-size:10px; font-weight:700;'
            f' letter-spacing:0.5px; text-transform:uppercase; margin-top:8px; margin-bottom:4px;">'
            f'{section["icon"]} {section["label"]}</div>',
            unsafe_allow_html=True,
        )
        for p in section["pages"]:
            if st.sidebar.button(
                p,
                key=f"nav_{p}",
                type="primary" if st.session_state.page == p else "secondary",
                use_container_width=True,
            ):
                st.session_state.page = p
                try:
                    from audio_feedback import play
                    play("neutral")
                except Exception:
                    pass
                st.rerun()

    st.markdown('<hr style="border-color:#1a3a5c; margin:8px 0;">', unsafe_allow_html=True)

    # --- Quick Journal ---
    current_page = st.session_state.get("page", "Home")
    render_floating_journal(current_page)

    # --- ENI Voice Assistant ---
    st.markdown('<hr style="border-color:#5c2a4a; margin:8px 0;">', unsafe_allow_html=True)
    render_eni_assistant(current_page)

    # --- Command Palette Trigger ---
    st.markdown('<hr style="border-color:#1a3a5c; margin:8px 0;">', unsafe_allow_html=True)
    col_pal, col_focus = st.columns([1, 1])
    with col_pal:
        render_command_palette_trigger()
    with col_focus:
        if st.button("🧘", key="focus_mode_toggle", type="secondary",
                     help="Toggle Focus Mode (deep blue, minimal)", use_container_width=True):
            _toggle_focus_mode()

    # --- Footer ---
    st.markdown(
        '<div style="text-align:center; padding-top:10px; border-top:1px solid var(--jarvis-border); margin-top:8px;">'
        '<span style="color:var(--jarvis-muted); font-size:9px;">⚡ Hermes + DeepChartsPro</span><br>'
        '<span style="color:var(--jarvis-muted); font-size:9px;">⌘K nav · Ctrl+Shift+J journal · 🎤 ENI</span>'
        "</div>",
        unsafe_allow_html=True,
    )


# ================================================================
# PAGE ROUTING
# ================================================================
page = st.session_state.page

PAGE_RENDERERS = {
    "Home": ("pages.home", "render_home"),
    "Core Status": ("pages.core_status", "render_core_status"),
    "Terminal": ("pages.terminal", "render_terminal"),
    "Signals": ("pages.signals", "render_signals"),
    "System Health": ("pages.system_health", "render_system_health"),
    "Jarvis": ("jarvis.jarvis_brain", "render_jarvis_console"),
    "Settings": ("pages.settings", "render_settings"),
    "Logs": ("pages.logs", "render_logs"),
    "Signal Scanner": ("pages.signal_scanner", "render_signal_scanner"),
    "Trading Terminal": ("pages.trading_terminal", "render_trading_terminal"),
    "OmniRoute": ("pages.omniroute", "render_omniroute"),
    "Information": ("pages.information", "render_information"),
    "Analytics": ("pages.analytics", "render_analytics"),
}

try:
    module_path, func_name = PAGE_RENDERERS[page]
    mod = __import__(module_path, fromlist=[func_name])
    renderer = getattr(mod, func_name)
    renderer()
except Exception:
    logger.error("Fatal app error", exc_info=True)
    st.error(f"Fatal app error. Check `{_log_path}` on the server.")
    with st.expander("Traceback"):
        st.code(traceback.format_exc())

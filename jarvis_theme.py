"""Central J.A.R.V.I.S. Cinematic Theme for the entire AI Command Center.

Features:
- Particle effect in sidebar (CSS-based, no JS needed)
- Breathing glow animation on header
- Focus mode class for deep-work minimal UI
- Theme presets via CSS custom properties
- Hover micro-animations on all interactive elements
"""
from __future__ import annotations
import streamlit as st

JARVIS_CSS = """
<style>
/* ============================================================
   CSS CUSTOM PROPERTIES — override these for theme presets
   ============================================================ */
:root {
    --jarvis-bg: #05070f;
    --jarvis-panel: #0a0f1e;
    --jarvis-border: #1a3a5c;
    --jarvis-glow: #00d4ff;
    --jarvis-text: #e0f7ff;
    --jarvis-muted: #7fb3d3;
    --jarvis-green: #3FB950;
    --jarvis-red: #F85149;
    --jarvis-yellow: #D29922;
}

/* ============================================================
   FOCUS MODE — toggled via .focus-mode on body/html
   ============================================================ */
:root.focus-mode-active {
    --jarvis-bg: #020510;
    --jarvis-panel: #060c1e;
    --jarvis-border: #0d2244;
    --jarvis-glow: #3388ff;
    --jarvis-text: #c8e0ff;
    --jarvis-muted: #5a8ab5;
}
:root.focus-mode-active .stApp {
    background: var(--jarvis-bg) !important;
}
:root.focus-mode-active [data-testid="stSidebar"] {
    transform: translateX(-100%);
    width: 0 !important;
    min-width: 0 !important;
    overflow: hidden;
}
:root.focus-mode-active .main .block-container {
    max-width: 1000px;
    margin: 0 auto;
    padding: 2rem 4rem;
}
:root.focus-mode-active .jarvis-title {
    font-size: 32px !important;
    letter-spacing: 8px !important;
}
:root.focus-mode-active .jarvis-panel {
    box-shadow: 0 0 40px rgba(51,136,255,0.12) !important;
}

/* ============================================================
   BACKGROUND — layered grid pattern
   ============================================================ */
.stApp {
    background:
        linear-gradient(rgba(5, 7, 15, 0.93), rgba(5, 7, 15, 0.93)),
        repeating-linear-gradient(0deg, transparent, transparent 19px, rgba(0, 212, 255, 0.03) 20px),
        repeating-linear-gradient(90deg, transparent, transparent 19px, rgba(0, 212, 255, 0.03) 20px) !important;
    color: var(--jarvis-text) !important;
}

/* ============================================================
   SIDEBAR — particles, glow, navigation polish
   ============================================================ */
[data-testid="stSidebar"] {
    background: rgba(6, 10, 22, 0.98) !important;
    border-right: 1px solid var(--jarvis-border);
    position: relative;
    overflow: hidden;
}

/* Subtle particle layer (CSS-only, no JS) */
[data-testid="stSidebar"]::before {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background-image:
        radial-gradient(1px 1px at 12% 18%, rgba(0,212,255,0.25), transparent),
        radial-gradient(1px 1px at 78% 32%, rgba(0,212,255,0.18), transparent),
        radial-gradient(1.5px 1.5px at 45% 68%, rgba(0,212,255,0.22), transparent),
        radial-gradient(1px 1px at 90% 75%, rgba(0,212,255,0.15), transparent),
        radial-gradient(1px 1px at 25% 88%, rgba(0,212,255,0.2), transparent),
        radial-gradient(1px 1px at 60% 12%, rgba(0,212,255,0.18), transparent);
    animation: particle-drift 18s linear infinite;
}

[data-testid="stSidebar"]::after {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background-image:
        radial-gradient(1px 1px at 38% 42%, rgba(0,212,255,0.14), transparent),
        radial-gradient(1.5px 1.5px at 68% 58%, rgba(0,212,255,0.16), transparent),
        radial-gradient(1px 1px at 8% 72%, rgba(0,212,255,0.12), transparent),
        radial-gradient(1px 1px at 55% 25%, rgba(0,212,255,0.2), transparent);
    animation: particle-drift 24s linear infinite reverse;
}

@keyframes particle-drift {
    0%   { opacity: 0.5; transform: translateY(0); }
    50%  { opacity: 1; }
    100% { opacity: 0.5; transform: translateY(-18px); }
}

[data-testid="stSidebar"] > * {
    position: relative;
    z-index: 1;
}

/* Sidebar expander sections */
[data-testid="stSidebar"] .stExpander {
    border: 1px solid transparent;
    background: transparent;
}
[data-testid="stSidebar"] .stExpander:hover {
    border-color: var(--jarvis-border);
    border-radius: 6px;
}
[data-testid="stSidebar"] [data-baseweb="expander"] {
    border: none !important;
    background: transparent !important;
}
[data-testid="stSidebar"] summary {
    color: var(--jarvis-muted) !important;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.8px;
    text-transform: uppercase;
}
[data-testid="stSidebar"] summary:hover {
    color: var(--jarvis-glow) !important;
}
[data-testid="stSidebar"] button[kind="secondary"] {
    background: transparent !important;
    color: var(--jarvis-text) !important;
    border: 1px solid transparent !important;
    border-radius: 4px;
    font-size: 11px;
    justify-content: flex-start;
    padding-left: 10px;
    transition: all 0.15s ease;
}
[data-testid="stSidebar"] button[kind="secondary"]:hover {
    border-color: var(--jarvis-border) !important;
    background: rgba(0, 212, 255, 0.05) !important;
    color: var(--jarvis-glow) !important;
    transform: translateX(2px);
}
[data-testid="stSidebar"] button[kind="primary"] {
    background: rgba(0, 212, 255, 0.14) !important;
    color: var(--jarvis-glow) !important;
    border: 1px solid rgba(0, 212, 255, 0.5) !important;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 600;
    justify-content: flex-start;
    padding-left: 10px;
    box-shadow: 0 0 10px rgba(0, 212, 255, 0.18);
}

/* ============================================================
   TOP BAR — breathing glow
   ============================================================ */
.jarvis-topbar {
    background: rgba(10, 15, 30, 0.96);
    border-bottom: 1px solid var(--jarvis-glow);
    padding: 10px 22px;
    margin: -1rem -1rem 1.5rem -1rem;
    box-shadow: 0 0 28px rgba(0, 212, 255, 0.22);
    animation: glow-breathe 4s ease-in-out infinite alternate;
}

@keyframes glow-breathe {
    0%   { box-shadow: 0 0 18px rgba(0, 212, 255, 0.15); }
    100% { box-shadow: 0 0 36px rgba(0, 212, 255, 0.38); }
}

.jarvis-title {
    font-size: 20px;
    font-weight: 800;
    color: var(--jarvis-glow);
    text-shadow: 0 0 20px rgba(0, 212, 255, 0.75);
    letter-spacing: 4px;
    animation: title-glow 5s ease-in-out infinite alternate;
}

@keyframes title-glow {
    0%   { text-shadow: 0 0 14px rgba(0,212,255,0.5); }
    100% { text-shadow: 0 0 26px rgba(0,212,255,0.9), 0 0 50px rgba(0,212,255,0.3); }
}

/* ============================================================
   PANELS — glass card container
   ============================================================ */
.jarvis-panel {
    background: var(--jarvis-panel);
    border: 1px solid var(--jarvis-border);
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 14px;
    box-shadow: 0 0 22px rgba(0, 212, 255, 0.07);
    transition: box-shadow 0.35s ease, border-color 0.35s ease;
}
.jarvis-panel:hover {
    box-shadow: 0 0 34px rgba(0, 212, 255, 0.16);
    border-color: rgba(0, 212, 255, 0.28);
}

/* ============================================================
   METRICS
   ============================================================ */
[data-testid="stMetricValue"] {
    color: var(--jarvis-glow) !important;
    font-weight: 700;
    text-shadow: 0 0 8px rgba(0, 212, 255, 0.5);
    font-size: 1.1rem !important;
}
[data-testid="stMetricLabel"] {
    color: var(--jarvis-muted) !important;
    font-size: 0.75rem !important;
}
[data-testid="stMetricDelta"] {
    font-size: 11px !important;
}

/* ============================================================
   BUTTONS — hover lift + glow
   ============================================================ */
.stButton > button {
    background: transparent !important;
    color: var(--jarvis-glow) !important;
    border: 1px solid var(--jarvis-glow) !important;
    border-radius: 6px;
    transition: all 0.2s ease;
    font-size: 13px;
}
.stButton > button:hover {
    background: rgba(0, 212, 255, 0.12) !important;
    box-shadow: 0 0 22px rgba(0, 212, 255, 0.55);
    transform: translateY(-1px);
}
.stButton > button:active {
    transform: translateY(0);
    box-shadow: 0 0 8px rgba(0, 212, 255, 0.3) !important;
}
.stButton > button[kind="primary"] {
    background: rgba(0, 212, 255, 0.14) !important;
    box-shadow: 0 0 14px rgba(0, 212, 255, 0.2);
}

/* ============================================================
   CHAT MESSAGES
   ============================================================ */
.stChatMessage {
    background: rgba(10, 15, 30, 0.65) !important;
    border: 1px solid var(--jarvis-border);
    border-radius: 10px;
}

/* ============================================================
   PLOTLY CHARTS
   ============================================================ */
.js-plotly-plot .plotly .main-svg { background: transparent !important; }
.stPlotlyChart { border-radius: 8px; }

/* ============================================================
   SPINNER
   ============================================================ */
.stSpinner > div {
    border-color: var(--jarvis-glow) transparent var(--jarvis-glow) transparent !important;
}

/* ============================================================
   DATAFRAMES
   ============================================================ */
[data-testid="stDataFrame"] {
    border: 1px solid var(--jarvis-border);
    border-radius: 8px;
    overflow: hidden;
}

/* ============================================================
   EXPANDERS (main area)
   ============================================================ */
[data-testid="stExpander"] {
    border: 1px solid var(--jarvis-border) !important;
    border-radius: 8px !important;
}
[data-testid="stExpander"] summary {
    color: var(--jarvis-muted) !important;
    font-size: 13px !important;
}
[data-testid="stExpander"] summary:hover {
    color: var(--jarvis-glow) !important;
}

/* ============================================================
   TICKER STRIP (sidebar market pulse)
   ============================================================ */
.ticker-strip {
    background: var(--jarvis-card, #0a0f1e);
    border: 1px solid var(--jarvis-border);
    border-radius: 5px;
    padding: 4px 8px;
    margin-bottom: 4px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: monospace;
    font-size: 10px;
    transition: border-color 0.2s;
}
.ticker-strip:hover {
    border-color: rgba(0, 212, 255, 0.3);
}

/* ============================================================
   QUICK JOURNAL FLOATING INDICATOR
   ============================================================ */
.journal-active-dot {
    display: inline-block;
    width: 6px; height: 6px;
    border-radius: 50%;
    background: var(--jarvis-glow);
    box-shadow: 0 0 8px var(--jarvis-glow);
    animation: pulse-dot 1.6s ease-in-out infinite;
}
@keyframes pulse-dot {
    0%, 100% { opacity: 0.5; transform: scale(1); }
    50%       { opacity: 1;   transform: scale(1.5); }
}

/* ============================================================
   MISC
   ============================================================ */
hr { border-color: var(--jarvis-border) !important; }
.stAlert { border-radius: 8px; }
.stSlider [data-baseweb="slider"] > div {
    background: var(--jarvis-border) !important;
}
input, textarea, select {
    color: var(--jarvis-text) !important;
}

/* Scrollbar styling */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--jarvis-bg); }
::-webkit-scrollbar-thumb { background: var(--jarvis-border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--jarvis-glow); }
</style>
"""


THEME_PRESETS: dict[str, dict[str, str]] = {
    "Midnight J.A.R.V.I.S.": {
        "bg": "#05070f", "panel": "#0a0f1e", "border": "#1a3a5c",
        "glow": "#00d4ff", "text": "#e0f7ff", "muted": "#7fb3d3",
    },
    "Arctic Dawn": {
        "bg": "#f0f4f8", "panel": "#ffffff", "border": "#d0d7de",
        "glow": "#0969da", "text": "#1f2328", "muted": "#656d76",
    },
    "Heatwave": {
        "bg": "#0f0505", "panel": "#1e0a0a", "border": "#5c1a1a",
        "glow": "#ff4d4d", "text": "#ffe0e0", "muted": "#d39999",
    },
    "Matrix Green": {
        "bg": "#000a00", "panel": "#001a00", "border": "#003300",
        "glow": "#00ff41", "text": "#80ffaa", "muted": "#337755",
    },
    "Cyber Pink": {
        "bg": "#0f050f", "panel": "#1e0a1e", "border": "#5c1a3a",
        "glow": "#ff2d95", "text": "#ffe0f0", "muted": "#d399aa",
    },
    "Solar Flare": {
        "bg": "#0f0a05", "panel": "#1e1408", "border": "#5c3a0a",
        "glow": "#ffaa00", "text": "#fff0dd", "muted": "#d9b870",
    },
}


def apply_jarvis_theme(preset: str | None = None) -> None:
    """Render the full JARVIS theme CSS.

    Args:
        preset: Optional theme preset name from THEME_PRESETS.
    """
    if preset and preset in THEME_PRESETS:
        colors = THEME_PRESETS[preset]
        css = _build_theme_css(colors)
    else:
        css = JARVIS_CSS
    st.markdown(css, unsafe_allow_html=True)


def _build_theme_css(colors: dict[str, str]) -> str:
    """Generate full CSS with custom color overrides injected into :root."""
    overrides = "\n".join(
        f"    --jarvis-{k}: {v};" for k, v in colors.items()
    )
    return f"""
<style>
:root {{
{overrides}
}}
{_inject_rest()}
</style>
"""


def _inject_rest() -> str:
    """Return the rest of the CSS without the :root custom properties."""
    return """
/* Focus mode */
:root.focus-mode-active .stApp {
    background: #020510 !important;
}
:root.focus-mode-active [data-testid="stSidebar"] {
    transform: translateX(-100%);
    width: 0 !important;
    min-width: 0 !important;
    overflow: hidden;
}
:root.focus-mode-active .main .block-container {
    max-width: 1000px;
    margin: 0 auto;
    padding: 2rem 4rem;
}

/* Background */
.stApp {
    background:
        linear-gradient(rgba(5,7,15,0.93), rgba(5,7,15,0.93)),
        repeating-linear-gradient(0deg, transparent, transparent 19px, rgba(0,212,255,0.03) 20px),
        repeating-linear-gradient(90deg, transparent, transparent 19px, rgba(0,212,255,0.03) 20px) !important;
    color: var(--jarvis-text) !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(6,10,22,0.98) !important;
    border-right: 1px solid var(--jarvis-border);
    position: relative;
    overflow: hidden;
}
[data-testid="stSidebar"]::before {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background-image:
        radial-gradient(1px 1px at 12% 18%, rgba(0,212,255,0.25), transparent),
        radial-gradient(1px 1px at 78% 32%, rgba(0,212,255,0.18), transparent),
        radial-gradient(1.5px 1.5px at 45% 68%, rgba(0,212,255,0.22), transparent),
        radial-gradient(1px 1px at 90% 75%, rgba(0,212,255,0.15), transparent),
        radial-gradient(1px 1px at 25% 88%, rgba(0,212,255,0.2), transparent);
    animation: particle-drift 18s linear infinite;
}
[data-testid="stSidebar"]::after {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background-image:
        radial-gradient(1px 1px at 38% 42%, rgba(0,212,255,0.14), transparent),
        radial-gradient(1.5px 1.5px at 68% 58%, rgba(0,212,255,0.16), transparent);
    animation: particle-drift 24s linear infinite reverse;
}
@keyframes particle-drift {
    0%   { opacity: 0.5; transform: translateY(0); }
    50%  { opacity: 1; }
    100% { opacity: 0.5; transform: translateY(-18px); }
}
[data-testid="stSidebar"] > * { position: relative; z-index: 1; }

/* Top bar */
.jarvis-topbar {
    background: rgba(10,15,30,0.96);
    border-bottom: 1px solid var(--jarvis-glow);
    padding: 10px 22px;
    margin: -1rem -1rem 1.5rem -1rem;
    box-shadow: 0 0 28px rgba(0,212,255,0.22);
    animation: glow-breathe 4s ease-in-out infinite alternate;
}
@keyframes glow-breathe {
    0%   { box-shadow: 0 0 16px rgba(0,212,255,0.15); }
    100% { box-shadow: 0 0 36px rgba(0,212,255,0.4); }
}

.jarvis-title {
    font-size: 20px; font-weight: 800;
    color: var(--jarvis-glow);
    text-shadow: 0 0 20px rgba(0,212,255,0.75);
    letter-spacing: 4px;
    animation: title-glow 5s ease-in-out infinite alternate;
}
@keyframes title-glow {
    0%   { text-shadow: 0 0 14px rgba(0,212,255,0.5); }
    100% { text-shadow: 0 0 26px rgba(0,212,255,0.9), 0 0 50px rgba(0,212,255,0.3); }
}

/* Panels */
.jarvis-panel {
    background: var(--jarvis-panel);
    border: 1px solid var(--jarvis-border);
    border-radius: 10px; padding: 20px;
    margin-bottom: 14px;
    box-shadow: 0 0 22px rgba(0,212,255,0.07);
    transition: box-shadow 0.35s ease, border-color 0.35s ease;
}
.jarvis-panel:hover {
    box-shadow: 0 0 34px rgba(0,212,255,0.16);
    border-color: rgba(0,212,255,0.28);
}

/* Metrics */
[data-testid="stMetricValue"] {
    color: var(--jarvis-glow) !important;
    font-weight: 700;
    text-shadow: 0 0 8px rgba(0,212,255,0.5);
}
[data-testid="stMetricLabel"] { color: var(--jarvis-muted) !important; }

/* Buttons */
.stButton > button {
    background: transparent !important;
    color: var(--jarvis-glow) !important;
    border: 1px solid var(--jarvis-glow) !important;
    border-radius: 6px;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    background: rgba(0,212,255,0.12) !important;
    box-shadow: 0 0 22px rgba(0,212,255,0.55);
    transform: translateY(-1px);
}
.stButton > button[kind="primary"] {
    background: rgba(0,212,255,0.14) !important;
    box-shadow: 0 0 14px rgba(0,212,255,0.2);
}

/* Sidebar nav */
[data-testid="stSidebar"] .stExpander { border:1px solid transparent; background:transparent; }
[data-testid="stSidebar"] .stExpander:hover { border-color: var(--jarvis-border); border-radius:6px; }
[data-testid="stSidebar"] [data-baseweb="expander"] { border:none !important; background:transparent !important; }
[data-testid="stSidebar"] summary { color: var(--jarvis-muted) !important; font-size:12px; font-weight:700; letter-spacing:0.8px; text-transform:uppercase; }
[data-testid="stSidebar"] summary:hover { color: var(--jarvis-glow) !important; }
[data-testid="stSidebar"] button[kind="secondary"] {
    background:transparent !important; color: var(--jarvis-text) !important;
    border:1px solid transparent !important; border-radius:4px;
    font-size:11px; justify-content:flex-start; padding-left:10px;
    transition: all 0.15s ease;
}
[data-testid="stSidebar"] button[kind="secondary"]:hover {
    border-color: var(--jarvis-border) !important;
    background: rgba(0,212,255,0.05) !important;
    color: var(--jarvis-glow) !important;
    transform: translateX(2px);
}
[data-testid="stSidebar"] button[kind="primary"] {
    background: rgba(0,212,255,0.14) !important;
    color: var(--jarvis-glow) !important;
    border:1px solid rgba(0,212,255,0.5) !important;
    border-radius:5px; font-size:11px; font-weight:600;
    justify-content:flex-start; padding-left:10px;
    box-shadow: 0 0 10px rgba(0,212,255,0.18);
}

/* Chat */
.stChatMessage { background:rgba(10,15,30,0.65) !important; border:1px solid var(--jarvis-border); border-radius:10px; }

/* Charts */
.js-plotly-plot .plotly .main-svg { background:transparent !important; }
.stPlotlyChart { border-radius:8px; }

/* Spinner */
.stSpinner > div { border-color: var(--jarvis-glow) transparent var(--jarvis-glow) transparent !important; }

/* Misc */
hr { border-color: var(--jarvis-border) !important; }
.stAlert { border-radius:8px; }
[data-testid="stDataFrame"] { border:1px solid var(--jarvis-border); border-radius:8px; overflow:hidden; }
[data-testid="stExpander"] { border:1px solid var(--jarvis-border) !important; border-radius:8px !important; }
input, textarea, select { color: var(--jarvis-text) !important; }

/* Scrollbars */
::-webkit-scrollbar { width:5px; height:5px; }
::-webkit-scrollbar-track { background:var(--jarvis-bg); }
::-webkit-scrollbar-thumb { background:var(--jarvis-border); border-radius:3px; }
::-webkit-scrollbar-thumb:hover { background:var(--jarvis-glow); }
"""

"""ai-command-center unified config — loads from .env + sensible defaults."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import os
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent

# --- Identity ---
APP_NAME = "ST4RBOY Command Center"
DASHBOARD_TITLE = "⚡ ST4RBOY \u2022 BTC Regime / DeepChartsPro"
PAGE_ICON = "⚡"
LAYOUT = "wide"
INITIAL_SIDEBAR_STATE = "expanded"

# --- Secrets (from .env) ---
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# --- Trading Defaults (aligned with live strategy_config: BTC regime H1) ---
DEFAULT_SYMBOL = "BTCUSD.m"
DEFAULT_TIMEFRAME = "H1"

MT5_TIMEFRAME_MAP = {
    "M1": "TIMEFRAME_M1", "M5": "TIMEFRAME_M5", "M15": "TIMEFRAME_M15",
    "M30": "TIMEFRAME_M30", "H1": "TIMEFRAME_H1", "H4": "TIMEFRAME_H4",
}

# --- Paths (integrated folder system via ST4RBOY Core when available) ---
DEEPCHARTS_ROOT = ROOT.parent / "deepchartspro"
HERMES_ROOT = ROOT.parent / "hermes-agent"
_WORKSPACE = ROOT.parent

try:
    import sys
    if str(_WORKSPACE) not in sys.path:
        sys.path.insert(0, str(_WORKSPACE))
    from st4rboy_core.paths import (  # type: ignore
        TRADING_DIR as _TRADING,
        SIGNALS_DIR as _SIGNALS,
        PENDING_SIGNAL as _PENDING,
        ensure_folders as _ensure_st4rboy,
    )
    _ensure_st4rboy()
    BASE_DATA_DIR = _TRADING.parent
    TRADING_DATA_DIR = _TRADING
    SIGNALS_DIR = _SIGNALS
    PENDING_SIGNAL_FILE = _PENDING
except Exception:
    # Fallback: deepchartspro/paths.py then hard defaults
    try:
        import sys
        sys.path.insert(0, str(DEEPCHARTS_ROOT))
        from paths import TRADING_DIR as _TRADING, SIGNALS_DIR as _SIGNALS, PENDING_SIGNAL as _PENDING
        BASE_DATA_DIR = _TRADING.parent
        TRADING_DATA_DIR = _TRADING
        SIGNALS_DIR = _SIGNALS
        PENDING_SIGNAL_FILE = _PENDING
    except Exception:
        BASE_DATA_DIR = Path.home() / ".deepcharts"
        TRADING_DATA_DIR = BASE_DATA_DIR / "trading"
        SIGNALS_DIR = TRADING_DATA_DIR / "signals"
        PENDING_SIGNAL_FILE = _WORKSPACE / "pending_quant_signal.json"

SWARM_TASK_DIR = Path.home() / ".hermes" / "swarm" / "tasks"
SWARM_RESULT_DIR = Path.home() / ".hermes" / "swarm" / "results"
SWARM_LOG_PATH = Path.home() / ".hermes" / "swarm" / "logs" / "hive.log"

# Ensure folders exist
for d in [TRADING_DATA_DIR, SIGNALS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

SIGNAL_SCANNER_URL = "http://localhost:8502"

# --- Theme (GitHub Dark inspired) ---
COLORS = {
    "bg": "#0E1117",
    "card": "#161B22",
    "border": "#30363D",
    "text": "#E6EDF3",
    "muted": "#8B949E",
    "accent": "#58A6FF",
    "green": "#3FB950",
    "red": "#F85149",
    "yellow": "#D29922",
    "chart_up": "#3FB950",
    "chart_down": "#F85149",
}

SIDEBAR_SECTIONS = [
    {
        "label": "Overview",
        "icon": "🏠",
        "pages": ["Home", "Core Status"],
    },
    {
        "label": "Terminal",
        "icon": "💻",
        "pages": ["Terminal", "Logs"],
    },
    {
        "label": "Trading",
        "icon": "📈",
        "pages": ["Signals", "Signal Scanner", "Trading Terminal", "Analytics"],
    },
    {
        "label": "Intel",
        "icon": "📡",
        "pages": ["Information"],
    },
    {
        "label": "System",
        "icon": "⚙️",
        "pages": ["System Health", "Jarvis", "OmniRoute", "Settings"],
    },
]

SIDEBAR_PAGES = [p for s in SIDEBAR_SECTIONS for p in s["pages"]]


def get_config() -> dict[str, Any]:
    return {
        "app_name": APP_NAME,
        "dashboard_title": DASHBOARD_TITLE,
        "layout": LAYOUT,
        "initial_sidebar_state": INITIAL_SIDEBAR_STATE,
        "supabase_url": SUPABASE_URL,
        "supabase_key": SUPABASE_KEY,
        "default_symbol": DEFAULT_SYMBOL,
        "default_timeframe": DEFAULT_TIMEFRAME,
        "deepcharts_root": str(DEEPCHARTS_ROOT),
        "hermes_root": str(HERMES_ROOT),
        "trading_data_dir": str(TRADING_DATA_DIR),
        "signals_dir": str(SIGNALS_DIR),
        "pending_signal_file": str(PENDING_SIGNAL_FILE),
        "swarm_task_dir": str(SWARM_TASK_DIR),
        "swarm_result_dir": str(SWARM_RESULT_DIR),
        "swarm_log_path": str(SWARM_LOG_PATH),
        "colors": COLORS,
        "sidebar_pages": SIDEBAR_PAGES,
        "sidebar_sections": SIDEBAR_SECTIONS,
        "mt5_timeframe_map": MT5_TIMEFRAME_MAP,
    }

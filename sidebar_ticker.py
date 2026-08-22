"""Sidebar ticker — live price strip for active trading pairs.

Polls MT5 (if available) and shows compact price cards in the sidebar.
Falls back to cached static values when MT5 is unavailable.
"""
from __future__ import annotations

from typing import Any

import streamlit as st

from config import get_config

COLORS = {
    "green": "#3FB950",
    "red": "#F85149",
    "accent": "#58A6FF",
    "bg": "#0E1117",
    "card": "#161B22",
    "border": "#30363D",
    "text": "#E6EDF3",
    "muted": "#8B949E",
    "yellow": "#D29922",
}

_DEFAULT_SYMBOLS = ["BTCUSD.m", "EURUSD.m", "GBPUSD.m", "XAUUSD.m"]
_TTL_SECONDS = 5


@st.cache_data(ttl=_TTL_SECONDS, show_spinner=False)
def _fetch_prices(symbols: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """Return {symbol: {bid, ask, change, change_pct}} from MT5 or static fallback."""
    results: dict[str, dict[str, Any]] = {}
    try:
        import MetaTrader5 as mt5
        if mt5.initialize():
            for sym in symbols:
                try:
                    tick = mt5.symbol_info_tick(sym)
                    if tick:
                        info = mt5.symbol_info(sym)
                        prev = getattr(info, "prev_close", None) or tick.bid
                        change = tick.bid - prev
                        change_pct = (change / prev * 100) if prev else 0.0
                        results[sym] = {
                            "bid": f"{tick.bid:.{(5 if 'JPY' not in sym else 3)}f}",
                            "ask": f"{tick.ask:.{(5 if 'JPY' not in sym else 3)}f}",
                            "change": f"{change:+.2f}",
                            "change_pct": f"{change_pct:+.2f}%",
                            "color": COLORS["green"] if change >= 0 else COLORS["red"],
                            "ok": True,
                        }
                    else:
                        results[sym] = {"ok": False}
                except Exception:
                    results[sym] = {"ok": False}
            mt5.shutdown()
            return results
    except Exception:
        pass

    # Fallback: static values when MT5 isn't running
    fallback = {
        "BTCUSD.m":  {"bid": "104250.00", "ask": "104255.00", "change": "+120.50", "change_pct": "+0.12%", "color": COLORS["green"], "ok": False},
        "EURUSD.m":  {"bid": "1.08450",   "ask": "1.08455",   "change": "-0.0012", "change_pct": "-0.11%", "color": COLORS["red"],   "ok": False},
        "GBPUSD.m":  {"bid": "1.26340",   "ask": "1.26345",   "change": "+0.0025", "change_pct": "+0.20%", "color": COLORS["green"], "ok": False},
        "XAUUSD.m":  {"bid": "2642.30",   "ask": "2642.80",   "change": "+5.60",   "change_pct": "+0.21%", "color": COLORS["green"], "ok": False},
    }
    return {s: fallback.get(s, {"ok": False}) for s in symbols}


def render_sidebar_ticker() -> None:
    """Render compact price cards in the sidebar."""
    cfg = get_config()
    mode_syms = (cfg.get("active_symbols") or _DEFAULT_SYMBOLS)
    if isinstance(mode_syms, list):
        symbols = tuple(mode_syms[:5])
    else:
        symbols = tuple(_DEFAULT_SYMBOLS[:5])

    prices = _fetch_prices(symbols)

    st.markdown(
        f'<div style="color:{COLORS["muted"]}; font-size:10px; font-weight:600;'
        f' letter-spacing:0.8px; text-transform:uppercase; margin-bottom:6px;">'
        f'📡 MARKET PULSE</div>',
        unsafe_allow_html=True,
    )

    for sym, data in prices.items():
        if not data.get("ok"):
            live_indicator = (
                f'<span style="color:{COLORS["yellow"]}; font-size:8px;" title="Demo mode — MT5 not connected">● cached</span>'
            )
        else:
            live_indicator = (
                f'<span style="color:{COLORS["green"]}; font-size:8px;">● live</span>'
            )

        html = f"""
        <div style="
            background:{COLORS['card']}; border:1px solid {COLORS['border']};
            border-radius:6px; padding:5px 10px; margin-bottom:4px;
            display:flex; justify-content:space-between; align-items:center;
        ">
          <span style="color:{COLORS['text']}; font-size:11px; font-weight:600;
                       font-family:monospace;">{sym.replace('.m','')}</span>
          <span style="color:{COLORS['text']}; font-size:11px; font-family:monospace;">
            {data.get('bid','—')}
          </span>
          <span style="color:{data.get('color', COLORS['muted'])}; font-size:10px;
                       font-family:monospace;">
            {data.get('change_pct','—')}
          </span>
          {live_indicator}
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)

    st.markdown(
        f'<div style="color:{COLORS["muted"]}; font-size:9px; text-align:right; margin-top:2px;">'
        f'Polling every {_TTL_SECONDS}s · MT5 preferred</div>',
        unsafe_allow_html=True,
    )

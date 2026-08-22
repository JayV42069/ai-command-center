"""Settings page — view & edit strategy_config.json (regime-first).

Enhanced: theme preset selector, keyboard shortcut reference, journal stats.
"""
from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime

import streamlit as st

from jarvis_theme import apply_jarvis_theme, THEME_PRESETS
from config import get_config
from widget_lib import COLORS

apply_jarvis_theme()

CONFIG_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "deepchartspro"
    / "jb_productions"
    / "src"
    / "strategy_config.json"
)


def _load_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        return {"error": str(e)}


def _save_config(data: dict) -> bool:
    try:
        bak = CONFIG_PATH.with_suffix(".json.bak")
        if CONFIG_PATH.exists():
            bak.write_text(CONFIG_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True
    except Exception:
        return False


def render_settings() -> None:
    st.title("Settings")
    st.caption("Live strategy_config.json · **regime_btc is current lock** · Saves create .bak backup")

    # ---- Theme presets ----
    st.subheader("🎨 Theme Preset")
    current_preset = st.session_state.get("theme_preset", "Midnight J.A.R.V.I.S.")
    preset_cols = st.columns(3)
    preset_names = list(THEME_PRESETS.keys())
    for i, name in enumerate(preset_names):
        with preset_cols[i % 3]:
            preset_colors = THEME_PRESETS[name]
            is_active = current_preset == name
            btn_type = "primary" if is_active else "secondary"
            if st.button(
                ("✅ " if is_active else "") + name,
                key=f"theme_{name}",
                type=btn_type,
                use_container_width=True,
            ):
                st.session_state.theme_preset = name
                st.session_state.theme_applied = name
                try:
                    from audio_feedback import play
                    play("success")
                except Exception:
                    pass
                st.rerun()

    st.markdown("---")

    # ---- Keyboard shortcuts reference ----
    st.subheader("⌨️ Keyboard Shortcuts")
    shortcuts = [
        ("⌘K / Ctrl+Shift+K", "Open Command Palette"),
        ("Ctrl+Shift+J", "Quick Journal capture"),
        ("ESC", "Close palette / dialogs"),
        ("↑ ↓", "Navigate palette results"),
        ("Enter", "Select palette result"),
    ]
    sc_cols = st.columns(2)
    for i, (key, desc) in enumerate(shortcuts):
        with sc_cols[i % 2]:
            st.markdown(
                f'<div style="display:flex; justify-content:space-between; padding:4px 8px; '
                f'background:{COLORS["card"]}; border:1px solid {COLORS["border"]}; '
                f'border-radius:4px; margin-bottom:3px;">'
                f'<span style="color:{COLORS["muted"]}; font-size:11px;">{desc}</span>'
                f'<kbd style="background:#1a2332; color:{COLORS["accent"]}; '
                f'border:1px solid {COLORS["border"]}; border-radius:3px; '
                f'padding:1px 6px; font-size:10px;">{key}</kbd>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown("---")

    # ---- Journal stats ----
    st.subheader("📔 Quick Journal Stats")
    try:
        from floating_journal import _load_entries, _detect_sentiment
        entries = _load_entries(limit=500)
        if entries:
            sentiments = [_detect_sentiment(e.get("text", "")) for e in entries]
            from collections import Counter
            counts = dict(Counter(sentiments))
            total = len(entries)
            sc1, sc2, sc3 = st.columns(3)
            sc1.metric("Total Entries", total)
            sc2.metric("Positive", counts.get("positive", 0))
            sc3.metric("Concerned", counts.get("concerned", 0))
            st.caption(f"📂 {total} total entries stored locally")
        else:
            st.caption("No journal entries yet.")
    except Exception:
        st.caption("Journal stats unavailable.")

    st.markdown("---")

    # ---- Strategy config ----
    config = _load_config()
    if "error" in config:
        st.error(f"Cannot load config: {config['error']}")
        return

    try:
        import sys
        _ws = Path(__file__).resolve().parent.parent.parent
        if str(_ws) not in sys.path:
            sys.path.insert(0, str(_ws))
        from st4rboy_core.router import mode_summary
        ms = mode_summary(config)
        st.info(
            f"Detected mode: **{ms.get('mode')}** · symbols={ms.get('active_symbols')} · "
            f"profile={ms.get('regime_profile')} · scalp={ms.get('scalp_enabled')}"
        )
    except Exception:
        pass

    ra = config.get("regime_adaptive") or {}
    with st.expander("Regime Adaptive (BTC H1) — PRIMARY", expanded=True):
        ra_enabled = st.checkbox("Enable regime adaptive", value=bool(ra.get("enabled", True)))
        ra_btc_only = st.checkbox("BTC only lock", value=bool(ra.get("btc_only", True)))
        ra_symbols = st.text_input(
            "Regime symbols",
            value=",".join(ra.get("symbols") or ["BTCUSD.m"]),
        )
        ra_tf = st.selectbox(
            "Timeframe",
            ["1h", "15m", "4h"],
            index=["1h", "15m", "4h"].index(ra.get("timeframe", "1h"))
            if ra.get("timeframe", "1h") in ["1h", "15m", "4h"]
            else 0,
        )
        adx_trend = st.number_input("ADX trend threshold", 10, 40, int(ra.get("adx_trend", 22)))
        adx_range = st.number_input("ADX range threshold", 5, 30, int(ra.get("adx_range", 14)))
        sl_pct = st.number_input("SL %", 0.5, 5.0, float(ra.get("sl_pct", 2.0)), 0.1)
        tp_pct = st.number_input("TP %", 1.0, 15.0, float(ra.get("tp_pct", 6.0)), 0.1)
        min_conf = st.number_input("Min confidence", 30, 90, int(ra.get("min_confidence", 55)))
        risk_pct = st.number_input(
            "Risk % per trade", 0.05, 1.0, float(ra.get("risk_per_trade_pct", 0.12)), 0.01
        )
        require_rising = st.checkbox("Require ADX rising", value=bool(ra.get("require_adx_rising", True)))
        trend_only = st.checkbox("Trend only (no range mode)", value=bool(ra.get("trend_only", True)))
        st.caption(ra.get("notes") or "profile v2_chosen — small edge, not miracle returns")

    ema = config.get("ema_strategy") or {}
    with st.expander("EMA Strategy (grind path — secondary)", expanded=False):
        fast = st.number_input("Fast EMA", 1, 100, int(ema.get("fast_period", 8)))
        slow = st.number_input("Slow EMA", 1, 200, int(ema.get("slow_period", 30)))
        ema_sl_atr = st.number_input(
            "SL ATR mult", 0.5, 10.0, float(ema.get("sl_atr_mult", 1.8)), 0.1
        )

    scalp = config.get("scalp_mode") or {}
    with st.expander("Micro Scalp Grind (disabled in current lock)", expanded=False):
        scalp_enabled = st.checkbox(
            "Enable micro scalps",
            value=bool(scalp.get("enabled", False)),
            help="Currently OFF for BTC regime lock. Only enable if you intend to leave regime-only mode.",
        )
        target_rr = st.slider("Target RR", 0.4, 2.0, float(scalp.get("target_rr", 1.2)), 0.1)
        min_conf_s = st.slider("Min conf", 20, 80, int(scalp.get("min_confidence", 50)))
        st.caption("Changing this can re-enable grind path — save carefully.")

    risk = config.get("risk_management") or {}
    with st.expander("Risk management (legacy top-level)"):
        risk_pct_legacy = st.number_input(
            "Risk per trade % (legacy)",
            0.05, 5.0, float(risk.get("risk_per_trade_percent", 0.15)), 0.05,
        )

    tg = config.get("telegram_alerts") or {}
    with st.expander("Telegram"):
        tg_enabled = st.checkbox("Alerts enabled", value=bool(tg.get("enabled", False)))

    if st.button("Save Changes", type="primary"):
        config["regime_adaptive"] = {
            **ra,
            "enabled": bool(ra_enabled),
            "btc_only": bool(ra_btc_only),
            "symbols": [s.strip() for s in ra_symbols.split(",") if s.strip()],
            "timeframe": ra_tf,
            "adx_trend": int(adx_trend),
            "adx_range": int(adx_range),
            "sl_pct": float(sl_pct),
            "tp_pct": float(tp_pct),
            "min_confidence": int(min_conf),
            "risk_per_trade_pct": float(risk_pct),
            "require_adx_rising": bool(require_rising),
            "trend_only": bool(trend_only),
        }
        config["active_pairs"] = config["regime_adaptive"]["symbols"]
        config["ema_strategy"] = {**ema, "fast_period": int(fast), "slow_period": int(slow), "sl_atr_mult": float(ema_sl_atr)}
        config["scalp_mode"] = {**scalp, "enabled": bool(scalp_enabled), "target_rr": float(target_rr), "min_confidence": int(min_conf_s)}
        config["risk_management"] = {**risk, "risk_per_trade_percent": float(risk_pct_legacy)}
        config["telegram_alerts"] = {**tg, "enabled": bool(tg_enabled)}
        sn = config.get("sniper_profile") or {}
        config["sniper_profile"] = {**sn, "active": bool(ra_enabled), "symbols": config["regime_adaptive"]["symbols"]}

        if _save_config(config):
            try:
                import sys
                _ws = Path(__file__).resolve().parent.parent.parent
                if str(_ws) not in sys.path:
                    sys.path.insert(0, str(_ws))
                from st4rboy_core.learning_bridge import log_evolve_event
                log_evolve_event("settings_ui_save", config=config, reason="ai_command_center_settings")
            except Exception:
                pass
            st.success(f"Saved at {datetime.now():%H:%M:%S} (backup .bak written)")
            st.rerun()
        else:
            st.error("Failed to write config")

    st.divider()
    st.subheader("Raw Config")
    st.json(config)

    st.markdown("---")
    st.subheader("Integrated paths")
    _cfg = get_config()
    st.code(
        f"""Trading data:   {_cfg.get('trading_data_dir')}
Signals dir:    {_cfg.get('signals_dir')}
Pending signal: {_cfg.get('pending_signal_file')}
Hermes swarm:   {_cfg.get('swarm_result_dir')}
""",
        language="text",
    )

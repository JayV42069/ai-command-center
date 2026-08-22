"""Signal Scanner page wrapper for AI Command Center.

Wires vision extraction (analyze_screenshot) -> Quant Context Builder ->
Quant Analyst Prompt (from jarvis_brain reasoning engine).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

import streamlit as st

DEEPCHARTS_ROOT = Path(__file__).resolve().parent.parent.parent / "deepchartspro"
if str(DEEPCHARTS_ROOT) not in sys.path:
    sys.path.insert(0, str(DEEPCHARTS_ROOT))

from signal_scanner import analyze_screenshot
from config import get_config
from jarvis.jarvis_brain import build_quant_context, get_quant_analyst_prompt


def _adapt_vision_for_quant(vision: Dict[str, Any]) -> Dict[str, Any]:
    """Map vision extraction to quant context via ST4RBOY normalize + live mode defaults."""
    try:
        import sys as _sys
        _ws = Path(__file__).resolve().parent.parent.parent
        if str(_ws) not in _sys.path:
            _sys.path.insert(0, str(_ws))
        from st4rboy_core.rec_parse import normalize_vision_payload
        from st4rboy_core.router import active_symbols, detect_mode, load_strategy_config

        adapted: Dict[str, Any] = normalize_vision_payload(dict(vision or {}))
        _cfg = load_strategy_config()
        _syms = active_symbols(_cfg)
        _mode = detect_mode(_cfg)
        adapted.setdefault("symbol", _syms[0] if _syms else "BTCUSD.m")
        if str(adapted.get("symbol", "")).upper() in ("UNKNOWN", "", "NONE") and _syms:
            adapted["symbol"] = _syms[0]
        if _mode.value == "regime_btc":
            adapted.setdefault("timeframe", "H1")
        else:
            adapted.setdefault("timeframe", "M15")
        adapted.setdefault("crossover_detected", False)
        adapted.setdefault("direction", "none")
        adapted.setdefault("h1_trend", "unknown")
        return adapted
    except Exception:
        adapted = dict(vision or {})
        if "price_current" in adapted and "current_price" not in adapted:
            adapted["current_price"] = adapted["price_current"]
        adapted.setdefault("symbol", "BTCUSD.m")
        adapted.setdefault("timeframe", "H1")
        adapted.setdefault("crossover_detected", False)
        adapted.setdefault("direction", "none")
        adapted.setdefault("h1_trend", "unknown")
        return adapted


def render_signal_scanner() -> None:
    cfg = get_config()
    st.title("📊 AI Signal Scanner")
    st.caption("Upload a chart screenshot or paste an image URL to get a structured trade signal. Quant reasoning engine is wired in.")

    with st.sidebar:
        st.markdown("**Shortcuts**")
        st.markdown(f"[🔗 Open alternate signal page]({cfg.get('signal_scanner_url', '#')})")

        st.markdown("---")
        st.caption("Quant Pipeline: Vision → Context → Analyst Prompt")

        # Clearly show which model does what
        try:
            from signal_scanner import get_current_vision_model, get_current_advice_model
            vis_model = get_current_vision_model()
            adv_model = get_current_advice_model()
            st.markdown("**Models in use:**")
            st.caption(f"Vision (reads image): `{vis_model}`")
            st.caption(f"Advice (gives SIGNAL / levels): `{adv_model}`")
            st.caption("→ Edit OLLAMA_ADVICE_MODEL in .env to change who gives advice")
            st.caption("Only 1GB on C:? Close Ollama → set OLLAMA_MODELS=F:\\ollama\\models → restart PC → MOVE .ollama\\models from C: to F: 5. Start Ollama")
        except:
            pass

        # Provider status
        try:
            from signal_scanner import _active_provider
            prov = _active_provider()
            if prov:
                if prov == "GOOGLE":
                    st.warning("Google free tier often has quota/timeout issues")
                st.success(f"Vision provider: {prov}")
        except:
            pass

    uploaded_file = st.file_uploader("Upload screenshot", type=["png", "jpg", "jpeg", "webp"], key="scan_upload_key_1")
    url_input = st.text_input("Or paste image URL")
    analyze = st.button("Analyze", type="primary")

    if analyze:
        image_bytes = None
        mime_type = "image/png"
        if uploaded_file is not None:
            image_bytes = uploaded_file.read()
            mime_type = uploaded_file.type or mime_type
        elif url_input.strip():
            import requests

            resp = requests.get(url_input.strip(), timeout=30)
            resp.raise_for_status()
            image_bytes = resp.content
            ct = resp.headers.get("Content-Type", "")
            if "webp" in ct:
                mime_type = "image/webp"
            elif "jpg" in ct or "jpeg" in ct:
                mime_type = "image/jpeg"
        else:
            st.error("Upload a file or paste a URL first.")
            return

        if image_bytes is not None:
            st.session_state["image_bytes"] = image_bytes
            st.session_state["mime_type"] = mime_type

            with st.spinner("Analyzing chart + running Quant reasoning..."):
                try:
                    vision_result = analyze_screenshot(image_bytes, mime_type)
                    adapted = _adapt_vision_for_quant(vision_result)
                    context = build_quant_context(adapted)
                    prompt = get_quant_analyst_prompt(context)

                    st.session_state["last_vision"] = vision_result
                    st.session_state["last_quant_context"] = context
                    st.session_state["last_quant_prompt"] = prompt
                    st.session_state["analysis_done"] = True

                except Exception as exc:
                    st.error(f"Analysis failed: {exc}")
                    import traceback
                    with st.expander("Traceback"):
                        st.code(traceback.format_exc())
                    return

    # Persistent results rendering
    if st.session_state.get("analysis_done") and st.session_state.get("last_vision"):
        image_bytes = st.session_state.get("image_bytes")
        if image_bytes:
            st.image(image_bytes, caption="Input chart", use_container_width=True)

        vision_result = st.session_state["last_vision"]
        context = st.session_state["last_quant_context"]
        prompt = st.session_state["last_quant_prompt"]

        st.subheader("1. Vision Extraction")
        st.json(vision_result)

        st.subheader("2. Quant Context (strategy-aware)")
        st.caption(
            f"Mode: **{context.get('mode', '?')}** · "
            f"Symbol: **{context.get('symbol')}** · "
            f"TF: **{context.get('timeframe')}** · "
            f"Regime profile: **{context.get('regime_profile') or 'n/a'}**"
        )
        st.json(context)

        st.subheader("3. Quant Analyst Prompt (mode-aware)")
        st.code(prompt, language="markdown")

        try:
            from signal_scanner import get_current_vision_model, get_current_advice_model
            vis_model = get_current_vision_model()
            adv_model = get_current_advice_model()
            st.markdown("### Models powering this scan")
            st.markdown(f"- **Vision** (image → structured data): `{vis_model}`")
            st.markdown(f"- **Advice** (the QuantAnalyst reasoning & output): `{adv_model}`")
            st.caption("Change advice model: edit OLLAMA_ADVICE_MODEL in .env")
            st.caption("Only 1GB on C:? Close Ollama → set OLLAMA_MODELS=F:\\ollama\\models → restart PC → MOVE .ollama\\models from C: to F:")
        except Exception:
            pass

        st.success("QuantCrawler pipeline executed.")

        st.markdown("---")
        col1, col2 = st.columns([1, 2])
        with col1:
            run_llm = st.button("🚀 Get Quant Recommendation", type="primary", use_container_width=True, key="get_rec_btn")
        with col2:
            st.caption("Uses your configured text LLM on the prompt above.")

        if run_llm:
            try:
                from signal_scanner import _get_text_provider, get_current_advice_model
                prov_name = get_current_advice_model() or _get_text_provider() or "LLM"
            except Exception:
                prov_name = "LLM"

            with st.spinner(f"QuantAnalyst thinking via {prov_name}..."):
                try:
                    from signal_scanner import get_quant_recommendation
                    rec = get_quant_recommendation(prompt)

                    sig = rec.get("signal", "HOLD")
                    conf = rec.get("confidence", 0)
                    raw = rec.get("raw", "")
                    prov = rec.get("provider", "unknown")

                    color = "#FFD700"
                    if sig == "BUY":
                        color = "#00FF88"
                    elif sig == "SELL":
                        color = "#FF3366"

                    st.markdown(
                        f"""
                        <div style="background:#161B22; border:1px solid #30363D; border-radius:8px; padding:16px; margin:12px 0;">
                            <div style="font-size:22px; font-weight:700; color:{color};">{sig}</div>
                            <div style="font-size:18px; margin-top:4px;">Confidence: <b>{conf}</b>/100 &nbsp;&nbsp; <span style="color:#8B949E;">via {prov}</span></div>
                            <div style="font-size:12px; color:#8B949E; margin-top:4px;">Advice model: {prov_name}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    if rec.get("error"):
                        st.warning(rec["error"])

                    with st.expander("Full LLM Response & Rationale"):
                        st.markdown(raw)

                    st.session_state["last_quant_recommendation"] = rec

                    # Hive + commit logic (kept for trading integration)
                    try:
                        home = Path.home() / ".hermes" / "swarm"
                        (home / "results").mkdir(parents=True, exist_ok=True)
                        import json, time
                        hid = f"scanner_{int(time.time())}"
                        (home / "results" / f"{hid}.json").write_text(json.dumps({
                            "source": "quantcrawler-scanner",
                            "rec": rec,
                            "context": context
                        }, indent=2, default=str))
                        st.caption(f"Saved to Hive results: {hid}")
                    except Exception:
                        pass

                    try:
                        import sys as _sys
                        from pathlib import Path as _P
                        _ws = _P(__file__).resolve().parent.parent.parent
                        if str(_ws) not in _sys.path:
                            _sys.path.insert(0, str(_ws))
                        from st4rboy_core.external import commit_scanner_result
                        from st4rboy_core.paths import PENDING_SIGNAL, SIGNALS_DIR

                        # Fill regime SL/TP from % when LLM omitted levels
                        _entry = rec.get("entry") or context.get("current_price")
                        _sl, _tp = rec.get("sl"), rec.get("tp")
                        try:
                            from st4rboy_core.rec_parse import fill_regime_levels
                            _filled = fill_regime_levels(
                                {
                                    "signal": rec.get("signal"),
                                    "entry": _entry,
                                    "sl": _sl,
                                    "tp": _tp,
                                },
                                price=_entry,
                                sl_pct=float(context.get("sl_pct") or 2.0),
                                tp_pct=float(context.get("tp_pct") or 6.0),
                            )
                            _entry = _filled.get("entry", _entry)
                            _sl = _filled.get("sl", _sl)
                            _tp = _filled.get("tp", _tp)
                        except Exception:
                            pass
                        core_sig = commit_scanner_result(
                            symbol=str(context.get("symbol") or "BTCUSD.m"),
                            action=str(rec.get("signal") or "HOLD"),
                            confidence=float(rec.get("confidence") or 0),
                            entry=_entry,
                            sl=_sl,
                            tp=_tp,
                            rationale=str(rec.get("rationale") or rec.get("raw") or "")[:300],
                            source="QuantScanner",
                            timeframe=str(context.get("timeframe") or ""),
                            meta={
                                "provider": rec.get("provider"),
                                "mode": context.get("mode") or rec.get("mode"),
                                "warnings": rec.get("warnings"),
                            },
                        )
                        st.success("Signal committed via ST4RBOY Core bus (pending + journal + archive)")
                        st.caption(
                            f"id={core_sig.signal_id} | action={core_sig.action} | "
                            f"pending={PENDING_SIGNAL.name} | archive={SIGNALS_DIR}"
                        )
                    except Exception as e:
                        # Legacy fallback write
                        try:
                            import json
                            import time as _time
                            from pathlib import Path as _P
                            from config import get_config as _get_cfg
                            _cfg = _get_cfg()
                            sig_path = _P(_cfg.get(
                                "pending_signal_file",
                                str(_P(__file__).resolve().parent.parent.parent / "pending_quant_signal.json"),
                            ))
                            trade_sig = {
                                "symbol": context.get("symbol", "BTCUSD.m"),
                                "action": rec.get("signal", "HOLD"),
                                "confidence": rec.get("confidence", 0),
                                "entry": rec.get("entry") or context.get("current_price"),
                                "sl": rec.get("sl"),
                                "tp": rec.get("tp"),
                                "rationale": rec.get("raw", "")[:300],
                                "source": "QuantScanner",
                                "timestamp": _time.time(),
                            }
                            sig_path.write_text(json.dumps(trade_sig, indent=2))
                            st.warning(f"Core bus failed ({e}); wrote legacy pending only")
                        except Exception as e2:
                            st.warning(f"Could not commit signal: {e2}")

                except Exception as exc:
                    st.error(f"LLM recommendation failed: {exc}")
                    import traceback
                    with st.expander("Traceback"):
                        st.code(traceback.format_exc())

        if st.button("🔄 New Analysis", type="secondary"):
            for key in ["analysis_done", "last_vision", "last_quant_context", "last_quant_prompt", "image_bytes", "last_quant_recommendation"]:
                st.session_state.pop(key, None)
            st.rerun()

    else:
        st.info("Upload a screenshot and click Analyze to begin.")

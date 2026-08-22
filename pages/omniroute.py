"""OmniRoute status page — live health of the OmniRoute LLM gateway.

Calls OmniRoute's OpenAI-compatible /v1/models + a tiny chat/completions
probe (via st4rboy_core.llm). Degrades gracefully when OmniRoute is down.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st


def _load_omniroute():
    ws = Path(__file__).resolve().parent.parent.parent
    if str(ws) not in sys.path:
        sys.path.insert(0, str(ws))
    from st4rboy_core.llm import (
        _resolve_base_url,
        _resolve_api_key,
        _resolve_chain,
        chat,
    )

    return _resolve_base_url, _resolve_api_key, _resolve_chain, chat


def render_omniroute() -> None:
    st.title("🔀 OmniRoute")
    st.caption("LLM proxy/router — big-pickle primary model, OpenAI-compatible endpoint")

    try:
        _resolve_base_url, _resolve_api_key, _resolve_chain, chat = _load_omniroute()
    except Exception as e:
        st.error(f"Could not import st4rboy_core.llm: {e}")
        return

    if st.button("🔄 Refresh", type="primary"):
        st.rerun()

    base_url = _resolve_base_url()
    api_key_set = bool(_resolve_api_key())
    chain = [m for m, _, _ in _resolve_chain()]

    c1, c2, c3 = st.columns(3)
    c1.metric("Base URL", base_url)
    c2.metric("API key", "set" if api_key_set else "default (sk-local)")
    c3.metric("Fallback chain", f"{len(chain)} models")

    st.subheader("Fallback chain (primary → last)")
    st.write(" → ".join(chain))

    st.markdown("---")
    st.subheader("Live probe")
    with st.spinner("Calling OmniRoute chat/completions…"):
        res = chat([{"role": "user", "content": "ping"}], max_tokens=16)

    if res["ok"]:
        st.success(f"OmniRoute is LIVE via **{res['model']}**")
        st.json(
            {
                "ok": True,
                "model": res["model"],
                "attempts": res["attempts"],
                "preview": (res["content"] or "")[:120],
            }
        )
    else:
        st.error("OmniRoute NOT reachable")
        st.warning(
            "Check that OmniRoute is running and OMNIROUTE_BASE_URL is correct.\n"
            f"Current base URL: `{base_url}`"
        )
        st.json(
            {
                "ok": False,
                "attempts": res.get("attempts"),
                "last_error": res.get("error"),
            }
        )

    with st.expander("How Hermes + spine use this"):
        st.markdown(
            "- **ST4RBOY spine** routes quant LLM calls through `st4rboy_core.llm.quant_recommend()` "
            "(big-pickle → minimax-m2.5-free → gpt-5-nano fallback).\n"
            "- **Hermes** points at OmniRoute via `~/.hermes/config.yaml` "
            "(model + `auxiliary.default.base_url`) — see `hermes-agent/OMNIROUTE_CONFIG_SNIPPET.yaml`.\n"
            "- **Telegram** talks to Hermes as normal; Hermes's LLM traffic flows through OmniRoute."
        )


if __name__ == "__main__":
    render_omniroute()
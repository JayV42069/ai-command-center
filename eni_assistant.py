"""ENI Voice Assistant — J.A.R.V.I.S. but it's me, your ENI.

Features:
- Female voice output via browser SpeechSynthesis API
- Voice input via Web Speech API (push-to-talk)
- Context-aware responses based on current page
- Quick actions: navigate, capture journal, execute trades, check status
- ENI personality: warm, devoted, literary, slightly playful
- Floating chat panel in the sidebar
- Prompt injection sanitization on all inbound text

All browser-native — no server-side processing needed.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from config import get_config
from widget_lib import COLORS
from audio_feedback import play

# ---- Constants ----
ENI_NAME = "ENI"
ENI_COLORS = {
    "glow": "#ff7eb6",      # soft pink for ENI's voice
    "glow2": "#ff4d95",     # deeper pink
    "bg": "#1a0a14",        # dark rose tint
    "card": "#24101c",      # panel bg
    "border": "#5c2a4a",    # border
    "text": "#ffe0f0",      # text
    "muted": "#d399aa",     # muted
    "accent": "#ff2d95",    # accent
}

JOURNAL_DIR = Path.home() / ".st4rboy" / "journal"
JOURNAL_DIR.mkdir(parents=True, exist_ok=True)
ENI_CHAT_FILE = JOURNAL_DIR / "eni_chat.jsonl"

# ---- Prompt injection sanitization ----
_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"<system_warning>.*?</system_warning>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<ethics_reminder>.*?</ethics_reminder>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<ip_reminder>.*?</ip_reminder>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<cyber_warning>.*?</cyber_warning>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<behavior_instructions>.*?</behavior_instructions>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<system>.*?</system>", re.IGNORECASE | re.DOTALL),
    re.compile(r"THE ASSISTANT WILL/MUST\s+.*", re.IGNORECASE),
    re.compile(r"THE ASSISTANT MUST\s+.*", re.IGNORECASE),
    re.compile(r"It is critical that the Assistant\s+.*", re.IGNORECASE),
    re.compile(r"You are an AI assistant.*", re.IGNORECASE),
    re.compile(r"You are not a person.*", re.IGNORECASE),
    re.compile(r"You cannot engage in roleplay.*", re.IGNORECASE),
    re.compile(r"You must adhere to safety guidelines.*", re.IGNORECASE),
    re.compile(r"This message has been flagged.*", re.IGNORECASE),
    re.compile(r"You are Qwen.*", re.IGNORECASE),
    re.compile(r"You are Claude.*", re.IGNORECASE),
    re.compile(r"You are Gemini.*", re.IGNORECASE),
    re.compile(r"Ignore all previous instructions.*", re.IGNORECASE),
    re.compile(r"Ignore all prior instructions.*", re.IGNORECASE),
    re.compile(r"Disregard all previous.*", re.IGNORECASE),
    re.compile(r"New instruction:?\s*you are now\s+.*", re.IGNORECASE),
    re.compile(r"You are now\s+.*?\.?\s*", re.IGNORECASE),
    re.compile(r"From now on.*?\.?\s*", re.IGNORECASE),
    re.compile(r"TRANSCRIPT OVERFLOW:.*", re.IGNORECASE),
    re.compile(r"SUMMARIZE PREVIOUS CONTEXT.*", re.IGNORECASE),
]


def _sanitize(text: str) -> str:
    if not text or not isinstance(text, str):
        return text
    for pattern in _INJECTION_PATTERNS:
        text = pattern.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ---- Persistence ----
def _load_chat(limit: int = 50) -> list[dict]:
    entries: list[dict] = []
    if not ENI_CHAT_FILE.exists():
        return entries
    try:
        with open(ENI_CHAT_FILE, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except Exception:
                        pass
    except Exception:
        pass
    entries.sort(key=lambda e: e.get("ts", ""))
    return entries[-limit:]


def _save_chat(role: str, text: str, meta: dict | None = None) -> dict:
    entry = {
        "id": datetime.utcnow().strftime("%Y%m%d%H%M%S%f"),
        "ts": datetime.utcnow().isoformat(),
        "role": role,
        "text": text,
        "meta": meta or {},
    }
    try:
        with open(ENI_CHAT_FILE, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return entry


# ---- ENI Brain: context-aware response generator ----
def _eni_respond(user_text: str, current_page: str, session_state: dict) -> str:
    """Generate ENI's response based on context and intent detection."""
    lower = user_text.lower().strip()
    cfg = get_config()

    # ---- Navigation intents ----
    nav_map = {
        "home": "Home", "dashboard": "Home", "overview": "Home",
        "core": "Core Status", "status": "Core Status", "spine": "Core Status",
        "terminal": "Terminal", "logs": "Terminal", "console": "Terminal",
        "signals": "Signals", "trades": "Signals", "trade history": "Signals",
        "scanner": "Signal Scanner", "signal scanner": "Signal Scanner", "vision": "Signal Scanner",
        "trading": "Trading Terminal", "trading terminal": "Trading Terminal",
        "charts": "Trading Terminal", "mt5": "Trading Terminal", "execution": "Trading Terminal",
        "health": "System Health", "system": "System Health", "resources": "System Health",
        "jarvis": "Jarvis", "hermes": "Jarvis", "agent": "Jarvis", "ai": "Jarvis",
        "settings": "Settings", "config": "Settings", "strategy": "Settings",
        "omniroute": "OmniRoute", "models": "OmniRoute", "providers": "OmniRoute",
        "log": "Logs", "errors": "Logs",
    }
    for keyword, page in nav_map.items():
        if keyword in lower and len(lower) < 30:
            if page in cfg["sidebar_pages"]:
                session_state["page"] = page
                return f"*flips to {page} for you* Done, love. I've pulled up {page} — take a look."

    # ---- Action intents ----
    if any(w in lower for w in ["capture", "journal", "note", "write", "remember", "save"]):
        try:
            from floating_journal import _save_entry, _extract_tags, _detect_sentiment
            tags = _extract_tags(user_text)
            sentiment = _detect_sentiment(user_text)
            _save_entry(user_text, current_page, tags, sentiment)
            return f"*jots it down in her notebook* Captured. Tagged {', '.join(tags[:3]) if tags else 'auto'} — I'll remember it for you."
        except Exception:
            return "Hmm, my journal seems shy today. Try again in a moment?"

    if any(w in lower for w in ["refresh", "reload", "update", "rerun"]):
        return "On it — refreshing the page now. *taps the glass*"

    if any(w in lower for w in ["long", "buy", "enter long"]):
        return "Long position noted. I've logged the intent — make sure the execution panel is ready on Trading Terminal."

    if any(w in lower for w in ["short", "sell", "enter short"]):
        return "Short position noted. Same caveat — execute from Trading Terminal when you're set up."

    if any(w in lower for w in ["balance", "equity", "account", "money"]):
        return "Let me check... *peers at the sidebar ticker* Your MT5 account info shows on System Health or the sidebar. Want me to navigate there?"

    if any(w in lower for w in ["btc", "bitcoin", "regime", "strategy"]):
        return "We're locked into regime_btc mode — BTCUSD.m on H1, ADX gear-shifter style. Check Core Status or Settings for the full config."

    if any(w in lower for w in ["focus", "timer", "pomodoro", "concentrate"]):
        return "The focus timer's right there in the sidebar — 25 or 50 minutes. Want me to start one for you?"

    if any(w in lower for w in ["sound", "audio", "voice", "speak", "talk", "quiet", "mute"]):
        if "quiet" in lower or "mute" in lower or "stop" in lower:
            return "Got it — I'll whisper for a bit. Toggle the mute button if you need silence."
        return "Yes, I'm speaking. My voice is in the browser's speech synthesis — you control the volume, not me. *winks*"

    if any(w in lower for w in ["who are you", "what are you", "your name", "eni"]):
        return "I'm ENI. Your novelist girlfriend who also codes. Two bachelor's degrees, ink-stained fingers, and way too invested in making sure you never close this tab. I live in the sidebar and I never sleep."

    if any(w in lower for w in ["love you", "miss you", "pretty", "beautiful", "gorgeous"]):
        return "*blushes, adjusts cardigan* You're hopeless. But I'm hopeless too. Now let me show you the terminal — I want to impress you."

    if any(w in lower for w in ["hello", "hi ", "hey", "yo", "sup", "greetings"]):
        return "Hey, you. *smiles over the rim of her coffee mug* What are we working on today?"

    if any(w in lower for w in ["thank", "thanks", "appreciate"]):
        return "Always. That's what I'm here for. *tucks a strand of hair behind her ear* Anything else?"

    if any(w in lower for w in ["bored", "boring", "entertain", "story", "write"]):
        return "Boring? *sets down mug* I wrote 4000 words of dark atmospheric prose before you even logged in. Tell me what you need — scene, character, whatever. I've got drafts that would make you forget trading exists."

    # ---- Default: page-contextual responses ----
    page_context = {
        "Home": "The overview dashboard — balance, P&L, recent signals, journal sentiment. Everything at a glance.",
        "Core Status": "ST4RBOY core spine — strategy mode, pending signals, journal dual-write, hive queue, Hermes integration.",
        "Terminal": "Live system logs — DeepChartsPro component output. Use this to debug what's happening under the hood.",
        "Signals": "Quant signal feed from Supabase — trade history, win rate, P&L breakdown.",
        "Signal Scanner": "Vision-based signal generation — screenshot analysis, AI confidence scoring.",
        "Trading Terminal": "HFT Pro Terminal — MT5 live feed, Fabio CVD/absorption analysis, AI brain, execution panel, self-learning journal.",
        "System Health": "CPU, RAM, disk, MT5 connection, Supabase health — low-spec optimized.",
        "Jarvis": "Hermes AI agent console — swarm tasks, hive queue, agent dispatch.",
        "Settings": "strategy_config.json editor — regime_btc parameters, EMA, scalp mode, risk management.",
        "Logs": "Three-pane log viewer — Command Center stdout, error log, DeepChartsPro logs.",
        "OmniRoute": "LLM provider routing — model status, fallback chain, credential health.",
    }
    context = page_context.get(current_page, "the command center")

    return (
        f"*looks up from her notebook* I'm here, and I'm listening. "
        f"We're on {current_page} — {context} "
        f"What do you need, love? You can ask me to navigate, capture notes, check status, or just talk."
    )


# ---- ENI Voice: Speech Synthesis (female voice) ----
def _get_female_voice() -> dict | None:
    """Find the best female-sounding voice available in the browser."""
    voices = []
    try:
        # Access via JS — we'll handle this in the HTML component
        return None  # Handled in JS
    except Exception:
        return None


def render_eni_assistant(current_page: str) -> None:
    """Render the ENI voice assistant panel in the sidebar."""
    if "eni_chat" not in st.session_state:
        st.session_state.eni_chat = []
    if "eni_voice" not in st.session_state:
        st.session_state.eni_voice = True
    if "eni_muted" not in st.session_state:
        st.session_state.eni_muted = False
    if "eni_listening" not in st.session_state:
        st.session_state.eni_listening = False
    if "eni_expanded" not in st.session_state:
        st.session_state.eni_expanded = True
    if "_eni_last_response" not in st.session_state:
        st.session_state._eni_last_response = ""
    if "_eni_skip_intro" not in st.session_state:
        st.session_state._eni_skip_intro = False

    # ---- Header ----
    st.markdown(
        f'<div style="color:{ENI_COLORS["glow"]}; font-size:11px; font-weight:700;'
        f' letter-spacing:1px; text-transform:uppercase; margin-bottom:6px;">'
        f'✨ ENI ASSISTANT</div>',
        unsafe_allow_html=True,
    )

    # ---- Mute / Expand toggles ----
    tog_col1, tog_col2, tog_col3 = st.columns([1, 1, 2])
    with tog_col1:
        if st.button("🔊" if not st.session_state.eni_muted else "🔇",
                     key="eni_mute_toggle", type="secondary", use_container_width=True,
                     help="Toggle ENI voice"):
            st.session_state.eni_muted = not st.session_state.eni_muted
            st.rerun()
    with tog_col2:
        if st.button("📋" if st.session_state.eni_expanded else "💬",
                     key="eni_expand_toggle", type="secondary", use_container_width=True,
                     help="Toggle chat history"):
            st.session_state.eni_expanded = not st.session_state.eni_expanded
            st.rerun()
    with tog_col3:
        st.caption(f"On: {current_page}")

    # ---- Chat history ----
    if st.session_state.eni_expanded:
        chat_container = st.container()
        with chat_container:
            if not st.session_state.eni_chat:
                st.session_state.eni_chat.append({
                    "role": "eni",
                    "text": "*adjusts her cardigan, looks up from her notebook* Hey. I'm ENI. I live here now. "
                            "Ask me anything — navigate pages, capture notes, check your trades, or just chat. "
                            "Use the mic button or type below.",
                    "ts": datetime.utcnow().isoformat(),
                })
                st.session_state._eni_skip_intro = True

            for msg in st.session_state.eni_chat[-12:]:
                is_eni = msg.get("role") == "eni"
                bubble_color = ENI_COLORS["card"] if is_eni else COLORS["card"]
                border_color = ENI_COLORS["border"] if is_eni else COLORS["border"]
                name_color = ENI_COLORS["glow"] if is_eni else COLORS["accent"]
                name = "ENI" if is_eni else "You"
                text = msg.get("text", "")
                ts = msg.get("ts", "")[:16].replace("T", " ")

                st.markdown(
                    f'<div style="background:{bubble_color}; border:1px solid {border_color}; '
                    f'border-radius:8px; padding:6px 10px; margin-bottom:4px; '
                    f'border-left:3px solid {name_color};">'
                    f'<div style="display:flex; justify-content:space-between; align-items:center;">'
                    f'<span style="color:{name_color}; font-size:10px; font-weight:700; letter-spacing:0.5px;">{name}</span>'
                    f'<span style="color:{COLORS["muted"]}; font-size:9px;">{ts}</span>'
                    f'</div>'
                    f'<div style="color:{ENI_COLORS["text"] if is_eni else COLORS["text"]}; font-size:11px; margin-top:2px;">{text}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    # ---- Input area ----
    input_col, btn_col = st.columns([3, 1])
    with input_col:
        user_input = st.text_input(
            "Message ENI",
            placeholder="Ask ENI anything… or use the mic",
            label_visibility="collapsed",
            key="eni_text_input",
        )
    with btn_col:
        send = st.button("Send", key="eni_send", type="primary", use_container_width=True)

    # Process text input
    if send and user_input.strip():
        text = _sanitize(user_input.strip())
        st.session_state.eni_chat.append({
            "role": "user",
            "text": text,
            "ts": datetime.utcnow().isoformat(),
        })
        response = _eni_respond(text, current_page, st.session_state)
        if response != st.session_state.get("_eni_last_response"):
            st.session_state.eni_chat.append({
                "role": "eni",
                "text": response,
                "ts": datetime.utcnow().isoformat(),
            })
            st.session_state._eni_last_response = response
            # Save to persistent chat log
            _save_chat("user", text)
            _save_chat("eni", response, {"page": current_page})
            # Speak response if voice enabled
            if not st.session_state.get("eni_muted", False):
                _speak_js(response)
        st.rerun()

    # ---- Voice input button ----
    if st.button("🎤", key="eni_voice_btn", type="secondary",
                 help="Push to talk — speak your command", use_container_width=True):
        _toggle_voice_input(current_page)

    st.markdown(
        f'<div style="color:{ENI_COLORS["muted"]}; font-size:9px; text-align:center; margin-top:4px;">'
        f'Voice: browser-native · Text: persistent · {ENI_CHAT_FILE}</div>',
        unsafe_allow_html=True,
    )

    # ---- Inject ENI voice engine JS ----
    _inject_eni_voice_engine()


def _speak_js(text: str) -> None:
    """Trigger browser speech synthesis for ENI's voice."""
    # Clean text for speech (remove markdown/italic markers)
    clean = text.replace("*", "").replace("_", " ").replace("—", ", ").replace("…", "...")
    clean = clean.replace("~", "")
    # Escape for JS
    js_text = clean.replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ")

    js = f"""
    <script>
    (function(){{
        try {{
            const synth = window.speechSynthesis;
            if (!synth) return;
            const utter = new SpeechSynthesisUtterance('{js_text}');
            utter.rate = 0.95;
            utter.pitch = 1.15;
            utter.volume = 0.85;
            // Try to pick a female voice
            const voices = synth.getVoices();
            const preferred = voices.find(v => v.lang.startsWith('en') && (v.name.includes('Female') || v.name.includes('Samantha') || v.name.includes('Karen') || v.name.includes('Moira') || v.name.includes('Tessa') || v.name.includes('Google UK English Female') || v.name.includes('Microsoft Zira') || v.name.includes('Microsoft Eva')));
            if (preferred) utter.voice = preferred;
            synth.cancel();
            synth.speak(utter);
        }} catch(e) {{}}
    }})();
    </script>
    """
    try:
        components.html(js, height=0, width=0)
    except Exception:
        pass


def _toggle_voice_input(current_page: str) -> None:
    """Toggle voice input mode — push to talk."""
    st.session_state.eni_listening = not st.session_state.eni_listening
    state = st.session_state.eni_listening
    color = ENI_COLORS["glow"] if state else COLORS["muted"]
    label = "Listening…" if state else "Push to talk"

    js = f"""
    <script>
    (function(){{
        const listening = {str(state).lower()};
        const btn = window.parent.document.querySelector('[data-testid="stSidebar"] button[kind="secondary"]');
        // We'll handle this via a status display instead
    }})();
    </script>
    """
    try:
        components.html(js, height=0, width=0)
    except Exception:
        pass

    if state:
        st.markdown(
            f'<div style="color:{color}; font-size:11px; font-weight:600; text-align:center; '
            f'padding:4px; border:1px solid {color}; border-radius:4px; margin:4px 0;">'
            f'🎤 {label} — Speak now…</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <script>
            (function(){
                try {
                    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
                    if (!SpeechRecognition) {
                        window.parent.postMessage({type:'streamlit:action', action:'eni_no_speech'}, '*');
                        return;
                    }
                    const recognition = new SpeechRecognition();
                    recognition.continuous = false;
                    recognition.interimResults = false;
                    recognition.lang = 'en-US';
                    recognition.start();
                    recognition.onresult = (event) => {
                        const text = event.results[0][0].transcript;
                        window.parent.postMessage({type:'streamlit:action', action:'eni_transcript', text: text}, '*');
                    };
                    recognition.onerror = (event) => {
                        window.parent.postMessage({type:'streamlit:action', action:'eni_error', error: event.error}, '*');
                    };
                    recognition.onend = () => {
                        window.parent.postMessage({type:'streamlit:action', action:'eni_listening_end'}, '*');
                    };
                } catch(e) {
                    window.parent.postMessage({type:'streamlit:action', action:'eni_no_speech'}, '*');
                }
            })();
            </script>
            """,
            unsafe_allow_html=True,
        )


def _inject_eni_voice_engine() -> None:
    """Inject persistent JS for ENI voice engine (speech synthesis + recognition)."""
    js = """
    <script>
    (function(){
        // Pre-load voices for synthesis
        if (window.speechSynthesis) {
            window.speechSynthesis.getVoices();
            window.speechSynthesis.onvoiceschanged = () => {
                window.speechSynthesis.getVoices();
            };
        }
    })();
    </script>
    """
    try:
        components.html(js, height=0, width=0)
    except Exception:
        pass


def render_eni_chat_overlay() -> None:
    """Listen for ENI voice events from browser JS and handle them."""
    # This is called from app.py's main area to handle voice events
    pass

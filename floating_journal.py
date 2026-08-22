"""Floating quick-journal: one-click thought capture from any page.

- Captures page context, timestamp, tags, sentiment
- Stores locally in ~/.st4rboy/journal/quick_captures.jsonl
- Floating button + compact inline UI in sidebar
- Recent entries feed accessible from any page
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

import streamlit as st

# ---- Paths ----
JOURNAL_DIR = Path.home() / ".st4rboy" / "journal"
JOURNAL_DIR.mkdir(parents=True, exist_ok=True)
QUICK_CAPTURE_FILE = JOURNAL_DIR / "quick_captures.jsonl"


# ---- Persistence ----
def _load_entries(limit: int = 50) -> list[dict]:
    entries: list[dict] = []
    if not QUICK_CAPTURE_FILE.exists():
        return entries
    try:
        with open(QUICK_CAPTURE_FILE, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except Exception:
                        pass
    except Exception:
        pass
    entries.sort(key=lambda e: e.get("ts", ""), reverse=True)
    return entries[:limit]


def _save_entry(text: str, page: str, tags: list[str], sentiment: str) -> dict:
    entry = {
        "id": datetime.utcnow().strftime("%Y%m%d%H%M%S%f"),
        "ts": datetime.utcnow().isoformat(),
        "text": text,
        "page": page,
        "tags": tags,
        "sentiment": sentiment,
    }
    try:
        with open(QUICK_CAPTURE_FILE, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return entry


# ---- NLP-ish helpers ----
def _extract_tags(text: str) -> list[str]:
    """Pull #hashtags from text, plus auto-tag known keywords."""
    found = re.findall(r"#(\w+)", text)
    known = {
        "trade": "trade", "trading": "trade", "buy": "trade", "sell": "trade",
        "long": "trade", "short": "trade", "signal": "signal",
        "brain": "brain", "ai": "ai", "llm": "ai",
        "bug": "bug", "error": "bug", "broken": "bug", "fix": "bug",
        "idea": "idea", "note": "note", "todo": "todo",
        "btc": "btc", "bitcoin": "btc",
        "focus": "focus", "timer": "focus", "pomodoro": "focus",
        "risk": "risk", "sl": "risk", "stop_loss": "risk",
        "win": "win", "profit": "win", "gain": "win",
        "loss": "loss", "drawdown": "loss",
    }
    lower = text.lower()
    for kw, tag in known.items():
        if kw in lower and tag not in found:
            found.append(tag)
    return list(dict.fromkeys(found))  # preserve order, dedupe


def _detect_sentiment(text: str) -> str:
    lower = text.lower()
    pos = sum(1 for w in ["great", "good", "nice", "win", "profit", "love",
                           "working", "fixed", "success", "bullish", "up"]
              if w in lower)
    neg = sum(1 for w in ["bad", "bug", "error", "broken", "fix", "fail",
                           "loss", "drawdown", "bearish", "down", "hate"]
              if w in lower)
    if pos > neg:
        return "positive"
    elif neg > pos:
        return "concerned"
    return "neutral"


# ---- UI ----
def render_quick_journal(current_page: str) -> None:
    """Compact quick-capture in the sidebar / inline area."""
    if "journal_expanded" not in st.session_state:
        st.session_state.journal_expanded = False
    if "journal_text" not in st.session_state:
        st.session_state.journal_text = ""
    if "journal_draft" not in st.session_state:
        st.session_state.journal_draft = ""

    # Floating toggle
    if not st.session_state.journal_expanded:
        if st.button("📝", key="journal_toggle", help="Quick capture (Ctrl+Shift+J)",
                     type="secondary", use_container_width=True):
            st.session_state.journal_expanded = True
            st.session_state.journal_text = ""
            st.rerun()
        return

    # Expanded capture UI
    st.markdown(
        f'<div style="color:{COLORS["accent"]}; font-size:11px; font-weight:600;'
        f' letter-spacing:0.5px; margin-bottom:4px;">⚡ QUICK CAPTURE · {current_page}</div>',
        unsafe_allow_html=True,
    )

    text = st.text_area(
        "Thought",
        value=st.session_state.journal_text,
        key="journal_input",
        label_visibility="collapsed",
        placeholder="What's on your mind? #tags auto-detected…",
        height=60,
    )
    st.session_state.journal_text = text

    col_a, col_b, col_c = st.columns([1, 1, 2])
    with col_a:
        if st.button("💾 Save", key="journal_save", type="primary", use_container_width=True):
            raw = (text or "").strip()
            if raw:
                tags = _extract_tags(raw)
                sentiment = _detect_sentiment(raw)
                _save_entry(raw, current_page, tags, sentiment)
                st.session_state.journal_text = ""
                st.session_state.journal_draft = ""
                try:
                    from audio_feedback import play
                    play("success")
                except Exception:
                    pass
                st.rerun()
    with col_b:
        if st.button("✕", key="journal_cancel", use_container_width=True):
            st.session_state.journal_expanded = False
            st.session_state.journal_text = ""
            st.rerun()

    st.markdown('<hr style="border-color:#1a3a5c; margin:6px 0;">', unsafe_allow_html=True)


def render_journal_feed(limit: int = 6) -> None:
    """Show recent quick captures inline."""
    entries = _load_entries(limit)
    if not entries:
        st.caption("No captures yet. Click 📝 to start.")
        return

    st.markdown(
        f'<div style="color:{COLORS["muted"]}; font-size:11px; font-weight:600;'
        f' letter-spacing:0.5px; margin-bottom:6px;">📔 RECENT CAPTURES</div>',
        unsafe_allow_html=True,
    )
    for entry in entries:
        text = entry.get("text", "")[:120]
        ts = entry.get("ts", "")[:16].replace("T", " ")
        page = entry.get("page", "?")
        sentiment = entry.get("sentiment", "neutral")
        tags = entry.get("tags", [])

        sentiment_colors = {
            "positive": COLORS["green"],
            "concerned": COLORS["red"],
            "neutral": COLORS["muted"],
        }
        sc = sentiment_colors.get(sentiment, COLORS["muted"])

        tags_html = " ".join(
            f'<span style="background:{COLORS["accent"]}22; color:{COLORS["accent"]};'
            f'border-radius:3px; padding:1px 5px; font-size:9px;">#{t}</span>'
            for t in tags[:4]
        )

        st.markdown(
            f'<div style="background:{COLORS["card"]}; border:1px solid {COLORS["border"]};'
            f'border-radius:6px; padding:6px 10px; margin-bottom:4px;'
            f'border-left:3px solid {sc};">'
            f'<div style="font-size:11px; color:{COLORS["text"]};">{text}</div>'
            f'<div style="display:flex; justify-content:space-between; align-items:center; margin-top:3px;">'
            f'<span style="font-size:9px; color:{COLORS["muted"]};">{page} · {ts}</span>'
            f'<span style="font-size:9px;">{tags_html}</span>'
            f'</div></div>',
            unsafe_allow_html=True,
        )

    st.caption(f"📂 {len(_load_entries(limit=9999))} total · "
               f"local · {QUICK_CAPTURE_FILE}")


def render_floating_journal(current_page: str, inline: bool = False) -> None:
    """Main entry point — either floating button or inline feed."""
    if inline:
        render_journal_feed()
    else:
        render_quick_journal(current_page)

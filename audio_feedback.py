"""Audio feedback system for the AI Command Center.

Plays crisp WebAudio tones via browser — no audio files required.
Threaded so it never blocks the UI.
"""
from __future__ import annotations

import threading
import logging

logger = logging.getLogger("audio")

# ---- Tone presets: (freq, duration, type, volume) ----
_TONES: dict[str, tuple[float, float, str, float]] = {
    "success":  (880.0, 0.12, "sine",     0.18),
    "success2": (1318.5, 0.15, "sine",   0.15),
    "danger":   (220.0,  0.25, "sawtooth", 0.20),
    "danger2":  (110.0,  0.30, "sawtooth", 0.15),
    "neutral":  (660.0,  0.06, "square",   0.10),
    "click":    (1000.0, 0.03, "sine",     0.08),
    "info":     (520.0,  0.10, "triangle", 0.12),
    "info2":    (780.0,  0.12, "triangle", 0.10),
    "special":  (523.25, 0.10, "sine",   0.18),
    "special2": (659.25, 0.10, "sine",   0.15),
    "special3": (783.99, 0.15, "sine",   0.14),
    "special4": (1046.5, 0.20, "sine",   0.12),
    "warn":      (330.0,  0.10, "square",  0.08),
    "warn2":     (247.0,  0.15, "square",  0.06),
}

_AUDIO_AVAILABLE: bool | None = None


def _check_audio() -> bool:
    global _AUDIO_AVAILABLE
    if _AUDIO_AVAILABLE is None:
        try:
            import streamlit_js_eval  # noqa: F401
            _AUDIO_AVAILABLE = True
        except Exception:
            _AUDIO_AVAILABLE = False
    return bool(_AUDIO_AVAILABLE)


def _play_js(tone: str = "success") -> None:
    """Play a tone via Streamlit component JS injection."""
    seq = _TONES.get(tone, _TONES["neutral"])
    tones_js = ", ".join(
        f'{{f:{f}, d:{d}, t:"{t}", v:{v}}}'
        for f, d, t, v in [seq]
    )
    js = f"""
    <script>
    (function(){{
        try {{
            const AC = window.AudioContext || window.webkitAudioContext;
            if (!AC) return;
            const ctx = new AC();
            const tones = [{tones_js}];
            tones.forEach((tn, i) => {{
                setTimeout(() => {{
                    const o = ctx.createOscillator();
                    const g = ctx.createGain();
                    o.type = tn.t;
                    o.frequency.value = tn.f;
                    g.gain.value = tn.v;
                    o.connect(g);
                    g.connect(ctx.destination);
                    o.start(ctx.currentTime);
                    g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + tn.d);
                    o.stop(ctx.currentTime + tn.d + 0.05);
                }}, i * 80);
            }});
        }} catch(e) {{}}
    }})();
    </script>
    """
    try:
        import streamlit.components.v1 as components
        components.html(js, height=0, width=0)
    except Exception:
        pass


def play(tone: str = "success") -> None:
    """Fire-and-forget tone in a background thread."""
    def _run() -> None:
        try:
            _play_js(tone)
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()


def play_sequence(*tones: str) -> None:
    """Play a sequence of tones in order."""
    for i, tone in enumerate(tones):
        threading.Thread(target=lambda t=tone, delay=i * 0.18: _delayed_play(t, delay), daemon=True).start()


def _delayed_play(tone: str, delay: float) -> None:
    import time
    time.sleep(delay)
    play(tone)

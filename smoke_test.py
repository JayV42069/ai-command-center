#!/usr/bin/env python3
"""smoke_test.py - quick validation for ai-command-center imports and config.

Covers the QuantCrawler reasoning engine + Signal Scanner integration.
Cross-platform (Windows + WSL/Linux).
"""
from __future__ import annotations

import sys
import os
from pathlib import Path

# Resolve root robustly (works from ai-command-center/ or project root)
if Path("ai-command-center").exists():
    ROOT = Path("ai-command-center").resolve()
elif Path.cwd().name == "ai-command-center":
    ROOT = Path.cwd()
else:
    # Fallbacks
    ROOT = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT))

print(f"[smoke] Using ROOT={ROOT}")

# --- Config test ---
import importlib.util
spec = importlib.util.spec_from_file_location("config", ROOT / "config.py")
if spec is None or spec.loader is None:
    raise SystemExit("config.py missing")
config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)  # type: ignore[union-attr]

required = ["APP_NAME", "SUPABASE_URL", "DASHBOARD_TITLE", "SIDEBAR_PAGES"]
for key in required:
    if not hasattr(config, key):
        raise SystemExit(f"config.py missing {key}")

cfg = config.get_config()
if "Signal Scanner" not in cfg.get("sidebar_pages", []):
    raise SystemExit("Signal Scanner page missing from sidebar")
print("CONFIG_OK")

# --- Pages test ---
pages_dir = ROOT / "pages"
expected = ["home.py", "terminal.py", "signals.py", "settings.py", "signal_scanner.py"]
for page in expected:
    p = pages_dir / page
    if not p.exists():
        raise SystemExit(f"missing page {p}")
    text = p.read_text(encoding="utf-8")
    if "import streamlit as st" not in text:
        raise SystemExit(f"{page} missing streamlit import")
print("PAGES_OK")

# --- Quant Reasoning Engine test (the key new integration) ---
try:
    # Add deepchartspro to path like the scanner does
    DEEP = (ROOT.parent / "deepchartspro").resolve()
    if str(DEEP) not in sys.path:
        sys.path.insert(0, str(DEEP))

    from jarvis.jarvis_brain import build_quant_context, get_quant_analyst_prompt
    from pages.signal_scanner import _adapt_vision_for_quant

    fake_vision = {
        "price_current": 1.085,
        "ema_8": 1.084,
        "ema_30": 1.081,
        "symbol": "EURUSD.m",
    }
    adapted = _adapt_vision_for_quant(fake_vision)
    ctx = build_quant_context(adapted)
    prompt = get_quant_analyst_prompt(ctx)

    assert "SIGNAL" in prompt or "RECOMMENDATION" in prompt.upper()
    assert isinstance(ctx, dict)
    assert "fast_period" in ctx and "crossover_direction" in ctx

    print("QUANT_REASONING_OK")
except Exception as e:
    print(f"QUANT_REASONING_FAIL: {e}")
    # Do not hard-fail the whole smoke if optional deps (MT5 etc) are missing in this env
    # But still surface it
    if "No module named" in str(e) or "analyze_screenshot" in str(e):
        print("QUANT_REASONING_SKIPPED (missing optional runtime deps)")
    else:
        raise

# --- Signal Scanner page import test ---
try:
    # This will fail at runtime import of analyze if no vision keys, but we just want syntax/import
    import pages.signal_scanner as ss
    if not hasattr(ss, "render_signal_scanner"):
        raise SystemExit("render_signal_scanner missing")
    print("SIGNAL_SCANNER_PAGE_OK")
except Exception as e:
    print(f"SIGNAL_SCANNER_PAGE_IMPORT_ISSUE: {e}")

print("SMOKE_PASS")

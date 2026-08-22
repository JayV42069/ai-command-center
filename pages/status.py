"""Status indicators displayed prominently near the top of the Home page."""
from __future__ import annotations

from typing import Optional

import streamlit as st

from config import get_config
from status_checks import STATUS_FUNCS

cfg = get_config()

st.title(cfg["dashboard_title"])
st.caption("Unified status for Hermes · MoonDevAI · DeepChartsPro · Just Markets MT5")
st.markdown("---")

st.subheader("System Status")
status_cols = st.columns(4)
for idx, fn in enumerate(STATUS_FUNCS):
    svc = fn()
    col = status_cols[idx]
    col.metric(svc.name, f"{svc.running}", svc.detail)

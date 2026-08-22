"""Command Palette — Cmd+K / Ctrl+K fuzzy search for instant navigation.

Renders as an HTML overlay so it feels native without triggering reruns.
Accessible from any page.
"""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components


PAGES = [
    {"name": "Home", "icon": "🏠", "desc": "Dashboard overview · P&L · recent signals",
     "category": "Overview"},
    {"name": "Core Status", "icon": "⚡", "desc": "ST4RBOY core · strategy mode · hive queue",
     "category": "Overview"},
    {"name": "Terminal", "icon": "💻", "desc": "Live system log viewer",
     "category": "Terminal"},
    {"name": "Logs", "icon": "📋", "desc": "Command Center · Error · DeepCharts logs",
     "category": "Terminal"},
    {"name": "Signals", "icon": "📡", "desc": "Quant signal feed + confidence analysis",
     "category": "Trading"},
    {"name": "Signal Scanner", "icon": "🔍", "desc": "Vision-based signal generation",
     "category": "Trading"},
    {"name": "Trading Terminal", "icon": "📈", "desc": "MT5 live charts · AI Brain · execution",
     "category": "Trading"},
    {"name": "System Health", "icon": "🖥️", "desc": "CPU · RAM · MT5 · Supabase status",
     "category": "System"},
    {"name": "Jarvis", "icon": "🤖", "desc": "Hermes AI agent console",
     "category": "System"},
{"name": "OmniRoute", "icon": "🔀", "desc": "LLM provider routing · model status",
      "category": "System"},
    {"name": "Settings", "icon": "⚙️", "desc": "strategy_config · regime · risk · themes",
     "category": "System"},
]

ACTIONS = [
    {"name": "Quick Journal", "icon": "📝", "desc": "Capture a thought (Ctrl+Shift+J)",
     "action": "journal", "category": "Tools"},
    {"name": "Focus Timer (25m)", "icon": "⏱️", "desc": "Start Pomodoro focus session",
     "action": "focus_25", "category": "Tools"},
    {"name": "Focus Timer (50m)", "icon": "🎯", "desc": "Start Deep Work session",
     "action": "focus_50", "category": "Tools"},
    {"name": "Refresh Current Page", "icon": "🔄", "desc": "Rerun current page",
     "action": "refresh", "category": "Tools"},
]


def _build_palette_html() -> str:
    pages_js = str(PAGES).replace("'", '"')
    actions_js = str(ACTIONS).replace("'", '"')

    return f"""
<div id="cmd-overlay" style="
    display:none; position:fixed; inset:0; z-index:9999;
    background:rgba(5,7,15,0.88); backdrop-filter:blur(10px);
    align-items:flex-start; justify-content:center; padding-top:14vh;
">
  <div id="cmd-box" style="
    width:580px; max-width:92vw;
    background:rgba(10,15,30,0.98); border:1px solid #1a3a5c;
    border-radius:14px; box-shadow:0 0 60px rgba(0,212,255,0.18);
    overflow:hidden; font-family:system-ui, sans-serif;
  ">
    <div style="display:flex; align-items:center; padding:14px 18px; gap:10px;
                border-bottom:1px solid #1a3a5c;">
      <span style="color:#00d4ff; font-size:18px;">⌘</span>
      <input id="cmd-input" type="text" placeholder="Search pages, actions…"
        autofocus
        style="
          flex:1; background:transparent; border:none; outline:none;
          color:#e0f7ff; font-size:15px; caret-color:#00d4ff;
        "
      />
      <kbd style="background:#1a2332; color:#7fb3d3; border:1px solid #1a3a5c;
                  border-radius:4px; padding:2px 7px; font-size:11px;">ESC</kbd>
    </div>
    <div id="cmd-results" style="max-height:340px; overflow-y:auto; padding:6px 0;"></div>
  </div>
</div>

<script>
(function(){{
  const PAGES = {pages_js};
  const ACTIONS = {actions_js};
  const ITEMS = [...PAGES.map(p=>({{...p, type:'page'}})),
                 ...ACTIONS.map(a=>({{...a, type:'action'}}))];

  const overlay = document.getElementById('cmd-overlay');
  const input   = document.getElementById('cmd-input');
  const results = document.getElementById('cmd-results');

  function show() {{
    overlay.style.display = 'flex';
    input.value = '';
    render(ITEMS);
    setTimeout(() => input.focus(), 50);
  }}
  function hide() {{ overlay.style.display = 'none'; }}

  function render(items) {{
    let html = '';
    let lastCat = '';
    items.forEach(item => {{
      if (item.category !== lastCat) {{
        lastCat = item.category;
        html += `<div style="color:#7fb3d3; font-size:10px; padding:6px 18px 2px;
                          letter-spacing:1px; text-transform:uppercase;">${{lastCat}}</div>`;
      }}
      const icon = item.icon || '📄';
      const name = item.name || '';
      const desc = item.desc || '';
      html += `<div data-cmd data-name="${{name}}" data-type="${{item.type}}" data-action="${{item.action || ''}}"
                   style="padding:9px 18px; cursor:pointer; display:flex; align-items:center; gap:10px;
                          transition:background 0.12s;"
                   onmouseover="this.style.background='rgba(0,212,255,0.07)'"
                   onmouseout="this.style.background='transparent'">
        <span style="font-size:16px; width:22px; text-align:center;">${{icon}}</span>
        <div style="flex:1; min-width:0;">
          <div style="color:#e0f7ff; font-size:13px; font-weight:500;">${{name}}</div>
          <div style="color:#7fb3d3; font-size:11px; white-space:nowrap;
                      overflow:hidden; text-overflow:ellipsis;">${{desc}}</div>
        </div>
        <span style="color:#1a3a5c; font-size:16px;">→</span>
      </div>`;
    }});
    if (!items.length) {{
      html = `<div style="color:#7fb3d3; padding:18px; text-align:center; font-size:13px;">No results</div>`;
    }}
    results.innerHTML = html;

    results.querySelectorAll('[data-cmd]').forEach(el => {{
      el.addEventListener('click', () => {{
        const name   = el.dataset.name;
        const type   = el.dataset.type;
        const action = el.dataset.action;
        if (type === 'page') {{
          window.parent.postMessage({{type:'streamlit:navigate', page: name}}, '*');
        }} else if (action) {{
          window.parent.postMessage({{type:'streamlit:action', action: action}}, '*');
        }}
        hide();
      }});
    }});
  }}

  input.addEventListener('input', () => {{
    const q = input.value.toLowerCase().trim();
    if (!q) {{ render(ITEMS); return; }}
    const filtered = ITEMS.filter(it =>
      it.name.toLowerCase().includes(q) ||
      (it.desc || '').toLowerCase().includes(q) ||
      (it.category || '').toLowerCase().includes(q)
    );
    render(filtered);
  }});

  input.addEventListener('keydown', e => {{
    if (e.key === 'Escape') hide();
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {{
      e.preventDefault();
      const items = results.querySelectorAll('[data-cmd]');
      if (!items.length) return;
      const active = results.querySelector('[data-active]');
      let idx = Array.from(items).indexOf(active);
      if (e.key === 'ArrowDown') idx = (idx + 1) % items.length;
      else idx = (idx - 1 + items.length) % items.length;
      items.forEach(i => i.removeAttribute('data-active'));
      items[idx].setAttribute('data-active', '1');
      items[idx].style.background = 'rgba(0,212,255,0.12)';
      items[idx].scrollIntoView({{block:'nearest'}});
    }}
    if (e.key === 'Enter') {{
      const active = results.querySelector('[data-active]') ||
                     results.querySelector('[data-cmd]');
      if (active) active.click();
    }}
  }});

  // Listen for open/close from Streamlit
  window.addEventListener('message', e => {{
    if (e.data.type === 'streamlit:open_cmd') show();
    if (e.data.type === 'streamlit:close_cmd') hide();
  }});

  // Click outside to close
  overlay.addEventListener('click', e => {{
    if (e.target === overlay) hide();
  }});
}})();
</script>
    """

    return html


def render_command_palette_trigger() -> None:
    """Render the palette toggle button in the main area."""
    if st.button("⌘K", key="cmd_palette_toggle", type="secondary",
                 help="Command Palette (Ctrl+Shift+K)", use_container_width=False):
        try:
            components.html(
                "<script>"
                "window.parent.postMessage({type:'streamlit:open_cmd'}, '*');"
                "</script>",
                height=0, width=0,
            )
        except Exception:
            pass
        st.rerun()


def render_command_palette_listener() -> None:
    """Inject the palette HTML into the main content area (hidden until toggled)."""
    components.html(_build_palette_html(), height=0, width=0)

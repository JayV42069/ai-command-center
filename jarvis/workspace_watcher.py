"""Advanced Workspace Perception — real-time trading system awareness."""
from __future__ import annotations
from pathlib import Path
import json
import os
from typing import Any, Dict, List
from dotenv import load_dotenv

try:
    import MetaTrader5 as mt5
    HAS_MT5 = True
except Exception:
    mt5 = None
    HAS_MT5 = False

# Lazy supabase client
_supabase = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent / "deepchartspro"


def _get_supabase():
    global _supabase
    if _supabase is None:
        try:
            env_path = PROJECT_ROOT / ".env"
            load_dotenv(dotenv_path=env_path)
            url = os.getenv("SUPABASE_URL")
            key = os.getenv("SUPABASE_KEY")
            if url and key:
                from supabase import create_client
                _supabase = create_client(url, key)
        except Exception:
            _supabase = False
    return _supabase if _supabase else None


def get_strategy_config() -> Dict[str, Any]:
    path = PROJECT_ROOT / "jb_productions" / "src" / "strategy_config.json"
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"error": str(e)}


def get_mt5_status() -> Dict[str, Any]:
    if not HAS_MT5:
        return {"status": "MT5 not available"}
    try:
        if not mt5.initialize():
            return {"status": "initialize failed"}
        acc = mt5.account_info()
        positions = mt5.positions_get() or []
        result = {
            "status": "connected",
            "login": getattr(acc, "login", None),
            "balance": getattr(acc, "balance", 0),
            "equity": getattr(acc, "equity", 0),
            "margin": getattr(acc, "margin", 0),
            "currency": getattr(acc, "currency", ""),
            "open_positions": len(positions),
            "positions": [
                {
                    "symbol": p.symbol,
                    "type": "BUY" if p.type == 0 else "SELL",
                    "volume": p.volume,
                    "profit": p.profit,
                    "price_open": p.price_open,
                }
                for p in positions
            ],
        }
        mt5.shutdown()
        return result
    except Exception as e:
        return {"status": "error", "error": str(e)}


def get_recent_trades(limit: int = 5) -> List[Dict]:
    db = _get_supabase()
    if not db:
        return []
    try:
        resp = db.table("trades").select("*").order("id", desc=True).limit(limit).execute()
        return resp.data or []
    except Exception:
        return []


def get_live_summary() -> str:
    cfg = get_strategy_config()
    mt5 = get_mt5_status()
    trades = get_recent_trades(3)
    ema = cfg.get("ema_strategy", {})
    return (
        f"Config: Fast EMA {ema.get('fast_period')}, Slow EMA {ema.get('slow_period')}, "
        f"SL ATR {ema.get('sl_atr_mult')}x\n"
        f"MT5: Balance {mt5.get('balance')} {mt5.get('currency')}, "
        f"Equity {mt5.get('equity')}, Open {mt5.get('open_positions')} positions\n"
        f"Recent trades: {len(trades)} logged"
    )


def get_cumulative_pnl(days: int = 30) -> dict:
    db = _get_supabase()
    if not db:
        return {"dates": [], "pnl": []}
    try:
        from datetime import datetime, timedelta
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        resp = (db.table("trades")
                .select("profit, close_time")
                .not_.is_("profit", "null")
                .gte("close_time", cutoff)
                .order("close_time")
                .execute())
        if not resp.data:
            return {"dates": [], "pnl": []}
        dates = []
        cumulative = []
        running = 0.0
        for row in resp.data:
            profit = float(row.get("profit") or 0)
            running += profit
            dates.append(row.get("close_time", "")[:10])
            cumulative.append(round(running, 2))
        return {"dates": dates, "pnl": cumulative}
    except Exception:
        return {"dates": [], "pnl": []}


def tail_recent_logs(n: int = 30) -> str:
    candidates = []
    for base in [PROJECT_ROOT, PROJECT_ROOT / "jb_productions"]:
        if base.exists():
            candidates.extend(base.rglob("*.log"))
    if not candidates:
        return "No logs found."
    latest = max(candidates, key=lambda p: p.stat().st_mtime)
    try:
        lines = latest.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-n:])
    except Exception as e:
        return f"Error: {e}"

"""Safe Actuator Layer — never corrupts files or leaves processes hanging."""
from __future__ import annotations
from pathlib import Path
import json
import subprocess
import tempfile
import shutil
import time
from typing import Any, Dict

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent / "deepchartspro"
VENV_PYTHON = PROJECT_ROOT / "venv" / "Scripts" / "python.exe"


def _atomic_json_write(path: Path, data: dict) -> None:
    with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8", dir=path.parent) as tmp:
        json.dump(data, tmp, indent=2)
        tmp_path = Path(tmp.name)
    shutil.move(str(tmp_path), str(path))


def modify_strategy_param(key: str, value: Any) -> Dict[str, Any]:
    config_path = PROJECT_ROOT / "jb_productions" / "src" / "strategy_config.json"
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        keys = key.split(".")
        d = config
        for k in keys[:-1]:
            if k not in d or not isinstance(d[k], dict):
                d[k] = {}
            d = d[k]
        d[keys[-1]] = value
        _atomic_json_write(config_path, config)
        return {"success": True, "message": f"Updated {key} \u2192 {value}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def pause_trading(minutes: int = 60) -> Dict[str, Any]:
    flag_path = PROJECT_ROOT / "jb_productions" / ".pause_trading"
    try:
        flag_path.write_text(str(minutes))
        return {"success": True, "message": f"Trading paused for {minutes} minutes"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def restart_process(script_name: str) -> Dict[str, Any]:
    script_path = PROJECT_ROOT / script_name if not script_name.startswith("jb_productions") else PROJECT_ROOT / script_name
    if not script_path.exists():
        return {"success": False, "error": f"Script not found: {script_path}"}

    killed = []
    if HAS_PSUTIL:
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                cmdline = " ".join(proc.info.get("cmdline") or [])
                if "python" in proc.info.get("name", "").lower() and str(script_path) in cmdline:
                    proc.terminate()
                    killed.append(proc.pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        time.sleep(1.5)
    else:
        subprocess.run(["taskkill", "/F", "/IM", "python.exe"], capture_output=True)

    try:
        new_proc = subprocess.Popen(
            [str(VENV_PYTHON), str(script_path)],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return {"success": True, "message": f"Restarted {script_name}", "new_pid": new_proc.pid, "killed": killed}
    except Exception as e:
        return {"success": False, "error": str(e)}


def trigger_backtest_sweep(years: float = 1.0) -> Dict[str, Any]:
    script = PROJECT_ROOT / "jb_productions" / "backtest_regime_btc.py"
    if not script.exists():
        return {"success": False, "error": f"{script.name} not found"}
    try:
        proc = subprocess.Popen(
            [str(VENV_PYTHON), str(script), "--sweep", "--years", str(years)],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return {"success": True, "message": f"Regime backtest sweep launched for {years} years", "pid": proc.pid}
    except Exception as e:
        return {"success": False, "error": str(e)}

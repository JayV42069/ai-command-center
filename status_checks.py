"""Realtime system status checks for the unified dashboard."""
from __future__ import annotations

import shutil
import socket
import subprocess
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class ServiceStatus:
    name: str
    running: bool
    detail: str
    color: str


def _tmux_session_exists(name: str) -> bool:
    try:
        out = subprocess.run(
            ["tmux", "list-sessions"], capture_output=True, text=True, check=False
        )
        return any(name == line.split(":")[0].strip() for line in out.stdout.splitlines() if line.strip())
    except Exception:
        return False


def _process_contains(term: str) -> bool:
    try:
        out = subprocess.run(["ps", "-ef"], capture_output=True, text=True, check=False)
        return any(term in line for line in out.stdout.splitlines())
    except Exception:
        return False


def _port_in_use(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.settimeout(0.4)
        s.connect(("127.0.0.1", port))
        return True
    except Exception:
        return False
    finally:
        try:
            s.close()
        except Exception:
            pass


def check_hermes() -> ServiceStatus:
    running = _process_contains("hermes gateway run")
    if running:
        return ServiceStatus("Hermes", True, "gateway running", "green")
    return ServiceStatus("Hermes", False, "gateway not detected", "red")


def check_moondev() -> ServiceStatus:
    running = _tmux_session_exists("moondev") or _process_contains("src/main.py")
    if running:
        return ServiceStatus("MoonDevAI", True, "agents active", "green")
    return ServiceStatus("MoonDevAI", False, "agents idle", "yellow")


def check_deepcharts() -> ServiceStatus:
    running = _tmux_session_exists("deepchartspro") or _port_in_use(8501)
    if running:
        return ServiceStatus("DeepChartsPro", True, "dashboard live", "green")
    return ServiceStatus("DeepChartsPro", False, "dashboard idle", "yellow")


def check_mt5() -> ServiceStatus:
    running = _process_contains("MetaTrader5")
    if running:
        return ServiceStatus("MT5", True, "connected", "green")
    return ServiceStatus("MT5", False, "no live session", "yellow")


STATUS_FUNCS: list[Callable[[], ServiceStatus]] = [
    check_hermes,
    check_moondev,
    check_deepcharts,
    check_mt5,
]

import ctypes
import json
import os
import py_compile
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "monday_entity_memory.db")
LOG_DIR = os.path.join(BASE_DIR, "logs")
CHECK_INTERVAL_SEC = 45
COOLDOWN_SEC = 90
MAX_RESTARTS_PER_WINDOW = 3
WINDOW_SEC = 900
CREATE_NO_WINDOW = 0x08000000

SERVICES = [
    {
        "name": "ollama",
        "port": 11434,
        "health_url": "http://127.0.0.1:11434/api/tags",
        "script": None,
        "cmd": ["ollama", "serve"],
    },
    {
        "name": "sovereign_daemon",
        "port": 8000,
        "health_url": "http://127.0.0.1:8000/api/health",
        "script": os.path.join(BASE_DIR, "sovereign_daemon.py"),
        "cmd": [sys.executable, os.path.join(BASE_DIR, "sovereign_daemon.py")],
    },
    {
        "name": "monday_holo_entity",
        "port": 8008,
        "health_url": "http://127.0.0.1:8008/api/entity/status",
        "script": os.path.join(BASE_DIR, "modules", "monday_holo_entity.py"),
        "cmd": [sys.executable, os.path.join(BASE_DIR, "modules", "monday_holo_entity.py")],
    },
    {
        "name": "revenue_streams_hub",
        "port": 8010,
        "health_url": "http://127.0.0.1:8010/api/streams/status",
        "script": os.path.join(BASE_DIR, "modules", "revenue_streams_hub.py"),
        "cmd": [sys.executable, os.path.join(BASE_DIR, "modules", "revenue_streams_hub.py")],
    },
]

_RESTART_HISTORY = {}
_LAST_RESTART = {}


def acquire_single_instance_mutex():
    if os.name != "nt":
        return True
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Global\\SovereignCore_MondayWatchdog_v2")
    last_err = ctypes.windll.kernel32.GetLastError()
    if last_err == 183:  # ERROR_ALREADY_EXISTS
        return None
    return mutex


def log_event(tool_name: str, summary: str):
    now = datetime.now(timezone.utc).isoformat()
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS tool_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, ts_utc TEXT NOT NULL, tool_name TEXT NOT NULL, summary TEXT NOT NULL)"
            )
            conn.execute("INSERT INTO tool_audit (ts_utc, tool_name, summary) VALUES (?, ?, ?)", (now, tool_name, summary[:500]))
    except Exception:
        pass


def is_healthy(url: str) -> bool:
    try:
        r = requests.get(url, timeout=3.0)
        return r.status_code == 200
    except Exception:
        return False


def kill_stale_port(port: int):
    if os.name != "nt" or port == 11434:
        return
    try:
        ps = (
            f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | "
            "Select-Object -ExpandProperty OwningProcess -Unique | "
            "ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=CREATE_NO_WINDOW, timeout=8)
    except Exception:
        pass


def check_once():
    os.makedirs(LOG_DIR, exist_ok=True)
    report = {}
    now_t = time.time()

    for svc in SERVICES:
        name = svc["name"]
        if is_healthy(svc["health_url"]):
            report[name] = "HEALTHY"
            continue

        # Circuit breaker & cooldown to prevent infinite respawn loops
        hist = [t for t in _RESTART_HISTORY.get(name, []) if (now_t - t) < WINDOW_SEC]
        _RESTART_HISTORY[name] = hist
        if (now_t - _LAST_RESTART.get(name, 0)) < COOLDOWN_SEC:
            report[name] = "COOLDOWN"
            continue
        if len(hist) >= MAX_RESTARTS_PER_WINDOW:
            report[name] = f"CIRCUIT_OPEN (see logs/{name}.log)"
            continue

        script = svc["script"]
        if script:
            if not os.path.exists(script):
                report[name] = "MISSING_SCRIPT"
                log_event("watchdog_error", f"{name}: missing {script}")
                continue
            try:
                py_compile.compile(script, doraise=True)
            except Exception as ex:
                report[name] = f"SYNTAX_ERROR ({ex})"
                log_event("watchdog_syntax_block", f"{name}: {ex}")
                continue

        kill_stale_port(svc["port"])
        log_fp = os.path.join(LOG_DIR, f"{name}.log")
        try:
            lf = open(log_fp, "a", encoding="utf-8", errors="replace")
            lf.write(f"\n--- [{datetime.now(timezone.utc).isoformat()}] Watchdog silent start: {name} ---\n")
            lf.flush()
            subprocess.Popen(
                svc["cmd"],
                cwd=BASE_DIR,
                stdout=lf,
                stderr=subprocess.STDOUT,
                creationflags=CREATE_NO_WINDOW,
            )
            _LAST_RESTART[name] = now_t
            _RESTART_HISTORY.setdefault(name, []).append(now_t)
            report[name] = "RESTARTED_SILENT"
            log_event("watchdog_restart", f"Silently restarted {name} (log: logs/{name}.log)")
        except Exception as ex:
            report[name] = f"RESTART_FAILED ({ex})"
            log_event("watchdog_error", f"{name}: {ex}")

    return report


if __name__ == "__main__":
    if "--once" in sys.argv:
        res = check_once()
        print(json.dumps({"ts_utc": datetime.now(timezone.utc).isoformat(), "status": res}, indent=2))
        sys.exit(0)

    mtx = acquire_single_instance_mutex()
    if mtx is None:
        sys.exit(0)  # Another watchdog instance is already running

    while True:
        check_once()
        time.sleep(CHECK_INTERVAL_SEC)
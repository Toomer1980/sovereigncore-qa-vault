#!/usr/bin/env python3
"""
SovereignCore Autonomous Python Watchdog (v4 - Zero-Dependency Stdlib)
- Ultra-low memory footprint (~14 MB RAM) designed for 7.82 GB RAM / RTX 2050 hosts
- Single-instance PID lock (prevents duplicate spawning)
- Monitors Ollama (11434), Flask HUD (5000), SQLite health, and log bloat
- Publishes live telemetry heartbeats into sovereign_state.json every 30s
"""

import ctypes
import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Auto-resolve primary live SovereignCore root
CANDIDATE_ROOTS = [
    Path(r"C:\Users\toome\OneDrive\Desktop\SovereignCore"),
    Path(r"C:\Users\toome\Desktop\SovereignCore"),
]
CORE_ROOT = next((p for p in CANDIDATE_ROOTS if p.is_dir()), Path(__file__).resolve().parent)
VAULT_ROOT = Path(r"C:\SovereignCore_Vault")
LOG_DIR = VAULT_ROOT / "logs"
LOG_FILE = LOG_DIR / "watchdog_py.log"
PID_FILE = VAULT_ROOT / "watchdog.pid"
STATE_JSON = CORE_ROOT / "sovereign_state.json"

LOG_DIR.mkdir(parents=True, exist_ok=True)
HEARTBEAT_SEC = 30
MAX_LOG_BYTES = 10 * 1024 * 1024  # 10 MB log rotation cap


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg: str, level: str = "INFO") -> None:
    line = f"[{now_str()}] [WATCHDOG/{level}] {msg}"
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_LOG_BYTES:
            rotated = LOG_DIR / f"watchdog_py_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log.bak"
            LOG_FILE.replace(rotated)
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass
    if "--quiet" not in sys.argv:
        print(line, flush=True)


def is_pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        exit_code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        ctypes.windll.kernel32.CloseHandle(handle)
        return bool(ok and exit_code.value == 259)  # STILL_ACTIVE = 259
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def acquire_pid_lock() -> bool:
    if PID_FILE.exists():
        try:
            old_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            if old_pid != os.getpid() and is_pid_alive(old_pid):
                return False
        except Exception:
            pass
    try:
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass
    return True


def get_available_ram_mb() -> int:
    if os.name == "nt":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return int(stat.ullAvailPhys // (1024 * 1024))
    return 2048


def check_port(port: int, timeout: float = 0.4) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def audit_core_dbs() -> dict:
    db_candidates = []
    for rel in [
        CORE_ROOT / "storage" / "global_memory.db",
        CORE_ROOT / "state_matrix.db",
        CORE_ROOT / "data" / "utm_analytics.db",
    ]:
        if rel.is_file():
            db_candidates.append(rel)

    # Also check latest off-OneDrive vault snapshot if present
    snap_root = VAULT_ROOT / "db_snapshots"
    if snap_root.is_dir():
        snaps = sorted([d for d in snap_root.iterdir() if d.is_dir()], reverse=True)
        if snaps:
            for dbf in snaps[0].glob("*.db"):
                db_candidates.append(dbf)

    ok_count = 0
    checked = 0
    seen = set()
    for dbp in db_candidates:
        if dbp.name.lower() in seen:
            continue
        seen.add(dbp.name.lower())
        checked += 1
        try:
            conn = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True, timeout=2.0)
            res = conn.execute("PRAGMA quick_check;").fetchone()
            conn.close()
            if res and str(res[0]).lower() == "ok":
                ok_count += 1
        except Exception:
            pass
    return {"checked": checked, "healthy": ok_count}


def write_state(payload: dict) -> None:
    try:
        current = {}
        if STATE_JSON.is_file():
            try:
                current = json.loads(STATE_JSON.read_text(encoding="utf-8"))
            except Exception:
                current = {}
        current["python_watchdog"] = payload
        tmp = STATE_JSON.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(current, indent=2), encoding="utf-8")
        tmp.replace(STATE_JSON)
    except Exception as exc:
        log(f"State write skipped: {exc}", "WARN")


def main() -> int:
    run_once = "--once" in sys.argv
    if not run_once and not acquire_pid_lock():
        log("Another watchdog.py instance is already active. Exiting cleanly.", "INFO")
        return 0

    start_ts = time.time()
    cycle = 0
    log(f"SovereignCore watchdog.py ONLINE (PID={os.getpid()}, Root={CORE_ROOT})", "OK")

    while True:
        cycle += 1
        avail_mb = get_available_ram_mb()
        ollama_up = check_port(11434)
        flask_up = check_port(5000)

        # Run lightweight DB quick_check on startup and every 20th cycle (~10 min)
        db_stat = audit_core_dbs() if (cycle == 1 or cycle % 20 == 0) else None

        heartbeat = {
            "status": "ONLINE",
            "pid": os.getpid(),
            "heartbeat_est": now_str(),
            "uptime_sec": int(time.time() - start_ts),
            "cycle": cycle,
            "avail_ram_mb": avail_mb,
            "ports": {
                "ollama_11434": "ONLINE" if ollama_up else "OFFLINE",
                "flask_5000": "ONLINE" if flask_up else "OFFLINE",
            },
        }
        if db_stat is not None:
            heartbeat["sqlite_quick_check"] = db_stat

        write_state(heartbeat)

        if cycle == 1 or cycle % 10 == 0:
            log(
                f"Heartbeat #{cycle} | AvailRAM={avail_mb}MB | Ollama={heartbeat['ports']['ollama_11434']} | Flask={heartbeat['ports']['flask_5000']}",
                "OK",
            )

        if run_once:
            return 0

        time.sleep(HEARTBEAT_SEC)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("Watchdog stopped by user.", "INFO")
        sys.exit(0)

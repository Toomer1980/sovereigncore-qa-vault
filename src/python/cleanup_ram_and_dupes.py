_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import os
import re
import subprocess
import sys

MY_PID = os.getpid()
D = chr(36)


def get_ram_stats():
    ps = (
        f"{D}os = Get-CimInstance Win32_OperatingSystem; "
        f"{D}tot = [math]::Round({D}os.TotalVisibleMemorySize / 1024, 1); "
        f"{D}free = [math]::Round({D}os.FreePhysicalMemory / 1024, 1); "
        f"{D}used = [math]::Round({D}tot - {D}free, 1); "
        f"{D}pct = [math]::Round(({D}used / {D}tot) * 100, 1); "
        f"[PSCustomObject]@{{TotalMB={D}tot; UsedMB={D}used; FreeMB={D}free; UsedPct={D}pct}} | ConvertTo-Json"
    )
    out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, creationflags=_NO_WIN_FLAG)
    return json.loads(out)


def get_top_procs():
    ps = (
        f"Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 "
        f"ProcessName, Id, @{{Name='MB';Expression={{[math]::Round({D}_.WorkingSet64/1MB,1)}}}} | ConvertTo-Json"
    )
    out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, creationflags=_NO_WIN_FLAG).strip()
    data = json.loads(out) if out else []
    return [data] if isinstance(data, dict) else data


def kill_duplicate_python_workers():
    ps = (
        f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
        f"Select-Object ProcessId, Name, CommandLine, CreationDate | ConvertTo-Json"
    )
    out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, creationflags=_NO_WIN_FLAG).strip()
    if not out:
        return 0
    procs = json.loads(out)
    if isinstance(procs, dict):
        procs = [procs]

    by_script = {}
    for p in procs:
        pid = int(p.get("ProcessId") or 0)
        cmd = str(p.get("CommandLine") or "")
        if pid == MY_PID or not cmd:
            continue
        m = re.search(r"([A-Za-z0-9_\-]+\.py)", cmd, re.I)
        if not m:
            continue
        script = m.group(1).lower()
        by_script.setdefault(script, []).append((str(p.get("CreationDate") or ""), pid, cmd))

    killed = 0
    for script, entries in by_script.items():
        if len(entries) <= 1:
            continue
        entries.sort()  # Keep the oldest stable listener (e.g. port 8010), kill newer dupes
        keep_pid = entries[0][1]
        for _, pid, _ in entries[1:]:
            r = subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, text=True)
            if r.returncode == 0:
                print(f"  [KILLED DUPLICATE] {script} PID={pid} (kept primary PID={keep_pid})")
                killed += 1
    return killed


def main():
    print("=" * 74)
    print(" SOVEREIGNCORE // RAM AUDIT & DUPLICATE PROCESS CLEANER")
    print("=" * 74)
    before = get_ram_stats()
    print(f"  [RAM BEFORE] Used={before['UsedMB']} MB / {before['TotalMB']} MB ({before['UsedPct']}%) | Free={before['FreeMB']} MB")

    print("\n  [TOP 10 MEMORY CONSUMERS]")
    for p in get_top_procs():
        print(f"    - {p['ProcessName']:<26} | PID={str(p['Id']):<7} | {p['MB']:>7.1f} MB")

    print("\n  [CHECKING DUPLICATE PYTHON WORKERS]")
    killed = kill_duplicate_python_workers()
    if killed == 0:
        print("    No duplicate SovereignCore Python workers running.")

    # Check if Ollama is holding a model in RAM
    ol = subprocess.run(["ollama", "ps"], capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    if ol.returncode == 0 and ol.stdout.strip():
        lines = [ln for ln in ol.stdout.strip().splitlines() if ln.strip()]
        print(f"\n  [OLLAMA LOADED MODELS] ({max(0, len(lines)-1)} active)")
        for ln in lines:
            print("    " + ln)

    after = get_ram_stats()
    freed = round(after["FreeMB"] - before["FreeMB"], 1)
    print(f"\n  [RAM AFTER]  Used={after['UsedMB']} MB / {after['TotalMB']} MB ({after['UsedPct']}%) | Freed={freed} MB")
    print("=" * 74)


if __name__ == "__main__":
    main()

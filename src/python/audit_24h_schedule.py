_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import glob
import json
import os
import py_compile
import subprocess
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = chr(36)

# A. Cleanly patch youtube_channel_overhaul.py retry loop (fixes earlier indentation rollback)
yco_fp = os.path.join(ROOT, "modules", "youtube_channel_overhaul.py")
if os.path.exists(yco_fp):
    src = open(yco_fp, encoding="utf-8-sig").read()
    old_loop = (
        "        resp = None\n"
        "        while resp is None:\n"
        "            status, resp = req.next_chunk()\n"
        "            if status:\n"
        '                print(f"  Upload progress: {int(status.progress() * 100)}%")'
    )
    new_loop = (
        "        import socket, time\n"
        "        socket.setdefaulttimeout(180)\n"
        "        resp, retries = None, 0\n"
        "        while resp is None:\n"
        "            try:\n"
        "                status, resp = req.next_chunk(num_retries=5)\n"
        "                retries = 0\n"
        "                if status:\n"
        '                    print(f"  Upload progress: {int(status.progress() * 100)}%")\n'
        "            except Exception as ex:\n"
        "                retries += 1\n"
        "                if retries > 10:\n"
        "                    raise\n"
        '                print(f"  [YT RETRY {retries}/10] {type(ex).__name__}, waiting {min(60, 5*retries)}s...")\n'
        "                time.sleep(min(60, 5 * retries))"
    )
    if "YT RETRY" not in src and old_loop in src:
        src = src.replace(old_loop, new_loop, 1)
        with open(yco_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        py_compile.compile(yco_fp, doraise=True)
        print("[PASS] Hardened chunked 4K upload retry loop in modules/youtube_channel_overhaul.py")

# B. Export and Display Full Next-24-Hour Automated Schedule
ps_fp = os.path.join(ROOT, "scripts", "Export-24hSchedule.ps1")
snap_fp = os.path.join(ROOT, "reports", "schedule_24h_snapshot.json")
ps_lines = [
    f'{D}out = @()',
    f'foreach ({D}t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue)) {{',
    f'    if ([string]{D}t.State -eq "Disabled") {{ continue }}',
    f'    {D}i = Get-ScheduledTaskInfo -TaskName {D}t.TaskName -ErrorAction SilentlyContinue',
    f'    {D}a = {D}t.Actions | Select-Object -First 1',
    f'    {D}out += [PSCustomObject]@{{',
    f'        Task = {D}t.TaskName',
    f'        State = [string]{D}t.State',
    f'        NextIso = if ({D}i -and {D}i.NextRunTime) {{ {D}i.NextRunTime.ToString("yyyy-MM-dd HH:mm") }} else {{ "OnBoot/Event" }}',
    f'        LastIso = if ({D}i -and {D}i.LastRunTime -and {D}i.LastRunTime.Year -gt 2000) {{ {D}i.LastRunTime.ToString("MM-dd HH:mm") }} else {{ "Never" }}',
    f'        LastCode = if ({D}i) {{ {D}i.LastTaskResult }} else {{ -1 }}',
    f'        Args = if ({D}a) {{ [string]{D}a.Arguments }} else {{ "" }}',
    f'    }}',
    f'}}',
    f'{D}out | ConvertTo-Json -Depth 3 | Set-Content -Path "{snap_fp}" -Encoding UTF8',
]
with open(ps_fp, "w", encoding="ascii", newline="\n") as f:
    f.write("\n".join(ps_lines) + "\n")
subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_fp], check=False, creationflags=_NO_WIN_FLAG)

tasks = json.load(open(snap_fp, encoding="utf-8-sig")) if os.path.exists(snap_fp) else []
if isinstance(tasks, dict):
    tasks = [tasks]

now = datetime.now()
cutoff = now + timedelta(hours=24)
due_24h, later, onboot = [], [], []
for t in tasks:
    nxt = t.get("NextIso", "")
    if nxt == "OnBoot/Event":
        onboot.append(t)
    else:
        try:
            dt = datetime.strptime(nxt, "%Y-%m-%d %H:%M")
            if dt <= cutoff:
                due_24h.append((dt, t))
            else:
                later.append((dt, t))
        except Exception:
            onboot.append(t)

due_24h.sort(key=lambda x: x[0])
later.sort(key=lambda x: x[0])

print("\n" + "=" * 82)
print(f" NEXT 24-HOUR AUTOMATED SCHEDULE (Active Tasks={len(tasks)} | Due in 24h={len(due_24h)})")
print("=" * 82)
print(f" {'NEXT RUN':<17} | {'LAST CODE':<10} | {'TASK NAME'}")
print("-" * 82)
for _, t in due_24h:
    print(f" {t['NextIso']:<17} | {str(t['LastCode']):<10} | {t['Task']}")
print("-" * 82)
print(f" UPCOMING LATER THIS WEEK ({len(later)} task(s)):")
for _, t in later:
    print(f" {t['NextIso']:<17} | {str(t['LastCode']):<10} | {t['Task']}")
print(f" ON-BOOT / EVENT TRIGGERS ({len(onboot)} task(s)): " + ", ".join(t["Task"] for t in onboot))

# C. Pinpoint which script is generating the 15-min live Stripe checkout sessions for monday_saas_solo
print("\n" + "=" * 82)
print(" DIAGNOSTIC: LOCATING 15-MIN LIVE STRIPE CHECKOUT PING SOURCE")
print("=" * 82)
hits = []
for fp in sorted(glob.glob(os.path.join(ROOT, "modules", "*.py"))):
    txt = open(fp, encoding="utf-8-sig", errors="replace").read()
    if "/api/streams/checkout" in txt and "monday_saas_solo" in txt:
        hits.append(os.path.basename(fp))
print("  Modules calling /api/streams/checkout with monday_saas_solo:", hits or "None found in modules/*.py")
for t in tasks:
    if any(k in t["Task"].lower() for k in ("15min", "12min", "compound", "masterautoloop", "hourly")):
        print(f"  [LOOP TASK] {t['Task']} -> {t['Args']}")
print("=" * 82)

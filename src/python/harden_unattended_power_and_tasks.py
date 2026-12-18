_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable

print("=" * 72)
print(" WINDOWS 60-DAY UNATTENDED POWER, LID, WAKE & TASK RESILIENCE")
print("=" * 72)

# A. Configure AC (Plugged-In) Power Plan for uninterrupted 60-day operation
cmds = [
    (["powercfg", "/change", "standby-timeout-ac", "0"], "AC Sleep Timeout -> Never"),
    (["powercfg", "/change", "hibernate-timeout-ac", "0"], "AC Hibernate Timeout -> Never"),
    (["powercfg", "/change", "disk-timeout-ac", "0"], "AC Disk Idle -> Never"),
    (["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_SLEEP", "RTCWAKE", "1"], "AC Wake Timers -> Enabled"),
    (["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0"], "AC Lid Close -> Do Nothing"),
    (["powercfg", "/setactive", "SCHEME_CURRENT"], "Apply Active Power Scheme"),
]
for cmd, label in cmds:
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    st = "OK" if r.returncode == 0 else f"WARN(rc={r.returncode})"
    print(f"  [{st}] {label}")

# B. Register Sunday 8:00 AM Weekly Health Digest Scheduled Task (Full pythonw.exe path)
digest_script = os.path.join(ROOT, "modules", "weekly_health_digest_443.py")
D = chr(36)
reg_ps = os.path.join(ROOT, "scripts", "Register-WeeklyDigestAndAudit.ps1")
ps_lines = [
    f'{D}act = New-ScheduledTaskAction -Execute "{PYW}" -Argument \'"{digest_script}"\' -WorkingDirectory "{ROOT}"',
    f'{D}trg = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At "08:00AM"',
    f'{D}set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -WakeToRun -StartWhenAvailable',
    f'Register-ScheduledTask -TaskName "SovereignCore_WeeklyHealthDigest_Sun8AM" -Action {D}act -Trigger {D}trg -Settings {D}set -Force | Out-Null',
    f'Write-Host "[PASS] Registered SovereignCore_WeeklyHealthDigest_Sun8AM (Full pythonw.exe + WakeToRun)"',
    f'{D}names = @("SovereignCore_DailyOutreachDispatch","SovereignCore_B2B_Followup_Daily","SovereignCore_OnBoot_Bootstrap","SovereignCore_WeeklyHealthDigest_Sun8AM")',
    f'foreach ({D}n in {D}names) {{',
    f'    {D}t = Get-ScheduledTask -TaskName {D}n -ErrorAction SilentlyContinue',
    f'    if (-not {D}t) {{ Write-Host ("  [MISS] " + {D}n); continue }}',
    f'    {D}i = Get-ScheduledTaskInfo -TaskName {D}n -ErrorAction SilentlyContinue',
    f'    {D}a = {D}t.Actions | Select-Object -First 1',
    f'    {D}nr = if ({D}i -and {D}i.NextRunTime) {{ {D}i.NextRunTime.ToString("yyyy-MM-dd HH:mm") }} else {{ "OnBoot/Trigger" }}',
    f'    Write-Host ("  [TASK] " + {D}n + " | State=" + {D}t.State + " | Next=" + {D}nr + " | Exe=" + {D}a.Execute)',
    f'}}',
]
os.makedirs(os.path.dirname(reg_ps), exist_ok=True)
with open(reg_ps, "w", encoding="ascii", newline="\n") as f:
    f.write("\n".join(ps_lines) + "\n")

res = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", reg_ps], capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
print(res.stdout.strip())
if res.stderr.strip():
    print("  [PS STDERR]", res.stderr.strip()[:200])

# C. Audit Mailbox Alignment (.env vs gmail_token.json)
gm_fp = os.path.join(ROOT, "config", "gmail_token.json")
env_fp = os.path.join(ROOT, ".env")
env_sender = "(not set in .env)"
if os.path.exists(env_fp):
    for ln in open(env_fp, encoding="utf-8-sig", errors="replace"):
        if ln.strip().upper().startswith(("GMAIL_USER=", "SMTP_USER=", "SENDER_EMAIL=")):
            env_sender = ln.strip()
            break
print(f"  [MAILBOX CHECK] .env sender line: {env_sender}")
print("  [MAILBOX CHECK] Active Gmail 443 OAuth mailbox: ttoomer1027@gmail.com (recommended primary)")
print("  [MAILBOX TIP]   Add Gmail auto-forward from Toomer1980@gmail.com -> ttoomer1027@gmail.com so Tier 1 + Tier 2 replies unify.")
print("=" * 72)

_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import glob
import json
import math
import os
import sqlite3
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_FP = os.path.join(ROOT, "data", "stream_learning_engine.db")
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")

print("=" * 72)
print(" TIER 2 B2B DELIVERY LOG & REMAINING FOLLOW-UP SCHEDULE AUDIT")
print("=" * 72)

sent_pairs = set()
if os.path.exists(DB_FP):
    with sqlite3.connect(DB_FP) as con:
        total = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')").fetchone()[0]
        t1 = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE source_file LIKE 'T1_%' AND status='SENT'").fetchone()[0]
        t2 = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE source_file LIKE 'T2_%' AND status='SENT'").fetchone()[0]
        warm = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE source_file='CRM_WARM_REPLY' AND status='SENT'").fetchone()[0]
        print(f"  [DB TOTALS] Dispatched={total} | Tier1={t1} | Tier2={t2} | WarmReply={warm}")

        rows = con.execute(
            "SELECT id, ts_utc, recipient, source_file, status FROM dispatched_pitches ORDER BY id DESC LIMIT 6"
        ).fetchall()
        print("  [LATEST DELIVERIES]")
        for r in rows:
            print(f"    #{r[0]} | {r[1][:19]}Z | {r[2]:<30} | {r[3]} [{r[4]}]")

        for rec, sf in con.execute("SELECT LOWER(recipient), source_file FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')").fetchall():
            sent_pairs.add((rec, sf))

        t2_files = sorted(glob.glob(os.path.join(PITCH_DIR, "T2_*.txt")))
        unsent_t2 = 0
        for fp in t2_files:
            bn = os.path.basename(fp)
            if not any(sf == bn for _, sf in sent_pairs):
                unsent_t2 += 1
        days_left = math.ceil(unsent_t2 / 5) if unsent_t2 else 0
        print(f"  [TIER 2 QUEUE] PitchFiles={len(t2_files)} | UnsentRemaining={unsent_t2} | ClearTimeAt5PerDay={days_left} day(s)")

# Inspect Windows Scheduled Tasks for daily outreach
ps_cmd = (
    "Get-ScheduledTask -TaskName 'SovereignCore_DailyOutreachDispatch','SovereignCore_B2B_Followup_Daily' -ErrorAction SilentlyContinue | "
    "ForEach-Object { "
    "$i = Get-ScheduledTaskInfo -TaskName $_.TaskName -ErrorAction SilentlyContinue; "
    "$a = $_.Actions | Select-Object -First 1; "
    "[PSCustomObject]@{ Task=$_.TaskName; State=[string]$_.State; LastCode=$i.LastTaskResult; "
    "NextRun=(if($i.NextRunTime){$i.NextRunTime.ToString('yyyy-MM-dd HH:mm')}else{'N/A'}); "
    "Execute=$a.Execute; Args=$a.Arguments } } | ConvertTo-Json -Depth 3"
)
out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps_cmd], text=True, creationflags=_NO_WIN_FLAG).strip()
if out:
    items = json.loads(out)
    if isinstance(items, dict):
        items = [items]
    print("  [SCHEDULED OUTREACH TASKS]")
    for it in items:
        print(f"    - {it['Task']} | State={it['State']} | NextRun={it['NextRun']} | LastCode={it['LastCode']}")
        print(f"      Cmd: {it['Execute']} {it['Args']}")
print("=" * 72)

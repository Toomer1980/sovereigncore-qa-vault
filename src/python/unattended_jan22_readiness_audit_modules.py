import json
import os
import py_compile
import re
import subprocess
import sys
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

D = chr(36)
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable

# A. Patch short_syndicator_x_reels.py so HTTP_402 stops loop immediately
syn_fp = os.path.join(ROOT, "modules", "short_syndicator_x_reels.py")
if os.path.exists(syn_fp):
    s_src = open(syn_fp, encoding="utf-8-sig").read()
    old_err = '                    print(f"  [X POST ERR]    {k} -> {xr}")'
    new_err = (
        '                    print(f"  [X POST ERR]    {k} -> {xr}")\n'
        '                    if xr.get("status") == "HTTP_402":\n'
        '                        print("  [X PAUSED]      Add credits at https://console.x.com -> Billing -> Credits")\n'
        '                        x_ready = False'
    )
    if "X PAUSED" not in s_src and old_err in s_src:
        s_src = s_src.replace(old_err, new_err, 1)
        with open(syn_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(s_src)
        py_compile.compile(syn_fp, doraise=True)

# B. Write & run scripts/Repair-TaskPaths.ps1 to fix bare pythonw.exe (2147942402) & snapshot all tasks
repair_ps = os.path.join(ROOT, "scripts", "Repair-TaskPaths.ps1")
snap_fp = os.path.join(ROOT, "reports", "scheduled_tasks_snapshot.json")
ps_lines = [
    f'{D}root = "{ROOT}"',
    f'{D}bad = "C:\\Users\\toome\\Desktop\\SovereignCore"',
    f'{D}pyw = "{PYW}"',
    f'{D}fixed = 0',
    f'{D}denied = 0',
    f'foreach ({D}t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue)) {{',
    f'    if ([string]{D}t.State -eq "Disabled") {{ continue }}',
    f'    {D}changed = {D}false',
    f'    {D}acts = @()',
    f'    foreach ({D}a in {D}t.Actions) {{',
    f'        {D}exe = [string]{D}a.Execute',
    f'        {D}arg = [string]{D}a.Arguments',
    f'        {D}wd  = [string]{D}a.WorkingDirectory',
    f"        if ({D}exe -match '^(python|python\\.exe|pythonw|pythonw\\.exe){D}') {{ {D}exe = {D}pyw; {D}changed = {D}true }}",
    f'        if ({D}exe -and {D}exe.Contains({D}bad)) {{ {D}exe = {D}exe.Replace({D}bad, {D}root); {D}changed = {D}true }}',
    f'        if ({D}arg -and {D}arg.Contains({D}bad)) {{ {D}arg = {D}arg.Replace({D}bad, {D}root); {D}changed = {D}true }}',
    f'        if (-not {D}wd -or {D}wd.Contains({D}bad)) {{ {D}wd = {D}root; {D}changed = {D}true }}',
    f'        {D}p = @{{ Execute = {D}exe; WorkingDirectory = {D}wd }}',
    f'        if ({D}arg) {{ {D}p["Argument"] = {D}arg }}',
    f'        {D}acts += New-ScheduledTaskAction @p',
    f'    }}',
    f'    if ({D}changed) {{',
    f'        try {{',
    f'            Set-ScheduledTask -TaskName {D}t.TaskName -Action {D}acts -ErrorAction Stop | Out-Null',
    f'            {D}fixed++',
    f'        }} catch {{',
    f'            {D}denied++',
    f'        }}',
    f'    }}',
    f'}}',
    f'{D}out = @()',
    f'foreach ({D}t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue | Sort-Object TaskName)) {{',
    f'    {D}info = Get-ScheduledTaskInfo -TaskName {D}t.TaskName -ErrorAction SilentlyContinue',
    f'    {D}a = {D}t.Actions | Select-Object -First 1',
    f'    {D}out += [PSCustomObject]@{{',
    f'        Task = {D}t.TaskName',
    f'        State = [string]{D}t.State',
    f'        LastCode = if ({D}info) {{ {D}info.LastTaskResult }} else {{ -1 }}',
    f'        Execute = if ({D}a) {{ [string]{D}a.Execute }} else {{ "" }}',
    f'        Arguments = if ({D}a) {{ [string]{D}a.Arguments }} else {{ "" }}',
    f'        WorkDir = if ({D}a) {{ [string]{D}a.WorkingDirectory }} else {{ "" }}',
    f'    }}',
    f'}}',
    f'{D}out | ConvertTo-Json -Depth 4 | Set-Content -Path "{snap_fp}" -Encoding UTF8',
    f'Write-Host ("TASK_REPAIR_RESULT:" + {D}fixed + ":" + {D}denied)',
]
os.makedirs(os.path.dirname(repair_ps), exist_ok=True)
os.makedirs(os.path.dirname(snap_fp), exist_ok=True)
with open(repair_ps, "w", encoding="ascii", newline="\n") as f:
    f.write("\n".join(ps_lines) + "\n")

rep_run = subprocess.run(
    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", repair_ps],
    capture_output=True, text=True, timeout=60,
)
repaired_n, denied_n = 0, 0
for ln in (rep_run.stdout or "").splitlines():
    if ln.startswith("TASK_REPAIR_RESULT:"):
        parts = ln.split(":")
        repaired_n, denied_n = int(parts[1]), int(parts[2])

# C. Audit all 8 subsystems
report = {"ts_utc": datetime.now(timezone.utc).isoformat(), "window": "2027-01-22 to 2027-03-22", "checks": {}}
print("\n" + "=" * 72)
print(" JAN 22 - MAR 22, 2027 UNATTENDED READINESS SCORECARD")
print("=" * 72)

# 1. Scheduled tasks & missing targets
tasks = json.load(open(snap_fp, encoding="utf-8-sig")) if os.path.exists(snap_fp) else []
if isinstance(tasks, dict):
    tasks = [tasks]
active_tasks = [t for t in tasks if t.get("State") != "Disabled"]
bare_exe = [t["Task"] for t in active_tasks if re.match(r"^(python|python\.exe|pythonw|pythonw\.exe)$", t.get("Execute", ""), re.I)]
missing_scripts = []
for t in active_tasks:
    arg = t.get("Arguments", "")
    m = re.search(r'([A-Za-z]:\\[^"\']+\.(?:py|ps1|bat|cmd))', arg, re.I)
    if m and not os.path.exists(m.group(1)):
        missing_scripts.append((t["Task"], m.group(1)))

t_status = "PASS" if (not bare_exe and not missing_scripts and denied_n == 0) else "WARN"
print(f"[{t_status}] 1. Scheduled Tasks : Active={len(active_tasks)} | RepairedNow={repaired_n} | BareExeLeft={len(bare_exe)} | MissingScripts={len(missing_scripts)}")
if denied_n > 0:
    print(f"       -> Access Denied on {denied_n} task(s). Run in Admin PowerShell: powershell -ExecutionPolicy Bypass -File scripts\\Repair-TaskPaths.ps1")
for tn, sp in missing_scripts[:5]:
    print(f"       -> Missing target in {tn}: {sp}")
report["checks"]["tasks"] = {"status": t_status, "active": len(active_tasks), "repaired": repaired_n, "denied": denied_n, "bare_exe": bare_exe, "missing_scripts": missing_scripts}

# 2. 4K Vault Masters & Tarot Shorts
v_ok = sum(1 for w in range(6, 15) if os.path.exists(os.path.join(ROOT, "Content_Vault_52Weeks", f"Week_{w:02d}_Sovereign_Alignment.mp4")) and os.path.getsize(os.path.join(ROOT, "Content_Vault_52Weeks", f"Week_{w:02d}_Sovereign_Alignment.mp4")) > 5_000_000)
t_ok = sum(1 for i in range(9) if os.path.exists(os.path.join(ROOT, "deliverables", "tarot_shorts", f"Tarot_PreRendered_{i:02d}.mp4")))
m_ok = os.path.exists(os.path.join(ROOT, "reports", "unattended_batch_manifest.json"))
b_status = "PASS" if (v_ok == 9 and t_ok == 9 and m_ok) else "WARN"
print(f"[{b_status}] 2. 4K Media Batch  : 4K_Vault={v_ok}/9 | Tarot_Shorts={t_ok}/9 | Manifest={m_ok}")
report["checks"]["media_batch"] = {"status": b_status, "vault_4k": v_ok, "tarot_shorts": t_ok}

# 3. Off-OneDrive Backup
bak_ts_fp = r"C:\SovereignCore_Backup\last_backup_utc.txt"
bak_ts = open(bak_ts_fp, encoding="utf-8-sig").read().strip() if os.path.exists(bak_ts_fp) else "MISSING"
bak_st = "PASS" if bak_ts != "MISSING" else "FAIL"
print(f"[{bak_st}] 3. Off-OneDrive Bak: {bak_ts} (C:\\SovereignCore_Backup)")
report["checks"]["backup"] = {"status": bak_st, "last_utc": bak_ts}

# 4. YouTube Primary Channel OAuth
yt_st = "FAIL"
yt_note = "Missing token"
yt_fp = os.path.join(ROOT, "config", "youtube_token.json")
if os.path.exists(yt_fp):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
        td = json.load(open(yt_fp, encoding="utf-8-sig"))
        creds = Credentials(token=td.get("token"), refresh_token=td.get("refresh_token"),
                            token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
                            client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"))
        if creds.refresh_token:
            creds.refresh(Request())
        ch = (build("youtube", "v3", credentials=creds).channels().list(part="id", mine=True).execute().get("items") or [{}])[0]
        cid = ch.get("id", "")
        yt_st = "PASS" if cid == "UCa-c8zShp_fB8o36nG2zolA" else "WARN"
        yt_note = f"Channel={cid} | RefreshToken={'YES' if td.get('refresh_token') else 'NO'}"
    except Exception as ex:
        yt_note = str(ex)[:110]
print(f"[{yt_st}] 4. YouTube OAuth   : {yt_note}")
report["checks"]["youtube"] = {"status": yt_st, "detail": yt_note}

# 5. Gmail 443 OAuth
gm_st, gm_note = "FAIL", "Missing token"
gm_fp = os.path.join(ROOT, "config", "gmail_token.json")
if os.path.exists(gm_fp):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        td = json.load(open(gm_fp, encoding="utf-8-sig"))
        creds = Credentials(token=td.get("token"), refresh_token=td.get("refresh_token"),
                            token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
                            client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"))
        if creds.refresh_token:
            creds.refresh(Request())
        r = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/profile", headers={"Authorization": "Bearer " + creds.token}, timeout=15)
        gm_st = "PASS" if r.status_code == 200 else "FAIL"
        gm_note = f"HTTP {r.status_code} | {r.json().get('emailAddress', '')}" if r.status_code == 200 else r.text[:100]
    except Exception as ex:
        gm_note = str(ex)[:110]
print(f"[{gm_st}] 5. Gmail 443 API   : {gm_note}")
report["checks"]["gmail"] = {"status": gm_st, "detail": gm_note}

# 6. X OAuth 2.0 + Auto-Refresh Token
x_st, x_note = "SKIP", "Not configured"
try:
    from modules.x_oauth2_client import load_token_data, get_valid_access_token
    xtd = load_token_data()
    if xtd.get("access_token"):
        xtok = get_valid_access_token()
        rx = requests.get("https://api.x.com/2/users/me", headers={"Authorization": "Bearer " + xtok}, timeout=15)
        has_rt = bool(xtd.get("refresh_token"))
        x_st = "PASS" if (rx.status_code == 200 and has_rt) else "WARN"
        uname = (rx.json().get("data") or {}).get("username", "?") if rx.status_code == 200 else f"HTTP {rx.status_code}"
        x_note = f"@{uname} | AutoRefresh={'YES' if has_rt else 'NO'} | Note: add X credits for posting"
except Exception as ex:
    x_st, x_note = "WARN", str(ex)[:110]
print(f"[{x_st}] 6. X OAuth 2.0     : {x_note}")
report["checks"]["x_oauth2"] = {"status": x_st, "detail": x_note}

# 7. Printify Shop & SKU Map
p_st, p_note = "WARN", "Unmapped"
map_fp = os.path.join(ROOT, "config", "printify_sku_map.json")
if os.path.exists(map_fp):
    pm = json.load(open(map_fp, encoding="utf-8-sig"))
    mapped = sum(1 for v in (pm.get("skus") or {}).values() if v.get("product_id") and v.get("variant_id"))
    tot = len(pm.get("skus") or {})
    p_st = "PASS" if mapped > 0 else "WARN"
    p_note = f"Shop={pm.get('shop_id')} | Products={len(pm.get('shop_products') or [])} | MappedSKUs={mapped}/{tot}"
print(f"[{p_st}] 7. Printify Bridge : {p_note}")
report["checks"]["printify"] = {"status": p_st, "detail": p_note}

# 8. Render Cloud Storefront & Stripe LIVE
r_st, r_note = "FAIL", "Timeout"
try:
    rr = requests.get("https://sovereigncore-gateway.onrender.com/api/streams/status", timeout=35)
    rj = rr.json()
    r_st = "PASS" if (rr.status_code == 200 and rj.get("stripe_key_mode") == "LIVE") else "WARN"
    r_note = f"HTTP {rr.status_code} | Streams={rj.get('streams_count')} | Stripe={rj.get('stripe_key_mode')}"
except Exception as ex:
    r_note = str(ex)[:110]
print(f"[{r_st}] 8. Render + Stripe : {r_note}")
report["checks"]["render_stripe"] = {"status": r_st, "detail": r_note}

out_fp = os.path.join(ROOT, "reports", "jan22_readiness_audit.json")
with open(out_fp, "w", encoding="utf-8", newline="\n") as f:
    json.dump(report, f, indent=2)
print("-" * 72)
print(f" Saved Audit Report -> {out_fp}")
print("=" * 72)

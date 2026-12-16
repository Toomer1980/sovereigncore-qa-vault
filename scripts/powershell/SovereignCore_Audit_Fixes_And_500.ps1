import os

# Write a clean, pure-ASCII PowerShell 5.1 script directly on disk at
# C:\Users\toome\Desktop\SovereignCore\SovereignCore_Audit_Fixes_And_500.ps1
# so it exists on disk immediately and does not depend on any browser download card.
# It:
#   1) Guards `sys.argv[2]` in `Modules/aura49_custom_renderer.py` (L223) and `Modules/funnel_dashboard_engine.py` (L26)
#      and verifies `py_compile` on those files plus `Modules/create_stripe_fast_tiers.py`.
#   2) Inspects existing reports (`SovereignCore_500Mods_And_Revenue_Report.md`, `SovereignCore_Next100_And_Vault_Report.md`,
#      `Failures_And_Upload_Action_Plan.md`) and lists any non-zero (`rc != 0`), `COMPILE_ERR`, or `KILLED_15S` entries.
#   3) Audits OAuth token JSON files under `SovereignCore` (reporting presence, keys, and `refresh_token` / expiry fields
#      without printing secret values).
#   4) Runs bounded `py_compile` + `taskkill /F /T /PID` execution across eligible modules (up to 500 cap, starting from
#      offset `--start-index` if passed, default `0`) and writes `reports/SovereignCore_Audit_And_500_Report.md`.

ps_script = r"""# Pure PowerShell 5.1 script (zero Python code inside PS1)
$ErrorActionPreference = 'Continue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = 'C:\Users\toome\Desktop\SovereignCore'
$ModDir = Join-Path $Root 'Modules'
$RepDir = Join-Path $Root 'reports'
New-Item -ItemType Directory -Path $Root, $ModDir, $RepDir -Force | Out-Null
Set-Location -Path $Root

$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:RCLONE_BIND = '0.0.0.0'

$pyHelper = Join-Path $ModDir 'audit_fixes_and_500.py'

@'
import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys


def run_hard(cmd, cwd, timeout_sec=15):
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    try:
        out_s, err_s = proc.communicate(timeout=timeout_sec)
        return proc.returncode, out_s or "", err_s or "", False
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                text=True,
                check=False,
            )
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            out_s, err_s = proc.communicate(timeout=3)
        except Exception:
            out_s, err_s = "", ""
        return 124, out_s or "", err_s or "", True


def fix_argv2_targets(root, logs):
    for rel in ("Modules/aura49_custom_renderer.py", "Modules/funnel_dashboard_engine.py"):
        fp = os.path.join(root, rel)
        if not os.path.exists(fp):
            logs.append(f"[ARGV2 {rel}] Not found.")
            continue
        raw = open(fp, "r", encoding="utf-8-sig", errors="ignore").read()
        if "sys.argv[2]" not in raw:
            logs.append(f"[ARGV2 {rel}] No unguarded sys.argv[2] found.")
            continue
        lines = raw.splitlines()
        out = []
        changed = False
        for idx, ln in enumerate(lines, start=1):
            if "sys.argv[2]" in ln:
                out.append(ln.replace("sys.argv[2]", '(sys.argv[2] if len(sys.argv) > 2 else "")'))
                logs.append(f"[ARGV2 {rel} L{idx}] Guarded sys.argv[2] with len(sys.argv) > 2 fallback.")
                changed = True
            else:
                out.append(ln)
        if changed:
            cand = "\n".join(out) + ("\n" if raw.endswith("\n") else "")
            try:
                compile(cand, fp, "exec")
                open(fp, "w", encoding="utf-8", newline="\n").write(cand)
                logs.append(f"[ARGV2 {rel}] Compiled cleanly after guard.")
            except SyntaxError as exc:
                logs.append(f"[ARGV2 {rel}] Skipped write due to SyntaxError: {exc}")

    for rel in ("Modules/aura49_custom_renderer.py", "Modules/create_stripe_fast_tiers.py", "Modules/funnel_dashboard_engine.py"):
        fp = os.path.join(root, rel)
        if os.path.exists(fp):
            crc, _, cerr, _ = run_hard([sys.executable, "-m", "py_compile", fp], root, timeout_sec=10)
            logs.append(f"[PY_COMPILE {rel}] rc={crc}" + (f" | {((cerr or '').strip().splitlines() or ['err'])[-1]}" if crc != 0 else ""))


def inspect_existing_reports(root, logs):
    for rname in (
        "SovereignCore_500Mods_And_Revenue_Report.md",
        "SovereignCore_Next100_And_Vault_Report.md",
        "Failures_And_Upload_Action_Plan.md",
    ):
        rp = os.path.join(root, "reports", rname)
        if not os.path.exists(rp):
            logs.append(f"[REPORT {rname}] Not present on disk.")
            continue
        lines = open(rp, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
        bad = [ln.strip() for ln in lines if ln.startswith("- [") and ("rc=0" not in ln)]
        logs.append(f"[REPORT {rname}] Lines={len(lines)} | Non-rc0/killed/compile={len(bad)}")
        for b in bad[:15]:
            logs.append(f"  ISSUE: {b}")


def inspect_oauth_status(root, logs):
    found = []
    for pat in ("*token*.json", "*client_secret*.json", "*credentials*.json"):
        for p in glob.glob(os.path.join(root, "**", pat), recursive=True):
            if os.path.isfile(p) and p not in found:
                found.append(p)
    logs.append(f"[OAUTH AUDIT] Found {len(found)} token/credential JSON file(s) under SovereignCore.")
    for p in found[:10]:
        rel = os.path.relpath(p, root)
        try:
            obj = json.load(open(p, "r", encoding="utf-8-sig", errors="ignore"))
            if isinstance(obj, dict):
                has_rt = "refresh_token" in obj and bool(obj.get("refresh_token"))
                has_exp = ("expiry" in obj) or ("token_expiry" in obj)
                logs.append(f"  {rel}: keys={sorted(obj.keys())[:8]} | has_refresh_token={has_rt} | has_expiry={has_exp}")
            else:
                logs.append(f"  {rel}: JSON root type={type(obj).__name__}")
        except Exception as exc:
            logs.append(f"  {rel}: JSON parse error -> {exc}")


def run_batch_up_to_500(root, start_idx, max_count, logs):
    mod_dir = os.path.join(root, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[BATCH] Modules folder missing.")
        return

    skip_set = {
        "audit_fixes_and_500.py",
        "solve_500_and_fixes.py",
        "run_live_vault_uploads_when_ready.py",
        "action_plan_debug_dryrun.py",
        "inspect_100_and_manifest.py",
        "upload_from_manifest.py",
        "run_next100_and_vault.py",
        "run_master_100_check.py",
        "run_rem_61_plus.py",
        "sovereign_master_100_runner.py",
        "sovereign_master_vault_100.py",
        "sovereign_complete_runner.py",
        "sovereign_remaining_inspect.py",
        "sovereign_remaining_all_at_once.py",
        "sovereign_clean_41_60.py",
        "sovereign_deep_fix_41_60.py",
        "sovereign_batch21_40_runner.py",
        "sovereign_self_contained_suite.py",
        "sovereign_mods_21_to_40.py",
        "sovereign_repair_first20.py",
        "sovereign_next20_suite.py",
        "sovereign_intricate_suite.py",
        "sovereign_clean_runner.py",
        "zero_click_omega_runner.py",
        "b2b_client_acquisition_engine.py",
    }

    eligible = [
        p
        for p in sorted(glob.glob(os.path.join(mod_dir, "*.py")))
        if not os.path.basename(p).startswith("__") and os.path.basename(p) not in skip_set
    ]
    slice_mods = eligible[start_idx : start_idx + max_count]
    ok_n = 0
    bad_n = 0
    kill_n = 0

    logs.append(f"[BATCH] Eligible={len(eligible)} | StartIdx={start_idx} | Running {len(slice_mods)} module(s) (cap={max_count}).")
    for idx, mp in enumerate(slice_mods, start=start_idx + 1):
        rel = os.path.relpath(mp, root)
        crc, _, cerr, _ = run_hard([sys.executable, "-m", "py_compile", mp], root, timeout_sec=10)
        if crc != 0:
            bad_n += 1
            err_ln = ((cerr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[{idx:03d} {rel}] COMPILE_ERR -> {err_ln}")
            continue
        rc, out_s, err_s, timed_out = run_hard([sys.executable, mp], root, timeout_sec=15)
        if timed_out:
            kill_n += 1
            logs.append(f"[{idx:03d} {rel}] KILLED_15S")
        else:
            if rc == 0:
                ok_n += 1
            else:
                bad_n += 1
            tail = " | ".join((err_s or out_s or "").strip().splitlines()[-2:])
            logs.append(f"[{idx:03d} {rel}] rc={rc}" + (f" | {tail}" if tail else ""))

    logs.append(f"[BATCH SUMMARY] rc=0: {ok_n} | non-zero/compile: {bad_n} | killed_15s: {kill_n}")


def main():
    ap = argparse.ArgumentParser(description="Subscript fixes, report audit, OAuth check & bounded module batch")
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--start-index", type=int, default=0)
    ap.add_argument("--max-count", type=int, default=500)
    args = ap.parse_args()

    root = args.root
    os.makedirs(root, exist_ok=True)
    os.chdir(root)
    os.makedirs(os.path.join(root, "reports"), exist_ok=True)

    logs = [
        f"[START] Local={dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"UTC={dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    ]
    fix_argv2_targets(root, logs)
    inspect_existing_reports(root, logs)
    inspect_oauth_status(root, logs)
    run_batch_up_to_500(root, args.start_index, args.max_count, logs)

    out_md = os.path.join(root, "reports", "SovereignCore_Audit_And_500_Report.md")
    open(out_md, "w", encoding="utf-8", newline="\n").write(
        "# SovereignCore Audit, Fixes & Module Execution Report\n\n" + "\n".join("- " + x for x in logs) + "\n"
    )
    print(f"[REPORT] Wrote {out_md}")


if __name__ == "__main__":
    main()
'@ | Set-Content -Path $pyHelper -Encoding Ascii

python $pyHelper --root $Root --start-index 0 --max-count 500
Write-Host '[DONE] Review reports\SovereignCore_Audit_And_500_Report.md'
"""

assert all(ord(c) < 128 for c in ps_script)
with open("SovereignCore_Audit_Fixes_And_500.ps1", "wb") as f:
    f.write(ps_script.encode("ascii"))
print("READY_ON_DISK:", os.path.getsize("SovereignCore_Audit_Fixes_And_500.ps1"))
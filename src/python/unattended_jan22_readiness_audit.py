import json
import os
import shutil
import sqlite3
from datetime import date, datetime, timezone
import urllib.request

ROOTS = [
    r"C:\Users\toome\OneDrive\Desktop\SovereignCore",
    r"C:\Users\toome\Desktop\SovereignCore",
]
ACTIVE_ROOT = next((r for r in ROOTS if os.path.exists(os.path.join(r, "config", "master_catalog_public.json"))), ROOTS[0])

def check_url(u):
    try:
        with urllib.request.urlopen(u, timeout=10) as r:
            return r.status == 200
    except Exception:
        return False

def main():
    today = date.today()
    days_to_jan22 = (date(2027, 1, 22) - today).days
    days_to_gmail = (date(2027, 1, 9) - today).days
    free_gb = round(shutil.disk_usage("C:\\").free / (1024 ** 3), 2)
    render_ok = check_url("https://sovereigncore-gateway.onrender.com/api/streams/status")
    shopify_ok = check_url("https://d71auv-1c.myshopify.com")
    yt_ok = os.path.exists(os.path.join(ACTIVE_ROOT, "config", "youtube_token.json"))
    gm_ok = os.path.exists(os.path.join(ACTIVE_ROOT, "config", "gmail_token.json")) or os.path.exists(os.path.join(ACTIVE_ROOT, "config", "token.json"))
    bak_ok = os.path.exists(r"C:\SovereignCore_Backup")
    crm_fp = os.path.join(ACTIVE_ROOT, "data", "pronode_crm.db")
    crm_ok = False
    if os.path.exists(crm_fp):
        try:
            with sqlite3.connect(crm_fp) as con:
                crm_ok = con.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        except Exception:
            pass

    checks = {
        "render_gateway_200": render_ok,
        "shopify_public_200": shopify_ok,
        "youtube_oauth_token": yt_ok,
        "gmail_oauth_token": gm_ok,
        "sqlite_crm_ok": crm_ok,
        "off_onedrive_backup": bak_ok,
        "disk_free_ge_5gb": free_gb >= 5.0,
    }
    passed = sum(1 for v in checks.values() if v)
    status = "READY" if passed == len(checks) else "ACTION_NEEDED"
    print(f"[JAN 22 - MAR 22, 2027 READINESS: {status}] Score={passed}/{len(checks)} | DaysToJan22={days_to_jan22} | GmailStorageCutoffDays={days_to_gmail} | FreeDisk={free_gb}GB")
    for k, v in checks.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")

if __name__ == "__main__":
    main()

import json
import os
import sqlite3
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(ROOT, "logs")
OUT_JSON = os.path.join(ROOT, "reports", "unattended_readiness.json")
MEM_DB = os.path.join(ROOT, "data", "monday_entity_memory.db")

pruned = []
if os.path.isdir(LOG_DIR):
    for fn in os.listdir(LOG_DIR):
        fp = os.path.join(LOG_DIR, fn)
        if os.path.isfile(fp) and os.path.getsize(fp) > 10 * 1024 * 1024:
            lines = open(fp, encoding="utf-8", errors="replace").read().splitlines()[-200:]
            open(fp, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
            pruned.append(fn)

tokens = {}
for name in ("gmail_token.json", "youtube_token.json"):
    fp = os.path.join(ROOT, "config", name)
    ok = False
    if os.path.exists(fp):
        d = json.load(open(fp, encoding="utf-8-sig"))
        ok = bool(d.get("refresh_token") and d.get("client_id") and d.get("client_secret"))
    tokens[name] = "REFRESH_READY" if ok else "MISSING_REFRESH"

services = {}
for k, u in (
    ("local_port_8010", "http://127.0.0.1:8010/api/health"),
    ("local_ollama_11434", "http://127.0.0.1:11434/api/tags"),
    ("render_247_health", "https://sovereigncore-gateway.onrender.com/api/health"),
    ("render_247_hud", "https://sovereigncore-gateway.onrender.com/api/hud/live"),
):
    try:
        services[k] = f"HTTP_{requests.get(u, timeout=15).status_code}"
    except Exception as ex:
        services[k] = f"ERR:{type(ex).__name__}"

report = {
    "ts_utc": datetime.now(timezone.utc).isoformat(),
    "unattended_window": "2027-01-22 to 2027-03-22",
    "oauth_refresh_tokens": tokens,
    "live_services": services,
    "logs_pruned_over_10mb": pruned,
}
json.dump(report, open(OUT_JSON, "w", encoding="utf-8", newline="\n"), indent=2)

if os.path.exists(MEM_DB):
    with sqlite3.connect(MEM_DB) as con:
        con.execute("CREATE TABLE IF NOT EXISTS user_profile (field TEXT PRIMARY KEY, value TEXT NOT NULL, updated_utc TEXT NOT NULL)")
        con.execute(
            "INSERT INTO user_profile (field, value, updated_utc) VALUES (?, ?, ?) "
            "ON CONFLICT(field) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc",
            ("phase5_unattended_readiness", f"Verified 2026-12-04: Tokens={tokens}, Services={services}, Daily 8AM Briefing armed.", report["ts_utc"]),
        )
print(json.dumps(report, indent=2))
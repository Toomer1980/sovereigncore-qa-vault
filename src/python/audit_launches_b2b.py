import json, os, sqlite3, requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
print("=" * 68)
print(" CDX-002 / CDX-003 LAUNCH & 48H B2B REPLY AUDIT")
print("=" * 68)

# Check local Codex publish state files
for rel in ("data/codex_launch_state.json", "data/codex_published.json", "reports/codex_launch_log.json"):
    fp = os.path.join(ROOT, rel)
    if os.path.exists(fp):
        print(f"  [CODEX STATE] {rel}:", open(fp, encoding="utf-8-sig").read()[:400].replace("\n", " "))

# Check B2B CRM replied/contacted counts
db_fp = os.path.join(ROOT, "data", "pronode_crm.db")
if os.path.exists(db_fp):
    with sqlite3.connect(db_fp) as con:
        stages = con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall()
        print("  [B2B CRM STAGES]", dict(stages))
        replied = con.execute("SELECT company, email, stage, updated_utc FROM prospects WHERE UPPER(stage) IN ('REPLIED','PROPOSAL_SENT','HOT','CLOSED_WON') ORDER BY updated_utc DESC LIMIT 10").fetchall()
        for r in replied:
            print("    -> CRM:", r)

# Check Gmail 443 for any replies in last 48h
gm_fp = os.path.join(ROOT, "config", "gmail_token.json")
if os.path.exists(gm_fp):
    td = json.load(open(gm_fp, encoding="utf-8-sig"))
    c = Credentials(token=td.get("token"), refresh_token=td.get("refresh_token"),
                    token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
                    client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"))
    if c.refresh_token:
        c.refresh(Request())
    hdrs = {"Authorization": "Bearer " + c.token}
    msgs = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/messages",
                        params={"q": "newer_than:2d -from:me", "maxResults": 15}, headers=hdrs, timeout=15).json().get("messages") or []
    print(f"  [GMAIL 48H INBOX] {len(msgs)} inbound message(s) found:")
    for m in msgs[:8]:
        det = requests.get(f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{m['id']}",
                           params={"format": "metadata", "metadataHeaders": ["From", "Subject"]}, headers=hdrs, timeout=15).json()
        hm = {h["name"].lower(): h["value"] for h in (det.get("payload") or {}).get("headers", [])}
        print(f"    - From: {hm.get('from','')[:45]} | Subj: {hm.get('subject','')[:50]}")

# Check Render live attribution / clicks if available
try:
    r = requests.get("https://sovereigncore-gateway.onrender.com/api/streams/status", timeout=20).json()
    print(f"  [RENDER LIVE] Streams={r.get('streams_count')} | Stripe={r.get('stripe_key_mode')}")
except Exception as ex:
    print("  [RENDER ERR]", ex)
print("=" * 68)
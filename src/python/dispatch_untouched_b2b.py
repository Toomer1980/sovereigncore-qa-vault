import base64
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
GM_TOK = os.path.join(ROOT, "config", "gmail_token.json")
BLOCKED_EMAILS = {
    "toomer1980@gmail.com",
    "ttoomer1027@gmail.com",
    "rajan@kometmedia.com",
    "office@focuspocusmedia.com",
}
CATALOG_49 = "https://sovereigncore-gateway.onrender.com/catalog?cat=core&src=b2b_w5"
CATALOG_499 = "https://sovereigncore-gateway.onrender.com/catalog?sku=animation_studio_4d_pack&src=b2b_w5"


def get_gmail_token():
    td = json.load(open(GM_TOK, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"),
        refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"),
        client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    if c.refresh_token:
        c.refresh(Request())
        td["token"] = c.token
        with open(GM_TOK, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return c.token


def already_sent_in_gmail(tok, email):
    try:
        r = requests.get(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages",
            params={"q": f"in:sent to:{email}", "maxResults": 1},
            headers={"Authorization": f"Bearer {tok}"},
            timeout=15,
        )
        if r.status_code == 200:
            return bool(r.json().get("messages"))
    except Exception:
        pass
    return False


def send_gmail_443(tok, to_addr, subject, body):
    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = to_addr
    msg["Subject"] = subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    r = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
        json={"raw": raw},
        timeout=20,
    )
    if r.status_code == 200:
        return r.json().get("id", "")
    print(f"    [GMAIL ERR] HTTP {r.status_code}: {r.text[:120]}")
    return ""


def main():
    limit = 15
    live = "--send" in sys.argv
    for i, a in enumerate(sys.argv):
        if a == "--limit" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            limit = int(sys.argv[i + 1])

    print("=" * 78)
    print(f" UNTOUCHED QUEUED_B2B DISPATCHER | Mode={'LIVE' if live else 'DRY-RUN'} | Limit={limit}")
    print("=" * 78)

    if not os.path.exists(CRM_DB) or not os.path.exists(GM_TOK):
        print("  [ABORT] Missing pronode_crm.db or config/gmail_token.json")
        return

    tok = get_gmail_token()
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        has_lc = "last_contacted_utc" in cols
        has_up = "updated_utc" in cols
        if has_lc:
            rows = con.execute(
                "SELECT id, company, email FROM prospects "
                "WHERE UPPER(stage)='QUEUED_B2B' AND (last_contacted_utc IS NULL OR TRIM(last_contacted_utc)='') "
                "ORDER BY id ASC"
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT id, company, email FROM prospects WHERE UPPER(stage)='QUEUED_B2B' ORDER BY id ASC"
            ).fetchall()

        sent_cnt = 0
        skipped_sent = 0
        for pid, company, email in rows:
            if sent_cnt >= limit:
                break
            em = str(email or "").strip().lower()
            co = str(company or "").strip() or em.split("@")[1].split(".")[0].title()
            if not em or "@" not in em or em in BLOCKED_EMAILS or em.startswith(("user@", "john.doe@", "jane.doe@", "test@", "email@", "name@", "noreply", "no-reply")) or em.endswith(("@domain.com", "@yourdomain.com", "@example.com")) or "+noreply" in em:
                continue

            if already_sent_in_gmail(tok, em):
                skipped_sent += 1
                now_iso = datetime.now(timezone.utc).isoformat()
                if has_lc and has_up:
                    con.execute("UPDATE prospects SET stage='CONTACTED', last_contacted_utc=?, updated_utc=? WHERE id=?", (now_iso, now_iso, pid))
                else:
                    con.execute("UPDATE prospects SET stage='CONTACTED' WHERE id=?", (pid,))
                con.commit()
                print(f"  [SKIP ALREADY SENT] {co:<24} | {em} (synced stage -> CONTACTED)")
                continue

            subj = f"4K volumetric 4D VFX loops for {co} (60s sample)"
            body = (
                f"Hi {co} team,\n\n"
                "We render native 3840x2160 4K volumetric 4D geometric VFX loops and 432Hz harmonic soundscapes "
                "built for agency explainers, reels, and title sequences.\n\n"
                "- Live 60s 4K Sample: https://youtu.be/GB62pokYJSs\n"
                f"- Instant $49 Starter Pack (immediate download): {CATALOG_49}\n"
                f"- Studio Commercial 4K VFX Pack ($499, full client rights): {CATALOG_499}\n"
                "- Bespoke 4K Cinema Master Suite ($2,500, custom brand colors + stems): https://sovereigncore-gateway.onrender.com/catalog?sku=bespoke_4k_cinema_suite&src=b2b_w7\n\n"
                "Reply with 2 brand hex colors and I will send a custom 15-second 4K test bumper for your team within 24 hours.\n\n"
                "Best,\n"
                "Thomas Toomer\n"
                "Oracle Systems LLC\n\n"
                "(Reply 'stop' anytime to opt out.)\n"
            )

            if live:
                mid = send_gmail_443(tok, em, subj, body)
                if mid:
                    sent_cnt += 1
                    now_iso = datetime.now(timezone.utc).isoformat()
                    if has_lc and has_up:
                        con.execute("UPDATE prospects SET stage='CONTACTED', last_contacted_utc=?, updated_utc=? WHERE id=?", (now_iso, now_iso, pid))
                    else:
                        con.execute("UPDATE prospects SET stage='CONTACTED' WHERE id=?", (pid,))
                    con.commit()
                    print(f"  [{sent_cnt:02d}/{limit:02d} SENT] {co:<24} | {em:<32} | id={mid}")
                    time.sleep(1.2)
            else:
                sent_cnt += 1
                print(f"  [{sent_cnt:02d}/{limit:02d} READY] {co:<24} | {em:<32} | {subj}")

        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

    print("-" * 78)
    print(f"  [DONE] Dispatched={sent_cnt} | AlreadySentSynced={skipped_sent} | CRM_Stages={stages}")
    print("=" * 78)


if __name__ == "__main__":
    main()

import os
import sys
import time
import json
import sqlite3
import smtplib
import imaplib
import email
import subprocess
import webbrowser
import urllib.request
import urllib.error
from datetime import datetime
from email.message import EmailMessage
from email.header import decode_header

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "job_pipeline.db")
OUTBOX_DIR = os.path.join(BASE_DIR, "outbox")
RESUME_PATH = os.path.join(BASE_DIR, "master_resume.txt")
ENV_PATH = os.path.join(BASE_DIR, ".env")

# ANSI Colors for SovereignCore HUD
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

SEED_JOBS = [
    ("Ketch", "Enterprise Account Executive", "SALES", "$300k-$400k OTE",
     "https://job-boards.greenhouse.io/ketch/jobs/4543206009", ""),
    ("SentiLink", "Account Executive, Healthcare", "HEALTHCARE_SALES", "$250k-$350k OTE",
     "https://jobs.ashbyhq.com/sentilink/bba220f3-e1ac-4815-acd9-24931ebf8622?employmentType=FullTime&locationId=d7b8e242-c342-4d09-90d9-9a9676f24fbe", ""),
    ("Hightouch", "Enterprise Account Executive - Midwest", "SALES", "$300k-$335k OTE",
     "https://jobs.ashbyhq.com/hightouch-inc/dee1b5b9-c5a5-4dd8-af69-286ac5420925", ""),
    ("Pallet", "Sales Engineer - Ocean Carriers Industry", "SALES_ENG", "$200k-$275k OTE",
     "https://job-boards.greenhouse.io/pallet/jobs/5308992007", ""),
    ("Runpod", "Senior ML Systems Engineer, Inference", "AI_ENG", "$150k-$220k base",
     "https://jobs.ashbyhq.com/runpod/6c67ef7b-ae53-42fd-a1ca-6c635f8f00ff", ""),
    ("Syllo", "QA Automation Engineer", "QA_AUTO", "$150k-$200k",
     "https://job-boards.greenhouse.io/syllo/jobs/4468128009", ""),
    ("StackAdapt", "Senior Quality Engineer", "QA_AUTO", "$120k-$165k",
     "https://job-boards.greenhouse.io/stackadapt/jobs/4405870009", ""),
    ("The Zebra", "Senior Quality Engineer", "QA_AUTO", "$130k-$145k",
     "https://jobs.ashbyhq.com/the%20zebra/7b089123-c96a-4de1-8cf6-dbbd6264966d", ""),
]

def load_env():
    cfg = {}
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip()
    return cfg

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            track TEXT,
            pay TEXT,
            url TEXT UNIQUE,
            recruiter_email TEXT DEFAULT '',
            status TEXT DEFAULT 'NEW',
            pitch_file TEXT DEFAULT '',
            updated_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS handled_emails (
            uid TEXT PRIMARY KEY,
            sender TEXT,
            subject TEXT,
            classification TEXT,
            handled_at TEXT
        )
    """)
    now = datetime.now().isoformat(timespec="seconds")
    for comp, role, track, pay, url, rec in SEED_JOBS:
        c.execute("""
            INSERT OR IGNORE INTO jobs (company, role, track, pay, url, recruiter_email, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'NEW', ?)
        """, (comp, role, track, pay, url, rec, now))
    conn.commit()
    conn.close()

def ollama_generate(prompt, cfg):
    url = cfg.get("OLLAMA_URL", "http://localhost:11434/api/generate")
    models = [cfg.get("OLLAMA_MODEL", "llama3:latest"), "llama3.2:3b", "dolphin3:latest"]
    for model in models:
        payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("response", "").strip()
        except Exception as e:
            print(f"{YELLOW}[Ollama fallback] {model} failed: {e}{RESET}")
    raise RuntimeError("Ollama unreachable. Run 'ollama serve' in another terminal first.")

def copy_to_clipboard(text):
    try:
        subprocess.run(["clip"], input=text, text=True, check=True)
        return True
    except Exception:
        return False

def cmd_tailor(cfg):
    with open(RESUME_PATH, "r", encoding="utf-8") as f:
        resume = f.read()
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, company, role, track, pay FROM jobs WHERE status='NEW'").fetchall()
    if not rows:
        print(f"{GREEN}[OK] All queued jobs are already tailored.{RESET}")
        return
    for jid, comp, role, track, pay in rows:
        print(f"{CYAN}[Ollama] Tailoring high-impact pitch for {comp} — {role}...{RESET}")
        prompt = f"""You are an elite executive career strategist. Write a sharp, confident, zero-fluff cover note and direct outreach email (under 170 words) for Thomas Toomer II applying to:
Company: {comp}
Role: {role}
Track: {track}
Compensation: {pay}

Rules:
- Lead with concrete proof from his resume (SovereignCore local LLM orchestration, 4GB VRAM optimization, Python/PowerShell self-healing watchdogs, Flask-SocketIO HUD, ccxt crypto arbitrage, live GitHub Toomer1980/monday_project, and NY EMT training when healthcare/high-pressure discipline fits).
- NEVER mention criminal history, certificates, or legal matters (those are post-offer only).
- Sound like a sharp builder and peer, never desperate or robotic.
- End with a direct call to action for a 15-minute intro call.

RESUME:
{resume}
"""
        pitch = ollama_generate(prompt, cfg)
        safe_name = f"{jid}_{comp.replace(' ', '_')}_{role[:20].replace(' ', '_').replace('/', '_')}.txt"
        out_path = os.path.join(OUTBOX_DIR, safe_name)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(pitch)
        conn.execute(
            "UPDATE jobs SET status='TAILORED', pitch_file=?, updated_at=? WHERE id=?",
            (out_path, datetime.now().isoformat(timespec="seconds"), jid)
        )
        conn.commit()
        print(f"{GREEN}[SAVED] {out_path}{RESET}")
    conn.close()

def cmd_apply():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, company, role, url, pitch_file FROM jobs WHERE status IN ('NEW', 'TAILORED')").fetchall()
    if not rows:
        print(f"{GREEN}[OK] No pending ATS applications in queue.{RESET}")
        return
    for jid, comp, role, url, pitch_file in rows:
        print(f"\n{CYAN}=== [{jid}] {comp} | {role} ==={RESET}")
        if pitch_file and os.path.exists(pitch_file):
            with open(pitch_file, "r", encoding="utf-8") as f:
                pitch = f.read()
            if copy_to_clipboard(pitch):
                print(f"{GREEN}[CLIPBOARD] Tailored pitch copied — hit Ctrl+V into the ATS cover-letter box.{RESET}")
        print(f"{YELLOW}[BROWSER] Launching: {url}{RESET}")
        webbrowser.open(url)
        ans = input("Press [Enter] when submitted (or type 's' to skip, 'q' to quit): ").strip().lower()
        if ans == "q":
            break
        if ans != "s":
            conn.execute("UPDATE jobs SET status='APPLIED', updated_at=? WHERE id=?",
                         (datetime.now().isoformat(timespec="seconds"), jid))
            conn.commit()
            print(f"{GREEN}[LOGGED] Marked APPLIED.{RESET}")
    conn.close()

def cmd_send(cfg):
    user = cfg.get("GMAIL_USER", "")
    pwd = cfg.get("GMAIL_APP_PASSWORD", "")
    if not pwd or "PUT_16_CHAR" in pwd:
        print(f"{RED}[ERROR] Set GMAIL_APP_PASSWORD in {ENV_PATH} first.{RESET}")
        return
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT id, company, role, recruiter_email, pitch_file FROM jobs WHERE recruiter_email != '' AND status IN ('TAILORED', 'APPLIED')"
    ).fetchall()
    if not rows:
        print(f"{YELLOW}[INFO] No recruiter emails assigned yet. Use: python job_engine.py add_email <job_id> <email>{RESET}")
        return
    with open(RESUME_PATH, "rb") as rf:
        resume_bytes = rf.read()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(user, pwd)
        for jid, comp, role, to_addr, pitch_file in rows:
            body = ""
            if pitch_file and os.path.exists(pitch_file):
                with open(pitch_file, "r", encoding="utf-8") as f:
                    body = f.read()
            msg = EmailMessage()
            msg["Subject"] = f"Application & Technical Brief — {role} ({comp}) | Thomas Toomer II"
            msg["From"] = user
            msg["To"] = to_addr
            msg.set_content(body)
            msg.add_attachment(resume_bytes, maintype="text", subtype="plain", filename="Thomas_Toomer_II_Resume.txt")
            smtp.send_message(msg)
            conn.execute("UPDATE jobs SET status='APPLIED', updated_at=? WHERE id=?",
                         (datetime.now().isoformat(timespec="seconds"), jid))
            conn.commit()
            print(f"{GREEN}[SENT] Direct email + resume dispatched to {to_addr} ({comp}){RESET}")
            time.sleep(8)  # Rate-limit to protect sender reputation
    conn.close()

def decode_str(s):
    if not s:
        return ""
    parts = decode_header(s)
    out = []
    for p, enc in parts:
        if isinstance(p, bytes):
            out.append(p.decode(enc or "utf-8", errors="ignore"))
        else:
            out.append(str(p))
    return "".join(out)

def cmd_watch(cfg):
    user = cfg.get("GMAIL_USER", "")
    pwd = cfg.get("GMAIL_APP_PASSWORD", "")
    if not pwd or "PUT_16_CHAR" in pwd:
        print(f"{RED}[ERROR] Set GMAIL_APP_PASSWORD in {ENV_PATH} before starting watch loop.{RESET}")
        return
    interval = int(cfg.get("POLL_INTERVAL_SECONDS", "300"))
    auto_send = cfg.get("AUTO_SEND_REPLIES", "false").lower() == "true"
    print(f"{CYAN}[SovereignCore JobEngine] Autonomous reply monitor ACTIVE (auto_send={auto_send}, poll={interval}s){RESET}")

    while True:
        try:
            conn = sqlite3.connect(DB_PATH)
            companies = [r[0].lower() for r in conn.execute("SELECT company FROM jobs").fetchall()]
            imap = imaplib.IMAP4_SSL("imap.gmail.com")
            imap.login(user, pwd)
            imap.select("INBOX")
            status, data = imap.uid("search", None, "UNSEEN")
            uids = data[0].split() if status == "OK" and data[0] else []

            for uid_b in uids:
                uid = uid_b.decode()
                if conn.execute("SELECT 1 FROM handled_emails WHERE uid=?", (uid,)).fetchone():
                    continue
                _, msg_data = imap.uid("fetch", uid_b, "(RFC822)")
                raw = msg_data[0][1]
                msg = email.message_from_bytes(raw)
                sender = decode_str(msg.get("From", ""))
                subject = decode_str(msg.get("Subject", ""))
                lower_blob = f"{sender} {subject}".lower()

                # Ignore obvious no-reply automated receipts unless offer/interview keywords match
                is_job_related = any(c in lower_blob for c in companies) or any(
                    kw in lower_blob for kw in ["interview", "recruiter", "talent", "offer", "application", "assessment"]
                )
                if not is_job_related:
                    continue

                body_text = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body_text = part.get_payload(decode=True).decode("utf-8", errors="ignore")
                            break
                else:
                    body_text = msg.get_payload(decode=True).decode("utf-8", errors="ignore")

                classify_prompt = f"""Classify this hiring email into ONE word: OFFER, INTERVIEW, ASSESSMENT, QUESTION, REJECTION, or RECEIPT.
Then on a new line after 'REPLY:', write a sharp, professional reply from Thomas Toomer II (Oxford, NY, Eastern Time) if it is INTERVIEW, ASSESSMENT, or QUESTION. If OFFER, write an enthusiastic thank-you requesting the written offer details. If REJECTION or RECEIPT, write NONE.
Never mention criminal history unless the email explicitly asks about a post-offer background check (in which case state that official NY Certificates of Relief from Disabilities and Good Conduct are ready to send).

From: {sender}
Subject: {subject}
Body:
{body_text[:2500]}
"""
                ai_out = ollama_generate(classify_prompt, cfg)
                classification = ai_out.splitlines()[0].strip().upper() if ai_out else "UNKNOWN"
                reply_body = ai_out.split("REPLY:", 1)[1].strip() if "REPLY:" in ai_out else "NONE"

                print(f"{YELLOW}[INBOX MATCH] {classification} | {sender} | {subject}{RESET}")
                conn.execute(
                    "INSERT INTO handled_emails (uid, sender, subject, classification, handled_at) VALUES (?, ?, ?, ?, ?)",
                    (uid, sender, subject, classification, datetime.now().isoformat(timespec="seconds"))
                )
                conn.commit()

                is_noreply = any(x in sender.lower() for x in ["noreply", "no-reply", "donotreply"])
                if reply_body and reply_body.upper() != "NONE" and not is_noreply:
                    reply_msg = EmailMessage()
                    reply_msg["Subject"] = f"Re: {subject}" if not subject.lower().startswith("re:") else subject
                    reply_msg["From"] = user
                    reply_msg["To"] = sender
                    reply_msg.set_content(reply_body)

                    if auto_send and "OFFER" not in classification:
                        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                            smtp.login(user, pwd)
                            smtp.send_message(reply_msg)
                        print(f"{GREEN}[AUTO-REPLIED] Sent to {sender}{RESET}")
                    else:
                        imap.append('"[Gmail]/Drafts"', '\\Draft', imaplib.Time2Internaldate(time.time()), reply_msg.as_bytes())
                        print(f"{GREEN}[DRAFT READY] Saved AI reply to Gmail Drafts for {sender}{RESET}")

                if "OFFER" in classification:
                    print(f"{GREEN}=================================================={RESET}")
                    print(f"{GREEN}  JOB OFFER DETECTED FROM: {sender}{RESET}")
                    print(f"{GREEN}  Halting autonomous hunt loop. Review Gmail NOW!{RESET}")
                    print(f"{GREEN}=================================================={RESET}")
                    imap.logout()
                    conn.close()
                    return

            imap.logout()
            conn.close()
        except Exception as e:
            print(f"{RED}[WATCH ERROR] {e}{RESET}")
        time.sleep(interval)

def cmd_status():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, status, company, role, pay, recruiter_email FROM jobs ORDER BY id").fetchall()
    print(f"\n{CYAN}ID | STATUS    | COMPANY       | ROLE                                   | PAY              | EMAIL{RESET}")
    print("-" * 115)
    for r in rows:
        print(f"{r[0]:<2} | {r[1]:<9} | {r[2]:<13} | {r[3][:38]:<38} | {r[4]:<16} | {r[5]}")
    conn.close()

def main():
    init_db()
    cfg = load_env()
    if len(sys.argv) < 2:
        cmd_status()
        print("\nCommands: status | tailor | apply | send | watch | add_email <id> <email> | add_job <company> <role> <track> <pay> <url>")
        return
    cmd = sys.argv[1].lower()
    if cmd == "status":
        cmd_status()
    elif cmd == "tailor":
        cmd_tailor(cfg)
    elif cmd == "apply":
        cmd_apply()
    elif cmd == "send":
        cmd_send(cfg)
    elif cmd == "watch":
        cmd_watch(cfg)
    elif cmd == "add_email" and len(sys.argv) == 4:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("UPDATE jobs SET recruiter_email=? WHERE id=?", (sys.argv[3], int(sys.argv[2])))
        conn.commit()
        conn.close()
        print(f"{GREEN}[UPDATED] Recruiter email saved for Job #{sys.argv[2]}.{RESET}")
    elif cmd == "add_job" and len(sys.argv) >= 7:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT OR IGNORE INTO jobs (company, role, track, pay, url, status, updated_at) VALUES (?, ?, ?, ?, ?, 'NEW', ?)",
            (sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], datetime.now().isoformat(timespec="seconds"))
        )
        conn.commit()
        conn.close()
        print(f"{GREEN}[ADDED] Queued {sys.argv[2]} — {sys.argv[3]}.{RESET}")
    else:
        print(f"{RED}Unknown command or missing arguments.{RESET}")

if __name__ == "__main__":
    main()

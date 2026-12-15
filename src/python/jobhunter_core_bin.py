import os, re, sys, json, time, email, sqlite3, smtplib, imaplib, logging, winsound, subprocess, webbrowser
import urllib.request
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.header import decode_header
from email.utils import parseaddr

# Fix Windows PowerShell 5.1 literal escape code bug (\033[96m -> real colors)
os.system("")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT_DIR, "data", "job_pipeline.db")
ENV_PATH = os.path.join(ROOT_DIR, ".env")
OUTBOX_DIR = os.path.join(ROOT_DIR, "outbox")
RESUME_TXT = os.path.join(ROOT_DIR, "resumes", "master_resume.txt")
RESUME_HTML = os.path.join(ROOT_DIR, "resumes", "master_resume.html")
RESUME_PDF = os.path.join(ROOT_DIR, "resumes", "Thomas_Toomer_II_Resume.pdf")
LOG_FILE = os.path.join(ROOT_DIR, "logs", "jobhunter_engine.log")

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8")],
)
log = logging.getLogger("JobHunter")

C_CYAN, C_GREEN, C_YELLOW, C_RED, C_BOLD, C_RESET = "\033[96m", "\033[92m", "\033[93m", "\033[91m", "\033[1m", "\033[0m"

SEED_JOBS = [
    ("Ketch", "Enterprise Account Executive", "SALES", "$300k-$400k OTE", "https://job-boards.greenhouse.io/ketch/jobs/4543206009"),
    ("SentiLink", "Account Executive, Healthcare", "HEALTHCARE_SALES", "$250k-$350k OTE", "https://jobs.ashbyhq.com/sentilink/bba220f3-e1ac-4815-acd9-24931ebf8622?employmentType=FullTime&locationId=d7b8e242-c342-4d09-90d9-9a9676f24fbe"),
    ("Hightouch", "Enterprise Account Executive - Midwest", "SALES", "$300k-$335k OTE", "https://jobs.ashbyhq.com/hightouch-inc/dee1b5b9-c5a5-4dd8-af69-286ac5420925"),
    ("Pallet", "Sales Engineer - Ocean Carriers Industry", "SALES_ENG", "$200k-$275k OTE", "https://job-boards.greenhouse.io/pallet/jobs/5308992007"),
    ("Runpod", "Senior ML Systems Engineer, Inference", "AI_ENG", "$150k-$220k base", "https://jobs.ashbyhq.com/runpod/6c67ef7b-ae53-42fd-a1ca-6c635f8f00ff"),
    ("Syllo", "QA Automation Engineer", "QA_AUTO", "$150k-$200k", "https://job-boards.greenhouse.io/syllo/jobs/4468128009"),
    ("StackAdapt", "Senior Quality Engineer", "QA_AUTO", "$120k-$165k", "https://job-boards.greenhouse.io/stackadapt/jobs/4405870009"),
    ("The Zebra", "Senior Quality Engineer", "QA_AUTO", "$130k-$145k", "https://jobs.ashbyhq.com/the%20zebra/7b089123-c96a-4de1-8cf6-dbbd6264966d"),
    ("DHS USCIS", "Homeland Defender (ISO)", "FEDERAL", "$50,925-$82,007", "https://www.usajobs.gov/job/886877500"),
    ("Dept of Veterans Affairs", "Medical Records Coder Auditor", "FEDERAL", "$61,722-$80,243", "https://www.usajobs.gov/job/896301800"),
    ("NRC", "Administrative Judge (Technical)", "FEDERAL", "$73.87-$100.43/hr", "https://www.usajobs.gov/job/890187900"),
]

TRACK_ANGLES = {
    "HEALTHCARE_SALES": "Bridge NY EMT clinical/HIPAA fluency with deep AI/API architecture so C-suite healthcare buyers and technical stakeholders trust you immediately.",
    "SALES": "Position as a rare technical founder who builds real AI/API infrastructure (SovereignCore) and closes complex enterprise deals without needing technical hand-holding.",
    "SALES_ENG": "Emphasize live architecture POCs, Flask-SocketIO/WebSocket HUDs, multi-exchange REST APIs (ccxt), and translating telemetry into executive ROI.",
    "AI_ENG": "Spotlight hardware-constrained local LLM inference optimization on 4GB VRAM / 7.82GB RAM via Ollama, decoupled Python microservices, and persistent SQLite state.",
    "QA_AUTO": "Highlight self-healing watchdogs, event listeners, audit logging, port auditing, GitHub cross-device CI sync, and zero-downtime PowerShell/Python automation.",
    "FEDERAL": "Emphasize SOP adherence, auditability, public-service commitment via NY EMT completion, and technical systems reliability.",
}

def load_env():
    cfg = {}
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                cfg[k.strip()] = v.strip()
    if "GMAIL_APP_PASSWORD" in cfg:
        cfg["GMAIL_APP_PASSWORD"] = re.sub(r"\s+", "", cfg["GMAIL_APP_PASSWORD"])
    return cfg

def save_env_key(key, val):
    lines = []
    found = False
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith(f"{key}="):
                    lines.append(f"{key}={val}\n")
                    found = True
                else:
                    lines.append(line)
    if not found:
        lines.append(f"{key}={val}\n")
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(lines)

def db_conn():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, company TEXT NOT NULL, role TEXT NOT NULL,
            track TEXT NOT NULL, pay TEXT DEFAULT '', url TEXT UNIQUE, recruiter_email TEXT DEFAULT '',
            status TEXT DEFAULT 'NEW', pitch_path TEXT DEFAULT '', resume_pdf_path TEXT DEFAULT '',
            followup_count INTEGER DEFAULT 0, last_contact_at TEXT DEFAULT '', updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS handled_emails (
            uid TEXT PRIMARY KEY, sender TEXT, subject TEXT, classification TEXT, action_taken TEXT, handled_at TEXT
        );
        CREATE TABLE IF NOT EXISTS audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, event_type TEXT, detail TEXT
        );
    """)
    now = datetime.now().isoformat(timespec="seconds")
    for comp, role, track, pay, url in SEED_JOBS:
        conn.execute("INSERT OR IGNORE INTO jobs (company, role, track, pay, url, status, resume_pdf_path, updated_at) VALUES (?, ?, ?, ?, ?, 'NEW', ?, ?)",
                     (comp, role, track, pay, url, RESUME_PDF, now))
    conn.commit()
    conn.close()

def log_audit(ev, detail):
    conn = db_conn()
    conn.execute("INSERT INTO audit_events (ts, event_type, detail) VALUES (?, ?, ?)",
                 (datetime.now().isoformat(timespec="seconds"), ev, detail[:400]))
    conn.commit()
    conn.close()

def sync_sovereign_state(cfg, last_event="HEARTBEAT", alert=None):
    sp = cfg.get("SOVEREIGN_STATE_JSON", "")
    if not sp or not os.path.isdir(os.path.dirname(sp)):
        return
    try:
        conn = db_conn()
        counts = dict(conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status").fetchall())
        conn.close()
        st = json.load(open(sp, "r", encoding="utf-8")) if os.path.exists(sp) else {}
        st["job_hunter"] = {"updated_at": datetime.now().isoformat(timespec="seconds"), "pipeline_counts": counts, "last_event": last_event, "critical_alert": alert}
        with open(sp + ".tmp", "w", encoding="utf-8") as f:
            json.dump(st, f, indent=2)
        os.replace(sp + ".tmp", sp)
    except Exception:
        pass

def discover_ollama_models(cfg):
    base = cfg.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    prio = [m.strip() for m in cfg.get("OLLAMA_MODEL_PRIORITY", "llama3.2:3b,llama3:latest").split(",") if m.strip()]
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=4) as r:
            inst = [m["name"] for m in json.loads(r.read().decode("utf-8")).get("models", [])]
        return [m for m in prio if m in inst] + [m for m in inst if m not in prio]
    except Exception:
        return []

def ollama_generate(prompt, cfg, temp=0.45):
    base = cfg.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    models = discover_ollama_models(cfg) or ["llama3.2:3b", "llama3:latest"]
    last_err = None
    for m in models:
        payload = json.dumps({"model": m, "prompt": prompt, "stream": False, "options": {"temperature": temp, "num_ctx": 4096}}).encode("utf-8")
        req = urllib.request.Request(f"{base}/api/generate", data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240) as resp:
                txt = json.loads(resp.read().decode("utf-8")).get("response", "").strip()
                if txt:
                    return txt, m
        except Exception as e:
            last_err = e
    raise RuntimeError(f"Ollama unreachable: {last_err}")

def find_edge():
    for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe")]:
        if os.path.exists(p):
            return p
    return None

def build_tailored_pdf(company, role, custom_summary, out_pdf):
    edge = find_edge()
    if not edge or not os.path.exists(RESUME_HTML):
        return RESUME_PDF
    html = open(RESUME_HTML, "r", encoding="utf-8").read()
    safe = custom_summary.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")
    mod = re.sub(r"<h2>Executive Profile</h2>\s*<p>.*?</p>", f"<h2>Executive Profile &mdash; {company} ({role})</h2><p>{safe}</p>", html, count=1, flags=re.DOTALL)
    tmp_html = out_pdf.replace(".pdf", ".html")
    open(tmp_html, "w", encoding="utf-8").write(mod)
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}", "file:///" + tmp_html.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
    return out_pdf if os.path.exists(out_pdf) and os.path.getsize(out_pdf) > 1024 else RESUME_PDF

def copy_clip(text):
    try:
        subprocess.run(["clip"], input=text, text=True, check=True)
        return True
    except Exception:
        return False

def slug(t):
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")[:35]

import socket, ssl

class SMTP_IPv4(smtplib.SMTP):
    def _get_socket(self, host, port, timeout):
        self._host = host
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        last = None
        for af, st, pr, _, sa in infos:
            try:
                sock = socket.socket(af, st, pr)
                sock.settimeout(timeout)
                sock.connect(sa)
                return sock
            except OSError as e:
                last = e
        raise last

class IMAP4_SSL_IPv4(imaplib.IMAP4_SSL):
    def _create_socket(self, timeout):
        infos = socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_STREAM)
        last = None
        for af, st, pr, _, sa in infos:
            try:
                sock = socket.socket(af, st, pr)
                sock.settimeout(timeout)
                sock.connect(sa)
                return self.ssl_context.wrap_socket(sock, server_hostname=self.host)
            except OSError as e:
                last = e
        raise last

class SMTP_SSL_IPv4(smtplib.SMTP_SSL):
    def _get_socket(self, host, port, timeout):
        self._host = host
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        last = None
        for af, st, pr, _, sa in infos:
            try:
                sock = socket.socket(af, st, pr)
                sock.settimeout(timeout)
                sock.connect(sa)
                return self.context.wrap_socket(sock, server_hostname=host)
            except OSError as e:
                last = e
        raise last

def open_smtp(u, p, timeout=25):
    ctx = ssl.create_default_context()
    try:
        s = SMTP_IPv4("smtp.gmail.com", 587, timeout=timeout)
        s.ehlo(); s.starttls(context=ctx); s.ehlo()
        s.login(u, p)
        return s, 587
    except Exception:
        s = SMTP_SSL_IPv4("smtp.gmail.com", 465, context=ctx, timeout=timeout)
        s.login(u, p)
        return s, 465

def open_imap(u, p, timeout=25):
    ctx = ssl.create_default_context()
    imap = IMAP4_SSL_IPv4("imap.gmail.com", 993, ssl_context=ctx, timeout=timeout)
    imap.login(u, p)
    return imap

def test_gmail(cfg):
    u, p = cfg.get("GMAIL_USER", ""), cfg.get("GMAIL_APP_PASSWORD", "")
    if not p or "REPLACE_WITH" in p:
        print(f"{C_RED}[FAIL] App Password not set yet.{C_RESET}")
        return False
    ok_smtp, ok_imap = False, False
    try:
        s, port = open_smtp(u, p, timeout=20)
        s.quit()
        print(f"{C_GREEN}[OK] Gmail SMTP (IPv4:{port}) verified for {u}{C_RESET}")
        ok_smtp = True
    except Exception as e:
        print(f"{C_RED}[FAIL] SMTP error: {e}{C_RESET}")
    try:
        imap = open_imap(u, p, timeout=20)
        imap.logout()
        print(f"{C_GREEN}[OK] Gmail IMAP (IPv4:993) verified for {u}{C_RESET}")
        ok_imap = True
    except Exception as e:
        print(f"{C_RED}[FAIL] IMAP error: {e}{C_RESET}")
    return ok_smtp and ok_imap

def cmd_tailor(cfg, force=False):
    resume = open(RESUME_TXT, "r", encoding="utf-8").read()
    conn = db_conn()
    rows = conn.execute("SELECT * FROM jobs" if force else "SELECT * FROM jobs WHERE status='NEW' OR pitch_path=''").fetchall()
    if not rows:
        print(f"{C_GREEN}[OK] All queued jobs already tailored.{C_RESET}")
        return
    for r in rows:
        print(f"{C_CYAN}[Ollama] Tailoring {r['company']} :: {r['role']}...{C_RESET}")
        prompt = f"""Write TWO sections for Thomas Toomer II applying to {r['company']} ({r['role']}, {r['pay']}).
Angle: {TRACK_ANGLES.get(r['track'], TRACK_ANGLES['SALES_ENG'])}
Rules: Use ONLY real facts from resume below. NEVER mention criminal history/certificates. Sharp executive tone.
FORMAT:
SUMMARY:
<3-sentence tailored Executive Profile>
PITCH:
<140-175 word cover note / direct email ending with a 15-min call CTA>
RESUME:
{resume}"""
        txt, model = ollama_generate(prompt, cfg)
        summary, pitch = "", txt
        if "SUMMARY:" in txt and "PITCH:" in txt:
            summary, pitch = txt.split("SUMMARY:", 1)[1].split("PITCH:", 1)
            summary, pitch = summary.strip(), pitch.strip()
        bn = f"{r['id']:02d}_{slug(r['company'])}_{slug(r['role'])}"
        pp = os.path.join(OUTBOX_DIR, f"{bn}_PITCH.txt")
        open(pp, "w", encoding="utf-8").write(pitch)
        pdf = build_tailored_pdf(r["company"], r["role"], summary, os.path.join(OUTBOX_DIR, f"{bn}_Resume.pdf")) if summary else RESUME_PDF
        st = r["status"] if r["status"] != "NEW" else "TAILORED"
        conn.execute("UPDATE jobs SET status=?, pitch_path=?, resume_pdf_path=?, updated_at=? WHERE id=?",
                     (st, pp, pdf, datetime.now().isoformat(timespec="seconds"), r["id"]))
        conn.commit()
        log_audit("TAILOR", f"#{r['id']} {r['company']} via {model}")
        print(f"{C_GREEN}[SAVED] {r['company']} ({model}) -> Pitch + PDF ready.{C_RESET}")
    conn.close()
    sync_sovereign_state(cfg, "TAILOR_DONE")

def cmd_apply(cfg):
    conn = db_conn()
    rows = conn.execute("SELECT * FROM jobs WHERE status IN ('NEW', 'TAILORED') ORDER BY id").fetchall()
    if not rows:
        print(f"{C_GREEN}[OK] No pending ATS applications.{C_RESET}")
        return
    for r in rows:
        print(f"\n{C_BOLD}{C_CYAN}[#{r['id']}] {r['company']} :: {r['role']} ({r['pay']}){C_RESET}")
        if r["pitch_path"] and os.path.exists(r["pitch_path"]):
            copy_clip(open(r["pitch_path"], encoding="utf-8").read())
            print(f"{C_GREEN}[CLIPBOARD] Pitch copied -> Ctrl+V into ATS cover note.{C_RESET}")
        pdf = r["resume_pdf_path"] if r["resume_pdf_path"] and os.path.exists(r["resume_pdf_path"]) else RESUME_PDF
        if os.path.exists(pdf):
            subprocess.Popen(["explorer", f"/select,{pdf}"])
        webbrowser.open(r["url"])
        ans = input("Enter=[APPLIED] | 'e'=[Add recruiter email] | 's'=[Skip] | 'q'=[Quit]: ").strip().lower()
        if ans == "q":
            break
        if ans == "e":
            em = input("Recruiter Email: ").strip()
            if em:
                conn.execute("UPDATE jobs SET recruiter_email=? WHERE id=?", (em, r["id"]))
        if ans != "s":
            now = datetime.now().isoformat(timespec="seconds")
            conn.execute("UPDATE jobs SET status='APPLIED', last_contact_at=?, updated_at=? WHERE id=?", (now, now, r["id"]))
            conn.commit()
            log_audit("APPLIED", f"{r['company']} - {r['role']}")
            print(f"{C_GREEN}[LOGGED] APPLIED.{C_RESET}")
    conn.close()
    sync_sovereign_state(cfg, "ATS_DONE")

def smtp_send(cfg, to_addr, subj, body, att=None):
    u, p = cfg.get("GMAIL_USER", ""), cfg.get("GMAIL_APP_PASSWORD", "")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = f"Thomas Toomer II <{u}>", to_addr, subj
    msg.set_content(body)
    if att and os.path.exists(att):
        sub = "pdf" if att.lower().endswith(".pdf") else "plain"
        msg.add_attachment(open(att, "rb").read(), maintype="application" if sub == "pdf" else "text", subtype=sub, filename=os.path.basename(att))
    s, _ = open_smtp(u, p, timeout=30)
    try:
        s.send_message(msg)
    finally:
        s.quit()

def cmd_dispatch(cfg):
    if not test_gmail(cfg):
        return
    delay = int(cfg.get("SMTP_DELAY_SECONDS", "12"))
    f1, f2, max_fu = int(cfg.get("FOLLOWUP_DAYS_FIRST", "4")), int(cfg.get("FOLLOWUP_DAYS_SECOND", "9")), int(cfg.get("MAX_FOLLOWUPS", "2"))
    conn = db_conn()
    now = datetime.now()
    for r in conn.execute("SELECT * FROM jobs WHERE recruiter_email != '' AND status IN ('NEW', 'TAILORED')").fetchall():
        if not r["pitch_path"] or not os.path.exists(r["pitch_path"]):
            continue
        pdf = r["resume_pdf_path"] if r["resume_pdf_path"] and os.path.exists(r["resume_pdf_path"]) else RESUME_PDF
        smtp_send(cfg, r["recruiter_email"], f"{r['role']} ({r['company']}) - Thomas Toomer II", open(r["pitch_path"], encoding="utf-8").read(), pdf)
        ts = now.isoformat(timespec="seconds")
        conn.execute("UPDATE jobs SET status='APPLIED', last_contact_at=?, updated_at=? WHERE id=?", (ts, ts, r["id"]))
        conn.commit()
        print(f"{C_GREEN}[SENT] {r['company']} -> {r['recruiter_email']}{C_RESET}")
        time.sleep(delay)
    for r in conn.execute("SELECT * FROM jobs WHERE recruiter_email != '' AND status='APPLIED' AND followup_count < ?", (max_fu,)).fetchall():
        if not r["last_contact_at"] or now - datetime.fromisoformat(r["last_contact_at"]) < timedelta(days=f1 if r["followup_count"] == 0 else f2):
            continue
        fu = r["followup_count"] + 1
        body, _ = ollama_generate(f"Write a sharp 65-word follow-up #{fu} from Thomas Toomer II to {r['company']} for {r['role']}. Reference github.com/Toomer1980/monday_project. No legal mentions.", cfg)
        smtp_send(cfg, r["recruiter_email"], f"Re: {r['role']} ({r['company']}) - Follow-up", body)
        ts = datetime.now().isoformat(timespec="seconds")
        conn.execute("UPDATE jobs SET followup_count=?, last_contact_at=?, updated_at=? WHERE id=?", (fu, ts, ts, r["id"]))
        conn.commit()
        print(f"{C_CYAN}[FOLLOW-UP #{fu}] {r['company']} -> {r['recruiter_email']}{C_RESET}")
        time.sleep(delay)
    conn.close()

def decode_mime(v):
    return "".join(p.decode(e or "utf-8", errors="ignore") if isinstance(p, bytes) else str(p) for p, e in decode_header(v or ""))

def cmd_watch(cfg):
    if not test_gmail(cfg):
        sys.exit(2)
    u, p = cfg["GMAIL_USER"], cfg["GMAIL_APP_PASSWORD"]
    interval = int(cfg.get("POLL_INTERVAL_SECONDS", "180"))
    auto_send = cfg.get("AUTO_SEND_REPLIES", "false").lower() == "true"
    print(f"{C_CYAN}[WATCHDOG LIVE] Polling Gmail every {interval}s | AUTO_SEND={auto_send}{C_RESET}")
    kws = ["interview", "recruiter", "talent", "offer", "application", "assessment", "hiring", "background check", "greenhouse", "ashby", "usajobs"]
    while True:
        imap = None
        try:
            conn = db_conn()
            comps = [r["company"].lower() for r in conn.execute("SELECT company FROM jobs").fetchall()]
            imap = open_imap(u, p, timeout=30)
            imap.select("INBOX")
            st, data = imap.uid("search", None, "UNSEEN")
            for uid_b in (data[0].split() if st == "OK" and data and data[0] else []):
                uid = uid_b.decode()
                if conn.execute("SELECT 1 FROM handled_emails WHERE uid=?", (uid,)).fetchone():
                    continue
                _, md = imap.uid("fetch", uid_b, "(RFC822)")
                if not md or not isinstance(md[0], tuple):
                    continue
                msg = email.message_from_bytes(md[0][1])
                raw_from = decode_mime(msg.get("From", ""))
                _, sender = parseaddr(raw_from)
                subj = decode_mime(msg.get("Subject", ""))
                hay = f"{raw_from} {subj}".lower()
                if not (any(c in hay for c in comps) or any(k in hay for k in kws)):
                    continue
                body = ""
                for part in (msg.walk() if msg.is_multipart() else [msg]):
                    if part.get_content_type() == "text/plain":
                        pl = part.get_payload(decode=True)
                        if pl:
                            body = pl.decode("utf-8", errors="ignore")
                            break
                ai, mdl = ollama_generate(f"""Line 1 MUST be ONE word: OFFER, INTERVIEW, ASSESSMENT, BACKGROUND_CHECK, QUESTION, REJECTION, or RECEIPT.
Line 2 MUST be: REPLY:
Line 3+: Concise professional reply from Thomas Toomer II (Oxford NY, Eastern Time), or NONE if REJECTION/RECEIPT.
Never mention criminal history unless classification is BACKGROUND_CHECK (then cite NY Certificates of Relief from Disabilities & Good Conduct under NY Correction Law 753(2)).
FROM: {raw_from}\nSUBJECT: {subj}\nBODY:\n{body[:2500]}""", cfg, temp=0.3)
                cls = re.sub(r"[^A-Z_]", "", ai.splitlines()[0].upper()) if ai else "UNKNOWN"
                rep = ai.split("REPLY:", 1)[1].strip() if "REPLY:" in ai else "NONE"
                noreply = any(x in sender.lower() for x in ["noreply", "no-reply", "donotreply", "mailer-daemon"])
                act = "LOGGED"
                if rep and rep.upper() != "NONE" and not noreply and sender:
                    r_subj = subj if subj.lower().startswith("re:") else f"Re: {subj}"
                    rmsg = EmailMessage()
                    rmsg["From"], rmsg["To"], rmsg["Subject"] = f"Thomas Toomer II <{u}>", sender, r_subj
                    rmsg.set_content(rep)
                    if auto_send and cls not in ("OFFER", "BACKGROUND_CHECK"):
                        smtp_send(cfg, sender, r_subj, rep)
                        act = f"AUTO_SENT ({mdl})"
                    else:
                        imap.append('"[Gmail]/Drafts"', "\\Draft", imaplib.Time2Internaldate(time.time()), rmsg.as_bytes())
                        act = f"DRAFTED ({mdl})"
                conn.execute("INSERT INTO handled_emails VALUES (?, ?, ?, ?, ?, ?)", (uid, raw_from, subj, cls, act, datetime.now().isoformat(timespec="seconds")))
                conn.commit()
                print(f"{C_YELLOW}[{cls}] {raw_from} | {subj} -> {act}{C_RESET}")
                if cls in ("OFFER", "BACKGROUND_CHECK"):
                    for f, d in [(880, 180), (1175, 180), (1568, 350)]:
                        winsound.Beep(f, d)
                    sync_sovereign_state(cfg, cls, f"{cls} from {raw_from}: {subj}")
                    if cls == "OFFER":
                        print(f"{C_GREEN}=== JOB OFFER DETECTED FROM {raw_from} — STOPPING WATCH LOOP ==={C_RESET}")
                        imap.logout(); conn.close(); sys.exit(0)
            imap.logout(); conn.close()
        except Exception as e:
            log.error("Watch error: %s", e)
            print(f"{C_RED}[RECOVERING] {e}{C_RESET}")
        time.sleep(interval)

def cmd_hud():
    while True:
        cfg = load_env()
        os.system("cls")
        conn = db_conn()
        rows = conn.execute("SELECT * FROM jobs ORDER BY id").fetchall()
        counts = dict(conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status").fetchall())
        conn.close()
        models = discover_ollama_models(cfg)
        pw_ok = bool(cfg.get("GMAIL_APP_PASSWORD")) and "REPLACE_WITH" not in cfg.get("GMAIL_APP_PASSWORD", "")
        print(f"{C_CYAN}{C_BOLD}==========================================================================================================={C_RESET}")
        print(f"{C_CYAN}{C_BOLD}  SOVEREIGNCORE :: JOBHUNTER HUD | ORACLE SYSTEMS | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{C_RESET}")
        print(f"{C_CYAN}{C_BOLD}==========================================================================================================={C_RESET}")
        print(f"  Ollama: {C_GREEN if models else C_RED}{models[0] if models else 'OFFLINE'}{C_RESET} | Gmail Key: {C_GREEN + 'SET' if pw_ok else C_RED + 'MISSING (Hit 0)'}{C_RESET} | Auto-Send: {C_YELLOW}{cfg.get('AUTO_SEND_REPLIES','false').upper()}{C_RESET} | {counts}")
        print("-" * 107)
        print(f"{C_BOLD}ID | STATUS    | TRACK            | COMPANY                  | ROLE                           | PAY{C_RESET}")
        print("-" * 107)
        for r in rows:
            sc = C_GREEN if r["status"] in ("APPLIED", "INTERVIEW", "OFFER") else (C_YELLOW if r["status"] == "TAILORED" else C_RESET)
            print(f"{r['id']:<2} | {sc}{r['status']:<9}{C_RESET} | {r['track']:<16} | {r['company'][:24]:<24} | {r['role'][:30]:<30} | {r['pay']}")
        print("-" * 107)
        print(f"  {C_CYAN}[0]{C_RESET} Set & Test Gmail App Password          {C_CYAN}[5]{C_RESET} Add Recruiter Email to Job ID")
        print(f"  {C_CYAN}[1]{C_RESET} Tailor All New Jobs (Ollama + PDF)     {C_CYAN}[6]{C_RESET} Queue New Job Listing")
        print(f"  {C_CYAN}[2]{C_RESET} Launch ATS Rapid Co-Pilot              {C_CYAN}[7]{C_RESET} Toggle Auto-Send Replies ({cfg.get('AUTO_SEND_REPLIES','false')})")
        print(f"  {C_CYAN}[3]{C_RESET} Dispatch Direct Emails & Follow-Ups    {C_CYAN}[8]{C_RESET} Re-Tailor ALL Jobs")
        print(f"  {C_CYAN}[4]{C_RESET} Start 24/7 Watchdog Inbox Monitor      {C_CYAN}[Q]{C_RESET} Exit HUD")
        ch = input("\nDirective > ").strip().lower()
        if ch == "0":
            pw = re.sub(r"\s+", "", input("Paste 16-char Google App Password (spaces auto-stripped): ").strip())
            if pw:
                save_env_key("GMAIL_APP_PASSWORD", pw)
                test_gmail(load_env())
            input("\nPress Enter...")
        elif ch == "1":
            cmd_tailor(cfg, False); input("\nPress Enter...")
        elif ch == "2":
            cmd_apply(cfg); input("\nPress Enter...")
        elif ch == "3":
            cmd_dispatch(cfg); input("\nPress Enter...")
        elif ch == "4":
            cmd_watch(cfg)
        elif ch == "5":
            j, e = input("Job ID: ").strip(), input("Recruiter Email: ").strip()
            if j.isdigit() and e:
                c = db_conn(); c.execute("UPDATE jobs SET recruiter_email=? WHERE id=?", (e, int(j))); c.commit(); c.close()
                print(f"{C_GREEN}[SAVED]{C_RESET}")
            input("\nPress Enter...")
        elif ch == "6":
            co, ro, tr, pa, ur = input("Company: "), input("Role: "), (input("Track (SALES/SALES_ENG/AI_ENG/QA_AUTO/FEDERAL): ").upper() or "SALES_ENG"), input("Pay: "), input("URL: ")
            if co and ro and ur:
                c = db_conn(); c.execute("INSERT OR IGNORE INTO jobs (company, role, track, pay, url, status, resume_pdf_path, updated_at) VALUES (?,?,?,?,?,'NEW',?,?)", (co, ro, tr, pa, ur, RESUME_PDF, datetime.now().isoformat(timespec="seconds"))); c.commit(); c.close()
            input("\nPress Enter...")
        elif ch == "7":
            nv = "false" if cfg.get("AUTO_SEND_REPLIES", "false").lower() == "true" else "true"
            save_env_key("AUTO_SEND_REPLIES", nv)
            print(f"{C_YELLOW}AUTO_SEND_REPLIES set to {nv}.{C_RESET}"); input("\nPress Enter...")
        elif ch == "8":
            cmd_tailor(cfg, True); input("\nPress Enter...")
        elif ch == "q":
            break

if __name__ == "__main__":
    init_db()
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else "hud"
    cfg = load_env()
    if arg == "tailor": cmd_tailor(cfg)
    elif arg == "apply": cmd_apply(cfg)
    elif arg == "dispatch": cmd_dispatch(cfg)
    elif arg == "watch": cmd_watch(cfg)
    else: cmd_hud()
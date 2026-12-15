import os, re, sys, ssl, email, socket, imaplib
from email.header import decode_header

OUT_FILE = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\logs\toomer1980_full_history.txt"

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

def dec(val):
    if not val:
        return ""
    return "".join(p.decode(e or "utf-8", errors="ignore") if isinstance(p, bytes) else str(p) for p, e in decode_header(val))

if len(sys.argv) < 2:
    print("Usage: python mine_toomer1980.py <16_char_app_password_for_toomer1980>")
    sys.exit(1)

user = "toomer1980@gmail.com"
pwd  = re.sub(r"\s+", "", "".join(sys.argv[1:]))

ctx  = ssl.create_default_context()
imap = IMAP4_SSL_IPv4("imap.gmail.com", 993, ssl_context=ctx, timeout=30)
imap.login(user, pwd)
print(f"[OK] Connected to {user}")

# Select All Mail so every custom label (College, School, Steel Arc, etc.) is searched
st, _ = imap.select('"[Gmail]/All Mail"', readonly=True)
if st != "OK":
    imap.select("INBOX", readonly=True)

queries = [
    ("MILITARY",  'X-GM-RAW "Coast Guard OR USCG OR DD214 OR DD-214 OR veteran OR military"'),
    ("COLLEGE",   'X-GM-RAW "Morrisville OR Binghamton OR SUNY OR FAFSA OR transcript OR diploma OR degree OR registrar OR label:College OR label:School"'),
    ("WORK_HIST", 'X-GM-RAW "resume OR W-2 OR W2 OR paystub OR ADP OR Workday OR offer letter OR onboarding OR label:Steel-Arc"'),
    ("CERTS",     'X-GM-RAW "EMT OR NREMT OR Good Conduct OR Relief from Disabilities OR certificate"'),
]

seen_uids = set()
lines = [f"=== FULL GMAIL HISTORY TIMELINE: {user} ===\n"]

for tag, q in queries:
    st, data = imap.uid("search", None, q)
    uids = data[0].split() if st == "OK" and data and data[0] else []
    print(f"[{tag}] {len(uids)} matching emails found")
    lines.append(f"\n==================== {tag} ({len(uids)} hits) ====================")
    # Pull headers + short body preview for up to 120 matches per category (newest + oldest)
    sample = uids[:60] + uids[-60:] if len(uids) > 120 else uids
    for uid_b in sample:
        uid = uid_b.decode()
        if uid in seen_uids:
            continue
        seen_uids.add(uid)
        _, md = imap.uid("fetch", uid_b, "(BODY.PEEK[HEADER.FIELDS (DATE FROM SUBJECT)] BODY.PEEK[TEXT]<0.700>)")
        if not md:
            continue
        hdr_bytes = md[0][1] if isinstance(md[0], tuple) else b""
        txt_bytes = md[1][1] if len(md) > 1 and isinstance(md[1], tuple) else b""
        msg = email.message_from_bytes(hdr_bytes)
        d = dec(msg.get("Date", ""))
        f = dec(msg.get("From", ""))
        s = dec(msg.get("Subject", ""))
        snippet = re.sub(r"<[^>]+>", " ", txt_bytes.decode("utf-8", errors="ignore"))
        snippet = re.sub(r"\s+", " ", snippet).strip()[:240]
        lines.append(f"{d} | FROM: {f} | SUBJ: {s}")
        if snippet:
            lines.append(f"   >> {snippet}")

imap.logout()
os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
with open(OUT_FILE, "w", encoding="utf-8") as out:
    out.write("\n".join(lines))
print(f"\n[DONE] Saved full timeline to: {OUT_FILE}")
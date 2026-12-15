import os, re, ssl, socket, smtplib, imaplib

env_path = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\.env"
cfg = {}
for line in open(env_path, encoding="utf-8"):
    s = line.strip()
    if s and not s.startswith("#") and "=" in s:
        k, v = s.split("=", 1)
        cfg[k.strip()] = v.strip()

u = cfg.get("GMAIL_USER", "")
p = re.sub(r"\s+", "", cfg.get("GMAIL_APP_PASSWORD", ""))
masked = (p[:2] + "*" * max(0, len(p) - 4) + p[-2:]) if len(p) >= 4 else "(empty)"
print(f"[ENV] GMAIL_USER = {u}")
print(f"[ENV] APP_PASS   = {masked} (length={len(p)}, expected=16)")

class SMTP_IPv4(smtplib.SMTP):
    def _get_socket(self, host, port, timeout):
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

print("\n--- Testing SMTP Port 587 (Forced IPv4) ---")
try:
    s = SMTP_IPv4(timeout=15)
    code, banner = s.connect("smtp.gmail.com", 587)
    print(f"[STEP 1 CONNECT OK] {code} {banner.decode(errors='ignore')[:80]}")
    s.ehlo()
    print("[STEP 2 EHLO OK]")
    s.starttls(context=ssl.create_default_context())
    s.ehlo()
    print("[STEP 3 STARTTLS OK]")
    s.login(u, p)
    print("[STEP 4 SMTP LOGIN OK]")
    s.quit()
except Exception as e:
    print(f"[SMTP FAIL] {type(e).__name__}: {e}")

print("\n--- Testing IMAP Port 993 ---")
try:
    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ssl.create_default_context(), timeout=15)
    print("[STEP 1 IMAP TLS OK]")
    imap.login(u, p)
    print("[STEP 2 IMAP LOGIN OK]")
    imap.logout()
except Exception as e:
    print(f"[IMAP FAIL] {type(e).__name__}: {e}")
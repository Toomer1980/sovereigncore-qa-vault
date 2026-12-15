import os, re, sys, ssl, glob, socket, smtplib, imaplib

ENV_PATH = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\.env"
CORE_PATH = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\bin\jobhunter_core.py"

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

def load_env():
    cfg = {}
    for line in open(ENV_PATH, encoding="utf-8"):
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            cfg[k.strip()] = v.strip()
    cfg["GMAIL_APP_PASSWORD"] = re.sub(r"\s+", "", cfg.get("GMAIL_APP_PASSWORD", ""))
    return cfg

def set_creds(email_addr, app_pass):
    clean_pass = re.sub(r"\s+", "", app_pass)
    text = open(ENV_PATH, encoding="utf-8").read()
    text = re.sub(r"(?m)^GMAIL_USER=.*$", f"GMAIL_USER={email_addr.strip()}", text)
    text = re.sub(r"(?m)^GMAIL_APP_PASSWORD=.*$", f"GMAIL_APP_PASSWORD={clean_pass}", text)
    open(ENV_PATH, "w", encoding="utf-8").write(text)
    print(f"[UPDATED .env] GMAIL_USER={email_addr.strip()} | PASS_LEN={len(clean_pass)}")

def scan_existing_emails():
    print("--- Emails found in other local .env files ---")
    found = set()
    roots = [
        r"C:\Users\toome\Desktop\SovereignCore",
        r"C:\Users\toome\LocalAI_Core",
        r"C:\Users\toome\OneDrive",
    ]
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dp, dn, fn in os.walk(root):
            if dp.count(os.sep) - root.count(os.sep) > 3:
                dn[:] = []
                continue
            for f in fn:
                if f.endswith(".env"):
                    fp = os.path.join(dp, f)
                    try:
                        for line in open(fp, encoding="utf-8", errors="ignore"):
                            if "@" in line and any(k in line.upper() for k in ["GMAIL", "EMAIL", "MAIL", "USER"]):
                                m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", line)
                                if m:
                                    found.add((m.group(0), fp))
                    except Exception:
                        pass
    if not found:
        print("  (none found)")
    for addr, fp in sorted(found):
        print(f"  {addr}  <-- {fp}")

def run_tests():
    cfg = load_env()
    u, p = cfg.get("GMAIL_USER", ""), cfg.get("GMAIL_APP_PASSWORD", "")
    print(f"\n[TESTING] User={u} | PassLen={len(p)}")
    ctx = ssl.create_default_context()

    # Test 1: IPv4 Port 465 SSL
    ok465 = False
    print("\n--- [1] SMTP IPv4 Port 465 (SSL) ---")
    try:
        s = SMTP_SSL_IPv4("smtp.gmail.com", 465, context=ctx, timeout=15)
        print("[CONNECT+TLS 465 OK]")
        s.login(u, p)
        print("[LOGIN 465 OK]")
        s.quit()
        ok465 = True
    except Exception as e:
        print(f"[465 FAIL] {type(e).__name__}: {e}")

    # Test 2: IPv4 Port 587 STARTTLS
    ok587 = False
    print("\n--- [2] SMTP IPv4 Port 587 (STARTTLS) ---")
    try:
        s = SMTP_IPv4("smtp.gmail.com", 587, timeout=15)
        print("[CONNECT 587 OK]")
        s.ehlo()
        print("[EHLO 1 OK]")
        s.starttls(context=ctx)
        print("[STARTTLS OK]")
        s.ehlo()
        print("[EHLO 2 OK]")
        s.login(u, p)
        print("[LOGIN 587 OK]")
        s.quit()
        ok587 = True
    except Exception as e:
        print(f"[587 FAIL] {type(e).__name__}: {e}")

    # Test 3: IPv4 Port 993 IMAP
    ok993 = False
    print("\n--- [3] IMAP IPv4 Port 993 (SSL) ---")
    try:
        imap = IMAP4_SSL_IPv4("imap.gmail.com", 993, ssl_context=ctx, timeout=15)
        print("[CONNECT+TLS 993 OK]")
        imap.login(u, p)
        print("[LOGIN 993 OK]")
        imap.logout()
        ok993 = True
    except Exception as e:
        print(f"[993 FAIL] {type(e).__name__}: {e}")

    if ok465 or ok587:
        # Patch jobhunter_core.py to try 465 IPv4 then 587 IPv4 automatically
        code = open(CORE_PATH, "r", encoding="utf-8").read()
        if "class SMTP_SSL_IPv4" not in code:
            insert = '''class SMTP_SSL_IPv4(smtplib.SMTP_SSL):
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

'''
            code = code.replace("def open_smtp(", insert + "def open_smtp(", 1)
        new_open = '''def open_smtp(u, p, timeout=25):
    ctx = ssl.create_default_context()
    try:
        s = SMTP_SSL_IPv4("smtp.gmail.com", 465, context=ctx, timeout=timeout)
        s.login(u, p)
        return s, 465
    except Exception:
        s = SMTP_IPv4("smtp.gmail.com", 587, timeout=timeout)
        s.ehlo()
        s.starttls(context=ctx)
        s.ehlo()
        s.login(u, p)
        return s, 587'''
        code = re.sub(r"def open_smtp\(u, p, timeout=25\):.*?(?=\ndef open_imap)", new_open + "\n", code, count=1, flags=re.DOTALL)
        open(CORE_PATH, "w", encoding="utf-8").write(code)
        print("\n[SUCCESS] jobhunter_core.py auto-patched with working IPv4 SMTP transport!")
        if ok993:
            print("[ALL GREEN] Run: python C:\\Users\\toome\\Desktop\\SovereignCore\\JobHunter\\bin\\jobhunter_core.py hud")

if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1].lower() == "set":
        set_creds(sys.argv[2], "".join(sys.argv[3:]))
    else:
        scan_existing_emails()
    run_tests()
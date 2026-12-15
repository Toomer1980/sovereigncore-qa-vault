import re, sys

core = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\bin\jobhunter_core.py"
code = open(core, "r", encoding="utf-8").read()

ipv4_block = '''import socket, ssl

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

def open_smtp(u, p, timeout=25):
    ctx = ssl.create_default_context()
    s = SMTP_IPv4("smtp.gmail.com", 587, timeout=timeout)
    s.ehlo()
    s.starttls(context=ctx)
    s.ehlo()
    s.login(u, p)
    return s, 587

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
    return ok_smtp and ok_imap'''

code, n1 = re.subn(
    r"(?:import socket, ssl\s*)?(?:class SMTP_IPv4.*?)?def open_smtp\(.*?(?=\ndef cmd_tailor)",
    ipv4_block + "\n",
    code,
    count=1,
    flags=re.DOTALL,
)
code = code.replace(
    'imap = imaplib.IMAP4_SSL("imap.gmail.com", timeout=30)\n            imap.login(u, p)',
    'imap = open_imap(u, p, timeout=30)',
)

if n1 != 1:
    print(f"[ERROR] Patch pattern mismatch (n1={n1}).")
    sys.exit(1)

with open(core, "w", encoding="utf-8") as f:
    f.write(code)
print("[PATCHED OK] Forced IPv4 SMTP (587 STARTTLS) & IMAP (993) locked into jobhunter_core.py.")
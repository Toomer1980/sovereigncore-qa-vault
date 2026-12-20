import datetime
import py_compile
import shutil
from pathlib import Path

engine = Path(r"C:\Users\toome\Desktop\SovereignCore\Talent_Launch_2026\talent_prod_engine.py")
text = engine.read_text(encoding="utf-8")

if "def send_smtp_ipv4(" not in text:
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(engine, engine.with_name(f"{engine.name}.{stamp}.bak"))

    text = text.replace("import smtplib\n", "import smtplib\nimport socket\n", 1)

    helper = '''
def send_smtp_ipv4(host: str, port: int, username: str, password: str, msg: email.message.EmailMessage) -> str:
    orig_getaddrinfo = socket.getaddrinfo
    def ipv4_only(h, p, family=0, type=0, proto=0, flags=0):
        return orig_getaddrinfo(h, p, socket.AF_INET, type, proto, flags)
    socket.getaddrinfo = ipv4_only
    try:
        try:
            with smtplib.SMTP(host, int(port), timeout=30) as srv:
                srv.ehlo()
                srv.starttls()
                srv.ehlo()
                srv.login(username, password)
                srv.send_message(msg)
            return f"{host}:{port} (STARTTLS/IPv4)"
        except Exception:
            with smtplib.SMTP_SSL(host, 465, timeout=30) as srv:
                srv.login(username, password)
                srv.send_message(msg)
            return f"{host}:465 (SSL/IPv4 fallback)"
    finally:
        socket.getaddrinfo = orig_getaddrinfo
'''
    text = text.replace("def append_tracker(", helper + "\ndef append_tracker(", 1)

    old_block = '''                    try:
                        with smtplib.SMTP(smtp_cfg["host"], int(smtp_cfg["port"]), timeout=30) as srv:
                            srv.ehlo()
                            srv.starttls()
                            srv.login(smtp_cfg["username"], app_pw)
                            srv.send_message(msg)
                        status = "SENT_LIVE"
                        notes = f"Sent individualized packet ({msg_hash}) via {smtp_cfg['host']}"'''

    new_block = '''                    try:
                        via = send_smtp_ipv4(smtp_cfg["host"], int(smtp_cfg["port"]), smtp_cfg["username"], app_pw, msg)
                        status = "SENT_LIVE"
                        notes = f"Sent individualized packet ({msg_hash}) via {via}"'''

    if old_block in text:
        text = text.replace(old_block, new_block, 1)

    engine.write_text(text, encoding="utf-8")
    py_compile.compile(str(engine), doraise=True)
    print("[PATCHED] talent_prod_engine.py upgraded with IPv4 + 587/465 failover.")
else:
    print("[OK] IPv4 + 587/465 failover already installed.")
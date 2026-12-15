import os, re, sys, ssl

core = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\bin\jobhunter_core.py"
code = open(core, "r", encoding="utf-8").read()

new_test = '''def open_smtp(u, p, timeout=25):
    import ssl
    ctx = ssl.create_default_context()
    errs = []
    # 1. Primary: Port 587 STARTTLS (bypasses Frontier DSL / firewall Port 465 resets)
    try:
        s = smtplib.SMTP("smtp.gmail.com", 587, timeout=timeout)
        s.ehlo()
        s.starttls(context=ctx)
        s.ehlo()
        s.login(u, p)
        return s, 587
    except Exception as e:
        errs.append(f"587/STARTTLS: {e}")
    # 2. Fallback: Port 465 SSL
    try:
        s = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx, timeout=timeout)
        s.login(u, p)
        return s, 465
    except Exception as e:
        errs.append(f"465/SSL: {e}")
    raise RuntimeError(" | ".join(errs))

def test_gmail(cfg):
    import ssl
    u, p = cfg.get("GMAIL_USER", ""), cfg.get("GMAIL_APP_PASSWORD", "")
    if not p or "REPLACE_WITH" in p:
        print(f"{C_RED}[FAIL] App Password not set yet.{C_RESET}")
        return False
    ok_smtp, ok_imap = False, False
    try:
        s, port = open_smtp(u, p, timeout=20)
        s.quit()
        print(f"{C_GREEN}[OK] Gmail SMTP verified on port {port} for {u}{C_RESET}")
        ok_smtp = True
    except Exception as e:
        print(f"{C_RED}[FAIL] SMTP error: {e}{C_RESET}")
    try:
        ctx = ssl.create_default_context()
        imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ctx, timeout=20)
        imap.login(u, p)
        imap.logout()
        print(f"{C_GREEN}[OK] Gmail IMAP verified on port 993 for {u}{C_RESET}")
        ok_imap = True
    except Exception as e:
        print(f"{C_RED}[FAIL] IMAP error: {e}{C_RESET}")
    return ok_smtp and ok_imap'''

new_send = '''def smtp_send(cfg, to_addr, subj, body, att=None):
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
        s.quit()'''

# Idempotent replacement (handles both unpatched and previously patched files)
code, n1 = re.subn(r"(?:def open_smtp\(.*?)?def test_gmail\(cfg\):.*?(?=\ndef cmd_tailor)", new_test + "\n", code, count=1, flags=re.DOTALL)
code, n2 = re.subn(r"def smtp_send\(cfg, to_addr, subj, body, att=None\):.*?(?=\ndef cmd_dispatch)", new_send + "\n", code, count=1, flags=re.DOTALL)

if n1 != 1 or n2 != 1:
    print(f"[ERROR] Patch match failed (n1={n1}, n2={n2}). File untouched.")
    sys.exit(1)

with open(core, "w", encoding="utf-8") as f:
    f.write(code)
print("[PATCHED OK] SMTP upgraded to Port 587 STARTTLS + 465 fallback + split IMAP test.")
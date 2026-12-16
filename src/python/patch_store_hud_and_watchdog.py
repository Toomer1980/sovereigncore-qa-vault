import glob, os, re, shutil, subprocess, sys, requests

P = r"C:\Users\toome\Desktop\SovereignCore"
src_d, dst_d = os.path.join(P, "assets", "tarot_deck"), os.path.join(P, "static", "tarot_deck")
os.makedirs(dst_d, exist_ok=True)
n = 0
for f in glob.glob(os.path.join(src_d, "*.png")):
    shutil.copy2(f, os.path.join(dst_d, os.path.basename(f)))
    n += 1
print(f"[1/4 CARDS] Mirrored {n} ray-traced PNGs -> static\\tarot_deck")

html_p = os.path.join(P, "static", "oracle_webgl_store.html")
if os.path.exists(html_p):
    h = open(html_p, "r", encoding="utf-8").read()
    reps = [
        ('"/assets/tarot_deck/', '"/static/tarot_deck/'),
        ("'/assets/tarot_deck/", "'/static/tarot_deck/"),
        ('cd.img + "?v="', 'cd.img.replace("/assets/tarot_deck/","/static/tarot_deck/") + "?v="'),
        ("cd.img + '?v='", "cd.img.replace('/assets/tarot_deck/','/static/tarot_deck/') + '?v='"),
        ("tessGroup.position.set(0, -0.1, -2.4)", "tessGroup.position.set(0, -0.85, -2.8)"),
        ("mobiusMesh.position.set(0, -0.15, -2.5)", "mobiusMesh.position.set(0, -0.85, -2.9)"),
        ("mesh.position.set(sl.x, -0.18,", "mesh.position.set(sl.x, -0.52,"),
        ("baseY:-0.18", "baseY:-0.52"),
        ("camera.position.set(0, 0.25, 9.2)", "camera.position.set(0, 0.05, 9.6)"),
        ("camera.lookAt(0, -0.12, 0.35)", "camera.lookAt(0, -0.42, 0.35)"),
        ("cy = H * 0.50 + my * 18", "cy = H * 0.62 + my * 14"),
        ("(Math.min(W, H) * 0.34)", "(Math.min(W, H) * 0.24)"),
        ("(Math.min(W, H) * 0.42)", "(Math.min(W, H) * 0.31)"),
        ("inset:140px 20px 115px 20px;", "inset:210px 20px 108px 20px;"),
        ("(ringPulse * 0.30 + rays * 0.28)", "(ringPulse * 0.10 + rays * 0.12)"),
    ]
    for a, b in reps:
        h = h.replace(a, b)
    open(html_p, "w", encoding="utf-8", newline="").write(h)
    print("[2/4 STORE] Patched oracle_webgl_store.html (ray-traced faces + lowered 4D Tesseract)")

wp = os.path.join(P, "watch_cloudflare_tunnel.ps1")
if os.path.exists(wp):
    w = open(wp, "r", encoding="utf-8", errors="ignore").read()
    old = "    Add-Content -Path $LogFile -Value $ln"
    if old in w and "try { Add-Content" not in w:
        open(wp, "w", encoding="utf-8", newline="").write(
            w.replace(old, "    try { Add-Content -Path $LogFile -Value $ln -ErrorAction SilentlyContinue } catch {}", 1)
        )
        print("[3/4 WATCHDOG] Fixed concurrent log lock warning.")

hud_ep = "/api/exec-telemetry"
hp = os.path.join(P, "termux_hud.py")
if os.path.exists(hp):
    m = re.search(r"(/api/[A-Za-z0-9_\-/]+)", open(hp, "r", encoding="utf-8").read())
    if m:
        hud_ep = m.group(1)

def ping(path):
    try:
        return requests.get("http://127.0.0.1:8000" + path, timeout=5).status_code
    except Exception:
        return 0

if ping(hud_ep) != 200:
    for mod in ("phase38_telemetry_router.py", "treasury_and_4k_burst.py"):
        mp = os.path.join(P, "Modules", mod)
        if os.path.exists(mp):
            subprocess.run([sys.executable, mp], cwd=P, check=False)

print(f"[4/4 LIVE] /store={ping('/static/tarot_deck/the_sun.png')} | {hud_ep}={ping(hud_ep)}")

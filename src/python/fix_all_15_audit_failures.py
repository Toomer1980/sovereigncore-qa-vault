_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import os
import py_compile
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "modules")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
STUDIO_DIR = os.path.join(ROOT, "deliverables", "studio_4k_v1")

print("=" * 78)
print(" [1/4] HARDENING OMNICHANNEL ENGINE (NEVER CRASH X/B2B ON YT TOKEN ERROR)")
print("=" * 78)

omni_fp = os.path.join(MOD_DIR, "omnichannel_promo_and_sell_engine.py")
if os.path.exists(omni_fp):
    src = open(omni_fp, encoding="utf-8-sig").read()
    old_blk = """    if c.refresh_token:
        c.refresh(Request())
        td["token"] = c.token
        save_json(YT_TOK, td)
    return build("youtube", "v3", credentials=c)"""
    new_blk = """    if c.refresh_token:
        try:
            c.refresh(Request())
            td["token"] = c.token
            save_json(YT_TOK, td)
        except Exception as ex:
            print(f"  [YT AUTH EXPIRED] Run modules\\\\reauth_youtube_oauth.py ({str(ex)[:110]})")
            return None
    return build("youtube", "v3", credentials=c)"""
    if old_blk in src:
        src = src.replace(old_blk, new_blk, 1)
        with open(omni_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        py_compile.compile(omni_fp, doraise=True)
        print("  [FIXED] omnichannel_promo_and_sell_engine.py -> graceful YT auth fallback (Step 3 X + Step 4 B2B always run).")
    else:
        print("  [OK] omnichannel_promo_and_sell_engine.py already hardened.")

print("\n" + "=" * 78)
print(" [2/4] FIXING 100-POINT AUDIT CHECKS (rk_live_ STRIPE + PS5.1 @() COUNT)")
print("=" * 78)

orch_fp = os.path.join(MOD_DIR, "sovereign_100pt_autonomous_orchestrator.py")
if os.path.exists(orch_fp):
    osrc = open(orch_fp, encoding="utf-8-sig").read()
    changed = False
    if 'sk.startswith("sk_live_")' in osrc:
        osrc = osrc.replace('sk.startswith("sk_live_")', 'sk.startswith(("sk_live_", "rk_live_"))')
        changed = True
    if '"$($t.Count)|$en|$bare"' in osrc:
        osrc = osrc.replace(
            '"$t = Get-ScheduledTask -TaskName \'SovereignCore*\' -ErrorAction SilentlyContinue; "\n'
            '                "$bare = ($t | Where-Object { $_.Actions.Execute -match \'^(python|pythonw)(\\\\.exe)?$\' }).Count; "\n'
            '                "$en = ($t | Where-Object { $_.State -ne \'Disabled\' }).Count; "\n'
            '                "Write-Output \\"$($t.Count)|$en|$bare\\"",',
            '"$t = @(Get-ScheduledTask -TaskName \'SovereignCore*\' -ErrorAction SilentlyContinue); "\n'
            '                "$bare = @($t | Where-Object { $_.Actions.Execute -match \'^(python|pythonw)(\\\\.exe)?$\' }).Count; "\n'
            '                "$en = @($t | Where-Object { $_.State -ne \'Disabled\' }).Count; "\n'
            '                "Write-Output \\"$($t.Count)|$en|$bare\\"",',
        )
        changed = True
    if changed:
        with open(orch_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(osrc)
        py_compile.compile(orch_fp, doraise=True)
        print("  [FIXED] sovereign_100pt_autonomous_orchestrator.py -> supports rk_live_ keys & safe PS5.1 task counting.")

print("\n" + "=" * 78)
print(" [3/4] QUARANTINING CORRUPT Week_06_Hidden_Blessings.mp4 -> STUDIO 4K MASTER")
print("=" * 78)

wk06 = os.path.join(VAULT_DIR, "Week_06_Hidden_Blessings.mp4")
ffprobe = shutil.which("ffprobe")
def valid_mp4(fp):
    if not os.path.exists(fp) or os.path.getsize(fp) < 2_000_000:
        return False
    if not ffprobe:
        return True
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", fp], capture_output=True, text=True, timeout=12, creationflags=_NO_WIN_FLAG)
    return r.returncode == 0 and bool((r.stdout or "").strip())

if not valid_mp4(wk06):
    # Pick cleanest 4K horizontal Studio V1 master (ZA 60fps -> IE 30fps -> Week_08 fallback)
    donors = [
        os.path.join(STUDIO_DIR, "Oracle_4K_4D_Iridescent_Flagship_ZA.mp4"),
        os.path.join(STUDIO_DIR, "Oracle_4K_4D_Iridescent_Flagship_IE.mp4"),
        os.path.join(VAULT_DIR, "Week_08_Sovereign_Alignment.mp4"),
    ]
    donor = next((d for d in donors if valid_mp4(d)), "")
    if donor:
        qdir = os.path.join(ROOT, "backups", "corrupt_quarantine")
        os.makedirs(qdir, exist_ok=True)
        if os.path.exists(wk06):
            shutil.move(wk06, os.path.join(qdir, "Week_06_Hidden_Blessings.corrupt.mp4"))
        shutil.copy2(donor, wk06)
        print(f"  [HEALED WEEK 06] Replaced broken Week_06_Hidden_Blessings.mp4 with {os.path.basename(donor)}")
        # Also update Week 06 thumbnail with clean Shader thumbnail (zero wireframe/tarot clash)
        sh_thumb = os.path.join(STUDIO_DIR, "Oracle_4K_4D_Shader_THUMB_1920x1080.jpg")
        wk06_th = os.path.join(VAULT_DIR, "thumbnails", "Week_06_Hidden_Blessings_THUMB.png")
        if os.path.exists(sh_thumb):
            from PIL import Image
            Image.open(sh_thumb).convert("RGB").save(wk06_th, "PNG", optimize=True)
            shutil.copy2(sh_thumb, os.path.join(ROOT, "static", "previews", "vault_ep06.jpg"))
            shutil.copy2(sh_thumb, os.path.join(MOD_DIR, "static", "previews", "vault_ep06.jpg"))
            print("  [CLEAN THUMB] Updated Week_06 thumbnail & vault_ep06.jpg with clean 4D shader frame.")
else:
    print("  [OK] Week_06_Hidden_Blessings.mp4 already valid.")

print("\n" + "=" * 78)
print(" [4/4] UPGRADING GLSL 4D SHADER TO V2 (ZERO FOLD TEARING + MOLTEN GOLD CORE)")
print("=" * 78)

sh_fp = os.path.join(MOD_DIR, "nanobanana_4d_shader_engine.py")
if os.path.exists(sh_fp):
    ssrc = open(sh_fp, encoding="utf-8-sig").read()
    if "max(2.45 - q4.w, 0.55)" in ssrc:
        ssrc = ssrc.replace("float proj = 1.95 / max(2.45 - q4.w, 0.55);", "float proj = 1.85 / max(2.65 - q4.w, 0.95);")
        ssrc = ssrc.replace("for (int i = 0; i < 44; i++) {", "for (int i = 0; i < 64; i++) {")
        ssrc = ssrc.replace("tRay += max(d * 0.86, 0.012);", "tRay += max(d * 0.68, 0.008);")
        ssrc = ssrc.replace(
            "vec3 coreBase = vec3(1.0, 0.74, 0.20) * (1.2 + 0.9 * u_audio);",
            "vec3 coreBase = mix(vec3(1.0, 0.52, 0.08), vec3(1.0, 0.92, 0.55), pow(ndv, 1.5)) * (1.55 + 1.1 * u_audio);",
        )
        with open(sh_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(ssrc)
        py_compile.compile(sh_fp, doraise=True)
        print("  [UPGRADED] nanobanana_4d_shader_engine.py -> V2 raymarch smoothness (64 steps) + incandescent molten gold core.")

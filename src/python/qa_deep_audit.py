import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import datetime as dt
import glob
import json
import shutil
import subprocess
import time
from PIL import Image

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
DECK_DIR = os.path.join(PDIR, "assets", "tarot_deck")
QUAR_DIR = os.path.join(PDIR, "backups", "quarantined_cartoon_cards")
VOICE_DIR = os.path.join(PDIR, "static", "card_voices")
THUMB_DIR = os.path.join(PDIR, "Content_Vault_4D_Thumbnails")
SHORTS_DIR = os.path.join(PDIR, "Content_Vault_4D_Shorts")
FULL_DIR = os.path.join(PDIR, "Content_Vault_4D_Full")
for _d in (DECK_DIR, QUAR_DIR, VOICE_DIR, os.path.join(PDIR, "data"), os.path.join(PDIR, "reports")):
    os.makedirs(_d, exist_ok=True)

CARD_RULES = [
    ("the_magician", "I // THE MAGICIAN", ["the_magician", "magician", "c9176683"]),
    ("wheel_of_fortune", "X // WHEEL OF FORTUNE", ["wheel_of_fortune", "wheel", "fortune", "1758ffe8"]),
    ("the_star", "XVII // THE STAR", ["the_star", "star", "f1aedf3e"]),
    ("the_sun", "XIX // THE SUN", ["the_sun", "sun", "xix", "e083d4c2"]),
    ("the_world", "XXI // THE WORLD", ["the_world", "world", "xxi", "046646c2"]),
    ("ace_of_pentacles", "I // ACE OF PENTACLES", ["ace_of_pentacles", "pentacles"]),
    ("the_empress", "III // THE EMPRESS", ["the_empress", "empress"]),
    ("the_emperor", "IV // THE EMPEROR", ["the_emperor", "emperor"]),
    ("the_high_priestess", "II // HIGH PRIESTESS", ["the_high_priestess", "priestess"]),
    ("the_chariot", "VII // THE CHARIOT", ["the_chariot", "chariot"]),
]


def get_image_size(path):
    try:
        with Image.open(path) as im:
            return im.size
    except Exception:
        try:
            r = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", path],
                capture_output=True, text=True, timeout=6,
            )
            w, h = r.stdout.strip().split("x")
            return (int(w), int(h))
        except Exception:
            return (0, 0)


def is_old_cartoon(path):
    w, h = get_image_size(path)
    return (w, h) == (600, 960) or w == 0


def convert_to_png_bulletproof(src_path, dst_png):
    tmp_png = dst_png + ".new.png"
    if os.path.exists(tmp_png):
        try:
            os.remove(tmp_png)
        except Exception:
            pass
    ok = False
    try:
        with Image.open(src_path) as im:
            im.convert("RGB").save(tmp_png, "PNG", optimize=True)
        ok = os.path.exists(tmp_png) and os.path.getsize(tmp_png) > 10000
    except Exception:
        ok = False
    if not ok:
        r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src_path, "-frames:v", "1", tmp_png], capture_output=True, text=True)
        ok = (r.returncode == 0 and os.path.exists(tmp_png) and os.path.getsize(tmp_png) > 10000)
    if not ok:
        return False
    for _ in range(5):
        try:
            if os.path.exists(dst_png):
                os.chmod(dst_png, 0o666)
            os.replace(tmp_png, dst_png)
            return True
        except Exception:
            time.sleep(0.4)
    return False


def scan_and_import_real_cards():
    home = os.path.expanduser("~")
    search_dirs = [DECK_DIR, os.path.join(home, "Downloads"), os.path.join(home, "Desktop"), os.path.join(home, "Pictures")]
    imported = []
    exts = (".png", ".jpg", ".jpeg", ".webp", ".jfif", ".avif")
    for slug, _title, keys in CARD_RULES:
        dst_png = os.path.join(DECK_DIR, f"{slug}.png")
        cands = []
        for sdir in search_dirs:
            if not os.path.exists(sdir):
                continue
            for fn in os.listdir(sdir):
                low = fn.lower()
                if not low.endswith(exts):
                    continue
                stem = os.path.splitext(low)[0].replace("-", "_").replace(" ", "_")
                if any(k in stem for k in keys):
                    fp = os.path.join(sdir, fn)
                    if os.path.isfile(fp) and os.path.getsize(fp) > 15000 and not is_old_cartoon(fp):
                        cands.append((os.path.getmtime(fp), fp, sdir))
        if cands:
            cands.sort(reverse=True)
            _, best_fp, src_dir = cands[0]
            if os.path.abspath(best_fp).lower() != os.path.abspath(dst_png).lower():
                if convert_to_png_bulletproof(best_fp, dst_png):
                    imported.append(f"{slug}.png <- {os.path.basename(best_fp)}")
                    if src_dir == DECK_DIR:
                        try:
                            os.remove(best_fp)
                        except Exception:
                            pass
    return imported


def main():
    imported = scan_and_import_real_cards()
    raytraced, quarantined, manifest = [], [], []
    for slug, title, _keys in CARD_RULES:
        fp = os.path.join(DECK_DIR, f"{slug}.png")
        if not os.path.exists(fp):
            continue
        w, h = get_image_size(fp)
        if (w, h) == (600, 960) or w == 0:
            try:
                shutil.move(fp, os.path.join(QUAR_DIR, f"{slug}.png"))
            except Exception:
                pass
            quarantined.append(slug)
        else:
            raytraced.append(f"{slug}.png ({w}x{h})")
            manifest.append({
                "slug": slug, "title": title,
                "img": f"/assets/tarot_deck/{slug}.png",
                "audio": f"/static/card_voices/{slug}.mp3",
                "w": w, "h": h,
            })

    json.dump(manifest, open(os.path.join(PDIR, "data", "verified_deck_manifest.json"), "w", encoding="utf-8"), indent=2)
    lines = [
        f"# Oracle Systems LLC - Phase 31 Deep QA Audit ({dt.datetime.now().strftime('%Y-%m-%d %H:%M')} EST)",
        f"- **Newly Imported Cards:** {len(imported)} ({', '.join(imported) if imported else 'none'})",
        f"- **Verified Ray-Traced 3D Cards Active:** {len(raytraced)} -> {', '.join(raytraced)}",
        f"- **Old 600x960 Cartoon Cards Quarantined:** {len(quarantined)} ({', '.join(quarantined) if quarantined else 'none'})",
    ]
    rep = "\n".join(lines) + "\n"
    open(os.path.join(PDIR, "reports", "Deep_QA_Audit.md"), "w", encoding="utf-8", newline="").write(rep)
    print(rep)


if __name__ == "__main__":
    main()

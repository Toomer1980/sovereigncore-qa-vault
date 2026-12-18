_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import glob
import os
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THUMB_DIR = os.path.join(ROOT, "Content_Vault_52Weeks", "thumbnails")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
PREV_DIR = os.path.join(ROOT, "static", "previews")
OUT_SHEET = os.path.join(ROOT, "reports", "vault_thumbnail_audit_sheet.jpg")
WK11_60S = os.path.join(ROOT, "reports", "week11_frame_60s.jpg")

os.makedirs(os.path.dirname(OUT_SHEET), exist_ok=True)
sheet = Image.new("RGB", (2880, 1740), (10, 14, 24))
draw = ImageDraw.Draw(sheet)

try:
    fnt = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26)
except Exception:
    fnt = ImageFont.load_default()

for i, ep in enumerate(range(6, 15)):
    r, c = divmod(i, 3)
    x0, y0 = c * 960, r * 580
    pats = sorted(glob.glob(os.path.join(THUMB_DIR, f"Week_{ep:02d}_*_THUMB.png")))
    fp = pats[0] if pats else os.path.join(PREV_DIR, f"vault_ep{ep:02d}.jpg")
    label = f"WEEK {ep:02d} // {os.path.basename(fp) if os.path.exists(fp) else 'MISSING'}"
    draw.text((x0 + 16, y0 + 8), label[:58], font=fnt, fill=(56, 189, 248))
    if os.path.exists(fp):
        tile = Image.open(fp).convert("RGB").resize((940, 528), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x0 + 10, y0 + 42))
    else:
        draw.rectangle((x0 + 10, y0 + 42, x0 + 950, y0 + 570), fill=(30, 35, 50), outline=(248, 113, 113), width=3)
        draw.text((x0 + 380, y0 + 290), "MISSING", font=fnt, fill=(248, 113, 113))

sheet.save(OUT_SHEET, "JPEG", quality=92)
print(f"[SAVED CONTACT SHEET] {OUT_SHEET}")

# Check Week 11 at 60 seconds to see if the entire file is the old purple tarot layout
ffmpeg = shutil.which("ffmpeg")
wk11_pats = [p for p in glob.glob(os.path.join(VAULT_DIR, "Week_11_*.mp4")) if ".tmp." not in p and ".4k60." not in p]
if ffmpeg and wk11_pats:
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", "60", "-i", sorted(wk11_pats)[0], "-vframes", "1", "-q:v", "2", WK11_60S],
        capture_output=True,
    )
    if os.path.exists(WK11_60S):
        print(f"[SAVED WK11 @ 60s]   {WK11_60S}")

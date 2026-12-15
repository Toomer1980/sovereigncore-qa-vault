import os, shutil
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = r"C:\SovereignCore_Backup"
copied = 0

def copy_file(src, rel):
    global copied
    if not os.path.isfile(src):
        return
    dst = os.path.join(DEST, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst) or os.path.getsize(src) != os.path.getsize(dst):
        shutil.copy2(src, dst)
        copied += 1

for rel in (".env", "reports/unattended_batch_manifest.json", "reports/youtube_self_audit.json"):
    copy_file(os.path.join(ROOT, rel), rel)

for sub, exts in (("data", (".db", ".json")), ("config", (".json",)), ("Content_Vault_52Weeks/thumbnails", (".png",))):
    sdir = os.path.join(ROOT, sub)
    if not os.path.isdir(sdir):
        continue
    for dp, _, fns in os.walk(sdir):
        for fn in fns:
            if fn.lower().endswith(exts):
                full = os.path.join(dp, fn)
                copy_file(full, os.path.relpath(full, ROOT))

open(os.path.join(DEST, "last_backup_utc.txt"), "w", encoding="utf-8").write(datetime.now(timezone.utc).isoformat() + "\n")
print(f"[BACKUP SYNC OK] Destination={DEST} | UpdatedFiles={copied}")
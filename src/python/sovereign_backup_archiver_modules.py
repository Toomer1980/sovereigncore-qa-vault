import os
import time
import zipfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAK_DIR = os.path.join(ROOT, "backups", "state_snapshots")
RETENTION_DAYS = 14

INCLUDE_FILES = [
    "data/pronode_crm.db",
    "data/monday_entity_memory.db",
    "data/quant_paper_ledger.json",
    "data/codex_drops_published.json",
    "data/tarot_shorts_state.json",
    "data/weekly_vault_autopublish_state.json",
    "data/fulfilled_stripe_orders.json",
    "data/ai_triaged_replies.json",
    "config/master_catalog_public.json",
    "config/hud_summary_public.json",
]


def main():
    os.makedirs(BAK_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    zip_fp = os.path.join(BAK_DIR, f"sovereign_state_{ts}.zip")
    packed = []
    with zipfile.ZipFile(zip_fp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in INCLUDE_FILES:
            fp = os.path.join(ROOT, rel)
            if os.path.exists(fp):
                zf.write(fp, arcname=rel)
                packed.append(rel)

    cutoff = time.time() - (RETENTION_DAYS * 86400)
    pruned = 0
    for fn in os.listdir(BAK_DIR):
        fp = os.path.join(BAK_DIR, fn)
        if fn.endswith(".zip") and os.path.isfile(fp) and os.path.getmtime(fp) < cutoff:
            os.remove(fp)
            pruned += 1

    kb = round(os.path.getsize(zip_fp) / 1024.0, 1)
    print(f"[BACKUP OK] {os.path.basename(zip_fp)} ({kb} KB, {len(packed)} state files) | Pruned >{RETENTION_DAYS}d: {pruned}")


if __name__ == "__main__":
    main()
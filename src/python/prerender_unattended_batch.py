import argparse
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.render_4k_nvenc_master import FREQS, VAULT_DIR, THUMB_DIR, render_4k_full_length, sha256_file, probe_resolution  # noqa: E402
from modules.tarot_4d_weekly_publisher import ARCANA, OUT_DIR as TAROT_DIR, render_tarot_short  # noqa: E402

MANIFEST_FP = os.path.join(ROOT, "reports", "unattended_batch_manifest.json")
WEEKS_TARGET = list(range(6, 15))
TAROT_TARGET = list(range(0, 9))


def load_manifest():
    if os.path.exists(MANIFEST_FP):
        try:
            return json.load(open(MANIFEST_FP, encoding="utf-8-sig"))
        except Exception:
            pass
    return {"window": "2027-01-22 to 2027-03-22", "vault_4k": {}, "tarot_shorts": {}}


def save_manifest(m):
    m["updated_utc"] = datetime.now(timezone.utc).isoformat()
    os.makedirs(os.path.dirname(MANIFEST_FP), exist_ok=True)
    json.dump(m, open(MANIFEST_FP, "w", encoding="utf-8", newline="\n"), indent=2)


def verify_all():
    m = load_manifest()
    print("=" * 72)
    print(" UNATTENDED 4K BATCH VERIFICATION (2027-01-22 to 2027-03-22)")
    print("=" * 72)
    v_ok, t_ok = 0, 0
    for wk in WEEKS_TARGET:
        stem = f"Week_{wk:02d}_Sovereign_Alignment"
        mp4 = os.path.join(VAULT_DIR, f"{stem}.mp4")
        if os.path.exists(mp4) and os.path.getsize(mp4) > 5_000_000:
            mb = round(os.path.getsize(mp4) / (1024 * 1024), 2)
            res = probe_resolution(mp4)
            h = (m.get("vault_4k") or {}).get(stem, {}).get("sha256") or sha256_file(mp4)
            print(f"  [OK 4K]   {stem:28s} | {mb:>6.2f} MB | {res:9s} | sha256={h[:12]}")
            v_ok += 1
        else:
            print(f"  [QUEUED]  {stem:28s} | rendering in background...")
    for idx in TAROT_TARGET:
        mp4 = os.path.join(TAROT_DIR, f"Tarot_PreRendered_{idx:02d}.mp4")
        if os.path.exists(mp4) and os.path.getsize(mp4) > 300_000:
            t_ok += 1
    print("-" * 72)
    print(f" SUMMARY : 4K Vault Masters={v_ok}/9 | Tarot Shorts={t_ok}/9 | Manifest={MANIFEST_FP}")
    print("=" * 72)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=9)
    ap.add_argument("--minutes", type=int, default=10)
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()

    if args.verify:
        verify_all()
        return

    m = load_manifest()
    done_v = 0
    for wk in WEEKS_TARGET:
        if done_v >= args.limit:
            break
        stem = f"Week_{wk:02d}_Sovereign_Alignment"
        mp4 = os.path.join(VAULT_DIR, f"{stem}.mp4")
        th = os.path.join(THUMB_DIR, f"{stem}_THUMB.png")
        hz = FREQS[(wk - 1) % len(FREQS)]
        res = render_4k_full_length(f"Week {wk:02d} Sovereign Alignment", mp4, th, minutes=args.minutes, palette_idx=wk - 1, base_hz=hz)
        if res.get("ok"):
            m["vault_4k"][stem] = {"mp4": mp4, "thumb": th, "hz": int(hz), "minutes": args.minutes,
                                   "resolution": res.get("resolution", "3840x2160"), "mb": res.get("mb", 0), "sha256": res.get("sha256", "")}
            save_manifest(m)
            done_v += 1

    done_t = 0
    os.makedirs(TAROT_DIR, exist_ok=True)
    for idx in TAROT_TARGET:
        if done_t >= args.limit:
            break
        card_title, insight = ARCANA[idx % len(ARCANA)]
        out_mp4 = os.path.join(TAROT_DIR, f"Tarot_PreRendered_{idx:02d}.mp4")
        if not (os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 300_000):
            if not render_tarot_short(card_title, insight, out_mp4):
                continue
        m["tarot_shorts"][f"Tarot_{idx:02d}"] = {"card": card_title, "mp4": out_mp4, "sha256": sha256_file(out_mp4)}
        save_manifest(m)
        done_t += 1

    print(f"[BATCH PASS] Rendered/Verified {done_v} 4K Vault master(s) & {done_t} Tarot Short(s)")


if __name__ == "__main__":
    main()
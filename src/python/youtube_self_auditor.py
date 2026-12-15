import argparse
import json
import os
import sys
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.render_4k_nvenc_master import render_hd_thumbnail  # noqa: E402

PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
TOKEN_FP = os.path.join(ROOT, "config", "youtube_token.json")
STATE_FP = os.path.join(ROOT, "data", "yt_audited_state.json")
REPORT_FP = os.path.join(ROOT, "reports", "youtube_self_audit.json")
THUMB_DIR = os.path.join(ROOT, "Content_Vault_52Weeks", "thumbnails", "audited")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?src=yt_audit"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-thumbs", type=int, default=6)
    args = ap.parse_args()
    if not os.path.exists(TOKEN_FP):
        print("[YT SELF-AUDIT] Missing youtube_token.json")
        return

    td = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        json.dump(td, open(TOKEN_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    yt = build("youtube", "v3", credentials=creds)
    ch = (yt.channels().list(part="contentDetails", mine=True).execute().get("items") or [{}])[0]
    if ch.get("id") != PRIMARY_CH:
        print("[YT SELF-AUDIT ABORT] Channel mismatch:", ch.get("id"))
        return

    uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50).execute().get("items") or []
    vids = [it["contentDetails"]["videoId"] for it in pl_items if it.get("contentDetails", {}).get("videoId")]

    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    os.makedirs(THUMB_DIR, exist_ok=True)
    desc_fixed, thumbs_upgraded, skipped_shorts = 0, 0, 0

    if vids:
        vresp = yt.videos().list(part="snippet,contentDetails,status", id=",".join(vids[:50])).execute().get("items") or []
        footer = (
            "\n\n---\nOracle Systems LLC // 24/7 Live 4D Media, Tarot & Codex Storefront:\n"
            f"{CATALOG_URL}\nB2B 4K VFX & Custom Pipeline Inquiries: Toomer1980@gmail.com\nStay in the light and you'll be alright."
        )
        for idx, v in enumerate(vresp):
            vid = v["id"]
            sn = v.get("snippet") or {}
            title = sn.get("title") or "Oracle Systems 4D Transmission"
            desc = sn.get("description") or ""
            rec = state.get(vid) or {}

            if "sovereigncore-gateway.onrender.com/catalog" not in desc or "src=yt_" not in desc:
                try:
                    yt.videos().update(part="snippet", body={
                        "id": vid,
                        "snippet": {"title": title, "description": (desc.strip() + footer)[:4900],
                                    "categoryId": sn.get("categoryId", "22"), "tags": sn.get("tags") or ["OracleSystems", "4D", "SovereignCore"]},
                    }).execute()
                    desc_fixed += 1
                    rec["desc_audited_utc"] = datetime.now(timezone.utc).isoformat()
                except Exception as ex:
                    rec["desc_err"] = str(ex)[:100]

            if "#shorts" in title.lower():
                skipped_shorts += 1
            elif not rec.get("thumb_upgraded") and thumbs_upgraded < args.max_thumbs:
                thumb_fp = os.path.join(THUMB_DIR, f"HD_THUMB_{vid}.png")
                render_hd_thumbnail(title, "ORACLE SYSTEMS LLC // HIGH-ACUITY 4D ARCHIVE", thumb_fp, palette_idx=idx)
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb_fp, mimetype="image/png")).execute()
                    thumbs_upgraded += 1
                    rec["thumb_upgraded"] = True
                    rec["thumb_utc"] = datetime.now(timezone.utc).isoformat()
                except Exception as ex:
                    rec["thumb_err"] = str(ex)[:100]
            state[vid] = rec

    json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    json.dump({"ts_utc": datetime.now(timezone.utc).isoformat(), "videos": len(vids), "descriptions_upgraded": desc_fixed,
               "thumbnails_upgraded": thumbs_upgraded, "shorts_preserved": skipped_shorts}, open(REPORT_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[YT SELF-AUDIT COMPLETE] Videos={len(vids)} | DescriptionsFixed={desc_fixed} | HDThumbsUpgraded={thumbs_upgraded} | ShortsPreserved={skipped_shorts}")


if __name__ == "__main__":
    main()
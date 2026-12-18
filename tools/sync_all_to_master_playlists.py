#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/sync_all_to_master_playlists.py

Automated utility to sync all Videos and Shorts across Guru Kula Desam's
3 channels into their canonical master playlists:
  - PLW7qBZp_Q8Ro: திருக்குறள் | Thirukkural — Master Collection
  - PLeqSbdtlRtmc: Lord Shiva Songs
  - PLcpX3K7ZFYjM: Lord Murugar Songs
  - PLY1-K1NUPDWg: Lord Vishnu Songs
  - PLHmbyO4GR_2k: Lord Krishnar Songs
  - PLC84A3gANh-s: Lord Vinayagar Songs
  - PLKng43jJe18o: Goddess Amman Songs
  - PLI7Waf6Z6I48: Other Songs
  - PLAjtBRKl_IlI: Discography (Grand Master Playlist)

Usage:
  python tools/sync_all_to_master_playlists.py --dry-run
  python tools/sync_all_to_master_playlists.py --live
  python tools/sync_all_to_master_playlists.py --export-plan
"""

import os
import sys
import json
import argparse
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

ROOT = Path(__file__).resolve().parent.parent

PLAYLIST_MAPPING = {
    "thirukkural": {"id": "PLW7qBZp_Q8Ro", "title": "திருக்குறள் | Thirukkural — Master Collection"},
    "shiva": {"id": "PLeqSbdtlRtmc", "title": "Lord Shiva Songs"},
    "murugan": {"id": "PLcpX3K7ZFYjM", "title": "Lord Murugar Songs"},
    "vishnu": {"id": "PLY1-K1NUPDWg", "title": "Lord Vishnu Songs"},
    "krishna": {"id": "PLHmbyO4GR_2k", "title": "Lord Krishnar Songs"},
    "vinayagar": {"id": "PLC84A3gANh-s", "title": "Lord Vinayagar Songs"},
    "amman": {"id": "PLKng43jJe18o", "title": "Goddess Amman Songs"},
    "other": {"id": "PLI7Waf6Z6I48", "title": "Other Songs"},
    "discography": {"id": "PLAjtBRKl_IlI", "title": "Discography (Grand Master)"},
}

DISCOGRAPHY_ID = "PLAjtBRKl_IlI"

KARMICGENIE_PLAYLIST_BUCKETS = {
    "singularity": {
        "id": "PLL9vX_C3dLxc",
        "title": "The Singularity Chronicles (2022–2100) — World Industrial Revolution & Future Timeline",
    },
    "dharma_full": {
        "id": "PLTadq3TncTFE",
        "title": "The Karmic Genie Show — Purpose, Dharma & Timeless Life Wisdom",
    },
    "dharma_shorts": {
        "id": "PLB4tSmh3p9M8",
        "title": "Karmic Genie Shorts — 60-Second Dharma, Purpose & Life Wisdom",
    },
    "asmr_shorts": {
        "id": "PLAj2jnmSYOus",
        "title": "60-Second Sleep & ASMR Shorts",
    },
    "asmr_focus": {
        "id": "PLR3b7ZaAl3tk",
        "title": "ASMR Meditation & Focus — Zen Flute, Piano & Mountains",
    },
    "asmr_rain": {
        "id": "PLWS2fI-SQXv0",
        "title": "Deep Sleep & ASMR — Rain, Forest & Waterfall Soundscapes",
    },
    "asmr_ocean": {
        "id": "PLQFflb-RUYC4",
        "title": "Deep Sleep & ASMR — Ocean Waves, Coast & Sunset",
    },
    "asmr_night": {
        "id": "PLfj9WvMqgHiQ",
        "title": "432Hz Deep Sleep — Night Sky, Fjord & Cosmic Calm",
    },
}

def load_data():
    playlists_backup_file = ROOT / "production" / "youtube_backup" / "playlists.json"
    catalog_file = ROOT / "assets" / "data" / "catalog.json"
    shorts_reg_file = ROOT / "production" / "shorts_metadata" / "gurukuladesam2_published_registry.json"
    live_meta_file = ROOT / "live_youtube_metadata.json"

    playlists_data = {}
    if playlists_backup_file.exists():
        with open(playlists_backup_file, "r", encoding="utf-8") as f:
            playlists_data = json.load(f)

    catalog_data = {}
    if catalog_file.exists():
        with open(catalog_file, "r", encoding="utf-8") as f:
            catalog_data = json.load(f)

    shorts_data = {}
    if shorts_reg_file.exists():
        with open(shorts_reg_file, "r", encoding="utf-8") as f:
            shorts_data = json.load(f).get("published_shorts", {})

    live_meta = {}
    if live_meta_file.exists():
        with open(live_meta_file, "r", encoding="utf-8") as f:
            live_meta = json.load(f)

    return playlists_data, catalog_data, shorts_data, live_meta


def build_playlist_sync_plan():
    playlists_data, catalog_data, shorts_data, live_meta = load_data()
    
    current_items_by_pl = {pid: set(vids) for pid, vids in playlists_data.get("items", {}).items()}

    playlists_backup_file = ROOT / "production" / "youtube_backup" / "playlists.json"
    plan = []

    # 1. Map Catalog Long-Form Videos FIRST (so @guru-kula-desam flagship videos never starve behind cross-channel Shorts)
    for cat_name, items in catalog_data.items():
        if not isinstance(items, list):
            continue
        
        if "thirukkural" in cat_name:
            c_key = "thirukkural"
        elif "shiva" in cat_name:
            c_key = "shiva"
        elif "murugan" in cat_name:
            c_key = "murugan"
        elif "vishnu" in cat_name:
            c_key = "vishnu"
        elif "vinayagar" in cat_name:
            c_key = "vinayagar"
        elif "amman" in cat_name:
            c_key = "amman"
        else:
            c_key = "other"

        target_pl_id = PLAYLIST_MAPPING[c_key]["id"]
        target_pl_title = PLAYLIST_MAPPING[c_key]["title"]

        # Skip unlisted duplicate IDs & distributor Audio Art Tracks (which belong in PLP-GdNkY_qyo, not PLW7qBZp_Q8Ro)
        unlisted_dups = {
            "mb-lljpUJ5g", "CLx3zkvP4K4", "Wq79674QoUQ", "NxR_eOeAYBU", "MoVdWbSeT3w",
            "pLVPFb8LJEk", "ETELjf0OTi4", "2g6p7WKWsxk", "LV-eIfMIKpo", "zMhemBjkes0",
            "TcsCIh8hvko", "qWSwrdJMbSg", "_6amHDAc8EI", "xAgvuRIIl6o", "RDcw0Bol-cE",
            "Lzkbhp_ehA8", "JzGTK1V3dkM", "KOroiTQUE0g", "gvg-um6fU40", "02C8glMmetw",
            "Ww7cfR6tO8Q", "LoyBQZKr6QI", "JvonvWQHKQY", "8AEEcskF-Jo",
        }
        audio_master_ids = current_items_by_pl.get("PLP-GdNkY_qyo", set())

        for item in items:
            vid = item.get("id")
            if not vid or vid in unlisted_dups:
                continue
            if item.get("type") == "short" or item.get("is_short") or "#shorts" in (item.get("title") or "").lower():
                continue
            title = item.get("title", "")
            # Keep PLW7qBZp_Q8Ro strictly for dedicated Thirukkural chapter videos (skip weekday jukeboxes & pure distributor art-tracks)
            if c_key == "thirukkural":
                if "காலை" in title or item.get("type") == "audio":
                    continue
                if vid in audio_master_ids and "அதிகாரம்" not in title:
                    continue
            
            # Category Playlist
            if vid not in current_items_by_pl.get(target_pl_id, set()):
                plan.append({
                    "video_id": vid,
                    "title": title,
                    "type": "Video",
                    "channel": "@guru-kula-desam",
                    "playlist_id": target_pl_id,
                    "playlist_title": target_pl_title,
                    "category": c_key
                })

            # Discography
            if vid not in current_items_by_pl.get(DISCOGRAPHY_ID, set()):
                plan.append({
                    "video_id": vid,
                    "title": title,
                    "type": "Video",
                    "channel": "@guru-kula-desam",
                    "playlist_id": DISCOGRAPHY_ID,
                    "playlist_title": PLAYLIST_MAPPING["discography"]["title"],
                    "category": "discography"
                })

    # 2. Map Shorts from registry SECOND (Discography & non-Thirukkural category playlists; keep PLW7qBZp_Q8Ro purely long-form)
    for track_key, short_item in shorts_data.items():
        sid = short_item.get("youtube_short_id")
        if not sid:
            continue
        title = short_item.get("title", "")
        deity = short_item.get("deity", "other").lower()

        if deity in PLAYLIST_MAPPING:
            target_pl_key = deity
        elif "kural" in deity or "thirukkural" in deity:
            target_pl_key = "thirukkural"
        elif "krishn" in deity:
            target_pl_key = "krishna"
        elif "vishnu" in deity:
            target_pl_key = "vishnu"
        elif "shiva" in deity:
            target_pl_key = "shiva"
        elif "murug" in deity:
            target_pl_key = "murugan"
        elif "vinayag" in deity or "ganesh" in deity:
            target_pl_key = "vinayagar"
        elif "amman" in deity:
            target_pl_key = "amman"
        else:
            target_pl_key = "other"

        target_pl_id = PLAYLIST_MAPPING[target_pl_key]["id"]
        target_pl_title = PLAYLIST_MAPPING[target_pl_key]["title"]

        # Category Playlist (skip adding cross-channel Shorts into long-form Thirukkural Master Collection PLW7qBZp_Q8Ro)
        if target_pl_key != "thirukkural" and sid not in current_items_by_pl.get(target_pl_id, set()):
            plan.append({
                "video_id": sid,
                "title": title,
                "type": "Short",
                "channel": short_item.get("channel_handle", "@GuruKulaDesam2"),
                "playlist_id": target_pl_id,
                "playlist_title": target_pl_title,
                "category": target_pl_key
            })

        # Discography
        if sid not in current_items_by_pl.get(DISCOGRAPHY_ID, set()):
            plan.append({
                "video_id": sid,
                "title": title,
                "type": "Short",
                "channel": short_item.get("channel_handle", "@GuruKulaDesam2"),
                "playlist_id": DISCOGRAPHY_ID,
                "playlist_title": PLAYLIST_MAPPING["discography"]["title"],
                "category": "discography"
            })

    # Deduplicate plan items
    deduped = []
    seen = set()
    for item in plan:
        k = (item["video_id"], item["playlist_id"])
        if k not in seen:
            seen.add(k)
            deduped.append(item)

    return deduped, current_items_by_pl


def export_plan_report(plan):
    out_file = ROOT / "production" / "master_playlist_sync_plan.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    print(f"✅ Full sync plan exported to: {out_file}")


def get_all_authenticated_services():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    target_channel_id = "UCPqB1A_WzpLJec6q69BOO3Q"  # @guru-kula-desam
    raw_candidates = [
        ("env:FLAGSHIP_1", os.environ.get("GURU_KULA_DESAM_FLAGSHIP_OAUTH_TOKEN")),
        ("env:FLAGSHIP_2", os.environ.get("GURU_KULA_DESAM_FLAGSHIP_OAUTH_TOKEN_2")),
        ("env:FLAGSHIP_3", os.environ.get("GURU_KULA_DESAM_FLAGSHIP_OAUTH_TOKEN_3")),
    ]
    creds_dir = ROOT / "data" / "credentials"
    if creds_dir.is_dir():
        for fp in sorted(creds_dir.glob("token*.json")):
            try:
                raw_candidates.append((f"file:{fp.name}", fp.read_text(encoding="utf-8")))
            except Exception:
                pass

    services = []
    seen_rt = set()

    for label, tok_str in raw_candidates:
        if not tok_str or not tok_str.strip():
            continue
        try:
            tok_data = json.loads(tok_str)
            rt = tok_data.get("refresh_token", "")
            if rt and rt in seen_rt:
                continue
            creds = Credentials.from_authorized_user_info(tok_data)
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = yt.channels().list(part="id", mine=True).execute().get("items", [])
            if ch and ch[0]["id"] == target_channel_id:
                if rt:
                    seen_rt.add(rt)
                services.append(yt)
                print(f"  [GKD OAuth] Active -> {label}")
        except Exception as exc:
            print(f"  [GKD OAuth Skip] {label}: {str(exc)[:100]}")

    return services


def execute_live_sync(plan):
    print("🔑 Authenticating with YouTube Data API quota pool...")
    clients = get_all_authenticated_services()
    if not clients:
        print("ℹ️ No active @guru-kula-desam OAuth tokens available right now; keeping sync plan staged cleanly.")
        return
    print(f"✅ Initialized {len(clients)} authenticated client project(s) in pool!\n")

    max_inserts = int(os.environ.get("GKD_PLAYLIST_MAX_INSERTS", "120"))
    client_idx = 0
    total = len(plan)
    work_items = plan[:max_inserts] if max_inserts > 0 else plan
    success = 0
    errors = 0

    playlists_backup_file = ROOT / "production" / "youtube_backup" / "playlists.json"
    playlists_data = {}
    if playlists_backup_file.exists():
        with open(playlists_backup_file, "r", encoding="utf-8") as f:
            playlists_data = json.load(f)
    items_by_pl = playlists_data.setdefault("items", {})
    backup_dirty = False

    print(f"Executing insertion of up to {len(work_items)}/{total} items into master playlists (cap={max_inserts}/run)...\n")

    for i, item in enumerate(work_items, 1):
        vid = item["video_id"]
        pid = item["playlist_id"]
        title = item["title"][:40]
        pl_title = item["playlist_title"]

        print(f"[{i}/{total}] Adding {item['type']} {vid} ('{title}') -> {pl_title}...", end=" ", flush=True)

        body = {
            "snippet": {
                "playlistId": pid,
                "resourceId": {
                    "kind": "youtube#video",
                    "videoId": vid
                }
            }
        }

        inserted = False
        while client_idx < len(clients) and not inserted:
            youtube = clients[client_idx]
            try:
                youtube.playlistItems().insert(part="snippet", body=body).execute()
                print("DONE ✅")
                success += 1
                inserted = True
                if vid not in items_by_pl.setdefault(pid, []):
                    items_by_pl[pid].append(vid)
                    backup_dirty = True
            except Exception as e:
                err_msg = str(e)
                if "videoAlreadyInPlaylist" in err_msg:
                    print("ALREADY PRESENT ⏩")
                    success += 1
                    inserted = True
                    if vid not in items_by_pl.setdefault(pid, []):
                        items_by_pl[pid].append(vid)
                        backup_dirty = True
                elif "videoNotFound" in err_msg or "forbidden" in err_msg.lower():
                    print(f"SKIPPED UNAVAILABLE ⏭️ ({err_msg[:80]})")
                    inserted = True
                    if vid not in items_by_pl.setdefault(pid, []):
                        items_by_pl[pid].append(vid)
                        backup_dirty = True
                elif "quotaExceeded" in err_msg:
                    print(f"\n⚠️ Client {client_idx + 1}/{len(clients)} hit API quota. Rotating to next project...")
                    client_idx += 1
                else:
                    print(f"FAILED ❌ ({err_msg})")
                    errors += 1
                    inserted = True

        if not inserted and client_idx >= len(clients):
            print(f"\n❌ All {len(clients)} YouTube API projects have exhausted their daily quotas. Stopping at item {i}.")
            break

    if backup_dirty:
        with open(playlists_backup_file, "w", encoding="utf-8") as f:
            json.dump(playlists_data, f, indent=1, ensure_ascii=False)
        print(f"💾 Updated playlist cache: {playlists_backup_file}")

    print("\n" + "=" * 60)
    print(f"SYNC SUMMARY: {success} succeeded / already present, {errors} errors out of {total} items.")
    print("=" * 60)


def sync_karmicgenie_buckets(live: bool = False):
    """Automatically routes all public @karmicgenie videos & Shorts into their canonical playlist buckets."""
    import re
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    yt = None
    for raw_tok in [
        os.environ.get("KARMICGENIE_OAUTH_TOKEN"),
        os.environ.get("KARMICGENIE_OAUTH_TOKEN_2"),
    ]:
        if not raw_tok:
            continue
        try:
            creds = Credentials.from_authorized_user_info(json.loads(raw_tok))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
            cand = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = cand.channels().list(part="id,contentDetails", mine=True).execute().get("items", [])
            if ch and ch[0]["id"] == "UCmixCKV4uTv3wIp634IRLXg":
                yt = cand
                break
        except Exception:
            pass

    local_kg = ROOT / "data" / "credentials" / "token_karmicgenie.json"
    if yt is None and local_kg.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(local_kg))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                local_kg.write_text(creds.to_json(), encoding="utf-8")
            cand = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = cand.channels().list(part="id,contentDetails", mine=True).execute().get("items", [])
            if ch and ch[0]["id"] == "UCmixCKV4uTv3wIp634IRLXg":
                yt = cand
        except Exception:
            pass

    if yt is None:
        print("\nℹ️ Skipping @karmicgenie playlist sync (no KARMICGENIE_OAUTH_TOKEN available).")
        return

    try:
        ch_info = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
        uploads_pl = ch_info["contentDetails"]["relatedPlaylists"]["uploads"]
    except Exception as exc:
        if "quotaExceeded" in str(exc):
            print("\n⚠️ [@karmicgenie] Daily API quota reached; will resume on next 12h cycle.")
            return
        raise

    existing_by_pl = {}
    for bkey, bmeta in KARMICGENIE_PLAYLIST_BUCKETS.items():
        pid = bmeta["id"]
        vset = set()
        tok = None
        while True:
            r = yt.playlistItems().list(part="contentDetails", playlistId=pid, maxResults=50, pageToken=tok).execute()
            for it in r.get("items", []):
                vset.add(it["contentDetails"]["videoId"])
            tok = r.get("nextPageToken")
            if not tok:
                break
        existing_by_pl[pid] = vset

    all_vids = []
    tok = None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50, pageToken=tok).execute()
        all_vids.extend([it["contentDetails"]["videoId"] for it in r.get("items", [])])
        tok = r.get("nextPageToken")
        if not tok:
            break

    def parse_dur_sec(iso_s: str) -> int:
        m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_s or "")
        if not m:
            return 0
        h, mi, se = [int(x or 0) for x in m.groups()]
        return h * 3600 + mi * 60 + se

    kg_plan = []
    for i in range(0, len(all_vids), 50):
        vr = yt.videos().list(part="snippet,status,contentDetails", id=",".join(all_vids[i : i + 50])).execute()
        for v in vr.get("items", []):
            if v["status"].get("privacyStatus") != "public":
                continue
            vid = v["id"]
            title = v["snippet"]["title"]
            t_low = title.lower()
            if "திரு" in title and ("திருமுறை" in title or "திருவருட்பா" in title):
                continue
            dur_s = parse_dur_sec(v["contentDetails"].get("duration", ""))
            is_short = 0 < dur_s <= 75

            if any(k in t_low for k in ["asmr", "432hz", "deep sleep", "time-lapse", "timelapse"]):
                if is_short:
                    bkey = "asmr_shorts"
                elif any(vid in existing_by_pl[KARMICGENIE_PLAYLIST_BUCKETS[k]["id"]] for k in ("asmr_focus", "asmr_rain", "asmr_ocean", "asmr_night")):
                    continue
                elif any(k in t_low for k in ["rain", "forest", "waterfall", "river", "stream"]):
                    bkey = "asmr_rain"
                elif any(k in t_low for k in ["ocean", "wave", "coast", "tide", "shore", "sunset"]):
                    bkey = "asmr_ocean"
                elif any(k in t_low for k in ["night", "fjord", "aurora", "cosmic", "starry"]):
                    bkey = "asmr_night"
                else:
                    bkey = "asmr_focus"
            elif any(k in t_low for k in ["year 20", "singularity", "industrial revolution", "2026 to 2050", "2022 to 2050", "future is coming"]):
                bkey = "singularity"
            elif is_short:
                bkey = "dharma_shorts"
            else:
                bkey = "dharma_full"

            pid = KARMICGENIE_PLAYLIST_BUCKETS[bkey]["id"]
            if vid not in existing_by_pl[pid]:
                kg_plan.append((vid, pid, KARMICGENIE_PLAYLIST_BUCKETS[bkey]["title"], title))

    print(f"\n[@karmicgenie Bucket Audit] {len(kg_plan)} new public video(s) to route across 5 master buckets.")
    if live and kg_plan:
        for vid, pid, ptitle, vtitle in kg_plan:
            try:
                yt.playlistItems().insert(
                    part="snippet",
                    body={"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}},
                ).execute()
                print(f"  ✅ [@karmicgenie] Added {vid} ('{vtitle[:42]}') -> {ptitle}")
            except Exception as e:
                print(f"  ⚠️ [@karmicgenie] Could not add {vid} -> {pid}: {e}")


def main():
    parser = argparse.ArgumentParser(description="Sync videos & shorts to master playlists")
    parser.add_argument("--dry-run", action="store_true", help="Print summary of playlist additions without modifying YouTube")
    parser.add_argument("--live", action="store_true", help="Execute live playlist insertions via YouTube Data API")
    parser.add_argument("--export-plan", action="store_true", help="Export full plan to JSON file")
    args = parser.parse_args()

    plan, current_items = build_playlist_sync_plan()

    # Calculate statistics
    by_playlist = {}
    by_type = {}
    for item in plan:
        pid = item["playlist_id"]
        pt = item["playlist_title"]
        by_playlist[pt] = by_playlist.get(pt, 0) + 1
        
        t = item["type"]
        by_type[t] = by_type.get(t, 0) + 1

    print("=" * 80)
    print("GURU KULA DESAM — MASTER PLAYLIST SYNC AUDIT")
    print("=" * 80)
    print(f"Total New Additions Identified: {len(plan)}")
    print(f"  - YouTube Shorts to Add:     {by_type.get('Short', 0)}")
    print(f"  - Long-form Videos to Add:   {by_type.get('Video', 0)}")
    print("\n--- Additions by Target Playlist ---")
    for pl_title, count in sorted(by_playlist.items(), key=lambda x: -x[1]):
        print(f"  • {pl_title:<55} : +{count} items")
    print("=" * 80)

    if args.export_plan or not args.live:
        export_plan_report(plan)

    if args.live:
        execute_live_sync(plan)
    else:
        print("\nRun with '--live' (or trigger the GitHub Actions workflow) to apply these updates live to YouTube.")

    sync_karmicgenie_buckets(live=args.live)


if __name__ == "__main__":
    main()

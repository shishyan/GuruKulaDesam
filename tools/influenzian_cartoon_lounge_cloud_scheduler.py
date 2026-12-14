#!/usr/bin/env python3
"""
Cloud & Local-Override Autonomous Scheduler for @influenzian Cartoon Lounge 3D OLED TV Pure-Virtue Series
=========================================================================================================
- Pulls ready Cartoon Lounge 16:9 Long-Form & 9:16 Short episodes + `series_state.json` from
  `gdrive:Influenzian/TV_Cartoon_Lounge_Virtue_Series/` (or local `Utility_Explainer_Studio` on `--local-override`).
- Coordinates via `gdrive_cloud_lock.acquire_drive_execution_lease` + live YouTube channel title deduplication
  so GitHub Actions and local on-demand `--local-override` runs NEVER duplicate uploads!
- Schedules 16:9 episodes @ `03:30 PM IST` (`10:00 UTC`) and 9:16 Shorts @ `11:00 AM IST` (`05:30 UTC`) across
  clean future daily slots (1 Long + 1 Short per day) with strict Zero-CTA checks (`assert_zero_cta`).
- Dual-Engine Auth: Uses `@influenzian` OAuth token pool (`data/credentials/token_influenzian.json` + `tokens_influenzian/*.json`)
  with automatic Headless Playwright YouTube Studio fallback (`INFLUENZIAN_YT_STORAGE_STATE_B64`) if OAuth tokens expire.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gdrive_cloud_lock import (
    acquire_drive_execution_lease,
    fetch_channel_existing_titles,
    rclone_read_json,
    rclone_write_json,
)
from influenzian_yepp_daily_publisher import (
    CHANNEL_ID,
    assert_zero_cta,
    fmt_mmss,
    get_youtube_client,
    upload_via_playwright_cloud,
)

IST = ZoneInfo("Asia/Kolkata")
DRIVE_ROOT = "gdrive:Influenzian/TV_Cartoon_Lounge_Virtue_Series"
DRIVE_DRIP_DIR = f"{DRIVE_ROOT}/Pending_Drip"
DRIVE_STATE_PATH = f"{DRIVE_ROOT}/tv_cartoon_lounge_virtue_series_state.json"

LOCAL_STUDIO = Path("/home/shishyan/GitHub/Influenzian/Utility_Explainer_Studio")
LOCAL_STATE_FILE = LOCAL_STUDIO / "episodes/tv_cartoon_lounge_virtue_series_state.json"
LOCAL_DRIP_DIR = LOCAL_STUDIO / "episodes/pending_youtube_drip"

CARTOON_SPECS: dict[str, dict[str, str]] = {
    "EP02_Random_Acts_Of_Kindness": {
        "virtueLabel": "Random Acts of Kindness",
        "title16": "Top 6 Random Acts of Kindness Caught on Camera — Cartoon Animals Watch TV",
        "title9": "Top 4 Random Acts of Kindness That Made Everyone Smile — Cartoon Critters #Shorts",
        "thumbName": "thumbnail_ep02_kindness.jpg",
    },
    "EP03_Happiness_And_Pure_Joy": {
        "virtueLabel": "Happiness & Pure Joy",
        "title16": "Top 6 Pure Joy & Happy Moments of the Week — Cartoon Animals Watch TV",
        "title9": "Top 4 Pure Joy & Happy Tail-Wag Moments — Cartoon Critters #Shorts",
        "thumbName": "thumbnail_ep03_pure_joy.jpg",
    },
    "EP04_Heartwarming_Surprises": {
        "virtueLabel": "Heartwarming Surprises",
        "title16": "Top 6 Joyful Homecoming & Surprise Moments — Cartoon Animals Watch TV",
        "title9": "Top 4 Best Homecoming & Joyful Surprises — Cartoon Critters #Shorts",
        "thumbName": "thumbnail_ep04_surprises.jpg",
    },
    "EP05_Empathy_And_Friendships": {
        "virtueLabel": "Empathy & Unlikely Friendships",
        "title16": "Top 6 Gentle Animal Empathy & Unlikely Friendships — Cartoon Animals Watch TV",
        "title9": "Top 4 Gentle Animal Friendships & Empathy Moments — Cartoon Critters #Shorts",
        "thumbName": "thumbnail_ep05_empathy.jpg",
    },
    "EP06_Dignity_Everyday_Heroes": {
        "virtueLabel": "Dignity & Everyday Heroes",
        "title16": "Top 6 Wholesome Everyday Heroes & Dignity Moments — Cartoon Animals Watch TV",
        "title9": "Top 4 Everyday Heroes Celebrated With Pure Respect — Cartoon Critters #Shorts",
        "thumbName": "thumbnail_ep06_dignity.jpg",
    },
    "EP07_Pure_Gratitude_Moments": {
        "virtueLabel": "Pure Gratitude Moments",
        "title16": "Top 6 Pure Gratitude & Thank-You Moments of the Week — Cartoon Animals Watch TV",
        "title9": "Top 4 Sweetest Thank-You & Gratitude Moments — Cartoon Critters #Shorts",
        "thumbName": "thumbnail_ep07_gratitude.jpg",
    },
}


def next_cartoon_slot(kind: str, occupied_utc: set[str]) -> dict[str, str]:
    """16x9 -> 3:30 PM IST (10:00 UTC); 9x16 -> 11:00 AM IST (05:30 UTC), max 1 of each kind per IST day."""
    hour_ist, min_ist, studio_t = (15, 30, "3:30 PM") if kind == "16x9" else (11, 0, "11:00 AM")
    now_ist = dt.datetime.now(IST)
    day_d = now_ist.date()
    while True:
        cand = dt.datetime(day_d.year, day_d.month, day_d.day, hour_ist, min_ist, 0, tzinfo=IST)
        utc_iso = cand.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if cand > now_ist + dt.timedelta(minutes=30) and utc_iso not in occupied_utc:
            return {
                "istDate": day_d.isoformat(),
                "studioDateStr": f"{cand.strftime('%b')} {cand.day}, {cand.year}",
                "studioTimeStr": studio_t,
                "publishAtUtc": utc_iso,
            }
        day_d += dt.timedelta(days=1)


def count_pending(st: dict[str, Any]) -> int:
    cnt = 0
    for bkey in ("batch_01_report", "batch_02_report", "batch_03_report"):
        for item in (st.get(bkey) or {}).get("episodes", []):
            if str(item.get("youtube16x9", "")).startswith("PENDING"):
                cnt += 1
            if str(item.get("youtube9x16", "")).startswith("PENDING"):
                cnt += 1
    return cnt


def save_all_states(st: dict[str, Any], repo_reg_path: Path) -> None:
    rclone_write_json(DRIVE_STATE_PATH, st)
    repo_reg_path.parent.mkdir(parents=True, exist_ok=True)
    repo_reg_path.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if LOCAL_STATE_FILE.parent.exists():
        LOCAL_STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-uploads", type=int, default=4)
    ap.add_argument("--cred-dir", default="data/credentials")
    ap.add_argument("--registry", default="production/influenzian_cartoon_lounge_registry.json")
    ap.add_argument("--storage-state", default="/tmp/inf_storage_state.json")
    ap.add_argument("--local-override", action="store_true", help="Acquire preemptive local-override lease on Google Drive")
    ap.add_argument("--force-override", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    repo_reg = Path(args.registry)
    with acquire_drive_execution_lease(
        DRIVE_ROOT,
        "influenzian-cartoon-lounge",
        local_override=args.local_override,
        force_override=args.force_override,
    ) as proceed:
        if not proceed:
            return

        # Always merge canonical Drive state + local state so neither side ever misses a scheduled video ID
        st = rclone_read_json(DRIVE_STATE_PATH)
        if not st and LOCAL_STATE_FILE.exists():
            st = json.loads(LOCAL_STATE_FILE.read_text(encoding="utf-8"))
        if not st and repo_reg.exists():
            st = json.loads(repo_reg.read_text(encoding="utf-8"))
        if not st:
            print("[Cartoon Cloud] No Cartoon Lounge state JSON found; exiting.")
            return

        # Merge any newer non-PENDING URLs from local file if running on workstation
        if LOCAL_STATE_FILE.exists():
            loc_st = json.loads(LOCAL_STATE_FILE.read_text(encoding="utf-8"))
            for bkey in ("batch_01_report", "batch_02_report", "batch_03_report"):
                d_eps = {e["epCode"]: e for e in (st.get(bkey) or {}).get("episodes", [])}
                for le in (loc_st.get(bkey) or {}).get("episodes", []):
                    de = d_eps.get(le["epCode"])
                    if de:
                        for yk in ("youtube16x9", "youtube9x16"):
                            if not str(le.get(yk, "PENDING")).startswith("PENDING") and str(de.get(yk, "PENDING")).startswith("PENDING"):
                                de[yk] = le[yk]

        rem = count_pending(st)
        if rem == 0:
            print("[Cartoon Cloud] All Cartoon Lounge 16:9 & 9:16 episodes are already published/scheduled (0 pending)!")
            save_all_states(st, repo_reg)
            return

        print(f"[Cartoon Cloud] Found {rem} pending Cartoon Lounge video(s) ready to schedule.", flush=True)

        cred_dir = Path(args.cred_dir)
        if not cred_dir.exists() and Path("/home/shishyan/GitHub/GuruKulaDesam/data/credentials").exists():
            cred_dir = Path("/home/shishyan/GitHub/GuruKulaDesam/data/credentials")

        yt = get_youtube_client(cred_dir)
        st_path = Path(args.storage_state)
        existing_titles = fetch_channel_existing_titles(yt) if yt else {}

        occupied_utc: set[str] = set(st.get("scheduledSlotsUtc") or [])
        tags_base = ["random acts of kindness", "wholesome moments", "pure joy", "cute animals", "golden retriever", "cartoon animals", "good news"]
        uploaded_now = 0

        with tempfile.TemporaryDirectory(prefix="cartoon_cloud_") as tmp:
            tmp_p = Path(tmp)

            for bkey in ("batch_01_report", "batch_02_report", "batch_03_report"):
                rep = st.get(bkey) or {}
                for item in rep.get("episodes", []):
                    ep_code = item["epCode"]
                    spec = CARTOON_SPECS.get(ep_code)
                    if not spec:
                        continue
                    v_lbl = spec["virtueLabel"]

                    for kind, ykey, folder_sub in [
                        ("16x9", "youtube16x9", f"INF_CartoonLoungeTV_{ep_code}_16x9"),
                        ("9x16", "youtube9x16", f"INF_CartoonLoungeTV_{ep_code}_Short_9x16"),
                    ]:
                        if uploaded_now >= args.max_uploads:
                            break
                        if not str(item.get(ykey, "")).startswith("PENDING"):
                            continue

                        title = spec["title16"] if kind == "16x9" else spec["title9"]
                        assert_zero_cta(title, f"{ep_code}.{kind}.title")

                        # Deduplication guard against live YouTube channel uploads!
                        if title.strip().lower() in existing_titles:
                            vid_exist = existing_titles[title.strip().lower()]
                            url_exist = f"https://youtu.be/{vid_exist}" if kind == "16x9" else f"https://youtube.com/shorts/{vid_exist}"
                            print(f"[Cartoon Dedup] {ep_code} [{kind}] already exists on @influenzian -> {url_exist}")
                            item[ykey] = url_exist
                            save_all_states(st, repo_reg)
                            continue

                        # Resolve MP4, manifest & thumbnail from local disk (fast path) or Google Drive (`rclone`)
                        loc_sub = LOCAL_DRIP_DIR / folder_sub
                        mp4_p = loc_sub / f"{folder_sub}_1080p.mp4"
                        mf_p = loc_sub / "manifest.json"
                        if not mp4_p.exists() and ep_code == "EP03_Happiness_And_Pure_Joy" and kind == "9x16":
                            mp4_p = LOCAL_DRIP_DIR / "INF_CartoonLoungeTV_EP03_Happiness_And_Pure_Joy_Short_9x16_1080p.mp4"
                            mf_p = LOCAL_DRIP_DIR / "EP03_Short_manifest.json"
                        th_p = (LOCAL_STUDIO / "episodes" / spec["thumbName"]) if kind == "16x9" else Path("/nonexistent")

                        if not (mp4_p.exists() and mf_p.exists()):
                            dl_dir = tmp_p / folder_sub
                            dl_dir.mkdir(parents=True, exist_ok=True)
                            subprocess.run(["rclone", "copy", f"{DRIVE_DRIP_DIR}/{folder_sub}", str(dl_dir)], check=False)
                            mp4_p = dl_dir / f"{folder_sub}_1080p.mp4"
                            mf_p = dl_dir / "manifest.json"
                            if kind == "16x9":
                                th_dl = dl_dir / spec["thumbName"]
                                if th_dl.exists():
                                    th_p = th_dl

                        if not (mp4_p.exists() and mf_p.exists()):
                            print(f"[Cartoon Skip] Missing staged files for {ep_code} [{kind}]")
                            continue

                        mf = json.loads(mf_p.read_text(encoding="utf-8"))
                        ch_lines = "\n".join(f"{fmt_mmss(s.get('startSec', 0))} {s['countdownNumber']} {v_lbl}" for s in mf.get("segments", []))
                        if kind == "16x9":
                            desc = (
                                f"Sunny, Mittens, Pip, and Bouncer gather across six cozy rooms around their living-room OLED TV for the Top 6 {v_lbl} moments of the week.\n\n"
                                f"Countdown:\n{ch_lines}\n\n"
                                "#RandomActsOfKindness #Kindness #PureJoy #WholesomeMoments #GoodNews #CuteAnimals #GoldenRetriever"
                            )
                            tags = tags_base
                        else:
                            y16 = str(item.get("youtube16x9", ""))
                            full_line = f"Full 6-Clip Episode: {y16}\n\n" if y16.startswith("https://youtu.be/") else ""
                            desc = (
                                f"Top 4 {v_lbl} moments on the living-room OLED TV with Sunny, Mittens, Pip, and Bouncer.\n\n"
                                f"Countdown:\n{ch_lines}\n\n"
                                f"{full_line}"
                                "#Shorts #RandomActsOfKindness #PureJoy #CuteAnimals #Wholesome #GoodNews"
                            )
                            tags = tags_base + ["shorts"]
                        assert_zero_cta(desc, f"{ep_code}.{kind}.desc")

                        slot_info = next_cartoon_slot(kind, occupied_utc)
                        print(
                            f"[Cartoon Ready] {ep_code} [{kind}] ({mp4_p.stat().st_size/(1024*1024):.1f} MB) -> "
                            f"{slot_info['studioDateStr']} {slot_info['studioTimeStr']} IST ({slot_info['publishAtUtc']})",
                            flush=True,
                        )
                        if args.dry_run:
                            occupied_utc.add(slot_info["publishAtUtc"])
                            continue

                        vid = ""
                        if yt is not None:
                            try:
                                from googleapiclient.http import MediaFileUpload

                                req = yt.videos().insert(
                                    part="snippet,status",
                                    body={
                                        "snippet": {"title": title[:100], "description": desc, "tags": tags, "categoryId": "15", "defaultLanguage": "en"},
                                        "status": {
                                            "privacyStatus": "private",
                                            "publishAt": slot_info["publishAtUtc"],
                                            "selfDeclaredMadeForKids": False,
                                            "containsSyntheticMedia": True,
                                        },
                                    },
                                    media_body=MediaFileUpload(str(mp4_p), chunksize=8 * 1024 * 1024, resumable=True),
                                )
                                resp = None
                                while resp is None:
                                    _, resp = req.next_chunk()
                                vid = resp["id"]
                                if kind == "16x9" and th_p.exists() and th_p.stat().st_size < 2 * 1024 * 1024:
                                    try:
                                        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(th_p))).execute()
                                    except Exception as te:
                                        print(f"[Cartoon Thumb Warn] {te}")
                            except Exception as exc:
                                err_s = str(exc)
                                if "uploadLimitExceeded" in err_s or "exceeded the number of videos they may upload" in err_s:
                                    print(
                                        f"[Cartoon Rolling-24h Cap] @influenzian uploadLimitExceeded at {ep_code} [{kind}]; "
                                        f"saved {uploaded_now} scheduled video(s). GitHub Actions will auto-schedule remaining {count_pending(st)} as slots reopen.",
                                        flush=True,
                                    )
                                    save_all_states(st, repo_reg)
                                    return
                                print(f"[Cartoon OAuth Fallback -> Playwright] {exc}", flush=True)
                                yt = None

                        if not vid and st_path.exists():
                            vid, st_res = upload_via_playwright_cloud(st_path, mp4_p, th_p, title, desc, tags, False, slot_info)
                            if st_res == "daily_limit":
                                print(
                                    f"[Cartoon Rolling-24h Cap] Studio daily limit active at {ep_code} [{kind}]; "
                                    f"GitHub Actions will auto-schedule remaining {count_pending(st)} as slots reopen.",
                                    flush=True,
                                )
                                save_all_states(st, repo_reg)
                                return
                            if not vid:
                                print(f"[Cartoon Defer] {ep_code} [{kind}] status={st_res}")
                                save_all_states(st, repo_reg)
                                return

                        if vid:
                            occupied_utc.add(slot_info["publishAtUtc"])
                            st.setdefault("scheduledSlotsUtc", []).append(slot_info["publishAtUtc"])
                            item[ykey] = f"https://youtu.be/{vid}" if kind == "16x9" else f"https://youtube.com/shorts/{vid}"
                            item[f"{ykey}_publishAtUtc"] = slot_info["publishAtUtc"]
                            uploaded_now += 1
                            save_all_states(st, repo_reg)
                            print(f"[Cartoon Scheduled OK] {ep_code} [{kind}] -> {item[ykey]} ({slot_info['publishAtUtc']})", flush=True)

        print(f"[Cartoon Summary] Scheduled {uploaded_now} video(s) this run; {count_pending(st)} remaining.", flush=True)


if __name__ == "__main__":
    main()

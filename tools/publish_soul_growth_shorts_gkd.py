#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent Google Drive Sync & Multi-Token `@guru-kula-desam` YouTube Scheduler
for the 21 Core Adult Soul-Growth Shorts (`S01..S07`, Ep 1..3).
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

REPO_ROOT = Path("/home/shishyan/GitHub/GuruKulaDesam")
SCRIPTS_DIR = REPO_ROOT / "data" / "gkd_soul_growth_shorts_series"
RENDERED_DIR = Path("/home/shishyan/GuruKulaDesam_Local/soul_growth_shorts_validation/rendered")
REGISTRY_PATH = REPO_ROOT / "production" / "soul_growth_shorts_registry.json"
DRIVE_REMOTE = "gdrive:GuruKulaDesam/Assets/Soul_Growth_Shorts_10_Series/Rendered_Core_21_Shorts"
CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

TOKEN_CANDIDATES = [
    REPO_ROOT / "data" / "credentials" / "token_gkd_839236964216.json",
    REPO_ROOT / "data" / "credentials" / "token_472322435541.json",
    REPO_ROOT / "data" / "credentials" / "token_gurukuladesam_flagship.json",
]

FORBIDDEN_CTA = ("subscribe", "சப்ஸ்கிரைப்", "லைக்", "பகிருங்கள்", "பெல்", "அடுத்த காணொளி")

sys.path.insert(0, str(REPO_ROOT / "tools"))
from build_soul_growth_core21_pipeline import CORE_21_SCHEDULE, parse_episode_meta  # noqa: E402


def assert_zero_cta(title: str, desc: str) -> None:
    combined = f"{title}\n{desc}".lower()
    for kw in FORBIDDEN_CTA:
        if re.search(r"(?:^|[\s.,!?;:\"'•—|#(\[])" + re.escape(kw), combined):
            raise AssertionError(f"Zero-CTA violation: {kw!r}")


def load_registry() -> dict[str, Any]:
    if REGISTRY_PATH.exists():
        return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {"channel_id": CHANNEL_ID, "episodes": {}}


def save_registry(reg: dict[str, Any]) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    reg["updated_at_ist"] = datetime.datetime.now(IST).isoformat(timespec="seconds")
    REGISTRY_PATH.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def get_clients() -> list[tuple[str, Any]]:
    clients = []
    for p in TOKEN_CANDIDATES:
        if not p.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(p))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                p.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if items and items[0]["id"] == CHANNEL_ID:
                clients.append((p.name, yt))
                print(f"[OAuth] Ready: {p.name}", flush=True)
        except Exception as exc:
            print(f"[OAuth Skip] {p.name}: {str(exc)[:90]}", flush=True)
    return clients


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--codes", default="")
    ap.add_argument("--drive-only", action="store_true")
    args = ap.parse_args()

    selected = set(c.strip() for c in args.codes.split(",") if c.strip()) if args.codes else {x[0] for x in CORE_21_SCHEDULE}
    reg = load_registry()
    clients = [] if args.drive_only else get_clients()

    for code, fname, ep_num, pub_date, out_mp4 in CORE_21_SCHEDULE:
        if code not in selected:
            continue
        mp4_path = RENDERED_DIR / out_mp4
        if not mp4_path.exists():
            continue

        cur = reg["episodes"].get(code, {})
        if cur.get("status") == "SCHEDULED" and cur.get("video_id"):
            continue

        # 1. Sync to Google Drive first
        if not cur.get("drive_url"):
            subprocess.run(["rclone", "copy", str(mp4_path), f"{DRIVE_REMOTE}/"], check=True)
            durl = subprocess.check_output(["rclone", "link", f"{DRIVE_REMOTE}/{out_mp4}"], text=True).strip()
            cur["drive_url"] = durl
            cur["out_mp4"] = out_mp4
            cur["publish_date_ist"] = pub_date
            reg["episodes"][code] = cur
            save_registry(reg)
            print(f"[{code}] Drive synced: {durl}", flush=True)

        if args.drive_only:
            cur.setdefault("status", "DRIVE_READY_PENDING_QUOTA")
            save_registry(reg)
            continue

        # 2. Schedule on @guru-kula-desam
        meta = parse_episode_meta(SCRIPTS_DIR / fname, ep_num)
        title = meta["yt_title"][:98]
        if "#Shorts" not in title:
            title = (title[:90] + " #Shorts").strip()
        desc = meta["yt_description"].strip() + "\n\n#Shorts #குருகுலதேசம் #GuruKulaDesam"
        assert_zero_cta(title, desc)

        target_dt = datetime.datetime.fromisoformat(pub_date if "T" in pub_date else f"{pub_date}T20:30:00+05:30")
        min_dt = datetime.datetime.now(IST) + datetime.timedelta(minutes=30)
        if target_dt < min_dt:
            target_dt = min_dt
        publish_at_iso = target_dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        uploaded = False
        for tname, yt in clients:
            try:
                body = {
                    "snippet": {
                        "title": title,
                        "description": desc,
                        "tags": meta["tags"][:15],
                        "categoryId": "27",
                        "defaultLanguage": "ta",
                        "defaultAudioLanguage": "ta",
                    },
                    "status": {
                        "privacyStatus": "private",
                        "publishAt": publish_at_iso,
                        "selfDeclaredMadeForKids": False,
                    },
                }
                media = MediaFileUpload(str(mp4_path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
                req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None
                while resp is None:
                    _, resp = req.next_chunk()
                vid = resp["id"]
                cur["video_id"] = vid
                cur["youtube_url"] = f"https://youtube.com/shorts/{vid}"
                cur["publish_at_utc"] = publish_at_iso
                cur["status"] = "SCHEDULED"
                cur["token_used"] = tname
                reg["episodes"][code] = cur
                save_registry(reg)
                print(f"[{code}] SCHEDULED via {tname}: {cur['youtube_url']} @ {pub_date} 20:30 IST", flush=True)
                uploaded = True
                break
            except HttpError as he:
                if any(k in str(he) for k in ("quotaExceeded", "uploadLimitExceeded")):
                    print(f"[{code}] {tname} limit hit, rotating...", flush=True)
                    continue
                raise

        if not uploaded:
            cur["status"] = "DRIVE_READY_PENDING_QUOTA"
            reg["episodes"][code] = cur
            save_registry(reg)
            print(f"[{code}] Parked on Drive (pending YouTube quota)", flush=True)


if __name__ == "__main__":
    main()

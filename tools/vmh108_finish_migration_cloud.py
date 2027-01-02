#!/usr/bin/env python3
"""
Cloud Migration Finisher for Vedic Money & Happiness 108 (EP094..EP108 -> @karmicgenie).
Runs inside GitHub Actions using `token_karmicgenie.json` + `rclone` (`gdrive:`).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

IST = ZoneInfo("Asia/Kolkata")
DRIVE_ROOT = "gdrive:Influenzian/Vedic_Money_Happiness_108"
DEFAULT_PLAYLIST_ID = "PLbiDrXtruBOM"


def now_utc_str() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_yt_service(token_path: Path):
    data = json.loads(token_path.read_text(encoding="utf-8"))
    creds = Credentials.from_authorized_user_info(data)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def clean_yt_text(text: str) -> str:
    return (
        (text or "")
        .replace("->", "→")
        .replace("<-", "←")
        .replace("<=", "≤")
        .replace(">=", "≥")
        .replace("<", "‹")
        .replace(">", "›")
    )


def build_seo_from_manifest(manifest: dict[str, Any], playlist_id: str) -> tuple[str, str, list[str]]:
    title = clean_yt_text(str(manifest.get("title", "")).strip())[:96]
    hook = str(manifest.get("hookSummary") or "").strip()
    scripture = str(manifest.get("scriptureSource") or "Vedic Artha & Upanishadic Tradition").strip()
    pl_url = f"https://www.youtube.com/playlist?list={playlist_id}" if playlist_id else ""
    parts = [
        hook if hook else title,
        f"Classical Text Referenced: {scripture}",
    ]
    if pl_url:
        parts.extend(["", f"Full Series Playlist: {pl_url}"])
    parts.extend([
        "",
        "Reference Library: gurukuladesam.org",
        "#VedicWisdom #WealthAndHappiness #Arthashastra #Upanishads #BhagavadGita #Thirukkural",
    ])
    desc = clean_yt_text("\n".join(parts))[:4850]
    raw_tags = list(manifest.get("extraTags") or []) + [
        scripture.split("·")[0].strip().lower(),
        "vedic money wisdom",
        "arthashastra",
        "upanishads",
        "bhagavad gita",
        "wealth and happiness",
    ]
    seen: set[str] = set()
    tags: list[str] = []
    tot = 0
    for rt in raw_tags:
        t = clean_yt_text(re.sub(r"\s+", " ", str(rt)).strip().strip(","))
        if not t or t.lower() in seen:
            continue
        if tot + len(t) + 2 > 460:
            continue
        seen.add(t.lower())
        tags.append(t)
        tot += len(t) + 2
    return title, desc, tags


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default="production/vmh108_migration_registry.json")
    ap.add_argument("--token", default="data/credentials/token_karmicgenie.json")
    ap.add_argument("--max-uploads", type=int, default=5)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    reg_path = Path(args.registry)
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    playlist_id = reg.get("targetPlaylistId") or DEFAULT_PLAYLIST_ID

    todo = [
        e for e in sorted(reg["episodes"].values(), key=lambda x: int(x["episodeNumber"]))
        if not e.get("karmicgenieVideoId")
    ][: max(1, args.max_uploads)]

    if not todo:
        print("[VMH108 Cloud] All 108 episodes are already uploaded to @karmicgenie!", flush=True)
        return 0

    print(f"[VMH108 Cloud] Pending batch: {len(todo)} episodes (dry_run={args.dry_run})", flush=True)
    if args.dry_run:
        for ep in todo:
            print(f"  DRY-RUN EP{ep['episodeNumber']:03d}: {ep['title']} -> {ep['targetPublishAtUtc']}", flush=True)
        return 0

    token_path = Path(args.token)
    if not token_path.exists():
        print(f"[VMH108 Cloud] Missing OAuth token: {token_path}", flush=True)
        return 0

    yt = get_yt_service(token_path)

    for ep in todo:
        ep_id = ep["episodeId"]
        ep_num = int(ep["episodeNumber"])
        print(f"[VMH108 Cloud] Processing EP{ep_num:03d}: {ep['title']}", flush=True)

        with tempfile.TemporaryDirectory(prefix=f"vmh108_{ep_num:03d}_") as td:
            tdir = Path(td)
            mp4_name = f"{ep_id}_1080p.mp4"
            remote = f"{DRIVE_ROOT}/{ep_id}"
            for fname in (mp4_name, "thumbnail_16x9.jpg", "manifest.json"):
                r = subprocess.run(["rclone", "copy", f"{remote}/{fname}", str(tdir)], capture_output=True, text=True)
                if r.returncode != 0 and fname == mp4_name:
                    print(f"  ERR rclone copy failed for {fname}: {r.stderr[:200]}", flush=True)
                    return 0

            mp4_p = tdir / mp4_name
            thumb_p = tdir / "thumbnail_16x9.jpg"
            mf_p = tdir / "manifest.json"
            if not mp4_p.exists():
                print(f"  ERR missing MP4 after rclone: {mp4_p}", flush=True)
                continue

            manifest = json.loads(mf_p.read_text(encoding="utf-8")) if mf_p.exists() else {"title": ep["title"]}
            title, desc, tags = build_seo_from_manifest(manifest, playlist_id)

            target_utc = dt.datetime.strptime(ep["targetPublishAtUtc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
            now_utc = dt.datetime.now(dt.timezone.utc)
            if target_utc < now_utc + dt.timedelta(minutes=30):
                target_utc = now_utc + dt.timedelta(hours=2)
            publish_at = target_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

            body = {
                "snippet": {
                    "title": title,
                    "description": desc,
                    "tags": tags,
                    "categoryId": "27",
                },
                "status": {
                    "privacyStatus": "private",
                    "publishAt": publish_at,
                    "selfDeclaredMadeForKids": False,
                },
            }

            try:
                media = MediaFileUpload(str(mp4_p), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
                req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None
                while resp is None:
                    _status, resp = req.next_chunk()
                vid = resp["id"]
                print(f"  OK EP{ep_num:03d} -> videoId={vid} publishAt={publish_at}", flush=True)
            except HttpError as e:
                msg = str(e)
                print(f"  HTTP ERROR EP{ep_num:03d}: {msg[:260]}", flush=True)
                if any(k in msg for k in ("quotaExceeded", "uploadLimitExceeded", "dailyLimitExceeded")):
                    print("[VMH108 Cloud] Quota/upload limit reached; halting cleanly for next scheduled run.", flush=True)
                    break
                continue

            if thumb_p.exists():
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_p), mimetype="image/jpeg")).execute()
                except Exception as te:
                    print(f"  WARN thumbnail set failed for {vid}: {str(te)[:120]}", flush=True)

            if playlist_id:
                try:
                    yt.playlistItems().insert(
                        part="snippet",
                        body={
                            "snippet": {
                                "playlistId": playlist_id,
                                "resourceId": {"kind": "youtube#video", "videoId": vid},
                            }
                        },
                    ).execute()
                except Exception as pe:
                    print(f"  WARN playlist insert failed for {vid}: {str(pe)[:120]}", flush=True)

            reg["episodes"][ep_id]["karmicgenieVideoId"] = vid
            reg["episodes"][ep_id]["karmicgenieUrl"] = f"https://youtu.be/{vid}"
            reg["episodes"][ep_id]["karmicgenieStatus"] = f"scheduled_cloud:{publish_at}"
            reg["episodes"][ep_id]["karmicgenieUploadedAtUtc"] = now_utc_str()
            reg["episodes"][ep_id]["karmicgenieVerified"] = True
            reg["episodes"][ep_id]["karmicgenieVerifiedAtUtc"] = now_utc_str()
            reg["updatedAtUtc"] = now_utc_str()
            reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

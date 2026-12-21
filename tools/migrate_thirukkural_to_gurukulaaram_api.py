#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batched API-based migration of Thirukkural videos from @guru-kula-desam
(UCPqB1A_WzpLJec6q69BOO3Q) to @gurukulaaram (UCa__K3o4A0K-dkypxsrWcCg).
Designed for GitHub Actions daily cron execution.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = REPO_ROOT / "production" / "thirukkural_migration_gurukulaaram"
MANIFEST_PATH = STATE_DIR / "manifest.json"
RECEIPTS_PATH = STATE_DIR / "receipts.json"

SRC_TOKEN = REPO_ROOT / "data" / "credentials" / "token_gkd_source.json"
DST_TOKEN = REPO_ROOT / "data" / "credentials" / "token_gurukulaaram.json"


def build_yt(token_path: Path):
    if not token_path.exists():
        raise FileNotFoundError(f"Missing OAuth token: {token_path}")
    creds = Credentials.from_authorized_user_file(str(token_path))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def download_video(video_id: str, out_dir: Path) -> tuple[Path, dict[str, Any], Path | None]:
    out_dir.mkdir(parents=True, exist_ok=True)
    url = f"https://www.youtube.com/watch?v={video_id}"
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "--write-info-json",
        "--write-thumbnail",
        "--convert-thumbnails", "jpg",
        "-o", str(out_dir / f"{video_id}.%(ext)s"),
        url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if res.returncode != 0:
        raise RuntimeError(f"yt-dlp failed for {video_id}: {res.stderr[-400:]}")

    mp4 = out_dir / f"{video_id}.mp4"
    if not mp4.exists():
        cands = [p for p in out_dir.glob(f"{video_id}.*") if p.suffix.lower() in (".mp4", ".mkv", ".webm")]
        if not cands:
            raise RuntimeError(f"No video file downloaded for {video_id}")
        mp4 = cands[0]

    info_path = out_dir / f"{video_id}.info.json"
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {}

    thumb = out_dir / f"{video_id}.jpg"
    if not thumb.exists():
        t_cands = [p for p in out_dir.glob(f"{video_id}.*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
        thumb = t_cands[0] if t_cands else None
    return mp4, info, thumb


def sanitize_tags(tags: list[str] | None) -> list[str]:
    clean: list[str] = []
    total = 0
    for t in tags or []:
        t = (t or "").strip().replace(",", "")
        if not t:
            continue
        if total + len(t) + 1 > 460:
            break
        clean.append(t)
        total += len(t) + 1
    return clean


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=5)
    ap.add_argument("--skip-unlist", action="store_true")
    args = ap.parse_args()

    manifest: list[dict[str, Any]] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    receipts: dict[str, Any] = json.loads(RECEIPTS_PATH.read_text(encoding="utf-8")) if RECEIPTS_PATH.exists() else {}

    pending = [m for m in manifest if m["videoId"] not in receipts][: args.batch_size]
    if not pending:
        print(f"ALL_MIGRATED ({len(receipts)}/{len(manifest)})")
        return

    print(f"Starting API migration batch: {len(pending)} videos (already done: {len(receipts)}/{len(manifest)})")
    yt_dst = build_yt(DST_TOKEN)
    yt_src = build_yt(SRC_TOKEN) if not args.skip_unlist else None

    for i, item in enumerate(pending, start=1):
        src_id = item["videoId"]
        src_vis = item.get("privacyStatus", "public")
        src_title = item.get("title", "")
        print(f"\n[{i}/{len(pending)}] {src_id} ({src_vis}) | {src_title[:70]}")

        with tempfile.TemporaryDirectory(prefix=f"tk_{src_id}_") as tmp:
            try:
                mp4, info, thumb = download_video(src_id, Path(tmp))
                title = (info.get("title") or src_title)[:100]
                desc = (info.get("description") or "")[:4950]
                tags = sanitize_tags(info.get("tags"))
                print(f"  Downloaded {mp4.name} ({mp4.stat().st_size / 1e6:.1f} MB) | tags={len(tags)}")

                body = {
                    "snippet": {
                        "title": title,
                        "description": desc,
                        "tags": tags,
                        "categoryId": "27",
                        "defaultLanguage": "ta",
                    },
                    "status": {
                        "privacyStatus": "public" if src_vis == "public" else "unlisted",
                        "selfDeclaredMadeForKids": False,
                    },
                }
                media = MediaFileUpload(str(mp4), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
                req = yt_dst.videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None
                while resp is None:
                    _status, resp = req.next_chunk()
                new_vid = resp["id"]
                print(f"  Uploaded -> {new_vid} ({body['status']['privacyStatus']})")

                if thumb and thumb.exists():
                    try:
                        yt_dst.thumbnails().set(
                            videoId=new_vid,
                            media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg"),
                        ).execute()
                    except Exception as te:
                        print(f"  WARN: thumbnail upload skipped: {te}")

                unlisted_ok = True
                if yt_src is not None and src_vis == "public":
                    try:
                        yt_src.videos().update(
                            part="status",
                            body={"id": src_id, "status": {"privacyStatus": "unlisted"}},
                        ).execute()
                        print(f"  Source {src_id} marked UNLISTED")
                    except Exception as ue:
                        unlisted_ok = False
                        print(f"  WARN: failed to unlist source {src_id}: {ue}")

                receipts[src_id] = {
                    "source_video_id": src_id,
                    "source_original_visibility": src_vis,
                    "source_marked_unlisted": unlisted_ok if src_vis == "public" else True,
                    "target_video_id": new_vid,
                    "target_url": f"https://www.youtube.com/watch?v={new_vid}",
                    "target_visibility": body["status"]["privacyStatus"],
                    "title": title,
                    "migrated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
                RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            except HttpError as he:
                if "quotaExceeded" in str(he) or "uploadLimitExceeded" in str(he):
                    print(f"QUOTA/LIMIT_REACHED on {src_id}: {he} — stopping cleanly.")
                    break
                print(f"  HTTP_ERROR on {src_id}: {he}")
            except Exception as e:
                print(f"  EXCEPTION on {src_id}: {e}")

    print(f"\nBatch complete. Total migrated: {len(receipts)}/{len(manifest)}")


if __name__ == "__main__":
    main()

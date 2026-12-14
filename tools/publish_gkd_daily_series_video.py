#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Autonomous Publisher for Daily Spoken Video Series on `@guru-kula-desam`
(`நன்றி மறவோம்!`, `இந்நாள், நன்னாள்!`, `அறிவோம், அறநெறி!`)
=============================================================================
Publishes rendered 1080p episodes to `UCPqB1A_WzpLJec6q69BOO3Q` (`@guru-kula-desam`)
with:
  - Random Introductory Logo Video prepend (`prepend_random_logo_intro`) + chapter shift
  - Strict Zero-CTA metadata check
  - Multi-project OAuth quota rotation (`token_gkd_839236964216.json`, `token_472322435541.json`)
  - Dedicated YouTube Playlist lookup / creation per series
  - Verified v2 Movie-Poster Thumbnail upload (+ Priority-1 rolling-24h queue fallback)
  - Optional 2-card End Screen via local headless CDP (or clean skip in CI/cloud)
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gkd_logo_intro import prepend_random_logo_intro, shift_youtube_description_chapters  # noqa: E402

EXPECTED_CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"  # @guru-kula-desam
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

TOKEN_CANDIDATES = [
    REPO_ROOT / "data" / "credentials" / "token_gkd_839236964216.json",
    REPO_ROOT / "data" / "credentials" / "token_472322435541.json",
    REPO_ROOT / "data" / "credentials" / "token_gkd_942198183044.json",
]

LOCAL_THUMB_BACKUP_DIR = Path("/home/shishyan/GuruKulaDesam_Local/thumbnails/@guru-kula-desam")
GDRIVE_THUMB_ROOT = "gdrive:GuruKulaDesam/Assets/Thumbnails"
GDRIVE_THUMB_BACKUP_DIR = "gdrive:GuruKulaDesam/Assets/Thumbnails/@guru-kula-desam"
QUEUE_FILES = [
    Path("/home/shishyan/GuruKulaDesam_Local/thumbnails/verified_v2_upload_queue.json"),
    REPO_ROOT / "production" / "verified_v2_upload_queue.json",
]

FORBIDDEN_PROMO_TOKENS = (
    "சப்ஸ்கிரைப்",
    "subscribe",
    "பகிரு",
    "share",
    "லைக்",
    "like",
    "பெல்",
    "bell",
    "அடுத்த எபிசோட்",
    "அடுத்த காணொளி",
)

SERIES_DRIVE_FOLDERS = {
    "nandri_maravom": "gdrive:GuruKulaDesam/Assets/VideoSeries_Nandri_Maravom",
    "innal_nannal": "gdrive:GuruKulaDesam/Assets/VideoSeries_Innal_Nannal",
    "arivom_araneri": "gdrive:GuruKulaDesam/Assets/VideoSeries_Arivom_Araneri",
}

SERIES_IST_DEFAULT_SLOTS = {
    "arivom_araneri": (5, 45),
    "nandri_maravom": (6, 15),
    "innal_nannal": (8, 30),
}


def assert_zero_promo_cta(title: str, description: str) -> None:
    combined = f"{title}\n{description}".lower()
    for kw in FORBIDDEN_PROMO_TOKENS:
        pat = r"(?:^|[\s.,!?;:\"'•—|#(\[])" + re.escape(kw.lower())
        if re.search(pat, combined):
            raise AssertionError(f"Zero-CTA violation in metadata: found {kw!r}")


def get_valid_clients() -> list[tuple[str, object]]:
    clients: list[tuple[str, object]] = []
    seen_rt: set[str] = set()
    for p in TOKEN_CANDIDATES:
        if not p.exists():
            continue
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            rt = raw.get("refresh_token", str(p))
            if rt in seen_rt:
                continue
            creds = Credentials.from_authorized_user_file(str(p))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                p.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = yt.channels().list(part="id,snippet", mine=True).execute()
            items = ch.get("items", [])
            if items and items[0]["id"] == EXPECTED_CHANNEL_ID:
                seen_rt.add(rt)
                clients.append((p.name, yt))
                print(f"[Auth] Verified {p.name} -> {items[0]['snippet']['title']}", flush=True)
        except Exception as exc:
            print(f"[Auth] Skipping {p.name}: {exc}", flush=True)
    if not clients:
        raise RuntimeError(f"No valid OAuth token for {EXPECTED_CHANNEL_ID}")
    return clients


def ensure_playlist(clients: list[tuple[str, object]], playlist_title: str, description: str) -> str | None:
    if not playlist_title:
        return None
    for tname, yt in clients:
        try:
            req = yt.playlists().list(part="snippet", mine=True, maxResults=50)
            while req is not None:
                resp = req.execute()
                for it in resp.get("items", []):
                    if it["snippet"]["title"].strip() == playlist_title.strip():
                        return it["id"]
                req = yt.playlists().list_next(req, resp)
            created = yt.playlists().insert(
                part="snippet,status",
                body={
                    "snippet": {
                        "title": playlist_title.strip(),
                        "description": description.strip()[:500],
                        "defaultLanguage": "ta",
                    },
                    "status": {"privacyStatus": "public"},
                },
            ).execute()
            print(f"[Playlist] Created {created['id']}: {playlist_title}", flush=True)
            return created["id"]
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            print(f"[Playlist Warn] {he}", flush=True)
            return None
    return None


def add_video_to_playlist(clients: list[tuple[str, object]], playlist_id: str | None, video_id: str) -> None:
    if not playlist_id:
        return
    for tname, yt in clients:
        try:
            yt.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {"kind": "youtube#video", "videoId": video_id},
                    }
                },
            ).execute()
            print(f"[Playlist] Added {video_id} -> {playlist_id}", flush=True)
            return
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            print(f"[Playlist Warn] Failed adding {video_id} -> {playlist_id}: {he}", flush=True)
            return


def sync_thumbnail_queues(video_id: str, title: str, applied: bool) -> None:
    seen_real: set[Path] = set()
    for qp in QUEUE_FILES:
        if not qp.exists():
            continue
        rp = qp.resolve()
        if rp in seen_real:
            continue
        seen_real.add(rp)
        data = json.loads(qp.read_text(encoding="utf-8"))
        live_ids = list(data.get("live_verified_v2_ids", []))
        pending = [x for x in data.get("pending_verified_v2_queue", []) if x.get("id") != video_id]
        if applied:
            if video_id not in live_ids:
                live_ids.append(video_id)
                live_ids.sort()
        else:
            live_ids = [x for x in live_ids if x != video_id]
            pending.insert(0, {"id": video_id, "views": 999999, "title": title, "priority": 1})
        data["updated_at"] = datetime.datetime.now().isoformat()
        data["live_verified_v2_ids"] = live_ids
        data["pending_verified_v2_queue"] = pending
        qp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _cdp_is_alive(cdp_url: str = "http://127.0.0.1:9225/json/version") -> bool:
    try:
        with urllib.request.urlopen(cdp_url, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def publish_single_episode(
    video_path: Path,
    thumb_path: Path,
    meta_path: Path,
    privacy_override: str | None = None,
    publish_at_override: str | None = None,
) -> dict:
    assert meta_path.exists(), f"Missing meta: {meta_path}"
    pub_json = meta_path.with_suffix(".published.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta.get("target_channel_id", EXPECTED_CHANNEL_ID) == EXPECTED_CHANNEL_ID

    title = meta["title"].strip()[:98]
    description = meta["description"].strip()
    assert_zero_promo_cta(title, description)

    publish_at_raw = (publish_at_override if publish_at_override is not None else meta.get("publishAt")) or ""
    publish_at_utc = ""
    if publish_at_raw.strip():
        dt_sched = datetime.datetime.fromisoformat(publish_at_raw.strip().replace("Z", "+00:00"))
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        if dt_sched.astimezone(datetime.timezone.utc) > now_utc + datetime.timedelta(minutes=5):
            publish_at_utc = dt_sched.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            privacy = "private"
        else:
            privacy = privacy_override or meta.get("privacyStatus", "public")
    else:
        privacy = privacy_override or meta.get("privacyStatus", "public")

    clients = get_valid_clients()
    existing_vid = None
    if pub_json.exists():
        try:
            existing_vid = json.loads(pub_json.read_text(encoding="utf-8")).get("video_id")
        except Exception:
            existing_vid = None

    video_id = existing_vid
    active_idx = 0
    if not video_id:
        assert video_path.exists(), f"Missing video: {video_path}"
        assert thumb_path.exists() and thumb_path.stat().st_size < 2_000_000, f"Invalid thumbnail: {thumb_path}"
        logo_res = prepend_random_logo_intro(video_path)
        if logo_res.get("intro_duration_sec", 0) > 0:
            description = shift_youtube_description_chapters(description, logo_res["intro_duration_sec"])
        status_body = {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": bool(meta.get("madeForKids", False)),
            "containsSyntheticMedia": bool(meta.get("containsSyntheticMedia", True)),
        }
        if publish_at_utc:
            status_body["publishAt"] = publish_at_utc
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": meta.get("tags", []),
                "categoryId": str(meta.get("categoryId", "27")),
                "defaultLanguage": "ta",
                "defaultAudioLanguage": "ta",
            },
            "status": status_body,
        }
        print(f"[Upload] {video_path.name} ({video_path.stat().st_size/(1024*1024):.1f} MB) | {title!r}", flush=True)
        for idx, (tname, yt) in enumerate(clients):
            media = MediaFileUpload(str(video_path), chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = None
            last_pct = -1
            quota_rot = False
            while resp is None:
                try:
                    status, resp = req.next_chunk()
                    if status:
                        pct = int(status.progress() * 100)
                        if pct >= last_pct + 20 or pct == 100:
                            print(f"  [Progress {tname}] {pct}%", flush=True)
                            last_pct = pct
                except HttpError as he:
                    if "quotaExceeded" in str(he):
                        quota_rot = True
                        break
                    raise
            if resp and resp.get("id"):
                video_id = resp["id"]
                active_idx = idx
                break
            if not quota_rot:
                break
        if not video_id:
            raise RuntimeError(f"Failed upload for {video_path.name} across all OAuth tokens")

    yt_url = f"https://youtu.be/{video_id}"
    print(f"[Live] {video_id} -> {yt_url}", flush=True)

    if LOCAL_THUMB_BACKUP_DIR.parent.exists():
        LOCAL_THUMB_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(thumb_path, LOCAL_THUMB_BACKUP_DIR / f"{video_id}.jpg")
    subprocess.run(["rclone", "copyto", str(thumb_path), f"{GDRIVE_THUMB_ROOT}/{video_id}.jpg"], check=False)
    subprocess.run(["rclone", "copyto", str(thumb_path), f"{GDRIVE_THUMB_BACKUP_DIR}/{video_id}.jpg"], check=False)

    thumb_set = False
    order = [active_idx] + [i for i in range(len(clients)) if i != active_idx]
    for idx in order:
        tname, yt = clients[idx]
        try:
            yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg")).execute()
            thumb_set = True
            print(f"[Thumbnail] Set custom v2 thumbnail via {tname}", flush=True)
            break
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            if "uploadRateLimitExceeded" in str(he):
                print(f"[Thumbnail] Rolling 24h cap reached; queuing {video_id} priority 1.", flush=True)
                break
            raise
    sync_thumbnail_queues(video_id, title, applied=thumb_set)

    pl_id = ensure_playlist(clients, meta.get("playlist_title", ""), meta.get("series_name_ta", ""))
    add_video_to_playlist(clients, pl_id, video_id)

    es_script = Path("/home/shishyan/GuruKulaDesam_Local/set_gkd_endscreen_cdp.py")
    es_done = False
    if es_script.exists() and _cdp_is_alive():
        shot = meta_path.parent / "work_stickman_v4" / "endscreen_verified.png"
        res = subprocess.run([sys.executable, str(es_script), f"--video-id={video_id}", f"--screenshot-out={shot}", "--sd-timeout=180"], check=False)
        es_done = (res.returncode == 0)

    rec = {
        "video_id": video_id,
        "youtube_url": yt_url,
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "channel_id": EXPECTED_CHANNEL_ID,
        "series_key": meta.get("series_key"),
        "date": meta.get("date"),
        "title": title,
        "privacyStatus": privacy,
        "publishAt": publish_at_utc or None,
        "playlist_id": pl_id,
        "thumbnail_set": thumb_set,
        "endscreen_set": es_done,
        "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    pub_json.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    return rec


def publish_from_drive(date_str: str) -> list[dict]:
    results = []
    tmp_root = Path("/tmp/gkd_daily_series_cloud_dl")
    tmp_root.mkdir(parents=True, exist_ok=True)
    for skey, remote_base in SERIES_DRIVE_FOLDERS.items():
        list_res = subprocess.run(["rclone", "lsf", "--dirs-only", remote_base], capture_output=True, text=True)
        if list_res.returncode != 0:
            continue
        matching = [d.strip("/") for d in list_res.stdout.splitlines() if d.strip("/").startswith(date_str)]
        if not matching:
            continue
        folder = matching[0]
        local_dir = tmp_root / skey / folder
        subprocess.run(["rclone", "copy", f"{remote_base}/{folder}", str(local_dir)], check=True)
        metas = list(local_dir.glob("*_youtube_metadata.json"))
        mp4s = [p for p in local_dir.glob("*_Master.mp4")]
        thumbs = list(local_dir.glob("*_Thumbnail_v2.jpg"))
        if not (metas and mp4s and thumbs):
            print(f"[Cloud Skip] Incomplete bundle in {remote_base}/{folder}", flush=True)
            continue
        pub_json = metas[0].with_suffix(".published.json")
        if pub_json.exists() and json.loads(pub_json.read_text()).get("video_id"):
            continue
        rec = publish_single_episode(mp4s[0], thumbs[0], metas[0], privacy_override="public")
        subprocess.run(["rclone", "copyto", str(pub_json), f"{remote_base}/{folder}/{pub_json.name}"], check=False)
        results.append(rec)
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="")
    ap.add_argument("--thumb", default="")
    ap.add_argument("--meta-json", default="")
    ap.add_argument("--privacy", default=None)
    ap.add_argument("--publish-at", default=None)
    ap.add_argument("--from-drive", action="store_true")
    ap.add_argument("--date", default=datetime.datetime.now(IST).strftime("%Y-%m-%d"))
    args = ap.parse_args()

    if args.from_drive:
        publish_from_drive(args.date)
        return

    assert args.video and args.thumb and args.meta_json
    publish_single_episode(
        Path(args.video),
        Path(args.thumb),
        Path(args.meta_json),
        privacy_override=args.privacy,
        publish_at_override=args.publish_at,
    )


if __name__ == "__main__":
    main()

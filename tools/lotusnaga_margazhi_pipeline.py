#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
@lotusnaga (Thamarai Nagarajan — UCYBmbzfDMh2xmV5Z-Ms59AQ)
30-Day Margazhi Publisher & Autonomous Cloud Scheduler
======================================================
Publishes and schedules the complete 60-episode Margazhi devotional series:
  - Thiruppavai 01–30 (2026-12-16 .. 2027-01-14 @ 05:00 IST)
  - Thiruvembavai 01–20 (2026-12-16 .. 2027-01-04 @ 05:30 IST)
  - Thiruppalliyezhuchchi 01–10 (2027-01-05 .. 2027-01-14 @ 05:30 IST, with Ep 01 pilot ready now)

Voice & Model Invariant:
  - Strictly ElevenLabs `Lotus` (`chBM3yDFjv5lOWh6yX2D` PVC, fallback `afG28uTUsQ1e3MwHwQln`)
  - Strictly `eleven_v4` model (stability=0.50, similarity_boost=0.75, 1.0x)
  - Mixed with 4 studio stems (`Intro.wav`, `Interlude.wav`, `Background.wav`, `Outro.wav`) @ -14 LUFS
  - Colab GPU Whisper alignment + Remotion 1080p30 + 3.0s muted random logo intro crossfade
  - Native YouTube Data API v3 upload + `publishAt` future scheduling + v2 Movie-Poster Thumbnails + Playlists
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import urllib.request
import wave
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gkd_logo_intro import prepend_random_logo_intro  # noqa: E402
from publish_gkd_daily_series_video import assert_zero_promo_cta  # noqa: E402

EXPECTED_CHANNEL_ID = "UCYBmbzfDMh2xmV5Z-Ms59AQ"  # @lotusnaga (Thamarai Nagarajan)
EXPECTED_HANDLE = "@lotusnaga"
GKD_CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"  # @guru-kula-desam
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

VOICE_NAME = "Lotus"
VOICE_ID = os.environ.get("LOTUS_VOICE_ID", "chBM3yDFjv5lOWh6yX2D")  # Lotus (Tamil Female PVC)
FALLBACK_LOTUS_VOICE_ID = "afG28uTUsQ1e3MwHwQln"  # Lotus on primary account
GEN1_MODEL_ID = os.environ.get("LOTUS_MODEL_ID", "eleven_v4")  # Native eleven_v4 on Lotus PVC

CREDS_DIR = REPO_ROOT / "data" / "credentials"
DRIVE_CREDS_DIR = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials")
DATA_DIR = REPO_ROOT / "data" / "lotusnaga_margazhi"
REGISTRY_PATH = REPO_ROOT / "production" / "lotusnaga_margazhi_published_registry.json"

LOCAL_TDL_ASSETS = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life")
STUDIO_DIR = Path(os.environ.get("TAMIL_LYRIC_STUDIO_DIR") or "/home/shishyan/GitHub/tamil-lyric-studio")

PLAYLISTS = {
    "thiruppavai": {
        "title": "திருப்பாவை 30 பாசுரங்கள் • மார்கழி சிறப்பு (Thiruppavai)",
        "description": "ஆண்டாள் நாச்சியார் அருளிய திருப்பாவை 30 பாசுரங்களும் 2-வரி எளிய பேச்சுத் தமிழ் விளக்கமும் — @guru-kula-desam",
        "slot_ist": (20, 0),
    },
    "thiruvembavai": {
        "title": "திருவெம்பாவை 20 பாடல்கள் • மார்கழி சிறப்பு (Thiruvembavai)",
        "description": "மாணிக்கவாசகர் அருளிய திருவாசகம் திருவெம்பாவை 20 பாடல்களும் 2-வரி எளிய பேச்சுத் தமிழ் விளக்கமும் — @guru-kula-desam",
        "slot_ist": (20, 0),
    },
    "thiruppalliyezhuchchi": {
        "title": "திருப்பள்ளியெழுச்சி 10 பாடல்கள் • மார்கழி சிறப்பு (Thiruppalliyezhuchchi)",
        "description": "மாணிக்கவாசகர் அருளிய திருவாசகம் திருப்பள்ளியெழுச்சி 10 பாடல்களும் 2-வரி எளிய பேச்சுத் தமிழ் விளக்கமும் — @guru-kula-desam",
        "slot_ist": (20, 0),
    },
}


class QuotaExhaustedError(RuntimeError):
    """Raised when all OAuth tokens for the target channel hit quotaExceeded."""

PILOT_EPISODES = [
    {
        "key": "thiruppavai_01",
        "series": "thiruppavai",
        "day": 1,
        "date": "2026-12-16",
        "title": "மார்கழி நாள் 01 | திருப்பாவை: மார்கழித் திங்கள் — பாசுரமும் எளிய பொருளும் | @lotusnaga",
        "badge_ta": "திருப்பாவை 01",
        "main_ta": "மார்கழித் திங்கள்",
        "mp4": LOCAL_TDL_ASSETS / "Thiruppavai_30_Days_Videos" / "Day_01_Thiruppavai_01_Margazhi_Thingal" / "Day_01_Thiruppavai_01_Margazhi_Thingal_Master.mp4",
        "thumb": LOCAL_TDL_ASSETS / "Thiruppavai_30_Days_Videos" / "Day_01_Thiruppavai_01_Margazhi_Thingal" / "Day_01_Thiruppavai_01_Margazhi_Thingal_Thumbnail_v2.jpg",
        "gdrive_dir": "gdrive:GuruKulaDesam/Assets/tamil-daily-life/Thiruppavai_30_Days_Videos/Day_01_Thiruppavai_01_Margazhi_Thingal",
        "tags": ["Thiruppavai", "Margazhi", "Andal", "திருப்பாவை", "மார்கழி", "மார்கழித் திங்கள்", "lotusnaga", "Thamarai Nagarajan", "Tamil Devotional"],
    },
    {
        "key": "thiruvembavai_01",
        "series": "thiruvembavai",
        "day": 1,
        "date": "2026-12-16",
        "title": "மார்கழி நாள் 01 | திருவெம்பாவை 01: ஆதியும் அந்தமும் — பாடலும் எளிய பொருளும் | @lotusnaga",
        "badge_ta": "திருவெம்பாவை 01",
        "main_ta": "ஆதியும் அந்தமும்",
        "mp4": LOCAL_TDL_ASSETS / "Thiruvembavai_Thiruppalliyezhuchchi_Videos" / "Day_01_Thiruvembavai_01_Aadhiyum_Andhamum" / "Day_01_Thiruvembavai_01_Aadhiyum_Andhamum_Master.mp4",
        "thumb": LOCAL_TDL_ASSETS / "Thiruvembavai_Thiruppalliyezhuchchi_Videos" / "Day_01_Thiruvembavai_01_Aadhiyum_Andhamum" / "Day_01_Thiruvembavai_01_Aadhiyum_Andhamum_Thumbnail_v2.jpg",
        "gdrive_dir": "gdrive:GuruKulaDesam/Assets/tamil-daily-life/Thiruvembavai_Thiruppalliyezhuchchi_Videos/Day_01_Thiruvembavai_01_Aadhiyum_Andhamum",
        "tags": ["Thiruvembavai", "Thiruvasagam", "Margazhi", "திருவெம்பாவை", "ஆதியும் அந்தமும்", "சிவபெருமான்", "lotusnaga", "Thamarai Nagarajan", "Tamil Devotional"],
    },
    {
        "key": "thiruppalliyezhuchchi_01",
        "series": "thiruppalliyezhuchchi",
        "day": 21,
        "date": "2027-01-05",
        "title": "திருப்பள்ளியெழுச்சி 01: போற்றி என் வாழ்முதலாகிய பொருளே — பாடலும் எளிய பொருளும் | @lotusnaga",
        "badge_ta": "திருப்பள்ளியெழுச்சி 01",
        "main_ta": "போற்றி என் வாழ்முதலே",
        "mp4": LOCAL_TDL_ASSETS / "Thiruvembavai_Thiruppalliyezhuchchi_Videos" / "Day_21_Thiruppalliyezhuchchi_01_Potri_En_Vaazhmudhalaagiya" / "Day_21_Thiruppalliyezhuchchi_01_Potri_En_Vaazhmudhalaagiya_Master.mp4",
        "thumb": LOCAL_TDL_ASSETS / "Thiruvembavai_Thiruppalliyezhuchchi_Videos" / "Day_21_Thiruppalliyezhuchchi_01_Potri_En_Vaazhmudhalaagiya" / "Day_21_Thiruppalliyezhuchchi_01_Potri_En_Vaazhmudhalaagiya_Thumbnail_v2.jpg",
        "gdrive_dir": "gdrive:GuruKulaDesam/Assets/tamil-daily-life/Thiruvembavai_Thiruppalliyezhuchchi_Videos/Day_21_Thiruppalliyezhuchchi_01_Potri_En_Vaazhmudhalaagiya",
        "tags": ["Thiruppalliyezhuchchi", "Thiruvasagam", "Margazhi", "திருப்பள்ளியெழுச்சி", "போற்றி என் வாழ்முதலாகிய பொருளே", "lotusnaga", "Thamarai Nagarajan", "Tamil Devotional"],
    },
]


def load_registry() -> dict[str, Any]:
    if REGISTRY_PATH.exists():
        try:
            return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"channel_id": EXPECTED_CHANNEL_ID, "handle": EXPECTED_HANDLE, "published": {}}


def save_registry(reg: dict[str, Any]) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    reg["updated_at_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    REGISTRY_PATH.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load_channel_clients(
    candidates: list[Path],
    expected_channel_id: str,
    label: str,
    allow_empty: bool = False,
) -> list[tuple[str, Any]]:
    clients: list[tuple[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()
    for p in candidates:
        if not p.exists():
            continue
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            rt = raw.get("refresh_token", str(p))
            cid_prefix = (raw.get("client_id") or "").split("-")[0]
            dedup_key = (cid_prefix, rt)
            if dedup_key in seen_keys:
                continue
            creds = Credentials.from_authorized_user_file(str(p))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                p.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if items and items[0]["id"] == expected_channel_id:
                seen_keys.add(dedup_key)
                clients.append((p.name, yt))
                print(f"[Auth {label}] Verified {p.name} ({cid_prefix}) -> {items[0]['snippet']['title']} ({items[0]['id']})", flush=True)
            elif items:
                print(f"[Auth Skip] {p.name} belongs to {items[0]['id']} ({items[0]['snippet']['title']}), expected {expected_channel_id}", flush=True)
        except Exception as exc:
            print(f"[Auth Skip] {p.name}: {str(exc)[:140]}", flush=True)
    if not clients and not allow_empty:
        raise RuntimeError(
            f"No valid OAuth token found for {label} ({expected_channel_id})."
        )
    return clients


def get_lotusnaga_clients(allow_empty: bool = False) -> list[tuple[str, Any]]:
    candidates = [
        CREDS_DIR / "token_lotusnaga.json",
        CREDS_DIR / "token_lotusnaga_2.json",
        DRIVE_CREDS_DIR / "token_lotusnaga.json",
        DRIVE_CREDS_DIR / "token_lotusnaga_2.json",
    ]
    if (DRIVE_CREDS_DIR / "tokens_lotusnaga").is_dir():
        candidates.extend(sorted((DRIVE_CREDS_DIR / "tokens_lotusnaga").glob("*.json")))
    if (CREDS_DIR / "tokens_lotusnaga").is_dir():
        candidates.extend(sorted((CREDS_DIR / "tokens_lotusnaga").glob("*.json")))
    return _load_channel_clients(candidates, EXPECTED_CHANNEL_ID, EXPECTED_HANDLE, allow_empty=allow_empty)


def get_gkd_clients(allow_empty: bool = False) -> list[tuple[str, Any]]:
    candidates = [
        CREDS_DIR / "token_gurukuladesam_flagship.json",
        CREDS_DIR / "token_gurukuladesam_flagship_2.json",
        CREDS_DIR / "token_gurukuladesam_flagship_3.json",
        CREDS_DIR / "token_gkd_839236964216.json",
        CREDS_DIR / "tokens" / "token_472322435541.json",
        CREDS_DIR / "token_472322435541.json",
        CREDS_DIR / "token_gkd_942198183044.json",
        DRIVE_CREDS_DIR / "tokens" / "token_472322435541.json",
        DRIVE_CREDS_DIR / "token.json",
    ]
    return _load_channel_clients(candidates, GKD_CHANNEL_ID, "@guru-kula-desam", allow_empty=allow_empty)


def ensure_playlist(clients: list[tuple[str, Any]], playlist_title: str, description: str) -> str | None:
    if not playlist_title:
        return None
    for _, yt in clients:
        try:
            req = yt.playlists().list(part="snippet", mine=True, maxResults=50)
            while req is not None:
                resp = req.execute(num_retries=3)
                for it in resp.get("items", []):
                    if it["snippet"]["title"].strip() == playlist_title.strip():
                        return it["id"]
                req = yt.playlists().list_next(req, resp)
            created = yt.playlists().insert(
                part="snippet,status",
                body={
                    "snippet": {"title": playlist_title.strip(), "description": description.strip()[:500], "defaultLanguage": "ta"},
                    "status": {"privacyStatus": "public"},
                },
            ).execute(num_retries=3)
            print(f"[Playlist] Created {created['id']}: {playlist_title}", flush=True)
            return created["id"]
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            print(f"[Playlist Warn] {he}", flush=True)
            return None
        except OSError as oe:
            print(f"[Playlist Warn] transient socket error: {oe}", flush=True)
            continue
    return None


def add_video_to_playlist(clients: list[tuple[str, Any]], playlist_id: str | None, video_id: str) -> bool:
    if not playlist_id:
        return False
    for _, yt in clients:
        try:
            yt.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {"kind": "youtube#video", "videoId": video_id},
                    }
                },
            ).execute(num_retries=3)
            print(f"[Playlist] Added {video_id} -> {playlist_id}", flush=True)
            return True
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            print(f"[Playlist Warn] {he}", flush=True)
            return False
        except OSError as oe:
            print(f"[Playlist Warn] transient socket error: {oe}", flush=True)
            continue
    return False


def build_clean_description(series: str, item: dict[str, Any]) -> str:
    raw_desc = item.get("yt_description") or ""
    raw_desc = (
        raw_desc.replace("தமிழர் பண்பாடு", "குரு குல தேசம்")
        .replace("@TamilDailyLife", "@guru-kula-desam")
        .replace("@lotusnaga", "@guru-kula-desam")
        .replace("TamilDailyLife", "GuruKulaDesam")
        .replace("TamilarPanbadu", "GuruKulaDesam")
        .replace("#lotusnaga", "#GuruKulaDesam")
    )
    if "#GuruKulaDesam" not in raw_desc:
        raw_desc = raw_desc.rstrip() + " #GuruKulaDesam #ThamaraiNagarajan"
    return raw_desc.strip()


def format_safe_yt_title(title: str) -> str:
    safe_title = " ".join(title.strip().split())
    if len(safe_title) > 98:
        for suffix in (
            " | குரு குல தேசம் @guru-kula-desam",
            " | @guru-kula-desam",
            " | தமிழர் பண்பாடு @TamilDailyLife",
            " | @lotusnaga",
        ):
            if safe_title.endswith(suffix):
                safe_title = safe_title[: -len(suffix)].strip()
                break
    if len(safe_title) > 98:
        safe_title = (
            safe_title.replace(" — பாடலும் எளிய பொருளும்", " — எளிய பொருள்")
            .replace(" — பாசுரமும் எளிய பொருளும்", " — எளிய பொருள்")
        )
    if len(safe_title) > 98:
        trimmed = safe_title[:98].rsplit(" ", 1)[0].strip()
        safe_title = trimmed if len(trimmed) >= 25 else safe_title[:98].strip()
    return safe_title


def upload_and_schedule_video(
    clients: list[tuple[str, Any]],
    mp4_path: Path,
    thumb_path: Path,
    title: str,
    description: str,
    tags: list[str],
    playlist_key: str | None,
    publish_at_ist: str | None = None,
    channel_id: str = EXPECTED_CHANNEL_ID,
) -> dict[str, Any]:
    assert mp4_path.exists(), f"Missing MP4: {mp4_path}"
    assert thumb_path.exists() and thumb_path.stat().st_size < 2_000_000, f"Invalid thumb: {thumb_path}"
    safe_title = format_safe_yt_title(title)
    assert_zero_promo_cta(safe_title, description)

    prepend_random_logo_intro(mp4_path)

    publish_at_utc = None
    privacy = "public"
    if publish_at_ist:
        dt_sched = datetime.datetime.fromisoformat(publish_at_ist)
        if dt_sched.tzinfo is None:
            dt_sched = dt_sched.replace(tzinfo=IST)
        if dt_sched.astimezone(datetime.timezone.utc) > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5):
            publish_at_utc = dt_sched.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            privacy = "private"

    status_body: dict[str, Any] = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": True,
    }
    if publish_at_utc:
        status_body["publishAt"] = publish_at_utc

    body = {
        "snippet": {
            "title": safe_title,
            "description": description,
            "tags": tags[:20],
            "categoryId": "22",
            "defaultLanguage": "ta",
            "defaultAudioLanguage": "ta",
        },
        "status": status_body,
    }

    print(f"[Upload @lotusnaga] {mp4_path.name} ({mp4_path.stat().st_size/(1024*1024):.1f} MB) | privacy={privacy} | publishAt={publish_at_utc or 'NOW'}", flush=True)
    video_id = None
    active_idx = 0
    saw_quota_err = False
    for idx, (tname, yt) in enumerate(clients):
        media = MediaFileUpload(str(mp4_path), chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        last_pct = -1
        quota_rot = False
        while resp is None:
            chunk_err: Exception | None = None
            for attempt in range(1, 5):
                try:
                    status, resp = req.next_chunk()
                    chunk_err = None
                    break
                except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError) as net_exc:
                    chunk_err = net_exc
                    print(f"  [Retry {tname}] transient socket error ({attempt}/4): {net_exc}", flush=True)
                    time.sleep(2 ** attempt)
                except HttpError as he:
                    if he.resp.status in (500, 502, 503, 504):
                        chunk_err = he
                        print(f"  [Retry {tname}] HTTP {he.resp.status} ({attempt}/4)", flush=True)
                        time.sleep(2 ** attempt)
                        continue
                    if "quotaExceeded" in str(he):
                        quota_rot = True
                        saw_quota_err = True
                        chunk_err = None
                        break
                    raise
            if chunk_err is not None:
                raise chunk_err
            if quota_rot:
                break
            if status:
                pct = int(status.progress() * 100)
                if pct >= last_pct + 20 or pct == 100:
                    print(f"  [Progress {tname}] {pct}%", flush=True)
                    last_pct = pct
        if resp and resp.get("id"):
            video_id = resp["id"]
            active_idx = idx
            break
        if not quota_rot:
            break
    if not video_id:
        if saw_quota_err:
            raise QuotaExhaustedError(f"QUOTA_EXCEEDED_ALL_TOKENS for {mp4_path.name}")
        raise RuntimeError(f"Failed upload for {mp4_path.name} across all OAuth tokens")

    yt_url = f"https://youtu.be/{video_id}"
    print(f"[Published] {video_id} -> {yt_url}", flush=True)

    thumb_set = False
    order = [active_idx] + [i for i in range(len(clients)) if i != active_idx]
    for idx in order:
        tname, yt = clients[idx]
        try:
            yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg")).execute(num_retries=3)
            thumb_set = True
            print(f"[Thumbnail] Uploaded v2 poster via {tname}", flush=True)
            break
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            print(f"[Thumbnail Warn {tname}] {he}", flush=True)
            break
        except OSError as oe:
            print(f"[Thumbnail Warn {tname}] transient socket error: {oe}", flush=True)
            continue

    pl_id = None
    if playlist_key and playlist_key in PLAYLISTS:
        pl_cfg = PLAYLISTS[playlist_key]
        pl_id = ensure_playlist(clients, pl_cfg["title"], pl_cfg["description"])
        add_video_to_playlist(clients, pl_id, video_id)

    return {
        "video_id": video_id,
        "youtube_url": yt_url,
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "channel_id": channel_id,
        "title": safe_title,
        "privacyStatus": privacy,
        "publishAt": publish_at_utc,
        "playlist_id": pl_id,
        "thumbnail_set": thumb_set,
        "uploaded_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def _one_day_prior_ist(date_str: str, hour: int, minute: int) -> str:
    d = datetime.date.fromisoformat(date_str) - datetime.timedelta(days=1)
    return f"{d.isoformat()}T{hour:02d}:{minute:02d}:00+05:30"


def load_all_60_catalog() -> list[dict[str, Any]]:
    tp_items = json.loads((DATA_DIR / "Thiruppavai_30_Days_Manifest.json").read_text(encoding="utf-8"))
    tv_items = json.loads((DATA_DIR / "Thiruvembavai_Thiruppalliyezhuchchi_30_Days_Manifest.json").read_text(encoding="utf-8"))
    catalog: list[dict[str, Any]] = []
    for it in tp_items:
        d = int(it["day"])
        catalog.append({
            **it,
            "key": f"thiruppavai_{d:02d}",
            "series": "thiruppavai",
            "verse_num": d,
            "badge_ta": f"திருப்பாவை {d:02d}",
            "publish_at_ist": _one_day_prior_ist(it["date"], 20, 0),
        })
    for it in tv_items:
        sec_en = it.get("section_en", "")
        vnum = int(it["verse_num"])
        if sec_en == "Thiruvembavai":
            catalog.append({
                **it,
                "key": f"thiruvembavai_{vnum:02d}",
                "series": "thiruvembavai",
                "badge_ta": f"திருவெம்பாவை {vnum:02d}",
                "publish_at_ist": _one_day_prior_ist(it["date"], 20, 0),
            })
        else:
            catalog.append({
                **it,
                "key": f"thiruppalliyezhuchchi_{vnum:02d}",
                "series": "thiruppalliyezhuchchi",
                "badge_ta": f"திருப்பள்ளியெழுச்சி {vnum:02d}",
                "publish_at_ist": _one_day_prior_ist(it["date"], 20, 0),
            })
    return catalog


def publish_pilots(schedule_pilots: bool = False) -> list[dict[str, Any]]:
    reg = load_registry()
    clients = get_lotusnaga_clients()
    catalog_by_key = {x["key"]: x for x in load_all_60_catalog()}
    results = []

    for p in PILOT_EPISODES:
        key = p["key"]
        if key in reg.get("published", {}):
            print(f"[Skip] {key} already published: {reg['published'][key]['youtube_url']}")
            results.append(reg["published"][key])
            continue

        mp4 = p["mp4"]
        thumb = p["thumb"]
        if not mp4.exists() or not thumb.exists():
            tmp_dir = Path(f"/tmp/lotusnaga_pilot_{key}")
            tmp_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run(["rclone", "copyto", f"{p['gdrive_dir']}/{mp4.name}", str(tmp_dir / mp4.name)], check=True)
            subprocess.run(["rclone", "copyto", f"{p['gdrive_dir']}/{thumb.name}", str(tmp_dir / thumb.name)], check=True)
            mp4 = tmp_dir / mp4.name
            thumb = tmp_dir / thumb.name

        cat_item = catalog_by_key[key]
        desc = build_clean_description(p["series"], cat_item)
        pub_at = cat_item["publish_at_ist"] if schedule_pilots else None
        rec = upload_and_schedule_video(
            clients=clients,
            mp4_path=mp4,
            thumb_path=thumb,
            title=p["title"],
            description=desc,
            tags=p["tags"],
            playlist_key=p["series"],
            publish_at_ist=pub_at,
        )
        rec["key"] = key
        rec["series"] = p["series"]
        rec["date"] = p["date"]
        reg.setdefault("published", {})[key] = rec
        save_registry(reg)
        results.append(rec)
    return results


def render_v2_poster_from_bg(hero_jpg: Path, dst_jpg: Path, badge_ta: str, title_ta: str) -> Path:
    w, h = 1920, 1080
    bg = ImageOps.fit(Image.open(hero_jpg).convert("RGB"), (w, h), method=Image.Resampling.LANCZOS, centering=(0.55, 0.42))
    bg = ImageEnhance.Color(bg).enhance(1.16)
    bg = ImageEnhance.Contrast(bg).enhance(1.10)
    canvas = bg.convert("RGBA")
    vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vdraw = ImageDraw.Draw(vignette)
    for x in range(0, 1120):
        t = max(0.0, 1.0 - (x / 1120.0))
        vdraw.line([(x, 0), (x, h)], fill=(12, 8, 22, int(round(235 * (t ** 1.15)))))
    canvas = Image.alpha_composite(canvas, vignette)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_dir = REPO_ROOT / "data" / "fonts"
    black_ttf = str(font_dir / "NotoSansTamil-Black.ttf")
    bold_ttf = str(font_dir / "NotoSansTamil-Bold.ttf")
    if not Path(black_ttf).exists():
        black_ttf = "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf"
    if not Path(bold_ttf).exists():
        bold_ttf = black_ttf
    layout = ImageFont.Layout.RAQM if hasattr(ImageFont, "Layout") else 0
    f_pill = ImageFont.truetype(bold_ttf, 44, layout_engine=layout)
    f_title = ImageFont.truetype(black_ttf, 92, layout_engine=layout)

    px, py = 72, 72
    pbox = draw.textbbox((0, 0), badge_ta, font=f_pill)
    pw = (pbox[2] - pbox[0]) + 56
    draw.rounded_rectangle([px, py, px + pw, py + 78], radius=39, fill=(14, 18, 42, 240), outline=(251, 191, 36, 255), width=4)
    draw.text((px + 28, py + 13), badge_ta, font=f_pill, fill=(253, 224, 71, 255))

    words = title_ta.strip().split()
    lines, cur = [], ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        bx = draw.textbbox((0, 0), trial, font=f_title)
        if (bx[2] - bx[0]) <= 860 or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
            if len(lines) >= 3:
                break
    if cur and len(lines) < 3:
        lines.append(cur)

    y0, line_h = 270, 134
    banner_h = max(240, len(lines) * line_h + 70)
    draw.rounded_rectangle([56, y0 - 28, 990, y0 - 28 + banner_h], radius=28, fill=(102, 16, 30, 215), outline=(245, 184, 46, 230), width=4)
    y = y0 + 10
    for ln in lines:
        for d in range(8, 0, -1):
            draw.text((84 + d, y + d), ln, font=f_title, fill=(38, 20, 4, 240))
        draw.text((82, y - 2), ln, font=f_title, fill=(255, 248, 210, 255))
        draw.text((84, y), ln, font=f_title, fill=(251, 198, 56, 255))
        y += line_h

    out_rgb = Image.alpha_composite(canvas, overlay).convert("RGB")
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in (91, 84, 76):
        out_rgb.save(dst_jpg, "JPEG", quality=q, optimize=True)
        if dst_jpg.stat().st_size < 1_900_000:
            break
    return dst_jpg


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--publish-pilots", action="store_true", help="Publish the 3 ready Day-01 pilot videos immediately as public on @lotusnaga")
    ap.add_argument("--schedule-pilots", action="store_true", help="Schedule the 3 ready pilot videos on their Margazhi dates instead of immediate public")
    ap.add_argument("--check-auth", action="store_true", help="Verify @lotusnaga OAuth token")
    args = ap.parse_args()

    if args.check_auth:
        get_lotusnaga_clients()
        return 0
    if args.publish_pilots or args.schedule_pilots:
        recs = publish_pilots(schedule_pilots=args.schedule_pilots)
        print("PILOTS_DONE:", json.dumps(recs, ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

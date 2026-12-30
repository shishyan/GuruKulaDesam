#!/usr/bin/env python3
"""
Cloud-stateless GitHub Actions publisher & scheduler for @ishaanway (UCKU60LJk_6MO_ncoYogY5Ug).
Pulls scripts JSON, schedule_state.json, and finished 2-3 min Hybrid #2+#7 Dark-Theme MP4s
from gdrive:ishaanway/, uploads up to 5 new videos/run (1 Short/day @ 4:00 PM IST / 10:30 UTC),
and persists schedule_state.json right back to Google Drive.
"""
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

TOKEN_FILE = Path(os.environ.get("ISHAANWAY_TOKEN_FILE", "/tmp/token_isaanway.json"))
RCLONE_CONF = Path(os.environ.get("RCLONE_CONF_FILE", "/tmp/rclone.conf"))
EXPECTED_CHANNEL_ID = "UCKU60LJk_6MO_ncoYogY5Ug"

GDRIVE_VIDEOS = "gdrive:ishaanway/videos/series_108_2to3min"
GDRIVE_SCRIPTS = "gdrive:ishaanway/scripts_108_2to3min/in_this_town_108_full_2to3min_scripts.json"
GDRIVE_STATE = "gdrive:ishaanway/scripts_108_2to3min/factory/schedule_state.json"

LOCAL_SCRIPTS = Path("/tmp/ishaanway_108_scripts.json")
LOCAL_STATE = Path("/tmp/ishaanway_108_schedule_state.json")

START_DATE_UTC = datetime(2026, 12, 31, 10, 30, 0, tzinfo=timezone.utc)  # 4:00 PM IST
MAX_UPLOADS_PER_RUN = 5
SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

def rclone(args, check=True, capture=False):
    return subprocess.run(
        ["rclone", "--config", str(RCLONE_CONF)] + args,
        check=check, text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )

def load_state():
    rclone(["copyto", GDRIVE_STATE, str(LOCAL_STATE)], check=False)
    if LOCAL_STATE.exists() and LOCAL_STATE.stat().st_size > 2:
        try:
            return json.loads(LOCAL_STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"scheduled": {}, "errors": {}}

def save_state(st):
    LOCAL_STATE.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")
    rclone(["copyto", str(LOCAL_STATE), GDRIVE_STATE, "--drive-use-trash=false"])

def get_youtube():
    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        os.chmod(TOKEN_FILE, 0o600)
    return build("youtube", "v3", credentials=creds)

def make_title(ep):
    base = ep["youtube_title"].strip()
    suffix = " #shorts #roblox"
    if "#shorts" in base.lower():
        return base[:98]
    if len(base) + len(suffix) > 98:
        base = base[: 98 - len(suffix)].rstrip()
    return f"{base}{suffix}"

def make_tags(ep):
    raw = [t.strip().lstrip("#") for t in ep.get("tags", "").split() if t.strip().startswith("#")]
    base = ["in this town", "roblox story", "ishaanway", "shorts", "funny story", "storytime"]
    seen, out = set(), []
    for t in base + raw:
        tl = t.lower()
        if tl not in seen:
            seen.add(tl)
            out.append(t)
    return out[:18]

def main():
    assert TOKEN_FILE.exists(), f"Missing {TOKEN_FILE}"
    assert RCLONE_CONF.exists(), f"Missing {RCLONE_CONF}"
    rclone(["copyto", GDRIVE_SCRIPTS, str(LOCAL_SCRIPTS)])
    scripts = {e["episode_number"]: e for e in json.loads(LOCAL_SCRIPTS.read_text(encoding="utf-8"))}
    state = load_state()
    scheduled = state["scheduled"]

    ls = rclone(["lsf", GDRIVE_VIDEOS, "--max-depth", "1"], capture=True)
    files = []
    for f in sorted(ls.stdout.splitlines()):
        m = re.match(r"ep(\d{3})_.*\.mp4$", f)
        if m:
            num = int(m.group(1))
            if f"{num:03d}" not in scheduled:
                files.append((num, f))

    if not files:
        print(f"[DONE] Scheduled={len(scheduled)}/108. No new unscheduled MP4s on Drive.", flush=True)
        return

    yt = get_youtube()
    ch = yt.channels().list(part="snippet", mine=True).execute()
    cid = ch["items"][0]["id"]
    assert cid == EXPECTED_CHANNEL_ID, f"Channel mismatch: {cid} != {EXPECTED_CHANNEL_ID}"

    now_utc = datetime.now(timezone.utc)
    if scheduled:
        last_iso = max(v["publishAt"] for v in scheduled.values())
        next_slot = datetime.fromisoformat(last_iso.replace("Z", "+00:00")) + timedelta(days=1)
    else:
        next_slot = START_DATE_UTC
    if next_slot <= now_utc + timedelta(minutes=20):
        next_slot = datetime(now_utc.year, now_utc.month, now_utc.day, 10, 30, 0, tzinfo=timezone.utc)
        if next_slot <= now_utc + timedelta(minutes=20):
            next_slot += timedelta(days=1)

    uploaded = 0
    for num, fname in files:
        if uploaded >= MAX_UPLOADS_PER_RUN:
            print(f"[CAP] Reached safe batch cap ({MAX_UPLOADS_PER_RUN}).", flush=True)
            break
        ep = scripts[num]
        stage = Path(f"/tmp/yt_{fname}")
        try:
            rclone(["copyto", f"{GDRIVE_VIDEOS}/{fname}", str(stage)])
            publish_iso = next_slot.strftime("%Y-%m-%dT%H:%M:%SZ")
            title = make_title(ep)
            desc = (
                f"{ep['title']} (Episode #{num:03d}/108)\n\n"
                f"Keyword Anchor: {ep['keyword_anchor']}\n"
                f"Drop your answer to the ending question in the comments!\n\n"
                f"{ep['tags']} #ishaanway #shorts"
            )
            body = {
                "snippet": {
                    "title": title, "description": desc, "tags": make_tags(ep),
                    "categoryId": "24", "defaultLanguage": "en", "defaultAudioLanguage": "en",
                },
                "status": {
                    "privacyStatus": "private",
                    "publishAt": publish_iso,
                    "selfDeclaredMadeForKids": False,
                },
            }
            print(f"[UPLOAD] Ep {num:03d} -> {publish_iso} | {title}", flush=True)
            media = MediaFileUpload(str(stage), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024)
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            vid = resp["id"]
            scheduled[f"{num:03d}"] = {
                "video_id": vid,
                "url": f"https://youtube.com/shorts/{vid}",
                "studio_url": f"https://studio.youtube.com/video/{vid}/edit",
                "publishAt": publish_iso,
                "title": title,
                "file": fname,
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
            }
            save_state(state)
            print(f"[OK] Ep {num:03d} -> https://youtube.com/shorts/{vid} ({publish_iso})", flush=True)
            next_slot += timedelta(days=1)
            uploaded += 1
        except HttpError as e:
            err = str(e)
            print(f"[ERROR] Ep {num:03d}: {err[:300]}", flush=True)
            state["errors"][f"{num:03d}"] = err[:300]
            save_state(state)
            if any(k in err for k in ("quotaExceeded", "uploadLimitExceeded", "exceeded the number of videos")):
                print("[STOP] Daily YouTube quota/upload limit hit; resuming next run.", flush=True)
                break
        finally:
            stage.unlink(missing_ok=True)

    print(f"[SUMMARY] Uploaded={uploaded} | Total scheduled={len(scheduled)}/108", flush=True)

if __name__ == "__main__":
    main()

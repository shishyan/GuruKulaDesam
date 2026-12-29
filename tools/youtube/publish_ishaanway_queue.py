#!/usr/bin/env python3
"""Automated YouTube Shorts publisher & scheduler for @ishaanway (UCKU60LJk_6MO_ncoYogY5Ug).

Designed to run in GitHub Actions every 4 hours:
- Enforces NO 'ep' / 'episode' prefix in any title.
- Pulls ready MP4s from Google Drive via rclone (gracefully skips episodes still rendering).
- Uploads & schedules pending episodes on @ishaanway using YouTube Data API v3 resumable upload.
- Gracefully exits 0 if YouTube's daily upload limit (uploadLimitExceeded) or API quota is active,
  so the next scheduled cron run automatically retries when the limit lifts.
- Persists state back to data/ishaanway_publish_queue.json.
"""
import json
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
QUEUE_PATH = Path(__file__).resolve().parent / "ishaanway_publish_queue.json"
TOKEN_PATH = Path(os.environ.get("ISHAANWAY_TOKEN_FILE", "/tmp/token_ishaanway.json"))
MAX_PER_RUN = int(os.environ.get("MAX_PER_RUN", "3"))
RCLONE_REMOTES = [
    os.environ.get("ISHAANWAY_DRIVE_DIR", "gdrive:GuruKulaDesam/ishaanway/videos"),
    "gdrive:GitHub/in-this-town-3d/out",
]
FORBIDDEN_TITLE_RE = re.compile(r"\bep\s*\d+\b|\bepisode\b", re.IGNORECASE)


def refresh_access_token(token_data: dict) -> str:
    payload = urllib.parse.urlencode({
        "client_id": token_data["client_id"],
        "client_secret": token_data["client_secret"],
        "refresh_token": token_data["refresh_token"],
        "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request(
        token_data.get("token_uri", "https://oauth2.googleapis.com/token"),
        data=payload,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))["access_token"]


def yt_get(access_token: str, endpoint: str, params: dict) -> dict:
    url = f"https://www.googleapis.com/youtube/v3/{endpoint}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {access_token}"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_existing_channel_titles(access_token: str, expected_channel_id: str) -> set[str]:
    ch = yt_get(access_token, "channels", {"part": "id,contentDetails,snippet", "mine": "true"})
    items = ch.get("items", [])
    if not items:
        raise RuntimeError("OAuth token has no associated YouTube channel.")
    actual_id = items[0]["id"]
    if actual_id != expected_channel_id:
        raise RuntimeError(
            f"Safety abort: token belongs to channel {actual_id} ({items[0]['snippet']['title']}), "
            f"expected @ishaanway ({expected_channel_id})."
        )
    uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    titles = set()
    page_token = None
    while True:
        params = {"part": "snippet", "playlistId": uploads_pl, "maxResults": 50}
        if page_token:
            params["pageToken"] = page_token
        res = yt_get(access_token, "playlistItems", params)
        for it in res.get("items", []):
            titles.add(it["snippet"]["title"].strip().lower())
        page_token = res.get("nextPageToken")
        if not page_token:
            break
    return titles


def download_from_drive(filename: str, dest_dir: Path) -> Path | None:
    dest_file = dest_dir / filename
    for remote in RCLONE_REMOTES:
        src = f"{remote}/{filename}"
        res = subprocess.run(
            ["rclone", "copyto", src, str(dest_file)],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and dest_file.exists() and dest_file.stat().st_size > 100_000:
            print(f"Downloaded {src} ({dest_file.stat().st_size / (1024*1024):.1f} MiB)")
            return dest_file
    return None


def compute_next_publish_at(queue: dict) -> str:
    policy = queue.get("schedule_policy", {})
    cadence_h = int(policy.get("cadence_hours", 24))
    pub_h = int(policy.get("publish_hour_utc", 11))
    pub_m = int(policy.get("publish_minute_utc", 30))

    now = datetime.now(timezone.utc)
    latest = None
    for ep in queue["episodes"]:
        pa = ep.get("publish_at")
        if pa:
            try:
                dt = datetime.fromisoformat(pa.replace("Z", "+00:00"))
                if latest is None or dt > latest:
                    latest = dt
            except ValueError:
                pass

    if latest is not None and latest > now:
        candidate = latest + timedelta(hours=cadence_h)
    else:
        candidate = now.replace(hour=pub_h, minute=pub_m, second=0, microsecond=0)
        if candidate <= now + timedelta(minutes=30):
            candidate += timedelta(days=1)

    return candidate.strftime("%Y-%m-%dT%H:%M:%SZ")


def upload_video_resumable(access_token: str, mp4_path: Path, ep: dict, publish_at: str) -> str:
    title = ep["title"].strip()
    if FORBIDDEN_TITLE_RE.search(title):
        raise ValueError(f"Title violates no-'ep' rule: {title!r}")

    metadata = {
        "snippet": {
            "title": title,
            "description": ep["description"],
            "tags": ep.get("tags", []),
            "categoryId": str(ep.get("category_id", "24")),
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": publish_at,
            "selfDeclaredMadeForKids": bool(ep.get("made_for_kids", False)),
        },
    }

    init_url = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
    meta_bytes = json.dumps(metadata).encode("utf-8")
    file_size = mp4_path.stat().st_size

    init_req = urllib.request.Request(
        init_url,
        data=meta_bytes,
        method="POST",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(file_size),
            "X-Upload-Content-Type": "video/mp4",
        },
    )
    with urllib.request.urlopen(init_req, timeout=60) as resp:
        upload_url = resp.headers["Location"]

    video_bytes = mp4_path.read_bytes()
    put_req = urllib.request.Request(
        upload_url,
        data=video_bytes,
        method="PUT",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Length": str(file_size),
            "Content-Type": "video/mp4",
        },
    )
    with urllib.request.urlopen(put_req, timeout=300) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return res["id"]


def main() -> int:
    queue = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
    pending = [ep for ep in queue["episodes"] if ep.get("status") == "pending"]
    if not pending:
        print("All episodes in ishaanway_publish_queue.json are already published/scheduled.")
        return 0

    if not TOKEN_PATH.exists():
        raise RuntimeError(f"Missing YouTube OAuth token file at {TOKEN_PATH}")

    token_data = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))
    access_token = refresh_access_token(token_data)
    existing_titles = get_existing_channel_titles(access_token, queue["channel_id"])

    uploaded_count = 0
    changed = False

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for ep in pending:
            if uploaded_count >= MAX_PER_RUN:
                break

            title = ep["title"].strip()
            if FORBIDDEN_TITLE_RE.search(title):
                raise ValueError(f"Forbidden 'ep' token found in queue title: {title!r}")

            if title.lower() in existing_titles:
                print(f"[SKIP] Already on channel: {title}")
                ep["status"] = "published"
                changed = True
                continue

            mp4_path = download_from_drive(ep["filename"], tmp_dir)
            if not mp4_path:
                print(f"[WAIT] {ep['filename']} not found on Drive yet (still rendering). Skipping for now.")
                continue

            publish_at = compute_next_publish_at(queue)
            print(f"[UPLOAD] {ep['filename']} -> '{title}' (scheduled for {publish_at})")
            try:
                vid = upload_video_resumable(access_token, mp4_path, ep, publish_at)
                ep["status"] = "scheduled"
                ep["video_id"] = vid
                ep["publish_at"] = publish_at
                existing_titles.add(title.lower())
                uploaded_count += 1
                changed = True
                print(f"[OK] Scheduled video_id={vid} for {publish_at}")
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")
                if any(k in body for k in ("uploadLimitExceeded", "quotaExceeded", "rateLimitExceeded")):
                    print(f"[LIMIT ACTIVE] YouTube daily limit/quota still active ({e.code}). Will retry automatically next run.\n{body}")
                    break
                raise RuntimeError(f"Upload failed HTTP {e.code}: {body}")

    if changed:
        QUEUE_PATH.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Updated {QUEUE_PATH} ({uploaded_count} uploaded/scheduled this run).")
    else:
        print("No queue state changes this run.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Publish a GuruKulaDesam South India Temple Episode MP4 + custom v2 Movie-Poster thumbnail
to `@guru-kula-desam` (UCPqB1A_WzpLJec6q69BOO3Q) with Zero-CTA validation, OAuth token
refresh + multi-project quota rotation, and local + Drive thumbnail backup.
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
import time
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

_SELF_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SELF_DIR.parent.parent if (_SELF_DIR.parent.name == "tools") else Path("/home/shishyan/GitHub/GuruKulaDesam")
for _p in (str(_SELF_DIR), str(_SELF_DIR.parent), str(_REPO_ROOT / "tools")):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)
from gkd_logo_intro import prepend_random_logo_intro, shift_youtube_description_chapters

try:
    from gdrive_cloud_lock import fetch_channel_existing_titles
except Exception:
    fetch_channel_existing_titles = None

EXPECTED_CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"  # @guru-kula-desam
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MAX_TEMPLE_VIDEOS_PER_DAY = 2
DAILY_TEMPLE_IST_SLOTS = ((7, 0), (19, 30))  # 07:00 AM IST & 07:30 PM IST (max 2 தல வரலாறு videos/day)
LOCAL_EP_ROOT = Path(os.environ.get("GKD_TEMPLE_WORK_ROOT") or "/home/shishyan/GuruKulaDesam_Local")
_CRED_DIR = Path(os.environ.get("GKD_CRED_DIR") or str(_REPO_ROOT / "data" / "credentials"))
TOKEN_CANDIDATES = [
    _CRED_DIR / "token_gkd_839236964216.json",
    _CRED_DIR / "token_472322435541.json",
    _CRED_DIR / "token_gkd_942198183044.json",
]
LOCAL_THUMB_BACKUP_DIR = Path(
    os.environ.get("GKD_THUMB_BACKUP_DIR")
    or (
        "/home/shishyan/GuruKulaDesam_Local/thumbnails/@guru-kula-desam"
        if Path("/home/shishyan/GuruKulaDesam_Local").exists()
        else "/tmp/gkd_thumbnails_backup"
    )
)
GDRIVE_THUMB_ROOT = "gdrive:GuruKulaDesam/Assets/Thumbnails"
GDRIVE_THUMB_BACKUP_DIR = "gdrive:GuruKulaDesam/Assets/Thumbnails/@guru-kula-desam"
QUEUE_FILES = [
    p
    for p in (
        Path("/home/shishyan/GuruKulaDesam_Local/thumbnails/verified_v2_upload_queue.json"),
        _REPO_ROOT / "production" / "verified_v2_upload_queue.json",
    )
    if p.exists()
]
CRON_LINE = (
    "15 */2 * * * /home/shishyan/GuruKulaDesam_Local/.venv/bin/python "
    "/home/shishyan/GuruKulaDesam_Local/thumbnails/auto_drip_verified_thumbnails.py "
    ">> /home/shishyan/GuruKulaDesam_Local/thumbnails/auto_drip_upload.log 2>&1"
)

FORBIDDEN_PROMO_TOKENS = (
    "சப்ஸ்கிரைப்",
    "subscribe",
    "பகிரு",
    "share",
    "லைக்",
    "like",
    "அடுத்த எபிசோட்",
    "அடுத்த காணொளி",
    "முன்னோட்டம்",
)

FORBIDDEN_TITLE_SERIES_TOKENS = (
    "gurukuladesam",
    "guru kula desam",
    "குருகுலதேசம்",
    "குரு குல தேசம்",
    "episode",
    "அத்தியாயம்",
)


def assert_zero_promo_cta(title: str, description: str) -> None:
    combined = f"{title}\n{description}".lower()
    for kw in FORBIDDEN_PROMO_TOKENS:
        pat = r"(?:^|[\s.,!?;:\"'•—|#(\[])" + re.escape(kw.lower())
        if re.search(pat, combined):
            raise AssertionError(f"Zero-CTA violation in metadata: found forbidden token {kw!r}")
    print("[Zero-CTA Check] Title & description contain 0 promo/subscribe/CTA tokens.", flush=True)


def assert_temple_title_format(title: str, description: str, meta: dict) -> None:
    """Enforce Wonder-First `<Compelling Tamil History/Architecture Hook>! | <Temple Place Name> தல வரலாறு`
    (with backward-compatible support for `<Temple Place Name> | <Hook>`) and series details in description.
    """
    if "|" not in title:
        raise AssertionError(
            f"Title must contain '|' separating Wonder Hook and Temple Place Name: {title!r}"
        )
    left_part, right_part = [x.strip() for x in title.split("|", 1)]
    expected_place = (meta.get("temple_place_ta") or "").strip()

    # Wonder-First (canonical): `<Hook>! | <temple_place_ta> தல வரலாறு` (or `<temple_place_ta> ...`)
    # Legacy fallback: `<temple_place_ta> | <Hook>`
    if expected_place:
        wonder_first = right_part.startswith(expected_place) or (expected_place in right_part)
        place_first = (left_part == expected_place)
        if not (wonder_first or place_first):
            raise AssertionError(
                f"Title must include meta['temple_place_ta'] ({expected_place!r}) cleanly on one side of '|': {title!r}"
            )
        if wonder_first:
            if len(left_part) < 10:
                raise AssertionError(f"Wonder-First hook before '|' too short ({len(left_part)} chars): {left_part!r}")
            if not (2 <= len(right_part) <= 55):
                raise AssertionError(f"Place suffix after '|' must be 2..55 chars, got {len(right_part)}: {right_part!r}")
        else:
            if not (2 <= len(left_part) <= 35):
                raise AssertionError(f"Title place prefix must be 2..35 chars before '|', got {len(left_part)}: {left_part!r}")
            if len(right_part) < 8:
                raise AssertionError(f"Title hook after '|' too short ({len(right_part)} chars): {right_part!r}")
    else:
        if len(left_part) < 4 or len(right_part) < 4:
            raise AssertionError(f"Both sides of '|' must be non-empty in title: {title!r}")

    title_low = title.lower()
    for kw in FORBIDDEN_TITLE_SERIES_TOKENS:
        if kw.lower() in title_low:
            raise AssertionError(
                f"Series/episode token {kw!r} belongs in description, NOT in YouTube title: {title!r}"
            )
    if re.search(r"\bep\s*\d*\b", title_low):
        raise AssertionError(
            f"Episode code ('Ep ...') belongs in description, NOT in YouTube title: {title!r}"
        )
    if "&!" in title or "& |" in title or "()" in title or "..." in title or title.count("(") != title.count(")"):
        raise AssertionError(f"Malformed/truncated punctuation in YouTube title: {title!r}")
    for seg in [s.strip() for s in title.split("|")]:
        seg_clean = seg.rstrip("!")
        if seg.endswith(("&", "—", "–", "-")) or re.search(r"(?:க்|ச்|த்|ப்)$", seg_clean):
            raise AssertionError(f"Dangling Tamil sandhi consonant or operator at end of title segment {seg!r} in {title!r}")

    desc_low = description.lower()
    if "gurukuladesam" not in desc_low and "குருகுலதேசம்" not in desc_low and "குரு குல தேசம்" not in desc_low:
        raise AssertionError(
            "YouTube description must include series branding ('குரு குல தேசம்' / 'GuruKulaDesam') and episode details."
        )
    print(f"[Title Format Check] Wonder-First / Place check OK ({title!r}); series info verified in description.", flush=True)


def get_valid_clients() -> list[tuple[str, object]]:
    clients: list[tuple[str, object]] = []
    for p in TOKEN_CANDIDATES:
        if not p.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(p))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                p.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = yt.channels().list(part="id,snippet", mine=True).execute()
            items = ch.get("items", [])
            if items and items[0]["id"] == EXPECTED_CHANNEL_ID:
                clients.append((p.name, yt))
                print(
                    f"[Auth] Verified token {p.name} -> {items[0]['snippet']['title']} "
                    f"({items[0]['snippet'].get('customUrl')}, {items[0]['id']})",
                    flush=True,
                )
        except Exception as exc:
            print(f"[Auth] Skipping {p.name}: {exc}", flush=True)
    if not clients:
        raise RuntimeError(f"No valid active OAuth token found for channel {EXPECTED_CHANNEL_ID}!")
    return clients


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
        print(f"[Queue] Updated {qp} (applied={applied}, pending={len(pending)}, live={len(live_ids)})", flush=True)


def ensure_local_drip_crontab() -> None:
    if os.environ.get("GITHUB_ACTIONS"):
        return
    res = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    cur = res.stdout if res.returncode == 0 else ""
    if "auto_drip_verified_thumbnails.py" in cur:
        return
    new_cron = (cur.rstrip("\n") + "\n" + CRON_LINE + "\n").lstrip("\n")
    subprocess.run(["crontab", "-"], input=new_cron, text=True, check=True)
    print(f"[Crontab] Installed automatic 2h thumbnail drip cron.", flush=True)


def apply_gkd_endscreen(
    video_id: str,
    endscreen_ids: list[str],
    screenshot_path: Path,
) -> dict:
    import sys

    if os.environ.get("GITHUB_ACTIONS") or os.environ.get("GKD_SKIP_ENDSCREEN_CDP") == "1":
        print(f"[EndScreen] Headless CI mode: skipping local Chrome Profile 2 CDP endscreen step for {video_id}.", flush=True)
        return {"video_id": video_id, "chosen_ids": endscreen_ids[:2], "screenshot": "", "saved": False}

    endscreen_script = Path(__file__).resolve().parent / "set_gkd_endscreen_cdp.py"
    if not endscreen_script.exists():
        print(f"[EndScreen] Helper {endscreen_script} not present; skipping endscreen CDP step.", flush=True)
        return {"video_id": video_id, "chosen_ids": endscreen_ids[:2], "screenshot": "", "saved": False}
    screenshot_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(endscreen_script),
        f"--video-id={video_id}",
        f"--screenshot-out={screenshot_path}",
        "--sd-timeout=300",
    ]
    if endscreen_ids:
        cmd.append(f"--related-ids={','.join(endscreen_ids)}")
    print(f"[EndScreen] Configuring 2 specific video cards for {video_id} ({endscreen_ids or 'default fallbacks'})...", flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.stdout:
        print(proc.stdout, flush=True)
    if proc.returncode != 0:
        if proc.stderr:
            print(proc.stderr, file=sys.stderr, flush=True)
        raise RuntimeError(f"set_gkd_endscreen_cdp.py failed (rc={proc.returncode}) for {video_id}")
    idx = proc.stdout.rfind("{")
    if idx >= 0:
        try:
            return json.loads(proc.stdout[idx:])
        except Exception:
            pass
    return {"video_id": video_id, "chosen_ids": endscreen_ids[:2], "screenshot": str(screenshot_path), "saved": True}


def get_live_temple_schedule_state(
    clients: list[tuple[str, object]],
    exclude_video_id: str = "",
) -> tuple[dict[str, list[str]], set[str]]:
    """Return (ist_date -> [video_ids], occupied_ist_slot_keys 'YYYY-MM-DD HH:MM') for தல வரலாறு videos."""
    known_temple_ids: set[str] = set()
    for p in LOCAL_EP_ROOT.glob("ep*/*_youtube_metadata.published.json"):
        try:
            vid = (json.loads(p.read_text(encoding="utf-8")).get("video_id") or "").strip()
            if vid and vid != exclude_video_id:
                known_temple_ids.add(vid)
        except Exception:
            pass
    # Also scan recent channel uploads for 'தல வரலாறு' titles so cloud runners without all 38 historical folders still enforce <= 2/day!
    if clients and fetch_channel_existing_titles is not None:
        try:
            recent_map = fetch_channel_existing_titles(clients[0][1], max_pages=3)
            for norm_title, vid in recent_map.items():
                if vid != exclude_video_id and ("தல வரலாறு" in norm_title or "temple history" in norm_title):
                    known_temple_ids.add(vid)
        except Exception:
            pass

    day_counts: dict[str, list[str]] = {}
    occupied_slots: set[str] = set()
    id_list = sorted(known_temple_ids)
    if not id_list:
        return day_counts, occupied_slots

    for i in range(0, len(id_list), 50):
        chunk = id_list[i : i + 50]
        resp = None
        for tname, yt in clients:
            try:
                resp = yt.videos().list(part="snippet,status", id=",".join(chunk)).execute()
                break
            except HttpError as he:
                if "quotaExceeded" in str(he):
                    continue
                raise
        if not resp:
            continue
        for item in resp.get("items", []):
            vid = item["id"]
            if vid == exclude_video_id:
                continue
            st = item.get("status", {})
            priv = st.get("privacyStatus", "")
            pub_at = st.get("publishAt") or ""
            if pub_at:
                dt_ist = datetime.datetime.fromisoformat(pub_at.replace("Z", "+00:00")).astimezone(IST)
            elif priv == "public" and item.get("snippet", {}).get("publishedAt"):
                dt_ist = datetime.datetime.fromisoformat(
                    item["snippet"]["publishedAt"].replace("Z", "+00:00")
                ).astimezone(IST)
            else:
                continue
            d_key = dt_ist.strftime("%Y-%m-%d")
            s_key = dt_ist.strftime("%Y-%m-%d %H:%M")
            day_counts.setdefault(d_key, []).append(vid)
            occupied_slots.add(s_key)
    return day_counts, occupied_slots


def pick_next_temple_slot_utc(
    day_counts: dict[str, list[str]],
    occupied_slots: set[str],
    min_lead_minutes: int = 15,
) -> str:
    """Pick the earliest future (07:00 IST / 19:30 IST) slot on an IST date with < 2 தல வரலாறு videos."""
    now_ist = datetime.datetime.now(IST)
    earliest = now_ist + datetime.timedelta(minutes=min_lead_minutes)
    cur_date = now_ist.date()
    for day_offset in range(0, 400):
        d = cur_date + datetime.timedelta(days=day_offset)
        d_key = d.strftime("%Y-%m-%d")
        if len(day_counts.get(d_key, [])) >= MAX_TEMPLE_VIDEOS_PER_DAY:
            continue
        for hh, mm in DAILY_TEMPLE_IST_SLOTS:
            cand_ist = datetime.datetime(d.year, d.month, d.day, hh, mm, tzinfo=IST)
            if cand_ist <= earliest:
                continue
            s_key = cand_ist.strftime("%Y-%m-%d %H:%M")
            if s_key in occupied_slots:
                continue
            return cand_ist.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    raise RuntimeError("No available தல வரலாறு schedule slot found within 400 days!")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=False, default="")
    ap.add_argument("--thumb", required=False, default="")
    ap.add_argument("--meta-json", required=True)
    ap.add_argument("--privacy", default=None, help="Override privacyStatus (default: scheduled max 2/day)")
    ap.add_argument("--publish-at", default=None, help="ISO-8601 future timestamp (e.g. 2026-11-27T07:00:00+05:30); if omitted, auto-picks next <=2/day IST slot (07:00 or 19:30 IST)")
    ap.add_argument("--existing-video-id", default=None, help="Reuse already-uploaded videoId instead of re-uploading")
    ap.add_argument("--update-metadata-only", action="store_true", help="Update only title/description/tags for an existing videoId")
    ap.add_argument("--reschedule-only", action="store_true", help="Update status.publishAt (private scheduled) on an existing videoId enforcing max 2/day")
    ap.add_argument("--endscreen-videos", default="", help="Comma-separated related video IDs for 2-card End Screen (overrides meta['endscreen_video_ids'])")
    ap.add_argument("--endscreen-only", action="store_true", help="Attach/update 2-card End Screen only on existing video_id and update .published.json")
    ap.add_argument("--endscreen-screenshot", default="", help="Output PNG path for verified End Screen screenshot")
    args = ap.parse_args()

    video_path = Path(args.video) if args.video else None
    thumb_path = Path(args.thumb) if args.thumb else None
    meta_path = Path(args.meta_json)
    pub_json = meta_path.with_suffix(".published.json")

    assert meta_path.exists(), f"Missing metadata JSON: {meta_path}"
    if not args.update_metadata_only and not args.endscreen_only and not args.reschedule_only:
        assert thumb_path is not None and thumb_path.exists(), f"Missing thumbnail: {thumb_path}"
        assert thumb_path.stat().st_size < 2_000_000, f"Thumbnail exceeds 2MB YouTube cap: {thumb_path.stat().st_size} B"

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    target_ch = meta.get("target_channel_id", EXPECTED_CHANNEL_ID)
    assert target_ch == EXPECTED_CHANNEL_ID, f"Expected channel {EXPECTED_CHANNEL_ID}, got {target_ch}"

    title = meta["title"].strip()
    assert 0 < len(title) <= 98, f"Title must be 1..98 chars, got {len(title)}: {title!r}"
    description = meta["description"].strip()
    tags = meta.get("tags", [])
    publish_at_raw = (args.publish_at if args.publish_at is not None else meta.get("publishAt")) or ""
    publish_at_utc = ""
    if publish_at_raw.strip() and not args.update_metadata_only and not args.endscreen_only:
        dt_sched = datetime.datetime.fromisoformat(publish_at_raw.strip().replace("Z", "+00:00"))
        if dt_sched.tzinfo is None:
            raise ValueError(f"publishAt must include timezone offset or Z: {publish_at_raw!r}")
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        if dt_sched.astimezone(datetime.timezone.utc) <= now_utc + datetime.timedelta(minutes=5):
            raise ValueError(f"publishAt ({dt_sched.isoformat()}) must be at least 5 minutes in the future (now={now_utc.isoformat()})")
        publish_at_utc = dt_sched.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        privacy = "private"
    else:
        privacy = args.privacy or meta.get("privacyStatus", "public")

    assert_zero_promo_cta(title, description)
    assert_temple_title_format(title, description, meta)

    raw_es = args.endscreen_videos.strip()
    if raw_es:
        endscreen_ids = [x.strip() for x in raw_es.split(",") if x.strip()]
    else:
        endscreen_ids = [str(x).strip() for x in meta.get("endscreen_video_ids", []) if str(x).strip()]
    es_screenshot = Path(args.endscreen_screenshot) if args.endscreen_screenshot else (meta_path.parent / "work_stickman_v4" / "endscreen_verified.png")

    existing_vid = args.existing_video_id
    if not existing_vid and pub_json.exists():
        try:
            prev = json.loads(pub_json.read_text(encoding="utf-8"))
            if prev.get("video_id"):
                existing_vid = prev["video_id"]
                print(f"[Resume] Found existing video_id={existing_vid} in {pub_json.name}; skipping videos.insert.", flush=True)
        except Exception:
            pass

    if args.endscreen_only:
        assert existing_vid, "--endscreen-only requires --existing-video-id or existing .published.json"
        es_res = apply_gkd_endscreen(existing_vid, endscreen_ids, es_screenshot)
        prev_rec = json.loads(pub_json.read_text(encoding="utf-8")) if pub_json.exists() else {}
        prev_rec.update({
            "video_id": existing_vid,
            "youtube_url": f"https://youtu.be/{existing_vid}",
            "studio_url": f"https://studio.youtube.com/video/{existing_vid}/edit",
            "channel_id": EXPECTED_CHANNEL_ID,
            "title": title,
            "endscreen_set": True,
            "endscreen_video_ids": es_res.get("chosen_ids", endscreen_ids[:2]),
            "endscreen_screenshot": str(es_screenshot),
            "endscreen_updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        })
        pub_json.write_text(json.dumps(prev_rec, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[Done] Attached End Screen & updated receipt -> {pub_json}", flush=True)
        return

    clients = get_valid_clients()

    # Enforce strict max 2 தல வரலாறு videos per IST calendar day on @guru-kula-desam
    if not args.update_metadata_only:
        day_counts, occupied_slots = get_live_temple_schedule_state(clients, exclude_video_id=existing_vid or "")
        if not publish_at_utc and privacy != "unlisted":
            publish_at_utc = pick_next_temple_slot_utc(day_counts, occupied_slots)
            privacy = "private"
            print(f"[Auto-Schedule] Picked next <=2/day தல வரலாறு slot -> {publish_at_utc}", flush=True)
        if publish_at_utc:
            dt_ist = datetime.datetime.fromisoformat(publish_at_utc.replace("Z", "+00:00")).astimezone(IST)
            d_key = dt_ist.strftime("%Y-%m-%d")
            existing_on_day = day_counts.get(d_key, [])
            if len(existing_on_day) >= MAX_TEMPLE_VIDEOS_PER_DAY:
                raise AssertionError(
                    f"Max {MAX_TEMPLE_VIDEOS_PER_DAY} தல வரலாறு videos/day cap reached on {d_key} IST "
                    f"(already scheduled/published: {existing_on_day})! Choose a later date or omit --publish-at for auto-slot."
                )
            print(
                f"[Schedule Cap Check] {d_key} IST ({dt_ist.strftime('%H:%M IST')}) -> "
                f"slot {len(existing_on_day) + 1}/{MAX_TEMPLE_VIDEOS_PER_DAY} OK.",
                flush=True,
            )
        elif privacy == "public":
            today_key = datetime.datetime.now(IST).strftime("%Y-%m-%d")
            existing_today = day_counts.get(today_key, [])
            if len(existing_today) >= MAX_TEMPLE_VIDEOS_PER_DAY:
                raise AssertionError(
                    f"Max {MAX_TEMPLE_VIDEOS_PER_DAY} தல வரலாறு videos/day cap already reached today ({today_key} IST: {existing_today})!"
                )

    if args.reschedule_only:
        assert existing_vid, "--reschedule-only requires --existing-video-id or existing .published.json"
        assert publish_at_utc, "--reschedule-only requires a valid future --publish-at or auto-picked slot"
        status_body = {
            "privacyStatus": "private",
            "publishAt": publish_at_utc,
            "selfDeclaredMadeForKids": bool(meta.get("madeForKids", False)),
            "containsSyntheticMedia": bool(meta.get("containsSyntheticMedia", True)),
        }
        updated = False
        for tname, yt in clients:
            try:
                print(f"[Reschedule] Setting {existing_vid} -> {publish_at_utc} via {tname}...", flush=True)
                yt.videos().update(part="status", body={"id": existing_vid, "status": status_body}).execute()
                updated = True
                break
            except HttpError as he:
                if "quotaExceeded" in str(he):
                    print(f"[Reschedule] {tname} quotaExceeded; rotating...", flush=True)
                    continue
                raise
        if not updated:
            raise RuntimeError(f"Failed reschedule on {existing_vid} due to quotaExceeded across all tokens.")
        dt_ist = datetime.datetime.fromisoformat(publish_at_utc.replace("Z", "+00:00")).astimezone(IST)
        meta["privacyStatus"] = "private"
        meta["publishAt"] = dt_ist.isoformat()
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        prev_rec = json.loads(pub_json.read_text(encoding="utf-8")) if pub_json.exists() else {}
        prev_rec.update({
            "video_id": existing_vid,
            "youtube_url": f"https://youtu.be/{existing_vid}",
            "studio_url": f"https://studio.youtube.com/video/{existing_vid}/edit",
            "channel_id": EXPECTED_CHANNEL_ID,
            "title": title,
            "privacyStatus": "private",
            "publishAt": publish_at_utc,
            "publishAt_ist": dt_ist.strftime("%Y-%m-%d %H:%M IST"),
            "rescheduled_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        })
        pub_json.write_text(json.dumps(prev_rec, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[Done] Rescheduled {existing_vid} -> {dt_ist.strftime('%Y-%m-%d %H:%M IST')} & updated {pub_json.name}", flush=True)
        return

    if args.update_metadata_only:
        assert existing_vid, "--update-metadata-only requires --existing-video-id or existing .published.json"
        snippet_body = {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": str(meta.get("categoryId", "27")),
            "defaultLanguage": meta.get("defaultLanguage", "ta"),
            "defaultAudioLanguage": meta.get("defaultAudioLanguage", "ta"),
        }
        updated = False
        for tname, yt in clients:
            try:
                print(f"[Metadata Update] Updating snippet on {existing_vid} via {tname}...", flush=True)
                yt.videos().update(part="snippet", body={"id": existing_vid, "snippet": snippet_body}).execute()
                updated = True
                break
            except HttpError as he:
                if "quotaExceeded" in str(he):
                    print(f"[Metadata Update] {tname} quotaExceeded; rotating...", flush=True)
                    continue
                raise
        if not updated:
            raise RuntimeError(f"Failed metadata update on {existing_vid} due to quotaExceeded across all tokens.")
        prev_rec = json.loads(pub_json.read_text(encoding="utf-8")) if pub_json.exists() else {}
        prev_rec.update({
            "video_id": existing_vid,
            "youtube_url": f"https://youtu.be/{existing_vid}",
            "studio_url": f"https://studio.youtube.com/video/{existing_vid}/edit",
            "channel_id": EXPECTED_CHANNEL_ID,
            "title": title,
            "metadata_updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        })
        pub_json.write_text(json.dumps(prev_rec, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[Done] Updated live metadata & receipt -> {pub_json}", flush=True)
        return

    video_id = existing_vid
    active_idx = 0

    if not video_id and fetch_channel_existing_titles is not None:
        live_titles = fetch_channel_existing_titles(clients[0][1], max_pages=3)
        dup_vid = live_titles.get(title.strip().lower())
        if dup_vid:
            video_id = dup_vid
            print(f"[Zero-Duplicate Guard] Title already exists on @guru-kula-desam ({video_id}); reusing instead of re-uploading!", flush=True)

    if not video_id:
        assert video_path is not None and video_path.exists(), f"Missing video: {video_path}"
        logo_res = prepend_random_logo_intro(video_path)
        if logo_res.get("intro_duration_sec", 0) > 0:
            description = shift_youtube_description_chapters(description, logo_res["intro_duration_sec"])
        status_body: dict[str, object] = {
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
                "tags": tags,
                "categoryId": str(meta.get("categoryId", "27")),
                "defaultLanguage": meta.get("defaultLanguage", "ta"),
                "defaultAudioLanguage": meta.get("defaultAudioLanguage", "ta"),
            },
            "status": status_body,
        }

        sz_mb = video_path.stat().st_size / (1024 * 1024)
        sched_note = f" | scheduled={publish_at_utc}" if publish_at_utc else ""
        print(f"[Upload] {video_path.name} ({sz_mb:.2f} MB) | privacy={privacy}{sched_note} | title={title!r}", flush=True)

        for idx, (tname, yt) in enumerate(clients):
            print(f"[Upload] Attempting videos.insert with token {tname}...", flush=True)
            media = MediaFileUpload(str(video_path), chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = None
            last_pct = -1
            retry = 0
            quota_rot = False
            while resp is None:
                try:
                    status, resp = req.next_chunk()
                    if status:
                        pct = int(status.progress() * 100)
                        if pct >= last_pct + 10 or pct == 100:
                            print(f"  [Progress] {pct}%", flush=True)
                            last_pct = pct
                except HttpError as he:
                    err_s = str(he)
                    if "quotaExceeded" in err_s:
                        print(f"[Quota] {tname} hit quotaExceeded during upload; rotating...", flush=True)
                        quota_rot = True
                        break
                    if "uploadLimitExceeded" in err_s:
                        raise RuntimeError(f"YouTube uploadLimitExceeded: {he}") from he
                    retry += 1
                    if retry > 5:
                        raise
                    print(f"  [Retry {retry}/5] Transient HttpError: {he}", flush=True)
                    time.sleep(5)
                except Exception as exc:
                    retry += 1
                    if retry > 5:
                        raise
                    print(f"  [Retry {retry}/5] Transient upload warning: {exc}", flush=True)
                    time.sleep(5)

            if resp and resp.get("id"):
                video_id = resp["id"]
                active_idx = idx
                # Immediately checkpoint video_id so any downstream thumbnail/endscreen retry never re-uploads a duplicate
                pub_json.write_text(
                    json.dumps(
                        {
                            "video_id": video_id,
                            "youtube_url": f"https://youtu.be/{video_id}",
                            "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
                            "channel_id": EXPECTED_CHANNEL_ID,
                            "title": title,
                            "privacyStatus": privacy,
                            "thumbnail_set": False,
                            "endscreen_set": False,
                            "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                break
            if not quota_rot:
                break

        if not video_id:
            raise RuntimeError("Failed to upload video across all available @guru-kula-desam tokens (quota/limit reached).")

    yt_url = f"https://youtu.be/{video_id}"
    print(f"[Video] Video ID: {video_id} | URL: {yt_url}", flush=True)

    # Always backup thumbnail locally & to Google Drive (both root for sync_verified_thumbnails.py & @guru-kula-desam subdir)
    LOCAL_THUMB_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_jpg = LOCAL_THUMB_BACKUP_DIR / f"{video_id}.jpg"
    shutil.copy2(thumb_path, backup_jpg)
    subprocess.run(["rclone", "copyto", str(backup_jpg), f"{GDRIVE_THUMB_ROOT}/{video_id}.jpg"], check=False)
    subprocess.run(["rclone", "copyto", str(backup_jpg), f"{GDRIVE_THUMB_BACKUP_DIR}/{video_id}.jpg"], check=False)
    print(f"[Backup] Synced thumbnail copy -> {backup_jpg} & Drive Assets/Thumbnails/", flush=True)

    # Set custom thumbnail (rotating across valid clients on quotaExceeded)
    thumb_set = False
    rate_limited = False
    order = [active_idx] + [i for i in range(len(clients)) if i != active_idx]
    for idx in order:
        tname, yt = clients[idx]
        try:
            print(f"[Thumbnail] Setting custom thumbnail via {tname}...", flush=True)
            t_media = MediaFileUpload(str(thumb_path), mimetype="image/jpeg")
            yt.thumbnails().set(videoId=video_id, media_body=t_media).execute()
            thumb_set = True
            print(f"[Thumbnail] Custom thumbnail applied cleanly to {video_id}!", flush=True)
            break
        except HttpError as he:
            if "quotaExceeded" in str(he):
                print(f"[Thumbnail] {tname} quotaExceeded; rotating...", flush=True)
                continue
            if "uploadRateLimitExceeded" in str(he):
                print(f"[Thumbnail Warning] Rolling 24h thumbnail rate-limit reached: {he}", flush=True)
                rate_limited = True
                break
            raise

    if thumb_set:
        sync_thumbnail_queues(video_id, title, applied=True)
    elif rate_limited:
        sync_thumbnail_queues(video_id, title, applied=False)
        ensure_local_drip_crontab()
    else:
        raise RuntimeError(f"Video published ({yt_url}), but custom thumbnail failed due to quotaExceeded across all tokens.")

    es_res = apply_gkd_endscreen(video_id, endscreen_ids, es_screenshot)

    out_rec = {
        "video_id": video_id,
        "youtube_url": yt_url,
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "channel_id": EXPECTED_CHANNEL_ID,
        "title": title,
        "privacyStatus": privacy,
        "publishAt": publish_at_utc or None,
        "thumbnail_set": thumb_set,
        "thumbnail_queued": (not thumb_set),
        "thumbnail_backup": str(backup_jpg),
        "endscreen_set": True,
        "endscreen_video_ids": es_res.get("chosen_ids", endscreen_ids[:2]),
        "endscreen_screenshot": str(es_screenshot),
        "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    pub_json.write_text(json.dumps(out_rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Done] Wrote publish record -> {pub_json}", flush=True)


if __name__ == "__main__":
    main()

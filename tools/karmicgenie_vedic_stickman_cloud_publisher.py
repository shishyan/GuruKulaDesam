#!/usr/bin/env python3
"""
Cloud Autonomous 3x-Daily Publisher & Native `publishAt` Scheduler for `@karmicgenie`
(`UCmixCKV4uTv3wIp634IRLXg`) — 90-Episode (3x/Day × 30-Day) Vedic Modern Stickman Series.

Invoked by `.github/workflows/karmicgenie-vedic-stickman-3x-daily.yml` at:
  - `01:30 UTC` (`07:00 AM IST` · Slot 1: Morning Upanishad)
  - `08:00 UTC` (`01:30 PM IST` · Slot 2: Midday Dharma Parable)
  - `14:30 UTC` (`08:00 PM IST` · Slot 3: Evening Mind & Karma)

How It Complements Local Headless YouTube Studio Scheduling (`schedule_vedic_stickman_karmicgenie_cdp.py`):
  1. Pulls the latest `schedule_registry.json` from `gdrive:KarmicGenie/Vedic_Stickman_90_Month/schedule_registry.json`
     and merges with `production/karmicgenie_vedic_stickman_90_registry.json` so episodes already natively scheduled
     via YouTube Studio CDP are NEVER duplicated!
  2. Enforces `assert_zero_cta` across every title, chapter list (including both Sung Vedic Mantra interludes!),
     description, and tag (`<= 475` chars).
  3. When valid `@karmicgenie` OAuth tokens (`KARMICGENIE_OAUTH_TOKEN*`) are present:
     - Publishes any due current-slot episode immediately (`public`) if not yet scheduled, AND
     - Pre-schedules up to `--max-uploads` (default `6`) upcoming episodes onto their exact future
       `Dec 2..Dec 31` `publishAt` UTC slots (`01:30Z`, `08:00Z`, `14:30Z`), rotating across project tokens
       and halting cleanly on `uploadLimitExceeded` / `quotaExceeded`.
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

CHANNEL_ID = "UCmixCKV4uTv3wIp634IRLXg"
DHARMA_PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLTadq3TncTFE"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
START_DATE_IST = datetime.date(2026, 12, 2)

DAILY_SLOTS_SPEC = (
    (1, "MORNING_UPANISHAD", "Morning Upanishad", 7, 0, "7:00 AM"),
    (2, "MIDDAY_DHARMA", "Midday Dharma Parable", 13, 30, "1:30 PM"),
    (3, "EVENING_KARMA", "Evening Mind & Karma", 20, 0, "8:00 PM"),
)

FORBIDDEN_CTA = (
    "subscribe",
    "unsubscribe",
    "hit the bell",
    "click the bell",
    "ring the bell",
    "notification bell",
    "smash that like",
    "drop a like",
    "like and share",
    "leave a comment",
    "comment below",
    "follow for more",
    "follow us",
    "don't forget to like",
    "#viral",
    "#trending",
    "#fyp",
)


def assert_zero_cta(text: str, label: str = "metadata") -> None:
    low = (text or "").lower()
    for bad in FORBIDDEN_CTA:
        if bad in low:
            raise ValueError(f"STRICT ZERO-CTA VIOLATION in {label}: found {bad!r}")


def sanitize_yt(text: str) -> str:
    return (
        (text or "")
        .replace("->", "→")
        .replace("<-", "←")
        .replace("<=", "≤")
        .replace(">=", "≥")
        .replace("<", "‹")
        .replace(">", "›")
    )


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def pack_tags_under_475(tags: list[str], max_chars: int = 475) -> list[str]:
    seen: set[str] = set()
    clean: list[str] = []
    total = 0
    for raw in tags:
        t = sanitize_yt(re.sub(r"\s+", " ", str(raw)).strip().strip(","))
        if not t or t.lower() in seen:
            continue
        assert_zero_cta(t, f"tag:{t}")
        cost = len(t) + (3 if " " in t else 1)
        if total + cost > max_chars:
            continue
        seen.add(t.lower())
        clean.append(t)
        total += cost
    return clean


def get_slot_for_episode_number(ep_num: int) -> dict[str, Any]:
    zero_idx = max(0, ep_num - 1)
    day_offset = zero_idx // 3
    slot_i = zero_idx % 3
    slot_num, slot_code, slot_label, hh, mm, studio_t = DAILY_SLOTS_SPEC[slot_i]
    cur_date = START_DATE_IST + datetime.timedelta(days=day_offset)
    dt_ist = datetime.datetime(cur_date.year, cur_date.month, cur_date.day, hh, mm, 0, tzinfo=IST)
    dt_utc = dt_ist.astimezone(datetime.timezone.utc)
    return {
        "slotIndex": ep_num,
        "episodeCode": f"EP{ep_num:02d}",
        "slotInDay": slot_num,
        "slotCode": slot_code,
        "slotLabel": slot_label,
        "studioDateStr": f"{cur_date.strftime('%b')} {cur_date.day}, {cur_date.year}",
        "studioTimeStr": studio_t,
        "scheduledAtIst": dt_ist.isoformat(),
        "publishAtUtc": dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def is_mantra_beat(beat: dict[str, Any]) -> bool:
    if beat.get("isMantraBridge") is True:
        return True
    btype = str(beat.get("type") or beat.get("beatType") or "").upper()
    vscene = str(beat.get("visualScene") or "").upper()
    bid = str(beat.get("id") or "").lower()
    return ("MANTRA" in btype) or (vscene == "SACRED_MANTRA_MANDALA") or bid.startswith("mantra_bridge")


def build_seo_package(manifest: dict[str, Any], slot_info: dict[str, Any]) -> dict[str, Any]:
    ep_id = str(manifest.get("episodeId", "KG_VedicStickman"))
    raw_title = str(manifest.get("youtubeTitle") or manifest.get("title") or ep_id).strip()
    title = sanitize_yt(raw_title)[:98]

    scripture = sanitize_yt(str(manifest.get("scriptureSource") or manifest.get("posterSubbadge") or "Upanishads & Bhagavad Gita"))
    beats = manifest.get("beats") or manifest.get("scenes") or []

    chapters: list[str] = []
    mantra_notes: list[str] = []
    m_idx = 0
    s_idx = 0
    for idx, b in enumerate(beats):
        ts = "00:00" if idx == 0 else fmt_mmss(float(b.get("startSec", 0.0)))
        if is_mantra_beat(b):
            m_idx += 1
            rk = str(b.get("mantraKicker") or b.get("actKicker") or "").strip()
            clean_lbl = re.sub(r"^SUNG\s+VEDIC\s+MANTRA\s*[·•:-]*\s*", "", rk, flags=re.I).strip()
            chapters.append(f"{ts} Sung Vedic Mantra {m_idx}: {clean_lbl.title() if clean_lbl.isupper() else (clean_lbl or 'Sacred Invocation')}")
            tr = sanitize_yt(str(b.get("sanskritTransliteration") or "").strip())
            pm = sanitize_yt(str(b.get("poeticMeaning") or "").strip())
            if tr:
                mantra_notes.append(f"• {tr}" + (f' — "{pm}"' if pm else ""))
        else:
            s_idx += 1
            act = str(b.get("chapterTitle") or b.get("actKicker") or b.get("actTag") or f"Act {s_idx}").strip()
            chapters.append(f"{ts} {act.title() if act.isupper() else act}")

    if not chapters:
        chapters = [
            "00:00 Act I: The Upanishadic Mirror",
            "01:15 Sung Vedic Mantra 1: Sacred Invocation",
            "01:26 Act II: Mind, Witness & Karma",
            "02:45 Sung Vedic Mantra 2: Contemplative Chanting",
            "02:56 Act III: Living Dharma",
        ]

    first_spoken = next((b for b in beats if not is_mantra_beat(b) and b.get("narration")), None)
    hook = sanitize_yt(
        str(
            manifest.get("seoHook")
            or manifest.get("summary")
            or (first_spoken["narration"] if first_spoken else f"Vedic Modern Stickman contemplation grounded in {scripture}.")
        ).strip()
    )

    parts = [
        hook,
        "",
        f"Series Pillar: {slot_info['slotLabel']} · Sacred Text Anchor: {scripture}",
        "",
        "Key Chapters (Including Sung Vedic Mantra Interludes):",
        "\n".join(chapters),
    ]
    if mantra_notes:
        parts.extend(["", "Sung Vedic Mantras Featured in This Episode:", "\n".join(mantra_notes)])
    parts.extend(
        [
            "",
            f"Full Karmic Genie Dharma & Life Wisdom Playlist: {DHARMA_PLAYLIST_URL}",
            "",
            "#TheKarmicGenieShow #KarmicGenie #VedicWisdom #Upanishads #Dharma #Philosophy #Mindfulness",
        ]
    )
    desc = sanitize_yt("\n".join(parts))[:4900]
    tags = pack_tags_under_475(
        list(manifest.get("tags") or [])
        + [
            title.lower()[:65],
            scripture.lower(),
            "vedic wisdom",
            "upanishads explained",
            "bhagavad gita wisdom",
            "dharma and karma",
            "witness consciousness",
            "stickman philosophy",
            "vedic mantras",
            "the karmic genie show",
            "karmic genie",
        ],
        max_chars=475,
    )

    assert_zero_cta(title, f"{ep_id}.title")
    assert_zero_cta(desc, f"{ep_id}.description")
    return {"title": title, "description": desc, "tags": tags, "categoryId": "27"}


def load_karmicgenie_oauth_clients(cred_dir: Path) -> list[tuple[str, Any]]:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    candidates = [cred_dir / "token_karmicgenie.json"]
    tok_sub = cred_dir / "tokens_karmicgenie"
    if tok_sub.is_dir():
        candidates.extend(sorted(tok_sub.glob("*.json")))

    clients: list[tuple[str, Any]] = []
    seen_rt: set[str] = set()
    for tp in candidates:
        if not tp.exists():
            continue
        try:
            raw = json.loads(tp.read_text(encoding="utf-8"))
            rt = raw.get("refresh_token") or tp.name
            if rt in seen_rt:
                continue
            creds = Credentials.from_authorized_user_file(str(tp))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tp.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if items and items[0]["id"] == CHANNEL_ID:
                seen_rt.add(rt)
                clients.append((tp.name, yt))
                print(f"[OAuth Ready] {items[0]['snippet']['title']} ({CHANNEL_ID}) via {tp.name}")
        except Exception as exc:
            print(f"[OAuth Notice] {tp.name}: {str(exc)[:140]}")
    return clients


def infer_ep_num_from_folder(folder_name: str, mf: dict[str, Any], fallback: int) -> int:
    for k in ("episodeNumber", "slotIndex", "index"):
        if mf.get(k) is not None:
            return int(mf[k])
    m = re.search(r"EP(\d{2,3})", folder_name, flags=re.I)
    if m:
        return int(m.group(1))
    m2 = re.search(r"(\d+)", folder_name)
    return int(m2.group(1)) if m2 else fallback


def main() -> None:
    ap = argparse.ArgumentParser(description="Cloud 3x-Daily Publisher & OAuth publishAt Scheduler for @karmicgenie")
    ap.add_argument("--slot", choices=["ALL", "MORNING_UPANISHAD", "MIDDAY_DHARMA", "EVENING_KARMA"], default="ALL")
    ap.add_argument("--drive-remote", default="gdrive:KarmicGenie/Vedic_Stickman_90_Month")
    ap.add_argument("--cred-dir", default="data/credentials")
    ap.add_argument("--registry", default="production/karmicgenie_vedic_stickman_90_registry.json")
    ap.add_argument("--max-uploads", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    reg_path = Path(args.registry)
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    registry: dict[str, Any] = (
        json.loads(reg_path.read_text(encoding="utf-8"))
        if reg_path.exists()
        else {"channelId": CHANNEL_ID, "episodes": {}}
    )
    registry.setdefault("episodes", {})

    work_dir = Path("/tmp/karmicgenie_vedic_cloud_queue")
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Merge Drive schedule_registry.json (written by local Studio CDP scheduler) so we never double-upload!
    drive_reg_local = work_dir / "drive_schedule_registry.json"
    r_reg = subprocess.run(
        ["rclone", "copyto", f"{args.drive_remote.rstrip('/')}/schedule_registry.json", str(drive_reg_local)],
        capture_output=True,
        text=True,
    )
    if r_reg.returncode == 0 and drive_reg_local.exists():
        try:
            dreg = json.loads(drive_reg_local.read_text(encoding="utf-8"))
            for ep_k, rec in (dreg.get("episodes") or {}).items():
                cur = registry["episodes"].get(ep_k, {})
                if rec.get("videoId") and not cur.get("videoId"):
                    registry["episodes"][ep_k] = {**cur, **rec}
            reg_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except Exception as exc:
            print(f"[Drive Registry Merge Warning] {exc}")

    # 2. List staged episode directories on Drive
    ls_res = subprocess.run(["rclone", "lsf", args.drive_remote, "--dirs-only"], capture_output=True, text=True)
    if ls_res.returncode != 0:
        print(f"[Drive Queue Notice] '{args.drive_remote}' not yet populated ({ls_res.stderr.strip()})")
        return

    scheduled_ep_ids = {k for k, v in registry["episodes"].items() if isinstance(v, dict) and v.get("videoId")}
    scheduled_ep_codes = {
        v.get("episodeCode") for v in registry["episodes"].values() if isinstance(v, dict) and v.get("videoId")
    }

    pending: list[tuple[int, str, str, Path, dict[str, Any], dict[str, Any]]] = []
    for idx, line in enumerate(sorted(ls_res.stdout.splitlines()), start=1):
        sub = line.strip().rstrip("/")
        if not sub:
            continue
        m_code = re.match(r"^(EP\d{2,3})_(.+)$", sub)
        if m_code and (m_code.group(1) in scheduled_ep_codes or m_code.group(2) in scheduled_ep_ids):
            continue
        ep_cache = work_dir / sub
        ep_cache.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rclone", "copyto", f"{args.drive_remote}/{sub}/manifest.json", str(ep_cache / "manifest.json")], check=False)
        mf_p = ep_cache / "manifest.json"
        if not mf_p.exists():
            continue
        mf = json.loads(mf_p.read_text(encoding="utf-8"))
        assert_zero_cta(json.dumps(mf, ensure_ascii=False), sub)
        ep_id = str(mf.get("episodeId") or sub)
        ep_num = infer_ep_num_from_folder(sub, mf, idx)
        if ep_id in scheduled_ep_ids or f"EP{ep_num:02d}" in scheduled_ep_codes:
            continue
        slot_info = get_slot_for_episode_number(ep_num)
        pending.append((ep_num, ep_id, sub, ep_cache, mf, slot_info))

    pending.sort(key=lambda x: x[0])
    if not pending:
        print(
            f"[KarmicGenie Cloud 3x-Daily] All staged episodes on Drive are already scheduled/live "
            f"(count={len(scheduled_ep_ids)})!"
        )
        return

    batch = pending[: args.max_uploads]
    print(f"[KarmicGenie Cloud 3x-Daily] {len(pending)} unscheduled Drive episode(s); target batch={len(batch)}:")
    for ep_num, ep_id, _, _, mf, slot_info in batch:
        pkg = build_seo_package(mf, slot_info)
        print(f"  • EP{ep_num:02d} ({ep_id}) -> {slot_info['publishAtUtc']} ({slot_info['slotCode']}) | {pkg['title']}")

    clients = load_karmicgenie_oauth_clients(Path(args.cred_dir))
    if args.dry_run:
        print(f"[Dry-Run OK] Valid OAuth clients={len(clients)}; pending={len(pending)}.")
        return

    if not clients:
        print(
            "[OAuth Notice] KARMICGENIE_OAUTH_TOKEN awaits refresh; episodes are safely queued for local "
            "headless Studio CDP (`drip_schedule_vedic_stickman_90.py`) or next OAuth token refresh."
        )
        return

    from googleapiclient.http import MediaFileUpload

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    uploaded_now = 0
    client_idx = 0

    for ep_num, ep_id, sub, ep_cache, mf, slot_info in batch:
        if client_idx >= len(clients):
            break
        subprocess.run(["rclone", "copy", f"{args.drive_remote}/{sub}", str(ep_cache)], check=False)
        mp4s = list(ep_cache.glob("*_1080p.mp4"))
        if not mp4s:
            print(f"  [Skip] Missing *_1080p.mp4 in {args.drive_remote}/{sub}")
            continue
        mp4_p = mp4s[0]
        thumb_p = ep_cache / "thumbnail_16x9.jpg"
        pkg = build_seo_package(mf, slot_info)

        target_dt = datetime.datetime.fromisoformat(slot_info["publishAtUtc"].replace("Z", "+00:00"))
        use_publish_at = target_dt > (now_utc + datetime.timedelta(minutes=20))
        status_body: dict[str, Any] = {
            "privacyStatus": "private" if use_publish_at else "public",
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        }
        if use_publish_at:
            status_body["publishAt"] = slot_info["publishAtUtc"]

        while client_idx < len(clients):
            tname, yt = clients[client_idx]
            try:
                req = yt.videos().insert(
                    part="snippet,status",
                    body={
                        "snippet": {
                            "title": pkg["title"],
                            "description": pkg["description"],
                            "tags": pkg["tags"],
                            "categoryId": pkg["categoryId"],
                            "defaultLanguage": "en",
                            "defaultAudioLanguage": "en",
                        },
                        "status": status_body,
                    },
                    media_body=MediaFileUpload(str(mp4_p), chunksize=8 * 1024 * 1024, resumable=True),
                )
                resp = None
                while resp is None:
                    _, resp = req.next_chunk()
                vid = resp["id"]
                if thumb_p.exists() and thumb_p.stat().st_size < 2 * 1024 * 1024:
                    try:
                        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_p))).execute()
                    except Exception as te:
                        print(f"  [Thumbnail Notice] {vid}: {str(te)[:120]}")

                registry["episodes"][ep_id] = {
                    "episodeNumber": ep_num,
                    "episodeCode": f"EP{ep_num:02d}",
                    "episodeId": ep_id,
                    "title": pkg["title"],
                    "videoId": vid,
                    "youtubeUrl": f"https://youtu.be/{vid}",
                    "privacyStatus": "scheduled" if use_publish_at else "public",
                    "scheduledAtIst": slot_info["scheduledAtIst"],
                    "publishAtUtc": slot_info["publishAtUtc"] if use_publish_at else None,
                    "uploadedVia": f"cloud_oauth:{tname}",
                    "scheduledRecordedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                }
                reg_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                subprocess.run(
                    ["rclone", "copyto", str(reg_path), f"{args.drive_remote.rstrip('/')}/schedule_registry.json"],
                    check=False,
                )
                uploaded_now += 1
                print(
                    f"  [Cloud Scheduled OK] EP{ep_num:02d} -> https://youtu.be/{vid} "
                    f"({slot_info['publishAtUtc'] if use_publish_at else 'PUBLIC NOW'})"
                )
                break
            except Exception as exc:
                msg = str(exc)
                if "uploadLimitExceeded" in msg or "exceeded the number of videos" in msg:
                    print(f"[Rolling-24h Cap Reached] Halting cleanly at EP{ep_num:02d} after {uploaded_now} upload(s).")
                    client_idx = len(clients)
                    break
                if "quotaExceeded" in msg or "403" in msg or "429" in msg:
                    print(f"[Quota Rotate] {tname} exhausted; rotating...")
                    client_idx += 1
                else:
                    raise
        mp4_p.unlink(missing_ok=True)

    print(f"[Cloud Summary] Scheduled/Uploaded {uploaded_now} episode(s) in this run.")


if __name__ == "__main__":
    main()

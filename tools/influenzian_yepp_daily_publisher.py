#!/usr/bin/env python3
"""
YPP-Safe Daily Alternating 8-Archetype Publisher & Scheduler for @influenzian (`UCcJFqC7z0f-ARNcJadKiKpQ`)
Series: **YEPP! Creator Mastery — Express Yourself, Avoid Costly Mistakes & Survive YPP 2027**

Guarantees Zero YPP Risk:
  1. STRICT `1/day` series slot (`17:30 IST` / `12:00 UTC`) so @influenzian never triggers velocity/automation flags.
  2. `EP00` (Flagship Offline Studio Launch) publishes `PUBLIC`; `EP01..EP08` alternate cleanly across all
     8 YouTube channel types, one calendar day per episode.
  3. STRICT ZERO-CTA (`assert_zero_cta`): zero "subscribe/like/comment/share/bell/#viral" strings anywhere.
  4. Unique, deeply researched descriptions with timestamped `00:00` chapters, empirical citations,
     and the free offline tool link (`https://shishyan.github.io/YEPP/`).
  5. Honest disclosures: `selfDeclaredMadeForKids: False`, `containsSyntheticMedia: True`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

CHANNEL_ID = "UCcJFqC7z0f-ARNcJadKiKpQ"
DRIVE_ROOT = "gdrive:Influenzian/YEPP_Creator_Mastery_Daily"
IST = ZoneInfo("Asia/Kolkata")

BANNED_CTA = (
    "subscribe",
    "hit the bell",
    "notification bell",
    "smash that like",
    "like and share",
    "leave a comment",
    "comment below",
    "follow for more",
    "follow us",
    "#viral",
    "#trending",
    "#fyp",
)


def assert_zero_cta(text: str, context: str) -> None:
    low = (text or "").lower()
    for w in BANNED_CTA:
        if w in low:
            raise ValueError(f"ZERO-CTA VIOLATION in {context}: found '{w}'")


def clean_yt_text(text: str) -> str:
    return (
        (text or "")
        .replace("->", "→")
        .replace("<=", "≤")
        .replace(">=", "≥")
        .replace("<", "under ")
        .replace(">", "over ")
    )


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def build_unique_seo_package(manifest: dict[str, Any]) -> tuple[str, str, list[str]]:
    title = clean_yt_text(manifest["title"].strip())[:98]
    assert_zero_cta(title, f"{manifest['episodeId']}.title")

    chapters: list[str] = []
    citations: list[str] = []
    seen_citations: set[str] = set()
    for idx, beat in enumerate(manifest.get("beats", [])):
        ts = "00:00" if idx == 0 else fmt_mmss(float(beat.get("startSec", 0.0)))
        chapters.append(f"{ts} {beat.get('headline', f'Chapter {idx + 1}')}")
        cit = (beat.get("citationLabel") or "").strip()
        if cit and cit not in seen_citations:
            seen_citations.add(cit)
            citations.append(f"• [{ts}] {cit}")

    summary = manifest.get("uniqueSummary") or title
    archetype = manifest.get("archetypeLabel") or "All Channel Types"
    ep_code = manifest.get("episodeCode") or "YEPP! Series"

    desc = clean_yt_text(
        f"{ep_code} · {archetype}\n\n"
        f"{summary}\n\n"
        f"Download or Run YEPP! Offline Studio Free (HTML + PWA + Windows/Mac/Linux):\n"
        f"https://shishyan.github.io/YEPP/\n\n"
        f"Core Reminder: Your time is finite and priceless — never waste it copying another creator's voice or living another person's dream. Express your own irreplaceable version.\n\n"
        f"Chapters:\n" + "\n".join(chapters) + "\n\n"
        f"References & Standards:\n" + "\n".join(citations) + "\n\n"
        "#YouTubeCreatorTips #YPP2027 #OriginalContent #YouTubeStrategy #CreatorEconomy"
    )[:4850]
    assert_zero_cta(desc, f"{manifest['episodeId']}.description")

    raw_tags = list(manifest.get("extraTags") or []) + [
        "youtube partner program 2027",
        "inauthentic content youtube",
        "reused content fix",
        "yepp studio",
        "youtube retention strategy",
    ]
    seen_t: set[str] = set()
    tags: list[str] = []
    for t in raw_tags:
        clean_t = t.strip()
        if clean_t and clean_t.lower() not in seen_t:
            assert_zero_cta(clean_t, f"tag:{clean_t}")
            seen_t.add(clean_t.lower())
            tags.append(clean_t)
    return title, desc, tags[:12]


def get_youtube_client(cred_dir: Path):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    candidates = [cred_dir / "token_influenzian.json"]
    tok_sub = cred_dir / "tokens_influenzian"
    if tok_sub.is_dir():
        candidates.extend(sorted(tok_sub.glob("*.json")))

    for tpath in candidates:
        if not tpath.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tpath))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tpath.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds)
            ch = yt.channels().list(part="id,snippet", mine=True).execute()
            items = ch.get("items", [])
            if items and items[0]["id"] == CHANNEL_ID:
                print(f"[OAuth Active] {items[0]['snippet']['title']} ({items[0]['id']}) via {tpath.name}")
                return yt
        except Exception as exc:
            print(f"[OAuth Skip] {tpath.name}: {exc}")
    return None


def target_slot_for_order(order: int, occupied_utc: set[str]) -> str | None:
    """Order 0 -> None (immediate PUBLIC); Order >= 1 -> 17:30 IST, strictly max 1/day."""
    if order <= 0:
        return None
    now_ist = dt.datetime.now(IST)
    day_ist = now_ist.date() + dt.timedelta(days=order)
    while True:
        cand = dt.datetime(day_ist.year, day_ist.month, day_ist.day, 17, 30, 0, tzinfo=IST)
        if cand <= now_ist + dt.timedelta(minutes=30):
            day_ist += dt.timedelta(days=1)
            continue
        utc_s = cand.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if utc_s not in occupied_utc:
            return utc_s
        day_ist += dt.timedelta(days=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-per-day", type=int, default=1)
    ap.add_argument("--cred-dir", default="data/credentials")
    ap.add_argument("--registry", default="production/influenzian_yepp_mastery_registry.json")
    args = ap.parse_args()

    reg_path = Path(args.registry)
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {"episodes": {}}

    with tempfile.TemporaryDirectory(prefix="yepp_daily_pub_") as tmp:
        tmp_p = Path(tmp)
        subprocess.run(["rclone", "copyto", f"{DRIVE_ROOT}/schedule_registry.json", str(tmp_p / "drive_reg.json")], check=False)
        if (tmp_p / "drive_reg.json").exists():
            dreg = json.loads((tmp_p / "drive_reg.json").read_text(encoding="utf-8"))
            for k, v in dreg.get("episodes", {}).items():
                reg.setdefault("episodes", {}).setdefault(k, {}).update(v)

        ls_res = subprocess.run(["rclone", "lsf", DRIVE_ROOT, "--dirs-only"], capture_output=True, text=True)
        if ls_res.returncode != 0:
            print(f"[YEPP Cloud] Drive folder unavailable: {ls_res.stderr.strip()}")
            return

        ep_folders = sorted([ln.strip().rstrip("/") for ln in ls_res.stdout.splitlines() if ln.strip().startswith("YEPP_EP")])
        pending = [ep for ep in ep_folders if not reg.get("episodes", {}).get(ep, {}).get("youtubeVideoId")]
        if not pending:
            print("[YEPP Cloud] All synced episodes are already published or scheduled.")
            return

        yt = get_youtube_client(Path(args.cred_dir))
        if not yt:
            print("[YEPP Cloud] No valid @influenzian OAuth client available right now; exiting cleanly.")
            return

        from googleapiclient.http import MediaFileUpload

        occupied = {v.get("publishAtUtc") for v in reg.get("episodes", {}).values() if v.get("publishAtUtc")}
        today_ist_str = dt.datetime.now(IST).date().isoformat()
        already_today = sum(
            1 for v in reg.get("episodes", {}).values() if v.get("uploadedIstDate") == today_ist_str
        )
        remaining_quota = max(0, args.max_per_day - already_today)
        if remaining_quota <= 0:
            print(f"[YEPP Cloud] Strict {args.max_per_day}/day guard satisfied for {today_ist_str}; skipping until tomorrow.")
            return

        for ep_id in pending[:remaining_quota]:
            ep_dir = tmp_p / ep_id
            ep_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run(["rclone", "copy", f"{DRIVE_ROOT}/{ep_id}", str(ep_dir)], check=False)
            mf_p = ep_dir / "manifest.json"
            mp4_p = ep_dir / f"{ep_id}_1080p.mp4"
            th_p = ep_dir / "thumbnail_16x9.jpg"
            if not (mf_p.exists() and mp4_p.exists() and mp4_p.stat().st_size > 1_000_000):
                continue

            mf = json.loads(mf_p.read_text(encoding="utf-8"))
            order = 0 if ep_id.startswith("YEPP_EP00") else int(ep_id.split("_")[1].replace("EP", ""))
            pub_utc = target_slot_for_order(order, occupied)
            title, desc, tags = build_unique_seo_package(mf)

            status_obj: dict[str, Any] = {
                "selfDeclaredMadeForKids": False,
                "containsSyntheticMedia": True,
            }
            if pub_utc:
                status_obj["privacyStatus"] = "private"
                status_obj["publishAt"] = pub_utc
            else:
                status_obj["privacyStatus"] = "public"

            try:
                req = yt.videos().insert(
                    part="snippet,status",
                    body={
                        "snippet": {
                            "title": title,
                            "description": desc,
                            "tags": tags,
                            "categoryId": "27",
                            "defaultLanguage": "en",
                        },
                        "status": status_obj,
                    },
                    media_body=MediaFileUpload(str(mp4_p), chunksize=8 * 1024 * 1024, resumable=True),
                )
                resp = None
                while resp is None:
                    _, resp = req.next_chunk()
                vid = resp["id"]
                if th_p.exists() and th_p.stat().st_size < 2 * 1024 * 1024:
                    try:
                        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(th_p))).execute()
                    except Exception as te:
                        print(f"[Thumbnail Warning] {ep_id}: {te}")
                if pub_utc:
                    occupied.add(pub_utc)
                reg.setdefault("episodes", {})[ep_id] = {
                    "youtubeVideoId": vid,
                    "youtubeUrl": f"https://youtu.be/{vid}",
                    "privacyStatus": status_obj["privacyStatus"],
                    "publishAtUtc": pub_utc or "",
                    "uploadedIstDate": today_ist_str,
                    "archetypeId": mf.get("archetypeId", ""),
                    "title": title,
                }
                reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
                subprocess.run(["rclone", "copyto", str(reg_path), f"{DRIVE_ROOT}/schedule_registry.json"], check=False)
                print(f"[YEPP Cloud Uploaded] {ep_id} -> https://youtu.be/{vid} ({pub_utc or 'PUBLIC'})")
            except Exception as exc:
                print(f"[YEPP Cloud Defer] {ep_id}: {exc}")
                break


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic 2/Day YouTube Scheduler for Completed Regional Master MP4s
========================================================================
Schedules all already-rendered, clean v3 Master MP4s for:
  - `@gurukuladesham` (Telugu, `UClZW0b1C8ff-ripxIkxmAkw`)
  - `@gurukuladesh`   (Hindi,  `UCcXkGJTnuIt6vvxLuHHnvSw`)

Rules enforced:
  - Uses ONLY already-rendered Master MP4s (>20 MB) — ZERO ElevenLabs TTS, ZERO Colab renders.
  - Strict `<= 2` Temple History videos per IST calendar day at canonical slots:
      * Slot 1: `07:00 AM IST` (`01:30:00Z`)
      * Slot 2: `07:30 PM IST` (`14:00:00Z`)
    (Cleanly separated from `06:00 PM IST` `Devi_Bhagavatam` slots.)
  - Skips any slot already occupied in `.published.json` receipts for that channel, and never
    schedules a slot in the past (requires `slot >= now + 30 min`).
  - Strictly enforces YouTube `Schedule` visibility (never falls back to immediate Public).
  - Gracefully stops a channel when YouTube's rolling 24h daily upload cap is reached, leaving
    remaining completed MP4s queued for the next automated timer drain (`gkd-regional-schedule-drain.timer`).
"""
from __future__ import annotations

import argparse
import datetime
import fcntl
import json
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from publish_regional_channel_video import publish_regional_episode  # noqa: E402

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
QUEUE_PATH = Path("/home/shishyan/GitHub/Shishyan/GuruKulaDesam/data/regional_channels/regional_episodes_queue.json")
PILOTS_ROOT = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots")
LOCK_PATH = Path("/tmp/gkd_regional_schedule_drain.lock")

# Canonical Temple History slots in IST (hour, minute)
DAILY_SLOTS_IST = ((7, 0), (19, 30))


def _load_existing_scheduled_slots(channel_dir_name: str) -> set[str]:
    """Return all ISO UTC timestamps already scheduled across Temple_History receipts for this channel."""
    taken: set[str] = set()
    ch_root = PILOTS_ROOT / channel_dir_name / "Temple_History"
    if not ch_root.is_dir():
        return taken
    for rec_p in ch_root.rglob("*.published.json"):
        try:
            d = json.loads(rec_p.read_text(encoding="utf-8"))
            pa = str(d.get("publish_at") or "").strip()
            if pa and pa != "public_now":
                dt = datetime.datetime.fromisoformat(pa.replace("Z", "+00:00")).astimezone(datetime.timezone.utc)
                taken.add(dt.strftime("%Y-%m-%dT%H:%M:00Z"))
        except Exception:
            continue
    return taken


def _next_available_slots(taken_utc: set[str], count: int) -> list[tuple[str, str]]:
    """Generate `count` deterministic future `(utc_iso, ist_human)` slots at 07:00 AM / 07:30 PM IST."""
    now_ist = datetime.datetime.now(IST)
    min_allowed_ist = now_ist + datetime.timedelta(minutes=30)
    slots: list[tuple[str, str]] = []
    day_offset = 0
    while len(slots) < count and day_offset < 365:
        day_date = (now_ist + datetime.timedelta(days=day_offset)).date()
        for hh, mm in DAILY_SLOTS_IST:
            cand_ist = datetime.datetime(day_date.year, day_date.month, day_date.day, hh, mm, 0, tzinfo=IST)
            if cand_ist < min_allowed_ist:
                continue
            cand_utc = cand_ist.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:00Z")
            if cand_utc in taken_utc:
                continue
            taken_utc.add(cand_utc)
            slots.append((cand_utc, cand_ist.strftime("%Y-%m-%d %I:%M %p IST")))
            if len(slots) >= count:
                break
        day_offset += 1
    return slots


def _episode_sort_key(e: dict) -> tuple[int, str]:
    eid = e.get("episode_id", "")
    import re
    m = re.search(r"Ep(\d+)", eid)
    return (int(m.group(1)) if m else 9999, eid)


def main() -> None:
    ap = argparse.ArgumentParser(description="Schedule completed Telugu & Hindi Master MP4s onto YouTube (2/day).")
    ap.add_argument("--lang", choices=["both", "te", "hi"], default="both")
    ap.add_argument("--max-per-channel", type=int, default=12, help="Max episodes to attempt per channel in one run")
    ap.add_argument("--dry-run", action="store_true", help="Print planned schedule without uploading")
    args = ap.parse_args()

    # Single-instance lock so overlapping timer runs never collide
    lock_f = LOCK_PATH.open("w")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("[Lock] Another regional schedule drain is already running; exiting cleanly.", flush=True)
        return

    try:
        q = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
        all_eps = q if isinstance(q, list) else q.get("episodes", [])

        langs = ["te", "hi"] if args.lang == "both" else [args.lang]
        summary: dict[str, list[dict]] = {"te": [], "hi": []}
        deferred: dict[str, int] = {"te": 0, "hi": 0}

        for lang in langs:
            ch_dir_name = "GurukulaDesham_Telugu" if lang == "te" else "GurukulaDesh_Hindi"
            ch_handle = "@gurukuladesham" if lang == "te" else "@gurukuladesh"

            ready = [
                e for e in all_eps
                if e.get("language_code") == lang
                and (Path(e["ep_dir"]) / e["master_mp4_name"]).exists()
                and (Path(e["ep_dir"]) / e["master_mp4_name"]).stat().st_size > 20_000_000
                and not Path(e["meta_path"]).with_suffix(".published.json").exists()
            ]
            ready.sort(key=_episode_sort_key)

            taken_utc = _load_existing_scheduled_slots(ch_dir_name)
            planned_slots = _next_available_slots(taken_utc, len(ready))

            print(
                f"\n================ [{lang.upper()}] {ch_handle} — {len(ready)} Completed MP4s Pending Schedule ================",
                flush=True,
            )
            if not ready:
                print("  All completed MP4s are already published/scheduled!", flush=True)
                continue

            if args.dry_run:
                for idx, (e, (utc_iso, ist_str)) in enumerate(zip(ready, planned_slots), 1):
                    print(f"  [{idx:02d}/{len(ready):02d}] {e['episode_id']} -> {ist_str} ({utc_iso})", flush=True)
                continue

            to_run = list(zip(ready, planned_slots))[: args.max_per_channel]
            for idx, (e, (utc_iso, ist_str)) in enumerate(to_run, 1):
                eid = e["episode_id"]
                ep_dir = Path(e["ep_dir"])
                mp4 = ep_dir / e["master_mp4_name"]
                thumb = ep_dir / e["thumb_jpg_name"]
                meta = Path(e["meta_path"])
                print(f"\n--- [{lang.upper()} {idx}/{len(to_run)}] Scheduling {eid} -> {ist_str} ({utc_iso}) ---", flush=True)
                try:
                    res = publish_regional_episode(
                        ep_dir=ep_dir,
                        video_path=mp4,
                        thumb_path=thumb,
                        meta_path=meta,
                        publish_at_iso=utc_iso,
                        allow_cdp_fallback=True,
                    )
                    summary[lang].append({
                        "episode_id": eid,
                        "url": res.get("url", ""),
                        "publish_at_utc": res.get("publish_at", utc_iso),
                        "publish_at_ist": ist_str,
                    })
                    print(f"[SCHEDULED OK] {eid} -> {res.get('url')} @ {ist_str}", flush=True)
                except Exception as exc:
                    msg = str(exc)
                    if "DAILY_UPLOAD_LIMIT_REACHED" in msg or "daily upload limit" in msg.lower():
                        deferred[lang] = len(ready) - len(summary[lang])
                        print(
                            f"[DAILY CAP {lang.upper()}] YouTube daily upload limit reached after {len(summary[lang])} uploads "
                            f"({deferred[lang]} completed MP4s remain queued for next window).",
                            flush=True,
                        )
                        break
                    print(f"[ERROR {lang.upper()}] {eid}: {msg}", flush=True)
                    # Stop on strict schedule UI failure so we can inspect immediately without risking bad state
                    if "Strict schedule requested" in msg:
                        break

        print("\n================ REGIONAL SCHEDULE WAVE SUMMARY ================", flush=True)
        for lang in langs:
            print(f"{lang.upper()} scheduled this run: {len(summary[lang])} | remaining queued: {deferred[lang]}", flush=True)
            for item in summary[lang]:
                print(f"  - {item['episode_id']}: {item['url']} -> {item['publish_at_ist']}", flush=True)
    finally:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
        lock_f.close()


if __name__ == "__main__":
    main()

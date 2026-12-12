#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
"நன்றி மறவோம்!" — Daily Ruling Deity Gratitude, Mantra/Pathigam & Karmic Debt-Pacification Series
=================================================================================================
Channel: `@guru-kula-desam` (`UCPqB1A_WzpLJec6q69BOO3Q` — குரு குல தேசம் (Guru Kula Desam))

Features:
  1. Astronomical Tamil Panchangam Alignment (`1` or `<= 2` posts/day, default `1` sacred morning
     gratitude post at `06:15 AM IST`, or optional `2`/day with `06:15 AM` Weekday/Graha Lord +
     `06:15 PM` Tithi/Nakshatra/Pancha-Rina Deity):
     - Computes the exact Tamil Solar Month/Day, Weekday, Paksham, Tithi, and Nakshatra for each date.
     - Matches the day's ruling divine force (Weekday Lord / Tithi Deity / Nakshatra Deity / Pancha-Maha-Rina)
       without repeating the same profile on consecutive days.
  2. Authentic Canonical Tamil Thuthi / Pathigam & Rina-Vimochana (Pending Debt Pacification):
     - Explains the unseen divine/karmic debts (`தேவ கடன்`, `ரிஷி கடன்`, `பித்ரு கடன்`, `பூத கடன்`,
       `மனுஷ்ய கடன்`, `பொருள் மற்றும் வாக்குக் கடன்`) governed by that day's presiding Deity,
       quotes the authentic canonical Tamil sacred stanza (Tevaram, Thiruvasagam, Divya Prabandham,
       Thiruppugazh, Kandar Anubhuthi, Abhirami Anthathi, Thirumandhiram, Thiruvarutpa) + Moola Mantra,
       and provides simple, non-superstitious daily gratitude Sadhana steps.
  3. Authentic Sacred Imagery (`1:1` Square):
     - Harvests verified Wikimedia Commons Chola bronze / granite temple deity sculpture photography
       (`1080x1080` `1:1`) paired with a `1:1` photorealistic South Indian lamp-lit sacred gratitude artwork.
  4. Verified Native YouTube Cloud Pre-Scheduling (`ytd-date-time-picker-renderer`):
     - Publishes today's post live (`--publish-today`) and pre-schedules upcoming days genuinely into
       YouTube's `SCHEDULED` tab (`#date-picker` -> `input#textbox` + `#time-picker` -> `#time-listbox`).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from aalaya_vishesham_daily_series import (  # noqa: E402
    GKD_CHANNEL_ID,
    TRADITION_SACRED_FALLBACKS,
    derive_day_occasion_tags,
    harvest_real_temple_photos_1x1,
    launch_signed_in_profile2_cdp,
    publish_slot_live,
    schedule_slot_youtube_cloud,
)
from community_post_visual_cards import (  # noqa: E402
    build_mobile_first_header,
    compact_subject_ta,
    render_summary_slide_1x1,
    stamp_hero_banner_1x1,
)
from publish_daily_gkd_community_post import strip_decorative_unicode  # noqa: E402
from tdl_astro_panchangam_builder import get_daily_astro_context  # noqa: E402

CATALOG_PATH = REPO_ROOT / "data" / "nandri_maravom" / "nandri_maravom_master_catalog.json"
_LOCAL_GDRIVE_ROOT = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/nandri-maravom")
ASSETS_ROOT = _LOCAL_GDRIVE_ROOT if _LOCAL_GDRIVE_ROOT.parent.exists() else Path("/tmp/gkd_nandri_maravom_assets")
RCLONE_REMOTE_BASE = "gdrive:GuruKulaDesam/Assets/nandri-maravom"

SLOT_SPECS = [
    {
        "slot_num": 1,
        "slot_key": "slot1_dawn_gratitude",
        "edition_ta": "வைகறை நன்றி வழிபாடு",
        "schedule_time_12h": "6:15 AM",
    },
    {
        "slot_num": 2,
        "slot_key": "slot2_dusk_rinahara",
        "edition_ta": "மாலை கடன் நிவர்த்தித் துதி",
        "schedule_time_12h": "6:15 PM",
    },
]

WEEKDAY_DEITY_ID = {
    0: "monday_chandra_somasundarar",
    1: "tuesday_angaraka_rina_vimochana_murugan",
    2: "wednesday_budha_hayagriva_perumal",
    3: "thursday_guru_dakshinamurthy",
    4: "friday_sukra_mahalakshmi_ambikai",
    5: "saturday_sani_neeladevi_venkateswara",
    6: "sunday_surya_sivasuryanarayana",
}


def load_nandri_catalog() -> list[dict[str, Any]]:
    if not CATALOG_PATH.exists():
        raise FileNotFoundError(f"Missing Nandri Maravom catalog: {CATALOG_PATH}")
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def plan_daily_gratitude_posts(
    start_dt: datetime.date,
    num_days: int,
    max_per_day: int = 1,
    catalog: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Deterministically selects `max_per_day` (`1` or `2`) Panchangam-governed Deity / Rina-hara
    gratitude profiles per day across `[start_dt .. start_dt + num_days - 1]`.
    """
    assert 1 <= max_per_day <= 2, "Strictly 1 or 2 posts/day allowed"
    entries = catalog or load_nandri_catalog()
    by_id = {e["deity_id"]: e for e in entries}

    seed_start = start_dt - datetime.timedelta(days=14)
    total_span = (start_dt - seed_start).days + num_days
    recent_ids: list[str] = []
    usage_counts: dict[str, int] = {e["deity_id"]: 0 for e in entries}
    out_plan: list[dict[str, Any]] = []

    for offset in range(total_span):
        dt = seed_start + datetime.timedelta(days=offset)
        ds = dt.isoformat()
        astro = get_daily_astro_context(ds)
        tags, panchangam_line = derive_day_occasion_tags(astro)
        wd_deity_id = WEEKDAY_DEITY_ID[dt.weekday()]

        chosen_today: list[dict[str, Any]] = []
        for slot_idx in range(max_per_day):
            best_score = -10_000.0
            best_entry = None

            for idx, e in enumerate(entries):
                did = e["deity_id"]
                if any(c["deity_id"] == did for c in chosen_today):
                    continue
                score = 0.0
                if did in recent_ids[-12:]:
                    dist = len(recent_ids[-12:]) - recent_ids[-12:].index(did)
                    score -= (16.0 - dist) * 6.0

                triggers = e.get("panchangam_triggers") or []
                for tag in tags:
                    if any(tag in trig or trig in tag for trig in triggers):
                        score += 24.0
                        if tag in (
                            "அமாவாசை", "பௌர்ணமி", "பிரதோஷம்", "ஏகாதசி", "சஷ்டி",
                            "சங்கடஹர சதுர்த்தி", "சதுர்த்தி", "தேய்பிறை அஷ்டமி", "அஷ்டமி",
                            "நவமி", "பஞ்சமி", "திருவாதிரை", "திருவோணம்", "கார்த்திகை", "பூசம்",
                        ):
                            score += 26.0

                if slot_idx == 0 and did == wd_deity_id:
                    score += 22.0
                elif slot_idx == 1 and e.get("ruling_aspect_type") in ("tithi", "nakshatra_special", "rina_cosmic"):
                    score += 18.0

                score -= usage_counts[did] * 13.0
                score -= idx * 0.05
                if score > best_score:
                    best_score = score
                    best_entry = e

            assert best_entry is not None
            chosen_today.append(best_entry)
            recent_ids.append(best_entry["deity_id"])
            usage_counts[best_entry["deity_id"]] += 1

        if dt >= start_dt:
            out_plan.append(
                {
                    "date": ds,
                    "date_obj": dt,
                    "astro": astro,
                    "panchangam_line": panchangam_line,
                    "slots": [
                        {
                            **SLOT_SPECS[s_i],
                            "deity": chosen_today[s_i],
                        }
                        for s_i in range(max_per_day)
                    ],
                }
            )
    return out_plan


def format_nandri_maravom_post(day_entry: dict[str, Any], slot_entry: dict[str, Any]) -> str:
    """Formats a zero-emoji, zero-CTA, mobile-first literary Tamil 'நன்றி மறவோம்!' post."""
    d = slot_entry["deity"]
    panchangam_line = day_entry["panchangam_line"]

    opening_header = build_mobile_first_header(
        series_ta="நன்றி மறவோம்!",
        subject_ta=d["deity_title_ta"],
        contents_cue_ta="கடன் நிவர்த்தி மூல மந்திரம், அருட்பதிகம் மற்றும் வழிபாடு உள்ளே ->",
        sub_context_ta=f"இன்றைய பஞ்சாங்க ஆட்சி: {panchangam_line}",
    )

    sections = [
        opening_header,
        f"இன்றைய அதிபதி: {d['deity_title_ta']}",
        f"தெய்வீக அருளாட்சியும் நன்றி உணர்வும்:\n{d['divine_governance_ta'].strip()}",
        "தீர்க்கப்படும் நுண்ணிய கடன்களும் தோஷ நிவர்த்தியும்:\n" + "\n".join(d["rina_debt_explained_ta"]),
        f"நன்றி சமர்ப்பண மூல மந்திரம்:\n{d['sacred_mantra_ta'].strip()}",
        f"கடன் தீர்க்கும் அருட்பதிகம் / துதி ({d['thuthi_source_ta']}):\n{d['sacred_thuthi_or_pathigam_ta'].strip()}",
        f"பதிகப் பொருளும் நிவர்த்தி மரபும்:\n{d['thuthi_meaning_and_pacification_ta'].strip()}",
        "இன்றைய எளிய நன்றி வழிபாட்டு முறை:\n" + "\n".join(d["gratitude_sadhana_steps_ta"]),
        "எந்நன்றி கொன்றார்க்கும் உய்வுண்டாம் உய்வில்லை செய்ந்நன்றி கொன்ற மகற்கு. திருச்சிற்றம்பலம். சிவாயநம.",
    ]
    cleaned = strip_decorative_unicode("\n\n".join(sections)).strip()
    assert len(cleaned) <= 4850, f"Post too long ({len(cleaned)} chars) for {d['deity_id']}"
    return cleaned


def ensure_deity_images_1x1(deity: dict[str, Any], cache_dir: Path) -> list[Path]:
    """
    Prepares 2 `1:1` (`1080x1080`) sacred images per 'நன்றி மறவோம்!' post:
      1. `sacred_art_01.jpg`: Context-matched `1:1` South Indian sacred lamp/deity artwork.
      2. `real_sculpture_02.jpg`: Authentic Wikimedia Commons Chola bronze / granite temple sculpture photo.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    art_out = cache_dir / "sacred_art_01.jpg"
    did = deity["deity_id"]

    if not art_out.exists() or art_out.stat().st_size < 25_000:
        trad = deity.get("tradition_art_key", "saiva")
        pool = TRADITION_SACRED_FALLBACKS.get(trad, TRADITION_SACRED_FALLBACKS["saiva"])
        pick_name = pool[sum(ord(c) for c in did) % len(pool)]
        src = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/tdl_community_artworks") / pick_name
        if src.exists():
            im = Image.open(src).convert("RGB")
            sq = ImageOps.fit(im, (1080, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
            sq.save(art_out, "JPEG", quality=91, optimize=True)

    pseudo_temple = {
        "temple_id": did,
        "temple_name_en": deity["deity_name_en"],
        "wikipedia_url": "",
        "wikimedia_search_query": deity.get("wikimedia_search_query") or f"{deity['deity_name_en']} Chola bronze temple sculpture",
    }
    real_photos = harvest_real_temple_photos_1x1(pseudo_temple, cache_dir, target_count=1)

    imgs: list[Path] = []
    if art_out.exists():
        imgs.append(art_out)
    imgs.extend(real_photos)
    return imgs


def prepare_nandri_slot(day_entry: dict[str, Any], slot_entry: dict[str, Any], sync_drive: bool = True) -> dict[str, Any]:
    ds = day_entry["date"]
    skey = slot_entry["slot_key"]
    deity = slot_entry["deity"]
    did = deity["deity_id"]

    cache_dir = ASSETS_ROOT / "deity_media" / did
    day_slot_dir = ASSETS_ROOT / "daily_posts" / ds / skey
    day_slot_dir.mkdir(parents=True, exist_ok=True)

    if shutil.which("rclone") and not (cache_dir / "sacred_art_01.jpg").exists():
        subprocess.run(
            ["rclone", "copy", f"{RCLONE_REMOTE_BASE}/deity_media/{did}/", str(cache_dir)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    post_text = format_nandri_maravom_post(day_entry, slot_entry)
    txt_path = day_slot_dir / f"nandri_maravom_{ds}_{skey}.txt"
    txt_path.write_text(post_text + "\n", encoding="utf-8")

    raw_imgs = ensure_deity_images_1x1(deity, cache_dir)
    for old_f in day_slot_dir.glob("img_*.jpg"):
        old_f.unlink(missing_ok=True)

    staged_imgs: list[Path] = []
    hero_bg = raw_imgs[0] if raw_imgs else None
    if hero_bg and hero_bg.exists():
        slide1 = day_slot_dir / "img_01_hero_banner.jpg"
        stamp_hero_banner_1x1(
            hero_bg,
            slide1,
            series_badge_ta="நன்றி மறவோம்! | கடன் நிவர்த்தி வழிபாடு",
            title_ta=compact_subject_ta(deity["deity_title_ta"], 50),
            subtitle_ta="மூல மந்திரம் | அருட்பதிகம் | எளிய நன்றி வழிபாடு ->",
        )
        staged_imgs.append(slide1)

        slide2 = day_slot_dir / "img_02_mantra_pathigam_card.jpg"
        render_summary_slide_1x1(
            hero_bg,
            slide2,
            series_badge_ta="நன்றி மறவோம்! | அருட்பதிகம் மற்றும் மந்திரம்",
            title_ta=compact_subject_ta(deity["deity_title_ta"], 54),
            meta_line_ta=deity["thuthi_source_ta"],
            sections=[
                ("நன்றி சமர்ப்பண மூல மந்திரம்:", [deity["sacred_mantra_ta"]]),
                ("கடன் தீர்க்கும் அருட்பதிகம்:", deity["sacred_thuthi_or_pathigam_ta"].splitlines()),
                ("இன்றைய எளிய நன்றி வழிபாடு:", deity["gratitude_sadhana_steps_ta"][:2]),
            ],
        )
        staged_imgs.append(slide2)

    for idx, src in enumerate(raw_imgs, start=3):
        dst = day_slot_dir / f"img_{idx:02d}_{src.name}"
        shutil.copy2(src, dst)
        staged_imgs.append(dst)

    meta = {
        "date": ds,
        "slot_num": slot_entry["slot_num"],
        "slot_key": skey,
        "edition_ta": slot_entry["edition_ta"],
        "schedule_time_12h": slot_entry["schedule_time_12h"],
        "deity_id": did,
        "temple_name_ta": deity["deity_title_ta"],
        "deity_title_ta": deity["deity_title_ta"],
        "thuthi_source_ta": deity["thuthi_source_ta"],
        "panchangam_line": day_entry["panchangam_line"],
        "char_count": len(post_text),
        "images": [p.name for p in staged_imgs],
    }
    (day_slot_dir / "slot_metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if sync_drive and shutil.which("rclone"):
        subprocess.run(
            ["rclone", "copy", str(cache_dir), f"{RCLONE_REMOTE_BASE}/deity_media/{did}/"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["rclone", "copy", str(day_slot_dir), f"{RCLONE_REMOTE_BASE}/daily_posts/{ds}/{skey}/"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    return {
        "meta": meta,
        "post_text": post_text,
        "post_txt_path": txt_path,
        "images": staged_imgs,
        "day_slot_dir": day_slot_dir,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="'நன்றி மறவோம்!' Daily Gratitude & Debt-Pacification Community Post Series")
    ap.add_argument("--start-date", default="", help="YYYY-MM-DD (defaults to today IST)")
    ap.add_argument("--days", type=int, default=14, help="Number of days to materialize (default: 14)")
    ap.add_argument("--max-per-day", type=int, default=1, help="Posts per day (1 or 2; default: 1 daily gratitude post)")
    ap.add_argument("--no-drive-sync", action="store_true")
    ap.add_argument("--publish-today", action="store_true")
    ap.add_argument("--schedule-future-days", type=int, default=0)
    ap.add_argument("--cloud-headless", action="store_true")
    ap.add_argument("--storage-state", default="")
    ap.add_argument("--max-ops", type=int, default=30, help="Max live+scheduled posts to submit in one run before saving & yielding")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    if args.max_per_day < 1 or args.max_per_day > 2:
        raise SystemExit("ERROR: --max-per-day must be 1 or 2.")

    ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    start_dt = datetime.date.fromisoformat(args.start_date) if args.start_date else ist_now.date()

    ASSETS_ROOT.mkdir(parents=True, exist_ok=True)
    manifest_path = ASSETS_ROOT / "NANDRI_MARAVOM_MANIFEST.json"
    if shutil.which("rclone"):
        remote_tmp = Path("/tmp/_remote_nandri_manifest.json")
        remote_tmp.unlink(missing_ok=True)
        subprocess.run(
            ["rclone", "copyto", f"{RCLONE_REMOTE_BASE}/NANDRI_MARAVOM_MANIFEST.json", str(remote_tmp)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if remote_tmp.exists():
            if not manifest_path.exists():
                shutil.copy2(remote_tmp, manifest_path)
            else:
                try:
                    loc_m = json.loads(manifest_path.read_text(encoding="utf-8"))
                    rem_m = json.loads(remote_tmp.read_text(encoding="utf-8"))
                    for r_ds, r_slots in (rem_m.get("days") or {}).items():
                        loc_m.setdefault("days", {}).setdefault(r_ds, {})
                        for r_sk, r_rec in (r_slots or {}).items():
                            l_rec = loc_m["days"][r_ds].get(r_sk, {})
                            if r_rec.get("status") in ("published_live", "scheduled_youtube_cloud") and l_rec.get("status") not in ("published_live", "scheduled_youtube_cloud"):
                                loc_m["days"][r_ds][r_sk] = r_rec
                    manifest_path.write_text(json.dumps(loc_m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                except Exception:
                    pass

    total_days = max(args.days, args.schedule_future_days + 1)
    plan = plan_daily_gratitude_posts(start_dt, total_days, max_per_day=args.max_per_day)

    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.exists()
        else {"series": "நன்றி மறவோம்!", "channel_id": GKD_CHANNEL_ID, "max_per_day": args.max_per_day, "days": {}}
    )
    manifest["series"] = "நன்றி மறவோம்!"

    pkgs_by_day: dict[str, list[dict[str, Any]]] = {}
    print(f"[நன்றி மறவோம்!] Materializing {len(plan)} days x {args.max_per_day} post(s)/day...")
    for day_entry in plan:
        ds = day_entry["date"]
        pkgs_by_day[ds] = []
        manifest["days"].setdefault(ds, {})
        for slot_entry in day_entry["slots"]:
            skey = slot_entry["slot_key"]
            pkg = prepare_nandri_slot(day_entry, slot_entry, sync_drive=not args.no_drive_sync)
            pkgs_by_day[ds].append(pkg)
            prev = manifest["days"][ds].get(skey, {})
            if prev.get("status") not in ("published_live", "scheduled_youtube_cloud"):
                for rname in ("published_receipt.json", "scheduled_receipt.json"):
                    rp = pkg["day_slot_dir"] / rname
                    if rp.exists():
                        prev = json.loads(rp.read_text(encoding="utf-8"))
                        break
            manifest["days"][ds][skey] = {
                **pkg["meta"],
                "status": prev.get("status", "staged"),
                "url": prev.get("url"),
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            print(f"  [{ds} · {skey}] {pkg['meta']['deity_title_ta']} ({len(pkg['images'])} imgs · {pkg['meta']['char_count']} chars)")

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.publish_today or args.schedule_future_days > 0:
        from playwright.sync_api import sync_playwright

        if args.cloud_headless and (not args.storage_state or not Path(args.storage_state).exists()):
            print("[Cloud Notice] --cloud-headless without storage_state; staged & synced to Google Drive.")
        else:
            chrome_proc, cdp_endpoint, tmp_prof_dir = (None, "", None)
            if not args.cloud_headless:
                chrome_proc, cdp_endpoint, tmp_prof_dir = launch_signed_in_profile2_cdp()
            try:
                with sync_playwright() as p:
                    if args.cloud_headless:
                        browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
                        ctx = browser.new_context(
                            storage_state=args.storage_state,
                            viewport={"width": 1600, "height": 1050},
                            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
                        )
                    else:
                        browser = p.chromium.connect_over_cdp(cdp_endpoint)
                        ctx = browser.contexts[0]
                    page = ctx.new_page()
                    page.set_extra_http_headers(
                        {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"}
                    )
                    page.set_default_timeout(35000)
                    try:
                        ops_done = 0
                        hit_cap = False
                        if args.publish_today:
                            today_ds = start_dt.isoformat()
                            for pkg in pkgs_by_day.get(today_ds, []):
                                skey = pkg["meta"]["slot_key"]
                                rec = manifest["days"].get(today_ds, {}).get(skey, {})
                                if rec.get("status") in ("published_live", "scheduled_youtube_cloud") and not args.dry_run:
                                    print(f"  [Skip] {today_ds} {skey} already {rec.get('status')}: {rec.get('url')}")
                                    continue
                                try:
                                    url = publish_slot_live(page, pkg, dry_run=args.dry_run)
                                except Exception as e:
                                    if "RATE_LIMITED" in str(e) or "cap" in str(e).lower():
                                        print(f"  [Yield] Daily cap reached during live publish ({e}); saving progress cleanly.")
                                        hit_cap = True
                                        break
                                    raise
                                print(f"  [LIVE] {today_ds} {skey} -> {url}")
                                ops_done += 1
                                if not args.dry_run:
                                    manifest["days"][today_ds][skey].update(
                                        {
                                            "status": "published_live",
                                            "url": url,
                                            "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                        }
                                    )
                                    (pkg["day_slot_dir"] / "published_receipt.json").write_text(
                                        json.dumps(manifest["days"][today_ds][skey], ensure_ascii=False, indent=2),
                                        encoding="utf-8",
                                    )
                                    manifest_path.write_text(
                                        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                                    )
                                    time.sleep(12)

                        if args.schedule_future_days > 0 and not hit_cap:
                            for offset in range(1, args.schedule_future_days + 1):
                                if hit_cap or (args.max_ops and ops_done >= args.max_ops):
                                    print(f"  [Yield] Reached {ops_done} operations in this run; next cron pass will top up remaining buffer.")
                                    break
                                f_dt = start_dt + datetime.timedelta(days=offset)
                                f_ds = f_dt.isoformat()
                                for pkg in pkgs_by_day.get(f_ds, []):
                                    if args.max_ops and ops_done >= args.max_ops:
                                        break
                                    skey = pkg["meta"]["slot_key"]
                                    rec = manifest["days"].get(f_ds, {}).get(skey, {})
                                    if rec.get("status") in ("published_live", "scheduled_youtube_cloud") and not args.dry_run:
                                        print(f"  [Skip] {f_ds} {skey} already {rec.get('status')}")
                                        continue
                                    sched_uri = None
                                    for attempt in range(2):
                                        try:
                                            sched_uri = schedule_slot_youtube_cloud(page, pkg, f_dt, dry_run=args.dry_run)
                                            break
                                        except Exception as e:
                                            if "RATE_LIMITED" in str(e):
                                                print(f"  [Yield] YouTube 24h scheduling cap reached on {f_ds} {skey} ({e}); saving state cleanly.")
                                                hit_cap = True
                                                break
                                            if attempt == 0:
                                                print(f"    [Retry] {f_ds} {skey} after UI stall: {e}")
                                                page.goto("https://www.youtube.com/@guru-kula-desam/posts", wait_until="domcontentloaded", timeout=45000)
                                                page.wait_for_timeout(3500)
                                            else:
                                                print(f"  [Yield] Stopping cleanly on {f_ds} {skey} after UI retry ({e}).")
                                                hit_cap = True
                                                break
                                    if hit_cap or not sched_uri:
                                        break
                                    print(
                                        f"  [SCHEDULED ON YOUTUBE CLOUD] {f_ds} @ {pkg['meta']['schedule_time_12h']} IST "
                                        f"({pkg['meta']['deity_title_ta']}) -> {sched_uri}"
                                    )
                                    ops_done += 1
                                    if not args.dry_run:
                                        manifest["days"][f_ds][skey].update(
                                            {
                                                "status": "scheduled_youtube_cloud",
                                                "url": sched_uri,
                                                "scheduled_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                            }
                                        )
                                        (pkg["day_slot_dir"] / "scheduled_receipt.json").write_text(
                                            json.dumps(manifest["days"][f_ds][skey], ensure_ascii=False, indent=2),
                                            encoding="utf-8",
                                        )
                                        manifest_path.write_text(
                                            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                                        )
                                        time.sleep(8)
                    finally:
                        try:
                            page.close()
                        except Exception:
                            pass
            finally:
                if chrome_proc:
                    try:
                        chrome_proc.terminate()
                        chrome_proc.wait(timeout=4)
                    except Exception:
                        try:
                            chrome_proc.kill()
                        except Exception:
                            pass
                if tmp_prof_dir:
                    shutil.rmtree(tmp_prof_dir, ignore_errors=True)

    if shutil.which("rclone"):
        subprocess.run(
            ["rclone", "copyto", str(manifest_path), f"{RCLONE_REMOTE_BASE}/NANDRI_MARAVOM_MANIFEST.json"],
            check=False,
        )
        subprocess.run(
            ["rclone", "copy", str(ASSETS_ROOT / "daily_posts"), f"{RCLONE_REMOTE_BASE}/daily_posts/"],
            check=False,
        )
    print(f"[Done] Manifest updated -> {manifest_path}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
"இந்நாள், நன்னாள்!" — Daily Temple Alankaram, Abhishekam, Darshan & Pilgrimage Guide Series
===========================================================================================
Channel: `@guru-kula-desam` (`UCPqB1A_WzpLJec6q69BOO3Q` — குரு குல தேசம் (Guru Kula Desam))

Features:
  1. Strict Max 2 Posts / Day (`--max-per-day 2`):
     - Slot 1 (Morning Edition · `07:30 AM IST`): Primary Panchangam-aligned temple (matching the day's
       Tithi / Nakshatra / Weekday / Margazhi alignment) + 2 companion temples performing special rituals.
     - Slot 2 (Evening Edition · `05:00 PM IST`): Distinct tradition/region historic temple + 2 companion
       temples so no two traditions or temples collide on the same day or within a 18-day rolling window.
  2. Multi-Image Visual Suite (Actual Real Temple Photos + `1:1` Sacred Artwork):
     - Image 1 & 2 (`real_01.jpg`, `real_02.jpg`): Authentic high-resolution photographs of the actual
       temple harvested from Wikipedia / Wikimedia Commons and framed cleanly into `1080x1080` (`1:1`).
     - Image 3 (`sacred_art_03.jpg`): Photorealistic `1:1` (`1024x1024`) South Indian sacred lamp-lit
       Alankaram / Abhishekam artwork generated via `gflow-headless image t2i --aspect 1:1 --model nano-pro`.
  3. Dual Publishing & Cloud Pre-Scheduling Modes:
     - `--publish-today`: Publishes today's pending slot(s) (`<= 2`) immediately via headless Chrome CDP
       (`127.0.0.1:9225` or `--cloud-headless --storage-state`) with strict feed `/post/Ugk...` verification.
     - `--schedule-days N`: Pre-schedules the next `N` days (`2` posts/day at `7:30 AM` & `5:00 PM IST`)
       directly into YouTube's native first-party **`Schedule post` (`SCHEDULED` tab)** so Google's servers
       publish every day on autopilot even when the workstation is powered off!
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from community_post_visual_cards import (  # noqa: E402
    build_mobile_first_header,
    compact_subject_ta,
    render_summary_slide_1x1,
    stamp_hero_banner_1x1,
)
from publish_daily_gkd_community_post import strip_decorative_unicode  # noqa: E402
from tdl_astro_panchangam_builder import get_daily_astro_context  # noqa: E402

GKD_CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"
POSTS_URL = f"https://www.youtube.com/channel/{GKD_CHANNEL_ID}/posts"
DEFAULT_CDP_URL = os.environ.get("YT_CDP_URL", "http://127.0.0.1:9225")

CATALOG_PATH = REPO_ROOT / "data" / "aalaya_vishesham" / "temples_master_catalog.json"
_LOCAL_GDRIVE_ROOT = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/aalaya-vishesham")
ASSETS_ROOT = _LOCAL_GDRIVE_ROOT if _LOCAL_GDRIVE_ROOT.parent.exists() else Path("/tmp/gkd_aalaya_vishesham_assets")
RCLONE_REMOTE_BASE = "gdrive:GuruKulaDesam/Assets/aalaya-vishesham"

WIKIMEDIA_UA = {
    "User-Agent": "GuruKulaDesamHeritageArchive/1.0 (https://youtube.com/@guru-kula-desam; nagaraj957@gmail.com)"
}
BANNED_IMAGE_TOKENS = (
    "_map", "map_", "locator", "location_map", "icon", "logo", "symbol", "flag",
    "coat_of_arms", "diagram", "floor_plan", "plan_of", ".svg", "signature", "stamp",
    "ambox", "commons-logo", "painting", "drawing", "sketch", "lithograph", "engraving",
    "manuscript", "inscription", "coin", "statue_in_museum", "collage", "montage",
    "_all.", " all.", "composite",
)

SLOT_SPECS = [
    {
        "slot_num": 1,
        "slot_key": "slot1_morning",
        "edition_ta": "காலை வழிபாட்டுச் சிறப்பிதழ்",
        "schedule_time_12h": "7:30 AM",
    },
    {
        "slot_num": 2,
        "slot_key": "slot2_evening",
        "edition_ta": "மாலை சாயரட்சைச் சிறப்பிதழ்",
        "schedule_time_12h": "5:00 PM",
    },
]

# Preferred tradition pairing by weekday (0=Mon .. 6=Sun)
WEEKDAY_TRADITION_PREF = {
    0: ("saiva", "vaishnava"),       # Monday: Somavara Shiva + Divya Desam
    1: ("kaumara", "navagraha"),     # Tuesday: Murugan + Sevvai/Shakta
    2: ("vaishnava", "shakta"),      # Wednesday: Perumal + Saraswathi/Amman
    3: ("navagraha", "saiva"),       # Thursday: Guru Sthalam + Siddhar/Shiva
    4: ("shakta", "saiva"),          # Friday: Amman Shakta Peetham + Shiva-Sakthi
    5: ("vaishnava", "navagraha"),   # Saturday: Perumal + Saniswaran/Pilgrimage
    6: ("navagraha", "kaumara"),     # Sunday: Suriyanar/Rahu-Ketu + Murugan
}


def load_temple_catalog() -> list[dict[str, Any]]:
    if not CATALOG_PATH.exists():
        raise FileNotFoundError(f"Missing temple catalog: {CATALOG_PATH}")
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def derive_day_occasion_tags(astro: dict[str, Any]) -> tuple[list[str], str]:
    """Extract astronomical Panchangam match tags and a clean literary Tamil occasion banner."""
    tags: list[str] = []
    wd_ta = astro.get("wd_ta", "")
    m_ta = astro.get("m_ta", "")
    paksha_ta = astro.get("paksha_ta", "")
    t_morn = astro.get("tithi_ta", "")
    t_eve = astro.get("tithi_eve_ta", "")
    n_morn = astro.get("nak_ta", "")
    n_eve = astro.get("nak_eve_ta", "")

    for tok in (wd_ta, m_ta, t_morn, t_eve, n_morn, n_eve):
        if tok and tok not in tags:
            tags.append(tok)

    # Derived sacred observances (Pradosham = Trayodashi evening, Pournami, Amavasai, Ekadashi, Sashti, Sankatahara Chaturthi, Krittikai, Thiruvonam, Thiruvathirai)
    special_badges: list[str] = []
    if "திரயோதசி" in (t_morn, t_eve):
        tags.insert(0, "பிரதோஷம்")
        special_badges.append("பிரதோஷ நந்தி மற்றும் சிவபெருமான் சிறப்பு அபிஷேக நன்னாள்")
    if "பௌர்ணமி" in (t_morn, t_eve):
        tags.insert(0, "பௌர்ணமி")
        special_badges.append("பௌர்ணமி கிரிவலம் மற்றும் அம்பிகை சிறப்பு அலங்கார நன்னாள்")
    if "அமாவாசை" in (t_morn, t_eve):
        tags.insert(0, "அமாவாசை")
        special_badges.append("அமாவாசை தீர்த்த நீராடல் மற்றும் சிறப்பு வழிபாட்டு நன்னாள்")
    if "ஏகாதசி" in (t_morn, t_eve):
        tags.insert(0, "ஏகாதசி")
        special_badges.append("ஏகாதசி பெருமாள் சிறப்புத் திருமஞ்சன நன்னாள்")
    if "சஷ்டி" in (t_morn, t_eve):
        tags.insert(0, "சஷ்டி")
        special_badges.append("சஷ்டி முருகப்பெருமான் சண்முகார்ச்சனை மற்றும் பஞ்சாமிர்த அபிஷேக நன்னாள்")
    if "சங்கடஹர சதுர்த்தி" in (t_morn, t_eve) or "சதுர்த்தி" in (t_morn, t_eve):
        tags.insert(0, "சதுர்த்தி")
        special_badges.append("சதுர்த்தி விநாயகப் பெருமான் சிறப்பு அபிஷேக நன்னாள்")
    if "கார்த்திகை" in (n_morn, n_eve):
        tags.insert(0, "கார்த்திகை")
        special_badges.append("கார்த்திகை நட்சத்திர முருகப்பெருமான் தங்கரத மற்றும் தீப வழிபாட்டு நன்னாள்")
    if "திருவோணம்" in (n_morn, n_eve):
        tags.insert(0, "திருவோணம்")
        special_badges.append("திருவோண நட்சத்திர பெருமாள் சிறப்புத் திருமஞ்சன நன்னாள்")
    if "திருவாதிரை" in (n_morn, n_eve):
        tags.insert(0, "திருவாதிரை")
        special_badges.append("திருவாதிரை நடராஜப் பெருமான் அபிஷேக வழிபாட்டு நன்னாள்")
    if m_ta == "மார்கழி":
        special_badges.append("மார்கழி தனுர்மாத அதிகாலை திருப்பள்ளி எழுச்சி வழிபாடு")

    tithi_disp = t_morn if t_morn == t_eve else f"{t_morn} / {t_eve}"
    nak_disp = n_morn if n_morn == n_eve else f"{n_morn} / {n_eve}"
    panchangam_line = f"{m_ta} மாதம் {astro.get('tamil_day')} ஆம் நாள், {wd_ta} ({paksha_ta} {tithi_disp} | நட்சத்திரம்: {nak_disp})"
    if special_badges:
        panchangam_line += f" — {special_badges[0]}"
    return tags, panchangam_line


def plan_daily_temples(
    start_dt: datetime.date,
    num_days: int,
    max_per_day: int = 2,
    catalog: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Deterministically schedules `max_per_day` (`<= 2`) non-repeating, Panchangam-matched temples
    for each date across `[start_dt .. start_dt + num_days - 1]`.
    """
    assert 1 <= max_per_day <= 2, "Strictly max 2 posts per day allowed"
    temples = catalog or load_temple_catalog()

    # Seed rolling history from 18 days prior so restarts remain 100% deterministic
    seed_start = start_dt - datetime.timedelta(days=18)
    total_span = (start_dt - seed_start).days + num_days
    recent_ids: list[str] = []
    usage_counts: dict[str, int] = {t["temple_id"]: 0 for t in temples}
    schedule_out: list[dict[str, Any]] = []

    for offset in range(total_span):
        dt = seed_start + datetime.timedelta(days=offset)
        ds = dt.isoformat()
        astro = get_daily_astro_context(ds)
        tags, panchangam_line = derive_day_occasion_tags(astro)
        wd = dt.weekday()
        pref_trads = WEEKDAY_TRADITION_PREF.get(wd, ("saiva", "vaishnava"))

        chosen_today: list[dict[str, Any]] = []
        chosen_trads: set[str] = set()

        for slot_idx in range(max_per_day):
            target_trad = pref_trads[slot_idx % len(pref_trads)]
            best_score = -10_000.0
            best_temple = None

            for idx, t in enumerate(temples):
                tid = t["temple_id"]
                if any(c["temple_id"] == tid for c in chosen_today):
                    continue
                score = 0.0
                # Cooldown penalty so no temple repeats across a ~2-month rotation window
                cooldown_win = recent_ids[-54:]
                if tid in cooldown_win:
                    dist = len(cooldown_win) - cooldown_win.index(tid)
                    score -= (58.0 - dist) * 5.0

                # Auspicious trigger match bonus
                t_triggers = t.get("auspicious_triggers") or []
                for tag in tags:
                    if any(tag in trig or trig in tag for trig in t_triggers):
                        score += 22.0
                        # High-priority festival pin (e.g., Thiruvathirai -> Chidambaram, Thiruvonam -> Oppiliappan/Tirumala)
                        if tag in ("திருவாதிரை", "திருவோணம்", "சங்கடஹர சதுர்த்தி", "அமாவாசை", "பௌர்ணமி", "ஏகாதசி", "சஷ்டி", "பிரதோஷம்"):
                            score += 18.0

                # Tradition diversity between Slot 1 & Slot 2
                if t.get("tradition") == target_trad:
                    score += 16.0
                if t.get("tradition") in chosen_trads:
                    score -= 25.0

                # Fair rotation across all 42 temples
                score -= usage_counts[tid] * 14.0
                score -= idx * 0.05

                if score > best_score:
                    best_score = score
                    best_temple = t

            assert best_temple is not None
            chosen_today.append(best_temple)
            chosen_trads.add(best_temple.get("tradition", ""))
            recent_ids.append(best_temple["temple_id"])
            usage_counts[best_temple["temple_id"]] += 1

        if dt >= start_dt:
            schedule_out.append(
                {
                    "date": ds,
                    "date_obj": dt,
                    "astro": astro,
                    "panchangam_line": panchangam_line,
                    "slots": [
                        {
                            **SLOT_SPECS[s_i],
                            "temple": chosen_today[s_i],
                        }
                        for s_i in range(max_per_day)
                    ],
                }
            )
    return schedule_out


def format_aalaya_vishesham_post(day_entry: dict[str, Any], slot_entry: dict[str, Any]) -> str:
    """
    Formats a clean, zero-emoji, zero-CTA, mobile-first literary Tamil 'இந்நாள், நன்னாள்!'
    YouTube Community Post (< 4,850 chars):
      - Lines 1–2 have ZERO blank line between them so both Mobile (2-line clamp) and Desktop
        (4-line clamp) show the temple name AND `சிறப்பு அபிஷேகம், பூஜை நேரம், சீட்டு & பயண வழி உள்ளே ->`.
    """
    t = slot_entry["temple"]
    edition_ta = slot_entry["edition_ta"]
    panchangam_line = day_entry["panchangam_line"]

    opening_header = build_mobile_first_header(
        series_ta="இந்நாள், நன்னாள்!",
        subject_ta=t["temple_name_ta"],
        contents_cue_ta="சிறப்பு அபிஷேகம், பூஜை நேரம், தரிசனச் சீட்டு மற்றும் பயண வழி உள்ளே ->",
        sub_context_ta=f"{edition_ta} | {panchangam_line}",
    )

    sections = [
        opening_header,
        f"திருக்கோயில்: {t['temple_name_ta']}\nசிறப்பு வைபவம்: {t['vishesham_headline_ta']}",
        f"தல வரலாற்றுச் சிறப்பு:\n{t['history_significance_ta'].strip()}",
        "சிறப்பு அபிஷேகம் மற்றும் அலங்கார விவரம்:\n" + "\n".join(t["alankaram_abhishekam_ta"]),
        "நடை திறப்பு மற்றும் பூஜை நேரங்கள்:\n" + "\n".join(t["pooja_darshan_timings_ta"]),
        "தரிசனச் சீட்டு மற்றும் முன்பதிவு முறை:\n" + "\n".join(t["ticket_processing_ta"]),
        "திருக்கோயிலை அடையும் பயண வழிகள்:\n" + "\n".join(t["how_to_reach_ta"]),
        "இன்றைய நன்னாளில் சிறப்பு வழிபாடு நடைபெறும் பிற முக்கிய திருக்கோயில்கள்:\n"
        + "\n".join(t["companion_temples_ta"]),
        "திருச்சிற்றம்பலம். சிவாயநம.",
    ]
    cleaned = strip_decorative_unicode("\n\n".join(sections)).strip()
    # Guard YouTube Community Post 5,000-character hard limit
    assert len(cleaned) <= 4850, f"Post too long ({len(cleaned)} chars) for {t['temple_id']}"
    return cleaned


def frame_photo_to_square_1x1(raw_bytes: bytes, dest_jpg: Path, size: int = 1080) -> None:
    """
    Frames any Wikimedia real temple photograph into a crisp `1080x1080` (`1:1`) square JPEG
    required by YouTube's multi-image Community Post carousel without stretching or cropping off gopuram spires!
    - Near-square / moderate aspect (`0.78 <= w/h <= 1.38`): gentle center-top weighted Lanczos fit (`centering=(0.5, 0.38)`).
    - Wide panoramic or tall vertical gopuram (`w/h > 1.38` or `< 0.78`): preserves 100% of the temple architecture
      over a softly darkened, Gaussian-blurred matching ambient backdrop so tall gopurams are never decapitated!
    """
    im = Image.open(io.BytesIO(raw_bytes))
    im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    if w < 400 or h < 350:
        raise RuntimeError(f"Photo too small ({w}x{h})")

    ratio = w / float(h)
    if 0.80 <= ratio <= 1.34:
        canvas = ImageOps.fit(im, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.38))
    else:
        bg = ImageOps.fit(im, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        bg = ImageEnhance.Brightness(bg).enhance(0.42).filter(ImageFilter.GaussianBlur(radius=26))
        scale = min(size / float(w), size / float(h))
        fg_w = max(1, min(size, int(round(w * scale))))
        fg_h = max(1, min(size, int(round(h * scale))))
        fg = im.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
        canvas = bg
        canvas.paste(fg, ((size - fg_w) // 2, (size - fg_h) // 2))

    dest_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in (92, 86, 80):
        canvas.save(dest_jpg, "JPEG", quality=q, optimize=True)
        if dest_jpg.stat().st_size <= 1_900_000:
            break


def _is_valid_commons_photo(title: str) -> bool:
    low = title.lower()
    if not any(low.endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp")):
        return False
    return not any(tok in low for tok in BANNED_IMAGE_TOKENS)


def harvest_real_temple_photos_1x1(temple: dict[str, Any], temple_cache_dir: Path, target_count: int = 2) -> list[Path]:
    """
    Downloads and caches `target_count` (`2`) verified real photographs of `temple` from its
    canonical Wikipedia article + Wikimedia Commons search, saving `real_01.jpg`, `real_02.jpg`
    plus `real_photo_credits.json`.
    """
    temple_cache_dir.mkdir(parents=True, exist_ok=True)
    existing = [
        temple_cache_dir / f"real_{idx:02d}.jpg"
        for idx in range(1, target_count + 1)
        if (temple_cache_dir / f"real_{idx:02d}.jpg").exists()
        and (temple_cache_dir / f"real_{idx:02d}.jpg").stat().st_size > 25_000
    ]
    if len(existing) >= target_count:
        return existing[:target_count]

    candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    def collect_from_pages(pages: dict[str, Any], preferred_titles: list[str] | None = None) -> None:
        ordered_pages = list(pages.values())
        if preferred_titles:
            pref_map = {t: i for i, t in enumerate(preferred_titles)}
            ordered_pages.sort(key=lambda p: pref_map.get(p.get("title", ""), 999))
        for pg in ordered_pages:
            f_title = pg.get("title", "")
            if not f_title or not _is_valid_commons_photo(f_title):
                continue
            infos = pg.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            w = int(info.get("width") or 0)
            h = int(info.get("height") or 0)
            if w < 640 or h < 450:
                continue
            dl_url = info.get("thumburl") or info.get("url") or ""
            if not dl_url or dl_url in seen_urls:
                continue
            seen_urls.add(dl_url)
            extm = info.get("extmetadata") or {}
            artist = re.sub(r"<[^>]+>", " ", (extm.get("Artist") or {}).get("value", "")).strip() or "Wikimedia Commons"
            lic = re.sub(r"<[^>]+>", " ", (extm.get("LicenseShortName") or {}).get("value", "")).strip() or "CC"
            candidates.append(
                {
                    "title": f_title,
                    "url": dl_url,
                    "width": w,
                    "height": h,
                    "artist": re.sub(r"\s+", " ", artist),
                    "license": re.sub(r"\s+", " ", lic),
                    "description_url": info.get("descriptionurl") or "",
                }
            )

    # 1. Lead & embedded photos from the canonical English Wikipedia article
    wiki_url = (temple.get("wikipedia_url") or "").strip()
    m_wiki = re.search(r"en\.wikipedia\.org/wiki/([^?#]+)", wiki_url)
    if m_wiki:
        wiki_title = urllib.parse.unquote(m_wiki.group(1)).replace("_", " ")
        try:
            r_pg = requests.get(
                "https://en.wikipedia.org/w/api.php",
                headers=WIKIMEDIA_UA,
                params={
                    "action": "query",
                    "titles": wiki_title,
                    "redirects": 1,
                    "prop": "pageimages|images",
                    "piprop": "name",
                    "imlimit": 30,
                    "format": "json",
                },
                timeout=20,
            )
            if r_pg.status_code == 200:
                pages = (r_pg.json().get("query") or {}).get("pages") or {}
                file_titles: list[str] = []
                for pg in pages.values():
                    lead_name = pg.get("pageimage")
                    if lead_name:
                        file_titles.append(f"File:{lead_name}")
                    for im_entry in pg.get("images") or []:
                        ft = im_entry.get("title", "")
                        if ft and _is_valid_commons_photo(ft) and ft not in file_titles:
                            file_titles.append(ft)
                if file_titles:
                    r_ii = requests.get(
                        "https://commons.wikimedia.org/w/api.php",
                        headers=WIKIMEDIA_UA,
                        params={
                            "action": "query",
                            "titles": "|".join(file_titles[:20]),
                            "prop": "imageinfo",
                            "iiprop": "url|size|mime|extmetadata",
                            "iiurlwidth": 1800,
                            "format": "json",
                        },
                        timeout=25,
                    )
                    if r_ii.status_code == 200:
                        collect_from_pages((r_ii.json().get("query") or {}).get("pages") or {}, file_titles)
        except Exception as exc:
            print(f"  [Wikimedia Wiki] Warning for {temple['temple_id']}: {exc}")

    # 2. Fallback / supplement via Wikimedia Commons search query
    if len(candidates) < target_count + 2:
        q = temple.get("wikimedia_search_query") or temple.get("temple_name_en") or ""
        if q:
            try:
                r_sr = requests.get(
                    "https://commons.wikimedia.org/w/api.php",
                    headers=WIKIMEDIA_UA,
                    params={
                        "action": "query",
                        "generator": "search",
                        "gsrsearch": f"filetype:bitmap {q}",
                        "gsrnamespace": 6,
                        "gsrlimit": 15,
                        "prop": "imageinfo",
                        "iiprop": "url|size|mime|extmetadata",
                        "iiurlwidth": 1800,
                        "format": "json",
                    },
                    timeout=25,
                )
                if r_sr.status_code == 200:
                    collect_from_pages((r_sr.json().get("query") or {}).get("pages") or {})
            except Exception as exc:
                print(f"  [Wikimedia Search] Warning for {temple['temple_id']}: {exc}")

    saved: list[Path] = []
    credits_saved: list[dict[str, Any]] = []
    for cand in candidates:
        if len(saved) >= target_count:
            break
        out_jpg = temple_cache_dir / f"real_{len(saved) + 1:02d}.jpg"
        try:
            dl = requests.get(cand["url"], headers=WIKIMEDIA_UA, timeout=30)
            if dl.status_code == 200 and len(dl.content) > 18_000:
                frame_photo_to_square_1x1(dl.content, out_jpg, size=1080)
                saved.append(out_jpg)
                credits_saved.append({**cand, "local_file": out_jpg.name})
        except Exception as exc:
            print(f"  [Photo Frame] Skip {cand.get('title')}: {exc}")

    if credits_saved:
        (temple_cache_dir / "real_photo_credits.json").write_text(
            json.dumps(credits_saved, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return saved


TEMPLE_EPISODE_ASSET_HINTS = {
    "chidambaram_natarajar": "ep21_chidambaram",
    "thiruvannamalai_arunachaleswarar": "ep165_tiruvannamalai_arunachaleswarar",
    "madurai_meenakshi_sundareswarar": "ep169_madurai_meenakshi_sundareswarar",
    "rameswaram_ramanathaswamy": "ep20_rameswaram",
    "thiruvanaikaval_jambukeswarar": "ep167_thiruvanaikaval_jambukeswarar",
    "kanchipuram_ekambareswarar": "ep161_kanchipuram_ekambareswarar",
    "mylapore_kapaleeswarar": "ep163_mylapore_kapaleeswarar",
    "darasuram_airavateswarar": "ep16_darasuram",
    "thiruvavaduthurai_gomuktheeswarar": "ep141_thiruvavaduthurai",
    "srirangam_ranganathaswamy": "ep18_srirangam",
    "kanchipuram_varadaraja_perumal": "ep160_kanchipuram_varadaraja",
    "triplicane_parthasarathy": "ep162_triplicane_parthasarathy",
    "srivilliputhur_andal": "ep151_srivilliputhur",
    "oppiliappan_thiruvinnagar": "ep164_oppiliappan_koil",
    "kumbakonam_sarangapani": "ep155_kumbakonam_sarangapani",
    "thiruvellarai_pundarikakshan": "ep07_thiruvellarai",
    "thirukoshtiyur_sowmyanarayana": "ep04_thirukoshtiyur",
    "thirupparankundram_murugan": "ep17_thirupparankundram",
    "pazhamudircholai_solaimalai_murugan": "ep168_azhagar_koil",
    "sikkal_singaravelavar": "ep157_sikkal",
    "thirukkadaiyur_amirthakadeswarar_abhirami": "ep173_thirukkadaiyur_amritaghateswarar",
    "thirukkarugavur_garbharakshambigai": "ep13_thirukkarugavur",
    "koothanur_maha_saraswathi": "ep03_koothanur",
    "vaitheeswaran_koil_sevvai": "ep177_vaitheeswaran_koil",
}

TRADITION_SACRED_FALLBACKS = {
    "saiva": [
        "cat1_mon_somavara_shiva.jpg",
        "cat2_chandra_pournami_05.jpg",
        "cat2_subha_horai_kalasha_06.jpg",
    ],
    "vaishnava": [
        "cat1_wed_perumal_tulsi.jpg",
        "cat2_subha_horai_kalasha_06.jpg",
        "cat3_margazhi_dawn_kolam_07.jpg",
    ],
    "kaumara": [
        "cat1_tue_murugan_amman.jpg",
        "cat1_sat_karthigai_margazhi.jpg",
    ],
    "ganapatya": [
        "cat2_vastu_nilapadi_04.jpg",
        "cat2_subha_horai_kalasha_06.jpg",
    ],
    "shakta": [
        "cat1_fri_mahalakshmi_velli.jpg",
        "cat3_family_lamp_harmony_05.jpg",
        "cat2_pariharam_gomatha_07.jpg",
    ],
    "navagraha": [
        "cat2_navagraha_lamps_02.jpg",
        "cat1_thu_guru_dakshinamurthy.jpg",
        "cat1_sun_surya_shiva.jpg",
    ],
    "pilgrimage": [
        "cat1_sat_karthigai_margazhi.jpg",
        "cat2_subha_horai_kalasha_06.jpg",
    ],
}


def ensure_gflow_sacred_artwork_1x1(
    temple: dict[str, Any], temple_cache_dir: Path, allow_live_gflow: bool = False
) -> Path | None:
    """
    Ensures a context-matched `1:1` (`1080x1080`) sacred sanctum Alankaram/Abhishekam artwork:
      1. Uses existing `sacred_art_03.jpg` if already cached.
      2. Extracts & center-crops (`1080x1080` `1:1`) the verified `gflow` sanctum worship scene (`B08..B14`)
         from the temple's own `GuruKulaDesam_Local/ep*` asset folder when available.
      3. Uses the verified `1:1` (`1024x1024`) `gflow` sacred tradition lamp/alankaram artwork from
         `tdl_community_artworks` matched deterministically to `temple['tradition']`.
      4. Optionally calls `gflow-headless image t2i --aspect 1:1 --model nano-pro` when `allow_live_gflow=True`.
    """
    temple_cache_dir.mkdir(parents=True, exist_ok=True)
    out_jpg = temple_cache_dir / "sacred_art_03.jpg"
    if out_jpg.exists() and out_jpg.stat().st_size > 25_000:
        return out_jpg

    tid = temple["temple_id"]
    ep_folder = TEMPLE_EPISODE_ASSET_HINTS.get(tid)
    if ep_folder:
        ep_assets = Path("/home/shishyan/GuruKulaDesam_Local") / ep_folder / "assets"
        for beat_name in ("B08.jpg", "B10.jpg", "B12.jpg", "B06.jpg"):
            cand = ep_assets / beat_name
            if cand.exists() and cand.stat().st_size > 40_000:
                im = Image.open(cand).convert("RGB")
                sq = ImageOps.fit(im, (1080, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))
                sq.save(out_jpg, "JPEG", quality=91, optimize=True)
                return out_jpg

    if allow_live_gflow and shutil.which("gflow-headless"):
        prompt = (temple.get("gflow_sacred_prompt_en") or "").strip()
        for bad in ("24K", "24k", "16:9", "completely blank"):
            prompt = prompt.replace(bad, "")
        env = os.environ.copy()
        env["GFLOW_CLI_LEASE_WAIT_SECONDS"] = "8"
        for prof in ("nagaraj957",):
            cmd = [
                "gflow-headless", "image", "t2i",
                "--profile", prof,
                prompt,
                "--aspect", "1:1",
                "--model", "nano-pro",
                "--out-file", str(out_jpg),
            ]
            res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=75)
            if res.returncode == 0 and out_jpg.exists() and out_jpg.stat().st_size > 25_000:
                return out_jpg

    trad = temple.get("tradition", "saiva")
    pool = TRADITION_SACRED_FALLBACKS.get(trad, TRADITION_SACRED_FALLBACKS["saiva"])
    pick_name = pool[sum(ord(c) for c in tid) % len(pool)]
    tdl_art_dir = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/tdl_community_artworks")
    src_art = tdl_art_dir / pick_name
    if src_art.exists() and src_art.stat().st_size > 25_000:
        im = Image.open(src_art).convert("RGB")
        sq = ImageOps.fit(im, (1080, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        sq.save(out_jpg, "JPEG", quality=91, optimize=True)
        return out_jpg
    return None


def prepare_slot_package(
    day_entry: dict[str, Any],
    slot_entry: dict[str, Any],
    skip_gflow: bool = False,
    sync_drive: bool = True,
) -> dict[str, Any]:
    """
    Materializes the literary Tamil post text + real Wikimedia temple photos + `1:1` sacred
    `gflow-headless` artwork for one slot, caches reusable temple media under `temple_media/<id>/`,
    and syncs the day's folder to Google Drive.
    """
    ds = day_entry["date"]
    slot_key = slot_entry["slot_key"]
    temple = slot_entry["temple"]
    tid = temple["temple_id"]

    temple_cache_dir = ASSETS_ROOT / "temple_media" / tid
    day_slot_dir = ASSETS_ROOT / "daily_posts" / ds / slot_key
    day_slot_dir.mkdir(parents=True, exist_ok=True)

    # Pull cached media from Google Drive first if running in cloud without local cache
    if shutil.which("rclone") and not (temple_cache_dir / "real_01.jpg").exists():
        subprocess.run(
            ["rclone", "copy", f"{RCLONE_REMOTE_BASE}/temple_media/{tid}/", str(temple_cache_dir)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    post_text = format_aalaya_vishesham_post(day_entry, slot_entry)
    post_txt_path = day_slot_dir / f"aalaya_vishesham_{ds}_{slot_key}.txt"
    post_txt_path.write_text(post_text + "\n", encoding="utf-8")

    real_imgs = harvest_real_temple_photos_1x1(temple, temple_cache_dir, target_count=2)
    art_img = None if skip_gflow else ensure_gflow_sacred_artwork_1x1(temple, temple_cache_dir)
    if art_img is None and (temple_cache_dir / "sacred_art_03.jpg").exists():
        art_img = temple_cache_dir / "sacred_art_03.jpg"

    # Build mobile-first visual carousel:
    #   Slide 1: Real temple photograph with subtle bottom Tamil hero title & contents ribbon
    #   Slide 2: High-contrast Tamil Darshan & Timings Summary Card
    #   Slide 3..4: Unobstructed sacred sanctum artwork + 2nd real temple photograph
    for old_f in day_slot_dir.glob("img_*.jpg"):
        old_f.unlink(missing_ok=True)

    hero_bg = real_imgs[0] if real_imgs else art_img
    staged_imgs: list[Path] = []
    if hero_bg and hero_bg.exists():
        slide1 = day_slot_dir / "img_01_hero_banner.jpg"
        ed_short = "காலை சிறப்பிதழ்" if slot_entry["slot_num"] == 1 else "மாலை சிறப்பிதழ்"
        stamp_hero_banner_1x1(
            hero_bg,
            slide1,
            series_badge_ta=f"இந்நாள், நன்னாள்! | {ed_short}",
            title_ta=temple["temple_name_ta"].replace("அருள்மிகு ", ""),
            subtitle_ta="சிறப்பு அபிஷேகம் | பூஜை நேரம் | தரிசனச் சீட்டு | பயண வழி ->",
        )
        staged_imgs.append(slide1)

        slide2 = day_slot_dir / "img_02_darshan_summary_card.jpg"
        render_summary_slide_1x1(
            hero_bg,
            slide2,
            series_badge_ta="இந்நாள், நன்னாள்! | தரிசனக் கையேடு",
            title_ta=compact_subject_ta(temple["temple_name_ta"], 54),
            meta_line_ta=temple["vishesham_headline_ta"],
            sections=[
                ("சிறப்பு அலங்காரம் மற்றும் அபிஷேகம்:", temple["alankaram_abhishekam_ta"][:2]),
                ("நடை திறப்பு மற்றும் பூஜை நேரங்கள்:", temple["pooja_darshan_timings_ta"][:2]),
                ("தரிசனச் சீட்டு மற்றும் பயண வழி:", [temple["ticket_processing_ta"][0], temple["how_to_reach_ta"][0]]),
            ],
        )
        staged_imgs.append(slide2)

    if art_img and art_img.exists():
        slide3 = day_slot_dir / "img_03_sacred_art.jpg"
        shutil.copy2(art_img, slide3)
        staged_imgs.append(slide3)
    if len(real_imgs) >= 2:
        slide4 = day_slot_dir / "img_04_real_temple_02.jpg"
        shutil.copy2(real_imgs[1], slide4)
        staged_imgs.append(slide4)

    meta = {
        "date": ds,
        "slot_num": slot_entry["slot_num"],
        "slot_key": slot_key,
        "edition_ta": slot_entry["edition_ta"],
        "schedule_time_12h": slot_entry["schedule_time_12h"],
        "temple_id": tid,
        "temple_name_ta": temple["temple_name_ta"],
        "temple_name_en": temple["temple_name_en"],
        "wikipedia_url": temple["wikipedia_url"],
        "panchangam_line": day_entry["panchangam_line"],
        "char_count": len(post_text),
        "images": [p.name for p in staged_imgs],
        "real_photo_count": len(real_imgs),
        "has_sacred_gflow_art": bool(art_img and art_img.exists()),
    }
    (day_slot_dir / "slot_metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if sync_drive and shutil.which("rclone"):
        subprocess.run(
            ["rclone", "copy", str(temple_cache_dir), f"{RCLONE_REMOTE_BASE}/temple_media/{tid}/"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["rclone", "copy", str(day_slot_dir), f"{RCLONE_REMOTE_BASE}/daily_posts/{ds}/{slot_key}/"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    return {
        "meta": meta,
        "post_text": post_text,
        "post_txt_path": post_txt_path,
        "images": staged_imgs,
        "day_slot_dir": day_slot_dir,
    }


def launch_signed_in_profile2_cdp() -> tuple[subprocess.Popen | None, str, str | None]:
    """
    Launches an isolated `--headless=new` Chrome instance on cloned `Profile 2` (where all
    Brand Accounts including `குரு குல தேசம் (Guru Kula Desam)` are authenticated via GNOME Keyring),
    avoiding any signed-out `9225` session issues and never popping up a visible window.
    """
    import glob
    import socket
    import tempfile
    import urllib.request

    exclude_dirs = {
        "Cache", "Code Cache", "GPUCache", "GrShaderCache", "ShaderCache",
        "DawnGraphiteCache", "DawnWebGPUCache", "BrowserMetrics", "Crashpad",
        "component_crx_cache", "extensions_crx_cache", "optimization_guide_model_store",
    }
    src_root = "/home/shishyan/.config/google-chrome"
    prof_sub = "Profile 2"
    tmp_dir = tempfile.mkdtemp(prefix="yt_aalaya_p2_")
    for fname in ("Local State", "First Run"):
        fpath = os.path.join(src_root, fname)
        if os.path.exists(fpath):
            shutil.copy2(fpath, os.path.join(tmp_dir, fname))
    shutil.copytree(
        os.path.join(src_root, prof_sub),
        os.path.join(tmp_dir, prof_sub),
        symlinks=True,
        ignore=lambda _s, names: [n for n in names if n in exclude_dirs or n.startswith("Singleton")],
        ignore_dangling_symlinks=True,
        dirs_exist_ok=True,
    )
    for p in glob.glob(os.path.join(tmp_dir, "Singleton*")):
        try:
            os.unlink(p)
        except OSError:
            pass

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    chrome_args = [
        "/opt/google/chrome/google-chrome",
        "--headless=new",
        f"--remote-debugging-port={port}",
        "--remote-allow-origins=*",
        f"--user-data-dir={tmp_dir}",
        f"--profile-directory={prof_sub}",
        "--window-size=1600,1050",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-networking",
        "--disable-dev-shm-usage",
        "--use-gl=angle",
        "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader",
        "about:blank",
    ]
    proc = subprocess.Popen(chrome_args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    deadline = time.time() + 25
    cdp_http = f"http://127.0.0.1:{port}"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{cdp_http}/json/version", timeout=1.5) as r:
                if r.status == 200:
                    return proc, cdp_http, tmp_dir
        except Exception:
            time.sleep(0.4)
    proc.terminate()
    shutil.rmtree(tmp_dir, ignore_errors=True)
    raise RuntimeError("Timed out launching headless Profile 2 Chrome for YouTube Community Posts")


def ensure_gkd_brand_account(page) -> None:
    page.goto(POSTS_URL, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(4000)
    placeholder = page.locator("#placeholder-area, #simplebox-placeholder").first
    if placeholder.count() > 0 and placeholder.is_visible():
        placeholder.click()
        page.wait_for_timeout(1500)

    has_dialog = page.locator("ytd-backstage-post-dialog-renderer").count() > 0
    dialog_text = page.locator("ytd-backstage-post-dialog-renderer").inner_text() if has_dialog else ""
    if not has_dialog or "குரு குல தேசம் (Guru Kula Desam)" not in dialog_text:
        print("  [Brand Switch] Switching active account to குரு குல தேசம் (Guru Kula Desam)...")
        page.goto("https://www.youtube.com", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(3500)
        av_btn = page.locator("button#avatar-btn, ytd-topbar-menu-button-renderer button[aria-label='Account menu']").first
        av_btn.click()
        page.wait_for_timeout(2000)
        page.locator(
            "ytd-compact-link-renderer:has-text('Switch account'), tp-yt-paper-item:has-text('Switch account')"
        ).first.click()
        page.wait_for_timeout(2800)
        page.locator("ytd-account-item-renderer:has-text('குரு குல தேசம் (Guru Kula Desam)')").first.click()
        page.wait_for_timeout(5000)
        page.goto(POSTS_URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4200)
        placeholder = page.locator("#placeholder-area, #simplebox-placeholder").first
        if placeholder.count() > 0 and placeholder.is_visible():
            placeholder.click()
            page.wait_for_timeout(1500)


def _populate_post_composer(page, post_text: str, image_paths: list[Path]) -> str:
    """Attaches `image_paths` + `post_text` into `@guru-kula-desam`'s Community Post dialog and returns `prev_top_href`."""
    ensure_gkd_brand_account(page)
    prev_top = ""
    top_link = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
    if top_link.count() > 0:
        prev_top = top_link.get_attribute("href") or ""

    img_btn = page.locator("button:has-text('Image'):visible, button[aria-label='Add an image']:visible").first
    if img_btn.count() > 0 and img_btn.is_visible():
        img_btn.click()
    else:
        page.evaluate(
            """() => {
                const btns = Array.from(document.querySelectorAll('ytd-backstage-post-dialog-renderer button, button'));
                const b = btns.find(el => el.offsetParent !== null && ((el.innerText || '').trim() === 'Image' || (el.getAttribute('aria-label') || '').toLowerCase().includes('image')));
                if (b) b.click();
            }"""
        )
    page.wait_for_timeout(1800)

    file_input = page.locator('input[type="file"][multiple], ytd-backstage-image-upload-renderer input[type="file"]').first
    file_input.set_input_files([str(p.resolve()) for p in image_paths])
    page.wait_for_timeout(5500)
    for _ in range(20):
        if page.locator("ytd-backstage-image-upload-renderer tp-yt-paper-spinner-lite[active]").count() == 0:
            break
        page.wait_for_timeout(1000)

    editor = page.locator("ytd-backstage-post-dialog-renderer #contenteditable-root").first
    editor.click()
    page.wait_for_timeout(350)
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    page.evaluate(
        """({text}) => {
            const el = document.querySelector('ytd-backstage-post-dialog-renderer #contenteditable-root');
            el.focus();
            document.execCommand('insertText', false, text);
        }""",
        {"text": post_text},
    )
    page.wait_for_timeout(1500)
    return prev_top


def publish_slot_live(page, pkg: dict[str, Any], dry_run: bool = False) -> str:
    """Publishes a single slot immediately and verifies a brand-new `/post/Ugk...` URL appears at top of feed."""
    prev_top = _populate_post_composer(page, pkg["post_text"], pkg["images"])
    if dry_run:
        shot = f"/tmp/aalaya_vishesham_live_dryrun_{pkg['meta']['date']}_{pkg['meta']['slot_key']}.png"
        page.screenshot(path=shot)
        return shot

    post_btn = page.locator("ytd-backstage-post-dialog-renderer #submit-button button").first
    for _ in range(12):
        if post_btn.is_enabled():
            break
        page.wait_for_timeout(1000)
    if not post_btn.is_enabled():
        raise RuntimeError("Post submit button remained disabled")

    post_btn.click()
    page.wait_for_timeout(6500)

    # Verify brand-new post href (strict rolling-24h cap guard)
    new_href = ""
    for _ in range(8):
        top_el = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
        if top_el.count() > 0:
            cand = top_el.get_attribute("href") or ""
            if cand and cand != prev_top:
                new_href = cand
                break
        page.wait_for_timeout(1200)

    if not new_href:
        page.goto(POSTS_URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4500)
        top_el = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
        cand = (top_el.get_attribute("href") or "") if top_el.count() > 0 else ""
        if cand and cand != prev_top:
            new_href = cand

    if not new_href:
        raise RuntimeError("Rolling-24h Community Post cap or silent drop detected (top feed href unchanged)")

    return f"https://www.youtube.com{new_href}" if new_href.startswith("/") else new_href


def schedule_slot_youtube_cloud(page, pkg: dict[str, Any], target_dt: datetime.date, dry_run: bool = False) -> str:
    """
    Schedules a future slot into YouTube's native first-party `SCHEDULED` queue (`7:30 AM` or `5:00 PM IST`)
    using `ytd-date-time-picker-renderer` (`#date-picker` -> `input#textbox` + `#time-picker` -> `#time-listbox`).
    """
    _populate_post_composer(page, pkg["post_text"], pkg["images"])
    time_label_12h = pkg["meta"]["schedule_time_12h"]

    action_btn = page.locator("ytd-backstage-post-dialog-renderer button[aria-label='Action menu']:visible").last
    for _ in range(12):
        if action_btn.is_enabled():
            break
        page.wait_for_timeout(800)
    if not action_btn.is_enabled():
        raise RuntimeError("Schedule Action menu chevron remained disabled")

    action_btn.click(no_wait_after=True)
    page.wait_for_timeout(1200)
    page.locator(
        "tp-yt-paper-item:has-text('Schedule post'), ytd-menu-service-item-renderer:has-text('Schedule post')"
    ).first.click(no_wait_after=True)
    page.wait_for_timeout(1800)

    # 1. Open #date-picker first so input#textbox inside ytd-calendar-date-picker becomes visible!
    date_label = target_dt.strftime("%b %-d, %Y")
    date_trigger = page.locator("ytd-date-time-picker-renderer #date-picker").first
    date_trigger.click(no_wait_after=True)
    page.wait_for_timeout(900)
    date_input = page.locator("ytd-calendar-date-picker input#textbox:visible").first
    if date_input.count() > 0:
        date_input.click(no_wait_after=True)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        date_input.fill(date_label)
        page.keyboard.press("Enter")
        page.wait_for_timeout(900)
        # Close date dropdown cleanly if still open
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)

    # 2. Open #time-picker and click exact time in #time-listbox (normalizing Unicode \u202f narrow NBSP!)
    time_trigger = page.locator("ytd-date-time-picker-renderer #time-picker").first
    time_trigger.click(no_wait_after=True)
    page.wait_for_timeout(900)
    clicked_time = page.evaluate(
        """(want) => {
            const norm = (s) => (s || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim().toUpperCase();
            const target = norm(want);
            const items = Array.from(document.querySelectorAll('#time-listbox tp-yt-paper-item'));
            const match = items.find(el => norm(el.innerText || el.textContent) === target);
            if (match) {
                match.scrollIntoView({block: 'center'});
                match.click();
                return norm(match.innerText || match.textContent);
            }
            return null;
        }""",
        time_label_12h,
    )
    if not clicked_time:
        raise RuntimeError(f"Could not select schedule time '{time_label_12h}' in #time-listbox")
    page.wait_for_timeout(800)

    # Read back both trigger labels to assert exact future date & time before clicking Schedule!
    picked_date = (date_trigger.inner_text() or "").strip()
    picked_time = (time_trigger.inner_text() or "").strip()
    if date_label.lower() not in picked_date.lower():
        raise RuntimeError(f"Date picker mismatch: wanted '{date_label}', got '{picked_date}'")

    if dry_run:
        shot = f"/tmp/innal_nannal_sched_dryrun_{pkg['meta']['date']}_{pkg['meta']['slot_key']}.png"
        page.screenshot(path=shot)
        return shot

    sched_btn = page.locator(
        "ytd-backstage-post-dialog-renderer #submit-button button:has-text('Schedule'), "
        "ytd-backstage-post-dialog-renderer button[aria-label='Schedule']:visible"
    ).last
    for _ in range(12):
        if sched_btn.is_enabled():
            break
        page.wait_for_timeout(800)
    if not sched_btn.is_enabled():
        raise RuntimeError("Schedule submit button remained disabled")

    sched_btn.click(no_wait_after=True)
    page.wait_for_timeout(5500)

    toast = page.locator("tp-yt-paper-toast:visible")
    if toast.count() > 0:
        t_txt = (toast.first.inner_text() or "").strip()
        if any(k in t_txt.lower() for k in ("limit", "try again", "too many", "couldn't", "error")):
            raise RuntimeError(f"RATE_LIMITED: {t_txt}")

    return f"youtube_scheduled://{GKD_CHANNEL_ID}/{pkg['meta']['date']}/{picked_time}"


def main() -> None:
    ap = argparse.ArgumentParser(description="'இன்றைய ஆலய விசேஷம்' Daily Community Post Builder & Scheduler")
    ap.add_argument("--start-date", default="", help="YYYY-MM-DD (defaults to today IST)")
    ap.add_argument("--days", type=int, default=14, help="Number of days to materialize (default: 14)")
    ap.add_argument("--max-per-day", type=int, default=2, help="Max posts per day (strictly 1 or 2; default: 2)")
    ap.add_argument("--skip-gflow", action="store_true", help="Skip new gflow-headless generation (use cached/real photos)")
    ap.add_argument("--no-drive-sync", action="store_true", help="Skip per-slot rclone copy when already synced")
    ap.add_argument("--publish-today", action="store_true", help="Publish today's slot(s) live on @guru-kula-desam")
    ap.add_argument(
        "--today-slots",
        type=int,
        default=2,
        help="How many of today's slots to publish right now when --publish-today is passed (1 or 2)",
    )
    ap.add_argument(
        "--schedule-future-days",
        type=int,
        default=0,
        help="Pre-schedule N upcoming days (2 posts/day @ 7:30 AM & 5:00 PM IST) into YouTube's native Cloud Scheduler",
    )
    ap.add_argument("--cloud-headless", action="store_true", help="Use standalone Playwright Chromium with --storage-state")
    ap.add_argument("--storage-state", default="", help="Playwright storage_state JSON path for GitHub Actions")
    ap.add_argument("--max-ops", type=int, default=30, help="Max live+scheduled posts to submit in one run before saving & yielding")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    if args.max_per_day < 1 or args.max_per_day > 2:
        raise SystemExit("ERROR: --max-per-day must be 1 or 2 (strict max 2 posts/day rule).")

    ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    start_dt = datetime.date.fromisoformat(args.start_date) if args.start_date else ist_now.date()

    ASSETS_ROOT.mkdir(parents=True, exist_ok=True)
    manifest_path = ASSETS_ROOT / "AALAYA_VISHESHAM_MANIFEST.json"
    if shutil.which("rclone"):
        remote_tmp = Path("/tmp/_remote_aalaya_manifest.json")
        remote_tmp.unlink(missing_ok=True)
        subprocess.run(
            ["rclone", "copyto", f"{RCLONE_REMOTE_BASE}/AALAYA_VISHESHAM_MANIFEST.json", str(remote_tmp)],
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
    plan = plan_daily_temples(start_dt, total_days, max_per_day=args.max_per_day)

    manifest_path = ASSETS_ROOT / "AALAYA_VISHESHAM_MANIFEST.json"
    existing_manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.exists()
        else {"series": "இந்நாள், நன்னாள்!", "channel_id": GKD_CHANNEL_ID, "max_per_day": args.max_per_day, "days": {}}
    )
    existing_manifest["series"] = "இந்நாள், நன்னாள்!"

    packages_by_day: dict[str, list[dict[str, Any]]] = {}
    print(f"[Aalaya Vishesham] Materializing {len(plan)} days x {args.max_per_day} posts/day ({len(plan)*args.max_per_day} posts)...")
    for day_entry in plan:
        ds = day_entry["date"]
        packages_by_day[ds] = []
        existing_manifest["days"].setdefault(ds, {})
        for slot_entry in day_entry["slots"]:
            skey = slot_entry["slot_key"]
            pkg = prepare_slot_package(
                day_entry, slot_entry, skip_gflow=args.skip_gflow, sync_drive=not args.no_drive_sync
            )
            packages_by_day[ds].append(pkg)
            prev_rec = existing_manifest["days"][ds].get(skey, {})
            if prev_rec.get("status") not in ("published_live", "scheduled_youtube_cloud"):
                for rname in ("published_receipt.json", "scheduled_receipt.json"):
                    rp = pkg["day_slot_dir"] / rname
                    if rp.exists():
                        prev_rec = json.loads(rp.read_text(encoding="utf-8"))
                        break
            existing_manifest["days"][ds][skey] = {
                **pkg["meta"],
                "status": prev_rec.get("status", "staged"),
                "url": prev_rec.get("url"),
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            print(
                f"  [{ds} · {skey}] {pkg['meta']['temple_name_ta']} "
                f"({pkg['meta']['real_photo_count']} real photos + gflow={pkg['meta']['has_sacred_gflow_art']} · {pkg['meta']['char_count']} chars)"
            )

    manifest_path.write_text(json.dumps(existing_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    need_browser = args.publish_today or (args.schedule_future_days > 0)
    if need_browser:
        from playwright.sync_api import sync_playwright

        if args.cloud_headless and (not args.storage_state or not Path(args.storage_state).exists()):
            print(
                "[Cloud Notice] Running --cloud-headless without GKD_YT_STORAGE_STATE_B64; "
                "all scripts & images are staged and synced to Google Drive.",
                flush=True,
            )
        else:
            chrome_proc, cdp_endpoint, tmp_prof_dir = (None, DEFAULT_CDP_URL, None)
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
                        # 1. Publish today's slots if requested (strictly capped at <= 2/day!)
                        if args.publish_today:
                            today_ds = start_dt.isoformat()
                            today_pkgs = packages_by_day.get(today_ds, [])[: min(2, args.today_slots)]
                            for pkg in today_pkgs:
                                skey = pkg["meta"]["slot_key"]
                                rec = existing_manifest["days"].get(today_ds, {}).get(skey, {})
                                if rec.get("status") in ("published_live", "scheduled_youtube_cloud") and not args.dry_run:
                                    print(f"  [Skip] {today_ds} {skey} already {rec.get('status')}: {rec.get('url')}")
                                    continue
                                assert len(pkg["images"]) >= 1, f"Missing images for {today_ds} {skey}"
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
                                    existing_manifest["days"][today_ds][skey].update(
                                        {
                                            "status": "published_live",
                                            "url": url,
                                            "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                        }
                                    )
                                    (pkg["day_slot_dir"] / "published_receipt.json").write_text(
                                        json.dumps(existing_manifest["days"][today_ds][skey], ensure_ascii=False, indent=2),
                                        encoding="utf-8",
                                    )
                                    manifest_path.write_text(
                                        json.dumps(existing_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                                    )
                                    time.sleep(15)

                        # 2. Pre-schedule upcoming days into YouTube's native Cloud SCHEDULED tab (2 posts/day: 7:30 AM & 5:00 PM IST)
                        if args.schedule_future_days > 0 and not hit_cap:
                            for offset in range(1, args.schedule_future_days + 1):
                                if hit_cap or (args.max_ops and ops_done >= args.max_ops):
                                    print(f"  [Yield] Reached {ops_done} operations in this run; next cron pass will top up remaining buffer.")
                                    break
                                f_dt = start_dt + datetime.timedelta(days=offset)
                                f_ds = f_dt.isoformat()
                                for pkg in packages_by_day.get(f_ds, []):
                                    if args.max_ops and ops_done >= args.max_ops:
                                        break
                                    skey = pkg["meta"]["slot_key"]
                                    rec = existing_manifest["days"].get(f_ds, {}).get(skey, {})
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
                                                page.goto(POSTS_URL, wait_until="domcontentloaded", timeout=45000)
                                                page.wait_for_timeout(3500)
                                            else:
                                                print(f"  [Yield] Stopping cleanly on {f_ds} {skey} after UI retry ({e}).")
                                                hit_cap = True
                                                break
                                    if hit_cap or not sched_uri:
                                        break
                                    print(
                                        f"  [SCHEDULED ON YOUTUBE CLOUD] {f_ds} @ {pkg['meta']['schedule_time_12h']} IST "
                                        f"({pkg['meta']['temple_name_ta']}) -> {sched_uri}"
                                    )
                                    ops_done += 1
                                    if not args.dry_run:
                                        existing_manifest["days"][f_ds][skey].update(
                                            {
                                                "status": "scheduled_youtube_cloud",
                                                "url": sched_uri,
                                                "scheduled_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                            }
                                        )
                                        (pkg["day_slot_dir"] / "scheduled_receipt.json").write_text(
                                            json.dumps(existing_manifest["days"][f_ds][skey], ensure_ascii=False, indent=2),
                                            encoding="utf-8",
                                        )
                                        manifest_path.write_text(
                                            json.dumps(existing_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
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
            ["rclone", "copyto", str(manifest_path), f"{RCLONE_REMOTE_BASE}/AALAYA_VISHESHAM_MANIFEST.json"],
            check=False,
        )
        subprocess.run(
            ["rclone", "copy", str(ASSETS_ROOT / "daily_posts"), f"{RCLONE_REMOTE_BASE}/daily_posts/"],
            check=False,
        )
    print(f"[Done] Manifest updated -> {manifest_path}")


if __name__ == "__main__":
    main()

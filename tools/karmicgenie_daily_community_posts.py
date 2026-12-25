#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
@karmicgenie Daily Wisdom Community Post Engine — Builder, 2-Slide 1:1 Card Renderer & YouTube Cloud Scheduler
==============================================================================================================
Channel: `@karmicgenie` (`UCmixCKV4uTv3wIp634IRLXg` — Karmic Genie)

Architecture:
  1. Catalog & Editorial Authoring (`--build-catalog`):
     - Reads all live public wisdom videos on `@karmicgenie` (filtering out pure ambient/ASMR/time-lapse
       tracks and title duplicates).
     - Curates the Top-20 flagship launch showcase (diverse across Bhagavad Gita, Upanishads, Mahabharata,
       Ramayana, 28 Shaiva Agamas, Singularity Chronicles, Modern Mind & 7D Shorts), followed by
       round-robin pillar interleaving for all remaining daily posts.
     - Uses Gemini (`gemini-2.5-flash` via `google-genai`) in structured JSON batches to author deeply
       insightful, standalone, mobile-first English wisdom posts grounded 100% in each video's actual
       title, textual anchor, chapters, and description.
     - Enforces strict Zero-CTA, Zero-Emoji, and Zero-Company-Name editorial hygiene.

  2. Luxury 2-Slide `1:1` (`1080x1080`) Visual Carousel Cards:
     - Slide 1 (`slide_01_hero.jpg`): Midnight-indigo & 24K gold editorial showcase featuring the uncropped
       `16:9` high-res video artwork framed cleanly inside a rounded gold-bordered cinema plate, topped by
       the official `@karmicgenie` emblem + series pill, and anchored below with crisp bold typography,
       source citation, and `Swipe for 3 Key Takeaways ->`.
     - Slide 2 (`slide_02_takeaways.jpg`): High-contrast dark-indigo glass summary card with three
       gold-badged (`01`, `02`, `03`) mobile-readable wisdom takeaways and a closing reflection prompt.

  3. Live Publishing & Native YouTube Cloud Scheduling:
     - `--publish-now N`: Publishes N pending posts live immediately via local headless Chrome CDP
       (`127.0.0.1:9225`) or `--cloud-headless --storage-state`, verifying a brand-new `/post/Ugk...` URL
       after every single submission.
     - `--schedule-days N`: Pre-schedules upcoming posts 1/day at `5:30 PM IST` (`12:00 PM UTC` / `7:00 AM EST`)
       directly inside YouTube's first-party `SCHEDULED` queue so Google's servers publish every day on
       autopilot even when the workstation is powered off.
     - Persists incremental state (`state.json`) locally + to Google Drive (`gdrive:KarmicGenie/Daily_Community_Posts/`)
       so GitHub Actions seamlessly tops up the 35-day rolling buffer across all 171+ wisdom videos.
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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data" / "karmicgenie_community_posts"
CATALOG_PATH = DATA_DIR / "catalog.json"
STATE_PATH = DATA_DIR / "state.json"
LOGO_PATH = REPO_ROOT / "data" / "brand" / "karmicgenie_logo.png"

_LOCAL_GDRIVE_DIR = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/karmicgenie_community_posts")
CARDS_ROOT = _LOCAL_GDRIVE_DIR / "cards" if _LOCAL_GDRIVE_DIR.parent.exists() else Path("/tmp/karmicgenie_community_cards")
RCLONE_REMOTE_BASE = "gdrive:KarmicGenie/Daily_Community_Posts"

KG_CHANNEL_ID = "UCmixCKV4uTv3wIp634IRLXg"
KG_POSTS_URL = f"https://www.youtube.com/channel/{KG_CHANNEL_ID}/posts"
DEFAULT_CDP_URL = os.environ.get("YT_CDP_URL", "http://127.0.0.1:9225")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DEFAULT_SCHEDULE_TIME_12H = "5:30 PM"  # 5:30 PM IST = 12:00 PM UTC = 7:00 AM EST (Global + India overlap)

# Curated Top-20 Launch Showcase IDs (diverse across Gita, Upanishads, Epics, Agamas, Singularity, Mind & 7D)
LAUNCH_20_IDS = [
    "rETNaFlxUZw",  # Equalize Your Breath in 60 Seconds: Krishna's Emergency Override for Panic
    "5i2IFciPUP8",  # DA · DA · DA: How One Thunderclap Diagnosed Every Human Flaw
    "Qdsb2alHCDk",  # Poison Upfront, Nectar Forever: Krishna's Law of Real vs Counterfeit Joy
    "8pMcYa-yHvA",  # 'Come Back Tomorrow' Loses to Time: Yudhishthira's Law of Immediate Kindness
    "J9z2vGygtsU",  # Kamika Agama Ch. 1: The Cosmic Blueprint — Revelation on Mount Kailasa
    "IKPem5L0t2o",  # Decades Sweeping One Quiet Path: Why Rama Walked Straight to Sabari's Hut
    "JMBwcK7atFA",  # Real Sweat From an Imaginary Snake: How One Lantern Ends Fear Instantly
    "zWju3qw3eeg",  # 83% Memory Collapse: The MIT Cognitive Debt Study & The 10-80-10 Brain Protocol
    "BQbKdoVWwAU",  # Know One Thing, Understand Everything: The Upanishadic Spider Secret
    "4qZkbIpBSmo",  # Year 2027: Silicon Photonics, 3D World Models & The Spatial Industrial Shift
    "bVVz4uD_vXo",  # Four Handfuls of Parched Rice: Why Poverty & Wealth Both Bowed to Sudama
    "V65BTuAP9ng",  # Even If All Mithila Burns, Nothing Mine Burns: King Janaka's Stoic Secret
    "tE8WC5nKLAY",  # The 28 Indian Vedic Shaiva Agamas — Cosmic Blueprint of Sacred Temples & Dharma
    "XPX4UGDMEFE",  # 58 Nights on Iron Arrows: How Bhishma Mastered Conscious Departure
    "Hudrt5Y_CGE",  # Three Lifetimes of Study Equal Three Handfuls of Dust: Bharadvaja's Wake-Up
    "7qJBLIa-96U",  # Why Peace Feels Invisible: The Hidden Fire & Butter Secret
    "Rs4GRx_jdGw",  # The Crow & the Falling Coconut: How Your Brain Invents Fake Curses
    "bb3Sy7fEXnM",  # Year 2050: The Unified Living Planetary Household — World Industry & Dharma Crowned
    "4lKLldCL4yM",  # Death simply hands you your soul's report card
    "GSslzrrK8NM",  # Intelligent Man vs. Wise Man — The Hidden Daily Choice
]

ASMR_EXCLUDE_KEYWORDS = (
    "asmr", "432hz", "ambient", "rain ", "waterfall", "ocean waves",
    "time-lapse", "timelapse", "relaxing music", "deep sleep music",
    "study music", "zen garden", "fireplace", "healing frequencies",
    "binaural", "white noise", "soothing", "blooming time-lapse",
    "growth time-lapse",
)

FORBIDDEN_CTA_PHRASES = (
    "subscribe", "unsubscribe", "hit the bell", "click the bell", "ring the bell",
    "notification bell", "smash that like", "drop a like", "like and share",
    "leave a comment", "comment below", "tell us in the comments", "let us know in the comments",
    "follow for more", "follow us", "don't forget to like",
    "#viral", "#trending", "#fyp", "corporate greed", "heartless",
)

FORBIDDEN_COMPANY_NAMES = (
    "amazon", "microsoft", "google", "facebook", "oracle",
    "cisco", "intel", "barclays", "uber", "infosys",
)
FORBIDDEN_COMPANY_EXACT = ("UPS", "TCS", "Meta", "Dell")

BOLD_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/inter-zorin-os/Inter-Bold.ttf",
    "/usr/share/fonts/truetype/inter-zorin-os/Inter-ExtraBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
SEMI_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/inter-zorin-os/Inter-SemiBold.ttf",
    "/usr/share/fonts/truetype/inter-zorin-os/Inter-Medium.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
REG_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/inter-zorin-os/Inter-Regular.ttf",
    "/usr/share/fonts/truetype/inter-zorin-os/Inter-Medium.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
SERIF_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
]

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
    "\uFE0F\u200D"
    "]+",
    flags=re.UNICODE,
)


def strip_decorative_unicode(text: str) -> str:
    s = EMOJI_RE.sub("", text or "")
    s = (
        s.replace("•", "-")
        .replace("·", "|")
        .replace("—", " - ")
        .replace("–", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("‘", "'")
        .replace("’", "'")
        .replace("\u2026", "...")
    )
    s = re.sub(r"[ \t]{2,}", " ", s)
    return "\n".join(line.rstrip() for line in s.splitlines()).strip()


def sanitize_post_hygiene(text: str) -> str:
    s = strip_decorative_unicode(text)
    # Remove any accidental banned CTA lines or hashtags
    cleaned_lines: list[str] = []
    for line in s.splitlines():
        low = line.lower()
        if any(p in low for p in FORBIDDEN_CTA_PHRASES):
            # Strip individual hashtags if it's a hashtag line, otherwise drop CTA phrase
            if line.strip().startswith("#"):
                toks = [t for t in line.split() if t.lower() not in ("#viral", "#trending", "#fyp")]
                if toks:
                    cleaned_lines.append(" ".join(toks))
            continue
        cleaned_lines.append(line)
    out = "\n".join(cleaned_lines).strip()
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out


def assert_karmic_post_hygiene(text: str, label: str = "post") -> None:
    low = (text or "").lower()
    for bad in FORBIDDEN_CTA_PHRASES:
        if bad in low:
            raise ValueError(f"HYGIENE VIOLATION in {label}: found forbidden CTA phrase {bad!r}")
    for comp in FORBIDDEN_COMPANY_NAMES:
        if re.search(rf"\b{re.escape(comp)}\b", low):
            raise ValueError(f"HYGIENE VIOLATION in {label}: found company name {comp!r}")
    for comp_cs in FORBIDDEN_COMPANY_EXACT:
        if re.search(rf"\b{re.escape(comp_cs)}\b", text or ""):
            raise ValueError(f"HYGIENE VIOLATION in {label}: found company name {comp_cs!r}")
    if EMOJI_RE.search(text or ""):
        raise ValueError(f"HYGIENE VIOLATION in {label}: decorative emoji detected")


def parse_iso_duration_sec(iso: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def fmt_duration(sec: int) -> str:
    s = max(1, int(sec))
    m, r = divmod(s, 60)
    return f"{m}:{r:02d}"


def classify_pillar(title: str, desc: str, sec: int) -> tuple[str, str]:
    low = (title or "").lower()
    dlow = (desc or "").lower()
    if "year 20" in low or "singularity" in low or "industrial revolution" in low:
        return "singularity", "SINGULARITY 2022-2100"
    if "agama" in low or "kamika" in low:
        return "agama", "28 SHAIVA AGAMAS"
    if sec <= 75:
        return "shorts_7d", "7D WISDOM SHORT"
    if any(k in dlow for k in ("upanishad", "gita", "mahabharata", "ramayana", "vedic", "textual anchor")):
        return "vedic_stories", "VEDIC WISDOM"
    return "life_dharma", "DHARMA & MIND"


def extract_anchor_from_desc(desc: str, pillar_badge: str) -> str:
    for pat in (
        r"Textual Anchor:\s*([^\n]+)",
        r"Sacred Text Anchor:\s*([^\n]+)",
        r"Series Pillar:[^\n]*Anchor:\s*([^\n]+)",
        r"Causal & Vedic Insight[^\n]*:\s*\n\s*[•\-]\s*([^\n]+)",
    ):
        m = re.search(pat, desc or "", flags=re.IGNORECASE)
        if m:
            raw = strip_decorative_unicode(m.group(1)).split("|")[0].strip()
            if 6 <= len(raw) <= 72:
                return raw
            if len(raw) > 72:
                return raw[:69].rsplit(" ", 1)[0]
    return pillar_badge.title()


def extract_chapters_from_desc(desc: str) -> list[str]:
    out: list[str] = []
    for line in (desc or "").splitlines():
        m = re.match(r"^\s*\d{1,2}:\d{2}\s+(.+)$", line.strip())
        if m:
            ch = strip_decorative_unicode(m.group(1)).strip()
            if "sung vedic mantra" in ch.lower() or "opening" in ch.lower():
                continue
            ch = re.sub(r"^Act\s+[IVX]+\s*[\|\-:]\s*", "", ch, flags=re.IGNORECASE).strip()
            if ch and len(ch) >= 5:
                out.append(ch)
    return out


def fetch_live_videos_from_api_or_cache(cache_path: Path = Path("/tmp/karmicgenie_live_catalog.json")) -> list[dict[str, Any]]:
    """Loads live public videos on `@karmicgenie` via YouTube API (read-only) with cache fallback."""
    if cache_path.exists() and (time.time() - cache_path.stat().st_mtime) < 3600 * 6:
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(raw, list) and len(raw) > 50:
                return raw
        except Exception:
            pass

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        cred_candidates = [
            REPO_ROOT / "data" / "credentials" / "token_472322435541.json",
            REPO_ROOT / "data" / "credentials" / "token_gkd_839236964216.json",
            REPO_ROOT / "data" / "credentials" / "token_gurukulaaram.json",
            REPO_ROOT / "data" / "credentials" / "token_karmicgenie.json",
        ]
        yt = None
        for cp in cred_candidates:
            if not cp.exists():
                continue
            try:
                creds = Credentials.from_authorized_user_file(str(cp))
                if creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                cand = build("youtube", "v3", credentials=creds)
                ch = cand.channels().list(part="contentDetails", id=KG_CHANNEL_ID).execute()
                if ch.get("items"):
                    yt = cand
                    uploads_pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
                    break
            except Exception:
                continue

        if yt is not None:
            vids: list[dict[str, Any]] = []
            req = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50)
            while req:
                res = req.execute()
                vids.extend(res.get("items", []))
                req = yt.playlistItems().list_next(req, res)
            ids = [v["contentDetails"]["videoId"] for v in vids]
            details: list[dict[str, Any]] = []
            for i in range(0, len(ids), 50):
                r = yt.videos().list(part="snippet,statistics,contentDetails,status", id=",".join(ids[i : i + 50])).execute()
                details.extend(r.get("items", []))
            cache_path.write_text(json.dumps(details, indent=2, ensure_ascii=False), encoding="utf-8")
            return details
    except Exception as exc:
        print(f"[Catalog] API refresh skipped ({exc}); falling back to cache.", flush=True)

    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    raise FileNotFoundError("No live YouTube catalog or cache available.")


def filter_and_order_wisdom_videos(raw_videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen_titles: set[str] = set()
    by_id: dict[str, dict[str, Any]] = {}
    filtered: list[dict[str, Any]] = []

    for d in raw_videos:
        vid = d["id"]
        sn = d.get("snippet", {})
        title = (sn.get("title") or "").strip()
        desc = (sn.get("description") or "").strip()
        sec = parse_iso_duration_sec(d.get("contentDetails", {}).get("duration", ""))
        low = title.lower()
        if any(k in low for k in ASMR_EXCLUDE_KEYWORDS):
            continue
        norm = re.sub(r"[^a-z0-9]+", "", low)
        if not norm or norm in seen_titles:
            continue
        seen_titles.add(norm)
        pillar, badge = classify_pillar(title, desc, sec)
        thumbs = sn.get("thumbnails", {})
        thumb_url = (
            thumbs.get("maxres", {}).get("url")
            or thumbs.get("standard", {}).get("url")
            or thumbs.get("high", {}).get("url")
            or f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg"
        )
        item = {
            "video_id": vid,
            "title": strip_decorative_unicode(title).replace("#Shorts", "").strip(),
            "duration_sec": sec,
            "duration_label": fmt_duration(sec),
            "views": int(d.get("statistics", {}).get("viewCount", 0)),
            "published_at": sn.get("publishedAt", ""),
            "pillar": pillar,
            "series_badge": badge,
            "thumbnail_url": thumb_url,
            "source_anchor_hint": extract_anchor_from_desc(desc, badge),
            "chapters_hint": extract_chapters_from_desc(desc)[:6],
            "raw_description": desc[:1400],
        }
        by_id[vid] = item
        filtered.append(item)

    # 1. Curated Launch-20 first
    ordered: list[dict[str, Any]] = []
    used: set[str] = set()
    for lid in LAUNCH_20_IDS:
        if lid in by_id and lid not in used:
            ordered.append(by_id[lid])
            used.add(lid)

    # Fill to 20 if any curated ID wasn't found
    for item in filtered:
        if len(ordered) >= 20:
            break
        if item["video_id"] not in used:
            ordered.append(item)
            used.add(item["video_id"])

    # 2. Round-robin interleave remaining items across pillars for daily variety!
    buckets: dict[str, list[dict[str, Any]]] = {
        "vedic_stories": [],
        "life_dharma": [],
        "singularity": [],
        "agama": [],
        "shorts_7d": [],
    }
    for item in filtered:
        if item["video_id"] not in used:
            buckets.setdefault(item["pillar"], []).append(item)

    pillar_cycle = ["vedic_stories", "life_dharma", "vedic_stories", "singularity", "life_dharma", "vedic_stories", "shorts_7d", "agama"]
    while any(buckets.values()):
        progressed = False
        for p in pillar_cycle:
            if buckets.get(p):
                ordered.append(buckets[p].pop(0))
                progressed = True
        if not progressed:
            break

    for idx, item in enumerate(ordered, 1):
        item["rank"] = idx
    return ordered


def _deterministic_editorial_fallback(item: dict[str, Any]) -> dict[str, Any]:
    """High-quality deterministic fallback if Gemini batch authoring skips an item."""
    raw = strip_decorative_unicode(item["raw_description"])
    paras = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip() and not p.strip().startswith(("Chronological", "Key Chapters", "Chapters:", "Watch ", "Series ", "Full ", "#"))]
    p1 = paras[0][:340] if paras else f"Inside {item['title']} lies a timeless lesson for navigating modern life with steadiness and clarity."
    p2 = paras[1][:320] if len(paras) > 1 and len(paras[1]) > 40 else "When we slow down long enough to examine the hidden cause beneath our impulses, ordinary challenges turn into doorways of lasting wisdom."
    chaps = item.get("chapters_hint") or []
    takeaways = [
        f"Core shift: {chaps[0]}" if len(chaps) > 0 else "Pause before reacting so awareness leads the choice instead of impulse.",
        f"Deeper principle: {chaps[1]}" if len(chaps) > 1 else "Align daily action with conscience, dignity, and long-term purpose.",
        f"Living practice: {chaps[2]}" if len(chaps) > 2 else "Return to steady inner clarity whenever external noise escalates.",
    ]
    return {
        "card_headline": item["title"][:68],
        "teaser_hook": p1.split(".")[0][:88] + ".",
        "essay_p1": p1,
        "essay_p2": p2,
        "takeaways": takeaways,
        "source_anchor": item["source_anchor_hint"][:64],
        "reflection_question": "Where in your week would applying this principle bring immediate calm and clarity?",
        "hashtags": ["#KarmicGenie", "#VedicWisdom", "#Philosophy", "#PurposefulLiving"],
    }


def author_batch_with_gemini(batch: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Uses Gemini 2.5 Flash to author crisp, profound, scroll-stopping English Community Posts."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        env_p = REPO_ROOT / ".env"
        if env_p.exists():
            for ln in env_p.read_text(encoding="utf-8").splitlines():
                if ln.startswith("GEMINI_API_KEY="):
                    api_key = ln.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not api_key:
        return {}

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    compact_inputs = []
    for it in batch:
        compact_inputs.append(
            {
                "video_id": it["video_id"],
                "title": it["title"],
                "series_badge": it["series_badge"],
                "source_anchor_hint": it["source_anchor_hint"],
                "chapters": it["chapters_hint"][:5],
                "description_excerpt": it["raw_description"][:750],
            }
        )

    prompt = (
        "You are the Chief Editorial Writer for @KarmicGenie (The Karmic Genie Show), a dignified, high-signal "
        "YouTube philosophy channel blending ancient Vedic/Upanishadic/Gita/Agama wisdom with modern clarity and "
        "humanity's future (2022-2100).\n\n"
        "For EACH video in the JSON array below, author an unforgettable, scroll-stopping YouTube Community Post "
        "object that delivers genuine standalone wisdom AND naturally makes readers want to watch the full film.\n\n"
        "STRICT EDITORIAL LAWS (NEVER VIOLATE):\n"
        "1. ZERO emojis, ZERO decorative symbols (plain ASCII punctuation only).\n"
        "2. ZERO engagement-bait or CTAs: NEVER write 'subscribe', 'like', 'share', 'comment below', 'tell us in "
        "the comments', 'hit the bell', 'follow for more', '#viral', '#trending', '#fyp'.\n"
        "3. ZERO specific real-world company names (no Amazon, Microsoft, Google, Meta, etc.) and ZERO blame/cynical tone.\n"
        "4. Write with literary grace, psychological sharpness, and warm wisdom (like a timeless journal essay — never cheesy or generic).\n"
        "5. Ground every single detail strictly in that video's title, chapters, and description.\n"
        "6. Exact JSON keys per item:\n"
        "   - video_id: exact matching ID\n"
        "   - card_headline: punchy 4-9 word headline for the 1:1 visual card (max 62 chars)\n"
        "   - teaser_hook: 1 arresting intrigue sentence for mobile Line 2 above the fold (55-82 chars, NO trailing arrow)\n"
        "   - essay_p1: 2-3 vivid sentences setting up the story/paradox/problem (220-340 chars)\n"
        "   - essay_p2: 2-3 illuminating sentences delivering the Vedic/philosophical turn (220-340 chars)\n"
        "   - takeaways: array of EXACTLY 3 crisp, specific, memorable insights (each 65-115 chars, no bullet prefixes)\n"
        "   - source_anchor: clean source citation (max 56 chars, e.g. 'Bhagavad Gita 5.27 & Hatha Pradipika')\n"
        "   - reflection_question: 1 quiet, deeply thought-provoking question (max 115 chars, NO 'comment below!')\n"
        "   - hashtags: array of 3-4 clean topical hashtags (always starting with '#KarmicGenie')\n\n"
        f"INPUT VIDEOS JSON:\n{json.dumps(compact_inputs, ensure_ascii=False)}"
    )

    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.55,
        ),
    )
    txt = (resp.text or "").strip()
    parsed = json.loads(txt)
    if isinstance(parsed, dict):
        parsed = parsed.get("posts") or parsed.get("items") or list(parsed.values())[0]
    out: dict[str, dict[str, Any]] = {}
    if isinstance(parsed, list):
        for obj in parsed:
            if isinstance(obj, dict) and obj.get("video_id"):
                out[str(obj["video_id"])] = obj
    return out


def compose_post_text(item: dict[str, Any], ed: dict[str, Any]) -> str:
    """Builds the mobile-first 2-line above-the-fold Community Post text."""
    series_label = item["series_badge"].title().replace("7d", "7D").replace("2022-2100", "2022-2100")
    headline = sanitize_post_hygiene(ed.get("card_headline") or item["title"]).strip()
    hook = sanitize_post_hygiene(ed.get("teaser_hook") or "").strip().rstrip(".")
    p1 = sanitize_post_hygiene(ed.get("essay_p1") or "").strip()
    p2 = sanitize_post_hygiene(ed.get("essay_p2") or "").strip()
    takeaways = [sanitize_post_hygiene(t).strip().lstrip("-• ") for t in (ed.get("takeaways") or []) if str(t).strip()][:3]
    source = sanitize_post_hygiene(ed.get("source_anchor") or item["source_anchor_hint"]).strip()
    refl = sanitize_post_hygiene(ed.get("reflection_question") or "").strip()
    tags_raw = ed.get("hashtags") or ["#KarmicGenie", "#VedicWisdom", "#Philosophy"]
    tags: list[str] = []
    for t in tags_raw:
        tt = sanitize_post_hygiene(str(t)).strip()
        if tt and tt.startswith("#") and tt.lower() not in ("#viral", "#trending", "#fyp") and tt not in tags:
            tags.append(tt)
    if "#KarmicGenie" not in tags:
        tags.insert(0, "#KarmicGenie")
    tags = tags[:4]

    # Line 1 & Line 2: ZERO blank line between them so YouTube mobile shows BOTH above `...Read more`!
    line1 = f"{series_label} | {headline}"
    line2 = f"{hook} - swipe for the 3-point takeaway ->"

    bullets = "\n".join(f"- {t}" for t in takeaways)
    video_url = f"https://youtu.be/{item['video_id']}"

    parts = [
        f"{line1}\n{line2}",
        p1,
        p2,
        f"Key Takeaways:\n{bullets}",
        f"Source: {source}",
        f"Reflection: {refl}",
        f"Watch the full film ({item['duration_label']}): {video_url}",
        " ".join(tags),
    ]
    full_text = sanitize_post_hygiene("\n\n".join(p for p in parts if p.strip()))
    assert_karmic_post_hygiene(full_text, f"video:{item['video_id']}")
    return full_text


from karmicgenie_editorial_writer import synthesize_editorial_for_video


def build_or_update_catalog(force_rebuild: bool = False) -> list[dict[str, Any]]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    existing_by_id: dict[str, dict[str, Any]] = {}
    if CATALOG_PATH.exists() and not force_rebuild:
        try:
            for row in json.loads(CATALOG_PATH.read_text(encoding="utf-8")):
                existing_by_id[row["video_id"]] = row
        except Exception:
            pass

    raw = fetch_live_videos_from_api_or_cache()
    ordered = filter_and_order_wisdom_videos(raw)
    print(f"[Catalog] Building/updating {len(ordered)} wisdom posts (Launch-20 hand-crafted + 151 deep structured)...", flush=True)

    final_catalog: list[dict[str, Any]] = []
    for item in ordered:
        vid = item["video_id"]
        if vid in existing_by_id and existing_by_id[vid].get("editorial") and not force_rebuild:
            ed = existing_by_id[vid]["editorial"]
        else:
            ed = synthesize_editorial_for_video(item)

        try:
            post_text = compose_post_text(item, ed)
        except ValueError as verr:
            print(f"  [Hygiene Fallback] {vid}: {verr}", flush=True)
            ed = _deterministic_editorial_fallback(item)
            post_text = compose_post_text(item, ed)

        clean_ed = {
            "card_headline": sanitize_post_hygiene(ed.get("card_headline") or item["title"]).strip()[:68],
            "teaser_hook": sanitize_post_hygiene(ed.get("teaser_hook") or "").strip()[:105],
            "essay_p1": sanitize_post_hygiene(ed.get("essay_p1") or "").strip(),
            "essay_p2": sanitize_post_hygiene(ed.get("essay_p2") or "").strip(),
            "takeaways": [sanitize_post_hygiene(t).strip().lstrip("-• ") for t in (ed.get("takeaways") or []) if str(t).strip()][:3],
            "source_anchor": sanitize_post_hygiene(ed.get("source_anchor") or item["source_anchor_hint"]).strip()[:64],
            "reflection_question": sanitize_post_hygiene(ed.get("reflection_question") or "").strip()[:135],
            "hashtags": [sanitize_post_hygiene(str(t)).strip() for t in (ed.get("hashtags") or ["#KarmicGenie", "#VedicWisdom"]) if str(t).strip().startswith("#")][:4],
        }
        while len(clean_ed["takeaways"]) < 3:
            clean_ed["takeaways"].append("Steady awareness transforms momentary reaction into lasting clarity.")

        row = {
            "rank": item["rank"],
            "video_id": vid,
            "title": item["title"],
            "duration_sec": item["duration_sec"],
            "duration_label": item["duration_label"],
            "pillar": item["pillar"],
            "series_badge": item["series_badge"],
            "thumbnail_url": item["thumbnail_url"],
            "editorial": clean_ed,
            "post_text": post_text,
        }
        final_catalog.append(row)

    CATALOG_PATH.write_text(json.dumps(final_catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Catalog] Saved {len(final_catalog)} hygiene-verified posts -> {CATALOG_PATH}", flush=True)
    return final_catalog


# ==============================================================================
# LUXURY 2-SLIDE 1:1 (1080x1080) EDITORIAL CARD RENDERER
# ==============================================================================

def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int) -> list[str]:
    words = (text or "").strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        trial = f"{cur} {w}"
        bb = draw.textbbox((0, 0), trial, font=font)
        if (bb[2] - bb[0]) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                break
    # Collect any remaining words into last line, trimming cleanly with "..." if needed
    used_words = sum(len(l.split()) for l in lines)
    rem = words[used_words:]
    last = " ".join(rem)
    while last and (draw.textbbox((0, 0), last, font=font)[2] - draw.textbbox((0, 0), last, font=font)[0]) > max_w:
        parts = last.rsplit(" ", 1)
        if len(parts) == 1:
            last = last[:-4].rstrip() + "..."
            break
        last = parts[0].rstrip(",;:-") + "..."
    if last:
        lines.append(last)
    return lines[:max_lines]


def _download_thumbnail_rgb(video_id: str, primary_url: str, cache_dir: Path) -> Image.Image:
    cache_dir.mkdir(parents=True, exist_ok=True)
    raw_file = cache_dir / f"{video_id}_thumb.jpg"
    if raw_file.exists() and raw_file.stat().st_size > 8000:
        return ImageOps.exif_transpose(Image.open(raw_file)).convert("RGB")

    urls = [
        primary_url,
        f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg",
        f"https://i.ytimg.com/vi/{video_id}/sddefault.jpg",
        f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
    ]
    for u in urls:
        if not u:
            continue
        try:
            r = requests.get(u, timeout=15)
            if r.status_code == 200 and len(r.content) > 6000:
                img = ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB")
                # Reject YouTube's 120x90 grey placeholder
                if img.width >= 320 and img.height >= 180:
                    # Crop 4:3 letterbox bars on sddefault/hqdefault so 16:9 cinema plate is spotless
                    ratio = img.width / float(img.height)
                    if ratio < 1.55:
                        target_h = int(round(img.width * 9 / 16))
                        top = max(0, (img.height - target_h) // 2)
                        img = img.crop((0, top, img.width, top + target_h))
                    img.save(raw_file, "JPEG", quality=93)
                    return img
        except Exception:
            continue
    # Fallback midnight-indigo canvas
    return Image.new("RGB", (1280, 720), (14, 20, 42))


def _load_circular_logo(diameter: int) -> Image.Image | None:
    if not LOGO_PATH.exists():
        return None
    logo = Image.open(LOGO_PATH).convert("RGBA")
    logo = ImageOps.fit(logo, (diameter, diameter), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", (diameter, diameter), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)
    out = Image.new("RGBA", (diameter + 6, diameter + 6), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, diameter + 5, diameter + 5), fill=(235, 198, 112, 235))
    out.paste(logo, (3, 3), mask)
    return out


def _make_luxury_backdrop(thumb_rgb: Image.Image, size: int = 1080) -> Image.Image:
    bg = ImageOps.fit(thumb_rgb, (size, size), method=Image.Resampling.LANCZOS)
    bg = ImageEnhance.Color(bg).enhance(0.75)
    bg = ImageEnhance.Brightness(bg).enhance(0.18).filter(ImageFilter.GaussianBlur(radius=26))
    canvas = bg.convert("RGBA")
    # Midnight-indigo atmospheric veil
    veil = Image.new("RGBA", (size, size), (9, 13, 28, 175))
    canvas = Image.alpha_composite(canvas, veil)
    # Subtle top-center warm golden aura
    aura = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ad = ImageDraw.Draw(aura)
    for r in range(420, 40, -20):
        alpha = int(10 * (1.0 - r / 420.0))
        ad.ellipse((size // 2 - r, 80 - r // 2, size // 2 + r, 80 + r // 2), fill=(235, 198, 112, alpha))
    return Image.alpha_composite(canvas, aura)


def render_2slide_cards(row: dict[str, Any], out_dir: Path) -> list[Path]:
    """Renders Slide 1 (Hero Cinema Card) and Slide 2 (3-Key-Takeaways Card) at 1080x1080."""
    out_dir.mkdir(parents=True, exist_ok=True)
    vid = row["video_id"]
    s1_path = out_dir / f"{vid}_slide_01_hero.jpg"
    s2_path = out_dir / f"{vid}_slide_02_takeaways.jpg"
    if s1_path.exists() and s2_path.exists() and s1_path.stat().st_size > 20000 and s2_path.stat().st_size > 20000:
        return [s1_path, s2_path]

    size = 1080
    ed = row["editorial"]
    thumb_rgb = _download_thumbnail_rgb(vid, row.get("thumbnail_url", ""), out_dir / "_thumbs")
    logo_sm = _load_circular_logo(58)

    f_badge = _load_font(BOLD_FONT_CANDIDATES, 21)
    f_brand = _load_font(SEMI_FONT_CANDIDATES, 22)
    f_head = _load_font(BOLD_FONT_CANDIDATES, 44)
    f_hook = _load_font(SEMI_FONT_CANDIDATES, 26)
    f_meta = _load_font(SEMI_FONT_CANDIDATES, 20)
    f_s2_title = _load_font(SERIF_BOLD_CANDIDATES, 34)
    f_s2_src = _load_font(SEMI_FONT_CANDIDATES, 21)
    f_num = _load_font(BOLD_FONT_CANDIDATES, 26)
    f_take = _load_font(REG_FONT_CANDIDATES, 24)
    f_refl_lbl = _load_font(BOLD_FONT_CANDIDATES, 19)
    f_refl = _load_font(SEMI_FONT_CANDIDATES, 22)

    GOLD = (235, 198, 112, 255)
    GOLD_BRIGHT = (248, 218, 138, 255)
    IVORY = (252, 250, 244, 255)
    MUTED = (196, 204, 222, 255)

    # ---------------- SLIDE 1: HERO CINEMA CARD ----------------
    c1 = _make_luxury_backdrop(thumb_rgb, size)
    ov1 = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(ov1)

    # Outer subtle luxury gold border
    d1.rounded_rectangle([20, 20, size - 20, size - 20], radius=24, outline=(235, 198, 112, 75), width=2)

    # Top header bar (y=40..108)
    x_badge = 46
    if logo_sm is not None:
        c1.alpha_composite(logo_sm, (44, 38))
        x_badge = 122

    badge_txt = row["series_badge"].upper()
    bb = d1.textbbox((0, 0), badge_txt, font=f_badge)
    bw = (bb[2] - bb[0]) + 34
    d1.rounded_rectangle([x_badge, 49, x_badge + bw, 89], radius=20, fill=(235, 198, 112, 242))
    d1.text((x_badge + 17, 56), badge_txt, font=f_badge, fill=(14, 16, 26, 255))

    handle_txt = f"@KarmicGenie  |  {row['duration_label']} film"
    hb = d1.textbbox((0, 0), handle_txt, font=f_brand)
    d1.text((size - 48 - (hb[2] - hb[0]), 56), handle_txt, font=f_brand, fill=(210, 218, 236, 230))

    # Center uncropped 16:9 Cinema Frame (992x558 at x=44, y=126)
    pw, ph = 992, 558
    px, py = (size - pw) // 2, 126
    plate = ImageOps.fit(thumb_rgb, (pw, ph), method=Image.Resampling.LANCZOS).convert("RGBA")
    rmask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(rmask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=20, fill=255)
    # Soft dark shadow behind plate
    d1.rounded_rectangle([px - 4, py + 8, px + pw + 4, py + ph + 14], radius=24, fill=(0, 0, 0, 140))
    c1 = Image.alpha_composite(c1, ov1)
    c1.paste(plate, (px, py), rmask)

    ov1b = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d1b = ImageDraw.Draw(ov1b)
    d1b.rounded_rectangle([px, py, px + pw, py + ph], radius=20, outline=(235, 198, 112, 225), width=3)

    # Bottom editorial typography showcase (vertically centered cleanly in y=696..972)
    max_tw = size - 96
    head_lines = _wrap_lines(d1b, ed["card_headline"], f_head, max_tw, max_lines=2)
    hook_lines = _wrap_lines(d1b, ed["teaser_hook"], f_hook, max_tw, max_lines=2)

    total_h = len(head_lines) * 56 + 18 + len(hook_lines) * 38
    y_cur = 696 + max(18, (274 - total_h) // 2)
    for hl in head_lines:
        d1b.text((50, y_cur + 2), hl, font=f_head, fill=(0, 0, 0, 190))
        d1b.text((48, y_cur), hl, font=f_head, fill=IVORY)
        y_cur += 56

    y_cur += 14
    for kl in hook_lines:
        d1b.text((48, y_cur), kl, font=f_hook, fill=GOLD_BRIGHT)
        y_cur += 38

    # Bottom divider + Source & Swipe cue
    d1b.line([(48, 976), (size - 48, 976)], fill=(235, 198, 112, 85), width=1)
    src_txt = f"Source: {ed['source_anchor']}"
    if len(src_txt) > 48:
        src_txt = src_txt[:45].rsplit(" ", 1)[0] + "..."
    d1b.text((48, 996), src_txt, font=f_meta, fill=MUTED)

    swipe_txt = "Swipe for 3 Key Takeaways ->"
    sb = d1b.textbbox((0, 0), swipe_txt, font=f_meta)
    d1b.text((size - 48 - (sb[2] - sb[0]), 996), swipe_txt, font=f_meta, fill=GOLD)

    Image.alpha_composite(c1, ov1b).convert("RGB").save(s1_path, "JPEG", quality=92, optimize=True)

    # ---------------- SLIDE 2: 3 KEY TAKEAWAYS CARD ----------------
    c2 = _make_luxury_backdrop(thumb_rgb, size)
    ov2 = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)

    # Main midnight-indigo glass card
    d2.rounded_rectangle([32, 32, size - 32, size - 32], radius=28, fill=(10, 14, 28, 232), outline=(235, 198, 112, 190), width=2)

    # Top badge (logo composited ON TOP of ov2 at the end so it shines at 100% brightness!)
    top_pill = "3 KEY TAKEAWAYS"
    pb = d2.textbbox((0, 0), top_pill, font=f_badge)
    d2.rounded_rectangle([64, 62, 64 + (pb[2] - pb[0]) + 36, 102], radius=20, fill=(235, 198, 112, 242))
    d2.text((82, 69), top_pill, font=f_badge, fill=(14, 16, 26, 255))

    # Title + Source
    t2_lines = _wrap_lines(d2, ed["card_headline"], f_s2_title, size - 150, max_lines=2)
    y2 = 128
    for tl in t2_lines:
        d2.text((64, y2), tl, font=f_s2_title, fill=IVORY)
        y2 += 44

    y2 += 6
    d2.text((64, y2), f"Source: {ed['source_anchor']}", font=f_s2_src, fill=GOLD)
    y2 += 40
    d2.line([(64, y2), (size - 64, y2)], fill=(235, 198, 112, 95), width=1)
    y2 += 24

    # Three crisp numbered takeaway cards
    card_h = 152
    card_gap = 20
    for idx, tk in enumerate(ed["takeaways"][:3], 1):
        top = y2 + (idx - 1) * (card_h + card_gap)
        d2.rounded_rectangle(
            [64, top, size - 64, top + card_h],
            radius=18,
            fill=(20, 27, 48, 235),
            outline=(235, 198, 112, 85),
            width=1,
        )
        # Left gold accent bar + numbered badge
        d2.rounded_rectangle([64, top, 72, top + card_h], radius=4, fill=(235, 198, 112, 230))
        d2.rounded_rectangle([94, top + 24, 152, top + 76], radius=12, fill=(235, 198, 112, 36), outline=(235, 198, 112, 180), width=1)
        num_str = f"0{idx}"
        nb = d2.textbbox((0, 0), num_str, font=f_num)
        d2.text((94 + (58 - (nb[2] - nb[0])) // 2, top + 34), num_str, font=f_num, fill=GOLD_BRIGHT)

        tk_lines = _wrap_lines(d2, tk, f_take, size - 64 - 178 - 22, max_lines=3)
        ty = top + max(20, (card_h - len(tk_lines) * 34) // 2)
        for tkl in tk_lines:
            d2.text((174, ty), tkl, font=f_take, fill=IVORY)
            ty += 34

    # Reflection callout box at bottom
    refl_top = y2 + 3 * (card_h + card_gap) + 6
    refl_bot = min(size - 96, refl_top + 126)
    d2.rounded_rectangle(
        [64, refl_top, size - 64, refl_bot],
        radius=18,
        fill=(48, 38, 18, 180),
        outline=(235, 198, 112, 165),
        width=1,
    )
    d2.text((88, refl_top + 16), "QUIET REFLECTION", font=f_refl_lbl, fill=GOLD)
    r_lines = _wrap_lines(d2, ed["reflection_question"], f_refl, size - 176, max_lines=2)
    ry = refl_top + 46
    for rl in r_lines:
        d2.text((88, ry), rl, font=f_refl, fill=IVORY)
        ry += 30

    # Footer
    foot_l = "@KarmicGenie  |  The Karmic Genie Show"
    foot_r = "Full episode link in the post caption above"
    d2.text((64, size - 74), foot_l, font=f_meta, fill=MUTED)
    frb = d2.textbbox((0, 0), foot_r, font=f_meta)
    d2.text((size - 64 - (frb[2] - frb[0]), size - 74), foot_r, font=f_meta, fill=GOLD)

    final2 = Image.alpha_composite(c2, ov2)
    if logo_sm is not None:
        final2.alpha_composite(logo_sm, (size - 64 - 64, 52))
    final2.convert("RGB").save(s2_path, "JPEG", quality=92, optimize=True)
    return [s1_path, s2_path]


# ==============================================================================
# STATE MANAGEMENT & GOOGLE DRIVE SYNC
# ==============================================================================

def load_state() -> dict[str, Any]:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"published": {}, "scheduled": {}, "updated_at": ""}


def save_state(state: dict[str, Any], sync_drive: bool = True) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    if sync_drive and shutil.which("rclone"):
        subprocess.run(["rclone", "copy", str(STATE_PATH), RCLONE_REMOTE_BASE], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pull_state_from_drive() -> None:
    if not shutil.which("rclone"):
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_remote = Path("/tmp/_kg_remote_state.json")
    tmp_remote.unlink(missing_ok=True)
    r = subprocess.run(["rclone", "copyto", f"{RCLONE_REMOTE_BASE}/state.json", str(tmp_remote)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if r.returncode == 0 and tmp_remote.exists():
        remote_st = json.loads(tmp_remote.read_text(encoding="utf-8"))
        local_st = load_state()
        merged = {
            "published": {**remote_st.get("published", {}), **local_st.get("published", {})},
            "scheduled": {**remote_st.get("scheduled", {}), **local_st.get("scheduled", {})},
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        STATE_PATH.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp_remote.unlink(missing_ok=True)


# ==============================================================================
# YOUTUBE COMMUNITY POST COMPOSER (CDP 9225 OR HEADLESS STORAGE_STATE)
# ==============================================================================

def ensure_karmicgenie_account(page) -> None:
    page.goto(KG_POSTS_URL, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(3500)
    placeholder = page.locator("#placeholder-area, #simplebox-placeholder").first
    if placeholder.count() > 0 and placeholder.is_visible():
        placeholder.click(no_wait_after=True)
        page.wait_for_timeout(1200)

    has_dialog = page.locator("ytd-backstage-post-dialog-renderer").count() > 0
    dialog_text = page.locator("ytd-backstage-post-dialog-renderer").inner_text() if has_dialog else ""
    if not has_dialog or "Karmic Genie" not in dialog_text:
        print("  [Account Switch] Switching active YouTube channel to Karmic Genie (@KarmicGenie)...", flush=True)
        page.goto("https://www.youtube.com", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(3000)
        page.locator("button#avatar-btn, ytd-topbar-menu-button-renderer button[aria-label='Account menu']").first.click(no_wait_after=True)
        page.wait_for_timeout(1500)
        page.locator("ytd-compact-link-renderer:has-text('Switch account'), tp-yt-paper-item:has-text('Switch account')").first.click(no_wait_after=True)
        page.wait_for_timeout(2500)
        page.locator("ytd-account-item-renderer:has-text('@KarmicGenie')").first.click(no_wait_after=True)
        page.wait_for_timeout(4500)
        page.goto(KG_POSTS_URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4000)
        placeholder = page.locator("#placeholder-area, #simplebox-placeholder").first
        if placeholder.count() > 0 and placeholder.is_visible():
            placeholder.click(no_wait_after=True)
            page.wait_for_timeout(1500)

    has_dialog = page.locator("ytd-backstage-post-dialog-renderer").count() > 0
    dialog_text = page.locator("ytd-backstage-post-dialog-renderer").inner_text() if has_dialog else ""
    if not has_dialog or "Karmic Genie" not in dialog_text:
        raise RuntimeError(f"Failed to verify @KarmicGenie Community Post composer (dialog={has_dialog}, text={dialog_text[:80]!r})")


def _populate_composer(page, post_text: str, image_paths: list[Path]) -> str:
    ensure_karmicgenie_account(page)
    prev_top = ""
    top_link = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
    if top_link.count() > 0:
        prev_top = top_link.get_attribute("href") or ""

    img_btn = page.locator("ytd-backstage-post-dialog-renderer button:has-text('Image'):visible, button[aria-label='Add an image']:visible").first
    if img_btn.count() > 0 and img_btn.is_visible():
        img_btn.click(no_wait_after=True)
    else:
        page.evaluate(
            """() => {
                const btns = Array.from(document.querySelectorAll('ytd-backstage-post-dialog-renderer button'));
                const b = btns.find(el => el.offsetParent !== null && ((el.innerText || '').trim() === 'Image' || (el.getAttribute('aria-label') || '').toLowerCase().includes('image')));
                if (b) b.click();
            }"""
        )
    page.wait_for_timeout(1600)

    file_input = page.locator('input[type="file"][multiple], ytd-backstage-image-upload-renderer input[type="file"]').first
    file_input.set_input_files([str(p.resolve()) for p in image_paths])
    page.wait_for_timeout(4800)
    for _ in range(22):
        if page.locator("ytd-backstage-image-upload-renderer tp-yt-paper-spinner-lite[active]").count() == 0:
            break
        page.wait_for_timeout(1000)

    editor = page.locator("ytd-backstage-post-dialog-renderer #contenteditable-root").first
    editor.click(no_wait_after=True)
    page.wait_for_timeout(300)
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
    page.wait_for_timeout(1200)
    return prev_top


def publish_post_live(page, row: dict[str, Any], images: list[Path], dry_run: bool = False) -> str:
    prev_top = _populate_composer(page, row["post_text"], images)
    if dry_run:
        shot = f"/tmp/kg_live_dryrun_{row['video_id']}.png"
        page.screenshot(path=shot)
        return shot

    post_btn = page.locator("ytd-backstage-post-dialog-renderer #submit-button button").first
    for _ in range(12):
        if post_btn.is_enabled():
            break
        page.wait_for_timeout(800)
    if not post_btn.is_enabled():
        raise RuntimeError("Post submit button remained disabled")

    post_btn.click(no_wait_after=True)
    page.wait_for_timeout(5500)

    # Check rate-limit toast immediately
    toast = page.locator("tp-yt-paper-toast:visible")
    if toast.count() > 0:
        t_txt = (toast.first.inner_text() or "").strip()
        if any(k in t_txt.lower() for k in ("limit", "try again", "too many", "couldn't", "error")):
            raise RuntimeError(f"RATE_LIMITED: {t_txt}")

    new_href = ""
    for _ in range(7):
        top_el = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
        if top_el.count() > 0:
            cand = top_el.get_attribute("href") or ""
            if cand and cand != prev_top:
                new_href = cand
                break
        page.wait_for_timeout(1000)

    if not new_href:
        page.goto(KG_POSTS_URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4000)
        top_el = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
        cand = (top_el.get_attribute("href") or "") if top_el.count() > 0 else ""
        if cand and cand != prev_top:
            new_href = cand

    if not new_href:
        raise RuntimeError("RATE_LIMITED: Top feed post href unchanged after clicking Post")

    return f"https://www.youtube.com{new_href}" if new_href.startswith("/") else new_href


def schedule_post_youtube_cloud(
    page,
    row: dict[str, Any],
    images: list[Path],
    target_dt: datetime.date,
    time_label_12h: str = DEFAULT_SCHEDULE_TIME_12H,
    dry_run: bool = False,
) -> str:
    _populate_composer(page, row["post_text"], images)

    action_btn = page.locator("ytd-backstage-post-dialog-renderer button[aria-label='Action menu']:visible").last
    for _ in range(12):
        if action_btn.is_enabled():
            break
        page.wait_for_timeout(800)
    if not action_btn.is_enabled():
        raise RuntimeError("Schedule Action menu chevron remained disabled")

    action_btn.click(no_wait_after=True)
    page.wait_for_timeout(1200)
    page.locator("tp-yt-paper-item:has-text('Schedule post'), ytd-menu-service-item-renderer:has-text('Schedule post')").first.click(no_wait_after=True)
    page.wait_for_timeout(1800)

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
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)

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

    picked_date = (date_trigger.inner_text() or "").strip()
    picked_time = (time_trigger.inner_text() or "").strip()
    if date_label.lower() not in picked_date.lower():
        raise RuntimeError(f"Date picker mismatch: wanted '{date_label}', got '{picked_date}'")

    if dry_run:
        shot = f"/tmp/kg_sched_dryrun_{target_dt.isoformat()}_{row['video_id']}.png"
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
    page.wait_for_timeout(5000)

    toast = page.locator("tp-yt-paper-toast:visible")
    if toast.count() > 0:
        t_txt = (toast.first.inner_text() or "").strip()
        if any(k in t_txt.lower() for k in ("limit", "try again", "too many", "couldn't", "error")):
            raise RuntimeError(f"RATE_LIMITED: {t_txt}")

    return f"youtube_scheduled://{KG_CHANNEL_ID}/{target_dt.isoformat()}/{picked_time}"


def export_karmicgenie_storage_state(cdp_url: str, out_path: Path) -> Path:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(cdp_url)
        ctx = b.contexts[0]
        page = ctx.new_page()
        try:
            ensure_karmicgenie_account(page)
            ctx.storage_state(path=str(out_path))
        finally:
            page.close()
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="@karmicgenie Daily Wisdom Community Post Publisher & Cloud Scheduler")
    ap.add_argument("--build-catalog", action="store_true", help="Refresh video catalog & author editorial posts via Gemini")
    ap.add_argument("--force-rebuild", action="store_true", help="Re-author all catalog entries from scratch")
    ap.add_argument("--render-sample", type=int, default=0, help="Render first N 2-slide visual cards for QA inspection")
    ap.add_argument("--publish-now", type=int, default=0, help="Publish N pending wisdom posts live immediately")
    ap.add_argument("--schedule-days", type=int, default=0, help="Maintain a rolling N-day future buffer in YouTube Cloud SCHEDULED queue (1/day)")
    ap.add_argument("--schedule-time", default=DEFAULT_SCHEDULE_TIME_12H, help="Daily schedule time in local picker timezone (default: '5:30 PM')")
    ap.add_argument("--max-ops", type=int, default=65, help="Max total live+scheduled submissions in this run")
    ap.add_argument("--cdp-url", default=DEFAULT_CDP_URL)
    ap.add_argument("--cloud-headless", action="store_true", help="Run standalone Playwright Chromium with --storage-state")
    ap.add_argument("--storage-state", default="", help="Path to Playwright storage_state JSON")
    ap.add_argument("--no-drive-sync", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    pull_state_from_drive()

    if args.build_catalog or not CATALOG_PATH.exists():
        catalog = build_or_update_catalog(force_rebuild=args.force_rebuild)
        if not args.no_drive_sync and shutil.which("rclone"):
            subprocess.run(["rclone", "copy", str(CATALOG_PATH), RCLONE_REMOTE_BASE], check=False)
    else:
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    if args.render_sample > 0:
        for row in catalog[: args.render_sample]:
            paths = render_2slide_cards(row, CARDS_ROOT)
            print(f"[Sample Card #{row['rank']}] {row['video_id']} -> {[str(p) for p in paths]}", flush=True)
            print("--- POST TEXT PREVIEW ---\n" + row["post_text"] + "\n-------------------------", flush=True)

    if args.publish_now <= 0 and args.schedule_days <= 0:
        return

    state = load_state()
    published = state.setdefault("published", {})
    scheduled = state.setdefault("scheduled", {})
    used_video_ids = set(published.keys()) | set(scheduled.keys())

    # Map existing scheduled dates so we never double-book a day
    booked_dates = {v.get("scheduled_date") for v in scheduled.values() if v.get("scheduled_date")}
    today_ist = datetime.datetime.now(IST).date()

    pending_rows = [r for r in catalog if r["video_id"] not in used_video_ids]
    print(
        f"[Queue] Catalog={len(catalog)} | Published={len(published)} | Scheduled={len(scheduled)} | Pending={len(pending_rows)}",
        flush=True,
    )

    from playwright.sync_api import sync_playwright

    ops_done = 0
    pub_done = 0
    sched_done = 0

    with sync_playwright() as pw:
        if args.cloud_headless:
            if not args.storage_state or not Path(args.storage_state).exists():
                raise FileNotFoundError(f"Missing --storage-state file: {args.storage_state}")
            browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
            ctx = browser.new_context(
                storage_state=args.storage_state,
                viewport={"width": 1600, "height": 1050},
                timezone_id="Asia/Kolkata",
                user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
            )
            page = ctx.new_page()
            close_browser = True
        else:
            browser = pw.chromium.connect_over_cdp(args.cdp_url)
            ctx = browser.contexts[0]
            page = ctx.new_page()
            close_browser = False

        try:
            # 1. Live Immediate Batch (`--publish-now`)
            if args.publish_now > 0:
                to_pub = pending_rows[: args.publish_now]
                for row in to_pub:
                    if ops_done >= args.max_ops:
                        break
                    vid = row["video_id"]
                    cards = render_2slide_cards(row, CARDS_ROOT)
                    print(f"[LIVE {pub_done+1}/{len(to_pub)}] Publishing #{row['rank']} ({vid}) {row['title'][:65]}...", flush=True)
                    try:
                        post_url = publish_post_live(page, row, cards, dry_run=args.dry_run)
                        print(f"  -> OK: {post_url}", flush=True)
                        if not args.dry_run:
                            published[vid] = {
                                "rank": row["rank"],
                                "title": row["title"],
                                "post_url": post_url,
                                "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            }
                            used_video_ids.add(vid)
                            save_state(state, sync_drive=not args.no_drive_sync)
                        pub_done += 1
                        ops_done += 1
                        time.sleep(5)
                    except Exception as exc:
                        print(f"  [LIVE ERR] {vid}: {exc}", flush=True)
                        if "RATE_LIMITED" in str(exc):
                            print("[Rate Limit Guard] Stopping live batch cleanly; progress saved.", flush=True)
                            break

            # Refresh pending list after live batch
            pending_rows = [r for r in catalog if r["video_id"] not in used_video_ids]

            # 2. Native YouTube Cloud Daily Scheduler (`--schedule-days`)
            if args.schedule_days > 0 and ops_done < args.max_ops and pending_rows:
                # Find unbooked future dates within [today+1 .. today+schedule_days]
                # If all dates in that window are booked, do nothing (buffer full!)
                target_dates: list[datetime.date] = []
                for offset in range(1, args.schedule_days + 1):
                    dt = today_ist + datetime.timedelta(days=offset)
                    if dt.isoformat() not in booked_dates:
                        target_dates.append(dt)

                print(f"[Schedule] Open daily slots in next {args.schedule_days}d window: {len(target_dates)}", flush=True)
                for target_dt, row in zip(target_dates, pending_rows):
                    if ops_done >= args.max_ops:
                        print(f"[Max Ops Reached] Stopping cleanly at {ops_done} ops; state saved.", flush=True)
                        break
                    vid = row["video_id"]
                    cards = render_2slide_cards(row, CARDS_ROOT)
                    print(
                        f"[SCHED {sched_done+1}/{len(target_dates)}] {target_dt.isoformat()} @ {args.schedule_time} IST -> #{row['rank']} ({vid}) {row['title'][:58]}...",
                        flush=True,
                    )
                    try:
                        ref = schedule_post_youtube_cloud(
                            page,
                            row,
                            cards,
                            target_dt=target_dt,
                            time_label_12h=args.schedule_time,
                            dry_run=args.dry_run,
                        )
                        print(f"  -> SCHEDULED: {ref}", flush=True)
                        if not args.dry_run:
                            scheduled[vid] = {
                                "rank": row["rank"],
                                "title": row["title"],
                                "scheduled_date": target_dt.isoformat(),
                                "scheduled_time_ist": args.schedule_time,
                                "schedule_ref": ref,
                                "scheduled_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            }
                            booked_dates.add(target_dt.isoformat())
                            used_video_ids.add(vid)
                            save_state(state, sync_drive=not args.no_drive_sync)
                        sched_done += 1
                        ops_done += 1
                        time.sleep(5)
                    except Exception as exc:
                        print(f"  [SCHED ERR] {target_dt.isoformat()} ({vid}): {exc}", flush=True)
                        if "RATE_LIMITED" in str(exc):
                            print("[Rate Limit Guard] YouTube rolling 24h cap reached; state saved cleanly for next run.", flush=True)
                            break
        finally:
            page.close()
            if close_browser:
                browser.close()

    print(
        f"\n[DONE] Live published this run: {pub_done} | Scheduled this run: {sched_done} | "
        f"Cumulative Published: {len(published)} | Cumulative Scheduled: {len(scheduled)} | Remaining: {len(catalog) - len(used_video_ids)}",
        flush=True,
    )


if __name__ == "__main__":
    main()

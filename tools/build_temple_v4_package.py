#!/usr/bin/env python3
"""
Parameterized Step 1 (V4 Temple Package Builder) for GuruKulaDesam Episodes (`Ep02+`).
Takes `--ep-dir` and `--manifest`, builds:
  - Sequential 16:9 scenes (`assets/B01.jpg..BNN.jpg`) via `gflow-headless image t2i --model nano2`
    (zero video credit spend; skips any beat image already generated >50KB)
  - ElevenLabs `ShishyanTM` (`4Ti6ecav4G1JU5JkCUn5`) TTS on `"eleven_v4"` (`stability=0.50, similarity_boost=0.75`),
    time-stretched to 91% speed (`rubberband tempo=0.91`, +8% over legacy 84%), dashes/colons/brackets converted to pauses
    for `B01..B24` (incl. closing gratitude)
  - Sample-exact `44.1 kHz` / `30 fps` mix (`master_shishyanpro_v4_full.wav` + `.flac`):
      * Full `Intro.wav` (`11.500s`) before B01
      * Full `Interlude.wav` (`9.700s` each) at all 5 Act boundaries (`INT_01..INT_05`)
      * Seamlessly looped `Background.wav` ducked softly underneath narration and during interludes
      * Full `Outro.wav` devotional song (`108.400s` across `OUTRO_01..OUTRO_09`) after B24
  - 30fps RTA binary (`ep_spectrum_30fps.bin`, `'SPEC'` format) & `manifest_stickman_v4.json`
  - Enforces automated `assert_zero_promo_cta()` across all beats, callouts, and caption clauses
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import librosa
import numpy as np
import requests
import soundfile as sf
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, sosfiltfilt

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
ENV_PATH = Path(os.environ.get("GKD_ENV_PATH") or "/home/shishyan/GuruKulaDesam_Local/.env")
_BRAND_BADGE = REPO_ROOT / "data" / "brand" / "me_flow_circle_badge.png"
_LOCAL_BADGE = Path("/home/shishyan/GuruKulaDesam_Local/assets/me_flow_circle_badge.png")
_PILOT_BADGE = Path("/home/shishyan/GuruKulaDesam_Local/ep01_thirunallur_pilot/work_stickman_v3/me_flow_circle_badge.png")
V3_BADGE_PNG = _BRAND_BADGE if _BRAND_BADGE.exists() else (_LOCAL_BADGE if _LOCAL_BADGE.exists() else _PILOT_BADGE)

_DEFAULT_DRIVE_TDL = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life")
STYLES_BASE = Path(os.environ.get("GKD_STEMS_DIR") or (str(_DEFAULT_DRIVE_TDL) if _DEFAULT_DRIVE_TDL.exists() else "/tmp/gkd_studio_stems"))
_DEFAULT_TTS_CACHE = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tts_cache_eleven_v4_091x")
TTS_CACHE_DIR = Path(os.environ.get("GKD_TTS_CACHE_DIR") or (str(_DEFAULT_TTS_CACHE) if _DEFAULT_TTS_CACHE.parent.exists() else "/tmp/gkd_tts_cache_eleven_v4_091x"))
_DEFAULT_POOL_DIR = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/Sacred_16x9_Scene_Pool")
SACRED_POOL_DIR = Path(os.environ.get("GKD_SACRED_POOL_DIR") or (str(_DEFAULT_POOL_DIR) if _DEFAULT_POOL_DIR.exists() else "/tmp/gkd_sacred_16x9_pool"))
INTRO_WAV = STYLES_BASE / "Intro.wav"
INTERLUDE_WAV = STYLES_BASE / "Interlude.wav"
BACKGROUND_WAV = STYLES_BASE / "Background.wav"
OUTRO_WAV = STYLES_BASE / "Outro.wav"
_GEMINI_IMG_RATE_LIMITED = False

SHISHYANTM_VOICE_ID = "4Ti6ecav4G1JU5JkCUn5"  # ElevenLabs "ShishyanTM" (Tamil), replaces legacy ShishyanPro
SHISHYANPRO_VOICE_ID = SHISHYANTM_VOICE_ID  # backward-compatible alias
VOICE_NAME = "ShishyanTM"
FALLBACK_GKD_VOICE_ID = "Mu63hpI1uigjGMdYVTDr"  # Secondary ElevenLabs account "GuruKulaDesam" voice when primary quota runs out
FALLBACK_GKD_VOICE_NAME = "GuruKulaDesam"
ELEVEN_MODEL_ID = "eleven_v4"
VOICE_TEMPO = 0.91  # 91% speed (+8% over legacy 0.84x: 0.84 * 1.08 = 0.9072 ≈ 0.91) via rubberband time-stretch


def sanitize_spoken(text: str, for_tts: bool = False) -> str:
    """Remove punctuation the narrator would read aloud (dashes, colons, brackets) and turn them into pauses."""
    t = text.strip()
    t = re.sub(r"\s*[—–]\s*", ", ", t)            # em / en dash -> pause
    t = re.sub(r"\s+-\s+", ", ", t)                # spaced hyphen -> pause
    t = re.sub(r"(?<=\S)-(?=\S)", " ", t)          # inner hyphen (மணமகன்-மணமகள், 3,700-ஆவது) -> space
    t = re.sub(r"\s*[:;]\s*", ", ", t)             # colon / semicolon -> pause
    t = re.sub(r"\s*[(（]\s*", ", ", t)            # open bracket -> pause
    t = re.sub(r"\s*[)）]\s*", ", ", t)            # close bracket -> pause
    t = re.sub(r"[\[\]/•|]", " ", t)
    if for_tts:
        t = t.replace('"', "").replace("'", "").replace("‘", "").replace("’", "")
    t = re.sub(r",\s*(?=[,.!?…])", "", t)         # no comma before terminal punctuation
    t = re.sub(r",\s*,", ",", t)
    t = re.sub(r"\s+", " ", t).strip(" ,")
    return t

SR = 44100
FPS = 30
SAMPLES_PER_FRAME = SR // FPS  # 1470

YOGA_CYCLE = [
    "padmasana",
    "urdhva_hastasana",
    "vrikshasana",
    "virabhadrasana_2",
    "trikonasana",
    "natarajasana",
    "siddhasana_crown",
    "anjali_tadasana",
]

FORBIDDEN_PROMO_TOKENS = (
    "சப்ஸ்கிரைப்",
    "subscribe",
    "பகிரு",
    "share",
    "லைக்",
    "like",
    "பெல்",
    "bell",
    "அடுத்த காணொளி",
    "அடுத்த எபிசோட்",
    "சேனலை",
)

OUTRO_SEGMENTS_TEMPLATE = [
    {
        "beat_id": "OUTRO_01",
        "frames": 396,
        "camera_motion": "push_in_soft",
        "clauses": [("திருவடிகளே போற்றி • சிவாய நம!", 0.0, 13.200)],
    },
    {
        "beat_id": "OUTRO_02",
        "frames": 396,
        "camera_motion": "pull_back",
        "callout": "தேவாரப் பாடல் பெற்ற திருத்தலம்",
        "clauses": [("திருநாவுக்கரசர் அருளிய தேவாரம் — திருவிருத்தம்", 0.0, 13.200)],
    },
    {
        "beat_id": "OUTRO_03",
        "frames": 333,
        "camera_motion": "push_in_soft",
        "callout": "அப்பர் பெருமான் தேவாரம்",
        "clauses": [
            ("கடவுளைக் கடலுள் எழு நஞ்சுண்ட உடல் உளானை", 0.0, 5.800),
            ("அறத்துறை மேவிய சுடர் உளானை", 5.800, 11.100),
        ],
    },
    {
        "beat_id": "OUTRO_04",
        "frames": 300,
        "camera_motion": "pan_right",
        "callout": "திருவருள் போற்றி",
        "clauses": [("கடவுளைக் கடலுள் எழு நஞ்சுண்ட உடல் உளானை", 0.0, 10.000)],
    },
    {
        "beat_id": "OUTRO_05",
        "frames": 390,
        "camera_motion": "push_in_soft",
        "callout": "ஒப்பார் இலாத எம் அடல் உளானை",
        "clauses": [
            ("கடலுள் எழு நஞ்சுண்ட உடல் உளானை", 0.0, 6.500),
            ("ஒப்பார் இலாத எம் அடல் உளானை", 6.500, 13.000),
        ],
    },
    {
        "beat_id": "OUTRO_06",
        "frames": 510,
        "camera_motion": "pan_left",
        "callout": "கரும்பு ஒப்பானை • விரும்பு ஒப்பானை",
        "clauses": [
            ("கரும்பு ஒப்பானை கரும்பினில் கட்டியை விரும்பு ஒப்பானை", 0.0, 8.500),
            ("விண்ணோரும் அறிகிலா அரும்பு ஒப்பானை அறத்துறை மேவிய", 8.500, 17.000),
        ],
    },
    {
        "beat_id": "OUTRO_07",
        "frames": 330,
        "camera_motion": "tilt_up",
        "callout": "சுரும்பு ஒப்பானைக் கண்டீர் நாம் தொழுவதே",
        "clauses": [("அறத்துறை மேவிய சுரும்பு ஒப்பானைக் கண்டீர் நாம் தொழுவதே", 0.0, 11.000)],
    },
    {
        "beat_id": "OUTRO_08",
        "frames": 225,
        "camera_motion": "pan_right",
        "callout": "திருவருள் துணை",
        "clauses": [("கடவுளைக் கடலுள் எழு நஞ்சுண்ட உடல் உளானை", 0.0, 7.500)],
    },
    {
        "beat_id": "OUTRO_09",
        "frames": 372,
        "camera_motion": "pull_back",
        "callout": "கண்டீர் நாம் தொழுவதே • சிவாய நம!",
        "clauses": [("கண்டீர் கண்டீர் கண்டீர் நாம் தொழுவதே • சிவாய நம!", 0.0, 12.400)],
    },
]


def _read_env_dict() -> dict[str, str]:
    out: dict[str, str] = {}
    if ENV_PATH.exists():
        for raw in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def load_elevenlabs_api_key() -> str:
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"].strip()
    if os.environ.get("ELEVENLABS_FALLBACK_API_KEY"):
        return os.environ["ELEVENLABS_FALLBACK_API_KEY"].strip()
    env_d = _read_env_dict()
    if env_d.get("ELEVENLABS_API_KEY"):
        return env_d["ELEVENLABS_API_KEY"]
    raise RuntimeError(f"ELEVENLABS_API_KEY not found in environment or {ENV_PATH}")


def load_elevenlabs_profiles(primary_key: str | None = None) -> list[tuple[str, str, str]]:
    """Return ordered [(api_key, voice_id, voice_name), ...]: Backup -> Primary ShishyanTM -> Fallback GuruKulaDesam, prioritizing keys with >= 500 remaining chars."""
    env_d = _read_env_dict()
    pri = primary_key or os.environ.get("ELEVENLABS_API_KEY") or env_d.get("ELEVENLABS_API_KEY", "")
    raw_profiles: list[tuple[str, str, str]] = []
    seen_keys: set[str] = set()

    bk_key = os.environ.get("ELEVENLABS_BACKUP_API_KEY") or env_d.get("ELEVENLABS_BACKUP_API_KEY", "")
    bk_vid = os.environ.get("ELEVENLABS_BACKUP_VOICE_ID") or env_d.get("ELEVENLABS_BACKUP_VOICE_ID", SHISHYANTM_VOICE_ID)
    bk_vname = os.environ.get("ELEVENLABS_BACKUP_VOICE_NAME") or env_d.get("ELEVENLABS_BACKUP_VOICE_NAME", "ShishyanTM_Backup")
    if bk_key and bk_key not in seen_keys:
        raw_profiles.append((bk_key, bk_vid, bk_vname))
        seen_keys.add(bk_key)

    if pri and pri not in seen_keys:
        raw_profiles.append((pri, SHISHYANTM_VOICE_ID, VOICE_NAME))
        seen_keys.add(pri)

    fb_key = os.environ.get("ELEVENLABS_FALLBACK_API_KEY") or env_d.get("ELEVENLABS_FALLBACK_API_KEY", "")
    fb_vid = os.environ.get("ELEVENLABS_FALLBACK_VOICE_ID") or env_d.get("ELEVENLABS_FALLBACK_VOICE_ID", FALLBACK_GKD_VOICE_ID)
    fb_vname = os.environ.get("ELEVENLABS_FALLBACK_VOICE_NAME") or env_d.get("ELEVENLABS_FALLBACK_VOICE_NAME", FALLBACK_GKD_VOICE_NAME)
    if fb_key and fb_key not in seen_keys:
        raw_profiles.append((fb_key, fb_vid, fb_vname))
        seen_keys.add(fb_key)

    # Prioritize profiles with >= 500 remaining chars when /v1/user/subscription succeeds; keep keys without user_read
    ready: list[tuple[str, str, str]] = []
    unknown_or_low: list[tuple[str, str, str]] = []
    for prof in raw_profiles:
        k = prof[0]
        try:
            r = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k}, timeout=10)
            if r.status_code == 200:
                d = r.json()
                rem = int(d.get("character_limit", 0)) - int(d.get("character_count", 0))
                if rem >= 500:
                    ready.append(prof)
                else:
                    unknown_or_low.append(prof)
            else:
                unknown_or_low.append(prof)
        except Exception:
            unknown_or_low.append(prof)
    return ready + unknown_or_low


_ACTIVE_ELEVEN_PROFILE_IDX = 0


def synthesize_beat_v4(
    api_key: str,
    out_mp3: Path,
    text: str,
    bid: str,
    prev_txt: str | None = None,
    next_txt: str | None = None,
) -> None:
    global _ACTIVE_ELEVEN_PROFILE_IDX
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    if out_mp3.exists() and out_mp3.stat().st_size > 2048:
        return

    clean_tts_text = sanitize_spoken(text, for_tts=True)
    cache_key = hashlib.sha256(f"{ELEVEN_MODEL_ID}|{VOICE_TEMPO:.2f}|{clean_tts_text}".encode("utf-8")).hexdigest()
    cached_mp3 = TTS_CACHE_DIR / f"{cache_key}.mp3"
    if cached_mp3.exists() and cached_mp3.stat().st_size > 2048:
        shutil.copy2(cached_mp3, out_mp3)
        print(f"  [TTS Cache Hit] {bid} -> {cache_key[:12]} ({out_mp3.stat().st_size/1024:.1f} KB)", flush=True)
        return

    legacy_dir = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tts_cache_eleven_v4_084x")
    legacy_key = hashlib.sha256(f"{ELEVEN_MODEL_ID}|0.84|{clean_tts_text}".encode("utf-8")).hexdigest()
    legacy_mp3 = legacy_dir / f"{legacy_key}.mp3"
    if legacy_mp3.exists() and legacy_mp3.stat().st_size > 2048:
        stretch_ratio = VOICE_TEMPO / 0.84
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(legacy_mp3),
             "-af", f"rubberband=tempo={stretch_ratio:.7f}:formant=preserved",
             "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
            check=True,
        )
        TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_mp3, cached_mp3)
        print(f"  [TTS Legacy 0.84x->0.91x Cache Hit] {bid} -> {cache_key[:12]} ({out_mp3.stat().st_size/1024:.1f} KB)", flush=True)
        return

    profiles = load_elevenlabs_profiles(api_key)
    payload: dict = {
        "text": clean_tts_text,
        "model_id": ELEVEN_MODEL_ID,
        "voice_settings": {
            "stability": 0.50,
            "similarity_boost": 0.75,
        },
    }
    if prev_txt:
        payload["previous_text"] = sanitize_spoken(prev_txt, for_tts=True)
    if next_txt:
        payload["next_text"] = sanitize_spoken(next_txt, for_tts=True)

    last_err = ""
    for p_idx in range(_ACTIVE_ELEVEN_PROFILE_IDX, len(profiles)):
        cur_key, cur_vid, cur_vname = profiles[p_idx]
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{cur_vid}?output_format=mp3_44100_192"
        headers = {
            "xi-api-key": cur_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        rotate_next = False
        for attempt in range(1, 5):
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=90)
                if resp.status_code == 200 and len(resp.content) > 2048:
                    _ACTIVE_ELEVEN_PROFILE_IDX = p_idx
                    raw_mp3 = out_mp3.with_suffix(".raw.mp3")
                    raw_mp3.write_bytes(resp.content)
                    subprocess.run(
                        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_mp3),
                         "-af", f"rubberband=tempo={VOICE_TEMPO}:formant=preserved",
                         "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
                        check=True,
                    )
                    raw_mp3.unlink(missing_ok=True)
                    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(out_mp3, cached_mp3)
                    print(
                        f"  [TTS] {bid} -> {out_mp3.stat().st_size/1024:.1f} KB ({cur_vname} / {ELEVEN_MODEL_ID} @ {int(VOICE_TEMPO*100)}%)",
                        flush=True,
                    )
                    return
                last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
                low_body = resp.text.lower()
                if any(q in low_body for q in ("quota", "credit", "limit", "insufficient")) or resp.status_code in (401, 402, 429):
                    if p_idx + 1 < len(profiles):
                        print(f"  [TTS Quota/Limit] {cur_vname} exhausted ({last_err[:120]}); rotating to fallback {profiles[p_idx+1][2]}...", flush=True)
                        rotate_next = True
                        break
                if resp.status_code in (401, 403):
                    raise RuntimeError(f"ElevenLabs auth/permission error on {bid}: {last_err}")
                if resp.status_code == 422:
                    raise RuntimeError(f"ElevenLabs request error on {bid}: {last_err}")
            except requests.RequestException as exc:
                last_err = str(exc)
            time.sleep(min(20, 2 * attempt))
        if rotate_next:
            continue

    raise RuntimeError(
        f"STRICT RULE: All Tamil episodes MUST use ElevenLabs voices (ShishyanTM / GuruKulaDesam) — no free TTS fallback allowed. "
        f"Failed ElevenLabs synthesis across {len(profiles)} account(s) for {bid}: {last_err}"
    )


WIKIMEDIA_UA = {
    "User-Agent": "GuruKulaDesamHeritageArchive/1.0 (https://youtube.com/@guru-kula-desam; nagaraj957@gmail.com)"
}
NON_PHOTO_FILENAME_TOKENS = (
    "_map",
    "map_",
    "locator",
    "location_map",
    "icon",
    "logo",
    "symbol",
    "flag",
    "coat_of_arms",
    "diagram",
    "floor_plan",
    "svg",
    "signature",
    "stamp",
    "ambox",
    "edit-clear",
    "question_book",
    "padlock",
    "folder",
    "portal",
    "wikibooks",
    "wikiquote",
    "wikisource",
    "wiktionary",
    "commons-logo",
    "oojs_ui",
    "painting",
    "drawing",
    "sketch",
    "illustration",
    "watercolor",
    "lithograph",
    "engraving",
    "manuscript",
    "bhairava_brahma",
    "bhairava brahma",
)


def _strip_html(val: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", val or "")).strip()


def _is_valid_photo_title(title: str) -> bool:
    low = title.lower()
    if not any(low.endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp")):
        return False
    return not any(tok in low for tok in NON_PHOTO_FILENAME_TOKENS)


def frame_real_photo_to_16x9(raw_bytes: bytes, dest_jpg: Path) -> None:
    """Frame any landscape or portrait temple photograph cleanly into 1920x1080 JPEG (< 1.9 MB)."""
    im = Image.open(io.BytesIO(raw_bytes))
    im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    if w <= 0 or h <= 0:
        raise RuntimeError("Invalid real photo dimensions")

    if (w / float(h)) >= 1.32:
        framed = ImageOps.fit(im, (1920, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))
    else:
        bg = ImageOps.fit(im, (1920, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        bg = ImageEnhance.Brightness(bg).enhance(0.42).filter(ImageFilter.GaussianBlur(radius=28))
        fg_w = max(1, min(1920, int(round(w * (1080.0 / float(h))))))
        fg = im.resize((fg_w, 1080), Image.Resampling.LANCZOS)
        framed = bg
        framed.paste(fg, ((1920 - fg_w) // 2, 0))

    dest_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in (91, 84, 76):
        framed.save(dest_jpg, "JPEG", quality=q, optimize=True)
        if dest_jpg.stat().st_size <= 1_900_000:
            break


def _parse_imageinfo_pages(pages: dict, preferred_order: list[str] | None = None, source_tag: str = "wikimedia") -> list[dict]:
    by_title: dict[str, dict] = {}
    for _, pg in pages.items():
        title = pg.get("title", "")
        if not title or not _is_valid_photo_title(title):
            continue
        infos = pg.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = (info.get("mime") or "").lower()
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            continue
        w = int(info.get("width") or 0)
        h = int(info.get("height") or 0)
        if w < 800 or h < 500:
            continue
        dl_url = info.get("thumburl") or info.get("url") or ""
        canon_url = info.get("url") or dl_url
        if not dl_url:
            continue
        extm = info.get("extmetadata") or {}
        artist = _strip_html((extm.get("Artist") or {}).get("value", "")) or "Wikimedia Commons Contributor"
        lic = _strip_html((extm.get("LicenseShortName") or {}).get("value", "")) or "CC / Public Domain"
        by_title[title] = {
            "title": title,
            "url": dl_url,
            "canonical_url": canon_url,
            "width": w,
            "height": h,
            "artist": artist,
            "license": lic,
            "description_url": info.get("descriptionurl") or "",
            "source": source_tag,
        }

    ordered: list[dict] = []
    seen_titles: set[str] = set()
    for t in (preferred_order or []):
        if t in by_title and t not in seen_titles:
            ordered.append(by_title[t])
            seen_titles.add(t)
    for t, item in by_title.items():
        if t not in seen_titles:
            ordered.append(item)
            seen_titles.add(t)
    return ordered


def _fetch_wikimedia_file_info(file_title: str) -> dict | None:
    norm = file_title if file_title.startswith("File:") else f"File:{file_title}"
    for api_url in ("https://commons.wikimedia.org/w/api.php", "https://en.wikipedia.org/w/api.php"):
        try:
            r = requests.get(
                api_url,
                headers=WIKIMEDIA_UA,
                params={
                    "action": "query",
                    "titles": norm,
                    "prop": "imageinfo",
                    "iiprop": "url|size|mime|extmetadata",
                    "iiurlwidth": 2560,
                    "format": "json",
                },
                timeout=20,
            )
            if r.status_code != 200:
                continue
            pages = (r.json().get("query") or {}).get("pages") or {}
            parsed = _parse_imageinfo_pages(pages, source_tag="wikimedia_file")
            if parsed:
                return parsed[0]
        except Exception:
            continue
    return None


def harvest_wikimedia_temple_photos(manifest: dict, max_photos: int = 8) -> list[dict]:
    """Harvest verified high-res real temple photographs from Wikipedia article & Wikimedia Commons."""
    results: list[dict] = []
    seen_canon: set[str] = set()

    def add_items(items: list[dict]) -> None:
        for it in items:
            key = it.get("canonical_url") or it.get("url")
            if key and key not in seen_canon:
                seen_canon.add(key)
                results.append(it)
                if len(results) >= max_photos:
                    return

    # 1. Wikipedia article pageimages (lead photo first!) + article embedded images
    canon_src = (manifest.get("canonical_source_url") or "").strip()
    m_wiki = re.search(r"en\.wikipedia\.org/wiki/([^?#]+)", canon_src)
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
                    "piprop": "name|original|thumbnail",
                    "pithumbsize": 2560,
                    "imlimit": 50,
                    "format": "json",
                },
                timeout=25,
            )
            if r_pg.status_code == 200:
                pgs = ((r_pg.json().get("query") or {}).get("pages") or {}).values()
                ordered_titles: list[str] = []
                for pg in pgs:
                    lead_name = pg.get("pageimage")
                    if lead_name:
                        lead_file = f"File:{lead_name}"
                        if _is_valid_photo_title(lead_file):
                            ordered_titles.append(lead_file)
                    for img in pg.get("images") or []:
                        ft = img.get("title", "")
                        if ft and ft not in ordered_titles and _is_valid_photo_title(ft):
                            ordered_titles.append(ft)

                if ordered_titles:
                    for off in range(0, min(len(ordered_titles), 30), 15):
                        batch = ordered_titles[off : off + 15]
                        r_ii = requests.get(
                            "https://en.wikipedia.org/w/api.php",
                            headers=WIKIMEDIA_UA,
                            params={
                                "action": "query",
                                "titles": "|".join(batch),
                                "prop": "imageinfo",
                                "iiprop": "url|size|mime|extmetadata",
                                "iiurlwidth": 2560,
                                "format": "json",
                            },
                            timeout=25,
                        )
                        if r_ii.status_code == 200:
                            pages = (r_ii.json().get("query") or {}).get("pages") or {}
                            add_items(_parse_imageinfo_pages(pages, preferred_order=batch, source_tag="wikipedia"))
                        if len(results) >= max_photos:
                            break
        except Exception as exc:
            print(f"  [Real Photo Warning] Wikipedia API lookup warning: {exc}", flush=True)

    # 2. Wikimedia Commons search fallback/supplement
    if len(results) < max_photos:
        queries = manifest.get("wikimedia_search_queries") or []
        if not queries and manifest.get("temple_name_en"):
            queries = [manifest["temple_name_en"]]
        for q_str in queries:
            if len(results) >= max_photos:
                break
            q_clean = q_str.strip()
            if not q_clean:
                continue
            try:
                r_cs = requests.get(
                    "https://commons.wikimedia.org/w/api.php",
                    headers=WIKIMEDIA_UA,
                    params={
                        "action": "query",
                        "generator": "search",
                        "gsrnamespace": 6,
                        "gsrsearch": q_clean,
                        "gsrlimit": 20,
                        "prop": "imageinfo",
                        "iiprop": "url|size|mime|extmetadata",
                        "iiurlwidth": 2560,
                        "format": "json",
                    },
                    timeout=25,
                )
                if r_cs.status_code == 200:
                    pages = (r_cs.json().get("query") or {}).get("pages") or {}
                    add_items(_parse_imageinfo_pages(pages, source_tag="wikimedia_commons"))
            except Exception as exc:
                print(f"  [Real Photo Warning] Commons search warning ({q_clean!r}): {exc}", flush=True)

    return results[:max_photos]


def download_and_frame_real_photo(photo: dict, dest_jpg: Path) -> bool:
    for url in (photo.get("url"), photo.get("canonical_url")):
        if not url:
            continue
        try:
            resp = requests.get(url, headers=WIKIMEDIA_UA, timeout=30)
            if resp.status_code == 200 and len(resp.content) > 25_000:
                frame_real_photo_to_16x9(resp.content, dest_jpg)
                if dest_jpg.exists() and dest_jpg.stat().st_size > 30_000:
                    return True
        except Exception as exc:
            print(f"  [Real Photo Warning] Download failed for {url}: {exc}", flush=True)
    return False


def ensure_studio_stems_and_pool() -> None:
    """Hydrate 4 studio stems & sacred 16:9 pool from Google Drive when running on cloud CI."""
    STYLES_BASE.mkdir(parents=True, exist_ok=True)
    if shutil.which("rclone"):
        for stem_name in ("Intro.wav", "Interlude.wav", "Background.wav", "Outro.wav"):
            p = STYLES_BASE / stem_name
            if not p.exists() or p.stat().st_size < 100_000:
                print(f"  [Drive Hydrate] Pulling {stem_name}...", flush=True)
                subprocess.run(
                    ["rclone", "copyto", f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/{stem_name}", str(p)],
                    check=True,
                )
        if not list(SACRED_POOL_DIR.glob("sacred_scene_*.jpg")):
            SACRED_POOL_DIR.mkdir(parents=True, exist_ok=True)
            print(f"  [Drive Hydrate] Pulling Sacred_16x9_Scene_Pool -> {SACRED_POOL_DIR}...", flush=True)
            subprocess.run(
                ["rclone", "copy", "gdrive:GuruKulaDesam/Assets/Sacred_16x9_Scene_Pool", str(SACRED_POOL_DIR), "--transfers", "16", "--checkers", "16"],
                check=False,
            )


def _try_gemini_cloud_scene(prompt: str, dest_jpg: Path) -> bool:
    global _GEMINI_IMG_RATE_LIMITED
    if _GEMINI_IMG_RATE_LIMITED:
        return False
    api_key = os.environ.get("GEMINI_API_KEY") or _read_env_dict().get("GEMINI_API_KEY", "")
    if not api_key:
        return False
    payload = json.dumps({
        "model": "gemini-nano-banana-2.1",
        "input": prompt.strip() + " Single unified wide-angle frame only, NOT a collage.",
        "store": False,
        "response_format": {"type": "image", "aspect_ratio": "16:9", "image_size": "2K"},
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        data=payload,
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json", "Api-Revision": "2026-05-20"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for step in data.get("steps", []):
            if step.get("type") == "model_output":
                for c in step.get("content", []):
                    if c.get("type") == "image" and c.get("data"):
                        raw = base64.b64decode(c["data"])
                        with tempfile.NamedTemporaryFile(prefix="gem_img_", suffix=".bin", delete=False) as tf:
                            tf.write(raw)
                            tp = Path(tf.name)
                        try:
                            frame_real_photo_to_16x9(tp.read_bytes(), dest_jpg)
                        finally:
                            tp.unlink(missing_ok=True)
                        if dest_jpg.exists() and dest_jpg.stat().st_size > 50_000:
                            print(f"  [Asset Gemini Cloud] {dest_jpg.name} ({dest_jpg.stat().st_size/1024:.1f} KB)", flush=True)
                            return True
    except urllib.error.HTTPError as he:
        if he.code in (429, 403):
            _GEMINI_IMG_RATE_LIMITED = True
            print(f"  [Asset Cloud] Gemini image HTTP {he.code}; using Sacred_16x9_Scene_Pool for remaining scenes.", flush=True)
        else:
            print(f"  [Asset Cloud] Gemini image HTTP {he.code}", flush=True)
    except Exception as exc:
        print(f"  [Asset Cloud] Gemini image warn: {exc}", flush=True)
    return False


def generate_scene_image(
    prompt: str,
    dest_jpg: Path,
    preferred_model: str = "nano2",
    used_pool_files: set[str] | None = None,
    seed_key: str = "",
) -> None:
    if dest_jpg.exists() and dest_jpg.stat().st_size > 50_000:
        return
    dest_jpg.parent.mkdir(parents=True, exist_ok=True)

    # Cloud-safe fallback when gflow-headless Chrome profile isn't available (e.g., GitHub Actions)
    if not shutil.which("gflow-headless"):
        if _try_gemini_cloud_scene(prompt, dest_jpg):
            return
        pool_files = sorted(SACRED_POOL_DIR.glob("sacred_scene_*.jpg"))
        if not pool_files:
            ensure_studio_stems_and_pool()
            pool_files = sorted(SACRED_POOL_DIR.glob("sacred_scene_*.jpg"))
        if pool_files:
            digest = int(hashlib.sha256(f"{seed_key}|{dest_jpg.name}|{prompt}".encode("utf-8")).hexdigest(), 16)
            for off in range(len(pool_files)):
                cand = pool_files[(digest + off * 7) % len(pool_files)]
                if used_pool_files is not None and cand.name in used_pool_files:
                    continue
                shutil.copy2(cand, dest_jpg)
                if used_pool_files is not None:
                    used_pool_files.add(cand.name)
                print(f"  [Asset Sacred Pool] {dest_jpg.name} <- {cand.name} ({dest_jpg.stat().st_size/1024:.1f} KB)", flush=True)
                return
        raise RuntimeError(f"Neither gflow-headless nor Sacred_16x9_Scene_Pool available for {dest_jpg.name}")

    env = os.environ.copy()
    env["GFLOW_CLI_UPDATE_CHECK"] = "0"
    env["GFLOW_CLI_LEASE_WAIT_SECONDS"] = "180"

    models_try = [preferred_model, "nano2"] if preferred_model != "nano2" else ["nano2", "nano-pro"]
    last_err = ""
    for m_idx, model in enumerate(models_try):
        for attempt in range(3):
            res = subprocess.run(
                [
                    "gflow-headless",
                    "image",
                    "t2i",
                    prompt,
                    "--aspect",
                    "16:9",
                    "--model",
                    model,
                    "--out-file",
                    str(dest_jpg),
                ],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=240,
            )
            alt_png = dest_jpg.with_suffix(".png")
            if res.returncode == 0 and not dest_jpg.exists() and alt_png.exists() and alt_png.stat().st_size > 50_000:
                Image.open(alt_png).convert("RGB").save(dest_jpg, "JPEG", quality=90, optimize=True)
                alt_png.unlink(missing_ok=True)
            if res.returncode == 0 and dest_jpg.exists() and dest_jpg.stat().st_size > 50_000:
                im = Image.open(dest_jpg)
                if im.format != "JPEG" or dest_jpg.stat().st_size > 1_900_000:
                    im.convert("RGB").save(dest_jpg, "JPEG", quality=90, optimize=True)
                print(f"  [Asset] {dest_jpg.name} ({dest_jpg.stat().st_size / 1024:.1f} KB, model={model})", flush=True)
                return
            last_err = (res.stdout or "")[-300:]
            print(f"  [Asset Retry {attempt+1}/3 model={model}] {dest_jpg.name}: {last_err}", flush=True)
            time.sleep(3)
    raise RuntimeError(f"Failed to generate scene asset {dest_jpg.name}: {last_err}")


def assert_zero_promo_cta(beats: list[dict]) -> None:
    for b in beats:
        bid = b["beat_id"]
        fields = [b.get("spoken_tamil", ""), b.get("on_screen_callout_ta", "")]
        for cl in b.get("caption_clauses", []):
            fields.append(cl.get("text", ""))
        combined = " ".join(fields).lower()
        for kw in FORBIDDEN_PROMO_TOKENS:
            pat = r"(?:^|[\s.,!?;:\"'•—])" + re.escape(kw.lower())
            if re.search(pat, combined):
                raise AssertionError(f"Zero-CTA violation in {bid}: found forbidden token {kw!r}")
    print(f"[Zero-CTA Check] Verified 0 subscribe/share/next-episode promo tokens across all {len(beats)} segments!", flush=True)


def split_tamil_clauses(text: str, total_dur: float, pre_pad: float, post_pad: float) -> list[dict]:
    clean = re.sub(r"\s+", " ", text.strip())
    raw_parts = re.split(r"(?<=[!?.…—])\s+", clean)
    parts: list[str] = []
    for p in raw_parts:
        p = p.strip()
        if not p:
            continue
        if len(p) > 70:
            sub = re.split(r"(?<=[,;—])\s+", p)
            buf = ""
            for s in sub:
                if buf and len(buf) + 1 + len(s) > 66:
                    parts.append(buf.strip())
                    buf = s
                else:
                    buf = f"{buf} {s}".strip() if buf else s
            if buf:
                parts.append(buf.strip())
        else:
            parts.append(p)

    merged: list[str] = []
    for p in parts:
        if merged and len(merged[-1]) + 1 + len(p) <= 70:
            merged[-1] = f"{merged[-1]} {p}"
        else:
            merged.append(p)

    final_clauses: list[str] = []
    for m in merged:
        if len(m) <= 76:
            final_clauses.append(m)
        else:
            words = m.split()
            half = max(1, len(words) // 2)
            final_clauses.append(" ".join(words[:half]))
            final_clauses.append(" ".join(words[half:]))

    if not final_clauses:
        final_clauses = [clean]

    speak_start = min(pre_pad, total_dur * 0.4)
    speak_end = max(speak_start + 0.5, total_dur - post_pad)
    speak_span = speak_end - speak_start
    weights = [max(4, len(c)) for c in final_clauses]
    w_sum = sum(weights)

    clauses_out = []
    cursor = speak_start
    for i, (c, w) in enumerate(zip(final_clauses, weights)):
        c_dur = speak_span * (w / w_sum)
        c_start = 0.0 if i == 0 else cursor
        c_end = total_dur if i == len(final_clauses) - 1 else (cursor + c_dur)
        clauses_out.append({"text": c, "rel_start_sec": round(c_start, 3), "rel_end_sec": round(c_end, 3)})
        cursor += c_dur
    return clauses_out


def compute_30fps_speech_envelope(mono_audio: np.ndarray, sr: int, total_frames: int) -> list[float]:
    sos = butter(4, [150.0, 3800.0], btype="bandpass", fs=sr, output="sos")
    filtered = sosfiltfilt(sos, mono_audio.astype(np.float64))

    sos_syl = butter(3, [900.0, 3800.0], btype="bandpass", fs=sr, output="sos")
    syl_filt = sosfiltfilt(sos_syl, mono_audio.astype(np.float64))

    spf = sr / float(FPS)
    raw_rms = np.zeros(total_frames, dtype=np.float64)
    syl_rms = np.zeros(total_frames, dtype=np.float64)
    for f in range(total_frames):
        s0 = int(round(f * spf))
        s1 = int(round((f + 1) * spf))
        seg = filtered[s0:s1]
        s_seg = syl_filt[s0:s1]
        if len(seg) > 0:
            raw_rms[f] = np.sqrt(np.mean(seg * seg))
            syl_rms[f] = np.sqrt(np.mean(s_seg * s_seg))

    nonzero = raw_rms[raw_rms > 1e-4]
    p95 = max(float(np.percentile(nonzero, 95)) if len(nonzero) > 10 else 0.1, 1e-4)
    syl_nz = syl_rms[syl_rms > 1e-4]
    syl_p95 = max(float(np.percentile(syl_nz, 95)) if len(syl_nz) > 10 else 0.05, 1e-4)

    norm = np.clip(raw_rms / p95, 0.0, 1.35)
    syl_norm = np.clip(syl_rms / syl_p95, 0.0, 1.35)

    combined = 0.72 * norm + 0.28 * syl_norm
    noise_gate = 0.085
    gated = np.where(norm < noise_gate, 0.0, np.clip((combined - noise_gate) / (1.05 - noise_gate), 0.0, 1.0))

    smoothed = np.zeros_like(gated)
    prev = 0.0
    for f in range(total_frames):
        val = float(gated[f])
        if val >= prev:
            prev = 0.75 * val + 0.25 * prev
        else:
            prev = 0.52 * val + 0.48 * prev
        if prev < 0.04:
            prev = 0.0
        smoothed[f] = prev

    return [round(float(x), 3) for x in smoothed]


def build_yoga_choreography(beats: list[dict]) -> None:
    cycle_idx = 0
    prev_end_pose = "padmasana"

    for b in beats:
        bid = b["beat_id"]
        dur = float(b["duration_sec"])

        if bid == "INTRO_00":
            p1, p2 = "padmasana", "siddhasana_crown"
            segs = [
                {"rel_start_sec": 0.0, "rel_end_sec": round(dur * 0.55, 3), "pose": p1, "prev_pose": p1},
                {"rel_start_sec": round(dur * 0.55, 3), "rel_end_sec": round(dur, 4), "pose": p2, "prev_pose": p1},
            ]
        elif bid == "B01":
            p1, p2 = "padmasana", "urdhva_hastasana"
            segs = [
                {"rel_start_sec": 0.0, "rel_end_sec": round(dur * 0.52, 3), "pose": p1, "prev_pose": prev_end_pose},
                {"rel_start_sec": round(dur * 0.52, 3), "rel_end_sec": round(dur, 4), "pose": p2, "prev_pose": p1},
            ]
        elif bid in ("B10", "B18", "B24", "OUTRO_09"):
            p1 = "padmasana" if bid == "OUTRO_09" else YOGA_CYCLE[cycle_idx % len(YOGA_CYCLE)]
            if p1 == "anjali_tadasana":
                cycle_idx += 1
                p1 = YOGA_CYCLE[cycle_idx % len(YOGA_CYCLE)]
            p2 = "anjali_tadasana"
            cycle_idx += 1
            segs = [
                {"rel_start_sec": 0.0, "rel_end_sec": round(dur * 0.45, 3), "pose": p1, "prev_pose": prev_end_pose},
                {"rel_start_sec": round(dur * 0.45, 3), "rel_end_sec": round(dur, 4), "pose": p2, "prev_pose": p1},
            ]
        elif dur >= 10.5 or bid.startswith("INT_"):
            p1 = YOGA_CYCLE[cycle_idx % len(YOGA_CYCLE)]
            cycle_idx += 1
            p2 = YOGA_CYCLE[cycle_idx % len(YOGA_CYCLE)]
            cycle_idx += 1
            split_t = round(dur * 0.50, 3)
            segs = [
                {"rel_start_sec": 0.0, "rel_end_sec": split_t, "pose": p1, "prev_pose": prev_end_pose},
                {"rel_start_sec": split_t, "rel_end_sec": round(dur, 4), "pose": p2, "prev_pose": p1},
            ]
        else:
            p1 = YOGA_CYCLE[cycle_idx % len(YOGA_CYCLE)]
            cycle_idx += 1
            segs = [{"rel_start_sec": 0.0, "rel_end_sec": round(dur, 4), "pose": p1, "prev_pose": prev_end_pose}]

        b["yoga_schedule"] = segs
        prev_end_pose = segs[-1]["pose"]


def read_stem_stereo_44k(path: Path, out_dir: Path) -> np.ndarray:
    tmp_wav = out_dir / f"_tmp_{path.stem}.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav)],
        check=True,
    )
    data, sr_check = sf.read(str(tmp_wav), dtype="float32")
    assert sr_check == SR
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    tmp_wav.unlink(missing_ok=True)
    return data


def read_spoken_beat_crisp_44k(path: Path, out_dir: Path, target_active_dbfs: float = -15.5) -> np.ndarray:
    """Decode spoken beat with broadcast clarity EQ + gentle compression + exact sample-length parity."""
    raw_pcm = read_stem_stereo_44k(path, out_dir)
    n_exact = len(raw_pcm)
    tmp_wav = out_dir / f"_tmp_crisp_{path.stem}.wav"
    vocal_af = (
        "highpass=f=85,"
        "equalizer=f=240:t=q:w=1.2:g=-2.2,"
        "equalizer=f=2800:t=q:w=1.1:g=2.5,"
        "equalizer=f=4200:t=q:w=1.0:g=3.8,"
        "treble=g=2.8:f=7200,"
        "acompressor=threshold=-21dB:ratio=3.0:attack=6:release=110:makeup=4.5dB,"
        "alimiter=limit=0.95"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(path),
            "-af", vocal_af,
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_wav),
        ],
        check=True,
    )
    data, sr_check = sf.read(str(tmp_wav), dtype="float32")
    assert sr_check == SR
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    tmp_wav.unlink(missing_ok=True)

    # Guarantee 100% sample-exact parity with raw_pcm so beat frame counts never drift
    if len(data) > n_exact:
        data = data[:n_exact]
    elif len(data) < n_exact:
        data = np.pad(data, ((0, n_exact - len(data)), (0, 0)), mode="constant")

    # Normalize active speech RMS to target_active_dbfs (-15.5 dBFS) with smooth soft-knee ceiling
    mono = data.mean(axis=1)
    active = mono[np.abs(mono) > 0.008]
    if len(active) > int(0.05 * SR):
        cur_rms = float(np.sqrt(np.mean(active * active) + 1e-12))
        target_rms = 10.0 ** (target_active_dbfs / 20.0)
        gain = np.clip(target_rms / cur_rms, 0.5, 6.0)
        data = data * float(gain)
        # Soft-saturation limiter at +/- 0.92 (-0.72 dBFS) so crisp consonant peaks never clip harshly
        peak = float(np.max(np.abs(data)))
        if peak > 0.92:
            data = 0.92 * np.tanh(data / 0.92)
    return data.astype(np.float32)


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def load_mono_22k(path: Path, target_sr: int = 22050) -> np.ndarray:
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    mono = data.mean(axis=1)
    if sr != target_sr:
        mono = librosa.resample(mono, orig_sr=sr, target_sr=target_sr, res_type="soxr_hq")
    return mono


def normalize_percentile(arr: np.ndarray, low_p: float = 8.0, high_p: float = 99.2, gamma: float = 0.72) -> np.ndarray:
    lo = np.percentile(arr, low_p)
    hi = max(lo + 1e-6, np.percentile(arr, high_p))
    return np.power(np.clip((arr - lo) / (hi - lo), 0.0, 1.0), gamma)


def temporal_attack_release(mat: np.ndarray, attack: float = 0.72, release: float = 0.28) -> np.ndarray:
    out = np.zeros_like(mat, dtype=np.float32)
    cur = np.zeros(mat.shape[1], dtype=np.float32)
    for t in range(mat.shape[0]):
        target = mat[t]
        cur = np.where(target > cur, cur + attack * (target - cur), cur + release * (target - cur))
        out[t] = cur
    return out


def extract_spectrum_binary(voc_wav: Path, inst_wav: Path, out_bin: Path, n_frames_target: int) -> None:
    t0 = time.time()
    sr = 22050
    n_bins = 64
    wave_pts = 96
    voc_wave_pts = 16

    voc = load_mono_22k(voc_wav, sr)
    inst = load_mono_22k(inst_wav, sr)
    target_samples = int(round((n_frames_target / float(FPS)) * sr))

    def fit_len(arr: np.ndarray, length: int) -> np.ndarray:
        return arr[:length] if len(arr) >= length else np.pad(arr, (0, length - len(arr)), mode="constant")

    voc = fit_len(voc, target_samples)
    inst = fit_len(inst, target_samples)
    mix = voc + inst

    n_frames = n_frames_target
    hop = 256
    n_fft = 2048
    frame_times = np.arange(n_frames, dtype=np.float32) / float(FPS)

    mel_freqs = librosa.mel_frequencies(n_mels=n_bins, fmin=35.0, fmax=11000.0)
    pink_tilt_db = 2.8 * np.log2(np.maximum(mel_freqs, 35.0) / 400.0)
    edge_taper_db = (
        -10.0 * np.exp(-((mel_freqs - 35.0) / 28.0) ** 2)
        - 12.0 * np.clip((mel_freqs - 7500.0) / 3500.0, 0.0, 1.0) ** 1.4
    )
    rta_curve_db = (pink_tilt_db + edge_taper_db)[:, None].astype(np.float32)

    mel_inst = librosa.feature.melspectrogram(y=inst, sr=sr, n_fft=n_fft, hop_length=hop, n_mels=n_bins, fmin=35.0, fmax=11000.0, power=2.0)
    mel_inst_db = librosa.power_to_db(mel_inst + 1e-10, ref=np.max) + rta_curve_db
    inst_peak_db = float(np.percentile(mel_inst_db, 99.6))
    mel_inst_norm = np.clip((mel_inst_db - (inst_peak_db - 48.0)) / 48.0, 0.0, 1.0) ** 1.35

    stft_times = librosa.frames_to_time(np.arange(mel_inst_db.shape[1]), sr=sr, hop_length=hop, n_fft=n_fft)
    inst_interp = np.zeros((n_frames, n_bins), dtype=np.float32)
    for b in range(n_bins):
        inst_interp[:, b] = np.interp(frame_times, stft_times, mel_inst_norm[b])
    inst_interp = temporal_attack_release(gaussian_filter1d(inst_interp, sigma=0.9, axis=1), attack=0.76, release=0.24)

    voc_freqs = librosa.mel_frequencies(n_mels=n_bins, fmin=95.0, fmax=9000.0)
    voc_tilt_db = (
        2.2 * np.log2(np.maximum(voc_freqs, 95.0) / 500.0)
        - 10.0 * np.clip((voc_freqs - 6000.0) / 3000.0, 0.0, 1.0) ** 1.3
    )[:, None].astype(np.float32)
    mel_voc = librosa.feature.melspectrogram(y=voc, sr=sr, n_fft=n_fft, hop_length=hop, n_mels=n_bins, fmin=95.0, fmax=9000.0, power=2.0)
    mel_voc_db = librosa.power_to_db(mel_voc + 1e-10, ref=np.max) + voc_tilt_db
    voc_peak_db = float(np.percentile(mel_voc_db, 99.6))
    mel_voc_norm = np.clip((mel_voc_db - (voc_peak_db - 44.0)) / 44.0, 0.0, 1.0) ** 1.35

    stft_voc_times = librosa.frames_to_time(np.arange(mel_voc_db.shape[1]), sr=sr, hop_length=hop, n_fft=n_fft)
    voc_interp = np.zeros((n_frames, n_bins), dtype=np.float32)
    for b in range(n_bins):
        voc_interp[:, b] = np.interp(frame_times, stft_voc_times, mel_voc_norm[b])
    voc_interp = temporal_attack_release(gaussian_filter1d(voc_interp, sigma=0.95, axis=1), attack=0.80, release=0.26)

    onset_raw = librosa.onset.onset_strength(y=inst + 0.35 * voc, sr=sr, hop_length=hop, aggregate=np.median)
    onset_frames = np.interp(frame_times, stft_times[: len(onset_raw)], onset_raw)
    onset_norm = normalize_percentile(onset_frames, low_p=18.0, high_p=99.0, gamma=0.70)
    beat_env = temporal_attack_release(onset_norm[:, None], attack=0.90, release=0.22)[:, 0]

    bass_env = np.clip(inst_interp[:, :12].mean(axis=1) * 1.25, 0.0, 1.0)
    vocal_env = np.clip(voc_interp[:, 6:42].mean(axis=1) * 1.35, 0.0, 1.0)
    high_env = np.clip(inst_interp[:, 44:].mean(axis=1) * 1.30, 0.0, 1.0)

    samples_per_frame = int(round(sr / FPS))
    win_len = samples_per_frame * 2
    mix_peak = max(1e-5, float(np.percentile(np.abs(mix), 99.6)))
    voc_peak = max(1e-5, float(np.percentile(np.abs(voc), 99.6)))

    mix_waves = np.zeros((n_frames, wave_pts), dtype=np.int8)
    voc_waves = np.zeros((n_frames, voc_wave_pts), dtype=np.int8)
    edge_env = 0.35 + 0.65 * (np.maximum(0.0, np.sin(np.linspace(0, np.pi, wave_pts, dtype=np.float32))) ** 0.45)

    for f in range(n_frames):
        center = int(frame_times[f] * sr)
        s0 = max(0, center - win_len // 2)
        s1 = min(target_samples, s0 + win_len)
        seg_m, seg_v = mix[s0:s1], voc[s0:s1]
        if len(seg_m) < 32:
            continue
        zc_offset = 0
        for k in range(1, min(len(seg_m) // 3, 260)):
            if seg_m[k - 1] <= 0.0 < seg_m[k]:
                zc_offset = k
                break
        sub_m = seg_m[zc_offset : zc_offset + samples_per_frame]
        sub_v = seg_v[zc_offset : zc_offset + samples_per_frame]
        if len(sub_m) < 16:
            sub_m, sub_v = seg_m, seg_v

        idx_m = np.linspace(0, len(sub_m) - 1, wave_pts)
        w_m = np.clip((np.interp(idx_m, np.arange(len(sub_m)), sub_m) / mix_peak) * edge_env, -1.0, 1.0)
        mix_waves[f] = np.round(w_m * 127.0).astype(np.int8)

        idx_v = np.linspace(0, len(sub_v) - 1, voc_wave_pts)
        w_v = np.clip(np.interp(idx_v, np.arange(len(sub_v)), sub_v) / voc_peak, -1.0, 1.0)
        voc_waves[f] = np.round(w_v * 127.0).astype(np.int8)

    inst_u8 = np.round(np.clip(inst_interp, 0.0, 1.0) * 255.0).astype(np.uint8)
    voc_u8 = np.round(np.clip(voc_interp, 0.0, 1.0) * 255.0).astype(np.uint8)
    env_u8 = np.round(np.clip(np.stack([beat_env, bass_env, vocal_env, high_env], axis=1), 0.0, 1.0) * 255.0).astype(np.uint8)

    out_bin.parent.mkdir(parents=True, exist_ok=True)
    with open(out_bin, "wb") as fp:
        fp.write(struct.pack("<IIII", 0x53504543, n_frames, n_bins, wave_pts))
        for f in range(n_frames):
            fp.write(inst_u8[f].tobytes())
            fp.write(voc_u8[f].tobytes())
            fp.write(mix_waves[f].tobytes())
            fp.write(voc_waves[f].tobytes())
            fp.write(env_u8[f].tobytes())
    print(f"[RTA Spectrum] Saved {out_bin} ({out_bin.stat().st_size / (1024*1024):.2f} MB, {n_frames} frames) in {time.time()-t0:.1f}s!", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--skip-assets", action="store_true")
    ap.add_argument("--assets-only", action="store_true")
    ap.add_argument("--preferred-model", default="nano2")
    args = ap.parse_args()

    ep_dir = Path(args.ep_dir)
    manifest_in = Path(args.manifest)
    assets_dir = ep_dir / "assets"
    audio_dir = ep_dir / "beat_audio_shishyanpro_v4_clean"
    out_dir = ep_dir / "work_stickman_v4"

    assets_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(manifest_in.read_text(encoding="utf-8"))
    orig_beats = manifest["beats"]
    for _b in orig_beats:
        _b["spoken_tamil"] = sanitize_spoken(_b["spoken_tamil"])  # no dashes/colons/brackets read aloud or captioned
    ep_id = manifest["episode_id"]
    print(f"\n================ {ep_id} V4 PACKAGE BUILD ================", flush=True)
    ensure_studio_stems_and_pool()
    used_pool_files: set[str] = set()

    if not args.skip_assets:
        real_photo_beats = list(manifest.get("real_photo_beat_ids", ["B01", "B02", "B03", "B04"]))
        needs_harvest = any(
            (b["beat_id"] in real_photo_beats or b.get("real_photo_url") or b.get("wikimedia_file"))
            and not ((assets_dir / f"{b['beat_id']}.jpg").exists() and (assets_dir / f"{b['beat_id']}.jpg").stat().st_size > 50_000)
            for b in orig_beats
        )
        harvested_pool: list[dict] = []
        if needs_harvest:
            print("[Assets] Harvesting real temple photographs (Wikipedia / Wikimedia Commons) first...", flush=True)
            harvested_pool = harvest_wikimedia_temple_photos(manifest, max_photos=max(8, len(real_photo_beats) + 4))
            print(f"  [Real Photo] Discovered {len(harvested_pool)} high-res real temple photographs.", flush=True)

        credits_path = out_dir / "real_photo_credits.json"
        photo_credits: dict[str, dict] = {}
        if credits_path.exists():
            try:
                photo_credits = json.loads(credits_path.read_text(encoding="utf-8"))
            except Exception:
                photo_credits = {}

        pool_idx = 0
        print(f"[Assets] Preparing {len(orig_beats)} sequential 16:9 scenes (real photos prioritized for {real_photo_beats})...", flush=True)
        for b in orig_beats:
            bid = b["beat_id"]
            dest = assets_dir / f"{bid}.jpg"
            if dest.exists() and dest.stat().st_size > 50_000:
                continue

            placed_real = False
            explicit_url = b.get("real_photo_url")
            explicit_wiki = b.get("wikimedia_file")
            if explicit_url:
                info = {"title": Path(explicit_url).name, "url": explicit_url, "canonical_url": explicit_url, "license": b.get("real_photo_license", "Specified URL"), "artist": b.get("real_photo_artist", ""), "source": "explicit_url"}
                if download_and_frame_real_photo(info, dest):
                    photo_credits[bid] = info
                    print(f"  [Real Photo] {dest.name} <- {info['title']} ({info['license']})", flush=True)
                    placed_real = True
            elif explicit_wiki:
                info = _fetch_wikimedia_file_info(explicit_wiki)
                if info and download_and_frame_real_photo(info, dest):
                    photo_credits[bid] = info
                    print(f"  [Real Photo] {dest.name} <- {info['title']} ({info['license']})", flush=True)
                    placed_real = True
            elif bid in real_photo_beats:
                while pool_idx < len(harvested_pool):
                    cand = harvested_pool[pool_idx]
                    pool_idx += 1
                    if download_and_frame_real_photo(cand, dest):
                        photo_credits[bid] = cand
                        print(f"  [Real Photo] {dest.name} <- {cand['title']} ({cand['license']})", flush=True)
                        placed_real = True
                        break

            if not placed_real:
                generate_scene_image(
                    b["gflow_prompt"],
                    dest,
                    preferred_model=args.preferred_model,
                    used_pool_files=used_pool_files,
                    seed_key=ep_id,
                )

        if photo_credits:
            credits_path.write_text(json.dumps(photo_credits, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[Real Photo] Saved attributions -> {credits_path} ({len(photo_credits)} beats)", flush=True)
        if args.assets_only:
            print(f"[Done Assets] All {len(orig_beats)} scene stills ready in {assets_dir}!", flush=True)
            return

    # Closing gratitude beat is synthesized like every other beat with ShishyanTM @ 84%
    last_bid = orig_beats[-1]["beat_id"]

    # Copy exact Google Flow @Me circle badge
    shutil.copy2(V3_BADGE_PNG, out_dir / "me_flow_circle_badge.png")

    api_key = load_elevenlabs_api_key()
    for i, b in enumerate(orig_beats):
        bid = b["beat_id"]
        prev_t = orig_beats[i - 1]["spoken_tamil"] if i > 0 else None
        next_t = orig_beats[i + 1]["spoken_tamil"] if i + 1 < len(orig_beats) else None
        synthesize_beat_v4(api_key, audio_dir / f"{bid}.mp3", b["spoken_tamil"], bid, prev_txt=prev_t, next_txt=next_t)
        time.sleep(0.08)

    interludes_by_after = {it["after_beat_id"]: it for it in manifest.get("interludes", [])}
    outro_assets = manifest.get("outro_assets", ["B01", "B03", "B06", "B09", "B12", "B15", "B18", "B21", last_bid])

    timeline: list[dict] = []
    voice_chunks: list[np.ndarray] = []
    interlude_windows: list[tuple[int, int]] = []
    cursor_frame = 0

    def append_silence_segment(
        beat_id: str,
        frames: int,
        act: str,
        act_ta: str,
        asset_source_id: str,
        camera_motion: str,
        callout: str,
        clauses: list[tuple[str, float, float]],
    ) -> tuple[int, int]:
        nonlocal cursor_frame
        start_f = cursor_frame
        end_f = start_f + frames
        s_smp, e_smp = start_f * SAMPLES_PER_FRAME, end_f * SAMPLES_PER_FRAME
        dur_s = frames / float(FPS)
        voice_chunks.append(np.zeros((frames * SAMPLES_PER_FRAME, 2), dtype=np.float32))
        timeline.append(
            {
                "beat_id": beat_id,
                "asset_source_id": asset_source_id,
                "segment_type": "music",
                "act": act,
                "act_ta": act_ta,
                "camera_motion": camera_motion,
                "on_screen_callout_ta": callout,
                "spoken_tamil": "",
                "start_frame": start_f,
                "frames": frames,
                "end_frame": end_f,
                "start_sec": round(start_f / float(FPS), 4),
                "duration_sec": round(dur_s, 4),
                "end_sec": round(end_f / float(FPS), 4),
                "caption_clauses": [
                    {"text": t, "rel_start_sec": round(s, 3), "rel_end_sec": round(e, 3)} for t, s, e in clauses
                ],
            }
        )
        cursor_frame = end_f
        return s_smp, e_smp

    # 1. Full Intro.wav (345 frames = 11.500s)
    intro_frames = 345
    intro_blessing = manifest.get("intro_blessing_ta", "சிவாய நம!")
    intro_s0, intro_s1 = append_silence_segment(
        beat_id="INTRO_00",
        frames=intro_frames,
        act=orig_beats[0]["act"],
        act_ta=orig_beats[0].get("act_ta", ""),
        asset_source_id="B01",
        camera_motion="push_in_soft",
        callout=manifest["notch_pill_title_ta"],
        clauses=[(f"{manifest['notch_pill_title_ta']} • {intro_blessing}", 0.0, 11.500)],
    )
    intro_end_sample = intro_s1

    # 2. Spoken beats + 5 full Interlude bridges
    after_interlude = False
    for b in orig_beats:
        bid = b["beat_id"]
        b_out = dict(b)
        b_out["asset_source_id"] = bid
        b_out["segment_type"] = "spoken"

        pcm = read_spoken_beat_crisp_44k(audio_dir / f"{bid}.mp3", out_dir)
        pre_pad = 0.50 if bid == "B01" else (0.32 if after_interlude else 0.18)
        post_pad = 1.00 if bid == last_bid else (0.46 if bid in interludes_by_after else 0.32)

        pre_samples = int(round(pre_pad * SR))
        post_min_samples = int(round(post_pad * SR))
        frames = max(90, int(math.ceil((pre_samples + len(pcm) + post_min_samples) / float(SAMPLES_PER_FRAME))))
        exact_samples = frames * SAMPLES_PER_FRAME
        tail_samples = exact_samples - pre_samples - len(pcm)
        exact_dur = frames / float(FPS)

        padded_pcm = np.concatenate(
            [np.zeros((pre_samples, 2), dtype=np.float32), pcm, np.zeros((tail_samples, 2), dtype=np.float32)],
            axis=0,
        )
        voice_chunks.append(padded_pcm)

        start_f = cursor_frame
        end_f = start_f + frames
        b_out["start_frame"] = start_f
        b_out["frames"] = frames
        b_out["end_frame"] = end_f
        b_out["start_sec"] = round(start_f / float(FPS), 4)
        b_out["duration_sec"] = round(exact_dur, 4)
        b_out["end_sec"] = round(end_f / float(FPS), 4)
        b_out["caption_clauses"] = split_tamil_clauses(b["spoken_tamil"], exact_dur, pre_samples / float(SR), tail_samples / float(SR))
        timeline.append(b_out)
        cursor_frame = end_f
        after_interlude = False

        if bid in interludes_by_after:
            ic = interludes_by_after[bid]
            s0, s1 = append_silence_segment(
                beat_id=ic["beat_id"],
                frames=291,
                act=ic["act"],
                act_ta=ic["act_ta"],
                asset_source_id=ic["asset_source_id"],
                camera_motion=ic["camera_motion"],
                callout=ic["callout"],
                clauses=[(ic["caption"], 0.0, 9.700)],
            )
            interlude_windows.append((s0, s1))
            after_interlude = True

    last_spoken_end_sample = cursor_frame * SAMPLES_PER_FRAME

    # 3. Full Outro.wav (108.400s across 9 Outro segments)
    outro_start_sample = last_spoken_end_sample
    short_name = manifest["notch_pill_title_ta"].split("•")[0].strip()
    outro_act_ta = manifest.get("outro_act_ta", "தேவாரப் பதிகம்")
    for idx_o, osg in enumerate(OUTRO_SEGMENTS_TEMPLATE):
        callout = osg.get("callout") or manifest["notch_pill_title_ta"]
        if idx_o == 1 and manifest.get("series_key"):
            callout = manifest.get("outro_02_callout", "திருமுறைத் தேவாரப் பதிகம்")
        clauses = osg["clauses"]
        if idx_o == 0:
            outro_blessing = manifest.get("intro_blessing_ta", "சிவாய நம!")
            clauses = [(f"{short_name} திருவடிகளே போற்றி • {outro_blessing}", 0.0, 13.200)]
        append_silence_segment(
            beat_id=osg["beat_id"],
            frames=osg["frames"],
            act="Outro Song",
            act_ta=outro_act_ta,
            asset_source_id=outro_assets[idx_o % len(outro_assets)],
            camera_motion=osg["camera_motion"],
            callout=callout,
            clauses=clauses,
        )

    total_frames = cursor_frame
    total_samples = total_frames * SAMPLES_PER_FRAME
    total_dur = total_frames / float(FPS)
    print(f"[Timeline] {ep_id}: {len(timeline)} segments | {total_frames} frames ({total_dur:.4f}s = {total_dur/60:.2f}m)", flush=True)

    # Verify assets resolve
    missing = [s["beat_id"] for s in timeline if not list(assets_dir.glob(f"{s['asset_source_id']}.*"))]
    if missing:
        raise FileNotFoundError(f"Missing assets for {missing} in {assets_dir}")

    build_yoga_choreography(timeline)
    assert_zero_promo_cta(timeline)

    voice_data = np.concatenate(voice_chunks, axis=0)
    voice_master = out_dir / "voice_only_v4.wav"
    sf.write(str(voice_master), voice_data, SR, subtype="PCM_16")

    env_all = compute_30fps_speech_envelope(voice_data.mean(axis=1), SR, total_frames)
    for b in timeline:
        b["env_30fps"] = env_all[b["start_frame"] : b["end_frame"]]

    # Loop Background.wav across [intro_end_sample : last_spoken_end_sample]
    bg_span_sec = (last_spoken_end_sample - intro_end_sample) / float(SR)
    bg_d = ffprobe_duration(BACKGROUND_WAV)
    loops_needed = int(math.ceil(bg_span_sec / max(bg_d - 2.5, 10.0))) + 1
    inputs = []
    for _ in range(loops_needed):
        inputs.extend(["-i", str(BACKGROUND_WAV)])
    fc_parts = []
    last_lbl = "[0:a]"
    for i in range(1, loops_needed):
        out_lbl = f"[bg{i}]"
        fc_parts.append(f"{last_lbl}[{i}:a]acrossfade=d=2.5:c1=tri:c2=tri{out_lbl}")
        last_lbl = out_lbl
    fc_parts.append(f"{last_lbl}atrim=0:{bg_span_sec + 1.0:.6f},asetpts=PTS-STARTPTS[bgout]")
    bg_looped_wav = out_dir / "_bg_looped.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc_parts), "-map", "[bgout]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(bg_looped_wav)],
        check=True,
    )
    bg_raw, _ = sf.read(str(bg_looped_wav), dtype="float32")
    bg_looped_wav.unlink(missing_ok=True)
    if bg_raw.ndim == 1:
        bg_raw = np.stack([bg_raw, bg_raw], axis=1)

    intro_pcm = read_stem_stereo_44k(INTRO_WAV, out_dir)
    interlude_pcm = read_stem_stereo_44k(INTERLUDE_WAV, out_dir)
    outro_pcm = read_stem_stereo_44k(OUTRO_WAV, out_dir)

    inst_buf = np.zeros((total_samples, 2), dtype=np.float32)

    n_intro = min(intro_s1 - intro_s0, len(intro_pcm))
    intro_seg = intro_pcm[:n_intro].copy() * 0.36
    fi_i = min(int(0.05 * SR), n_intro)
    fo_i = min(int(0.25 * SR), n_intro)
    intro_seg[:fi_i] *= np.linspace(0.0, 1.0, fi_i, dtype=np.float32)[:, None]
    intro_seg[-fo_i:] *= np.linspace(1.0, 0.0, fo_i, dtype=np.float32)[:, None]
    inst_buf[intro_s0 : intro_s0 + n_intro] += intro_seg

    bg_len = last_spoken_end_sample - intro_end_sample
    bg_gain = np.full(bg_len, 0.052, dtype=np.float32)
    fi_bg = min(int(0.60 * SR), bg_len)
    fo_bg = min(int(0.60 * SR), bg_len)
    bg_gain[:fi_bg] *= np.linspace(0.0, 1.0, fi_bg, dtype=np.float32)
    bg_gain[-fo_bg:] *= np.linspace(1.0, 0.0, fo_bg, dtype=np.float32)

    ramp = int(0.45 * SR)
    for int_s0, int_s1 in interlude_windows:
        r0 = max(0, int_s0 - intro_end_sample)
        r1 = min(bg_len, int_s1 - intro_end_sample)
        if r1 <= r0:
            continue
        bg_gain[r0:r1] = 0.008
        d0 = max(0, r0 - ramp)
        if r0 > d0:
            t = np.linspace(0.0, 1.0, r0 - d0, dtype=np.float32)
            bg_gain[d0:r0] = np.minimum(bg_gain[d0:r0], 0.052 - (0.052 - 0.008) * (0.5 - 0.5 * np.cos(math.pi * t)))
        u1 = min(bg_len, r1 + ramp)
        if u1 > r1:
            t = np.linspace(0.0, 1.0, u1 - r1, dtype=np.float32)
            bg_gain[r1:u1] = np.minimum(bg_gain[r1:u1], 0.008 + (0.052 - 0.008) * (0.5 - 0.5 * np.cos(math.pi * t)))
    inst_buf[intro_end_sample:last_spoken_end_sample] += bg_raw[:bg_len] * bg_gain[:, None]

    fade_int_in, fade_int_out = int(0.10 * SR), int(0.20 * SR)
    for int_s0, int_s1 in interlude_windows:
        n_int = min(len(interlude_pcm), int_s1 - int_s0)
        seg = interlude_pcm[:n_int].copy() * 0.44
        seg[:fade_int_in] *= np.linspace(0.0, 1.0, fade_int_in, dtype=np.float32)[:, None]
        seg[-fade_int_out:] *= np.linspace(1.0, 0.0, fade_int_out, dtype=np.float32)[:, None]
        inst_buf[int_s0 : int_s0 + n_int] += seg

    n_outro = min(len(outro_pcm), total_samples - outro_start_sample)
    outro_seg = outro_pcm[:n_outro].copy() * 0.55
    fo_o = min(int(0.20 * SR), n_outro)
    outro_seg[:fo_o] *= np.linspace(0.0, 1.0, fo_o, dtype=np.float32)[:, None]
    inst_buf[outro_start_sample : outro_start_sample + n_outro] += outro_seg

    inst_master = out_dir / "inst_only_master.wav"
    sf.write(str(inst_master), np.clip(inst_buf, -0.99, 0.99), SR, subtype="PCM_16")

    master_wav = out_dir / "master_shishyanpro_v4_full.wav"
    master_flac = out_dir / "master_shishyanpro_v4_full.flac"
    mix_fc = (
        f"[0:a]aresample={SR},volume=1.15[v];"
        f"[1:a]aresample={SR}[inst];"
        f"[v][inst]amix=inputs=2:duration=first:normalize=0,"
        f"alimiter=limit=0.96,atrim=0:{total_dur:.6f},asetpts=PTS-STARTPTS[out]"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(voice_master), "-i", str(inst_master), "-filter_complex", mix_fc, "-map", "[out]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(master_wav), "-c:a", "flac", "-compression_level", "5", str(master_flac)],
        check=True,
    )

    actual_audio_d = ffprobe_duration(master_wav)
    delta = abs(actual_audio_d - total_dur)
    print(f"[Verify] {ep_id} timeline={total_dur:.4f}s | audio={actual_audio_d:.4f}s | delta={delta:.4f}s", flush=True)
    assert delta < 0.02

    spec_bin = out_dir / "spectrum_30fps.bin"
    extract_spectrum_binary(voice_master, inst_master, spec_bin, total_frames)

    out_manifest = {
        "episode_id": ep_id,
        "version": "v4",
        "channel": manifest.get("channel", "@guru-kula-desam"),
        "channel_url": manifest.get("channel_url"),
        "temple_name_en": manifest.get("temple_name_en"),
        "temple_name_ta": manifest.get("temple_name_ta"),
        "notch_pill_title_ta": manifest["notch_pill_title_ta"],
        "district": manifest.get("district"),
        "closing_beat_id": last_bid,
        "voice_profile": {
            "provider": "ElevenLabs",
            "voice_name": VOICE_NAME,
            "voice_id": SHISHYANTM_VOICE_ID,
            "tempo": VOICE_TEMPO,
            "model_id": ELEVEN_MODEL_ID,
        },
        "total_segments": len(timeline),
        "total_frames": total_frames,
        "total_duration_sec": round(total_dur, 4),
        "fps": FPS,
        "beats": timeline,
    }
    out_json = out_dir / "manifest_stickman_v4.json"
    out_json.write_text(json.dumps(out_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Done] Saved V4 manifest -> {out_json}", flush=True)


if __name__ == "__main__":
    main()

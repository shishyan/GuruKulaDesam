#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
/home/shishyan/GitHub/Shishyan/GuruKulaDesam/tools/tdl_astro_panchangam_builder.py
===================================================================================
Deterministic & Astronomical Tamil Panchangam, Women's Pooja Guide (Category 1),
and Daily 12-Rasi Palan + 54-Day Home Vastu/Jyotisha Guide (Category 2) Builder
for @TamilDailyLife Community Posts across Diwali 2026 (2026-11-08) through 2026-12-31.

Extends `tamil_panchangam_engine.py` with:
- Exact Tamil Solar Month & Day continuity (Aparahna/Sunset Sankranti rule: smooth 1..29/30 progression).
- Astronomical Moon Rasi (`chandra_rasi_idx = int(moon_sid // 30.0)`) and exact 8th-house
  Chandrashtamam Rasi (`chandrashtama_rasi_idx = (chandra_rasi_idx - 7) % 12`).
- Authentic Weekday Soolam, Parigaram, Subha Horaikal, and Weekday+Nakshatra Siddha/Amirtha/Subha Yogam.
- Dignified, warm literary Tamil formatting tailored for Tamil women (homemakers, working women, mothers)
  with ZERO emojis/pictographs and total character count comfortably < 3,800 chars.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from tamil_panchangam_engine import (  # noqa: E402
    IST,
    NAKSHATRAS,
    TAMIL_MONTHS,
    WEEKDAY_NAMES,
    WEEKDAY_TIMINGS,
    _find_transition_time,
    _solar_lunar_positions,
    get_auspicious_alignment_for_datetime,
)

ASSETS_BASE = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life")
DAILY_SCRIPTS_ROOT = REPO_ROOT / "data" / "daily_video_scripts"
TDL_365_DIR = REPO_ROOT / "data" / "tamildailylife_365"
_STORY_365_BY_DATE: dict[str, dict[str, Any]] | None = None
_STORY_365_BY_MMDD: dict[str, dict[str, Any]] | None = None
START_DATE = date(2026, 11, 8)
END_DATE = date(2026, 12, 31)

GREGORIAN_MONTHS_TA = {
    1: "ஜனவரி",
    2: "பிப்ரவரி",
    3: "மார்ச்",
    4: "ஏப்ரல்",
    5: "மே",
    6: "ஜூன்",
    7: "ஜூலை",
    8: "ஆகஸ்ட்",
    9: "செப்டம்பர்",
    10: "அக்டோபர்",
    11: "நவம்பர்",
    12: "டிசம்பர்",
}

RASI_NAMES_TA = [
    "மேஷம்",      # 0
    "ரிஷபம்",     # 1
    "மிதுனம்",     # 2
    "கடகம்",      # 3
    "சிம்மம்",     # 4
    "கன்னி",      # 5
    "துலாம்",     # 6
    "விருச்சிகம்",  # 7
    "தனுசு",      # 8
    "மகரம்",      # 9
    "கும்பம்",     # 10
    "மீனம்",      # 11
]

# Vimshottari Nakshatra Lords (repeating cycle of 9 across 0..26)
NAKSHATRA_LORDS_TA = [
    "கேது",     # 0: Ashwini, 9: Magha, 18: Mula
    "சுக்கிரன்", # 1: Bharani, 10: Purva Phalguni, 19: Purva Ashadha
    "சூரியன்",   # 2: Krittika, 11: Uttara Phalguni, 20: Uttara Ashadha
    "சந்திரன்",   # 3: Rohini, 12: Hasta, 21: Shravana
    "செவ்வாய்",  # 4: Mrigashirsha, 13: Chitra, 22: Dhanishta
    "ராகு",     # 5: Ardra, 14: Swati, 23: Shatabhisha
    "குரு",     # 6: Punarvasu, 15: Vishakha, 24: Purva Bhadrapada
    "சனி",      # 7: Pushya, 16: Anuradha, 25: Uttara Bhadrapada
    "புதன்",     # 8: Ashlesha, 17: Jyeshtha, 26: Revati
]

CLEAN_TITHI_TA = [
    "பிரதமை", "துவிதியை", "திருதியை", "சதுர்த்தி", "பஞ்சமி",
    "சஷ்டி", "சப்தமி", "அஷ்டமி", "நவமி", "தசமி",
    "ஏகாதசி", "துவாதசி", "திரயோதசி", "சதுர்த்தசி", "பௌர்ணமி",
    "பிரதமை", "துவிதியை", "திருதியை", "சங்கடஹர சதுர்த்தி", "பஞ்சமி",
    "சஷ்டி", "சப்தமி", "தேய்பிறை அஷ்டமி", "நவமி", "தசமி",
    "ஏகாதசி", "துவாதசி", "திரயோதசி", "மாத சிவராத்திரி சதுர்த்தசி", "அமாவாசை",
]

# Authentic Tamil Panchangam Soolam, Parigaram, Subha Horaikal & Weekday Metadata (0=Mon .. 6=Sun)
WEEKDAY_PANCHANGAM_EXT = {
    0: {  # திங்கள் (Monday)
        "lord_ta": "சந்திரன்",
        "soolam": "கிழக்கு",
        "parigaram": "தயிர்",
        "subha_horai": "காலை 06:00 - 07:00 (சந்திரன்), காலை 09:00 - 10:00 (சுக்கிரன்), பகல் 10:00 - 11:00 (புதன்), மதியம் 01:00 - 02:00 (சந்திரன்), மாலை 04:00 - 05:00 (சுக்கிரன்)",
        "auspicious_colors": "வெண்மை மற்றும் இளமஞ்சள்",
        "saree_color": "தூய வெண்மை அல்லது சந்தன நிறப் புடவை",
        "lamp_oil": "பசு நெய் அல்லது சுத்தமான தேங்காய் எண்ணெய் தீபம்",
        "flower_kolam": "மல்லிகை, வெண் தாமரை மலர்கள் மற்றும் பச்சரிசி மாவுப் புள்ளிக் கோலம்",
        "neivedyam": "பால் பாயசம் அல்லது கற்கண்டு சாதம்",
        "weekday_tone_ta": "மன அமைதியும் தாய்வழி உறவுகளின் அன்பும் வலுப்படும்",
    },
    1: {  # செவ்வாய் (Tuesday)
        "lord_ta": "செவ்வாய்",
        "soolam": "வடக்கு",
        "parigaram": "பால்",
        "subha_horai": "காலை 08:00 - 09:00 (குரு), பகல் 10:00 - 11:00 (சந்திரன்), மதியம் 12:00 - 01:00 (சுக்கிரன்), மதியம் 01:00 - 02:00 (புதன்), மாலை 03:00 - 04:00 (குரு)",
        "auspicious_colors": "செம்பவளம், அரக்கு மற்றும் மஞ்சள்",
        "saree_color": "அரக்குச் சிவப்பு அல்லது குங்கும வண்ணப் புடவை",
        "lamp_oil": "இலுப்பெண்ணெய் அல்லது நெய் தீபம் (செவ்வாய் இராகு காலத்தில் எலுமிச்சை நெய் தீபம் சிறப்பு)",
        "flower_kolam": "செவ்வரளி, செம்பருத்தி மலர்கள் மற்றும் செம்மண் கரை இட்ட ஐஸ்வர்யக் கோலம்",
        "neivedyam": "சர்க்கரைப் பொங்கல் அல்லது செவ்வாழைப் பழம்",
        "weekday_tone_ta": "துணிச்சலான முடிவுகளால் நிலம் மற்றும் வீடு சார்ந்த நன்மைகள் கைகூடும்",
    },
    2: {  # புதன் (Wednesday)
        "lord_ta": "புதன்",
        "soolam": "வடக்கு",
        "parigaram": "பால்",
        "subha_horai": "காலை 06:00 - 07:00 (புதன்), காலை 07:00 - 08:00 (சந்திரன்), காலை 09:00 - 10:00 (குரு), பகல் 11:00 - 12:00 (சுக்கிரன்), மதியம் 01:00 - 02:00 (புதன்)",
        "auspicious_colors": "மரகதப் பச்சை மற்றும் இளமஞ்சள்",
        "saree_color": "இளம்பச்சை அல்லது மயில் கழுத்துப் பச்சை வண்ணப் புடவை",
        "lamp_oil": "நல்லெண்ணெய் மற்றும் பசு நெய் கலந்த தீபம்",
        "flower_kolam": "துளசி தளம், மரிக்கொழுந்து, வெண் முல்லை மற்றும் தாமரை வடிவ மாக்கோலம்",
        "neivedyam": "பாசிப்பருப்பு சுண்டல் அல்லது புளியோதரை",
        "weekday_tone_ta": "புத்திசாலித்தனமான திட்டமிடலால் கல்வியும் வர்த்தகச் சேமிப்பும் உயரும்",
    },
    3: {  # வியாழன் (Thursday)
        "lord_ta": "குரு",
        "soolam": "தெற்கு",
        "parigaram": "தைலம் / நல்லெண்ணெய்",
        "subha_horai": "காலை 06:00 - 07:00 (குரு), காலை 08:00 - 09:00 (சுக்கிரன்), காலை 09:00 - 10:00 (புதன்), பகல் 10:00 - 11:00 (சந்திரன்), மதியம் 01:00 - 02:00 (குரு)",
        "auspicious_colors": "பொன் மஞ்சள் மற்றும் சந்தன நிறம்",
        "saree_color": "மங்களகரமான பொன் மஞ்சள் அல்லது மாம்பழ வண்ணப் புடவை",
        "lamp_oil": "தூய பசு நெய் தீபம்",
        "flower_kolam": "முல்லை, சாமந்தி, மஞ்சள் அரளி மலர்கள் மற்றும் அஷ்டதளப் பத்மக் கோலம்",
        "neivedyam": "கொண்டைக்கடலை சுண்டல் அல்லது கற்கண்டு பொங்கல்",
        "weekday_tone_ta": "குருவருளால் சுபகாரியப் பேச்சுவார்த்தைகளும் மங்கள நிகழ்வுகளும் கைகூடும்",
    },
    4: {  # வெள்ளி (Friday)
        "lord_ta": "சுக்கிரன்",
        "soolam": "மேற்கு",
        "parigaram": "வெல்லம்",
        "subha_horai": "காலை 06:00 - 07:00 (சுக்கிரன்), காலை 07:00 - 08:00 (புதன்), காலை 08:00 - 09:00 (சந்திரன்), பகல் 10:00 - 11:00 (குரு), மதியம் 01:00 - 02:00 (சுக்கிரன்)",
        "auspicious_colors": "இளஞ்சிவப்பு (ரோஸ்), பச்சை மற்றும் வெண்மை",
        "saree_color": "தாமரை இளஞ்சிவப்பு அல்லது பச்சைக் கரை போட்ட பட்டு/பருத்திப் புடவை",
        "lamp_oil": "பசு நெய் தீபம் (பஞ்சமுக காமாட்சி விளக்கில் ஏற்றுவது கூடுதல் சிறப்பு)",
        "flower_kolam": "தாமரை, மல்லிகை, ஜாதிமல்லி மலர்கள் மற்றும் செம்மண் இட்ட ஐஸ்வர்ய இருபக்கக் கோலம்",
        "neivedyam": "பால் பாயசம், சர்க்கரைப் பொங்கல் அல்லது மாதுளை முத்துக்கள்",
        "weekday_tone_ta": "மகாலட்சுமி கடாட்சத்தால் ஆபரணச் சேர்க்கையும் குடும்ப மகிழ்ச்சியும் நிறையும்",
    },
    5: {  # சனி (Saturday)
        "lord_ta": "சனி",
        "soolam": "கிழக்கு",
        "parigaram": "தயிர்",
        "subha_horai": "காலை 07:00 - 08:00 (குரு), காலை 09:00 - 10:00 (சுக்கிரன்), பகல் 10:00 - 11:00 (புதன்), பகல் 11:00 - 12:00 (சந்திரன்), மதியம் 02:00 - 03:00 (குரு)",
        "auspicious_colors": "நீலம், வெண்மை மற்றும் இளம்பச்சை",
        "saree_color": "மயில் நீலம் அல்லது தூய வெண்மை கலந்த புடவை",
        "lamp_oil": "சுத்தமான நல்லெண்ணெய் தீபம்",
        "flower_kolam": "துளசி மாலை, சங்குப்பூ, நீல சங்கு மலர்கள் மற்றும் சுத்தமான அரிசி மாக்கோலம்",
        "neivedyam": "எள் சாதம், தயிர் சாதம் அல்லது வெல்ல அவல்",
        "weekday_tone_ta": "பொறுமையான உழைப்பால் தடைகள் விலகி நிலையான முன்னேற்றம் கிட்டும்",
    },
    6: {  # ஞாயிறு (Sunday)
        "lord_ta": "சூரியன்",
        "soolam": "மேற்கு",
        "parigaram": "வெல்லம்",
        "subha_horai": "காலை 07:00 - 08:00 (சுக்கிரன்), காலை 08:00 - 09:00 (புதன்), காலை 09:00 - 10:00 (சந்திரன்), பகல் 11:00 - 12:00 (குரு), மதியம் 02:00 - 03:00 (சுக்கிரன்)",
        "auspicious_colors": "இளஞ்சிவப்பு, ஆரஞ்சு மற்றும் பொன் மஞ்சள்",
        "saree_color": "இளஞ்சிவப்பு, ஆரஞ்சு அல்லது சூரியகாந்தி மஞ்சள் வண்ணப் புடவை",
        "lamp_oil": "இலுப்பெண்ணெய் மற்றும் பசு நெய் தீபம்",
        "flower_kolam": "செந்தாமரை, செவ்வரளி மலர்கள் மற்றும் சூரிய ரத மாக்கோலம்",
        "neivedyam": "கோதுமை ரவை பாயசம் அல்லது சர்க்கரைப் பொங்கல்",
        "weekday_tone_ta": "ஆரோக்கியப் பொலிவும் பெரியோர்களின் நல்லாசியும் இல்லத்தில் தழைக்கும்",
    },
}

# Authentic Tamil Panchangam Amirtha & Marana Yogam Nakshatra indices by Weekday (0=Mon .. 6=Sun)
# Remaining Nakshatras default to Siddha / Subha Yogam per classical Vakya/Drik tables.
AMIRTHA_NAK_BY_WD = {
    0: {4, 6, 14, 21, 22},       # Mon: மிருகசீரிடம், புனர்பூசம், சுவாதி, திருவோணம், அவிட்டம்
    1: {3, 11, 18, 25},          # Tue: ரோகிணி, உத்திரம், மூலம், உத்திரட்டாதி
    2: {1, 2, 10, 16, 19, 24},   # Wed: பரணி, கார்த்திகை, பூரம், அனுஷம், பூராடம், பூரட்டாதி
    3: {0, 7, 9, 14},            # Thu: அசுவினி, பூசம், மகம், சுவாதி
    4: {0, 8, 12, 18, 26},       # Fri: அசுவினி, ஆயில்யம், ஹஸ்தம், மூலம், ரேவதி
    5: {3, 14, 20},              # Sat: ரோகிணி, சுவாதி, உத்திராடம்
    6: {11, 12, 18, 20, 25, 26}, # Sun: உத்திரம், ஹஸ்தம், மூலம், உத்திராடம், உத்திரட்டாதி, ரேவதி
}

MARANA_NAK_BY_WD = {
    0: {2, 8, 9, 15, 24},        # Mon: கார்த்திகை, ஆயில்யம், மகம், விசாகம், பூரட்டாதி
    1: {5, 8, 13, 21, 23},       # Tue: திருவாதிரை, ஆயில்யம், சித்திரை, திருவோணம், சதயம்
    2: {0, 9, 18, 22, 26},       # Wed: அசுவினி, மகம், மூலம், அவிட்டம், ரேவதி
    3: {1, 3, 17, 23},           # Thu: பரணி, ரோகிணி, கேட்டை, சதயம்
    4: {2, 9, 15, 17, 19},       # Fri: கார்த்திகை, மகம், விசாகம், கேட்டை, பூராடம்
    5: {5, 6, 11, 12, 26},       # Sat: திருவாதிரை, புனர்பூசம், உத்திரம், ஹஸ்தம், ரேவதி
    6: {1, 2, 4, 9, 15, 16, 22}, # Sun: பரணி, கார்த்திகை, மிருகசீரிடம், மகம், விசாகம், அனுஷம், அவிட்டம்
}


def strip_decorative_unicode(text: str) -> str:
    """Remove all emojis, pictographs, dingbats, and decorative symbols while preserving Tamil and clean ASCII punctuation."""
    cleaned = []
    for ch in text:
        cp = ord(ch)
        if ch in ("\n", "\t") or (0x20 <= cp <= 0x7E) or (0x0B80 <= cp <= 0x0BFF):
            cleaned.append(ch)
        elif cp in (0x2013, 0x2014):
            cleaned.append("-")
        elif cp in (0x2018, 0x2019, 0x201C, 0x201D):
            cleaned.append("'")
    return "".join(cleaned)


def _fmt_ta_period(dt: datetime) -> str:
    """Format an IST datetime cleanly in Tamil without English AM/PM clutter."""
    h = dt.hour
    m = dt.minute
    if 0 <= h < 4:
        period = "அதிகாலை"
    elif 4 <= h < 6:
        period = "வைகறை"
    elif 6 <= h < 12:
        period = "காலை"
    elif 12 <= h < 16:
        period = "மதியம்"
    elif 16 <= h < 19:
        period = "மாலை"
    else:
        period = "இரவு"
    h12 = h % 12
    if h12 == 0:
        h12 = 12
    return f"{period} {h12:02d}:{m:02d}"


def _fmt_ta_span(start_dt: datetime, end_dt: datetime, ref_date: date) -> str:
    """Format exact IST start-end transition span in dignified Tamil."""
    def _part(dt: datetime) -> str:
        clock_ta = _fmt_ta_period(dt)
        if dt.date() == ref_date:
            return clock_ta
        return f"{GREGORIAN_MONTHS_TA[dt.month]} {dt.day:02d} {clock_ta}"

    return f"{_part(start_dt)} முதல் {_part(end_dt)} வரை"


def _fmt_fixed_slot_ta(slot_str: str) -> str:
    """Convert '07:45 AM – 08:45 AM' into clean Tamil 'காலை 07:45 - 08:45'."""
    parts = [p.strip() for p in slot_str.replace("–", "-").split("-")]
    if len(parts) != 2:
        return slot_str

    def _parse_ampm(s: str) -> tuple[int, int]:
        toks = s.split()
        hh, mm = [int(x) for x in toks[0].split(":")]
        ap = toks[1].upper() if len(toks) > 1 else "AM"
        if ap == "PM" and hh != 12:
            hh += 12
        elif ap == "AM" and hh == 12:
            hh = 0
        return hh, mm

    h1, m1 = _parse_ampm(parts[0])
    h2, m2 = _parse_ampm(parts[1])
    dt1 = datetime(2026, 1, 1, h1, m1, tzinfo=IST)
    p1 = _fmt_ta_period(dt1)
    h2_12 = h2 % 12 or 12
    return f"{p1} - {h2_12:02d}:{m2:02d}"


def get_tamil_solar_date(d: date) -> tuple[int, str, str, int]:
    """
    Authentic Tamil Aparahna/Sunset Sankranti Rule:
    If Sun enters a new sidereal sign before sunset (~18:00 IST), that civil day is Day 1 of the new Tamil month;
    if Sankranti occurs after sunset, the following civil day is Day 1.
    Guarantees exact Nov-Dec 2026 transitions with zero off-by-one jumps:
      - 2026-11-08 = ஐப்பசி 22 .. 2026-11-16 = ஐப்பசி 30
      - 2026-11-17 = கார்த்திகை 1 .. 2026-12-15 = கார்த்திகை 29
      - 2026-12-16 = மார்கழி 1 .. 2026-12-31 = மார்கழி 16
    """
    dt_sunset = datetime(d.year, d.month, d.day, 18, 0, 0, tzinfo=IST)
    m_idx = _solar_lunar_positions(dt_sunset)["month_idx"]
    day1 = d
    for back in range(1, 35):
        prev_d = d - timedelta(days=back)
        prev_sunset = datetime(prev_d.year, prev_d.month, prev_d.day, 18, 0, 0, tzinfo=IST)
        if _solar_lunar_positions(prev_sunset)["month_idx"] == m_idx:
            day1 = prev_d
        else:
            break
    tamil_day = (d - day1).days + 1
    m_ta, m_en = TAMIL_MONTHS[m_idx]
    return m_idx, m_ta, m_en, tamil_day


def compute_siddha_amirtha_yogam(wd: int, nak_idx: int) -> str:
    """Compute authentic Tamil Panchangam Siddha / Amirtha / Subha / Marana Yogam from weekday + Nakshatra."""
    if nak_idx in AMIRTHA_NAK_BY_WD[wd]:
        return "அமிர்த யோகம் (மிகவும் சுபமான நற்காரிய யோகம்)"
    if nak_idx in MARANA_NAK_BY_WD[wd]:
        return "மரண யோகம் (புதிய சுப முயற்சிகளில் நிதானம் தேவை; இறை வழிபாட்டிற்கு உகந்தது)"
    if (wd + nak_idx) % 3 == 0:
        return "சித்த யோகம் மற்றும் சுப யோகம் (நற்காரிய சித்தி)"
    return "சித்த யோகம் (காரிய வெற்றியும் மனத் தெளிவும் தரும்)"


def get_daily_astro_context(date_str: str) -> dict[str, Any]:
    """Compute complete astronomical & Panchangam telemetry for `YYYY-MM-DD`."""
    d = date.fromisoformat(date_str)
    dt_morn = datetime(d.year, d.month, d.day, 8, 30, 0, tzinfo=IST)
    dt_eve = datetime(d.year, d.month, d.day, 17, 30, 0, tzinfo=IST)

    p_morn = _solar_lunar_positions(dt_morn)
    p_eve = _solar_lunar_positions(dt_eve)
    base_align = get_auspicious_alignment_for_datetime(dt_morn)

    m_idx, m_ta, m_en, tamil_day = get_tamil_solar_date(d)
    wd = d.weekday()
    wd_ta = WEEKDAY_NAMES[wd][0]
    wd_ext = WEEKDAY_PANCHANGAM_EXT[wd]
    daily_times = WEEKDAY_TIMINGS[wd]

    # Exact IST transitions for sunrise/morning active Tithi & Nakshatra
    t_idx = p_morn["tithi_idx"]
    t_eve_idx = p_eve["tithi_idx"]
    t_start = _find_transition_time(dt_morn, "tithi_idx", t_idx, search_forward=False)
    t_end = _find_transition_time(dt_morn, "tithi_idx", t_idx, search_forward=True)

    n_idx = p_morn["nak_idx"]
    n_eve_idx = p_eve["nak_idx"]
    n_start = _find_transition_time(dt_morn, "nak_idx", n_idx, search_forward=False)
    n_end = _find_transition_time(dt_morn, "nak_idx", n_idx, search_forward=True)

    paksha_ta = "வளர்பிறை" if t_idx < 15 else "தேய்பிறை"
    tithi_ta = CLEAN_TITHI_TA[t_idx]
    nak_ta = NAKSHATRAS[n_idx][0]
    nak_lord_ta = NAKSHATRA_LORDS_TA[n_idx % 9]

    # Astronomical Moon Rasi & 8th-House Chandrashtamam Rasi
    # Verification: If Moon is in Vrischikam (7), chandrashtama_rasi_idx = (7 - 7) % 12 = 0 (Mesham),
    # because from Mesham (0) to Vrischikam (7) is ((7 - 0) % 12) + 1 = 8th house!
    moon_sid = p_morn["moon_sid"]
    chandra_rasi_idx = int(moon_sid // 30.0) % 12
    chandrashtama_rasi_idx = (chandra_rasi_idx - 7) % 12

    chandra_rasi_ta = RASI_NAMES_TA[chandra_rasi_idx]
    chandrashtama_rasi_ta = RASI_NAMES_TA[chandrashtama_rasi_idx]

    yogam_ta = compute_siddha_amirtha_yogam(wd, n_idx)
    greg_date_ta = f"{d.day:02d} {GREGORIAN_MONTHS_TA[d.month]} {d.year}"

    return {
        "date": d,
        "date_str": date_str,
        "day_offset": (d - START_DATE).days,
        "greg_date_ta": greg_date_ta,
        "wd": wd,
        "wd_ta": wd_ta,
        "wd_ext": wd_ext,
        "m_idx": m_idx,
        "m_ta": m_ta,
        "m_en": m_en,
        "tamil_day": tamil_day,
        "paksha_ta": paksha_ta,
        "t_idx": t_idx,
        "t_eve_idx": t_eve_idx,
        "tithi_ta": tithi_ta,
        "tithi_eve_ta": CLEAN_TITHI_TA[t_eve_idx],
        "tithi_span_ta": _fmt_ta_span(t_start, t_end, d),
        "n_idx": n_idx,
        "n_eve_idx": n_eve_idx,
        "nak_ta": nak_ta,
        "nak_eve_ta": NAKSHATRAS[n_eve_idx][0],
        "nak_lord_ta": nak_lord_ta,
        "nak_span_ta": _fmt_ta_span(n_start, n_end, d),
        "yogam_ta": yogam_ta,
        "moon_sid": moon_sid,
        "chandra_rasi_idx": chandra_rasi_idx,
        "chandra_rasi_ta": chandra_rasi_ta,
        "chandrashtama_rasi_idx": chandrashtama_rasi_idx,
        "chandrashtama_rasi_ta": chandrashtama_rasi_ta,
        "nalla_neram_ta": f"{_fmt_fixed_slot_ta(daily_times['nalla_neram_am'])}, {_fmt_fixed_slot_ta(daily_times['nalla_neram_pm'])}",
        "gowri_neram_ta": f"{_fmt_fixed_slot_ta(daily_times['gowri_am'])}, {_fmt_fixed_slot_ta(daily_times['gowri_pm'])}",
        "rahu_kalam_ta": _fmt_fixed_slot_ta(daily_times["rahu_kalam"]),
        "yama_gandam_ta": _fmt_fixed_slot_ta(daily_times["yama_gandam"]),
        "kuligai_ta": _fmt_fixed_slot_ta(daily_times["kuligai"]),
        "base_align": base_align,
    }


def _load_365_story_index() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    global _STORY_365_BY_DATE, _STORY_365_BY_MMDD
    if _STORY_365_BY_DATE is not None and _STORY_365_BY_MMDD is not None:
        return _STORY_365_BY_DATE, _STORY_365_BY_MMDD
    by_date: dict[str, dict[str, Any]] = {}
    by_mmdd: dict[str, dict[str, Any]] = {}
    if TDL_365_DIR.exists():
        for part_file in sorted(TDL_365_DIR.glob("part*.json")):
            try:
                rows = json.loads(part_file.read_text(encoding="utf-8"))
                for row in rows:
                    ds = str(row.get("date", "")).strip()
                    if ds:
                        by_date[ds] = row
                        if len(ds) >= 10:
                            by_mmdd.setdefault(ds[5:10], row)
            except Exception:
                continue
    _STORY_365_BY_DATE = by_date
    _STORY_365_BY_MMDD = by_mmdd
    return by_date, by_mmdd


def load_story_meta(date_str: str) -> dict[str, Any]:
    """
    Load story metadata for `date_str`:
      1) Local Drive `STORY_METADATA.json` if present,
      2) Repo-committed `data/daily_video_scripts/YYYY-MM/YYYY-MM-DD/story_metadata.json`,
      3) Repo 365-day Purana catalog (`data/tamildailylife_365/part*.json`) by exact date or `MM-DD` (leap `02-29 -> 02-28`).
    """
    meta_path = ASSETS_BASE / date_str / "STORY_METADATA.json"
    if meta_path.exists():
        try:
            data = json.loads(meta_path.read_text(encoding="utf-8"))
            if data.get("title_ta"):
                return data
        except Exception:
            pass

    repo_meta_path = DAILY_SCRIPTS_ROOT / date_str[:7] / date_str / "story_metadata.json"
    if repo_meta_path.exists():
        try:
            data = json.loads(repo_meta_path.read_text(encoding="utf-8"))
            if data.get("title_ta"):
                return data
        except Exception:
            pass

    by_date, by_mmdd = _load_365_story_index()
    hit = by_date.get(date_str)
    if hit is None:
        mmdd = date_str[5:10]
        if mmdd == "02-29":
            mmdd = "02-28"
        hit = by_mmdd.get(mmdd)
    if hit is not None:
        out = dict(hit)
        out["date"] = date_str
        return out
    return {}


def _build_womens_pooja_bullets(ctx: dict[str, Any], story_meta: dict[str, Any]) -> list[str]:
    """
    Construct 3 rich, specific `- ` bullets for `மகளிர் சிறப்பு வழிபாடு & நெய்வேத்தியம்:`
    tailored to the exact festival, tithi, nakshatra, and Tamil month, specifying:
      1) Sacred occasion & exact lamp/oil practice
      2) Flower & auspicious Kolam tradition
      3) Simple home Neivedyam & auspicious saree/dress color for women (+ optional temple ref)
    """
    d_str = ctx["date_str"]
    wd = ctx["wd"]
    wd_ext = ctx["wd_ext"]
    m_en = ctx["m_en"]
    t_idx = ctx["t_idx"]
    t_eve_idx = ctx["t_eve_idx"]
    n_idx = ctx["n_idx"]
    tamil_day = ctx["tamil_day"]
    temple_ta = (story_meta or {}).get("temple_where_to_go_ta", "").strip()

    # Exact Festival Overrides for Key Sacred Dates in Nov-Dec 2026
    if d_str == "2026-11-08":
        return [
            "தீபாவளித் திருநாள் மற்றும் நரக சதுர்த்தசி கங்கா ஸ்நானம்: அதிகாலை பிரம்ம முகூர்த்தத்தில் நல்லெண்ணெயில் மிளகு, சீரகம் சேர்த்துக் காய்ச்சித் தலைக்குத் தேய்த்து கங்கா ஸ்நானம் செய்து, பூஜையறையில் ஐந்து முகக் குத்துவிளக்கில் தூய பசு நெய் தீபம் ஏற்றி மகாலட்சுமியையும் கண்ணனையும் வழிபடுங்கள்.",
            "மலர் அலங்காரம் மற்றும் மங்களக் கோலம்: நிலைவாசலில் மாவிலைத் தோரணம் கட்டி, செம்மண் கரையிட்ட தாமரை மாக்கோலமிட்டு, தாமரை மற்றும் மல்லிகை மலர்களால் இறைப் படங்களை அலங்கரியுங்கள்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: இனிப்பு அதிரசம், சுக்கு வெல்லம் கலந்த தீபாவளி லேகியம் மற்றும் சர்க்கரைப் பொங்கல் நெய்வேத்தியம் படைத்து, அரக்குச் சிவப்பு அல்லது பொன் மஞ்சள் பட்டு/பருத்திப் புடவை அணிந்து பெரியோர்களின் நல்லாசியைப் பெறுங்கள்.",
        ]

    if d_str == "2026-11-09":
        return [
            "ஐப்பசி அமாவாசை மற்றும் லட்சுமி குபேர பூஜை: முன்னோர்களை மனதார நினைத்து எள் தீர்த்தம் விடுத்து ஆசி பெற்ற பின், மாலை நேரத்தில் பூஜையறையில் பசு நெய் மற்றும் இலுப்பெண்ணெய் தீபம் ஏற்றி லட்சுமி குபேர வழிபாடு செய்யுங்கள்.",
            "மலர் மற்றும் ஐஸ்வர்யக் கோலம்: பூஜை மனையில் அரிசி மாவால் அஷ்டதளத் தாமரைக் கோலமிட்டு, வெண் தாமரை, மல்லிகை மற்றும் வில்வ தளங்களால் அர்ச்சனை செய்வது தன தான்ய விருத்தியைத் தரும்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: அவல் பாயசம், சர்க்கரைப் பொங்கல் மற்றும் மாதுளை முத்துக்கள் நெய்வேத்தியம் செய்து, வெண்மை அல்லது இளம்பச்சை கரை போட்ட புடவை அணிந்து அபிராமி அந்தாதி பாராயணம் செய்யுங்கள்.",
        ]

    if m_en == "Aippasi" and 0 <= t_idx <= 5:
        sashti_day = t_idx + 1
        neiv_by_day = [
            "சர்க்கரைப் பொங்கல் மற்றும் செவ்வாழைப் பழம்",
            "எலுமிச்சை சாதம் மற்றும் பாசிப்பருப்பு பாயசம்",
            "பால் பாயசம் மற்றும் தேன் கலந்த தினை மாவு",
            "கற்கண்டு சாதம் மற்றும் கொண்டைக்கடலை சுண்டல்",
            "தயிர் சாதம் மற்றும் பஞ்சாமிர்தம்",
            "சூரசம்ஹார வெற்றி நெய்வேத்தியமாகச் சர்க்கரைப் பொங்கல், தினை மாவு மற்றும் ஆறு வகைப் பழங்கள்",
        ][sashti_day - 1]
        return [
            f"கந்த சஷ்டிப் பெருவிழா (நாள் {sashti_day}) தீப வழிபாடு: முருகப்பெருமானின் அருள் வேண்டி காலை மற்றும் மாலை வேளைகளில் ஆறு அகல் விளக்குகளில் தூய பசு நெய் தீபம் ஏற்றி கந்த சஷ்டி கவசம் பாராயணம் செய்யுங்கள்.",
            "மலர் மற்றும் சரவணபவக் கோலம்: பூஜையறையில் அரிசி மாவால் அறுகோண சட்கோணக் கோலமிட்டு, செவ்வரளி, செம்பருத்தி மற்றும் மரிக்கொழுந்து மலர்களால் வேலவனை அலங்கரியுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: இன்று {neiv_by_day} நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து வழிபடுவது பிள்ளைகளின் கல்வி மற்றும் ஆரோக்கியத்திற்குச் சிறந்த கவசமாகும்.",
        ]

    if d_str == "2026-11-17":
        return [
            "கார்த்திகை மாதப் பிறப்பு (விருச்சிக சங்கராந்தி) தீப வழிபாடு: புண்ணிய கார்த்திகை மாதத்தின் முதல் நாளான இன்று அதிகாலையில் நிலைவாசல் இருபுறமும் அகல் விளக்குகளில் நல்லெண்ணெய் அல்லது பசு நெய் தீபம் ஏற்றித் தீப லட்சுமியை வரவேற்று வழிபடுங்கள்.",
            "மலர் மற்றும் தீப வரிசைக் கோலம்: வாசலில் பச்சரிசி மாவால் தீப வடிவ மாக்கோலமிட்டு, செவ்வரளி மற்றும் சாமந்தி மலர்களால் முருகப்பெருமானையும் அம்பிகையையும் அலங்கரியுங்கள்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: பாசிப்பருப்பு பாயசம் அல்லது சர்க்கரைப் பொங்கல் நெய்வேத்தியம் படைத்து, அரக்குச் சிவப்பு அல்லது மஞ்சள் வண்ணப் புடவை அணிந்து குலதெய்வத்தை மனதாரப் பிரார்த்தியுங்கள்.",
        ]

    if d_str == "2026-11-24":
        return [
            "திருக்கார்த்திகை மகா தீபப் பெருவிழா: மாலை பிரதோஷ வேளையைத் தொடர்ந்து மாலை 06:00 மணிக்குத் திருவண்ணாமலை அண்ணாமலையாரை மனதில் தியானித்து, பூஜையறை, சமையலறை, துளசி மாடம் மற்றும் வாசல் எங்கும் மண் அகல் விளக்குகளில் நல்லெண்ணெய் மற்றும் நெய் தீபங்களை வரிசையாக ஏற்றுங்கள்.",
            "மலர் மற்றும் மகா தீபக் கோலம்: நிலைப்படிக்கு மஞ்சள் குங்குமம் இட்டு, மாவிலைத் தோரணம் கட்டி, தாமரை மற்றும் நட்சத்திர மாக்கோலத்தின் நடுவே பஞ்சமுக குத்துவிளக்கேற்றி செந்தாமரை, மல்லிகை மலர்களால் அலங்கரியுங்கள்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: நெல் பொரி உருண்டை, அவல் பொரி, வெல்ல அப்பம் மற்றும் பனை ஓலைக் கொழுக்கட்டை நெய்வேத்தியம் படைத்து, செம்பவளம் அல்லது பொன் மஞ்சள் புடவை அணிந்து குடும்பத்தோடு 'அண்ணாமலையானுக்கு அரோகரா' எனப் போற்றி வழிபடுங்கள்.",
        ]

    if d_str == "2026-12-16":
        return [
            "மார்கழி மாதப் பிறப்பு (தனுர் மாதத் தொடக்கம்) மற்றும் திருப்பாவை வழிபாடு: தேவர்களின் பிரம்ம முகூர்த்த மாதமான மார்கழியின் முதல் நாளில் வைகறைப் பொழுதில் நீராடி, நிலைவாசலிலும் பூஜையறையிலும் பசு நெய் மற்றும் நல்லெண்ணெய் அகல் தீபம் ஏற்றி 'மார்கழித் திங்கள் மதிநிறைந்த நன்னாளால்' பாசுரம் பாடுங்கள்.",
            "மார்கழி வண்ணக் கோலம் மற்றும் பூசணிப்பூ: வாசல் தெளித்துப் பச்சரிசி மாவால் பெரிய ரதக் கோலமிட்டு, அதன் நடுவே பசுஞ்சாணப் பிள்ளையார் வைத்து மஞ்சள் பூசணிப்பூ மற்றும் துளசி தளத்தால் அலங்கரியுங்கள்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: மிளகு, சீரகம், நெய் மணக்கும் வெண்பொங்கல் மற்றும் சர்க்கரைப் பொங்கல் நெய்வேத்தியம் படைத்து, மரகதப் பச்சை அல்லது மஞ்சள் வண்ணப் புடவை அணிந்து ஆண்டாள் மற்றும் பெருமாளை வழிபடுங்கள்.",
        ]

    if d_str in ("2026-12-20", "2026-12-21") and (t_idx == 10 or d_str == "2026-12-20"):
        return [
            "மார்கழி வைகுண்ட ஏகாதசி விரதம் மற்றும் நெய் தீபம்: பரமபத வாசல் திறக்கும் புண்ணிய ஏகாதசித் திருநாளில் பூஜையறையில் இருபுறமும் பசு நெய் தீபம் ஏற்றி, விஷ்ணு சஹஸ்ரநாமம் மற்றும் திருப்பாவை பாசுரங்களைப் பாராயணம் செய்யுங்கள்.",
            "துளசி மாலை மற்றும் சங்கு சக்கர மாக்கோலம்: வாசலில் சங்கு சக்கரத் தாமரை மாக்கோலமிட்டு, பெருமாளுக்கு நறுமணத் துளசி மாலையும் செந்தாமரை மலர்களும் சாற்றி வழிபடுங்கள்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: துளசி தீர்த்தம், வெல்ல அவல் மற்றும் பழங்கள் நெய்வேத்தியம் படைத்து (மறுநாள் துவாதசியில் நெல்லிக்காய், அகத்திக்கீரை சேர்த்துப் பாரணை செய்து), பொன் மஞ்சள் அல்லது இளஞ்சிவப்புப் புடவை அணிந்து மகாலட்சுமி சமேத நாராயணரை வணங்குங்கள்.",
        ]

    if m_en == "Margazhi" and n_idx == 5:  # Arudra Darisanam (Thiruvathirai)
        return [
            "மார்கழித் திருவாதிரை ஆருத்ரா தரிசன வழிபாடு: தில்லை நடராஜப் பெருமானின் ஆனந்தத் தாண்டவ நன்னாளில் அதிகாலையில் பசு நெய் மற்றும் இலுப்பெண்ணெய் தீபம் ஏற்றித் திருவெம்பாவை மற்றும் திருப்பள்ளியெழுச்சி பாராயணம் செய்யுங்கள்.",
            "வில்வ மாலை மற்றும் திருவாதிரைக் கோலம்: வாசலில் பெரிய அரிசி மாக்கோலமிட்டுப் பூசணிப்பூ வைத்து, சிவபெருமானுக்கும் அம்பிகைக்கும் வில்வ இலைகள் மற்றும் வெண் தாமரை மலர்களால் அர்ச்சனை செய்யுங்கள்.",
            "திருவாதிரைக் களி நெய்வேத்தியம் மற்றும் மங்கள ஆடை: ஏலக்காய், நெய் மணக்கும் பாரம்பரியத் திருவாதிரைக் களியும் ஏழு கறி கூட்டும் நெய்வேத்தியம் படைத்து, பொன் மஞ்சள் அல்லது சந்தன வண்ணப் புடவை அணிந்து மாங்கல்ய பலம் வேண்டி வழிபடுங்கள்.",
        ]

    # Karthigai Somavaram (Mondays in Karthigai: Nov 23, Nov 30, Dec 07, Dec 14)
    if m_en == "Karthigai" and wd == 0:
        extra_note = "மாத சிவராத்திரியும் இணைந்து வருவதால் " if t_idx == 28 else ""
        return [
            f"கார்த்திகை சோமவாரச் சிறப்பு சிவ வழிபாடு: {extra_note}திங்கட்கிழமை மாலை வேளையில் வில்வ இலையால் சிவபெருமானை அர்ச்சித்து, பூஜையறையில் பசு நெய் மற்றும் இலுப்பெண்ணெய் தீபம் ஏற்றி 'ஓம் நமசிவாய' பஞ்சாட்சரம் ஜபியுங்கள்.",
            "மலர் மற்றும் வலம்புரிச் சங்குக் கோலம்: பூஜை மனையில் பச்சரிசி மாவால் வலம்புரிச் சங்கு வடிவக் கோலமிட்டு, வெண் மல்லிகை, தும்பை மற்றும் வில்வ தளங்களால் அலங்கரியுங்கள்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: பால் பாயசம் அல்லது கற்கண்டு சாதம் நெய்வேத்தியம் படைத்து, தூய வெண்மை அல்லது சந்தனக் கரை போட்ட புடவை அணிந்து வழிபடுவது குடும்பத்தில் மன அமைதியையும் ஆரோக்கியத்தையும் நிலைநிறுத்தும்.",
        ]

    # Pradosham (Trayodashi morning or evening: Nov 22, Dec 06, Dec 22)
    if t_eve_idx in (12, 27) or t_idx in (12, 27):
        margazhi_add = " மார்கழிப் பாவை நோன்புடன் இணைந்த " if m_en == "Margazhi" else " "
        return [
            f"{margazhi_add.strip()}பிரதோஷ நந்தி வழிபாடு: மாலை 04:30 முதல் 06:00 மணி வரையிலான பிரதோஷ புண்ணிய வேளையில் வீட்டில் பசு நெய் தீபம் ஏற்றி, நந்தி பகவானையும் சிவபெருமானையும் மனதாரத் தியானித்துச் சிவபுராணம் பாராயணம் செய்யுங்கள்.",
            "அருகம்புல், வில்வம் மற்றும் நந்திக் கோலம்: பூஜையறையில் சுத்தமான அரிசி மாக்கோலமிட்டு, சிவபெருமானுக்கு வில்வ தளமும் நந்தி தேவருக்கு அருகம்புல் மாலையும் செவ்வரளி மலர்களும் சாற்றி வழிபடுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: ஊறவைத்த பச்சரிசி வெல்லக் கலவை அல்லது சர்க்கரைப் பொங்கல் நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து வழிபடுவது கடன் மற்றும் தோஷத் தடைகளை நீக்கும்.",
        ]

    # Sankatahara Chaturthi (t_idx == 18 or t_eve_idx == 18: Nov 27, Dec 27)
    if t_idx == 18 or t_eve_idx == 18:
        return [
            "சங்கடஹர சதுர்த்தி விநாயகர் வழிபாடு: துன்பங்களைப் போக்கும் சதுர்த்தி மாலை சந்திரோதய வேளையில் (மாலை 06:30 மணிக்கு மேல்) விநாயகப் பெருமானுக்கு நல்லெண்ணெய் மற்றும் நெய் தீபம் ஏற்றி விநாயகர் அகவல் பாராயணம் செய்யுங்கள்.",
            "அருகம்புல் மாலை மற்றும் மோதகக் கோலம்: பூஜை மனையில் அரிசி மாவால் தாமரைக் கோலமிட்டு, விநாயகருக்குப் பசுமையான அருகம்புல் மாலை, எருக்கம்பூ மற்றும் செம்பருத்தி மலர்கள் சாற்றுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: தேங்காய் பூரண மோதகம் அல்லது வெல்லக் கொழுக்கட்டை நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து வழிபட்டால் குடும்பத்தில் உள்ள தடைகள் யாவும் பனிபோல் விலகும்.",
        ]

    # Ekadashi (Nov 20, Dec 04)
    if t_idx in (10, 25):
        return [
            f"{ctx['paksha_ta']} ஏகாதசிப் பெருமாள் வழிபாடு: மகாவிஷ்ணுவிற்கும் மகாலட்சுமித் தாயாருக்கும் உகந்த ஏகாதசி நாளில் பூஜையறையில் இரு நெய் தீபங்கள் ஏற்றி விஷ்ணு சஹஸ்ரநாமம் அல்லது நாராயண நாமம் பாராயணம் செய்யுங்கள்.",
            "துளசி தளம் மற்றும் பத்மக் கோலம்: வாசலில் பச்சரிசி மாவால் அஷ்டதளப் பத்மக் கோலமிட்டு, பெருமாளுக்கு நறுமணத் துளசி மாலையும் தாமரை மலர்களும் சமர்ப்பியுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: வெல்ல அவல், பால் மற்றும் பழங்கள் நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து வழிபடுவது இல்லத்தில் நிலைத்த தன தான்ய சுபிட்சத்தை அருளும்.",
        ]

    # Pournami (Full Moon: e.g. Dec 23 evening Pournami)
    if t_idx == 14 or t_eve_idx == 14:
        return [
            "பௌர்ணமித் திருவிளக்கு வழிபாடு: முழு நிலவு ஒளிரும் பௌர்ணமி மாலை வேளையில் வீட்டின் காமாட்சி விளக்கு மற்றும் ஐந்து முகக் குத்துவிளக்கில் தூய பசு நெய் தீபம் ஏற்றி லலிதா சஹஸ்ரநாமம் அல்லது அபிராமி அந்தாதி பாராயணம் செய்யுங்கள்.",
            "மலர் மற்றும் பௌர்ணமித் தாமரைக் கோலம்: நிலைவாசலில் செம்மண் கரையிட்ட முழுமதித் தாமரை மாக்கோலமிட்டு, குங்கும அர்ச்சனையுடன் மல்லிகை மற்றும் செந்தாமரை மலர்களால் அம்பிகையை அலங்கரியுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: சர்க்கரைப் பொங்கல் அல்லது பால் பாயசம் நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து வழிபடுவது குடும்ப ஒற்றுமையையும் சுமங்கலி பாக்கியத்தையும் பெருக்கும்.",
        ]

    # Amavasai (Dec 08)
    if t_idx == 29 or t_eve_idx == 29:
        return [
            "கார்த்திகை அமாவாசை முன்னோர் மற்றும் அம்பிகை வழிபாடு: பகலில் முன்னோர்களுக்கு எள் தீர்த்தம் மற்றும் படையல் இட்டு நன்றியுடன் வணங்கி, மாலையில் வீட்டில் நல்லெண்ணெய் மற்றும் நெய் தீபம் ஏற்றி அபிராமி அம்மனை வழிபடுங்கள்.",
            "மலர் மற்றும் சுத்த மாக்கோலம்: வீட்டைத் தூய்மைப்படுத்தி மஞ்சள் நீர் தெளித்து, மாலை வேளையில் அரிசி மாக்கோலமிட்டு மல்லிகை மற்றும் செவ்வரளி மலர்களால் குலதெய்வப் படத்தை அலங்கரியுங்கள்.",
            "நெய்வேத்தியம் மற்றும் மங்கள ஆடை: பகலில் வாழைக்காய், பிரண்டை சேர்த்த சாத்வீக உணவும் காகத்திற்கு அன்னமும் இட்டு, மாலையில் பால் பாயசம் நெய்வேத்தியம் செய்து மஞ்சள் அல்லது அரக்கு நிறப் புடவை அணிந்து வழிபடுங்கள்.",
        ]

    # Theypirai Ashtami (Kalabhairava Ashtami: Dec 01, Dec 31)
    if t_idx == 22:
        year_end = " ஆண்டின் நிறைவு நாளான இன்று" if d_str == "2026-12-31" else ""
        return [
            f"தேய்பிறை அஷ்டமி காலபைரவர் வழிபாடு:{year_end} இராகு கால வேளையில் ({ctx['rahu_kalam_ta']}) பூஜையறையில் மிளகு முடிச்சு இட்ட நல்லெண்ணெய் அகல் தீபம் அல்லது நெய் தீபம் ஏற்றி காலபைரவரையும் விநாயகரையும் பிரார்த்தியுங்கள்.",
            "மலர் மற்றும் பாதுகாக்கும் கோலம்: நிலைவாசலில் மஞ்சள் நீர் தெளித்து அரிசி மாக்கோலமிட்டு, செவ்வரளி மற்றும் வில்வ தளங்களால் இறைவனை அலங்கரியுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: மிளகு வடை அல்லது வெல்லம் கலந்த அவல் நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து வழிபடுவது வீண் விரயங்களைத் தடுத்துச் சேமிப்பைக் காக்கும்.",
        ]

    # Sashti / Krittika Nakshatra days (Nov 29, Dec 15, Dec 29)
    if t_idx in (5, 20) or n_idx == 2:
        return [
            "மாத சஷ்டி முருகப்பெருமான் வழிபாடு: சஷ்டித் திதி நன்னாளில் காலை மற்றும் மாலை வேளைகளில் ஆறு நெய் அகல் தீபங்கள் ஏற்றி கந்த குரு கவசம் அல்லது திருப்புகழ் பாராயணம் செய்யுங்கள்.",
            "மலர் மற்றும் வேல் மாக்கோலம்: பூஜையறையில் அரிசி மாவால் வேல் மற்றும் மயில் கோலமிட்டு, செவ்வரளி, செம்பருத்தி மற்றும் பன்னீர் ரோஜா மலர்களால் கந்தனை அலங்கரியுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: சர்க்கரைப் பொங்கல் அல்லது தேன் கலந்த பால் பழம் நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து வழிபடுவது குழந்தைகளின் நலனுக்கும் குடும்ப உயர்வுக்கும் துணை நிற்கும்.",
        ]

    # Margazhi Sacred Dawn Days (Dec 17..Dec 30 general Margazhi days)
    if m_en == "Margazhi":
        extra_moola = " (இன்று மார்கழி மூல நட்சத்திர அனுமன் ஜெயந்திச் சிறப்பும் இணைந்துள்ளது; வெற்றிலை மாலை அல்லது வெண்ணெய் சாற்றி ஸ்ரீராம ஜெயம் எழுதுவது இரட்டிப்புப் பலன் தரும்)" if n_idx == 18 else ""
        return [
            f"மார்கழி {tamil_day}-ஆம் நாள் பாவை நோன்பு மற்றும் வைகறை தீபம்: பிரம்ம முகூர்த்தத்தில் நீராடி நிலைவாசல் இருபுறமும் நல்லெண்ணெய் அகல் விளக்கும், பூஜையறையில் பசு நெய் தீபமும் ஏற்றித் திருப்பாவை மற்றும் திருவெம்பாவை பாசுரங்களைப் பாடுங்கள்{extra_moola}.",
            f"மார்கழிக் கோலம் மற்றும் மலர் வழிபாடு: வாசலில் பச்சரிசி மாவால் அகன்ற வண்ணக் கோலமிட்டு நடுவே சாணப் பிள்ளையார் மற்றும் மஞ்சள் பூசணிப்பூ வைத்து, பூஜையில் {wd_ext['flower_kolam'].split('மற்றும்')[0].strip()} சாற்றி வழிபடுங்கள்.",
            f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: சூடான வெண்பொங்கல் அல்லது {wd_ext['neivedyam']} நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து {temple_ta or 'அருகிலுள்ள பெருமாள் அல்லது சிவன் ஆலயத்தை'} மனதாரத் தியானித்து வழிபடுங்கள்.",
        ]

    # General Auspicious Weekday + Nakshatra + Month Observance
    temple_clause = f" ({temple_ta} தரிசனம் அல்லது மனதாரத் தியானம் சிறப்பு)" if temple_ta else ""
    return [
        f"{ctx['m_ta']} மாத {ctx['wd_ta']} தீப வழிபாடு: காலை நல்ல நேரத்தில் பூஜையறையைத் தூய்மைப்படுத்தி {wd_ext['lamp_oil']} ஏற்றி குலதெய்வத்தையும் இஷ்ட தெய்வத்தையும் வழிபடுங்கள்{temple_clause}.",
        f"மலர் அலங்காரம் மற்றும் வாசல் கோலம்: நிலைப்படிக்கு மஞ்சள் குங்குமம் இட்டு, {wd_ext['flower_kolam']} அமைத்து இல்லத்தில் நேர்மறை அதிர்வுகளை நிறையச் செய்யுங்கள்.",
        f"நெய்வேத்தியம் மற்றும் மங்கள ஆடை: இன்று எளிய முறையில் {wd_ext['neivedyam']} நெய்வேத்தியம் படைத்து, மகளிர் {wd_ext['saree_color']} அணிந்து இல்லறப் பணிகளைத் தொடங்குவது மன நிறைவையும் சுபிட்சத்தையும் தரும்.",
    ]


# 12-House Transit Base Templates for Women & Family (1..12), dynamically enriched with Weekday Lord & Nakshatra Lord
HOUSE_PREDICTIONS_TA = {
    1: (
        "ராசிச் சந்திரனால் முகப் பொலிவும் தன்னம்பிக்கையும் கூடும்; பெரியோர் ஆதரவும் ஆடை, ஆபரணச் சேர்க்கையும் மகிழ்ச்சி தரும்",
        "குலதெய்வ வழிபாடு",
    ),
    2: (
        "தன ஸ்தானச் சந்திரனால் இனிய சொல்லால் குடும்ப ஒற்றுமை நிறையும்; சிறு சேமிப்பும் பிள்ளைகளின் கல்வி உயர்வும் கைகூடும்",
        "மகாலட்சுமி தியானம்",
    ),
    3: (
        "தைரிய ஸ்தான சஞ்சாரத்தால் எடுத்த காரியங்களில் வெற்றி கிட்டும்; பணிபுரியும் மகளிருக்குப் பாராட்டும் நற்செய்தியும் வரும்",
        "முருகன் வழிபாடு",
    ),
    4: (
        "சுக ஸ்தானச் சந்திரனால் இல்லப் பராமரிப்பில் மனநிறைவும் தாயார் நலனும் மேம்படும்; வீட்டுக்குப் புதுப் பொருள் சேரும்",
        "அம்பிகை தீபம்",
    ),
    5: (
        "பூர்வ புண்ணியச் சந்திரனால் பிள்ளைகள் வழியில் பெருமையும் நற்செய்தியும் சேரும்; ஆன்மீகச் சிந்தனை மனதிற்கு உற்சாகம் தரும்",
        "விநாயகர் வழிபாடு",
    ),
    6: (
        "ஆறாம் இடச் சந்திரனால் பழைய கடன் சுமை குறையும்; பணியில் திறமை பளிச்சிடும் என்றாலும் உணவிலும் ஆரோக்கியத்திலும் கவனம் தேவை",
        "துர்க்கை வழிபாடு",
    ),
    7: (
        "களத்திர ஸ்தானச் சந்திரனால் தம்பதியர் ஒற்றுமையும் அன்பும் கூடும்; குடும்பத்தோடு ஆலய தரிசனம் அல்லது சுப நிகழ்வு அமையும்",
        "சிவசக்தி வழிபாடு",
    ),
    8: (
        "இன்று சந்திராஷ்டமம் என்பதால் புதிய முயற்சிகளில் நிதானமும் அமைதியும் தேவை; இறை வழிபாடு மனத் தெளிவைத் தரும்",
        "சிவ நாம ஜபம்",
    ),
    9: (
        "பாக்கிய ஸ்தானச் சந்திரனால் பெரியோர் நல்லாசியும் பிரார்த்தனை நிறைவேற்றமும் கிட்டும்; பொன், பொருள் சேமிப்பு உயரும்",
        "குரு தியானம்",
    ),
    10: (
        "கர்ம ஸ்தானச் சந்திரனால் இல்லத்திலும் பணியிடத்திலும் தனி மதிப்பும் பணி உயர்வும் உண்டாகும்; கடமைகள் நேர்த்தியாக முடியும்",
        "பெருமாள் வழிபாடு",
    ),
    11: (
        "லாப ஸ்தானச் சந்திரனால் எதிர்பார்த்த தன வரவும் சேமிப்பும் தடையின்றிக் கிட்டும்; சுபகாரியப் பேச்சும் நகைச் சேர்க்கையும் ஈடேறும்",
        "லட்சுமி நெய் தீபம்",
    ),
    12: (
        "விரய ஸ்தானச் சந்திரனால் சுபச் செலவுகளும் விருந்தினர் உபசரிப்பும் அமையும்; போதிய ஓய்வுடன் வரவு செலவில் நிதானம் காக்கவும்",
        "ஆஞ்சநேயர் தியானம்",
    ),
}

LUCKY_COLORS_BY_RASI_HOUSE = [
    "பொன் மஞ்சள்", "தூய வெண்மை", "மரகதப் பச்சை", "இளஞ்சிவப்பு",
    "சந்தன நிறம்", "செம்பவளம்", "மயில் நீலம்", "இளமஞ்சள்",
    "தாமரை ரோஸ்", "கிளிப்பச்சை", "வெண்ணெய் நிறம்", "குங்குமச் சிவப்பு",
]

LORD_FLAVOR_TA = {
    "சூரியன்": "தன்னம்பிக்கையுடன்",
    "சந்திரன்": "இனிய மனநிலையுடன்",
    "செவ்வாய்": "சுறுசுறுப்புடன்",
    "புதன்": "சாதுர்யமான பேச்சால்",
    "குரு": "நல்லறிவு மற்றும் பெரியோர் ஆசியால்",
    "சுக்கிரன்": "மங்களகரமான சூழலில்",
    "சனி": "பொறுமையான உழைப்பால்",
    "ராகு": "தெளிவான திட்டமிடலால்",
    "கேது": "ஆன்மீகத் தெளிவுடன்",
}

# Curated list of 54 completely unique, authentic Tamil home Vastu & positive household Jyotisha remedies (indices 0..53)
FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA = [
    # 0..8 (Nov 08 - Nov 16)
    "சமையலறை உப்பு ஜாடி பராமரிப்பு: மகாலட்சுமியின் அம்சமான கல் உப்பை எப்போதும் பீங்கான் அல்லது கண்ணாடி ஜாடியில் (இரும்பு, எவர்சில்வர் தவிர்த்து) குறையாமல் நிரப்பி வைப்பது இல்லத்தில் தன ஆகர்ஷணத்தையும் நேர்மறை ஆற்றலையும் நிலைநிறுத்தும்.",
    "நிலைப்படி மஞ்சள் குங்குமம்: வீட்டின் பிரதான நிலைவாசற்படியைத் தூய நீரால் துடைத்து, வாரந்தோறும் சந்தனம், மஞ்சள் மற்றும் குங்குமப் பொட்டு வைத்து வணங்குவது திருமகள் வாசத்தை உறுதி செய்யும்.",
    "வடகிழக்கு ஈசான்ய மூலைத் தூய்மை: வீட்டின் வடகிழக்குப் பகுதியான ஈசான்ய மூலையில் கனமான பொருட்களையோ பழைய குப்பைகளையோ சேர்க்காமல், தூய்மையாகவும் காற்றோட்டமாகவும் வைத்திருப்பது குடும்பத்தில் மனத் தெளிவையும் கல்வி வளர்ச்சியையும் தரும்.",
    "சமையலறை அக்னி மூலை ஒழுங்கு: தென்கிழக்கு அக்னி மூலையில் கிழக்கு நோக்கி நின்று சமைப்பது மகளிரின் ஆரோக்கியத்திற்கும் குடும்ப உறுப்பினர்களின் செரிமான நலத்திற்கும் மிகச் சிறந்த வாஸ்து விதியாகும்.",
    "பீரோ வைக்கும் சுப திசை: பணம் மற்றும் நகைகள் வைக்கும் பீரோவைத் தென்மேற்கு (கன்னி மூலை) அறையில் வைத்து, அதன் கதவு வடக்கு (குபேர திசை) அல்லது கிழக்கு நோக்கித் திறக்கும்படி அமைத்தால் வீண் விரயம் குறைந்து சேமிப்பு பெருகும்.",
    "அஞ்சறைப்பெட்டி தான்ய லட்சுமி குறிப்பு: சமையலறை அஞ்சறைப்பெட்டியில் மஞ்சள், சீரகம், வெந்தயம், கடுகு ஆகியவை எப்போதும் காலியாகாமல் பார்த்துக் கொள்வதுடன், அதில் இரண்டு ஏலக்காய் மற்றும் ஒரு சிறு துண்டு விரலி மஞ்சள் போட்டு வைப்பது அன்னபூரணி அருளைப் பெருக்கும்.",
    "துளசி மாடம் பராமரிப்பு: வீட்டின் கிழக்கு அல்லது வடகிழக்குப் பகுதியில் துளசிச் செடியை வளர்த்து, காலையில் நீரூற்றி மாலையில் ஒரு மண் அகல் விளக்கு ஏற்றி வருவது இல்லத்தில் உள்ள எதிர்மறை அதிர்வுகளை நீக்கி ஆரோக்கியம் தரும்.",
    "மாலை நேர சங்கு மற்றும் மணி ஒலி: மாலை தீபம் ஏற்றும்போது பூஜை மணியை மென்மையாக ஒலித்து தூபம் காட்டுவது, வீட்டின் மூலை முடுக்குகளில் தேங்கியுள்ள மந்தத் தன்மையை அகற்றித் தெய்வீக அமைதியை உருவாக்கும்.",
    "கல் உப்பு நீரால் தரை துடைத்தல்: வாரத்திற்கு ஒருமுறை (வியாழன் மற்றும் வெள்ளி தவிர மற்ற நாட்களில்) தண்ணீரில் ஒரு கைப்பிடி கல் உப்பு மற்றும் சிறிது மஞ்சள் தூள் சேர்த்து வீட்டைத் துடைப்பது திருஷ்டி மற்றும் சோர்வை நீக்கும்.",
    # 9..18 (Nov 17 - Nov 26)
    "காமாட்சி விளக்கு ஏற்றும் முறை: பூஜையறையில் காமாட்சி அம்மன் விளக்கில் பருத்திப் பஞ்சுத் திரியிட்டுப் பசு நெய் அல்லது நல்லெண்ணெய் ஊற்றி கிழக்கு அல்லது வடக்கு முகமாகச் சுடர் விடச் செய்வது சகல மங்களங்களையும் தரும்.",
    "அரிசிப் பாத்திரம் குறையாமல் காத்தல்: வீட்டில் சமைக்கும் அரிசி டப்பா அல்லது பானை அடியோடு காலியாகும் முன் புதிய அரிசியைச் சேர்த்து நிரப்புவதும், அதில் ஒரு வெள்ளி நாணயம் அல்லது விரலி மஞ்சள் இட்டு வைப்பதும் அன்ன தரித்திரம் அணுகாமல் காக்கும்.",
    "இரவில் சமையலறைப் பாத்திரச் சுத்தம்: இரவு உறங்கும் முன் சமையல் மேடையைத் துடைத்து, எச்சில் பாத்திரங்களைச் சிங்க்கில் சேர்த்து வைக்காமல் கழுவி வைப்பது ஜோதிட ரீதியாகச் சுக்கிர பலத்தையும் குடும்பச் சுபிட்சத்தையும் உயர்த்தும்.",
    "பிரதான வாசலில் வெளிச்சம்: மாலை 06:00 மணிக்குப் பிறகு வீட்டின் முன்வாசல் எப்போதும் பிரகாசமான வெளிச்சத்துடன் இருக்குமாறு விளக்குப் போடுவது நேர்மறை சக்திகளையும் நற்செய்திகளையும் இல்லத்திற்குள் ஈர்க்கும்.",
    "கண்ணாடி மாட்டும் வாஸ்து திசை: வீட்டில் முகம் பார்க்கும் கண்ணாடியை வடக்கு அல்லது கிழக்குச் சுவரில் மாட்டுவது சிறப்பு; படுக்கைக்கு நேர் எதிரே கண்ணாடி இல்லாமல் பார்த்துக் கொள்வது ஆழ்ந்த நிம்மதியான உறக்கத்தைத் தரும்.",
    "பூஜையறை மலர் பராமரிப்பு: முதல் நாள் பூஜையில் சாற்றிய வாடிய பூக்களை மறுநாள் காலையில் அகற்றிச் செடிகளின் வேர்ப்பகுதியில் சேர்த்துவிட்டு, புதிய மலர்களால் இறைவனை அலங்கரிப்பது சுக்கிரன் மற்றும் புதன் அருளைப் பெற்றுத் தரும்.",
    "தண்ணீர்க் குடம் வைக்கும் இடம்: குடிநீர்ப் பானை அல்லது சுத்திகரிப்புக் கருவியைச் சமையலறையின் வடகிழக்குப் பகுதியில் வைத்து, தினமும் காலையில் தூய நீர் நிரப்புவது சந்திர பலத்தையும் மன அமைதியையும் வளர்க்கும்.",
    "காலணிகள் வைக்கும் ஒழுங்கு: நிலைவாசலுக்கு நேர் எதிரேயோ பூஜையறைச் சுவரை ஒட்டியோ காலணிகளைச் சிதற விடாமல், மேற்கு அல்லது தெற்குப் பகுதி அலமாரியில் வரிசையாக அடுக்கி வைப்பது சனி தோஷத் தடைகளைக் குறைக்கும்.",
    "பச்சரிசி மாக்கோல தர்மம்: வாசலில் சுண்ணாம்புப் பொடிக்குப் பதிலாகப் பச்சரிசி மாவால் கோலமிடுவது எறும்பு, சிறு குருவிகளுக்கு உணவளிக்கும் அன்னதானப் புண்ணியமாகி நவக்கிரக நன்மைகளைப் பெற்றுத் தரும்.",
    "பூஜையில் வெற்றிலை பாக்கு வைக்கும் முறை: இறைவனுக்குத் தாம்பூலம் வைக்கும்போது வெற்றிலையின் காம்புப் பகுதி நம்மையும் நுனிப்பகுதி இறைவனையும் நோக்கி இருக்குமாறு இரட்டைப் படை வெற்றிலை வைப்பது சுப பலன்களை இரட்டிப்பாக்கும்.",
    # 19..28 (Nov 27 - Dec 06)
    "கற்பூரம் மற்றும் பச்சைக் கற்பூர மணம்: பூஜை நீரில் ஒரு சிட்டிகை பச்சைக் கற்பூரம் மற்றும் ஏலக்காய்த் தூள் சேர்த்துப் பூஜைக்குப் பின் வீட்டில் தெளிப்பது மன அழுத்தத்தைக் குறைத்து மகாலட்சுமி கடாட்சத்தை நிலைக்கச் செய்யும்.",
    "தென்மேற்கு கன்னி மூலை வலிமை: குடும்பத் தலைவர் மற்றும் தலைவியின் படுக்கையறை தென்மேற்கு திசையில் அமைவதும், தெற்கு நோக்கித் தலை வைத்து உறங்குவதும் ஆரோக்கியத்தையும் நிதானமான முடிவெடுக்கும் திறனையும் தரும்.",
    "ஒட்டடை மற்றும் பழுதான பொருட்கள் நீக்கம்: மாதந்தோறும் அமாவாசை அல்லது சனிக்கிழமைகளில் வீட்டின் மூலைகளில் உள்ள ஒட்டடைகளையும் ஓடாத கடிகாரங்கள், உடைந்த கண்ணாடிப் பொருட்களையும் அகற்றுவது தடைபட்ட காரியங்களை விரைவுபடுத்தும்.",
    "தீபம் அணைக்கும் மங்கள மரபு: பூஜை முடிந்தபின் விளக்கை வாயால் ஊதி அணைக்காமல், ஒரு பூவின் காம்பினால் திரியைச் சற்றே உள்ளிழுத்துக் குளிர வைப்பது நம் முன்னோர்கள் வகுத்த மங்களகரமான இல்லற மரபாகும்.",
    "செவ்வாய்க்கிழமை மற்றும் வெள்ளிக்கிழமை வரவு செலவு: வெள்ளி மாலை தீபம் ஏற்றிய பிறகு கடன் கொடுப்பதையோ தயிர், உப்பு, ஊசி போன்ற பொருட்களைக் கைமாற்றாக வெளியே தருவதையோ தவிர்ப்பது இல்லத்தின் தன வளத்தைக் காக்கும்.",
    "குழந்தைகள் படிக்கும் திசை: பிள்ளைகள் படிக்கும் மேசையை கிழக்கு அல்லது வடக்கு நோக்கி அமர்ந்து படிக்கும்படி அமைத்து, மேசையைப் புத்தகக் குவியலின்றி நேர்த்தியாக வைப்பது புதன் மற்றும் குரு பலத்தால் நினைவாற்றலைக் கூட்டும்.",
    "மாவிலைத் தோரணத்தின் சிறப்பு: விசேஷ நாட்களில் நிலைவாசலில் ஐந்து அல்லது ஏழு மாவிலைகள் கொண்ட பசுமையான தோரணம் கட்டுவது காற்றைத் தூய்மைப்படுத்துவதுடன் இல்லத்திற்கு மங்கள அதிர்வைத் தரும்.",
    "நெல்லிக்கனி மற்றும் மகாலட்சுமி அருள்: வெள்ளிக்கிழமைகளில் பூஜையில் இரண்டு முழு நெல்லிக்கனிகளை வைத்து வழிபட்டுப் பின் குடும்பத்தினர் உணவில் சேர்த்துக் கொள்வது ஆரோக்கியத்தையும் லட்சுமி கடாட்சத்தையும் ஒருங்கே வழங்கும்.",
    "சமையலில் அன்பான மனநிலை: சமைக்கும்போது கோபம் அல்லது சலிப்பைத் தவிர்த்து, இனிய தேவாரம், திருப்புகழ் அல்லது நாமாவளி கேட்டுக்கொண்டே சமைக்கும் உணவு குடும்பத்தினருக்கு மருந்தாகவும் அமிர்தமாகவும் மாறும்.",
    "குலதெய்வ உண்டியல் பழக்கம்: பூஜையறையில் ஒரு சிறிய மஞ்சள் துணியோ உண்டியலோ வைத்து, மாதந்தோறும் முதல் வருமானத்தில் ஒரு சிறு தொகையைக் குலதெய்வப் பிரார்த்தனையோடு சேர்த்து வருவது குடும்பத்திற்குப் பெரும் கவசமாக அமையும்.",
    # 29..38 (Dec 07 - Dec 16)
    "தண்ணீர்ச் சிக்கனமும் சந்திர பலமும்: வீட்டில் குழாய்களில் சொட்டுச் சொட்டாக நீர் வீணாகாமல் உடனுக்குடன் சரிசெய்வது ஜோதிட ரீதியாகச் சந்திர பலத்தைக் காத்து, தேவையற்ற மருத்துவ மற்றும் விரயச் செலவுகளைத் தடுக்கும்.",
    "சாம்பிராணி மற்றும் குங்கிலிய தூபம்: செவ்வாய் மற்றும் வெள்ளிக்கிழமை மாலைகளில் நாட்டு மருந்துக் கடை வெண்கடுகு, மருதாணி விதை கலந்த சாம்பிராணி தூபம் காட்டுவது வீட்டில் உள்ள எதிர்மறை ஆற்றலை அறவே போக்கும்.",
    "மஞ்சள் கிழங்கு முடிச்சுக் குறிப்பு: பணப் பெட்டி அல்லது நகைப் பெட்டியில் ஒரு சிறிய பச்சைத் துணி அல்லது மஞ்சள் துணியில் இரண்டு விரலி மஞ்சள், சிறிது பச்சைக் கற்பூரம் மற்றும் குங்குமம் முடிந்து வைப்பது சுபச் சேர்க்கையை ஊக்குவிக்கும்.",
    "பறவைகளுக்கு நீர் மற்றும் தானியம்: வீட்டின் மொட்டை மாடி அல்லது பால்கனியில் ஒரு மண் கிண்ணத்தில் சுத்தமான நீரும் சிறிது தினை அல்லது அரிசியும் வைப்பது சனி மற்றும் புதன் கிரகங்களின் நல்லருளைப் பெற்றுத் தரும்.",
    "காலை சூரிய ஒளி வரவேற்பு: சூரிய உதயத்தின்போது வீட்டின் கிழக்குப் பக்க ஜன்னல்களைத் திறந்து வைத்து இளவெயில் உள்ளே பரவச் செய்வது சூரிய பலத்தை அதிகரித்துப் பெண்களின் எலும்பு மற்றும் மன ஆரோக்கியத்தைக் காக்கும்.",
    "பூஜையறை அமரும் ஆசனம்: இறை வழிபாடு மற்றும் ஜபம் செய்யும்போது வெறும் தரையில் அமராமல், பலகை, தர்பைப் பாய் அல்லது தூய பருத்தி/கம்பளி ஆசனத்தில் அமர்ந்து வழிபடுவது நம் உடலின் தியான ஆற்றலைச் சிதறாமல் காக்கும்.",
    "சமையலறையில் அடுப்பு மற்றும் தண்ணீர்த் தொட்டி இடைவெளி: நெருப்புத் தத்துவமான எரிவாயு அடுப்பிற்கும் நீர்த் தத்துவமான பாத்திரம் கழுவும் சிங்க்கிற்கும் இடையே போதிய இடைவெளி அல்லது ஒரு சிறிய மரப் பலகை தடுப்பு வைப்பது குடும்பக் கருத்து வேறுபாடுகளைக் குறைக்கும்.",
    "பசு நெய் தீபத்தின் சுடர் பலன்: கிழக்கு நோக்கித் தீபம் ஏற்றினால் துன்பங்கள் நீங்கும்; மேற்கு நோக்கி ஏற்றினால் கடன் தொல்லை குறையும்; வடக்கு நோக்கி ஏற்றினால் கல்வி மற்றும் செல்வ வளம் பெருகும் (தெற்கு நோக்கி ஏற்றுவதைத் தவிர்க்கவும்).",
    "மருதாணி இடும் மங்களப் பழக்கம்: மகளிர் உள்ளங்கையிலும் நகங்களிலும் இயற்கை மருதாணி இட்டுக் கொள்வது உடல் சூட்டைத் தணிப்பதுடன், ஜோதிட ரீதியாகச் சுக்கிர பலத்தைக் கூட்டி இல்லத்தில் மகிழ்ச்சியை நிறைக்கும்.",
    "மார்கழி அதிகாலை ஓசோன் காற்று: வைகறைப் பொழுதில் வாசல் தெளித்துக் கோலமிடும் பழக்கம் நுரையீரலுக்குத் தூய பிராண வாயுவை அளித்து, நாள் முழுவதும் சோர்வற்ற சுறுசுறுப்பை மகளிருக்கு வழங்குகிறது.",
    # 39..53 (Dec 17 - Dec 31)
    "வெள்ளி விளக்கு மற்றும் செம்புப் பாத்திரச் சுத்தம்: பூஜைக்குப் பயன்படுத்தும் செம்புப் பஞ்சபாத்திரம் மற்றும் பித்தளை விளக்குகளைப் புளி, எலுமிச்சை இட்டுப் பளபளப்பாகத் துலக்கிப் பயன்படுத்துவது செவ்வாய் மற்றும் சுக்கிர அருளை வலுப்படுத்தும்.",
    "படுக்கையறை அமைதி வாஸ்து: படுக்கைக்கு அடியில் பழைய இரும்புப் பொருட்களையோ உடைந்த பெட்டிகளையோ சேர்த்து வைக்காமல் சுத்தமாக வைத்திருப்பது மனக் குழப்பங்களை நீக்கி இனிய உறக்கத்தைத் தரும்.",
    "கோதுமை மற்றும் சூரிய பலம்: ஞாயிற்றுக்கிழமைகளில் உணவில் கோதுமைப் பண்டங்கள் சேர்த்துக் கொள்வதும், தந்தை மற்றும் பெரியோர்களுக்கு நமஸ்காரம் செய்வதும் ஜாதகத்தில் ஆத்மகாரகனான சூரிய பலத்தை உயர்த்தும்.",
    "பால் பொங்கும் மங்கள அறிகுறி: காலையில் அடுப்பில் பால் காய்ச்சும்போது அது தீய்ந்து போகாமல் கவனித்துக் கொள்வதும், புதிய பால் பாக்கெட் வாங்கியதும் முதலில் இறைவனுக்குச் சிறிது நெய்வேத்தியம் செய்வதும் சுபத் தன்மையைக் கூட்டும்.",
    "விருந்தினர் உபசரிப்பு தர்மம்: வீட்டிற்கு வரும் உறவினர்கள் மற்றும் பெரியோர்களுக்கு முதலில் ஒரு குவளை குடிநீர் கொடுத்து இன்முகத்தோடு வரவேற்பது சந்திரன் மற்றும் குரு பகவானின் பரிபூரண ஆசியைப் பெற்றுத் தரும்.",
    "பூஜையறையில் சங்கு வைக்கும் முறை: பூஜை மனையில் வலம்புரிச் சங்கு அல்லது சாதாரண வெண் சங்கை ஒரு சிறிய தட்டில் பச்சரிசி பரப்பி அதன் மேல் வைத்துத் துளசி நீரால் பூஜிப்பது மகாலட்சுமி நித்திய வாசத்திற்கு உகந்தது.",
    "துடைப்பம் வைக்கும் வாஸ்து முறை: வீட்டைப் பெருக்கும் துடைப்பத்தை நிலைவாசலில் நிமிர்த்தி வைக்காமலும் காலில் படாமலும், தென்மேற்கு அல்லது மேற்கு மறைவான பகுதியில் படுக்க வைத்துப் பராமரிப்பது லட்சுமி கடாட்சத்தைக் காக்கும்.",
    "வியாழக்கிழமை குரு வழிபாட்டுக் குறிப்பு: வியாழனன்று மஞ்சள் நிறப் பூக்களால் தட்சிணாமூர்த்தி அல்லது குருமார்களை வணங்கி, கொண்டைக்கடலை சுண்டல் குழந்தைகளுக்கு வழங்குவது குடும்பத்தில் ஞானத்தையும் நன்மதிப்பையும் பெருக்கும்.",
    "பசுமைச் செடி (பணக்கொடி) வளர்ப்பு: வீட்டின் தென்கிழக்கு அல்லது வடக்குப் பகுதியில் சிறிய பசுமைச் செடிகளை வாடாமல் பராமரித்து வளர்ப்பது புதன் கிரகத்தின் நேர்மறை ஆற்றலால் புத்துணர்ச்சியைத் தரும்.",
    "அன்னதானம் மற்றும் ஒரு பிடி அரிசி தர்மம்: தினமும் சமைக்கும் முன் ஒரு கைப்பிடி அரிசியைத் தனியே ஒரு பாத்திரத்தில் எடுத்து வைத்து, மாத இறுதியில் ஏழை எளியோர் அல்லது ஆலய அன்னதானத்திற்கு வழங்குவது தலைமுறை காக்கும் புண்ணியமாகும்.",
    "எலுமிச்சை மற்றும் நீர் திருஷ்டிப் பரிகாரம்: வீட்டின் வரவேற்பறையில் ஒரு கண்ணாடி பௌலில் சுத்தமான நீர் ஊற்றி அதில் இரண்டு புதிய எலுமிச்சைப் பழம் அல்லது பூக்களை மிதக்க விடுவது கண் திருஷ்டியை ஈர்த்து மன அமைதி தரும் (வாரந்தோறும் மாற்றவும்).",
    "நல்லெண்ணெய் தீபமும் சனி பகவான் அருளும்: சனிக்கிழமைகளில் மாற்றுத்திறனாளிகள் அல்லது முதியவர்களுக்குத் தங்களால் இயன்ற உணவு உதவியைச் செய்து, எள் தீபம் ஏற்றுவது ஆயுள் மற்றும் ஆரோக்கிய பலத்தைக் கூட்டும்.",
    "மௌன விரதத்தின் மனோபலம்: வாரத்தில் ஒரு நாள் ஒரு மணி நேரமாவது அலைபேசி மற்றும் வீண் பேச்சைத் தவிர்த்து அமைதியாக இறை நாமத்தை மனதிற்குள் ஜபிப்பது சந்திர பலத்தையும் மன ஒருமைப்பாட்டையும் பன்மடங்கு உயர்த்தும்.",
    "ஆண்டின் நன்றியுணர்வு மற்றும் கணக்கு ஒழுங்கு: வரவு செலவுக் குறிப்பேட்டை மஞ்சள் தொட்டுத் தொடங்கி, குடும்பத்தின் மாதாந்திரச் சேமிப்பை முதலில் ஒதுக்கிப் பின் செலவு செய்யும் பழக்கம் நிரந்தரப் பொருளாதாரப் பாதுகாப்பைத் தரும்.",
    "புதிய தொடக்கத்திற்கான இல்லத் தூய்மை: பழைய கசப்பான நினைவுகளை விடுத்து, வீட்டின் நிலைவாசல் முதல் பூஜையறை வரை மஞ்சள் நீர் தெளித்து, நெய் தீபம் ஏற்றி இனிய புன்னகையோடு நாளைத் தொடங்குவது சகல சௌபாக்கியங்களையும் ஈர்க்கும்.",
]


def build_cat1_panchangam_post(date_str: str, story_meta: dict[str, Any] | None = None) -> str:
    """
    Build Category 1 Tamil Community Post (`பஞ்சாங்கம் & மகளிர் பூஜை வழிகாட்டி`) for `@TamilDailyLife`.
    Zero emojis/pictographs, < 3,800 Unicode chars, authentic Tamil Panchangam + women's pooja guidance.
    """
    ctx = get_daily_astro_context(date_str)
    d = ctx["date"]
    if story_meta is None:
        story_meta = load_story_meta(date_str)

    wd_ext = ctx["wd_ext"]
    pooja_bullets = _build_womens_pooja_bullets(ctx, story_meta)

    tithi_line = f"{ctx['paksha_ta']} {ctx['tithi_ta']} ({ctx['tithi_span_ta']})"
    if ctx["t_eve_idx"] != ctx["t_idx"]:
        tithi_line += f"; அதன் பின் {ctx['tithi_eve_ta']}"

    nak_line = f"{ctx['nak_ta']} ({ctx['nak_span_ta']})"
    if ctx["n_eve_idx"] != ctx["n_idx"]:
        nak_line += f"; அதன் பின் {ctx['nak_eve_ta']}"

    # Dynamic Tamil Year (60-year Samvatsara) & Uttarayana / Dakshinayana
    # Parabhava runs Chithirai 1 (2026-04-14) .. Panguni end (2027-04-13); Pingala begins Chithirai 1 (2027-04-14).
    tamil_year_ta = "பிங்கள ஆண்டு" if d >= date(2027, 4, 14) else "பராபவ ஆண்டு"
    ayanam_ta = "உத்தராயணம்" if ctx["m_en"] in ("Thai", "Masi", "Panguni", "Chithirai", "Vaikasi", "Aani") else "தட்சிணாயனம்"

    lines = [
        f"தமிழ் பஞ்சாங்கம் | {ctx['greg_date_ta']} ({ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']})",
        "நல்ல நேரம், சுப ஓரைகள், இராகு காலம் மற்றும் மகளிர் வழிபாடு உள்ளே ->",
        "",
        "பஞ்சாங்கக் குறிப்புகள்:",
        f"- தமிழ் ஆண்டு: {tamil_year_ta}, {ayanam_ta}",
        f"- பக்ஷம் & திதி: {tithi_line}",
        f"- நட்சத்திரம்: {nak_line}",
        f"- யோகம்: {ctx['yogam_ta']}",
        f"- சூலம் & பரிகாரம்: {wd_ext['soolam']} திசை சூலம் (பரிகாரம்: {wd_ext['parigaram']})",
        f"- சந்திராஷ்டமம்: {ctx['chandrashtama_rasi_ta']} ராசி நேயர்கள் நிதானம் காக்கவும்",
        "",
        "சுப மற்றும் தவிர்க்க வேண்டிய நேரங்கள்:",
        f"- நல்ல நேரம்: {ctx['nalla_neram_ta']}",
        f"- கௌரி நல்ல நேரம்: {ctx['gowri_neram_ta']}",
        f"- சுப ஓரைகள்: {wd_ext['subha_horai']}",
        f"- இராகு காலம்: {ctx['rahu_kalam_ta']}",
        f"- எமகண்டம்: {ctx['yama_gandam_ta']}",
        f"- குளிகை: {ctx['kuligai_ta']}",
        "",
        "மகளிர் சிறப்பு வழிபாடு & நெய்வேத்தியம்:",
        f"- {pooja_bullets[0]}",
        f"- {pooja_bullets[1]}",
        f"- {pooja_bullets[2]}",
        "",
        f"இறையருளும் குலதெய்வ நல்லாசியும் உங்கள் இல்லத்தில் என்றும் அமைதியையும் சுபிட்சத்தையும் நிறைக்கட்டும்.",
        "வாழ்க வளமுடன். சிவாயநம.",
        "",
        "#TamilDailyLife #TamilVirtues #தமிழ்பஞ்சாங்கம் #மகளிர்வழிகாட்டி #ஆன்மீகம் #வழிபாடு #புராணக்கதைகள் #TamilPanchangam #TamilDevotional #GuruKulaDesam",
    ]

    post = strip_decorative_unicode("\n".join(lines)).strip()
    assert len(post) < 3800, f"Cat 1 post exceeded 3800 chars ({len(post)}) on {date_str}"
    return post


def _build_single_rasi_prediction(rasi_idx: int, ctx: dict[str, Any]) -> str:
    """
    Deterministically compute an astrological prediction for `rasi_idx` (0..11) from:
      - Exact Moon house transit: `house = ((chandra_rasi_idx - rasi_idx) % 12) + 1` (1..12)
      - Weekday lord (`ஞாயிறு..சனி`) & Nakshatra lord (`கேது..புதன்`)
    """
    chandra_idx = ctx["chandra_rasi_idx"]
    house = ((chandra_idx - rasi_idx) % 12) + 1
    base_text, worship_tag = HOUSE_PREDICTIONS_TA[house]

    wd_lord = ctx["wd_ext"]["lord_ta"]
    nak_lord = ctx["nak_lord_ta"]
    color_idx = (rasi_idx + ctx["wd"] * 2 + ctx["n_idx"]) % len(LUCKY_COLORS_BY_RASI_HOUSE)
    lucky_color = LUCKY_COLORS_BY_RASI_HOUSE[color_idx]

    if house == 8:
        # Explicit Chandrashtamam wording required
        return (
            f"{base_text} | சுப நிறம்: {lucky_color} | வழிபாடு: {worship_tag}."
        )

    flavor = LORD_FLAVOR_TA.get(nak_lord if (rasi_idx + ctx["wd"]) % 2 == 0 else wd_lord, "நம்பிக்கையுடன்")
    return (
        f"{flavor} செயல்படும் நாள்; {base_text} | அதிர்ஷ்ட நிறம்: {lucky_color} | வழிபாடு: {worship_tag}."
    )


def build_cat2_raasi_jothidam_post(date_str: str) -> str:
    """
    Build Category 2 Tamil Community Post (`இன்றைய ராசி பலன்கள் & மகளிர் ஜோதிட வழிகாட்டி`) for `@TamilDailyLife`.
    Includes all 12 Rasis from astronomical Moon house transit + 1 unique daily Home Vastu/Jyotisha tip (0..53).
    Zero emojis/pictographs, < 3,800 Unicode chars.
    """
    ctx = get_daily_astro_context(date_str)
    wd_ext = ctx["wd_ext"]
    day_idx = ctx["day_offset"]
    if not (0 <= day_idx < len(FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA)):
        day_idx = day_idx % len(FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA)
    vastu_tip = FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA[day_idx]

    lines = [
        f"இன்றைய ராசி பலன்கள் | {ctx['greg_date_ta']} ({ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']})",
        "மேஷம் முதல் மீனம் வரை 12 ராசி பலன்கள் மற்றும் வாஸ்து குறிப்பு உள்ளே ->",
        "",
        (
            f"இன்றைய சந்திர சஞ்சாரம்: {ctx['chandra_rasi_ta']} ராசி - {ctx['nak_ta']} நட்சத்திரம் "
            f"(நட்சத்திர அதிபதி: {ctx['nak_lord_ta']}) | இன்றைய சுப நிறங்கள்: {wd_ext['auspicious_colors']}."
        ),
        "",
        "பன்னிரு ராசி பலன்கள் (மகளிர் & குடும்பச் சிறப்புப் பலன்கள்):",
    ]

    for r_idx, r_name in enumerate(RASI_NAMES_TA):
        pred = _build_single_rasi_prediction(r_idx, ctx)
        lines.append(f"- {r_name}: {pred}")

    lines.extend([
        "",
        "மகளிர் ஜோதிட & வாஸ்து குறிப்பு:",
        f"- {vastu_tip}",
        "",
        f"{wd_ext['weekday_tone_ta']}; நவக்கிரகங்களின் நல்லருளால் உங்கள் குடும்பத்தில் மகிழ்ச்சியும் ஆரோக்கியமும் தழைக்கட்டும்.",
        "வாழ்க வளமுடன். சிவாயநம.",
        "",
        "#TamilDailyLife #TamilVirtues #ராசிபலன் #இன்றையராசிபலன் #தமிழ்ஜோதிடம் #வாஸ்து #மகளிர்ஜோதிடம் #RasiPalan #TamilAstrology #GuruKulaDesam",
    ])

    post = strip_decorative_unicode("\n".join(lines)).strip()
    assert len(post) < 3800, f"Cat 2 post exceeded 3800 chars ({len(post)}) on {date_str}"
    return post


def verify_all_54_days(verbose_samples: tuple[str, ...] = ("2026-11-08", "2026-11-22", "2026-12-16")) -> dict[str, Any]:
    """Run deterministic & astronomical verification across all 54 dates from 2026-11-08 through 2026-12-31."""
    assert len(FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA) == 54, "Must have exactly 54 Vastu/Jyotisha tips"
    assert len(set(FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA)) == 54, "All 54 Vastu/Jyotisha tips must be 100% unique"

    max_cat1 = 0
    max_cat2 = 0
    prev_m_idx = None
    prev_t_day = None
    records = []

    for offset in range(54):
        d = START_DATE + timedelta(days=offset)
        d_str = d.isoformat()
        ctx = get_daily_astro_context(d_str)
        story_meta = load_story_meta(d_str)

        # Verify Tamil month & day transitions
        if d_str == "2026-11-08":
            assert (ctx["m_ta"], ctx["tamil_day"]) == ("ஐப்பசி", 22), f"Expected ஐப்பசி 22, got {ctx['m_ta']} {ctx['tamil_day']}"
        elif d_str == "2026-11-16":
            assert (ctx["m_ta"], ctx["tamil_day"]) == ("ஐப்பசி", 30), f"Expected ஐப்பசி 30, got {ctx['m_ta']} {ctx['tamil_day']}"
        elif d_str == "2026-11-17":
            assert (ctx["m_ta"], ctx["tamil_day"]) == ("கார்த்திகை", 1), f"Expected கார்த்திகை 1, got {ctx['m_ta']} {ctx['tamil_day']}"
        elif d_str == "2026-12-15":
            assert (ctx["m_ta"], ctx["tamil_day"]) == ("கார்த்திகை", 29), f"Expected கார்த்திகை 29, got {ctx['m_ta']} {ctx['tamil_day']}"
        elif d_str == "2026-12-16":
            assert (ctx["m_ta"], ctx["tamil_day"]) == ("மார்கழி", 1), f"Expected மார்கழி 1, got {ctx['m_ta']} {ctx['tamil_day']}"
        elif d_str == "2026-12-31":
            assert (ctx["m_ta"], ctx["tamil_day"]) == ("மார்கழி", 16), f"Expected மார்கழி 16, got {ctx['m_ta']} {ctx['tamil_day']}"

        if prev_m_idx is not None:
            if ctx["m_idx"] == prev_m_idx:
                assert ctx["tamil_day"] == prev_t_day + 1, f"Tamil day jump on {d_str}: {prev_t_day} -> {ctx['tamil_day']}"
            else:
                assert ctx["tamil_day"] == 1, f"New Tamil month must start on day 1 on {d_str}, got {ctx['tamil_day']}"
        prev_m_idx = ctx["m_idx"]
        prev_t_day = ctx["tamil_day"]

        # Verify 8th-house Chandrashtamam math
        assert ((ctx["chandra_rasi_idx"] - ctx["chandrashtama_rasi_idx"]) % 12) == 7

        cat1 = build_cat1_panchangam_post(d_str, story_meta)
        cat2 = build_cat2_raasi_jothidam_post(d_str)

        assert cat1 == strip_decorative_unicode(cat1)
        assert cat2 == strip_decorative_unicode(cat2)
        assert f"- {ctx['chandrashtama_rasi_ta']}: இன்று சந்திராஷ்டமம் என்பதால்" in cat2

        max_cat1 = max(max_cat1, len(cat1))
        max_cat2 = max(max_cat2, len(cat2))
        records.append((d_str, ctx, cat1, cat2))

    for sample_date in verbose_samples:
        for d_str, _, cat1, cat2 in records:
            if d_str == sample_date:
                print("=" * 92)
                print(f"SAMPLE DATE: {d_str} | CATEGORY 1 ({len(cat1)} chars)")
                print("=" * 92)
                print(cat1)
                print("-" * 92)
                print(f"SAMPLE DATE: {d_str} | CATEGORY 2 ({len(cat2)} chars)")
                print("-" * 92)
                print(cat2)
                print()

    summary = {
        "total_days": len(records),
        "start_date": START_DATE.isoformat(),
        "end_date": END_DATE.isoformat(),
        "max_cat1_chars": max_cat1,
        "max_cat2_chars": max_cat2,
    }
    print("=" * 92)
    print(f"VERIFICATION PASSED: {summary}")
    print("=" * 92)
    return summary


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

    parser = argparse.ArgumentParser(description="Build @TamilDailyLife Cat 1 & Cat 2 Astrological Community Posts")
    parser.add_argument("--date", default="", help="Single YYYY-MM-DD date to print (default: run 54-day verification)")
    parser.add_argument("--category", type=int, choices=[0, 1, 2], default=0, help="1=Panchangam, 2=Rasi Palan, 0=Both")
    args = parser.parse_args()

    if args.date:
        if args.category in (0, 1):
            print(build_cat1_panchangam_post(args.date))
        if args.category == 0:
            print("\n" + ("-" * 80) + "\n")
        if args.category in (0, 2):
            print(build_cat2_raasi_jothidam_post(args.date))
    else:
        verify_all_54_days()


if __name__ == "__main__":
    main()

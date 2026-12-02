#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Guru Kula Desam — Canonical Top-Down Taxonomy & Single-Home Page Router
========================================================================
Enforces the strict Top-Down Hierarchy Law across all videos, scriptures,
puranas, and grade lessons on https://gurukuladesam.com/:

  Root (gurukuladesam.com)
    └── 4 Earthly Vedic Categories (illara_neri, dharma_neri, bhakti_neri, gnana_neri)
          └── 28 Vedic Sub-Categories (1.1..1.7, 2.1..2.7, 3.1..3.7, 4.1..4.7)
                └── Exact Single Dedicated Home Page (home_page + category_key)

Invariants:
  1. Every video ID exists in ONLY ONE category_key in catalog.json / catalog.js.
  2. Every video ID appears on ONLY ONE dedicated subpage's PAGE_ITEMS (never duplicated
     across unrelated deity/tradition pages).
  3. Every video carries verified neri, neri_ta, sub_neri, sub_neri_ta, age_band, age_label,
     home_page, author, source, lyrics, and meaning — never corrupt cross-tradition boilerplate.
"""

import json
import os
import re
from typing import Dict, List, Optional, Tuple

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOCS_DIR = os.path.join(ROOT_DIR, "docs")
KURALS_ALL_PATH = os.path.join(ROOT_DIR, "production", "thirukkural_all.json")
TREE_JS_PATH = os.path.join(DOCS_DIR, "assets", "js", "thirukkural-tree-data.js")

NERI_TA_MAP = {
    "illara_neri": "இல்லற நெறி",
    "dharma_neri": "தர்ம நெறி",
    "bhakti_neri": "பக்தி நெறி",
    "gnana_neri": "ஞான நெறி",
}

AGE_LABELS = {
    "4-6": "4–6 வயது • மழலை",
    "6-9": "6–9 வயது • பாலம்",
    "10-13": "10–13 வயது • இளம்",
    "14-15": "14–15 வயது • உயர்நிலை",
    "16-18": "16–18 வயது • மேல்நிலை",
}

SUB_NERI_TITLES: Dict[str, Tuple[str, str, str]] = {
    # code -> (parent_neri, sub_neri_ta, default_age_band)
    "1.1": ("illara_neri", "1.1 மழலைப் பண்பு, தாலாட்டு & அன்பு வளர்ப்பு", "4-6"),
    "1.2": ("illara_neri", "1.2 தாய், தந்தை & குரு வழிபாடு", "6-9"),
    "1.3": ("illara_neri", "1.3 வாழ்க்கைத் துணை & இல்லற நல்லறம்", "16-18"),
    "1.4": ("illara_neri", "1.4 விருந்தோம்பல் & பஞ்ச மகா யக்ஞம்", "10-13"),
    "1.5": ("illara_neri", "1.5 சுற்றந்தழால், நல்நட்பு & சத்சங்கம்", "10-13"),
    "1.6": ("illara_neri", "1.6 இன்சொல், பொறையுடைமை & அன்புடைமை", "6-9"),
    "1.7": ("illara_neri", "1.7 சத்துவ உணவு, ஆயுர்வேத & சித்த நல்வாழ்வு", "10-13"),
    "2.1": ("dharma_neri", "2.1 வாய்மை, நேர்மை & உள்ளத்தூய்மை", "6-9"),
    "2.2": ("dharma_neri", "2.2 ஜீவகாருண்யம், அஹிம்சை & இயற்கை அறம்", "6-9"),
    "2.3": ("dharma_neri", "2.3 கல்வி, கேள்வி & ஆறு வேதாங்கக் கலைகள்", "10-13"),
    "2.4": ("dharma_neri", "2.4 ஊக்கம், வினைத்திட்பம் & காலமறிதல்", "10-13"),
    "2.5": ("dharma_neri", "2.5 ஈகை, ஒப்புரவு & சமூக உழவாரத் தொண்டு", "10-13"),
    "2.6": ("dharma_neri", "2.6 அறப் பொருளியல், நீதி ஆட்சி & தற்காப்பு வீரம்", "14-15"),
    "2.7": ("dharma_neri", "2.7 நிஷ்காம கர்ம யோகம் & சுயதர்மம்", "16-18"),
    "3.1": ("bhakti_neri", "3.1 முழுமுதற் கணபதி, குரு & நவக்கிரக வணக்கம்", "4-6"),
    "3.2": ("bhakti_neri", "3.2 பன்னிரு திருமுறை, சாமவேத பண்ணிசை & சிவ பக்தி", "10-13"),
    "3.3": ("bhakti_neri", "3.3 கௌமார நெறி, திருப்புகழ் & கவசப் பாராயணம்", "6-9"),
    "3.4": ("bhakti_neri", "3.4 வைணவ சரணாகதி & நாலாயிர திவ்வியப் பிரபந்தம்", "6-9"),
    "3.5": ("bhakti_neri", "3.5 சாக்த வழிபாடு, அம்பிகை & முப்பெரும் தேவியர் துதி", "10-13"),
    "3.6": ("bhakti_neri", "3.6 இரு இதிகாசங்கள், 18 மகாபுராணங்கள் & அடியார் சரிதம்", "10-13"),
    "3.7": ("bhakti_neri", "3.7 ஆகம விஞ்ஞானம், சிற்ப சாத்திரம் & திருக்கோயில் தல வரலாறு", "14-15"),
    "4.1": ("gnana_neri", "4.1 வேத மந்திர விஞ்ஞானம், பிரணவ நாதம் & வாக்குத் தவம்", "10-13"),
    "4.2": ("gnana_neri", "4.2 தியானம், பிராணாயாமம் & அஷ்டாங்க ராஜ யோகம்", "10-13"),
    "4.3": ("gnana_neri", "4.3 108 உபநிடத பிரம்மவித்யா & பிரஸ்தானத்ரய வேதாந்தம்", "16-18"),
    "4.4": ("gnana_neri", "4.4 சைவ சித்தாந்த மெய்ப்பொருள் & பதினான்கு சாத்திரங்கள்", "16-18"),
    "4.5": ("gnana_neri", "4.5 அருட்பெருஞ்ஜோதி சுத்த சன்மார்க்கம் & ஆன்மநேய ஒருமைப்பாடு", "14-15"),
    "4.6": ("gnana_neri", "4.6 ஆத்ம விசாரணை, மெய்யுணர்தல் & ஜீவன்முக்தி", "16-18"),
    "4.7": ("gnana_neri", "4.7 வேத-நவீன அறிவியல், அண்டவியல் & உணர்வு ஆராய்ச்சி", "16-18"),
}

# Canonical 11 Domain Categories -> Exact Dedicated Home Page
CATEGORY_HOME_PAGES: Dict[str, str] = {
    "thirukkural": "thirukkural.html",
    "illara_family": "grihastha.html",
    "dharma_ethics": "virtues.html",
    "vinayagar": "vinayagar.html",
    "shiva": "saiva-neri.html",
    "murugan": "murugan.html",
    "vishnu_krishna": "vaishnava.html",
    "amman": "sakthi.html",
    "thala_varalaru": "thala-varalaru.html",
    "sanmargam": "sanmargam.html",
    "gnana_vedanta": "vedanta-yoga.html",
}

ORDERED_CATEGORY_KEYS: List[str] = list(CATEGORY_HOME_PAGES.keys())


def map_thirukkural_adhikaram_to_sub_neri(ch_num: int) -> Tuple[str, str]:
    """Maps each of the 133 Thirukkural Adhikarams to its exact (sub_neri, age_band)."""
    if ch_num == 1:
        return "3.1", "4-6"
    if ch_num == 2:
        return "2.2", "6-9"
    if ch_num == 3:
        return "4.6", "14-15"
    if ch_num == 4:
        return "2.1", "6-9"
    if ch_num in (5, 6) or 109 <= ch_num <= 133:
        return "1.3", "16-18"
    if ch_num == 7:
        return "1.1", "4-6"
    if ch_num in (8, 10, 13, 16, 31):
        return "1.6", "6-9"
    if ch_num == 9:
        return "1.4", "6-9"
    if ch_num == 11:
        return "1.2", "6-9"
    if ch_num in (12, 14, 15, 17, 18, 19, 20, 21, 28, 29, 30, 44, 96, 97, 98, 99, 100, 102):
        return "2.1", "10-13"
    if ch_num in (22, 23, 24, 101, 103):
        return "2.5", "10-13"
    if ch_num in (25, 26, 32, 33):
        return "2.2", "10-13"
    if ch_num == 27:
        return "4.2", "14-15"
    if ch_num in (34, 35, 36, 37):
        return "4.6", "16-18"
    if ch_num == 38:
        return "2.7", "16-18"
    if ch_num in (40, 41, 42, 43, 65, 71, 72, 73):
        return "2.3", "10-13"
    if ch_num == 45:
        return "1.2", "10-13"
    if ch_num in (46, 53, 79, 80, 81, 82, 83, 89, 90, 91, 92):
        return "1.5", "10-13"
    if ch_num in (47, 48, 49, 50, 54, 60, 61, 62, 63, 66, 67, 68, 84, 85, 94):
        return "2.4", "10-13"
    if ch_num == 95:
        return "1.7", "10-13"
    return "2.6", "14-15"


def load_thirukkural_lookup() -> Tuple[Dict[int, dict], Dict[int, dict]]:
    """Loads 1,330 couplets and 133 Adhikaram metadata."""
    k_map: Dict[int, dict] = {}
    if os.path.exists(KURALS_ALL_PATH):
        data = json.load(open(KURALS_ALL_PATH, encoding="utf-8"))
        kurals = data["kural"] if isinstance(data, dict) and "kural" in data else data
        k_map = {int(k["Number"]): k for k in kurals}

    ath_map: Dict[int, dict] = {}
    if os.path.exists(TREE_JS_PATH):
        txt = open(TREE_JS_PATH, encoding="utf-8").read()
        m = re.search(r"const\s+THIRUKKURAL_ATHIKARAMS\s*=\s*(\[.*?\]);", txt, re.S)
        if m:
            for a in json.loads(m.group(1)):
                ath_map[int(a["num"])] = a
    return k_map, ath_map


def infer_media_type(title: str, existing_type: str = "", is_short_flag: bool = False) -> str:
    """Deterministically resolves 'film' | 'audio' | 'short'."""
    t_low = (title or "").lower()
    if is_short_flag or existing_type == "short" or "#shorts" in t_low or "📖 " in title:
        return "short"
    if existing_type in ("film", "audio"):
        return existing_type
    if "[audio]" in t_low:
        return "audio"
    return "film"


def _has_any(text: str, keywords: List[str]) -> bool:
    t_low = text.lower()
    return any(kw in text or kw.lower() in t_low for kw in keywords)


def _is_corrupt_lyrics_or_meta(title: str, cat_key: str, existing: dict) -> bool:
    """Detects cross-polluted lyrics/authors/descriptions from legacy scripts."""
    lyr = existing.get("lyrics") or ""
    auth = existing.get("author") or ""
    src = existing.get("source") or ""
    meaning = existing.get("meaning") or ""

    # Tiruppavai lyrics pasted onto non-Tiruppavai song
    if "மார்கழித் திங்கள்" in lyr and "திருப்பாவை" not in title and "மார்கழி" not in title:
        return True
    # Vaishnava author/meaning pasted onto non-Vaishnava song
    if cat_key != "vishnu_krishna" and (
        "ஆழ்வார்" in auth or "திவ்வியப் பிரபந்தம்" in src or "ஸ்ரீமன் நாராயணன்" in meaning or "ஸ்ரீமந் நாராயணன்" in meaning
    ):
        return True
    # Generic Vallalar/Bharathi/Upanishad mashup author on pure category
    if "வள்ளலார் / மகாகவி பாரதியார் / உபநிடத ரிஷிகள்" in auth:
        return True
    # Shiva author on Thala Varalaru of Saraswathi/Vishnu/Murugan or Sanmargam
    if cat_key in ("sanmargam", "dharma_ethics", "gnana_vedanta") and "நால்வர் பெருமக்கள்" in auth:
        return True
    return False


def classify_video_strict(
    video: dict,
    k_map: Optional[Dict[int, dict]] = None,
    ath_map: Optional[Dict[int, dict]] = None,
) -> Tuple[str, dict]:
    """
    Classifies any video deterministically into ONE exact:
      (category_key, canonical_item_dict)
    """
    if k_map is None or ath_map is None:
        k_map, ath_map = load_thirukkural_lookup()

    vid = (video.get("id") or video.get("video_id") or "").strip()
    title = (video.get("title") or "").strip()
    t_low = title.lower()
    media_type = infer_media_type(title, video.get("type", ""), bool(video.get("is_short")))
    is_short = media_type == "short"

    # =========================================================================
    # RULE 1: THIRUKKURAL (thirukkural -> thirukkural.html)
    # Note: Morning compilation videos mentioning another deity first (e.g.,
    # "புதன்கிழமை பெருமாள் திவ்ய தரிசனம் & திருக்குறள் அறம் தொகுப்பு") belong
    # to that deity's page, NOT single-chapter Thirukkural!
    # =========================================================================
    ch_m = re.search(r"அதிகாரம்\s*(\d+)|Adhikaram\s*(\d+)|Chapter\s*(\d+)", title, re.I)
    kural_m = re.search(r"குறள்\s*(\d+)|Kural\s*(\d+)", title, re.I)
    is_deity_compilation = _has_any(title, ["பெருமாள்", "சிவபெருமான்", "முருகப்பெருமான்", "அம்மன்", "விநாயகர்"]) and "தொகுப்பு" in title
    # Check if title matches an exact Thirukkural Adhikaram name (for YouTube Music topic releases like 'வினைத்திட்பம் (Original)')
    matched_ath_num = None
    if not is_deity_compilation and not _has_any(title, ["திருவருட்பா", "thiruvarutpa", "ஒன்றாய்ப் பலவாய்"]):
        if ch_m:
            matched_ath_num = int(next(g for g in ch_m.groups() if g is not None))
        elif kural_m:
            k_num = int(next(g for g in kural_m.groups() if g is not None))
            matched_ath_num = ((k_num - 1) // 10) + 1
        elif "thirukkural" in t_low or "திருக்குறள்" in title or _has_any(title, ["கேள்விச் செல்வம்", "அவை அஞ்சாமை", "அவையஞ்சாமை", "அகர முதல"]):
            if _has_any(title, ["கேள்விச் செல்வம்"]):
                matched_ath_num = 42
            elif _has_any(title, ["அவை அஞ்சாமை", "அவையஞ்சாமை"]):
                matched_ath_num = 73
            elif _has_any(title, ["அகர முதல"]):
                matched_ath_num = 1
            elif _has_any(title, ["வாழ்க்கை துணை", "vaazkkai thunai"]):
                matched_ath_num = 6
            elif _has_any(title, ["அவா அறுத்தல்", "அவாவறுத்தல்"]):
                matched_ath_num = 37
            elif _has_any(title, ["இறை மாட்சி", "இறைமாட்சி"]):
                matched_ath_num = 39
            else:
                norm_title = title.replace(" ", "")
                for num, ainfo in sorted(ath_map.items(), key=lambda x: -len(x[1]["name"])):
                    if ainfo["name"] in title or ainfo["name"].replace(" ", "") in norm_title:
                        matched_ath_num = num
                        break
                matched_ath_num = matched_ath_num or 1
        else:
            # Strip release suffixes like '(Original)', '(Remix)', '(Female)', '(Slow)' and check exact Adhikaram match
            core_t = re.sub(r"\s*\([^)]*\)\s*|\s*\[[^\]]*\]\s*|\s*2026\s*", "", title).strip()
            for num, ainfo in ath_map.items():
                if core_t == ainfo["name"] or core_t.replace(" ", "") == ainfo["name"].replace(" ", ""):
                    matched_ath_num = num
                    break

    if matched_ath_num is not None:
        ch_num = matched_ath_num
        sub_code, age_band = map_thirukkural_adhikaram_to_sub_neri(ch_num)
        neri, sub_neri_ta, _ = SUB_NERI_TITLES[sub_code]
        ainfo = ath_map.get(ch_num, {})
        ta_name = ainfo.get("name", f"அதிகாரம் {ch_num}")
        en_name = ainfo.get("enName", f"Chapter {ch_num}")
        # Ensure display title clearly identifies Thirukkural Adhikaram if it was a bare release title
        if "திருக்குறள்" not in title and "அதிகாரம்" not in title:
            title = f"திருக்குறள்: அதிகாரம் {ch_num} - {title}"

        # Preserve full 10-couplet lyrics if already present, else build from k_map
        lyrics = video.get("lyrics") or ""
        meaning = video.get("meaning") or ""
        if not lyrics or len(lyrics) < 40:
            start_k = (ch_num - 1) * 10 + 1
            verse_blocks = []
            meaning_blocks = []
            for kn in range(start_k, start_k + 10):
                if kn in k_map:
                    ko = k_map[kn]
                    verse_blocks.append(f"குறள் {kn}:\n{ko['Line1']}\n{ko['Line2']}")
                    if len(meaning_blocks) < 5 and ko.get("mv"):
                        meaning_blocks.append(f"குறள் {kn}: {ko['mv']}")
            if verse_blocks:
                lyrics = "\n\n".join(verse_blocks)
            if meaning_blocks and (not meaning or len(meaning) < 40):
                meaning = "\n\n".join(meaning_blocks)

        if not meaning:
            meaning = f"திருவள்ளுவர் அருளிய உலகப் பொதுமறை — அதிகாரம் {ch_num}: {ta_name} அறநெறி விளக்கம்."

        playlists = ["Discography", "திருக்குறள் | Thirukkural — Master Collection"]
        if is_short:
            playlists.append("YouTube Shorts")

        return "thirukkural", {
            "id": vid,
            "title": title,
            "type": media_type,
            "is_short": is_short,
            "duration": video.get("duration"),
            "playlists": playlists,
            "category": "thirukkural",
            "home_page": CATEGORY_HOME_PAGES["thirukkural"],
            "adhikaram": ch_num,
            "description": f"{title}\n\nOfficial YouTube: https://www.youtube.com/watch?v={vid}\n#Thirukkural #GuruKulaDesam",
            "author": "திருவள்ளுவர் (Thiruvalluvar)",
            "source": f"திருக்குறள் — அதிகாரம் {ch_num}: {ta_name}",
            "lyrics": lyrics,
            "meaning": meaning,
            "neri": neri,
            "neri_ta": NERI_TA_MAP[neri],
            "sub_neri": sub_code,
            "sub_neri_ta": sub_neri_ta,
            "age_band": age_band,
            "age_label": AGE_LABELS[age_band],
        }

    # =========================================================================
    # RULE 2: TEMPLE HISTORIES / THALA VARALARU (thala_varalaru -> thala-varalaru.html)
    # Must run BEFORE Shiva/Vishnu/Murugan/Amman so Rameswaram, Chidambaram,
    # Srirangam, Koothanur, Thiruparankundram, etc. all live cleanly in the
    # dedicated Temple History Sanctuary under 3.7 Bhakti Neri!
    # =========================================================================
    if _has_any(
        title,
        [
            "தல வரலாறு",
            "தல அதிசயம்",
            "கோயில் வரலாறு",
            "வெட்டுவான் கோயில்",
            "கழுகுமலை |",
            "திருமுல்லைவாயில் | வெளியே",
            "திருக்கோஷ்டியூர் |",
            "கூத்தனூர் | தமிழ்நாட்டின் ஒரே சரஸ்வதி கோயில்",
            "திருமீயச்சூர் | லலிதா சகஸ்ரநாமம் பிறந்த",
            "திருநல்லூர் | ஒரே நாளில்",
        ],
    ):
        sub_code = "3.7"
        neri, sub_neri_ta, age_band = SUB_NERI_TITLES[sub_code]
        return "thala_varalaru", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="thala_varalaru",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author="குரு குல தேசம் — ஆகம & திருத்தல வரலாற்று ஆய்வுக் குழு",
            source="தென்னிந்தியத் திருக்கோயில் தல வரலாறு & ஆகமச் சிற்ப மரபு",
            default_meaning="பாடல் பெற்ற திருத்தலத்தின் ஆகம அமைப்பு, கல்வெட்டுச் சிறப்பு, தல விருட்சம் மற்றும் புராண வரலாற்றை விளக்கும் ஆவணப் படைப்பு.",
            playlists=["Discography", "தல வரலாறு | Temple History"],
            existing=video,
        )

    # =========================================================================
    # RULE 3: VALLALAR SUDDHA SANMARGAM & THIRUVARUTPA (sanmargam -> sanmargam.html)
    # Must run BEFORE Shiva/Murugan/Amman/Vishnu so Thiruvarutpa hymns (even
    # those praising Vadivudai Manikkam, Siva Subramaniyar, Thodudaiyar, or by
    # Ramalinga Adigalar) stay strictly in Sanmargam!
    # =========================================================================
    if _has_any(
        title,
        [
            "திருவருட்பா",
            "வள்ளலார்",
            "அருட்பெருஞ்சோதி",
            "அருட்பெருஞ்ஜோதி",
            "இராமலிங்க அடிகளார்",
            "வடலூர்",
            "உள்ளம் ஒரு கோவில்",
            "அவலத் தழுங்கல்",
            "திருவடிப் புகழ்ச்சி",
            "சிவ சுப்ரமணியர் திருவிருத்தம்",
            "Sree Subramanyar Thiruviruththam",
            "ஏகமாய் அந்தமாய்",
            "ஞானத் திருவடி",
            "உலகமெலாந் தனிநிறைந்த",
            "விழியிலே மலர்ந்தது",
            "அருள் நாம விளக்கம்",
            "புண்ணிய விளக்கம்",
            "அன்பே சரணம்",
            "கோயிலாகநல்",
            "சொற்பெரு மெய்ஞான",
            "சொற்பெரு மெய்ஞ்ஞான",
            "தாமரை மலரே",
            "வாழ்வது தமிழ் ஆகட்டும்",
            "ஒன்றாய்ப் பலவாய்",
            "thiruvarutpa",
            "vallalar",
            "arutperunjothi",
            "ullam oru kovil",
            "avalath thazhungal",
            "anbe saranam",
            "vaazvathu thamiz",
        ],
    ) and "தாயின் மணிக்கொடி" not in title:
        sub_code = "4.5"
        neri, _, age_band = SUB_NERI_TITLES[sub_code]
        return "sanmargam", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="sanmargam",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author="திருவருட்பிரகாச வள்ளலார் (இராமலிங்க அடிகளார்)",
            source="திருவருட்பா ஆறு திருமுறைகள் — சுத்த சன்மார்க்கம்",
            default_meaning="அருட்பெருஞ்ஜோதி தனிப்பெருங்கருணை, ஆன்மநேய ஒருமைப்பாடு மற்றும் ஜீவகாருண்ய ஒழுக்கத்தை உணர்த்தும் திருவருட்பா அருட்பனுவல்.",
            playlists=["Discography", "வள்ளலார் திருவருட்பா | Suddha Sanmargam"],
            existing=video,
        )

    # =========================================================================
    # RULE 3.5: ILLARA FAMILY & LULLABY SONGS (illara_family -> grihastha.html)
    # =========================================================================
    if _has_any(
        title,
        [
            "சம்சாரம் என்பது வீணை",
            "samsaram enbathu veenai",
            "தாலாட்டு",
            "lullaby",
        ],
    ):
        if _has_any(title, ["தாலாட்டு", "lullaby"]):
            sub_code, age_band = "1.1", "4-6"
            author = "பெரியாழ்வார் / பாரம்பரிய மழலைத் தாலாட்டு"
            source = "பெரியாழ்வார் பிள்ளைத்தமிழ் & மழலை அன்பு மரபு"
        else:
            sub_code, age_band = "1.3", "16-18"
            author = "கவியரசு கண்ணதாசன் • இல்லற நல்லிணக்க மரபு"
            source = "இல்லற தர்மம் & குடும்ப நல்லிணக்க இசை"

        neri, _, _ = SUB_NERI_TITLES[sub_code]
        return "illara_family", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="illara_family",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author=author,
            source=source,
            default_meaning="அன்பும் அறனும் நிறைந்த இல்வாழ்க்கை நல்லிணக்கத்தையும் மழலைப் பண்பையும் வளர்க்கும் இல்லற நெறிப் படைப்பு.",
            playlists=["Discography", "இல்லற நெறி & தாலாட்டு | Family & Lullabies"],
            existing=video,
        )

    # =========================================================================
    # RULE 4: DHARMA & TAMIL ETHICS (dharma_ethics -> virtues.html)
    # Bharathiyar songs, Tamil Thai Vazhthu, Ulaga Neethi, Vazhum Dharmam,
    # National Anthem, Aathichoodi, Nalvazhi, Kondrai Venthan, Neethi Noolgal
    # =========================================================================
    if _has_any(
        title,
        [
            "பாரதியார்",
            "பாரதியின்",
            "தாயின் மணிக்கொடி",
            "மனதில் உறுதி வேண்டும்",
            "நல்லறம் செய்திட",
            "தமிழ்த் தாய் வாழ்த்து",
            "தமிழ்த்தாய் வாழ்த்து",
            "தமிழ் தாய் வாழ்த்து",
            "தமிழ் மொழி வாழ்த்து",
            "நீராரும் கடலுடுத்த",
            "நீராரும் கடல் உடுத்த",
            "தேசிய கீதம்",
            "ஜன கண மன",
            "உலக நீதி",
            "வாழும் தர்மம்",
            "ஒரு பிடி அரிசி",
            "ஆத்திசூடி",
            "கொன்றை வேந்தன்",
            "நன்னெறி:",
            "மூதுரை",
            "பழமொழி நானூறு",
            "bharathiyar",
            "thayin manikkodi",
            "tamil thai vazhthu",
            "thamizh thaai",
            "thamizh thai",
            "ulaga needhi",
            "manathil urudhi",
            "jana gana mana",
        ],
    ):
        if _has_any(title, ["வாழும் தர்மம்", "ஒரு பிடி அரிசி"]):
            sub_code, age_band = "2.5", "6-9"
            author = "காஞ்சி மகா பெரியவா அருளுரை • தர்ம வாழ்வியல்"
            source = "பிடி அரிசி அன்னதான தர்மம் & ஒப்புரவறிதல்"
        elif _has_any(title, ["உலக நீதி", "ஆத்திசூடி", "கொன்றை வேந்தன்", "நன்னெறி", "மூதுரை"]):
            sub_code, age_band = "2.1", "6-9"
            author = "உலகநாத பண்டிதர் / ஔவையார்"
            source = "தமிழ் நீதி நூல் களஞ்சியம்"
        elif _has_any(title, ["மனதில் உறுதி", "நல்லறம் செய்திட"]):
            sub_code, age_band = "2.4", "10-13"
            author = "மகாகவி சுப்பிரமணிய பாரதியார்"
            source = "பாரதியார் அறப் பாடல்கள்"
        elif _has_any(title, ["தமிழ்த் தாய் வாழ்த்து", "தமிழ்த்தாய் வாழ்த்து", "தமிழ் தாய் வாழ்த்து", "thamizh thaai", "நீராரும்"]):
            sub_code, age_band = "2.3", "6-9"
            author = "மனோன்மணீயம் பெ. சுந்தரனார் / மகாகவி பாரதியார்"
            source = "செந்தமிழ் மொழி வாழ்த்து மரபு"
        elif _has_any(title, ["தமிழ் மொழி வாழ்த்து"]):
            sub_code, age_band = "2.3", "10-13"
            author = "மகாகவி சுப்பிரமணிய பாரதியார்"
            source = "பாரதியார் செந்தமிழ்ப் பாடல்கள்"
        else:
            sub_code, age_band = "2.6", "10-13"
            author = "மகாகவி சுப்பிரமணிய பாரதியார் / இரவீந்திரநாத் தாகூர்"
            source = "பாரத தர்ம & தேசபக்திப் பாடல்கள்"

        neri, _, _ = SUB_NERI_TITLES[sub_code]
        return "dharma_ethics", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="dharma_ethics",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author=author,
            source=source,
            default_meaning="வாய்மை, மன உறுதி, செந்தமிழ்ப் பற்று, சமூக ஈகை மற்றும் தர்ம வாழ்வியலை வளர்க்கும் அறநெறிப் படைப்பு.",
            playlists=["Discography", "தர்ம நெறி & தமிழ் நீதிப் பாடல்கள் | Dharma & Ethics"],
            existing=video,
        )

    # =========================================================================
    # RULE 5: VEDANTA, UPANISHADS, YOGA & MEDITATION (gnana_vedanta -> vedanta-yoga.html)
    # Upanishads, Two Birds, Veda Vignanam, Aga Kannadi, Aalaya Ragasiyam,
    # Adi Shankara biography, Thirumandhiram Tantra, 432Hz / Harmonica Meditation
    # =========================================================================
    if _has_any(
        title,
        [
            "உபநிடத",
            "upanishad",
            "two birds",
            "இரு பறவைகள்",
            "இரு வகை ஞானம்",
            "வேத விஞ்ஞானம்",
            "காயத்ரி மந்திரம்",
            "gayathri mantra",
            "gayatri mantra",
            "அகக் கண்ணாடி",
            "ஆலய ரகசியம்",
            "மகான் காவியம்",
            "ஆதி சங்கரர் வரலாறு",
            "திருமந்திரம்",
            "முதல் தந்திரம்",
            "முதலாம் தந்திரம்",
            "ஆலய நாதம்",
            "ஹார்மோனிக்கா",
            "இசைத் தியானம்",
            "meditation",
            "meditative",
            "432hz",
            "interstellar",
            "harmonica",
        ],
    ):
        if _has_any(title, ["வேத விஞ்ஞானம்", "காயத்ரி மந்திரம்", "gayathri mantra", "gayatri mantra"]):
            sub_code, age_band = "4.1", "10-13"
            author = "விசுவாமித்திர மகரிஷி & வேத ரிஷிகள் • நாத பிரம்ம விஞ்ஞானம்"
            source = "ரிக்வேத காயத்ரி மந்திரம் & வேத ஒலி ஆராய்ச்சி"
        elif _has_any(title, ["அகக் கண்ணாடி", "ஆலய நாதம்", "ஹார்மோனிக்கா", "இசைத் தியானம்", "meditation", "meditative", "432hz"]):
            sub_code, age_band = "4.2", "10-13"
            author = "பதஞ்சலி மகரிஷி & நாத யோக மரபு"
            source = "அஷ்டாங்க ராஜ யோகம் & தியான இசை"
        elif _has_any(title, ["திருமந்திரம்", "முதலாம் தந்திரம்"]):
            sub_code, age_band = "4.4", "14-15"
            author = "திருமூல நாயனார்"
            source = "பத்தாம் திருமுறை — திருமந்திரம்"
        elif _has_any(title, ["ஆலய ரகசியம்"]):
            sub_code, age_band = "4.7", "14-15"
            author = "வேத ஆகம & மெய்ஞ்ஞான ஆய்வுக் குழு"
            source = "ஆகமக் கருவறை அதிர்வு & வேத அறிவியல்"
        else:
            sub_code, age_band = "4.3", "16-18"
            author = "உபநிடத மகரிஷிகள் & ஆதி சங்கர பகவத் பாதர்"
            source = "108 உபநிடத பிரம்மவித்யா & அத்வைத வேதாந்தம்"

        neri, _, _ = SUB_NERI_TITLES[sub_code]
        return "gnana_vedanta", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="gnana_vedanta",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author=author,
            source=source,
            default_meaning="உபநிடத பிரம்மவித்யா, பதஞ்சலி-திருமூலர் யோக தியானம் மற்றும் வேத-நவீன அறிவியல் மெய்ப்பொருளை விளக்கும் ஞான நெறிப் படைப்பு.",
            playlists=["Discography", "ஞான நெறி — உபநிடதம், யோகம் & தியானம் | Gnana & Vedanta"],
            existing=video,
        )

    # =========================================================================
    # RULE 6: VINAYAGAR, GURU & NAVAGRAHA VANDANA (vinayagar -> vinayagar.html)
    # Sub-category 3.1 (Ganapatyam, Guru Bhagavan, Navagraha Vandana)
    # =========================================================================
    if _has_any(
        title,
        [
            "விநாயகர்",
            "கணபதி",
            "கண நாதா",
            "கணேச",
            "பிள்ளையார்",
            "கைத்தல நிறைகனி",
            "பாலும் தெளிதேனும்",
            "பிடியதன் உருவுமை",
            "திகட சக்கர",
            "நவக்கிரக",
            "சனி பகவான்",
            "குரு பகவான்",
            "வியாழ குருபகவானே",
            "ganesha",
            "vinayagar",
            "ganapati",
            "gana natha",
            "kaiththala",
            "kaithala",
            "pidiyathan",
            "thigada sakkara",
            "navagraha",
            "guru bhagavan",
        ],
    ):
        sub_code = "3.1"
        if "விநாயகர் அகவல்" in title or "vinayagar agaval" in t_low:
            neri, sub_code, age_band = "gnana_neri", "4.2", "14-15"
            author = "ஔவையார் (யோக ஞான அகவல்)"
            source = "விநாயகர் அகவல் — குண்டலினி யோக சாத்திரம்"
        elif _has_any(title, ["நவக்கிரக", "சனி பகவான்", "குரு பகவான்", "வியாழ குரு"]):
            neri, age_band = "bhakti_neri", "10-13"
            author = "வேத வியாசர் & ஆகம தோத்திர மரபு"
            source = "குரு & நவக்கிரக சாந்தி தோத்திரம்"
        else:
            neri, age_band = "bhakti_neri", "4-6"
            author = "ஔவையார் / அருணகிரிநாதர் / ஆதிசங்கரர் / கச்சியப்பர்"
            source = "விநாயகர் திருமுறை & கணபதிய தோத்திரம்"

        return "vinayagar", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="vinayagar",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author=author,
            source=source,
            default_meaning="முழுமுதற் கடவுள் ஸ்ரீ விநாயகப் பெருமான் மற்றும் குருவருளைப் போற்றித் தடைகளை நீக்கும் மங்கள வழிபாட்டுப் படைப்பு.",
            playlists=["Discography", "Lord Vinayagar Songs"],
            existing=video,
        )

    # =========================================================================
    # RULE 7: MURUGAN / KAUMARAM (murugan -> murugan.html)
    # =========================================================================
    if _has_any(
        title,
        [
            "முருக",
            "திருப்புகழ்",
            "கந்தர்",
            "கந்த சஷ்டி",
            "கந்த புராணம்",
            "கந்தபுராணம்",
            "வான் முகில் வழாது",
            "சண்முக",
            "கௌமாரம்",
            "ஸ்கந்த",
            "திருமுருகாற்றுப்படை",
            "ஆறுமுகம்",
            "முத்தைத் தரு",
            "நாத விந்துகள்",
            "வீரவேல்",
            "வேல் மாறல்",
            "நாள் என் செய்யும்",
            "உருவாய் அருவாய்",
            "இரத்னகிரி",
            "திருப்போரூர்",
            "திருஏரகம்",
            "குன்றம் எறிந்தாய்",
            "மகரம் அளறு இடை",
            "சிவசண்முக",
            "murugan",
            "murugar",
            "thiruppugazh",
            "arumugam",
            "vaanmugil",
            "kandha",
            "kandar",
            "shanmuga",
            "skanda",
            "kaumaram",
            "koumaram",
            "uruvaai aruvaai",
            "naal en seyyum",
        ],
    ):
        if _has_any(title, ["கந்தர் அநுபூதி", "கந்தர் அனுபூதி", "உருவாய் அருவாய்"]):
            neri, sub_code, age_band = "gnana_neri", "4.6", "14-15"
        elif _has_any(title, ["வான் முகில் வழாது"]):
            neri, sub_code, age_band = "dharma_neri", "2.2", "6-9"
        else:
            neri, sub_code, age_band = "bhakti_neri", "3.3", "6-9"

        return "murugan", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="murugan",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author="அருணகிரிநாதர் / நக்கீரர் / கச்சியப்ப சிவாச்சாரியார் / பாம்பன் சுவாமிகள்",
            source="திருப்புகழ், கந்தர் அநுபூதி & கௌமாரத் திருமுறை",
            default_meaning="தமிழ்க் கடவுள் முருகப்பெருமானின் ஞானவேல் அருளையும் கௌமார நெறியையும் போற்றும் தெய்வீகப் பண்ணிசைப் படைப்பு.",
            playlists=["Discography", "Lord Murugar Songs"],
            existing=video,
        )

    # =========================================================================
    # RULE 8: SAKTHI / AMMAN / SARASWATHI / LAKSHMI (amman -> sakthi.html)
    # =========================================================================
    if _has_any(
        title,
        [
            "அம்மன்",
            "அம்பிகை",
            "சரஸ்வதி",
            "லலிதா",
            "அபிராமி",
            "தனந்தரும்",
            "லக்ஷ்மி",
            "திருமகள்",
            "சமயபுர",
            "ரேணுகாம்பாள்",
            "கருமாரி",
            "பக்தி வெள்ளம்",
            "அன்னையின் நிபந்தனையற்ற கருணை",
            "saraswathi",
            "lakshmi",
            "abhirami",
            "abirami",
            "amman",
            "devi",
        ],
    ):
        if _has_any(title, ["சரஸ்வதி", "கல்விதரும்", "கல்வி தரும்"]):
            neri, sub_code, age_band = "dharma_neri", "2.3", "6-9"
        else:
            neri, sub_code, age_band = "bhakti_neri", "3.5", "10-13"

        return "amman", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="amman",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author="அபிராமி பட்டர் / குமரகுருபரர் / சாக்த வழிபாட்டு மரபு",
            source="அபிராமி அந்தாதி & முப்பெரும் தேவியர் தோத்திரம்",
            default_meaning="ஆதிபராசக்தி, கலைமகள் மற்றும் திருமகளின் அருட்கருணையைப் போற்றும் சாக்த வழிபாட்டுப் பண்ணிசைப் படைப்பு.",
            playlists=["Discography", "Goddess Amman Songs"],
            existing=video,
        )

    # =========================================================================
    # RULE 9: VAISHNAVA / PERUMAL / KRISHNA / RAMA / ANJANEYAR (vishnu_krishna -> vaishnava.html)
    # Note: Word-safe checks so 'இராமேஸ்வரம்' and 'இராமலிங்க' NEVER match here!
    # =========================================================================
    vaishnava_match = _has_any(
        title,
        [
            "பெருமாள்",
            "கிருஷ்ண",
            "கண்ணன்",
            "கோவிந்த",
            "விஷ்ணு",
            "நாராயண",
            "ரகுபதி",
            "ராம பஜனை",
            "ராம ராம",
            "இராம கிருஷ்ண",
            "ஹரே ராமா",
            "ஹரே கிருஷ்ணா",
            "ஆஞ்சநேயர்",
            "அனுமன்",
            "திருப்பாவை",
            "பெரியாழ்வார்",
            "ஆழ்வார்",
            "திவ்யப் பிரபந்தம்",
            "தசாவதாரம்",
            "krishna",
            "govinda",
            "vishnu",
            "narayana",
            "raghupati",
            "ragupathi",
            "rama rama",
            "rama krishna",
            "hare rama",
            "hare krishna",
            "anjaneyar",
            "thiruppavai",
            "periyazhvar",
        ],
    )
    if vaishnava_match:
        if _has_any(title, ["தாலாட்டு", "lullaby"]):
            neri, sub_code, age_band = "illara_neri", "1.1", "4-6"
        else:
            neri, sub_code, age_band = "bhakti_neri", "3.4", "6-9"

        return "vishnu_krishna", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="vishnu_krishna",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author="பன்னிரு ஆழ்வார்கள் / வைணவ ஆச்சாரியர்கள்",
            source="நாலாயிர திவ்வியப் பிரபந்தம் & நாம சங்கீர்த்தனம்",
            default_meaning="ஸ்ரீமந் நாராயணன், ஸ்ரீ ராமபிரான் மற்றும் ஸ்ரீ கிருஷ்ணரின் சரணாகதி தத்துவத்தைப் போற்றும் வைணவப் பண்ணிசைப் படைப்பு.",
            playlists=["Discography", "Lord Vishnu & Krishna Songs"],
            existing=video,
        )

    # =========================================================================
    # RULE 10: SAIVA NERI & PANNIRU THIRUMURAI (shiva -> saiva-neri.html)
    # Explicit Shiva / Thirumurai / Periyapuranam / Nataraja / Panchakshara check
    # =========================================================================
    if _has_any(
        title,
        [
            "சிவ",
            "ஈஸ்வர",
            "தேவாரம்",
            "திருவாசகம்",
            "திருவிசைப்பா",
            "திருப்பல்லாண்டு",
            "திருமுறை",
            "பெரியபுராணம்",
            "தில்லை",
            "நடராஜ",
            "நமச்சிவாய",
            "அண்ணாமலை",
            "அருணாசல",
            "ஸ்மரணா",
            "பதிகம்",
            "திருவெம்பாவை",
            "தென்னாடுடைய",
            "பூவார் சென்னி",
            "மாசில் வீணையும்",
            "அன்னம் பாலிக்கும்",
            "வேண்டுமே இத்தனையும்",
            "கள்ளப் பிழையும்",
            "கடவுளைக் கடலுள்",
            "கரைந்து கைதொழு",
            "அவிநாசி",
            "தியாக வண்ண",
            "குறி கலந்த இசை",
            "பித்தா",
            "பிறைசூடீ",
            "சுந்தரர்",
            "அப்பர்",
            "சம்பந்தர்",
            "மாணிக்கவாசக",
            "உலகெலாம் உணர்ந்து",
            "திருவசிய மந்திரம்",
            "திருப்படை ஆட்சி",
            "திருப்புலம்பல்",
            "திருவெண்பா",
            "ஆனந்த மாலை",
            "சென்னிப்பத்து",
            "திரு உந்தியார்",
            "ஆதியும் அந்தமும்",
            "yogeeswarar",
            "maasil veenaiyum",
            "pandaaya naanmarai",
            "anandha maalai",
            "mandhiram aavadhu neeru",
            "kalla pizhaiyum",
            "thiru pallaandu",
            "thiruvaiyaaru",
            "achcho pathigam",
            "sennippathu",
            "thiru undhiyar",
            "aadhiyum anthamum",
            "shiva",
            "siva",
            "thevaram",
            "thiruvasagam",
            "periyapuranam",
            "namasivaya",
            "arunachala",
            "thillai",
        ],
    ):
        if _has_any(title, ["பெரியபுராணம்", "தில்லை வாழ் அந்தணர்"]):
            neri, sub_code, age_band = "bhakti_neri", "3.6", "10-13"
            author = "தெய்வச் சேக்கிழார் பெருமான்"
            source = "பன்னிரண்டாம் திருமுறை — திருத்தொண்டர் பெரியபுராணம்"
        elif _has_any(title, ["ஸ்மரணா", "வேதஸார சிவ"]):
            neri, sub_code, age_band = "gnana_neri", "4.4", "14-15"
            author = "ஆதி சங்கர பகவத் பாதர் / ரமண மகரிஷி மரபு"
            source = "சிவ ஞான தோத்திரம்"
        else:
            neri, sub_code, age_band = "bhakti_neri", "3.2", "10-13"
            author = "சமயக் குரவர் நால்வர் (சம்பந்தர் • அப்பர் • சுந்தரர் • மாணிக்கவாசகர்) / சேந்தனார்"
            source = "பன்னிரு திருமுறை — தமிழ்ப் பண்ணிசை மறை"

        return "shiva", _build_entry(
            vid=vid,
            title=title,
            media_type=media_type,
            cat_key="shiva",
            neri=neri,
            sub_code=sub_code,
            age_band=age_band,
            author=author,
            source=source,
            default_meaning="முழுமுதற் பரம்பொருள் சிவபெருமானின் திருவருளையும் பன்னிரு திருமுறைப் பண்ணிசை மரபையும் போற்றும் சைவ நெறிப் படைப்பு.",
            playlists=["Discography", "Lord Shiva Songs"],
            existing=video,
        )

    # =========================================================================
    # SAFE EXPLICIT FALLBACK (Never silently misclassify into Shiva!)
    # Route general philosophical/wisdom items to gnana_vedanta or dharma_ethics
    # =========================================================================
    sub_code = "2.1"
    neri, _, age_band = SUB_NERI_TITLES[sub_code]
    return "dharma_ethics", _build_entry(
        vid=vid,
        title=title,
        media_type=media_type,
        cat_key="dharma_ethics",
        neri=neri,
        sub_code=sub_code,
        age_band=age_band,
        author="குரு குல தேசம் ஆசிரமம்",
        source="வேத-தமிழ் அறநெறி வாழ்வியல்",
        default_meaning="சனாதன வேத தர்மத்தையும் தமிழ் அறநெறியையும் வாழ்வியலோடு இணைக்கும் குரு குல தேசம் படைப்பு.",
        playlists=["Discography", "தர்ம நெறி & தமிழ் நீதிப் பாடல்கள் | Dharma & Ethics"],
        existing=video,
    )


def _build_entry(
    vid: str,
    title: str,
    media_type: str,
    cat_key: str,
    neri: str,
    sub_code: str,
    age_band: str,
    author: str,
    source: str,
    default_meaning: str,
    playlists: List[str],
    existing: dict,
) -> dict:
    is_short = media_type == "short"
    _, sub_neri_ta, _ = SUB_NERI_TITLES[sub_code]
    pls = list(dict.fromkeys(playlists + (["YouTube Shorts"] if is_short else [])))

    corrupt = _is_corrupt_lyrics_or_meta(title, cat_key, existing)
    old_lyrics = "" if corrupt else (existing.get("lyrics") or "")
    if old_lyrics == "இறை நெறியை விளக்கும் தெய்வீகப் பண்ணிசை வரிகள்.":
        old_lyrics = ""

    old_meaning = "" if corrupt else (existing.get("meaning") or "")
    if not old_meaning or old_meaning in (
        "ஆன்ம நேய ஒருமைப்பாடு, ஜீவகாருண்யம், வேத விஞ்ஞானம் மற்றும் தமிழ் வாழ்வியல் அறத்தை உணர்த்தும் படைப்பு.",
        "ஆன்ம நேய ஒருமைப்பாட்டையும் இறைப் பேரருளையும் உணர்த்தும் புனித விளக்கம்.",
    ):
        old_meaning = default_meaning

    clean_author = author if (corrupt or not existing.get("author")) else existing["author"]
    # Always enforce canonical author when legacy generic mashup strings were used
    if "வள்ளலார் / மகாகவி பாரதியார்" in clean_author or (cat_key != "vishnu_krishna" and "ஆழ்வார்" in clean_author):
        clean_author = author
    if cat_key == "thala_varalaru":
        clean_author = author

    clean_source = source if (corrupt or not existing.get("source")) else existing["source"]
    if cat_key == "thala_varalaru" or "திருவருட்பா, வேதாந்தம் & தமிழ் நீதி நூல்கள்" in clean_source:
        clean_source = source

    return {
        "id": vid,
        "title": title,
        "type": media_type,
        "is_short": is_short,
        "duration": existing.get("duration"),
        "playlists": pls,
        "category": cat_key,
        "home_page": CATEGORY_HOME_PAGES[cat_key],
        "description": f"{title}\n\nOfficial YouTube: https://www.youtube.com/watch?v={vid}\n#GuruKulaDesam",
        "author": clean_author,
        "source": clean_source,
        "lyrics": old_lyrics,
        "meaning": old_meaning,
        "neri": neri,
        "neri_ta": NERI_TA_MAP[neri],
        "sub_neri": sub_code,
        "sub_neri_ta": sub_neri_ta,
        "age_band": age_band,
        "age_label": AGE_LABELS[age_band],
    }

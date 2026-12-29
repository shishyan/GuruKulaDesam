#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Complete Non-Tamil SEO, Category (`Education`), Language & Playlist Optimizer
for `@gurukuladesh` (Hindi, 42 videos) & `@gurukuladesham` (Telugu, 43 videos)
==============================================================================
Reads live video inventory from `regional_api_audit.json` (or fetches live via YouTube Data API v3),
matches every temple episode against `HINDI_108_TEMPLES` / `TELUGU_108_TEMPLES` and every
Devi Bhagavatam / Dharma Katha episode against hand-crafted bilingual specs, then applies
via muted headless Chrome CDP (`profile_nagaraj957`, zero visible windows):
  1. Channel Profile Description (bilingual Native + English, Zero-CTA, Zero-Tamil)
  2. Channel Settings (Country=India, Keywords, Upload Defaults: Category=Education, Language=Hindi/Telugu, Default Tags)
  3. Missing thematic Playlists creation (e.g. Srimad Devi Bhagavatam, Ganesha, Hanuman/Skanda, Surya/Navagraha)
  4. Per-Video SEO upgrades across ALL videos needing Title/Description/Tags/Category/Language/Playlist fixes!
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from optimize_regional_non_tamil_seo import (  # noqa: E402
    CHANNEL_SEO,
    apply_channel_profile_and_settings,
    assert_script_purity,
    assert_zero_cta,
    build_upgraded_description,
    launch_muted_studio_chrome,
    replace_chip_bar,
    select_ytcp_dropdown_option,
    trim_tags_to_limit,
)
from regional_108_temples_6deities import DEITY_META, HINDI_108_TEMPLES, TELUGU_108_TEMPLES  # noqa: E402

DEVI_BHAGAVATAM_PLAYLIST = {
    "hi": "श्रीमद् देवी भागवतम् | Srimad Devi Bhagavatam Katha Hindi",
    "te": "శ్రీమద్ దేవీ భాగవతం | Srimad Devi Bhagavatam Kathalu Telugu",
}
MASTER_TEMPLE_PLAYLIST = {
    "hi": "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
    "te": "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
}
DHARMA_KATHA_PLAYLIST = {
    "hi": "धर्म और नीति कथा | पौराणिक एवं उपनिषद जीवन दर्शन",
    "te": "ధర్మ నీతి కథలు | పురాణ మరియు ఉపనిషత్తు జీవన ధర్మం",
}

SPECIAL_VIDEO_SPECS: dict[str, dict[str, dict[str, Any]]] = {
    "hi": {
        "_1OHKJYjijk": {
            "title": "मधु कैटभ वध | Madhu Kaitabha Vadh — श्रीमद् देवी भागवतम् महामाया अवतरण!",
            "en_lead": "Experience the sacred Srimad Devi Bhagavatam story of Madhu Kaitabha Vadh and the cosmic manifestation of Adi Parashakti Mahamaya awakening Lord Maha Vishnu. Narrated in pure Hindi on Guru Kula Desh.",
            "hashtags": ["#MadhuKaitabhaVadh", "#DeviBhagavatam", "#AdiParashakti", "#Mahamaya", "#DeviKathaHindi", "#PuranikKatha", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "मधु कैटभ वध", "Madhu Kaitabha Vadh", "Srimad Devi Bhagavatam Hindi", "Adi Parashakti Mahamaya",
                "Devi Bhagavatam Stories Hindi", "Maa Mahakali Katha", "Lord Vishnu Brahma Katha",
                "Puranik Katha Hindi", "Dharma Katha Hindi", "Shakti Purana Hindi",
                "Sanatan Dharma", "Hindu Mythology Hindi", "Indian Heritage", "Gurukula Desh", "Guru Kula Desh",
                "श्रीमद् देवी भागवतम्", "सनातन धर्म",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["hi"], DHARMA_KATHA_PLAYLIST["hi"]],
        },
        "jXd2EsmPhmc": {
            "title": "रक्तबीज वध | Raktabija Vadh — श्रीमद् देवी भागवतम् माँ भद्रकाली की विजय!",
            "en_lead": "Discover the profound spiritual symbolism of Raktabija Vadh from Srimad Devi Bhagavatam — how Maa Bhadrakali conquered endless multiplying desires and ego. Narrated in pure Hindi on Guru Kula Desh.",
            "hashtags": ["#RaktabijaVadh", "#DeviBhagavatam", "#MaaBhadrakali", "#DurgaSaptashati", "#DeviKathaHindi", "#PuranikKatha", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "रक्तबीज वध", "Raktabija Vadh", "Maa Bhadrakali Katha", "Srimad Devi Bhagavatam Hindi",
                "Devi Bhagavatam Stories Hindi", "Durga Saptashati Katha", "Maa Kali Spiritual Meaning",
                "Puranik Katha Hindi", "Dharma Katha Hindi", "Shakti Upasana Hindi",
                "Sanatan Dharma", "Hindu Mythology Hindi", "Gurukula Desh", "Guru Kula Desh",
                "श्रीमद् देवी भागवतम्", "माँ काली कथा",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["hi"], DHARMA_KATHA_PLAYLIST["hi"]],
        },
        "t8Tjrh1Eh-g": {
            "title": "राजा सुदर्शन कथा | King Sudarshana Devi Bhagavatam — माँ भुवनेश्वरी कृपा!",
            "en_lead": "Listen to the inspiring Srimad Devi Bhagavatam story of Prince Sudarshana of Ayodhya — how unwavering faith in Maa Bhuvaneshwari and Ekakshara mantra restored his lost kingdom. Narrated in pure Hindi.",
            "hashtags": ["#RajaSudarshana", "#DeviBhagavatam", "#MaaBhuvaneshwari", "#NavaratriKatha", "#DeviKathaHindi", "#PuranikKatha", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "राजा सुदर्शन कथा", "King Sudarshana Story", "Maa Bhuvaneshwari Katha", "Srimad Devi Bhagavatam Hindi",
                "Devi Bhagavatam Stories Hindi", "Suryavansha Ayodhya Katha", "Devi Bhakti Stories",
                "Puranik Katha Hindi", "Dharma Katha Hindi", "Sanatan Dharma",
                "Hindu Mythology Hindi", "Gurukula Desh", "Guru Kula Desh",
                "श्रीमद् देवी भागवतम्", "माँ भुवनेश्वरी",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["hi"], DHARMA_KATHA_PLAYLIST["hi"]],
        },
        "7nZQTeAYIgM": {
            "title": "महिषासुर मर्दिनी | Mahishasura Mardini — श्रीमद् देवी भागवतम् दिव्य कथा!",
            "en_lead": "Explore the timeless Srimad Devi Bhagavatam narrative of Maa Durga Mahishasura Mardini — the triumph of unified divine Shakti over shape-shifting ego and delusion. Narrated in pure Hindi on Guru Kula Desh.",
            "hashtags": ["#MahishasuraMardini", "#DeviBhagavatam", "#MaaDurga", "#Navaratri", "#DeviKathaHindi", "#PuranikKatha", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "महिषासुर मर्दिनी", "Mahishasura Mardini Story", "Maa Durga Katha Hindi", "Srimad Devi Bhagavatam Hindi",
                "Devi Bhagavatam Stories Hindi", "Mahishasura Vadh", "Shakti Peeth Katha",
                "Puranik Katha Hindi", "Dharma Katha Hindi", "Sanatan Dharma",
                "Hindu Mythology Hindi", "Gurukula Desh", "Guru Kula Desh",
                "श्रीमद् देवी भागवतम्", "माँ दुर्गा कथा",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["hi"], DHARMA_KATHA_PLAYLIST["hi"]],
        },
        "u7NF-riISX8": {
            "title": "शुंभ निशुंभ वध | Shumbha Nishumbha Vadh — श्रीमद् देवी भागवतम् कौशिकी कथा!",
            "en_lead": "Discover the deep Advaita wisdom of Shumbha Nishumbha Vadh in Srimad Devi Bhagavatam — Maa Kaushiki dissolving the illusion of 'I' and 'mine' (duality and ego). Narrated in pure Hindi on Guru Kula Desh.",
            "hashtags": ["#ShumbhaNishumbhaVadh", "#DeviBhagavatam", "#MaaKaushiki", "#DeviMahatmyam", "#DeviKathaHindi", "#PuranikKatha", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "शुंभ निशुंभ वध", "Shumbha Nishumbha Vadh", "Maa Kaushiki Katha", "Srimad Devi Bhagavatam Hindi",
                "Devi Bhagavatam Stories Hindi", "Devi Mahatmyam Hindi", "Adi Shakti Philosophy",
                "Puranik Katha Hindi", "Dharma Katha Hindi", "Sanatan Dharma",
                "Hindu Mythology Hindi", "Gurukula Desh", "Guru Kula Desh",
                "श्रीमद् देवी भागवतम्", "माँ कौशिकी",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["hi"], DHARMA_KATHA_PLAYLIST["hi"]],
        },
        "qc6Cyl2C46s": {
            "playlists": [DHARMA_KATHA_PLAYLIST["hi"]],
            "keep_existing_text": True,
        },
    },
    "te": {
        "qqbJl0SiVAY": {
            "title": "మధు కైటభ వధ | Madhu Kaitabha Vadh Telugu — శ్రీమద్ దేవీ భాగవతం మహామాయ!",
            "en_lead": "Experience the sacred Srimad Devi Bhagavatam episode of Madhu Kaitabha Vadh and the divine manifestation of Adi Parashakti Mahamaya awakening Lord Maha Vishnu. Narrated in pure Telugu on Guru Kula Desham.",
            "hashtags": ["#MadhuKaitabhaVadh", "#DeviBhagavatamTelugu", "#AdiParashakti", "#Mahamaya", "#TeluguPuranaKathalu", "#DharmaKathalu", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "మధు కైటభ వధ", "Madhu Kaitabha Vadh Telugu", "Srimad Devi Bhagavatam Telugu", "Adi Parashakti Mahamaya",
                "Devi Bhagavatam Stories Telugu", "Amma Vari Kathalu", "Lord Vishnu Brahma Story",
                "Telugu Purana Kathalu", "Dharma Niti Kathalu", "Sanatana Dharma Telugu",
                "Telugu Devotional", "Gurukula Desham", "Guru Kula Desham",
                "శ్రీమద్ దేవీ భాగవతం", "సనాతన ధర్మం",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["te"], DHARMA_KATHA_PLAYLIST["te"]],
        },
        "DpcPCzrmXaI": {
            "title": "రక్తబీజ వధ | Raktabija Vadh Telugu — శ్రీమద్ దేవీ భాగవతం భద్రకాళి తత్వం!",
            "en_lead": "Discover the deep spiritual philosophy of Raktabija Vadh in Srimad Devi Bhagavatam — how Maa Bhadrakali conquered endless desires and restless thoughts. Narrated in pure Telugu on Guru Kula Desham.",
            "hashtags": ["#RaktabijaVadh", "#DeviBhagavatamTelugu", "#Bhadrakali", "#DeviMahatmyam", "#TeluguPuranaKathalu", "#DharmaKathalu", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "రక్తబీజ వధ", "Raktabija Vadh Telugu", "Bhadrakali Story Telugu", "Srimad Devi Bhagavatam Telugu",
                "Devi Bhagavatam Stories Telugu", "Durga Saptashati Telugu", "Kali Mata Philosophy",
                "Telugu Purana Kathalu", "Dharma Niti Kathalu", "Sanatana Dharma Telugu",
                "Telugu Devotional", "Gurukula Desham", "Guru Kula Desham",
                "శ్రీమద్ దేవీ భాగవతం", "భద్రకాళి కథ",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["te"], DHARMA_KATHA_PLAYLIST["te"]],
        },
        "8GpyoyB10dc": {
            "title": "సుదర్శన రాజు కథ | King Sudarshana Devi Bhagavatam Telugu — భువనేశ్వరి కృప!",
            "en_lead": "Listen to the inspiring Srimad Devi Bhagavatam story of Prince Sudarshana — how steadfast devotion to Maa Bhuvaneshwari turned exile into sovereign grace. Narrated in pure Telugu on Guru Kula Desham.",
            "hashtags": ["#SudarshanaRaju", "#DeviBhagavatamTelugu", "#BhuvaneshwariDevi", "#NavaratriKathalu", "#TeluguPuranaKathalu", "#DharmaKathalu", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "సుదర్శన రాజు కథ", "King Sudarshana Story Telugu", "Bhuvaneshwari Devi Story", "Srimad Devi Bhagavatam Telugu",
                "Devi Bhagavatam Stories Telugu", "Devi Bhakti Stories Telugu", "Ayodhya Suryavansha",
                "Telugu Purana Kathalu", "Dharma Niti Kathalu", "Sanatana Dharma Telugu",
                "Telugu Devotional", "Gurukula Desham", "Guru Kula Desham",
                "శ్రీమద్ దేవీ భాగవతం", "భువనేశ్వరి అమ్మవారు",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["te"], DHARMA_KATHA_PLAYLIST["te"]],
        },
        "sjQ3uDIOaQA": {
            "title": "మహిషాసుర మర్దిని | Mahishasura Mardini Telugu — శ్రీమద్ దేవీ భాగవతం కథ!",
            "en_lead": "Explore the timeless Srimad Devi Bhagavatam story of Maa Durga Mahishasura Mardini — the victory of divine consciousness over shape-shifting ego. Narrated in pure Telugu on Guru Kula Desham.",
            "hashtags": ["#MahishasuraMardini", "#DeviBhagavatamTelugu", "#DurgaDevi", "#DasaraNavaratri", "#TeluguPuranaKathalu", "#DharmaKathalu", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "మహిషాసుర మర్దిని", "Mahishasura Mardini Story Telugu", "Durga Devi Story Telugu", "Srimad Devi Bhagavatam Telugu",
                "Devi Bhagavatam Stories Telugu", "Mahishasura Vadh Telugu", "Shakti Peetham Telugu",
                "Telugu Purana Kathalu", "Dharma Niti Kathalu", "Sanatana Dharma Telugu",
                "Telugu Devotional", "Gurukula Desham", "Guru Kula Desham",
                "శ్రీమద్ దేవీ భాగవతం", "దుర్గాదేవి కథ",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["te"], DHARMA_KATHA_PLAYLIST["te"]],
        },
        "XuIuRi8ShBA": {
            "title": "శుంభ నిశుంభ వధ | Shumbha Nishumbha Vadh Telugu — శ్రీమద్ దేవీ భాగవతం!",
            "en_lead": "Discover the non-dual wisdom of Shumbha Nishumbha Vadh from Srimad Devi Bhagavatam — Maa Kaushiki dissolving the illusion of 'I' and 'mine'. Narrated in pure Telugu on Guru Kula Desham.",
            "hashtags": ["#ShumbhaNishumbhaVadh", "#DeviBhagavatamTelugu", "#KaushikiDevi", "#DeviMahatmyam", "#TeluguPuranaKathalu", "#DharmaKathalu", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "శుంభ నిశుంభ వధ", "Shumbha Nishumbha Vadh Telugu", "Kaushiki Devi Story", "Srimad Devi Bhagavatam Telugu",
                "Devi Bhagavatam Stories Telugu", "Devi Mahatmyam Telugu", "Adi Shakti Wisdom",
                "Telugu Purana Kathalu", "Dharma Niti Kathalu", "Sanatana Dharma Telugu",
                "Telugu Devotional", "Gurukula Desham", "Guru Kula Desham",
                "శ్రీమద్ దేవీ భాగవతం", "కౌశికీ దేవి",
            ],
            "playlists": [DEVI_BHAGAVATAM_PLAYLIST["te"], DHARMA_KATHA_PLAYLIST["te"]],
        },
        "SnOV5PHWgOs": {
            "playlists": [DHARMA_KATHA_PLAYLIST["te"]],
            "keep_existing_text": True,
        },
        "MZL7TCjzujM": {
            "playlists": [MASTER_TEMPLE_PLAYLIST["te"], DEITY_META["te"]["shiva"]["playlist"]],
            "keep_existing_text": True,
        },
    },
}


def build_plan_for_video(lang: str, video: dict[str, Any]) -> dict[str, Any]:
    vid = video["id"]
    sn = video["snippet"]
    orig_title = sn["title"]
    orig_desc = sn.get("description", "")
    orig_tags = sn.get("tags") or []
    orig_cat = sn.get("categoryId", "")
    orig_dl = sn.get("defaultLanguage", "")
    orig_dal = sn.get("defaultAudioLanguage", "")

    spec_special = SPECIAL_VIDEO_SPECS[lang].get(vid)
    if spec_special and spec_special.get("keep_existing_text"):
        return {
            "vid": vid,
            "update_text": False,
            "need_cat27": orig_cat != "27",
            "need_lang": orig_dl != lang or orig_dal != lang,
            "playlists": spec_special["playlists"],
            "title": orig_title,
        }

    if spec_special:
        new_title = spec_special["title"][:98]
        new_desc = build_upgraded_description(orig_desc, spec_special["en_lead"], spec_special["hashtags"], lang)
        new_tags = trim_tags_to_limit(spec_special["tags"], 480)
        assert_zero_cta(new_title, f"{lang}.{vid}.title")
        assert_script_purity(new_title, lang, f"{lang}.{vid}.title")
        return {
            "vid": vid,
            "update_text": True,
            "title": new_title,
            "description": new_desc,
            "tags": new_tags,
            "need_cat27": orig_cat != "27",
            "need_lang": orig_dl != lang or orig_dal != lang,
            "playlists": spec_special["playlists"],
        }

    # Match against 108-temple catalog
    catalog = HINDI_108_TEMPLES if lang == "hi" else TELUGU_108_TEMPLES
    hit = None
    for entry in catalog:
        deity_k, slug, place_loc, state_loc, en_name, wiki, hook = entry
        if place_loc in orig_title or place_loc in orig_desc or en_name.split(",")[0].lower() in (orig_title + " " + orig_desc).lower():
            hit = entry
            break

    if not hit:
        return {
            "vid": vid,
            "update_text": False,
            "need_cat27": orig_cat != "27",
            "need_lang": orig_dl != lang or orig_dal != lang,
            "playlists": [MASTER_TEMPLE_PLAYLIST[lang]],
            "title": orig_title,
        }

    deity_k, slug, place_loc, state_loc, en_name, wiki, hook = hit
    dmeta = DEITY_META[lang][deity_k]
    playlists = [MASTER_TEMPLE_PLAYLIST[lang], dmeta["playlist"]]

    # Check if already bilingual-optimized (has English in title AND >=14 tags AND English lead in desc)
    already_good_text = (
        bool(re.search(r"[A-Za-z]{4,}", orig_title))
        and len(orig_tags) >= 14
        and bool(re.search(r"[A-Za-z]{4,}\s+[A-Za-z]{4,}\s+[A-Za-z]{4,}", orig_desc))
        and not ("मंदिर मंदिर" in orig_title or "క్షేత్రం క్షేత్ర" in orig_title)
    )
    if already_good_text:
        return {
            "vid": vid,
            "update_text": False,
            "need_cat27": orig_cat != "27",
            "need_lang": orig_dl != lang or orig_dal != lang,
            "playlists": playlists,
            "title": orig_title,
        }

    en_short = en_name.split("(")[0].strip()
    en_slug = re.sub(r"[^A-Za-z0-9]", "", en_short.split(",")[0])[:26]
    state_en = en_name.split(",")[-1].strip() if "," in en_name else ""

    if lang == "hi":
        tail = "प्राचीन मंदिर रहस्य!" if "मंदिर" in place_loc else "प्राचीन मंदिर इतिहास!"
        cand = f"{place_loc} | {en_short} — {tail}"
        if len(cand) > 98:
            cand = f"{place_loc} | {en_short.split(',')[0].strip()} — {tail}"
        if len(cand) > 98:
            cand = f"{place_loc} | {en_short.split(',')[0].strip()}"[:98].rstrip(" |-")
        en_lead = (
            f"Discover the ancient history, Puranic legend, sacred architecture, and pilgrimage guide of "
            f"{en_name} ({state_loc}). Narrated in pure Hindi on Guru Kula Desh."
        )
        hashtags = [
            f"#{en_slug}" if en_slug else "#IndianTemples",
            f"#{dmeta['tag']}",
            "#TempleHistoryHindi",
            "#MandirRahasya",
            "#AncientIndianTemples",
            "#IndianTemples",
            "#SanatanDharma",
            "#GurukulaDesh",
        ]
        tags = [
            place_loc,
            en_short,
            f"{en_short.split(',')[0].strip()} History Hindi",
            f"{en_short.split(',')[0].strip()} Mystery",
            state_loc,
            f"{state_en} Temples" if state_en else "North India Temples",
            "Temple History Hindi",
            "Mandir Itihas",
            "Prachin Mandir Rahasya",
            "Ancient Indian Temples",
            "Hindu Temple Architecture",
            dmeta["label"],
            "Sanatan Dharma",
            "Indian Heritage",
            "Gurukula Desh",
            "Guru Kula Desh",
            "मंदिर इतिहास और रहस्य",
            "सनातन धर्म",
        ]
    else:
        tail = "ప్రాచీన ఆలయ రహస్యం!" if "క్షేత్ర" in place_loc else "ప్రాచీన క్షేత్ర చరిత్ర!"
        cand = f"{place_loc} | {en_short} — {tail}"
        if len(cand) > 98:
            cand = f"{place_loc} | {en_short.split(',')[0].strip()} — {tail}"
        if len(cand) > 98:
            cand = f"{place_loc} | {en_short.split(',')[0].strip()}"[:98].rstrip(" |-")
        en_lead = (
            f"Discover the ancient history, sthala puranam, temple architecture, and darshan guide of "
            f"{en_name} ({state_loc}). Narrated in pure Telugu on Guru Kula Desham."
        )
        hashtags = [
            f"#{en_slug}" if en_slug else "#TeluguTemples",
            f"#{dmeta['tag']}",
            "#TeluguTempleHistory",
            "#KshetraCharitra",
            "#AlayaRahasyalu",
            "#IndianTemples",
            "#SanatanaDharma",
            "#GurukulaDesham",
        ]
        tags = [
            place_loc,
            en_short,
            f"{en_short.split(',')[0].strip()} Telugu",
            f"{en_short.split(',')[0].strip()} History",
            state_loc,
            "Andhra Pradesh Temples",
            "Telangana Temples",
            "Telugu Temple History",
            "Kshetra Charitra",
            "Alaya Rahasyalu",
            "Ancient Temples Telugu",
            "Hindu Temples India",
            dmeta["label"],
            "Sanatana Dharma Telugu",
            "Indian Heritage",
            "Gurukula Desham",
            "Guru Kula Desham",
            "క్షేత్ర చరిత్ర మరియు రహస్యాలు",
            "సనాతన ధర్మం",
        ]

    new_desc = build_upgraded_description(orig_desc, en_lead, hashtags, lang)
    new_tags = trim_tags_to_limit(tags, 480)
    assert_zero_cta(cand, f"{lang}.{vid}.title")
    assert_script_purity(cand, lang, f"{lang}.{vid}.title")
    return {
        "vid": vid,
        "update_text": True,
        "title": cand,
        "description": new_desc,
        "tags": new_tags,
        "need_cat27": orig_cat != "27",
        "need_lang": orig_dl != lang or orig_dal != lang,
        "playlists": playlists,
    }


def assign_video_playlists_in_studio(page: Any, wanted_playlists: list[str]) -> list[str]:
    """Open Playlists dropdown on Studio /video/<id>/edit, create missing playlists if needed, check all wanted ones, click Done."""
    if not wanted_playlists:
        return []
    trig = page.locator("ytcp-video-metadata-playlists ytcp-dropdown-trigger, ytcp-video-metadata-playlists #trigger").first
    if trig.count() == 0:
        return []
    trig.scroll_into_view_if_needed()
    trig.click()
    page.wait_for_timeout(1400)

    checked: list[str] = []
    for pl_title in wanted_playlists:
        # Check if checkbox exists matching pl_title
        found = page.evaluate(
            """(target) => {
                const dlg = document.querySelector('ytcp-playlist-dialog');
                if (!dlg) return 'no_dlg';
                const items = Array.from(dlg.querySelectorAll('li, ytcp-ve, tp-yt-paper-checkbox, ytcp-checkbox-lit'));
                const labels = Array.from(dlg.querySelectorAll('label, span.label, .checkbox-label'));
                for (const lb of labels) {
                    const txt = (lb.innerText || lb.textContent || '').trim();
                    if (txt === target) {
                        const row = lb.closest('li') || lb.parentElement;
                        const chk = row ? row.querySelector('ytcp-checkbox-lit, tp-yt-paper-checkbox, input[type="checkbox"]') : null;
                        if (chk) {
                            const isChecked = chk.getAttribute('aria-checked') === 'true' || chk.hasAttribute('checked') || chk.checked === true;
                            if (!isChecked) {
                                chk.scrollIntoView({block: 'center'});
                                chk.click();
                                return 'clicked';
                            }
                            return 'already';
                        }
                    }
                }
                return 'missing';
            }""",
            pl_title,
        )
        if found in ("clicked", "already"):
            checked.append(pl_title)
            page.wait_for_timeout(350)
            continue

        if found == "missing":
            # Create the missing playlist inside Studio playlist dialog
            new_btn = page.locator("ytcp-playlist-dialog ytcp-button:has-text('New playlist'), ytcp-playlist-dialog button:has-text('New playlist')").first
            if new_btn.count() > 0 and new_btn.is_visible():
                new_btn.click()
                page.wait_for_timeout(800)
                sub_new = page.locator("tp-yt-paper-item:has-text('New playlist')").first
                if sub_new.count() > 0 and sub_new.is_visible():
                    sub_new.click()
                    page.wait_for_timeout(1200)
                t_in = page.locator("ytcp-playlist-creation-dialog #title-textarea #textbox, ytcp-playlist-dialog textarea, ytcp-playlist-dialog #create-playlist-form #textbox").first
                if t_in.count() > 0 and t_in.is_visible():
                    t_in.click()
                    page.keyboard.insert_text(pl_title)
                    page.wait_for_timeout(500)
                    cr_btn = page.locator("ytcp-playlist-creation-dialog ytcp-button#create-button, ytcp-playlist-dialog ytcp-button:has-text('Create')").last
                    if cr_btn.count() > 0 and cr_btn.is_visible():
                        cr_btn.click()
                        page.wait_for_timeout(2400)
                        # Newly created playlist is auto-checked!
                        checked.append(pl_title)

    done_btn = page.locator("ytcp-playlist-dialog ytcp-button.done-button, ytcp-playlist-dialog ytcp-button:has-text('Done')").last
    if done_btn.count() > 0 and done_btn.is_visible():
        done_btn.click()
        page.wait_for_timeout(900)
    return checked


def apply_video_plan(page: Any, lang: str, plan: dict[str, Any]) -> dict[str, Any]:
    vid = plan["vid"]
    lang_name = CHANNEL_SEO[lang]["lang_name"]
    edit_url = f"https://studio.youtube.com/video/{vid}/edit"
    page.goto(edit_url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4600)

    tag_count = -1
    if plan["update_text"]:
        tbox = page.locator("#title-textarea #textbox").first
        tbox.wait_for(state="visible", timeout=20000)
        tbox.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.insert_text(plan["title"])
        page.wait_for_timeout(400)

        dbox = page.locator("#description-textarea #textbox").first
        dbox.scroll_into_view_if_needed()
        dbox.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.insert_text(plan["description"])
        page.wait_for_timeout(400)

    # Playlists assignment
    pls_done = assign_video_playlists_in_studio(page, plan.get("playlists") or [])

    # Expand "Show more" if we need Tags, Category=Education, or Language
    if plan["update_text"] or plan["need_cat27"] or plan["need_lang"]:
        toggle = page.locator("ytcp-button#toggle-button").first
        if toggle.count() > 0 and toggle.is_visible():
            toggle.scroll_into_view_if_needed()
            toggle.click()
            page.wait_for_timeout(1100)

    if plan["update_text"]:
        tag_count = replace_chip_bar(page, "ytcp-form-input-container#tags-container", plan["tags"])

    cat_ok = True
    if plan["need_cat27"]:
        cat_sel = page.locator("ytcp-form-select#category, ytcp-video-metadata-editor-advanced ytcp-form-select").filter(has_text="Category").first
        if cat_sel.count() == 0:
            cat_sel = page.locator("#category ytcp-dropdown-trigger, ytcp-form-select#category-select").first
        if cat_sel.count() > 0:
            if "Education" not in (cat_sel.inner_text() or ""):
                cat_ok = select_ytcp_dropdown_option(page, cat_sel, ("Education",))

    lang_ok = True
    if plan["need_lang"]:
        vl_sel = page.locator("ytcp-form-select#language-input, ytcp-video-metadata-editor-advanced ytcp-form-select").filter(has_text="Video language").first
        if vl_sel.count() > 0 and lang_name not in (vl_sel.inner_text() or ""):
            lang_ok = select_ytcp_dropdown_option(page, vl_sel, (lang_name,))
        td_sel = page.locator("ytcp-video-metadata-editor-advanced ytcp-form-select").filter(has_text="Title and description language").first
        if td_sel.count() > 0 and lang_name not in (td_sel.inner_text() or ""):
            select_ytcp_dropdown_option(page, td_sel, (lang_name,))

    save_btn = page.locator("ytcp-button#save-button, ytcp-button#save").first
    saved = False
    if save_btn.count() > 0 and save_btn.get_attribute("aria-disabled") != "true":
        save_btn.scroll_into_view_if_needed()
        save_btn.click()
        page.wait_for_timeout(4200)
        saved = True

    return {
        "vid": vid,
        "saved": saved,
        "updated_text": plan["update_text"],
        "tags": tag_count,
        "cat_ok": cat_ok,
        "lang_ok": lang_ok,
        "playlists": pls_done,
        "title": plan["title"],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit-json", required=True)
    ap.add_argument("--lang", choices=["hi", "te", "all"], default="all")
    ap.add_argument("--apply-channel-settings", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    audit = json.loads(Path(args.audit_json).read_text(encoding="utf-8"))
    langs = ["hi", "te"] if args.lang == "all" else [args.lang]

    plans: dict[str, list[dict[str, Any]]] = {}
    for lg in langs:
        plans[lg] = [build_plan_for_video(lg, v) for v in audit[lg]["videos"]]
        ut = sum(1 for p in plans[lg] if p["update_text"])
        uc = sum(1 for p in plans[lg] if p["need_cat27"])
        print(f"[SEO Plan {lg.upper()}] Total={len(plans[lg])} | text+tags_upgrade={ut} | cat27_fix={uc}", flush=True)

    if args.dry_run:
        for lg in langs:
            for p in plans[lg][:8]:
                print(f"  [{lg}] {p['vid']} txt={p['update_text']} cat27={p['need_cat27']} pls={len(p['playlists'])} | {p['title']}", flush=True)
        return

    report: dict[str, Any] = {}
    tmp_profile = Path(tempfile.mkdtemp(prefix="yt_all_reg_seo_"))
    chrome_proc = None
    try:
        chrome_proc, cdp_url = launch_muted_studio_chrome(tmp_profile)
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(cdp_url)
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()

            for lg in langs:
                report[lg] = {"videos": []}
                if args.apply_channel_settings:
                    report[lg]["channel"] = apply_channel_profile_and_settings(page, lg)
                for idx, pl in enumerate(plans[lg], 1):
                    try:
                        rec = apply_video_plan(page, lg, pl)
                        report[lg]["videos"].append(rec)
                        print(
                            f"  [{lg.upper()} {idx:02d}/{len(plans[lg])}] {pl['vid']} saved={rec['saved']} txt={rec['updated_text']} cat={rec['cat_ok']} pls={len(rec['playlists'])} | {rec['title'][:58]}",
                            flush=True,
                        )
                    except Exception as exc:
                        print(f"  [{lg.upper()} {idx:02d} ERR] {pl['vid']}: {exc}", flush=True)
                        report[lg]["videos"].append({"vid": pl["vid"], "error": str(exc)})
    finally:
        if chrome_proc:
            chrome_proc.terminate()
            try:
                chrome_proc.wait(timeout=5)
            except Exception:
                chrome_proc.kill()
        shutil.rmtree(tmp_profile, ignore_errors=True)

    rep_path = Path(args.audit_json).with_name("regional_full_seo_report.json")
    rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n[DONE] Full Regional SEO & Playlists Report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()

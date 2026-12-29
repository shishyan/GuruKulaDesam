#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Non-Tamil Audience SEO, Tagging, Hashtags & Language Optimizer for:
  - `@gurukuladesh`   (Hindi,  UCcXkGJTnuIt6vvxLuHHnvSw)
  - `@gurukuladesham` (Telugu, UClZW0b1C8ff-ripxIkxmAkw)

Fixes:
  1. Channel Settings: Country = India, rich bilingual Channel Keywords (~470 chars),
     Upload Defaults (Category=Education, Video Language=Hindi/Telugu, Default Tags).
  2. Channel Profile Description: Bilingual Native + English/Hinglish/Tenglish overview
     + top discovery hashtags (Zero-CTA, Zero-Tamil, Script-Pure).
  3. All 32 Live Videos (16 Hindi + 16 Telugu):
     - Clean bilingual Titles (<= 98 chars, no duplicate "मंदिर मंदिर", includes English name)
     - Bilingual Descriptions (preserves Chapters + adds English/Hinglish/Tenglish lead + 8-10 hashtags)
     - Full 18-24 high-intent SEO Tags (~450-490 chars)
     - Fixes Video Language & Title/Desc Language (eliminates `ta` Tamil audio language bug on Hindi videos!)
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

SNAPSHOT_PATH = Path(
    "/home/shishyan/.gemini/antigravity/brain/6cd15496-20ac-46b6-9b0b-5c294ee7f913/scratch/regional_live_snapshot.json"
)
REPORT_PATH = Path(
    "/home/shishyan/.gemini/antigravity/brain/6cd15496-20ac-46b6-9b0b-5c294ee7f913/scratch/regional_seo_apply_report.json"
)

FORBIDDEN_CTA_TOKENS = (
    "subscribe",
    "smash that like",
    "hit the bell",
    "click the bell",
    "leave a comment",
    "comment below",
    "follow for more",
    "सब्स्क्राइब",
    "सब्सक्राइब",
    "बेल आइकन",
    "సబ్‌స్క్రైబ్",
    "సబ్స్క్రైబ్",
    "బెల్ ఐకాన్",
    "சப்ஸ்கிரைப்",
)


def assert_zero_cta(text: str, ctx: str) -> None:
    low = (text or "").lower()
    for kw in FORBIDDEN_CTA_TOKENS:
        if kw.lower() in low:
            raise AssertionError(f"Zero-CTA violation in {ctx}: {kw!r}")


def assert_script_purity(text: str, lang: str, ctx: str) -> None:
    # Zero Tamil on non-Tamil regional channels
    tamil = re.findall(r"[\u0B80-\u0BFF]+", text or "")
    if tamil:
        raise AssertionError(f"Tamil script found in {lang} {ctx}: {tamil[:3]}")
    if lang == "te":
        bad = re.findall(r"[\u0900-\u097F]+", text or "")
        if bad:
            raise AssertionError(f"Devanagari found in Telugu {ctx}: {bad[:3]}")
    elif lang == "hi":
        bad = re.findall(r"[\u0C00-\u0C7F]+", text or "")
        if bad:
            raise AssertionError(f"Telugu found in Hindi {ctx}: {bad[:3]}")


def trim_tags_to_limit(tags: list[str], max_chars: int = 485) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    total = 0
    for t in tags:
        t = t.strip()
        if not t:
            continue
        k = t.lower()
        if k in seen:
            continue
        add_len = len(t) + (2 if out else 0)
        if total + add_len > max_chars:
            continue
        out.append(t)
        seen.add(k)
        total += add_len
    return out


CHANNEL_SEO: dict[str, dict[str, Any]] = {
    "hi": {
        "handle": "@gurukuladesh",
        "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
        "lang_name": "Hindi",
        "description": (
            "ईश्वर को प्रथम प्रणाम।\n\n"
            "यह भारतवर्ष एक समय गुरुकुल देश के रूप में ज्ञान और धर्म से आलोकित था। "
            "उसी सनातन ज्ञान, धर्म और प्राचीन मंदिर गौरव का स्मरण कराने का यह विनम्र प्रयास है।\n\n"
            "Guru Kula Desh (Hindi) brings authentic documentaries on Ancient Indian Temples, "
            "Jyotirlingas, Shakti Peethas, Mandir Itihas & Rahasya, Upanishads, Puranic Dharma Katha, "
            "and Bharatiya temple architecture in pure Hindi.\n\n"
            "प्रमुख श्रृंखलाएँ:\n"
            "• मंदिर इतिहास और रहस्य — Jyotirlinga, Char Dham, Shakti Peeth & Ancient Temples\n"
            "• धर्म और नीति कथा — Upanishads, Mahabharata & Puranic Wisdom Stories\n"
            "• देव कृतज्ञता और पावन दर्शन — Vedic Heritage & Sacred Pilgrimage Guides\n\n"
            "जय भारत गुरुकुल देश। https://gurukuladesam.com\n"
            "#GurukulaDesh #IndianTemples #TempleHistoryHindi #MandirRahasya #SanatanDharma"
        ),
        "keywords": [
            "Guru Kula Desh",
            "Gurukula Desh",
            "गुरुकुल देश",
            "Indian Temple History",
            "Temple History Hindi",
            "Mandir Itihas",
            "Prachin Mandir Rahasya",
            "Ancient Indian Temples",
            "Hindu Temples Hindi",
            "Jyotirlinga Katha",
            "Shakti Peeth",
            "Char Dham",
            "Sanatan Dharma",
            "Puranik Katha",
            "Upanishad Hindi",
            "Kashi Vishwanath",
            "Somnath Temple",
            "Dharma Katha",
            "Indian Heritage",
            "Hindu Architecture",
            "मंदिर इतिहास और रहस्य",
            "सनातन धर्म",
        ],
        "default_tags": [
            "Guru Kula Desh",
            "Gurukula Desh",
            "गुरुकुल देश",
            "Temple History Hindi",
            "Indian Temple History",
            "Mandir Itihas",
            "Prachin Mandir",
            "Ancient Indian Temples",
            "Hindu Temples",
            "Sanatan Dharma",
            "Puranik Katha",
            "Indian Heritage",
            "Mandir Rahasya",
            "मंदिर इतिहास और रहस्य",
            "सनातन धर्म",
        ],
    },
    "te": {
        "handle": "@gurukuladesham",
        "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
        "lang_name": "Telugu",
        "description": (
            "భగవంతునికి ప్రథమ కృతజ్ఞతలు.\n\n"
            "ఈ భరతవర్షం ఒకప్పుడు గురుకుల దేశంగా విరాజిల్లింది. ఆ సనాతన ధర్మ వైభవాన్ని, "
            "ఆలయ సంస్కృతిని మరియు ఆధ్యాత్మిక జ్ఞానాన్ని తరతరాలకు గుర్తుచేయడమే ఈ ప్రయత్నం.\n\n"
            "Guru Kula Desham (Telugu) brings authentic documentaries on Ancient Indian & Telugu Temples, "
            "Kshetra Charitra, Alaya Rahasyalu, Jyotirlingas, Shakti Peethas, Puranic Dharma Kathalu, "
            "and Sanatana Dharma heritage in pure Telugu.\n\n"
            "ప్రధాన ధారావాహికలు:\n"
            "• క్షేత్ర చరిత్ర మరియు రహస్యాలు — Tirumala, Srisailam, Shakti Peethas & Ancient Temples\n"
            "• ధర్మ నీతి కథలు — Puranas, Bhagavatam, Upanishads & Itihasa Wisdom Stories\n"
            "• దైవ కృతజ్ఞత మరియు పుణ్య దర్శనం — Sacred Pilgrimage & Temple Architecture Guides\n\n"
            "వర్ధిల్లు భరత గురుకుల దేశం. https://gurukuladesam.com\n"
            "#GurukulaDesham #TeluguTempleHistory #KshetraCharitra #SanatanaDharma #IndianTemples"
        ),
        "keywords": [
            "Guru Kula Desham",
            "Gurukula Desham",
            "గురుకుల దేశం",
            "Telugu Temple History",
            "Kshetra Charitra",
            "Alaya Rahasyalu",
            "Ancient Temples Telugu",
            "Hindu Temples India",
            "Tirumala Tirupati",
            "Srisailam Jyotirlinga",
            "Shakti Peetham Telugu",
            "Sanatana Dharma Telugu",
            "Telugu Purana Kathalu",
            "Dharma Kathalu",
            "Andhra Pradesh Temples",
            "Telangana Temples",
            "Indian Heritage Telugu",
            "Bhakti Stories Telugu",
            "క్షేత్ర చరిత్ర మరియు రహస్యాలు",
            "సనాతన ధర్మం",
        ],
        "default_tags": [
            "Guru Kula Desham",
            "Gurukula Desham",
            "గురుకుల దేశం",
            "Telugu Temple History",
            "Kshetra Charitra",
            "Alaya Rahasyalu",
            "Ancient Temples Telugu",
            "Hindu Temples India",
            "Sanatana Dharma",
            "Telugu Devotional",
            "Andhra Pradesh Temples",
            "Telangana Temples",
            "Indian Heritage",
            "క్షేత్ర చరిత్ర మరియు రహస్యాలు",
            "సనాతన ధర్మం",
        ],
    },
}


# Per-video non-Tamil SEO specs: vid -> (title, english_lead, hashtags, tags)
VIDEO_SEO: dict[str, dict[str, dict[str, Any]]] = {
    "hi": {
        "jAFKL8z9phE": {
            "title": "मसरूर एकाश्म पाषाण मंदिर | Masrur Rock Cut Temple Himachal — एक चट्टान से बना रहस्यमय मंदिर!",
            "en_lead": "Discover the extraordinary history and monolithic Nagara architecture of Masrur Rock Cut Temple (Himalayan Pyramids) in Kangra, Himachal Pradesh — carved from a single mountain rock in the 8th century. Narrated in pure Hindi.",
            "hashtags": ["#MasrurRockCutTemple", "#HimachalPradeshTemples", "#AncientIndianTemples", "#TempleHistoryHindi", "#MandirRahasya", "#LordShiva", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "मसरूर एकाश्म पाषाण मंदिर", "Masrur Rock Cut Temple", "Masrur Temple Himachal Pradesh",
                "Kangra Temples", "Himalayan Pyramids", "Monolithic Temple India", "Rock Cut Temple India",
                "Ancient Shiva Temple", "Temple History Hindi", "Mandir Itihas", "Prachin Mandir Rahasya",
                "Ancient Indian Temples", "Hindu Temple Architecture", "Nagara Architecture",
                "Himachal Heritage", "Sanatan Dharma", "Indian History Hindi", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "IwRoBsuKTkw": {
            "title": "मार्तंड सूर्य मंदिर कश्मीर | Martand Sun Temple Kashmir — सम्राट ललितादित्य का अद्भुत गौरव!",
            "en_lead": "Explore the glorious history, Surya devotion, and architectural brilliance of the 8th-century Martand Sun Temple in Anantnag, Jammu & Kashmir, built by Emperor Lalitaditya Muktapida. Narrated in pure Hindi.",
            "hashtags": ["#MartandSunTemple", "#KashmirTemples", "#Lalitaditya", "#SunTempleIndia", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "मार्तंड सूर्य मंदिर", "Martand Sun Temple", "Martand Sun Temple Kashmir",
                "Anantnag Kashmir Temple", "Emperor Lalitaditya", "Karkota Dynasty", "Ancient Sun Temples India",
                "Kashmir Hindu Heritage", "Surya Mandir History", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Hindu Architecture",
                "Sanatan Dharma", "Indian History Hindi", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "Cm1pJkQ2-I0": {
            "title": "कार्तिक स्वामी मंदिर हिमालय | Kartik Swami Temple Uttarakhand — क्रौंच पर्वत शिखर का रहस्य!",
            "en_lead": "Journey to Kartik Swami Temple perched atop Kronch Parvat in Rudraprayag, Uttarakhand — North India's iconic 360-degree Himalayan shrine dedicated to Lord Kartikeya (Skanda). Narrated in pure Hindi.",
            "hashtags": ["#KartikSwamiTemple", "#UttarakhandTemples", "#LordKartikeya", "#HimalayanTemples", "#TempleHistoryHindi", "#MandirRahasya", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "कार्तिक स्वामी मंदिर", "Kartik Swami Temple", "Kartik Swami Temple Rudraprayag",
                "Kartik Swami Uttarakhand", "Kronch Parvat Temple", "Lord Kartikeya Temple North India",
                "Uttarakhand Pilgrimage", "Himalayan Temples", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Hindu Pilgrimage",
                "Sanatan Dharma", "Indian Heritage", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "55cCttAWcYo": {
            "title": "उनाकोटी शैलकृत गणेश त्रिपुरा | Unakoti Tripura — एक करोड़ में एक कम मूर्तियों का रहस्य!",
            "en_lead": "Uncover the ancient mystery of Unakoti in Tripura — colossal 7th–9th century rock-cut sculptures of Lord Shiva and Ganesha carved into misty jungle cliffs and waterfalls. Narrated in pure Hindi.",
            "hashtags": ["#UnakotiTripura", "#UnakotiMystery", "#LordGanesha", "#NortheastIndiaTemples", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "उनाकोटी त्रिपुरा", "Unakoti Tripura", "Unakoti Rock Cut Sculptures",
                "Unakoti Mystery Hindi", "Unakoti Ganesha", "Unakoti Shiva", "Tripura Ancient Heritage",
                "Northeast India Temples", "Rock Cut Temples India", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Hindu Heritage",
                "Sanatan Dharma", "Indian History Hindi", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "4Jzub3aAIY8": {
            "title": "माँ मुंडेश्वरी मंदिर बिहार | Maa Mundeshwari Temple — विश्व का प्राचीनतम जीवंत शक्ति मंदिर!",
            "en_lead": "Discover Maa Mundeshwari Devi Temple on Mundeshwari Hill in Kaimur, Bihar — celebrated as one of the world's oldest continuously worshipped octagonal stone temples (2nd–4th century CE). Narrated in pure Hindi.",
            "hashtags": ["#MundeshwariTemple", "#OldestTempleInWorld", "#BiharTemples", "#ShaktiPeeth", "#TempleHistoryHindi", "#MandirRahasya", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "माँ मुंडेश्वरी मंदिर", "Maa Mundeshwari Temple", "Mundeshwari Temple Bihar",
                "Kaimur Bihar Temple", "Oldest Functional Temple in the World", "Octagonal Hindu Temple",
                "Chaturmukha Shivalinga", "Shakti Mandir India", "Ancient Devi Temple",
                "Temple History Hindi", "Mandir Itihas", "Prachin Mandir Rahasya",
                "Ancient Indian Temples", "Sanatan Dharma", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "JAX8oecrHLc": {
            "title": "भीतरगाँव गुप्त ईंट मंदिर | Bhitargaon Gupta Temple Kanpur — 1500 वर्ष प्राचीन ईंट वास्तुकला!",
            "en_lead": "Explore the 5th-century Bhitargaon Brick Temple in Kanpur Dehat, Uttar Pradesh — the oldest surviving terracotta-adorned Gupta Empire brick shikhara temple in India. Narrated in pure Hindi.",
            "hashtags": ["#BhitargaonTemple", "#GuptaArchitecture", "#KanpurHeritage", "#AncientIndianTemples", "#TempleHistoryHindi", "#MandirRahasya", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "भीतरगाँव गुप्त मंदिर", "Bhitargaon Temple", "Bhitargaon Brick Temple Kanpur",
                "Gupta Empire Architecture", "Oldest Brick Temple India", "Terracotta Temple India",
                "Uttar Pradesh Ancient Temples", "Nagara Shikhara Origin", "Temple History Hindi",
                "Mandir Itihas", "Prachin Mandir Rahasya", "Ancient Indian Temples",
                "Indian History Hindi", "Sanatan Dharma", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "JP2lZUPWeqY": {
            "title": "ककनमठ शिव मंदिर सिहोनिया | Kakanmath Temple Morena — बिना चूने-गारे के 1000 वर्ष अडिग रहस्य!",
            "en_lead": "Uncover the architectural marvel of the 11th-century Kakanmath Shiva Temple in Sihoniya, Morena, Madhya Pradesh — built by Kachchhapaghata King Kirttiraja using interlocking dry stone without mortar. Narrated in pure Hindi.",
            "hashtags": ["#KakanmathTemple", "#MorenaTemples", "#MadhyaPradeshTemples", "#ShivaTempleMystery", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "ककनमठ शिव मंदिर", "Kakanmath Temple", "Kakanmath Temple Morena",
                "Sihoniya Madhya Pradesh", "Temple Built Without Mortar", "Kachchhapaghata Dynasty",
                "Ancient Shiva Temple", "Chambal Valley Temples", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Hindu Temple Architecture",
                "Sanatan Dharma", "Indian Heritage", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "7zRJGO3F2zE": {
            "title": "कटारमल बड़ादित्य सूर्य मंदिर | Katarmal Sun Temple Almora — 9वीं सदी के 45 मंदिरों का गौरव!",
            "en_lead": "Discover the 9th-century Katarmal Baraditya Sun Temple in Almora, Uttarakhand — a rare Katyuri-era complex of 45 shrines where the rising sun illuminates the ancient wooden Surya murti. Narrated in pure Hindi.",
            "hashtags": ["#KatarmalSunTemple", "#AlmoraTemples", "#UttarakhandTemples", "#SunTempleIndia", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "कटारमल सूर्य मंदिर", "Katarmal Sun Temple", "Katarmal Sun Temple Almora",
                "Baraditya Sun Temple", "Katyuri Dynasty Temples", "Uttarakhand Ancient Temples",
                "Ancient Sun Temples India", "Kumaon Heritage", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Hindu Architecture",
                "Sanatan Dharma", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "WfrngfZMd8A": {
            "title": "पेहोवा प्राचीन कार्तिकेय मंदिर | Pehowa Kartikeya Temple Haryana — सरस्वती पृथूदक तीर्थ रहस्य!",
            "en_lead": "Explore the ancient Pehowa Kartikeya Temple on the sacred banks of the Saraswati River (Prithudaka Tirtha) in Kurukshetra, Haryana — revered for over a millennium for Lord Skanda devotion. Narrated in pure Hindi.",
            "hashtags": ["#PehowaTemple", "#KartikeyaTemple", "#KurukshetraHeritage", "#SaraswatiRiver", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "पेहोवा कार्तिकेय मंदिर", "Pehowa Kartikeya Temple", "Pehowa Temple Haryana",
                "Prithudaka Tirtha", "Kurukshetra Ancient Temples", "Saraswati River Tirtha",
                "Lord Kartikeya Temple", "Haryana Hindu Heritage", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Sanatan Dharma",
                "Indian Heritage", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "dXusLhcm-lc": {
            "title": "ढोलकल पर्वत गणेश बस्तर | Dholkal Ganesh Bastar — 3000 फीट ऊँचे शिखर पर 1000 वर्ष पुराने गणपति!",
            "en_lead": "Journey 3,000 feet up the Bailadila hills of Dantewada, Bastar, Chhattisgarh to the 1,000-year-old Chhindaka Nagavanshi Dholkal Ganesha shrine — an awe-inspiring forest peak marvel. Narrated in pure Hindi.",
            "hashtags": ["#DholkalGanesh", "#BastarTemples", "#ChhattisgarhHeritage", "#LordGanesha", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "ढोलकल गणेश मंदिर", "Dholkal Ganesh Temple", "Dholkal Bastar Chhattisgarh",
                "Dantewada Temple", "Bailadila Hills Ganesh", "Ancient Ganesha Temple India",
                "Chhindaka Nagavanshi", "Chhattisgarh Ancient Temples", "Temple History Hindi",
                "Mandir Itihas", "Prachin Mandir Rahasya", "Ancient Indian Temples",
                "Sanatan Dharma", "Indian Heritage", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "3HXFkwRRHbA": {
            "title": "मितावली चौसठ योगिनी मंदिर | Chausath Yogini Temple Mitaoli — भारतीय संसद की प्रेरणा का रहस्य!",
            "en_lead": "Discover the mystical 11th-century circular Chausath Yogini Temple (Ekattarso Mahadeva) atop a hill in Mitaoli, Morena, Madhya Pradesh — famed for its 64 yogini chambers and architectural parallel to India's Old Parliament. Narrated in pure Hindi.",
            "hashtags": ["#ChausathYoginiTemple", "#MitaoliMorena", "#MadhyaPradeshTemples", "#IndianParliamentInspiration", "#TempleHistoryHindi", "#MandirRahasya", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "चौसठ योगिनी मंदिर मितावली", "Chausath Yogini Temple Mitaoli", "Ekattarso Mahadeva Temple",
                "Morena Madhya Pradesh", "Old Parliament Inspiration Temple", "Circular Shiva Temple India",
                "64 Yogini Temple", "Kachchhapaghata Architecture", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Sanatan Dharma",
                "Indian Heritage", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "msuRQuT63Fo": {
            "title": "दशावतार गुप्त मंदिर देवगढ़ | Dashavatara Temple Deogarh — पंचायतन शिखर व शेषशायी विष्णु शिल्प!",
            "en_lead": "Explore the 6th-century Dashavatara Vishnu Temple at Deogarh, Lalitpur, Uttar Pradesh — a masterpiece of Gupta-era Panchayatan stone architecture featuring the iconic Sheshashayi Vishnu and Gajendra Moksha panels. Narrated in pure Hindi.",
            "hashtags": ["#DashavataraTemple", "#DeogarhTemple", "#GuptaArchitecture", "#LordVishnu", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "दशावतार मंदिर देवगढ़", "Dashavatara Temple Deogarh", "Deogarh Lalitpur Uttar Pradesh",
                "Gupta Period Vishnu Temple", "Panchayatan Temple Architecture", "Sheshashayi Vishnu Sculpture",
                "Ancient Vishnu Temple India", "Nagara Temple Origin", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Sanatan Dharma",
                "Indian Art History", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "Ezon2J-K-tA": {
            "title": "बटेश्वर शिव मंदिर समूह | Bateshwar Temples Morena — चंबल घाटी के 200 प्राचीन मंदिरों का पुनर्जन्म!",
            "en_lead": "Uncover the breathtaking restoration of the 200 Gurjara-Pratihara stone temples of Bateshwar in Chambal Valley, Morena, Madhya Pradesh — resurrected from ruins by ASI legend K.K. Muhammed. Narrated in pure Hindi.",
            "hashtags": ["#BateshwarTemples", "#ChambalValley", "#MorenaTemples", "#KKMuhammed", "#TempleHistoryHindi", "#AncientIndianTemples", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "बटेश्वर मंदिर समूह", "Bateshwar Hindu Temples Morena", "Bateshwar Temples Madhya Pradesh",
                "Chambal Valley Temples", "200 Ancient Shiva Temples", "Gurjara Pratihara Architecture",
                "KK Muhammed ASI Restoration", "Ancient Shiva Temple", "Temple History Hindi", "Mandir Itihas",
                "Prachin Mandir Rahasya", "Ancient Indian Temples", "Sanatan Dharma",
                "Indian Heritage", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "qc6Cyl2C46s": {
            "title": "नचिकेता और यमराज संवाद | Nachiketa & Yama Kathopanishad — मृत्यु के बाद आत्मा का अमर रहस्य!",
            "en_lead": "Experience the timeless Kathopanishad dialogue between young seeker Nachiketa and Lord Yama on the secret of the immortal soul (Atman), Shreyas vs Preyas, and fearless spiritual wisdom. Narrated in pure Hindi.",
            "hashtags": ["#NachiketaYama", "#Kathopanishad", "#UpanishadHindi", "#DharmaKatha", "#AtmaRahasya", "#SanatanDharma", "#IndianPhilosophy", "#GurukulaDesh"],
            "tags": [
                "नचिकेता और यमराज संवाद", "Nachiketa and Yama Story", "Kathopanishad in Hindi",
                "Secret of Soul After Death", "Upanishad Stories Hindi", "Dharma Niti Katha",
                "Vedanta Philosophy Hindi", "Shreyas and Preyas", "Puranik Katha Hindi",
                "Ancient Indian Wisdom", "Sanatan Dharma", "Spiritual Stories Hindi",
                "Indian Mythology Hindi", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "zJQl9unVqXM": {
            "title": "सोमनाथ ज्योतिर्लिंग | Somnath Jyotirlinga Gujarat — बाण स्तंभ रहस्य व पुनर्निर्माण की अमर गाथा!",
            "en_lead": "Discover the sacred history of Somnath — the first of the 12 Jyotirlingas on Gujarat's Prabhas Patan coast, the mysterious Baan Stambh pointing uninterrupted to the South Pole, and its immortal resilience. Narrated in pure Hindi.",
            "hashtags": ["#SomnathJyotirlinga", "#SomnathTemple", "#BaanStambh", "#12Jyotirlinga", "#TempleHistoryHindi", "#LordShiva", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "सोमनाथ ज्योतिर्लिंग", "Somnath Jyotirlinga", "Somnath Temple History Hindi",
                "Baan Stambh Somnath Mystery", "Prabhas Patan Gujarat", "First Jyotirlinga India",
                "12 Jyotirlinga Katha", "Somnath Reconstruction", "Sardar Patel Somnath",
                "Temple History Hindi", "Mandir Itihas", "Ancient Indian Temples",
                "Lord Shiva Temples", "Sanatan Dharma", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
        "tzOExbM0K1I": {
            "title": "काशी विश्वनाथ मंदिर | Kashi Vishwanath Varanasi — शिव के त्रिशूल पर बसी काशी व स्वर्ण शिखर रहस्य!",
            "en_lead": "Explore the eternal glory of Kashi Vishwanath Jyotirlinga in Varanasi — the sacred city resting on Lord Shiva's trident, Gyanvapi Tirtha, Ahilyabai Holkar's devotion, and the golden spire. Narrated in pure Hindi.",
            "hashtags": ["#KashiVishwanath", "#VaranasiTemples", "#Jyotirlinga", "#LordShiva", "#TempleHistoryHindi", "#MandirRahasya", "#SanatanDharma", "#GurukulaDesh"],
            "tags": [
                "काशी विश्वनाथ मंदिर", "Kashi Vishwanath Temple", "Kashi Vishwanath History Hindi",
                "Varanasi Jyotirlinga", "Banaras Temple History", "Gyanvapi Kashi",
                "Ahilyabai Holkar Kashi", "Golden Spire Kashi Vishwanath", "12 Jyotirlinga Katha",
                "Temple History Hindi", "Mandir Itihas", "Ancient Indian Temples",
                "Lord Shiva Temples", "Sanatan Dharma", "Gurukula Desh", "Guru Kula Desh",
            ],
        },
    },
    "te": {
        "0XdCCYpx_bo": {
            "title": "సిద్ధేశ్వరం సంగమేశ్వర ఆలయం | Sangameswara Temple Kurnool — సప్తనదుల సంగమ జలగర్భ రహస్యం!",
            "en_lead": "Discover the sacred mystery of Sangameswara Swamy Temple at the confluence of seven rivers (Krishna & Tungabhadra) in Kurnool, Andhra Pradesh — submerging underwater every year and reappearing in summer. Narrated in pure Telugu.",
            "hashtags": ["#SangameswaraTemple", "#KurnoolTemples", "#SaptaNadiSangamam", "#TeluguTempleHistory", "#KshetraCharitra", "#LordShiva", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "సంగమేశ్వర ఆలయం", "Sangameswara Temple Kurnool", "Siddheswaram Sangameswara",
                "Underwater Shiva Temple Andhra Pradesh", "Sapta Nadi Sangamam", "Kurnool Ancient Temples",
                "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Ancient Shiva Temples India", "Hindu Temples Telugu",
                "Sanatana Dharma Telugu", "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "oseXqxhlsNE": {
            "title": "అరసవల్లి సూర్యనారాయణ స్వామి | Arasavalli Sun Temple Srikakulam — సూర్యకిరణాల అద్భుత రహస్యం!",
            "en_lead": "Explore the 7th-century Arasavalli Suryanarayana Swamy Temple in Srikakulam, Andhra Pradesh — where the sun's rays directly touch the deity's feet twice a year during the equinoxes. Narrated in pure Telugu.",
            "hashtags": ["#ArasavalliSunTemple", "#SrikakulamTemples", "#SuryanarayanaSwamy", "#TeluguTempleHistory", "#KshetraCharitra", "#SunTempleIndia", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "అరసవల్లి సూర్యనారాయణ స్వామి", "Arasavalli Sun Temple", "Arasavalli Temple Srikakulam",
                "Arasavalli Sun Rays Miracle", "Ratha Saptami Arasavalli", "Ancient Sun Temples India",
                "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Hindu Temple Architecture", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "rWd7HapAx1Q": {
            "title": "మల్లం సుబ్రహ్మణ్యేశ్వర ఆలయం | Mallam Subrahmanyeswara Temple Nellore — చోళుల శాసనాల రహస్యం!",
            "en_lead": "Discover the ancient Mallam Subrahmanyeswara Swamy Temple in Tirupati/Nellore district, Andhra Pradesh — famed for rare Pallava and Chola stone inscriptions and centuries-old Skanda worship. Narrated in pure Telugu.",
            "hashtags": ["#MallamTemple", "#SubrahmanyeswaraSwamy", "#NelloreTemples", "#TeluguTempleHistory", "#KshetraCharitra", "#LordMurugan", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "మల్లం సుబ్రహ్మణ్యేశ్వర ఆలయం", "Mallam Subrahmanyeswara Temple", "Mallam Temple Nellore",
                "Mallam Tirupati District", "Chola Pallava Inscriptions Andhra", "Lord Subrahmanya Temples",
                "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Ancient Hindu Temples", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "O1-ay81ptXs": {
            "title": "పాతాళ వినాయకుడు శ్రీకాళహస్తి | Patala Vinayaka Srikalahasti — 35 అడుగుల భూగర్భ గుహ రహస్యం!",
            "en_lead": "Descend 35 feet underground into the sacred cave shrine of Patala Vinayaka Swamy near Srikalahasti, Andhra Pradesh — where Agastya Maharshi worshipped Lord Ganesha beneath the earth. Narrated in pure Telugu.",
            "hashtags": ["#PatalaVinayaka", "#Srikalahasti", "#LordGanesha", "#TeluguTempleHistory", "#KshetraCharitra", "#AlayaRahasyalu", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "పాతాళ వినాయకుడు శ్రీకాళహస్తి", "Patala Vinayaka Temple", "Patala Vinayaka Srikalahasti",
                "Underground Ganesha Temple India", "Srikalahasti Temples", "Agastya Maharshi Ganesha",
                "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Lord Ganesha Temples", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "L0vVI8uetBg": {
            "title": "పిఠాపురం పురుహూతికా దేవి | Pithapuram Puruhutika Devi — 10వ మహాశక్తిపీఠం & దత్తాత్రేయ క్షేత్రం!",
            "en_lead": "Explore Pithapuram Puruhutika Devi Shakti Peetham (10th of the Ashta Dasha Shakti Peethas) and Padagaya Kshetram in Kakinada, Andhra Pradesh — also revered as the birthplace of Sri Pada Sri Vallabha. Narrated in pure Telugu.",
            "hashtags": ["#Pithapuram", "#PuruhutikaDevi", "#ShaktiPeetham", "#Padagaya", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "పిఠాపురం పురుహూతికా దేవి", "Pithapuram Puruhutika Devi", "Pithapuram Shakti Peetham",
                "Ashta Dasha Shakti Peethas", "Padagaya Kshetram", "Sri Pada Sri Vallabha Pithapuram",
                "Kukkuteswara Swamy Temple", "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Devi Temples India", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "GRkQgniIEyE": {
            "title": "ఛాయా సోమేశ్వర ఆలయం పానగల్ | Chaya Someswara Temple Nalgonda — కదలని నీడ శాస్త్రీయ రహస్యం!",
            "en_lead": "Uncover the 11th-century optical engineering marvel of Chaya Someswara Temple in Panagal, Nalgonda, Telangana — where a mysterious stationary pillar shadow rests on the Shivalinga all day long. Narrated in pure Telugu.",
            "hashtags": ["#ChayaSomeswaraTemple", "#PanagalNalgonda", "#TelanganaTemples", "#TempleScience", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "ఛాయా సోమేశ్వర ఆలయం", "Chaya Someswara Temple", "Chaya Someswara Panagal Nalgonda",
                "Shadow Mystery Temple Telangana", "Trikutalayam Panagal", "Ancient Indian Temple Science",
                "Telangana Ancient Temples", "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Lord Shiva Temples", "Hindu Temple Architecture", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "NIkDc1DJieo": {
            "title": "శ్రీకూర్మం కూర్మనాథ స్వామి | Srikurmam Temple Srikakulam — ప్రపంచంలో ఏకైక కూర్మావతార క్షేత్రం!",
            "en_lead": "Discover Srikurmam Kurmanatha Swamy Temple in Srikakulam, Andhra Pradesh — the only temple in the world where Lord Maha Vishnu is worshipped in his Kurma (tortoise) avatar, with twin dwajasthambams. Narrated in pure Telugu.",
            "hashtags": ["#SrikurmamTemple", "#KurmanathaSwamy", "#SrikakulamTemples", "#LordVishnu", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "శ్రీకూర్మం ఆలయం", "Srikurmam Temple", "Srikurmam Kurmanatha Swamy",
                "Only Kurma Avatar Temple in World", "Srikakulam Temples", "Ramanujacharya Srikurmam",
                "Lord Vishnu Temples Andhra", "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Ancient Hindu Temples", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "vCHjMm32d90": {
            "title": "చేబ్రోలు చతుర్ముఖ బ్రహ్మలింగేశ్వర | Chebrolu Chaturmukha Brahma Temple — అరుదైన బ్రహ్మ ఆలయ రహస్యం!",
            "en_lead": "Explore the rare Chaturmukha Brahmalingeswara Swamy Temple in Chebrolu, Guntur, Andhra Pradesh — one of India's rarest shrines dedicated to four-faced Lord Brahma amidst a tranquil temple tank. Narrated in pure Telugu.",
            "hashtags": ["#ChebroluTemple", "#ChaturmukhaBrahma", "#GunturTemples", "#RareTemplesIndia", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "చేబ్రోలు బ్రహ్మ ఆలయం", "Chebrolu Brahma Temple", "Chaturmukha Brahmalingeswara Chebrolu",
                "Guntur Ancient Temples", "Rare Lord Brahma Temples India", "Telugu Temple History",
                "Kshetra Charitra", "Alaya Rahasyalu", "Andhra Pradesh Temples",
                "Ancient Indian Temples", "Hindu Heritage Telugu", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "FeJ8d9rsZ0I": {
            "title": "కర్మన్‌ఘాట్ ధ్యాన ఆంజనేయ | Karmanghat Hanuman Temple Hyderabad — 800 ఏళ్ల ఆకాశవాణి రహస్యం!",
            "en_lead": "Discover the 800-year-old Kakatiya-era Karmanghat Dhyana Anjaneya Swamy Temple in Hyderabad, Telangana — famed for the divine sky-voice (Akashavani) that halted Aurangzeb's army. Narrated in pure Telugu.",
            "hashtags": ["#KarmanghatHanuman", "#HyderabadTemples", "#LordHanuman", "#TelanganaTemples", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "కర్మన్‌ఘాట్ ఆంజనేయ స్వామి", "Karmanghat Hanuman Temple", "Karmanghat Temple Hyderabad",
                "Dhyana Anjaneya Swamy", "Kakatiya Dynasty Temples", "Aurangzeb Karmanghat Story",
                "Hyderabad Ancient Temples", "Telangana Temples", "Telugu Temple History",
                "Kshetra Charitra", "Alaya Rahasyalu", "Lord Hanuman Temples",
                "Sanatana Dharma Telugu", "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "NyJ_o7hMJv0": {
            "title": "బిక్కవోలు ఏకశిలా గణపతి | Bikkavolu Lakshmi Ganapathi — తూర్పు చాళుక్యుల పెరిగే వినాయకుని రహస్యం!",
            "en_lead": "Explore the 9th-century Eastern Chalukya monolithic Lakshmi Ganapathi Temple in Bikkavolu, East Godavari, Andhra Pradesh — where devotees whisper wishes into the giant 11-foot Ganesha's ear. Narrated in pure Telugu.",
            "hashtags": ["#BikkavoluGanapathi", "#EastGodavariTemples", "#LordGanesha", "#EasternChalukya", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "బిక్కవోలు లక్ష్మీ గణపతి", "Bikkavolu Lakshmi Ganapathi", "Bikkavolu Temple East Godavari",
                "Eastern Chalukya Temples", "Monolithic Ganesha Andhra Pradesh", "Golingeswara Swamy Bikkavolu",
                "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Lord Ganesha Temples", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "2VJdT9IcgzI": {
            "title": "అలంపూర్ జోగుళాంబ & నవబ్రహ్మ ఆలయాలు | Alampur Jogulamba Shakti Peetham — 5వ మహాశక్తిపీఠ రహస్యం!",
            "en_lead": "Discover Alampur Jogulamba Devi (5th of the 18 Maha Shakti Peethas) and the 7th-century Chalukyan Nava Brahma Temples on the banks of the Tungabhadra River in Telangana. Narrated in pure Telugu.",
            "hashtags": ["#AlampurJogulamba", "#ShaktiPeetham", "#NavaBrahmaTemples", "#TelanganaTemples", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "అలంపూర్ జోగుళాంబ", "Alampur Jogulamba Temple", "Alampur Shakti Peetham",
                "Nava Brahma Temples Alampur", "Badami Chalukya Architecture", "Tungabhadra River Temples",
                "Dakshina Kashi Alampur", "Telangana Ancient Temples", "Telugu Temple History",
                "Kshetra Charitra", "Alaya Rahasyalu", "Ashta Dasha Shakti Peethas",
                "Sanatana Dharma Telugu", "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "WCkTHh1S-08": {
            "title": "ఉండవల్లి అనంతపద్మనాభ గుహాలయం | Undavalli Caves Vijayawada — 4 అంతస్తుల ఏకశిలా రాతి అద్భుతం!",
            "en_lead": "Explore the 4th–5th century four-storey monolithic rock-cut Undavalli Caves near Vijayawada, Guntur, Andhra Pradesh — housing a colossal reclining Ananta Padmanabha Swamy carved from solid sandstone. Narrated in pure Telugu.",
            "hashtags": ["#UndavalliCaves", "#VijayawadaTemples", "#AnantaPadmanabha", "#RockCutTemples", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "ఉండవల్లి గుహాలయాలు", "Undavalli Caves", "Undavalli Caves Vijayawada",
                "Ananta Padmanabha Swamy Undavalli", "Vishnukundina Architecture", "Rock Cut Caves Andhra Pradesh",
                "Guntur Heritage", "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Ancient Indian Architecture", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "TwK1GHLhEKo": {
            "title": "గుడిమల్లం పరశురామేశ్వర ఆలయం | Gudimallam Shivalingam Tirupati — 2000 ఏళ్ల ప్రాచీన శివలింగ రహస్యం!",
            "en_lead": "Uncover the 2,200-year-old Gudimallam Parasurameswara Swamy Temple near Tirupati, Andhra Pradesh — home to the oldest known anthropomorphic Shivalingam in India (2nd–3rd century BCE). Narrated in pure Telugu.",
            "hashtags": ["#GudimallamTemple", "#OldestShivalingam", "#TirupatiTemples", "#LordShiva", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "గుడిమల్లం పరశురామేశ్వర ఆలయం", "Gudimallam Parasurameswara Temple", "Gudimallam Shivalingam",
                "Oldest Shivalingam in India", "Tirupati Ancient Temples", "Chittoor Heritage",
                "Ancient Shiva Temples India", "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Indian Archaeology", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "SnOV5PHWgOs": {
            "title": "గజేంద్ర మోక్షం | Gajendra Moksham Story Telugu — సిరికిం జెప్పడు! పోతన భాగవత అమర కథ!",
            "en_lead": "Experience Bammera Potana's immortal Srimad Bhagavatam episode of Gajendra Moksham ('Sirikin Cheppadu') — the supreme lesson of total surrender (Sharanagati) and Lord Maha Vishnu's swift grace. Narrated in pure Telugu.",
            "hashtags": ["#GajendraMoksham", "#PotanaBhagavatam", "#SirikinCheppadu", "#TeluguPuranaKathalu", "#DharmaKathalu", "#LordVishnu", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "గజేంద్ర మోక్షం కథ తెలుగు", "Gajendra Moksham Story in Telugu", "Potana Bhagavatam",
                "Sirikin Cheppadu Poem Meaning", "Lavokkintayu Ledu", "Srimad Bhagavatam Telugu",
                "Telugu Purana Kathalu", "Dharma Niti Kathalu", "Lord Vishnu Devotional Stories",
                "Telugu Bhakti Stories", "Hindu Mythology Telugu", "Sanatana Dharma Telugu",
                "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "MZL7TCjzujM": {
            "title": "శ్రీశైలం మల్లికార్జున | Srisailam Jyotirlinga & Bhramaramba Shakti Peetham — క్షేత్ర రహస్యాలు!",
            "en_lead": "Discover Srisailam in the Nallamala Hills of Andhra Pradesh — India's rare sacred kshetra uniting one of the 12 Jyotirlingas (Mallikarjuna Swamy) and one of the 18 Maha Shakti Peethas (Bhramaramba Devi). Narrated in pure Telugu.",
            "hashtags": ["#SrisailamTemple", "#MallikarjunaJyotirlinga", "#BhramarambaDevi", "#12Jyotirlinga", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "శ్రీశైలం మల్లికార్జున స్వామి", "Srisailam Temple History Telugu", "Srisailam Jyotirlinga",
                "Bhramaramba Shakti Peetham", "Nallamala Hills Temple", "Patala Ganga Srisailam",
                "Sakshi Ganapathi Srisailam", "Adi Shankaracharya Sivanandalahari", "12 Jyotirlinga Telugu",
                "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Sanatana Dharma Telugu", "Gurukula Desham", "Guru Kula Desham",
            ],
        },
        "p47qi5J70_4": {
            "title": "తిరుమల తిరుపతి రహస్యాలు | Tirumala Tirupati Balaji Temple History — ఏడుకొండల శ్రీవారి చరిత్ర!",
            "en_lead": "Explore the timeless Puranic history and sanctum mysteries of Tirumala Sri Venkateswara Swamy (Tirupati Balaji) atop the Seven Hills of Seshachalam — Pachakarpooram, Ananda Nilayam, Varaha Swamy, and Annamacharya. Narrated in pure Telugu.",
            "hashtags": ["#TirumalaTirupati", "#TirupatiBalaji", "#SriVenkateswaraSwamy", "#SevenHills", "#TeluguTempleHistory", "#KshetraCharitra", "#SanatanaDharma", "#GurukulaDesham"],
            "tags": [
                "తిరుమల తిరుపతి", "Tirumala Temple History in Telugu", "Tirupati Balaji Secrets",
                "Sri Venkateswara Swamy History", "Ananda Nilayam Tirumala", "Seshachalam Seven Hills",
                "Tirumala Pachakarpooram Mystery", "Swami Pushkarini Varaha Swamy", "Annamacharya Tirumala",
                "Telugu Temple History", "Kshetra Charitra", "Alaya Rahasyalu",
                "Andhra Pradesh Temples", "Sanatana Dharma Telugu", "Gurukula Desham", "Guru Kula Desham",
            ],
        },
    },
}


def build_upgraded_description(orig_desc: str, en_lead: str, hashtags: list[str], lang: str) -> str:
    # Strip trailing hashtag-only lines from orig_desc so we replace them cleanly
    lines = orig_desc.rstrip().splitlines()
    while lines and (not lines[-1].strip() or all(tok.startswith("#") for tok in lines[-1].strip().split())):
        lines.pop()
    clean_body = "\n".join(lines).strip()

    # Insert English/Hinglish/Tenglish lead right after the first paragraph if not already present
    if en_lead[:40].lower() not in clean_body.lower():
        parts = clean_body.split("\n\n", 1)
        if len(parts) == 2:
            clean_body = f"{parts[0]}\n\n{en_lead}\n\n{parts[1]}"
        else:
            clean_body = f"{clean_body}\n\n{en_lead}"

    ht_line = " ".join(hashtags)
    final = f"{clean_body}\n\n{ht_line}"
    assert_zero_cta(final, f"{lang}.desc")
    assert_script_purity(final, lang, f"{lang}.desc")
    return final[:4900]


def validate_all() -> None:
    for lang, ccfg in CHANNEL_SEO.items():
        assert_zero_cta(ccfg["description"], f"{lang}.channel_desc")
        assert_script_purity(ccfg["description"], lang, f"{lang}.channel_desc")
        assert len(ccfg["description"]) <= 995, f"{lang} channel desc too long: {len(ccfg['description'])}"
        kw_str = ", ".join(trim_tags_to_limit(ccfg["keywords"], 480))
        assert_zero_cta(kw_str, f"{lang}.channel_kw")
        assert_script_purity(kw_str, lang, f"{lang}.channel_kw")
        for vid, vcfg in VIDEO_SEO[lang].items():
            assert len(vcfg["title"]) <= 100, f"{lang} {vid} title > 100 ({len(vcfg['title'])}): {vcfg['title']}"
            assert_zero_cta(vcfg["title"], f"{lang}.{vid}.title")
            assert_script_purity(vcfg["title"], lang, f"{lang}.{vid}.title")
            assert_zero_cta(vcfg["en_lead"], f"{lang}.{vid}.en_lead")
            assert_script_purity(vcfg["en_lead"], lang, f"{lang}.{vid}.en_lead")
            tags = trim_tags_to_limit(vcfg["tags"], 485)
            assert len(tags) >= 12, f"{lang} {vid} too few tags: {len(tags)}"
            for t in tags:
                assert_zero_cta(t, f"{lang}.{vid}.tag")
                assert_script_purity(t, lang, f"{lang}.{vid}.tag")


def launch_muted_studio_chrome(tmp_profile: Path) -> tuple[subprocess.Popen, str]:
    src_root = Path("/home/shishyan/.local/share/gflow-cli/profile_nagaraj957")
    exclude_dirs = {
        "Cache", "Code Cache", "GPUCache", "GrShaderCache", "ShaderCache",
        "DawnGraphiteCache", "DawnWebGPUCache", "BrowserMetrics", "Crashpad",
        "Service Worker", "IndexedDB", "File System", "component_crx_cache",
        "extensions_crx_cache", "optimization_guide_model_store",
    }
    for fname in ("Local State", "First Run"):
        fp = src_root / fname
        if fp.exists():
            shutil.copy2(fp, tmp_profile / fname)
    shutil.copytree(
        src_root / "Default",
        tmp_profile / "Default",
        symlinks=True,
        ignore=lambda _s, names: [n for n in names if n in exclude_dirs or n.startswith("Singleton")],
        ignore_dangling_symlinks=True,
        dirs_exist_ok=True,
    )
    for sp in glob.glob(str(tmp_profile / "Singleton*")):
        Path(sp).unlink(missing_ok=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    env = os.environ.copy()
    env["PULSE_SERVER"] = "/nonexistent"
    proc = subprocess.Popen(
        [
            "/opt/google/chrome/google-chrome",
            "--headless=new",
            "--mute-audio",
            "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
            f"--remote-debugging-port={port}",
            "--remote-allow-origins=*",
            f"--user-data-dir={tmp_profile}",
            "--profile-directory=Default",
            "--window-size=1920,1080",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "about:blank",
        ],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    cdp_url = f"http://127.0.0.1:{port}"
    for _ in range(30):
        try:
            urllib.request.urlopen(f"{cdp_url}/json/version", timeout=1).read()
            return proc, cdp_url
        except Exception:
            time.sleep(0.4)
    raise RuntimeError("Chrome CDP failed to start")


def select_ytcp_dropdown_option(page: Any, select_locator: Any, target_prefixes: tuple[str, ...]) -> bool:
    select_locator.scroll_into_view_if_needed()
    select_locator.click()
    page.wait_for_timeout(900)
    ok = page.evaluate(
        """(prefixes) => {
            const items = Array.from(document.querySelectorAll('tp-yt-paper-listbox tp-yt-paper-item, tp-yt-paper-item'));
            for (const pfx of prefixes) {
                const low = pfx.toLowerCase();
                for (const it of items) {
                    const r = it.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) continue;
                    const txt = (it.innerText || '').trim().toLowerCase();
                    if (txt === low || txt.startsWith(low)) {
                        it.scrollIntoView({block: 'center'});
                        it.click();
                        return true;
                    }
                }
            }
            return false;
        }""",
        list(target_prefixes),
    )
    page.wait_for_timeout(700)
    if not ok:
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
    return bool(ok)


def replace_chip_bar(page: Any, container_selector: str, items: list[str]) -> int:
    """Clear existing chips in the VISIBLE matching ytcp-chip-bar and insert all new chips."""
    for _ in range(40):
        removed = page.evaluate(
            """(sel) => {
                const boxes = Array.from(document.querySelectorAll(sel)).filter(el => el.offsetParent !== null);
                const box = boxes[0];
                if (!box) return false;
                const del = box.querySelector('ytcp-chip #delete-icon, ytcp-chip yt-icon#delete-icon, ytcp-chip [aria-label*="Delete"]');
                if (del) { del.click(); return true; }
                return false;
            }""",
            container_selector,
        )
        if not removed:
            break
        page.wait_for_timeout(100)

    inp = page.locator(f"{container_selector} input#text-input >> visible=true").first
    if inp.count() == 0:
        return 0
    inp.scroll_into_view_if_needed()
    inp.click()
    page.wait_for_timeout(200)
    csv_val = ", ".join(items)
    inp.fill(csv_val)
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    return page.evaluate(
        """(sel) => {
            const boxes = Array.from(document.querySelectorAll(sel)).filter(el => el.offsetParent !== null);
            return boxes[0] ? boxes[0].querySelectorAll('ytcp-chip').length : 0;
        }""",
        container_selector,
    )


def apply_channel_profile_and_settings(page: Any, lang: str) -> dict[str, Any]:
    cfg = CHANNEL_SEO[lang]
    cid = cfg["channel_id"]
    res: dict[str, Any] = {"handle": cfg["handle"], "channel_id": cid}

    # 1. Profile Description
    url = f"https://studio.youtube.com/channel/{cid}/editing/profile"
    print(f"\n[Channel {cfg['handle']}] Updating Profile Description...", flush=True)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(6500)
    if cid not in page.url:
        raise RuntimeError(f"Channel guard failed: expected {cid}, got {page.url}")

    desc_box = page.locator("ytcp-social-suggestions-textbox#description-textbox #textbox").first
    desc_box.scroll_into_view_if_needed()
    desc_box.click()
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    page.keyboard.insert_text(cfg["description"])
    page.wait_for_timeout(800)

    pub = page.locator("ytcp-button#publish-button").first
    if pub.count() > 0 and pub.get_attribute("aria-disabled") != "true":
        pub.click()
        page.wait_for_timeout(6000)
        res["profile_published"] = True
        print(f"  [Profile] Published ({len(cfg['description'])} chars)", flush=True)
    else:
        res["profile_published"] = False
        print("  [Profile] Publish button disabled (no diff)", flush=True)

    # 2. Settings Dialog -> Channel Country + Keywords + Upload Defaults (Tags, Category, Language)
    print(f"[Channel {cfg['handle']}] Updating Studio Settings (Country, Keywords, Upload Defaults)...", flush=True)
    page.locator("#settings-item").first.click()
    page.wait_for_timeout(2500)

    # Channel -> Basic info
    page.locator("ytcp-settings-dialog li#channel").click()
    page.wait_for_timeout(1500)
    country_sel = page.locator("ytcp-settings-dialog ytcp-form-select#country-of-residence-select").first
    if country_sel.count() > 0:
        cur_country = (country_sel.inner_text() or "").strip()
        if "India" not in cur_country:
            ok_c = select_ytcp_dropdown_option(page, country_sel, ("India",))
            res["country_set_india"] = ok_c
            print(f"  [Settings] Country -> India: {ok_c}", flush=True)
        else:
            res["country_set_india"] = "already_india"

    kw_items = trim_tags_to_limit(cfg["keywords"], 360)
    kw_count = replace_chip_bar(page, "ytcp-settings-dialog ytcp-chip-bar", kw_items)
    res["keywords_chips"] = kw_count
    print(f"  [Settings] Channel Keywords chips: {kw_count} (chars={len(', '.join(kw_items))})", flush=True)

    # Upload defaults -> Basic info (Default Tags)
    page.locator("ytcp-settings-dialog li#uploads").click()
    page.wait_for_timeout(1500)
    dt_items = trim_tags_to_limit(cfg["default_tags"], 380)
    dt_count = replace_chip_bar(page, "ytcp-settings-dialog ytcp-chip-bar", dt_items)
    res["default_tags_chips"] = dt_count
    print(f"  [Settings] Upload Default Tags chips: {dt_count}", flush=True)

    # Upload defaults -> Advanced settings (Category=Education, Video Language, Title/Desc Language)
    page.evaluate("""() => document.querySelectorAll('ytcp-settings-dialog tp-yt-paper-tab')[1].click()""")
    page.wait_for_timeout(1500)

    cat_sel = page.locator("ytcp-settings-dialog ytcp-form-select#category-select").first
    if cat_sel.count() > 0 and "Education" not in (cat_sel.inner_text() or ""):
        ok_cat = select_ytcp_dropdown_option(page, cat_sel, ("Education",))
        res["category_education"] = ok_cat
        print(f"  [Settings] Category -> Education: {ok_cat}", flush=True)

    lang_sel = page.locator("ytcp-settings-dialog ytcp-form-select").filter(has_text="Video language").first
    if lang_sel.count() > 0:
        ok_vl = select_ytcp_dropdown_option(page, lang_sel, (cfg["lang_name"],))
        res["default_video_lang"] = ok_vl
        print(f"  [Settings] Default Video Language -> {cfg['lang_name']}: {ok_vl}", flush=True)

    td_sel = page.locator("ytcp-settings-dialog ytcp-form-select").filter(has_text="Title and description language").first
    if td_sel.count() > 0:
        ok_td = select_ytcp_dropdown_option(page, td_sel, (cfg["lang_name"],))
        res["default_td_lang"] = ok_td
        print(f"  [Settings] Default Title/Desc Language -> {cfg['lang_name']}: {ok_td}", flush=True)

    save_btn = page.locator("ytcp-settings-dialog ytcp-button").filter(has_text="Save").first
    if save_btn.count() > 0 and save_btn.get_attribute("aria-disabled") != "true" and save_btn.get_attribute("disabled") is None:
        save_btn.click()
        page.wait_for_timeout(5500)
        res["settings_saved"] = True
        print(f"  [Settings] SAVED for {cfg['handle']}!", flush=True)
    else:
        err_txt = page.evaluate("""() => {
            const dlg = document.querySelector('ytcp-settings-dialog');
            const btns = dlg ? Array.from(dlg.querySelectorAll('ytcp-button, button')).map(b => ({id: b.id, txt: (b.innerText||'').trim(), ad: b.getAttribute('aria-disabled'), dis: b.hasAttribute('disabled')})).filter(b => b.txt) : [];
            return {btns: btns.slice(-6)};
        }""")
        res["settings_saved"] = False
        res["save_diag"] = err_txt
        print(f"  [Settings] Save disabled: {err_txt}", flush=True)
        close_btn = page.locator("ytcp-settings-dialog ytcp-button#close-button, ytcp-settings-dialog ytcp-button#cancel-button").first
        if close_btn.count() > 0:
            close_btn.click()
            page.wait_for_timeout(800)

    return res


def apply_videos_seo(page: Any, lang: str, snapshot_videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cfg = CHANNEL_SEO[lang]
    specs = VIDEO_SEO[lang]
    snap_by_id = {v["id"]: v for v in snapshot_videos}
    results: list[dict[str, Any]] = []

    print(f"\n[Videos {cfg['handle']}] Optimizing {len(specs)} videos...", flush=True)
    for idx, (vid, vcfg) in enumerate(specs.items(), 1):
        snap = snap_by_id.get(vid, {})
        orig_desc = snap.get("snippet", {}).get("description", "")
        new_title = vcfg["title"]
        new_desc = build_upgraded_description(orig_desc, vcfg["en_lead"], vcfg["hashtags"], lang)
        new_tags = trim_tags_to_limit(vcfg["tags"], 485)

        edit_url = f"https://studio.youtube.com/video/{vid}/edit"
        page.goto(edit_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(5000)

        # 1. Title
        tbox = page.locator("#title-textarea #textbox").first
        tbox.wait_for(state="visible", timeout=20000)
        tbox.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.insert_text(new_title)
        page.wait_for_timeout(500)

        # 2. Description
        dbox = page.locator("#description-textarea #textbox").first
        dbox.scroll_into_view_if_needed()
        dbox.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.insert_text(new_desc)
        page.wait_for_timeout(500)

        # 3. Expand "Show more"
        toggle = page.locator("ytcp-button#toggle-button").first
        if toggle.count() > 0 and toggle.is_visible():
            toggle.scroll_into_view_if_needed()
            toggle.click()
            page.wait_for_timeout(1200)

        # 4. Replace Tags
        tag_count = replace_chip_bar(page, "ytcp-form-input-container#tags-container", new_tags)

        # 5. Fix Video Language & Title/Description Language (kills `ta` Tamil bug!)
        ok_vl = False
        vl_sel = page.locator("ytcp-form-select#language-input, ytcp-video-metadata-editor-advanced ytcp-form-select").filter(has_text="Video language").first
        if vl_sel.count() > 0:
            cur_vl = (vl_sel.inner_text() or "").strip()
            if cfg["lang_name"] not in cur_vl:
                ok_vl = select_ytcp_dropdown_option(page, vl_sel, (cfg["lang_name"],))
            else:
                ok_vl = True

        ok_td = False
        td_sel = page.locator("ytcp-video-metadata-editor-advanced ytcp-form-select").filter(has_text="Title and description language").first
        if td_sel.count() > 0:
            cur_td = (td_sel.inner_text() or "").strip()
            if cfg["lang_name"] not in cur_td:
                ok_td = select_ytcp_dropdown_option(page, td_sel, (cfg["lang_name"],))
            else:
                ok_td = True

        # 6. Save
        save_btn = page.locator("ytcp-button#save-button, ytcp-button#save").first
        saved = False
        if save_btn.count() > 0 and save_btn.get_attribute("aria-disabled") != "true":
            save_btn.scroll_into_view_if_needed()
            save_btn.click()
            page.wait_for_timeout(4500)
            saved = True

        rec = {
            "vid": vid,
            "saved": saved,
            "title_len": len(new_title),
            "tags_chips": tag_count,
            "video_lang_ok": ok_vl,
            "td_lang_ok": ok_td,
            "title": new_title,
        }
        results.append(rec)
        print(
            f"  [{idx:02d}/{len(specs)}] {vid} | saved={saved} | tags={tag_count:2d} | vlang={ok_vl} | {new_title[:68]}",
            flush=True,
        )

    return results


def main() -> None:
    validate_all()
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["hi", "te", "all"], default="all")
    ap.add_argument("--steps", default="channel,videos", help="Comma-separated: channel,videos")
    args = ap.parse_args()
    steps = {s.strip() for s in args.steps.split(",") if s.strip()}
    langs = ["hi", "te"] if args.lang == "all" else [args.lang]

    snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    report: dict[str, Any] = {}

    tmp_profile = Path(tempfile.mkdtemp(prefix="yt_non_tamil_seo_"))
    chrome_proc = None
    try:
        chrome_proc, cdp_url = launch_muted_studio_chrome(tmp_profile)
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(cdp_url)
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()

            for lg in langs:
                report[lg] = {}
                if "channel" in steps:
                    report[lg]["channel"] = apply_channel_profile_and_settings(page, lg)
                if "videos" in steps:
                    report[lg]["videos"] = apply_videos_seo(page, lg, snap[lg]["videos"])
    finally:
        if chrome_proc:
            chrome_proc.terminate()
            try:
                chrome_proc.wait(timeout=5)
            except Exception:
                chrome_proc.kill()
        shutil.rmtree(tmp_profile, ignore_errors=True)

    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDONE! Report saved to {REPORT_PATH}", flush=True)


if __name__ == "__main__":
    main()

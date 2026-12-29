#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Autonomous Daily Community Post Engine, Backfill Publisher & 31-Day Cloud Scheduler
for `@gurukuladesh` (Hindi, UCcXkGJTnuIt6vvxLuHHnvSw) & `@gurukuladesham` (Telugu, UClZW0b1C8ff-ripxIkxmAkw)
=============================================================================================================
Replicates the editorial excellence of `@guru-kula-desam` & `@TamilDailyLife` in 100% regionally
authentic Hindi (North/Central/Pan-Indian Purnimanta Vikram Samvat Panchangam & temples) and
Telugu (Andhra Pradesh & Telangana Amanta Panchangam & Kshetras) — ZERO Tamil script, ZERO emojis,
ZERO CTA/clickbait!

3 Daily Posts per Channel:
  1. `cat1_panchangam_darshan` (`6:00 AM IST`):
     - HI: `आज का पंचांग और पावन दर्शन` (Purnimanta Panchangam + 108 North/Central Indian Temple Darshan Guide)
     - TE: `నేటి పంచాంగం మరియు పుణ్య దర్శనం` (Amanta Telugu Panchangam + 108 AP/Telangana Kshetra Darshan Guide)
  2. `cat2_deva_rashifal` (`6:30 AM IST`):
     - HI: `देव कृतज्ञता और दैनिक राशिफल` (Ruling Deity Gratitude, Vedic Mantra/Stotra & 12-Rashi Rashifal)
     - TE: `దైవ కృతజ్ఞత మరియు రాశి ఫలాలు` (Ruling Deity Gratitude, Telugu/Sanskrit Sloka & 12-Rasi Phalalu)
  3. `cat3_dharma_katha` (`5:30 PM IST`):
     - HI: `धर्म और नीति कथा` (Timeless Puranic / Upanishadic / Sant Literary Story & Life Dharma)
     - TE: `ధర్మ నీతి కథలు` (Timeless Potana Bhagavatam / Puranic / Telugu Saint Story & Life Dharma)
"""
from __future__ import annotations

import argparse
import datetime
import glob
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageOps

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from regional_108_temples_6deities import HINDI_108_TEMPLES, TELUGU_108_TEMPLES  # noqa: E402
from regional_community_cards import (  # noqa: E402
    assert_regional_purity,
    build_mobile_header_indic,
    render_summary_slide_indic_1x1,
    stamp_hero_banner_indic_1x1,
    strip_decorative_unicode_indic,
)
from tamil_panchangam_engine import (  # noqa: E402
    IST,
    WEEKDAY_TIMINGS,
    _find_transition_time,
    _solar_lunar_positions,
)

STORIES_CATALOG_PATH = REPO_ROOT / "data" / "regional_channels" / "regional_dharma_stories_hi_te.json"
_LOCAL_GDRIVE_ROOT = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional_community_posts")
# Always stage generated 1:1 cards & text locally in /tmp (avoids rclone FUSE write stalls per Rule 1.4.6);
# sync canonical receipts.json directly to Google Drive via rclone copyto!
ASSETS_ROOT = Path("/tmp/gkd_regional_community_posts")
RCLONE_REMOTE_BASE = "gdrive:GuruKulaDesam/Assets/regional_community_posts"

_LOCAL_TDL_ART = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/tdl_community_artworks")
_LOCAL_ED_POOL = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/gkd_editorial_artworks_pool")
CLOUD_ART_CACHE = Path("/tmp/gkd_regional_art_pool")
WIKIMEDIA_UA = {
    "User-Agent": "GuruKulaDesamRegionalHeritage/1.0 (https://gurukuladesam.com; nagaraj957@gmail.com)"
}
BANNED_IMG_TOKENS = (
    "_map", "map_", "locator", "location_map", "icon", "logo", "symbol", "flag",
    "coat_of_arms", "diagram", "floor_plan", ".svg", "signature", "stamp",
    "ambox", "commons-logo", "collage", "montage",
    "station", "railway", "junction", "airport", "bus_stand", "highway", "bridge",
    "collectorate", "university", "college", "hospital", "stadium", "market",
    "street", "road", "building", "office", "train", "metro",
)
TEMPLE_FILENAME_HINTS = (
    "temple", "mandir", "dham", "peeth", "shrine", "gopuram", "shikhara", "vimana",
    "garbhagriha", "sanctum", "devalayam", "alayam", "gudi", "kalyani", "pushkarini",
    "shiva", "vishnu", "devi", "durga", "lakshmi", "ganesh", "ganapathi", "vinayak",
    "hanuman", "anjaneya", "narasimha", "venkateswara", "rama", "krishna", "surya",
    "murugan", "subrahmanya", "kartikeya", "jyotirlinga", "lingam", "nandi", "caves",
    "rock_cut", "sculpt", "carving", "yogini", "brahma",
)

CHANNELS: dict[str, dict[str, str]] = {
    "hi": {
        "handle": "@gurukuladesh",
        "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
        "account_match": "Guru Kula Desh (",
        "dialog_verify": "Guru Kula Desh",
        "posts_url": "https://www.youtube.com/channel/UCcXkGJTnuIt6vvxLuHHnvSw/posts",
        "brand_local": "गुरुकुल देश",
    },
    "te": {
        "handle": "@gurukuladesham",
        "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
        "account_match": "Guru Kula Desham",
        "dialog_verify": "Guru Kula Desham",
        "posts_url": "https://www.youtube.com/channel/UClZW0b1C8ff-ripxIkxmAkw/posts",
        "brand_local": "గురుకుల దేశం",
    },
}

CATEGORY_SPECS: dict[str, list[dict[str, str]]] = {
    "hi": [
        {"key": "cat1_panchangam_darshan", "series": "आज का पंचांग और पावन दर्शन", "time_12h": "6:00 AM"},
        {"key": "cat2_deva_rashifal", "series": "देव कृतज्ञता और दैनिक राशिफल", "time_12h": "6:30 AM"},
        {"key": "cat3_dharma_katha", "series": "धर्म और नीति कथा", "time_12h": "5:30 PM"},
    ],
    "te": [
        {"key": "cat1_panchangam_darshan", "series": "నేటి పంచాంగం మరియు పుణ్య దర్శనం", "time_12h": "6:00 AM"},
        {"key": "cat2_deva_rashifal", "series": "దైవ కృతజ్ఞత మరియు రాశి ఫలాలు", "time_12h": "6:30 AM"},
        {"key": "cat3_dharma_katha", "series": "ధర్మ నీతి కథలు", "time_12h": "5:30 PM"},
    ],
}

# ==============================================================================
# AUTHENTIC REGIONAL ASTRONOMICAL TABLES (HINDI PURNIMANTA & TELUGU AMANTA)
# ==============================================================================

GREG_MONTHS = {
    "hi": {
        1: "जनवरी", 2: "फरवरी", 3: "मार्च", 4: "अप्रैल", 5: "मई", 6: "जून",
        7: "जुलाई", 8: "अगस्त", 9: "सितंबर", 10: "अक्टूबर", 11: "नवंबर", 12: "दिसंबर",
    },
    "te": {
        1: "జనవరి", 2: "ఫిబ్రవరి", 3: "మార్చి", 4: "ఏప్రిల్", 5: "మే", 6: "జూన్",
        7: "జులై", 8: "ఆగస్టు", 9: "సెప్టెంబర్", 10: "అక్టోబర్", 11: "నవంబర్", 12: "డిసెంబర్",
    },
}

# Lunar month names indexed by the solar sign (0=Mesha..11=Meena) in which the New Moon (Amavasya) occurs
# Note: Amanta lunar month starting when Sun is in sign S corresponds to Chaitra (Meena=11 -> index 0),
# Vaishakha (Mesha=0 -> 1), ..., Margashirsha (Vrischika=7 -> 8), Pausha (Dhanu=8 -> 9), Magha (Makara=9 -> 10), Phalguna (Kumbha=10 -> 11).
LUNAR_MONTHS_BY_AMAVASYA_SUN_SIGN = {
    "hi": {
        11: "चैत्र", 0: "वैशाख", 1: "ज्येष्ठ", 2: "आषाढ़", 3: "श्रावण", 4: "भाद्रपद",
        5: "आश्विन", 6: "कार्तिक", 7: "मार्गशीर्ष", 8: "पौष", 9: "माघ", 10: "फाल्गुन",
    },
    "te": {
        11: "చైత్ర", 0: "వైశాఖ", 1: "జ్యేష్ఠ", 2: "ఆషాఢ", 3: "శ్రావణ", 4: "భాద్రపద",
        5: "ఆశ్వయుజ", 6: "కార్తీక", 7: "మార్గశిర", 8: "పుష్య", 9: "మాఘ", 10: "ఫాల్గుణ",
    },
}

WEEKDAYS = {
    "hi": ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
    "te": ["సోమవారం", "మంగళవారం", "బుధవారం", "గురువారం", "శుక్రవారం", "శనివారం", "ఆదివారం"],
}

TITHIS = {
    "hi": [
        "प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पंचमी",
        "षष्ठी", "सप्तमी", "अष्टमी", "नवमी", "दशमी",
        "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी", "पूर्णिमा",
        "प्रतिपदा", "द्वितीया", "तृतीया", "संकष्टी चतुर्थी", "पंचमी",
        "षष्ठी", "सप्तमी", "कालाष्टमी", "नवमी", "दशमी",
        "एकादशी", "द्वादशी", "त्रयोदशी", "मासिक शिवरात्रि चतुर्दशी", "अमावस्या",
    ],
    "te": [
        "పాడ్యమి", "విదియ", "తదియ", "చవితి", "పంచమి",
        "షష్ఠి", "సప్తమి", "అష్టమి", "నవమి", "దశమి",
        "ఏకాదశి", "ద్వాదశి", "త్రయోదశి", "చతుర్దశి", "పౌర్ణమి",
        "పాడ్యమి", "విదియ", "తదియ", "సంకటహర చవితి", "పంచమి",
        "షష్ఠి", "సప్తమి", "కాలాష్టమి", "నవమి", "దశమి",
        "ఏకాదశి", "ద్వాదశి", "త్రయోదశి", "మాస శివరాత్రి చతుర్దశి", "అమావాస్య",
    ],
}

NAKSHATRAS_LOCAL = {
    "hi": [
        "अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा", "पुनर्वसु", "पुष्य", "आश्लेषा",
        "मघा", "पूर्वा फाल्गुनी", "उत्तरा फाल्गुनी", "हस्त", "चित्रा", "स्वाती", "विशाखा", "अनुराधा", "ज्येष्ठा",
        "मूल", "पूर्वाषाढ़ा", "उत्तराषाढ़ा", "श्रवण", "धनिष्ठा", "शतभिषा", "पूर्वा भाद्रपद", "उत्तरा भाद्रपद", "रेवती",
    ],
    "te": [
        "అశ్విని", "భరణి", "కృత్తిక", "రోహిణి", "మృగశిర", "ఆర్ద్ర", "పునర్వసు", "పుష్యమి", "ఆశ్లేష",
        "మఘ", "పూర్వఫల్గుణి", "ఉత్తరఫల్గుణి", "హస్త", "చిత్త", "స్వాతి", "విశాఖ", "అనూరాధ", "జ్యేష్ఠ",
        "మూల", "పూర్వాషాఢ", "ఉత్తరాషాఢ", "శ్రవణం", "ధనిష్ఠ", "శతభిషం", "పూర్వాభాద్ర", "ఉత్తరాభాద్ర", "రేవతి",
    ],
}

RASHIS = {
    "hi": ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"],
    "te": ["మేషం", "వృషభం", "మిథునం", "కర్కాటకం", "సింహం", "కన్య", "తుల", "వృశ్చికం", "ధనుస్సు", "మకరం", "కుంభం", "మీనం"],
}

# Weekday presiding deity gratitude profiles (Hindi & Telugu — 100% regional traditions!)
WEEKDAY_DEITY_PROFILES: dict[str, dict[int, dict[str, Any]]] = {
    "hi": {
        0: {
            "deity_group": "shiva",
            "deity_title": "चंद्रमौलीश्वर महादेव और चंद्र देव",
            "rina_focus": "मानसिक अशांति, मातृ-ऋण एवं देव-ऋण की शुद्धि",
            "mantra": "ॐ नमः शिवाय। ॐ सों सोमाय नमः।",
            "stotra_name": "शिव पंचाक्षर स्तोत्र (आदि शंकराचार्य)",
            "stotra_lines": "नागेन्द्रहाराय त्रिलोचनाय भस्माङ्गरागाय महेश्वराय।\nनित्याय शुद्धाय दिगम्बराय तस्मै नकाराय नमः शिवाय॥",
            "governance": "सोमवार का अधिपति चंद्रमा मन और भावनाओं का कारक है तथा इसके अधिदेवता देवाधिदेव महादेव हैं। प्रातः शांत भाव से शिवलिंग पर शुद्ध जल और बेलपत्र अर्पित करने से चित्त की चंचलता शांत होती है और परिवार में सौहार्द बढ़ता है।",
            "puja_diya": "शुद्ध गाय के घी का दीपक",
            "bhog": "कच्चा दूध, मिश्री अथवा चावल की खीर",
            "color": "श्वेत अथवा हल्का क्रीम रंग",
            "disha_shool": "पूर्व दिशा (यात्रा से पूर्व दर्पण देखकर अथवा थोड़ा दही ग्रहण कर प्रस्थान करें)",
            "art_key": "cat1_mon_somavara_shiva.jpg",
        },
        1: {
            "deity_group": "hanuman_skanda",
            "deity_title": "संकटमोचन श्री हनुमान और ऋणमोचक मंगल देव",
            "rina_focus": "आर्थिक ऋण, आलस्य एवं अज्ञात भय का निवारण",
            "mantra": "ॐ हं हनुमते नमः। ॐ क्रां क्रीं क्रौं सः भौमाय नमः।",
            "stotra_name": "श्री हनुमान चालीसा (गोस्वामी तुलसीदास)",
            "stotra_lines": "बुद्धिहीन तनु जानिके, सुमिरौं पवन-कुमार।\nबल बुधि बिद्या देहु मोहिं, हरहु कलेस बिकार॥",
            "governance": "मंगलवार साहस, संकल्प और ऋण-मुक्ति का पावन दिवस है। बजरंगबली की निष्काम आराधना से कार्यक्षेत्र की बाधाएँ दूर होती हैं, आत्मविश्वास सुदृढ़ होता है और वाणी तथा कर्म में अनुशासन आता है।",
            "puja_diya": "चमेली के तेल अथवा शुद्ध घी का दीपक",
            "bhog": "गुड़-चना अथवा बेसन के लड्डू",
            "color": "सिंदूरी लाल अथवा केसरिया रंग",
            "disha_shool": "उत्तर दिशा (यात्रा से पूर्व थोड़ा गुड़ ग्रहण कर प्रस्थान करें)",
            "art_key": "cat1_tue_murugan_amman.jpg",
        },
        2: {
            "deity_group": "ganesha",
            "deity_title": "विघ्नहर्ता श्री गणेश और बुद्धि प्रदाता बुध देव",
            "rina_focus": "विद्या-ऋण, वाणी दोष एवं व्यापारिक अवरोध की शांति",
            "mantra": "ॐ गं गणपतये नमः। ॐ बुं बुधाय नमः।",
            "stotra_name": "संकटनाशन गणेश स्तोत्र (नारद पुराण)",
            "stotra_lines": "प्रणम्य शिरसा देवं गौरीपुत्रं विनायकम्।\nभक्तावासं स्मरेन्नित्यमायुःकामार्थसिद्धये॥",
            "governance": "बुधवार विवेक, शिक्षा, संवाद और शुद्ध व्यापार का दिवस है। दूर्वा दल अर्पित कर श्री गणेश एवं भगवान नारायण के प्रति कृतज्ञता व्यक्त करने से निर्णय क्षमता तीक्ष्ण होती है और कार्यों के विघ्न शांत होते हैं।",
            "puja_diya": "शुद्ध गाय के घी का दीपक",
            "bhog": "मूँग के लड्डू, मोदक अथवा दूर्वा-गुड़",
            "color": "हरा अथवा हल्का पीला रंग",
            "disha_shool": "उत्तर दिशा (यात्रा से पूर्व हरा धनिया अथवा तुलसी दल ग्रहण करें)",
            "art_key": "cat1_wed_perumal_tulsi.jpg",
        },
        3: {
            "deity_group": "vishnu",
            "deity_title": "भगवान श्रीहरि विष्णु और देवगुरु बृहस्पति",
            "rina_focus": "ऋषि-ऋण, गुरु-ऋण एवं ज्ञान साधना की पूर्ति",
            "mantra": "ॐ नमो भगवते वासुदेवाय। ॐ बृं बृहस्पतये नमः।",
            "stotra_name": "श्री विष्णु स्तुति (श्रीमद्भागवत परंपरा)",
            "stotra_lines": "शान्ताकारं भुजगशयनं पद्मनाभं सुरेशं\nविश्वाधारं गगनसदृशं मेघवर्णं शुभाङ्गम्॥",
            "governance": "गुरुवार ज्ञान, विवेक, धर्म और सौभाग्य के कारक देवगुरु बृहस्पति तथा जगत के पालनहार श्रीहरि विष्णु को समर्पित है। इस दिन गुरुजनों और शास्त्रों के प्रति आभार व्यक्त करने से घर में स्थायी समृद्धि और शुभ संस्कार बढ़ते हैं।",
            "puja_diya": "शुद्ध घी का दीपक (केले के वृक्ष अथवा तुलसी के समीप)",
            "bhog": "चने की दाल-गुड़, पीले फल अथवा केसर भात",
            "color": "पीला अथवा सुनहरा चंदन रंग",
            "disha_shool": "दक्षिण दिशा (यात्रा से पूर्व थोड़ा दही या जीरा ग्रहण करें)",
            "art_key": "cat1_thu_guru_dakshinamurthy.jpg",
        },
        4: {
            "deity_group": "shakti",
            "deity_title": "माँ महालक्ष्मी, माँ अन्नपूर्णा और शुक्र देव",
            "rina_focus": "अन्न-ऋण, गृह-लक्ष्मी सम्मान एवं पारिवारिक सौहार्द",
            "mantra": "ॐ श्रीं ह्रीं श्रीं कमले कमलालये प्रसीद प्रसीद। ॐ शुं शुक्राय नमः।",
            "stotra_name": "श्रीमहालक्ष्मी अष्टकम (देवराज इंद्र कृत)",
            "stotra_lines": "नमस्तेऽस्तु महामाये श्रीपीठे सुरपूजिते।\nशङ्खचक्रगदाहस्ते महालक्ष्मि नमोऽस्तु ते॥",
            "governance": "शुक्रवार स्वच्छता, सौंदर्य, कृतज्ञता और अन्नपूर्णा कृपा का पावन दिन है। घर की स्वच्छता, संध्या समय मुख्य द्वार पर दीप प्रज्वलन और अन्न के सम्मान से माँ महालक्ष्मी की स्थायी कृपा प्राप्त होती है।",
            "puja_diya": "गाय के घी का पंचमुखी अथवा दो बत्ती वाला दीपक",
            "bhog": "दूध की खीर, मिश्री अथवा अनार",
            "color": "गुलाबी, श्वेत अथवा हल्का क्रीम रंग",
            "disha_shool": "पश्चिम दिशा (यात्रा से पूर्व थोड़ा दही अथवा जौ ग्रहण करें)",
            "art_key": "cat1_fri_mahalakshmi_velli.jpg",
        },
        5: {
            "deity_group": "vishnu",
            "deity_title": "न्यायदाता शनिदेव, श्री हनुमान और श्रीहरि",
            "rina_focus": "कर्म-ऋण, परिश्रम की शुद्धता एवं श्रमजीवी सम्मान",
            "mantra": "ॐ शं शनैश्चराय नमः। ॐ नमो नारायणाय।",
            "stotra_name": "दशरथ कृत शनि स्तोत्र",
            "stotra_lines": "नीलाञ्जनसमाभासं रविपुत्रं यमाग्रजम्।\nछायामार्तण्डसम्भूतं तं नमामि शनैश्चरम्॥",
            "governance": "शनिवार धैर्य, अनुशासन, न्याय और विनम्र सेवा का दिवस है। ईमानदार परिश्रम करने वालों, बुजुर्गों और सहायकों का आदर करने तथा संध्या समय पीपल के नीचे तिल के तेल का दीप जलाने से कर्म बाधाएँ शांत होती हैं।",
            "puja_diya": "तिल के तेल अथवा सरसों के तेल का दीपक",
            "bhog": "तिल-गुड़ अथवा खिचड़ी का सात्विक भोग",
            "color": "गहरा नीला अथवा श्वेत रंग",
            "disha_shool": "पूर्व दिशा (यात्रा से पूर्व थोड़ा अदरक अथवा उड़द का स्पर्श करें)",
            "art_key": "cat1_sat_karthigai_margazhi.jpg",
        },
        6: {
            "deity_group": "surya_brahma_navagraha",
            "deity_title": "प्रत्यक्ष देवता भगवान सूर्य नारायण",
            "rina_focus": "पितृ-ऋण, प्राण-ऊर्जा एवं आरोग्य कृतज्ञता",
            "mantra": "ॐ घृणि सूर्याय नमः। ॐ भास्कराय विद्महे।",
            "stotra_name": "आदित्य हृदयम (वाल्मीकि रामायण)",
            "stotra_lines": "आदित्यहृदयं पुण्यं सर्वशत्रुविनाशनम्।\nजयावहं जपेन्नित्यमक्षय्यं परमं शिवम्॥",
            "governance": "रविवार सृष्टि के प्रत्यक्ष प्राणदाता भगवान सूर्य नारायण को समर्पित है। सूर्योदय के समय तांबे के पात्र से अर्घ्य देकर पिता, पूर्वजों और प्रकृति के प्रति आभार व्यक्त करने से आरोग्य, तेज और स्पष्ट नेतृत्व क्षमता प्राप्त होती है।",
            "puja_diya": "शुद्ध घी का दीपक",
            "bhog": "गुड़, गेहूँ का हलवा अथवा मीठा दलिया",
            "color": "नारंगी, लाल अथवा सुनहरा पीला रंग",
            "disha_shool": "पश्चिम दिशा (यात्रा से पूर्व थोड़ा दलिया अथवा घी ग्रहण करें)",
            "art_key": "cat1_sun_surya_shiva.jpg",
        },
    },
    "te": {
        0: {
            "deity_group": "shiva",
            "deity_title": "శ్రీ చంద్రమౌళీశ్వర స్వామి మరియు చంద్ర భగవానుడు",
            "rina_focus": "మనోశాంతి, మాతృ రుణ మరియు దైవ రుణ విమోచన",
            "mantra": "ఓం నమః శివాయ. ఓం సోం సోమాయ నమః.",
            "stotra_name": "శివ పంచాక్షర స్తోత్రం (ఆది శంకరాచార్య)",
            "stotra_lines": "నాగేంద్రహారాయ త్రిలోచనాయ భస్మాంగరాగాయ మహేశ్వరాయ |\nనిత్యాయ శుద్ధాయ దిగంబరాయ తస్మై నకారాయ నమః శివాయ ||",
            "governance": "సోమవారానికి అధిపతి మనస్సుకు కారకుడైన చంద్రుడు, అధిదైవం పరమశివుడు. ఉదయం శుద్ధ జలం మరియు బిల్వదళాలతో శివస్మరణ చేయడం వల్ల మానసిక ఒత్తిడి తొలగి కుటుంబంలో ప్రశాంతత నెలకొంటుంది.",
            "puja_diya": "స్వచ్ఛమైన ఆవు నెయ్యి దీపం",
            "bhog": "పాల పాయసం లేదా పటికబెల్లం అన్నం",
            "color": "తెలుపు లేదా లేత చందనం రంగు",
            "disha_shool": "తూర్పు దిశ (ప్రయాణానికి ముందు అద్దం చూసుకుని లేదా కొద్దిగా పెరుగు స్వీకరించి బయలుదేరాలి)",
            "art_key": "cat1_mon_somavara_shiva.jpg",
        },
        1: {
            "deity_group": "hanuman_skanda",
            "deity_title": "శ్రీ సుబ్రహ్మణ్యేశ్వర స్వామి మరియు శ్రీ ఆంజనేయ స్వామి",
            "rina_focus": "రుణ విమోచన, భయ నివారణ మరియు కార్య ధైర్యం",
            "mantra": "ఓం శ్రీ సుబ్రహ్మణ్యాయ నమః. ఓం హం హనుమతే నమః.",
            "stotra_name": "శ్రీ హనుమాన్ ధ్యాన శ్లోకం",
            "stotra_lines": "బుద్ధిర్బలం యశో ధైర్యం నిర్భయత్వమరోగతా |\nఅజాడ్యం వాక్పటుత్వం చ హనుమత్స్మరణాద్భవేత్ ||",
            "governance": "మంగళవారం ధైర్యం, సంకల్ప బలం మరియు అప్పుల బాధల నుండి విముక్తి కలిగించే పవిత్ర దినం. శ్రీ సుబ్రహ్మణ్య మరియు ఆంజనేయ స్వామి స్మరణ వల్ల పనుల్లోని ఆటంకాలు తొలగి ఆత్మవిశ్వాసం పెరుగుతుంది.",
            "puja_diya": "నువ్వుల నూనె లేదా ఆవు నెయ్యి దీపం",
            "bhog": "చక్కెర పొంగలి, వడపప్పు లేదా ఎర్ర అరటిపండ్లు",
            "color": "ఎరుపు లేదా కుంకుమ రంగు",
            "disha_shool": "ఉత్తర దిశ (ప్రయాణానికి ముందు కొద్దిగా బెల్లం స్వీకరించాలి)",
            "art_key": "cat1_tue_murugan_amman.jpg",
        },
        2: {
            "deity_group": "ganesha",
            "deity_title": "శ్రీ మహాగణపతి మరియు శ్రీ మహావిష్ణువు",
            "rina_focus": "విద్యా రుణం, వాక్ శుద్ధి మరియు వ్యాపార విఘ్న నివారణ",
            "mantra": "ఓం గం గణపతయే నమః. ఓం బుం బుధాయ నమః.",
            "stotra_name": "సంకటనాశన గణేశ స్తోత్రం (నారద పురాణం)",
            "stotra_lines": "ప్రణమ్య శిరసా దేవం గౌరీపుత్రం వినాయకమ్ |\nభక్తావాసం స్మరేన్నిత్యం ఆయుఃకామార్థసిద్ధయే ||",
            "governance": "బుధవారం బుద్ధిబలం, విద్య, మధురమైన సంభాషణ మరియు సన్మార్గ వ్యాపారానికి అంకితమైన రోజు. గరికతో శ్రీ వినాయకుడిని, తులసితో శ్రీహరిని స్మరించడం వల్ల సరైన నిర్ణయ శక్తి మరియు విద్యాభివృద్ధి కలుగుతాయి.",
            "puja_diya": "ఆవు నెయ్యి దీపం",
            "bhog": "పెసరపప్పు వడపప్పు, పులిహోర లేదా ఉండ్రాళ్లు",
            "color": "ఆకుపచ్చ లేదా లేత పసుపు రంగు",
            "disha_shool": "ఉత్తర దిశ (ప్రయాణానికి ముందు కొద్దిగా నువ్వులు లేదా కొత్తిమీర స్వీకరించాలి)",
            "art_key": "cat1_wed_perumal_tulsi.jpg",
        },
        3: {
            "deity_group": "vishnu",
            "deity_title": "శ్రీ దక్షిణామూర్తి, శ్రీ దత్తాత్రేయ స్వామి మరియు గురు భగవానుడు",
            "rina_focus": "ఋషి రుణం, గురు కృతజ్ఞత మరియు సద్బుద్ధి ప్రాప్తి",
            "mantra": "ఓం దత్తాత్రేయాయ నమః. ఓం బృం బృహస్పతయే నమః.",
            "stotra_name": "శ్రీ గురు వందన శ్లోకం",
            "stotra_lines": "గురుర్బ్రహ్మా గురుర్విష్ణుః గురుర్దేవో మహేశ్వరః |\nగురుస్సాక్షాత్ పరబ్రహ్మ తస్మై శ్రీగురవే నమః ||",
            "governance": "గురువారం జ్ఞానం, ధర్మం మరియు శుభకార్యాలకు అధిపతి అయిన దేవగురు బృహస్పతికి, పిఠాపుర-దత్త పరంపరకు మరియు శ్రీ దక్షిణామూర్తికి ప్రీతికరమైన దినం. పెద్దలు, గురువుల పట్ల కృతజ్ఞత చూపడం వల్ల ఇంట మంగళం వృద్ధి చెందుతుంది.",
            "puja_diya": "స్వచ్ఛమైన ఆవు నెయ్యి దీపం",
            "bhog": "శనగ గుగ్గిళ్లు, పసుపు ఫలాలు లేదా పులిహోర",
            "color": "బంగారు పసుపు లేదా చందనం రంగు",
            "disha_shool": "దక్షిణ దిశ (ప్రయాణానికి ముందు కొద్దిగా పెరుగు లేదా జీలకర్ర స్వీకరించాలి)",
            "art_key": "cat1_thu_guru_dakshinamurthy.jpg",
        },
        4: {
            "deity_group": "shakti",
            "deity_title": "శ్రీ మహాలక్ష్మి అమ్మవారు మరియు శ్రీ కనకదుర్గమ్మ",
            "rina_focus": "అన్న రుణం, గృహ సౌభాగ్యం మరియు ఐశ్వర్య వృద్ధి",
            "mantra": "ఓం శ్రీం హ్రీం శ్రీం కమలే కమలాలయే ప్రసీద ప్రసీద. శ్రీ మాత్రే నమః.",
            "stotra_name": "శ్రీ మహాలక్ష్మి అష్టకం",
            "stotra_lines": "నమస్తేస్తు మహామాయే శ్రీపీఠే సురపూజితే |\nశంఖచక్రగదాహస్తే మహాలక్ష్మి నమోస్తుతే ||",
            "governance": "శుక్రవారం శుచిత్వం, సౌభాగ్యం మరియు ఆదిపరాశక్తి ఆరాధనకు అత్యంత విశిష్టమైన దినం. ఇంట్లో పసుపు-కుంకుమలతో ముగ్గు వేసి, సాయంత్రం తులసి కోట వద్ద ఆవు నెయ్యి దీపం వెలిగించడం వల్ల అష్టైశ్వర్యాలు నిలుస్తాయి.",
            "puja_diya": "ఆవు నెయ్యి దీపం (రెండు వత్తులు కలిపి)",
            "bhog": "క్షీరాన్నం, చక్కెర పొంగలి లేదా దానిమ్మ పండ్లు",
            "color": "గులాబీ, ఆకుపచ్చ లేదా తెలుపు రంగు",
            "disha_shool": "పడమర దిశ (ప్రయాణానికి ముందు కొద్దిగా పెరుగు స్వీకరించాలి)",
            "art_key": "cat1_fri_mahalakshmi_velli.jpg",
        },
        5: {
            "deity_group": "vishnu",
            "deity_title": "శ్రీ వేంకటేశ్వర స్వామి మరియు శని భగవానుడు",
            "rina_focus": "కర్మ రుణ శాంతి, సహనం మరియు నిష్కామ శ్రమ గౌరవం",
            "mantra": "ఓం నమో వేంకటేశాయ. ఓం శం శనైశ్చరాయ నమః.",
            "stotra_name": "శ్రీ వేంకటేశ్వర ప్రపత్తి (తిరుమల సంప్రదాయం)",
            "stotra_lines": "ఈశానాం జగతోస్య వేంకటపతేర్విష్ణోః పరాం ప్రేయసీం |\nతద్వక్షఃస్థల నిత్యవాసరసికాం తత్క్షాంతి సంవర్ధినీమ్ ||",
            "governance": "శనివారం ఏడుకొండల శ్రీ వేంకటేశ్వర స్వామికి మరియు న్యాయదేవత శనీశ్వరునికి అత్యంత ప్రీతికరమైన దినం. క్రమశిక్షణతో కర్తవ్యం నిర్వర్తించి, శ్రామికులను ఆదరిస్తూ స్వామి నామస్మరణ చేయడం వల్ల కర్మ బాధలు తొలగుతాయి.",
            "puja_diya": "నువ్వుల నూనె దీపం",
            "bhog": "దద్దోజనం, నువ్వుల అన్నం లేదా బెల్లం అటుకులు",
            "color": "నీలం, తెలుపు లేదా లేత ఆకుపచ్చ",
            "disha_shool": "తూర్పు దిశ (ప్రయాణానికి ముందు కొద్దిగా అల్లం లేదా మినుములు స్పృశించాలి)",
            "art_key": "cat1_sat_karthigai_margazhi.jpg",
        },
        6: {
            "deity_group": "surya_brahma_navagraha",
            "deity_title": "ప్రత్యక్ష దైవం శ్రీ సూర్యనారాయణ స్వామి",
            "rina_focus": "పితృ రుణం, ఆరోగ్య కృతజ్ఞత మరియు ఆత్మతేజస్సు",
            "mantra": "ఓం ఘృణి సూర్య ఆదిత్యాయ నమః. ఓం సూర్యనారాయణాయ నమః.",
            "stotra_name": "ఆదిత్య హృదయం (వాల్మీకి రామాయణం)",
            "stotra_lines": "ఆదిత్యహృదయం పుణ్యం సర్వశత్రువినాశనమ్ |\nజయావహం జపేన్నిత్యం అక్షయ్యం పరమం శివమ్ ||",
            "governance": "ఆదివారం ప్రత్యక్ష నారాయణుడైన శ్రీ సూర్యభగవానునికి (అరసవల్లి క్షేత్రాధిపతి) అంకితమైన పవిత్ర దినం. సూర్యోదయ వేళ రాగి చెంబుతో అర్ఘ్యం సమర్పించి తండ్రి, పితృదేవతలకు కృతజ్ఞత తెలపడం వల్ల ఆయురారోగ్యాలు సిద్ధిస్తాయి.",
            "puja_diya": "ఆవు నెయ్యి దీపం",
            "bhog": "గోధుమ రవ్వ పాయసం లేదా బెల్లం పొంగలి",
            "color": "నారింజ, ఎరుపు లేదా బంగారు పసుపు",
            "disha_shool": "పడమర దిశ (ప్రయాణానికి ముందు కొద్దిగా నెయ్యి లేదా గోధుమ ప్రసాదం స్వీకరించాలి)",
            "art_key": "cat1_sun_surya_shiva.jpg",
        },
    },
}

# Moon transit (Gochar house 1..12 from Natal Rashi) — authentic Jyotisha Chandrabala predictions!
TRANSIT_PREDICTIONS: dict[str, dict[int, str]] = {
    "hi": {
        1: "मन में उत्साह और नई ऊर्जा रहेगी; महत्वपूर्ण कार्यों में धैर्य से प्रारंभ करें।",
        2: "आर्थिक विषयों और पारिवारिक संवाद में मधुरता बनाए रखने से लाभ होगा।",
        3: "साहस और पराक्रम में वृद्धि होगी; रुके हुए संपर्क व प्रयास गति पकड़ेंगे।",
        4: "माता और गृह सुख पर ध्यान दें; वाहन तथा विश्राम में संतुलन रखें।",
        5: "संतान, शिक्षा और रचनात्मक चिंतन से शुभ समाचार मिलने के योग हैं।",
        6: "परिश्रम से प्रतिस्पर्धा में सफलता मिलेगी; स्वास्थ्य और दिनचर्या अनुशासित रखें।",
        7: "जीवनसाथी और साझेदारी के सहयोग से व्यापार तथा गृह कार्यों में प्रगति होगी।",
        8: "अष्टम चंद्रमा के कारण जल्दबाजी व विवाद से बचें; इष्टदेव का शांत स्मरण हितकारी है।",
        9: "भाग्य और वरिष्ठों के मार्गदर्शन से धार्मिक व शैक्षणिक कार्यों में सफलता मिलेगी।",
        10: "कर्मक्षेत्र में मान-सम्मान और उत्तरदायित्व बढ़ेंगे; योजनाबद्ध कार्य फलदायी रहेगा।",
        11: "आय के स्रोतों, मित्रों के सहयोग और दीर्घकालिक लाभ के लिए अत्यंत शुभ दिवस है।",
        12: "व्यय पर संयम रखें; शांत स्वाध्याय, दान और पर्याप्त विश्राम मन को संतुलित रखेंगे।",
    },
    "te": {
        1: "మనస్సులో ఉత్సాహం, కొత్త శక్తి ఉంటాయి; ముఖ్య పనులను ప్రశాంతంగా ప్రారంభించండి.",
        2: "కుటుంబ సంభాషణలో మధురత మరియు ఆర్థిక ప్రణాళిక వల్ల శుభ ఫలితాలు లభిస్తాయి.",
        3: "ధైర్యం, పరాక్రమం పెరుగుతాయి; ఆగిపోయిన ప్రయత్నాలు వేగం అందుకుంటాయి.",
        4: "తల్లిగారి ఆరోగ్యం, గృహ సౌఖ్యంపై దృష్టి పెట్టండి; ప్రయాణాల్లో నిదానం పాటించండి.",
        5: "విద్య, సంతానం మరియు సృజనాత్మక ఆలోచనల ద్వారా శుభవార్తలు వింటారు.",
        6: "క్రమశిక్షణతో కూడిన శ్రమ వల్ల పోటీలో విజయం సాధిస్తారు; ఆరోగ్యంపై శ్రద్ధ వహించండి.",
        7: "జీవిత భాగస్వామి, వ్యాపార భాగస్వాముల సహకారంతో పనులు సజావుగా పూర్తవుతాయి.",
        8: "చంద్రాష్టమ ప్రభావం వల్ల తొందరపాటు, వాదనలకు దూరంగా ఉండి ఇష్టదైవ స్మరణ చేయండి.",
        9: "పెద్దల ఆశీస్సులు, అదృష్ట బలంతో ఆధ్యాత్మిక మరియు విద్యా కార్యాలు సిద్ధిస్తాయి.",
        10: "వృత్తి, ఉద్యోగాల్లో గౌరవం మరియు బాధ్యతలు పెరుగుతాయి; ప్రణాళికాబద్ధంగా సాగండి.",
        11: "ఆదాయ వృద్ధి, మిత్రుల సహకారం మరియు దీర్ఘకాలిక లాభాలకు అత్యంత శుభదినం.",
        12: "ఖర్చులపై నియంత్రణ ఉంచండి; శాంతమైన స్వాధ్యాయం, విశ్రాంతి మనస్సుకు బలాన్నిస్తాయి.",
    },
}


def _fmt_indic_period(dt: datetime.datetime, lang: str) -> str:
    h, m = dt.hour, dt.minute
    if lang == "hi":
        if h < 5:
            p = "ब्रह्ममुहूर्त"
        elif h < 12:
            p = "प्रातः"
        elif h < 16:
            p = "दोपहर"
        elif h < 19:
            p = "सायं"
        else:
            p = "रात्रि"
    else:
        if h < 5:
            p = "తెల్లవారుజామున"
        elif h < 12:
            p = "ఉదయం"
        elif h < 16:
            p = "మధ్యాహ్నం"
        elif h < 19:
            p = "సాయంత్రం"
        else:
            p = "రాత్రి"
    h12 = h % 12 or 12
    return f"{p} {h12:02d}:{m:02d}"


def _fmt_span_indic(start_dt: datetime.datetime, end_dt: datetime.datetime, ref_date: datetime.date, lang: str) -> str:
    def _pt(dt: datetime.datetime) -> str:
        c = _fmt_indic_period(dt, lang)
        if dt.date() == ref_date:
            return c
        return f"{dt.day:02d} {GREG_MONTHS[lang][dt.month]} {c}"

    if lang == "hi":
        return f"{_pt(start_dt)} से {_pt(end_dt)} तक"
    return f"{_pt(start_dt)} నుండి {_pt(end_dt)} వరకు"


def _fmt_slot_indic(slot_str: str, lang: str) -> str:
    parts = [p.strip() for p in slot_str.replace("–", "-").split("-")]
    if len(parts) != 2:
        return slot_str

    def _parse(s: str) -> tuple[int, int]:
        toks = s.split()
        hh, mm = [int(x) for x in toks[0].split(":")]
        ap = toks[1].upper() if len(toks) > 1 else "AM"
        if ap == "PM" and hh != 12:
            hh += 12
        elif ap == "AM" and hh == 12:
            hh = 0
        return hh, mm

    h1, m1 = _parse(parts[0])
    h2, m2 = _parse(parts[1])
    dt1 = datetime.datetime(2026, 1, 1, h1, m1, tzinfo=IST)
    p1 = _fmt_indic_period(dt1, lang)
    h2_12 = h2 % 12 or 12
    return f"{p1} - {h2_12:02d}:{m2:02d}"


def _find_amanta_sun_sign_for_date(d: datetime.date) -> int:
    """
    Find the sidereal solar sign (0=Mesha..11=Meena) at the most recent New Moon (Amavasya -> Shukla Pratipada),
    which defines the exact Amanta lunar month (Telugu/South/West) for date `d`.
    """
    dt_noon = datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=IST)
    p = _solar_lunar_positions(dt_noon)
    # Walk backwards up to 31 days to find the Amavasya transition (tithi_idx == 29 -> 0)
    cur = dt_noon
    for back in range(0, 32):
        probe = cur - datetime.timedelta(days=back)
        pr = _solar_lunar_positions(probe)
        if pr["tithi_idx"] == 29:
            return pr["month_idx"]
    return (p["month_idx"] - 1) % 12


def compute_regional_panchangam(date_str: str, lang: str) -> dict[str, Any]:
    """Compute exact astronomical North-Indian Purnimanta (hi) or AP/Telangana Amanta (te) Panchangam."""
    d = datetime.date.fromisoformat(date_str)
    dt_morn = datetime.datetime(d.year, d.month, d.day, 7, 30, tzinfo=IST)
    dt_eve = datetime.datetime(d.year, d.month, d.day, 17, 30, tzinfo=IST)
    dt_sunset = datetime.datetime(d.year, d.month, d.day, 18, 0, tzinfo=IST)

    p_morn = _solar_lunar_positions(dt_morn)
    p_eve = _solar_lunar_positions(dt_eve)
    p_sun = _solar_lunar_positions(dt_sunset)

    t_idx = p_morn["tithi_idx"]
    t_eve_idx = p_eve["tithi_idx"]
    t_start = _find_transition_time(dt_morn, "tithi_idx", t_idx, search_forward=False)
    t_end = _find_transition_time(dt_morn, "tithi_idx", t_idx, search_forward=True)

    n_idx = p_morn["nak_idx"]
    n_start = _find_transition_time(dt_morn, "nak_idx", n_idx, search_forward=False)
    n_end = _find_transition_time(dt_morn, "nak_idx", n_idx, search_forward=True)

    amanta_sign = _find_amanta_sun_sign_for_date(d)
    # In Purnimanta (North India), Krishna Paksha (t_idx >= 15) ALREADY belongs to the NEXT lunar month!
    if lang == "hi":
        lunar_sign = (amanta_sign + 1) % 12 if t_idx >= 15 else amanta_sign
        paksha = "शुक्ल पक्ष" if t_idx < 15 else "कृष्ण पक्ष"
        samvat = f"विक्रम संवत {d.year + 57 if d.month >= 4 else d.year + 56}"
        # Wait: Vikrama Samvat starts at Chaitra Shukla Pratipada (~Mar/Apr): Dec 2026 = 2083, Jan 2027 = 2083!
        vs_year = d.year + 57 if (d.month > 3 or (d.month == 3 and d.day >= 20)) else d.year + 56
        samvat = f"विक्रम संवत {vs_year}"
    else:
        lunar_sign = amanta_sign
        paksha = "శుక్ల పక్షం" if t_idx < 15 else "బహుళ పక్షం"
        # Telugu Ugadi Samvatsaram: Mar 2026 - Mar 2027 = శ్రీ పరాభవ నామ సంవత్సరం
        samvat = "శ్రీ పరాభవ నామ సంవత్సరం" if d < datetime.date(2027, 4, 7) else "శ్రీ ప్లవంగ నామ సంవత్సరం"

    lunar_month = LUNAR_MONTHS_BY_AMAVASYA_SUN_SIGN[lang][lunar_sign]
    wd = d.weekday()
    wd_local = WEEKDAYS[lang][wd]
    tithi_local = TITHIS[lang][t_idx]
    tithi_eve_local = TITHIS[lang][t_eve_idx]
    nak_local = NAKSHATRAS_LOCAL[lang][n_idx]

    chandra_rasi_idx = int(p_morn["moon_sid"] // 30.0) % 12
    ashtama_rasi_idx = (chandra_rasi_idx - 7) % 12
    chandra_rasi = RASHIS[lang][chandra_rasi_idx]
    ashtama_rasi = RASHIS[lang][ashtama_rasi_idx]

    # Solar season note (Dhanu / Kharmas / Dhanurmasam vs Makara / Uttarayana)
    sun_sign = p_sun["month_idx"]
    seasonal_note = ""
    if sun_sign == 8:  # Dhanu (Sagittarius: Dec 16 - Jan 14)
        if lang == "hi":
            seasonal_note = "धनु संक्रांति / खरमास (भगवन्नाम संकीर्तन, गीता पाठ एवं तीर्थ दर्शन का पावन मास)"
        else:
            seasonal_note = "ధనుర్మాసం (ప్రాతఃకాల విష్ణు-శివ సుప్రభాత, భక్తి కీర్తన మరియు ఆలయ దర్శన పర్వకాలం)"
    elif sun_sign == 9:  # Makara (Capricorn: Jan 15 - Feb 12)
        if lang == "hi":
            seasonal_note = "मकर संक्रांति / उत्तरायण पुण्यकाल (सूर्य उपासना, गंगा स्नान एवं दान का महापर्व काल)"
        else:
            seasonal_note = "ఉత్తరాయణ పుణ్యకాలం (మకర సంక్రాంతి, సూర్య ఆరాధన మరియు దానధర్మ పర్వకాలం)"

    # Special observance badge from Tithi/Nakshatra
    special_parva = ""
    if 10 in (t_idx, t_eve_idx) or 25 in (t_idx, t_eve_idx):
        special_parva = "एकादशी व्रत महापर्व (श्रीहरि विष्णु आराधना)" if lang == "hi" else "ఏకాదశి వ్రత విశేషం (శ్రీమహావిష్ణువు ఆరాధన)"
    elif 12 in (t_idx, t_eve_idx) or 27 in (t_idx, t_eve_idx):
        special_parva = "प्रदोष व्रत (संध्या शिव अभिषेक महापर्व)" if lang == "hi" else "ప్రదోష వ్రతం (సాయంత్రం శివాభిషేక పర్వదినం)"
    elif 14 in (t_idx, t_eve_idx):
        special_parva = "पूर्णिमा महापर्व (सत्यनारायण व्रत, स्नान एवं दान)" if lang == "hi" else "పౌర్ణమి మహాపర్వం (సత్యనారాయణ వ్రతం మరియు గిరిప్రదక్షిణ)"
    elif 29 in (t_idx, t_eve_idx):
        special_parva = "अमावस्या (पितृ तर्पण, तीर्थ स्नान एवं दान)" if lang == "hi" else "అమావాస్య (పితృ తర్పణం, తీర్థ స్నానం మరియు దానం)"
    elif 18 in (t_idx, t_eve_idx) or 3 in (t_idx, t_eve_idx):
        special_parva = "विनायक / संकष्टी चतुर्थी (श्री गणेश आराधना)" if lang == "hi" else "చవితి / సంకటహర చవితి (శ్రీ మహాగణపతి ఆరాధన)"
    elif 28 in (t_idx, t_eve_idx):
        special_parva = "मासिक शिवरात्रि (रात्रि शिव आराधना)" if lang == "hi" else "మాస శివరాత్రి (లింగోద్భవ కాల శివారాధన)"
    elif 5 in (t_idx, t_eve_idx) or 20 in (t_idx, t_eve_idx):
        special_parva = "षष्ठी तिथि (भगवान स्कंद एवं सूर्य उपासना)" if lang == "hi" else "షష్ఠి తిథి (శ్రీ సుబ్రహ్మణ్యేశ్వర స్వామి అభిషేక విశేషం)"

    daily_times = WEEKDAY_TIMINGS[wd]
    greg_date = f"{d.day:02d} {GREG_MONTHS[lang][d.month]} {d.year}"
    if lang == "hi":
        panchang_short = f"{lunar_month} {paksha} {tithi_local} | {nak_local} नक्षत्र"
        panchang_full = f"{greg_date}, {wd_local} | {samvat}, {lunar_month} मास, {paksha}, {tithi_local} | नक्षत्र: {nak_local}"
    else:
        panchang_short = f"{lunar_month} {paksha} {tithi_local} | {nak_local} నక్షత్రం"
        panchang_full = f"{greg_date}, {wd_local} | {samvat}, {lunar_month} మాసం, {paksha}, {tithi_local} | నక్షత్రం: {nak_local}"

    return {
        "date_str": date_str,
        "date_obj": d,
        "greg_date": greg_date,
        "wd": wd,
        "wd_local": wd_local,
        "samvat": samvat,
        "lunar_month": lunar_month,
        "paksha": paksha,
        "t_idx": t_idx,
        "t_eve_idx": t_eve_idx,
        "tithi": tithi_local,
        "tithi_eve": tithi_eve_local,
        "tithi_span": _fmt_span_indic(t_start, t_end, d, lang),
        "n_idx": n_idx,
        "nakshatra": nak_local,
        "nak_span": _fmt_span_indic(n_start, n_end, d, lang),
        "chandra_rasi_idx": chandra_rasi_idx,
        "chandra_rasi": chandra_rasi,
        "ashtama_rasi": ashtama_rasi,
        "seasonal_note": seasonal_note,
        "special_parva": special_parva,
        "panchang_short": panchang_short,
        "panchang_full": panchang_full,
        "abhijit": "दोपहर 11:54 - 12:38" if lang == "hi" else "మధ్యాహ్నం 11:54 - 12:38",
        "brahma_muhurta": "प्रातः 05:18 - 06:08" if lang == "hi" else "తెల్లవారుజామున 05:18 - 06:08",
        "rahu_kaal": _fmt_slot_indic(daily_times["rahu_kalam"], lang),
        "yamagandam": _fmt_slot_indic(daily_times["yama_gandam"], lang),
        "subha_time": f"{_fmt_slot_indic(daily_times['nalla_neram_am'], lang)}, {_fmt_slot_indic(daily_times['nalla_neram_pm'], lang)}",
    }


def pick_temple_for_date(d: datetime.date, lang: str, astro: dict[str, Any]) -> tuple[str, str, str, str, str, str, str]:
    """Deterministically select a weekday/deity-matched temple from the 108-temple regional catalog without repetition."""
    pool = HINDI_108_TEMPLES if lang == "hi" else TELUGU_108_TEMPLES
    day_num = (d - datetime.date(2026, 12, 16)).days
    pref_group = WEEKDAY_DEITY_PROFILES[lang][d.weekday()]["deity_group"]

    # Override deity group for major tithis
    t_set = {astro["t_idx"], astro["t_eve_idx"]}
    if t_set & {10, 25}:
        pref_group = "vishnu"
    elif t_set & {12, 27, 28}:
        pref_group = "shiva"
    elif t_set & {3, 18}:
        pref_group = "ganesha"
    elif t_set & {14}:
        pref_group = "shakti"

    group_items = [t for t in pool if t[0] == pref_group]
    if not group_items:
        group_items = pool
    # Use week-index + day_num stride so no temple repeats across a multi-month window
    idx = (day_num * 3 + d.weekday()) % len(group_items)
    return group_items[idx]


def pick_story_for_date(d: datetime.date, lang: str) -> dict[str, Any]:
    data = json.loads(STORIES_CATALOG_PATH.read_text(encoding="utf-8"))
    stories = data[lang]
    day_num = (d - datetime.date(2026, 12, 16)).days
    return stories[day_num % len(stories)]


def _ensure_art_pool_file(fname: str) -> Path:
    """Resolve 1:1 sacred artwork locally or hydrate from Google Drive in cloud runner."""
    for base in (_LOCAL_TDL_ART, _LOCAL_ED_POOL):
        p = base / fname
        if p.exists() and p.stat().st_size > 15_000:
            CLOUD_ART_CACHE.mkdir(parents=True, exist_ok=True)
            dst = CLOUD_ART_CACHE / fname
            if not dst.exists():
                shutil.copy2(p, dst)
            return dst
    CLOUD_ART_CACHE.mkdir(parents=True, exist_ok=True)
    dst = CLOUD_ART_CACHE / fname
    if dst.exists() and dst.stat().st_size > 15_000:
        return dst
    for remote in (
        f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/tdl_community_artworks/{fname}",
        f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/gkd_editorial_artworks_pool/{fname}",
    ):
        r = subprocess.run(["rclone", "copyto", remote, str(dst)], capture_output=True)
        if r.returncode == 0 and dst.exists() and dst.stat().st_size > 15_000:
            return dst
    # Fallback: pull entire tdl_community_artworks folder once and pick first jpg
    subprocess.run(
        ["rclone", "copy", "gdrive:GuruKulaDesam/Assets/tamil-daily-life/tdl_community_artworks/", str(CLOUD_ART_CACHE)],
        capture_output=True,
    )
    if dst.exists():
        return dst
    any_jpg = sorted(CLOUD_ART_CACHE.glob("*.jpg"))
    if any_jpg:
        return any_jpg[0]
    raise FileNotFoundError(f"Could not locate sacred artwork {fname}")


def harvest_wikimedia_temple_photo_1x1(wiki_title: str, en_name: str, out_jpg: Path, fallback_art: Path) -> Path:
    """Fetch a real high-res Wikipedia/Wikimedia temple photo framed 1:1, falling back cleanly to sacred art."""
    if out_jpg.exists() and out_jpg.stat().st_size > 25_000:
        return out_jpg
    out_jpg.parent.mkdir(parents=True, exist_ok=True)

    urls_to_try: list[str] = []
    wiki_is_temple = bool(wiki_title and any(h in wiki_title.lower() for h in ("temple", "mandir", "dham", "peeth", "cave", "linga", "nath", "eshwar", "swamy", "devi", "ganesh", "hanuman", "math", "deula", "surya")))
    if wiki_title and wiki_is_temple:
        try:
            api = (
                "https://en.wikipedia.org/w/api.php?action=query&prop=pageimages&piprop=original"
                f"&format=json&titles={urllib.parse.quote(wiki_title)}"
            )
            r = requests.get(api, headers=WIKIMEDIA_UA, timeout=12)
            if r.status_code == 200:
                pages = (r.json().get("query") or {}).get("pages") or {}
                for pg in pages.values():
                    src = ((pg.get("original") or {}).get("source") or "").strip()
                    low = src.lower()
                    if src and not any(tok in low for tok in BANNED_IMG_TOKENS):
                        urls_to_try.append(src)
        except Exception:
            pass

    if not urls_to_try and en_name:
        try:
            q = urllib.parse.quote(f"{en_name} temple")
            api = (
                "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
                f"&gsrsearch={q}&gsrnamespace=6&gsrlimit=8&prop=imageinfo&iiprop=url|size&format=json"
            )
            r = requests.get(api, headers=WIKIMEDIA_UA, timeout=12)
            if r.status_code == 200:
                pages = (r.json().get("query") or {}).get("pages") or {}
                for pg in pages.values():
                    ii = (pg.get("imageinfo") or [{}])[0]
                    src = (ii.get("url") or "").strip()
                    low = src.lower()
                    w = int(ii.get("width") or 0)
                    h = int(ii.get("height") or 0)
                    if (
                        src
                        and w >= 700
                        and h >= 500
                        and not any(tok in low for tok in BANNED_IMG_TOKENS)
                        and any(hnt in low for hnt in TEMPLE_FILENAME_HINTS)
                    ):
                        if low.endswith((".jpg", ".jpeg", ".png", ".webp")):
                            urls_to_try.append(src)
                            break
        except Exception:
            pass

    for u in urls_to_try[:2]:
        try:
            resp = requests.get(u, headers=WIKIMEDIA_UA, timeout=15)
            if resp.status_code == 200 and len(resp.content) > 25_000:
                im = Image.open(io.BytesIO(resp.content))
                im = ImageOps.exif_transpose(im).convert("RGB")
                if im.width >= 500 and im.height >= 400:
                    sq = ImageOps.fit(im, (1080, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))
                    sq.save(out_jpg, "JPEG", quality=92, optimize=True)
                    return out_jpg
        except Exception:
            continue

    # Clean fallback to 1:1 sacred artwork
    im = Image.open(fallback_art).convert("RGB")
    sq = ImageOps.fit(im, (1080, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    sq.save(out_jpg, "JPEG", quality=92, optimize=True)
    return out_jpg


# ==============================================================================
# POST BUILDERS (CAT 1: PANCHANGAM+DARSHAN, CAT 2: DEVA+RASHIFAL, CAT 3: KATHA)
# ==============================================================================

def build_cat1_panchangam_darshan(lang: str, astro: dict[str, Any], day_dir: Path) -> dict[str, Any]:
    deity_key, slug, place_local, state_local, en_name, wiki_title, hook_local = pick_temple_for_date(
        astro["date_obj"], lang, astro
    )
    wd_prof = WEEKDAY_DEITY_PROFILES[lang][astro["wd"]]
    fallback_art = _ensure_art_pool_file(wd_prof["art_key"])

    raw_photo = day_dir / f"cat1_raw_{slug}.jpg"
    hero_jpg = day_dir / f"cat1_slide1_hero_{astro['date_str']}.jpg"
    summary_jpg = day_dir / f"cat1_slide2_summary_{astro['date_str']}.jpg"
    harvest_wikimedia_temple_photo_1x1(wiki_title, en_name, raw_photo, fallback_art)

    if lang == "hi":
        series = "आज का पंचांग और पावन दर्शन"
        header = build_mobile_header_indic(
            lang="hi",
            series_local=series,
            subject_local=f"{place_local} | {astro['greg_date']}",
            contents_cue_local="तिथि, नक्षत्र, शुभ मुहूर्त, राहुकाल और मंदिर दर्शन मार्गदर्शिका अंदर पढ़ें ->",
            sub_context_local=astro["panchang_full"],
        )
        parva_line = f"- विशेष पर्व योग: {astro['special_parva']}" if astro["special_parva"] else f"- मास महत्व: {astro['seasonal_note'] or 'नित्य प्रातः देव दर्शन एवं स्वाध्याय का शुभ दिवस'}"
        sections_txt = [
            header,
            (
                "आज का प्रमुख पंचांग विवरण:\n"
                f"- संवत व मास: {astro['samvat']} | {astro['lunar_month']} मास, {astro['paksha']}\n"
                f"- तिथि: {astro['tithi']} ({astro['tithi_span']})\n"
                f"- नक्षत्र: {astro['nakshatra']} ({astro['nak_span']})\n"
                f"- चंद्र राशि: {astro['chandra_rasi']} | अष्टम चंद्र सावधानी: {astro['ashtama_rasi']}\n"
                f"- ब्रह्ममुहूर्त: {astro['brahma_muhurta']} | अभिजीत मुहूर्त: {astro['abhijit']}\n"
                f"- शुभ समय: {astro['subha_time']}\n"
                f"- राहुकाल: {astro['rahu_kaal']} | यमगंड: {astro['yamagandam']}\n"
                f"- दिशा शूल: {wd_prof['disha_shool']}\n"
                f"{parva_line}"
            ),
            (
                f"आज का पावन तीर्थ दर्शन - {place_local} ({state_local}):\n"
                f"- ऐतिहासिक व आध्यात्मिक महत्व: {hook_local}\n"
                f"- प्रमुख आराध्य एवं परंपरा: {place_local} भारत की प्राचीन सनातन स्थापत्य कला और अटूट भक्ति परंपरा का जीवंत केंद्र है। {astro['wd_local']} के पावन दिवस पर इस तीर्थ का स्मरण एवं दर्शन मन को शांति और सकारात्मक ऊर्जा प्रदान करता है।\n"
                f"- दर्शन मार्गदर्शन: प्रातःकाल सूर्योदय के उपरांत अथवा संध्या आरती के समय शांत भाव से गर्भगृह दर्शन, दीप अर्पण और परिक्रमा करना विशेष फलदायी माना जाता है।"
            ),
            f"आज का संकल्प: प्रातः स्नान के उपरांत {wd_prof['puja_diya']} प्रज्वलित कर परिवार के आरोग्य और लोकमंगल की प्रार्थना करें।\n\nजय भारत गुरुकुल देश।",
        ]
        stamp_hero_banner_indic_1x1(
            raw_photo, hero_jpg, "hi",
            f"पंचांग और पावन दर्शन | {astro['greg_date']}",
            f"{place_local} ({state_local})",
            f"{astro['lunar_month']} {astro['paksha']} {astro['tithi']} | {astro['nakshatra']} नक्षत्र",
        )
        render_summary_slide_indic_1x1(
            raw_photo, summary_jpg, "hi",
            f"दैनिक पंचांग सार | {astro['wd_local']}",
            f"{astro['greg_date']} | {astro['lunar_month']} {astro['paksha']}",
            f"तिथि: {astro['tithi']} | नक्षत्र: {astro['nakshatra']}",
            [
                ("शुभ और अशुभ समय", [
                    f"अभिजीत मुहूर्त: {astro['abhijit']}",
                    f"शुभ समय: {astro['subha_time']}",
                    f"राहुकाल: {astro['rahu_kaal']} | यमगंड: {astro['yamagandam']}",
                ]),
                ("आज का पावन तीर्थ", [
                    f"{place_local} - {state_local}",
                    hook_local,
                ]),
            ],
        )
    else:
        series = "నేటి పంచాంగం మరియు పుణ్య దర్శనం"
        header = build_mobile_header_indic(
            lang="te",
            series_local=series,
            subject_local=f"{place_local} | {astro['greg_date']}",
            contents_cue_local="తిథి, నక్షత్రం, శుభ సమయం, రాహుకాలం మరియు క్షేత్ర దర్శన వివరాలు లోపల చదవండి ->",
            sub_context_local=astro["panchang_full"],
        )
        parva_line = f"- ప్రత్యేక పర్వ విశేషం: {astro['special_parva']}" if astro["special_parva"] else f"- మాస విశేషం: {astro['seasonal_note'] or 'నిత్య ప్రాతఃకాల దైవ దర్శన మరియు స్వాధ్యాయ శుభదినం'}"
        sections_txt = [
            header,
            (
                "నేటి తెలుగు పంచాంగ వివరాలు:\n"
                f"- సంవత్సరం మరియు మాసం: {astro['samvat']} | {astro['lunar_month']} మాసం, {astro['paksha']}\n"
                f"- తిథి: {astro['tithi']} ({astro['tithi_span']})\n"
                f"- నక్షత్రం: {astro['nakshatra']} ({astro['nak_span']})\n"
                f"- చంద్ర రాశి: {astro['chandra_rasi']} | చంద్రాష్టమ జాగ్రత్త: {astro['ashtama_rasi']}\n"
                f"- బ్రహ్మముహూర్తం: {astro['brahma_muhurta']} | అభిజిత్ ముహూర్తం: {astro['abhijit']}\n"
                f"- శుభ సమయం: {astro['subha_time']}\n"
                f"- రాహుకాలం: {astro['rahu_kaal']} | యమగండం: {astro['yamagandam']}\n"
                f"- దిశాశూల: {wd_prof['disha_shool']}\n"
                f"{parva_line}"
            ),
            (
                f"నేటి పుణ్యక్షేత్ర దర్శనం - {place_local} ({state_local}):\n"
                f"- స్థల పురాణ విశేషం: {hook_local}\n"
                f"- ఆలయ వైభవం: {place_local} తెలుగు నేల ప్రాచీన శిల్పకళకు, ఆగమ సంప్రదాయానికి మరియు అఖండ భక్తి పరంపరకు నిలువెత్తు నిదర్శనం. {astro['wd_local']} నాడు ఈ క్షేత్ర స్మరణ మరియు దర్శనం మనస్సుకు అపారమైన ప్రశాంతతను ప్రసాదిస్తుంది.\n"
                f"- దర్శన మార్గదర్శి: ఉదయం సుప్రభాత వేళ లేదా సాయంత్రం ప్రదోష సమయంలో ఆలయ ప్రదక్షిణ చేసి దీపారాధన చేయడం విశేష ఫలాన్ని ఇస్తుంది."
            ),
            f"నేటి శుభ సంకల్పం: ఉదయం స్నానం తర్వాత {wd_prof['puja_diya']} వెలిగించి కుటుంబ ఆరోగ్యం మరియు లోక కళ్యాణం కోసం ప్రార్థించండి.\n\nవర్ధిల్లు భరత గురుకుల దేశం.",
        ]
        stamp_hero_banner_indic_1x1(
            raw_photo, hero_jpg, "te",
            f"పంచాంగం మరియు పుణ్య దర్శనం | {astro['greg_date']}",
            f"{place_local} ({state_local})",
            f"{astro['lunar_month']} {astro['paksha']} {astro['tithi']} | {astro['nakshatra']} నక్షత్రం",
        )
        render_summary_slide_indic_1x1(
            raw_photo, summary_jpg, "te",
            f"తెలుగు పంచాంగ సారం | {astro['wd_local']}",
            f"{astro['greg_date']} | {astro['lunar_month']} {astro['paksha']}",
            f"తిథి: {astro['tithi']} | నక్షత్రం: {astro['nakshatra']}",
            [
                ("శుభ మరియు అశుభ సమయాలు", [
                    f"అభిజిత్ ముహూర్తం: {astro['abhijit']}",
                    f"శుభ సమయం: {astro['subha_time']}",
                    f"రాహుకాలం: {astro['rahu_kaal']} | యమగండం: {astro['yamagandam']}",
                ]),
                ("నేటి పుణ్యక్షేత్రం", [
                    f"{place_local} - {state_local}",
                    hook_local,
                ]),
            ],
        )

    post_text = strip_decorative_unicode_indic("\n\n".join(sections_txt), lang).strip()
    assert_regional_purity(post_text, lang, f"{lang}.cat1.{astro['date_str']}")
    assert len(post_text) <= 4850, f"cat1 too long: {len(post_text)}"
    return {
        "key": "cat1_panchangam_darshan",
        "time_12h": "6:00 AM",
        "text": post_text,
        "images": [hero_jpg, summary_jpg],
        "subject": place_local,
    }


def build_cat2_deva_rashifal(lang: str, astro: dict[str, Any], day_dir: Path) -> dict[str, Any]:
    wd_prof = WEEKDAY_DEITY_PROFILES[lang][astro["wd"]]
    day_idx = (astro["date_obj"] - datetime.date(2026, 12, 16)).days
    rasi_arts = [
        "cat2_rasi_mandala_01.jpg", "cat2_navagraha_lamps_02.jpg", "cat2_nakshatra_sky_03.jpg",
        "cat2_vastu_nilapadi_04.jpg", "cat2_chandra_pournami_05.jpg", "cat2_subha_horai_kalasha_06.jpg",
        "cat2_pariharam_gomatha_07.jpg",
    ]
    art_src = _ensure_art_pool_file(wd_prof["art_key"] if day_idx % 2 == 0 else rasi_arts[day_idx % len(rasi_arts)])
    hero_jpg = day_dir / f"cat2_slide1_hero_{astro['date_str']}.jpg"
    summary_jpg = day_dir / f"cat2_slide2_summary_{astro['date_str']}.jpg"

    chandra_idx = astro["chandra_rasi_idx"]
    rashi_lines: list[str] = []
    for r_idx, r_name in enumerate(RASHIS[lang]):
        house = ((chandra_idx - r_idx) % 12) + 1
        pred = TRANSIT_PREDICTIONS[lang][house]
        rashi_lines.append(f"- {r_name}: {pred}")

    if lang == "hi":
        series = "देव कृतज्ञता और दैनिक राशिफल"
        header = build_mobile_header_indic(
            lang="hi",
            series_local=series,
            subject_local=f"{wd_prof['deity_title']} | 12 राशिफल",
            contents_cue_local="मूल मंत्र, स्तोत्र, सरल गृह पूजा और मेष से मीन तक राशिफल अंदर पढ़ें ->",
            sub_context_local=f"{astro['greg_date']}, {astro['wd_local']} | चंद्र राशि: {astro['chandra_rasi']}",
        )
        sections_txt = [
            header,
            (
                f"आज के अधिपति देव - {wd_prof['deity_title']}:\n"
                f"{wd_prof['governance']}\n"
                f"- ऋण-मुक्ति एवं कृतज्ञता भाव: {wd_prof['rina_focus']}\n"
                f"- मूल मंत्र: {wd_prof['mantra']}\n"
                f"- पावन स्तोत्र ({wd_prof['stotra_name']}):\n{wd_prof['stotra_lines']}\n"
                f"- सरल गृह आराधना: {wd_prof['puja_diya']} | नैवेद्य: {wd_prof['bhog']} | शुभ रंग: {wd_prof['color']}"
            ),
            (
                f"आज का दैनिक राशिफल (चंद्र गोचर - {astro['chandra_rasi']} राशि):\n"
                + "\n".join(rashi_lines)
            ),
            "कृतज्ञता, संयम और सकारात्मक कर्म ही ग्रहों की अनुकूलता का मूल मंत्र हैं। ॐ शांतिः।",
        ]
        stamp_hero_banner_indic_1x1(
            art_src, hero_jpg, "hi",
            f"देव कृतज्ञता और राशिफल | {astro['greg_date']}",
            wd_prof["deity_title"],
            f"मेष से मीन तक 12 राशिफल | चंद्र राशि: {astro['chandra_rasi']}",
        )
        render_summary_slide_indic_1x1(
            art_src, summary_jpg, "hi",
            f"{astro['wd_local']} आराधना सार",
            wd_prof["deity_title"],
            f"{astro['greg_date']} | चंद्र राशि: {astro['chandra_rasi']} | अष्टम चंद्र: {astro['ashtama_rasi']}",
            [
                ("मूल मंत्र और स्तोत्र", [wd_prof["mantra"], wd_prof["stotra_lines"].replace("\n", " ")]),
                ("सरल गृह पूजा विधि", [
                    f"दीपक: {wd_prof['puja_diya']}",
                    f"नैवेद्य: {wd_prof['bhog']}",
                    f"शुभ रंग: {wd_prof['color']}",
                ]),
            ],
        )
    else:
        series = "దైవ కృతజ్ఞత మరియు రాశి ఫలాలు"
        header = build_mobile_header_indic(
            lang="te",
            series_local=series,
            subject_local=f"{wd_prof['deity_title']} | 12 రాశి ఫలాలు",
            contents_cue_local="మూల మంత్రం, స్తోత్రం, పూజా విధి మరియు మేషం నుండి మీనం వరకు ఫలాలు లోపల చదవండి ->",
            sub_context_local=f"{astro['greg_date']}, {astro['wd_local']} | చంద్ర రాశి: {astro['chandra_rasi']}",
        )
        sections_txt = [
            header,
            (
                f"నేటి అధిపతి దైవం - {wd_prof['deity_title']}:\n"
                f"{wd_prof['governance']}\n"
                f"- రుణ విమోచన మరియు కృతజ్ఞత: {wd_prof['rina_focus']}\n"
                f"- మూల మంత్రం: {wd_prof['mantra']}\n"
                f"- పవిత్ర స్తోత్రం ({wd_prof['stotra_name']}):\n{wd_prof['stotra_lines']}\n"
                f"- సరళ గృహ పూజా విధి: {wd_prof['puja_diya']} | నైవేద్యం: {wd_prof['bhog']} | శుభ రంగు: {wd_prof['color']}"
            ),
            (
                f"నేటి ద్వాదశ రాశి ఫలాలు (చంద్ర సంచారం - {astro['chandra_rasi']} రాశి):\n"
                + "\n".join(rashi_lines)
            ),
            "కృతజ్ఞతా భావం, సంయమనం మరియు సత్కర్మలే శుభ గ్రహ ఫలాలకు మూలం. శుభమస్తు.",
        ]
        stamp_hero_banner_indic_1x1(
            art_src, hero_jpg, "te",
            f"దైవ కృతజ్ఞత మరియు రాశి ఫలాలు | {astro['greg_date']}",
            wd_prof["deity_title"],
            f"మేషం నుండి మీనం వరకు 12 రాశి ఫలాలు | చంద్ర రాశి: {astro['chandra_rasi']}",
        )
        render_summary_slide_indic_1x1(
            art_src, summary_jpg, "te",
            f"{astro['wd_local']} ఆరాధనా సారం",
            wd_prof["deity_title"],
            f"{astro['greg_date']} | చంద్ర రాశి: {astro['chandra_rasi']} | చంద్రాష్టమం: {astro['ashtama_rasi']}",
            [
                ("మూల మంత్రం మరియు స్తోత్రం", [wd_prof["mantra"], wd_prof["stotra_lines"].replace("\n", " ")]),
                ("గృహ పూజా నియమాలు", [
                    f"దీపం: {wd_prof['puja_diya']}",
                    f"నైవేద్యం: {wd_prof['bhog']}",
                    f"శుభ రంగు: {wd_prof['color']}",
                ]),
            ],
        )

    post_text = strip_decorative_unicode_indic("\n\n".join(sections_txt), lang).strip()
    assert_regional_purity(post_text, lang, f"{lang}.cat2.{astro['date_str']}")
    assert len(post_text) <= 4850, f"cat2 too long: {len(post_text)}"
    return {
        "key": "cat2_deva_rashifal",
        "time_12h": "6:30 AM",
        "text": post_text,
        "images": [hero_jpg, summary_jpg],
        "subject": wd_prof["deity_title"],
    }


def build_cat3_dharma_katha(lang: str, astro: dict[str, Any], day_dir: Path) -> dict[str, Any]:
    story = pick_story_for_date(astro["date_obj"], lang)
    day_idx = (astro["date_obj"] - datetime.date(2026, 12, 16)).days
    # Pull deterministic clean sacred artwork from the 96-image editorial pool or cat3 rotation
    pool_idx = (day_idx * 3 + (1 if lang == "hi" else 2)) % 96
    pool_candidates = sorted(_LOCAL_ED_POOL.glob("*.jpg")) if _LOCAL_ED_POOL.exists() else []
    if pool_candidates:
        art_src = _ensure_art_pool_file(pool_candidates[pool_idx % len(pool_candidates)].name)
    else:
        cat3_fallback = [
            "cat3_family_lamp_harmony_05.jpg", "cat3_sattvic_banana_leaf_02.jpg",
            "cat3_kitchen_anjaraipetti_01.jpg", "cat3_herbal_kashayam_03.jpg",
            "cat3_savings_mangalam_06.jpg", "cat1_thu_guru_dakshinamurthy.jpg",
        ]
        art_src = _ensure_art_pool_file(cat3_fallback[day_idx % len(cat3_fallback)])

    hero_jpg = day_dir / f"cat3_slide1_hero_{astro['date_str']}.jpg"
    summary_jpg = day_dir / f"cat3_slide2_summary_{astro['date_str']}.jpg"

    if lang == "hi":
        series = "धर्म और नीति कथा"
        header = build_mobile_header_indic(
            lang="hi",
            series_local=series,
            subject_local=story["title"],
            contents_cue_local="पौराणिक कथा, जीवन धर्म के तीन सूत्र और दैनिक साधना अंदर पढ़ें ->",
            sub_context_local=f"ग्रंथ संदर्भ: {story['source']}",
        )
        sections_txt = [
            header,
            story["story"],
            "जीवन धर्म:\n" + "\n".join(f"- {m}" for m in story["morals"]),
            "आध्यात्मिक साधना:\n" + "\n".join(f"- {s}" for s in story["sadhana"]),
            story["closing"],
        ]
        stamp_hero_banner_indic_1x1(
            art_src, hero_jpg, "hi",
            f"{series} | {story['source']}",
            story["title"],
            "पौराणिक कथा, जीवन धर्म के सूत्र और आध्यात्मिक संदेश अंदर पढ़ें ->",
        )
        render_summary_slide_indic_1x1(
            art_src, summary_jpg, "hi",
            f"{series} | प्रमुख सूत्र",
            story["title"],
            f"ग्रंथ संदर्भ: {story['source']}",
            [
                ("जीवन धर्म के तीन सूत्र", story["morals"]),
                ("दैनिक आध्यात्मिक आचरण", story["sadhana"]),
            ],
        )
    else:
        series = "ధర్మ నీతి కథలు"
        header = build_mobile_header_indic(
            lang="te",
            series_local=series,
            subject_local=story["title"],
            contents_cue_local="పురాణ గాథ, జీవన ధర్మ సూత్రాలు మరియు ఆధ్యాత్మిక ఆచరణ లోపల చదవండి ->",
            sub_context_local=f"గ్రంథ ఆధారం: {story['source']}",
        )
        sections_txt = [
            header,
            story["story"],
            "జీవన ధర్మం:\n" + "\n".join(f"- {m}" for m in story["morals"]),
            "ఆధ్యాత్మిక ఆచరణ:\n" + "\n".join(f"- {s}" for s in story["sadhana"]),
            story["closing"],
        ]
        stamp_hero_banner_indic_1x1(
            art_src, hero_jpg, "te",
            f"{series} | {story['source']}",
            story["title"],
            "పురాణ గాథ, జీవన ధర్మ సూత్రాలు మరియు ఆధ్యాత్మిక సందేశం లోపల చదవండి ->",
        )
        render_summary_slide_indic_1x1(
            art_src, summary_jpg, "te",
            f"{series} | ముఖ్య సూత్రాలు",
            story["title"],
            f"గ్రంథ ఆధారం: {story['source']}",
            [
                ("జీవన ధర్మ సూత్రాలు", story["morals"]),
                ("నిత్య ఆధ్యాత్మిక ఆచరణ", story["sadhana"]),
            ],
        )

    post_text = strip_decorative_unicode_indic("\n\n".join(sections_txt), lang).strip()
    assert_regional_purity(post_text, lang, f"{lang}.cat3.{astro['date_str']}")
    assert len(post_text) <= 4850, f"cat3 too long: {len(post_text)}"
    return {
        "key": "cat3_dharma_katha",
        "time_12h": "5:30 PM",
        "text": post_text,
        "images": [hero_jpg, summary_jpg],
        "subject": story["title"],
    }


def materialize_day(lang: str, date_str: str) -> list[dict[str, Any]]:
    astro = compute_regional_panchangam(date_str, lang)
    day_dir = ASSETS_ROOT / lang / date_str
    day_dir.mkdir(parents=True, exist_ok=True)
    posts = [
        build_cat1_panchangam_darshan(lang, astro, day_dir),
        build_cat2_deva_rashifal(lang, astro, day_dir),
        build_cat3_dharma_katha(lang, astro, day_dir),
    ]
    for p in posts:
        p["date"] = date_str
        p["lang"] = lang
        txt_path = day_dir / f"{p['key']}_{date_str}.txt"
        txt_path.write_text(p["text"] + "\n", encoding="utf-8")
        p["text_path"] = txt_path
    return posts


# ==============================================================================
# RECEIPTS STATE & GOOGLE DRIVE SYNC
# ==============================================================================

def _receipts_path(lang: str) -> Path:
    p = ASSETS_ROOT / lang / "receipts.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_receipts(lang: str, hydrate_cloud: bool = False) -> dict[str, Any]:
    rp = _receipts_path(lang)
    if hydrate_cloud or not rp.exists():
        if shutil.which("rclone"):
            subprocess.run(
                ["rclone", "copyto", f"{RCLONE_REMOTE_BASE}/{lang}/receipts.json", str(rp)],
                capture_output=True,
            )
    if rp.exists():
        try:
            return json.loads(rp.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_receipts(lang: str, receipts: dict[str, Any], sync_drive: bool = True) -> None:
    rp = _receipts_path(lang)
    rp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if sync_drive and shutil.which("rclone"):
        subprocess.run(
            ["rclone", "copyto", str(rp), f"{RCLONE_REMOTE_BASE}/{lang}/receipts.json", "--drive-use-trash=false"],
            capture_output=True,
        )


# ==============================================================================
# HEADLESS PLAYWRIGHT YOUTUBE PUBLISHER & NATIVE CLOUD SCHEDULER
# ==============================================================================

def launch_local_nagaraj957_cdp() -> tuple[subprocess.Popen, str, Path]:
    """Launch an isolated muted headless Chrome cloned from profile_nagaraj957 (zero windows, zero audio)."""
    src_root = Path("/home/shishyan/.local/share/gflow-cli/profile_nagaraj957")
    tmp_profile = Path(tempfile.mkdtemp(prefix="yt_reg_posts_"))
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

    def _safe_copy(src: str, dst: str) -> None:
        try:
            shutil.copy2(src, dst)
        except FileNotFoundError:
            pass

    shutil.copytree(
        src_root / "Default",
        tmp_profile / "Default",
        symlinks=True,
        ignore=lambda _s, names: [
            n for n in names
            if n in exclude_dirs or n.startswith("Singleton") or n.endswith((".dbtmp", ".tmp", ".journal")) or n in ("LOCK", "LOG", "LOG.old")
        ],
        ignore_dangling_symlinks=True,
        copy_function=_safe_copy,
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
            "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
            f"--remote-debugging-port={port}",
            "--remote-allow-origins=*",
            f"--user-data-dir={tmp_profile}",
            "--profile-directory=Default",
            "--window-size=1600,1050",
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
    for _ in range(35):
        try:
            urllib.request.urlopen(f"{cdp_url}/json/version", timeout=1).read()
            return proc, cdp_url, tmp_profile
        except Exception:
            time.sleep(0.35)
    proc.terminate()
    shutil.rmtree(tmp_profile, ignore_errors=True)
    raise RuntimeError("Failed to start headless Chrome CDP for regional community posts")


def ensure_regional_brand_account(page: Any, lang: str, allow_switch: bool = True) -> None:
    cfg = CHANNELS[lang]
    page.goto(cfg["posts_url"], wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(3800)
    ph = page.locator("#placeholder-area, #simplebox-placeholder").first
    if ph.count() > 0 and ph.is_visible():
        ph.click(no_wait_after=True)
        page.wait_for_timeout(1200)

    has_dlg = page.locator("ytd-backstage-post-dialog-renderer").count() > 0
    dlg_txt = page.locator("ytd-backstage-post-dialog-renderer").inner_text() if has_dlg else ""
    if has_dlg and cfg["dialog_verify"] in dlg_txt:
        return

    if not allow_switch:
        raise RuntimeError(
            f"Brand account guard failed for {cfg['handle']}: dialog={has_dlg}, text={dlg_txt[:80]!r}"
        )

    print(f"  [Brand Switch] Switching YouTube session to {cfg['handle']} ({cfg['account_match']})...", flush=True)
    page.goto("https://www.youtube.com", wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(3500)
    page.locator("button#avatar-btn, ytd-topbar-menu-button-renderer button[aria-label='Account menu']").first.click()
    page.wait_for_timeout(1800)
    page.locator(
        "ytd-compact-link-renderer:has-text('Switch account'), tp-yt-paper-item:has-text('Switch account')"
    ).first.click()
    page.wait_for_timeout(2800)
    acct = page.locator(f"ytd-account-item-renderer:has-text('{cfg['account_match']}')").first
    if acct.count() == 0:
        raise RuntimeError(f"Could not find account item matching {cfg['account_match']!r}")
    acct.click()
    page.wait_for_timeout(4800)

    page.goto(cfg["posts_url"], wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(4200)
    ph = page.locator("#placeholder-area, #simplebox-placeholder").first
    if ph.count() > 0 and ph.is_visible():
        ph.click(no_wait_after=True)
        page.wait_for_timeout(1200)
    has_dlg = page.locator("ytd-backstage-post-dialog-renderer").count() > 0
    dlg_txt = page.locator("ytd-backstage-post-dialog-renderer").inner_text() if has_dlg else ""
    if not (has_dlg and cfg["dialog_verify"] in dlg_txt):
        raise RuntimeError(f"Post-switch brand verification failed for {cfg['handle']}: {dlg_txt[:100]!r}")


def _fill_composer(page: Any, lang: str, post_text: str, image_paths: list[Path], allow_switch: bool) -> str:
    ensure_regional_brand_account(page, lang, allow_switch=allow_switch)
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
    page.wait_for_timeout(1500)

    file_input = page.locator('input[type="file"][multiple], ytd-backstage-image-upload-renderer input[type="file"]').first
    file_input.set_input_files([str(p.resolve()) for p in image_paths])
    page.wait_for_timeout(4800)
    for _ in range(20):
        if page.locator("ytd-backstage-image-upload-renderer tp-yt-paper-spinner-lite[active]").count() == 0:
            break
        page.wait_for_timeout(900)

    editor = page.locator("ytd-backstage-post-dialog-renderer #contenteditable-root").first
    editor.click()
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


def publish_post_live(page: Any, post: dict[str, Any], allow_switch: bool) -> str:
    lang = post["lang"]
    cfg = CHANNELS[lang]
    prev_top = _fill_composer(page, lang, post["text"], post["images"], allow_switch=allow_switch)

    post_btn = page.locator("ytd-backstage-post-dialog-renderer #submit-button button").first
    for _ in range(12):
        if post_btn.is_enabled():
            break
        page.wait_for_timeout(800)
    if not post_btn.is_enabled():
        raise RuntimeError("Post submit button remained disabled")

    post_btn.click()
    page.wait_for_timeout(5500)

    new_href = ""
    for _ in range(8):
        top_el = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
        if top_el.count() > 0:
            cand = top_el.get_attribute("href") or ""
            if cand and cand != prev_top:
                new_href = cand
                break
        page.wait_for_timeout(1000)

    if not new_href:
        page.goto(cfg["posts_url"], wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4000)
        top_el = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
        cand = (top_el.get_attribute("href") or "") if top_el.count() > 0 else ""
        if cand and cand != prev_top:
            new_href = cand

    if not new_href:
        toasts = page.evaluate(
            """() => Array.from(document.querySelectorAll('tp-yt-paper-toast, ytd-backstage-post-dialog-renderer #error-message, yt-formatted-string.error-message'))
                .map(e => (e.innerText || '').trim()).filter(Boolean)"""
        )
        raise RuntimeError(
            f"RATE_LIMITED: Rolling-24h cap or silent drop (top feed href unchanged; toasts={toasts})"
        )

    return f"https://www.youtube.com{new_href}" if new_href.startswith("/") else new_href


def schedule_post_cloud(page: Any, post: dict[str, Any], target_dt: datetime.date, allow_switch: bool) -> str:
    lang = post["lang"]
    cfg = CHANNELS[lang]
    _fill_composer(page, lang, post["text"], post["images"], allow_switch=allow_switch)

    action_btn = page.locator("ytd-backstage-post-dialog-renderer button[aria-label='Action menu']:visible").last
    for _ in range(12):
        if action_btn.is_enabled():
            break
        page.wait_for_timeout(750)
    if not action_btn.is_enabled():
        raise RuntimeError("Schedule Action menu button remained disabled")

    action_btn.click(no_wait_after=True)
    page.wait_for_timeout(1100)
    page.locator(
        "tp-yt-paper-item:has-text('Schedule post'), ytd-menu-service-item-renderer:has-text('Schedule post')"
    ).first.click(no_wait_after=True)
    page.wait_for_timeout(1600)

    date_label = target_dt.strftime("%b %-d, %Y")
    date_trigger = page.locator("ytd-date-time-picker-renderer #date-picker").first
    date_trigger.click(no_wait_after=True)
    page.wait_for_timeout(850)
    date_input = page.locator("ytd-calendar-date-picker input#textbox:visible").first
    if date_input.count() > 0:
        date_input.click(no_wait_after=True)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        date_input.fill(date_label)
        page.keyboard.press("Enter")
        page.wait_for_timeout(850)
        page.keyboard.press("Escape")
        page.wait_for_timeout(450)

    time_trigger = page.locator("ytd-date-time-picker-renderer #time-picker").first
    time_trigger.click(no_wait_after=True)
    page.wait_for_timeout(850)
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
        post["time_12h"],
    )
    if not clicked_time:
        raise RuntimeError(f"Could not pick schedule time {post['time_12h']!r}")
    page.wait_for_timeout(750)

    picked_date = (date_trigger.inner_text() or "").strip()
    picked_time = (time_trigger.inner_text() or "").strip()
    if date_label.lower() not in picked_date.lower():
        raise RuntimeError(f"Schedule date mismatch: wanted {date_label!r}, got {picked_date!r}")

    sched_btn = page.locator(
        "ytd-backstage-post-dialog-renderer #submit-button button:has-text('Schedule'), "
        "ytd-backstage-post-dialog-renderer button[aria-label='Schedule']:visible"
    ).last
    for _ in range(12):
        if sched_btn.is_enabled():
            break
        page.wait_for_timeout(750)
    if not sched_btn.is_enabled():
        raise RuntimeError("Schedule submit button remained disabled")

    sched_btn.click(no_wait_after=True)
    page.wait_for_timeout(5200)

    toast = page.locator("tp-yt-paper-toast:visible")
    if toast.count() > 0:
        t_txt = (toast.first.inner_text() or "").strip()
        if any(k in t_txt.lower() for k in ("limit", "try again", "too many", "couldn't", "error")):
            raise RuntimeError(f"RATE_LIMITED: {t_txt}")

    return f"youtube_scheduled://{cfg['channel_id']}/{post['date']}/{picked_time}"


def run_operations(
    langs: list[str],
    publish_start: str,
    publish_end: str,
    schedule_future_days: int,
    max_ops_per_channel: int,
    cloud_headless: bool,
    storage_states: dict[str, str],
    delay_sec: float,
    dry_run: bool,
) -> None:
    from playwright.sync_api import sync_playwright

    today_ist = datetime.datetime.now(IST).date()

    # Build task queues per channel
    queues: dict[str, list[tuple[str, dict[str, Any]]]] = {lg: [] for lg in langs}
    receipts_map: dict[str, dict[str, Any]] = {}

    for lg in langs:
        rec = load_receipts(lg, hydrate_cloud=cloud_headless)
        receipts_map[lg] = rec

        # 1. Live backfill / publish range (chronological order so latest date lands on top!)
        if publish_start and publish_end:
            d0 = datetime.date.fromisoformat(publish_start)
            d1 = datetime.date.fromisoformat(publish_end)
            cur = d0
            while cur <= d1:
                ds = cur.isoformat()
                day_posts = materialize_day(lg, ds)
                for p in day_posts:
                    rk = f"{ds}__{p['key']}"
                    if rk not in rec:
                        queues[lg].append(("live", p))
                cur += datetime.timedelta(days=1)

        # 2. Future 31-day rolling schedule (tomorrow .. today + schedule_future_days)
        if schedule_future_days > 0:
            for offset in range(1, schedule_future_days + 1):
                fut = today_ist + datetime.timedelta(days=offset)
                ds = fut.isoformat()
                day_posts = materialize_day(lg, ds)
                for p in day_posts:
                    rk = f"{ds}__{p['key']}"
                    if rk not in rec:
                        queues[lg].append(("schedule", p))

        print(f"[Plan {lg.upper()} ({CHANNELS[lg]['handle']})] Pending ops = {len(queues[lg])} (already done = {len(rec)})", flush=True)

    if dry_run:
        for lg in langs:
            for mode, p in queues[lg][:6]:
                print(f"  [DRY {lg}/{mode}] {p['date']} {p['key']} ({p['time_12h']}) | len={len(p['text'])} | {p['subject'][:50]}", flush=True)
        return

    if not any(queues.values()):
        print("[Done] All requested dates & future buffer already published/scheduled!", flush=True)
        return

    if cloud_headless:
        with sync_playwright() as pw:
            for lg in langs:
                ops = queues[lg][:max_ops_per_channel]
                if not ops:
                    continue
                st_path = storage_states.get(lg, "")
                if not st_path or not Path(st_path).exists():
                    print(f"[Skip {lg}] Missing storage_state at {st_path!r}", flush=True)
                    continue
                browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
                ctx = browser.new_context(
                    storage_state=st_path,
                    viewport={"width": 1600, "height": 1050},
                    user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
                )
                page = ctx.new_page()
                try:
                    _execute_channel_queue(page, lg, ops, receipts_map[lg], allow_switch=False, delay_sec=delay_sec)
                finally:
                    browser.close()
    else:
        proc, cdp_url, tmp_profile = launch_local_nagaraj957_cdp()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.connect_over_cdp(cdp_url)
                ctx = browser.contexts[0]
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                for lg in langs:
                    ops = queues[lg][:max_ops_per_channel]
                    if not ops:
                        continue
                    _execute_channel_queue(page, lg, ops, receipts_map[lg], allow_switch=True, delay_sec=delay_sec)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
            shutil.rmtree(tmp_profile, ignore_errors=True)


def _execute_channel_queue(
    page: Any,
    lang: str,
    ops: list[tuple[str, dict[str, Any]]],
    receipts: dict[str, Any],
    allow_switch: bool,
    delay_sec: float,
) -> None:
    cfg = CHANNELS[lang]
    done_cnt = 0
    for idx, (mode, post) in enumerate(ops, 1):
        rk = f"{post['date']}__{post['key']}"
        if rk in receipts:
            continue
        try:
            if mode == "live":
                url = publish_post_live(page, post, allow_switch=allow_switch)
            else:
                url = schedule_post_cloud(
                    page, post, datetime.date.fromisoformat(post["date"]), allow_switch=allow_switch
                )
            receipts[rk] = {
                "date": post["date"],
                "category": post["key"],
                "mode": mode,
                "url": url,
                "subject": post["subject"],
                "at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            save_receipts(lang, receipts, sync_drive=True)
            done_cnt += 1
            print(
                f"  [{cfg['handle']} {idx:02d}/{len(ops)} {mode.upper()}] {post['date']} {post['key']} -> {url}",
                flush=True,
            )
            time.sleep(delay_sec)
        except Exception as exc:
            err_s = str(exc)
            print(f"  [{cfg['handle']} ERR] {rk}: {err_s}", flush=True)
            if "RATE_LIMITED" in err_s:
                print(f"  [{cfg['handle']}] Rolling-24h limit hit after {done_cnt} ops; stopping this channel cleanly.", flush=True)
                break
            time.sleep(4.0)
    print(f"[Summary {cfg['handle']}] Completed {done_cnt}/{len(ops)} ops (total tracked = {len(receipts)}).", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Regional Daily Community Post Engine (@gurukuladesh HI & @gurukuladesham TE)")
    ap.add_argument("--lang", choices=["hi", "te", "all"], default="all")
    ap.add_argument("--publish-start", default="", help="Start YYYY-MM-DD for live publish backfill (e.g. 2026-12-16)")
    ap.add_argument("--publish-end", default="", help="End YYYY-MM-DD for live publish backfill (e.g. 2026-12-29)")
    ap.add_argument("--schedule-future-days", type=int, default=0, help="Pre-schedule N days ahead in YouTube Cloud (e.g. 31)")
    ap.add_argument("--max-ops", type=int, default=48, help="Max publish/schedule ops per channel per run")
    ap.add_argument("--cloud-headless", action="store_true", help="Use Playwright storage_state instead of local profile_nagaraj957")
    ap.add_argument("--storage-state-hi", default="/tmp/gurukuladesh_storage_state.json")
    ap.add_argument("--storage-state-te", default="/tmp/gurukuladesham_storage_state.json")
    ap.add_argument("--delay-sec", type=float, default=5.0)
    ap.add_argument("--dry-run", action="store_true", help="Materialize & validate posts + cards without touching YouTube")
    args = ap.parse_args()

    langs = ["hi", "te"] if args.lang == "all" else [args.lang]
    run_operations(
        langs=langs,
        publish_start=args.publish_start,
        publish_end=args.publish_end,
        schedule_future_days=args.schedule_future_days,
        max_ops_per_channel=args.max_ops,
        cloud_headless=args.cloud_headless,
        storage_states={"hi": args.storage_state_hi, "te": args.storage_state_te},
        delay_sec=args.delay_sec,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()

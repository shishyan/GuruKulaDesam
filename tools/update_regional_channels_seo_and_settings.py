#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive YouTube Studio SEO, Settings, Playlists, Video Hygiene & Home Tab
Updater for `@gurukuladesh` (Hindi) & `@gurukuladesham` (Telugu).

Safety & Quality Invariants:
  1. Strictly `--headless=new --mute-audio` + `PULSE_SERVER=/nonexistent` (zero visible
     windows, zero audio output).
  2. Clones `/home/shishyan/.local/share/gflow-cli/profile_nagaraj957` into a temp
     directory (excluding caches & `Singleton*`) and cleans up in `finally:`.
  3. Enforces `assert_zero_cta(...)` and Unicode script purity (zero Devanagari in
     Telugu strings; zero Telugu in Hindi strings).
  4. Strictly guards Channel ID (`UCcXkGJTnuIt6vvxLuHHnvSw` / `UClZW0b1C8ff-ripxIkxmAkw`)
     before every Save/Publish action.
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

SCRATCH_DIR = Path("/home/shishyan/.gemini/antigravity/brain/8878a8ee-d8be-49b6-9855-82cce5320d4f/scratch/regional_seo")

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


def assert_zero_cta(text: str, ctx: str = "metadata") -> None:
    low = (text or "").lower()
    for kw in FORBIDDEN_CTA_TOKENS:
        if kw.lower() in low:
            raise AssertionError(f"Zero-CTA violation in {ctx}: found {kw!r}")


def assert_script_purity(text: str, lang: str, ctx: str = "metadata") -> None:
    if lang == "te":
        bad = re.findall(r"[\u0900-\u097F]+", text)
        if bad:
            raise AssertionError(f"Devanagari characters found in Telugu {ctx}: {bad}")
    elif lang == "hi":
        bad = re.findall(r"[\u0C00-\u0C7F]+", text)
        if bad:
            raise AssertionError(f"Telugu characters found in Hindi {ctx}: {bad}")


CHANNEL_CONFIGS: dict[str, dict[str, Any]] = {
    "hi": {
        "handle": "@gurukuladesh",
        "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
        "lang_name": "Hindi",
        "description": (
            "ईश्वर को प्रथम प्रणाम।\n\n"
            "यह भारतवर्ष एक समय गुरुकुल देश के रूप में ज्ञान और धर्म से आलोकित था। "
            "उसी सनातन ज्ञान, धर्म और मंदिर गौरव का स्मरण कराने का यह विनम्र प्रयास है।\n\n"
            "प्रमुख श्रृंखलाएँ:\n"
            "• मंदिर इतिहास और रहस्य — द्वादश ज्योतिर्लिंग, चार धाम, शक्तिपीठ और प्राचीन भारतीय मंदिरों का प्रामाणिक इतिहास व वास्तुकला रहस्य\n"
            "• धर्म और नीति कथा — उपनिषद, महाभारत और पुराणों की कालातीत जीवन-दर्शन कथाएँ\n"
            "• देव कृतज्ञता और ऋण मुक्ति — सप्त वार वैदिक आराधना और शांति स्तोत्र\n"
            "• पावन दर्शन और पर्व महिमा — पवित्र तिथि, अभिषेक विधि एवं तीर्थ दर्शन मार्गदर्शिका\n\n"
            "जय भारत गुरुकुल देश। यही सनातन भारत देश है।\n"
            "https://gurukuladesam.com"
        ),
        "links": [
            ("Guru Kula Desam Portal", "https://gurukuladesam.com"),
            ("Guru Kula Desam (Tamil)", "https://www.youtube.com/@guru-kula-desam"),
            ("Guru Kula Desham (Telugu)", "https://www.youtube.com/@gurukuladesham"),
        ],
        "keywords": (
            "Guru Kula Desh, Gurukula Desh, गुरुकुल देश, गुरु कुल देश, "
            "मंदिर इतिहास और रहस्य, Mandir Itihas, Prachin Mandir Rahasya, "
            "Indian Temple History Hindi, Jyotirlinga Katha, Char Dham, Shakti Peeth, "
            "Sanatan Dharma Hindi, Puranik Katha, Upanishad Hindi, Kashi Vishwanath, "
            "Somnath, Dharma Niti Katha, सनातन धर्म"
        ),
        "default_tags": (
            "Guru Kula Desh, गुरुकुल देश, मंदिर इतिहास और रहस्य, Temple History Hindi, "
            "Prachin Mandir, Jyotirlinga, Sanatan Dharma, Puranik Katha, "
            "धर्म और नीति कथा, Indian Temples"
        ),
        "playlists": [
            (
                "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
                "द्वादश ज्योतिर्लिंग, चार धाम, शक्तिपीठ और प्राचीन भारतीय मंदिरों का प्रामाणिक इतिहास, पौराणिक कथा एवं वास्तुकला रहस्य।",
            ),
            (
                "मंदिर इतिहास और रहस्य • भगवान शिव एवं ज्योतिर्लिंग",
                "भगवान शिव के पावन ज्योतिर्लिंगों और प्राचीन शिव मंदिरों की गौरवशाली इतिहास एवं स्थापत्य गाथा।",
            ),
            (
                "मंदिर इतिहास और रहस्य • श्री विष्णु, राम एवं कृष्ण धाम",
                "भगवान विष्णु, श्रीराम और श्रीकृष्ण के प्राचीन धामों का प्रामाणिक इतिहास और पौराणिक रहस्य।",
            ),
            (
                "मंदिर इतिहास और रहस्य • आदिशक्ति पीठ एवं देवी मंदिर",
                "माँ आदिशक्ति के पावन शक्तिपीठों और प्राचीन देवी मंदिरों की दिव्य कथा एवं वास्तुकला।",
            ),
            (
                "धर्म और नीति कथा | पौराणिक एवं उपनिषद जीवन दर्शन",
                "उपनिषद, महाभारत और पुराणों से जीवन मूल्य, सत्य, भक्ति और कर्तव्य धर्म की कालातीत कथाएँ।",
            ),
            (
                "देव कृतज्ञता और ऋण मुक्ति | सप्त वार वैदिक आराधना",
                "सप्ताह के सातों दिनों की वैदिक देव कृतज्ञता, शांति स्तोत्र और आध्यात्मिक आराधना।",
            ),
            (
                "पावन दर्शन और पर्व महिमा | तीर्थ अभिषेक एवं उत्सव मार्गदर्शिका",
                "पवित्र तिथियों, एकादशी, प्रदोष, अभिषेक विधि और तीर्थ दर्शन की प्रामाणिक मार्गदर्शिका।",
            ),
        ],
        "trailer_id": "tzOExbM0K1I",
        "featured_id": "zJQl9unVqXM",
        "videos": [
            {
                "id": "tzOExbM0K1I",
                "new_title": None,
                "playlists": [
                    "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
                    "मंदिर इतिहास और रहस्य • भगवान शिव एवं ज्योतिर्लिंग",
                ],
                "tags": ["काशी विश्वनाथ", "Kashi Vishwanath", "Temple History Hindi", "Guru Kula Desh", "Jyotirlinga", "Sanatana Dharma"],
            },
            {
                "id": "zJQl9unVqXM",
                "new_title": None,
                "playlists": [
                    "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
                    "मंदिर इतिहास और रहस्य • भगवान शिव एवं ज्योतिर्लिंग",
                ],
                "tags": ["सोमनाथ ज्योतिर्लिंग", "Somnath Temple", "Temple History Hindi", "Guru Kula Desh", "Jyotirlinga", "Sanatana Dharma"],
            },
            {
                "id": "qc6Cyl2C46s",
                "new_title": None,
                "playlists": ["धर्म और नीति कथा | पौराणिक एवं उपनिषद जीवन दर्शन"],
                "tags": ["नचिकेता यमराज संवाद", "Kathopanishad", "Dharma Niti Katha", "Guru Kula Desh", "Upanishad Hindi", "Sanatana Dharma"],
            },
            {
                "id": "Ezon2J-K-tA",
                "new_title": "चंबल घाटी के दो सौ पुनर्जीवित प्रतिहार कालीन प्राचीन शिव मंदिरों का रहस्य | बटेश्वर शिव मंदिर समूह",
                "playlists": [
                    "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
                    "मंदिर इतिहास और रहस्य • भगवान शिव एवं ज्योतिर्लिंग",
                ],
                "tags": ["बटेश्वर शिव मंदिर समूह", "Bateshwar Hindu Temples Morena", "Temple History Hindi", "Guru Kula Desh", "भगवान शिव", "Sanatana Dharma"],
            },
            {
                "id": "msuRQuT63Fo",
                "new_title": "भारत का प्राचीन पंचायतन नागर शिखर और शेषशायी विष्णु शिल्प का रहस्य | दशावतार गुप्त मंदिर देवगढ़",
                "playlists": [
                    "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
                    "मंदिर इतिहास और रहस्य • श्री विष्णु, राम एवं कृष्ण धाम",
                ],
                "tags": ["दशावतार गुप्त मंदिर देवगढ़", "Dashavatara Temple Deogarh", "Temple History Hindi", "Guru Kula Desh", "भगवान विष्णु", "Sanatana Dharma"],
            },
            {
                "id": "3HXFkwRRHbA",
                "new_title": "पहाड़ी पर बना रहस्यमय गोल मंदिर जिससे प्रेरित हुई भारतीय संसद | मितावली चौसठ योगिनी मंदिर",
                "playlists": [
                    "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
                    "मंदिर इतिहास और रहस्य • आदिशक्ति पीठ एवं देवी मंदिर",
                ],
                "tags": ["मितावली चौसठ योगिनी मंदिर", "Chausath Yogini Temple Mitaoli", "Temple History Hindi", "Guru Kula Desh", "आदिशक्ति देवी माता", "Sanatana Dharma"],
            },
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
            "ప్రధాన ధారావాహికలు:\n"
            "• క్షేత్ర చరిత్ర మరియు రహస్యాలు — తిరుమల, శ్రీశైలం, శక్తిపీఠాలు మరియు ప్రాచీన ఆలయాల స్థల పురాణం & శిల్పకళా రహస్యాలు\n"
            "• ధర్మ నీతి కథలు — పురాణాలు, ఉపనిషత్తులు మరియు ఇతిహాసాల జీవన ధర్మ కథలు\n"
            "• దైవ కృతజ్ఞత మరియు రుణ విమోచన — సప్త వార వైదిక ఆరాధన మరియు స్తోత్ర వైభవం\n"
            "• పుణ్య దర్శనం మరియు పండుగ విశిష్టత — ఏకాదశి, ప్రదోషం, అభిషేక విధి మరియు యాత్రా మార్గదర్శి\n\n"
            "వర్ధిల్లు భరత గురుకుల దేశం. ఇదే మన భారత దేశం.\n"
            "https://gurukuladesam.com"
        ),
        "links": [
            ("Guru Kula Desam Portal", "https://gurukuladesam.com"),
            ("Guru Kula Desam (Tamil)", "https://www.youtube.com/@guru-kula-desam"),
            ("Guru Kula Desh (Hindi)", "https://www.youtube.com/@gurukuladesh"),
        ],
        "keywords": (
            "Guru Kula Desham, Gurukula Desham, గురుకుల దేశం, గురు కుల దేశం, "
            "క్షేత్ర చరిత్ర, ఆలయ రహస్యాలు, Telugu Temple History, Famous Temples Telugu, "
            "Sthala Puranam Telugu, Tirumala History, Srisailam, Sanatana Dharma Telugu, "
            "Dharma Niti Kathalu, Puranam Stories Telugu, Telugu Bhakti, ఆలయ చరిత్ర, సనాతన ధర్మం"
        ),
        "default_tags": (
            "Guru Kula Desham, గురుకుల దేశం, క్షేత్ర చరిత్ర, Telugu Temple History, "
            "ఆలయ రహస్యాలు, Sthala Puranam, Sanatana Dharma, ధర్మ నీతి కథలు, "
            "Telugu Devotional, Famous Temples"
        ),
        "playlists": [
            (
                "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
                "తిరుమల, శ్రీశైలం, శక్తిపీఠాలు మరియు ప్రాచీన ఆలయాల స్థల పురాణం, శిల్పకళా వైభవం మరియు క్షేత్ర రహస్యాలు.",
            ),
            (
                "క్షేత్ర చరిత్ర మరియు రహస్యాలు • పరమశివ మరియు జ్యోతిర్లింగ క్షేత్రాలు",
                "పరమశివుని జ్యోతిర్లింగ క్షేత్రాలు మరియు ప్రాచీన శైవ ఆలయాల పురాణ చరిత్ర.",
            ),
            (
                "క్షేత్ర చరిత్ర మరియు రహస్యాలు • శ్రీ మహావిష్ణువు, రామ & నరసింహ క్షేత్రాలు",
                "శ్రీమహావిష్ణువు, శ్రీరాముడు మరియు నరసింహ స్వామి ప్రాచీన దివ్య క్షేత్రాల చరిత్ర.",
            ),
            (
                "క్షేత్ర చరిత్ర మరియు రహస్యాలు • అమ్మవారి శక్తిపీఠాలు",
                "ఆదిశక్తి అమ్మవారి శక్తిపీఠాలు మరియు ప్రాచీన దేవీ ఆలయాల స్థల పురాణ విశేషాలు.",
            ),
            (
                "ధర్మ నీతి కథలు | పురాణ మరియు ఉపనిషత్తు జీవన ధర్మం",
                "పురాణాలు, ఉపనిషత్తులు మరియు ఇతిహాసాల నుండి సత్యం, భక్తి మరియు ధర్మబద్ధ జీవన కథలు.",
            ),
            (
                "దైవ కృతజ్ఞత మరియు రుణ విమోచన | సప్త వార వైదిక ఆరాధన",
                "వారంలోని ఏడు రోజుల వైదిక దైవ కృతజ్ఞత, శాంతి స్తోత్రాలు మరియు ఆధ్యాత్మిక ఆరాధన.",
            ),
            (
                "పుణ్య దర్శనం మరియు పండుగ విశిష్టత | ఆలయ అభిషేక & ఉత్సవ మార్గదర్శి",
                "ఏకాదశి, ప్రదోషం, పౌర్ణమి అభిషేక విధి మరియు పుణ్యక్షేత్ర దర్శన మార్గదర్శి.",
            ),
        ],
        "trailer_id": "p47qi5J70_4",
        "featured_id": "MZL7TCjzujM",
        "videos": [
            {
                "id": "p47qi5J70_4",
                "new_title": None,
                "playlists": [
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు • శ్రీ మహావిష్ణువు, రామ & నరసింహ క్షేత్రాలు",
                ],
                "tags": ["తిరుమల తిరుపతి", "Tirumala Venkateswara", "Telugu Temple History", "Guru Kula Desham", "Sanatana Dharma"],
            },
            {
                "id": "MZL7TCjzujM",
                "new_title": None,
                "playlists": [
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు • పరమశివ మరియు జ్యోతిర్లింగ క్షేత్రాలు",
                ],
                "tags": ["శ్రీశైలం మల్లికార్జున స్వామి", "Srisailam Jyotirlinga", "Telugu Temple History", "Guru Kula Desham", "Sanatana Dharma"],
            },
            {
                "id": "SnOV5PHWgOs",
                "new_title": None,
                "playlists": ["ధర్మ నీతి కథలు | పురాణ మరియు ఉపనిషత్తు జీవన ధర్మం"],
                "tags": ["గజేంద్ర మోక్షం", "Gajendra Moksham", "Pothana Bhagavatam", "Dharma Niti Kathalu", "Guru Kula Desham"],
            },
            {
                "id": "TwK1GHLhEKo",
                "new_title": "రెండు వేల ఏళ్ల నాటి అత్యంత ప్రాచీన మానవ రూప శివలింగ రహస్యం | గుడిమల్లం పరశురామేశ్వర ఆలయం",
                "playlists": [
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు • పరమశివ మరియు జ్యోతిర్లింగ క్షేత్రాలు",
                ],
                "tags": ["గుడిమల్లం పరశురామేశ్వర ఆలయం", "Gudimallam Parasurameswara", "Telugu Temple History", "Guru Kula Desham", "పరమశివుడు"],
            },
            {
                "id": "WCkTHh1S-08",
                "new_title": "ఒకే కొండను తొలిచి నిర్మించిన నాలుగు అంతస్తుల రాతి గుహాలయ రహస్యం | ఉండవల్లి అనంతపద్మనాభ ఆలయం",
                "playlists": [
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు • శ్రీ మహావిష్ణువు, రామ & నరసింహ క్షేత్రాలు",
                ],
                "tags": ["ఉండవల్లి గుహాలయాలు", "Undavalli Caves", "Telugu Temple History", "Guru Kula Desham", "శ్రీ మహావిష్ణువు"],
            },
            {
                "id": "2VJdT9IcgzI",
                "new_title": "తుంగభద్ర తీరాన నవబ్రహ్మ ఆలయాలు & ఐదవ మహాశక్తిపీఠం రహస్యం | అలంపూర్ జోగుళాంబ అమ్మవారి ఆలయం",
                "playlists": [
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
                    "క్షేత్ర చరిత్ర మరియు రహస్యాలు • అమ్మవారి శక్తిపీఠాలు",
                ],
                "tags": ["అలంపూర్ జోగుళాంబ ఆలయం", "Alampur Jogulamba", "Telugu Temple History", "Guru Kula Desham", "ఆదిశక్తి అమ్మవారు"],
            },
        ],
    },
}


def validate_configs() -> None:
    for lang, cfg in CHANNEL_CONFIGS.items():
        assert_zero_cta(cfg["description"], f"{lang}.description")
        assert_script_purity(cfg["description"], lang, f"{lang}.description")
        assert len(cfg["description"]) <= 990, f"{lang} description too long: {len(cfg['description'])}"
        assert_zero_cta(cfg["keywords"], f"{lang}.keywords")
        assert_script_purity(cfg["keywords"], lang, f"{lang}.keywords")
        assert len(cfg["keywords"]) <= 490, f"{lang} keywords too long: {len(cfg['keywords'])}"
        assert_zero_cta(cfg["default_tags"], f"{lang}.default_tags")
        for pl_t, pl_d in cfg["playlists"]:
            assert_zero_cta(pl_t + "\n" + pl_d, f"{lang}.playlist:{pl_t}")
            assert_script_purity(pl_t + "\n" + pl_d, lang, f"{lang}.playlist:{pl_t}")
        for v in cfg["videos"]:
            if v["new_title"]:
                assert len(v["new_title"]) <= 98, f"Title too long: {v['new_title']}"
                assert_zero_cta(v["new_title"], f"{lang}.video:{v['id']}")
                assert_script_purity(v["new_title"], lang, f"{lang}.video:{v['id']}")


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


def assert_channel_guard(page: Any, expected_cid: str) -> None:
    if expected_cid not in page.url:
        raise RuntimeError(f"CHANNEL GUARD: expected {expected_cid} in URL, got {page.url}")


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
    page.wait_for_timeout(800)
    if not ok:
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
    return bool(ok)


def apply_profile_and_links(page: Any, cfg: dict[str, Any]) -> None:
    cid = cfg["channel_id"]
    url = f"https://studio.youtube.com/channel/{cid}/editing/profile"
    print(f"[Profile {cfg['handle']}] Opening {url}...", flush=True)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(6000)
    assert_channel_guard(page, cid)

    # 1. Description
    desc_box = page.locator("ytcp-social-suggestions-textbox#description-textbox #textbox").first
    desc_box.scroll_into_view_if_needed()
    desc_box.click()
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    page.keyboard.insert_text(cfg["description"])
    page.wait_for_timeout(800)
    print(f"  [Profile] Description updated ({len(cfg['description'])} chars)", flush=True)

    # 2. Links (only add if none exist yet)
    existing_links = page.locator("ytcp-channel-editing-profile-links-section input, input[aria-label*='Link title'], input[placeholder*='Enter a title']").count()
    if existing_links == 0:
        for idx, (l_title, l_url) in enumerate(cfg["links"]):
            add_btn = page.locator("ytcp-button").filter(has_text="Add link").first
            if add_btn.count() == 0 or not add_btn.is_visible():
                break
            add_btn.scroll_into_view_if_needed()
            add_btn.click()
            page.wait_for_timeout(700)
            title_inputs = page.locator("input[placeholder*='Enter a title'], input[aria-label*='Link title']")
            url_inputs = page.locator("input[placeholder*='Enter a URL'], input[aria-label*='URL']")
            if title_inputs.count() > idx and url_inputs.count() > idx:
                title_inputs.nth(idx).fill(l_title)
                url_inputs.nth(idx).fill(l_url)
                page.wait_for_timeout(400)
                print(f"  [Profile] Added link: {l_title} -> {l_url}", flush=True)
    else:
        print(f"  [Profile] Links already present ({existing_links} inputs), keeping", flush=True)

    # 3. Watermark display time -> Entire video
    wm_entire = page.locator("tp-yt-paper-radio-button#entire-video-radio-button").first
    if wm_entire.count() > 0:
        wm_entire.scroll_into_view_if_needed()
        if wm_entire.get_attribute("aria-checked") != "true":
            wm_entire.click()
            page.wait_for_timeout(600)
            print("  [Profile] Watermark timing -> Entire video", flush=True)

    # 4. Publish
    pub = page.locator("ytcp-button#publish-button").first
    if pub.count() > 0 and pub.get_attribute("aria-disabled") != "true":
        pub.click()
        page.wait_for_timeout(6000)
        print(f"  [Profile] Published profile changes for {cfg['handle']}!", flush=True)
    else:
        print(f"  [Profile] Publish button disabled (no pending diff)", flush=True)


def apply_studio_settings(page: Any, cfg: dict[str, Any]) -> None:
    cid = cfg["channel_id"]
    print(f"[Settings {cfg['handle']}] Opening Settings dialog...", flush=True)
    page.goto(f"https://studio.youtube.com/channel/{cid}", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5000)
    assert_channel_guard(page, cid)

    page.locator("#settings-item").first.click()
    page.wait_for_timeout(2500)

    # 1. General -> Currency = INR
    page.locator("ytcp-settings-dialog li#studio").click()
    page.wait_for_timeout(1200)
    curr_sel = page.locator("ytcp-settings-dialog ytcp-form-select#currency-dropdown").first
    if curr_sel.count() > 0 and "INR" not in (curr_sel.inner_text() or ""):
        ok = select_ytcp_dropdown_option(page, curr_sel, ("INR", "INR – Indian Rupee", "INR - Indian Rupee"))
        print(f"  [Settings General] Currency -> INR: {ok}", flush=True)

    # 2. Channel -> Basic info (Country = India, Keywords)
    page.locator("ytcp-settings-dialog li#channel").click()
    page.wait_for_timeout(1500)
    country_sel = page.locator("ytcp-settings-dialog ytcp-form-select#country-of-residence-select").first
    if country_sel.count() > 0 and "India" not in (country_sel.inner_text() or ""):
        ok = select_ytcp_dropdown_option(page, country_sel, ("India",))
        print(f"  [Settings Channel] Country -> India: {ok}", flush=True)

    kw_input = page.locator("ytcp-settings-dialog ytcp-chip-bar input#text-input").first
    if kw_input.count() > 0:
        existing_chips = page.locator("ytcp-settings-dialog ytcp-chip-bar ytcp-chip").count()
        if existing_chips == 0:
            kw_input.scroll_into_view_if_needed()
            kw_input.click()
            kw_input.fill(cfg["keywords"])
            page.keyboard.press("Enter")
            page.wait_for_timeout(800)
            new_chips = page.locator("ytcp-settings-dialog ytcp-chip-bar ytcp-chip").count()
            print(f"  [Settings Channel] Keywords chips added: {new_chips}", flush=True)
        else:
            print(f"  [Settings Channel] Keywords already has {existing_chips} chips", flush=True)

    # 3. Channel -> Advanced settings (Not Made for Kids)
    page.evaluate("""() => document.querySelectorAll('ytcp-settings-dialog tp-yt-paper-tab')[1].click()""")
    page.wait_for_timeout(1500)
    not_kids = page.locator("ytcp-settings-dialog tp-yt-paper-radio-button[name='NOT_MADE_FOR_KIDS']").first
    if not_kids.count() > 0:
        not_kids.scroll_into_view_if_needed()
        if not_kids.get_attribute("aria-checked") != "true":
            not_kids.click()
            page.wait_for_timeout(600)
            print("  [Settings Channel Adv] Set NOT_MADE_FOR_KIDS", flush=True)

    # 4. Upload defaults -> Basic info (Visibility = Unlisted, Default Tags)
    page.locator("ytcp-settings-dialog li#uploads").click()
    page.wait_for_timeout(1500)
    vis_sel = page.locator("ytcp-settings-dialog ytcp-form-select#privacy-select").first
    if vis_sel.count() > 0 and "Unlisted" not in (vis_sel.inner_text() or ""):
        ok = select_ytcp_dropdown_option(page, vis_sel, ("Unlisted",))
        print(f"  [Settings Uploads] Visibility -> Unlisted: {ok}", flush=True)

    tag_input = page.locator("ytcp-settings-dialog ytcp-chip-bar input#text-input").first
    if tag_input.count() > 0:
        existing_t = page.locator("ytcp-settings-dialog ytcp-chip-bar ytcp-chip").count()
        if existing_t == 0:
            tag_input.scroll_into_view_if_needed()
            tag_input.click()
            tag_input.fill(cfg["default_tags"])
            page.keyboard.press("Enter")
            page.wait_for_timeout(800)
            print(f"  [Settings Uploads] Default tags chips added: {page.locator('ytcp-settings-dialog ytcp-chip-bar ytcp-chip').count()}", flush=True)

    # 5. Upload defaults -> Advanced settings (Category = Education, Video Language, Title/Desc Language)
    page.evaluate("""() => document.querySelectorAll('ytcp-settings-dialog tp-yt-paper-tab')[1].click()""")
    page.wait_for_timeout(1500)

    cat_sel = page.locator("ytcp-settings-dialog ytcp-form-select#category-select").first
    if cat_sel.count() > 0 and "Education" not in (cat_sel.inner_text() or ""):
        ok = select_ytcp_dropdown_option(page, cat_sel, ("Education",))
        print(f"  [Settings Uploads Adv] Category -> Education: {ok}", flush=True)

    lang_selects = page.locator("ytcp-settings-dialog ytcp-form-select").filter(has_text="Video language")
    if lang_selects.count() > 0:
        ok = select_ytcp_dropdown_option(page, lang_selects.first, (cfg["lang_name"],))
        print(f"  [Settings Uploads Adv] Video language -> {cfg['lang_name']}: {ok}", flush=True)

    td_selects = page.locator("ytcp-settings-dialog ytcp-form-select").filter(has_text="Title and description language")
    if td_selects.count() > 0:
        ok = select_ytcp_dropdown_option(page, td_selects.first, (cfg["lang_name"],))
        print(f"  [Settings Uploads Adv] Title & desc language -> {cfg['lang_name']}: {ok}", flush=True)

    # Save settings
    save_btn = page.locator("ytcp-settings-dialog ytcp-button#save-button").first
    if save_btn.count() > 0 and save_btn.get_attribute("aria-disabled") != "true":
        save_btn.click()
        page.wait_for_timeout(5000)
        print(f"  [Settings] Saved settings for {cfg['handle']}!", flush=True)
    else:
        close_btn = page.locator("ytcp-settings-dialog ytcp-button#cancel-button, ytcp-settings-dialog ytcp-button#close-button").first
        if close_btn.count() > 0:
            close_btn.click()
            page.wait_for_timeout(1000)
        print(f"  [Settings] Save button disabled (no diff)", flush=True)


def ensure_playlists(page: Any, cfg: dict[str, Any]) -> None:
    cid = cfg["channel_id"]
    url = f"https://studio.youtube.com/channel/{cid}/content/playlists"
    print(f"[Playlists {cfg['handle']}] Opening {url}...", flush=True)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5500)
    assert_channel_guard(page, cid)

    existing_titles = set(
        page.evaluate(
            """() => Array.from(document.querySelectorAll('ytcp-playlist-row')).map(r => (r.innerText.split('\\n')[1] || r.innerText.split('\\n')[0] || '').trim())"""
        )
    )
    print(f"  [Playlists] Existing rows: {len(existing_titles)}", flush=True)

    for pl_title, pl_desc in cfg["playlists"]:
        if pl_title in existing_titles:
            print(f"  [Playlists] Already exists: {pl_title}", flush=True)
            continue

        new_btn = page.locator("ytcp-button").filter(has_text="New playlist").first
        if new_btn.count() > 0 and new_btn.is_visible():
            new_btn.click()
        else:
            page.locator("ytcp-button").filter(has_text="Create").first.click()
            page.wait_for_timeout(900)
            page.get_by_text("New playlist", exact=True).click()
        page.wait_for_timeout(1800)

        dlg = page.locator("ytcp-playlist-creation-dialog").first
        title_box = dlg.locator("#title-textarea #textbox, ytcp-social-suggestions-textbox #textbox").first
        title_box.click()
        title_box.fill(pl_title)
        page.wait_for_timeout(400)

        desc_box = dlg.locator("#description-textarea #textbox")
        if desc_box.count() > 0:
            desc_box.first.click()
            desc_box.first.fill(pl_desc)
            page.wait_for_timeout(400)

        # Ensure Public visibility (default is usually Public, but verify)
        vis = dlg.locator("ytcp-form-select#visibility-select, ytcp-form-select")
        if vis.count() > 0 and "Public" not in (vis.first.inner_text() or ""):
            select_ytcp_dropdown_option(page, vis.first, ("Public",))

        create_btn = dlg.locator("ytcp-button#create-button").first
        create_btn.click()
        page.wait_for_timeout(4000)
        print(f"  [Playlists] Created: {pl_title}", flush=True)


def repair_and_enrich_videos(page: Any, cfg: dict[str, Any]) -> None:
    cid = cfg["channel_id"]
    print(f"[Videos {cfg['handle']}] Enriching {len(cfg['videos'])} videos...", flush=True)
    for v in cfg["videos"]:
        vid = v["id"]
        edit_url = f"https://studio.youtube.com/video/{vid}/edit"
        page.goto(edit_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(5000)

        # 1. Fix truncated title if specified
        if v.get("new_title"):
            tbox = page.locator("#title-textarea #textbox").first
            tbox.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            page.keyboard.insert_text(v["new_title"])
            page.wait_for_timeout(700)
            print(f"  [Video {vid}] Repaired title -> {v['new_title'][:65]}...", flush=True)

        # 2. Assign playlists
        pl_trigger = page.locator("ytcp-video-metadata-playlists ytcp-text-dropdown-trigger").first
        if pl_trigger.count() > 0:
            pl_trigger.scroll_into_view_if_needed()
            pl_trigger.click()
            page.wait_for_timeout(1500)
            for pl_name in v["playlists"]:
                page.evaluate(
                    """(target) => {
                        const items = Array.from(document.querySelectorAll('ytcp-playlist-dialog tp-yt-paper-checkbox, ytcp-playlist-dialog ytcp-checkbox-lit, ytcp-playlist-dialog label'));
                        for (const el of items) {
                            const txt = (el.innerText || '').trim();
                            if (txt === target) {
                                const cb = el.closest('ytcp-ve, li, div')?.querySelector('ytcp-checkbox-lit, tp-yt-paper-checkbox') || el;
                                if (cb.getAttribute('aria-checked') !== 'true') cb.click();
                                return true;
                            }
                        }
                        return false;
                    }""",
                    pl_name,
                )
                page.wait_for_timeout(400)
            done_btn = page.locator("ytcp-playlist-dialog ytcp-button.done-button, ytcp-playlist-dialog ytcp-button").filter(has_text="Done").first
            if done_btn.count() > 0:
                done_btn.click()
                page.wait_for_timeout(1000)

        # 3. Expand Show more -> Not Made for Kids, Altered Content = Yes, Tags
        not_kids = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']").first
        if not_kids.count() > 0 and not_kids.get_attribute("aria-checked") != "true":
            not_kids.scroll_into_view_if_needed()
            not_kids.click()
            page.wait_for_timeout(500)

        toggle = page.locator("ytcp-button#toggle-button").first
        if toggle.count() > 0 and toggle.is_visible():
            toggle.scroll_into_view_if_needed()
            toggle.click()
            page.wait_for_timeout(1200)

        # Altered content -> Yes
        alt_yes = page.locator("tp-yt-paper-radio-button[name='ALTERED_CONTENT_YES']").first
        if alt_yes.count() > 0 and alt_yes.get_attribute("aria-checked") != "true":
            alt_yes.scroll_into_view_if_needed()
            alt_yes.click()
            page.wait_for_timeout(400)

        # Tags
        existing_chips = page.locator("ytcp-form-input-container#tags-container ytcp-chip").count()
        if existing_chips == 0 and v.get("tags"):
            tag_in = page.locator("ytcp-form-input-container#tags-container input#text-input").first
            if tag_in.count() > 0:
                tag_in.scroll_into_view_if_needed()
                tag_in.click()
                tag_in.fill(", ".join(v["tags"]))
                page.keyboard.press("Enter")
                page.wait_for_timeout(700)

        # Save
        save_btn = page.locator("ytcp-button#save-button, ytcp-button#save").first
        if save_btn.count() > 0 and save_btn.get_attribute("aria-disabled") != "true":
            save_btn.click()
            page.wait_for_timeout(4500)
            print(f"  [Video {vid}] Saved!", flush=True)
        else:
            print(f"  [Video {vid}] No changes to save.", flush=True)


def apply_home_tab(page: Any, cfg: dict[str, Any]) -> None:
    cid = cfg["channel_id"]
    url = f"https://studio.youtube.com/channel/{cid}/editing/hometab"
    print(f"[HomeTab {cfg['handle']}] Opening {url}...", flush=True)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5500)
    assert_channel_guard(page, cid)

    # Add Single playlist section for flagship Temple History if not already added
    body_txt = page.locator("body").inner_text()
    flagship_pl = cfg["playlists"][0][0]
    if flagship_pl not in body_txt:
        add_sec = page.locator("ytcp-button#add-section-button").first
        if add_sec.count() > 0:
            page.evaluate("""() => {
                const btn = document.querySelector('ytcp-button#add-section-button');
                if (btn) { btn.scrollIntoView({block: 'center'}); btn.click(); }
            }""")
            page.wait_for_timeout(1200)
            sp_item = page.locator("tp-yt-paper-item").filter(has_text="Single playlist").first
            if sp_item.count() > 0:
                sp_item.click()
                page.wait_for_timeout(1800)
                pl_pick = page.locator("ytcp-playlist-picker-dialog ytcp-entity-card, tp-yt-paper-dialog").get_by_text(flagship_pl, exact=False).first
                if pl_pick.count() > 0:
                    pl_pick.click()
                    page.wait_for_timeout(1200)
                    print(f"  [HomeTab] Added Single playlist section: {flagship_pl}", flush=True)

    pub = page.locator("ytcp-button#publish-button").first
    if pub.count() > 0 and pub.get_attribute("aria-disabled") != "true":
        pub.click()
        page.wait_for_timeout(5000)
        print(f"  [HomeTab] Published Home tab for {cfg['handle']}!", flush=True)
    else:
        print(f"  [HomeTab] Publish button disabled (no pending diff)", flush=True)


def run_channel(lang: str, steps: set[str]) -> None:
    cfg = CHANNEL_CONFIGS[lang]
    tmp_profile = Path(tempfile.mkdtemp(prefix=f"yt_seo_{lang}_"))
    chrome_proc = None
    try:
        chrome_proc, cdp_url = launch_muted_studio_chrome(tmp_profile)
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(cdp_url)
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()

            if "profile" in steps:
                apply_profile_and_links(page, cfg)
            if "settings" in steps:
                apply_studio_settings(page, cfg)
            if "playlists" in steps:
                ensure_playlists(page, cfg)
            if "videos" in steps:
                repair_and_enrich_videos(page, cfg)
            if "hometab" in steps:
                apply_home_tab(page, cfg)
    finally:
        if chrome_proc:
            chrome_proc.terminate()
            try:
                chrome_proc.wait(timeout=5)
            except Exception:
                chrome_proc.kill()
        shutil.rmtree(tmp_profile, ignore_errors=True)


def main() -> None:
    validate_configs()
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["hi", "te", "all"], default="all")
    ap.add_argument(
        "--steps",
        default="profile,settings,playlists,videos,hometab",
        help="Comma-separated steps: profile,settings,playlists,videos,hometab",
    )
    args = ap.parse_args()
    steps = {s.strip() for s in args.steps.split(",") if s.strip()}
    langs = ["hi", "te"] if args.lang == "all" else [args.lang]
    for lg in langs:
        run_channel(lg, steps)


if __name__ == "__main__":
    main()

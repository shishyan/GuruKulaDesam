#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Multi-Series Localized Episode Catalog & Manifest Generator (`regional_channels_catalog.py`)
============================================================================================
Replicates `@guru-kula-desam`'s complete 4-series spoken podcast & storytelling ecosystem
for both new regional localized channels (`@gurukuladesh` Hindi & `@gurukuladesham` Telugu):

1. Series A — Temple History & Mysteries (`temple_history`, `<= 2/day` @ `07:00` & `19:30 IST`):
   - Hindi  (`@gurukuladesh`):   **मंदिर इतिहास और रहस्य** — 12 Jyotirlingas + Char Dham + Historic North/Central/West Indian Temples (Ep 01 Kashi Vishwanath, Ep 02 Somnath, Ep 03 Kedarnath, Ep 04 Mahakaleshwar Ujjain, Ep 05 Ayodhya Ram Mandir, Ep 06 Jagannath Puri, Ep 07 Dwarkadhish, Ep 08 Vaishno Devi, Ep 09 Badrinath, Ep 10 Omkareshwar, Ep 11 Trimbakeshwar, Ep 12 Baidyanath Dham, Ep 13 Kamakhya Devi, Ep 14 Konark Surya Mandir, Ep 15 Grishneshwar & Nageshwar).
   - Telugu (`@gurukuladesham`): **క్షేత్ర చరిత్ర మరియు రహస్యాలు** — Iconic Telugu Heartland (Andhra Pradesh & Telangana) Kshetras (Ep 01 Tirumala Tirupati, Ep 02 Srisailam Mallikarjuna, Ep 03 Simhachalam Narasimha, Ep 04 Vijayawada Kanaka Durga, Ep 05 Yadagirigutta Lakshmi Narasimha, Ep 06 Bhadrachalam Sita Ramachandra, Ep 07 Srikalahasti Rahu-Ketu Vayu Lingam, Ep 08 Lepakshi Hanging Pillar Veerabhadra, Ep 09 Annavaram Satyanarayana, Ep 10 Basara Gnana Saraswati, Ep 11Thousand Pillar & Ramappa Kakatiya Temples, Ep 12 Ahobilam Nava Narasimha, Ep 13 Mahanandi, Ep 14 Kanipakam Varasiddhi Vinayaka, Ep 15 Amaravati & Pancharama Kshetras).

2. Series B — Daily Purana Dharma & Moral Stories (`dharma_katha`, replicating `அறிவோம், அறநெறி!` @ `05:45 IST`):
   - Hindi  (`@gurukuladesh`):   **धर्म और नीति कथा** — Timeless Puranic & Upanishadic life-dharma stories (Harishchandra Satya, Nachiketa & Yama, Prahlada Bhakti, Savitri Satyavan, Dadhichi Tyaga, Vidura Niti, Dhruva Tapasya, Ekalavya, Shabari Bhakti, King Shibi Daya).
   - Telugu (`@gurukuladesham`): **ధర్మ నీతి కథలు** — Timeless Puranic & Telugu Niti stories (Satya Harishchandra, Bhakta Prahlada, Gajendra Moksham, Rantideva Daya, Bhakta Kannappa, Vemana & Sumati Dharma Niti, Savitri Charitra, Nachiketa Upanishad Katha, Shibi Chakravarthi, Kuchela Bhakti).

3. Series C — Daily Deity Gratitude & Stotra Vidhi (`deva_kritajnata`, replicating `நன்றி மறவோம்!` @ `06:15 IST`):
   - Hindi  (`@gurukuladesh`):   **देव कृतज्ञता और ऋण मुक्ति** — 7-Weekday Sacred Deity Gratitude, Pitru/Rishi/Deva Rina pacification & Vedic peace mantras (Surya Narayan, Someshwar Mahadev, Sankatmochan Hanuman & Mangal, Lord Ganesha & Budha, Dakshinamurthy Brihaspati, Mahalakshmi Annapurna, Shani Dev & Venkateshwara).
   - Telugu (`@gurukuladesham`): **దైవ కృతజ్ఞత మరియు రుణ విమోచన** — 7-Weekday Sacred Deity Gratitude & Vedic peace worship (Surya Bhagavan, Chandramouleshwara, Subrahmanya & Anjaneya, Vigneshwara & Maha Vishnu, Guru Dakshinamurthy, Varalakshmi Ammavaru, Venkateswara & Shani Bhagavan).

4. Series D — Sacred Festival & Abhishekam Darshan Guide (`punya_darshan`, replicating `இந்நாள், நன்னாள்!` @ `08:30 IST`):
   - Hindi  (`@gurukuladesh`):   **पावन दर्शन और पर्व महिमा** — Sacred Tithis, Ekadashi, Pradosh, Purnima, Ganga Snan & Aarti Darshan Vidhi across Bharat's holy tirthas.
   - Telugu (`@gurukuladesham`): **పుణ్య దర్శనం మరియు పండుగ విశిష్టత** — Ekadashi, Masa Shivaratri, Pournami Giri Pradakshina, Abhishekam & Temple Seva Darshan Guides across Telugu Kshetras.

All generated 20-beat episode manifests + YouTube SEO metadata JSONs strictly enforce:
  - Localized `GuruKulaDesam` circular watermark (`GurukulaDesh_Hindi.png` / `GurukulaDesham_Telugu.png`)
  - Localized `3.0s` muted animated logo intro directory (`Logo Videos/Hindi` / `Logo Videos/Telugu`)
  - Localized Suno `108.4s` 9-segment closing song (`Outro_Kadavulai_Hindi.wav` / `Outro_Kadavulai_Telugu.wav`, with `Outro_Kadavulai_Instrumentation.wav` fallback)
  - Strict ElevenLabs `GuruKulaDesam` (`Mu63hpI1uigjGMdYVTDr`, `eleven_v4`, `0.94x`) + 4-stem studio score
  - Strict Zero-CTA (`assert_zero_cta`) & zero spoken symbols/digits.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
CATALOG_OUT_DIR = REPO_ROOT / "data" / "regional_channels"

HINDI_OUTRO_SEGMENTS = [
    {"beat_id": "OUTRO_01", "frames": 396, "camera_motion": "push_in_soft", "callout": "गुरुकुल देश • सनातन धर्म एवं मंदिर गौरव", "clauses": [["प्रभु के पावन चरणों में कोटि कोटि प्रणाम • हर हर महादेव!", 0.0, 13.2]]},
    {"beat_id": "OUTRO_02", "frames": 396, "camera_motion": "pull_back", "callout": "गुरुकुल देश • दिव्य भक्ति स्तुति", "clauses": [["नीलकंठ महादेव की अमर भक्ति स्तुति • ॐ नमः शिवाय!", 0.0, 13.2]]},
    {"beat_id": "OUTRO_03", "frames": 333, "camera_motion": "push_in_soft", "callout": "सागर मंथन का विष पीने वाले नीलकंठ", "clauses": [["सागर से उठे विष को कंठ में धारण करने वाले प्रभु", 0.0, 5.8], ["धर्म के पावन धाम में ज्योति स्वरूप विराजित महादेव", 5.8, 11.1]]},
    {"beat_id": "OUTRO_04", "frames": 300, "camera_motion": "pan_right", "callout": "विश्वेश्वर महादेव की जय", "clauses": [["समस्त सृष्टि के रक्षक परमपिता परमेश्वर को नमन", 0.0, 10.0]]},
    {"beat_id": "OUTRO_05", "frames": 390, "camera_motion": "push_in_soft", "callout": "अद्वितीय सामर्थ्य के स्वामी महादेव", "clauses": [["जिनके समान तीनों लोकों में कोई दूसरा नहीं", 0.0, 6.5], ["वे परम पराक्रमी शिव हमारे हृदय में बसते हैं", 6.5, 13.0]]},
    {"beat_id": "OUTRO_06", "frames": 510, "camera_motion": "pan_left", "callout": "अमृत से भी मधुर प्रभु भक्ति", "clauses": [["ईख के रस और मिश्री से भी अधिक मधुर करुणा वाले", 0.0, 8.5], ["देवताओं के लिए भी अगम्य ज्योतिर्मय भगवान शिव", 8.5, 17.0]]},
    {"beat_id": "OUTRO_07", "frames": 330, "camera_motion": "tilt_up", "callout": "धर्म और मोक्ष के दाता", "clauses": [["धर्म पथ पर चलने वालों के परम आश्रय महादेव", 0.0, 11.0]]},
    {"beat_id": "OUTRO_08", "frames": 225, "camera_motion": "pan_right", "callout": "गुरुकुल देश • सनातन गौरव", "clauses": [["ईश्वर की असीम कृपा आप सभी के परिवार पर बनी रहे", 0.0, 7.5]]},
    {"beat_id": "OUTRO_09", "frames": 372, "camera_motion": "pull_back", "callout": "हर हर महादेव • ॐ नमः शिवाय!", "clauses": [["आइए हम सब मिलकर उन परम शिव की आराधना करें • हर हर महादेव!", 0.0, 12.4]]},
]

TELUGU_OUTRO_SEGMENTS = [
    {"beat_id": "OUTRO_01", "frames": 396, "camera_motion": "push_in_soft", "callout": "గురుకుల దేశం • సనాతన క్షేత్ర వైభవం", "clauses": [["స్వామివారి శ్రీపాదాలకు కోటి ప్రణామాలు • ఓం నమో నారాయణాయ!", 0.0, 13.2]]},
    {"beat_id": "OUTRO_02", "frames": 396, "camera_motion": "pull_back", "callout": "గురుకుల దేశం • సనాతన దివ్య భక్తి కీర్తన", "clauses": [["గురుకుల దేశం • భక్తి సంగీత సమర్పణ • ఓం నమః శివాయ!", 0.0, 13.2]]},
    {"beat_id": "OUTRO_03", "frames": 333, "camera_motion": "push_in_soft", "callout": "లోకాలను రక్షించే పరమాత్మ స్వరూపం", "clauses": [["సకల లోకాలను కరుణతో కాపాడే దివ్య జ్యోతి స్వరూపుడు", 0.0, 5.8], ["ధర్మ మార్గంలో వెలిగే శాశ్వత పరమాత్మునికి వందనం", 5.8, 11.1]]},
    {"beat_id": "OUTRO_04", "frames": 300, "camera_motion": "pan_right", "callout": "భక్తుల హృదయ నివాసి", "clauses": [["భక్తుల హృదయాలలో కొలువైన భగవంతునికి నిత్య నీరాజనం", 0.0, 10.0]]},
    {"beat_id": "OUTRO_05", "frames": 390, "camera_motion": "push_in_soft", "callout": "సాటిలేని కరుణామయుని దివ్య మహిమ", "clauses": [["ముల్లోకాలలో సాటిలేని అపార కరుణా సముద్రుడు", 0.0, 6.5], ["ఆ దివ్య మంగళ స్వరూపాన్ని మనసారా ధ్యానిద్దాం", 6.5, 13.0]]},
    {"beat_id": "OUTRO_06", "frames": 510, "camera_motion": "pan_left", "callout": "అమృతం కన్నా మధురమైన భగవన్నామం", "clauses": [["చెరకు రసం కన్నా, బెల్లం కన్నా ఎంతో మధురమైన స్వామి నామం", 0.0, 8.5], ["దేవతలకు సైతం అంతుచిక్కని అనంత జ్యోతి స్వరూపం", 8.5, 17.0]]},
    {"beat_id": "OUTRO_07", "frames": 330, "camera_motion": "tilt_up", "callout": "ధర్మ పీఠంపై వెలిగే దివ్య తేజస్సు", "clauses": [["ధర్మమే ఊపిరిగా భక్తులను ఆదుకునే కరుణామూర్తి", 0.0, 11.0]]},
    {"beat_id": "OUTRO_08", "frames": 225, "camera_motion": "pan_right", "callout": "గురుకుల దేశం • సనాతన ధర్మ వైభవం", "clauses": [["ఆ స్వామి దివ్య ఆశీస్సులు సర్వదా మనపై ఉండుగాక", 0.0, 7.5]]},
    {"beat_id": "OUTRO_09", "frames": 372, "camera_motion": "pull_back", "callout": "ఓం నమః శివాయ • ఓం నమో వేంకటేశాయ!", "clauses": [["ఆ పరమాత్ముని శ్రీపాదాలను భక్తితో సేవిద్దాం • ఓం నమః శివాయ!", 0.0, 12.4]]},
]


# Complete 4-Series Roadmap Blueprint across @gurukuladesh (Hindi) & @gurukuladesham (Telugu)
REGIONAL_SERIES_ROADMAP: dict[str, Any] = {
    "@gurukuladesh": {
        "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
        "language_code": "hi",
        "brand_name_local": "गुरुकुल देश",
        "logo_png": "data/brand/regional_logos/GurukulaDesh_Hindi.png",
        "logo_videos_remote": "gdrive:Logo Videos/Hindi",
        "outro_wav_remote": "gdrive:GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Hindi.wav",
        "series": {
            "temple_history": {
                "series_title_local": "मंदिर इतिहास और रहस्य",
                "playlist_title": "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
                "slot_ist": ["07:00", "19:30"],
                "episodes": [
                    {"ep": 1, "slug": "ep01_kashi_vishwanath", "place": "काशी विश्वनाथ", "state": "वाराणसी, उत्तर प्रदेश", "en": "Kashi Vishwanath Jyotirlinga, Varanasi", "wiki": "Kashi Vishwanath Temple", "hook": "शिव के त्रिशूल पर बसी काशी, ज्ञानवापी कूप और स्वर्ण शिखर का रहस्य!"},
                    {"ep": 2, "slug": "ep02_somnath_jyotirlinga", "place": "सोमनाथ ज्योतिर्लिंग", "state": "प्रभास पाटन, गुजरात", "en": "Somnath Jyotirlinga Temple, Gujarat", "wiki": "Somnath temple", "hook": "प्रथम ज्योतिर्लिंग सोमनाथ, बाण स्तंभ का समुद्री रहस्य और अटूट पुनर्निर्माण गाथा!"},
                    {"ep": 3, "slug": "ep03_kedarnath_dham", "place": "केदारनाथ धाम", "state": "रुद्रप्रयाग, उत्तराखंड", "en": "Kedarnath Temple, Uttarakhand", "wiki": "Kedarnath Temple", "hook": "हिमालय में पांडवों की शिव भक्ति, भीमशिला चमत्कार और कत्यूरी पाषाण वास्तुकला!"},
                    {"ep": 4, "slug": "ep04_mahakaleshwar_ujjain", "place": "महाकालेश्वर उज्जैन", "state": "उज्जैन, मध्य प्रदेश", "en": "Mahakaleshwar Jyotirlinga, Ujjain", "wiki": "Mahakaleshwar Jyotirlinga", "hook": "एकमात्र दक्षिणमुखी ज्योतिर्लिंग, काल गणना की नगरी और भस्म आरती का रहस्य!"},
                    {"ep": 5, "slug": "ep05_ayodhya_ram_mandir", "place": "अयोध्या श्री राम जन्मभूमि", "state": "अयोध्या, उत्तर प्रदेश", "en": "Ram Mandir, Ayodhya", "wiki": "Ram Mandir", "hook": "राम लला के मस्तक पर सूर्य तिलक विज्ञान, नागर वास्तुकला और सरयू तट का इतिहास!"},
                    {"ep": 6, "slug": "ep06_jagannath_puri", "place": "जगन्नाथ पुरी धाम", "state": "पुरी, ओडिशा", "en": "Jagannath Temple, Puri", "wiki": "Jagannath Temple, Puri", "hook": "हवा के विपरीत लहराता ध्वज, नीलचक्र, महाप्रसाद और अधूरे दारु विग्रह का रहस्य!"},
                    {"ep": 7, "slug": "ep07_dwarkadhish_gujarat", "place": "द्वारकाधीश मंदिर", "state": "द्वारका, गुजरात", "en": "Dwarkadhish Temple, Dwarka", "wiki": "Dwarkadhish Temple", "hook": "समुद्र में डूबी श्रीकृष्ण की स्वर्ण द्वारका और पच्चीस सौ वर्ष प्राचीन जगत मंदिर!"},
                    {"ep": 8, "slug": "ep08_badrinath_dham", "place": "बद्रीनाथ धाम", "state": "चमोली, उत्तराखंड", "en": "Badrinath Temple, Uttarakhand", "wiki": "Badrinath Temple", "hook": "नर-नारायण पर्वत, तप्त कुंड का गर्म जल और छः माह जलने वाली अखंड ज्योति!"},
                    {"ep": 9, "slug": "ep09_vaishno_devi_katra", "place": "माता वैष्णो देवी", "state": "त्रिकुटा पर्वत, जम्मू", "en": "Vaishno Devi Temple, Katra", "wiki": "Vaishno Devi", "hook": "त्रिकुटा पर्वत की पवित्र गुफा में तीन दिव्य पिंडियों और गर्भजून गुफा की कथा!"},
                    {"ep": 10, "slug": "ep10_omkareshwar_mamleshwar", "place": "ओंकारेश्वर ज्योतिर्लिंग", "state": "खंडवा, मध्य प्रदेश", "en": "Omkareshwar Temple, Madhya Pradesh", "wiki": "Omkareshwar Temple", "hook": "नर्मदा नदी में प्राकृतिक ॐ आकार का द्वीप और शिव-पार्वती के रात्रि विश्राम का रहस्य!"},
                    {"ep": 11, "slug": "ep11_trimbakeshwar_nashik", "place": "त्र्यंबकेश्वर ज्योतिर्लिंग", "state": "नाशिक, महाराष्ट्र", "en": "Trimbakeshwar Shiva Temple, Nashik", "wiki": "Trimbakeshwar Shiva Temple", "hook": "ब्रह्मा-विष्णु-महेश रूपी त्रिमुखी ज्योतिर्लिंग और गोदावरी नदी के उद्गम की कथा!"},
                    {"ep": 12, "slug": "ep12_baidyanath_deoghar", "place": "बाबा बैद्यनाथ धाम", "state": "देवघर, झारखंड", "en": "Baidyanath Temple, Deoghar", "wiki": "Baidyanath Temple", "hook": "रावण की शिव तपस्या, शक्तिपीठ हृदय स्थल और पंचशूल शिखर का अद्भुत रहस्य!"},
                ],
            },
            "dharma_katha": {
                "series_title_local": "धर्म और नीति कथा",
                "playlist_title": "धर्म और नीति कथा | पौराणिक एवं उपनिषद जीवन दर्शन",
                "slot_ist": ["05:45"],
                "episodes": [
                    {"ep": 1, "slug": "dk01_nachiketa_yama", "title": "नचिकेता और यमराज का आत्मज्ञान संवाद", "source": "कठोपनिषद", "hook": "मृत्यु के देवता यमराज से बालक नचिकेता ने कैसे जाना अमर आत्मा का रहस्य!"},
                    {"ep": 2, "slug": "dk02_satya_harishchandra", "title": "राजा हरिश्चंद्र की सत्य निष्ठा", "source": "मार्कंडेय पुराण", "hook": "सब कुछ त्यागकर भी राजा हरिश्चंद्र ने सत्य धर्म की रक्षा कैसे की!"},
                    {"ep": 3, "slug": "dk03_bhakta_prahlada", "title": "भक्त प्रह्लाद की अटूट श्रद्धा और नृसिंह अवतार", "source": "श्रीमद्भागवत महापुराण", "hook": "अहंकार के स्तंभ से भगवान नृसिंह के प्रकट होने और निर्भय भक्ति का संदेश!"},
                    {"ep": 4, "slug": "dk04_maharshi_dadhichi", "title": "महर्षि दधीचि का महात्याग और वज्र निर्माण", "source": "श्रीमद्भागवत महापुराण", "hook": "लोक कल्याण के लिए अपनी अस्थियों का दान करने वाले महर्षि दधीचि की अमर गाथा!"},
                    {"ep": 5, "slug": "dk05_vidura_niti", "title": "महात्मा विदुर के पाँच अमूल्य जीवन सूत्र", "source": "महाभारत उद्योग पर्व", "hook": "संकट काल में मन की शांति और सही निर्णय लेने की अचूक विदुर नीति!"},
                ],
            },
            "deva_kritajnata": {
                "series_title_local": "देव कृतज्ञता और ऋण मुक्ति",
                "playlist_title": "देव कृतज्ञता और ऋण मुक्ति | सप्त वार वैदिक आराधना",
                "slot_ist": ["06:15"],
                "episodes": [
                    {"ep": 1, "slug": "gr01_somvar_chandramauleshwar", "title": "सोमवार • चंद्रमौलीश्वर महादेव कृतज्ञता एवं मानसिक शांति उपासना", "deity": "भगवान शिव एवं चंद्र देव"},
                    {"ep": 2, "slug": "gr02_mangalvar_hanuman", "title": "मंगलवार • संकटमोचन हनुमान एवं ऋणमोचक मंगल कृतज्ञता आराधना", "deity": "श्री हनुमान एवं मंगल देव"},
                    {"ep": 3, "slug": "gr03_budhvar_ganesha", "title": "बुधवार • विघ्नहर्ता श्री गणेश एवं बुद्धि प्रदाता बुध कृतज्ञता स्तुति", "deity": "श्री गणेश एवं भगवान विष्णु"},
                    {"ep": 4, "slug": "gr04_guruvar_dakshinamurthy", "title": "गुरुवार • श्री दक्षिणामूर्ति एवं बृहस्पति गुरु कृतज्ञता वंदना", "deity": "श्री दक्षिणामूर्ति एवं देवगुरु बृहस्पति"},
                    {"ep": 5, "slug": "gr05_shukravar_mahalakshmi", "title": "शुक्रवार • माँ महालक्ष्मी एवं अन्नपूर्णा कृतज्ञता और ऐश्वर्य साधना", "deity": "माँ महालक्ष्मी एवं माँ अन्नपूर्णा"},
                ],
            },
            "punya_darshan": {
                "series_title_local": "पावन दर्शन और पर्व महिमा",
                "playlist_title": "पावन दर्शन और पर्व महिमा | तीर्थ अभिषेक एवं उत्सव मार्गदर्शिका",
                "slot_ist": ["08:30"],
                "episodes": [
                    {"ep": 1, "slug": "pd01_pradosh_shiv_abhishek", "title": "प्रदोष व्रत और संध्या शिव अभिषेक की पौराणिक महिमा एवं विधि"},
                    {"ep": 2, "slug": "pd02_ekadashi_harivasara", "title": "एकादशी व्रत का आध्यात्मिक विज्ञान और श्रीहरि विष्णु आराधना"},
                    {"ep": 3, "slug": "pd03_haridwar_har_ki_pauri", "title": "हरिद्वार हर की पौड़ी ब्रह्मकुंड और संध्या गंगा आरती दर्शन मार्गदर्शिका"},
                ],
            },
        },
    },
    "@gurukuladesham": {
        "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
        "language_code": "te",
        "brand_name_local": "గురుకుల దేశం",
        "logo_png": "data/brand/regional_logos/GurukulaDesham_Telugu.png",
        "logo_videos_remote": "gdrive:Logo Videos/Telugu",
        "outro_wav_remote": "gdrive:GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Telugu.wav",
        "series": {
            "temple_history": {
                "series_title_local": "క్షేత్ర చరిత్ర మరియు రహస్యాలు",
                "playlist_title": "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
                "slot_ist": ["07:00", "19:30"],
                "episodes": [
                    {"ep": 1, "slug": "ep01_tirumala_tirupati", "place": "తిరుమల తిరుపతి", "state": "తిరుపతి, ఆంధ్రప్రదేశ్", "en": "Tirumala Venkateswara Temple, Tirupati", "wiki": "Venkateswara Temple, Tirumala", "hook": "ఏడుకొండల శ్రీవారి స్వయంభూ రహస్యాలు, పచ్చకర్పూరం & ఆనంద నిలయ చరిత్ర!"},
                    {"ep": 2, "slug": "ep02_srisailam_mallikarjuna", "place": "శ్రీశైలం మల్లికార్జున స్వామి", "state": "నంద్యాల, ఆంధ్రప్రదేశ్", "en": "Mallikarjuna Temple, Srisailam", "wiki": "Mallikarjuna Temple, Srisailam", "hook": "ద్వాదశ జ్యోతిర్లింగం & అష్టాదశ శక్తిపీఠం కలిసిన ఒకే ఒక దివ్య క్షేత్ర రహస్యం!"},
                    {"ep": 3, "slug": "ep03_simhachalam_narasimha", "place": "సింహాచలం వరాహ లక్ష్మీనరసింహ", "state": "విశాఖపట్నం, ఆంధ్రప్రదేశ్", "en": "Simhachalam Temple, Visakhapatnam", "wiki": "Simhachalam Temple", "hook": "ఏడాది పొడవునా చందనంలో ఉండే స్వామి నిజరూప దర్శనం మరియు కప్పస్తంభం మహిమ!"},
                    {"ep": 4, "slug": "ep04_kanaka_durga_vijayawada", "place": "విజయవాడ కనకదుర్గమ్మ", "state": "ఇంద్రకీలాద్రి, ఆంధ్రప్రదేశ్", "en": "Kanaka Durga Temple, Vijayawada", "wiki": "Kanaka Durga Temple", "hook": "ఇంద్రకీలాద్రి కొండపై అర్జునుని తపస్సు, స్వయంభూ కనకదుర్గమ్మ & కృష్ణానది చరిత్ర!"},
                    {"ep": 5, "slug": "ep05_yadagirigutta_narasimha", "place": "యాదగిరిగుట్ట లక్ష్మీనరసింహ స్వామి", "state": "యాదాద్రి భువనగిరి, తెలంగాణ", "en": "Yadagirigutta Temple, Telangana", "wiki": "Yadagirigutta Temple", "hook": "యాదర్షి తపస్సు, పంచ నారసింహ గుహాలయం మరియు కృష్ణశిలా ఆలయ నిర్మాణ అద్భుతం!"},
                    {"ep": 6, "slug": "ep06_bhadrachalam_ramachandra", "place": "భద్రాచలం సీతారామచంద్ర స్వామి", "state": "భద్రాద్రి కొత్తగూడెం, తెలంగాణ", "en": "Bhadrachalam Temple, Telangana", "wiki": "Bhadrachalam Temple", "hook": "భద్ర మహర్షి తపస్సు, పోకల దమ్మక్క దర్శనం మరియు భక్త రామదాసు కైంకర్య చరిత్ర!"},
                    {"ep": 7, "slug": "ep07_srikalahasti_vayulingam", "place": "శ్రీకాళహస్తి వాయులింగేశ్వర స్వామి", "state": "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "en": "Srikalahasteeswara Temple", "wiki": "Srikalahasteeswara temple", "hook": "గాలి లేని గర్భగుడిలో కదిలే దీపం, భక్త కన్నప్ప త్యాగం & రాహుకేతు పూజా రహస్యం!"},
                    {"ep": 8, "slug": "ep08_lepakshi_veerabhadra", "place": "లేపాక్షి వీరభద్ర స్వామి", "state": "శ్రీ సత్యసాయి జిల్లా, ఆంధ్రప్రదేశ్", "en": "Veerabhadra Temple, Lepakshi", "wiki": "Veerabhadra Temple, Lepakshi", "hook": "నేలను తాకని వేలాడే స్తంభం రహస్యం, ఏకశిలా నంది & విజయనగర శిల్పకళా వైభవం!"},
                    {"ep": 9, "slug": "ep09_annavaram_satyanarayana", "place": "అన్నవరం సత్యనారాయణ స్వామి", "state": "రత్నగిరి, ఆంధ్రప్రదేశ్", "en": "Annavaram Satyanarayana Temple", "wiki": "Annavaram", "hook": "రత్నగిరి కొండపై త్రిమూర్తి స్వరూప యంత్ర ఆలయం మరియు సత్యనారాయణ వ్రత మహిమ!"},
                    {"ep": 10, "slug": "ep10_basara_gnana_saraswati", "place": "బాసర జ్ఞాన సరస్వతి అమ్మవారు", "state": "నిర్మల్ జిల్లా, తెలంగాణ", "en": "Gnana Saraswati Temple, Basara", "wiki": "Gnana Saraswati Temple, Basar", "hook": "గోదావరి తీరాన వ్యాస మహర్షి ప్రతిష్ఠించిన సైకత మూర్తి & అక్షరాభ్యాస పుణ్యక్షేత్రం!"},
                    {"ep": 11, "slug": "ep11_ramappa_kakatiya", "place": "రామప్ప దేవాలయం", "state": "ములుగు జిల్లా, తెలంగాణ", "en": "Ramappa Temple, Telangana", "wiki": "Ramappa Temple", "hook": "నీటిపై తేలే ఇటుకల విమానం, కాకతీయ శిల్పకళ మరియు ఎనిమిది వందల ఏళ్ల చరిత్ర!"},
                    {"ep": 12, "slug": "ep12_kanipakam_vinayaka", "place": "కాణిపాకం వరసిద్ధి వినాయకుడు", "state": "చిత్తూరు జిల్లా, ఆంధ్రప్రదేశ్", "en": "Kanipakam Vinayaka Temple", "wiki": "Kanipakam", "hook": "బావిలో నిరంతరం పెరుగుతున్న స్వయంభూ గణపతి మరియు సత్య ప్రమాణాల క్షేత్ర చరిత్ర!"},
                ],
            },
            "dharma_katha": {
                "series_title_local": "ధర్మ నీతి కథలు",
                "playlist_title": "ధర్మ నీతి కథలు | పురాణ మరియు ఉపనిషత్తు జీవన ధర్మం",
                "slot_ist": ["05:45"],
                "episodes": [
                    {"ep": 1, "slug": "dk01_gajendra_moksham", "title": "గజేంద్ర మోక్షం మరియు సంపూర్ణ శరణాగతి రహస్యం", "source": "పోతన శ్రీమద్భాగవతం", "hook": "కలహానికి వెళ్లిన గజరాజు ఆర్తనాదానికి శ్రీమహావిష్ణువు వైకుంఠం నుండి పరుగెత్తి వచ్చిన కథ!"},
                    {"ep": 2, "slug": "dk02_bhakta_prahlada_te", "title": "భక్త ప్రహ్లాదుని నిశ్చల భక్తి మరియు నృసింహ ఆవిర్భావం", "source": "పోతన శ్రీమద్భాగవతం", "hook": "ఇందుగలడందు లేడని సందేహము వలదు అన్న ప్రహ్లాదుని మాటను నిజం చేసిన శ్రీహరి!"},
                    {"ep": 3, "slug": "dk03_rantideva_daya", "title": "రంతిదేవ మహారాజు భూతదయ మరియు త్యాగ నిష్ఠ", "source": "శ్రీమద్భాగవత పురాణం", "hook": "నలభై ఎనిమిది రోజుల ఉపవాసం తర్వాత కూడా తన ఆహారాన్ని అతిథులకు పంచిన మహానుభావుడు!"},
                    {"ep": 4, "slug": "dk04_shibi_chakravarthi", "title": "శిబి చక్రవర్తి శరణాగత రక్షణ మరియు ధర్మ పరీక్ష", "source": "మహాభారతం అరణ్య పర్వం", "hook": "పావురాన్ని రక్షించేందుకు తన శరీర మాంసాన్ని త్రాసులో ఉంచిన శిబి చక్రవర్తి త్యాగం!"},
                    {"ep": 5, "slug": "dk05_kuchela_bhakti", "title": "కుచేలుని అటుకులు మరియు శ్రీకృష్ణుని నిస్వార్థ మైత్రి", "source": "భాగవత దశమ స్కంధం", "hook": "ఒక్క పిడికెడు అటుకులతో అష్టైశ్వర్యాలను ప్రసాదించిన ద్వారకాధీశుని స్నేహ బంధం!"},
                ],
            },
            "deva_kritajnata": {
                "series_title_local": "దైవ కృతజ్ఞత మరియు రుణ విమోచన",
                "playlist_title": "దైవ కృతజ్ఞత మరియు రుణ విమోచన | సప్త వార వైదిక ఆరాధన",
                "slot_ist": ["06:15"],
                "episodes": [
                    {"ep": 1, "slug": "gr01_somavaram_shiva", "title": "సోమవారం • చంద్రమౌళీశ్వర స్వామి కృతజ్ఞత మరియు మానసిక ప్రశాంతత ఆరాధన", "deity": "పరమశివుడు మరియు చంద్ర భగవానుడు"},
                    {"ep": 2, "slug": "gr02_mangalavaram_subrahmanya", "title": "మంగళవారం • శ్రీ సుబ్రహ్మణ్యేశ్వర & ఆంజనేయ స్వామి రుణ విమోచన ఆరాధన", "deity": "శ్రీ సుబ్రహ్మణ్య స్వామి మరియు హనుమంతుడు"},
                    {"ep": 3, "slug": "gr03_budhavaram_vishnu", "title": "బుధవారం • శ్రీ మహావిష్ణువు & విఘ్నేశ్వర స్వామి విద్యా బుద్ధి కృతజ్ఞత స్తుతి", "deity": "శ్రీ వినాయకుడు మరియు మహావిష్ణువు"},
                    {"ep": 4, "slug": "gr04_guruvaram_dakshinamurthy", "title": "గురువారం • శ్రీ దక్షిణామూర్తి మరియు దేవగురు బృహస్పతి కృతజ్ఞత వందనం", "deity": "శ్రీ దక్షిణామూర్తి"},
                    {"ep": 5, "slug": "gr05_shukravaram_mahalakshmi", "title": "శుక్రవారం • శ్రీ మహాలక్ష్మి అమ్మవారి కృతజ్ఞత మరియు ఐశ్వర్య ఆరాధన", "deity": "శ్రీ మహాలక్ష్మి అమ్మవారు"},
                ],
            },
            "punya_darshan": {
                "series_title_local": "పుణ్య దర్శనం మరియు పండుగ విశిష్టత",
                "playlist_title": "పుణ్య దర్శనం మరియు పండుగ విశిష్టత | ఆలయ అభిషేక & ఉత్సవ మార్గదర్శి",
                "slot_ist": ["08:30"],
                "episodes": [
                    {"ep": 1, "slug": "pd01_pradosha_abhishekam_te", "title": "ప్రదోష కాల శివాభిషేక విశిష్టత మరియు ఆలయ దర్శన విధి"},
                    {"ep": 2, "slug": "pd02_ekadashi_vrata_te", "title": "ఏకాదశి ఉపవాస ఆధ్యాత్మిక రహస్యం మరియు విష్ణు సహస్రనామ పారాయణ"},
                    {"ep": 3, "slug": "pd03_arunachala_pournami_te", "title": "పౌర్ణమి గిరి ప్రదక్షిణ ఆధ్యాత్మిక శక్తి మరియు దర్శన నియమాలు"},
                ],
            },
        },
    },
}


# Full 20-beat authored Episode 02 manifests (Somnath Jyotirlinga for Hindi & Srisailam Mallikarjuna for Telugu)
EP02_SOMNATH_HI: dict[str, Any] = {
    "episode_id": "GurukulaDesh_Ep02_Somnath",
    "channel": "@gurukuladesh",
    "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
    "channel_url": "https://www.youtube.com/channel/UCcXkGJTnuIt6vvxLuHHnvSw",
    "language_code": "hi",
    "script_family": "devanagari",
    "voice_id": "Mu63hpI1uigjGMdYVTDr",
    "voice_name": "GuruKulaDesam",
    "series_key": "temple_history",
    "series_name": "मंदिर इतिहास और रहस्य",
    "logo_png": "/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos/GurukulaDesh_Hindi.png",
    "logo_videos_dir": "/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Hindi",
    "outro_wav_path": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Hindi.wav",
    "outro_trim_offset_sec": 0.0,
    "outro_duration_sec": 108.4,
    "outro_act_local": "दिव्य शिव भक्ति स्तुति",
    "outro_assets": ["B01", "B03", "B06", "B09", "B12", "B14", "B16", "B18", "B20"],
    "outro_segments": HINDI_OUTRO_SEGMENTS,
    "temple_place_local": "सोमनाथ ज्योतिर्लिंग",
    "temple_name_en": "Shri Somnath Jyotirlinga Temple, Prabhas Patan, Gujarat",
    "temple_name_local": "श्री सोमनाथ ज्योतिर्लिंग मंदिर • प्रभास पाटन, गुजरात",
    "notch_pill_title_local": "श्री सोमनाथ प्रथम ज्योतिर्लिंग • प्रभास पाटन (गुजरात)",
    "intro_blessing_local": "हर हर महादेव! • ॐ नमः शिवाय!",
    "district": "Gir Somnath (Prabhas Patan), Gujarat",
    "canonical_source_url": "https://en.wikipedia.org/wiki/Somnath_temple",
    "wikimedia_search_queries": ["Somnath temple Gujarat", "Somnath Mandir Prabhas Patan"],
    "real_photo_beat_ids": ["B01"],
    "interludes": [
        {"after_beat_id": "B04", "beat_id": "INT_01", "act": "Act 2: Chandra Tapasya", "act_local": "चंद्र देव की तपस्या और सोमनाथ नाम का रहस्य", "asset_source_id": "B05", "camera_motion": "push_in_soft", "callout": "चंद्र देव को शाप से मुक्त करने वाले सोमेश्वर महादेव!", "caption": "चंद्र देव को शाप से मुक्त करने वाले सोमेश्वर महादेव • हर हर महादेव!"},
        {"after_beat_id": "B08", "beat_id": "INT_02", "act": "Act 3: Unbroken Resilience", "act_local": "सदियों के संघर्ष और बार बार पुनर्निर्माण की गौरव गाथा", "asset_source_id": "B09", "camera_motion": "pan_lr", "callout": "हर संकट के बाद फिर उठ खड़ा हुआ सनातन गौरव!", "caption": "हर संकट के बाद फिर उठ खड़ा हुआ सनातन गौरव • गुरुकुल देश"},
        {"after_beat_id": "B12", "beat_id": "INT_03", "act": "Act 4: Sardar Patel & Architecture", "act_local": "सरदार वल्लभभाई पटेल का संकल्प और चालुक्य वास्तुकला", "asset_source_id": "B13", "camera_motion": "push_in_soft", "callout": "सरदार पटेल और राष्ट्रपति राजेंद्र प्रसाद का ऐतिहासिक संकल्प!", "caption": "सरदार पटेल का संकल्प और कैलाश महामेरु प्रसाद वास्तुकला!"},
        {"after_beat_id": "B16", "beat_id": "INT_04", "act": "Act 5: Baan Stambh Mystery", "act_local": "बाण स्तंभ का समुद्री भूगोल रहस्य और दर्शन मार्गदर्शिका", "asset_source_id": "B17", "camera_motion": "pan_lr", "callout": "सोमनाथ से दक्षिणी ध्रुव तक सीधी समुद्री रेखा का रहस्य!", "caption": "बाण स्तंभ का अद्भुत समुद्री रहस्य • श्री सोमनाथ धाम"},
    ],
    "beats": [
        {"beat_id": "B01", "index": 1, "act": "Act 1: First Among Twelve Jyotirlingas", "act_local": "द्वादश ज्योतिर्लिंगों में सर्वप्रथम श्री सोमनाथ", "camera_motion": "push_in_soft", "on_screen_callout_local": "श्री सोमनाथ • द्वादश ज्योतिर्लिंगों में प्रथम धाम!", "spoken_text": "हर हर महादेव! मंदिर इतिहास और रहस्य श्रृंखला में आज हम गुजरात के प्रभास पाटन में अरब सागर के तट पर विराजमान प्रथम ज्योतिर्लिंग श्री सोमनाथ मंदिर के गौरवशाली इतिहास और रहस्यों को जानेंगे।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, majestic cream sandstone Somnath Jyotirlinga Temple standing right beside crashing turquoise Arabian Sea waves at golden sunrise, pure photograph with zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B02", "index": 2, "act": "Act 1: First Among Twelve Jyotirlingas", "act_local": "द्वादश ज्योतिर्लिंगों में सर्वप्रथम श्री सोमनाथ", "camera_motion": "pan_lr", "on_screen_callout_local": "सौराष्ट्र देह में विराजित आदि ज्योतिर्लिंग", "spoken_text": "द्वादश ज्योतिर्लिंग स्तोत्र का पहला ही श्लोक सौराष्ट्रे सोमनाथं च कहकर सबसे पहले बाबा सोमनाथ की वंदना करता है, जो इस तीर्थ की सर्वोच्च प्राचीनता का प्रमाण है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, sacred black stone Shiva Jyotirlinga of Somnath adorned with bilva leaves, sandalwood tripundra, golden crown and glowing ghee lamps inside grand stone garbhagriha, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B03", "index": 3, "act": "Act 1: First Among Twelve Jyotirlingas", "act_local": "द्वादश ज्योतिर्लिंगों में सर्वप्रथम श्री सोमनाथ", "camera_motion": "push_in_soft", "on_screen_callout_local": "हिरण, कपिला और सरस्वती का त्रिवेणी संगम", "spoken_text": "यह पावन प्रभास क्षेत्र तीन पवित्र नदियों, हिरण, कपिला और गुप्त सरस्वती के त्रिवेणी संगम पर बसा है, जहाँ वेदों और पुराणों में अनंत पुण्य भूमि का वर्णन मिलता है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, tranquil Triveni Sangam river confluence meeting the Arabian Sea at Prabhas Patan in warm dawn mist with ancient stone ghats, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B04", "index": 4, "act": "Act 1: First Among Twelve Jyotirlingas", "act_local": "द्वादश ज्योतिर्लिंगों में सर्वप्रथम श्री सोमनाथ", "camera_motion": "pan_lr", "on_screen_callout_local": "श्रीकृष्ण की भालुका तीर्थ लीला भूमि", "spoken_text": "इसी प्रभास पाटन के समीप भालुका तीर्थ वह ऐतिहासिक भूमि है जहाँ भगवान श्रीकृष्ण ने अपनी द्वापर युग की लीला पूर्ण करके निज धाम गमन किया था।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, serene coastal banyan grove at Prabhas Patan illuminated by golden sunbeams over calm ocean horizon, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B05", "index": 5, "act": "Act 2: Chandra Tapasya & Origin", "act_local": "चंद्र देव की तपस्या और सोमनाथ नाम का रहस्य", "camera_motion": "push_in_soft", "on_screen_callout_local": "प्रजापति दक्ष का शाप और चंद्र देव का तेज", "spoken_text": "शिव पुराण के अनुसार, चंद्र देव ने प्रजापति दक्ष की सत्ताईस कन्याओं से विवाह किया था, किंतु रोहिणी के प्रति विशेष पक्षपात देखकर दक्ष ने चंद्रमा को क्षय होने का शाप दे दिया।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, luminous crescent moon shining through dramatic indigo night clouds above shimmering Arabian Sea waves, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B06", "index": 6, "act": "Act 2: Chandra Tapasya & Origin", "act_local": "चंद्र देव की तपस्या और सोमनाथ नाम का रहस्य", "camera_motion": "pan_lr", "on_screen_callout_local": "प्रभास तट पर चंद्रमा की कठोर शिव साधना", "spoken_text": "जब चंद्रमा की कांति घटने लगी और सृष्टि में संकट छा गया, तब ब्रह्मा जी की आज्ञा से चंद्र देव ने इसी प्रभास तट पर मृत्युंजय मंत्र से भगवान शिव की घोर तपस्या की।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, sacred earthen Shiva Lingam on ocean rocks surrounded by lotus flowers, bilva leaves and brass oil lamps under moonlight, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B07", "index": 7, "act": "Act 2: Chandra Tapasya & Origin", "act_local": "चंद्र देव की तपस्या और सोमनाथ नाम का रहस्य", "camera_motion": "push_in_soft", "on_screen_callout_local": "सोम के स्वामी यानी सोमनाथ महादेव", "spoken_text": "भगवान शिव ने प्रसन्न होकर चंद्रमा को शाप से उबारा और उन्हें अपने मस्तक पर धारण किया। सोम अर्थात चंद्रमा के स्वामी होने के कारण ही महादेव यहाँ सोमनाथ कहलाए।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, radiant golden aura around ancient stone Trishul and crescent moon emblem overlooking ocean sunrise at Somnath, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B08", "index": 8, "act": "Act 2: Chandra Tapasya & Origin", "act_local": "चंद्र देव की तपस्या और सोमनाथ नाम का रहस्य", "camera_motion": "pan_lr", "on_screen_callout_local": "चार युगों के चार दिव्य मंदिरों की मान्यता", "spoken_text": "पौराणिक मान्यता है कि सर्वप्रथम चंद्र देव ने स्वर्ण से, रावण ने चाँदी से, भगवान श्रीकृष्ण ने चंदन की लकड़ी से और बाद में भीमदेव सोलंकी ने पत्थरों से सोमनाथ मंदिर बनवाया।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, intricately sculpted Solanki dynasty sandstone temple friezes glowing in warm amber sunlight, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B09", "index": 9, "act": "Act 3: Centuries of Resilience", "act_local": "सदियों के संघर्ष और बार बार पुनर्निर्माण की गौरव गाथा", "camera_motion": "push_in_soft", "on_screen_callout_local": "आकाश में तैरते चुंबकीय शिवलिंग का उल्लेख", "spoken_text": "प्राचीन ऐतिहासिक विवरणों में उल्लेख मिलता है कि पुराने सोमनाथ गर्भगृह की छत में लगे चुंबकीय पत्थरों के संतुलन से शिवलिंग भूमि से ऊपर हवा में स्थित दिखाई देता था।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, mystical ancient stone sanctum illuminated by shafts of golden light and incense mist around sacred Shiva altar, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B10", "index": 10, "act": "Act 3: Centuries of Resilience", "act_local": "सदियों के संघर्ष और बार बार पुनर्निर्माण की गौरव गाथा", "camera_motion": "pan_lr", "on_screen_callout_local": "राजा भोज, कुमारपाल और वीर हमीरजी गोहिल", "spoken_text": "ग्यारहवीं शताब्दी से लेकर मध्यकाल तक अनेक आक्रमणों के बावजूद मालवा के राजा भोज, गुजरात के सम्राट कुमारपाल और वीर हमीरजी गोहिल जैसे वीरों ने सोमनाथ की रक्षा और पुनर्निर्माण किया।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, heroic stone memorial sculpture and carved sandstone pillars standing beside Somnath temple courtyard against blue ocean sky, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B11", "index": 11, "act": "Act 3: Centuries of Resilience", "act_local": "सदियों के संघर्ष और बार बार पुनर्निर्माण की गौरव गाथा", "camera_motion": "push_in_soft", "on_screen_callout_local": "महारानी अहिल्याबाई होल्कर का पुराना सोमनाथ मंदिर", "spoken_text": "सन् सत्रह सौ तिरासी में पुण्यश्लोक महारानी अहिल्याबाई होल्कर ने मुख्य परिसर के समीप एक विशेष भूमिगत गर्भगृह वाला शिव मंदिर बनवाया ताकि पूजा अखंड रूप से चलती रहे।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, historic Ahilyabai Holkar Somnath shrine courtyard lit by rows of brass oil lamps at twilight, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B12", "index": 12, "act": "Act 3: Centuries of Resilience", "act_local": "सदियों के संघर्ष और बार बार पुनर्निर्माण की गौरव गाथा", "camera_motion": "pan_lr", "on_screen_callout_local": "अटूट भारतीय सभ्यता का जीवंत प्रतीक", "spoken_text": "विश्व इतिहास में शायद ही कोई ऐसा मंदिर हो जो इतनी बार ध्वस्त होने के बाद भी हर बार पहले से अधिक भव्यता के साथ उठ खड़ा हुआ हो।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, dramatic low-angle view of towering Somnath temple shikhara and saffron flag fluttering proudly against golden clouds, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B13", "index": 13, "act": "Act 4: Sardar Patel & Chalukya Architecture", "act_local": "सरदार वल्लभभाई पटेल का संकल्प और चालुक्य वास्तुकला", "camera_motion": "push_in_soft", "on_screen_callout_local": "दीपावली सन् उन्नीस सौ सैंतालीस का ऐतिहासिक संकल्प", "spoken_text": "स्वतंत्रता के तुरंत बाद नवंबर सन् उन्नीस सौ सैंतालीस में लौहपुरुष सरदार वल्लभभाई पटेल ने समुद्र का जल हाथ में लेकर सोमनाथ के भव्य पुनर्निर्माण का ऐतिहासिक संकल्प लिया।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, dignified bronze statue of Sardar Vallabhbhai Patel standing before the grand Somnath temple entrance plaza in morning sunlight, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B14", "index": 14, "act": "Act 4: Sardar Patel & Chalukya Architecture", "act_local": "सरदार वल्लभभाई पटेल का संकल्प और चालुक्य वास्तुकला", "camera_motion": "pan_lr", "on_screen_callout_local": "प्रथम राष्ट्रपति डॉ राजेंद्र प्रसाद द्वारा प्राण प्रतिष्ठा", "spoken_text": "ग्यारह मई सन् उन्नीस सौ इक्यावन को भारत के प्रथम राष्ट्रपति डॉक्टर राजेंद्र प्रसाद की उपस्थिति में एक सौ एक तोपों की सलामी के साथ वर्तमान ज्योतिर्लिंग की प्राण प्रतिष्ठा संपन्न हुई।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, grand ceremonial Vedic kalasha abhishekam with marigold petals, conch shells and sacred fire inside sandstone mandapam, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B15", "index": 15, "act": "Act 4: Sardar Patel & Chalukya Architecture", "act_local": "सरदार वल्लभभाई पटेल का संकल्प और चालुक्य वास्तुकला", "camera_motion": "push_in_soft", "on_screen_callout_local": "कैलाश महामेरु प्रसाद चालुक्य शैली", "spoken_text": "महान वास्तुकार प्रभाशंकर सोमपुरा द्वारा कैलाश महामेरु प्रसाद शैली में निर्मित इस मंदिर का मुख्य शिखर एक सौ पचपन फीट ऊँचा है और इसके ऊपर दस टन भारी कलश स्थापित है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, detailed architectural close-up of Somnath Kailash Mahameru Prasad carved sandstone domes, sabha mandapam and towering kalash, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B16", "index": 16, "act": "Act 4: Sardar Patel & Chalukya Architecture", "act_local": "सरदार वल्लभभाई पटेल का संकल्प और चालुक्य वास्तुकला", "camera_motion": "pan_lr", "on_screen_callout_local": "गर्भगृह, सभामंडप और नृत्यमंडप की भव्यता", "spoken_text": "मंदिर परिसर में गर्भगृह, सभामंडप और नृत्यमंडप की बारीक नक्काशी प्राचीन गुजराती सोमपुरा शिल्पकला का अद्वितीय उदाहरण प्रस्तुत करती है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, interior of Somnath Sabha Mandapam with symmetrical carved sandstone columns, golden chandelier light and polished marble floor, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B17", "index": 17, "act": "Act 5: Baan Stambh Mystery & Darshan Guide", "act_local": "बाण स्तंभ का समुद्री रहस्य और दर्शन मार्गदर्शिका", "camera_motion": "push_in_soft", "on_screen_callout_local": "बाण स्तंभ का चौंकाने वाला भौगोलिक रहस्य", "spoken_text": "मंदिर के समुद्र तट की दीवार पर छठी शताब्दी से उल्लेखित एक रहस्यमय बाण स्तंभ खड़ा है, जिस पर संस्कृत में आसमुद्रांत दक्षिण ध्रुव पर्यंत अबाधित ज्योतिर्मार्ग अंकित है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, ancient carved stone Baan Stambh arrow pillar pointing straight out across the endless blue Arabian Sea horizon at Somnath promenade, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B18", "index": 18, "act": "Act 5: Baan Stambh Mystery & Darshan Guide", "act_local": "बाण स्तंभ का समुद्री रहस्य और दर्शन मार्गदर्शिका", "camera_motion": "pan_lr", "on_screen_callout_local": "दक्षिणी ध्रुव तक सीधी रेखा में कोई भूभाग नहीं!", "spoken_text": "इसका अर्थ है कि सोमनाथ के इस बिंदु से दक्षिणी ध्रुव अंटार्कटिका तक लगभग दस हजार किलोमीटर की सीधी समुद्री रेखा में बीच में जमीन का एक भी टुकड़ा नहीं आता, जो प्राचीन भारतीय भूगोल ज्ञान का चमत्कार है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, sweeping aerial coastal vista of Somnath temple promontory meeting vast open Arabian Sea waves at golden sunset, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B19", "index": 19, "act": "Act 5: Baan Stambh Mystery & Darshan Guide", "act_local": "बाण स्तंभ का समुद्री रहस्य और दर्शन मार्गदर्शिका", "camera_motion": "push_in_soft", "on_screen_callout_local": "आरती समय और वेरावल यात्रा मार्गदर्शिका", "spoken_text": "वेरावल रेलवे स्टेशन से मात्र सात किलोमीटर दूर स्थित सोमनाथ मंदिर में प्रतिदिन प्रातः सात बजे, दोपहर बारह बजे और संध्या सात बजे भव्य आरती तथा रात्रि में अद्भुत ध्वनि प्रकाश प्रदर्शन होता है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, illuminated Somnath temple glowing in warm golden architectural lights beside ocean waves under deep twilight sky, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B20", "index": 20, "act": "Act 5: Baan Stambh Mystery & Darshan Guide", "act_local": "बाण स्तंभ का समुद्री रहस्य और दर्शन मार्गदर्शिका", "camera_motion": "pan_lr", "on_screen_callout_local": "धन्यवाद • हर हर महादेव!", "spoken_text": "प्रथम ज्योतिर्लिंग बाबा सोमनाथ की असीम कृपा आप सभी के जीवन में सुख, स्वास्थ्य और अटूट आत्मबल प्रदान करे। आपके अमूल्य समय के लिए हृदय से धन्यवाद, हर हर महादेव!", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, serene night view of golden-lit Somnath Jyotirlinga temple reflecting on wet ocean sand under starry sky, zero text, zero watermarks, zero UI buttons."},
    ],
}

EP02_SRISAILAM_TE: dict[str, Any] = {
    "episode_id": "GurukulaDesham_Ep02_Srisailam",
    "channel": "@gurukuladesham",
    "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
    "channel_url": "https://www.youtube.com/channel/UClZW0b1C8ff-ripxIkxmAkw",
    "language_code": "te",
    "script_family": "telugu",
    "voice_id": "Mu63hpI1uigjGMdYVTDr",
    "voice_name": "GuruKulaDesam",
    "series_key": "temple_history",
    "series_name": "క్షేత్ర చరిత్ర మరియు రహస్యాలు",
    "logo_png": "/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos/GurukulaDesham_Telugu.png",
    "logo_videos_dir": "/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Telugu",
    "outro_wav_path": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Telugu.wav",
    "outro_trim_offset_sec": 0.0,
    "outro_duration_sec": 108.4,
    "outro_act_local": "దివ్య భక్తి కీర్తన",
    "outro_assets": ["B01", "B03", "B06", "B09", "B12", "B14", "B16", "B18", "B20"],
    "outro_segments": TELUGU_OUTRO_SEGMENTS,
    "temple_place_local": "శ్రీశైలం మల్లికార్జున స్వామి",
    "temple_name_en": "Sri Bhramaramba Mallikarjuna Swamy Temple, Srisailam",
    "temple_name_local": "శ్రీ భ్రమరాంబ మల్లికార్జున స్వామి ఆలయం • శ్రీశైలం",
    "notch_pill_title_local": "శ్రీశైలం భ్రమరాంబ మల్లికార్జున జ్యోతిర్లింగం • నల్లమల",
    "intro_blessing_local": "ఓం నమః శివాయ! • శ్రీ మల్లికార్జునాయ నమః!",
    "district": "Nandyal District (Nallamala Hills), Andhra Pradesh",
    "canonical_source_url": "https://en.wikipedia.org/wiki/Mallikarjuna_Temple,_Srisailam",
    "wikimedia_search_queries": ["Mallikarjuna Temple, Srisailam", "Srisailam temple gopuram"],
    "real_photo_beat_ids": ["B01"],
    "interludes": [
        {"after_beat_id": "B04", "beat_id": "INT_01", "act": "Act 2: Putrakameshti & Kartikeya Legend", "act_local": "కుమారస్వామి కొండపైకి రావడం మరియు మల్లికార్జున ఆవిర్భావం", "asset_source_id": "B05", "camera_motion": "push_in_soft", "callout": "పుత్ర ప్రేమతో శ్రీశైల కొండపై వెలసిన ఆది దంపతులు!", "caption": "పుత్ర ప్రేమతో శ్రీశైల కొండపై వెలసిన ఆది దంపతులు • ఓం నమః శివాయ!"},
        {"after_beat_id": "B08", "beat_id": "INT_02", "act": "Act 3: Bhramaramba Shakti Peetham", "act_local": "భ్రమరాంబికా దేవి అష్టాదశ శక్తిపీఠ అవతార గాథ", "asset_source_id": "B09", "camera_motion": "pan_lr", "callout": "తుమ్మెదల రూపంలో అరుణాసురుని సంహరించిన భ్రమరాంబ!", "caption": "జ్యోతిర్లింగం మరియు శక్తిపీఠం కొలువైన ఏకైక మహాక్షేత్రం!"},
        {"after_beat_id": "B12", "beat_id": "INT_03", "act": "Act 4: Historical Kings & Wall Carvings", "act_local": "కాకతీయ, రెడ్డి రాజులు, శ్రీకృష్ణదేవరాయలు మరియు ప్రాకార శిల్పాలు", "asset_source_id": "B13", "camera_motion": "push_in_soft", "callout": "మూడు వేల శిల్పాలతో కొలువైన శ్రీశైల ప్రాకార గోడ!", "caption": "కాకతీయులు, రెడ్డి రాజులు మరియు శ్రీకృష్ణదేవరాయల భక్తి సేవ!"},
        {"after_beat_id": "B16", "beat_id": "INT_04", "act": "Act 5: Sivananda Lahari & Darshan Guide", "act_local": "ఆది శంకరాచార్యుల శివానందలహరి, పాతాళగంగ & దర్శన మార్గదర్శి", "asset_source_id": "B17", "camera_motion": "pan_lr", "callout": "శ్రీశైల శిఖరం దృష్ట్వా పునర్జన్మ న విద్యతే!", "caption": "శ్రీశైల శిఖర దర్శనం • జన్మరాహిత్య మోక్ష ఫలం!"},
    ],
    "beats": [
        {"beat_id": "B01", "index": 1, "act": "Act 1: Jyotirlinga + Shakti Peetha", "act_local": "నల్లమల అడవులలో వెలసిన దక్షిణ కైలాసం శ్రీశైలం", "camera_motion": "push_in_soft", "on_screen_callout_local": "శ్రీశైలం • ద్వాదశ జ్యోతిర్లింగ & శక్తిపీఠ మహాక్షేత్రం!", "spoken_text": "ఓం నమః శివాయ! క్షేత్ర చరిత్ర మరియు రహస్యాలు ధారావాహికలో ఈరోజు మనం ఆంధ్రప్రదేశ్ రాష్ట్రం నల్లమల పర్వతాలలో కృష్ణానది తీరాన వెలసిన శ్రీ భ్రమరాంబ మల్లికార్జున స్వామి ఆలయ పురాణ చరిత్రను మరియు రహస్యాలను తెలుసుకుందాం.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, grand golden vimana and towering Dravidian gopurams of Srisailam Mallikarjuna Temple nestled amid lush green Nallamala hills and Krishna river gorge at sunrise, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B02", "index": 2, "act": "Act 1: Jyotirlinga + Shakti Peetha", "act_local": "నల్లమల అడవులలో వెలసిన దక్షిణ కైలాసం శ్రీశైలం", "camera_motion": "pan_lr", "on_screen_callout_local": "భారతదేశంలో ఒకే చోట జ్యోతిర్లింగం & శక్తిపీఠం", "spoken_text": "భారతదేశం మొత్తంలో ద్వాదశ జ్యోతిర్లింగాలలో ఒకటైన మల్లికార్జున లింగం మరియు అష్టాదశ శక్తిపీఠాలలో ఒకటైన భ్రమరాంబ అమ్మవారు ఒకే ఆలయ ప్రాంగణంలో కొలువై ఉన్న అరుదైన క్షేత్రం శ్రీశైలం.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, sacred swayambhu Shiva Jyotirlinga of Mallikarjuna adorned with jasmine garlands, bilva leaves, silver naga kavacham and warm ghee lamps inside ancient granite sanctum, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B03", "index": 3, "act": "Act 1: Jyotirlinga + Shakti Peetha", "act_local": "నల్లమల అడవులలో వెలసిన దక్షిణ కైలాసం శ్రీశైలం", "camera_motion": "push_in_soft", "on_screen_callout_local": "పాతాళగంగగా ప్రవహించే పవిత్ర కృష్ణానది", "spoken_text": "ఇక్కడ కొండల లోయల్లో ప్రవహించే కృష్ణానదిని భక్తులు పాతాళగంగ అని పిలుస్తారు, ఇందులో పుణ్యస్నానం ఆచరిస్తే జన్మజన్మల పాపాలు తొలగిపోతాయని స్కంద పురాణం చెబుతోంది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, emerald green waters of Pathala Ganga Krishna river winding through deep forested Nallamala mountain canyon in golden morning mist, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B04", "index": 4, "act": "Act 1: Jyotirlinga + Shakti Peetha", "act_local": "నల్లమల అడవులలో వెలసిన దక్షిణ కైలాసం శ్రీశైలం", "camera_motion": "pan_lr", "on_screen_callout_local": "శ్రీపర్వతం మరియు శిలదుని తపస్సు గాథ", "spoken_text": "పూర్వం పర్వతుడు అనే మహర్షి పరమశివుని గూర్చి ఘోర తపస్సు చేసి తానే ఒక పవిత్ర పర్వతంగా మారి తన శిరస్సుపై శివుడు నివసించే వరం పొందడం వల్ల ఈ క్షేత్రానికి శ్రీపర్వతం, శ్రీశైలం అనే పేర్లు వచ్చాయి.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, ancient stone Nandi mandapam overlooking misty green peaks of Srisailam hills at dawn, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B05", "index": 5, "act": "Act 2: Kartikeya & Mallikarjuna Origin", "act_local": "కుమారస్వామి కొండపైకి రావడం మరియు మల్లికార్జున ఆవిర్భావం", "camera_motion": "push_in_soft", "on_screen_callout_local": "వినాయక, కుమారస్వాముల భూప్రదక్షిణ పరీక్ష", "spoken_text": "శివ పురాణం ప్రకారం భూమండలాన్ని చుట్టి వచ్చిన వారికి ముందుగా వివాహం చేస్తామని శివపార్వతులు చెప్పగా, వినాయకుడు తల్లిదండ్రుల చుట్టూ ప్రదక్షిణ చేసి వివాహం చేసుకున్నాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, serene divine peacock perched beside a gleaming golden Vel spear on a mountain cliff bathed in warm sunrise rays, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B06", "index": 6, "act": "Act 2: Kartikeya & Mallikarjuna Origin", "act_local": "కుమారస్వామి కొండపైకి రావడం మరియు మల్లికార్జున ఆవిర్భావం", "camera_motion": "pan_lr", "on_screen_callout_local": "క్రౌంచ పర్వతంపై వెలసిన కుమారస్వామి", "spoken_text": "ఈ విషయం తెలిసిన కుమారస్వామి అలకతో కైలాసాన్ని విడిచి దక్షిణాదికి వచ్చి ఈ క్రౌంచ పర్వతంపై కుమారబ్రహ్మచారిగా నివసించడం ప్రారంభించాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, tranquil hilltop stone shrine surrounded by dense green forest canopy and floating morning clouds, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B07", "index": 7, "act": "Act 2: Kartikeya & Mallikarjuna Origin", "act_local": "కుమారస్వామి కొండపైకి రావడం మరియు మల్లికార్జున ఆవిర్భావం", "camera_motion": "push_in_soft", "on_screen_callout_local": "మల్లెపూలు మరియు తెల్లమద్ది చెట్టు రహస్యం", "spoken_text": "పుత్రుని ఊరడించేందుకు శివపార్వతులు ఇక్కడికి రాగా కుమారస్వామి మరింత దూరం వెళ్లబోయాడు. అప్పుడు దేవతల ప్రార్థన మేరకు ఆది దంపతులు అమావాస్య, పౌర్ణమి తిథులలో కుమారుని చూస్తూ ఇక్కడే జ్యోతిర్లింగంగా వెలిశారు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, fresh white jasmine garlands and sacred Arjun tree leaves resting beside brass oil lamps on a carved stone pedestal, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B08", "index": 8, "act": "Act 2: Kartikeya & Mallikarjuna Origin", "act_local": "కుమారస్వామి కొండపైకి రావడం మరియు మల్లికార్జున ఆవిర్భావం", "camera_motion": "pan_lr", "on_screen_callout_local": "చంద్రవతి రాజకుమార్తె మల్లెల పూజ", "spoken_text": "మల్లిక అంటే మల్లెపూలతో పార్వతీదేవి, అర్జున వృక్షం కింద శివుడు వెలసినందువల్ల, అలాగే చంద్రవతి అనే రాజకుమార్తె మల్లెపూలతో అర్జించినందువల్ల స్వామికి మల్లికార్జునుడు అనే దివ్య నామం స్థిరపడింది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, black cow shedding sacred milk onto a natural stone Shiva Lingam beneath an ancient forest tree in soft golden sunlight, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B09", "index": 9, "act": "Act 3: Bhramaramba Shakti Peetham", "act_local": "భ్రమరాంబికా దేవి అష్టాదశ శక్తిపీఠ అవతార గాథ", "camera_motion": "push_in_soft", "on_screen_callout_local": "సతీదేవి కంఠ భాగం పడిన శక్తిపీఠం", "spoken_text": "దక్ష యజ్ఞం అనంతరం సతీదేవి కంఠ భాగం ఈ శ్రీశైల క్షేత్రంలో పడటం వల్ల ఇది అష్టాదశ మహా శక్తిపీఠాలలో అత్యంత శక్తివంతమైన పీఠంగా ఆవిర్భవించింది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, majestic golden shrine of Goddess Bhramaramba adorned with red silk sari, kumkum, turmeric, lotus garlands and glowing brass lamps, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B10", "index": 10, "act": "Act 3: Bhramaramba Shakti Peetham", "act_local": "భ్రమరాంబికా దేవి అష్టాదశ శక్తిపీఠ అవతార గాథ", "camera_motion": "pan_lr", "on_screen_callout_local": "అరుణాసుర సంహారం మరియు తుమ్మెదల నాదం", "spoken_text": "రెండు కాళ్లు, నాలుగు కాళ్లు ఉన్న జీవుల వల్ల మరణం లేకుండా వరం పొందిన అరుణాసురుడిని సంహరించేందుకు ఆదిపరాశక్తి ఆరు కాళ్లు కలిగిన లక్షలాది భ్రమరాలు అంటే తుమ్మెదల రూపం ధరించి భ్రమరాంబికగా లోకాన్ని రక్షించింది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, mystical golden shimmer of divine light particles and sacred Sri Chakra yantra glowing on granite altar in temple sanctum, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B11", "index": 11, "act": "Act 3: Bhramaramba Shakti Peetham", "act_local": "భ్రమరాంబికా దేవి అష్టాదశ శక్తిపీఠ అవతార గాథ", "camera_motion": "push_in_soft", "on_screen_callout_local": "నేటికీ వినిపించే భ్రమర ఝంకార రహస్యం", "spoken_text": "అమ్మవారి గర్భాలయం వెనుక ఉన్న చిన్న రంధ్రం వద్ద చెవి ఆనించి వింటే నేటికీ తుమ్మెద ఝంకార నాదం వినిపిస్తుందని భక్తులు పరవశంతో చెబుతారు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, ancient carved stone sanctum outer wall of Bhramaramba shrine lit by warm flickering oil lamps and incense smoke, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B12", "index": 12, "act": "Act 3: Bhramaramba Shakti Peetham", "act_local": "భ్రమరాంబికా దేవి అష్టాదశ శక్తిపీఠ అవతార గాథ", "camera_motion": "pan_lr", "on_screen_callout_local": "ఆది శంకరులు ప్రతిష్ఠించిన శ్రీచక్రం", "spoken_text": "జగద్గురు ఆది శంకరాచార్యులు శ్రీశైలాన్ని దర్శించి అమ్మవారి ఎదుట శక్తివంతమైన శ్రీచక్రాన్ని ప్రతిష్ఠించి, ఇక్కడే ప్రసిద్ధ శివానందలహరి మరియు భ్రమరాంబాష్టకాన్ని రచించారు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, sacred copper Sri Chakra yantra with vermilion kumkum, jasmine blossoms and palm-leaf manuscripts beside brass deepam, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B13", "index": 13, "act": "Act 4: Dynasties & Sculpted Prakaram", "act_local": "కాకతీయ, రెడ్డి రాజులు, శ్రీకృష్ణదేవరాయలు & శిల్ప ప్రాకారం", "camera_motion": "push_in_soft", "on_screen_callout_local": "శాతవాహనులు, కాకతీయులు మరియు రెడ్డి రాజుల సేవ", "spoken_text": "రెండవ శతాబ్దపు శాతవాహనుల కాలం నుండే శ్రీశైల ప్రస్తావన శాసనాలలో కనిపిస్తుంది. కాకతీయ రాజులు మరియు ప్రోలయ వేమారెడ్డి పాతాళగంగకు, కొండపైకి రాతి మెట్ల మార్గాన్ని నిర్మించారు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, ancient hand-cut stone steps winding through lush green Nallamala forest hills toward Srisailam temple towers, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B14", "index": 14, "act": "Act 4: Dynasties & Sculpted Prakaram", "act_local": "కాకతీయ, రెడ్డి రాజులు, శ్రీకృష్ణదేవరాయలు & శిల్ప ప్రాకారం", "camera_motion": "pan_lr", "on_screen_callout_local": "శ్రీకృష్ణదేవరాయలు మరియు ఛత్రపతి శివాజీ గోపురం", "spoken_text": "విజయనగర సామ్రాట్టు శ్రీకృష్ణదేవరాయలు రాజగోపురాన్ని, సాలమండపాలను నిర్మించగా, పదహారవ శతాబ్దంలో ఛత్రపతి శివాజీ మహారాజ్ శ్రీశైలాన్ని దర్శించి ఉత్తర గోపురాన్ని నిర్మింపజేశారు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, towering Vijayanagara stone Rajagopuram and pillared mandapam courtyard of Srisailam bathed in golden afternoon sun, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B15", "index": 15, "act": "Act 4: Dynasties & Sculpted Prakaram", "act_local": "కాకతీయ, రెడ్డి రాజులు, శ్రీకృష్ణదేవరాయలు & శిల్ప ప్రాకారం", "camera_motion": "push_in_soft", "on_screen_callout_local": "మూడు వేల శిల్పాల అద్భుత రాతి ప్రాకారం", "spoken_text": "ఆలయం చుట్టూ ఇరవై అడుగుల ఎత్తైన రాతి ప్రాకార గోడపై ఏనుగులు, అశ్వాలు, శివలీలలు మరియు పురాణ గాథలతో చెక్కబడిన మూడు వేలకు పైగా శిల్పాలు ప్రపంచ శిల్పకళా ఖజానాగా వెలుగొందుతున్నాయి.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, sweeping perspective of Srisailam outer granite prakaram wall covered in intricate bas-relief carvings of elephants, horses and Shiva legends, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B16", "index": 16, "act": "Act 4: Dynasties & Sculpted Prakaram", "act_local": "కాకతీయ, రెడ్డి రాజులు, శ్రీకృష్ణదేవరాయలు & శిల్ప ప్రాకారం", "camera_motion": "pan_lr", "on_screen_callout_local": "వృద్ధ మల్లికార్జునుడు మరియు సాక్షి గణపతి", "spoken_text": "ప్రధాన ఆలయంలో వృద్ధ మల్లికార్జున లింగం, సహస్ర లింగేశ్వరుడు కొలువై ఉండగా, కొండ మార్గంలో భక్తుల యాత్రకు సాక్ష్యం చెప్పే సాక్షి గణపతి ఆలయం ప్రత్యేక ఆకర్షణగా నిలుస్తుంది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, charming carved stone Ganesha deity holding stylus and palm leaf inside granite shrine lit by oil lamps, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B17", "index": 17, "act": "Act 5: Sikhareswara & Darshan Guide", "act_local": "శిఖరేశ్వరం, స్పర్శ దర్శనం మరియు యాత్రా మార్గదర్శి", "camera_motion": "push_in_soft", "on_screen_callout_local": "శ్రీశైల శిఖరం దృష్ట్వా పునర్జన్మ న విద్యతే!", "spoken_text": "శ్రీశైలంలో అత్యంత ఎత్తైన శిఖరేశ్వరం నుండి నంది కొమ్ముల మధ్యలో నుండి ప్రధాన ఆలయ బంగారు కలశాన్ని చూస్తే పునర్జన్మ ఉండదని శాస్త్ర వచనం.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, view through stone Nandi horns on Sikhareswaram peak looking toward distant golden temple spire across green mountain valley, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B18", "index": 18, "act": "Act 5: Sikhareswara & Darshan Guide", "act_local": "శిఖరేశ్వరం, స్పర్శ దర్శనం మరియు యాత్రా మార్గదర్శి", "camera_motion": "pan_lr", "on_screen_callout_local": "మహాశివరాత్రి బ్రహ్మోత్సవాలు & పాగాలంకరణ", "spoken_text": "ప్రతి ఏటా మహాశివరాత్రి నాడు జరిగే బ్రహ్మోత్సవాలలో చేనేత భక్తులు నేసిన తెల్లని వస్త్రంతో గర్భాలయ విమానానికి, నందికి చేసే పాగాలంకరణ ఉత్సవం అత్యంత అద్భుతంగా సాగుతుంది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, festive night illumination of Srisailam temple vimana and courtyard filled with thousands of glowing oil lamps during Maha Shivaratri, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B19", "index": 19, "act": "Act 5: Sikhareswara & Darshan Guide", "act_local": "శిఖరేశ్వరం, స్పర్శ దర్శనం మరియు యాత్రా మార్గదర్శి", "camera_motion": "push_in_soft", "on_screen_callout_local": "హైదరాబాద్, కర్నూలు, మార్కాపురం నుండి ప్రయాణ మార్గం", "spoken_text": "హైదరాబాద్, కర్నూలు మరియు మార్కాపురం రైల్వే స్టేషన్ నుండి నల్లమల ఘాట్ రోడ్డు ద్వారా భక్తులు శ్రీశైలానికి చేరుకుని అక్కమహాదేవి గుహలు, ఇష్టకామేశ్వరి మరియు మల్లికార్జున స్వామి దర్శనం చేసుకోవచ్చు.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, scenic winding mountain road through misty green Nallamala forest hills overlooking Srisailam reservoir waters at sunset, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B20", "index": 20, "act": "Act 5: Sikhareswara & Darshan Guide", "act_local": "శిఖరేశ్వరం, స్పర్శ దర్శనం మరియు యాత్రా మార్గదర్శి", "camera_motion": "pan_lr", "on_screen_callout_local": "ధన్యవాదాలు • ఓం నమః శివాయ!", "spoken_text": "శ్రీ భ్రమరాంబ మల్లికార్జున స్వామి కరుణాకటాక్షాలు మీ కుటుంబంపై ఎల్లప్పుడూ నిలిచి ఉండాలని కోరుకుంటూ, మీ అమూల్యమైన సమయానికి హృదయపూర్వక ధన్యవాదాలు. ఓం నమః శివాయ!", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, serene starry night over golden-lit Srisailam Mallikarjuna temple complex amidst peaceful Nallamala hills, zero text, zero watermarks, zero UI buttons."},
    ],
}

EP02_META_HI: dict[str, Any] = {
    "channel": "@gurukuladesh",
    "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
    "language": "hi",
    "defaultLanguage": "hi",
    "defaultAudioLanguage": "hi",
    "categoryId": "27",
    "playlist_title": "मंदिर इतिहास और रहस्य | प्राचीन भारतीय मंदिरों की गौरव गाथा",
    "pill_badge": "सोमनाथ ज्योतिर्लिंग",
    "poster_headline": "बाण स्तंभ रहस्य",
    "title": "सोमनाथ ज्योतिर्लिंग | बाण स्तंभ का समुद्री रहस्य, चंद्र तपस्या और पुनर्निर्माण की अमर गाथा!",
    "description": "प्रथम ज्योतिर्लिंग श्री सोमनाथ मंदिर भारतीय सभ्यता की अजेय आस्था और प्राचीन भौगोलिक विज्ञान का जीवंत प्रतीक है। इस विशेष अध्याय में जानिए चंद्र देव की तपस्या से सोमनाथ के प्रकट होने की पौराणिक कथा, दक्षिणी ध्रुव अंटार्कटिका तक सीधी समुद्री रेखा दर्शाने वाले बाण स्तंभ का रहस्य, और सरदार वल्लभभाई पटेल के ऐतिहासिक पुनर्निर्माण संकल्प की संपूर्ण गाथा।\n\nअध्याय सूची (Chapters)\n00:00 प्रस्तावना • श्री सोमनाथ धाम\n00:11 प्रथम ज्योतिर्लिंग, त्रिवेणी संगम और भालुका तीर्थ\n01:20 चंद्र देव की तपस्या और सोमनाथ नाम का रहस्य\n02:38 सदियों का संघर्ष, अहिल्याबाई होल्कर और अटूट आस्था\n03:54 सरदार पटेल का संकल्प और कैलाश महामेरु प्रसाद वास्तुकला\n05:10 बाण स्तंभ का अंटार्कटिका समुद्री रहस्य और दर्शन मार्गदर्शिका\n\n#Somnath #Jyotirlinga #SomnathTemple #BaanStambh #MandirItihas #SanatanDharma #GujaratTemples #Mahadev #GurukulaDesh #HinduHistory",
    "tags": [
        "सोमनाथ मंदिर का इतिहास",
        "सोमनाथ बाण स्तंभ रहस्य",
        "Somnath Temple History Hindi",
        "Baan Stambh Mystery Somnath",
        "प्रथम ज्योतिर्लिंग सोमनाथ कथा",
        "सरदार पटेल सोमनाथ पुनर्निर्माण",
        "द्वादश ज्योतिर्लिंग इतिहास",
        "मंदिर इतिहास और रहस्य",
        "Gurukula Desh",
        "Prabhas Patan Gujarat",
        "चन्द्र देव और सोमनाथ",
        "अहिल्याबाई होल्कर सोमनाथ"
    ],
}

EP02_META_TE: dict[str, Any] = {
    "channel": "@gurukuladesham",
    "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
    "language": "te",
    "defaultLanguage": "te",
    "defaultAudioLanguage": "te",
    "categoryId": "27",
    "playlist_title": "క్షేత్ర చరిత్ర మరియు రహస్యాలు | ప్రాచీన ఆలయాల పురాణ చరిత్ర",
    "pill_badge": "శ్రీశైలం క్షేత్రం",
    "poster_headline": "ఆలయ రహస్యాలు",
    "title": "శ్రీశైలం మల్లికార్జున స్వామి | జ్యోతిర్లింగం & శక్తిపీఠం కలిసిన ఏకైక క్షేత్ర రహస్యాలు!",
    "description": "భారతదేశంలో ద్వాదశ జ్యోతిర్లింగం మరియు అష్టాదశ శక్తిపీఠం ఒకే ఆలయ ప్రాంగణంలో కొలువై ఉన్న అరుదైన మహాక్షేత్రం శ్రీశైలం. ఈ ప్రత్యేక అధ్యాయంలో కుమారస్వామి క్రౌంచ పర్వత గాథ, మల్లికార్జున జ్యోతిర్లింగ ఆవిర్భావం, తుమ్మెదల నాదం వినిపించే భ్రమరాంబికా శక్తిపీఠ రహస్యం, మూడు వేల శిల్పాల ప్రాకార గోడ మరియు శిఖరేశ్వర దర్శన ఫలాన్ని వివరంగా తెలుసుకుందాం.\n\nఅధ్యాయాల వివరాలు (Chapters)\n00:00 ప్రారంభం • శ్రీశైల దివ్య క్షేత్రం\n00:11 దక్షిణ కైలాసం, పాతాళగంగ మరియు శ్రీపర్వత పురాణం\n01:24 కుమారస్వామి అలక మరియు మల్లికార్జున జ్యోతిర్లింగ ఆవిర్భావం\n02:42 భ్రమరాంబికా శక్తిపీఠ రహస్యం మరియు ఆది శంకరుల శ్రీచక్రం\n04:00 కాకతీయులు, రెడ్డి రాజులు, శ్రీకృష్ణదేవరాయలు & శిల్ప ప్రాకారం\n05:18 శిఖరేశ్వరం నంది కొమ్ముల దర్శనం మరియు యాత్రా మార్గదర్శి\n\n#Srisailam #MallikarjunaSwamy #Bhramaramba #JyotirlingaTelugu #ShaktiPeetham #SrisailamHistory #TempleHistoryTelugu #Nallamala #GurukulaDesham #TeluguDevotional",
    "tags": [
        "శ్రీశైలం ఆలయ చరిత్ర",
        "మల్లికార్జున స్వామి రహస్యాలు",
        "Srisailam Temple History Telugu",
        "Bhramaramba Shakti Peetham Secrets",
        "పాతాళగంగ శ్రీశైలం",
        "శిఖరేశ్వరం నంది దర్శనం",
        "ద్వాదశ జ్యోతిర్లింగాలు తెలుగు",
        "క్షేత్ర చరిత్ర మరియు రహస్యాలు",
        "Gurukula Desham",
        "Srisailam Prakaram Sculptures",
        "ఆది శంకరాచార్య శివానందలహరి",
        "సాక్షి గణపతి శ్రీశైలం"
    ],
}


# Series B (Dharma Katha) Episode 01 authored manifests for Hindi (Nachiketa & Yama) & Telugu (Gajendra Moksham)
DK01_NACHIKETA_HI: dict[str, Any] = {
    "episode_id": "GurukulaDesh_DharmaKatha_Ep01_Nachiketa",
    "channel": "@gurukuladesh",
    "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
    "channel_url": "https://www.youtube.com/channel/UCcXkGJTnuIt6vvxLuHHnvSw",
    "language_code": "hi",
    "script_family": "devanagari",
    "voice_id": "Mu63hpI1uigjGMdYVTDr",
    "voice_name": "GuruKulaDesam",
    "series_key": "dharma_katha",
    "series_name": "धर्म और नीति कथा",
    "logo_png": "/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos/GurukulaDesh_Hindi.png",
    "logo_videos_dir": "/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Hindi",
    "outro_wav_path": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Hindi.wav",
    "outro_trim_offset_sec": 0.0,
    "outro_duration_sec": 108.4,
    "outro_act_local": "दिव्य भक्ति ध्यान",
    "outro_assets": ["B01", "B03", "B06", "B09", "B12", "B14", "B16", "B18", "B20"],
    "outro_segments": HINDI_OUTRO_SEGMENTS,
    "temple_place_local": "कठोपनिषद • नचिकेता",
    "temple_name_en": "Nachiketa and Yama Dialogue — Kathopanishad",
    "temple_name_local": "नचिकेता और यमराज का आत्मज्ञान संवाद • कठोपनिषद",
    "notch_pill_title_local": "धर्म और नीति कथा • कठोपनिषद नचिकेता संवाद",
    "intro_blessing_local": "ॐ शांतिः शांतिः शांतिः!",
    "district": "Vedic Upanishad Wisdom",
    "wikimedia_search_queries": [],
    "real_photo_beat_ids": [],
    "interludes": [
        {"after_beat_id": "B04", "beat_id": "INT_01", "act": "Act 2: Three Nights at Yama's Door", "act_local": "यमपुरी के द्वार पर तीन रात्रियों की प्रतीक्षा", "asset_source_id": "B05", "camera_motion": "push_in_soft", "callout": "निर्भय बालक नचिकेता की सत्य निष्ठा!", "caption": "निर्भय बालक नचिकेता की सत्य निष्ठा • कठोपनिषद"},
        {"after_beat_id": "B08", "beat_id": "INT_02", "act": "Act 3: The Third Boon", "act_local": "धन और स्वर्ग ठुकराकर आत्मज्ञान का तीसरा वरदान", "asset_source_id": "B09", "camera_motion": "pan_lr", "callout": "मनुष्य धन से कभी तृप्त नहीं हो सकता!", "caption": "न वित्तेन तर्पणीयो मनुष्यः • अमर उपनिषद सूत्र"},
        {"after_beat_id": "B12", "beat_id": "INT_03", "act": "Act 4: Shreya vs Preya", "act_local": "श्रेय मार्ग और प्रेय मार्ग तथा रथ रूपक का रहस्य", "asset_source_id": "B13", "camera_motion": "push_in_soft", "callout": "शरीर रथ है, बुद्धि सारथी है और मन लगाम!", "caption": "शरीर रथ है, बुद्धि सारथी है और मन लगाम • गुरुकुल देश"},
        {"after_beat_id": "B16", "beat_id": "INT_04", "act": "Act 5: Immortal Atman & Life Lesson", "act_local": "अमर आत्मा का बोध और उत्तिष्ठत जाग्रत जीवन संदेश", "asset_source_id": "B17", "camera_motion": "pan_lr", "callout": "उठो, जागो और श्रेष्ठ ज्ञान प्राप्त कर रुको!", "caption": "उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत • कठोपनिषद"},
    ],
    "beats": [
        {"beat_id": "B01", "index": 1, "act": "Act 1: Vishwajit Yajna", "act_local": "वाजश्रवा का विश्वजित यज्ञ और बालक नचिकेता का विवेक", "camera_motion": "push_in_soft", "on_screen_callout_local": "धर्म और नीति कथा • नचिकेता का आत्मज्ञान!", "spoken_text": "धर्म और नीति कथा श्रृंखला में आज हम कठोपनिषद की सबसे प्रसिद्ध कथा, बालक नचिकेता और मृत्यु के देवता यमराज के अद्भुत आत्मज्ञान संवाद को जानेंगे।", "gflow_prompt": "Widescreen cinema still, photorealistic ancient Vedic ashram realism, ARRI Alexa lens, serene forest gurukul clearing at golden dawn with sacred havan fire, brass kalashas and banyan trees, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B02", "index": 2, "act": "Act 1: Vishwajit Yajna", "act_local": "वाजश्रवा का विश्वजित यज्ञ और बालक नचिकेता का विवेक", "camera_motion": "pan_lr", "on_screen_callout_local": "महर्षि वाजश्रवा का विश्वजित महायज्ञ", "spoken_text": "प्राचीन काल में महर्षि वाजश्रवा ने स्वर्ग की कामना से विश्वजित नामक महायज्ञ किया, जिसका नियम था कि यजमान को अपनी समस्त प्रिय संपत्ति सच्चे हृदय से दान करनी होती थी।", "gflow_prompt": "Widescreen cinema still, photorealistic ancient Vedic ashram realism, ARRI Alexa lens, Vedic sages performing grand yajna sacrifice around glowing brick fire altar in sunlit ashram courtyard, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B03", "index": 3, "act": "Act 1: Vishwajit Yajna", "act_local": "वाजश्रवा का विश्वजित यज्ञ और बालक नचिकेता का विवेक", "camera_motion": "push_in_soft", "on_screen_callout_local": "बूढ़ी गायों के दान पर नचिकेता की चिंता", "spoken_text": "किंतु नन्हे बालक नचिकेता ने देखा कि उसके पिता ऐसी वृद्ध और दुर्बल गायें दान कर रहे हैं जो न दूध दे सकती हैं और न जल पी सकती हैं। नचिकेता समझ गया कि अधूरा दान कल्याणकारी नहीं होता।", "gflow_prompt": "Widescreen cinema still, photorealistic ancient Vedic ashram realism, ARRI Alexa lens, thoughtful young Vedic brahmachari boy in saffron dhoti looking compassionately at gentle cows in peaceful ashram meadow, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B04", "index": 4, "act": "Act 1: Vishwajit Yajna", "act_local": "वाजश्रवा का विश्वजित यज्ञ और बालक नचिकेता का विवेक", "camera_motion": "pan_lr", "on_screen_callout_local": "पिता का क्रोध और यमराज को दान का वचन", "spoken_text": "पिता के धर्म की रक्षा हेतु नचिकेता ने विनम्रता से पूछा कि पिताजी, मैं भी तो आपकी संपत्ति हूँ, आप मुझे किसे दान करेंगे? बार बार पूछने पर पिता ने क्रोध में कह दिया कि जा, मैं तुझे यमराज को दान करता हूँ।", "gflow_prompt": "Widescreen cinema still, photorealistic ancient Vedic ashram realism, ARRI Alexa lens, solemn Vedic sage and calm young boy standing with folded hands beside glowing ashram pillar in dramatic warm light, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B05", "index": 5, "act": "Act 2: Three Nights at Yama's Door", "act_local": "यमपुरी के द्वार पर तीन रात्रियों की प्रतीक्षा", "camera_motion": "push_in_soft", "on_screen_callout_local": "पिता के वचन की रक्षा हेतु यमलोक प्रस्थान", "spoken_text": "पिता का वचन झूठा न हो जाए, इसलिए निर्भय बालक नचिकेता तनिक भी भयभीत हुए बिना शांत मन से धर्मराज यम के लोक की ओर चल पड़ा।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, serene young Vedic boy walking fearlessly along a misty golden path toward towering celestial stone gates in twilight clouds, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B06", "index": 6, "act": "Act 2: Three Nights at Yama's Door", "act_local": "यमपुरी के द्वार पर तीन रात्रियों की प्रतीक्षा", "camera_motion": "pan_lr", "on_screen_callout_local": "तीन रात्रियों तक बिना अन्न जल की प्रतीक्षा", "spoken_text": "जब नचिकेता यमपुरी पहुँचा तो यमराज बाहर गए हुए थे। बालक ने बिना अन्न और जल ग्रहण किए तीन दिनों और तीन रात्रियों तक द्वार पर धैर्यपूर्वक प्रतीक्षा की।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, young brahmachari sitting in calm padmasana meditation before monumental carved bronze and stone palace doors under starry night sky, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B07", "index": 7, "act": "Act 2: Three Nights at Yama's Door", "act_local": "यमपुरी के द्वार पर तीन रात्रियों की प्रतीक्षा", "camera_motion": "push_in_soft", "on_screen_callout_local": "अतिथि सत्कार और यमराज के तीन वरदान", "spoken_text": "लौटने पर जब धर्मराज यम ने देखा कि एक तेजस्वी ब्राह्मण बालक तीन रात्रियों से अतिथि बनकर भूखा बैठा है, तो उन्होंने आदरपूर्वक जल अर्पित किया और प्रायश्चित रूप में तीन वरदान माँगने को कहा।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, dignified celestial king Dharmaraja Yama wearing golden crown offering sacred water kalasha to serene young Vedic boy in grand hall, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B08", "index": 8, "act": "Act 2: Three Nights at Yama's Door", "act_local": "यमपुरी के द्वार पर तीन रात्रियों की प्रतीक्षा", "camera_motion": "pan_lr", "on_screen_callout_local": "प्रथम और द्वितीय वरदान में पिता व लोक कल्याण", "spoken_text": "नचिकेता ने पहले वरदान में अपने पिता के क्रोध की शांति और स्नेह माँगा, तथा दूसरे वरदान में स्वर्ग प्राप्ति की पवित्र अग्नि विद्या सीखकर उसे नचिकेता अग्नि के नाम से लोक कल्याण हेतु प्रतिष्ठित किया।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, sacred golden yajna fire rising brightly from geometric Vedic brick altar illuminating carved stone hall, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B09", "index": 9, "act": "Act 3: The Third Boon Question", "act_local": "मृत्यु के पश्चात आत्मा का रहस्य और यमराज की परीक्षा", "camera_motion": "push_in_soft", "on_screen_callout_local": "मृत्यु के बाद आत्मा का क्या होता है?", "spoken_text": "जब तीसरे वरदान की बारी आई, तो नचिकेता ने वह प्रश्न पूछा जिसने संपूर्ण मानव इतिहास को आलोकित कर दिया। उसने पूछा, हे धर्मराज, शरीर छूटने के बाद आत्मा रहती है या नहीं, मुझे यह परम सत्य समझाइए।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, close shot of glowing oil lamp flame reflecting in calm eyes of young Vedic seeker seated across celestial sage-king, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B10", "index": 10, "act": "Act 3: The Third Boon Question", "act_local": "मृत्यु के पश्चात आत्मा का रहस्य और यमराज की परीक्षा", "camera_motion": "pan_lr", "on_screen_callout_local": "चक्रवर्ती राज्य और स्वर्ण के प्रलोभन", "spoken_text": "यमराज ने नचिकेता की पात्रता परखने के लिए कहा कि यह रहस्य देवताओं के लिए भी सूक्ष्म है। तुम इसके बदले सैकड़ों वर्षों की आयु, अथाह सोना, हाथी घोड़े और विशाल साम्राज्य ले लो।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, gleaming golden treasuries, royal chariots and celestial jewels fading softly into mist behind a single pure lotus flower, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B11", "index": 11, "act": "Act 3: The Third Boon Question", "act_local": "मृत्यु के पश्चात आत्मा का रहस्य और यमराज की परीक्षा", "camera_motion": "push_in_soft", "on_screen_callout_local": "न वित्तेन तर्पणीयो मनुष्यः!", "spoken_text": "तब बालक नचिकेता ने अद्भुत उत्तर दिया कि ये सभी भोग कल नष्ट हो जाने वाले हैं, और मनुष्य धन से कभी तृप्त नहीं हो सकता। जब मैं साक्षात अमर ज्ञान के समक्ष खड़ा हूँ, तो नश्वर धन लेकर क्या करूँगा?", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, young Vedic boy calmly raising hand in gentle refusal of golden ornaments while looking toward radiant cosmic sunrise light, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B12", "index": 12, "act": "Act 3: The Third Boon Question", "act_local": "मृत्यु के पश्चात आत्मा का रहस्य और यमराज की परीक्षा", "camera_motion": "pan_lr", "on_screen_callout_local": "यमराज को मिला सच्चा अधिकारी शिष्य", "spoken_text": "नचिकेता का ऐसा दृढ़ वैराग्य और विवेक देखकर धर्मराज यम अत्यंत प्रसन्न हुए और बोले कि नचिकेता, तुम जैसे सच्चे जिज्ञासु शिष्य पर ही ब्रह्मविद्या प्रकट होती है।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, radiant golden blessing light streaming over teacher and young disciple seated under cosmic banyan tree, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B13", "index": 13, "act": "Act 4: Shreya vs Preya & Chariot Metaphor", "act_local": "श्रेय मार्ग, प्रेय मार्ग और जीवन रथ का विज्ञान", "camera_motion": "push_in_soft", "on_screen_callout_local": "श्रेय मार्ग और प्रेय मार्ग का अंतर", "spoken_text": "यमराज ने समझाया कि जीवन के हर मोड़ पर मनुष्य के सामने दो मार्ग आते हैं। एक प्रेय मार्ग जो क्षणिक सुख दिखाता है पर अंततः बंधन में डालता है, और दूसरा श्रेय मार्ग जो आत्मिक उत्थान और स्थायी शांति देता है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, symbolic forest path splitting into a shadowy valley and a sunlit golden mountain stone stairway leading toward temple peak, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B14", "index": 14, "act": "Act 4: Shreya vs Preya & Chariot Metaphor", "act_local": "श्रेय मार्ग, प्रेय मार्ग और जीवन रथ का विज्ञान", "camera_motion": "pan_lr", "on_screen_callout_local": "कठोपनिषद का विश्वप्रसिद्ध रथ रूपक", "spoken_text": "इसके बाद यमराज ने प्रसिद्ध रथ रूपक सुनाते हुए कहा कि मनुष्य का यह शरीर ही एक रथ है, पाँच इंद्रियाँ इसके घोड़े हैं, मन उन घोड़ों की लगाम है और विवेकशील बुद्धि इस रथ की सारथी है।", "gflow_prompt": "Widescreen cinema still, photorealistic epic Indian sacred cinema, ARRI Alexa lens, majestic golden wooden chariot pulled by five white horses racing gracefully across sunlit plain under steady charioteer, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B15", "index": 15, "act": "Act 4: Shreya vs Preya & Chariot Metaphor", "act_local": "श्रेय मार्ग, प्रेय मार्ग और जीवन रथ का विज्ञान", "camera_motion": "push_in_soft", "on_screen_callout_local": "आत्मा रथ का वास्तविक स्वामी है", "spoken_text": "और इस रथ के भीतर बैठा हुआ वास्तविक स्वामी स्वयं आत्मा है। जिसकी बुद्धि रूपी सारथी सजग रहती है और मन रूपी लगाम संयम में रहती है, वही जीवन यात्रा के परम लक्ष्य तक पहुँचता है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, tranquil sage meditating beside clear Himalayan mountain lake reflecting snowy peaks and golden dawn sky, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B16", "index": 16, "act": "Act 4: Shreya vs Preya & Chariot Metaphor", "act_local": "श्रेय मार्ग, प्रेय मार्ग और जीवन रथ का विज्ञान", "camera_motion": "pan_lr", "on_screen_callout_local": "न जन्म लेती है, न मरती है अमर आत्मा", "spoken_text": "यमराज ने उद्घोष किया कि आत्मा न कभी जन्म लेती है और न कभी मरती है। शरीर के नष्ट होने पर भी यह चैतन्य आत्मा अजर, अमर और अविनाशी बनी रहती है।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, eternal golden jyoti flame burning steadily inside crystal-calm stone sanctum amidst cosmic starlight aura, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B17", "index": 17, "act": "Act 5: Uttishthata Jagrata", "act_local": "उत्तिष्ठत जाग्रत और दैनिक जीवन का धर्म संदेश", "camera_motion": "push_in_soft", "on_screen_callout_local": "उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत!", "spoken_text": "इसी कठोपनिषद से वह महामंत्र निकला जिसे स्वामी विवेकानंद ने पूरे विश्व में गुँजाया, उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत, अर्थात उठो, जागो और श्रेष्ठ महापुरुषों से ज्ञान पाकर लक्ष्य प्राप्ति तक मत रुको।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, glorious golden sunrise breaking over Himalayan peaks illuminating ancient stone mandapam bell, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B18", "index": 18, "act": "Act 5: Uttishthata Jagrata", "act_local": "उत्तिष्ठत जाग्रत और दैनिक जीवन का धर्म संदेश", "camera_motion": "pan_lr", "on_screen_callout_local": "आज के जीवन में नचिकेता से तीन बड़ी सीख", "spoken_text": "नचिकेता का जीवन हमें सिखाता है कि पहला, दान और कर्तव्य सदैव पूर्ण निष्ठा से करें। दूसरा, सत्य जानने के लिए निर्भय प्रश्न पूछें। और तीसरा, क्षणिक प्रलोभन के बदले स्थायी श्रेय मार्ग को चुनें।", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, Sanskrit palm leaf manuscript with rudraksha beads and glowing brass diya on polished wooden desk in morning sun, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B19", "index": 19, "act": "Act 5: Uttishthata Jagrata", "act_local": "उत्तिष्ठत जाग्रत और दैनिक जीवन का धर्म संदेश", "camera_motion": "push_in_soft", "on_screen_callout_local": "निष्पाप और निर्भय होकर लौटा नचिकेता", "spoken_text": "यमराज से आत्मविद्या और योग विधि प्राप्त करके बालक नचिकेता मृत्यु के भय से सदा के लिए मुक्त हुआ और अपने पिता के पास सकुशल लौटकर महान ऋषि बना।", "gflow_prompt": "Widescreen cinema still, photorealistic ancient Vedic ashram realism, ARRI Alexa lens, joyful reunion of radiant young Vedic boy bowing to his grateful father sage in sunlit forest ashram, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B20", "index": 20, "act": "Act 5: Uttishthata Jagrata", "act_local": "उत्तिष्ठत जाग्रत और दैनिक जीवन का धर्म संदेश", "camera_motion": "pan_lr", "on_screen_callout_local": "धन्यवाद • ॐ शांतिः शांतिः शांतिः!", "spoken_text": "उपनिषदों का यह अमर विवेक आप सभी के जीवन में निर्भयता, स्पष्ट बुद्धि और आत्मिक शांति का प्रकाश फैलाए। आपके अमूल्य समय के लिए हृदय से धन्यवाद, ॐ शांतिः!", "gflow_prompt": "Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, peaceful evening oil lamps floating on tranquil sacred river reflecting golden twilight clouds, zero text, zero watermarks, zero UI buttons."},
    ],
}

DK01_META_HI: dict[str, Any] = {
    "channel": "@gurukuladesh",
    "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
    "language": "hi",
    "defaultLanguage": "hi",
    "defaultAudioLanguage": "hi",
    "categoryId": "27",
    "playlist_title": "धर्म और नीति कथा | पौराणिक एवं उपनिषद जीवन दर्शन",
    "pill_badge": "धर्म और नीति कथा",
    "poster_headline": "नचिकेता यम संवाद",
    "title": "नचिकेता और यमराज संवाद | मृत्यु के बाद आत्मा का रहस्य और कठोपनिषद का अमर जीवन दर्शन!",
    "description": "कठोपनिषद की अमर कथा में जानिए कैसे एक निर्भय बालक नचिकेता ने यमपुरी के द्वार पर तीन रात्रियाँ प्रतीक्षा की, धन और साम्राज्य के प्रलोभन ठुकराए, और साक्षात धर्मराज यम से मृत्यु के पश्चात आत्मा के अमरत्व तथा श्रेय-प्रेय मार्ग का रहस्य जाना।\n\nअध्याय सूची (Chapters)\n00:00 प्रस्तावना • कठोपनिषद धर्म कथा\n00:11 विश्वजित महायज्ञ और नचिकेता का सत्य प्रश्न\n01:22 यमलोक प्रस्थान और तीन वरदानों की प्राप्ति\n02:38 मृत्यु के बाद आत्मा का प्रश्न और यमराज की परीक्षा\n03:52 श्रेय बनाम प्रेय मार्ग और शरीर-रथ रूपक का विज्ञान\n05:06 उत्तिष्ठत जाग्रत महामंत्र और आज के जीवन की सीख\n\n#Kathopanishad #Nachiketa #UpanishadHindi #DharmaKatha #VedicWisdom #AtmaGyan #SanatanDharma #GurukulaDesh #HinduPhilosophy #MoralStoriesHindi",
    "tags": [
        "नचिकेता और यमराज की कहानी",
        "कठोपनिषद सार हिंदी",
        "Nachiketa Yama Story Hindi",
        "Kathopanishad Chariot Metaphor",
        "श्रेय और प्रेय मार्ग",
        "उत्तिष्ठत जाग्रत मंत्र अर्थ",
        "धर्म और नीति कथा",
        "मृत्यु के बाद आत्मा का रहस्य",
        "उपनिषद कथाएं हिंदी",
        "Gurukula Desh"
    ],
}

DK01_GAJENDRA_TE: dict[str, Any] = {
    "episode_id": "GurukulaDesham_DharmaKatha_Ep01_GajendraMoksham",
    "channel": "@gurukuladesham",
    "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
    "channel_url": "https://www.youtube.com/channel/UClZW0b1C8ff-ripxIkxmAkw",
    "language_code": "te",
    "script_family": "telugu",
    "voice_id": "Mu63hpI1uigjGMdYVTDr",
    "voice_name": "GuruKulaDesam",
    "series_key": "dharma_katha",
    "series_name": "ధర్మ నీతి కథలు",
    "logo_png": "/home/shishyan/GitHub/GuruKulaDesham/data/brand/regional_logos/GurukulaDesham_Telugu.png" if False else "/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos/GurukulaDesham_Telugu.png",
    "logo_videos_dir": "/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Telugu",
    "outro_wav_path": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Telugu.wav",
    "outro_trim_offset_sec": 0.0,
    "outro_duration_sec": 108.4,
    "outro_act_local": "దివ్య భక్తి కీర్తన",
    "outro_assets": ["B01", "B03", "B06", "B09", "B12", "B14", "B16", "B18", "B20"],
    "outro_segments": TELUGU_OUTRO_SEGMENTS,
    "temple_place_local": "గజేంద్ర మోక్షం",
    "temple_name_en": "Gajendra Moksham — Pothana Bhagavatam Dharma Katha",
    "temple_name_local": "గజేంద్ర మోక్షం మరియు సంపూర్ణ శరణాగతి రహస్యం • భాగవతం",
    "notch_pill_title_local": "ధర్మ నీతి కథలు • పోతన భాగవతం గజేంద్ర మోక్షం",
    "intro_blessing_local": "ఓం నమో భగవతే వాసుదేవాయ!",
    "district": "Bhagavata Purana Dharma",
    "wikimedia_search_queries": [],
    "real_photo_beat_ids": [],
    "interludes": [
        {"after_beat_id": "B04", "beat_id": "INT_01", "act": "Act 2: Thousand-Year Struggle", "act_local": "మొసలి పట్టు మరియు గజరాజు వేయి ఏళ్ల పోరాటం", "asset_source_id": "B05", "camera_motion": "push_in_soft", "callout": "స్వంత బలం తగ్గిన వేళ మేల్కొన్న అంతరాత్మ!", "caption": "స్వంత బలం తగ్గిన వేళ మేల్కొన్న అంతరాత్మ • శ్రీమద్భాగవతం"},
        {"after_beat_id": "B08", "beat_id": "INT_02", "act": "Act 3: Surrender Beyond Ego", "act_local": "కలడు కలండనెడి వాడు కలడో లేడో అన్న ఆర్తనాదం", "asset_source_id": "B09", "camera_motion": "pan_lr", "callout": "నిష్కామ శరణాగతితో పరమాత్ముని పిలిచిన గజేంద్రుడు!", "caption": "లావొక్కింతయు లేదు ధైర్యము విలోలంబయ్యె • పోతన భాగవతం"},
        {"after_beat_id": "B12", "beat_id": "INT_03", "act": "Act 4: Siriyaaneni Vachchunu", "act_local": "సిరికిం జెప్పడు శంఖచక్ర యుగమున్ చేదోయి సంధింపడు!", "asset_source_id": "B13", "camera_motion": "push_in_soft", "callout": "భక్తుని రక్షణకై వైకుంఠం నుండి పరుగెత్తిన శ్రీహరి!", "caption": "సిరికిం జెప్పడు శంఖచక్ర యుగమున్ • భక్త రక్షకుడు శ్రీహరి"},
        {"after_beat_id": "B16", "beat_id": "INT_04", "act": "Act 5: Sudarshana Liberation & Life Lesson", "act_local": "సుదర్శన చక్రంతో రక్షణ మరియు శరణాగతి జీవన ధర్మం", "asset_source_id": "B17", "camera_motion": "pan_lr", "callout": "అహంకారం వీడిన క్షణమే భగవత్ కృపకు ఆరంభం!", "caption": "సంపూర్ణ శరణాగతి మరియు జీవన ధర్మం • గురుకుల దేశం"},
    ],
    "beats": [
        {"beat_id": "B01", "index": 1, "act": "Act 1: Trikuta Mountain & Gajendra", "act_local": "త్రికూట పర్వత సరోవరం మరియు గజరాజు వైభవం", "camera_motion": "push_in_soft", "on_screen_callout_local": "ధర్మ నీతి కథలు • గజేంద్ర మోక్ష పురాణ గాథ!", "spoken_text": "ధర్మ నీతి కథలు ధారావాహికలో ఈరోజు మనం బమ్మెర పోతన భాగవతంలోని అత్యంత మధురమైన గజేంద్ర మోక్షం కథను మరియు సంపూర్ణ శరణాగతి రహస్యాన్ని తెలుసుకుందాం.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, majestic tusker elephant standing beside a crystal-clear lotus lake surrounded by misty golden Trikuta mountains at sunrise, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B02", "index": 2, "act": "Act 1: Trikuta Mountain & Gajendra", "act_local": "త్రికూట పర్వత సరోవరం మరియు గజరాజు వైభవం", "camera_motion": "pan_lr", "on_screen_callout_local": "ఇంద్రద్యుమ్న మహారాజు పూర్వజన్మ వృత్తాంతం", "spoken_text": "పూర్వజన్మలో గొప్ప విష్ణు భక్తుడైన ఇంద్రద్యుమ్న మహారాజు, అగస్త్య మహర్షి శాపం కారణంగా త్రికూట పర్వత అరణ్యంలో గజరాజుగా జన్మించి ఏనుగుల గుంపుకు నాయకుడిగా విహరించేవాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, noble ancient Indian king meditating in serene forest hermitage surrounded by glowing brass lamps, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B03", "index": 3, "act": "Act 1: Trikuta Mountain & Gajendra", "act_local": "త్రికూట పర్వత సరోవరం మరియు గజరాజు వైభవం", "camera_motion": "push_in_soft", "on_screen_callout_local": "బంగారు కమలాల సరోవరంలో జలక్రీడ", "spoken_text": "ఒక వేసవి మధ్యాహ్నం దాహం తీర్చుకునేందుకు ఆ గజేంద్రుడు తన పరివారంతో కలిసి సుగంధ కమలాలతో నిండిన విశాలమైన సరోవరంలోకి దిగి ఆనందంగా జలక్రీడలాడసాగాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, herd of elephants bathing peacefully in shimmering emerald forest lake filled with blooming pink and golden lotuses, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B04", "index": 4, "act": "Act 1: Trikuta Mountain & Gajendra", "act_local": "త్రికూట పర్వత సరోవరం మరియు గజరాజు వైభవం", "camera_motion": "pan_lr", "on_screen_callout_local": "గజరాజు కాలిని పట్టుకున్న మకర రాజు", "spoken_text": "అదే సరస్సు అడుగున ఉన్న ఒక భయంకరమైన మొసలి ఒక్కసారిగా గజేంద్రుని కాలిని గట్టిగా పట్టుకుంది. తన శరీర బలంపై అపార నమ్మకం ఉన్న గజరాజు మొసలిని ఒడ్డుకు లాగాలని ప్రయత్నించాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, dramatic splash of water in sacred lotus lake as mighty elephant braces powerfully near misty shore, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B05", "index": 5, "act": "Act 2: Struggle & Exhaustion of Ego", "act_local": "వేయి సంవత్సరాల పోరాటం మరియు బంధువుల నిష్క్రమణ", "camera_motion": "push_in_soft", "on_screen_callout_local": "నీటిలో మొసలి బలం • నేలపై ఏనుగు బలం", "spoken_text": "నీటిలో మొసలి బలం పెరుగుతూ వెళ్లగా, గజరాజు శక్తి క్రమంగా క్షీణించసాగింది. ఒడ్డున ఉన్న మిగిలిన ఏనుగులు ఎంత ప్రయత్నించినా గజేంద్రుడిని విడిపించలేక నిస్సహాయంగా అడవిలోకి వెళ్లిపోయాయి.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, lone tusker elephant standing neck-deep in misty twilight lake waters as distant elephant herd fades into forest shadows, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B06", "index": 6, "act": "Act 2: Struggle & Exhaustion of Ego", "act_local": "వేయి సంవత్సరాల పోరాటం మరియు బంధువుల నిష్క్రమణ", "camera_motion": "pan_lr", "on_screen_callout_local": "దేహాభిమానం తొలగిన పవిత్ర క్షణం", "spoken_text": "అలా వేయి సంవత్సరాల పాటు ఆ మకరి, కరి పోరాడుతూనే ఉన్నాయి. చివరకు గజేంద్రునికి తన స్వంత శారీరక బలం, బంధుబలం ఏవీ శాశ్వత రక్షణ ఇవ్వలేవన్న పరమ సత్యం బోధపడింది.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, golden moonbeam breaking through dark storm clouds onto a single blooming lotus beside tired elephant in calm water, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B07", "index": 7, "act": "Act 2: Struggle & Exhaustion of Ego", "act_local": "వేయి సంవత్సరాల పోరాటం మరియు బంధువుల నిష్క్రమణ", "camera_motion": "push_in_soft", "on_screen_callout_local": "పూర్వజన్మ భక్తి సంస్కారం మేల్కొలుపు", "spoken_text": "ఆ సంకట స్థితిలో పూర్వజన్మలోని విష్ణు భక్తి సంస్కారం గజేంద్రుని అంతరంగంలో మేల్కొంది. అహంకారం పూర్తిగా కరిగిపోగానే మనసు పరమాత్ముని వైపు తిరిగింది.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, close serene view of elephant lifting trunk holding a glowing golden lotus flower toward radiant sky, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B08", "index": 8, "act": "Act 2: Struggle & Exhaustion of Ego", "act_local": "వేయి సంవత్సరాల పోరాటం మరియు బంధువుల నిష్క్రమణ", "camera_motion": "pan_lr", "on_screen_callout_local": "లావొక్కింతయు లేదు ధైర్యము విలోలంబయ్యె!", "spoken_text": "పోతన మహాకవి వర్ణించినట్లు, లావొక్కింతయు లేదు ధైర్యము విలోలంబయ్యె ప్రాణంబులున్ టావుల్ దప్పెను మూర్ఛ వచ్చె తనువున్ డస్సెన్ అంటూ గజరాజు దీనంగా ప్రార్థన ప్రారంభించాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, ancient Telugu palm-leaf manuscript of Bhagavatam glowing beside brass oil lamp and fresh lotus petals, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B09", "index": 9, "act": "Act 3: Pure Surrender to the Supreme", "act_local": "పేరు రూపాలకు అతీతమైన సర్వేశ్వరుని పిలుపు", "camera_motion": "push_in_soft", "on_screen_callout_local": "నిర్గుణ, సగుణ పరబ్రహ్మకు శరణాగతి", "spoken_text": "గజేంద్రుడు ఏ ఒక్క దేవత పేరునో కాకుండా, ఈ విశ్వానికి మూలకారణమై, సర్వజీవులలో అంతర్యామిగా వెలిగే ఆ పరాత్పరుడైన భగవంతుడా, నీవే తప్ప ఇతరులు నాకు దిక్కు లేరు అని శరణు వేడాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, cosmic golden light rays parting dramatic indigo clouds above serene mountain lotus pond at dawn, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B10", "index": 10, "act": "Act 3: Pure Surrender to the Supreme", "act_local": "పేరు రూపాలకు అతీతమైన సర్వేశ్వరుని పిలుపు", "camera_motion": "pan_lr", "on_screen_callout_local": "నీవే తప్ప నితఃపరంబెరుగ మన్నింపందగున్ దీనునిన్!", "spoken_text": "తొండంతో ఒక బంగారు కమలాన్ని పైకెత్తి, నీవే తప్ప నితఃపరంబెరుగ మన్నింపందగున్ దీనునిన్ రావే ఈశ్వర కావవే వరద సంరక్షింపు భద్రాత్మకా అని ఆత్మసమర్పణ చేశాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, radiant golden lotus held high above shimmering lake surface reflecting celestial sunrise aura, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B11", "index": 11, "act": "Act 3: Pure Surrender to the Supreme", "act_local": "పేరు రూపాలకు అతీతమైన సర్వేశ్వరుని పిలుపు", "camera_motion": "push_in_soft", "on_screen_callout_local": "వైకుంఠాన్ని కదిలించిన ఆర్త భక్తుని పిలుపు", "spoken_text": "ఫలానా రూపం అని చెప్పకపోయినా, అందరికీ మూలమైన ప్రభువు తానే కనుక ఆ ఆర్తనాదం వైకుంఠంలోని శ్రీమహావిష్ణువు హృదయాన్ని తక్షణమే తాకింది.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, resplendent celestial Vaikuntha pillared hall of white marble and gold glowing over cosmic ocean of milk, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B12", "index": 12, "act": "Act 3: Pure Surrender to the Supreme", "act_local": "పేరు రూపాలకు అతీతమైన సర్వేశ్వరుని పిలుపు", "camera_motion": "pan_lr", "on_screen_callout_local": "సిరికిం జెప్పడు శంఖచక్ర యుగమున్ చేదోయి సంధింపడు!", "spoken_text": "అప్పుడు శ్రీహరి మహాలక్ష్మికి కూడా చెప్పకుండా, శంఖచక్రాలను చేతిలోకి తీసుకోకుండా, గరుత్మంతుని కూడా సిద్ధం చేయకుండా భక్తుని రక్షించాలనే త్వరతో వైకుంఠం నుండి పరుగెత్తి బయలుదేరాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, majestic golden Garuda soaring rapidly through sunlit celestial clouds trailed by divine golden radiance, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B13", "index": 13, "act": "Act 4: Divine Rescue & Sudarshana Chakra", "act_local": "శ్రీహరి ఆగమనం మరియు సుదర్శన చక్ర విమోచనం", "camera_motion": "push_in_soft", "on_screen_callout_local": "ఆకాశంలో వెలిగిన శంఖ చక్ర గదా పద్మధారి", "spoken_text": "స్వామి వేగాన్ని చూసి శంఖచక్రాలు, గరుత్మంతుడు, మహాలక్ష్మి స్వయంగా ఆయన వెనుకే పరుగెత్తి వచ్చారు. క్షణంలో త్రికూట సరోవర గగనతలంపై చతుర్భుజ శ్రీమన్నారాయణుడు ప్రత్యక్షమయ్యాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, radiant Lord Maha Vishnu in yellow silk pitambara adorned with Vaijayanti garland appearing in golden sky above lotus lake, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B14", "index": 14, "act": "Act 4: Divine Rescue & Sudarshana Chakra", "act_local": "శ్రీహరి ఆగమనం మరియు సుదర్శన చక్ర విమోచనం", "camera_motion": "pan_lr", "on_screen_callout_local": "సుదర్శన చక్రంతో మకరికి శాప విమోచనం", "spoken_text": "శ్రీహరి తన సుదర్శన చక్రాన్ని ప్రయోగించి మొసలి బారి నుండి గజేంద్రుడిని విడిపించాడు. ఆ మొసలి కూడా పూర్వజన్మలో దేవలుని శాపం పొందిన హూహూ అనే గంధర్వుడై శాప విమోచనం పొందాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, spinning golden Sudarshana Chakra radiating warm celestial light beams over peaceful lotus lake waters, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B15", "index": 15, "act": "Act 4: Divine Rescue & Sudarshana Chakra", "act_local": "శ్రీహరి ఆగమనం మరియు సుదర్శన చక్ర విమోచనం", "camera_motion": "push_in_soft", "on_screen_callout_local": "గజరాజు గాయాలను నిమిరిన కరుణామయుడు", "spoken_text": "భగవంతుడు స్వయంగా తన చల్లని హస్తాలతో గజేంద్రుని గాయాలను నిమిరి ఊరడించగా, గజరాజు ఆ బంగారు కమలాన్ని స్వామి శ్రీపాదాలకు సమర్పించి సాష్టాంగ నమస్కారం చేశాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, peaceful elephant bowing gently at golden lakeside shore surrounded by floating lotus blossoms and warm morning sunbeams, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B16", "index": 16, "act": "Act 4: Divine Rescue & Sudarshana Chakra", "act_local": "శ్రీహరి ఆగమనం మరియు సుదర్శన చక్ర విమోచనం", "camera_motion": "pan_lr", "on_screen_callout_local": "సారూప్య ముక్తిని పొందిన గజేంద్రుడు", "spoken_text": "నిష్కళంకమైన శరణాగతికి మెచ్చిన శ్రీమహావిష్ణువు గజేంద్రునికి తనతో సమానమైన చతుర్భుజ సారూప్య మోక్షాన్ని ప్రసాదించి వైకుంఠానికి తీసుకువెళ్లాడు.", "gflow_prompt": "Widescreen cinema still, photorealistic Indian epic sacred realism, ARRI Alexa lens, golden pathway of light ascending from tranquil forest lake toward radiant morning heavens, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B17", "index": 17, "act": "Act 5: Spiritual Meaning for Daily Life", "act_local": "మన జీవితంలో గజేంద్ర మోక్షం నేర్పే అంతరార్థం", "camera_motion": "push_in_soft", "on_screen_callout_local": "సంసార సరోవరం మరియు మోహమనే మొసలి", "spoken_text": "ఆధ్యాత్మికంగా చూస్తే ఆ సరోవరమే సంసారం, మొసలి మనల్ని బంధించే కామక్రోధ మోహాలు, మరియు గజేంద్రుడు దేహాభిమానంతో జీవించే మానవ ఆత్మకు ప్రతీక.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, peaceful Vaishnava temple mandapam with brass Garuda deepam and tulsi garland in soft golden morning light, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B18", "index": 18, "act": "Act 5: Spiritual Meaning for Daily Life", "act_local": "మన జీవితంలో గజేంద్ర మోక్షం నేర్పే అంతరార్థం", "camera_motion": "pan_lr", "on_screen_callout_local": "ప్రయత్నం + అహంకార రహిత శరణాగతి", "spoken_text": "జీవితంలో మన వంతు ధర్మబద్ధమైన కృషి చేస్తూనే, నేను నా బలం అనే అహంకారాన్ని విడిచి భగవంతునిపై సంపూర్ణ విశ్వాసం ఉంచినప్పుడే ఎంతటి కష్టమైనా తొలగిపోతుంది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, devotee hands folded in serene prayer holding fresh lotus flower before glowing temple sanctum oil lamps, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B19", "index": 19, "act": "Act 5: Spiritual Meaning for Daily Life", "act_local": "మన జీవితంలో గజేంద్ర మోక్షం నేర్పే అంతరార్థం", "camera_motion": "push_in_soft", "on_screen_callout_local": "ప్రభాత గజేంద్ర మోక్ష పారాయణ ఫలం", "spoken_text": "ఉదయాన్నే గజేంద్ర మోక్ష ఘట్టాన్ని స్మరించే వారికి దుఃఖాలు, భయాలు తొలగి మనసుకు అచంచలమైన ధైర్యం, శాంతి లభిస్తాయని భాగవత పురాణం చెబుతోంది.", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, tranquil sunrise over sacred temple pushkarini tank reflecting golden vimana and lotus blooms, zero text, zero watermarks, zero UI buttons."},
        {"beat_id": "B20", "index": 20, "act": "Act 5: Spiritual Meaning for Daily Life", "act_local": "మన జీవితంలో గజేంద్ర మోక్షం నేర్పే అంతరార్థం", "camera_motion": "pan_lr", "on_screen_callout_local": "ధన్యవాదాలు • ఓం నమో భగవతే వాసుదేవాయ!", "spoken_text": "భక్త రక్షకుడైన శ్రీమన్నారాయణుని అపార కరుణ మీ కుటుంబంపై ఎల్లప్పుడూ నిలిచి ఉండాలని కోరుకుంటూ, మీ అమూల్యమైన సమయానికి హృదయపూర్వక ధన్యవాదాలు. ఓం నమో భగవతే వాసుదేవాయ!", "gflow_prompt": "Widescreen cinema still, photorealistic South Indian sacred realism, ARRI Alexa lens, serene night view of rows of glowing clay ghee lamps illuminating sacred temple courtyard under starry sky, zero text, zero watermarks, zero UI buttons."},
    ],
}

DK01_META_TE: dict[str, Any] = {
    "channel": "@gurukuladesham",
    "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
    "language": "te",
    "defaultLanguage": "te",
    "defaultAudioLanguage": "te",
    "categoryId": "27",
    "playlist_title": "ధర్మ నీతి కథలు | పురాణ మరియు ఉపనిషత్తు జీవన ధర్మం",
    "pill_badge": "ధర్మ నీతి కథలు",
    "poster_headline": "గజేంద్ర మోక్షం",
    "title": "గజేంద్ర మోక్షం | సిరికిం జెప్పడు! భక్తుని పిలుపుకు వైకుంఠం నుండి పరుగెత్తిన శ్రీహరి కథ!",
    "description": "బమ్మెర పోతన శ్రీమద్భాగవతంలోని అమర ఘట్టమైన గజేంద్ర మోక్షం కథ మరియు మన నిత్య జీవితానికి అది నేర్పే సంపూర్ణ శరణాగతి రహస్యం. వేయి సంవత్సరాల పోరాటం తర్వాత అహంకారాన్ని వీడి బంగారు కమలంతో పిలిచిన గజరాజు కోసం శ్రీమహావిష్ణువు వైకుంఠం నుండి ఎలా పరుగెత్తి వచ్చాడో ఈ అధ్యాయంలో తెలుసుకుందాం.\n\nఅధ్యాయాల వివరాలు (Chapters)\n00:00 ప్రారంభం • పోతన భాగవతం ధర్మ కథ\n00:11 త్రికూట పర్వత సరోవరం మరియు ఇంద్రద్యుమ్న మహారాజు వృత్తాంతం\n01:22 వేయి ఏళ్ల పోరాటం మరియు స్వంత బల గర్వం తొలగిన వేళ\n02:38 నీవే తప్ప నితఃపరంబెరుగ అన్న గజేంద్రుని శరణాగతి\n03:54 సిరికిం జెప్పడు • సుదర్శన చక్రంతో శ్రీహరి రక్షణ\n05:10 గజేంద్ర మోక్షం ఆధ్యాత్మిక అంతరార్థం మరియు జీవన ధర్మం\n\n#GajendraMoksham #PothanaBhagavatam #TeluguDevotional #DharmaKathaTelugu #MahaVishnu #BhagavatamStories #SanatanaDharma #GurukulaDesham #MoralStoriesTelugu #Saranagati",
    "tags": [
        "గజేంద్ర మోక్షం కథ తెలుగు",
        "పోతన భాగవతం గజేంద్ర మోక్షం",
        "Gajendra Moksham Story in Telugu",
        "సిరికిం జెప్పడు పద్యం భావం",
        "లావొక్కింతయు లేదు",
        "ధర్మ నీతి కథలు",
        "భాగవత పురాణ కథలు",
        "శ్రీమహావిష్ణువు భక్త రక్షణ",
        "Gurukula Desham",
        "Telugu Purana Kathalu"
    ],
}


STAGED_BUNDLES = [
    ("GurukulaDesh_Hindi", "Temple_History", "Ep02_Somnath", EP02_SOMNATH_HI, EP02_META_HI),
    ("GurukulaDesham_Telugu", "Temple_History", "Ep02_Srisailam", EP02_SRISAILAM_TE, EP02_META_TE),
    ("GurukulaDesh_Hindi", "Dharma_Katha", "Ep01_Nachiketa", DK01_NACHIKETA_HI, DK01_META_HI),
    ("GurukulaDesham_Telugu", "Dharma_Katha", "Ep01_GajendraMoksham", DK01_GAJENDRA_TE, DK01_META_TE),
]


def stage_all(work_root: Path) -> list[dict[str, Any]]:
    CATALOG_OUT_DIR.mkdir(parents=True, exist_ok=True)
    roadmap_path = CATALOG_OUT_DIR / "regional_4series_roadmap.json"
    roadmap_path.write_text(json.dumps(REGIONAL_SERIES_ROADMAP, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[Catalog] Saved 4-series Hindi & Telugu master roadmap -> {roadmap_path}", flush=True)

    staged_records: list[dict[str, Any]] = []
    for ch_folder, series_folder, ep_folder, manifest, yt_meta in STAGED_BUNDLES:
        ep_dir = work_root / ch_folder / series_folder / ep_folder
        ep_dir.mkdir(parents=True, exist_ok=True)
        lang = manifest["language_code"]
        m_path = ep_dir / f"manifest_{lang}.json"
        meta_path = ep_dir / f"{manifest['episode_id']}_youtube_metadata.json"
        m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        meta_path.write_text(json.dumps(yt_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        rec = {
            "episode_id": manifest["episode_id"],
            "channel": manifest["channel"],
            "language_code": lang,
            "series_key": manifest["series_key"],
            "ep_dir": str(ep_dir),
            "manifest_path": str(m_path),
            "meta_path": str(meta_path),
            "drive_folder": f"gdrive:GuruKulaDesam/Regional_Channels/{ch_folder}/{series_folder}/{ep_folder}",
            "master_mp4_name": f"{manifest['episode_id']}_V4_Master.mp4",
            "thumb_jpg_name": f"{manifest['episode_id']}_Thumbnail_v2.jpg",
        }
        staged_records.append(rec)
        print(f"  [Staged] {rec['episode_id']} -> {ep_dir}", flush=True)

    # Merge 108-Temple 6-Deity Master Catalog (Ep 03..108 interleaved HI/TE)
    cat_108_path = CATALOG_OUT_DIR / "regional_108_temples_6deities_catalog.json"
    if cat_108_path.exists():
        c108 = json.loads(cat_108_path.read_text(encoding="utf-8"))
        seen_ids = {r["episode_id"] for r in staged_records}
        hi_list = c108.get("hindi_108", [])
        te_list = c108.get("telugu_108", [])
        for idx in range(max(len(hi_list), len(te_list))):
            for lst in (hi_list, te_list):
                if idx < len(lst):
                    item = lst[idx]
                    if item["episode_id"] not in seen_ids:
                        staged_records.append(item)
                        seen_ids.add(item["episode_id"])

    queue_path = CATALOG_OUT_DIR / "regional_episodes_queue.json"
    queue_path.write_text(json.dumps({"episodes": staged_records}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[Queue] Saved active build queue ({len(staged_records)} episodes) -> {queue_path}", flush=True)
    return staged_records


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-root", default="/home/shishyan/GuruKulaDesam_Local/regional_pilots")
    args = ap.parse_args()
    stage_all(Path(args.work_root))


if __name__ == "__main__":
    main()

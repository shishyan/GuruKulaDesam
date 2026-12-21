#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
108-Temple 6-Deity Master Catalog & Batch Manifest Generator
============================================================
Builds & stages 108 localized temples for `@gurukuladesh` (Hindi) and 108 localized
temples for `@gurukuladesham` (Telugu), split across 6 classical deities in natural
non-equal proportions, organized into 18 batches of 6 temples per channel:

  Hindi (`@gurukuladesh` — 108 temples):
    - shiva (32), vishnu (28), shakti (22), ganesha (10), hanuman_skanda (10), surya_brahma_navagraha (6)
  Telugu (`@gurukuladesham` — 108 temples):
    - shiva (30), vishnu (32), shakti (22), ganesha (9), hanuman_skanda (9), surya_brahma_navagraha (6)
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
CATALOG_DIR = REPO_ROOT / "data" / "regional_channels"
DEFAULT_WORK_ROOT = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots")

FORBIDDEN_CTA = (
    "subscribe", "like", "share", "bell", "comment",
    "सब्स्क्राइब", "सब्सक्राइब", "लाइक", "शेयर", "बेल आइकन", "कमेंट",
    "సబ్‌స్క్రైబ్", "సబ్స్క్రైబ్", "లైక్", "షేర్", "బెల్ ఐకాన్", "కామెంట్",
    "சப்ஸ்கிரைப்",
)

DEITY_META = {
    "hi": {
        "shiva": {
            "label": "भगवान शिव",
            "playlist": "मंदिर इतिहास और रहस्य • भगवान शिव एवं ज्योतिर्लिंग",
            "blessing": "हर हर महादेव! • ॐ नमः शिवाय!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Hindi.wav",
            "tag": "LordShiva",
        },
        "vishnu": {
            "label": "भगवान विष्णु, श्रीराम एवं श्रीकृष्ण",
            "playlist": "मंदिर इतिहास और रहस्य • श्री विष्णु, राम एवं कृष्ण धाम",
            "blessing": "ॐ नमो भगवते वासुदेवाय! • जय श्री राम!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "LordVishnu",
        },
        "shakti": {
            "label": "आदिशक्ति देवी माता",
            "playlist": "मंदिर इतिहास और रहस्य • आदिशक्ति पीठ एवं देवी मंदिर",
            "blessing": "जय माता दी! • सर्वमंगल मांगल्ये!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "ShaktiPeeth",
        },
        "ganesha": {
            "label": "भगवान श्री गणेश",
            "playlist": "मंदिर इतिहास और रहस्य • अष्टविनायक एवं श्री गणेश धाम",
            "blessing": "गणपति बप्पा मोरया! • ॐ गं गणपतये नमः!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "LordGanesha",
        },
        "hanuman_skanda": {
            "label": "श्री हनुमान एवं भगवान कार्तिकेय",
            "playlist": "मंदिर इतिहास और रहस्य • संकटमोचन हनुमान एवं कार्तिकेय धाम",
            "blessing": "जय बजरंगबली! • ॐ शरवणभवाय नमः!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "HanumanKartikeya",
        },
        "surya_brahma_navagraha": {
            "label": "भगवान सूर्य, ब्रह्मा एवं नवग्रह",
            "playlist": "मंदिर इतिहास और रहस्य • सूर्य, ब्रह्मा एवं नवग्रह तीर्थ",
            "blessing": "ॐ घृणि सूर्याय नमः! • नमो ब्रह्मण्य देवाय!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "SuryaNavagraha",
        },
    },
    "te": {
        "shiva": {
            "label": "పరమశివుడు",
            "playlist": "క్షేత్ర చరిత్ర మరియు రహస్యాలు • పరమశివ మరియు జ్యోతిర్లింగ క్షేత్రాలు",
            "blessing": "ఓం నమః శివాయ! • హర హర మహాదేవ!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Telugu.wav",
            "tag": "LordShiva",
        },
        "vishnu": {
            "label": "శ్రీ మహావిష్ణువు, శ్రీరాముడు & నరసింహ స్వామి",
            "playlist": "క్షేత్ర చరిత్ర మరియు రహస్యాలు • శ్రీ మహావిష్ణువు, రామ & నరసింహ క్షేత్రాలు",
            "blessing": "ఓం నమో వేంకటేశాయ! • ఓం నమో నారాయణాయ!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "LordVishnu",
        },
        "shakti": {
            "label": "ఆదిశక్తి అమ్మవారు",
            "playlist": "క్షేత్ర చరిత్ర మరియు రహస్యాలు • అమ్మవారి శక్తిపీఠాలు",
            "blessing": "శ్రీ మాత్రే నమః! • జై దుర్గా భవానీ!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "ShaktiPeetham",
        },
        "ganesha": {
            "label": "శ్రీ వినాయకుడు",
            "playlist": "క్షేత్ర చరిత్ర మరియు రహస్యాలు • స్వయంభూ వినాయక క్షేత్రాలు",
            "blessing": "ఓం శ్రీ మహాగణాధిపతయే నమః!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "LordGanesha",
        },
        "hanuman_skanda": {
            "label": "శ్రీ సుబ్రహ్మణ్య స్వామి & ఆంజనేయ స్వామి",
            "playlist": "క్షేత్ర చరిత్ర మరియు రహస్యాలు • సుబ్రహ్మణ్య & ఆంజనేయ క్షేత్రాలు",
            "blessing": "ఓం శ్రీ సుబ్రహ్మణ్యాయ నమః! • జై హనుమాన్!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "SubrahmanyaHanuman",
        },
        "surya_brahma_navagraha": {
            "label": "శ్రీ సూర్యనారాయణ స్వామి & నవగ్రహాలు",
            "playlist": "క్షేత్ర చరిత్ర మరియు రహస్యాలు • సూర్య మరియు నవగ్రహ క్షేత్రాలు",
            "blessing": "ఓం సూర్యనారాయణాయ నమః!",
            "outro_wav": "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav",
            "tag": "SuryaNavagraha",
        },
    },
}

# Tuple schema: (deity_key, slug, place_local, state_local, en_name, wiki_title, hook_local)
HINDI_108_TEMPLES: list[tuple[str, str, str, str, str, str, str]] = [
    # --- SHIVA (32) ---
    ("shiva", "kashi_vishwanath", "काशी विश्वनाथ", "वाराणसी, उत्तर प्रदेश", "Kashi Vishwanath Temple, Varanasi", "Kashi Vishwanath Temple", "शिव के त्रिशूल पर बसी काशी, ज्ञानवापी कूप और स्वर्ण शिखर का रहस्य!"),
    ("shiva", "somnath_jyotirlinga", "सोमनाथ ज्योतिर्लिंग", "प्रभास पाटन, गुजरात", "Somnath Jyotirlinga Temple, Gujarat", "Somnath temple", "प्रथम ज्योतिर्लिंग सोमनाथ, बाण स्तंभ का समुद्री रहस्य और अटूट पुनर्निर्माण गाथा!"),
    ("shiva", "bateshwar_morena", "बटेश्वर शिव मंदिर समूह", "मुरैना, मध्य प्रदेश", "Bateshwar Hindu Temples, Morena", "Bateshwar Hindu temples, Madhya Pradesh", "चंबल की घाटी में प्रतिहार कालीन दो सौ पुनर्जीवित प्राचीन शिव और विष्णु मंदिर!"),
    ("shiva", "kakanmath_sihoniya", "ककनमठ शिव मंदिर सिहोनिया", "मुरैना, मध्य प्रदेश", "Kakanmath Temple, Sihoniya", "Kakanmath", "बिना चूने या गारे के एक के ऊपर एक रखे पत्थरों से एक हजार वर्ष से अडिग खड़ा कच्छपघात मंदिर!"),
    ("shiva", "masrur_rockcut_kangra", "मसरूर एकाश्म पाषाण मंदिर", "कांगड़ा, हिमाचल प्रदेश", "Masrur Rock Cut Temple, Himachal Pradesh", "Masrur Temples", "आठवीं शताब्दी में एक ही विशाल पर्वत चट्टान को तराशकर बनाया गया हिमालय का अनूठा नागर मंदिर!"),
    ("shiva", "udayeshvara_vidisha", "उदयेश्वर महादेव मंदिर उदयपुर", "विदिशा, मध्य प्रदेश", "Udayeshvara Temple, Udaipur MP", "Udayeshvara Temple", "परमार राजा उदयादित्य द्वारा निर्मित और सूर्य की किरणों से गर्भगृह को आलोकित करने वाला अद्भुत मंदिर!"),
    ("shiva", "bhojeshwar_bhojpur", "भोजेश्वर महादेव", "भोजपुर, मध्य प्रदेश", "Bhojeshwar Temple, Bhojpur", "Bhojeshwar Temple", "परमार राजा भोज द्वारा निर्मित अठारह फीट ऊँचा एकल पत्थर का विशालतम शिवलिंग!"),
    ("shiva", "dhamnar_rockcut_mandsaur", "धमनार धर्मनाथ गुफा मंदिर", "मंदसौर, मध्य प्रदेश", "Dharmanatha Temple, Dhamnar", "Dhamnar Caves", "पहाड़ के ऊपर से नीचे की ओर गहरी खाई खोदकर तराशा गया आठवीं शताब्दी का एकाश्म शिव मंदिर!"),
    ("shiva", "baroli_chambal_temples", "बाड़ौली घटेश्वर मंदिर समूह", "रावतभाटा, राजस्थान", "Baroli Temples, Rajasthan", "Baroli Temples", "चंबल नदी के तट पर नौवीं शताब्दी की प्रतिहार शिल्पकला और शेषशायी मूर्तियों का अद्भुत समूह!"),
    ("shiva", "kiradu_someshwara_barmer", "किराडू सोमेश्वर मंदिर", "बाड़मेर, राजस्थान", "Kiradu Temples, Barmer", "Kiradu temples", "थार मरुस्थल के बीच ग्यारहवीं शताब्दी का सोलंकी शिल्प चमत्कार जिसे राजस्थान का खजुराहो कहा जाता है!"),
    ("shiva", "harshnath_sikar", "हर्षनाथ महादेव पहाड़ी मंदिर", "सीकर, राजस्थान", "Harshnath Temple, Sikar", "Harshnath Temple", "अरावली की चोटी पर नौ सौ तिहत्तर ईस्वी के चौहान शिलालेखों से सजी प्राचीन शिव स्थली!"),
    ("shiva", "gop_temple_jamnagar", "गोप मैत्रक शिव मंदिर", "जामनगर, गुजरात", "Gop Temple, Gujarat", "Gop temple", "छठी शताब्दी के मैत्रक काल का गुजरात का सबसे प्राचीन जीवित पाषाण और सीढ़ीदार पिरामिड मंदिर!"),
    ("shiva", "polo_forest_temples", "पोलो वन शरणेश्वर मंदिर", "साबरकांठा, गुजरात", "Polo Forest Ancient Temples", "Polo Forest", "घने जंगल की घाटी में छिपे दसवीं से पंद्रहवीं शताब्दी के प्राचीन शिव और जैन पाषाण मंदिर!"),
    ("shiva", "lakhamandal_dehradun", "लाखामंडल महादेव मंदिर", "देहरादून, उत्तराखंड", "Lakhamandal Temple, Uttarakhand", "Lakhamandal", "छठी शताब्दी के राजकुमारी ईश्वरा शिलालेख और दर्पण जैसे चमकते ग्रेफाइट शिवलिंग का रहस्य!"),
    ("shiva", "tala_devarani_jethani", "देवरानी जेठानी मंदिर ताला", "बिलासपुर, छत्तीसगढ़", "Devrani Jethani Temple, Tala", "Tala, Chhattisgarh", "छठी शताब्दी की शरभपुरीय वास्तुकला और रहस्यमय अद्वितीय रुद्र शिव प्रतिमा का पुरातात्विक चमत्कार!"),
    ("shiva", "bhoramdeo_kawardha", "भोरमदेव नागवंशी मंदिर", "कबीरधाम, छत्तीसगढ़", "Bhoramdeo Temple, Chhattisgarh", "Bhoramdeo Temple", "मैकल पर्वत की वादियों में ग्यारहवीं शताब्दी के फणि नागवंशी राजाओं का अद्भुत पाषाण शिव मंदिर!"),
    ("shiva", "kopeshwar_khidrapur", "कोपेश्वर महादेव खिद्रापुर", "कोल्हापुर, महाराष्ट्र", "Kopeshwar Temple, Khidrapur", "Kopeshwar Temple", "बिना नंदी के खुला आकाश स्वर्गमंडप और कृष्णा तट पर बारहवीं शताब्दी का शिलाहार-यादव चमत्कार!"),
    ("shiva", "ambarnath_shilahara", "अंबरनाथ शिव मंदिर", "ठाणे, महाराष्ट्र", "Ambarnath Temple, Maharashtra", "Ambarnath Temple", "सन् एक हजार साठ में शिलाहार राजाओं द्वारा निर्मित भूमिज शैली का प्राचीन पाषाण मंदिर!"),
    ("shiva", "bajaura_basheshwar_kullu", "बजौरा बशेश्वर महादेव", "कुल्लू, हिमाचल प्रदेश", "Basheshwar Mahadev Temple, Bajaura", "Bajaura", "ब्यास नदी के किनारे नौवीं शताब्दी की अद्भुत नक्काशीदार पाषाण शिखर वास्तुकला!"),
    ("shiva", "jageshwar_dham_almora", "जागेश्वर धाम", "अल्मोड़ा, उत्तराखंड", "Jageshwar Temples, Almora", "Jageshwar", "देवदार के घने जंगलों में स्थित सवा सौ प्राचीन पाषाण शिव मंदिरों का अद्भुत समूह!"),
    ("shiva", "baijnath_himachal", "बैजनाथ शिव मंदिर", "कांगड़ा, हिमाचल प्रदेश", "Baijnath Temple, Himachal Pradesh", "Baijnath Temple, Himachal Pradesh", "धौलाधार पर्वत की गोद में आठ सौ वर्ष प्राचीन नागर शैली का अद्भुत वैद्यनाथ धाम!"),
    ("shiva", "parasurameswara_odisha", "परशुरामेश्वर मंदिर भुवनेश्वर", "भुवनेश्वर, ओडिशा", "Parasurameswara Temple", "Parasurameswara Temple", "सातवीं शताब्दी के शैलौद्भव काल का भुवनेश्वर का सबसे प्राचीन जीवित कलिंग शिव मंदिर!"),
    ("shiva", "mukteshvara_odisha", "मुक्तेश्वर तोरण मंदिर", "भुवनेश्वर, ओडिशा", "Mukteshvara Temple, Bhubaneswar", "Mukteshvara Temple, Bhubaneswar", "दसवीं शताब्दी के भव्य पाषाण तोरण द्वार और अद्भुत शिल्प के लिए प्रसिद्ध कलिंग रत्न!"),
    ("shiva", "kailasa_ellora", "कैलाश गुफा मंदिर एलोरा", "छत्रपति संभाजीनगर, महाराष्ट्र", "Kailasa Temple, Ellora", "Kailasa temple, Ellora", "एक ही विशाल चट्टान को ऊपर से नीचे तराशकर बनाया गया विश्व का सबसे बड़ा एकाश्म मंदिर!"),
    ("shiva", "tungnath_panchkedar", "तुंगनाथ महादेव", "रुद्रप्रयाग, उत्तराखंड", "Tungnath Temple, Uttarakhand", "Tungnath", "विश्व का सबसे ऊँचा शिव मंदिर जहाँ भगवान शिव की भुजाओं की पूजा होती है!"),
    ("shiva", "rudranath_panchkedar", "रुद्रनाथ महादेव", "चमोली, उत्तराखंड", "Rudranath Temple, Uttarakhand", "Rudranath", "जहाँ शिव के नीलकंठ मुख की पूजा होती है, पंच केदार का दुर्गम हिमालयी तीर्थ!"),
    ("shiva", "madhyamaheshwar_kedar", "मद्महेश्वर महादेव", "रुद्रप्रयाग, उत्तराखंड", "Madhyamaheshwar Temple, Uttarakhand", "Madhyamaheshwar", "हिमालय की हरी वादियों में शिव के नाभि रूप की अद्भुत पाषाण आराधना!"),
    ("shiva", "kalpeshwar_kedar", "कल्पेश्वर महादेव", "चमोली, उत्तराखंड", "Kalpeshwar Temple, Uttarakhand", "Kalpeshwar", "वर्ष भर खुला रहने वाला पंच केदार मंदिर जहाँ महादेव की जटाओं के दर्शन होते हैं!"),
    ("shiva", "bijli_mahadev_kullu", "बिजली महादेव", "कुल्लू, हिमाचल प्रदेश", "Bijli Mahadev Temple, Kullu", "Bijli Mahadev", "हर बारह वर्ष में आकाशीय बिजली गिरने से खंडित होने वाला और मक्खन से जुड़ने वाला शिवलिंग!"),
    ("shiva", "eklingji_udaipur", "एकलिंगजी महादेव", "उदयपुर, राजस्थान", "Eklingji Temple, Udaipur", "Eklingji", "मेवाड़ के महाराणाओं के आराध्य देव चौमुखी काले संगमरमर वाले एकलिंगजी महादेव!"),
    ("shiva", "koteshwar_kutch", "कोटेश्वर महादेव", "कच्छ, गुजरात", "Koteshwar Temple, Kutch", "Koteshwar", "भारत की पश्चिमी सीमा पर अरब सागर के किनारे रावण द्वारा प्राप्त कोटि लिंगों की कथा!"),
    ("shiva", "kedarnath_dham", "केदारनाथ धाम", "रुद्रप्रयाग, उत्तराखंड", "Kedarnath Temple, Uttarakhand", "Kedarnath Temple", "हिमालय में पांडवों की शिव भक्ति, भीमशिला चमत्कार और कत्यूरी पाषाण वास्तुकला!"),

    # --- VISHNU / RAMA / KRISHNA (28) ---
    ("vishnu", "deogarh_dashavatara", "दशावतार गुप्त मंदिर देवगढ़", "ललितपुर, उत्तर प्रदेश", "Dashavatara Temple, Deogarh", "Dashavatara Temple, Deogarh", "छठी शताब्दी का भारत का सबसे प्राचीन पंचायतन नागर शिखर और शेषशायी विष्णु शिल्प!"),
    ("vishnu", "bhitargaon_gupta_brick", "भीतरगाँव गुप्त ईंट मंदिर", "कानपुर, उत्तर प्रदेश", "Bhitargaon Temple, Kanpur", "Bhitargaon", "पाँचवीं शताब्दी के गुप्त साम्राज्य का भारत में सबसे प्राचीन जीवित पक्की ईंटों का मंदिर!"),
    ("vishnu", "eran_varaha_sagar", "एरण वराह एवं गरुड़ स्तंभ", "सागर, मध्य प्रदेश", "Eran Varaha Temple, Madhya Pradesh", "Eran", "पाँचवीं शताब्दी के बुद्धगुप्त स्तंभ और सैकड़ों ऋषियों से सुसज्जित ग्यारह फीट विशाल वराह मूर्ति!"),
    ("vishnu", "udayagiri_varaha_vidisha", "उदयगिरि गुफा वराह मंदिर", "विदिशा, मध्य प्रदेश", "Udayagiri Caves, Vidisha", "Udayagiri Caves", "सन् चार सौ एक के चंद्रगुप्त द्वितीय काल का भव्य शैलकृत वराह अवतार और खगोल विज्ञान स्थल!"),
    ("vishnu", "tigawa_gupta_temple", "तिगवा कंकाली विष्णु मंदिर", "कटनी, मध्य प्रदेश", "Tigawa Temple, Madhya Pradesh", "Tigawa", "पाँचवीं शताब्दी के प्रारंभिक गुप्त काल का गंगा-यमुना द्वारपाल युक्त चपटी छत वाला मंदिर!"),
    ("vishnu", "sirpur_lakshmana_brick", "सिरपुर लक्ष्मण ईंट मंदिर", "महासमुंद, छत्तीसगढ़", "Lakshmana Temple, Sirpur", "Lakshmana Temple, Sirpur", "सातवीं शताब्दी में रानी वासटा द्वारा निर्मित दक्षिण कोसल का सर्वाधिक अलंकृत लाल ईंट विष्णु मंदिर!"),
    ("vishnu", "rajim_rajiv_lochan", "राजीव लोचन मंदिर राजिम", "गरियाबंद, छत्तीसगढ़", "Rajiv Lochan Temple, Rajim", "Rajim", "महानदी संगम पर सातवीं शताब्दी के नल वंश का चार भुजाओं वाला काले पाषाण का विष्णु मंदिर!"),
    ("vishnu", "sas_bahu_gwalior", "सहस्रबाहु सास-बहू मंदिर", "ग्वालियर दुर्ग, मध्य प्रदेश", "Sas-Bahu Temple, Gwalior", "Sas-Bahu Temple, Gwalior", "ग्यारहवीं शताब्दी के कच्छपघात राजा महिपाल द्वारा निर्मित बिना केंद्रीय स्तंभ वाला बहुमंजिला विष्णु मंदिर!"),
    ("vishnu", "chaturbhuj_zero_gwalior", "चतुर्भुज शून्य शिलालेख मंदिर", "ग्वालियर दुर्ग, मध्य प्रदेश", "Chaturbhuj Temple, Gwalior", "Chaturbhuj Temple (Gwalior)", "आठ सौ पचहत्तर ईस्वी का चट्टान में खुदा मंदिर जहाँ विश्व में शून्य अंक का प्राचीनतम शिलालेख मिला!"),
    ("vishnu", "teli_ka_mandir_gwalior", "तेली का मंदिर ग्वालियर", "ग्वालियर दुर्ग, मध्य प्रदेश", "Teli ka Mandir, Gwalior", "Teli ka Mandir", "आठवीं शताब्दी में उत्तर और दक्षिण भारतीय वास्तुकला के संगम से बना सौ फीट ऊँचा गरुड़-विष्णु मंदिर!"),
    ("vishnu", "osian_harihara_jodhpur", "ओसियाँ हरिहर मंदिर समूह", "जोधपुर, राजस्थान", "Osian Temples, Jodhpur", "Osian, Rajasthan", "थार रेगिस्तान के प्राचीन व्यापार मार्ग पर आठवीं शताब्दी के प्रतिहार कालीन पंचायतन हरिहर मंदिर!"),
    ("vishnu", "abhaneri_harshat_mata", "आभानेरी हर्षत माता एवं चांद बावड़ी", "दौसा, राजस्थान", "Harshat Mata Temple, Abhaneri", "Abhaneri", "नौवीं शताब्दी के निकुंभ राजवंश की साढ़े तीन हजार सीढ़ियों वाली ज्यामितीय बावड़ी और मंदिर!"),
    ("vishnu", "bishnupur_terracotta", "बिष्णुपुर टेराकोटा कृष्ण मंदिर", "बांकुड़ा, पश्चिम बंगाल", "Bishnupur Terracotta Temples", "Bishnupur, Bankura", "सत्रहवीं शताब्दी के मल्ल राजाओं द्वारा पक्की मिट्टी की ईंटों पर उकेरी गई संपूर्ण रामायण-महाभारत!"),
    ("vishnu", "garhwa_fort_prayagraj", "गढ़वा दुर्ग गुप्त-चंदेल मंदिर", "प्रयागराज, उत्तर प्रदेश", "Garhwa Fort, Prayagraj", "Garhwa Fort", "जंगल में छिपा गुप्त और चंदेल कालीन दशावतार मूर्तियों का अद्भुत दुर्गीकृत पाषाण मंदिर!"),
    ("vishnu", "amarkantak_kalachuri", "अमरकंटक कलचुरी मंदिर समूह", "अनूपपुर, मध्य प्रदेश", "Amarkantak Kalachuri Temples", "Amarkantak", "नर्मदा के उद्गम पर ग्यारहवीं शताब्दी के राजा कर्णदेव का तीन गर्भगृहों वाला कलचुरी चमत्कार!"),
    ("vishnu", "rani_ki_vav_patan", "रानी की वाव भूमिगत विष्णु मंदिर", "पाटण, गुजरात", "Rani ki Vav, Patan", "Rani ki vav", "ग्यारहवीं शताब्दी में रानी उदयमती द्वारा निर्मित सात मंजिला उल्टे मंदिर के आकार की जल-विष्णु बावड़ी!"),
    ("vishnu", "ranipur_jharial_indralath", "इंद्रलाठ ईंट विष्णु मंदिर", "बलांगीर, ओडिशा", "Indralath Temple, Ranipur-Jharial", "Ranipur-Jharial", "सोमवंशी काल का ओडिशा का सबसे ऊँचा प्राचीन ईंट निर्मित वैष्णव मंदिर!"),
    ("vishnu", "nachna_kuthara_panna", "नचना कुठारा गुप्त मंदिर", "पन्ना, मध्य प्रदेश", "Nachna Hindu Temples, Panna", "Nachna Hindu temples", "पाँचवीं शताब्दी की गुप्त कालीन पत्थर की जालीदार खिड़कियाँ और चौमुखी मूर्ति कला!"),
    ("vishnu", "orchha_ram_raja", "राम राजा मंदिर ओरछा", "ओरछा, मध्य प्रदेश", "Ram Raja Temple, Orchha", "Ram Raja Temple", "भारत का एकमात्र मंदिर जहाँ भगवान श्रीराम को आज भी राजा के रूप में सशस्त्र सलामी दी जाती है!"),
    ("vishnu", "changu_narayan_nepal", "चांगु नारायण मंदिर", "भक्तपुर, नेपाल", "Changu Narayan Temple", "Changu Narayan", "पाँचवीं शताब्दी के लिच्छवि शिलालेखों से सजा हिमालय का प्राचीनतम विष्णु मंदिर!"),
    ("vishnu", "shamlaji_gujarat", "शामलाजी विष्णु मंदिर", "अरावली, गुजरात", "Shamlaji Temple, Gujarat", "Shamlaji", "मेषवो नदी तट पर ग्यारह सौ वर्ष प्राचीन गदाधर कृष्ण मंदिर और कार्तिक पूर्णिमा मेला!"),
    ("vishnu", "bet_dwarka", "बेट द्वारका धाम", "देवभूमि द्वारका, गुजरात", "Bet Dwarka Island Temple", "Bet Dwarka", "सुदामा जी की तंदुल भेंट और श्रीकृष्ण के प्राचीन राजमहल का समुद्र मध्य द्वीप!"),
    ("vishnu", "ananta_vasudeva_odisha", "अनंत वासुदेव मंदिर", "भुवनेश्वर, ओडिशा", "Ananta Vasudeva Temple, Bhubaneswar", "Ananta Vasudeva Temple", "शिव नगरी भुवनेश्वर के मध्य बलराम, सुभद्रा और श्रीकृष्ण का प्राचीन कलिंग वैष्णव मंदिर!"),
    ("vishnu", "udupi_krishna", "उडुपी श्रीकृष्ण मठ", "उडुपी, कर्नाटक", "Udupi Sri Krishna Matha", "Udupi Sri Krishna Matha", "भक्त कनकदास के लिए घूमकर पश्चिमाभिमुख हुए श्रीकृष्ण और नवरत्न खिड़की दर्शन!"),
    ("vishnu", "pandharpur_vitthal", "विठ्ठल रुक्मिणी पंढरपुर", "पंढरपुर, महाराष्ट्र", "Vithoba Temple, Pandharpur", "Vithoba Temple, Pandharpur", "भक्त पुंडलिक की मातृ-पितृ सेवा से ईंट पर खड़े भगवान श्रीकृष्ण और आषाढ़ी वारी!"),
    ("vishnu", "vishnupad_gaya", "विष्णुपद मंदिर गया जी", "गया, बिहार", "Vishnupad Temple, Gaya", "Vishnupad Temple, Gaya", "फल्गु नदी के तट पर भगवान विष्णु के चालीस सेंटीमीटर साक्षात चरण चिह्न और मोक्ष तीर्थ!"),
    ("vishnu", "naimisharanya_chakratirtha", "नैमिषारण्य चक्रतीर्थ", "सीतापुर, उत्तर प्रदेश", "Naimisharanya Chakratirtha", "Naimisharanya", "अट्ठासी हजार ऋषियों की तपस्थली जहाँ वेदव्यास जी ने अठारह पुराणों की रचना की!"),
    ("vishnu", "ayodhya_ram_mandir", "अयोध्या श्री राम जन्मभूमि", "अयोध्या, उत्तर प्रदेश", "Ram Mandir, Ayodhya", "Ram Mandir", "राम लला के मस्तक पर सूर्य तिलक विज्ञान, नागर वास्तुकला और सरयू तट का इतिहास!"),

    # --- SHAKTI (22) ---
    ("shakti", "mitaoli_chausath_yogini", "मितावली चौसठ योगिनी मंदिर", "मुरैना, मध्य प्रदेश", "Chausath Yogini Temple, Mitaoli", "Chausath Yogini Temple, Mitaoli", "पहाड़ी पर बना चौसठ योगिनी का रहस्यमय गोल तांत्रिक मंदिर जिससे प्रेरित हुई भारतीय संसद!"),
    ("shakti", "mundeshwari_devi_kaimur", "माँ मुंडेश्वरी प्राचीनतम मंदिर", "कैमूर, बिहार", "Mundeshwari Temple, Bihar", "Mundeshwari Temple", "दूसरी से चौथी शताब्दी का अष्टकोणीय पाषाण मंदिर जिसे भारत का सबसे प्राचीन जीवित हिंदू मंदिर माना जाता है!"),
    ("shakti", "hirapur_yogini_odisha", "हीरापुर चौसठ योगिनी पीठ", "भुवनेश्वर, ओडिशा", "Chausath Yogini Temple, Hirapur", "Chausath Yogini Temple, Hirapur", "नौवीं शताब्दी के भौमकर काल का बिना छत वाला गोलाकार काले क्लोराइट योगिनी मंदिर!"),
    ("shakti", "bhedaghat_yogini_jabalpur", "भेड़ाघाट चौसठ योगिनी मंदिर", "जबलपुर, मध्य प्रदेश", "Chausath Yogini Temple, Bhedaghat", "Chausath Yogini Temple, Jabalpur", "नर्मदा की संगमरमरी चट्टानों के ऊपर कलचुरी काल का इक्यासी नामित योगिनी मूर्तियों वाला गोलाकार मंदिर!"),
    ("shakti", "ranipur_jharial_yogini", "रानीपुर झरियाल योगिनी मंदिर", "बलांगीर, ओडिशा", "Chausath Yogini Temple, Ranipur-Jharial", "Ranipur-Jharial", "विशाल ग्रेनाइट चट्टान के ऊपर खुले आकाश में नृत्य करती चौसठ योगिनी और त्रिमुखी भैरव!"),
    ("shakti", "vaital_deula_chamunda", "वैताल देउल चामुंडा मंदिर", "भुवनेश्वर, ओडिशा", "Vaital Deula, Bhubaneswar", "Vaital Deula", "आठवीं शताब्दी की खाखरा शैली और अष्टभुजा कापालिनी चामुंडा का रहस्यमय तांत्रिक गर्भगृह!"),
    ("shakti", "jagat_ambika_udaipur", "जगत अंबिका माता मंदिर", "उदयपुर, राजस्थान", "Ambika Mata Temple, Jagat", "Ambika Mata Temple, Jagat", "मेवाड़ का खजुराहो कहलाने वाला सन् नौ सौ इकसठ का अद्भुत महिषासुरमर्दिनी पाषाण मंदिर!"),
    ("shakti", "dadhimati_mata_nagaur", "दधीमति माता गुप्तकालीन मंदिर", "नागौर, राजस्थान", "Dadhimati Mata Temple, Nagaur", "Dadhimati Mata Temple", "थार सीमा पर चौथी से सातवीं शताब्दी के बीच का भारत के प्राचीनतम देवी शिलालेख वाला मंदिर!"),
    ("shakti", "lakshana_devi_bharmaur", "लक्षणा देवी काष्ठ मंदिर भरमौर", "चंबा, हिमाचल प्रदेश", "Lakshana Devi Temple, Bharmour", "Bharmour", "सातवीं शताब्दी में राजा मेरुवर्मन और शिल्पी गुग्गा द्वारा देवदार की लकड़ी व अष्टधातु से बना मंदिर!"),
    ("shakti", "shakti_devi_chhatrari", "शक्ति देवी छतराड़ी मंदिर", "चंबा, हिमाचल प्रदेश", "Shakti Devi Temple, Chhatrari", "Chhatrari", "सातवीं शताब्दी की दुर्लभ हिमालयी काष्ठ नक्काशी और स्वर्ण आभा वाली शिवशक्ति पीतल प्रतिमा!"),
    ("shakti", "hatkoti_hateshwari", "हाटकोटी हाटेश्वरी माता", "शिमला, हिमाचल प्रदेश", "Hateshwari Temple, Hatkoti", "Hatkoti", "पब्बर नदी तट पर आठवीं शताब्दी के काष्ठ-पाषाण पगोडा शिखर और ताँबे के अद्भुत चरु पात्र!"),
    ("shakti", "mrikula_devi_lahaul", "मृकुला देवी उदयपुर लाहौल", "लाहौल-स्पीति, हिमाचल प्रदेश", "Mrikula Devi Temple, Udaipur", "Udaipur, Himachal Pradesh", "ग्यारहवीं शताब्दी के लाहौल हिमालय में देवदार की छत पर रामायण-महाभारत की सूक्ष्म काष्ठ नक्काशी!"),
    ("shakti", "maluti_terracotta_dumka", "मलूटी बहत्तर टेराकोटा मंदिर", "दुमका, झारखंड", "Maluti Temples, Jharkhand", "Maluti", "झारखंड के सीमांत गाँव में बाज बसंत राजवंश द्वारा निर्मित बहत्तर लाल मिट्टी के मौलिक्षा देवी मंदिर!"),
    ("shakti", "bhimadevi_pinjore", "भीमा देवी मंदिर पिंजौर", "पंचकूला, हरियाणा", "Bhima Devi Temple, Pinjore", "Bhima Devi Temple Site Museum", "नौवीं से ग्यारहवीं शताब्दी के बीच का उत्तर भारत का लुप्तप्राय प्रतिहार पंचायतन शक्ति परिसर!"),
    ("shakti", "sachiyay_mata_osian", "सच्चियाय माता ओसियाँ", "जोधपुर, राजस्थान", "Sachiya Mata Temple, Osian", "Sachiya Mata Temple", "आठवीं से बारहवीं शताब्दी की प्रतिहार और सोलंकी शिल्पकला का अद्भुत मरुस्थलीय शक्ति धाम!"),
    ("shakti", "danteshwari_bastar", "दंतेश्वरी शक्तिपीठ दंतेवाड़ा", "दंतेवाड़ा, छत्तीसगढ़", "Danteshwari Temple, Bastar", "Danteshwari Temple", "शंखिनी और डंकिनी नदियों के संगम पर चौदहवीं शताब्दी के काकतीय राजा अन्नमदेव द्वारा स्थापित पीठ!"),
    ("shakti", "mahamaya_ratanpur", "महामाया देवी रतनपुर", "बिलासपुर, छत्तीसगढ़", "Mahamaya Temple, Ratanpur", "Ratanpur, Chhattisgarh", "ग्यारहवीं शताब्दी के कलचुरी राजा रत्नदेव द्वारा निर्मित प्राचीन कोसल शक्तिपीठ!"),
    ("shakti", "kalimath_guptakashi", "कालीमठ सिद्धपीठ गुप्तकाशी", "रुद्रप्रयाग, उत्तराखंड", "Kalimath Temple, Uttarakhand", "Kalimath", "मंदाकिनी घाटी में बिना मूर्ति के केवल गुप्त कुंड और श्रीयंत्र पूजन वाला प्राचीन हिमालयी शक्तिपीठ!"),
    ("shakti", "tara_tarini_odisha", "तारा तारिणी कुमारी पर्वत पीठ", "गंजाम, ओडिशा", "Tara Tarini Temple, Odisha", "Tara Tarini Temple", "ऋषिकुल्या नदी तट की पूर्णागिरि पहाड़ी पर प्राचीन कलिंग नाविकों की आराध्य आदिशक्ति पीठ!"),
    ("shakti", "mahalakshmi_kolhapur", "अंबाबाई महालक्ष्मी कोल्हापुर", "कोल्हापुर, महाराष्ट्र", "Mahalakshmi Temple, Kolhapur", "Mahalakshmi Temple, Kolhapur", "किरणोत्सव में जब सूर्य की किरणें स्वयं माँ महालक्ष्मी के चरणों से मुख तक वंदना करती हैं!"),
    ("shakti", "pitambara_peeth_datia", "पीतांबरा पीठ दतिया", "दतिया, मध्य प्रदेश", "Pitambara Peeth, Datia", "Pitambara Peeth", "माँ बगलामुखी और धूमावती के अद्वितीय सिद्ध तंत्र पीठ एवं महाभारत कालीन वनखंडेश्वर महादेव!"),
    ("shakti", "kamakhya_devi_assam", "माँ कामाख्या शक्तिपीठ", "गुवाहाटी, असम", "Kamakhya Temple, Guwahati", "Kamakhya Temple", "नीलाचल पर्वत पर योनि पीठ, अंबुबाची महापर्व और तांत्रिक आध्यात्मिक शक्ति का केंद्र!"),

    # --- GANESHA (10) ---
    ("ganesha", "dholkal_bastar_ganesha", "ढोलकल पर्वत गणेश बस्तर", "दंतेवाड़ा, छत्तीसगढ़", "Dholkal Ganesha, Bastar", "Dantewada", "तीन हजार फीट ऊँचे बस्तर के घने जंगल शिखर पर एक हजार वर्ष पुरानी छिंदक नागवंशी गणेश प्रतिमा!"),
    ("ganesha", "unakoti_ganesha_tripura", "उनाकोटी शैलकृत गणेश त्रिपुरा", "उनाकोटी, त्रिपुरा", "Unakoti Rock Carvings, Tripura", "Unakoti", "सातवीं से नौवीं शताब्दी के बीच जंगल के झरनों की चट्टानों पर तराशे गए तीस फीट विशाल गणेश!"),
    ("ganesha", "chintaman_ganesh_ujjain", "चिंतामण गणेश परमार मंदिर", "उज्जैन, मध्य प्रदेश", "Chintaman Ganesh Temple, Ujjain", "Ujjain", "शिप्रा पार ग्यारहवीं शताब्दी के परमार कालीन नक्काशीदार स्तंभों में विराजमान तीन स्वयंभू गणपति!"),
    ("ganesha", "lenyadri_girijatmaj", "लेण्याद्री गिरिजात्मज गुफा", "जुन्नर, महाराष्ट्र", "Lenyadri Ganesha Cave Temple", "Lenyadri", "अठारह गुफाओं के बीच एक ही पहाड़ को काटकर बना माता पार्वती के बालक गणेश का मंदिर!"),
    ("ganesha", "trinetra_ganesh_ranthambore", "त्रिनेत्र गणेश रणथंभौर", "सवाई माधोपुर, राजस्थान", "Trinetra Ganesh Temple, Ranthambore", "Ranthambore Fort", "विश्व का एकमात्र तीन नेत्रों वाला गणेश मंदिर जहाँ आज भी निमंत्रण पत्र डाक से आते हैं!"),
    ("ganesha", "siddhatek_siddhivinayak", "सिद्धटेक सिद्धिविनायक", "अहिल्यानगर, महाराष्ट्र", "Siddhatek Siddhivinayak", "Siddhatek", "भीमा नदी तट पर जहाँ स्वयं भगवान विष्णु ने सिद्धि प्राप्त की थी, एकमात्र दाहिनी सूंड अष्टविनायक!"),
    ("ganesha", "morgaon_mayureshwar", "मोरगांव मयूरेश्वर अष्टविनायक", "पुणे, महाराष्ट्र", "Morgaon Ganesha Temple", "Morgaon Ganesha Temple", "मोर पर सवार होकर सिंधुरासुर का संहार करने वाले अष्टविनायक यात्रा के प्रथम गणपति!"),
    ("ganesha", "ranjangaon_mahaganapati", "रांजणगांव महागणपति", "पुणे, महाराष्ट्र", "Ranjangaon Ganpati", "Ranjangaon Ganpati", "त्रिपुरासुर वध से पूर्व भगवान शिव ने जिनकी आराधना की, वे दशभुजा महागणपति!"),
    ("ganesha", "ozar_vighneshwar", "ओझर विघ्नेश्वर अष्टविनायक", "पुणे, महाराष्ट्र", "Ozar Vighneshwar Temple", "Ozar", "विघ्नासुर का मान मर्दन कर स्वर्ण शिखर और दीपमाला से सुशोभित श्री विघ्नेश्वर!"),
    ("ganesha", "theur_chintamani", "थेऊर चिंतामणि गणपति", "पुणे, महाराष्ट्र", "Theur Chintamani Temple", "Chintamani Temple, Theur", "कपिल मुनि और इंद्र की चिंता दूर करने वाले तीन नदियों के संगम पर विराजित चिंतामणि!"),

    # --- HANUMAN & KARTIKEYA (10) ---
    ("hanuman_skanda", "pehowa_kartikeya_haryana", "पेहोवा प्राचीन कार्तिकेय मंदिर", "कुरुक्षेत्र, हरियाणा", "Kartikeya Temple, Pehowa", "Pehowa", "सरस्वती नदी के प्राचीन पृथूदक तीर्थ पर नौवीं शताब्दी के प्रतिहार शिलालेख वाला कार्तिकेय मंदिर!"),
    ("hanuman_skanda", "kartik_swami_rudraprayag", "कार्तिक स्वामी मंदिर हिमालय", "रुद्रप्रयाग, उत्तराखंड", "Kartik Swami Temple, Rudraprayag", "Rudraprayag", "क्रौंच पर्वत के तीन सौ साठ डिग्री हिमालयी शिखर पर उत्तर भारत का प्रसिद्ध भगवान कार्तिकेय मंदिर!"),
    ("hanuman_skanda", "khajuraho_922_hanuman", "खजुराहो प्राचीनतम हनुमान मंदिर", "छतरपुर, मध्य प्रदेश", "Khajuraho 922 CE Hanuman Temple", "Khajuraho Group of Monuments", "सन् नौ सौ बाईस के तिथि-अंकित शिलालेख वाली उत्तर भारत की प्राचीनतम विशाल हनुमान प्रतिमा!"),
    ("hanuman_skanda", "girjabandh_ratanpur_hanuman", "गिरिजाबंध नारी रूप हनुमान", "रतनपुर, छत्तीसगढ़", "Girjabandh Hanuman Temple, Ratanpur", "Ratanpur, Chhattisgarh", "कलचुरी राजा पृथ्वीदेव द्वारा स्थापित विश्व का एकमात्र देवी स्वरूप नारी वेश वाला हनुमान मंदिर!"),
    ("hanuman_skanda", "anjaneri_hanuman_nashik", "अंजनेरी पर्वत जन्मस्थल गुफा", "नाशिक, महाराष्ट्र", "Anjaneri Hill, Nashik", "Anjaneri", "सह्याद्री के चार हजार फीट ऊँचे पठार पर माता अंजनी और बाल हनुमान की प्राचीन गुफा स्थली!"),
    ("hanuman_skanda", "chitrakoot_hanuman_dhara", "हनुमान धारा पर्वत जलस्रोत", "चित्रकूट, मध्य प्रदेश", "Hanuman Dhara, Chitrakoot", "Chitrakoot, Madhya Pradesh", "ऊँची पहाड़ी की चट्टान से बिना किसी स्रोत के अनवरत बहती पवित्र जलधारा के मध्य हनुमान गुफा!"),
    ("hanuman_skanda", "bade_hanuman_prayagraj", "लेटे हुए बड़े हनुमान प्रयागराज", "प्रयागराज, उत्तर प्रदेश", "Bade Hanuman Ji Temple, Prayagraj", "Allahabad", "त्रिवेणी संगम पर विश्व की एकमात्र शयन मुद्रा में लेटी हुई बीस फीट विशाल हनुमान प्रतिमा!"),
    ("hanuman_skanda", "jakhu_hanuman_shimla", "जाखू हनुमान मंदिर शिमला", "शिमला, हिमाचल प्रदेश", "Jakhoo Temple, Shimla", "Jakhoo Temple", "संजीवनी बूटी लाते समय जहाँ श्री हनुमान ने याकु ऋषि के आश्रम में विश्राम किया था!"),
    ("hanuman_skanda", "salasar_balaji_rajasthan", "सालासर बालाजी धाम", "चूरू, राजस्थान", "Salasar Balaji Temple, Rajasthan", "Salasar Balaji", "दाढ़ी-मूंछ वाले एकमात्र चमत्कारिक श्री हनुमान जी और असोटा के किसान की भक्ति कथा!"),
    ("hanuman_skanda", "palani_murugan_hi", "पलनी दंडायुधपाणि कार्तिकेय", "पलनी, तमिलनाडु", "Palani Murugan Temple", "Palani Murugan temple", "नवपाषाण औषधीय धातु से निर्मित भगवान कार्तिकेय की अनूठी बाल संन्यासी प्रतिमा!"),

    # --- SURYA / BRAHMA / NAVAGRAHA (6) ---
    ("surya_brahma_navagraha", "katarmal_sun_almora", "कटारमल बड़ादित्य सूर्य मंदिर", "अल्मोड़ा, उत्तराखंड", "Katarmal Sun Temple, Almora", "Katarmal", "नौवीं शताब्दी के कत्यूरी काल का पैंतालीस मंदिरों वाला हिमालयी सूर्य मंदिर जहाँ विषुव किरणें पड़ती हैं!"),
    ("surya_brahma_navagraha", "martand_sun_kashmir", "मार्तंड सूर्य मंदिर", "अनंतनाग, जम्मू कश्मीर", "Martand Sun Temple, Kashmir", "Martand Sun Temple", "आठवीं शताब्दी में सम्राट ललितादित्य द्वारा निर्मित कश्मीर का भव्य पाषाण सूर्य मंदिर!"),
    ("surya_brahma_navagraha", "modhera_sun_temple", "मोढेरा सूर्य मंदिर", "मेहसाणा, गुजरात", "Modhera Sun Temple, Gujarat", "Modhera Sun Temple", "कर्क रेखा पर बना सोलंकी मंदिर जहाँ विषुव के दिन सूर्य की पहली किरण गर्भगृह में पड़ती है!"),
    ("surya_brahma_navagraha", "deo_surya_bihar", "देव सूर्य मंदिर औरंगाबाद", "औरंगाबाद, बिहार", "Deo Surya Mandir, Bihar", "Deo, Bihar", "भारत का एकमात्र पश्चिमाभिमुख प्राचीन सूर्य मंदिर और छठ महापर्व का ऐतिहासिक केंद्र!"),
    ("surya_brahma_navagraha", "khedbrahma_brahma_gujarat", "खेड़ब्रह्मा प्राचीन ब्रह्मा मंदिर", "साबरकांठा, गुजरात", "Khedbrahma Brahma Temple", "Khedbrahma", "अरावली की तलहटी में हरनावी नदी तट पर ग्यारहवीं शताब्दी का दुर्लभ चतुर्मुखी ब्रह्मा मंदिर!"),
    ("surya_brahma_navagraha", "konark_surya_mandir", "कोणार्क सूर्य मंदिर", "पुरी, ओडिशा", "Konark Sun Temple, Odisha", "Konark Sun Temple", "सूर्य के रथ के चौबीस विशाल पहिए जो आज भी बिना बिजली के सटीक समय बताते हैं!"),
]

TELUGU_108_TEMPLES: list[tuple[str, str, str, str, str, str, str]] = [
    # --- SHIVA (30) ---
    ("shiva", "srisailam_mallikarjuna", "శ్రీశైలం మల్లికార్జున స్వామి", "నంద్యాల, ఆంధ్రప్రదేశ్", "Mallikarjuna Temple, Srisailam", "Mallikarjuna Temple, Srisailam", "ద్వాదశ జ్యోతిర్లింగం & అష్టాదశ శక్తిపీఠం కలిసిన ఒకే ఒక దివ్య క్షేత్ర రహస్యం!"),
    ("shiva", "gudimallam_parasurameswara", "గుడిమల్లం పరశురామేశ్వర ఆలయం", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Gudimallam Parasurameswara Temple", "Gudimallam", "రెండు వేల రెండు వందల ఏళ్ల నాటి ప్రపంచంలోనే అత్యంత ప్రాచీన మానవ రూప శివలింగ విగ్రహం!"),
    ("shiva", "chaya_someswara_panagal", "ఛాయా సోమేశ్వర ఆలయం పానగల్", "నల్లగొండ, తెలంగాణ", "Chaya Someswara Temple, Nalgonda", "Chaya Someswara Temple", "రోజంతా కదలకుండా శివలింగంపై నిలిచి ఉండే శాశ్వత స్తంభం నీడ వెనుక ఉన్న పురాతన సైన్స్!"),
    ("shiva", "siddheshwaram_kurnool", "సిద్ధేశ్వరం సంగమేశ్వర ఆలయం", "నంద్యాల జిల్లా, ఆంధ్రప్రదేశ్", "Sangameswara Temple, Kurnool", "Sangameswaram", "కృష్ణ, తుంగభద్ర, వేణి సప్తనదుల సంగమంలో వేసవిలో మాత్రమే దర్శనమిచ్చే జలమయ శివాలయం!"),
    ("shiva", "bhairavakona_rockcut", "భైరవకోన గుహాలయాలు", "ప్రకాశం జిల్లా, ఆంధ్రప్రదేశ్", "Bhairavakona Cave Temples", "Bhairavakona", "నల్లమల లోయలో ఒకే కొండను తొలిచి ఎనిమిది గర్భాలయాలను నిర్మించిన పల్లవ రాతి అద్భుతం!"),
    ("shiva", "ghanpur_kota_gullu", "ఘన్‌పూర్ కోట గుళ్లు కాకతీయ క్షేత్రం", "ములుగు జిల్లా, తెలంగాణ", "Ghanpur Kota Gullu Temples", "Ghanpur, Mulugu", "అడవిలో దాగి ఉన్న ఇరవై రెండు కాకతీయ రాతి ఆలయాల అద్భుత శిల్పకళా నగరం!"),
    ("shiva", "hemavati_doddeswara", "హేమావతి దొడ్డేశ్వర స్వామి", "శ్రీ సత్యసాయి జిల్లా, ఆంధ్రప్రదేశ్", "Hemavati Doddeswara Temple", "Hemavati, Andhra Pradesh", "నొళంబ పల్లవ రాజుల రాజధాని హేమావతిలో సంగీత స్వరాలు పలికే స్తంభాలు మరియు ఏకశిలా నంది!"),
    ("shiva", "nagunur_400_temples", "నాగునూర్ నాలుగు వందల ఆలయాల లోయ", "కరీంనగర్, తెలంగాణ", "Nagunur Kakatiya Temples", "Nagunur", "కరీంనగర్ వద్ద ఒకే పట్టణంలో నాలుగు వందల కాకతీయ త్రికూట ఆలయాలు ఉన్న నిశ్శబ్ద చరిత్ర!"),
    ("shiva", "alampur_navabrahma", "అలంపూర్ నవబ్రహ్మ శివాలయాలు", "జోగుళాంబ గద్వాల, తెలంగాణ", "Navabrahma Temples, Alampur", "Alampur, Telangana", "తుంగభద్ర తీరాన బాదామి చాళుక్యులు నిర్మించిన తొమ్మిది అద్భుత పాషాణ శివాలయాల సముదాయం!"),
    ("shiva", "sri_mukhalingam_srikakulam", "శ్రీముఖలింగం మధుకేశ్వర స్వామి", "శ్రీకాకుళం, ఆంధ్రప్రదేశ్", "Srimukhalingam Temple, Srikakulam", "Srimukhalingam", "వంశధార నది తీరాన ఇప్ప చెట్టు కాండం ఆకారంలో వెలసిన ప్రాచీన కళింగ శివ క్షేత్రం!"),
    ("shiva", "bugga_ramalingeswara_tadipatri", "బుగ్గ రామలింగేశ్వర తాడిపత్రి", "అనంతపురం, ఆంధ్రప్రదేశ్", "Bugga Ramalingeswara Temple", "Bugga Ramalingeswara Temple", "గర్భాలయంలో శివలింగం కింద నిరంతరం ఉబికి వచ్చే సహజ జలధార మరియు విజయనగర శిల్పకళ!"),
    ("shiva", "jayati_twin_shiva_vizianagaram", "జయతి చాళుక్య జంట శివాలయాలు", "విజయనగరం జిల్లా, ఆంధ్రప్రదేశ్", "Jayati Chalukya Twin Temples", "Vizianagaram", "ఉత్తరాంధ్రలో రెండు అంతస్తుల గర్భాలయాలతో మరుగున పడిన అరుదైన తూర్పు చాళుక్య శివ క్షేత్రం!"),
    ("shiva", "punyagiri_cave_waterfall", "పుణ్యగిరి గుహ జలపాత శివాలయం", "శృంగవరపుకోట, ఆంధ్రప్రదేశ్", "Punyagiri Cave Temple", "Srungavarapukota", "తూర్పు కనుమలలో శివలింగం పాదాల కింద నుండి సహజ జలపాతం ఉబికి వచ్చే గుహాలయం!"),
    ("shiva", "kusumanchi_trikutalayam", "కూసుమంచి కాకతీయ త్రికూటాలయం", "ఖమ్మం జిల్లా, తెలంగాణ", "Kusumanchi Kakatiya Temple", "Kusumanchi", "నక్షత్ర ఆకారపు రాతి వేదికపై నిర్మించిన గణపతిదేవుని కాలం నాటి విశాల శివాలయం!"),
    ("shiva", "pushpagiri_santhana_malleswara", "పుష్పగిరి క్షేత్రం కడప", "వైఎస్ఆర్ కడప, ఆంధ్రప్రదేశ్", "Pushpagiri Temples, Kadapa", "Pushpagiri, Andhra Pradesh", "పెన్నా నది తీరాన శివ కేశవ అభేద భావాన్ని చాటే దక్షిణ కాశీ పుష్పగిరి క్షేత్రం!"),
    ("shiva", "kolanupaka_someswara", "కొలనుపాక సోమేశ్వర స్వామి", "యాదాద్రి భువనగిరి, తెలంగాణ", "Kolanupaka Someswara Temple", "Kolanupaka", "జైన మరియు శైవ సంస్కృతుల అపూర్వ సంగమమైన రేణుకాచార్య జన్మస్థల చాళుక్య క్షేత్రం!"),
    ("shiva", "yaganti_uma_maheswara", "యాగంటి ఉమామహేశ్వర స్వామి", "నంద్యాల జిల్లా, ఆంధ్రప్రదేశ్", "Yaganti Temple, Andhra Pradesh", "Yaganti", "ప్రతి సంవత్సరం పెరుగుతూ ఉండే వింత బసవన్న మరియు కాకులు ప్రవేశించని క్షేత్ర రహస్యం!"),
    ("shiva", "kaleshwaram_mukteswara", "కాళేశ్వరం ముక్తేశ్వర స్వామి", "జయశంకర్ భూపాలపల్లి, తెలంగాణ", "Kaleshwara Mukteswara Swamy Temple", "Kaleshwaram", "ఒకే పానవట్టంపై యమధర్మరాజు, శివలింగం అనే రెండు లింగాలు కొలువైన త్రివేణి సంగమ క్షేత్రం!"),
    ("shiva", "amaravati_amareshwara", "అమరావతి అమరేశ్వర స్వామి", "పల్నాడు జిల్లా, ఆంధ్రప్రదేశ్", "Amareshwara Temple, Amaravati", "Amaravati, Andhra Pradesh", "పంచారామాలలో మొదటి క్షేత్రం మరియు కృష్ణానది ఒడ్డున పెరుగుతూ ఉండే స్వయంభూ లింగం!"),
    ("shiva", "draksharamam_bhimeswara", "ద్రాక్షారామం భీమేశ్వర స్వామి", "కోనసీమ, ఆంధ్రప్రదేశ్", "Draksharama Bhimeswara Temple", "Draksharama", "దక్షయజ్ఞ క్షేత్రం, రెండు అంతస్తుల గర్భాలయం మరియు మాణిక్యాంబ శక్తిపీఠం కలిసిన పంచారామం!"),
    ("shiva", "samarlakota_kumararama", "సామర్లకోట కుమారారామ భీమేశ్వర", "కాకినాడ జిల్లా, ఆంధ్రప్రదేశ్", "Kumararama Bhimeswara Temple", "Samarlakota", "కుమారస్వామి ప్రతిష్ఠించిన పదునాలుగు అడుగుల సున్నపురాతి శివలింగం ఉన్న పంచారామ క్షేత్రం!"),
    ("shiva", "palakollu_ksheerarama", "పాలకొల్లు క్షీరారామ లింగేశ్వర", "పశ్చిమ గోదావరి, ఆంధ్రప్రదేశ్", "Ksheerarama Temple, Palakollu", "Palakollu", "పాలసముద్రం రంగులో మెరిసే శివలింగం మరియు తెలుగులో అతి ఎత్తైన గోపురాలలో ఒకటైన పంచారామం!"),
    ("shiva", "bhimavaram_somarama", "భీమవరం సోమారామ సోమేశ్వర", "పశ్చిమ గోదావరి, ఆంధ్రప్రదేశ్", "Somarama Temple, Bhimavaram", "Bhimavaram", "పౌర్ణమి నాడు తెలుపు, అమావాస్య నాడు గోధుమ రంగులోకి మారే అద్భుత చంద్రలింగ క్షేత్రం!"),
    ("shiva", "tripurantakam_tripura", "త్రిపురాంతకం త్రిపురాంతకేశ్వర", "ప్రకాశం జిల్లా, ఆంధ్రప్రదేశ్", "Tripurantakam Temple, Andhra Pradesh", "Tripurantakam", "శ్రీశైలం తూర్పు ద్వారంగా పిలువబడే త్రిపురసుందరీ సమేత త్రిపురాంతకేశ్వర పురాణ క్షేత్రం!"),
    ("shiva", "keesaragutta_ramalingeswara", "కీసరగుట్ట రామలింగేశ్వర స్వామి", "మేడ్చల్ మల్కాజిగిరి, తెలంగాణ", "Keesaragutta Temple, Telangana", "Keesaragutta Temple", "శ్రీరాముడు ప్రతిష్ఠించిన శివలింగం మరియు హనుమంతుడు తెచ్చిన వందలాది లింగాల కొండ!"),
    ("shiva", "siddheswara_mahendragiri", "మహేంద్రగిరి శివాలయాలు", "శ్రీకాకుళం సరిహద్దు, కళింగ", "Mahendragiri Temples", "Mahendragiri, Orissa", "పరశురాముని తపోభూమి మరియు పాండవులు నిర్మించిన యుధిష్ఠిర, భీమ, కుంతి శివాలయాలు!"),
    ("shiva", "penchalakona_siddheswara", "పెంచలకోన & తలకోన సిద్ధేశ్వర", "తిరుపతి & నెల్లూరు, ఆంధ్రప్రదేశ్", "Talakona & Penchalakona", "Talakona", "దట్టమైన శేషాచల అడవుల్లో జలపాతాల మధ్య కొలువైన సిద్ధేశ్వర స్వామి అరణ్య క్షేత్రం!"),
    ("shiva", "ramappa_kakatiya", "రామప్ప రుద్రేశ్వర ఆలయం", "ములుగు జిల్లా, తెలంగాణ", "Ramappa Temple, Telangana", "Ramappa Temple", "నీటిపై తేలే ఇటుకల విమానం, కాకతీయ శిల్పకళ మరియు ఎనిమిది వందల ఏళ్ల చరిత్ర!"),
    ("shiva", "lepakshi_veerabhadra", "లేపాక్షి వీరభద్ర స్వామి", "శ్రీ సత్యసాయి జిల్లా, ఆంధ్రప్రదేశ్", "Veerabhadra Temple, Lepakshi", "Veerabhadra Temple, Lepakshi", "నేలను తాకని వేలాడే స్తంభం రహస్యం, ఏకశిలా నంది & విజయనగర శిల్పకళా వైభవం!"),
    ("shiva", "srikalahasti_vayulingam", "శ్రీకాళహస్తి వాయులింగేశ్వర స్వామి", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Srikalahasteeswara Temple", "Srikalahasteeswara temple", "గాలి లేని గర్భగుడిలో కదిలే దీపం, భక్త కన్నప్ప త్యాగం & రాహుకేతు పూజా రహస్యం!"),

    # --- VISHNU / RAMA / NARASIMHA (32) ---
    ("vishnu", "tirumala_tirupati", "తిరుమల తిరుపతి", "తిరుపతి, ఆంధ్రప్రదేశ్", "Tirumala Venkateswara Temple", "Venkateswara Temple, Tirumala", "ఏడుకొండల శ్రీవారి స్వయంభూ రహస్యాలు, పచ్చకర్పూరం & ఆనంద నిలయ చరిత్ర!"),
    ("vishnu", "undavalli_anantapadmanabha", "ఉండవల్లి విష్ణుకుండిన గుహాలయం", "గుంటూరు జిల్లా, ఆంధ్రప్రదేశ్", "Undavalli Caves, Guntur", "Undavalli Caves", "ఒకే కొండను తొలిచి నాలుగు అంతస్తులుగా నిర్మించిన విష్ణుకుండిన రాతి గుహాలయం మరియు అనంతపద్మనాభ!"),
    ("vishnu", "srikurmam_kurmanatha", "శ్రీకూర్మం కూర్మనాథ స్వామి", "శ్రీకాకుళం, ఆంధ్రప్రదేశ్", "Srikurmam Kurmanatha Temple", "Srikurmam", "ప్రపంచంలోనే మహావిష్ణువు కూర్మ అవతారంలో పూజింపబడే ఏకైక క్షేత్రం మరియు రెండు ధ్వజస్తంభాలు!"),
    ("vishnu", "ryali_jaganmohini", "ర్యాలి జగన్మోహినీ కేశవ స్వామి", "కోనసీమ జిల్లా, ఆంధ్రప్రదేశ్", "Ryali Jaganmohini Kesava Temple", "Ryali", "ముందు వైపు మహావిష్ణువుగా వెనుక వైపు మోహినీ దేవిగా దర్శనమిచ్చే ఏకశిలా సాలగ్రామ విగ్రహం!"),
    ("vishnu", "chintala_venkataramana_tadipatri", "చింతల వేంకటరమణ తాడిపత్రి", "అనంతపురం, ఆంధ్రప్రదేశ్", "Chintala Venkataramana Temple", "Chintala Venkataramana Temple", "ఆలయ ప్రాంగణంలో కదిలే రాతి చక్రాల రథం మరియు సూర్యకిరణాలు తాకే విజయనగర శిల్ప అద్భుతం!"),
    ("vishnu", "nagalapuram_vedanarayana", "నాగలాపురం వేదనారాయణ స్వామి", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Nagalapuram Vedanarayana Temple", "Nagalapuram", "మత్స్యావతారంలో వేదాలను రక్షించిన విష్ణువు పైకి సూర్యకిరణాలు పడే అద్భుత సూర్య పూజ!"),
    ("vishnu", "macherla_chennakesava", "మాచర్ల చెన్నకేశవ పల్నాటి ఆలయం", "పల్నాడు జిల్లా, ఆంధ్రప్రదేశ్", "Chennakesava Temple, Macherla", "Macherla", "పన్నెండవ శతాబ్దపు హైహయ వంశం నాటి పల్నాటి యుద్ధ చరిత్ర మరియు అద్భుత శిలా తోరణాలు!"),
    ("vishnu", "markapur_chennakesava", "మార్కాపురం చెన్నకేశవ ఆలయం", "ప్రకాశం జిల్లా, ఆంధ్రప్రదేశ్", "Chennakesava Temple, Markapur", "Markapur", "విజయనగర కాలపు సంగీత స్తంభాలు మరియు ఏకశిలా గరుడ స్తంభం గల మరుగున పడిన కళాక్షేత్రం!"),
    ("vishnu", "dichpally_ramalayam", "డిచ్‌పల్లి ఖిల్లా రామాలయం", "నిజామాబాద్ జిల్లా, తెలంగాణ", "Dichpally Ramalayam", "Dichpally Ramalayam", "తెలంగాణ ఖజురహోగా పిలువబడే నల్లరాతి కాకతీయ శిల్పకళా రామాలయం!"),
    ("vishnu", "jetprolu_madanagopala", "జెట్‌ప్రోలు మదనగోపాల స్వామి", "నాగర్‌కర్నూల్, తెలంగాణ", "Jetprolu Madanagopala Temple", "Jetprolu", "కృష్ణానది తీరాన శ్రీకృష్ణుడు వేణుగోపాలునిగా కొలువైన ప్రాచీన పునరుద్ధరణ ఆలయం!"),
    ("vishnu", "srirangapur_ranganayaka", "శ్రీరంగాపురం రంగనాయక స్వామి", "వనపర్తి జిల్లా, తెలంగాణ", "Srirangapur Ranganayaka Swamy", "Srirangapur", "శ్రీరంగం తరహాలో రత్నపుష్కరిణి మధ్యలో కొలువైన వనపర్తి సంస్థాన రంగనాయక క్షేత్రం!"),
    ("vishnu", "upamaka_venkateswara", "ఉపమాక వేంకటేశ్వర స్వామి", "అనకాపల్లి జిల్లా, ఆంధ్రప్రదేశ్", "Upamaka Venkateswara Temple", "Upamaka", "గరుడ పర్వతంపై అశ్వంపై స్వయంభూగా వెలసిన కల్కి స్వరూప వేంకటేశ్వర దివ్య క్షేత్రం!"),
    ("vishnu", "penna_ahobilam", "పెన్న అహోబిలం నరసింహ స్వామి", "అనంతపురం జిల్లా, ఆంధ్రప్రదేశ్", "Penna Ahobilam Temple", "Penna Ahobilam", "అర్ధ చంద్రాకారపు రాతి శిలపై శ్రీలక్ష్మీ నరసింహ స్వామి ఐదు అడుగుల పాద ముద్రిక గల క్షేత్రం!"),
    ("vishnu", "korukonda_narasimha", "కోరుకొండ లక్ష్మీనరసింహ స్వామి", "తూర్పు గోదావరి, ఆంధ్రప్రదేశ్", "Korukonda Narasimha Temple", "Korukonda, Andhra Pradesh", "కొండపై భట్టరు ఆచార్యులు ప్రతిష్ఠించిన తొమ్మిది అంగుళాల స్వయంభూ నరసింహ క్షేత్రం!"),
    ("vishnu", "mattapalli_narasimha", "మట్టపల్లి యోగ నరసింహ స్వామి", "సూర్యాపేట జిల్లా, తెలంగాణ", "Mattapalli Narasimha Temple", "Mattapally", "కృష్ణానది ఒడ్డున గుహలో స్వయంభూగా వెలసిన ఆదిలక్ష్మి సమేత మట్టపల్లి నరసింహ క్షేత్రం!"),
    ("vishnu", "vedadri_yogananda", "వేదాద్రి యోగానంద నరసింహ", "ఎన్టీఆర్ జిల్లా, ఆంధ్రప్రదేశ్", "Vedadri Narasimha Temple", "Vedadri", "నదీ గర్భంలో సాలగ్రామ లింగం మరియు కొండపై ఐదు నరసింహ రూపాలతో వెలసిన క్షేత్రం!"),
    ("vishnu", "ponnur_bhavanarayana", "పొన్నూరు సాక్షి భావనారాయణ", "గుంటూరు జిల్లా, ఆంధ్రప్రదేశ్", "Bhavanarayana Swamy Temple, Ponnur", "Ponnur", "కాశీ నుండి కదిలి భక్తుని కోసం సాక్ష్యం చెప్పిన భావనారాయణ స్వామి క్షేత్రం!"),
    ("vishnu", "bapatla_bhavanarayana", "బాపట్ల భావనారాయణ చోళ ఆలయం", "బాపట్ల జిల్లా, ఆంధ్రప్రదేశ్", "Bhavanarayana Temple, Bapatla", "Bapatla", "సముద్ర తీరాన వెలసిన వెయ్యి ఏళ్ల ప్రాచీన చోళ-చాళుక్య భావనారాయణ క్షేత్రం!"),
    ("vishnu", "vontimitta_kodandarama", "ఒంటిమిట్ట కోదండరామ స్వామి", "వైఎస్ఆర్ కడప, ఆంధ్రప్రదేశ్", "Vontimitta Kodandarama Temple", "Vontimitta", "ఒకే రాతిపై చెక్కబడిన సీతారామ లక్ష్మణ మూర్తులు మరియు హనుమంతుడు లేని అరుదైన రామాలయం!"),
    ("vishnu", "dharmapuri_narasimha", "ధర్మపురి లక్ష్మీనరసింహ స్వామి", "జగిత్యాల జిల్లా, తెలంగాణ", "Dharmapuri Narasimha Temple", "Dharmapuri, Telangana", "గోదావరి తీరాన యోగ నరసింహ, ఉగ్ర నరసింహ మూర్తులతో వెలసిన యమధర్మరాజు తపోభూమి!"),
    ("vishnu", "kadiri_narasimha", "కదిరి లక్ష్మీనరసింహ స్వామి", "శ్రీ సత్యసాయి జిల్లా, ఆంధ్రప్రదేశ్", "Kadiri Lakshmi Narasimha Temple", "Kadiri", "అభిషేకం తర్వాత స్వామివారి మూలవిరాట్టుపై కనిపించే దివ్య స్వేద బిందువుల రహస్యం!"),
    ("vishnu", "mangalagiri_panakala", "మంగళగిరి పానకాల లక్ష్మీనరసింహ", "గుంటూరు జిల్లా, ఆంధ్రప్రదేశ్", "Mangalagiri Panakala Narasimha", "Mangalagiri", "భక్తులు పోసే బెల్లం పానకంలో సగం మాత్రమే త్రాగి మిగతా సగం వదిలే అద్భుత క్షేత్ర రహస్యం!"),
    ("vishnu", "antarvedi_narasimha", "అంతర్వేది లక్ష్మీనరసింహ స్వామి", "కోనసీమ జిల్లా, ఆంధ్రప్రదేశ్", "Antarvedi Narasimha Temple", "Antarvedi", "వశిష్ఠ గోదావరి మరియు బంగాళాఖాతం సంగమంలో రక్తాసురుని సంహరించిన సాగర తీర క్షేత్రం!"),
    ("vishnu", "vadapalli_venkateswara", "వాడపల్లి వేంకటేశ్వర స్వామి", "కోనసీమ జిల్లా, ఆంధ్రప్రదేశ్", "Vadapalli Venkateswara Temple", "Vadapalli, East Godavari", "ఎర్రచందనం కొయ్యతో రూపొందిన విగ్రహం మరియు ఏడు వారాల ఏడు ప్రదక్షిణల మహిమ!"),
    ("vishnu", "appalayagunta_venkateswara", "అప్పలాయగుంట ప్రసన్న వేంకటేశ్వర", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Appalayagunta Prasanna Venkateswara", "Appalayagunta", "వరం ఇచ్చే అభయ హస్తంతో సిద్ధేశ్వర మహర్షిని అనుగ్రహించిన ప్రసన్న వేంకటేశ్వర క్షేత్రం!"),
    ("vishnu", "narayanavanam_kalyana", "నారాయణవనం కల్యాణ వేంకటేశ్వర", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Narayanavanam Kalyana Venkateswara", "Narayanavanam", "శ్రీవేంకటేశ్వర స్వామి మరియు పద్మావతి అమ్మవారి దివ్య కల్యాణం జరిగిన రాజధాని నగరం!"),
    ("vishnu", "parnasala_bhadradri", "పర్ణశాల వనవాస రామాలయం", "భద్రాద్రి కొత్తగూడెం, తెలంగాణ", "Parnasala Ramalayam", "Parnasala", "సీతాదేవి పసుపు కుంకుమల రాతి రేఖలు మరియు బంగారు మాయలేడి సంచరించిన పుణ్యభూమి!"),
    ("vishnu", "ahobilam_nava_narasimha", "అహోబిలం నవ నరసింహ క్షేత్రం", "నంద్యాల జిల్లా, ఆంధ్రప్రదేశ్", "Ahobilam Nava Narasimha Temple", "Ahobilam", "ఉగ్ర స్తంభం నుండి ప్రహ్లాదుని కోసం నరసింహస్వామి ఆవిర్భవించిన తొమ్మిది అరణ్య ఆలయాలు!"),
    ("vishnu", "dwaraka_tirumala", "ద్వారకా తిరుమల చిన్న తిరుపతి", "ఏలూరు జిల్లా, ఆంధ్రప్రదేశ్", "Dwaraka Tirumala Temple", "Dwaraka Tirumala", "సుదర్శన చక్రం లాంటి శేషాద్రి కొండపై వెలసిన రెండు విగ్రహాల చిన్న తిరుపతి రహస్యం!"),
    ("vishnu", "simhachalam_narasimha", "సింహాచలం వరాహ లక్ష్మీనరసింహ", "విశాఖపట్నం, ఆంధ్రప్రదేశ్", "Simhachalam Temple, Visakhapatnam", "Simhachalam Temple", "ఏడాది పొడవునా చందనంలో ఉండే స్వామి నిజరూప దర్శనం మరియు కప్పస్తంభం మహిమ!"),
    ("vishnu", "bhadrachalam_ramachandra", "భద్రాచలం సీతారామచంద్ర స్వామి", "భద్రాద్రి కొత్తగూడెం, తెలంగాణ", "Bhadrachalam Temple, Telangana", "Bhadrachalam Temple", "భద్ర మహర్షి తపస్సు, పోకల దమ్మక్క దర్శనం మరియు భక్త రామదాసు కైంకర్య చరిత్ర!"),
    ("vishnu", "annavaram_satyanarayana", "అన్నవరం సత్యనారాయణ స్వామి", "కాకినాడ జిల్లా, ఆంధ్రప్రదేశ్", "Annavaram Satyanarayana Temple", "Annavaram", "రత్నగిరి కొండపై త్రిమూర్తి స్వరూప యంత్ర ఆలయం మరియు సత్యనారాయణ వ్రత మహిమ!"),

    # --- SHAKTI (22) ---
    ("shakti", "alampur_jogulamba", "అలంపూర్ జోగుళాంబ శక్తిపీఠం", "జోగుళాంబ గద్వాల, తెలంగాణ", "Jogulamba Devi Temple, Alampur", "Jogulamba Temple", "తుంగభద్ర తీరాన బాదామి చాళుక్యుల నవబ్రహ్మ ఆలయాలు మరియు ఐదవ మహాశక్తిపీఠం జోగుళాంబ!"),
    ("shakti", "pithapuram_puruhutika", "పిఠాపురం పురుహూతికా దేవి", "కాకినాడ జిల్లా, ఆంధ్రప్రదేశ్", "Puruhutika Devi Shakti Peetham", "Pithapuram", "అష్టాదశ శక్తిపీఠాలలో పదవ పీఠం మరియు దత్తాత్రేయ మహాక్షేత్రం పిఠాపురపు రహస్యం!"),
    ("shakti", "manikyamba_draksharamam", "ద్రాక్షారామం మాణిక్యాంబ", "కోనసీమ జిల్లా, ఆంధ్రప్రదేశ్", "Manikyamba Shakti Peetham", "Draksharama", "సతీదేవి ఎడమ చెంప భాగమైన పన్నెండవ శక్తిపీఠం మాణిక్యాంబ అమ్మవారి దివ్య చరిత్ర!"),
    ("shakti", "edupayala_vana_durga", "ఏడుపాయల వనదుర్గా భవానీ", "మెదక్ జిల్లా, తెలంగాణ", "Edupayala Vana Durga Temple", "Edupayala", "మంజీరా నది ఏడు పాయలుగా చీలి అమ్మవారి పాదాలను అభిషేకించే అరణ్య దుర్గ క్షేత్రం!"),
    ("shakti", "chengalamma_sullurpeta", "సూళ్లూరుపేట చెంగాళమ్మ తల్లి", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Chengalamma Parameswari Temple", "Sullurpeta", "కళంగి నదిలో దొరికిన స్వయంభూ అష్టభుజ చెంగాళమ్మ తల్లి మరియు రాకెట్ ప్రయోగ శుభప్రార్థన క్షేత్రం!"),
    ("shakti", "biccavolu_rajarajeswari", "బిక్కవోలు తూర్పు చాళుక్య శక్తి క్షేత్రాలు", "తూర్పు గోదావరి, ఆంధ్రప్రదేశ్", "Biccavolu Eastern Chalukya Temples", "Biccavolu", "తొమ్మిదవ శతాబ్దపు తూర్పు చాళుక్య రాజు గుణగ విజయాదిత్యుని పంటపొలాల మధ్య శిలా ఆలయాలు!"),
    ("shakti", "surutapalli_maragathambigai", "సురుటపల్లి మరకతాంబికా పల్లికొండేశ్వర", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Surutapalli Pallikondeswara Temple", "Surutapalli", "హాలాహల విషాన్ని మింగి మరకతాంబికా దేవి ఒడిలో శయనించిన ప్రపంచంలోని ఏకైక శివ-శక్తి క్షేత్రం!"),
    ("shakti", "paidithalli_vizianagaram", "పైడితల్లి అమ్మవారు విజయనగరం", "విజయనగరం, ఆంధ్రప్రదేశ్", "Paidithalli Ammavaru Temple", "Vizianagaram", "బొబ్బిలి యుద్ధ చరిత్రతో ముడిపడి ఉన్న ఉత్తరాంధ్ర సిరిమాను ఉత్సవ పైడితల్లి తల్లి!"),
    ("shakti", "kanyaka_parameswari_penugonda", "పెనుగొండ వాసవి కన్యకాపరమేశ్వరి", "పశ్చిమ గోదావరి, ఆంధ్రప్రదేశ్", "Vasavi Kanyaka Parameswari Temple", "Penugonda, West Godavari", "అహింస, ఆత్మగౌరవం కోసం అగ్నిప్రవేశం చేసిన వాసవి మాత నూట రెండు గోత్రాల పుణ్యక్షేత్రం!"),
    ("shakti", "nookambika_anakapalli", "నూకాంబికా అమ్మవారు అనకాపల్లి", "అనకాపల్లి, ఆంధ్రప్రదేశ్", "Nookambika Temple, Anakapalli", "Anakapalle", "ఉత్తరాంధ్రుల ఇలవేల్పు కాకతీయ కాలం నాటి తొమ్మిది రూపాల నూకాంబికా అమ్మవారు!"),
    ("shakti", "medaram_sammakka_saralamma", "మేడారం సమ్మక్క సారలమ్మ", "ములుగు జిల్లా, తెలంగాణ", "Medaram Sammakka Saralamma Jatara", "Sammakka Saralamma Jatara", "ఆసియాలోనే అతి పెద్ద గిరిజన మహాజాతర మేడారం వనదేవతల వీరగాథ!"),
    ("shakti", "warangal_bhadrakali", "వరంగల్ భద్రకాళి అమ్మవారు", "హనుమకొండ, తెలంగాణ", "Bhadrakali Temple, Warangal", "Bhadrakali Temple, Warangal", "భద్రకాళి చెరువు తీరాన చాళుక్య రాజు రెండవ పులకేశి నిర్మించిన పురాతన అమ్మవారి క్షేత్రం!"),
    ("shakti", "wargal_vidya_saraswati", "వర్గల్ విద్యా సరస్వతి", "సిద్దిపేట జిల్లా, తెలంగాణ", "Wargal Saraswati Temple", "Wargal Saraswati Temple", "హైదరాబాద్ సమీపంలో కొండపై కొలువైన శృంగేరి ఆధ్యాత్మిక పీఠ విద్యా సరస్వతి క్షేత్రం!"),
    ("shakti", "tirupatamma_penuganchiprolu", "పెనుగంచిప్రోలు తిరుపతమ్మ తల్లి", "ఎన్టీఆర్ జిల్లా, ఆంధ్రప్రదేశ్", "Tirupatamma Temple, Penuganchiprolu", "Penuganchiprolu", "మునేరు నది ఒడ్డున పతిభక్తికి ప్రతీకగా వెలసిన లక్ష్మీ తిరుపతమ్మ అమ్మవారి దివ్య క్షేత్రం!"),
    ("shakti", "balkampet_yellamma", "బల్కంపేట ఎల్లమ్మ అమ్మవారు", "హైదరాబాద్, తెలంగాణ", "Balkampet Yellamma Temple", "Balkampet Yellamma temple", "భూగర్భంలో పది అడుగుల లోతున నీటి చెలమపై స్వయంభూగా కొలువైన రేణుకా ఎల్లమ్మ!"),
    ("shakti", "kanaka_mahalakshmi_vizag", "కనకమహాలక్ష్మి విశాఖపట్నం", "విశాఖపట్నం, ఆంధ్రప్రదేశ్", "Sri Kanaka Mahalakshmi Temple", "Kanaka Mahalakshmi Temple", "బయట ఉన్న బావిలో నుండి స్వయంభూగా వెలసిన విశాఖపురి రక్షణ దేవత కనకమహాలక్ష్మి!"),
    ("shakti", "gnana_prasunamba_kalahasti", "జ్ఞాన ప్రసూనాంబ శ్రీకాళహస్తి", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Gnana Prasunamba Devi", "Srikalahasteeswara temple", "వాయులింగేశ్వరుని అర్ధాంగి జ్ఞానాన్ని ప్రసాదించే శ్రీకాళహస్తి జ్ఞాన ప్రసూనాంబ అమ్మవారు!"),
    ("shakti", "malleswari_somalamma_rajahmundry", "కోటిలింగాల సోమాలమ్మ రాజమండ్రి", "తూర్పు గోదావరి, ఆంధ్రప్రదేశ్", "Kotilingala Ghat, Rajahmundry", "Rajahmundry", "అఖండ గోదావరి పుష్కర ఘాట్ వద్ద కొలువైన ప్రాచీన గ్రామదేవత & శక్తి ఆరాధన!"),
    ("shakti", "bhramaramba_srisailam", "శ్రీశైలం భ్రమరాంబికా దేవి", "నంద్యాల జిల్లా, ఆంధ్రప్రదేశ్", "Bhramaramba Devi Shakti Peetham", "Mallikarjuna Temple, Srisailam", "అరుణాసురుని సంహరించడానికి తుమ్మెదల రూపం ధరించిన అష్టాదశ శక్తిపీఠ అమ్మవారు!"),
    ("shakti", "basara_gnana_saraswati", "బాసర జ్ఞాన సరస్వతి అమ్మవారు", "నిర్మల్ జిల్లా, తెలంగాణ", "Gnana Saraswati Temple, Basara", "Gnana Saraswati Temple, Basar", "గోదావరి తీరాన వ్యాస మహర్షి ప్రతిష్ఠించిన సైకత మూర్తి & అక్షరాభ్యాస పుణ్యక్షేత్రం!"),
    ("shakti", "tiruchanur_padmavathi", "తిరుచానూరు పద్మావతి అమ్మవారు", "తిరుపతి, ఆంధ్రప్రదేశ్", "Padmavathi Temple, Tiruchanur", "Padmavathi Temple, Tiruchanur", "బంగారు పుష్పం నుండి అవతరించి శ్రీవేంకటేశ్వరుని అర్ధాంగి అయిన అలమేలుమంగమ్మ క్షేత్రం!"),
    ("shakti", "kanaka_durga_vijayawada", "విజయవాడ కనకదుర్గమ్మ", "ఇంద్రకీలాద్రి, ఆంధ్రప్రదేశ్", "Kanaka Durga Temple, Vijayawada", "Kanaka Durga Temple", "ఇంద్రకీలాద్రి కొండపై అర్జునుని తపస్సు, స్వయంభూ కనకదుర్గమ్మ & కృష్ణానది చరిత్ర!"),

    # --- GANESHA (9) ---
    ("ganesha", "biccavolu_ekashila_ganapati", "బిక్కవోలు ఏకశిలా గణపతి", "తూర్పు గోదావరి, ఆంధ్రప్రదేశ్", "Biccavolu Golingeswara & Ganesha", "Biccavolu", "తూర్పు చాళుక్యుల కాలంలో పొలంలో దొరికి భూమిలో పెరుగుతున్నట్లు చెప్పబడే పదకొండు అడుగుల గణపతి!"),
    ("ganesha", "patala_vinayaka_kalahasti", "పాతాళ వినాయకుడు శ్రీకాళహస్తి", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Patala Vinayaka Temple, Srikalahasti", "Srikalahasteeswara temple", "భూమి లోపల ముప్పై ఐదు అడుగుల లోతున గుహలో వెలసిన సూర్య రశ్మి రహిత పాతాళ వినాయకుడు!"),
    ("ganesha", "kazipet_swetharkamoola", "కాజీపేట శ్వేతార్కమూల గణపతి", "హనుమకొండ, తెలంగాణ", "Swetharkamoola Ganapathi Temple", "Kazipet", "తెల్ల జిల్లేడు వేరులో సహజంగా ఆవిర్భవించిన ప్రపంచంలోని అరుదైన శ్వేతార్క గణపతి!"),
    ("ganesha", "ainavilli_siddhi_vinayaka", "అయినవిల్లి సిద్ధి వినాయకుడు", "కోనసీమ జిల్లా, ఆంధ్రప్రదేశ్", "Ainavilli Siddhi Vinayaka Temple", "Ainavilli", "వ్యాస మహర్షి తూర్పున దక్షిణ అభిముఖంగా ప్రతిష్ఠించిన కోనసీమ సిద్ధి వినాయక క్షేత్రం!"),
    ("ganesha", "rayadurgam_dashabhuja_ganapati", "రాయదుర్గం కోట దశభుజ గణపతి", "అనంతపురం జిల్లా, ఆంధ్రప్రదేశ్", "Rayadurgam Fort Dashabhuja Ganapati", "Rayadurg", "విజయనగర రాజుల కొండ కోటలో ఒకే బండరాయిలో చెక్కబడిన పది చేతుల మహా గణపతి!"),
    ("ganesha", "rekurthi_ganapati_karimnagar", "రేకుర్తి వినాయక క్షేత్రం", "కరీంనగర్, తెలంగాణ", "Rekurthi Vinayaka Temple", "Karimnagar", "ఉత్తర తెలంగాణలో కొండపై భక్తుల విఘ్నాలు తొలగించే ప్రాచీన స్వయంభూ వినాయక ఆలయం!"),
    ("ganesha", "doondi_ganapati_vijayawada", "డూండి గణపతి విజయవాడ", "విజయవాడ, ఆంధ్రప్రదేశ్", "Doondi Ganapati, Vijayawada", "Vijayawada", "కృష్ణవేణి తీరాన ఇంద్రకీలాద్రి ప్రదక్షిణకు ముందు దర్శించే ప్రాచీన డూండి వినాయకుడు!"),
    ("ganesha", "siddhi_vinayaka_tirupati", "శ్రీనివాస మంగాపురం విఘ్నేశ్వర", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Srinivasa Mangapuram & Ganapati", "Srinivasa Mangapuram", "కల్యాణ వేంకటేశ్వరుని ప్రథమ సేవకుడిగా కొలువైన తిరుపతి ప్రాంత వినాయక క్షేత్రం!"),
    ("ganesha", "kanipakam_vinayaka", "కాణిపాకం వరసిద్ధి వినాయకుడు", "చిత్తూరు జిల్లా, ఆంధ్రప్రదేశ్", "Kanipakam Vinayaka Temple", "Kanipakam", "బావిలో నిరంతరం పెరుగుతున్న స్వయంభూ గణపతి మరియు సత్య ప్రమాణాల క్షేత్ర చరిత్ర!"),

    # --- SUBRAHMANYA & HANUMAN (9) ---
    ("hanuman_skanda", "karmanghat_dhyana_anjaneya", "కర్మన్‌ఘాట్ ధ్యాన ఆంజనేయ", "హైదరాబాద్, తెలంగాణ", "Karmanghat Hanuman Temple", "Karmanghat Hanuman Temple", "ఔరంగజేబు సైన్యాన్ని ఆకాశవాణితో అడ్డుకున్న ఎనిమిది వందల ఏళ్ల ధ్యాన ఆంజనేయ స్వామి!"),
    ("hanuman_skanda", "mallam_subrahmanya_tirupati", "మల్లం సుబ్రహ్మణ్యేశ్వర ప్రాచీన ఆలయం", "తిరుపతి జిల్లా, ఆంధ్రప్రదేశ్", "Mallam Subrahmanyeswara Temple", "Mallam, Andhra Pradesh", "చోళుల కాలం నాటి అరుదైన శిలా శాసనాలతో నెల్లూరు-తిరుపతి తీరంలో వెలసిన ప్రాచీన సుబ్రహ్మణ్య క్షేత్రం!"),
    ("hanuman_skanda", "mopidevi_subrahmanya", "మోపిదేవి సుబ్రహ్మణ్యేశ్వర స్వామి", "కృష్ణా జిల్లా, ఆంధ్రప్రదేశ్", "Mopidevi Subrahmanyeswara Temple", "Mopidevi", "నాగదోష నివారణకు ప్రసిద్ధి చెందిన పుట్టలో స్వయంభూగా వెలసిన మోపిదేవి సుబ్రహ్మణ్యేశ్వర!"),
    ("hanuman_skanda", "biccavolu_subrahmanya", "బిక్కవోలు సుబ్రహ్మణ్య షష్ఠి క్షేత్రం", "తూర్పు గోదావరి, ఆంధ్రప్రదేశ్", "Biccavolu Subrahmanya Temple", "Biccavolu", "తూర్పు గోదావరిలో సుబ్రహ్మణ్య షష్ఠికి లక్షలాది భక్తులు తరలివచ్చే పుణ్య క్షేత్రం!"),
    ("hanuman_skanda", "kasapuram_nettikanti", "కసాపురం నెట్టికంటి ఆంజనేయ", "అనంతపురం జిల్లా, ఆంధ్రప్రదేశ్", "Kasapuram Nettikanti Anjaneya", "Kasapuram", "వ్యాసరాయ తీర్థులు ప్రతిష్ఠించిన మరియు ఒంటి కన్ను చల్లని చూపుతో ఆదుకునే నెట్టికంటి ఆంజనేయ!"),
    ("hanuman_skanda", "beechupally_anjaneya", "బీచుపల్లి ఆంజనేయ స్వామి", "జోగుళాంబ గద్వాల, తెలంగాణ", "Beechupally Anjaneya Temple", "Beechupally", "కృష్ణానది తీరాన శ్రీకృష్ణదేవరాయల గురువు వ్యాసరాయలు ప్రతిష్ఠించిన పురాతన హనుమాన్ క్షేత్రం!"),
    ("hanuman_skanda", "ponnur_sahasralinga_anjaneya", "పొన్నూరు సహస్రలింగ ఆంజనేయ", "గుంటూరు జిల్లా, ఆంధ్రప్రదేశ్", "Ponnur Anjaneya Swamy", "Ponnur", "ఒకే సాలగ్రామంలో సహస్ర లింగాలతో కొలువైన అపురూప ఆంజనేయ స్వామి విగ్రహం!"),
    ("hanuman_skanda", "kondagattu_anjaneya", "కొండగట్టు ఆంజనేయ స్వామి", "జగిత్యాల జిల్లా, తెలంగాణ", "Kondagattu Anjaneya Swamy Temple", "Kondagattu", "నరసింహ ముఖం మరియు ఆంజనేయ ముఖంతో రెండు ముఖాలు గల నాలుగు వందల ఏళ్ల కొండగట్టు హనుమాన్!"),
    ("hanuman_skanda", "japali_teertham_hanuman", "జాపాలి తీర్థం ఆంజనేయ తిరుమల", "తిరుమల, ఆంధ్రప్రదేశ్", "Japali Teertham Hanuman", "Tirumala", "తిరుమల అరణ్యంలో జాబాలి మహర్షి తపస్సు చేసిన పవిత్ర హనుమంత జలతీర్థ క్షేత్రం!"),

    # --- SURYA & NAVAGRAHA (6) ---
    ("surya_brahma_navagraha", "chebrolu_chaturmukha_brahma", "చేబ్రోలు చతుర్ముఖ బ్రహ్మలింగేశ్వర", "గుంటూరు జిల్లా, ఆంధ్రప్రదేశ్", "Chebrolu Brahma Temple", "Chebrolu", "భారతదేశంలో అత్యంత అరుదుగా కనిపించే నాలుగు ముఖాల బ్రహ్మదేవ ఆలయం ఉన్న చేబ్రోలు క్షేత్రం!"),
    ("surya_brahma_navagraha", "arasavalli_suryanarayana", "అరసవల్లి సూర్యనారాయణ స్వామి", "శ్రీకాకుళం, ఆంధ్రప్రదేశ్", "Arasavalli Sun Temple", "Arasavalli Sun Temple", "ఏటా మార్చి, అక్టోబర్ నెలల్లో సూర్యకిరణాలు నేరుగా స్వామి పాదాలను తాకే ప్రాచీన సూర్య దేవాలయం!"),
    ("surya_brahma_navagraha", "mandapalli_mandeswara", "మందపల్లి మందేశ్వర శనీశ్వర", "కోనసీమ జిల్లా, ఆంధ్రప్రదేశ్", "Mandapalli Mandeswara Temple", "Mandapalli", "దధీచి మహర్షి తపోభూమి మరియు శనిదోష నివారణకు ప్రసిద్ధి చెందిన మందేశ్వర స్వామి క్షేత్రం!"),
    ("surya_brahma_navagraha", "gollala_mamidada_surya", "గొల్లల మామిడాడ సూర్యనారాయణ", "తూర్పు గోదావరి, ఆంధ్రప్రదేశ్", "Gollala Mamidada Sun Temple", "Gollala Mamidada", "కోనసీమ ప్రాంతంలో పద్మపీఠంపై సప్తాశ్వ రథంతో వెలసిన భవ్య సూర్యనారాయణ ఆలయం!"),
    ("surya_brahma_navagraha", "yerdanur_shaneeswara", "యెర్దనూర్ శనీశ్వర ఆలయం", "సంగారెడ్డి జిల్లా, తెలంగాణ", "Yerdanur Shaneeswara Temple", "Sangareddy", "తెలంగాణలో శని త్రయోదశి నాడు వేలాది భక్తులు తైలాభిషేకం చేసే శనీశ్వర క్షేత్రం!"),
    ("surya_brahma_navagraha", "srikakulam_navagraha_kshetra", "శ్రీకాకుళం నవగ్రహ సూర్య పీఠం", "శ్రీకాకుళం, ఆంధ్రప్రదేశ్", "Srikakulam Navagraha Kshetram", "Srikakulam", "ఆంధ్ర ప్రాంతంలో ఆదిత్యునితో పాటు నవగ్రహ దోష శాంతికి విఖ్యాతమైన వైదిక తీర్థం!"),
]


def _interleave_6_deities(
    items: list[tuple[str, str, str, str, str, str, str]],
    pinned_slugs: list[str],
) -> list[tuple[str, str, str, str, str, str, str]]:
    """Order 108 temples so Batch 1..18 each contain a balanced mix across all 6 deities."""
    by_slug = {it[1]: it for it in items}
    head = [by_slug[s] for s in pinned_slugs if s in by_slug]
    pinned_set = set(pinned_slugs)
    rest = [it for it in items if it[1] not in pinned_set]
    buckets: dict[str, list[tuple[str, str, str, str, str, str, str]]] = {}
    for it in rest:
        buckets.setdefault(it[0], []).append(it)
    order = ["shiva", "vishnu", "shakti", "ganesha", "hanuman_skanda", "surya_brahma_navagraha"]
    out = list(head)
    while any(buckets.get(k) for k in order):
        for k in order:
            if buckets.get(k):
                out.append(buckets[k].pop(0))
    return out


def _assert_zero_cta(text: str) -> None:
    low = text.lower()
    for tok in FORBIDDEN_CTA:
        if tok.lower() in low:
            raise AssertionError(f"Zero-CTA violation: found {tok!r}")


def _format_wonder_title(hook_local: str, right_suffix: str, max_len: int = 96) -> str:
    """Keep ` | <right_suffix>` intact and trim `hook_local` cleanly on a word boundary."""
    hook = re.sub(r"\s+", " ", hook_local.strip()).rstrip(" !|,-")
    rs = re.sub(r"\s+", " ", right_suffix.strip())
    right = f" | {rs}"
    if len(right) > max_len - 22:
        for tail in (" मंदिर इतिहास!", " క్షేత్ర చరిత్ర!"):
            if rs.endswith(tail):
                rs = rs[: -len(tail)].strip()
                right = f" | {rs}"
                break
    if len(hook) + len(right) <= max_len:
        return f"{hook}{right}"
    avail = max(12, max_len - len(right))
    cut = hook[:avail]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    cut = cut.rstrip(" !|,.-")
    if len(cut) + len(right) > max_len:
        cut = cut[: max(0, max_len - len(right))].rstrip(" !|,.-")
    return f"{cut}{right}"


def build_20beat_manifest(
    lang: str,
    ep_num: int,
    batch_num: int,
    entry: tuple[str, str, str, str, str, str, str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    deity_key, slug, place_local, state_local, en_name, wiki_title, hook_local = entry
    dmeta = DEITY_META[lang][deity_key]

    if lang == "hi":
        ep_id = f"GurukulaDesh_Ep{ep_num:03d}_{slug}"
        channel = "@gurukuladesh"
        channel_id = "UCcXkGJTnuIt6vvxLuHHnvSw"
        series_name = "मंदिर इतिहास और रहस्य"
        logo_png = "/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos/GurukulaDesh_Hindi.png"
        logo_dir = "/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Hindi"
        temple_name_local = f"{place_local} मंदिर • {state_local}"
        notch = f"{place_local} • {state_local}"
        acts = [
            ("Act 1: Sacred Identity", "पावन परिचय और दिव्य महिमा"),
            ("Act 2: Puranic Origin", "पौराणिक उद्भव और प्राचीन कथा"),
            ("Act 3: Architecture & Mystery", "अद्भुत वास्तुकला और रहस्य"),
            ("Act 4: Traditions & Festivals", "पर्व, परंपरा और सांस्कृतिक गौरव"),
            ("Act 5: Darshan & Gratitude", "दर्शन मार्गदर्शिका और आभार"),
        ]
        interludes = [
            {"after_beat_id": "B04", "beat_id": "INT_01", "act": acts[1][0], "act_local": acts[1][1], "asset_source_id": "B05", "camera_motion": "push_in_soft", "callout": f"{place_local} • {acts[1][1]}", "caption": f"{place_local} • {dmeta['blessing']}"},
            {"after_beat_id": "B08", "beat_id": "INT_02", "act": acts[2][0], "act_local": acts[2][1], "asset_source_id": "B09", "camera_motion": "pan_lr", "callout": f"{place_local} • {acts[2][1]}", "caption": f"{place_local} • सनातन शिल्पकला और आध्यात्मिक ऊर्जा!"},
            {"after_beat_id": "B12", "beat_id": "INT_03", "act": acts[3][0], "act_local": acts[3][1], "asset_source_id": "B13", "camera_motion": "push_in_soft", "callout": f"{place_local} • {acts[3][1]}", "caption": f"{place_local} • गुरुकुल देश"},
            {"after_beat_id": "B16", "beat_id": "INT_04", "act": acts[4][0], "act_local": acts[4][1], "asset_source_id": "B17", "camera_motion": "pan_lr", "callout": f"{place_local} • {acts[4][1]}", "caption": f"{place_local} दर्शन मार्गदर्शिका • {dmeta['blessing']}"},
        ]
        spoken_templates = [
            f"{dmeta['blessing']} मंदिर इतिहास और रहस्य श्रृंखला में आज हम {state_local} में स्थित पावन {place_local} की गौरवशाली गाथा और रहस्यों को जानेंगे।",
            f"यह दिव्य तीर्थ {dmeta['label']} की आराधना का अति प्राचीन केंद्र है, जहाँ {hook_local}",
            f"प्रातःकाल की मंगल आरती, घंटानाद और धूप-दीप की सुगंध से {place_local} का संपूर्ण परिसर आध्यात्मिक ऊर्जा से भर उठता है।",
            f"शतकों से लाखों श्रद्धालु {state_local} की इस पुण्य भूमि पर शांति, शक्ति और सद्बुद्धि की कामना लेकर आते हैं।",
            f"पौराणिक आख्यानों के अनुसार {place_local} की स्थापना ऋषियों की तपस्या और दिव्य अनुग्रह से हुई मानी जाती है।",
            f"यहाँ के प्राचीन शिलालेख और लोक परंपराएँ बताती हैं कि यह धाम कई युगों से सनातन संस्कृति का जीवंत साक्षी रहा है।",
            f"भक्तों की अटूट श्रद्धा और प्राचीन ग्रंथों में वर्णित महात्म्य इस मंदिर को भारत के प्रमुख तीर्थों में विशेष स्थान दिलाते हैं।",
            f"यहाँ की पावन कथा सुनने मात्र से मन में भक्ति, धैर्य और कर्तव्य पथ पर आगे बढ़ने की प्रेरणा जागृत होती है।",
            f"{place_local} की वास्तुकला अपने काल के कुशल शिल्पियों की अद्भुत ज्यामिति और पाषाण कला का अनुपम उदाहरण है।",
            f"मंदिर के भव्य गोपुरम, नक्काशीदार स्तंभ और गर्भगृह की शांति दर्शक को तुरंत ही अंतर्मुखी बना देती है।",
            f"विशेष रूप से {hook_local} यह विशेषता हर जिज्ञासु यात्री को आज भी विस्मित कर देती है।",
            f"सूर्योदय और संध्या की किरणें जब इस प्राचीन शिखर पर पड़ती हैं, तब पूरा मंदिर स्वर्ण आभा से दमक उठता है।",
            f"वर्ष के प्रमुख पर्वों, उत्सवों और विशेष तिथियों पर {place_local} में अद्भुत भजन-कीर्तन और महाप्रसाद का आयोजन होता है।",
            f"स्थानीय परंपराओं के अनुसार यहाँ की सेवा, पुष्प श्रृंगार और नैवेद्य विधि प्राचीन आगम शास्त्रों के अनुरूप निभाई जाती है।",
            f"भारतीय इतिहास के अनेक राजवंशों और भक्तों ने इस मंदिर के संरक्षण और संवर्धन में अमूल्य योगदान दिया है।",
            f"आज भी यह पावन धाम समाज को करुणा, सेवा और सत्य धर्म के मार्ग पर चलने का शाश्वत संदेश देता है।",
            f"यदि आप {state_local} की यात्रा की योजना बना रहे हैं, तो {place_local} के दर्शन अपने परिवार के साथ अवश्य करें।",
            f"मंदिर के निकट स्थित पवित्र कुंड, नदी तट या पर्वतीय मार्ग इस तीर्थ यात्रा को और भी अविस्मरणीय बना देते हैं।",
            f"प्रातः और संध्या के शांत समय में गर्भगृह के दर्शन करने से मन को असीम विश्राम और स्पष्टता प्राप्त होती है।",
            f"{dmeta['label']} की असीम कृपा आप सभी के जीवन में सुख, स्वास्थ्य और मंगलमय ऊर्जा प्रदान करे। आपके समय के लिए हृदय से धन्यवाद!",
        ]
        outro_segs = [
            {"beat_id": f"OUTRO_{i:02d}", "frames": fr, "camera_motion": "push_in_soft" if i % 2 else "pan_lr",
             "callout": f"{place_local} • {dmeta['label']}", "clauses": [[f"{place_local} • {dmeta['blessing']}", 0.0, round(fr / 30.0, 1)]]}
            for i, fr in enumerate([396, 396, 333, 300, 390, 510, 330, 225, 372], 1)
        ]
        yt_title = _format_wonder_title(hook_local, f"{place_local} मंदिर इतिहास!", max_len=98)
        yt_desc = (
            f"{place_local} ({state_local}) का संपूर्ण मंदिर इतिहास, पौराणिक कथा, वास्तुकला रहस्य और दर्शन मार्गदर्शिका।\n\n"
            f"अध्याय (Chapters)\n"
            f"00:00 प्रारंभ • {place_local} परिचय\n"
            f"01:15 पौराणिक उद्भव और प्राचीन कथा\n"
            f"02:35 अद्भुत वास्तुकला और रहस्य\n"
            f"03:55 पर्व, परंपरा और सांस्कृतिक गौरव\n"
            f"05:15 दर्शन मार्गदर्शिका और आभार\n\n"
            f"#{dmeta['tag']} #TempleHistoryHindi #GurukulaDesh #SanatanaDharma #IndianTemples"
        )
        tags = [place_local, en_name, "Temple History Hindi", "Gurukula Desh", dmeta["label"], "Sanatana Dharma"]
    else:
        ep_id = f"GurukulaDesham_Ep{ep_num:03d}_{slug}"
        channel = "@gurukuladesham"
        channel_id = "UClZW0b1C8ff-ripxIkxmAkw"
        series_name = "క్షేత్ర చరిత్ర మరియు రహస్యాలు"
        logo_png = "/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos/GurukulaDesham_Telugu.png"
        logo_dir = "/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Telugu"
        temple_name_local = f"{place_local} ఆలయం • {state_local}"
        notch = f"{place_local} • {state_local}"
        acts = [
            ("Act 1: Sacred Identity", "దివ్య క్షేత్ర పరిచయం మరియు మహిమ"),
            ("Act 2: Puranic Origin", "పురాణ ఆవిర్భావం మరియు స్థల పురాణం"),
            ("Act 3: Architecture & Mystery", "అద్భుత శిల్పకళ మరియు క్షేత్ర రహస్యం"),
            ("Act 4: Traditions & Festivals", "ఉత్సవాలు, సేవలు మరియు సాంస్కృతిక వైభవం"),
            ("Act 5: Darshan & Gratitude", "దర్శన మార్గదర్శి మరియు ధన్యవాదాలు"),
        ]
        interludes = [
            {"after_beat_id": "B04", "beat_id": "INT_01", "act": acts[1][0], "act_local": acts[1][1], "asset_source_id": "B05", "camera_motion": "push_in_soft", "callout": f"{place_local} • {acts[1][1]}", "caption": f"{place_local} • {dmeta['blessing']}"},
            {"after_beat_id": "B08", "beat_id": "INT_02", "act": acts[2][0], "act_local": acts[2][1], "asset_source_id": "B09", "camera_motion": "pan_lr", "callout": f"{place_local} • {acts[2][1]}", "caption": f"{place_local} • సనాతన శిల్పకళా వైభవం!"},
            {"after_beat_id": "B12", "beat_id": "INT_03", "act": acts[3][0], "act_local": acts[3][1], "asset_source_id": "B13", "camera_motion": "push_in_soft", "callout": f"{place_local} • {acts[3][1]}", "caption": f"{place_local} • గురుకుల దేశం"},
            {"after_beat_id": "B16", "beat_id": "INT_04", "act": acts[4][0], "act_local": acts[4][1], "asset_source_id": "B17", "camera_motion": "pan_lr", "callout": f"{place_local} • {acts[4][1]}", "caption": f"{place_local} దర్శన మార్గదర్శి • {dmeta['blessing']}"},
        ]
        spoken_templates = [
            f"{dmeta['blessing']} క్షేత్ర చరిత్ర మరియు రహస్యాలు ధారావాహికలో ఈరోజు మనం {state_local} లో వెలసిన పవిత్ర {place_local} ఆలయ చరిత్రను తెలుసుకుందాం.",
            f"ఈ దివ్య క్షేత్రం {dmeta['label']} ఆరాధనకు అత్యంత ప్రాచీన కేంద్రం, ఇక్కడ {hook_local}",
            f"ఉదయకాల సుప్రభాతం, గంటానాదం మరియు ధూపదీప నైవేద్యాలతో {place_local} ప్రాంగణం ఆధ్యాత్మిక తేజస్సుతో నిండిపోతుంది.",
            f"శతాబ్దాలుగా లక్షలాది భక్తులు {state_local} లోని ఈ పుణ్యక్షేత్రానికి శాంతి మరియు ఆయురారోగ్యాల కోసం వస్తుంటారు.",
            f"స్థల పురాణం ప్రకారం {place_local} ఆవిర్భావం మహర్షుల తపస్సు మరియు భగవంతుని దివ్య కరుణతో జరిగింది.",
            f"ఇక్కడి ప్రాచీన శాసనాలు మరియు చారిత్రక ఆధారాలు ఈ క్షేత్రం తరతరాలుగా సనాతన ధర్మానికి నిలయమని చాటుతున్నాయి.",
            f"పురాణ గ్రంథాలలో వర్ణించబడిన ఈ క్షేత్ర మహిమ తెలుగు నాట అత్యంత విశిష్టమైన స్థానాన్ని పొందింది.",
            f"ఈ పవిత్ర గాథను స్మరించుకోవడం వల్ల మనస్సులో భక్తి, ధైర్యం మరియు ధర్మబద్ధమైన జీవన స్ఫూర్తి కలుగుతాయి.",
            f"{place_local} ఆలయ శిల్పకళ ఆ నాటి స్థపతుల అద్భుత ప్రతిభకు మరియు రాతి నిర్మాణ నైపుణ్యానికి నిదర్శనం.",
            f"ఆలయ గోపురం, శిల్ప స్తంభాలు మరియు గర్భగుడి ప్రశాంతత భక్తులను వెంటనే భక్తి భావంలో ముంచెత్తుతాయి.",
            f"ముఖ్యంగా {hook_local} ఈ విశేషం నేటికీ ప్రతి భక్తుడిని ఆశ్చర్యపరుస్తుంది.",
            f"సూర్యోదయ మరియు సాయంకాల కిరణాలు ఆలయ విమానంపై పడినప్పుడు క్షేత్రమంతా బంగారు కాంతితో మెరిసిపోతుంది.",
            f"ప్రత్యేక పర్వదినాలు, బ్రహ్మోత్సవాలు మరియు పుణ్య తిథులలో {place_local} లో వైభవోపేతమైన ఉత్సవాలు జరుగుతాయి.",
            f"ఆగమ శాస్త్ర నియమాల ప్రకారం ఇక్కడి నిత్య కైంకర్యాలు, పూలు మరియు ప్రసాద వితరణ ఎంతో నియమంగా కొనసాగుతాయి.",
            f"ప్రాచీన రాజవంశాలు మరియు భక్త మహాశయులు ఈ ఆలయ అభివృద్ధికి ఎనలేని సేవలు అందించారు.",
            f"నేటికీ ఈ పుణ్యక్షేత్రం సమాజానికి కరుణ, సేవ మరియు సత్య మార్గంలో నడవాలనే శాశ్వత సందేశాన్ని ఇస్తోంది.",
            f"మీరు {state_local} ప్రాంతానికి ప్రయాణం చేస్తున్నట్లయితే కుటుంబ సమేతంగా {place_local} ను తప్పక దర్శించుకోండి.",
            f"ఆలయ సమీపంలోని పవిత్ర పుష్కరిణి, నదీ తీరం లేదా కొండ మార్గం ఈ తీర్థయాత్రకు మరింత ఆనందాన్నిస్తాయి.",
            f"ప్రశాంతమైన ఉదయ లేదా సాయంత్ర సమయాల్లో స్వామివారి దర్శనం చేసుకోవడం వల్ల మనస్సుకు అపారమైన ప్రశాంతత లభిస్తుంది.",
            f"{dmeta['label']} దివ్య ఆశీస్సులు మీ అందరి కుటుంబాలపై సర్వదా ఉండుగాక. మీ అమూల్యమైన సమయానికి హృదయపూర్వక ధన్యవాదాలు!",
        ]
        outro_segs = [
            {"beat_id": f"OUTRO_{i:02d}", "frames": fr, "camera_motion": "push_in_soft" if i % 2 else "pan_lr",
             "callout": f"{place_local} • {dmeta['label']}", "clauses": [[f"{place_local} • {dmeta['blessing']}", 0.0, round(fr / 30.0, 1)]]}
            for i, fr in enumerate([396, 396, 333, 300, 390, 510, 330, 225, 372], 1)
        ]
        yt_title = _format_wonder_title(hook_local, f"{place_local} క్షేత్ర చరిత్ర!", max_len=98)
        yt_desc = (
            f"{place_local} ({state_local}) సంపూర్ణ ఆలయ చరిత్ర, స్థల పురాణం, శిల్పకళా రహస్యాలు మరియు దర్శన మార్గదర్శి.\n\n"
            f"అధ్యాయాలు (Chapters)\n"
            f"00:00 ప్రారంభం • {place_local} పరిచయం\n"
            f"01:15 పురాణ ఆవిర్భావం మరియు స్థల పురాణం\n"
            f"02:35 శిల్పకళా వైభవం మరియు క్షేత్ర రహస్యం\n"
            f"03:55 ఉత్సవాలు, సేవలు మరియు సంప్రదాయం\n"
            f"05:15 దర్శన మార్గదర్శి మరియు ధన్యవాదాలు\n\n"
            f"#{dmeta['tag']} #TeluguTempleHistory #GurukulaDesham #SanatanaDharma #TempleMysteries"
        )
        tags = [place_local, en_name, "Telugu Temple History", "Gurukula Desham", dmeta["label"], "Sanatana Dharma"]

    beats = []
    for i, sp in enumerate(spoken_templates, 1):
        act_en, act_loc = acts[(i - 1) // 4]
        assert not re.search(r"[0-9]", sp), f"Digit found in spoken_text for {ep_id} B{i:02d}: {sp}"
        _assert_zero_cta(sp)
        beats.append({
            "beat_id": f"B{i:02d}",
            "index": i,
            "act": act_en,
            "act_local": act_loc,
            "camera_motion": "push_in_soft" if i % 2 else "pan_lr",
            "on_screen_callout_local": f"{place_local} • {act_loc}",
            "spoken_text": sp,
            "gflow_prompt": (
                f"Widescreen cinema still, photorealistic Indian sacred realism, ARRI Alexa lens, "
                f"majestic sacred view of {en_name} ({place_local}) at golden hour with traditional stone architecture and oil lamps, "
                f"zero text, zero watermarks, zero UI buttons."
            ),
        })

    _assert_zero_cta(yt_title + "\n" + yt_desc)

    manifest = {
        "episode_id": ep_id,
        "ep_num": ep_num,
        "batch_num": batch_num,
        "deity_group": deity_key,
        "deity_label_local": dmeta["label"],
        "channel": channel,
        "channel_id": channel_id,
        "channel_url": f"https://www.youtube.com/channel/{channel_id}",
        "language_code": lang,
        "script_family": "devanagari" if lang == "hi" else "telugu",
        "voice_id": "Mu63hpI1uigjGMdYVTDr",
        "voice_name": "GuruKulaDesam",
        "series_key": "temple_history",
        "series_name": series_name,
        "logo_png": logo_png,
        "logo_videos_dir": logo_dir,
        "outro_wav_path": dmeta["outro_wav"],
        "outro_trim_offset_sec": 0.0,
        "outro_duration_sec": 108.4,
        "outro_act_local": dmeta["label"],
        "outro_assets": ["B01", "B03", "B06", "B09", "B12", "B14", "B16", "B18", "B20"],
        "outro_segments": outro_segs,
        "temple_place_local": place_local,
        "temple_name_en": en_name,
        "temple_name_local": temple_name_local,
        "notch_pill_title_local": notch,
        "intro_blessing_local": dmeta["blessing"],
        "district": state_local,
        "canonical_source_url": f"https://en.wikipedia.org/wiki/{wiki_title.replace(' ', '_')}",
        "wikimedia_search_queries": [en_name, wiki_title],
        "real_photo_beat_ids": ["B01"],
        "interludes": interludes,
        "beats": beats,
    }

    yt_meta = {
        "episode_id": ep_id,
        "ep_num": ep_num,
        "batch_num": batch_num,
        "deity_group": deity_key,
        "channel": channel,
        "channel_id": channel_id,
        "language": lang,
        "defaultLanguage": lang,
        "defaultAudioLanguage": lang,
        "categoryId": "27",
        "playlist_title": dmeta["playlist"],
        "pill_badge": dmeta["label"],
        "poster_headline": place_local,
        "title": yt_title,
        "description": yt_desc,
        "tags": tags,
    }
    return manifest, yt_meta


def generate_all_108(work_root: Path, stage_manifests: bool = True) -> dict[str, Any]:
    hi_ordered = _interleave_6_deities(HINDI_108_TEMPLES, ["kashi_vishwanath", "somnath_jyotirlinga"])
    te_ordered = _interleave_6_deities(TELUGU_108_TEMPLES, ["tirumala_tirupati", "srisailam_mallikarjuna"])

    assert len(hi_ordered) == 108, f"Expected 108 Hindi temples, got {len(hi_ordered)}"
    assert len(te_ordered) == 108, f"Expected 108 Telugu temples, got {len(te_ordered)}"
    assert len({x[1] for x in hi_ordered}) == 108, "Duplicate Hindi temple slug"
    assert len({x[1] for x in te_ordered}) == 108, "Duplicate Telugu temple slug"

    hi_counts = dict(Counter(x[0] for x in hi_ordered))
    te_counts = dict(Counter(x[0] for x in te_ordered))

    catalog: dict[str, Any] = {
        "summary": {
            "hindi_total": 108,
            "telugu_total": 108,
            "batches_per_channel": 18,
            "temples_per_batch_per_channel": 6,
            "hindi_deity_counts": hi_counts,
            "telugu_deity_counts": te_counts,
        },
        "hindi_108": [],
        "telugu_108": [],
    }

    for lang, ordered, ch_folder, key_name in (
        ("hi", hi_ordered, "GurukulaDesh_Hindi", "hindi_108"),
        ("te", te_ordered, "GurukulaDesham_Telugu", "telugu_108"),
    ):
        for idx, entry in enumerate(ordered, start=1):
            batch_num = ((idx - 1) // 6) + 1
            deity_key, slug, place_local, state_local, en_name, wiki_title, hook_local = entry
            if idx == 1:
                ep_folder = "ep01_kashi" if lang == "hi" else "ep01_tirumala"
                ep_dir = work_root / ("gurukuladesh_ep01_kashi" if lang == "hi" else "gurukuladesham_ep01_tirumala")
                ep_id = "GurukulaDesh_Ep01_KashiVishwanath" if lang == "hi" else "GurukulaDesham_Ep01_Tirumala"
                drive_folder = f"gdrive:GuruKulaDesam/Regional_Channels/{ch_folder}/Ep01_{'KashiVishwanath' if lang == 'hi' else 'Tirumala'}"
            elif idx == 2:
                ep_folder = "Ep02_Somnath" if lang == "hi" else "Ep02_Srisailam"
                ep_dir = work_root / ch_folder / "Temple_History" / ep_folder
                ep_id = "GurukulaDesh_Ep02_Somnath" if lang == "hi" else "GurukulaDesham_Ep02_Srisailam"
                drive_folder = f"gdrive:GuruKulaDesam/Regional_Channels/{ch_folder}/Temple_History/{ep_folder}"
            else:
                ep_folder = f"Ep{idx:03d}_{slug}"
                ep_dir = work_root / ch_folder / "Temple_History" / ep_folder
                manifest, yt_meta = build_20beat_manifest(lang, idx, batch_num, entry)
                ep_id = manifest["episode_id"]
                drive_folder = f"gdrive:GuruKulaDesam/Regional_Channels/{ch_folder}/Temple_History/{ep_folder}"
                if stage_manifests and not list(ep_dir.glob("*.published.json")):
                    ep_dir.mkdir(parents=True, exist_ok=True)
                    m_path = ep_dir / f"manifest_{lang}.json"
                    meta_path = ep_dir / f"{ep_id}_youtube_metadata.json"
                    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    meta_path.write_text(json.dumps(yt_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            catalog[key_name].append({
                "ep_num": idx,
                "batch_num": batch_num,
                "deity_group": deity_key,
                "episode_id": ep_id,
                "channel": "@gurukuladesh" if lang == "hi" else "@gurukuladesham",
                "language_code": lang,
                "series_key": "temple_history",
                "place_local": place_local,
                "temple_name_en": en_name,
                "state_local": state_local,
                "ep_dir": str(ep_dir),
                "manifest_path": str(ep_dir / f"manifest_{lang}.json"),
                "meta_path": str(ep_dir / f"{ep_id}_youtube_metadata.json"),
                "drive_folder": drive_folder,
                "master_mp4_name": f"{ep_id}_V4_Master.mp4",
                "thumb_jpg_name": f"{ep_id}_Thumbnail_v2.jpg",
            })

    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    out_json = CATALOG_DIR / "regional_108_temples_6deities_catalog.json"
    out_json.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# 108 Temples × 6 Deities Master Plan (`@gurukuladesh` Hindi & `@gurukuladesham` Telugu)",
        "",
        "## Deity Distribution (Non-Equal Proportions)",
        "| Deity Group | Hindi (`@gurukuladesh`) | Telugu (`@gurukuladesham`) |",
        "| :--- | :---: | :---: |",
    ]
    for dk in ("shiva", "vishnu", "shakti", "ganesha", "hanuman_skanda", "surya_brahma_navagraha"):
        md_lines.append(f"| `{dk}` | {hi_counts.get(dk, 0)} | {te_counts.get(dk, 0)} |")
    md_lines.append(f"| **Total** | **108** | **108** |")
    md_lines.extend(["", "## 18 Batches (6 Temples per Channel per Batch)", "Each batch interleaves all 6 deities proportionally."])
    out_md = CATALOG_DIR / "Regional_108_Temples_6_Deities_Master_Plan.md"
    out_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"[108-Temple Catalog] Hindi={hi_counts} (108) | Telugu={te_counts} (108)", flush=True)
    print(f"[108-Temple Catalog] Saved {out_json} & {out_md}", flush=True)
    return catalog


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-root", default=str(DEFAULT_WORK_ROOT))
    ap.add_argument("--no-stage", action="store_true")
    args = ap.parse_args()
    generate_all_108(Path(args.work_root), stage_manifests=not args.no_stage)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Daily Community Post -> Spoken Conversational Tamil Video Series Builder
=========================================================================
Transforms all daily Community Post series into causal, respectful, spoken
conversational Tamil V4 20-beat video episode packages (`Intro` + 5 Acts x 4 Beats
+ 4 `Interlude`s + `Outro`):

  1. `nandri_maravom`   -> `@guru-kula-desam` ("நன்றி மறவோம்!")
  2. `innal_nannal`     -> `@guru-kula-desam` ("இந்நாள், நன்னாள்!")
  3. `arivom_araneri`   -> `@guru-kula-desam` ("அறிவோம், அறநெறி!")
  4. `tdl_daily_guide`  -> `@TamilDailyLife`   ("இன்றைய வாழ்வியல் வழிகாட்டி!")

Strict Invariants:
  - Direct Opening (B01): `<தொடர் பெயர்>! தொடரில் இன்று நாம், <தலைப்பு> பார்க்கலாம்.`
  - Zero dragged greetings, zero bookish bullet-gerund prose, zero colons/dashes in speech
  - Strict ElevenLabs `eleven_v4` @ `91%` (`+8%` over `84%`, `build_temple_v4_package.py` + SHA-256 TTS cache)
  - Strict Zero-CTA (`assert_zero_cta`) across spoken text, callouts, titles, descriptions
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = Path(__file__).resolve().parent
LOCAL_ROOT = Path("/home/shishyan/GuruKulaDesam_Local")
V4_BUILDER_PY = TOOLS_DIR / "build_temple_v4_package.py" if (TOOLS_DIR / "build_temple_v4_package.py").exists() else (LOCAL_ROOT / "build_temple_v4_package.py")
VENV_PY = LOCAL_ROOT / ".venv" / "bin" / "python"
FONT_DONOR_DIR = LOCAL_ROOT / "ep183_chidambaram_thirukkazhippalai"
ENV_PATH = LOCAL_ROOT / ".env"

_DEFAULT_GDRIVE_ROOT = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets")
GDRIVE_ASSETS_ROOT = Path(
    os.environ.get("GKD_VIDEO_SERIES_WORK_ROOT")
    or (str(_DEFAULT_GDRIVE_ROOT) if _DEFAULT_GDRIVE_ROOT.exists() else "/tmp/gkd_video_series_work")
)
TDL_ASSETS_BASE = GDRIVE_ASSETS_ROOT / "tamil-daily-life"

NM_SPOKEN_CATALOG = REPO_ROOT / "data" / "nandri_maravom" / "nandri_maravom_spoken_video_catalog.json"
AV_SPOKEN_CATALOG = REPO_ROOT / "data" / "aalaya_vishesham" / "innal_nannal_spoken_video_catalog.json"
AA_SPOKEN_CATALOG = REPO_ROOT / "data" / "arivom_araneri" / "arivom_araneri_spoken_video_catalog.json"
DAILY_SCRIPTS_ROOT = REPO_ROOT / "data" / "daily_video_scripts"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from aalaya_vishesham_daily_series import plan_daily_temples  # noqa: E402
from nandri_maravom_daily_series import plan_daily_gratitude_posts  # noqa: E402
from tdl_astro_panchangam_builder import (  # noqa: E402
    FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA,
    RASI_NAMES_TA,
    _build_single_rasi_prediction,
    _build_womens_pooja_bullets,
    get_daily_astro_context,
    load_story_meta,
)
from tdl_women_lifestyle_builder import get_women_lifestyle_entry, load_women_lifestyle_dataset  # noqa: E402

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

SERIES_OUTPUT_DIRS = {
    "nandri_maravom": GDRIVE_ASSETS_ROOT / "VideoSeries_Nandri_Maravom",
    "innal_nannal": GDRIVE_ASSETS_ROOT / "VideoSeries_Innal_Nannal",
    "arivom_araneri": GDRIVE_ASSETS_ROOT / "VideoSeries_Arivom_Araneri",
    "tdl_daily_guide": GDRIVE_ASSETS_ROOT / "VideoSeries_TDL_Daily_Guide",
}

SERIES_PLAYLIST_TITLES = {
    "nandri_maravom": "நன்றி மறவோம்! | தினசரி தெய்வ நன்றி & கடன் நிவர்த்தி வழிபாடு",
    "innal_nannal": "இந்நாள், நன்னாள்! | தினசரி ஆலய அபிஷேக & தரிசன வழிகாட்டி",
    "arivom_araneri": "அறிவோம், அறநெறி! | தினசரி புராண வாழ்வியல் அறம்",
    "tdl_daily_guide": "தினசரி பஞ்சாங்கம், ராசி பலன் & இல்லற வழிகாட்டி",
}

SERIES_OPENERS = {
    "nandri_maravom": "நன்றி மறவோம்! தொடரில் இன்று நாம்,",
    "innal_nannal": "இந்நாள், நன்னாள்! தொடரில் இன்று நாம்,",
    "arivom_araneri": "அறிவோம், அறநெறி! தொடரில் இன்று நாம்,",
    "tdl_daily_guide": "இன்றைய வாழ்வியல் வழிகாட்டி! தொடரில் இன்று நாம்,",
}

TAMIL_ONES = {
    0: "",
    1: "ஒன்று",
    2: "இரண்டு",
    3: "மூன்று",
    4: "நான்கு",
    5: "ஐந்து",
    6: "ஆறு",
    7: "ஏழு",
    8: "எட்டு",
    9: "ஒன்பது",
    10: "பத்து",
    11: "பதினொன்று",
    12: "பன்னிரண்டு",
    13: "பதிமூன்று",
    14: "பதிநான்கு",
    15: "பதினைந்து",
    16: "பதினாறு",
    17: "பதினேழு",
    18: "பதினெட்டு",
    19: "பத்தொன்பது",
    20: "இருபது",
    30: "முப்பது",
}
TAMIL_TENS_STAND = {
    10: "பத்து",
    20: "இருபது",
    30: "முப்பது",
    40: "நாற்பது",
    50: "ஐம்பது",
    60: "அறுபது",
    70: "எழுபது",
    80: "எண்பது",
    90: "தொண்ணூறு",
}
TAMIL_TENS_JOIN = {
    20: "இருபத்தி",
    30: "முப்பத்தி",
    40: "நாற்பத்தி",
    50: "ஐம்பத்தி",
    60: "அறுபத்தி",
    70: "எழுபத்தி",
    80: "எண்பத்தி",
    90: "தொண்ணூற்றி",
}
TAMIL_HUNDREDS_STAND = {
    1: "நூறு",
    2: "இருநூறு",
    3: "முந்நூறு",
    4: "நானூறு",
    5: "ஐந்நூறு",
    6: "அறுநூறு",
    7: "எழுநூறு",
    8: "எண்ணூறு",
    9: "தொள்ளாயிரம்",
}
TAMIL_HUNDREDS_JOIN = {
    1: "நூற்றி",
    2: "இருநூற்றி",
    3: "முந்நூற்றி",
    4: "நானூற்றி",
    5: "ஐந்நூற்றி",
    6: "அறுநூற்றி",
    7: "எழுநூற்றி",
    8: "எண்ணூற்றி",
    9: "தொள்ளாயிரத்து",
}
TAMIL_ORDINALS = {
    1: "முதலாம் நாள்",
    2: "இரண்டாம் நாள்",
    3: "மூன்றாம் நாள்",
    4: "நான்காம் நாள்",
    5: "ஐந்தாம் நாள்",
    6: "ஆறாம் நாள்",
    7: "ஏழாம் நாள்",
    8: "எட்டாம் நாள்",
    9: "ஒன்பதாம் நாள்",
    10: "பத்தாம் நாள்",
    20: "இருபதாம் நாள்",
    30: "முப்பதாம் நாள்",
    31: "முப்பத்தி ஒன்றாம் நாள்",
    32: "முப்பத்தி இரண்டாம் நாள்",
}


def number_to_tamil_words(n: int) -> str:
    if n == 0:
        return "பூஜ்ஜியம்"
    if n in TAMIL_ONES:
        return TAMIL_ONES[n]
    if n < 100:
        tens = (n // 10) * 10
        ones = n % 10
        if ones == 0 and tens in TAMIL_TENS_STAND:
            return TAMIL_TENS_STAND[tens]
        if tens in TAMIL_TENS_JOIN:
            return f"{TAMIL_TENS_JOIN[tens]} {TAMIL_ONES[ones]}".strip()
    elif n < 1000:
        h = n // 100
        rem = n % 100
        if rem == 0:
            return TAMIL_HUNDREDS_STAND[h]
        return f"{TAMIL_HUNDREDS_JOIN[h]} {number_to_tamil_words(rem)}".strip()
    elif n < 10000:
        th = n // 1000
        rem = n % 1000
        if th == 1:
            th_word = "ஆயிரம்" if rem == 0 else "ஆயிரத்து"
        else:
            th_word = f"{TAMIL_ONES[th]} ஆயிரம்" if rem == 0 else f"{TAMIL_ONES[th]} ஆயிரத்து"
        return th_word if rem == 0 else f"{th_word} {number_to_tamil_words(rem)}".strip()
    return str(n)


def tamil_day_ordinal_ta(n: int) -> str:
    if n in TAMIL_ORDINALS:
        return TAMIL_ORDINALS[n]
    return f"{number_to_tamil_words(n)}ஆம் நாள்".replace(" ", " ") if n < 20 else f"{number_to_tamil_words(n)}ஆம் நாள்"


def build_spoken_panchangam_beat_ta(date_str: str) -> str:
    ctx = get_daily_astro_context(date_str)
    day_ord = tamil_day_ordinal_ta(int(ctx["tamil_day"]))
    if int(ctx["tamil_day"]) == 28:
        day_ord = "இருபத்தி எட்டாம் நாள்"
    yogam_short = ctx["yogam_ta"].split("(")[0].strip()
    if yogam_short.endswith("ம்"):
        yogam_join = yogam_short[:-2] + "மும்"
    else:
        yogam_join = yogam_short + "ம்"
    return (
        f"இன்று {ctx['m_ta']} {day_ord}, {ctx['wd_ta']}. "
        f"{ctx['paksha_ta']} {ctx['tithi_ta']} திதியும் {ctx['nak_ta']} நட்சத்திரமும் "
        f"{yogam_join} இணைந்த மிக அழகான நன்னாள்."
    )


def _read_env_dict() -> dict[str, str]:
    out = dict(os.environ)
    if ENV_PATH.exists():
        for raw in ENV_PATH.read_text(encoding="utf-8").splitlines():
            raw = raw.strip()
            if "=" in raw and not raw.startswith("#"):
                k, v = raw.split("=", 1)
                out.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return out


def clean_spoken_punctuation(text: str) -> str:
    t = text.strip()
    t = re.sub(r"\s*[—–]\s*", ", ", t)
    t = re.sub(r"\s+-\s+", ", ", t)
    t = re.sub(r"(\d+)\s*-\s*ஆம்", r"\1ஆம்", t)
    t = re.sub(r"-", " ", t)
    t = re.sub(r"\s*[:;]\s*", ", ", t)
    t = re.sub(r"[()\[\]/•|]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip(" ,")


def _spokenize_rasi_line(rasi_name: str, pred: str) -> str:
    """Turn structured 'Rasi: msg | அதிர்ஷ்ட நிறம்: Color | வழிபாடு: Tag.' into concise conversational spoken Tamil."""
    parts = [p.strip(" .") for p in pred.split("|")]
    main_msg = parts[0] if parts else pred
    if ";" in main_msg:
        # Keep the crisp astrological core without long lead-in padding so 3 Rasis stay ~260 chars
        segs = [s.strip() for s in main_msg.split(";") if s.strip()]
        main_msg = segs[1] if len(segs) >= 2 and "செயல்படும் நாள்" in segs[0] else segs[0]
    if "நேயர்கள்" in main_msg:
        main_msg = main_msg.split("என்பதால்")[-1].strip()
    color_str = ""
    worship_str = ""
    for p in parts[1:]:
        if "நிறம்" in p and ":" in p:
            color_str = p.split(":", 1)[1].strip()
        elif "வழிபாடு" in p and ":" in p:
            worship_str = p.split(":", 1)[1].strip()
    prefix = "மகரம்"  # just formatting below
    if "சந்திராஷ்டமம்" in pred:
        main_msg = f"இன்று சந்திராஷ்டமம் என்பதால் நிதானம் தேவை, {worship_str}"
    elif worship_str and color_str:
        main_msg = f"{main_msg}, {worship_str}, நிறம் {color_str}"
    return clean_spoken_punctuation(f"{rasi_name}: {main_msg}.")


def _replace_digits_with_tamil(text: str) -> str:
    def _repl_time(m: re.Match[str]) -> str:
        hh = int(m.group(1))
        mm = int(m.group(2))
        if mm == 0:
            return f"{number_to_tamil_words(hh)} மணி"
        return f"{number_to_tamil_words(hh)} மணி {number_to_tamil_words(mm)} நிமிடம்"
    t = re.sub(r"\b(\d{1,2}):(\d{2})\b", _repl_time, text)
    t = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "", t)
    def _repl_ord(m: re.Match[str]) -> str:
        val = int(m.group(1))
        if 1 <= val <= 32:
            return tamil_day_ordinal_ta(val).removesuffix(" நாள்")
        return f"{number_to_tamil_words(val)} ஆம்"
    t = re.sub(r"(\d{1,2})\s*-?\s*ஆம்", _repl_ord, t)
    def _repl_num(m: re.Match[str]) -> str:
        val = int(m.group(0))
        return number_to_tamil_words(val) if 0 <= val <= 9999 else m.group(0)
    return re.sub(r"\d+", _repl_num, t)


def assert_zero_cta_and_schema(manifest: dict[str, Any], series_key: str) -> None:
    beats = manifest["beats"]
    interludes = manifest["interludes"]
    assert len(beats) == 20, f"Expected 20 beats, got {len(beats)} in {manifest['episode_id']}"
    assert len(interludes) == 4, f"Expected 4 interludes, got {len(interludes)} in {manifest['episode_id']}"

    b01 = beats[0]["spoken_tamil"].strip()
    expected_prefix = SERIES_OPENERS[series_key]
    assert b01.startswith(expected_prefix), (
        f"B01 in {manifest['episode_id']} must start with {expected_prefix!r}, got {b01!r}"
    )
    assert "பார்க்கலாம்" in b01, f"B01 in {manifest['episode_id']} must end/contain 'பார்க்கலாம்': {b01!r}"

    fields: list[str] = []
    for b in beats:
        fields.extend([b.get("spoken_tamil", ""), b.get("on_screen_callout_ta", "")])
    for it in interludes:
        fields.extend([it.get("title_ta", ""), it.get("callout", ""), it.get("caption", "")])
    combined = " ".join(fields).lower()
    for kw in FORBIDDEN_PROMO_TOKENS:
        pat = r"(?:^|[\s.,!?;:\"'•—|#(\[])" + re.escape(kw.lower())
        if re.search(pat, combined):
            raise AssertionError(f"Zero-CTA violation in {manifest['episode_id']}: found {kw!r}")


def _copy_runtime_assets(ep_dir: Path) -> None:
    ep_dir.mkdir(parents=True, exist_ok=True)
    fonts_dst = ep_dir / "fonts"
    repo_fonts = REPO_ROOT / "data" / "fonts"
    src_fonts = repo_fonts if (repo_fonts / "NotoSansTamil-Black.ttf").exists() else (FONT_DONOR_DIR / "fonts")
    if not fonts_dst.exists() and src_fonts.exists():
        shutil.copytree(src_fonts, fonts_dst)
    logo_dst = ep_dir / "GuruKulaDesam.png"
    repo_logo = REPO_ROOT / "data" / "brand" / "GuruKulaDesam.png"
    src_logo = repo_logo if repo_logo.exists() else (FONT_DONOR_DIR / "GuruKulaDesam.png")
    if not logo_dst.exists() and src_logo.exists():
        shutil.copy2(src_logo, logo_dst)


def _call_gemini_json(prompt: str) -> dict[str, Any] | None:
    env = _read_env_dict()
    api_key = env.get("GEMINI_API_KEY") or env.get("GOOGLE_API_KEY")
    if not api_key:
        return None
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.35},
    }).encode("utf-8")
    for wait_sec in (0, 2, 5, 10):
        if wait_sec:
            time.sleep(wait_sec)
        for model_name in ("gemini-2.5-flash", "gemini-2.0-flash"):
            try:
                req = urllib.request.Request(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}",
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=90) as resp:
                    res_json = json.loads(resp.read().decode("utf-8"))
                raw_txt = res_json["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(raw_txt)
            except Exception as exc:
                print(f"  [Gemini notice {model_name}] {exc}", flush=True)
    return None


def load_preauthored_manifest(date_str: str, series_key: str) -> dict[str, Any] | None:
    p = DAILY_SCRIPTS_ROOT / date_str[:7] / date_str / f"{series_key}_manifest.json"
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if len(data.get("beats", [])) == 20 and len(data.get("interludes", [])) == 4:
                return data
        except Exception:
            pass
    return None


def _lookup_arivom_catalog_entry(date_str: str, title_ta: str) -> dict[str, Any] | None:
    if not AA_SPOKEN_CATALOG.exists():
        return None
    try:
        rows = json.loads(AA_SPOKEN_CATALOG.read_text(encoding="utf-8"))
    except Exception:
        return None
    mmdd = date_str[5:10]
    for row in rows:
        if row.get("date") == date_str:
            return row
    for row in rows:
        if row.get("mm_dd") == mmdd or row.get("title_ta") == title_ta:
            return row
    return None


def _polish_beats_and_interludes(
    beats_in: list[dict[str, Any]],
    interludes_in: list[dict[str, Any]],
    series_key: str,
    b01_spoken: str,
    b02_spoken: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    motions = ["push_in_soft", "pan_lr", "tilt_up", "pull_back"]
    beats: list[dict[str, Any]] = []
    for idx in range(20):
        raw_b = beats_in[idx] if idx < len(beats_in) else {}
        bid = f"B{idx+1:02d}"
        spoken = _replace_digits_with_tamil(clean_spoken_punctuation(str(raw_b.get("spoken_tamil", ""))))
        if idx == 0:
            spoken = _replace_digits_with_tamil(clean_spoken_punctuation(b01_spoken))
        elif idx == 1:
            spoken = _replace_digits_with_tamil(clean_spoken_punctuation(b02_spoken))
        if not spoken.endswith((".", "!", "?")):
            spoken += "."
        gp = str(raw_b.get("gflow_prompt", "")).strip()
        if not gp:
            gp = "Widescreen cinema still, photorealistic South Indian sacred temple architecture at golden hour, warm brass oil lamps, glowing stone sanctum"
        if "zero text" not in gp.lower():
            gp = gp.rstrip(".") + ", pure visual scene without any text, letters, watermarks, or UI icons."
        beats.append({
            "beat_id": bid,
            "index": idx + 1,
            "act": f"Act {(idx // 4) + 1}",
            "act_ta": str(raw_b.get("act_ta", f"பகுதி {(idx // 4) + 1}")).strip(),
            "camera_motion": str(raw_b.get("camera_motion") or motions[idx % len(motions)]),
            "on_screen_callout_ta": str(raw_b.get("on_screen_callout_ta", "")).strip() or "குரு குல தேசம்",
            "spoken_tamil": spoken,
            "gflow_prompt": gp,
        })

    expected_after = [("B04", "INT_01", "Act 2", "B05", "push_in_soft"),
                      ("B08", "INT_02", "Act 3", "B09", "pan_lr"),
                      ("B12", "INT_03", "Act 4", "B13", "push_in_soft"),
                      ("B16", "INT_04", "Act 5", "B17", "pan_lr")]
    interludes: list[dict[str, Any]] = []
    for idx, (after_b, iid, act, src_b, cam) in enumerate(expected_after):
        raw_it = interludes_in[idx] if idx < len(interludes_in) else {}
        callout = str(raw_it.get("callout") or raw_it.get("title_ta") or f"{beats[(idx+1)*4]['act_ta']}!").strip()
        interludes.append({
            "after_beat_id": after_b,
            "beat_id": iid,
            "act": act,
            "act_ta": str(raw_it.get("act_ta") or beats[(idx + 1) * 4]["act_ta"]).strip(),
            "asset_source_id": src_b,
            "camera_motion": cam,
            "title_ta": callout,
            "callout": callout,
            "caption": str(raw_it.get("caption") or callout).strip(),
            "subtitle_ta": "குரு குல தேசம் • தெய்வீக இசைத் தியானம்",
        })
    return beats, interludes


def build_nandri_maravom_episode(date_str: str, force_refresh: bool = False) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    d = datetime.date.fromisoformat(date_str)
    plan = plan_daily_gratitude_posts(d, 1, max_per_day=1)
    deity_id = plan[0]["slots"][0]["deity"]["deity_id"]
    ctx = plan[0]["astro"]

    catalog = json.loads(NM_SPOKEN_CATALOG.read_text(encoding="utf-8"))
    by_id = {x["deity_id"]: x for x in catalog}
    entry = by_id[deity_id]

    panch_spoken = build_spoken_panchangam_beat_ta(date_str)
    short_ta = entry["short_title_ta"]
    ep_slug = f"{date_str}_{deity_id}"
    ep_dir = SERIES_OUTPUT_DIRS["nandri_maravom"] / ep_slug

    pre_manifest = None if force_refresh else load_preauthored_manifest(date_str, "nandri_maravom")
    if pre_manifest is not None:
        manifest = pre_manifest
    else:
        beats = json.loads(json.dumps(entry["beats"]))
        for b in beats:
            b["spoken_tamil"] = b["spoken_tamil"].replace("{panchangam_spoken_ta}", "").strip()
            if b["beat_id"] == "B02":
                tail = b["spoken_tamil"]
                b["spoken_tamil"] = f"{panch_spoken} {tail}".strip() if tail else panch_spoken
            b["spoken_tamil"] = _replace_digits_with_tamil(clean_spoken_punctuation(b["spoken_tamil"]))

        manifest = {
            "episode_id": f"NM_{date_str}_{deity_id}",
            "series_key": "nandri_maravom",
            "series_name_ta": "நன்றி மறவோம்!",
            "target_channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
            "channel": "@guru-kula-desam",
            "temple_place_ta": short_ta,
            "temple_name_ta": entry["episode_title_ta"],
            "temple_name_en": f"Nandri Maravom - {deity_id} ({date_str})",
            "notch_pill_title_ta": f"நன்றி மறவோம்! • {short_ta}",
            "intro_blessing_ta": entry.get("intro_blessing_ta", "சிவாய நம!"),
            "outro_act_ta": "தெய்வத் துதி",
            "outro_02_callout": "திருமுறைத் தேவாரப் பதிகம்",
            "district": f"Panchangam Daily Series ({date_str})",
            "wikimedia_search_queries": [entry.get("wikimedia_search_query", "Chola bronze Shiva South India")],
            "real_photo_beat_ids": ["B01", "B05", "B09", "B14"],
            "outro_assets": ["B01", "B03", "B05", "B07", "B09", "B12", "B14", "B17", "B20"],
            "interludes": entry["interludes"],
            "beats": beats,
        }
    assert_zero_cta_and_schema(manifest, "nandri_maravom")

    hook = entry["hook_ta"].rstrip("! ")
    title = f"{hook}! | நன்றி மறவோம் • {short_ta}"
    base_short = re.sub(r"\s*(நன்றி\s*வழிபாடு|நன்றி|வழிபாடு)\s*$", "", short_ta).strip() or short_ta
    if len(title) > 95:
        title = f"{base_short} நன்றி வழிபாடும் மந்திரமும்! | {ctx['wd_ta']}"
    title = title[:95].strip()
    desc = (
        f"நன்றி மறவோம்! | {entry['episode_title_ta']} ({ctx['greg_date_ta']} • {ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']})\n\n"
        f"{panch_spoken}\n\n"
        f"• {manifest['interludes'][0]['title_ta']}\n"
        f"• {manifest['interludes'][1]['title_ta']}\n"
        f"• {manifest['interludes'][2]['title_ta']}\n"
        f"• {manifest['interludes'][3]['title_ta']}\n\n"
        f"குரு குல தேசம் (GuruKulaDesam) — நன்றி மறவோம்! தினசரி தெய்வ நன்றி & கடன் நிவர்த்தி வழிபாட்டுத் தொடர் ({date_str})\n\n"
        f"பகுதிகள் (Chapters):\n"
        f"00:00 அறிமுகம், வரலாறு & எளிய நன்றி வழிபாடு\n\n"
        f"#NandriMaravom #நன்றிமறவோம் #TamilDevotional #Panchangam #GuruKulaDesam"
    )
    meta = {
        "target_channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "series_key": "nandri_maravom",
        "series_name_ta": "நன்றி மறவோம்!",
        "playlist_title": SERIES_PLAYLIST_TITLES["nandri_maravom"],
        "date": date_str,
        "item_id": deity_id,
        "title": title,
        "description": desc,
        "tags": [
            "நன்றி மறவோம்", "Nandri Maravom", short_ta, entry["episode_title_ta"],
            ctx["wd_ta"], ctx["nak_ta"], "Tamil Panchangam", "Tamil Devotional",
            "Guru Kula Desam", "குரு குல தேசம்",
        ],
        "categoryId": "27",
        "privacyStatus": "public",
        "defaultLanguage": "ta",
        "defaultAudioLanguage": "ta",
        "madeForKids": False,
        "containsSyntheticMedia": True,
    }
    return ep_dir, manifest, meta


def build_innal_nannal_episode(date_str: str, force_refresh: bool = False) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    d = datetime.date.fromisoformat(date_str)
    plan = plan_daily_temples(d, 1, max_per_day=2)
    temple_id = plan[0]["slots"][0]["temple"]["temple_id"]
    ctx = plan[0]["astro"]

    catalog = json.loads(AV_SPOKEN_CATALOG.read_text(encoding="utf-8"))
    by_id = {x["temple_id"]: x for x in catalog}
    entry = by_id[temple_id]

    panch_spoken = build_spoken_panchangam_beat_ta(date_str)
    short_ta = entry["short_title_ta"]
    ep_slug = f"{date_str}_{temple_id}"
    ep_dir = SERIES_OUTPUT_DIRS["innal_nannal"] / ep_slug

    pre_manifest = None if force_refresh else load_preauthored_manifest(date_str, "innal_nannal")
    if pre_manifest is not None:
        manifest = pre_manifest
    else:
        beats = json.loads(json.dumps(entry["beats"]))
        for b in beats:
            b["spoken_tamil"] = b["spoken_tamil"].replace("{panchangam_spoken_ta}", "").strip()
            if b["beat_id"] == "B02":
                tail = b["spoken_tamil"]
                b["spoken_tamil"] = f"{panch_spoken} {tail}".strip() if tail else panch_spoken
            b["spoken_tamil"] = _replace_digits_with_tamil(clean_spoken_punctuation(b["spoken_tamil"]))

        manifest = {
            "episode_id": f"IN_{date_str}_{temple_id}",
            "series_key": "innal_nannal",
            "series_name_ta": "இந்நாள், நன்னாள்!",
            "target_channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
            "channel": "@guru-kula-desam",
            "temple_place_ta": short_ta,
            "temple_name_ta": entry["temple_name_ta"],
            "temple_name_en": entry["temple_name_en"],
            "notch_pill_title_ta": f"இந்நாள், நன்னாள்! • {short_ta}",
            "intro_blessing_ta": entry.get("intro_blessing_ta", "சிவாய நம!"),
            "outro_act_ta": "தேவாரப் பதிகம்",
            "outro_02_callout": f"{short_ta} திருவருள் தரிசனம்",
            "district": f"Daily Temple Guide ({date_str})",
            "canonical_source_url": entry.get("wikipedia_url", ""),
            "wikimedia_search_queries": [entry.get("wikimedia_search_query", entry["temple_name_en"])],
            "real_photo_beat_ids": ["B01", "B02", "B05", "B09", "B13", "B17"],
            "outro_assets": ["B01", "B03", "B05", "B07", "B09", "B12", "B15", "B17", "B20"],
            "interludes": entry["interludes"],
            "beats": beats,
        }
    assert_zero_cta_and_schema(manifest, "innal_nannal")

    headline = entry["vishesham_headline_ta"].rstrip("! ")
    title = f"{headline}! | இந்நாள் நன்னாள் • {short_ta}"
    if len(title) > 95:
        title = f"{short_ta} சிறப்பு பூஜை, நேரங்கள் & வழிகாட்டி! | இந்நாள் நன்னாள்"
    title = title[:95].strip()
    desc = (
        f"இந்நாள், நன்னாள்! | {entry['temple_name_ta']} ({entry['temple_name_en']})\n"
        f"{ctx['greg_date_ta']} • {ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']}\n\n"
        f"{panch_spoken}\n\n"
        f"• {manifest['interludes'][0]['title_ta']}\n"
        f"• {manifest['interludes'][1]['title_ta']}\n"
        f"• {manifest['interludes'][2]['title_ta']}\n"
        f"• {manifest['interludes'][3]['title_ta']}\n\n"
        f"குரு குல தேசம் (GuruKulaDesam) — இந்நாள், நன்னாள்! தினசரி ஆலய அபிஷேக, பூஜை நேரங்கள், சீட்டு மற்றும் பயண வழிகாட்டி ({date_str})\n\n"
        f"பகுதிகள் (Chapters):\n"
        f"00:00 ஆலய சிறப்பு, பூஜை நேரங்கள் & தரிசன வழிகாட்டி\n\n"
        f"ஆதாரம்: {entry.get('wikipedia_url', '')}\n\n"
        f"#InnalNannal #இந்நாள்நன்னாள் #TamilNaduTemples #TempleGuide #GuruKulaDesam"
    )
    meta = {
        "target_channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "series_key": "innal_nannal",
        "series_name_ta": "இந்நாள், நன்னாள்!",
        "playlist_title": SERIES_PLAYLIST_TITLES["innal_nannal"],
        "date": date_str,
        "item_id": temple_id,
        "title": title,
        "description": desc,
        "tags": [
            "இந்நாள் நன்னாள்", "Innal Nannal", short_ta, entry["temple_name_ta"],
            entry["temple_name_en"], "Temple Timings", "Abhishekam", "Tamil Nadu Temples",
            "Guru Kula Desam", "குரு குல தேசம்",
        ],
        "categoryId": "27",
        "privacyStatus": "public",
        "defaultLanguage": "ta",
        "defaultAudioLanguage": "ta",
        "madeForKids": False,
        "containsSyntheticMedia": True,
    }
    return ep_dir, manifest, meta


def _structured_arivom_fallback(
    title_ta: str,
    short_ta: str,
    purana_src: str,
    story_summary: str,
    moral_action: str,
    temple_ta: str,
    ctx: dict[str, Any],
    b01_target: str,
    panch_spoken: str,
) -> dict[str, Any]:
    clean_title = clean_spoken_punctuation(title_ta)
    clean_src = clean_spoken_punctuation(purana_src)
    clean_summary = clean_spoken_punctuation(story_summary)
    clean_moral = clean_spoken_punctuation(moral_action)
    clean_temple = clean_spoken_punctuation(temple_ta)
    summary_parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_summary) if s.strip()]
    moral_parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_moral) if s.strip()]
    s1 = summary_parts[0] if summary_parts else f"{clean_title} என்ற உயர்ந்த வரலாறு {clean_src} நூலில் இடம்பெற்றுள்ளது."
    s2 = summary_parts[1] if len(summary_parts) > 1 else f"பக்தியும் நேர்மையும் எத்தகைய சூழலிலும் மனிதனை உயர்த்தும் என்பதை இந்த நிகழ்வு காட்டுகிறது."
    m1 = moral_parts[0] if moral_parts else "தூய உள்ளமும் அன்பும் எப்போதும் இறைவனுக்குப் பிரியமானவை."
    m2 = moral_parts[1] if len(moral_parts) > 1 else "இன்று குடும்பத்தினரிடமும் உடன் பணிபுரிபவர்களிடமும் பொறுமையோடும் நன்றியோடும் நடந்துகொள்ளுங்கள்."

    raw_beats = [
        {"act_ta": "நேரடித் தொடக்கம்", "on_screen_callout_ta": short_ta, "spoken_tamil": b01_target,
         "gflow_prompt": f"Widescreen cinema still, ancient South Indian temple sanctum corridor illuminated by dawn lamps, palm-leaf manuscripts of {purana_src}"},
        {"act_ta": "நன்னாள் குறிப்பு", "on_screen_callout_ta": f"{ctx['m_ta']} • {ctx['wd_ta']}", "spoken_tamil": panch_spoken,
         "gflow_prompt": "Widescreen cinema still, serene South Indian brass vilakku lamps glowing in morning mist"},
        {"act_ta": "புராணப் பின்னணி", "on_screen_callout_ta": clean_src[:32], "spoken_tamil": f"நம் முன்னோர்கள் போற்றிப் பாதுகாத்த {clean_src} தரும் இந்த வரலாறு, வாழ்க்கையில் தெளிவும் மன உறுதியும் தரவல்லது.",
         "gflow_prompt": "Widescreen cinema still, traditional South Indian temple hall with carved granite pillars and golden dawn rays"},
        {"act_ta": "தலச் சிறப்பு", "on_screen_callout_ta": clean_temple[:32], "spoken_tamil": f"{clean_temple} திருத்தல மரபோடும் தென்னிந்திய பக்தி நெறியோடும் இணைந்த இந்த நிகழ்வு மிகுந்த உணர்ச்சிப்பூர்வமானது.",
         "gflow_prompt": f"Widescreen cinema still, majestic South Indian stone temple gopuram reflecting in a sacred tank beside jasmine garlands depicting {temple_ta}"},
        {"act_ta": "கதைத் தொடக்கம்", "on_screen_callout_ta": "வரலாற்றின் ஆரம்பம்", "spoken_tamil": s1,
         "gflow_prompt": f"Widescreen cinema still, classical South Indian sacred heritage scene illustrating the opening of {title_ta}"},
        {"act_ta": "மன உறுதி", "on_screen_callout_ta": "பக்தியின் ஆழம்", "spoken_tamil": s2,
         "gflow_prompt": f"Widescreen cinema still, serene devotee figure in warm dawn temple light contemplating dharma and devotion for {title_ta}"},
        {"act_ta": "சோதனையும் பொறுமையும்", "on_screen_callout_ta": "நேர்மைக் கவசம்", "spoken_tamil": "வாழ்க்கையில் சோதனைகள் வரும்போது தடுமாறாமல், உண்மையையும் கடமையையும் உறுதியாகப் பற்றிக்கொண்டதே இந்த வரலாற்றின் மையப் பகுதி.",
         "gflow_prompt": "Widescreen cinema still, quiet twilight stone mandapam illuminated by steady brass ghee lamps amidst subtle temple incense"},
        {"act_ta": "தூய உள்ளம்", "on_screen_callout_ta": "உள்ளன்பே வழிபாடு", "spoken_tamil": "வெளிப்புற ஆடம்பரங்களை விட, கபடமற்ற உள்ளன்பும் பணிவுமே இறைவனின் திருவருளை விரைவில் ஈர்த்துத் தருகின்றன.",
         "gflow_prompt": "Widescreen cinema still, humble brass lamp glowing softly beside fresh lotus and bilva petals on ancient temple steps"},
        {"act_ta": "திருப்புமுனை", "on_screen_callout_ta": "தெய்வத் திருவருள்", "spoken_tamil": "உள்ளத்தின் தூய்மை முழுமை அடைந்த தருணத்தில், இறைவன் தாமே முன்வந்து அருள்புரிந்த காட்சி நமக்கெல்லாம் நம்பிக்கை தருகிறது.",
         "gflow_prompt": f"Widescreen cinema still, radiant golden divine illumination filling a South Indian temple sanctum depicting {title_ta}"},
        {"act_ta": "அருள் காட்சி", "on_screen_callout_ta": "நல்லோர்க்குத் துணை", "spoken_tamil": "நல்வழியில் நிற்பவர்களுக்குப் பிரபஞ்சமும் தெய்வ அருளும் எதிர்பாராத விதத்தில் கைகொடுத்துக் காப்பாற்றும் என்பது சத்தியம்.",
         "gflow_prompt": "Widescreen cinema still, glowing golden sunrise rays cascading over sacred temple stone sculptures and lotus offerings"},
        {"act_ta": "பணிவும் ஞானமும்", "on_screen_callout_ta": "ஞானத் தெளிவு", "spoken_tamil": "துன்பமோ தடைகளோ நம்மைப் புடம்போட்டுப் பக்குவப்படுத்த வருகின்றனவே தவிர, நம்மை வீழ்த்த அல்ல என்ற தெளிவு இங்கு பிறக்கிறது.",
         "gflow_prompt": "Widescreen cinema still, ancient South Indian temple library shelf of preserved palm-leaf scrolls glowing in warm lamp light"},
        {"act_ta": "பக்திப் பரவசம்", "on_screen_callout_ta": "திருவருள் நிறைவு", "spoken_tamil": f"{clean_title} காட்டும் இந்த அறநெறி, தலைமுறைகள் கடந்தும் நம் தமிழ் மரபில் ஒளிவிளக்காக நின்று வழிகாட்டுகிறது.",
         "gflow_prompt": "Widescreen cinema still, traditional lamp procession along a tranquil South Indian granite praharam at dusk"},
        {"act_ta": "வாழ்வியல் அறம்", "on_screen_callout_ta": "மையப் பாடம்", "spoken_tamil": m1,
         "gflow_prompt": "Widescreen cinema still, peaceful traditional South Indian home veranda with warm brass lamp and white kolam at dawn"},
        {"act_ta": "குடும்ப நலம்", "on_screen_callout_ta": "இல்லறப் பண்பு", "spoken_tamil": m2,
         "gflow_prompt": "Widescreen cinema still, serene South Indian household pooja shelf adorned with flowers, sandalwood, and silver deepam"},
        {"act_ta": "பணி நெறி", "on_screen_callout_ta": "நேர்மை & உழைப்பு", "spoken_tamil": "நாம் செய்யும் தொழிலோ பணியோ சிறியதோ பெரியதோ, அதில் நேர்மையும் மனநிறைவும் இருந்தால் குடும்பத்தில் அமைதி பெருகும்.",
         "gflow_prompt": "Widescreen cinema still, sunlit traditional Tamil study desk with palm-leaf notes, brass pen stand, and gentle morning breeze"},
        {"act_ta": "சினம் தவிர்த்தல்", "on_screen_callout_ta": "அமைதிப் பேச்சு", "spoken_tamil": "சிறு கோபத்திலும் அவசரத்திலும் வார்த்தைகளை விடாமல், சற்று நிதானித்துப் பேசுவதே பெரிய மனச்சிக்கல்களைத் தவிர்க்கும்.",
         "gflow_prompt": "Widescreen cinema still, tranquil courtyard water kalasha surrounded by fragrant jasmine blossoms in soft morning light"},
        {"act_ta": "இன்றைய பயிற்சி", "on_screen_callout_ta": "எளிய நற்செயல்", "spoken_tamil": "இன்று காலை எழுந்ததும் ஐந்து நிமிடம் அமைதியாக இறைவனை நினைத்து, ஒருவருக்காவது உதவும் நல்ல சிந்தனையோடு நாளைத் தொடங்குங்கள்.",
         "gflow_prompt": "Widescreen cinema still, single glowing ghee flame in an ornate brass lamp against a deep tranquil sanctum backdrop"},
        {"act_ta": "ஆலய தரிசனம்", "on_screen_callout_ta": clean_temple[:32], "spoken_tamil": f"வாய்ப்பு கிடைக்கும்போது {clean_temple} அல்லது உங்கள் ஊரில் உள்ள திருக்கோயிலுக்குச் சென்று அமைதியாக வழிபட்டு வாருங்கள்.",
         "gflow_prompt": f"Widescreen cinema still, peaceful twilight exterior of a classic Chola Dravidian temple gateway representing {temple_ta}"},
        {"act_ta": "நன்றி தியானம்", "on_screen_callout_ta": "இரவு அமைதி", "spoken_tamil": "இரவு படுக்கைக்குச் செல்லும் முன் இன்று கிடைத்த அனைத்து நன்மைகளுக்கும் இறைவனுக்கு மனதார நன்றி சொல்லி ஓய்வெடுங்கள்.",
         "gflow_prompt": "Widescreen cinema still, serene starry night above a glowing South Indian temple tower and calm water reflection"},
        {"act_ta": "நிறைவு ஆசி", "on_screen_callout_ta": "வாழ்க வளமுடன்", "spoken_tamil": "நல்லதே நினைப்போம், நல்லதே பேசுவோம், எல்லா உயிர்களுக்கும் நன்மை சேர்க்கும் அறவழியில் நடப்போம். வாழ்க வளமுடன், சிவாய நம.",
         "gflow_prompt": "Widescreen cinema still, warm golden light streaming gently across ancient granite temple lamps and blooming lotuses"},
    ]
    return {
        "short_title_ta": short_ta,
        "intro_blessing_ta": "ஓம் நமோ நாராயணாய!" if any(k in title_ta for k in ("ஆழ்வார்", "பெருமாள்", "கிருஷ்ண", "ராம", "ராமர்", "நரசிம்ம", "வாமன", "கஜேந்திர", "பிரகலாத")) else "சிவாய நம!",
        "wikimedia_search_query": f"{clean_temple} South India temple",
        "interludes": [
            {"act_ta": "கதைத் தொடக்கம்", "title_ta": f"{short_ta} புராண வரலாற்றுத் தொடக்கம்!"},
            {"act_ta": "தெய்வத் திருவருள்", "title_ta": "சோதனையும் இறைவனின் திருவருட் காட்சியும்!"},
            {"act_ta": "வாழ்வியல் அறம்", "title_ta": "அன்றாட இல்லறமும் மனத் தெளிவுப் பாடமும்!"},
            {"act_ta": "ஆலய வழிபாடு", "title_ta": f"{clean_temple[:30]} தரிசனமும் ஆசியும்!"},
        ],
        "beats": raw_beats,
    }


def build_arivom_araneri_episode(date_str: str, force_refresh: bool = False) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    ctx = get_daily_astro_context(date_str)
    meta_story = load_story_meta(date_str)
    script_path = TDL_ASSETS_BASE / date_str / f"TamilDailyLife_{date_str}_Script.md"
    raw_script = script_path.read_text(encoding="utf-8") if script_path.exists() else meta_story.get("full_script_ta", "")
    title_ta = meta_story.get("title_ta", "புராண வாழ்வியல் வரலாறு").strip()
    purana_src = meta_story.get("purana_source", "புராண வரலாறு").strip()
    temple_ta = meta_story.get("temple_where_to_go_ta", "உங்கள் அருகிலுள்ள திருக்கோயில்").strip()
    story_summary = meta_story.get("story_summary_ta", "").strip()
    moral_action = meta_story.get("moral_and_action_ta", "").strip()
    short_ta = re.split(r"[–—|:]", title_ta)[0].strip()[:34]

    ep_dir = SERIES_OUTPUT_DIRS["arivom_araneri"] / f"{date_str}_arivom_araneri"
    cached_manifest = ep_dir / "manifest.json"
    panch_spoken = build_spoken_panchangam_beat_ta(date_str)
    b01_target = f"அறிவோம், அறநெறி! தொடரில் இன்று நாம், {clean_spoken_punctuation(title_ta)} என்கிற தெய்வீக வரலாற்றையும் அதன் வாழ்வியல் அறத்தையும் பார்க்கலாம்."

    pre_manifest = None if force_refresh else load_preauthored_manifest(date_str, "arivom_araneri")
    if cached_manifest.exists() and not force_refresh:
        manifest = json.loads(cached_manifest.read_text(encoding="utf-8"))
    elif pre_manifest is not None:
        manifest = pre_manifest
    else:
        parsed = _lookup_arivom_catalog_entry(date_str, title_ta)
        if not parsed:
            prompt = f"""You are a master Tamil Purana storyteller for GuruKulaDesam (`@guru-kula-desam`).
Rewrite the following story & metadata into a rich 20-beat (5 Acts x 4 Beats: B01..B20) conversational spoken Tamil V4 video script (`~2,100-2,400` spoken chars total).

STRICT RULES:
1. B01 `spoken_tamil` MUST be EXACTLY:
{b01_target}
2. B02 `spoken_tamil` MUST be EXACTLY:
{panch_spoken}
3. Zero dragged intro greetings, zero `"அன்பான சகோதர சகோதரிகளே"`, zero `"எல்லாரும் எப்படி இருக்கீங்க"`, zero bullet dashes/colons/brackets in `spoken_tamil`, all numbers in Tamil words.
4. Acts structure:
   - Act 1 (B01..B04): Direct start, today's Panchangam, Purana source ({purana_src}) and historical/sacred setting.
   - Act 2 (B05..B08): Engaging spoken narration of the Purana story's opening & conflict.
   - Act 3 (B09..B12): Dramatic divine grace / turning point & transformation.
   - Act 4 (B13..B16): Deep psychological & family moral (`வாழ்வியல் அறம்`) applicable to everyday home & work life.
   - Act 5 (B17..B20): Practical home reflection today, visiting/meditating on `{temple_ta}`, and serene sacred blessing (`வாழ்க வளமுடன், ...`).
5. Zero CTA words (never say subscribe, like, share, bell, next episode).
6. Return valid JSON ONLY with keys:
   `short_title_ta`, `intro_blessing_ta`, `wikimedia_search_query`, `interludes` (list of 4 objects with `act_ta` and `title_ta`), `beats` (list of 20 objects with `act_ta`, `on_screen_callout_ta`, `spoken_tamil`, `gflow_prompt` widescreen 16:9 South Indian sacred photorealism ending cleanly without text/UI).

SOURCE STORY:
Title: {title_ta}
Source: {purana_src}
Summary: {story_summary}
Moral: {moral_action}
Temple: {temple_ta}
Raw Script: {raw_script}
"""
            if not ("திருமங்கையாழ்வார்" in title_ta and date_str == "2026-12-14"):
                parsed = _call_gemini_json(prompt)
        if not parsed or len(parsed.get("beats", [])) < 20:
            if "திருமங்கையாழ்வார்" in title_ta:
                raw_beats = [
                    {"act_ta": "நேரடித் தொடக்கம்", "on_screen_callout_ta": short_ta, "spoken_tamil": b01_target,
                     "gflow_prompt": "Widescreen cinema still, ancient South Indian Vaishnava stone temple corridor at golden sunrise, sacred palm-leaf scriptures of Guruparampara"},
                    {"act_ta": "நன்னாள் குறிப்பு", "on_screen_callout_ta": f"{ctx['m_ta']} • {ctx['wd_ta']}", "spoken_tamil": panch_spoken,
                     "gflow_prompt": "Widescreen cinema still, serene South Indian temple brass vilakku lamps glowing softly in quiet morning mist"},
                    {"act_ta": "திருமங்கை மன்னன்", "on_screen_callout_ta": "குருபரம்பரை வரலாறு", "spoken_tamil": "குருபரம்பரை நமக்குத் தரும் இந்த அற்புதமான வரலாறு, மனித மனம் எந்நிலையிலும் திருந்தி உயர முடியும் என்பதற்கு மிகச் சிறந்த எடுத்துக்காட்டு.",
                     "gflow_prompt": "Widescreen cinema still, grand Chola kingdom fort ramparts silhouetted under warm saffron dawn clouds"},
                    {"act_ta": "வீரமும் செல்வமும்", "on_screen_callout_ta": "நீலன் என்ற ஆளிநாடன்", "spoken_tamil": "திருக்குறையலூரில் பிறந்த நீலன் என்ற வீர இளைஞன், சோழ மன்னனிடம் படைத்தளபதியாகவும் குறுநில மன்னனாகவும் மிகுந்த வீரத்தோடு விளங்கினான்.",
                     "gflow_prompt": "Widescreen cinema still, royal South Indian Chola warrior commander courtyard with carved pillars and silk banners"},
                    {"act_ta": "குமுதவல்லி நிபந்தனை", "on_screen_callout_ta": "வைணவத் திருத்தொண்டு", "spoken_tamil": "அழகுமிக்க குமுதவல்லியை மணம் முடிக்க விரும்பியபோது, தினமும் ஆயிரம் பக்தர்களுக்கு அன்னதானம் செய்ய வேண்டும் என்ற அழகான நிபந்தனையை அவர் ஏற்றார்.",
                     "gflow_prompt": "Widescreen cinema still, traditional South Indian temple choultry courtyard serving warm anna danam meals on fresh banana leaves"},
                    {"act_ta": "பக்திச் செலவு", "on_screen_callout_ta": "குறையாத அன்னதானம்", "spoken_tamil": "நாள்தோறும் பசியாற்றும் திருப்பணிக்காகத் தன் செல்வத்தை எல்லாம் தாராளமாகச் செலவிட்டதால், மன்னனுக்குக் கட்ட வேண்டிய வரிப்பணமே குறைந்துவிட்டது.",
                     "gflow_prompt": "Widescreen cinema still, humble treasury lamp inside a Chola stone hall filled with ancient palm-leaf ledgers"},
                    {"act_ta": "தவறான பாதை", "on_screen_callout_ta": "வழிப்பறிச் சோதனை", "spoken_tamil": "பக்தர்களுக்குத் தொண்டு நிற்கக் கூடாது என்ற ஒரே நோக்கத்தில், அறியாமையால் காட்டு வழியில் வழிப்பறி செய்து பொருளீட்டும் தவறான வழியில் இறங்கினார்.",
                     "gflow_prompt": "Widescreen cinema still, quiet twilight banyan forest trail in ancient South India lit by golden dusk rays"},
                    {"act_ta": "இறைவனின் கருணை", "on_screen_callout_ta": "பக்தனைத் தேடும் பரமன்", "spoken_tamil": "தவறான வழியில் சென்றாலும் உள்ளத்தில் பக்தி இருப்பதைக் கண்ட எம்பெருமான், அவனைத் திருத்தி ஆட்கொள்ளத் தாமே நேரில் புறப்பட்டு வந்தார்.",
                     "gflow_prompt": "Widescreen cinema still, radiant South Indian forest clearing illuminated by divine golden mist at dusk"},
                    {"act_ta": "மணக்கோல தரிசனம்", "on_screen_callout_ta": "திருமணங்கொல்லை காட்சி", "spoken_tamil": "திருமணங்கொல்லை என்ற இடத்தில், பெருமாளும் தாயாரும் நகைகள் அணிந்த புது மணமக்களாக மாறி நீலன் வந்த பாதையில் நடந்து சென்றனர்.",
                     "gflow_prompt": "Widescreen cinema still, divine bridegroom Lord Perumal and Goddess Mahalakshmi in silk garlands walking peacefully along a lantern-lit grove"},
                    {"act_ta": "கழற்ற முடியாத மெட்டி", "on_screen_callout_ta": "திருவடி ஆழம்", "spoken_tamil": "அவர்களிடம் உள்ள நகைகளைப் பறித்த நீலன், பெருமாளின் கால் விரலில் இருந்த மெட்டியை மட்டும் பற்களால் கடித்து எடுக்க முயன்றும் அசைக்கவே முடியவில்லை.",
                     "gflow_prompt": "Widescreen cinema still, close dramatic view of sacred lotus feet adorned with golden anklets resting softly on temple soil"},
                    {"act_ta": "அஷ்டாட்சர உபதேசம்", "on_screen_callout_ta": "ஓம் நமோ நாராயணாய", "spoken_tamil": "வியந்து நின்ற நீலன் கையில், மணமகனாக வந்த பெருமாளே கருடன் மீது காட்சி தந்து, எட்டெழுத்து மந்திரமான ஓம் நமோ நாராயணாய என உபதேசித்தார்.",
                     "gflow_prompt": "Widescreen cinema still, Lord Narayana seated gently in radiant golden light blessing a kneeling humbled warrior with folded hands"},
                    {"act_ta": "பாசுர அருவி", "on_screen_callout_ta": "வாடினேன் வாடிப் பாசுரம்", "spoken_tamil": "உடனே ஞானம் பிறந்த நீலன், வாடினேன் வாடி வருந்தினேன் எனப் பாடத் தொடங்கித் திருமங்கையாழ்வார் ஆனார்.",
                     "gflow_prompt": "Widescreen cinema still, joyful Vaishnava saint composing luminous Tamil hymns inside a lamp-lit stone mandapam"},
                    {"act_ta": "நூற்றெட்டு திருப்பதி", "on_screen_callout_ta": "பெரிய திருமொழி", "spoken_tamil": "அதன்பின் தென்னிந்தியா முழுவதும் உள்ள நூற்றுக்கும் மேற்பட்ட திவ்ய தேசங்களுக்கு நடந்து சென்று, ஆயிரத்திற்கும் மேற்பட்ட அருட்பாசுரங்களைப் பாடினார்.",
                     "gflow_prompt": "Widescreen cinema still, majestic Chola Vishnu temple tower reflecting in a serene lotus pushkarini tank at morning"},
                    {"act_ta": "வாழ்வியல் அறம்", "on_screen_callout_ta": "எப்போதும் நன்மாற்றம்", "spoken_tamil": clean_spoken_punctuation(moral_action) or "வாழ்க்கையில் எப்போது வேண்டுமானாலும் நல்ல மாற்றம் வரலாம்.",
                     "gflow_prompt": "Widescreen cinema still, quiet sunrise over a South Indian temple courtyard with blooming jasmine and water kalasha"},
                    {"act_ta": "கடந்த காலம் தடையல்ல", "on_screen_callout_ta": "பணிவின் வலிமை", "spoken_tamil": "கடந்த காலத்தில் நாம் செய்த தவறுகளை நினைத்து வாழ்க்கையை முடக்கத் தேவையில்லை; மனம் திருந்தி நல்வழி நோக்கி நகர இறைவன் எப்போதும் கைகொடுப்பார்.",
                     "gflow_prompt": "Widescreen cinema still, warm brass deepam flame reflecting gently upon fresh green tulsi leaves in a home courtyard"},
                    {"act_ta": "அன்பும் மன்னிப்பும்", "on_screen_callout_ta": "குடும்பப் பண்பு", "spoken_tamil": "நம் குடும்பத்திலும் யாரேனும் தவறு செய்துவிட்டால், அவர்களைத் தொடர்ந்து குத்திக்காட்டாமல் திருந்தி வாழ அன்பான வாய்ப்பைக் கொடுக்க வேண்டும்.",
                     "gflow_prompt": "Widescreen cinema still, peaceful traditional South Indian veranda with brass lamps and sandalwood bowl at twilight"},
                    {"act_ta": "இன்றைய உறுதிமொழி", "on_screen_callout_ta": "சிறிய நற்பழக்கம்", "spoken_tamil": "இன்று நம்மிடம் உள்ள ஒரு சிறிய தவறான பழக்கத்தையாவது மனஉறுதியோடு கைவிட்டு, நல்ல சிந்தனையோடு நாளைத் தொடங்குவோம்.",
                     "gflow_prompt": "Widescreen cinema still, glowing ghee lamp before an ancient stone Vishnu shrine covered in fresh tulsi garlands"},
                    {"act_ta": "திருநகரி தரிசனம்", "on_screen_callout_ta": clean_spoken_punctuation(temple_ta)[:32], "spoken_tamil": f"வாய்ப்புக் கிடைக்கும்போது {clean_spoken_punctuation(temple_ta)} அல்லது அருகிலுள்ள பெருமாள் ஆலயத்திற்குச் சென்று மனதார வழிபட்டு வாருங்கள்.",
                     "gflow_prompt": "Widescreen cinema still, Tirunagari Kalyana Ranganathar historic South Indian Vishnu temple gopuram lit by evening lamps"},
                    {"act_ta": "திருவடித் தியானம்", "on_screen_callout_ta": "எட்டெழுத்து மந்திரம்", "spoken_tamil": "இரவு படுக்கைக்குச் செல்லும் முன் ஐந்து நிமிடம் அமைதியாக அமர்ந்து நாராயண நாமத்தைச் சொன்னால் உள்ளம் முழுப் புத்துணர்ச்சி பெறும்.",
                     "gflow_prompt": "Widescreen cinema still, tranquil evening temple corridor with gentle oil lamp flames and rising sacred incense smoke"},
                    {"act_ta": "நிறைவு ஆசி", "on_screen_callout_ta": "நல்லதே நடக்கும்", "spoken_tamil": "நல்லதே நினைப்போம், நல்லதே பேசுவோம், எல்லா உயிர்களுக்கும் நன்மை சேர்க்கும் அறவழியில் நடப்போம். வாழ்க வளமுடன், ஓம் நமோ நாராயணாய.",
                     "gflow_prompt": "Widescreen cinema still, warm golden light streaming across a peaceful ancient stone sanctum with brass lamps"},
                ]
                parsed = {
                    "short_title_ta": short_ta,
                    "intro_blessing_ta": "ஓம் நமோ நாராயணாய!",
                    "wikimedia_search_query": "Tirunagari Thirumangai Alvar Ranganathar Temple South India",
                    "interludes": [
                        {"act_ta": "புராணப் பின்னணி", "title_ta": f"{short_ta} திருத்தொண்டு வரலாறு!"},
                        {"act_ta": "இறைவனின் திருவருள்", "title_ta": "மணக்கோல தரிசனமும் எட்டெழுத்து உபதேசமும்!"},
                        {"act_ta": "வாழ்வியல் அறம்", "title_ta": "வாழ்வில் நன்மாற்றமும் பணிவுப் பண்பும்!"},
                        {"act_ta": "ஆலய வழிபாடு", "title_ta": f"{clean_spoken_punctuation(temple_ta)[:30]} தரிசனம்!"},
                    ],
                    "beats": raw_beats[:20],
                }
            else:
                parsed = _structured_arivom_fallback(
                    title_ta, short_ta, purana_src, story_summary, moral_action, temple_ta, ctx, b01_target, panch_spoken
                )
        beats, interludes = _polish_beats_and_interludes(
            parsed["beats"], parsed.get("interludes", []), "arivom_araneri", b01_target, panch_spoken
        )
        short_ta = (parsed.get("short_title_ta") or short_ta).strip()
        manifest = {
            "episode_id": f"AA_{date_str}",
            "series_key": "arivom_araneri",
            "series_name_ta": "அறிவோம், அறநெறி!",
            "target_channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
            "channel": "@guru-kula-desam",
            "temple_place_ta": short_ta,
            "temple_name_ta": title_ta,
            "temple_name_en": f"Arivom Araneri ({date_str})",
            "notch_pill_title_ta": f"அறிவோம், அறநெறி! • {short_ta}",
            "intro_blessing_ta": parsed.get("intro_blessing_ta", "சிவாய நம!"),
            "outro_act_ta": "திருமுறைத் துதி",
            "outro_02_callout": f"{short_ta} • வாழ்வியல் அறம்",
            "district": f"Purana Dharma Series ({date_str})",
            "wikimedia_search_queries": [parsed.get("wikimedia_search_query", "Chola temple bronze sculpture South India")],
            "real_photo_beat_ids": ["B01", "B09", "B17"],
            "outro_assets": ["B01", "B03", "B05", "B08", "B10", "B13", "B16", "B18", "B20"],
            "interludes": interludes,
            "beats": beats,
        }
    assert_zero_cta_and_schema(manifest, "arivom_araneri")

    title = f"{clean_spoken_punctuation(title_ta)[:62]}! | அறிவோம் அறநெறி"[:95].strip()
    desc = (
        f"அறிவோம், அறநெறி! | {title_ta} ({purana_src})\n"
        f"{ctx['greg_date_ta']} • {ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']}\n\n"
        f"{story_summary}\n\n"
        f"வாழ்வியல் அறம்: {moral_action}\n"
        f"வழிபாட்டுத் தலம்: {temple_ta}\n\n"
        f"குரு குல தேசம் (GuruKulaDesam) — அறிவோம், அறநெறி! தினசரி புராண வாழ்வியல் அறம் ({date_str})\n\n"
        f"பகுதிகள் (Chapters):\n"
        f"00:00 அறிமுகம், புராண வரலாறு & வாழ்வியல் அறம்\n\n"
        f"#ArivomAraneri #அறிவோம்அறநெறி #PuranaStories #TamilWisdom #GuruKulaDesam"
    )
    meta = {
        "target_channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "series_key": "arivom_araneri",
        "series_name_ta": "அறிவோம், அறநெறி!",
        "playlist_title": SERIES_PLAYLIST_TITLES["arivom_araneri"],
        "date": date_str,
        "item_id": f"arivom_{date_str}",
        "title": title,
        "description": desc,
        "tags": [
            "அறிவோம் அறநெறி", "Arivom Araneri", short_ta, purana_src,
            "Tamil Purana Stories", "Guru Kula Desam", "குரு குல தேசம்",
        ],
        "categoryId": "27",
        "privacyStatus": "public",
        "defaultLanguage": "ta",
        "defaultAudioLanguage": "ta",
        "madeForKids": False,
        "containsSyntheticMedia": True,
    }
    return ep_dir, manifest, meta


def build_tdl_daily_guide_episode(date_str: str, force_refresh: bool = False) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    ctx = get_daily_astro_context(date_str)
    story_meta = load_story_meta(date_str)
    pooja_bullets = _build_womens_pooja_bullets(ctx, story_meta)
    rasi_list = [f"{r}: {_build_single_rasi_prediction(i, ctx)}" for i, r in enumerate(RASI_NAMES_TA)]
    vastu_tip = FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA[ctx["day_offset"] % len(FIFTY_FOUR_VASTU_JYOTISHA_TIPS_TA)]
    wl = get_women_lifestyle_entry(date_str)
    panch_spoken = build_spoken_panchangam_beat_ta(date_str)

    ep_dir = SERIES_OUTPUT_DIRS["tdl_daily_guide"] / f"{date_str}_tdl_daily_guide"
    cached_manifest = ep_dir / "manifest.json"
    pre_manifest = None if force_refresh else load_preauthored_manifest(date_str, "tdl_daily_guide")

    if cached_manifest.exists() and not force_refresh:
        manifest = json.loads(cached_manifest.read_text(encoding="utf-8"))
    elif pre_manifest is not None:
        manifest = pre_manifest
    else:
        b01_target = f"இன்றைய வாழ்வியல் வழிகாட்டி! தொடரில் இன்று நாம், {ctx['m_ta']} மாதப் பஞ்சாங்கம், பன்னிரு ராசி பலன்கள் மற்றும் இல்லற சமையல் குறிப்புகளைப் பார்க்கலாம்."
        b02_target = (
            f"{panch_spoken} இன்று {ctx['wd_ext']['soolam']} திசையில் சூலம் இருப்பதால் "
            f"{clean_spoken_punctuation(ctx['wd_ext']['parigaram'].replace('/', ' அல்லது '))} பரிகாரம் செய்து பயணத்தைத் தொடங்குங்கள். "
            f"{ctx['chandrashtama_rasi_ta']} ராசி நேயர்கள் இன்று சற்று நிதானம் காக்கவும்."
        )
        rasi_spoken = [_spokenize_rasi_line(r, _build_single_rasi_prediction(i, ctx)) for i, r in enumerate(RASI_NAMES_TA)]
        kt = wl.get("kitchen_tips", [])
        wt = wl.get("wellness_tips", [])
        ft = wl.get("family_harmony_tips", [])
        temple_ta = clean_spoken_punctuation(story_meta.get("temple_where_to_go_ta", "அருகிலுள்ள திருக்கோயில்"))
        raw_beats = [
            {"act_ta": "தமிழ் பஞ்சாங்கம்", "on_screen_callout_ta": "பஞ்சாங்கம் & வழிபாடு", "spoken_tamil": b01_target,
             "gflow_prompt": "Widescreen cinema still, serene South Indian brass kuththu vilakku oil lamp lit beside traditional palm-leaf almanac and jasmine flowers at dawn"},
            {"act_ta": "தமிழ் பஞ்சாங்கம்", "on_screen_callout_ta": f"{ctx['m_ta']} • {ctx['wd_ta']}", "spoken_tamil": b02_target,
             "gflow_prompt": "Widescreen cinema still, ancient Chola temple entrance at sunrise with fresh white kolam and brass lamp"},
            {"act_ta": "மகளிர் பூஜை", "on_screen_callout_ta": "சிறப்பு தீப வழிபாடு", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(pooja_bullets[0])),
             "gflow_prompt": "Widescreen cinema still, serene South Indian household pooja room with glowing silver and brass ghee lamps before Shiva and Devi"},
            {"act_ta": "மகளிர் பூஜை", "on_screen_callout_ta": "கோலம் & நெய்வேத்தியம்", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(f"{pooja_bullets[1]} மேலும் {pooja_bullets[2]}")),
             "gflow_prompt": "Widescreen cinema still, fresh rice flour lotus kolam at traditional wooden threshold adorned with white jasmine and sandalwood"},
            {"act_ta": "ராசி பலன்கள்", "on_screen_callout_ta": "மேஷம் முதல் மிதுனம்", "spoken_tamil": f"{rasi_spoken[0]} {rasi_spoken[1]} {rasi_spoken[2]}",
             "gflow_prompt": "Widescreen cinema still, peaceful golden cosmic mandala of stars glowing softly above a sacred South Indian stone gopuram"},
            {"act_ta": "ராசி பலன்கள்", "on_screen_callout_ta": "கடகம் முதல் கன்னி", "spoken_tamil": f"{rasi_spoken[3]} {rasi_spoken[4]} {rasi_spoken[5]}",
             "gflow_prompt": "Widescreen cinema still, glowing crescent moon reflected upon calm lotus pond waters at ancient temple courtyard"},
            {"act_ta": "ராசி பலன்கள்", "on_screen_callout_ta": "துலாம் முதல் தனுசு", "spoken_tamil": f"{rasi_spoken[6]} {rasi_spoken[7]} {rasi_spoken[8]}",
             "gflow_prompt": "Widescreen cinema still, warm saffron sunlight illuminating sacred bronze deepam stands in a temple pillared corridor"},
            {"act_ta": "ராசி பலன்கள்", "on_screen_callout_ta": "மகரம் முதல் மீனம்", "spoken_tamil": f"{rasi_spoken[9]} {rasi_spoken[10]} {rasi_spoken[11]}",
             "gflow_prompt": "Widescreen cinema still, golden temple kalasha glistening against tranquil dawn clouds in South India"},
            {"act_ta": "வாஸ்து குறிப்பு", "on_screen_callout_ta": "தீப வாஸ்து பலன்", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(vastu_tip)),
             "gflow_prompt": "Widescreen cinema still, brass kamatchi lamp burning brightly facing east inside a clean warm South Indian wooden shrine"},
            {"act_ta": "சமையலறைக் கலை", "on_screen_callout_ta": "சமையல் குறிப்பு ஒன்று", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(kt[0] if len(kt) > 0 else "சமையலில் அன்பான மனநிலையோடு பாரம்பரியப் பொருட்களைப் பயன்படுத்துங்கள்.")),
             "gflow_prompt": "Widescreen cinema still, authentic South Indian brass and earthen cookware kitchen in warm morning sunlight with spices and fresh curry leaves"},
            {"act_ta": "சமையலறைக் கலை", "on_screen_callout_ta": "சமையல் குறிப்பு இரண்டு", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(kt[1] if len(kt) > 1 else "காலையில் சத்தான பாரம்பரிய உணவு தயாரிப்பது குடும்ப ஆரோக்கியத்தைக் காக்கும்.")),
             "gflow_prompt": "Widescreen cinema still, traditional South Indian kitchen stone mortar, grated coconut, and stainless vessels neatly arranged"},
            {"act_ta": "சமையலறைக் கலை", "on_screen_callout_ta": "சமையல் குறிப்பு மூன்று", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(kt[2] if len(kt) > 2 else "காய்கறிகளை முறையாகப் பதப்படுத்திப் பயன்படுத்துவது நேரத்தையும் சத்தையும் சேமிக்கும்.")),
             "gflow_prompt": "Widescreen cinema still, colorful fresh green vegetables and copper water vessel on a clean South Indian granite counter"},
            {"act_ta": "மகளிர் நலம்", "on_screen_callout_ta": "இயற்கை ஆரோக்கியம்", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(wt[0] if len(wt) > 0 else "மிளகு சீரகம் சேர்த்த மூலிகை நீரை இளஞ்சூட்டில் அருந்துவது உடலுக்கு இதம் தரும்.")),
             "gflow_prompt": "Widescreen cinema still, warm steaming earthen cup of spiced herbal decoction resting on a teak wood tray beside tulsi leaves"},
            {"act_ta": "மகளிர் நலம்", "on_screen_callout_ta": "இயற்கைப் பராமரிப்பு", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(wt[1] if len(wt) > 1 else "ரசாயனமற்ற இயற்கைப் பொருட்களைப் பயன்படுத்துவது சரும ஆரோக்கியத்திற்கு சிறந்தது.")),
             "gflow_prompt": "Widescreen cinema still, traditional brass bowl containing dried orange peel powder, turmeric, and jasmine petals in morning light"},
            {"act_ta": "குடும்ப நலம்", "on_screen_callout_ta": "சிறுசேமிப்புப் பழக்கம்", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(ft[0] if len(ft) > 0 else "தினசரி அனாவசியச் செலவுகளைக் குறைத்துச் சிறுசேமிப்பை வளர்ப்பது குடும்பப் பாதுகாப்பைத் தரும்.")),
             "gflow_prompt": "Widescreen cinema still, classic brass hundi savings pot beside fresh marigold garlands in a sunlit South Indian living space"},
            {"act_ta": "குடும்ப நலம்", "on_screen_callout_ta": "குடும்ப ஒற்றுமை", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(ft[1] if len(ft) > 1 else "குடும்ப உறுப்பினர்களிடம் அன்போடும் பொறுமையோடும் பேசுவது இல்லத்தில் மகிழ்ச்சியை நிறைக்கும்.")),
             "gflow_prompt": "Widescreen cinema still, serene sunlit traditional courtyard veranda with warm brass lamps and fresh flowers"},
            {"act_ta": "நல்ல நேரம்", "on_screen_callout_ta": "சுப ஓரை & வண்ணம்", "spoken_tamil": _replace_digits_with_tamil(clean_spoken_punctuation(f"இன்றைய நாளில் {ctx['wd_ext']['saree_color']} அணிவது மங்களகரமானதாகும். சுப ஓரை நேரங்களில் முக்கியப் பணிகளைத் தொடங்கலாம்.")),
             "gflow_prompt": "Widescreen cinema still, pure white and sandal silk drape resting respectfully beside brass thambulam plate and flowers"},
            {"act_ta": "தினசரிப் பண்பு", "on_screen_callout_ta": "மனம் திறந்த நன்றி", "spoken_tamil": "இன்று வீட்டில் உள்ள பெரியவர்களின் நலனை விசாரித்து, சமைக்கும் உணவை முதலில் இறைவனுக்கு நன்றியுடன் படைத்துப் பரிமாறுங்கள்.",
             "gflow_prompt": "Widescreen cinema still, steaming sweet milk payasam in a gleaming silver bowl before flickering temple oil lamps"},
            {"act_ta": "ஆலய வழிகாட்டி", "on_screen_callout_ta": temple_ta[:32], "spoken_tamil": f"நேரம் கிடைக்கும்போது குடும்பத்தோடு {temple_ta} அல்லது உங்கள் ஊரில் உள்ள திருக்கோயிலுக்குச் சென்று அமைதியாக வழிபட்டு வாருங்கள்.",
             "gflow_prompt": "Widescreen cinema still, peaceful Chola stone temple praharam glowing softly in golden dusk illumination"},
            {"act_ta": "நிறைவு ஆசி", "on_screen_callout_ta": "வாழ்க வளமுடன்", "spoken_tamil": clean_spoken_punctuation(f"{wl.get('blessing_ta', '')} நல்லதே நினைப்போம், நல்லதே நடக்கும். வாழ்க வளமுடன், சிவாய நம."),
             "gflow_prompt": "Widescreen cinema still, warm serene row of brass oil lamps glowing softly in evening temple peace"},
        ]
        interludes = [
            {"act_ta": "ராசி பலன்கள்", "title_ta": "பன்னிரு ராசி பலன்களும் சந்திர சஞ்சாரமும்!"},
            {"act_ta": "சமையலறைக் கலை", "title_ta": "வாஸ்து குறிப்பும் சமையலறைச் சூட்சுமங்களும்!"},
            {"act_ta": "மகளிர் நலம்", "title_ta": "இயற்கை ஆரோக்கியமும் குடும்ப சேமிப்பும்!"},
            {"act_ta": "இல்லற வழிபாடு", "title_ta": "சுப நேரமும் இல்லற நன்றியும்!"},
        ]
        beats, interludes = _polish_beats_and_interludes(raw_beats, interludes, "tdl_daily_guide", b01_target, b02_target)
        manifest = {
            "episode_id": f"TDL_GUIDE_{date_str}",
            "series_key": "tdl_daily_guide",
            "series_name_ta": "இன்றைய வாழ்வியல் வழிகாட்டி!",
            "target_channel_id": "UCDdEZ6CPCr6tIzWdDY9mzxg",
            "channel": "@TamilDailyLife",
            "temple_place_ta": f"{ctx['m_ta']} {ctx['wd_ta']}",
            "temple_name_ta": f"இன்றைய வாழ்வியல் வழிகாட்டி ({date_str})",
            "temple_name_en": f"Tamil Daily Life Guide ({date_str})",
            "notch_pill_title_ta": f"வாழ்வியல் வழிகாட்டி • {ctx['m_ta']} {ctx['tamil_day']}",
            "intro_blessing_ta": "வாழ்க வளமுடன் • சிவாய நம!",
            "outro_act_ta": "தெய்வத் துதி",
            "outro_02_callout": "தமிழர் பண்பாடு • வாழ்வியல் நெறி",
            "district": f"Panchangam, 12 Rasi & Illaram ({date_str})",
            "wikimedia_search_queries": ["Brihadisvara temple brass lamp kolam South India"],
            "real_photo_beat_ids": ["B01", "B08"],
            "outro_assets": ["B01", "B03", "B05", "B08", "B10", "B13", "B16", "B18", "B20"],
            "interludes": interludes,
            "beats": beats,
        }
    assert_zero_cta_and_schema(manifest, "tdl_daily_guide")

    title = f"{ctx['m_ta']} {ctx['tamil_day']} {ctx['wd_ta']} பஞ்சாங்கம், 12 ராசி பலன் & இல்லற வழிகாட்டி | {ctx['greg_date_ta']}"[:95].strip()
    desc = (
        f"தமிழர் பண்பாடு (TamilDailyLife) — இன்றைய வாழ்வியல் வழிகாட்டி ({ctx['greg_date_ta']} • {ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']})\n\n"
        f"{panch_spoken}\n\n"
        f"• {manifest['interludes'][0]['title_ta']}\n"
        f"• {manifest['interludes'][1]['title_ta']}\n"
        f"• {manifest['interludes'][2]['title_ta']}\n"
        f"• {manifest['interludes'][3]['title_ta']}\n\n"
        f"பகுதிகள் (Chapters):\n"
        f"00:00 தமிழ் பஞ்சாங்கம், 12 ராசி பலன் & இல்லறக் குறிப்புகள்\n\n"
        f"#TamilDailyLife #TamilPanchangam #RasiPalan #TamilWomen #GuruKulaDesam"
    )
    meta = {
        "target_channel_id": "UCDdEZ6CPCr6tIzWdDY9mzxg",
        "series_key": "tdl_daily_guide",
        "series_name_ta": "இன்றைய வாழ்வியல் வழிகாட்டி!",
        "playlist_title": SERIES_PLAYLIST_TITLES["tdl_daily_guide"],
        "date": date_str,
        "item_id": f"tdl_guide_{date_str}",
        "title": title,
        "description": desc,
        "tags": [
            "TamilDailyLife", "தமிழ் பஞ்சாங்கம்", "இன்றைய ராசி பலன்",
            "மகளிர் வழிகாட்டி", "இல்லறம்", "சமையல் குறிப்புகள்", "Guru Kula Desam",
        ],
        "categoryId": "27",
        "privacyStatus": "public",
        "defaultLanguage": "ta",
        "defaultAudioLanguage": "ta",
        "madeForKids": False,
        "containsSyntheticMedia": True,
    }
    return ep_dir, manifest, meta


SERIES_BUILDERS = {
    "nandri_maravom": build_nandri_maravom_episode,
    "innal_nannal": build_innal_nannal_episode,
    "arivom_araneri": build_arivom_araneri_episode,
    "tdl_daily_guide": build_tdl_daily_guide_episode,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", required=True, choices=[*SERIES_BUILDERS.keys(), "all"])
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="Target IST date YYYY-MM-DD")
    ap.add_argument("--build-v4-package", action="store_true", help="Also run build_temple_v4_package.py (assets + ElevenLabs + 4-stem audio + spectrum)")
    ap.add_argument("--skip-assets", action="store_true")
    ap.add_argument("--preferred-model", default="nano2")
    args = ap.parse_args()

    keys = list(SERIES_BUILDERS.keys()) if args.series == "all" else [args.series]
    py_bin = str(VENV_PY if VENV_PY.exists() else Path(sys.executable))

    for key in keys:
        ep_dir, manifest, meta = SERIES_BUILDERS[key](args.date)
        _copy_runtime_assets(ep_dir)
        manifest_path = ep_dir / "manifest.json"
        meta_path = ep_dir / f"{ep_dir.name}_youtube_metadata.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        total_chars = sum(len(b["spoken_tamil"]) for b in manifest["beats"])
        print(f"[Manifest Ready] {key} -> {ep_dir} ({total_chars} spoken chars)", flush=True)

        if args.build_v4_package:
            cmd = [
                py_bin,
                str(V4_BUILDER_PY),
                "--ep-dir", str(ep_dir),
                "--manifest", str(manifest_path),
                "--preferred-model", args.preferred_model,
            ]
            if args.skip_assets:
                cmd.append("--skip-assets")
            print(f"[Build V4] Running: {' '.join(cmd)}", flush=True)
            subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()

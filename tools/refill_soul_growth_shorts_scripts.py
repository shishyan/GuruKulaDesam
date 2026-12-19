#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Monthly Auto-Refill for @guru-kula-desam Soul-Growth Shorts Scripts
====================================================================
Ensures every one of the 10 categories always has >= `--min-days-ahead` (default 35)
future unscheduled episodes in `data/gkd_soul_growth_shorts_series/`.
Uses Gemini (`gemini-2.5-flash` with `thinkingLevel: LOW` per Rule 1.11) when `GEMINI_API_KEY`
is set, validates TTS hygiene & Zero-CTA, rebuilds `series_manifest.json`, and syncs to Drive.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from validate_and_compile_soul_growth_310 import (  # noqa: E402
    MANIFEST_OUT,
    SCRIPTS_DIR,
    SERIES_META,
    parse_and_validate_book,
    sanitize_spoken_tamil,
)

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
BASE_EP2 = datetime.date(2026, 12, 20)


def _call_gemini_low(prompt: str, api_key: str) -> dict[str, Any] | None:
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.4,
            "thinkingConfig": {"thinkingLevel": "LOW"},
        },
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return json.loads(res["candidates"][0]["content"]["parts"][0]["text"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-days-ahead", type=int, default=35)
    ap.add_argument("--sync-drive", action="store_true")
    args = ap.parse_args()

    mf = json.loads(MANIFEST_OUT.read_text(encoding="utf-8"))
    today_ist = datetime.datetime.now(IST).date()
    needed_ep_num = max(31, (today_ist - BASE_EP2).days + 2 + args.min_days_ahead)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    added_any = False
    for s_entry in mf.get("series", []):
        cur_max = max(int(e["episode_num"]) for e in s_entry["episodes"])
        if cur_max >= needed_ep_num:
            print(f"[Refill OK] {s_entry['file']}: {cur_max} eps >= target {needed_ep_num}", flush=True)
            continue
        if not api_key:
            print(f"[Refill Skip] {s_entry['file']} needs Ep {cur_max+1}..{needed_ep_num} but GEMINI_API_KEY is unset.", flush=True)
            continue
        md_path = SCRIPTS_DIR / s_entry["file"]
        existing_titles = [e["title"] for e in s_entry["episodes"]]
        for ep_n in range(cur_max + 1, needed_ep_num + 1):
            prompt = (
                f"Author Episode {ep_n} for Tamil Adult Soul-Growth YouTube Shorts series {s_entry['file']}.\n"
                f"Do NOT repeat any existing title: {existing_titles[-15:]}\n"
                f"Return JSON: title, yt_title (<=95 chars ending in #Shorts), yt_description, tags (list), "
                f"act1, act2, act3, act4 (total 180-210 Tamil words, ZERO digits 0-9, ZERO Latin letters, "
                f"ZERO colons/hyphens/parens/brackets/slashes, ZERO CTA), prompts (6 English 9:16 prompts ending in 'zero text.')."
            )
            data = _call_gemini_low(prompt, api_key)
            if not data:
                break
            block = (
                f"\n---\n\n## Episode {ep_n}: {data['title']}\n\n"
                f"- **Voice**: {s_entry['voice_name']} (`{s_entry['voice_id']}`)\n"
                f"- **Model**: `eleven_v4`\n- **Target Duration**: ~2m 30s\n"
                f"- **Top 15% Header**: {s_entry['episodes'][0]['top_header']}\n"
                f"- **YouTube Title (<=95 chars)**: {data['yt_title']}\n"
                f"- **YouTube Description**: {data['yt_description']}\n"
                f"- **Tags**: {', '.join(data.get('tags', ['Shorts', 'GuruKulaDesam']))}\n\n"
                f"### Spoken Tamil Script (TTS-Ready)\n\n"
                f"#### Act 1: Immediate Hook\n[MUSIC: Intro.wav 0.0s ducked under immediate vocal hook]\n{sanitize_spoken_tamil(data['act1'])}\n\n"
                f"#### Act 2: Sacred / Historical Narrative\n[MUSIC: Interlude.wav 3.5s sitar breath]\n{sanitize_spoken_tamil(data['act2'])}\n\n"
                f"#### Act 3: Climax & Turning Point\n[MUSIC: Background.wav -24dB]\n{sanitize_spoken_tamil(data['act3'])}\n\n"
                f"#### Act 4: Adult Soul-Growth Insight (ஆன்மத் தெளிவு)\n[MUSIC: Outro.wav 5.0s resolution]\n{sanitize_spoken_tamil(data['act4'])}\n\n"
                f"### Visual 9:16 Scene Prompts (gflow-headless nano-pro)\n"
                + "\n".join(f"{i+1}. {p}" for i, p in enumerate(data.get("prompts", [])[:6]))
                + "\n"
            )
            md_path.write_text(md_path.read_text(encoding="utf-8") + block, encoding="utf-8")
            existing_titles.append(data["title"])
            added_any = True

    if added_any:
        subprocess.run([sys.executable, str(TOOLS_DIR / "validate_and_compile_soul_growth_310.py")], check=True)
    if args.sync_drive:
        subprocess.run(["rclone", "copy", str(SCRIPTS_DIR), "gdrive:GuruKulaDesam/Assets/Soul_Growth_Shorts_10_Series/", "--transfers", "8"], check=True)


if __name__ == "__main__":
    main()

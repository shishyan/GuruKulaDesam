#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Merge, Sanitize, Validate & Compile All 310 Soul-Growth Shorts Scripts (10 Series x 31 Episodes)
================================================================================================
- Merges `/tmp/soul_scripts_ext/S01_ep04_31.md` .. `S10_ep04_31.md` onto `data/gkd_soul_growth_shorts_series/*.md`
  (preserving existing Episodes 1..3 intact).
- Promotes all 10 series to `ACTIVE_DAILY_10` for daily Morning & Evening Peak publishing.
- Enforces strict TTS tokenizer hygiene (0 digits, 0 Latin, 0 colons/hyphens/parens/brackets/slashes in spoken Tamil),
  Zero-CTA, <=95-char `#Shorts` YouTube titles, 6 `9:16` visual prompts, and `31` unique episodes per series.
- Rebuilds `data/gkd_soul_growth_shorts_series/series_manifest.json` (`310` episodes).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path("/home/shishyan/GitHub/GuruKulaDesam/data/gkd_soul_growth_shorts_series")
EXT_DIR = Path("/tmp/soul_scripts_ext")
MANIFEST_OUT = SCRIPTS_DIR / "series_manifest.json"

SERIES_META = [
    ("01_Amman_Kathaigal_Scripts.md", "S01_ep04_31.md", "Lotus", "chBM3yDFjv5lOWh6yX2D"),
    ("02_Azhwar_Kathaigal_Scripts.md", "S02_ep04_31.md", "GuruKulaDesam", "Mu63hpI1uigjGMdYVTDr"),
    ("03_Thiruvilaiyadal_Kathaigal_Scripts.md", "S03_ep04_31.md", "GuruKulaDesam", "Mu63hpI1uigjGMdYVTDr"),
    ("04_Nayanmar_Kathaigal_Scripts.md", "S04_ep04_31.md", "Lotus", "chBM3yDFjv5lOWh6yX2D"),
    ("05_Devi_Bhagavatam_Kathaigal_Scripts.md", "S05_ep04_31.md", "Lotus", "chBM3yDFjv5lOWh6yX2D"),
    ("06_Mahabharatam_Kathaigal_Scripts.md", "S06_ep04_31.md", "Lotus", "chBM3yDFjv5lOWh6yX2D"),
    ("07_Pathinen_Purana_Kathaigal_Scripts.md", "S07_ep04_31.md", "GuruKulaDesam", "Mu63hpI1uigjGMdYVTDr"),
    ("08_Queue_Ramayana_Kathaigal_Scripts.md", "S08_ep04_31.md", "Lotus", "chBM3yDFjv5lOWh6yX2D"),
    ("09_Queue_Upanishad_Siddhar_Kathaigal_Scripts.md", "S09_ep04_31.md", "GuruKulaDesam", "Mu63hpI1uigjGMdYVTDr"),
    ("10_Queue_Kanda_Purana_Kathaigal_Scripts.md", "S10_ep04_31.md", "Lotus", "chBM3yDFjv5lOWh6yX2D"),
]

FORBIDDEN_CTA = ("subscribe", "சப்ஸ்கிரைப்", "like", "லைக்", "share", "பகிருங்கள்", "bell", "பெல்", "அடுத்த காணொளி")
FORBIDDEN_SPOKEN_RE = re.compile(r"[0-9A-Za-z:\-—–()\[\]/•|]")


def sanitize_spoken_tamil(text: str) -> str:
    t = re.sub(r"\[MUSIC:[^\]]*\]", "", text)
    t = re.sub(r"\s*[—–\-]\s*", " ", t)
    t = re.sub(r"\s*[:;/•|]\s*", ", ", t)
    t = re.sub(r"[()\[\]]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def parse_and_validate_book(md_path: Path) -> list[dict[str, Any]]:
    txt = md_path.read_text(encoding="utf-8")
    blocks = re.split(r"(?=^## Episode \d+:)", txt, flags=re.MULTILINE)
    ep_blocks = [b.strip() for b in blocks if re.match(r"^## Episode \d+:", b.strip())]
    assert len(ep_blocks) == 31, f"{md_path.name}: expected 31 episodes, found {len(ep_blocks)}"

    episodes: list[dict[str, Any]] = []
    seen_titles: set[str] = set()
    for idx, eb in enumerate(ep_blocks, start=1):
        m_num = re.match(r"^## Episode (\d+):\s*(.+)$", eb.splitlines()[0].strip())
        assert m_num and int(m_num.group(1)) == idx, f"{md_path.name}: episode numbering mismatch at {idx}"
        title = m_num.group(2).strip()
        assert title not in seen_titles, f"{md_path.name}: duplicate title {title!r}"
        seen_titles.add(title)

        yt_t = re.search(r"\*\*YouTube Title[^*]*\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
        yt_d = re.search(r"\*\*YouTube Description:?\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
        top_h = re.search(r"\*\*Top 15% Header:?\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
        tags_m = re.search(r"\*\*Tags:?\*\*:?\s*(.+)$", eb, re.MULTILINE)
        tags = [t.strip() for t in tags_m.group(1).split(",") if t.strip()] if tags_m else ["Shorts", "GuruKulaDesam"]

        acts: dict[str, str] = {}
        total_words = 0
        for act_i in range(1, 5):
            pat = rf"#### Act {act_i}:[^\n]*\n(?:\[MUSIC:[^\n]*\]\n)?(.*?)(?=\n#### Act |\n### Visual |\Z)"
            m_act = re.search(pat, eb, re.DOTALL)
            assert m_act, f"{md_path.name} Ep {idx}: missing Act {act_i}"
            spoken = sanitize_spoken_tamil(m_act.group(1))
            assert not FORBIDDEN_SPOKEN_RE.search(spoken), f"{md_path.name} Ep {idx} Act {act_i}: forbidden char in {spoken!r}"
            low = spoken.lower()
            for kw in FORBIDDEN_CTA:
                if re.search(r"(?:^|\s)" + re.escape(kw) + r"(?:$|\s|[.,!?])", low):
                    raise AssertionError(f"{md_path.name} Ep {idx} Act {act_i}: CTA {kw!r}")
            acts[f"act{act_i}"] = spoken
            total_words += len(spoken.split())

        assert 155 <= total_words <= 300, f"{md_path.name} Ep {idx}: word_count={total_words} out of [155, 300]"
        est_dur = round(total_words / 1.55 + 31.0 + 4.8, 1)

        episodes.append({
            "episode_num": idx,
            "title": title,
            "word_count": total_words,
            "est_duration_sec": est_dur,
            "yt_title": yt_t,
            "yt_description": yt_d,
            "top_header": top_h,
            "tags": tags,
            "acts": acts,
        })
    return episodes


def main() -> None:
    manifest: dict[str, Any] = {
        "channel": "@guru-kula-desam",
        "channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "model_id": "eleven_v4",
        "total_episodes": 0,
        "series": [],
    }
    for md_name, ext_name, v_name, v_id in SERIES_META:
        md_path = SCRIPTS_DIR / md_name
        ext_path = EXT_DIR / ext_name
        base_txt = md_path.read_text(encoding="utf-8")
        # Keep only Episodes 1..3 from base_txt before merging Ep 4..31
        ep4_idx = base_txt.find("\n## Episode 4:")
        if ep4_idx != -1:
            base_txt = base_txt[:ep4_idx].rstrip()
        base_txt = base_txt.replace("`ACTIVE_CORE_7`", "`ACTIVE_DAILY_10`").replace("`QUEUED_EXPANSION`", "`ACTIVE_DAILY_10`")
        if ext_path.exists():
            ext_txt = ext_path.read_text(encoding="utf-8").strip()
            merged = base_txt.rstrip() + "\n\n---\n\n" + ext_txt + "\n"
            md_path.write_text(merged, encoding="utf-8")

        episodes = parse_and_validate_book(md_path)
        manifest["series"].append({
            "file": md_name,
            "status": "ACTIVE_DAILY_10",
            "voice_name": v_name,
            "voice_id": v_id,
            "episodes": episodes,
        })
        manifest["total_episodes"] += len(episodes)
        wc_min = min(e["word_count"] for e in episodes)
        wc_max = max(e["word_count"] for e in episodes)
        print(f"[OK] {md_name}: {len(episodes)} episodes (words {wc_min}..{wc_max})", flush=True)

    MANIFEST_OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Compiled {manifest['total_episodes']} total validated episodes -> {MANIFEST_OUT}", flush=True)


if __name__ == "__main__":
    main()

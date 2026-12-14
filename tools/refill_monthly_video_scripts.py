#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rolling 2-Month (`62`-Day) Daily Video Script Bank & Monthly GitHub Actions Refill
=================================================================================
Maintains a complete, pre-authored 62-day buffer (`4` daily spoken Tamil series
= `248` 20-beat V4 episodes + `62` TDL daily Purana story scripts & metadata)
under `data/daily_video_scripts/` and syncs to Google Drive (`rclone`).

Daily Series Covered:
  1. `nandri_maravom`   -> `@guru-kula-desam` ("நன்றி மறவோம்!")
  2. `innal_nannal`     -> `@guru-kula-desam` ("இந்நாள், நன்னாள்!")
  3. `arivom_araneri`   -> `@guru-kula-desam` ("அறிவோம், அறநெறி!")
  4. `tdl_daily_guide`  -> `@TamilDailyLife`   ("இன்றைய வாழ்வியல் வழிகாட்டி!")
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
import zoneinfo
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from daily_community_video_series_builder import (  # noqa: E402
    AA_SPOKEN_CATALOG,
    DAILY_SCRIPTS_ROOT,
    SERIES_BUILDERS,
    SERIES_PLAYLIST_TITLES,
    TDL_ASSETS_BASE,
    _call_gemini_json,
    _polish_beats_and_interludes,
    _replace_digits_with_tamil,
    _structured_arivom_fallback,
    assert_zero_cta_and_schema,
    build_spoken_panchangam_beat_ta,
    clean_spoken_punctuation,
    get_daily_astro_context,
    load_story_meta,
)

IST = zoneinfo.ZoneInfo("Asia/Kolkata")
FORBIDDEN_SPEECH_CHARS_RE = re.compile(r"[:;—–\-()/•|]")


def _load_aa_catalog() -> list[dict[str, Any]]:
    if AA_SPOKEN_CATALOG.exists():
        return json.loads(AA_SPOKEN_CATALOG.read_text(encoding="utf-8"))
    return []


def _save_aa_catalog(rows: list[dict[str, Any]]) -> None:
    AA_SPOKEN_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    AA_SPOKEN_CATALOG.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def ensure_arivom_catalog_coverage(dates: list[str]) -> int:
    """Ensure every date in `dates` (or its MM-DD) has a verified 20-beat entry in `AA_SPOKEN_CATALOG`."""
    rows = _load_aa_catalog()
    by_date = {r.get("date"): r for r in rows if r.get("date")}
    by_mmdd = {r.get("mm_dd"): r for r in rows if r.get("mm_dd")}
    added = 0

    for ds in dates:
        mmdd = ds[5:10]
        if mmdd == "02-29" and "02-29" not in by_mmdd:
            mmdd_lookup = "02-28"
        else:
            mmdd_lookup = mmdd
        if ds in by_date or mmdd_lookup in by_mmdd:
            continue

        story_meta = load_story_meta(ds)
        ctx = get_daily_astro_context(ds)
        title_ta = (story_meta.get("title_ta") or "புராண வாழ்வியல் வரலாறு").strip()
        purana_src = (story_meta.get("purana_source") or "புராண வரலாறு").strip()
        temple_ta = (story_meta.get("temple_where_to_go_ta") or "அருகிலுள்ள திருக்கோயில்").strip()
        story_summary = (story_meta.get("story_summary_ta") or "").strip()
        moral_action = (story_meta.get("moral_and_action_ta") or "").strip()
        short_ta = re.split(r"[–—|:]", title_ta)[0].strip()[:34]
        panch_spoken = build_spoken_panchangam_beat_ta(ds)
        b01_target = (
            f"அறிவோம், அறநெறி! தொடரில் இன்று நாம், {clean_spoken_punctuation(title_ta)} "
            f"என்கிற தெய்வீக வரலாற்றையும் அதன் வாழ்வியல் அறத்தையும் பார்க்கலாம்."
        )

        prompt = (
            f"You are a master Tamil Purana storyteller for GuruKulaDesam (`@guru-kula-desam`).\n"
            f"Write a rich 20-beat (B01..B20) conversational spoken Tamil script (~2,100-2,500 chars total).\n"
            f"B01 spoken_tamil MUST be EXACTLY: {b01_target}\n"
            f"B02 spoken_tamil MUST be EXACTLY: {{panchangam_spoken_ta}}\n"
            f"No digits, no colons/dashes/parens in spoken_tamil, no dragged greetings, zero CTAs.\n"
            f"Return JSON with short_title_ta, intro_blessing_ta, wikimedia_search_query, "
            f"interludes (4 items with act_ta, title_ta), beats (20 items with beat_id, act_ta, "
            f"on_screen_callout_ta, spoken_tamil, gflow_prompt).\n"
            f"Story: {title_ta} | {purana_src} | {story_summary} | {moral_action} | {temple_ta}"
        )
        parsed = _call_gemini_json(prompt)
        if not parsed or len(parsed.get("beats", [])) < 20:
            parsed = _structured_arivom_fallback(
                title_ta, short_ta, purana_src, story_summary, moral_action, temple_ta, ctx, b01_target, "{panchangam_spoken_ta}"
            )
        beats, interludes = _polish_beats_and_interludes(
            parsed["beats"], parsed.get("interludes", []), "arivom_araneri", b01_target, "{panchangam_spoken_ta}"
        )
        # Preserve {panchangam_spoken_ta} placeholder inside catalog B02 for future reuse
        beats[1]["spoken_tamil"] = "{panchangam_spoken_ta}"
        new_entry = {
            "date": ds,
            "mm_dd": mmdd,
            "title_ta": title_ta,
            "short_title_ta": (parsed.get("short_title_ta") or short_ta).strip()[:34],
            "purana_source": purana_src,
            "temple_where_to_go_ta": temple_ta,
            "intro_blessing_ta": parsed.get("intro_blessing_ta", "சிவாய நம!"),
            "wikimedia_search_query": parsed.get("wikimedia_search_query", f"{clean_spoken_punctuation(temple_ta)} temple South India"),
            "interludes": [{"act_ta": it["act_ta"], "title_ta": it["title_ta"]} for it in interludes],
            "beats": [
                {
                    "beat_id": b["beat_id"],
                    "act_ta": b["act_ta"],
                    "on_screen_callout_ta": b["on_screen_callout_ta"],
                    "spoken_tamil": b["spoken_tamil"],
                    "gflow_prompt": b["gflow_prompt"],
                }
                for b in beats
            ],
        }
        rows.append(new_entry)
        by_date[ds] = new_entry
        by_mmdd[mmdd] = new_entry
        added += 1

    if added:
        _save_aa_catalog(rows)
    return added


def render_script_markdown(manifest: dict[str, Any], meta: dict[str, Any]) -> str:
    beats = manifest["beats"]
    interludes_after = {it["after_beat_id"]: it for it in manifest["interludes"]}
    total_chars = sum(len(b["spoken_tamil"]) for b in beats)
    est_min = round((total_chars / 10.5) / 60.0 + 1.4, 1)  # ~10.5 chars/s spoken @ 0.91x + intro/4 interludes/outro
    lines = [
        f"# {meta['title']}",
        "",
        f"- **தொடர் (Series):** {manifest['series_name_ta']} (`{manifest['series_key']}`)",
        f"- **சேனல் (Channel):** `{manifest['channel']}` (`{manifest['target_channel_id']}`)",
        f"- **நாள் (Date):** `{meta['date']}`",
        f"- **பட்டியல் (Playlist):** {meta['playlist_title']}",
        f"- **மொத்த எழுத்துக்கள்:** {total_chars} chars (மதிப்பீட்டுக் கால அளவு ~{est_min} நிமிடங்கள் @ 91% வேகம் + 4 இடை இசைகள்)",
        f"- **YouTube Description Summary:** {manifest['notch_pill_title_ta']}",
        "",
        "---",
        "",
        "## உரைநடைத் தொகுப்பு (20 Beats + 4 Musical Interludes)",
        "",
    ]
    current_act = ""
    for b in beats:
        if b["act_ta"] != current_act:
            current_act = b["act_ta"]
            lines.append(f"### {b['act']} — {current_act}")
            lines.append("")
        lines.append(f"- **{b['beat_id']}** *[{b['on_screen_callout_ta']}]*: {b['spoken_tamil']}")
        if b["beat_id"] in interludes_after:
            it = interludes_after[b["beat_id"]]
            lines.append("")
            lines.append(f"> **🎵 {it['beat_id']} (இடை இசை — `Interlude.wav`):** {it['title_ta']}")
            lines.append("")
    lines.append("")
    return "\n".join(lines)


def render_tdl_purana_story_script(ds: str, story_meta: dict[str, Any], aa_manifest: dict[str, Any]) -> str:
    """Create a rich conversational TamilDailyLife Purana story script `.md` (not a 1-sentence stub)."""
    ctx = get_daily_astro_context(ds)
    title_ta = story_meta.get("title_ta", aa_manifest.get("temple_name_ta", ""))
    purana_src = story_meta.get("purana_source", "புராண வரலாறு")
    temple_ta = story_meta.get("temple_where_to_go_ta", "அருகிலுள்ள திருக்கோயில்")
    beats = aa_manifest["beats"]
    paragraphs = [
        f"# {title_ta} ({ds})",
        "",
        f"- **தேதி / பஞ்சாங்கம்:** {ctx['greg_date_ta']} • {ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']} ({ctx['paksha_ta']} {ctx['tithi_ta']} | {ctx['nak_ta']})",
        f"- **நூல் ஆதாரம்:** {purana_src}",
        f"- **வழிபாட்டுத் தலம்:** {temple_ta}",
        "",
        "---",
        "",
    ]
    for b in beats:
        paragraphs.append(b["spoken_tamil"])
        paragraphs.append("")
    return "\n".join(paragraphs)


def validate_manifest_strict(manifest: dict[str, Any], series_key: str) -> None:
    assert_zero_cta_and_schema(manifest, series_key)
    beats = manifest["beats"]
    unique_texts = {b["spoken_tamil"].strip() for b in beats}
    assert len(unique_texts) >= 19, f"Duplicate/repetitive beats detected in {manifest['episode_id']} ({len(unique_texts)}/20)"
    total_chars = sum(len(b["spoken_tamil"]) for b in beats)
    assert total_chars >= 1550, f"Script too short ({total_chars} chars) in {manifest['episode_id']}"
    for b in beats:
        sp = b["spoken_tamil"]
        assert not re.search(r"[0-9]", sp), f"Arabic digit found in {manifest['episode_id']} {b['beat_id']}: {sp!r}"
        assert not FORBIDDEN_SPEECH_CHARS_RE.search(sp), (
            f"Forbidden speech punctuation found in {manifest['episode_id']} {b['beat_id']}: {sp!r}"
        )


def sync_to_gdrive(local_dir: Path, remote_dir: str, excludes: list[str] | None = None) -> None:
    if not shutil.which("rclone"):
        print("[Warn] rclone binary not found; skipping Google Drive sync.", flush=True)
        return
    cmd = ["rclone", "copy", str(local_dir), remote_dir, "--transfers", "16", "--checkers", "16", "--fast-list"]
    for ex in excludes or []:
        cmd.extend(["--exclude", ex])
    subprocess.run(cmd, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate & refill 62-day spoken video script bank across all 4 series.")
    ap.add_argument("--start-date", default="", help="Start date YYYY-MM-DD (default: today IST)")
    ap.add_argument("--days", type=int, default=62, help="Number of forward days to populate (default: 62)")
    ap.add_argument("--force-rebuild", action="store_true", help="Regenerate pre-authored JSON/MD from source catalogs")
    ap.add_argument("--sync-drive", action="store_true", help="Sync data/daily_video_scripts and TDL scripts to Google Drive via rclone")
    ap.add_argument("--rclone-remote", default="gdrive:GuruKulaDesam/Assets")
    args = ap.parse_args()

    start_str = args.start_date.strip() or datetime.datetime.now(IST).date().isoformat()
    start_dt = datetime.date.fromisoformat(start_str)
    dates = [(start_dt + datetime.timedelta(days=i)).isoformat() for i in range(args.days)]

    added_aa = ensure_arivom_catalog_coverage(dates)
    if added_aa:
        print(f"[Catalog] Synthesized {added_aa} new entries in {AA_SPOKEN_CATALOG.name}", flush=True)

    DAILY_SCRIPTS_ROOT.mkdir(parents=True, exist_ok=True)
    tdl_stage_dir = DAILY_SCRIPTS_ROOT / "_tdl_story_stage"
    if tdl_stage_dir.exists():
        shutil.rmtree(tdl_stage_dir)

    schedule_rows: list[dict[str, Any]] = []
    verified_count = 0

    for ds in dates:
        day_dir = DAILY_SCRIPTS_ROOT / ds[:7] / ds
        day_dir.mkdir(parents=True, exist_ok=True)

        ctx = get_daily_astro_context(ds)
        story_meta = load_story_meta(ds)
        if not story_meta:
            raise RuntimeError(f"Missing story metadata for {ds} in tamildailylife_365 catalog!")
        story_meta["date"] = ds
        (day_dir / "story_metadata.json").write_text(
            json.dumps(story_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        day_summary: dict[str, Any] = {
            "date": ds,
            "tamil_date": f"{ctx['m_ta']} {ctx['tamil_day']}, {ctx['wd_ta']}",
            "panchangam": f"{ctx['paksha_ta']} {ctx['tithi_ta']} | {ctx['nak_ta']}",
            "series": {},
        }

        aa_manifest_for_tdl: dict[str, Any] | None = None
        for skey, builder_fn in SERIES_BUILDERS.items():
            _, manifest, meta = builder_fn(ds, force_refresh=args.force_rebuild)
            validate_manifest_strict(manifest, skey)
            verified_count += 1

            (day_dir / f"{skey}_manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            (day_dir / f"{skey}_youtube_metadata.json").write_text(
                json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            (day_dir / f"{skey}_script.md").write_text(
                render_script_markdown(manifest, meta), encoding="utf-8"
            )

            day_summary["series"][skey] = {
                "episode_id": manifest["episode_id"],
                "title": meta["title"],
                "spoken_chars": sum(len(b["spoken_tamil"]) for b in manifest["beats"]),
                "channel": manifest["channel"],
            }
            if skey == "arivom_araneri":
                aa_manifest_for_tdl = manifest

        assert aa_manifest_for_tdl is not None
        tdl_script_md = render_tdl_purana_story_script(ds, story_meta, aa_manifest_for_tdl)
        story_meta_enriched = dict(story_meta)
        story_meta_enriched["full_script_ta"] = tdl_script_md
        (day_dir / f"TamilDailyLife_{ds}_Script.md").write_text(tdl_script_md, encoding="utf-8")

        # Stage TDL assets folder for Drive (fills 2027-01-01+ missing folders cleanly)
        tdl_day_stage = tdl_stage_dir / ds
        tdl_day_stage.mkdir(parents=True, exist_ok=True)
        (tdl_day_stage / "STORY_METADATA.json").write_text(
            json.dumps(story_meta_enriched, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (tdl_day_stage / f"TamilDailyLife_{ds}_Script.md").write_text(tdl_script_md, encoding="utf-8")

        # Mirror directly to mounted local Google Drive folder if mounted
        if TDL_ASSETS_BASE.parent.exists():
            local_tdl_day = TDL_ASSETS_BASE / ds
            local_tdl_day.mkdir(parents=True, exist_ok=True)
            (local_tdl_day / "STORY_METADATA.json").write_text(
                json.dumps(story_meta_enriched, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            (local_tdl_day / f"TamilDailyLife_{ds}_Script.md").write_text(tdl_script_md, encoding="utf-8")

        schedule_rows.append(day_summary)

    # Write master index JSON + clean human-readable 2-Month Schedule Markdown
    index_payload = {
        "generated_at_ist": datetime.datetime.now(IST).isoformat(),
        "start_date": dates[0],
        "end_date": dates[-1],
        "days": len(dates),
        "total_episodes": verified_count,
        "schedule": schedule_rows,
    }
    (DAILY_SCRIPTS_ROOT / "index_62day_schedule.json").write_text(
        json.dumps(index_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    md_lines = [
        f"# அடுத்த 2 மாத தினசரி வீடியோ உரைநடை அட்டவணை ({dates[0]} முதல் {dates[-1]} வரை)",
        "",
        f"- **மொத்த நாட்கள்:** {len(dates)} நாட்கள் (`{dates[0]}` .. `{dates[-1]}`)",
        f"- **மொத்த எபிசோடுகள்:** {verified_count} முழு 20-Beat உரைநடைகள் (நாள் ஒன்றுக்கு 4 தொடர்கள் × {len(dates)} நாட்கள்)",
        "- **மாநிலப் பஞ்சாங்கம் & குரல் விதி:** நேரடித் தொடக்கம் (`<தொடர் பெயர்>! தொடரில் இன்று நாம்... பார்க்கலாம்`), ElevenLabs `ShishyanTM` (`eleven_v4` @ `91%`), Zero-CTA.",
        "",
        "| நாள் | தமிழ் தேதி | நன்றி மறவோம்! | இந்நாள், நன்னாள்! | அறிவோம், அறநெறி! | இன்றைய வாழ்வியல் வழிகாட்டி! (@TamilDailyLife) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in schedule_rows:
        s = r["series"]
        c1 = f"{s['nandri_maravom']['title'].replace('|', '•')} ({s['nandri_maravom']['spoken_chars']}c)"
        c2 = f"{s['innal_nannal']['title'].replace('|', '•')} ({s['innal_nannal']['spoken_chars']}c)"
        c3 = f"{s['arivom_araneri']['title'].replace('|', '•')} ({s['arivom_araneri']['spoken_chars']}c)"
        c4 = f"{s['tdl_daily_guide']['title'].replace('|', '•')} ({s['tdl_daily_guide']['spoken_chars']}c)"
        md_lines.append(f"| `{r['date']}` | {r['tamil_date']} | {c1} | {c2} | {c3} | {c4} |")
    (DAILY_SCRIPTS_ROOT / "SCHEDULE_2MONTHS.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    if args.sync_drive:
        print(f"[Drive] Syncing {DAILY_SCRIPTS_ROOT} -> {args.rclone_remote}/Daily_Video_Scripts/ ...", flush=True)
        sync_to_gdrive(
            DAILY_SCRIPTS_ROOT,
            f"{args.rclone_remote}/Daily_Video_Scripts",
            excludes=["_tdl_story_stage/**"],
        )
        print(f"[Drive] Syncing TDL 2-month story scripts -> {args.rclone_remote}/tamil-daily-life/ ...", flush=True)
        sync_to_gdrive(tdl_stage_dir, f"{args.rclone_remote}/tamil-daily-life")

    if tdl_stage_dir.exists():
        shutil.rmtree(tdl_stage_dir)

    print(
        f"Verified {len(dates)} days x 4 series = {verified_count} manifests "
        f"(0 errors, 0 digits, 0 CTAs) [{dates[0]} .. {dates[-1]}]",
        flush=True,
    )


if __name__ == "__main__":
    main()

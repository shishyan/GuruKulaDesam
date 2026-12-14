#!/usr/bin/env python3
"""
Build & maintain the `4i` Dual Growth Queue for `@guru-kula-desam` (UCPqB1A_WzpLJec6q69BOO3Q):
  1. `climax_shorts_queue`:
     Same-channel 38.0s Climax/Mystery Shorts (`0s` vocal hook lead, Bilingual `📖 தல அதிசயம் —`
     outlier title formula, Zero-CTA description) linked directly to each parent 16:9 தல வரலாறு
     video via YouTube Studio's native clickable `Related Video` pill (`set_gkd_short_related_video_cdp.py`).
  2. `lunar_panchangam_temple_queue`:
     Astronomical Tamil Panchangam smart publish queue (`Ep 32..147`, respecting active `Ep 29..31`
     uploads and the strict `<= 2` தல வரலாறு videos/day invariant at `07:00 IST` & `19:30 IST`),
     matching Shiva temples 24h before Pradosham/Pournami/Shivaratri, Murugan temples 24h before
     Sashti/Krittika/Thaipusam, Perumal Divya Desams 24h before Ekadashi/Thiruvonam/Saturday,
     Vinayagar shrines 24h before Chaturthi, and Amman shrines on Fridays/Pournami.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import re
import sys
from pathlib import Path

_SELF_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SELF_DIR.parent.parent if (_SELF_DIR.parent.name == "tools") else Path("/home/shishyan/GitHub/GuruKulaDesam")
for _p in (str(_REPO_ROOT), str(_SELF_DIR), "/home/shishyan/GitHub/GuruKulaDesam", "/home/shishyan/GuruKulaDesam_Local"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

from tools.tamil_panchangam_engine import IST, get_auspicious_alignment_for_datetime
from publish_gkd_temple_episode import assert_zero_promo_cta


def extract_place_en(ep_dir: Path, manifest: dict) -> str:
    if manifest.get("temple_place_en"):
        return str(manifest["temple_place_en"]).strip()
    slug = re.sub(r"^ep\d+_", "", ep_dir.name)
    slug = re.sub(r"_(pilot|kailasanathar|veerattam)$", "", slug)
    return " ".join(w.capitalize() for w in slug.split("_") if w)

BASE_EP_DIR = Path(os.environ.get("GKD_TEMPLE_WORK_ROOT") or "/home/shishyan/GuruKulaDesam_Local")
OUT_QUEUE_PATHS = [
    p
    for p in (
        Path(os.environ["GKD_4I_QUEUE_PATH"]) if os.environ.get("GKD_4I_QUEUE_PATH") else None,
        _REPO_ROOT / "production" / "shorts_metadata" / "gkd_4i_shorts_and_lunar_queue.json",
        Path("/home/shishyan/GuruKulaDesam_Local/gkd_4i_shorts_and_lunar_queue.json") if Path("/home/shishyan/GuruKulaDesam_Local").exists() else None,
    )
    if p is not None
]

SHORT_DRIP_SLOTS_IST = ((11, 30), (17, 30))  # Cleanly separated from 05:30 Post, 07:00 & 19:30 Temple Films
TEMPLE_SLOTS_IST = ((7, 0), (19, 30))        # Strict max 2 தல வரலாறு videos/day


def classify_episode_deity(manifest: dict) -> str:
    name_ta = (manifest.get("temple_name_ta") or "")
    name_en = (manifest.get("temple_name_en") or "")
    lead_text = f"{name_ta} {name_en}".lower()
    full_blob = json.dumps(manifest, ensure_ascii=False).lower()

    if any(k in lead_text for k in ("விநாயக", "பிள்ளையார்", "கணபதி", "உச்சிப்", "வலம்புரி", "vinayag", "ganesh", "pillaiyar")):
        return "vinayagar"
    if any(k in lead_text for k in ("முருக", "சுப்பிரமணிய", "கந்த", "குமர", "பழனி", "பரங்குன்ற", "செந்தூர்", "murugan", "subramanya")):
        return "murugan"
    if any(k in lead_text for k in ("சரஸ்வதி", "பகவதி", "காளி", "அம்மன்", "அம்பிகை", "மாரியம்மன்", "காமாட்சி", "மீனாட்சி", "saraswati", "bhagavathi", "kali", "amman")):
        return "amman"
    if any(k in lead_text for k in ("பெருமாள்", "நாராயண", "ரங்க", "வரத", "விஷ்ணு", "வைகுண்ட", "ஆழ்வார்", "உலகளந்த", "சக்கரபாணி", "நரசிம்ம", "perumal", "vishnu", "ranganath", "varada", "vaikunt", "narasimha", "trivikrama")):
        return "vishnu"
    if any(k in full_blob for k in ("திவ்ய தேச", "divya desam", "ஆழ்வார்")):
        if not any(k in lead_text for k in ("ஈஸ்வர", "நாதர்", "சிவ", "லிங்க", "மகாதேவ", "isvara", "nathar", "siva")):
            return "vishnu"
    return "shiva"


TRAILING_STOPWORDS_TA = (
    "&", "மற்றும்", "மீது", "கொண்ட", "தந்த", "நிற்கும்", "செதுக்கிய", "உள்ள", "ஆகிய", "என்ற", "ஒரு", "மகா",
)


def clean_hook_cut(text: str, max_len: int) -> str:
    """Trim Tamil/English hook cleanly at a word/clause boundary without dangling '&', unmatched '()', or mid-word cuts."""
    t = re.sub(r"\s+", " ", text.strip()).rstrip(" •—–-|,!&")
    if len(t) > max_len:
        # Prefer splitting at ' & ' or ' • ' if it fits cleanly
        for sep in (" • ", " & ", ", ", " — "):
            if sep in t:
                head = t.split(sep)[0].strip()
                if 12 <= len(head) <= max_len:
                    t = head
                    break
        if len(t) > max_len:
            cut = t[:max_len]
            if " " in cut:
                cut = cut.rsplit(" ", 1)[0]
            t = cut
    # Balance unmatched opening parenthesis
    if t.count("(") > t.count(")"):
        t = t.rsplit("(", 1)[0].strip()
    t = t.replace("()", "").strip(" •—–-|,!&")
    # Strip trailing dangling conjunctions/participles or dangling Tamil sandhi vallinam (க், ச், த், ப்)
    changed = True
    while changed and t:
        changed = False
        if re.search(r"(?:க்|ச்|த்|ப்)$", t):
            # Remove the sandhi-inflected incomplete modifier word (or strip the sandhi consonant if standalone noun)
            if " " in t and len(t.rsplit(" ", 1)[0]) >= 12:
                t = t.rsplit(" ", 1)[0].rstrip(" •—–-|,!&")
            else:
                t = t[:-2].rstrip(" •—–-|,!&")
            changed = True
            continue
        for sw in TRAILING_STOPWORDS_TA:
            if t.endswith(" " + sw):
                candidate = t[: -(len(sw) + 1)].rstrip(" •—–-|,!&")
                if len(candidate) >= 10:
                    t = candidate
                    changed = True
    return re.sub(r"\s+", " ", t).strip(" •—–-|,!&")


def pick_climax_window_sec(ep_dir: Path, ep_num: int = 0) -> tuple[float, float, str]:
    """Find a natural beat-aligned 0s-vocal-lead speech climax window (29s..52s) in Act 3/4 so Shorts don't all share a fixed 38s length."""
    target_min, target_ideal, target_max = 29.0, 34.0 + ((ep_num * 5) % 17), 53.0
    v4_path = ep_dir / "work_stickman_v4" / "manifest_stickman_v4.json"
    if v4_path.exists():
        try:
            v4 = json.loads(v4_path.read_text(encoding="utf-8"))
            total_dur = float(v4.get("total_duration_sec", 240.0))
            beats = v4.get("beats", [])
            speech_indices = [
                idx for idx, b in enumerate(beats)
                if b.get("segment_type") != "music"
                and (b.get("spoken_tamil") or "").strip()
                and float(b.get("start_sec", 0.0)) >= 25.0
                and float(b.get("start_sec", 0.0)) + target_min <= total_dur - 12.0
            ]
            chosen_idx = None
            for idx in speech_indices:
                b = beats[idx]
                act_s = str(b.get("act", ""))
                if "Act 3" in act_s or "Act 4" in act_s or "B09" in str(b.get("beat_id")) or "B13" in str(b.get("beat_id")):
                    chosen_idx = idx
                    break
            if chosen_idx is None and speech_indices:
                chosen_idx = speech_indices[len(speech_indices) // 2]

            if chosen_idx is not None:
                st = float(beats[chosen_idx]["start_sec"])
                hook = beats[chosen_idx].get("on_screen_callout_ta") or beats[chosen_idx].get("act_ta") or ""
                end_sec = st + target_ideal
                # Snap end_sec to the closest beat end within [target_min, target_max] so speech never cuts mid-sentence
                best_end = None
                best_diff = 999.0
                for j in range(chosen_idx, len(beats)):
                    bj = beats[j]
                    b_end = float(bj.get("end_sec", float(bj.get("start_sec", st)) + float(bj.get("duration_sec", 0.0))))
                    span = b_end - st
                    if target_min <= span <= target_max and b_end <= total_dur - 8.0:
                        diff = abs(span - target_ideal)
                        if diff < best_diff:
                            best_diff = diff
                            best_end = b_end
                dur = round((best_end - st) if best_end else min(target_ideal, total_dur - st - 10.0), 2)
                return round(st, 2), max(28.0, min(54.0, dur)), hook
        except Exception:
            pass
    fallback_dur = float(33 + ((ep_num * 5) % 16))
    return 42.0, fallback_dur, ""


def build_short_queue_item(
    ep_num: int,
    ep_dir: Path,
    manifest: dict,
    meta: dict,
    pub_rec: dict | None,
    sched_ist: datetime.datetime,
) -> dict:
    raw_name_ta = (manifest.get("temple_name_ta") or "").strip()
    fallback_place = raw_name_ta.split()[0] if raw_name_ta else ep_dir.name
    place_ta = (manifest.get("temple_place_ta") or meta.get("temple_place_ta") or fallback_place).strip()
    place_en = extract_place_en(ep_dir, manifest)
    place_en_tag = re.sub(r"[^A-Za-z0-9]", "", place_en)
    place_ta_tag = re.sub(r"\s+", "", place_ta)
    full_title = meta.get("title") or (pub_rec or {}).get("title") or f"{place_ta} தல வரலாறு | {place_en}"
    lead_hook = full_title.split("|")[0].strip().rstrip("!")
    start_sec, dur_sec, beat_hook = pick_climax_window_sec(ep_dir, ep_num=ep_num)
    raw_hook = lead_hook if len(lead_hook) <= 40 else (beat_hook.rstrip("!") if 10 <= len(beat_hook) <= 40 else lead_hook)

    suffix = f" | {place_ta} | {place_en} #Shorts"
    prefix = "📖 தல அதிசயம் — "
    budget = 96 - len(prefix) - len(suffix) - 1
    if budget >= 14:
        chosen_hook = clean_hook_cut(raw_hook, budget)
        short_title = f"{prefix}{chosen_hook}!{suffix}"
    else:
        alt_suffix = f" | {place_en} #Shorts"
        alt_budget = max(16, 96 - len(prefix) - len(alt_suffix) - 1)
        chosen_hook = clean_hook_cut(raw_hook, alt_budget)
        short_title = f"{prefix}{chosen_hook}!{alt_suffix}"[:98]

    parent_vid = (pub_rec or {}).get("video_id") or ""
    full_url_line = f"https://youtu.be/{parent_vid}\n" if parent_vid else ""
    short_desc = (
        f"{place_en} Temple History & Architecture #Shorts\n"
        f"{short_title}\n\n"
        f"முழு தல வரலாறு காணொளி (Full 1080p Master Film):\n"
        f"{full_title}\n"
        f"{full_url_line}\n"
        f"குரு குல தேசம் (GuruKulaDesam) — தென்னிந்தியத் திருக்கோயில் தல வரலாறு தொடர் (EP{ep_num:02d}).\n\n"
        f"#Shorts #{place_en_tag} #தலவரலாறு #{place_ta_tag}"
    ).strip()

    assert_zero_promo_cta(short_title, short_desc)

    return {
        "queue_id": f"GKD_SHORT_EP{ep_num:02d}",
        "episode_num": ep_num,
        "episode_dir": ep_dir.name,
        "temple_place_ta": place_ta,
        "place_en": place_en,
        "deity": classify_episode_deity(manifest),
        "parent_video_id": parent_vid or None,
        "parent_title": full_title,
        "native_related_video_id": parent_vid or f"PENDING_EP{ep_num:02d}_UPLOAD",
        "slice_start_sec": start_sec,
        "slice_duration_sec": dur_sec,
        "vocal_lead_delay_sec": 0.0,
        "short_title": short_title,
        "short_description": short_desc,
        "scheduled_publish_at_ist": sched_ist.strftime("%Y-%m-%d %H:%M IST"),
        "scheduled_publish_at_utc": sched_ist.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "ready_to_slice_and_link" if parent_vid else "awaiting_parent_render",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-date", default="", help="Start date YYYY-MM-DD IST for lunar schedule (default: max(tomorrow, 2026-12-21))")
    args = ap.parse_args()

    today_ist = datetime.datetime.now(IST).date()
    default_start = max(today_ist + datetime.timedelta(days=1), datetime.date(2026, 12, 21))
    start_date = datetime.date.fromisoformat(args.start_date) if args.start_date else default_start

    existing_shorts_by_qid: dict[str, dict] = {}
    if OUT_QUEUE_PATHS[1].exists():
        try:
            prev_q = json.loads(OUT_QUEUE_PATHS[1].read_text(encoding="utf-8"))
            for item in prev_q.get("climax_shorts_queue", []):
                if item.get("status") == "scheduled" and item.get("queue_id"):
                    existing_shorts_by_qid[item["queue_id"]] = item
        except Exception:
            pass

    ep_dirs = sorted(
        [Path(p) for p in glob.glob(str(BASE_EP_DIR / "ep[0-9]*_*")) if Path(p).is_dir()],
        key=lambda p: int(p.name.split("_")[0][2:]),
    )

    climax_shorts_queue: list[dict] = []
    unscheduled_eps: list[dict] = []

    short_cursor_date = start_date + datetime.timedelta(days=1)
    short_slot_idx = 0

    for ep_dir in ep_dirs:
        ep_num = int(ep_dir.name.split("_")[0][2:])
        mfiles = [p for p in sorted(ep_dir.glob("*manifest*.json")) if "stickman" not in p.name]
        if not mfiles:
            continue
        manifest = json.loads(mfiles[0].read_text(encoding="utf-8"))
        meta_path = ep_dir / f"{ep_dir.name}_v4_youtube_metadata.json"
        if not meta_path.exists():
            alt_meta = sorted(ep_dir.glob("*youtube_metadata.json"))
            meta_path = alt_meta[0] if alt_meta else meta_path
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

        pub_files = sorted(ep_dir.glob("*_youtube_metadata.published.json"))
        pub_rec = json.loads(pub_files[0].read_text(encoding="utf-8")) if pub_files else None

        qid = f"GKD_SHORT_EP{ep_num:02d}"
        if qid in existing_shorts_by_qid:
            climax_shorts_queue.append(existing_shorts_by_qid[qid])
        else:
            hh, mm = SHORT_DRIP_SLOTS_IST[short_slot_idx]
            sched_ist = datetime.datetime(
                short_cursor_date.year, short_cursor_date.month, short_cursor_date.day, hh, mm, tzinfo=IST
            )
            climax_shorts_queue.append(build_short_queue_item(ep_num, ep_dir, manifest, meta, pub_rec, sched_ist))
            short_slot_idx += 1
            if short_slot_idx >= len(SHORT_DRIP_SLOTS_IST):
                short_slot_idx = 0
                short_cursor_date += datetime.timedelta(days=1)

        # Collect ALL unpublished episodes (Ep 22..147) for Lunar Panchangam Smart Queue
        if not pub_rec:
            unscheduled_eps.append({
                "ep_num": ep_num,
                "ep_dir": ep_dir.name,
                "temple_place_ta": (manifest.get("temple_place_ta") or "").strip(),
                "temple_name_ta": (manifest.get("temple_name_ta") or "").strip(),
                "title": meta.get("title", ""),
                "deity": classify_episode_deity(manifest),
            })

    # Prioritize ep123_thiruvaiyaru at the front of the pool (ready script/assets priority)
    unscheduled_eps.sort(key=lambda x: (0 if x["ep_num"] == 123 else 1, x["ep_num"]))
    pool = list(unscheduled_eps)
    lunar_queue: list[dict] = []

    slot_dt_list: list[datetime.datetime] = []
    for d_off in range(0, max(365, len(pool) + 30)):
        d = start_date + datetime.timedelta(days=d_off)
        for hh, mm in TEMPLE_SLOTS_IST:
            slot_dt_list.append(datetime.datetime(d.year, d.month, d.day, hh, mm, tzinfo=IST))
            if len(slot_dt_list) >= len(pool):
                break
        if len(slot_dt_list) >= len(pool):
            break

    for slot_ist in slot_dt_list:
        if not pool:
            break
        # Look 24 hours ahead of the release slot so the video indexes BEFORE the Tithi/Festival search spike!
        spike_target_dt = slot_ist + datetime.timedelta(hours=24)
        panch = get_auspicious_alignment_for_datetime(spike_target_dt)
        target_deity = panch.get("primary_deity") or "shiva"
        secondary_deity = panch.get("secondary_deity") or "shiva"
        forbidden = set(panch.get("forbidden_deities") or [])
        is_vratham = bool(panch.get("is_major_vratham"))
        events = panch.get("special_events") or []

        chosen_idx = None
        if is_vratham:
            # First try exact primary deity match (e.g. Shiva 24h before Pradosham, Murugan 24h before Sashti/Krittika, Vishnu 24h before Ekadashi)
            for idx, item in enumerate(pool):
                if item["deity"] == target_deity and item["deity"] not in forbidden:
                    chosen_idx = idx
                    break
            if chosen_idx is None:
                for idx, item in enumerate(pool):
                    if item["deity"] == secondary_deity and item["deity"] not in forbidden:
                        chosen_idx = idx
                        break
        else:
            # Weekday alignment fallback (e.g., Saturday -> Vishnu, Friday -> Amman/Shiva, Tuesday -> Murugan)
            for idx, item in enumerate(pool):
                if item["deity"] == target_deity and item["deity"] not in forbidden:
                    chosen_idx = idx
                    break

        if chosen_idx is None:
            for idx, item in enumerate(pool):
                if item["deity"] not in forbidden:
                    chosen_idx = idx
                    break
        if chosen_idx is None:
            chosen_idx = 0

        picked = pool.pop(chosen_idx)
        lunar_queue.append({
            "queue_rank": len(lunar_queue) + 1,
            "episode_num": picked["ep_num"],
            "episode_dir": picked["ep_dir"],
            "temple_place_ta": picked["temple_place_ta"],
            "deity": picked["deity"],
            "title": picked["title"],
            "publish_slot_ist": slot_ist.strftime("%Y-%m-%d %H:%M IST"),
            "publish_slot_utc": slot_ist.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "lead_24h_for_date_ist": spike_target_dt.strftime("%Y-%m-%d"),
            "aligned_panchangam_occasion": panch.get("occasion_badge_ta", ""),
            "aligned_special_events": events,
            "is_24h_pre_vratham_spike": is_vratham,
        })

    deity_counts: dict[str, int] = {}
    for x in lunar_queue:
        deity_counts[x["deity"]] = deity_counts.get(x["deity"], 0) + 1

    payload = {
        "generated_at": datetime.datetime.now(IST).isoformat(),
        "channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "channel_handle": "@guru-kula-desam",
        "invariants": {
            "zero_cta_validated": True,
            "max_temple_videos_per_ist_day": 2,
            "temple_slots_ist": ["07:00 IST", "19:30 IST"],
            "climax_short_slots_ist": ["11:30 IST", "17:30 IST"],
            "short_duration_sec": 38.0,
            "native_studio_related_video_helper": "/home/shishyan/GuruKulaDesam_Local/set_gkd_short_related_video_cdp.py",
        },
        "summary": {
            "climax_shorts_queued": len(climax_shorts_queue),
            "climax_shorts_ready_now": sum(1 for x in climax_shorts_queue if x["status"] == "ready_to_slice_and_link"),
            "lunar_panchangam_episodes_queued": len(lunar_queue),
            "vratham_24h_spike_matches": sum(1 for x in lunar_queue if x["is_24h_pre_vratham_spike"]),
            "deity_distribution_queued": deity_counts,
        },
        "climax_shorts_queue": climax_shorts_queue,
        "lunar_panchangam_temple_queue": lunar_queue,
    }

    for out_p in OUT_QUEUE_PATHS:
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[4i Queue] Wrote {out_p}")

    print("\n=== 4i QUEUE SUMMARY ===")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    print("\n--- Sample Climax Shorts (Ready Now w/ Native Related Video ID) ---")
    for s in climax_shorts_queue[:5]:
        print(f"  {s['queue_id']} | parent={s['parent_video_id']} | slice={s['slice_start_sec']}s+{s['slice_duration_sec']}s | {s['scheduled_publish_at_ist']} | {s['short_title']}")
    print("\n--- Sample 24h Pre-Vratham Lunar Queue Matches (Ep 32+) ---")
    shown = 0
    for lq in lunar_queue:
        if lq["is_24h_pre_vratham_spike"]:
            print(f"  Rank {lq['queue_rank']:02d} | {lq['publish_slot_ist']} -> [24h before {lq['aligned_special_events']}] | ({lq['deity']}) {lq['episode_dir']} | {lq['title'][:58]}")
            shown += 1
            if shown >= 10:
                break


if __name__ == "__main__":
    main()

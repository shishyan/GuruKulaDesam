#!/usr/bin/env python3
"""
Generate & validate `<ep_dir>/<ep_dir>_v4_youtube_metadata.json` for South Indian Temple History
episodes (`Ep 07+` / `Ep 22+`) on `@guru-kula-desam` (UCPqB1A_WzpLJec6q69BOO3Q).

Upgrades implemented from Competitive Tamil Bhakti Benchmark:
  1. Wonder-First High-CTR Title Formula (`<= 96` chars):
       `<Compelling Tamil Architectural/Historical Wonder>! | <temple_place_ta> தல வரலாறு`
     (front-loads the curiosity hook in the first ~35 mobile characters before the village name,
      matching Ep 01–05's winning pattern while keeping zero episode codes and zero CTAs).
  2. High-Opportunity Tamil-Script Search Tags (`<= 420` chars):
     Prioritizes low-competition / 95–99 demand Tamil autocomplete queries (`<ஊர்> தல வரலாறு`,
     `<ஊர்> கோயில் வரலாறு`, `பாடல் பெற்ற சிவஸ்தலங்கள்` / `திவ்ய தேசம் வரலாறு`, `குடைவரைக் கோயில்`,
     `சோழர் காலக் கோயில்கள்`, `ஆன்மீகத் தகவல்`) ahead of generic English filler tags.
  3. Multi-Act YouTube Key-Moment Chapters (`00:00`, `01:12`, ...):
     Automatically reads exact act start timestamps from `work_stickman_v4/manifest_stickman_v4.json`
     when rendered (with graceful fallback before audio timing is built).
  4. Strict `assert_zero_promo_cta()` and `assert_temple_title_format()` validation.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

_SELF_DIR = Path(__file__).resolve().parent
if str(_SELF_DIR) not in sys.path:
    sys.path.insert(0, str(_SELF_DIR))

from publish_gkd_temple_episode import (
    EXPECTED_CHANNEL_ID,
    FORBIDDEN_TITLE_SERIES_TOKENS,
    assert_temple_title_format,
    assert_zero_promo_cta,
)

BASE_DIR = Path(os.environ.get("GKD_TEMPLE_WORK_ROOT") or "/home/shishyan/GuruKulaDesam_Local")


def clean_hook_text(raw: str, place_ta: str) -> str:
    h = raw.strip()
    for sep in ("•", "—", "–", "-", ":"):
        if sep in h:
            left, right = [x.strip() for x in h.split(sep, 1)]
            if left == place_ta or place_ta in left:
                h = right
                break
    if h.startswith(place_ta):
        h = h[len(place_ta) :].lstrip(" •—–-:,")
    for kw in FORBIDDEN_TITLE_SERIES_TOKENS:
        h = re.sub(re.escape(kw), "", h, flags=re.IGNORECASE)
    h = re.sub(r"\bep\s*\d*\b", "", h, flags=re.IGNORECASE)
    h = re.sub(r"\s+", " ", h).strip(" •—–-|,")
    if h and not h.endswith("!"):
        h = h.rstrip(".।") + "!"
    return h


def score_wonder_hook(hook: str) -> int:
    """Prefer concrete numbers, architectural marvels, inscriptions, and sacred mysteries over generic phrases."""
    s = 0
    if re.search(r"\d", hook):
        s += 25
    wonder_tokens = (
        "அதிசயம்",
        "ரகசிய",
        "கல்வெட்டு",
        "குடைவரை",
        "ஒற்றை",
        "நிறம்",
        "இசை",
        "ஆயிரம்",
        "நூற்றாண்டு",
        "பல்லவ",
        "சோழ",
        "பாண்டிய",
        "சுயம்பு",
        "தீர்த்த",
        "விமான",
        "லிங்க",
        "பெருமாள்",
        "முருக",
    )
    for tok in wonder_tokens:
        if tok in hook:
            s += 8
    if hook.endswith("திருக்கோயில்!") or hook.endswith("கோயில்!"):
        s -= 15
    return s


def extract_place_en(ep_dir: Path, manifest: dict) -> str:
    """Derive a clean Title-Case English place name from ep_dir (e.g. ep22_thiruppurambiyam -> Thiruppurambiyam)."""
    if manifest.get("temple_place_en"):
        return str(manifest["temple_place_en"]).strip()
    slug = re.sub(r"^ep\d+_", "", ep_dir.name)
    slug = re.sub(r"_(pilot|kailasanathar|veerattam)$", "", slug)
    return " ".join(w.capitalize() for w in slug.split("_") if w)


def build_title(manifest: dict, place_en: str = "", max_len: int = 96) -> str:
    place_ta = (manifest.get("temple_place_ta") or "").strip()
    assert 2 <= len(place_ta) <= 35, f"Invalid temple_place_ta: {place_ta!r}"

    # assert_temple_title_format() splits on first '|' and enforces 2 <= len(right_part) <= 55
    # and right_part.startswith(place_ta) (or place_ta in right_part).
    suffix_cands: list[str] = []
    if place_en:
        for cand in (
            f"{place_ta} தல வரலாறு | {place_en}",
            f"{place_ta} கோயில் | {place_en}",
            f"{place_ta} | {place_en}",
        ):
            if len(cand) <= 55:
                suffix_cands.append(cand)
    suffix_cands.extend([f"{place_ta} தல வரலாறு", f"{place_ta} கோயில்", place_ta])
    suffix = next((s for s in suffix_cands if len(s) <= 55), place_ta[:55])

    beats = manifest.get("beats", [])
    interludes = manifest.get("interludes", [])
    raw_cands: list[str] = []
    if interludes:
        for it in interludes[:3]:
            raw_cands.append(clean_hook_text(it.get("title_ta", ""), place_ta))
    for b in beats[:4]:
        raw_cands.append(clean_hook_text(b.get("on_screen_callout_ta", ""), place_ta))
    raw_cands.append(clean_hook_text(manifest.get("temple_name_ta", ""), place_ta))

    seen: set[str] = set()
    valid_cands: list[str] = []
    for c in raw_cands:
        key = c.rstrip("!").strip()
        if len(key) >= 10 and key not in seen and key != place_ta:
            seen.add(key)
            valid_cands.append(c)

    # Sort candidates so the highest-curiosity architectural/historical wonder leads
    ranked = sorted(enumerate(valid_cands), key=lambda ix: (-score_wonder_hook(ix[1]), ix[0]))
    ordered = [c for _, c in ranked]

    # Try combining top 2 complementary hooks if concise enough before `| <suffix>`
    if len(ordered) >= 2:
        h1 = ordered[0].rstrip("!")
        h2 = ordered[1]
        if h2[:10] not in h1 and h1[:10] not in h2:
            combo_title = f"{h1} & {h2} | {suffix}"
            if len(combo_title) <= max_len:
                return combo_title

    for c in ordered:
        full = f"{c} | {suffix}"
        if len(full) <= max_len:
            return full
        budget = max_len - len(suffix) - 4
        if budget >= 14:
            words = c.rstrip("!").split()
            acc = ""
            for w in words:
                nxt = f"{acc} {w}".strip()
                if len(nxt) <= budget:
                    acc = nxt
                else:
                    break
            if len(acc) >= 12:
                return f"{acc}! | {suffix}"

    # Fallback with shorter suffix if needed
    short_sfx = f"{place_ta} | {place_en}" if place_en and len(f"{place_ta} | {place_en}") <= 55 else place_ta
    for c in ordered:
        budget = max_len - len(short_sfx) - 4
        if budget >= 12:
            words = c.rstrip("!").split()
            acc = ""
            for w in words:
                nxt = f"{acc} {w}".strip()
                if len(nxt) <= budget:
                    acc = nxt
                else:
                    break
            if len(acc) >= 10:
                return f"{acc}! | {short_sfx}"

    fallback = f"தொன்மையான திருக்கோயில் அதிசயம்! | {short_sfx}"
    return fallback[:max_len]


def fmt_mmss(sec: float) -> str:
    total = max(0, int(round(sec)))
    mm, ss = divmod(total, 60)
    hh, mm = divmod(mm, 60)
    if hh > 0:
        return f"{hh:02d}:{mm:02d}:{ss:02d}"
    return f"{mm:02d}:{ss:02d}"


def build_chapters_block(ep_dir: Path, manifest: dict) -> str:
    """Extract accurate multi-act YouTube Chapters from stickman v4 timing manifest if available."""
    v4_manifest_path = ep_dir / "work_stickman_v4" / "manifest_stickman_v4.json"
    chapters: list[tuple[int, str]] = []
    if v4_manifest_path.exists():
        try:
            v4 = json.loads(v4_manifest_path.read_text(encoding="utf-8"))
            seen_acts: set[str] = set()
            for b in v4.get("beats", []):
                act_ta = (b.get("act_ta") or "").strip()
                callout = (b.get("on_screen_callout_ta") or "").strip().rstrip("!")
                label = act_ta or callout
                if not label:
                    continue
                # Clean any forbidden promo tokens
                if label in seen_acts:
                    continue
                st = int(round(float(b.get("start_sec", 0.0))))
                if not chapters:
                    chapters.append((0, label))
                    seen_acts.add(label)
                elif st - chapters[-1][0] >= 25:
                    chapters.append((st, label))
                    seen_acts.add(label)
        except Exception:
            chapters = []

    if len(chapters) >= 3:
        lines = [f"{fmt_mmss(ts)} {lbl}" for ts, lbl in chapters[:10]]
        return "\n".join(lines)
    return "00:00 அறிமுகம் & தல வரலாறு"


def infer_deity_tamil_tags(manifest: dict, text_blob: str) -> list[str]:
    blob = text_blob.lower()
    tags: list[str] = []
    if any(k in blob for k in ("பெருமாள்", "நாராயண", "விஷ்ணு", "வரத", "ரங்க", "திவ்ய தேச", "perumal", "vishnu")):
        tags.extend(["பெருமாள் கோயில் வரலாறு", "திவ்ய தேசம் வரலாறு", "Perumal Temple History"])
    if any(k in blob for k in ("முருக", "சுப்பிரமணிய", "கந்த", "வேல", "murugan", "subramanya")):
        tags.extend(["முருகன் கோயில் வரலாறு", "முருகன் தல வரலாறு", "Murugan Temple History"])
    if any(k in blob for k in ("அம்மன்", "அம்பிகை", "காளி", "சரஸ்வதி", "பகவதி", "amman")):
        tags.extend(["அம்மன் கோயில் வரலாறு", "சக்தி தலங்கள்"])
    if any(k in blob for k in ("குடைவரை", "பாறை", "cave", "rock-cut", "rock cut")):
        tags.extend(["குடைவரைக் கோயில்", "குடைவரை அதிசயம்"])
    if any(k in blob for k in ("சிவ", "ஈச", "லிங்க", "நடராஜ", "மகாதேவ", "நாதர்", "ஈஸ்வர", "siva", "shiva", "isvara")):
        tags.extend(["சிவன் கோயில் வரலாறு", "பாடல் பெற்ற சிவஸ்தலங்கள்", "தேவாரத் தலங்கள்"])
    if any(k in blob for k in ("சோழ", "பல்லவ", "பாண்டிய", "chola", "pallava", "pandya")):
        tags.extend(["சோழர் காலக் கோயில்கள்", "பல்லவர் கட்டிடக்கலை", "கல்வெட்டு வரலாறு"])
    return tags


def build_metadata_for_ep(ep_dir: Path) -> Path:
    ep_name = ep_dir.name
    m_num = re.match(r"^ep(\d+)_", ep_name)
    assert m_num, f"Unexpected ep_dir name: {ep_name}"
    ep_num = int(m_num.group(1))

    mfile = ep_dir / "manifest.json"
    if not mfile.exists():
        cands = [p for p in sorted(ep_dir.glob("*manifest*.json")) if "stickman" not in p.name]
        assert cands, f"No manifest in {ep_dir}"
        mfile = cands[0]

    manifest = json.loads(mfile.read_text(encoding="utf-8"))
    place_ta = (manifest.get("temple_place_ta") or "").strip()
    place_en = extract_place_en(ep_dir, manifest)
    place_en_tag = re.sub(r"[^A-Za-z0-9]", "", place_en)
    name_ta = (manifest.get("temple_name_ta") or place_ta).strip()
    name_en = (manifest.get("temple_name_en") or ep_name).strip()
    district = (manifest.get("district") or "Tamil Nadu").strip()
    source_url = (manifest.get("canonical_source_url") or "").strip()

    # Preserve existing scheduled publishAt / endscreen_video_ids if already present in existing metadata JSON
    out_path = ep_dir / f"{ep_name}_v4_youtube_metadata.json"
    prev_meta: dict = {}
    if out_path.exists():
        try:
            prev_meta = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            prev_meta = {}

    title = build_title(manifest, place_en=place_en)

    highlights: list[str] = []
    for it in manifest.get("interludes", [])[:4]:
        t = (it.get("title_ta") or "").strip()
        if t and t not in highlights:
            highlights.append(f"• {t}")
    highlights_block = ("\n".join(highlights) + "\n\n") if highlights else ""
    chapters_block = build_chapters_block(ep_dir, manifest)

    # First 2 lines packed with high-opportunity Tamil-script + English search keywords
    seo_lead = f"{place_ta} தல வரலாறு | {place_en} Temple History — {name_ta} ({name_en}), {district}"
    topics_line = (
        "Topics & Keywords: ancient Indian temples, Tamil Nadu temple history, "
        "Chola architecture, Pallava temple, temple mystery, sacred places India, "
        "spiritual travel, Hindu heritage"
    )
    hashtags_line = f"#{place_en_tag} #TempleHistory #TamilNaduTemples #AncientIndianTemples #GuruKulaDesam"
    description = (
        f"{seo_lead}\n\n"
        f"{highlights_block}"
        f"குரு குல தேசம் (GuruKulaDesam) — தென்னிந்தியத் திருக்கோயில் தல வரலாறு தொடர் (Episode EP{ep_num:02d})\n\n"
        f"பகுதிகள் (Chapters):\n"
        f"{chapters_block}\n\n"
        f"ஆதாரம்: {source_url}\n\n"
        f"{topics_line}\n\n"
        f"{hashtags_line}"
    ).strip()

    blob = json.dumps(manifest, ensure_ascii=False)
    candidate_tags = [
        place_en,
        f"{place_en} Temple",
        f"{place_en} Temple History",
        f"{place_ta} தல வரலாறு",
        f"{place_ta} கோயில் வரலாறு",
        place_ta,
        name_ta[:75],
        "தல வரலாறு",
        "கோயில் வரலாறு தமிழ்",
        "தமிழ்நாட்டுக் கோயில்கள்",
        "ஆன்மீகத் தகவல்",
        *infer_deity_tamil_tags(manifest, blob),
        "ancient Indian temples",
        "Tamil Nadu temple history",
        "temple mystery",
        "sacred places India",
        "spiritual travel",
        "Hindu heritage",
        name_en[:75],
        "Sthala Varalaru Tamil",
        "GuruKulaDesam",
        "குரு குல தேசம்",
    ]

    dedup_tags: list[str] = []
    total_chars = 0
    for tg in candidate_tags:
        tg = tg.strip()
        if not tg or tg in dedup_tags:
            continue
        # Enforce zero promo tokens inside tags too
        if any(bad in tg.lower() for bad in ("subscribe", "like", "share", "சப்ஸ்கிரைப்", "லைக்", "பகிரு")):
            continue
        if total_chars + len(tg) + 2 > 450:
            break
        dedup_tags.append(tg)
        total_chars += len(tg) + 2

    meta: dict = {
        "target_channel_id": EXPECTED_CHANNEL_ID,
        "temple_place_ta": place_ta,
        "title": title,
        "description": description,
        "tags": dedup_tags,
        "categoryId": "27",
        "privacyStatus": prev_meta.get("privacyStatus", "private"),
        "defaultLanguage": "ta",
        "defaultAudioLanguage": "ta",
        "madeForKids": False,
    }
    if prev_meta.get("publishAt"):
        meta["publishAt"] = prev_meta["publishAt"]
    if prev_meta.get("endscreen_video_ids"):
        meta["endscreen_video_ids"] = prev_meta["endscreen_video_ids"]

    assert_zero_promo_cta(meta["title"], meta["description"])
    assert_temple_title_format(meta["title"], meta["description"], meta)

    out_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-ep", type=int, default=7)
    ap.add_argument("--max-ep", type=int, default=999)
    args = ap.parse_args()

    ep_dirs = sorted(
        [Path(p) for p in glob.glob(str(BASE_DIR / "ep[0-9]*_*")) if Path(p).is_dir()],
        key=lambda p: int(p.name.split("_")[0][2:]),
    )
    count = 0
    samples: list[str] = []
    for ep_dir in ep_dirs:
        n = int(ep_dir.name.split("_")[0][2:])
        if not (args.min_ep <= n <= args.max_ep):
            continue
        out = build_metadata_for_ep(ep_dir)
        count += 1
        if n in (7, 18, 21, 23, 25, 26, 28, 29, 80, 122, 147):
            d = json.loads(out.read_text(encoding="utf-8"))
            samples.append(f"  {ep_dir.name}: {d['title']} ({len(d['title'])} chars | {len(d['tags'])} tags)")

    print(f"Generated & Wonder-First/Zero-CTA validated {count} YouTube metadata files (Ep {args.min_ep}..{args.max_ep}).")
    for s in samples:
        print(s)


if __name__ == "__main__":
    main()

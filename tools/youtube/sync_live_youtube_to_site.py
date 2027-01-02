#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Guru Kula Desam — Autonomous Top-Down YouTube Channel Sync
==========================================================
Runs every 3 hours via GitHub Actions (.github/workflows/sync-youtube.yml)
or manually (`python3 tools/youtube/sync_live_youtube_to_site.py`).

Pipeline:
  1. Fetches public `/videos` and `/shorts` from `@guru-kula-desam` via zero-quota
     `yt-dlp --flat-playlist` (falling back to the official YouTube Atom RSS feed).
  2. Routes every new and existing video deterministically through `taxonomy_router.py`
     into:
       - 4 Earthly Vedic Neris (`illara_neri`, `dharma_neri`, `bhakti_neri`, `gnana_neri`)
       - 28 Vedic Sub-Categories (`1.1`..`4.7`) & Child Age-Growth Stage (`4-6`..`16-18`)
       - ONE exact single dedicated home page (`CATEGORY_HOME_PAGES`).
  3. Regenerates `docs/assets/data/catalog.json`, `docs/assets/data/catalog.js`, and
     rebuilds `const PAGE_ITEMS = [...]` across all 11 dedicated subpages from the
     single source of truth (guaranteeing 0 cross-page duplicates forever).
  4. Runs `tools/website_architecture/scripts/validate_taxonomy_hierarchy.py` to
     enforce 100% Top-Down Hierarchy compliance before syncing `docs/` -> `./` & `site/`.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(THIS_DIR, "..", ".."))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

import taxonomy_router as tr  # noqa: E402

CHANNEL_SOURCES = [
    ("https://www.youtube.com/@guru-kula-desam/videos", False),
    ("https://www.youtube.com/@guru-kula-desam/shorts", True),
    ("https://www.youtube.com/@GuruKulaDesam/shorts", True),
    ("https://www.youtube.com/@GuruKulaDesam2/shorts", True),
]
CHANNEL_RSS_URLS = [
    "https://www.youtube.com/feeds/videos.xml?channel_id=UCPqB1A_WzpLJec6q69BOO3Q",
    "https://www.youtube.com/feeds/videos.xml?channel_id=UCGUmNzaV_OUFbsNdHJQtaNQ",
]

DOCS_DIR = os.path.join(ROOT_DIR, "docs")
CATALOG_JSON_PATH = os.path.join(DOCS_DIR, "assets", "data", "catalog.json")
CATALOG_JS_PATH = os.path.join(DOCS_DIR, "assets", "data", "catalog.js")
CATALOG_INDEX_JS_PATH = os.path.join(DOCS_DIR, "assets", "data", "catalog_index.js")
VIDEO_CHUNKS_DIR = os.path.join(DOCS_DIR, "assets", "data", "video_chunks")
VALIDATOR_PATH = os.path.join(ROOT_DIR, "tools", "website_architecture", "scripts", "validate_taxonomy_hierarchy.py")
SYNC_TRIFOLDER_PATH = os.path.join(ROOT_DIR, "tools", "sync", "sync_trifolder.py")

INDEX_FIELDS = (
    "id", "title", "type", "is_short", "duration", "category",
    "home_page", "adhikaram", "neri", "neri_ta", "sub_neri",
    "sub_neri_ta", "age_band", "age_label",
)
DETAIL_CHUNK_SIZE = 30


def build_lightweight_catalog_index(catalog: dict) -> dict:
    """
    Build a lightweight index (`catalog_index.js`) without heavy lyrics/meanings/descriptions,
    plus chunked detail JSON files (`video_chunks/chunk_<n>.json`, 30 items/chunk) so
    `youtube.html` keeps only a bounded slice of video details in memory at a time.
    """
    os.makedirs(VIDEO_CHUNKS_DIR, exist_ok=True)
    # Remove stale chunk files
    for fname in os.listdir(VIDEO_CHUNKS_DIR):
        if fname.startswith("chunk_") and fname.endswith(".json"):
            os.remove(os.path.join(VIDEO_CHUNKS_DIR, fname))

    slim_catalog = {}
    chunk_map = {}
    all_details = []
    seen = set()

    for ck, arr in catalog.items():
        if not isinstance(arr, list):
            continue
        slim_arr = []
        for it in arr:
            if not isinstance(it, dict) or not it.get("id"):
                continue
            vid = it["id"]
            slim_arr.append({k: it[k] for k in INDEX_FIELDS if k in it and it[k] not in (None, "")})
            if vid not in seen:
                seen.add(vid)
                all_details.append(it)
        slim_catalog[ck] = slim_arr

    num_chunks = 0
    for start in range(0, len(all_details), DETAIL_CHUNK_SIZE):
        chunk_items = all_details[start : start + DETAIL_CHUNK_SIZE]
        chunk_obj = {}
        for it in chunk_items:
            vid = it["id"]
            chunk_map[vid] = num_chunks
            chunk_obj[vid] = {
                "author": it.get("author", ""),
                "source": it.get("source", ""),
                "description": it.get("description", ""),
                "lyrics": it.get("lyrics", ""),
                "meaning": it.get("meaning", ""),
            }
        chunk_path = os.path.join(VIDEO_CHUNKS_DIR, f"chunk_{num_chunks}.json")
        with open(chunk_path, "w", encoding="utf-8") as cf:
            json.dump(chunk_obj, cf, ensure_ascii=False, separators=(",", ":"))
        num_chunks += 1

    with open(CATALOG_INDEX_JS_PATH, "w", encoding="utf-8") as f:
        f.write("// Auto-generated Lightweight Video Index (no heavy lyrics/meanings in RAM)\n")
        f.write("window.GKD_SITE_CATALOG = ")
        json.dump(slim_catalog, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\nwindow.GURUKULA_CATALOG = window.GKD_SITE_CATALOG;\n")
        f.write("window.GKD_VIDEO_CHUNK_MAP = ")
        json.dump(chunk_map, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\nwindow.GURUKULA_ITEMS_BY_ID = {};\n")
        f.write(
            "Object.values(window.GKD_SITE_CATALOG).forEach(function(arr){ "
            "if(Array.isArray(arr)) arr.forEach(function(it){ window.GURUKULA_ITEMS_BY_ID[it.id] = it; }); });\n"
        )

    size_kb = os.path.getsize(CATALOG_INDEX_JS_PATH) / 1024.0
    print(f"[Sync] Wrote lightweight catalog_index.js ({size_kb:.1f} KB) + {num_chunks} video detail chunks ({len(all_details)} videos).")
    return {"videos": len(all_details), "chunks": num_chunks, "index_kb": round(size_kb, 1)}

MASTER_CATALOG_PATHS = [
    os.path.join(ROOT_DIR, "master_all_598_songs_catalog.json"),
    os.path.join(DOCS_DIR, "assets", "data", "master_all_598_songs_catalog.json"),
]


def fetch_live_channel_videos() -> dict:
    """Returns {video_id: {id, title, duration, is_short, url}} across official channels."""
    discovered = {}
    print("[Sync] Fetching live YouTube uploads & shorts via yt-dlp...")
    for tab_url, is_short_tab in CHANNEL_SOURCES:
        try:
            cmd = [
                sys.executable,
                "-m",
                "yt_dlp",
                "--flat-playlist",
                "--dump-single-json",
                "--no-warnings",
                tab_url,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=90)
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout)
                entries = data.get("entries") or []
                print(f"  [yt-dlp] {tab_url} -> {len(entries)} items")
                for e in entries:
                    vid = (e or {}).get("id")
                    if vid and len(vid) == 11:
                        prev = discovered.get(vid, {})
                        discovered[vid] = {
                            "id": vid,
                            "title": e.get("title") or prev.get("title", ""),
                            "duration": e.get("duration") or prev.get("duration"),
                            "is_short": bool(prev.get("is_short") or is_short_tab),
                            "url": f"https://www.youtube.com/watch?v={vid}",
                        }
        except Exception as exc:
            print(f"  [yt-dlp] Warning for {tab_url}: {exc}")

    if discovered:
        return discovered

    print("[Sync] Falling back to public YouTube Atom RSS feeds...")
    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    for rss_url in CHANNEL_RSS_URLS:
        try:
            req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
                for entry in root.findall("atom:entry", ns):
                    vid_el = entry.find("yt:videoId", ns)
                    title_el = entry.find("atom:title", ns)
                    if vid_el is not None and vid_el.text:
                        vid = vid_el.text.strip()
                        title = title_el.text.strip() if (title_el is not None and title_el.text) else ""
                        discovered[vid] = {
                            "id": vid,
                            "title": title,
                            "is_short": "#shorts" in title.lower() or "📖 " in title,
                            "url": f"https://www.youtube.com/watch?v={vid}",
                        }
        except Exception as exc:
            print(f"  [RSS] Warning for {rss_url}: {exc}")

    return discovered


def rebuild_site_catalog(force_reclassify: bool = False) -> bool:
    print("=" * 68)
    print("  Guru Kula Desam — Top-Down Single-Home YouTube Sync")
    print(f"  Timestamp: {datetime.now().isoformat()}")
    print("=" * 68)

    if not os.path.exists(CATALOG_JSON_PATH):
        raise FileNotFoundError(f"Catalog JSON missing: {CATALOG_JSON_PATH}")

    existing_catalog = json.load(open(CATALOG_JSON_PATH, encoding="utf-8"))
    existing_by_id = {}
    for arr in existing_catalog.values():
        if isinstance(arr, list):
            for it in arr:
                vid = it.get("id")
                if vid and (vid not in existing_by_id or it.get("type") == "film"):
                    existing_by_id[vid] = it

    live_map = fetch_live_channel_videos()
    new_ids = [vid for vid in live_map if vid not in existing_by_id]
    title_updates = [
        vid
        for vid, linfo in live_map.items()
        if vid in existing_by_id
        and linfo.get("title")
        and existing_by_id[vid].get("title") != linfo["title"]
        and not (
            existing_by_id[vid].get("category") == "thirukkural"
            and "திருக்குறள்" not in linfo["title"]
            and "அதிகாரம்" not in linfo["title"]
        )
    ]

    print(
        f"[Sync] Catalog videos: {len(existing_by_id)} | Live discovered: {len(live_map)} | "
        f"New videos: {len(new_ids)} | Live title updates: {len(title_updates)}"
    )

    if not new_ids and not title_updates and not force_reclassify:
        print("[Sync] Catalog and dedicated category pages are already 100% in sync.")
        if os.path.exists(VALIDATOR_PATH):
            subprocess.run([sys.executable, VALIDATOR_PATH, DOCS_DIR], check=True)
        return False

    k_map, ath_map = tr.load_thirukkural_lookup()

    # Merge existing + newly discovered live videos cleanly
    merged_ids = list(dict.fromkeys(list(live_map.keys()) + list(existing_by_id.keys())))
    rebuilt = {k: [] for k in tr.ORDERED_CATEGORY_KEYS}

    for vid in merged_ids:
        base_item = dict(existing_by_id.get(vid, {"id": vid}))
        if vid in live_map:
            linfo = live_map[vid]
            if linfo.get("title"):
                base_item["title"] = linfo["title"]
            if linfo.get("duration"):
                base_item["duration"] = linfo["duration"]
            if linfo.get("is_short"):
                base_item["is_short"] = True
                base_item["type"] = "short"

        cat_key, canonical_entry = tr.classify_video_strict(base_item, k_map, ath_map)
        rebuilt[cat_key].append(canonical_entry)
        if vid in new_ids:
            print(
                f"  [+] Routed NEW video [{vid}] -> {cat_key} ({canonical_entry['sub_neri']} -> "
                f"{canonical_entry['home_page']}): {canonical_entry['title']}"
            )

    rank = {"film": 0, "audio": 1, "short": 2}
    for ck, arr in rebuilt.items():
        if ck == "thirukkural":
            arr.sort(key=lambda x: (rank.get(x.get("type"), 1), x.get("adhikaram", 999), x.get("title", "")))
        else:
            arr.sort(key=lambda x: (rank.get(x.get("type"), 1), x.get("sub_neri", ""), x.get("title", "")))

    # 1. Write docs/assets/data/catalog.json
    with open(CATALOG_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(rebuilt, f, ensure_ascii=False, indent=2)

    # 2. Write docs/assets/data/catalog.js
    with open(CATALOG_JS_PATH, "w", encoding="utf-8") as f:
        f.write("// Auto-generated Canonical Single-Home Web Catalog (4x7 Vedic Sub-Categories -> 11 Dedicated Pages)\n")
        f.write("window.GKD_SITE_CATALOG = ")
        json.dump(rebuilt, f, ensure_ascii=False, indent=2)
        f.write(";\nwindow.GURUKULA_CATALOG = window.GKD_SITE_CATALOG;\n")
        f.write("window.GURUKULA_ITEMS_BY_ID = {};\n")
        f.write(
            "Object.values(window.GKD_SITE_CATALOG).forEach(function(arr){ "
            "if(Array.isArray(arr)) arr.forEach(function(it){ window.GURUKULA_ITEMS_BY_ID[it.id] = it; }); });\n"
        )

    # 2b. Build lightweight catalog_index.js + bounded-memory video_chunks/
    build_lightweight_catalog_index(rebuilt)

    # 3. Rebuild PAGE_ITEMS across all 11 dedicated pages deterministically
    for ck, rel_page in tr.CATEGORY_HOME_PAGES.items():
        page_path = os.path.join(DOCS_DIR, rel_page)
        if not os.path.exists(page_path):
            raise FileNotFoundError(f"Dedicated page missing for category '{ck}': {page_path}")
        html = open(page_path, encoding="utf-8").read()
        m = re.search(r"const\s+PAGE_ITEMS\s*=\s*\[.*?\];", html, re.S)
        if not m:
            raise RuntimeError(f"const PAGE_ITEMS array missing in {page_path}")
        replacement = f"const PAGE_ITEMS = {json.dumps(rebuilt[ck], ensure_ascii=False)};"
        html = html[: m.start()] + replacement + html[m.end() :]
        with open(page_path, "w", encoding="utf-8") as f:
            f.write(html)

    # 4. Append any newly discovered IDs to legacy master_all_598_songs_catalog.json if present
    if new_ids:
        for mpath in MASTER_CATALOG_PATHS:
            if os.path.exists(mpath):
                try:
                    master = json.load(open(mpath, encoding="utf-8"))
                    m_ids = {m.get("video_id") for m in master}
                    for vid in new_ids:
                        if vid not in m_ids:
                            linfo = live_map[vid]
                            master.append(
                                {
                                    "video_id": vid,
                                    "canonical_title": linfo.get("title", ""),
                                    "tamil_title": linfo.get("title", ""),
                                    "english_title": linfo.get("title", ""),
                                    "descriptor": "Short" if linfo.get("is_short") else "Film",
                                    "youtube_url": linfo.get("url", f"https://www.youtube.com/watch?v={vid}"),
                                    "published_at": datetime.now().isoformat(),
                                }
                            )
                    with open(mpath, "w", encoding="utf-8") as f:
                        json.dump(master, f, ensure_ascii=False, indent=2)
                except Exception as exc:
                    print(f"[Sync] Non-fatal master catalog update warning ({mpath}): {exc}")

    # 5. Enforce Top-Down Hierarchy Integrity BEFORE mirroring to root & site/
    if os.path.exists(VALIDATOR_PATH):
        print("[Sync] Running Top-Down Hierarchy Validator...")
        subprocess.run([sys.executable, VALIDATOR_PATH, DOCS_DIR], check=True)

    # 6. Mirror docs/ -> ./ and site/
    if os.path.exists(SYNC_TRIFOLDER_PATH):
        print("[Sync] Syncing docs/ -> root & site/...")
        subprocess.run([sys.executable, SYNC_TRIFOLDER_PATH, "--source", "docs"], check=True)

    print("[Sync] Completed successfully!")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Guru Kula Desam Top-Down YouTube Sync")
    parser.add_argument("--force", action="store_true", help="Force full reclassification and page rebuild")
    args = parser.parse_args()
    rebuild_site_catalog(force_reclassify=args.force)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Guru Kula Desam — Top-Down Hierarchy & Single-Home Placement Validator
======================================================================
Programmatically enforces the non-negotiable Top-Down Hierarchy Law across
https://gurukuladesam.com/ before any sync or deployment:

  1. Single-Home Video Law:
     - Every video ID in docs/assets/data/catalog.json exists in ONLY ONE category array.
     - Every video carries valid neri (1 of 4), sub_neri (1.1..4.7 matching parent neri),
       age_band (4-6..16-18), and home_page (exact dedicated HTML page).
     - Every dedicated subpage's PAGE_ITEMS matches its exact catalog category 1:1,
       with ZERO duplicate video IDs across any two subpages.
  2. Strict Library Separation (Moola Nool vs Puranas):
     - moola-nool-data.js holds ONLY pure Canonical Shastras (zero Purana/Epic overlap).
     - puranas_index.json holds ONLY Puranas & Itihasas (zero Shastra overlap).
     - Every scripture and Purana book carries valid neri & sub_neri matching parent Neri.
  3. Strict Lesson Alignment (Grade 1–12, 588 Lessons):
     - Every lesson's moola_ref, purana_ref, primary_video, and narration_video strictly
       belong to that lesson's exact Neri & Sub-Category (zero random cross-Neri fallbacks).

Exits 0 if 100% compliant; exits 1 with detailed violation report otherwise.
"""

import glob
import json
import os
import re
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if not os.path.exists(os.path.join(ROOT_DIR, "docs", "assets", "data", "catalog.json")):
    ROOT_DIR = "/home/shishyan/GitHub/Shishyan/GuruKulaDesam"

SYS_YT = os.path.join(ROOT_DIR, "tools", "youtube")
if SYS_YT not in sys.path:
    sys.path.insert(0, SYS_YT)

import taxonomy_router as tr  # noqa: E402

VALID_NERIS = {"illara_neri", "dharma_neri", "bhakti_neri", "gnana_neri"}
NERI_PREFIX = {"1": "illara_neri", "2": "dharma_neri", "3": "bhakti_neri", "4": "gnana_neri"}
VALID_AGES = {"4-6", "6-9", "10-13", "14-15", "16-18"}


def validate_all(docs_dir: str) -> int:
    errors = []

    # 1. Validate catalog.json
    cat_path = os.path.join(docs_dir, "assets", "data", "catalog.json")
    cat = json.load(open(cat_path, encoding="utf-8"))

    seen_vid_to_cat = {}
    vid_lookup = {}
    for cat_key, items in cat.items():
        if cat_key not in tr.CATEGORY_HOME_PAGES:
            errors.append(f"[Catalog] Unknown category key '{cat_key}' in catalog.json")
            continue
        expected_page = tr.CATEGORY_HOME_PAGES[cat_key]
        for it in items:
            vid = it.get("id")
            if not vid:
                errors.append(f"[Catalog] Empty video id in {cat_key}")
                continue
            if vid in seen_vid_to_cat:
                errors.append(f"[Duplicate Video] {vid} appears in both '{seen_vid_to_cat[vid]}' and '{cat_key}'")
            seen_vid_to_cat[vid] = cat_key
            vid_lookup[vid] = it

            neri = it.get("neri")
            sub = it.get("sub_neri", "")
            age = it.get("age_band", "")
            hpage = it.get("home_page", "")
            if neri not in VALID_NERIS:
                errors.append(f"[Video Neri] {vid} has invalid neri='{neri}'")
            if sub not in tr.SUB_NERI_TITLES or NERI_PREFIX.get(sub[:1]) != neri:
                errors.append(f"[Video SubNeri] {vid} has mismatched neri='{neri}' vs sub_neri='{sub}'")
            if age not in VALID_AGES:
                errors.append(f"[Video Age] {vid} has invalid age_band='{age}'")
            if hpage != expected_page or it.get("category") != cat_key:
                errors.append(f"[Video Home] {vid} has home_page='{hpage}'/cat='{it.get('category')}', expected '{expected_page}'/'{cat_key}'")

    # 2. Validate PAGE_ITEMS across all HTML pages
    subpage_seen = {}
    for html_path in sorted(glob.glob(os.path.join(docs_dir, "*.html"))):
        bn = os.path.basename(html_path)
        txt = open(html_path, encoding="utf-8").read()
        m = re.search(r"const\s+PAGE_ITEMS\s*=\s*(\[.*?\]);", txt, re.S)
        if not m:
            continue
        arr = json.loads(m.group(1))
        for it in arr:
            vid = it.get("id")
            if vid in subpage_seen:
                errors.append(f"[Cross-Page Pollution] Video {vid} appears on BOTH {subpage_seen[vid]} and {bn}")
            subpage_seen[vid] = bn

    for cat_key, rel_page in tr.CATEGORY_HOME_PAGES.items():
        p = os.path.join(docs_dir, rel_page)
        if not os.path.exists(p):
            errors.append(f"[Missing Dedicated Page] {rel_page} for category '{cat_key}'")
            continue
        txt = open(p, encoding="utf-8").read()
        m = re.search(r"const\s+PAGE_ITEMS\s*=\s*(\[.*?\]);", txt, re.S)
        if not m:
            errors.append(f"[Missing PAGE_ITEMS] {rel_page} lacks const PAGE_ITEMS")
            continue
        page_ids = [x["id"] for x in json.loads(m.group(1))]
        cat_ids = [x["id"] for x in cat.get(cat_key, [])]
        if page_ids != cat_ids:
            errors.append(f"[Page Desync] {rel_page} PAGE_ITEMS ({len(page_ids)}) != catalog['{cat_key}'] ({len(cat_ids)})")

    # 3. Validate Moola Nool vs Puranas strict separation
    mtxt = open(os.path.join(docs_dir, "assets", "js", "moola-nool-data.js"), encoding="utf-8").read()
    m_start = mtxt.find("window.MOOLA_NOOL_DATABASE = ") + len("window.MOOLA_NOOL_DATABASE = ")
    mdb, _ = json.JSONDecoder().raw_decode(mtxt[m_start:])
    moola_scrs = mdb.get("scriptures", {})

    pidx = json.load(open(os.path.join(docs_dir, "data", "puranas", "puranas_index.json"), encoding="utf-8"))
    purana_books = {p["id"]: p for p in pidx.get("catalog", [])}

    overlap = set(moola_scrs.keys()) & set(purana_books.keys())
    if overlap:
        errors.append(f"[Library Overlap] IDs in both Moola Nool and Puranas: {overlap}")
    for mid, sc in moola_scrs.items():
        if "purana" in mid or sc.get("category") == "puranas-epics":
            errors.append(f"[Moola Pollution] Purana/Epic '{mid}' found inside moola-nool-data.js")
        if sc.get("neri") not in VALID_NERIS:
            errors.append(f"[Moola Neri] {mid} has invalid neri='{sc.get('neri')}'")
    for pid, pb in purana_books.items():
        if pid == "thirumandhiram":
            errors.append("[Purana Pollution] Shastra 'thirumandhiram' found inside puranas_index.json")
        sub = pb.get("sub_neri", "")
        if pb.get("neri") not in VALID_NERIS or NERI_PREFIX.get(sub[:1]) != pb.get("neri"):
            errors.append(f"[Purana Hierarchy] {pid} has mismatched neri='{pb.get('neri')}' vs sub_neri='{sub}'")

    # 4. Validate all 588 Grade 1–12 lessons
    lesson_count = 0
    for g in range(1, 13):
        gd = json.load(open(os.path.join(docs_dir, "data", "books", f"grade_{g}.json"), encoding="utf-8"))
        for neri_key, neri_obj in gd["categories"].items():
            for sc in neri_obj["sub_categories"]:
                code = sc["code"]
                if NERI_PREFIX.get(code[:1]) != neri_key:
                    errors.append(f"[Grade {g}] Sub-category {code} under wrong Neri {neri_key}")
                for l in sc["lessons"]:
                    lesson_count += 1
                    mref = l.get("moola_ref") or {}
                    mid = mref.get("id")
                    if not mid or mid not in moola_scrs:
                        errors.append(f"[Grade {g} {code}] Invalid moola_ref '{mid}'")
                    elif moola_scrs[mid]["neri"] != neri_key:
                        errors.append(f"[Grade {g} {code}] Cross-Neri moola_ref '{mid}' ({moola_scrs[mid]['neri']} != {neri_key})")

                    pref = l.get("purana_ref") or {}
                    pid = pref.get("puranaId") or pref.get("bookId")
                    if not pid or pid not in purana_books:
                        errors.append(f"[Grade {g} {code}] Invalid purana_ref '{pid}'")
                    elif purana_books[pid]["neri"] != neri_key:
                        errors.append(f"[Grade {g} {code}] Cross-Neri purana_ref '{pid}' ({purana_books[pid]['neri']} != {neri_key})")

                    for vf in ("primary_video", "narration_video"):
                        vobj = l.get(vf)
                        if vobj and vobj.get("id"):
                            vid = vobj["id"]
                            if vid not in vid_lookup:
                                errors.append(f"[Grade {g} {code}] {vf} '{vid}' not in catalog.json")
                            else:
                                c_it = vid_lookup[vid]
                                if c_it["neri"] != neri_key or c_it["sub_neri"] != code:
                                    errors.append(
                                        f"[Grade {g} {code}] {vf} '{vid}' belongs to {c_it['sub_neri']} ({c_it['neri']}), not {code} ({neri_key})"
                                    )

    if errors:
        print(f"FAILED Top-Down Hierarchy Validation with {len(errors)} violation(s):")
        for err in errors[:40]:
            print("  -", err)
        return 1

    print(
        f"PASSED Top-Down Hierarchy Validation: "
        f"{len(vid_lookup)} single-home videos across {len(tr.CATEGORY_HOME_PAGES)} dedicated pages | "
        f"{len(moola_scrs)} pure Shastras | {len(purana_books)} pure Puranas | "
        f"{lesson_count} strictly aligned Grade 1–12 lessons (0 violations)."
    )
    return 0


if __name__ == "__main__":
    target_docs = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT_DIR, "docs")
    sys.exit(validate_all(target_docs))

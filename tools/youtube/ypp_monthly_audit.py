#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Monthly YouTube Partner Program (YPP) & AI Inauthentic-Content Risk Auditor
===========================================================================
Audits all official network channels across the 7 TubeShield YPP dimensions:
  1. Upload Velocity & Anti-Farm (0-10)
  2. Template & Duration Diversity / Swap Test (0-10)
  3. Zero Duplicates & Self-Reuse (0-10)
  4. Title, Tamil Sandhi & Hashtag Hygiene (0-10)
  5. Synthetic Media Disclosure Compliance (0-10)
  6. Catalog Reach & Dead-Short Drag (0-10)
  7. Policy, YMYL & Zero-CTA Purity (0-10)

Outputs:
  - JSON full telemetry (`ypp_audit_<YYYY_MM>.json`)
  - GitHub-flavored Markdown report (`ypp_audit_<YYYY_MM>.md`, also written to $GITHUB_STEP_SUMMARY)
  - Executive HTML email digest (`ypp_audit_<YYYY_MM>.html`)
  - Optional SMTP / Resend email delivery (`--send-email`) and Google Drive archival (`--rclone-dest`)
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import smtplib
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

CHANNELS: list[dict[str, Any]] = [
    {
        "slug": "guru_kula_desam_main",
        "handle": "@guru-kula-desam",
        "channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "label": "Guru Kula Desam (Main Long-Form)",
        "max_daily_uploads": 3,
        "max_hashtags": 5,
        "low_short_views": 100,
        "token_candidates": [
            "token.json",
            "token_472322435541.json",
            "token_gkd_839236964216.json",
            "token_gkd_942198183044.json",
        ],
    },
    {
        "slug": "gurukuladesam_shorts",
        "handle": "@GuruKulaDesam",
        "channel_id": "UCz4dzcjahGaIb5dZCv32AmA",
        "label": "GuruKulaDesam (Primary Virtuous Shorts)",
        "max_daily_uploads": 2,
        "max_hashtags": 5,
        "low_short_views": 100,
        "token_candidates": [
            "token_gurukuladesam.json",
            "token_gurukuladesam_472322435541.json",
            "tokens_gurukuladesam/token_839236964216.json",
        ],
    },
    {
        "slug": "gurukuladesam2_shorts",
        "handle": "@GuruKulaDesam2",
        "channel_id": "UCGUmNzaV_OUFbsNdHJQtaNQ",
        "label": "GuruKulaDesam2 (Secondary Devotional Shorts)",
        "max_daily_uploads": 2,
        "max_hashtags": 5,
        "low_short_views": 100,
        "token_candidates": [
            "token_gurukuladesam2.json",
            "tokens_gurukuladesam2/token_839236964216.json",
        ],
    },
    {
        "slug": "tamildailylife",
        "handle": "@TamilDailyLife",
        "channel_id": "UCDdEZ6CPCr6tIzWdDY9mzxg",
        "label": "Tamil Daily Life (Purana & Family Wisdom)",
        "max_daily_uploads": 3,
        "max_hashtags": 6,
        "low_short_views": 100,
        "token_candidates": [
            "token_tamildailylife.json",
            "tokens_tamildailylife/token_primary.json",
        ],
    },
    {
        "slug": "karmicgenie",
        "handle": "@karmicgenie",
        "channel_id": "UCmixCKV4uTv3wIp634IRLXg",
        "label": "The Karmic Genie Show & Singularity Chronicles",
        "max_daily_uploads": 3,
        "max_hashtags": 13,
        "low_short_views": 100,
        "token_candidates": [
            "token_karmicgenie.json",
            "tokens_karmicgenie/token_839236964216.json",
            "tokens_karmicgenie/token_942198183044.json",
        ],
    },
    {
        "slug": "influenzian",
        "handle": "@influenzian",
        "channel_id": "UCcJFqC7z0f-ARNcJadKiKpQ",
        "label": "Influenzian (Operating Manuals & Tutorials)",
        "max_daily_uploads": 3,
        "max_hashtags": 6,
        "low_short_views": 100,
        "token_candidates": [
            "token_influenzian.json",
            "tokens_influenzian/token_623794382117.json",
            "tokens_influenzian/token_839236964216.json",
        ],
    },
]

SPAM_HASHTAG_RE = re.compile(r"#(?:viral|viralshorts|viralshort|viralvideo|viralvideos|trending|trendingshorts|fyp|foryou|foryoupage)\b", re.I)
BRAND_IN_TITLE_RE = re.compile(r"#(?:gurukuladesam|குருகுலதேசம்)\b", re.I)
HANDLE_IN_TITLE_RE = re.compile(r"(?:^|\s)@[A-Za-z0-9_.-]{3,}")
CTA_REGEX = re.compile(r"(?:^|[\s🙏📌🔔👉✨•\-])(?:subscribe|சப்ஸ்கிரைப்|smash\s+that\s+like|hit\s+the\s+bell|ring\s+the\s+bell|like\s+and\s+subscribe)\b", re.I)
YMYL_RISK_RE = re.compile(r"\b(?:guaranteed\s+returns?|100%\s+cure|medical\s+advice|legal\s+advice|financial\s+advisor|crypto\s+pump|get\s+rich\s+quick)\b", re.I)
TAMIL_HARD_SANDHI_END_RE = re.compile(r"(?:க்|ச்|த்|ப்)$")


def sanitize_title_suggestion(raw_title: str) -> str:
    t = (raw_title or "").strip()
    t = re.sub(r"\s*\|\s*@[A-Za-z0-9_.-]+\s*$", "", t)
    t = re.sub(r"\s+@[A-Za-z0-9_.-]+\s*$", "", t)
    t = SPAM_HASHTAG_RE.sub("", t)
    t = BRAND_IN_TITLE_RE.sub("", t)
    t = re.sub(r"\s*&\s*!", "!", t)
    t = re.sub(r"\(\s*\)", "", t)
    t = re.sub(r"\.{3,}$", "", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" |•-–—&")
    if t.count("(") > t.count(")"):
        idx = t.rfind("(")
        if idx > 8:
            t = t[:idx].strip()
    segs = []
    for seg in t.split("|"):
        s = seg.strip()
        if not s:
            continue
        had_bang = s.endswith("!")
        core = s.rstrip("!").strip()
        if TAMIL_HARD_SANDHI_END_RE.search(core):
            sp = core.rfind(" ")
            core = core[:sp].strip() if sp >= 10 else core[:-2].strip()
        core = core.rstrip("&•—–- ").strip()
        if core:
            segs.append(core + ("!" if had_bang else ""))
    t = " | ".join(segs)
    if len(t) > 100:
        cut = t[:100]
        sp = cut.rfind(" ")
        t = (cut[:sp] if sp >= 35 else cut).rstrip("|&•—–-, ").strip()
    return t


def detect_title_defects(title: str) -> list[str]:
    reasons: list[str] = []
    if not title:
        return reasons
    if re.search(r"&\s*!|&\s*\||\(\s*\)|\.{3}$", title):
        reasons.append("dangling_operator")
    if title.count("(") != title.count(")"):
        reasons.append("unbalanced_parens")
    if HANDLE_IN_TITLE_RE.search(title):
        reasons.append("handle_in_title")
    if SPAM_HASHTAG_RE.search(title) or BRAND_IN_TITLE_RE.search(title):
        reasons.append("spam_or_brand_hashtag")
    for seg in title.split("|"):
        clean = seg.strip().rstrip("!")
        if TAMIL_HARD_SANDHI_END_RE.search(clean):
            reasons.append("tamil_sandhi_cutoff")
            break
    if len(title) >= 99 and re.search(r"\s\S{1,2}$", title):
        reasons.append("char100_midword_cut")
    return reasons


def _resolve_ytdlp_cmd() -> list[str]:
    for cand in ([sys.executable, "-m", "yt_dlp"], [shutil.which("yt-dlp") or ""], ["python3", "-m", "yt_dlp"]):
        if not cand[0]:
            continue
        try:
            r = subprocess.run([*cand, "--version"], capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                return cand
        except Exception:
            continue
    return [sys.executable, "-m", "yt_dlp"]


YTDLP_BASE_CMD = _resolve_ytdlp_cmd()


def fetch_public_tab_ytdlp(url: str, is_short_tab: bool) -> list[dict[str, Any]]:
    cmd = [
        *YTDLP_BASE_CMD,
        "--flat-playlist",
        "--dump-single-json",
        "--no-warnings",
        "--extractor-args",
        "youtubetab:approximate_date",
        url,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=110)
        if res.returncode != 0 or not res.stdout.strip():
            return []
        payload = json.loads(res.stdout)
        entries = payload.get("entries") or []
        out: list[dict[str, Any]] = []
        for e in entries:
            if not isinstance(e, dict):
                continue
            vid = e.get("id")
            if not vid or len(str(vid)) != 11:
                continue
            dur = int(e.get("duration") or 0)
            ts = e.get("timestamp") or e.get("release_timestamp")
            upload_date = e.get("upload_date")
            if not upload_date and ts:
                upload_date = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")
            elif upload_date and len(str(upload_date)) == 8:
                s = str(upload_date)
                upload_date = f"{s[:4]}-{s[4:6]}-{s[6:8]}"
            title = (e.get("title") or "").strip()
            out.append(
                {
                    "id": str(vid),
                    "title": title,
                    "description": (e.get("description") or "").strip(),
                    "duration_sec": dur,
                    "views": e.get("view_count"),
                    "upload_date": upload_date or "",
                    "is_short": bool(is_short_tab or (0 < dur <= 62) or "#shorts" in title.lower()),
                    "privacy_status": "public",
                }
            )
        return out
    except Exception as exc:
        print(f"  [yt-dlp] Warning fetching {url}: {exc}")
        return []


def try_oauth_studio_enrichment(
    channel_cfg: dict[str, Any], credentials_dir: Path
) -> dict[str, Any]:
    """
    Optional low-quota (~6-15 units) OAuth Data API v3 check for Private/Unlisted/Scheduled
    counts and containsSyntheticMedia sampling. Gracefully returns unavailable if tokens are
    absent, expired, or quota-capped.
    """
    result: dict[str, Any] = {
        "available": False,
        "private_count": 0,
        "unlisted_count": 0,
        "scheduled_count": 0,
        "private_ids": [],
        "synthetic_disclosed_ratio": None,
        "note": "OAuth enrichment skipped (zero-quota public audit used).",
    }
    if not credentials_dir.exists():
        return result

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except Exception:
        return result

    target_cid = channel_cfg["channel_id"]
    for rel_tok in channel_cfg.get("token_candidates", []):
        tok_path = credentials_dir / rel_tok
        if not tok_path.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tok_path))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch_resp = yt.channels().list(part="id,contentDetails,statistics", mine=True).execute()
            citems = ch_resp.get("items") or []
            if not citems or citems[0].get("id") != target_cid:
                continue
            uploads_pl = (
                citems[0]
                .get("contentDetails", {})
                .get("relatedPlaylists", {})
                .get("uploads")
            )
            if not uploads_pl:
                continue

            priv_ids: list[str] = []
            unlisted_cnt = 0
            sched_cnt = 0
            sample_vids: list[str] = []
            page_tok = None
            pages = 0
            while pages < 6:
                pl_resp = (
                    yt.playlistItems()
                    .list(
                        part="contentDetails,status",
                        playlistId=uploads_pl,
                        maxResults=50,
                        pageToken=page_tok,
                    )
                    .execute()
                )
                for pit in pl_resp.get("items") or []:
                    vid = pit.get("contentDetails", {}).get("videoId")
                    pstat = pit.get("status", {}).get("privacyStatus", "")
                    if vid and len(sample_vids) < 35:
                        sample_vids.append(vid)
                    if pstat == "private":
                        # Scheduled videos also show privacyStatus == private in playlistItems until videos.list check
                        if vid:
                            priv_ids.append(vid)
                    elif pstat == "unlisted":
                        unlisted_cnt += 1
                page_tok = pl_resp.get("nextPageToken")
                pages += 1
                if not page_tok:
                    break

            # Distinguish scheduled vs unused private drafts + check containsSyntheticMedia on recent sample
            check_ids = list(dict.fromkeys((priv_ids[:25] + sample_vids[:25])))[:50]
            true_private: list[str] = []
            synth_flags: list[bool] = []
            if check_ids:
                v_resp = yt.videos().list(part="status", id=",".join(check_ids)).execute()
                by_id_stat = {it["id"]: it.get("status", {}) for it in v_resp.get("items") or []}
                for pid in priv_ids:
                    st = by_id_stat.get(pid, {})
                    if st.get("publishAt"):
                        sched_cnt += 1
                    else:
                        true_private.append(pid)
                for sid in sample_vids[:25]:
                    st = by_id_stat.get(sid, {})
                    if "containsSyntheticMedia" in st:
                        synth_flags.append(bool(st.get("containsSyntheticMedia")))

            result.update(
                {
                    "available": True,
                    "token_used": rel_tok,
                    "private_count": len(true_private),
                    "unlisted_count": unlisted_cnt,
                    "scheduled_count": sched_cnt,
                    "private_ids": true_private[:20],
                    "synthetic_disclosed_ratio": (
                        round(sum(1 for x in synth_flags if x) / len(synth_flags), 2)
                        if synth_flags
                        else None
                    ),
                    "note": f"Verified Studio state via {rel_tok}.",
                }
            )
            return result
        except Exception as exc:
            result["note"] = f"OAuth token {rel_tok} unavailable ({type(exc).__name__}); used zero-quota yt-dlp."
            continue
    return result


def score_channel(channel_cfg: dict[str, Any], credentials_dir: Path) -> dict[str, Any]:
    cid = channel_cfg["channel_id"]
    base_url = f"https://www.youtube.com/channel/{cid}"
    print(f"[Audit] Scanning {channel_cfg['handle']} ({cid})...")

    long_vids = fetch_public_tab_ytdlp(f"{base_url}/videos", is_short_tab=False)
    short_vids = fetch_public_tab_ytdlp(f"{base_url}/shorts", is_short_tab=True)

    by_id: dict[str, dict[str, Any]] = {}
    for v in long_vids:
        by_id[v["id"]] = v
    for s in short_vids:
        if s["id"] in by_id:
            by_id[s["id"]]["is_short"] = True
        else:
            by_id[s["id"]] = s

    videos = list(by_id.values())
    oauth_info = try_oauth_studio_enrichment(channel_cfg, credentials_dir)

    n = len(videos)
    long_count = sum(1 for v in videos if not v["is_short"])
    short_count = sum(1 for v in videos if v["is_short"])
    flags: list[str] = []
    recommendations: list[dict[str, str]] = []

    if n == 0:
        return {
            "slug": channel_cfg["slug"],
            "handle": channel_cfg["handle"],
            "channel_id": cid,
            "label": channel_cfg["label"],
            "total_public": 0,
            "long_count": 0,
            "short_count": 0,
            "overall_score": 100,
            "risk_tier": "Dormant / Clean (0 Public Uploads)",
            "dimensions": [],
            "flags": ["0 public uploads currently active on this channel."],
            "recommendations": [],
            "duplicate_groups": [],
            "broken_titles": [],
            "low_view_shorts": [],
            "oauth_enrichment": oauth_info,
        }

    # 1. Upload Velocity & Anti-Farm (0-10)
    date_counts = Counter(v["upload_date"] for v in videos if v.get("upload_date"))
    max_same_day = max(date_counts.values()) if date_counts else 0
    worst_day = date_counts.most_common(1)[0][0] if date_counts else ""
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_cnt = date_counts.get(today_str, 0)

    dim_velocity = 9.4
    if today_cnt > 10 or max_same_day >= 35:
        dim_velocity = 3.5
        msg = f"Bulk-upload cluster detected ({max_same_day} videos dated {worst_day})."
        flags.append(msg)
        recommendations.append(
            {
                "priority": "HIGH",
                "category": "Upload Velocity",
                "action": f"Cap public releases on {channel_cfg['handle']} at <= {channel_cfg['max_daily_uploads']}/day and stagger scheduled batches across distinct IST calendar days.",
            }
        )
    elif today_cnt > channel_cfg["max_daily_uploads"] * 2 or max_same_day >= 18:
        dim_velocity = 6.5
        flags.append(f"Moderate upload cluster ({max_same_day} videos around {worst_day}).")
        recommendations.append(
            {
                "priority": "MEDIUM",
                "category": "Upload Velocity",
                "action": f"Keep daily publishing cadence steady (<= {channel_cfg['max_daily_uploads']}/day) to avoid automated farm heuristics.",
            }
        )

    # 2. Template & Exact Duration Diversity ("Swap Test", 0-10)
    short_durs = Counter(
        v["duration_sec"]
        for v in videos
        if v["is_short"] and v["duration_sec"] > 0
    )
    top_dur, top_dur_cnt = short_durs.most_common(1)[0] if short_durs else (0, 0)
    top_dur_share = top_dur_cnt / max(1, short_count) if short_count else 0.0

    prefix_counts = Counter(
        v["title"][:18].strip().lower()
        for v in videos
        if len(v["title"][:18].strip()) >= 10
    )
    max_prefix = max(prefix_counts.values()) if prefix_counts else 0

    dim_template = 9.0
    if short_count >= 10 and top_dur_cnt >= 8 and top_dur_share >= 0.28:
        dim_template -= 3.2
        flags.append(f"{top_dur_cnt}/{short_count} Shorts share the exact same {top_dur}s duration.")
        recommendations.append(
            {
                "priority": "MEDIUM",
                "category": "Swap-Test Duration Diversity",
                "action": f"Slice Shorts dynamically on natural sentence/vocal phrase boundaries (27s–57s) instead of fixed {top_dur}s cuts.",
            }
        )
    if n >= 12 and (max_prefix / n) > 0.55:
        dim_template -= 2.0
        flags.append(f"{max_prefix}/{n} titles begin with an identical 18-char prefix skeleton.")
        recommendations.append(
            {
                "priority": "MEDIUM",
                "category": "Title Diversity",
                "action": "Lead titles with specific song/place/topic hooks rather than uniform series boilerplate.",
            }
        )
    dim_template = round(max(2.0, min(10.0, dim_template)), 1)

    # 3. Zero Duplicates & Self-Reuse (0-10)
    norm_groups: dict[str, list[dict[str, Any]]] = {}
    for v in videos:
        norm = re.sub(r"#\S+", "", v["title"]).lower()
        norm = re.sub(r"\s+", " ", norm).strip(" |•-–—")
        if norm:
            norm_groups.setdefault(norm, []).append(v)

    duplicate_groups = [
        {
            "normalized_title": k,
            "count": len(arr),
            "videos": [
                {"id": x["id"], "title": x["title"], "duration_sec": x["duration_sec"], "views": x["views"]}
                for x in arr
            ],
        }
        for k, arr in norm_groups.items()
        if len(arr) > 1
    ]
    jukeboxes = [
        v for v in videos if v["duration_sec"] >= 2400 or re.search(r"jukebox|compilation|தொகுப்பு", v["title"], re.I)
    ]

    dim_duplicates = 9.6
    if duplicate_groups:
        dim_duplicates -= min(5.8, len(duplicate_groups) * 1.5)
        sample_dup = duplicate_groups[0]["videos"][0]["title"][:65]
        flags.append(f"{len(duplicate_groups)} duplicate public title group(s) detected (e.g. '{sample_dup}').")
        recommendations.append(
            {
                "priority": "HIGH",
                "category": "Duplicate Uploads / Multi-Versions",
                "action": (
                    f"Resolve {len(duplicate_groups)} duplicate title group(s) on {channel_cfg['handle']}: "
                    "keep the latest upload Public, permanently delete superseded clones in Studio, or add explicit edition tags ([1080p Master], [Traditional Patham], #Shorts)."
                ),
            }
        )
    if oauth_info.get("available") and oauth_info.get("private_count", 0) > 0:
        pcnt = oauth_info["private_count"]
        dim_duplicates -= min(1.8, pcnt * 0.25)
        flags.append(f"{pcnt} unused Private draft upload(s) sitting in YouTube Studio history.")
        recommendations.append(
            {
                "priority": "MEDIUM",
                "category": "Studio History Hygiene",
                "action": f"Permanently delete {pcnt} unused Private draft(s) ({', '.join(oauth_info['private_ids'][:5])}) so manual YPP reviewers see zero failed retry clutter.",
            }
        )
    if n >= 10 and (len(jukeboxes) / n) > 0.20:
        dim_duplicates -= 2.2
        flags.append(f"{len(jukeboxes)} long compilations (>=40m) represent {len(jukeboxes)*100//n}% of public catalog.")
    dim_duplicates = round(max(2.0, min(10.0, dim_duplicates)), 1)

    # 4. Title, Sandhi & Hashtag Hygiene (0-10)
    broken_titles: list[dict[str, Any]] = []
    for v in videos:
        reasons = detect_title_defects(v["title"])
        if reasons:
            # Allow intentional #viral only if channel explicitly permits >10 hashtags (none in titles!)
            broken_titles.append(
                {
                    "id": v["id"],
                    "title": v["title"],
                    "reasons": reasons,
                    "suggested": sanitize_title_suggestion(v["title"]),
                }
            )
    dim_metadata = 9.7
    if broken_titles:
        dim_metadata -= min(5.5, 1.2 + (len(broken_titles) / max(1, n)) * 8.0)
        flags.append(f"{len(broken_titles)} title(s) have truncation, sandhi, handle, or #viral tag defects.")
        recommendations.append(
            {
                "priority": "MEDIUM",
                "category": "Title & Sandhi Hygiene",
                "action": f"Sanitize {len(broken_titles)} defective title(s) on {channel_cfg['handle']} (e.g. `{broken_titles[0]['id']}` -> `{broken_titles[0]['suggested']}`).",
            }
        )
    dim_metadata = round(max(2.0, min(10.0, dim_metadata)), 1)

    # 5. Synthetic Media Disclosure (0-10)
    dim_synthetic = 8.8
    if oauth_info.get("available") and oauth_info.get("synthetic_disclosed_ratio") is not None:
        ratio = oauth_info["synthetic_disclosed_ratio"]
        dim_synthetic = round(6.0 + 3.8 * ratio, 1)
        if ratio < 0.5:
            recommendations.append(
                {
                    "priority": "LOW",
                    "category": "Synthetic Media Disclosure",
                    "action": "Ensure `containsSyntheticMedia` is enabled on realistic AI-visualized episodes where required by YouTube policy.",
                }
            )

    # 6. Catalog Reach & Dead-Short Drag (0-10)
    with_views = [v for v in videos if isinstance(v.get("views"), int)]
    low_view_shorts: list[dict[str, Any]] = []
    dim_health = 8.4
    median_views = None
    if with_views:
        sorted_v = sorted(v["views"] for v in with_views)
        median_views = sorted_v[len(sorted_v) // 2]
        under10 = sum(1 for v in with_views if v["views"] < 10)
        under10_pct = under10 / len(with_views)

        # Exclude brand-new Shorts uploaded within the last 14 days from dead-short drag
        now_dt = datetime.now(timezone.utc)
        for v in with_views:
            if not v["is_short"] or v["views"] >= channel_cfg["low_short_views"]:
                continue
            is_old = True
            if v.get("upload_date"):
                try:
                    ud = datetime.strptime(v["upload_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    if (now_dt - ud).days < 14:
                        is_old = False
                except Exception:
                    pass
            if is_old:
                low_view_shorts.append({"id": v["id"], "views": v["views"], "title": v["title"]})

        if under10_pct > 0.38:
            dim_health = 4.2
            flags.append(f"{under10}/{len(with_views)} ({under10_pct*100:.0f}%) public videos have <10 views (median {median_views}).")
            if low_view_shorts:
                action_msg = (
                    f"Prune or unlist {len(low_view_shorts)} older low-reach Shorts (<{channel_cfg['low_short_views']} views after 14+ days) "
                    "and let organic impressions compound on your core long-form library."
                )
            else:
                action_msg = (
                    f"Allow impressions to compound across the {len(with_views)} public videos (median {median_views} views) "
                    "by spacing out new releases to 1–2/day and cross-linking episodes via End Screens & Series playlists."
                )
            recommendations.append(
                {
                    "priority": "MEDIUM",
                    "category": "Catalog Reach & Distribution",
                    "action": action_msg,
                }
            )
        elif under10_pct > 0.15:
            dim_health = 6.8
            if len(low_view_shorts) >= 10:
                recommendations.append(
                    {
                        "priority": "LOW",
                        "category": "Shorts Feed Optimization",
                        "action": f"Review {len(low_view_shorts)} older Shorts under {channel_cfg['low_short_views']} views if Shorts feed impressions plateau.",
                    }
                )
        else:
            dim_health = 9.0 if (median_views or 0) >= 80 else 8.0

    # 7. Policy, YMYL & Zero-CTA Purity (0-10)
    cta_hits: list[str] = []
    ymyl_hits: list[str] = []
    for v in videos:
        blob = f"{v['title']}\n{v.get('description', '')}"
        if CTA_REGEX.search(blob) or SPAM_HASHTAG_RE.search(v["title"]):
            cta_hits.append(v["id"])
        if YMYL_RISK_RE.search(blob):
            ymyl_hits.append(v["id"])

    dim_policy = 9.8
    if ymyl_hits:
        dim_policy -= 4.5
        flags.append(f"{len(ymyl_hits)} video(s) contain unhedged YMYL financial/medical advice triggers.")
        recommendations.append(
            {
                "priority": "HIGH",
                "category": "YMYL Policy Safety",
                "action": f"Reframe {len(ymyl_hits)} title(s) ({', '.join(ymyl_hits[:5])}) as educational explainers rather than guaranteed financial/medical advice.",
            }
        )
    if cta_hits:
        dim_policy -= min(3.2, 0.8 + len(cta_hits) * 0.35)
        flags.append(f"{len(cta_hits)} video title(s)/snippet(s) contain Subscribe CTAs or #viral/#trending tags.")
        recommendations.append(
            {
                "priority": "MEDIUM",
                "category": "Zero-CTA & Spam-Tag Purity",
                "action": f"Strip `#viral`/`#trending` tags or Subscribe CTAs from {len(cta_hits)} video(s) ({', '.join(cta_hits[:5])}).",
            }
        )
    dim_policy = round(max(2.0, min(10.0, dim_policy)), 1)

    dimensions = [
        {"key": "velocity", "label": "1. Upload Velocity & Anti-Farm", "score": dim_velocity},
        {"key": "template", "label": "2. Template & Duration Diversity", "score": dim_template},
        {"key": "duplicates", "label": "3. Zero Duplicates & Self-Reuse", "score": dim_duplicates},
        {"key": "metadata", "label": "4. Title, Sandhi & Hashtag Hygiene", "score": dim_metadata},
        {"key": "synthetic", "label": "5. Synthetic Media Disclosure", "score": dim_synthetic},
        {"key": "health", "label": "6. Catalog Reach & Short Density", "score": dim_health},
        {"key": "policy", "label": "7. Policy, YMYL & Zero-CTA Purity", "score": dim_policy},
    ]

    overall_score = round((sum(d["score"] for d in dimensions) / 70.0) * 100)
    if overall_score >= 75:
        risk_tier = "Low Risk (YPP-Ready Clean)"
    elif overall_score >= 52:
        risk_tier = "Moderate Risk (Cleanup Advised)"
    else:
        risk_tier = "High Risk (Inauthentic Content Flag)"

    if not flags:
        flags.append("Zero structural YPP or AI-inauthentic red flags detected across public uploads.")

    return {
        "slug": channel_cfg["slug"],
        "handle": channel_cfg["handle"],
        "channel_id": cid,
        "label": channel_cfg["label"],
        "total_public": n,
        "long_count": long_count,
        "short_count": short_count,
        "median_views": median_views,
        "overall_score": overall_score,
        "risk_tier": risk_tier,
        "dimensions": dimensions,
        "flags": flags,
        "recommendations": recommendations,
        "duplicate_groups": duplicate_groups[:15],
        "broken_titles": broken_titles[:20],
        "low_view_shorts_count": len(low_view_shorts),
        "low_view_shorts_sample": low_view_shorts[:15],
        "oauth_enrichment": oauth_info,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"# Monthly YouTube YPP & AI Risk Checkup — {report['month_label']}")
    lines.append("")
    lines.append(
        f"- **Generated At**: `{report['generated_at']}`  \n"
        f"- **Network Average YPP Score**: **`{report['network_avg_score']}/100`**  \n"
        f"- **Channels Audited**: `{len(report['channels'])}`  \n"
        f"- **Actionable Recommendations**: `{report['total_recommendations']}`"
    )
    if report.get("drive_folder_url"):
        lines.append(f"- **Google Drive Archive**: {report['drive_folder_url']}")
    lines.append("")
    lines.append("## 1. Executive Network Scorecard")
    lines.append("")
    lines.append("| Channel | Public Videos (Long / Shorts) | Median Views | Studio Drafts | YPP Score | Risk Tier |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :--- |")
    for ch in report["channels"]:
        oa = ch.get("oauth_enrichment", {})
        drafts_str = (
            f"{oa['private_count']} Priv / {oa['scheduled_count']} Sched"
            if oa.get("available")
            else "—"
        )
        med_str = f"{ch['median_views']:,}" if isinstance(ch.get("median_views"), int) else "—"
        lines.append(
            f"| **{ch['handle']}** | `{ch['total_public']}` (`{ch['long_count']}`L / `{ch['short_count']}`S) | "
            f"`{med_str}` | `{drafts_str}` | **`{ch['overall_score']}/100`** | {ch['risk_tier']} |"
        )
    lines.append("")
    lines.append("## 2. Prioritized Monthly Recommendations")
    lines.append("")
    any_rec = False
    for ch in report["channels"]:
        for rec in ch.get("recommendations", []):
            any_rec = True
            lines.append(f"- **[{rec['priority']}] {ch['handle']} — {rec['category']}**: {rec['action']}")
    if not any_rec:
        lines.append("- **All channels passed with zero critical or moderate remediation items this month.**")
    lines.append("")
    lines.append("## 3. Channel-by-Channel 7-Dimension Breakdown")
    lines.append("")
    for ch in report["channels"]:
        lines.append(f"### {ch['handle']} — {ch['label']} (`{ch['overall_score']}/100` · {ch['risk_tier']})")
        if ch["dimensions"]:
            lines.append("| Dimension | Score |")
            lines.append("| :--- | :---: |")
            for d in ch["dimensions"]:
                lines.append(f"| {d['label']} | `{d['score']}/10` |")
        lines.append("")
        lines.append("**Key Findings:**")
        for fl in ch["flags"]:
            lines.append(f"- {fl}")
        if ch.get("duplicate_groups"):
            lines.append("")
            lines.append("**Duplicate Title Groups Detected:**")
            for dg in ch["duplicate_groups"][:5]:
                ids = ", ".join(f"`{v['id']}` ({v['duration_sec']}s)" for v in dg["videos"])
                lines.append(f"- `{dg['normalized_title'][:70]}` -> {ids}")
        if ch.get("broken_titles"):
            lines.append("")
            lines.append("**Sample Titles Needing Sanitization:**")
            for bt in ch["broken_titles"][:5]:
                lines.append(f"- `{bt['id']}` ({', '.join(bt['reasons'])}): `{bt['title']}` -> **`{bt['suggested']}`**")
        lines.append("")
    return "\n".join(lines)


def render_html_email(report: dict[str, Any]) -> str:
    rows_html = []
    for ch in report["channels"]:
        sc = ch["overall_score"]
        badge_bg = "#166534" if sc >= 75 else ("#b45309" if sc >= 52 else "#991b1b")
        med_str = f"{ch['median_views']:,}" if isinstance(ch.get("median_views"), int) else "—"
        rows_html.append(
            f"""
            <tr>
              <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;">
                <strong>{html.escape(ch['handle'])}</strong><br>
                <span style="font-size:12px;color:#64748b;">{html.escape(ch['label'])}</span>
              </td>
              <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;text-align:center;">
                {ch['total_public']} <span style="color:#64748b;font-size:12px;">({ch['long_count']}L / {ch['short_count']}S)</span>
              </td>
              <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;text-align:center;">{med_str}</td>
              <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;text-align:center;">
                <span style="background:{badge_bg};color:#ffffff;padding:4px 10px;border-radius:999px;font-weight:700;font-size:13px;">
                  {sc}/100
                </span>
              </td>
              <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;font-size:13px;">{html.escape(ch['risk_tier'])}</td>
            </tr>
            """
        )

    rec_items = []
    for ch in report["channels"]:
        for rec in ch.get("recommendations", []):
            p = rec["priority"]
            p_color = "#dc2626" if p == "HIGH" else ("#d97706" if p == "MEDIUM" else "#2563eb")
            rec_items.append(
                f"""
                <li style="margin-bottom:10px;line-height:1.5;">
                  <span style="color:{p_color};font-weight:700;">[{html.escape(p)}]</span>
                  <strong>{html.escape(ch['handle'])} — {html.escape(rec['category'])}:</strong>
                  {html.escape(rec['action'])}
                </li>
                """
            )
    if not rec_items:
        rec_items.append(
            "<li style='color:#166534;font-weight:600;'>All audited channels are clean (0 high/moderate risk flags this month).</li>"
        )

    details_cards = []
    for ch in report["channels"]:
        if not ch["dimensions"]:
            continue
        dim_pills = "".join(
            f"<span style='display:inline-block;background:#f1f5f9;border:1px solid #cbd5e1;border-radius:6px;padding:4px 8px;margin:3px 4px 3px 0;font-size:12px;'>"
            f"{html.escape(d['label'])}: <strong>{d['score']}/10</strong></span>"
            for d in ch["dimensions"]
        )
        flag_lis = "".join(f"<li style='margin-bottom:4px;'>{html.escape(f)}</li>" for f in ch["flags"])
        details_cards.append(
            f"""
            <div style="border:1px solid #e2e8f0;border-radius:10px;padding:14px 16px;margin-bottom:14px;background:#ffffff;">
              <div style="font-size:15px;font-weight:700;color:#0f172a;margin-bottom:6px;">
                {html.escape(ch['handle'])} — {ch['overall_score']}/100 ({html.escape(ch['risk_tier'])})
              </div>
              <div style="margin-bottom:8px;">{dim_pills}</div>
              <ul style="margin:6px 0 0 18px;padding:0;font-size:13px;color:#334155;">{flag_lis}</ul>
            </div>
            """
        )

    drive_banner = ""
    if report.get("drive_folder_url"):
        url = html.escape(report["drive_folder_url"])
        drive_banner = (
            f"<p style='margin:12px 0 0 0;font-size:13px;'>"
            f"📁 Full JSON/Markdown Audit Archive on Google Drive: <a href='{url}' style='color:#2563eb;'>{url}</a></p>"
        )

    return f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:20px;background:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;color:#0f172a;">
  <div style="max-width:780px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">
    <div style="background:linear-gradient(135deg,#0f172a,#1e293b);color:#ffffff;padding:22px 26px;">
      <div style="font-size:12px;letter-spacing:1px;text-transform:uppercase;color:#fbbf24;font-weight:700;">
        TubeShield Monthly Network Health Checkup
      </div>
      <h1 style="margin:6px 0 4px 0;font-size:22px;">YouTube YPP &amp; AI Risk Audit — {html.escape(report['month_label'])}</h1>
      <div style="font-size:13px;color:#cbd5e1;">
        Network Average Score: <strong style="color:#fbbf24;">{report['network_avg_score']}/100</strong> &nbsp;|&nbsp;
        Channels Audited: <strong>{len(report['channels'])}</strong> &nbsp;|&nbsp;
        Recommendations: <strong>{report['total_recommendations']}</strong>
      </div>
      {drive_banner}
    </div>

    <div style="padding:22px 26px;">
      <h2 style="font-size:17px;margin:0 0 12px 0;color:#0f172a;">1. Channel Scorecard Summary</h2>
      <table style="width:100%;border-collapse:collapse;font-size:14px;margin-bottom:24px;">
        <thead>
          <tr style="background:#f1f5f9;text-align:left;color:#475569;font-size:12px;text-transform:uppercase;">
            <th style="padding:10px 12px;">Channel</th>
            <th style="padding:10px 12px;text-align:center;">Public Catalog</th>
            <th style="padding:10px 12px;text-align:center;">Median Views</th>
            <th style="padding:10px 12px;text-align:center;">YPP Score</th>
            <th style="padding:10px 12px;">Status</th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows_html)}
        </tbody>
      </table>

      <h2 style="font-size:17px;margin:0 0 10px 0;color:#0f172a;">2. Recommended Actions This Month</h2>
      <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:10px;padding:14px 18px;margin-bottom:24px;">
        <ul style="margin:0;padding-left:18px;font-size:14px;color:#1e293b;">
          {''.join(rec_items)}
        </ul>
      </div>

      <h2 style="font-size:17px;margin:0 0 12px 0;color:#0f172a;">3. 7-Dimension Breakdown Per Channel</h2>
      {''.join(details_cards)}
    </div>
  </div>
</body>
</html>
"""


def send_audit_email(subject: str, md_body: str, html_body: str, recipients: list[str]) -> tuple[bool, str]:
    smtp_host = os.environ.get("YPP_AUDIT_SMTP_HOST") or os.environ.get("SMTP_HOST") or "smtp.gmail.com"
    smtp_port = int(os.environ.get("YPP_AUDIT_SMTP_PORT") or os.environ.get("SMTP_PORT") or "587")
    smtp_user = (os.environ.get("YPP_AUDIT_SMTP_USER") or os.environ.get("SMTP_USER") or "").strip()
    smtp_pass = (os.environ.get("YPP_AUDIT_SMTP_PASSWORD") or os.environ.get("SMTP_PASSWORD") or "").strip()
    from_addr = (os.environ.get("YPP_AUDIT_EMAIL_FROM") or smtp_user or "bot@gurukuladesam.com").strip()
    resend_key = (os.environ.get("RESEND_API_KEY") or "").strip()

    if smtp_user and smtp_pass:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"TubeShield YPP Auditor <{from_addr}>"
        msg["To"] = ", ".join(recipients)
        msg.attach(MIMEText(md_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        ctx = ssl.create_default_context()
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, context=ctx, timeout=30) as srv:
                srv.login(smtp_user, smtp_pass)
                srv.sendmail(from_addr, recipients, msg.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as srv:
                srv.ehlo()
                srv.starttls(context=ctx)
                srv.ehlo()
                srv.login(smtp_user, smtp_pass)
                srv.sendmail(from_addr, recipients, msg.as_string())
        return True, f"Sent HTML email via SMTP ({smtp_host}:{smtp_port}) to {', '.join(recipients)}"

    if resend_key:
        resend_from = os.environ.get("YPP_AUDIT_EMAIL_FROM") or "TubeShield YPP Auditor <onboarding@resend.dev>"
        payload = json.dumps(
            {
                "from": resend_from,
                "to": recipients,
                "subject": subject,
                "html": html_body,
                "text": md_body,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.resend.com/emails",
            data=payload,
            headers={
                "Authorization": f"Bearer {resend_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return True, f"Sent HTML email via Resend API ({resp.status}) to {', '.join(recipients)}"

    return (
        False,
        "Email credentials not set (configure YPP_AUDIT_SMTP_USER + YPP_AUDIT_SMTP_PASSWORD or RESEND_API_KEY in GitHub Secrets). Report saved to artifacts, Step Summary, and Google Drive.",
    )


def upload_to_rclone(out_dir: Path, rclone_dest: str) -> str | None:
    if not shutil.which("rclone"):
        return None
    try:
        subprocess.run(["rclone", "copy", str(out_dir), rclone_dest], check=True, timeout=120)
        res = subprocess.run(
            ["rclone", "link", rclone_dest],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip().splitlines()[-1].strip()
    except Exception as exc:
        print(f"[rclone] Warning uploading to {rclone_dest}: {exc}")
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Monthly YouTube YPP & AI Risk Multi-Channel Auditor")
    parser.add_argument("--out-dir", default="/tmp/ypp_monthly_audit", help="Output directory for JSON/MD/HTML reports")
    parser.add_argument(
        "--channels",
        default="",
        help="Optional comma-separated handles or slugs (defaults to all 6 official channels)",
    )
    parser.add_argument(
        "--credentials-dir",
        default="data/credentials",
        help="Path to optional YouTube OAuth tokens directory",
    )
    parser.add_argument("--send-email", action="store_true", help="Send HTML recommendation email via SMTP or Resend")
    parser.add_argument(
        "--email-to",
        default="",
        help="Comma-separated recipient email(s) (overrides YPP_AUDIT_EMAIL_TO / YPP_REPORT_TO)",
    )
    parser.add_argument(
        "--rclone-dest",
        default="",
        help="Optional rclone destination folder (e.g. gdrive:GuruKulaDesam/Reports/YPP_Monthly_Audits/2026-12)",
    )
    parser.add_argument(
        "--strict-email",
        action="store_true",
        help="Exit non-zero if --send-email is requested and no SMTP/Resend secret is configured",
    )
    args = parser.parse_args()

    now_utc = datetime.now(timezone.utc)
    stamp_ym = now_utc.strftime("%Y_%m")
    month_label = now_utc.strftime("%B %Y")

    selected = CHANNELS
    if args.channels.strip():
        wanted = {tok.strip().lower().lstrip("@") for tok in args.channels.split(",") if tok.strip()}
        selected = [
            c
            for c in CHANNELS
            if c["slug"].lower() in wanted
            or c["handle"].lower().lstrip("@") in wanted
            or c["channel_id"].lower() in wanted
        ]
        if not selected:
            raise SystemExit(f"No matching channels found for --channels={args.channels}")

    creds_dir = Path(args.credentials_dir)
    channel_results = [score_channel(cfg, creds_dir) for cfg in selected]

    active_scores = [c["overall_score"] for c in channel_results if c["total_public"] > 0]
    network_avg = round(sum(active_scores) / len(active_scores)) if active_scores else 100
    total_recs = sum(len(c.get("recommendations", [])) for c in channel_results)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "month_label": month_label,
        "generated_at": now_utc.isoformat(),
        "network_avg_score": network_avg,
        "total_recommendations": total_recs,
        "channels": channel_results,
        "drive_folder_url": None,
    }

    json_path = out_dir / f"ypp_audit_{stamp_ym}.json"
    md_path = out_dir / f"ypp_audit_{stamp_ym}.md"
    html_path = out_dir / f"ypp_audit_{stamp_ym}.html"

    # Pre-write files, upload to rclone if requested so the clickable Drive link is embedded inside the email!
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(render_markdown_report(report), encoding="utf-8")
    html_path.write_text(render_html_email(report), encoding="utf-8")

    if args.rclone_dest.strip():
        drive_url = upload_to_rclone(out_dir, args.rclone_dest.strip())
        if drive_url:
            report["drive_folder_url"] = drive_url
            json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            md_path.write_text(render_markdown_report(report), encoding="utf-8")
            html_path.write_text(render_html_email(report), encoding="utf-8")
            upload_to_rclone(out_dir, args.rclone_dest.strip())
            print(f"[Drive] Archived monthly YPP report -> {drive_url}")

    md_text = md_path.read_text(encoding="utf-8")
    html_text = html_path.read_text(encoding="utf-8")

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as sf:
            sf.write(md_text + "\n")

    raw_to = (
        args.email_to
        or os.environ.get("YPP_AUDIT_EMAIL_TO")
        or os.environ.get("YPP_REPORT_TO")
        or "nagaraj957@gmail.com"
    )
    recipients = [e.strip() for e in raw_to.split(",") if e.strip()]

    if args.send_email:
        subject = (
            f"[YPP Monthly Checkup · {month_label}] Network Score {network_avg}/100 "
            f"({total_recs} Recommendation{'s' if total_recs != 1 else ''})"
        )
        sent, msg = send_audit_email(subject, md_text, html_text, recipients)
        print(f"[Email] {msg}")
        if not sent and args.strict_email:
            raise SystemExit(1)

    print(f"[Done] Wrote reports to {out_dir} (Network Avg: {network_avg}/100 | Recommendations: {total_recs})")


if __name__ == "__main__":
    main()

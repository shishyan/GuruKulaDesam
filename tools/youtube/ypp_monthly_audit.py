#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Monthly YouTube Channels Performance Summary (Good vs. Bad) & YPP / AI Risk Auditor
===================================================================================
Audits all official network channels across:
  A. Monthly Channel Performance Summary (Subscribers, Total Views, Median/Avg Views,
     30-Day Upload Activity, Long-Form vs. Shorts Comparison, Top 3 Winning Videos,
     Underperforming Videos, What's Working Well ["THE GOOD"] & What Needs Attention ["THE BAD"]).
  B. The 7 TubeShield YPP & AI Inauthentic-Content Dimensions (0-100):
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

SPAM_HASHTAG_RE = re.compile(
    r"#(?:viral|viralshorts|viralshort|viralvideo|viralvideos|trending|trendingshorts|fyp|foryou|foryoupage)\b",
    re.I,
)
BRAND_IN_TITLE_RE = re.compile(r"#(?:gurukuladesam|குருகுலதேசம்)\b", re.I)
HANDLE_IN_TITLE_RE = re.compile(r"(?:^|\s)@[A-Za-z0-9_.-]{3,}")
CTA_REGEX = re.compile(
    r"(?:^|[\s🙏📌🔔👉✨•\-])(?:subscribe|சப்ஸ்கிரைப்|smash\s+that\s+like|hit\s+the\s+bell|ring\s+the\s+bell|like\s+and\s+subscribe)\b",
    re.I,
)
YMYL_RISK_RE = re.compile(
    r"\b(?:guaranteed\s+returns?|100%\s+cure|medical\s+advice|legal\s+advice|financial\s+advisor|crypto\s+pump|get\s+rich\s+quick)\b",
    re.I,
)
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


def parse_human_count(raw: str) -> int | None:
    if not raw:
        return None
    clean = raw.replace(",", "").strip()
    if re.search(r"\bno\s+views?\b", clean, re.I):
        return 0
    m = re.search(r"(\d+(?:\.\d+)?)\s*([KMBkmb])?\s*(?:views?|subscribers?)", clean, re.I)
    if not m:
        return None
    val = float(m.group(1))
    unit = (m.group(2) or "").upper()
    if unit == "K":
        val *= 1_000
    elif unit == "M":
        val *= 1_000_000
    elif unit == "B":
        val *= 1_000_000_000
    return int(round(val))


def fetch_shorts_tab_views_zero_quota(shorts_url: str) -> tuple[dict[str, int], int | None]:
    """
    Extracts exact/approximate Short view counts + subscriber fallback directly from
    YouTube's `shortsLockupViewModel` accessibilityText (`yt-dlp --flat-playlist` omits
    view_count on the `/shorts` tab).
    """
    views_map: dict[str, int] = {}
    subs_fallback: int | None = None
    try:
        req = urllib.request.Request(
            shorts_url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            page_html = resp.read().decode("utf-8", errors="ignore")

        sub_m = re.search(r'"content":"([\d.,]+\s*[KMBkmb]?\s*subscribers?)"', page_html, re.I)
        if sub_m:
            subs_fallback = parse_human_count(sub_m.group(1))

        for m in re.finditer(
            r'"entityId":"shorts-shelf-item-([A-Za-z0-9_-]{11})","accessibilityText":"([^"]+)"',
            page_html,
        ):
            vid, acc = m.group(1), m.group(2)
            tail_m = re.search(r",\s*(No views|[\d.,]+\s*[KMBkmb]?\s*views?)\s*[–\-]\s*play Short", acc, re.I)
            if tail_m:
                parsed = parse_human_count(tail_m.group(1))
                if parsed is not None:
                    views_map[vid] = parsed
    except Exception:
        pass
    return views_map, subs_fallback


def fetch_public_tab_ytdlp(url: str, is_short_tab: bool) -> tuple[list[dict[str, Any]], int | None]:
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
            return [], None
        payload = json.loads(res.stdout)
        followers = payload.get("channel_follower_count")
        subs = int(followers) if isinstance(followers, (int, float)) else None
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
        return out, subs
    except Exception as exc:
        print(f"  [yt-dlp] Warning fetching {url}: {exc}")
        return [], None


def try_oauth_studio_enrichment(
    channel_cfg: dict[str, Any], credentials_dir: Path
) -> dict[str, Any]:
    """
    Optional low-quota (~6-15 units) OAuth Data API v3 check for official channel statistics
    (subscriberCount, viewCount), Private/Unlisted/Scheduled counts, and containsSyntheticMedia.
    """
    result: dict[str, Any] = {
        "available": False,
        "subscribers": None,
        "lifetime_channel_views": None,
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
            stats_obj = citems[0].get("statistics", {})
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
                        if vid:
                            priv_ids.append(vid)
                    elif pstat == "unlisted":
                        unlisted_cnt += 1
                page_tok = pl_resp.get("nextPageToken")
                pages += 1
                if not page_tok:
                    break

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
                    "subscribers": int(stats_obj["subscriberCount"]) if "subscriberCount" in stats_obj else None,
                    "lifetime_channel_views": int(stats_obj["viewCount"]) if "viewCount" in stats_obj else None,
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


def compute_channel_performance(
    channel_cfg: dict[str, Any],
    videos: list[dict[str, Any]],
    subscribers: int | None,
    oauth_info: dict[str, Any],
    duplicate_groups: list[dict[str, Any]],
    broken_titles: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Computes Monthly Channel Performance telemetry + crystal-clear 'good' (What's Working)
    and 'bad' (What's Dragging / Needs Attention) bullet summaries.
    """
    now_dt = datetime.now(timezone.utc)
    with_views = [v for v in videos if isinstance(v.get("views"), int)]
    long_with_views = [v for v in with_views if not v["is_short"]]
    short_with_views = [v for v in with_views if v["is_short"]]

    public_catalog_views = sum(v["views"] for v in with_views)
    lifetime_views = oauth_info.get("lifetime_channel_views") or public_catalog_views
    avg_views = round(public_catalog_views / len(with_views)) if with_views else 0
    median_views = sorted(v["views"] for v in with_views)[len(with_views) // 2] if with_views else 0

    long_avg = round(sum(v["views"] for v in long_with_views) / len(long_with_views)) if long_with_views else None
    long_med = (
        sorted(v["views"] for v in long_with_views)[len(long_with_views) // 2]
        if long_with_views
        else None
    )
    short_avg = round(sum(v["views"] for v in short_with_views) / len(short_with_views)) if short_with_views else None
    short_med = (
        sorted(v["views"] for v in short_with_views)[len(short_with_views) // 2]
        if short_with_views
        else None
    )

    uploads_last_30d = 0
    views_last_30d = 0
    mature_low_videos: list[dict[str, Any]] = []
    for v in videos:
        age_days = None
        if v.get("upload_date"):
            try:
                ud = datetime.strptime(v["upload_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                age_days = (now_dt - ud).days
            except Exception:
                pass
        if age_days is not None and age_days <= 31:
            uploads_last_30d += 1
            if isinstance(v.get("views"), int):
                views_last_30d += v["views"]
        if isinstance(v.get("views"), int) and v["views"] < 15 and (age_days is None or age_days >= 14):
            mature_low_videos.append(v)

    top_videos = [
        {
            "id": v["id"],
            "title": v["title"],
            "views": v["views"],
            "is_short": v["is_short"],
            "url": f"https://youtu.be/{v['id']}",
        }
        for v in sorted(with_views, key=lambda x: x["views"], reverse=True)[:3]
    ]
    bottom_mature = [
        {
            "id": v["id"],
            "title": v["title"],
            "views": v["views"],
            "is_short": v["is_short"],
            "url": f"https://youtu.be/{v['id']}",
        }
        for v in sorted(mature_low_videos, key=lambda x: x["views"])[:3]
    ]

    good_points: list[str] = []
    bad_points: list[str] = []

    if not videos:
        bad_points.append("Channel currently has 0 public videos/Shorts — dormant library generating 0 impressions.")
        return {
            "subscribers": subscribers,
            "public_catalog_views": 0,
            "lifetime_views": lifetime_views,
            "avg_views": 0,
            "median_views": 0,
            "long_avg_views": None,
            "long_median_views": None,
            "short_avg_views": None,
            "short_median_views": None,
            "uploads_last_30d": 0,
            "views_last_30d": 0,
            "top_videos": [],
            "bottom_videos": [],
            "good": ["Clean slate with zero policy strikes, zero duplicate clutter, and ready for scheduled launches."],
            "bad": bad_points,
        }

    # --- Build THE GOOD (Strengths & Winning Signals) ---
    if top_videos and top_videos[0]["views"] >= 50:
        t0 = top_videos[0]
        fmt_tag = "Short" if t0["is_short"] else "Long-form"
        good_points.append(
            f"Top breakout {fmt_tag} '{t0['title'][:58]}' reached {t0['views']:,} views ({t0['url']})."
        )
    if median_views >= 100:
        good_points.append(
            f"Strong baseline catalog distribution: median video earns {median_views:,} views (average {avg_views:,} views across {len(with_views)} tracked uploads)."
        )
    elif public_catalog_views >= 1000:
        good_points.append(
            f"Cumulative public catalog has generated {public_catalog_views:,} views across {len(videos)} active uploads."
        )

    if long_avg is not None and short_avg is not None:
        if long_avg >= short_avg * 1.25 and long_avg >= 30:
            good_points.append(
                f"Long-form episodes outperform Shorts ({long_avg:,} avg views vs. {short_avg:,} on Shorts) — validating your long-form-first strategy."
            )
        elif short_avg > long_avg * 1.25 and short_avg >= 30:
            good_points.append(
                f"Shorts are driving top-of-funnel discovery ({short_avg:,} avg views on Shorts vs. {long_avg:,} on Long-form)."
            )

    if uploads_last_30d >= 4:
        good_points.append(
            f"Active 30-day momentum: {uploads_last_30d} recent uploads contributed {views_last_30d:,} views."
        )
    if not duplicate_groups:
        good_points.append("100% clean deduplicated public library (0 duplicate title collisions).")
    if oauth_info.get("scheduled_count", 0) > 0:
        good_points.append(
            f"{oauth_info['scheduled_count']} upcoming episodes are already queued in YouTube Studio."
        )
    if not good_points:
        good_points.append(
            f"Active catalog of {len(videos)} public uploads with clean Zero-CTA compliance."
        )

    # --- Build THE BAD (Bottlenecks, Weak Formats & Underperformers) ---
    under10_cnt = sum(1 for v in with_views if v["views"] < 10)
    if with_views and (under10_cnt / len(with_views)) >= 0.35:
        bad_points.append(
            f"Impression throttling / cold reach: {under10_cnt}/{len(with_views)} ({under10_cnt*100//len(with_views)}%) public videos sit under 10 views (median {median_views:,})."
        )
    elif with_views and median_views < 25:
        bad_points.append(
            f"Low median reach ({median_views:,} views/video) — packaging (thumbnails/hooks) needs higher click-through velocity."
        )

    if subscribers is not None and subscribers < 1000:
        gap = 1000 - subscribers
        bad_points.append(
            f"Subscriber base is at {subscribers:,} ({gap:,} away from the 1,000-subscriber YPP threshold)."
        )

    if uploads_last_30d == 0 and any(v.get("upload_date") for v in videos):
        bad_points.append("0 new dated uploads detected in the last 30 days — algorithm freshness momentum has cooled.")

    if duplicate_groups:
        bad_points.append(
            f"{len(duplicate_groups)} duplicate title group(s) split watch-time and impressions across identical titles."
        )
    if broken_titles:
        bad_points.append(
            f"{len(broken_titles)} video title(s) carry `@handle` suffixes, `#viral` tags, or truncation defects that hurt search CTR."
        )
    if bottom_mature and len(mature_low_videos) >= 5:
        b0 = bottom_mature[0]
        bad_points.append(
            f"{len(mature_low_videos)} mature uploads (14+ days old) remain under 15 views (lowest: '{b0['title'][:48]}' at {b0['views']} views)."
        )

    if not bad_points:
        bad_points.append("No major performance bottlenecks or catalog drag detected this month.")

    return {
        "subscribers": subscribers,
        "public_catalog_views": public_catalog_views,
        "lifetime_views": lifetime_views,
        "avg_views": avg_views,
        "median_views": median_views,
        "long_avg_views": long_avg,
        "long_median_views": long_med,
        "short_avg_views": short_avg,
        "short_median_views": short_med,
        "uploads_last_30d": uploads_last_30d,
        "views_last_30d": views_last_30d,
        "top_videos": top_videos,
        "bottom_videos": bottom_mature,
        "good": good_points,
        "bad": bad_points,
    }


def score_channel(channel_cfg: dict[str, Any], credentials_dir: Path) -> dict[str, Any]:
    cid = channel_cfg["channel_id"]
    base_url = f"https://www.youtube.com/channel/{cid}"
    print(f"[Audit] Scanning {channel_cfg['handle']} ({cid})...")

    long_vids, subs_long = fetch_public_tab_ytdlp(f"{base_url}/videos", is_short_tab=False)
    short_vids, subs_short = fetch_public_tab_ytdlp(f"{base_url}/shorts", is_short_tab=True)
    shorts_view_map, subs_html = (
        fetch_shorts_tab_views_zero_quota(f"{base_url}/shorts") if short_vids else ({}, None)
    )

    by_id: dict[str, dict[str, Any]] = {}
    for v in long_vids:
        by_id[v["id"]] = v
    for s in short_vids:
        if s.get("views") is None and s["id"] in shorts_view_map:
            s["views"] = shorts_view_map[s["id"]]
        if s["id"] in by_id:
            by_id[s["id"]]["is_short"] = True
            if by_id[s["id"]].get("views") is None and s.get("views") is not None:
                by_id[s["id"]]["views"] = s["views"]
        else:
            by_id[s["id"]] = s

    videos = list(by_id.values())
    oauth_info = try_oauth_studio_enrichment(channel_cfg, credentials_dir)
    subscribers = (
        oauth_info.get("subscribers")
        if oauth_info.get("subscribers") is not None
        else (subs_long if subs_long is not None else (subs_short if subs_short is not None else subs_html))
    )

    n = len(videos)
    long_count = sum(1 for v in videos if not v["is_short"])
    short_count = sum(1 for v in videos if v["is_short"])
    flags: list[str] = []
    recommendations: list[dict[str, str]] = []

    if n == 0:
        perf = compute_channel_performance(channel_cfg, [], subscribers, oauth_info, [], [])
        return {
            "slug": channel_cfg["slug"],
            "handle": channel_cfg["handle"],
            "channel_id": cid,
            "label": channel_cfg["label"],
            "subscribers": subscribers,
            "total_public": 0,
            "long_count": 0,
            "short_count": 0,
            "median_views": None,
            "performance": perf,
            "overall_score": 100,
            "risk_tier": "Dormant / Clean (0 Public Uploads)",
            "dimensions": [],
            "flags": ["0 public uploads currently active on this channel."],
            "recommendations": [],
            "duplicate_groups": [],
            "broken_titles": [],
            "low_view_shorts_count": 0,
            "low_view_shorts_sample": [],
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
    short_durs = Counter(v["duration_sec"] for v in videos if v["is_short"] and v["duration_sec"] > 0)
    top_dur, top_dur_cnt = short_durs.most_common(1)[0] if short_durs else (0, 0)
    top_dur_share = top_dur_cnt / max(1, short_count) if short_count else 0.0

    prefix_counts = Counter(
        v["title"][:18].strip().lower() for v in videos if len(v["title"][:18].strip()) >= 10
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

    perf = compute_channel_performance(
        channel_cfg, videos, subscribers, oauth_info, duplicate_groups, broken_titles
    )

    return {
        "slug": channel_cfg["slug"],
        "handle": channel_cfg["handle"],
        "channel_id": cid,
        "label": channel_cfg["label"],
        "subscribers": subscribers,
        "total_public": n,
        "long_count": long_count,
        "short_count": short_count,
        "median_views": median_views,
        "performance": perf,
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
    lines.append(f"# Monthly YouTube Channels Performance & YPP Checkup — {report['month_label']}")
    lines.append("")
    lines.append(
        f"- **Generated At**: `{report['generated_at']}`  \n"
        f"- **Total Network Subscribers**: **`{report['network_total_subscribers']:,}`**  \n"
        f"- **Total Public Catalog Views**: **`{report['network_total_views']:,}`** (`{report['network_uploads_30d']}` uploads in last 30d)  \n"
        f"- **Network Average YPP Score**: **`{report['network_avg_score']}/100`** (`{report['total_recommendations']}` recommendations)"
    )
    if report.get("drive_folder_url"):
        lines.append(f"- **Google Drive Archive**: {report['drive_folder_url']}")
    lines.append("")
    lines.append("## 1. Executive Network Performance & YPP Scorecard")
    lines.append("")
    lines.append("| Channel | Subscribers | Public Catalog | Total Views | Avg / Median Views | 30d Uploads | YPP Score |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for ch in report["channels"]:
        perf = ch["performance"]
        subs_str = f"{ch['subscribers']:,}" if isinstance(ch.get("subscribers"), int) else "—"
        med_str = f"{perf['avg_views']:,} / {perf['median_views']:,}" if ch["total_public"] > 0 else "—"
        lines.append(
            f"| **{ch['handle']}** | `{subs_str}` | `{ch['total_public']}` (`{ch['long_count']}`L / `{ch['short_count']}`S) | "
            f"`{perf['public_catalog_views']:,}` | `{med_str}` | `{perf['uploads_last_30d']}` | **`{ch['overall_score']}/100`** |"
        )
    lines.append("")
    lines.append("## 2. Monthly Channel Performance Summary — THE GOOD vs. THE BAD")
    lines.append("")
    for ch in report["channels"]:
        perf = ch["performance"]
        subs_str = f"{ch['subscribers']:,} subs" if isinstance(ch.get("subscribers"), int) else "subs n/a"
        lines.append(
            f"### {ch['handle']} — {ch['label']} (`{subs_str}` · `{perf['public_catalog_views']:,}` views · YPP `{ch['overall_score']}/100`)"
        )
        lines.append("**THE GOOD (What's Working Well):**")
        for g in perf["good"]:
            lines.append(f"- ✅ {g}")
        lines.append("")
        lines.append("**THE BAD (What Needs Attention / Dragging Reach):**")
        for b in perf["bad"]:
            lines.append(f"- ⚠️ {b}")
        if perf["top_videos"]:
            lines.append("")
            lines.append("**Top Performing Videos:**")
            for tv in perf["top_videos"]:
                kind = "Short" if tv["is_short"] else "Long"
                lines.append(f"- 🏆 `{tv['views']:,}` views [{kind}] — [{tv['title'][:75]}]({tv['url']})")
        lines.append("")

    lines.append("## 3. Prioritized Monthly YPP & Growth Recommendations")
    lines.append("")
    any_rec = False
    for ch in report["channels"]:
        for rec in ch.get("recommendations", []):
            any_rec = True
            lines.append(f"- **[{rec['priority']}] {ch['handle']} — {rec['category']}**: {rec['action']}")
    if not any_rec:
        lines.append("- **All channels passed with zero critical or moderate remediation items this month.**")
    lines.append("")
    lines.append("## 4. Channel-by-Channel 7-Dimension YPP Breakdown")
    lines.append("")
    for ch in report["channels"]:
        if not ch["dimensions"]:
            continue
        lines.append(f"### {ch['handle']} (`{ch['overall_score']}/100` · {ch['risk_tier']})")
        lines.append("| Dimension | Score |")
        lines.append("| :--- | :---: |")
        for d in ch["dimensions"]:
            lines.append(f"| {d['label']} | `{d['score']}/10` |")
        lines.append("")
    return "\n".join(lines)


def render_html_email(report: dict[str, Any]) -> str:
    rows_html = []
    for ch in report["channels"]:
        perf = ch["performance"]
        sc = ch["overall_score"]
        badge_bg = "#166534" if sc >= 75 else ("#b45309" if sc >= 52 else "#991b1b")
        subs_str = f"{ch['subscribers']:,}" if isinstance(ch.get("subscribers"), int) else "—"
        avg_med_str = f"{perf['avg_views']:,} / {perf['median_views']:,}" if ch["total_public"] > 0 else "—"
        rows_html.append(
            f"""
            <tr>
              <td style="padding:10px 10px;border-bottom:1px solid #e2e8f0;">
                <strong>{html.escape(ch['handle'])}</strong><br>
                <span style="font-size:11px;color:#64748b;">{html.escape(ch['label'])}</span>
              </td>
              <td style="padding:10px 8px;border-bottom:1px solid #e2e8f0;text-align:center;font-weight:600;">{subs_str}</td>
              <td style="padding:10px 8px;border-bottom:1px solid #e2e8f0;text-align:center;">
                {ch['total_public']} <span style="color:#64748b;font-size:11px;">({ch['long_count']}L/{ch['short_count']}S)</span>
              </td>
              <td style="padding:10px 8px;border-bottom:1px solid #e2e8f0;text-align:center;font-weight:600;">{perf['public_catalog_views']:,}</td>
              <td style="padding:10px 8px;border-bottom:1px solid #e2e8f0;text-align:center;font-size:12px;">{avg_med_str}</td>
              <td style="padding:10px 8px;border-bottom:1px solid #e2e8f0;text-align:center;">
                <span style="background:{badge_bg};color:#ffffff;padding:4px 9px;border-radius:999px;font-weight:700;font-size:12px;">
                  {sc}/100
                </span>
              </td>
            </tr>
            """
        )

    perf_cards_html = []
    for ch in report["channels"]:
        perf = ch["performance"]
        subs_str = f"{ch['subscribers']:,} subscribers" if isinstance(ch.get("subscribers"), int) else "Subscribers N/A"
        good_lis = "".join(
            f"<li style='margin-bottom:6px;line-height:1.45;'>{html.escape(g)}</li>" for g in perf["good"]
        )
        bad_lis = "".join(
            f"<li style='margin-bottom:6px;line-height:1.45;'>{html.escape(b)}</li>" for b in perf["bad"]
        )
        top_html = ""
        if perf["top_videos"]:
            top_items = "".join(
                f"<li style='margin-bottom:4px;'><strong>{tv['views']:,} views</strong> "
                f"[{'Short' if tv['is_short'] else 'Long'}] — "
                f"<a href='{html.escape(tv['url'])}' style='color:#1d4ed8;text-decoration:none;'>{html.escape(tv['title'][:72])}</a></li>"
                for tv in perf["top_videos"]
            )
            top_html = (
                f"<div style='margin-top:10px;padding-top:10px;border-top:1px dashed #cbd5e1;font-size:12px;color:#334155;'>"
                f"<strong>🏆 Top Performing Videos:</strong><ul style='margin:5px 0 0 18px;padding:0;'>{top_items}</ul></div>"
            )

        perf_cards_html.append(
            f"""
            <div style="border:1px solid #cbd5e1;border-radius:12px;padding:15px 18px;margin-bottom:16px;background:#ffffff;">
              <div style="font-size:15px;font-weight:700;color:#0f172a;margin-bottom:3px;">
                {html.escape(ch['handle'])} <span style="font-weight:400;color:#64748b;font-size:13px;">— {html.escape(ch['label'])}</span>
              </div>
              <div style="font-size:12px;color:#475569;margin-bottom:12px;">
                <strong>{subs_str}</strong> &nbsp;•&nbsp; <strong>{perf['public_catalog_views']:,}</strong> catalog views
                &nbsp;•&nbsp; Avg <strong>{perf['avg_views']:,}</strong> / Median <strong>{perf['median_views']:,}</strong>
                &nbsp;•&nbsp; <strong>{perf['uploads_last_30d']}</strong> uploads (last 30d)
              </div>
              <table style="width:100%;border-collapse:separate;border-spacing:8px 0;">
                <tr>
                  <td style="width:50%;vertical-align:top;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:10px 12px;">
                    <div style="font-size:12px;font-weight:700;color:#166534;text-transform:uppercase;margin-bottom:6px;">
                      ✅ The Good (What's Working)
                    </div>
                    <ul style="margin:0;padding-left:16px;font-size:12.5px;color:#14532d;">{good_lis}</ul>
                  </td>
                  <td style="width:50%;vertical-align:top;background:#fef2f2;border:1px solid #fecaca;border-radius:8px;padding:10px 12px;">
                    <div style="font-size:12px;font-weight:700;color:#991b1b;text-transform:uppercase;margin-bottom:6px;">
                      ⚠️ The Bad (Needs Attention)
                    </div>
                    <ul style="margin:0;padding-left:16px;font-size:12.5px;color:#7f1d1d;">{bad_lis}</ul>
                  </td>
                </tr>
              </table>
              {top_html}
            </div>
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
        details_cards.append(
            f"""
            <div style="border:1px solid #e2e8f0;border-radius:10px;padding:12px 15px;margin-bottom:10px;background:#ffffff;">
              <div style="font-size:14px;font-weight:700;color:#0f172a;margin-bottom:6px;">
                {html.escape(ch['handle'])} — YPP Readiness {ch['overall_score']}/100 ({html.escape(ch['risk_tier'])})
              </div>
              <div>{dim_pills}</div>
            </div>
            """
        )

    drive_banner = ""
    if report.get("drive_folder_url"):
        url = html.escape(report["drive_folder_url"])
        drive_banner = (
            f"<p style='margin:12px 0 0 0;font-size:13px;'>"
            f"📁 Full JSON/Markdown Audit Archive on Google Drive: <a href='{url}' style='color:#93c5fd;'>{url}</a></p>"
        )

    return f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:20px;background:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;color:#0f172a;">
  <div style="max-width:820px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">
    <div style="background:linear-gradient(135deg,#0f172a,#1e293b);color:#ffffff;padding:22px 26px;">
      <div style="font-size:12px;letter-spacing:1px;text-transform:uppercase;color:#fbbf24;font-weight:700;">
        Monthly YouTube Network Performance &amp; TubeShield YPP Digest
      </div>
      <h1 style="margin:6px 0 6px 0;font-size:22px;">Channels Performance (Good &amp; Bad) + YPP Audit — {html.escape(report['month_label'])}</h1>
      <div style="font-size:13px;color:#cbd5e1;line-height:1.6;">
        Total Subscribers: <strong style="color:#ffffff;">{report['network_total_subscribers']:,}</strong> &nbsp;|&nbsp;
        Catalog Views: <strong style="color:#38bdf8;">{report['network_total_views']:,}</strong> &nbsp;|&nbsp;
        30d Uploads: <strong style="color:#ffffff;">{report['network_uploads_30d']}</strong> &nbsp;|&nbsp;
        Avg YPP Score: <strong style="color:#fbbf24;">{report['network_avg_score']}/100</strong>
      </div>
      {drive_banner}
    </div>

    <div style="padding:22px 26px;">
      <h2 style="font-size:17px;margin:0 0 12px 0;color:#0f172a;">1. Network Performance &amp; YPP Overview</h2>
      <table style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:26px;">
        <thead>
          <tr style="background:#f1f5f9;text-align:left;color:#475569;font-size:11px;text-transform:uppercase;">
            <th style="padding:10px 10px;">Channel</th>
            <th style="padding:10px 8px;text-align:center;">Subs</th>
            <th style="padding:10px 8px;text-align:center;">Videos</th>
            <th style="padding:10px 8px;text-align:center;">Catalog Views</th>
            <th style="padding:10px 8px;text-align:center;">Avg / Med</th>
            <th style="padding:10px 8px;text-align:center;">YPP</th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows_html)}
        </tbody>
      </table>

      <h2 style="font-size:17px;margin:0 0 12px 0;color:#0f172a;">2. Channel-by-Channel Performance: The Good vs. The Bad</h2>
      {''.join(perf_cards_html)}

      <h2 style="font-size:17px;margin:24px 0 10px 0;color:#0f172a;">3. Prioritized Monthly Action Plan</h2>
      <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:10px;padding:14px 18px;margin-bottom:24px;">
        <ul style="margin:0;padding-left:18px;font-size:13.5px;color:#1e293b;">
          {''.join(rec_items)}
        </ul>
      </div>

      <h2 style="font-size:17px;margin:0 0 12px 0;color:#0f172a;">4. 7-Dimension YPP Readiness Scores</h2>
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
        msg["From"] = f"YouTube Monthly Digest <{from_addr}>"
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
        resend_from = os.environ.get("YPP_AUDIT_EMAIL_FROM") or "YouTube Monthly Digest <onboarding@resend.dev>"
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
    parser = argparse.ArgumentParser(description="Monthly YouTube Performance & YPP Multi-Channel Auditor")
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
    network_total_subs = sum(c["subscribers"] for c in channel_results if isinstance(c.get("subscribers"), int))
    network_total_views = sum(c["performance"]["public_catalog_views"] for c in channel_results)
    network_uploads_30d = sum(c["performance"]["uploads_last_30d"] for c in channel_results)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "month_label": month_label,
        "generated_at": now_utc.isoformat(),
        "network_avg_score": network_avg,
        "network_total_subscribers": network_total_subs,
        "network_total_views": network_total_views,
        "network_uploads_30d": network_uploads_30d,
        "total_recommendations": total_recs,
        "channels": channel_results,
        "drive_folder_url": None,
    }

    json_path = out_dir / f"ypp_audit_{stamp_ym}.json"
    md_path = out_dir / f"ypp_audit_{stamp_ym}.md"
    html_path = out_dir / f"ypp_audit_{stamp_ym}.html"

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
            f"[YouTube Monthly Performance & YPP · {month_label}] "
            f"{network_total_views:,} Views · {network_total_subs:,} Subs · YPP {network_avg}/100"
        )
        sent, msg = send_audit_email(subject, md_text, html_text, recipients)
        print(f"[Email] {msg}")
        if not sent and args.strict_email:
            raise SystemExit(1)

    print(
        f"[Done] Wrote reports to {out_dir} "
        f"(Views: {network_total_views:,} | Subs: {network_total_subs:,} | Network YPP Avg: {network_avg}/100 | Recommendations: {total_recs})"
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Reusable YPP Audit Remediation Script (idempotent, dry-run by default).

Actions per channel:
  1. Resolve duplicate title groups (from YPP audit JSON):
     - Long-form + Short pairs with same base title: ensure explicit edition tags (`[1080p Master]` vs `#Shorts`).
     - Exact-duration clones / duplicate Shorts: keep the best-performing (or latest) upload `public`,
       set superseded clones to `unlisted` (safe & reversible; list IDs for optional permanent delete in Studio).
  2. Sanitize defective titles:
     - Strip ` | @guru-kula-desam`, ` | @TamilDailyLife`, ` | @karmicgenie`, ` | @influenzian`.
     - Strip dangling trailing ellipsis (`...`) / broken operators cleanly.
  3. Unlist older low-reach Shorts (`<100` views after `14+` days) using zero-quota `yt-dlp` enumeration
     followed by batched YouTube Data API v3 verification (`1` quota unit per 50 videos).

Usage:
  python3 tools/youtube/remediate_ypp_audit.py --channel karmicgenie --audit-json /tmp/ypp_2027_01/ypp_audit_2027_01.json [--apply]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

REPO_ROOT = Path(__file__).resolve().parents[2]
CRED_DIR = REPO_ROOT / "data" / "credentials"

CHANNEL_MAP = {
    "guru-kula-desam": {
        "handle": "@guru-kula-desam",
        "channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "tokens": [
            CRED_DIR / "token_472322435541.json",
            CRED_DIR / "tokens" / "token_472322435541.json",
            CRED_DIR / "token_gkd_839236964216.json",
            CRED_DIR / "token_gurukuladesam_flagship.json",
            CRED_DIR / "token_gurukuladesam.json",
        ],
        "prune_shorts": False,
    },
    "tamildailylife": {
        "handle": "@TamilDailyLife",
        "channel_id": "UCDdEZ6CPCr6tIzWdDY9mzxg",
        "tokens": [
            CRED_DIR / "token_tamildailylife.json",
        ],
        "prune_shorts": False,
    },
    "karmicgenie": {
        "handle": "@karmicgenie",
        "channel_id": "UCmixCKV4uTv3wIp634IRLXg",
        "tokens": [
            CRED_DIR / "token_karmicgenie.json",
            CRED_DIR / "tokens_karmicgenie" / "token_472322435541.json",
            CRED_DIR / "tokens_karmicgenie" / "token_839236964216.json",
            CRED_DIR / "tokens_karmicgenie" / "token_942198183044.json",
        ],
        "prune_shorts": True,
    },
    "influenzian": {
        "handle": "@influenzian",
        "channel_id": "UCcJFqC7z0f-ARNcJadKiKpQ",
        "tokens": [
            CRED_DIR / "token_influenzian.json",
            CRED_DIR / "tokens_influenzian" / "token_623794382117.json",
            CRED_DIR / "tokens_influenzian" / "token_839236964216.json",
        ],
        "prune_shorts": True,
    },
}

HANDLE_STRIP_RE = re.compile(
    r"\s*\|\s*@(guru-kula-desam|TamilDailyLife|karmicgenie|influenzian|GuruKulaDesam2?)\b",
    re.IGNORECASE,
)


def parse_iso_duration(iso_dur: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_dur or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def sanitize_title(title: str) -> str:
    t = HANDLE_STRIP_RE.sub("", title or "").strip()
    # Remove any bare trailing @handle
    t = re.sub(r"\s+@(guru-kula-desam|TamilDailyLife|karmicgenie|influenzian)\s*$", "", t, flags=re.IGNORECASE).strip()
    # Fix dangling ellipsis truncation cleanly
    if t.endswith("...") or t.endswith("…"):
        base = t.rstrip(".…").strip()
        if " " in base:
            base = base.rsplit(" ", 1)[0].rstrip(" ,;:-|&—–(")
        t = base
    t = re.sub(r"\s{2,}", " ", t).strip(" |—–-")
    return t[:100].strip()


def get_youtube_client(channel_key: str):
    cfg = CHANNEL_MAP[channel_key]
    for tp in cfg["tokens"]:
        if not tp.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tp))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            resp = yt.channels().list(part="snippet", mine=True).execute()
            items = resp.get("items", [])
            if items and items[0]["id"] == cfg["channel_id"]:
                print(f"[AUTH] Using {tp.name} for {cfg['handle']} ({cfg['channel_id']})")
                return yt, tp
        except Exception as e:
            print(f"[AUTH] Skip {tp.name}: {str(e)[:120]}")
    return None, None


def fetch_videos_map(yt, video_ids: list[str]) -> dict[str, dict]:
    out = {}
    unique_ids = list(dict.fromkeys(v for v in video_ids if v))
    for i in range(0, len(unique_ids), 50):
        chunk = unique_ids[i : i + 50]
        r = yt.videos().list(
            part="snippet,status,statistics,contentDetails",
            id=",".join(chunk),
        ).execute()
        for it in r.get("items", []):
            out[it["id"]] = it
    return out


def ytdlp_list_shorts(handle: str) -> list[str]:
    url = f"https://www.youtube.com/{handle}/shorts"
    cmd = ["yt-dlp", "--flat-playlist", "--print", "id", "--no-warnings", url]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        print(f"[WARN] yt-dlp shorts list failed for {handle}: {res.stderr[:200]}")
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def remediate_channel(channel_key: str, audit_json: Path, apply_changes: bool) -> dict:
    cfg = CHANNEL_MAP[channel_key]
    handle = cfg["handle"]
    data = json.loads(audit_json.read_text(encoding="utf-8"))
    ch_audit = next((c for c in data.get("channels", []) if c.get("handle") == handle), None)
    if not ch_audit:
        return {"channel": handle, "status": "not_in_audit"}

    dup_groups = ch_audit.get("duplicate_groups", [])
    broken_titles = ch_audit.get("broken_titles", [])
    low_short_ids = []
    if cfg["prune_shorts"]:
        low_short_ids = ytdlp_list_shorts(handle)
        print(f"[{handle}] yt-dlp found {len(low_short_ids)} public Shorts on /shorts tab")

    plan = {
        "channel": handle,
        "apply": apply_changes,
        "duplicates_to_unlist": [],
        "duplicates_to_retitle": [],
        "titles_to_sanitize": [],
        "shorts_to_unlist": [],
        "applied_actions": 0,
        "errors": [],
    }

    yt, tok_path = get_youtube_client(channel_key)
    if not yt:
        plan["status"] = "blocked_auth_or_quota"
        # Still report static plan from audit JSON
        for g in dup_groups:
            vids = g.get("videos", [])
            if len(vids) >= 2:
                vids_sorted = sorted(vids, key=lambda v: (v.get("views") or 0), reverse=True)
                keep = vids_sorted[0]
                for other in vids_sorted[1:]:
                    plan["duplicates_to_unlist"].append({"id": other["id"], "keep": keep["id"], "title": other.get("title", "")})
        for b in broken_titles:
            nt = sanitize_title(b.get("title", ""))
            if nt and nt != b.get("title"):
                plan["titles_to_sanitize"].append({"id": b["id"], "old": b["title"], "new": nt})
        return plan

    all_ids = []
    for g in dup_groups:
        for v in g.get("videos", []):
            all_ids.append(v["id"])
    for b in broken_titles:
        all_ids.append(b["id"])
    all_ids.extend(low_short_ids)

    vmap = fetch_videos_map(yt, all_ids)
    now = dt.datetime.now(dt.timezone.utc)

    # 1. Duplicate title groups
    handled_dup_ids = set()
    for g in dup_groups:
        live_vids = [vmap[v["id"]] for v in g.get("videos", []) if v["id"] in vmap and vmap[v["id"]]["status"].get("privacyStatus") == "public"]
        if len(live_vids) < 2:
            continue
        # Check if it's a long-form vs short pair
        durs = [parse_iso_duration(v["contentDetails"].get("duration", "")) for v in live_vids]
        has_long = any(d > 90 for d in durs)
        has_short = any(0 < d <= 90 for d in durs)
        if has_long and has_short and len(live_vids) == 2:
            # Differentiate edition tags instead of unlisting
            for v in live_vids:
                dur = parse_iso_duration(v["contentDetails"].get("duration", ""))
                old_t = v["snippet"]["title"]
                if dur > 90 and "[1080p Master]" not in old_t:
                    new_t = sanitize_title(old_t)
                    if len(new_t) + 15 <= 100:
                        new_t = f"{new_t} [1080p Master]"
                    plan["duplicates_to_retitle"].append({"id": v["id"], "old": old_t, "new": new_t})
                elif dur <= 90 and "#Shorts" not in old_t:
                    new_t = sanitize_title(old_t)
                    if len(new_t) + 8 <= 100:
                        new_t = f"{new_t} #Shorts"
                    plan["duplicates_to_retitle"].append({"id": v["id"], "old": old_t, "new": new_t})
        else:
            # Exact/clone duplicates: keep highest views (tie-break latest publishedAt)
            live_vids.sort(
                key=lambda v: (int(v["statistics"].get("viewCount", 0)), v["snippet"].get("publishedAt", "")),
                reverse=True,
            )
            keep = live_vids[0]
            for clone in live_vids[1:]:
                handled_dup_ids.add(clone["id"])
                plan["duplicates_to_unlist"].append({
                    "id": clone["id"],
                    "keep": keep["id"],
                    "views": int(clone["statistics"].get("viewCount", 0)),
                    "keep_views": int(keep["statistics"].get("viewCount", 0)),
                    "title": clone["snippet"]["title"],
                })

    # 2. Defective titles
    seen_title_ids = {x["id"] for x in plan["duplicates_to_retitle"]}
    for b in broken_titles:
        vid = b["id"]
        if vid in seen_title_ids or vid in handled_dup_ids or vid not in vmap:
            continue
        old_t = vmap[vid]["snippet"]["title"]
        new_t = sanitize_title(old_t)
        if new_t and new_t != old_t:
            plan["titles_to_sanitize"].append({"id": vid, "old": old_t, "new": new_t})

    # 3. Older low-reach Shorts (<100 views after 14+ days)
    if cfg["prune_shorts"]:
        for vid in low_short_ids:
            if vid in handled_dup_ids or vid not in vmap:
                continue
            v = vmap[vid]
            if v["status"].get("privacyStatus") != "public":
                continue
            dur = parse_iso_duration(v["contentDetails"].get("duration", ""))
            views = int(v["statistics"].get("viewCount", 0))
            pub_str = v["snippet"].get("publishedAt", "")
            try:
                pub_dt = dt.datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                age_days = (now - pub_dt).total_seconds() / 86400.0
            except Exception:
                age_days = 0.0
            if 0 < dur <= 180 and views < 100 and age_days >= 14.0:
                plan["shorts_to_unlist"].append({
                    "id": vid,
                    "views": views,
                    "age_days": round(age_days, 1),
                    "dur": dur,
                    "title": v["snippet"]["title"],
                })

    if apply_changes:
        # Apply unlists (duplicates + low-reach shorts)
        to_unlist = [(x["id"], "dup") for x in plan["duplicates_to_unlist"]] + [(x["id"], "low_short") for x in plan["shorts_to_unlist"]]
        for vid, reason in to_unlist:
            v = vmap[vid]
            body = {
                "id": vid,
                "status": {
                    "privacyStatus": "unlisted",
                    "selfDeclaredMadeForKids": v["status"].get("selfDeclaredMadeForKids", False),
                },
            }
            if "containsSyntheticMedia" in v["status"]:
                body["status"]["containsSyntheticMedia"] = v["status"]["containsSyntheticMedia"]
            try:
                yt.videos().update(part="status", body=body).execute()
                plan["applied_actions"] += 1
                print(f"  [UNLISTED:{reason}] {vid} | {v['snippet']['title'][:60]}")
            except HttpError as e:
                err_msg = str(e)[:180]
                plan["errors"].append({"id": vid, "op": "unlist", "error": err_msg})
                print(f"  [ERR unlist] {vid}: {err_msg}")
                if "quota" in err_msg.lower():
                    print("  [STOP] Quota exhausted — stopping early.")
                    break

        # Apply title updates
        to_retitle = plan["duplicates_to_retitle"] + plan["titles_to_sanitize"]
        for item in to_retitle:
            vid = item["id"]
            v = vmap[vid]
            snip = v["snippet"]
            body = {
                "id": vid,
                "snippet": {
                    "title": item["new"],
                    "description": snip.get("description", ""),
                    "categoryId": snip.get("categoryId", "22"),
                },
            }
            if snip.get("tags"):
                body["snippet"]["tags"] = snip["tags"]
            if snip.get("defaultLanguage"):
                body["snippet"]["defaultLanguage"] = snip["defaultLanguage"]
            try:
                yt.videos().update(part="snippet", body=body).execute()
                plan["applied_actions"] += 1
                print(f"  [RETITLE] {vid} -> {item['new'][:70]}")
            except HttpError as e:
                err_msg = str(e)[:180]
                plan["errors"].append({"id": vid, "op": "retitle", "error": err_msg})
                print(f"  [ERR retitle] {vid}: {err_msg}")
                if "quota" in err_msg.lower():
                    print("  [STOP] Quota exhausted — stopping early.")
                    break

    plan["status"] = "applied" if apply_changes else "dry_run"
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True, choices=list(CHANNEL_MAP.keys()) + ["all"])
    ap.add_argument("--audit-json", default="/tmp/ypp_2027_01/ypp_audit_2027_01.json")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--report-out", default="")
    args = ap.parse_args()

    channels = list(CHANNEL_MAP.keys()) if args.channel == "all" else [args.channel]
    results = []
    for ch in channels:
        print(f"\n=== Processing {ch} (apply={args.apply}) ===")
        res = remediate_channel(ch, Path(args.audit_json), args.apply)
        print(
            f"[{res['channel']}] status={res['status']} | dup_unlist={len(res['duplicates_to_unlist'])} "
            f"| dup_retitle={len(res['duplicates_to_retitle'])} | titles_fix={len(res['titles_to_sanitize'])} "
            f"| shorts_unlist={len(res['shorts_to_unlist'])} | applied={res['applied_actions']} | errors={len(res['errors'])}"
        )
        results.append(res)

    if args.report_out:
        Path(args.report_out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

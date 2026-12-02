#!/usr/bin/env python3
"""
Autonomous Priority-First Publisher & YouTube Native Release Scheduler for @influenzian
(`UCcJFqC7z0f-ARNcJadKiKpQ`) — World Chess Championship 2026 (Sindarov & Gukesh) -> Magnus Series -> Pragg Series.

Features:
  - Strictly enforces target channel ID == UCcJFqC7z0f-ARNcJadKiKpQ (@influenzian).
  - Strictly enforces ZERO-CTA policy across titles, tags, scripts, and descriptions.
  - Priority-First Queue Ordering:
      * Wave 0 (priority 0): Any newly completed 2026 World Championship Geneva games (Game 2..14)
      * Wave 1 (priority 1..14): Ongoing World Championship Game 1 + All Sindarov & Gukesh matches
      * Wave 2 (priority 21..26): Resume Magnus Carlsen Rating-Climb Series (Ep07..Ep12)
      * Wave 3 (priority 31..34): Praggnanandhaa Series (Ep20..Ep23)
  - Quota-Maximizing Batch Native Scheduling (`status.publishAt`):
      * Uploads up to 6 episodes per daily quota cycle (6 * 1600 = 9600 / 10000 units).
      * Publishes the first episode immediately (`public`) if no episode went live in the last 3 hours,
        and schedules the remaining uploaded episodes onto YouTube's native release calendar
        (`privacyStatus="private"` + `publishAt` at 08:30, 13:30, 18:00, 21:30 IST daily).
  - Lean rclone fetching: skips already-published episodes and downloads MP4s only for the current upload batch.
"""
import argparse
import datetime
import json
import subprocess
from pathlib import Path

EXPECTED_CHANNEL_ID = "UCcJFqC7z0f-ARNcJadKiKpQ"
UPLOADS_PLAYLIST_ID = "UUcJFqC7z0f-ARNcJadKiKpQ"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MAX_CHESS_PER_DAY = 3

# 3 dedicated daily Chess release slots in IST (separated from 08:30 & 17:30 non-chess slots):
#   10:30 AM IST (05:00 UTC)
#   03:30 PM IST (10:00 UTC)
#   08:00 PM IST (14:30 UTC)
DAILY_SLOTS_IST = [
    (10, 30),
    (15, 30),
    (20, 0),
]

CHESS_KEYWORDS = ("chess", "carlsen", "gukesh", "sindarov", "praggnanandhaa", "anand", "grandmaster", "kasparov", "fischer", "morphy", "polgar", "ding liren", "tal")
PLAYLIST_CHESS_MASTER = "PLFSfdUEGuD-I"
PLAYLIST_CHESS_WCH = "PLc3yFsNms_3s"
PLAYLIST_CHESS_MAGNUS = "PLPrH_6w19AMM"

# Explicit Wave Priority Map:
#   Wave 0 (1..4): Newly completed 2026 World Championship Geneva Games 3–6 (Sindarov vs Gukesh)
#   Wave 1 (5..20): Gukesh & Sindarov World Championship, Candidates & Olympiad Gold Clashes
#   Wave 2 (21..60): Iconic World Championship & Grandmaster Masterpieces (Magnus, Anand, Kasparov, Fischer, Tal, Polgar, Ding, Morphy)
PRIORITY_ORDER_MAP = {
    # Wave 0: 2026 World Chess Championship Geneva Games 3, 4, 5, 6 (chronological match story!)
    "Ep32_WCh2026_Game3_Sindarov_Gukesh": 1,
    "Ep33_WCh2026_Game4_Gukesh_Sindarov": 2,
    "Ep34_WCh2026_Game5_Sindarov_Gukesh_FirstBlood": 3,
    "Ep35_WCh2026_Game6_Gukesh_Sindarov_25MoveShock": 4,
    # Wave 1A: Live 2026 World Championship Geneva (Games 1 & 2) + Direct Sindarov-Gukesh Rivalry & Qualification
    "Ep25_WCh2026_Game1_Sindarov_Gukesh": 5,
    "Ep31_WCh2026_Game2_Gukesh_Sindarov": 6,
    "Ep26_Sindarov_Gukesh_2026_TataSteel_QueenSac": 7,
    "Ep27_Sindarov_Gukesh_2022_Sharjah_H2H": 8,
    "Ep18_Gukesh_Ding_2024_WCh_Crown": 9,
    "Ep28_WeiYi_Sindarov_2025_WorldCup_Crown": 10,
    "Ep29_Sindarov_Caruana_2026_Candidates": 11,
    "Ep30_Nakamura_Sindarov_2026_Candidates": 12,
    # Wave 1B: Gukesh & Sindarov Signature Super-GM & Olympiad Gold Climbs
    "Ep19_Gukesh_Carlsen_2025_Norway": 13,
    "Ep13_Sindarov_Firouzja_2021_WorldCup": 14,
    "Ep14_Carlsen_Sindarov_2024_Summit": 15,
    "Ep15_Gukesh_Abdusattorov_2022_Biel": 16,
    "Ep16_Gukesh_Firouzja_2023_Norway": 17,
    "Ep47_Gukesh_Caruana_2024_Olympiad_R10": 18,
    "Ep48_Vidit_Gukesh_2024_Candidates_R8": 19,
    # Wave 2: World Championship & Grandmaster Masterpieces (Magnus, Anand, Gukesh, Pragg, Kasparov, Fischer, Tal, Ding, Polgar, Morphy)
    "Ep36_Carlsen_Karjakin_2016_WCh_QueenSac": 20,
    "Ep37_Aronian_Anand_2013_TataSteel_Immortal": 21,
    "Ep38_Gukesh_WeiYi_2024_Olympiad_Gold": 22,
    "Ep39_Carlsen_Anand_2013_Chennai_WCh_Game5": 23,
    "Ep40_Pragg_Caruana_2023_WorldCup_Semifinal": 24,
    "Ep41_Carlsen_Nepo_2021_WCh_Game8": 25,
    "Ep42_Gukesh_Firouzja_2024_Candidates_R13": 26,
    "Ep43_Carlsen_Anand_2014_Sochi_WCh_Game11": 27,
    "Ep44_Pragg_Gukesh_2024_Candidates_R2": 28,
    "Ep45_Nepo_Carlsen_2021_WCh_Game9_Crown": 29,
    "Ep46_Carlsen_Nakamura_2011_London_Crush": 30,
    "Ep49_Kasparov_Topalov_1999_Wijk_Immortal": 37,
    "Ep50_Nepo_Ding_2023_WCh_SelfPin_Crown": 38,
    "Ep51_Fischer_Spassky_1972_WCh_Game6": 39,
    "Ep52_BaiJinshi_DingLiren_2017_Immortal": 40,
    "Ep53_Aronian_Carlsen_2017_Norway_GreekGift": 45,
    "Ep54_Botvinnik_Tal_1960_WCh_Game6_KnightSac": 46,
    "Ep55_Kramnik_Anand_2008_Bonn_WCh_Game3": 47,
    "Ep56_Kasparov_Karpov_1990_Lyon_WCh_Game20": 48,
    "Ep57_Polgar_Kasparov_2002_Historic_Victory": 49,
    "Ep58_Carlsen_Firouzja_2021_Norway_Endgame": 50,
    "Ep59_Ivanchuk_Kasparov_1991_Linares_Masterpiece": 51,
    "Ep60_Morphy_DukeKarl_1858_Paris_Opera_Immortal": 52,
    "Ep61_Carlsen_Pragg_2024_Kolkata_Attack": 53,
    # Earlier Magnus & Pragg episodes
    "Ep07_Carlsen_Kramnik_2009_London": 61,
    "Ep08_Carlsen_Topalov_2010_Nanjing": 62,
    "Ep09_Carlsen_Aronian_2012_London": 63,
    "Ep10_Carlsen_Nakamura_2013_TataSteel": 64,
    "Ep11_Anand_Carlsen_2013_Chennai_WCh": 65,
    "Ep12_Carlsen_Caruana_2014_Shamkir_Peak2882": 66,
    "Ep20_Pragg_Topalov_2020_Gibraltar": 71,
    "Ep21_Pragg_Nakamura_2023_WorldCup": 72,
    "Ep22_Pragg_Ding_2024_TataSteel": 73,
    "Ep23_Pragg_Carlsen_2024_Norway": 74,
}

BANNED_CTA_PHRASES = (
    "subscribe",
    "hit the bell",
    "click the bell",
    "smash that like",
    "drop a like",
    "like and share",
    "leave a comment",
    "comment below",
    "follow for more",
)


def assert_zero_cta(text: str, ctx: str) -> None:
    low = (text or "").lower()
    for w in BANNED_CTA_PHRASES:
        if w in low:
            raise ValueError(f"STRICT ZERO-CTA VIOLATION in {ctx}: found '{w}'")


def resolve_priority(ep_id: str, manifest: dict) -> tuple[int, int]:
    if ep_id in PRIORITY_ORDER_MAP:
        return (PRIORITY_ORDER_MAP[ep_id], manifest.get("seriesOrder", 99))
    if "WCh2026" in ep_id or "Sindarov" in ep_id or "Gukesh" in ep_id:
        return (int(manifest.get("priorityOrder", 0)), manifest.get("seriesOrder", 99))
    return (int(manifest.get("priorityOrder", 50)), manifest.get("seriesOrder", 99))


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def build_chess_description(manifest: dict) -> str:
    chapters = []
    seen_ch = set()
    for b in manifest.get("beats", []):
        ch = b.get("chapter", "").strip()
        if ch and ch not in seen_ch:
            seen_ch.add(ch)
            chapters.append(f"{fmt_mmss(b.get('startSec', 0))} {ch}")

    wp = manifest.get("whitePlayer", {})
    bp = manifest.get("blackPlayer", {})
    matchup = f"White: {wp.get('name', 'White')} ({wp.get('rating', '')}) vs Black: {bp.get('name', 'Black')} ({bp.get('rating', '')})"
    sources = "\n".join(f"• {s}" for s in manifest.get("sources", []))

    ep_id = manifest.get("episodeId", "")
    is_wch_era = any(k in ep_id for k in ("WCh2026", "Sindarov", "Gukesh"))
    default_tags = (
        [
            "#WorldChessChampionship",
            "#Gukesh",
            "#Sindarov",
            "#GukeshVsSindarov",
            "#Chess",
            "#Grandmaster",
            "#ChessBrilliancy",
            "#ChessTactics",
            "#StickmanChess",
        ]
        if is_wch_era
        else [
            "#Magnus",
            "#MagnusCarlsen",
            "#Chess",
            "#Grandmaster",
            "#ChessBrilliancy",
            "#ChessTactics",
            "#Checkmate",
            "#ChessGame",
            "#StickmanChess",
        ]
    )
    raw_tags = list(manifest.get("hashtags", []))
    for t in default_tags:
        if t not in raw_tags:
            raw_tags.append(t)
    tags_str = " ".join(raw_tags)

    series_num = manifest.get("seriesOrder", 1)
    prefix = manifest.get("descriptionPrefix") or f"Chess Masterpiece {series_num:03d}"

    desc = (
        f"{prefix} — {manifest.get('youtubeTitle') or manifest.get('title')}\n"
        f"{manifest.get('eventBadge', '')} — {manifest.get('subHeader', '')}\n"
        f"{matchup}\n\n"
        f"Zen Storyteller Chess: calm handholding narration, colorful 2D pieces on a divided board, a summoned stickman performing critical moves, snare drum-roll sacrifices, and escalating move-quality sound design.\n\n"
        f"Chapters:\n" + "\n".join(chapters) + "\n\n"
        f"Verified Historical Sources:\n{sources}\n\n"
        f"{tags_str}"
    )
    desc = desc.replace("->", "→").replace("<=", "≤").replace(">=", "≥").replace("<", "under ").replace(">", "over ")
    assert_zero_cta(desc, f"{ep_id}.description")
    return desc[:4900]


def build_seo_tags(manifest: dict) -> list[str]:
    wp_name = manifest.get("whitePlayer", {}).get("name", "").replace("GM ", "").replace("IM ", "").strip()
    bp_name = manifest.get("blackPlayer", {}).get("name", "").replace("GM ", "").replace("IM ", "").strip()
    ep_id = manifest.get("episodeId", "")
    tags = []
    for cand in [
        wp_name,
        bp_name,
        f"{wp_name} vs {bp_name}" if wp_name and bp_name else "",
        "World Chess Championship 2026" if ("Sindarov" in ep_id or "Gukesh" in ep_id) else "",
        "Gukesh vs Sindarov" if ("Sindarov" in ep_id or "Gukesh" in ep_id) else "",
        "Geneva World Chess Championship" if "WCh2026" in ep_id else "",
        "D Gukesh" if "Gukesh" in ep_id else "",
        "Javokhir Sindarov" if "Sindarov" in ep_id else "",
        "Magnus Carlsen" if "Carlsen" in ep_id else "",
        "Chess",
        "Chess Brilliancy",
        "Grandmaster Chess",
        "Stickman Chess",
        "Chess Analysis",
        "Influenzian",
    ]:
        if cand and cand not in tags:
            tags.append(cand)
    return tags[:15]


def get_youtube_clients(cred_dir: Path) -> list:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    candidates = []
    seen_refresh = set()
    all_paths = [cred_dir / "token_influenzian.json"]
    if (cred_dir / "tokens_influenzian").is_dir():
        all_paths.extend(sorted((cred_dir / "tokens_influenzian").glob("*.json")))

    for p in all_paths:
        if not p.exists():
            continue
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            key = raw.get("refresh_token") or str(p.resolve())
            if key in seen_refresh:
                continue
            seen_refresh.add(key)
            candidates.append(p)
        except Exception:
            continue

    clients = []
    for tpath in candidates:
        try:
            creds = Credentials.from_authorized_user_file(str(tpath))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tpath.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds)
            ch = yt.channels().list(part="id,snippet", mine=True).execute()
            items = ch.get("items", [])
            if not items:
                continue
            ch_id = items[0]["id"]
            if ch_id != EXPECTED_CHANNEL_ID:
                print(f"[Security Guard] Skipping {tpath.name}: resolved to {ch_id} != {EXPECTED_CHANNEL_ID}")
                continue
            print(f"[OAuth Ready] {items[0]['snippet']['title']} ({ch_id}) via {tpath.name}")
            clients.append((tpath.name, yt))
        except Exception as exc:
            print(f"[OAuth Skip] {tpath.name}: {exc}")
    return clients


def discover_pending_from_rclone(remote_dir: str, local_cache: Path, published_ids: set[str]) -> list[tuple[tuple[int, int], str, Path]]:
    """Lists Drive folders, skips already-published IDs, fetches manifest.json only first, and returns sorted pending list."""
    local_cache.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(["rclone", "lsf", remote_dir, "--dirs-only"], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[Drive Notice] '{remote_dir}' unavailable ({res.stderr.strip()})")
        return []
    pending = []
    for line in res.stdout.splitlines():
        sub = line.strip().rstrip("/")
        if not sub or sub in published_ids:
            continue
        dst = local_cache / sub
        dst.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rclone", "copy", f"{remote_dir}/{sub}/manifest.json", str(dst)], check=False)
        mf_path = dst / "manifest.json"
        if not mf_path.exists():
            continue
        mf = json.loads(mf_path.read_text(encoding="utf-8"))
        ep_id = mf["episodeId"]
        if ep_id in published_ids:
            continue
        pending.append((resolve_priority(ep_id, mf), ep_id, dst))
    pending.sort(key=lambda x: x[0])
    return pending


def ensure_episode_media(remote_dir: str, ep_id: str, ep_dir: Path) -> bool:
    if list(ep_dir.glob("*_1080p.mp4")):
        return True
    print(f"[Drive Pull] Downloading {ep_id} media from {remote_dir}/{ep_id} ...")
    subprocess.run(["rclone", "copy", f"{remote_dir}/{ep_id}", str(ep_dir)], check=False)
    return bool(list(ep_dir.glob("*_1080p.mp4")))


def audit_live_youtube_chess_calendar(clients: list) -> tuple[dict[str, int], set[str], bool]:
    """
    Audits the live @influenzian channel uploads playlist so chess scheduling NEVER exceeds
    MAX_CHESS_PER_DAY (3/day IST) and NEVER collides with already-scheduled YouTube slots.
    Returns (chess_counts_by_ist_day, occupied_utc_minute_keys, recent_chess_live_3h).
    """
    chess_day_counts: dict[str, int] = {}
    occupied_utc: set[str] = set()
    recent_chess_live = False
    now_utc = datetime.datetime.now(datetime.timezone.utc)

    for _, yt in clients:
        try:
            vids: list[str] = []
            ptok = None
            while len(vids) < 150:
                pl = yt.playlistItems().list(
                    part="contentDetails", playlistId=UPLOADS_PLAYLIST_ID, maxResults=50, pageToken=ptok
                ).execute()
                for it in pl.get("items", []):
                    vids.append(it["contentDetails"]["videoId"])
                ptok = pl.get("nextPageToken")
                if not ptok:
                    break

            for i in range(0, len(vids), 50):
                vr = yt.videos().list(part="snippet,status", id=",".join(vids[i : i + 50])).execute()
                for v in vr.get("items", []):
                    sn = v.get("snippet", {})
                    st = v.get("status", {})
                    priv = st.get("privacyStatus", "")
                    pub_at = st.get("publishAt")
                    title_l = sn.get("title", "").lower()
                    is_chess = any(k in title_l for k in CHESS_KEYWORDS)

                    if priv == "public" and is_chess:
                        ps = sn.get("publishedAt", "")
                        if ps:
                            dt = datetime.datetime.fromisoformat(ps.replace("Z", "+00:00"))
                            dkey = dt.astimezone(IST).strftime("%Y-%m-%d")
                            chess_day_counts[dkey] = chess_day_counts.get(dkey, 0) + 1
                            if 0 <= (now_utc - dt).total_seconds() < 3.0 * 3600:
                                recent_chess_live = True
                    elif priv == "private" and pub_at:
                        dt = datetime.datetime.fromisoformat(pub_at.replace("Z", "+00:00"))
                        occupied_utc.add(dt.strftime("%Y-%m-%dT%H:%M"))
                        if is_chess:
                            dkey = dt.astimezone(IST).strftime("%Y-%m-%d")
                            chess_day_counts[dkey] = chess_day_counts.get(dkey, 0) + 1
            break
        except Exception as exc:
            if "quotaExceeded" in str(exc):
                continue
            print(f"[Chess Calendar Audit Warning]: {exc}")
            break

    return chess_day_counts, occupied_utc, recent_chess_live


def compute_next_schedule_slots(
    registry: dict,
    count: int,
    immediate_first: bool,
    live_chess_counts: dict[str, int] | None = None,
    live_occupied_utc: set[str] | None = None,
    live_recent: bool = False,
) -> list[tuple[str, str | None]]:
    """
    Returns `count` tuples of (privacyStatus, publishAt_iso_utc_or_None).
    Strictly enforces MAX_CHESS_PER_DAY = 3 across IST calendar days (10:30, 15:30, 20:00 IST)
    so chess episodes never dump all at once and instead release steadily 2–3 every single day!
    """
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    now_ist = now_utc.astimezone(IST)
    today_key = now_ist.strftime("%Y-%m-%d")

    booked_utc = set(live_occupied_utc or set())
    day_counts = dict(live_chess_counts or {})
    recent_live = bool(live_recent)

    for info in registry.get("published", {}).values():
        sched_s = info.get("scheduledPublishAt")
        pub_s = info.get("publishedAt")
        if sched_s:
            try:
                dt = datetime.datetime.fromisoformat(sched_s.replace("Z", "+00:00"))
                key = dt.strftime("%Y-%m-%dT%H:%M")
                if key not in booked_utc:
                    booked_utc.add(key)
                    dkey = dt.astimezone(IST).strftime("%Y-%m-%d")
                    day_counts[dkey] = day_counts.get(dkey, 0) + 1
                if abs((dt - now_utc).total_seconds()) < 2.5 * 3600:
                    recent_live = True
            except Exception:
                pass
        elif pub_s:
            try:
                dt = datetime.datetime.fromisoformat(pub_s.replace("Z", "+00:00"))
                if 0 <= (now_utc - dt).total_seconds() < 3.0 * 3600:
                    recent_live = True
                if not live_chess_counts:
                    dkey = dt.astimezone(IST).strftime("%Y-%m-%d")
                    day_counts[dkey] = day_counts.get(dkey, 0) + 1
            except Exception:
                pass

    plan: list[tuple[str, str | None]] = []
    if immediate_first and not recent_live and count > 0 and day_counts.get(today_key, 0) < MAX_CHESS_PER_DAY:
        plan.append(("public", None))
        day_counts[today_key] = day_counts.get(today_key, 0) + 1

    min_future_utc = now_utc + datetime.timedelta(minutes=25)
    day_offset = 0
    while len(plan) < count and day_offset < 90:
        base_date = (now_ist + datetime.timedelta(days=day_offset)).date()
        dkey = base_date.strftime("%Y-%m-%d")
        if day_counts.get(dkey, 0) >= MAX_CHESS_PER_DAY:
            day_offset += 1
            continue
        for hh, mm in DAILY_SLOTS_IST:
            if day_counts.get(dkey, 0) >= MAX_CHESS_PER_DAY:
                break
            slot_ist = datetime.datetime(
                base_date.year, base_date.month, base_date.day, hh, mm, 0, tzinfo=IST
            )
            slot_utc = slot_ist.astimezone(datetime.timezone.utc)
            if slot_utc <= min_future_utc:
                continue
            key = slot_utc.strftime("%Y-%m-%dT%H:%M")
            if key in booked_utc:
                continue
            booked_utc.add(key)
            day_counts[dkey] = day_counts.get(dkey, 0) + 1
            iso_z = slot_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
            plan.append(("private", iso_z))
            if len(plan) >= count:
                break
        day_offset += 1

    return plan


def find_thumbnail(ep_dir: Path, ep_id: str) -> Path | None:
    for name in (f"{ep_id}_thumb_16x9.jpg", "thumbnail_16x9.jpg"):
        cand = ep_dir / name
        if cand.exists() and cand.stat().st_size < 2 * 1024 * 1024:
            return cand
    return None


def publish_episode(yt, ep_dir: Path, privacy: str, publish_at_utc: str | None = None) -> str:
    from googleapiclient.http import MediaFileUpload

    manifest = json.loads((ep_dir / "manifest.json").read_text(encoding="utf-8"))
    ep_id = manifest["episodeId"]
    assert_zero_cta(json.dumps(manifest), ep_id)

    mp4s = list(ep_dir.glob("*_1080p.mp4"))
    if not mp4s:
        raise FileNotFoundError(f"No *_1080p.mp4 in {ep_dir}")
    mp4_path = mp4s[0]

    raw_title = (manifest.get("youtubeTitle") or manifest["title"]).replace("<", "").replace(">", "")[:98]
    assert_zero_cta(raw_title, f"{ep_id}.title")
    description = build_chess_description(manifest)
    tags = build_seo_tags(manifest)

    status_body: dict = {
        "privacyStatus": "private" if publish_at_utc else privacy,
        "selfDeclaredMadeForKids": False,
    }
    if publish_at_utc:
        status_body["publishAt"] = publish_at_utc

    body = {
        "snippet": {
            "title": raw_title,
            "description": description,
            "tags": tags,
            "categoryId": "24",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": status_body,
    }

    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(mp4_path), chunksize=8 * 1024 * 1024, resumable=True),
    )
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    if publish_at_utc:
        print(f"[Scheduled on YouTube -> {publish_at_utc}] {ep_id} -> https://youtu.be/{vid}")
    else:
        print(f"[Published LIVE ({privacy})] {ep_id} -> https://youtu.be/{vid}")

    thumb_path = find_thumbnail(ep_dir, ep_id)
    if thumb_path is not None:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_path))).execute()
            print(f"[Thumbnail Applied] {thumb_path.name} -> {vid}")
        except Exception as thumb_exc:
            print(f"[Thumbnail Notice] {vid} uploaded, custom thumbnail skipped: {thumb_exc}")
    return vid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local-catalog", default="", help="Local episodes/chess_series dir")
    ap.add_argument("--drive-remote", default="gdrive:Influenzian/DailyQueue/CHESS")
    ap.add_argument("--cred-dir", default="data/credentials")
    ap.add_argument("--registry", default="production/influenzian_chess_published_registry.json")
    ap.add_argument("--privacy", choices=["public", "unlisted", "scheduled"], default="scheduled")
    ap.add_argument("--max-uploads", type=int, default=6)
    ap.add_argument("--only-episode", default="", help="Publish only this exact episodeId")
    ap.add_argument("--dry-run", action="store_true", help="Print priority queue and target schedule slots without uploading")
    args = ap.parse_args()

    reg_path = Path(args.registry)
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    registry = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {"published": {}}
    published_ids = set(registry.get("published", {}).keys())

    pending: list[tuple[tuple[int, int], str, Path]] = []
    use_local = bool(args.local_catalog and Path(args.local_catalog).is_dir())
    if use_local:
        for d in sorted(Path(args.local_catalog).iterdir()):
            if not d.is_dir() or not (d / "manifest.json").exists():
                continue
            mf = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            ep_id = mf["episodeId"]
            if args.only_episode and ep_id != args.only_episode:
                continue
            if ep_id not in published_ids and list(d.glob("*_1080p.mp4")):
                pending.append((resolve_priority(ep_id, mf), ep_id, d))
        pending.sort(key=lambda x: x[0])
    else:
        pending = discover_pending_from_rclone(args.drive_remote, Path("/tmp/influenzian_chess_queue"), published_ids)
        if args.only_episode:
            pending = [x for x in pending if x[1] == args.only_episode]

    if not pending:
        print("[Queue Clean] All staged Chess episodes are already published/scheduled on YouTube!")
        return

    batch = pending[: args.max_uploads]
    clients = get_youtube_clients(Path(args.cred_dir))
    live_counts, live_occ, live_recent = audit_live_youtube_chess_calendar(clients) if clients else ({}, set(), False)

    if args.privacy == "scheduled":
        slot_plan = compute_next_schedule_slots(
            registry,
            len(batch),
            immediate_first=True,
            live_chess_counts=live_counts,
            live_occupied_utc=live_occ,
            live_recent=live_recent,
        )
    else:
        slot_plan = [(args.privacy, None) for _ in batch]

    print(f"[Priority Queue] {len(pending)} pending chess episode(s); batch={len(batch)} (max {MAX_CHESS_PER_DAY}/day):")
    for idx, ((prio, s_ord), ep_id, _) in enumerate(batch):
        priv_mode, pub_at = slot_plan[idx]
        when_lbl = f"SCHEDULED {pub_at}" if pub_at else f"IMMEDIATE {priv_mode.upper()}"
        print(f"  {idx+1:02d}. [prio={prio:02d} #{s_ord:02d}] {ep_id} -> {when_lbl}")

    if args.dry_run:
        print(f"[Dry-Run Verified] Active @influenzian OAuth clients ready={len(clients)}; pending Drive episodes={len(pending)}.")
        return

    # Zero-quota rolling-24h cap guard: skip burning 1600-unit videos().insert calls until >= 24h after earliest upload in last 24h window
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    cap_hit_s = registry.get("lastChannelCapHitAt")
    if cap_hit_s:
        try:
            cap_dt = datetime.datetime.fromisoformat(cap_hit_s.replace("Z", "+00:00"))
            # Re-try at most once every 3.5 hours after a cap hit unless rolling 24h window has elapsed
            if 0 <= (now_utc - cap_dt).total_seconds() < 3.5 * 3600:
                print(
                    f"[Rolling-24h Cap Cooldown] Channel hit YouTube's 10-video/24h upload limit at {cap_hit_s}; "
                    f"preserving OAuth quota until slots unlock."
                )
                return
        except Exception:
            pass

    if not clients:
        print("[Notice] No valid @influenzian OAuth client available right now (quota resets 08:00 UTC / 13:30 IST); episodes remain staged & ready.")
        return

    uploaded_count = 0
    client_idx = 0

    for idx, (_, ep_id, ep_dir) in enumerate(batch):
        if not use_local and not ensure_episode_media(args.drive_remote, ep_id, ep_dir):
            print(f"[Skip] {ep_id} MP4 not yet on Drive.")
            continue
        priv_mode, pub_at = slot_plan[idx]
        while client_idx < len(clients):
            tname, yt = clients[client_idx]
            try:
                vid = publish_episode(yt, ep_dir, priv_mode, publish_at_utc=pub_at)
                entry = {
                    "youtubeVideoId": vid,
                    "url": f"https://youtu.be/{vid}",
                    "privacyStatus": "scheduled" if pub_at else priv_mode,
                    "channelId": EXPECTED_CHANNEL_ID,
                    "publishedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                }
                if pub_at:
                    entry["scheduledPublishAt"] = pub_at
                else:
                    # Immediately add newly public Chess episodes to canonical @influenzian Chess playlists
                    for pl_id, cond in (
                        (PLAYLIST_CHESS_MASTER, True),
                        (PLAYLIST_CHESS_WCH, any(k in ep_id for k in ("WCh2026", "Sindarov", "Gukesh"))),
                        (PLAYLIST_CHESS_MAGNUS, "Carlsen" in ep_id),
                    ):
                        if cond:
                            try:
                                yt.playlistItems().insert(
                                    part="snippet",
                                    body={"snippet": {"playlistId": pl_id, "resourceId": {"kind": "youtube#video", "videoId": vid}}},
                                ).execute()
                            except Exception:
                                pass
                registry["published"][ep_id] = entry
                reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
                uploaded_count += 1
                break
            except Exception as exc:
                msg = str(exc)
                if (
                    "quotaExceeded" in msg
                    or "uploadLimitExceeded" in msg
                    or "exceeded the number of videos" in msg
                    or "403" in msg
                    or "429" in msg
                ):
                    print(f"[Quota/Rate Notice on {tname}] {msg[:220]}")
                    if "exceeded the number of videos" in msg:
                        now_cap = datetime.datetime.now(datetime.timezone.utc)
                        cnt_24h = 0
                        for info in registry.get("published", {}).values():
                            ps = info.get("publishedAt")
                            if ps:
                                try:
                                    pdt = datetime.datetime.fromisoformat(ps.replace("Z", "+00:00"))
                                    if 0 <= (now_cap - pdt).total_seconds() < 24 * 3600 + 300:
                                        cnt_24h += 1
                                except Exception:
                                    pass
                        registry["lastChannelCapHitAt"] = now_cap.isoformat()
                        registry["lastChannelCapCount24h"] = max(cnt_24h, 1)
                        reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
                        print("[Channel Daily Cap Reached] Remaining episodes will auto-schedule on the next cycle.")
                        client_idx = len(clients)
                        break
                    client_idx += 1
                else:
                    raise
        if client_idx >= len(clients):
            print("[Quota Exhausted Today] Remaining episodes will auto-schedule at next quota reset (08:00 UTC / 13:30 IST).")
            break

    print(f"[Summary] Uploaded/Scheduled {uploaded_count} chess episode(s) in this run; total in YouTube pipeline={len(registry['published'])}.")


if __name__ == "__main__":
    main()

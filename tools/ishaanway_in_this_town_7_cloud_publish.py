#!/usr/bin/env python3
"""Cloud-safe idempotent GitHub Actions publisher for IshaanWay / ItzSkylo
'In This Town' 7 Indian Kids Videos (Ages 14 & Under).

Reads/writes persistent state at:
  gdrive:ishaanway/videos/in_this_town_7_state.json

Publishes Ep 01 immediately (public), and schedules Ep 02-07 one per day
at 5:00 PM IST (11:30 UTC). Stops cleanly (exit 0) if YouTube returns
uploadLimitExceeded so the next 6-hour cron run resumes automatically.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

EXPECTED_CHANNEL_ID = "UCKU60LJk_6MO_ncoYogY5Ug"
SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

TOKEN_PATH = Path(os.environ.get("ISHAANWAY_TOKEN_FILE", "/tmp/token_isaanway.json"))
RCLONE_CONF = Path(os.environ.get("RCLONE_CONF_FILE", "/tmp/rclone.conf"))
STATE_REMOTE = "gdrive:ishaanway/videos/in_this_town_7_state.json"
STAGE = Path("/tmp/ishaan_gh_pub")

EPISODES = [
    {
        "num": 1,
        "remote": "gdrive:ishaanway/videos/ep01_talking_schoolbag_final.mp4",
        "file": "ep01_talking_schoolbag_final.mp4",
        "target_date": None,  # Publish immediately when allowed
        "title": "In This Town, Your Schoolbag Snitches On You! 🎒😂 #shorts #roblox",
        "description": (
            "In this town, there is only one rule at school: never lie to your teacher about homework! 🎒\n\n"
            "The second someone makes up an excuse, their schoolbag zips itself open and shouts the truth in front of the whole class!\n\n"
            "What's the FIRST thing your schoolbag would snitch on you for? Drop it in the comments! 👇\n\n"
            "#shorts #inthistown #roblox #animation #india #school #funny #storytime"
        ),
        "tags": ["in this town", "talking schoolbag", "roblox stories", "indian school", "animation shorts", "funny shorts", "itzskylo", "ishaanway", "shorts"],
    },
    {
        "num": 2,
        "remote": "gdrive:ishaanway/videos/ep02_uncles_balcony_rule_final.mp4",
        "file": "ep02_uncles_balcony_rule_final.mp4",
        "target_date": "2026-12-31",
        "title": "In This Town, Never Hit The Cricket Ball Into Uncle's Balcony! 🏏🔥 #shorts",
        "description": (
            "In this town, there is only one rule in gully cricket: never hit the ball into Uncle's balcony! 🏏\n\n"
            "Every ball that flies past his rusty green grill disappears forever — and you have to ring his doorbell alone!\n\n"
            "Would you have swung for the six or tapped a safe single? Comment below! 👇\n\n"
            "#shorts #inthistown #cricket #gullycricket #india #animation #storytime #roblox"
        ),
        "tags": ["in this town", "gully cricket", "uncles balcony", "cricket shorts", "indian kids", "roblox stories", "animation shorts", "itzskylo", "shorts"],
    },
    {
        "num": 3,
        "remote": "gdrive:ishaanway/videos/ep03_power_cut_glow_tag_final.mp4",
        "file": "ep03_power_cut_glow_tag_final.mp4",
        "target_date": "2027-01-01",
        "title": "In This Town, Power Cuts Start A 10-Second Game! 🔦⚡ #shorts",
        "description": (
            "In this town, the moment summer power cuts out, the whole colony starts a giant game of Glow Tag! 🔦\n\n"
            "Hit a torch in 10 seconds before the tickle-shadows tag your shoes!\n\n"
            "Who always finds the torch FIRST in your house? Comment below! 👇\n\n"
            "#shorts #inthistown #powercut #india #animation #funny #roblox #storytime"
        ),
        "tags": ["in this town", "power cut game", "glow tag", "indian kids", "roblox stories", "animation shorts", "funny shorts", "itzskylo", "shorts"],
    },
    {
        "num": 4,
        "remote": "gdrive:ishaanway/videos/ep04_tiffin_loot_swap_final.mp4",
        "file": "ep04_tiffin_loot_swap_final.mp4",
        "target_date": "2027-01-02",
        "title": "In This Town, Everyone Swaps Steel Tiffin Boxes! 🍱✨ #shorts",
        "description": (
            "In this town, nobody is allowed to eat their own tiffin box at lunch! 🍱\n\n"
            "Right when the bell rings, every steel box swaps across the classroom like a mystery loot crate!\n\n"
            "What's your #1 DREAM tiffin box reveal? Drop it below! 👇\n\n"
            "#shorts #inthistown #tiffin #schoollunch #india #animation #wholesome #roblox"
        ),
        "tags": ["in this town", "tiffin box swap", "indian school lunch", "wholesome shorts", "roblox stories", "animation shorts", "itzskylo", "shorts"],
    },
    {
        "num": 5,
        "remote": "gdrive:ishaanway/videos/ep05_monsoon_puddles_final.mp4",
        "file": "ep05_monsoon_puddles_final.mp4",
        "target_date": "2027-01-03",
        "title": "In This Town, Monsoon Puddles Rewind Your Mistakes! 🌧️🌀 #shorts",
        "description": (
            "In this town, never jump in a puddle during the very first monsoon! 🌧️\n\n"
            "Rainwater here works like a glowing rewind portal back to your last silly mistake!\n\n"
            "Which tiny goof from this week would you rewind? 👇\n\n"
            "#shorts #inthistown #monsoon #rain #india #fantasy #animation #roblox"
        ),
        "tags": ["in this town", "monsoon puddles", "indian monsoon", "time travel shorts", "roblox stories", "animation shorts", "itzskylo", "shorts"],
    },
    {
        "num": 6,
        "remote": "gdrive:ishaanway/videos/ep06_magic_kulfi_cart_final.mp4",
        "file": "ep06_magic_kulfi_cart_final.mp4",
        "target_date": "2027-01-04",
        "title": "In This Town, You MUST Hop On One Foot For Kulfi! 🍦🔔 #shorts",
        "description": (
            "In this town, put both feet down when the kulfi cart rings its bell, and it zooms away! 🍦\n\n"
            "Every sunset looks like the funniest hopping Olympics in India!\n\n"
            "Pick ONE forever: Mango 🥭, Rose 🌹, or Pista Kulfi? 👇\n\n"
            "#shorts #inthistown #kulfi #india #animation #funny #wholesome #roblox"
        ),
        "tags": ["in this town", "magic kulfi cart", "indian street food", "funny shorts", "roblox stories", "animation shorts", "itzskylo", "shorts"],
    },
    {
        "num": 7,
        "remote": "gdrive:ishaanway/videos/ep07_wedding_sweet_gate_final.mp4",
        "file": "ep07_wedding_sweet_gate_final.mp4",
        "target_date": "2027-01-05",
        "title": "In This Town, The Wedding Gate Locks Without Gulab Jamun! 🍯🎉 #shorts",
        "description": (
            "In this town, if you try leaving a wedding without eating dessert, the marigold gate literally locks! 🍯\n\n"
            "Survive the balloon DJ floor and confetti cannon to unlock the sweet counter!\n\n"
            "What's your #1 MUST-EAT snack at an Indian wedding? 👇\n\n"
            "#shorts #inthistown #indianwedding #gulabjamun #india #animation #funny #roblox"
        ),
        "tags": ["in this town", "wedding sweet gate", "gulab jamun", "indian wedding", "funny shorts", "roblox stories", "animation shorts", "itzskylo", "shorts"],
    },
]


def rclone(*args, check=True):
    return subprocess.run(["rclone", "--config", str(RCLONE_CONF), *args], check=check, text=True, capture_output=True)


def load_state(local_state: Path) -> list:
    r = rclone("copyto", STATE_REMOTE, str(local_state), check=False)
    if r.returncode == 0 and local_state.exists():
        return json.loads(local_state.read_text(encoding="utf-8"))
    return []


def save_state(local_state: Path, state: list):
    local_state.write_text(json.dumps(state, indent=2), encoding="utf-8")
    rclone("copyto", str(local_state), STATE_REMOTE, "--drive-use-trash=false")


def next_publish_iso(target_date: str | None, taken_dates: set[str]) -> str | None:
    if not target_date:
        return None
    now = dt.datetime.now(dt.timezone.utc)
    candidate = dt.datetime.fromisoformat(f"{target_date}T11:30:00+00:00")
    while candidate <= now + dt.timedelta(minutes=20) or candidate.strftime("%Y-%m-%d") in taken_dates:
        candidate += dt.timedelta(days=1)
    taken_dates.add(candidate.strftime("%Y-%m-%d"))
    return candidate.strftime("%Y-%m-%dT11:30:00Z")


def get_creds() -> Credentials:
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    assert creds.valid, "ISHAANWAY_OAUTH_TOKEN is invalid"
    return creds


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    local_state = STAGE / "state.json"
    try:
        state = load_state(local_state)
        done_nums = {int(x["num"]) for x in state}
        if len(done_nums) >= len(EPISODES):
            print("ALL_7_EPISODES_ALREADY_PUBLISHED_OR_SCHEDULED", flush=True)
            return

        taken_dates = {
            x["publish_at"][:10] for x in state if x.get("publish_at")
        }

        yt = build("youtube", "v3", credentials=get_creds())
        item = yt.channels().list(part="snippet", mine=True).execute()["items"][0]
        cid, cname, handle = item["id"], item["snippet"]["title"], item["snippet"].get("customUrl", "")
        print(f"Authorized: {cname} ({handle}) [{cid}]", flush=True)
        if cid != EXPECTED_CHANNEL_ID:
            raise RuntimeError(f"Channel mismatch: expected {EXPECTED_CHANNEL_ID}, got {cid}")

        for ep in EPISODES:
            if ep["num"] in done_nums:
                print(f"SKIP Ep {ep['num']:02d} (already uploaded)", flush=True)
                continue

            pub_iso = next_publish_iso(ep["target_date"], taken_dates)
            local_mp4 = STAGE / ep["file"]
            print(f"[Ep {ep['num']:02d}] Pulling {ep['file']}...", flush=True)
            rclone("copyto", ep["remote"], str(local_mp4))

            status_obj = {"selfDeclaredMadeForKids": False}
            if pub_iso:
                status_obj["privacyStatus"] = "private"
                status_obj["publishAt"] = pub_iso
            else:
                status_obj["privacyStatus"] = "public"

            body = {
                "snippet": {
                    "title": ep["title"],
                    "description": ep["description"],
                    "tags": ep["tags"],
                    "categoryId": "24",
                    "defaultLanguage": "en",
                    "defaultAudioLanguage": "en",
                },
                "status": status_obj,
            }
            media = MediaFileUpload(str(local_mp4), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024)
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            try:
                resp = None
                while resp is None:
                    _, resp = req.next_chunk()
                vid = resp["id"]
                url = f"https://www.youtube.com/shorts/{vid}"
                mode = f"SCHEDULED {pub_iso}" if pub_iso else "PUBLIC NOW"
                print(f"  OK [{mode}]: {url}", flush=True)
                state.append({
                    "num": ep["num"],
                    "title": ep["title"],
                    "video_id": vid,
                    "url": url,
                    "publish_at": pub_iso,
                    "mode": mode,
                    "uploaded_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                })
                save_state(local_state, state)
            except HttpError as e:
                err_txt = str(e)
                print(f"  WAIT Ep {ep['num']:02d}: {err_txt}", flush=True)
                if "uploadLimitExceeded" in err_txt:
                    print("UPLOAD_LIMIT_EXCEEDED — will retry on next scheduled run.", flush=True)
                    return
                raise
            finally:
                local_mp4.unlink(missing_ok=True)
    finally:
        shutil.rmtree(STAGE, ignore_errors=True)


if __name__ == "__main__":
    main()

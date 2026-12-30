#!/usr/bin/env python3
"""Cloud-to-YouTube LIVE publisher for Abirami Anthathi Pure-Deity 1080p30 Masters (@guru-kula-desam)."""
import argparse
import os
import subprocess
import time
from pathlib import Path

EXPECTED_CHANNEL = "UCPqB1A_WzpLJec6q69BOO3Q"
FORBIDDEN = ["divine music", "divine tamil music", "தெய்வீக இசை", "தெய்வீகஇசை", "தெய்வீகத் தமிழ் இசை"]


def assert_clean(s: str, label: str):
    low = s.lower()
    for b in FORBIDDEN:
        assert b.lower() not in low, f"BANNED PHRASE '{b}' found in {label}!"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["Version1", "Version2"])
    ap.add_argument("--token-file", required=True)
    args = ap.parse_args()
    ver = args.version

    remote = "gdrive"
    gdrive_root = f"{remote}:GuruKulaDesam/Assets/Devotional_Abhirami_Anthadhi"
    mp4_name = f"Abirami_Anthathi_100_Stanzas_{ver}_PureDeity_1080p_Master.mp4"
    mp4_path = Path(f"/tmp/{mp4_name}")
    thumb_path = Path("/tmp/Abirami_Anthathi_Thumbnail_v2.jpg")

    print(f"[{ver}] Pulling {mp4_name} + thumbnail from Drive...", flush=True)
    subprocess.run(["rclone", "copyto", f"{gdrive_root}/{mp4_name}", str(mp4_path)], check=True)
    subprocess.run(["rclone", "copyto", f"{gdrive_root}/Abirami_Anthathi_Thumbnail_v2.jpg", str(thumb_path)], check=True)
    print(f"[{ver}] Ready: {mp4_path.stat().st_size/1e9:.2f} GB", flush=True)

    if ver == "Version1":
        title = "அபிராமி அந்தாதி — முழு 100 பாடல்கள் (ஆண் குரல்) | Abirami Anthathi 100 Stanzas (Male Voice)"
        voice_ta = "ஆண் குரல் (Male Voice)"
        voice_en = "Male Voice"
    else:
        title = "அபிராமி அந்தாதி — முழு 100 பாடல்கள் (பெண் குரல்) | Abirami Anthathi 100 Stanzas (Female Voice)"
        voice_ta = "பெண் குரல் (Female Voice)"
        voice_en = "Female Voice"

    description = f"""அபிராமி பட்டர் அருளிய அபிராமி அந்தாதி — காப்பு மற்றும் முழு 100 பாடல்கள் ({voice_ta})

திருக்குடந்தை / திருக்கடையூர் ஸ்ரீ அபிராமி அம்மன் திருவருளைப் போற்றும் அபிராமி அந்தாதியின் முழுமையான 100 பாடல்கள், ஒவ்வொரு பாடலும் தெளிவான தமிழ் வரிகளுடன் (ஒரு பாடல் முழுவதும் ஒரே திரையில்), அமைதியான திருக்கடையூர் அபிராமி அம்மன் திருக்காட்சிகளுடன் வழங்கப்பட்டுள்ளது.

Complete 100 Stanzas (+ Kaappu) of Sri Abirami Anthathi composed by Abirami Bhattar — {voice_en} edition, featuring continuous Thirukkadaiyur Sri Abirami Amman sanctum darshan with full 4-line Tamil stanza lyrics synchronized to the vocals.

குரு குல தேசம் | Guru Kula Desam (@guru-kula-desam)
https://gurukuladesam.org

#AbiramiAnthathi #அபிராமிஅந்தாதி #AbiramiAmman #Thirukkadaiyur #TamilDevotional #AmmanSongs #GuruKulaDesam #100Stanzas"""

    tags = [
        "அபிராமி அந்தாதி", "Abirami Anthathi", "Abirami Anthathi 100 songs",
        "Abirami Amman", "Thirukkadaiyur", "அபிராமி அம்மன்", "திருக்கடையூர்",
        "Abirami Bhattar", "Tamil devotional", "Amman songs Tamil",
        "Guru Kula Desam", "குரு குல தேசம்", "Full Abirami Anthathi",
        voice_en,
    ]
    assert_clean(title, "title")
    assert_clean(description, "description")
    for t in tags:
        assert_clean(t, "tag")

    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError

    creds = Credentials.from_authorized_user_file(args.token_file)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds)

    ch = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
    assert ch and ch[0]["id"] == EXPECTED_CHANNEL, f"Channel mismatch: {ch}"
    print(f"[{ver}] Authenticated channel: {ch[0]['snippet']['title']} ({ch[0]['id']})", flush=True)

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags[:20],
            "categoryId": "10",
            "defaultLanguage": "ta",
            "defaultAudioLanguage": "ta",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }

    print(f"[{ver}] Uploading LIVE (PUBLIC): {title}", flush=True)
    media = MediaFileUpload(str(mp4_path), chunksize=32 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    last_pct = -1
    retries = 0
    while resp is None:
        try:
            status, resp = req.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                if pct >= last_pct + 10 or pct == 100:
                    print(f"  [{ver}] Upload: {pct}%", flush=True)
                    last_pct = pct
            retries = 0
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504):
                retries += 1
                if retries > 8:
                    raise
                time.sleep(min(60, 2 ** retries))
            else:
                raise

    vid_id = resp["id"]
    print(f"[{ver}] LIVE_YT_ID={vid_id}", flush=True)
    print(f"[{ver}] LIVE_YT_URL=https://youtu.be/{vid_id}", flush=True)

    # Set v2 Movie-Poster Thumbnail
    if thumb_path.exists():
        yt.thumbnails().set(
            videoId=vid_id,
            media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg"),
        ).execute()
        print(f"[{ver}] THUMBNAIL_SET=OK", flush=True)

    # Cleanup local temp files on runner
    mp4_path.unlink(missing_ok=True)
    thumb_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

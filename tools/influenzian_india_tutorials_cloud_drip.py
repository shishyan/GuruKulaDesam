#!/usr/bin/env python3
"""
Cloud-Autonomous Rolling-24h Drip Publisher for @influenzian (`UCcJFqC7z0f-ARNcJadKiKpQ`)
Top 50 India Essential Tutorials (`gdrive:Influenzian/India_Top_50_Tutorials/`).

Features:
  - Tracks published tutorials in `production/influenzian_india_tutorials_registry.json`
    (pre-seeded with TUT01–TUT10 already live on @influenzian) AND syncs `delivery_state.json` on Drive.
  - Pulls only the next unpublished tutorial(s) on-demand via `rclone` from
    `gdrive:Influenzian/India_Top_50_Tutorials/Batch_01..05/<EP_ID>/` so GitHub runners stay fast & lean.
  - Rotates cleanly across all 4 `@influenzian` OAuth project tokens (`tokens_influenzian/token_*.json`),
    stopping gracefully on YouTube's per-channel rolling 24h cap (`uploadLimitExceeded` / `exceeded the number of videos`).
  - Strict `assert_zero_cta` verification across all titles, chapter timestamps, and `.gov.in` descriptions.
"""
from __future__ import annotations

import argparse
import datetime
import json
import subprocess
from pathlib import Path

TARGET_CHANNEL_ID = "UCcJFqC7z0f-ARNcJadKiKpQ"

BANNED_CTA = (
    "subscribe",
    "hit the bell",
    "click the bell",
    "notification bell",
    "smash that like",
    "drop a like",
    "like and share",
    "leave a comment",
    "comment below",
    "follow for more",
    "follow us",
)


def assert_zero_cta(text: str, ctx: str) -> None:
    low = (text or "").lower()
    for p in BANNED_CTA:
        if p in low:
            raise ValueError(f"STRICT ZERO-CTA VIOLATION in {ctx}: '{p}'")


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def clean_yt_text(s: str) -> str:
    return (
        (s or "")
        .replace("`", "")
        .replace("*", "")
        .replace("->", "→")
        .replace(">=", "at least ")
        .replace("<=", "up to ")
        .replace("<", "(")
        .replace(">", ")")
    )


def load_valid_clients(cred_dir: Path) -> list[tuple[str, object]]:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    candidates: list[Path] = []
    sub = cred_dir / "tokens_influenzian"
    if sub.is_dir():
        candidates.extend(sorted(sub.glob("*.json")))
    primary = cred_dir / "token_influenzian.json"
    if primary.exists():
        candidates.append(primary)

    clients: list[tuple[str, object]] = []
    seen_tokens: set[str] = set()
    for tp in candidates:
        try:
            raw = json.loads(tp.read_text(encoding="utf-8"))
            rt = raw.get("refresh_token", tp.name)
            if rt in seen_tokens:
                continue
            creds = Credentials.from_authorized_user_file(str(tp))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tp.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds)
            items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if items and items[0]["id"] == TARGET_CHANNEL_ID:
                seen_tokens.add(rt)
                clients.append((tp.name, yt))
                print(f"[OAuth Ready] Influenzian ({TARGET_CHANNEL_ID}) via {tp.name}")
        except Exception as exc:
            print(f"[OAuth Skip] {tp.name}: {str(exc)[:140]}")
    return clients


def upload_with_rotation(
    clients: list[tuple[str, object]],
    mp4_path: Path,
    thumb_path: Path | None,
    title: str,
    description: str,
    tags: list[str],
    privacy: str,
) -> tuple[str | None, str]:
    from googleapiclient.http import MediaFileUpload

    title = clean_yt_text(title)[:100]
    description = clean_yt_text(description)[:4900]
    assert_zero_cta(title, "title")
    assert_zero_cta(description, "description")

    last_err = "no_valid_oauth_clients"
    for idx, (tname, yt) in enumerate(list(clients)):
        try:
            body = {
                "snippet": {
                    "title": title,
                    "description": description,
                    "tags": tags,
                    "categoryId": "27",
                },
                "status": {
                    "privacyStatus": privacy,
                    "selfDeclaredMadeForKids": False,
                },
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
            if thumb_path and thumb_path.exists() and thumb_path.stat().st_size < 2 * 1024 * 1024:
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_path))).execute()
                except Exception as th_exc:
                    print(f"  [Thumbnail Notice] {vid} live; custom thumbnail skipped: {str(th_exc)[:120]}")
            print(f"  [Published -> @influenzian ({privacy})] {mp4_path.stem} -> https://youtu.be/{vid} (via {tname})")
            return vid, "ok"
        except Exception as exc:
            err_s = str(exc)
            last_err = err_s
            if "uploadLimitExceeded" in err_s or "exceeded the number of videos" in err_s:
                return None, "uploadLimitExceeded"
            if "quotaExceeded" in err_s or "Video Uploads per day" in err_s:
                print(f"  [Quota Rotate] {tname} project quota exhausted; rotating to next project...")
                continue
    return None, last_err


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--drive-remote", default="gdrive:Influenzian/India_Top_50_Tutorials")
    ap.add_argument("--cred-dir", default="data/credentials")
    ap.add_argument("--registry", default="production/influenzian_india_tutorials_registry.json")
    ap.add_argument("--chess-registry", default="production/influenzian_chess_published_registry.json")
    ap.add_argument("--chess-remote", default="gdrive:Influenzian/DailyQueue/CHESS")
    ap.add_argument("--max-uploads", type=int, default=6)
    ap.add_argument("--privacy", choices=["public", "unlisted"], default="public")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    reg_path = Path(args.registry)
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {"channelId": TARGET_CHANNEL_ID, "published": {}}

    # Yield rolling-24h YouTube upload slots whenever Chess episodes are pending on Drive!
    chess_reg_p = Path(args.chess_registry)
    if chess_reg_p.exists() and not args.dry_run:
        chess_pub = set(json.loads(chess_reg_p.read_text(encoding="utf-8")).get("published", {}).keys())
        cres = subprocess.run(["rclone", "lsf", args.chess_remote, "--dirs-only"], capture_output=True, text=True)
        if cres.returncode == 0:
            unpub_chess = [ln.strip().rstrip("/") for ln in cres.stdout.splitlines() if ln.strip() and ln.strip().rstrip("/") not in chess_pub]
            if unpub_chess:
                print(f"[Chess Priority Yield] {len(unpub_chess)} Chess episode(s) pending on Drive — yielding rolling-24h upload slots to Chess first!")
                return

    work_dir = Path("/tmp/influenzian_india_drip")
    work_dir.mkdir(parents=True, exist_ok=True)
    state_local = work_dir / "delivery_state.json"

    res = subprocess.run(
        ["rclone", "copyto", f"{args.drive_remote}/delivery_state.json", str(state_local)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or not state_local.exists():
        print(f"[Drive Notice] Could not fetch {args.drive_remote}/delivery_state.json: {res.stderr.strip()}")
        return

    st = json.loads(state_local.read_text(encoding="utf-8"))
    # Merge any already-live URLs from delivery_state.json into registry
    for bkey, bval in sorted(st.get("batches", {}).items()):
        for rec in bval.get("tutorials", []):
            yt_url = str(rec.get("youtubeUrl", ""))
            ep_id = rec["episodeId"]
            if yt_url.startswith("https://youtu.be/") and ep_id not in reg["published"]:
                vid = yt_url.rsplit("/", 1)[-1].strip()
                reg["published"][ep_id] = {
                    "tutorialNumber": rec["tutorialNumber"],
                    "youtubeVideoId": vid,
                    "url": yt_url,
                    "title": rec.get("title", ""),
                }
    reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    pending_items: list[tuple[int, str, dict]] = []
    for bkey in sorted(st.get("batches", {}).keys()):
        bnum = int(bkey.split("_")[1])
        for rec in st["batches"][bkey].get("tutorials", []):
            ep_id = rec["episodeId"]
            if ep_id not in reg["published"] and not str(rec.get("youtubeUrl", "")).startswith("https://youtu.be/"):
                pending_items.append((bnum, bkey, rec))

    if not pending_items:
        print("[India Top 50 Tutorials] All 50/50 tutorials are LIVE on @influenzian!")
        return

    print(f"[India Top 50 Tutorials] {len(reg['published'])}/50 live, {len(pending_items)} pending; attempting up to {args.max_uploads}...")
    clients = load_valid_clients(Path(args.cred_dir))
    if args.dry_run:
        for bnum, _, rec in pending_items[: args.max_uploads]:
            print(f"  [Dry-Run Next] Batch_{bnum:02d} · #{rec['tutorialNumber']:02d} {rec['episodeId']} — {rec['title']}")
        return

    if not clients:
        print("[India Top 50 Tutorials] No valid @influenzian OAuth clients available.")
        return

    uploaded_count = 0
    for bnum, bkey, rec in pending_items:
        if uploaded_count >= args.max_uploads:
            break
        ep_id = rec["episodeId"]
        tnum = int(rec["tutorialNumber"])
        ep_local = work_dir / ep_id
        ep_local.mkdir(parents=True, exist_ok=True)

        remote_ep = f"{args.drive_remote}/Batch_{bnum:02d}/{ep_id}"
        subprocess.run(["rclone", "copyto", f"{remote_ep}/manifest.json", str(ep_local / "manifest.json")], check=False)
        subprocess.run(["rclone", "copyto", f"{remote_ep}/{ep_id}_1080p.mp4", str(ep_local / f"{ep_id}_1080p.mp4")], check=False)
        thumb_local = ep_local / f"tut_{tnum:02d}.jpg"
        subprocess.run(["rclone", "copyto", f"{args.drive_remote}/Thumbnails_All_50/tut_{tnum:02d}.jpg", str(thumb_local)], check=False)

        mf_p = ep_local / "manifest.json"
        mp4_p = ep_local / f"{ep_id}_1080p.mp4"
        if not (mf_p.exists() and mp4_p.exists()):
            print(f"  [Skip] Missing manifest or MP4 on Drive for {remote_ep}")
            continue

        mf = json.loads(mf_p.read_text(encoding="utf-8"))
        chapters = "\n".join(
            f"{fmt_mmss(b.get('startSec', 0))} Step {b['stepIndex']}: {b['stepTitle']}"
            for b in mf.get("beats", [])
        )
        desc = (
            f"{mf['title']} — Step-by-Step Practical Operating Manual (Official Portal: https://{mf['portalPrimary']}).\n\n"
            f"Chapters:\n{chapters}\n\n"
            f"Official Portal Referenced: https://{mf['portalPrimary']}\n\n"
            "#DigitalIndia #IndiaTutorials #PersonalFinanceIndia #HowToIndia #CitizenGuide #PracticalSkills"
        )
        tags = [
            "india tutorial",
            "digital india",
            mf["portalPrimary"],
            "how to india",
            "step by step guide",
            "operating manual",
        ]

        vid, status = upload_with_rotation(
            clients=clients,
            mp4_path=mp4_p,
            thumb_path=thumb_local if thumb_local.exists() else None,
            title=mf["title"],
            description=desc,
            tags=tags,
            privacy=args.privacy,
        )
        # Clean downloaded MP4 immediately to keep runner disk tiny
        mp4_p.unlink(missing_ok=True)

        if vid:
            yt_url = f"https://youtu.be/{vid}"
            rec["youtubeUrl"] = yt_url
            reg["published"][ep_id] = {
                "tutorialNumber": tnum,
                "youtubeVideoId": vid,
                "url": yt_url,
                "title": mf["title"],
                "publishedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            uploaded_count += 1
            reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            state_local.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        elif status == "uploadLimitExceeded":
            print(f"[Rolling 24h Cap] YouTube channel upload cap reached at Tutorial #{tnum:02d} (uploaded {uploaded_count} this pass).")
            break
        else:
            print(f"[Upload Halted] Status at Tutorial #{tnum:02d}: {status[:180]}")
            break

    if uploaded_count > 0:
        subprocess.run(["rclone", "copyto", str(state_local), f"{args.drive_remote}/delivery_state.json"], check=False)
    print(f"[Done] Uploaded {uploaded_count} tutorial(s) this pass; total live={len(reg['published'])}/50.")


if __name__ == "__main__":
    main()

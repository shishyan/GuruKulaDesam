#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
100% Cloud-Autonomous Unlisted Shorts Drip Uploader for
`குரு குல தேசம் (தமிழ் வேதக் கல்விக் கழகம்)` (`UCa__K3o4A0K-dkypxsrWcCg`).

Reads `shorts_build_manifest.json` + `unlisted_shorts_receipts.json` + rendered
`GKD_Tamil_Curriculum_Short_XX.mp4` directly from Google Drive
(`gdrive:GuruKulaDesam/Regional_Channels/Tamil_Curriculum_30_Shorts_Unlisted/`)
with ZERO dependency on any local PC!
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gdrive_cloud_lock import acquire_drive_execution_lease, rclone_read_json, rclone_write_json  # noqa: E402

CHANNEL_ID = "UCa__K3o4A0K-dkypxsrWcCg"
DRIVE_ROOT = "gdrive:GuruKulaDesam/Regional_Channels/Tamil_Curriculum_30_Shorts_Unlisted"
DRIVE_MANIFEST = f"{DRIVE_ROOT}/shorts_build_manifest.json"
DRIVE_RECEIPTS = f"{DRIVE_ROOT}/unlisted_shorts_receipts.json"

FORBIDDEN_CTA = (
    "subscribe",
    "smash that like",
    "hit the bell",
    "leave a comment",
    "சப்ஸ்கிரைப்",
)


def assert_zero_cta(text: str, ctx: str) -> None:
    low = (text or "").lower()
    for kw in FORBIDDEN_CTA:
        if kw in low:
            raise AssertionError(f"Zero-CTA violation in {ctx}: {kw!r}")


def get_oauth_clients(cred_dir: Path) -> list[tuple[str, Any]]:
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        return []

    clients: list[tuple[str, Any]] = []
    for p in sorted(cred_dir.glob("token_gkd_vedic_school*.json")):
        try:
            creds = Credentials.from_authorized_user_file(str(p))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                p.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if items and items[0]["id"] == CHANNEL_ID:
                clients.append((p.name, yt))
                print(f"[OAuth Active] {items[0]['snippet']['title']} ({CHANNEL_ID}) via {p.name}", flush=True)
        except Exception as exc:
            print(f"[OAuth Skip] {p.name}: {exc}", flush=True)
    return clients


def upload_unlisted_playwright_cloud(
    storage_state_path: Path,
    video_path: Path,
    job: dict[str, Any],
) -> tuple[str, str]:
    from playwright.sync_api import sync_playwright

    if not storage_state_path.exists():
        return "", "missing_storage_state"

    with sync_playwright() as p:
        launch_kw: dict[str, Any] = {
            "headless": True,
            "args": ["--disable-blink-features=AutomationControlled", "--disable-dev-shm-usage", "--mute-audio"],
        }
        if os.path.exists("/opt/google/chrome/google-chrome") and not os.environ.get("GITHUB_ACTIONS"):
            launch_kw["executable_path"] = "/opt/google/chrome/google-chrome"

        browser = p.chromium.launch(**launch_kw)
        ctx = browser.new_context(
            storage_state=str(storage_state_path),
            viewport={"width": 1600, "height": 1000},
            timezone_id="Asia/Kolkata",
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        )
        page = ctx.new_page()
        try:
            studio_url = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
            page.goto(studio_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)
            if "accounts.google.com" in page.url or "ServiceLogin" in page.url:
                return "", "cookie_expired"
            if CHANNEL_ID not in page.url:
                return "", f"wrong_channel:{page.url}"

            page.locator("#upload-icon, ytcp-button#upload-button, #create-icon").first.click()
            page.wait_for_timeout(1500)
            up_item = page.locator("#text-item-0, tp-yt-paper-item:has-text('Upload videos')").first
            if up_item.count() > 0 and up_item.is_visible():
                up_item.click()
                page.wait_for_timeout(1800)

            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})

            def find_picker(node: dict[str, Any]) -> int | None:
                if node.get("nodeName") == "INPUT":
                    attrs = node.get("attributes", [])
                    amap = {attrs[i]: attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}
                    if amap.get("type") == "file":
                        return node.get("nodeId")
                for ch in node.get("children", []):
                    r = find_picker(ch)
                    if r:
                        return r
                for sr in node.get("shadowRoots", []):
                    r = find_picker(sr)
                    if r:
                        return r
                return None

            node_id = find_picker(doc["root"])
            if not node_id:
                return "", "error:no_upload_picker"

            cdp.send("DOM.setFileInputFiles", {"files": [str(video_path.resolve())], "nodeId": node_id})

            for _ in range(30):
                page.wait_for_timeout(2000)
                dlg_txt = page.locator("ytcp-uploads-dialog").inner_text() if page.locator("ytcp-uploads-dialog").count() else ""
                if "daily upload limit" in dlg_txt.lower():
                    return "", "daily_limit"
                tloc = page.locator("ytcp-video-title #textbox, #title-textarea #textbox")
                if tloc.count() > 0 and tloc.first.is_visible():
                    break
            else:
                return "", "error:details_timeout"

            page.wait_for_timeout(1200)
            video_id = ""
            for _ in range(25):
                hrefs = page.evaluate(
                    "() => Array.from(document.querySelectorAll('ytcp-uploads-dialog a, ytcp-video-info a, a.ytcp-video-info')).map(a => a.href).filter(h => h.includes('youtu.be/'))"
                )
                for h in hrefs:
                    m = re.search(r"youtu\.be/([A-Za-z0-9_-]{11})", h)
                    if m:
                        video_id = m.group(1)
                        break
                if video_id:
                    break
                page.wait_for_timeout(1500)

            tbox = page.locator("ytcp-video-title #textbox, #title-textarea #textbox").first
            tbox.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            tbox.fill(job["yt_title"][:98])
            page.wait_for_timeout(500)

            dbox = page.locator("ytcp-video-description #textbox, #description-textarea #textbox").first
            dbox.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            dbox.fill(job["yt_description"][:4900])
            page.wait_for_timeout(600)

            page.evaluate("() => { const r = document.querySelector(\"tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']\"); if (r) r.click(); }")
            page.wait_for_timeout(500)

            for _ in range(3):
                page.locator("#next-button").first.click()
                page.wait_for_timeout(1500)

            for wait_i in range(90):
                ptxt = page.evaluate("() => { const el = document.querySelector('ytcp-video-upload-progress'); return el ? (el.innerText || '').trim() : ''; }")
                if "Uploading " not in ptxt and (
                    "Checks complete" in ptxt or "No issues found" in ptxt or ("Processing" in ptxt and wait_i >= 3) or ("complete" in ptxt.lower() and wait_i >= 3)
                ):
                    break
                page.wait_for_timeout(2000)

            unlisted = page.locator("tp-yt-paper-radio-button[name='UNLISTED']").first
            unlisted.scroll_into_view_if_needed()
            unlisted.click()
            page.wait_for_timeout(800)
            assert unlisted.get_attribute("aria-checked") == "true", "Failed to select UNLISTED"

            page.locator("#done-button").first.click()
            page.wait_for_timeout(5000)
            return video_id, ("unlisted" if video_id else "unlisted_no_id")
        finally:
            browser.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-uploads", type=int, default=12)
    ap.add_argument("--cred-dir", default="data/credentials")
    ap.add_argument("--registry", default="production/gkd_vedic_school_unlisted_shorts_registry.json")
    ap.add_argument("--storage-state", default="/tmp/gkd_vedic_school_storage_state.json")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    reg_path = Path(args.registry)
    with acquire_drive_execution_lease(DRIVE_ROOT, "gkd-vedic-school-unlisted-shorts") as proceed:
        if not proceed:
            return

        manifest = rclone_read_json(DRIVE_MANIFEST)
        if not manifest or not manifest.get("jobs"):
            print(f"[Cloud Drip] Missing {DRIVE_MANIFEST}; exiting cleanly.")
            return

        drive_rec = rclone_read_json(DRIVE_RECEIPTS) or {}
        local_rec = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {}
        receipts = {**local_rec, **drive_rec}

        jobs = manifest["jobs"]
        pending = [j for j in jobs if str(j["index"]) not in receipts]
        if not pending:
            print(f"[Cloud Drip] All {len(jobs)}/{len(jobs)} Tamil Curriculum Shorts are already uploaded as Unlisted!")
            return

        print(f"[Cloud Drip] {len(receipts)}/{len(jobs)} uploaded; {len(pending)} pending.", flush=True)
        if args.dry_run:
            for j in pending[: args.max_uploads]:
                print(f"  [Dry-Run] Would upload #{j['index']:02d}: {j['out_mp4']}")
            return

        clients = get_oauth_clients(Path(args.cred_dir))
        st_path = Path(args.storage_state)
        uploaded_now = 0

        with tempfile.TemporaryDirectory(prefix="gkd_vedic_drip_") as tmp:
            tmp_dir = Path(tmp)
            for j in pending[: args.max_uploads]:
                idx = j["index"]
                assert_zero_cta(j["yt_title"] + "\n" + j["yt_description"], f"short_{idx:02d}")
                mp4_local = tmp_dir / j["out_mp4"]
                subprocess.run(["rclone", "copyto", f"{DRIVE_ROOT}/{j['out_mp4']}", str(mp4_local)], check=True)

                vid = ""
                status = ""
                for _, yt in clients:
                    try:
                        from googleapiclient.http import MediaFileUpload

                        req = yt.videos().insert(
                            part="snippet,status",
                            body={
                                "snippet": {
                                    "title": j["yt_title"][:98],
                                    "description": j["yt_description"][:4900],
                                    "tags": j.get("yt_tags", []),
                                    "categoryId": "27",
                                    "defaultLanguage": "ta",
                                    "defaultAudioLanguage": "ta",
                                },
                                "status": {
                                    "privacyStatus": "unlisted",
                                    "selfDeclaredMadeForKids": False,
                                    "containsSyntheticMedia": True,
                                },
                            },
                            media_body=MediaFileUpload(str(mp4_local), chunksize=8 * 1024 * 1024, resumable=True),
                        )
                        resp = None
                        while resp is None:
                            _, resp = req.next_chunk()
                        vid = resp["id"]
                        status = "unlisted"
                        break
                    except Exception as exc:
                        es = str(exc)
                        if "uploadLimitExceeded" in es or "exceeded the number of videos they may upload" in es:
                            print("[Rolling-24h Cap] OAuth uploadLimitExceeded; saving progress & exiting 0.", flush=True)
                            rclone_write_json(DRIVE_RECEIPTS, receipts)
                            reg_path.parent.mkdir(parents=True, exist_ok=True)
                            reg_path.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                            return
                        print(f"[OAuth Warn] {exc}", flush=True)

                if not vid and st_path.exists():
                    vid, status = upload_unlisted_playwright_cloud(st_path, mp4_local, j)
                    if status == "daily_limit":
                        print("[Rolling-24h Cap] Studio daily upload limit active; saving progress & exiting 0.", flush=True)
                        rclone_write_json(DRIVE_RECEIPTS, receipts)
                        reg_path.parent.mkdir(parents=True, exist_ok=True)
                        reg_path.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                        return

                if status.startswith("unlisted"):
                    receipts[str(idx)] = {
                        "index": idx,
                        "source_post_id": j["source_post_id"],
                        "video_id": vid,
                        "short_url": f"https://www.youtube.com/shorts/{vid}" if vid else "",
                        "visibility": "unlisted",
                        "title": j["yt_title"],
                        "uploaded_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    }
                    rclone_write_json(DRIVE_RECEIPTS, receipts)
                    reg_path.parent.mkdir(parents=True, exist_ok=True)
                    reg_path.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    uploaded_now += 1
                    print(f"[Uploaded #{idx:02d}/30] {receipts[str(idx)]['short_url'] or status}", flush=True)
                else:
                    print(f"[Defer #{idx:02d}] status={status}", flush=True)
                    break

        print(f"[Cloud Drip Done] Uploaded {uploaded_now} new Unlisted Shorts ({len(receipts)}/{len(jobs)} total).", flush=True)


if __name__ == "__main__":
    main()

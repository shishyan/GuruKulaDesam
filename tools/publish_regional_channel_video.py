#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Autonomous Multi-Series Publisher for `@gurukuladesh` (Hindi) & `@gurukuladesham` (Telugu)
==========================================================================================
Publishes or schedules rendered 1080p V4 master episodes to:
  - `@gurukuladesh`   (`UCcXkGJTnuIt6vvxLuHHnvSw`, Hindi `hi`)
  - `@gurukuladesham` (`UClZW0b1C8ff-ripxIkxmAkw`, Telugu `te`)

Dual Transport Strategy:
  1. Primary (Cloud + Local): YouTube Data API v3 OAuth (`token_gurukuladesh*.json` /
     `token_gurukuladesham*.json`), supporting future `publishAt` scheduling (`<= 2`
     temple episodes/day @ `07:00 AM` & `07:30 PM IST`, plus daily series slots),
     dedicated Playlist creation/insertion, custom v2 Movie-Poster Thumbnail upload,
     and live channel title deduplication.
  2. Automatic Local Workstation Fallback: When OAuth tokens for the new Brand Accounts
     have not been minted yet (or hit API upload quota), seamlessly falls back to local
     headless Chrome CDP (`http://127.0.0.1:9225`, `nagaraj957@gmail.com` Default profile)
     targeting `https://studio.youtube.com/channel/<CHANNEL_ID>?authuser=0` using raw
     `DOM.setFileInputFiles` for zero-overhead `>300 MB` master MP4 attachment + custom
     16:9 movie-poster thumbnail!
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
CDP_URL = os.environ.get("GKD_STUDIO_CDP_URL", "http://127.0.0.1:9225")

CHANNEL_SPECS = {
    "@gurukuladesh": {
        "key": "gurukuladesh",
        "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
        "lang": "hi",
        "tokens": [
            REPO_ROOT / "data" / "credentials" / "token_gurukuladesh.json",
            REPO_ROOT / "data" / "credentials" / "token_gurukuladesh_2.json",
            Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials/token_gurukuladesh.json"),
        ],
    },
    "@gurukuladesham": {
        "key": "gurukuladesham",
        "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
        "lang": "te",
        "tokens": [
            REPO_ROOT / "data" / "credentials" / "token_gurukuladesham.json",
            REPO_ROOT / "data" / "credentials" / "token_gurukuladesham_2.json",
            Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials/token_gurukuladesham.json"),
        ],
    },
}

FORBIDDEN_CTA_TOKENS = (
    "subscribe",
    "smash that like",
    "hit the bell",
    "leave a comment",
    "सब्स्क्राइब",
    "सब्सक्राइब",
    "बेल आइकन",
    "సబ్‌స్క్రైబ్",
    "సబ్స్క్రైబ్",
    "బెల్ ఐకాన్",
    "சப்ஸ்கிரைப்",
)


def assert_zero_cta(title: str, description: str, tags: list[str]) -> None:
    combined = f"{title}\n{description}\n{' '.join(tags)}".lower()
    for kw in FORBIDDEN_CTA_TOKENS:
        if kw.lower() in combined:
            raise AssertionError(f"Zero-CTA violation in YouTube metadata: found forbidden phrase {kw!r}")


def get_oauth_clients(channel_handle: str) -> list[tuple[str, Any]]:
    spec = CHANNEL_SPECS[channel_handle]
    expected_cid = spec["channel_id"]
    clients: list[tuple[str, Any]] = []
    seen_rt: set[str] = set()
    for p in spec["tokens"]:
        if not p.exists():
            continue
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            rt = raw.get("refresh_token", str(p))
            if rt in seen_rt:
                continue
            creds = Credentials.from_authorized_user_file(str(p))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                p.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if items and items[0]["id"] == expected_cid:
                seen_rt.add(rt)
                clients.append((p.name, yt))
                print(f"[OAuth] Verified {p.name} -> {items[0]['snippet']['title']} ({expected_cid})", flush=True)
        except Exception as exc:
            print(f"[OAuth Skip] {p.name}: {str(exc)[:140]}", flush=True)
    return clients


def fetch_existing_titles_oauth(yt: Any, channel_id: str) -> dict[str, str]:
    """Return {normalized_title_prefix: video_id} across recent uploads (public + private/scheduled)."""
    existing: dict[str, str] = {}
    try:
        ch = yt.channels().list(part="contentDetails", id=channel_id).execute().get("items", [])
        if not ch:
            return existing
        uploads_pl = ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        req = yt.playlistItems().list(part="snippet", playlistId=uploads_pl, maxResults=50)
        pages = 0
        while req is not None and pages < 4:
            resp = req.execute()
            for it in resp.get("items", []):
                sn = it.get("snippet", {})
                vid = (sn.get("resourceId") or {}).get("videoId", "")
                t = (sn.get("title") or "").strip()
                if vid and t:
                    existing[t] = vid
            req = yt.playlistItems().list_next(req, resp)
            pages += 1
    except Exception as exc:
        print(f"[Dedup Warn] Could not list uploads playlist: {exc}", flush=True)
    return existing


def ensure_playlist_oauth(yt: Any, playlist_title: str, description: str, lang: str) -> str | None:
    if not playlist_title:
        return None
    try:
        req = yt.playlists().list(part="snippet", mine=True, maxResults=50)
        while req is not None:
            resp = req.execute()
            for it in resp.get("items", []):
                if it["snippet"]["title"].strip() == playlist_title.strip():
                    return it["id"]
            req = yt.playlists().list_next(req, resp)
        created = yt.playlists().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": playlist_title.strip(),
                    "description": description.strip()[:450],
                    "defaultLanguage": lang,
                },
                "status": {"privacyStatus": "public"},
            },
        ).execute()
        print(f"[Playlist] Created {created['id']}: {playlist_title}", flush=True)
        return created["id"]
    except Exception as exc:
        print(f"[Playlist Warn] {exc}", flush=True)
        return None


def publish_via_oauth(
    clients: list[tuple[str, Any]],
    channel_handle: str,
    video_path: Path,
    thumb_path: Path,
    meta: dict[str, Any],
    publish_at_iso: str | None = None,
) -> dict[str, Any] | None:
    spec = CHANNEL_SPECS[channel_handle]
    lang = spec["lang"]
    title = meta["title"].strip()[:98]
    desc = meta["description"].strip()[:4900]
    tags = list(meta.get("tags") or [])

    for tname, yt in clients:
        try:
            existing = fetch_existing_titles_oauth(yt, spec["channel_id"])
            lead_key = title.split("|")[0].strip()
            for ex_t, ex_vid in existing.items():
                if ex_t == title or (lead_key and len(lead_key) >= 5 and ex_t.startswith(lead_key + " |")):
                    print(f"[Dedup] Already uploaded on {channel_handle}: {ex_vid} ({ex_t})", flush=True)
                    return {
                        "video_id": ex_vid,
                        "url": f"https://youtu.be/{ex_vid}",
                        "transport": f"oauth_dedup:{tname}",
                        "publish_at": publish_at_iso or "public_now",
                    }

            status_body: dict[str, Any] = {
                "selfDeclaredMadeForKids": False,
            }
            if publish_at_iso:
                status_body["privacyStatus"] = "private"
                status_body["publishAt"] = publish_at_iso
            else:
                status_body["privacyStatus"] = "public"

            body = {
                "snippet": {
                    "title": title,
                    "description": desc,
                    "tags": tags[:25],
                    "categoryId": str(meta.get("categoryId", "27")),
                    "defaultLanguage": lang,
                    "defaultAudioLanguage": lang,
                },
                "status": status_body,
            }
            media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True)
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = None
            while resp is None:
                st, resp = req.next_chunk()
                if st:
                    print(f"  [OAuth Upload {tname}] {int(st.progress() * 100)}%...", flush=True)
            vid = resp["id"]
            print(f"[OAuth Uploaded] {channel_handle} -> https://youtu.be/{vid} (status={status_body})", flush=True)

            if thumb_path.exists():
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg")).execute()
                    print(f"  [Thumbnail] Set {thumb_path.name} on {vid}", flush=True)
                except Exception as te:
                    print(f"  [Thumbnail Warn] {te}", flush=True)

            pl_id = ensure_playlist_oauth(yt, meta.get("playlist_title", ""), desc, lang)
            if pl_id:
                try:
                    yt.playlistItems().insert(
                        part="snippet",
                        body={
                            "snippet": {
                                "playlistId": pl_id,
                                "resourceId": {"kind": "youtube#video", "videoId": vid},
                            }
                        },
                    ).execute()
                    print(f"  [Playlist] Added {vid} -> {pl_id}", flush=True)
                except Exception as pe:
                    print(f"  [Playlist Add Warn] {pe}", flush=True)

            return {
                "video_id": vid,
                "url": f"https://youtu.be/{vid}",
                "transport": f"oauth:{tname}",
                "publish_at": publish_at_iso or "public_now",
                "playlist_id": pl_id,
            }
        except HttpError as he:
            err_s = str(he)
            if "quotaExceeded" in err_s or "uploadLimitExceeded" in err_s:
                print(f"[OAuth Quota/Limit on {tname}] {err_s[:180]}", flush=True)
                continue
            raise
    return None


def _click_by_text_or_id(page: Any, selectors: tuple[str, ...] = (), texts: tuple[str, ...] = ()) -> bool:
    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            for i in range(loc.count()):
                el = loc.nth(i)
                if el.is_visible():
                    el.click()
                    return True
    return bool(
        page.evaluate(
            """(texts) => {
            function walk(root) {
                const els = Array.from(root.querySelectorAll('*'));
                for (const el of els) {
                    if (el.shadowRoot) {
                        const r = walk(el.shadowRoot);
                        if (r) return r;
                    }
                    const tag = el.tagName;
                    if (tag === 'BUTTON' || tag === 'YTCP-BUTTON' || tag === 'TP-YT-PAPER-ITEM' || tag === 'TP-YT-PAPER-RADIO-BUTTON') {
                        const t = (el.innerText || '').trim();
                        const aria = (el.getAttribute('aria-label') || '').trim();
                        for (const target of texts) {
                            if (t === target || aria === target) {
                                const rect = el.getBoundingClientRect();
                                if (rect.width > 0 && rect.height > 0 && !el.hasAttribute('disabled')) {
                                    el.click();
                                    return true;
                                }
                            }
                        }
                    }
                }
                return false;
            }
            return walk(document.body);
        }""",
            list(texts),
        )
    )


def publish_via_local_cdp(
    channel_handle: str,
    video_path: Path,
    thumb_path: Path,
    meta: dict[str, Any],
    publish_at_iso: str | None = None,
) -> dict[str, Any]:
    import glob
    import shutil
    import socket
    import tempfile
    import urllib.request
    from playwright.sync_api import sync_playwright

    spec = CHANNEL_SPECS[channel_handle]
    cid = spec["channel_id"]
    studio_url = f"https://studio.youtube.com/channel/{cid}"
    safe_title = meta["title"].strip()[:98]
    description = meta["description"].strip()[:4900]
    # Keep total tag string cleanly under 420 chars (dropping whole tags from the end; never >500/500 with channel defaults)
    tag_list: list[str] = []
    tag_len = 0
    for _t in (meta.get("tags") or []):
        _ts = str(_t).strip()
        if not _ts:
            continue
        add_len = len(_ts) + (2 if tag_list else 0)
        if tag_len + add_len > 420:
            break
        tag_list.append(_ts)
        tag_len += add_len
    tags_csv = ", ".join(tag_list)

    # Clone active nagaraj957 headless Chrome profile into temporary directory (strictly excluding caches per Rule 8.4)
    src_root = Path("/home/shishyan/.local/share/gflow-cli/profile_nagaraj957")
    if not src_root.exists():
        src_root = Path("/home/shishyan/.config/google-chrome")
    exclude_dirs = {
        "Cache", "Code Cache", "GPUCache", "GrShaderCache", "ShaderCache",
        "DawnGraphiteCache", "DawnWebGPUCache", "BrowserMetrics", "Crashpad",
        "Service Worker", "IndexedDB", "File System", "component_crx_cache",
        "extensions_crx_cache", "optimization_guide_model_store",
        "Session Storage", "Sessions", "Shared Dictionary",
    }
    tmp_profile = Path(tempfile.mkdtemp(prefix=f"yt_reg_cdp_{spec['key']}_"))
    chrome_proc = None
    try:
        for fname in ("Local State", "First Run"):
            fp = src_root / fname
            if fp.exists():
                shutil.copy2(fp, tmp_profile / fname)

        def _safe_copy2(src: str, dst: str) -> None:
            try:
                shutil.copy2(src, dst)
            except FileNotFoundError:
                pass

        shutil.copytree(
            src_root / "Default",
            tmp_profile / "Default",
            symlinks=True,
            ignore=lambda _s, names: [
                n for n in names
                if n in exclude_dirs or n.startswith("Singleton") or n.endswith((".dbtmp", ".tmp", ".journal")) or n in ("LOCK", "LOG", "LOG.old")
            ],
            ignore_dangling_symlinks=True,
            copy_function=_safe_copy2,
            dirs_exist_ok=True,
        )
        for sp in glob.glob(str(tmp_profile / "Singleton*")):
            Path(sp).unlink(missing_ok=True)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]

        chrome_args = [
            "/opt/google/chrome/google-chrome",
            "--headless=new",
            "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
            f"--remote-debugging-port={port}",
            "--remote-allow-origins=*",
            f"--user-data-dir={tmp_profile}",
            "--profile-directory=Default",
            "--window-size=1920,1080",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "about:blank",
        ]
        chrome_proc = subprocess.Popen(chrome_args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ep_cdp_url = f"http://127.0.0.1:{port}"
        for _ in range(30):
            try:
                urllib.request.urlopen(f"{ep_cdp_url}/json/version", timeout=1).read()
                break
            except Exception:
                time.sleep(0.4)

        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(ep_cdp_url)
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            print(f"[CDP Studio] Navigating to {studio_url}...", flush=True)
            page.goto(studio_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(7000)

            for _ in range(3):
                _click_by_text_or_id(page, texts=("SKIP TO YOUTUBE STUDIO", "Continue", "CONTINUE", "Dismiss", "Close"))
                page.wait_for_timeout(1800)

            print("[CDP Studio] Opening Upload dialog...", flush=True)
            _click_by_text_or_id(
                page,
                selectors=("#upload-icon", "ytcp-button#upload-button", "#create-icon"),
                texts=("Upload videos", "Create", "CREATE"),
            )
            page.wait_for_timeout(2000)
            _click_by_text_or_id(page, selectors=("#text-item-0",), texts=("Upload videos",))
            page.wait_for_timeout(2800)

            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})

            def find_file_input(node: dict[str, Any]) -> int | None:
                if node.get("nodeName") == "INPUT":
                    attrs = node.get("attributes", [])
                    amap = {attrs[i]: attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}
                    if amap.get("type") == "file":
                        return node.get("nodeId")
                for ch in node.get("children", []):
                    r = find_file_input(ch)
                    if r:
                        return r
                for sr in node.get("shadowRoots", []):
                    r = find_file_input(sr)
                    if r:
                        return r
                return None

            fnode = None
            for _up_try in range(4):
                doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})
                fnode = find_file_input(doc["root"])
                if fnode:
                    break
                if _up_try == 1:
                    try:
                        body_len = page.evaluate("document.body ? document.body.innerText.trim().length : 0")
                    except Exception:
                        body_len = 0
                    if body_len == 0:
                        page.goto(studio_url, wait_until="domcontentloaded", timeout=60000)
                        page.wait_for_timeout(5000)
                page.wait_for_timeout(3000)
                _click_by_text_or_id(
                    page,
                    selectors=("#upload-icon", "ytcp-button#upload-button", "#create-icon"),
                    texts=("Upload videos", "Create", "CREATE"),
                )
                page.wait_for_timeout(2000)
                _click_by_text_or_id(page, selectors=("#text-item-0",), texts=("Upload videos",))
                page.wait_for_timeout(2500)
            if not fnode:
                page.screenshot(path=f"/tmp/cdp_err_{spec['key']}.png")
                raise RuntimeError(f"Could not find upload <input type='file'> on {studio_url} (see /tmp/cdp_err_{spec['key']}.png)")
            cdp.send("DOM.setFileInputFiles", {"files": [str(video_path.resolve())], "nodeId": fnode})

            for _ in range(25):
                page.wait_for_timeout(2000)
                dlg_txt = page.locator("ytcp-uploads-dialog").inner_text() if page.locator("ytcp-uploads-dialog").count() else ""
                if "Daily upload limit reached" in dlg_txt:
                    raise RuntimeError(f"DAILY_UPLOAD_LIMIT_REACHED on {channel_handle}")
                tloc = page.locator("ytcp-video-title #textbox, #title-textarea #textbox")
                if tloc.count() > 0 and tloc.first.is_visible():
                    break
            else:
                page.screenshot(path=f"/tmp/cdp_details_timeout_{spec['key']}.png")
                raise RuntimeError(f"Upload Details dialog did not appear on {channel_handle}")

            page.wait_for_timeout(2000)
            video_id = None
            for _ in range(30):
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
                page.wait_for_timeout(2000)
            print(f"[CDP Studio] Assigned Video ID: {video_id}", flush=True)

            title_box = page.locator("ytcp-video-title #textbox, #title-textarea #textbox").first
            title_box.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            title_box.fill(safe_title)
            page.wait_for_timeout(800)

            desc_box = page.locator("ytcp-video-description #textbox, #description-textarea #textbox").first
            desc_box.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            desc_box.fill(description)
            page.wait_for_timeout(800)

            if thumb_path.exists():
                def _find_img_input(node: dict[str, Any]) -> int | None:
                    if node.get("nodeName") == "INPUT":
                        attrs = node.get("attributes") or []
                        kv = dict(zip(attrs[::2], attrs[1::2]))
                        if kv.get("type") == "file" and ("image" in kv.get("accept", "") or kv.get("id") == "file-loader"):
                            return node.get("nodeId")
                    for ch in node.get("children") or []:
                        found = _find_img_input(ch)
                        if found:
                            return found
                    for sr in node.get("shadowRoots") or []:
                        found = _find_img_input(sr)
                        if found:
                            return found
                    return None
                try:
                    t_doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})
                    t_nid = _find_img_input(t_doc["root"])
                    if t_nid:
                        cdp.send("DOM.setFileInputFiles", {"nodeId": t_nid, "files": [str(thumb_path.resolve())]})
                        print(f"  [CDP Thumbnail] Attached {thumb_path.name} via shadow-DOM CDP", flush=True)
                    else:
                        t_inputs = page.locator("input[type='file'][accept*='image'], ytcp-thumbnails-compact-editor-uploader input[type='file'], input#file-loader")
                        if t_inputs.count() > 0:
                            t_inputs.first.set_input_files(str(thumb_path.resolve()))
                            print(f"  [CDP Thumbnail] Attached {thumb_path.name} via Playwright locator", flush=True)
                except Exception as te:
                    print(f"  [CDP Thumbnail Note] {te}", flush=True)
                page.wait_for_timeout(3000)

            not_kids = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']")
            if not_kids.count() > 0:
                not_kids.first.scroll_into_view_if_needed()
                not_kids.first.click()
            page.wait_for_timeout(1200)

            toggle_btn = page.locator("ytcp-button#toggle-button").first
            if toggle_btn.count() > 0 and toggle_btn.is_visible():
                toggle_btn.click()
                page.wait_for_timeout(1200)
            # Clear any pre-filled channel default tags (e.g. Temple History defaults) so tags never exceed 500/500
            clear_tags = page.locator("ytcp-form-input-container#tags-container #clear-button, ytcp-chip-bar #clear-button").first
            if clear_tags.count() > 0 and clear_tags.is_visible():
                clear_tags.click()
                page.wait_for_timeout(400)
            tags_input = page.locator("ytcp-form-input-container#tags-container input#text-input, input[aria-label='Tags']").first
            if tags_csv and tags_input.count() > 0 and tags_input.is_visible():
                tags_input.scroll_into_view_if_needed()
                tags_input.click()
                page.wait_for_timeout(300)
                tags_input.fill(tags_csv)
                page.keyboard.press("Enter")
                page.wait_for_timeout(800)

            for _ in range(3):
                _click_by_text_or_id(page, selectors=("#next-button",), texts=("Next", "NEXT"))
                page.wait_for_timeout(2200)

            scheduled_label = "public_now"
            if publish_at_iso:
                try:
                    dt_utc = datetime.datetime.fromisoformat(publish_at_iso.replace("Z", "+00:00"))
                    dt_ist = dt_utc.astimezone(IST)
                    date_str = dt_ist.strftime("%b %-d, %Y")
                    time_str = dt_ist.strftime("%-I:%M %p")
                    sched_btn = page.locator("#second-container-expand-button, tp-yt-paper-radio-button[name='SCHEDULE']").first
                    sched_btn.wait_for(state="visible", timeout=12000)
                    if sched_btn.count() > 0:
                        sched_btn.scroll_into_view_if_needed()
                        sched_btn.click()
                        page.wait_for_timeout(1500)
                        date_trigger = page.locator("#datepicker-trigger").first
                        if date_trigger.count() > 0:
                            date_trigger.click()
                            page.wait_for_timeout(1000)
                            # Focus the datepicker's own inner input via DOM to avoid overlay/div interception
                            focused_dp = page.evaluate("""() => {
                                const dp = document.querySelector('ytcp-date-picker');
                                if (!dp) return false;
                                const inp = dp.querySelector('input');
                                if (!inp) return false;
                                inp.focus();
                                inp.select();
                                return true;
                            }""")
                            if not focused_dp:
                                page.locator("ytcp-date-picker input").first.click(force=True)
                            page.keyboard.press("Control+a")
                            page.keyboard.type(date_str, delay=30)
                            page.keyboard.press("Enter")
                            page.wait_for_timeout(1200)
                        focused_tm = page.evaluate("""() => {
                            const c = document.querySelector('#time-of-day-container, ytcp-form-input-container#time-of-day-container');
                            if (!c) return false;
                            const inp = c.querySelector('input');
                            if (!inp) return false;
                            inp.click();
                            inp.focus();
                            inp.select();
                            return true;
                        }""")
                        if focused_tm:
                            page.wait_for_timeout(400)
                            page.keyboard.press("Control+a")
                            page.keyboard.type(time_str, delay=30)
                            page.keyboard.press("Enter")
                            page.wait_for_timeout(1200)
                        scheduled_label = publish_at_iso
                        print(f"[CDP Studio] Scheduled for {date_str} {time_str} IST ({publish_at_iso})", flush=True)
                    else:
                        raise RuntimeError("Schedule control not visible")
                except Exception as sch_exc:
                    shot_err = f"/tmp/cdp_schedule_err_{spec['key']}_{video_id or 'err'}.png"
                    try:
                        page.screenshot(path=shot_err)
                    except Exception:
                        pass
                    raise RuntimeError(
                        f"Strict schedule requested ({publish_at_iso}) but Studio Schedule UI failed (refusing Public fallback; proof={shot_err}): {sch_exc}"
                    ) from sch_exc
            else:
                pub_radio = page.locator("tp-yt-paper-radio-button[name='PUBLIC']")
                if pub_radio.count() > 0:
                    pub_radio.first.scroll_into_view_if_needed()
                    pub_radio.first.click()
                else:
                    _click_by_text_or_id(page, texts=("Public",))
            page.wait_for_timeout(2000)

            print("[CDP Studio] Waiting for byte upload to hit 100%...", flush=True)
            for wait_i in range(180):
                ptxt = page.evaluate(
                    "() => { const el = document.querySelector('ytcp-video-upload-progress'); return el ? (el.innerText || '').trim() : ''; }"
                )
                if wait_i % 5 == 0:
                    print(f"  [{wait_i * 3}s] {ptxt}", flush=True)
                if "Uploading " not in ptxt and (
                    "Uploading" not in ptxt or "100%" in ptxt or "Processing" in ptxt or "Checks" in ptxt or "complete" in ptxt.lower()
                ):
                    break
                page.wait_for_timeout(3000)

            _click_by_text_or_id(page, selectors=("#done-button",), texts=("Schedule", "SCHEDULE", "Publish", "PUBLISH", "Save", "SAVE"))
            page.wait_for_timeout(4000)
            _click_by_text_or_id(page, texts=("Publish anyway", "PUBLISH ANYWAY", "Schedule anyway"))
            page.wait_for_timeout(6000)

            shot_p = f"/tmp/cdp_published_{spec['key']}_{video_id or 'ok'}.png"
            page.screenshot(path=shot_p)
            print(f"[CDP Published] {channel_handle} -> https://youtu.be/{video_id} ({scheduled_label}, proof={shot_p})", flush=True)
            return {
                "video_id": video_id,
                "url": f"https://youtu.be/{video_id}" if video_id else "",
                "transport": "cdp_nagaraj957_headless",
                "publish_at": scheduled_label,
            }
    finally:
        if chrome_proc:
            chrome_proc.kill()
            chrome_proc.wait()
        shutil.rmtree(tmp_profile, ignore_errors=True)


def publish_regional_episode(
    ep_dir: Path,
    video_path: Path,
    thumb_path: Path,
    meta_path: Path,
    publish_at_iso: str | None = None,
    allow_cdp_fallback: bool = True,
) -> dict[str, Any]:
    receipt_path = meta_path.with_suffix(".published.json")
    if receipt_path.exists():
        rec = json.loads(receipt_path.read_text(encoding="utf-8"))
        if rec.get("video_id"):
            print(f"[Skip] Already published: {rec['video_id']} ({receipt_path.name})", flush=True)
            return rec

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    channel_handle = meta["channel"]
    assert_zero_cta(meta["title"], meta["description"], list(meta.get("tags") or []))

    clients = get_oauth_clients(channel_handle)
    result = None
    if clients:
        result = publish_via_oauth(clients, channel_handle, video_path, thumb_path, meta, publish_at_iso=publish_at_iso)

    if result is None:
        if allow_cdp_fallback and not os.environ.get("GITHUB_ACTIONS"):
            print(f"[Fallback] Using local headless Chrome CDP ({CDP_URL}) for {channel_handle}...", flush=True)
            result = publish_via_local_cdp(channel_handle, video_path, thumb_path, meta, publish_at_iso=publish_at_iso)
        else:
            raise RuntimeError(
                f"No valid OAuth token available for {channel_handle} ({CHANNEL_SPECS[channel_handle]['channel_id']}). "
                f"Run `python3 tools/refresh_tamildailylife_oauth_secret.py --count 2` once to authorize @gurukuladesh & @gurukuladesham."
            )

    result["published_at_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    result["title"] = meta["title"]
    result["channel"] = channel_handle
    result["channel_id"] = CHANNEL_SPECS[channel_handle]["channel_id"]
    receipt_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Auto-sync regional episode to Spotify Show `Guru Kula Desh` (`78M0cgNmYwX6xehHxs7xf1`)
    spotify_hook = Path("/home/shishyan/GuruKulaDesam_Local/spotify_auto_sync.py")
    if spotify_hook.exists() and not os.environ.get("GITHUB_ACTIONS") and os.environ.get("GKD_SKIP_SPOTIFY_SYNC") != "1":
        try:
            lang = CHANNEL_SPECS[channel_handle]["lang"]
            series_label = f"Guru Kula Desh ({lang.upper()})"
            print(f"[Spotify] Queueing headless Spotify sync for {video_path.stem}...", flush=True)
            subprocess.Popen(
                [
                    sys.executable,
                    str(spotify_hook),
                    "--show-id", "78M0cgNmYwX6xehHxs7xf1",
                    "--direct-mp4", str(video_path),
                    "--meta-json", str(meta_path),
                    "--video-id", video_path.stem,
                    "--series", series_label,
                ],
                stdout=open("/home/shishyan/GuruKulaDesam_Local/spotify_staging/auto_sync.log", "a", encoding="utf-8"),
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except Exception as sp_exc:
            print(f"[Spotify Warning] Direct hook spawn skipped (scheduled timer will catch it): {sp_exc}", flush=True)

    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep-dir", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--thumb", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--publish-at", default=None, help="Optional ISO-8601 publishAt timestamp (OAuth mode)")
    ap.add_argument("--no-cdp-fallback", action="store_true")
    args = ap.parse_args()

    res = publish_regional_episode(
        ep_dir=Path(args.ep_dir),
        video_path=Path(args.video),
        thumb_path=Path(args.thumb),
        meta_path=Path(args.meta),
        publish_at_iso=args.publish_at,
        allow_cdp_fallback=not args.no_cdp_fallback,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

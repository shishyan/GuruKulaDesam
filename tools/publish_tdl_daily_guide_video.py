#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cloud-Autonomous Publisher for `@TamilDailyLife` (`UCDdEZ6CPCr6tIzWdDY9mzxg`)
Daily Video Guide (`இன்றைய வாழ்வியல் வழிகாட்டி!`)
=============================================================================
1. Tries YouTube Data API v3 OAuth tokens (`TAMILDAILYLIFE_OAUTH_TOKEN`) first
   — supports native `publishAt` cloud scheduling for future days!
2. If OAuth is missing/expired (`invalid_grant`), automatically falls back to
   **Headless Playwright YouTube Studio Upload** using `TAMILDAILYLIFE_YT_STORAGE_STATE_B64`
   (`/tmp/tdl_storage_state.json`) for due episodes (`date <= today_ist`), keeping
   future pre-rendered MP4s staged safely on Google Drive until their air date!
3. Enforces Zero-CTA validation & 3.0s muted random logo intro (`prepend_random_logo_intro`).
"""

from __future__ import annotations

import argparse
import base64
import datetime
import gzip
import json
import os
import re
import subprocess
import sys
import urllib.request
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
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gkd_logo_intro import prepend_random_logo_intro, shift_youtube_description_chapters  # noqa: E402
from publish_gkd_daily_series_video import assert_zero_promo_cta  # noqa: E402

CHANNEL_ID = "UCDdEZ6CPCr6tIzWdDY9mzxg"  # @TamilDailyLife
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
CREDS_DIR = REPO_ROOT / "data" / "credentials"
TDL_DRIVE_FOLDER = "gdrive:GuruKulaDesam/Assets/VideoSeries_TDL_Daily_Guide"
DEFAULT_STORAGE_STATE = Path("/tmp/tdl_storage_state.json")


def _hydrate_tdl_storage_state(storage_state: Path = DEFAULT_STORAGE_STATE) -> Path | None:
    if storage_state.exists() and storage_state.stat().st_size > 200:
        return storage_state
    b64 = os.environ.get("TAMILDAILYLIFE_YT_STORAGE_STATE_B64", "").strip()
    if not b64:
        return None
    raw = base64.b64decode(b64)
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    storage_state.parent.mkdir(parents=True, exist_ok=True)
    storage_state.write_bytes(raw)
    return storage_state


def get_tdl_oauth_clients() -> list[tuple[str, Any]]:
    candidates = [
        CREDS_DIR / "token_tamildailylife.json",
        CREDS_DIR / "token_tamildailylife_2.json",
    ]
    if (CREDS_DIR / "tokens_tamildailylife").is_dir():
        candidates.extend(sorted((CREDS_DIR / "tokens_tamildailylife").glob("*.json")))
    drive_tok = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials/token_tamildailylife.json")
    if drive_tok.exists():
        candidates.append(drive_tok)

    clients: list[tuple[str, Any]] = []
    seen_rt: set[str] = set()
    for p in candidates:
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
            ch = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if ch and ch[0]["id"] == CHANNEL_ID:
                seen_rt.add(rt)
                clients.append((p.name, yt))
                print(f"[TDL OAuth] Verified {p.name} -> {ch[0]['snippet']['title']}", flush=True)
        except Exception as exc:
            print(f"[TDL OAuth Skip] {p.name}: {str(exc)[:140]}", flush=True)
    return clients


def _ensure_playlist(clients: list[tuple[str, Any]], playlist_title: str, description: str) -> str | None:
    if not playlist_title:
        return None
    for _, yt in clients:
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
                    "snippet": {"title": playlist_title.strip(), "description": description[:500], "defaultLanguage": "ta"},
                    "status": {"privacyStatus": "public"},
                },
            ).execute()
            return created["id"]
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            return None
    return None


def _publish_via_playwright_studio(
    video_path: Path,
    thumb_path: Path,
    title: str,
    description: str,
    tags: list[str],
    storage_state: Path,
) -> str:
    from playwright.sync_api import sync_playwright

    studio_url = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
    tag_str = ", ".join(tags)[:450] or "TamilDailyLife, Tamil Panchangam, Rasi Palan, Guru Kula Desam"

    def click_by_text_or_id(page: Any, selectors: tuple[str, ...] = (), texts: tuple[str, ...] = ()) -> bool:
        for sel in selectors:
            loc = page.locator(sel)
            if loc.count() > 0:
                for i in range(loc.count()):
                    el = loc.nth(i)
                    if el.is_visible():
                        try:
                            el.click(force=True, timeout=8000)
                        except Exception:
                            el.evaluate("node => node.click()")
                        return True
        return bool(page.evaluate(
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
        ))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = browser.new_context(
            storage_state=str(storage_state),
            viewport={"width": 1600, "height": 1050},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
        )
        page = ctx.new_page()
        try:
            print(f"[TDL Studio Cloud] Navigating to {studio_url}...", flush=True)
            page.goto(studio_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5500)

            skip_link = page.locator("a:has-text('SKIP TO YOUTUBE STUDIO'), button:has-text('SKIP TO YOUTUBE STUDIO')")
            if skip_link.count() > 0 and skip_link.first.is_visible():
                skip_link.first.click(force=True)
                page.wait_for_timeout(4500)

            # Collect all pre-existing dashboard Video IDs so we never confuse an existing upload with the new video
            raw_dashboard_refs = page.evaluate(
                """() => {
                    const out = [];
                    const walk = (root) => {
                        if (!root) return;
                        const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                        for (const el of all) {
                            try {
                                if (el.tagName === 'A' && el.href) out.push(el.href);
                                const va = el.getAttribute && (el.getAttribute('video-id') || el.getAttribute('data-video-id'));
                                if (va) out.push('youtu.be/' + va);
                                if (el.shadowRoot) walk(el.shadowRoot);
                            } catch (e) {}
                        }
                    };
                    walk(document);
                    return out;
                }"""
            )
            pre_existing_ids: set[str] = set()
            for item in (raw_dashboard_refs or []) + [page.url]:
                for m in re.finditer(r"(?:youtu\.be/|/video/)([A-Za-z0-9_-]{11})", str(item)):
                    pre_existing_ids.add(m.group(1))
            if pre_existing_ids:
                print(f"[TDL Studio Cloud] Excluding {len(pre_existing_ids)} pre-existing dashboard IDs", flush=True)

            network_video_ids: list[str] = []

            def _on_response(resp: Any) -> None:
                try:
                    if "youtubei/v1/" in resp.url and ("upload" in resp.url or "video" in resp.url or "creator" in resp.url):
                        txt = resp.text()
                        for m in re.finditer(r'"(?:videoId|encryptedVideoId)"\s*:\s*"([A-Za-z0-9_-]{11})"', txt):
                            vid = m.group(1)
                            if vid not in pre_existing_ids and vid not in network_video_ids:
                                network_video_ids.append(vid)
                except Exception:
                    pass

            page.on("response", _on_response)

            click_by_text_or_id(
                page,
                selectors=("#upload-icon", "ytcp-button#upload-button", "#create-icon"),
                texts=("Upload videos", "Create", "CREATE"),
            )
            page.wait_for_timeout(2000)
            if page.locator("ytcp-uploads-dialog").count() == 0 or not page.locator("ytcp-uploads-dialog").first.is_visible():
                click_by_text_or_id(page, selectors=("#text-item-0",), texts=("Upload videos",))
                page.wait_for_timeout(2500)

            def _check_verify_challenge() -> None:
                hit = page.evaluate(
                    """() => {
                        const hits = [];
                        const walk = (root) => {
                            if (!root) return;
                            for (const el of (root.querySelectorAll ? root.querySelectorAll('*') : [])) {
                                const tag = el.tagName || '';
                                if (tag.endsWith('-DIALOG') || tag === 'TP-YT-PAPER-DIALOG') {
                                    const rect = el.getBoundingClientRect ? el.getBoundingClientRect() : {width: 0, height: 0};
                                    if ((el.hasAttribute('opened') || (rect.width > 40 && rect.height > 40)) && rect.width > 0 && rect.height > 0) {
                                        const txt = (el.innerText || '').trim();
                                        if (/verify it.{1,3}s you|confirm it.{1,3}s really you/i.test(txt)) {
                                            hits.push(txt.slice(0, 200));
                                        }
                                    }
                                }
                                if (el.shadowRoot) walk(el.shadowRoot);
                            }
                        };
                        walk(document);
                        return hits;
                    }"""
                )
                if hit:
                    raise RuntimeError(
                        "GOOGLE_VERIFY_ITS_YOU_CHALLENGE on cloud runner IP — refresh TAMILDAILYLIFE_OAUTH_TOKEN "
                        "via tools/refresh_tamildailylife_oauth_secret.py"
                    )

            _check_verify_challenge()

            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})

            def find_file_input_node_id(node: dict) -> int | None:
                if node.get("nodeName") == "INPUT":
                    attrs = node.get("attributes", [])
                    attr_map = {attrs[i]: attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}
                    if attr_map.get("type") == "file":
                        return node.get("nodeId")
                for child in node.get("children", []):
                    res = find_file_input_node_id(child)
                    if res:
                        return res
                for sr in node.get("shadowRoots", []):
                    res = find_file_input_node_id(sr)
                    if res:
                        return res
                return None

            file_node_id = find_file_input_node_id(doc["root"])
            assert file_node_id, "Could not locate <input type='file'> in YouTube Studio upload dialog"
            cdp.send("DOM.setFileInputFiles", {"files": [str(video_path.resolve())], "nodeId": file_node_id})

            for _ in range(25):
                page.wait_for_timeout(2000)
                dlg_txt = page.locator("ytcp-uploads-dialog").inner_text() if page.locator("ytcp-uploads-dialog").count() else ""
                if "Daily upload limit reached" in dlg_txt:
                    raise RuntimeError("DAILY_UPLOAD_LIMIT_REACHED on @TamilDailyLife")
                tloc = page.locator("ytcp-video-title #textbox, #title-textarea #textbox")
                if tloc.count() > 0 and tloc.first.is_visible():
                    break
            else:
                raise RuntimeError("Upload Details form did not appear in YouTube Studio")
            page.wait_for_timeout(2000)

            # Shadow-DOM-piercing overlay modal inspector & dismisser
            overlay_info = page.evaluate(
                """() => {
                    const found = [];
                    const dismissed = [];
                    const walk = (root, insideUpload) => {
                        if (!root) return;
                        const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                        for (const el of all) {
                            const tag = el.tagName || '';
                            const isUpload = tag === 'YTCP-UPLOADS-DIALOG';
                            const nowInside = insideUpload || isUpload;
                            if (!isUpload && !insideUpload && (tag.endsWith('-DIALOG') || tag === 'TP-YT-PAPER-DIALOG')) {
                                const rect = el.getBoundingClientRect ? el.getBoundingClientRect() : {width: 0, height: 0};
                                const isOpen = el.hasAttribute('opened') || (rect.width > 40 && rect.height > 40);
                                if (isOpen && rect.width > 0 && rect.height > 0) {
                                    const txt = (el.innerText || '').trim().slice(0, 160);
                                    found.push({tag, txt});
                                    if (/verify it.{1,3}s you|confirm it.{1,3}s really you/i.test(txt)) {
                                        continue;
                                    }
                                    const clickables = [];
                                    const collectBtns = (r) => {
                                        if (!r) return;
                                        for (const b of (r.querySelectorAll ? r.querySelectorAll('*') : [])) {
                                            if (['BUTTON', 'YTCP-BUTTON', 'TP-YT-PAPER-BUTTON'].includes(b.tagName)) clickables.push(b);
                                            if (b.shadowRoot) collectBtns(b.shadowRoot);
                                        }
                                    };
                                    collectBtns(el);
                                    if (el.shadowRoot) collectBtns(el.shadowRoot);
                                    for (const b of clickables) {
                                        const bt = (b.innerText || b.getAttribute('aria-label') || '').trim();
                                        if (/^(Got it|Dismiss|Close|Not now|OK|Cancel)$/i.test(bt)) {
                                            b.click();
                                            dismissed.push(tag + ':' + bt);
                                            break;
                                        }
                                    }
                                }
                            }
                            if (el.shadowRoot) walk(el.shadowRoot, nowInside);
                        }
                    };
                    walk(document, false);
                    return {found, dismissed};
                }"""
            )
            for dlg in overlay_info.get("found") or []:
                dlg_txt_item = str(dlg.get("txt", ""))
                print(f"[TDL Studio Cloud] Visible non-upload dialog <{dlg.get('tag')}>: {dlg.get('txt')!r}", flush=True)
                if re.search(r"verify it.{1,3}s you|confirm it.{1,3}s really you", dlg_txt_item, re.I):
                    raise RuntimeError(
                        "GOOGLE_VERIFY_ITS_YOU_CHALLENGE on cloud runner IP — refresh TAMILDAILYLIFE_OAUTH_TOKEN "
                        "via tools/refresh_tamildailylife_oauth_secret.py"
                    )
                if "Daily upload limit reached" in dlg_txt_item:
                    raise RuntimeError("DAILY_UPLOAD_LIMIT_REACHED on @TamilDailyLife")
            if overlay_info.get("dismissed"):
                print(f"[TDL Studio Cloud] Dismissed overlay modals: {overlay_info['dismissed']}", flush=True)
                page.wait_for_timeout(1200)

            def _extract_studio_video_id() -> str | None:
                found = page.evaluate(
                    """() => {
                        const out = [];
                        const walk = (root) => {
                            if (!root) return;
                            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                            for (const el of all) {
                                try {
                                    if (el.tagName === 'A' && el.href) out.push(el.href);
                                    const vidAttr = el.getAttribute && (el.getAttribute('video-id') || el.getAttribute('data-video-id'));
                                    if (vidAttr) out.push('youtu.be/' + vidAttr);
                                    if ((el.tagName === 'YTCP-VIDEO-INFO' || el.tagName === 'A') && el.innerText && el.innerText.includes('youtu.be/')) {
                                        out.push(el.innerText);
                                    }
                                    if (el.shadowRoot) walk(el.shadowRoot);
                                } catch (e) {}
                            }
                        };
                        const roots = ['ytcp-uploads-dialog', 'ytcp-video-share-dialog', 'ytcp-uploads-still-processing-dialog'];
                        for (const sel of roots) {
                            const r = document.querySelector(sel);
                            if (r) {
                                walk(r);
                                if (r.shadowRoot) walk(r.shadowRoot);
                            }
                        }
                        return out;
                    }"""
                )
                for item in (found or []):
                    for m in re.finditer(r"(?:youtu\.be/|/video/)([A-Za-z0-9_-]{11})", str(item)):
                        vid = m.group(1)
                        if vid not in pre_existing_ids:
                            return vid
                if network_video_ids:
                    return network_video_ids[0]
                return None

            video_id = None
            for _ in range(25):
                video_id = _extract_studio_video_id()
                if video_id:
                    break
                page.wait_for_timeout(2000)
            if video_id:
                print(f"[TDL Studio Cloud] Assigned New Video ID: {video_id}", flush=True)
            else:
                print("[TDL Studio Cloud] New Video ID pending during initial upload; continuing metadata entry...", flush=True)

            def _safe_fill_box(loc, value: str) -> None:
                loc.scroll_into_view_if_needed()
                try:
                    loc.click(force=True, timeout=10000)
                except Exception:
                    loc.evaluate("el => el.focus()")
                page.keyboard.press("Control+A")
                page.keyboard.press("Backspace")
                try:
                    loc.fill(value, force=True, timeout=10000)
                except Exception:
                    loc.evaluate("el => { el.focus(); el.textContent = ''; }")
                    page.keyboard.insert_text(value)

            title_box = page.locator("ytcp-video-title #textbox, #title-textarea #textbox").first
            _safe_fill_box(title_box, title[:98].strip())
            page.wait_for_timeout(800)

            desc_box = page.locator("ytcp-video-description #textbox, #description-textarea #textbox").first
            _safe_fill_box(desc_box, description[:4900])
            page.wait_for_timeout(800)

            thumb_inputs = page.locator("ytcp-thumbnails-compact-editor-uploader input[type='file'], input#file-loader")
            if thumb_inputs.count() > 0:
                thumb_inputs.first.set_input_files(str(thumb_path.resolve()))
            else:
                with page.expect_file_chooser(timeout=8000) as fc_info:
                    click_by_text_or_id(page, texts=("Upload file", "Upload thumbnail"))
                fc_info.value.set_files(str(thumb_path.resolve()))
            page.wait_for_timeout(2500)

            not_kids = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']")
            if not_kids.count() > 0:
                not_kids.first.scroll_into_view_if_needed()
                not_kids.first.click(force=True)
            page.wait_for_timeout(1200)

            toggle_btn = page.locator("ytcp-button#toggle-button").first
            if toggle_btn.count() > 0 and toggle_btn.is_visible():
                toggle_btn.click(force=True)
                page.wait_for_timeout(1000)
            tags_input = page.locator("ytcp-form-input-container#tags-container input#text-input, input[aria-label='Tags']").first
            if tags_input.count() > 0 and tags_input.is_visible():
                _safe_fill_box(tags_input, tag_str)
                page.keyboard.press("Enter")
                page.wait_for_timeout(800)

            for _ in range(4):
                pub_radio_check = page.locator("tp-yt-paper-radio-button[name='PUBLIC']")
                if pub_radio_check.count() > 0 and pub_radio_check.first.is_visible():
                    break
                click_by_text_or_id(page, selectors=("ytcp-uploads-dialog #next-button", "#next-button"), texts=("Next", "NEXT"))
                page.wait_for_timeout(2000)

            pub_radio = page.locator("tp-yt-paper-radio-button[name='PUBLIC']")
            if pub_radio.count() > 0:
                pub_radio.first.scroll_into_view_if_needed()
                pub_radio.first.click(force=True)
            else:
                click_by_text_or_id(page, texts=("Public",))
            page.wait_for_timeout(1500)

            for wait_i in range(120):
                if not video_id:
                    video_id = _extract_studio_video_id()
                    if video_id:
                        print(f"[TDL Studio Cloud] Assigned New Video ID: {video_id}", flush=True)
                progress_txt = page.evaluate(
                    """() => {
                        const findProg = (root) => {
                            if (!root) return '';
                            const el = root.querySelector ? root.querySelector('ytcp-video-upload-progress') : null;
                            if (el) return (el.innerText || '').trim();
                            for (const node of (root.querySelectorAll ? root.querySelectorAll('*') : [])) {
                                if (node.shadowRoot) {
                                    const r = findProg(node.shadowRoot);
                                    if (r) return r;
                                }
                            }
                            return '';
                        };
                        return findProg(document);
                    }"""
                )
                if "Daily upload limit reached" in progress_txt:
                    raise RuntimeError("DAILY_UPLOAD_LIMIT_REACHED on @TamilDailyLife")
                if "Uploading " not in progress_txt or "100%" in progress_txt or "Processing" in progress_txt or "complete" in progress_txt.lower():
                    if "Uploading " not in progress_txt:
                        break
                page.wait_for_timeout(3000)

            if not video_id:
                video_id = _extract_studio_video_id()
            click_by_text_or_id(page, selectors=("ytcp-uploads-dialog #done-button", "#done-button"), texts=("Publish", "PUBLISH", "Save", "SAVE"))
            page.wait_for_timeout(4000)

            confirm_btn = page.locator("ytcp-confirmation-dialog #confirm-button")
            if confirm_btn.count() > 0 and confirm_btn.first.is_visible():
                try:
                    confirm_btn.first.click(force=True, timeout=8000)
                except Exception:
                    confirm_btn.first.evaluate("node => node.click()")
            page.wait_for_timeout(6000)

            if not video_id:
                for _ in range(10):
                    video_id = _extract_studio_video_id()
                    if video_id:
                        break
                    page.wait_for_timeout(2000)
            if not video_id or video_id in pre_existing_ids:
                dlg_preview = page.locator("ytcp-uploads-dialog").inner_text()[:400] if page.locator("ytcp-uploads-dialog").count() else ""
                raise AssertionError(
                    f"Could not capture new youtu.be Video ID in Studio upload dialog "
                    f"(video_id={video_id}, net_ids={network_video_ids}, url={page.url}, dialog={dlg_preview!r})"
                )

            oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
            try:
                with urllib.request.urlopen(oembed_url, timeout=12) as resp:
                    oembed_data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                    print(f"[TDL Studio Cloud] oEmbed Verified -> title={oembed_data.get('title')!r}", flush=True)
            except Exception as oe:
                print(f"[TDL Studio Cloud] oEmbed status check note (may still be processing): {oe}", flush=True)

            print(f"[TDL Studio Cloud] PUBLISHED -> https://youtu.be/{video_id}", flush=True)
            return video_id
        finally:
            browser.close()


def publish_tdl_daily_guide_episode(
    video_path: Path,
    thumb_path: Path,
    meta_path: Path,
    publish_at_override: str | None = None,
) -> dict[str, Any] | None:
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    pub_json = meta_path.with_suffix(".published.json")
    if pub_json.exists():
        prev = json.loads(pub_json.read_text(encoding="utf-8"))
        if prev.get("video_id"):
            return prev

    title = meta["title"].strip()[:98]
    description = meta["description"].strip()
    assert_zero_promo_cta(title, description)

    assert video_path.exists(), f"Missing video: {video_path}"
    assert thumb_path.exists() and thumb_path.stat().st_size < 2_000_000, f"Invalid thumb: {thumb_path}"

    logo_res = prepend_random_logo_intro(video_path)
    if logo_res.get("intro_duration_sec", 0) > 0:
        description = shift_youtube_description_chapters(description, logo_res["intro_duration_sec"])

    publish_at_raw = (publish_at_override if publish_at_override is not None else meta.get("publishAt")) or ""
    publish_at_utc = ""
    if publish_at_raw.strip():
        dt_sched = datetime.datetime.fromisoformat(publish_at_raw.strip().replace("Z", "+00:00"))
        if dt_sched.astimezone(datetime.timezone.utc) > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5):
            publish_at_utc = dt_sched.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    clients = get_tdl_oauth_clients()
    video_id: str | None = None
    privacy = "private" if publish_at_utc else "public"
    pl_id: str | None = None

    if clients:
        status_body: dict[str, Any] = {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": bool(meta.get("containsSyntheticMedia", True)),
        }
        if publish_at_utc:
            status_body["publishAt"] = publish_at_utc
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": meta.get("tags", []),
                "categoryId": "27",
                "defaultLanguage": "ta",
                "defaultAudioLanguage": "ta",
            },
            "status": status_body,
        }
        for _, yt in clients:
            try:
                media = MediaFileUpload(str(video_path), chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
                req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None
                while resp is None:
                    _, resp = req.next_chunk()
                video_id = resp["id"]
                try:
                    yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg")).execute()
                except HttpError as the:
                    print(f"[TDL Thumbnail Warn] video_id={video_id}: {str(the)[:160]}", flush=True)
                try:
                    pl_id = _ensure_playlist(clients, meta.get("playlist_title", ""), meta.get("series_name_ta", ""))
                    if pl_id:
                        yt.playlistItems().insert(
                            part="snippet",
                            body={"snippet": {"playlistId": pl_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
                        ).execute()
                except HttpError as pe:
                    if pe.resp is not None and pe.resp.status == 409:
                        print(f"[TDL Playlist Note] video_id={video_id} already in playlist {pl_id}", flush=True)
                    else:
                        print(f"[TDL Playlist Warn] video_id={video_id}: {str(pe)[:160]}", flush=True)
                break
            except HttpError as he:
                if "quotaExceeded" in str(he):
                    continue
                raise
    else:
        # Playwright fallback only publishes episodes that are due today or earlier (staging future ones safely on Drive)
        today_ist = datetime.datetime.now(IST).strftime("%Y-%m-%d")
        ep_date = meta.get("date", today_ist)
        if ep_date > today_ist:
            print(
                f"[TDL Defer] {ep_date} is future relative to {today_ist} IST and OAuth needs refresh; keeping Master MP4 staged on Drive until due date.",
                flush=True,
            )
            return None
        ss = _hydrate_tdl_storage_state()
        if not ss:
            raise RuntimeError("Neither TAMILDAILYLIFE_OAUTH_TOKEN nor TAMILDAILYLIFE_YT_STORAGE_STATE_B64 is usable.")
        video_id = _publish_via_playwright_studio(
            video_path, thumb_path, title, description, meta.get("tags", []), ss
        )
        privacy = "public"

    assert video_id
    rec = {
        "video_id": video_id,
        "youtube_url": f"https://youtu.be/{video_id}",
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "channel_id": CHANNEL_ID,
        "series_key": "tdl_daily_guide",
        "date": meta.get("date"),
        "title": title,
        "privacyStatus": privacy,
        "publishAt": publish_at_utc or None,
        "playlist_id": pl_id,
        "thumbnail_set": True,
        "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    pub_json.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--thumb", required=True)
    ap.add_argument("--meta-json", required=True)
    ap.add_argument("--publish-at", default=None)
    args = ap.parse_args()
    publish_tdl_daily_guide_episode(Path(args.video), Path(args.thumb), Path(args.meta_json), args.publish_at)


if __name__ == "__main__":
    main()

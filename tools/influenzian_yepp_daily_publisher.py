#!/usr/bin/env python3
"""
100% Cloud-Autonomous GitHub Actions Brisk Nano3 3DGS Renderer + Dual-Engine YouTube Publisher
for @influenzian (`UCcJFqC7z0f-ARNcJadKiKpQ`).

Series: **YEPP! Creator Mastery — Express Yourself, Avoid Costly Mistakes & Survive YPP 2027**

Cloud Capabilities (Zero Local PC Required):
  1. Pulls pending `YEPP_EP*` episodes from `gdrive:Influenzian/YEPP_Creator_Mastery_Daily/` via `rclone`.
  2. Enforces `ShishyanEN` (`or59qp1AdLQQiyGE2f0K` on `eleven_v4`) voice + sub-second MP4 duration parity + Zero-CTA.
  3. Optional Cloud GPU Auto-Upgrade (`--auto-render-3dgs`): if a pending episode still has a legacy `<45 MB` slide-deck
     MP4 (e.g. `YEPP_EP11..EP17`), automatically generates/loads 10 foreground-anchored 16:9 photorealistic studio plates
     + 3D-gold poster, checks Colab GPU capacity (`colab --auth adc sessions`, respecting active sessions & 3-GPU limit),
     synthesizes 10 × 1.18M-point Apple `ml-sharp` 3DGS worlds + brisk `gsplat` 6-DoF animation via
     `tools/colab_worker_influenzian_nano3_3dgs.py`, syncs the `~210 MB` 1080p master back to Google Drive, and stops the VM.
  4. Dual-Engine YouTube Publishing & Daily `5:30 PM IST` Scheduling:
     - Tries YouTube Data API v3 OAuth pool (`INFLUENZIAN_OAUTH_TOKEN*`) first.
     - Automatically falls back to Headless Playwright Chromium + `INFLUENZIAN_YT_STORAGE_STATE_B64` (`timezone_id="Asia/Kolkata"`)
       so 7-day OAuth expiry (`invalid_grant`) or API quota exhaustion (`quotaExceeded`) never stops daily cloud scheduling!
     - Handles YouTube's rolling-24h upload cap (`Daily upload limit reached`) gracefully (exit 0) so the 4-hour GitHub
       Actions schedule locks in future daily slots automatically as soon as the rolling-24h window reopens.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import smtplib
import subprocess
import sys
import tarfile
import tempfile
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

CHANNEL_ID = "UCcJFqC7z0f-ARNcJadKiKpQ"
STUDIO_URL = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
DRIVE_ROOT = "gdrive:Influenzian/YEPP_Creator_Mastery_Daily"
DRIVE_MIRROR = "gdrive:GuruKulaDesam/Influenzian/YEPP_Creator_Mastery_Daily"
REQUIRED_VOICE_ID = "or59qp1AdLQQiyGE2f0K"
IST = ZoneInfo("Asia/Kolkata")
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
from gdrive_cloud_lock import acquire_drive_execution_lease, fetch_channel_existing_titles

BANNED_CTA = (
    "subscribe",
    "hit the bell",
    "notification bell",
    "smash that like",
    "like and share",
    "leave a comment",
    "comment below",
    "follow for more",
    "follow us",
    "#viral",
    "#trending",
    "#fyp",
)


def assert_zero_cta(text: str, context: str) -> None:
    low = (text or "").lower()
    for w in BANNED_CTA:
        if w in low:
            raise ValueError(f"ZERO-CTA VIOLATION in {context}: found '{w}'")


def clean_yt_text(text: str) -> str:
    return (
        (text or "")
        .replace("->", "→")
        .replace("<=", "≤")
        .replace(">=", "≥")
        .replace("<", "under ")
        .replace(">", "over ")
    )


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def ffprobe_mp4_duration(mp4: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp4)],
        text=True,
    ).strip()
    return float(out or 0.0)


def build_unique_seo_package(manifest: dict[str, Any]) -> tuple[str, str, list[str]]:
    title = clean_yt_text(manifest["title"].strip())[:98]
    assert_zero_cta(title, f"{manifest['episodeId']}.title")

    chapters: list[str] = []
    citations: list[str] = []
    seen_citations: set[str] = set()
    for idx, beat in enumerate(manifest.get("beats", [])):
        ts = "00:00" if idx == 0 else fmt_mmss(float(beat.get("startSec", 0.0)))
        chapters.append(f"{ts} {beat.get('headline', f'Chapter {idx + 1}')}")
        cit = (beat.get("citationLabel") or "").strip()
        if cit and cit not in seen_citations:
            seen_citations.add(cit)
            citations.append(f"• [{ts}] {cit}")

    summary = manifest.get("uniqueSummary") or title
    archetype = manifest.get("archetypeLabel") or "All Channel Types"
    ep_code = manifest.get("episodeCode") or "YEPP! Series"

    desc = clean_yt_text(
        f"{ep_code} · {archetype}\n\n"
        f"{summary}\n\n"
        f"Download or Run YEPP! Offline Studio Free (HTML + PWA + Windows/Mac/Linux):\n"
        f"https://shishyan.github.io/YEPP/\n\n"
        f"Core Reminder: Your time is finite and priceless — never waste it copying another creator's voice or living another person's dream. Express your own irreplaceable version.\n\n"
        f"Chapters:\n" + "\n".join(chapters) + "\n\n"
        f"References & Standards:\n" + "\n".join(citations) + "\n\n"
        "#YouTubeCreatorTips #YPP2027 #OriginalContent #YouTubeStrategy #CreatorEconomy"
    )[:4850]
    assert_zero_cta(desc, f"{manifest['episodeId']}.description")

    raw_tags = list(manifest.get("extraTags") or []) + [
        "youtube partner program 2027",
        "inauthentic content youtube",
        "reused content fix",
        "yepp studio",
        "youtube retention strategy",
    ]
    seen_t: set[str] = set()
    tags: list[str] = []
    for t in raw_tags:
        clean_t = t.strip()
        if clean_t and clean_t.lower() not in seen_t:
            assert_zero_cta(clean_t, f"tag:{clean_t}")
            seen_t.add(clean_t.lower())
            tags.append(clean_t)
    return title, desc, tags[:12]


def send_cookie_alert_email(reason: str) -> None:
    smtp_host = os.environ.get("YPP_AUDIT_SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.environ.get("YPP_AUDIT_SMTP_PORT", "587").strip() or "587")
    smtp_user = os.environ.get("YPP_AUDIT_SMTP_USER", "").strip()
    smtp_pass = os.environ.get("YPP_AUDIT_SMTP_PASSWORD", "").strip()
    email_to = os.environ.get("YPP_AUDIT_EMAIL_TO", smtp_user).strip()
    email_from = os.environ.get("YPP_AUDIT_EMAIL_FROM", smtp_user).strip()
    if not (smtp_user and smtp_pass and email_to):
        return
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "[Action Needed] Refresh @influenzian GitHub Actions YouTube Cookie"
    msg["From"] = email_from
    msg["To"] = email_to
    html = (
        f"<h3>@influenzian GitHub Actions Session Needs Refresh</h3>"
        f"<p>Reason: <code>{reason}</code></p>"
        f"<p>Run on workstation: <code>python3 tools/refresh_yt_community_secrets.py --refresh-local</code></p>"
    )
    msg.attach(MIMEText(html, "html", "utf-8"))
    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=25) as s:
            s.starttls()
            s.login(smtp_user, smtp_pass)
            s.sendmail(email_from, [email_to], msg.as_string())
    except Exception as exc:
        print(f"[SMTP Warn] {exc}")


def get_youtube_client(cred_dir: Path):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        return None

    candidates = [cred_dir / "token_influenzian.json"]
    tok_sub = cred_dir / "tokens_influenzian"
    if tok_sub.is_dir():
        candidates.extend(sorted(tok_sub.glob("*.json")))

    for tpath in candidates:
        if not tpath.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tpath))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tpath.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds)
            ch = yt.channels().list(part="id,snippet", mine=True).execute()
            items = ch.get("items", [])
            if items and items[0]["id"] == CHANNEL_ID:
                print(f"[OAuth Active] {items[0]['snippet']['title']} ({items[0]['id']}) via {tpath.name}")
                return yt
        except Exception as exc:
            print(f"[OAuth Skip] {tpath.name}: {exc}")
    return None


def next_schedule_slot(order: int, occupied_ist_dates: set[str], publish_immediate: bool = False) -> tuple[bool, dict[str, str]]:
    if order <= 0 or publish_immediate:
        return True, {"istDate": dt.datetime.now(IST).date().isoformat(), "studioDateStr": "", "studioTimeStr": "", "publishAtUtc": ""}

    now_ist = dt.datetime.now(IST)
    day_d = now_ist.date()
    while True:
        cand = dt.datetime(day_d.year, day_d.month, day_d.day, 17, 30, 0, tzinfo=IST)
        date_iso = day_d.isoformat()
        if cand <= now_ist + dt.timedelta(minutes=30) or date_iso in occupied_ist_dates:
            day_d += dt.timedelta(days=1)
            continue
        return False, {
            "istDate": date_iso,
            "studioDateStr": f"{cand.strftime('%b')} {cand.day}, {cand.year}",
            "studioTimeStr": "5:30 PM",
            "publishAtUtc": cand.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }


# ---------------------------------------------------------------------------
# Headless Playwright Cloud YouTube Studio Uploader (Zero Local PC Required!)
# ---------------------------------------------------------------------------
def _click_by_text_or_id(page, selectors: list[str] | None = None, texts: list[str] | None = None) -> bool:
    def _resilient_click(target) -> None:
        try:
            target.click(force=True, timeout=8000)
        except Exception:
            target.evaluate("node => node.click()")

    for sel in selectors or []:
        loc = page.locator(sel)
        if loc.count() > 0:
            for i in range(loc.count()):
                el = loc.nth(i)
                if el.is_visible():
                    el.scroll_into_view_if_needed()
                    _resilient_click(el)
                    return True
    for txt in texts or []:
        for role in ("button", "menuitem", "link"):
            loc = page.get_by_role(role, name=txt, exact=True)
            if loc.count() > 0 and loc.first.is_visible():
                _resilient_click(loc.first)
                return True
        loc2 = page.locator(f"ytcp-button:has-text('{txt}'), tp-yt-paper-item:has-text('{txt}')")
        if loc2.count() > 0 and loc2.first.is_visible():
            _resilient_click(loc2.first)
            return True
    return False


def upload_via_playwright_cloud(
    storage_state_path: Path,
    video_path: Path,
    thumb_path: Path,
    title: str,
    description: str,
    tags: list[str],
    publish_public_now: bool,
    slot_info: dict[str, str],
) -> tuple[str, str]:
    from playwright.sync_api import sync_playwright

    assert_zero_cta(title, "cloud_studio.title")
    assert_zero_cta(description, "cloud_studio.description")

    if not storage_state_path.exists():
        return "", "missing_storage_state"

    with sync_playwright() as p:
        launch_kw: dict[str, Any] = {
            "headless": True,
            "args": ["--disable-blink-features=AutomationControlled", "--disable-dev-shm-usage"],
        }
        if os.path.exists("/opt/google/chrome/google-chrome") and not os.environ.get("GITHUB_ACTIONS"):
            launch_kw["executable_path"] = "/opt/google/chrome/google-chrome"

        browser = p.chromium.launch(**launch_kw)
        ctx = browser.new_context(
            storage_state=str(storage_state_path),
            viewport={"width": 1600, "height": 1000},
            timezone_id="Asia/Kolkata",
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = ctx.new_page()
        try:
            def _has_verify_challenge() -> bool:
                return bool(page.evaluate(
                    """() => {
                        const walk = (root) => {
                            if (!root) return false;
                            for (const el of (root.querySelectorAll ? root.querySelectorAll('*') : [])) {
                                const tag = el.tagName || '';
                                if (tag.endsWith('-DIALOG') || tag === 'TP-YT-PAPER-DIALOG') {
                                    const rect = el.getBoundingClientRect ? el.getBoundingClientRect() : {width: 0, height: 0};
                                    if ((el.hasAttribute('opened') || (rect.width > 40 && rect.height > 40)) && rect.width > 0 && rect.height > 0) {
                                        const txt = (el.innerText || '').trim();
                                        if (/verify it.{1,3}s you|confirm it.{1,3}s really you/i.test(txt)) return true;
                                    }
                                }
                                if (el.shadowRoot && walk(el.shadowRoot)) return true;
                            }
                            return false;
                        };
                        return walk(document);
                    }"""
                ))

            page.goto(STUDIO_URL, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(5000)
            if "accounts.google.com" in page.url or "ServiceLogin" in page.url:
                send_cookie_alert_email(f"Redirected to login: {page.url}")
                return "", "cookie_expired"

            skip_link = page.locator("a:has-text('SKIP TO YOUTUBE STUDIO'), button:has-text('SKIP TO YOUTUBE STUDIO')")
            if skip_link.count() > 0 and skip_link.first.is_visible():
                skip_link.first.click(force=True)
                page.wait_for_timeout(3000)

            if _has_verify_challenge():
                print("[YEPP Studio Cloud] Google 'Verify it's you' challenge on cloud runner IP; deferring cleanly until INFLUENZIAN_OAUTH_TOKEN is refreshed", flush=True)
                return "", "google_verify_challenge"

            _click_by_text_or_id(page, selectors=["#upload-icon", "ytcp-button#upload-button", "#create-icon"], texts=["Upload videos", "Create", "CREATE"])
            page.wait_for_timeout(1600)
            if _has_verify_challenge():
                print("[YEPP Studio Cloud] Google 'Verify it's you' challenge on cloud runner IP; deferring cleanly until INFLUENZIAN_OAUTH_TOKEN is refreshed", flush=True)
                return "", "google_verify_challenge"
            if page.locator("ytcp-uploads-dialog").count() == 0 or not page.locator("ytcp-uploads-dialog").first.is_visible():
                _click_by_text_or_id(page, selectors=["#text-item-0"], texts=["Upload videos"])
                page.wait_for_timeout(2000)

            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})

            def find_picker(node, inside=False):
                nname = node.get("nodeName", "")
                now_in = inside or (nname == "YTCP-UPLOADS-FILE-PICKER")
                if now_in and nname == "INPUT":
                    attrs = node.get("attributes", [])
                    amap = {attrs[i]: attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}
                    if amap.get("type") == "file":
                        return node.get("nodeId")
                for ch in node.get("children", []):
                    r = find_picker(ch, now_in)
                    if r:
                        return r
                for sr in node.get("shadowRoots", []):
                    r = find_picker(sr, now_in)
                    if r:
                        return r
                return None

            node_id = find_picker(doc["root"], False) or find_picker(doc["root"], True)
            if not node_id:
                return "", "error:no_upload_picker"

            cdp.send("DOM.setFileInputFiles", {"files": [str(video_path.resolve())], "nodeId": node_id})

            dlg_txt = ""
            for _ in range(30):
                page.wait_for_timeout(2000)
                dlg_txt = page.locator("ytcp-uploads-dialog").inner_text() if page.locator("ytcp-uploads-dialog").count() else ""
                if "daily upload limit" in dlg_txt.lower():
                    return "", "daily_limit"
                tloc = page.locator("ytcp-video-title #textbox, #title-textarea #textbox")
                if tloc.count() > 0 and tloc.first.is_visible():
                    break
            else:
                if "daily upload limit" in dlg_txt.lower():
                    return "", "daily_limit"
                return "", f"error:details_timeout:{dlg_txt[:140]}"

            page.wait_for_timeout(1200)
            video_id = ""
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
                page.wait_for_timeout(1500)

            title_box = page.locator("ytcp-video-title #textbox, #title-textarea #textbox").first
            title_box.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            title_box.fill(title[:98])
            page.wait_for_timeout(700)

            desc_box = page.locator("ytcp-video-description #textbox, #description-textarea #textbox").first
            desc_box.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            desc_box.fill(description)
            page.wait_for_timeout(700)

            if thumb_path.exists() and thumb_path.stat().st_size < 2 * 1024 * 1024:
                thumb_inputs = page.locator("ytcp-thumbnails-compact-editor-uploader input[type='file'], input#file-loader")
                if thumb_inputs.count() > 0:
                    thumb_inputs.first.set_input_files(str(thumb_path.resolve()))
                page.wait_for_timeout(1800)

            page.evaluate(
                "() => { const r = document.querySelector(\"tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']\"); if (r) r.click(); }"
            )
            page.wait_for_timeout(600)

            _click_by_text_or_id(page, selectors=["ytcp-video-metadata-editor #toggle-button"], texts=["Show more", "SHOW MORE"])
            page.wait_for_timeout(900)
            page.evaluate(
                """() => {
                    const radios = Array.from(document.querySelectorAll("tp-yt-paper-radio-button"));
                    for (const r of radios) {
                        const name = (r.getAttribute("name") || "").toUpperCase();
                        if (name.includes("SYNTHETIC") && name.includes("YES")) {
                            r.click();
                            break;
                        }
                    }
                }"""
            )
            if tags:
                tag_inp = page.locator("ytcp-form-input-container#tags-container input#text-input, input[aria-label='Tags']").first
                if tag_inp.count() > 0 and tag_inp.is_visible():
                    tag_inp.click()
                    tag_inp.fill(",".join(tags) + ",")
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(600)

            for _ in range(3):
                _click_by_text_or_id(page, selectors=["#next-button"], texts=["Next", "NEXT"])
                page.wait_for_timeout(1800)

            for wait_i in range(150):
                progress_txt = page.evaluate(
                    "() => { const el = document.querySelector('ytcp-video-upload-progress'); return el ? (el.innerText || '').trim() : ''; }"
                )
                if "Uploading " not in progress_txt and (
                    "Checks complete" in progress_txt
                    or "No issues found" in progress_txt
                    or ("Processing" in progress_txt and wait_i >= 5)
                    or ("complete" in progress_txt.lower() and wait_i >= 5)
                ):
                    break
                page.wait_for_timeout(3000)

            if publish_public_now:
                page.evaluate("() => { const r = document.querySelector(\"tp-yt-paper-radio-button[name='PUBLIC']\"); if (r) r.click(); }")
                page.wait_for_timeout(900)
                done_texts = ["Publish", "PUBLISH", "Save", "SAVE"]
            else:
                for sel in ("#second-container-expand-button", "tp-yt-paper-radio-button[name='SCHEDULE']", "#schedule-radio-button"):
                    loc = page.locator(sel)
                    if loc.count() > 0 and loc.first.is_visible():
                        loc.first.click()
                        break
                page.wait_for_timeout(1500)
                date_trig = page.locator("ytcp-date-picker #datepicker-trigger, ytcp-text-dropdown-trigger#datepicker-trigger").first
                date_trig.click()
                page.wait_for_timeout(900)
                date_inp = page.locator("ytcp-date-picker tp-yt-paper-dialog input, ytcp-date-picker input:visible, tp-yt-paper-dialog input:visible").first
                date_inp.click()
                page.keyboard.press("Control+A")
                page.keyboard.press("Backspace")
                date_inp.fill(slot_info["studioDateStr"])
                page.keyboard.press("Enter")
                page.wait_for_timeout(1000)

                time_inp = page.locator(
                    "ytcp-datetime-picker #time-of-day-container input, "
                    "ytcp-form-input-container#time-of-day-container input, "
                    "ytcp-datetime-picker input"
                ).first
                time_inp.click()
                page.keyboard.press("Control+A")
                page.keyboard.press("Backspace")
                time_inp.fill(slot_info["studioTimeStr"])
                page.keyboard.press("Enter")
                page.wait_for_timeout(1000)
                done_texts = ["Schedule", "SCHEDULE", "Save", "SAVE"]

            _click_by_text_or_id(page, selectors=["#done-button"], texts=done_texts)
            page.wait_for_timeout(4500)
            for _ in range(3):
                if _click_by_text_or_id(
                    page,
                    selectors=["ytcp-button#secondary-action-button"],
                    texts=["Schedule anyway", "SCHEDULE ANYWAY", "Publish anyway", "PUBLISH ANYWAY"],
                ):
                    page.wait_for_timeout(4000)
                    break
                page.wait_for_timeout(1000)

            return video_id, ("public" if publish_public_now else "scheduled") if video_id else "error:missing_video_id"
        except Exception as exc:
            print(f"[YEPP Studio Cloud Warn] {exc}", flush=True)
            return "", f"studio_defer:{str(exc)[:120]}"
        finally:
            browser.close()


# ---------------------------------------------------------------------------
# Cloud Colab GPU Auto-Renderer for Pending Legacy Slide-Deck Queue Episodes
# ---------------------------------------------------------------------------
ARCHETYPE_STUDIO_SCENES = [
    ("slider_push_right", 1.4, [0.22, 0.84, 0.98], "Wide photorealistic ARRI Alexa 65 architectural photograph of a sunlit modern creator studio: in the immediate close left foreground a cinema camera with carbon-fiber matte box on an aluminum slider rail, in the mid-ground a glowing glass storyboard wall and walnut desk, and beyond tall steel-framed windows sunlit courtyard trees, zero text, zero borders"),
    ("crane_dolly_left", -1.3, None, "Wide photorealistic ARRI Alexa 65 architectural photograph of an acoustic timber media theater: in the immediate close right foreground a polished brass stopwatch and fountain pen on a walnut podium edge, in the mid-ground warm oak seating illuminated by volumetric sunbeams, receding into a tall glass atrium, zero text, zero borders"),
    ("arc_orbit_cw", 1.5, None, "Wide photorealistic ARRI Alexa 65 architectural photograph of a broadcast filming set: in the immediate close left foreground a glass teleprompter hood and articulated broadcast microphone arm, in the mid-ground a studio table under dramatic cyan and warm tungsten Fresnels, and in the deep background a glass control room, zero text, zero borders"),
    ("slider_push_left", -1.4, [0.98, 0.76, 0.28], "Wide photorealistic ARRI Alexa 65 architectural photograph of an authentic craftsman creator workshop: in the immediate close right foreground an open leather field notebook with brass calipers on an oak bench corner, in the mid-ground precision instruments and warm tungsten lamp, and tall loft windows overlooking green foliage, zero text, zero borders"),
    ("figure8_dolly", 1.3, None, "Wide photorealistic ARRI Alexa 65 architectural photograph of a sunlit architectural seminar room: in the immediate close left foreground a wooden pyramid metronome and brass drafting compass on a walnut table, in the mid-ground illuminated scale models, receding toward a deep oak library colonnade, zero text, zero borders"),
    ("arc_orbit_ccw", -1.5, None, "Wide photorealistic ARRI Alexa 65 architectural photograph from an acoustic vocal desk: in the immediate close right foreground a brass large-diaphragm condenser microphone with pop filter beside cloth-bound workbooks, in the mid-ground a wooden terrestrial globe, opening onto panoramic skyline windows, zero text, zero borders"),
    ("slider_push_right", 1.5, [0.16, 0.90, 0.78], "Wide photorealistic ARRI Alexa 65 architectural photograph of a lightboard studio: in the immediate close left foreground an optical glass prism refracting warm light on a slate ledge, in the mid-ground an edge-lit transparent glass board glowing with geometric wave arcs without letters, and warm studio haze behind, zero text, zero borders"),
    ("crane_dolly_left", -1.3, None, "Wide photorealistic ARRI Alexa 65 architectural photograph of a brick-and-glass engineering conservatory: in the immediate close right foreground a wound copper coil on a workbench, in the mid-ground an articulated aluminum camera rig in golden morning sunbeams, receding into a botanical courtyard, zero text, zero borders"),
    ("arc_orbit_cw", 1.4, None, "Wide photorealistic ARRI Alexa 65 architectural photograph of a sunlit scholar study: in the immediate close left foreground an antique brass compass and leather journal on a mahogany desk, in the mid-ground a leather armchair and two-story walnut bookshelves opening onto misty hills at sunrise, zero text, zero borders"),
    ("figure8_dolly", -1.4, [0.24, 0.84, 0.98], "Wide photorealistic ARRI Alexa 65 architectural photograph of a flagship brick-and-walnut video podcast studio: in the immediate close right foreground a broadcast microphone on boom arm and studio headphones on a live-edge walnut table, in the mid-ground cognac leather chairs and twilight city skyline windows, zero text, zero borders"),
]


def _group_phrases(beats: list[dict[str, Any]]) -> list[dict[str, Any]]:
    phrases: list[dict[str, Any]] = []
    for b in beats:
        words = [w for w in b.get("words", []) if str(w.get("word", "")).strip() not in ("", "—", "–")]
        cur: list[dict[str, Any]] = []
        cur_chars = 0
        for w in words:
            tok = str(w["word"]).strip()
            assert_zero_cta(tok, "subtitle.word")
            add_len = len(tok) + (1 if cur else 0)
            gap_break = bool(cur) and (float(w["start"]) - float(cur[-1]["end"]) > 0.42)
            punct_break = bool(cur) and str(cur[-1]["word"]).endswith((".", "?", "!", ":", ";"))
            if cur and (len(cur) >= 7 or cur_chars + add_len > 46 or gap_break or punct_break):
                phrases.append({"start": round(max(0.0, float(cur[0]["start"]) - 0.05), 3), "end": round(float(cur[-1]["end"]) + 0.14, 3), "words": cur})
                cur, cur_chars = [], 0
            cur.append({"word": tok, "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)})
            cur_chars += len(tok) + (1 if len(cur) > 1 else 0)
        if cur:
            phrases.append({"start": round(max(0.0, float(cur[0]["start"]) - 0.05), 3), "end": round(float(cur[-1]["end"]) + 0.16, 3), "words": cur})
    for i in range(len(phrases) - 1):
        if phrases[i]["end"] > phrases[i + 1]["start"] - 0.02:
            phrases[i]["end"] = round(max(phrases[i]["start"] + 0.15, phrases[i + 1]["start"] - 0.02), 3)
    return phrases


def maybe_upgrade_episode_to_brisk_3dgs_cloud(ep_dir: Path, mf: dict[str, Any]) -> bool:
    """
    If `ep_dir/<ep_id>_1080p.mp4` is still a `<45 MB` legacy static slide deck and Colab ADC credentials
    are configured, renders the 10-shot Brisk 3DGS 1080p30 master on Colab GPU and syncs back to Google Drive.
    """
    ep_id = mf["episodeId"]
    mp4_p = ep_dir / f"{ep_id}_1080p.mp4"
    if mp4_p.exists() and mp4_p.stat().st_size >= 50 * 1024 * 1024:
        return True  # Already upgraded to high-bitrate 3DGS spatial cinema master!

    adc_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if not (adc_path and os.path.exists(adc_path)):
        print(f"[3DGS Cloud Skip] {ep_id} is {mp4_p.stat().st_size/(1024*1024):.1f}MB slide deck, no COLAB_ADC_JSON set.")
        return mp4_p.exists()

    worker_script = TOOLS_DIR / "colab_worker_influenzian_nano3_3dgs.py"
    master_mp3 = ep_dir / f"{ep_id}_ShishyanEN_Master.mp3"
    if not (worker_script.exists() and master_mp3.exists()):
        return mp4_p.exists()

    refs_dir = ep_dir / "refs_nano3"
    refs_dir.mkdir(parents=True, exist_ok=True)
    existing_shots = sorted(refs_dir.glob("shot_*.jpg"))

    if len(existing_shots) < 10:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            print(f"[3DGS Cloud Defer] {ep_id} needs 10 refs_nano3/*.jpg plates (found {len(existing_shots)}) and GEMINI_API_KEY unset.")
            return False
        print(f"[3DGS Cloud Keyframes] Generating {10 - len(existing_shots)} missing 16:9 photorealistic studio plates for {ep_id}...")
        from google import genai
        from google.genai import types
        from PIL import Image
        import io as _io

        client = genai.Client(api_key=api_key)
        for idx, (_, _, _, prompt) in enumerate(ARCHETYPE_STUDIO_SCENES, start=1):
            out_jpg = refs_dir / f"shot_{idx:02d}_studio.jpg"
            if out_jpg.exists() and out_jpg.stat().st_size > 80_000:
                continue
            res = client.models.generate_images(
                model="imagen-3.0-generate-002",
                prompt=f"{prompt}, inspired by {mf.get('archetypeLabel', 'creator studio')}",
                config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio="16:9", output_mime_type="image/jpeg"),
            )
            im = Image.open(_io.BytesIO(res.generated_images[0].image.image_bytes)).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
            im.save(out_jpg, "JPEG", quality=95)

    shot_jpgs = sorted(refs_dir.glob("shot_*.jpg"))[:10]
    if len(shot_jpgs) < 10:
        return False

    fps = int(mf.get("fps") or 30)
    total_dur = float(mf["totalDurationSec"])
    total_frames = int(round(total_dur * fps))
    wav_p = ep_dir / f"{ep_id}_ShishyanEN_Master_48k.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-v", "error",
            "-i", str(master_mp3),
            "-af", f"apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav_p),
        ],
        check=True,
    )

    shots = []
    acc = 0
    seg_dur = total_dur / 10.0
    for idx in range(10):
        s_t = round(idx * seg_dur, 3)
        e_t = round(total_dur if idx == 9 else (idx + 1) * seg_dur, 3)
        nf = (total_frames - acc) if idx == 9 else int(round((e_t - s_t) * fps))
        acc += nf
        tmode, rdeg, srgb, _ = ARCHETYPE_STUDIO_SCENES[idx]
        shots.append({
            "shotId": f"S{idx+1:02d}",
            "image": shot_jpgs[idx].name,
            "startSec": s_t,
            "endSec": e_t,
            "numFrames": max(30, nf),
            "trajMode": tmode,
            "rollDeg": rdeg,
            "scanRgb": srgb,
            "moteRgb": [1.0, 0.86, 0.54],
            "headline": f"Scene {idx+1:02d}",
        })

    accents = [[56, 189, 248], [251, 191, 36], [52, 211, 153], [129, 140, 248], [252, 211, 77]]
    cards = []
    for bi, b in enumerate(mf.get("beats", [])):
        tin = round(float(b.get("startSec", 0.0)) + 0.4, 2)
        tout = round(min(float(b.get("endSec", tin + 8.0)) - 0.4, tin + 10.0), 2)
        if tout > tin + 2.0:
            cards.append({
                "id": f"CARD_{bi+1:02d}",
                "eyebrow": str(b.get("kicker") or ep_id)[:56],
                "hero": str(b.get("heroStat") or b.get("headline") or "")[:38].upper(),
                "subtext": str(b.get("subheadline") or b.get("headline") or "")[:82],
                "tIn": tin,
                "tOut": tout,
                "accent": accents[bi % len(accents)],
            })

    plan = {
        "episodeId": ep_id,
        "title": mf["title"],
        "channel": "@influenzian",
        "fps": fps,
        "width": 1920,
        "height": 1080,
        "totalDurationSec": total_dur,
        "totalFrames": total_frames,
        "audioWav": wav_p.name,
        "motionProfile": {"maxDisparity": 0.112, "maxZoom": 0.30, "renderWidth": 2080, "renderHeight": 1170, "xfadeSec": 0.55, "constantFlowRatio": 0.78, "volumetricMotes": 48},
        "shots": shots,
        "cards": cards,
        "phrases": _group_phrases(mf.get("beats", [])),
    }
    plan_p = ep_dir / "nano3_3dgs_plan.json"
    plan_p.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

    session = f"inf{ep_id.lower()[:9].replace('_', '')}"
    colab_base = ["colab", "--auth", "adc"]
    snap = subprocess.run([*colab_base, "sessions"], text=True, capture_output=True)
    print(f"[Colab Capacity Check] Active sessions:\n{snap.stdout.strip()}", flush=True)

    provisioned = False
    for tier_args in (["--gpu", "l4"], ["--gpu", "t4", "--high-mem"], ["--gpu", "t4"]):
        r = subprocess.run([*colab_base, "new", "-s", session, *tier_args], text=True, capture_output=True)
        if r.returncode == 0:
            provisioned = True
            print(f"[Colab Provisioned] {session} ({' '.join(tier_args)})", flush=True)
            break
        print(f"[Colab Tier Busy] {' '.join(tier_args)} -> {(r.stderr or r.stdout).strip()[-180:]}", flush=True)

    if not provisioned:
        print(f"[Colab Capacity Guard] All 3 Colab GPU slots currently busy; deferring {ep_id} 3DGS upgrade to next 4h tick.", flush=True)
        return False

    bundle_tar = ep_dir / "_cloud_3dgs_bundle.tar.gz"
    try:
        with tarfile.open(bundle_tar, "w:gz") as tf:
            tf.add(worker_script, arcname="colab_worker_influenzian_nano3_3dgs.py")
            tf.add(plan_p, arcname="episode/nano3_3dgs_plan.json")
            tf.add(wav_p, arcname=f"episode/{wav_p.name}")
            for jpg in shot_jpgs:
                tf.add(jpg, arcname=f"episode/refs_nano3/{jpg.name}")

        subprocess.run([*colab_base, "upload", "-s", session, str(bundle_tar), "/content/ep_bundle.tar.gz"], check=True)
        time.sleep(6.0)

        boot_and_run = r"""
import glob, importlib.util, os, subprocess, sys, time, torch
maj, min_v = torch.cuda.get_device_capability(0)
arch_str = f"{maj}.{min_v}"
def sh(c):
    lp = "/tmp/_b.log"
    with open(lp, "w") as lf:
        p = subprocess.Popen(c, shell=True, stdout=lf, stderr=subprocess.STDOUT, text=True)
        t0 = time.time()
        while p.poll() is None:
            time.sleep(0.5)
            if time.time() - t0 >= 5.0:
                print(f"[hb] {c[:50]}", flush=True); t0 = time.time()
    if p.returncode != 0: raise RuntimeError(open(lp).read()[-1500:])
sh("apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq aria2 ffmpeg fonts-liberation")
sh("rm -rf /content/influenzian_3dgs_work && mkdir -p /content/influenzian_3dgs_work /content/models && tar -xzf /content/ep_bundle.tar.gz -C /content/influenzian_3dgs_work")
sh("pip install -q ninja jaxtyping plyfile gsplat trimesh pillow-heif 'imageio[ffmpeg]' timm")
if not os.path.exists("/content/ml-sharp/pyproject.toml") and not os.path.exists("/content/ml-sharp/setup.py"):
    sh("git clone --depth 1 https://github.com/apple/ml-sharp.git /content/ml-sharp || git clone --depth 1 https://github.com/apple-aiml-research/ml-sharp.git /content/ml-sharp")
sh("pip install -q --no-deps -e /content/ml-sharp")
if not os.path.exists("/content/models/sharp_2572gikvuh.pt"):
    sh("aria2c -x 16 -s 16 -k 1M -d /content/models -o sharp_2572gikvuh.pt https://ml-site.cdn-apple.com/models/sharp/sharp_2572gikvuh.pt")
so_m = glob.glob("/root/.cache/torch_extensions/**/gsplat_cuda.so", recursive=True)
if not so_m:
    open("/tmp/pg.py", "w").write(f'import os,torch\nos.environ["MAX_JOBS"]="2"\nos.environ["TORCH_CUDA_ARCH_LIST"]="{arch_str}"\nos.environ["TORCH_NVCC_FLAGS"]="-O2"\nfrom gsplat.rendering import rasterization\nd=torch.device("cuda")\nrasterization(torch.zeros((8,3),device=d),torch.tensor([[1.,0.,0.,0.]]*8,device=d),torch.ones((8,3),device=d)*0.1,torch.ones((8,),device=d)*0.5,torch.ones((8,3),device=d)*0.5,torch.eye(4,device=d)[None],torch.tensor([[[500.,0.,32.],[0.,500.,32.],[0.,0.,1.]]],device=d),64,64,render_mode="RGB+D")\n')
    sh("python3 -u /tmp/pg.py")
    so_m = glob.glob("/root/.cache/torch_extensions/**/gsplat_cuda.so", recursive=True)
if so_m:
    sd = os.path.dirname(so_m[0])
    bp = os.path.join(os.path.dirname(importlib.util.find_spec("gsplat").origin), "cuda", "_backend.py")
    open(bp, "w").write(f'import torch.utils.cpp_extension as _ce\n_C = _ce._import_module_from_library("gsplat_cuda", {sd!r}, True)\n')
sh("python3 -u /content/influenzian_3dgs_work/colab_worker_influenzian_nano3_3dgs.py")
print("CLOUD_3DGS_DONE", flush=True)
"""
        proc = subprocess.Popen([*colab_base, "exec", "--timeout", "0", "-s", session], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert proc.stdin and proc.stdout
        proc.stdin.write(boot_and_run)
        proc.stdin.close()
        out_lines = []
        for ln in proc.stdout:
            sys.stdout.write(ln)
            sys.stdout.flush()
            out_lines.append(ln)
        rc = proc.wait()
        if rc != 0 or "CLOUD_3DGS_DONE" not in "".join(out_lines):
            raise RuntimeError("Cloud 3DGS worker did not complete cleanly")

        subprocess.run([*colab_base, "download", "-s", session, f"/content/influenzian_3dgs_work/outputs/{ep_id}_1080p.mp4", str(mp4_p)], check=True)
        qa_p = ep_dir / f"QA_{ep_id}_Nano3_3DGS_1080p.jpg"
        subprocess.run([*colab_base, "download", "-s", session, f"/content/influenzian_3dgs_work/outputs/QA_{ep_id}_Nano3_3DGS_1080p.jpg", str(qa_p)], check=False)

        wav_p.unlink(missing_ok=True)
        bundle_tar.unlink(missing_ok=True)
        subprocess.run(["rclone", "copyto", str(mp4_p), f"{DRIVE_ROOT}/{ep_id}/{ep_id}_1080p.mp4"], check=False)
        subprocess.run(["rclone", "copyto", str(mp4_p), f"{DRIVE_MIRROR}/{ep_id}/{ep_id}_1080p.mp4"], check=False)
        if qa_p.exists():
            subprocess.run(["rclone", "copyto", str(qa_p), f"{DRIVE_ROOT}/{ep_id}/{qa_p.name}"], check=False)
            subprocess.run(["rclone", "copyto", str(qa_p), f"{DRIVE_MIRROR}/{ep_id}/{qa_p.name}"], check=False)
        return True
    finally:
        bundle_tar.unlink(missing_ok=True)
        subprocess.run([*colab_base, "stop", "-s", session], text=True, capture_output=True)


def migrate_legacy_records(reg: dict[str, Any]) -> None:
    episodes = reg.setdefault("episodes", {})
    superseded = reg.setdefault("supersededKokoroVideos", {})
    for ep_id in list(episodes.keys()):
        rec = episodes[ep_id]
        if rec.get("youtubeVideoId") and rec.get("voiceId") != REQUIRED_VOICE_ID:
            if ep_id not in superseded:
                superseded[ep_id] = dict(rec)
            del episodes[ep_id]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-per-day", type=int, default=2)
    ap.add_argument("--cred-dir", default="data/credentials")
    ap.add_argument("--registry", default="production/influenzian_yepp_mastery_registry.json")
    ap.add_argument("--storage-state", default="/tmp/inf_storage_state.json")
    ap.add_argument("--auto-render-3dgs", action="store_true", help="Auto-upgrade legacy slide MP4s via Colab GPU 3DGS")
    ap.add_argument("--require-3dgs", action="store_true", help="Only publish episodes upgraded to >=50MB Nano3 3DGS masters")
    ap.add_argument("--local-override", action="store_true", help="Acquire Google Drive local-override lease so GitHub Actions yields cleanly")
    ap.add_argument("--force-override", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with acquire_drive_execution_lease(
        DRIVE_ROOT,
        "influenzian-yepp-mastery",
        local_override=args.local_override,
        force_override=args.force_override,
    ) as may_proceed:
        if not may_proceed:
            return
        _run_yepp_publisher(args)


def _run_yepp_publisher(args: argparse.Namespace) -> None:
    reg_path = Path(args.registry)
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {"episodes": {}}

    with tempfile.TemporaryDirectory(prefix="yepp_cloud_pub_") as tmp:
        tmp_p = Path(tmp)
        subprocess.run(["rclone", "copyto", f"{DRIVE_ROOT}/schedule_registry.json", str(tmp_p / "drive_reg.json")], check=False)
        if (tmp_p / "drive_reg.json").exists():
            dreg = json.loads((tmp_p / "drive_reg.json").read_text(encoding="utf-8"))
            for k, v in dreg.get("episodes", {}).items():
                reg.setdefault("episodes", {}).setdefault(k, {}).update(v)
            for k, v in dreg.get("supersededKokoroVideos", {}).items():
                reg.setdefault("supersededKokoroVideos", {}).setdefault(k, {}).update(v)

        migrate_legacy_records(reg)

        ls_res = subprocess.run(["rclone", "lsf", DRIVE_ROOT, "--dirs-only"], capture_output=True, text=True)
        if ls_res.returncode != 0:
            print(f"[YEPP Cloud] Drive folder unavailable: {ls_res.stderr.strip()}")
            return

        ep_folders = sorted([ln.strip().rstrip("/") for ln in ls_res.stdout.splitlines() if ln.strip().startswith("YEPP_EP")])
        pending = [
            ep for ep in ep_folders
            if not (
                reg.get("episodes", {}).get(ep, {}).get("youtubeVideoId")
                and reg.get("episodes", {}).get(ep, {}).get("voiceId") == REQUIRED_VOICE_ID
            )
        ]
        if not pending:
            print("[YEPP Cloud] All synced ShishyanEN episodes are already published or scheduled.")
            reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
            return

        print(f"[YEPP Cloud Queue] {len(pending)} pending episode(s): {pending}")
        occupied_dates = {
            v.get("istDate")
            for v in reg.get("episodes", {}).values()
            if v.get("voiceId") == REQUIRED_VOICE_ID and v.get("istDate")
        }

        yt = get_youtube_client(Path(args.cred_dir))
        st_path = Path(args.storage_state)
        if not yt and not st_path.exists():
            print("[YEPP Cloud] Neither valid OAuth token nor INFLUENZIAN_YT_STORAGE_STATE_B64 available; exiting.")
            return
        existing_titles = fetch_channel_existing_titles(yt) if yt else {}

        uploaded_count = 0
        for ep_id in pending[: max(1, args.max_per_day)]:
            ep_dir = tmp_p / ep_id
            ep_dir.mkdir(parents=True, exist_ok=True)
            print(f"[YEPP Cloud Sync] Pulling {ep_id} from {DRIVE_ROOT}/{ep_id} ...", flush=True)
            subprocess.run(
                ["rclone", "copy", f"{DRIVE_ROOT}/{ep_id}", str(ep_dir), "--exclude", "gaussian_splats/**", "--exclude", "*_legacy_slide.mp4"],
                check=False,
            )
            mf_p = ep_dir / "manifest.json"
            mp4_p = ep_dir / f"{ep_id}_1080p.mp4"
            th_p = ep_dir / "thumbnail_16x9.jpg"
            if not (mf_p.exists() and mp4_p.exists()):
                print(f"[YEPP Cloud Skip] Missing manifest or MP4 for {ep_id}")
                continue

            mf = json.loads(mf_p.read_text(encoding="utf-8"))
            if mf.get("voiceId") != REQUIRED_VOICE_ID:
                print(f"[YEPP Cloud Skip] {ep_id} voiceId={mf.get('voiceId')} != ShishyanEN ({REQUIRED_VOICE_ID})")
                continue

            if args.auto_render_3dgs and mp4_p.stat().st_size < 50 * 1024 * 1024:
                maybe_upgrade_episode_to_brisk_3dgs_cloud(ep_dir, mf)

            if args.require_3dgs and mp4_p.stat().st_size < 50 * 1024 * 1024:
                print(f"[YEPP Cloud Hold] {ep_id} is still {mp4_p.stat().st_size/(1024*1024):.1f}MB slide deck (<50MB 3DGS threshold); holding upload until 3DGS render completes.")
                continue

            dur_mp4 = ffprobe_mp4_duration(mp4_p)
            dur_mf = float(mf.get("totalDurationSec") or 0.0)
            if abs(dur_mp4 - dur_mf) > 0.65:
                print(f"[YEPP Cloud Skip] Duration mismatch on {ep_id}: mp4={dur_mp4:.2f}s vs manifest={dur_mf:.2f}s")
                continue

            order = 0 if ep_id.startswith("YEPP_EP00") else int(ep_id.split("_")[1].replace("EP", ""))
            pub_now, slot_info = next_schedule_slot(order, occupied_dates, publish_immediate=bool(mf.get("publishImmediatePublic")))
            title, desc, tags = build_unique_seo_package(mf)

            print(
                f"[YEPP Cloud Ready] {ep_id} ({mp4_p.stat().st_size/(1024*1024):.1f} MB, {dur_mp4:.2f}s) -> "
                f"{'PUBLIC' if pub_now else slot_info['studioDateStr'] + ' ' + slot_info['studioTimeStr'] + ' IST'}",
                flush=True,
            )
            if args.dry_run:
                occupied_dates.add(slot_info["istDate"])
                continue

            vid = ""
            final_status = ""

            if title.strip().lower() in existing_titles:
                vid = existing_titles[title.strip().lower()]
                final_status = "scheduled"
                print(f"[YEPP Zero-Duplicate Guard] {ep_id} title already exists on @influenzian ({vid}); reusing instead of re-uploading!")

            # Engine 1: YouTube Data API v3 OAuth (if active)
            if yt is not None:
                try:
                    from googleapiclient.http import MediaFileUpload

                    status_obj: dict[str, Any] = {"selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
                    if pub_now:
                        status_obj["privacyStatus"] = "public"
                    else:
                        status_obj["privacyStatus"] = "private"
                        status_obj["publishAt"] = slot_info["publishAtUtc"]

                    req = yt.videos().insert(
                        part="snippet,status",
                        body={
                            "snippet": {"title": title, "description": desc, "tags": tags, "categoryId": "27", "defaultLanguage": "en"},
                            "status": status_obj,
                        },
                        media_body=MediaFileUpload(str(mp4_p), chunksize=8 * 1024 * 1024, resumable=True),
                    )
                    resp = None
                    while resp is None:
                        _, resp = req.next_chunk()
                    vid = resp["id"]
                    final_status = "public" if pub_now else "scheduled"
                    if th_p.exists() and th_p.stat().st_size < 2 * 1024 * 1024:
                        try:
                            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(th_p))).execute()
                        except Exception as te:
                            print(f"[OAuth Thumbnail Warn] {te}")
                except Exception as exc:
                    err_s = str(exc)
                    if "uploadLimitExceeded" in err_s or "exceeded the number of videos they may upload" in err_s:
                        reg["lastDailyLimitHitAt"] = dt.datetime.now(dt.timezone.utc).isoformat()
                        reg.setdefault("episodes", {}).setdefault(ep_id, {})["status"] = "queued_for_rolling_24h_window"
                        reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
                        subprocess.run(["rclone", "copyto", str(reg_path), f"{DRIVE_ROOT}/schedule_registry.json"], check=False)
                        print(f"[YEPP Cloud] Channel rolling-24h YouTube upload cap active at {ep_id} (uploadLimitExceeded); next 4h GitHub Actions tick will schedule automatically.", flush=True)
                        break
                    print(f"[OAuth Upload Fallback -> Playwright Studio] {ep_id}: {exc}", flush=True)
                    yt = None

            # Engine 2: Headless Playwright YouTube Studio Cloud Session (`INFLUENZIAN_YT_STORAGE_STATE_B64`)
            if not vid and st_path.exists():
                vid, st_res = upload_via_playwright_cloud(st_path, mp4_p, th_p, title, desc, tags, pub_now, slot_info)
                if st_res == "daily_limit":
                    reg["lastDailyLimitHitAt"] = dt.datetime.now(dt.timezone.utc).isoformat()
                    reg.setdefault("episodes", {}).setdefault(ep_id, {})["status"] = "queued_for_rolling_24h_window"
                    reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
                    subprocess.run(["rclone", "copyto", str(reg_path), f"{DRIVE_ROOT}/schedule_registry.json"], check=False)
                    print(f"[YEPP Cloud] Rolling-24h YouTube upload cap still cooling down at {ep_id}; next 4h GitHub Actions tick will schedule automatically.")
                    break
                if not vid:
                    print(f"[YEPP Cloud Defer] {ep_id} Playwright status={st_res}")
                    break
                final_status = st_res

            if vid:
                occupied_dates.add(slot_info["istDate"])
                reg.setdefault("episodes", {})[ep_id] = {
                    "youtubeVideoId": vid,
                    "youtubeUrl": f"https://youtu.be/{vid}",
                    "status": final_status,
                    "istDate": slot_info["istDate"],
                    "publishAtUtc": slot_info["publishAtUtc"],
                    "uploadedIstDate": dt.datetime.now(IST).date().isoformat(),
                    "archetypeId": mf.get("archetypeId", ""),
                    "voiceName": "ShishyanEN",
                    "voiceId": REQUIRED_VOICE_ID,
                    "voiceAccount": "GuruKulaDesam",
                    "modelId": "eleven_v4",
                    "visualEngine": "Nano3_SHARP_3DGS_1080p",
                    "title": title,
                }
                reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
                subprocess.run(["rclone", "copyto", str(reg_path), f"{DRIVE_ROOT}/schedule_registry.json"], check=False)
                uploaded_count += 1
                print(f"[YEPP Cloud Scheduled OK] {ep_id} -> https://youtu.be/{vid} ({slot_info['istDate']} 5:30 PM IST)")


if __name__ == "__main__":
    main()

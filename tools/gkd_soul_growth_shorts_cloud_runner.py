#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
100% Cloud-Autonomous Runner for @guru-kula-desam Adult Soul-Growth Shorts
===========================================================================
Runs in GitHub Actions (`ubuntu-latest`) with ZERO dependency on any local PC:
  - Dynamic 10-Category Daily Morning & Evening Peak Schedule:
      Morning Peak (IST): S01 06:00, S02 06:50, S03 07:40, S04 08:30, S07 09:20
      Evening Peak (IST): S05 17:30, S09 18:20, S06 19:05, S08 20:15, S10 21:05
  - Rolling 33-Day (>1 Month) Production Lead:
      - Phase A: Reschedules already-uploaded SCHEDULED Shorts to exact Peak slots (never touches PUBLISHED).
      - Phase B/C: Synthesizes ElevenLabs `eleven_v4` (dual-key dynamic voice mapping + Drive audio cache,
        ZERO synthetic TTS ever) + 31.0s `Outro.wav` tail (<178s), renders in parallel across the
        7-account Colab GPU pool (`tools/colab_7account_pool.py`) with 3.5s provisioning stagger & failover.
      - Phase D: Schedules Drive-ready MP4s via 2-project OAuth rotation + Playwright YouTube Studio overflow.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image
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

from colab_7account_pool import (  # noqa: E402
    COLAB_BIN,
    discover_open_colab_slots,
    provision_pool_session,
)
from gdrive_cloud_lock import acquire_drive_execution_lease, rclone_read_json, rclone_write_json  # noqa: E402

SCRIPTS_DIR = REPO_ROOT / "data" / "gkd_soul_growth_shorts_series"
MANIFEST_IN = SCRIPTS_DIR / "series_manifest.json"
DIYA_OVERLAY = REPO_ROOT / "production" / "shorts_diyas_48_overlay.png"
REMOTE_WORKER = TOOLS_DIR / "remote_soul_growth_shorts_colab_worker.py"
REGISTRY_PATH = REPO_ROOT / "production" / "soul_growth_shorts_registry.json"

DRIVE_SERIES_ROOT = "gdrive:GuruKulaDesam/Assets/Soul_Growth_Shorts_10_Series"
DRIVE_RENDERED = f"{DRIVE_SERIES_ROOT}/Rendered_Core_21_Shorts"
DRIVE_AUDIO_CACHE = f"{DRIVE_SERIES_ROOT}/audio_cache_31s"
DRIVE_SCENES_CACHE = f"{DRIVE_SERIES_ROOT}/scenes_cache_9x16"
DRIVE_REGISTRY = f"{DRIVE_RENDERED}/soul_growth_shorts_registry.json"
DRIVE_TDL_ASSETS = "gdrive:GuruKulaDesam/Assets/tamil-daily-life"
DRIVE_POOL = f"{DRIVE_TDL_ASSETS}/gkd_editorial_artworks_pool"

WORK_ROOT = Path(os.environ.get("SOUL_GROWTH_WORK_ROOT", "/tmp/soul_growth_cloud"))
CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
LEAD_DAYS = 36

TOKEN_CANDIDATES = [
    REPO_ROOT / "data" / "credentials" / "token_gkd_839236964216.json",
    REPO_ROOT / "data" / "credentials" / "token_472322435541.json",
]

# Daily Morning & Evening Peak Slots (IST) — 1 Short from each of the 10 categories every day
SERIES_PEAK_SLOTS = {
    "01_Amman_Kathaigal_Scripts.md": (1, "Amman", "Lotus", "06:00"),
    "02_Azhwar_Kathaigal_Scripts.md": (2, "Azhwar", "GuruKulaDesam", "06:50"),
    "03_Thiruvilaiyadal_Kathaigal_Scripts.md": (3, "Thiruvilaiyadal", "GuruKulaDesam", "07:40"),
    "04_Nayanmar_Kathaigal_Scripts.md": (4, "Nayanmar", "Lotus", "08:30"),
    "07_Pathinen_Purana_Kathaigal_Scripts.md": (7, "Purana", "GuruKulaDesam", "09:20"),
    "05_Devi_Bhagavatam_Kathaigal_Scripts.md": (5, "DeviBhagavatam", "Lotus", "17:30"),
    "09_Queue_Upanishad_Siddhar_Kathaigal_Scripts.md": (9, "UpanishadSiddhar", "GuruKulaDesam", "18:20"),
    "06_Mahabharatam_Kathaigal_Scripts.md": (6, "Mahabharatam", "Lotus", "19:05"),
    "08_Queue_Ramayana_Kathaigal_Scripts.md": (8, "Ramayana", "Lotus", "20:15"),
    "10_Queue_Kanda_Purana_Kathaigal_Scripts.md": (10, "KandaPurana", "Lotus", "21:05"),
}

# Exact filenames for Ep 1..3 already rendered on Drive
LEGACY_MP4_NAMES = {
    "S01E01": "GKD_SoulShort_S01E01_Amman_Madurai_Meenakshi.mp4",
    "S01E02": "GKD_SoulShort_S01E02_Amman_Samayapuram.mp4",
    "S01E03": "GKD_SoulShort_S01E03_Amman_AbhiramiBhattar.mp4",
    "S02E01": "GKD_SoulShort_S02E01_Azhwar_Thirumangai.mp4",
    "S02E02": "GKD_SoulShort_S02E02_Azhwar_Thiruppan.mp4",
    "S02E03": "GKD_SoulShort_S02E03_Azhwar_Kulasekara.mp4",
    "S03E01": "GKD_SoulShort_S03E01_Thiruvilaiyadal_Nakkeerar.mp4",
    "S03E02": "GKD_SoulShort_S03E02_Thiruvilaiyadal_PittukkuMan.mp4",
    "S03E03": "GKD_SoulShort_S03E03_Thiruvilaiyadal_NariPari.mp4",
    "S04E01": "GKD_SoulShort_S04E01_Nayanmar_Poosalar.mp4",
    "S04E02": "GKD_SoulShort_S04E02_Nayanmar_Kannappar.mp4",
    "S04E03": "GKD_SoulShort_S04E03_Nayanmar_KaraikkalAmmaiyar.mp4",
    "S05E01": "GKD_SoulShort_S05E01_DeviBhagavatam_MadhuKaitabha.mp4",
    "S05E02": "GKD_SoulShort_S05E02_DeviBhagavatam_Raktabija.mp4",
    "S05E03": "GKD_SoulShort_S05E03_DeviBhagavatam_Sudarshana.mp4",
    "S06E01": "GKD_SoulShort_S06E01_Mahabharatam_YakshaPrasnam.mp4",
    "S06E02": "GKD_SoulShort_S06E02_Mahabharatam_ViduraVirundhu.mp4",
    "S06E03": "GKD_SoulShort_S06E03_Mahabharatam_KuntiVaram.mp4",
    "S07E01": "GKD_SoulShort_S07E01_Purana_Jadabharata.mp4",
    "S07E02": "GKD_SoulShort_S07E02_Purana_GajendraMoksham.mp4",
    "S07E03": "GKD_SoulShort_S07E03_Purana_IndraAnts.mp4",
    "S08E01": "GKD_SoulShort_S08E01_Ramayana_Sabari.mp4",
    "S08E02": "GKD_SoulShort_S08E02_Ramayana_Guhan.mp4",
    "S08E03": "GKD_SoulShort_S08E03_Ramayana_Vibhishana.mp4",
    "S09E01": "GKD_SoulShort_S09E01_Upanishad_Nachiketa.mp4",
    "S09E02": "GKD_SoulShort_S09E02_Upanishad_TatTvamAsi.mp4",
    "S09E03": "GKD_SoulShort_S09E03_Siddhar_Pattinathar.mp4",
    "S10E01": "GKD_SoulShort_S10E01_KandaPurana_Pranava.mp4",
    "S10E02": "GKD_SoulShort_S10E02_KandaPurana_Surapadman.mp4",
    "S10E03": "GKD_SoulShort_S10E03_KandaPurana_Valli.mp4",
}

PINNED_EP1_DATES = {
    "S01E01": "2026-12-18",
    "S02E01": "2026-12-19",
    "S05E01": "2026-12-19",
    "S09E01": "2026-12-19",
    "S06E01": "2026-12-19",
    "S08E01": "2026-12-19",
    "S10E01": "2026-12-19",
    "S03E01": "2026-12-20",
    "S04E01": "2026-12-20",
    "S07E01": "2026-12-20",
}


def build_dynamic_schedule(mf: dict[str, Any]) -> list[tuple[str, str, int, str, str, str]]:
    """Return [(code, fname, ep_num, target_ist_iso, out_mp4, voice_role)] sorted chronologically."""
    base_ep2 = datetime.date(2026, 12, 20)
    items: list[tuple[str, str, int, str, str, str]] = []
    for s_entry in mf.get("series", []):
        fname = s_entry["file"]
        s_num, short_tag, v_role, hhmm = SERIES_PEAK_SLOTS[fname]
        for ep in s_entry.get("episodes", []):
            ep_num = int(ep["episode_num"])
            code = f"S{s_num:02d}E{ep_num:02d}"
            out_mp4 = LEGACY_MP4_NAMES.get(code, f"GKD_SoulShort_{code}_{short_tag}.mp4")
            if code in PINNED_EP1_DATES:
                if code == "S01E01":
                    target_ist = "2026-12-18T20:30:00+05:30"
                elif code == "S02E01":
                    target_ist = "2026-12-19T14:30:00+05:30"
                else:
                    target_ist = f"{PINNED_EP1_DATES[code]}T{hhmm}:00+05:30"
            else:
                offset = (ep_num - 1) if s_num in (3, 4, 7) else (ep_num - 2)
                day_dt = base_ep2 + datetime.timedelta(days=offset)
                target_ist = f"{day_dt.isoformat()}T{hhmm}:00+05:30"
            items.append((code, fname, ep_num, target_ist, out_mp4, v_role))
    items.sort(key=lambda x: (x[3], x[0]))
    return items


def discover_elevenlabs_keys() -> list[dict[str, Any]]:
    """Inspect all ElevenLabs keys and dynamically map Lotus & GuruKulaDesam/ShishyanTM voice IDs."""
    env_vals = dict(os.environ)
    for env_p in (REPO_ROOT / ".env", Path("/home/shishyan/GuruKulaDesam_Local/.env")):
        if env_p.exists():
            for ln in env_p.read_text(encoding="utf-8").splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    k, v = ln.split("=", 1)
                    env_vals.setdefault(k.strip(), v.strip().strip("\"'"))
    keys_info: list[dict[str, Any]] = []
    for kname in ("ELEVENLABS_GURUKULADESAM_API_KEY", "ELEVENLABS_API_KEY", "ELEVENLABS_FALLBACK_API_KEY", "ELEVENLABS_WOMEN_API_KEY"):
        k = env_vals.get(kname, "").strip()
        if not k:
            continue
        try:
            req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k})
            with urllib.request.urlopen(req, timeout=15) as r:
                sub = json.loads(r.read().decode("utf-8"))
            rem = int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0))
            req_v = urllib.request.Request("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": k})
            with urllib.request.urlopen(req_v, timeout=15) as rv:
                vs = json.loads(rv.read().decode("utf-8")).get("voices", [])
            vmap = {v["name"]: v["voice_id"] for v in vs}
            lotus_id = vmap.get("Lotus") or ""
            gkd_id = vmap.get("GuruKulaDesam") or vmap.get("ShishyanTM") or ""
            print(f"[ElevenLabs] {kname} ({sub.get('tier')}) rem={rem} Lotus={lotus_id} Male={gkd_id}", flush=True)
            keys_info.append({"name": kname, "key": k, "rem": rem, "Lotus": lotus_id, "GuruKulaDesam": gkd_id})
        except Exception as exc:
            print(f"[ElevenLabs] {kname} check failed: {exc}", flush=True)
    return keys_info


def get_oauth_clients() -> list[tuple[str, Any]]:
    clients = []
    for p in TOKEN_CANDIDATES:
        if not p.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(p))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                p.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
            if items and items[0]["id"] == CHANNEL_ID:
                clients.append((p.name, yt))
                print(f"[OAuth] Ready: {p.name}", flush=True)
        except Exception as exc:
            print(f"[OAuth Skip] {p.name}: {str(exc)[:80]}", flush=True)
    return clients


def load_merged_registry() -> dict[str, Any]:
    local_reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8")) if REGISTRY_PATH.exists() else {"channel_id": CHANNEL_ID, "episodes": {}}
    drive_reg = rclone_read_json(DRIVE_REGISTRY)
    if drive_reg and isinstance(drive_reg.get("episodes"), dict):
        for k, v in drive_reg["episodes"].items():
            if k not in local_reg["episodes"]:
                local_reg["episodes"][k] = v
    return local_reg


def save_merged_registry(reg: dict[str, Any]) -> None:
    # Concurrent render + upload-resume runs: never lose a video_id already recorded on Drive.
    try:
        drive_reg = rclone_read_json(DRIVE_REGISTRY)
        if drive_reg and isinstance(drive_reg.get("episodes"), dict):
            for k, v in drive_reg["episodes"].items():
                mine = reg["episodes"].get(k)
                if v.get("video_id") and (not mine or not mine.get("video_id")):
                    reg["episodes"][k] = v
    except Exception:
        pass
    reg["updated_at_ist"] = datetime.datetime.now(IST).isoformat(timespec="seconds")
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rclone_write_json(DRIVE_REGISTRY, reg)


def ensure_cloud_cues(cues_dir: Path) -> dict[str, Path]:
    cues_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = cues_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    cues = {
        "intro": cues_dir / "cue_intro.wav",
        "interlude": cues_dir / "cue_interlude.wav",
        "bg": cues_dir / "cue_bg.wav",
        "outro": cues_dir / "cue_outro_31s.wav",
    }
    if not cues["outro"].exists():
        for name in ("Intro.wav", "Interlude.wav", "Background.wav", "Outro.wav"):
            if not (raw_dir / name).exists():
                subprocess.run(["rclone", "copyto", f"{DRIVE_TDL_ASSETS}/{name}", str(raw_dir / name)], check=True)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(raw_dir / "Intro.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:4.5,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.15,afade=t=out:st=3.2:d=1.3,loudnorm=I=-19:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(cues["intro"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(raw_dir / "Interlude.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:3.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.4,afade=t=out:st=2.6:d=1.0,loudnorm=I=-19:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(cues["interlude"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(raw_dir / "Background.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-18:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(cues["bg"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(raw_dir / "Outro.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=72.0:103.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.0,afade=t=out:st=29.0:d=2.6,loudnorm=I=-16.5:TP=-1.8:LRA=9", "-c:a", "pcm_s16le", str(cues["outro"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return cues


def _schedule_short_via_studio_playwright_impl(
    storage_state_path: Path,
    video_path: Path,
    title: str,
    description: str,
    target_dt: datetime.datetime,
) -> tuple[str, str]:
    """Zero-API-quota Playwright YouTube Studio Scheduled Short uploader."""
    from playwright.sync_api import sync_playwright

    if not storage_state_path.exists():
        return "", "missing_storage_state"
    date_ui = target_dt.strftime("%b %-d, %Y")
    time_ui = target_dt.strftime("%-I:%M %p")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled", "--disable-dev-shm-usage", "--mute-audio"])
        ctx = browser.new_context(storage_state=str(storage_state_path), viewport={"width": 1600, "height": 1000}, timezone_id="Asia/Kolkata")
        page = ctx.new_page()
        try:
            page.goto(f"https://studio.youtube.com/channel/{CHANNEL_ID}", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(4500)
            if "accounts.google.com" in page.url or "ServiceLogin" in page.url:
                return "", "cookie_expired"
            page.locator("#upload-icon, ytcp-button#upload-button, #create-icon").first.click()
            page.wait_for_timeout(1200)
            up_item = page.locator("#text-item-0, tp-yt-paper-item:has-text('Upload videos')").first
            if up_item.count() > 0 and up_item.is_visible():
                up_item.click()
                page.wait_for_timeout(1500)
            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})

            def find_picker(node: dict[str, Any]) -> int | None:
                if node.get("nodeName") == "INPUT":
                    attrs = node.get("attributes", [])
                    amap = {attrs[i]: attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}
                    if amap.get("type") == "file":
                        return node.get("nodeId")
                for ch in node.get("children", []) + node.get("shadowRoots", []):
                    r = find_picker(ch)
                    if r:
                        return r
                return None

            nid = find_picker(doc["root"])
            if not nid:
                return "", "no_picker"
            cdp.send("DOM.setFileInputFiles", {"files": [str(video_path.resolve())], "nodeId": nid})
            for _ in range(30):
                page.wait_for_timeout(2000)
                dlg_txt = page.locator("ytcp-uploads-dialog").inner_text() if page.locator("ytcp-uploads-dialog").count() else ""
                if "daily upload limit" in dlg_txt.lower():
                    return "", "daily_limit"
                if "verify it" in dlg_txt.lower():
                    return "", "verify_challenge"
                tloc = page.locator("ytcp-video-title #textbox, #title-textarea #textbox")
                if tloc.count() > 0 and tloc.first.is_visible():
                    break
            else:
                return "", "details_timeout"

            video_id = ""
            for _ in range(15):
                hrefs = page.evaluate("() => Array.from(document.querySelectorAll('ytcp-uploads-dialog a, ytcp-video-info a')).map(a => a.href).filter(h => h.includes('youtu.be/'))")
                for h in hrefs:
                    m = re.search(r"youtu\.be/([A-Za-z0-9_-]{11})", h)
                    if m:
                        video_id = m.group(1)
                        break
                if video_id:
                    break
                page.wait_for_timeout(1200)

            tbox = page.locator("ytcp-video-title #textbox, #title-textarea #textbox").first
            tbox.click()
            page.keyboard.press("Control+A")
            tbox.fill(title[:98])
            dbox = page.locator("ytcp-video-description #textbox, #description-textarea #textbox").first
            dbox.click()
            page.keyboard.press("Control+A")
            dbox.fill(description[:4900])
            page.evaluate("() => { const r = document.querySelector(\"tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']\"); if (r) r.click(); }")
            for _ in range(3):
                page.locator("#next-button").first.click()
                page.wait_for_timeout(1400)
            sched_btn = page.locator("#schedule-radio-button, tp-yt-paper-radio-button[name='SCHEDULE'], #second-container-expand-button")
            if sched_btn.count() > 0:
                sched_btn.first.scroll_into_view_if_needed()
                sched_btn.first.click()
                page.wait_for_timeout(1000)
            dt_trig = page.locator("ytcp-date-picker #datepicker-trigger, ytcp-text-dropdown-trigger#datepicker-trigger").first
            if dt_trig.count() > 0 and dt_trig.is_visible():
                dt_trig.click()
                page.wait_for_timeout(800)
                di = page.locator("ytcp-date-picker tp-yt-paper-dialog input, tp-yt-paper-input input").first
                if di.count() > 0 and di.is_visible():
                    di.click()
                    page.keyboard.press("Control+A")
                    di.fill(date_ui)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(800)
            ti = page.locator("ytcp-datetime-picker #time-of-day-container input, ytcp-form-input-container#time-of-day-container input").first
            if ti.count() > 0 and ti.is_visible():
                ti.click()
                page.keyboard.press("Control+A")
                ti.fill(time_ui)
                page.keyboard.press("Enter")
                page.wait_for_timeout(800)
            for _ in range(90):
                ptxt = page.evaluate("() => { const e = document.querySelector('ytcp-video-upload-progress'); return e ? (e.innerText||'').trim() : ''; }")
                if "Uploading " not in ptxt:
                    break
                page.wait_for_timeout(2000)
            page.locator("#done-button").first.click()
            page.wait_for_timeout(5000)
            return video_id, ("SCHEDULED" if video_id else "scheduled_no_id")
        finally:
            browser.close()



def schedule_short_via_studio_playwright(*a: Any, **kw: Any) -> tuple[str, str]:
    """Never let a Studio UI failure (timeout/selector/cookie) abort the whole render run."""
    try:
        return _schedule_short_via_studio_playwright_impl(*a, **kw)
    except Exception as exc:
        return "", f"studio_error:{type(exc).__name__}:{str(exc)[:80]}"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-renders", type=int, default=15)
    ap.add_argument("--max-episode", type=int, default=31)
    ap.add_argument("--time-budget-min", type=int, default=58)
    ap.add_argument("--reschedule-only", action="store_true")
    ap.add_argument("--schedule-only", action="store_true", help="Only upload/schedule Drive-ready MP4s (no rendering); auto-resumes when YouTube quota is available")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    run_start = time.monotonic()

    mf = json.loads(MANIFEST_IN.read_text(encoding="utf-8"))
    schedule = build_dynamic_schedule(mf)
    now_ist = datetime.datetime.now(IST)
    horizon_dt = now_ist + datetime.timedelta(days=LEAD_DAYS)
    horizon_items = [
        it for it in schedule
        if it[2] <= args.max_episode and datetime.datetime.fromisoformat(it[3]) <= horizon_dt
    ]

    with acquire_drive_execution_lease(f"{DRIVE_SERIES_ROOT}/upload_resume" if args.schedule_only else DRIVE_SERIES_ROOT, "gkd_soul_growth_shorts_upload" if args.schedule_only else "gkd_soul_growth_shorts") as has_lease:
        if not has_lease:
            print("[Lease] Active local/cloud run holds lease; yielding cleanly.", flush=True)
            return

        reg = load_merged_registry()
        if args.dry_run:
            print(f"[Dry-Run] Manifest={mf.get('total_episodes')} eps | Horizon({LEAD_DAYS}d)={len(horizon_items)} slots | Registry={len(reg.get('episodes', {}))}", flush=True)
            get_oauth_clients()
            discover_elevenlabs_keys()
            slots = discover_open_colab_slots()
            print(f"[Dry-Run] Open Colab slots across 7 accounts: {len(slots)}/15", flush=True)
            return

        clients = get_oauth_clients()
        now_utc = datetime.datetime.now(datetime.timezone.utc)

        # Phase A: Reschedule existing SCHEDULED videos into Morning & Evening Peak slots
        for code, _, _, target_ist, _, _ in horizon_items:
            ep = reg["episodes"].get(code)
            if not ep or ep.get("status") != "SCHEDULED" or not ep.get("video_id"):
                continue
            existing_utc_str = ep.get("publish_at_utc", "")
            if existing_utc_str:
                try:
                    if datetime.datetime.fromisoformat(existing_utc_str.replace("Z", "+00:00")) <= now_utc:
                        ep["status"] = "PUBLISHED"
                        save_merged_registry(reg)
                        continue
                except Exception:
                    pass
            orig_dt = datetime.datetime.fromisoformat(target_ist)
            orig_utc = orig_dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if existing_utc_str == orig_utc:
                continue
            target_dt = orig_dt
            if target_dt < now_ist + datetime.timedelta(minutes=30):
                target_dt = now_ist + datetime.timedelta(minutes=35)
            target_utc = target_dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if existing_utc_str == target_utc:
                continue
            vid = ep["video_id"]
            for tname, yt in clients:
                try:
                    items = yt.videos().list(part="snippet,status", id=vid).execute().get("items", [])
                    if not items:
                        break
                    if items[0]["status"].get("privacyStatus") == "public":
                        ep["status"] = "PUBLISHED"
                        save_merged_registry(reg)
                        break
                    snip = items[0]["snippet"]
                    yt.videos().update(
                        part="snippet,status",
                        body={
                            "id": vid,
                            "snippet": {
                                "title": snip["title"],
                                "description": snip["description"],
                                "tags": snip.get("tags", []),
                                "categoryId": snip.get("categoryId", "27"),
                                "defaultLanguage": snip.get("defaultLanguage", "ta"),
                            },
                            "status": {"privacyStatus": "private", "publishAt": target_utc, "selfDeclaredMadeForKids": False},
                        },
                    ).execute()
                    ep["publish_date_ist"] = target_dt.isoformat(timespec="seconds")
                    ep["publish_at_utc"] = target_utc
                    save_merged_registry(reg)
                    print(f"[Phase A] Rescheduled {code} ({vid}) -> {ep['publish_date_ist']}", flush=True)
                    break
                except HttpError as he:
                    if "quotaExceeded" in str(he):
                        continue
                    print(f"[Phase A Warn] {code}: {he}", flush=True)
                    break

        if args.reschedule_only:
            return

        def schedule_drive_ready_mp4s() -> bool:
            """Schedule any Drive-ready unscheduled MP4s; returns True if YouTube quota is exhausted."""
            drive_files_now = set(subprocess.check_output(["rclone", "lsf", DRIVE_RENDERED], text=True).splitlines())
            out_dir = WORK_ROOT / "rendered"
            out_dir.mkdir(parents=True, exist_ok=True)
            now_ist_loc = datetime.datetime.now(IST)
            st_path = Path("/tmp/gkd_storage_state.json")
            for code, fname, ep_num, target_ist, out_mp4, _ in horizon_items:
                ep = reg["episodes"].get(code, {})
                if ep.get("status") in ("SCHEDULED", "PUBLISHED") and ep.get("video_id"):
                    continue
                if out_mp4 not in drive_files_now:
                    continue
                local_mp4 = out_dir / out_mp4
                if not local_mp4.exists():
                    subprocess.run(["rclone", "copyto", f"{DRIVE_RENDERED}/{out_mp4}", str(local_mp4)], check=True)
                s_entry = next(s for s in mf["series"] if s["file"] == fname)
                ep_entry = next(e for e in s_entry["episodes"] if e["episode_num"] == ep_num)
                title = ep_entry["yt_title"][:98]
                if "#Shorts" not in title:
                    title = (title[:90] + " #Shorts").strip()
                desc = ep_entry["yt_description"].strip() + "\n\n#Shorts #குருகுலதேசம் #GuruKulaDesam"
                target_dt = datetime.datetime.fromisoformat(target_ist)
                if target_dt < now_ist_loc + datetime.timedelta(minutes=30):
                    target_dt = now_ist_loc + datetime.timedelta(minutes=35)
                utc_iso = target_dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                uploaded = False
                for tname, yt in clients:
                    try:
                        body = {
                            "snippet": {"title": title, "description": desc, "tags": ep_entry["tags"][:15], "categoryId": "27", "defaultLanguage": "ta", "defaultAudioLanguage": "ta"},
                            "status": {"privacyStatus": "private", "publishAt": utc_iso, "selfDeclaredMadeForKids": False},
                        }
                        media = MediaFileUpload(str(local_mp4), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
                        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                        resp = None
                        while resp is None:
                            _, resp = req.next_chunk()
                        vid = resp["id"]
                        ep.update({"video_id": vid, "youtube_url": f"https://youtube.com/shorts/{vid}", "publish_date_ist": target_dt.isoformat(timespec="seconds"), "publish_at_utc": utc_iso, "status": "SCHEDULED", "token_used": tname})
                        reg["episodes"][code] = ep
                        save_merged_registry(reg)
                        print(f"[Phase D OAuth] SCHEDULED {code} via {tname}: {ep['youtube_url']} @ {ep['publish_date_ist']}", flush=True)
                        uploaded = True
                        break
                    except HttpError as he:
                        if any(k in str(he) for k in ("quotaExceeded", "uploadLimitExceeded")):
                            continue
                        raise
                if not uploaded and st_path.exists():
                    vid, st_res = schedule_short_via_studio_playwright(st_path, local_mp4, title, desc, target_dt)
                    if vid:
                        ep.update({"video_id": vid, "youtube_url": f"https://youtube.com/shorts/{vid}", "publish_date_ist": target_dt.isoformat(timespec="seconds"), "publish_at_utc": utc_iso, "status": "SCHEDULED", "token_used": "studio_playwright"})
                        reg["episodes"][code] = ep
                        save_merged_registry(reg)
                        print(f"[Phase D Studio] SCHEDULED {code}: {ep['youtube_url']} @ {ep['publish_date_ist']}", flush=True)
                        uploaded = True
                    else:
                        print(f"[Phase D Studio] Stopped at {code}: {st_res}", flush=True)
                if not uploaded:
                    print(f"[Phase D] Upload cap reached at {code}; remaining MP4s stay safe on Drive.", flush=True)
                    return True
            return False

        yt_quota_exhausted = schedule_drive_ready_mp4s()
        if args.schedule_only:
            print(f"[Upload-Resume] done; quota_exhausted={yt_quota_exhausted}", flush=True)
            return

        # Phase B & C: Multi-wave sharded rendering within time budget
        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        cues = ensure_cloud_cues(WORK_ROOT / "cues")
        pool_dir = WORK_ROOT / "pool"
        pool_dir.mkdir(parents=True, exist_ok=True)
        if len(list(pool_dir.glob("*.jpg"))) < 20:
            subprocess.run(["rclone", "copy", DRIVE_POOL, str(pool_dir)], check=True)
        pool_files = sorted(pool_dir.glob("*.jpg"))
        from build_soul_growth_core21_pipeline import build_audio_mix  # reuse exact 31.0s mix!

        keys_info = discover_elevenlabs_keys()
        wave_num = 0
        while (time.monotonic() - run_start) < args.time_budget_min * 60:
            wave_num += 1
            drive_files = set(subprocess.check_output(["rclone", "lsf", DRIVE_RENDERED], text=True).splitlines())
            audio_cache_files = set(subprocess.check_output(["rclone", "lsf", DRIVE_AUDIO_CACHE], text=True).splitlines()) if subprocess.run(["rclone", "lsf", DRIVE_AUDIO_CACHE], capture_output=True).returncode == 0 else set()

            candidates = []
            for code, fname, ep_num, target_ist, out_mp4, v_role in horizon_items:
                ep = reg["episodes"].get(code, {})
                if ep.get("status") in ("SCHEDULED", "PUBLISHED") and ep.get("video_id"):
                    continue
                if out_mp4 not in drive_files:
                    candidates.append((code, fname, ep_num, target_ist, out_mp4, v_role))
                    if len(candidates) >= args.max_renders:
                        break

            if not candidates:
                print(f"[COMPLETE] All {len(horizon_items)}/{len(horizon_items)} episodes rendered on Google Drive!", flush=True)
                break

            jobs = []
            for code, fname, ep_num, _, out_mp4, v_role in candidates:
                s_entry = next(s for s in mf["series"] if s["file"] == fname)
                ep_entry = next(e for e in s_entry["episodes"] if e["episode_num"] == ep_num)
                ep_dir = WORK_ROOT / code
                ep_dir.mkdir(parents=True, exist_ok=True)
                audio_m4a = ep_dir / f"{code}_audio.m4a"
                timing_json = ep_dir / f"{code}_timings.json"

                if not audio_m4a.exists() and f"{code}_audio.m4a" in audio_cache_files and f"{code}_timings.json" in audio_cache_files:
                    subprocess.run(["rclone", "copyto", f"{DRIVE_AUDIO_CACHE}/{code}_audio.m4a", str(audio_m4a)], check=True)
                    subprocess.run(["rclone", "copyto", f"{DRIVE_AUDIO_CACHE}/{code}_timings.json", str(timing_json)], check=True)

                if not (audio_m4a.exists() and timing_json.exists()):
                    char_need = sum(len(ep_entry["acts"][f"act{i}"]) for i in range(1, 5)) + 50
                    chosen = next((k for k in sorted(keys_info, key=lambda x: -x["rem"]) if k["rem"] >= char_need and k.get(v_role)), None)
                    if not chosen:
                        print(f"[Out of ElevenLabs Credits] {code} needs {char_need} chars; stopping TTS.", flush=True)
                        continue
                    audio_m4a, clauses, dur = build_audio_mix(code, chosen[v_role], ep_entry["acts"], chosen["key"], cues, ep_dir)
                    chosen["rem"] -= char_need
                    subprocess.run(["rclone", "copyto", str(audio_m4a), f"{DRIVE_AUDIO_CACHE}/{code}_audio.m4a"], check=False)
                    subprocess.run(["rclone", "copyto", str(timing_json), f"{DRIVE_AUDIO_CACHE}/{code}_timings.json"], check=False)
                else:
                    tdata = json.loads(timing_json.read_text(encoding="utf-8"))
                    clauses, dur = tdata["clauses"], tdata["duration"]

                scene_rels = []
                for si in range(1, 7):
                    sc_name = f"{code}_sc{si:02d}.jpg"
                    sc_p = WORK_ROOT / "scenes" / sc_name
                    sc_p.parent.mkdir(parents=True, exist_ok=True)
                    if not sc_p.exists():
                        subprocess.run(["rclone", "copyto", f"{DRIVE_SCENES_CACHE}/{sc_name}", str(sc_p)], capture_output=True)
                    if not sc_p.exists():
                        digest = int(hashlib.sha256(f"{code}|{si}".encode()).hexdigest(), 16)
                        im = Image.open(pool_files[digest % len(pool_files)]).convert("RGB")
                        w, h = im.size
                        tw = int(h * 9 / 16)
                        if tw <= w:
                            im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
                        im.resize((768, 1376), Image.Resampling.LANCZOS).save(sc_p, "JPEG", quality=92)
                    scene_rels.append(f"scenes/{sc_name}")

                series_part = ep_entry["top_header"].split("|")[-1].strip() if "|" in ep_entry["top_header"] else ep_entry["top_header"]
                ep_title_clean = re.sub(r"\s*#Shorts\s*$", "", ep_entry["yt_title"]).strip()
                jobs.append({
                    "code": code,
                    "out_mp4": out_mp4,
                    "header_series": f"குரு குல தேசம் • {series_part}",
                    "header_title": ep_title_clean[:56],
                    "duration": dur,
                    "audio_rel": f"audio/{code}_audio.m4a",
                    "scene_rels": scene_rels,
                    "clauses": clauses,
                })

            if not jobs:
                print("[Out of ElevenLabs Credits] No more episodes can be voiced right now; stopping waves cleanly.", flush=True)
                break

            open_slots = discover_open_colab_slots()
            if not open_slots:
                print("[Colab Pool Busy] 0/15 slots free right now; audio cached on Drive for next cron.", flush=True)
                break

            num_vms = min(len(jobs), len(open_slots))
            shards = [jobs[i::num_vms][:3] for i in range(num_vms)]
            print(f"[Wave {wave_num}] Rendering {sum(len(s) for s in shards)} Shorts across {num_vms} Colab VMs...", flush=True)
            prov_lock = threading.Lock()
            reg_lock = threading.Lock()
            distinct_accts = list(dict.fromkeys(s[2] for s in open_slots))

            def _render_shard_with_failover(shard_jobs: list[dict[str, Any]], shard_idx: int) -> None:
                codes_str = ",".join(j["code"] for j in shard_jobs)
                for attempt in range(len(distinct_accts)):
                    acct = distinct_accts[(shard_idx + attempt) % len(distinct_accts)]
                    w_cfg = WORK_ROOT / f"colab_cfg_w{wave_num}_s{shard_idx}_{acct}_{attempt}.json"
                    sid = ""
                    try:
                        with prov_lock:
                            sid, env = provision_pool_session(acct, w_cfg)
                            time.sleep(3.5)
                        print(f"[Shard {shard_idx}: {codes_str}] Provisioned {sid} on {acct} (attempt {attempt+1})", flush=True)
                        sub_bundle = Path(f"/tmp/soul_cloud_w{wave_num}_s{shard_idx}.tar.gz")
                        sub_mf = WORK_ROOT / f"manifest_w{wave_num}_s{shard_idx}.json"
                        sub_mf.write_text(json.dumps({"jobs": shard_jobs}, ensure_ascii=False, indent=2), encoding="utf-8")
                        with tarfile.open(sub_bundle, "w:gz") as tar:
                            tar.add(sub_mf, arcname="manifest.json")
                            tar.add(DIYA_OVERLAY, arcname="shorts_diyas_48_overlay.png")
                            tar.add(REMOTE_WORKER, arcname="remote_soul_growth_shorts_colab_worker.py")
                            for j in shard_jobs:
                                tar.add(WORK_ROOT / j["code"] / f"{j['code']}_audio.m4a", arcname=j["audio_rel"])
                                for rel in j["scene_rels"]:
                                    tar.add(WORK_ROOT / rel, arcname=rel)
                        subprocess.run([COLAB_BIN, "--auth", "adc", "--config", str(w_cfg), "upload", "-s", sid, str(sub_bundle), "/content/soul_wave.tar.gz"], env=env, check=True)
                        time.sleep(3)
                        subprocess.run(
                            [COLAB_BIN, "--auth", "adc", "--config", str(w_cfg), "exec", "-s", sid, "--timeout", "0"],
                            env=env,
                            input=(
                                "import subprocess\n"
                                "subprocess.run('apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq fonts-noto-core fonts-taml fonts-indic libraqm0 && fc-cache -f -v && mkdir -p /content/soul_val3 && tar -xzf /content/soul_wave.tar.gz -C /content/soul_val3', shell=True, check=True)\n"
                                "p=subprocess.Popen(['python3','-u','/content/soul_val3/remote_soul_growth_shorts_colab_worker.py'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\n"
                                "for ln in p.stdout: print(ln, end='', flush=True)\n"
                                "assert p.wait() == 0\n"
                            ),
                            text=True, check=True,
                        )
                        out_dir = WORK_ROOT / "rendered"
                        out_dir.mkdir(parents=True, exist_ok=True)
                        for j in shard_jobs:
                            dst = out_dir / j["out_mp4"]
                            subprocess.run([COLAB_BIN, "--auth", "adc", "--config", str(w_cfg), "download", "-s", sid, f"/content/soul_val3/rendered/{j['out_mp4']}", str(dst)], env=env, check=True)
                            subprocess.run(["rclone", "copy", str(dst), f"{DRIVE_RENDERED}/"], check=True)
                            durl = subprocess.check_output(["rclone", "link", f"{DRIVE_RENDERED}/{j['out_mp4']}"], text=True).strip()
                            with reg_lock:
                                reg["episodes"][j["code"]] = {"drive_url": durl, "out_mp4": j["out_mp4"], "status": "DRIVE_READY_PENDING_QUOTA"}
                                save_merged_registry(reg)
                            print(f"[{j['code']}] Rendered & synced to Drive: {durl}", flush=True)
                        return
                    except Exception as exc:
                        print(f"[Shard {shard_idx}] Attempt {attempt+1} on {acct} failed: {exc}", flush=True)
                    finally:
                        if sid:
                            subprocess.run([COLAB_BIN, "--auth", "adc", "--config", str(w_cfg), "stop", "-s", sid], env=env, check=False)

            with concurrent.futures.ThreadPoolExecutor(max_workers=num_vms) as ex:
                futs = [ex.submit(_render_shard_with_failover, s, i) for i, s in enumerate(shards)]
                for fut in concurrent.futures.as_completed(futs):
                    fut.result()

            if not yt_quota_exhausted:
                yt_quota_exhausted = schedule_drive_ready_mp4s()
            if (time.monotonic() - run_start) >= (args.time_budget_min - 10) * 60:
                print(f"[Time Budget] Stopping cleanly after Wave {wave_num} so next */30 cron continues.", flush=True)
                break


if __name__ == "__main__":
    main()

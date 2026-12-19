#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
100% Cloud-Autonomous Runner for @guru-kula-desam Adult Soul-Growth Shorts
===========================================================================
Runs in GitHub Actions (`ubuntu-latest`) with ZERO dependency on any local PC:
  - Phase A: Reschedules already-uploaded Shorts to `1 GuruKulaDesam (12:30 IST) + 1 Lotus (20:30 IST)` daily pairs.
  - Phase B: Schedules any already-rendered Drive MP4s without a `video_id`.
  - Phase C: Renders up to `--max-renders` unrendered episodes (prioritizing S09 `GuruKulaDesam` for Dec 28-30 pairs, then S08 & S10 `Lotus`) via:
      ElevenLabs `eleven_v4` + 4-stem studio mix (`>= 30s` / `31.0s` `Outro.wav` tail, `< 178s`)
      -> `gkd_editorial_artworks_pool` 9:16 plates from Google Drive
      -> Colab GPU (`colab` CLI) `1080x1920` `30fps` render
      -> `ffprobe` check -> Drive upload -> `@guru-kula-desam` OAuth schedule.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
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

from gdrive_cloud_lock import acquire_drive_execution_lease, rclone_read_json, rclone_write_json  # noqa: E402

SCRIPTS_DIR = REPO_ROOT / "data" / "gkd_soul_growth_shorts_series"
MANIFEST_IN = SCRIPTS_DIR / "series_manifest.json"
DIYA_OVERLAY = REPO_ROOT / "production" / "shorts_diyas_48_overlay.png"
REMOTE_WORKER = TOOLS_DIR / "remote_soul_growth_shorts_colab_worker.py"
REGISTRY_PATH = REPO_ROOT / "production" / "soul_growth_shorts_registry.json"

DRIVE_SERIES_ROOT = "gdrive:GuruKulaDesam/Assets/Soul_Growth_Shorts_10_Series"
DRIVE_RENDERED = f"{DRIVE_SERIES_ROOT}/Rendered_Core_21_Shorts"
DRIVE_REGISTRY = f"{DRIVE_RENDERED}/soul_growth_shorts_registry.json"
DRIVE_TDL_ASSETS = "gdrive:GuruKulaDesam/Assets/tamil-daily-life"
DRIVE_POOL = f"{DRIVE_TDL_ASSETS}/gkd_editorial_artworks_pool"

WORK_ROOT = Path(os.environ.get("SOUL_GROWTH_WORK_ROOT", "/tmp/soul_growth_cloud"))
CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

TOKEN_CANDIDATES = [
    REPO_ROOT / "data" / "credentials" / "token_gkd_839236964216.json",
    REPO_ROOT / "data" / "credentials" / "token_472322435541.json",
    REPO_ROOT / "data" / "credentials" / "token_gkd_942198183044.json",
    REPO_ROOT / "data" / "credentials" / "token_gurukuladesam_flagship.json",
]

FORBIDDEN_CTA = ("subscribe", "சப்ஸ்கிரைப்", "லைக்", "பகிருங்கள்", "பெல்", "அடுத்த காணொளி")

# Exact 30-Episode Paired Schedule: 1 GuruKulaDesam (12:30 IST) + 1 Lotus (20:30 IST) daily
ALL_30_SCHEDULE = [
    # Dec 18 (Tonight)
    ("S01E01", "01_Amman_Kathaigal_Scripts.md", 1, "2026-12-18T20:30:00+05:30", "GKD_SoulShort_S01E01_Amman_Madurai_Meenakshi.mp4"),
    # Dec 19 (1 GuruKulaDesam + 1 Lotus)
    ("S02E01", "02_Azhwar_Kathaigal_Scripts.md", 1, "2026-12-19T14:30:00+05:30", "GKD_SoulShort_S02E01_Azhwar_Thirumangai.mp4"),
    ("S05E01", "05_Devi_Bhagavatam_Kathaigal_Scripts.md", 1, "2026-12-19T20:30:00+05:30", "GKD_SoulShort_S05E01_DeviBhagavatam_MadhuKaitabha.mp4"),
    # Dec 20
    ("S07E01", "07_Pathinen_Purana_Kathaigal_Scripts.md", 1, "2026-12-20T12:30:00+05:30", "GKD_SoulShort_S07E01_Purana_Jadabharata.mp4"),
    ("S06E01", "06_Mahabharatam_Kathaigal_Scripts.md", 1, "2026-12-20T20:30:00+05:30", "GKD_SoulShort_S06E01_Mahabharatam_YakshaPrasnam.mp4"),
    # Dec 21
    ("S03E01", "03_Thiruvilaiyadal_Kathaigal_Scripts.md", 1, "2026-12-21T12:30:00+05:30", "GKD_SoulShort_S03E01_Thiruvilaiyadal_Nakkeerar.mp4"),
    ("S04E01", "04_Nayanmar_Kathaigal_Scripts.md", 1, "2026-12-21T20:30:00+05:30", "GKD_SoulShort_S04E01_Nayanmar_Poosalar.mp4"),
    # Dec 22
    ("S02E02", "02_Azhwar_Kathaigal_Scripts.md", 2, "2026-12-22T12:30:00+05:30", "GKD_SoulShort_S02E02_Azhwar_Thiruppan.mp4"),
    ("S01E02", "01_Amman_Kathaigal_Scripts.md", 2, "2026-12-22T20:30:00+05:30", "GKD_SoulShort_S01E02_Amman_Samayapuram.mp4"),
    # Dec 23
    ("S07E02", "07_Pathinen_Purana_Kathaigal_Scripts.md", 2, "2026-12-23T12:30:00+05:30", "GKD_SoulShort_S07E02_Purana_GajendraMoksham.mp4"),
    ("S05E02", "05_Devi_Bhagavatam_Kathaigal_Scripts.md", 2, "2026-12-23T20:30:00+05:30", "GKD_SoulShort_S05E02_DeviBhagavatam_Raktabija.mp4"),
    # Dec 24
    ("S03E02", "03_Thiruvilaiyadal_Kathaigal_Scripts.md", 2, "2026-12-24T12:30:00+05:30", "GKD_SoulShort_S03E02_Thiruvilaiyadal_PittukkuMan.mp4"),
    ("S06E02", "06_Mahabharatam_Kathaigal_Scripts.md", 2, "2026-12-24T20:30:00+05:30", "GKD_SoulShort_S06E02_Mahabharatam_ViduraVirundhu.mp4"),
    # Dec 25
    ("S02E03", "02_Azhwar_Kathaigal_Scripts.md", 3, "2026-12-25T12:30:00+05:30", "GKD_SoulShort_S02E03_Azhwar_Kulasekara.mp4"),
    ("S04E02", "04_Nayanmar_Kathaigal_Scripts.md", 2, "2026-12-25T20:30:00+05:30", "GKD_SoulShort_S04E02_Nayanmar_Kannappar.mp4"),
    # Dec 26
    ("S07E03", "07_Pathinen_Purana_Kathaigal_Scripts.md", 3, "2026-12-26T12:30:00+05:30", "GKD_SoulShort_S07E03_Purana_IndraAnts.mp4"),
    ("S01E03", "01_Amman_Kathaigal_Scripts.md", 3, "2026-12-26T20:30:00+05:30", "GKD_SoulShort_S01E03_Amman_AbhiramiBhattar.mp4"),
    # Dec 27
    ("S03E03", "03_Thiruvilaiyadal_Kathaigal_Scripts.md", 3, "2026-12-27T12:30:00+05:30", "GKD_SoulShort_S03E03_Thiruvilaiyadal_NariPari.mp4"),
    ("S05E03", "05_Devi_Bhagavatam_Kathaigal_Scripts.md", 3, "2026-12-27T20:30:00+05:30", "GKD_SoulShort_S05E03_DeviBhagavatam_Sudarshana.mp4"),
    # Dec 28 (S09 GuruKulaDesam + S06E03 Lotus)
    ("S09E01", "09_Queue_Upanishad_Siddhar_Kathaigal_Scripts.md", 1, "2026-12-28T12:30:00+05:30", "GKD_SoulShort_S09E01_Upanishad_Nachiketa.mp4"),
    ("S06E03", "06_Mahabharatam_Kathaigal_Scripts.md", 3, "2026-12-28T20:30:00+05:30", "GKD_SoulShort_S06E03_Mahabharatam_KuntiVaram.mp4"),
    # Dec 29 (S09 GuruKulaDesam + S04E03 Lotus)
    ("S09E02", "09_Queue_Upanishad_Siddhar_Kathaigal_Scripts.md", 2, "2026-12-29T12:30:00+05:30", "GKD_SoulShort_S09E02_Upanishad_TatTvamAsi.mp4"),
    ("S04E03", "04_Nayanmar_Kathaigal_Scripts.md", 3, "2026-12-29T20:30:00+05:30", "GKD_SoulShort_S04E03_Nayanmar_KaraikkalAmmaiyar.mp4"),
    # Dec 30 (S09 GuruKulaDesam + S08E01 Lotus)
    ("S09E03", "09_Queue_Upanishad_Siddhar_Kathaigal_Scripts.md", 3, "2026-12-30T12:30:00+05:30", "GKD_SoulShort_S09E03_Siddhar_Pattinathar.mp4"),
    ("S08E01", "08_Queue_Ramayana_Kathaigal_Scripts.md", 1, "2026-12-30T20:30:00+05:30", "GKD_SoulShort_S08E01_Ramayana_Sabari.mp4"),
    # Dec 31 .. Jan 04 (Remaining Lotus S08 & S10)
    ("S08E02", "08_Queue_Ramayana_Kathaigal_Scripts.md", 2, "2026-12-31T20:30:00+05:30", "GKD_SoulShort_S08E02_Ramayana_Guhan.mp4"),
    ("S08E03", "08_Queue_Ramayana_Kathaigal_Scripts.md", 3, "2027-01-01T20:30:00+05:30", "GKD_SoulShort_S08E03_Ramayana_Vibhishana.mp4"),
    ("S10E01", "10_Queue_Kanda_Purana_Kathaigal_Scripts.md", 1, "2027-01-02T20:30:00+05:30", "GKD_SoulShort_S10E01_KandaPurana_Pranava.mp4"),
    ("S10E02", "10_Queue_Kanda_Purana_Kathaigal_Scripts.md", 2, "2027-01-03T20:30:00+05:30", "GKD_SoulShort_S10E02_KandaPurana_Surapadman.mp4"),
    ("S10E03", "10_Queue_Kanda_Purana_Kathaigal_Scripts.md", 3, "2027-01-04T20:30:00+05:30", "GKD_SoulShort_S10E03_KandaPurana_Valli.mp4"),
]


def load_elevenlabs_key(min_chars: int = 2500) -> tuple[str, int]:
    best_k, best_rem = "", -1
    for kname in ("ELEVENLABS_API_KEY", "ELEVENLABS_FALLBACK_API_KEY"):
        k = os.environ.get(kname, "").strip()
        if not k:
            continue
        try:
            req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k})
            with urllib.request.urlopen(req, timeout=15) as r:
                sub = json.loads(r.read().decode("utf-8"))
            rem = int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0))
            print(f"[ElevenLabs] {kname} remaining chars: {rem}", flush=True)
            if rem > best_rem:
                best_k, best_rem = k, rem
        except Exception as exc:
            print(f"[ElevenLabs] {kname} check failed: {exc}", flush=True)
    if not best_k:
        raise RuntimeError("Missing valid ELEVENLABS_API_KEY")
    return best_k, best_rem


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
    reg["updated_at_ist"] = datetime.datetime.now(IST).isoformat(timespec="seconds")
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rclone_write_json(DRIVE_REGISTRY, reg)


def parse_episode_meta(md_path: Path, ep_num: int) -> dict[str, Any]:
    txt = md_path.read_text(encoding="utf-8")
    ep_blocks = re.split(r"(?=^## Episode \d+:)", txt, flags=re.MULTILINE)
    eb = next(b for b in ep_blocks if b.strip().startswith(f"## Episode {ep_num}:"))
    yt_t = re.search(r"\*\*YouTube Title[^*]*\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
    yt_d = re.search(r"\*\*YouTube Description:?\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
    top_h = re.search(r"\*\*Top 15% Header:?\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
    tags_m = re.search(r"\*\*Tags:?\*\*:?\s*(.+)$", eb, re.MULTILINE)
    tags = [t.strip() for t in tags_m.group(1).split(",") if t.strip()] if tags_m else ["Shorts", "GuruKulaDesam"]
    series_part = top_h.split("|")[-1].strip() if "|" in top_h else top_h
    ep_title_clean = re.sub(r"\s*#Shorts\s*$", "", yt_t).strip()
    return {
        "header_series": f"குரு குல தேசம் • {series_part}",
        "header_title": ep_title_clean[:56],
        "yt_title": yt_t,
        "yt_description": yt_d,
        "tags": tags,
    }


def dur_of(p: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(p)], text=True).strip())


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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-renders", type=int, default=3)
    ap.add_argument("--reschedule-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with acquire_drive_execution_lease(DRIVE_SERIES_ROOT, "gkd_soul_growth_shorts") as has_lease:
        if not has_lease:
            print("[Lease] Active local/cloud run holds lease; yielding cleanly.", flush=True)
            return

        reg = load_merged_registry()
        if args.dry_run:
            print(f"[Dry-Run] Loaded {len(ALL_30_SCHEDULE)} schedule slots; {len(reg.get('episodes', {}))} in registry.", flush=True)
            clients = get_oauth_clients()
            print(f"[Dry-Run] Active OAuth clients: {[c[0] for c in clients]}", flush=True)
            load_elevenlabs_key()
            return

        clients = get_oauth_clients()
        now_ist = datetime.datetime.now(IST)
        now_utc = datetime.datetime.now(datetime.timezone.utc)

        # Phase A: Reschedule existing scheduled videos to 1 GuruKulaDesam + 1 Lotus daily pairs
        for code, _, _, target_ist, _ in ALL_30_SCHEDULE:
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
            target_dt = datetime.datetime.fromisoformat(target_ist)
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

        # Phase B & C: Render queued episodes (prioritizing S09 GuruKulaDesam, then S08 & S10 Lotus)
        drive_files = set(subprocess.check_output(["rclone", "lsf", DRIVE_RENDERED], text=True).splitlines())
        mf = json.loads(MANIFEST_IN.read_text(encoding="utf-8"))
        to_render = []
        for code, fname, ep_num, target_ist, out_mp4 in ALL_30_SCHEDULE:
            ep = reg["episodes"].get(code, {})
            if ep.get("status") in ("SCHEDULED", "PUBLISHED") and ep.get("video_id"):
                continue
            if out_mp4 not in drive_files:
                to_render.append((code, fname, ep_num, target_ist, out_mp4))
                if len(to_render) >= args.max_renders:
                    break

        if to_render:
            api_key, rem_chars = load_elevenlabs_key()
            if rem_chars < 2500 * len(to_render):
                print(f"[Standby] ElevenLabs quota low ({rem_chars} chars); skipping render.", flush=True)
                to_render = []

        if to_render:

            WORK_ROOT.mkdir(parents=True, exist_ok=True)
            cues = ensure_cloud_cues(WORK_ROOT / "cues")
            pool_dir = WORK_ROOT / "pool"
            pool_dir.mkdir(parents=True, exist_ok=True)
            if len(list(pool_dir.glob("*.jpg"))) < 20:
                subprocess.run(["rclone", "copy", DRIVE_POOL, str(pool_dir)], check=True)
            pool_files = sorted(pool_dir.glob("*.jpg"))

            jobs, assets = [], []
            for code, fname, ep_num, _, out_mp4 in to_render:
                s_entry = next(s for s in mf["series"] if s["file"] == fname)
                ep_entry = next(e for e in s_entry["episodes"] if e["episode_num"] == ep_num)
                meta = parse_episode_meta(SCRIPTS_DIR / fname, ep_num)
                ep_dir = WORK_ROOT / code
                ep_dir.mkdir(parents=True, exist_ok=True)

                # Synth ElevenLabs eleven_v4 + 31.0s Outro.wav
                from build_soul_growth_core21_pipeline import build_audio_mix  # reuse exact 31.0s mix!
                audio_m4a, clauses, dur = build_audio_mix(code, s_entry["voice_id"], ep_entry["acts"], api_key, cues, ep_dir)
                assets.append((audio_m4a, f"audio/{code}_audio.m4a"))

                scene_rels = []
                for si in range(1, 7):
                    sc_p = WORK_ROOT / "scenes" / f"{code}_sc{si:02d}.jpg"
                    sc_p.parent.mkdir(parents=True, exist_ok=True)
                    if not sc_p.exists():
                        digest = int(hashlib.sha256(f"{code}|{si}".encode()).hexdigest(), 16)
                        im = Image.open(pool_files[digest % len(pool_files)]).convert("RGB")
                        w, h = im.size
                        tw = int(h * 9 / 16)
                        if tw <= w:
                            im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
                        im.resize((768, 1376), Image.Resampling.LANCZOS).save(sc_p, "JPEG", quality=92)
                    rel = f"scenes/{code}_sc{si:02d}.jpg"
                    scene_rels.append(rel)
                    assets.append((sc_p, rel))

                jobs.append({
                    "code": code,
                    "out_mp4": out_mp4,
                    "header_series": meta["header_series"],
                    "header_title": meta["header_title"],
                    "duration": dur,
                    "audio_rel": f"audio/{code}_audio.m4a",
                    "scene_rels": scene_rels,
                    "clauses": clauses,
                })

            mf_out = WORK_ROOT / "cloud_manifest.json"
            mf_out.write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=2), encoding="utf-8")
            bundle_p = Path("/tmp/soul_cloud_wave.tar.gz")
            with tarfile.open(bundle_p, "w:gz") as tar:
                tar.add(mf_out, arcname="manifest.json")
                tar.add(DIYA_OVERLAY, arcname="shorts_diyas_48_overlay.png")
                tar.add(REMOTE_WORKER, arcname="remote_soul_growth_shorts_colab_worker.py")
                for src, arc in assets:
                    tar.add(src, arcname=arc)

            # Render across 7-account Colab GPU pool (3 Ultra + 1 Pro + 3 Free)
            import concurrent.futures
            import shutil

            PAID_ACCTS = ["sashanaga", "shishyan", "gurukuladesam", "nagaraj957"]
            FREE_ACCTS = ["influenzian", "karmicgenie", "lotusnaga"]
            ALL_ACCTS = PAID_ACCTS + FREE_ACCTS
            ACCT_CAP = {a: (3 if a in PAID_ACCTS else 1) for a in ALL_ACCTS}
            ACCTS_DIR = Path.home() / ".config" / "colab-cli" / "accounts"

            def _acct_env(acct: str, cfg_path: Path) -> dict[str, str]:
                env = os.environ.copy()
                env["GOOGLE_APPLICATION_CREDENTIALS"] = str(ACCTS_DIR / f"{acct}_adc.json")
                env["COLAB_CLI_AUTH"] = "adc"
                env["COLAB_CLI_CONFIG"] = str(cfg_path)
                return env

            def _list_acct_sessions(acct: str, env: dict[str, str]) -> set[str]:
                r = subprocess.run(["colab", "--auth", "adc", "--config", env["COLAB_CLI_CONFIG"], "sessions"], env=env, capture_output=True, text=True, timeout=30)
                sids = set()
                for ln in (r.stdout or "").splitlines():
                    m = re.match(r"^\s*\[([^\]]+)\]", ln)
                    if m and not ln.strip().startswith("[colab]"):
                        sids.add(m.group(1))
                return sids

            open_slots: list[tuple[int, int, str]] = []
            for acct in ALL_ACCTS:
                if not (ACCTS_DIR / f"{acct}_adc.json").exists():
                    continue
                cfg = ACCTS_DIR / f"{acct}_sessions.json"
                if not cfg.exists():
                    cfg.write_text("{}", encoding="utf-8")
                live = len(_list_acct_sessions(acct, _acct_env(acct, cfg)))
                cap = ACCT_CAP[acct]
                for slot_i in range(live, cap):
                    tier = 0 if (slot_i == 0 and acct in PAID_ACCTS) else (1 if acct in FREE_ACCTS else 2)
                    open_slots.append((tier, slot_i, acct))
            open_slots.sort()
            print(f"[Colab 7-Acct Pool] Open slots ({len(open_slots)}): {[(a, t) for t, _, a in open_slots]}", flush=True)
            assert open_slots, "No open Colab slots across all 7 accounts"

            def _render_job_on_acct(j: dict[str, Any], acct: str) -> None:
                code = j["code"]
                w_cfg = WORK_ROOT / f"colab_cfg_{code}_{acct}.json"
                src_cfg = ACCTS_DIR / f"{acct}_sessions.json"
                shutil.copy2(src_cfg, w_cfg) if src_cfg.exists() else w_cfg.write_text("{}", encoding="utf-8")
                env = _acct_env(acct, w_cfg)
                existing = _list_acct_sessions(acct, env)
                gpu_cmds = (
                    [["--gpu", "t4"], []]
                    if acct in FREE_ACCTS
                    else [["--gpu", "g4"], ["--gpu", "l4"], ["--gpu", "t4", "--high-mem"], ["--gpu", "t4"], ["--gpu", "a100"], ["--high-mem"]]
                )
                sid = ""
                for ga in gpu_cmds:
                    rc = subprocess.run(["colab", "--auth", "adc", "--config", str(w_cfg), "new", *ga], env=env, capture_output=True, text=True)
                    out_s = (rc.stdout or "") + "\n" + (rc.stderr or "")
                    m = re.search(r"Creating session '([^']+)'", out_s)
                    if m and "Session READY" in out_s and m.group(1) not in existing:
                        sid = m.group(1)
                        print(f"[{code}] Provisioned {sid} on {acct} ({' '.join(ga) or 'cpu'})", flush=True)
                        break
                assert sid, f"Could not allocate Colab session on {acct} for {code}"
                sub_bundle = Path(f"/tmp/soul_cloud_{code}.tar.gz")
                sub_mf = WORK_ROOT / f"manifest_{code}.json"
                sub_mf.write_text(json.dumps({"jobs": [j]}, ensure_ascii=False, indent=2), encoding="utf-8")
                with tarfile.open(sub_bundle, "w:gz") as tar:
                    tar.add(sub_mf, arcname="manifest.json")
                    tar.add(DIYA_OVERLAY, arcname="shorts_diyas_48_overlay.png")
                    tar.add(REMOTE_WORKER, arcname="remote_soul_growth_shorts_colab_worker.py")
                    tar.add(WORK_ROOT / code / f"{code}_audio.m4a", arcname=j["audio_rel"])
                    for rel in j["scene_rels"]:
                        tar.add(WORK_ROOT / rel, arcname=rel)
                try:
                    subprocess.run(["colab", "--auth", "adc", "--config", str(w_cfg), "upload", "-s", sid, str(sub_bundle), "/content/soul_wave.tar.gz"], env=env, check=True)
                    time.sleep(3)
                    subprocess.run(
                        ["colab", "--auth", "adc", "--config", str(w_cfg), "exec", "-s", sid, "--timeout", "180"],
                        env=env,
                        input="import subprocess\nsubprocess.run('apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq fonts-noto-core fonts-taml fonts-indic libraqm0 && fc-cache -f -v && mkdir -p /content/soul_val3 && tar -xzf /content/soul_wave.tar.gz -C /content/soul_val3', shell=True, check=True)\n",
                        text=True, check=True,
                    )
                    subprocess.run(
                        ["colab", "--auth", "adc", "--config", str(w_cfg), "exec", "-s", sid, "--timeout", "0"],
                        env=env,
                        input="import subprocess\np=subprocess.Popen(['python3','-u','/content/soul_val3/remote_soul_growth_shorts_colab_worker.py'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\nfor ln in p.stdout: print(ln, end='', flush=True)\nassert p.wait() == 0\n",
                        text=True, check=True,
                    )
                    out_dir = WORK_ROOT / "rendered"
                    out_dir.mkdir(parents=True, exist_ok=True)
                    dst = out_dir / j["out_mp4"]
                    subprocess.run(["colab", "--auth", "adc", "--config", str(w_cfg), "download", "-s", sid, f"/content/soul_val3/rendered/{j['out_mp4']}", str(dst)], env=env, check=True)
                    subprocess.run(["rclone", "copy", str(dst), f"{DRIVE_RENDERED}/"], check=True)
                    durl = subprocess.check_output(["rclone", "link", f"{DRIVE_RENDERED}/{j['out_mp4']}"], text=True).strip()
                    reg["episodes"][code] = {"drive_url": durl, "out_mp4": j["out_mp4"], "status": "DRIVE_READY_PENDING_QUOTA"}
                    save_merged_registry(reg)
                    print(f"[{code}] Rendered & synced to Drive: {durl}", flush=True)
                finally:
                    subprocess.run(["colab", "--auth", "adc", "--config", str(w_cfg), "stop", "-s", sid], env=env, check=False)

            max_w = min(len(jobs), len(open_slots))
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_w) as ex:
                futs = [ex.submit(_render_job_on_acct, j, open_slots[i % len(open_slots)][2]) for i, j in enumerate(jobs)]
                for fut in concurrent.futures.as_completed(futs):
                    fut.result()

        # Phase D: Schedule any Drive-ready unscheduled MP4s onto @guru-kula-desam
        drive_files = set(subprocess.check_output(["rclone", "lsf", DRIVE_RENDERED], text=True).splitlines())
        out_dir = WORK_ROOT / "rendered"
        out_dir.mkdir(parents=True, exist_ok=True)
        now_ist = datetime.datetime.now(IST)
        for code, fname, ep_num, target_ist, out_mp4 in ALL_30_SCHEDULE:
            ep = reg["episodes"].get(code, {})
            if ep.get("status") in ("SCHEDULED", "PUBLISHED") and ep.get("video_id"):
                continue
            if out_mp4 not in drive_files:
                continue
            local_mp4 = out_dir / out_mp4
            if not local_mp4.exists():
                subprocess.run(["rclone", "copyto", f"{DRIVE_RENDERED}/{out_mp4}", str(local_mp4)], check=True)
            meta = parse_episode_meta(SCRIPTS_DIR / fname, ep_num)
            title = meta["yt_title"][:98]
            if "#Shorts" not in title:
                title = (title[:90] + " #Shorts").strip()
            desc = meta["yt_description"].strip() + "\n\n#Shorts #குருகுலதேசம் #GuruKulaDesam"
            target_dt = datetime.datetime.fromisoformat(target_ist)
            if target_dt < now_ist + datetime.timedelta(minutes=30):
                target_dt = now_ist + datetime.timedelta(minutes=35)
            utc_iso = target_dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            uploaded = False
            for tname, yt in clients:
                try:
                    body = {
                        "snippet": {"title": title, "description": desc, "tags": meta["tags"][:15], "categoryId": "27", "defaultLanguage": "ta", "defaultAudioLanguage": "ta"},
                        "status": {"privacyStatus": "private", "publishAt": utc_iso, "selfDeclaredMadeForKids": False},
                    }
                    media = MediaFileUpload(str(local_mp4), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
                    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                    resp = None
                    while resp is None:
                        _, resp = req.next_chunk()
                    vid = resp["id"]
                    ep["video_id"] = vid
                    ep["youtube_url"] = f"https://youtube.com/shorts/{vid}"
                    ep["publish_date_ist"] = target_dt.isoformat(timespec="seconds")
                    ep["publish_at_utc"] = utc_iso
                    ep["status"] = "SCHEDULED"
                    ep["token_used"] = tname
                    reg["episodes"][code] = ep
                    save_merged_registry(reg)
                    print(f"[Phase D] SCHEDULED {code} via {tname}: {ep['youtube_url']} @ {ep['publish_date_ist']}", flush=True)
                    uploaded = True
                    break
                except HttpError as he:
                    if any(k in str(he) for k in ("quotaExceeded", "uploadLimitExceeded")):
                        continue
                    raise
            if not uploaded:
                print(f"[Phase D] Quota/limit reached at {code}; remaining MP4s stay safe on Drive.", flush=True)
                break


if __name__ == "__main__":
    main()

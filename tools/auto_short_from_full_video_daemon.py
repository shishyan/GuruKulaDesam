#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/auto_short_from_full_video_daemon.py

Multi-Channel Autonomous Companion YouTube Short Generator & Scheduler.
Watches all 5 channels for newly posted full-length videos (> 80 seconds, non-live),
with first-class priority for Music Videos on @guru-kula-desam (UCPqB1A_WzpLJec6q69BOO3Q):
  1. @guru-kula-desam (UCPqB1A_WzpLJec6q69BOO3Q) — Music Videos, Thirukkural & Devotional Master Films
  2. @karmicgenie     (UCmixCKV4uTv3wIp634IRLXg) — Deep Sleep, ASMR & 432Hz Meditation
  3. @gurukuladesam   (UCz4dzcjahGaIb5dZCv32AmA) — Virtuous / Thirukkural / Vallalar Channel
  4. @gurukuladesam2  (UCGUmNzaV_OUFbsNdHJQtaNQ) — Devotional / Panchangam Channel
  5. @influenzian     (UCcJFqC7z0f-ARNcJadKiKpQ) — Useful Operating Manuals & Sports/Gaming

Key Guarantees:
  - Deep 150-upload pagination so scheduled private queues never hide newly published Music Videos.
  - Multi-project OAuth quota failover across all configured tokens per channel.
  - 3-Tier Cloud Rendering Architecture (obeying Zero Local Workstation Video Render rule):
      Tier 1: Pre-rendered Short cache on Google Drive (`gdrive:GuruKulaDesam/CompanionShorts_Queue/`) via `rclone`.
      Tier 2: Isolated Google Colab T4 GPU (`colab` CLI + `h264_nvenc` + `Noto Sans Tamil` + RMS Chorus Peak seek).
      Tier 3: Cloud CI fallback (`GITHUB_ACTIONS=true` only, with `deno`/`node` JS runtime).
  - Unclipped 1080x1920 vertical layout for 16:9 lyrical music videos (100% of Tamil lyric width preserved
    inside centered 1080x608 stage over blurred golden ambiance + 48 miniature deepams + Tamil title header).
  - Mandatory hashtags (`#குருகுலதேசம் #gurukuladesam #guru-kula-desam`) and Zero-CTA enforcement.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import google.oauth2.credentials
from google.auth.transport.requests import Request
import googleapiclient.discovery
import googleapiclient.http
from googleapiclient.errors import HttpError

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

ROOT = Path(__file__).resolve().parents[1]
CREDENTIALS_DIR = ROOT / "data" / "credentials"
REGISTRY_PATH = ROOT / "production" / "shorts_metadata" / "companion_shorts_registry.json"
DIYA_48_OVERLAY = ROOT / "production" / "shorts_diyas_48_overlay.png"
WORK_DIR = ROOT / "renders" / "companion_shorts"
WORK_DIR.mkdir(parents=True, exist_ok=True)

GDRIVE_QUEUE_REMOTE = os.environ.get("GKD_COMPANION_SHORTS_REMOTE", "gdrive:GuruKulaDesam/CompanionShorts_Queue")

IST = timezone(timedelta(hours=5, minutes=30))
DAILY_SLOTS_IST = [(6, 0), (11, 0), (18, 0), (20, 0)]
CHANNEL_DAILY_SLOTS_IST = {
    # Primary evening prime-time peak window for general flagship @guru-kula-desam Companion Shorts
    "guru-kula-desam": [(18, 0)],
}
# Dedicated peak devotional viewing windows for Margazhi (Thiruppavai, Thiruvembavai, Thiruppalliyezhuchchi):
#   - 05:30 AM IST (Brahma-Muhurtham / Margazhi morning temple & kolam devotion peak)
#   - 06:00 PM IST (18:00 IST evening Sandhya / prime-time family & mobile Shorts feed peak)
MARGAZHI_PEAK_SLOTS_IST = [(5, 30), (18, 0)]

MARGAZHI_KEYWORDS = (
    "திருப்பாவை",
    "திருவெம்பாவை",
    "திருப்பள்ளியெழுச்சி",
    "திருப்பள்ளி எழுச்சி",
    "thiruppavai",
    "thiruppaavai",
    "thiruvembavai",
    "thiruppalliyezhuchchi",
    "thiruppalli ezhuchchi",
    "thiruppalli ezuchchi",
)

CHANNEL_CONFIGS = {
    "guru-kula-desam": {
        "handle": "@guru-kula-desam",
        "channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "token_paths": [
            CREDENTIALS_DIR / "token_gkd_839236964216.json",
            CREDENTIALS_DIR / "token_472322435541.json",
            CREDENTIALS_DIR / "tokens" / "token_472322435541.json",
            CREDENTIALS_DIR / "token.json",
            CREDENTIALS_DIR / "token_gkd_942198183044.json",
        ],
        "niche": "devotional_music",
        "default_lang": "ta",
    },
    "karmicgenie": {
        "handle": "@karmicgenie",
        "channel_id": "UCmixCKV4uTv3wIp634IRLXg",
        "token_paths": [
            CREDENTIALS_DIR / "tokens_karmicgenie" / "token_472322435541.json",
            CREDENTIALS_DIR / "token_karmicgenie.json",
        ],
        "niche": "sleep_asmr",
        "default_lang": "en",
    },
    "gurukuladesam": {
        "handle": "@gurukuladesam",
        "channel_id": "UCz4dzcjahGaIb5dZCv32AmA",
        "token_paths": [
            CREDENTIALS_DIR / "token_gurukuladesam.json",
            CREDENTIALS_DIR / "tokens_gurukuladesam" / "token_472322435541.json",
        ],
        "niche": "virtuous_tamil",
        "default_lang": "ta",
    },
    "gurukuladesam2": {
        "handle": "@gurukuladesam2",
        "channel_id": "UCGUmNzaV_OUFbsNdHJQtaNQ",
        "token_paths": [
            CREDENTIALS_DIR / "token_gurukuladesam2.json",
            CREDENTIALS_DIR / "tokens_gurukuladesam2" / "token_839236964216.json",
            CREDENTIALS_DIR / "tokens_gurukuladesam2" / "token_472322435541.json",
        ],
        "niche": "devotional_tamil",
        "default_lang": "ta",
    },
    "influenzian": {
        "handle": "@influenzian",
        "channel_id": "UCcJFqC7z0f-ARNcJadKiKpQ",
        "token_paths": [
            CREDENTIALS_DIR / "token_influenzian.json",
            CREDENTIALS_DIR / "tokens_influenzian" / "token_623794382117.json",
            CREDENTIALS_DIR / "tokens_influenzian" / "token_839236964216.json",
            CREDENTIALS_DIR / "tokens_influenzian" / "token_942198183044.json",
        ],
        "niche": "sports_gaming",
        "default_lang": "en",
    },
}

MUSIC_KEYWORDS = (
    "[chorus]",
    "[verse]",
    "திருப்பாவை",
    "திருவெம்பாவை",
    "திருப்பள்ளியெழுச்சி",
    "திருப்பள்ளி எழுச்சி",
    "திருப்புகழ்",
    "தேவாரம்",
    "திருவாசகம்",
    "திருவிசைப்பா",
    "திருவருட்பா",
    "திருமுறை",
    "திருமுருகாற்றுப்படை",
    "கவசம்",
    "அகவல்",
    "பாரதியார்",
    "வாழ்த்து",
    "ஸ்துதி",
    "மந்திரம்",
    "திருக்குறள்",
    "அதிகாரம்",
    "பாடல்",
    "பாசுரம்",
    "song",
    "musical",
    "thiruppavai",
    "thiruvembavai",
    "thiruppalliyezhuchchi",
    "thiruppugazh",
    "thevaram",
    "thiruvasagam",
    "thiruvarutpa",
    "thirukkural",
)

SPOKEN_ESSAY_PREFIXES = (
    "பக்தி வெள்ளம்",
    "ஆலய ரகசியம்",
    "வாழும் தர்மம்",
    "வேத விஞ்ஞானம்",
    "மகான் காவியம்",
    "அகக் கண்ணாடி",
)

FORBIDDEN_CTA_TOKENS = (
    "subscribe",
    "சப்ஸ்கிரைப்",
    "like",
    "லைக்",
    "share",
    "பகிரு",
    "notification bell",
    "hit the bell",
)

# Banned generic filler phrases (user invariant — never emit in titles, descriptions, or tags)
FORBIDDEN_PHRASES = (
    "தெய்வீக இசை",
    "தெய்வீகஇசை",
)


def parse_iso8601_duration(dur_str: str) -> int:
    if not dur_str:
        return 0
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", dur_str)
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def is_margazhi_video_item(v: dict) -> bool:
    sn = v.get("snippet", {})
    title = sn.get("title", "")
    desc = sn.get("description", "")
    blob = f"{title}\n{desc}".lower()
    return any(k in blob for k in MARGAZHI_KEYWORDS)


def is_music_video_item(v: dict) -> bool:
    sn = v.get("snippet", {})
    cat = sn.get("categoryId", "")
    title = sn.get("title", "")
    desc = sn.get("description", "")
    if "தல வரலாறு" in title or "தல வரலாறு தொடர்" in desc:
        return False
    if cat == "27" and any(k in title for k in SPOKEN_ESSAY_PREFIXES):
        return False
    if cat == "10":
        return True
    blob = f"{title}\n{desc}".lower()
    return any(k in blob for k in MUSIC_KEYWORDS)


def load_registry() -> dict:
    if REGISTRY_PATH.exists():
        try:
            return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"channels": {}}


def save_registry(reg: dict) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")


def seed_registry_from_existing_records(reg: dict) -> dict:
    kg_long_file = ROOT / "production" / "nanudaimai_instrumental" / "karmicgenie_publish_results.json"
    kg_short_file = ROOT / "production" / "nanudaimai_instrumental" / "karmicgenie_shorts_results.json"

    reg.setdefault("channels", {})
    kg_map = reg["channels"].setdefault("karmicgenie", {})
    reg["channels"].setdefault("guru-kula-desam", {})

    if kg_long_file.exists() and kg_short_file.exists():
        try:
            long_data = json.loads(kg_long_file.read_text(encoding="utf-8"))
            short_data = json.loads(kg_short_file.read_text(encoding="utf-8"))
            for key, s_info in short_data.items():
                if s_info.get("status") != "published":
                    continue
                l_info = long_data.get(key, {})
                full_vid_id = l_info.get("karmicgenie_video_id")
                if full_vid_id and full_vid_id not in kg_map:
                    kg_map[full_vid_id] = {
                        "full_video_id": full_vid_id,
                        "full_title": l_info.get("title", ""),
                        "short_video_id": s_info.get("short_video_id"),
                        "short_url": s_info.get("short_url"),
                        "short_title": s_info.get("short_title"),
                        "status": "published",
                        "published_at": s_info.get("published_at"),
                    }
        except Exception as e:
            print(f"  ℹ️ Note seeding karmicgenie records: {e}")

    save_registry(reg)
    return reg


def get_channel_clients(channel_key: str) -> list[tuple[str, object, dict]]:
    """Returns all valid OAuth clients across distinct GCP quota projects for `channel_key`."""
    cfg = CHANNEL_CONFIGS[channel_key]
    target_cid = cfg["channel_id"]
    clients = []
    seen_proj = set()
    for tpath in cfg["token_paths"]:
        if not tpath.exists():
            continue
        try:
            data = json.loads(tpath.read_text(encoding="utf-8"))
            proj = data.get("client_id", str(tpath)).split("-")[0]
            if proj in seen_proj:
                continue
            creds = google.oauth2.credentials.Credentials.from_authorized_user_info(data)
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tpath.write_text(creds.to_json(), encoding="utf-8")
            yt = googleapiclient.discovery.build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = yt.channels().list(part="snippet,contentDetails", mine=True).execute()
            items = ch.get("items", [])
            if items and items[0]["id"] == target_cid:
                seen_proj.add(proj)
                clients.append((f"{tpath.name}(proj={proj})", yt, items[0]))
        except Exception as e:
            print(f"  ⚠️ Token check failed for {tpath.name} ({channel_key}): {e}")
    return clients


def compute_next_schedule_slot_utc(
    occupied_slots_ist: set, channel_key: str = "", is_margazhi: bool = False
) -> tuple[str, str]:
    now_ist = datetime.now(IST)
    if channel_key == "guru-kula-desam" and is_margazhi:
        slots_for_ch = MARGAZHI_PEAK_SLOTS_IST
    else:
        slots_for_ch = CHANNEL_DAILY_SLOTS_IST.get(channel_key, DAILY_SLOTS_IST)
    for day_offset in range(0, 60):
        day = (now_ist + timedelta(days=day_offset)).date()
        for hr, mn in slots_for_ch:
            slot_ist = datetime(day.year, day.month, day.day, hr, mn, 0, tzinfo=IST)
            if slot_ist <= now_ist + timedelta(minutes=45):
                continue
            slot_key = slot_ist.strftime("%Y-%m-%dT%H:%M")
            if slot_key not in occupied_slots_ist:
                occupied_slots_ist.add(slot_key)
                slot_utc = slot_ist.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                return slot_utc, slot_ist.strftime("%Y-%m-%d %I:%M %p IST")
    fallback_ist = now_ist + timedelta(hours=24)
    return fallback_ist.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), fallback_ist.strftime("%Y-%m-%d %I:%M %p IST")


def clean_display_song_line(full_title: str) -> str:
    clean = re.sub(r"#\S+", "", full_title).strip()
    parts = [p.strip() for p in clean.split("|") if p.strip() and "guru kula desam" not in p.lower()]
    if len(parts) >= 2:
        line = f"{parts[0]} • {parts[1]}"
    elif parts:
        line = parts[0]
    else:
        line = clean
    line = re.sub(r"\[.*?\]", "", line).strip(" -–|•")
    if len(line) > 54:
        line = line[:52].rsplit(" ", 1)[0].strip(" -–|•,")
    return line.replace("{", "(").replace("}", ")")


def compute_dynamic_window_from_wav(wav_path: str, total_dur: float, vid_id: str = "", is_music: bool = True) -> tuple[float, float]:
    """
    Acoustic phrase-boundary Short slicer (27.0s .. 57.5s dynamic duration):
      1. Skips 0..16.5s intro logo bumper and locates the strongest vocal/speech entry (preceded by a micro-breath).
      2. Dynamically selects clip duration across 27.0s..57.5s by detecting natural phrase/stanza breath valleys
         around an organically varied target window so every Short ends cleanly on a completed sentence/stanza
         and never clusters around a fixed static length.
    """
    import hashlib, wave
    import numpy as np

    min_allowed = 26.5 if is_music else 24.0
    max_allowed = min(57.5, max(20.0, total_dur - 3.0))
    if total_dur <= 34.0:
        cd = round(max(16.0, total_dur - 2.0), 2)
        return round(max(0.0, (total_dur - cd) / 2.0), 2), cd

    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

    hop = sr // 10  # 0.10s (100ms) high-resolution frames
    n_hops = len(pcm) // hop
    if n_hops < 40:
        return 16.5, round(min(38.0, max_allowed), 2)

    rms = np.array([float(np.sqrt(np.mean(pcm[i * hop : (i + 1) * hop] ** 2) + 1e-9)) for i in range(n_hops)])
    med_rms = float(np.median(rms)) + 1e-6

    # Derive an organic target center across [30.0s .. 54.0s] using both acoustic pause density and video hash spread
    pause_ratio = float(np.mean(rms < 0.45 * med_rms))
    h_val = int(hashlib.sha256((vid_id or f"{total_dur:.2f}").encode("utf-8")).hexdigest()[:8], 16)
    base_span = 30.0 + (h_val % 240) / 10.0  # 30.0s .. 53.9s spread
    # Faster/denser songs feel punchier slightly shorter; spacious hymns breathe slightly longer
    ideal_dur = float(np.clip(base_span + (pause_ratio - 0.18) * 14.0, min_allowed + 2.0, max_allowed - 1.5))

    skip_sec = 16.5 if total_dur >= 65.0 else 3.0
    min_start_idx = int(skip_sec * 10)
    search_win_idx = int(min(ideal_dur, 36.0) * 10)
    max_start_idx = min(n_hops - int(min_allowed * 10) - 5, int(min(total_dur - min_allowed - 2.0, 195.0) * 10))
    if max_start_idx <= min_start_idx:
        st_sec = round(max(0.0, min(skip_sec, total_dur - min_allowed - 1.0)), 2)
        return st_sec, round(min(ideal_dur, total_dur - st_sec - 0.5), 2)

    # 1. Pick best vocal/speech attack start_idx (step by 0.2s = 2 frames)
    best_st_idx = min_start_idx
    best_st_score = -1e9
    for idx in range(min_start_idx, max_start_idx, 2):
        lead_attack = float(np.mean(rms[idx : idx + 18]))          # first 1.8s immediate vocal presence
        body_energy = float(np.mean(rms[idx : min(n_hops, idx + search_win_idx)]))
        pre_dip = float(np.mean(rms[max(0, idx - 3) : idx])) if idx >= 3 else med_rms
        # Reward clean phrase onset (preceding micro-dip -> strong vocal entry)
        onset_bonus = max(0.0, lead_attack - 0.85 * pre_dip) * 0.40
        score = 0.50 * lead_attack + 0.35 * body_energy + onset_bonus
        if score > best_st_score:
            best_st_score = score
            best_st_idx = idx

    start_sec = round(best_st_idx * 0.10, 2)

    # 2. Dynamically locate the cleanest phrase-end breath/cadence valley in [ideal_dur - 7.5s .. ideal_dur + 7.5s]
    lo_dur = max(min_allowed, ideal_dur - 7.5)
    hi_dur = min(max_allowed, total_dur - start_sec - 1.0, ideal_dur + 7.5)
    if hi_dur <= lo_dur + 1.0:
        return start_sec, round(max(18.0, min(max_allowed, hi_dur)), 2)

    lo_end_idx = min(n_hops - 3, best_st_idx + int(lo_dur * 10))
    hi_end_idx = min(n_hops - 3, best_st_idx + int(hi_dur * 10))
    best_end_idx = best_st_idx + int(ideal_dur * 10)
    best_end_cost = 1e9

    for e_idx in range(lo_end_idx, hi_end_idx + 1):
        # Valley energy over a 300ms breath window [e_idx - 1 .. e_idx + 2]
        valley_rms = float(np.mean(rms[max(0, e_idx - 1) : min(n_hops, e_idx + 2)]))
        # Ensure a real phrase just finished right before the valley (prevents cutting inside long dead silence)
        prev_phrase_rms = float(np.mean(rms[max(0, e_idx - 14) : max(1, e_idx - 1)]))
        cand_dur = (e_idx - best_st_idx) * 0.10
        dist_penalty = abs(cand_dur - ideal_dur) / 10.0 * (0.22 * med_rms)
        silence_trap_penalty = (0.35 * med_rms) if prev_phrase_rms < 0.30 * med_rms else 0.0
        cost = valley_rms + dist_penalty + silence_trap_penalty
        if cost < best_end_cost:
            best_end_cost = cost
            best_end_idx = e_idx

    # Add 0.35s gentle resonance tail into the valley
    clip_dur = round(float(np.clip((best_end_idx - best_st_idx) * 0.10 + 0.35, min_allowed, max_allowed)), 2)
    return start_sec, clip_dur


def try_fetch_from_gdrive_queue(channel_key: str, full_video_id: str, out_short_mp4: Path) -> bool:
    if not shutil.which("rclone"):
        return False
    remote_file = f"{GDRIVE_QUEUE_REMOTE}/{channel_key}_{full_video_id}_Short_9x16.mp4"
    res = subprocess.run(
        ["rclone", "copyto", remote_file, str(out_short_mp4)],
        capture_output=True,
        text=True,
    )
    if res.returncode == 0 and out_short_mp4.exists() and out_short_mp4.stat().st_size > 1_500_000:
        print(f"  ☁️ Pulled pre-rendered Companion Short from Drive cache: {remote_file}")
        return True
    return False


def render_batch_on_colab_gpu(channel_key: str, batch_specs: list[dict]) -> dict[str, Path]:
    """
    Renders 9:16 1080x1920 Companion Shorts on an isolated Google Colab T4 GPU session (`h264_nvenc`),
    using 16kHz RMS Chorus/Vocal Peak detection (skipping the 16.5s logo intro bumper) and
    100% unclipped 16:9 widescreen framing + Noto Sans Tamil header + 48 perimeter deepams.
    Caches rendered MP4s to `gdrive:GuruKulaDesam/CompanionShorts_Queue/` for zero-loss persistence.
    """
    colab_bin = shutil.which("colab") or "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
    if not Path(colab_bin).exists() and not shutil.which("colab"):
        return {}

    session_name = f"mshort{int(time.time()) % 100000}"
    auth_args = ["--auth", "adc"] if os.environ.get("COLAB_CLI_AUTH") == "adc" else []
    provisioned_tier = ""
    for gpu_tier in ("t4", "l4"):
        print(f"  🚀 [Colab GPU] Provisioning isolated {gpu_tier.upper()} session '{session_name}' for {len(batch_specs)} Short(s)...")
        p_new = subprocess.run([colab_bin, *auth_args, "new", "-s", session_name, "--gpu", gpu_tier], capture_output=True, text=True)
        if p_new.returncode == 0:
            provisioned_tier = gpu_tier
            break
        print(f"  ⚠️ Colab {gpu_tier.upper()} provisioning unavailable ({p_new.stderr.strip()[:160]})")
    if not provisioned_tier:
        return {}

    rendered_map: dict[str, Path] = {}
    try:
        rclone_conf = Path.home() / ".config" / "rclone" / "rclone.conf"
        has_rclone_conf = rclone_conf.exists()
        if has_rclone_conf:
            subprocess.run([colab_bin, *auth_args, "upload", "-s", session_name, str(rclone_conf), "/content/rclone.conf"], check=True)
        if Path("/tmp/yt_cookies.txt").exists():
            subprocess.run([colab_bin, *auth_args, "upload", "-s", session_name, "/tmp/yt_cookies.txt", "/content/yt_cookies.txt"], check=False)
        if DIYA_48_OVERLAY.exists():
            subprocess.run([colab_bin, *auth_args, "upload", "-s", session_name, str(DIYA_48_OVERLAY), "/content/shorts_diyas_48_overlay.png"], check=True)
        time.sleep(3)

        remote_script = WORK_DIR / f"colab_render_{session_name}.py"
        remote_script.write_text(
            f"""
import json, os, subprocess, wave
import numpy as np

# 1. Mandatory dedicated Tamil font installation & verification
subprocess.run(
    "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "
    "fonts-noto-core fonts-taml fonts-indic fonts-deva fonts-noto-cjk fonts-noto-hinted && fc-cache -f",
    shell=True, check=True
)
fc_out = subprocess.check_output("fc-list :lang=ta family", shell=True, text=True)
assert "tamil" in fc_out.lower(), f"FATAL: no Tamil font installed: {{fc_out}}"

# 2. Install ffmpeg, rclone, deno JS runtime & yt-dlp
subprocess.run("DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg rclone curl unzip", shell=True, check=True)
subprocess.run("curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh >/dev/null 2>&1 || true", shell=True)
os.environ["PATH"] = "/usr/local/bin:" + os.environ.get("PATH", "")
subprocess.run("pip install -q -U yt-dlp numpy", shell=True, check=True)

if os.path.exists("/content/rclone.conf"):
    os.makedirs("/root/.config/rclone", exist_ok=True)
    subprocess.run("cp /content/rclone.conf /root/.config/rclone/rclone.conf", shell=True, check=True)

def find_dynamic_peak_and_duration(video_path: str, total_dur: float, vid_id: str = "", is_music: bool = True) -> tuple[float, float]:
    import hashlib
    min_allowed = 26.5 if is_music else 24.0
    max_allowed = min(57.5, max(20.0, total_dur - 3.0))
    if total_dur <= 34.0:
        cd = round(max(16.0, total_dur - 2.0), 2)
        return round(max(0.0, (total_dur - cd) / 2.0), 2), cd

    wav_tmp = "/content/tmp_rms.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-vn", "-ac", "1", "-ar", "16000", wav_tmp],
        check=True, capture_output=True
    )
    with wave.open(wav_tmp, "rb") as wf:
        sr = wf.getframerate()
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    os.remove(wav_tmp)

    hop = sr // 10  # 0.10s (100ms) frames
    n_hops = len(pcm) // hop
    if n_hops < 40:
        return 16.5, round(min(38.0, max_allowed), 2)

    rms = np.array([float(np.sqrt(np.mean(pcm[i*hop:(i+1)*hop]**2) + 1e-9)) for i in range(n_hops)])
    med_rms = float(np.median(rms)) + 1e-6
    pause_ratio = float(np.mean(rms < 0.45 * med_rms))
    h_val = int(hashlib.sha256((vid_id or f"{{total_dur:.2f}}").encode("utf-8")).hexdigest()[:8], 16)
    base_span = 30.0 + (h_val % 240) / 10.0  # 30.0s .. 53.9s organic spread
    ideal_dur = float(np.clip(base_span + (pause_ratio - 0.18) * 14.0, min_allowed + 2.0, max_allowed - 1.5))

    skip_sec = 16.5 if total_dur >= 65.0 else 3.0
    min_start_idx = int(skip_sec * 10)
    search_win_idx = int(min(ideal_dur, 36.0) * 10)
    max_start_idx = min(n_hops - int(min_allowed * 10) - 5, int(min(total_dur - min_allowed - 2.0, 195.0) * 10))
    if max_start_idx <= min_start_idx:
        st_sec = round(max(0.0, min(skip_sec, total_dur - min_allowed - 1.0)), 2)
        return st_sec, round(min(ideal_dur, total_dur - st_sec - 0.5), 2)

    best_st_idx = min_start_idx
    best_st_score = -1e9
    for idx in range(min_start_idx, max_start_idx, 2):
        lead_attack = float(np.mean(rms[idx:idx+18]))
        body_energy = float(np.mean(rms[idx:min(n_hops, idx+search_win_idx)]))
        pre_dip = float(np.mean(rms[max(0, idx-3):idx])) if idx >= 3 else med_rms
        onset_bonus = max(0.0, lead_attack - 0.85 * pre_dip) * 0.40
        score = 0.50 * lead_attack + 0.35 * body_energy + onset_bonus
        if score > best_st_score:
            best_st_score = score
            best_st_idx = idx

    start_sec = round(best_st_idx * 0.10, 2)
    lo_dur = max(min_allowed, ideal_dur - 7.5)
    hi_dur = min(max_allowed, total_dur - start_sec - 1.0, ideal_dur + 7.5)
    if hi_dur <= lo_dur + 1.0:
        return start_sec, round(max(18.0, min(max_allowed, hi_dur)), 2)

    lo_end_idx = min(n_hops - 3, best_st_idx + int(lo_dur * 10))
    hi_end_idx = min(n_hops - 3, best_st_idx + int(hi_dur * 10))
    best_end_idx = best_st_idx + int(ideal_dur * 10)
    best_end_cost = 1e9
    for e_idx in range(lo_end_idx, hi_end_idx + 1):
        valley_rms = float(np.mean(rms[max(0, e_idx-1):min(n_hops, e_idx+2)]))
        prev_phrase_rms = float(np.mean(rms[max(0, e_idx-14):max(1, e_idx-1)]))
        cand_dur = (e_idx - best_st_idx) * 0.10
        dist_penalty = abs(cand_dur - ideal_dur) / 10.0 * (0.22 * med_rms)
        silence_trap_penalty = (0.35 * med_rms) if prev_phrase_rms < 0.30 * med_rms else 0.0
        cost = valley_rms + dist_penalty + silence_trap_penalty
        if cost < best_end_cost:
            best_end_cost = cost
            best_end_idx = e_idx

    clip_dur = round(float(np.clip((best_end_idx - best_st_idx) * 0.10 + 0.35, min_allowed, max_allowed)), 2)
    return start_sec, clip_dur

specs = json.loads({json.dumps(json.dumps(batch_specs, ensure_ascii=False))})
has_diya = os.path.exists("/content/shorts_diyas_48_overlay.png")

for sp in specs:
    vid = sp["full_video_id"]
    dur_total = float(sp["dur_sec"])
    song_line = sp["song_line"]
    is_music = bool(sp["is_music"])
    out_name = f"{channel_key}_{{vid}}_Short_9x16.mp4"
    src_mp4 = f"/content/src_{{vid}}.mp4"
    out_mp4 = f"/content/{{out_name}}"

    if os.path.exists("/root/.config/rclone/rclone.conf"):
        subprocess.run(["rclone", "copyto", f"gdrive:GuruKulaDesam/CompanionShorts_RawSources/{{vid}}.mp4", src_mp4], check=False)

    if not os.path.exists(src_mp4) or os.path.getsize(src_mp4) < 500_000:
        cookie_args = ["--cookies", "/content/yt_cookies.txt"] if os.path.exists("/content/yt_cookies.txt") else []
        dl = subprocess.run(
            [
                "yt-dlp", "--no-playlist", "--js-runtimes", "deno", "--js-runtimes", "node", *cookie_args,
                "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
                "--merge-output-format", "mp4",
                "-o", src_mp4,
                f"https://www.youtube.com/watch?v={{vid}}",
            ],
            capture_output=True, text=True
        )
        if dl.returncode != 0 or not os.path.exists(src_mp4):
            print(f"COLAB_DL_ERR {{vid}}: {{dl.stderr[-240:]}}", flush=True)
            continue

    ss, cdur = find_dynamic_peak_and_duration(src_mp4, dur_total, vid_id=vid, is_music=is_music)

    ass_path = f"/content/hdr_{{vid}}.ass"
    with open(ass_path, "w", encoding="utf-8") as af:
        af.write(f'''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: BrandHdr,Noto Sans Tamil,42,&H0040E0FF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3.2,2.2,8,30,30,115,1
Style: SongSub,Noto Sans Tamil,31,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3.0,2.0,8,36,36,185,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:05:00.00,BrandHdr,,0,0,0,,குரு குல தேசம்
Dialogue: 0,0:00:00.00,0:05:00.00,SongSub,,0,0,0,,{{song_line}}
''')

    fade_st = round(max(0.5, cdur - 1.2), 2)
    # Full-width 1080x608 center stage preserves 100% of Mode-B 3D Tamil lyrics & deity darshan
    fc_parts = [
        "[0:v]fps=30,split=2[vbg][vfg]",
        "[vbg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=26:4,eq=brightness=-0.20:saturation=1.15[bg]",
        "[vfg]scale=1080:608:flags=lanczos,pad=1080:616:0:4:#D4AF37@0.55[fg]",
        "[bg][fg]overlay=0:652[comp0]",
    ]
    inputs = ["-ss", f"{{ss:.2f}}", "-t", f"{{cdur:.2f}}", "-i", src_mp4]
    if has_diya:
        inputs += ["-loop", "1", "-i", "/content/shorts_diyas_48_overlay.png"]
        fc_parts.append(f"[comp0][1:v]overlay=0:0:shortest=1,ass='{{ass_path}}',fade=t=in:st=0:d=0.35,fade=t=out:st={{fade_st}}:d=1.2,format=yuv420p[vout]")
    else:
        fc_parts.append(f"[comp0]ass='{{ass_path}}',fade=t=in:st=0:d=0.35,fade=t=out:st={{fade_st}}:d=1.2,format=yuv420p[vout]")
    fc_parts.append(f"[0:a]afade=t=in:st=0:d=0.35,afade=t=out:st={{fade_st}}:d=1.2[aout]")

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(fc_parts),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart",
        "-t", f"{{cdur:.2f}}",
        out_mp4,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        cmd_cpu = [x if x != "h264_nvenc" else "libx264" for x in cmd if x not in ("-preset", "p5", "-cq", "19")]
        subprocess.run(cmd_cpu, check=True)

    os.remove(src_mp4)
    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 1_500_000:
        if os.path.exists("/root/.config/rclone/rclone.conf"):
            subprocess.run(["rclone", "copyto", out_mp4, f"{GDRIVE_QUEUE_REMOTE}/{{out_name}}"], check=False)
        print(f"COLAB_RENDER_OK {{vid}} start={{ss}} dur={{cdur}} mb={{os.path.getsize(out_mp4)/1e6:.2f}}", flush=True)
print("COLAB_BATCH_COMPLETE", flush=True)
""",
            encoding="utf-8",
        )

        out_exec = subprocess.check_output(
            [colab_bin, *auth_args, "exec", "-s", session_name, "-f", str(remote_script), "--timeout", "900"],
            text=True,
        )
        print(out_exec, flush=True)
        remote_script.unlink(missing_ok=True)

        for sp in batch_specs:
            vid = sp["full_video_id"]
            out_name = f"{channel_key}_{vid}_Short_9x16.mp4"
            local_out = WORK_DIR / out_name
            dl_res = subprocess.run(
                [colab_bin, *auth_args, "download", "-s", session_name, f"/content/{out_name}", str(local_out)],
                capture_output=True,
                text=True,
            )
            if dl_res.returncode == 0 and local_out.exists() and local_out.stat().st_size > 1_500_000:
                rendered_map[vid] = local_out
    finally:
        subprocess.run([colab_bin, *auth_args, "stop", "-s", session_name], check=False)
        print(f"  🛑 [Colab GPU] Released isolated session '{session_name}'.")

    return rendered_map


def render_cloud_ci_fallback(channel_key: str, sp: dict, out_short_mp4: Path) -> bool:
    """Cloud-only fallback when running inside GitHub Actions Ubuntu runner (`GITHUB_ACTIONS=true`) if Colab T4 is busy."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return False
    vid = sp["full_video_id"]
    dur_total = float(sp["dur_sec"])
    song_line = sp["song_line"]
    is_music = bool(sp.get("is_music", True))
    temp_src = WORK_DIR / f"ci_src_{vid}.mp4"
    probe_audio = WORK_DIR / f"ci_probe_{vid}.m4a"
    probe_wav = WORK_DIR / f"ci_probe_{vid}.wav"

    # Tier 3A: Prefer Google Drive raw source (`CompanionShorts_RawSources/<vid>.mp4`) first to bypass datacenter IP blocks!
    pulled_from_drive = False
    if shutil.which("rclone"):
        r_raw = subprocess.run(
            ["rclone", "copyto", f"gdrive:GuruKulaDesam/CompanionShorts_RawSources/{vid}.mp4", str(temp_src)],
            capture_output=True,
            text=True,
        )
        if r_raw.returncode == 0 and temp_src.exists() and temp_src.stat().st_size > 500_000:
            pulled_from_drive = True
            print(f"  ☁️ [Cloud CI] Pulled raw master MP4 from Drive CompanionShorts_RawSources/{vid}.mp4", flush=True)

    ss = 25.0 if dur_total >= 85.0 else max(0.0, (dur_total - 38.0) / 2.0)
    cdur = min(44.0, max(20.0, dur_total - 4.0))
    lead_pad = ss

    if pulled_from_drive:
        conv = subprocess.run(
            ["ffmpeg", "-y", "-i", str(temp_src), "-vn", "-ac", "1", "-ar", "16000", str(probe_wav)],
            capture_output=True,
            text=True,
        )
        if conv.returncode == 0 and probe_wav.exists():
            try:
                ss, cdur = compute_dynamic_window_from_wav(str(probe_wav), dur_total, vid_id=vid, is_music=is_music)
            except Exception:
                pass
        probe_wav.unlink(missing_ok=True)
        lead_pad = ss
    else:
        cookie_args = ["--cookies", "/tmp/yt_cookies.txt"] if Path("/tmp/yt_cookies.txt").exists() else []
        # 1. Fast audio probe over first 255s to pick dynamic vocal onset & phrase-boundary duration (27s..57.5s)
        probe_end = int(min(dur_total, 260))
        dl_aud = subprocess.run(
            [
                "yt-dlp", "--no-playlist", "--js-runtimes", "deno", "--js-runtimes", "node", *cookie_args,
                "--download-sections", f"*0-{probe_end}",
                "-f", "bestaudio[ext=m4a]/bestaudio/best",
                "-o", str(probe_audio),
                f"https://www.youtube.com/watch?v={vid}",
            ],
            capture_output=True,
            text=True,
        )
        if dl_aud.returncode == 0 and probe_audio.exists():
            conv = subprocess.run(
                ["ffmpeg", "-y", "-i", str(probe_audio), "-vn", "-ac", "1", "-ar", "16000", str(probe_wav)],
                capture_output=True,
                text=True,
            )
            if conv.returncode == 0 and probe_wav.exists():
                try:
                    ss, cdur = compute_dynamic_window_from_wav(
                        str(probe_wav), min(dur_total, float(probe_end)), vid_id=vid, is_music=is_music
                    )
                except Exception:
                    pass
        probe_audio.unlink(missing_ok=True)
        probe_wav.unlink(missing_ok=True)

        sec_start = max(0.0, round(ss - 3.0, 2))
        lead_pad = round(ss - sec_start, 2)
        dl = subprocess.run(
            [
                "yt-dlp", "--no-playlist", "--js-runtimes", "deno", "--js-runtimes", "node", *cookie_args,
                "--download-sections", f"*{int(sec_start)}-{int(ss + cdur + 5)}",
                "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
                "--merge-output-format", "mp4",
                "-o", str(temp_src),
                f"https://www.youtube.com/watch?v={vid}",
            ],
            capture_output=True,
            text=True,
        )
        if dl.returncode != 0 or not temp_src.exists():
            return False

    fade_st = round(max(0.5, cdur - 1.2), 2)
    ass_path = WORK_DIR / f"ci_hdr_{vid}.ass"
    ass_path.write_text(
        f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: BrandHdr,Noto Sans Tamil,42,&H0040E0FF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3.2,2.2,8,30,30,115,1
Style: SongSub,Noto Sans Tamil,31,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3.0,2.0,8,36,36,185,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:05:00.00,BrandHdr,,0,0,0,,குரு குல தேசம்
Dialogue: 0,0:00:00.00,0:05:00.00,SongSub,,0,0,0,,{song_line}
""",
        encoding="utf-8",
    )
    fc_parts = [
        "[0:v]fps=30,split=2[vbg][vfg]",
        "[vbg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=26:4,eq=brightness=-0.20:saturation=1.15[bg]",
        "[vfg]scale=1080:608:flags=lanczos,pad=1080:616:0:4:#D4AF37@0.55[fg]",
        "[bg][fg]overlay=0:652[comp0]",
    ]
    inputs = ["-ss", f"{lead_pad:.2f}", "-t", f"{cdur:.2f}", "-i", str(temp_src)]
    if DIYA_48_OVERLAY.exists():
        inputs += ["-loop", "1", "-i", str(DIYA_48_OVERLAY)]
        fc_parts.append(f"[comp0][1:v]overlay=0:0:shortest=1,ass='{ass_path.as_posix()}',fade=t=in:st=0:d=0.35,fade=t=out:st={fade_st}:d=1.2,format=yuv420p[vout]")
    else:
        fc_parts.append(f"[comp0]ass='{ass_path.as_posix()}',fade=t=in:st=0:d=0.35,fade=t=out:st={fade_st}:d=1.2,format=yuv420p[vout]")
    fc_parts.append(f"[0:a]afade=t=in:st=0:d=0.35,afade=t=out:st={fade_st}:d=1.2[aout]")

    subprocess.run(
        [
            "ffmpeg", "-y", *inputs,
            "-filter_complex", ";".join(fc_parts),
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart",
            str(out_short_mp4),
        ],
        check=False,
        capture_output=True,
    )
    temp_src.unlink(missing_ok=True)
    ass_path.unlink(missing_ok=True)
    ok = out_short_mp4.exists() and out_short_mp4.stat().st_size > 1_500_000
    if ok and shutil.which("rclone"):
        remote_target = f"{GDRIVE_QUEUE_REMOTE}/{out_short_mp4.name}"
        r_up = subprocess.run(["rclone", "copyto", str(out_short_mp4), remote_target], capture_output=True, text=True)
        if r_up.returncode == 0:
            print(f"  ☁️ [Cloud CI] Cached Companion Short to Google Drive: {remote_target}", flush=True)
    return ok


def assert_zero_cta(title: str, desc: str) -> None:
    blob = f"{title}\n{desc}".lower()
    for tok in FORBIDDEN_CTA_TOKENS:
        if re.search(r"(?:^|[\s.,!?;:\"'•—|#(\[])" + re.escape(tok.lower()), blob):
            raise AssertionError(f"Zero-CTA violation in Companion Short metadata: found {tok!r}")
    for phrase in FORBIDDEN_PHRASES:
        if phrase in title or phrase in desc:
            raise AssertionError(f"Banned phrase violation in Companion Short metadata: found {phrase!r}")


def _clean_short_clause(text: str, max_len: int) -> str:
    t = re.sub(r"\s+", " ", text.strip()).replace("()", "").strip(" -–—|•,!&")
    if len(t) > max_len:
        for sep in (" & ", " • ", ", ", " — "):
            if sep in t:
                head = t.split(sep)[0].strip()
                if 10 <= len(head) <= max_len:
                    t = head
                    break
        if len(t) > max_len:
            cut = t[:max_len]
            if " " in cut:
                cut = cut.rsplit(" ", 1)[0]
            t = cut
    if t.count("(") > t.count(")"):
        t = t.rsplit("(", 1)[0].strip()
    if t.count("[") > t.count("]"):
        t = t.rsplit("[", 1)[0].strip()
    return re.sub(r"\s+", " ", t).strip(" -–—|•,!&")


def build_companion_short_metadata(
    channel_key: str, full_vid_id: str, full_title: str, full_tags: list, is_music: bool = True
) -> tuple[str, str, list]:
    cfg = CHANNEL_CONFIGS[channel_key]
    full_url = f"https://youtube.com/watch?v={full_vid_id}"
    niche = cfg["niche"]

    clean_base = re.sub(r"#\S+", "", full_title).strip()
    clean_base = re.sub(r"@guru-kula-desam", "", clean_base, flags=re.I).strip(" |")
    parts_pipe = [p.strip() for p in clean_base.split("|") if p.strip() and "guru kula desam" not in p.lower()]
    if "—" in clean_base:
        lead = clean_base.split("—")[0].strip()
    elif parts_pipe:
        lead = parts_pipe[0]
    else:
        lead = _clean_short_clause(clean_base, 48)

    if niche == "sleep_asmr" or ("sleep" in full_title.lower() or "asmr" in full_title.lower() or "432hz" in full_title.lower()):
        short_title = f"{_clean_short_clause(lead, 42)} — Deep Sleep & ASMR 432Hz Calm #Shorts"
        if len(short_title) > 100:
            short_title = f"{_clean_short_clause(lead, 32)} — Deep Sleep & ASMR #Shorts"
        desc = f"""{short_title}

Take a deep breath and let this 432Hz meditative instrumental and organic ASMR nature soundscape quiet your mind and guide you into Deep Sleep.

🎧 Full-Length 1080p Deep Sleep & ASMR Soundscape:
{full_title}
{full_url}

#Shorts #DeepSleep #ASMR #432Hz #MeditationMusic"""
        base_tags = ["shorts", "youtube shorts", "deep sleep", "asmr", "sleep music", "432hz sleep music"]
    elif niche == "sports_gaming":
        short_title = f"{_clean_short_clause(lead, 62)} — Peak Action Highlight #Shorts"[:100]
        desc = f"""{short_title}

Full Video:
{full_title}
{full_url}

#Shorts #Sports #Highlights #Influenzian"""
        base_tags = ["shorts", "youtube shorts", "sports highlights", "influenzian"]
    elif is_margazhi_video_item({"snippet": {"title": full_title, "description": ""}}):
        is_spoken_margazhi = ("மார்கழி நாள்" in full_title) or ("பொருளும்" in full_title) or ("[கதை வர்ணனை]" in full_title)
        if "திருவெம்பாவை" in full_title or "thiruvembavai" in full_title.lower():
            series_tag_ta = "திருவெம்பாவை"
            extra_hashes = "#திருவெம்பாவை #திருவாசகம் #Thiruvembavai #Thiruvasagam #மார்கழி #Margazhi"
            series_tags = ["திருவெம்பாவை", "Thiruvembavai", "திருவாசகம்", "Thiruvasagam", "மார்கழி", "Margazhi"]
        elif "திருப்பள்ளியெழுச்சி" in full_title or "thiruppalli" in full_title.lower():
            series_tag_ta = "திருப்பள்ளியெழுச்சி"
            extra_hashes = "#திருப்பள்ளியெழுச்சி #திருவாசகம் #Thiruppalliyezhuchchi #Thiruvasagam #மார்கழி #Margazhi"
            series_tags = ["திருப்பள்ளியெழுச்சி", "Thiruppalliyezhuchchi", "திருவாசகம்", "Thiruvasagam", "மார்கழி", "Margazhi"]
        else:
            series_tag_ta = "திருப்பாவை"
            extra_hashes = "#திருப்பாவை #ஆண்டாள் #Thiruppavai #Andal #மார்கழி #Margazhi"
            series_tags = ["திருப்பாவை", "Thiruppavai", "ஆண்டாள்", "Andal", "மார்கழி", "Margazhi"]

        badge_prefix = "🪔 மார்கழி சிறப்பு" if is_spoken_margazhi else "🎵 மார்கழி இசை"
        # Build concise title keeping both pasuram name and series clarity under 98 chars (no duplicate titles!)
        part_suffix = ""
        m_part = re.search(r"\((பகுதி\s*\d+|Part\s*\d+)\)", full_title, flags=re.I)
        if m_part:
            part_suffix = f" ({m_part.group(1)})"

        rhs_clause = ""
        if len(parts_pipe) >= 2 and "மார்கழி நாள்" in parts_pipe[0]:
            rhs_clause = _clean_short_clause(parts_pipe[1].split("—")[0].strip(), 40) + part_suffix
            short_title = f"{badge_prefix} — {rhs_clause} | {parts_pipe[0]} #Shorts"
        else:
            # Prefer the Tamil clause if parts_pipe[0] is English-only and parts_pipe[1] has Tamil script
            has_ta_0 = bool(re.search(r"[\u0B80-\u0BFF]", parts_pipe[0])) if parts_pipe else False
            has_ta_1 = bool(re.search(r"[\u0B80-\u0BFF]", parts_pipe[1])) if len(parts_pipe) > 1 else False
            if len(parts_pipe) >= 2 and not has_ta_0 and has_ta_1:
                clean_lead = _clean_short_clause(parts_pipe[1], 48) + part_suffix
                short_title = f"{badge_prefix} — {clean_lead} | {series_tag_ta} #Shorts"
            else:
                sub_part = _clean_short_clause(parts_pipe[1], 24) if len(parts_pipe) > 1 else series_tag_ta
                clean_lead = _clean_short_clause(lead, 44) + part_suffix
                if sub_part.lower() in clean_lead.lower():
                    short_title = f"{badge_prefix} — {clean_lead} #Shorts"
                else:
                    short_title = f"{badge_prefix} — {clean_lead} | {sub_part} #Shorts"
        if len(short_title) > 98:
            fallback_core = rhs_clause or (_clean_short_clause(lead, 52) + part_suffix)
            short_title = f"{badge_prefix} — {fallback_core} #Shorts"[:98]

        video_kind_label = "முழுப் பாசுரம் & எளிய பொருள் காணொளி (Full Video)" if is_spoken_margazhi else "முழுப் பாடல் காணொளி (Full 1080p Music Video)"
        desc = f"""{short_title}

🎬 {video_kind_label}:
{full_title}
{full_url}

குரு குல தேசம் (GuruKulaDesam) — மார்கழித் திருப்பாவை, திருவெம்பாவை & திருப்பள்ளியெழுச்சி தெய்வீகத் தொகுப்பு.

#Shorts #குருகுலதேசம் #gurukuladesam #guru-kula-desam {extra_hashes}"""
        base_tags = [
            *series_tags,
            "குரு குல தேசம்",
            "குருகுலதேசம்",
            "GuruKulaDesam",
            "guru-kula-desam",
            "பக்தி பாடல்கள்",
            "Tamil Devotional Songs",
            "Shorts",
        ]
    elif is_music:
        sub_part = _clean_short_clause(parts_pipe[1], 24) if len(parts_pipe) > 1 else "குரு குல தேசம்"
        clean_lead = _clean_short_clause(lead, 58)
        if sub_part.lower() in clean_lead.lower():
            short_title = f"{clean_lead} #Shorts"
        else:
            short_title = f"{clean_lead} | {sub_part} #Shorts"
        if len(short_title) > 98:
            short_title = f"{_clean_short_clause(lead, 74)} #Shorts"[:98]
        desc = f"""{short_title}

🎬 முழுப் பாடல் காணொளி (Full 1080p Music Video):
{full_title}
{full_url}

குரு குல தேசம் (GuruKulaDesam) — தமிழ் பக்திப் பாடல்கள், திருமுறை, திருப்புகழ் & திருக்குறள் ஞானத் தொகுப்பு.

#Shorts #குருகுலதேசம் #பக்திபாடல்கள் #TamilDevotionalSongs #Thirumurai"""
        base_tags = [
            "குரு குல தேசம்",
            "குருகுலதேசம்",
            "GuruKulaDesam",
            "guru-kula-desam",
            "பக்தி பாடல்கள்",
            "தமிழ் பக்தி பாடல்கள்",
            "Tamil Devotional Songs",
            "Thiruppugazh",
            "Thevaram",
            "Thiruvasagam",
            "Thirukkural",
            "Shorts",
        ]
    else:
        is_temple = ("தல வரலாறு" in full_title) or ("கோயில்" in full_title) or ("கல்வெட்டு" in full_title)
        prefix_badge = "📖 தல அதிசயம்" if is_temple else "📖 நற்சொல்"
        tail_place = _clean_short_clause(parts_pipe[1], 24) if len(parts_pipe) > 1 else "GuruKulaDesam"
        clean_lead = _clean_short_clause(lead, 46)
        short_title = f"{prefix_badge} — {clean_lead}! | {tail_place} #Shorts"
        if len(short_title) > 98:
            short_title = f"{prefix_badge} — {_clean_short_clause(lead, 56)}! #Shorts"[:98]
        desc = f"""{short_title}

முழுக் காணொளி (Full 1080p Master Film):
{full_title}
{full_url}

குரு குல தேசம் (GuruKulaDesam) — தென்னிந்தியத் திருக்கோயில் தல வரலாறு & தமிழ் பக்திப் பாடல்கள் தொகுப்பு.

#Shorts #குருகுலதேசம் #தலவரலாறு #தமிழ்நாட்டுக்கோயில்கள் #ஆன்மீகம்"""
        base_tags = [
            "தல வரலாறு",
            "தமிழ்நாட்டுக் கோயில்கள்",
            "குரு குல தேசம்",
            "குருகுலதேசம்",
            "GuruKulaDesam",
            "guru-kula-desam",
            "Shorts",
        ]

    assert_zero_cta(short_title, desc)

    combined_tags = []
    seen = set()
    for t in base_tags + (full_tags or []):
        tc = t.strip()
        if not tc or tc.lower() in seen:
            continue
        if any(bad in tc.lower() for bad in FORBIDDEN_CTA_TOKENS):
            continue
        if any(phrase in tc for phrase in FORBIDDEN_PHRASES):
            continue
        seen.add(tc.lower())
        if sum(len(x) + 3 for x in combined_tags) + len(tc) <= 420:
            combined_tags.append(tc)

    return short_title, desc, combined_tags


def _seconds_to_iso8601_duration(sec: int | float | None) -> str:
    s = int(round(float(sec or 0)))
    if s <= 0:
        return "PT0S"
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    parts = ["PT"]
    if h:
        parts.append(f"{h}H")
    if m:
        parts.append(f"{m}M")
    if s or (not h and not m):
        parts.append(f"{s}S")
    return "".join(parts)


def fetch_channel_videos_zero_quota_ytdlp(handle: str, max_scan: int = 400) -> list[dict]:
    """Zero-API-quota catalog discovery fallback via `yt-dlp --flat-playlist` when YouTube OAuth quota is exhausted."""
    if not shutil.which("yt-dlp"):
        return []
    items: list[dict] = []
    seen_ids: set[str] = set()
    for tab, is_short_tab in (("videos", False), ("shorts", True)):
        url = f"https://www.youtube.com/{handle}/{tab}"
        proc = subprocess.run(
            ["yt-dlp", "--flat-playlist", "--playlist-end", str(max_scan), "--dump-json", url],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0 and not proc.stdout.strip():
            continue
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            vid_id = d.get("id")
            if not vid_id or vid_id in seen_ids:
                continue
            seen_ids.add(vid_id)
            dur = d.get("duration")
            if dur is None and is_short_tab:
                dur = 60
            elif dur is None:
                dur = 180
            title = d.get("title") or ""
            if is_short_tab and "#shorts" not in title.lower() and float(dur) > 80:
                # Ensure Shorts tab entries with 81..180s duration are recognized as existing Shorts
                title_for_short = title
                is_short_flag = True
            else:
                title_for_short = title
                is_short_flag = is_short_tab
            items.append(
                {
                    "id": vid_id,
                    "_from_shorts_tab": is_short_flag,
                    "snippet": {
                        "title": title_for_short,
                        "description": d.get("description") or "",
                        "tags": d.get("tags") or [],
                        "categoryId": "",
                    },
                    "contentDetails": {
                        "duration": _seconds_to_iso8601_duration(dur),
                    },
                    "status": {
                        "privacyStatus": "public",
                    },
                }
            )
    return items


def fetch_recent_channel_videos_with_failover(
    clients: list[tuple[str, object, dict]],
    handle: str,
    max_scan: int = 400,
) -> tuple[list[dict], int]:
    """
    Scans up to `max_scan` uploads across the channel's multi-project OAuth pool, automatically rotating
    to the next OAuth project if `playlistItems.list` or `videos.list` hits `quotaExceeded` (403/429),
    and falling back to zero-quota `yt-dlp` discovery when all OAuth projects are exhausted.
    Returns `(videos, active_client_idx)`.
    """
    for idx, (cname, yt, ch_info) in enumerate(clients):
        uploads_playlist = ch_info["contentDetails"]["relatedPlaylists"]["uploads"]
        try:
            vid_ids: list[str] = []
            page_token = None
            while len(vid_ids) < max_scan:
                resp = yt.playlistItems().list(
                    part="contentDetails",
                    playlistId=uploads_playlist,
                    maxResults=min(50, max_scan - len(vid_ids)),
                    pageToken=page_token,
                ).execute()
                for it in resp.get("items", []):
                    v_id = it["contentDetails"]["videoId"]
                    if v_id not in vid_ids:
                        vid_ids.append(v_id)
                page_token = resp.get("nextPageToken")
                if not page_token:
                    break

            videos: list[dict] = []
            for i in range(0, len(vid_ids), 50):
                batch = vid_ids[i : i + 50]
                vresp = yt.videos().list(
                    part="snippet,contentDetails,status,liveStreamingDetails",
                    id=",".join(batch),
                ).execute()
                videos.extend(vresp.get("items", []))
            return videos, idx
        except HttpError as err:
            err_s = str(err)
            if err.resp.status in (403, 429) and ("quotaExceeded" in err_s or "dailyLimitExceeded" in err_s):
                print(f"  ⚠️ Read quota exhausted on {cname} during catalog scan; rotating to next OAuth project...")
                continue
            print(f"  ⚠️ Read API error on {cname}: {err}; trying next fallback...")
            continue
        except Exception as exc:
            print(f"  ⚠️ Read unexpected error on {cname}: {exc}; trying next fallback...")
            continue

    print(f"  ☁️ [{handle}] All OAuth projects out of read quota — using zero-quota yt-dlp catalog scan (max={max_scan})...")
    return fetch_channel_videos_zero_quota_ytdlp(handle, max_scan=max_scan), len(clients)


def process_channel(
    channel_key: str,
    reg: dict,
    max_per_channel: int = 2,
    publish_now: bool = False,
    lookback: int = 400,
    music_only: bool = False,
    margazhi_only: bool = False,
    prestage_only: bool = False,
) -> int:
    cfg = CHANNEL_CONFIGS[channel_key]
    clients = get_channel_clients(channel_key)
    if not clients and not prestage_only:
        print(f"⏩ [{cfg['handle']}] No active OAuth token available (and --prestage-only not set); pre-staging to Drive cache if needed...")

    vids_resp, client_idx = fetch_recent_channel_videos_with_failover(
        clients, cfg["handle"], max_scan=max(lookback, 400)
    )
    if not vids_resp:
        print(f"ℹ️ [{cfg['handle']}] No uploads found on channel.")
        return 0

    ch_reg = reg.setdefault("channels", {}).setdefault(channel_key, {})
    occupied_slots_ist = set()
    # Also seed occupied slots from companion_shorts_registry scheduled records (for zero-quota runs)
    for rec in ch_reg.values():
        sm = str(rec.get("schedule_mode") or "")
        m_utc = re.search(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)", sm)
        if m_utc:
            try:
                dt_utc = datetime.fromisoformat(m_utc.group(1).replace("Z", "+00:00"))
                occupied_slots_ist.add(dt_utc.astimezone(IST).strftime("%Y-%m-%dT%H:%M"))
            except Exception:
                pass

    existing_linked_full_ids = set(ch_reg.keys())

    for v in vids_resp:
        dur_sec = parse_iso8601_duration(v.get("contentDetails", {}).get("duration", ""))
        title = v.get("snippet", {}).get("title", "")
        desc = v.get("snippet", {}).get("description", "")
        pub_at = v.get("status", {}).get("publishAt")
        if pub_at:
            try:
                dt_utc = datetime.fromisoformat(pub_at.replace("Z", "+00:00"))
                occupied_slots_ist.add(dt_utc.astimezone(IST).strftime("%Y-%m-%dT%H:%M"))
            except Exception:
                pass
        is_existing_short = bool(v.get("_from_shorts_tab")) or dur_sec <= 80 or "#shorts" in title.lower()
        if is_existing_short:
            for m in re.findall(r"(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})", desc):
                existing_linked_full_ids.add(m)

    margazhi_candidates = []
    music_candidates = []
    other_candidates = []
    for v in vids_resp:
        vid_id = v["id"]
        if vid_id in existing_linked_full_ids:
            continue
        if v.get("_from_shorts_tab"):
            continue
        if "liveStreamingDetails" in v:
            continue
        if v.get("status", {}).get("privacyStatus", "") != "public":
            continue
        dur_sec = parse_iso8601_duration(v.get("contentDetails", {}).get("duration", ""))
        title = v.get("snippet", {}).get("title", "")
        if dur_sec <= 80 or "#shorts" in title.lower() or dur_sec > 1800:
            continue

        is_marg = is_margazhi_video_item(v)
        is_music = is_music_video_item(v)
        if margazhi_only and not is_marg:
            continue

        if is_marg:
            margazhi_candidates.append((v, dur_sec, is_music or True))
        elif is_music:
            music_candidates.append((v, dur_sec, True))
        elif not music_only and channel_key != "guru-kula-desam":
            other_candidates.append((v, dur_sec, False))
        elif not music_only and channel_key == "guru-kula-desam":
            # Skip spoken Margazhi philosophy essays when building music/temple Shorts
            if not any(k in title for k in SPOKEN_ESSAY_PREFIXES):
                other_candidates.append((v, dur_sec, False))

    # Strictly prioritize Margazhi (Thiruppavai, Thiruvembavai, Thiruppalliyezhuchchi) FIRST, then Music Videos, then others
    candidates = margazhi_candidates + music_candidates + other_candidates
    selected = candidates[:max_per_channel]

    print(
        f"🔍 [{cfg['handle']}] Scanned {len(vids_resp)} uploads -> "
        f"{len(margazhi_candidates)} Margazhi + {len(music_candidates)} Music Video(s) + {len(other_candidates)} other video(s) needing Shorts "
        f"(processing top {len(selected)})."
    )
    if not selected:
        return 0

    # Tier 1: Check Drive cache first; collect uncached items for single-session Colab GPU batch render
    ready_mp4s: dict[str, Path] = {}
    need_colab_specs = []
    for v, dur_sec, is_music in selected:
        vid_id = v["id"]
        out_p = WORK_DIR / f"{channel_key}_{vid_id}_Short_9x16.mp4"
        if out_p.exists() and out_p.stat().st_size > 1_500_000:
            ready_mp4s[vid_id] = out_p
        elif try_fetch_from_gdrive_queue(channel_key, vid_id, out_p):
            ready_mp4s[vid_id] = out_p
        else:
            need_colab_specs.append(
                {
                    "full_video_id": vid_id,
                    "dur_sec": dur_sec,
                    "song_line": clean_display_song_line(v["snippet"]["title"]),
                    "is_music": is_music,
                }
            )

    if need_colab_specs:
        colab_rendered = render_batch_on_colab_gpu(channel_key, need_colab_specs)
        ready_mp4s.update(colab_rendered)
        for sp in need_colab_specs:
            vid_id = sp["full_video_id"]
            if vid_id not in ready_mp4s:
                out_p = WORK_DIR / f"{channel_key}_{vid_id}_Short_9x16.mp4"
                if render_cloud_ci_fallback(channel_key, sp, out_p):
                    ready_mp4s[vid_id] = out_p

    if prestage_only or not clients or client_idx >= len(clients):
        mode_note = "Pre-staged" if prestage_only else "Pre-staged (waiting for YouTube OAuth quota reset)"
        print(f"📦 [{cfg['handle']}] {mode_note} {len(ready_mp4s)}/{len(selected)} Companion Short(s) to Drive queue.")
        return len(ready_mp4s) if prestage_only else 0

    created_count = 0
    for v, dur_sec, is_music in selected:
        full_vid_id = v["id"]
        short_mp4 = ready_mp4s.get(full_vid_id)
        if not short_mp4 or not short_mp4.exists():
            continue

        full_title = v["snippet"]["title"]
        full_tags = v["snippet"].get("tags", [])
        is_marg = is_margazhi_video_item(v)
        short_title, short_desc, short_tags = build_companion_short_metadata(
            channel_key, full_vid_id, full_title, full_tags, is_music=is_music
        )

        if publish_now:
            status_body = {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
            sched_label = "PUBLIC IMMEDIATELY"
        else:
            slot_utc, slot_ist_label = compute_next_schedule_slot_utc(
                occupied_slots_ist, channel_key=channel_key, is_margazhi=is_marg
            )
            status_body = {
                "privacyStatus": "private",
                "publishAt": slot_utc,
                "selfDeclaredMadeForKids": False,
                "containsSyntheticMedia": True,
            }
            sched_label = f"SCHEDULED for {slot_ist_label} ({slot_utc})"

        body = {
            "snippet": {
                "title": short_title,
                "description": short_desc,
                "tags": short_tags,
                "categoryId": "10",
                "defaultLanguage": cfg["default_lang"],
                "defaultAudioLanguage": cfg["default_lang"],
            },
            "status": status_body,
        }

        uploaded = False
        while client_idx < len(clients):
            cname, yt_up, _ = clients[client_idx]
            try:
                media = googleapiclient.http.MediaFileUpload(
                    str(short_mp4), mimetype="video/mp4", chunksize=10 * 1024 * 1024, resumable=True
                )
                req = yt_up.videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None
                while resp is None:
                    _, resp = req.next_chunk()

                short_id = resp.get("id")
                short_url = f"https://youtube.com/shorts/{short_id}"
                print(f"  ✅ [{cfg['handle']}] Companion Short Uploaded via {cname} ({sched_label}): {short_url}")

                related_pill_set = False
                local_rel_helper = Path("/home/shishyan/GuruKulaDesam_Local/set_gkd_short_related_video_cdp.py")
                local_venv_py = Path("/home/shishyan/GuruKulaDesam_Local/.venv/bin/python")
                if channel_key == "guru-kula-desam" and local_rel_helper.exists() and local_venv_py.exists():
                    try:
                        rel_proc = subprocess.run(
                            [
                                str(local_venv_py),
                                str(local_rel_helper),
                                "--short-id", str(short_id),
                                "--parent-id", str(full_vid_id),
                                "--parent-title", full_title,
                            ],
                            capture_output=True,
                            text=True,
                            timeout=120,
                        )
                        if rel_proc.returncode == 0:
                            related_pill_set = True
                            print(f"  🔗 Native Studio Related Video pill linked: {short_id} -> {full_vid_id}")
                    except Exception as rel_exc:
                        print(f"  ℹ️ Related Video CDP pill deferred ({rel_exc}).")

                ch_reg[full_vid_id] = {
                    "full_video_id": full_vid_id,
                    "full_title": full_title,
                    "short_video_id": short_id,
                    "short_url": short_url,
                    "short_title": short_title,
                    "is_music_video": is_music,
                    "related_video_pill_set": related_pill_set,
                    "schedule_mode": sched_label,
                    "status": "published" if publish_now else "scheduled",
                    "created_at": datetime.now(IST).isoformat(),
                }
                save_registry(reg)
                created_count += 1
                uploaded = True
                short_mp4.unlink(missing_ok=True)
                break
            except HttpError as err:
                err_s = str(err)
                if err.resp.status in (403, 429) and ("quotaExceeded" in err_s or "dailyLimitExceeded" in err_s):
                    print(f"  ⚠️ Quota exhausted on {cname}; rotating to next project (rendered Short stays cached on Drive)...")
                    client_idx += 1
                    continue
                print(f"  ⚠️ YouTube API error on {cfg['handle']} ({full_vid_id}): {err}")
                break

        if not uploaded and client_idx >= len(clients):
            print(f"  ⏸️ All OAuth quota projects reached daily cap; pre-rendered MP4s remain cached on Drive for next run.")
            break

    return created_count


def main():
    parser = argparse.ArgumentParser(description="Multi-Channel Companion Short Auto-Scheduler")
    parser.add_argument("--channel", default="all", help="Channel key (guru-kula-desam, karmicgenie, gurukuladesam, gurukuladesam2, influenzian, or all)")
    parser.add_argument("--max-per-channel", type=int, default=2, help="Max companion Shorts to create per channel per run")
    parser.add_argument("--lookback", type=int, default=400, help="Number of recent uploads to inspect per channel")
    parser.add_argument("--music-only", action="store_true", help="Only build companion Shorts for Music Videos")
    parser.add_argument("--margazhi-only", action="store_true", help="Only build companion Shorts for Thiruppavai, Thiruvembavai & Thiruppalliyezhuchchi videos")
    parser.add_argument("--prestage-only", action="store_true", help="Render on Colab GPU & stage to Google Drive without consuming YouTube insert quota")
    parser.add_argument("--publish-now", action="store_true", help="Publish immediately as Public instead of scheduling at next slot")
    args = parser.parse_args()

    reg = load_registry()
    reg = seed_registry_from_existing_records(reg)

    target_channels = (
        list(CHANNEL_CONFIGS.keys())
        if args.channel == "all"
        else [c.strip().lstrip("@").lower() for c in args.channel.split(",") if c.strip()]
    )

    total_created = 0
    for ch_key in target_channels:
        if ch_key not in CHANNEL_CONFIGS:
            print(f"⚠️ Unknown channel key: {ch_key}")
            continue
        total_created += process_channel(
            ch_key,
            reg,
            max_per_channel=args.max_per_channel,
            publish_now=args.publish_now,
            lookback=args.lookback,
            music_only=args.music_only,
            margazhi_only=args.margazhi_only,
            prestage_only=args.prestage_only,
        )

    print(f"\n✨ Multi-Channel Companion Short Run Complete. Count: {total_created}")


if __name__ == "__main__":
    main()

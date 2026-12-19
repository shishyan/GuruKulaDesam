#!/usr/bin/env python3
"""
End-to-End 30-Day Margazhi Brahma-Muhurtham Production Pipeline (`04:30 AM IST`)
=================================================================================
Target Channels:
  - `@guru-kula-desam` (`UCPqB1A_WzpLJec6q69BOO3Q`) — Daily `04:30 AM IST` scheduled release
    (cleanly isolated from `07:00 IST` & `19:30 IST` தல வரலாறு slots!)
  - `@TamilDailyLife` (`UCDdEZ6CPCr6tIzWdDY9mzxg`) — Companion daily wisdom storytelling assets

Strict Global Invariants Enforced:
  1. ZERO Local Master Video Renders & ZERO Local Whisper:
     All Remotion `TamilDailyLifeDynamic` 1080p30 renders run strictly on Cloud GPU via Colab CLI
     (`/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab`), never touching active sessions `4cd4a0` or `cnbc85`.
  2. Mandatory `eleven_v4` @ `91%` (`0.91x`, +8% over legacy 0.84x) & 4-Stem Studio Music Mix:
     - Voice: `ShishyanTM` (`4Ti6ecav4G1JU5JkCUn5`) or fallback `GuruKulaDesam` (`Mu63hpI1uigjGMdYVTDr`)
       with `"model_id": "eleven_v4"` and `"speed": 0.91` + `rubberband=tempo=0.91:formant=preserved`.
     - Stems from `/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/`:
       * `Intro.wav` -> Section 1 (Greeting + Thiruppavai Pasuram)
       * `Interlude.wav` -> Section 2 (Thiruppavai Tamil விளக்கம் + bhakti reflection)
       * `Interlude.wav` -> Section 3 (Thiruvempavai / Thiruppalliezuchi Pasuram)
       * `Interlude.wav` -> Section 4 (Shaiva Tamil விளக்கம் + benediction) -> `Outro.wav`
       * `Background.wav` seamlessly looped & ducked at `-26 dB` (`10**(-26/20) = 0.0501`) behind speech!
  3. Headless `gflow-headless` `nano-pro` Dawn Visuals + v2 50/50 Cinema Poster Thumbnails:
     - Top pill `மார்கழி தரிசனம்` + `மார்கழி திங்கள்` (or day's Pasuram title) 3D solid polished gold lettering
     - Zero `"16:9"`, `"24K"`, `"completely blank"`, zero UI/play icons, `< 2 MB` JPEG cap.
  4. Mandatory Colab Tamil `fonts-taml` Verification + Remotion Proof Still Check before 1080p30 render.
  5. Zero-CTA & Zero-Clock/Bad-Time Validation across all spoken narration and YouTube metadata.

Usage Examples:
  # Validate all 30 days in master calendar (dry-run audit):
  python3 tools/build_margazhi_30day_pipeline.py --validate-only

  # Generate only Day 1 v2 Movie-Poster thumbnail:
  python3 tools/build_margazhi_30day_pipeline.py --days 1 --stage poster

  # Full end-to-end build for Day 1 (TTS + 4-stem mix + visuals + poster + Colab GPU render + 04:30 IST schedule):
  python3 tools/build_margazhi_30day_pipeline.py --days 1 --stage all
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from PIL import Image
from scipy.ndimage import gaussian_filter1d

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from gkd_logo_intro import prepend_random_logo_intro, shift_youtube_description_chapters

REPO_ROOT = Path(os.environ.get("GKD_REPO_ROOT") or Path(__file__).resolve().parent.parent)
SUITE_DIR = REPO_ROOT / "production" / "margazhi_30days_2026"
CALENDAR_JSON = SUITE_DIR / "margazhi_30day_master_calendar.json"
REGISTRY_JSON = REPO_ROOT / "production" / "margazhi_2026_published_registry.json"
STUDIO_REPO = Path(os.environ.get("TAMIL_LYRIC_STUDIO_DIR") or (REPO_ROOT.parent / "tamil-lyric-studio"))
STUDIO_PUB = STUDIO_REPO / "public"

COLAB_BIN = Path(
    os.environ.get("COLAB_CLI_BIN")
    or shutil.which("colab")
    or "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
)
COLAB_AUTH_MODE = os.environ.get("COLAB_CLI_AUTH", "").strip()  # e.g. "adc" on GitHub Actions


def colab_cmd(*subargs: str) -> list[str]:
    base = [str(COLAB_BIN)]
    if COLAB_AUTH_MODE:
        base.extend(["--auth", COLAB_AUTH_MODE])
    base.extend(subargs)
    return base


PROTECTED_COLAB_SESSIONS = {
    "4cd4a0",
    "cnbc85",
    "cnbcnvenc",
    "cnbcbatch1",
    "cnbcbatch2",
    "gkdexec1",
    "gkdexec2",
    "tdlw1",
    "tdlw2",
    "tdlw3",
    "infpb01",
    "infpb02",
}

STEMS_DIR = Path(
    os.environ.get("GKD_STEMS_DIR")
    or "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life"
)
INTRO_WAV = STEMS_DIR / "Intro.wav"
INTERLUDE_WAV = STEMS_DIR / "Interlude.wav"
BACKGROUND_WAV = STEMS_DIR / "Background.wav"
OUTRO_WAV = STEMS_DIR / "Outro.wav"

SHISHYANTM_VOICE_ID = "4Ti6ecav4G1JU5JkCUn5"
FALLBACK_GKD_VOICE_ID = "Mu63hpI1uigjGMdYVTDr"
ELEVEN_MODEL_ID = "eleven_v4"
ELEVEN_SPEED = 0.91  # +8% faster than legacy 0.84x
BG_DUCK_DB = -26.0
BG_DUCK_LINEAR = round(10.0 ** (BG_DUCK_DB / 20.0), 5)  # 0.05012 (-26.0 dB)

EXPECTED_CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"  # @guru-kula-desam
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
TOKEN_CANDIDATES = [
    REPO_ROOT / "data" / "credentials" / "token_gkd_839236964216.json",
    REPO_ROOT / "data" / "credentials" / "token_472322435541.json",
    REPO_ROOT / "data" / "credentials" / "token_gkd_942198183044.json",
]
LOCAL_THUMB_DIR = Path(
    os.environ.get("GKD_LOCAL_THUMB_DIR")
    or "/home/shishyan/GuruKulaDesam_Local/thumbnails/@guru-kula-desam"
)
GDRIVE_MARGAZHI_ROOT = "gdrive:GuruKulaDesam/Margazhi_2026_30Days"
GDRIVE_THUMB_BACKUP = "gdrive:GuruKulaDesam/Assets/Thumbnails/@guru-kula-desam"
GDRIVE_STUDIO_BASE_TAR = f"{GDRIVE_MARGAZHI_ROOT}/studio_base/tamil_lyric_studio_base.tar.gz"
GDRIVE_STEMS_DIR = "gdrive:GuruKulaDesam/Assets/tamil-daily-life"

FORBIDDEN_CTA_TOKENS = (
    "சப்ஸ்கிரைப்",
    "subscribe",
    "பகிரு",
    "share",
    "லைக்",
    "like",
    "பெல்",
    "bell",
    "கமெண்ட்",
    "comment",
    "follow",
    "அடுத்த எபிசோட்",
    "அடுத்த காணொளி",
)

FORBIDDEN_TIMING_TOKENS = (
    "ராகு காலம்",
    "எமகண்டம்",
    "குளிகை",
    "நல்ல நேரம்",
    "கௌரி நல்ல நேரம்",
    "rahu kalam",
    "yamagandam",
    "kuligai",
)

BANNED_PROMPT_TOKENS = ("24k", "16:9", "completely blank")

REMOTE_COLAB_SETUP_PY = """
import subprocess, sys

def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

print("=== [1] Installing Mandatory Tamil System Fonts (isolated apt call) ===")
run("apt-get update -qq")
r_fonts = run("DEBIAN_FRONTEND=noninteractive apt-get install -y -qq fonts-noto-core fonts-taml fonts-indic fonts-deva fonts-noto-cjk fonts-noto-hinted")
print(r_fonts.stdout[-300:], r_fonts.stderr[-300:])
run("fc-cache -f -v")

fl = run("fc-list :lang=ta family").stdout.strip()
print("Tamil font families:", fl[:500] or "<NONE>")
if "tamil" not in fl.lower():
    print("FATAL: no Tamil font installed on Colab VM!")
    sys.exit(1)

print("=== [2] Installing Headless Chromium OS Libraries (separate apt call) ===")
libs = "libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libpangocairo-1.0-0 libxshmfence1"
run("DEBIAN_FRONTEND=noninteractive apt-get install -y -qq " + libs)
if run("DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libasound2t64").returncode != 0:
    run("DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libasound2")

print("COLAB_TAMIL_ENV_READY_OK")
"""


def load_env_map() -> dict[str, str]:
    out: dict[str, str] = {}
    env_p = Path("/home/shishyan/GuruKulaDesam_Local/.env")
    if env_p.exists():
        for ln in env_p.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def assert_day_invariants(day_entry: dict) -> None:
    dnum = day_entry["day_number"]
    blob = json.dumps(day_entry, ensure_ascii=False).lower()
    for kw in FORBIDDEN_CTA_TOKENS:
        pat = r"(?:^|[\s.,!?;:\"'•—|#(\[])" + re.escape(kw.lower())
        if re.search(pat, blob):
            raise AssertionError(f"[Day {dnum:02d}] Zero-CTA violation: found {kw!r}")
    for tk in FORBIDDEN_TIMING_TOKENS:
        if tk.lower() in blob:
            raise AssertionError(f"[Day {dnum:02d}] Zero-Bad-Time violation: found {tk!r}")

    vspec = day_entry["voice_and_audio_spec"]
    assert vspec["model_id"] == "eleven_v4", f"Expected eleven_v4, got {vspec['model_id']}"
    assert any(math.isclose(float(vspec["speed"]), s, abs_tol=1e-2) for s in (0.84, 0.91)), f"Expected 0.91 (or legacy 0.84) speed, got {vspec['speed']}"
    assert math.isclose(float(vspec["background_duck_db"]), -26.0, abs_tol=1e-2)

    for p_txt in (
        day_entry["thiruppavai"]["visual_prompt_nanopro"],
        day_entry["shaiva_hymn"]["visual_prompt_nanopro"],
        day_entry["thumbnail_v2_spec"]["prompt"],
    ):
        low = p_txt.lower()
        for bp in BANNED_PROMPT_TOKENS:
            if bp in low:
                raise AssertionError(f"[Day {dnum:02d}] Banned prompt token {bp!r} found in prompt!")

    yt = day_entry["youtube_metadata"]
    assert yt["publishAt"].endswith("T23:00:00Z"), f"Expected 23:00:00Z (= 04:30 AM IST), got {yt['publishAt']}"
    assert yt["publishAt_ist"].endswith("T04:30:00+05:30"), f"Expected 04:30:00+05:30, got {yt['publishAt_ist']}"
    assert 0 < len(yt["title"]) <= 98, f"YouTube title length invalid: {len(yt['title'])}"


def dur_of(path: Path) -> float:
    return float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            text=True,
        ).strip()
    )


def sanitize_tts_text(t: str) -> str:
    t = re.sub(r"\s*[—–]\s*", ", ", t)
    t = re.sub(r"\s+-\s+", ", ", t)
    t = re.sub(r"(?<=\S)-(?=\S)", " ", t)
    t = re.sub(r"\s*[:;]\s*", ", ", t)
    t = re.sub(r"\s*[()\[\]]\s*", ", ", t)
    return re.sub(r",\s*(?=[,.!?])", "", t).strip()


class ElevenLabsQuotaExhaustedError(RuntimeError):
    """Raised when both primary and fallback ElevenLabs eleven_v4 profiles lack character quota."""


def check_elevenlabs_available_chars() -> tuple[int, list[dict]]:
    """Query ElevenLabs /v1/user/subscription across configured profiles and return total available chars."""
    env_map = load_env_map()
    primary_key = os.environ.get("ELEVENLABS_API_KEY") or env_map.get("ELEVENLABS_API_KEY", "")
    fallback_key = os.environ.get("ELEVENLABS_FALLBACK_API_KEY") or env_map.get("ELEVENLABS_FALLBACK_API_KEY", "")
    total_avail = 0
    details: list[dict] = []
    for label, k in (("ShishyanTM", primary_key), ("GuruKulaDesam", fallback_key)):
        if not k:
            continue
        try:
            req = urllib.request.Request(
                "https://api.elevenlabs.io/v1/user/subscription",
                headers={"xi-api-key": k},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                sub = json.loads(resp.read().decode("utf-8"))
            used = int(sub.get("character_count", 0))
            lim = int(sub.get("character_limit", 0))
            can_ext = bool(sub.get("can_extend_character_limit", False))
            rem = 1_000_000 if can_ext else max(0, lim - used)
            total_avail += rem
            details.append(
                {
                    "voice": label,
                    "used": used,
                    "limit": lim,
                    "remaining": max(0, lim - used),
                    "usage_based_billing": can_ext,
                    "reset_unix": sub.get("next_character_count_reset_unix"),
                }
            )
        except Exception as exc:
            details.append({"voice": label, "error": str(exc)})
    return total_avail, details


def synthesize_eleven_v4_84(text: str, out_wav: Path) -> None:
    """Synthesize Tamil speech strictly with model_id='eleven_v4' & speed=0.91 (+8% over 0.84x) + rubberband 0.91x formant-preserved mastering."""
    env_map = load_env_map()
    primary_key = os.environ.get("ELEVENLABS_API_KEY") or env_map.get("ELEVENLABS_API_KEY", "")
    fallback_key = os.environ.get("ELEVENLABS_FALLBACK_API_KEY") or env_map.get("ELEVENLABS_FALLBACK_API_KEY", "")
    fallback_vid = os.environ.get("ELEVENLABS_FALLBACK_VOICE_ID") or env_map.get(
        "ELEVENLABS_FALLBACK_VOICE_ID", FALLBACK_GKD_VOICE_ID
    )
    if not primary_key and not fallback_key:
        raise RuntimeError("Missing ELEVENLABS_API_KEY in environment and /home/shishyan/GuruKulaDesam_Local/.env")

    clean_txt = sanitize_tts_text(text)
    payload = json.dumps(
        {
            "text": clean_txt,
            "model_id": ELEVEN_MODEL_ID,  # STRICTLY eleven_v4
            "voice_settings": {
                "stability": 0.52,
                "similarity_boost": 0.86,
                "style": 0.20,
                "speed": ELEVEN_SPEED,  # 0.91
                "use_speaker_boost": True,
            },
        },
        ensure_ascii=False,
    ).encode("utf-8")

    profiles: list[tuple[str, str, str]] = []
    if primary_key:
        profiles.append((primary_key, SHISHYANTM_VOICE_ID, "ShishyanTM"))
    if fallback_key:
        profiles.append((fallback_key, fallback_vid, "GuruKulaDesam"))

    raw_mp3 = out_wav.with_suffix(".raw.mp3")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    synthed = False
    saw_quota_err = False

    for api_key, voice_id, voice_label in profiles:
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_192",
            data=payload,
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            method="POST",
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw_mp3.write_bytes(resp.read())
                synthed = True
                print(f"  [TTS] Synthesized via {voice_label} ({ELEVEN_MODEL_ID} @ {ELEVEN_SPEED}x) -> {out_wav.name}")
                break
            except urllib.error.HTTPError as he:
                body = he.read().decode("utf-8", errors="ignore").lower()
                if any(k in body for k in ("quota", "credit", "limit", "insufficient")) or he.code in (401, 402, 429):
                    saw_quota_err = True
                    print(f"  [TTS] {voice_label} quota/rate status HTTP {he.code}; rotating to fallback if available...")
                    break
                if attempt == 2:
                    raise
                time.sleep(3)
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(3)
        if synthed:
            break

    if not synthed:
        if saw_quota_err:
            raise ElevenLabsQuotaExhaustedError(
                "ElevenLabs eleven_v4 quota currently exhausted across ShishyanTM and GuruKulaDesam; waiting for reset/top-up."
            )
        raise RuntimeError("ElevenLabs eleven_v4 synthesis failed across primary and fallback voices.")

    # Enforce exact 91% vocal cadence (+8% over legacy 84%) + broadcast presence EQ
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_mp3),
            "-af",
            (
                f"rubberband=tempo={ELEVEN_SPEED}:formant=preserved,"
                "highpass=f=85,equalizer=f=240:t=q:w=1.2:g=-2.2,"
                "equalizer=f=2800:t=q:w=1.1:g=2.5,equalizer=f=4200:t=q:w=1.0:g=3.6,"
                "treble=g=2.5:f=7200,acompressor=threshold=-21dB:ratio=3.0:attack=6:release=110:makeup=4.2dB,"
                "aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=8"
            ),
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    raw_mp3.unlink(missing_ok=True)


def split_clauses_two_lines(sentence: str) -> tuple[str, str]:
    words = sentence.strip().split()
    if len(words) <= 5:
        return sentence.strip(), ""
    mid = len(words) // 2
    best_i = mid
    for delta in range(0, max(3, len(words) // 3)):
        for cand in (mid - delta, mid + delta):
            if 2 <= cand < len(words) - 1 and words[cand - 1].endswith((",", ";", "—")):
                best_i = cand
                break
        else:
            continue
        break
    return " ".join(words[:best_i]), " ".join(words[best_i:])


def map_captions_to_stem(stem_wav: Path, master_offset: float, text_block: str, badge: str) -> list[dict]:
    with wave.open(str(stem_wav), "rb") as w:
        sr = w.getframerate()
        nch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32).reshape(-1, nch).mean(axis=1) / 32768.0
    dur = len(x) / sr
    hop, win = int(0.02 * sr), int(0.06 * sr)
    rms = np.array([np.sqrt(np.mean(x[i : i + win] ** 2)) for i in range(0, max(1, len(x) - win), hop)])

    raw_sents = [s.strip() for s in re.split(r"(?<=[.!?,])\s+|\n+", text_block.strip()) if s.strip()]
    sents: list[str] = []
    idx = 0
    while idx < len(raw_sents):
        if len(raw_sents[idx]) < 20 and idx + 1 < len(raw_sents):
            sents.append(raw_sents[idx] + " " + raw_sents[idx + 1])
            idx += 2
        else:
            sents.append(raw_sents[idx])
            idx += 1

    total_chars = max(1, sum(len(s) for s in sents))
    boundaries = [0.08]
    cum = 0
    for s in sents[:-1]:
        cum += len(s)
        est_t = (cum / total_chars) * dur
        lo = max(boundaries[-1] + 1.0, est_t - 1.2)
        hi = min(dur - 1.0, est_t + 1.2)
        if hi > lo:
            i_lo, i_hi = int(lo / 0.02), min(len(rms), int(hi / 0.02))
            best_t = (i_lo + int(np.argmin(rms[i_lo:i_hi]))) * 0.02 if i_hi > i_lo else est_t
        else:
            best_t = est_t
        boundaries.append(round(best_t, 2))
    boundaries.append(round(max(boundaries[-1] + 0.5, dur - 0.08), 2))

    out_caps = []
    for i, s in enumerate(sents):
        l1, l2 = split_clauses_two_lines(s)
        out_caps.append(
            {
                "startSec": round(master_offset + boundaries[i], 2),
                "endSec": round(master_offset + boundaries[i + 1] - 0.05, 2),
                "badge": badge,
                "isDialogue": False,
                "line1": l1,
                "line2": l2,
            }
        )
    return out_caps


def extract_rta_spectrum_bin(wav_path: Path, out_bin: Path) -> int:
    FPS, N_BINS, WAVE_PTS, VOC_WAVE_PTS = 30, 64, 96, 16
    data, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    mono = librosa.resample(data.mean(axis=1), orig_sr=sr, target_sr=22050)
    n_frames = int(np.floor(len(mono) / 22050 * FPS))
    hop = int(round(22050 / FPS))

    inst_mel = librosa.feature.melspectrogram(
        y=mono, sr=22050, n_fft=2048, hop_length=hop, n_mels=N_BINS, fmin=28, fmax=11000, power=1.5
    )
    voc_mel = librosa.feature.melspectrogram(
        y=mono, sr=22050, n_fft=2048, hop_length=hop, n_mels=N_BINS, fmin=120, fmax=8500, power=1.5
    )
    inst_norm = np.clip((librosa.power_to_db(inst_mel, ref=np.max, top_db=65.0)[:, :n_frames] + 65.0) / 65.0, 0, 1)
    voc_norm = np.clip((librosa.power_to_db(voc_mel, ref=np.max, top_db=60.0)[:, :n_frames] + 60.0) / 60.0, 0, 1)
    inst_uint8 = (gaussian_filter1d(inst_norm, sigma=0.65, axis=1) * 255.0).astype(np.uint8)
    voc_uint8 = (gaussian_filter1d(voc_norm, sigma=0.65, axis=1) * 255.0).astype(np.uint8)

    out_bin.parent.mkdir(parents=True, exist_ok=True)
    with open(out_bin, "wb") as bf:
        bf.write(struct.pack("<4sIII", b"SPEC", n_frames, N_BINS, WAVE_PTS))
        for f in range(n_frames):
            s_start, s_end = f * hop, min(len(mono), (f + 1) * hop)
            frame_mix = mono[s_start:s_end]
            if len(frame_mix) > 0:
                mix_wave = (
                    np.clip(
                        np.interp(np.linspace(0, len(frame_mix) - 1, WAVE_PTS), np.arange(len(frame_mix)), frame_mix)
                        * 1.45,
                        -1,
                        1,
                    )
                    * 127
                ).astype(np.int8)
                voc_wave = (
                    np.clip(
                        np.interp(
                            np.linspace(0, len(frame_mix) - 1, VOC_WAVE_PTS), np.arange(len(frame_mix)), frame_mix
                        )
                        * 1.55,
                        -1,
                        1,
                    )
                    * 127
                ).astype(np.int8)
            else:
                mix_wave = np.zeros(WAVE_PTS, dtype=np.int8)
                voc_wave = np.zeros(VOC_WAVE_PTS, dtype=np.int8)
            bass = int(np.clip(inst_norm[:8, f].mean() * 1.25, 0, 1) * 255)
            voc_env = int(np.clip(voc_norm[8:36, f].mean() * 1.35, 0, 1) * 255)
            high = int(np.clip(inst_norm[40:, f].mean() * 1.2, 0, 1) * 255)
            beat = int(np.clip(bass * 0.65 + high * 0.35, 0, 255))
            bf.write(inst_uint8[:, f].tobytes())
            bf.write(voc_uint8[:, f].tobytes())
            bf.write(mix_wave.tobytes())
            bf.write(voc_wave.tobytes())
            bf.write(struct.pack("<BBBB", beat, bass, voc_env, high))
    return n_frames


def ensure_studio_stems_present() -> None:
    """Ensure 4 studio music stems exist locally, pulling from Google Drive if on a cloud runner."""
    missing = [p for p in (INTRO_WAV, INTERLUDE_WAV, BACKGROUND_WAV, OUTRO_WAV) if not p.exists()]
    if not missing:
        return
    STEMS_DIR.mkdir(parents=True, exist_ok=True)
    for stem_p in missing:
        print(f"  ☁️ Pulling studio stem {stem_p.name} from {GDRIVE_STEMS_DIR}...")
        subprocess.run(["rclone", "copy", f"{GDRIVE_STEMS_DIR}/{stem_p.name}", str(STEMS_DIR)], check=True)
        if not stem_p.exists():
            raise FileNotFoundError(f"Required studio music stem missing even after Drive pull: {stem_p}")


def ensure_day_gdrive_visuals_pulled(day_entry: dict, drive_files: set[str] | None = None) -> tuple[Path, Path]:
    """Pull pre-generated v2 poster and 12 sacred dawn keyframes from Google Drive when running in CI."""
    dnum = day_entry["day_number"]
    poster_id = day_entry["thumbnail_v2_spec"]["poster_id"]
    posters_dir = SUITE_DIR / "thumbnails_v2"
    posters_dir.mkdir(parents=True, exist_ok=True)
    poster_jpg = posters_dir / f"{poster_id}.jpg"
    if not poster_jpg.exists() or poster_jpg.stat().st_size < 40_000:
        print(f"  ☁️ Pulling pre-generated v2 poster {poster_jpg.name} from Google Drive...")
        subprocess.run(
            ["rclone", "copy", f"{GDRIVE_MARGAZHI_ROOT}/thumbnails_v2/{poster_jpg.name}", str(posters_dir)],
            check=False,
        )

    shots_dir = STUDIO_PUB / f"margazhi_day{dnum:02d}"
    shots_dir.mkdir(parents=True, exist_ok=True)
    backup_dir = SUITE_DIR / "sacred_dawn_visuals" / f"day_{dnum:02d}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    existing_shots = [p for p in shots_dir.glob("shot_*.jpg") if p.stat().st_size >= 40_000]
    if len(existing_shots) < 12:
        existing_bkp = [p for p in backup_dir.glob("shot_*.jpg") if p.stat().st_size >= 40_000]
        if len(existing_bkp) < 12:
            print(f"  ☁️ Pulling 12 Sacred Dawn keyframes for Day {dnum:02d} from Google Drive...")
            subprocess.run(
                ["rclone", "copy", f"{GDRIVE_MARGAZHI_ROOT}/sacred_dawn_visuals/day_{dnum:02d}", str(backup_dir)],
                check=False,
            )
        for s_i in range(1, 13):
            bp = backup_dir / f"shot_{s_i:02d}.jpg"
            sp = shots_dir / f"shot_{s_i:02d}.jpg"
            if bp.exists() and (not sp.exists() or sp.stat().st_size < 40_000):
                shutil.copy2(bp, sp)

    # Also pull any cached vocal stems (e.g. Day 01 s1_thiruppavai_pasuram.wav) from Drive if present
    day_rel = f"day_{dnum:02d}_{day_entry['date_iso']}"
    day_dir = SUITE_DIR / day_rel
    work_dir = day_dir / "audio_work"
    if (not work_dir.exists() or not any(work_dir.glob("s*.wav"))) and (
        drive_files is None or f"{day_rel}/audio_work" in drive_files
    ):
        subprocess.run(
            ["rclone", "copy", f"{GDRIVE_MARGAZHI_ROOT}/{day_rel}/audio_work", str(work_dir)],
            check=False,
        )
    return poster_jpg, shots_dir


def load_published_registry() -> dict:
    if REGISTRY_JSON.exists():
        try:
            return json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"series": "Margazhi_2026_30Days", "channel_id": EXPECTED_CHANNEL_ID, "scheduled_days": {}}


def save_published_registry(reg: dict) -> None:
    REGISTRY_JSON.parent.mkdir(parents=True, exist_ok=True)
    reg["updated_at_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    REGISTRY_JSON.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")


def build_day_audio_and_timeline(day_entry: dict) -> Path:
    """Synthesize 4 vocal stems (eleven_v4 @ 0.84x) + mix Intro/Interlude/Background(-26dB)/Outro + RTA spectrum."""
    dnum = day_entry["day_number"]
    day_dir = SUITE_DIR / f"day_{dnum:02d}_{day_entry['date_iso']}"
    day_dir.mkdir(parents=True, exist_ok=True)
    work = day_dir / "audio_work"
    work.mkdir(parents=True, exist_ok=True)

    ensure_studio_stems_present()

    secs = day_entry["narration_script_sections"]
    sh_work = day_entry["shaiva_hymn"]["work_ta"]
    section_defs = [
        ("s1_thiruppavai_pasuram.wav", secs["section_1_greeting_and_thiruppavai_pasuram"], f"திருப்பாவை பாசுரம் {dnum}"),
        ("s2_thiruppavai_meaning.wav", secs["section_2_thiruppavai_meaning"], "திருப்பாவை விளக்கம்"),
        ("s3_shaiva_pasuram.wav", secs["section_3_shaiva_pasuram"], f"{sh_work} பாராயணம்"),
        ("s4_shaiva_meaning.wav", secs["section_4_shaiva_meaning_and_benediction"], f"{sh_work} விளக்கம் & ஆசி"),
    ]

    cue_intro = work / "cue_intro.wav"
    cue_inter = work / "cue_interlude.wav"
    cue_outro = work / "cue_outro.wav"
    bg_norm = work / "bg_norm.wav"

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(INTRO_WAV),
            "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:6.2,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.4,afade=t=out:st=4.6:d=1.6,loudnorm=I=-20:TP=-2.5:LRA=9",
            "-c:a", "pcm_s16le", str(cue_intro),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(INTERLUDE_WAV),
            "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:5.4,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.5,afade=t=out:st=3.9:d=1.5,loudnorm=I=-21:TP=-2.5:LRA=9",
            "-c:a", "pcm_s16le", str(cue_inter),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(OUTRO_WAV),
            "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=90.0:104.0,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.2,afade=t=out:st=10.2:d=3.8,loudnorm=I=-19:TP=-2.0:LRA=9",
            "-c:a", "pcm_s16le", str(cue_outro),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(BACKGROUND_WAV),
            "-af", "aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-2.0:LRA=9",
            "-c:a", "pcm_s16le", str(bg_norm),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )

    vo_paths: list[Path] = []
    bedded_paths: list[Path] = []
    bg_offsets = [0.0, 10.0, 20.0, 30.0]

    for idx, (fname, txt, _) in enumerate(section_defs):
        vp = work / fname
        if not vp.exists():
            synthesize_eleven_v4_84(txt, vp)
        vdur = dur_of(vp)
        vo_paths.append(vp)

        # Mix Background.wav strictly ducked at -26 dB (volume=-26dB) behind speech
        bedded = work / f"bedded_{idx+1}.wav"
        off = bg_offsets[idx]
        fc = (
            f"[0:a]apad=pad_dur=0.25,atrim=0:{vdur+0.25:.3f},asetpts=PTS-STARTPTS[v];"
            f"[1:a]aloop=loop=-1:size=2e+09,atrim={off}:{off+vdur+0.25:.3f},asetpts=PTS-STARTPTS,"
            f"volume={BG_DUCK_LINEAR},afade=t=in:st=0:d=0.4,afade=t=out:st={max(0.1, vdur-0.2):.3f}:d=0.45[b];"
            f"[v][b]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(vp), "-i", str(bg_norm),
                "-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(bedded),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        bedded_paths.append(bedded)

    # Sequence: Intro -> S1 (Thiruppavai) -> Interlude -> S2 (Meaning) -> Interlude -> S3 (Shaiva) -> Interlude -> S4 (Meaning) -> Outro
    sequence = [
        (cue_intro, 0.90),
        (bedded_paths[0], 0.45),
        (cue_inter, 0.45),
        (bedded_paths[1], 0.45),
        (cue_inter, 0.45),
        (bedded_paths[2], 0.45),
        (cue_inter, 0.45),
        (bedded_paths[3], 1.10),
        (cue_outro, 0.0),
    ]

    cur_t = 0.0
    sec_starts: list[float] = []
    for seq_i, (p, xf) in enumerate(sequence):
        if seq_i in (1, 3, 5, 7):
            sec_starts.append(cur_t)
        cur_t += dur_of(p) - xf

    inputs: list[str] = []
    for p, _ in sequence:
        inputs.extend(["-i", str(p)])
    fc_chain: list[str] = []
    prev = "[0:a]"
    for i in range(1, len(sequence)):
        xf_dur = sequence[i - 1][1]
        out_lbl = f"[m{i}]" if i < len(sequence) - 1 else "[pre_master]"
        fc_chain.append(f"{prev}[{i}:a]acrossfade=d={xf_dur}:c1=tri:c2=tri{out_lbl};")
        prev = out_lbl
    fc_chain.append("[pre_master]loudnorm=I=-14:TP=-1.5:LRA=9[out]")

    master_wav = day_dir / f"Margazhi_Day{dnum:02d}_{day_entry['date_iso']}_Master.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", *inputs, "-filter_complex", "".join(fc_chain),
            "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(master_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    total_dur = dur_of(master_wav)

    audio_rel = f"audio/margazhi_2026_day{dnum:02d}.opus"
    spec_rel = f"margazhi_2026_day{dnum:02d}_spectrum.bin"
    shots_folder = f"margazhi_day{dnum:02d}"

    opus_dst = STUDIO_PUB / audio_rel
    opus_dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(master_wav), "-c:a", "libopus", "-b:a", "192k", str(opus_dst)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    n_frames = extract_rta_spectrum_bin(master_wav, STUDIO_PUB / spec_rel)

    captions: list[dict] = [
        {
            "startSec": 0.4,
            "endSec": round(sec_starts[0] - 0.15, 2),
            "badge": "மார்கழி பிரம்ம முகூர்த்த தரிசனம்",
            "isDialogue": False,
            "line1": f"மார்கழி நாள் {dnum} • {day_entry['panchangam_header']['weekday_ta']}",
            "line2": f"திருப்பாவை: {day_entry['thiruppavai']['title_short_ta']}",
        }
    ]
    for idx, (_, txt, badge) in enumerate(section_defs):
        captions.extend(map_captions_to_stem(vo_paths[idx], sec_starts[idx], txt, badge))

    # Calm opening first 24s (2 calm shots >= 12s each) + smooth 12-shot sacred dawn progression
    n_shots = 12
    shots = []
    for s_i in range(n_shots):
        s0 = round((s_i / n_shots) * total_dur, 2)
        s1 = round(((s_i + 1) / n_shots) * total_dur, 2)
        shots.append({"shotNum": s_i + 1, "startSec": s0, "endSec": s1, "camPreset": (s_i * 3) % 8})

    timeline_path = day_dir / "episode_timeline.json"
    timeline_path.write_text(
        json.dumps(
            {
                "day_number": dnum,
                "date_iso": day_entry["date_iso"],
                "titlePillText": day_entry["top_notch_pill_title"],
                "durationSec": round(total_dur, 2),
                "durationInFrames": n_frames,
                "audioFile": audio_rel,
                "spectrumFile": spec_rel,
                "shotsFolder": shots_folder,
                "shots": shots,
                "captions": captions,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"✅ [Audio+RTA Day {dnum:02d}] {master_wav.name} ({total_dur:.2f}s, {n_frames} frames)")
    return timeline_path


GFLOW_PROFILE_PROJECTS = [
    ("nagaraj97", "7a6158ed-3218-4c85-bb44-feff21c20786"),
    ("sashanaga", "c9303c18-1114-4753-a0a5-f5d2f5171fa0"),
    ("nagaraj957", "030b1273-4e6e-43bb-9336-f2aa5b349891"),
    ("gurukuladesam", "50e114a5-bd8c-4ebd-83d2-b4b636df33be"),
]
GFLOW_PROFILE_MAP = dict(GFLOW_PROFILE_PROJECTS)


def has_grid_collage_seam(jpg_path: Path) -> bool:
    """Detect accidental 2x2 or 3x3 divider-seam collages along midlines."""
    try:
        arr = np.asarray(Image.open(jpg_path).convert("L"), dtype=np.float32)
        h, w = arr.shape
        # Check sharp constant white/black divider band right along exact center X or Y
        cx_strip = arr[:, w // 2 - 2 : w // 2 + 3]
        cy_strip = arr[h // 2 - 2 : h // 2 + 3, :]
        if (cx_strip.std() < 4.5 and (cx_strip.mean() > 242 or cx_strip.mean() < 14)):
            return True
        if (cy_strip.std() < 4.5 and (cy_strip.mean() > 242 or cy_strip.mean() < 14)):
            return True
    except Exception:
        pass
    return False


def run_gflow_headless_nanopro(
    prompt: str, out_jpg: Path, max_attempts: int = 4, dedicated_profile: str = ""
) -> Path:
    """Run gflow-headless image t2i strictly with --model nano-pro --aspect 16:9 --out-file."""
    for bp in BANNED_PROMPT_TOKENS:
        assert bp not in prompt.lower(), f"Banned token {bp!r} found in gflow prompt!"

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["GFLOW_CLI_UPDATE_CHECK"] = "0"
    env["GFLOW_CLI_LEASE_WAIT_SECONDS"] = "180"

    pinned = (dedicated_profile or os.environ.get("GFLOW_DEDICATED_PROFILE", "")).strip()
    if pinned:
        assert pinned in GFLOW_PROFILE_MAP, f"Unknown gflow profile {pinned!r}; valid: {list(GFLOW_PROFILE_MAP)}"
        pool = [(pinned, GFLOW_PROFILE_MAP[pinned])]
    else:
        pool = GFLOW_PROFILE_PROJECTS

    for attempt in range(1, max_attempts + 1):
        prof, proj_id = pool[(attempt - 1) % len(pool)]
        cmd = [
            "gflow-headless",
            "image",
            "t2i",
            prompt,
            "--profile",
            prof,
            "--project",
            proj_id,
            "--aspect",
            "16:9",
            "--model",
            "nano-pro",
            "--out-file",
            str(out_jpg),
        ]
        print(f"  [gflow-headless nano-pro] Attempt {attempt}/{max_attempts} ({prof}/{proj_id[:8]}) -> {out_jpg.name}")
        res = subprocess.run(cmd, env=env, capture_output=True, text=True)
        alt_png = out_jpg.with_suffix(".png")
        if res.returncode == 0 and not out_jpg.exists() and alt_png.exists() and alt_png.stat().st_size > 40_000:
            im = Image.open(alt_png).convert("RGB")
            im.save(out_jpg, "JPEG", quality=92, optimize=True)
            alt_png.unlink(missing_ok=True)
        if res.returncode == 0 and out_jpg.exists() and out_jpg.stat().st_size > 40_000:
            if out_jpg.stat().st_size > 1_950_000:
                im = Image.open(out_jpg).convert("RGB")
                im.save(out_jpg, "JPEG", quality=88, optimize=True)
            print(f"  ✅ Saved {out_jpg} ({out_jpg.stat().st_size:,} B)")
            return out_jpg
        err_tail = (res.stdout + "\n" + res.stderr)[-350:]
        print(f"  ⚠️ gflow-headless rc={res.returncode}: {err_tail.strip()}; retrying cleanly after 15s...")
        time.sleep(15)

    raise RuntimeError(f"gflow-headless nano-pro failed after {max_attempts} attempts for {out_jpg}")


def generate_day_poster_v2(day_entry: dict, force: bool = False, dedicated_profile: str = "") -> Path:
    dnum = day_entry["day_number"]
    poster_spec = day_entry["thumbnail_v2_spec"]
    posters_dir = SUITE_DIR / "thumbnails_v2"
    posters_dir.mkdir(parents=True, exist_ok=True)
    out_jpg = posters_dir / f"{poster_spec['poster_id']}.jpg"

    if out_jpg.exists() and out_jpg.stat().st_size > 50_000 and not force:
        print(f"  [Poster Day {dnum:02d}] Existing verified v2 poster: {out_jpg}")
    else:
        run_gflow_headless_nanopro(poster_spec["prompt"], out_jpg, dedicated_profile=dedicated_profile)

    assert out_jpg.stat().st_size < 2_000_000, f"Thumbnail exceeds 2MB cap: {out_jpg.stat().st_size}"
    LOCAL_THUMB_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_jpg, LOCAL_THUMB_DIR / out_jpg.name)
    return out_jpg


def build_day_visuals_contact_sheet(dnum: int, shots_dir: Path) -> Path:
    from PIL import ImageDraw

    qa_dir = SUITE_DIR / "qa_contact_sheets"
    qa_dir.mkdir(parents=True, exist_ok=True)
    tw, th = 420, 236
    cols, rows = 3, 4
    canvas = Image.new("RGB", (cols * tw, rows * th), (15, 15, 20))
    draw = ImageDraw.Draw(canvas)
    for idx in range(1, 13):
        p = shots_dir / f"shot_{idx:02d}.jpg"
        im = Image.open(p).convert("RGB").resize((tw - 4, th - 4), Image.Resampling.LANCZOS)
        r_i, c_i = divmod(idx - 1, cols)
        x0, y0 = c_i * tw + 2, r_i * th + 2
        canvas.paste(im, (x0, y0))
        draw.rectangle([x0 + 6, y0 + 6, x0 + 128, y0 + 28], fill=(0, 0, 0))
        draw.text((x0 + 12, y0 + 10), f"D{dnum:02d} S{idx:02d}", fill=(255, 215, 0))
    out_qa = qa_dir / f"day_{dnum:02d}_dawn_visuals_qa.jpg"
    canvas.save(out_qa, "JPEG", quality=88, optimize=True)
    return out_qa


def generate_day_sacred_visuals(day_entry: dict, dedicated_profile: str = "") -> Path:
    """Generate 12 unique sacred dawn keyframes via gflow-headless nano-pro, backup & write 3x4 QA sheet."""
    dnum = day_entry["day_number"]
    shots_dir = STUDIO_PUB / f"margazhi_day{dnum:02d}"
    shots_dir.mkdir(parents=True, exist_ok=True)
    backup_dir = SUITE_DIR / "sacred_dawn_visuals" / f"day_{dnum:02d}"
    backup_dir.mkdir(parents=True, exist_ok=True)

    tp_base = day_entry["thiruppavai"]["visual_prompt_nanopro"]
    sh_base = day_entry["shaiva_hymn"]["visual_prompt_nanopro"]

    variations = [
        f"{tp_base} Single unified widescreen photograph, calm wide establishing sunrise view, soft golden mist, zero text, zero UI.",
        f"{tp_base} Single unified widescreen photograph, close sacred sanctum brass kuthuvilakku oil lamps and fresh tulsi garlands, zero text.",
        f"{tp_base} Single unified widescreen photograph, devoted Vaishnava maidens walking by lotus-filled temple tank at Brahma-Muhurtham, zero text.",
        f"{tp_base} Single unified widescreen photograph, golden temple gopuram reflected in tranquil dawn waters with blooming pink lotuses, zero text.",
        f"{tp_base} Single unified widescreen photograph, ornate Chola granite mandapam pillars bathed in warm amber morning sunbeams, zero text.",
        f"{tp_base} Single unified widescreen photograph, sacred white Valampuri conch and Sudarshana floral offerings on polished bronze plate, zero text.",
        f"{sh_base} Single unified widescreen photograph, wide majestic dawn panorama through silver mist, zero text, zero UI.",
        f"{sh_base} Single unified widescreen photograph, sanctum camphor harathi illuminating sacred vilva and konrai flower garlands, zero text.",
        f"{sh_base} Single unified widescreen photograph, devotees with sacred vibhuti and rudraksha offering morning prayers beside brass lamps, zero text.",
        f"{sh_base} Single unified widescreen photograph, crystal temple pond Brahma Theertham with red lotuses and golden sunrise reflection, zero text.",
        f"{sh_base} Single unified widescreen photograph, towering white temple Rajagopuram glowing under warm golden-rose morning sky, zero text.",
        f"{sh_base} Single unified widescreen photograph, serene benediction vista uniting Srivilliputhur and Arunachala sacred lamp-lit courtyards, zero text.",
    ]

    for i, prompt in enumerate(variations, 1):
        dst = shots_dir / f"shot_{i:02d}.jpg"
        bkp = backup_dir / f"shot_{i:02d}.jpg"
        if not dst.exists() or dst.stat().st_size < 40_000:
            if bkp.exists() and bkp.stat().st_size >= 40_000:
                shutil.copy2(bkp, dst)
            else:
                run_gflow_headless_nanopro(prompt, dst, dedicated_profile=dedicated_profile)
        if has_grid_collage_seam(dst):
            print(f"  ⚠️ Detected divider seam on {dst.name}; regenerating single unified frame...")
            run_gflow_headless_nanopro(prompt + " Strictly one single continuous camera frame, no split screen, no grid.", dst, dedicated_profile=dedicated_profile)
        shutil.copy2(dst, bkp)

    assert len({p.read_bytes() for p in shots_dir.glob("shot_*.jpg")}) == 12, "Zero-Repetition check failed!"
    qa_sheet = build_day_visuals_contact_sheet(dnum, shots_dir)
    print(f"  📋 [QA Sheet Day {dnum:02d}] {qa_sheet}")
    return shots_dir


def ensure_colab_session_ready(session_id: str) -> None:
    """Install Tamil fonts + Chromium libs + base tamil-lyric-studio code & npm ci once per warm Colab session."""
    assert session_id not in PROTECTED_COLAB_SESSIONS, f"Refusing to touch protected session {session_id}!"
    check_py = Path(f"/tmp/margazhi_chk_{session_id}.py")
    check_py.write_text(
        """
import os
print("ALREADY_WARM" if os.path.exists("/content/tamil-lyric-studio/node_modules/.bin/remotion") else "NEEDS_SETUP")
""",
        encoding="utf-8",
    )
    chk_out = subprocess.check_output(colab_cmd("exec", "-s", session_id, "-f", str(check_py), "--timeout", "120"), text=True)
    if "ALREADY_WARM" in chk_out:
        print(f"[Colab {session_id}] Already warm with Tamil fonts & node_modules!")
        return

    setup_f = Path(f"/tmp/margazhi_colab_setup_{session_id}.py")
    setup_f.write_text(REMOTE_COLAB_SETUP_PY, encoding="utf-8")
    out_setup = subprocess.check_output(
        colab_cmd("exec", "-s", session_id, "-f", str(setup_f), "--timeout", "360"), text=True
    )
    if "COLAB_TAMIL_ENV_READY_OK" not in out_setup or "Traceback" in out_setup:
        raise RuntimeError(f"Colab Tamil font / Chromium setup failed:\n{out_setup}")

    base_tar = Path(f"/tmp/margazhi_studio_base_{session_id}.tar.gz")
    if (STUDIO_REPO / "package.json").exists() and (STUDIO_REPO / "src").exists():
        with tarfile.open(base_tar, "w:gz") as tf:
            for base_f in ("package.json", "package-lock.json", "tsconfig.json"):
                tf.add(STUDIO_REPO / base_f, arcname=base_f)
            tf.add(STUDIO_REPO / "src", arcname="src")
            tf.add(STUDIO_PUB / "fonts", arcname="public/fonts")
            tf.add(STUDIO_PUB / "GuruKulaDesam.png", arcname="public/GuruKulaDesam.png")
    else:
        print(f"  ☁️ Pulling {GDRIVE_STUDIO_BASE_TAR} for cloud Colab bootstrap...")
        dl_dir = Path(f"/tmp/studio_base_dl_{session_id}")
        dl_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rclone", "copy", GDRIVE_STUDIO_BASE_TAR, str(dl_dir)], check=True)
        shutil.copy2(dl_dir / "tamil_lyric_studio_base.tar.gz", base_tar)

    subprocess.run(colab_cmd("upload", "-s", session_id, str(base_tar), "/content/studio_base.tar.gz"), check=True)
    time.sleep(3)

    npm_py = Path(f"/tmp/margazhi_npm_{session_id}.py")
    npm_py.write_text(
        """
import os, subprocess
os.makedirs("/content/tamil-lyric-studio", exist_ok=True)
subprocess.run("tar -xzf /content/studio_base.tar.gz -C /content/tamil-lyric-studio", shell=True, check=True)
os.chdir("/content/tamil-lyric-studio")
subprocess.run("npm ci --prefer-offline --no-audit", shell=True, check=True)
print("STUDIO_BASE_NPM_OK")
""",
        encoding="utf-8",
    )
    out_npm = subprocess.check_output(
        colab_cmd("exec", "-s", session_id, "-f", str(npm_py), "--timeout", "600"), text=True
    )
    if "STUDIO_BASE_NPM_OK" not in out_npm:
        raise RuntimeError(f"Colab npm ci failed:\n{out_npm}")


def render_day_on_colab_gpu(
    day_entry: dict,
    timeline_path: Path,
    gpu_tier: str = "l4",
    session_id_override: str = "",
    proof_only: bool = False,
    keep_session: bool = False,
) -> Path:
    """Provision or reuse isolated Colab GPU session, verify Tamil proof still, and render 1080p30."""
    dnum = day_entry["day_number"]
    day_dir = timeline_path.parent
    tl = json.loads(timeline_path.read_text(encoding="utf-8"))

    owned_session = False
    if session_id_override:
        assert session_id_override not in PROTECTED_COLAB_SESSIONS, (
            f"Refusing to touch protected Colab session {session_id_override}!"
        )
        session_id = session_id_override
        print(f"[Colab] Using dedicated session: {session_id}")
    else:
        pre_ls = subprocess.check_output(colab_cmd("sessions"), text=True)
        pre_ids = {
            ln.split()[0].strip("[]")
            for ln in pre_ls.splitlines()
            if ln.strip()
        } | PROTECTED_COLAB_SESSIONS
        print(f"[Colab Isolation] Pre-existing / protected sessions untouched: {sorted(pre_ids)}")

        sess_name = f"mgz{dnum:02d}"
        try:
            sess_out = subprocess.check_output(colab_cmd("new", "-s", sess_name, "--gpu", gpu_tier), text=True)
        except subprocess.CalledProcessError:
            if gpu_tier != "t4":
                print(f"[Colab] {gpu_tier.upper()} slot unavailable; falling back cleanly to T4 GPU...")
                sess_out = subprocess.check_output(colab_cmd("new", "-s", sess_name, "--gpu", "t4"), text=True)
            else:
                raise
        session_id = sess_name
        for tok in sess_out.replace("[", " ").replace("]", " ").replace("'", " ").replace('"', " ").split():
            if tok == sess_name or (len(tok) == 6 and tok.isalnum() and tok not in pre_ids):
                session_id = tok
                break
        owned_session = True
        assert session_id not in PROTECTED_COLAB_SESSIONS, "Refusing to touch protected Colab session!"
        print(f"[Colab] Provisioned isolated GPU session: {session_id}")

    try:
        ensure_colab_session_ready(session_id)

        props_path = day_dir / "remotion_props.json"
        props_path.write_text(
            json.dumps(
                {
                    "titlePillText": tl["titlePillText"],
                    "audioFile": tl["audioFile"],
                    "spectrumFile": tl["spectrumFile"],
                    "shotsFolder": tl["shotsFolder"],
                    "fontFamily": "Noto Sans Tamil",
                    "shots": tl["shots"],
                    "captions": tl["captions"],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        ep_tar = Path(f"/tmp/margazhi_day{dnum:02d}_assets.tar.gz")
        with tarfile.open(ep_tar, "w:gz") as tf:
            tf.add(STUDIO_PUB / tl["audioFile"], arcname=f"public/{tl['audioFile']}")
            tf.add(STUDIO_PUB / tl["spectrumFile"], arcname=f"public/{tl['spectrumFile']}")
            tf.add(STUDIO_PUB / tl["shotsFolder"], arcname=f"public/{tl['shotsFolder']}")
            tf.add(props_path, arcname="props.json")

        subprocess.run(colab_cmd("upload", "-s", session_id, str(ep_tar), "/content/ep_assets.tar.gz"), check=True)
        time.sleep(3)

        prep_py = Path(f"/tmp/margazhi_prep_{session_id}.py")
        prep_py.write_text(
            """
import os, subprocess
subprocess.run("tar -xzf /content/ep_assets.tar.gz -C /content/tamil-lyric-studio", shell=True, check=True)
os.chdir("/content/tamil-lyric-studio")
if os.path.exists("/content/proof_still.png"):
    os.remove("/content/proof_still.png")
r = subprocess.run("./node_modules/.bin/remotion still TamilDailyLifeDynamic /content/proof_still.png --props=/content/tamil-lyric-studio/props.json --frame=300 --gl=angle", shell=True, capture_output=True, text=True)
print(r.stdout[-400:], r.stderr[-400:])
assert os.path.exists("/content/proof_still.png"), "Tamil proof still missing!"
print("PROOF_STILL_READY_OK")
""",
            encoding="utf-8",
        )
        out_prep = subprocess.check_output(
            colab_cmd("exec", "-s", session_id, "-f", str(prep_py), "--timeout", "600"), text=True
        )
        if "PROOF_STILL_READY_OK" not in out_prep:
            raise RuntimeError(f"Colab proof still failed:\n{out_prep}")

        proof_local = day_dir / f"Margazhi_Day{dnum:02d}_Colab_Tamil_Proof.png"
        subprocess.run(colab_cmd("download", "-s", session_id, "/content/proof_still.png", str(proof_local)), check=True)
        print(f"🖼️ [Tamil Proof Still] Downloaded {proof_local} — inspect via read_file!")
        if proof_only:
            return proof_local

        launch_py = Path(f"/tmp/margazhi_launch_{session_id}.py")
        launch_py.write_text(
            """
import os, subprocess
for f in ("/content/raw_out.mp4", "/content/final_out.mp4", "/content/render.log"):
    if os.path.exists(f):
        os.remove(f)
subprocess.run(
    "cd /content/tamil-lyric-studio && nohup ./node_modules/.bin/remotion render TamilDailyLifeDynamic /content/raw_out.mp4 --props=/content/tamil-lyric-studio/props.json --gl=angle --concurrency=10 > /content/render.log 2>&1 &",
    shell=True, check=True,
)
print("LAUNCHED_OK")
""",
            encoding="utf-8",
        )
        subprocess.check_output(colab_cmd("exec", "-s", session_id, "-f", str(launch_py)), text=True)

        audio_rel_q = json.dumps(tl["audioFile"])
        poll_py = Path(f"/tmp/margazhi_poll_{session_id}.py")
        poll_py.write_text(
            f"""
import os, subprocess, sys, time
start = time.time()
audio_rel = {audio_rel_q}
while True:
    ps = subprocess.check_output("ps aux | grep remotion | grep -v grep || true", shell=True, text=True).strip()
    tail = subprocess.check_output("tail -n 6 /content/render.log || true", shell=True, text=True)
    for err_tok in ("status: 404", "HTTP 404", "Failed to fetch", "Error:"):
        if err_tok in tail:
            print("FATAL RENDER ERROR:", tail)
            sys.exit(1)
    print(f"[heartbeat {{int(time.time()-start)}}s] " + (tail.strip().splitlines()[-1] if tail.strip() else "starting..."), flush=True)
    if not ps:
        assert os.path.exists("/content/raw_out.mp4") and os.path.getsize("/content/raw_out.mp4") > 5_000_000, "Output MP4 missing!"
        subprocess.run(
            ["ffmpeg", "-y", "-i", "/content/raw_out.mp4", "-i", f"/content/tamil-lyric-studio/public/{{audio_rel}}", "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "/content/final_out.mp4"],
            check=True,
        )
        print("RENDER_COMPLETE_OK", os.path.getsize("/content/final_out.mp4"))
        break
    time.sleep(8)
""",
            encoding="utf-8",
        )
        out_poll = subprocess.check_output(
            colab_cmd("exec", "-s", session_id, "-f", str(poll_py), "--timeout", "0"), text=True
        )
        if "RENDER_COMPLETE_OK" not in out_poll:
            raise RuntimeError(f"Colab render failed:\n{out_poll}")

        final_mp4 = day_dir / f"Margazhi_Day{dnum:02d}_{day_entry['date_iso']}_Master_1080p.mp4"
        subprocess.run(colab_cmd("download", "-s", session_id, "/content/final_out.mp4", str(final_mp4)), check=True)
        prepend_random_logo_intro(final_mp4)
        print(f"✅ [Master MP4 Day {dnum:02d}] {final_mp4} ({final_mp4.stat().st_size / 1e6:.2f} MB)")
        return final_mp4

    finally:
        if owned_session and not keep_session and session_id and session_id not in PROTECTED_COLAB_SESSIONS:
            subprocess.run(colab_cmd("stop", "-s", session_id), check=False)
            print(f"[Colab] Released isolated session {session_id}.")



def render_day_on_runner_cpu(day_entry: dict, timeline_path: Path, proof_only: bool = False) -> Path:
    """Cloud GitHub Actions runner CPU fallback for Remotion 1080p30 render when Colab GPU CUs are depleted (strictly cloud-only; refuses local workstation)."""
    if os.environ.get("GITHUB_ACTIONS") != "true" and Path("/home/shishyan").exists():
        raise RuntimeError("Refusing local workstation master video render (Invariant 1)! CPU fallback is strictly for ephemeral Cloud GitHub Actions runners.")
    dnum = day_entry["day_number"]
    day_dir = timeline_path.parent
    tl = json.loads(timeline_path.read_text(encoding="utf-8"))

    fl = subprocess.run("fc-list :lang=ta family", shell=True, capture_output=True, text=True).stdout.strip()
    if "tamil" not in fl.lower():
        raise RuntimeError("FATAL: no Tamil font installed on GitHub Actions runner!")

    studio_work = Path("/tmp/margazhi_runner_remotion_studio")
    if not (studio_work / "node_modules" / ".bin" / "remotion").exists():
        shutil.rmtree(studio_work, ignore_errors=True)
        studio_work.mkdir(parents=True, exist_ok=True)
        base_tar = Path("/tmp/margazhi_runner_studio_base.tar.gz")
        if (STUDIO_REPO / "package.json").exists() and (STUDIO_REPO / "src").exists():
            with tarfile.open(base_tar, "w:gz") as tf:
                for base_f in ("package.json", "package-lock.json", "tsconfig.json"):
                    tf.add(STUDIO_REPO / base_f, arcname=base_f)
                tf.add(STUDIO_REPO / "src", arcname="src")
                tf.add(STUDIO_PUB / "fonts", arcname="public/fonts")
                tf.add(STUDIO_PUB / "GuruKulaDesam.png", arcname="public/GuruKulaDesam.png")
        else:
            print(f"  ☁️ [Runner CPU Fallback] Pulling {GDRIVE_STUDIO_BASE_TAR} for Remotion bootstrap...")
            dl_dir = Path("/tmp/studio_base_runner_dl")
            dl_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run(["rclone", "copy", GDRIVE_STUDIO_BASE_TAR, str(dl_dir)], check=True)
            shutil.copy2(dl_dir / "tamil_lyric_studio_base.tar.gz", base_tar)
        subprocess.run(f"tar -xzf {base_tar} -C {studio_work}", shell=True, check=True)
        subprocess.run("npm ci --prefer-offline --no-audit", cwd=str(studio_work), shell=True, check=True)

    # Copy episode assets into studio_work/public
    for rel_item in (tl["audioFile"], tl["spectrumFile"], tl["shotsFolder"]):
        src_p = STUDIO_PUB / rel_item
        dst_p = studio_work / "public" / rel_item
        if src_p.is_dir():
            shutil.rmtree(dst_p, ignore_errors=True)
            shutil.copytree(src_p, dst_p)
        else:
            dst_p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_p, dst_p)

    props_path = studio_work / "props.json"
    props_path.write_text(
        json.dumps(
            {
                "titlePillText": tl["titlePillText"],
                "audioFile": tl["audioFile"],
                "spectrumFile": tl["spectrumFile"],
                "shotsFolder": tl["shotsFolder"],
                "fontFamily": "Noto Sans Tamil",
                "shots": tl["shots"],
                "captions": tl["captions"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    proof_local = day_dir / f"Margazhi_Day{dnum:02d}_Colab_Tamil_Proof.png"
    subprocess.run(
        f"./node_modules/.bin/remotion still TamilDailyLifeDynamic {proof_local} --props={props_path} --frame=300 --gl=swangle",
        cwd=str(studio_work),
        shell=True,
        check=True,
    )
    assert proof_local.exists(), "Runner Tamil proof still missing!"
    if proof_only:
        return proof_local

    raw_out = Path(f"/tmp/margazhi_day{dnum:02d}_raw_out.mp4")
    raw_out.unlink(missing_ok=True)
    conc = max(2, min(4, os.cpu_count() or 4))
    print(f"🎬 [Runner CPU Fallback] Rendering Day {dnum:02d} via Remotion (concurrency={conc})...")
    subprocess.run(
        f"./node_modules/.bin/remotion render TamilDailyLifeDynamic {raw_out} --props={props_path} --gl=swangle --concurrency={conc}",
        cwd=str(studio_work),
        shell=True,
        check=True,
    )
    assert raw_out.exists() and raw_out.stat().st_size > 5_000_000, "Runner Remotion output MP4 missing!"

    final_mp4 = day_dir / f"Margazhi_Day{dnum:02d}_{day_entry['date_iso']}_Master_1080p.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(raw_out),
            "-i", str(studio_work / "public" / tl["audioFile"]),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
            "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True,
    )
    raw_out.unlink(missing_ok=True)
    prepend_random_logo_intro(final_mp4)
    print(f"✅ [Master MP4 Day {dnum:02d} (Runner CPU Fallback)] {final_mp4} ({final_mp4.stat().st_size / 1e6:.2f} MB)")
    return final_mp4


def schedule_day_on_youtube_0430_ist(day_entry: dict, video_mp4: Path, thumb_jpg: Path) -> dict:
    """Upload & schedule Margazhi episode strictly at 04:30 AM IST (23:00:00Z previous UTC evening) on @guru-kula-desam."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    assert_day_invariants(day_entry)
    yt_meta = day_entry["youtube_metadata"]
    assert video_mp4.exists(), f"Missing rendered video: {video_mp4}"
    assert thumb_jpg.exists() and thumb_jpg.stat().st_size < 2_000_000, f"Invalid thumbnail: {thumb_jpg}"

    # Ensure every published Margazhi episode opens with a random Guru Kula Desam Logo Video bumper
    logo_res = prepend_random_logo_intro(video_mp4)
    yt_desc = yt_meta["description"]
    if logo_res.get("intro_duration_sec", 0) > 0:
        yt_desc = shift_youtube_description_chapters(yt_desc, logo_res["intro_duration_sec"])

    clients = []
    for tp in TOKEN_CANDIDATES:
        if not tp.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tp))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tp.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = yt.channels().list(part="id,snippet", mine=True).execute()
            items = ch.get("items", [])
            if items and items[0]["id"] == EXPECTED_CHANNEL_ID:
                clients.append((tp.name, yt))
        except Exception as exc:
            print(f"  ⚠️ Token candidate {tp.name} skipped: {exc}")
            continue

    if not clients:
        raise RuntimeError(f"All YouTube OAuth projects exhausted daily insert quota or no valid OAuth token found for {EXPECTED_CHANNEL_ID}")

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    sched_pub_dt = datetime.datetime.strptime(yt_meta["publishAt"], "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=datetime.timezone.utc
    )
    if sched_pub_dt > now_utc + datetime.timedelta(minutes=6):
        status_block = {
            "privacyStatus": "private",
            "publishAt": yt_meta["publishAt"],  # e.g. 2026-12-15T23:00:00Z = Dec 16 04:30 AM IST
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        }
    else:
        status_block = {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        }

    body = {
        "snippet": {
            "title": yt_meta["title"],
            "description": yt_desc,
            "tags": yt_meta["tags"],
            "categoryId": "27",
            "defaultLanguage": "ta",
            "defaultAudioLanguage": "ta",
        },
        "status": status_block,
    }

    video_id = None
    for tname, yt in clients:
        try:
            media = MediaFileUpload(str(video_mp4), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            video_id = resp["id"]
            print(f"✅ [YouTube 04:30 IST] Scheduled {video_id} at {yt_meta['publishAt_ist']} via {tname}")
            break
        except HttpError as he:
            if "quotaExceeded" in str(he) or "uploadLimitExceeded" in str(he):
                print(f"  ⚠️ Token {tname} hit quota/upload limit: {he}")
                continue
            raise

    if not video_id:
        raise RuntimeError("All YouTube OAuth projects exhausted daily insert quota or channel hit uploadLimitExceeded.")

    # Apply verified v2 thumbnail with multi-token rotation
    for tname, yt in clients:
        try:
            yt.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumb_jpg), mimetype="image/jpeg"),
            ).execute()
            print(f"✅ [Thumbnail] Set custom v2 poster on {video_id} via {tname}")
            break
        except HttpError as he:
            if "quotaExceeded" in str(he):
                continue
            if "uploadRateLimitExceeded" in str(he):
                print(f"⚠️ Rolling-24h thumbnail cap reached; {video_id} queued for priority-1 drip sync.")
                break
            raise

    LOCAL_THUMB_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(thumb_jpg, LOCAL_THUMB_DIR / f"{video_id}.jpg")
    subprocess.run(["rclone", "copy", str(LOCAL_THUMB_DIR / f"{video_id}.jpg"), GDRIVE_THUMB_BACKUP], check=True)

    pub_record = {
        "day_number": day_entry["day_number"],
        "date_iso": day_entry["date_iso"],
        "video_id": video_id,
        "youtube_url": f"https://www.youtube.com/watch?v={video_id}",
        "publishAt": yt_meta["publishAt"],
        "publishAt_ist": yt_meta["publishAt_ist"],
        "title": yt_meta["title"],
    }
    pub_out = video_mp4.parent / "youtube_scheduled_0430ist.json"
    pub_out.write_text(json.dumps(pub_record, ensure_ascii=False, indent=2), encoding="utf-8")

    reg = load_published_registry()
    reg.setdefault("scheduled_days", {})[str(day_entry["day_number"])] = pub_record
    save_published_registry(reg)
    return pub_record


def parse_days_spec(spec: str) -> list[int]:
    if spec.strip().lower() == "all":
        return list(range(1, 31))
    out: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return sorted(set(out))


def main() -> None:
    ap = argparse.ArgumentParser(description="30-Day Margazhi 04:30 AM IST Production & Publishing Pipeline")
    ap.add_argument("--calendar", default=str(CALENDAR_JSON), help="Path to margazhi_30day_master_calendar.json")
    ap.add_argument("--days", default="1", help="Day range e.g. '1', '1-5', '1,15,30', or 'all'")
    ap.add_argument(
        "--stage",
        choices=["validate", "poster", "audio", "visuals", "proof-still", "render", "publish", "all", "autonomous-resume"],
        default="validate",
        help="Pipeline stage to execute ('autonomous-resume' runs safe CI queue drain)",
    )
    ap.add_argument("--validate-only", action="store_true", help="Validate all 30 days and exit")
    ap.add_argument("--force-poster", action="store_true", help="Regenerate v2 poster even if cached")
    ap.add_argument("--gflow-profile", default="", help="Dedicated gflow-headless profile name for lock-free parallel shards")
    ap.add_argument("--gpu", default="l4", choices=["l4", "t4", "a100"], help="Colab GPU tier for Remotion render")
    ap.add_argument("--session-id", default="", help="Optional dedicated Colab session ID to reuse across batch")
    ap.add_argument("--keep-session", action="store_true", help="Do not stop newly provisioned Colab session at exit")
    ap.add_argument("--max-days-per-run", type=int, default=3, help="Max pending days to build/schedule per autonomous CI run")
    ap.add_argument("--dry-run", action="store_true", help="Inspect pending queue & ElevenLabs quota without rendering or uploading")
    ap.add_argument("--sync-gdrive", action="store_true", help="Sync suite outputs to gdrive:GuruKulaDesam/Margazhi_2026_30Days/")
    args = ap.parse_args()

    cal_path = Path(args.calendar)
    assert cal_path.exists(), f"Missing master calendar JSON: {cal_path}"
    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    days_list = cal["days"]
    assert len(days_list) == 30, f"Expected 30 days, found {len(days_list)}"

    for d_entry in days_list:
        assert_day_invariants(d_entry)
    print(
        f"✅ [Audit] All 30 Margazhi days validated (eleven_v4 @ 0.84x, -26dB 4-stem mix, 04:30 AM IST schedule, Zero-CTA, Zero-Bad-Time)."
    )

    if args.validate_only or args.stage == "validate":
        return

    target_nums = parse_days_spec(args.days if args.stage != "autonomous-resume" or args.days != "1" else "1-30")
    day_map = {d["day_number"]: d for d in days_list}

    if args.stage == "autonomous-resume":
        reg = load_published_registry()
        sched_map = reg.get("scheduled_days", {})
        # Single fast Drive listing for any remote youtube_scheduled_0430ist.json or Master MP4s
        drive_files: set[str] = set()
        ls_res = subprocess.run(
            ["rclone", "lsf", GDRIVE_MARGAZHI_ROOT, "--max-depth", "2"],
            capture_output=True,
            text=True,
            check=False,
        )
        if ls_res.returncode == 0:
            drive_files = {ln.strip().rstrip("/") for ln in ls_res.stdout.splitlines() if ln.strip()}

        pending_nums: list[int] = []
        for dnum in target_nums:
            d_entry = day_map[dnum]
            day_rel = f"day_{dnum:02d}_{d_entry['date_iso']}"
            day_dir = SUITE_DIR / day_rel
            local_rcpt = day_dir / "youtube_scheduled_0430ist.json"
            if str(dnum) in sched_map:
                continue
            if local_rcpt.exists():
                sched_map[str(dnum)] = json.loads(local_rcpt.read_text(encoding="utf-8"))
                save_published_registry(reg)
                continue
            if f"{day_rel}/youtube_scheduled_0430ist.json" in drive_files:
                day_dir.mkdir(parents=True, exist_ok=True)
                subprocess.run(
                    ["rclone", "copy", f"{GDRIVE_MARGAZHI_ROOT}/{day_rel}/youtube_scheduled_0430ist.json", str(day_dir)],
                    check=False,
                )
                if local_rcpt.exists():
                    sched_map[str(dnum)] = json.loads(local_rcpt.read_text(encoding="utf-8"))
                    save_published_registry(reg)
                    continue
            pending_nums.append(dnum)

        print(f"📋 [Margazhi Autonomous Queue] Scheduled={len(sched_map)}/30 | Pending={len(pending_nums)}/30 -> {pending_nums[:10]}")
        if not pending_nums:
            print("🎉 All 30/30 Margazhi episodes are scheduled on @guru-kula-desam! Nothing left to do.")
            return

        avail_chars, sub_details = check_elevenlabs_available_chars()
        print(f"🎙️ [ElevenLabs eleven_v4 Check] Total available chars={avail_chars} | Details={json.dumps(sub_details)}")

        if args.dry_run:
            print("🧪 [Dry Run] Queue & quota check complete; exiting cleanly without modifying assets.")
            return

        completed_in_run = 0
        for dnum in pending_nums:
            if completed_in_run >= args.max_days_per_run:
                print(f"⏹️ Reached --max-days-per-run={args.max_days_per_run}; remaining days queued for next scheduled tick.")
                break

            d_entry = day_map[dnum]
            day_dir = SUITE_DIR / f"day_{dnum:02d}_{d_entry['date_iso']}"
            day_dir.mkdir(parents=True, exist_ok=True)
            final_mp4 = day_dir / f"Margazhi_Day{dnum:02d}_{d_entry['date_iso']}_Master_1080p.mp4"
            timeline_path = day_dir / "episode_timeline.json"

            print(f"\n==================== AUTONOMOUS RESUME: DAY {dnum:02d} ({d_entry['date_iso']}) ====================")
            thumb_path, shots_dir = ensure_day_gdrive_visuals_pulled(d_entry, drive_files=drive_files)
            if not (thumb_path.exists() and thumb_path.stat().st_size < 2_000_000):
                print(f"⏳ [Standby — Waiting for Drive Visuals] Missing Drive v2 poster for Day {dnum:02d} ({thumb_path.name}); skipping until generated.")
                continue
            dawn_shots = list(shots_dir.glob("shot_*.jpg"))
            if len(dawn_shots) < 12:
                print(f"⏳ [Standby — Waiting for Drive Visuals] Incomplete dawn keyframes ({len(dawn_shots)}/12) for Day {dnum:02d}; skipping until generated.")
                continue

            # Check if Master MP4 was already rendered & staged on Google Drive (deferred only by YouTube daily quota)
            day_rel = f"day_{dnum:02d}_{d_entry['date_iso']}"
            if (not final_mp4.exists() or final_mp4.stat().st_size < 5_000_000) and f"{day_rel}/{final_mp4.name}" in drive_files:
                subprocess.run(
                    ["rclone", "copy", f"{GDRIVE_MARGAZHI_ROOT}/{day_rel}/{final_mp4.name}", str(day_dir)],
                    check=False,
                )

            if not final_mp4.exists() or final_mp4.stat().st_size < 5_000_000:
                # Estimate remaining TTS characters needed for this day (~2250 chars minus any cached s*.wav)
                secs = d_entry["narration_script_sections"]
                sec_files = [
                    ("s1_thiruppavai_pasuram.wav", secs["section_1_greeting_and_thiruppavai_pasuram"]),
                    ("s2_thiruppavai_meaning.wav", secs["section_2_thiruppavai_meaning"]),
                    ("s3_shaiva_pasuram.wav", secs["section_3_shaiva_pasuram"]),
                    ("s4_shaiva_meaning.wav", secs["section_4_shaiva_meaning_and_benediction"]),
                ]
                needed_chars = sum(
                    len(txt)
                    for fname, txt in sec_files
                    if not (day_dir / "audio_work" / fname).exists()
                )
                avail_chars, _ = check_elevenlabs_available_chars()
                if needed_chars > 0 and avail_chars < needed_chars:
                    print(
                        f"⏳ [Standby — Waiting for ElevenLabs eleven_v4 Quota] Day {dnum:02d} needs {needed_chars} chars, "
                        f"currently {avail_chars} chars available. Strictly honoring Global Rule 1.8 (zero non-ElevenLabs fallback). "
                        f"Exiting 0; workflow will auto-resume as soon as quota resets or Usage-Based Billing / top-up is active."
                    )
                    return

                try:
                    timeline_path = build_day_audio_and_timeline(d_entry)
                except ElevenLabsQuotaExhaustedError as qe:
                    print(f"⏳ [Standby — ElevenLabs Quota Reached Mid-Day] {qe} — cached vocal stems preserved:")
                    subprocess.run(
                        ["rclone", "copy", str(day_dir), f"{GDRIVE_MARGAZHI_ROOT}/day_{dnum:02d}_{d_entry['date_iso']}"],
                        check=False,
                    )
                    return

                used_cpu_fallback = False
                try:
                    final_mp4 = render_day_on_colab_gpu(
                        d_entry,
                        timeline_path,
                        gpu_tier=args.gpu,
                        session_id_override=args.session_id,
                        proof_only=False,
                        keep_session=False,
                    )
                except Exception as colab_exc:
                    if os.environ.get("GITHUB_ACTIONS") == "true":
                        print(f"⚠️ [Colab GPU Unavailable: {colab_exc}] Falling back to Cloud GitHub Runner CPU Remotion render for Day {dnum:02d}...")
                        final_mp4 = render_day_on_runner_cpu(d_entry, timeline_path, proof_only=False)
                        used_cpu_fallback = True
                    else:
                        raise
                # Stage rendered Master MP4 & timeline immediately to Google Drive so we never re-render
                subprocess.run(
                    ["rclone", "copy", str(day_dir), f"{GDRIVE_MARGAZHI_ROOT}/day_{dnum:02d}_{d_entry['date_iso']}"],
                    check=True,
                )

            try:
                schedule_day_on_youtube_0430_ist(d_entry, final_mp4, thumb_path)
                subprocess.run(
                    ["rclone", "copy", str(day_dir / "youtube_scheduled_0430ist.json"), f"{GDRIVE_MARGAZHI_ROOT}/day_{dnum:02d}_{d_entry['date_iso']}"],
                    check=True,
                )
                completed_in_run += 1
                if locals().get("used_cpu_fallback"):
                    print("⏹️ Completed 1 episode via Cloud Runner CPU fallback within job timeout budget; remaining days queued for next 6h tick.")
                    break
            except Exception as qe:
                err_str = str(qe).lower()
                if (
                    "quota" in err_str
                    or "uploadlimit" in err_str
                    or "exceeded the number of videos" in err_str
                    or "exhausted daily insert quota" in err_str
                ):
                    print(f"⚠️ [YouTube Daily Upload/Quota Limit Reached on Day {dnum:02d}] MP4 safely staged on Drive; resuming next quota window ({qe}).")
                    break
                raise
        return

    for dnum in target_nums:
        d_entry = day_map[dnum]
        print(f"\n==================== MARGAZHI DAY {dnum:02d} ({d_entry['date_iso']}) ====================")
        thumb_path = SUITE_DIR / "thumbnails_v2" / f"{d_entry['thumbnail_v2_spec']['poster_id']}.jpg"
        day_dir = SUITE_DIR / f"day_{dnum:02d}_{d_entry['date_iso']}"
        timeline_path = day_dir / "episode_timeline.json"
        final_mp4 = day_dir / f"Margazhi_Day{dnum:02d}_{d_entry['date_iso']}_Master_1080p.mp4"

        if args.stage in ("poster", "all"):
            thumb_path = generate_day_poster_v2(d_entry, force=args.force_poster, dedicated_profile=args.gflow_profile)
            print(f"🖼️ Day {dnum:02d} v2 Movie-Poster ready for read_file visual QA: {thumb_path}")

        if args.stage in ("audio", "all"):
            timeline_path = build_day_audio_and_timeline(d_entry)

        if args.stage in ("visuals", "all"):
            generate_day_sacred_visuals(d_entry, dedicated_profile=args.gflow_profile)

        if args.stage == "proof-still":
            if not timeline_path.exists():
                raise RuntimeError(f"Run --stage audio first; missing {timeline_path}")
            render_day_on_colab_gpu(
                d_entry,
                timeline_path,
                gpu_tier=args.gpu,
                session_id_override=args.session_id,
                proof_only=True,
                keep_session=True,
            )

        if args.stage in ("render", "all"):
            if not timeline_path.exists():
                raise RuntimeError(f"Run --stage audio first; missing {timeline_path}")
            final_mp4 = render_day_on_colab_gpu(
                d_entry,
                timeline_path,
                gpu_tier=args.gpu,
                session_id_override=args.session_id,
                proof_only=False,
                keep_session=args.keep_session,
            )

        if args.stage in ("publish", "all"):
            try:
                schedule_day_on_youtube_0430_ist(d_entry, final_mp4, thumb_path)
            except RuntimeError as qe:
                if "exhausted daily insert quota" in str(qe):
                    print(f"⚠️ [Quota Deferred Day {dnum:02d}] {qe} — MP4 & verified poster cleanly staged for next quota reset.")
                else:
                    raise

    if args.sync_gdrive:
        subprocess.run(["rclone", "copy", str(SUITE_DIR), GDRIVE_MARGAZHI_ROOT], check=True)
        print(f"☁️ Synced {SUITE_DIR} -> {GDRIVE_MARGAZHI_ROOT}")


if __name__ == "__main__":
    main()

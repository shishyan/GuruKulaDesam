#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cloud-Autonomous Future-Days Builder & Scheduler for `@lotusnaga` (UCYBmbzfDMh2xmV5Z-Ms59AQ)
===========================================================================================
Builds and schedules future Margazhi days (`2026-12-17 .. 2027-01-14`) across:
  - Thiruppavai Days 02–30 (@ 05:00 IST)
  - Thiruvembavai Days 02–20 (@ 05:30 IST)
  - Thiruppalliyezhuchchi Days 02–10 (@ 05:30 IST)

Strictly enforces:
  - Voice: LotusNagarajan (`TK88mIFUXm9kgDIQJdHT`), Generation 1 (`eleven_v4_exp_baseref_mu`)
  - 4-stem studio score (`Intro.wav`, `Interlude.wav`, `Background.wav`, `Outro.wav`) @ -14 LUFS
  - Colab GPU Whisper alignment + Remotion `TamilDailyLifeDynamic` 1080p30 render (dynamic `nproc` concurrency)
  - Mandatory Tamil font verification (`fc-list :lang=ta`)
  - 3.0s muted (`-an`) random logo crossfade (`prepend_random_logo_intro`)
  - Native YouTube `publishAt` scheduling on `@lotusnaga` + Google Drive archive
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import urllib.request
import wave
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from PIL import Image
from scipy.ndimage import gaussian_filter1d

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from googleapiclient.errors import HttpError  # noqa: E402
from googleapiclient.http import MediaFileUpload  # noqa: E402
from gkd_logo_intro import prepend_random_logo_intro  # noqa: E402
from lotusnaga_margazhi_pipeline import (  # noqa: E402
    GEN1_MODEL_ID,
    GKD_CHANNEL_ID,
    IST,
    LOCAL_TDL_ASSETS,
    PLAYLISTS,
    QuotaExhaustedError,
    STUDIO_DIR,
    VOICE_ID,
    add_video_to_playlist,
    build_clean_description,
    ensure_playlist,
    format_safe_yt_title,
    get_gkd_clients,
    load_all_60_catalog,
    load_registry,
    render_v2_poster_from_bg,
    save_registry,
    upload_and_schedule_video,
)

PROTECTED_SESSIONS = {
    "74420e", "4cd4a0", "cnbc85", "cnbcnvenc", "cnbcbatch1", "cnbcbatch2",
    "gkdexec1", "gkdexec2", "tdlw1", "tdlw2", "tdlw3", "infpb01", "infpb02",
    "chessv2", "chessv3", "bloom1", "a90cb1", "paasam_render_gpu", "paasam_l4",
    "spotify_enc", "gkd_m30_gpu_a", "gkd_m30_gpu_b",
}

REMOTE_WHISPER_SCRIPT = r"""#!/usr/bin/env python3
import json, os, subprocess, sys, wave
import numpy as np

site_pkgs = subprocess.check_output([sys.executable, "-c", "import site; print(site.getsitepackages()[0])"], text=True).strip()
ld_dirs = [os.path.join(site_pkgs, sub) for sub in ("nvidia/cublas/lib", "nvidia/cudnn/lib") if os.path.isdir(os.path.join(site_pkgs, sub))]
if ld_dirs:
    os.environ["LD_LIBRARY_PATH"] = ":".join(ld_dirs + [os.environ.get("LD_LIBRARY_PATH", "")])

from faster_whisper import WhisperModel
model = WhisperModel("large-v3", device="cuda", compute_type="float16")

def load_16k_mono(wav_path: str) -> np.ndarray:
    with wave.open(wav_path, "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

def split_clauses_two_lines(sentence: str):
    words = sentence.strip().split()
    if len(words) <= 5:
        return sentence.strip(), ""
    mid = len(words) // 2
    best_i = mid
    for delta in range(0, max(3, len(words) // 3)):
        for cand in [mid - delta, mid + delta]:
            if 2 <= cand < len(words) - 1 and words[cand - 1].endswith((",", ";", "—")):
                best_i = cand
                break
        else:
            continue
        break
    return " ".join(words[:best_i]), " ".join(words[best_i:])

def align_sentences(audio_arr: np.ndarray, dur: float, offset: float, badge: str, sents: list[str], fallback_caps: list[dict]):
    segments, _ = model.transcribe(audio_arr, language="ta", word_timestamps=True, vad_filter=True, vad_parameters={"min_silence_duration_ms": 200})
    w_list = [(float(w.start), float(w.end), len(w.word.strip()) or 1) for seg in segments for w in (seg.words or [])]
    if len(w_list) < len(sents):
        return list(fallback_caps)
    out = []
    total_w_chars = max(1, sum(c for _, _, c in w_list))
    w_cum, acc = [], 0
    for ws, we, wc in w_list:
        w_cum.append((acc / total_w_chars, (acc + wc) / total_w_chars, ws, we))
        acc += wc
    clean_sents = [s.replace(" | ", " ").strip() for s in sents]
    total_s_chars = max(1, sum(len(s) for s in clean_sents))
    s_acc, prev_end = 0, 0.04
    for s_idx, raw_s in enumerate(sents):
        cs = clean_sents[s_idx]
        r0 = s_acc / total_s_chars
        s_acc += len(cs)
        r1 = s_acc / total_s_chars
        cand_starts = [ws for p0, _, ws, _ in w_cum if p0 >= r0 - 0.04]
        cand_ends = [we for _, p1, _, we in w_cum if p1 <= r1 + 0.04]
        t0 = max(prev_end + 0.04, cand_starts[0] if cand_starts else r0 * dur)
        t1 = cand_ends[-1] if cand_ends else r1 * dur
        if s_idx == len(sents) - 1:
            t1 = max(t0 + 0.8, min(dur - 0.05, max(t1, dur - 0.15)))
        elif t1 <= t0 + 0.6:
            t1 = min(dur - 0.1, t0 + max(1.0, (len(cs) / total_s_chars) * dur))
        prev_end = t1
        l1, l2 = split_clauses_two_lines(raw_s)
        out.append({"startSec": round(offset + t0, 2), "endSec": round(offset + t1, 2), "badge": badge, "isDialogue": False, "line1": l1.strip(), "line2": l2.strip()})
    return out

with open("/content/stems_in/timelines_in.json", "r", encoding="utf-8") as f:
    timelines = json.load(f)

out_timelines = {}
for ep_key, tl in timelines.items():
    first_sec_start = tl["stem_manifest"][0]["master_offset"]
    aligned_caps = [
        {
            "startSec": 0.35,
            "endSec": round(first_sec_start - 0.15, 2),
            "badge": tl["openingBadge"],
            "isDialogue": False,
            "line1": tl["openingLine1"],
            "line2": tl["openingLine2"],
        }
    ]
    for sm in tl["stem_manifest"]:
        if sm.get("is_pair"):
            offset = sm["master_offset"]
            verse_dur = sm["verse_dur"]
            meaning_offset = offset + verse_dur + sm.get("gap_sec", 0.45)
            meaning_dur = sm["meaning_dur"]
            aligned_caps.append({
                "startSec": round(offset + 0.04, 2),
                "endSec": round(offset + verse_dur - 0.02, 2),
                "badge": sm["verse_badge"],
                "isDialogue": False,
                "line1": sm["verse_line1"],
                "line2": sm["verse_line2"],
            })
            wav_file = os.path.join("/content/stems_in", sm["meaning_wav"])
            audio_arr = load_16k_mono(wav_file)
            aligned_caps.extend(align_sentences(audio_arr, meaning_dur, meaning_offset, sm["meaning_badge"], sm["sentences"], sm["fallback_caps"]))
        else:
            wav_file = os.path.join("/content/stems_in", sm["stem_wav"])
            audio_arr = load_16k_mono(wav_file)
            aligned_caps.extend(align_sentences(audio_arr, sm["stem_dur"], sm["master_offset"], sm["badge"], sm["sentences"], sm["fallback_caps"]))

    aligned_caps.append(tl["closingCap"])
    out_timelines[ep_key] = aligned_caps

with open("/content/aligned_captions_out.json", "w", encoding="utf-8") as f:
    json.dump(out_timelines, f, ensure_ascii=False, indent=2)
print("WHISPER_ALIGNMENT_COMPLETE", flush=True)
"""


def _load_elevenlabs_key() -> str:
    for var in ("ELEVENLABS_FALLBACK_API_KEY", "ELEVENLABS_API_KEY"):
        if os.environ.get(var):
            return os.environ[var].strip()
    env_p = Path("/home/shishyan/GuruKulaDesam_Local/.env")
    if env_p.exists():
        for ln in env_p.read_text(encoding="utf-8").splitlines():
            if ln.startswith("ELEVENLABS_FALLBACK_API_KEY="):
                return ln.split("=", 1)[1].strip().strip("\"'")
    raise RuntimeError("Missing ELEVENLABS_FALLBACK_API_KEY")


def _dur_of(path: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], text=True).strip())


def _synth_gen1(text: str, out_wav: Path, api_key: str) -> None:
    raw_mp3 = out_wav.with_suffix(".gen1.mp3")
    payload = json.dumps({
        "text": text.strip(),
        "model_id": GEN1_MODEL_ID,
        "voice_settings": {"stability": 0.50, "similarity_boost": 0.75},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_192",
        data=payload,
        headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
        method="POST",
    )
    for att in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw_mp3.write_bytes(resp.read())
            break
        except Exception as exc:
            if att == 3:
                raise
            time.sleep(3)
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y", "-i", str(raw_mp3),
            "-af", "highpass=f=80,equalizer=f=240:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.1:g=1.8,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=3.0dB,aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=8",
            "-c:a", "pcm_s16le", str(out_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    raw_mp3.unlink(missing_ok=True)


def _prose_to_sentences(paragraph: str) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", paragraph.strip()) if s.strip()]
    merged, idx = [], 0
    while idx < len(sents):
        if len(sents[idx]) < 18 and idx + 1 < len(sents):
            merged.append(sents[idx] + " " + sents[idx + 1])
            idx += 2
        elif len(sents[idx]) < 15 and merged:
            merged[-1] += " " + sents[idx]
            idx += 1
        else:
            merged.append(sents[idx])
            idx += 1
    return merged


def _extract_spectrum(wav_path: Path, out_bin: Path) -> int:
    FPS, N_BINS, WAVE_PTS, VOC_WAVE_PTS = 30, 64, 96, 16
    data, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    mono = librosa.resample(data.mean(axis=1), orig_sr=sr, target_sr=22050)
    n_frames = int(np.floor(len(mono) / 22050 * FPS))
    hop = int(round(22050 / FPS))
    inst_mel = librosa.feature.melspectrogram(y=mono, sr=22050, n_fft=2048, hop_length=hop, n_mels=N_BINS, fmin=28, fmax=11000, power=1.5)
    voc_mel = librosa.feature.melspectrogram(y=mono, sr=22050, n_fft=2048, hop_length=hop, n_mels=N_BINS, fmin=120, fmax=8500, power=1.5)
    inst_norm = np.clip((librosa.power_to_db(inst_mel, ref=np.max, top_db=65.0)[:, :n_frames] + 65.0) / 65.0, 0, 1)
    voc_norm = np.clip((librosa.power_to_db(voc_mel, ref=np.max, top_db=60.0)[:, :n_frames] + 60.0) / 60.0, 0, 1)
    inst_uint8 = (gaussian_filter1d(inst_norm, sigma=0.65, axis=1) * 255.0).astype(np.uint8)
    voc_uint8 = (gaussian_filter1d(voc_norm, sigma=0.65, axis=1) * 255.0).astype(np.uint8)
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    with open(out_bin, "wb") as bf:
        bf.write(struct.pack("<4sIII", b"SPEC", n_frames, N_BINS, WAVE_PTS))
        for f in range(n_frames):
            s0, s1 = f * hop, min(len(mono), (f + 1) * hop)
            fm = mono[s0:s1]
            if len(fm) > 0:
                mw = (np.clip(np.interp(np.linspace(0, len(fm) - 1, WAVE_PTS), np.arange(len(fm)), fm) * 1.45, -1, 1) * 127).astype(np.int8)
                vw = (np.clip(np.interp(np.linspace(0, len(fm) - 1, VOC_WAVE_PTS), np.arange(len(fm)), fm) * 1.55, -1, 1) * 127).astype(np.int8)
            else:
                mw, vw = np.zeros(WAVE_PTS, dtype=np.int8), np.zeros(VOC_WAVE_PTS, dtype=np.int8)
            bass = int(np.clip(inst_norm[:8, f].mean() * 1.25, 0, 1) * 255)
            venv = int(np.clip(voc_norm[8:36, f].mean() * 1.35, 0, 1) * 255)
            high = int(np.clip(inst_norm[40:, f].mean() * 1.2, 0, 1) * 255)
            beat = int(np.clip(bass * 0.65 + high * 0.35, 0, 255))
            bf.write(inst_uint8[:, f].tobytes())
            bf.write(voc_uint8[:, f].tobytes())
            bf.write(mw.tobytes())
            bf.write(vw.tobytes())
            bf.write(struct.pack("<BBBB", beat, bass, venv, high))
    return n_frames


def _ensure_cues(stems_dir: Path) -> dict[str, Path]:
    stems_dir.mkdir(parents=True, exist_ok=True)
    for name in ("Intro.wav", "Interlude.wav", "Background.wav", "Outro.wav"):
        dst = stems_dir / name
        if not dst.exists():
            loc = LOCAL_TDL_ASSETS / name
            if loc.exists():
                shutil.copy2(loc, dst)
            else:
                subprocess.run(["rclone", "copyto", f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/{name}", str(dst)], check=True)
    cues_dir = Path("/tmp/lotusnaga_cues")
    cues_dir.mkdir(parents=True, exist_ok=True)
    out = {
        "intro": cues_dir / "cue_intro.wav",
        "inter_a": cues_dir / "cue_inter_a.wav",
        "inter_b": cues_dir / "cue_inter_b.wav",
        "outro": cues_dir / "cue_outro.wav",
        "bg": cues_dir / "bg_unit.wav",
    }
    if not out["intro"].exists():
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(stems_dir / "Intro.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:5.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.4,afade=t=out:st=4.2:d=1.4,loudnorm=I=-20:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(out["intro"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(stems_dir / "Interlude.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:4.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.45,afade=t=out:st=3.3:d=1.3,loudnorm=I=-21:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(out["inter_a"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(stems_dir / "Interlude.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=2.0:6.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.5,afade=t=out:st=3.3:d=1.3,loudnorm=I=-21:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(out["inter_b"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(stems_dir / "Outro.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=90.0:101.5,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.1,afade=t=out:st=8.2:d=3.3,loudnorm=I=-19:TP=-2.0:LRA=9", "-c:a", "pcm_s16le", str(out["outro"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(stems_dir / "Background.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-18:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(out["bg"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out


def _sync_sacred_dawn_visuals() -> Path:
    local_root = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/GuruKulaDesam/Margazhi_2026_30Days/sacred_dawn_visuals")
    if local_root.is_dir() and len(list(local_root.glob("day_*/shot_*.jpg"))) >= 300:
        return local_root
    tmp_root = Path(os.environ.get("MARGAZHI_SACRED_DAWN_DIR") or "/tmp/margazhi_sacred_dawn_visuals")
    tmp_root.mkdir(parents=True, exist_ok=True)
    if len(list(tmp_root.glob("day_*/shot_*.jpg"))) < 300:
        subprocess.run(
            ["rclone", "copy", "gdrive:GuruKulaDesam/Margazhi_2026_30Days/sacred_dawn_visuals", str(tmp_root), "--transfers", "16"],
            check=False,
        )
    assert len(list(tmp_root.glob("day_*/shot_*.jpg"))) >= 100, f"Insufficient sacred dawn visuals in {tmp_root}"
    return tmp_root


def _select_tradition_shots(dawn_root: Path, series: str, day_num: int, ep_key: str) -> list[Path]:
    rng = random.Random(hashlib.sha256(f"{ep_key}_2line_v2".encode()).hexdigest())
    if series == "thiruppavai":
        own_indices = range(1, 7)
        day_order = [day_num] + [d for d in range(1, 31) if d != day_num]
        pool_indices = range(1, 7)
    elif series == "thiruvembavai":
        own_indices = range(7, 12)
        saiva_first = [d for d in range(1, 21) if d != day_num] + list(range(21, 31))
        day_order = [day_num] + saiva_first
        pool_indices = range(7, 12)
    else:
        own_indices = range(7, 12)
        saiva_first = [d for d in range(21, 31) if d != day_num] + list(range(1, 21))
        day_order = [day_num] + saiva_first
        pool_indices = range(7, 12)

    own_shots: list[Path] = []
    other_shots: list[Path] = []
    for d in day_order:
        ddir = dawn_root / f"day_{d:02d}"
        idxs = own_indices if d == day_num else pool_indices
        for s_i in idxs:
            p = ddir / f"shot_{s_i:02d}.jpg"
            if p.exists() and p.stat().st_size >= 30_000:
                if d == day_num:
                    own_shots.append(p)
                else:
                    other_shots.append(p)
    need = max(0, 16 - len(own_shots))
    chosen_others = rng.sample(other_shots, need) if len(other_shots) >= need else other_shots[:need]
    shots = (own_shots + chosen_others)[:16]
    assert len(shots) == 16, f"Expected 16 tradition-pure shots for {ep_key}, got {len(shots)}"
    return shots


def _colab_bin() -> list[str]:
    b = os.environ.get("COLAB_CLI_BIN") or shutil.which("colab") or "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
    parts = [b]
    if os.environ.get("COLAB_CLI_AUTH"):
        parts.extend(["--auth", os.environ["COLAB_CLI_AUTH"].strip()])
    return parts


def _run_colab(args: list[str], timeout_s: int = 300) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "COLAB_CLI_ASSIGN_RETRIES": os.environ.get("COLAB_CLI_ASSIGN_RETRIES", "1"),
        "COLAB_CLI_RETRY_BACKOFF": os.environ.get("COLAB_CLI_RETRY_BACKOFF", "5"),
    }
    return subprocess.run(_colab_bin() + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout_s, env=env)


def _parse_sessions(out: str) -> set[str]:
    ids = set()
    for ln in out.splitlines():
        m = re.match(r"^\s*\[?([A-Za-z0-9_-]{4,64})\]?", ln)
        if m and m.group(1).lower() not in {"session", "active", "status", "there", "running", "assigned", "runtime", "colab"}:
            ids.add(m.group(1))
    return ids


def _ensure_studio_repo() -> Path:
    if (STUDIO_DIR / "src" / "TamilDailyLifeDynamicScene.tsx").exists():
        return STUDIO_DIR
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    tar_p = Path("/tmp/tamil_lyric_studio_code.tar.gz")
    subprocess.run(["rclone", "copyto", "gdrive:GuruKulaDesam/Tools/tamil_lyric_studio_code.tar.gz", str(tar_p)], check=True)
    subprocess.run(["tar", "-xzf", str(tar_p), "-C", str(STUDIO_DIR)], check=True)
    assert (STUDIO_DIR / "src" / "TamilDailyLifeDynamicScene.tsx").exists(), f"Missing TamilDailyLifeDynamicScene.tsx in {STUDIO_DIR}"
    return STUDIO_DIR


def _concat_with_silence(wav_a: Path, gap_sec: float, wav_b: Path, out_wav: Path) -> None:
    fc = (
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo[a];"
        f"aevalsrc=0:channel_layout=stereo:sample_rate=48000:d={gap_sec:.3f}[g];"
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo[b];"
        f"[a][g][b]concat=n=3:v=0:a=1[out]"
    )
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-i", str(wav_a), "-i", str(wav_b), "-filter_complex", fc, "-map", "[out]", "-c:a", "pcm_s16le", str(out_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )


def _repair_incomplete_published_entries(
    reg: dict[str, Any],
    catalog_by_key: dict[str, dict[str, Any]],
    gkd_clients: list[tuple[str, Any]],
    dawn_root: Path,
    work_root: Path,
    excluded_series: set[str] | None = None,
) -> None:
    excl = excluded_series or set()
    pub = reg.get("published", {})
    for ep_key, rec in list(pub.items()):
        if rec.get("channel_id") != GKD_CHANNEL_ID:
            continue
        cat_item = catalog_by_key.get(ep_key)
        if not cat_item or cat_item.get("series") in excl:
            continue
        vid = rec.get("video_id")
        if not vid:
            continue

        series = cat_item["series"]
        is_private_saiva_wrong_time = (
            rec.get("privacyStatus") == "private"
            and "T12:30:00Z" in str(rec.get("publishAt") or "")
        )
        needs_meta = ("title" in rec and len(rec.get("title") or "") < 25) or is_private_saiva_wrong_time
        needs_thumb = rec.get("thumbnail_set") is False
        needs_playlist = not rec.get("playlist_id")
        if not (needs_meta or needs_thumb or needs_playlist):
            continue

        print(f"[Repair] Checking {ep_key} ({vid}): meta={needs_meta}, thumb={needs_thumb}, pl={needs_playlist}", flush=True)
        if needs_meta:
            safe_title = format_safe_yt_title(cat_item["yt_title"])
            desc = build_clean_description(series, cat_item)
            snippet_body = {
                "title": safe_title,
                "description": desc,
                "tags": [series, "Margazhi", "Thiruvasagam", "Thiruppavai", "GuruKulaDesam", "Thamarai Nagarajan", cat_item["title"]],
                "categoryId": "22",
                "defaultLanguage": "ta",
                "defaultAudioLanguage": "ta",
            }
            update_parts = "snippet"
            update_body: dict[str, Any] = {"id": vid, "snippet": snippet_body}
            if is_private_saiva_wrong_time:
                dt_sched = datetime.datetime.fromisoformat(cat_item["publish_at_ist"])
                pub_utc = dt_sched.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                update_parts = "snippet,status"
                update_body["status"] = {
                    "privacyStatus": "private",
                    "publishAt": pub_utc,
                    "selfDeclaredMadeForKids": False,
                    "containsSyntheticMedia": True,
                }
            for tname, yt in gkd_clients:
                try:
                    yt.videos().update(part=update_parts, body=update_body).execute(num_retries=3)
                    rec["title"] = safe_title
                    if is_private_saiva_wrong_time:
                        rec["publishAt"] = update_body["status"]["publishAt"]
                    save_registry(reg)
                    print(f"  [Repair Meta OK] {ep_key} via {tname}: {safe_title[:55]} | pubAt={rec.get('publishAt')}", flush=True)
                    break
                except HttpError as he:
                    if "quotaExceeded" in str(he):
                        continue
                    print(f"  [Repair Meta Warn {tname}] {he}", flush=True)
                    break
                except OSError as oe:
                    print(f"  [Repair Meta Warn {tname}] transient socket error: {oe}", flush=True)
                    continue

        if needs_thumb:
            shot_idx = 1 if series == "thiruppavai" else 7
            hero_jpg = dawn_root / f"day_{int(cat_item['day']):02d}" / f"shot_{shot_idx:02d}.jpg"
            ep_work = work_root / ep_key
            ep_work.mkdir(parents=True, exist_ok=True)
            thumb_jpg = ep_work / f"{ep_key}_2Line_Thumbnail_v2.jpg"
            if not thumb_jpg.exists() and hero_jpg.exists():
                render_v2_poster_from_bg(hero_jpg, thumb_jpg, cat_item["badge_ta"], cat_item["title"])
            if thumb_jpg.exists():
                for tname, yt in gkd_clients:
                    try:
                        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_jpg), mimetype="image/jpeg")).execute(num_retries=3)
                        rec["thumbnail_set"] = True
                        save_registry(reg)
                        print(f"  [Repair Thumb OK] {ep_key} via {tname}", flush=True)
                        break
                    except HttpError as he:
                        if "quotaExceeded" in str(he):
                            continue
                        print(f"  [Repair Thumb Warn {tname}] {he}", flush=True)
                        break
                    except OSError as oe:
                        print(f"  [Repair Thumb Warn {tname}] transient socket error: {oe}", flush=True)
                        continue

        if needs_playlist and series in PLAYLISTS:
            pl_cfg = PLAYLISTS[series]
            pl_id = ensure_playlist(gkd_clients, pl_cfg["title"], pl_cfg["description"])
            if pl_id and add_video_to_playlist(gkd_clients, pl_id, vid):
                rec["playlist_id"] = pl_id
                save_registry(reg)


def build_and_schedule_batch(
    max_episodes: int = 6,
    days_ahead: int = 30,
    dry_run: bool = False,
    target_keys: list[str] | None = None,
    repair_only: bool = False,
    upload_archived_only: bool = False,
    exclude_series: set[str] | None = None,
    colab_sid: str = "gkd_margazhi_2line_gpu",
    work_dir: str = "/tmp/lotusnaga_batch_work",
    colab_rounds: int = 3,
) -> list[dict[str, Any]]:
    reg = load_registry()
    published = reg.get("published", {})
    today_ist = datetime.datetime.now(IST).date()
    cutoff = today_ist + datetime.timedelta(days=days_ahead)
    excl = exclude_series if exclude_series is not None else set()

    catalog = load_all_60_catalog()
    catalog_by_key = {x["key"]: x for x in catalog}
    key_set = {k.strip() for k in (target_keys or []) if k.strip()}
    pending = []
    for item in catalog:
        if item["series"] in excl:
            continue
        if item["key"] in published:
            continue
        if key_set:
            if item["key"] in key_set:
                pending.append(item)
        else:
            ep_date = datetime.date.fromisoformat(item["date"])
            if ep_date <= cutoff:
                pending.append(item)

    pending.sort(key=lambda x: (x["date"], 0 if x["series"] == "thiruppavai" else 1, int(x["verse_num"])))
    if dry_run:
        batch = pending[:max_episodes]
        print(f"[Queue] Total pending <= {cutoff} (excl={sorted(excl)}): {len(pending)} | Selected batch: {[x['key'] for x in batch]}")
        return []

    gkd_clients = get_gkd_clients(allow_empty=True)
    quota_exhausted = not bool(gkd_clients)

    work_root = Path(work_dir)
    work_root.mkdir(parents=True, exist_ok=True)
    dawn_root = _sync_sacred_dawn_visuals()
    if not quota_exhausted:
        _repair_incomplete_published_entries(reg, catalog_by_key, gkd_clients, dawn_root, work_root, excluded_series=excl)
    if repair_only or not pending:
        return []

    def _publish_episode(item: dict[str, Any], ep_key: str, final_mp4: Path, thumb_jpg: Path, archive_first: bool = False) -> dict[str, Any]:
        if archive_first:
            prepend_random_logo_intro(final_mp4)
            gdrive_dst = f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/LotusNaga_Margazhi_Archive/{ep_key}"
            subprocess.run(["rclone", "copyto", str(final_mp4), f"{gdrive_dst}/{final_mp4.name}"], check=False)
            subprocess.run(["rclone", "copyto", str(thumb_jpg), f"{gdrive_dst}/{thumb_jpg.name}"], check=False)

        yt_title = (
            item["yt_title"]
            .replace("தமிழர் பண்பாடு", "குரு குல தேசம்")
            .replace("@TamilDailyLife", "@guru-kula-desam")
            .replace("@lotusnaga", "@guru-kula-desam")
        )
        desc = build_clean_description(item["series"], item)
        pub_at = None if (int(item["day"]) == 1 and item["series"] in ("thiruppavai", "thiruvembavai")) else item["publish_at_ist"]
        rec = upload_and_schedule_video(
            clients=gkd_clients,
            mp4_path=final_mp4,
            thumb_path=thumb_jpg,
            title=yt_title,
            description=desc,
            tags=[item["series"], "Margazhi", "Thiruvasagam", "Thiruppavai", "GuruKulaDesam", "Thamarai Nagarajan", item["title"]],
            playlist_key=item["series"],
            publish_at_ist=pub_at,
            channel_id=GKD_CHANNEL_ID,
        )
        rec["key"] = ep_key
        rec["series"] = item["series"]
        rec["date"] = item["date"]
        latest_reg = load_registry()
        latest_reg.setdefault("published", {})[ep_key] = rec
        save_registry(latest_reg)
        reg.setdefault("published", {})[ep_key] = rec
        return rec

    lsf_res = subprocess.run(
        ["rclone", "lsf", "-R", "--files-only", "gdrive:GuruKulaDesam/Assets/tamil-daily-life/LotusNaga_Margazhi_Archive"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=90, check=False,
    )
    drive_files = {ln.strip() for ln in lsf_res.stdout.splitlines() if ln.strip()}
    drive_cached_keys = {
        it["key"] for it in pending
        if f"{it['key']}/{it['key']}_2Line_Master.mp4" in drive_files
        and f"{it['key']}/{it['key']}_2Line_Thumbnail_v2.jpg" in drive_files
    }
    archived_pending = [it for it in pending if it["key"] in drive_cached_keys]
    unrendered_pending = [it for it in pending if it["key"] not in drive_cached_keys]

    published_recs: list[dict[str, Any]] = []
    if not quota_exhausted and archived_pending:
        for item in archived_pending[: max_episodes * 2]:
            ep_key = item["key"]
            ep_work = work_root / ep_key
            ep_work.mkdir(parents=True, exist_ok=True)
            gdrive_dst = f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/LotusNaga_Margazhi_Archive/{ep_key}"
            subprocess.run(["rclone", "copy", gdrive_dst, str(ep_work)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            arch_mp4 = ep_work / f"{ep_key}_2Line_Master.mp4"
            arch_thumb = ep_work / f"{ep_key}_2Line_Thumbnail_v2.jpg"
            if not (arch_mp4.exists() and arch_mp4.stat().st_size > 2_000_000 and arch_thumb.exists()):
                unrendered_pending.append(item)
                continue
            print(f"[Archive Hit] Uploading pre-rendered {arch_mp4.name} from Google Drive.", flush=True)
            try:
                published_recs.append(_publish_episode(item, ep_key, arch_mp4, arch_thumb, archive_first=False))
            except QuotaExhaustedError:
                print("[Quota] Daily YouTube upload quota reached; pre-archived MP4s stay queued on Drive for next window.", flush=True)
                quota_exhausted = True
                break

    unrendered_pending.sort(key=lambda x: (x["date"], 0 if x["series"] == "thiruppavai" else 1, int(x["verse_num"])))
    if upload_archived_only:
        print(
            f"[Upload-Only Mode] Total pending: {len(pending)} | Pre-archived remaining: {len(archived_pending)} "
            f"| Unrendered skipped (no scheduled rendering): {len(unrendered_pending)}",
            flush=True,
        )
        return published_recs

    render_batch = unrendered_pending if key_set else unrendered_pending[:max_episodes]
    print(
        f"[Queue] Total pending: {len(pending)} | Pre-archived waiting upload: {len(archived_pending)} "
        f"| Unrendered: {len(unrendered_pending)} | GKD tokens active: {len(gkd_clients)} "
        f"| Render batch: {[x['key'] for x in render_batch]}",
        flush=True,
    )
    if not render_batch:
        return published_recs

    prepared: list[dict[str, Any]] = []
    timelines_in: dict[str, Any] = {}
    stems_16k_dir = work_root / "stems_16k"
    stems_16k_dir.mkdir(parents=True, exist_ok=True)
    studio = _ensure_studio_repo()
    studio_pub = studio / "public"

    api_key = _load_elevenlabs_key()
    stems_dir = Path(os.environ.get("GKD_STEMS_DIR") or "/tmp/lotusnaga_stems")
    cues = _ensure_cues(stems_dir)
    dawn_root = _sync_sacred_dawn_visuals()

    for item in render_batch:
        ep_key = item["key"]
        ep_work = work_root / ep_key
        ep_work.mkdir(parents=True, exist_ok=True)

        rec_lines = item["recitation"]
        meaning_pairs = item["meaning_pairs"]
        assert len(meaning_pairs) == 4, f"Missing 4 meaning_pairs for {ep_key}"

        # Section 1: Intro
        intro_wav = ep_work / "s1_intro.wav"
        if not intro_wav.exists():
            _synth_gen1(item["intro"], intro_wav, api_key)
        intro_dur = _dur_of(intro_wav)

        # Sections 2..5: 4 pairs of (2-line verse + 0.45s gap + immediate 2-line meaning)
        pair_meta: list[dict[str, Any]] = []
        section_wavs: list[Path] = [intro_wav]
        gap_sec = 0.45
        for p_i in range(4):
            l1 = rec_lines[p_i * 2].strip()
            l2 = rec_lines[p_i * 2 + 1].strip()
            m_txt = meaning_pairs[p_i].strip()
            pv = ep_work / f"pair_{p_i+1}_verse.wav"
            pm = ep_work / f"pair_{p_i+1}_meaning.wav"
            pc = ep_work / f"s{p_i+2}_pair{p_i+1}.wav"
            if not pv.exists():
                _synth_gen1(f"{l1}\n{l2}", pv, api_key)
            if not pm.exists():
                _synth_gen1(m_txt, pm, api_key)
            if not pc.exists():
                _concat_with_silence(pv, gap_sec, pm, pc)
            vd_verse = round(_dur_of(pv), 3)
            vd_mean = round(_dur_of(pm), 3)
            section_wavs.append(pc)
            pair_meta.append({
                "idx": p_i + 1,
                "l1": l1,
                "l2": l2,
                "meaning": m_txt,
                "sents": _prose_to_sentences(m_txt),
                "verse_dur": vd_verse,
                "meaning_dur": vd_mean,
                "meaning_wav_src": pm,
                "verse_badge": f"{item['badge_ta']} • வரிகள் {p_i*2+1}–{p_i*2+2}",
                "meaning_badge": f"வரிகள் {p_i*2+1}–{p_i*2+2} • எளிய பொருள்",
            })

        # Section 6: Takeaway / Final Action Summary
        take_wav = ep_work / "s6_takeaway.wav"
        if not take_wav.exists():
            _synth_gen1(item["takeaway"], take_wav, api_key)
        take_dur = _dur_of(take_wav)
        section_wavs.append(take_wav)

        bedded: list[Path] = []
        for s_i, vp in enumerate(section_wavs):
            vd = _dur_of(vp)
            vb = ep_work / f"vo_bedded_{s_i+1}.wav"
            off = (s_i * 11.0) % 40.0
            fc = f"[0:a]apad=pad_dur=0.25,atrim=0:{vd+0.25:.3f},asetpts=PTS-STARTPTS[v];[1:a]aloop=loop=-1:size=2e+09,atrim={off}:{off+vd+0.25:.3f},asetpts=PTS-STARTPTS,volume=0.068,afade=t=in:st=0:d=0.35,afade=t=out:st={max(0.1, vd-0.2):.3f}:d=0.45[b];[v][b]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(vp), "-i", str(cues["bg"]), "-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(vb)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            bedded.append(vb)

        seq = [
            (cues["intro"], 0.85),
            (bedded[0], 0.45),
            (cues["inter_a"], 0.45),
            (bedded[1], 0.25),
            (bedded[2], 0.45),
            (cues["inter_b"], 0.45),
            (bedded[3], 0.25),
            (bedded[4], 0.45),
            (cues["inter_a"], 0.45),
            (bedded[5], 1.05),
            (cues["outro"], 0.0),
        ]
        cur_t, sec_starts = 0.0, []
        for sq_i, (p, xf) in enumerate(seq):
            if sq_i in (1, 3, 4, 6, 7, 9):
                sec_starts.append(round(cur_t, 3))
            cur_t += _dur_of(p) - xf

        inputs, fc_chain, prev = [], [], "[0:a]"
        for p, _ in seq:
            inputs.extend(["-i", str(p)])
        for i in range(1, len(seq)):
            lbl = f"[m{i}]" if i < len(seq) - 1 else "[pre]"
            fc_chain.append(f"{prev}[{i}:a]acrossfade=d={seq[i-1][1]}:c1=tri:c2=tri{lbl};")
            prev = lbl
        fc_chain.append("[pre]loudnorm=I=-14:TP=-1.5:LRA=9[out]")
        master_wav = ep_work / f"{ep_key}.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-y", *inputs, "-filter_complex", "".join(fc_chain), "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(master_wav)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        total_dur = _dur_of(master_wav)

        opus_rel = f"audio/{ep_key}.opus"
        opus_p = studio_pub / opus_rel
        opus_p.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(master_wav), "-c:a", "libopus", "-b:a", "192k", str(opus_p)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        spec_name = f"{ep_key}_spectrum.bin"
        _extract_spectrum(master_wav, studio_pub / spec_name)

        chosen = _select_tradition_shots(dawn_root, item["series"], int(item["day"]), ep_key)
        shot_dir = studio_pub / ep_key
        shot_dir.mkdir(parents=True, exist_ok=True)
        for s_i, src_im in enumerate(chosen, start=1):
            im = Image.open(src_im).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
            im.save(shot_dir / f"shot_{s_i:02d}.jpg", "JPEG", quality=90, optimize=True)

        thumb_jpg = ep_work / f"{ep_key}_2Line_Thumbnail_v2.jpg"
        render_v2_poster_from_bg(shot_dir / "shot_01.jpg", thumb_jpg, item["badge_ta"], item["title"])

        # Build stem_manifest for Whisper alignment
        stem_manifest = []
        # 1. Intro stem
        intro_16k = f"{ep_key}_s1_intro.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(intro_wav), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(stems_16k_dir / intro_16k)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        intro_sents = _prose_to_sentences(item["intro"])
        tot_ic = max(1, sum(len(x) for x in intro_sents))
        fb_intro, acc_t = [], 0.05
        for raw_s in intro_sents:
            ds = max(1.0, (len(raw_s) / tot_ic) * (intro_dur - 0.1))
            fb_intro.append({"startSec": round(sec_starts[0] + acc_t, 2), "endSec": round(sec_starts[0] + min(intro_dur - 0.05, acc_t + ds), 2), "badge": f"{item['badge_ta']} • அறிமுகம்", "isDialogue": False, "line1": raw_s, "line2": ""})
            acc_t += ds
        stem_manifest.append({"sec_id": "s1_intro", "is_pair": False, "badge": f"{item['badge_ta']} • அறிமுகம்", "stem_wav": intro_16k, "master_offset": sec_starts[0], "stem_dur": round(intro_dur, 3), "sentences": intro_sents, "fallback_caps": fb_intro})

        # 2..5. Pair stems
        for p_i, pm_info in enumerate(pair_meta):
            mw_name = f"{ep_key}_pair_{p_i+1}_meaning.wav"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(pm_info["meaning_wav_src"]), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(stems_16k_dir / mw_name)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            m_off = sec_starts[p_i + 1] + pm_info["verse_dur"] + gap_sec
            sents = pm_info["sents"]
            tot_mc = max(1, sum(len(x) for x in sents))
            fb_m, acc_t = [], 0.04
            for raw_s in sents:
                ds = max(1.0, (len(raw_s) / tot_mc) * (pm_info["meaning_dur"] - 0.1))
                fb_m.append({"startSec": round(m_off + acc_t, 2), "endSec": round(m_off + min(pm_info["meaning_dur"] - 0.05, acc_t + ds), 2), "badge": pm_info["meaning_badge"], "isDialogue": False, "line1": raw_s, "line2": ""})
                acc_t += ds
            stem_manifest.append({
                "sec_id": f"s{p_i+2}_pair{p_i+1}",
                "is_pair": True,
                "master_offset": sec_starts[p_i + 1],
                "verse_dur": pm_info["verse_dur"],
                "gap_sec": gap_sec,
                "verse_badge": pm_info["verse_badge"],
                "verse_line1": pm_info["l1"],
                "verse_line2": pm_info["l2"],
                "meaning_wav": mw_name,
                "meaning_dur": pm_info["meaning_dur"],
                "meaning_badge": pm_info["meaning_badge"],
                "sentences": sents,
                "fallback_caps": fb_m,
            })

        # 6. Takeaway stem
        take_16k = f"{ep_key}_s6_takeaway.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(take_wav), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(stems_16k_dir / take_16k)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        take_sents = _prose_to_sentences(item["takeaway"])
        tot_tc = max(1, sum(len(x) for x in take_sents))
        fb_take, acc_t = [], 0.05
        for raw_s in take_sents:
            ds = max(1.0, (len(raw_s) / tot_tc) * (take_dur - 0.1))
            fb_take.append({"startSec": round(sec_starts[5] + acc_t, 2), "endSec": round(sec_starts[5] + min(take_dur - 0.05, acc_t + ds), 2), "badge": "நம் வீட்டு வாழ்வியல் செய்தி", "isDialogue": False, "line1": raw_s, "line2": ""})
            acc_t += ds
        stem_manifest.append({"sec_id": "s6_takeaway", "is_pair": False, "badge": "நம் வீட்டு வாழ்வியல் செய்தி", "stem_wav": take_16k, "master_offset": sec_starts[5], "stem_dur": round(take_dur, 3), "sentences": take_sents, "fallback_caps": fb_take})

        alloc = [2, 3, 3, 3, 3, 2]
        spans = [
            (0.0, sec_starts[1] - 1.5),
            (sec_starts[1] - 1.5, sec_starts[2]),
            (sec_starts[2], sec_starts[3] - 1.5),
            (sec_starts[3] - 1.5, sec_starts[4]),
            (sec_starts[4], sec_starts[5] - 1.5),
            (sec_starts[5] - 1.5, total_dur),
        ]
        shots, sn = [], 1
        for (a, b), k in zip(spans, alloc):
            for j in range(k):
                shots.append({"shotNum": sn, "startSec": round(a + (j / k) * (b - a), 2), "endSec": round(a + ((j + 1) / k) * (b - a), 2), "camPreset": ((sn - 1) * 3) % 8})
                sn += 1

        is_vaishnava = item["series"] == "thiruppavai"
        closing_l1 = "வாழ்க வளமுடன்!" if is_vaishnava else "திருச்சிற்றம்பலம்!"
        closing_l2 = "ஓம் நமோ நாராயணாய!" if is_vaishnava else "சிவாயநம!"
        tl = {
            "ep_key": ep_key,
            "titlePillText": f"{item['badge_ta']} • {item['title']}",
            "durationSec": round(total_dur, 2),
            "audioFile": opus_rel,
            "spectrumFile": spec_name,
            "shotsFolder": ep_key,
            "shots": shots,
            "openingBadge": "குரு குல தேசம் • மார்கழி தரிசனம்",
            "openingLine1": f"{item['badge_ta']} • {item['title']}",
            "openingLine2": rec_lines[0],
            "closingCap": {"startSec": round(total_dur - 9.8, 2), "endSec": round(total_dur - 1.2, 2), "badge": "குரு குல தேசம் • மார்கழி ஆசீர்வாதம்", "isDialogue": False, "line1": closing_l1, "line2": closing_l2},
            "stem_manifest": stem_manifest,
        }
        timelines_in[ep_key] = tl
        prepared.append({"item": item, "ep_key": ep_key, "ep_work": ep_work, "master_wav": master_wav, "thumb_jpg": thumb_jpg, "tl": tl})

    if not prepared:
        return published_recs

    existing = _parse_sessions(_run_colab(["sessions"], 60).stdout)
    sid = colab_sid
    allocated = sid in existing
    for round_idx in range(1, max(1, colab_rounds) + 1):
        if allocated:
            break
        for gpu_args in (["new", "--gpu", "t4", "--high-mem", "-s", sid], ["new", "--gpu", "t4", "-s", sid], ["new", "--gpu", "l4", "-s", sid]):
            try:
                r = _run_colab(gpu_args, 240)
                print(f"[Colab New round={round_idx}] {' '.join(gpu_args)} -> rc={r.returncode}", flush=True)
            except subprocess.TimeoutExpired:
                print(f"[Colab New Timeout] {' '.join(gpu_args)}", flush=True)
            sess_out = _run_colab(["sessions"], 60).stdout
            if sid in _parse_sessions(sess_out):
                allocated = True
                break
        if not allocated and round_idx < max(1, colab_rounds):
            print(f"[Colab Busy] Round {round_idx}/{colab_rounds} failed; waiting 60s before retry...", flush=True)
            time.sleep(60)
    if not allocated:
        print("[Colab Busy] All 3 Colab account runtimes are currently in use by sibling jobs; deferring render to next cron run.", flush=True)
        return published_recs
    try:
        code_tar = work_root / "studio_code.tar.gz"
        with tarfile.open(code_tar, "w:gz") as tf:
            for fn in ("package.json", "package-lock.json", "tsconfig.json", "remotion.config.ts"):
                if (studio / fn).exists():
                    tf.add(studio / fn, arcname=fn)
            tf.add(studio / "src", arcname="src")
            if (studio_pub / "fonts").exists():
                tf.add(studio_pub / "fonts", arcname="public/fonts")
            if (studio_pub / "GuruKulaDesam.png").exists():
                tf.add(studio_pub / "GuruKulaDesam.png", arcname="public/GuruKulaDesam.png")
        _run_colab(["upload", "-s", sid, str(code_tar), "/content/studio_code.tar.gz"], 180)

        (work_root / "timelines_in.json").write_text(json.dumps(timelines_in, ensure_ascii=False, indent=2), encoding="utf-8")
        stems_tar = work_root / "stems_in.tar.gz"
        with tarfile.open(stems_tar, "w:gz") as tf:
            tf.add(work_root / "timelines_in.json", arcname="stems_in/timelines_in.json")
            for sf_p in stems_16k_dir.glob("*.wav"):
                tf.add(sf_p, arcname=f"stems_in/{sf_p.name}")
        _run_colab(["upload", "-s", sid, str(stems_tar), "/content/stems_in.tar.gz"], 180)
        (work_root / "remote_whisper.py").write_text(REMOTE_WHISPER_SCRIPT, encoding="utf-8")
        _run_colab(["upload", "-s", sid, str(work_root / "remote_whisper.py"), "/content/remote_whisper.py"], 60)
        time.sleep(3)

        boot_py = work_root / "boot.py"
        boot_py.write_text(
            """import glob, os, subprocess, sys
def run(cmd):
    p = subprocess.Popen(["bash", "-lc", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for ln in p.stdout: print(ln, end="", flush=True)
    if p.wait() != 0: raise RuntimeError(f"Failed: {cmd}")
run("apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq fonts-noto-core fonts-taml fonts-indic fonts-deva fonts-noto-cjk fonts-noto-hinted && fc-cache -f -v >/dev/null && fc-list :lang=ta family | grep -i tamil")
run("DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libpangocairo-1.0-0 libxshmfence1 libasound2t64")
run("mkdir -p /content/studio && cd /content/studio && tar -xzf /content/studio_code.tar.gz && (npm ci --prefer-offline || npm install)")
run("mkdir -p /content && tar -xzf /content/stems_in.tar.gz -C /content && pip install -q faster-whisper nvidia-cublas-cu12 nvidia-cudnn-cu12")
import site as _site
_sp = _site.getsitepackages()[0]
os.environ["LD_LIBRARY_PATH"] = f"{_sp}/nvidia/cublas/lib:{_sp}/nvidia/cudnn/lib:" + os.environ.get("LD_LIBRARY_PATH", "")
subprocess.run([sys.executable, "/content/remote_whisper.py"], check=True)
print("BOOT_AND_WHISPER_OK", flush=True)
""",
            encoding="utf-8",
        )
        res_b = _run_colab(["exec", "-s", sid, "-f", str(boot_py), "--timeout", "1800"], 1840)
        print(res_b.stdout[-2500:], flush=True)
        assert "BOOT_AND_WHISPER_OK" in res_b.stdout, res_b.stdout[-800:]
        time.sleep(2)
        dl_cap = None
        for _ in range(3):
            dl_cap = _run_colab(["download", "-s", sid, "/content/aligned_captions_out.json", str(work_root / "aligned_captions_out.json")], 90)
            if dl_cap.returncode == 0 and (work_root / "aligned_captions_out.json").exists():
                break
            time.sleep(3)
        assert (work_root / "aligned_captions_out.json").exists(), f"Download aligned_captions_out.json failed: {dl_cap.stdout if dl_cap else ''}"
        aligned_all = json.loads((work_root / "aligned_captions_out.json").read_text(encoding="utf-8"))

        proof_done = False
        for p_obj in prepared:
            ep_key = p_obj["ep_key"]
            item = p_obj["item"]
            tl = p_obj["tl"]
            ep_work = p_obj["ep_work"]
            gdrive_dst = f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/LotusNaga_Margazhi_Archive/{ep_key}"
            chk = subprocess.run(["rclone", "lsf", gdrive_dst, "--include", f"{ep_key}_2Line_Master.mp4"], capture_output=True, text=True)
            if chk.returncode == 0 and f"{ep_key}_2Line_Master.mp4" in chk.stdout:
                print(f"[Skip Already Archived] {ep_key}_2Line_Master.mp4 already on Google Drive.", flush=True)
                continue
            props = {
                "titlePillText": tl["titlePillText"],
                "audioFile": tl["audioFile"],
                "spectrumFile": tl["spectrumFile"],
                "shotsFolder": tl["shotsFolder"],
                "fontFamily": "Noto Sans Tamil",
                "shots": tl["shots"],
                "captions": aligned_all[ep_key],
            }
            props_p = ep_work / f"props_{ep_key}.json"
            props_p.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
            atar = ep_work / f"{ep_key}_assets.tar.gz"
            with tarfile.open(atar, "w:gz") as tf:
                tf.add(studio_pub / tl["audioFile"], arcname=f"public/{tl['audioFile']}")
                tf.add(studio_pub / tl["spectrumFile"], arcname=f"public/{tl['spectrumFile']}")
                for idx in range(1, 17):
                    tf.add(studio_pub / ep_key / f"shot_{idx:02d}.jpg", arcname=f"public/{ep_key}/shot_{idx:02d}.jpg")
            _run_colab(["upload", "-s", sid, str(atar), f"/content/{ep_key}_assets.tar.gz"], 180)
            _run_colab(["upload", "-s", sid, str(props_p), f"/content/props_{ep_key}.json"], 60)
            time.sleep(2)

            if not proof_done:
                proof_py = ep_work / "proof_still.py"
                proof_py.write_text(
                    f"""import subprocess
subprocess.run("cd /content/studio && tar -xzf /content/{ep_key}_assets.tar.gz", shell=True, check=True)
subprocess.run("cd /content/studio && ./node_modules/.bin/remotion still TamilDailyLifeDynamic /content/proof_still.png --props=/content/props_{ep_key}.json --frame=450 --gl=angle", shell=True, check=True)
print("PROOF_STILL_OK", flush=True)
""",
                    encoding="utf-8",
                )
                pr_still = _run_colab(["exec", "-s", sid, "-f", str(proof_py), "--timeout", "240"], 260)
                assert "PROOF_STILL_OK" in pr_still.stdout, pr_still.stdout[-800:]
                _run_colab(["download", "-s", sid, "/content/proof_still.png", str(work_root / "proof_still.png")], 90)
                proof_done = True

            render_py = ep_work / f"render_{ep_key}.py"
            render_py.write_text(
                f"""import os, subprocess
subprocess.run("cd /content/studio && tar -xzf /content/{ep_key}_assets.tar.gz", shell=True, check=True)
conc = min(12, max(1, os.cpu_count() or 2))
cmd = f"cd /content/studio && nohup ./node_modules/.bin/remotion render TamilDailyLifeDynamic /content/{ep_key}_raw.mp4 --props=/content/props_{ep_key}.json --gl=angle --concurrency={{conc}} </dev/null >/content/render_{ep_key}.log 2>&1 & sleep 2"
subprocess.run(cmd, shell=True, check=True)
print("LAUNCHED_OK", conc, flush=True)
""",
                encoding="utf-8",
            )
            _run_colab(["exec", "-s", sid, "-f", str(render_py), "--timeout", "60"], 90)
            poll_py = ep_work / f"poll_{ep_key}.py"
            poll_py.write_text(
                f"import os, pathlib\nt=pathlib.Path('/content/render_{ep_key}.log').read_text(errors='ignore') if os.path.exists('/content/render_{ep_key}.log') else ''\n"
                f"lines=[x.strip() for x in t.splitlines() if x.strip()]\nprint('LAST:', lines[-1] if lines else 'waiting...')\n"
                f"if os.path.exists('/content/{ep_key}_raw.mp4') and os.path.getsize('/content/{ep_key}_raw.mp4')>2_000_000 and any('{ep_key}_raw.mp4' in x for x in lines[-5:]): print('DONE_SENTINEL')\n",
                encoding="utf-8",
            )
            while True:
                time.sleep(30)
                try:
                    pr = _run_colab(["exec", "-s", sid, "-f", str(poll_py), "--timeout", "75"], 95).stdout
                except subprocess.TimeoutExpired:
                    continue
                if "DONE_SENTINEL" in pr:
                    break
            raw_mp4 = ep_work / f"{ep_key}_raw.mp4"
            _run_colab(["download", "-s", sid, f"/content/{ep_key}_raw.mp4", str(raw_mp4)], 360)
            final_mp4 = ep_work / f"{ep_key}_2Line_Master.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(raw_mp4), "-i", str(p_obj["master_wav"]), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(final_mp4)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            raw_mp4.unlink(missing_ok=True)

            prepend_random_logo_intro(final_mp4)
            gdrive_dst = f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/LotusNaga_Margazhi_Archive/{ep_key}"
            subprocess.run(["rclone", "copyto", str(final_mp4), f"{gdrive_dst}/{final_mp4.name}"], check=False)
            subprocess.run(["rclone", "copyto", str(p_obj["thumb_jpg"]), f"{gdrive_dst}/{p_obj['thumb_jpg'].name}"], check=False)
            if not quota_exhausted:
                try:
                    published_recs.append(_publish_episode(item, ep_key, final_mp4, p_obj["thumb_jpg"], archive_first=False))
                except QuotaExhaustedError as qe:
                    print(f"[Quota] {qe}; switching to pre-archive mode for remaining rendered episodes.", flush=True)
                    quota_exhausted = True
            else:
                print(f"[Archived] {final_mp4.name} saved to Google Drive Archive (ready for automatic 20:00 IST upload on quota reset).", flush=True)
        return published_recs
    finally:
        if sid not in PROTECTED_SESSIONS and sid not in existing:
            _run_colab(["stop", "-s", sid], 60)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-episodes", type=int, default=6)
    ap.add_argument("--days-ahead", type=int, default=30)
    ap.add_argument("--keys", default="", help="Optional comma-separated episode keys to build/schedule")
    ap.add_argument("--exclude-series", default="", help="Optional comma-separated series to exclude")
    ap.add_argument("--colab-sid", default="gkd_margazhi_2line_gpu", help="Colab session alias")
    ap.add_argument("--colab-rounds", type=int, default=3, help="Number of 60s retry rounds for Colab GPU provisioning")
    ap.add_argument("--work-dir", default="/tmp/lotusnaga_batch_work", help="Working directory for stems and tarballs")
    ap.add_argument("--repair-only", action="store_true", help="Repair incomplete YouTube metadata/thumbnails/playlists without rendering new episodes")
    ap.add_argument("--upload-archived-only", action="store_true", help="Only upload pre-rendered MP4s from Google Drive Archive (never trigger rendering)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    keys_list = [k.strip() for k in args.keys.split(",") if k.strip()] if args.keys else None
    excl_set = {s.strip() for s in args.exclude_series.split(",") if s.strip()}
    recs = build_and_schedule_batch(
        max_episodes=args.max_episodes,
        days_ahead=args.days_ahead,
        dry_run=args.dry_run,
        target_keys=keys_list,
        repair_only=args.repair_only,
        upload_archived_only=args.upload_archived_only,
        exclude_series=excl_set,
        colab_sid=args.colab_sid,
        work_dir=args.work_dir,
        colab_rounds=args.colab_rounds,
    )
    print("BATCH_COMPLETE:", json.dumps(recs, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

from lotusnaga_margazhi_pipeline import (  # noqa: E402
    GEN1_MODEL_ID,
    GKD_CHANNEL_ID,
    IST,
    LOCAL_TDL_ASSETS,
    PLAYLISTS,
    QuotaExhaustedError,
    STUDIO_DIR,
    VOICE_ID,
    build_clean_description,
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
    "chessv2", "chessv3", "bloom1", "a90cb1",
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

with open("/content/stems_in/timelines_in.json", "r", encoding="utf-8") as f:
    timelines = json.load(f)

out_timelines = {}
for ep_key, tl in timelines.items():
    total_dur = tl["durationSec"]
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
        wav_file = os.path.join("/content/stems_in", sm["stem_wav"])
        audio_arr = load_16k_mono(wav_file)
        dur = sm["stem_dur"]
        offset = sm["master_offset"]
        sents = sm["sentences"]
        is_pasuram = sm.get("is_pasuram", False)

        segments, _ = model.transcribe(audio_arr, language="ta", word_timestamps=True, vad_filter=True, vad_parameters={"min_silence_duration_ms": 200})
        w_list = [(float(w.start), float(w.end), len(w.word.strip()) or 1) for seg in segments for w in (seg.words or [])]

        if len(w_list) >= len(sents):
            total_w_chars = max(1, sum(c for _, _, c in w_list))
            w_cum, acc = [], 0
            for ws, we, wc in w_list:
                w_cum.append((acc / total_w_chars, (acc + wc) / total_w_chars, ws, we))
                acc += wc
            clean_sents = [s.replace(" | ", " ").strip() for s in sents]
            total_s_chars = max(1, sum(len(s) for s in clean_sents))
            s_acc, prev_end = 0, 0.05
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
                    t1 = max(t0 + 0.8, min(dur - 0.05, max(t1, dur - 0.2)))
                elif t1 <= t0 + 0.6:
                    t1 = min(dur - 0.1, t0 + max(1.0, (len(cs) / total_s_chars) * dur))
                prev_end = t1
                l1, l2 = raw_s.split(" | ", 1) if (is_pasuram and " | " in raw_s) else split_clauses_two_lines(raw_s)
                aligned_caps.append({"startSec": round(offset + t0, 2), "endSec": round(offset + t1, 2), "badge": sm["badge"], "isDialogue": False, "line1": l1.strip(), "line2": l2.strip()})
        else:
            aligned_caps.extend(sm["fallback_caps"])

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


def _sync_scene_pool(pool_dir: Path) -> list[Path]:
    pool_dir.mkdir(parents=True, exist_ok=True)
    imgs = sorted(list(pool_dir.glob("*.jpg")) + list(pool_dir.glob("*.png")))
    if len(imgs) < 40:
        subprocess.run(["rclone", "copy", "gdrive:GuruKulaDesam/Assets/Sacred_16x9_Scene_Pool", str(pool_dir), "--transfers", "12"], check=False)
        subprocess.run(["rclone", "copy", "gdrive:GuruKulaDesam/Assets/tamil-daily-life/gkd_editorial_artworks_pool", str(pool_dir), "--transfers", "12"], check=False)
        imgs = sorted(list(pool_dir.glob("*.jpg")) + list(pool_dir.glob("*.png")))
    assert len(imgs) >= 16, f"Need >= 16 scenes in pool, found {len(imgs)}"
    return imgs


def _colab_bin() -> list[str]:
    b = os.environ.get("COLAB_CLI_BIN") or shutil.which("colab") or "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
    parts = [b]
    if os.environ.get("COLAB_CLI_AUTH"):
        parts.extend(["--auth", os.environ["COLAB_CLI_AUTH"].strip()])
    return parts


def _run_colab(args: list[str], timeout_s: int = 300) -> subprocess.CompletedProcess[str]:
    return subprocess.run(_colab_bin() + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout_s)


def _parse_sessions(out: str) -> set[str]:
    ids = set()
    for ln in out.splitlines():
        m = re.match(r"^\s*\[?([A-Za-z0-9_-]{5,18})\]?", ln)
        if m and m.group(1).lower() not in {"session", "active", "status", "there", "running", "assigned", "runtime"}:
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


def _reconcile_gkd_playlists(
    gkd_clients: list[tuple[str, Any]],
    reg: dict[str, Any],
    catalog: list[dict[str, Any]],
) -> None:
    if not gkd_clients:
        return
    published = reg.setdefault("published", {})
    unpublished = [it for it in catalog if it["key"] not in published]
    if not unpublished:
        return
    playlist_titles = {cfg["title"].strip(): series for series, cfg in PLAYLISTS.items()}
    _, yt = gkd_clients[0]
    try:
        matched_playlists: list[tuple[str, str]] = []
        req = yt.playlists().list(part="snippet", mine=True, maxResults=50)
        while req is not None:
            resp = req.execute()
            for pl in resp.get("items", []):
                pl_t = pl["snippet"]["title"].strip()
                if pl_t in playlist_titles:
                    matched_playlists.append((pl["id"], playlist_titles[pl_t]))
            req = yt.playlists().list_next(req, resp)

        added = 0
        for pl_id, series in matched_playlists:
            series_unpub = [it for it in unpublished if it["series"] == series and it["key"] not in published]
            if not series_unpub:
                continue
            ireq = yt.playlistItems().list(part="snippet", playlistId=pl_id, maxResults=50)
            while ireq is not None:
                iresp = ireq.execute()
                for item in iresp.get("items", []):
                    sn = item.get("snippet", {})
                    vid = sn.get("resourceId", {}).get("videoId")
                    vtitle = sn.get("title", "")
                    if not vid or not vtitle:
                        continue
                    for cat_it in series_unpub:
                        if cat_it["key"] in published:
                            continue
                        prefix = cat_it["yt_title"].split(" | ", 1)[0].strip()
                        if (cat_it["badge_ta"] in vtitle and cat_it["title"] in vtitle) or (prefix and prefix in vtitle):
                            published[cat_it["key"]] = {
                                "video_id": vid,
                                "youtube_url": f"https://youtu.be/{vid}",
                                "studio_url": f"https://studio.youtube.com/video/{vid}/edit",
                                "channel_id": GKD_CHANNEL_ID,
                                "title": vtitle,
                                "playlist_id": pl_id,
                                "key": cat_it["key"],
                                "series": series,
                                "date": cat_it["date"],
                                "reconciled": True,
                            }
                            added += 1
                ireq = yt.playlistItems().list_next(ireq, iresp)
        if added:
            save_registry(reg)
            print(f"[Reconcile] Backfilled {added} episode(s) from @guru-kula-desam playlists into registry.", flush=True)
    except Exception as exc:
        print(f"[Reconcile Warn] {str(exc)[:160]}", flush=True)


def build_and_schedule_batch(max_episodes: int = 4, days_ahead: int = 30, dry_run: bool = False) -> list[dict[str, Any]]:
    reg = load_registry()
    reg["channel_id"] = GKD_CHANNEL_ID
    reg["handle"] = "@guru-kula-desam"
    today_ist = datetime.datetime.now(IST).date()
    cutoff = today_ist + datetime.timedelta(days=days_ahead)

    catalog = load_all_60_catalog()

    def _pending_sorted() -> list[dict[str, Any]]:
        pub = reg.get("published", {})
        items = [
            it for it in catalog
            if it["key"] not in pub and datetime.date.fromisoformat(it["date"]) <= cutoff
        ]
        items.sort(key=lambda x: (x["date"], x["series"], int(x["verse_num"])))
        return items

    pending = _pending_sorted()
    if dry_run or not pending:
        batch = pending[:max_episodes]
        print(f"[Queue] Total pending <= {cutoff}: {len(pending)} | Selected batch: {[x['key'] for x in batch]}")
        return []

    gkd_clients = get_gkd_clients(allow_empty=True)
    if not gkd_clients:
        print("[Quota] @guru-kula-desam is currently at daily YouTube quota. Exiting cleanly.", flush=True)
        return []

    _reconcile_gkd_playlists(gkd_clients, reg, catalog)
    pending = _pending_sorted()
    batch = pending[:max_episodes]
    print(
        f"[Queue] Total pending <= {cutoff}: {len(pending)} "
        f"(GKD_clients={len(gkd_clients)}) | Selected batch: {[x['key'] for x in batch]}",
        flush=True,
    )
    if not batch:
        return []

    work_root = Path("/tmp/lotusnaga_batch_work")
    work_root.mkdir(parents=True, exist_ok=True)

    # Check Drive Archive first so pre-rendered episodes upload directly without re-rendering
    archived_ready: list[dict[str, Any]] = []
    render_batch: list[dict[str, Any]] = []
    for item in batch:
        ep_key = item["key"]
        ep_work = work_root / ep_key
        ep_work.mkdir(parents=True, exist_ok=True)
        gdrive_dst = f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/LotusNaga_Margazhi_Archive/{ep_key}"
        subprocess.run(["rclone", "copy", gdrive_dst, str(ep_work)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        arch_mp4 = ep_work / f"{ep_key}_Master.mp4"
        arch_thumb = ep_work / f"{ep_key}_Thumbnail_v2.jpg"
        if arch_mp4.exists() and arch_mp4.stat().st_size > 2_000_000 and arch_thumb.exists():
            print(f"[Archive Hit] Reusing pre-rendered {arch_mp4.name} from Google Drive.", flush=True)
            archived_ready.append({"item": item, "ep_key": ep_key, "ep_work": ep_work, "final_mp4": arch_mp4, "thumb_jpg": arch_thumb})
        else:
            render_batch.append(item)

    prepared: list[dict[str, Any]] = []
    timelines_in: dict[str, Any] = {}
    stems_16k_dir = work_root / "stems_16k"
    stems_16k_dir.mkdir(parents=True, exist_ok=True)
    studio = _ensure_studio_repo()
    studio_pub = studio / "public"

    if render_batch:
        api_key = _load_elevenlabs_key()
        stems_dir = Path(os.environ.get("GKD_STEMS_DIR") or "/tmp/lotusnaga_stems")
        cues = _ensure_cues(stems_dir)
        pool_imgs = _sync_scene_pool(Path(os.environ.get("LOTUSNAGA_SCENE_POOL") or "/tmp/lotusnaga_scene_pool"))

    for idx_in_batch, item in enumerate(render_batch):
        ep_key = item["key"]
        ep_work = work_root / ep_key
        ep_work.mkdir(parents=True, exist_ok=True)

        rec_lines = item["recitation"]
        pasuram_couplets = [f"{rec_lines[0]} | {rec_lines[1]}", f"{rec_lines[2]} | {rec_lines[3]}", f"{rec_lines[4]} | {rec_lines[5]}", f"{rec_lines[6]} | {rec_lines[7]}"]
        sections = [
            {"id": "s1_intro", "badge": f"{item['badge_ta']} • அறிமுகம்", "tts": item["intro"], "sents": _prose_to_sentences(item["intro"]), "is_pasuram": False},
            {"id": "s2_pasuram", "badge": f"{item['badge_ta']} • {item['title']}", "tts": "\n".join(rec_lines), "sents": pasuram_couplets, "is_pasuram": True},
            {"id": "s3_meaning1", "badge": "பாடலின் எளிய பொருள்", "tts": item["meaning_1"], "sents": _prose_to_sentences(item["meaning_1"]), "is_pasuram": False},
            {"id": "s4_meaning2", "badge": "அருள் விளக்கம்", "tts": item["meaning_2"], "sents": _prose_to_sentences(item["meaning_2"]), "is_pasuram": False},
            {"id": "s5_takeaway", "badge": "நம் வீட்டு வாழ்வியல் செய்தி", "tts": item["takeaway"], "sents": _prose_to_sentences(item["takeaway"]), "is_pasuram": False},
        ]

        vo_paths, bedded = [], []
        for s_i, sec in enumerate(sections):
            vp = ep_work / f"{sec['id']}.wav"
            if not vp.exists():
                _synth_gen1(sec["tts"], vp, api_key)
            vd = _dur_of(vp)
            vo_paths.append(vp)
            vb = ep_work / f"vo_bedded_{s_i+1}.wav"
            off = (s_i * 11.0) % 40.0
            fc = f"[0:a]apad=pad_dur=0.25,atrim=0:{vd+0.25:.3f},asetpts=PTS-STARTPTS[v];[1:a]aloop=loop=-1:size=2e+09,atrim={off}:{off+vd+0.25:.3f},asetpts=PTS-STARTPTS,volume=0.068,afade=t=in:st=0:d=0.35,afade=t=out:st={max(0.1, vd-0.2):.3f}:d=0.45[b];[v][b]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(vp), "-i", str(cues["bg"]), "-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(vb)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            bedded.append(vb)

        seq = [(cues["intro"], 0.85), (bedded[0], 0.45), (cues["inter_a"], 0.45), (bedded[1], 0.45), (cues["inter_b"], 0.45), (bedded[2], 0.20), (bedded[3], 0.45), (cues["inter_a"], 0.45), (bedded[4], 1.05), (cues["outro"], 0.0)]
        cur_t, sec_starts = 0.0, []
        for sq_i, (p, xf) in enumerate(seq):
            if sq_i in (1, 3, 5, 6, 8):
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

        # Deterministic 16 unique shots from sacred pool
        rng = random.Random(hashlib.sha256(ep_key.encode()).hexdigest())
        chosen = rng.sample(pool_imgs, 16)
        shot_dir = studio_pub / ep_key
        shot_dir.mkdir(parents=True, exist_ok=True)
        for s_i, src_im in enumerate(chosen, start=1):
            im = Image.open(src_im).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
            im.save(shot_dir / f"shot_{s_i:02d}.jpg", "JPEG", quality=90, optimize=True)

        thumb_jpg = ep_work / f"{ep_key}_Thumbnail_v2.jpg"
        render_v2_poster_from_bg(shot_dir / "shot_01.jpg", thumb_jpg, item["badge_ta"], item["title"])

        stem_manifest = []
        for s_i, sec in enumerate(sections):
            sw_name = f"{ep_key}_{sec['id']}.wav"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(vo_paths[s_i]), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(stems_16k_dir / sw_name)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            vd = round(_dur_of(vo_paths[s_i]), 3)
            sents = sec["sents"]
            fb = []
            tot_c = max(1, sum(len(x) for x in sents))
            acc_t = 0.05
            for raw_s in sents:
                dur_s = max(1.0, (len(raw_s) / tot_c) * (vd - 0.1))
                l1, l2 = raw_s.split(" | ", 1) if (sec["is_pasuram"] and " | " in raw_s) else (raw_s, "")
                fb.append({"startSec": round(sec_starts[s_i] + acc_t, 2), "endSec": round(sec_starts[s_i] + min(vd - 0.05, acc_t + dur_s), 2), "badge": sec["badge"], "isDialogue": False, "line1": l1.strip(), "line2": l2.strip()})
                acc_t += dur_s
            stem_manifest.append({"sec_id": sec["id"], "badge": sec["badge"], "is_pasuram": sec["is_pasuram"], "stem_wav": sw_name, "master_offset": sec_starts[s_i], "stem_dur": vd, "sentences": sents, "fallback_caps": fb})

        alloc = [3, 4, 3, 3, 3]
        spans = [(0.0, sec_starts[1] - 2.0), (sec_starts[1] - 2.0, sec_starts[2] - 2.0), (sec_starts[2] - 2.0, sec_starts[3]), (sec_starts[3], sec_starts[4] - 2.0), (sec_starts[4] - 2.0, total_dur)]
        shots, sn = [], 1
        for (a, b), k in zip(spans, alloc):
            for j in range(k):
                shots.append({"shotNum": sn, "startSec": round(a + (j / k) * (b - a), 2), "endSec": round(a + ((j + 1) / k) * (b - a), 2), "camPreset": ((sn - 1) * 3) % 8})
                sn += 1

        tl = {
            "ep_key": ep_key,
            "titlePillText": f"{item['badge_ta']} • {item['title']}",
            "durationSec": round(total_dur, 2),
            "audioFile": opus_rel,
            "spectrumFile": spec_name,
            "shotsFolder": ep_key,
            "shots": shots,
            "openingBadge": "குரு குல தேசம் • @guru-kula-desam",
            "openingLine1": f"{item['badge_ta']} • {item['title']}",
            "openingLine2": item["recitation"][0],
            "closingCap": {"startSec": round(total_dur - 9.8, 2), "endSec": round(total_dur - 1.2, 2), "badge": "குரு குல தேசம் • மார்கழி ஆசீர்வாதம்", "isDialogue": False, "line1": "வாழ்க வளமுடன்!", "line2": "ஓம் நமோ நாராயணாய!" if item["series"] == "thiruppavai" else "ஓம் நமசிவாய!"},
            "stem_manifest": stem_manifest,
        }
        timelines_in[ep_key] = tl
        prepared.append({"item": item, "ep_key": ep_key, "ep_work": ep_work, "master_wav": master_wav, "thumb_jpg": thumb_jpg, "tl": tl})

    def _publish_episode(item: dict[str, Any], ep_key: str, final_mp4: Path, thumb_jpg: Path, archive_first: bool) -> dict[str, Any]:
        if archive_first:
            gdrive_dst = f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/LotusNaga_Margazhi_Archive/{ep_key}"
            subprocess.run(["rclone", "copyto", str(final_mp4), f"{gdrive_dst}/{final_mp4.name}"], check=False)
            subprocess.run(["rclone", "copyto", str(thumb_jpg), f"{gdrive_dst}/{thumb_jpg.name}"], check=False)

        yt_title = (
            item["yt_title"]
            .replace("@TamilDailyLife", "@guru-kula-desam")
            .replace("@lotusnaga", "@guru-kula-desam")
            .replace("தமிழர் பண்பாடு", "குரு குல தேசம்")
        )
        desc = build_clean_description(item["series"], item)
        rec = upload_and_schedule_video(
            clients=gkd_clients,
            mp4_path=final_mp4,
            thumb_path=thumb_jpg,
            title=yt_title,
            description=desc,
            tags=[item["series"], "Margazhi", "Thiruvasagam", "Thiruppavai", "GuruKulaDesam", item["title"]],
            playlist_key=item["series"],
            publish_at_ist=item["publish_at_ist"],
            channel_id=GKD_CHANNEL_ID,
        )
        rec["key"] = ep_key
        rec["series"] = item["series"]
        rec["date"] = item["date"]
        reg.setdefault("published", {})[ep_key] = rec
        save_registry(reg)
        return rec

    published_recs: list[dict[str, Any]] = []
    quota_hit = False
    for arch in archived_ready:
        try:
            published_recs.append(_publish_episode(arch["item"], arch["ep_key"], arch["final_mp4"], arch["thumb_jpg"], archive_first=False))
        except QuotaExhaustedError as qe:
            print(f"[Quota] {qe}; remaining archived episodes stay staged on Drive for next window.", flush=True)
            quota_hit = True
            break

    if quota_hit or not prepared:
        return published_recs

    # Provision ONE Colab GPU session for Whisper + Remotion renders
    existing = _parse_sessions(_run_colab(["sessions"], 60).stdout)
    sid = "lotusnaga_m30_gpu"
    for gpu_args in (["new", "--gpu", "l4", "-s", sid], ["new", "--gpu", "t4", "--high-mem", "-s", sid], ["new", "--gpu", "t4", "-s", sid]):
        try:
            r = _run_colab(gpu_args, 180)
            if r.returncode == 0 or "already exists" in r.stdout:
                break
        except subprocess.TimeoutExpired:
            continue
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

        for p_obj in prepared:
            ep_key = p_obj["ep_key"]
            item = p_obj["item"]
            tl = p_obj["tl"]
            ep_work = p_obj["ep_work"]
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
            final_mp4 = ep_work / f"{ep_key}_Master.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(raw_mp4), "-i", str(p_obj["master_wav"]), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(final_mp4)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            raw_mp4.unlink(missing_ok=True)

            try:
                published_recs.append(_publish_episode(item, ep_key, final_mp4, p_obj["thumb_jpg"], archive_first=True))
            except QuotaExhaustedError as qe:
                print(f"[Quota] {qe}; {ep_key} archived on Drive, stopping further uploads cleanly.", flush=True)
                break
        return published_recs
    finally:
        if sid not in PROTECTED_SESSIONS and sid not in existing:
            _run_colab(["stop", "-s", sid], 60)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-episodes", type=int, default=4)
    ap.add_argument("--days-ahead", type=int, default=30)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    recs = build_and_schedule_batch(max_episodes=args.max_episodes, days_ahead=args.days_ahead, dry_run=args.dry_run)
    print("BATCH_COMPLETE:", json.dumps(recs, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

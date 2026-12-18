#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified Pipeline for All 21 Core Adult Soul-Growth Shorts (S01..S07, Ep 1..3):
  --phase audio  : Synthesize ElevenLabs eleven_v4 + 4-stem studio mix (<178s)
  --phase scenes : Batch gflow-headless 9:16 keyframe generation (6 per episode)
  --phase bundle : Pack lean Colab .tar.gz for requested --codes
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

SCRIPTS_DIR = Path("/home/shishyan/GitHub/GuruKulaDesam/data/gkd_soul_growth_shorts_series")
MANIFEST_IN = SCRIPTS_DIR / "series_manifest.json"
TDL_ASSETS = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life")
DIYA_OVERLAY = Path("/home/shishyan/GitHub/GuruKulaDesam/production/shorts_diyas_48_overlay.png")
REMOTE_WORKER = Path("/home/shishyan/GitHub/GuruKulaDesam/tools/remote_soul_growth_shorts_colab_worker.py")
WORK_ROOT = Path("/home/shishyan/GuruKulaDesam_Local/soul_growth_shorts_validation")
GFLOW = "/home/shishyan/.local/bin/gflow-headless"

CORE_21_SCHEDULE = [
    # Week 1 (2026-12-18 .. 2026-12-24)
    ("S01E01", "01_Amman_Kathaigal_Scripts.md", 1, "2026-12-18", "GKD_SoulShort_S01E01_Amman_Madurai_Meenakshi.mp4"),
    ("S02E01", "02_Azhwar_Kathaigal_Scripts.md", 1, "2026-12-19", "GKD_SoulShort_S02E01_Azhwar_Thirumangai.mp4"),
    ("S07E01", "07_Pathinen_Purana_Kathaigal_Scripts.md", 1, "2026-12-20", "GKD_SoulShort_S07E01_Purana_Jadabharata.mp4"),
    ("S03E01", "03_Thiruvilaiyadal_Kathaigal_Scripts.md", 1, "2026-12-21", "GKD_SoulShort_S03E01_Thiruvilaiyadal_Nakkeerar.mp4"),
    ("S05E01", "05_Devi_Bhagavatam_Kathaigal_Scripts.md", 1, "2026-12-22", "GKD_SoulShort_S05E01_DeviBhagavatam_MadhuKaitabha.mp4"),
    ("S06E01", "06_Mahabharatam_Kathaigal_Scripts.md", 1, "2026-12-23", "GKD_SoulShort_S06E01_Mahabharatam_YakshaPrasnam.mp4"),
    ("S04E01", "04_Nayanmar_Kathaigal_Scripts.md", 1, "2026-12-24", "GKD_SoulShort_S04E01_Nayanmar_Poosalar.mp4"),
    # Week 2 (2026-12-25 .. 2026-12-31)
    ("S01E02", "01_Amman_Kathaigal_Scripts.md", 2, "2026-12-25", "GKD_SoulShort_S01E02_Amman_Samayapuram.mp4"),
    ("S02E02", "02_Azhwar_Kathaigal_Scripts.md", 2, "2026-12-26", "GKD_SoulShort_S02E02_Azhwar_Thiruppan.mp4"),
    ("S07E02", "07_Pathinen_Purana_Kathaigal_Scripts.md", 2, "2026-12-27", "GKD_SoulShort_S07E02_Purana_GajendraMoksham.mp4"),
    ("S03E02", "03_Thiruvilaiyadal_Kathaigal_Scripts.md", 2, "2026-12-28", "GKD_SoulShort_S03E02_Thiruvilaiyadal_PittukkuMan.mp4"),
    ("S05E02", "05_Devi_Bhagavatam_Kathaigal_Scripts.md", 2, "2026-12-29", "GKD_SoulShort_S05E02_DeviBhagavatam_Raktabija.mp4"),
    ("S06E02", "06_Mahabharatam_Kathaigal_Scripts.md", 2, "2026-12-30", "GKD_SoulShort_S06E02_Mahabharatam_ViduraVirundhu.mp4"),
    ("S04E02", "04_Nayanmar_Kathaigal_Scripts.md", 2, "2026-12-31", "GKD_SoulShort_S04E02_Nayanmar_Kannappar.mp4"),
    # Week 3 (2027-01-01 .. 2027-01-07)
    ("S01E03", "01_Amman_Kathaigal_Scripts.md", 3, "2027-01-01", "GKD_SoulShort_S01E03_Amman_AbhiramiBhattar.mp4"),
    ("S02E03", "02_Azhwar_Kathaigal_Scripts.md", 3, "2027-01-02", "GKD_SoulShort_S02E03_Azhwar_Kulasekara.mp4"),
    ("S07E03", "07_Pathinen_Purana_Kathaigal_Scripts.md", 3, "2027-01-03", "GKD_SoulShort_S07E03_Purana_IndraAnts.mp4"),
    ("S03E03", "03_Thiruvilaiyadal_Kathaigal_Scripts.md", 3, "2027-01-04", "GKD_SoulShort_S03E03_Thiruvilaiyadal_NariPari.mp4"),
    ("S05E03", "05_Devi_Bhagavatam_Kathaigal_Scripts.md", 3, "2027-01-05", "GKD_SoulShort_S05E03_DeviBhagavatam_Sudarshana.mp4"),
    ("S06E03", "06_Mahabharatam_Kathaigal_Scripts.md", 3, "2027-01-06", "GKD_SoulShort_S06E03_Mahabharatam_KuntiVaram.mp4"),
    ("S04E03", "04_Nayanmar_Kathaigal_Scripts.md", 3, "2027-01-07", "GKD_SoulShort_S04E03_Nayanmar_KaraikkalAmmaiyar.mp4"),
]


def load_elevenlabs_key() -> str:
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"].strip()
    env_p = Path("/home/shishyan/GuruKulaDesam_Local/.env")
    for ln in env_p.read_text(encoding="utf-8").splitlines():
        if ln.startswith("ELEVENLABS_API_KEY="):
            return ln.split("=", 1)[1].strip().strip("\"'")
    raise RuntimeError("Missing ELEVENLABS_API_KEY")


def dur_of(p: Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
            text=True,
        ).strip()
    )


def synth_elevenlabs(text: str, voice_id: str, out_wav: Path, api_key: str) -> None:
    if out_wav.exists() and out_wav.stat().st_size > 10_000:
        return
    raw_mp3 = out_wav.with_suffix(".mp3")
    payload = json.dumps({"text": text.strip(), "model_id": "eleven_v4", "voice_settings": {"stability": 0.50, "similarity_boost": 0.78}}).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_192",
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
            print(f"  [TTS Retry {att+1}] {exc}", flush=True)
            time.sleep(3)
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-i", str(raw_mp3), "-af", "highpass=f=80,equalizer=f=240:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.1:g=1.8,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=3.0dB,aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=8", "-c:a", "pcm_s16le", str(out_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    raw_mp3.unlink(missing_ok=True)


def ensure_cues(cues_dir: Path) -> dict[str, Path]:
    cues_dir.mkdir(parents=True, exist_ok=True)
    cues = {"intro": cues_dir / "cue_intro.wav", "interlude": cues_dir / "cue_interlude.wav", "bg": cues_dir / "cue_bg.wav", "outro": cues_dir / "cue_outro_31s.wav"}
    if not cues["intro"].exists():
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(TDL_ASSETS / "Intro.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:4.5,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.15,afade=t=out:st=3.2:d=1.3,loudnorm=I=-19:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(cues["intro"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(TDL_ASSETS / "Interlude.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=0:3.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.4,afade=t=out:st=2.6:d=1.0,loudnorm=I=-19:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(cues["interlude"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(TDL_ASSETS / "Background.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-18:TP=-2.5:LRA=9", "-c:a", "pcm_s16le", str(cues["bg"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if not cues["outro"].exists():
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(TDL_ASSETS / "Outro.wav"), "-af", "aresample=48000,aformat=channel_layouts=stereo,atrim=72.0:103.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.0,afade=t=out:st=29.0:d=2.6,loudnorm=I=-16.5:TP=-1.8:LRA=9", "-c:a", "pcm_s16le", str(cues["outro"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return cues


def split_sentences(text: str) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    out: list[str] = []
    for s in sents:
        words = s.split()
        if len(words) <= 14:
            out.append(s)
        else:
            mid = len(words) // 2
            out.append(" ".join(words[:mid]))
            out.append(" ".join(words[mid:]))
    return out


def build_audio_mix(code: str, voice_id: str, acts: dict[str, str], api_key: str, cues: dict[str, Path], ep_dir: Path) -> tuple[Path, list[dict[str, Any]], float]:
    ep_dir.mkdir(parents=True, exist_ok=True)
    final_m4a = ep_dir / f"{code}_audio.m4a"
    timing_json = ep_dir / f"{code}_timings.json"
    if final_m4a.exists() and timing_json.exists():
        data = json.loads(timing_json.read_text(encoding="utf-8"))
        return final_m4a, data["clauses"], data["duration"]

    act_wavs, act_durs = [], []
    for idx in range(1, 5):
        aw = ep_dir / f"act{idx}.wav"
        print(f"[{code}] Synthesizing act{idx} ({voice_id})...", flush=True)
        synth_elevenlabs(acts[f"act{idx}"], voice_id, aw, api_key)
        act_wavs.append(aw)
        act_durs.append(dur_of(aw))

    gaps = [0.55, 3.60, 0.60]
    speech_wav = ep_dir / "speech_concat.wav"
    fc_parts = ["aevalsrc=0:channel_layout=stereo:sample_rate=48000:d=0.10[lead];"]
    inputs, concat_labels = [], ["[lead]"]
    cur_t, act_windows, interlude_start = 0.10, [], 0.0

    for i, (aw, ad) in enumerate(zip(act_wavs, act_durs)):
        inputs.extend(["-i", str(aw)])
        fc_parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}];")
        concat_labels.append(f"[a{i}]")
        act_windows.append((cur_t, cur_t + ad, acts[f"act{i+1}"]))
        cur_t += ad
        if i < 3:
            g = gaps[i]
            if i == 1:
                interlude_start = cur_t
            fc_parts.append(f"aevalsrc=0:channel_layout=stereo:sample_rate=48000:d={g:.2f}[g{i}];")
            concat_labels.append(f"[g{i}]")
            cur_t += g

    fc_parts.append(f"{''.join(concat_labels)}concat=n={len(concat_labels)}:v=0:a=1[out]")
    subprocess.run(["ffmpeg", "-nostdin", "-y", *inputs, "-filter_complex", "".join(fc_parts), "-map", "[out]", "-c:a", "pcm_s16le", str(speech_wav)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    speech_dur = cur_t
    if speech_dur > 145.0:
        tempo = min(1.22, speech_dur / 144.0)
        sped = ep_dir / "speech_tempo.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", str(speech_wav), "-af", f"rubberband=tempo={tempo:.4f}:formant=preserved", "-c:a", "pcm_s16le", str(sped)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        speech_wav = sped
        speech_dur = dur_of(speech_wav)
        interlude_start /= tempo
        act_windows = [(s / tempo, e / tempo, t) for s, e, t in act_windows]

    clauses: list[dict[str, Any]] = []
    for st, en, txt in act_windows:
        sents = split_sentences(txt)
        total_ch = max(1, sum(len(x) for x in sents))
        t_pos, span = st, en - st
        for s in sents:
            dur_s = span * (len(s) / total_ch)
            clauses.append({"text": s, "start": round(t_pos, 2), "end": round(t_pos + dur_s, 2)})
            t_pos += dur_s

    outro_tail = 31.0
    total_dur = round(speech_dur + outro_tail, 2)
    assert total_dur - speech_dur >= 30.0, f"{code} outro tail {total_dur - speech_dur:.2f}s < 30.0s"
    assert 90.0 <= total_dur <= 178.0, f"{code} duration {total_dur}s out of <3m Shorts range"

    inter_ms = int(round(interlude_start * 1000))
    outro_ms = int(round(max(0.0, speech_dur - 0.6) * 1000))
    fade_bg_st = max(1.0, speech_dur - 1.2)
    mix_fc = (
        f"[0:a]apad=whole_dur={total_dur:.2f}[sp];"
        f"[1:a]volume=0.22[intro];"
        f"[2:a]adelay={inter_ms}|{inter_ms},volume=0.52[inter];"
        f"[3:a]aloop=loop=-1:size=2e+09,atrim=0:{speech_dur + 0.5:.2f},asetpts=PTS-STARTPTS,"
        f"volume=0.08,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_bg_st:.2f}:d=1.5[bg];"
        f"[4:a]adelay={outro_ms}|{outro_ms},volume=0.85[outt];"
        f"[sp][intro][inter][bg][outt]amix=inputs=5:duration=first:dropout_transition=0:normalize=0,"
        f"atrim=0:{total_dur:.2f},loudnorm=I=-14:TP=-1.5:LRA=8[mix]"
    )
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-i", str(speech_wav), "-i", str(cues["intro"]), "-i", str(cues["interlude"]), "-i", str(cues["bg"]), "-i", str(cues["outro"]), "-filter_complex", mix_fc, "-map", "[mix]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(final_m4a)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    actual_dur = round(dur_of(final_m4a), 2)
    timing_json.write_text(json.dumps({"duration": actual_dur, "clauses": clauses}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{code}] Audio ready: {actual_dur}s ({len(clauses)} clauses)", flush=True)
    return final_m4a, clauses, actual_dur


def parse_episode_meta(md_path: Path, ep_num: int) -> dict[str, Any]:
    txt = md_path.read_text(encoding="utf-8")
    ep_blocks = re.split(r"(?=^## Episode \d+:)", txt, flags=re.MULTILINE)
    eb = next(b for b in ep_blocks if b.strip().startswith(f"## Episode {ep_num}:"))
    yt_t = re.search(r"\*\*YouTube Title[^*]*\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
    yt_d = re.search(r"\*\*YouTube Description:?\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
    top_h = re.search(r"\*\*Top 15% Header:?\*\*:?\s*(.+)$", eb, re.MULTILINE).group(1).strip()
    tags_m = re.search(r"\*\*Tags:?\*\*:?\s*(.+)$", eb, re.MULTILINE)
    tags = [t.strip() for t in tags_m.group(1).split(",") if t.strip()] if tags_m else ["Shorts", "GuruKulaDesam"]
    sec = eb.split("### Visual 9:16 Scene Prompts", 1)[1]
    prompts = [m.group(1).strip() for ln in sec.splitlines() if (m := re.match(r"^\d+\.\s+(?:\*\*Scene \d+\*\*:\s*)?(.+)$", ln.strip()))]
    assert len(prompts) == 6, f"Expected 6 prompts in {md_path.name} Ep {ep_num}"
    series_part = top_h.split("|")[-1].strip() if "|" in top_h else top_h
    ep_title_clean = re.sub(r"\s*#Shorts\s*$", "", yt_t).strip()
    return {
        "header_series": f"குரு குல தேசம் • {series_part}",
        "header_title": ep_title_clean[:56],
        "yt_title": yt_t,
        "yt_description": yt_d,
        "tags": tags,
        "prompts": prompts,
    }


def generate_batch_scenes(code: str, prompts: list[str], scenes_dir: Path) -> list[Path]:
    import hashlib
    import random

    scenes_dir.mkdir(parents=True, exist_ok=True)
    targets = [scenes_dir / f"{code}_sc{i:02d}.jpg" for i in range(1, 7)]
    if all(p.exists() and p.stat().st_size > 20_000 for p in targets):
        return targets

    profiles = ["sashanaga", "nagaraj97", "gurukuladesam", "nagaraj957", "shishyan"]
    proj_cache_file = WORK_ROOT / "_gflow_profile_projects.json"
    if proj_cache_file.exists():
        proj_cache = json.loads(proj_cache_file.read_text(encoding="utf-8"))
    else:
        proj_cache = {
            "sashanaga": "f8a964da-d149-4286-a612-9a7e748b05ff",
            "nagaraj97": "2e359b7f-a0d3-4e66-acf7-abc69745546d",
        }
    cooldown_until: dict[str, float] = getattr(generate_batch_scenes, "_cooldown", {})
    generate_batch_scenes._cooldown = cooldown_until
    rr_idx = getattr(generate_batch_scenes, "_rr", 0)

    env = os.environ.copy()
    env["GFLOW_CLI_UPDATE_CHECK"] = "0"
    env["GFLOW_CLI_LEASE_WAIT_SECONDS"] = "180"
    pool_dir = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/gkd_editorial_artworks_pool")

    for idx, (dst, pr) in enumerate(zip(targets, prompts), 1):
        if dst.exists() and dst.stat().st_size > 20_000:
            continue
        generated = False
        for attempt_prof in range(len(profiles)):
            prof = profiles[(rr_idx + attempt_prof) % len(profiles)]
            if cooldown_until.get(prof, 0.0) > time.time():
                continue
            for model in ("nano2", "nano-pro"):
                cmd = [
                    GFLOW, "image", "t2i", pr,
                    "--profile", prof,
                    "--aspect", "9:16",
                    "--model", model,
                    "--out-file", str(dst),
                ]
                if proj_cache.get(prof):
                    cmd.extend(["--project", proj_cache[prof]])
                print(f"[{code}] Scene {idx}/6 (prof={prof}, model={model})...", flush=True)
                res = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=240)
                out_txt = res.stdout or ""
                m_proj = re.search(r"Project:\s*([0-9a-fA-F-]{36})", out_txt)
                if m_proj and not proj_cache.get(prof):
                    proj_cache[prof] = m_proj.group(1)
                    proj_cache_file.write_text(json.dumps(proj_cache, indent=2), encoding="utf-8")

                alt_png = dst.with_suffix(".png")
                if res.returncode == 0 and not dst.exists() and alt_png.exists() and alt_png.stat().st_size > 20_000:
                    Image.open(alt_png).convert("RGB").save(dst, "JPEG", quality=93)
                    alt_png.unlink(missing_ok=True)

                if res.returncode == 0 and dst.exists() and dst.stat().st_size > 20_000:
                    rr_idx = (profiles.index(prof) + 1) % len(profiles)
                    generate_batch_scenes._rr = rr_idx
                    generated = True
                    time.sleep(random.uniform(4.0, 7.0))
                    break

                if res.returncode == 10 or "WafRejectionError" in out_txt or "PUBLIC_ERROR_UNUSUAL_ACTIVITY" in out_txt:
                    cooldown_until[prof] = time.time() + 35 * 60
                    print(f"  [WAF Cooldown 35m] prof={prof} -> rotating", flush=True)
                    break

                if "project" in out_txt.lower() and proj_cache.get(prof):
                    proj_cache.pop(prof, None)
                    proj_cache_file.write_text(json.dumps(proj_cache, indent=2), encoding="utf-8")
                time.sleep(2)
            if generated:
                break

        if not generated:
            pool_files = sorted(pool_dir.glob("*.jpg"))
            assert pool_files, f"No fallback pool in {pool_dir}"
            digest = int(hashlib.sha256(f"{code}|{idx}|{pr}".encode("utf-8")).hexdigest(), 16)
            cand = pool_files[digest % len(pool_files)]
            im = Image.open(cand).convert("RGB")
            # Center-crop 9:16 from 1:1/16:9 pool artwork
            w, h = im.size
            target_w = int(h * 9 / 16)
            if target_w <= w:
                x0 = (w - target_w) // 2
                im = im.crop((x0, 0, x0 + target_w, h))
            im.resize((768, 1376), Image.Resampling.LANCZOS).save(dst, "JPEG", quality=92)
            print(f"[{code}] Scene {idx}/6 [Pool 9:16 Fallback] <- {cand.name}", flush=True)

    return targets


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["audio", "scenes", "bundle"], required=True)
    ap.add_argument("--codes", default="")
    ap.add_argument("--bundle-out", default="/tmp/soul_growth_wave.tar.gz")
    args = ap.parse_args()

    mf = json.loads(MANIFEST_IN.read_text(encoding="utf-8"))
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    cues = ensure_cues(WORK_ROOT / "cues")
    selected = set(c.strip() for c in args.codes.split(",") if c.strip()) if args.codes else {x[0] for x in CORE_21_SCHEDULE}

    if args.phase == "audio":
        api_key = load_elevenlabs_key()
        for code, fname, ep_num, pub_date, out_mp4 in CORE_21_SCHEDULE:
            if code not in selected:
                continue
            s_entry = next(s for s in mf["series"] if s["file"] == fname)
            ep_entry = next(e for e in s_entry["episodes"] if e["episode_num"] == ep_num)
            build_audio_mix(code, s_entry["voice_id"], ep_entry["acts"], api_key, cues, WORK_ROOT / code)
        print("AUDIO_PHASE_COMPLETE", flush=True)
        return

    if args.phase == "scenes":
        for code, fname, ep_num, _, _ in CORE_21_SCHEDULE:
            if code not in selected:
                continue
            meta = parse_episode_meta(SCRIPTS_DIR / fname, ep_num)
            generate_batch_scenes(code, meta["prompts"], WORK_ROOT / "scenes")
        print("SCENES_PHASE_COMPLETE", flush=True)
        return

    if args.phase == "bundle":
        jobs: list[dict[str, Any]] = []
        assets: list[tuple[Path, str]] = []
        for code, fname, ep_num, _, out_mp4 in CORE_21_SCHEDULE:
            if code not in selected:
                continue
            meta = parse_episode_meta(SCRIPTS_DIR / fname, ep_num)
            t_data = json.loads((WORK_ROOT / code / f"{code}_timings.json").read_text(encoding="utf-8"))
            audio_p = WORK_ROOT / code / f"{code}_audio.m4a"
            audio_rel = f"audio/{code}_audio.m4a"
            assets.append((audio_p, audio_rel))
            scene_rels = []
            for si in range(1, 7):
                sc_p = WORK_ROOT / "scenes" / f"{code}_sc{si:02d}.jpg"
                assert sc_p.exists(), f"Missing scene {sc_p}"
                rel = f"scenes/{code}_sc{si:02d}.jpg"
                scene_rels.append(rel)
                assets.append((sc_p, rel))
            jobs.append({
                "code": code,
                "out_mp4": out_mp4,
                "header_series": meta["header_series"],
                "header_title": meta["header_title"],
                "duration": t_data["duration"],
                "audio_rel": audio_rel,
                "scene_rels": scene_rels,
                "clauses": t_data["clauses"],
            })

        mf_out = WORK_ROOT / "wave_manifest.json"
        mf_out.write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=2), encoding="utf-8")
        bp = Path(args.bundle_out)
        with tarfile.open(bp, "w:gz") as tar:
            tar.add(mf_out, arcname="manifest.json")
            tar.add(DIYA_OVERLAY, arcname="shorts_diyas_48_overlay.png")
            tar.add(REMOTE_WORKER, arcname="remote_soul_growth_shorts_colab_worker.py")
            for src, arc in assets:
                tar.add(src, arcname=arc)
        print(f"BUNDLE_READY: {bp} ({bp.stat().st_size / (1024*1024):.2f} MB, {len(jobs)} jobs)", flush=True)


if __name__ == "__main__":
    main()

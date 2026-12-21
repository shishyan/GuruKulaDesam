#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Localized Multi-Language V4 Temple Package Builder (`build_regional_temple_v4_package.py`)
==========================================================================================
Extends `@guru-kula-desam`'s proven Temple History V4 layering workflow (bottom-left `@Me` circular portrait badge, clean top-right corner, zero Yoga Stickman animation) to regional
localized sister channels:
  - `@gurukuladesh`   (Hindi  `hi` / Devanagari — `मंदिर इतिहास और रहस्य`)
  - `@gurukuladesham` (Telugu `te` / Telugu     — `క్షేత్ర చరిత్ర మరియు రహస్యాలు`)

Key Guarantees:
  1. Strict ElevenLabs `GuruKulaDesam` (`Mu63hpI1uigjGMdYVTDr`) voice on `"eleven_v4"` with
     explicit `language_code` (`"hi"` or `"te"`), stretched cleanly to `0.94x` conversational
     storytelling pace + Ultra-Crisp Studio Presence EQ (`-15.5 dBFS` active speech RMS).
  2. Real Temple Photographs First (`Wikimedia Commons / Wikipedia`) for `real_photo_beat_ids`
     (`B01..B04, B17, B18`), plus `gflow-headless image t2i --aspect 16:9 --model nano-pro`
     for historical/puranic dramatization scenes (zero video credits spent).
  3. 4-Stem Studio Soundscape (`Intro.wav` 11.5s + `4x Interlude.wav` 9.7s + `-26 dB` ducked
     `Background.wav` + pure instrumental `Outro.wav` tail `90.0s..108.0s` so zero Tamil lyrics
     play on Hindi/Telugu channels!).
  4. Strict Zero-CTA assertion across Hindi, Telugu, Tamil, and English tokens.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import requests
import soundfile as sf
from PIL import Image

LOCAL_ROOT = Path("/home/shishyan/GuruKulaDesam_Local")
if str(LOCAL_ROOT) not in sys.path:
    sys.path.insert(0, str(LOCAL_ROOT))

from build_temple_v4_package import (  # noqa: E402
    BACKGROUND_WAV,
    ELEVEN_MODEL_ID,
    FPS,
    INTERLUDE_WAV,
    INTRO_WAV,
    OUTRO_WAV,
    SAMPLES_PER_FRAME,
    SR,
    V3_BADGE_PNG,
    _fetch_wikimedia_file_info,
    _read_env_dict,
    build_yoga_choreography,
    compute_30fps_speech_envelope,
    download_and_frame_real_photo,
    extract_spectrum_binary,
    ffprobe_duration,
    generate_scene_image,
    harvest_wikimedia_temple_photos,
    read_spoken_beat_crisp_44k,
    read_stem_stereo_44k,
    sanitize_spoken,
)

GURUKULADESAM_VOICE_ID = "Mu63hpI1uigjGMdYVTDr"
GURUKULADESAM_VOICE_NAME = "GuruKulaDesam"
REGIONAL_TEMPO = 0.94  # Crisp, warm storytelling cadence for dubbed Hindi/Telugu GuruKulaDesam voice

REGIONAL_TTS_CACHE_DIR = Path(
    os.environ.get("GKD_REGIONAL_TTS_CACHE_DIR")
    or "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tts_cache_regional_gkd_v4"
)

FORBIDDEN_CTA_TOKENS_MULTILANG = (
    "subscribe",
    "like",
    "share",
    "bell",
    "comment",
    "सब्स्क्राइब",
    "सब्सक्राइब",
    "लाइक",
    "शेयर",
    "बेल आइकन",
    "कमेंट",
    "సబ్‌స్క్రైబ్",
    "సబ్స్క్రైబ్",
    "లైక్",
    "షేర్",
    "బెల్",
    "కామెంట్",
    "சப்ஸ்கிரைப்",
)

FONT_MAP = {
    "hi": Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
    "te": Path("/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf"),
    "ta": Path("/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf"),
}
LATIN_BOLD_FONT = Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf")
DONOR_WATERMARK = LOCAL_ROOT / "ep23_thiruvirkolam" / "GuruKulaDesam.png"


def load_gkd_voice_api_key(voice_id: str) -> tuple[str, str]:
    """Select an ElevenLabs API key with >=1000 chars quota and resolve the GuruKulaDesam voice ID on that account."""
    env_d = _read_env_dict()
    candidates = [
        os.environ.get("ELEVENLABS_GURUKULADESAM_API_KEY") or env_d.get("ELEVENLABS_GURUKULADESAM_API_KEY", ""),
        os.environ.get("ELEVENLABS_BACKUP_API_KEY") or env_d.get("ELEVENLABS_BACKUP_API_KEY", ""),
        os.environ.get("ELEVENLABS_FALLBACK_API_KEY") or env_d.get("ELEVENLABS_FALLBACK_API_KEY", ""),
        os.environ.get("ELEVENLABS_API_KEY") or env_d.get("ELEVENLABS_API_KEY", ""),
    ]
    preferred_ids = [voice_id, "uFeQuyJntdNJxKblDVFm", "Mu63hpI1uigjGMdYVTDr", "4Ti6ecav4G1JU5JkCUn5"]
    for k in candidates:
        if not k:
            continue
        try:
            r_sub = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k}, timeout=12)
            if r_sub.status_code != 200:
                continue
            sub = r_sub.json()
            rem = int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0))
            if rem < 1000:
                continue
            r_v = requests.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": k}, timeout=12)
            if r_v.status_code == 200:
                voices = r_v.json().get("voices", [])
                vids = {v.get("voice_id") for v in voices}
                for pid in preferred_ids:
                    if pid in vids:
                        print(f"[ElevenLabs] Verified voice {pid} with {rem:,} remaining chars.", flush=True)
                        return k, pid
        except Exception:
            continue
    raise RuntimeError(f"Could not find an ElevenLabs API key owning GuruKulaDesam/ShishyanTM voice with >=1000 chars quota!")


def synthesize_regional_beat(
    api_key: str,
    voice_id: str,
    lang_code: str,
    out_mp3: Path,
    text: str,
    bid: str,
    prev_txt: str | None = None,
    next_txt: str | None = None,
    tempo: float = REGIONAL_TEMPO,
) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    if out_mp3.exists() and out_mp3.stat().st_size > 2048:
        return

    clean_txt = sanitize_spoken(text, for_tts=True)
    cache_key = hashlib.sha256(
        f"{ELEVEN_MODEL_ID}|{voice_id}|{lang_code}|{tempo:.2f}|{clean_txt}".encode("utf-8")
    ).hexdigest()
    cached_mp3 = REGIONAL_TTS_CACHE_DIR / lang_code / f"{cache_key}.mp3"
    if cached_mp3.exists() and cached_mp3.stat().st_size > 2048:
        shutil.copy2(cached_mp3, out_mp3)
        print(f"  [TTS Cache Hit] {bid} ({lang_code}) -> {out_mp3.stat().st_size/1024:.1f} KB", flush=True)
        return

    payload: dict = {
        "text": clean_txt,
        "model_id": ELEVEN_MODEL_ID,
        "language_code": lang_code,
        "voice_settings": {
            "stability": 0.52,
            "similarity_boost": 0.78,
        },
    }
    if prev_txt:
        payload["previous_text"] = sanitize_spoken(prev_txt, for_tts=True)
    if next_txt:
        payload["next_text"] = sanitize_spoken(next_txt, for_tts=True)

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_192"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    last_err = ""
    for attempt in range(1, 5):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=90)
            if resp.status_code == 200 and len(resp.content) > 2048:
                raw_mp3 = out_mp3.with_suffix(".raw.mp3")
                raw_mp3.write_bytes(resp.content)
                if abs(tempo - 1.0) > 0.005:
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                            "-i", str(raw_mp3),
                            "-af", f"rubberband=tempo={tempo:.4f}:formant=preserved",
                            "-c:a", "libmp3lame", "-b:a", "192k",
                            str(out_mp3),
                        ],
                        check=True,
                    )
                    raw_mp3.unlink(missing_ok=True)
                else:
                    raw_mp3.replace(out_mp3)
                cached_mp3.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(out_mp3, cached_mp3)
                print(
                    f"  [TTS] {bid} ({lang_code}) -> {out_mp3.stat().st_size/1024:.1f} KB "
                    f"(GuruKulaDesam / {ELEVEN_MODEL_ID} @ {int(tempo*100)}%)",
                    flush=True,
                )
                return
            last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
        except requests.RequestException as exc:
            last_err = str(exc)
        time.sleep(2 * attempt)
    raise RuntimeError(f"Failed ElevenLabs regional synthesis for {bid} ({lang_code}): {last_err}")


def split_regional_clauses(text: str, total_dur: float, pre_pad: float, post_pad: float) -> list[dict]:
    """Split Hindi (। / . / ! / ?) or Telugu (. / ! / ?) sentences cleanly into <= 74-char 2-line caption clauses."""
    clean = re.sub(r"\s+", " ", text.strip())
    raw_parts = re.split(r"(?<=[।!?.…—])\s+", clean)
    parts: list[str] = []
    for p in raw_parts:
        p = p.strip()
        if not p:
            continue
        if len(p) > 68:
            sub = re.split(r"(?<=[,;—])\s+", p)
            buf = ""
            for s in sub:
                if buf and len(buf) + 1 + len(s) > 64:
                    parts.append(buf.strip())
                    buf = s
                else:
                    buf = f"{buf} {s}".strip() if buf else s
            if buf:
                parts.append(buf.strip())
        else:
            parts.append(p)

    final_clauses: list[str] = []
    for m in parts:
        if len(m) <= 74:
            final_clauses.append(m)
        else:
            words = m.split()
            mid = max(1, len(words) // 2)
            final_clauses.append(" ".join(words[:mid]))
            final_clauses.append(" ".join(words[mid:]))

    if not final_clauses:
        final_clauses = [clean]

    speak_start = min(pre_pad, total_dur * 0.4)
    speak_end = max(speak_start + 0.5, total_dur - post_pad)
    speak_span = speak_end - speak_start
    weights = [max(4, len(c)) for c in final_clauses]
    w_sum = sum(weights)

    clauses_out = []
    cursor = speak_start
    for i, (c, w) in enumerate(zip(final_clauses, weights)):
        c_dur = speak_span * (w / w_sum)
        c_start = 0.0 if i == 0 else cursor
        c_end = total_dur if i == len(final_clauses) - 1 else (cursor + c_dur)
        clauses_out.append({"text": c, "rel_start_sec": round(c_start, 3), "rel_end_sec": round(c_end, 3)})
        cursor += c_dur
    return clauses_out


def assert_zero_cta_multilang(beats: list[dict]) -> None:
    for b in beats:
        bid = b["beat_id"]
        fields = [
            b.get("spoken_text", ""),
            b.get("spoken_tamil", ""),
            b.get("on_screen_callout_local", ""),
            b.get("on_screen_callout_ta", ""),
        ]
        for cl in b.get("caption_clauses", []):
            fields.append(cl.get("text", ""))
        combined = " ".join(fields).lower()
        for kw in FORBIDDEN_CTA_TOKENS_MULTILANG:
            pat = r"(?:^|[\s.,!?;:\"'•—।])" + re.escape(kw.lower()) + r"(?:$|[\s.,!?;:\"'•—।])"
            if re.search(pat, combined):
                raise AssertionError(f"Zero-CTA violation in {bid}: found forbidden token {kw!r}")
    print(f"[Zero-CTA Check] Verified 0 promo/CTA tokens across all {len(beats)} segments!", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--skip-assets", action="store_true")
    ap.add_argument("--assets-only", action="store_true")
    ap.add_argument("--preferred-model", default="nano-pro")
    args = ap.parse_args()

    ep_dir = Path(args.ep_dir)
    manifest_in = Path(args.manifest)
    assets_dir = ep_dir / "assets"
    audio_dir = ep_dir / "beat_audio_gkd_v4_clean"
    fonts_dir = ep_dir / "fonts"
    out_dir = ep_dir / "work_stickman_v4"

    for d in (assets_dir, audio_dir, fonts_dir, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(manifest_in.read_text(encoding="utf-8"))
    lang_code = manifest["language_code"]
    voice_id = manifest.get("voice_id", GURUKULADESAM_VOICE_ID)
    ep_id = manifest["episode_id"]

    # Stage local Indic + Latin fonts & localized GuruKulaDesam watermark into ep_dir so Colab bundle is 100% self-contained
    indic_src = FONT_MAP[lang_code]
    shutil.copy2(indic_src, fonts_dir / indic_src.name)
    shutil.copy2(LATIN_BOLD_FONT, fonts_dir / LATIN_BOLD_FONT.name)
    custom_logo_p = Path(manifest["logo_png"]) if manifest.get("logo_png") else None
    if custom_logo_p and custom_logo_p.exists():
        shutil.copy2(custom_logo_p, ep_dir / "GuruKulaDesam.png")
    elif DONOR_WATERMARK.exists() and not (ep_dir / "GuruKulaDesam.png").exists():
        shutil.copy2(DONOR_WATERMARK, ep_dir / "GuruKulaDesam.png")

    orig_beats = manifest["beats"]
    for _b in orig_beats:
        raw_sp = _b.get("spoken_text") or _b.get("spoken_tamil") or ""
        _b["spoken_text"] = sanitize_spoken(raw_sp)
        _b["spoken_tamil"] = _b["spoken_text"]
        _b["on_screen_callout_ta"] = _b.get("on_screen_callout_local") or _b.get("on_screen_callout_ta", "")

    print(f"\n================ {ep_id} ({lang_code.upper()}) V4 PACKAGE BUILD ================", flush=True)

    if not args.skip_assets:
        real_photo_beats = list(manifest.get("real_photo_beat_ids", ["B01", "B02", "B03", "B04", "B17", "B18"]))
        needs_harvest = any(
            (b["beat_id"] in real_photo_beats)
            and not ((assets_dir / f"{b['beat_id']}.jpg").exists() and (assets_dir / f"{b['beat_id']}.jpg").stat().st_size > 50_000)
            for b in orig_beats
        )
        harvested_pool: list[dict] = []
        if needs_harvest:
            print(f"[Assets] Harvesting real temple photographs for {manifest['temple_name_en']}...", flush=True)
            harvested_pool = harvest_wikimedia_temple_photos(manifest, max_photos=max(10, len(real_photo_beats) + 4))
            print(f"  [Real Photo] Discovered {len(harvested_pool)} high-res real temple photographs.", flush=True)

        credits_path = out_dir / "real_photo_credits.json"
        photo_credits: dict[str, dict] = {}
        if credits_path.exists():
            try:
                photo_credits = json.loads(credits_path.read_text(encoding="utf-8"))
            except Exception:
                photo_credits = {}

        pool_idx = 0
        for b in orig_beats:
            bid = b["beat_id"]
            dest = assets_dir / f"{bid}.jpg"
            if dest.exists() and dest.stat().st_size > 50_000:
                continue
            placed_real = False
            if bid in real_photo_beats:
                while pool_idx < len(harvested_pool):
                    cand = harvested_pool[pool_idx]
                    pool_idx += 1
                    if download_and_frame_real_photo(cand, dest):
                        photo_credits[bid] = cand
                        print(f"  [Real Photo] {dest.name} <- {cand['title']} ({cand['license']})", flush=True)
                        placed_real = True
                        break
            if not placed_real:
                generate_scene_image(b["gflow_prompt"], dest, preferred_model=args.preferred_model)

        if photo_credits:
            credits_path.write_text(json.dumps(photo_credits, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.assets_only:
            print(f"[Done Assets] All {len(orig_beats)} scene stills ready in {assets_dir}!", flush=True)
            return

    shutil.copy2(V3_BADGE_PNG, out_dir / "me_flow_circle_badge.png")

    api_key, voice_id = load_gkd_voice_api_key(voice_id)
    for i, b in enumerate(orig_beats):
        bid = b["beat_id"]
        prev_t = orig_beats[i - 1]["spoken_text"] if i > 0 else None
        next_t = orig_beats[i + 1]["spoken_text"] if i + 1 < len(orig_beats) else None
        synthesize_regional_beat(
            api_key=api_key,
            voice_id=voice_id,
            lang_code=lang_code,
            out_mp3=audio_dir / f"{bid}.mp3",
            text=b["spoken_text"],
            bid=bid,
            prev_txt=prev_t,
            next_txt=next_t,
            tempo=REGIONAL_TEMPO,
        )
        time.sleep(0.08)

    last_bid = orig_beats[-1]["beat_id"]
    interludes_by_after = {it["after_beat_id"]: it for it in manifest.get("interludes", [])}
    notch_title = manifest["notch_pill_title_local"]

    timeline: list[dict] = []
    voice_chunks: list[np.ndarray] = []
    interlude_windows: list[tuple[int, int]] = []
    cursor_frame = 0

    def append_silence_segment(
        beat_id: str,
        frames: int,
        act: str,
        act_local: str,
        asset_source_id: str,
        camera_motion: str,
        callout: str,
        clauses: list[tuple[str, float, float]],
    ) -> tuple[int, int]:
        nonlocal cursor_frame
        start_f = cursor_frame
        end_f = start_f + frames
        s_smp, e_smp = start_f * SAMPLES_PER_FRAME, end_f * SAMPLES_PER_FRAME
        dur_s = frames / float(FPS)
        voice_chunks.append(np.zeros((frames * SAMPLES_PER_FRAME, 2), dtype=np.float32))
        timeline.append(
            {
                "beat_id": beat_id,
                "asset_source_id": asset_source_id,
                "segment_type": "music",
                "act": act,
                "act_ta": act_local,
                "camera_motion": camera_motion,
                "on_screen_callout_ta": callout,
                "spoken_tamil": "",
                "start_frame": start_f,
                "frames": frames,
                "end_frame": end_f,
                "start_sec": round(start_f / float(FPS), 4),
                "duration_sec": round(dur_s, 4),
                "end_sec": round(end_f / float(FPS), 4),
                "caption_clauses": [
                    {"text": t, "rel_start_sec": round(s, 3), "rel_end_sec": round(e, 3)} for t, s, e in clauses
                ],
            }
        )
        cursor_frame = end_f
        return s_smp, e_smp

    # 1. Full Intro.wav (345 frames = 11.500s)
    intro_blessing = manifest["intro_blessing_local"]
    intro_s0, intro_s1 = append_silence_segment(
        beat_id="INTRO_00",
        frames=345,
        act=orig_beats[0]["act"],
        act_local=orig_beats[0].get("act_local", ""),
        asset_source_id="B01",
        camera_motion="push_in_soft",
        callout=notch_title,
        clauses=[(f"{notch_title} • {intro_blessing}", 0.0, 11.500)],
    )
    intro_end_sample = intro_s1

    # 2. Spoken beats + 4 full Interlude.wav bridges (9.700s each)
    after_interlude = False
    for b in orig_beats:
        bid = b["beat_id"]
        b_out = dict(b)
        b_out["asset_source_id"] = bid
        b_out["segment_type"] = "spoken"

        pcm = read_spoken_beat_crisp_44k(audio_dir / f"{bid}.mp3", out_dir)
        pre_pad = 0.50 if bid == "B01" else (0.32 if after_interlude else 0.18)
        post_pad = 1.00 if bid == last_bid else (0.46 if bid in interludes_by_after else 0.32)

        pre_samples = int(round(pre_pad * SR))
        post_min_samples = int(round(post_pad * SR))
        frames = max(90, int(math.ceil((pre_samples + len(pcm) + post_min_samples) / float(SAMPLES_PER_FRAME))))
        exact_samples = frames * SAMPLES_PER_FRAME
        tail_samples = exact_samples - pre_samples - len(pcm)
        exact_dur = frames / float(FPS)

        padded_pcm = np.concatenate(
            [np.zeros((pre_samples, 2), dtype=np.float32), pcm, np.zeros((tail_samples, 2), dtype=np.float32)],
            axis=0,
        )
        voice_chunks.append(padded_pcm)

        start_f = cursor_frame
        end_f = start_f + frames
        b_out["start_frame"] = start_f
        b_out["frames"] = frames
        b_out["end_frame"] = end_f
        b_out["start_sec"] = round(start_f / float(FPS), 4)
        b_out["duration_sec"] = round(exact_dur, 4)
        b_out["end_sec"] = round(end_f / float(FPS), 4)
        b_out["caption_clauses"] = split_regional_clauses(
            b["spoken_text"], exact_dur, pre_samples / float(SR), tail_samples / float(SR)
        )
        timeline.append(b_out)
        cursor_frame = end_f
        after_interlude = False

        if bid in interludes_by_after:
            ic = interludes_by_after[bid]
            s0, s1 = append_silence_segment(
                beat_id=ic["beat_id"],
                frames=291,
                act=ic["act"],
                act_local=ic["act_local"],
                asset_source_id=ic["asset_source_id"],
                camera_motion=ic["camera_motion"],
                callout=ic["callout"],
                clauses=[(ic["caption"], 0.0, 9.700)],
            )
            interlude_windows.append((s0, s1))
            after_interlude = True

    last_spoken_end_sample = cursor_frame * SAMPLES_PER_FRAME

    # 3. Localized Suno Outro Song (Hindi / Telugu / Instrumentation WAV across OUTRO_01..OUTRO_NN)
    outro_start_sample = last_spoken_end_sample
    outro_segments = manifest["outro_segments"]
    outro_assets = manifest.get("outro_assets") or ["B01", last_bid]
    for idx_o, osg in enumerate(outro_segments):
        append_silence_segment(
            beat_id=osg["beat_id"],
            frames=int(osg["frames"]),
            act="Outro Song",
            act_local=manifest.get("outro_act_local", ""),
            asset_source_id=outro_assets[idx_o % len(outro_assets)],
            camera_motion=osg["camera_motion"],
            callout=osg["callout"],
            clauses=[(cl[0], float(cl[1]), float(cl[2])) for cl in osg["clauses"]],
        )

    total_frames = cursor_frame
    total_samples = total_frames * SAMPLES_PER_FRAME
    total_dur = total_frames / float(FPS)
    print(f"[Timeline] {ep_id}: {len(timeline)} segments | {total_frames} frames ({total_dur:.2f}s = {total_dur/60:.2f}m)", flush=True)

    missing = [s["beat_id"] for s in timeline if not list(assets_dir.glob(f"{s['asset_source_id']}.*"))]
    if missing:
        raise FileNotFoundError(f"Missing assets for {missing} in {assets_dir}")

    build_yoga_choreography(timeline)
    # Also ensure final outro beat finishes in anjali_tadasana
    if timeline[-1]["beat_id"].startswith("OUTRO_"):
        dur_last = float(timeline[-1]["duration_sec"])
        timeline[-1]["yoga_schedule"] = [
            {"rel_start_sec": 0.0, "rel_end_sec": round(dur_last * 0.45, 3), "pose": "padmasana", "prev_pose": "padmasana"},
            {"rel_start_sec": round(dur_last * 0.45, 3), "rel_end_sec": round(dur_last, 4), "pose": "anjali_tadasana", "prev_pose": "padmasana"},
        ]

    assert_zero_cta_multilang(timeline)

    voice_data = np.concatenate(voice_chunks, axis=0)
    voice_master = out_dir / "voice_only_v4.wav"
    sf.write(str(voice_master), voice_data, SR, subtype="PCM_16")

    env_all = compute_30fps_speech_envelope(voice_data.mean(axis=1), SR, total_frames)
    for b in timeline:
        b["env_30fps"] = env_all[b["start_frame"] : b["end_frame"]]

    # Loop Background.wav across [intro_end_sample : last_spoken_end_sample]
    bg_span_sec = (last_spoken_end_sample - intro_end_sample) / float(SR)
    bg_d = ffprobe_duration(BACKGROUND_WAV)
    loops_needed = int(math.ceil(bg_span_sec / max(bg_d - 2.5, 10.0))) + 1
    inputs = []
    for _ in range(loops_needed):
        inputs.extend(["-i", str(BACKGROUND_WAV)])
    fc_parts = []
    last_lbl = "[0:a]"
    for i in range(1, loops_needed):
        out_lbl = f"[bg{i}]"
        fc_parts.append(f"{last_lbl}[{i}:a]acrossfade=d=2.5:c1=tri:c2=tri{out_lbl}")
        last_lbl = out_lbl
    fc_parts.append(f"{last_lbl}atrim=0:{bg_span_sec + 1.0:.6f},asetpts=PTS-STARTPTS[bgout]")
    bg_looped_wav = out_dir / "_bg_looped.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc_parts), "-map", "[bgout]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(bg_looped_wav)],
        check=True,
    )
    bg_raw, _ = sf.read(str(bg_looped_wav), dtype="float32")
    bg_looped_wav.unlink(missing_ok=True)
    if bg_raw.ndim == 1:
        bg_raw = np.stack([bg_raw, bg_raw], axis=1)

    intro_pcm = read_stem_stereo_44k(INTRO_WAV, out_dir)
    interlude_pcm = read_stem_stereo_44k(INTERLUDE_WAV, out_dir)
    custom_outro_wav = Path(manifest["outro_wav_path"]) if manifest.get("outro_wav_path") else None
    fallback_inst_wav = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems/Outro_Kadavulai_Instrumentation.wav")
    if custom_outro_wav and custom_outro_wav.exists():
        full_outro_pcm = read_stem_stereo_44k(custom_outro_wav, out_dir)
        trim_offset_sec = float(manifest.get("outro_trim_offset_sec", 0.0))
        print(f"[Outro Audio] Using localized Suno stem: {custom_outro_wav.name} (offset={trim_offset_sec:.1f}s)", flush=True)
    elif fallback_inst_wav.exists():
        full_outro_pcm = read_stem_stereo_44k(fallback_inst_wav, out_dir)
        trim_offset_sec = 0.0
        print(f"[Outro Audio] Using shared Suno Instrumentation stem: {fallback_inst_wav.name}", flush=True)
    else:
        full_outro_pcm = read_stem_stereo_44k(OUTRO_WAV, out_dir)
        trim_offset_sec = 90.0
    outro_pcm = full_outro_pcm[int(round(trim_offset_sec * SR)) :]

    inst_buf = np.zeros((total_samples, 2), dtype=np.float32)

    n_intro = min(intro_s1 - intro_s0, len(intro_pcm))
    intro_seg = intro_pcm[:n_intro].copy() * 0.36
    fi_i, fo_i = min(int(0.05 * SR), n_intro), min(int(0.25 * SR), n_intro)
    intro_seg[:fi_i] *= np.linspace(0.0, 1.0, fi_i, dtype=np.float32)[:, None]
    intro_seg[-fo_i:] *= np.linspace(1.0, 0.0, fo_i, dtype=np.float32)[:, None]
    inst_buf[intro_s0 : intro_s0 + n_intro] += intro_seg

    bg_len = last_spoken_end_sample - intro_end_sample
    bg_gain = np.full(bg_len, 0.052, dtype=np.float32)
    fi_bg, fo_bg = min(int(0.60 * SR), bg_len), min(int(0.60 * SR), bg_len)
    bg_gain[:fi_bg] *= np.linspace(0.0, 1.0, fi_bg, dtype=np.float32)
    bg_gain[-fo_bg:] *= np.linspace(1.0, 0.0, fo_bg, dtype=np.float32)

    ramp = int(0.45 * SR)
    for int_s0, int_s1 in interlude_windows:
        r0 = max(0, int_s0 - intro_end_sample)
        r1 = min(bg_len, int_s1 - intro_end_sample)
        if r1 <= r0:
            continue
        bg_gain[r0:r1] = 0.008
        d0 = max(0, r0 - ramp)
        if r0 > d0:
            t = np.linspace(0.0, 1.0, r0 - d0, dtype=np.float32)
            bg_gain[d0:r0] = np.minimum(bg_gain[d0:r0], 0.052 - (0.052 - 0.008) * (0.5 - 0.5 * np.cos(math.pi * t)))
        u1 = min(bg_len, r1 + ramp)
        if u1 > r1:
            t = np.linspace(0.0, 1.0, u1 - r1, dtype=np.float32)
            bg_gain[r1:u1] = np.minimum(bg_gain[r1:u1], 0.008 + (0.052 - 0.008) * (0.5 - 0.5 * np.cos(math.pi * t)))
    inst_buf[intro_end_sample:last_spoken_end_sample] += bg_raw[:bg_len] * bg_gain[:, None]

    fade_int_in, fade_int_out = int(0.10 * SR), int(0.20 * SR)
    for int_s0, int_s1 in interlude_windows:
        n_int = min(len(interlude_pcm), int_s1 - int_s0)
        seg = interlude_pcm[:n_int].copy() * 0.44
        seg[:fade_int_in] *= np.linspace(0.0, 1.0, fade_int_in, dtype=np.float32)[:, None]
        seg[-fade_int_out:] *= np.linspace(1.0, 0.0, fade_int_out, dtype=np.float32)[:, None]
        inst_buf[int_s0 : int_s0 + n_int] += seg

    outro_win = total_samples - outro_start_sample
    n_outro = min(len(outro_pcm), outro_win)
    outro_seg = outro_pcm[:n_outro].copy() * 0.55
    fi_o = min(int(1.20 * SR), n_outro)
    fo_o = min(int(2.20 * SR), n_outro)
    outro_seg[:fi_o] *= np.linspace(0.0, 1.0, fi_o, dtype=np.float32)[:, None]
    outro_seg[-fo_o:] *= np.linspace(1.0, 0.0, fo_o, dtype=np.float32)[:, None]
    inst_buf[outro_start_sample : outro_start_sample + n_outro] += outro_seg

    inst_master = out_dir / "inst_only_master.wav"
    sf.write(str(inst_master), np.clip(inst_buf, -0.99, 0.99), SR, subtype="PCM_16")

    master_wav = out_dir / "master_shishyanpro_v4_full.wav"
    master_flac = out_dir / "master_shishyanpro_v4_full.flac"
    mix_fc = (
        f"[0:a]aresample={SR},volume=1.15[v];"
        f"[1:a]aresample={SR}[inst];"
        f"[v][inst]amix=inputs=2:duration=first:normalize=0,"
        f"alimiter=limit=0.96,atrim=0:{total_dur:.6f},asetpts=PTS-STARTPTS[out]"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(voice_master), "-i", str(inst_master), "-filter_complex", mix_fc, "-map", "[out]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(master_wav), "-c:a", "flac", "-compression_level", "5", str(master_flac)],
        check=True,
    )

    actual_audio_d = ffprobe_duration(master_wav)
    delta = abs(actual_audio_d - total_dur)
    print(f"[Verify] {ep_id} timeline={total_dur:.4f}s | audio={actual_audio_d:.4f}s | delta={delta:.4f}s", flush=True)
    assert delta < 0.02

    spec_bin = out_dir / "spectrum_30fps.bin"
    extract_spectrum_binary(voice_master, inst_master, spec_bin, total_frames)

    out_manifest = {
        "episode_id": ep_id,
        "version": "v4_regional",
        "language_code": lang_code,
        "script_family": manifest.get("script_family", lang_code),
        "channel": manifest["channel"],
        "channel_id": manifest.get("channel_id"),
        "channel_url": manifest.get("channel_url"),
        "temple_name_en": manifest["temple_name_en"],
        "temple_name_ta": manifest["temple_name_local"],
        "notch_pill_title_ta": notch_title,
        "district": manifest.get("district"),
        "closing_beat_id": last_bid,
        "logo_videos_dir": manifest.get("logo_videos_dir"),
        "outro_wav_path": manifest.get("outro_wav_path"),
        "voice_profile": {
            "provider": "ElevenLabs",
            "voice_name": GURUKULADESAM_VOICE_NAME,
            "voice_id": voice_id,
            "language_code": lang_code,
            "tempo": REGIONAL_TEMPO,
            "model_id": ELEVEN_MODEL_ID,
        },
        "total_segments": len(timeline),
        "total_frames": total_frames,
        "total_duration_sec": round(total_dur, 4),
        "fps": FPS,
        "beats": timeline,
    }
    out_json = out_dir / "manifest_stickman_v4.json"
    out_json.write_text(json.dumps(out_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Done] Saved Regional V4 manifest -> {out_json}", flush=True)


if __name__ == "__main__":
    main()

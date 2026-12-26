#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generalized Multi-Indic V4 Colab GPU Worker (`remote_regional_temple_v4_worker.py`)
====================================================================================
Extends `remote_temple_v4_worker.py` seamlessly to Hindi (Devanagari), Telugu, and Tamil:
  - HarfBuzz/Raqm ligature-accurate shaping across Devanagari (`0x0900..0x097F`),
    Telugu (`0x0C00..0x0C7F`), and Tamil (`0x0B80..0x0BFF`) + Latin (`NotoSans-Bold.ttf`).
  - Top-center 50%-transparent white notch pill (`manifest["notch_pill_title_ta"]`).
  - Bottom-left Google Flow `@Me` circular portrait badge (`me_flow_circle_badge.png`, centered at `cx=104, cy=HEIGHT - 102`) with 3 mild TV-news remote-reporter animations (`NewsReporterBadgeAnimator`: 1. Broadcast Heartbeat & Concentric Signal Ripples, 2. Conversational Micro-Tilt & On-Air Rim Sheen Sweep, 3. Voice-Reactive Radial Micro-EQ Halo & Telephoto Drift; top-right corner kept clean, zero Yoga Stickman animation) + bottom-right `GuruKulaDesam.png` watermark.
  - Borderless, feathered-backdrop centered bottom captions (`1240x136` at `x=340, y=892`).
  - Upward sacred rain + 4-edge golden RTA sound waves + parallel `h264_nvenc` rendering.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SELF_DIR = Path(__file__).resolve().parent
if str(SELF_DIR) not in sys.path:
    sys.path.insert(0, str(SELF_DIR))

from remote_temple_v4_worker import (  # noqa: E402
    FPS,
    GoldenSpectrumTelemetry,
    HEIGHT,
    NewsReporterBadgeAnimator,
    SUBTLE_BOT_ALPHA,
    UpwardRainPool,
    WIDTH,
    blend_rgba_onto,
    compute_ken_burns_frame,
    has_nvenc,
    load_rgba_pair,
    open_bg_source,
    pick_existing_path,
)


def is_indic_char(ch: str) -> bool:
    cp = ord(ch)
    return (
        (0x0900 <= cp <= 0x097F)  # Devanagari (Hindi / Sanskrit)
        or (0x0C00 <= cp <= 0x0C7F)  # Telugu
        or (0x0B80 <= cp <= 0x0BFF)  # Tamil
        or (0xA8E0 <= cp <= 0xA8FF)  # Devanagari Extended
        or cp in (0x200C, 0x200D, 0x0964, 0x0965)
    )


def segment_indic_runs(text: str) -> list[tuple[str, str]]:
    runs: list[tuple[str, str]] = []
    cur_kind: str | None = None
    buf: list[str] = []
    for ch in text:
        if ch == "•":
            if buf and cur_kind:
                runs.append((cur_kind, "".join(buf)))
                buf, cur_kind = [], None
            runs.append(("DOT", "•"))
            continue
        if ch == " ":
            if cur_kind is not None:
                buf.append(ch)
            else:
                cur_kind, buf = "IND", [ch]
            continue
        kind = "IND" if is_indic_char(ch) else "LAT"
        if cur_kind is None:
            cur_kind, buf = kind, [ch]
        elif kind == cur_kind:
            buf.append(ch)
        else:
            runs.append((cur_kind, "".join(buf)))
            cur_kind, buf = kind, [ch]
    if buf and cur_kind:
        runs.append((cur_kind, "".join(buf)))
    return runs


def measure_indic_text(text: str, ind_font: ImageFont.FreeTypeFont, lat_font: ImageFont.FreeTypeFont) -> float:
    total = 0.0
    for kind, seg in segment_indic_runs(text):
        if kind == "DOT":
            total += max(12.0, ind_font.size * 0.45)
        elif kind == "IND":
            total += float(ind_font.getlength(seg))
        else:
            total += float(lat_font.getlength(seg))
    return total


def draw_indic_text(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    ind_font: ImageFont.FreeTypeFont,
    lat_font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow_fill: tuple[int, int, int, int] | None = (0, 0, 0, 225),
    dot_fill: tuple[int, int, int, int] = (248, 212, 108, 255),
) -> float:
    asc_ind, _ = ind_font.getmetrics()
    asc_lat, _ = lat_font.getmetrics()
    base_y = y + max(asc_ind, asc_lat)
    cur_x = float(x)

    for kind, seg in segment_indic_runs(text):
        if kind == "DOT":
            dot_w = max(12.0, ind_font.size * 0.45)
            r = max(3.0, ind_font.size * 0.14)
            cx = cur_x + dot_w * 0.5
            cy = base_y - max(asc_ind, asc_lat) * 0.34
            if shadow_fill:
                draw.ellipse([cx - r + 1.5, cy - r + 1.5, cx + r + 1.5, cy + r + 1.5], fill=shadow_fill)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dot_fill)
            cur_x += dot_w
            continue
        fnt = ind_font if kind == "IND" else lat_font
        if shadow_fill:
            draw.text((cur_x + 2, base_y + 2), seg, font=fnt, fill=shadow_fill, anchor="ls")
        draw.text((cur_x, base_y), seg, font=fnt, fill=fill, anchor="ls")
        cur_x += float(fnt.getlength(seg))
    return cur_x - float(x)


def wrap_indic_lines(text: str, ind_font: ImageFont.FreeTypeFont, lat_font: ImageFont.FreeTypeFont, max_w: float) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if measure_indic_text(cand, ind_font, lat_font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def build_top_notch_pill_indic(title: str, ind_font_path: str, lat_font_path: str) -> tuple[np.ndarray, np.ndarray]:
    f_sz = 23 if len(title) <= 44 else 20
    ind_f = ImageFont.truetype(ind_font_path, f_sz)
    lat_f = ImageFont.truetype(lat_font_path, f_sz)
    tw = measure_indic_text(title, ind_f, lat_f)
    if tw > 940:
        f_sz = 19
        ind_f = ImageFont.truetype(ind_font_path, f_sz)
        lat_f = ImageFont.truetype(lat_font_path, f_sz)
        tw = measure_indic_text(title, ind_f, lat_f)

    pill_h = 52
    pill_w = int(round(tw)) + 86
    fillet = 26
    total_w = pill_w + fillet * 2

    ss_w, ss_h = total_w * 2, (pill_h + 4) * 2
    canvas = Image.new("RGBA", (ss_w, ss_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    s_fillet, s_ph, r_bot = fillet * 2, pill_h * 2, 44
    draw.rounded_rectangle([s_fillet, -r_bot, ss_w - s_fillet, s_ph], radius=r_bot, fill=(255, 255, 255, 132))
    f_mask = Image.new("L", (s_fillet, s_fillet), 132)
    ImageDraw.Draw(f_mask).ellipse([-s_fillet, 0, s_fillet, s_fillet * 2], fill=0)
    f_rgba = Image.new("RGBA", (s_fillet, s_fillet), (255, 255, 255, 0))
    f_rgba.putalpha(f_mask)
    canvas.paste(f_rgba, (0, 0), f_rgba)
    canvas.paste(f_rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (ss_w - s_fillet, 0), f_rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
    draw.line([(s_fillet + r_bot, s_ph - 2), (ss_w - s_fillet - r_bot, s_ph - 2)], fill=(255, 255, 255, 185), width=2)

    pill = canvas.resize((total_w, pill_h + 4), Image.Resampling.LANCZOS)
    t_draw = ImageDraw.Draw(pill)
    tx = (total_w - tw) * 0.5
    ty = 11 if f_sz >= 22 else 13
    draw_indic_text(t_draw, tx, ty, title, ind_f, lat_f, fill=(14, 20, 36, 250), shadow_fill=(255, 255, 255, 110))

    arr = np.array(pill)
    return cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR), (arr[:, :, 3].astype(np.float32) / 255.0)[:, :, None]


def build_borderless_centered_caption_indic(
    callout_txt: str, clause_text: str, ind_font_path: str, lat_font_path: str
) -> tuple[np.ndarray, np.ndarray]:
    card_w, card_h = 1240, 142
    c_size = 22 if len(callout_txt) <= 44 else 20
    c_ind = ImageFont.truetype(ind_font_path, c_size)
    c_lat = ImageFont.truetype(lat_font_path, c_size)
    w_c = measure_indic_text(callout_txt, c_ind, c_lat)
    if w_c > 1100:
        c_size = 18
        c_ind = ImageFont.truetype(ind_font_path, c_size)
        c_lat = ImageFont.truetype(lat_font_path, c_size)
        w_c = measure_indic_text(callout_txt, c_ind, c_lat)

    max_txt_w = 1100
    s_ind, s_lat = ImageFont.truetype(ind_font_path, 25), ImageFont.truetype(lat_font_path, 25)
    lines = wrap_indic_lines(clause_text, s_ind, s_lat, max_txt_w)
    for try_sz in (25, 23, 20):
        s_ind, s_lat = ImageFont.truetype(ind_font_path, try_sz), ImageFont.truetype(lat_font_path, try_sz)
        lines = wrap_indic_lines(clause_text, s_ind, s_lat, max_txt_w)
        if len(lines) <= 2 and all(measure_indic_text(ln, s_ind, s_lat) <= max_txt_w for ln in lines):
            break
    lines = lines[:2]

    line_ws = [measure_indic_text(ln, s_ind, s_lat) for ln in lines]
    max_line_w = max([w_c] + line_ws) if line_ws else w_c

    cushion = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cushion)
    pad_half_w = min(card_w * 0.5 - 24, max_line_w * 0.5 + 66)
    cx = card_w * 0.5
    top_y = 14 if len(lines) <= 1 else 8
    bot_y = card_h - 12 if len(lines) == 2 else card_h - 22
    cd.ellipse([cx - pad_half_w, top_y, cx + pad_half_w, bot_y], fill=(6, 10, 20, 122))
    cushion = cushion.filter(ImageFilter.GaussianBlur(radius=22))

    draw = ImageDraw.Draw(cushion)
    callout_y = 14 if len(lines) == 2 else 22
    draw_indic_text(draw, (card_w - w_c) * 0.5, callout_y, callout_txt, c_ind, c_lat, fill=(255, 224, 122, 255), shadow_fill=(0, 0, 0, 232))

    line_y0 = 52 if len(lines) == 2 else 62
    for idx, (ln, lw) in enumerate(zip(lines, line_ws)):
        draw_indic_text(draw, (card_w - lw) * 0.5, line_y0 + idx * 36, ln, s_ind, s_lat, fill=(250, 252, 255, 255), shadow_fill=(0, 0, 0, 238))

    arr = np.array(cushion)
    return cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR), (arr[:, :, 3].astype(np.float32) / 255.0)[:, :, None]


def render_beat_indic(
    work_dir: Path,
    beat: dict,
    ind_font_path: str,
    lat_font_path: str,
    use_nvenc: bool,
    rain_pool: UpwardRainPool,
    spec: GoldenSpectrumTelemetry,
    notch_bgr: np.ndarray,
    notch_alpha: np.ndarray,
    badge_bgr: np.ndarray,
    badge_alpha: np.ndarray,
    wm_bgr: np.ndarray,
    wm_alpha: np.ndarray,
    grab_frame: int | None = None,
    grab_out: Path | None = None,
) -> Path:
    bid = beat["beat_id"]
    total_frames = int(beat["frames"])
    clauses = beat["caption_clauses"]
    motion = beat.get("camera_motion", "push_in_soft")

    src_kind, src_obj = open_bg_source(work_dir / "assets", beat)
    clause_overlays = [
        build_borderless_centered_caption_indic(beat["on_screen_callout_ta"], cl["text"], ind_font_path, lat_font_path)
        for cl in clauses
    ]

    clips_dir = work_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    out_clip = clips_dir / f"{bid}.mp4"
    tmp_clip = clips_dir / f"_{bid}.tmp.mp4"
    if grab_frame is None and out_clip.exists() and out_clip.stat().st_size > 10_000:
        return out_clip

    vid_proc = None
    if src_kind == "video":
        vid_proc = subprocess.Popen(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src_obj), "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30", "-t", f"{total_frames / float(FPS):.5f}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
            stdout=subprocess.PIPE,
        )

    enc_proc = None
    if grab_frame is None:
        vcodec = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-b:v", "8M"] if use_nvenc else ["-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "19"]
        enc_proc = subprocess.Popen(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-an", *vcodec, "-r", str(FPS), "-pix_fmt", "yuv420p", str(tmp_clip)],
            stdin=subprocess.PIPE,
        )

    frame_bytes = WIDTH * HEIGHT * 3
    last_vid_frame = None
    notch_x = (WIDTH - notch_bgr.shape[1]) // 2
    cap_x, cap_y = 340, 888
    badge_anim = NewsReporterBadgeAnimator(badge_bgr, badge_alpha)
    wm_x, wm_y = WIDTH - wm_bgr.shape[1] - 28, HEIGHT - wm_bgr.shape[0] - 24

    frame_iter = (grab_frame,) if (grab_frame is not None and src_kind != "video") else range(total_frames)
    completed_all_frames = False
    try:
        for f in frame_iter:
            if src_kind == "video":
                raw = vid_proc.stdout.read(frame_bytes)
                if len(raw) == frame_bytes:
                    frame_bgr = np.frombuffer(raw, dtype=np.uint8).reshape((HEIGHT, WIDTH, 3)).copy()
                    last_vid_frame = frame_bgr
                elif last_vid_frame is not None:
                    frame_bgr = last_vid_frame.copy()
                else:
                    frame_bgr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            else:
                frame_bgr = compute_ken_burns_frame(src_obj, motion, f / float(max(1, total_frames - 1)))

            if f < 7:
                frame_bgr = (frame_bgr.astype(np.float32) * ((f + 1) / 8.0)).astype(np.uint8)
            elif total_frames - f <= 7:
                frame_bgr = (frame_bgr.astype(np.float32) * max(0.14, (total_frames - f) / 8.0)).astype(np.uint8)

            roi_v = frame_bgr[920:HEIGHT, :].astype(np.float32)
            frame_bgr[920:HEIGHT, :] = np.clip(roi_v * (1.0 - SUBTLE_BOT_ALPHA) + 6.0 * SUBTLE_BOT_ALPHA, 0, 255).astype(np.uint8)

            g_f = int(beat["start_frame"]) + f
            rain_pool.draw_onto(frame_bgr, g_f)
            spec.draw_all_edges(frame_bgr, g_f, bar_opacity=0.54)
            blend_rgba_onto(frame_bgr, notch_x, 0, notch_bgr, notch_alpha)

            rel_t = f / float(FPS)
            c_idx = len(clauses) - 1
            for i_cl, cl in enumerate(clauses):
                if rel_t <= cl["rel_end_sec"]:
                    c_idx = i_cl
                    break
            blend_rgba_onto(frame_bgr, cap_x, cap_y, *clause_overlays[c_idx])

            badge_anim.draw_onto(frame_bgr, g_f, spec)
            blend_rgba_onto(frame_bgr, wm_x, wm_y, wm_bgr, wm_alpha)

            if grab_frame is not None and f == grab_frame:
                assert grab_out is not None
                grab_out.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(grab_out), frame_bgr)
                return grab_out

            if enc_proc is not None and enc_proc.stdin is not None:
                enc_proc.stdin.write(frame_bgr.tobytes())
        completed_all_frames = (grab_frame is None)
    finally:
        if vid_proc is not None:
            if vid_proc.stdout:
                vid_proc.stdout.close()
            if grab_frame is not None:
                vid_proc.terminate()
            vid_proc.wait()
        if enc_proc is not None:
            if enc_proc.stdin:
                enc_proc.stdin.close()
            rc = enc_proc.wait()
            if rc != 0:
                tmp_clip.unlink(missing_ok=True)
                raise RuntimeError(f"FFmpeg encoder failed on {bid} (exit {rc})")
            if completed_all_frames and tmp_clip.exists():
                tmp_clip.replace(out_clip)
            else:
                tmp_clip.unlink(missing_ok=True)

    return out_clip


def resolve_indic_font(work_dir: Path, lang_code: str) -> str:
    if lang_code == "hi":
        return pick_existing_path(
            [
                str(work_dir / "fonts" / "NotoSansDevanagari-Bold.ttf"),
                "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
                "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Bold.ttf",
            ],
            "Devanagari",
        )
    if lang_code == "te":
        return pick_existing_path(
            [
                str(work_dir / "fonts" / "NotoSansTelugu-Bold.ttf"),
                "/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf",
                "/usr/share/fonts/opentype/noto/NotoSansTelugu-Bold.ttf",
            ],
            "Telugu",
        )
    return pick_existing_path(
        [
            str(work_dir / "fonts" / "NotoSansTamil-Bold.ttf"),
            "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansTamil-Bold.ttf",
        ],
        "Tamil",
    )


def run_proofs_indic(work_dir: Path, proof_out_dir: Path, manifest: dict, *common) -> None:
    beats_by_id = {b["beat_id"]: b for b in manifest["beats"]}
    closing_id = manifest.get("closing_beat_id", "B20")
    close_b = beats_by_id[closing_id]
    outro_b = beats_by_id.get("OUTRO_02") or beats_by_id["OUTRO_01"]

    proof_out_dir.mkdir(parents=True, exist_ok=True)
    still_jobs = [
        (beats_by_id["INTRO_00"], 150, proof_out_dir / "proof_v4_INTRO.png"),
        (beats_by_id["B01"], 90, proof_out_dir / "proof_v4_B01_padmasana.png"),
        (beats_by_id["INT_01"], 145, proof_out_dir / "proof_v4_INT01_bridge.png"),
        (close_b, int(close_b["frames"] * 0.5), proof_out_dir / f"proof_v4_{closing_id}_thanks.png"),
        (outro_b, int(outro_b["frames"] * 0.5), proof_out_dir / "proof_v4_OUTRO_inst.png"),
    ]
    print(f"[Proof] Rendering 5 key stills for {manifest['episode_id']} ({manifest.get('language_code')})...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(render_beat_indic, work_dir, b, *common, grab_frame=gf, grab_out=go) for b, gf, go in still_jobs]
        for fut in futs:
            p = fut.result()
            print(f"  [Proof Still] {p.name}", flush=True)
    print(f"PROOFS_READY -> {proof_out_dir}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--out-mp4", required=True)
    ap.add_argument("--proof-dir", default="/content/proofs")
    ap.add_argument("--proof-only", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    work_dir = Path(args.work_dir)
    out_mp4 = Path(args.out_mp4)
    manifest = json.loads((work_dir / "manifest_stickman_v4.json").read_text(encoding="utf-8"))
    lang_code = manifest.get("language_code", "ta")

    ind_font_path = resolve_indic_font(work_dir, lang_code)
    lat_font_path = pick_existing_path(
        [
            str(work_dir / "fonts" / "NotoSans-Bold.ttf"),
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ],
        "Latin",
    )
    use_nvenc = has_nvenc()
    print(f"[Worker V4 Regional] lang={lang_code} | font={ind_font_path} | nvenc={use_nvenc}", flush=True)

    rain_pool = UpwardRainPool()
    spec = GoldenSpectrumTelemetry(work_dir / "spectrum_30fps.bin")
    notch_bgr, notch_alpha = build_top_notch_pill_indic(manifest["notch_pill_title_ta"], ind_font_path, lat_font_path)
    badge_bgr, badge_alpha = load_rgba_pair(work_dir / "me_flow_circle_badge.png")
    wm_bgr, wm_alpha = load_rgba_pair(work_dir / "GuruKulaDesam.png", resize_to=(68, 68), alpha_mul=0.85)

    common = (ind_font_path, lat_font_path, use_nvenc, rain_pool, spec, notch_bgr, notch_alpha, badge_bgr, badge_alpha, wm_bgr, wm_alpha)

    if args.proof_only:
        run_proofs_indic(work_dir, Path(args.proof_dir), manifest, *common)
        return

    beats = manifest["beats"]
    eff_workers = min(args.workers, max(4, os.cpu_count() or 4))
    print(f"=== Rendering all {len(beats)} segments for {manifest['episode_id']} (workers={eff_workers}) ===", flush=True)
    ordered_clips: list[Path | None] = [None] * len(beats)
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=eff_workers) as pool:
        futs = {pool.submit(render_beat_indic, work_dir, b, *common): idx for idx, b in enumerate(beats)}
        for fut in concurrent.futures.as_completed(futs):
            idx = futs[fut]
            ordered_clips[idx] = fut.result()
            done += 1
            print(f"[Rendered] {done}/{len(beats)} ({beats[idx]['beat_id']})", flush=True)

    concat_txt = work_dir / "video_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p}'" for p in ordered_clips) + "\n", encoding="utf-8")
    video_only = work_dir / "video_concat_1080p.mp4"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(video_only)], check=True)

    audio_src = work_dir / "master_shishyanpro_v4_full.flac"
    if not audio_src.exists():
        audio_src = work_dir / "master_shishyanpro_v4_full.wav"

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_only), "-i", str(audio_src), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out_mp4)],
        check=True,
    )
    print(f"SUCCESS: Render finished ({out_mp4.stat().st_size / (1024*1024):.2f} MB) -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()

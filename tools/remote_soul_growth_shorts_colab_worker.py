#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Colab GPU/CPU Fast Worker: Renders 1080x1920 @ 30fps `15/75/10` Soul-Growth Shorts
with native 9:16 2.5D Ken Burns living cinema, HarfBuzz/Raqm Tamil typography,
48 perimeter deepams, bottom-center logo, and pure-uint8 band compositing.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
OV_W, OV_H = 1144, 2036  # ~1.06x overscan for smooth Ken Burns
FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf"


def _check_nvenc() -> bool:
    try:
        r = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True, timeout=10,
        )
        return r.returncode == 0
    except Exception:
        return False


HAS_NVENC = _check_nvenc()
print(f"ENCODER_MODE: {'h264_nvenc (GPU)' if HAS_NVENC else 'libx264 (CPU)'}", flush=True)


def _wrap_tamil(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int) -> list[str]:
    words = text.strip().split()
    lines: list[str] = []
    cur = ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        bx = draw.textbbox((0, 0), trial, font=font)
        if (bx[2] - bx[0]) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
            if len(lines) >= max_lines - 1:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines


def _draw_shadowed_centered(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    y_start: int,
    line_h: int,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    stroke_w: int = 4,
) -> None:
    y = y_start
    for ln in lines:
        bx = draw.textbbox((0, 0), ln, font=font)
        tw = bx[2] - bx[0]
        x = (W - tw) // 2
        draw.text((x + 3, y + 4), ln, font=font, fill=(0, 0, 0, 225))
        draw.text((x, y), ln, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=(10, 8, 18, 255))
        y += line_h


def _build_vignette_u16() -> tuple[np.ndarray, np.ndarray]:
    """Fixed-point Q8 vignette multipliers for top (0..320) and bottom (1460..1920)."""
    top = np.ones((320, 1, 1), dtype=np.uint16) * 256
    for y in range(320):
        top[y, 0, 0] = int(round((1.0 - 0.55 * (1.0 - y / 320.0)) * 256))
    bot = np.ones((H - 1460, 1, 1), dtype=np.uint16) * 256
    for y in range(1460, H):
        bot[y - 1460, 0, 0] = int(round((1.0 - 0.62 * ((y - 1460) / float(H - 1460))) * 256))
    return top, bot


VIG_TOP_U16, VIG_BOT_U16 = _build_vignette_u16()


def _prep_band_u16(rgba_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    rgb = rgba_arr[:, :, :3].astype(np.uint16)
    a = rgba_arr[:, :, 3:4].astype(np.uint16)
    return rgb * a, 256 - a


def build_overlay_layers(job: dict[str, Any], work_dir: Path) -> tuple[dict[str, tuple[np.ndarray, np.ndarray]], list[tuple[float, float, int, int, np.ndarray, np.ndarray]]]:
    layout = ImageFont.Layout.RAQM if hasattr(ImageFont, "Layout") else 0
    f_series = ImageFont.truetype(FONT_BOLD, 34, layout_engine=layout)
    f_title = ImageFont.truetype(FONT_BOLD, 32, layout_engine=layout)
    f_cap = ImageFont.truetype(FONT_BOLD, 32, layout_engine=layout)

    diya_im = Image.open(work_dir / "shorts_diyas_48_overlay.png").convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    hdr_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hdraw = ImageDraw.Draw(hdr_im)
    _draw_shadowed_centered(hdraw, [job["header_series"]], 66, 46, f_series, (255, 213, 79, 255), stroke_w=4)
    title_lines = _wrap_tamil(hdraw, job["header_title"], f_title, max_w=900, max_lines=2)
    _draw_shadowed_centered(hdraw, title_lines, 120, 42, f_title, (255, 255, 255, 255), stroke_w=4)

    s_arr = np.asarray(Image.alpha_composite(diya_im, hdr_im), dtype=np.uint8)
    bands = {
        "top": _prep_band_u16(s_arr[0:320, :, :]),
        "bot": _prep_band_u16(s_arr[1460:H, :, :]),
        "left": _prep_band_u16(s_arr[320:1460, 0:84, :]),
        "right": _prep_band_u16(s_arr[320:1460, W - 84:W, :]),
    }

    y0, y1 = 1510, 1720
    clause_layers: list[tuple[float, float, int, int, np.ndarray, np.ndarray]] = []
    for cl in job["clauses"]:
        cim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cdraw = ImageDraw.Draw(cim)
        cl_lines = _wrap_tamil(cdraw, cl["text"], f_cap, max_w=910, max_lines=3)
        _draw_shadowed_centered(cdraw, cl_lines, 1525, 45, f_cap, (255, 248, 225, 255), stroke_w=4)
        carr = np.asarray(cim, dtype=np.uint8)[y0:y1, :, :]
        c_rgb_u16, c_inva_u16 = _prep_band_u16(carr)
        clause_layers.append((float(cl["start"]), float(cl["end"]), y0, y1, c_rgb_u16, c_inva_u16))

    return bands, clause_layers


def load_scenes_pil(scene_rels: list[str], work_dir: Path) -> list[Image.Image]:
    return [Image.open(work_dir / rel).convert("RGB").resize((OV_W, OV_H), Image.Resampling.LANCZOS) for rel in scene_rels]


def _crop_ken_burns_u8(pil: Image.Image, prog: float, zoom_in: bool) -> np.ndarray:
    u = max(0.0, min(1.0, prog))
    uq = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
    scale = (1.0 + 0.055 * uq) if zoom_in else (1.055 - 0.055 * uq)
    cw = min(OV_W, max(W, int(round(OV_W / scale))))
    ch = min(OV_H, max(H, int(round(OV_H / scale))))
    dx = int(round(8.0 * (1.0 if zoom_in else -1.0) * math.sin(math.pi * uq)))
    x0 = max(0, min(OV_W - cw, (OV_W - cw) // 2 + dx))
    y0 = (OV_H - ch) // 2
    crop = pil.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)
    return np.asarray(crop, dtype=np.uint8).copy()


def _blend_band_u8(dst: np.ndarray, rgb_u16: np.ndarray, inv_a_u16: np.ndarray) -> np.ndarray:
    return ((dst.astype(np.uint16) * inv_a_u16 + rgb_u16) >> 8).astype(np.uint8)


def render_one_short(job: dict[str, Any], work_dir: Path, out_dir: Path, proof_only: bool = False) -> str:
    dur = float(job["duration"])
    total_frames = int(math.ceil(dur * FPS))
    scenes = load_scenes_pil(job["scene_rels"], work_dir)
    bands, clause_layers = build_overlay_layers(job, work_dir)

    n_sc = len(scenes)
    seg_len = total_frames / n_sc
    xf_frames = int(0.85 * FPS)

    def compose_frame(f_idx: int) -> np.ndarray:
        t_sec = f_idx / FPS
        sc_idx = min(n_sc - 1, int(f_idx // seg_len))
        local_f = f_idx - sc_idx * seg_len
        prog = min(1.0, local_f / max(1.0, seg_len))
        frame = _crop_ken_burns_u8(scenes[sc_idx], prog, zoom_in=(sc_idx % 2 == 0))

        if sc_idx < n_sc - 1 and (seg_len - local_f) < xf_frames:
            u = 1.0 - (seg_len - local_f) / xf_frames
            alpha_u16 = int(round((u * u * (3.0 - 2.0 * u)) * 256))
            nxt = _crop_ken_burns_u8(scenes[sc_idx + 1], 0.0, zoom_in=((sc_idx + 1) % 2 == 0))
            frame = ((frame.astype(np.uint16) * (256 - alpha_u16) + nxt.astype(np.uint16) * alpha_u16) >> 8).astype(np.uint8)

        # Vignette + static overlay only on outer bands (center 912x1140 untouched!)
        frame[0:320] = ((frame[0:320].astype(np.uint16) * VIG_TOP_U16) >> 8).astype(np.uint8)
        frame[1460:H] = ((frame[1460:H].astype(np.uint16) * VIG_BOT_U16) >> 8).astype(np.uint8)

        t_rgb, t_inva = bands["top"]
        b_rgb, b_inva = bands["bot"]
        l_rgb, l_inva = bands["left"]
        r_rgb, r_inva = bands["right"]
        frame[0:320] = _blend_band_u8(frame[0:320], t_rgb, t_inva)
        frame[1460:H] = _blend_band_u8(frame[1460:H], b_rgb, b_inva)
        frame[320:1460, 0:84] = _blend_band_u8(frame[320:1460, 0:84], l_rgb, l_inva)
        frame[320:1460, W - 84:W] = _blend_band_u8(frame[320:1460, W - 84:W], r_rgb, r_inva)

        for st, en, y0, y1, c_rgb, c_inva in clause_layers:
            if st <= t_sec <= en + 0.12:
                frame[y0:y1] = _blend_band_u8(frame[y0:y1], c_rgb, c_inva)
                break

        return frame

    if proof_only:
        mid_f = min(total_frames - 1, int(6.0 * FPS))
        out_png = out_dir / f"proof_{job['code']}.png"
        Image.fromarray(compose_frame(mid_f)).save(out_png)
        return str(out_png)

    out_mp4 = out_dir / job["out_mp4"]
    audio_path = work_dir / job["audio_rel"]
    ff_log = out_dir / f"{job['code']}_ffmpeg.log"
    enc = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "20"] if HAS_NVENC else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]
    cmd = [
        "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_path),
        *enc, "-pix_fmt", "yuv420p", "-g", "30", "-colorspace", "bt709",
        "-c:a", "copy", "-shortest",
        str(out_mp4),
    ]
    with open(ff_log, "wb") as logf:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=logf)
        assert proc.stdin is not None
        for f_i in range(total_frames):
            proc.stdin.write(compose_frame(f_i).tobytes())
            if f_i > 0 and f_i % 600 == 0:
                print(f"[{job['code']}] {f_i}/{total_frames} frames ({100*f_i//total_frames}%)", flush=True)
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        err = ff_log.read_text(encoding="utf-8", errors="ignore")
        raise RuntimeError(f"FFmpeg failed on {job['out_mp4']}: {err[-400:]}")
    return str(out_mp4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", default="/content/soul_val3")
    ap.add_argument("--out-dir", default="/content/soul_val3/rendered")
    ap.add_argument("--workers", type=int, default=4 if HAS_NVENC else 2)
    ap.add_argument("--proof-only", action="store_true")
    args = ap.parse_args()

    work_dir = Path(args.work_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = json.loads((work_dir / "manifest.json").read_text(encoding="utf-8"))["jobs"]

    if args.proof_only:
        for j in jobs:
            p = render_one_short(j, work_dir, out_dir, proof_only=True)
            print(f"PROOF_OK:{p}", flush=True)
        return

    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(render_one_short, j, work_dir, out_dir, False): j for j in jobs}
        for fut in as_completed(futs):
            res = fut.result()
            print(f"RENDERED: {Path(res).name}", flush=True)

    print("ALL_VALIDATION_SHORTS_DONE", flush=True)


if __name__ == "__main__":
    main()

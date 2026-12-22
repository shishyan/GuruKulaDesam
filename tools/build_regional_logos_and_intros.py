#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Localized Guru Kula Desam Circular RGBA Emblem & Clean 3s Animated Intro Video Builder
======================================================================================
Pure Pillow + NumPy + FFmpeg implementation (zero OpenCV dependency).

CLEAN LOGO INTRO STANDARD (Mandatory for Hindi `@gurukuladesh` & Telugu `@gurukuladesham`):
  - Keep the opening emblem **simple, regal, and 100% unobstructed**, matching the Tamil
    `Logo Videos` visual clarity.
  - **ZERO lines, ribbons, X-strokes, lightning, or geometric streaks** drawn over or across
    the logo emblem, deity, or banner text.
  - **ZERO dots, sparks, or particles** drawn inside or over the circular emblem (any soft
    warm out-of-focus bokeh is strictly masked *outside* the outer green ring, behind the logo).
  - Full-presence centered circular emblem (~88–92% of 1080p frame height) with a serene,
    slow gentle zoom-in (`1.00 -> 1.04`) and soft warm radial ambient halo strictly *behind*
    the emblem over a softly darkened, blurred sacred temple/mountain backdrop.
  - `gkd_logo_intro.py` then crossfades this muted (`-an`) logo cleanly across `[0.0s .. 3.0s]`
    (`1.8s` hold + `1.2s` smooth alpha dissolve) over the episode's own `Intro.wav`.
"""
from __future__ import annotations

import argparse
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BRAND_DIRS = (
    Path("/home/shishyan/GitHub/Shishyan/GuruKulaDesam/data/brand/regional_logos"),
    Path("/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos"),
)
LOGO_VID_ROOT = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos")


def _find_brand_asset(filename: str) -> Path:
    for d in BRAND_DIRS:
        p = d / filename
        if p.exists():
            return p
    raise FileNotFoundError(f"Brand asset not found: {filename} in {BRAND_DIRS}")


def extract_circular_logo_rgba(src_jpg: Path, out_1024_png: Path, out_288_png: Path) -> Image.Image:
    im = Image.open(src_jpg).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    arr = np.array(im)

    g_dom = arr[:, :, 1].astype(np.float32) - np.maximum(arr[:, :, 0], arr[:, :, 2]).astype(np.float32)
    ys, xs = np.where(g_dom > 35.0)
    cx = float(np.median(xs)) if len(xs) > 100 else 512.0
    cy = float(np.median(ys)) if len(ys) > 100 else 512.0
    dists = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
    outer_r = float(np.percentile(dists, 99.3)) if len(dists) > 100 else 452.0

    yy, xx = np.mgrid[0:1024, 0:1024].astype(np.float32)
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    alpha = np.clip((outer_r + 1.5 - rr) / 3.0, 0.0, 1.0)
    rgba = np.dstack([arr, np.round(alpha * 255.0).astype(np.uint8)])

    pad_r = int(round(outer_r * 1.08))
    x0 = max(0, int(round(cx)) - pad_r)
    y0 = max(0, int(round(cy)) - pad_r)
    x1 = min(1024, int(round(cx)) + pad_r)
    y1 = min(1024, int(round(cy)) + pad_r)
    cropped = Image.fromarray(rgba[y0:y1, x0:x1], mode="RGBA")

    master_1024 = cropped.resize((1024, 1024), Image.Resampling.LANCZOS)
    wm_288 = cropped.resize((288, 288), Image.Resampling.LANCZOS)

    out_1024_png.parent.mkdir(parents=True, exist_ok=True)
    out_288_png.parent.mkdir(parents=True, exist_ok=True)
    master_1024.save(out_1024_png, "PNG")
    wm_288.save(out_288_png, "PNG")
    print(f"[Logo RGBA] Saved {out_1024_png.name} (1024x1024) & {out_288_png.name} (288x288)", flush=True)
    return master_1024


def render_localized_logo_intro_mp4(
    logo_rgba_im: Image.Image,
    backdrop_jpg: Path | None,
    out_mp4: Path,
    seed: int = 42,
) -> None:
    """
    Render a clean, simple, 100%-unobstructed 4.0s 1080p30 muted logo intro MP4:
      - Dark serene misty backdrop (subtly blurred + vignetted)
      - Soft warm golden ambient glow STRICTLY BEHIND the circular emblem
      - Gentle out-of-focus bokeh motes STRICTLY OUTSIDE the emblem circle (behind the logo)
      - Crisp, unaltered, centered circular emblem gently zooming 936px -> 980px
      - ZERO crossing lines, ZERO ribbons, ZERO sparks/dots drawn on top of the emblem
    """
    W, H, FPS = 1920, 1080, 30
    N_FRAMES = 120  # 4.0s (gkd_logo_intro.py holds 0.0-1.8s + smooth alpha fade 1.8-3.0s)

    bg_im: Image.Image | None = None
    if backdrop_jpg and backdrop_jpg.exists():
        bg_im = (
            Image.open(backdrop_jpg)
            .convert("RGB")
            .resize((2080, 1170), Image.Resampling.LANCZOS)
            .filter(ImageFilter.GaussianBlur(radius=14.0))
        )

    # Subtle out-of-focus background bokeh placed strictly in the left/right margins (never over logo)
    rng = np.random.default_rng(seed)
    n_bokeh = 18
    bk_side = np.array([-1.0 if i % 2 == 0 else 1.0 for i in range(n_bokeh)], dtype=np.float32)
    bk_x0 = W * 0.5 + bk_side * rng.uniform(560.0, 880.0, n_bokeh)
    bk_y0 = rng.uniform(140.0, H - 140.0, n_bokeh)
    bk_vy = rng.uniform(-14.0, -4.0, n_bokeh)
    bk_rad = rng.uniform(10.0, 26.0, n_bokeh)
    bk_phase = rng.uniform(0.0, math.tau, n_bokeh)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-", "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-g", "30", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )

    yy_f, xx_f = np.mgrid[0:H, 0:W].astype(np.float32)
    rad_center = np.sqrt(((xx_f - W * 0.5) / (W * 0.55)) ** 2 + ((yy_f - H * 0.5) / (H * 0.55)) ** 2)
    vignette = np.clip(0.95 - 0.65 * (rad_center ** 1.45), 0.14, 1.0)[:, :, None]
    halo_base = np.exp(-((xx_f - W * 0.5) ** 2 + (yy_f - H * 0.5) ** 2) / (2.0 * (430.0 ** 2)))[:, :, None]

    # Deep serene dark-slate fallback canvas if no backdrop image is provided
    dark_canvas = np.zeros((H, W, 3), dtype=np.float32)
    dark_canvas[:, :, 0] = 10.0
    dark_canvas[:, :, 1] = 14.0
    dark_canvas[:, :, 2] = 18.0

    try:
        for f in range(N_FRAMES):
            t = f / float(FPS)
            u = f / float(N_FRAMES - 1)

            # 1. Softly darkened serene backdrop (matches Tamil logo clarity)
            if bg_im is not None:
                zx = int(round((2080 - W) * 0.5 * u))
                zy = int(round((1170 - H) * 0.5 * u))
                crop_im = bg_im.crop((zx, zy, zx + W, zy + H))
                base_bg = np.array(crop_im, dtype=np.float32) * 0.28
            else:
                base_bg = dark_canvas

            # Gentle warm radial aura STRICTLY behind the emblem
            halo_strength = 0.24 + 0.08 * math.sin(t * 2.0)
            frame_arr = np.clip(
                base_bg * vignette
                + halo_base * halo_strength * np.array([255.0, 175.0, 55.0], dtype=np.float32),
                0,
                255,
            )

            # 2. Subtle warm background bokeh strictly in side margins (rendered BEFORE emblem)
            bk_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            bk_draw = ImageDraw.Draw(bk_im)
            for i in range(n_bokeh):
                bx = float(bk_x0[i])
                by = float(bk_y0[i] + bk_vy[i] * t)
                r = float(bk_rad[i])
                pulse = 0.55 + 0.45 * math.sin(t * 1.8 + float(bk_phase[i]))
                al = int(round(48 * pulse))
                bk_draw.ellipse([bx - r, by - r, bx + r, by + r], fill=(255, 200, 90, al))
            bk_blur = bk_im.filter(ImageFilter.GaussianBlur(radius=8.0))
            bk_arr = np.array(bk_blur, dtype=np.float32)
            bk_a = bk_arr[:, :, 3:4] / 255.0
            frame_arr = np.clip(frame_arr + bk_arr[:, :, :3] * bk_a, 0, 255)

            # 3. Crisp, 100%-unobstructed centered circular emblem on TOP (nothing ever drawn over it)
            ease = 1.0 - (1.0 - min(1.0, t / 0.45)) ** 3 if t < 0.45 else 1.0
            fade_in = min(1.0, t / 0.30) if t < 0.30 else 1.0
            diam = int(round(926 + 52 * (0.25 * ease + 0.75 * u)))
            em_im = logo_rgba_im.resize((diam, diam), Image.Resampling.LANCZOS)
            em_arr = np.array(em_im, dtype=np.float32)
            em_rgb = em_arr[:, :, :3]
            em_a = (em_arr[:, :, 3:4] / 255.0) * fade_in

            lx = (W - diam) // 2
            ly = (H - diam) // 2
            x0, y0 = max(0, lx), max(0, ly)
            x1, y1 = min(W, lx + diam), min(H, ly + diam)
            sx0, sy0 = x0 - lx, y0 - ly
            sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

            roi = frame_arr[y0:y1, x0:x1]
            a_sub = em_a[sy0:sy1, sx0:sx1]
            fg_sub = em_rgb[sy0:sy1, sx0:sx1]
            frame_arr[y0:y1, x0:x1] = fg_sub * a_sub + roi * (1.0 - a_sub)

            out_rgb = np.clip(frame_arr, 0, 255).astype(np.uint8)
            proc.stdin.write(out_rgb.tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"Logo intro encode failed rc={rc}")
    print(f"[Logo Intro MP4] Saved clean unobstructed {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build clean unobstructed Hindi & Telugu logo intro MP4s.")
    ap.add_argument("--no-rclone", action="store_true", help="Skip syncing rebuilt MP4s to Google Drive via rclone.")
    args = ap.parse_args()

    hi_rgba = Image.open(_find_brand_asset("GurukulaDesh_Hindi_1024.png")).convert("RGBA")
    te_rgba = Image.open(_find_brand_asset("GurukulaDesham_Telugu_1024.png")).convert("RGBA")

    hi_bg = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots/gurukuladesh_ep01_kashi/assets/B02.jpg")
    te_bg = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots/gurukuladesham_ep01_tirumala/assets/B02.jpg")

    hi_mp4 = LOGO_VID_ROOT / "Hindi" / "GurukulaDesh_Hindi_Logo_Intro_01_1080p.mp4"
    te_mp4 = LOGO_VID_ROOT / "Telugu" / "GurukulaDesham_Telugu_Logo_Intro_01_1080p.mp4"

    render_localized_logo_intro_mp4(hi_rgba, hi_bg if hi_bg.exists() else None, hi_mp4, seed=108)
    render_localized_logo_intro_mp4(te_rgba, te_bg if te_bg.exists() else None, te_mp4, seed=216)

    if not args.no_rclone:
        subprocess.run(["rclone", "copy", str(hi_mp4), "gdrive:Logo Videos/Hindi"], check=False)
        subprocess.run(["rclone", "copy", str(te_mp4), "gdrive:Logo Videos/Telugu"], check=False)
        print("[Drive Synced] Clean Hindi & Telugu logo intro MP4s uploaded to gdrive:Logo Videos/{Hindi,Telugu}/", flush=True)


if __name__ == "__main__":
    main()

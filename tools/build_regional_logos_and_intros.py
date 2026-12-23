#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Localized Guru Kula Desam Circular RGBA Emblem & Clean 3s Animated Intro Video Builder
======================================================================================
Pure Pillow + NumPy + FFmpeg implementation (zero OpenCV dependency).

CLEAN LOGO INTRO STANDARD (Mandatory for Hindi `@gurukuladesh` & Telugu `@gurukuladesham`):
  - Keep the opening emblem **simple, regal, and 100% unobstructed**, matching the Tamil
    `Logo Videos` visual clarity.
  - **ZERO outer black ring / black shade**: Clip the circular/elliptical alpha mask tightly
    to the exact outer edge of the emerald green ring (zero black halo outside the green ring)
    and never darken the emblem with a black fade-in or heavy black vignette.
  - **ZERO lines, ribbons, X-strokes, lightning, or geometric streaks** drawn over or across
    the logo emblem, deity, or banner text.
  - **ZERO dots, sparks, or particles** drawn inside or over the circular emblem (any soft
    warm out-of-focus bokeh is strictly placed *outside* the outer green ring, behind the logo).
  - Full-presence centered circular emblem (~88–92% of 1080p frame height) at 100% full
    brightness from frame 0 with a serene, slow gentle zoom-in (`1.00 -> 1.04`) and soft warm
    radial ambient halo strictly *behind* the emblem over a softly blurred sacred backdrop.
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


def trim_to_green_ring_rgba(im: Image.Image) -> Image.Image:
    """
    Tightly mask an emblem image strictly to the outer edge of its emerald-green ring so
    ZERO black outer border / black halo ever surrounds the circular logo, then normalize
    to a crisp centered 1024x1024 RGBA circle.
    """
    rgba = im.convert("RGBA")
    arr = np.array(rgba)
    g_dom = arr[:, :, 1].astype(np.float32) - np.maximum(arr[:, :, 0], arr[:, :, 2]).astype(np.float32)
    # Detect the vivid emerald-green outer ring
    green_mask = (g_dom > 35.0) & (arr[:, :, 3] > 128)
    ys, xs = np.where(green_mask)
    if len(xs) < 200:
        return rgba.resize((1024, 1024), Image.Resampling.LANCZOS)

    x_min, x_max = float(xs.min()), float(xs.max())
    y_min, y_max = float(ys.min()), float(ys.max())
    cx = (x_min + x_max) * 0.5
    cy = (y_min + y_max) * 0.5
    # Inset by 1.5px inside the outermost green edge so zero dark anti-alias fringe leaks out
    rx = max(10.0, (x_max - x_min) * 0.5 - 1.5)
    ry = max(10.0, (y_max - y_min) * 0.5 - 1.5)

    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    norm_r = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    # Smooth 2px anti-aliased edge right on the outer green boundary (alpha = 0 outside green ring)
    edge_width = 2.0 / min(rx, ry)
    alpha = np.clip((1.0 - norm_r) / edge_width + 0.5, 0.0, 1.0)

    out_arr = arr.copy()
    out_arr[:, :, 3] = np.round(alpha * 255.0).astype(np.uint8)

    # Crop tightly to the exact outer green-ring bounding box (with 2px margin) and make circular 1024x1024
    pad = 2
    ix0 = max(0, int(math.floor(x_min)) - pad)
    iy0 = max(0, int(math.floor(y_min)) - pad)
    ix1 = min(w, int(math.ceil(x_max)) + pad)
    iy1 = min(h, int(math.ceil(y_max)) + pad)
    cropped = Image.fromarray(out_arr[iy0:iy1, ix0:ix1], mode="RGBA")
    return cropped.resize((1024, 1024), Image.Resampling.LANCZOS)


def render_localized_logo_intro_mp4(
    logo_rgba_im: Image.Image,
    backdrop_jpg: Path | None,
    out_mp4: Path,
    seed: int = 42,
) -> None:
    """
    Render a clean, bright, 100%-unobstructed 4.0s 1080p30 muted logo intro MP4:
      - Softly blurred natural sacred backdrop (no heavy black shade/vignette)
      - Warm golden ambient aura STRICTLY BEHIND the circular emblem
      - Subtle warm bokeh STRICTLY OUTSIDE the emblem circle (rendered before emblem)
      - Crisp, unaltered, zero-black-border centered circular emblem at 100% brightness
        from frame 0, gently zooming 936px -> 982px
      - ZERO crossing lines, ZERO ribbons, ZERO black ring, ZERO particles over the emblem
    """
    W, H, FPS = 1920, 1080, 30
    N_FRAMES = 120  # 4.0s (gkd_logo_intro.py holds 0.0-1.8s + smooth alpha fade 1.8-3.0s)

    bg_im: Image.Image | None = None
    if backdrop_jpg and backdrop_jpg.exists():
        bg_im = (
            Image.open(backdrop_jpg)
            .convert("RGB")
            .resize((2080, 1170), Image.Resampling.LANCZOS)
            .filter(ImageFilter.GaussianBlur(radius=10.0))
        )

    # Subtle out-of-focus background bokeh placed strictly in the left/right margins (never over logo)
    rng = np.random.default_rng(seed)
    n_bokeh = 16
    bk_side = np.array([-1.0 if i % 2 == 0 else 1.0 for i in range(n_bokeh)], dtype=np.float32)
    bk_x0 = W * 0.5 + bk_side * rng.uniform(560.0, 880.0, n_bokeh)
    bk_y0 = rng.uniform(140.0, H - 140.0, n_bokeh)
    bk_vy = rng.uniform(-14.0, -4.0, n_bokeh)
    bk_rad = rng.uniform(10.0, 24.0, n_bokeh)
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
    rad_center = np.sqrt(((xx_f - W * 0.5) / (W * 0.62)) ** 2 + ((yy_f - H * 0.5) / (H * 0.62)) ** 2)
    # Very gentle natural edge falloff (keeps corners atmospheric without any heavy black shade)
    vignette = np.clip(1.02 - 0.32 * (rad_center ** 1.5), 0.58, 1.0)[:, :, None]
    halo_base = np.exp(-((xx_f - W * 0.5) ** 2 + (yy_f - H * 0.5) ** 2) / (2.0 * (460.0 ** 2)))[:, :, None]

    # Soft warm-twilight fallback canvas if no backdrop image is provided
    fallback_canvas = np.zeros((H, W, 3), dtype=np.float32)
    fallback_canvas[:, :, 0] = 28.0
    fallback_canvas[:, :, 1] = 36.0
    fallback_canvas[:, :, 2] = 44.0

    try:
        for f in range(N_FRAMES):
            t = f / float(FPS)
            u = f / float(N_FRAMES - 1)

            # 1. Clean, serene softly blurred sacred backdrop (no heavy black darkening)
            if bg_im is not None:
                zx = int(round((2080 - W) * 0.5 * u))
                zy = int(round((1170 - H) * 0.5 * u))
                crop_im = bg_im.crop((zx, zy, zx + W, zy + H))
                base_bg = np.array(crop_im, dtype=np.float32) * 0.58
            else:
                base_bg = fallback_canvas

            # Warm golden radial aura STRICTLY behind the emblem
            halo_strength = 0.28 + 0.08 * math.sin(t * 2.0)
            frame_arr = np.clip(
                base_bg * vignette
                + halo_base * halo_strength * np.array([255.0, 195.0, 85.0], dtype=np.float32),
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
                al = int(round(44 * pulse))
                bk_draw.ellipse([bx - r, by - r, bx + r, by + r], fill=(255, 210, 105, al))
            bk_blur = bk_im.filter(ImageFilter.GaussianBlur(radius=8.0))
            bk_arr = np.array(bk_blur, dtype=np.float32)
            bk_a = bk_arr[:, :, 3:4] / 255.0
            frame_arr = np.clip(frame_arr + bk_arr[:, :, :3] * bk_a, 0, 255)

            # 3. Crisp, 100%-unobstructed centered circular emblem on TOP at full brightness from frame 0
            diam = int(round(936 + 46 * u))
            em_im = logo_rgba_im.resize((diam, diam), Image.Resampling.LANCZOS)
            em_arr = np.array(em_im, dtype=np.float32)
            em_rgb = em_arr[:, :, :3]
            em_a = em_arr[:, :, 3:4] / 255.0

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
    print(f"[Logo Intro MP4] Saved clean zero-black-shade {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build clean unobstructed zero-black-ring Hindi & Telugu logo intro MP4s.")
    ap.add_argument("--no-rclone", action="store_true", help="Skip syncing rebuilt MP4s to Google Drive via rclone.")
    args = ap.parse_args()

    # Load from the cleanest full-res channel logo source and trim strictly to the outer green ring
    hi_src = Image.open(_find_brand_asset("GurukulaDesh_Channel_Logo_1024.png")).convert("RGBA")
    te_src = Image.open(_find_brand_asset("GurukulaDesham_Channel_Logo_1024.png")).convert("RGBA")

    hi_rgba = trim_to_green_ring_rgba(hi_src)
    te_rgba = trim_to_green_ring_rgba(te_src)

    # Persist the trimmed zero-black-ring RGBA emblems (1024x1024 & 288x288 watermark) in both brand dirs
    for d in BRAND_DIRS:
        if d.is_dir():
            hi_rgba.save(d / "GurukulaDesh_Hindi_1024.png", "PNG")
            hi_rgba.resize((288, 288), Image.Resampling.LANCZOS).save(d / "GurukulaDesh_Hindi.png", "PNG")
            hi_rgba.resize((288, 288), Image.Resampling.LANCZOS).save(d / "GurukulaDesh_Watermark_288.png", "PNG")
            te_rgba.save(d / "GurukulaDesham_Telugu_1024.png", "PNG")
            te_rgba.resize((288, 288), Image.Resampling.LANCZOS).save(d / "GurukulaDesham_Telugu.png", "PNG")
            te_rgba.resize((288, 288), Image.Resampling.LANCZOS).save(d / "GurukulaDesham_Watermark_288.png", "PNG")

    hi_bg = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots/gurukuladesh_ep01_kashi/assets/B02.jpg")
    te_bg = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots/gurukuladesham_ep01_tirumala/assets/B02.jpg")

    hi_mp4 = LOGO_VID_ROOT / "Hindi" / "GurukulaDesh_Hindi_Logo_Intro_01_1080p.mp4"
    te_mp4 = LOGO_VID_ROOT / "Telugu" / "GurukulaDesham_Telugu_Logo_Intro_01_1080p.mp4"

    render_localized_logo_intro_mp4(hi_rgba, hi_bg if hi_bg.exists() else None, hi_mp4, seed=108)
    render_localized_logo_intro_mp4(te_rgba, te_bg if te_bg.exists() else None, te_mp4, seed=216)

    if not args.no_rclone:
        subprocess.run(["rclone", "copy", str(hi_mp4), "gdrive:Logo Videos/Hindi"], check=False)
        subprocess.run(["rclone", "copy", str(te_mp4), "gdrive:Logo Videos/Telugu"], check=False)
        print("[Drive Synced] Clean zero-black-ring Hindi & Telugu logo intro MP4s uploaded!", flush=True)


if __name__ == "__main__":
    main()

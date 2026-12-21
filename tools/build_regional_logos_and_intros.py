#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Localized Guru Kula Desam Circular RGBA Emblem & 3s Animated Intro Video Builder
================================================================================
Pure Pillow + NumPy + SciPy + FFmpeg implementation (zero OpenCV dependency).
1. Extracts circular alpha-masked RGBA PNGs (`GurukulaDesh_Hindi.png` &
   `GurukulaDesham_Telugu.png`, both `1024x1024` master + `288x288` V4 watermark)
   from the `gflow-headless image i2i` localized emblems (`गुरुकुल देश` & `గురుకుల దేశం`).
2. Renders dedicated `1920x1080` `30fps` localized animated logo intro videos (`4.0s` MP4s
   stored under `/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Hindi/` and
   `/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/Telugu/`) replicating the exact
   cinematic golden-ribbon energy sweep & misty sacred mountain reveal of the Tamil
   `Logo Videos` folder so `gkd_logo_intro.py` crossfades the localized emblem cleanly
   across `[0.0s .. 3.0s]` (`1.8s` hold + `1.2s` smooth alpha dissolve) over `Intro.wav`.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BRAND_DIR = Path("/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos")
LOGO_VID_ROOT = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos")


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
    backdrop_jpg: Path,
    out_mp4: Path,
    seed: int = 42,
) -> None:
    W, H, FPS = 1920, 1080, 30
    N_FRAMES = 120  # 4.0s

    bg_im = Image.open(backdrop_jpg).convert("RGB").resize((2240, 1260), Image.Resampling.LANCZOS)

    rng = np.random.default_rng(seed)
    n_sparks = 130
    sp_ang = rng.uniform(0.0, math.tau, n_sparks)
    sp_spd = rng.uniform(140.0, 430.0, n_sparks)
    sp_rad = rng.uniform(2.0, 5.2, n_sparks)
    sp_birth = rng.uniform(0.55, 2.20, n_sparks)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-", "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-g", "30", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )

    yy_f, xx_f = np.mgrid[0:H, 0:W].astype(np.float32)
    rad_center = np.sqrt(((xx_f - W * 0.5) / (W * 0.52)) ** 2 + ((yy_f - H * 0.5) / (H * 0.52)) ** 2)
    vignette = np.clip(1.08 - 0.58 * (rad_center ** 1.5), 0.25, 1.0)[:, :, None]
    halo_base = np.exp(-((xx_f - W * 0.5) ** 2 + (yy_f - H * 0.5) ** 2) / (2.0 * (340.0 ** 2)))[:, :, None]

    try:
        for f in range(N_FRAMES):
            t = f / float(FPS)
            u = f / float(N_FRAMES - 1)

            zx = int(round((2240 - W) * 0.5 * u))
            zy = int(round((1260 - H) * 0.5 * u))
            crop_im = bg_im.crop((zx, zy, zx + W, zy + H))
            blur_r = max(1.0, 13.0 * (1.0 - min(1.0, t / 2.8)))
            crop_blur = crop_im.filter(ImageFilter.GaussianBlur(radius=blur_r))

            bg_reveal = 0.16 + 0.72 * (1.0 / (1.0 + math.exp(-(t - 1.55) * 3.4)))
            halo_strength = 0.34 + 0.22 * math.sin(t * 2.6)
            frame_arr = np.clip(
                np.array(crop_blur, dtype=np.float32) * bg_reveal * vignette
                + halo_base * halo_strength * np.array([255.0, 165.0, 35.0], dtype=np.float32),
                0,
                255,
            )

            ease_in = 1.0 - (1.0 - min(1.0, t / 0.55)) ** 3 if t < 0.55 else 1.0
            diam = int(round(804 + 62 * (0.35 * ease_in + 0.65 * min(1.0, t / 3.0))))
            em_im = logo_rgba_im.resize((diam, diam), Image.Resampling.LANCZOS)
            em_arr = np.array(em_im, dtype=np.float32)
            em_rgb = em_arr[:, :, :3]
            em_a = em_arr[:, :, 3:4] / 255.0

            if 0.35 <= t <= 2.55:
                sheen_pos = -0.4 + 1.8 * ((t - 0.35) / 2.20)
                yy_s, xx_s = np.mgrid[0:diam, 0:diam].astype(np.float32)
                diag = (xx_s / float(diam)) * 0.75 + (yy_s / float(diam)) * 0.25
                band = np.exp(-((diag - sheen_pos) ** 2) / (2.0 * (0.075 ** 2)))[:, :, None]
                em_rgb = np.clip(em_rgb + band * em_a * np.array([255.0, 195.0, 55.0], dtype=np.float32) * 0.55, 0, 255)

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

            fx_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fx_draw = ImageDraw.Draw(fx_im)

            if t >= 0.95:
                prog = min(1.0, (t - 0.95) / 1.55)
                fade_rib = 1.0 if t < 2.35 else max(0.0, 1.0 - (t - 2.35) / 0.85)
                n_pts = int(round(75 * prog))
                if n_pts >= 4 and fade_rib > 0.02:
                    ts = np.linspace(0.0, prog, n_pts)
                    pts1 = [
                        (float(W * 0.5 + (tv - 0.38) * 1180.0), float(H * 0.56 - (tv - 0.28) * 520.0 - 95.0 * math.sin(tv * math.pi)))
                        for tv in ts
                    ]
                    pts2 = [
                        (float(W * 0.5 - (tv - 0.38) * 1120.0), float(H * 0.54 - (tv - 0.28) * 470.0 - 80.0 * math.sin(tv * math.pi)))
                        for tv in ts
                    ]
                    a_outer = int(round(190 * fade_rib))
                    a_inner = int(round(245 * fade_rib))
                    for pts in (pts1, pts2):
                        fx_draw.line(pts, fill=(255, 185, 45, a_outer), width=14, joint="curve")
                        fx_draw.line(pts, fill=(255, 248, 200, a_inner), width=5, joint="curve")

            for i in range(n_sparks):
                dt = t - float(sp_birth[i])
                if 0.0 < dt < 1.65:
                    sp_a = math.sin((dt / 1.65) * math.pi)
                    dist = 240.0 + float(sp_spd[i]) * dt
                    sx = W * 0.5 + math.cos(float(sp_ang[i])) * dist
                    sy = H * 0.54 + math.sin(float(sp_ang[i])) * dist * 0.72
                    if 0 <= sx < W and 0 <= sy < H:
                        r = max(1.2, float(sp_rad[i]) * sp_a)
                        al = int(round(220 * sp_a))
                        fx_draw.ellipse([sx - r - 2, sy - r - 2, sx + r + 2, sy + r + 2], fill=(255, 180, 40, al // 2))
                        fx_draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 252, 230, al))

            fx_blur = fx_im.filter(ImageFilter.GaussianBlur(radius=3.2))
            fx_arr = (np.array(fx_im, dtype=np.float32) * 0.65 + np.array(fx_blur, dtype=np.float32) * 0.75)
            fx_rgb = fx_arr[:, :, :3]
            fx_a = np.clip(fx_arr[:, :, 3:4] / 255.0, 0.0, 1.0)
            out_rgb = np.clip(frame_arr + fx_rgb * fx_a, 0, 255).astype(np.uint8)
            proc.stdin.write(out_rgb.tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"Logo intro encode failed rc={rc}")
    print(f"[Logo Intro MP4] Saved {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)


def main() -> None:
    hi_src = Path("/tmp/logo_hi_2k/images/2026-12-17/c352efcc-e552-44dc-995d-2ead6f974798_2k.jpg")
    te_src = Path("/tmp/logo_te_raw/f251d4d5-831e-4dfd-9d40-7550fc7f8b77_1.jpg")

    hi_rgba = extract_circular_logo_rgba(
        hi_src,
        BRAND_DIR / "GurukulaDesh_Hindi_1024.png",
        BRAND_DIR / "GurukulaDesh_Hindi.png",
    )
    te_rgba = extract_circular_logo_rgba(
        te_src,
        BRAND_DIR / "GurukulaDesham_Telugu_1024.png",
        BRAND_DIR / "GurukulaDesham_Telugu.png",
    )

    hi_ep = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots/gurukuladesh_ep01_kashi")
    te_ep = Path("/home/shishyan/GuruKulaDesam_Local/regional_pilots/gurukuladesham_ep01_tirumala")
    Image.open(BRAND_DIR / "GurukulaDesh_Hindi.png").save(hi_ep / "GuruKulaDesam.png", "PNG")
    Image.open(BRAND_DIR / "GurukulaDesham_Telugu.png").save(te_ep / "GuruKulaDesam.png", "PNG")

    render_localized_logo_intro_mp4(
        hi_rgba,
        hi_ep / "assets" / "B02.jpg",
        LOGO_VID_ROOT / "Hindi" / "GurukulaDesh_Hindi_Logo_Intro_01_1080p.mp4",
        seed=108,
    )
    render_localized_logo_intro_mp4(
        te_rgba,
        te_ep / "assets" / "B02.jpg",
        LOGO_VID_ROOT / "Telugu" / "GurukulaDesham_Telugu_Logo_Intro_01_1080p.mp4",
        seed=216,
    )


if __name__ == "__main__":
    main()

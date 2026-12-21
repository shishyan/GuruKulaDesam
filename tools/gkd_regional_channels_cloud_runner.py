#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
100% Autonomous Cloud & Local-Override Runner for `@gurukuladesh` (Hindi) & `@gurukuladesham` (Telugu)
======================================================================================================
Builds, renders on Colab GPU, syncs to Google Drive, and publishes/schedules episodes across all 4
localized regional series (`temple_history`, `dharma_katha`, `deva_kritajnata`, `punya_darshan`):

  1. Coordinates via Google Drive lease lock (`gdrive:GuruKulaDesam/Regional_Channels/_execution_lease.json`)
     so GitHub Actions (`gkd-regional-channels-cloud.yml`) yields immediately (`exit 0`) whenever a local
     `--local-override` run is active.
  2. Checks live ElevenLabs `eleven_v4` (`GuruKulaDesam` = `Mu63hpI1uigjGMdYVTDr`) quota first (strict
     Global Rule 1.8: never falls back to synthetic TTS; defers cleanly if quota is below buffer).
  3. Prepares 20 unique `1920x1080` 16:9 plates per episode:
       - Uses Wikimedia Commons real temple photos + `gflow-headless` `2K` plates locally when `--use-gflow`
         is passed, OR draws 20 unique deterministic `1920x1080` plates from `gdrive:GuruKulaDesam/Assets/Sacred_16x9_Scene_Pool/`
         in headless GitHub Actions cloud mode + renders HarfBuzz/Raqm 50/50 3D-gold Hindi/Telugu v2 Movie-Poster thumbnails!
  4. Synthesizes ElevenLabs `GuruKulaDesam` (`hi` / `te` @ `0.94x`) + 4-stem studio mix with the localized
     Suno closing song (`Outro_Kadavulai_Hindi.wav` / `Outro_Kadavulai_Telugu.wav`, fallback `Outro_Kadavulai_Instrumentation.wav`).
  5. Renders all queued episodes in ONE isolated Colab GPU session (`render_regional_temple_v4_colab.py`),
     weaves the `3.0s` muted localized logo intro (`Logo Videos/Hindi` / `Logo Videos/Telugu`), archives full
     bundles to Google Drive (`gdrive:GuruKulaDesam/Regional_Channels/`), and publishes/schedules onto
     `@gurukuladesh` and `@gurukuladesham`!
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
for p in (str(REPO_ROOT), str(TOOLS_DIR), "/home/shishyan/GuruKulaDesam_Local"):
    if p not in sys.path:
        sys.path.insert(0, p)

from gdrive_cloud_lock import acquire_drive_execution_lease  # noqa: E402
from publish_regional_channel_video import publish_regional_episode  # noqa: E402
from regional_channels_catalog import stage_all  # noqa: E402

DRIVE_REGIONAL_ROOT = "gdrive:GuruKulaDesam/Regional_Channels"
DRIVE_SCENE_POOL = "gdrive:GuruKulaDesam/Assets/Sacred_16x9_Scene_Pool"
DRIVE_TDL_STEMS = "gdrive:GuruKulaDesam/Assets/tamil-daily-life"
DRIVE_REGIONAL_STEMS = "gdrive:GuruKulaDesam/Assets/regional-stems"

INDIC_FONTS = {
    "hi": [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Black.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
    ],
    "te": [
        "/usr/share/fonts/truetype/noto/NotoSansTelugu-Black.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf",
    ],
}


def pick_font(lang: str, bold_only: bool = False) -> str:
    cands = INDIC_FONTS.get(lang, INDIC_FONTS["hi"])
    if bold_only:
        cands = list(reversed(cands))
    for c in cands:
        if Path(c).exists():
            return c
    raise FileNotFoundError(f"Missing Noto Indic font for lang={lang}: {cands}")


def render_v2_poster_thumbnail_indic(
    hero_bg: Path,
    dst_jpg: Path,
    lang: str,
    pill_text: str,
    headline_text: str,
) -> Path:
    """HarfBuzz/Raqm 1920x1080 50/50 v2 Cinema Movie-Poster thumbnail for Hindi (Devanagari) & Telugu."""
    w, h = 1920, 1080
    bg = Image.open(hero_bg).convert("RGB")
    bg = ImageOps.fit(bg, (w, h), method=Image.Resampling.LANCZOS, centering=(0.58, 0.42))
    bg = ImageEnhance.Color(bg).enhance(1.18)
    bg = ImageEnhance.Contrast(bg).enhance(1.12)

    canvas = bg.convert("RGBA")
    vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vdraw = ImageDraw.Draw(vignette)
    for x in range(0, 1100):
        t = max(0.0, 1.0 - (x / 1100.0))
        alpha = int(round(236 * (t ** 1.15)))
        vdraw.line([(x, 0), (x, h)], fill=(12, 8, 22, alpha))
    canvas = Image.alpha_composite(canvas, vignette)

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    bold_ttf = pick_font(lang, bold_only=True)
    black_ttf = pick_font(lang, bold_only=False)
    layout = ImageFont.Layout.RAQM if hasattr(ImageFont, "Layout") else 0
    f_pill = ImageFont.truetype(bold_ttf, 44, layout_engine=layout)
    f_title = ImageFont.truetype(black_ttf, 96, layout_engine=layout)

    px, py = 72, 86
    pbox = draw.textbbox((0, 0), pill_text, font=f_pill)
    pw = (pbox[2] - pbox[0]) + 64
    ph = 84
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=42, fill=(14, 18, 42, 242), outline=(251, 191, 36, 255), width=4)
    draw.text((px + 32, py + 15), pill_text, font=f_pill, fill=(253, 224, 71, 255))

    words = headline_text.strip().split()
    lines: list[str] = []
    cur = ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        bx = draw.textbbox((0, 0), trial, font=f_title)
        if (bx[2] - bx[0]) <= 840 or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
            if len(lines) >= 3:
                break
    if cur and len(lines) < 3:
        lines.append(cur)

    y0 = 290
    line_h = 142
    banner_h = max(250, len(lines) * line_h + 76)
    draw.rounded_rectangle(
        [56, y0 - 28, 980, y0 - 28 + banner_h],
        radius=28,
        fill=(104, 16, 30, 220),
        outline=(245, 184, 46, 235),
        width=4,
    )

    y = y0 + 12
    for ln in lines:
        for depth in range(9, 0, -1):
            draw.text((86 + depth, y + depth), ln, font=f_title, fill=(38, 20, 4, 242))
        draw.text((84, y - 2), ln, font=f_title, fill=(255, 248, 210, 255))
        draw.text((86, y), ln, font=f_title, fill=(251, 198, 56, 255))
        y += line_h

    out_rgb = Image.alpha_composite(canvas, overlay).convert("RGB")
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in (91, 84, 76):
        out_rgb.save(dst_jpg, "JPEG", quality=q, optimize=True)
        if dst_jpg.stat().st_size < 1_850_000:
            break
    print(f"  [Poster v2] Saved {dst_jpg.name} ({dst_jpg.stat().st_size / 1024:.1f} KB)", flush=True)
    return dst_jpg


def ensure_cloud_stems_and_logos() -> None:
    tdl_dir = Path(os.environ.get("GKD_STEMS_DIR") or "/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life")
    reg_stems_dir = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/regional-stems")
    logo_root = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos")

    if not (tdl_dir / "Intro.wav").exists():
        tdl_dir.mkdir(parents=True, exist_ok=True)
        for sname in ("Intro.wav", "Interlude.wav", "Background.wav", "Outro.wav"):
            subprocess.run(["rclone", "copyto", f"{DRIVE_TDL_STEMS}/{sname}", str(tdl_dir / sname)], check=False)

    if not (reg_stems_dir / "Outro_Kadavulai_Hindi.wav").exists():
        reg_stems_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rclone", "copy", DRIVE_REGIONAL_STEMS, str(reg_stems_dir)], check=False)

    for sub in ("Hindi", "Telugu"):
        if not list((logo_root / sub).glob("*.mp4")):
            (logo_root / sub).mkdir(parents=True, exist_ok=True)
            subprocess.run(["rclone", "copy", f"gdrive:Logo Videos/{sub}", str(logo_root / sub)], check=False)


def fill_missing_scenes_from_sacred_pool(ep_dir: Path, ep_id: str, manifest: dict[str, Any]) -> None:
    """Deterministic cloud fallback: pull 20 unique 1920x1080 plates from Sacred_16x9_Scene_Pool when gflow isn't run."""
    assets_dir = ep_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    missing_beats = [
        b["beat_id"]
        for b in manifest["beats"]
        if not ((assets_dir / f"{b['beat_id']}.jpg").exists() and (assets_dir / f"{b['beat_id']}.jpg").stat().st_size > 45_000)
    ]
    if not missing_beats:
        return

    pool_cache = Path("/tmp/gkd_sacred_pool_cache")
    pool_cache.mkdir(parents=True, exist_ok=True)
    ls = subprocess.check_output(["rclone", "lsf", DRIVE_SCENE_POOL, "--include", "sacred_scene_*.jpg"], text=True)
    pool_files = sorted(ln.strip() for ln in ls.splitlines() if ln.strip().endswith(".jpg"))
    if len(pool_files) < len(missing_beats):
        raise RuntimeError(f"Sacred_16x9_Scene_Pool has only {len(pool_files)} files; need {len(missing_beats)}")

    seed_int = int(hashlib.sha256(ep_id.encode("utf-8")).hexdigest()[:8], 16)
    step = 7  # coprime to 240 -> zero collisions across 20 picks
    chosen: list[str] = []
    idx = seed_int % len(pool_files)
    while len(chosen) < len(missing_beats):
        cand = pool_files[idx % len(pool_files)]
        if cand not in chosen:
            chosen.append(cand)
        idx += step

    for bid, fname in zip(missing_beats, chosen):
        cached = pool_cache / fname
        if not (cached.exists() and cached.stat().st_size > 40_000):
            subprocess.run(["rclone", "copyto", f"{DRIVE_SCENE_POOL}/{fname}", str(cached)], check=True)
        shutil.copy2(cached, assets_dir / f"{bid}.jpg")
    print(f"  [Sacred Pool] Populated {len(missing_beats)} unique 1080p plates for {ep_id}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-root", default="/home/shishyan/GuruKulaDesam_Local/regional_pilots")
    ap.add_argument("--max-episodes", type=int, default=2)
    ap.add_argument("--episode-id", default="", help="Optional specific episode_id filter")
    ap.add_argument("--lang", default="", help="Optional language filter (te or hi)")
    ap.add_argument("--series", default="", help="Optional series_key filter (e.g. temple_history)")
    ap.add_argument("--batch", type=int, default=0, help="Optional 108-temple batch_num filter (1..18)")
    ap.add_argument("--use-gflow", action="store_true", help="Generate bespoke 2K scenes & v2 posters via gflow-headless (local workstation)")
    ap.add_argument("--skip-publish", action="store_true", help="Render & sync to Drive without publishing to YouTube")
    ap.add_argument("--local-override", action="store_true")
    ap.add_argument("--force-override", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    work_root = Path(args.work_root)
    py_bin = (
        "/home/shishyan/GuruKulaDesam_Local/.venv/bin/python"
        if Path("/home/shishyan/GuruKulaDesam_Local/.venv/bin/python").exists()
        else sys.executable
    )

    with acquire_drive_execution_lease(
        drive_root=DRIVE_REGIONAL_ROOT,
        pipeline_name="gkd-regional-channels",
        local_override=args.local_override,
        force_override=args.force_override,
        lease_minutes=110,
    ) as may_proceed:
        if not may_proceed:
            return

        ensure_cloud_stems_and_logos()
        staged = stage_all(work_root)

        # Pull ALL existing `*.published.json` receipts from Drive in ONE fast recursive call
        subprocess.run(
            ["rclone", "copy", "--include", "*.published.json", DRIVE_REGIONAL_ROOT, str(work_root)],
            check=False,
        )

        pending: list[dict[str, Any]] = []
        for rec in staged:
            if args.episode_id and rec["episode_id"] != args.episode_id:
                continue
            if args.lang and rec.get("language_code") != args.lang:
                continue
            if args.series and rec.get("series_key") != args.series:
                continue
            if args.batch and int(rec.get("batch_num") or 0) != args.batch:
                continue
            meta_p = Path(rec["meta_path"])
            if meta_p.with_suffix(".published.json").exists() and not args.skip_publish:
                continue
            ep_dir = Path(rec["ep_dir"])
            mp4_p = ep_dir / rec["master_mp4_name"]
            if args.skip_publish and mp4_p.exists() and mp4_p.stat().st_size > 20_000_000:
                continue
            pending.append(rec)

        batch = pending[: max(1, args.max_episodes)]
        print(f"[Regional Runner] Pending={len(pending)} | Selected batch ({len(batch)}): {[x['episode_id'] for x in batch]}", flush=True)
        if not batch or args.dry_run:
            return

        render_jobs: list[str] = []
        for idx, rec in enumerate(batch):
            ep_dir = Path(rec["ep_dir"])
            m_path = Path(rec["manifest_path"])
            meta_path = Path(rec["meta_path"])
            mp4_path = ep_dir / rec["master_mp4_name"]
            thumb_path = ep_dir / rec["thumb_jpg_name"]
            manifest = json.loads(m_path.read_text(encoding="utf-8"))
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            lang = rec["language_code"]

            # Check if pre-rendered Master MP4 already exists on Drive
            if not (mp4_path.exists() and mp4_path.stat().st_size > 20_000_000):
                subprocess.run(
                    ["rclone", "copy", "--include", "*_V4_Master.mp4", "--include", "*_Thumbnail_v2.jpg", rec["drive_folder"], str(ep_dir)],
                    check=False,
                )

            if not (mp4_path.exists() and mp4_path.stat().st_size > 20_000_000):
                if args.use_gflow and shutil.which("gflow-headless"):
                    profile = "gurukuladesam" if lang == "hi" else "nagaraj957"
                    project = "b81e9f95-a789-444e-bd3d-38a635b25708" if lang == "hi" else "fc88bec2-b2b0-42cb-9d7c-1be2522e7ff5"
                    script_word = "Hindi" if lang == "hi" else "Telugu"
                    t_prompt = (
                        f"Widescreen epic Indian devotional cinema movie poster artwork, pure poster artwork with zero UI buttons or play icons. "
                        f"Right half shows a majestic zoomed-in sacred hero scene of {manifest['temple_name_en']} bathed in warm golden divine rim lighting. "
                        f"Left half features a dark midnight-indigo top pill badge with crisp {script_word} text {meta.get('pill_badge', manifest['temple_place_local'])} "
                        f"and gigantic 3D-extruded solid polished gold {script_word} cinema lettering {meta.get('poster_headline', manifest['series_name'])} "
                        f"on a royal crimson-maroon velvet banner. Clean lower-right area with no text or numbers."
                    )
                    subprocess.run(
                        [
                            py_bin, "-u", str(TOOLS_DIR / "generate_regional_2k_assets.py"),
                            "--ep-dir", str(ep_dir),
                            "--manifest", str(m_path),
                            "--thumb-out", str(thumb_path),
                            "--thumb-prompt", t_prompt,
                            "--profile", profile,
                            "--project", project,
                        ],
                        check=True,
                    )
                else:
                    fill_missing_scenes_from_sacred_pool(ep_dir, rec["episode_id"], manifest)
                    if not (thumb_path.exists() and thumb_path.stat().st_size > 40_000):
                        render_v2_poster_thumbnail_indic(
                            hero_bg=ep_dir / "assets" / "B01.jpg",
                            dst_jpg=thumb_path,
                            lang=lang,
                            pill_text=meta.get("pill_badge", manifest["temple_place_local"]),
                            headline_text=meta.get("poster_headline", manifest["series_name"]),
                        )

                subprocess.run(
                    [
                        py_bin, "-u", str(TOOLS_DIR / "build_regional_temple_v4_package.py"),
                        "--ep-dir", str(ep_dir),
                        "--manifest", str(m_path),
                        "--skip-assets",
                    ],
                    check=True,
                )
                render_jobs.append(f"{ep_dir}:{rec['master_mp4_name']}")

        if render_jobs:
            job_flags: list[str] = []
            for j in render_jobs:
                job_flags.extend(["--job", j])
            subprocess.run(
                [py_bin, "-u", str(TOOLS_DIR / "render_regional_temple_v4_colab.py"), "--stage", "proof", *job_flags],
                check=True,
            )
            subprocess.run(
                [py_bin, "-u", str(TOOLS_DIR / "render_regional_temple_v4_colab.py"), "--stage", "render", "--workers", "10", *job_flags],
                check=True,
            )

        for rec in batch:
            ep_dir = Path(rec["ep_dir"])
            mp4_path = ep_dir / rec["master_mp4_name"]
            thumb_path = ep_dir / rec["thumb_jpg_name"]
            meta_path = Path(rec["meta_path"])
            m_path = Path(rec["manifest_path"])

            for f_up in (mp4_path, thumb_path, meta_path, m_path):
                if f_up.exists():
                    subprocess.run(["rclone", "copy", str(f_up), rec["drive_folder"]], check=True)
            drive_link = subprocess.check_output(["rclone", "link", rec["drive_folder"]], text=True).strip()
            print(f"[Drive Synced] {rec['episode_id']} -> {drive_link}", flush=True)

            if not args.skip_publish:
                try:
                    pub = publish_regional_episode(
                        ep_dir=ep_dir,
                        video_path=mp4_path,
                        thumb_path=thumb_path,
                        meta_path=meta_path,
                    )
                    receipt_p = meta_path.with_suffix(".published.json")
                    if receipt_p.exists():
                        subprocess.run(["rclone", "copy", str(receipt_p), rec["drive_folder"]], check=True)
                    print(f"[Published] {rec['episode_id']} -> {pub.get('url')}", flush=True)
                except RuntimeError as pub_exc:
                    if "DAILY_UPLOAD_LIMIT_REACHED" in str(pub_exc):
                        print(f"[Publish Deferred] {rec['episode_id']}: YouTube daily upload limit reached; Master MP4 archived on Drive.", flush=True)
                    else:
                        raise


if __name__ == "__main__":
    main()

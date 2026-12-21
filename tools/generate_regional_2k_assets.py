#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fast 2K High-Resolution Asset & v2 Thumbnail Builder (`generate_regional_2k_assets.py`)
======================================================================================
1. Harvests verified real Wikimedia Commons temple photographs for `real_photo_beat_ids`.
2. Batch-generates remaining 16:9 scenes via `gflow-headless image t2i --model nano2`
   on one reused Flow project (`--prompts-file`, `-o json`) and upscales every generated
   scene + v2 Movie-Poster Thumbnail to `2752x1536` (`2K`) via `gflow-headless image upscale
   --scale 2k`, saving crisp `1920x1080` (`< 1.8 MB`) JPEGs ready for V4 Colab rendering
   and YouTube Studio upload.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

LOCAL_ROOT = Path("/home/shishyan/GuruKulaDesam_Local")
if str(LOCAL_ROOT) not in sys.path:
    sys.path.insert(0, str(LOCAL_ROOT))

from build_temple_v4_package import (  # noqa: E402
    download_and_frame_real_photo,
    harvest_wikimedia_temple_photos,
)


def is_hd_ready(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 45_000:
        return False
    try:
        with Image.open(path) as im:
            w, h = im.size
            return w >= 1280 and h >= 720
    except Exception:
        return False


def save_framed_1080p(src_img_path: Path, dest_jpg: Path, max_bytes: int = 1_800_000) -> None:
    with Image.open(src_img_path) as im:
        rgb = im.convert("RGB")
        framed = ImageOps.fit(rgb, (1920, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    dest_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in (92, 86, 80, 74):
        framed.save(dest_jpg, "JPEG", quality=q, optimize=True)
        if dest_jpg.stat().st_size <= max_bytes:
            break


def run_gflow_t2i_and_upscale_2k(
    jobs: list[tuple[Path, str]],
    profile: str,
    project_id: str,
) -> None:
    pending = [(dest, prompt) for dest, prompt in jobs if not is_hd_ready(dest)]
    if not pending:
        print(f"[{profile}] All {len(jobs)} images are already 1080p HD ready!", flush=True)
        return

    print(f"[{profile}] Generating + 2K-upscaling {len(pending)} 16:9 image(s) on project {project_id}...", flush=True)
    env = os.environ.copy()
    env["GFLOW_CLI_UPDATE_CHECK"] = "0"

    with tempfile.TemporaryDirectory(prefix=f"gflow2k_{profile}_") as tmp_s:
        tmp_dir = Path(tmp_s)
        for idx, (dest, prompt) in enumerate(pending, start=1):
            clean_prompt = re.sub(r"\s+", " ", prompt).strip()
            raw_out_dir = tmp_dir / f"raw_{idx:02d}"
            raw_out_dir.mkdir(parents=True, exist_ok=True)
            cmd = [
                "gflow-headless",
                "image",
                "t2i",
                clean_prompt,
                "--profile",
                profile,
                "--project",
                project_id,
                "--aspect",
                "16:9",
                "--model",
                "nano2",
                "--out",
                str(raw_out_dir),
                "-o",
                "json",
            ]
            res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=300)
            media_id = None
            out_txt = (res.stdout or "").strip()
            if res.returncode == 0 and out_txt:
                try:
                    data = json.loads(out_txt)
                    items = data.get("images") or data.get("items") or data.get("results") or (data if isinstance(data, list) else [data])
                    for it in items:
                        if isinstance(it, dict) and it.get("media_id"):
                            media_id = it["media_id"]
                            break
                except Exception:
                    m = re.search(r'"media_id"\s*:\s*"([0-9a-fA-F-]{36})"', out_txt)
                    if m:
                        media_id = m.group(1)

            if not media_id:
                # Fallback: check top catalog entry for this project
                ls_res = subprocess.run(
                    ["gflow-headless", "data", "list", "images", "--limit", "3", "-o", "json"],
                    env=env,
                    capture_output=True,
                    text=True,
                )
                for line in (ls_res.stdout or "").splitlines():
                    line = line.strip()
                    if line.startswith("{"):
                        try:
                            row = json.loads(line)
                            if row.get("project_id") == project_id:
                                media_id = row.get("media_id")
                                break
                        except Exception:
                            pass

            if not media_id:
                raise RuntimeError(
                    f"[{profile}] Failed to generate {dest.name} (rc={res.returncode}):\nSTDOUT: {res.stdout[-400:]}\nSTDERR: {res.stderr[-400:]}"
                )

            up_dir = tmp_dir / f"up_{idx:02d}"
            up_dir.mkdir(parents=True, exist_ok=True)
            up_cmd = [
                "gflow-headless",
                "image",
                "upscale",
                media_id,
                "--profile",
                profile,
                "--project",
                project_id,
                "--scale",
                "2k",
                "--out",
                str(up_dir),
            ]
            up_res = subprocess.run(up_cmd, env=env, capture_output=True, text=True, timeout=180)
            up_files = sorted(Path(p) for p in glob.glob(str(up_dir / "**" / "*_2k.*"), recursive=True))
            if up_res.returncode == 0 and up_files:
                save_framed_1080p(up_files[0], dest)
                print(
                    f"  [{profile} {idx}/{len(pending)}] {dest.name} <- 2K ({dest.stat().st_size/1024:.1f} KB, media={media_id[:8]})",
                    flush=True,
                )
            else:
                raw_files = sorted(raw_out_dir.glob("*.*"))
                if raw_files:
                    save_framed_1080p(raw_files[0], dest)
                    print(f"  [{profile} {idx}/{len(pending)}] {dest.name} <- fallback Lanczos 1080p", flush=True)
                else:
                    raise RuntimeError(f"[{profile}] Upscale & raw lookup failed for {dest.name}: {up_res.stderr[-300:]}")


def build_episode_assets(
    ep_dir: Path,
    manifest_path: Path,
    thumb_path: Path,
    thumb_prompt: str,
    profile: str,
    project_id: str,
) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assets_dir = ep_dir / "assets"
    out_dir = ep_dir / "work_stickman_v4"
    assets_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    real_ids = set(manifest.get("real_photo_beat_ids", ["B01", "B02", "B03", "B04", "B17", "B18"]))
    orig_beats = manifest["beats"]

    needs_wiki = [b for b in orig_beats if b["beat_id"] in real_ids and not is_hd_ready(assets_dir / f"{b['beat_id']}.jpg")]
    if needs_wiki:
        print(f"[{manifest['episode_id']}] Harvesting Wikimedia Commons real temple photos...", flush=True)
        pool = harvest_wikimedia_temple_photos(manifest, max_photos=14)
        credits_path = out_dir / "real_photo_credits.json"
        credits = json.loads(credits_path.read_text(encoding="utf-8")) if credits_path.exists() else {}
        p_idx = 0
        for b in needs_wiki:
            bid = b["beat_id"]
            dest = assets_dir / f"{bid}.jpg"
            while p_idx < len(pool):
                cand = pool[p_idx]
                p_idx += 1
                if download_and_frame_real_photo(cand, dest) and is_hd_ready(dest):
                    credits[bid] = cand
                    print(f"  [Real Photo] {dest.name} <- {cand['title']} ({cand['license']})", flush=True)
                    break
        credits_path.write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")

    gflow_jobs: list[tuple[Path, str]] = []
    for b in orig_beats:
        dest = assets_dir / f"{b['beat_id']}.jpg"
        if not is_hd_ready(dest):
            gflow_jobs.append((dest, b["gflow_prompt"]))
    gflow_jobs.append((thumb_path, thumb_prompt))

    run_gflow_t2i_and_upscale_2k(gflow_jobs, profile=profile, project_id=project_id)
    print(f"[{manifest['episode_id']}] ALL 20 HD 16:9 SCENES + V2 THUMBNAIL READY!", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--thumb-out", required=True)
    ap.add_argument("--thumb-prompt", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--project", required=True)
    args = ap.parse_args()

    build_episode_assets(
        ep_dir=Path(args.ep_dir),
        manifest_path=Path(args.manifest),
        thumb_path=Path(args.thumb_out),
        thumb_prompt=args.thumb_prompt,
        profile=args.profile,
        project_id=args.project,
    )


if __name__ == "__main__":
    main()

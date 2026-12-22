#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-TTS Parallel Batch-of-8 Free Image Pre-Generator (`pregenerate_regional_gflow_images_batch8.py`)
=====================================================================================================
Generates 16:9 HD scene plates (`B01..B20.jpg`) + v2 Movie-Poster thumbnails for remaining
`@gurukuladesham` (Telugu) and `@gurukuladesh` (Hindi) episodes in parallel batches of 8 using
`gflow-headless image t2i --model nano2 --aspect 16:9` across all 8 signed-in Google Flow profiles:
  sashanaga, gurukuladesam, nagaraj957, shishyan, nagaraj97, influenzian, karmicgenie, lotusnaga

- Harvests Wikimedia Commons real temple photos first for `real_photo_beat_ids`.
- Runs strictly in parallel batches of 8 (1 image per profile per batch -> zero profile lock collisions).
- Never calls ElevenLabs TTS.
- Saves crisp 1920x1080 (<1.8 MB) JPEGs directly into each episode's `assets/` folder so future
  renders skip asset generation completely.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from PIL import Image, ImageOps

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
LOCAL_ROOT = Path("/home/shishyan/GuruKulaDesam_Local")
for p in (str(REPO_ROOT), str(TOOLS_DIR), str(LOCAL_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from build_temple_v4_package import (  # noqa: E402
    download_and_frame_real_photo,
    harvest_wikimedia_temple_photos,
)

QUEUE_PATH = REPO_ROOT / "data/regional_channels/regional_episodes_queue.json"
PROFILES = [
    "sashanaga",
    "gurukuladesam",
    "nagaraj957",
    "shishyan",
    "nagaraj97",
    "influenzian",
    "karmicgenie",
    "lotusnaga",
]

STATE_LOCK = threading.Lock()
COOLDOWN_UNTIL: dict[str, float] = {}
AUTH_DISABLED: set[str] = set()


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
    for q in (91, 85, 78):
        framed.save(dest_jpg, "JPEG", quality=q, optimize=True)
        if dest_jpg.stat().st_size <= max_bytes:
            break


def get_ready_profiles() -> list[str]:
    now = time.time()
    with STATE_LOCK:
        return [p for p in PROFILES if p not in AUTH_DISABLED and COOLDOWN_UNTIL.get(p, 0) <= now]


def run_one_gflow_image(dest_jpg: Path, prompt: str, profile: str) -> tuple[bool, str]:
    if is_hd_ready(dest_jpg):
        return True, "cached"

    env = os.environ.copy()
    env["GFLOW_CLI_UPDATE_CHECK"] = "0"
    env["GFLOW_CLI_LEASE_WAIT_SECONDS"] = "45"
    env.pop("GEMINI_API_KEY", None)
    env.pop("GFLOW_CLI_GEMINI_MEDIA_API_KEY", None)

    clean_prompt = re.sub(r"\s+", " ", prompt).strip()
    with tempfile.TemporaryDirectory(prefix=f"gf8_{profile}_") as tmp_s:
        out_dir = Path(tmp_s)
        cmd = [
            "gflow-headless",
            "image",
            "t2i",
            clean_prompt,
            "--profile",
            profile,
            "--aspect",
            "16:9",
            "--model",
            "nano2",
            "--out",
            str(out_dir),
            "-o",
            "json",
        ]
        try:
            res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=240)
        except subprocess.TimeoutExpired:
            with STATE_LOCK:
                COOLDOWN_UNTIL[profile] = time.time() + 180
            return False, f"{profile}:timeout"

        imgs = [p for p in sorted(out_dir.rglob("*")) if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and p.stat().st_size > 20_000]
        if res.returncode == 0 and imgs:
            save_framed_1080p(imgs[0], dest_jpg)
            return True, f"{profile}:{dest_jpg.stat().st_size / 1024:.0f}KB"

        out_low = ((res.stdout or "") + "\n" + (res.stderr or "")).lower()
        with STATE_LOCK:
            if res.returncode == 3 or "not to the flow app" in out_low or "no sign-in detected" in out_low or "auth_expired" in out_low:
                AUTH_DISABLED.add(profile)
                return False, f"{profile}:auth_disabled"
            if res.returncode == 10 or "wafrejectionerror" in out_low or "unusual_activity" in out_low:
                COOLDOWN_UNTIL[profile] = time.time() + 2100
                return False, f"{profile}:waf_cooldown_35m"
            if res.returncode == 11 or "profilelockederror" in out_low:
                COOLDOWN_UNTIL[profile] = time.time() + 120
                return False, f"{profile}:locked_2m"
            COOLDOWN_UNTIL[profile] = time.time() + 240
            return False, f"{profile}:rc={res.returncode}"


def generate_jobs_in_batches_of_8(jobs: list[tuple[Path, str]], ep_id: str) -> int:
    remaining = [(d, p) for d, p in jobs if not is_hd_ready(d)]
    if not remaining:
        return 0

    done_count = 0
    retry_queue = list(remaining)
    batch_num = 0
    while retry_queue:
        ready = get_ready_profiles()
        if not ready:
            with STATE_LOCK:
                active = [p for p in PROFILES if p not in AUTH_DISABLED]
                if not active:
                    raise RuntimeError("ALL_GFLOW_PROFILES_AUTH_DISABLED")
                earliest = min(COOLDOWN_UNTIL.get(p, time.time() + 60) for p in active)
            wait_s = max(15, int(earliest - time.time()) + 5)
            print(f"  [{ep_id}] All active profiles cooling down; waiting {wait_s}s...", flush=True)
            time.sleep(min(wait_s, 120))
            continue

        batch_size = min(8, len(ready), len(retry_queue))
        batch = retry_queue[:batch_size]
        retry_queue = retry_queue[batch_size:]
        batch_num += 1
        assigned = [(dest, prompt, ready[i]) for i, (dest, prompt) in enumerate(batch)]
        print(f"  [{ep_id}] Batch #{batch_num} ({len(assigned)} parallel via {[a[2] for a in assigned]})...", flush=True)

        failed_items: list[tuple[Path, str]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(assigned)) as ex:
            futs = {ex.submit(run_one_gflow_image, d, p, prof): (d, p, prof) for d, p, prof in assigned}
            for fut in concurrent.futures.as_completed(futs):
                d, p, prof = futs[fut]
                ok, info = fut.result()
                if ok:
                    done_count += 1
                    print(f"    [OK] {d.name} ({info})", flush=True)
                else:
                    print(f"    [RETRY] {d.name} ({info})", flush=True)
                    failed_items.append((d, p))
        if failed_items:
            retry_queue = failed_items + retry_queue
        time.sleep(3.0)
    return done_count


def prepare_episode_images(rec: dict) -> bool:
    ep_id = rec["episode_id"]
    ep_dir = Path(rec["ep_dir"])
    m_path = Path(rec["manifest_path"])
    meta_path = Path(rec["meta_path"])
    thumb_path = ep_dir / rec["thumb_jpg_name"]
    if not m_path.exists():
        return False

    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    assets_dir = ep_dir / "assets"
    out_dir = ep_dir / "work_stickman_v4"
    assets_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    orig_beats = manifest.get("beats", [])
    real_ids = set(manifest.get("real_photo_beat_ids", ["B01", "B02", "B03", "B04", "B17", "B18"]))

    needs_wiki = [b for b in orig_beats if b["beat_id"] in real_ids and not is_hd_ready(assets_dir / f"{b['beat_id']}.jpg")]
    if needs_wiki:
        try:
            pool = harvest_wikimedia_temple_photos(manifest, max_photos=12)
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
                        break
            if credits:
                credits_path.write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            print(f"  [{ep_id}] Wikimedia note: {exc}", flush=True)

    jobs: list[tuple[Path, str]] = []
    for b in orig_beats:
        dest = assets_dir / f"{b['beat_id']}.jpg"
        if not is_hd_ready(dest):
            jobs.append((dest, b["gflow_prompt"]))

    lang = rec.get("language_code", "te")
    script_word = "Hindi" if lang == "hi" else "Telugu"
    if not is_hd_ready(thumb_path):
        t_prompt = (
            f"Widescreen epic Indian devotional cinema movie poster artwork, pure poster artwork with zero UI buttons or play icons. "
            f"Right half shows a majestic zoomed-in sacred hero scene of {manifest['temple_name_en']} bathed in warm golden divine rim lighting. "
            f"Left half features a dark midnight-indigo top pill badge with crisp {script_word} text {meta.get('pill_badge', manifest['temple_place_local'])} "
            f"and gigantic 3D-extruded solid polished gold {script_word} cinema lettering {meta.get('poster_headline', manifest['series_name'])} "
            f"on a royal crimson-maroon velvet banner. Clean lower-right area with no text or numbers."
        )
        jobs.append((thumb_path, t_prompt))

    if not jobs:
        print(f"[SKIP READY] {ep_id} (all 20 scenes + thumbnail ready)", flush=True)
        return True

    print(f"\n=== [{ep_id}] Generating {len(jobs)} free 16:9 nano2 images in batches of 8 ===", flush=True)
    generated = generate_jobs_in_batches_of_8(jobs, ep_id)
    print(f"[DONE] {ep_id}: generated {generated} images (all 20 scenes + v2 thumb ready!)", flush=True)
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["te", "hi", "both"], default="te")
    ap.add_argument("--max-episodes", type=int, default=12)
    args = ap.parse_args()

    q = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
    eps = q if isinstance(q, list) else q.get("episodes", [])
    langs = ["te", "hi"] if args.lang == "both" else [args.lang]

    pending = []
    for lang in langs:
        for rec in eps:
            if rec.get("language_code") != lang:
                continue
            if Path(rec["meta_path"]).with_suffix(".published.json").exists():
                continue
            ep_dir = Path(rec["ep_dir"])
            assets_dir = ep_dir / "assets"
            thumb_p = ep_dir / rec["thumb_jpg_name"]
            ready_cnt = sum(1 for i in range(1, 21) if is_hd_ready(assets_dir / f"B{i:02d}.jpg"))
            if ready_cnt >= 20 and is_hd_ready(thumb_p):
                continue
            pending.append(rec)

    selected = pending[: args.max_episodes]
    print(f"[Batch-8 Image Pre-Gen] lang={args.lang} | pending={len(pending)} | selected={len(selected)}: {[x['episode_id'] for x in selected]}", flush=True)
    for rec in selected:
        prepare_episode_images(rec)
    print("\n[ALL SELECTED EPISODES IMAGES READY!]", flush=True)


if __name__ == "__main__":
    main()

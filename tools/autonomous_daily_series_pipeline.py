#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
100% Cloud-Autonomous Daily Video Pipeline (@guru-kula-desam & @TamilDailyLife)
==============================================================================
End-to-end zero-workstation runner designed for GitHub Actions (`ubuntu-latest`)
and Colab GPU (`colab --auth adc`):

  1. Maintains a rolling forward buffer (`[today_ist .. today_ist + days_ahead]`)
     across all 4 daily spoken Tamil series:
       - `arivom_araneri`   (@guru-kula-desam, 05:45 IST)
       - `nandri_maravom`   (@guru-kula-desam, 06:15 IST)
       - `innal_nannal`     (@guru-kula-desam, 08:30 IST)
       - `tdl_daily_guide`  (@TamilDailyLife,  06:30 IST)
  2. Checks Google Drive (`gdrive:GuruKulaDesam/Assets/VideoSeries_<Series>/`):
       - Skips episodes already having `*.published.json`.
       - Directly publishes/schedules episodes already having `*_Master.mp4` + `*_Thumbnail_v2.jpg`.
  3. For any unrendered upcoming episode within `--max-episodes`:
       - Checks ElevenLabs `eleven_v4` quota first (strict Global Rule 1.8: exits 0 cleanly on standby if low).
       - Builds the V4 package (Wikimedia real photos + Sacred_16x9_Scene_Pool + ElevenLabs 91% + 4 studio stems).
       - Generates a verified v2 50/50 Cinema Movie-Poster thumbnail (`1920x1080`, `< 1.8 MB`).
       - Provisions ONE shared Colab GPU session (`--gpu l4`, fallback `t4`), renders all queued episodes with Tamil fonts verified, applies `3.0s` muted random logo intro (`gdrive:Logo Videos`), syncs complete bundles to Google Drive, and stops ONLY its newly created Colab session.
  4. Publishes/schedules each completed episode on YouTube (`@guru-kula-desam` via OAuth quota pool; `@TamilDailyLife` via OAuth or Playwright Studio fallback) and commits registry receipts.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from daily_community_video_series_builder import (  # noqa: E402
    SERIES_BUILDERS,
    SERIES_OUTPUT_DIRS,
    _copy_runtime_assets,
)
from gkd_logo_intro import prepend_random_logo_intro  # noqa: E402
from publish_gkd_daily_series_video import publish_single_episode  # noqa: E402
from publish_tdl_daily_guide_video import publish_tdl_daily_guide_episode  # noqa: E402

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
REGISTRY_PATH = REPO_ROOT / "production" / "daily_series_published_registry.json"
WORK_ROOT = Path(os.environ.get("GKD_VIDEO_SERIES_WORK_ROOT") or "/tmp/gkd_video_series_work")

SERIES_SPECS = {
    "arivom_araneri": {
        "drive_folder": "gdrive:GuruKulaDesam/Assets/VideoSeries_Arivom_Araneri",
        "master_prefix": "Arivom_Araneri",
        "slot_ist": (5, 45),
        "pill_badge": "அறிவோம், அறநெறி!",
        "channel": "@guru-kula-desam",
    },
    "nandri_maravom": {
        "drive_folder": "gdrive:GuruKulaDesam/Assets/VideoSeries_Nandri_Maravom",
        "master_prefix": "Nandri_Maravom",
        "slot_ist": (6, 15),
        "pill_badge": "நன்றி மறவோம்!",
        "channel": "@guru-kula-desam",
    },
    "innal_nannal": {
        "drive_folder": "gdrive:GuruKulaDesam/Assets/VideoSeries_Innal_Nannal",
        "master_prefix": "Innal_Nannal",
        "slot_ist": (8, 30),
        "pill_badge": "இந்நாள், நன்னாள்!",
        "channel": "@guru-kula-desam",
    },
    "tdl_daily_guide": {
        "drive_folder": "gdrive:GuruKulaDesam/Assets/VideoSeries_TDL_Daily_Guide",
        "master_prefix": "TDL_Daily_Guide",
        "slot_ist": (6, 30),
        "pill_badge": "இன்றைய வாழ்வியல்",
        "channel": "@TamilDailyLife",
    },
}
SERIES_ORDER = ("arivom_araneri", "nandri_maravom", "innal_nannal", "tdl_daily_guide")

PROTECTED_SESSIONS = {
    "74420e", "4cd4a0", "cnbc85", "cnbcnvenc", "cnbcbatch1", "cnbcbatch2",
    "gkdexec1", "gkdexec2", "tdlw1", "tdlw2", "tdlw3", "infpb01", "infpb02",
    "chessv2", "chessv3", "bloom1", "a90cb1",
}

REMOTE_FONT_AND_DEPS_SCRIPT = r"""
import os, select, subprocess, sys, time

def stream_run(cmd, label):
    print(f"--> {label}", flush=True)
    proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    t0 = time.time()
    while True:
        ready, _, _ = select.select([proc.stdout], [], [], 8.0)
        if ready:
            ln = proc.stdout.readline()
            if ln:
                print(ln, end="", flush=True)
            elif proc.poll() is not None:
                break
        else:
            if proc.poll() is not None:
                break
            print(f"[setup heartbeat {int(time.time() - t0)}s] {label}...", flush=True)
    rc = proc.wait()
    if rc != 0:
        sys.exit(rc)

print("=== [1/3] Installing Mandatory Tamil Fonts ===", flush=True)
stream_run("apt-get update -qq || true", "apt-get update")
stream_run(
    "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends fonts-noto-core fonts-taml fonts-indic fonts-deva fonts-noto-hinted fontconfig",
    "install Tamil fonts",
)
stream_run("fc-cache -f", "fc-cache")
print("=== [2/3] Installing FFmpeg + raqm/Pillow/cv2 ===", flush=True)
stream_run(
    "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends ffmpeg libraqm0",
    "install ffmpeg + libraqm0",
)
pkg_chk = subprocess.run("python3 -c 'import cv2, numpy, PIL'", shell=True)
if pkg_chk.returncode != 0:
    stream_run("pip install -q pillow numpy opencv-python-headless", "pip install cv2/pillow")
print("=== [3/3] Hard Font Verification ===", flush=True)
fl = subprocess.check_output("fc-list :lang=ta family", shell=True, text=True).strip()
assert "Tamil" in fl, "FATAL: Tamil font missing in fontconfig"
print("ENV_SETUP_OK", flush=True)
"""


def load_registry() -> dict[str, Any]:
    if REGISTRY_PATH.exists():
        try:
            return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"series": "Daily_4Series_2Month_Cloud", "published": {}}


def save_registry(reg: dict[str, Any]) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    reg["updated_at_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    REGISTRY_PATH.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def colab_bin_parts() -> list[str]:
    bin_p = os.environ.get("COLAB_CLI_BIN") or shutil.which("colab") or "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
    parts = [bin_p]
    auth = os.environ.get("COLAB_CLI_AUTH", "").strip()
    if auth:
        parts.extend(["--auth", auth])
    return parts


def run_colab(subargs: list[str], timeout_s: int = 180, retries: int = 2, check: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = colab_bin_parts() + subargs
    last_res = None
    for attempt in range(1, retries + 1):
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        combined = (res.stdout or "") + "\n" + (res.stderr or "")
        last_res = subprocess.CompletedProcess(cmd, res.returncode, combined, "")
        if res.returncode == 0 and "Traceback (most recent call last)" not in combined and "FATAL:" not in combined:
            return last_res
        if attempt < retries:
            time.sleep(5)
    if check and last_res:
        raise RuntimeError(f"Colab command failed: {' '.join(cmd)}\n{last_res.stdout[-600:]}")
    assert last_res is not None
    return last_res


def check_elevenlabs_available_chars() -> tuple[int, dict[str, Any]]:
    keys: list[tuple[str, str]] = []
    if os.environ.get("ELEVENLABS_API_KEY"):
        keys.append(("primary", os.environ["ELEVENLABS_API_KEY"].strip()))
    if os.environ.get("ELEVENLABS_FALLBACK_API_KEY"):
        keys.append(("fallback", os.environ["ELEVENLABS_FALLBACK_API_KEY"].strip()))
    if not keys:
        env_p = Path("/home/shishyan/GuruKulaDesam_Local/.env")
        if env_p.exists():
            for ln in env_p.read_text(encoding="utf-8").splitlines():
                if ln.startswith("ELEVENLABS_API_KEY="):
                    keys.append(("primary", ln.split("=", 1)[1].strip().strip('"')))
                elif ln.startswith("ELEVENLABS_FALLBACK_API_KEY="):
                    keys.append(("fallback", ln.split("=", 1)[1].strip().strip('"')))

    total_rem = 0
    details: dict[str, Any] = {}
    for label, k in keys:
        try:
            r = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k}, timeout=12)
            if r.status_code == 200:
                d = r.json()
                rem = max(0, int(d.get("character_limit", 0)) - int(d.get("character_count", 0)))
                details[label] = rem
                total_rem += rem
            else:
                details[label] = f"HTTP_{r.status_code}"
        except Exception as exc:
            details[label] = f"ERR_{exc}"
    return total_rem, details


def rclone_list_subfolders_and_files(remote_base: str) -> tuple[list[str], set[str]]:
    res = subprocess.run(["rclone", "lsf", remote_base, "--max-depth", "2"], capture_output=True, text=True)
    if res.returncode != 0:
        return [], set()
    dirs: list[str] = []
    files: set[str] = set()
    for raw in res.stdout.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.endswith("/") and "/" not in s[:-1]:
            dirs.append(s[:-1])
        else:
            files.add(s)
    return sorted(dirs), files


def render_v2_poster_thumbnail_pillow(hero_bg: Path, dst_jpg: Path, pill_ta: str, title_ta: str) -> Path:
    """Renders crisp 1920x1080 50/50 v2 Cinema Movie-Poster thumbnail using HarfBuzz/Raqm NotoSansTamil."""
    w, h = 1920, 1080
    bg = Image.open(hero_bg).convert("RGB")
    bg = ImageOps.fit(bg, (w, h), method=Image.Resampling.LANCZOS, centering=(0.55, 0.42))
    bg = ImageEnhance.Color(bg).enhance(1.18)
    bg = ImageEnhance.Contrast(bg).enhance(1.12)

    # Dark dramatic left vignette keeping right-half hero bright with warm golden rim-lighting
    canvas = bg.convert("RGBA")
    vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vdraw = ImageDraw.Draw(vignette)
    for x in range(0, 1120):
        t = max(0.0, 1.0 - (x / 1120.0))
        alpha = int(round(235 * (t ** 1.15)))
        vdraw.line([(x, 0), (x, h)], fill=(12, 8, 22, alpha))
    canvas = Image.alpha_composite(canvas, vignette)

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_dir = REPO_ROOT / "data" / "fonts"
    black_ttf = str(font_dir / "NotoSansTamil-Black.ttf")
    bold_ttf = str(font_dir / "NotoSansTamil-Bold.ttf")
    if not Path(black_ttf).exists():
        black_ttf = "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf"
    if not Path(bold_ttf).exists():
        bold_ttf = black_ttf

    layout = ImageFont.Layout.RAQM if hasattr(ImageFont, "Layout") else 0
    f_pill = ImageFont.truetype(bold_ttf, 42, layout_engine=layout)
    f_title = ImageFont.truetype(black_ttf, 90, layout_engine=layout)

    # Top-left dark midnight-indigo pill badge with gold border
    px, py = 72, 72
    pbox = draw.textbbox((0, 0), pill_ta, font=f_pill)
    pw = (pbox[2] - pbox[0]) + 56
    ph = 76
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=38, fill=(14, 18, 42, 240), outline=(251, 191, 36, 255), width=4)
    draw.text((px + 28, py + 13), pill_ta, font=f_pill, fill=(253, 224, 71, 255))

    # Wrap short Tamil headline cleanly onto 2-3 bold lines inside left 880px
    clean_t = re.sub(r"\s*[|•—–].*$", "", title_ta).strip() or title_ta
    words = clean_t.split()
    lines: list[str] = []
    cur = ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        bx = draw.textbbox((0, 0), trial, font=f_title)
        if (bx[2] - bx[0]) <= 860 or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
            if len(lines) >= 3:
                break
    if cur and len(lines) < 3:
        lines.append(cur)

    # Royal crimson-maroon cinema banner behind 3D gold lettering
    y0 = 270
    line_h = 132
    banner_h = max(240, len(lines) * line_h + 70)
    draw.rounded_rectangle(
        [56, y0 - 28, 990, y0 - 28 + banner_h],
        radius=28,
        fill=(102, 16, 30, 215),
        outline=(245, 184, 46, 230),
        width=4,
    )

    y = y0 + 10
    for ln in lines:
        # 3D extruded bevel layers + crisp metallic gold top face
        for depth in range(8, 0, -1):
            draw.text((84 + depth, y + depth), ln, font=f_title, fill=(38, 20, 4, 240))
        draw.text((82, y - 2), ln, font=f_title, fill=(255, 248, 210, 255))
        draw.text((84, y), ln, font=f_title, fill=(251, 198, 56, 255))
        y += line_h

    out_rgb = Image.alpha_composite(canvas, overlay).convert("RGB")
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in (91, 84, 76):
        out_rgb.save(dst_jpg, "JPEG", quality=q, optimize=True)
        if dst_jpg.stat().st_size < 1_900_000:
            break
    return dst_jpg


def ensure_v2_thumbnail(ep_dir: Path, skey: str, ds: str, manifest: dict[str, Any], meta: dict[str, Any]) -> Path:
    prefix = SERIES_SPECS[skey]["master_prefix"]
    thumb_path = ep_dir / f"{prefix}_{ds}_Thumbnail_v2.jpg"
    if thumb_path.exists() and thumb_path.stat().st_size > 40_000:
        return thumb_path
    hero = ep_dir / "assets" / "B01.jpg"
    if not hero.exists():
        hero = next((ep_dir / "assets").glob("B*.jpg"))
    return render_v2_poster_thumbnail_pillow(
        hero,
        thumb_path,
        pill_ta=SERIES_SPECS[skey]["pill_badge"],
        title_ta=manifest.get("temple_place_ta") or meta.get("title", ""),
    )


def _parse_colab_sessions(out: str) -> set[str]:
    ignore = {"session", "active", "status", "there", "running", "assigned", "runtime"}
    ids: set[str] = set()
    for ln in out.splitlines():
        m = re.match(r"^\s*\[?([A-Za-z0-9_-]{5,16})\]?", ln)
        if m and m.group(1).lower() not in ignore and not m.group(1).startswith("-"):
            ids.add(m.group(1))
    return ids


def provision_colab_session() -> tuple[str, list[str]]:
    existing_res = run_colab(["sessions"], timeout_s=60, retries=2)
    existing = _parse_colab_sessions(existing_res.stdout)
    print(f"[Colab] Pre-existing protected sessions: {sorted(existing) or '<none>'}", flush=True)

    for gpu_args in (["new", "--gpu", "l4"], ["new", "--gpu", "t4", "--high-mem"], ["new", "--gpu", "t4"]):
        print(f"[Colab] Provisioning: {' '.join(gpu_args)}...", flush=True)
        run_colab(gpu_args, timeout_s=240, retries=1, check=False)
        cur_res = run_colab(["sessions"], timeout_s=60, retries=2)
        cur_ids = _parse_colab_sessions(cur_res.stdout)
        diff = sorted((cur_ids - existing) - PROTECTED_SESSIONS)
        for sid in diff:
            ping = run_colab(["exec", "-s", sid, "-c", 'print("PING_OK")', "--timeout", "60"], timeout_s=80, retries=1, check=False)
            if "PING_OK" in ping.stdout:
                print(f"[Colab] Provisioned healthy session: {sid}", flush=True)
                return sid, sorted(existing)
            run_colab(["stop", "-s", sid], timeout_s=60, retries=1, check=False)
    raise RuntimeError("Failed to provision healthy Colab GPU session.")


def render_single_episode_locally_cpu(job: dict[str, Any]) -> Path:
    """Fallback local runner CPU renderer (`libx264`) using `remote_temple_v4_worker.py` when Colab GPU CUs are depleted."""
    ep_dir: Path = job["ep_dir"]
    out_name: str = job["master_name"]
    slug: str = ep_dir.name
    work_v4 = ep_dir / "work_stickman_v4"

    stage = Path(f"/tmp/{slug}_cpu_work")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    try:
        shutil.copy2(work_v4 / "manifest_stickman_v4.json", stage / "manifest_stickman_v4.json")
        shutil.copy2(work_v4 / "spectrum_30fps.bin", stage / "spectrum_30fps.bin")
        shutil.copy2(work_v4 / "me_flow_circle_badge.png", stage / "me_flow_circle_badge.png")
        flac = work_v4 / "master_shishyanpro_v4_full.flac"
        shutil.copy2(
            flac if flac.exists() else (work_v4 / "master_shishyanpro_v4_full.wav"),
            stage / (flac.name if flac.exists() else "master_shishyanpro_v4_full.wav"),
        )
        shutil.copytree(ep_dir / "assets", stage / "assets")
        shutil.copytree(ep_dir / "fonts", stage / "fonts")
        shutil.copy2(ep_dir / "GuruKulaDesam.png", stage / "GuruKulaDesam.png")

        local_mp4 = ep_dir / out_name
        workers = max(3, os.cpu_count() or 4)
        print(f"[Local CPU Fallback] Rendering {slug} -> {local_mp4.name} via libx264 (workers={workers})...", flush=True)
        subprocess.run(
            [
                sys.executable,
                "-u",
                str(TOOLS_DIR / "remote_temple_v4_worker.py"),
                "--work-dir",
                str(stage),
                "--out-mp4",
                str(local_mp4),
                "--workers",
                str(workers),
            ],
            check=True,
        )
        assert local_mp4.exists() and local_mp4.stat().st_size > 5_000_000, f"Local CPU render output invalid: {local_mp4}"
        prepend_random_logo_intro(local_mp4)
        return local_mp4
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def render_episodes_on_colab(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not jobs:
        return []
    try:
        sid, _ = provision_colab_session()
    except Exception as exc:
        print(
            f"[Colab Fallback] Colab GPU unavailable ({exc}); falling back to local runner CPU rendering (up to 2 episodes this run within budget).",
            flush=True,
        )
        rendered: list[dict[str, Any]] = []
        t_start = time.time()
        for idx, job in enumerate(jobs):
            # Ensure at least 20 minutes remaining before starting another local CPU episode render
            if idx > 0 and (time.time() - t_start) > 2400:
                print("[Local CPU Fallback] Time budget threshold reached; remaining queued episodes will render on next scheduled tick.", flush=True)
                break
            render_single_episode_locally_cpu(job)
            rendered.append(job)
            if len(rendered) >= 2:
                break
        return rendered

    try:
        setup_py = Path("/tmp/_cloud_v4_setup.py")
        setup_py.write_text(REMOTE_FONT_AND_DEPS_SCRIPT, encoding="utf-8")
        run_colab(["exec", "-s", sid, "-f", str(setup_py), "--timeout", "1200"], timeout_s=1220, retries=1)
        run_colab(["upload", "-s", sid, str(TOOLS_DIR / "remote_temple_v4_worker.py"), "/content/remote_temple_v4_worker.py"], timeout_s=90, retries=3)
        time.sleep(2)

        for job in jobs:
            ep_dir: Path = job["ep_dir"]
            out_name: str = job["master_name"]
            slug: str = ep_dir.name
            work_v4 = ep_dir / "work_stickman_v4"

            stage = Path(f"/tmp/{slug}_stage")
            if stage.exists():
                shutil.rmtree(stage)
            stage.mkdir(parents=True)
            shutil.copy2(work_v4 / "manifest_stickman_v4.json", stage / "manifest_stickman_v4.json")
            shutil.copy2(work_v4 / "spectrum_30fps.bin", stage / "spectrum_30fps.bin")
            shutil.copy2(work_v4 / "me_flow_circle_badge.png", stage / "me_flow_circle_badge.png")
            flac = work_v4 / "master_shishyanpro_v4_full.flac"
            shutil.copy2(flac if flac.exists() else (work_v4 / "master_shishyanpro_v4_full.wav"), stage / (flac.name if flac.exists() else "master_shishyanpro_v4_full.wav"))
            shutil.copytree(ep_dir / "assets", stage / "assets")
            shutil.copytree(ep_dir / "fonts", stage / "fonts")
            shutil.copy2(ep_dir / "GuruKulaDesam.png", stage / "GuruKulaDesam.png")

            tar_p = Path(f"/tmp/{slug}_bundle.tar.gz")
            subprocess.run(["tar", "-C", str(stage), "-czf", str(tar_p), "."], check=True)
            shutil.rmtree(stage, ignore_errors=True)

            # Chunked upload if >35MB
            sz_mb = tar_p.stat().st_size / (1024 * 1024)
            remote_tar = f"/content/{slug}_bundle.tar.gz"
            if sz_mb <= 35:
                run_colab(["upload", "-s", sid, str(tar_p), remote_tar], timeout_s=240, retries=3)
                time.sleep(3)
            else:
                pref = f"/tmp/{slug}_chunk_"
                for old in glob.glob(pref + "*"):
                    os.remove(old)
                subprocess.run(["split", "-b", "35m", "-d", "-a", "3", str(tar_p), pref], check=True)
                parts = sorted(glob.glob(pref + "*"))
                rps = []
                for idx, pt in enumerate(parts):
                    rp = f"/content/{slug}_chunk_{idx:03d}"
                    run_colab(["upload", "-s", sid, pt, rp], timeout_s=240, retries=3)
                    rps.append(rp)
                    os.remove(pt)
                time.sleep(3)
                join_py = Path(f"/tmp/{slug}_join.py")
                join_py.write_text(
                    f"import os\nwith open('{remote_tar}','wb') as out:\n"
                    f"  for p in {rps!r}:\n    out.write(open(p,'rb').read()); os.remove(p)\n"
                    f"print('JOIN_OK', os.path.getsize('{remote_tar}'))\n",
                    encoding="utf-8",
                )
                run_colab(["exec", "-s", sid, "-f", str(join_py), "--timeout", "180"], timeout_s=200)
            tar_p.unlink(missing_ok=True)

            remote_work = f"/content/{slug}_work"
            remote_mp4 = f"/content/{out_name}"
            render_py = Path(f"/tmp/{slug}_render.py")
            render_py.write_text(
                f"""import os, select, subprocess, time
os.makedirs('{remote_work}', exist_ok=True)
subprocess.run("tar -xzf '{remote_tar}' -C '{remote_work}' && rm -f '{remote_tar}'", shell=True, check=True)
p = subprocess.Popen(
    "python3 -u /content/remote_temple_v4_worker.py --work-dir '{remote_work}' --out-mp4 '{remote_mp4}' --workers 6",
    shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
)
t0 = time.time()
while True:
    r, _, _ = select.select([p.stdout], [], [], 8.0)
    if r:
        ln = p.stdout.readline()
        if ln: print(ln, end="", flush=True)
        elif p.poll() is not None: break
    else:
        if p.poll() is not None: break
        print(f"[render heartbeat {{int(time.time()-t0)}}s] {slug}...", flush=True)
rc = p.wait()
assert rc == 0 and os.path.exists('{remote_mp4}') and os.path.getsize('{remote_mp4}') > 5_000_000, f"Render failed rc={{rc}}"
print("RENDER_CLOUD_SUCCESS", os.path.getsize('{remote_mp4}'), flush=True)
""",
                encoding="utf-8",
            )
            run_colab(["exec", "-s", sid, "-f", str(render_py), "--timeout", "0"], timeout_s=1800, retries=1)

            # Chunked MD5-verified download
            split_py = Path(f"/tmp/{slug}_split.py")
            split_py.write_text(
                f"""import glob, hashlib, os, subprocess
src = "{remote_mp4}"
sz = os.path.getsize(src)
h = hashlib.md5()
with open(src, "rb") as f:
    for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
for old in glob.glob("/content/{slug}_part_*"): os.remove(old)
subprocess.run(f"split -b 40m -d -a 3 '{{src}}' /content/{slug}_part_", shell=True, check=True)
print(f"SPLIT_META:{{sz}}:{{h.hexdigest()}}:{{','.join(sorted(glob.glob('/content/{slug}_part_*')))}}")
""",
                encoding="utf-8",
            )
            s_res = run_colab(["exec", "-s", sid, "-f", str(split_py), "--timeout", "180"], timeout_s=200)
            ml = [ln for ln in s_res.stdout.splitlines() if "SPLIT_META:" in ln][-1]
            _, sz_s, exp_md5, csv_parts = ml.split(":", 3)
            local_mp4 = ep_dir / out_name
            dl_dir = Path(f"/tmp/{slug}_dl")
            dl_dir.mkdir(parents=True, exist_ok=True)
            h_loc = hashlib.md5()
            with open(local_mp4, "wb") as out_f:
                for idx, rp in enumerate([x.strip() for x in csv_parts.split(",") if x.strip()]):
                    lp = dl_dir / f"p_{idx:03d}"
                    run_colab(["download", "-s", sid, rp, str(lp)], timeout_s=180, retries=3)
                    data = lp.read_bytes()
                    h_loc.update(data)
                    out_f.write(data)
            shutil.rmtree(dl_dir, ignore_errors=True)
            assert local_mp4.stat().st_size == int(sz_s) and h_loc.hexdigest() == exp_md5
            prepend_random_logo_intro(local_mp4)

            clean_py = Path(f"/tmp/{slug}_clean.py")
            clean_py.write_text(
                f"import glob, os, shutil\nshutil.rmtree('{remote_work}', ignore_errors=True)\n"
                f"if os.path.exists('{remote_mp4}'): os.remove('{remote_mp4}')\n"
                f"for p in glob.glob('/content/{slug}_part_*'): os.remove(p)\n",
                encoding="utf-8",
            )
            run_colab(["exec", "-s", sid, "-f", str(clean_py), "--timeout", "60"], timeout_s=80, check=False)
        return jobs
    finally:
        if sid not in PROTECTED_SESSIONS:
            print(f"[Colab Cleanup] Stopping our temporary session {sid}...", flush=True)
            run_colab(["stop", "-s", sid], timeout_s=60, retries=2, check=False)


def sync_tts_cache_to_drive() -> None:
    cache_dir = Path(os.environ.get("GKD_TTS_CACHE_DIR") or "/tmp/gkd_tts_cache_eleven_v4_091x")
    if cache_dir.exists() and list(cache_dir.glob("*.mp3")) and shutil.which("rclone"):
        subprocess.run(
            ["rclone", "copy", str(cache_dir), "gdrive:GuruKulaDesam/Assets/tts_cache_eleven_v4_091x", "--transfers", "16"],
            check=False,
        )


def publish_episode_record(skey: str, ds: str, ep_dir: Path, meta_path: Path, mp4_path: Path, thumb_path: Path, remote_dir: str) -> dict[str, Any] | None:
    hh, mm = SERIES_SPECS[skey]["slot_ist"]
    sched_ist = datetime.datetime.combine(datetime.date.fromisoformat(ds), datetime.time(hh, mm), tzinfo=IST)
    now_ist = datetime.datetime.now(IST)
    publish_at_iso = sched_ist.isoformat() if sched_ist > now_ist + datetime.timedelta(minutes=5) else ""

    if skey == "tdl_daily_guide":
        rec = publish_tdl_daily_guide_episode(mp4_path, thumb_path, meta_path, publish_at_override=publish_at_iso)
    else:
        rec = publish_single_episode(mp4_path, thumb_path, meta_path, privacy_override="public", publish_at_override=publish_at_iso)

    if rec and rec.get("video_id"):
        pub_json = meta_path.with_suffix(".published.json")
        if pub_json.exists() and shutil.which("rclone"):
            subprocess.run(["rclone", "copyto", str(pub_json), f"{remote_dir}/{pub_json.name}"], check=False)
        if mp4_path.exists() and shutil.which("rclone"):
            # Persist logo-prepended Master MP4 back if newly prepended
            subprocess.run(["rclone", "copyto", str(mp4_path), f"{remote_dir}/{mp4_path.name}"], check=False)
    return rec


def main() -> None:
    ap = argparse.ArgumentParser(description="100% Cloud-Autonomous Daily Video Pipeline across all 4 daily Tamil series.")
    ap.add_argument("--start-date", default="", help="Start date YYYY-MM-DD (default: today IST)")
    ap.add_argument("--days-ahead", type=int, default=2, help="Rolling days ahead to prepare & schedule (default: 2)")
    ap.add_argument("--max-episodes", type=int, default=4, help="Max episodes to Colab-render in a single run (default: 4)")
    ap.add_argument("--series", default="all", choices=[*SERIES_ORDER, "all"])
    ap.add_argument("--publish-only", action="store_true", help="Publish/schedule already Drive-rendered episodes without Colab rendering")
    ap.add_argument("--dry-run", action="store_true", help="Inspect Drive queue, ElevenLabs quota, and Colab/OAuth readiness only")
    args = ap.parse_args()

    today_ist = datetime.datetime.now(IST).date()
    start_dt = datetime.date.fromisoformat(args.start_date) if args.start_date.strip() else today_ist
    dates = [(start_dt + datetime.timedelta(days=i)).isoformat() for i in range(args.days_ahead + 1)]
    target_series = SERIES_ORDER if args.series == "all" else (args.series,)

    reg = load_registry()
    pub_map = reg.setdefault("published", {})

    drive_index: dict[str, tuple[list[str], set[str]]] = {}
    for skey in target_series:
        drive_index[skey] = rclone_list_subfolders_and_files(SERIES_SPECS[skey]["drive_folder"])

    ready_to_publish: list[dict[str, Any]] = []
    needs_render: list[dict[str, Any]] = []

    for ds in dates:
        for skey in target_series:
            reg_key = f"{skey}:{ds}"
            if reg_key in pub_map and pub_map[reg_key].get("video_id"):
                continue

            ep_dir, manifest, meta = SERIES_BUILDERS[skey](ds)
            slug = ep_dir.name
            remote_base = SERIES_SPECS[skey]["drive_folder"]
            prefix = SERIES_SPECS[skey]["master_prefix"]
            master_name = f"{prefix}_{ds}_Master.mp4"
            thumb_name = f"{prefix}_{ds}_Thumbnail_v2.jpg"

            dirs, files = drive_index[skey]
            remote_folder = next((d for d in dirs if d.startswith(ds)), slug)
            remote_dir = f"{remote_base}/{remote_folder}"

            has_pub = any(f.startswith(f"{remote_folder}/") and f.endswith(".published.json") for f in files)
            if has_pub:
                tmp_pub = Path("/tmp/_chk_pub") / skey / remote_folder
                tmp_pub.mkdir(parents=True, exist_ok=True)
                subprocess.run(["rclone", "copy", remote_dir, str(tmp_pub), "--include", "*.published.json"], check=False)
                p_files = list(tmp_pub.glob("*.published.json"))
                if p_files:
                    pdata = json.loads(p_files[0].read_text(encoding="utf-8"))
                    if pdata.get("video_id"):
                        pub_map[reg_key] = pdata
                        save_registry(reg)
                        continue

            has_mp4 = f"{remote_folder}/{master_name}" in files
            has_thumb = f"{remote_folder}/{thumb_name}" in files
            item = {
                "skey": skey,
                "ds": ds,
                "reg_key": reg_key,
                "ep_dir": ep_dir,
                "manifest": manifest,
                "meta": meta,
                "remote_dir": remote_dir,
                "master_name": master_name,
                "thumb_name": thumb_name,
            }
            if has_mp4 and has_thumb:
                ready_to_publish.append(item)
            elif not args.publish_only:
                needs_render.append(item)

    print(
        f"[Autonomous Queue] Dates={dates[0]}..{dates[-1]} | ReadyToPublish={len(ready_to_publish)} | NeedsRender={len(needs_render)}",
        flush=True,
    )
    for it in ready_to_publish:
        print(f"  [PublishReady] {it['reg_key']} -> {it['remote_dir']}", flush=True)
    for it in needs_render[: args.max_episodes]:
        print(f"  [NeedsRender]  {it['reg_key']} -> {it['remote_dir']}", flush=True)

    if args.dry_run:
        avail, details = check_elevenlabs_available_chars()
        print(f"[DryRun ElevenLabs] total_rem={avail} chars | {details}", flush=True)
        cs = run_colab(["sessions"], timeout_s=60, retries=1, check=False)
        print(f"[DryRun Colab] sessions rc={cs.returncode}:\n{cs.stdout.strip()}", flush=True)
        return

    # 1. Immediately publish/schedule any episodes already rendered on Google Drive
    for it in ready_to_publish:
        ep_dir: Path = it["ep_dir"]
        ep_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rclone", "copy", it["remote_dir"], str(ep_dir), "--transfers", "8"], check=True)
        metas = list(ep_dir.glob("*_youtube_metadata.json"))
        meta_path = metas[0] if metas else (ep_dir / f"{ep_dir.name}_youtube_metadata.json")
        if not meta_path.exists():
            meta_path.write_text(json.dumps(it["meta"], ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            rec = publish_episode_record(
                it["skey"], it["ds"], ep_dir, meta_path, ep_dir / it["master_name"], ep_dir / it["thumb_name"], it["remote_dir"]
            )
            if rec and rec.get("video_id"):
                pub_map[it["reg_key"]] = rec
                save_registry(reg)
        except Exception as exc:
            print(f"[Publish Note] {it['reg_key']}: {exc}", flush=True)

    # 2. Render up to --max-episodes pending episodes in one shared Colab session
    render_batch = needs_render[: args.max_episodes]
    if not render_batch:
        print("[Autonomous Pipeline] No pending renders needed; done.", flush=True)
        return

    # Hydrate TTS cache from Drive first so existing hashes cost 0 ElevenLabs credits
    tts_cache_dir = Path(os.environ.get("GKD_TTS_CACHE_DIR") or "/tmp/gkd_tts_cache_eleven_v4_091x")
    if not tts_cache_dir.exists() and shutil.which("rclone"):
        tts_cache_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["rclone", "copy", "gdrive:GuruKulaDesam/Assets/tts_cache_eleven_v4_091x", str(tts_cache_dir), "--transfers", "16"],
            check=False,
        )

    avail_chars, sub_info = check_elevenlabs_available_chars()
    print(f"[ElevenLabs Check] available={avail_chars} chars | {sub_info}", flush=True)
    if avail_chars < 2600:
        print(
            "[ElevenLabs Standby] Remaining eleven_v4 credits < 2600 chars. Strictly adhering to Global Rule 1.8 "
            "(zero non-ElevenLabs fallback). Exiting 0 cleanly until quota resets/top-up.",
            flush=True,
        )
        return

    prepared_jobs: list[dict[str, Any]] = []
    for it in render_batch:
        ep_dir: Path = it["ep_dir"]
        _copy_runtime_assets(ep_dir)
        manifest_path = ep_dir / "manifest.json"
        meta_path = ep_dir / f"{ep_dir.name}_youtube_metadata.json"
        manifest_path.write_text(json.dumps(it["manifest"], ensure_ascii=False, indent=2), encoding="utf-8")
        meta_path.write_text(json.dumps(it["meta"], ensure_ascii=False, indent=2), encoding="utf-8")

        try:
            subprocess.run(
                [sys.executable, str(TOOLS_DIR / "build_temple_v4_package.py"), "--ep-dir", str(ep_dir), "--manifest", str(manifest_path)],
                check=True,
            )
            thumb_p = ensure_v2_thumbnail(ep_dir, it["skey"], it["ds"], it["manifest"], it["meta"])
            it["meta_path"] = meta_path
            it["thumb_path"] = thumb_p
            prepared_jobs.append(it)
        except Exception as exc:
            if "quota" in str(exc).lower() or "limit" in str(exc).lower() or "credit" in str(exc).lower():
                print(f"[ElevenLabs Standby Mid-Batch] Stopping package builds gracefully: {exc}", flush=True)
                break
            raise

    sync_tts_cache_to_drive()
    if not prepared_jobs:
        print("[Autonomous Pipeline] 0 prepared jobs for Colab; exiting cleanly.", flush=True)
        return

    rendered_jobs = render_episodes_on_colab(prepared_jobs)

    for it in rendered_jobs:
        ep_dir: Path = it["ep_dir"]
        mp4_path = ep_dir / it["master_name"]
        thumb_path = it["thumb_path"]
        meta_path = it["meta_path"]
        # Upload full rendered episode folder to Google Drive before YouTube publish
        subprocess.run(
            ["rclone", "copy", str(ep_dir), it["remote_dir"], "--transfers", "8", "--exclude", "beat_audio_shishyanpro_v4_clean/**", "--exclude", "work_stickman_v4/*.wav", "--exclude", "work_stickman_v4/*.flac"],
            check=True,
        )
        try:
            rec = publish_episode_record(it["skey"], it["ds"], ep_dir, meta_path, mp4_path, thumb_path, it["remote_dir"])
            if rec and rec.get("video_id"):
                pub_map[it["reg_key"]] = rec
                save_registry(reg)
        except Exception as exc:
            print(f"[Publish Deferred] {it['reg_key']} (safely staged on Drive for next run): {exc}", flush=True)


if __name__ == "__main__":
    main()

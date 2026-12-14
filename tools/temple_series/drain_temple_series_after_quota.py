#!/usr/bin/env python3
"""
Quota-gated end-to-end drain & scheduler for GuruKulaDesam தல வரலாறு (`Ep 22..147`)
and companion 9:16 📖 தல அதிசயம் Climax Shorts.

Enforces Global Rules:
  - Rule 1.8: Strict ElevenLabs-only Tamil TTS (`eleven_v4` @ 84%). Zero free TTS fallback.
  - Rule 1.4 / 1.10: All 1080p renders & 9:16 Short slices run on Colab GPU with random Logo Videos intro.
  - Rule 1.9: Strict max 2 தல வரலாறு videos/IST day (`07:00 IST` & `19:30 IST`).
"""
from __future__ import annotations

import argparse
import datetime
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import requests

BASE_DIR = Path(os.environ.get("GKD_TEMPLE_WORK_ROOT") or "/home/shishyan/GuruKulaDesam_Local")
PYTHON_BIN = os.environ.get("GKD_PYTHON_BIN") or (
    "/home/shishyan/GuruKulaDesam_Local/.venv/bin/python"
    if Path("/home/shishyan/GuruKulaDesam_Local/.venv/bin/python").exists()
    else sys.executable
)
QUEUE_FILE = Path(os.environ.get("GKD_4I_QUEUE_PATH") or str(BASE_DIR / "gkd_4i_shorts_and_lunar_queue.json"))
PENDING_QUOTA_FILE = BASE_DIR / "pending_quota_queue.json"
GDRIVE_EPISODES_ROOT = Path(
    os.environ.get("GKD_EPISODES_OUT_DIR")
    or (
        "/home/shishyan/GoogleDrive_GuruKulaDesam/GuruKulaDesam/Episodes"
        if Path("/home/shishyan/GoogleDrive_GuruKulaDesam").exists()
        else "/tmp/gkd_episodes_out"
    )
)
GDRIVE_CLOUD_QUEUE_REMOTE = os.environ.get("GKD_TEMPLE_CLOUD_QUEUE_REMOTE") or "gdrive:GuruKulaDesam/Temple_Series_Cloud_Queue"
LOCK_FILE = Path("/tmp/drain_temple_series_after_quota.lock")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

for _p in (str(BASE_DIR), "/home/shishyan/GitHub/GuruKulaDesam/tools"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

from build_temple_v4_package import load_elevenlabs_profiles, sanitize_spoken
from gdrive_cloud_lock import acquire_drive_execution_lease


def load_dotenv_files() -> None:
    for env_path in (BASE_DIR / ".env", Path("/home/shishyan/GitHub/GuruKulaDesam/.env")):
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip("'\"")
            if k and k not in os.environ and v:
                os.environ[k] = v


def is_ep_visually_ready(ep_dir: Path) -> bool:
    stills = len(list((ep_dir / "assets").glob("B*.jpg"))) if (ep_dir / "assets").exists() else 0
    if stills < 24 and (ep_dir / "scenes").exists():
        stills = len(list((ep_dir / "scenes").glob("B*.jpg")))
    thumbs = sorted(ep_dir.glob("*_thumbnail_v2.jpg"))
    return stills >= 24 and bool(thumbs) and thumbs[0].stat().st_size > 40_000


def check_live_elevenlabs_quotas() -> list[dict]:
    profiles = load_elevenlabs_profiles()
    statuses = []
    for api_key, voice_id, voice_name in profiles:
        rec = {
            "voice_name": voice_name,
            "voice_id": voice_id,
            "key_tail": api_key[-4:] if len(api_key) >= 4 else api_key,
            "remaining_chars": 0,
            "used_chars": None,
            "limit_chars": None,
            "reset_ist": "unknown",
            "status": "unknown",
        }
        try:
            r = requests.get(
                "https://api.elevenlabs.io/v1/user/subscription",
                headers={"xi-api-key": api_key},
                timeout=15,
            )
            if r.status_code == 200:
                d = r.json()
                used = int(d.get("character_count", 0))
                limit = int(d.get("character_limit", 0))
                rem = max(0, limit - used)
                rst = d.get("next_character_count_reset_unix")
                rst_str = (
                    datetime.datetime.fromtimestamp(rst, tz=IST).strftime("%Y-%m-%d %H:%M:%S IST")
                    if rst
                    else "N/A"
                )
                rec.update(
                    {
                        "remaining_chars": rem,
                        "used_chars": used,
                        "limit_chars": limit,
                        "reset_ist": rst_str,
                        "status": "ok",
                    }
                )
            else:
                rec["status"] = f"HTTP {r.status_code}"
        except Exception as exc:
            rec["status"] = f"error: {exc}"
        statuses.append(rec)
    return statuses


def find_ep_manifest(ep_dir: Path) -> Path:
    cands = [p for p in sorted(ep_dir.glob("*manifest*.json")) if "stickman" not in p.name]
    if not cands:
        raise FileNotFoundError(f"No 24-beat manifest found in {ep_dir}")
    return cands[0]


def compute_needed_tts_chars(ep_dir: Path) -> int:
    manifest = json.loads(find_ep_manifest(ep_dir).read_text(encoding="utf-8"))
    audio_dir = ep_dir / "beat_audio_shishyanpro_v4_clean"
    needed = 0
    for b in manifest.get("beats", []):
        bid = b.get("beat_id", "")
        mp3 = audio_dir / f"{bid}.mp3"
        if mp3.exists() and mp3.stat().st_size > 2048:
            continue
        spoken = sanitize_spoken(b.get("spoken_tamil", ""), for_tts=True)
        needed += len(spoken)
    return needed


def update_pending_quota_json(statuses: list[dict], pending_count: int) -> None:
    if not PENDING_QUOTA_FILE.exists():
        return
    try:
        pq = json.loads(PENDING_QUOTA_FILE.read_text(encoding="utf-8"))
        pq["updated_at_ist"] = datetime.datetime.now(IST).isoformat()
        pq["live_elevenlabs_accounts"] = statuses
        pq["pending_thala_varalaru_count"] = pending_count
        PENDING_QUOTA_FILE.write_text(json.dumps(pq, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception:
        pass


def make_drive_ep_folder_name(ep_num: int, ep_dir_name: str) -> str:
    slug = re.sub(r"^ep\d+_", "", ep_dir_name)
    title_slug = "_".join(w.capitalize() for w in slug.split("_") if w)
    return f"Ep{ep_num:02d}_{title_slug}"


def run_step(cmd: list[str], label: str, check: bool = True) -> subprocess.CompletedProcess:
    print(f"[Drain] --> {label}: {' '.join(cmd)}", flush=True)
    proc = subprocess.run(cmd, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Step '{label}' failed with exit code {proc.returncode}")
    return proc


def sync_cloud_receipts_from_drive() -> None:
    """Pull any *.published.json receipts & latest queue written by GitHub Actions so local never repeats cloud work."""
    tmp_pub = Path("/tmp/gkd_temple_cloud_pub_sync")
    if tmp_pub.exists():
        shutil.rmtree(tmp_pub)
    tmp_pub.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [
            "rclone", "copy",
            "--include", "ep*/*_youtube_metadata.published.json",
            GDRIVE_CLOUD_QUEUE_REMOTE,
            str(tmp_pub),
        ],
        capture_output=True,
        text=True,
    )
    if res.returncode == 0:
        synced = 0
        for p in tmp_pub.glob("ep*/*_youtube_metadata.published.json"):
            dst = BASE_DIR / p.parent.name / p.name
            if dst.parent.exists() and not dst.exists():
                shutil.copy2(p, dst)
                synced += 1
        if synced:
            print(f"[Cloud->Local Sync] Imported {synced} published receipt(s) from {GDRIVE_CLOUD_QUEUE_REMOTE}!", flush=True)
    shutil.rmtree(tmp_pub, ignore_errors=True)


def push_episode_receipt_and_queue_to_drive(ep_dir: Path) -> None:
    """Immediately push *.published.json + updated queue to Google Drive so GitHub Actions never repeats local work."""
    for pub_p in ep_dir.glob("*_youtube_metadata.published.json"):
        subprocess.run(
            ["rclone", "copyto", str(pub_p), f"{GDRIVE_CLOUD_QUEUE_REMOTE}/{ep_dir.name}/{pub_p.name}"],
            check=False,
        )
    if QUEUE_FILE.exists():
        subprocess.run(
            ["rclone", "copyto", str(QUEUE_FILE), f"{GDRIVE_CLOUD_QUEUE_REMOTE}/gkd_4i_shorts_and_lunar_queue.json"],
            check=False,
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-episodes", type=int, default=2, help="Max episodes to build & schedule per run")
    ap.add_argument("--ep-num", type=int, default=None, help="Optional explicit episode number override")
    ap.add_argument("--dry-run", action="store_true", help="Print quota & queue status only without modifying anything")
    ap.add_argument("--min-buffer-chars", type=int, default=300, help="Minimum safety buffer chars on ElevenLabs account")
    ap.add_argument("--local-override", action="store_true", help="Acquire Google Drive local-override lease so GitHub Actions yields without duplicate work")
    ap.add_argument("--force-override", action="store_true", help="Preempt an active GitHub Actions lease after syncing latest Drive receipts")
    args = ap.parse_args()

    load_dotenv_files()

    # Non-blocking single-instance lock
    lock_fd = open(LOCK_FILE, "w")
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("[Drain] Another drain_temple_series_after_quota.py instance is running; exiting cleanly.")
        return

    with acquire_drive_execution_lease(
        drive_root=GDRIVE_CLOUD_QUEUE_REMOTE,
        pipeline_name="gkd-temple-series",
        local_override=args.local_override or (os.environ.get("GITHUB_ACTIONS", "").lower() != "true"),
        force_override=args.force_override,
        lease_minutes=90,
    ) as may_proceed:
        if not may_proceed:
            return
        _run_drain_with_lease(args)


def _run_drain_with_lease(args: argparse.Namespace) -> None:
    sync_cloud_receipts_from_drive()

    if not args.dry_run and (BASE_DIR / "resume_pending_stills_after_quota.py").exists() and not os.environ.get("GITHUB_ACTIONS"):
        run_step(
            [PYTHON_BIN, str(BASE_DIR / "resume_pending_stills_after_quota.py"), "--max-episodes", str(args.max_episodes)],
            "Resume Pending Stills/Thumbnails",
            check=False,
        )

    assert QUEUE_FILE.exists(), f"Missing queue file: {QUEUE_FILE}"
    q_data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    lunar_q = q_data.get("lunar_panchangam_temple_queue", [])
    shorts_q = q_data.get("climax_shorts_queue", [])

    pending_eps = []
    for item in lunar_q:
        ep_dir = BASE_DIR / item["episode_dir"]
        if not ep_dir.exists():
            continue
        if list(ep_dir.glob("*_youtube_metadata.published.json")):
            continue
        if args.ep_num is not None and item["episode_num"] != args.ep_num:
            continue
        pending_eps.append(item)

    pending_shorts = [s for s in shorts_q if s.get("status") != "scheduled"]
    statuses = check_live_elevenlabs_quotas()
    max_rem = max((s["remaining_chars"] for s in statuses), default=0)

    if not args.dry_run:
        update_pending_quota_json(statuses, len(pending_eps))

    print("=== ELEVENLABS LIVE QUOTA ===", flush=True)
    for st in statuses:
        print(
            f"  {st['voice_name']} (*{st['key_tail']}): remaining={st['remaining_chars']} "
            f"(used={st['used_chars']}/{st['limit_chars']}) | reset={st['reset_ist']} | {st['status']}",
            flush=True,
        )
    visual_ready_count = sum(1 for item in pending_eps if is_ep_visually_ready(BASE_DIR / item["episode_dir"]))
    print(
        f"=== QUEUE STATUS ===\n"
        f"  Pending 16:9 தல வரலாறு episodes : {len(pending_eps)} "
        f"(visual_ready={visual_ready_count}, visual_pending={len(pending_eps) - visual_ready_count})\n"
        f"  Pending 9:16 📖 தல அதிசயம் Shorts: {len(pending_shorts)}",
        flush=True,
    )

    if not pending_eps:
        print("[Drain] No pending தல வரலாறு episodes remaining!")
        return

    if args.dry_run:
        print("\n--- First 6 Queued Episodes ---")
        for item in pending_eps[:6]:
            ep_dir = BASE_DIR / item["episode_dir"]
            need = compute_needed_tts_chars(ep_dir)
            print(
                f"  Rank {item['queue_rank']:03d} | Ep{item['episode_num']:02d} ({item['episode_dir']}) | "
                f"needed_chars={need} | slot={item['publish_slot_ist']} | {item.get('aligned_panchangam_occasion', '')}",
                flush=True,
            )
        return

    processed = 0
    for item in pending_eps:
        if processed >= args.max_episodes:
            break
        ep_num = int(item["episode_num"])
        ep_dir = BASE_DIR / item["episode_dir"]
        if not is_ep_visually_ready(ep_dir):
            print(
                f"[Drain] Skipping Ep{ep_num:02d} ({ep_dir.name}): stills/thumb still pending image quota reset.",
                flush=True,
            )
            continue
        manifest_path = find_ep_manifest(ep_dir)
        meta_path = ep_dir / f"{ep_dir.name}_v4_youtube_metadata.json"
        thumbs = sorted(ep_dir.glob("*_thumbnail_v2.jpg"))
        thumb_path = thumbs[0]

        needed_chars = compute_needed_tts_chars(ep_dir)
        statuses = check_live_elevenlabs_quotas()
        max_rem = max((s["remaining_chars"] for s in statuses), default=0)
        if needed_chars > 0 and max_rem < needed_chars + args.min_buffer_chars:
            print(
                f"[Quota Gate] Max single-account ElevenLabs remaining chars ({max_rem}) < "
                f"needed ({needed_chars} + {args.min_buffer_chars} buffer) for Ep{ep_num:02d}. "
                f"Waiting for quota backup/reset.",
                flush=True,
            )
            break

        # 4a. V4 Audio & Stickman Package
        run_step(
            [
                PYTHON_BIN,
                str(BASE_DIR / "build_temple_v4_package.py"),
                "--ep-dir", str(ep_dir),
                "--manifest", str(manifest_path),
                "--skip-assets",
            ],
            f"Ep{ep_num:02d} V4 Package",
        )

        # 4b. Refresh Accurate Multi-Act Chapters in Metadata
        run_step(
            [
                PYTHON_BIN,
                str(BASE_DIR / "generate_temple_youtube_metadata.py"),
                "--min-ep", str(ep_num),
                "--max-ep", str(ep_num),
            ],
            f"Ep{ep_num:02d} Refresh Metadata Chapters",
        )

        # 4c. Colab L4 GPU Proof + Master Render + Logo Intro
        drive_folder = make_drive_ep_folder_name(ep_num, ep_dir.name)
        out_name = f"GuruKulaDesam_{drive_folder}_V4_Master.mp4"
        drive_dir = GDRIVE_EPISODES_ROOT / drive_folder
        drive_mp4 = drive_dir / out_name
        local_mp4 = ep_dir / out_name

        if not (drive_mp4.exists() and drive_mp4.stat().st_size > 10_000_000):
            job_spec = f"{ep_dir}:{out_name}"
            run_step(
                [PYTHON_BIN, str(BASE_DIR / "render_temple_v4_colab.py"), "--stage", "proof", "--job", job_spec],
                f"Ep{ep_num:02d} Colab Proof",
            )
            run_step(
                [PYTHON_BIN, str(BASE_DIR / "render_temple_v4_colab.py"), "--stage", "render", "--job", job_spec],
                f"Ep{ep_num:02d} Colab Render + Logo Intro",
            )
            drive_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(local_mp4, drive_mp4)
            run_step(["rclone", "copy", str(drive_mp4), f"gdrive:GuruKulaDesam/Episodes/{drive_folder}/"], f"Ep{ep_num:02d} rclone sync")
            if drive_mp4.exists() and drive_mp4.stat().st_size == local_mp4.stat().st_size:
                local_mp4.unlink()

        # 4d. Schedule 16:9 தல வரலாறு on @guru-kula-desam (<= 2/day Rule 1.9)
        pub_cmd = [
            PYTHON_BIN,
            str(BASE_DIR / "publish_gkd_temple_episode.py"),
            "--video", str(drive_mp4),
            "--thumb", str(thumb_path),
            "--meta-json", str(meta_path),
        ]
        slot_utc = item.get("publish_slot_utc", "")
        use_slot = False
        if slot_utc:
            dt_slot = datetime.datetime.fromisoformat(slot_utc.replace("Z", "+00:00"))
            if dt_slot > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=20):
                use_slot = True
        if use_slot:
            res = run_step([*pub_cmd, "--publish-at", slot_utc], f"Ep{ep_num:02d} Publish (slot {slot_utc})", check=False)
            if res.returncode != 0:
                print(f"[Drain] Slot {slot_utc} unavailable/capped; falling back to auto-slot...", flush=True)
                run_step(pub_cmd, f"Ep{ep_num:02d} Publish (auto-slot)")
        else:
            run_step(pub_cmd, f"Ep{ep_num:02d} Publish (auto-slot)")

        # 4e. Refresh Queue, Push Receipt to Drive, & Slice/Schedule Companion 9:16 📖 தல அதிசயம் Short
        tomorrow_str = (datetime.datetime.now(IST).date() + datetime.timedelta(days=1)).isoformat()
        run_step(
            [PYTHON_BIN, str(BASE_DIR / "build_4i_shorts_and_lunar_queue.py"), "--start-date", tomorrow_str],
            f"Ep{ep_num:02d} Refresh 4i Queue",
            check=False,
        )
        push_episode_receipt_and_queue_to_drive(ep_dir)
        run_step(
            [PYTHON_BIN, str(BASE_DIR / "execute_4i_climax_shorts_colab.py"), "--count", "1"],
            f"Ep{ep_num:02d} Slice & Schedule Climax Short",
            check=False,
        )
        push_episode_receipt_and_queue_to_drive(ep_dir)
        processed += 1

    print(f"[Drain] Completed processed={processed} episode(s).", flush=True)


if __name__ == "__main__":
    main()

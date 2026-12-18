#!/usr/bin/env python3
"""
100% Cloud-Autonomous GitHub Actions Runner for @guru-kula-desam தல வரலாறு (South Indian Temple Series)
========================================================================================================
Coordinates seamlessly with local workstation `--local-override` runs via `gdrive_cloud_lock`:
  1. Acquires Google Drive execution lease on `gdrive:GuruKulaDesam/Temple_Series_Cloud_Queue`.
     - If a local `--local-override` run is active on the workstation, yields immediately (`exit 0`)!
  2. Pulls `gkd_4i_shorts_and_lunar_queue.json` and ALL existing `ep*/*_youtube_metadata.published.json`
     receipts from `gdrive:GuruKulaDesam/Temple_Series_Cloud_Queue/` so neither cloud nor local ever
     repeats an already-scheduled episode.
  3. Checks live ElevenLabs `eleven_v4` (`0.91x`) character quota (`ShishyanTM` + `GuruKulaDesam` fallback).
  4. Downloads ONLY the next `1..max_episodes` unscheduled `ep*_*` source folders (`~19 MB` each, all 24
     `16:9` stills + `*_thumbnail_v2.jpg` already pre-generated!), plus the 4 studio music stems
     (`Intro.wav`, `Interlude.wav`, `Background.wav`, `Outro.wav`) and `_shared_assets/`.
  5. Synthesizes ElevenLabs `eleven_v4` (`0.91x`) audio + 4-stem mix (`build_temple_v4_package.py`),
     syncs synthesized `beat_audio_shishyanpro_v4_clean/*.mp3` back to Google Drive, renders the 1080p30
     V4 Yoga-Stickman Master on Colab GPU (`render_temple_v4_colab.py` via `colab --auth adc`, strictly
     leaving pre-existing Colab sessions untouched!), prepends a random `<= 3.0s` muted logo video intro
     (`gdrive:Logo Videos`), uploads the Master MP4 to `gdrive:GuruKulaDesam/Episodes/EpXX_*/`, schedules
     onto `@guru-kula-desam` enforcing `<= 2/day` (`07:00 AM IST` & `07:30 PM IST`) + live YouTube channel
     title deduplication, and immediately flushes `*.published.json` back to Google Drive & Git!
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
TEMPLE_TOOLS_DIR = TOOLS_DIR / "temple_series"
for _p in (str(REPO_ROOT), str(TOOLS_DIR), str(TEMPLE_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gdrive_cloud_lock import acquire_drive_execution_lease, rclone_read_json
from build_temple_v4_package import load_elevenlabs_profiles, sanitize_spoken

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DRIVE_QUEUE_ROOT = os.environ.get("GKD_TEMPLE_CLOUD_QUEUE_REMOTE") or "gdrive:GuruKulaDesam/Temple_Series_Cloud_Queue"
DRIVE_STEMS_ROOT = "gdrive:GuruKulaDesam/Assets/tamil-daily-life"
DRIVE_EPISODES_ROOT = "gdrive:GuruKulaDesam/Episodes"


def run_cmd(cmd: list[str], label: str, env: dict[str, str] | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print(f"[Temple Cloud] --> {label}: {' '.join(cmd)}", flush=True)
    proc = subprocess.run(cmd, text=True, env=env)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Step '{label}' failed with exit code {proc.returncode}")
    return proc


def check_elevenlabs_quotas() -> list[dict]:
    import requests

    statuses = []
    for api_key, voice_id, voice_name in load_elevenlabs_profiles():
        rec = {
            "voice_name": voice_name,
            "voice_id": voice_id,
            "key_tail": api_key[-4:] if len(api_key) >= 4 else api_key,
            "remaining_chars": 0,
            "status": "unknown",
        }
        try:
            r = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": api_key}, timeout=15)
            if r.status_code == 200:
                d = r.json()
                rec["remaining_chars"] = max(0, int(d.get("character_limit", 0)) - int(d.get("character_count", 0)))
                rec["status"] = "ok"
            else:
                rec["status"] = f"HTTP {r.status_code}"
        except Exception as exc:
            rec["status"] = f"error: {exc}"
        statuses.append(rec)
    return statuses


def make_drive_ep_folder_name(ep_num: int, ep_dir_name: str) -> str:
    slug = re.sub(r"^ep\d+_", "", ep_dir_name)
    title_slug = "_".join(w.capitalize() for w in slug.split("_") if w)
    return f"Ep{ep_num:02d}_{title_slug}"


def compute_needed_chars(ep_dir: Path) -> int:
    cands = [p for p in sorted(ep_dir.glob("*manifest*.json")) if "stickman" not in p.name]
    if not cands:
        return 0
    mf = json.loads(cands[0].read_text(encoding="utf-8"))
    aud_dir = ep_dir / "beat_audio_shishyanpro_v4_clean"
    needed = 0
    for b in mf.get("beats", []):
        mp3 = aud_dir / f"{b.get('beat_id', '')}.mp3"
        if mp3.exists() and mp3.stat().st_size > 2048:
            continue
        needed += len(sanitize_spoken(b.get("spoken_tamil", ""), for_tts=True))
    return needed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-episodes", type=int, default=2, help="Max episodes to build & schedule per cloud tick")
    ap.add_argument("--ep-num", type=int, default=None, help="Optional explicit episode number")
    ap.add_argument("--min-buffer-chars", type=int, default=300)
    ap.add_argument("--local-override", action="store_true", help="Acquire preemptive local-override lease")
    ap.add_argument("--force-override", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    work_root = Path(os.environ.get("GKD_TEMPLE_WORK_ROOT") or "/tmp/gkd_temple_cloud_work")
    stems_dir = Path(os.environ.get("GKD_STEMS_DIR") or "/tmp/gkd_temple_stems")
    work_root.mkdir(parents=True, exist_ok=True)
    stems_dir.mkdir(parents=True, exist_ok=True)

    with acquire_drive_execution_lease(
        drive_root=DRIVE_QUEUE_ROOT,
        pipeline_name="gkd-temple-series",
        local_override=args.local_override,
        force_override=args.force_override,
        lease_minutes=95,
    ) as may_proceed:
        if not may_proceed:
            return

        # 1. Pull latest queue JSON (prefer Drive copy if updated by local/cloud, else repo copy)
        repo_queue_path = REPO_ROOT / "production" / "shorts_metadata" / "gkd_4i_shorts_and_lunar_queue.json"
        work_queue_path = work_root / "gkd_4i_shorts_and_lunar_queue.json"
        drive_q = rclone_read_json(f"{DRIVE_QUEUE_ROOT}/gkd_4i_shorts_and_lunar_queue.json")
        if drive_q and drive_q.get("lunar_panchangam_temple_queue"):
            work_queue_path.write_text(json.dumps(drive_q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        elif repo_queue_path.exists():
            shutil.copy2(repo_queue_path, work_queue_path)
        else:
            raise FileNotFoundError("Missing gkd_4i_shorts_and_lunar_queue.json on both Drive and repository!")

        # 2. Pull ALL light-weight `ep*/*_youtube_metadata.published.json` receipts from Drive
        subprocess.run(
            ["rclone", "copy", "--include", "ep*/*_youtube_metadata.published.json", DRIVE_QUEUE_ROOT, str(work_root)],
            check=False,
        )

        q_data = json.loads(work_queue_path.read_text(encoding="utf-8"))
        lunar_q = q_data.get("lunar_panchangam_temple_queue", [])

        candidates: list[dict] = []
        for item in lunar_q:
            ep_dir = work_root / item["episode_dir"]
            if list(ep_dir.glob("*_youtube_metadata.published.json")):
                continue
            if args.ep_num is not None and int(item["episode_num"]) != args.ep_num:
                continue
            candidates.append(item)

        statuses = check_elevenlabs_quotas()
        print("=== ELEVENLABS LIVE QUOTA ===", flush=True)
        for st in statuses:
            print(f"  {st['voice_name']} (*{st['key_tail']}): remaining={st['remaining_chars']} | {st['status']}", flush=True)
        print(f"=== TEMPLE SERIES CLOUD QUEUE ===\n  Unscheduled episodes remaining: {len(candidates)}", flush=True)

        if not candidates:
            print("[Temple Cloud] All queued தல வரலாறு episodes are published or scheduled!")
            return

        if args.dry_run:
            for item in candidates[: min(6, len(candidates))]:
                print(
                    f"  [Dry-Run Next] Rank {item.get('queue_rank', 0):03d} | Ep{int(item['episode_num']):02d} "
                    f"({item['episode_dir']}) | slot={item.get('publish_slot_ist')} | {item.get('title', '')[:65]}",
                    flush=True,
                )
            return

        # 3. Pull shared badge + 4 studio music stems once per run
        shared_dir = work_root / "_shared_assets"
        shared_dir.mkdir(parents=True, exist_ok=True)
        run_cmd(["rclone", "copy", f"{DRIVE_QUEUE_ROOT}/_shared_assets", str(shared_dir)], "Pull shared badge & thank-you audio", check=False)
        for stem in ("Intro.wav", "Interlude.wav", "Background.wav", "Outro.wav"):
            if not (stems_dir / stem).exists():
                run_cmd(["rclone", "copyto", f"{DRIVE_STEMS_ROOT}/{stem}", str(stems_dir / stem)], f"Pull {stem}")

        child_env = os.environ.copy()
        child_env["GKD_TEMPLE_WORK_ROOT"] = str(work_root)
        child_env["GKD_STEMS_DIR"] = str(stems_dir)
        child_env["GKD_4I_QUEUE_PATH"] = str(work_queue_path)
        child_env["GKD_CRED_DIR"] = str(REPO_ROOT / "data" / "credentials")
        if (shared_dir / "me_flow_circle_badge.png").exists():
            child_env["GKD_V3_BADGE_PNG"] = str(shared_dir / "me_flow_circle_badge.png")
        if (shared_dir / "B47.mp3").exists():
            child_env["GKD_SHARED_THANKYOU_MP3"] = str(shared_dir / "B47.mp3")

        processed = 0
        for item in candidates:
            if processed >= args.max_episodes:
                break
            ep_num = int(item["episode_num"])
            ep_name = item["episode_dir"]
            ep_dir = work_root / ep_name
            ep_dir.mkdir(parents=True, exist_ok=True)

            print(f"\n[Temple Cloud] Pulling source assets for Ep{ep_num:02d} ({ep_name})...", flush=True)
            run_cmd(["rclone", "copy", f"{DRIVE_QUEUE_ROOT}/{ep_name}", str(ep_dir)], f"Pull {ep_name}")

            if list(ep_dir.glob("*_youtube_metadata.published.json")):
                print(f"[Temple Cloud] {ep_name} already has a published receipt on Drive; skipping.", flush=True)
                continue

            stills = len(list((ep_dir / "assets").glob("B*.jpg"))) if (ep_dir / "assets").exists() else 0
            thumbs = sorted(ep_dir.glob("*_thumbnail_v2.jpg"))
            if stills < 24 or not thumbs:
                print(f"[Temple Cloud] Skipping {ep_name}: visual assets incomplete on Drive (stills={stills}, thumbs={len(thumbs)}).", flush=True)
                continue

            needed_chars = compute_needed_chars(ep_dir)
            max_rem = max((s["remaining_chars"] for s in check_elevenlabs_quotas()), default=0)
            if needed_chars > 0 and max_rem < needed_chars + args.min_buffer_chars:
                print(
                    f"[Temple Cloud Quota Gate] Max single-account ElevenLabs chars ({max_rem}) < needed ({needed_chars} + {args.min_buffer_chars}); stopping cleanly.",
                    flush=True,
                )
                break

            manifest_path = next(p for p in sorted(ep_dir.glob("*manifest*.json")) if "stickman" not in p.name)
            meta_path = ep_dir / f"{ep_name}_v4_youtube_metadata.json"
            thumb_path = thumbs[0]

            # Step A: ElevenLabs eleven_v4 @ 0.91x + 4-stem mix
            run_cmd(
                [
                    sys.executable,
                    str(TEMPLE_TOOLS_DIR / "build_temple_v4_package.py"),
                    "--ep-dir", str(ep_dir),
                    "--manifest", str(manifest_path),
                    "--skip-assets",
                ],
                f"Ep{ep_num:02d} Build V4 Audio & Stickman Package",
                env=child_env,
            )
            # Cache newly synthesized beat MP3s back to Drive
            run_cmd(
                [
                    "rclone", "copy",
                    str(ep_dir / "beat_audio_shishyanpro_v4_clean"),
                    f"{DRIVE_QUEUE_ROOT}/{ep_name}/beat_audio_shishyanpro_v4_clean",
                ],
                f"Ep{ep_num:02d} Sync Beat MP3 Cache to Drive",
                check=False,
            )

            # Step B: Refresh Multi-Act Chapters in Metadata
            run_cmd(
                [
                    sys.executable,
                    str(TEMPLE_TOOLS_DIR / "generate_temple_youtube_metadata.py"),
                    "--min-ep", str(ep_num),
                    "--max-ep", str(ep_num),
                ],
                f"Ep{ep_num:02d} Refresh Metadata Chapters",
                env=child_env,
            )

            # Step C: Check if Master MP4 already exists on Drive, else render on Colab GPU + Logo Intro
            drive_folder = make_drive_ep_folder_name(ep_num, ep_name)
            out_name = f"GuruKulaDesam_{drive_folder}_V4_Master.mp4"
            local_mp4 = ep_dir / out_name
            r_existing = subprocess.run(
                ["rclone", "copyto", f"{DRIVE_EPISODES_ROOT}/{drive_folder}/{out_name}", str(local_mp4)],
                capture_output=True,
                text=True,
            )
            if not (r_existing.returncode == 0 and local_mp4.exists() and local_mp4.stat().st_size > 10_000_000):
                job_spec = f"{ep_dir}:{out_name}"
                try:
                    run_cmd(
                        [sys.executable, str(TEMPLE_TOOLS_DIR / "render_temple_v4_colab.py"), "--stage", "proof", "--job", job_spec],
                        f"Ep{ep_num:02d} Colab Proof",
                        env=child_env,
                    )
                    run_cmd(
                        [sys.executable, str(TEMPLE_TOOLS_DIR / "render_temple_v4_colab.py"), "--stage", "render", "--job", job_spec],
                        f"Ep{ep_num:02d} Colab Render + Logo Intro",
                        env=child_env,
                    )
                except Exception as colab_exc:
                    print(
                        f"[Temple Cloud Fallback] Colab GPU unavailable ({colab_exc}); falling back to runner CPU libx264 rendering for Ep{ep_num:02d}...",
                        flush=True,
                    )
                    from gkd_logo_intro import prepend_random_logo_intro
                    work_v4 = ep_dir / "work_stickman_v4"
                    stage_cpu = Path(f"/tmp/ep{ep_num:02d}_temple_cpu_work")
                    shutil.rmtree(stage_cpu, ignore_errors=True)
                    stage_cpu.mkdir(parents=True)
                    try:
                        shutil.copy2(work_v4 / "manifest_stickman_v4.json", stage_cpu / "manifest_stickman_v4.json")
                        shutil.copy2(work_v4 / "spectrum_30fps.bin", stage_cpu / "spectrum_30fps.bin")
                        shutil.copy2(work_v4 / "me_flow_circle_badge.png", stage_cpu / "me_flow_circle_badge.png")
                        flac = work_v4 / "master_shishyanpro_v4_full.flac"
                        shutil.copy2(
                            flac if flac.exists() else (work_v4 / "master_shishyanpro_v4_full.wav"),
                            stage_cpu / (flac.name if flac.exists() else "master_shishyanpro_v4_full.wav"),
                        )
                        shutil.copytree(ep_dir / "assets", stage_cpu / "assets")
                        shutil.copytree(ep_dir / "fonts", stage_cpu / "fonts")
                        shutil.copy2(ep_dir / "GuruKulaDesam.png", stage_cpu / "GuruKulaDesam.png")
                        workers = max(3, os.cpu_count() or 4)
                        run_cmd(
                            [
                                sys.executable,
                                "-u",
                                str(TOOLS_DIR / "remote_temple_v4_worker.py"),
                                "--work-dir", str(stage_cpu),
                                "--out-mp4", str(local_mp4),
                                "--workers", str(workers),
                            ],
                            f"Ep{ep_num:02d} Runner CPU Fallback Render",
                            env=child_env,
                        )
                        assert local_mp4.exists() and local_mp4.stat().st_size > 10_000_000, f"CPU fallback output invalid: {local_mp4}"
                        prepend_random_logo_intro(local_mp4)
                    finally:
                        shutil.rmtree(stage_cpu, ignore_errors=True)
                run_cmd(
                    ["rclone", "copy", str(local_mp4), f"{DRIVE_EPISODES_ROOT}/{drive_folder}/"],
                    f"Ep{ep_num:02d} Upload Master MP4 to Drive",
                )

            # Step D: Schedule 16:9 தல வரலாறு on @guru-kula-desam (enforces <= 2/day @ 07:00 & 19:30 IST + Zero-Duplicate title check)
            pub_cmd = [
                sys.executable,
                str(TEMPLE_TOOLS_DIR / "publish_gkd_temple_episode.py"),
                "--video", str(local_mp4),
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
                res = run_cmd([*pub_cmd, "--publish-at", slot_utc], f"Ep{ep_num:02d} Publish (slot {slot_utc})", env=child_env, check=False)
                if res.returncode != 0:
                    run_cmd(pub_cmd, f"Ep{ep_num:02d} Publish (auto-slot)", env=child_env)
            else:
                run_cmd(pub_cmd, f"Ep{ep_num:02d} Publish (auto-slot)", env=child_env)

            # Immediately flush published receipt to Drive so neither local nor cloud can ever duplicate!
            for pub_p in ep_dir.glob("*_youtube_metadata.published.json"):
                run_cmd(
                    ["rclone", "copyto", str(pub_p), f"{DRIVE_QUEUE_ROOT}/{ep_name}/{pub_p.name}"],
                    f"Ep{ep_num:02d} Sync Published Receipt to Drive",
                )

            # Free runner /tmp disk before next episode
            local_mp4.unlink(missing_ok=True)
            shutil.rmtree(ep_dir / "work_stickman_v4", ignore_errors=True)
            processed += 1

        # Copy updated queue into repo path if changed
        if work_queue_path.exists():
            repo_queue_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(work_queue_path, repo_queue_path)
            subprocess.run(["rclone", "copyto", str(work_queue_path), f"{DRIVE_QUEUE_ROOT}/gkd_4i_shorts_and_lunar_queue.json"], check=False)

        print(f"\n[Temple Cloud Summary] Completed processed={processed} தல வரலாறு episode(s).", flush=True)


if __name__ == "__main__":
    main()

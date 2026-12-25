#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
7-Account Parallel Colab Render & Voiceover Pipeline for Regional Sister Channels
=================================================================================
- Priority order: Telugu (`@gurukuladesham`, Ep040..Ep108) FIRST, then Hindi (`@gurukuladesh`, Ep038..Ep108).
- Producer thread synthesizes ElevenLabs `GuruKulaDesam` (`eleven_v4`) + original Tamil
  *கடவுளை கடலுள்* `Outro.wav` + zero-black-ring watermark (`build_regional_temple_v4_package.py`),
  stopping cleanly if ElevenLabs quota drops below reserve (never uses synthetic TTS).
- 7 isolated Colab worker threads (`sashanaga`, `shishyan`, `influenzian`, `karmicgenie`,
  `lotusnaga`, `nagaraj957`, `gurukuladesam`) pull 2 voiced episodes per batch, render on Colab,
  weave the clean zero-black-ring v3 localized logo intro, sync to Google Drive via `rclone copy`,
  and release ONLY their own Colab session (strictly preserving pre-existing sessions).
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

PY = "/home/shishyan/GuruKulaDesam_Local/.venv/bin/python"
BUILDER = "/home/shishyan/GitHub/Shishyan/GuruKulaDesam/tools/build_regional_temple_v4_package.py"
RENDERER = "/home/shishyan/GitHub/Shishyan/GuruKulaDesam/tools/render_regional_temple_v4_colab.py"
QUEUE_PATH = Path("/home/shishyan/GitHub/Shishyan/GuruKulaDesam/data/regional_channels/regional_episodes_queue.json")
ACCOUNTS_DIR = Path.home() / ".config/colab-cli/accounts"
POOL_ROOT = Path("/home/shishyan/GuruKulaDesam_Local/_colab_regional_pool")
BRAND_DIR = Path("/home/shishyan/GitHub/Shishyan/GuruKulaDesam/data/brand/regional_logos")

# Ordered by 0-active GPU priority first, then Paid secondary slots
POOL_ACCOUNTS = [
    ("shishyan",      True),
    ("gurukuladesam", True),
    ("influenzian",   False),
    ("karmicgenie",   False),
    ("lotusnaga",     False),
    ("sashanaga",     True),
    ("nagaraj957",    True),
]


def is_rendered(rec: dict) -> bool:
    mp4 = Path(rec["ep_dir"]) / rec["master_mp4_name"]
    return mp4.exists() and mp4.stat().st_size > 20_000_000


def is_voiced(rec: dict) -> bool:
    ep_dir = Path(rec["ep_dir"])
    return (
        (ep_dir / "work_stickman_v4" / "master_shishyanpro_v4_full.wav").exists()
        and (ep_dir / "work_stickman_v4" / "manifest_stickman_v4.json").exists()
    )


def ensure_clean_watermark(rec: dict) -> None:
    ep_dir = Path(rec["ep_dir"])
    src = BRAND_DIR / ("GurukulaDesham_Telugu.png" if rec["language_code"] == "te" else "GurukulaDesh_Hindi.png")
    if src.exists():
        shutil.copy2(src, ep_dir / "GuruKulaDesam.png")


def sync_episode_to_drive(rec: dict) -> None:
    ep_dir = Path(rec["ep_dir"])
    for f_up in (
        ep_dir / rec["master_mp4_name"],
        ep_dir / rec["thumb_jpg_name"],
        Path(rec["meta_path"]),
        Path(rec["manifest_path"]),
    ):
        if f_up.exists():
            subprocess.run(["rclone", "copy", str(f_up), rec["drive_folder"]], check=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["both", "te", "hi"], default="both")
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--max-episodes", type=int, default=200)
    ap.add_argument("--render-only", action="store_true", help="Only render already-voiced episodes (0 ElevenLabs TTS calls)")
    args = ap.parse_args()

    q_data = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
    all_eps = q_data if isinstance(q_data, list) else q_data.get("episodes", [])

    # Telugu FIRST, then Hindi — strictly unrendered episodes with images ready
    langs = ["te", "hi"] if args.lang == "both" else [args.lang]
    ordered_todo: list[dict] = []
    for lg in langs:
        for e in all_eps:
            if e.get("language_code") != lg:
                continue
            if is_rendered(e):
                continue
            assets_dir = Path(e["ep_dir"]) / "assets"
            n_imgs = len(list(assets_dir.glob("B*.jpg"))) if assets_dir.exists() else 0
            if n_imgs < 19:
                continue
            ordered_todo.append(e)

    ordered_todo = ordered_todo[: args.max_episodes]
    already_voiced = [e for e in ordered_todo if is_voiced(e)]
    need_voicing = [] if args.render_only else [e for e in ordered_todo if not is_voiced(e)]
    if args.render_only:
        ordered_todo = already_voiced

    print(
        f"[7-Acct Pool] Total unrendered={len(ordered_todo)} "
        f"(already_voiced={len(already_voiced)}, need_voicing={len(need_voicing)})",
        flush=True,
    )
    if not ordered_todo:
        print("[7-Acct Pool] Nothing to do!", flush=True)
        return

    render_q: queue.PriorityQueue[tuple[int, int, dict]] = queue.PriorityQueue()
    seq_counter = 0
    seq_lock = threading.Lock()
    attempts: dict[str, int] = {}
    stats = {"voiced_ok": 0, "voiced_fail": 0, "rendered_ok": 0, "rendered_fail": 0}
    stats_lock = threading.Lock()
    producer_done = threading.Event()

    def enqueue_for_render(rec: dict, priority_rank: int) -> None:
        nonlocal seq_counter
        with seq_lock:
            seq_counter += 1
            s = seq_counter
        render_q.put((priority_rank, s, rec))

    # Pre-seed already voiced episodes (Telugu priority 0, Hindi priority 10)
    for idx, rec in enumerate(already_voiced):
        prio = (0 if rec["language_code"] == "te" else 1000) + idx
        enqueue_for_render(rec, prio)

    # Producer thread: synthesizes voiceovers in strict Telugu-first order, feeding Colab workers live
    def voice_producer() -> None:
        try:
            for idx, rec in enumerate(need_voicing, 1):
                eid = rec["episode_id"]
                ep_dir = Path(rec["ep_dir"])
                ensure_clean_watermark(rec)
                print(f"[VOICE {idx}/{len(need_voicing)}] Building V4 package for {eid}...", flush=True)
                v_log = POOL_ROOT / "voice_logs" / f"{eid}.log"
                v_log.parent.mkdir(parents=True, exist_ok=True)
                with v_log.open("w", encoding="utf-8") as lf:
                    rc = subprocess.run(
                        [
                            PY, "-u", BUILDER,
                            "--ep-dir", str(ep_dir),
                            "--manifest", str(rec["manifest_path"]),
                            "--skip-assets",
                        ],
                        stdout=lf,
                        stderr=subprocess.STDOUT,
                    ).returncode
                if rc == 0 and is_voiced(rec):
                    with stats_lock:
                        stats["voiced_ok"] += 1
                    prio = (10 if rec["language_code"] == "te" else 2000) + idx
                    enqueue_for_render(rec, prio)
                    print(f"[VOICE OK] {eid} -> queued for 7-account Colab render (qsize={render_q.qsize()})", flush=True)
                else:
                    with stats_lock:
                        stats["voiced_fail"] += 1
                    tail = v_log.read_text(encoding="utf-8", errors="ignore")[-400:]
                    print(f"[VOICE FAIL] {eid} rc={rc}: {tail.strip()}", flush=True)
                    if "Could not find an ElevenLabs API key" in tail or "quota" in tail.lower():
                        print("[VOICE STOP] ElevenLabs quota exhausted; stopping producer cleanly (workers will finish voiced queue).", flush=True)
                        break
        finally:
            producer_done.set()
            print(f"[PRODUCER DONE] voiced_ok={stats['voiced_ok']} voiced_fail={stats['voiced_fail']}", flush=True)

    def colab_worker(acct: str, is_paid: bool) -> None:
        adc = ACCOUNTS_DIR / f"{acct}_adc.json"
        if not adc.exists():
            print(f"[WORKER {acct}] Missing ADC {adc}; skipping.", flush=True)
            return
        batch_num = 0
        consecutive_fails = 0
        while True:
            batch: list[tuple[int, dict]] = []
            while len(batch) < args.batch_size:
                try:
                    prio, _, rec = render_q.get(timeout=8.0)
                    if is_rendered(rec):
                        render_q.task_done()
                        continue
                    batch.append((prio, rec))
                except queue.Empty:
                    if batch:
                        break
                    if producer_done.is_set() and render_q.empty():
                        print(f"[WORKER {acct}] Queue drained & producer done; exiting.", flush=True)
                        return
                    continue

            if not batch:
                continue

            batch_num += 1
            shard_tag = f"b{batch_num:03d}"
            cfg = ACCOUNTS_DIR / f"{acct}_pool_{shard_tag}_sessions.json"
            base_cfg = ACCOUNTS_DIR / f"{acct}_sessions.json"
            if base_cfg.exists():
                shutil.copy2(base_cfg, cfg)
            state_dir = POOL_ROOT / f"pool_{acct}" / shard_tag
            state_dir.mkdir(parents=True, exist_ok=True)
            log_path = state_dir / "render.log"

            env = os.environ.copy()
            env["GOOGLE_APPLICATION_CREDENTIALS"] = str(adc)
            env["COLAB_CLI_AUTH"] = "adc"
            env["COLAB_CLI_CONFIG"] = str(cfg)
            env["GKD_COLAB_STATE_DIR"] = str(state_dir)

            job_flags: list[str] = []
            eids = []
            for _, rec in batch:
                ensure_clean_watermark(rec)
                job_flags.extend(["--job", f"{rec['ep_dir']}:{rec['master_mp4_name']}"])
                eids.append(rec["episode_id"])

            print(f"[WORKER {acct} #{batch_num}] Launching {len(batch)} eps: {eids} (log={log_path})", flush=True)
            ok = False
            with log_path.open("w", encoding="utf-8") as lf:
                rc1 = subprocess.run(
                    [PY, "-u", RENDERER, "--stage", "proof", *job_flags],
                    env=env, stdout=lf, stderr=subprocess.STDOUT,
                ).returncode
                if rc1 == 0:
                    rc2 = subprocess.run(
                        [PY, "-u", RENDERER, "--stage", "render", "--workers", "10", *job_flags],
                        env=env, stdout=lf, stderr=subprocess.STDOUT,
                    ).returncode
                    ok = (rc2 == 0)

            # Check each episode individually (partial batch success is preserved!)
            any_ok = False
            for prio, rec in batch:
                eid = rec["episode_id"]
                if is_rendered(rec):
                    any_ok = True
                    sync_episode_to_drive(rec)
                    with stats_lock:
                        stats["rendered_ok"] += 1
                    print(f"[RENDER+DRIVE OK | {acct}] {eid} (total_ok={stats['rendered_ok']})", flush=True)
                else:
                    attempts[eid] = attempts.get(eid, 0) + 1
                    if attempts[eid] < 3:
                        print(f"[REQUEUE | {acct}] {eid} (attempt {attempts[eid]}/3)", flush=True)
                        enqueue_for_render(rec, prio)
                    else:
                        with stats_lock:
                            stats["rendered_fail"] += 1
                        print(f"[RENDER GAVE UP | {acct}] {eid} after 3 attempts (see {log_path})", flush=True)
                render_q.task_done()

            # Cleanup temp session config
            cfg.unlink(missing_ok=True)

            if any_ok or ok:
                consecutive_fails = 0
            else:
                consecutive_fails += 1
                cool = 180 if is_paid else 900
                print(f"[WORKER {acct}] Batch failed ({consecutive_fails}x); cooling {cool}s before next claim...", flush=True)
                time.sleep(cool)

    prod_t = threading.Thread(target=voice_producer, name="voice_producer", daemon=False)
    prod_t.start()

    # Stagger worker starts by 6s so they don't stampede Colab assign simultaneously
    workers: list[threading.Thread] = []
    for acct, is_paid in POOL_ACCOUNTS:
        t = threading.Thread(target=colab_worker, args=(acct, is_paid), name=f"colab_{acct}", daemon=False)
        t.start()
        workers.append(t)
        time.sleep(6)

    prod_t.join()
    for t in workers:
        t.join()

    print(
        f"\n[7-ACCOUNT PARALLEL POOL COMPLETE!] "
        f"voiced_ok={stats['voiced_ok']} voiced_fail={stats['voiced_fail']} "
        f"rendered_ok={stats['rendered_ok']} rendered_fail={stats['rendered_fail']}",
        flush=True,
    )


if __name__ == "__main__":
    main()

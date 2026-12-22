#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Colab GPU Orchestrator for Regional Localized V4 Episodes (`render_regional_temple_v4_colab.py`)
================================================================================================
Provisions ONE isolated Colab GPU session (`l4 -> t4 --high-mem -> t4`, strictly preserving all
pre-existing sessions), installs Devanagari + Telugu + Tamil + Indic fonts + `libraqm0`, verifies
HarfBuzz/Raqm ligature shaping + proof stills, renders both Hindi (`@gurukuladesh`) and Telugu
(`@gurukuladesham`) 1080p30 NVENC masters, downloads via MD5-verified chunks, weaves the `<= 3.0s`
muted (`-an`) random Guru Kula Desam logo intro crossfade (`gkd_logo_intro.py`), and immediately
releases ONLY the newly created Colab session.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

LOCAL_ROOT = Path("/home/shishyan/GuruKulaDesam_Local")
TOOLS_DIR = Path("/home/shishyan/GitHub/GuruKulaDesam/tools")
for p in (str(TOOLS_DIR), str(LOCAL_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from gkd_logo_intro import prepend_random_logo_intro  # noqa: E402
from render_temple_v4_colab import (  # noqa: E402
    COLAB_BIN,
    SESSION_FILE,
    assert_not_protected,
    build_ep_bundle,
    download_file_safely,
    download_large_chunked,
    parse_jobs,
    provision_safe_new_session,
    run_local,
    upload_archive_safely,
)

BASE_WORKER_SRC = TOOLS_DIR / "remote_temple_v4_worker.py"
REGIONAL_WORKER_SRC = TOOLS_DIR / "remote_regional_temple_v4_worker.py"

REMOTE_INDIC_FONT_AND_DEPS_SCRIPT = r"""
import os, select, subprocess, sys, time

def stream_run(cmd, label):
    print(f"--> {label}", flush=True)
    proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    t0 = time.time()
    tail = []
    while True:
        ready, _, _ = select.select([proc.stdout], [], [], 8.0)
        if ready:
            ln = proc.stdout.readline()
            if ln:
                tail.append(ln.rstrip())
                if len(tail) > 25:
                    tail.pop(0)
                print(ln, end="", flush=True)
            elif proc.poll() is not None:
                break
        else:
            if proc.poll() is not None:
                break
            print(f"[setup heartbeat {int(time.time() - t0)}s] {label}...", flush=True)
    rc = proc.wait()
    if rc != 0:
        print(f"FATAL: {label} failed exit={rc}\n" + "\n".join(tail[-10:]), flush=True)
        sys.exit(rc)

print("=== [1/3] Installing Devanagari + Telugu + Tamil + Indic + Latin fonts (dedicated apt-get call) ===", flush=True)
stream_run("apt-get update -qq || (rm -f /etc/apt/sources.list.d/*deadsnakes* /etc/apt/sources.list.d/*r2u* && apt-get update -qq) || true", "apt-get update")
stream_run(
    "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends fonts-noto-core fonts-deva fonts-telu fonts-taml fonts-indic fonts-noto-hinted fontconfig",
    "install Devanagari/Telugu/Tamil/Indic fonts",
)
stream_run("fc-cache -f", "fc-cache rebuild")

print("=== [2/3] Installing FFmpeg + raqm/Pillow dependencies ===", flush=True)
stream_run(
    "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends ffmpeg libraqm0",
    "install ffmpeg + libraqm0",
)
pkg_chk = subprocess.run("python3 -c 'import cv2, numpy, PIL'", shell=True)
if pkg_chk.returncode != 0:
    stream_run("pip install -q pillow numpy opencv-python-headless", "pip install pillow/numpy/cv2")

print("=== [3/3] HARD FONT & RAQM CHECK (HI / TE / TA) ===", flush=True)
from PIL import features
print("Pillow raqm support:", features.check("raqm"), flush=True)
for lang_tag, must_sub in (("hi", "Devanagari"), ("te", "Telugu"), ("ta", "Tamil")):
    fl = subprocess.check_output(f"fc-list :lang={lang_tag} family", shell=True, text=True).strip()
    print(f"Fontconfig lang={lang_tag}:", fl.splitlines()[:3], flush=True)
    if not fl:
        print(f"FATAL: no {must_sub} font visible to fontconfig.")
        sys.exit(1)
nv = subprocess.run("ffmpeg -hide_banner -encoders | grep nvenc || true", shell=True, capture_output=True, text=True).stdout.strip()
print("NVENC:", nv or "<cpu>", flush=True)
print("ENV_SETUP_OK", flush=True)
"""


def stage_proof(jobs: list[tuple[Path, str, str]], session_id: str | None = None) -> None:
    if session_id:
        assert_not_protected(session_id)
    else:
        for wait_attempt in range(1, 41):
            try:
                session_id = provision_safe_new_session()
                break
            except Exception as prov_exc:
                if wait_attempt >= 40:
                    raise
                print(
                    f"[Colab Queue {wait_attempt}/40] Waiting 180s for a free Colab GPU slot "
                    f"(preserving active sessions): {str(prov_exc)[:160]}",
                    flush=True,
                )
                time.sleep(180)
    SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    SESSION_FILE.write_text(session_id, encoding="utf-8")
    try:
        setup_py = f"/tmp/regional_v4_setup_{os.getpid()}.py"
        Path(setup_py).write_text(REMOTE_INDIC_FONT_AND_DEPS_SCRIPT, encoding="utf-8")
        run_local(f"{COLAB_BIN} exec -s {session_id} -f '{setup_py}' --timeout 420", retries=3, timeout_s=450)
        run_local(f"{COLAB_BIN} upload -s {session_id} '{BASE_WORKER_SRC}' /content/remote_temple_v4_worker.py", retries=3, timeout_s=90)
        run_local(f"{COLAB_BIN} upload -s {session_id} '{REGIONAL_WORKER_SRC}' /content/remote_regional_temple_v4_worker.py", retries=3, timeout_s=90)
        time.sleep(3)

        for ep_dir, _, slug in jobs:
            bundle = build_ep_bundle(ep_dir, slug)
            upload_archive_safely(session_id, bundle, f"/content/{slug}_bundle.tar.gz", slug)

            remote_work = f"/content/{slug}_work"
            remote_proof_dir = f"/content/{slug}_proofs"
            proof_py = f"""
import os, select, subprocess, sys, time
os.makedirs("{remote_work}", exist_ok=True)
subprocess.run("tar -xzf /content/{slug}_bundle.tar.gz -C {remote_work}", shell=True, check=True)
os.remove("/content/{slug}_bundle.tar.gz")
proc = subprocess.Popen(
    "python3 -u /content/remote_regional_temple_v4_worker.py --work-dir {remote_work} --out-mp4 /content/dummy.mp4 --proof-dir {remote_proof_dir} --proof-only",
    shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
)
t0 = time.time()
while True:
    ready, _, _ = select.select([proc.stdout], [], [], 8.0)
    if ready:
        line = proc.stdout.readline()
        if line:
            print(line, end="", flush=True)
        elif proc.poll() is not None:
            break
    else:
        if proc.poll() is not None:
            break
        print(f"[heartbeat {{int(time.time()-t0)}}s] {slug} proofs running...", flush=True)
rc = proc.wait()
assert rc == 0, f"Proof worker failed exit={{rc}}"
print("EP_PROOF_OK:{slug}", flush=True)
"""
            pp = Path(f"/tmp/{slug}_proof.py")
            pp.write_text(proof_py, encoding="utf-8")
            run_local(f"{COLAB_BIN} exec -s {session_id} -f '{pp}' --timeout 600", retries=3, timeout_s=620)

            manifest = json.loads((ep_dir / "work_stickman_v4" / "manifest_stickman_v4.json").read_text(encoding="utf-8"))
            closing_id = manifest.get("closing_beat_id", "B20")
            local_proofs = ep_dir / "work_stickman_v4" / "proofs"
            for fname in (
                "proof_v4_INTRO.png",
                "proof_v4_B01_padmasana.png",
                "proof_v4_INT01_bridge.png",
                f"proof_v4_{closing_id}_thanks.png",
                "proof_v4_OUTRO_inst.png",
            ):
                download_file_safely(session_id, f"{remote_proof_dir}/{fname}", local_proofs / fname, timeout_s=120)
            print(f"[PROOF READY] {slug} -> {local_proofs}", flush=True)
        print(f"\n[ALL PROOFS READY] Active Colab Session ID: {session_id}", flush=True)
    except Exception:
        print(f"[Cleanup] Proof stage failed; stopping ONLY session {session_id}...", flush=True)
        run_local(f"{COLAB_BIN} stop -s {session_id}", check=False, timeout_s=60)
        SESSION_FILE.unlink(missing_ok=True)
        raise


def stage_render(jobs: list[tuple[Path, str, str]], session_id: str, workers: int) -> None:
    assert_not_protected(session_id)
    try:
        run_local(f"{COLAB_BIN} upload -s {session_id} '{BASE_WORKER_SRC}' /content/remote_temple_v4_worker.py", retries=3, timeout_s=90)
        run_local(f"{COLAB_BIN} upload -s {session_id} '{REGIONAL_WORKER_SRC}' /content/remote_regional_temple_v4_worker.py", retries=3, timeout_s=90)
        time.sleep(3)
        for ep_dir, out_name, slug in jobs:
            remote_work = f"/content/{slug}_work"
            remote_out = f"/content/{out_name}"
            local_out = ep_dir / out_name
            launch_py = f"""
import os, subprocess
for f in ("/content/{slug}_render.log", "{remote_out}"):
    if os.path.exists(f): os.remove(f)
subprocess.run(
    "nohup python3 /content/remote_regional_temple_v4_worker.py --work-dir {remote_work} --out-mp4 {remote_out} --workers {workers} > /content/{slug}_render.log 2>&1 &",
    shell=True, check=True,
)
print("LAUNCHED_RENDER:{slug}")
"""
            lp = Path(f"/tmp/{slug}_launch.py")
            lp.write_text(launch_py, encoding="utf-8")
            run_local(f"{COLAB_BIN} exec -s {session_id} -f '{lp}' --timeout 45", retries=3, timeout_s=60)

            poll_py = f"""
import os, subprocess, sys
target = "{remote_out}"
ps = subprocess.check_output("ps aux | grep 'remote_regional_temple_v4_worker.py --work-dir {remote_work}' | grep -v grep || true", shell=True, text=True)
tail = subprocess.check_output("tail -n 10 /content/{slug}_render.log 2>/dev/null || true", shell=True, text=True)
if not ps.strip():
    if os.path.exists(target) and os.path.getsize(target) > 10_000_000 and "SUCCESS:" in tail:
        print(f"STATUS:DONE:{{os.path.getsize(target)}}")
        sys.exit(0)
    print(f"STATUS:DEAD:\\n{{tail}}")
    sys.exit(2)
print(f"STATUS:BUSY:\\n{{tail}}")
"""
            pp = Path(f"/tmp/{slug}_poll.py")
            pp.write_text(poll_py, encoding="utf-8")
            t0 = time.time()
            print(f"[Colab] Monitoring {slug} render on session {session_id}...", flush=True)
            while True:
                time.sleep(18)
                elapsed = int(time.time() - t0)
                res = run_local(f"{COLAB_BIN} exec -s {session_id} -f '{pp}' --timeout 40", check=False, retries=1, timeout_s=50)
                txt = res.stdout or ""
                if "STATUS:DONE:" in txt:
                    print(f"[{elapsed}s] {slug} render complete!", flush=True)
                    break
                if "STATUS:DEAD:" in txt:
                    raise RuntimeError(f"Colab render failed for {slug}:\n{txt}")

            # Remove any older logo intro sidecar before overwriting local_out so prepend_random_logo_intro runs fresh
            local_out.with_suffix(local_out.suffix + ".gkd_logo_intro.json").unlink(missing_ok=True)
            download_large_chunked(session_id, remote_out, local_out, slug, chunk_mb=40)
            ep_v4_manifest = json.loads((ep_dir / "work_stickman_v4" / "manifest_stickman_v4.json").read_text(encoding="utf-8"))
            lang_sub = "Hindi" if ep_v4_manifest.get("language_code") == "hi" else ("Telugu" if ep_v4_manifest.get("language_code") == "te" else "")
            env_logo_root = os.environ.get("GKD_LOGO_VIDEOS_DIR")
            cand_dirs = [
                Path(env_logo_root) / lang_sub if (env_logo_root and lang_sub) else None,
                Path(ep_v4_manifest["logo_videos_dir"]) if ep_v4_manifest.get("logo_videos_dir") else None,
                Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos") / lang_sub if lang_sub else None,
            ]
            chosen_logo_mp4 = None
            for custom_logo_dir in cand_dirs:
                if custom_logo_dir and custom_logo_dir.is_dir():
                    cand_mp4s = sorted(p for p in custom_logo_dir.glob("*.mp4") if p.is_file() and p.stat().st_size > 200_000)
                    if cand_mp4s:
                        import random
                        chosen_logo_mp4 = random.SystemRandom().choice(cand_mp4s)
                        print(f"🎬 [Regional Logo Intro] Selected clean localized logo video: {chosen_logo_mp4}", flush=True)
                        break
            prepend_random_logo_intro(local_out, logo_mp4=chosen_logo_mp4)
            rm_py = f"import shutil; shutil.rmtree('{remote_work}', ignore_errors=True)"
            rp = Path(f"/tmp/{slug}_rm.py")
            rp.write_text(rm_py, encoding="utf-8")
            run_local(f"{COLAB_BIN} exec -s {session_id} -f '{rp}' --timeout 60", check=False, retries=1, timeout_s=70)
    finally:
        print(f"[Cleanup] Stopping ONLY our session {session_id}...", flush=True)
        run_local(f"{COLAB_BIN} stop -s {session_id}", check=False, retries=2, timeout_s=60)
        SESSION_FILE.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["proof", "render", "stop"])
    ap.add_argument("--job", action="append", required=False, default=[])
    ap.add_argument("--session-id", default=None)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    if args.stage == "stop":
        sid = args.session_id or (SESSION_FILE.read_text().strip() if SESSION_FILE.exists() else "")
        assert sid
        assert_not_protected(sid)
        run_local(f"{COLAB_BIN} stop -s {sid}", check=False, timeout_s=60)
        SESSION_FILE.unlink(missing_ok=True)
        return

    jobs = parse_jobs(args.job)
    assert jobs, "Provide at least one --job /path/to/ep_dir:OutName.mp4"
    if args.stage == "proof":
        stage_proof(jobs, args.session_id)
    elif args.stage == "render":
        sid = args.session_id or (SESSION_FILE.read_text().strip() if SESSION_FILE.exists() else "")
        assert sid, "Provide --session-id or run --stage proof first."
        stage_render(jobs, sid, args.workers)


if __name__ == "__main__":
    main()

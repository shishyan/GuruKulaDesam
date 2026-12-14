#!/usr/bin/env python3
"""
Step 3 (Multi-Episode Safe Colab GPU Orchestrator for Ep02+ V4 Masters):
Supports passing multiple `--job <ep_dir>:<master_mp4_name>` pairs so ONE Colab L4
session renders proofs and full 1080p30 NVENC masters cleanly, downloads via MD5-verified
40 MB chunks, and stops ONLY our newly provisioned session.
Strictly snapshots pre-existing Colab sessions (`chessv3`, `bloom1`, etc.) and NEVER touches them.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

_SELF_DIR = Path(__file__).resolve().parent
BASE_DIR = Path(os.environ.get("GKD_TEMPLE_WORK_ROOT") or (
    "/home/shishyan/GuruKulaDesam_Local" if Path("/home/shishyan/GuruKulaDesam_Local").exists() else str(_SELF_DIR)
))
_RAW_COLAB_BIN = os.environ.get("COLAB_CLI_BIN") or (
    "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
    if Path("/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab").exists()
    else (shutil.which("colab") or "colab")
)
_COLAB_AUTH = os.environ.get("COLAB_CLI_AUTH", "").strip()
COLAB_BIN = f"{_RAW_COLAB_BIN} --auth {_COLAB_AUTH}" if _COLAB_AUTH else _RAW_COLAB_BIN
for _p in (str(_SELF_DIR), str(_SELF_DIR.parent), str(BASE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from gkd_logo_intro import prepend_random_logo_intro
WORKER_SRC = next(
    (p for p in (_SELF_DIR / "remote_temple_v4_worker.py", _SELF_DIR.parent / "remote_temple_v4_worker.py", BASE_DIR / "remote_temple_v4_worker.py") if p.exists()),
    BASE_DIR / "remote_temple_v4_worker.py",
)
STATE_DIR = Path(os.environ.get("GKD_COLAB_STATE_DIR") or str(BASE_DIR / "_colab_temple_v4_state"))
SESSION_FILE = STATE_DIR / "active_session.txt"
PROTECTED_SESSIONS_FILE = STATE_DIR / "protected_sessions.json"

REMOTE_ERROR_MARKERS = (
    "Traceback (most recent call last)",
    "CalledProcessError",
    "AssertionError",
    "FATAL:",
    "RuntimeError:",
)

REMOTE_FONT_AND_DEPS_SCRIPT = r"""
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

print("=== [1/3] Installing Tamil + Indic + Latin fonts (dedicated apt-get call) ===", flush=True)
stream_run("apt-get update -qq || (rm -f /etc/apt/sources.list.d/*deadsnakes* /etc/apt/sources.list.d/*r2u* && apt-get update -qq) || true", "apt-get update")
stream_run(
    "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends fonts-noto-core fonts-taml fonts-indic fonts-deva fonts-noto-hinted fontconfig",
    "install Tamil/Indic/Latin fonts",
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

print("=== [3/3] HARD FONT & RAQM CHECK ===", flush=True)
from PIL import features
print("Pillow raqm support:", features.check("raqm"), flush=True)
fl = subprocess.check_output("fc-list :lang=ta family", shell=True, text=True).strip()
if "Tamil" not in fl:
    print("FATAL: no Tamil font visible to fontconfig.")
    sys.exit(1)
lat_match = subprocess.check_output("fc-match -f '%{file}\n' 'Noto Sans:bold'", shell=True, text=True).strip()
if not lat_match or not os.path.exists(lat_match):
    print("FATAL: no Latin Bold font available.")
    sys.exit(1)
nv = subprocess.run("ffmpeg -hide_banner -encoders | grep nvenc || true", shell=True, capture_output=True, text=True).stdout.strip()
print("NVENC:", nv or "<cpu>", flush=True)
print("ENV_SETUP_OK", flush=True)
"""


def run_local(cmd: str, check: bool = True, retries: int = 3, timeout_s: int | None = 180) -> subprocess.CompletedProcess:
    actual_cmd = f"timeout -k 5 {timeout_s} bash -c {shlex.quote(cmd)}" if timeout_s else cmd
    print(f"[Local] {cmd}", flush=True)
    for attempt in range(1, retries + 1):
        proc = subprocess.Popen(actual_cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        captured = []
        for line in iter(proc.stdout.readline, ""):
            sys.stdout.write(line)
            sys.stdout.flush()
            captured.append(line)
        proc.wait()
        out_txt = "".join(captured)
        if proc.returncode == 0:
            if check and " exec " in cmd and any(m in out_txt for m in REMOTE_ERROR_MARKERS):
                raise RuntimeError(f"Remote Colab step reported error: {cmd}")
            return subprocess.CompletedProcess(actual_cmd, proc.returncode, out_txt, "")
        if attempt < retries:
            print(f"[Retry {attempt}/{retries}] Failed (exit {proc.returncode}), sleeping 5s...", flush=True)
            time.sleep(5)
        elif check:
            raise RuntimeError(f"Command failed (exit {proc.returncode}): {actual_cmd}")
        else:
            return subprocess.CompletedProcess(actual_cmd, proc.returncode, out_txt, "")
    raise RuntimeError("Unreachable")


def list_active_sessions() -> set[str]:
    out = subprocess.check_output(f"{COLAB_BIN} sessions", shell=True, text=True)
    ids: set[str] = set()
    for line in out.splitlines():
        m = re.match(r"^\s*\[([A-Za-z0-9_-]+)\]", line)
        if m:
            ids.add(m.group(1))
        else:
            parts = line.strip().split()
            if parts and len(parts[0]) >= 5 and parts[0].replace("-", "").isalnum():
                ids.add(parts[0])
    return ids


def provision_safe_new_session() -> str:
    existing = list_active_sessions()
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    PROTECTED_SESSIONS_FILE.write_text(json.dumps(sorted(existing), indent=2), encoding="utf-8")
    print(f"[Colab] Pre-existing sessions saved (DO NOT TOUCH): {sorted(existing) or '<none>'}", flush=True)

    env = os.environ.copy()
    env["COLAB_CLI_ASSIGN_RETRIES"] = "1"
    env["COLAB_CLI_RETRY_BACKOFF"] = "5"

    gpu_candidates = (
        f"{COLAB_BIN} new --gpu l4",
        f"{COLAB_BIN} new --gpu t4 --high-mem",
        f"{COLAB_BIN} new --gpu t4",
        f"{COLAB_BIN} new --gpu g4",
        f"{COLAB_BIN} new --gpu a100",
        f"{COLAB_BIN} new --high-mem",
    )

    ping_py = Path("/tmp/colab_ping.py")
    ping_py.write_text('print("PING_OK", flush=True)\n', encoding="utf-8")

    for pass_idx in range(1, 3):
        if pass_idx > 1:
            print("[Colab] Pass 1 exhausted; sleeping 20s before pass 2...", flush=True)
            time.sleep(20)
        for gpu_cmd in gpu_candidates:
            print(f"[Colab Pass {pass_idx}/2] Provisioning via: {gpu_cmd}", flush=True)
            res = subprocess.run(f"timeout -k 5 240 {gpu_cmd}", shell=True, capture_output=True, text=True, env=env)
            combined = (res.stdout or "") + "\n" + (res.stderr or "")
            if combined.strip():
                print(combined.strip(), flush=True)

            diff = list_active_sessions() - existing
            if not diff and res.returncode == 0:
                for m in re.finditer(r"\b([a-f0-9]{6})\b", combined):
                    if m.group(1) not in existing:
                        diff.add(m.group(1))
                        break

            for cand_sid in sorted(diff):
                assert cand_sid not in existing
                ping = subprocess.run(
                    f"timeout -k 5 75 {COLAB_BIN} exec -s {cand_sid} -f /tmp/colab_ping.py --timeout 60",
                    shell=True, capture_output=True, text=True,
                )
                p_out = (ping.stdout or "") + "\n" + (ping.stderr or "")
                if ping.returncode == 0 and "PING_OK" in p_out:
                    print(f"[Colab] Session {cand_sid} verified healthy (PING_OK)!", flush=True)
                    return cand_sid
                print(f"[Colab] Candidate session {cand_sid} unhealthy (rc={ping.returncode}); stopping ONLY {cand_sid}...", flush=True)
                subprocess.run(f"timeout -k 5 60 {COLAB_BIN} stop -s {cand_sid}", shell=True, check=False)

    raise RuntimeError("Failed to provision a brand-new Colab GPU session across all 5 GPU types in 2 passes.")


def assert_not_protected(session_id: str) -> None:
    protected = {"74420e", "chessv2", "chessv3", "bloom1", "a90cb1"}
    if PROTECTED_SESSIONS_FILE.exists():
        protected.update(json.loads(PROTECTED_SESSIONS_FILE.read_text(encoding="utf-8")))
    if session_id in protected:
        raise RuntimeError(f"SAFETY ABORT: Refusing to touch protected session {session_id}!")


def build_ep_bundle(ep_dir: Path, slug: str) -> Path:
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

    tar_path = Path(f"/tmp/{slug}_bundle.tar.gz")
    run_local(f"tar -C '{stage}' -czf '{tar_path}' .", timeout_s=180)
    print(f"[Bundle] {tar_path} ({tar_path.stat().st_size / (1024*1024):.2f} MB)", flush=True)
    return tar_path


def upload_archive_safely(session_id: str, local_file: Path, remote_file: str, tag: str, chunk_mb: int = 35) -> None:
    sz_mb = local_file.stat().st_size / (1024 * 1024)
    if sz_mb <= chunk_mb:
        run_local(f"{COLAB_BIN} upload -s {session_id} '{local_file}' '{remote_file}'", retries=3, timeout_s=180)
        time.sleep(3)
        return
    prefix = f"/tmp/{tag}_chunk_"
    for old in glob.glob(prefix + "*"):
        os.remove(old)
    run_local(f"split -b {chunk_mb}m -d -a 3 '{local_file}' {prefix}", timeout_s=60)
    parts = sorted(glob.glob(prefix + "*"))
    remote_parts = []
    for i, part in enumerate(parts):
        rp = f"/content/{tag}_chunk_{i:03d}"
        run_local(f"{COLAB_BIN} upload -s {session_id} '{part}' '{rp}'", retries=3, timeout_s=180)
        remote_parts.append(rp)
    time.sleep(3)  # Mandatory settle guard after colab upload before colab exec (avoids ZMQ Connection was lost)
    join_py = f"""
import os
os.makedirs(os.path.dirname("{remote_file}"), exist_ok=True)
with open("{remote_file}", "wb") as out:
    for rp in {remote_parts!r}:
        with open(rp, "rb") as f: out.write(f.read())
        os.remove(rp)
sz = os.path.getsize("{remote_file}")
assert sz == {local_file.stat().st_size}, f"Size mismatch {{sz}}"
print("Reassembled bytes:", sz)
"""
    jp = Path(f"/tmp/{tag}_join.py")
    jp.write_text(join_py, encoding="utf-8")
    run_local(f"{COLAB_BIN} exec -s {session_id} -f '{jp}' --timeout 300", retries=3, timeout_s=300)


def download_file_safely(session_id: str, remote_path: str, local_path: Path, timeout_s: int = 120) -> None:
    local_path.parent.mkdir(parents=True, exist_ok=True)
    run_local(f"{COLAB_BIN} download -s {session_id} '{remote_path}' '{local_path}'", retries=3, timeout_s=timeout_s)


def download_large_chunked(session_id: str, remote_path: str, local_path: Path, tag: str, chunk_mb: int = 40) -> None:
    split_py = f"""
import glob, hashlib, os, subprocess
src = "{remote_path}"
assert os.path.exists(src), f"Missing {{src}}"
sz = os.path.getsize(src)
h = hashlib.md5()
with open(src, "rb") as f:
    for blk in iter(lambda: f.read(1 << 20), b""): h.update(blk)
md5_hex = h.hexdigest()
for old in glob.glob("/content/{tag}_part_*"): os.remove(old)
subprocess.run(f"split -b {chunk_mb}m -d -a 3 '{{src}}' /content/{tag}_part_", shell=True, check=True)
parts = sorted(glob.glob("/content/{tag}_part_*"))
print(f"SPLIT_META:{{sz}}:{{md5_hex}}:{{','.join(parts)}}")
"""
    sp = Path(f"/tmp/{tag}_split.py")
    sp.write_text(split_py, encoding="utf-8")
    res = run_local(f"{COLAB_BIN} exec -s {session_id} -f '{sp}' --timeout 180", retries=3, timeout_s=180)
    meta_line = [ln for ln in res.stdout.splitlines() if "SPLIT_META:" in ln][-1]
    _, sz_str, expected_md5, parts_csv = meta_line.split(":", 3)
    expected_sz = int(sz_str)
    remote_parts = [p.strip() for p in parts_csv.split(",") if p.strip()]

    tmp_dir = Path(f"/tmp/{tag}_dl_parts")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)
    local_parts = []
    for i, rp in enumerate(remote_parts):
        lp = tmp_dir / f"part_{i:03d}"
        print(f"  -> Chunk {i+1}/{len(remote_parts)}: {rp}", flush=True)
        download_file_safely(session_id, rp, lp, timeout_s=120)
        local_parts.append(lp)

    local_path.parent.mkdir(parents=True, exist_ok=True)
    h_local = hashlib.md5()
    with open(local_path, "wb") as out_f:
        for lp in local_parts:
            data = lp.read_bytes()
            h_local.update(data)
            out_f.write(data)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    # Remove remote chunks + remote mp4 to keep /content disk free for next episode!
    clean_py = f"""
import glob, os
for p in glob.glob("/content/{tag}_part_*"): os.remove(p)
if os.path.exists("{remote_path}"): os.remove("{remote_path}")
"""
    cp = Path(f"/tmp/{tag}_clean.py")
    cp.write_text(clean_py, encoding="utf-8")
    run_local(f"{COLAB_BIN} exec -s {session_id} -f '{cp}' --timeout 60", check=False, retries=1, timeout_s=70)

    assert local_path.stat().st_size == expected_sz and h_local.hexdigest() == expected_md5
    print(f"[Chunked Download] Verified {local_path.name}: {expected_sz:,} B | MD5={expected_md5}", flush=True)


def parse_jobs(job_args: list[str]) -> list[tuple[Path, str, str]]:
    jobs = []
    for item in job_args:
        ep_s, out_name = item.split(":", 1)
        ep_dir = Path(ep_s)
        slug = ep_dir.name
        jobs.append((ep_dir, out_name, slug))
    return jobs


def stage_proof(jobs: list[tuple[Path, str, str]], session_id: str | None = None) -> None:
    if session_id:
        assert_not_protected(session_id)
    else:
        session_id = provision_safe_new_session()
    SESSION_FILE.write_text(session_id, encoding="utf-8")
    try:
        Path("/tmp/temple_v4_setup.py").write_text(REMOTE_FONT_AND_DEPS_SCRIPT, encoding="utf-8")
        run_local(f"{COLAB_BIN} exec -s {session_id} -f /tmp/temple_v4_setup.py --timeout 1200", retries=1, timeout_s=1220)
        run_local(f"{COLAB_BIN} upload -s {session_id} '{WORKER_SRC}' /content/remote_temple_v4_worker.py", retries=3, timeout_s=90)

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
    "python3 -u /content/remote_temple_v4_worker.py --work-dir {remote_work} --out-mp4 /content/dummy.mp4 --proof-dir {remote_proof_dir} --proof-only",
    shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
)
t0 = time.time()
last_beat = t0
while True:
    ready, _, _ = select.select([proc.stdout], [], [], 8.0)
    if ready:
        line = proc.stdout.readline()
        if line:
            print(line, end="", flush=True)
            last_beat = time.time()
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
            run_local(f"{COLAB_BIN} exec -s {session_id} -f '{pp}' --timeout 600", retries=1, timeout_s=620)

            manifest = json.loads((ep_dir / "work_stickman_v4" / "manifest_stickman_v4.json").read_text(encoding="utf-8"))
            closing_id = manifest.get("closing_beat_id", "B24")
            local_proofs = ep_dir / "work_stickman_v4" / "proofs"
            for fname in (
                "proof_v4_INTRO.png",
                "proof_v4_B01_padmasana.png",
                "proof_v4_INT01_bridge.png",
                f"proof_v4_{closing_id}_thanks.png",
                "proof_v4_OUTRO03_song.png",
                "proof_20s_v4.mp4",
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
        run_local(f"{COLAB_BIN} upload -s {session_id} '{WORKER_SRC}' /content/remote_temple_v4_worker.py", retries=3, timeout_s=90)
        time.sleep(3)  # Mandatory 3s settle guard after colab upload before colab exec (Rule 1.4.4)
        for ep_dir, out_name, slug in jobs:
            remote_work = f"/content/{slug}_work"
            remote_out = f"/content/{out_name}"
            local_out = ep_dir / out_name
            launch_py = f"""
import os, subprocess
for f in ("/content/{slug}_render.log", "{remote_out}"):
    if os.path.exists(f): os.remove(f)
subprocess.run(
    "nohup python3 /content/remote_temple_v4_worker.py --work-dir {remote_work} --out-mp4 {remote_out} --workers {workers} > /content/{slug}_render.log 2>&1 &",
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
ps = subprocess.check_output("ps aux | grep 'remote_temple_v4_worker.py --work-dir {remote_work}' | grep -v grep || true", shell=True, text=True)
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
                time.sleep(20)
                elapsed = int(time.time() - t0)
                res = run_local(f"{COLAB_BIN} exec -s {session_id} -f '{pp}' --timeout 40", check=False, retries=1, timeout_s=50)
                txt = res.stdout or ""
                if "STATUS:DONE:" in txt:
                    print(f"[{elapsed}s] {slug} render complete!", flush=True)
                    break
                if "STATUS:DEAD:" in txt:
                    raise RuntimeError(f"Colab render failed for {slug}:\n{txt}")

            download_large_chunked(session_id, remote_out, local_out, slug, chunk_mb=40)
            prepend_random_logo_intro(local_out)
            # Clean remote clips folder to free disk before next job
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
    ap.add_argument("--job", action="append", required=False, default=[], help="Format: /path/to/ep_dir:OutMaster.mp4")
    ap.add_argument("--session-id", default=None)
    ap.add_argument("--workers", type=int, default=6)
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

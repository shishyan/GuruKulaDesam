#!/usr/bin/env python3
"""
Execute `4i` Same-Channel Climax Shorts (`38.0s`, `0s` vocal lead, `9:16` 1080x1920)
strictly on Google Colab GPU (`h264_nvenc`), schedule on `@guru-kula-desam` (`11:30 IST` / `17:30 IST`),
and attach YouTube Studio's native clickable `Related Video` pill via `set_gkd_short_related_video_cdp.py`.

Strict Global Invariants Enforced:
  - ZERO Local Video Renders: All `9:16` 1080x1920 vertical slicing/encoding runs on Colab GPU via `colab`.
  - COLAB SESSION ISOLATION: Never touches or stops pre-existing sessions unless explicitly passed `--reuse-session`
    (without stopping shared sessions).
  - ZERO-CTA Validation: Verified via `assert_zero_promo_cta()` before YouTube upload.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

_SELF_DIR = Path(__file__).resolve().parent
if str(_SELF_DIR) not in sys.path:
    sys.path.insert(0, str(_SELF_DIR))
if Path("/home/shishyan/GuruKulaDesam_Local").exists() and "/home/shishyan/GuruKulaDesam_Local" not in sys.path:
    sys.path.insert(0, "/home/shishyan/GuruKulaDesam_Local")
from publish_gkd_temple_episode import IST, assert_zero_promo_cta, get_valid_clients

try:
    from set_gkd_short_related_video_cdp import link_short_related_video
except Exception:
    link_short_related_video = None  # Optional in headless CI when Chrome Profile 2 is absent


def _colab_cmd_prefix() -> list[str]:
    bin_p = os.environ.get("COLAB_CLI_BIN") or (
        "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
        if Path("/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab").exists()
        else (shutil.which("colab") or "colab")
    )
    parts = [bin_p]
    auth = os.environ.get("COLAB_CLI_AUTH", "").strip()
    if auth:
        parts.extend(["--auth", auth])
    return parts


RCLONE_CONF = Path(os.environ.get("RCLONE_CONFIG") or (Path.home() / ".config" / "rclone" / "rclone.conf"))
QUEUE_PATHS = [
    p
    for p in (
        Path(os.environ["GKD_4I_QUEUE_PATH"]) if os.environ.get("GKD_4I_QUEUE_PATH") else None,
        Path("/home/shishyan/GitHub/GuruKulaDesam/production/shorts_metadata/gkd_4i_shorts_and_lunar_queue.json"),
        Path("/home/shishyan/GuruKulaDesam_Local/gkd_4i_shorts_and_lunar_queue.json"),
        _SELF_DIR.parent.parent / "production" / "shorts_metadata" / "gkd_4i_shorts_and_lunar_queue.json",
    )
    if p is not None and (p.exists() or p.parent.exists())
]
STAGE_SHORTS_DIR = Path(
    os.environ.get("GKD_STAGE_SHORTS_DIR")
    or (
        "/home/shishyan/GoogleDrive_GuruKulaDesam/GuruKulaDesam/Shorts_4i_Climax"
        if Path("/home/shishyan/GoogleDrive_GuruKulaDesam").exists()
        else "/tmp/gkd_shorts_4i_climax"
    )
)
GDRIVE_SHORTS_RCLONE = "gdrive:GuruKulaDesam/Shorts_4i_Climax"

PROTECTED_COLAB_SESSIONS = {"4cd4a0", "cnbc85", "cnbcnvenc", "cnbcbatch1", "cnbcbatch2", "gkdexec1", "gkdexec2", "shishyanp2p4"}


def find_gdrive_episode_rclone_path(ep_num: int) -> str:
    local_eps = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/GuruKulaDesam/Episodes")
    if local_eps.exists():
        matches = sorted(local_eps.glob(f"Ep{ep_num:02d}_*/*.mp4"))
        if matches:
            mp4 = matches[0]
            rel = mp4.relative_to(Path("/home/shishyan/GoogleDrive_GuruKulaDesam"))
            return f"gdrive:{rel}"
    res = subprocess.run(
        ["rclone", "lsf", "-R", "--files-only", "--include", "*.mp4", "gdrive:GuruKulaDesam/Episodes"],
        capture_output=True,
        text=True,
    )
    if res.returncode == 0:
        pat = re.compile(rf"^Ep0?{ep_num}_.+/.+\.mp4$", re.IGNORECASE)
        for line in sorted(res.stdout.splitlines()):
            ln = line.strip()
            if pat.match(ln):
                return f"gdrive:GuruKulaDesam/Episodes/{ln}"
    raise FileNotFoundError(f"Could not find rendered master MP4 in Drive Episodes/ for Ep{ep_num:02d}")


def _list_colab_sessions() -> set[str]:
    res = subprocess.run([*_colab_cmd_prefix(), "sessions"], capture_output=True, text=True)
    ids: set[str] = set()
    for ln in (res.stdout or "").splitlines():
        m = re.match(r"^\s*\[([A-Za-z0-9_-]+)\]", ln)
        if m:
            ids.add(m.group(1))
    return ids


def render_shorts_batch_on_colab(
    items: list[dict], session_name: str = "shorts4i", reuse_existing: bool = False
) -> dict[str, Path]:
    STAGE_SHORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_map: dict[str, Path] = {}
    need_render = []
    for it in items:
        out_p = STAGE_SHORTS_DIR / f"{it['queue_id']}_9x16_1080p.mp4"
        if out_p.exists() and out_p.stat().st_size > 2_000_000:
            out_map[it["queue_id"]] = out_p
        else:
            rchk = subprocess.run(
                ["rclone", "copyto", f"{GDRIVE_SHORTS_RCLONE}/{it['queue_id']}_9x16_1080p.mp4", str(out_p)],
                capture_output=True,
                text=True,
            )
            if rchk.returncode == 0 and out_p.exists() and out_p.stat().st_size > 2_000_000:
                out_map[it["queue_id"]] = out_p
            else:
                it["_rclone_src"] = find_gdrive_episode_rclone_path(it["episode_num"])
                need_render.append(it)

    if not need_render:
        return out_map

    existing_sessions = _list_colab_sessions()
    active_sid = session_name
    if not reuse_existing:
        assert session_name not in PROTECTED_COLAB_SESSIONS and session_name not in existing_sessions, (
            f"Refusing protected/active session name {session_name}"
        )
        if len(existing_sessions) >= 3:
            print(
                f"[Colab 4i Shorts] All {len(existing_sessions)} Colab GPU slots are currently busy ({sorted(existing_sessions)}); deferring Short slice cleanly.",
                flush=True,
            )
            return out_map
        allocated = False
        env = os.environ.copy()
        env["COLAB_CLI_ASSIGN_RETRIES"] = "1"
        for gpu_args in (["--gpu", "l4"], ["--gpu", "t4", "--high-mem"], ["--gpu", "t4"]):
            print(
                f"[Colab 4i Shorts] Provisioning isolated session '{session_name}' ({' '.join(gpu_args)}, leaving {sorted(existing_sessions)} untouched)...",
                flush=True,
            )
            r = subprocess.run([*_colab_cmd_prefix(), "new", "-s", session_name, *gpu_args], env=env)
            cur = _list_colab_sessions()
            if r.returncode == 0 or session_name in cur:
                allocated = True
                break
        if not allocated:
            print("[Colab 4i Shorts] Colab GPU temporarily unavailable across L4/T4; deferring Short slice cleanly.", flush=True)
            return out_map
    else:
        print(f"[Colab 4i Shorts] Reusing caller-owned isolated session '{session_name}'...", flush=True)

    try:
        subprocess.run([*_colab_cmd_prefix(), "upload", "-s", active_sid, str(RCLONE_CONF), "/content/rclone.conf"], check=True)
        time.sleep(3)

        jobs_spec = [
            {
                "qid": it["queue_id"],
                "src": it["_rclone_src"],
                "ss": float(it["slice_start_sec"]),
                "dur": float(it["slice_duration_sec"]),
            }
            for it in need_render
        ]
        remote_py = Path(f"/tmp/run_4i_shorts_{session_name}.py")
        remote_py.write_text(
            f"""
import json, os, subprocess

subprocess.run("which rclone >/dev/null || (apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq rclone ffmpeg)", shell=True, check=True)
os.makedirs("/root/.config/rclone", exist_ok=True)
subprocess.run("cp /content/rclone.conf /root/.config/rclone/rclone.conf", shell=True, check=True)

jobs = {json.dumps(jobs_spec)}
for jb in jobs:
    qid = jb["qid"]
    src = jb["src"]
    ss = jb["ss"]
    dur = jb["dur"]
    fade_st = round(dur - 1.2, 2)
    raw_in = f"/content/{{qid}}_src.mp4"
    out_mp4 = f"/content/{{qid}}_9x16_1080p.mp4"
    print(f"[Colab] Fetching {{src}} -> {{raw_in}}", flush=True)
    subprocess.run(["rclone", "copyto", src, raw_in], check=True)
    vf = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920:(iw-1080)/2:(ih-1920)/2,fps=30,"
        f"fade=t=in:st=0:d=0.35,fade=t=out:st={{fade_st}}:d=1.2"
    )
    af = f"afade=t=in:st=0:d=0.35,afade=t=out:st={{fade_st}}:d=1.2"
    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{{ss:.2f}}", "-t", f"{{dur:.2f}}",
        "-i", raw_in,
        "-vf", vf, "-af", af,
        "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart",
        out_mp4,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        cmd_cpu = [x if x != "h264_nvenc" else "libx264" for x in cmd if x not in ("-preset", "p5", "-cq", "19")]
        subprocess.run(cmd_cpu, check=True)
    assert os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 2_000_000, f"Short output invalid: {{out_mp4}}"
    subprocess.run(["rclone", "copyto", out_mp4, f"{GDRIVE_SHORTS_RCLONE}/{{qid}}_9x16_1080p.mp4"], check=True)
    os.remove(raw_in)
    print(f"[Colab] Rendered & synced {{qid}} ({{os.path.getsize(out_mp4)/1e6:.2f}} MB)", flush=True)
print("SHORTS_4I_COLAB_OK", flush=True)
""",
            encoding="utf-8",
        )
        out_exec = subprocess.check_output(
            [*_colab_cmd_prefix(), "exec", "-s", active_sid, "-f", str(remote_py), "--timeout", "0"],
            text=True,
        )
        print(out_exec, flush=True)
        if "SHORTS_4I_COLAB_OK" not in out_exec:
            raise RuntimeError(f"Colab 4i Shorts batch failed:\n{out_exec}")

        for it in need_render:
            qid = it["queue_id"]
            local_out = STAGE_SHORTS_DIR / f"{qid}_9x16_1080p.mp4"
            if not local_out.exists():
                subprocess.run(
                    [*_colab_cmd_prefix(), "download", "-s", active_sid, f"/content/{qid}_9x16_1080p.mp4", str(local_out)],
                    check=True,
                )
            out_map[qid] = local_out
        return out_map
    finally:
        if active_sid not in existing_sessions and active_sid not in PROTECTED_COLAB_SESSIONS:
            subprocess.run([*_colab_cmd_prefix(), "stop", "-s", active_sid], check=False)
            print(f"[Colab 4i Shorts] Stopped isolated session '{active_sid}'.", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=2, help="Number of ready 4i Climax Shorts to render on Colab, schedule, and native-link")
    ap.add_argument("--session-name", default="shorts4i")
    ap.add_argument("--reuse-existing", action="store_true", help="Reuse caller-owned Colab session and stop it upon completion")
    args = ap.parse_args()

    src_queue = next((p for p in QUEUE_PATHS if p.exists()), QUEUE_PATHS[0])
    q_data = json.loads(src_queue.read_text(encoding="utf-8"))
    ready_items = [
        x for x in q_data["climax_shorts_queue"]
        if x.get("status") in ("ready_to_slice_and_link", "rendered_awaiting_upload_quota") and x.get("parent_video_id")
    ][: args.count]

    if not ready_items:
        print("No pending 'ready_to_slice_and_link' Climax Shorts in queue.")
        return

    rendered_map = render_shorts_batch_on_colab(ready_items, session_name=args.session_name, reuse_existing=args.reuse_existing)
    if not rendered_map:
        print("[Colab 4i Shorts] Deferred batch cleanly until a Colab GPU slot opens.")
        return
    clients = get_valid_clients()

    for it in ready_items:
        qid = it["queue_id"]
        if qid not in rendered_map:
            continue
        mp4_p = rendered_map[qid]
        assert_zero_promo_cta(it["short_title"], it["short_description"])

        # Ensure scheduled_publish_at_utc is strictly in the future
        dt_sched = datetime.datetime.fromisoformat(it["scheduled_publish_at_utc"].replace("Z", "+00:00"))
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        if dt_sched <= now_utc + datetime.timedelta(minutes=20):
            dt_sched = (now_utc + datetime.timedelta(hours=12)).replace(minute=30, second=0, microsecond=0)
            it["scheduled_publish_at_utc"] = dt_sched.strftime("%Y-%m-%dT%H:%M:%SZ")
            it["scheduled_publish_at_ist"] = dt_sched.astimezone(IST).strftime("%Y-%m-%d %H:%M IST")

        body = {
            "snippet": {
                "title": it["short_title"],
                "description": it["short_description"],
                "tags": [
                    it.get("place_en") or it["temple_place_ta"],
                    f"{it.get('place_en') or it['temple_place_ta']} Temple History",
                    "ancient Indian temples",
                    "Tamil Nadu temple history",
                    "temple mystery",
                    "தல வரலாறு",
                    it["temple_place_ta"],
                    f"{it['temple_place_ta']} தல வரலாறு",
                    "தமிழ்நாட்டுக் கோயில்கள்",
                    "ஆன்மீகத் தகவல்",
                    "குரு குல தேசம்",
                    "GuruKulaDesam",
                    "Shorts",
                ],
                "categoryId": "27",
                "defaultLanguage": "ta",
                "defaultAudioLanguage": "ta",
            },
            "status": {
                "privacyStatus": "private",
                "publishAt": it["scheduled_publish_at_utc"],
                "selfDeclaredMadeForKids": False,
            },
        }

        short_vid = None
        for tname, yt in clients:
            try:
                print(f"[Upload Short] {qid} via {tname} -> {it['scheduled_publish_at_ist']}...", flush=True)
                media = MediaFileUpload(str(mp4_p), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
                req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None
                while resp is None:
                    _, resp = req.next_chunk()
                short_vid = resp["id"]
                break
            except HttpError as he:
                if "quotaExceeded" in str(he):
                    continue
                print(f"[Upload Short] Warning on {qid}: {he}", flush=True)
                break

        if not short_vid:
            print(f"[Deferred] Upload quota full for {qid}; compiled 9:16 MP4 staged on Drive at {mp4_p}.", flush=True)
            it["staged_mp4"] = str(mp4_p)
            it["status"] = "rendered_awaiting_upload_quota"
            continue

        it["short_video_id"] = short_vid
        it["short_url"] = f"https://youtube.com/shorts/{short_vid}"
        it["staged_mp4"] = str(mp4_p)
        it["status"] = "scheduled"

        # Bind native clickable Studio 'Related Video' pill via headless Chrome CDP when available
        shot_png = STAGE_SHORTS_DIR / f"{qid}_{short_vid}_related_video_verified.png"
        if link_short_related_video is not None and not os.environ.get("GITHUB_ACTIONS"):
            try:
                rel_res = link_short_related_video(
                    short_video_id=short_vid,
                    parent_video_id=it["parent_video_id"],
                    parent_title_hint=it["parent_title"],
                    screenshot_out=str(shot_png),
                )
                it["related_video_pill_set"] = bool(rel_res.get("saved"))
                it["related_video_screenshot"] = str(shot_png)
                print(f"[Related Video Pill] {short_vid} -> {it['parent_video_id']} (saved={rel_res.get('saved')})", flush=True)
            except Exception as exc:
                it["related_video_pill_set"] = False
                print(f"[Related Video Pill] Note ({short_vid}): {exc}", flush=True)
        else:
            it["related_video_pill_set"] = False

    q_data["updated_at"] = datetime.datetime.now(IST).isoformat()
    for qp in QUEUE_PATHS:
        qp.write_text(json.dumps(q_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    subprocess.run(["rclone", "copy", str(QUEUE_PATHS[0]), "gdrive:GuruKulaDesam/Reports/"], check=False)
    print("DONE_4I_BATCH_OK", flush=True)


if __name__ == "__main__":
    main()

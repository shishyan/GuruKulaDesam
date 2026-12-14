#!/usr/bin/env python3
"""
Shared Guru Kula Desam Introductory Logo Overlay Helper (`gkd_logo_intro.py`)
===============================================================================
Selects ONE random introductory logo video (`*.mp4` — the "குருகுலதேசம் / Guru Kula Desam
presents!" animated emblem reveal) from Google Drive's `Logo Videos` folder
(`gdrive:Logo Videos`, Folder ID `1yn16e9vlyc018pYgGJjHvLA_Ya1NOQBy` /
`/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/`) and weaves a **<= 3.0s muted**
(`-an`) logo reveal smoothly (`1.2s` alpha crossfade across `1.8s–3.0s`) into the opening
frames of any 1080p long-form video (`@guru-kula-desam` & `@TamilDailyLife`).

Key Guarantees:
  1. Episode Intro Music Plays Uninterrupted From 0.000s (Zero Logo Audio & Zero Duration Shift):
     Strips/mutes all audio from the logo video and preserves the episode's original audio
     stream untouched (`-c:a copy`), so the episode's own `Intro.wav` music scores the
     3-second logo reveal and chapters/SRT captions stay anchored at `00:00` (`intro_duration_sec = 0.0`).
  2. Minimal Head Re-Encode + Stream-Copied Body & Audio:
     Re-encodes only the opening keyframe chunk (`0.0s..kf_pts`) to composite the 3.0s muted
     emblem dissolve over the opening episode intro frames, then stream-copies the remainder
     of the video + 100% of the original audio stream cleanly (or encodes full video with
     `-c:a copy` fallback if no split keyframe falls cleanly in `[3.5s, 14.0s]`).
  3. Idempotency Marker (`comment` tag + `.gkd_logo_intro.json` sidecar):
     Never double-applies the logo intro onto an MP4 that already carries
     `GKD_LOGO_INTRO_PREPENDED_V1` (safe for retries; leaves published/scheduled videos untouched).
  4. Cloud + Local Transparent Discovery:
     Checks local FUSE/staging folder (`/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos`
     or `$GKD_LOGO_VIDEOS_DIR`) first; falls back to `rclone` (`gdrive:Logo Videos`) or `gdrive`.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

GDRIVE_LOGO_REMOTE = os.environ.get("GKD_LOGO_GDRIVE_REMOTE", "gdrive:Logo Videos")
GDRIVE_LOGO_FOLDER_ID = "1yn16e9vlyc018pYgGJjHvLA_Ya1NOQBy"
DEFAULT_LOCAL_LOGO_DIRS = (
    Path(os.environ.get("GKD_LOGO_VIDEOS_DIR", "")) if os.environ.get("GKD_LOGO_VIDEOS_DIR") else None,
    Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos"),
    Path("/content/drive/MyDrive/Logo Videos"),
    Path("/content/drive/My Drive/Logo Videos"),
    Path("/tmp/gkd_logo_videos"),
)
INTRO_METADATA_TAG = "GKD_LOGO_INTRO_PREPENDED_V1"
MAX_LOGO_SEC = 3.0
CROSSFADE_SEC = 1.2  # Smooth alpha dissolve across [1.80s .. 3.00s] into live episode intro


def _probe_json(video_path: Path) -> dict:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(video_path),
        ],
        text=True,
    )
    return json.loads(out)


def has_logo_intro_already(video_path: Path) -> bool:
    """Return True if sidecar or MP4 metadata tag indicates logo intro is already applied."""
    sidecar = video_path.with_suffix(video_path.suffix + ".gkd_logo_intro.json")
    if sidecar.exists():
        return True
    if not video_path.exists():
        return False
    try:
        info = _probe_json(video_path)
        tags = (info.get("format") or {}).get("tags") or {}
        combined = " ".join(str(v) for v in tags.values())
        return INTRO_METADATA_TAG in combined
    except Exception:
        return False


def pick_random_logo_video(seed_key: str | None = None, cache_dir: Path | None = None) -> Path:
    """Pick one random `.mp4` from `Logo Videos` (local Drive mount or `rclone` on demand)."""
    rng = random.Random(seed_key) if seed_key else random.SystemRandom()

    for cand_dir in DEFAULT_LOCAL_LOGO_DIRS:
        if cand_dir and cand_dir.is_dir():
            mp4s = sorted(p for p in cand_dir.glob("*.mp4") if p.is_file() and p.stat().st_size > 500_000)
            if mp4s:
                chosen = rng.choice(mp4s)
                print(f"🎬 [Logo Intro] Picked random logo video (local): {chosen.name}")
                return chosen

    rclone_bin = shutil.which("rclone")
    if rclone_bin:
        lsf = subprocess.run(
            [rclone_bin, "lsf", GDRIVE_LOGO_REMOTE, "--files-only", "--include", "*.mp4"],
            capture_output=True,
            text=True,
        )
        names = sorted(ln.strip() for ln in lsf.stdout.splitlines() if ln.strip().lower().endswith(".mp4"))
        if names:
            chosen_name = rng.choice(names)
            dl_root = cache_dir or Path("/tmp/gkd_logo_videos_cache")
            dl_root.mkdir(parents=True, exist_ok=True)
            safe_local = dl_root / chosen_name
            if not (safe_local.exists() and safe_local.stat().st_size > 500_000):
                subprocess.run(
                    [rclone_bin, "copyto", f"{GDRIVE_LOGO_REMOTE}/{chosen_name}", str(safe_local)],
                    check=True,
                )
            print(f"🎬 [Logo Intro] Picked & pulled random logo video from {GDRIVE_LOGO_REMOTE}: {chosen_name}")
            return safe_local

    gdrive_cli = Path("/home/shishyan/.local/bin/gdrive")
    if gdrive_cli.exists():
        ls_out = subprocess.run(
            [str(gdrive_cli), "readonly", "ls", "--parent", GDRIVE_LOGO_FOLDER_ID, "--json"],
            capture_output=True,
            text=True,
        )
        if ls_out.returncode == 0 and ls_out.stdout.strip():
            items = [
                it
                for it in json.loads(ls_out.stdout)
                if str(it.get("name", "")).lower().endswith(".mp4")
            ]
            if items:
                picked = rng.choice(sorted(items, key=lambda x: x["name"]))
                dl_root = cache_dir or Path("/tmp/gkd_logo_videos_cache")
                dl_root.mkdir(parents=True, exist_ok=True)
                safe_local = dl_root / picked["name"]
                if not (safe_local.exists() and safe_local.stat().st_size > 500_000):
                    subprocess.run(
                        [str(gdrive_cli), "readonly", "download", picked["id"], "-o", str(safe_local)],
                        check=True,
                    )
                print(f"🎬 [Logo Intro] Picked & downloaded random logo video via gdrive CLI: {picked['name']}")
                return safe_local

    raise FileNotFoundError(
        f"No .mp4 files found in local 'Logo Videos' folders or remote '{GDRIVE_LOGO_REMOTE}' (ID {GDRIVE_LOGO_FOLDER_ID})."
    )


def _parse_fps(rate_str: str, fallback: str = "30") -> tuple[str, float]:
    if "/" in rate_str:
        num_s, den_s = rate_str.split("/", 1)
        num, den = float(num_s or 30), float(den_s or 1)
        if den > 0 and num > 0:
            val = num / den
            if abs(val - round(val)) < 0.02:
                iv = int(round(val))
                return str(iv), float(iv)
            return f"{int(num)}/{int(den)}", val
    return fallback, float(fallback)


def _find_split_keyframe(video_path: Path, min_sec: float = 3.5, max_sec: float = 14.0) -> tuple[int, float] | None:
    """Locate the first keyframe index & PTS in `[min_sec, max_sec]` for seamless head splicing."""
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-read_intervals",
            f"%+{max_sec + 1.0:.1f}",
            "-show_entries",
            "frame=key_frame,pts_time",
            "-of",
            "csv=p=0",
            str(video_path),
        ],
        text=True,
    )
    first_pts: float | None = None
    for idx, ln in enumerate(out.splitlines()):
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) < 2:
            continue
        try:
            kf = int(parts[0])
            pts = float(parts[1])
        except ValueError:
            continue
        if first_pts is None:
            first_pts = pts
        rel_pts = pts - first_pts
        if kf == 1 and min_sec <= rel_pts <= max_sec:
            return idx, pts
    return None


def prepend_random_logo_intro(
    target_mp4: Path,
    out_mp4: Path | None = None,
    logo_mp4: Path | None = None,
    seed_key: str | None = None,
    reencode_seamless: bool = False,
) -> dict:
    """
    Overlay and smoothly crossfade a muted `<= 3.0s` random Guru Kula Desam `Logo Videos/*.mp4`
    into the opening `0.0s..3.0s` frames of `target_mp4`, leaving the episode's own intro audio
    uninterrupted from `0.000s` (`intro_duration_sec == 0.0`).
    """
    target_mp4 = Path(target_mp4)
    dest_mp4 = Path(out_mp4) if out_mp4 else target_mp4

    if dest_mp4 == target_mp4 and has_logo_intro_already(target_mp4):
        sidecar = target_mp4.with_suffix(target_mp4.suffix + ".gkd_logo_intro.json")
        meta = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
        print(f"ℹ️ [Logo Intro] {target_mp4.name} already includes logo intro ({meta.get('intro_name', 'tagged')}); skipping.")
        return {
            "intro_name": meta.get("intro_name", ""),
            "intro_duration_sec": float(meta.get("intro_duration_sec", 0.0)),
            "logo_overlay_sec": float(meta.get("logo_overlay_sec", 0.0)),
            "total_duration_sec": float(meta.get("total_duration_sec", 0.0)),
            "output_mp4": str(dest_mp4),
            "skipped": True,
        }

    chosen_logo = Path(logo_mp4) if logo_mp4 else pick_random_logo_video(seed_key=seed_key)
    main_info = _probe_json(target_mp4)
    logo_info = _probe_json(chosen_logo)

    v_stream = next(s for s in main_info["streams"] if s.get("codec_type") == "video")
    w = int(v_stream.get("width", 1920))
    h = int(v_stream.get("height", 1080))
    fps_str, fps_val = _parse_fps(v_stream.get("r_frame_rate") or v_stream.get("avg_frame_rate") or "30/1")
    v_profile = str(v_stream.get("profile", "High")).lower()
    profile_arg = "high" if "high" in v_profile else ("main" if "main" in v_profile else "high")
    video_track_timescale = "15360" if fps_str == "30" else ("12288" if fps_str == "24" else "90000")
    bn = v_stream.get("time_base", "")
    if bn.startswith("1/"):
        video_track_timescale = bn.split("/", 1)[1]

    main_dur = float((main_info.get("format") or {}).get("duration") or 0.0)
    raw_logo_dur = float((logo_info.get("format") or {}).get("duration") or MAX_LOGO_SEC)
    logo_dur = min(MAX_LOGO_SEC, max(1.5, raw_logo_dur), max(1.5, main_dur))
    fade_dur = min(CROSSFADE_SEC, logo_dur * 0.5)
    fade_start = max(0.2, logo_dur - fade_dur)

    logo_vf = (
        f"trim=0:{logo_dur:.3f},setpts=PTS-STARTPTS,"
        f"fps={fps_str},"
        f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,"
        f"setsar=1,format=rgba,"
        f"fade=t=out:st={fade_start:.3f}:d={fade_dur:.3f}:alpha=1"
    )

    with tempfile.TemporaryDirectory(prefix="gkd_logo_3s_fade_") as tmp_s:
        tmp_dir = Path(tmp_s)
        merged_tmp = tmp_dir / "merged_with_3s_logo.mp4"
        spliced_ok = False

        if not reencode_seamless and main_dur > 4.5:
            kf_hit = _find_split_keyframe(target_mp4, min_sec=3.5, max_sec=min(14.0, main_dur - 0.8))
            if kf_hit is not None:
                split_frames, split_pts = kf_hit
                head_v = tmp_dir / "head_v.mp4"
                tail_v = tmp_dir / "tail_v.mp4"
                cat_v = tmp_dir / "cat_v.mp4"

                fc_head = (
                    f"[0:v]trim=end_frame={split_frames},setpts=PTS-STARTPTS,setsar=1[base];"
                    f"[1:v]{logo_vf}[lg];"
                    f"[base][lg]overlay=0:0:eof_action=pass,format=yuv420p[vout]"
                )
                h_res = subprocess.run(
                    [
                        "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(target_mp4),
                        "-i", str(chosen_logo),
                        "-filter_complex", fc_head,
                        "-map", "[vout]",
                        "-an",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                        "-profile:v", profile_arg, "-pix_fmt", "yuv420p",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-video_track_timescale", str(video_track_timescale),
                        str(head_v),
                    ],
                    capture_output=True, text=True,
                )
                t_res = subprocess.run(
                    [
                        "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{max(0.0, split_pts - 0.004):.6f}",
                        "-i", str(target_mp4),
                        "-map", "0:v:0", "-an", "-c:v", "copy",
                        str(tail_v),
                    ],
                    capture_output=True, text=True,
                )
                if h_res.returncode == 0 and t_res.returncode == 0 and head_v.exists() and tail_v.exists():
                    concat_txt = tmp_dir / "vconcat.txt"
                    p1 = str(head_v.resolve()).replace("'", "'\\''")
                    p2 = str(tail_v.resolve()).replace("'", "'\\''")
                    concat_txt.write_text(f"file '{p1}'\nfile '{p2}'\n", encoding="utf-8")
                    c_res = subprocess.run(
                        [
                            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                            "-c:v", "copy", str(cat_v),
                        ],
                        capture_output=True, text=True,
                    )
                    if c_res.returncode == 0 and cat_v.exists():
                        m_res = subprocess.run(
                            [
                                "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                                "-i", str(cat_v), "-i", str(target_mp4),
                                "-map", "0:v:0", "-map", "1:a?", "-c", "copy",
                                "-metadata", f"comment={INTRO_METADATA_TAG}:{chosen_logo.name}:3s_muted_crossfade",
                                "-movflags", "+faststart",
                                str(merged_tmp),
                            ],
                            capture_output=True, text=True,
                        )
                        if m_res.returncode == 0 and merged_tmp.exists():
                            probe_m = _probe_json(merged_tmp)
                            new_dur = float((probe_m.get("format") or {}).get("duration") or 0.0)
                            if abs(new_dur - main_dur) <= 0.08:
                                spliced_ok = True

        if not spliced_ok:
            fc_full = (
                f"[0:v]fps={fps_str},scale={w}:{h}:flags=lanczos,setsar=1[base];"
                f"[1:v]{logo_vf}[lg];"
                f"[base][lg]overlay=0:0:eof_action=pass,format=yuv420p[vout]"
            )
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(target_mp4),
                    "-i", str(chosen_logo),
                    "-filter_complex", fc_full,
                    "-map", "[vout]", "-map", "0:a?",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                    "-profile:v", profile_arg, "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:a", "copy",
                    "-metadata", f"comment={INTRO_METADATA_TAG}:{chosen_logo.name}:3s_muted_crossfade",
                    "-movflags", "+faststart",
                    str(merged_tmp),
                ],
                check=True,
            )

        final_info = _probe_json(merged_tmp)
        total_dur = float((final_info.get("format") or {}).get("duration") or main_dur)
        dest_mp4.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(merged_tmp), str(dest_mp4))

    receipt = {
        "tag": INTRO_METADATA_TAG,
        "mode": "3s_muted_in_episode_crossfade",
        "intro_name": chosen_logo.name,
        "intro_duration_sec": 0.0,
        "logo_overlay_sec": round(logo_dur, 3),
        "crossfade_sec": round(fade_dur, 3),
        "muted_logo": True,
        "total_duration_sec": round(total_dur, 3),
        "output_mp4": str(dest_mp4),
        "skipped": False,
    }
    sidecar = dest_mp4.with_suffix(dest_mp4.suffix + ".gkd_logo_intro.json")
    sidecar.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"✅ [Logo Intro] Crossfaded muted '{chosen_logo.name}' ({logo_dur:.2f}s max, {fade_dur:.2f}s dissolve) "
        f"into {dest_mp4.name} over episode intro audio (total: {total_dur:.2f}s, {dest_mp4.stat().st_size / 1e6:.2f} MB)"
    )
    return receipt


_SRT_TS_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")


def _fmt_srt_ts(sec: float) -> str:
    ms_total = max(0, int(round(sec * 1000)))
    hh, rem = divmod(ms_total, 3_600_000)
    mm, rem = divmod(rem, 60_000)
    ss, ms = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def shift_srt_timestamps(srt_path: Path, offset_sec: float, out_srt: Path | None = None) -> Path:
    """Shift SRT cue timestamps forward only if offset_sec > 0 (no-op for 3s overlaid intro)."""
    srt_path = Path(srt_path)
    dest = Path(out_srt) if out_srt else srt_path
    if offset_sec <= 0 or not srt_path.exists():
        return dest

    raw = srt_path.read_text(encoding="utf-8")

    def _repl(m: re.Match) -> str:
        hh, mm, ss, ms = (int(m.group(i)) for i in range(1, 5))
        cur = hh * 3600 + mm * 60 + ss + ms / 1000.0
        return _fmt_srt_ts(cur + offset_sec)

    shifted = _SRT_TS_RE.sub(_repl, raw)
    dest.write_text(shifted, encoding="utf-8")
    return dest


_CHAPTER_LINE_RE = re.compile(r"^(\s*(?:•\s*|-\s*)?)(?:(\d{1,2}):)?(\d{2}):(\d{2})(\s*[-–—:]\s*.*)$")


def shift_youtube_description_chapters(
    description: str,
    offset_sec: float,
    intro_label: str = "குரு குல தேசம் வழங்கும் (Guru Kula Desam Intro)",
) -> str:
    """
    If `offset_sec > 0` (legacy separate pre-roll), shifts YouTube chapters by `round(offset_sec)`.
    For the canonical 3s muted in-episode crossfade (`offset_sec == 0.0`), returns `description`
    unchanged because the episode timeline stays aligned at `00:00`.
    """
    if offset_sec <= 0 or "Guru Kula Desam Intro" in description or "குரு குல தேசம் வழங்கும்" in description:
        return description

    off_int = int(round(offset_sec))
    lines = description.splitlines()
    out_lines: list[str] = []
    inserted_zero = False

    for ln in lines:
        m = _CHAPTER_LINE_RE.match(ln)
        if not m:
            out_lines.append(ln)
            continue
        prefix, hh_s, mm_s, ss_s, rest = m.groups()
        cur_sec = (int(hh_s) * 3600 if hh_s else 0) + int(mm_s) * 60 + int(ss_s)
        if cur_sec == 0 and not inserted_zero:
            out_lines.append(f"{prefix}00:00 - {intro_label}")
            inserted_zero = True
        new_sec = cur_sec + off_int
        nh, rem = divmod(new_sec, 3600)
        nm, ns = divmod(rem, 60)
        ts_fmt = f"{nh:02d}:{nm:02d}:{ns:02d}" if (nh > 0 or hh_s) else f"{nm:02d}:{ns:02d}"
        out_lines.append(f"{prefix}{ts_fmt}{rest}")

    return "\n".join(out_lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Overlay a 3s max muted Guru Kula Desam Logo Video into episode intro.")
    ap.add_argument("input_mp4", help="Rendered master MP4 to apply 3s muted logo crossfade onto")
    ap.add_argument("--out", default="", help="Optional output MP4 path (defaults to in-place atomic update)")
    ap.add_argument("--logo", default="", help="Optional specific logo MP4 (defaults to random choice)")
    ap.add_argument("--srt", default="", help="Optional .srt file (shifted only when offset > 0)")
    ap.add_argument("--seed", default="", help="Optional deterministic seed string")
    ap.add_argument("--reencode", action="store_true", help="Full video stream re-encode instead of keyframe head splice")
    args = ap.parse_args()

    res = prepend_random_logo_intro(
        target_mp4=Path(args.input_mp4),
        out_mp4=Path(args.out) if args.out else None,
        logo_mp4=Path(args.logo) if args.logo else None,
        seed_key=args.seed or None,
        reencode_seamless=args.reencode,
    )
    if args.srt and not res["skipped"] and res["intro_duration_sec"] > 0:
        shift_srt_timestamps(Path(args.srt), res["intro_duration_sec"])
        print(f"✅ [Logo Intro] Shifted SRT cues in {args.srt} by +{res['intro_duration_sec']:.3f}s")


if __name__ == "__main__":
    main()

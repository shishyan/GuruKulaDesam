#!/usr/bin/env python3
"""Cloud 1080p30 Layered Devotional Lyrical Video Builder for Abirami Anthathi (100 Stanzas — V1 & V2).
Runs cleanly on GitHub Actions ubuntu-latest (4 vCPUs, 16 GB RAM, 6h limit, zero Colab 503s).
"""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def sh(cmd, check=True):
    print(f"$ {cmd}", flush=True)
    return subprocess.run(cmd, shell=True, check=check)


def detect_rclone_remote():
    out = subprocess.check_output("rclone listremotes", shell=True).decode().splitlines()
    remotes = [r.strip() for r in out if r.strip()]
    if "gdrive:" in remotes:
        return "gdrive"
    assert remotes, "No rclone remotes found in ~/.config/rclone/rclone.conf!"
    return remotes[0].rstrip(":")


def ffprobe_dur(p):
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(p)
    ]).decode().strip())


def ass_time(sec):
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs -= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_overlay_png(logo_png: Path, out_png: Path):
    """Build 1920x1080 RGBA overlay: subtle bottom gradient + 50% translucent curved white top notch pill + bottom-right GuruKulaDesam watermark (zero spectrum bars)."""
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()

    for y in range(H):
        frac = y / float(H)
        if frac < 0.10:
            a = int(32 * (1.0 - frac / 0.10))
        elif frac > 0.78:
            u = (frac - 0.78) / 0.22
            a = int(205 * (u ** 1.35))
        else:
            a = 0
        if a > 0:
            for x in range(W):
                px[x, y] = (3, 7, 20, a)

    draw = ImageDraw.Draw(img)
    pill_w, pill_h, r = 340, 44, 22
    x0 = (W - pill_w) // 2
    x1 = x0 + pill_w
    fill_glass = (255, 255, 255, 132)
    draw.rectangle([x0, 0, x1, pill_h - r], fill=fill_glass)
    draw.rectangle([x0 + r, pill_h - r, x1 - r, pill_h], fill=fill_glass)
    draw.pieslice([x0, pill_h - 2 * r, x0 + 2 * r, pill_h], 90, 180, fill=fill_glass)
    draw.pieslice([x1 - 2 * r, pill_h - 2 * r, x1, pill_h], 0, 90, fill=fill_glass)
    for dy in range(r):
        dx = int(round(r - math.sqrt(max(0.0, r * r - (r - dy) * (r - dy)))))
        if dx > 0:
            draw.line([(x0 - dx, dy), (x0, dy)], fill=fill_glass)
            draw.line([(x1, dy), (x1 + dx, dy)], fill=fill_glass)
    draw.line([(x0 + r, pill_h), (x1 - r, pill_h)], fill=(255, 255, 255, 175), width=1)

    if logo_png.exists():
        wm = Image.open(logo_png).convert("RGBA")
        nh = 44
        nw = int(round(wm.width * (nh / float(wm.height))))
        wm = wm.resize((nw, nh), Image.LANCZOS)
        shadow = Image.new("RGBA", (nw + 12, nh + 12), (0, 0, 0, 0))
        s_alpha = wm.split()[3].point(lambda v: int(v * 0.72))
        shadow.paste((0, 0, 0, 255), (6, 6), s_alpha)
        shadow = shadow.filter(ImageFilter.GaussianBlur(3))
        wx, wy = W - nw - 16, H - nh - 16
        img.alpha_composite(shadow, (wx - 6, wy - 4))
        img.alpha_composite(wm, (wx, wy))

    img.save(out_png)
    print(f"Built 1080p RGBA overlay -> {out_png}", flush=True)


def build_ass_subtitles(cues, total_dur, out_ass: Path, title_ta="அபிராமி அந்தாதி"):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: NotchTitle,Noto Sans Tamil,26,&H00160D09,&H00160D09,&H55FFFFFF,&H00000000,-1,0,0,0,100,100,0.4,0,1,1.0,0.0,8,40,40,9,1
Style: GoldLyric,Noto Sans Tamil,40,&H0038D5FF,&H00F8FAFC,&H00081838,&HA0000000,-1,0,0,0,100,100,0.3,0,1,3.2,3.5,2,90,90,34,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 2,0:00:00.00,{ass_time(total_dur)},NotchTitle,,0,0,0,,{title_ta}
"""
    lines = [header.rstrip()]
    for c in cues:
        s0 = max(0.0, float(c["start"]))
        s1 = max(s0 + 0.5, float(c["end"]))
        txt = str(c["text"]).replace("\n", " ").replace("{", "").replace("}", "").strip()
        if not txt:
            continue
        words = txt.split()
        dur_cs = max(20, int(round((s1 - s0) * 100)))
        total_chars = max(1, sum(len(w) for w in words))
        mid_split = -1
        if len(txt) > 54 and len(words) >= 4:
            acc = 0
            best_d = 9999
            for idx, w in enumerate(words):
                acc += len(w) + 1
                d = abs(acc - len(txt) / 2)
                if d < best_d:
                    best_d = d
                    mid_split = idx
        k_parts = []
        for idx, w in enumerate(words):
            wcs = max(4, int(round(dur_cs * (len(w) / float(total_chars)))))
            k_parts.append(f"{{\\kf{wcs}}}{w}")
            if idx == mid_split:
                k_parts.append("\\N")
            elif idx < len(words) - 1:
                k_parts.append(" ")
        body = "{\\fad(180,220)}" + "".join(k_parts)
        lines.append(f"Dialogue: 1,{ass_time(s0)},{ass_time(s1)},GoldLyric,,0,0,0,,{body}")
    out_ass.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote ASS subtitles ({len(cues)} cues) -> {out_ass}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["Version1", "Version2"])
    args = ap.parse_args()
    ver_name = args.version
    ver_idx = 1 if ver_name == "Version1" else 2

    t0 = time.time()
    remote = detect_rclone_remote()
    GDRIVE_ROOT = f"{remote}:GuruKulaDesam/Assets/Devotional_Abhirami_Anthadhi"
    GDRIVE_MASTERS = f"{GDRIVE_ROOT}/Masters_1K_Golden"
    GDRIVE_SCENES = f"{GDRIVE_ROOT}/scenes_16x9"
    GDRIVE_ASSETS = f"{GDRIVE_ROOT}/render_assets"
    GDRIVE_BRIDGES = f"{remote}:GuruKulaDesam/Assets/Devotional_Abirami_Anthathi_Kalaiyatha_Kalviyum_2027/thirukkadaiyur_abirami_amman_8_videos/videos"
    GDRIVE_KAVACHAM = f"{remote}:GuruKulaDesam/Assets/Devotional_Abirami_Anthathi_Kalaiyatha_Kalviyum_2027/abirami_golden_kavacham_16x9/abirami_golden_kavacham_16x9_10s_1080p.mp4"
    GDRIVE_LOGOS = f"{remote}:Logo Videos"

    WORK = Path(f"/tmp/abirami_cloud_{ver_name}")
    IMG_DIR = WORK / "scenes"
    VID_DIR = WORK / "bridges"
    ASSET_DIR = WORK / "assets"
    SEG_DIR = WORK / "segs"
    OUT_DIR = WORK / "out"
    for d in (WORK, IMG_DIR, VID_DIR, ASSET_DIR, SEG_DIR, OUT_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Verify Tamil fonts + install bundled NotoSansTamil TTFs from Drive
    sh(f"rclone copy '{GDRIVE_ASSETS}' '{ASSET_DIR}' --transfers 8")
    sh(f"sudo mkdir -p /usr/local/share/fonts && sudo cp -f '{ASSET_DIR}'/NotoSansTamil-*.ttf /usr/local/share/fonts/ && sudo fc-cache -f -v")
    fl = subprocess.check_output("fc-list :lang=ta family", shell=True).decode()
    print("TAMIL_FONTS:", fl[:400].strip(), flush=True)
    assert "Tamil" in fl, "FATAL: Tamil fonts missing!"

    # 2. Pull 44 bespoke Wife+Bala-Matha+Abirami scenes + 8 pure-divine motion bridges (excluding abirami_04.mp4) + FLAC + JSON + Logo Video
    sh(f"rclone copy '{GDRIVE_SCENES}' '{IMG_DIR}' --transfers 16")
    sh(f"rclone copy '{GDRIVE_BRIDGES}' '{VID_DIR}' --include 'abirami_*.mp4' --exclude 'abirami_04.mp4' --transfers 8")
    sh(f"rclone copyto '{GDRIVE_KAVACHAM}' '{VID_DIR}/abirami_09_golden_kavacham.mp4'", check=False)

    scenes = sorted(IMG_DIR.glob("scene_*.jpg"))
    bridges = sorted(VID_DIR.glob("abirami_*.mp4"))
    print(f"Pulled {len(scenes)} unique 16:9 scenes + {len(bridges)} pure-divine motion bridges!", flush=True)
    assert len(scenes) >= 40, f"Expected >=40 scenes, got {len(scenes)}"

    logo_clip = None
    try:
        logo_list = subprocess.check_output(f"rclone lsf '{GDRIVE_LOGOS}' --include '*.mp4'", shell=True).decode().splitlines()
        logo_mp4s = sorted([x.strip() for x in logo_list if x.strip().endswith(".mp4")])
        if logo_mp4s:
            random.seed(108 + ver_idx)
            pick = random.choice(logo_mp4s)
            logo_clip = ASSET_DIR / "logo_intro.mp4"
            sh(f"rclone copyto '{GDRIVE_LOGOS}/{pick}' '{logo_clip}'")
            print(f"Selected Logo Video intro: {pick}", flush=True)
    except Exception as e:
        print(f"Logo intro skipped: {e}", flush=True)

    overlay_png = WORK / "overlay_1080p.png"
    build_overlay_png(ASSET_DIR / "GuruKulaDesam.png", overlay_png)

    audio_flac = WORK / f"{ver_name}.flac"
    cues_json = WORK / f"{ver_name}_aligned_lyrics.json"
    sh(f"rclone copyto '{GDRIVE_MASTERS}/Abirami_Anthathi_100_Stanzas_{ver_name}_Master.flac' '{audio_flac}'")
    sh(f"rclone copyto '{GDRIVE_MASTERS}/{ver_name.lower()}_aligned_lyrics.json' '{cues_json}'")

    total_dur = ffprobe_dur(audio_flac)
    cues = json.loads(cues_json.read_text(encoding="utf-8"))
    ass_path = WORK / f"{ver_name}.ass"
    build_ass_subtitles(cues, total_dur, ass_path, title_ta="அபிராமி அந்தாதி")

    # 3. Build 52-segment zero-repeat timeline
    img_list = list(scenes)
    if ver_idx == 2:
        head = img_list[:3]
        tail = img_list[3:]
        img_list = head + tail[17:] + tail[:17]

    timeline = []
    b_idx = 0
    for i, img_p in enumerate(img_list):
        timeline.append(("img", img_p))
        if i >= 3 and (i - 3) % 5 == 0 and b_idx < len(bridges):
            timeline.append(("vid", bridges[b_idx]))
            b_idx += 1
    while b_idx < len(bridges):
        timeline.append(("vid", bridges[b_idx]))
        b_idx += 1

    vid_dur_each = 16.0
    n_vids = sum(1 for k, _ in timeline if k == "vid")
    n_imgs = sum(1 for k, _ in timeline if k == "img")
    open_durs = [28.0, 36.0, 40.0]
    rem_dur = max(60.0, total_dur - (n_vids * vid_dur_each) - sum(open_durs))
    other_img_dur = rem_dur / max(1, n_imgs - len(open_durs))

    tasks = []
    concat_lines = []
    img_counter = 0
    t_cursor = 0.0
    for idx, (kind, src_p) in enumerate(timeline):
        if kind == "img":
            dur = open_durs[img_counter] if img_counter < len(open_durs) else other_img_dur
            img_counter += 1
        else:
            dur = vid_dur_each
        if idx == len(timeline) - 1:
            dur = max(10.0, total_dur - t_cursor)
        seg_out = SEG_DIR / f"seg_{idx:03d}.ts"
        tasks.append((idx, kind, src_p, dur, seg_out))
        concat_lines.append(f"file '{seg_out}'")
        t_cursor += dur

    print(f"[{ver_name}] Rendering {len(tasks)} segments ({n_imgs} unique scenes + {n_vids} motion bridges) for {total_dur/60:.2f} min...", flush=True)

    def render_segment(item):
        idx, kind, src_p, dur, seg_out = item
        frames = max(30, int(round(dur * 30)))
        fade_out_st = max(0.0, dur - 0.85)
        if kind == "img":
            if idx == 0:
                z_expr = f"1.000+0.032*(on/{frames})"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = "ih/2-(ih/zoom/2)"
            elif idx % 2 == 1:
                z_expr = f"1.005+0.055*(on/{frames})"
                x_expr = f"(iw-iw/zoom)*(0.45+0.10*(on/{frames}))"
                y_expr = "ih/2-(ih/zoom/2)"
            else:
                z_expr = f"1.060-0.055*(on/{frames})"
                x_expr = f"(iw-iw/zoom)*(0.55-0.10*(on/{frames}))"
                y_expr = "ih/2-(ih/zoom/2)"
            vf = (
                f"scale=2160:1215:force_original_aspect_ratio=increase,crop=2160:1215,"
                f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s=1920x1080:fps=30,"
                f"fade=t=in:st=0:d=0.85,fade=t=out:st={fade_out_st:.2f}:d=0.85,format=yuv420p"
            )
            cmd = ["ffmpeg", "-y", "-v", "error", "-threads", "2", "-i", str(src_p), "-vf", vf,
                   "-t", f"{dur:.3f}", "-r", "30", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                   "-f", "mpegts", str(seg_out)]
        else:
            vf = (
                f"setpts=PTS/0.625,fps=30,"
                f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                f"fade=t=in:st=0:d=0.85,fade=t=out:st={fade_out_st:.2f}:d=0.85,format=yuv420p"
            )
            cmd = ["ffmpeg", "-y", "-v", "error", "-threads", "2", "-i", str(src_p), "-vf", vf,
                   "-t", f"{dur:.3f}", "-r", "30", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                   "-f", "mpegts", str(seg_out)]
        subprocess.run(cmd, check=True)
        if idx % 5 == 0 or idx == len(tasks) - 1:
            print(f"  [{ver_name}] Segment {idx+1}/{len(tasks)} done ({kind}: {src_p.name}, {dur:.1f}s) | elapsed={(time.time()-t0)/60:.1f}m", flush=True)

    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(render_segment, tasks))

    concat_txt = SEG_DIR / "concat.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    backdrop_mp4 = WORK / f"{ver_name}_backdrop.mp4"
    sh(f"ffmpeg -y -v error -f concat -safe 0 -i '{concat_txt}' -c copy '{backdrop_mp4}'")
    shutil.rmtree(SEG_DIR, ignore_errors=True)

    # 4. Render & immediately upload 3 proof stills for visual Tamil-glyph + framing QA!
    for tag_p, ts_p in [("intro_20s", 20.0), ("wife_balamatha_45s", 45.0), ("mid_200s", 200.0)]:
        proof_jpg = OUT_DIR / f"proof_{ver_name}_{tag_p}.jpg"
        sh(
            f"ffmpeg -y -v error -ss {ts_p:.2f} -i '{backdrop_mp4}' -i '{overlay_png}' "
            f"-filter_complex \"[0:v][1:v]overlay=0:0,subtitles='{ass_path}':fontsdir='/usr/local/share/fonts'[v]\" "
            f"-map '[v]' -frames:v 1 -q:v 2 '{proof_jpg}'"
        )
        sh(f"rclone copy '{proof_jpg}' '{GDRIVE_ROOT}/proof_stills/' --drive-use-trash=false")
    print(f"[{ver_name}] PROOF_STILLS_UPLOADED | elapsed={(time.time()-t0)/60:.1f}m", flush=True)

    # 5. Final 1080p30 master encode with overlay + HarfBuzz Tamil ASS lyrics + muted 2.8s Logo Video intro + FLAC->AAC 256k audio
    out_name = f"Abirami_Anthathi_100_Stanzas_{ver_name}_1080p_Master.mp4"
    final_mp4 = OUT_DIR / out_name
    t_m0 = time.time()
    if logo_clip and logo_clip.exists():
        fcomplex = (
            f"[2:v]trim=0:2.8,setpts=PTS-STARTPTS,fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
            f"format=yuva420p,fade=t=out:st=2.0:d=0.8:alpha=1[logo];"
            f"[0:v][1:v]overlay=0:0,subtitles='{ass_path}':fontsdir='/usr/local/share/fonts'[main];"
            f"[main][logo]overlay=0:0:eof_action=pass,format=yuv420p[vout]"
        )
        cmd = [
            "ffmpeg", "-y", "-v", "warning",
            "-i", str(backdrop_mp4), "-i", str(overlay_png), "-i", str(logo_clip), "-i", str(audio_flac),
            "-filter_complex", fcomplex, "-map", "[vout]", "-map", "3:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-r", "30", "-g", "30", "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
            "-shortest", "-movflags", "+faststart", str(final_mp4)
        ]
    else:
        fcomplex = f"[0:v][1:v]overlay=0:0,subtitles='{ass_path}':fontsdir='/usr/local/share/fonts',format=yuv420p[vout]"
        cmd = [
            "ffmpeg", "-y", "-v", "warning",
            "-i", str(backdrop_mp4), "-i", str(overlay_png), "-i", str(audio_flac),
            "-filter_complex", fcomplex, "-map", "[vout]", "-map", "2:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-r", "30", "-g", "30", "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
            "-shortest", "-movflags", "+faststart", str(final_mp4)
        ]
    print(f"[{ver_name}] Encoding final 1080p master...", flush=True)
    subprocess.run(cmd, check=True)
    backdrop_mp4.unlink(missing_ok=True)
    audio_flac.unlink(missing_ok=True)

    sz_mb = final_mp4.stat().st_size / (1024 * 1024)
    out_dur = ffprobe_dur(final_mp4)
    print(f"[{ver_name}] MASTER READY: {out_name} | {out_dur/60:.2f} min | {sz_mb:.1f} MB | final_encode={(time.time()-t_m0)/60:.1f}m", flush=True)

    sh(f"rclone copy '{final_mp4}' '{GDRIVE_ROOT}/' --drive-use-trash=false --transfers 2")
    link = subprocess.check_output(f"rclone link '{GDRIVE_ROOT}/{out_name}'", shell=True).decode().strip()
    print(f"VIDEO_DRIVE_LINK {out_name} => {link}", flush=True)
    print(f"ABIRAMI_CLOUD_VIDEO_DONE_{ver_name}", flush=True)


if __name__ == "__main__":
    main()

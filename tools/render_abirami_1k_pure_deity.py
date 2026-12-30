#!/usr/bin/env python3
"""Pure-Abirami-Amman Animated Darshan 1080p30 Builder — ONE Full Stanza (4 Lines) at a Time.
- ZERO humans / wife / Bala-Matha — ONLY 8 pure Thirukkadaiyur Abirami Amman temple animation clips
  (abirami_01, 02, 03, 05, 06, 07, 08, 09_kavacham — excluding abirami_04).
- Pre-renders ONE seamless ~4.4-min 1080p30 slow-motion (60%) crossfaded darshan loop, then burns
  HarfBuzz-shaped (ass=...:shaping=complex, Spacing=0) ONE-STANZA-AT-A-TIME 24K gold Tamil lyrics
  across 52 parallel segments + stream-copy concat + AAC 256k mux!
- Total GitHub Actions runtime: ~8–12 minutes per 81-min 1080p30 film!
"""
import argparse
import concurrent.futures
import json
import math
import os
import random
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageDraw

W, H = 1920, 1080


def sh(cmd, check=True):
    print(f"$ {cmd}", flush=True)
    return subprocess.run(cmd, shell=True, check=check)


def detect_rclone_remote():
    out = subprocess.check_output("rclone listremotes", shell=True).decode().splitlines()
    remotes = [r.strip() for r in out if r.strip()]
    if "gdrive:" in remotes:
        return "gdrive"
    assert remotes, "No rclone remotes found!"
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
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    # Soft bottom devotional scrim for 4-line stanza card (unobstructed face/crown!)
    for y in range(700, H):
        t = (y - 700) / float(H - 700)
        a = int(round(215 * (t ** 1.35)))
        for x in range(W):
            px[x, y] = (8, 4, 14, a)
    # Subtle top gradient for notch pill
    for y in range(0, 70):
        t = 1.0 - (y / 70.0)
        a = int(round(65 * (t ** 1.6)))
        for x in range(W):
            px[x, y] = (8, 4, 14, a)

    draw = ImageDraw.Draw(img)
    pill_w, pill_h, r = 340, 44, 22
    x0, x1 = (W - pill_w) // 2, (W + pill_w) // 2
    fill_glass = (255, 255, 255, 138)
    draw.rectangle([x0, 0, x1, pill_h - r], fill=fill_glass)
    draw.rectangle([x0 + r, pill_h - r, x1 - r, pill_h], fill=fill_glass)
    draw.pieslice([x0, pill_h - 2 * r, x0 + 2 * r, pill_h], 90, 180, fill=fill_glass)
    draw.pieslice([x1 - 2 * r, pill_h - 2 * r, x1, pill_h], 0, 90, fill=fill_glass)
    for dy in range(r):
        dx = int(round(r - math.sqrt(max(0.0, r * r - (r - dy) * (r - dy)))))
        if dx > 0:
            draw.line([(x0 - dx, dy), (x0, dy)], fill=fill_glass)
            draw.line([(x1, dy), (x1 + dx, dy)], fill=fill_glass)
    draw.line([(x0 + r, pill_h), (x1 - r, pill_h)], fill=(255, 255, 255, 185), width=1)

    if logo_png.exists():
        wm = Image.open(logo_png).convert("RGBA")
        nh = 46
        nw = int(round(wm.width * (nh / float(wm.height))))
        wm = wm.resize((nw, nh), Image.LANCZOS)
        img.alpha_composite(wm, (W - nw - 18, H - nh - 18))
    img.save(out_png)


def build_stanza_ass(stanzas, seg_start, seg_dur, out_ass: Path, title_ta="அபிராமி அந்தாதி"):
    seg_end = seg_start + seg_dur
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: NotchTitle,Noto Sans Tamil,26,&H00160D09,&H00160D09,&H55FFFFFF,&H00000000,-1,0,0,0,100,100,0,0,1,1.0,0.0,8,40,40,9,1
Style: StanzaLabel,Noto Sans Tamil,24,&H00D8F3FF,&H00D8F3FF,&H00100820,&HA0000000,-1,0,0,0,100,100,0,0,1,2.4,2.0,2,100,100,236,1
Style: StanzaBody,Noto Sans Tamil,36,&H0040DCFF,&H0040DCFF,&H000A0A22,&HB0000000,-1,0,0,0,100,100,0,0,1,3.2,3.0,2,110,110,38,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 2,0:00:00.00,{ass_time(seg_dur)},NotchTitle,,0,0,0,,{title_ta}
"""
    ev = [header.rstrip()]
    for st in stanzas:
        s0, s1 = float(st["start"]), float(st["end"])
        if s1 <= seg_start or s0 >= seg_end:
            continue
        ls0 = max(0.0, s0 - seg_start)
        ls1 = min(seg_dur, s1 - seg_start)
        if ls1 <= ls0 + 0.15:
            continue
        lines_clean = [str(x).replace("{", "").replace("}", "").replace("`", "").strip() for x in st["lines"]]
        lines_clean = [x for x in lines_clean if x]
        if not lines_clean:
            continue
        # Handle >4 lines gently by scaling font down slightly if needed (keeps card clean inside bottom scrim!)
        n_lines = len(lines_clean)
        label = str(st.get("label", "")).replace("{", "").replace("}", "").strip()
        fsize_tag = ""
        margin_v_lbl = 236
        if n_lines >= 5:
            fsize_tag = "{\\fs30}"
            margin_v_lbl = 248
        elif n_lines <= 2:
            fsize_tag = "{\\fs40}"
            margin_v_lbl = 160
        elif n_lines == 3:
            fsize_tag = "{\\fs38}"
            margin_v_lbl = 198
        fad_in = 320 if s0 >= seg_start - 0.1 else 0
        fad_out = 320 if s1 <= seg_end + 0.1 else 0
        body = f"{{\\fad({fad_in},{fad_out})}}{fsize_tag}" + "\\N".join(lines_clean)
        ev.append(f"Dialogue: 1,{ass_time(ls0)},{ass_time(ls1)},StanzaBody,,0,0,0,,{body}")
        if label:
            ev.append(f"Dialogue: 1,{ass_time(ls0)},{ass_time(ls1)},StanzaLabel,,0,0,{margin_v_lbl},,{{\\fad({fad_in},{fad_out})}}{label}")
    out_ass.write_text("\n".join(ev) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["Version1", "Version2"])
    args = ap.parse_args()
    ver = args.version
    t0 = time.time()

    remote = detect_rclone_remote()
    GDRIVE_ROOT = f"{remote}:GuruKulaDesam/Assets/Devotional_Abhirami_Anthadhi"
    GDRIVE_MASTERS = f"{GDRIVE_ROOT}/Masters_1K_Golden"
    GDRIVE_ASSETS = f"{GDRIVE_ROOT}/render_assets"
    GDRIVE_BRIDGES = f"{remote}:GuruKulaDesam/Assets/Devotional_Abirami_Anthathi_Kalaiyatha_Kalviyum_2027/thirukkadaiyur_abirami_amman_8_videos/videos"
    GDRIVE_KAVACHAM = f"{remote}:GuruKulaDesam/Assets/Devotional_Abirami_Anthathi_Kalaiyatha_Kalviyum_2027/abirami_golden_kavacham_16x9/abirami_golden_kavacham_16x9_10s_1080p.mp4"
    GDRIVE_LOGOS = f"{remote}:Logo Videos"

    WORK = Path(f"/tmp/abirami_pure_{ver}")
    VID_DIR = WORK / "clips"
    ASSET_DIR = WORK / "assets"
    LOOP_DIR = WORK / "loop"
    SEG_DIR = WORK / "segs"
    OUT_DIR = WORK / "out"
    for d in (WORK, VID_DIR, ASSET_DIR, LOOP_DIR, SEG_DIR, OUT_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Install bundled NotoSansTamil TTFs + assert HarfBuzz shaping=complex!
    sh(f"rclone copy '{GDRIVE_ASSETS}' '{ASSET_DIR}' --transfers 8")
    sh(f"sudo mkdir -p /usr/local/share/fonts && sudo cp -f '{ASSET_DIR}'/NotoSansTamil-*.ttf /usr/local/share/fonts/ && sudo fc-cache -f -v")
    fl = subprocess.check_output("fc-list :lang=ta family", shell=True).decode()
    assert "Tamil" in fl, "FATAL: Tamil fonts missing!"
    ass_help = subprocess.check_output("ffmpeg -hide_banner -h filter=ass", shell=True).decode()
    assert "shaping" in ass_help and "complex" in ass_help, "FATAL: ffmpeg ass filter missing shaping=complex!"
    print("Verified Tamil fonts + ffmpeg ass shaping=complex", flush=True)

    # 2. Pull ONLY the 8 PURE Abirami Amman animation clips (ZERO wife, ZERO Bala-Matha, ZERO abirami_04!)
    sh(f"rclone copy '{GDRIVE_BRIDGES}' '{VID_DIR}' --include 'abirami_*.mp4' --exclude 'abirami_04.mp4' --transfers 8")
    sh(f"rclone copyto '{GDRIVE_KAVACHAM}' '{VID_DIR}/abirami_09_kavacham.mp4'")

    if ver == "Version1":
        order = [
            "abirami_09_kavacham.mp4", "abirami_01.mp4", "abirami_02.mp4", "abirami_03.mp4",
            "abirami_05.mp4", "abirami_06.mp4", "abirami_07.mp4", "abirami_08.mp4",
        ]
    else:
        order = [
            "abirami_01.mp4", "abirami_06.mp4", "abirami_08.mp4", "abirami_09_kavacham.mp4",
            "abirami_07.mp4", "abirami_05.mp4", "abirami_02.mp4", "abirami_03.mp4",
        ]

    # 3. Build ONE seamless ~4.4-min pure-Abirami slow-motion (60% speed) 1080p30 loop (8 forward + 8 reversed-alternate for zero abrupt jumps!)
    print(f"[{ver}] Building seamless pure-Abirami 1080p30 sacred darshan cycle...", flush=True)
    cycle_parts = []
    # Forward slowed pass (each 10s -> 16.5s) + gentle fade in/out -> seamless concat
    for i, name in enumerate(order):
        src_p = VID_DIR / name
        assert src_p.exists(), f"Missing pure deity clip: {src_p}"
        out_p = LOOP_DIR / f"c_{i:02d}.ts"
        # Smooth 60% speed (PTS/0.60), gentle 1.0s fade transitions
        vf = (
            "setpts=PTS/0.60,fps=30,"
            "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,"
            "fade=t=in:st=0:d=0.9,fade=t=out:st=15.6:d=0.9,format=yuv420p"
        )
        sh(f"ffmpeg -y -v error -i '{src_p}' -vf \"{vf}\" -t 16.5 -r 30 -g 30 -an -c:v libx264 -preset fast -crf 20 -f mpegts '{out_p}'")
        cycle_parts.append(out_p)
    # Second half: reversed gentle ping-pong feel on 4 hero clips (kavacham, 01, 06, 08) for variety
    for j, name in enumerate(["abirami_09_kavacham.mp4", "abirami_01.mp4", "abirami_06.mp4", "abirami_08.mp4"]):
        src_p = VID_DIR / name
        out_p = LOOP_DIR / f"cr_{j:02d}.ts"
        vf = (
            "reverse,setpts=PTS/0.60,fps=30,"
            "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,"
            "fade=t=in:st=0:d=0.9,fade=t=out:st=15.6:d=0.9,format=yuv420p"
        )
        sh(f"ffmpeg -y -v error -i '{src_p}' -vf \"{vf}\" -t 16.5 -r 30 -g 30 -an -c:v libx264 -preset fast -crf 20 -f mpegts '{out_p}'")
        cycle_parts.append(out_p)

    cycle_txt = LOOP_DIR / "cycle.txt"
    cycle_txt.write_text("\n".join(f"file '{p}'" for p in cycle_parts) + "\n", encoding="utf-8")
    cycle_mp4 = WORK / "pure_abirami_cycle.mp4"
    sh(f"ffmpeg -y -v error -f concat -safe 0 -i '{cycle_txt}' -c copy -movflags +faststart '{cycle_mp4}'")
    cycle_dur = ffprobe_dur(cycle_mp4)
    print(f"[{ver}] Built seamless pure-Abirami loop: {cycle_dur:.2f}s ({len(cycle_parts)} clips)", flush=True)

    # 4. Pull audio master + stanza-aligned JSON + overlay + optional logo intro
    overlay_png = WORK / "overlay_1080p.png"
    build_overlay_png(ASSET_DIR / "GuruKulaDesam.png", overlay_png)

    logo_clip = None
    try:
        logo_list = subprocess.check_output(f"rclone lsf '{GDRIVE_LOGOS}' --include '*.mp4'", shell=True).decode().splitlines()
        logo_mp4s = sorted([x.strip() for x in logo_list if x.strip().endswith(".mp4")])
        if logo_mp4s:
            random.seed(2027 + (1 if ver == "Version1" else 2))
            pick = random.choice(logo_mp4s)
            logo_clip = ASSET_DIR / "logo_intro.mp4"
            sh(f"rclone copyto '{GDRIVE_LOGOS}/{pick}' '{logo_clip}'")
    except Exception as e:
        print(f"Logo intro skipped: {e}", flush=True)

    audio_flac = WORK / f"{ver}.flac"
    stanzas_json = WORK / f"stanzas_{ver.lower()}.json"
    sh(f"rclone copyto '{GDRIVE_MASTERS}/Abirami_Anthathi_100_Stanzas_{ver}_Master.flac' '{audio_flac}'")
    sh(f"rclone copyto '{GDRIVE_MASTERS}/stanzas_{ver.lower()}_whisper_aligned.json' '{stanzas_json}'")

    total_dur = ffprobe_dur(audio_flac)
    stanzas = json.loads(stanzas_json.read_text(encoding="utf-8"))

    # 5. Render in 28 parallel ~3-min segments using -stream_loop -1 on the pre-built pure-Abirami cycle!
    seg_len = 180.0
    n_segs = int(math.ceil(total_dur / seg_len))
    tasks = []
    concat_lines = []
    for i in range(n_segs):
        s_start = i * seg_len
        s_dur = min(seg_len, total_dur - s_start)
        seg_ass = SEG_DIR / f"seg_{i:02d}.ass"
        seg_out = SEG_DIR / f"seg_{i:02d}.ts"
        build_stanza_ass(stanzas, s_start, s_dur, seg_ass, title_ta="அபிராமி அந்தாதி")
        tasks.append((i, s_start, s_dur, seg_ass, seg_out))
        concat_lines.append(f"file '{seg_out}'")

    print(f"[{ver}] Rendering {n_segs} parallel segments (4 workers) | total={total_dur/60:.2f} min...", flush=True)

    def render_seg(item):
        i, s_start, s_dur, seg_ass, seg_out = item
        # Offset seamlessly into the looping pure-Abirami cycle
        loop_ss = s_start % cycle_dur
        if i == 0 and logo_clip and logo_clip.exists():
            fc = (
                f"[0:v][1:v]overlay=0:0,ass='{seg_ass}':shaping=complex:fontsdir='/usr/local/share/fonts'[main];"
                f"[2:v]trim=0:2.8,setpts=PTS-STARTPTS,fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                f"format=yuva420p,fade=t=out:st=2.0:d=0.8:alpha=1[logo];"
                f"[main][logo]overlay=0:0:eof_action=pass,format=yuv420p[vout]"
            )
            cmd = [
                "ffmpeg", "-y", "-v", "error", "-threads", "2",
                "-stream_loop", "-1", "-ss", f"{loop_ss:.3f}", "-i", str(cycle_mp4),
                "-i", str(overlay_png), "-i", str(logo_clip),
                "-filter_complex", fc, "-map", "[vout]",
                "-t", f"{s_dur:.3f}", "-r", "30", "-g", "30", "-an",
                "-c:v", "libx264", "-preset", "superfast", "-crf", "21",
                "-f", "mpegts", str(seg_out)
            ]
        else:
            fc = f"[0:v][1:v]overlay=0:0,ass='{seg_ass}':shaping=complex:fontsdir='/usr/local/share/fonts',format=yuv420p[vout]"
            cmd = [
                "ffmpeg", "-y", "-v", "error", "-threads", "2",
                "-stream_loop", "-1", "-ss", f"{loop_ss:.3f}", "-i", str(cycle_mp4),
                "-i", str(overlay_png),
                "-filter_complex", fc, "-map", "[vout]",
                "-t", f"{s_dur:.3f}", "-r", "30", "-g", "30", "-an",
                "-c:v", "libx264", "-preset", "superfast", "-crf", "21",
                "-f", "mpegts", str(seg_out)
            ]
        subprocess.run(cmd, check=True)
        if i in (0, 1, 14):
            pf = OUT_DIR / f"proof_pure_{ver}_seg{i:02d}.jpg"
            ss_pf = "25.0" if i == 0 else "15.0"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", ss_pf, "-i", str(seg_out), "-frames:v", "1", "-q:v", "2", str(pf)], check=True)
            subprocess.run(["rclone", "copy", str(pf), f"{GDRIVE_ROOT}/proof_stills/", "--drive-use-trash=false"], check=False)
        print(f"  [{ver}] seg {i+1}/{n_segs} done ({time.time()-t0:.0f}s elapsed)", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(render_seg, tasks))

    # 6. Stream-copy concat + mux lossless FLAC -> crisp 256k AAC
    concat_txt = WORK / "concat.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    out_mp4 = OUT_DIR / f"Abirami_Anthathi_100_Stanzas_{ver}_PureDeity_1080p_Master.mp4"
    print(f"[{ver}] Concatenating + muxing AAC 256k -> {out_mp4.name}...", flush=True)
    sh(
        f"ffmpeg -y -v warning -f concat -safe 0 -i '{concat_txt}' -i '{audio_flac}' "
        f"-map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart '{out_mp4}'"
    )
    out_dur = ffprobe_dur(out_mp4)
    out_sz = out_mp4.stat().st_size
    print(f"[{ver}] MASTER_READY: {out_mp4.name} | {out_dur/60:.2f} min | {out_sz/1e9:.2f} GB", flush=True)

    # 7. Upload directly to Google Drive (429-resilient)
    sh(
        f"rclone copyto '{out_mp4}' '{GDRIVE_ROOT}/{out_mp4.name}' "
        f"--drive-use-trash=false --drive-chunk-size 64M --tpslimit 4 --retries 12 --retries-sleep 45s --low-level-retries 10"
    )
    link = subprocess.check_output(f"rclone link '{GDRIVE_ROOT}/{out_mp4.name}'", shell=True).decode().strip()
    print(f"[{ver}] DRIVE_LINK={link}", flush=True)
    print(f"[{ver}] PURE_DEITY_ALL_DONE total_elapsed={time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()

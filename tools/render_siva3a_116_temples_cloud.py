#!/usr/bin/env python3
"""Render 'Namachivaya Vaazhga 3A Golden' (27.82 min, 1080p30) on GitHub Actions:
- Starts FIRST with #1 Thiruvannamalai (Arunachala Hill), then #2-#108 Indian above-surface hill/mountain Shiva temples,
  then #109-#116 world mountain Shiva temples (ZERO caves, ZERO family cast, ONLY Lord Shiva + devotees & children).
- Top-center curved 50%-glass white notch pill: 'திருவாசகம்: சிவபுராணம்'
- Subtle top-left golden pill showing the exact current mountain temple in crisp Tamil!
- Bottom HarfBuzz-shaped (ass=...:shaping=complex, Spacing=0) 24K gold canonical 95-line Sivapuranam stanza cards,
  synced directly to real Whisper word timestamps with chorus resets & blank gaps during instrumental interludes!
- Bottom-right GuruKulaDesam.png watermark + muted 2.8s Logo Video intro + zero edge spectrum waves/bars.
"""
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
    # Gentle bottom scrim for crisp 24K gold Tamil stanza cards (leaves temples & devotees unobstructed!)
    for y in range(730, H):
        t = (y - 730) / float(H - 730)
        a = int(round(205 * (t ** 1.35)))
        for x in range(W):
            px[x, y] = (6, 4, 12, a)
    # Soft top fade for notch pill + subtle temple badge
    for y in range(0, 82):
        t = 1.0 - (y / 82.0)
        a = int(round(85 * (t ** 1.5)))
        for x in range(W):
            px[x, y] = (6, 4, 12, a)

    draw = ImageDraw.Draw(img)
    # Top-center curved 50%-glass white notch pill
    pill_w, pill_h, r = 420, 46, 23
    x0, x1 = (W - pill_w) // 2, (W + pill_w) // 2
    fill_glass = (255, 255, 255, 134)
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


def build_temple_ass(cards, seg_start, seg_dur, temple_badge: str, out_ass: Path, title_ta="திருவாசகம்: சிவபுராணம்"):
    seg_end = seg_start + seg_dur
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: NotchTitle,Noto Sans Tamil,25,&H00160D09,&H00160D09,&H55FFFFFF,&H00000000,-1,0,0,0,100,100,0,0,1,1.0,0.0,8,40,40,10,1
Style: TempleBadge,Noto Sans Tamil,22,&H0048DCFF,&H0048DCFF,&H00080A18,&HA0000000,-1,0,0,0,100,100,0,0,3,8,0,7,24,40,16,1
Style: StanzaLabel,Noto Sans Tamil,23,&H00D8F3FF,&H00D8F3FF,&H00100820,&HA0000000,-1,0,0,0,100,100,0,0,1,2.3,1.8,2,100,100,224,1
Style: StanzaBody,Noto Sans Tamil,36,&H0040DCFF,&H0040DCFF,&H000A0A22,&HB0000000,-1,0,0,0,100,100,0,0,1,3.2,3.0,2,100,100,34,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 2,0:00:00.00,{ass_time(seg_dur)},NotchTitle,,0,0,0,,{title_ta}
Dialogue: 2,0:00:00.00,{ass_time(seg_dur)},TempleBadge,,0,0,0,,{{\\fad(450,450)}}{temple_badge}
"""
    ev = [header.rstrip()]
    for st in cards:
        s0, s1 = float(st["start"]), float(st["end"])
        if s1 <= seg_start or s0 >= seg_end:
            continue
        ls0 = max(0.0, s0 - seg_start)
        ls1 = min(seg_dur, s1 - seg_start)
        if ls1 <= ls0 + 0.15:
            continue
        lines_clean = [str(x).replace("{", "").replace("}", "").strip() for x in st["lines"] if str(x).strip()]
        if not lines_clean:
            continue
        n_lines = len(lines_clean)
        label = str(st.get("label", "")).replace("{", "").replace("}", "").strip()
        fsize_tag = ""
        mv_lbl = 228
        if n_lines == 1:
            fsize_tag = "{\\fs42}"
            mv_lbl = 104
        elif n_lines == 2:
            fsize_tag = "{\\fs40}"
            mv_lbl = 148
        elif n_lines == 3:
            fsize_tag = "{\\fs38}"
            mv_lbl = 188
        fad_in = 280 if s0 >= seg_start - 0.1 else 0
        fad_out = 280 if s1 <= seg_end + 0.1 else 0
        body = f"{{\\fad({fad_in},{fad_out})}}{fsize_tag}" + "\\N".join(lines_clean)
        ev.append(f"Dialogue: 1,{ass_time(ls0)},{ass_time(ls1)},StanzaBody,,0,0,0,,{body}")
        if label:
            ev.append(f"Dialogue: 1,{ass_time(ls0)},{ass_time(ls1)},StanzaLabel,,0,0,{mv_lbl},,{{\\fad({fad_in},{fad_out})}}{label}")
    out_ass.write_text("\n".join(ev) + "\n", encoding="utf-8")


def main():
    t0 = time.time()
    GDRIVE_BASE = "gdrive:GuruKulaDesam/Assets/Devotional_Siva_Puranam_2027/Namachivaya_Vaazhga_3A_Golden"
    GDRIVE_ASSETS = "gdrive:GuruKulaDesam/Assets/Devotional_Abhirami_Anthadhi/render_assets"
    GDRIVE_LOGOS = "gdrive:Logo Videos"

    WORK = Path("/tmp/siva3a_cloud")
    IMG_DIR = WORK / "scenes"
    ASSET_DIR = WORK / "assets"
    SEG_DIR = WORK / "segs"
    OUT_DIR = WORK / "out"
    for d in (WORK, IMG_DIR, ASSET_DIR, SEG_DIR, OUT_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Fonts + HarfBuzz complex shaping check
    sh(f"rclone copy '{GDRIVE_ASSETS}' '{ASSET_DIR}' --transfers 8")
    sh(f"sudo mkdir -p /usr/local/share/fonts && sudo cp -f '{ASSET_DIR}'/NotoSansTamil-*.ttf /usr/local/share/fonts/ && sudo fc-cache -f -v")
    fl = subprocess.check_output("fc-list :lang=ta family", shell=True).decode()
    assert "Tamil" in fl, "FATAL: Tamil fonts missing!"
    ass_help = subprocess.check_output("ffmpeg -hide_banner -h filter=ass", shell=True).decode()
    assert "shaping" in ass_help and "complex" in ass_help, "FATAL: ffmpeg missing ass shaping=complex!"

    # 2. Pull FLAC, manifest, stanza JSON, and ALL 116 bespoke 2.7K scenes!
    audio_flac = WORK / "Namachivaya_Vaazhga_3A_Golden.flac"
    temples_json = WORK / "temples_116.json"
    stanzas_json = WORK / "siva3a_stanzas_aligned.json"
    sh(f"rclone copyto '{GDRIVE_BASE}/Namachivaya_Vaazhga_3A_Golden.flac' '{audio_flac}'")
    sh(f"rclone copyto '{GDRIVE_BASE}/temples_116.json' '{temples_json}'")
    sh(f"rclone copyto '{GDRIVE_BASE}/siva3a_stanzas_aligned.json' '{stanzas_json}'")
    sh(f"rclone copy '{GDRIVE_BASE}/scenes_16x9' '{IMG_DIR}' --transfers 16")

    temples = json.loads(temples_json.read_text(encoding="utf-8"))
    stanzas = json.loads(stanzas_json.read_text(encoding="utf-8"))
    total_dur = ffprobe_dur(audio_flac)

    # Keep strictly ordered available scenes (#1 Thiruvannamalai ALWAYS first!)
    present = []
    for t in temples:
        p = IMG_DIR / f"temple_{t['idx']:03d}.jpg"
        if p.exists() and p.stat().st_size > 40_000:
            present.append((t, p))
    assert len(present) >= 100 and present[0][0]["idx"] == 1, f"Missing hero/temples! count={len(present)}"
    print(f"Loaded {len(present)} unique above-surface mountain temples | audio={total_dur/60:.2f} min", flush=True)

    # Optional muted 2.8s logo intro
    logo_clip = None
    try:
        logos = sorted([x.strip() for x in subprocess.check_output(f"rclone lsf '{GDRIVE_LOGOS}' --include '*.mp4'", shell=True).decode().splitlines() if x.strip().endswith(".mp4")])
        if logos:
            random.seed(202701)
            logo_clip = ASSET_DIR / "logo_intro.mp4"
            sh(f"rclone copyto '{GDRIVE_LOGOS}/{random.choice(logos)}' '{logo_clip}'")
    except Exception as e:
        print(f"Logo intro skipped: {e}", flush=True)

    overlay_png = WORK / "overlay_1080p.png"
    build_overlay_png(ASSET_DIR / "GuruKulaDesam.png", overlay_png)

    # 3. Assign calm opening duration for #1 Thiruvannamalai (28.0s!) + even ~14.2s across remaining temples
    n_t = len(present)
    open_dur = 28.0
    other_dur = (total_dur - open_dur) / max(1, n_t - 1)
    tasks = []
    concat_lines = []
    t_cursor = 0.0
    for i, (meta, img_p) in enumerate(present):
        dur = open_dur if i == 0 else other_dur
        if i == n_t - 1:
            dur = max(6.0, total_dur - t_cursor)
        idx = meta["idx"]
        if idx <= 108:
            badge = f"{idx}/108 • {meta['title_ta']}"
        else:
            badge = f"உலக மலை {idx-108}/8 • {meta['title_ta']}"
        seg_ass = SEG_DIR / f"seg_{i:03d}.ass"
        seg_out = SEG_DIR / f"seg_{i:03d}.ts"
        build_temple_ass(stanzas, t_cursor, dur, badge, seg_ass)
        tasks.append((i, img_p, t_cursor, dur, seg_ass, seg_out))
        concat_lines.append(f"file '{seg_out}'")
        t_cursor += dur

    print(f"Rendering {len(tasks)} temple segments (4 parallel workers) | #1={open_dur:.1f}s, others={other_dur:.2f}s each...", flush=True)

    def render_seg(item):
        i, img_p, t_start, dur, seg_ass, seg_out = item
        frames = max(30, int(round(dur * 30)))
        fade_out_st = max(0.0, dur - 0.75)
        if i == 0:
            z_expr = f"1.000+0.032*(on/{frames})"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        elif i % 2 == 1:
            z_expr = f"1.005+0.050*(on/{frames})"
            x_expr = f"(iw-iw/zoom)*(0.44+0.12*(on/{frames}))"
            y_expr = "ih/2-(ih/zoom/2)"
        else:
            z_expr = f"1.055-0.050*(on/{frames})"
            x_expr = f"(iw-iw/zoom)*(0.56-0.12*(on/{frames}))"
            y_expr = "ih/2-(ih/zoom/2)"

        base_vf = (
            f"[0:v]scale=2160:1215:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:1215,"
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s=1920x1080:fps=30,"
            f"fade=t=in:st=0:d=0.75,fade=t=out:st={fade_out_st:.2f}:d=0.75[bg]"
        )
        if i == 0 and logo_clip and logo_clip.exists():
            fc = (
                f"{base_vf};"
                f"[bg][1:v]overlay=0:0,ass='{seg_ass}':shaping=complex:fontsdir='/usr/local/share/fonts'[main];"
                f"[2:v]trim=0:2.8,setpts=PTS-STARTPTS,fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                f"format=yuva420p,fade=t=out:st=2.0:d=0.8:alpha=1[logo];"
                f"[main][logo]overlay=0:0:eof_action=pass,format=yuv420p[vout]"
            )
            cmd = [
                "ffmpeg", "-y", "-v", "error", "-threads", "2",
                "-i", str(img_p), "-i", str(overlay_png), "-i", str(logo_clip),
                "-filter_complex", fc, "-map", "[vout]",
                "-t", f"{dur:.3f}", "-r", "30", "-g", "30", "-an",
                "-c:v", "libx264", "-preset", "superfast", "-crf", "20",
                "-f", "mpegts", str(seg_out)
            ]
        else:
            fc = f"{base_vf};[bg][1:v]overlay=0:0,ass='{seg_ass}':shaping=complex:fontsdir='/usr/local/share/fonts',format=yuv420p[vout]"
            cmd = [
                "ffmpeg", "-y", "-v", "error", "-threads", "2",
                "-i", str(img_p), "-i", str(overlay_png),
                "-filter_complex", fc, "-map", "[vout]",
                "-t", f"{dur:.3f}", "-r", "30", "-g", "30", "-an",
                "-c:v", "libx264", "-preset", "superfast", "-crf", "20",
                "-f", "mpegts", str(seg_out)
            ]
        subprocess.run(cmd, check=True)
        if i in (0, 1, 31, 79, 108):
            pf = OUT_DIR / f"proof_siva3a_seg{i:03d}.jpg"
            ss_pf = "14.5" if i == 0 else "7.0"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", ss_pf, "-i", str(seg_out), "-frames:v", "1", "-q:v", "2", str(pf)], check=True)
            subprocess.run(["rclone", "copy", str(pf), f"{GDRIVE_BASE}/proof_stills/", "--drive-use-trash=false"], check=False)
        if i % 10 == 0 or i == len(tasks) - 1:
            print(f"  [{i+1}/{len(tasks)}] rendered ({time.time()-t0:.0f}s elapsed)", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(render_seg, tasks))

    # 4. Stream-copy concat + mux lossless FLAC -> 256k AAC
    concat_txt = WORK / "concat.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    out_mp4 = OUT_DIR / "Namachivaya_Vaazhga_3A_Golden_108_MountainTemples_1080p_Master.mp4"
    sh(
        f"ffmpeg -y -v warning -f concat -safe 0 -i '{concat_txt}' -i '{audio_flac}' "
        f"-map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart '{out_mp4}'"
    )
    out_dur = ffprobe_dur(out_mp4)
    print(f"MASTER_READY: {out_mp4.name} | {out_dur/60:.2f} min | {out_mp4.stat().st_size/1e9:.2f} GB", flush=True)

    # 5. Direct cloud-to-Drive upload (429-resilient)
    sh(
        f"rclone copyto '{out_mp4}' '{GDRIVE_BASE}/{out_mp4.name}' "
        f"--drive-use-trash=false --drive-chunk-size 64M --tpslimit 4 --retries 12 --retries-sleep 45s --low-level-retries 10"
    )
    # Also copy right into parent folder alongside the original WAV for Rule 1.6 same-folder invariant!
    sh(f"rclone copyto '{out_mp4}' 'gdrive:GuruKulaDesam/Assets/Devotional_Siva_Puranam_2027/{out_mp4.name}' --drive-use-trash=false --drive-chunk-size 64M --tpslimit 4 --retries 8")
    link = subprocess.check_output(f"rclone link '{GDRIVE_BASE}/{out_mp4.name}'", shell=True).decode().strip()
    print(f"DRIVE_LINK={link}", flush=True)
    print(f"SIVA3A_RENDER_ALL_DONE total={time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()

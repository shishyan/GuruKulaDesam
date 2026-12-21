#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build & Apply Regional YouTube Channel Branding (`@gurukuladesh` & `@gurukuladesham`)
====================================================================================
Mimics Tamil `@guru-kula-desam` (`UCPqB1A_WzpLJec6q69BOO3Q`) channel branding:
  1. Edge-to-edge green-ringed `1024x1024` PNG profile logos on solid `#000000`
     (`GurukulaDesh_Channel_Logo_1024.png` & `GurukulaDesham_Channel_Logo_1024.png`)
     + `288x288` transparent RGBA video watermarks (`*_Watermark_288.png`).
  2. `2560x1440` (`< 5 MB`) sacred sunrise Ganesha-in-water channel banners
     (`GurukulaDesh_Channel_Banner_2560x1440.jpg` & `GurukulaDesham_Channel_Banner_2560x1440.jpg`)
     generated via `gflow-headless` (`nano2` 16:9 + `2k` upscale) with Ganesha's face & ears
     centered cleanly inside YouTube's `1546x423` mobile & `2560x423` desktop safe strip.
  3. Applies Banner, Profile Picture, and Video Watermark live on YouTube Studio
     (`studio.youtube.com/channel/<CID>/editing/profile`) via cloned `nagaraj957`
     headless Chrome CDP + `DOM.setFileInputFiles`.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

BRAND_DIR = Path("/home/shishyan/GitHub/GuruKulaDesam/data/brand/regional_logos")
DRIVE_BRAND_DIR = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/GuruKulaDesam/Regional_Channels/Brand_Logos")
SCRATCH_DIR = Path("/home/shishyan/.gemini/antigravity/brain/3a18e770-b018-4096-92ea-ada2b02d75d7/scratch/yt_branding_ref")
TAMIL_REF_BANNER = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/GuruKulaDesam/Assets/GuruKulaDesam_Profile_5120x2880.png")

CHANNELS = {
    "hi": {
        "handle": "@gurukuladesh",
        "channel_id": "UCcXkGJTnuIt6vvxLuHHnvSw",
        "src_logo": BRAND_DIR / "GurukulaDesh_Hindi_1024.png",
        "out_logo": BRAND_DIR / "GurukulaDesh_Channel_Logo_1024.png",
        "out_watermark": BRAND_DIR / "GurukulaDesh_Watermark_288.png",
        "out_banner": BRAND_DIR / "GurukulaDesh_Channel_Banner_2560x1440.jpg",
        "banner_prompt": (
            "Ultra-cinematic macro devotional photograph of an ancient dark bronze and black-stone "
            "Lord Ganesha murti with subtle Shaiva sacred tilak emerging serenely from calm rippling "
            "sacred Ganga river water at dawn, warm coral-saffron and rose-gold sunrise sky with a "
            "soft glowing sun orb in the upper right sky, shallow depth-of-field bokeh, Ganesha face "
            "and ears centered cleanly in the middle horizontal band of the 16:9 frame, photorealistic, "
            "no text, no letters, no watermark"
        ),
    },
    "te": {
        "handle": "@gurukuladesham",
        "channel_id": "UClZW0b1C8ff-ripxIkxmAkw",
        "src_logo": BRAND_DIR / "GurukulaDesham_Telugu_1024.png",
        "out_logo": BRAND_DIR / "GurukulaDesham_Channel_Logo_1024.png",
        "out_watermark": BRAND_DIR / "GurukulaDesham_Watermark_288.png",
        "out_banner": BRAND_DIR / "GurukulaDesham_Channel_Banner_2560x1440.jpg",
        "banner_prompt": (
            "Ultra-cinematic macro devotional photograph of an antique South Indian dark panchaloha "
            "bronze Lord Vinayaka Ganesha murti with fine chiseled crown and sacred vibhuti-kumkuma "
            "tilak emerging serenely from tranquil temple pushkarini Godavari water ripples at golden "
            "coral dawn, warm saffron-coral sunrise sky with a soft glowing sun orb in the upper right "
            "sky, shallow depth-of-field bokeh, Ganesha face and ears centered cleanly in the middle "
            "horizontal band of the 16:9 frame, photorealistic, no text, no letters, no watermark"
        ),
    },
}


def build_youtube_profile_logo_and_watermark(src_png: Path, out_logo_1024: Path, out_wm_288: Path) -> None:
    """Crop tightly to the green ring on solid #000000 for edge-to-edge YouTube circular avatar."""
    im = Image.open(src_png).convert("RGBA")
    arr = np.array(im)
    rgb = arr[:, :, :3].astype(np.float32)
    g_dom = rgb[:, :, 1] - np.maximum(rgb[:, :, 0], rgb[:, :, 2])
    ys, xs = np.where(g_dom > 35.0)
    w, h = im.size
    cx = float(np.median(xs)) if len(xs) > 100 else w * 0.5
    cy = float(np.median(ys)) if len(ys) > 100 else h * 0.5
    dists = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
    r_green = float(np.percentile(dists, 99.5)) if len(dists) > 100 else w * 0.44

    # Composite onto solid black and crop tightly to r_green * 1.015 so green ring touches circle edge
    black_bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
    comp = Image.alpha_composite(black_bg, im).convert("RGB")
    half = int(round(r_green * 1.015))
    x0 = max(0, int(round(cx)) - half)
    y0 = max(0, int(round(cy)) - half)
    x1 = min(w, int(round(cx)) + half)
    y1 = min(h, int(round(cy)) + half)
    cropped = comp.crop((x0, y0, x1, y1)).resize((1024, 1024), Image.Resampling.LANCZOS)
    out_logo_1024.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(out_logo_1024, "PNG", optimize=True)

    wm = im.resize((288, 288), Image.Resampling.LANCZOS)
    wm.save(out_wm_288, "PNG", optimize=True)
    print(
        f"[Logo] Built {out_logo_1024.name} ({out_logo_1024.stat().st_size // 1024} KB) "
        f"& {out_wm_288.name} ({out_wm_288.stat().st_size // 1024} KB)",
        flush=True,
    )


def generate_banner_gflow(prompt: str, out_banner_jpg: Path, profile: str = "default") -> None:
    """Generate 16:9 nano2 image + 2k upscale via gflow-headless and save 2560x1440 JPEG (<5MB)."""
    if out_banner_jpg.exists() and out_banner_jpg.stat().st_size > 150_000:
        with Image.open(out_banner_jpg) as im:
            if im.size == (2560, 1440):
                print(f"[Banner] Reusing existing {out_banner_jpg.name} (2560x1440)", flush=True)
                return

    env = os.environ.copy()
    env["GFLOW_CLI_UPDATE_CHECK"] = "0"
    with tempfile.TemporaryDirectory(prefix="gflow_banner_") as tmp_s:
        tmp_dir = Path(tmp_s)
        raw_dir = tmp_dir / "raw"
        up_dir = tmp_dir / "up"
        raw_dir.mkdir(parents=True, exist_ok=True)
        up_dir.mkdir(parents=True, exist_ok=True)

        cmd_t2i = [
            "gflow-headless", "image", "t2i", prompt,
            "--aspect", "16:9",
            "--model", "nano2",
            "--out", str(raw_dir),
            "-o", "json",
        ]
        if profile and profile != "default":
            cmd_t2i.extend(["--profile", profile])
        res = subprocess.run(cmd_t2i, env=env, capture_output=True, text=True, timeout=300)
        if res.returncode != 0:
            raise RuntimeError(f"gflow-headless t2i failed rc={res.returncode}: {(res.stderr or res.stdout)[:400]}")

        media_id = None
        m = re.search(r'"media_id"\s*:\s*"([0-9a-fA-F-]{36})"', res.stdout or "")
        if m:
            media_id = m.group(1)

        src_file: Path | None = None
        if media_id:
            cmd_up = [
                "gflow-headless", "image", "upscale", media_id,
                "--scale", "2k",
                "--out", str(up_dir),
            ]
            if profile and profile != "default":
                cmd_up.extend(["--profile", profile])
            up_res = subprocess.run(cmd_up, env=env, capture_output=True, text=True, timeout=300)
            if up_res.returncode == 0:
                cands = sorted(up_dir.rglob("*.jpg")) + sorted(up_dir.rglob("*.png"))
                if cands:
                    src_file = cands[0]

        if src_file is None:
            cands = sorted(raw_dir.rglob("*.jpg")) + sorted(raw_dir.rglob("*.png"))
            if not cands:
                raise RuntimeError(f"No image file produced in {raw_dir}")
            src_file = cands[0]

        with Image.open(src_file) as im:
            framed = ImageOps.fit(im.convert("RGB"), (2560, 1440), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        out_banner_jpg.parent.mkdir(parents=True, exist_ok=True)
        for q in (94, 90, 85):
            framed.save(out_banner_jpg, "JPEG", quality=q, optimize=True)
            if out_banner_jpg.stat().st_size <= 5_000_000:
                break
        print(f"[Banner] Saved {out_banner_jpg.name} (2560x1440, {out_banner_jpg.stat().st_size // 1024} KB)", flush=True)


def build_safezone_proof_sheet(out_proof: Path) -> None:
    """Create visual QA sheet comparing Tamil live banner+avatar vs Hindi & Telugu."""
    rows = []
    specs = [
        ("Tamil @guru-kula-desam (LIVE)", SCRATCH_DIR / "gkd_tamil_banner_tv_2560.jpg", SCRATCH_DIR / "gkd_tamil_avatar_live.jpg"),
        ("Hindi @gurukuladesh", CHANNELS["hi"]["out_banner"], CHANNELS["hi"]["out_logo"]),
        ("Telugu @gurukuladesham", CHANNELS["te"]["out_banner"], CHANNELS["te"]["out_logo"]),
    ]
    row_h = 360
    canvas = Image.new("RGB", (1600, row_h * 3), (18, 18, 24))
    draw = ImageDraw.Draw(canvas)
    for idx, (label, b_path, a_path) in enumerate(specs):
        y0 = idx * row_h
        # Left: 640x360 TV banner with 1546x423 & 2560x423 safe-zone guides
        tv = ImageOps.fit(Image.open(b_path).convert("RGB"), (640, 360), method=Image.Resampling.LANCZOS)
        canvas.paste(tv, (0, y0))
        # Safe zone in 640x360: y = 360*(509/1440)=127..233, mobile x = 640*(507/2560)=127..513
        draw.rectangle([0, y0 + 127, 639, y0 + 233], outline=(255, 215, 0), width=2)
        draw.rectangle([127, y0 + 127, 513, y0 + 233], outline=(0, 255, 140), width=2)

        # Middle: Desktop strip crop (640x106)
        b_full = Image.open(b_path).convert("RGB")
        bw, bh = b_full.size
        strip = b_full.crop((0, int(bh * 0.353), bw, int(bh * 0.647))).resize((640, 106), Image.Resampling.LANCZOS)
        canvas.paste(strip, (660, y0 + 127))
        draw.text((660, y0 + 24), label, fill=(255, 255, 255))
        draw.text((660, y0 + 95), "Desktop Banner Crop (2560x423)", fill=(200, 200, 200))

        # Right: Circular avatar preview (240x240)
        av = Image.open(a_path).convert("RGB").resize((240, 240), Image.Resampling.LANCZOS)
        mask = Image.new("L", (240, 240), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 239, 239], fill=255)
        canvas.paste(av, (1330, y0 + 60), mask)

    out_proof.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_proof, "JPEG", quality=92)
    print(f"[QA Proof] Saved {out_proof}", flush=True)


def _click_dialog_done_and_wait(page: Any) -> bool:
    for _ in range(15):
        clicked = page.evaluate("""() => {
            function walk(root) {
                for (const el of root.querySelectorAll('*')) {
                    if (el.shadowRoot && walk(el.shadowRoot)) return true;
                    if (el.tagName === 'BUTTON' || el.tagName === 'YTCP-BUTTON') {
                        const t = (el.innerText || '').trim();
                        const aria = (el.getAttribute('aria-label') || '').trim();
                        if (t === 'Done' || t === 'DONE' || aria === 'Done') {
                            const r = el.getBoundingClientRect();
                            if (r.width > 0 && r.height > 0 && !el.hasAttribute('disabled')) {
                                el.click();
                                return true;
                            }
                        }
                    }
                }
                return false;
            }
            return walk(document.body);
        }""")
        if clicked:
            page.wait_for_timeout(2000)
            return True
        page.wait_for_timeout(600)
    return False


def apply_branding_in_studio(lang: str) -> None:
    from playwright.sync_api import sync_playwright

    spec = CHANNELS[lang]
    cid = spec["channel_id"]
    url = f"https://studio.youtube.com/channel/{cid}/editing/profile"

    src_root = Path("/home/shishyan/.local/share/gflow-cli/profile_nagaraj957")
    exclude_dirs = {
        "Cache", "Code Cache", "GPUCache", "GrShaderCache", "ShaderCache",
        "DawnGraphiteCache", "DawnWebGPUCache", "BrowserMetrics", "Crashpad",
        "Service Worker", "IndexedDB", "File System", "component_crx_cache",
        "extensions_crx_cache", "optimization_guide_model_store",
    }
    tmp_profile = Path(tempfile.mkdtemp(prefix=f"yt_brand_apply_{lang}_"))
    chrome_proc = None
    try:
        for fname in ("Local State", "First Run"):
            fp = src_root / fname
            if fp.exists():
                shutil.copy2(fp, tmp_profile / fname)
        shutil.copytree(
            src_root / "Default",
            tmp_profile / "Default",
            symlinks=True,
            ignore=lambda _s, names: [n for n in names if n in exclude_dirs or n.startswith("Singleton")],
            ignore_dangling_symlinks=True,
            dirs_exist_ok=True,
        )
        for sp in glob.glob(str(tmp_profile / "Singleton*")):
            Path(sp).unlink(missing_ok=True)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]

        chrome_proc = subprocess.Popen([
            "/opt/google/chrome/google-chrome",
            "--headless=new",
            "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
            f"--remote-debugging-port={port}",
            "--remote-allow-origins=*",
            f"--user-data-dir={tmp_profile}",
            "--profile-directory=Default",
            "--window-size=1920,1080",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "about:blank",
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        cdp_url = f"http://127.0.0.1:{port}"
        for _ in range(25):
            try:
                urllib.request.urlopen(f"{cdp_url}/json/version", timeout=1).read()
                break
            except Exception:
                time.sleep(0.4)

        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(cdp_url)
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            print(f"[Studio {lang}] Opening {url}...", flush=True)
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(8000)

            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")

            def find_file_inputs() -> list[tuple[int, str]]:
                doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})
                found: list[tuple[int, str]] = []
                def walk(n: dict[str, Any]) -> None:
                    if n.get("nodeName") == "INPUT":
                        attrs = n.get("attributes", [])
                        amap = {attrs[i]: attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}
                        if amap.get("type") == "file":
                            found.append((n["nodeId"], amap.get("class", "")))
                    for c in n.get("children", []):
                        walk(c)
                    for sr in n.get("shadowRoots", []):
                        walk(sr)
                walk(doc["root"])
                return found

            inputs = find_file_inputs()
            print(f"[Studio {lang}] Found {len(inputs)} file inputs: {inputs}", flush=True)
            if len(inputs) < 3:
                raise RuntimeError(f"Expected 3 file inputs (banner, profile, watermark), got {inputs}")

            # 1. Banner (first input#file-selector)
            cdp.send("DOM.setFileInputFiles", {"files": [str(spec["out_banner"].resolve())], "nodeId": inputs[0][0]})
            _click_dialog_done_and_wait(page)
            print(f"[Studio {lang}] Banner attached", flush=True)

            # 2. Profile Picture (second input#file-selector)
            inputs = find_file_inputs()
            cdp.send("DOM.setFileInputFiles", {"files": [str(spec["out_logo"].resolve())], "nodeId": inputs[1][0]})
            _click_dialog_done_and_wait(page)
            print(f"[Studio {lang}] Profile picture attached", flush=True)

            # 3. Video Watermark (third input#file-selector)
            inputs = find_file_inputs()
            cdp.send("DOM.setFileInputFiles", {"files": [str(spec["out_watermark"].resolve())], "nodeId": inputs[2][0]})
            _click_dialog_done_and_wait(page)
            print(f"[Studio {lang}] Video watermark attached", flush=True)

            # Click Publish
            page.wait_for_timeout(1500)
            pub_ok = page.evaluate("""() => {
                const btn = document.querySelector('ytcp-button#publish-button');
                if (btn && !btn.hasAttribute('disabled') && btn.getAttribute('aria-disabled') !== 'true') {
                    btn.click();
                    return true;
                }
                return false;
            }""")
            if not pub_ok:
                page.screenshot(path=str(SCRATCH_DIR / f"studio_pub_disabled_{lang}.png"))
                raise RuntimeError(f"Publish button disabled for {lang}")

            page.wait_for_timeout(7000)
            page.screenshot(path=str(SCRATCH_DIR / f"studio_after_publish_{lang}.png"))
            print(f"[Studio {lang}] Published branding live!", flush=True)

            # Verify public channel page
            pub_url = f"https://www.youtube.com/{spec['handle']}"
            page.goto(pub_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)
            page.screenshot(path=str(SCRATCH_DIR / f"public_channel_{lang}.png"))
            print(f"[Public {lang}] Captured {pub_url}", flush=True)
    finally:
        if chrome_proc:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=5)
        shutil.rmtree(tmp_profile, ignore_errors=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--apply-only", action="store_true")
    ap.add_argument("--profile", default="default")
    args = ap.parse_args()

    if not args.apply_only:
        for lang, spec in CHANNELS.items():
            build_youtube_profile_logo_and_watermark(spec["src_logo"], spec["out_logo"], spec["out_watermark"])
            generate_banner_gflow(spec["banner_prompt"], spec["out_banner"], profile=args.profile)
        build_safezone_proof_sheet(SCRATCH_DIR / "regional_branding_safezone_proof.jpg")

    if not args.build_only:
        for lang in ("hi", "te"):
            apply_branding_in_studio(lang)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Batch-publish the 133 categorized Thirukkural Adhikaram posts (10 kurals each)
to @guru-kula-desam via Chrome CDP (127.0.0.1:9225), ensuring 2 images per post.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aalaya_vishesham_daily_series import publish_slot_live  # noqa: E402
from publish_daily_gkd_community_post import publish_via_cdp  # noqa: E402

OUT_ROOT = Path.home() / "GoogleDrive_GuruKulaDesam" / "Assets" / "thirukkural-1330-categorized"
INDEX_JSON = OUT_ROOT / "THIRUKKURAL_1330_INDEX.json"
RECEIPTS_JSON = OUT_ROOT / "published_batches.json"
LEGACY_POSTS_ROOT = Path.home() / "GoogleDrive_GuruKulaDesam" / "Assets" / "thirukkural-133-posts"
CLOUD_ARTWORK_POOL = Path("/tmp/gkd_editorial_artworks_pool")


def _ensure_cloud_artwork_pool() -> list[Path]:
    if not CLOUD_ARTWORK_POOL.exists() or len(list(CLOUD_ARTWORK_POOL.glob("*.jpg"))) < 2:
        CLOUD_ARTWORK_POOL.mkdir(parents=True, exist_ok=True)
        if shutil.which("rclone"):
            subprocess.run(
                [
                    "rclone",
                    "copy",
                    "gdrive:GuruKulaDesam/Assets/tamil-daily-life/gkd_editorial_artworks_pool",
                    str(CLOUD_ARTWORK_POOL),
                    "--transfers",
                    "8",
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
    return sorted(CLOUD_ARTWORK_POOL.glob("*.jpg"))


def ensure_two_images(entry: dict) -> list[Path]:
    ch = entry["ch"]
    ch_name = entry["chName"]
    paal = entry["paal"]
    img_dir = OUT_ROOT / "images" / f"ch_{ch:03d}"
    img_dir.mkdir(parents=True, exist_ok=True)

    images: list[Path] = []
    legacy_img = LEGACY_POSTS_ROOT / f"ch_{ch:03d}" / f"thirukkural_ch_{ch:03d}.jpg"
    if legacy_img.exists() and legacy_img.stat().st_size > 30_000:
        images.append(legacy_img)

    env = os.environ.copy()
    env["GFLOW_CLI_LEASE_WAIT_SECONDS"] = "300"

    prompts = [
        f"Photorealistic South Indian classical Tamil temple and sage Thiruvalluvar meditating by palm-leaf manuscripts, representing Thirukkural chapter {ch} ({ch_name} in {paal}), warm golden morning light, pure artwork with zero text or UI icons",
        f"Photorealistic serene South Indian courtyard with glowing brass oil lamps, lotus flowers, and ancient stone carvings symbolizing {ch_name} ({paal}), rich sacred atmosphere, pure artwork with zero text or UI icons",
    ]

    if shutil.which("gflow-headless"):
        for idx, prompt in enumerate(prompts, start=1):
            if len(images) >= 2:
                break
            out_file = img_dir / f"gflow_{idx:02d}.jpg"
            if out_file.exists() and out_file.stat().st_size > 30_000:
                images.append(out_file)
                continue
            cmd = [
                "gflow-headless", "image", "t2i",
                "--profile", "nagaraj957",
                prompt,
                "--aspect", "1:1",
                "--model", "nano-pro",
                "--out-file", str(out_file),
            ]
            res = subprocess.run(cmd, env=env, capture_output=True, text=True)
            if res.returncode == 0 and out_file.exists() and out_file.stat().st_size > 30_000:
                images.append(out_file)
            else:
                print(f"  [Warn Ch {ch:03d}] gflow image {idx} failed: {res.stderr[:200]}", flush=True)
    else:
        for idx in (1, 2):
            if len(images) >= 2:
                break
            cached = img_dir / f"gflow_{idx:02d}.jpg"
            if cached.exists() and cached.stat().st_size > 30_000:
                images.append(cached)

    if len(images) < 2:
        pool_imgs = _ensure_cloud_artwork_pool()
        if pool_imgs:
            offsets = ((ch * 2) % len(pool_imgs), (ch * 2 + 31) % len(pool_imgs))
            for slot_idx, src_idx in enumerate(offsets, start=1):
                if len(images) >= 2:
                    break
                dst = img_dir / f"gflow_{slot_idx:02d}.jpg"
                if not dst.exists() or dst.stat().st_size <= 30_000:
                    shutil.copy2(pool_imgs[src_idx], dst)
                if dst not in images:
                    images.append(dst)

    return images[:2]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=5)
    parser.add_argument("--start-ch", type=int, default=1)
    parser.add_argument("--end-ch", type=int, default=133)
    parser.add_argument("--cloud-headless", action="store_true")
    parser.add_argument("--storage-state", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cloud_mode = args.cloud_headless or os.environ.get("GITHUB_ACTIONS") == "true"
    entries = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
    receipts = json.loads(RECEIPTS_JSON.read_text(encoding="utf-8")) if RECEIPTS_JSON.exists() else {}

    pending_entries = [
        e for e in entries
        if args.start_ch <= e["ch"] <= args.end_ch and str(e["ch"]) not in receipts
    ]
    if not pending_entries:
        print(f"All chapters already published ({len(receipts)}/133).")
        return

    if cloud_mode:
        if not args.storage_state or not Path(args.storage_state).exists():
            print("[Thirukkural Cloud Notice] GKD_YT_STORAGE_STATE_B64 missing; exiting cleanly.")
            return
        from playwright.sync_api import sync_playwright

        posted_this_run = 0
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
            ctx = browser.new_context(
                storage_state=args.storage_state,
                viewport={"width": 1600, "height": 1050},
                user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
            )
            page = ctx.new_page()
            page.set_default_timeout(35000)
            try:
                for entry in pending_entries:
                    if posted_this_run >= args.batch_size:
                        break
                    ch = entry["ch"]
                    post_path = OUT_ROOT / entry["rel_path"]
                    post_text = post_path.read_text(encoding="utf-8").strip()
                    images = ensure_two_images(entry)
                    if not images:
                        print(f"[Skip Ch {ch:03d}] No images available", flush=True)
                        continue

                    print(f"[Ch {ch:03d}/133] Cloud publishing with {len(images)} images...", flush=True)
                    pkg = {
                        "post_text": post_text,
                        "images": images,
                        "meta": {"date": f"ch_{ch:03d}", "slot_key": f"thirukkural_{ch:03d}"},
                    }
                    try:
                        url = publish_slot_live(page, pkg, dry_run=args.dry_run)
                    except Exception as exc:
                        print(f"[Thirukkural Cloud Yield] Stopping cleanly on Ch {ch:03d}: {exc}", flush=True)
                        break
                    if "accounts.google.com" in page.url or "ServiceLogin" in page.url:
                        print("[Thirukkural Cloud Yield] YouTube session redirected to login; stopping cleanly.", flush=True)
                        break

                    receipts[str(ch)] = {
                        "ch": ch,
                        "chName": entry["chName"],
                        "url": url,
                        "images": [str(pth) for pth in images],
                    }
                    if not args.dry_run:
                        RECEIPTS_JSON.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

                    posted_this_run += 1
                    print(f"  -> Published Ch {ch:03d}: {url}", flush=True)
                    time.sleep(5)
            finally:
                browser.close()
        print(f"Batch complete: {posted_this_run} posts published this run ({len(receipts)}/133 total).")
        return

    posted_this_run = 0
    for entry in pending_entries:
        ch = entry["ch"]
        post_path = OUT_ROOT / entry["rel_path"]
        post_text = post_path.read_text(encoding="utf-8").strip()
        images = ensure_two_images(entry)
        if not images:
            print(f"[Skip Ch {ch:03d}] No images available", flush=True)
            continue

        print(f"[Ch {ch:03d}/133] Publishing with {len(images)} images...", flush=True)
        url = publish_via_cdp(post_text, images, dry_run=args.dry_run)
        receipts[str(ch)] = {
            "ch": ch,
            "chName": entry["chName"],
            "url": url,
            "images": [str(p) for p in images],
        }
        if not args.dry_run:
            RECEIPTS_JSON.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        posted_this_run += 1
        print(f"  -> Published Ch {ch:03d}: {url}", flush=True)
        if posted_this_run >= args.batch_size:
            break
        time.sleep(5)

    print(f"Batch complete: {posted_this_run} posts published this run ({len(receipts)}/133 total).")


if __name__ == "__main__":
    main()

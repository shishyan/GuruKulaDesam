#!/usr/bin/env python3
"""
Guru Kula Desam — Headless Chrome Scroll-Budget, Nav Consistency & JS Error Auditor
Asserts across all user-facing pages:
  1. Zero runtime JavaScript pageerror exceptions
  2. Unified top navigation (.gkd-site-nav) present
  3. Scroll height strictly <= max_scrolls (default 4.5x at 1440x900; warns > 3.0x)
  4. Root index.html <title> == "குரு குல தேசம்"
"""

import argparse
import glob
import http.server
import os
import shutil
import socketserver
import sys
import threading
from playwright.sync_api import sync_playwright


class QuietStaticHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, directory=None, **kwargs):
        super().__init__(*args, directory=directory, **kwargs)

    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description="Audit Guru Kula Desam pages for scroll height, nav shell, and JS errors.")
    parser.add_argument("--site-dir", default="/home/shishyan/GitHub/Shishyan/GuruKulaDesam/site")
    parser.add_argument("--screenshots-dir", default="")
    parser.add_argument("--max-scrolls", type=float, default=4.5)
    args = parser.parse_args()

    site_dir = os.path.abspath(args.site_dir)
    assert os.path.isdir(site_dir), f"Site directory not found: {site_dir}"
    if args.screenshots_dir:
        os.makedirs(args.screenshots_dir, exist_ok=True)

    chrome_path = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    assert chrome_path, "Headless Chrome/Chromium binary not found in PATH"

    html_files = sorted(
        os.path.basename(p)
        for p in glob.glob(os.path.join(site_dir, "*.html"))
        if not os.path.basename(p).startswith("embed_")
        and os.path.basename(p) not in ("404.html", "review_quality.html", "googleeefd1eca5906f88d.html")
    )

    handler = lambda *a, **kw: QuietStaticHandler(*a, directory=site_dir, **kw)
    results = []
    js_errors = []
    failures = []

    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=chrome_path, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            cur_file = [""]
            page.on("pageerror", lambda err: js_errors.append((cur_file[0], str(err))))

            for fn in html_files:
                cur_file[0] = fn
                page.goto(f"http://127.0.0.1:{port}/{fn}", wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(300)
                h = page.evaluate("() => Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)")
                scrolls = round(h / 900.0, 2)
                nav_cnt = page.locator(".gkd-site-nav").count()
                title = page.title()

                if fn == "index.html" and title != "குரு குல தேசம்":
                    failures.append(f"index.html title mismatch: '{title}'")
                if nav_cnt < 1:
                    failures.append(f"{fn} missing .gkd-site-nav")
                if scrolls > args.max_scrolls:
                    failures.append(f"{fn} exceeds scroll budget: {scrolls}x > {args.max_scrolls}x")

                results.append((scrolls, h, nav_cnt, fn))
                if args.screenshots_dir:
                    page.screenshot(path=os.path.join(args.screenshots_dir, f"{fn[:-5]}.png"), full_page=True)

            browser.close()
        httpd.shutdown()

    results.sort(reverse=True)
    print(f"=== GURU KULA DESAM AUDIT ({len(results)} pages @ 1440x900) ===")
    for scrolls, h, nav_cnt, fn in results:
        status = "FAIL" if scrolls > args.max_scrolls or nav_cnt < 1 else ("WARN" if scrolls > 3.0 else "OK  ")
        print(f"{status} | {scrolls:4.2f}x ({h:4d}px) | nav={nav_cnt} | {fn}")

    if js_errors:
        for fn, err in js_errors:
            failures.append(f"JS error on {fn}: {err}")

    if failures:
        print("\n[AUDIT FAILED]:")
        for fl in failures:
            print("  -", fl)
        sys.exit(1)

    print("\n[AUDIT PASSED] 0 JS errors, unified nav on all pages, all pages within scroll budget.")


if __name__ == "__main__":
    main()

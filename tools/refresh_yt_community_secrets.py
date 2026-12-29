#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Headless YouTube Community Post Session Health Check, SMTP Alert & 1-Command Secret Refresher
=============================================================================================
1. `--check-cloud --channel <GKD|TDL> --storage-state <path>`:
   Verifies in GitHub Actions that the restored Playwright `storage_state` is still signed in
   with an active Community Post composer (`ytd-backstage-post-dialog-renderer`).
   If the cookie ever expires (~60–90 days), immediately emails `YPP_AUDIT_EMAIL_TO` via SMTP
   while 30+ days of pre-scheduled posts continue publishing uninterrupted, and tells you the
   single command (`python3 tools/refresh_yt_community_secrets.py --refresh-local`) to refresh!

2. `--refresh-local` (default when run on local workstation):
   Clones Chrome `Profile 2` headlessly (zero window pop-up!), exports fresh lean gzip+base64
   `storage_state` cookies for BOTH `@guru-kula-desam` and `@TamilDailyLife`, and updates
   `GKD_YT_STORAGE_STATE_B64` & `TAMILDAILYLIFE_YT_STORAGE_STATE_B64` in `shishyan/GuruKulaDesam`.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import os
import smtplib
import subprocess
import sys
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

KEEP_DOMAINS = ("youtube.com", "google.com", "googleusercontent.com", "gstatic.com", "ytimg.com")
CHANNEL_URLS = {
    "GKD": ("@guru-kula-desam", "https://www.youtube.com/channel/UCPqB1A_WzpLJec6q69BOO3Q/posts", "GKD_YT_STORAGE_STATE_B64"),
    "TDL": ("@TamilDailyLife", "https://www.youtube.com/channel/UCDdEZ6CPCr6tIzWdDY9mzxg/posts", "TAMILDAILYLIFE_YT_STORAGE_STATE_B64"),
    "INF": ("@influenzian", "https://studio.youtube.com/channel/UCcJFqC7z0f-ARNcJadKiKpQ", "INFLUENZIAN_YT_STORAGE_STATE_B64"),
    "KG": ("@karmicgenie", "https://www.youtube.com/channel/UCmixCKV4uTv3wIp634IRLXg/posts", "KARMICGENIE_YT_STORAGE_STATE_B64"),
    "DESH": ("@gurukuladesh", "https://www.youtube.com/channel/UCcXkGJTnuIt6vvxLuHHnvSw/posts", "GURUKULADESH_YT_STORAGE_STATE_B64"),
    "DESHAM": ("@gurukuladesham", "https://www.youtube.com/channel/UClZW0b1C8ff-ripxIkxmAkw/posts", "GURUKULADESHAM_YT_STORAGE_STATE_B64"),
}


def send_expiry_alert_email(channel_label: str, secret_name: str, reason: str, force_email: bool = False) -> None:
    if not force_email and datetime.now(timezone.utc).weekday() != 6:
        print(
            f"[Alert Throttled] Skipping expiry email for {channel_label} (weekly cadence: Sundays UTC only).",
            flush=True,
        )
        return

    smtp_host = os.environ.get("YPP_AUDIT_SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.environ.get("YPP_AUDIT_SMTP_PORT", "587").strip() or "587")
    smtp_user = os.environ.get("YPP_AUDIT_SMTP_USER", "").strip()
    smtp_pass = os.environ.get("YPP_AUDIT_SMTP_PASSWORD", "").strip()
    email_to = os.environ.get("YPP_AUDIT_EMAIL_TO", smtp_user).strip()
    email_from = os.environ.get("YPP_AUDIT_EMAIL_FROM", smtp_user).strip()

    if not (smtp_user and smtp_pass and email_to):
        print("[Alert Notice] SMTP secrets not set; skipping email alert.", flush=True)
        return

    run_url = (
        f"https://github.com/{os.environ.get('GITHUB_REPOSITORY', 'shishyan/GuruKulaDesam')}"
        f"/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
    )
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"[Action Needed Within 30 Days] Refresh YouTube Community Post Cookie for {channel_label}"
    msg["From"] = email_from
    msg["To"] = email_to

    html = f"""
    <div style="font-family:system-ui,-apple-system,sans-serif;max-width:640px;padding:20px;border:1px solid #e5e7eb;border-radius:12px;">
      <h2 style="color:#b45309;margin-top:0;">YouTube Community Post Session Needs Refresh ({channel_label})</h2>
      <p>Your <strong>31-day pre-scheduled Community Post buffer is still active on YouTube Cloud</strong> (zero immediate gap),
      but GitHub Actions detected that <code>{secret_name}</code> needs a fresh cookie to keep topping up future days:</p>
      <pre style="background:#fef3c7;padding:12px;border-radius:8px;white-space:pre-wrap;">{reason}</pre>
      <p><strong>1-Command Fix on Workstation:</strong></p>
      <pre style="background:#111827;color:#f9fafb;padding:14px;border-radius:8px;">/home/shishyan/GuruKulaDesam_Local/.venv/bin/python /home/shishyan/GitHub/GuruKulaDesam/tools/refresh_yt_community_secrets.py --refresh-local</pre>
      <p style="font-size:13px;color:#6b7280;">GitHub Actions Run: <a href="{run_url}">{run_url}</a></p>
    </div>
    """
    msg.attach(MIMEText(html, "html", "utf-8"))
    with smtplib.SMTP(smtp_host, smtp_port, timeout=25) as s:
        s.starttls()
        s.login(smtp_user, smtp_pass)
        s.sendmail(email_from, [email_to], msg.as_string())
    print(f"[Alert Sent] Expiry notification emailed to {email_to}!", flush=True)


def check_cloud_session(channel_key: str, storage_state_path: str) -> int:
    from playwright.sync_api import sync_playwright

    label, posts_url, secret_name = CHANNEL_URLS[channel_key]
    st_file = Path(storage_state_path)
    if not st_file.exists():
        reason = f"Missing storage_state file at {storage_state_path} ({secret_name} empty or not set)."
        print(f"[Session Check FAIL] {reason}", flush=True)
        send_expiry_alert_email(label, secret_name, reason)
        return 1

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = browser.new_context(
            storage_state=str(st_file),
            viewport={"width": 1600, "height": 1050},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
        )
        page = ctx.new_page()
        page.goto(posts_url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4500)
        if channel_key == "INF":
            studio_ok = "UCcJFqC7z0f-ARNcJadKiKpQ" in page.url and page.locator("#create-icon, #upload-icon, ytcp-button#create-icon").count() > 0
            cur_url = page.url
            browser.close()
            if studio_ok:
                print(f"[Session Check OK] {label} ({secret_name}) is signed into YouTube Studio.", flush=True)
                return 0
            reason = f"{label} Studio session check redirected to {cur_url}."
            print(f"[Session Check EXPIRED] {reason}", flush=True)
            send_expiry_alert_email(label, secret_name, reason)
            return 1
        ph = page.locator("#placeholder-area, #simplebox-placeholder").first
        if ph.count() > 0 and ph.is_visible():
            ph.click(no_wait_after=True)
            page.wait_for_timeout(1200)
        avatar_cnt = page.locator("#avatar-btn").count()
        composer_cnt = page.locator("ytd-backstage-post-dialog-renderer").count()
        signin_cnt = page.locator("a[aria-label='Sign in'], ytd-button-renderer a[href*='ServiceLogin']").count()
        browser.close()

    if avatar_cnt > 0 and composer_cnt > 0:
        print(f"[Session Check OK] {label} ({secret_name}) is signed in with active Community Post composer.", flush=True)
        return 0

    reason = f"{label} session check returned avatar={avatar_cnt}, composer={composer_cnt}, sign_in_buttons={signin_cnt}."
    print(f"[Session Check EXPIRED] {reason}", flush=True)
    send_expiry_alert_email(label, secret_name, reason)
    return 1


def _pack_lean_gzip_b64(raw_state_path: Path) -> bytes:
    d = json.loads(raw_state_path.read_text(encoding="utf-8"))
    cookies = [c for c in d.get("cookies", []) if any(dom in (c.get("domain") or "") for dom in KEEP_DOMAINS)]
    origins = [o for o in d.get("origins", []) if "youtube.com" in (o.get("origin") or "")]
    lean_bytes = json.dumps({"cookies": cookies, "origins": origins}, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(gzip.compress(lean_bytes, compresslevel=9))


def refresh_local_secrets(repo: str = "shishyan/GuruKulaDesam") -> None:
    from aalaya_vishesham_daily_series import launch_signed_in_profile2_cdp
    from playwright.sync_api import sync_playwright

    proc, cdp, tmpd = launch_signed_in_profile2_cdp()
    gkd_tmp = Path("/tmp/_refresh_gkd_state.json")
    tdl_tmp = Path("/tmp/_refresh_tdl_state.json")
    try:
        with sync_playwright() as p:
            b = p.chromium.connect_over_cdp(cdp)
            ctx = b.contexts[0]
            page = ctx.new_page()
            page.goto(CHANNEL_URLS["GKD"][1], wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(4000)
            ctx.storage_state(path=str(gkd_tmp))

            page.locator("#avatar-btn").first.click(no_wait_after=True)
            page.wait_for_timeout(1500)
            page.locator("ytd-compact-link-renderer:has-text('Switch account')").first.click(no_wait_after=True)
            page.wait_for_timeout(2500)
            page.locator("ytd-account-item-renderer:has-text('தமிழர்')").first.click(no_wait_after=True)
            page.wait_for_timeout(4500)
            page.goto(CHANNEL_URLS["TDL"][1], wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(4000)
            ctx.storage_state(path=str(tdl_tmp))

        for secret_name, tmp_p in [
            ("GKD_YT_STORAGE_STATE_B64", gkd_tmp),
            ("TAMILDAILYLIFE_YT_STORAGE_STATE_B64", tdl_tmp),
        ]:
            payload = _pack_lean_gzip_b64(tmp_p)
            subprocess.run(["gh", "secret", "set", secret_name, "-R", repo], input=payload, check=True)
            print(f"[Refreshed] Updated {secret_name} in {repo} ({len(payload)} b64 bytes).")
    finally:
        proc.terminate()
        gkd_tmp.unlink(missing_ok=True)
        tdl_tmp.unlink(missing_ok=True)


def refresh_regional_local_secrets(repo: str = "shishyan/GuruKulaDesam") -> None:
    """Headlessly export fresh storage_state cookies for @gurukuladesh (HI) & @gurukuladesham (TE) from profile_nagaraj957."""
    import shutil
    from playwright.sync_api import sync_playwright
    from regional_daily_community_posts import ensure_regional_brand_account, launch_local_nagaraj957_cdp

    proc, cdp, tmp_prof = launch_local_nagaraj957_cdp()
    hi_tmp = Path("/tmp/_refresh_gurukuladesh_state.json")
    te_tmp = Path("/tmp/_refresh_gurukuladesham_state.json")
    try:
        with sync_playwright() as p:
            b = p.chromium.connect_over_cdp(cdp)
            ctx = b.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()

            ensure_regional_brand_account(page, "hi", allow_switch=True)
            ctx.storage_state(path=str(hi_tmp))

            ensure_regional_brand_account(page, "te", allow_switch=True)
            ctx.storage_state(path=str(te_tmp))

        for secret_name, tmp_p in [
            ("GURUKULADESH_YT_STORAGE_STATE_B64", hi_tmp),
            ("GURUKULADESHAM_YT_STORAGE_STATE_B64", te_tmp),
        ]:
            payload = _pack_lean_gzip_b64(tmp_p)
            subprocess.run(["gh", "secret", "set", secret_name, "-R", repo], input=payload, check=True)
            print(f"[Refreshed] Updated {secret_name} in {repo} ({len(payload)} b64 bytes).", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(tmp_prof, ignore_errors=True)
        hi_tmp.unlink(missing_ok=True)
        te_tmp.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-cloud", action="store_true", help="Verify restored session in CI and email alert if expired")
    ap.add_argument("--channel", choices=["GKD", "TDL", "INF", "KG", "DESH", "DESHAM", "REGIONAL", "ALL"], default="GKD")
    ap.add_argument("--storage-state", default="/tmp/gkd_storage_state.json")
    ap.add_argument("--refresh-local", action="store_true", help="Export fresh cookies headlessly & update GitHub secrets")
    ap.add_argument("--repo", default="shishyan/GuruKulaDesam")
    args = ap.parse_args()

    if args.check_cloud:
        raise SystemExit(check_cloud_session(args.channel, args.storage_state))
    if args.channel in ("DESH", "DESHAM", "REGIONAL"):
        refresh_regional_local_secrets(repo=args.repo)
    elif args.channel == "ALL":
        refresh_local_secrets(repo=args.repo)
        refresh_regional_local_secrets(repo=args.repo)
    else:
        refresh_local_secrets(repo=args.repo)


if __name__ == "__main__":
    main()

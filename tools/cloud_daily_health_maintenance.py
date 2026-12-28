#!/usr/bin/env python3
"""
100% Cloud-Hosted Daily Maintenance & Health Digest (GitHub Actions — Zero Local PC Dependency)
-----------------------------------------------------------------------------------------------
Runs daily on ubuntu-latest in shishyan/GuruKulaDesam:
  1. Verifies https://gurukuladesam.org/ + /sitemap.xml + /robots.txt + /manifest.json (HTTP 200 & latency)
  2. Audits all GitHub-Secret YouTube OAuth tokens for invalid_grant / expiration
  3. Pulls live subscriber/view/video counts across all official Guru Kula Desam network channels
  4. Checks failed GitHub Actions workflow runs over the past 24h in GuruKulaDesam & GuruKulaDesam-University
  5. Sends a concise HTML Morning Digest via SMTP (using YPP_AUDIT_SMTP_* secrets)
"""
from __future__ import annotations

import datetime
import json
import os
import smtplib
import time
import urllib.request
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

CHANNELS = {
    "@guru-kula-desam": "UCPqB1A_WzpLJec6q69BOO3Q",
    "@GuruKulaDesam": "UCz4dzcjahGaIb5dZCv32AmA",
    "@GuruKulaDesam2": "UCGUmNzaV_OUFbsNdHJQtaNQ",
    "@TamilDailyLife": "UCDdEZ6CPCr6tIzWdDY9mzxg",
    "@karmicgenie": "UCmixCKV4uTv3wIp634IRLXg",
    "@influenzian": "UCcJFqC7z0f-ARNcJadKiKpQ",
}

SITE_URLS = [
    "https://gurukuladesam.org/",
    "https://gurukuladesam.org/sitemap.xml",
    "https://gurukuladesam.org/robots.txt",
    "https://gurukuladesam.org/manifest.json",
]


def check_site_uptime() -> tuple[list[dict], list[str]]:
    rows, alerts = [], []
    for url in SITE_URLS:
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "GKD-Cloud-Monitor/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                code = r.status
                ms = int((time.time() - t0) * 1000)
                rows.append({"url": url, "code": code, "ms": ms, "ok": code == 200})
                if code != 200:
                    alerts.append(f"Site non-200 ({code}): {url}")
        except Exception as e:
            ms = int((time.time() - t0) * 1000)
            rows.append({"url": url, "code": "ERR", "ms": ms, "ok": False})
            alerts.append(f"Site unreachable ({e}): {url}")
    return rows, alerts


def check_tokens_and_stats() -> tuple[list[str], list[str], dict]:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    ok_toks, bad_toks = [], []
    working_yt = None
    cred_dir = Path("data/credentials")
    if cred_dir.exists():
        for fp in sorted(cred_dir.glob("token*.json")):
            try:
                creds = Credentials.from_authorized_user_file(str(fp))
                if creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                ok_toks.append(fp.name)
                if working_yt is None:
                    working_yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            except Exception as e:
                bad_toks.append(f"{fp.name}: {str(e)[:100]}")

    stats = {}
    if working_yt is not None:
        try:
            ids = ",".join(CHANNELS.values())
            res = working_yt.channels().list(part="snippet,statistics", id=ids).execute()
            by_id = {it["id"]: it for it in res.get("items", [])}
            for handle, cid in CHANNELS.items():
                it = by_id.get(cid, {})
                st = it.get("statistics", {})
                stats[handle] = {
                    "subs": int(st.get("subscriberCount", 0)),
                    "views": int(st.get("viewCount", 0)),
                    "videos": int(st.get("videoCount", 0)),
                }
        except Exception as e:
            bad_toks.append(f"Channel stats query failed: {str(e)[:100]}")
    return ok_toks, bad_toks, stats


def check_recent_failed_workflows() -> list[str]:
    gh_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not gh_token:
        return []
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)
    failures = []
    for repo in ("shishyan/GuruKulaDesam", "shishyan/GuruKulaDesam-University"):
        url = f"https://api.github.com/repos/{repo}/actions/runs?status=failure&per_page=20"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {gh_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "GKD-Cloud-Monitor",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            seen_wf = set()
            for run in data.get("workflow_runs", []):
                created = datetime.datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
                if created < cutoff:
                    continue
                wf = run.get("name", "unknown")
                if wf in seen_wf:
                    continue
                seen_wf.add(wf)
                failures.append(f"{repo} -> {wf} ({run.get('html_url')})")
        except Exception as e:
            failures.append(f"GitHub API check failed for {repo}: {e}")
    return failures


def send_email(subject: str, html_body: str, text_body: str) -> None:
    host = os.environ.get("YPP_AUDIT_SMTP_HOST", "").strip()
    port = int(os.environ.get("YPP_AUDIT_SMTP_PORT", "587") or "587")
    user = os.environ.get("YPP_AUDIT_SMTP_USER", "").strip()
    pwd = os.environ.get("YPP_AUDIT_SMTP_PASSWORD", "").strip()
    sender = os.environ.get("YPP_AUDIT_EMAIL_FROM", user).strip()
    to_raw = os.environ.get("YPP_AUDIT_EMAIL_TO", "nagaraj957@gmail.com").strip()
    if not (host and user and pwd and to_raw):
        print("[EMAIL] SMTP secrets not set; skipping email delivery.")
        return

    recipients = [x.strip() for x in to_raw.split(",") if x.strip()]
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(host, port, timeout=30) as s:
        s.starttls()
        s.login(user, pwd)
        s.sendmail(sender, recipients, msg.as_string())
    print(f"[EMAIL] Sent daily cloud health digest to {recipients}")


def main() -> None:
    now_ist = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
    date_lbl = now_ist.strftime("%Y-%m-%d %H:%M IST")

    site_rows, site_alerts = check_site_uptime()
    ok_toks, bad_toks, stats = check_tokens_and_stats()
    wf_fails = check_recent_failed_workflows()

    alerts = site_alerts + [f"Expired OAuth Secret: {b}" for b in bad_toks] + [f"Failed Cloud Workflow (24h): {w}" for w in wf_fails]

    print(f"=== GKD Cloud Maintenance & Health Digest ({date_lbl}) ===")
    print(f"Site endpoints OK: {sum(1 for r in site_rows if r['ok'])}/{len(site_rows)}")
    print(f"OAuth Tokens: {len(ok_toks)} valid, {len(bad_toks)} expired")
    print(f"Failed Workflows (24h): {len(wf_fails)}")
    for h, st in stats.items():
        print(f"  {h:18s}: {st['subs']:5d} subs | {st['views']:8d} views | {st['videos']:4d} videos")
    for a in alerts:
        print(f"  ALERT: {a}")

    status_tag = f"⚠️ {len(alerts)} Alert(s)" if alerts else "✅ All Healthy"
    subject = f"[GKD Cloud Health] {status_tag} — {now_ist.strftime('%b %d')}"

    ch_rows = "".join(
        f"<tr><td><b>{h}</b></td><td>{st['subs']:,}</td><td>{st['views']:,}</td><td>{st['videos']:,}</td></tr>"
        for h, st in stats.items()
    )
    site_html = "".join(
        f"<li>{'✅' if r['ok'] else '❌'} {r['url']} — HTTP {r['code']} ({r['ms']} ms)</li>"
        for r in site_rows
    )
    alerts_html = (
        "<ul>" + "".join(f"<li style='color:#b91c1c'>{a}</li>" for a in alerts) + "</ul>"
        if alerts
        else "<p style='color:#15803d'>No failures or expired tokens detected.</p>"
    )
    html = f"""
    <div style="font-family:Inter,Arial,sans-serif;max-width:680px;margin:auto">
      <h2>Guru Kula Desam — Daily Cloud Health Digest</h2>
      <p style="color:#555">{date_lbl} · Runs 100% on GitHub Actions (zero local PC dependency)</p>
      <h3>Action Items ({len(alerts)})</h3>
      {alerts_html}
      <h3>Live YouTube Network Stats</h3>
      <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;width:100%">
        <tr style="background:#f3f4f6"><th>Channel</th><th>Subscribers</th><th>Total Views</th><th>Videos</th></tr>
        {ch_rows}
      </table>
      <h3>gurukuladesam.org Uptime</h3>
      <ul>{site_html}</ul>
    </div>
    """
    text = f"GKD Cloud Health ({date_lbl})\nAlerts: {len(alerts)}\n" + "\n".join(f"- {a}" for a in alerts)
    send_email(subject, html, text)


if __name__ == "__main__":
    main()

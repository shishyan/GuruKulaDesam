#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
One-Command Long-Lived OAuth Refresher for `@TamilDailyLife` (`UCDdEZ6CPCr6tIzWdDY9mzxg`)
==========================================================================================
Mints a fresh offline YouTube Data API v3 OAuth token under the long-lived production
GCP OAuth client (`472322435541`, or optional `--client-secret` for backup `839236964216`),
verifies that the authorized Brand Account matches `UCDdEZ6CPCr6tIzWdDY9mzxg`, saves the
JSON locally, and updates GitHub Actions Secret `TAMILDAILYLIFE_OAUTH_TOKEN` (or
`TAMILDAILYLIFE_OAUTH_TOKEN_2`).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

CHANNEL_CONFIGS = {
    "tamildailylife": {
        "channel_id": "UCDdEZ6CPCr6tIzWdDY9mzxg",
        "label": "@TamilDailyLife",
        "secret_name": "TAMILDAILYLIFE_OAUTH_TOKEN",
        "filename": "token_tamildailylife.json",
    },
    "influenzian": {
        "channel_id": "UCcJFqC7z0f-ARNcJadKiKpQ",
        "label": "@influenzian",
        "secret_name": "INFLUENZIAN_OAUTH_TOKEN",
        "filename": "token_influenzian.json",
    },
    "karmicgenie": {
        "channel_id": "UCmixCKV4uTv3wIp634IRLXg",
        "label": "@karmicgenie",
        "secret_name": "KARMICGENIE_OAUTH_TOKEN",
        "filename": "token_karmicgenie.json",
    },
}
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
DEFAULT_CLIENT_SECRET = Path(
    "/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials/client_secret_472322435541.json"
)
DRIVE_CREDS_DIR = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials")
REPO_CREDS_DIR = Path("/home/shishyan/GitHub/GuruKulaDesam/data/credentials")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Authorize a GuruKulaDesam network YouTube channel using a long-lived OAuth client and sync GitHub Secrets."
    )
    parser.add_argument(
        "--channel",
        choices=sorted(CHANNEL_CONFIGS.keys()),
        default="tamildailylife",
        help="Target channel key (default: tamildailylife)",
    )
    parser.add_argument(
        "--client-secret",
        type=Path,
        default=DEFAULT_CLIENT_SECRET,
        help="Path to OAuth client_secret_*.json (default: long-lived 472322435541)",
    )
    parser.add_argument(
        "--secret-name",
        default="",
        help="GitHub Actions secret name to update (defaults to channel primary secret)",
    )
    parser.add_argument(
        "--repo",
        default="shishyan/GuruKulaDesam",
        help="GitHub repository slug for `gh secret set`",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=0,
        help="Local OAuth redirect callback port (0 = ephemeral free port)",
    )
    parser.add_argument(
        "--no-github",
        action="store_true",
        help="Save local token JSON only without calling `gh secret set`",
    )
    args = parser.parse_args()

    cfg = CHANNEL_CONFIGS[args.channel]
    target_channel_id = cfg["channel_id"]
    target_label = cfg["label"]
    secret_name = args.secret_name.strip() or cfg["secret_name"]

    if not args.client_secret.exists():
        print(f"FATAL: Missing client secret JSON: {args.client_secret}", file=sys.stderr)
        return 1

    flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secret), SCOPES)
    print(
        f"[OAuth] Opening browser for YouTube consent — IMPORTANT: choose '{target_label}' ({target_channel_id}) when prompted...",
        flush=True,
    )
    creds = flow.run_local_server(
        host="localhost",
        port=args.port,
        access_type="offline",
        prompt="consent",
    )

    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
    if not items:
        print("FATAL: No YouTube channel returned by authorized token.", file=sys.stderr)
        return 1
    ch_id = items[0]["id"]
    ch_title = items[0]["snippet"]["title"]
    if ch_id != target_channel_id:
        print(
            f"FATAL: Wrong channel selected: {ch_title} ({ch_id}). Expected {target_label} ({target_channel_id}). Aborting without saving.",
            file=sys.stderr,
        )
        return 2

    token_json = creds.to_json()
    base_name = cfg["filename"]
    out_name = base_name.replace(".json", "_2.json") if secret_name.endswith("_2") else base_name
    drive_out = DRIVE_CREDS_DIR / out_name
    repo_out = REPO_CREDS_DIR / out_name

    for out_path in (drive_out, repo_out):
        if out_path.parent.exists():
            out_path.write_text(token_json, encoding="utf-8")
            os.chmod(out_path, 0o600)
            print(f"[Saved] {out_path}", flush=True)

    if not args.no_github:
        subprocess.run(
            ["gh", "secret", "set", secret_name, "-R", args.repo],
            input=token_json,
            text=True,
            check=True,
        )
        print(f"[GitHub Secret Updated] {secret_name} -> {args.repo}", flush=True)

    print(f"[OK] Authorized {target_label}: {ch_title} ({ch_id})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

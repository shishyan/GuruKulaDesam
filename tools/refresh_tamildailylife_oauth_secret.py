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

CHANNEL_ID = "UCDdEZ6CPCr6tIzWdDY9mzxg"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
DEFAULT_CLIENT_SECRET = Path(
    "/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials/client_secret_472322435541.json"
)
DEFAULT_DRIVE_OUT = Path(
    "/home/shishyan/GoogleDrive_GuruKulaDesam/Tools/Credentials/token_tamildailylife.json"
)
DEFAULT_REPO_OUT = Path(
    "/home/shishyan/GitHub/GuruKulaDesam/data/credentials/token_tamildailylife.json"
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Authorize @TamilDailyLife using a long-lived OAuth client and sync GitHub Secrets."
    )
    parser.add_argument(
        "--client-secret",
        type=Path,
        default=DEFAULT_CLIENT_SECRET,
        help="Path to OAuth client_secret_*.json (default: long-lived 472322435541)",
    )
    parser.add_argument(
        "--secret-name",
        default="TAMILDAILYLIFE_OAUTH_TOKEN",
        help="GitHub Actions secret name to update (e.g. TAMILDAILYLIFE_OAUTH_TOKEN or TAMILDAILYLIFE_OAUTH_TOKEN_2)",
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

    if not args.client_secret.exists():
        print(f"FATAL: Missing client secret JSON: {args.client_secret}", file=sys.stderr)
        return 1

    flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secret), SCOPES)
    print(
        f"[TDL OAuth] Opening browser for YouTube consent — IMPORTANT: choose '@TamilDailyLife' ({CHANNEL_ID}) when prompted...",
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
    if ch_id != CHANNEL_ID:
        print(
            f"FATAL: Wrong channel selected: {ch_title} ({ch_id}). Expected @TamilDailyLife ({CHANNEL_ID}). Aborting without saving.",
            file=sys.stderr,
        )
        return 2

    token_json = creds.to_json()
    is_secondary = args.secret_name.endswith("_2")
    drive_out = (
        DEFAULT_DRIVE_OUT.with_name("token_tamildailylife_2.json") if is_secondary else DEFAULT_DRIVE_OUT
    )
    repo_out = (
        DEFAULT_REPO_OUT.with_name("token_tamildailylife_2.json") if is_secondary else DEFAULT_REPO_OUT
    )

    for out_path in (drive_out, repo_out):
        if out_path.parent.exists():
            out_path.write_text(token_json, encoding="utf-8")
            os.chmod(out_path, 0o600)
            print(f"[Saved] {out_path}", flush=True)

    if not args.no_github:
        subprocess.run(
            ["gh", "secret", "set", args.secret_name, "-R", args.repo],
            input=token_json,
            text=True,
            check=True,
        )
        print(f"[GitHub Secret Updated] {args.secret_name} -> {args.repo}", flush=True)

    print(f"[OK] Authorized @TamilDailyLife: {ch_title} ({ch_id})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

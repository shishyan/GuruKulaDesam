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
    "gurukuladesam": {
        "channel_id": "UCPqB1A_WzpLJec6q69BOO3Q",
        "label": "@guru-kula-desam",
        "secret_name": "GURU_KULA_DESAM_FLAGSHIP_OAUTH_TOKEN",
        "filename": "token_472322435541.json",
    },
    "gurukuladesam2": {
        "channel_id": "UCGUmNzaV_OUFbsNdHJQtaNQ",
        "label": "@GuruKulaDesam2",
        "secret_name": "GURUKULADESAM2_OAUTH_TOKEN",
        "filename": "token_gurukuladesam2.json",
    },
    "lotusnaga": {
        "channel_id": "UCYBmbzfDMh2xmV5Z-Ms59AQ",
        "label": "@lotusnaga",
        "secret_name": "LOTUSNAGA_OAUTH_TOKEN",
        "filename": "token_lotusnaga.json",
    },
}
BY_CHANNEL_ID = {cfg["channel_id"]: cfg for cfg in CHANNEL_CONFIGS.values()}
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
        description="Authorize one or more GuruKulaDesam network YouTube channels and auto-route tokens to GitHub Secrets."
    )
    parser.add_argument(
        "--channel",
        choices=["auto", *sorted(CHANNEL_CONFIGS.keys())],
        default="auto",
        help="Optional channel hint or 'auto' to auto-route by authorized YouTube channel ID (default: auto)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of channels to authorize sequentially in one run (e.g. --count 2)",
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
        help="Explicit GitHub Actions secret name (only allowed when --channel matches the authorized channel or for single-channel *_2 tokens)",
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

    forced_secret = args.secret_name.strip()
    total = max(1, args.count)

    for idx in range(1, total + 1):
        flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secret), SCOPES)
        if args.channel != "auto" and total == 1:
            hint = CHANNEL_CONFIGS[args.channel]
            print(
                f"[OAuth {idx}/{total}] Opening browser — pick whichever channel you want to authorize (auto-routed by Channel ID; suggested: {hint['label']})...",
                flush=True,
            )
        else:
            print(
                f"[OAuth {idx}/{total}] Opening browser — choose ANY GuruKulaDesam network Brand Account to authorize & auto-save...",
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

        matched_cfg = BY_CHANNEL_ID.get(ch_id)
        if not matched_cfg:
            print(
                f"FATAL: Unrecognized YouTube channel '{ch_title}' ({ch_id}). Expected one of: {', '.join(BY_CHANNEL_ID)}. Aborting.",
                file=sys.stderr,
            )
            return 2

        if forced_secret and args.channel != "auto" and ch_id != CHANNEL_CONFIGS[args.channel]["channel_id"]:
            print(
                f"FATAL: --secret-name {forced_secret} was explicitly set for {args.channel}, but you authorized {ch_title} ({ch_id}). Aborting without overwriting the wrong secret.",
                file=sys.stderr,
            )
            return 2

        secret_name = forced_secret if forced_secret else matched_cfg["secret_name"]
        base_name = matched_cfg["filename"]
        out_name = base_name.replace(".json", "_2.json") if secret_name.endswith("_2") else base_name
        token_json = creds.to_json()

        if args.channel != "auto" and ch_id != CHANNEL_CONFIGS[args.channel]["channel_id"]:
            print(
                f"[Auto-Routed] Authorized {ch_title} ({ch_id}) -> routing cleanly to {matched_cfg['label']} ({secret_name})",
                flush=True,
            )

        for out_path in (DRIVE_CREDS_DIR / out_name, REPO_CREDS_DIR / out_name):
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

        print(f"[OK {idx}/{total}] Authorized {matched_cfg['label']}: {ch_title} ({ch_id})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

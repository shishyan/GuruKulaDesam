#!/usr/bin/env python3
"""Convert YT_STORAGE_STATE_JSON (Playwright JSON or raw Netscape text) into /tmp/yt_cookies.txt for yt-dlp."""
from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    src = Path("/tmp/yt_storage_state.json")
    dst = Path("/tmp/yt_cookies.txt")
    if not src.exists():
        return
    raw = src.read_text(encoding="utf-8").strip()
    if not raw:
        return
    if raw.startswith("{"):
        data = json.loads(raw)
        lines = ["# Netscape HTTP Cookie File"]
        for c in data.get("cookies", []):
            dom = c.get("domain", "")
            if not dom:
                continue
            sub = "TRUE" if dom.startswith(".") else "FALSE"
            path = c.get("path", "/")
            sec = "TRUE" if c.get("secure") else "FALSE"
            exp = max(0, int(float(c.get("expires", 0) or 0)))
            lines.append(f"{dom}\t{sub}\t{path}\t{sec}\t{exp}\t{c.get('name', '')}\t{c.get('value', '')}")
        dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        dst.write_text(raw + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

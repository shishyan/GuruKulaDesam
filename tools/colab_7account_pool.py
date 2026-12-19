#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared 7-Account (3 Ultra + 1 Pro + 3 Free = 15-Session) Colab GPU Pool Helper
for all Guru Kula Desam, TamilDailyLife, KarmicGenie & Influenzian agents/workflows.
"""
from __future__ import annotations

import base64
import gzip
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ULTRA_ACCOUNTS = ["nagaraj957", "sashanaga", "shishyan"]
PRO_ACCOUNTS = ["gurukuladesam"]
PAID_ACCOUNTS = ULTRA_ACCOUNTS + PRO_ACCOUNTS
FREE_ACCOUNTS = ["influenzian", "karmicgenie", "lotusnaga"]
ALL_ACCOUNTS = PAID_ACCOUNTS + FREE_ACCOUNTS
ACCOUNT_CAPS = {a: (3 if a in PAID_ACCOUNTS else 1) for a in ALL_ACCOUNTS}
ACCOUNTS_DIR = Path.home() / ".config" / "colab-cli" / "accounts"
COLAB_BIN = os.environ.get("COLAB_CLI_BIN") or (
    "/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab"
    if Path("/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab").exists()
    else (shutil.which("colab") or "colab")
)


def restore_7accounts_from_env() -> list[str]:
    raw_b64 = os.environ.get("COLAB_7ACCOUNTS_ADC_B64", "").strip()
    if not raw_b64:
        return []
    ACCOUNTS_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(gzip.decompress(base64.b64decode(raw_b64)).decode("utf-8"))
    restored = []
    for acct, payload in data.items():
        adc_p = ACCOUNTS_DIR / f"{acct}_adc.json"
        adc_p.write_text(json.dumps(payload), encoding="utf-8")
        adc_p.chmod(0o600)
        sess_p = ACCOUNTS_DIR / f"{acct}_sessions.json"
        if not sess_p.exists():
            sess_p.write_text("{}", encoding="utf-8")
        restored.append(acct)
    return sorted(restored)


def get_account_env(acct: str, cfg_path: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["GOOGLE_APPLICATION_CREDENTIALS"] = str(ACCOUNTS_DIR / f"{acct}_adc.json")
    env["COLAB_CLI_AUTH"] = "adc"
    env["COLAB_CLI_CONFIG"] = str(cfg_path)
    return env


def list_account_sessions(acct: str, cfg_path: Path | None = None) -> set[str]:
    cfg = cfg_path or (ACCOUNTS_DIR / f"{acct}_sessions.json")
    if not cfg.exists():
        cfg.write_text("{}", encoding="utf-8")
    res = subprocess.run(
        [COLAB_BIN, "--auth", "adc", "--config", str(cfg), "sessions"],
        env=get_account_env(acct, cfg),
        capture_output=True, text=True, timeout=30,
    )
    sids = set()
    for ln in (res.stdout or "").splitlines():
        m = re.match(r"^\s*\[([^\]]+)\]", ln)
        if m and not ln.strip().startswith("[colab]"):
            sids.add(m.group(1))
    return sids


def discover_open_colab_slots() -> list[tuple[int, int, str]]:
    """Return sorted [(tier, slot_idx, acct)] claiming 0-active Paid GPUs -> Free T4 -> secondary Paid."""
    restore_7accounts_from_env()
    slots: list[tuple[int, int, str]] = []
    for acct in ALL_ACCOUNTS:
        if not (ACCOUNTS_DIR / f"{acct}_adc.json").exists():
            continue
        live = len(list_account_sessions(acct))
        cap = ACCOUNT_CAPS[acct]
        for slot_i in range(live, cap):
            tier = 0 if (slot_i == 0 and acct in PAID_ACCOUNTS) else (1 if acct in FREE_ACCOUNTS else 2)
            slots.append((tier, slot_i, acct))
    slots.sort()
    return slots


def provision_pool_session(acct: str, work_cfg: Path) -> tuple[str, dict[str, str]]:
    src_cfg = ACCOUNTS_DIR / f"{acct}_sessions.json"
    shutil.copy2(src_cfg, work_cfg) if src_cfg.exists() else work_cfg.write_text("{}", encoding="utf-8")
    env = get_account_env(acct, work_cfg)
    existing = list_account_sessions(acct, work_cfg)
    gpu_cmds = (
        [["--gpu", "t4"], []]
        if acct in FREE_ACCOUNTS
        else [["--gpu", "g4"], ["--gpu", "l4"], ["--gpu", "t4", "--high-mem"], ["--gpu", "t4"], ["--gpu", "a100"], ["--high-mem"], []]
    )
    for ga in gpu_cmds:
        rc = subprocess.run([COLAB_BIN, "--auth", "adc", "--config", str(work_cfg), "new", *ga], env=env, capture_output=True, text=True)
        out_s = (rc.stdout or "") + "\n" + (rc.stderr or "")
        m = re.search(r"Creating session '([^']+)'", out_s)
        if m and "Session READY" in out_s and m.group(1) not in existing:
            return m.group(1), env
    raise RuntimeError(f"Could not allocate Colab session on {acct}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    slots = discover_open_colab_slots()
    print(f"Open Colab slots ({len(slots)}/15):", [(a, f"tier={t}") for t, _, a in slots])

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kdenlive 25.x / 26.x Fade-In & Fade-Out XML Repair Utility
==========================================================
Fixes the 3 root-cause MLT XML bugs that make Kdenlive silently disable or skip
Fade In (`fade_from_black` / `fadein`) and Fade Out (`fade_to_black` / `fadeout`)
during editing and rendering:

1. Clears stuck `kdenlive:bin-disabled=1` and `disable=1` properties on fade filters
   (left behind by Kdenlive's proxy hot-swap / clip-effect toggle bug while fade handles remain visible).
2. Clamps 1-frame out-of-bounds `filter.out > entry.out` and `filter.in < entry.in` timestamps
   so fade tails never overshoot the clip cut boundary.
3. Expands relative MLT tokens (`0=0;-1=1` / `0=1;-1=0`) into explicit `HH:MM:SS.mmm` keyframe
   durations matching `(filter.out - filter.in)` so render threads never mis-evaluate `-1`.

Usage:
  python3 tools/fix_kdenlive_fades.py "/home/shishyan/Videos/KDENLIVE/Kurai Ondrum Illai.kdenlive"
"""

from __future__ import annotations

import argparse
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_tc(tc: str | None) -> float:
    if not tc:
        return 0.0
    s = tc.strip()
    parts = s.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
    return float(s)


def fmt_tc(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    rem = sec - h * 3600
    m = int(rem // 60)
    s = rem - m * 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def repair_kdenlive_project(src_path: Path, dst_path: Path | None = None, make_backup: bool = True) -> dict[str, int]:
    if not src_path.exists():
        raise FileNotFoundError(f"Project not found: {src_path}")

    if make_backup and (dst_path is None or dst_path.resolve() == src_path.resolve()):
        bak = src_path.with_suffix(src_path.suffix + ".bak_before_fade_fix")
        if not bak.exists():
            shutil.copy2(src_path, bak)

    tree = ET.parse(src_path)
    root = tree.getroot()

    stats = {
        "total_fades": 0,
        "reenabled_fades": 0,
        "clamped_bounds": 0,
        "expanded_relative_keyframes": 0,
    }

    for pl in root.findall("playlist"):
        if pl.attrib.get("id") == "main_bin":
            continue
        for entry in pl.findall("entry"):
            e_in_str = entry.attrib.get("in") or "00:00:00.000"
            e_out_str = entry.attrib.get("out") or ""
            e_in = parse_tc(e_in_str)
            e_out = parse_tc(e_out_str) if e_out_str else None

            for flt in entry.findall("filter"):
                props_by_name = {p.attrib.get("name", ""): p for p in flt.findall("property")}
                kid = (props_by_name.get("kdenlive_id").text if "kdenlive_id" in props_by_name else "") or ""
                kid = kid.strip()
                if kid not in ("fade_from_black", "fade_to_black", "fadein", "fadeout"):
                    continue

                stats["total_fades"] += 1

                # 1. Remove stuck kdenlive:bin-disabled=1 and disable=1 on fade filters
                was_disabled = False
                for dkey in ("kdenlive:bin-disabled", "disable"):
                    if dkey in props_by_name:
                        val = (props_by_name[dkey].text or "").strip()
                        if val == "1":
                            was_disabled = True
                        flt.remove(props_by_name[dkey])
                if was_disabled:
                    stats["reenabled_fades"] += 1

                # 2. Clamp out-of-bounds filter in/out timestamps to [entry.in, entry.out]
                f_in_raw = flt.attrib.get("in")
                f_out_raw = flt.attrib.get("out")
                f_in = parse_tc(f_in_raw) if f_in_raw else e_in
                f_out = parse_tc(f_out_raw) if f_out_raw else (e_out if e_out is not None else f_in)

                changed_bounds = False
                if f_in_raw and f_in < e_in - 1e-4:
                    f_in = e_in
                    flt.attrib["in"] = fmt_tc(f_in)
                    changed_bounds = True
                elif not f_in_raw and e_in > 0 and kid in ("fade_from_black", "fadein"):
                    f_in = e_in
                    flt.attrib["in"] = fmt_tc(f_in)
                    changed_bounds = True

                if e_out is not None and f_out > e_out + 1e-4:
                    f_out = e_out
                    flt.attrib["out"] = fmt_tc(f_out)
                    changed_bounds = True
                if f_in >= f_out and e_out is not None:
                    f_in = max(e_in, e_out - 0.5)
                    flt.attrib["in"] = fmt_tc(f_in)
                    changed_bounds = True

                if changed_bounds:
                    stats["clamped_bounds"] += 1

                # 3. Expand relative `0=0;-1=1` / `0=1;-1=0` keyframes & re-sync duration on alpha/level
                dur_tc = fmt_tc(max(0.042, f_out - f_in))
                for kprop in ("alpha", "level"):
                    if kprop not in props_by_name:
                        continue
                    pval = (props_by_name[kprop].text or "").strip()
                    if pval == "0=0;-1=1":
                        props_by_name[kprop].text = f"00:00:00.000=0;{dur_tc}=1"
                        stats["expanded_relative_keyframes"] += 1
                    elif pval == "0=1;-1=0":
                        props_by_name[kprop].text = f"00:00:00.000=1;{dur_tc}=0"
                        stats["expanded_relative_keyframes"] += 1
                    elif ";" in pval and "=" in pval and changed_bounds:
                        # Keep keyframe end timestamp matched to clamped filter duration
                        segs = pval.split(";")
                        if len(segs) == 2 and "=" in segs[1]:
                            _, end_v = segs[1].split("=", 1)
                            props_by_name[kprop].text = f"{segs[0]};{dur_tc}={end_v}"

    out_target = dst_path or src_path
    ET.indent(tree, space=" ")
    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    out_target.write_bytes(xml_bytes + b"\n")
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description="Repair disabled/skipped Fade In & Fade Out filters in Kdenlive .kdenlive files")
    ap.add_argument("project", help="Path to .kdenlive file")
    ap.add_argument("--out", default="", help="Optional output .kdenlive path (default: repair in place with .bak backup)")
    args = ap.parse_args()

    src = Path(args.project).expanduser().resolve()
    dst = Path(args.out).expanduser().resolve() if args.out else None
    stats = repair_kdenlive_project(src, dst_path=dst, make_backup=True)
    print(f"[Kdenlive Fade Repair] {dst or src}: {stats}")


if __name__ == "__main__":
    main()

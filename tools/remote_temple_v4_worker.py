#!/usr/bin/env python3
"""
Generalized V4 Colab L4 GPU Worker (`remote_temple_v4_worker.py`):
Renders any GuruKulaDesam Temple V4 episode bundle (`--work-dir /content/epXX_work --out-mp4 /content/...mp4`):
  - Top-center 50%-transparent white notch pill driven dynamically by `manifest["notch_pill_title_ta"]`
  - Bottom-left oval-headed Yoga Stickman narrator (`x=24, y=820`, 8 classical Yoga Asanas)
  - Top-right exact Google Flow `@Me` circular badge (`x=1736, y=24`)
  - Borderless, mild-feathered-backdrop, strictly CENTER-ALIGNED bottom Tamil captions (`1240x136` at `x=340, y=892`)
  - Small-size upward rain + 4-edge shiny golden RTA sound waves + bottom-right `GuruKulaDesam.png`
  - Parallel `h264_nvenc` rendering + lossless concat + `256k` AAC audio muxing
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import struct
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WIDTH = 1920
HEIGHT = 1080
FPS = 30


def pick_existing_path(candidates: list[str], label: str) -> str:
    for p in candidates:
        if os.path.exists(p):
            return p
    raise RuntimeError(f"FATAL: {label} font not found among {candidates}")


def has_nvenc() -> bool:
    out = subprocess.check_output("ffmpeg -hide_banner -encoders", shell=True, text=True)
    if "h264_nvenc" not in out:
        return False
    probe = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=black:s=64x64:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"],
        capture_output=True,
    )
    return probe.returncode == 0


def is_tamil_char(ch: str) -> bool:
    cp = ord(ch)
    return (0x0B80 <= cp <= 0x0BFF) or cp in (0x200C, 0x200D)


def segment_mixed_runs(text: str) -> list[tuple[str, str]]:
    runs: list[tuple[str, str]] = []
    cur_kind: str | None = None
    buf: list[str] = []
    for ch in text:
        if ch == "•":
            if buf and cur_kind:
                runs.append((cur_kind, "".join(buf)))
                buf, cur_kind = [], None
            runs.append(("DOT", "•"))
            continue
        kind = "TA" if is_tamil_char(ch) else "LAT"
        if cur_kind is None:
            cur_kind, buf = kind, [ch]
        elif kind == cur_kind:
            buf.append(ch)
        else:
            runs.append((cur_kind, "".join(buf)))
            cur_kind, buf = kind, [ch]
    if buf and cur_kind:
        runs.append((cur_kind, "".join(buf)))
    return runs


def measure_mixed_text(text: str, ta_font: ImageFont.FreeTypeFont, lat_font: ImageFont.FreeTypeFont) -> float:
    total = 0.0
    for kind, seg in segment_mixed_runs(text):
        if kind == "DOT":
            total += max(12.0, ta_font.size * 0.45)
        elif kind == "TA":
            total += float(ta_font.getlength(seg))
        else:
            total += float(lat_font.getlength(seg))
    return total


def draw_mixed_text(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    ta_font: ImageFont.FreeTypeFont,
    lat_font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow_fill: tuple[int, int, int, int] | None = (0, 0, 0, 225),
    dot_fill: tuple[int, int, int, int] = (248, 212, 108, 255),
) -> float:
    asc_ta, _ = ta_font.getmetrics()
    asc_lat, _ = lat_font.getmetrics()
    base_y = y + max(asc_ta, asc_lat)
    cur_x = float(x)

    for kind, seg in segment_mixed_runs(text):
        if kind == "DOT":
            dot_w = max(12.0, ta_font.size * 0.45)
            r = max(3.0, ta_font.size * 0.14)
            cx = cur_x + dot_w * 0.5
            cy = base_y - max(asc_ta, asc_lat) * 0.34
            if shadow_fill:
                draw.ellipse([cx - r + 1.5, cy - r + 1.5, cx + r + 1.5, cy + r + 1.5], fill=shadow_fill)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dot_fill)
            cur_x += dot_w
            continue
        fnt = ta_font if kind == "TA" else lat_font
        if shadow_fill:
            draw.text((cur_x + 2, base_y + 2), seg, font=fnt, fill=shadow_fill, anchor="ls")
        draw.text((cur_x, base_y), seg, font=fnt, fill=fill, anchor="ls")
        cur_x += float(fnt.getlength(seg))
    return cur_x - float(x)


def wrap_mixed_lines_all(text: str, ta_font: ImageFont.FreeTypeFont, lat_font: ImageFont.FreeTypeFont, max_w: float) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if measure_mixed_text(cand, ta_font, lat_font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def load_rgba_pair(path: Path, resize_to: tuple[int, int] | None = None, alpha_mul: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    im = Image.open(path).convert("RGBA")
    if resize_to is not None and im.size != resize_to:
        im = im.resize(resize_to, Image.Resampling.LANCZOS)
    arr = np.array(im)
    bgr = cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR)
    alpha_f = (arr[:, :, 3].astype(np.float32) / 255.0) * alpha_mul
    return bgr, alpha_f[:, :, None]


def blend_rgba_onto(dst_bgr: np.ndarray, x: int, y: int, src_bgr: np.ndarray, alpha_f: np.ndarray) -> None:
    sh, sw = src_bgr.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(WIDTH, x + sw), min(HEIGHT, y + sh)
    if x0 >= x1 or y0 >= y1:
        return
    sx0, sy0 = x0 - x, y0 - y
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
    a = alpha_f[sy0:sy1, sx0:sx1]
    roi = dst_bgr[y0:y1, x0:x1].astype(np.float32)
    fg = src_bgr[sy0:sy1, sx0:sx1].astype(np.float32)
    dst_bgr[y0:y1, x0:x1] = np.clip(fg * a + roi * (1.0 - a), 0, 255).astype(np.uint8)


def build_top_notch_pill(title: str, ta_font_path: str, lat_font_path: str) -> tuple[np.ndarray, np.ndarray]:
    f_sz = 23 if len(title) <= 44 else 20
    ta_f = ImageFont.truetype(ta_font_path, f_sz)
    lat_f = ImageFont.truetype(lat_font_path, f_sz)
    tw = measure_mixed_text(title, ta_f, lat_f)
    if tw > 940:
        f_sz = 19
        ta_f = ImageFont.truetype(ta_font_path, f_sz)
        lat_f = ImageFont.truetype(lat_font_path, f_sz)
        tw = measure_mixed_text(title, ta_f, lat_f)

    pill_h = 50
    pill_w = int(round(tw)) + 84
    fillet = 26
    total_w = pill_w + fillet * 2

    ss_w, ss_h = total_w * 2, (pill_h + 4) * 2
    canvas = Image.new("RGBA", (ss_w, ss_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    s_fillet, s_ph, r_bot = fillet * 2, pill_h * 2, 44
    draw.rounded_rectangle([s_fillet, -r_bot, ss_w - s_fillet, s_ph], radius=r_bot, fill=(255, 255, 255, 132))
    f_mask = Image.new("L", (s_fillet, s_fillet), 132)
    ImageDraw.Draw(f_mask).ellipse([-s_fillet, 0, s_fillet, s_fillet * 2], fill=0)
    f_rgba = Image.new("RGBA", (s_fillet, s_fillet), (255, 255, 255, 0))
    f_rgba.putalpha(f_mask)
    canvas.paste(f_rgba, (0, 0), f_rgba)
    canvas.paste(f_rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (ss_w - s_fillet, 0), f_rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
    draw.line([(s_fillet + r_bot, s_ph - 2), (ss_w - s_fillet - r_bot, s_ph - 2)], fill=(255, 255, 255, 185), width=2)

    pill = canvas.resize((total_w, pill_h + 4), Image.Resampling.LANCZOS)
    t_draw = ImageDraw.Draw(pill)
    tx = (total_w - tw) * 0.5
    ty = 11 if f_sz >= 22 else 13
    draw_mixed_text(t_draw, tx, ty, title, ta_f, lat_f, fill=(14, 20, 36, 250), shadow_fill=(255, 255, 255, 110))

    arr = np.array(pill)
    return cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR), (arr[:, :, 3].astype(np.float32) / 255.0)[:, :, None]


def build_borderless_centered_caption(
    callout_ta: str, clause_text: str, ta_font_path: str, lat_font_path: str
) -> tuple[np.ndarray, np.ndarray]:
    card_w, card_h = 1240, 136
    c_size = 22 if len(callout_ta) <= 44 else 20
    c_ta = ImageFont.truetype(ta_font_path, c_size)
    c_lat = ImageFont.truetype(lat_font_path, c_size)
    w_c = measure_mixed_text(callout_ta, c_ta, c_lat)
    if w_c > 1100:
        c_size = 18
        c_ta = ImageFont.truetype(ta_font_path, c_size)
        c_lat = ImageFont.truetype(lat_font_path, c_size)
        w_c = measure_mixed_text(callout_ta, c_ta, c_lat)

    max_txt_w = 1100
    s_ta, s_lat = ImageFont.truetype(ta_font_path, 25), ImageFont.truetype(lat_font_path, 25)
    lines = wrap_mixed_lines_all(clause_text, s_ta, s_lat, max_txt_w)
    for try_sz in (25, 23, 20):
        s_ta, s_lat = ImageFont.truetype(ta_font_path, try_sz), ImageFont.truetype(lat_font_path, try_sz)
        lines = wrap_mixed_lines_all(clause_text, s_ta, s_lat, max_txt_w)
        if len(lines) <= 2 and all(measure_mixed_text(ln, s_ta, s_lat) <= max_txt_w for ln in lines):
            break
    lines = lines[:2]

    line_ws = [measure_mixed_text(ln, s_ta, s_lat) for ln in lines]
    max_line_w = max([w_c] + line_ws) if line_ws else w_c

    cushion = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cushion)
    pad_half_w = min(card_w * 0.5 - 24, max_line_w * 0.5 + 66)
    cx = card_w * 0.5
    top_y = 14 if len(lines) <= 1 else 8
    bot_y = card_h - 14 if len(lines) == 2 else card_h - 24
    cd.ellipse([cx - pad_half_w, top_y, cx + pad_half_w, bot_y], fill=(6, 10, 20, 114))
    cushion = cushion.filter(ImageFilter.GaussianBlur(radius=22))

    draw = ImageDraw.Draw(cushion)
    callout_y = 16 if len(lines) == 2 else 24
    draw_mixed_text(draw, (card_w - w_c) * 0.5, callout_y, callout_ta, c_ta, c_lat, fill=(255, 224, 122, 255), shadow_fill=(0, 0, 0, 232))

    line_y0 = 52 if len(lines) == 2 else 62
    for idx, (ln, lw) in enumerate(zip(lines, line_ws)):
        draw_mixed_text(draw, (card_w - lw) * 0.5, line_y0 + idx * 34, ln, s_ta, s_lat, fill=(250, 252, 255, 255), shadow_fill=(0, 0, 0, 238))

    arr = np.array(cushion)
    return cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR), (arr[:, :, 3].astype(np.float32) / 255.0)[:, :, None]


class UpwardRainPool:
    def __init__(self, count_streaks: int = 168, count_drops: int = 96, seed: int = 0x9E3779B9):
        rng = np.random.default_rng(seed)
        self.n_s, self.n_d = count_streaks, count_drops
        self.s_x0 = rng.uniform(0.0, WIDTH, self.n_s).astype(np.float32)
        self.s_y0 = rng.uniform(0.0, HEIGHT + 40.0, self.n_s).astype(np.float32)
        self.s_vy = rng.uniform(2.0, 4.2, self.n_s).astype(np.float32)
        self.s_len = rng.uniform(6.0, 14.0, self.n_s).astype(np.float32)
        self.s_thick = np.where(rng.uniform(0, 1, self.n_s) < 0.65, 1, 2)
        self.s_vx = rng.uniform(-0.18, 0.18, self.n_s).astype(np.float32)
        self.s_sway_amp = rng.uniform(4.0, 16.0, self.n_s).astype(np.float32)
        self.s_sway_freq = rng.uniform(0.008, 0.022, self.n_s).astype(np.float32)
        self.s_phase = rng.uniform(0.0, math.tau, self.n_s).astype(np.float32)
        self.s_alpha = rng.uniform(0.32, 0.66, self.n_s).astype(np.float32)
        self.s_colors = [(178, 228, 255) if g else (246, 232, 206) for g in (rng.uniform(0, 1, self.n_s) < 0.55)]

        self.d_x0 = rng.uniform(0.0, WIDTH, self.n_d).astype(np.float32)
        self.d_y0 = rng.uniform(0.0, HEIGHT + 20.0, self.n_d).astype(np.float32)
        self.d_vy = rng.uniform(1.1, 2.5, self.n_d).astype(np.float32)
        self.d_rad = rng.uniform(1.2, 2.6, self.n_d).astype(np.float32)
        self.d_sway_amp = rng.uniform(6.0, 22.0, self.n_d).astype(np.float32)
        self.d_sway_freq = rng.uniform(0.007, 0.019, self.n_d).astype(np.float32)
        self.d_phase = rng.uniform(0.0, math.tau, self.n_d).astype(np.float32)
        self.d_alpha = rng.uniform(0.28, 0.58, self.n_d).astype(np.float32)
        self.d_colors = [(190, 234, 255) if (i % 2 == 0) else (252, 240, 214) for i in range(self.n_d)]

    def draw_onto(self, frame_bgr: np.ndarray, g_f: int) -> None:
        t = float(g_f)
        rain_buf = np.zeros_like(frame_bgr, dtype=np.uint8)
        rain_mask = np.zeros((HEIGHT, WIDTH), dtype=np.float32)

        ys_s = (self.s_y0 - self.s_vy * t) % (HEIGHT + 40.0) - 20.0
        xs_s = (self.s_x0 + self.s_vx * t + self.s_sway_amp * np.sin(self.s_sway_freq * t + self.s_phase)) % WIDTH
        tilt_dx = np.cos(self.s_sway_freq * t + self.s_phase) * 1.4

        for i in range(self.n_s):
            x_top, y_top = int(round(float(xs_s[i]))), int(round(float(ys_s[i])))
            if y_top < -15 or y_top >= HEIGHT + 15:
                continue
            x_bot, y_bot = int(round(float(xs_s[i]) - float(tilt_dx[i]))), int(round(float(ys_s[i]) + float(self.s_len[i])))
            a = float(self.s_alpha[i]) * (0.72 if (420 < x_top < 1500 and 180 < y_top < 780) else 1.0)
            cv2.line(rain_buf, (x_bot, y_bot), (x_top, y_top), self.s_colors[i], int(self.s_thick[i]), cv2.LINE_AA)
            cv2.line(rain_mask, (x_bot, y_bot), (x_top, y_top), a, int(self.s_thick[i]), cv2.LINE_AA)
            if 0 <= x_top < WIDTH and 0 <= y_top < HEIGHT:
                cv2.circle(rain_buf, (x_top, y_top), 1, (235, 248, 255), -1, cv2.LINE_AA)
                cv2.circle(rain_mask, (x_top, y_top), 1, min(0.75, a * 1.35), -1, cv2.LINE_AA)

        ys_d = (self.d_y0 - self.d_vy * t) % (HEIGHT + 20.0) - 10.0
        xs_d = (self.d_x0 + self.d_sway_amp * np.sin(self.d_sway_freq * t + self.d_phase)) % WIDTH
        for j in range(self.n_d):
            cx, cy = int(round(float(xs_d[j]))), int(round(float(ys_d[j])))
            if not (0 <= cx < WIDTH and 0 <= cy < HEIGHT):
                continue
            a = float(self.d_alpha[j]) * (0.72 + 0.28 * math.sin(0.05 * t + float(self.d_phase[j])))
            if 420 < cx < 1500 and 180 < cy < 780:
                a *= 0.72
            r = max(1, int(round(float(self.d_rad[j]))))
            cv2.circle(rain_buf, (cx, cy), r, self.d_colors[j], -1, cv2.LINE_AA)
            cv2.circle(rain_mask, (cx, cy), r, a, -1, cv2.LINE_AA)

        nz = rain_mask > 0.005
        if np.any(nz):
            a_col = rain_mask[nz][:, None]
            frame_bgr[nz] = np.clip(rain_buf[nz].astype(np.float32) * a_col + frame_bgr[nz].astype(np.float32) * (1.0 - a_col), 0, 255).astype(np.uint8)


class GoldenSpectrumTelemetry:
    def __init__(self, bin_path: Path):
        raw = bin_path.read_bytes()
        magic, n_frames, n_bins, wave_pts = struct.unpack_from("<IIII", raw, 0)
        if magic != 0x53504543:
            raise RuntimeError(f"Invalid spectrum magic 0x{magic:08x} in {bin_path}")
        payload = np.frombuffer(raw, dtype=np.uint8, offset=16).reshape((n_frames, 244))
        self.n_frames = n_frames
        self.inst = payload[:, 0:64].astype(np.float32) / 255.0
        self.voc = payload[:, 64:128].astype(np.float32) / 255.0
        self.beat_env = payload[:, 240].astype(np.float32) / 255.0

        t_lut = np.linspace(0.0, 1.0, 256, dtype=np.float32)
        stops_t = np.array([0.0, 0.48, 0.82, 1.0], dtype=np.float32)
        stops_bgr = np.array([[12.0, 108.0, 178.0], [26.0, 194.0, 246.0], [112.0, 232.0, 255.0], [230.0, 252.0, 255.0]], dtype=np.float32)
        lut = np.zeros((256, 3), dtype=np.uint8)
        for ch in range(3):
            lut[:, ch] = np.clip(np.interp(t_lut, stops_t, stops_bgr[:, ch]), 0, 255).astype(np.uint8)
        self.gold_lut_bgr = lut

        self.edges = {
            "bottom": self._init_edge("bottom", 108, WIDTH, int(round(HEIGHT * 0.18))),
            "top": self._init_edge("top", 108, WIDTH, int(round(HEIGHT * 0.09))),
            "left": self._init_edge("left", 60, HEIGHT, int(round(WIDTH * 0.054))),
            "right": self._init_edge("right", 60, HEIGHT, int(round(WIDTH * 0.054))),
        }

    def _init_edge(self, edge: str, n_bars: int, span: int, depth: int) -> dict:
        is_horiz = edge in ("bottom", "top")
        col_step = span / float(n_bars)
        bar_w = max(3, int(round(col_step * 0.25)))
        c_idx = np.arange(n_bars, dtype=np.float32)
        raw_norm = c_idx / float(n_bars - 1)
        norm_freq = raw_norm if is_horiz else (1.0 - raw_norm)
        b0 = np.clip(np.floor(norm_freq * 63.0).astype(np.int32), 0, 63)
        b1 = np.clip(b0 + 1, 0, 63)
        frac = (norm_freq * 63.0 - b0).astype(np.float32)
        low_r = 0.24 + 0.76 * np.minimum(1.0, (norm_freq / 0.14) ** 1.25)
        high_r = 0.22 + 0.78 * np.minimum(1.0, ((1.0 - norm_freq) / 0.20) ** 1.30)
        corner_t = np.ones_like(raw_norm) if is_horiz else (np.minimum(1.0, raw_norm / 0.12) * np.minimum(1.0, (1.0 - raw_norm) / 0.16))
        return {
            "edge": edge, "is_horiz": is_horiz, "n_bars": n_bars, "span": span, "depth": depth,
            "bar_w": bar_w, "max_bar_px": max(4, depth - 3), "b0": b0, "b1": b1, "frac": frac,
            "env_curve": (low_r * high_r * corner_t).astype(np.float32),
            "pos_along": np.round(c_idx * col_step + (col_step - bar_w) * 0.5).astype(np.int32),
            "c_idx": c_idx,
        }

    def draw_all_edges(self, frame_bgr: np.ndarray, g_f: int, bar_opacity: float = 0.54) -> None:
        f_idx = max(0, min(self.n_frames - 1, g_f))
        inst_row, voc_row, beat_val = self.inst[f_idx], self.voc[f_idx], float(self.beat_env[f_idx])

        for cfg in self.edges.values():
            edge, b0, b1, frac = cfg["edge"], cfg["b0"], cfg["b1"], cfg["frac"]
            inst_val = inst_row[b0] * (1.0 - frac) + inst_row[b1] * frac
            voc_val = voc_row[b0] * (1.0 - frac) + voc_row[b1] * frac
            raw_e = (np.maximum(inst_val * 0.85, voc_val) * 0.85 + inst_val * 0.15) * cfg["env_curve"]
            global_pulse = max(float(np.mean(inst_row)), float(np.mean(voc_row)), beat_val * 0.65)
            ambient = (0.08 + 0.12 * global_pulse) * (0.65 + 0.35 * np.sin(g_f * 0.11 + cfg["c_idx"] * 0.28)) * cfg["env_curve"]
            eff_e = np.maximum(raw_e, ambient)
            combined = np.minimum(1.0, np.power(np.minimum(1.0, np.maximum(0.0, eff_e - 0.02) / 0.98), 1.32) * (0.88 + 0.10 * beat_val))
            max_px = cfg["max_bar_px"]
            bar_hs = np.where(combined > 0.012, np.clip(combined * max_px, 2.0, float(max_px)), 0.0)

            depth, span, bw, pos_arr = cfg["depth"], cfg["span"], cfg["bar_w"], cfg["pos_along"]
            strip_bgr = np.zeros((depth, span, 3) if cfg["is_horiz"] else (span, depth, 3), dtype=np.uint8)
            strip_a = np.zeros((depth, span) if cfg["is_horiz"] else (span, depth), dtype=np.float32)

            lut = self.gold_lut_bgr
            for i in range(cfg["n_bars"]):
                bh = int(round(float(bar_hs[i])))
                if bh < 2:
                    continue
                p0, p1 = int(pos_arr[i]), int(pos_arr[i]) + bw
                shimmer = 0.88 + 0.12 * math.sin(g_f * 0.08 - i * 0.16)
                t_idx = np.clip(np.round(np.linspace(0.0, 255.0, bh)).astype(np.int32), 0, 255)
                grad_cols = np.clip(lut[t_idx].astype(np.float32) * shimmer, 0, 255).astype(np.uint8)
                a_prof = np.linspace(0.84, 1.0, bh, dtype=np.float32)

                if edge == "bottom":
                    y0 = depth - bh
                    strip_bgr[y0:depth, p0:p1, :], strip_a[y0:depth, p0:p1] = grad_cols[::-1, None, :], a_prof[::-1, None]
                    strip_a[y0, p0] *= 0.45; strip_a[y0, p1 - 1] *= 0.45
                elif edge == "top":
                    strip_bgr[0:bh, p0:p1, :], strip_a[0:bh, p0:p1] = grad_cols[:, None, :], a_prof[:, None]
                    strip_a[bh - 1, p0] *= 0.45; strip_a[bh - 1, p1 - 1] *= 0.45
                elif edge == "left":
                    strip_bgr[p0:p1, 0:bh, :], strip_a[p0:p1, 0:bh] = grad_cols[None, :, :], a_prof[None, :]
                    strip_a[p0, bh - 1] *= 0.45; strip_a[p1 - 1, bh - 1] *= 0.45
                else:
                    x0 = depth - bh
                    strip_bgr[p0:p1, x0:depth, :], strip_a[p0:p1, x0:depth] = grad_cols[None, ::-1, :], a_prof[None, ::-1]
                    strip_a[p0, x0] *= 0.45; strip_a[p1 - 1, x0] *= 0.45

            roi = (
                frame_bgr[HEIGHT - depth : HEIGHT, 0:WIDTH] if edge == "bottom"
                else frame_bgr[0:depth, 0:WIDTH] if edge == "top"
                else frame_bgr[0:HEIGHT, 0:depth] if edge == "left"
                else frame_bgr[0:HEIGHT, WIDTH - depth : WIDTH]
            )
            glow_a = cv2.GaussianBlur(strip_a, (5, 5), 1.4) * (bar_opacity * 0.42)
            bar_a = strip_a * bar_opacity
            eff_a = np.maximum(bar_a, glow_a)[:, :, None]
            glow_bgr = np.where(bar_a[:, :, None] > 0.01, strip_bgr.astype(np.float32), np.array([28.0, 185.0, 250.0], dtype=np.float32))
            roi[:] = np.clip(glow_bgr * eff_a + roi.astype(np.float32) * (1.0 - eff_a), 0, 255).astype(np.uint8)


def build_yoga_cushion() -> np.ndarray:
    yy, xx = np.mgrid[0:240, 0:230].astype(np.float32)
    dist = np.sqrt(((xx - 115.0) / 112.0) ** 2 + ((yy - 122.0) / 116.0) ** 2)
    return (np.clip(1.0 - dist, 0.0, 1.0) ** 1.65 * 0.26)[:, :, None]


YOGA_CUSHION_ALPHA = build_yoga_cushion()

YOGA_POSES: dict[str, dict[str, tuple[float, float]]] = {
    "padmasana": {"head_c": (230, 166), "neck": (230, 218), "pelvis": (230, 348), "l_sh": (196, 232), "r_sh": (264, 232), "l_elb": (166, 306), "r_elb": (294, 306), "l_hand": (144, 384), "r_hand": (316, 384), "l_hip": (208, 348), "r_hip": (252, 348), "l_knee": (140, 404), "r_knee": (320, 404), "l_foot": (252, 414), "r_foot": (208, 414)},
    "siddhasana_crown": {"head_c": (230, 166), "neck": (230, 218), "pelvis": (230, 348), "l_sh": (196, 232), "r_sh": (264, 232), "l_elb": (152, 152), "r_elb": (308, 152), "l_hand": (214, 68), "r_hand": (246, 68), "l_hip": (208, 348), "r_hip": (252, 348), "l_knee": (140, 404), "r_knee": (320, 404), "l_foot": (252, 414), "r_foot": (208, 414)},
    "anjali_tadasana": {"head_c": (230, 126), "neck": (230, 178), "pelvis": (230, 286), "l_sh": (200, 190), "r_sh": (260, 190), "l_elb": (166, 238), "r_elb": (294, 238), "l_hand": (224, 206), "r_hand": (236, 206), "l_hip": (212, 286), "r_hip": (248, 286), "l_knee": (210, 354), "r_knee": (250, 354), "l_foot": (204, 420), "r_foot": (256, 420)},
    "urdhva_hastasana": {"head_c": (230, 128), "neck": (230, 180), "pelvis": (230, 288), "l_sh": (200, 192), "r_sh": (260, 192), "l_elb": (172, 124), "r_elb": (288, 124), "l_hand": (210, 56), "r_hand": (250, 56), "l_hip": (214, 288), "r_hip": (246, 288), "l_knee": (214, 354), "r_knee": (246, 354), "l_foot": (212, 420), "r_foot": (248, 420)},
    "vrikshasana": {"head_c": (230, 128), "neck": (230, 180), "pelvis": (230, 286), "l_sh": (200, 192), "r_sh": (260, 192), "l_elb": (170, 122), "r_elb": (290, 122), "l_hand": (222, 54), "r_hand": (238, 54), "l_hip": (216, 286), "r_hip": (246, 286), "l_knee": (216, 354), "r_knee": (306, 320), "l_foot": (216, 420), "r_foot": (232, 342)},
    "virabhadrasana_2": {"head_c": (228, 138), "neck": (228, 190), "pelvis": (230, 296), "l_sh": (198, 200), "r_sh": (262, 200), "l_elb": (134, 202), "r_elb": (326, 202), "l_hand": (74, 204), "r_hand": (386, 204), "l_hip": (210, 296), "r_hip": (250, 296), "l_knee": (146, 348), "r_knee": (308, 360), "l_foot": (144, 420), "r_foot": (360, 420)},
    "trikonasana": {"head_c": (176, 214), "neck": (200, 236), "pelvis": (252, 288), "l_sh": (184, 250), "r_sh": (214, 224), "l_elb": (158, 306), "r_elb": (218, 154), "l_hand": (136, 368), "r_hand": (222, 86), "l_hip": (234, 288), "r_hip": (268, 288), "l_knee": (186, 354), "r_knee": (316, 354), "l_foot": (134, 420), "r_foot": (364, 420)},
    "natarajasana": {"head_c": (188, 134), "neck": (196, 186), "pelvis": (214, 288), "l_sh": (176, 194), "r_sh": (218, 194), "l_elb": (118, 184), "r_elb": (286, 184), "l_hand": (74, 162), "r_hand": (340, 226), "l_hip": (202, 288), "r_hip": (232, 288), "l_knee": (204, 354), "r_knee": (316, 304), "l_foot": (204, 420), "r_foot": (340, 226)},
}
SERENE_EYES_POSES = {"padmasana", "siddhasana_crown", "anjali_tadasana"}


def draw_thick_capsule(bgr, alpha, p0, p1, inner_bgr, inner_w, outline_w):
    ip0, ip1 = (int(round(p0[0])), int(round(p0[1]))), (int(round(p1[0])), int(round(p1[1])))
    cv2.line(bgr, ip0, ip1, (26, 16, 10), outline_w, cv2.LINE_AA)
    cv2.line(alpha, ip0, ip1, 240, outline_w, cv2.LINE_AA)
    cv2.line(bgr, ip0, ip1, inner_bgr, inner_w, cv2.LINE_AA)
    cv2.line(alpha, ip0, ip1, 255, inner_w, cv2.LINE_AA)


def eval_yoga_pose(schedule: list[dict], rel_t: float):
    for idx, seg in enumerate(schedule):
        if rel_t <= seg["rel_end_sec"] or idx == len(schedule) - 1:
            t0, pose, prev_pose = float(seg["rel_start_sec"]), seg["pose"], seg.get("prev_pose", seg["pose"])
            dt = rel_t - t0
            p_curr = YOGA_POSES[pose]
            if pose != prev_pose and dt < 0.90:
                u = max(0.0, min(1.0, dt / 0.90))
                ease = 0.5 - 0.5 * math.cos(math.pi * u)
                p_prev = YOGA_POSES[prev_pose]
                return {k: (p_prev[k][0] + (p_curr[k][0] - p_prev[k][0]) * ease, p_prev[k][1] + (p_curr[k][1] - p_prev[k][1]) * ease) for k in p_curr}, (pose if u > 0.5 else prev_pose)
            return p_curr, pose
    last_pose = schedule[-1]["pose"]
    return YOGA_POSES[last_pose], last_pose


def render_yoga_stickman_sprite(joints, active_pose: str, env: float, g_f: int):
    ss_w, ss_h = 460, 480
    bgr, alpha = np.zeros((ss_h, ss_w, 3), dtype=np.uint8), np.zeros((ss_h, ss_w), dtype=np.uint8)
    breathe = math.sin(g_f * 0.06) * 3.0
    j = {k: (v[0], v[1] + (0.0 if "foot" in k else (breathe if "head" in k or "hand" in k or "elb" in k or "sh" in k or "neck" in k else breathe * 0.45))) for k, v in joints.items()}
    cream, dark_fill, saffron, gold = (245, 253, 255), (52, 36, 28), (20, 155, 252), (36, 212, 255)

    cv2.ellipse(bgr, (230, 430), (144, 15), 0, 0, 360, (16, 48, 92), -1, cv2.LINE_AA)
    cv2.ellipse(alpha, (230, 430), (144, 15), 0, 0, 360, 175, -1, cv2.LINE_AA)
    cv2.ellipse(bgr, (230, 428), (140, 12), 0, 0, 360, gold, 3, cv2.LINE_AA)
    cv2.ellipse(alpha, (230, 428), (140, 12), 0, 0, 360, 215, 3, cv2.LINE_AA)

    hx, hy = int(round(j["head_c"][0])), int(round(j["head_c"][1]))
    rot = g_f * 0.032
    for deg in range(0, 360, 20):
        a0, a1 = rot + math.radians(deg), rot + math.radians(deg + 10)
        p0, p1 = (int(hx + 78 * math.cos(a0)), int(hy + 78 * math.sin(a0))), (int(hx + 78 * math.cos(a1)), int(hy + 78 * math.sin(a1)))
        cv2.line(bgr, p0, p1, gold, 3, cv2.LINE_AA); cv2.line(alpha, p0, p1, 165, 3, cv2.LINE_AA)

    for leg_a, leg_b, leg_c in (("r_hip", "r_knee", "r_foot"), ("l_hip", "l_knee", "l_foot")):
        draw_thick_capsule(bgr, alpha, j[leg_a], j[leg_b], cream, 9, 17)
        draw_thick_capsule(bgr, alpha, j[leg_b], j[leg_c], cream, 8, 16)
        fx, fy = int(round(j[leg_c][0])), int(round(j[leg_c][1]))
        cv2.circle(bgr, (fx, fy), 6, cream, -1, cv2.LINE_AA); cv2.circle(alpha, (fx, fy), 6, 255, -1, cv2.LINE_AA)

    draw_thick_capsule(bgr, alpha, j["neck"], j["pelvis"], cream, 12, 20)
    draw_thick_capsule(bgr, alpha, j["l_sh"], j["r_sh"], cream, 10, 18)

    lx, ly, rx, ry, px, py = *j["l_hip"], *j["r_hip"], *j["pelvis"]
    veshti_pts = np.array([[int(lx - 10), int(ly - 8)], [int(rx + 10), int(ry - 8)], [int(px + 28), int(py + 30)], [int(px - 28), int(py + 30)]], dtype=np.int32)
    cv2.fillPoly(bgr, [veshti_pts], (228, 244, 250), cv2.LINE_AA); cv2.fillPoly(alpha, [veshti_pts], 255, cv2.LINE_AA)
    cv2.polylines(bgr, [veshti_pts], True, (26, 16, 10), 4, cv2.LINE_AA)
    cv2.line(bgr, (int(px - 26), int(py + 26)), (int(px + 26), int(py + 26)), gold, 5, cv2.LINE_AA)

    draw_thick_capsule(bgr, alpha, j["l_sh"], j["r_hip"], saffron, 11, 18)
    draw_thick_capsule(bgr, alpha, (j["l_sh"][0] + 3, j["l_sh"][1] - 2), (j["r_hip"][0] + 3, j["r_hip"][1] - 2), gold, 3, 3)

    for sh_k, el_k, ha_k in (("r_sh", "r_elb", "r_hand"), ("l_sh", "l_elb", "l_hand")):
        draw_thick_capsule(bgr, alpha, j[sh_k], j[el_k], cream, 9, 17)
        draw_thick_capsule(bgr, alpha, j[el_k], j[ha_k], cream, 8, 16)
        hx_h, hy_h = int(round(j[ha_k][0])), int(round(j[ha_k][1]))
        cv2.circle(bgr, (hx_h, hy_h), 9, (26, 16, 10), -1, cv2.LINE_AA); cv2.circle(bgr, (hx_h, hy_h), 6, cream, -1, cv2.LINE_AA)
        cv2.circle(alpha, (hx_h, hy_h), 9, 255, -1, cv2.LINE_AA)

    nx_i, ny_i = int(round(j["neck"][0])), int(round(j["neck"][1]))
    for dx in (-10, 0, 10):
        cv2.circle(bgr, (nx_i + dx, ny_i + (2 if dx == 0 else 0)), 6, (18, 52, 130), -1, cv2.LINE_AA)
        cv2.circle(bgr, (nx_i + dx, ny_i + (2 if dx == 0 else 0)), 4, (32, 108, 196), -1, cv2.LINE_AA)
        cv2.circle(alpha, (nx_i + dx, ny_i + (2 if dx == 0 else 0)), 6, 255, -1, cv2.LINE_AA)

    kx_i, ky_i = hx, hy - 52
    cv2.ellipse(bgr, (kx_i, ky_i), (18, 13), 0, 0, 360, (26, 16, 10), -1, cv2.LINE_AA)
    cv2.ellipse(bgr, (kx_i, ky_i), (15, 10), 0, 0, 360, dark_fill, -1, cv2.LINE_AA)
    cv2.ellipse(bgr, (kx_i, ky_i), (15, 10), 0, 0, 360, cream, 5, cv2.LINE_AA)
    cv2.ellipse(alpha, (kx_i, ky_i), (18, 13), 0, 0, 360, 255, -1, cv2.LINE_AA)

    cv2.ellipse(bgr, (hx, hy), (39, 50), 0, 0, 360, (26, 16, 10), -1, cv2.LINE_AA)
    cv2.ellipse(bgr, (hx, hy), (34, 45), 0, 0, 360, dark_fill, -1, cv2.LINE_AA)
    cv2.ellipse(bgr, (hx, hy), (34, 45), 0, 0, 360, cream, 7, cv2.LINE_AA)
    cv2.ellipse(alpha, (hx, hy), (39, 50), 0, 0, 360, 255, -1, cv2.LINE_AA)

    for dy_v, half_v in ((-22, 17), (-15, 16)):
        cv2.line(bgr, (hx - half_v, hy + dy_v), (hx + half_v, hy + dy_v), (255, 252, 248), 3, cv2.LINE_AA)
    cv2.circle(bgr, (hx, hy - 18), 4, (58, 58, 242), -1, cv2.LINE_AA)

    serene_closed = active_pose in SERENE_EYES_POSES
    blink = 104 <= (g_f % 112) <= 107
    for ex_off in (-12, 12):
        ex, ey = hx + ex_off, hy + 1
        if serene_closed or blink:
            cv2.ellipse(bgr, (ex, ey - 1), (6, 4), 0, 15, 165, cream, 3, cv2.LINE_AA)
        else:
            cv2.circle(bgr, (ex, ey), 4, cream, -1, cv2.LINE_AA)

    mx, my = hx, hy + 21
    if env > 0.14 and not serene_closed:
        mh = int(round(3 + min(1.0, env) * 6))
        cv2.ellipse(bgr, (mx, my), (8, mh), 0, 0, 360, (130, 155, 255), -1, cv2.LINE_AA)
        cv2.ellipse(bgr, (mx, my), (8, mh), 0, 0, 360, cream, 3, cv2.LINE_AA)
    else:
        cv2.ellipse(bgr, (mx, my - 2), (9, 5), 0, 15, 165, cream, 3, cv2.LINE_AA)

    return cv2.resize(bgr, (230, 240), interpolation=cv2.INTER_AREA), (cv2.resize(alpha, (230, 240), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0)[:, :, None]


def compute_ken_burns_frame(src_big_bgr: np.ndarray, motion: str, progress: float) -> np.ndarray:
    ih, iw = src_big_bgr.shape[:2]
    base = WIDTH / float(iw)
    if "pan_right" in motion or "drift_right" in motion:
        s = base * 1.14; tx = (1.0 - progress) * (WIDTH - iw * s); ty = 0.5 * (HEIGHT - ih * s)
    elif "pan_left" in motion:
        s = base * 1.14; tx = progress * (WIDTH - iw * s); ty = 0.5 * (HEIGHT - ih * s)
    elif "pull_back" in motion:
        s = base * (1.17 - 0.14 * progress); tx = 0.5 * (WIDTH - iw * s); ty = 0.5 * (HEIGHT - ih * s)
    elif "tilt_up" in motion:
        s = base * 1.14; tx = 0.5 * (WIDTH - iw * s); ty = (1.0 - progress) * (HEIGHT - ih * s)
    elif "tilt_down" in motion:
        s = base * 1.14; tx = 0.5 * (WIDTH - iw * s); ty = progress * (HEIGHT - ih * s)
    else:
        s = base * (1.02 + 0.15 * progress); tx = 0.5 * (WIDTH - iw * s); ty = 0.5 * (HEIGHT - ih * s)
    M = np.array([[s, 0.0, tx], [0.0, s, ty]], dtype=np.float32)
    return cv2.warpAffine(src_big_bgr, M, (WIDTH, HEIGHT), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def open_bg_source(assets_dir: Path, beat: dict):
    src_id = beat.get("asset_source_id", beat["beat_id"])
    mp4_p = assets_dir / f"{src_id}.mp4"
    if mp4_p.exists():
        return "video", mp4_p
    for ext in (".jpg", ".png", ".jpeg", ".webp"):
        p = assets_dir / f"{src_id}{ext}"
        if p.exists():
            im = cv2.imread(str(p), cv2.IMREAD_COLOR)
            if im is None:
                raise RuntimeError(f"Failed to read {p}")
            ih, iw = im.shape[:2]
            sc = max(2560.0 / iw, 1440.0 / ih)
            nw, nh = int(round(iw * sc)), int(round(ih * sc))
            res = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
            x0, y0 = (nw - 2560) // 2, (nh - 1440) // 2
            return "image", res[y0 : y0 + 1440, x0 : x0 + 2560]
    raise FileNotFoundError(f"Missing background asset {src_id} in {assets_dir}")


SUBTLE_BOT_ALPHA = np.broadcast_to((0.22 * (np.linspace(0.0, 1.0, 160, dtype=np.float32) ** 1.4))[:, None, None], (160, WIDTH, 1)).copy()


def render_beat(
    work_dir: Path,
    beat: dict,
    ta_font_path: str,
    lat_font_path: str,
    use_nvenc: bool,
    rain_pool: UpwardRainPool,
    spec: GoldenSpectrumTelemetry,
    notch_bgr: np.ndarray,
    notch_alpha: np.ndarray,
    badge_bgr: np.ndarray,
    badge_alpha: np.ndarray,
    wm_bgr: np.ndarray,
    wm_alpha: np.ndarray,
    grab_frame: int | None = None,
    grab_out: Path | None = None,
) -> Path:
    bid = beat["beat_id"]
    total_frames = int(beat["frames"])
    env_list = beat["env_30fps"]
    schedule = beat["yoga_schedule"]
    clauses = beat["caption_clauses"]
    motion = beat.get("camera_motion", "push_in_soft")

    src_kind, src_obj = open_bg_source(work_dir / "assets", beat)
    clause_overlays = [
        build_borderless_centered_caption(beat["on_screen_callout_ta"], cl["text"], ta_font_path, lat_font_path)
        for cl in clauses
    ]

    clips_dir = work_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    out_clip = clips_dir / f"{bid}.mp4"
    tmp_clip = clips_dir / f"_{bid}.tmp.mp4"
    if grab_frame is None and out_clip.exists() and out_clip.stat().st_size > 10_000:
        return out_clip

    vid_proc = None
    if src_kind == "video":
        vid_proc = subprocess.Popen(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src_obj), "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30", "-t", f"{total_frames / float(FPS):.5f}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
            stdout=subprocess.PIPE,
        )

    enc_proc = None
    if grab_frame is None:
        vcodec = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-b:v", "8M"] if use_nvenc else ["-c:v", "libx264", "-preset", "fast", "-crf", "19"]
        enc_proc = subprocess.Popen(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-an", *vcodec, "-r", str(FPS), "-pix_fmt", "yuv420p", str(tmp_clip)],
            stdin=subprocess.PIPE,
        )

    frame_bytes = WIDTH * HEIGHT * 3
    last_vid_frame = None
    notch_x = (WIDTH - notch_bgr.shape[1]) // 2
    yoga_x, yoga_y = 24, 820
    cap_x, cap_y = 340, 892
    badge_x, badge_y = WIDTH - badge_bgr.shape[1] - 28, 24
    wm_x, wm_y = WIDTH - wm_bgr.shape[1] - 28, HEIGHT - wm_bgr.shape[0] - 24

    frame_iter = (grab_frame,) if (grab_frame is not None and src_kind != "video") else range(total_frames)
    completed_all_frames = False
    try:
        for f in frame_iter:
            if src_kind == "video":
                raw = vid_proc.stdout.read(frame_bytes)
                if len(raw) == frame_bytes:
                    frame_bgr = np.frombuffer(raw, dtype=np.uint8).reshape((HEIGHT, WIDTH, 3)).copy()
                    last_vid_frame = frame_bgr
                elif last_vid_frame is not None:
                    frame_bgr = last_vid_frame.copy()
                else:
                    frame_bgr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            else:
                frame_bgr = compute_ken_burns_frame(src_obj, motion, f / float(max(1, total_frames - 1)))

            if f < 7:
                frame_bgr = (frame_bgr.astype(np.float32) * ((f + 1) / 8.0)).astype(np.uint8)
            elif total_frames - f <= 7:
                frame_bgr = (frame_bgr.astype(np.float32) * max(0.14, (total_frames - f) / 8.0)).astype(np.uint8)

            roi_v = frame_bgr[920:HEIGHT, :].astype(np.float32)
            frame_bgr[920:HEIGHT, :] = np.clip(roi_v * (1.0 - SUBTLE_BOT_ALPHA) + 6.0 * SUBTLE_BOT_ALPHA, 0, 255).astype(np.uint8)

            g_f = int(beat["start_frame"]) + f
            rain_pool.draw_onto(frame_bgr, g_f)
            spec.draw_all_edges(frame_bgr, g_f, bar_opacity=0.54)
            blend_rgba_onto(frame_bgr, notch_x, 0, notch_bgr, notch_alpha)

            rel_t = f / float(FPS)
            c_idx = len(clauses) - 1
            for i_cl, cl in enumerate(clauses):
                if rel_t <= cl["rel_end_sec"]:
                    c_idx = i_cl
                    break
            blend_rgba_onto(frame_bgr, cap_x, cap_y, *clause_overlays[c_idx])

            roi_yc = frame_bgr[yoga_y : yoga_y + 240, yoga_x : yoga_x + 230].astype(np.float32)
            frame_bgr[yoga_y : yoga_y + 240, yoga_x : yoga_x + 230] = np.clip(roi_yc * (1.0 - YOGA_CUSHION_ALPHA) + 8.0 * YOGA_CUSHION_ALPHA, 0, 255).astype(np.uint8)
            env = float(env_list[f]) if f < len(env_list) else 0.0
            joints, active_pose = eval_yoga_pose(schedule, rel_t)
            stick_bgr, stick_alpha = render_yoga_stickman_sprite(joints, active_pose, env, g_f)
            blend_rgba_onto(frame_bgr, yoga_x, yoga_y, stick_bgr, stick_alpha)

            blend_rgba_onto(frame_bgr, badge_x, badge_y, badge_bgr, badge_alpha)
            blend_rgba_onto(frame_bgr, wm_x, wm_y, wm_bgr, wm_alpha)

            if grab_frame is not None and f == grab_frame:
                assert grab_out is not None
                grab_out.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(grab_out), frame_bgr)
                return grab_out

            if enc_proc is not None and enc_proc.stdin is not None:
                enc_proc.stdin.write(frame_bgr.tobytes())
        completed_all_frames = (grab_frame is None)
    finally:
        if vid_proc is not None:
            if vid_proc.stdout:
                vid_proc.stdout.close()
            if grab_frame is not None:
                vid_proc.terminate()
            vid_proc.wait()
        if enc_proc is not None:
            if enc_proc.stdin:
                enc_proc.stdin.close()
            rc = enc_proc.wait()
            if rc != 0:
                tmp_clip.unlink(missing_ok=True)
                raise RuntimeError(f"FFmpeg encoder failed on {bid} (exit {rc})")
            if completed_all_frames and tmp_clip.exists():
                tmp_clip.replace(out_clip)
            else:
                tmp_clip.unlink(missing_ok=True)

    return out_clip


def run_proofs(work_dir: Path, proof_out_dir: Path, manifest: dict, *common) -> None:
    beats_by_id = {b["beat_id"]: b for b in manifest["beats"]}
    closing_id = manifest.get("closing_beat_id", "B24")
    idx_close = next(i for i, b in enumerate(manifest["beats"]) if b["beat_id"] == closing_id)
    prev_close_b = manifest["beats"][idx_close - 1]
    close_b = beats_by_id[closing_id]
    outro1_b = beats_by_id["OUTRO_01"]

    proof_out_dir.mkdir(parents=True, exist_ok=True)
    still_jobs = [
        (beats_by_id["INTRO_00"], 150, proof_out_dir / "proof_v4_INTRO.png"),
        (beats_by_id["B01"], 90, proof_out_dir / "proof_v4_B01_padmasana.png"),
        (beats_by_id["INT_01"], 145, proof_out_dir / "proof_v4_INT01_bridge.png"),
        (close_b, int(close_b["frames"] * 0.5), proof_out_dir / f"proof_v4_{closing_id}_thanks.png"),
        (beats_by_id["OUTRO_03"], 165, proof_out_dir / "proof_v4_OUTRO03_song.png"),
    ]
    print(f"[Proof] Rendering 5 key stills & 3 proof clips concurrently for {manifest['episode_id']}...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        s_futs = [pool.submit(render_beat, work_dir, b, *common, grab_frame=gf, grab_out=go) for b, gf, go in still_jobs]
        c_futs = [pool.submit(render_beat, work_dir, b, *common) for b in (prev_close_b, close_b, outro1_b)]
        for fut in s_futs:
            p = fut.result()
            print(f"  [Proof Still] {p.name}", flush=True)
        c_prev, c_close, c_outro = [fut.result() for fut in c_futs]
        print("  [Proof Clips] 3 clips ready, muxing 20s preview...", flush=True)
    concat_p = work_dir / "proof_concat.txt"
    concat_p.write_text(f"file '{c_prev}'\nfile '{c_close}'\nfile '{c_outro}'\n", encoding="utf-8")
    raw_trio = work_dir / "proof_trio.mp4"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_p), "-c", "copy", str(raw_trio)], check=True)

    slice_start = max(0.0, float(prev_close_b["end_sec"]) - 2.5)
    local_ss = max(0.0, float(prev_close_b["duration_sec"]) - 2.5)
    audio_src = work_dir / "master_shishyanpro_v4_full.flac"
    if not audio_src.exists():
        audio_src = work_dir / "master_shishyanpro_v4_full.wav"

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{local_ss:.4f}", "-t", "20.0", "-i", str(raw_trio),
            "-ss", f"{slice_start:.4f}", "-t", "20.0", "-i", str(audio_src),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "fast", "-crf", "19",
            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
            str(proof_out_dir / "proof_20s_v4.mp4"),
        ],
        check=True,
    )
    print(f"PROOFS_READY -> {proof_out_dir}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--out-mp4", required=True)
    ap.add_argument("--proof-dir", default="/content/proofs")
    ap.add_argument("--proof-only", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    work_dir = Path(args.work_dir)
    out_mp4 = Path(args.out_mp4)

    ta_font_path = pick_existing_path([str(work_dir / "fonts" / "NotoSansTamil-Bold.ttf"), "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf", "/usr/share/fonts/opentype/noto/NotoSansTamil-Bold.ttf"], "Tamil")
    lat_font_path = pick_existing_path(["/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"], "Latin")
    use_nvenc = has_nvenc()
    print(f"[Worker V4] work_dir={work_dir} | ta_font={ta_font_path} | nvenc={use_nvenc}", flush=True)

    manifest = json.loads((work_dir / "manifest_stickman_v4.json").read_text(encoding="utf-8"))
    rain_pool = UpwardRainPool()
    spec = GoldenSpectrumTelemetry(work_dir / "spectrum_30fps.bin")
    notch_bgr, notch_alpha = build_top_notch_pill(manifest["notch_pill_title_ta"], ta_font_path, lat_font_path)
    badge_bgr, badge_alpha = load_rgba_pair(work_dir / "me_flow_circle_badge.png")
    wm_bgr, wm_alpha = load_rgba_pair(work_dir / "GuruKulaDesam.png", resize_to=(68, 68), alpha_mul=0.85)

    common = (ta_font_path, lat_font_path, use_nvenc, rain_pool, spec, notch_bgr, notch_alpha, badge_bgr, badge_alpha, wm_bgr, wm_alpha)

    if args.proof_only:
        run_proofs(work_dir, Path(args.proof_dir), manifest, *common)
        return

    beats = manifest["beats"]
    eff_workers = min(args.workers, max(3, os.cpu_count() or 4))
    print(f"=== Rendering all {len(beats)} segments for {manifest['episode_id']} (workers={eff_workers}, requested={args.workers}) ===", flush=True)
    ordered_clips: list[Path | None] = [None] * len(beats)
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=eff_workers) as pool:
        futs = {pool.submit(render_beat, work_dir, b, *common): idx for idx, b in enumerate(beats)}
        for fut in concurrent.futures.as_completed(futs):
            idx = futs[fut]
            ordered_clips[idx] = fut.result()
            done += 1
            print(f"[Rendered] {done}/{len(beats)} ({beats[idx]['beat_id']})", flush=True)

    concat_txt = work_dir / "video_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p}'" for p in ordered_clips) + "\n", encoding="utf-8")
    video_only = work_dir / "video_concat_1080p.mp4"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(video_only)], check=True)

    audio_src = work_dir / "master_shishyanpro_v4_full.flac"
    if not audio_src.exists():
        audio_src = work_dir / "master_shishyanpro_v4_full.wav"

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_only), "-i", str(audio_src), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out_mp4)],
        check=True,
    )
    print(f"SUCCESS: Render finished ({out_mp4.stat().st_size / (1024*1024):.2f} MB) -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()

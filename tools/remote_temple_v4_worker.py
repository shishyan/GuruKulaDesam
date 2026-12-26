#!/usr/bin/env python3
"""
Generalized V4 Colab L4 GPU Worker (`remote_temple_v4_worker.py`):
Renders any GuruKulaDesam Temple V4 episode bundle (`--work-dir /content/epXX_work --out-mp4 /content/...mp4`):
  - Top-center 50%-transparent white notch pill driven dynamically by `manifest["notch_pill_title_ta"]`
  - Bottom-left Google Flow `@Me` circular portrait badge (`me_flow_circle_badge.png`, centered at `cx=104, cy=HEIGHT - 102`) with 3 mild TV-news remote-reporter animations (`NewsReporterBadgeAnimator`: 1. Broadcast Heartbeat & Concentric Signal Ripples, 2. Conversational Micro-Tilt & On-Air Rim Sheen Sweep, 3. Voice-Reactive Radial Micro-EQ Halo & Telephoto Drift; top-right corner kept clean, zero Yoga Stickman animation)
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


class NewsReporterBadgeAnimator:
    """
    Mild, broadcast-grade TV-news remote-reporter animation engine for the bottom-left
    circular `@Me` presenter medallion (`me_flow_circle_badge.png`, 144x144 RGBA).

    Cycles seamlessly across 3 distinct mild animations every `cycle_sec` (default 18s)
    with a smooth `fade_sec` (1.5s) cosine crossfade so the inset always feels alive
    like a live news-channel remote correspondent without distracting from temple visuals:
      - Mode 0 (`BROADCAST_PULSE`): Calm ~35 BPM breathing scale (1.000..1.024 + voice boost),
        gentle ±1.6px vertical hover, and 3 staggered concentric golden/amber broadcast signal
        ripples expanding softly outward from the medallion rim.
      - Mode 1 (`ON_AIR_TILT_SHEEN`): Ultra-mild ±1.5 deg conversational micro-tilt + ±1.5px
        horizontal poise drift, rotating 24K-gold rim specular arc, delicate interior diagonal
        glass-glint sweep every 5.5s, and softly breathing ON-AIR crimson-gold pinpoint jewel.
      - Mode 2 (`VOICE_WAVE_HALO`): Gentle telephoto micro-zoom drift (1.000..1.024) + subtle
        ±1.3px orbital float paired with 28 voice-reactive radial micro-EQ ticks around the
        outer golden rim driven by live vocal spectrum telemetry (`spec.voc`).
    """

    MODE_NAMES = ("BROADCAST_PULSE", "ON_AIR_TILT_SHEEN", "VOICE_WAVE_HALO")

    def __init__(
        self,
        badge_bgr: np.ndarray,
        badge_alpha: np.ndarray,
        anchor_cx: int = 104,
        anchor_cy: int = HEIGHT - 102,
        cycle_sec: float = 18.0,
        fade_sec: float = 1.5,
    ):
        self.src_bgr = badge_bgr.copy()
        self.src_alpha = badge_alpha[:, :, 0].astype(np.float32) if badge_alpha.ndim == 3 else badge_alpha.astype(np.float32)
        self.bh, self.bw = self.src_bgr.shape[:2]
        self.radius = min(self.bw, self.bh) * 0.5
        self.anchor_cx = int(anchor_cx)
        self.anchor_cy = int(anchor_cy)
        self.cycle_frames = max(90, int(round(cycle_sec * FPS)))
        self.fade_frames = max(12, int(round(fade_sec * FPS)))

        # Local ROI canvas large enough to hold outer ripples without ever clipping (radius <= 104)
        self.pad = 40
        self.cw = self.bw + self.pad * 2
        self.ch = self.bh + self.pad * 2
        self.lcx = self.cw * 0.5
        self.lcy = self.ch * 0.5

        # Precompute radial coordinates on the local canvas for fast sheen/mask math
        yy, xx = np.mgrid[0 : self.ch, 0 : self.cw].astype(np.float32)
        self._dx = xx - self.lcx
        self._dy = yy - self.lcy
        self._diag = (self._dx * 0.78 + self._dy * 0.62) / max(1.0, self.radius)
        self._n_ticks = 28
        self._tick_angles = np.linspace(0.0, math.tau, self._n_ticks, endpoint=False, dtype=np.float32)
        self._tick_cos = np.cos(self._tick_angles)
        self._tick_sin = np.sin(self._tick_angles)
        # Map 28 radial ticks symmetrically onto vocal bins 4..48
        half_n = self._n_ticks // 2
        bins_half = np.linspace(4, 46, half_n, dtype=np.int32)
        self._tick_bins = np.concatenate([bins_half, bins_half[::-1]])

    def _mode_weights(self, g_f: int, force_mode: int | None = None) -> tuple[float, float, float]:
        if force_mode is not None:
            w = [0.0, 0.0, 0.0]
            w[int(force_mode) % 3] = 1.0
            return (w[0], w[1], w[2])
        mode_idx = (g_f // self.cycle_frames) % 3
        pos = g_f % self.cycle_frames
        weights = [0.0, 0.0, 0.0]
        if pos < self.fade_frames:
            u = 0.5 - 0.5 * math.cos(math.pi * (pos / float(self.fade_frames)))
            prev_idx = (mode_idx - 1) % 3
            weights[mode_idx] = u
            weights[prev_idx] = 1.0 - u
        else:
            weights[mode_idx] = 1.0
        return (weights[0], weights[1], weights[2])

    def _voice_energy(self, spec: GoldenSpectrumTelemetry | None, g_f: int) -> tuple[float, np.ndarray]:
        if spec is None or spec.n_frames <= 0:
            t = g_f / float(FPS)
            idle = 0.28 + 0.16 * math.sin(t * 3.1)
            bins = np.full(64, idle, dtype=np.float32)
            return float(np.clip(idle, 0.0, 1.0)), bins
        f0 = max(0, min(spec.n_frames - 1, g_f))
        # Smooth over a short 7-frame window so reporter rings feel calm & broadcast-damped
        lo, hi = max(0, f0 - 3), min(spec.n_frames, f0 + 4)
        voc_avg = np.mean(spec.voc[lo:hi], axis=0)
        beat_avg = float(np.mean(spec.beat_env[lo:hi]))
        voc_lvl = float(np.clip(np.mean(voc_avg[4:44]) * 1.85 + beat_avg * 0.22, 0.0, 1.0))
        return voc_lvl, voc_avg

    def draw_onto(
        self,
        frame_bgr: np.ndarray,
        g_f: int,
        spec: GoldenSpectrumTelemetry | None = None,
        force_mode: int | None = None,
    ) -> None:
        t = g_f / float(FPS)
        w0, w1, w2 = self._mode_weights(g_f, force_mode=force_mode)
        voc_lvl, voc_bins = self._voice_energy(spec, g_f)

        # --- Compute mild blended transform across the 3 modes ---
        # Mode 0: calm ~35 BPM breathing scale + gentle vertical float
        breath0 = 0.5 - 0.5 * math.cos(math.tau * 0.583 * t)
        s0 = 1.0 + 0.020 * breath0 + 0.014 * voc_lvl
        dx0 = 0.0
        dy0 = -1.6 * math.sin(math.tau * 0.32 * t)
        ang0 = 0.0

        # Mode 1: conversational micro-tilt (±1.5 deg) + subtle horizontal poise drift
        s1 = 1.006 + 0.008 * voc_lvl
        dx1 = 1.5 * math.sin(math.tau * 0.21 * t)
        dy1 = -0.8 * math.cos(math.tau * 0.42 * t)
        ang1 = 1.15 * math.sin(math.tau * 0.22 * t) + 0.35 * math.sin(math.tau * 0.37 * t + 0.9)

        # Mode 2: telephoto micro-zoom drift + delicate orbital micro-float
        s2 = 1.0 + 0.022 * (0.5 + 0.5 * math.sin(math.tau * 0.17 * t)) + 0.010 * voc_lvl
        dx2 = 1.3 * math.cos(math.tau * 0.19 * t)
        dy2 = 1.3 * math.sin(math.tau * 0.19 * t)
        ang2 = 0.45 * math.sin(math.tau * 0.15 * t)

        scale = w0 * s0 + w1 * s1 + w2 * s2
        shift_x = w0 * dx0 + w1 * dx1 + w2 * dx2
        shift_y = w0 * dy0 + w1 * dy1 + w2 * dy2
        angle_deg = w0 * ang0 + w1 * ang1 + w2 * ang2

        # Local ROI bounds on frame_bgr
        ox = int(round(self.anchor_cx - self.lcx))
        oy = int(round(self.anchor_cy - self.lcy))

        # --- Layer A (behind portrait): Broadcast effects canvas ---
        fx_bgr = np.zeros((self.ch, self.cw, 3), dtype=np.uint8)
        fx_a = np.zeros((self.ch, self.cw), dtype=np.float32)
        cx_i = int(round(self.lcx + shift_x))
        cy_i = int(round(self.lcy + shift_y))
        eff_r = self.radius * scale

        # Soft constant broadcast ambient shadow/glow behind medallion
        cv2.circle(fx_bgr, (cx_i, cy_i), int(round(eff_r + 6)), (24, 152, 232), 4, cv2.LINE_AA)
        cv2.circle(fx_a, (cx_i, cy_i), int(round(eff_r + 6)), 0.18 + 0.10 * voc_lvl, 4, cv2.LINE_AA)

        # Mode 0 effect: 3 staggered concentric broadcast signal ripples
        if w0 > 0.01:
            ring_cols = [(98, 206, 250), (64, 152, 244), (195, 236, 255)]
            period_s = 2.6
            for k in range(3):
                phase = ((t / period_s) + k / 3.0) % 1.0
                r_px = int(round(eff_r + 1.0 + phase * 26.0))
                # Smooth fade-in then smooth fade-out
                fade_in = min(1.0, phase / 0.12)
                fade_out = (1.0 - phase) ** 1.45
                ring_alpha = w0 * fade_in * fade_out * (0.30 + 0.24 * voc_lvl)
                if ring_alpha > 0.01 and r_px < (self.cw // 2 - 2):
                    thick = 2 if phase < 0.55 else 1
                    cv2.circle(fx_bgr, (cx_i, cy_i), r_px, ring_cols[k], thick, cv2.LINE_AA)
                    cv2.circle(fx_a, (cx_i, cy_i), r_px, float(ring_alpha), thick, cv2.LINE_AA)

        # Mode 2 effect: 28 voice-reactive radial micro-EQ ticks around the outer perimeter
        if w2 > 0.01:
            for ti in range(self._n_ticks):
                bin_e = float(voc_bins[self._tick_bins[ti]])
                idle_e = 0.14 + 0.10 * math.sin(t * 2.8 + ti * 0.45)
                e = min(1.0, max(bin_e * 1.75, idle_e))
                r_in = eff_r + 2.5
                r_out = r_in + 3.0 + e * 12.0
                p0 = (int(round(cx_i + self._tick_cos[ti] * r_in)), int(round(cy_i + self._tick_sin[ti] * r_in)))
                p1 = (int(round(cx_i + self._tick_cos[ti] * r_out)), int(round(cy_i + self._tick_sin[ti] * r_out)))
                # Gold-to-cream luminous tick color
                col = (
                    int(round(70 + 135 * e)),
                    int(round(190 + 55 * e)),
                    255,
                )
                tick_a = w2 * (0.28 + 0.44 * e)
                cv2.line(fx_bgr, p0, p1, col, 2, cv2.LINE_AA)
                cv2.line(fx_a, p0, p1, float(tick_a), 2, cv2.LINE_AA)

        # Subtle Gaussian bloom on background effects so rings & ticks look broadcast-silky
        if np.any(fx_a > 0.008):
            fx_glow = cv2.GaussianBlur(fx_a, (5, 5), 1.3) * 0.55
            eff_fx_a = np.clip(np.maximum(fx_a, fx_glow), 0.0, 0.85)[:, :, None]
            blend_rgba_onto(frame_bgr, ox, oy, fx_bgr, eff_fx_a)

        # --- Layer B: Warped circular portrait medallion ---
        M = cv2.getRotationMatrix2D((self.bw * 0.5, self.bh * 0.5), angle_deg, scale)
        M[0, 2] += (self.lcx - self.bw * 0.5) + shift_x
        M[1, 2] += (self.lcy - self.bh * 0.5) + shift_y

        warped_bgr = cv2.warpAffine(
            self.src_bgr, M, (self.cw, self.ch),
            flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0),
        )
        warped_a = cv2.warpAffine(
            self.src_alpha, M, (self.cw, self.ch),
            flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0,
        )

        # Mode 1 interior diagonal glass-glint sweep (clipped strictly inside the portrait mask)
        if w1 > 0.01:
            glint_phase = (t % 5.5) / 5.5
            if glint_phase < 0.34:
                u_g = glint_phase / 0.34
                band_pos = -1.65 + u_g * 3.30
                band = np.exp(-((self._diag - band_pos) ** 2) / 0.045).astype(np.float32)
                glint_a = band * (0.14 * w1 * math.sin(math.pi * u_g)) * (warped_a > 0.4).astype(np.float32)
                if np.any(glint_a > 0.005):
                    g_col = np.array([218.0, 242.0, 255.0], dtype=np.float32)
                    warped_bgr = np.clip(
                        warped_bgr.astype(np.float32) * (1.0 - glint_a[:, :, None]) + g_col * glint_a[:, :, None],
                        0, 255,
                    ).astype(np.uint8)

        blend_rgba_onto(frame_bgr, ox, oy, warped_bgr, warped_a[:, :, None])

        # --- Layer C (on top of rim): Mode 1 rotating specular rim arc + subtle ON-AIR dot ---
        if w1 > 0.01:
            rim_bgr = np.zeros((self.ch, self.cw, 3), dtype=np.uint8)
            rim_a = np.zeros((self.ch, self.cw), dtype=np.float32)
            r_rim = max(4, int(round(eff_r - 1.5)))
            start_deg = (t * 58.0) % 360.0
            # Soft rotating 24K specular arc along the golden bezel
            cv2.ellipse(
                rim_bgr, (cx_i, cy_i), (r_rim, r_rim), 0.0,
                start_deg, start_deg + 68.0, (215, 246, 255), 3, cv2.LINE_AA,
            )
            cv2.ellipse(
                rim_a, (cx_i, cy_i), (r_rim, r_rim), 0.0,
                start_deg, start_deg + 68.0, float(0.46 * w1), 3, cv2.LINE_AA,
            )
            # Subtle pulsing crimson-gold ON-AIR pinpoint dot at upper-right rim (-42 deg)
            dot_rad = math.radians(-42.0)
            dot_x = int(round(cx_i + math.cos(dot_rad) * (eff_r + 1.5)))
            dot_y = int(round(cy_i + math.sin(dot_rad) * (eff_r + 1.5)))
            dot_pulse = 0.55 + 0.45 * math.sin(math.tau * 0.75 * t)
            dot_alpha = w1 * (0.48 + 0.38 * dot_pulse * (0.65 + 0.35 * voc_lvl))
            cv2.circle(rim_bgr, (dot_x, dot_y), 7, (42, 72, 238), -1, cv2.LINE_AA)
            cv2.circle(rim_a, (dot_x, dot_y), 7, float(dot_alpha * 0.34), -1, cv2.LINE_AA)
            cv2.circle(rim_bgr, (dot_x, dot_y), 4, (58, 72, 250), -1, cv2.LINE_AA)
            cv2.circle(rim_a, (dot_x, dot_y), 4, float(dot_alpha), -1, cv2.LINE_AA)
            cv2.circle(rim_bgr, (dot_x - 1, dot_y - 1), 1, (220, 235, 255), -1, cv2.LINE_AA)
            cv2.circle(rim_a, (dot_x - 1, dot_y - 1), 1, float(dot_alpha), -1, cv2.LINE_AA)
            blend_rgba_onto(frame_bgr, ox, oy, rim_bgr, np.clip(rim_a, 0.0, 0.95)[:, :, None])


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
    cap_x, cap_y = 340, 892
    badge_anim = NewsReporterBadgeAnimator(badge_bgr, badge_alpha)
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

            badge_anim.draw_onto(frame_bgr, g_f, spec)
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

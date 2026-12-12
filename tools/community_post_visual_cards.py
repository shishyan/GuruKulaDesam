#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Mobile-First UX Engine for All Guru Kula Desam & Tamil Daily Life Community Posts
========================================================================================
Solves YouTube's mobile (2-line / ~70-char) & desktop (4-line) caption truncation above
`1:1` image carousels across ALL Community Post series:
  1. `இந்நாள், நன்னாள்!` (Daily Temple Alankaram, Abhishekam, Ticket & Travel Guides)
  2. `நன்றி மறவோம்!` (Daily Ruling Deity Gratitude, Mantra/Pathigam & Debt-Pacification)
  3. `அறிவோம், அறநெறி!` (@Guru-Kula-Desam Daily Purana & Dharma Editorial Posts @ `5:30 AM IST`)
  4. `@TamilDailyLife` 3-Category Daily Posts (`பஞ்சாங்கம்`, `ராசி பலன்கள்`, `மகளிர் நலம் & சமையல்`)

Guarantees:
  - Uses pure Tamil + ASCII glyphs supported 100% by `NotoSansTamil-Bold` / `NotoSansTamil-Regular`
    with HarfBuzz/Raqm shaping (`0` tofu boxes — never relies on Latin-only symbols or `\u00b7`/`&`
    that some Tamil-only TTF subsets omit).
  - Compact 2-Line Above-the-Fold Teaser (`build_mobile_first_header`):
      Line 1: `<Series> | <Compact Subject>`
      Line 2 (ZERO blank line after Line 1!): `<What's Inside Summary> உள்ளே ->`
  - Slide 1 (`stamp_hero_banner_1x1`): Clean bottom translucent ribbon (`~22%` height) over the
    unobstructed real temple photograph / sacred artwork.
  - Slide 2 (`render_summary_slide_1x1`): High-contrast Tamil Sacred Summary Card so mobile viewers
    swiping the image carousel can read the Mantra / 4-line Pathigam / Key Timings right on the card!
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

# Prefer repo-bundled full-Unicode NotoSansTamil (with complete Tamil + ASCII coverage) over UI-subset fonts!
REPO_FONTS_DIR = Path(__file__).resolve().parent.parent / "data" / "fonts"
BOLD_FONT_CANDIDATES = [
    str(REPO_FONTS_DIR / "NotoSansTamil-Bold.ttf"),
    "/home/shishyan/GuruKulaDesam_Local/ep18_srirangam/fonts/NotoSansTamil-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansTamil-ExtraBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansTamil-SemiCondensedBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansTamilUI-Bold.ttf",
]
REG_FONT_CANDIDATES = [
    str(REPO_FONTS_DIR / "NotoSansTamil-Regular.ttf"),
    "/home/shishyan/GuruKulaDesam_Local/ep18_srirangam/fonts/NotoSansTamil-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansTamil-SemiCondensedMedium.ttf",
]


def _sanitize_card_text(text: str) -> str:
    """Replaces symbols that Tamil-subset TTFs lack (`·`, `•`, `&`, English `Read more`) with clean Tamil/ASCII."""
    s = (text or "")
    s = s.replace("·", "|").replace("•", "-").replace("—", "-").replace("–", "-")
    s = s.replace(" & ", " மற்றும் ")
    return s


def _pick_font_path(candidates: list[str]) -> str:
    for p in candidates:
        if Path(p).exists():
            return p
    raise FileNotFoundError("No Tamil NotoSansTamil TTF font found! Install `fonts-noto-core fonts-taml`.")


def load_tamil_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    path = _pick_font_path(BOLD_FONT_CANDIDATES if bold else REG_FONT_CANDIDATES)
    layout = ImageFont.Layout.RAQM if hasattr(ImageFont, "Layout") else 0
    try:
        return ImageFont.truetype(path, size=size, layout_engine=layout)
    except Exception:
        return ImageFont.truetype(path, size=size)


def compact_subject_ta(raw: str, max_chars: int = 44) -> str:
    """Shortens long ceremonial prefixes in Line 1 cleanly at word boundaries (NEVER slices a Tamil word mid-syllable!)."""
    s = (raw or "").strip()
    s = s.replace("அருள்மிகு ", "")
    for sep in (" — ", " - "):
        if sep in s and len(s) > max_chars:
            parts = [p.strip() for p in s.split(sep) if p.strip()]
            s = parts[-1] if len(parts[-1]) >= 14 else " - ".join(parts)
    if len(s) > max_chars:
        words = s.split()
        acc: list[str] = []
        for w in words:
            cand = (" ".join([*acc, w])).strip()
            if len(cand) <= max_chars or not acc:
                acc.append(w)
            else:
                break
        s = " ".join(acc).rstrip(" |,-–—")
    return s


def build_mobile_first_header(
    series_ta: str,
    subject_ta: str,
    contents_cue_ta: str,
    sub_context_ta: str = "",
) -> str:
    """
    Constructs the above-the-fold opening block with NO blank line between Line 1 and Line 2:
      Line 1 (Mobile Line 1, <= 40 chars total, strictly word-boundary preserved):
        `<Series> | <Compact Subject>`
      Line 2 (Mobile Line 2 right before `...Read more`):
        `<What's Inside Cue> உள்ளே ->`
      Line 3 (Desktop Lines 3–4 preview): `<sub_context_ta>` (optional)
    """
    max_subj = max(20, 40 - len(series_ta.strip()) - 3)
    short_subj = compact_subject_ta(subject_ta, max_chars=max_subj)
    line1 = f"{series_ta.strip()} | {short_subj}"
    cue = contents_cue_ta.strip().rstrip(".")
    if "உள்ளே" not in cue:
        cue = f"{cue} உள்ளே ->"
    if sub_context_ta.strip():
        return f"{line1}\n{cue}\n{sub_context_ta.strip()}"
    return f"{line1}\n{cue}"


def _wrap_tamil_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
    max_lines: int = 4,
) -> list[str]:
    clean = _sanitize_card_text(text)
    out: list[str] = []
    for raw_para in clean.splitlines():
        words = raw_para.strip().split()
        if not words:
            continue
        cur = words[0]
        for w in words[1:]:
            trial = f"{cur} {w}"
            bbox = draw.textbbox((0, 0), trial, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                cur = trial
            else:
                out.append(cur)
                cur = w
                if len(out) >= max_lines:
                    break
        if len(out) >= max_lines:
            break
        out.append(cur)
        if len(out) >= max_lines:
            break
    return out[:max_lines]


def stamp_hero_banner_1x1(
    src_jpg: Path,
    dst_jpg: Path,
    series_badge_ta: str,
    title_ta: str,
    subtitle_ta: str,
    size: int = 1080,
) -> Path:
    """
    Creates Slide 1 (`1080x1080` `1:1`):
      - Preserves the upper ~76% of the real temple photograph or sacred artwork 100% clean.
      - Adds a smooth bottom gradient + crisp Tamil title & gold contents-cue line at the bottom.
    """
    badge_clean = _sanitize_card_text(series_badge_ta)
    title_clean = _sanitize_card_text(title_ta)
    sub_clean = _sanitize_card_text(subtitle_ta)

    base = Image.open(src_jpg)
    base = ImageOps.exif_transpose(base).convert("RGB")
    base = ImageOps.fit(base, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.40))
    canvas = base.convert("RGBA")

    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y in range(700, size):
        t = (y - 700) / float(size - 700)
        alpha = int(round(238 * (t ** 1.35)))
        gdraw.line([(0, y), (size, y)], fill=(10, 12, 22, min(242, alpha)))
    canvas = Image.alpha_composite(canvas, grad)

    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_badge = load_tamil_font(22, bold=True)
    font_title = load_tamil_font(33, bold=True)
    font_sub = load_tamil_font(22, bold=False)

    pad_x = 44
    max_text_w = size - (pad_x * 2)

    title_lines = _wrap_tamil_lines(draw, title_clean, font_title, max_width=max_text_w, max_lines=2)
    sub_lines = _wrap_tamil_lines(draw, sub_clean, font_sub, max_width=max_text_w, max_lines=1)

    line_h_title = 45
    block_h = 46 + (len(title_lines) * line_h_title) + 14 + (len(sub_lines) * 32)
    y_cursor = size - 36 - block_h

    b_box = draw.textbbox((0, 0), badge_clean, font=font_badge)
    bw = (b_box[2] - b_box[0]) + 32
    bh = 38
    draw.rounded_rectangle([pad_x, y_cursor, pad_x + bw, y_cursor + bh], radius=19, fill=(245, 184, 46, 245))
    draw.text((pad_x + 16, y_cursor + 5), badge_clean, font=font_badge, fill=(20, 16, 10, 255))
    y_cursor += bh + 12

    for tl in title_lines:
        draw.text((pad_x + 2, y_cursor + 2), tl, font=font_title, fill=(0, 0, 0, 210))
        draw.text((pad_x, y_cursor), tl, font=font_title, fill=(255, 252, 242, 255))
        y_cursor += line_h_title

    y_cursor += 6
    for sl in sub_lines:
        draw.text((pad_x, y_cursor), sl, font=font_sub, fill=(252, 211, 106, 255))

    out_rgb = Image.alpha_composite(canvas, overlay).convert("RGB")
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    out_rgb.save(dst_jpg, "JPEG", quality=92, optimize=True)
    return dst_jpg


def render_summary_slide_1x1(
    bg_jpg: Path,
    dst_jpg: Path,
    series_badge_ta: str,
    title_ta: str,
    meta_line_ta: str,
    sections: Sequence[tuple[str, Sequence[str]]],
    footer_ta: str = "முழு விவரம் அறிய மேலே உள்ள பதிவை விரித்துப் படிக்கவும் ->",
    size: int = 1080,
) -> Path:
    """
    Creates Slide 2 (`1080x1080` `1:1`) — High-contrast Tamil Sacred Summary Card.
    """
    badge_clean = _sanitize_card_text(series_badge_ta)
    title_clean = _sanitize_card_text(title_ta)
    meta_clean = _sanitize_card_text(meta_line_ta)
    footer_clean = _sanitize_card_text(footer_ta)

    bg = Image.open(bg_jpg)
    bg = ImageOps.exif_transpose(bg).convert("RGB")
    bg = ImageOps.fit(bg, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    bg = ImageEnhance.Brightness(bg).enhance(0.24).filter(ImageFilter.GaussianBlur(radius=18))
    canvas = bg.convert("RGBA")

    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    draw.rounded_rectangle(
        [34, 34, size - 34, size - 34],
        radius=28,
        fill=(14, 18, 32, 214),
        outline=(245, 184, 46, 155),
        width=2,
    )

    font_badge = load_tamil_font(22, bold=True)
    font_title = load_tamil_font(30, bold=True)
    font_meta = load_tamil_font(21, bold=False)
    font_sec_hdr = load_tamil_font(24, bold=True)
    font_body = load_tamil_font(22, bold=False)
    font_footer = load_tamil_font(21, bold=True)

    pad_x = 68
    max_w = size - (pad_x * 2)
    y = 62

    bb = draw.textbbox((0, 0), badge_clean, font=font_badge)
    bw = (bb[2] - bb[0]) + 30
    draw.rounded_rectangle([pad_x, y, pad_x + bw, y + 36], radius=18, fill=(245, 184, 46, 245))
    draw.text((pad_x + 15, y + 5), badge_clean, font=font_badge, fill=(20, 16, 10, 255))
    y += 50

    for tl in _wrap_tamil_lines(draw, title_clean, font_title, max_w, max_lines=2):
        draw.text((pad_x, y), tl, font=font_title, fill=(255, 251, 238, 255))
        y += 41

    if meta_clean.strip():
        y += 4
        for ml in _wrap_tamil_lines(draw, meta_clean, font_meta, max_w, max_lines=2):
            draw.text((pad_x, y), ml, font=font_meta, fill=(252, 211, 106, 240))
            y += 30

    y += 12
    draw.line([(pad_x, y), (size - pad_x, y)], fill=(245, 184, 46, 110), width=2)
    y += 18

    max_y = size - 105
    for sec_title, sec_lines in sections:
        if y >= max_y - 48:
            break
        draw.text((pad_x, y), _sanitize_card_text(sec_title), font=font_sec_hdr, fill=(251, 191, 36, 255))
        y += 35
        for item in sec_lines:
            wrapped = _wrap_tamil_lines(draw, item.strip(), font_body, max_w - 16, max_lines=3)
            if y + len(wrapped) * 32 > max_y:
                break
            for w_idx, wl in enumerate(wrapped):
                x_off = pad_x if w_idx == 0 else (pad_x + 18)
                draw.text((x_off, y), wl, font=font_body, fill=(241, 245, 249, 255))
                y += 32
            y += 6
        y += 12

    draw.line([(pad_x, size - 88), (size - pad_x, size - 88)], fill=(245, 184, 46, 90), width=1)
    draw.text((pad_x, size - 72), footer_clean, font=font_footer, fill=(252, 211, 106, 255))

    out_rgb = Image.alpha_composite(canvas, overlay).convert("RGB")
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    out_rgb.save(dst_jpg, "JPEG", quality=92, optimize=True)
    return dst_jpg

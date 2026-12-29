#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mobile-First Visual Card & Header Engine for Regional YouTube Community Posts
=============================================================================
Supports:
  - Hindi (`hi` / Devanagari) -> `@gurukuladesh` (`UCcXkGJTnuIt6vvxLuHHnvSw`)
  - Telugu (`te` / Telugu)    -> `@gurukuladesham` (`UClZW0b1C8ff-ripxIkxmAkw`)

Guarantees:
  - Uses repo-bundled full-Unicode `NotoSansDevanagari-{Bold,Regular}.ttf` &
    `NotoSansTelugu-{Bold,Regular}.ttf` with HarfBuzz/Raqm complex script shaping
    (zero broken matras/ottulu, zero tofu boxes).
  - Strict script purity (ZERO Tamil script `[\u0B80-\u0BFF]`, ZERO emojis/pictographs).
  - Compact 2-Line Above-the-Fold Teaser (`build_mobile_header_indic`):
      Line 1: `<Series> | <Compact Subject>`
      Line 2 (ZERO blank line after Line 1): `<Contents Cue> ->`
  - Slide 1 (`stamp_hero_banner_indic_1x1`): Clean bottom gradient ribbon (`~24%` height)
    over real temple photo or 1:1 sacred artwork.
  - Slide 2 (`render_summary_slide_indic_1x1`): High-contrast Sacred Summary Card.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

REPO_FONTS_DIR = Path(__file__).resolve().parent.parent / "data" / "fonts"

FONT_CANDIDATES: dict[str, dict[str, list[str]]] = {
    "hi": {
        "bold": [
            str(REPO_FONTS_DIR / "NotoSansDevanagari-Bold.ttf"),
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-ExtraBold.ttf",
        ],
        "regular": [
            str(REPO_FONTS_DIR / "NotoSansDevanagari-Regular.ttf"),
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Medium.ttf",
        ],
    },
    "te": {
        "bold": [
            str(REPO_FONTS_DIR / "NotoSansTelugu-Bold.ttf"),
            "/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansTelugu-ExtraBold.ttf",
        ],
        "regular": [
            str(REPO_FONTS_DIR / "NotoSansTelugu-Regular.ttf"),
            "/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansTelugu-Medium.ttf",
        ],
    },
}

FORBIDDEN_CTA_TOKENS = (
    "subscribe",
    "smash that like",
    "hit the bell",
    "click the bell",
    "leave a comment",
    "comment below",
    "follow for more",
    "सब्स्क्राइब",
    "सब्सक्राइब",
    "बेल आइकन",
    "लाइक करें",
    "शेयर करें",
    "कमेंट करें",
    "సబ్‌స్క్రైబ్",
    "సబ్స్క్రైబ్",
    "బెల్ ఐకాన్",
    "లైక్ చేయండి",
    "షేర్ చేయండి",
    "కామెంట్ చేయండి",
    "சப்ஸ்கிரைப்",
)


def strip_decorative_unicode_indic(text: str, lang: str) -> str:
    """Keep only target Indic script + clean ASCII punctuation (zero emojis, zero Tamil)."""
    cleaned: list[str] = []
    for ch in text or "":
        cp = ord(ch)
        if ch in ("\n", "\t") or (0x20 <= cp <= 0x7E):
            cleaned.append(ch)
        elif lang == "hi" and (0x0900 <= cp <= 0x097F or cp in (0x200C, 0x200D)):
            cleaned.append(ch)
        elif lang == "te" and (0x0C00 <= cp <= 0x0C7F or cp in (0x200C, 0x200D)):
            cleaned.append(ch)
        elif cp in (0x2013, 0x2014):
            cleaned.append("-")
        elif cp in (0x2018, 0x2019, 0x201C, 0x201D):
            cleaned.append("'")
        elif cp == 0x00B7 or cp == 0x2022:
            cleaned.append("|")
    return "".join(cleaned)


def assert_regional_purity(text: str, lang: str, ctx: str = "") -> None:
    """Hard invariant: zero Tamil script, zero cross-script bleed, zero CTA."""
    ta = re.findall(r"[\u0B80-\u0BFF]+", text or "")
    if ta:
        raise AssertionError(f"Tamil script leaked into {lang} ({ctx}): {ta[:3]}")
    if lang == "hi":
        te = re.findall(r"[\u0C00-\u0C7F]+", text or "")
        if te:
            raise AssertionError(f"Telugu script leaked into Hindi ({ctx}): {te[:3]}")
    elif lang == "te":
        hi = re.findall(r"[\u0900-\u097F]+", text or "")
        if hi:
            raise AssertionError(f"Devanagari leaked into Telugu ({ctx}): {hi[:3]}")
    low = (text or "").lower()
    for kw in FORBIDDEN_CTA_TOKENS:
        if kw.lower() in low:
            raise AssertionError(f"Zero-CTA violation in {lang} ({ctx}): {kw!r}")


def _sanitize_card_text(text: str, lang: str) -> str:
    s = strip_decorative_unicode_indic(text, lang)
    s = s.replace(" & ", " / ").replace("—", "-").replace("–", "-")
    return re.sub(r"[ \t]+", " ", s).strip()


def load_indic_font(lang: str, size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    style = "bold" if bold else "regular"
    for p in FONT_CANDIDATES[lang][style]:
        if Path(p).exists():
            layout = ImageFont.Layout.RAQM if hasattr(ImageFont, "Layout") else 0
            try:
                return ImageFont.truetype(p, size=size, layout_engine=layout)
            except Exception:
                return ImageFont.truetype(p, size=size)
    raise FileNotFoundError(f"Missing Noto font for lang={lang} ({style})")


def compact_subject_indic(raw: str, max_chars: int = 44) -> str:
    s = (raw or "").strip()
    if len(s) > max_chars:
        words = s.split()
        acc: list[str] = []
        for w in words:
            cand = " ".join([*acc, w]).strip()
            if len(cand) <= max_chars or not acc:
                acc.append(w)
            else:
                break
        s = " ".join(acc).rstrip(" |,-")
    return s


def build_mobile_header_indic(
    lang: str,
    series_local: str,
    subject_local: str,
    contents_cue_local: str,
    sub_context_local: str = "",
) -> str:
    """
    Constructs mobile-first above-the-fold opening block with ZERO blank line between Line 1 and Line 2.
    """
    max_subj = max(20, 44 - len(series_local.strip()) - 3)
    short_subj = compact_subject_indic(subject_local, max_chars=max_subj)
    line1 = f"{series_local.strip()} | {short_subj}"
    cue = contents_cue_local.strip().rstrip(".")
    if "->" not in cue:
        suffix = "अंदर पढ़ें ->" if lang == "hi" else "లోపల చదవండి ->"
        cue = f"{cue} {suffix}"
    if sub_context_local.strip():
        return f"{line1}\n{cue}\n{sub_context_local.strip()}"
    return f"{line1}\n{cue}"


def _wrap_indic_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
    lang: str,
    max_lines: int = 4,
) -> list[str]:
    clean = _sanitize_card_text(text, lang)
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


def stamp_hero_banner_indic_1x1(
    src_jpg: Path,
    dst_jpg: Path,
    lang: str,
    series_badge: str,
    title_local: str,
    subtitle_local: str,
    size: int = 1080,
) -> Path:
    """Slide 1 (`1080x1080` `1:1`): Unobstructed upper ~74% sacred artwork/temple photo + crisp bottom Indic banner."""
    badge_clean = _sanitize_card_text(series_badge, lang)
    title_clean = _sanitize_card_text(title_local, lang)
    sub_clean = _sanitize_card_text(subtitle_local, lang)
    assert_regional_purity(f"{badge_clean} {title_clean} {sub_clean}", lang, "hero_banner")

    base = Image.open(src_jpg)
    base = ImageOps.exif_transpose(base).convert("RGB")
    base = ImageOps.fit(base, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.40))
    canvas = base.convert("RGBA")

    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y in range(685, size):
        t = (y - 685) / float(size - 685)
        alpha = int(round(240 * (t ** 1.32)))
        gdraw.line([(0, y), (size, y)], fill=(12, 14, 26, min(244, alpha)))
    canvas = Image.alpha_composite(canvas, grad)

    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_badge = load_indic_font(lang, 24 if lang == "hi" else 22, bold=True)
    font_title = load_indic_font(lang, 36 if lang == "hi" else 33, bold=True)
    font_sub = load_indic_font(lang, 24 if lang == "hi" else 22, bold=False)

    pad_x = 44
    max_text_w = size - (pad_x * 2)

    title_lines = _wrap_indic_lines(draw, title_clean, font_title, max_text_w, lang, max_lines=2)
    sub_lines = _wrap_indic_lines(draw, sub_clean, font_sub, max_text_w, lang, max_lines=1)

    line_h_title = 50 if lang == "hi" else 48
    bh = 44
    block_h = bh + 14 + (len(title_lines) * line_h_title) + 12 + (len(sub_lines) * 34)
    y_cursor = size - 36 - block_h

    b_box = draw.textbbox((0, 0), badge_clean, font=font_badge)
    bw = min(max_text_w, (b_box[2] - b_box[0]) + 36)
    pill_fill = (245, 174, 38, 248) if lang == "hi" else (245, 184, 46, 248)
    draw.rounded_rectangle([pad_x, y_cursor, pad_x + bw, y_cursor + bh], radius=22, fill=pill_fill)
    draw.text((pad_x + 18, y_cursor + 7), badge_clean, font=font_badge, fill=(20, 14, 8, 255))
    y_cursor += bh + 14

    for tl in title_lines:
        draw.text((pad_x + 2, y_cursor + 2), tl, font=font_title, fill=(0, 0, 0, 215))
        draw.text((pad_x, y_cursor), tl, font=font_title, fill=(255, 252, 242, 255))
        y_cursor += line_h_title

    y_cursor += 6
    for sl in sub_lines:
        draw.text((pad_x, y_cursor), sl, font=font_sub, fill=(253, 216, 110, 255))

    out_rgb = Image.alpha_composite(canvas, overlay).convert("RGB")
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    out_rgb.save(dst_jpg, "JPEG", quality=92, optimize=True)
    return dst_jpg


def render_summary_slide_indic_1x1(
    bg_jpg: Path,
    dst_jpg: Path,
    lang: str,
    series_badge: str,
    title_local: str,
    meta_line: str,
    sections: Sequence[tuple[str, Sequence[str]]],
    footer_local: str = "",
    size: int = 1080,
) -> Path:
    """Slide 2 (`1080x1080` `1:1`): High-contrast Devanagari or Telugu Sacred Summary Card."""
    if not footer_local:
        footer_local = (
            "संपूर्ण विवरण के लिए ऊपर दिए गए लेख को विस्तार से पढ़ें ->"
            if lang == "hi"
            else "పూర్తి వివరాల కోసం పై పోస్ట్ ను విస్తరించి చదవండి ->"
        )
    badge_clean = _sanitize_card_text(series_badge, lang)
    title_clean = _sanitize_card_text(title_local, lang)
    meta_clean = _sanitize_card_text(meta_line, lang)
    footer_clean = _sanitize_card_text(footer_local, lang)

    bg = Image.open(bg_jpg)
    bg = ImageOps.exif_transpose(bg).convert("RGB")
    bg = ImageOps.fit(bg, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    bg = ImageEnhance.Brightness(bg).enhance(0.24).filter(ImageFilter.GaussianBlur(radius=18))
    canvas = bg.convert("RGBA")

    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    border_col = (245, 168, 38, 165) if lang == "hi" else (245, 184, 46, 165)
    card_fill = (18, 15, 30, 218) if lang == "hi" else (14, 18, 32, 218)
    draw.rounded_rectangle(
        [34, 34, size - 34, size - 34],
        radius=28,
        fill=card_fill,
        outline=border_col,
        width=2,
    )

    font_badge = load_indic_font(lang, 24 if lang == "hi" else 22, bold=True)
    font_title = load_indic_font(lang, 33 if lang == "hi" else 30, bold=True)
    font_meta = load_indic_font(lang, 23 if lang == "hi" else 21, bold=False)
    font_sec_hdr = load_indic_font(lang, 26 if lang == "hi" else 24, bold=True)
    font_body = load_indic_font(lang, 24 if lang == "hi" else 22, bold=False)
    font_footer = load_indic_font(lang, 22 if lang == "hi" else 20, bold=True)

    pad_x = 66
    max_w = size - (pad_x * 2)
    y = 60

    bb = draw.textbbox((0, 0), badge_clean, font=font_badge)
    bw = min(max_w, (bb[2] - bb[0]) + 34)
    draw.rounded_rectangle([pad_x, y, pad_x + bw, y + 40], radius=20, fill=(245, 184, 46, 245))
    draw.text((pad_x + 17, y + 6), badge_clean, font=font_badge, fill=(20, 14, 8, 255))
    y += 56

    for tl in _wrap_indic_lines(draw, title_clean, font_title, max_w, lang, max_lines=2):
        draw.text((pad_x, y), tl, font=font_title, fill=(255, 251, 238, 255))
        y += 45

    if meta_clean:
        y += 4
        for ml in _wrap_indic_lines(draw, meta_clean, font_meta, max_w, lang, max_lines=2):
            draw.text((pad_x, y), ml, font=font_meta, fill=(252, 211, 106, 242))
            y += 33

    y += 12
    draw.line([(pad_x, y), (size - pad_x, y)], fill=(245, 184, 46, 115), width=2)
    y += 18

    max_y = size - 108
    for sec_title, sec_lines in sections:
        if y >= max_y - 52:
            break
        st = _sanitize_card_text(sec_title, lang)
        assert_regional_purity(st, lang, "summary_sec_title")
        draw.text((pad_x, y), st, font=font_sec_hdr, fill=(251, 191, 36, 255))
        y += 38
        for item in sec_lines:
            clean_it = _sanitize_card_text(item, lang)
            assert_regional_purity(clean_it, lang, "summary_sec_item")
            wrapped = _wrap_indic_lines(draw, clean_it, font_body, max_w - 16, lang, max_lines=3)
            if y + len(wrapped) * 35 > max_y:
                break
            for w_idx, wl in enumerate(wrapped):
                x_off = pad_x if w_idx == 0 else (pad_x + 18)
                draw.text((x_off, y), wl, font=font_body, fill=(241, 245, 249, 255))
                y += 35
            y += 6
        y += 12

    draw.line([(pad_x, size - 90), (size - pad_x, size - 90)], fill=(245, 184, 46, 95), width=1)
    draw.text((pad_x, size - 74), footer_clean, font=font_footer, fill=(252, 211, 106, 255))

    out_rgb = Image.alpha_composite(canvas, overlay).convert("RGB")
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    out_rgb.save(dst_jpg, "JPEG", quality=92, optimize=True)
    return dst_jpg

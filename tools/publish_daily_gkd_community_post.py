#!/usr/bin/env python3
"""
Daily @Guru-Kula-Desam Editorial Community Post Publisher
=========================================================
Reads `/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/YYYY-MM-DD/TamilDailyLife_YYYY-MM-DD_Script.md`,
distills the day's sacred Purana story, modern family reflection, and simple home/temple practice
into a clean, zero-emoji, zero-gimmick, zero-panchangam professional Tamil editorial blog post,
generates 3 context-matched 1:1 photorealistic sacred artworks via `gflow-headless`,
and publishes directly to `https://www.youtube.com/channel/UCPqB1A_WzpLJec6q69BOO3Q/posts`
via the local headless Chrome CDP session (`127.0.0.1:9225`).
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

CHANNEL_ID = "UCPqB1A_WzpLJec6q69BOO3Q"
POSTS_URL = f"https://www.youtube.com/channel/{CHANNEL_ID}/posts"
CDP_URL = "http://127.0.0.1:9225"
_LOCAL_DRIVE_ASSETS = Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life")
ASSETS_BASE = _LOCAL_DRIVE_ASSETS if _LOCAL_DRIVE_ASSETS.exists() else Path("/tmp/gkd_editorial_cloud_assets/tamil-daily-life")
EDITORIAL_POOL_DIR = ASSETS_BASE / "gkd_editorial_artworks_pool"
EDITORIAL_MANIFEST_PATH = ASSETS_BASE / "GKD_DAILY_EDITORIAL_MANIFEST.json"


def strip_decorative_unicode(text: str) -> str:
    """Remove all emojis, pictographs, dingbats, and decorative symbols while preserving Tamil, ASCII, and clean punctuation."""
    cleaned = []
    for ch in text:
        cp = ord(ch)
        if ch in ("\n", "\t") or (0x20 <= cp <= 0x7E) or (0x0B80 <= cp <= 0x0BFF) or cp in (0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D):
            cleaned.append(ch)
    return "".join(cleaned)


SERIES_NAME_TA = "அறிவோம், அறநெறி!"


def apply_mobile_teaser_to_editorial_post(post_text: str) -> str:
    """Ensures Line 1 is prefixed with `அறிவோம், அறநெறி! | ...` and Line 2 previews the story + moral with zero blank line."""
    from community_post_visual_cards import build_mobile_first_header

    lines = [ln.rstrip() for ln in post_text.strip().splitlines()]
    if not lines:
        return post_text
    raw_headline = lines[0].strip()
    for old_prefix in ("புராண அறநெறி | ", "அறிவோம், அறநெறி! | "):
        if raw_headline.startswith(old_prefix):
            raw_headline = raw_headline[len(old_prefix):].strip()
    core_subject = raw_headline.split("|")[0].strip() or raw_headline
    sub_source = raw_headline.split("|")[1].strip() if "|" in raw_headline else ""

    rest_idx = 1
    while rest_idx < len(lines) and not lines[rest_idx].strip():
        rest_idx += 1
    if rest_idx < len(lines) and "உள்ளே ->" in lines[rest_idx]:
        rest_idx += 1
        while rest_idx < len(lines) and not lines[rest_idx].strip():
            rest_idx += 1
    if rest_idx < len(lines) and sub_source and lines[rest_idx].strip() == f"புராண ஆதாரம்: {sub_source}":
        rest_idx += 1
        while rest_idx < len(lines) and not lines[rest_idx].strip():
            rest_idx += 1

    body = "\n".join(lines[rest_idx:]).strip()
    header = build_mobile_first_header(
        series_ta=SERIES_NAME_TA,
        subject_ta=core_subject,
        contents_cue_ta="புராண வரலாறு, வாழ்வியல் அறம் மற்றும் வழிபாட்டு மரபு உள்ளே ->",
        sub_context_ta=f"புராண ஆதாரம்: {sub_source}" if sub_source else "",
    )
    return f"{header}\n\n{body}"


def to_editorial_literary_tamil(script_text: str, meta: dict) -> tuple[str, list[str]]:
    """
    Use Gemini API (if GEMINI_API_KEY / GOOGLE_API_KEY is available) or clean deterministic rules
    to transform the spoken `TamilDailyLife_YYYY-MM-DD_Script.md` into a crisp, dignified,
    written literary Tamil (செந்தமிழ் / உரைநடை) editorial blog post:
    - Zero emojis or Unicode symbols (uses standard `- ` markdown dashes for bullets)
    - Zero Panchangam / date / tithi / nakshatra / diary greetings ("இன்று", "காலையில எழுந்ததும்...")
    - Zero clickbait or comment-begging tactics
    - Concise, timeless Story + Bullet-pointed Moral + timeless Spiritual Reflection.
    """
    # Check if an LLM key exists in GuruKulaDesam_Local/.env or environment
    env_vars = dict(os.environ)
    env_file = Path("/home/shishyan/GuruKulaDesam_Local/.env")
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                env_vars.setdefault(k.strip(), v.strip().strip('"').strip("'"))

    gemini_key = env_vars.get("GEMINI_API_KEY") or env_vars.get("GOOGLE_API_KEY")
    if gemini_key:
        import urllib.request
        prompt = f"""Transform the following spoken Tamil Purana storytelling script into a concise, dignified, professional Tamil editorial blog post (தூய எளிய உரைநடைத் தமிழ் — NOT colloquial spoken slang like 'கடைஞ்சாங்க/குடிச்சிட்டார்', NOT diary style, NO 'இன்று/நாளை', NO Panchangam/tithi/nakshatra/date details, NO emojis or decorative Unicode symbols, NO comment-begging/engagement bait).

Structure strictly as:
1. Clean Title Line: <புராணத் தலைப்பு> | <புராண நூல் பெயர்>
2. Two concise, vivid paragraphs narrating the sacred Purana story in dignified written Tamil prose (around 90–130 words total).
3. Section heading `வாழ்வியல் அறம்:` followed by 3 crisp bullet points starting with `- ` (ASCII hyphen + space) distilling the timeless psychological & family wisdom from the story.
4. Section heading `வழிபாட்டு மரபு:` followed by 2 crisp `- ` bullet points explaining the timeless spiritual/temple significance connected to this Purana (no daily schedule/diary commands).
5. One-sentence timeless closing reflection, followed on a new line by `சிவாயநம.`

Also return 3 English `gflow` image prompts (1:1 square, photorealistic South Indian sacred realism, zero text/UI icons) matching the 3 key visual moments of this specific Purana story.

Respond ONLY in valid JSON:
{{"post_ta": "...", "image_prompts": ["...", "...", "..."]}}

SOURCE SCRIPT:
{script_text}
"""
        body = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
        }).encode("utf-8")
        for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                req = urllib.request.Request(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={gemini_key}",
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=45) as resp:
                    res_json = json.loads(resp.read().decode("utf-8"))
                raw_txt = res_json["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(raw_txt)
                post_ta = apply_mobile_teaser_to_editorial_post(strip_decorative_unicode(parsed["post_ta"]).strip())
                prompts = [p for p in parsed.get("image_prompts", []) if isinstance(p, str)][:3]
                if post_ta and len(prompts) >= 3:
                    return post_ta, prompts
            except Exception as e:
                print(f"Gemini {model_name} fallback notice: {e}")

    # Deterministic fallback if no API key is configured
    return build_editorial_post_fallback(script_text, meta)


def build_editorial_post_fallback(script_text: str, meta: dict) -> tuple[str, list[str]]:
    """
    Parse the canonical `TamilDailyLife_YYYY-MM-DD_Script.md` and construct a clean,
    professional editorial blog post (Story + Moral + Practice — zero Panchangam, zero diary greetings, zero clickbait).
    """
    paras = [p.strip() for p in script_text.split("\n\n") if p.strip()]

    # Filter out conversational diary greetings, Panchangam date/tithi headers, and sign-offs:
    # Usually:
    #   paras[0]: "சிவாயநம! அன்பான சகோதர, சகோதரிகளே!..." (skip diary greeting)
    #   paras[1]: Date / Tamil Month / Tithi / Nakshatra (skip panchangam)
    #   paras[2]: Story lead-in ("இந்தப் புனிதமான... கதை இருக்கு") (skip conversational bridge)
    #   paras[3..k]: Purana Story narrative ("முன்னொரு காலத்துல...")
    #   Moral paragraph: ("நம்ம குடும்ப வாழ்க்கையிலயும்..." or "இந்தக் கதை...")
    #   Transition: "சரி, நம்ம வீட்டுல இன்னைக்கு செய்ய வேண்டியதை பார்க்கலாம்."
    #   Home practice paragraph
    #   Transition: "அப்புறம், ... எங்க போனா மனசுக்கு ரொம்ப நிறைவா இருக்கும்?"
    #   Temple darshan paragraph
    #   Closing summary + tomorrow teaser + சிவாயநம

    story_paras = []
    moral_para = ""
    home_para = ""
    temple_para = ""
    closing_thought = ""

    mode = "scan"
    for p in paras:
        if p.startswith("சிவாயநம") and len(p) < 120:
            continue
        if any(k in p for k in ["நட்சத்திரமும்", "பக்ஷ", "திதியும்"]) and len(story_paras) == 0:
            continue
        if p.endswith("கதை இருக்கு.") or p.endswith("வரலாறு இருக்கு."):
            continue
        if "திரும்பவும் உங்களைப் பார்க்கிறேன்" in p:
            continue
        if "செய்ய வேண்டியதை பார்க்கலாம்" in p or "செய்ய வேண்டியதைப் பார்க்கலாம்" in p:
            mode = "home"
            continue
        if "மனசுக்கு ரொம்ப நிறைவா இருக்கும்" in p:
            mode = "temple"
            continue

        if mode == "scan":
            if "குடும்ப வாழ்க்கையிலயும்" in p or "பாடத்தைச் சொல்லுது" in p or "உண்மையைச் சொல்லுது" in p:
                moral_para = p
                mode = "after_moral"
            elif p.startswith("முன்னொரு") or len(story_paras) > 0:
                story_paras.append(p)
        elif mode == "after_moral":
            story_paras.append(p)
        elif mode == "home" and not home_para:
            home_para = p
            mode = "after_home"
        elif mode == "temple" and not temple_para:
            temple_para = p
            mode = "closing"
        elif mode == "closing" and not closing_thought:
            closing_thought = p

    # Clean conversational filler phrases into polished editorial Tamil prose
    def polish_prose(t: str) -> str:
        t = re.sub(r"நம்ம குடும்ப வாழ்க்கையிலயும் இந்தக் கதை எவ்வளவு பெரிய (உண்மையைச்|பாடத்தைச்) சொல்லுது பார்த்தீங்களா\?\s*", "", t)
        return t.strip()

    moral_clean = polish_prose(moral_para)

    title_ta = meta.get("title_ta", "").strip()
    purana_ta = meta.get("purana_source", "").strip()

    # Infer accurate title from story if STORY_METADATA has a mismatched title
    if "திருநீலகண்டர்" in script_text and "திருநீலகண்டர்" not in title_ta:
        headline = "திருநீலகண்டர் வரலாறும் பிரதோஷத் தத்துவமும் | சிவபுராணம்"
    elif title_ta and purana_ta:
        headline = f"{title_ta} | {purana_ta}"
    elif title_ta:
        headline = title_ta
    else:
        headline = "இன்றைய புராண வரலாறும் வாழ்வியல் நீதியும்"

    sections = [headline]

    if story_paras:
        sections.append("\n\n".join(story_paras))

    if moral_clean:
        sentences = [s.strip() for s in re.split(r"(?<=[.!])\s+", moral_clean) if s.strip()]
        bullets = "\n".join(f"- {s}" for s in sentences)
        sections.append(f"வாழ்வியல் அறம்:\n{bullets}")

    practice_bullets = []
    if home_para:
        hp = re.sub(r"[^.!]*நட்சத்திரம்[^.!]*[.!]\s*", "", home_para).strip()
        if hp:
            practice_bullets.append(f"- இல்லற வழிபாடு: {hp}")
    if temple_para:
        practice_bullets.append(f"- ஆலய வழிபாடு: {temple_para}")

    if practice_bullets:
        sections.append("வழிபாட்டு மரபு:\n" + "\n".join(practice_bullets))

    if closing_thought:
        sections.append(f"{closing_thought}\n\nசிவாயநம.")
    else:
        sections.append("சிவாயநம.")

    full_post = apply_mobile_teaser_to_editorial_post(strip_decorative_unicode("\n\n".join(sections)))

    # Build 3 context-specific gflow prompts from the story
    prompts = [
        f"Photorealistic South Indian sacred realism depicting the opening scene of {headline}: ancient Vedic Purana divine epic setting, warm golden temple lamp lighting, dramatic sacred atmosphere, pure artwork with zero text or UI icons",
        f"Photorealistic South Indian sacred realism depicting the divine spiritual climax of {headline}: radiant deity grace in classical Chola temple iconography, warm golden rim lighting, pure artwork with zero text or UI icons",
        f"Photorealistic South Indian sacred realism depicting serene twilight darshan and lamp worship at an ancient Chola granite temple sanctum with brass oil lamps and sacred flowers, pure artwork with zero text or UI icons",
    ]
    return full_post, prompts


def ensure_gflow_images(post_dir: Path, prompts: list[str], date_str: str = "", skip_gflow: bool = False) -> list[Path]:
    """Ensure at least 3 1:1 gflow images exist in post_dir (generating locally via gflow-headless or drawing from the 96-artwork cloud pool)."""
    import shutil
    existing = sorted(post_dir.glob("gflow_0*.jpg")) + sorted(post_dir.glob("gflow_0*.png"))
    if len(existing) >= 3:
        return existing[:5]

    generated = []
    if not skip_gflow and shutil.which("gflow-headless"):
        env = os.environ.copy()
        env["GFLOW_CLI_LEASE_WAIT_SECONDS"] = "180"
        for idx, prompt in enumerate(prompts, start=1):
            out_file = post_dir / f"gflow_{idx:02d}.jpg"
            if out_file.exists() and out_file.stat().st_size > 20_000:
                generated.append(out_file)
                continue
            for prof in ["nagaraj957", "nagaraj97"]:
                cmd = [
                    "gflow-headless", "image", "t2i",
                    "--profile", prof,
                    prompt,
                    "--aspect", "1:1",
                    "--model", "nano-pro",
                    "--out-file", str(out_file),
                ]
                res = subprocess.run(cmd, env=env, capture_output=True, text=True)
                if res.returncode == 0 and out_file.exists() and out_file.stat().st_size > 20_000:
                    generated.append(out_file)
                    break

    if len(generated) >= 3:
        return generated[:5]

    # Cloud runner fallback: select 3 distinct 1:1 sacred artworks deterministically by date from gkd_editorial_artworks_pool!
    if not EDITORIAL_POOL_DIR.exists() or len(list(EDITORIAL_POOL_DIR.glob("*.jpg"))) < 3:
        EDITORIAL_POOL_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["rclone", "copy", "gdrive:GuruKulaDesam/Assets/tamil-daily-life/gkd_editorial_artworks_pool/", str(EDITORIAL_POOL_DIR), "--transfers", "8"],
            check=False,
        )
    pool_imgs = sorted(EDITORIAL_POOL_DIR.glob("*.jpg"))
    if len(pool_imgs) >= 3:
        day_ord = datetime.date.fromisoformat(date_str).toordinal() if date_str else 1
        picks = [
            pool_imgs[(day_ord * 3 + 0) % len(pool_imgs)],
            pool_imgs[(day_ord * 3 + 19) % len(pool_imgs)],
            pool_imgs[(day_ord * 3 + 43) % len(pool_imgs)],
        ]
        out_list = []
        for idx, src in enumerate(picks, start=1):
            dst = post_dir / f"gflow_{idx:02d}.jpg"
            if not dst.exists() or dst.stat().st_size < 20_000:
                shutil.copy2(src, dst)
            out_list.append(dst)
        return out_list
    return generated


def ensure_headless_chrome_cdp():
    import urllib.request
    try:
        urllib.request.urlopen(f"{CDP_URL}/json/version", timeout=2)
        return
    except Exception:
        pass
    sys.path.insert(0, "/home/shishyan/GitHub/Shishyan/GuruKulaDesam/tools")
    import flow_autonomous_generator as fg
    fg.sync_flow_chrome_profile(force=True)
    fg.ensure_flow_chrome_running(user_idx=3)


def publish_via_cdp(post_text: str, image_paths: list[Path], dry_run: bool = False) -> str:
    """Publish the multi-image editorial Community Post directly via headless Chrome CDP (127.0.0.1:9225)."""
    ensure_headless_chrome_cdp()
    assert len(image_paths) >= 2, f"Need at least 2 images, got {len(image_paths)}"
    str_paths = [str(p.resolve()) for p in image_paths]

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP_URL)
        context = browser.contexts[0]
        page = context.new_page()
        try:
            print(f"Navigating to {POSTS_URL} ...")
            page.goto(POSTS_URL, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(4000)

            # Ensure active channel is @Guru-Kula-Desam (UCPqB1A_WzpLJec6q69BOO3Q)
            # Check if Image button is visible on this channel's post box
            img_btn = page.locator("ytd-backstage-post-dialog-renderer button:has-text('Image'), #image-button button, button[aria-label*='Image']").first
            if not img_btn.is_visible():
                # Click placeholder first if collapsed
                placeholder = page.locator("#placeholder-area, #simplebox-placeholder").first
                if placeholder.is_visible():
                    placeholder.click()
                    page.wait_for_timeout(1500)

            has_dialog = page.locator("ytd-backstage-post-dialog-renderer").count() > 0
            dialog_text = page.locator("ytd-backstage-post-dialog-renderer").inner_text() if has_dialog else ""
            if not has_dialog or "குரு குல தேசம் (Guru Kula Desam)" not in dialog_text:
                print("Switching active brand account to குரு குல தேசம் (Guru Kula Desam)...")
                page.locator("button[aria-label='Account menu']").click()
                page.wait_for_timeout(1800)
                page.locator("ytd-compact-link-renderer:has-text('Switch account')").click()
                page.wait_for_timeout(2500)
                acct = page.locator("ytd-account-item-renderer:has-text('குரு குல தேசம் (Guru Kula Desam)')").first
                acct.click()
                page.wait_for_timeout(4500)
                page.goto(POSTS_URL, wait_until="domcontentloaded", timeout=45000)
                page.wait_for_timeout(4500)
                placeholder = page.locator("#placeholder-area, #simplebox-placeholder").first
                if placeholder.is_visible():
                    placeholder.click()
                    page.wait_for_timeout(1500)

            img_btn = page.locator("button:has-text('Image'):visible, button[aria-label='Add an image']:visible").first
            if not img_btn.is_visible():
                page.evaluate("""() => {
                    const btns = Array.from(document.querySelectorAll('ytd-backstage-post-dialog-renderer button, button'));
                    const b = btns.find(el => el.offsetParent !== null && ((el.innerText || '').trim() === 'Image' || (el.getAttribute('aria-label') || '').includes('image')));
                    if (b) b.click();
                }""")
            else:
                img_btn.click()
            page.wait_for_timeout(2000)

            # Attach all 1:1 gflow images via <input type="file" multiple>
            file_input = page.locator('input[type="file"][multiple]').first
            print(f"Uploading {len(str_paths)} images: {[p.name for p in image_paths]} ...")
            file_input.set_input_files(str_paths)

            # Wait for all image previews to finish uploading
            page.wait_for_timeout(8000)
            for _ in range(15):
                spinners = page.locator("ytd-backstage-image-upload-renderer tp-yt-paper-spinner-lite[active]").count()
                if spinners == 0:
                    break
                page.wait_for_timeout(1500)

            # Enter editorial post text into #contenteditable-root
            editor = page.locator("ytd-backstage-post-dialog-renderer #contenteditable-root").first
            editor.click()
            page.wait_for_timeout(500)
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            page.evaluate(
                """({text}) => {
                    const el = document.querySelector('ytd-backstage-post-dialog-renderer #contenteditable-root');
                    el.focus();
                    document.execCommand('insertText', false, text);
                }""",
                {"text": post_text},
            )
            page.wait_for_timeout(2000)

            if dry_run:
                shot = "/tmp/gkd_community_post_dryrun.png"
                page.screenshot(path=shot, full_page=False)
                print(f"DRY RUN ready screenshot saved to {shot}")
                return shot

            # Click Post button
            post_btn = page.locator("ytd-backstage-post-dialog-renderer #submit-button button").first
            for _ in range(10):
                if post_btn.is_enabled():
                    break
                page.wait_for_timeout(1000)

            assert post_btn.is_enabled(), "Post submit button is still disabled after uploading images and text"
            print("Clicking Post...")
            post_btn.click()
            page.wait_for_timeout(6000)

            # Extract published post link
            post_link_el = page.locator('ytd-backstage-post-thread-renderer a[href*="/post/"]').first
            post_url = POSTS_URL
            if post_link_el.count() > 0:
                href = post_link_el.get_attribute("href") or ""
                if href.startswith("/"):
                    post_url = f"https://www.youtube.com{href}"
                elif href.startswith("http"):
                    post_url = href

            print(f"PUBLISHED_COMMUNITY_POST_URL={post_url}")
            return post_url
        finally:
            page.close()


def prepare_editorial_package(date_str: str, skip_gflow: bool = False) -> dict | None:
    day_dir = ASSETS_BASE / date_str
    script_file = day_dir / f"TamilDailyLife_{date_str}_Script.md"
    meta_file = day_dir / "STORY_METADATA.json"

    if not script_file.exists():
        day_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["rclone", "copy", f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/{date_str}/", str(day_dir)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    if not script_file.exists():
        print(f"  [Editorial Skip] Missing daily script for {date_str}: {script_file}")
        return None

    script_text = script_file.read_text(encoding="utf-8")
    meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
    post_dir = day_dir / "community_post"
    post_dir.mkdir(parents=True, exist_ok=True)

    post_file = post_dir / f"editorial_post_{date_str}.txt"
    existing_imgs = sorted(post_dir.glob("gflow_0*.jpg")) + sorted(post_dir.glob("gflow_0*.png"))
    if post_file.exists() and post_file.stat().st_size > 100 and os.environ.get("USE_EXISTING_EDITORIAL", "1") != "0":
        post_text = strip_decorative_unicode(post_file.read_text(encoding="utf-8")).strip()
        prompts = [] if (len(existing_imgs) >= 3 or skip_gflow) else to_editorial_literary_tamil(script_text, meta)[1]
    else:
        post_text, prompts = to_editorial_literary_tamil(script_text, meta)
        post_file.write_text(post_text, encoding="utf-8")
    meta_title = (meta.get("title_ta") or "").strip()
    raw_headline = meta_title or post_text.splitlines()[0].strip()
    post_text = apply_mobile_teaser_to_editorial_post(post_text)
    post_file.write_text(post_text, encoding="utf-8")

    raw_images = ensure_gflow_images(post_dir, prompts, date_str=date_str, skip_gflow=skip_gflow)
    images = raw_images
    try:
        from community_post_visual_cards import stamp_hero_banner_1x1
        if raw_images:
            # Prefer full STORY_METADATA title_ta (if present) so Slide 1 always displays the complete Purana title!
            clean_full = raw_headline
            for pfx in ("புராண அறநெறி | ", "அறிவோம், அறநெறி! | "):
                if clean_full.startswith(pfx):
                    clean_full = clean_full[len(pfx):].strip()
            full_subject_for_card = clean_full.split("|", 1)[0].strip() or clean_full
            hero_stamped = post_dir / "img_00_editorial_hero_banner.jpg"
            stamp_hero_banner_1x1(
                raw_images[0],
                hero_stamped,
                series_badge_ta=f"{SERIES_NAME_TA} | குரு குல தேசம்",
                title_ta=full_subject_for_card,
                subtitle_ta="புராண வரலாறு | வாழ்வியல் அறம் | வழிபாட்டு மரபு ->",
            )
            images = [hero_stamped, *raw_images[1:]]
    except Exception:
        images = raw_images

    return {
        "date": date_str,
        "post_dir": post_dir,
        "post_text": post_text,
        "images": [Path(p) for p in images],
        "headline": post_text.splitlines()[0].strip(),
        "meta": {"date": date_str, "slot_key": "slot0_purana_editorial", "schedule_time_12h": "5:30 AM"},
    }


def main():
    import shutil
    from aalaya_vishesham_daily_series import (
        launch_signed_in_profile2_cdp,
        publish_slot_live,
        schedule_slot_youtube_cloud,
    )

    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default="", help="YYYY-MM-DD (defaults to today IST)")
    parser.add_argument("--schedule-future-days", type=int, default=0, help="Pre-schedule N upcoming days @ 5:30 AM IST in YouTube Cloud")
    parser.add_argument("--max-ops", type=int, default=20, help="Max live+scheduled posts per run before yielding")
    parser.add_argument("--cloud-headless", action="store_true")
    parser.add_argument("--storage-state", default="")
    parser.add_argument("--skip-gflow", action="store_true", help="Use cached/pool 1:1 sacred artworks directly without waiting on gflow")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    if args.date:
        start_dt = datetime.date.fromisoformat(args.date)
    else:
        ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
        start_dt = ist_now.date()

    ASSETS_BASE.mkdir(parents=True, exist_ok=True)
    if shutil.which("rclone"):
        rem_mf = Path("/tmp/_remote_gkd_editorial_manifest.json")
        rem_mf.unlink(missing_ok=True)
        subprocess.run(
            ["rclone", "copyto", "gdrive:GuruKulaDesam/Assets/tamil-daily-life/GKD_DAILY_EDITORIAL_MANIFEST.json", str(rem_mf)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if rem_mf.exists():
            if not EDITORIAL_MANIFEST_PATH.exists():
                shutil.copy2(rem_mf, EDITORIAL_MANIFEST_PATH)
            else:
                try:
                    loc = json.loads(EDITORIAL_MANIFEST_PATH.read_text(encoding="utf-8"))
                    rem = json.loads(rem_mf.read_text(encoding="utf-8"))
                    for k, v in (rem.get("days") or {}).items():
                        if v.get("status") in ("published_live", "scheduled_youtube_cloud"):
                            loc.setdefault("days", {})[k] = v
                    EDITORIAL_MANIFEST_PATH.write_text(json.dumps(loc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                except Exception:
                    pass

    manifest = (
        json.loads(EDITORIAL_MANIFEST_PATH.read_text(encoding="utf-8"))
        if EDITORIAL_MANIFEST_PATH.exists()
        else {"series": SERIES_NAME_TA, "channel_id": CHANNEL_ID, "days": {}}
    )
    manifest["series"] = SERIES_NAME_TA

    if args.cloud_headless and (not args.storage_state or not Path(args.storage_state).exists()):
        print("[Editorial Cloud Notice] Running without GKD_YT_STORAGE_STATE_B64; staging packages only.")
        for off in range(args.schedule_future_days + 1):
            ds = (start_dt + datetime.timedelta(days=off)).isoformat()
            prepare_editorial_package(ds)
        return

    chrome_proc, cdp_endpoint, tmp_prof_dir = (None, CDP_URL, None)
    if not args.cloud_headless:
        chrome_proc, cdp_endpoint, tmp_prof_dir = launch_signed_in_profile2_cdp()

    try:
        with sync_playwright() as p:
            if args.cloud_headless:
                browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
                ctx = browser.new_context(
                    storage_state=args.storage_state,
                    viewport={"width": 1600, "height": 1050},
                    user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
                )
            else:
                browser = p.chromium.connect_over_cdp(cdp_endpoint)
                ctx = browser.contexts[0]
            page = ctx.new_page()
            page.set_default_timeout(35000)
            ops_done = 0
            hit_cap = False
            try:
                for off in range(args.schedule_future_days + 1):
                    if hit_cap or (args.max_ops and ops_done >= args.max_ops):
                        print(f"  [Editorial Yield] Reached {ops_done} ops in this run; next cron pass will top up remaining buffer.")
                        break
                    target_dt = start_dt + datetime.timedelta(days=off)
                    ds = target_dt.isoformat()
                    rec = manifest.setdefault("days", {}).get(ds, {})
                    local_pub = ASSETS_BASE / ds / "community_post" / f"published_{ds}.json"
                    local_sched = ASSETS_BASE / ds / "community_post" / f"scheduled_{ds}.json"
                    if rec.get("status") in ("published_live", "scheduled_youtube_cloud") or local_pub.exists() or local_sched.exists():
                        if local_pub.exists() and rec.get("status") != "published_live":
                            info = json.loads(local_pub.read_text(encoding="utf-8"))
                            manifest["days"][ds] = {"status": "published_live", "url": info.get("url"), "date": ds}
                        elif local_sched.exists() and rec.get("status") != "scheduled_youtube_cloud":
                            info = json.loads(local_sched.read_text(encoding="utf-8"))
                            manifest["days"][ds] = {"status": "scheduled_youtube_cloud", "url": info.get("url"), "date": ds}
                        print(f"  [Editorial Skip] {ds} already {manifest['days'].get(ds, {}).get('status')}")
                        continue

                    pkg = prepare_editorial_package(ds, skip_gflow=args.skip_gflow or args.cloud_headless)
                    if not pkg or len(pkg["images"]) < 2:
                        continue

                    try:
                        if off == 0:
                            uri = publish_slot_live(page, pkg, dry_run=args.dry_run)
                            st = "published_live"
                            rc_file = pkg["post_dir"] / f"published_{ds}.json"
                            print(f"  [EDITORIAL LIVE] {ds} -> {uri}")
                        else:
                            uri = schedule_slot_youtube_cloud(page, pkg, target_dt, dry_run=args.dry_run)
                            st = "scheduled_youtube_cloud"
                            rc_file = pkg["post_dir"] / f"scheduled_{ds}.json"
                            print(f"  [EDITORIAL SCHEDULED] {ds} @ 5:30 AM IST ({pkg['headline'][:48]}) -> {uri}")
                    except Exception as e:
                        print(f"  [Editorial Yield] Stopping cleanly on {ds} ({e}).")
                        hit_cap = True
                        break

                    ops_done += 1
                    if not args.dry_run:
                        entry = {
                            "date": ds,
                            "headline": pkg["headline"],
                            "status": st,
                            "url": uri,
                            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        }
                        manifest["days"][ds] = entry
                        rc_file.write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")
                        EDITORIAL_MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                        if shutil.which("rclone"):
                            subprocess.run(
                                ["rclone", "copy", str(pkg["post_dir"]), f"gdrive:GuruKulaDesam/Assets/tamil-daily-life/{ds}/community_post/"],
                                check=False,
                            )
                        time.sleep(9)
            finally:
                try:
                    page.close()
                except Exception:
                    pass
    finally:
        if chrome_proc:
            try:
                chrome_proc.terminate()
                chrome_proc.wait(timeout=4)
            except Exception:
                try:
                    chrome_proc.kill()
                except Exception:
                    pass
        if tmp_prof_dir:
            shutil.rmtree(tmp_prof_dir, ignore_errors=True)

    EDITORIAL_MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if shutil.which("rclone"):
        subprocess.run(
            ["rclone", "copyto", str(EDITORIAL_MANIFEST_PATH), "gdrive:GuruKulaDesam/Assets/tamil-daily-life/GKD_DAILY_EDITORIAL_MANIFEST.json"],
            check=False,
        )
    print(f"[Editorial Done] Manifest synced -> {EDITORIAL_MANIFEST_PATH}")


if __name__ == "__main__":
    main()

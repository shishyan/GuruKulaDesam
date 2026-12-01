# 30-Day Margazhi Brahma-Muhurtham Production Suite (`04:30 AM IST` · Dec 16, 2026 – Jan 14, 2027)

## Overview
Complete 30-day automated production & publishing suite for **`@guru-kula-desam`** (`UCPqB1A_WzpLJec6q69BOO3Q`) and **`@TamilDailyLife`** (`UCDdEZ6CPCr6tIzWdDY9mzxg`), covering **`மார்கழி நாள் 1` (`2026-12-16`) through `மார்கழி நாள் 30` (`2027-01-14`)**.

## Core Files
- **Master 30-Day Calendar & Verses JSON**: `/home/shishyan/GitHub/GuruKulaDesam/production/margazhi_30days_2026/margazhi_30day_master_calendar.json`
- **Calendar Generator & Validator**: `/home/shishyan/GitHub/GuruKulaDesam/production/margazhi_30days_2026/generate_margazhi_30day_calendar.py`
- **End-to-End Pipeline Builder**: `/home/shishyan/GitHub/GuruKulaDesam/tools/build_margazhi_30day_pipeline.py`
- **Verified v2 Movie-Poster Thumbnails**: `/home/shishyan/GitHub/GuruKulaDesam/production/margazhi_30days_2026/thumbnails_v2/`

## Daily Content Structure (Days 1–30)
1. **Part A — Sri Andal *Thiruppavai* (Pasurams 1–30)**:
   - Exact canonical 8-line Tamil Pasuram verse (`மார்கழித் திங்கள்` through `வங்கக் கடல் கடைந்த`)
   - Crisp literary Tamil `பொருள் / விளக்கம்` + bhakti reflection
   - Srivilliputhur / Gokulam sacred dawn `gflow-headless` `nano-pro` visual prompts
2. **Part B — Saint Manickavasagar *Thiruvempavai* (Days 1–20) & *Thiruppalliezuchi* (Days 21–30)**:
   - Exact canonical Tamil verses (`ஆதியும் அந்தமும் இல்லா` 1–20 + `போற்றி என் வாழ்முதல்` 1–10)
   - Crisp literary Tamil `விளக்கம்`
   - Thiruvannamalai Arunachala / Thirupperundurai mist-dawn `nano-pro` visual prompts
3. **Audio & Visual Invariants**:
   - **TTS**: `ShishyanTM` (`4Ti6ecav4G1JU5JkCUn5`) / fallback `GuruKulaDesam` (`Mu63hpI1uigjGMdYVTDr`) using `"model_id": "eleven_v4"` at `"speed": 0.84` (`0.84x` formant-preserved `rubberband`).
   - **4-Stem Studio Music Mix**: `Intro.wav`, `Interlude.wav` bridges between Pasuram recitation and Tamil `விளக்கம்`, `Background.wav` ducked at `-26 dB` behind speech, and `Outro.wav` from `/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/`.
   - **Cloud GPU Rendering (`colab` CLI)**: Remotion `TamilDailyLifeDynamic` (`1920x1080`, `30fps`) Mode-B 3D Kinetic Gold Tamil Wave + 4-Edge Golden RTA Spectrum on isolated Colab L4/T4 GPU with mandatory `fonts-taml` check + proof still verification.
   - **Schedule**: `04:30 AM IST` daily (`2026-12-15T23:00:00Z` .. `2027-01-13T23:00:00Z`), cleanly separated from `07:00 IST` and `19:30 IST` *தல வரலாறு* slots.
   - **Zero-CTA & Zero-Bad-Time Verified**: Zero subscribe/like/share/comment/bell tokens and zero Rahu Kalam / Yamagandam / clock windows.

## CLI Usage
```bash
# Audit & validate all 30 days
/home/shishyan/GuruKulaDesam_Local/.venv/bin/python /home/shishyan/GitHub/GuruKulaDesam/tools/build_margazhi_30day_pipeline.py --validate-only

# Generate v2 Movie-Poster thumbnails (inspect via read_file before upload!)
/home/shishyan/GuruKulaDesam_Local/.venv/bin/python /home/shishyan/GitHub/GuruKulaDesam/tools/build_margazhi_30day_pipeline.py --days 1-5 --stage poster

# Run full end-to-end build + Colab GPU render + 04:30 AM IST YouTube schedule
/home/shishyan/GuruKulaDesam_Local/.venv/bin/python /home/shishyan/GitHub/GuruKulaDesam/tools/build_margazhi_30day_pipeline.py --days 1 --stage all --sync-gdrive
```

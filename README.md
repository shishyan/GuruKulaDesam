# Guru Kula Desam (குரு குல தேசம்)
### Sacred Tamil Heritage, Vedic Wisdom & Character Education Platform

Guru Kula Desam is a comprehensive spiritual, cultural, and moral education platform bridging classical Tamil scriptures (Thirukkural, Thevaram, Thiruvasagam, Thiru Arutpa, Bhagavad Gita, Upanishads) with 21st-century digital learning.

---

## 🌟 Quick Overview

- **12 Comprehensive Grade Books (`tharam-1.html` – `tharam-12.html`)**: Covering early childhood morals to advanced Saiva Siddhanta, Vedantic metaphysics, and householder leadership (*Illara Dharmam*).
- **Core Spiritual Portals**:
  - `thirukkural.html` — All 1330 couplets with the 20-chapter Illaraviyal Cinema Lounge.
  - `saiva-neri.html`, `sakthi.html`, `murugan.html`, `vinayagar.html`, `vaishnava.html` — Sacred hymn repositories.
  - `sanmargam.html` — Vallalar Ramalinga Swamigal's compassionate Suddha Sanmargam.
  - `kalvi.html` & `school.html` — Complete curriculum, 4 ashramas of life, and daily ashram routines.
  - `higher-studies.html` — Undergraduate, postgraduate, and doctoral research syllabus.
  - `virtues.html` — Comprehensive registry of spiritual virtues and moral benchmarks.
  - `youtube.html` — Categorized archive of all official YouTube releases.
- **Authentic Video & Audio Integration**: Hooked directly into the channel's contemplative, meditative original YouTube releases.
- **Modern Professional SVG Iconography**: Zero raw emojis in UI; 100% scalable, accessible vector SVGs.
- **Progressive Web App (PWA)**: Offline-first caching with `sw.js` and `manifest.json`.

---

## 📁 Repository Directory Structure

```
Gurukuladesam/
├── [Root Web Pages]              # Active website HTML files (32 pages + 9 embeds)
│   ├── index.html                # Main gateway portal
│   ├── tharam-1.html .. 12.html  # 12 Gurukulam Coursebooks
│   ├── thirukkural.html          # Thirukkural Cinema Lounge & Scripture Hub
│   ├── saiva-neri.html, ...      # Core spiritual tradition portals
│   ├── manifest.json, sw.js      # Progressive Web App service worker
│   ├── README.md                 # Project overview and quickstart
│   └── ARCHITECTURE.md           # Engineering & AI Agent operational guide
│
├── assets/                       # Static front-end assets
│   ├── css/style.css             # Main stylesheet & modern SVG icon system
│   ├── js/main.js                # Context tabs, hamburger, search, modal engine
│   └── images/                   # Sacred classical paintings & diagrams
│
├── docs/                         # GitHub Pages production mirror (byte-for-byte with root)
├── site/                         # Staging / local test mirror (byte-for-byte with root)
│
├── tools/                        # Categorized Engineering Utilities
│   ├── sync/                     # Tri-folder synchronization & integrity validators
│   │   ├── sync_trifolder.py     # 1-command parity synchronizer
│   │   └── validate_integrity.py # Automated 5-point health check
│   ├── curriculum/               # Curriculum builders, WBS enrichers & diagram engines
│   ├── youtube/                  # YouTube API metadata sync, title tools & cataloging
│   ├── colab/                    # GPU notebooks & sacred artwork ingestion pipelines
│   ├── flower_bloom_timelapse/   # Zero-credit backward-i2i + Wan2.1-FLF2V + RIFE 4x time-lapse builders
│   └── maintenance/              # Site generators, shell patchers & QA auditors
│
├── data/                         # Data Catalogs, Archives & Manifests
│   ├── catalogs/                 # Master site catalog (site_catalog.json)
│   ├── credentials/              # API keys & OAuth credentials (gitignored)
│   ├── dumps/                    # Title updates, analysis CSVs & text manifests
│   └── archive/                  # Legacy scraped HTML pages
│
└── production/                   # High-resolution video generation & motion pipelines
    ├── visuals/                  # Master chapter visuals & paintings
    ├── scripts/                  # Video compilation scripts
    └── review/                   # Screening room & quality control scripts
```

---

## 🚀 Key Commands & Maintenance

### 1. Run Complete Site Health Check
```bash
python tools/sync/validate_integrity.py
```
Validates:
- 100% byte-for-byte parity across `./`, `docs/`, and `site/`.
- JavaScript syntax via `node -c` (zero errors).
- Zero broken internal page links or asset paths.
- Video embed integrity (0 unauthorized local video tags).
- Modern SVG icon compliance.

### 2. Synchronize Tri-Folders (Root, Docs, Site)
```bash
# Sync from docs/ to root and site/
python tools/sync/sync_trifolder.py --source docs

# Or check pending updates without applying
python tools/sync/sync_trifolder.py --dry-run
```

---

## ☁️ 100% Cloud-Autonomous GitHub Actions Pipelines (`20` Active Schedules)

All recurring script generation, ElevenLabs TTS + 4-stem mixing, Colab GPU rendering, `3.0s` muted logo overlay, YouTube OAuth video scheduling, 31-day Community Post buffering, playlist synchronization, and monthly YPP email reporting run autonomously in `.github/workflows/`:

- **Daily 4-Series Casual Spoken Video Pipeline** (`gkd-daily-series-videos-cloud.yml`, every 6h): End-to-end cloud pipeline (`tools/autonomous_daily_series_pipeline.py`) across `nandri_maravom`, `innal_nannal`, `arivom_araneri` (`@guru-kula-desam`), and `tdl_daily_guide` (`@TamilDailyLife`).
- **Monthly 2-Month Video Scripts Refill** (`monthly-video-scripts-refill.yml`, `15 1 1 * *`): Generates 62 days forward (`tools/refill_monthly_video_scripts.py`) and syncs scripts to Google Drive.
- **31-Day Cloud Community Post Schedulers**: `aalaya-vishesham-daily-posts.yml` (`@Guru-Kula-Desam` 3 series), `daily-community-posts-cloud.yml` (`@TamilDailyLife` 3 categories), `thirukkural-1330-batches.yml`, and `south-indian-recipes-1008-batches.yml`.
- **Channel Series Publishers & Backfill Syncs**: `margazhi-30day-autonomous-resume.yml`, `tamildailylife-daily.yml`, `tamildailylife-women-3pillars-cloud.yml`, `karmicgenie-vedic-stickman-3x-daily.yml`, `influenzian-yepp-daily-mastery.yml`, `influenzian-daily-3category.yml`, `influenzian-chess-series.yml`, `intelligentian-daily-auto.yml`, `multi-channel-auto-shorts.yml`, `sync-master-playlists.yml`, `sync-verified-thumbnails.yml`, `sync-youtube.yml`, and `monthly-ypp-channel-audit.yml`.

---

## 🤖 Guide for AI Agents

- **Canonical Production Runbook**: See [GEMINI.md](GEMINI.md).
- **Multi-Channel OAuth & Secrets Setup**: See [docs/AUTHENTICATION_GUIDE.md](docs/AUTHENTICATION_GUIDE.md).
- **Architectural Principles & Front-End Guidelines**: See [ARCHITECTURE.md](ARCHITECTURE.md).
- **YouTube Automation, Quota Management & Scripture Invariants**: See [AI_AGENT_INTEGRATION_MANUAL.md](AI_AGENT_INTEGRATION_MANUAL.md).


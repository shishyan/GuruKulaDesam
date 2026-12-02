---
name: gurukuladesam-website-architecture
description: >-
  Canonical website architecture, zero-clutter progressive slow-reveal UX standard, 4-Vedic-Neri
  x 7-SubCategory (28-branch, ages 4–18+) curriculum schema, page-scaffolding generator, headless
  Chrome scroll/visual QA auditor, tri-folder sync (docs -> root & site), Network-First Service
  Worker, and clean git-worktree GitHub Pages deployment runbook for https://gurukuladesam.com/
  (shishyan/GuruKulaDesam). Activate whenever adding, editing, redesigning, syncing YouTube/scripture/Purana
  content into, auditing, or deploying any page on gurukuladesam.com.
---

# Guru Kula Desam Website Architecture & Expansion Guide (`gurukuladesam.com`)

Activate this skill whenever creating a new page, expanding grade courses (`Grade 1–12` or Collegiate `B.A./M.A./Ph.D.`), adding Canonical Scriptures (`moola-nool.html`) or Purana storybooks (`puranas.html`), syncing `@guru-kula-desam` YouTube videos (`catalog.js`), or updating styles/navigation on **`https://gurukuladesam.com/`** (`/home/shishyan/GitHub/Shishyan/GuruKulaDesam`).

---

## 1. Non-Negotiable UX & Information Architecture Invariants

### 1.1 Progressive Slow-Reveal & Strict Scroll Budget (`1.0x–2.6x` Target, `4–5x` Ceiling, `7x` Hard Max)
- **Never dump stacked walls of content on one page.** Break every multi-topic page, long lesson, long story, scripture chapter, degree catalog, or video vault into **calm, navigable sub-pages / tabs / paginated cards**.
- **Scroll Targets (`1440×900` desktop viewport)**:
  - **Landing, School, Pedagogy & Admin Hubs** (`index.html`, `school.html`, `kalvi.html`, `classes.html`, `admissions.html`, `help.html`, `about.html`): **`1.00x` (`900px`, single-screen zero scroll)** via `.gkd-mode-tabs`.
  - **Readers, Video Vaults & Reference Pages** (`books.html`, `tharam-1..12.html`, `puranas.html`, `moola-nool.html`, `higher-studies.html`, `youtube.html`, `saiva-neri.html`, `thirukkural.html`, `who-we-are.html`, etc.): **`1.1x–2.7x`** (never exceed `4.5x`; `> 7.0x` fails CI/QA).

### 1.2 Only 4 Earthly Vedic Categories & Strict Top-Down Single-Home Hierarchy (Zero Randomness)
Every curriculum shelf, filter bar, school explorer, library, and video page across the entire site follows a **strict top-down tree** (`Root -> 4 Earthly Vedic Categories -> 28 Vedic Sub-Categories -> Exact Single Home Page`):
1. **`🏠 1. இல்லற நெறி` (`illara_neri`)** — Sub-categories `1.1`–`1.7` (Childhood/Lullabies, Parents/Guru, Grihastha, Hospitality, Sweet Speech, Forgiveness, Siddha/Ayurveda Health).
2. **`⚖️ 2. தர்ம நெறி` (`dharma_neri`)** — Sub-categories `2.1`–`2.7` (Truth, Jeeva Karunyam/Ahimsa, Learning & 6 Vedangas, Perseverance, Charity, Civic Justice, Nishkama Karma Yoga).
3. **`🪔 3. பக்தி நெறி` (`bhakti_neri`)** — Sub-categories `3.1`–`3.7` (Vinayagar & Guru, 12 Thirumurais & Samaveda Pann, Murugan/Thiruppugazh, Vaishnava Divya Prabandham, Sakthi/Ambikai, 23 Puranas/Itihasas & Nayanmars, Agamas & Temple History / *தல வரலாறு*).
4. **`☸️ 4. ஞான நெறி` (`gnana_neri`)** — Sub-categories `4.1`–`4.7` (Vedic Mantra/Pranava, Pranayama & Ashtanga Raja Yoga, 108 Upanishads & Vedanta, Saiva Siddhanta 14 Shastras, Vallalar Suddha Sanmargam, Self-Inquiry, Vedic-Modern Science).

#### Single-Home Placement Laws (Enforced by `scripts/validate_taxonomy_hierarchy.py`):
- **Every Video Lives in ONE Dedicated Page Only (`tools/youtube/taxonomy_router.py`)**:
  - `thirukkural` -> `thirukkural.html`
  - `illara_family` -> `grihastha.html`
  - `dharma_ethics` -> `virtues.html`
  - `vinayagar` -> `vinayagar.html`
  - `shiva` -> `saiva-neri.html`
  - `murugan` -> `murugan.html`
  - `vishnu_krishna` -> `vaishnava.html`
  - `amman` -> `sakthi.html`
  - `thala_varalaru` -> `thala-varalaru.html` (`3.7` Temple Histories — never mixed into deity song pages!)
  - `sanmargam` -> `sanmargam.html` (`4.5` strictly Vallalar / Thiruvarutpa!)
  - `gnana_vedanta` -> `vedanta-yoga.html` (`4.1–4.7` Upanishads, Yoga, Thirumandhiram, 432Hz Meditation)
  - `youtube.html` serves purely as the master search/filter directory across all 11 buckets.
- **Strict Moola Nool vs Purana Separation**:
  - `moola-nool.html` (`moola-nool-data.js`) holds **ONLY pure Canonical Shastras** (`15` texts — Yoga Sutras, Gita, Upanishads, Sivajnana Bodham, Thirumandhiram, Thirukkural, Thiruvarutpa, Nanneri, Nalvazhi, Tarka Sangraha, Dhammapada, Thevaram/Thiruvasagam, Vedic Mantras).
  - `puranas.html` (`puranas_index.json`) holds **ONLY Puranas & Itihasas** (`23` storybooks — Ramayanam, Mahabharatam, 18 Mahapuranas, Periyapuranam, Thiruvilaiyadal, Kandha Puranam, Children's 108 Stories). Zero overlap!
- **Strict Grade 1–12 Spiral Lesson Alignment (`672` Lessons = `56` Lessons/Grade)**:
  - Each of the `12` Grades (`GKD-101`..`GKD-112`) contains **`4` Neris × `7` Sub-Categories (`1.1`..`4.7`) × `2` Spiral Lessons = `56` Lessons (`4 Credits`) per Grade (`672` total school lessons)**, built reproducibly via `tools/curriculum/build_perfect_vedic_curriculum.py`.
  - Every lesson's `moola_ref`, `purana_ref`, `primary_video`, and `narration_video` must belong strictly to that lesson's exact `neri` and `sub_neri` (`1.1`..`4.7`). If a sub-category has no video yet (`1.4`, `1.7`), leave `primary_video: null` rather than attaching an unrelated fallback video!
- **Date-Agnostic Online Vedic School Operations (`online_school_courses.js`)**:
  - `docs/assets/data/online_school_courses.js` (`window.GKD_ONLINE_SCHOOL` & `window.GkdSchoolProfile`) powers the **100% Free Dharma Instant Enrollment & Digital Student ID Card** (`admissions.html`), **Course Catalog, Weekly Timetable Templates & 36-Week Academic Pacing Template** (`classes.html`, strictly date-agnostic `Week 1..36` / `திங்கள்..ஞாயிறு` templates with zero calendar dates!), and **4-Mode Classroom LMS** (`books.html`, `tharam-1..12.html`, `school.html`: `1. பாட வகுப்பறை`, `2. 36-வாரப் பருவத் திட்டம்`, `3. தேர்ச்சிப் பலகை`, `4. பட்டயச் சான்றிதழ்`, plus JSON progress backup/restore).

> **Legacy URL Compatibility**: Keep `LEGACY_BOOK_TO_NERI` inside `docs/assets/js/books-reader.js` and `PURANA_REDIRECT_MAP` inside `moola-nool-data.js` so old external bookmarks resolve cleanly without cross-polluting shelves.

### 1.3 Unified Minimal Global Shell (`body.gkd-unified-page`) & Zero Clutter
Every page uses `<body class="gkd-unified-page">` (generated by `scripts/gkd_page_scaffold.py`):
- **Single Sticky Top Bar (`.gkd-site-nav`)**: Brand (`குரு குல தேசம்`) + **6 primary menu groups** (`முகப்பு` · `4 வேத நெறிகள் ▾` · `வகுப்புகள் ▾` · `நூலகம் ▾` · `இசை & காணொளி ▾` · `வாழ்வியல் ▾`) + `வகுப்பறை →` CTA.
- **Compact Page Header (`.gkd-clean-header`)**: 1 crisp Tamil `<h1>` + 1-line `<p>` purpose + optional single right-hand control/CTA.
- **Whisper-Quiet 1-Line Footer (`.gkd-site-footer`)**: Single horizontal bar (`~54px`), never a multi-column sitemap dump.
- **Strictly Banned Clutter**:
  - Never add `.left-strip-bar`, `.context-top-bar`, duplicate `.page-breadcrumb`, `.google-site-banner`, `.school-connection-banner`, or auto-popping floating drizzle/lamp/audio overlays (`#gkdAtmosphereContainer`).
  - Never paste generic `.visual-heritage-split-section`, `#palmManuscriptsHeritage`, or `#tamilEncyclopediaSection` filler essays above functional page content.
- **Title Tag Invariant**:
  - `index.html`: strictly `<title>குரு குல தேசம்</title>`
  - All subpages: `<title><Page Topic> | குரு குல தேசம்</title>`

---

## 2. Canonical Page Patterns & Expansion Recipes

### Pattern A: Creating a New Content / Hub Page (`scripts/gkd_page_scaffold.py`)
Always scaffold new pages using the included generator so navigation, styles, mode tabs, and footer match 100%:
```bash
python3 ~/.gemini/config/skills/gurukuladesam-website-architecture/scripts/gkd_page_scaffold.py \
  --out /home/shishyan/GitHub/Shishyan/GuruKulaDesam/docs/<new-page>.html \
  --title "பக்கத் தலைப்பு" \
  --subtitle "ஒரு வரிச் சுருக்க விளக்கம்." \
  --group life \
  --tabs "1. முதன்மைப் பகுதி,2. விரிவான விவரம்,3. பயிற்சி வழிகாட்டி"
```
Then add the link under the matching dropdown in `scripts/gkd_page_scaffold.py` (`NAV_GROUPS`) if it should appear in global navigation.

### Pattern B: Expanding Grade Courses (`Grade 1–12` & `books-reader.js`)
- **Source Files**: `docs/data/books/grade_1.json` .. `docs/data/books/grade_12.json` + summary index `docs/assets/data/grade_course_directory.js`.
- **Schema Per Grade JSON**:
  - Top-level keys: `grade`, `gradeTitle`, `age_band` (`"6-9"`, `"10-13"`, `"14-15"`, `"16-18"`), `age_label`, `phase`, `literatureBase`, `categories: { illara_neri, dharma_neri, bhakti_neri, gnana_neri }`.
  - Each category contains `sub_categories` (`7` items: `subNumber: 1..7`, `code: "1.1".."4.7"`, `title`, `vedicAnchor`, `lessons: [...]`).
  - Every lesson object MUST include rich linked metadata:
    - `title`, `verse`, `verseMeaning`, `explanation`, `story`, `lifeApplication` (`கடமை`, `கட்டுப்பாடு`, `கண்ணியம்`), `exercise`
    - `moola_ref`: `{ id, title, sectionId, sectionTitle, link }` (pointing to a valid key in `moola-nool-data.js`)
    - `purana_ref`: `{ bookId, bookTitle, chapterIndex, storyTitle, link }` (pointing to a valid book in `puranas/`)
    - `primary_video` & `narration_video`: `{ id, title, type }` (verified 11-char YouTube IDs from `catalog.js`)
    - `oral_narration_guide`: `{ tone, opening_hook, key_moral_takeaway }`
- **5-Step Lesson Reader Invariant (`books-reader.js`)**: Lessons render one step at a time (`currentLessonPart = 1..5`: `1. திருவாக்கு & மூல நூல்` → `2. விரிவுரை` → `3. புராணக் கதை & வர்ணனை` → `4. பாட இசை & ஆவணப்படம்` → `5. 3 Ds சாதனா & தேர்வு`) with inline story pagination.

### Pattern C: Expanding Purana Stories & Canonical Scriptures
1. **Purana Library (`docs/puranas.html` + `docs/assets/js/purana-reader.js` + `docs/data/puranas/*.json`)**:
   - Stories automatically split into `<= 950`-char / max 2-paragraph pages with `🔊 இப்பக்கம் கேட்க` Tamil Web Speech synthesis.
   - Maintain high-contrast dark-sanctuary typography (`#fde68a` headings, `#f1f5f9` body prose) defined in `style.css` (`html body.library-subsite #puranaReadingArea`).
2. **Moola Nool Library (`docs/moola-nool.html` + `docs/assets/js/moola-nool-data.js`)**:
   - Renders **1 active section at a time** and **`MOOLA_VERSES_PER_PAGE = 2` verses per page**, keeping Padavurai word-by-word tables collapsed behind `togglePadavurai()` until clicked.
   - Tag every new scripture entry with `neri`, `neri_ta`, `sub_neri_ta`, `age_band`, and `age_label`.

### Pattern D: Expanding Video & Tradition Vaults (`youtube.html`, `saiva-neri.html`, etc.)
- **Videos First Above the Fold**: Tab 1 (`tradVideosPane`) MUST always be the compact search + type filter bar + `#cardsGrid` (`GKD_CARDS_PER_PAGE = 6`, `3×2` grid with `#gkdCardsGridPager`). Any scholarly treatise or Thirumurai/Shastra table belongs in Tab 2 (`tradStudyPane`).
- **Verify Live YouTube Embeds**: Before embedding any hardcoded `youtube-nocookie.com/embed/<ID>`, verify `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<ID>&format=json` returns HTTP `200`.
- **Taxonomy Tagging**: Every catalog item in `docs/assets/data/catalog.js` and `PAGE_ITEMS` carries `neri`, `neri_ta`, `sub_neri` (`"1.1"`..`"4.7"`), `sub_neri_ta`, `age_band`, and `age_label`.

### Pattern E: Multi-Section & Collegiate Pages (`higher-studies.html`, `who-we-are.html`, `grihastha.html`, etc.)
- Wrap dense inner lists (such as 6-semester degree tables) inside `<details><summary>...</summary>...</details>`.
- `paginateTallInnerBlocks()` in `docs/assets/js/main.js` automatically paginates `.degree-tier-section` (`1` program/page), `.faq-grid` / `.prajapati-grid` / `.manus-grid` / `#sannidhisGrid` (`4` cards/page), other multi-card blocks (`2` cards/page), and `table tbody` (`5` rows/page).
- Any page without `.gkd-mode-tabs` whose height exceeds `2.3x` viewports is automatically folded into named Sub-Pages (`MAX_GROUP_PX = 1200`) by `initGlobalSlowRevealSubPages()` with full `#hash` and `scrollToId()` deep-link support.

---

## 3. Technical Hygiene, Mirror Sync, QA & Clean Deployment Runbook

### 3.1 CSS Specificity & Cache-Busting Safety Rules
1. **CSS Specificity**: `docs/assets/css/style.css` contains global border/background resets. Prefix new UI component rules at the bottom of `style.css` with `html body .your-class` (using `!important` on critical backgrounds/borders/display states such as closed modals: `html body .art-lightbox-modal:not(.open):not(.active) { display: none !important; }`).
2. **Cache-Busting Regex Trap (CRITICAL)**:
   - When bumping `?v=6.0` → `?v=7.0` across HTML files, **ALWAYS match the full attribute path** (`assets/css/style.css?v=6.0` or `href="assets/css/style.css"`).
   - **NEVER** run a bare string replacement on `"style.css"`, which will corrupt JavaScript's `el.style.cssText` into `el.style.css?v=...Text` and break inline scripts!

### 3.2 Tri-Folder Mirror Synchronization (`docs/` is Canonical Source)
The repository maintains three mirrored web roots (`docs/`, repo root `./`, and `site/` which `.github/workflows/deploy.yml` publishes to GitHub Pages).
1. **Always edit files inside `docs/` first.**
2. **Sync to `./` and `site/`**:
   ```bash
   python3 /home/shishyan/GitHub/Shishyan/GuruKulaDesam/tools/sync/sync_trifolder.py --source docs
   ```
3. **Service Worker (`docs/sw.js`)**: Whenever changing global shell HTML/CSS/JS, increment `CACHE_NAME = 'gurukuladesam-v<N>'` in `docs/sw.js` (keeping the Network-First fetch handler + `activate` stale-cache purge) before running `sync_trifolder.py`.

### 3.3 Mandatory Pre-Push Hierarchy Validator & Headless Chrome Visual QA Audit
Run both validators before every commit/push:
```bash
# 1. Top-Down Hierarchy & Single-Home Placement Validator (0 violations required)
python3 ~/.gemini/config/skills/gurukuladesam-website-architecture/scripts/validate_taxonomy_hierarchy.py \
  /home/shishyan/GitHub/Shishyan/GuruKulaDesam/docs

# 2. Headless Chrome Scroll & JS Error Auditor across all pages
/home/shishyan/GuruKulaDesam_Local/.venv/bin/python \
  ~/.gemini/config/skills/gurukuladesam-website-architecture/scripts/audit_site_pages.py \
  --site-dir /home/shishyan/GitHub/Shishyan/GuruKulaDesam/site \
  --screenshots-dir /tmp/gkd_qa_shots
```
- Must pass with **`0` hierarchy violations**, **`0` inline script syntax errors**, **`0` runtime `pageerror` exceptions**, **`unified_nav=1` on all pages**, and **every page `<= 4.5x` scrolls** (`<= 3.0x` expected).
- Visually inspect screenshots of modified pages with `read_file` to verify contrast, alignment, and closed modal states.

### 3.5 Autonomous GitHub Actions YouTube Sync (`.github/workflows/sync-youtube.yml`)
- Runs every 3 hours (`0 */3 * * *`) + `workflow_dispatch`.
- Executes `python tools/youtube/sync_live_youtube_to_site.py`, which fetches `/videos` and `/shorts` from `@guru-kula-desam`, `@GuruKulaDesam`, and `@GuruKulaDesam2` via zero-quota `yt-dlp --flat-playlist`, classifies every video through `tools/youtube/taxonomy_router.py` into its exact `neri -> sub_neri -> home_page`, rebuilds `catalog.json`, `catalog.js`, and all 11 subpage `PAGE_ITEMS`, runs `validate_taxonomy_hierarchy.py` + `sync_trifolder.py --source docs`, commits/pushes to `master`, and **deploys `site/` directly to GitHub Pages** (`deploy_pages` job).

### 3.4 Clean Git-Worktree Deployment (Never Touch Uncommitted Root Files)
`/home/shishyan/GitHub/Shishyan/GuruKulaDesam` frequently holds active video-production or lyrics files in its working tree. Always deploy website changes through an isolated detached worktree:
```bash
REPO="/home/shishyan/GitHub/Shishyan/GuruKulaDesam"
WT="/tmp/gkd_web_deploy"
rm -rf "$WT"
git -C "$REPO" fetch origin master
git -C "$REPO" worktree prune
git -C "$REPO" worktree add --detach "$WT" origin/master

# Copy mirrored website files ("", "docs/", "site/") into $WT, then:
git -C "$WT" add -A
git -C "$WT" commit -m "feat(site): <concise summary>"
git -C "$WT" push origin HEAD:master
git -C "$REPO" fetch origin master
git -C "$REPO" worktree remove --force "$WT"

# Verify GitHub Pages workflow completion (~55s):
gh run list --repo shishyan/GuruKulaDesam --limit 2
```

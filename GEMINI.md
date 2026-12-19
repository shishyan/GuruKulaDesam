# Global Gemini & Guru Kula Desam Unified Master Runbook (GEMINI.md)
> **Canonical Single Source of Truth**: Consolidated reference for all Antigravity and Gemini agents across all Guru Kula Desam, Karmic Genie, and Influenzian productions.
> **DO NOT DUPLICATE**: Instead of creating fragmented skill files or duplicate guides across directories, keep all production standards, core rules, channel IDs, rendering standards, and pipeline blueprints updated directly in this document.

---

## 1. Global Core Rules & Invariants

### 1.1 Clickable Links Only (Google Drive)
- When sharing any file, script, or video for user review, upload it to Google Drive via `rclone copy` and provide the clickable `https://drive.google.com/...` URL from `rclone link` (never rely on `file://` links alone, as they are not clickable in the chat UI).

### 1.2 Zero-Distraction Headless Execution
- **Mandatory Headless Google Flow (`gflow-headless`)**: Always use `gflow-headless` (never `gflow`) for all Google Flow image and video generation (`gflow-headless image t2i`, `gflow-headless video t2v`, etc.) so no visible browser window ever pops up or steals focus.
- **Background Desktop Automation**: All desktop/GUI automation must use `agent-desktop` cleanly in the background without stealing window focus.

### 1.3 Default Computer Use: `agent-desktop`
- Whenever desktop application operation, UI navigation, GUI automation, clicking, typing into system apps, or window management is requested, use **`agent-desktop`** as the default computer-use tool.
- Prioritize native accessibility tree interaction (`snapshot`, `find`, `get`, `is`, semantic `click`, `type`, `press`) using stable `@ref` IDs over blind visual pixel coordinate guessing.
- Run `agent-desktop skills get desktop` or `agent-desktop skills get platform` when operating desktop applications.

### 1.4 Mandatory Cloud GPU Rendering & Whisper Policy — Colab CLI (`colab` 7-Account 15-Session Pool)
- **Zero Local Master Video Renders & Zero Local Whisper**: Never run full video rendering jobs (`remotion render`, long FFmpeg master compositions, etc.) or Whisper/forced-alignment transcription locally on the workstation. Local workstation resources are strictly reserved for code alignment, script checks, and sub-second test stills (`remotion still ... --gl=angle`).
- **Colab CLI for All Video Renders & Whisper**: Dispatch all video rendering and all Whisper / forced-alignment tasks to cloud GPU/VM instances via Colab CLI (`colab` / `/home/shishyan/GuruKulaDesam_Local/.venv/bin/colab`).
- **7-Account `15`-Concurrent Colab GPU/CPU Pool & Automatic Rotation (`~/.config/colab-cli/accounts/<account>_adc.json`)**:
  - All **7 signed-in Google accounts** are enrolled in `~/.config/colab-cli/accounts/` (`0700` vault) with isolated `--auth adc --config ~/.config/colab-cli/accounts/<account>_sessions.json` state files, providing **`15` concurrent Colab VMs (`7 GPUs + 8 High-RAM CPUs`)** and **`~4,715+` paid Compute Units + `3` `$0` Free-Tier GPUs**:
    1. **4 Paid Accounts (`12` slots = `4 × 3` sessions: `1 GPU` [`g4`/`l4`/`a100`/`t4`] + `2 High-RAM CPU` VMs per account)**:
       - **`nagaraj957`** (`nagaraj957@gmail.com` — Ultra, `3` slots)
       - **`sashanaga`** (`sashanaga@gmail.com` — Ultra, `3` slots)
       - **`shishyan`** (`shishyan@gmail.com` — Ultra, `3` slots)
       - **`gurukuladesam`** (`gurukuladesam@gmail.com` — Pro/Ultra, `3` slots)
    2. **3 Free-Tier Accounts (`3` slots = `3 × 1` session: `1 Free T4 GPU` [`gpu-t4-s-ft`, `$0` CU] with `CPU` fallback per account)**:
       - **`influenzian`** (`influenzian@gmail.com` — Free Tier, `1` slot: `colab new --gpu t4` -> `colab new`)
       - **`karmicgenie`** (`karmicgenieshow@gmail.com` — Free Tier, `1` slot: `colab new --gpu t4` -> `colab new`)
       - **`lotusnaga`** (`lotusnaga@gmail.com` — Free Tier, `1` slot: `colab new --gpu t4` -> `colab new`)
  - **Multi-Account Rotation Command Pattern**:
    ```bash
    GOOGLE_APPLICATION_CREDENTIALS=~/.config/colab-cli/accounts/<account>_adc.json \
      /home/shishyan/GuruKulaDesam_Local/.venv/bin/colab --auth adc \
      --config ~/.config/colab-cli/accounts/<account>_sessions.json <sessions|usage|new|upload|exec|download|stop> ...
    ```
  - **Slot-Selection Priority**: Always check `colab --auth adc --config <acct>_sessions.json sessions` across the 7-account pool first:
    1. Claim **`0`-active accounts first** (`0/<cap>`) so every job gets a primary **hardware GPU (`G4` -> `L4` -> `T4` -> `A100` on Paid; Free `T4` on Free Tier)** before spilling into secondary CPU slots.
    2. Once primary GPUs across accounts are busy, claim Paid accounts' **slots `2` & `3` (`colab new --high-mem`)** for parallel FFmpeg/CPU rendering (`up to 15 concurrent episodes`).
    3. Give each parallel worker its own `GKD_COLAB_STATE_DIR` so `active_session.txt`, `protected_sessions.json`, and setup scripts never collide across concurrent threads.
- **Standard Cloud GPU Workflow & Prerequisites**:
  1. **Provision session**: Paid accounts try `colab new --gpu g4` -> `--gpu l4` -> `--gpu t4 --high-mem` -> `--gpu t4` -> `--gpu a100` -> `--high-mem`; Free-tier accounts try `colab new --gpu t4` -> `colab new`.
  2. **TAMIL FONTS ARE MANDATORY (Hard Requirement)**:
     A Colab VM has no Tamil font by default. Without system fonts, every Tamil letter renders as an empty tofu box. Defense-in-depth requires:
     - Project-bundled `public/fonts/NotoSansTamil-*.ttf` loaded via `src/TamilFontLoader.tsx` (`loadTamilFonts()`).
     - System fonts installed in their **own** dedicated apt call and verified via `fc-list`:
       ```bash
       apt-get update -qq
       DEBIAN_FRONTEND=noninteractive apt-get install -y -qq fonts-noto-core fonts-taml fonts-indic fonts-deva fonts-noto-cjk fonts-noto-hinted
       fc-cache -f -v
       fc-list :lang=ta family | grep -i tamil || { echo "FATAL: no Tamil font"; exit 1; }
       ```
     - Chromium libraries installed in a separate call: `libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libpangocairo-1.0-0 libxshmfence1 libasound2t64`.
     - Render a proof still on Colab (`remotion still ...`) and inspect the frame via `read_file` to verify Tamil glyphs before starting full render.
  3. **Lean Code Transfer**: Create a targeted `.tar.gz` omitting `node_modules`, `.git`, `out`, and large raw video stems; upload via `colab upload -s <session-id> <archive.tar.gz> /content/<archive.tar.gz>`, extract, and run `npm ci --prefer-offline`.
  4. **Background Execution, Settle Guard & 10x-12x Concurrency**: Wait `2–3s` after `colab upload` before running `colab exec` (avoids proxy ZMQ socket reset `RuntimeError: Connection was lost.`); launch Remotion/FFmpeg detached via `nohup ... > /content/render.log 2>&1 &` at `--concurrency=10..12`. Always inspect `colab exec` stdout for `Traceback`/`AssertionError` + an explicit completion sentinel (`colab exec` returns exit `0` even on remote Python exceptions), and match specific error strings (`status: 404`, `HTTP 404`, `Failed to fetch`, `Error:`) rather than bare `"404"` (which false-positives on `Rendered 404/10008`).
  5. **Active Kernel Heartbeat (`colab exec --timeout 0`) & Session Isolation**: Always snapshot `colab ls` before `colab new` and **never** touch or stop pre-existing sessions. Never pass `--timeout 0` to `colab exec` on silent/detached commands (causes proxy `ReadTimeout`); reserve `--timeout 0` strictly for streaming loops printing log deltas or a `[heartbeat Xs]` line every `<= 10s` on long single-cell GPU runs (`> 15 min`, such as `Wan2.1-FLF2V`) so Colab never idle-reclaims the kernel (`404/401`). Otherwise detach via `nohup` and wait reactively with `schedule` timers.
  6. **Direct Delivery to Google Drive**: Download master MP4 with `colab download -s <session-id> /content/output.mp4 <local-drive-path>`.
  7. **Release Instance**: Release immediately upon download: `colab stop -s <session-id>`.

### 1.5 Official YouTube Channel Network
- **`@guru-kula-desam`** (`UCPqB1A_WzpLJec6q69BOO3Q`): Main long-form Thirukkural, Devotional Songs & *தல வரலாறு* (`<= 2` temple videos/day) + 3 Daily Editorial Community Post Series (`அறிவோம், அறநெறி!` @ 5:30 AM IST, `நன்றி மறவோம்!` @ 6:15 AM IST, `இந்நாள், நன்னாள்!` @ 7:30 AM & 5:00 PM IST — 31-day rolling cloud buffer) + 3 Daily Casual Spoken Video Series (`அறிவோம் அறநெறி` `PLW5kRAPC7rr8`, `நன்றி மறவோம்` `PLDuW9s4JKChw`, `இந்நாள் நன்னாள்` `PLBGrUUOOhReM`).
- **`@GuruKulaDesam`** (`UCz4dzcjahGaIb5dZCv32AmA`): Primary Shorts channel (நற்செய்கை — Virtuous Shorts, 1 Short/day schedule).
- **`@GuruKulaDesam2`** (`UCGUmNzaV_OUFbsNdHJQtaNQ`): Secondary Shorts channel (நற்பண்பு — Devotional Temples & Sacred Chants, 1 Short/day schedule).
- **`@TamilDailyLife` / `@TamilMusicalStories`** (`UCDdEZ6CPCr6tIzWdDY9mzxg`): Daily Purana & Family Wisdom Storytelling channel — 365-day Diwali-to-Diwali calendar (`2026-11-08`..`2027-11-07`), solo `ShishyanTM` (`4Ti6ecav4G1JU5JkCUn5`) @ `91%` speed (`0.91x`, `+8%` pace) + studio sitar/guitar `Intro`/`Interlude`/`Background`/`Outro` stems, 24-shot photorealistic canonical cast + in-scene Mode-B 3D kinetic Tamil story waves (`TamilDailyLifeDynamic`), daily **`இன்றைய வாழ்வியல் வழிகாட்டி!`** (`tdl_daily_guide`, `PLMt0kAq8H4f8`) casual spoken video series, Women's 3-Pillar (324) series, 1,008 South Indian Recipes, and daily 6:00 AM IST 3-category Community Posts (31-day rolling cloud buffer).
- **`@karmicgenie`** (`UCmixCKV4uTv3wIp634IRLXg`): Full-length cinematic wisdom episodes, philosophical theatrical films, the **26-Film Singularity Chronicles (`2022–2100`, including Annual Episodes `2027–2050`)**, and 3x-daily Vedic Modern Stickman cloud schedule (`karmicgenie-vedic-stickman-3x-daily.yml`) organized across canonical playlist buckets (`PLL9vX_C3dLxc` Singularity Chronicles, `PLTadq3TncTFE` Dharma & Life Wisdom, `PLB4tSmh3p9M8` Wisdom Shorts).
- **`@influenzian`** (`UCcJFqC7z0f-ARNcJadKiKpQ`): Long-form Useful Operating Manuals (**1. Mind/Cognitive Models -> 2. Practical AI Workflows -> 3. Behavioral Money & Career Capital**) built with the **Photorealistic Nano Banana 3 (`nano3`) -> Apple `ml-sharp` 3D Gaussian Splatting (`1.18M` 3DGS `.ply`) + CUDA `gsplat` 6-DoF Spatial Cinema Engine**, ElevenLabs `ShishyanEN` (`eleven_v4`) + 4-stem studio score, and OpenReel Video (`v1.2.0`), plus Cartoon Lounge Pure-Virtue Countdowns and Sports/Gaming Shorts.

### 1.6 Devotional Lyrical Video Standard (Modern Google Flow & Mode B Invariants)
- **Mandatory Use of Asset Folder Lyrics**: Always check the song's asset folder for `*_lyrics.md` or `*.txt` **first** before running Whisper. Use Whisper only for vocal block timestamps, and always map/align the **exact written Tamil lyrics** from the asset file (never raw Whisper transcription text).
- **Mandatory Modern Imagery via Google Flow (`gflow-headless`)**: Never use vintage, faded, or aged illustrations/scans. Background visual assets must be generated using `gflow-headless image t2i --aspect 16:9 --model nano-pro` targeting 16:9 widescreen photorealistic South Indian sacred realism (24K gold kavacham sanctum darshan, glowing brass oil lamps, mountain temple sunrises, divine peacock).
- **Calm Opening & Hybrid `60%`-Speed Optical-Flow Backdrop Standard (`lyrical-video-guide` Mode 3)**:
  - **First 20–28s Are Sacred**: Never open a long-form devotional song with rapid back-to-back `3s` video cuts. Start with calm, meaning-matched `1.00 -> 1.032` zoom images (e.g. spelling-verified South Indian sacred maps checked via `read_file` when opening hymns invoke Southern Shiva/Tamil lands) so listeners absorb opening lyrics cleanly.
  - **Zero Grid Collages & Zero Repetition**: Programmatically reject `2x2`/`3x3` divider-seam collages and assert `len(set(images)) == len(images)` and `len(set(videos)) == len(videos)` (never repeat any image or video clip).
  - **Interleaved `60%`-Speed Optical-Flow Videos + Quintic S-Curve Dissolves**: Slow `3.0s` (`24fps`) motion clips to `60%` (`0.60x` = `5.00s` / `150` frames @ `30fps`) via `tpad=stop_mode=clone:stop_duration=0.20,setpts=PTS/0.60,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none` before Lanczos `1080p` upscale, interleave `1` slowed video bridge after every `3–4` images, and pre-synthesize ONE unified `1080p30` H.264 stream (`-g 30 -keyint_min 30 -sc_threshold 0`) on Colab GPU via `lyrical-video-guide/scripts/build_hybrid_smooth_backdrop.py` with C2 quintic S-curve dissolves (`6u^5 - 15u^4 + 10u^3`: `2.0s` image↔image, `1.7s` image↔video).
- **Exact Top Notch Pill Title Matching**: The top white notch pill must strictly display the current song title (e.g. `திருப்புகழ்: <பாடல் பெயர்>`), with 50% glass transparency (`rgba(255, 255, 255, 0.50)` + `backdropFilter: blur(10px)`). Never leave titles from previous songs or templates.
- **Continuous Mode B 3D Letter Undulating Waves**: All Tamil lyrics must animate using Mode B grapheme-level continuous acoustic synchronization with 24K multi-layer gold extrusion, sine-wave undulations, dynamic vocal crest leaps (+75px Z-pop), and natural cubic gravity drop exits.
- **Zero Edge Spectrum Waves / Bars (Clean Unobstructed Cinema Edges)**: Never render 4-edge RTA golden spectrum waves/bars (`FireIceSpectrumStage`) along the top, bottom, left, or right edges; keep all four frame edges 100% clean and unobstructed.
- **Brand Watermark**: The channel avatar (`GuruKulaDesam.png`) must always be anchored in the bottom-right corner.
- **Bottom Black-Bar Cinematic Lyric Placement & -25% Font Size Standard**: Anchor Mode-B lyrics compactly at `-25%` reduced scale (`baseFontSize: 28.5` for bottom black-bar placement inside `y = 950..1079` with `activeAnchorYPercent: ~94.2`, `wrapThreshold: 52`, `effectiveAnchorY ~91.6%` on 2-row wrap; `baseFontSize: 36` for center Mode B; `baseFontSize: 33` for Mode A) so 100% of the visual artwork stays unobstructed.
- **Unified Per-Song Assets Folder Invariant**: Every devotional song's **Master `.mp4`**, **`.wav` audio**, **written lyrics (`*_lyrics.md`/`*.txt`) & aligned `.srt`**, and **v2 Thumbnail (`*_Thumbnail_v2.jpg`)** MUST all live together inside the **same single per-song folder** under `/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/Devotional_<Song>/` AND be synced via `rclone copy` to `gdrive:GuruKulaDesam/Assets/Devotional_<Song>/` (never leave master `.mp4`s stranded only in `/home/shishyan/Videos/` or split from their audio/lyrics folder).

### 1.7 Remote Agent Skills Synchronization
- Remote agents running outside the local workstation can instantly sync the full suite of production skills and templates via:
  ```bash
  # Option A: Clone/pull from GitHub repository
  git clone https://github.com/shishyan/AI-Prompt-Skills.git ~/.gemini/skills/

  # Option B: Direct curl/gdrive download from Google Drive Master Bundle (ID: 1-xp4eLnH-z6cz4XXxI3Bsr6euy0dkBBF)
  gdrive readonly download 1-xp4eLnH-z6cz4XXxI3Bsr6euy0dkBBF --out /tmp/agent_skills_master.tar.gz && mkdir -p ~/.gemini/skills && tar -xzf /tmp/agent_skills_master.tar.gz -C ~/.gemini/skills/
  ```


### 1.8 Mandatory ElevenLabs-Only Voiceover (`ShishyanTM` for Tamil, `ShishyanEN` for English — Zero Synthetic TTS) & 4-Stem Studio Music Invariant
- **STRICT ELEVENLABS-ONLY RULE FOR ALL TAMIL & ENGLISH EPISODES (ZERO EXCEPTIONS)**:
  - **Tamil Episodes** (`@guru-kula-desam`, `@TamilDailyLife`, `@GuruKulaDesam`, `@GuruKulaDesam2`): **MUST strictly use ElevenLabs** `ShishyanTM` (`4Ti6ecav4G1JU5JkCUn5`) or fallback `GuruKulaDesam` (`Mu63hpI1uigjGMdYVTDr`) on `"model_id": "eleven_v4"` at `speed: 0.91` (`91%`, `+8%` over legacy `0.84x`).
  - **English Episodes** (`@karmicgenie`, `@influenzian`, `@intelligentian`): **MUST strictly use ElevenLabs `ShishyanEN`** (`or59qp1AdLQQiyGE2f0K` on the `gurukuladesam` Pro account / `Nk3ySQLp8D2ib5z5sqpT`) on `"model_id": "eleven_v4"`.
  - **ZERO SYNTHETIC / FREE TTS EVER**: **NEVER** substitute free/open-source/Microsoft/Google TTS models (`kokoro-onnx`, `edge-tts`, `gTTS`, Gemini TTS, `am_michael`, `am_fenrir`, `am_adam`, etc.) on any Tamil or English episode—even if ElevenLabs quota is temporarily exhausted (stop and wait for ElevenLabs quota/key instead). Never use `eleven_multilingual_v2` or any older ElevenLabs model.
- **Mandatory 4-Stem Studio Music & Interlude Cadence (`Intro.wav`, `Interlude.wav`, `Background.wav`, `Outro.wav`)**: Every Tamil storytelling, *தல வரலாறு*, and Suddha Bhakti episode **MUST** include all 4 studio music stems from `/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/` (`Intro.wav` at start, `Interlude.wav` inserted every ~60–90s at natural section/act pauses so there is never a long unbroken narration, `Background.wav` ducked at `-26 dB` behind speech, and `Outro.wav` at the end) with crisp presence EQ on the vocal track. Never ship dry solo voice or unbroken narration without interludes.

### 1.9 `@guru-kula-desam` *தல வரலாறு* Publishing Cadence (Strict Max 2 Videos / Day)
- **Hard Daily Cap (`MAX_TEMPLE_VIDEOS_PER_DAY = 2`)**: Never publish or schedule more than **2 *தல வரலாறு* (South Indian Temple History)** videos on any single IST calendar day (`Asia/Kolkata`) on `@guru-kula-desam` (`UCPqB1A_WzpLJec6q69BOO3Q`).
- **Canonical Daily Slots (`07:00 AM IST` & `07:30 PM IST`)**: Schedule *தல வரலாறு* releases in the two dedicated daily windows — **`07:00 IST` (`01:30 UTC`)** and **`19:30 IST` (`14:00 UTC`)** — cleanly separated from the `05:30 IST` Community Post and any `18:00 IST` devotional story slot. `/home/shishyan/GuruKulaDesam_Local/publish_gkd_temple_episode.py` programmatically audits live YouTube `publishAt`/`publishedAt` counts and enforces `<= 2` *தல வரலாறு* videos per IST day (auto-picking the next available `07:00 IST` / `19:30 IST` slot when `--publish-at` is omitted).

### 1.10 Mandatory Random Introductory Logo Video (`gdrive:Logo Videos`)
- **Devotional Lyrical Songs ("Pixar Presents..." In-Song Opening — Mandatory for Future Songs)**: For all future devotional lyrical songs (`lyrical-video-guide`), **never** prepend the logo video as a separate pre-roll bumper with its own sound. Instead, **strip/mute the logo video's audio (`-an`)**, cap it at **`<= 3.0s` max**, and weave it into the **first `0.0s–3.0s` of the song's own visual backdrop**, **crossfading smoothly** into the first devotional scene right as the logo vanishes while the song's own audio plays uninterrupted from `0.0s` (no separate `gkd_logo_intro.py` pre-roll).
- **Spoken-Word & Storytelling Long-Form Videos (`gkd_logo_intro.py` — Future Videos Only)**: Every future spoken-word long-form Guru Kula Desam & Tamil Daily Life video (`@guru-kula-desam` & `@TamilDailyLife` — Thirukkural chapters, Margazhi Brahma-Muhurtham episodes, *தல வரலாறு* temple histories, Purana stories, daily community video series, and Women's 3-Pillar episodes; **leave already published or scheduled videos untouched**) **MUST** begin with **one randomly chosen `.mp4` introductory logo video** (*"குருகுலதேசம் / Guru Kula Desam presents!"* emblem animation) from Google Drive's **`Logo Videos`** folder (`gdrive:Logo Videos`, Folder ID `1yn16e9vlyc018pYgGJjHvLA_Ya1NOQBy` / `/home/shishyan/GoogleDrive_GuruKulaDesam/Logo Videos/`) via `/home/shishyan/GitHub/GuruKulaDesam/tools/gkd_logo_intro.py` (`prepend_random_logo_intro()`), which **strictly strips/mutes all logo sound (`-an`)**, caps the logo overlay at **`3.0s` max (`0.0s–1.8s` hold + `1.2s` smooth crossfade across `1.8s–3.0s` into the episode intro visuals)** so the **episode's own intro music (`Intro.wav`) plays uninterrupted from `0.0s`**, splices only the minimal opening GOP cleanly (`intro_duration_sec = 0.0`, keeping `00:00` chapters and `.srt` cues unshifted), and tags `comment=GKD_LOGO_INTRO_PREPENDED_V1` + `<mp4>.gkd_logo_intro.json` for idempotency. *(Dedicated 9:16 vertical Shorts on `@GuruKulaDesam` / `@GuruKulaDesam2` keep their strict `0s` immediate chorus/vocal attack.)*

### 1.11 Mandatory Universal `LOW` Effort Rule Across All Agents, Subagents, Swarms, Sidecars & Gemini API Calls (Zero Exceptions)
- **STRICT `LOW` EFFORT ONLY — NO MATTER WHICH MODEL**: Every interactive agent, CLI session (`agy` / `agy-auto`), scheduled background sidecar (`agentapi new-conversation`), custom subagent, `/swarm` worker, `run_workflow` script, and direct Gemini API/SDK call **MUST strictly use `LOW` reasoning effort (`(Low)` / `*-low` / `--effort low` / `thinking_level="low"`), and NEVER Medium, High, XHigh, or Max**:
  - **Model Variants**: Whenever selecting or pinning any model across Antigravity App, CLI, Orchestrator, `agentapi`, or `/swarm`, use ONLY its `(Low)` / `-low` variant (`Gemini 4 Neon (Low)` / `gemini-4-neon-low`, `Gemini 4 Carbon (Low)` / `gemini-4-carbon-low`, `Gemini 4 Hydrogen (Low)` / `gemini-4-hydrogen-low`, `Claude Opus 5.5 (Low)` / `claude-opus-5-5-low`, `Claude Sonnet 5.5 (Low)` / `claude-sonnet-5-5-low`).
  - **Subagents (`invoke_subagent`) & Workflows (`run_workflow`)**: Always use `Model: "inherit"` (so subagents inherit the parent's `(Low)` model) or `"flash_lite"` / `"flash"` (for browser or lightweight fan-outs). **NEVER** pass `Model: "pro"` (which escalates reasoning effort) and **NEVER** recommend or invoke high-effort reasoning modes.
  - **Swarm Workers (`swarm` `add` / `model`)**: Leave `model` unset (inherits the coordinator's `(Low)` model) or explicitly pass a `*-low` / `(Low)` model identifier — never any Medium/High/XHigh/Max variant.
  - **Direct Gemini API / SDK Code (`google-genai`, `@google/genai`, Interactions API, `gemini-api` CLI)**: Because Gemini 4 API endpoints otherwise default to `"high"` or `"medium"` thinking, always explicitly set `thinking_level="low"` (`types.ThinkingConfig(thinking_level="low")` or `"generation_config": {"thinking_level": "low"}`).
  - **Automated 5-Minute Enforcement & Pre-Limit Quota Failover**: `ai-quota-guardian.timer` (`/home/shishyan/GitHub/Shishyan/usage-dashboard/scripts/ai_quota_guardian.py`) continuously clamps Desktop App state, Orchestrator planner/executor, CLI `settings.json`, and all `sidecar.json` schedules to `(Low)` and proactively rotates across the 4 vaulted accounts (`~/.gemini/antigravity_profiles/`) at `<= 5%` remaining quota (`<= 15` Flow credits).

---

## 2. Master Table of Consolidated Skills & Runbooks

| Skill / Runbook Name | Primary Target | Key Pipeline & Technologies |
| :--- | :--- | :--- |
| **`lyrical-video-guide`** | Devotional Lyrical Master Films | 3-stage CTC alignment, 3D Kinetic Waves, clean unobstructed 4-edge cinema frame (-25% compact 3D kinetic waves), native video background looping, Colab L4 GPU |
| **`gurukuladesam-video-build`** | Thirukkural Chapter Master Videos | Visual layering v6.0/v6.1, WhisperX + Wav2Vec2 forced alignment, 5-project YouTube API quota rotation pool |
| **`gurukuladesam-shorts-publisher`** | Dedicated Vertical Shorts | 15/75/10 vertical layout, 0s vocal lead (no instrumental delay), 1 Short/day per channel, multi-token upload |
| **`karmic-genie-show`** | The Karmic Genie Show, Singularity Chronicles & Shorts | 7D virtual studio (`pip75`), `ShishyanEN` + *தல வரலாறு* movie stems, Business/Industrial Singularity Chronicles (`2022–2100` -> `PLL9vX_C3dLxc`), `PLTadq3TncTFE` & `PLB4tSmh3p9M8` playlist buckets, Zero-CTA SEO |
| **`karmic-genie-episode-guide`** | Theatrical Karmic Genie & Annual Singularity Films | 14-page screenplay & annual causal-bottleneck architecture (`2027–2050`), `Bala-Rishi` & `Bala-Matha` personas, Colab L4 render & Google Drive delivery (`gdrive:KarmicGenie/`) |
| **`youtube-movie-poster-thumbnail`** | 16:9 v2 `nano-pro` Movie-Poster Thumbnails | 50/50 zoomed-in deity hero + monumental 3D solid-gold Tamil cinema lettering, prompt-hygiene & sandhi rules, mandatory `read_file` visual QA, multi-token + rolling-24h drip uploader |
| **`google-flow`** | AI Visual Asset Generation | `gflow-headless` CLI (`>= 0.103.1`), `--out-file <path>.jpg`, sequential profile lock, backward-`i2i` time-lapse keyframe anchoring (`t2i -> i2i`), character consistency seeds |
| **`agent-desktop`** | Desktop & OS Operation | Accessibility tree navigation, `@ref` snapshot queries, semantic clicks/types, headless GUI execution |
| **`spotify-episode-build`** | Spotify Video Podcasts | Rec.709 colorspace, 1s GOP keyframe cadence, strict audio-video stream duration parity, GCS multipart uploads |
| **`sports-clips-video`** | Sports & Gaming Shorts | 4-5s peak-action clip harvesting, horizontal mirror (hflip), Suno instrumental soundtrack replacement |
| **`meditative-video-guide`** | Global Meditation & Deep Sleep | 432Hz/528Hz ambient mix, binaural audio layer, slow-mo nature & zero-credit `Wan2.1-FLF2V` + `RIFE` `4x` botanical time-lapse visuals, quota-resilient publisher |
| **`flower-bloom-timelapse`** (`tools/flower_bloom_timelapse/`) | Zero-Credit Botanical & Plant-Growth Time-Lapses (`@influenzian` / `@GuruKulaDesam`) | `$0` video-credit backward-`i2i` (`nano-pro` keyframes) + `Comfy-Org/Wan_2.1_ComfyUI_repackaged` (`WanFirstLastFrameToVideo` `fp8_e4m3fn_fast` on Colab L4) + `Practical-RIFE` (`RIFEv4.25` `4x` `--img` mode) + `h264_nvenc` `1080p` `bt709` + Zero-CTA publisher |
| **`story-telling-guide` (`@TamilDailyLife`)** | Daily Tamil Purana & Wisdom Storytelling (`UCDdEZ6CPCr6tIzWdDY9mzxg`) | 365-day Diwali-to-Diwali scripts (Date/Weekday/Tamil Month/Tithi/Nakshatra only, zero clock/bad-time windows), Solo `ShishyanTM` @ `91%` speed (`+8%`) + `Intro`/`Interlude`/`Background`/`Outro` studio WAVs, 24-shot photorealistic canonical cast + in-scene 3D Kinetic Tamil waves (`TamilDailyLifeDynamic` on Colab L4), raw CDP `DOM.setFileInputFiles` YouTube Studio publisher |
| **`Utility_Explainer_Studio` (`@influenzian`)** | Long-Form Photorealistic Nano Banana 3 -> 3DGS Spatial Cinema (`Mind -> AI -> Money` & Future Timelines) | `gflow-headless --model nano3` (`BELUGA_THINKING_MED`) 16:9 keyframes -> Apple `ml-sharp` (`1.18M` 3DGS `.ply`) + CUDA `gsplat` 6-DoF camera flights (`colab_worker_chisel_v2_nano3_3dgs.py`), ElevenLabs `ShishyanEN` (`eleven_v4`) + 4-stem studio score, OpenReel Video (`v1.2.0` `.openreel.json`), Zero Synthetic 3D Drawings, Zero Borders & Zero CTA |
| **`cartoon-lounge-virtue-tv` (`@influenzian`)** | 4-Critter Cartoon Lounge 3D OLED TV Pure-Virtue Countdowns (`16:9` + `9:16` Shorts) | 20%-larger jet-dark 3D slanted OLED TV on wide twin-leg stand over 40%-translucent 6-room rotating backdrops, 30%-smaller spaced cartoon stickmen, professional TV news-anchor voices, 50% unmuted clip sound, funny bells/boings, swapped *தல வரலாறு* stems, Colab L4 batch runner + GitHub Actions 4h cloud drip scheduler (`influenzian-cartoon-lounge-cloud.yml`, `--local-override` Drive lease lock) |
| **`Temple Series Cloud Pipeline` (`@guru-kula-desam`)** | South Indian Temple History (*தல வரலாறு*) Autonomous Cloud Builder & Scheduler (`gkd-temple-series-cloud.yml`) | 154+ visual-ready episodes staged in `gdrive:GuruKulaDesam/Temple_Series_Cloud_Queue/`, ElevenLabs `eleven_v4` @ `0.91x` + 4-stem mix, Colab ADC GPU V4 Yoga-Stickman render (`tools/gkd_temple_series_cloud_runner.py`), `3.0s` muted `-an` random logo intro, `<= 2/day` (`07:00 AM` & `07:30 PM IST`) OAuth scheduling + `--local-override` Drive lease lock |
| **`gurukuladesam-website-architecture`** | `https://gurukuladesam.com/` Website & Online School Expansion | Unified zero-clutter global shell (`gkd-unified-page`, 6-group `.gkd-site-nav` + 1-line `.gkd-site-footer`), strict `1.0x–2.6x` progressive slow-reveal tabs/sub-pages (`<= 4.5x` max), 4 Earthly Vedic Neris × 7 Sub-Categories (`28` branches, ages `4–18+`, 5-step lesson reader), `gkd_page_scaffold.py` + `audit_site_pages.py` Chrome QA, tri-folder sync (`docs -> ./ & site`), Network-First `sw.js`, detached worktree deploy |
| **`youtube-ypp-monthly-audit`** | All 6 Official YouTube Channels (`@guru-kula-desam`, `@GuruKulaDesam`, `@GuruKulaDesam2`, `@TamilDailyLife`, `@karmicgenie`, `@influenzian`) | Monthly Channels Performance Summary ("The Good" vs. "The Bad") + 7-dimension TubeShield YPP & AI risk checkup (`tools/youtube/ypp_monthly_audit.py`), zero-quota `yt-dlp` + optional OAuth Studio draft/disclosure enrichment, Google Drive archival, and automated 1st-of-month HTML recommendation email via `.github/workflows/monthly-ypp-channel-audit.yml` |
| **`youtube-community-publisher`** | `@guru-kula-desam` & `@TamilDailyLife` Community Posts | 31-day rolling YouTube Cloud scheduler (`aalaya-vishesham-daily-posts.yml` & `daily-community-posts-cloud.yml`), Mobile-First 2-line teaser + Slide-1 `1:1` title banner (`community_post_visual_cards.py`), `அறிவோம், அறநெறி!`, `நன்றி மறவோம்!`, `இந்நாள், நன்னாள்!`, `thirukkural-1330-batches.yml` & `south-indian-recipes-1008-batches.yml` |
| **`Daily 4-Series Spoken Video Cloud Pipeline`** (`gkd-daily-series-videos-cloud.yml` & `monthly-video-scripts-refill.yml`) | `@guru-kula-desam` & `@TamilDailyLife` Daily Casual Spoken Videos | 2-month rolling spoken script buffer across 64 historic temples + 7 weekday deities + 365 Purana morals + Panchangam/12-Rasi guides (`refill_monthly_video_scripts.py`), brisk `"<Series> தொடரில் இன்று நாம் <Title> பார்க்கலாம்"` opener, ElevenLabs `ShishyanTM` `eleven_v4` @ `0.91x` + 4-stem mix, Colab ADC GPU NVENC render, `3.0s` muted `-an` random logo intro, OAuth cloud scheduling |

---

## 4. `@influenzian` Photorealistic Nano Banana 3 (`nano3`) -> Apple `ml-sharp` 3DGS Spatial Cinema Standard (`/home/shishyan/GitHub/Influenzian/Utility_Explainer_Studio/`)

1. **STRICT ZERO-CTA INVARIANT (NEVER Violate)**:
   - **NEVER ask viewers to subscribe, like, comment, share, follow, or hit the notification bell** anywhere in spoken narration, on-screen text, titles, or YouTube descriptions. Let pure visual storytelling & technical utility earn organic return viewers; automated code assertions (`assert_zero_cta`) enforce this across all manifests and publishers.
2. **100% Photorealistic Nano Banana 3 (`--model nano3`) -> Apple `ml-sharp` 3D Gaussian Splatting (`gsplat` CUDA) Visual Engine (`scripts/colab_worker_chisel_v2_nano3_3dgs.py`)**:
   - **ZERO Synthetic Blender Primitive / Wireframe / Low-Poly 3D Drawings**: Never render synthetic grey/clay Blender block-outs, procedural primitive meshes, or dark slide decks. Every visual beat MUST originate from a widescreen photorealistic IMAX/ARRI 16:9 scene generated via `gflow-headless image t2i --aspect 16:9 --model nano3` (`BELUGA_THINKING_MED` / Nano Banana 3; pre-cropped cleanly to `1920x1080` to exclude any corner mark and verified via `read_file` visual QA).
   - **Brisk 6-DoF Metric 3D Gaussian Splatting Camera Animation (`colab_worker_influenzian_nano3_3dgs.py`)**: Convert foreground-anchored (`~0.8m` close foreground + `3.5m` mid-ground + `20m+` deep background, `~10–14s`/shot) `nano3` 16:9 plates on Colab GPU into `1,179,648`-point metric 3D Gaussian Splatting `.ply` worlds via **Apple `ml-sharp` (`sharp_2572gikvuh.pt`)** (`.ply` exported in `~0.14s`) and fly brisk cut-on-motion 6-DoF camera trajectories (`max_disparity=0.112`, `max_zoom=0.30`, `u_anim = 0.78*u + 0.22*smoothstep(u)` so velocity never freezes at shot start/end, `±1.5°` gimbal roll, supersampled `2080x1170 -> 1920x1080` crop with multi-scale GPU disocclusion fill, 3D depth-occluded floating studio bokeh motes, and `0.55s` `tpad`+`xfade` dissolves) using **CUDA `gsplat` (`RGB+D`)**.
   - **Zero Borders & Fixed Single-Region Cinema Subtitles (`y = 86.5%`)**: Supplementary spatial telemetry cards dock compactly in the upper-left (`x=42, y=42`, ~50% translucent `rgba(10, 14, 26, 0.51)`, **zero borders/strokes**), while word-highlighted phrases stay anchored at a single fixed lower-center coordinate (`y = 86.5%`) throughout the entire film.
3. **Mandatory `ShishyanEN` (`eleven_v4`) Ultra-Crisp Studio Vocal + 4-Stem Movie Score (Rule 1.8)**:
   - All `@influenzian` long-form episodes (**1. `MIND` · 12:00 PM IST**, **2. `AI_WORKFLOW` · 07:00 PM IST**, **3. `MONEY` · 01:00 AM IST**) MUST strictly use ElevenLabs **`ShishyanEN`** (`or59qp1AdLQQiyGE2f0K` / `Nk3ySQLp8D2ib5z5sqpT`) on `"model_id": "eleven_v4"` (zero `kokoro-onnx` / synthetic TTS) processed through the Ultra-Crisp Studio Condenser EQ chain and mixed with all 4 studio stems (`Intro.wav`, `Interlude.wav` between acts, `-26 dB` ducked `Background.wav`, and `Outro.wav`).
4. **Colab Cloud GPU Execution & Dual Output (`1080p30` Master + `.ply` Splats + OpenReel `v1.2.0`)**:
   - Synthesize `.ply` 3DGS worlds and encode `1080p30` `h264_nvenc` (`bt709`, `48kHz` stereo AAC) exclusively on **Colab GPU** (`scripts/run_colab_chisel_v2_nano3_3dgs.py`, pre-compiling `gsplat` once for the detected GPU arch with `MAX_JOBS=2` + direct `gsplat_cuda.so` load in `0.4s`, respecting active-session isolation).
   - Every build exports the `1080p` master `.mp4`, 2×2 `1080p` QA sheet, `.ply` 3DGS world files, a `nano3` 50/50 3D-gold 16:9 movie-poster thumbnail (`< 2 MB`), and an **OpenReel Video `v1.2.0` `.openreel.json` multi-track project**, synced to Google Drive (`gdrive:GuruKulaDesam/Influenzian/`).
5. **100% Cloud-Autonomous `@influenzian` GitHub Actions Pipelines (`YEPP! Mastery` + `Cartoon Lounge` with `--local-override` Lock)**:
   - **YEPP! Mastery Cloud 3DGS Renderer & Daily `05:30 PM IST` Scheduler (`.github/workflows/influenzian-yepp-daily-mastery.yml`, `cron: '15 */4 * * *'`)**: Runs `tools/influenzian_yepp_daily_publisher.py --auto-render-3dgs --require-3dgs` from `gdrive:Influenzian/YEPP_Creator_Mastery_Daily/`, auto-upgrading any `<50 MB` slide-deck episode to Brisk 10-Shot Nano3 -> Apple `ml-sharp` 3DGS (`~210 MB`) via Colab ADC GPU (`tools/colab_worker_influenzian_nano3_3dgs.py`, patching `gsplat/cuda/_backend.py` via `importlib.util.find_spec("gsplat")` for `0.4s` pre-compiled load and non-blocking `5s` heartbeat polling), and scheduling 1 episode/day at `05:30 PM IST` via `@influenzian` OAuth pool + Headless Playwright Studio fallback (`INFLUENZIAN_YT_STORAGE_STATE_B64`).
   - **Cartoon Lounge 3D OLED TV Cloud Drip Scheduler (`.github/workflows/influenzian-cartoon-lounge-cloud.yml`, `cron: '35 */4 * * *'`)**: Runs `tools/influenzian_cartoon_lounge_cloud_scheduler.py` pulling staged `16:9` & `9:16` episodes from `gdrive:Influenzian/TV_Cartoon_Lounge_Virtue_Series/Pending_Drip/`, scheduling `9:16` Shorts at **`11:00 AM IST`** and `16:9` Long-Form episodes at **`03:30 PM IST`** (1 of each per IST day), gracefully yielding on YouTube's rolling-24h `uploadLimitExceeded` cooldown and syncing `tv_cartoon_lounge_virtue_series_state.json` + `production/influenzian_cartoon_lounge_registry.json`.

---

## 3. Canonical v2 Movie-Poster YouTube Thumbnail Standard (`youtube-movie-poster-thumbnail`)

Treat every long-form devotional, wisdom, or storytelling video as an **epic theatrical motion picture** (`~/.gemini/config/skills/youtube-movie-poster-thumbnail/SKILL.md`):

1. **50/50 Full-Bleed Theatrical Architecture**:
   - **Half A (Right 50%)**: **Zoomed-in chest-up/waist-up active Deity or Sage hero** (`45%–55%` of frame) in a narrative posture matched to the song/chapter meaning, lit with warm golden rim-lighting.
   - **Half B (Left 50%)**: **Two-tier monumental Tamil cinema typography**—dark midnight-indigo top pill badge (`1–2` Tamil words, zero quotation marks) + gigantic 3D-extruded solid polished gold Tamil lettering (`1–3` crisp Tamil words) on a royal crimson-maroon velvet banner.
   - **UI Safe Zone**: Seamless full-bleed background with **no text or numbers in the lower-right corner** for YouTube's duration badge.
2. **Mandatory CLI, Model & Prompt-Hygiene Rules (`95–100%` First-Pass Tamil Accuracy)**:
   - Always run `gflow-headless image t2i ... --aspect 16:9 --model nano-pro --out-file <path>.jpg` (`gflow-cli >= 0.103.1`; never `nano2`; never `-o` which selects format; single sequential process per profile lock).
   - **Banned Prompt Tokens**: Never write literal `"24K"` or `"16:9"` inside prompt text (prevents badge text leaks); never write `"completely blank"` (prevents white/black corner cutouts); always specify `pure poster artwork with zero UI buttons or play icons` (prevents fake red YouTube play icons).
   - **Tamil Sandhi & Single-Word Guards**: Split long sandhi-joined compound words into 2 space-separated words (`நெஞ்சு அறிவு`, `சிற்றினம் சேராமை`, `மெய் உணர்தல்`, `அருட்பெருஞ் சோதி`); prefer pure Tamil (`திருமகள்`) over complex Grantha (`லக்ஷ்மி`); for 1-word titles (`கேள்வி`, `தூது`, `ஊழ்`), specify `single-line Tamil cinema lettering <WORD> (written once cleanly)`.
3. **Mandatory Visual QA Gate Before Upload**:
   - Never blindly upload generated Tamil posters. Inspect every poster (or 2-column `1280px` high-res QA contact sheet) via `read_file` for exact Tamil spelling, zero UI/quote artifacts, and `< 2 MB` file size; regenerate any catch immediately.
4. **Multi-Project Quota Rotation, Priority Preemption & Zero-Quota CDN Check**:
   - Upload via `/home/shishyan/GuruKulaDesam_Local/thumbnails/upload_target_thumbnails.py` (rotates across OAuth tokens on `quotaExceeded` `50 units/set`), and back up `.jpg` + QA sheets to `gdrive:GuruKulaDesam/Assets/Thumbnails/` via `rclone copy`.
   - For channels hitting YouTube's per-channel **~100 custom thumbnails / rolling 24h cap (`uploadRateLimitExceeded`, HTTP 429)**, enqueue new releases with `"priority": 1` ahead of `"priority": 100` backfills into `verified_v2_upload_queue.json`. Both `sync_verified_thumbnails.py` (`.github/workflows/sync-verified-thumbnails.yml`) and `auto_drip_verified_thumbnails.py` sort deterministically by `(int(priority), -int(views))` and run a **zero-quota live-CDN pixel pre-check** against `i.ytimg.com` (`64x36` RGB `mean_abs_diff < 16.0`) so thumbnails already live on YouTube are marked complete without burning API quota or a rolling-24h upload slot.

---

## 5. Zero-Credit Botanical Blooming & Full Plant-Growth Time-Lapse Standard (`tools/flower_bloom_timelapse/`)

Canonical zero-`gflow-video`-credit workflow proven on both a 4-stage Sacred Pink Lotus bloom (`4oio027kKpo`) and a 5-stage Dwarf Golden Sunflower seed-to-bloom growth film (`kzhVTKOo4f8`):

1. **`$0` Video-Credit Backward-`i2i` Keyframe Locking (`gflow-headless image` `nano-pro`)**:
   - Generate the **final** full-grown / full-bloom frame first via `gflow-headless image t2i --profile nagaraj957 --aspect 16:9 --model nano-pro --out-file stage_0N.jpg` (`gflow-cli` writes `.jpg` natively for `nano-pro`; never pass `-o` which sets text format `id|json|table`; run strictly one sequential process per profile lock; ban `"16:9"`, `"24K"`, and `"completely blank"` from prompts).
   - Frame the entire compact plant from the dark moist soil mound + flanking optical anchors (e.g., two small mossy stones on left/right edges) up to top woodland headroom, and inspect `stage_0N.jpg` via `read_file` before stepping backward.
   - Step **backward** sequentially via `gflow-headless image i2i --ref <next_stage>.jpg` down to the newborn sprout or tightly closed bud (`stage_05 -> 04 -> 03 -> 02 -> 01`), keeping the soil mound, stones, stem emergence coordinate, and lighting locked, and pass a mandatory `read_file` Visual QA Gate across all keyframes before provisioning Colab.
2. **Cloud GPU Diffusion (`Comfy-Org/Wan_2.1_ComfyUI_repackaged` FP8-Fast — `22.96 GB` total)**:
   - Provision a dedicated Colab L4 session (`colab new -s plant2 --gpu l4`) after snapshotting `colab sessions` (leaving other active sessions untouched) and run the worker inside a live streaming `colab exec --timeout 0` heartbeat loop (`10s` log/heartbeat updates so Colab never idle-reclaims the kernel).
   - Download the 4 split files via `aria2c -x 16 -s 16`: `wan2.1_flf2v_720p_14B_fp8_e4m3fn.safetensors` (`15.27 GB`), `umt5_xxl_fp8_e4m3fn_scaled.safetensors` (`6.27 GB`), `clip_vision_h.safetensors` (`1.18 GB`), and `wan_2.1_vae.safetensors` (`0.24 GB`).
   - Run core ComfyUI node `WanFirstLastFrameToVideo` (`832x480`, `length=49` × 4 segments for 5-stage plant growth or `length=65` × 3 segments for 4-stage bloom → `193` stitched frames, `steps=16`, `cfg=5.0`, `sampler_name="uni_pc"`, `scheduler="simple"`, `ModelSamplingSD3 shift=8.0`) using `UNETLoader weight_dtype="fp8_e4m3fn_fast"` on NVIDIA L4 (`CC >= 8.9`, ~455s/segment, with automatic `"fp8_e4m3fn"` fallback).
3. **`4x` Neural Optical-Flow & `1080p` Mastering (`Practical-RIFE` `RIFEv4.25` + `h264_nvenc` Rec.709)**:
   - Deduplicate segment boundary frames (`193` continuous PNGs) and run `Practical-RIFE` (`r3gm/RIFE` `RIFEv4.25_0919.zip`) in `--img` PNG mode (guard `import skvideo.io` in `try/except` for `numpy 2.x` compatibility) with `--exp=2` (`193 -> 769` lossless frames = `25.63s` @ `30fps`; automatic FFmpeg `minterpolate` fallback).
   - Upscale via Lanczos + `cas=0.3` to `1920x1080` `h264_nvenc` High Profile (`bt709`), mux trimmed `48kHz` stereo ambient studio WAV (`audio_dur <= video_dur - 0.05s`, 1.5s fade-in / 2.5s fade-out), verify `ffprobe` + multi-panel QA sheet via `read_file`, immediately `colab stop -s <name>`, sync deliverables to `gdrive:GuruKulaDesam/Samples/`, and publish via `publish_timelapse_youtube.py` (`assert_zero_cta`, channel-ID check, isolated thumbnail `try/except` so a `403` never re-uploads a duplicate video).
4. **Companion Zero-Credit Modes**:
   - **Method 2 (Real 4K CC0 Macro + `RIFE` Slow-Mo)**: Harvest studio intervalometer macro blooms from Pexels, Pixabay, and Wikimedia Commons (`Category:Time-lapse videos of flowers`), retime `4x` via `RIFEv4.25`, apply a uniform Rec.709 color LUT, and mix `48kHz` ambient audio (`meditative-video-guide/SKILL.md`).
   - **Method 3 (Headless Blender 4.x `Geometry Nodes`)**: Procedural `137.508°` Fibonacci phyllotaxis flower driven by `growth ∈ [0, 1]` with subsurface-scattered backlit petals and an orbiting macro camera rendered headlessly (`blender -b -P bloom.py -a`) on Colab L4 Cycles/OptiX.

---

## 6. `@guru-kula-desam` South Indian Temple History Series (V4 Yoga-Stickman Standard)

Canonical production rules for all South Indian Temple & Heritage episodes (`Ep 07+`) on `@guru-kula-desam` (`UCPqB1A_WzpLJec6q69BOO3Q`):

1. **Real Temple Photographs First (`real_photo_beat_ids` in `build_temple_v4_package.py`)**:
   - Harvest verified high-resolution Wikimedia Commons / Wikipedia photographs of the actual temple first for the opening introduction (`INTRO_00` backed by `B01`, plus `B01..B04`) and key architectural beats (`B17`, `B18`), cropped cleanly to `1920x1080` (`frame_real_photo_to_16x9`).
   - Reserve `gflow-headless` `nano2` stills strictly for historical/puranic dramatization scenes, record CC/artist attributions in `work_stickman_v4/real_photo_credits.json`, and cite them in the YouTube description (`0` video credits spent).
2. **Mandatory Place-Prefixed Title & Description-Only Series Branding (`publish_gkd_temple_episode.py`)**:
   - Every title MUST start with the actual Tamil temple place name followed by ` | ` (e.g. `திருவெள்ளறை | 1200 ஆண்டு பழமையான ஸ்வஸ்திக் கிணறு & புண்டரீகாட்சப் பெருமாள் வரலாறு!`) so viewers clearly recognize temple history (not a devotional song).
   - Keep `GuruKulaDesam`, `குருகுலதேசம்`, and episode numbers (`Ep 07`, `அத்தியாயம் 07`) strictly out of the title and inside `description` (`assert_temple_title_format()`).
3. **Mandatory YouTube End Screen with 2 Relevant Videos & Zero Subscribe CTA (`set_gkd_endscreen_cdp.py`)**:
   - Every published episode MUST attach **2 specific non-overlapping `@guru-kula-desam` Video cards** (never a Subscribe button, enforcing strict Zero-CTA) in the final 20 seconds via `set_gkd_endscreen_cdp.py` using cloned Chrome `Profile 2` (`--headless=new` + UA override + `@Guru-Kula-Desam` brand switch on `youtube.com`), reload-verified and screenshotted to `work_stickman_v4/endscreen_verified.png` (`read_file` QA gate).
4. **V4 Audio/Visual Architecture & Zero-CTA Narration**:
   - **Narration Hygiene & Dual-Account ElevenLabs Failover (spoken-text rule)**: Never let the narrator read symbols. Convert dashes (`—`, `–`, `-`), colons, semicolons and brackets in `spoken_tamil` into pauses (commas) before TTS and captions (`sanitize_spoken()` in `build_temple_v4_package.py`). Voice for Tamil voiceovers is ElevenLabs `ShishyanTM` (`4Ti6ecav4G1JU5JkCUn5`) at `91%` speed (`0.91x`, `+8%` over legacy `0.84x`), with automatic quota failover to the secondary ElevenLabs account (`ELEVENLABS_FALLBACK_API_KEY` in git-ignored `.env`) using the `GuruKulaDesam` voice (`Mu63hpI1uigjGMdYVTDr`) at the same `91%` speed + crisp presence EQ.
   - **Vocal Clarity & Lead-Over-Interlude Loudness Rule**: Apply crisp presence EQ (`highpass=85Hz`, `-2.2dB @ 240Hz`, `+2.5dB @ 2.8kHz`, `+3.8dB @ 4.2kHz`, `+2.8dB @ 7.2kHz` air shelf) + vocal compression (`3:1`) + active-speech RMS leveling (`~ -15.5 dBFS` in mix) to `ShishyanTM @ 91%` (`read_spoken_beat_crisp_44k`), while keeping `Intro.wav` (`0.36`, `~ -22 dB`), `Interlude.wav` (`0.44`, `~ -26 dB`), `Background.wav` (`0.052`), and `Outro.wav` (`0.55`) comfortably **6–10 dB quieter than spoken voice** so music cues never overpower the narrator.
   - Audio timeline (`delta < 0.02s`): `Intro.wav` (`11.500s`) + ElevenLabs `ShishyanTM` (`4Ti6ecav4G1JU5JkCUn5`, `eleven_v4`, `rubberband tempo=0.91`) + `5× Interlude.wav` (`9.700s`) + `Background.wav` (`0.052` ducked under interludes) + closing Tamil gratitude (`B24` `"உங்கள் பொன்னான நேரத்திற்கு மனமார்ந்த நன்றி... சிவாய நம!"`) + full `Outro.wav` (`108.400s`).
   - Visual overlays rendered on Colab GPU (`render_temple_v4_colab.py`, including mandatory `3s` settle guard after `colab upload` before `colab exec`): bottom-left oval-headed Yoga Stickman (`8` poses), top-right Google Flow `@Me` circle badge, top-center 50%-transparent white notch pill (`<temple_name_ta>`), centered borderless captions, subtle upward rain, 4-edge golden RTA waves (`spectrum_30fps.bin`), and bottom-right `GuruKulaDesam.png` watermark.
5. **100% Cloud-Autonomous *தல வரலாறு* GitHub Actions Pipeline & Local On-Demand Override (`.github/workflows/gkd-temple-series-cloud.yml`, `cron: '20 2,14 * * *'`)**:
   - **Cloud Queue Staging (`gdrive:GuruKulaDesam/Temple_Series_Cloud_Queue/`)**: All visual-ready `ep*_*` source folders (`assets/B01..B24.jpg`, `*_24beat_manifest.json`, `*_thumbnail_v2.jpg`, `*_v4_youtube_metadata.json`, `fonts/`, `GuruKulaDesam.png`), `_shared_assets/` (`me_flow_circle_badge.png`, `B47.mp3`), `gkd_4i_shorts_and_lunar_queue.json`, and `ep*/*_youtube_metadata.published.json` receipts live in `gdrive:GuruKulaDesam/Temple_Series_Cloud_Queue/`. Local duplicate crontab (`drain_temple_series_after_quota.py`) is retired so GitHub Actions owns recurring scheduled builds without requiring the local workstation to stay powered on.
   - **Portable Cloud Execution (`tools/gkd_temple_series_cloud_runner.py` + `tools/temple_series/*.py`)**: Pulls receipts & only the next `1..max_episodes` unscheduled episodes from Drive, synthesizes ElevenLabs `eleven_v4` (`0.91x`) + 4-stem studio mix (caching beat MP3s back to Drive), renders on Colab GPU via `COLAB_ADC_JSON` (`colab --auth adc`, strictly preserving pre-existing sessions), applies the `<= 3.0s` muted (`-an`) random logo crossfade (`tools/gkd_logo_intro.py`), archives Master MP4s to `gdrive:GuruKulaDesam/Episodes/EpXX_*/`, schedules onto `@guru-kula-desam` enforcing `<= 2/day` (`07:00 AM` & `07:30 PM IST`) + live YouTube title deduplication, and immediately pushes `*.published.json` + updated queue JSON back to Drive & Git (`[skip ci]`). Companion `9:16` Climax Shorts (`execute_4i_climax_shorts_colab.py`) fall back cleanly across `l4 -> t4 --high-mem -> t4` and defer gracefully (`exit 0`) whenever all 3 Colab GPU slots are occupied.


---

## 7. `@karmicgenie` English `ShishyanEN` Colorful Animated Episode & Crisp Vocal Standard (`Utility_Explainer_Studio`)

Canonical standard for all English colorful 2D storybook animated episodes of **The Karmic Genie Show** (`@karmicgenie` / `UCmixCKV4uTv3wIp634IRLXg`):

1. **Mandatory Ultra-Crisp Studio Condenser Vocal Chain (`ShishyanEN` = `Nk3ySQLp8D2ib5z5sqpT` STRICTLY on `eleven_v4`)**:
   - **STRICT `ShishyanEN`-ONLY LOCK**: Never switch or fall back to any other ElevenLabs voice (`GuruKulaDesam`, etc.). If `ShishyanEN` quota runs low, stop and alert the user rather than changing voices.
   - **ZERO Low-Mid Drone Beds**: Never mix a `110–220 Hz` sine pad/drone under `ShishyanEN`—low-mid boosts add chest warmth/mud and soften consonant articulation.
   - Synthesize via `/v1/text-to-speech/Nk3ySQLp8D2ib5z5sqpT/with-timestamps?output_format=mp3_44100_192` (`stability=0.55`, `similarity_boost=0.86`, `style=0.04`, `use_speaker_boost=True`, caching every `BXX.mp3` + `BXX_align.json` on disk).
   - Process spoken voice through the **Ultra-Crisp Studio Condenser EQ + Fast-Attack 3.5:1 Vocal Compressor** (`scripts/synthesize_shishyan_en_episode.py`):
     ```text
     highpass=f=105:poles=2,
     equalizer=f=220:t=q:w=1.2:g=-4.5,
     equalizer=f=400:t=q:w=1.4:g=-2.0,
     equalizer=f=3200:t=q:w=1.1:g=3.8,
     equalizer=f=5200:t=q:w=1.0:g=5.0,
     treble=g=4.5:f=8000,
     acompressor=threshold=-20dB:ratio=3.5:attack=4:release=65:makeup=3.4,
     alimiter=limit=0.95
     ```
   - **Guru-Kula-Desam தல வரலாறு Movie Soundscape (`cinemaMovieMode: True`)**: Use `/home/shishyan/GoogleDrive_GuruKulaDesam/Assets/tamil-daily-life/{Intro,Interlude,Background,Outro}.wav` so episodes feel like a theatrical movie rather than nonstop wall-to-wall narration:
     - `Intro.wav` (`10.5s` opening flourish before speech begins),
     - `Interlude.wav` (`7.8s` unspoken musical act bridges between major acts),
     - `Background.wav` (seamlessly looped via `acrossfade=d=2.5` with a `-5 dB` vocal-clarity pocket carved at `2.4 kHz` & `4.5 kHz`, ducked to `0.068` under speech and `0.008` during interludes),
     - `Outro.wav` (`atrim=90.0:103.5` pure instrumental sitar/guitar closing resolution, `13.5s`).
2. **Domain-Matched Imagery, Fixed Single-Region Subtitles (`anchorYPercent: 84`), & Zero-Border Sideways Overlays (`src/KarmicGenieCreatorStage.tsx`)**:
   - **Domain-Matched Visual Realism**: Business, AI, economic, and Technological Singularity episodes MUST use **photorealistic Business & World Industrial Revolution IMAX cinematography** (executive boardrooms, semiconductor fabs, automated container ports, robotic gigafactories, sovereign solar megastructures, precision AgTech — never fairy/nursery cartoons!).
   - **Fixed Single-Region Cinema Subtitles (`top: 84%`)**: Subtitles MUST stay anchored in the exact same lower-center cinema region (`anchorYPercent = 84`, non-overlapping phrase windows) throughout the entire film—never jumping between center/top/bottom!
   - **GLOBAL ZERO-BORDER & SIDEWAYS ~50%-TRANSPARENT OVERLAY RULE**: Never draw solid borders (`border: none`, zero stroke rings), and dock supplementary metaphor cards compactly to the upper-left margin (`left: 42px`, `scale(0.76)`, `rgba(10, 14, 26, 0.48)`) so the central visual scene stays 100% open.
   - Generate seamless full-bleed single-scene 16:9 illustrations via `gflow-headless image t2i --project 6903a151-2a18-4f0d-91b0-53303301d460 --aspect 16:9 --model nano-pro` (rejecting any split-panel divider seams or decorative borders during `read_file` contact-sheet QA).
   - Render on Google Colab GPU (`colab`) with Mode-B 3D gold/ivory kinetic phrases, borderless speech-reactive official `@karmicgenie` circular channel emblem (`assets/logo/official_karmic_genie_channel_logo.png`), and 40%-transparent bottom golden RTA bars.
3. **OAuth & Headless Chrome CDP Publishing, Canonical Playlist Buckets & Mandatory SEO Standard (`scripts/publish_kg_2pct.py`, `scripts/publish_karmicgenie_cdp.py`, `scripts/karmicgenie_seo.py` & `scripts/sync_karmicgenie_playlists_and_seo.py`)**:
   - Primary YouTube Data API v3 OAuth token: `/home/shishyan/GitHub/Shishyan/GuruKulaDesam/data/credentials/token_karmicgenie.json` (verified against `UCmixCKV4uTv3wIp634IRLXg`). When OAuth upload quota is capped or tokens expire, fall back to headless Chrome CDP (`http://127.0.0.1:9225`) targeting `https://studio.youtube.com/channel/UCmixCKV4uTv3wIp634IRLXg?authuser=0` using raw `DOM.setFileInputFiles` for zero-overhead `>100 MB` master MP4 attachment + verified `< 2 MB` `16:9` poster thumbnail, clicking **`Publish anyway`** if YouTube Studio's content-checks modal appears.
   - **Canonical `@karmicgenie` YouTube Playlist & Category Buckets** (auto-synced every 12h in GitHub Actions via `.github/workflows/sync-master-playlists.yml` -> `tools/sync_all_to_master_playlists.py`, and deterministically ordered via `scripts/sync_karmicgenie_playlists_and_seo.py`):
     - **`PLL9vX_C3dLxc` (`The Singularity Chronicles (2022–2100) — World Industrial Revolution & Future Timeline`, `categoryId="28"` Science & Technology)**: Complete chronological series (`World Industrial Revolution 2022–2050` `R3Uj4cLeyW4`, `Technological Singularity 2026–2100` `Su7OdsAoqHs`, all 24 Annual Episodes **`Year 2027` -> `Year 2050`**, plus companion specials `5WY5cCYrO-k` & `t6kTW4S97KE`; consolidated on Drive under `gdrive:KarmicGenie/Singularity_Chronicles_2022_2100/`).
     - **`PLTadq3TncTFE` (`The Karmic Genie Show — Purpose, Dharma & Timeless Life Wisdom`, `categoryId="27"` Education)**: All full-length Dharma, conscience, creator calling, and 7D wisdom episodes.
     - **`PLB4tSmh3p9M8` (`Karmic Genie Shorts — 60-Second Dharma, Purpose & Life Wisdom`, `categoryId="27"` Education)**: All `<= 75s` philosophical & Vedic wisdom Shorts.
     - **ASMR & Meditation Buckets**: `PLR3b7ZaAl3tk` (`ASMR Meditation & Focus` + Zero-Credit Botanical Time-Lapses), `PLWS2fI-SQXv0` (`Rain, Forest & Waterfall`), `PLQFflb-RUYC4` (`Ocean Waves`), `PLfj9WvMqgHiQ` (`432Hz Night Sky`), and `PLAj2jnmSYOus` (`60-Second Sleep & ASMR Shorts`).
   - **Mandatory `@karmicgenie` SEO, Tags, Chapters & Hashtags Standard (`scripts/karmicgenie_seo.py`)**:
     - **Strict Zero-CTA (`assert_zero_cta`) & Pioneer Gratitude**: Zero `"subscribe"`, `"bell"`, `"smash that like"`, or `"leave a comment"` anywhere in titles, descriptions, tags, or channel About profile; honor industrial pioneers without villainizing any company, leader, or worker.
     - **Above-the-Fold 2-Line Search Hook**: Every description opens with a natural, high-intent 2-sentence philosophical & search-keyword hook summarizing the core viewer question or prior-year industrial bottleneck.
     - **Playlist Cross-Links, Prev/Next Navigation + `00:00` Key Chapters**: Automatically embed the canonical Playlist URL (`PLL9vX_C3dLxc` / `PLTadq3TncTFE`), Prev/Next chronological episode links, and `>= 4` timestamped `00:00` YouTube Chapters computed directly from `manifest.json` Act breaks.
     - **Targeted & Viral Hashtags (`<= 12–13` per video, strictly `< 15` YouTube hard limit)**: Combine series/year/topic hashtags (`#Singularity #Year20XX #FutureTimeline #IndustrialRevolution #FutureOfBusiness #VedicWisdom`) with `#TheKarmicGenieShow #KarmicGenie #viral #trending`.
     - **20–27 High-Intent Studio `Tags` (`440–485 / 500` chars)**: Populate topic-extracted keywords first (exact technological breakthroughs, year predictions, Vedic/dharma anchors) followed by brand & viral discovery tags (`apply_tags_in_studio_page` / `yt.videos().update`).


---

## 8. 100% Cloud-Autonomous GitHub Actions Architecture, Daily 4-Series Spoken Videos & 31-Day Community Posts (`shishyan/GuruKulaDesam`)

1. **Canonical Community Post Series Names & Mobile-First 2-Line Above-the-Fold Teaser Standard**:
   - **Canonical Names**: **`அறிவோம், அறநெறி!`** (formerly *புராண அறநெறி*, `05:30 AM IST` daily), **`நன்றி மறவோம்!`** (`06:15 AM IST` daily deity gratitude & debt-pacification mantra), and **`இந்நாள், நன்னாள்!`** (formerly *இன்றைய ஆலய விசேஷம் / இன்றைய விசேஷம்*, `<= 2/day` @ `07:30 AM` & `05:00 PM IST` historic temple special pooja/abhishegam, route & ticket guides). On `@TamilDailyLife`, 3 daily category posts run at `06:00`, `06:15`, and `06:30 AM IST`.
   - **Mobile-First Above-the-Fold Layout (`tools/community_post_visual_cards.py`)**: Never leave blank lines or titles only above the mobile "Read more" fold. Line 1 formats `<Series> | <Subject>`, Line 2 immediately previews `<Preview> உள்ளே ->` (`build_mobile_first_header()`), and Slide 1 (`img_00_*`) stamps a high-contrast `1:1` title banner (`stamp_hero_banner_1x1()`) onto the opening artwork so both mobile and desktop viewers see the complete topic at first glance.
   - **31-Day Rolling YouTube Cloud Buffers**: `.github/workflows/aalaya-vishesham-daily-posts.yml` (`cron: '30 0,6,12,18 * * *'`) and `.github/workflows/daily-community-posts-cloud.yml` (`cron: '0 */6 * * *'`) verify cookie health via `tools/refresh_yt_community_secrets.py --check-cloud`, maintain a 31-day forward buffer in YouTube's `SCHEDULED` tab, and email SMTP alerts (`YPP_AUDIT_SMTP_*`) if browser storage state expires. Batch backfills (`thirukkural-1330-batches.yml` & `south-indian-recipes-1008-batches.yml`) also run in `--cloud-headless` mode from Drive.

2. **4-Series Daily Casual Spoken Video Cloud Pipeline & 2-Month Rolling Script Refill (`gkd-daily-series-videos-cloud.yml` & `monthly-video-scripts-refill.yml`)**:
   - **Casual, Respectful Spoken Tamil & Direct Brisk Opener**: Scripts must sound like natural, respectful storytelling (never textbook prose or read-aloud community posts), contain **zero Arabic digits (`0–9`), colons, brackets, or CTAs**, and open directly in Beat `B01` with: **`"<Series Name> தொடரில் இன்று நாம் <Title> பார்க்கலாம்."`** (no dragged greetings).
   - **Monthly 2-Month Rolling Refill (`monthly-video-scripts-refill.yml`, `cron: '15 1 1 * *'`)**: Runs `tools/refill_monthly_video_scripts.py` (62-day forward coverage across 64 historic temples, 7 weekday deities, 365 Purana morals, and daily Panchangam/12-Rasi guides) and backs up staged scripts/metadata to Google Drive (`GURUKULADESAM_RCLONE_CONF`).
   - **End-to-End 6h Cloud Render & Publish (`gkd-daily-series-videos-cloud.yml`, `cron: '15 0,6,12,18 * * *'`)**: Runs `tools/autonomous_daily_series_pipeline.py` (with automatic 14-day script self-heal guard): synthesizes ElevenLabs `ShishyanTM` (`eleven_v4`) @ `0.91x` speed + 4-stem studio mix (caching in `gdrive:GuruKulaDesam/Assets/tts_cache_eleven_v4_091x/`), selects unique `1920x1080` plates (`Sacred_16x9_Scene_Pool`), generates HarfBuzz/Raqm v2 posters, renders on **Colab GPU via `COLAB_ADC_JSON`** (`colab --auth adc`), applies the **`3.0s` muted (`-an`) random logo crossfade** (`tools/gkd_logo_intro.py`), archives to Drive, and schedules via YouTube Data API v3 (`publish_gkd_daily_series_video.py` & `publish_tdl_daily_guide_video.py`), persisting receipts to `production/daily_series_published_registry.json`.

3. **Multi-Channel Long-Lived OAuth 2.0 Auto-Router (`tools/refresh_tamildailylife_oauth_secret.py`)**:
   - **Production Clients Only (`472322435541` & `839236964216`)**: Never mint cloud tokens under GCP project `942198183044` (Testing mode expires refresh tokens every 7 days) or retired `440375337189` (`deleted_client`). Always use YouTube Data API v3 OAuth in cloud workflows rather than `studio.youtube.com` Playwright fallback, which triggers Google's `"Verify it's you"` security modal on cloud IPs.
   - **One-Command Auto-Routing Sync**: Running `python3 /home/shishyan/GitHub/GuruKulaDesam/tools/refresh_tamildailylife_oauth_secret.py --count N` opens browser consent and automatically detects the authorized YouTube Channel ID (`UCPqB1A_WzpLJec6q69BOO3Q` -> `GURU_KULA_DESAM_FLAGSHIP_OAUTH_TOKEN`, `UCDdEZ6CPCr6tIzWdDY9mzxg` -> `TAMILDAILYLIFE_OAUTH_TOKEN`, `UCcJFqC7z0f-ARNcJadKiKpQ` -> `INFLUENZIAN_OAUTH_TOKEN`, `UCmixCKV4uTv3wIp634IRLXg` -> `KARMICGENIE_OAUTH_TOKEN`, `UCGUmNzaV_OUFbsNdHJQtaNQ` -> `GURUKULADESAM2_OAUTH_TOKEN`), writes local/Drive token JSONs (`chmod 600`), and updates `gh secret set -R shishyan/GuruKulaDesam` in any selection order.

4. **Cloud <-> Local On-Demand Override Lease Lock & Zero-Duplicate Protocol (`tools/gdrive_cloud_lock.py`) & CI/Disk Hygiene**:
   - **Shared Google Drive Lease Coordinator (`acquire_drive_execution_lease`)**: Every hybrid cloud/local pipeline (`gkd-temple-series-cloud.yml`, `influenzian-cartoon-lounge-cloud.yml`, `influenzian-yepp-daily-mastery.yml`) coordinates via `<drive_root>/_execution_lease.json` on Google Drive (`rclone`).
     - Whenever a scheduled GitHub Actions run (`GITHUB_ACTIONS=true`) sees an active `mode="local-override"` lease on Drive, it yields immediately (`exit 0`) without touching Colab or YouTube.
     - Whenever you run locally on demand with `--local-override` (or `--force-override`), the workstation acquires the preemptive Drive lease, imports any newer cloud receipts/state from Drive first, checks live YouTube channel `uploads` titles (`fetch_channel_existing_titles`, including private/scheduled videos) before `videos().insert`, and flushes new receipts back to Drive immediately after each video schedules:
       ```bash
       # On-demand local Cartoon Lounge override (@influenzian)
       /home/shishyan/GuruKulaDesam_Local/.venv/bin/python /home/shishyan/GitHub/GuruKulaDesam/tools/influenzian_cartoon_lounge_cloud_scheduler.py --local-override --max-uploads 4

       # On-demand local YEPP! Mastery override (@influenzian)
       /home/shishyan/GuruKulaDesam_Local/.venv/bin/python /home/shishyan/GitHub/GuruKulaDesam/tools/influenzian_yepp_daily_publisher.py --local-override --max-per-day 2 --require-3dgs

       # On-demand local South Indian Temple Series (தல வரலாறு) override (@guru-kula-desam)
       /home/shishyan/GuruKulaDesam_Local/.venv/bin/python /home/shishyan/GuruKulaDesam_Local/drain_temple_series_after_quota.py --local-override --max-episodes 2
       ```
   - **GitHub Actions Artifact Storage & Workstation `/tmp` Hygiene**:
     - `.github/workflows/deploy.yml` restricts triggers strictly to website paths (`docs/**`, `*.html`, `assets/**`, `css/**`, `js/**`, `sw.js`) so `[skip ci]` / `tools/**` / `production/**` bot commits never rebuild `80 MB` `github-pages` tarballs, and automatically deletes temporary `github-pages` artifacts via `gh api -X DELETE` post-deploy to keep shared GitHub Actions storage near `0 MB` (well below the `500 MB` account quota).
     - All local headless Chrome CDP profile cloners (`set_gkd_endscreen_cdp.py`, etc.) exclude `"Service Worker"`, `"IndexedDB"`, and `"File System"` directories and clean temporary `/tmp` profile folders in `finally:` blocks so `/dev/sdb2` never accumulates multi-gigabyte Chrome caches.

5. **`@guru-kula-desam` 10-Series Adult Soul-Growth `9:16` Shorts Standard (`gkd-soul-growth-shorts-cloud.yml` & `tools/gkd_soul_growth_shorts_cloud_runner.py`)**:
   - **10-Series Catalog (`data/gkd_soul_growth_shorts_series/`)**: `Core 7` (`01_Amman` historical/epigraphic proof, `02_Azhwar`, `03_Thiruvilaiyadal`, `04_Nayanmar`, `05_Devi_Bhagavatam`, `06_Mahabharatam`, `07_Pathinen_Purana`) + `3 Expansion` (`08_Ramayana`, `09_Upanishad_Siddhar`, `10_Kanda_Purana`), with **Phase 2 (`16:9` Long-Form Episodes)** queued after Shorts completion.
   - **Daily Dual-Voice Paired Cadence (`1 GuruKulaDesam + 1 Lotus` / Day)**:
     - **`12:30 PM IST`**: **`GuruKulaDesam`** (`Mu63hpI1uigjGMdYVTDr`, `eleven_v4`) — Series `02, 03, 07, 09`.
     - **`08:30 PM IST`**: **`Lotus`** (`chBM3yDFjv5lOWh6yX2D`, `eleven_v4`) — Series `01, 04, 05, 06, 08, 10`.
   - **Mandatory `>= 30s` (`31.0s`) Finishing `Outro.wav` Song**: Every future Soul-Growth Short MUST play `Outro.wav` (`31.0s` unobstructed tail) after the final spoken word while staying `< 3 minutes` (`<= 178.0s`).
   - **100% Cloud-Autonomous Execution**: GitHub Actions (`cron: '25 2,8,14,20 * * *'`) renders across the **7-account Colab GPU pool (`COLAB_7ACCOUNTS_ADC_B64`)**, syncs MP4s + `production/soul_growth_shorts_registry.json` to `gdrive:GuruKulaDesam/Assets/Soul_Growth_Shorts_10_Series/Rendered_Core_21_Shorts/`, and schedules via multi-project YouTube OAuth.

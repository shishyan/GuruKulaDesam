#!/usr/bin/env python3
"""
Guru Kula Desam — Canonical Page Scaffolder & Unified Calm Shell Generator
Usage:
  python3 gkd_page_scaffold.py \
    --out /home/shishyan/GitHub/Shishyan/GuruKulaDesam/docs/new-topic.html \
    --title "புதிய தலைப்பு" \
    --subtitle "ஒரு வரிச் சுருக்க விளக்கம்." \
    --group life \
    --tabs "1. அறிமுகம்,2. முக்கியக் கருத்துகள்,3. பயிற்சி"
"""

import argparse
import os

ASSET_VERSION = "6.0"


def render_unified_nav(active_group: str = "home") -> str:
    def cls(grp: str) -> str:
        return "gkd-nav-link active" if grp == active_group else "gkd-nav-link"

    return f"""  <!-- UNIFIED SANCTUARY TOP NAVIGATION BAR -->
  <header class="gkd-site-nav no-print">
    <div class="gkd-site-nav-inner">
      <a href="index.html" class="gkd-site-brand">
        <img src="assets/images/icon-192.png" alt="குரு குல தேசம்">
        <div>
          <div class="gkd-site-brand-title">குரு குல தேசம்</div>
          <div class="gkd-site-brand-sub">வித்யா குடீரம் • இணையப் பள்ளி</div>
        </div>
      </a>

      <nav class="gkd-nav-menu" aria-label="முதன்மை வழிகாட்டல்">
        <div class="gkd-nav-item">
          <a href="index.html" class="{cls('home')}">முகப்பு</a>
        </div>

        <div class="gkd-nav-item">
          <a href="books.html" class="{cls('neris')}">4 வேத நெறிகள் &#9662;</a>
          <div class="gkd-nav-drop">
            <a href="books.html?neri=illara_neri">🏠 1. இல்லற நெறி (7 உட்பிரிவுகள்)</a>
            <a href="books.html?neri=dharma_neri">⚖️ 2. தர்ம நெறி (7 உட்பிரிவுகள்)</a>
            <a href="books.html?neri=bhakti_neri">🪔 3. பக்தி நெறி (7 உட்பிரிவுகள்)</a>
            <a href="books.html?neri=gnana_neri">☸️ 4. ஞான நெறி (7 உட்பிரிவுகள்)</a>
          </div>
        </div>

        <div class="gkd-nav-item">
          <a href="school.html" class="{cls('school')}">வகுப்புகள் &#9662;</a>
          <div class="gkd-nav-drop">
            <a href="school.html">🏛️ பள்ளி போர்டல் (தரம் 1–12)</a>
            <a href="tharam-1.html">🌱 தொடக்கப் பள்ளி (தரம் 1–4)</a>
            <a href="tharam-5.html">🌿 நடுநிலைப் பள்ளி (தரம் 5–8)</a>
            <a href="tharam-9.html">🛡️ உயர்நிலைப் பள்ளி (தரம் 9–10)</a>
            <a href="tharam-11.html">🏹 மேல்நிலைப் பள்ளி (தரம் 11–12)</a>
            <a href="higher-studies.html">🎓 உயர்கல்வி (B.A. / M.A. / Ph.D.)</a>
            <a href="syllabus.html">📋 பாடத்திட்ட வரைபடம் (Syllabus)</a>
            <a href="kalvi.html">🧭 குருகுலக் கல்வி நெறி</a>
            <a href="classes.html">⏰ தினசரி வகுப்பு முறை</a>
          </div>
        </div>

        <div class="gkd-nav-item">
          <a href="puranas.html" class="{cls('library')}">நூலகம் &#9662;</a>
          <div class="gkd-nav-drop">
            <a href="puranas.html">📚 23 புராண இதிகாசக் கதைகள்</a>
            <a href="moola-nool.html">📜 15 மூல சாத்திர நூலகம்</a>
            <a href="thirukkural.html">📖 திருக்குறள் பொதுமறை</a>
            <a href="who-we-are.html">👑 யார் நாம்? (சனாதன வம்சாவளி)</a>
          </div>
        </div>

        <div class="gkd-nav-item">
          <a href="youtube.html" class="{cls('media')}">இசை &amp; காணொளி &#9662;</a>
          <div class="gkd-nav-drop">
            <a href="youtube.html">🎬 அனைத்துக் காணொளிகள்</a>
            <a href="saiva-neri.html">🔱 சைவ நெறி &amp; திருமுறை</a>
            <a href="murugan.html">🦚 முருக நெறி &amp; திருப்புகழ்</a>
            <a href="vinayagar.html">🐘 விநாயகர் வழிபாடு</a>
            <a href="vaishnava.html">🪷 வைணவ நெறி &amp; திவ்யப் பிரபந்தம்</a>
            <a href="sakthi.html">🌺 சக்தி நெறி &amp; அம்பிகை</a>
            <a href="thala-varalaru.html">🛕 திருக்கோயில் தல வரலாறு</a>
            <a href="sanmargam.html">🔥 வள்ளலார் சுத்த சன்மார்க்கம்</a>
            <a href="vedanta-yoga.html">☸️ உபநிடத &amp; யோக தியானம்</a>
            <a href="irai-isai-virundhu.html">🎵 இறை இசை விருந்து</a>
          </div>
        </div>

        <div class="gkd-nav-item">
          <a href="grihastha.html" class="{cls('life')}">வாழ்வியல் &#9662;</a>
          <div class="gkd-nav-drop">
            <a href="grihastha.html">🏠 இல்லற தர்மம் &amp; சாசனம்</a>
            <a href="virtues.html">🌱 அகர வரிசை நற்பண்புகள்</a>
            <a href="siddha.html">🌿 சித்த மருத்துவ நல்வாழ்வு</a>
            <a href="panpaadu.html">🎉 தமிழர் பண்பாடு &amp; விழாக்கள்</a>
            <a href="sannidhis.html">🛕 ஆசிரம மகா சந்நிதிகள்</a>
            <a href="admissions.html">📋 மாணவர் சேர்க்கை</a>
            <a href="help.html">❓ உதவி வழிகாட்டி</a>
            <a href="about.html">🕉️ தத்துவ தரிசனம்</a>
          </div>
        </div>
      </nav>

      <a href="school.html" class="gkd-nav-cta">வகுப்பறை &rarr;</a>
    </div>
  </header>"""


def render_unified_footer() -> str:
    return """  <!-- UNIFIED WHISPER-QUIET 1-LINE FOOTER -->
  <footer class="gkd-site-footer no-print" id="siteFooter">
    <div class="gkd-site-footer-inner">
      <span>&copy; குரு குல தேசம் • வித்யா குடீரம் இணையப் பள்ளி, கோவைப்புதூர்</span>
      <div class="gkd-site-footer-links">
        <a href="index.html">முகப்பு</a>
        <a href="books.html">4 வேத நெறிகள்</a>
        <a href="school.html">பள்ளி போர்டல்</a>
        <a href="puranas.html">புராணக் கதைகள்</a>
        <a href="moola-nool.html">மூல நூல்கள்</a>
        <a href="syllabus.html">பாடத்திட்டம்</a>
        <a href="who-we-are.html">யார் நாம்?</a>
        <a href="admissions.html">சேர்க்கை</a>
      </div>
    </div>
  </footer>"""


def scaffold_page(title: str, subtitle: str, group: str, tabs: list[str], cta_text: str, cta_href: str) -> str:
    grp_key = "page"
    tab_buttons = "\n".join(
        f'      <button type="button" class="gkd-mode-tab{" active" if i == 0 else ""}" onclick="switchGkdModeTab(\'{grp_key}\', \'pane_{i+1}\', this)">{t.strip()}</button>'
        for i, t in enumerate(tabs)
    )
    tab_panes = "\n\n".join(
        f"""    <section id="pane_{i+1}" data-mode-group="{grp_key}" class="gkd-mode-pane{" active" if i == 0 else ""}">
      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:16px;">
        <div style="background:rgba(12,22,36,0.88); border:1px solid rgba(255,255,255,0.1); border-radius:16px; padding:20px;">
          <h3 style="color:#fde68a; font-size:1.06rem; margin:0 0 8px;">{t.strip()}</h3>
          <p style="color:#cbd5e1; font-size:0.88rem; line-height:1.6; margin:0;">இப்பகுதிக்கான சுருக்கமான, தெளிவான பாடக் கருத்துகளை இங்கு இணைக்கவும்.</p>
        </div>
      </div>
    </section>"""
        for i, t in enumerate(tabs)
    )

    return f"""<!DOCTYPE html>
<html lang="ta">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | குரு குல தேசம்</title>
  <meta name="application-name" content="குரு குல தேசம்">
  <meta property="og:site_name" content="குரு குல தேசம்">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" type="image/png" sizes="48x48" href="/assets/images/favicon-48x48.png">
  <meta name="description" content="{subtitle}">
  <link rel="stylesheet" href="assets/css/style.css?v={ASSET_VERSION}">
</head>
<body class="gkd-unified-page">
{render_unified_nav(group)}
  <main class="main-content">
    <div class="gkd-clean-header">
      <div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
      <a href="{cta_href}" class="gkd-nav-cta">{cta_text} &rarr;</a>
    </div>

    <div class="gkd-mode-tabs" role="tablist">
{tab_buttons}
    </div>

{tab_panes}
  </main>
{render_unified_footer()}
  <script src="assets/js/main.js?v={ASSET_VERSION}"></script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Scaffold a zero-clutter Guru Kula Desam page.")
    parser.add_argument("--out", required=True, help="Output HTML file path (inside docs/)")
    parser.add_argument("--title", required=True, help="Page H1 & title prefix in Tamil")
    parser.add_argument("--subtitle", required=True, help="Concise 1-line page purpose")
    parser.add_argument("--group", default="life", choices=["home", "neris", "school", "library", "media", "life"])
    parser.add_argument("--tabs", default="1. அறிமுகம்,2. விரிவான விவரம்,3. பயிற்சி", help="Comma-separated tab labels")
    parser.add_argument("--cta-text", default="பள்ளி போர்டல்")
    parser.add_argument("--cta-href", default="school.html")
    args = parser.parse_args()

    tabs = [t for t in args.tabs.split(",") if t.strip()]
    html = scaffold_page(args.title, args.subtitle, args.group, tabs, args.cta_text, args.cta_href)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[OK] Scaffolded {args.out} ({len(tabs)} progressive tabs)")


if __name__ == "__main__":
    main()

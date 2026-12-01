/**
 * assets/js/vedic-explorer.js
 * Interactive Explorer for:
 * 1. Cosmological 7 Planes -> 4 Embodied Earthly Neris (சப்த பூமி -> சதுர்நெறி)
 * 2. 4 x 7 = 28 Vedic & Tamil Sub-Categories + 112 Leaf Topics ("sub-more") covering the entirety of the Vedas
 * 3. Child Developmental Age-Growth Progression (Ages 4-18 in 5 stages) mapped across all 4 Neris
 */
(function () {
  'use strict';

  let activeTreeNeri = 'illara_neri';
  let activeAgeId = '4-6';

  function getSubCountsFromCatalog() {
    const counts = {};
    const cat = window.GKD_SITE_CATALOG || {};
    Object.values(cat).forEach(arr => {
      if (Array.isArray(arr)) {
        arr.forEach(it => {
          if (it.sub_neri) counts[it.sub_neri] = (counts[it.sub_neri] || 0) + 1;
        });
      }
    });
    return counts;
  }

  function renderVedic28Explorer() {
    const root = document.getElementById('gkdVedic28Explorer');
    const tax = window.GKD_VEDIC_TAXONOMY;
    if (!root || !tax) return;

    const subCounts = getSubCountsFromCatalog();
    const activeNeriObj = tax.neris.find(n => n.id === activeTreeNeri) || tax.neris[0];
    const activeAgeObj = tax.age_bands.find(a => a.id === activeAgeId) || tax.age_bands[0];

    // 1. 7 Cosmic Realms -> 4 Earthly + 3 Trans-Earthly Strip
    const planesHtml = tax.cosmology_7_to_4.seven_planes.map(p => {
      const isEarthly = p.domain === 'earthly';
      return `
        <div class="gkd-plane-chip ${isEarthly ? 'earthly' : 'trans'}" ${isEarthly ? `onclick="window.selectGkdTreeNeri('${p.neri_id}')"` : ''}>
          <div class="gkd-plane-top">
            <span class="gkd-plane-num">நிலை ${p.num}</span>
            <span class="gkd-plane-tag">${isEarthly ? '🌍 பூவுலக நெறி' : '✨ அதீத வெளி'}</span>
          </div>
          <div class="gkd-plane-title">${p.neri_ta}</div>
          <div class="gkd-plane-loka">${p.loka_ta}</div>
        </div>
      `;
    }).join('');

    // 2. 4 Primary Neri Tabs
    const neriTabsHtml = tax.neris.map(n => {
      const isActive = n.id === activeNeriObj.id;
      return `
        <button type="button"
                class="gkd-neri-tab ${isActive ? 'active' : ''}"
                style="--neri-accent: ${n.color};"
                onclick="window.selectGkdTreeNeri('${n.id}')">
          <span class="gkd-neri-tab-icon">${n.icon}</span>
          <span class="gkd-neri-tab-text">
            <strong>${n.num}. ${n.title_ta}</strong>
            <small>7 வேத உட்பிரிவுகள்</small>
          </span>
        </button>
      `;
    }).join('');

    // 3. 7 Sub-Categories Grid for Active Neri (with expandable/visible sub-more leaf topics)
    const subCardsHtml = activeNeriObj.sub_categories.map(sc => {
      const vCount = subCounts[sc.code] || 0;
      const ageBadges = (sc.ages || []).map(a => `<a href="youtube.html?sub=${encodeURIComponent(sc.code)}&age=${encodeURIComponent(a)}#allChannelVideosSection" class="gkd-sub-age-pill">${a} வயது</a>`).join('');
      const leavesHtml = (sc.sub_more || []).map(lf => `<li>${lf}</li>`).join('');
      return `
        <article class="gkd-sub28-card" style="--neri-accent: ${activeNeriObj.color};">
          <div>
            <div class="gkd-sub28-head">
              <span class="gkd-sub28-code">${sc.code}</span>
              <a href="youtube.html?neri=${activeNeriObj.id}&sub=${encodeURIComponent(sc.code)}#allChannelVideosSection" class="gkd-sub28-vlink">
                🎬 ${vCount} காணொளிகள் &rarr;
              </a>
            </div>
            <h4 class="gkd-sub28-title">${sc.title_ta}</h4>
            <div class="gkd-sub28-veda">📜 ${sc.veda_mapping_ta}</div>
            <ul class="gkd-sub28-leaves">
              ${leavesHtml}
            </ul>
          </div>
          <div class="gkd-sub28-foot">
            <span class="gkd-sub28-agelbl">வயதுப் பொருத்தம்:</span>
            <div class="gkd-sub28-ages">${ageBadges}</div>
          </div>
        </article>
      `;
    }).join('');

    // 4. Ages 4-18 Developmental Tabs & 4-Neri Matrix
    const ageTabsHtml = tax.age_bands.map(ab => {
      const isAct = ab.id === activeAgeObj.id;
      return `
        <button type="button"
                class="gkd-age-tab ${isAct ? 'active' : ''}"
                style="--age-accent: ${ab.color};"
                onclick="window.selectGkdAgeBand('${ab.id}')">
          <strong>${ab.badge_ta}</strong>
          <small>${ab.grades_ta}</small>
        </button>
      `;
    }).join('');

    const ageQuadrantsHtml = tax.neris.map(n => {
      const topicText = activeAgeObj.focus_by_neri[n.id] || '';
      return `
        <div class="gkd-age-quad" style="--neri-accent: ${n.color};">
          <div class="gkd-age-quad-head">
            <span>${n.icon} ${n.title_ta}</span>
            <a href="youtube.html?neri=${n.id}&age=${activeAgeObj.id}#allChannelVideosSection">காணொளிகள் &rarr;</a>
          </div>
          <p class="gkd-age-quad-body">${topicText}</p>
        </div>
      `;
    }).join('');

    const ageLinksHtml = (activeAgeObj.recommended_links || []).map(lk => `
      <a href="${lk.href}" class="gkd-age-launch-btn">${lk.label} &rarr;</a>
    `).join('');

    root.innerHTML = `
      <!-- PART A: 7 COSMIC PLANES -> 4 EARTHLY NERIS -->
      <div class="gkd-cosmo-box">
        <div class="gkd-cosmo-header">
          <div>
            <span class="gkd-eyebrow-pill">🌌 சப்த ஞான பூமிகள் (7) &rarr; பூவுலக சதுர்நெறி (4)</span>
            <h3 class="gkd-explorer-h3">${tax.cosmology_7_to_4.headline_ta}</h3>
          </div>
          <a href="moola-nool.html" class="gkd-sec-ActionLink">26 மூல நூல்கள் &rarr;</a>
        </div>
        <p class="gkd-cosmo-lead">${tax.cosmology_7_to_4.summary_ta}</p>
        <div class="gkd-planes-7-grid">
          ${planesHtml}
        </div>
      </div>

      <!-- PART B: 4 NERIS x 7 SUB-CATEGORIES = 28 VEDIC & TAMIL BRANCHES -->
      <div class="gkd-tree-box" id="vedic28TreeBranches">
        <div class="gkd-cosmo-header">
          <div>
            <span class="gkd-eyebrow-pill">🌳 4 &times; 7 = 28 வேத-ஆகம-தமிழ் உட்பிரிவுகள் &amp; 112 நுண்கலைத் தலைப்புகள்</span>
            <h3 class="gkd-explorer-h3">முழு வேத மரபையும் உள்ளடக்கிய 28 உட்பிரிவுக் களஞ்சியம்</h3>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a href="puranas.html" class="gkd-sec-ActionLink">24 புராண நூல்கள் &rarr;</a>
            <a href="youtube.html?neri=${activeNeriObj.id}#allChannelVideosSection" class="gkd-sec-ActionLink">${activeNeriObj.title_ta} காணொளிகள் &rarr;</a>
          </div>
        </div>

        <div class="gkd-neri-tabs-row">
          ${neriTabsHtml}
        </div>

        <div class="gkd-active-neri-banner" style="--neri-accent: ${activeNeriObj.color};">
          <div>
            <div class="gkd-active-neri-title">${activeNeriObj.icon} ${activeNeriObj.num}. ${activeNeriObj.title_ta} — 7 வேத உட்பிரிவுகள்</div>
            <div class="gkd-active-neri-anchor"><strong>வேத-தமிழ் அடித்தளம்:</strong> ${activeNeriObj.vedic_anchor_ta}</div>
            <p class="gkd-active-neri-desc">${activeNeriObj.summary_ta}</p>
          </div>
        </div>

        <div class="gkd-sub28-grid">
          ${subCardsHtml}
        </div>
      </div>

      <!-- PART C: AGES 4-18 DEVELOPMENTAL CHILD GROWTH MATRIX -->
      <div class="gkd-age-matrix-box" id="ages4to18GrowthMatrix">
        <div class="gkd-cosmo-header">
          <div>
            <span class="gkd-eyebrow-pill" style="color:#5eead4; border-color:rgba(45,212,191,0.4); background:rgba(45,212,191,0.12);">🌱 4 முதல் 18 வயது வரை • குழந்தை வளர்ச்சிப் பாடத்திட்டம் (Ages 4–18 Growth Matrix)</span>
            <h3 class="gkd-explorer-h3">வயதுக்கேற்ற 4-நெறி வளர்ச்சித் தலைப்புகள் (மழலை முதல் மேல்நிலை வரை)</h3>
          </div>
          <a href="books.html" class="gkd-sec-ActionLink">7 பாடநூல்கள் வாசிக்க &rarr;</a>
        </div>

        <div class="gkd-age-tabs-row">
          ${ageTabsHtml}
        </div>

        <div class="gkd-age-stage-panel" style="--age-accent: ${activeAgeObj.color};">
          <div class="gkd-age-stage-top">
            <div>
              <span class="gkd-age-stage-badge" style="color:${activeAgeObj.color};">${activeAgeObj.badge_ta} • ${activeAgeObj.grades_ta}</span>
              <h4 class="gkd-age-stage-title">${activeAgeObj.stage_ta}</h4>
              <p class="gkd-age-stage-psych">🧠 <strong>வளர்ச்சி உளவியல்:</strong> ${activeAgeObj.psychology_ta}</p>
            </div>
          </div>

          <div class="gkd-age-quad-grid">
            ${ageQuadrantsHtml}
          </div>

          <div class="gkd-age-links-row">
            ${ageLinksHtml}
          </div>
        </div>
      </div>
    `;
  }

  window.selectGkdTreeNeri = function (neriId) {
    activeTreeNeri = neriId;
    renderVedic28Explorer();
  };

  window.selectGkdAgeBand = function (ageId) {
    activeAgeId = ageId;
    renderVedic28Explorer();
  };

  document.addEventListener('DOMContentLoaded', renderVedic28Explorer);
})();

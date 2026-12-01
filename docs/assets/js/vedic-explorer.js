/**
 * assets/js/vedic-explorer.js
 * Interactive Explorer for:
 * 1. Cosmological 7 Planes -> 4 Embodied Earthly Neris (சப்த பூமி -> சதுர்நெறி)
 * 2. 4 x 7 = 28 Vedic & Tamil Sub-Categories + 112 Leaf Topics ("sub-more") covering the entirety of the Vedas
 * 3. Child Developmental Age-Growth Progression (Ages 4-18 in 5 stages) mapped across all 4 Neris
 */
(function () {
  'use strict';

  let activeExplorerMode = 'branches'; // 'branches' | 'ages' | 'cosmology'
  let activeTreeNeri = 'illara_neri';
  let activeAgeId = '6-9';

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

    // 3. 7 Sub-Categories Grid for Active Neri (progressive reveal <details> for leaf topics)
    const subCardsHtml = activeNeriObj.sub_categories.map((sc, sIdx) => {
      const vCount = subCounts[sc.code] || 0;
      const ageBadges = (sc.ages || []).map(a => `<a href="youtube.html?sub=${encodeURIComponent(sc.code)}&age=${encodeURIComponent(a)}#allChannelVideosSection" class="gkd-sub-age-pill">${a} வயது</a>`).join('');
      const leavesHtml = (sc.sub_more || []).map(lf => `<li>${lf}</li>`).join('');
      return `
        <article class="gkd-sub28-card" style="--neri-accent: ${activeNeriObj.color}; padding:14px 16px !important;">
          <div>
            <div class="gkd-sub28-head">
              <span class="gkd-sub28-code">${sc.code}</span>
              <div style="display:flex; gap:8px; align-items:center;">
                <a href="tharam-1.html?neri=${activeNeriObj.id}&sub=${sIdx + 1}" class="gkd-sub28-vlink" style="color:#5eead4 !important;">📖 பாடம்</a>
                <a href="youtube.html?neri=${activeNeriObj.id}&sub=${encodeURIComponent(sc.code)}#allChannelVideosSection" class="gkd-sub28-vlink">
                  🎬 ${vCount} &rarr;
                </a>
              </div>
            </div>
            <h4 class="gkd-sub28-title" style="font-size:1rem !important; margin:6px 0 4px !important;">${sc.title_ta}</h4>
            <div class="gkd-sub28-veda" style="margin-bottom:6px !important;">📜 ${sc.veda_mapping_ta}</div>
            <details style="margin-top:6px;">
              <summary style="cursor:pointer; font-size:0.78rem; font-weight:700; color:#fde68a; list-style:none;">▸ உட்பிரிவுத் தலைப்புகள் காண்க (${(sc.sub_more || []).length})</summary>
              <ul class="gkd-sub28-leaves" style="margin-top:6px !important;">
                ${leavesHtml}
              </ul>
            </details>
          </div>
          <div class="gkd-sub28-foot" style="margin-top:8px !important; padding-top:8px !important;">
            <span class="gkd-sub28-agelbl">வயது:</span>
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

    const modeTabsHtml = `
      <div class="gkd-explorer-mode-bar" style="display:flex; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
        <button type="button" onclick="window.selectGkdExplorerMode('branches')" style="padding:9px 16px !important; border-radius:12px !important; font-weight:800; font-size:0.86rem; cursor:pointer; background:${activeExplorerMode === 'branches' ? 'linear-gradient(135deg, rgba(212,175,55,0.28), rgba(15,23,42,0.95))' : 'rgba(15,23,42,0.82)'} !important; border:1px solid ${activeExplorerMode === 'branches' ? '#ffd700' : 'rgba(255,255,255,0.14)'} !important; color:${activeExplorerMode === 'branches' ? '#ffd700' : '#cbd5e1'} !important;">
          🌳 1. 4 நெறிகள் &times; 7 வேத உட்பிரிவுகள் (28)
        </button>
        <button type="button" onclick="window.selectGkdExplorerMode('ages')" style="padding:9px 16px !important; border-radius:12px !important; font-weight:800; font-size:0.86rem; cursor:pointer; background:${activeExplorerMode === 'ages' ? 'linear-gradient(135deg, rgba(45,212,191,0.28), rgba(15,23,42,0.95))' : 'rgba(15,23,42,0.82)'} !important; border:1px solid ${activeExplorerMode === 'ages' ? '#2dd4bf' : 'rgba(255,255,255,0.14)'} !important; color:${activeExplorerMode === 'ages' ? '#5eead4' : '#cbd5e1'} !important;">
          🌱 2. 4–18 வயது வளர்ச்சிப் பாதை
        </button>
        <button type="button" onclick="window.selectGkdExplorerMode('cosmology')" style="padding:9px 16px !important; border-radius:12px !important; font-weight:800; font-size:0.86rem; cursor:pointer; background:${activeExplorerMode === 'cosmology' ? 'linear-gradient(135deg, rgba(192,132,252,0.28), rgba(15,23,42,0.95))' : 'rgba(15,23,42,0.82)'} !important; border:1px solid ${activeExplorerMode === 'cosmology' ? '#c084fc' : 'rgba(255,255,255,0.14)'} !important; color:${activeExplorerMode === 'cosmology' ? '#e9d5ff' : '#cbd5e1'} !important;">
          🌌 3. சப்த பூமி (7 &rarr; 4) தத்துவம்
        </button>
      </div>
    `;

    let activePanelHtml = '';
    if (activeExplorerMode === 'cosmology') {
      activePanelHtml = `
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
      `;
    } else if (activeExplorerMode === 'ages') {
      activePanelHtml = `
        <div class="gkd-age-matrix-box" id="ages4to18GrowthMatrix">
          <div class="gkd-cosmo-header">
            <div>
              <span class="gkd-eyebrow-pill" style="color:#5eead4; border-color:rgba(45,212,191,0.4); background:rgba(45,212,191,0.12);">🌱 4 முதல் 18 வயது வரை • குழந்தை வளர்ச்சிப் பாடத்திட்டம்</span>
              <h3 class="gkd-explorer-h3">வயதுக்கேற்ற 4-நெறி வளர்ச்சித் தலைப்புகள் (மழலை முதல் மேல்நிலை வரை)</h3>
            </div>
            <a href="books.html" class="gkd-sec-ActionLink">4 நெறிப் பாடங்கள் &rarr;</a>
          </div>
          <div class="gkd-age-tabs-row">${ageTabsHtml}</div>
          <div class="gkd-age-stage-panel" style="--age-accent: ${activeAgeObj.color};">
            <div class="gkd-age-stage-top">
              <div>
                <span class="gkd-age-stage-badge" style="color:${activeAgeObj.color};">${activeAgeObj.badge_ta} • ${activeAgeObj.grades_ta}</span>
                <h4 class="gkd-age-stage-title">${activeAgeObj.stage_ta}</h4>
                <p class="gkd-age-stage-psych">🧠 <strong>வளர்ச்சி உளவியல்:</strong> ${activeAgeObj.psychology_ta}</p>
              </div>
            </div>
            <div class="gkd-age-quad-grid">${ageQuadrantsHtml}</div>
            <div class="gkd-age-links-row">${ageLinksHtml}</div>
          </div>
        </div>
      `;
    } else {
      activePanelHtml = `
        <div class="gkd-tree-box" id="vedic28TreeBranches">
          <div class="gkd-cosmo-header">
            <div>
              <span class="gkd-eyebrow-pill">🌳 4 &times; 7 = 28 வேத உட்பிரிவுகள்</span>
              <h3 class="gkd-explorer-h3">${activeNeriObj.icon} ${activeNeriObj.num}. ${activeNeriObj.title_ta} — 7 உட்பிரிவுகள்</h3>
            </div>
            <div style="display:flex; gap:12px; flex-wrap:wrap;">
              <a href="puranas.html?neri=${activeNeriObj.id}" class="gkd-sec-ActionLink">புராணக் கதைகள் &rarr;</a>
              <a href="youtube.html?neri=${activeNeriObj.id}#allChannelVideosSection" class="gkd-sec-ActionLink">${activeNeriObj.title_ta} காணொளிகள் &rarr;</a>
            </div>
          </div>
          <div class="gkd-neri-tabs-row">${neriTabsHtml}</div>
          <div class="gkd-sub28-grid">${subCardsHtml}</div>
        </div>
      `;
    }

    root.innerHTML = modeTabsHtml + activePanelHtml;
  }

  window.selectGkdExplorerMode = function (mode) {
    activeExplorerMode = mode || 'branches';
    renderVedic28Explorer();
  };

  window.selectGkdTreeNeri = function (neriId) {
    activeTreeNeri = neriId;
    activeExplorerMode = 'branches';
    renderVedic28Explorer();
  };

  window.selectGkdAgeBand = function (ageId) {
    activeAgeId = ageId;
    activeExplorerMode = 'ages';
    renderVedic28Explorer();
  };

  document.addEventListener('DOMContentLoaded', renderVedic28Explorer);
})();

/**
 * Gurukula Desam - 4 Vedic Categories x 7 Sub-Categories Digital Course Reader
 * Supports Grades 1-12, 4 Earthly Neris (Illara, Dharma, Bhakti, Gnana),
 * 7 Vedic Sub-Categories per Neri, sub-lessons, and 5-Step Folded Lesson Sub-Pages (<= 3 scrolls!)
 */

let currentGrade = 1;
let currentBook = 'illara_neri';
let currentChapter = 1; // 1..7 Vedic Sub-Category within the active Neri
let currentSubLesson = 1; // 1..N lesson within the active Sub-Category
let currentLessonPart = 1; // 1..5 folded navigable lesson sub-page
let currentStoryPage = 1; // inline story pagination for long stories
let loadedBookData = {};

const FOUR_NERIS_CATALOG = {
  illara_neri: {
    id: 'illara_neri',
    name: 'இல்லற நெறி',
    emoji: '🏠',
    en: 'குடும்ப அன்பு, விருந்தோம்பல் & 3 Ds செயல்',
    color: '#38bdf8',
    desc: 'மழலை வளர்ப்பு, தாய்-தந்தை-குரு வழிபாடு, இன்சொல், விருந்தோம்பல் & அன்றாட 3 Ds இல்லற தர்மம்'
  },
  dharma_neri: {
    id: 'dharma_neri',
    name: 'தர்ம நெறி',
    emoji: '⚖️',
    en: 'வாய்மை, ஒழுக்கம், ஜீவகாருண்யம் & கடமை',
    color: '#34d399',
    desc: 'வாய்மை, நேர்மை, உயிரிரக்கம், கல்வி, விடாமுயற்சி, ஈகை & பகவத் கீதை கர்ம யோகம்'
  },
  bhakti_neri: {
    id: 'bhakti_neri',
    name: 'பக்தி நெறி',
    emoji: '🪔',
    en: 'திருமுறை, திருப்புகழ், புராணம் & ஆலயம்',
    color: '#fbbf24',
    desc: 'கணபதி, பன்னிரு திருமுறை, திருப்புகழ், பெருமாள், சக்தி, நாயன்மார் புராணம் & திருக்கோயில் தல வரலாறு'
  },
  gnana_neri: {
    id: 'gnana_neri',
    name: 'ஞான நெறி',
    emoji: '☸️',
    en: 'மந்திரம், தியானம், உபநிடதம் & அறிவியல்',
    color: '#c084fc',
    desc: 'பிரணவ நாதம், தியான யோகம், உபநிடதம், சைவ சித்தாந்தம், வள்ளலார் சன்மார்க்கம் & நவீன விஞ்ஞானம்'
  }
};

// Backward-compatible legacy book mapping -> 4 Categories
const LEGACY_BOOK_TO_NERI = {
  narcheyal: 'illara_neri',
  narchol: 'illara_neri',
  nanneri: 'dharma_neri',
  nallaram: 'dharma_neri',
  nalvazhi: 'dharma_neri',
  narpanbu: 'dharma_neri',
  narthunai: 'bhakti_neri',
  narchinthanai: 'gnana_neri'
};

const ALL_BOOKS_CATALOG = Object.assign({}, FOUR_NERIS_CATALOG);

function normalizeBookKey(key) {
  if (!key) return '';
  if (FOUR_NERIS_CATALOG[key]) return key;
  if (LEGACY_BOOK_TO_NERI[key]) return LEGACY_BOOK_TO_NERI[key];
  return 'illara_neri';
}

const GRADE_ICONS = {
  1: '🌱', 2: '🌿', 3: '⭐', 4: '🌊',
  5: '🪔', 6: '🏹', 7: '⚡', 8: '🏛️',
  9: '⚖️', 10: '📜', 11: '☸️', 12: '🪷'
};

function getBooksMetadataForGrade(grade) {
  const orderedIds = ['illara_neri', 'dharma_neri', 'bhakti_neri', 'gnana_neri'];
  return orderedIds.map(id => Object.assign({}, FOUR_NERIS_CATALOG[id]));
}

const BOOKS_METADATA = [
  FOUR_NERIS_CATALOG.illara_neri,
  FOUR_NERIS_CATALOG.dharma_neri,
  FOUR_NERIS_CATALOG.bhakti_neri,
  FOUR_NERIS_CATALOG.gnana_neri
];

async function initBookReader() {
  const urlParams = new URLSearchParams(window.location.search);
  const gradeParam = parseInt(urlParams.get('grade'));
  const rawBookParam = urlParams.get('neri') || urlParams.get('book');
  const chapterParam = parseInt(urlParams.get('sub') || urlParams.get('chapter'));
  const lessonParam = parseInt(urlParams.get('lesson'));
  const partParam = parseInt(urlParams.get('part'));

  if (typeof window.DEFAULT_GRADE === 'number' && window.DEFAULT_GRADE >= 1 && window.DEFAULT_GRADE <= 12) {
    currentGrade = window.DEFAULT_GRADE;
  } else {
    const pathMatch = (window.location.pathname || '').match(/tharam-(\d+)\.html/i);
    if (pathMatch) {
      const pGrade = parseInt(pathMatch[1], 10);
      if (pGrade >= 1 && pGrade <= 12) currentGrade = pGrade;
    } else if (window.GkdSchoolProfile && typeof window.GkdSchoolProfile.getProfile === 'function') {
      const prof = window.GkdSchoolProfile.getProfile();
      if (typeof prof.enrolledGrade === 'number' && prof.enrolledGrade >= 1 && prof.enrolledGrade <= 12) {
        currentGrade = prof.enrolledGrade;
      }
    }
  }
  if (gradeParam >= 1 && gradeParam <= 12) currentGrade = gradeParam;
  const jumpSel = document.getElementById('cleanGradeJump');
  if (jumpSel) jumpSel.value = String(currentGrade);

  syncGradeTheme(currentGrade);

  currentBook = rawBookParam ? normalizeBookKey(rawBookParam) : 'illara_neri';
  if (chapterParam >= 1 && chapterParam <= 7) currentChapter = chapterParam;
  if (lessonParam >= 1 && lessonParam <= 5) currentSubLesson = lessonParam;
  if (partParam >= 1 && partParam <= 5) currentLessonPart = partParam;

  renderGradePills();
  renderBookShelfTabs();
  await loadGradeBookData(currentGrade);
  renderBookShelfTabs();
  initClassroomApp(currentGrade);
}

function syncGradeTheme(grade) {
  if (document.body) {
    document.body.setAttribute('data-grade', grade);
  }
  const gradePills = document.querySelectorAll('.zen-grade-pill');
  gradePills.forEach(p => {
    p.innerHTML = `${GRADE_ICONS[grade] || '📖'} தரம் ${grade}`;
  });
  const actionsWrap = document.querySelector('.zen-grade-actions');
  if (actionsWrap && !document.getElementById('zenQuickGradeSelect')) {
    const sel = document.createElement('select');
    sel.id = 'zenQuickGradeSelect';
    sel.setAttribute('aria-label', 'வகுப்பு மாற்றுக');
    sel.style.cssText = 'background:rgba(15,23,42,0.85); color:#f8fafc; border:1px solid rgba(212,175,55,0.45); border-radius:10px; padding:5px 10px; font-size:0.82rem; font-weight:700; font-family:inherit; cursor:pointer;';
    let opts = '';
    for (let g = 1; g <= 12; g++) {
      opts += `<option value="tharam-${g}.html" ${g === grade ? 'selected' : ''}>${GRADE_ICONS[g] || '📖'} தரம் ${g} வகுப்பு</option>`;
    }
    opts += `<option value="higher-studies.html">🎓 உயர்கல்வி (18+)</option>`;
    sel.innerHTML = opts;
    sel.onchange = function() { if (this.value) window.location.href = this.value; };
    actionsWrap.insertBefore(sel, actionsWrap.firstChild);
  }
  // Inject Original Sheets button in header actions on Grade 1 & 2 so Category bar stays strictly 4 items!
  if ((grade === 1 || grade === 2) && actionsWrap && !document.getElementById('zenOrigSheetsBtn')) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.id = 'zenOrigSheetsBtn';
    btn.className = 'zen-info-btn';
    btn.style.cssText = 'color:#5eead4; border-color:rgba(45,212,191,0.4); cursor:pointer;';
    btn.innerHTML = `🖼️ மூல ஏடுகள் (${grade === 1 ? 60 : 64})`;
    btn.onclick = function() { window.openAuthorSheetModal(grade, 1); };
    actionsWrap.insertBefore(btn, actionsWrap.firstChild);
  }
}

function renderGradePills() {
  const container = document.getElementById('gradeSelectorPills');
  if (!container) return;
  if (typeof window.DEFAULT_GRADE === 'number') {
    container.style.display = 'none';
    const parentHeading = container.previousElementSibling;
    if (parentHeading && parentHeading.innerText.includes('வகுப்பைத் தேர்வு செய்க')) {
      parentHeading.style.display = 'none';
    }
    return;
  }
  let html = '';
  for (let g = 1; g <= 12; g++) {
    const activeClass = (g === currentGrade) ? 'active' : '';
    html += `<button type="button" class="book-grade-btn ${activeClass}" onclick="switchGrade(${g})">${GRADE_ICONS[g] || ''} தரம் ${g}</button>`;
  }
  container.innerHTML = html;
}

async function switchGrade(grade) {
  currentGrade = grade;
  currentChapter = 1;
  currentSubLesson = 1;
  currentLessonPart = 1;
  currentStoryPage = 1;
  syncGradeTheme(grade);
  renderGradePills();
  renderBookShelfTabs();
  updateUrlParams();
  await loadGradeBookData(grade);
  renderBookShelfTabs();
  initClassroomApp(grade);
  if (typeof updateClassroomStats === 'function') updateClassroomStats();
}

function renderBookShelfTabs() {
  const container = document.getElementById('booksShelfTabs');
  if (!container) return;
  const activeMeta = getBooksMetadataForGrade(currentGrade);
  container.style.display = 'block';

  let html = '<div class="zen-book-shelf-row gkd-4neri-tabs-bar" style="display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:10px; width:100%;">';
  activeMeta.forEach((cat, idx) => {
    const activeClass = (cat.id === currentBook) ? 'active' : '';
    html += `
      <button type="button" class="zen-book-tab ${activeClass}" onclick="switchBook('${cat.id}')" style="--neri-col:${cat.color}; justify-content:center; padding:10px 12px !important;" title="${cat.name} — ${cat.desc}">
        <span>${cat.emoji}</span>
        <span>${idx + 1}. ${cat.name}</span>
      </button>
    `;
  });
  html += '</div>';
  container.innerHTML = html;
}

async function loadGradeBookData(grade) {
  const readerArea = document.getElementById('activeChapterReadingArea');
  if (readerArea) {
    readerArea.innerHTML = `<div style="text-align:center; padding:40px; color:var(--gold);"><span class="spinner"></span> பாடத்திட்டத் தரவுகள் ஏற்றப்படுகின்றன...</div>`;
  }

  try {
    const resp = await fetch(`data/books/grade_${grade}.json`);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    loadedBookData = await resp.json();
    renderCurrentBook();
  } catch (err) {
    console.warn(`Could not load data/books/grade_${grade}.json:`, err);
    renderFallbackBook();
  }
}

function switchBook(bookId) {
  if (window.speechSynthesis && window.speechSynthesis.speaking) window.speechSynthesis.cancel();
  currentBook = normalizeBookKey(bookId);
  currentChapter = 1;
  currentSubLesson = 1;
  currentLessonPart = 1;
  currentStoryPage = 1;
  renderBookShelfTabs();
  updateUrlParams();
  renderCurrentBook();
  if (typeof updateClassroomStats === 'function') updateClassroomStats();
}

function switchChapter(chapNum) {
  if (window.speechSynthesis && window.speechSynthesis.speaking) window.speechSynthesis.cancel();
  currentChapter = chapNum;
  currentSubLesson = 1;
  currentLessonPart = 1;
  currentStoryPage = 1;
  updateUrlParams();
  renderCurrentBook();
}

window.switchSubLesson = function(lessonIdx) {
  if (window.speechSynthesis && window.speechSynthesis.speaking) window.speechSynthesis.cancel();
  currentSubLesson = lessonIdx;
  currentLessonPart = 1;
  currentStoryPage = 1;
  updateUrlParams();
  renderCurrentBook();
};

window.switchLessonPart = function(partNum) {
  if (window.speechSynthesis && window.speechSynthesis.speaking) window.speechSynthesis.cancel();
  currentLessonPart = Math.max(1, Math.min(5, partNum));
  updateUrlParams();
  renderCurrentChapterContent();
  const topEl = document.getElementById('lessonSubPageTopBar') || document.getElementById('activeChapterReadingArea');
  if (topEl) topEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
};

window.switchInlineStoryPage = function(pgNum) {
  currentStoryPage = pgNum;
  renderCurrentChapterContent();
};

function updateUrlParams() {
  const newUrl = `${window.location.pathname}?grade=${currentGrade}&neri=${currentBook}&sub=${currentChapter}&lesson=${currentSubLesson}&part=${currentLessonPart}`;
  window.history.replaceState({}, '', newUrl);
}

function getCategoryObjectFromLoaded(neriId) {
  const norm = normalizeBookKey(neriId);
  if (loadedBookData?.categories?.[norm]) {
    return loadedBookData.categories[norm];
  }
  return null;
}

function renderCurrentBook() {
  const catObj = getCategoryObjectFromLoaded(currentBook);
  if (!catObj) {
    renderFallbackBook();
    return;
  }

  const titleEl = document.getElementById('readerBookTitle');
  const subEl = document.getElementById('readerBookSubtitle');
  const badgeEl = document.getElementById('readerBookBadge');
  const litEl = document.getElementById('readerLiteratureBase');
  const zenPill = document.getElementById('zenBookPill');

  const subs = catObj.sub_categories || [];
  const activeSub = subs.find(s => s.subNumber === currentChapter) || subs[0];

  if (zenPill) zenPill.innerText = catObj.title;
  if (titleEl) titleEl.innerText = `${catObj.icon || '✦'} ${catObj.title}`;
  if (subEl) subEl.innerText = catObj.tagline || catObj.englishTitle;
  if (badgeEl) {
    const agePart = loadedBookData.age_band ? ` • 🌱 ${loadedBookData.age_band} வயது` : '';
    badgeEl.innerText = `தரம் ${currentGrade} • ✦ ${catObj.title} (${activeSub ? activeSub.code + ' ' + activeSub.title : ''})${agePart}`;
  }
  if (litEl) {
    litEl.innerText = `வேத மூலம்: ${catObj.vedicRoot || ''} • இலக்கிய அடித்தளம்: ${loadedBookData.literatureBase || ''}`;
  }

  // Render the 7 Vedic Sub-Category Tabs (1.1 .. 1.7) + Sub-Lesson Pills if >1 lesson
  const tabsContainer = document.getElementById('readerChapterTabs');
  if (tabsContainer && subs.length > 0) {
    let tabsHtml = '';
    subs.forEach((sc, idx) => {
      const num = sc.subNumber || (idx + 1);
      const isActive = (num === currentChapter);
      const activeClass = isActive ? 'active' : '';
      tabsHtml += `
        <button type="button" class="zen-chap-btn ${activeClass}" onclick="switchChapter(${num})" title="${sc.code} ${sc.title}">
          <span class="chap-num-circle">${sc.code}</span>
          ${isActive ? `<span class="zen-chap-title">${sc.title}</span>` : ''}
        </button>
      `;
    });

    let subLessonsHtml = '';
    if (activeSub && activeSub.lessons && activeSub.lessons.length > 1) {
      if (currentSubLesson > activeSub.lessons.length) currentSubLesson = 1;
      const pills = activeSub.lessons.map((les, lIdx) => {
        const lNum = lIdx + 1;
        const lActive = (lNum === currentSubLesson);
        const lDone = isLessonCompleted(currentGrade, currentBook, currentChapter, lNum);
        return `
          <button type="button" onclick="switchSubLesson(${lNum})" style="padding:5px 12px; border-radius:10px; font-size:0.8rem; font-weight:700; cursor:pointer; background:${lActive ? 'rgba(45,212,191,0.22)' : 'rgba(15,23,42,0.7)'} !important; border:1px solid ${lActive ? '#2dd4bf' : (lDone ? 'rgba(52,211,153,0.45)' : 'rgba(255,255,255,0.12)')} !important; color:${lActive ? '#5eead4' : (lDone ? '#6ee7b7' : '#cbd5e1')} !important;">
            ${lDone ? '✓' : '📄'} பாடம் ${lNum}/${activeSub.lessons.length}: ${les.title}
          </button>
        `;
      }).join('');
      subLessonsHtml = `<div style="display:flex; flex-wrap:wrap; gap:8px; margin-top:8px; align-items:center;">${pills}</div>`;
    }

    tabsContainer.innerHTML = `<div style="width:100%;"><div class="zen-chapter-track">${tabsHtml}</div>${subLessonsHtml}</div>`;
  }

  renderCurrentChapterContent();
}

// Preschool & Primary 50/50 Concept Illustration Helpers
function renderSplitVisualCol(img, badgeClass, badgeLabel, imgIdx) {
  if (!img) return '';
  const idx = (typeof imgIdx === 'number' && imgIdx >= 0) ? imgIdx : (window.currentChapterImages ? window.currentChapterImages.indexOf(img) : 0);
  const safeIdx = idx >= 0 ? idx : 0;
  const caption = img.caption || '';
  const title = img.typeTitle || badgeLabel || 'பாடக் காட்சி';

  return `
    <div class="split-visual-col">
      <div class="split-visual-card">
        <div class="split-visual-img-wrap" onclick="openArtLightboxByIndex(${safeIdx})" title="பெரிதாகக் காண கிளிக் செய்க">
          <span class="split-visual-badge ${badgeClass}">
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:13px; height:13px;"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
            ${title}
          </span>
          <img src="${img.url}" alt="${caption}" loading="lazy">
          <span class="split-visual-zoom-hint">
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:12px; height:12px;"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/></svg>
            பெரிதாக்கு
          </span>
        </div>
        ${caption ? `<div class="split-visual-caption"><strong>${title}:</strong> ${caption}</div>` : ''}
      </div>
    </div>
  `;
}

function formatParagraphs(text) {
  if (!text) return '';
  const paras = text.split(/\n\n+/).map(p => p.trim()).filter(Boolean);
  if (paras.length === 0) return `<p>${text}</p>`;
  return paras.map(p => `<p>${p.replace(/\n/g, '<br>')}</p>`).join('');
}

function formatLifeApplication3Ds(text) {
  if (!text) return '';
  const lines = text.split(/\n+/).map(l => l.trim()).filter(Boolean);
  let duty = '';
  let discipline = '';
  let dignity = '';
  const otherLines = [];

  lines.forEach(line => {
    if (/கடமை|duty/i.test(line)) {
      duty = line.replace(/^\d+[\.\)]\s*/, '').replace(/^(கடமை|Duty)\s*[:\-—]\s*/i, '');
    } else if (/கட்டுப்பாடு|discipline/i.test(line)) {
      discipline = line.replace(/^\d+[\.\)]\s*/, '').replace(/^(கட்டுப்பாடு|Discipline)\s*[:\-—]\s*/i, '');
    } else if (/கண்ணியம்|dignity/i.test(line)) {
      dignity = line.replace(/^\d+[\.\)]\s*/, '').replace(/^(கண்ணியம்|Dignity)\s*[:\-—]\s*/i, '');
    } else {
      otherLines.push(line);
    }
  });

  if (duty || discipline || dignity) {
    let out = '';
    if (otherLines.length > 0) {
      out += `<div style="margin-bottom:14px; color:#e2e8f0; font-size:1.15rem; line-height:1.85;">${otherLines.join('<br>')}</div>`;
    }
    out += `
      <div class="primary-3d-cards-row" style="display:flex; flex-direction:column; gap:14px; margin-top:10px;">
        ${duty ? `
          <div class="primary-3d-item primary-3d-duty" style="background:linear-gradient(135deg, rgba(56, 189, 248, 0.15) 0%, rgba(56, 189, 248, 0.04) 100%); border:1px solid rgba(56, 189, 248, 0.4); border-radius:16px; padding:16px 20px;">
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
              <span class="primary-3d-tag" style="font-size:0.95rem; font-weight:800; background:rgba(0,0,0,0.5); color:#7dd3fc; border:1px solid rgba(56, 189, 248, 0.4); padding:4px 12px; border-radius:8px;">🛡️ கடமை (Duty)</span>
              <span style="font-size:0.82rem; color:#94a3b8;">அன்றாட தர்மச் செயல்</span>
            </div>
            <div class="primary-3d-desc" style="font-size:1.18rem; color:#ffffff; line-height:1.85; font-weight:500;">${duty}</div>
          </div>
        ` : ''}
        ${discipline ? `
          <div class="primary-3d-item primary-3d-discipline" style="background:linear-gradient(135deg, rgba(250, 204, 21, 0.15) 0%, rgba(250, 204, 21, 0.04) 100%); border:1px solid rgba(250, 204, 21, 0.4); border-radius:16px; padding:16px 20px;">
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
              <span class="primary-3d-tag" style="font-size:0.95rem; font-weight:800; background:rgba(0,0,0,0.5); color:#fde047; border:1px solid rgba(250, 204, 21, 0.4); padding:4px 12px; border-radius:8px;">⚖️ கட்டுப்பாடு (Discipline)</span>
              <span style="font-size:0.82rem; color:#94a3b8;">மன &amp; செயல் ஒழுக்கம்</span>
            </div>
            <div class="primary-3d-desc" style="font-size:1.18rem; color:#ffffff; line-height:1.85; font-weight:500;">${discipline}</div>
          </div>
        ` : ''}
        ${dignity ? `
          <div class="primary-3d-item primary-3d-dignity" style="background:linear-gradient(135deg, rgba(52, 211, 153, 0.15) 0%, rgba(52, 211, 153, 0.04) 100%); border:1px solid rgba(52, 211, 153, 0.4); border-radius:16px; padding:16px 20px;">
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
              <span class="primary-3d-tag" style="font-size:0.95rem; font-weight:800; background:rgba(0,0,0,0.5); color:#6ee7b7; border:1px solid rgba(52, 211, 153, 0.4); padding:4px 12px; border-radius:8px;">👑 கண்ணியம் (Dignity)</span>
              <span style="font-size:0.82rem; color:#94a3b8;">சுயமதிப்பும் மேன்மையும்</span>
            </div>
            <div class="primary-3d-desc" style="font-size:1.18rem; color:#ffffff; line-height:1.85; font-weight:500;">${dignity}</div>
          </div>
        ` : ''}
      </div>
    `;
    return out;
  }

  return formatParagraphs(text);
}

function formatExerciseList(text) {
  if (!text) return '';
  const lines = text.split(/\n+/).map(l => l.trim()).filter(Boolean);
  const items = [];
  const otherLines = [];

  lines.forEach(line => {
    const match = line.match(/^(\d+)[\.\)]\s*(.*)$/);
    if (match) {
      items.push({ num: match[1], content: match[2] });
    } else {
      otherLines.push(line);
    }
  });

  if (items.length > 0) {
    let out = '';
    if (otherLines.length > 0) {
      out += `<div style="margin-bottom:16px; color:#e2e8f0; font-size:1.15rem; line-height:1.85;">${otherLines.join('<br>')}</div>`;
    }
    out += `<div style="display:flex; flex-direction:column; gap:16px; margin-top:12px;">`;
    items.forEach(item => {
      const isProject = /செயல் திட்டம்|திட்டம்|activity|project/i.test(item.content);
      const icon = isProject ? '✨' : '❓';
      const badgeText = isProject ? 'செயல் திட்டம் • Practical Activity' : `சிந்தனை வினா ${item.num} • Concept Question`;
      const borderCol = isProject ? 'rgba(234, 179, 8, 0.45)' : 'rgba(192, 132, 252, 0.4)';
      const bgCol = isProject ? 'linear-gradient(135deg, rgba(234, 179, 8, 0.16) 0%, rgba(234, 179, 8, 0.05) 100%)' : 'linear-gradient(135deg, rgba(192, 132, 252, 0.14) 0%, rgba(192, 132, 252, 0.04) 100%)';
      const tagCol = isProject ? '#facc15' : '#e9d5ff';

      out += `
        <div class="exercise-question-card" style="background:${bgCol}; border:1px solid ${borderCol}; border-radius:16px; padding:18px 22px; display:flex; flex-direction:column; gap:12px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
            <span class="exercise-question-badge" style="font-size:0.95rem; font-weight:800; background:rgba(0,0,0,0.5); color:${tagCol}; border:1px solid ${borderCol}; padding:5px 14px; border-radius:8px; display:inline-flex; align-items:center; gap:6px;">
              ${icon} ${badgeText}
            </span>
            <span style="font-size:0.85rem; color:#94a3b8; letter-spacing:0.04em;">சுயமதிப்பீடு &amp; விவாதம்</span>
          </div>
          <div class="exercise-question-text" style="font-size:1.18rem; color:#ffffff; line-height:1.85; font-weight:500;">${item.content}</div>
        </div>
      `;
    });
    out += `</div>`;
    return out;
  }

  return formatParagraphs(text);
}

function lookupCatalogVideoById(vidId) {
  if (!vidId) return null;
  if (window.GURUKULA_ITEMS_BY_ID && window.GURUKULA_ITEMS_BY_ID[vidId]) {
    return window.GURUKULA_ITEMS_BY_ID[vidId];
  }
  const cat = window.GURUKULA_CATALOG;
  if (!cat) return null;
  if (!window._gkdVidMapCache) {
    window._gkdVidMapCache = {};
    Object.keys(cat).forEach(k => {
      (cat[k] || []).forEach(it => {
        if (it && it.id) window._gkdVidMapCache[it.id] = it;
      });
    });
  }
  return window._gkdVidMapCache[vidId] || null;
}

function paginateTextIntoChunks(rawText, maxParasPerPage) {
  if (!rawText) return [''];
  const paras = rawText.split(/\n\n+/).map(p => p.trim()).filter(Boolean);
  if (paras.length <= maxParasPerPage) return [paras.map(p => `<p>${p.replace(/\n/g, '<br>')}</p>`).join('')];
  const pages = [];
  for (let i = 0; i < paras.length; i += maxParasPerPage) {
    pages.push(paras.slice(i, i + maxParasPerPage).map(p => `<p>${p.replace(/\n/g, '<br>')}</p>`).join(''));
  }
  return pages;
}

function renderCurrentChapterContent() {
  const catObj = getCategoryObjectFromLoaded(currentBook);
  if (!catObj || !catObj.sub_categories) return;

  const subs = catObj.sub_categories;
  const activeSub = subs.find(s => s.subNumber === currentChapter) || subs[0];
  if (!activeSub || !activeSub.lessons || activeSub.lessons.length === 0) return;

  if (currentSubLesson > activeSub.lessons.length) currentSubLesson = 1;
  const chap = activeSub.lessons[currentSubLesson - 1] || activeSub.lessons[0];
  const container = document.getElementById('activeChapterReadingArea');
  if (!container || !chap) return;

  const totalChapters = subs.length; // 7 Vedic Sub-Categories
  const prevSubNum = (currentChapter > 1) ? currentChapter - 1 : null;
  const nextSubNum = (currentChapter < totalChapters) ? currentChapter + 1 : null;

  const images = chap.images || [];
  window.currentChapterImages = images;
  window.currentActiveImageIdx = 0;

  const imgVerse = images.find(i => i.type === 'verse') || images[1] || images[0] || null;
  const imgExposition = images.find(i => i.type === 'exposition') || images[2] || images[0] || null;
  const imgStory = images.find(i => i.type === 'story_start' || i.type === 'story_climax') || images[3] || images[4] || images[0] || null;
  const imgLife = images.find(i => i.type === 'life_application') || images[5] || images[0] || null;

  const idxVerse = imgVerse ? images.indexOf(imgVerse) : 1;
  const idxExposition = imgExposition ? images.indexOf(imgExposition) : 2;
  const idxStory = imgStory ? images.indexOf(imgStory) : 3;
  const idxLife = imgLife ? images.indexOf(imgLife) : 5;

  const mRef = chap.moola_ref || null;
  const pRef = chap.purana_ref || null;
  const neriLabel = catObj.title || chap.neri_ta || '';
  const subNeriLabel = `${activeSub.code} ${activeSub.title}`;
  const ageLabel = loadedBookData?.age_label || (chap.age_band ? `${chap.age_band} வயது` : '');

  const moolaCardHtml = mRef ? `
    <div class="gkd-course-enrich-card gkd-moola-ref-card" id="gkdChapterMoolaCard">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:6px;">
        <span style="font-size:0.76rem; font-weight:800; color:#fde047; letter-spacing:0.04em; text-transform:uppercase;">🏛️ மூல சாத்திர ஆதாரம் • Canonical Scripture</span>
        <span style="font-size:0.74rem; color:#93c5fd; font-weight:700;">✦ ${subNeriLabel}</span>
      </div>
      <div style="font-size:1.06rem; font-weight:800; color:#ffffff; margin-bottom:4px;">${mRef.title}</div>
      <div style="font-size:0.9rem; color:#cbd5e1; margin-bottom:12px;">பகுதி: <strong style="color:#fde68a;">${mRef.sectionTitle || ''}</strong></div>
      <div class="moola-reader-actions-row" style="display:flex; align-items:center; flex-wrap:wrap; gap:10px;">
        <button type="button" class="sheet-btn" onclick="openMoolaNoolModal('${mRef.id}', '${mRef.sec || ''}')" style="font-size:0.84rem; padding:7px 14px; cursor:pointer;">
          📖 மூல சுலோகம் &amp; பதவுரை காண்க
        </button>
        <a href="moola-nool.html?text=${encodeURIComponent(mRef.id)}&sec=${encodeURIComponent(mRef.sec || '')}" class="sheet-btn sheet-btn-view" style="font-size:0.82rem; padding:7px 14px; text-decoration:none;">
          மூல நூல் நூலகத்தில் திறக்க &rarr;
        </a>
      </div>
    </div>
  ` : '';

  const oralGuideHtml = chap.oral_narration_guide ? `
    <div class="gkd-course-enrich-card gkd-oral-guide-card">
      <div style="font-size:0.78rem; font-weight:800; color:#fdba74; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">
        🎙️ ஸ்ரவண–மனன வாய்மொழிக் கதைசொல்லல் நெறி (Oral Narration Guide)
      </div>
      <div style="font-size:0.95rem; line-height:1.7; color:#f1f5f9;">${chap.oral_narration_guide}</div>
    </div>
  ` : '';

  const puranaCardHtml = pRef ? `
    <div class="gkd-course-enrich-card gkd-purana-ref-card">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:6px;">
        <span style="font-size:0.76rem; font-weight:800; color:#5eead4; text-transform:uppercase; letter-spacing:0.04em;">📚 இணைக்கப்பட்ட புராண / இதிகாசக் கதை நூல்</span>
        <span style="font-size:0.75rem; color:#cbd5e1;">அத்தியாயம் ${pRef.chapterNumber}</span>
      </div>
      <div style="font-size:1.04rem; font-weight:800; color:#ffffff; margin-bottom:4px;">${pRef.chapterTitle}</div>
      <div style="font-size:0.86rem; color:#94a3b8; margin-bottom:10px;">நூல்: <strong style="color:#99f6e4;">${pRef.puranaTitle}</strong></div>
      <div style="display:flex; flex-wrap:wrap; gap:10px;">
        <a href="puranas.html?id=${encodeURIComponent(pRef.puranaId)}&chapter=${pRef.chapterNumber}" class="sheet-btn sheet-btn-view" style="font-size:0.82rem; padding:6px 14px; text-decoration:none;">
          📖 முழுச் சித்திரப் புராணக் கதை வாசிக்க &rarr;
        </a>
      </div>
    </div>
  ` : '';

  // Paginate long stories inline (max 3 paragraphs per story page!)
  const storyPages = paginateTextIntoChunks(chap.story, 3);
  if (currentStoryPage < 1 || currentStoryPage > storyPages.length) currentStoryPage = 1;
  const activeStoryHtml = storyPages[currentStoryPage - 1];
  const storyPagerBar = (storyPages.length > 1) ? `
    <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; margin:12px 0; padding:8px 14px; border-radius:12px; background:rgba(15,23,42,0.75) !important; border:1px solid rgba(251,146,60,0.35) !important;">
      <button type="button" class="sheet-btn" onclick="switchInlineStoryPage(${Math.max(1, currentStoryPage - 1)})" ${currentStoryPage <= 1 ? 'disabled style="opacity:0.4; cursor:default;"' : 'style="cursor:pointer; padding:4px 12px; font-size:0.8rem;"'}>&larr; முந்தைய கதைப் பக்கம்</button>
      <span style="font-size:0.84rem; font-weight:800; color:#fdba74;">📖 கதைப் பக்கம் ${currentStoryPage} / ${storyPages.length}</span>
      <button type="button" class="sheet-btn sheet-btn-view" onclick="switchInlineStoryPage(${Math.min(storyPages.length, currentStoryPage + 1)})" ${currentStoryPage >= storyPages.length ? 'disabled style="opacity:0.4; cursor:default;"' : 'style="cursor:pointer; padding:4px 12px; font-size:0.8rem;"'}>அடுத்த கதைப் பக்கம் &rarr;</button>
    </div>
  ` : '';

  // 5 Navigable Lesson Sub-Pages Definition
  const LESSON_PARTS = [
    { num: 1, label: '📜 1. திருவாக்கு & மூல நூல்' },
    { num: 2, label: '📖 2. விரிவுரை' },
    { num: 3, label: '🪔 3. புராணக் கதை & வர்ணனை' },
    { num: 4, label: '🎬 4. பாட இசை & ஆவணப்படம்' },
    { num: 5, label: '🌿 5. 3 Ds சாதனா & தேர்வு' }
  ];

  if (currentLessonPart < 1 || currentLessonPart > 5) currentLessonPart = 1;

  const subPageTabsHtml = LESSON_PARTS.map(p => {
    const isAct = (p.num === currentLessonPart);
    return `
      <button type="button" class="gkd-lesson-part-tab ${isAct ? 'active' : ''}" onclick="switchLessonPart(${p.num})">
        ${p.label}
      </button>
    `;
  }).join('');

  let activePartBodyHtml = '';
  if (currentLessonPart === 1) {
    activePartBodyHtml = `
      <div id="subchap-verse" class="primary-section-split split-verse">
        ${renderSplitVisualCol(imgVerse, 'badge-gold', '📜 செய்யுள் காட்சி', idxVerse)}
        <div class="split-text-col">
          <span class="split-section-pill" style="background: rgba(250, 204, 21, 0.15); color: #facc15; border: 1px solid rgba(250, 204, 21, 0.35);">
            📜 பாடப் பக்கம் 1 / 5 • மூலப் பாடல், பொருள் &amp; மூல சாத்திரம்
          </span>
          <h3 class="split-section-title" style="color: #fde047;">${chap.title} — திருவாக்கு</h3>
          ${Array.isArray(chap.learningObjectives) && chap.learningObjectives.length > 0 ? `
            <div style="background:rgba(15,23,42,0.72); border:1px solid rgba(94,234,212,0.28); border-radius:12px; padding:10px 14px; margin-bottom:12px;">
              <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:6px;">
                <span style="font-size:0.76rem; font-weight:800; color:#5eead4;">🎯 இப்பாடத்தின் கற்றல் இலக்குகள் ${chap.lessonCode ? '• ' + chap.lessonCode : ''}</span>
                ${chap.durationMinutes ? `<span style="font-size:0.74rem; color:#fde68a; font-weight:700;">⏱️ ${chap.durationMinutes} நிமிட வகுப்பு</span>` : ''}
              </div>
              <ul style="margin:0; padding-left:18px; color:#e2e8f0; font-size:0.86rem; line-height:1.6;">
                ${chap.learningObjectives.map(obj => `<li>${obj}</li>`).join('')}
              </ul>
            </div>
          ` : ''}
          <div class="verse-text-sacred" style="font-size:1.24rem; font-weight:700; color:#ffffff; line-height:1.65; font-family:'Mukta Malar', serif; background:rgba(0,0,0,0.35); padding:14px 18px; border-radius:12px; border-left:4px solid #facc15; margin-bottom:12px;">
            ${chap.verse}
          </div>
          <div class="split-text-content chapter-verse-meaning">
            <strong style="color:var(--gold-soft);">பொருள் விளக்கம்:</strong> ${chap.verseMeaning}
          </div>
          ${moolaCardHtml}
        </div>
      </div>
    `;
  } else if (currentLessonPart === 2) {
    activePartBodyHtml = `
      <div id="subchap-exposition" class="primary-section-split split-exposition split-reverse">
        ${renderSplitVisualCol(imgExposition, 'badge-blue', '📖 தத்துவ விளக்கம்', idxExposition)}
        <div class="split-text-col">
          <span class="split-section-pill" style="background: rgba(56, 189, 248, 0.15); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.35);">
            📖 பாடப் பக்கம் 2 / 5 • விரிவுரை &amp; வாழ்வியல் விளக்கம்
          </span>
          <h3 class="split-section-title" style="color: #7dd3fc;">${chap.title} — கருத்துப் பேழை</h3>
          <div class="split-text-content chapter-exposition-prose">
            ${formatParagraphs(chap.exposition)}
          </div>
        </div>
      </div>
    `;
  } else if (currentLessonPart === 3) {
    activePartBodyHtml = `
      <div id="subchap-story" class="primary-section-split split-story">
        ${renderSplitVisualCol(imgStory, 'badge-amber', '🪔 கதை அரங்கம்', idxStory)}
        <div class="split-text-col">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
            <span class="split-section-pill" style="background: rgba(251, 146, 60, 0.15); color: #fb923c; border: 1px solid rgba(251, 146, 60, 0.35); margin-bottom:0;">
              🪔 பாடப் பக்கம் 3 / 5 • புராணக் கதை &amp; வாய்மொழி உரை
            </span>
            <button type="button" class="sheet-btn" id="storySpeechBtn" onclick="readAloudStoryOnly()" style="font-size:0.8rem; padding:5px 12px; cursor:pointer;">
              🔊 கதை வர்ணனை கேட்க
            </button>
          </div>
          <h3 class="split-section-title" style="color: #fdba74;">கதை வழி தர்மம் உணர்தல்</h3>
          <div class="split-text-content chapter-story-prose">
            ${activeStoryHtml}
          </div>
          ${storyPagerBar}
          ${(currentStoryPage === storyPages.length) ? oralGuideHtml : ''}
          ${puranaCardHtml}
        </div>
      </div>
    `;
  } else if (currentLessonPart === 4) {
    activePartBodyHtml = `
      <div id="subchap-media">
        ${renderCurriculumMediaSection(currentGrade, currentBook, chap)}
      </div>
    `;
  } else {
    activePartBodyHtml = `
      <div id="subchap-life" class="primary-section-split split-life split-reverse" style="margin-bottom:20px;">
        ${renderSplitVisualCol(imgLife, 'badge-green', '🌿 3 Ds நடைமுறை', idxLife)}
        <div class="split-text-col">
          <span class="split-section-pill" style="background: rgba(52, 211, 153, 0.15); color: #34d399; border: 1px solid rgba(52, 211, 153, 0.35);">
            🌿 பாடப் பக்கம் 5 / 5 • 3 Ds வாழ்வியல் சாதனா &amp; தர்மத் தேர்வு
          </span>
          <h3 class="split-section-title" style="color: #6ee7b7;">வாழ்வில் கடைப்பிடிக்கும் தர்மம்</h3>
          <div class="split-text-content chapter-life-prose">
            ${formatLifeApplication3Ds(chap.lifeApplication)}
          </div>
          <div style="margin-top:16px;">
            ${formatExerciseList(chap.exercise)}
          </div>
        </div>
      </div>
      <div id="subchap-mastery">
        ${renderStudentChapterDeck(currentGrade, currentBook, chap)}
      </div>
    `;
  }

  const prevPartBtn = (currentLessonPart > 1)
    ? `<button type="button" class="sheet-btn" onclick="switchLessonPart(${currentLessonPart - 1})" style="cursor:pointer; padding:8px 16px;">&larr; முந்தைய பகுதி (${LESSON_PARTS[currentLessonPart - 2].label})</button>`
    : (prevSubNum
        ? `<button type="button" class="sheet-btn" onclick="switchChapter(${prevSubNum})" style="cursor:pointer; padding:8px 16px;">&larr; முந்தைய உட்பிரிவு (${subs[prevSubNum - 1].code})</button>`
        : `<div></div>`);

  const nextPartBtn = (currentLessonPart < 5)
    ? `<button type="button" class="sheet-btn sheet-btn-view" onclick="switchLessonPart(${currentLessonPart + 1})" style="cursor:pointer; padding:8px 18px;">அடுத்த பகுதி: ${LESSON_PARTS[currentLessonPart].label} &rarr;</button>`
    : (nextSubNum
        ? `<button type="button" class="sheet-btn sheet-btn-view" onclick="switchChapter(${nextSubNum})" style="cursor:pointer; padding:8px 18px;">அடுத்த உட்பிரிவு (${subs[nextSubNum - 1].code} ${subs[nextSubNum - 1].title}) &rarr;</button>`
        : `<a href="school.html#gradeCourseExplorer" class="sheet-btn sheet-btn-view" style="padding:8px 18px; text-decoration:none;">12 வகுப்புப் பாடத்திட்ட அரங்கம் &rarr;</a>`);

  container.innerHTML = `
    <article class="reading-chapter-card" style="padding: 4px 0 18px; background: transparent; border: none; box-shadow: none;">
      <div class="zen-chapter-header" id="lessonSubPageTopBar">
        <div class="zen-chapter-title-group">
          <span class="zen-chap-number">உட்பிரிவு ${activeSub.code} (${currentChapter} / ${totalChapters}) • ✦ ${neriLabel} ${ageLabel ? `• 🌱 ${ageLabel}` : ''}</span>
          <h2 class="zen-chap-heading">${chap.title}</h2>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
          <button type="button" class="lesson-speech-btn" id="lessonSpeechBtn" onclick="readAloudChapter()" title="இப்பக்கத்தைக் குரல்வழிக் கேட்க">
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>
            <span>இப்பக்கம் கேட்க</span>
          </button>
        </div>
      </div>

      <!-- 5-Step Folded Lesson Sub-Page Navigator -->
      <nav class="gkd-lesson-part-nav" aria-label="பாட உட்பக்கங்கள்">
        ${subPageTabsHtml}
      </nav>

      <!-- Active Sub-Page Content (Strictly <= 2.5-3.5x scrolls!) -->
      <div class="gkd-lesson-part-stage">
        ${activePartBodyHtml}
      </div>

      <!-- Bottom Sub-Page Turn Bar -->
      <div class="gkd-subpage-turn-bar" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-top:20px; padding:14px 18px;">
        ${prevPartBtn}
        <span style="color:#fde68a; font-size:0.86rem; font-weight:800;">பாடப் பக்கம் ${currentLessonPart} / 5</span>
        ${nextPartBtn}
      </div>
    </article>
  `;
}

// Curricular Media Integrator — strictly uses lesson's verified hierarchy-matched video (zero random cross-Neri fallbacks!)
function getCurriculumMediaForChapter(grade, bookKey, chapterNum) {
  return null;
}

function renderCurriculumMediaSection(grade, bookKey, chapOrNum) {
  const chapObj = (typeof chapOrNum === 'object' && chapOrNum) ? chapOrNum : null;
  const chapterNum = chapObj ? chapObj.chapterNumber : chapOrNum;

  const rawPrimary = chapObj?.primary_video || getCurriculumMediaForChapter(grade, bookKey, chapterNum);
  const resolvedPrimary = rawPrimary && rawPrimary.id ? lookupCatalogVideoById(rawPrimary.id) : null;
  if (!resolvedPrimary) {
    const neriKey = chapObj?.neri || bookKey || 'illara_neri';
    const subCode = chapObj?.sub_neri || '';
    return `
      <div class="reading-section-block chapter-media-card gkd-dual-media-section" id="gkdChapterDualMedia">
        <div class="gkd-course-enrich-card" style="text-align:center; padding:28px 22px;">
          <div style="font-size:1.05rem; font-weight:800; color:#fde68a; margin-bottom:8px;">🎬 இப்பாட உட்பிரிவுக்கான (${subCode}) பிரத்யேக காணொளி தயாரிப்பில் உள்ளது</div>
          <p style="color:#cbd5e1; font-size:0.9rem; margin:0 0 14px;">தொடர்பில்லாத மாற்றுத் தலைப்புக் காணொளிகளைத் தவிர்த்து, <strong>${chapObj?.neri_ta || 'இந்நெறி'}</strong> பிரிவின் காணொளிகளை மட்டும் கீழே காணலாம்.</p>
          <a href="youtube.html?neri=${encodeURIComponent(neriKey)}" class="sheet-btn sheet-btn-view" style="text-decoration:none; padding:8px 18px;">${chapObj?.neri_ta || ''} காணொளிகள் காண்க &rarr;</a>
        </div>
      </div>
    `;
  }

  const fullPrimary = Object.assign({}, resolvedPrimary, rawPrimary, { title: resolvedPrimary.title, author: resolvedPrimary.author, source: resolvedPrimary.source });
  const rawNarr = chapObj?.narration_video || null;
  const resolvedNarr = (rawNarr && rawNarr.id && rawNarr.id !== fullPrimary.id) ? lookupCatalogVideoById(rawNarr.id) : null;
  const fullNarr = resolvedNarr ? Object.assign({}, resolvedNarr, rawNarr, { title: resolvedNarr.title, author: resolvedNarr.author, source: resolvedNarr.source }) : null;

  const hasLyrics = Boolean(fullPrimary.lyrics);
  const hasMeaning = Boolean(fullPrimary.meaning);

  return `
    <div class="reading-section-block chapter-media-card gkd-dual-media-section" id="gkdChapterDualMedia">
      <div class="chapter-media-header" style="margin-bottom:14px;">
        <div class="chapter-media-title">
          <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="10 8 16 12 10 16 10 8"/></svg>
          <span>🎬 பிரிவு 6 • பாட இசைத் திரைப்படம் &amp; வர்ணனை ஆவணப்பட அரங்கம்</span>
        </div>
        <a href="youtube.html?neri=${encodeURIComponent(chapObj?.neri || 'all')}" class="chap-badge" style="font-size:0.76rem; text-decoration:none;">காணொளிக் களஞ்சியம் ↗</a>
      </div>

      <div class="gkd-dual-media-grid" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:20px;">
        <!-- Card 1: Lesson Sacred Song / Thirukkural Film -->
        <div class="gkd-course-enrich-card gkd-media-unit-card">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
            <span style="font-size:0.76rem; font-weight:800; color:#ffd700; text-transform:uppercase;">🎵 1. பாட இசை / திருக்குறள் படம்</span>
            ${fullPrimary.sub_neri_ta ? `<span style="font-size:0.72rem; color:#93c5fd;">${fullPrimary.sub_neri_ta}</span>` : ''}
          </div>
          <div style="color:#ffffff; font-weight:800; font-size:1.02rem; line-height:1.45; margin-bottom:6px;">
            ${fullPrimary.title}
          </div>
          <div style="color:#94a3b8; font-size:0.82rem; margin-bottom:10px;">
            ஆசிரியர்: ${fullPrimary.author || 'குருகுல மரபு'} • மூலம்: ${fullPrimary.source || '@guru-kula-desam'}
          </div>
          <div class="chapter-media-player-wrap" style="margin-bottom:10px;">
            <iframe src="https://www.youtube-nocookie.com/embed/${fullPrimary.id}?rel=0" title="${(fullPrimary.title || '').replace(/"/g, '&quot;')}" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>
          </div>
          <div class="chapter-media-info" style="display:flex; flex-wrap:wrap; gap:8px;">
            ${(hasLyrics || hasMeaning) ? `
              <button type="button" class="sheet-btn" onclick="toggleChapterLyrics('${fullPrimary.id}')" style="font-size:0.8rem; padding:6px 12px; cursor:pointer;">
                📜 பாடல் வரிகள் &amp; உரை காண்க
              </button>
            ` : ''}
            <a href="youtube.html?v=${encodeURIComponent(fullPrimary.id)}" class="sheet-btn sheet-btn-view" style="font-size:0.8rem; padding:6px 12px; text-decoration:none;">
              காணொளி நூலகத்தில் திறக்க &rarr;
            </a>
          </div>
          <div class="chapter-media-lyrics-drawer" id="chapLyrics_${fullPrimary.id}" style="display:none; margin-top:10px;">
            ${hasLyrics ? `<div style="margin-bottom:10px;"><strong style="color:var(--gold-soft); display:block; margin-bottom:4px;">பாடல் வரிகள்:</strong><div style="line-height:1.75; white-space:pre-line;">${fullPrimary.lyrics}</div></div>` : ''}
            ${hasMeaning ? `<div><strong style="color:#38bdf8; display:block; margin-bottom:4px;">உரை விளக்கம்:</strong><div style="line-height:1.75;">${fullPrimary.meaning}</div></div>` : ''}
          </div>
        </div>

        ${fullNarr ? `
        <!-- Card 2: Spoken Narration / Temple History / Vedic Science Documentary -->
        <div class="gkd-course-enrich-card gkd-media-unit-card gkd-narration-unit-card">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
            <span style="font-size:0.76rem; font-weight:800; color:#5eead4; text-transform:uppercase;">🎙️ 2. வர்ணனைக் கதை &amp; ஆவணப்படம் (Narrated Film)</span>
            ${fullNarr.sub_neri_ta ? `<span style="font-size:0.72rem; color:#99f6e4;">${fullNarr.sub_neri_ta}</span>` : ''}
          </div>
          <div style="color:#ffffff; font-weight:800; font-size:1.02rem; line-height:1.45; margin-bottom:6px;">
            ${fullNarr.title}
          </div>
          <div style="color:#94a3b8; font-size:0.82rem; margin-bottom:10px;">
            தமிழ் வர்ணனை ஆவணப்படம் • தல வரலாறு / வேத விஞ்ஞானம் / உபநிடதக் கதை
          </div>
          <div class="chapter-media-player-wrap" style="margin-bottom:10px;">
            <iframe src="https://www.youtube-nocookie.com/embed/${fullNarr.id}?rel=0" title="${(fullNarr.title || '').replace(/"/g, '&quot;')}" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>
          </div>
          <div class="chapter-media-info" style="display:flex; flex-wrap:wrap; gap:8px;">
            ${(fullNarr.lyrics || fullNarr.meaning) ? `
              <button type="button" class="sheet-btn" onclick="toggleChapterLyrics('narr_${fullNarr.id}')" style="font-size:0.8rem; padding:6px 12px; cursor:pointer;">
                📖 வர்ணனைச் சுருக்கம் காண்க
              </button>
            ` : ''}
            <a href="youtube.html?v=${encodeURIComponent(fullNarr.id)}" class="sheet-btn sheet-btn-view" style="font-size:0.8rem; padding:6px 12px; text-decoration:none;">
              முழு வர்ணனைப் படம் &rarr;
            </a>
          </div>
          <div class="chapter-media-lyrics-drawer" id="chapLyrics_narr_${fullNarr.id}" style="display:none; margin-top:10px;">
            ${fullNarr.meaning ? `<div style="margin-bottom:8px;"><strong style="color:#5eead4; display:block; margin-bottom:4px;">ஆவணப்பட விளக்கம்:</strong><div style="line-height:1.75;">${fullNarr.meaning}</div></div>` : ''}
            ${fullNarr.lyrics ? `<div><strong style="color:var(--gold-soft); display:block; margin-bottom:4px;">வர்ணனை உரை:</strong><div style="line-height:1.75; white-space:pre-line;">${fullNarr.lyrics}</div></div>` : ''}
          </div>
        </div>
        ` : ''}
      </div>
    </div>
  `;
}

window.toggleChapterLyrics = function(id) {
  const el = document.getElementById('chapLyrics_' + id);
  if (!el) return;
  el.style.display = (el.style.display === 'none' || !el.style.display) ? 'block' : 'none';
};

// ==========================================================================
// STUDENT CHAPTER MASTERY, LMS COMPLETION & INTERACTIVE SELF-CHECK ENGINE
// ==========================================================================

function isLessonCompleted(grade, neriId, subNum, lessonIdx) {
  const normNeri = normalizeBookKey(neriId);
  try {
    if (localStorage.getItem(`gkd_completed_${grade}_${normNeri}_${subNum}_${lessonIdx}`) === 'true') {
      return true;
    }
    if (lessonIdx === 1 && localStorage.getItem(`gkd_completed_${grade}_${normNeri}_${subNum}`) === 'true') {
      return true;
    }
  } catch (e) {}
  return false;
}

function isBookChapterCompleted(grade, bookKey, chapterNum, optLessonIdx) {
  const normNeri = normalizeBookKey(bookKey);
  if (typeof optLessonIdx === 'number') {
    return isLessonCompleted(grade, normNeri, chapterNum, optLessonIdx);
  }
  return isLessonCompleted(grade, normNeri, chapterNum, 1) && isLessonCompleted(grade, normNeri, chapterNum, 2);
}

window.toggleBookChapterCompletion = function(grade, bookKey, subNum, lessonIdx) {
  try {
    const normNeri = normalizeBookKey(bookKey);
    const lIdx = (typeof lessonIdx === 'number' && lessonIdx >= 1) ? lessonIdx : (currentSubLesson || 1);
    const sNum = (typeof subNum === 'number' && subNum >= 1 && subNum <= 7) ? subNum : (currentChapter || 1);
    const key = `gkd_completed_${grade}_${normNeri}_${sNum}_${lIdx}`;
    const isDone = isLessonCompleted(grade, normNeri, sNum, lIdx);
    const newState = !isDone;

    if (newState) {
      localStorage.setItem(key, 'true');
      if (isLessonCompleted(grade, normNeri, sNum, 1) && isLessonCompleted(grade, normNeri, sNum, 2)) {
        localStorage.setItem(`gkd_completed_${grade}_${normNeri}_${sNum}`, 'true');
      }
      if (typeof window.playTempleBell === 'function') {
        window.playTempleBell();
      }
      if (typeof window.showToast === 'function') {
        window.showToast(`தரம் ${grade} • உட்பிரிவு ${sNum} • பாடம் ${lIdx} நிறைவு பெற்றது!`);
      }
    } else {
      localStorage.removeItem(key);
      localStorage.removeItem(`gkd_completed_${grade}_${normNeri}_${sNum}`);
      if (typeof window.showToast === 'function') {
        window.showToast('பாடப் பதிவு மீட்டமைக்கப்பட்டது.');
      }
    }

    const btn = document.getElementById('chapterLmsBtn');
    if (btn) {
      if (newState) {
        btn.classList.add('completed');
        btn.innerHTML = `<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg> <span>பாடம் வாசித்து உணரப்பட்டது (Completed)</span>`;
      } else {
        btn.classList.remove('completed');
        btn.innerHTML = `<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 14 14"/></svg> <span>நான் இப்பாடத்தை முழுமையாக வாசித்து உணர்ந்தேன்</span>`;
      }
    }

    renderCurrentBook();
    if (typeof updateClassroomStats === 'function') {
      updateClassroomStats();
    }
  } catch (err) {
    console.error('Error toggling chapter completion:', err);
  }
};

function getChapterQuizData(grade, bookKey, chap) {
  if (chap && chap.quiz && chap.quiz.q && Array.isArray(chap.quiz.options) && chap.quiz.options.length >= 2) {
    return chap.quiz;
  }
  const title = chap.title || 'இப்பாடம்';
  const verseMeaning = chap.verseMeaning || '';
  const normNeri = normalizeBookKey(bookKey);

  let question = `இப்பாடத்தின் ('${title}') முதன்மை வாழ்வியல் அறம் யாது?`;
  let optCorrect = verseMeaning ? `${verseMeaning.slice(0, 90)}${verseMeaning.length > 90 ? '…' : ''}` : 'பெரியோரை மதித்து, 3 Ds ஒழுக்கத்தோடு கடமையை ஆற்றுதல்.';
  let optWrong1 = 'பிறர் நலனைப் பொருட்படுத்தாமல் தன்னலத்தோடு மட்டும் செயல்படுதல்.';
  let optWrong2 = 'முயற்சியும் வாய்மையும் இன்றிப் பொறுப்புகளைத் தட்டிக்கழித்தல்.';

  if (normNeri === 'illara_neri') {
    question = `இல்லற நெறிப் பாடம் '${title}' உணர்த்தும் குடும்பத் தர்மம் எது?`;
  } else if (normNeri === 'dharma_neri') {
    question = `தர்ம நெறிப் பாடம் '${title}' காட்டும் செயல் ஒழுக்கம் யாது?`;
  } else if (normNeri === 'bhakti_neri') {
    question = `பக்தி நெறிப் பாடம் '${title}' அருளும் இறையன்பு நெறி எது?`;
  } else if (normNeri === 'gnana_neri') {
    question = `ஞான நெறிப் பாடம் '${title}' விளக்கும் மெய்யறிவுச் சாரம் என்ன?`;
  }

  return {
    q: question,
    options: [
      { text: optCorrect, correct: true, exp: 'சரியான விடை! இப்பாடத்தின் மெய்யறிவுச் சாரம் இதுவே.' },
      { text: optWrong1, correct: false, exp: 'தவறான விடை! மீண்டும் ஒருமுறை திருவாக்கையும் விரிவுரையையும் சிந்தியுங்கள்.' },
      { text: optWrong2, correct: false, exp: 'தவறான விடை! இப்பாடம் போதிக்கும் 3 Ds தர்ம நெறியை மீண்டும் அறியவும்.' }
    ]
  };
}

window.checkChapterQuizAnswer = function(btn, isCorrect, exp) {
  const parent = btn.closest('.chapter-quiz-wrap');
  if (!parent) return;
  const fb = parent.querySelector('.chapter-quiz-feedback');
  const allBtns = parent.querySelectorAll('.chapter-quiz-opt');

  allBtns.forEach(b => {
    b.disabled = true;
    b.style.pointerEvents = 'none';
  });

  if (isCorrect) {
    btn.classList.add('opt-correct');
    const normNeri = normalizeBookKey(currentBook);
    try {
      localStorage.setItem(`gkd_quiz_${currentGrade}_${normNeri}_${currentChapter}_${currentSubLesson}`, 'true');
      localStorage.setItem(`gkd_quiz_${currentGrade}_${normNeri}_${currentChapter}`, 'true');
    } catch (e) {}
    if (fb) {
      fb.style.display = 'block';
      fb.style.background = 'rgba(16, 185, 129, 0.2)';
      fb.style.color = '#6ee7b7';
      fb.style.border = '1px solid #10b981';
      fb.innerHTML = `✨ <strong>அற்புதம்!</strong> ${exp} (+100 தர்ம XP)`;
    }
    if (typeof window.playTempleBell === 'function') {
      window.playTempleBell();
    }
    if (typeof updateClassroomStats === 'function') {
      updateClassroomStats();
    }
  } else {
    btn.classList.add('opt-wrong');
    if (fb) {
      fb.style.display = 'block';
      fb.style.background = 'rgba(239, 68, 68, 0.2)';
      fb.style.color = '#fca5a5';
      fb.style.border = '1px solid #ef4444';
      fb.innerHTML = `⚠️ ${exp}`;
    }
    setTimeout(() => {
      allBtns.forEach(b => {
        b.disabled = false;
        b.style.pointerEvents = 'auto';
        b.classList.remove('opt-wrong');
      });
    }, 2000);
  }
};

window.saveStudentChapterNote = function(grade, bookKey, subNum, lessonIdx, text) {
  try {
    const normNeri = normalizeBookKey(bookKey);
    const key = `gkd_note_${grade}_${normNeri}_${subNum}_${lessonIdx}`;
    if (text && text.trim().length > 0) {
      localStorage.setItem(key, text);
    } else {
      localStorage.removeItem(key);
    }
    const ind = document.getElementById('chapterNoteSavedBadge');
    if (ind) {
      ind.style.display = 'inline-block';
      setTimeout(() => { ind.style.display = 'none'; }, 2000);
    }
    if (typeof updateClassroomStats === 'function') {
      updateClassroomStats();
    }
  } catch (e) {
    console.warn('Note save error:', e);
  }
};

window.printLessonHandout = function() {
  window.print();
};

function renderStudentChapterDeck(grade, bookKey, chap) {
  const normNeri = normalizeBookKey(bookKey);
  const sNum = currentChapter || 1;
  const lIdx = currentSubLesson || 1;
  const isDone = isLessonCompleted(grade, normNeri, sNum, lIdx);
  const quiz = getChapterQuizData(grade, normNeri, chap);
  const noteKey = `gkd_note_${grade}_${normNeri}_${sNum}_${lIdx}`;
  const legacyNoteKey = `gkd_note_${grade}_${normNeri}_${chap.chapterNumber}`;
  const savedNote = localStorage.getItem(noteKey) || localStorage.getItem(legacyNoteKey) || '';

  const optsHtml = quiz.options.map((opt, idx) => `
    <button type="button" class="chapter-quiz-opt" onclick="checkChapterQuizAnswer(this, ${Boolean(opt.correct)}, '${String(opt.exp || '').replace(/\\/g, '\\\\').replace(/'/g, "\\'")}')">
      <span style="font-weight:700; color:var(--gold);">${String.fromCharCode(65 + idx)}.</span>
      <span>${opt.text}</span>
    </button>
  `).join('');

  return `
    <div class="student-chapter-deck" id="studentMasteryDeck">
      <div class="student-deck-header">
        <div class="student-deck-title">
          <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
          <span>பாட நிறைவு &amp; தர்ம சுய-மதிப்பீடு (${chap.lessonCode || `G${grade}-${sNum}.${lIdx}`})</span>
        </div>
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <button type="button" class="sheet-btn" onclick="printLessonHandout()" title="இப்பாடத்தை அச்சிடுக" style="font-size:0.82rem; padding:6px 14px;">
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>
            <span>பாட அச்சுத்தாள் (Print Handout)</span>
          </button>
        </div>
      </div>

      <!-- Mark as Read / Completed Button -->
      <div style="margin: 14px 0 18px; display:flex; align-items:center; gap:14px; flex-wrap:wrap;">
        <button type="button" id="chapterLmsBtn" class="chapter-lms-btn ${isDone ? 'completed' : ''}" onclick="toggleBookChapterCompletion(${grade}, '${normNeri}', ${sNum}, ${lIdx})">
          ${isDone ? `
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>
            <span>பாடம் வாசித்து உணரப்பட்டது (Completed)</span>
          ` : `
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 14 14"/></svg>
            <span>நான் இப்பாடத்தை முழுமையாக வாசித்து உணர்ந்தேன்</span>
          `}
        </button>
        <span style="font-size:0.84rem; color:#94a3b8; text-shadow:0 1px 3px #000;">
          பாடத்தின் 5 படிகளையும் பயின்ற பின் நிறைவுக் குறியை இடுங்கள் (+50 தர்ம XP).
        </span>
      </div>

      <!-- Contemplative Self-Check -->
      <div class="chapter-quiz-wrap">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <span style="font-size:0.82rem; font-weight:700; color:#38bdf8; text-transform:uppercase; letter-spacing:0.5px;">அறச்சிந்தனைத் தேர்வு (Self-Check Quiz):</span>
        </div>
        <div class="chapter-quiz-q">${quiz.q}</div>
        <div class="chapter-quiz-opts">
          ${optsHtml}
        </div>
        <div class="chapter-quiz-feedback"></div>
      </div>

      <!-- Student Sadhana Reflection Notes -->
      <div class="chapter-note-box">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <label style="font-size:0.85rem; font-weight:700; color:#cbd5e1; text-shadow:0 1px 3px #000;">
            📝 மாணவரின் தர்ம சங்கற்பக் குறிப்பு (Student's Sacred Reflection &amp; Daily Resolve):
          </label>
          <span id="chapterNoteSavedBadge" style="display:none; font-size:0.78rem; color:#34d399; font-weight:700;">✓ சேமிக்கப்பட்டது</span>
        </div>
        <textarea class="chapter-note-textarea" placeholder="இப்பாடத்தின் மூலம் நான் மேற்கொண்ட உறுதிமொழி அல்லது குறிப்பு..." oninput="saveStudentChapterNote(${grade}, '${normNeri}', ${sNum}, ${lIdx}, this.value)">${savedNote}</textarea>
      </div>
    </div>
  `;
}

// Carousel Interactive Controls
window.switchChapterImage = function(idx) {
  const images = window.currentChapterImages || [];
  if (!images || idx < 0 || idx >= images.length) return;
  window.currentActiveImageIdx = idx;

  const img = images[idx];
  const mainImg = document.getElementById('carouselMainImg');
  const badge = document.getElementById('carouselCounterBadge');
  const tag = document.getElementById('carouselCaptionTag');
  const text = document.getElementById('carouselCaptionText');

  if (mainImg) {
    mainImg.style.opacity = '0.4';
    setTimeout(() => {
      mainImg.src = img.url;
      mainImg.alt = img.caption;
      mainImg.style.opacity = '1';
    }, 150);
  }
  if (badge) badge.innerText = `காட்சி ${idx + 1} / ${images.length} • ${img.typeTitle}`;
  if (tag) tag.innerText = img.typeTitle;
  if (text) text.innerText = img.caption;

  // Update active thumbnail
  document.querySelectorAll('.carousel-thumb-btn').forEach((btn, bIdx) => {
    if (bIdx === idx) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });
};

window.nextChapterImage = function() {
  const images = window.currentChapterImages || [];
  if (!images || images.length === 0) return;
  let nextIdx = (window.currentActiveImageIdx || 0) + 1;
  if (nextIdx >= images.length) nextIdx = 0;
  window.switchChapterImage(nextIdx);
};

window.prevChapterImage = function() {
  const images = window.currentChapterImages || [];
  if (!images || images.length === 0) return;
  let prevIdx = (window.currentActiveImageIdx || 0) - 1;
  if (prevIdx < 0) prevIdx = images.length - 1;
  window.switchChapterImage(prevIdx);
};

function renderFallbackBook() {
  const container = document.getElementById('activeChapterReadingArea');
  if (!container) return;
  const activeMeta = getBooksMetadataForGrade(currentGrade);
  const meta = activeMeta.find(b => b.id === currentBook) || activeMeta[0];

  container.innerHTML = `
    <article class="reading-chapter-card" style="text-align:center; padding:40px 20px;">
      <h3 style="color:var(--gold-bright);">${meta.name} — தரம் ${currentGrade}</h3>
      <p style="color:#cbd5e1; max-width:600px; margin:10px auto;">
        இந்த வகுப்பிற்கான மின்னூல் அத்தியாயங்கள் ஒருங்கிணைக்கப்பட்டு வருகின்றன. மூலப் பாடங்களை உடனே வாசிக்க கீழ்க்கண்ட இணைப்பை அழுத்தவும்.
      </p>
      <a href="tharam-${currentGrade}.html" class="sheet-btn sheet-btn-view">தரம் ${currentGrade} முழுப் பாடங்களைக் காண்க</a>
    </article>
  `;
}

function resetSpeechButtons() {
  const btn = document.getElementById('lessonSpeechBtn');
  if (btn) {
    btn.classList.remove('speaking');
    btn.innerHTML = `
      <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>
      <span>அத்தியாயம் கேட்க</span>
    `;
  }
  const sBtn = document.getElementById('storySpeechBtn');
  if (sBtn) {
    sBtn.classList.remove('speaking');
    sBtn.innerHTML = '🔊 கதை வர்ணனை கேட்க';
  }
}

function readAloudChapter() {
  const btn = document.getElementById('lessonSpeechBtn');
  if (!('speechSynthesis' in window)) {
    alert('உங்கள் உலாவியில் குரல்வழி வாசிப்பு வசதி இல்லை.');
    return;
  }

  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    resetSpeechButtons();
    return;
  }

  window.speechSynthesis.cancel();
  const container = document.getElementById('activeChapterReadingArea');
  if (!container) return;

  const textBlocks = Array.from(container.querySelectorAll(
    '.zen-chap-heading, .chap-read-title, .verse-text-sacred, .chapter-verse-meaning, .chapter-exposition-prose, .chapter-story-prose, .chapter-life-prose'
  ))
    .map(el => el.innerText.trim())
    .filter(t => t.length > 0);

  const textToRead = textBlocks.join('\n\n');
  if (!textToRead) return;
  const utterance = new SpeechSynthesisUtterance(textToRead);
  utterance.lang = 'ta-IN';
  utterance.rate = 0.92;
  utterance.onend = resetSpeechButtons;
  utterance.onerror = resetSpeechButtons;

  if (btn) {
    btn.classList.add('speaking');
    btn.innerHTML = `
      <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>
      <span>வாசிப்பை நிறுத்துக</span>
    `;
  }

  window.speechSynthesis.speak(utterance);
}

window.readAloudStoryOnly = function() {
  const sBtn = document.getElementById('storySpeechBtn');
  if (!('speechSynthesis' in window)) {
    alert('உங்கள் உலாவியில் குரல்வழி வாசிப்பு வசதி இல்லை.');
    return;
  }
  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    resetSpeechButtons();
    return;
  }
  window.speechSynthesis.cancel();
  const storyEl = document.querySelector('#subchap-story .chapter-story-prose');
  if (!storyEl) return;
  const textToRead = storyEl.innerText.trim();
  if (!textToRead) return;

  const utterance = new SpeechSynthesisUtterance(textToRead);
  utterance.lang = 'ta-IN';
  utterance.rate = 0.90;
  utterance.onend = resetSpeechButtons;
  utterance.onerror = resetSpeechButtons;

  if (sBtn) {
    sBtn.classList.add('speaking');
    sBtn.innerHTML = '⏹️ கதை வர்ணனை நிறுத்துக';
  }
  window.speechSynthesis.speak(utterance);
};

// High-Resolution Artwork Lightbox Modal Controls
window.currentLightboxIdx = 0;

window.openArtLightboxByIndex = function(idx) {
  const images = window.currentChapterImages || [];
  if (!images || images.length === 0) return;
  if (idx < 0) idx = 0;
  if (idx >= images.length) idx = images.length - 1;
  window.currentLightboxIdx = idx;

  const modal = document.getElementById('artLightboxModal');
  const imgEl = document.getElementById('artLightboxImg');
  const counterEl = document.getElementById('artLightboxCounter');
  const typeEl = document.getElementById('artLightboxType');
  const captionEl = document.getElementById('artLightboxCaption');
  const promptEl = document.getElementById('artLightboxPrompt');
  const dlBtn = document.getElementById('artLightboxDownloadBtn');

  if (!modal || !imgEl) return;

  const cur = images[idx];
  imgEl.src = cur.url;
  imgEl.alt = cur.caption;
  imgEl.classList.remove('zoomed');

  if (counterEl) counterEl.innerText = `காட்சி ${idx + 1} / ${images.length}`;
  if (typeEl) typeEl.innerText = cur.typeTitle || 'மரபு ஓவியக் காட்சி';
  if (captionEl) captionEl.innerText = cur.caption;
  if (promptEl) promptEl.innerText = cur.prompt || 'பாரம்பரிய இந்திய மரபு ஓவியக் கலை பாணி';
  if (dlBtn) {
    dlBtn.href = cur.url;
    dlBtn.setAttribute('download', cur.url.split('/').pop());
  }

  modal.classList.add('active');
  document.body.style.overflow = 'hidden';
};

window.closeArtLightbox = function() {
  const modal = document.getElementById('artLightboxModal');
  if (modal) modal.classList.remove('active');
  const imgEl = document.getElementById('artLightboxImg');
  if (imgEl) imgEl.classList.remove('zoomed');
  document.body.style.overflow = '';
};

window.nextArtLightboxImage = function() {
  const images = window.currentChapterImages || [];
  if (!images || images.length === 0) return;
  let next = window.currentLightboxIdx + 1;
  if (next >= images.length) next = 0;
  window.openArtLightboxByIndex(next);
};

window.prevArtLightboxImage = function() {
  const images = window.currentChapterImages || [];
  if (!images || images.length === 0) return;
  let prev = window.currentLightboxIdx - 1;
  if (prev < 0) prev = images.length - 1;
  window.openArtLightboxByIndex(prev);
};

window.toggleArtZoom = function() {
  const imgEl = document.getElementById('artLightboxImg');
  if (imgEl) imgEl.classList.toggle('zoomed');
};

// Keyboard navigation for Lightbox
document.addEventListener('keydown', (e) => {
  const modal = document.getElementById('artLightboxModal');
  if (!modal || !modal.classList.contains('active')) return;

  if (e.key === 'Escape') {
    window.closeArtLightbox();
  } else if (e.key === 'ArrowRight') {
    window.nextArtLightboxImage();
  } else if (e.key === 'ArrowLeft') {
    window.prevArtLightboxImage();
  }
});

// ==========================================================================
// 3-MONTH / 12-WEEK TRIMESTER CLASSROOM ENGINE & PROGRESS TRACKING
// ==========================================================================

const PRIMARY_TRIMESTER_SCHEDULE = [
  {
    month: 1,
    title: 'மாதம் 1: விளையாடிப் பயிலல் & 3 Ds கடமை (Play, Share & 3 Ds Action)',
    desc: 'நற்செய்கை • 7 அத்தியாயங்கள் • விளையாட்டு வழிக் கற்றல், பகிர்தல், உள்ளதைக் கொண்டு மகிழ்தல், கடமை-கட்டுப்பாடு-கண்ணியம்',
    checkpoint: '🎯 மாதம் 1 பால சாதனா ஆய்வு (Month 1 Milestone Checkpoint)',
    weeks: [
      {
        weekNum: 1,
        title: 'வாரம் 1: விளையாட்டும் மழலை மகிழ்ச்சியும்',
        theme: 'நற்செய்கை அத் 1-2 • விளையாடுதல் & உணவை வீணாக்காமல் உண்ணும் கடமை',
        lessons: [
          { book: 'narcheyal', chap: 1 },
          { book: 'narcheyal', chap: 2 }
        ]
      },
      {
        weekNum: 2,
        title: 'வாரம் 2: விடியற்காலை எழும் கட்டுப்பாடு',
        theme: 'நற்செய்கை அத் 3-4 • சூரிய உதயத்தில் எழுதல் & பள்ளிக்கு ஒழுங்காகச் செல்லுதல்',
        lessons: [
          { book: 'narcheyal', chap: 3 },
          { book: 'narcheyal', chap: 4 }
        ]
      },
      {
        weekNum: 3,
        title: 'வாரம் 3: தூய்மையும் தோழர் கண்ணியமும்',
        theme: 'நற்செய்கை அத் 5-6 • காலணிகளை அடுக்குதல் & தோழர்களிடம் கண்ணியமாக விளையாடுதல்',
        lessons: [
          { book: 'narcheyal', chap: 5 },
          { book: 'narcheyal', chap: 6 }
        ]
      },
      {
        weekNum: 4,
        title: 'வாரம் 4: புன்னகைக் கண்ணியமும் நிறைவும்',
        theme: 'நற்செய்கை அத் 7 • அழுது அடம்பிடிக்காத புன்னகைக் கண்ணியம்',
        milestone: 'மாதம் 1 நற்செய்கை தேர்ச்சி ஆய்வு (7 அத்தியாயங்கள்)',
        lessons: [
          { book: 'narcheyal', chap: 7 }
        ]
      }
    ]
  },
  {
    month: 2,
    title: 'மாதம் 2: பெரியோர் பணிவும் நல்வழியும் (Reverence, Truth & Right Path)',
    desc: 'நல்வழி • 7 அத்தியாயங்கள் • பெரியோர் வணக்கம், உண்மை பேசுதல், நற்பழக்கம் & அடக்கம்',
    checkpoint: '🎯 மாதம் 2 பால நல்வழி ஆய்வு (Month 2 Milestone Checkpoint)',
    weeks: [
      {
        weekNum: 5,
        title: 'வாரம் 5: நல்வழியும் சுறுசுறுப்பும்',
        theme: 'நல்வழி அத் 1-2 • நல்வழியில் நடத்தல் & சோம்பல் தவிர்த்தல்',
        lessons: [
          { book: 'nalvazhi', chap: 1 },
          { book: 'nalvazhi', chap: 2 }
        ]
      },
      {
        weekNum: 6,
        title: 'வாரம் 6: அறிவும் நல்ல தோழமையும்',
        theme: 'நல்வழி அத் 3-4 • அறிவின் மேன்மை & நல்ல நண்பர்கள் சேர்க்கை',
        lessons: [
          { book: 'nalvazhi', chap: 3 },
          { book: 'nalvazhi', chap: 4 }
        ]
      },
      {
        weekNum: 7,
        title: 'வாரம் 7: பணிவும் முயற்சியும்',
        theme: 'நல்வழி அத் 5-6 • அடக்கம் உடைமை & முயற்சியே செல்வம்',
        lessons: [
          { book: 'nalvazhi', chap: 5 },
          { book: 'nalvazhi', chap: 6 }
        ]
      },
      {
        weekNum: 8,
        title: 'வாரம் 8: நற்பெயர் காத்தல் & நேர்மை',
        theme: 'நல்வழி அத் 7 • நற்பெயர் காத்தல் & நல்வழிப் பயில்வு நிறைவு',
        milestone: 'மாதம் 2 நல்வழித் தேர்ச்சி ஆய்வு (14 அத்தியாயங்கள்)',
        lessons: [
          { book: 'nalvazhi', chap: 7 }
        ]
      }
    ]
  },
  {
    month: 3,
    title: 'மாதம் 3: இறைத் துதியும் அச்சமின்மையும் (Devotion, Nature Love & Fearlessness)',
    desc: 'நற்துணை • 7 அத்தியாயங்கள் • விநாயகர், முருகன், சிவபெருமான் எளிய துதிகள், இயற்கை நேயம் & சரணாகதி',
    checkpoint: '🎓 தொடக்கப் பள்ளிப் பருவ நிறைவு & பட்டயம் (Primary Graduation)',
    weeks: [
      {
        weekNum: 9,
        title: 'வாரம் 9: விநாயகரும் முருகனும்',
        theme: 'நற்துணை அத் 1-2 • விநாயகர் துணை & முருகன் வேல் துணை',
        lessons: [
          { book: 'narthunai', chap: 1 },
          { book: 'narthunai', chap: 2 }
        ]
      },
      {
        weekNum: 10,
        title: 'வாரம் 10: சிவபெருமானும் அம்பிகையும்',
        theme: 'நற்துணை அத் 3-4 • சிவபெருமான் திருவருள் & அம்பிகை அருள்',
        lessons: [
          { book: 'narthunai', chap: 3 },
          { book: 'narthunai', chap: 4 }
        ]
      },
      {
        weekNum: 11,
        title: 'வாரம் 11: காக்கும் பெருமாளும் ஆஞ்சநேயரும்',
        theme: 'நற்துணை அத் 5-6 • பெருமாள் காக்கும் கரங்கள் & ஆஞ்சநேயர் பக்தி',
        lessons: [
          { book: 'narthunai', chap: 5 },
          { book: 'narthunai', chap: 6 }
        ]
      },
      {
        weekNum: 12,
        title: 'வாரம் 12: சரணாகதி ரகசியம் & பருவ நிறைவு',
        theme: 'நற்துணை அத் 7 • அச்சமின்மை, இறை சரணாகதி & தொடக்கப் பள்ளி 3 நூல்கள் முழுப் பருவ நிறைவு',
        milestone: '🎓 தொடக்கப் பள்ளிப் பருவ நிறைவுப் பட்டயம் (Primary Term Diploma - 21 அத்தியாயங்கள்)',
        lessons: [
          { book: 'narthunai', chap: 7 }
        ]
      }
    ]
  }
];

const SECONDARY_TRIMESTER_SCHEDULE = [
  {
    month: 1,
    title: 'மாதம் 1: அற அடித்தளமும் தர்ம ஒழுக்கமும் (Moral Foundation & Right Conduct)',
    desc: 'நன்னெறி & நல்லறம் • 14 அத்தியாயங்கள் • நற்பழக்கம், ஈகை & பெரியோர் பணிவு',
    checkpoint: '🎯 மாதம் 1 இடைப் பருவ ஆய்வு (Month 1 Milestone Checkpoint)',
    weeks: [
      {
        weekNum: 1,
        title: 'வாரம் 1: ஒழுக்கமும் வணக்கமும்',
        theme: 'நன்னெறி அத் 1-4 • தாய் தந்தை வழிபாடு, ஆசிரியர் பணிவு, இறை பக்தி',
        lessons: [
          { book: 'nanneri', chap: 1 },
          { book: 'nanneri', chap: 2 },
          { book: 'nanneri', chap: 3 },
          { book: 'nanneri', chap: 4 }
        ]
      },
      {
        weekNum: 2,
        title: 'வாரம் 2: நற்பழக்கங்களும் இன்சொல்லும்',
        theme: 'நன்னெறி அத் 5-7 & நல்லறம் அத் 1 • இன்சொல், அடக்கம் & பகிர்வு',
        lessons: [
          { book: 'nanneri', chap: 5 },
          { book: 'nanneri', chap: 6 },
          { book: 'nanneri', chap: 7 },
          { book: 'nallaram', chap: 1 }
        ]
      },
      {
        weekNum: 3,
        title: 'வாரம் 3: ஜீவகாருண்யமும் விருந்தோம்பலும்',
        theme: 'நல்லறம் அத் 2-4 • பசி தீர்த்தல், உயிரிரக்கம் & விருந்தினர் பேணல்',
        lessons: [
          { book: 'nallaram', chap: 2 },
          { book: 'nallaram', chap: 3 },
          { book: 'nallaram', chap: 4 }
        ]
      },
      {
        weekNum: 4,
        title: 'வாரம் 4: அறநெறியும் இயற்கை நேயமும்',
        theme: 'நல்லறம் அத் 5-7 • அறத்தின் சிறப்பு, தூய்மை, சுற்றுப்புறப் பாதுகாப்பு',
        milestone: 'மாதம் 1 தேர்ச்சி ஆய்வு (14 அத்தியாயங்கள்)',
        lessons: [
          { book: 'nallaram', chap: 5 },
          { book: 'nallaram', chap: 6 },
          { book: 'nallaram', chap: 7 }
        ]
      }
    ]
  },
  {
    month: 2,
    title: 'மாதம் 2: பக்தி, இசை & மெய்யறிவு விழிப்பு (Devotion, Sacred Hymns & Wisdom)',
    desc: 'நல்வழி, நற்துணை & நற்சிந்தனை • 16 அத்தியாயங்கள் • வாய்மை, தேவாரம் & பிரபஞ்ச வியப்பு',
    checkpoint: '🎯 மாதம் 2 இடைப் பருவ ஆய்வு (Month 2 Milestone Checkpoint)',
    weeks: [
      {
        weekNum: 5,
        title: 'வாரம் 5: வாய்மையும் நேர்மை வழியும்',
        theme: 'நல்வழி அத் 1-4 • சத்திய நெறி, பொய் பேசாமை, உழைப்பின் மேன்மை',
        lessons: [
          { book: 'nalvazhi', chap: 1 },
          { book: 'nalvazhi', chap: 2 },
          { book: 'nalvazhi', chap: 3 },
          { book: 'nalvazhi', chap: 4 }
        ]
      },
      {
        weekNum: 6,
        title: 'வாரம் 6: கடமை உணர்வும் சரணாகதியும்',
        theme: 'நல்வழி அத் 5-7 & நற்துணை அத் 1 • சோதனை வெல்லும் அறம், இறை சரணாகதி',
        lessons: [
          { book: 'nalvazhi', chap: 5 },
          { book: 'nalvazhi', chap: 6 },
          { book: 'nalvazhi', chap: 7 },
          { book: 'narthunai', chap: 1 }
        ]
      },
      {
        weekNum: 7,
        title: 'வாரம் 7: திருமுறை இசையும் தெய்வ வழிபாடும்',
        theme: 'நற்துணை அத் 2-5 • விநாயகர், முருகன், சிவபெருமான், சக்தி வழிபாட்டுப் பாடல்கள்',
        lessons: [
          { book: 'narthunai', chap: 2 },
          { book: 'narthunai', chap: 3 },
          { book: 'narthunai', chap: 4 },
          { book: 'narthunai', chap: 5 }
        ]
      },
      {
        weekNum: 8,
        title: 'வாரம் 8: அஞ்சாமையும் தத்துவ ஆய்வும்',
        theme: 'நற்துணை அத் 6-7 & நற்சிந்தனை அத் 1-2 • அபயம், மன அமைதி & மெய்யறிவு வினாக்கள்',
        milestone: 'மாதம் 2 தேர்ச்சி ஆய்வு (30 அத்தியாயங்கள்)',
        lessons: [
          { book: 'narthunai', chap: 6 },
          { book: 'narthunai', chap: 7 },
          { book: 'narchinthanai', chap: 1 },
          { book: 'narchinthanai', chap: 2 }
        ]
      }
    ]
  },
  {
    month: 3,
    title: 'மாதம் 3: இல்லற தர்மம், சமுதாயத் தொண்டு & இறுதிப் பட்டயம் (Practical Dharma & Graduation)',
    desc: 'நற்சிந்தனை, நற்சொல் & நற்செய்கை • 19 அத்தியாயங்கள் • விஞ்ஞான-மெய்ஞ்ஞானம் & 3 Ds',
    checkpoint: '🎓 இறுதிப் பருவத் தேர்ச்சி & பட்டயம் (Term Graduation)',
    weeks: [
      {
        weekNum: 9,
        title: 'வாரம் 9: விஞ்ஞானமும் பிரபஞ்ச தத்துவமும்',
        theme: 'நற்சிந்தனை அத் 3-6 • இயற்கை விதிகள், அண்டவெளி ஆச்சர்யம், அறிவியல் சங்கமம்',
        lessons: [
          { book: 'narchinthanai', chap: 3 },
          { book: 'narchinthanai', chap: 4 },
          { book: 'narchinthanai', chap: 5 },
          { book: 'narchinthanai', chap: 6 }
        ]
      },
      {
        weekNum: 10,
        title: 'வாரம் 10: நாவடக்கமும் இனிய மொழியும்',
        theme: 'நற்சிந்தனை அத் 7 & நற்சொல் அத் 1-3 • இன்சொல் பேசுதல், புறங்கூறாமை, வாக்கின் தூய்மை',
        lessons: [
          { book: 'narchinthanai', chap: 7 },
          { book: 'narchol', chap: 1 },
          { book: 'narchol', chap: 2 },
          { book: 'narchol', chap: 3 }
        ]
      },
      {
        weekNum: 11,
        title: 'வாரம் 11: பயனுள்ள சொல்லும் தினசரி தர்மமும்',
        theme: 'நற்சொல் அத் 4-7 & நற்செய்கை அத் 1-2 • பயன்படப் பேசுதல், இல்லறக் கடமைகள் தொடக்கம்',
        lessons: [
          { book: 'narchol', chap: 4 },
          { book: 'narchol', chap: 5 },
          { book: 'narchol', chap: 6 },
          { book: 'narchol', chap: 7 },
          { book: 'narcheyal', chap: 1 },
          { book: 'narcheyal', chap: 2 }
        ]
      },
      {
        weekNum: 12,
        title: 'வாரம் 12: 3 Ds செயல்முறை, பஞ்ச யாகங்கள் & பட்டமளிப்பு',
        theme: 'நற்செய்கை அத் 3-7 • கடமை (Duty), கட்டுப்பாடு (Discipline), கண்ணியம் (Dignity), பஞ்ச மகா யாகங்கள் & முழுப் பருவ நிறைவு',
        milestone: '🎓 பருவ நிறைவுப் பட்டயச் சான்றிதழ் (Grade Term Diploma - 49 அத்தியாயங்கள்)',
        lessons: [
          { book: 'narcheyal', chap: 3 },
          { book: 'narcheyal', chap: 4 },
          { book: 'narcheyal', chap: 5 },
          { book: 'narcheyal', chap: 6 },
          { book: 'narcheyal', chap: 7 }
        ]
      }
    ]
  }
];

const TRIMESTER_SCHEDULE = SECONDARY_TRIMESTER_SCHEDULE;

function getScheduleForGrade(grade) {
  return (grade <= 5) ? PRIMARY_TRIMESTER_SCHEDULE : SECONDARY_TRIMESTER_SCHEDULE;
}

function getOriginalSheetsForGrade(grade) {
  if (grade === 1) {
    const sheets = [];
    for (let i = 1; i <= 60; i++) {
      const pad = String(i).padStart(2, '0');
      sheets.push({
        num: i,
        file: `assets/images/saiva-neri/grade1/p${pad}.jpg`,
        title: `பக்கம் ${i} (Page ${i})`
      });
    }
    return sheets;
  } else if (grade === 2) {
    const sheets = [];
    for (let i = 1; i <= 64; i++) {
      const pad = String(i).padStart(2, '0');
      let ext = 'jpg';
      if (i === 1 || i === 64) ext = 'png';
      sheets.push({
        num: i,
        file: `assets/images/saiva-neri/grade2/p${pad}.${ext}`,
        title: `பக்கம் ${i} (Page ${i})`
      });
    }
    return sheets;
  }
  return [];
}

function isBookChapterQuizPassed(grade, bookKey, subNum, optLessonIdx) {
  const normNeri = normalizeBookKey(bookKey);
  try {
    if (typeof optLessonIdx === 'number') {
      if (localStorage.getItem(`gkd_quiz_${grade}_${normNeri}_${subNum}_${optLessonIdx}`) === 'true') return true;
      if (optLessonIdx === 1 && localStorage.getItem(`gkd_quiz_${grade}_${normNeri}_${subNum}`) === 'true') return true;
      return false;
    }
    return (
      localStorage.getItem(`gkd_quiz_${grade}_${normNeri}_${subNum}_1`) === 'true' ||
      localStorage.getItem(`gkd_quiz_${grade}_${normNeri}_${subNum}_2`) === 'true' ||
      localStorage.getItem(`gkd_quiz_${grade}_${normNeri}_${subNum}`) === 'true'
    );
  } catch (e) {
    return false;
  }
}

function getGradeProgressMetrics(grade) {
  const activeBooks = getBooksMetadataForGrade(grade);
  let completedLessonsCount = 0;
  let quizCount = 0;
  let notesCount = 0;
  let bookMetrics = {}; // lessons done per Neri (out of 14)

  activeBooks.forEach(book => {
    let neriDone = 0;
    for (let c = 1; c <= 7; c++) {
      for (let l = 1; l <= 2; l++) {
        if (isLessonCompleted(grade, book.id, c, l)) {
          completedLessonsCount++;
          neriDone++;
        }
        if (isBookChapterQuizPassed(grade, book.id, c, l)) {
          quizCount++;
        }
        try {
          if (localStorage.getItem(`gkd_note_${grade}_${book.id}_${c}_${l}`)) {
            notesCount++;
          }
        } catch (e) {}
      }
      try {
        if (!localStorage.getItem(`gkd_note_${grade}_${book.id}_${c}_1`) && localStorage.getItem(`gkd_note_${grade}_${book.id}_${c}`)) {
          notesCount++;
        }
      } catch (e) {}
    }
    bookMetrics[book.id] = neriDone;
  });

  const totalChapters = activeBooks.length * 14; // 56 lessons per grade
  const percentage = totalChapters > 0 ? Math.round((completedLessonsCount / totalChapters) * 100) : 0;
  const totalXp = (completedLessonsCount * 50) + (quizCount * 100) + (notesCount * 25);

  let levelTitle = 'வித்யா ஆரம்ப சாதகர் (Beginning Seeker)';
  if (grade <= 4) {
    if (totalXp >= 4000) levelTitle = 'பால வித்யா பூஷணம் (Primary Scholar)';
    else if (totalXp >= 2000) levelTitle = 'பால நற்பண்புச் சுடர் (Junior Dharma Bearer)';
    else if (totalXp >= 800) levelTitle = 'தர்ம பாலன் (Dharmic Child)';
    else if (totalXp >= 150) levelTitle = 'மழலை சாதகன் (Young Seeker)';
  } else {
    if (totalXp >= 5000) levelTitle = 'குருகுல வித்யா ரத்னம் (Gurukula Master)';
    else if (totalXp >= 2800) levelTitle = 'சதுர்நெறி வித்தகர் (Four-Neri Scholar)';
    else if (totalXp >= 1200) levelTitle = 'தர்ம வித்யார்த்தி (Dharmic Student)';
    else if (totalXp >= 250) levelTitle = 'வித்யா சாதகன் (Vedic Seeker)';
  }

  let unlockedBadges = 0;
  activeBooks.forEach(b => {
    if (bookMetrics[b.id] >= 14) unlockedBadges++;
  });

  return {
    completedCount: completedLessonsCount,
    totalChapters,
    percentage,
    quizCount,
    notesCount,
    totalXp,
    levelTitle,
    bookMetrics,
    unlockedBadges,
    totalBadges: activeBooks.length
  };
}

let activeClassroomTab = 'classwork';
let activeScheduleTerm = 1; // 1..4 (Term 1..4, each 9 weeks -> <= 1.8x scroll!)

window.switchClassroomScheduleTerm = function(termNum) {
  activeScheduleTerm = Math.max(1, Math.min(4, termNum));
  const p = document.getElementById('classroomTabSchedule');
  if (p) p.innerHTML = renderSchedulePanelHtml(currentGrade);
};

function initClassroomApp(grade) {
  const urlParams = new URLSearchParams(window.location.search);
  const modeParam = urlParams.get('mode');
  if (modeParam && ['classwork', 'schedule', 'mastery', 'diploma', 'authorSheets'].includes(modeParam)) {
    activeClassroomTab = modeParam;
  }

  const mount = document.getElementById('gurukulaClassroomApp');
  if (!mount) return;

  const prof = (window.GkdSchoolProfile && typeof window.GkdSchoolProfile.getProfile === 'function')
    ? window.GkdSchoolProfile.getProfile()
    : { studentName: localStorage.getItem('gkd_student_name') || '', studentId: 'GKD-OPEN' };
  const studentName = prof.studentName || localStorage.getItem('gkd_student_name') || 'மாணவர்';
  const metrics = getGradeProgressMetrics(grade);
  const courseCode = `GKD-${100 + grade}`;
  const hasOriginalSheets = (grade === 1 || grade === 2);

  mount.innerHTML = `
    <!-- Compact Online Classroom Mode Strip & Live Progress Pill -->
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px; padding:10px 16px; background:rgba(12, 22, 36, 0.88); border:1px solid rgba(255,255,255,0.1); border-radius:16px;">
      <div class="gkd-mode-tabs" style="margin-bottom:0 !important;">
        <button type="button" class="gkd-mode-tab ${activeClassroomTab === 'classwork' ? 'active' : ''}" id="btnTabClasswork" onclick="switchClassroomTab('classwork')">
          📖 1. பாட வகுப்பறை (56 பாடங்கள்)
        </button>
        <button type="button" class="gkd-mode-tab ${activeClassroomTab === 'schedule' ? 'active' : ''}" id="btnTabSchedule" onclick="switchClassroomTab('schedule')">
          🗓️ 2. 36-வாரப் பருவத் திட்டம்
        </button>
        <button type="button" class="gkd-mode-tab ${activeClassroomTab === 'mastery' ? 'active' : ''}" id="btnTabMastery" onclick="switchClassroomTab('mastery')">
          📊 3. தேர்ச்சிப் பலகை (${metrics.unlockedBadges}/4)
        </button>
        <button type="button" class="gkd-mode-tab ${activeClassroomTab === 'diploma' ? 'active' : ''}" id="btnTabDiploma" onclick="switchClassroomTab('diploma')">
          🎓 4. பட்டயச் சான்றிதழ்
        </button>
        ${hasOriginalSheets ? `
        <button type="button" class="gkd-mode-tab ${activeClassroomTab === 'authorSheets' ? 'active' : ''}" id="btnTabAuthorSheets" onclick="switchClassroomTab('authorSheets')">
          🖼️ மூல ஏடுகள் (${grade === 1 ? '60' : '64'})
        </button>
        ` : ''}
      </div>

      <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
        <span style="font-size:0.78rem; font-weight:800; color:#fde68a; background:rgba(212,175,55,0.14); border:1px solid rgba(251,191,36,0.35); padding:4px 10px; border-radius:999px;">
          ${courseCode} • <span id="classroomProgressLabel">${metrics.completedCount}/56 (${metrics.percentage}%)</span>
        </span>
        <span id="classroomHeaderXpBadge" style="font-size:0.78rem; font-weight:800; color:#5eead4; background:rgba(45,212,191,0.12); border:1px solid rgba(45,212,191,0.32); padding:4px 10px; border-radius:999px;">
          ✨ ${metrics.totalXp.toLocaleString()} XP
        </span>
        <button type="button" onclick="editStudentName()" style="background:rgba(15,23,42,0.85); border:1px solid rgba(255,255,255,0.16); color:#e2e8f0; padding:4px 10px; border-radius:999px; font-size:0.78rem; font-weight:700; cursor:pointer; font-family:inherit;" title="மாணவர் பெயர் மாற்றுக">
          👤 <span id="classroomStudentNameText">${studentName}</span> ✏️
        </button>
      </div>
    </div>

    ${hasOriginalSheets ? `
    <div id="classroomTabAuthorSheets" class="classroom-panel" style="display:none;">
      ${renderAuthorSheetsPanelHtml(grade)}
    </div>
    ` : ''}

    <div id="classroomTabSchedule" class="classroom-panel" style="display:none;"></div>
    <div id="classroomTabMastery" class="classroom-panel" style="display:none;"></div>
    <div id="classroomTabDiploma" class="classroom-panel" style="display:none;"></div>
  `;

  if (activeClassroomTab !== 'classwork') {
    switchClassroomTab(activeClassroomTab);
  } else {
    applyClassroomTabVisibility('classwork');
  }
}

function switchClassroomTab(tabKey) {
  activeClassroomTab = tabKey;

  ['Classwork', 'AuthorSheets', 'Schedule', 'Mastery', 'Diploma'].forEach(k => {
    const b = document.getElementById('btnTab' + k);
    if (b) b.classList.remove('active');
  });

  if (tabKey === 'classwork') {
    const btn = document.getElementById('btnTabClasswork');
    if (btn) btn.classList.add('active');
  } else if (tabKey === 'authorSheets') {
    const btn = document.getElementById('btnTabAuthorSheets');
    if (btn) btn.classList.add('active');
    const p = document.getElementById('classroomTabAuthorSheets');
    if (p) p.innerHTML = renderAuthorSheetsPanelHtml(currentGrade);
  } else if (tabKey === 'schedule') {
    const btn = document.getElementById('btnTabSchedule');
    if (btn) btn.classList.add('active');
    const p = document.getElementById('classroomTabSchedule');
    if (p) p.innerHTML = renderSchedulePanelHtml(currentGrade);
  } else if (tabKey === 'mastery') {
    const btn = document.getElementById('btnTabMastery');
    if (btn) btn.classList.add('active');
    const p = document.getElementById('classroomTabMastery');
    if (p) p.innerHTML = renderMasteryPanelHtml(currentGrade);
  } else if (tabKey === 'diploma') {
    const btn = document.getElementById('btnTabDiploma');
    if (btn) btn.classList.add('active');
    const p = document.getElementById('classroomTabDiploma');
    if (p) p.innerHTML = renderDiplomaPanelHtml(currentGrade);
  }

  applyClassroomTabVisibility(tabKey);
}
window.switchClassroomTab = switchClassroomTab;

function applyClassroomTabVisibility(tabKey) {
  const isClasswork = (tabKey === 'classwork');
  const pClasswork = document.getElementById('classroomTabClasswork');
  const shelfEl = document.getElementById('booksShelfTabs');
  const chapTabsEl = document.getElementById('readerChapterTabs');
  const readAreaEl = document.getElementById('activeChapterReadingArea');

  if (pClasswork) {
    pClasswork.style.display = isClasswork ? 'block' : 'none';
  } else {
    if (shelfEl) shelfEl.style.display = isClasswork ? 'block' : 'none';
    if (chapTabsEl) chapTabsEl.style.display = isClasswork ? 'block' : 'none';
    if (readAreaEl) readAreaEl.style.display = isClasswork ? 'block' : 'none';
  }

  const pAuthorSheets = document.getElementById('classroomTabAuthorSheets');
  const pSchedule = document.getElementById('classroomTabSchedule');
  const pMastery = document.getElementById('classroomTabMastery');
  const pDiploma = document.getElementById('classroomTabDiploma');

  if (pAuthorSheets) pAuthorSheets.style.display = (tabKey === 'authorSheets') ? 'block' : 'none';
  if (pSchedule) pSchedule.style.display = (tabKey === 'schedule') ? 'block' : 'none';
  if (pMastery) pMastery.style.display = (tabKey === 'mastery') ? 'block' : 'none';
  if (pDiploma) pDiploma.style.display = (tabKey === 'diploma') ? 'block' : 'none';
}

function updateClassroomStats() {
  const metrics = getGradeProgressMetrics(currentGrade);

  const label = document.getElementById('classroomProgressLabel');
  if (label) label.innerText = `${metrics.completedCount}/56 (${metrics.percentage}%)`;

  const xpBadge = document.getElementById('classroomHeaderXpBadge');
  if (xpBadge) xpBadge.innerHTML = `✨ ${metrics.totalXp.toLocaleString()} XP`;

  const mBtn = document.getElementById('btnTabMastery');
  if (mBtn) mBtn.innerHTML = `📊 3. தேர்ச்சிப் பலகை (${metrics.unlockedBadges}/4)`;

  renderBookShelfTabs();

  if (activeClassroomTab === 'schedule') {
    const p = document.getElementById('classroomTabSchedule');
    if (p) p.innerHTML = renderSchedulePanelHtml(currentGrade);
  } else if (activeClassroomTab === 'mastery') {
    const p = document.getElementById('classroomTabMastery');
    if (p) p.innerHTML = renderMasteryPanelHtml(currentGrade);
  } else if (activeClassroomTab === 'diploma') {
    const p = document.getElementById('classroomTabDiploma');
    if (p) p.innerHTML = renderDiplomaPanelHtml(currentGrade);
  } else if (activeClassroomTab === 'authorSheets') {
    const p = document.getElementById('classroomTabAuthorSheets');
    if (p) p.innerHTML = renderAuthorSheetsPanelHtml(currentGrade);
  }
}

let activeSheetsPage = 1;
window.switchAuthorSheetsPage = function(pg) {
  activeSheetsPage = pg;
  const p = document.getElementById('classroomTabAuthorSheets');
  if (p) p.innerHTML = renderAuthorSheetsPanelHtml(currentGrade);
};

// Author's Original Textbook Sheets Gallery & Modal (Paginated 8 sheets/page for zero-clutter scroll budget)
function renderAuthorSheetsPanelHtml(grade) {
  const sheets = getOriginalSheetsForGrade(grade);
  if (sheets.length === 0) {
    return `<div style="text-align:center; padding:30px; color:#94a3b8;">இவ்வகுப்பிற்கு மூலப் பாடநூல் ஏடுகள் கிடைக்கவில்லை.</div>`;
  }

  const perPage = 8;
  const totalPages = Math.ceil(sheets.length / perPage);
  if (activeSheetsPage < 1 || activeSheetsPage > totalPages) activeSheetsPage = 1;
  const pageSheets = sheets.slice((activeSheetsPage - 1) * perPage, activeSheetsPage * perPage);

  let html = `
    <div class="author-sheets-container">
      <div style="background:linear-gradient(135deg, rgba(212, 175, 55, 0.12), rgba(15, 23, 42, 0.9)); border:1px solid rgba(212, 175, 55, 0.35); border-radius:12px; padding:14px 18px; margin-bottom:14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <div>
          <div style="color:var(--gold-bright); font-size:1.05rem; font-weight:800; margin-bottom:4px;">
            📖 ஆசிரியர் மூலப் பாடநூல் ஏடுகள் (மொத்தம் ${sheets.length} பக்கங்கள்)
          </div>
          <p style="color:#cbd5e1; font-size:0.84rem; line-height:1.5; margin:0;">
            குரு குல ஆசிரமத்தின் ஆசிரியர் கைப்பட அமைத்த தொடக்கப் பள்ளி மூலப் பாடநூலின் அசல் சித்திரப் பக்கங்கள்.
          </p>
        </div>
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <select id="authorSheetJump" class="context-search-input" style="width:auto; padding:5px 10px; font-size:0.82rem;" onchange="openAuthorSheetModal(${grade}, parseInt(this.value))">
            ${sheets.map(s => `<option value="${s.num}">பக்கம் ${s.num}</option>`).join('')}
          </select>
          <button type="button" class="sheet-btn sheet-btn-view" onclick="openAuthorSheetModal(${grade}, 1)" style="font-size:0.82rem; padding:6px 14px;">
            🔍 முழுத்திரையில் வாசிக்க
          </button>
        </div>
      </div>

      <div class="sheets-grid" style="display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:12px;">
  `;

  pageSheets.forEach(s => {
    html += `
      <div class="sheet-card">
        <div class="sheet-header">
          <span>${s.title}</span>
          <span style="font-size:0.75rem; color:var(--gold);">தரம் ${grade}</span>
        </div>
        <div class="sheet-thumb" onclick="openAuthorSheetModal(${grade}, ${s.num})" title="${s.title} பெரிதாக்குக">
          <img src="${s.file}" alt="${s.title}" loading="lazy">
        </div>
      </div>
    `;
  });

  html += `
      </div>
      <div class="gkd-subpage-turn-bar" style="display:flex; justify-content:space-between; align-items:center; gap:10px; margin-top:14px; padding:10px 16px;">
        <button type="button" class="gkd-pager-btn" ${activeSheetsPage <= 1 ? 'disabled style="opacity:0.4;"' : `onclick="switchAuthorSheetsPage(${activeSheetsPage - 1})"`}>&larr; முந்தைய ஏடுகள்</button>
        <span style="color:#ffd700; font-weight:800; font-size:0.84rem;">ஏட்டுத் தொகுப்பு ${activeSheetsPage} / ${totalPages}</span>
        <button type="button" class="gkd-pager-btn next" ${activeSheetsPage >= totalPages ? 'disabled style="opacity:0.4;"' : `onclick="switchAuthorSheetsPage(${activeSheetsPage + 1})"`}>அடுத்த ஏடுகள் &rarr;</button>
      </div>
    </div>
  `;
  return html;
}

window.currentAuthorSheetGrade = 1;
window.currentAuthorSheetNum = 1;

window.openAuthorSheetModal = function(grade, sheetNum) {
  const sheets = getOriginalSheetsForGrade(grade);
  if (!sheets || sheets.length === 0) return;
  if (sheetNum < 1) sheetNum = 1;
  if (sheetNum > sheets.length) sheetNum = sheets.length;

  window.currentAuthorSheetGrade = grade;
  window.currentAuthorSheetNum = sheetNum;

  let modal = document.getElementById('authorSheetLightboxModal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id = 'authorSheetLightboxModal';
    modal.className = 'art-lightbox-modal';
    modal.innerHTML = `
      <div class="art-lightbox-backdrop" onclick="closeAuthorSheetModal()"></div>
      <div class="art-lightbox-content" style="max-width: 900px; max-height: 92vh; display:flex; flex-direction:column;">
        <div class="art-lightbox-header">
          <div class="art-lightbox-title-wrap">
            <span class="chap-badge" id="authorSheetGradeBadge">தரம் 1 மூல ஏடு</span>
            <strong id="authorSheetPageTitle" style="color:var(--gold-bright); font-size:1.05rem;">பக்கம் 1</strong>
          </div>
          <div class="art-lightbox-actions">
            <span id="authorSheetCounter" style="color:#94a3b8; font-size:0.85rem; margin-right:8px;">1 / 60</span>
            <a id="authorSheetDlBtn" href="#" download class="art-lightbox-btn" title="ஏட்டைப் பதிவிறக்குக">
              <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
            </a>
            <button type="button" class="art-lightbox-btn" onclick="toggleAuthorSheetZoom()" title="பெரிதாக்குக / சுருக்குக">
              <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            </button>
            <button type="button" class="art-lightbox-btn art-lightbox-close" onclick="closeAuthorSheetModal()" title="மூடுக">
              <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
          </div>
        </div>

        <div class="art-lightbox-viewport" style="flex:1; overflow:auto; text-align:center; padding:10px;">
          <img id="authorSheetImg" src="" alt="" style="max-height:74vh; width:auto; border-radius:8px; box-shadow:0 8px 30px rgba(0,0,0,0.8); cursor:zoom-in;" onclick="toggleAuthorSheetZoom()">
        </div>

        <div class="art-lightbox-footer" style="padding:10px 16px; display:flex; justify-content:space-between; align-items:center; background:rgba(0,0,0,0.6);">
          <button type="button" class="sheet-btn" onclick="prevAuthorSheet()" style="cursor:pointer;" title="முந்தைய பக்கம்">
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"/></svg> <span>முந்தைய பக்கம்</span>
          </button>
          <span style="color:#cbd5e1; font-size:0.85rem;" id="authorSheetFooterNote">ஆசிரியர் மூலப் பாடநூல் அசல் ஏடு</span>
          <button type="button" class="sheet-btn sheet-btn-view" onclick="nextAuthorSheet()" style="cursor:pointer;" title="அடுத்த பக்கம்">
            <span>அடுத்த பக்கம்</span> <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"/></svg>
          </button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);
  }

  const cur = sheets[sheetNum - 1];
  const imgEl = document.getElementById('authorSheetImg');
  const titleEl = document.getElementById('authorSheetPageTitle');
  const badgeEl = document.getElementById('authorSheetGradeBadge');
  const counterEl = document.getElementById('authorSheetCounter');
  const dlBtn = document.getElementById('authorSheetDlBtn');

  if (imgEl) {
    imgEl.src = cur.file;
    imgEl.alt = cur.title;
    imgEl.classList.remove('zoomed');
    imgEl.style.maxHeight = '74vh';
  }
  if (titleEl) titleEl.innerText = cur.title;
  if (badgeEl) badgeEl.innerText = `தரம் ${grade} மூல ஏடு`;
  if (counterEl) counterEl.innerText = `${sheetNum} / ${sheets.length}`;
  if (dlBtn) {
    dlBtn.href = cur.file;
    dlBtn.setAttribute('download', cur.file.split('/').pop());
  }

  modal.classList.add('active');
  document.body.style.overflow = 'hidden';
};

window.closeAuthorSheetModal = function() {
  const modal = document.getElementById('authorSheetLightboxModal');
  if (modal) modal.classList.remove('active');
  document.body.style.overflow = '';
};

window.nextAuthorSheet = function() {
  const sheets = getOriginalSheetsForGrade(window.currentAuthorSheetGrade || 1);
  if (!sheets || sheets.length === 0) return;
  let next = (window.currentAuthorSheetNum || 1) + 1;
  if (next > sheets.length) next = 1;
  window.openAuthorSheetModal(window.currentAuthorSheetGrade, next);
};

window.prevAuthorSheet = function() {
  const sheets = getOriginalSheetsForGrade(window.currentAuthorSheetGrade || 1);
  if (!sheets || sheets.length === 0) return;
  let prev = (window.currentAuthorSheetNum || 1) - 1;
  if (prev < 1) prev = sheets.length;
  window.openAuthorSheetModal(window.currentAuthorSheetGrade, prev);
};

window.toggleAuthorSheetZoom = function() {
  const imgEl = document.getElementById('authorSheetImg');
  if (imgEl) {
    imgEl.classList.toggle('zoomed');
    imgEl.style.cursor = imgEl.classList.contains('zoomed') ? 'zoom-out' : 'zoom-in';
    imgEl.style.maxHeight = imgEl.classList.contains('zoomed') ? 'none' : '74vh';
  }
};

document.addEventListener('keydown', (e) => {
  const modal = document.getElementById('authorSheetLightboxModal');
  if (!modal || !modal.classList.contains('active')) return;

  if (e.key === 'Escape') {
    window.closeAuthorSheetModal();
  } else if (e.key === 'ArrowRight') {
    window.nextAuthorSheet();
  } else if (e.key === 'ArrowLeft') {
    window.prevAuthorSheet();
  }
});

function renderSchedulePanelHtml(grade) {
  const activeMeta = getBooksMetadataForGrade(grade);
  const terms = [
    { term: 1, neriId: 'illara_neri', icon: '🏠', color: '#38bdf8', title: 'பருவம் 1 (வாரம் 1–9): இல்லற நெறி', projectTitle: 'வாரம் 8: குடும்ப 3 Ds & பஞ்ச மகா யக்ஞச் செயல் திட்டம்', reviewTitle: 'வாரம் 9: பருவம் 1 நிறைவு மீள்பார்வை (1 Credit)' },
    { term: 2, neriId: 'dharma_neri', icon: '⚖️', color: '#34d399', title: 'பருவம் 2 (வாரம் 10–18): தர்ம நெறி', projectTitle: 'வாரம் 17: ஜீவகாருண்யம் & உழவாரத் தொண்டு திட்டம்', reviewTitle: 'வாரம் 18: பருவம் 2 நிறைவு மீள்பார்வை (1 Credit)' },
    { term: 3, neriId: 'bhakti_neri', icon: '🪔', color: '#fbbf24', title: 'பருவம் 3 (வாரம் 19–27): பக்தி நெறி', projectTitle: 'வாரம் 26: பன்னிரு திருமுறைப் பண்ணிசை & புராண வர்ணனை', reviewTitle: 'வாரம் 27: பருவம் 3 நிறைவு மீள்பார்வை (1 Credit)' },
    { term: 4, neriId: 'gnana_neri', icon: '☸️', color: '#c084fc', title: 'பருவம் 4 (வாரம் 28–36): ஞான நெறி', projectTitle: 'வாரம் 35: பிராணாயாமத் தியானம் & வேத-விஞ்ஞான ஒப்பாய்வு', reviewTitle: 'வாரம் 36: ஆண்டு நிறைவு & பட்டயச் சான்றிதழ் (4 Credits)' }
  ];

  const curTermObj = terms.find(t => t.term === activeScheduleTerm) || terms[0];
  const catObj = getCategoryObjectFromLoaded(curTermObj.neriId);
  const subs = (catObj && catObj.sub_categories) ? catObj.sub_categories : [];
  const startWk = (curTermObj.term - 1) * 9 + 1;

  const termButtons = terms.map(t => {
    let tDone = 0;
    for (let c = 1; c <= 7; c++) {
      if (isLessonCompleted(grade, t.neriId, c, 1)) tDone++;
      if (isLessonCompleted(grade, t.neriId, c, 2)) tDone++;
    }
    const isAct = (t.term === curTermObj.term);
    return `
      <button type="button" class="gkd-mode-tab ${isAct ? 'active' : ''}" onclick="switchClassroomScheduleTerm(${t.term})">
        ${t.icon} பருவம் ${t.term} (${tDone}/14)
      </button>
    `;
  }).join('');

  let rowsHtml = '';
  for (let sIdx = 0; sIdx < 7; sIdx++) {
    const wk = startWk + sIdx;
    const subNum = sIdx + 1;
    const sc = subs[sIdx] || { code: `${curTermObj.term}.${subNum}`, title: `உட்பிரிவு ${subNum}`, lessons: [] };
    const l1 = (sc.lessons && sc.lessons[0]) ? sc.lessons[0] : { title: `பாடம் 1` };
    const l2 = (sc.lessons && sc.lessons[1]) ? sc.lessons[1] : { title: `பாடம் 2` };
    const d1 = isLessonCompleted(grade, curTermObj.neriId, subNum, 1);
    const d2 = isLessonCompleted(grade, curTermObj.neriId, subNum, 2);

    rowsHtml += `
      <div style="background:rgba(12,22,36,0.88); border:1px solid ${d1 && d2 ? 'rgba(52,211,153,0.45)' : 'rgba(255,255,255,0.1)'}; border-radius:14px; padding:14px 16px; display:flex; flex-direction:column; gap:8px;">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
          <span style="font-size:0.78rem; font-weight:800; color:${curTermObj.color};">வாரம் ${wk} • ${sc.code}</span>
          <span style="font-size:0.74rem; font-weight:800; color:${d1 && d2 ? '#34d399' : '#fde68a'};">${(d1 ? 1 : 0) + (d2 ? 1 : 0)} / 2 பாடங்கள்</span>
        </div>
        <div style="font-size:0.92rem; font-weight:800; color:#ffffff;">${sc.title}</div>
        <div style="display:flex; flex-direction:column; gap:6px; margin-top:2px;">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:rgba(15,23,42,0.75); padding:6px 10px; border-radius:9px; border:1px solid rgba(255,255,255,0.07);">
            <label style="display:flex; align-items:center; gap:7px; font-size:0.8rem; color:${d1 ? '#6ee7b7' : '#cbd5e1'}; cursor:pointer; flex:1;">
              <input type="checkbox" ${d1 ? 'checked' : ''} onchange="toggleWeekChapterCompletion(${grade}, '${curTermObj.neriId}', ${subNum}, 1)" style="accent-color:#10b981; cursor:pointer;">
              <span>1. ${l1.title}</span>
            </label>
            <button type="button" class="week-lesson-open-btn" onclick="openClassroomChapter('${curTermObj.neriId}', ${subNum}, 1)">பயில் &rarr;</button>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:rgba(15,23,42,0.75); padding:6px 10px; border-radius:9px; border:1px solid rgba(255,255,255,0.07);">
            <label style="display:flex; align-items:center; gap:7px; font-size:0.8rem; color:${d2 ? '#6ee7b7' : '#cbd5e1'}; cursor:pointer; flex:1;">
              <input type="checkbox" ${d2 ? 'checked' : ''} onchange="toggleWeekChapterCompletion(${grade}, '${curTermObj.neriId}', ${subNum}, 2)" style="accent-color:#10b981; cursor:pointer;">
              <span>2. ${l2.title}</span>
            </label>
            <button type="button" class="week-lesson-open-btn" onclick="openClassroomChapter('${curTermObj.neriId}', ${subNum}, 2)">பயில் &rarr;</button>
          </div>
        </div>
      </div>
    `;
  }

  const cpProj = `g${grade}_w${startWk + 7}`;
  const cpRev = `g${grade}_w${startWk + 8}`;
  const prof = (window.GkdSchoolProfile && window.GkdSchoolProfile.getProfile) ? window.GkdSchoolProfile.getProfile() : { completedCheckpoints: [] };
  const projDone = (prof.completedCheckpoints || []).includes(cpProj);
  const revDone = (prof.completedCheckpoints || []).includes(cpRev);

  rowsHtml += `
    <div style="background:rgba(12,22,36,0.88); border:1px solid rgba(251,191,36,0.35); border-radius:14px; padding:14px 16px; display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
      <div>
        <div style="font-size:0.76rem; font-weight:800; color:#fbbf24;">செயல் திட்ட வாரம் ${startWk + 7}</div>
        <div style="font-size:0.92rem; font-weight:800; color:#fff; margin:4px 0;">${curTermObj.projectTitle}</div>
        <p style="font-size:0.8rem; color:#cbd5e1; margin:0; line-height:1.5;">இப்பருவத்தில் கற்ற 7 உட்பிரிவுகளின் 3 Ds நற்செயல்களை இல்லத்தில் ஒரு வாரம் முழுமையாகக் கடைப்பிடித்துப் பதிவு செய்தல்.</p>
      </div>
      <label style="display:flex; align-items:center; gap:8px; font-size:0.82rem; font-weight:700; color:${projDone ? '#34d399' : '#fde68a'}; cursor:pointer;">
        <input type="checkbox" ${projDone ? 'checked' : ''} onchange="toggleSchoolWeekCheckpoint('${cpProj}')" style="accent-color:#10b981; cursor:pointer;">
        <span>${projDone ? '✓ செயல் திட்டம் நிறைவு பெற்றது' : 'செயல் திட்டம் நிறைவு எனக் குறிக்க'}</span>
      </label>
    </div>
    <div style="background:rgba(12,22,36,0.88); border:1px solid rgba(94,234,212,0.35); border-radius:14px; padding:14px 16px; display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
      <div>
        <div style="font-size:0.76rem; font-weight:800; color:#5eead4;">மீள்பார்வை வாரம் ${startWk + 8}</div>
        <div style="font-size:0.92rem; font-weight:800; color:#fff; margin:4px 0;">${curTermObj.reviewTitle}</div>
        <p style="font-size:0.8rem; color:#cbd5e1; margin:0; line-height:1.5;">14 பாடங்களின் திருவாக்குகளையும் மனனம் செய்து சுய-மதிப்பீட்டு வினாக்களில் தேர்ச்சி பெறுதல்.</p>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
        <label style="display:flex; align-items:center; gap:8px; font-size:0.82rem; font-weight:700; color:${revDone ? '#34d399' : '#5eead4'}; cursor:pointer;">
          <input type="checkbox" ${revDone ? 'checked' : ''} onchange="toggleSchoolWeekCheckpoint('${cpRev}')" style="accent-color:#10b981; cursor:pointer;">
          <span>${revDone ? '✓ பருவ மீள்பார்வை நிறைவு' : 'பருவ நிறைவு எனக் குறிக்க'}</span>
        </label>
        <a href="classes.html" style="font-size:0.78rem; color:#fbbf24; font-weight:800; text-decoration:none;">முழு அட்டவணை &rarr;</a>
      </div>
    </div>
  `;

  return `
    <div style="display:flex; flex-direction:column; gap:14px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; background:rgba(15,23,42,0.82); border:1px solid rgba(56,189,248,0.25); border-radius:14px; padding:12px 16px;">
        <div>
          <strong style="color:#ffffff; font-size:0.96rem;">🗓️ தரம் ${grade} (GKD-${100 + grade}) — 36-வாரத் தரப்படுத்தப்பட்ட கல்வித் திட்டம்</strong>
          <div style="color:#94a3b8; font-size:0.8rem;">குறிப்பிட்ட தேதி எதுவுமின்றி எந்த நாளிலும் வாரம் 1-லிருந்து தொடங்கலாம் (வாரம் 2 பாடங்கள் • 4 பருவங்கள் = 56 பாடங்கள்).</div>
        </div>
        <div class="gkd-mode-tabs" style="margin-bottom:0 !important;">${termButtons}</div>
      </div>

      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); gap:12px;">
        ${rowsHtml}
      </div>
    </div>
  `;
}

window.toggleSchoolWeekCheckpoint = function(cpId) {
  if (window.GkdSchoolProfile && typeof window.GkdSchoolProfile.toggleCheckpoint === 'function') {
    window.GkdSchoolProfile.toggleCheckpoint(cpId);
  }
  updateClassroomStats();
};

function renderMasteryPanelHtml(grade) {
  const metrics = getGradeProgressMetrics(grade);
  const activeBooks = getBooksMetadataForGrade(grade);
  const neriBadges = {
    illara_neri: '🏠 இல்லறச் சுடர் (Grihastha Pillar • 1 Credit)',
    dharma_neri: '⚖️ தர்மச் செம்மல் (Dharma Champion • 1 Credit)',
    bhakti_neri: '🪔 பக்தி இசைமணி (Bhakti Devotee • 1 Credit)',
    gnana_neri: '☸️ மெய்ஞ்ஞான வித்தகர் (Gnana Scholar • 1 Credit)'
  };

  let cardsHtml = '';
  activeBooks.forEach((book, idx) => {
    const done = metrics.bookMetrics[book.id] || 0;
    const isMastered = (done >= 14);
    const pct = Math.round((done / 14) * 100);

    let dotsHtml = '';
    for (let c = 1; c <= 7; c++) {
      const l1 = isLessonCompleted(grade, book.id, c, 1);
      const l2 = isLessonCompleted(grade, book.id, c, 2);
      dotsHtml += `<span class="mastery-dot ${l1 && l2 ? 'done' : ''}" style="${(l1 || l2) && !(l1 && l2) ? 'background:#fbbf24; opacity:0.85;' : ''}" title="${idx + 1}.${c}: ${(l1 ? 1 : 0) + (l2 ? 1 : 0)}/2 பாடங்கள்"></span>`;
    }

    const badgeName = neriBadges[book.id] || `${book.name} தேர்ச்சிப் பதக்கம்`;
    cardsHtml += `
      <div class="mastery-book-card ${isMastered ? 'fully-completed' : ''}" style="--book-accent:${book.color};">
        <div class="mastery-book-header">
          <div>
            <div style="font-size:0.75rem; color:var(--gold); font-weight:700;">வேத நெறி ${idx + 1} • பருவம் ${idx + 1}</div>
            <div class="mastery-book-title">${book.emoji} ${book.name}</div>
            <div style="font-size:0.78rem; color:#94a3b8;">7 உட்பிரிவுகள் • 14 பாடங்கள்</div>
          </div>
          <button type="button" class="gkd-mode-tab active" onclick="switchClassroomTab('classwork'); switchBook('${book.id}');" style="font-size:0.75rem; padding:5px 12px !important;">
            பயில்க &rarr;
          </button>
        </div>

        <div>
          <div style="display:flex; justify-content:space-between; font-size:0.8rem; color:#cbd5e1; margin-bottom:4px; font-weight:600;">
            <span>முன்னேற்றம்: ${done} / 14 பாடங்கள்</span>
            <span>${pct}%</span>
          </div>
          <div class="classroom-progress-track">
            <div class="classroom-progress-fill" style="width: ${pct}%; background:${book.color};"></div>
          </div>
        </div>

        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span style="font-size:0.75rem; color:#94a3b8;">7 உட்பிரிவுகள்:</span>
          <div class="mastery-dots-row">${dotsHtml}</div>
        </div>

        <div class="mastery-badge-box ${isMastered ? 'unlocked' : ''}">
          <span>${isMastered ? '🏆' : '🔒'}</span>
          <span>${isMastered ? badgeName : `${badgeName} (${14 - done} மீதம்)`}</span>
        </div>
      </div>
    `;
  });

  let notesHtml = '';
  let notesCountFound = 0;
  activeBooks.forEach(b => {
    for (let c = 1; c <= 7; c++) {
      for (let l = 1; l <= 2; l++) {
        const note = localStorage.getItem(`gkd_note_${grade}_${b.id}_${c}_${l}`) || (l === 1 ? localStorage.getItem(`gkd_note_${grade}_${b.id}_${c}`) : '');
        if (note && note.trim().length > 0 && notesCountFound < 6) {
          notesCountFound++;
          notesHtml += `
            <div style="background:rgba(0,0,0,0.35); border-left:3px solid ${b.color}; border-radius:8px; padding:10px 14px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                <strong style="color:${b.color}; font-size:0.84rem;">${b.name} • உட்பிரிவு ${c} • பாடம் ${l}</strong>
                <button type="button" class="week-lesson-open-btn" onclick="openClassroomChapter('${b.id}', ${c}, ${l})">திறக்க</button>
              </div>
              <div style="color:#e2e8f0; font-size:0.88rem; line-height:1.55;">"${escapeNoteHtml(note)}"</div>
            </div>
          `;
        }
      }
    }
  });

  return `
    <div>
      <div class="mastery-overview-strip">
        <div class="mastery-metric-card">
          <div class="mastery-metric-num">${metrics.completedCount} / 56</div>
          <div class="mastery-metric-label">நிறைவுற்ற பாடங்கள் (${metrics.percentage}%)</div>
        </div>
        <div class="mastery-metric-card">
          <div class="mastery-metric-num" style="color:#10b981;">${metrics.quizCount}</div>
          <div class="mastery-metric-label">சுய-தேர்வுத் தேர்ச்சிகள்</div>
        </div>
        <div class="mastery-metric-card">
          <div class="mastery-metric-num" style="color:#38bdf8;">${metrics.totalXp.toLocaleString()}</div>
          <div class="mastery-metric-label">தர்ம சாதனா புள்ளிகள் (XP)</div>
        </div>
        <div class="mastery-metric-card">
          <div class="mastery-metric-num" style="color:var(--gold-bright);">${metrics.unlockedBadges} / 4</div>
          <div class="mastery-metric-label">வேத நெறி Credits (4 Credits)</div>
        </div>
      </div>

      <div style="margin: 16px 0 10px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <h3 style="color:#ffffff; font-size:1.08rem; font-weight:800; margin:0;">4 வேத வாழ்வியல் நெறிகளின் தேர்ச்சி நிலை (GKD-${100 + grade})</h3>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <a href="admissions.html?grade=${grade}" class="gkd-mode-tab active" style="font-size:0.78rem; padding:5px 12px !important; text-decoration:none;">🪪 மாணவர் அடையாள அட்டை &amp; JSON காப்பு &rarr;</a>
        </div>
      </div>

      <div class="mastery-books-grid">${cardsHtml}</div>

      <div style="margin-top:18px; background:rgba(15, 23, 42, 0.78); border:1px solid rgba(255, 255, 255, 0.1); border-radius:14px; padding:16px 18px;">
        <h3 style="color:var(--gold-bright); font-size:1.02rem; font-weight:800; margin:0 0 8px 0;">📝 மாணவரின் தர்ம சங்கற்பக் குறிப்புகள்</h3>
        ${notesCountFound > 0 ? `<div style="display:flex; flex-direction:column; gap:8px;">${notesHtml}</div>` : `<div style="color:#94a3b8; font-size:0.86rem;">பாடங்களின் 5-ஆம் படியில் நீங்கள் எழுதும் உறுதிமொழிக் குறிப்புகள் இங்கு சேமிக்கப்படும்.</div>`}
      </div>
    </div>
  `;
}

function escapeNoteHtml(s) {
  return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function renderDiplomaPanelHtml(grade) {
  const metrics = getGradeProgressMetrics(grade);
  const prof = (window.GkdSchoolProfile && window.GkdSchoolProfile.getProfile) ? window.GkdSchoolProfile.getProfile() : {};
  const studentName = prof.studentName || localStorage.getItem('gkd_student_name') || 'வித்யா குடீரம் மாணவர்';
  const studentId = prof.studentId || `GKD-STU-G${grade}`;
  const courseCode = `GKD-${100 + grade}`;

  const diplomaBody = `
    இம்மாணவர் குரு குல தேசத்தின் <strong>தரம் ${grade} (${courseCode})</strong> வித்யா குடீரம் இணைய வேதப் பள்ளிப் பாடத்திட்டத்தில் உள்ள <strong>நான்கு வேத வாழ்வியல் நெறிகள்</strong> (இல்லற நெறி, தர்ம நெறி, பக்தி நெறி, ஞான நெறி — 28 வேத உட்பிரிவுகள் • <strong>56 பாடங்கள்</strong> • <strong>4 Credits</strong>) மற்றும் <strong>3 Ds (கடமை • கட்டுப்பாடு • கண்ணியம்)</strong> வாழ்வியல் சாதனா பயிற்சிகளை முறைப்படி பயின்று, <strong>${metrics.completedCount} / 56 பாடங்கள் (${metrics.percentage}%)</strong> மற்றும் <strong>${metrics.totalXp.toLocaleString()} தர்ம XP</strong> புள்ளிகளுடன் தேர்ச்சி நிலை எய்தியுள்ளார் என வித்யா பீடத்தால் சான்றளிக்கப்படுகிறது.
  `;

  return `
    <div class="diploma-outer-wrap">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:8px;">
        <span style="color:#94a3b8; font-size:0.85rem;">தரம் ${grade} (${courseCode}) — இணைய வேதப் பள்ளிப் பட்டயச் சான்றிதழ்</span>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button type="button" class="gkd-mode-tab" onclick="editStudentName()" style="font-size:0.82rem; padding:6px 14px !important;">
            ✍️ மாணவர் பெயர் மாற்றுக
          </button>
          <button type="button" class="gkd-mode-tab active" onclick="printGradeDiploma()" style="font-size:0.82rem; padding:6px 16px !important;">
            🖨️ சான்றிதழ் அச்சிடுக / PDF சேமிக்க
          </button>
        </div>
      </div>

      <article class="diploma-certificate-shell" id="gradeDiplomaShell">
        <div class="diploma-top-emblem">ॐ</div>
        <div class="diploma-inst-name">குரு குல தேசம் • வித்யா குடீரம் இணைய வேதப் பள்ளி</div>
        <div class="diploma-inst-sub">Guru Kula Desam — Vidya Kuteeram Online Vedic School</div>

        <h1 class="diploma-cert-title">சதுர்நெறித் தர நிறைவுப் பட்டயச் சான்றிதழ்</h1>
        <div class="diploma-citation-intro">Certificate of Curricular Completion • Course ${courseCode} (4 Vedic Neris • 56 Lessons • 4 Credits)</div>

        <div>இப்பட்டயம் பெருமதிப்பிற்குரிய மாணவர்</div>
        <div class="diploma-student-name-box" id="diplomaStudentNameText">${escapeNoteHtml(studentName)}</div>
        <div>அவர்களுக்கு நல்லாசியுடன் வழங்கப்படுகிறது.</div>

        <div class="diploma-citation-body">
          ${diplomaBody}
        </div>

        <div class="diploma-seal-row">
          <div class="diploma-sign-col">
            <div style="font-family:'Mukta Malar', serif; font-size:1.1rem; color:var(--gold); font-weight:700;">ஆசிரம ஆச்சார்யர்</div>
            <div class="diploma-sign-line"></div>
            <div class="diploma-sign-label">குருகுல தலைமை ஆச்சார்யர்</div>
          </div>

          <div class="diploma-seal-stamp">
            <span>ॐ</span>
            <span>வித்யா பீடம்</span>
            <span>தர்ம முத்திரை</span>
          </div>

          <div class="diploma-sign-col">
            <div style="font-size:0.92rem; color:#cbd5e1; font-weight:700;">${escapeNoteHtml(studentId)}</div>
            <div class="diploma-sign-line"></div>
            <div class="diploma-sign-label">மாணவர் எண் &amp; பாடக் குறியீடு: ${courseCode}</div>
          </div>
        </div>
      </article>
    </div>
  `;
}

window.toggleWeekChapterCompletion = function(grade, bookKey, subNum, lessonIdx) {
  toggleBookChapterCompletion(grade, bookKey, subNum, lessonIdx || 1);
};

window.openClassroomChapter = function(bookKey, subNum, lessonIdx) {
  switchClassroomTab('classwork');
  currentBook = normalizeBookKey(bookKey);
  currentChapter = subNum || 1;
  currentSubLesson = lessonIdx || 1;
  currentLessonPart = 1;
  currentStoryPage = 1;
  renderBookShelfTabs();
  updateUrlParams();
  renderCurrentBook();
  const area = document.getElementById('booksShelfTabs') || document.getElementById('activeChapterReadingArea');
  if (area) {
    area.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
};

window.editStudentName = function() {
  const current = localStorage.getItem('gkd_student_name') || 'மாணவர்';
  const newName = prompt('உங்கள் பெயரை உள்ளிடவும் (Enter Student Name):', current);
  if (newName && newName.trim().length > 0) {
    const clean = newName.trim();
    localStorage.setItem('gkd_student_name', clean);
    if (window.GkdSchoolProfile && typeof window.GkdSchoolProfile.saveProfile === 'function') {
      window.GkdSchoolProfile.saveProfile({ studentName: clean });
    }
    const stripNameEl = document.getElementById('stripUserName');
    if (stripNameEl) stripNameEl.innerText = clean;
    const classStudentEl = document.getElementById('classroomStudentNameText');
    if (classStudentEl) classStudentEl.innerText = clean;
    const diplomaNameEl = document.getElementById('diplomaStudentNameText');
    if (diplomaNameEl) diplomaNameEl.innerText = clean;
    if (typeof window.showToast === 'function') {
      window.showToast(`மாணவர் பெயர் "${clean}" என புதுப்பிக்கப்பட்டது.`);
    }
  }
};

window.printGradeDiploma = function() {
  document.body.classList.add('printing-diploma');
  window.print();
  setTimeout(() => {
    document.body.classList.remove('printing-diploma');
  }, 1000);
};

document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('activeChapterReadingArea')) {
    initBookReader();
  }
});


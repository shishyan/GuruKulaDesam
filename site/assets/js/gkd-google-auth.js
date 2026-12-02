/**
 * Guru Kula Desam — Google / Gmail Sign-Up, Sign-In & Google Drive AppData Cloud Sync
 * ===================================================================================
 * Provides:
 *   1. Official Google Identity Services (GIS `accounts.google.com/gsi/client`) One-Tap &
 *      "Continue with Google / Gmail" OAuth 2.0 Sign-Up & Sign-In (`openid email profile`).
 *   2. Optional Private Google Drive `appDataFolder` Cloud Backup & Cross-Device Progress Sync
 *      (`https://www.googleapis.com/auth/drive.appdata` — invisible app-only container in the
 *      student's own Google Drive; zero server database needed, 100% student-owned privacy).
 *   3. Multi-Account Gmail Session Switcher & Instant Gmail Profile Sign-Up/Sign-In fallback
 *      (remembers multiple family/sibling accounts on the same device and derives a deterministic
 *      `GKD-STU-XXXXXX` Student ID from the Gmail address or Google `sub` identifier).
 *   4. Universal Top-Navigation Account Pill + Clean Auth Modal across all 42 pages!
 */
(function () {
  'use strict';

  var DEFAULT_GOOGLE_WEB_CLIENT_ID = ''; // Set once Web OAuth Client ID is created, or override via localStorage `gkd_google_client_id` / window.GKD_GOOGLE_CLIENT_ID
  var CLIENT_ID_STORAGE_KEY = 'gkd_google_client_id';
  var ACCOUNTS_VAULT_KEY = 'gkd_gmail_accounts_vault_v1';
  var ACTIVE_EMAIL_KEY = 'gkd_active_gmail_v1';
  var DRIVE_SYNC_FILENAME = 'gurukuladesam_school_progress_v1.json';

  var gisScriptLoading = false;
  var gisScriptReady = false;
  var activeAccessToken = '';
  var tokenClient = null;

  function getConfiguredClientId() {
    if (typeof window.GKD_GOOGLE_CLIENT_ID === 'string' && window.GKD_GOOGLE_CLIENT_ID.indexOf('.apps.googleusercontent.com') > 0) {
      return window.GKD_GOOGLE_CLIENT_ID.trim();
    }
    var meta = document.querySelector('meta[name="gkd-google-signin-client_id"]');
    if (meta && meta.content && meta.content.indexOf('.apps.googleusercontent.com') > 0) {
      return meta.content.trim();
    }
    try {
      var saved = localStorage.getItem(CLIENT_ID_STORAGE_KEY) || '';
      if (saved.indexOf('.apps.googleusercontent.com') > 0) return saved.trim();
    } catch (e) {}
    return DEFAULT_GOOGLE_WEB_CLIENT_ID;
  }

  function setConfiguredClientId(clientId) {
    var clean = String(clientId || '').trim();
    try {
      if (clean) {
        localStorage.setItem(CLIENT_ID_STORAGE_KEY, clean);
      } else {
        localStorage.removeItem(CLIENT_ID_STORAGE_KEY);
      }
    } catch (e) {}
    tokenClient = null;
    return clean;
  }

  function decodeJwtPayload(jwt) {
    try {
      var parts = String(jwt || '').split('.');
      if (parts.length < 2) return null;
      var base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
      while (base64.length % 4 !== 0) base64 += '=';
      var binary = atob(base64);
      var bytes = new Uint8Array(binary.length);
      for (var i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
      var jsonStr = new TextDecoder('utf-8').decode(bytes);
      return JSON.parse(jsonStr);
    } catch (e) {
      return null;
    }
  }

  function computeDeterministicId(seed) {
    if (window.GkdSchoolProfile && typeof window.GkdSchoolProfile.deterministicStudentIdFromSeed === 'function') {
      return window.GkdSchoolProfile.deterministicStudentIdFromSeed(seed);
    }
    var chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    var h = 2166136261;
    var s = String(seed || '').toLowerCase().trim();
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    var code = '';
    for (var j = 0; j < 6; j++) {
      code += chars.charAt(((h >>> (j * 4)) & 31) % chars.length);
    }
    return 'GKD-STU-' + code;
  }

  function loadAccountsVault() {
    try {
      var raw = localStorage.getItem(ACCOUNTS_VAULT_KEY);
      var parsed = raw ? JSON.parse(raw) : {};
      return (parsed && typeof parsed === 'object') ? parsed : {};
    } catch (e) {
      return {};
    }
  }

  function saveAccountsVault(vault) {
    try {
      localStorage.setItem(ACCOUNTS_VAULT_KEY, JSON.stringify(vault || {}));
    } catch (e) {}
  }

  function snapshotCurrentProgressMap() {
    var map = {};
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (
          k &&
          k !== ACCOUNTS_VAULT_KEY &&
          k !== ACTIVE_EMAIL_KEY &&
          k !== CLIENT_ID_STORAGE_KEY &&
          (k.indexOf('gkd_completed_') === 0 ||
            k.indexOf('gkd_quiz_') === 0 ||
            k.indexOf('gkd_note_') === 0 ||
            k === 'gkd_school_enrollment_v1' ||
            k === 'gkd_student_name')
        ) {
          map[k] = localStorage.getItem(k);
        }
      }
    } catch (e) {}
    return map;
  }

  function clearActiveLearningKeys() {
    try {
      var keysToRemove = [];
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (
          k &&
          (k.indexOf('gkd_completed_') === 0 ||
            k.indexOf('gkd_quiz_') === 0 ||
            k.indexOf('gkd_note_') === 0 ||
            k === 'gkd_school_enrollment_v1' ||
            k === 'gkd_student_name')
        ) {
          keysToRemove.push(k);
        }
      }
      keysToRemove.forEach(function (k) {
        localStorage.removeItem(k);
      });
    } catch (e) {}
  }

  function persistActiveAccountToVault() {
    try {
      var activeEmail = (localStorage.getItem(ACTIVE_EMAIL_KEY) || '').toLowerCase().trim();
      if (!activeEmail) return;
      var vault = loadAccountsVault();
      var rawProf = localStorage.getItem('gkd_school_enrollment_v1');
      var prof = rawProf ? JSON.parse(rawProf) : {};
      vault[activeEmail] = {
        email: activeEmail,
        studentName: prof.studentName || localStorage.getItem('gkd_student_name') || activeEmail.split('@')[0],
        studentId: prof.studentId || computeDeterministicId(activeEmail),
        avatarUrl: prof.avatarUrl || '',
        emailVerified: Boolean(prof.emailVerified),
        enrolledGrade: prof.enrolledGrade || 1,
        enrolledCourseCode: prof.enrolledCourseCode || 'GKD-101',
        updatedAt: new Date().toISOString(),
        storageMap: snapshotCurrentProgressMap()
      };
      saveAccountsVault(vault);
    } catch (e) {}
  }

  function applyGmailIdentity(userInfo, options) {
    var opts = options || {};
    var email = String(userInfo.email || '').trim().toLowerCase();
    if (!email || email.indexOf('@') < 1) {
      throw new Error('சரியான Gmail / மின்னஞ்சல் முகவரியை உள்ளிடவும்.');
    }

    // Save outgoing user's progress into multi-account vault before switching if different email
    var prevEmail = '';
    try {
      prevEmail = (localStorage.getItem(ACTIVE_EMAIL_KEY) || '').toLowerCase().trim();
    } catch (e) {}
    if (prevEmail && prevEmail !== email) {
      persistActiveAccountToVault();
      clearActiveLearningKeys();
    }

    // Restore returning user's vault progress if available
    var vault = loadAccountsVault();
    var existingEntry = vault[email] || null;
    if (existingEntry && existingEntry.storageMap && prevEmail && prevEmail !== email) {
      Object.keys(existingEntry.storageMap).forEach(function (k) {
        try {
          localStorage.setItem(k, existingEntry.storageMap[k]);
        } catch (e) {}
      });
    }

    var currentProf = {};
    if (window.GkdSchoolProfile && typeof window.GkdSchoolProfile.getProfile === 'function') {
      currentProf = window.GkdSchoolProfile.getProfile();
    } else {
      try {
        currentProf = JSON.parse(localStorage.getItem('gkd_school_enrollment_v1') || '{}');
      } catch (e) {
        currentProf = {};
      }
    }

    var displayName = String(
      userInfo.name ||
      (existingEntry && existingEntry.studentName) ||
      (prevEmail === email ? currentProf.studentName : '') ||
      email.split('@')[0]
    ).trim();

    var seed = userInfo.sub || email;
    var deterministicId = computeDeterministicId(seed);
    var enrolledGrade = opts.enrolledGrade || (existingEntry && existingEntry.enrolledGrade) || currentProf.enrolledGrade || 1;

    var patch = {
      studentId: deterministicId,
      studentName: displayName,
      email: email,
      emailVerified: Boolean(userInfo.email_verified),
      avatarUrl: String(userInfo.picture || (existingEntry && existingEntry.avatarUrl) || ''),
      authProvider: 'google',
      googleSub: String(userInfo.sub || currentProf.googleSub || ''),
      enrolledGrade: enrolledGrade,
      enrolledStatus: 'ACTIVE'
    };
    if (opts.ageBand) patch.ageBand = opts.ageBand;
    if (opts.studyTrack) patch.studyTrack = opts.studyTrack;
    if (opts.preferredSlot) patch.preferredSlot = opts.preferredSlot;
    if (opts.parentOrMentorName !== undefined) patch.parentOrMentorName = opts.parentOrMentorName;

    try {
      localStorage.setItem(ACTIVE_EMAIL_KEY, email);
      localStorage.setItem('gkd_student_name', displayName);
    } catch (e) {}

    var savedProf = patch;
    if (window.GkdSchoolProfile && typeof window.GkdSchoolProfile.saveProfile === 'function') {
      savedProf = window.GkdSchoolProfile.saveProfile(patch);
    } else {
      try {
        localStorage.setItem('gkd_school_enrollment_v1', JSON.stringify(Object.assign({}, currentProf, patch)));
      } catch (e) {}
    }

    persistActiveAccountToVault();
    refreshAllAuthWidgets();
    window.dispatchEvent(new CustomEvent('gkd:auth-changed', { detail: savedProf }));
    return savedProf;
  }

  function signOutGmail() {
    persistActiveAccountToVault();
    var currentEmail = '';
    try {
      currentEmail = localStorage.getItem(ACTIVE_EMAIL_KEY) || '';
      localStorage.removeItem(ACTIVE_EMAIL_KEY);
    } catch (e) {}
    activeAccessToken = '';
    if (window.google && window.google.accounts && window.google.accounts.id) {
      try {
        window.google.accounts.id.disableAutoSelect();
        if (currentEmail) window.google.accounts.id.revoke(currentEmail, function () {});
      } catch (e) {}
    }
    clearActiveLearningKeys();
    refreshAllAuthWidgets();
    window.dispatchEvent(new CustomEvent('gkd:auth-changed', { detail: null }));
  }

  function getSignedInUser() {
    try {
      var activeEmail = (localStorage.getItem(ACTIVE_EMAIL_KEY) || '').trim().toLowerCase();
      var raw = localStorage.getItem('gkd_school_enrollment_v1');
      var prof = raw ? JSON.parse(raw) : null;
      if (prof && (prof.email || activeEmail)) {
        return Object.assign({}, prof, { email: prof.email || activeEmail });
      }
    } catch (e) {}
    return null;
  }

  function getSavedAccountsList() {
    var vault = loadAccountsVault();
    return Object.keys(vault).map(function (k) {
      return vault[k];
    }).sort(function (a, b) {
      return String(b.updatedAt || '').localeCompare(String(a.updatedAt || ''));
    });
  }

  // =========================================================================
  // GOOGLE IDENTITY SERVICES (GIS) LOADER & OAUTH FLOWS
  // =========================================================================

  function loadGisSdk(callback) {
    if (window.google && window.google.accounts) {
      gisScriptReady = true;
      if (callback) callback(true);
      return;
    }
    if (gisScriptLoading) {
      var poll = setInterval(function () {
        if (window.google && window.google.accounts) {
          clearInterval(poll);
          gisScriptReady = true;
          if (callback) callback(true);
        }
      }, 120);
      setTimeout(function () { clearInterval(poll); }, 8000);
      return;
    }
    gisScriptLoading = true;
    var s = document.createElement('script');
    s.src = 'https://accounts.google.com/gsi/client';
    s.async = true;
    s.defer = true;
    s.onload = function () {
      gisScriptReady = true;
      gisScriptLoading = false;
      if (callback) callback(true);
    };
    s.onerror = function () {
      gisScriptLoading = false;
      if (callback) callback(false);
    };
    document.head.appendChild(s);
  }

  function handleGoogleCredentialResponse(response) {
    if (!response || !response.credential) return;
    var payload = decodeJwtPayload(response.credential);
    if (!payload || !payload.email) return;
    var prof = applyGmailIdentity({
      email: payload.email,
      name: payload.name || payload.given_name || '',
      picture: payload.picture || '',
      sub: payload.sub || '',
      email_verified: Boolean(payload.email_verified)
    });
    closeGkdAuthModal();
    notifyAuthToast('✓ Google கணக்கு இணைக்கப்பட்டது: ' + prof.email + ' (' + prof.studentId + ')');
  }

  function triggerGooglePopupSignIn(withDriveSync) {
    var clientId = getConfiguredClientId();
    if (!clientId) {
      openGkdAuthModal('gmail');
      return;
    }
    loadGisSdk(function (ok) {
      if (!ok || !window.google || !window.google.accounts || !window.google.accounts.oauth2) {
        openGkdAuthModal('gmail');
        return;
      }
      var scopes = 'openid email profile' + (withDriveSync ? ' https://www.googleapis.com/auth/drive.appdata' : '');
      tokenClient = window.google.accounts.oauth2.initTokenClient({
        client_id: clientId,
        scope: scopes,
        callback: function (tokenResp) {
          if (!tokenResp || tokenResp.error || !tokenResp.access_token) {
            return;
          }
          activeAccessToken = tokenResp.access_token;
          fetch('https://www.googleapis.com/oauth2/v3/userinfo', {
            headers: { Authorization: 'Bearer ' + activeAccessToken }
          })
            .then(function (r) { return r.json(); })
            .then(function (uInfo) {
              if (uInfo && uInfo.email) {
                var prof = applyGmailIdentity(uInfo);
                closeGkdAuthModal();
                if (withDriveSync) {
                  syncProgressWithGoogleDrive(activeAccessToken);
                } else {
                  notifyAuthToast('✓ Google கணக்கு வழியே உள்நுழைந்தீர்கள்: ' + prof.email);
                }
              }
            })
            .catch(function () {});
        }
      });
      tokenClient.requestAccessToken({ prompt: 'select_account' });
    });
  }

  // =========================================================================
  // PRIVATE GOOGLE DRIVE `appDataFolder` CLOUD SYNC (OPTIONAL, ZERO BACKEND)
  // =========================================================================

  function syncProgressWithGoogleDrive(tokenOverride) {
    var token = tokenOverride || activeAccessToken;
    if (!token) {
      triggerGooglePopupSignIn(true);
      return;
    }
    notifyAuthToast('☁️ Google Drive-உடன் உங்கள் பாட முன்னேற்றம் ஒத்திசைக்கப்படுகிறது...');
    fetch(
      "https://www.googleapis.com/drive/v3/files?spaces=appDataFolder&q=name='" + DRIVE_SYNC_FILENAME + "' and trashed=false&fields=files(id,name,modifiedTime)",
      { headers: { Authorization: 'Bearer ' + token } }
    )
      .then(function (r) { return r.json(); })
      .then(function (listData) {
        var files = (listData && listData.files) || [];
        if (files.length > 0) {
          var fileId = files[0].id;
          return fetch('https://www.googleapis.com/drive/v3/files/' + fileId + '?alt=media', {
            headers: { Authorization: 'Bearer ' + token }
          })
            .then(function (r) { return r.json(); })
            .then(function (remoteBackup) {
              if (remoteBackup && remoteBackup.localStorageData && window.GkdSchoolProfile) {
                // Merge remote completed lessons/notes into local without losing local completions
                Object.keys(remoteBackup.localStorageData).forEach(function (k) {
                  if (k.indexOf('gkd_completed_') === 0 || k.indexOf('gkd_quiz_') === 0) {
                    if (remoteBackup.localStorageData[k] === 'true') {
                      try { localStorage.setItem(k, 'true'); } catch (e) {}
                    }
                  } else if (k.indexOf('gkd_note_') === 0 && !localStorage.getItem(k)) {
                    try { localStorage.setItem(k, remoteBackup.localStorageData[k]); } catch (e) {}
                  }
                });
              }
              return uploadBackupToDriveAppData(token, fileId);
            });
        }
        return uploadBackupToDriveAppData(token, null);
      })
      .then(function () {
        if (window.GkdSchoolProfile) {
          window.GkdSchoolProfile.saveProfile({ lastCloudSyncAt: new Date().toISOString() });
        }
        persistActiveAccountToVault();
        refreshAllAuthWidgets();
        notifyAuthToast('☁️ ✓ Google Drive-இல் உங்கள் கற்றல் முன்னேற்றம் பாதுகாப்பாகச் சேமிக்கப்பட்டது!');
      })
      .catch(function () {
        notifyAuthToast('⚠️ Google Drive ஒத்திசைவில் தற்காலிகத் தடை. JSON காப்பு எப்போதும் தயாராக உள்ளது.');
      });
  }

  function uploadBackupToDriveAppData(token, existingFileId) {
    var payload = window.GkdSchoolProfile && window.GkdSchoolProfile.buildBackupPayload
      ? window.GkdSchoolProfile.buildBackupPayload()
      : { profile: getSignedInUser(), localStorageData: snapshotCurrentProgressMap() };

    var boundary = 'gkd_drive_sync_' + Date.now();
    var metadata = existingFileId
      ? { name: DRIVE_SYNC_FILENAME, mimeType: 'application/json' }
      : { name: DRIVE_SYNC_FILENAME, parents: ['appDataFolder'], mimeType: 'application/json' };

    var multipartBody =
      '--' + boundary + '\r\n' +
      'Content-Type: application/json; charset=UTF-8\r\n\r\n' +
      JSON.stringify(metadata) + '\r\n' +
      '--' + boundary + '\r\n' +
      'Content-Type: application/json; charset=UTF-8\r\n\r\n' +
      JSON.stringify(payload) + '\r\n' +
      '--' + boundary + '--';

    var url = existingFileId
      ? 'https://www.googleapis.com/upload/drive/v3/files/' + existingFileId + '?uploadType=multipart'
      : 'https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart';

    return fetch(url, {
      method: existingFileId ? 'PATCH' : 'POST',
      headers: {
        Authorization: 'Bearer ' + token,
        'Content-Type': 'multipart/related; boundary=' + boundary
      },
      body: multipartBody
    }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  // =========================================================================
  // UI WIDGETS: GLOBAL NAV PILL, AUTH MODAL & INLINE GOOGLE BUTTONS
  // =========================================================================

  function escapeAttr(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function googleGLogoSvg(size) {
    var px = size || 18;
    return (
      '<svg width="' + px + '" height="' + px + '" viewBox="0 0 48 48" style="flex-shrink:0; display:block;">' +
        '<path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>' +
        '<path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>' +
        '<path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>' +
        '<path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>' +
      '</svg>'
    );
  }

  function injectAuthStyles() {
    if (document.getElementById('gkdGoogleAuthStyles')) return;
    var st = document.createElement('style');
    st.id = 'gkdGoogleAuthStyles';
    st.textContent =
      'html body .gkd-nav-auth-btn {' +
        'display:inline-flex !important; align-items:center !important; gap:7px !important;' +
        'background:rgba(15, 23, 42, 0.92) !important; border:1px solid rgba(255,255,255,0.18) !important;' +
        'color:#f8fafc !important; padding:6px 13px !important; border-radius:999px !important;' +
        'font-family:inherit !important; font-size:0.81rem !important; font-weight:700 !important;' +
        'cursor:pointer !important; transition:all 0.18s ease !important; text-decoration:none !important;' +
      '}' +
      'html body .gkd-nav-auth-btn:hover { border-color:#fbbf24 !important; background:rgba(30,41,59,0.95) !important; }' +
      'html body .gkd-nav-auth-btn.signed-in { border-color:rgba(52,211,153,0.5) !important; background:rgba(6, 36, 34, 0.85) !important; }' +
      'html body .gkd-google-cta-btn {' +
        'display:inline-flex !important; align-items:center !important; justify-content:center !important; gap:10px !important;' +
        'width:100%; padding:10px 16px !important; border-radius:11px !important;' +
        'background:#ffffff !important; color:#0f172a !important; border:1px solid #e2e8f0 !important;' +
        'font-family:inherit !important; font-size:0.88rem !important; font-weight:800 !important;' +
        'cursor:pointer !important; box-shadow:0 4px 14px rgba(0,0,0,0.28) !important; transition:transform 0.15s ease !important;' +
      '}' +
      'html body .gkd-google-cta-btn:hover { transform:translateY(-1px); background:#f8fafc !important; }' +
      'html body #gkdAuthModalOverlay {' +
        'display:none; position:fixed; inset:0; z-index:4200; background:rgba(4, 8, 15, 0.86);' +
        'backdrop-filter:blur(8px); -webkit-backdrop-filter:blur(8px); align-items:center; justify-content:center; padding:18px;' +
      '}' +
      'html body #gkdAuthModalOverlay.open { display:flex !important; }' +
      'html body .gkd-auth-modal-card {' +
        'width:100%; max-width:460px; background:linear-gradient(155deg, rgba(13, 25, 42, 0.98), rgba(7, 14, 24, 0.99)) !important;' +
        'border:1px solid rgba(251, 191, 36, 0.42) !important; border-radius:20px !important; padding:22px 24px !important;' +
        'box-shadow:0 24px 60px rgba(0,0,0,0.8) !important; color:#f8fafc !important;' +
      '}' +
      'html body .gkd-auth-input {' +
        'width:100%; box-sizing:border-box; background:rgba(15, 23, 42, 0.95) !important;' +
        'border:1px solid rgba(255,255,255,0.18) !important; color:#ffffff !important;' +
        'padding:9px 12px !important; border-radius:10px !important; font-family:inherit; font-size:0.86rem;' +
      '}' +
      'html body .gkd-auth-input:focus { outline:none; border-color:#fbbf24 !important; }';
    document.head.appendChild(st);
  }

  function ensureNavAuthPill() {
    var navInner = document.querySelector('.gkd-site-nav-inner');
    if (!navInner) return;
    if (document.getElementById('gkdNavAuthBtn')) return;

    var cta = navInner.querySelector('.gkd-nav-cta');
    var wrap = document.createElement('div');
    wrap.style.cssText = 'display:inline-flex; align-items:center; gap:8px; flex-wrap:wrap;';

    var authBtn = document.createElement('button');
    authBtn.type = 'button';
    authBtn.id = 'gkdNavAuthBtn';
    authBtn.className = 'gkd-nav-auth-btn';
    authBtn.onclick = function () { openGkdAuthModal(); };

    if (cta && cta.parentNode === navInner) {
      navInner.insertBefore(wrap, cta);
      wrap.appendChild(authBtn);
      wrap.appendChild(cta);
    } else {
      wrap.appendChild(authBtn);
      navInner.appendChild(wrap);
    }
  }

  function renderNavAuthPill() {
    var btn = document.getElementById('gkdNavAuthBtn');
    if (!btn) return;
    var user = getSignedInUser();
    if (user && user.email) {
      btn.classList.add('signed-in');
      var shortName = (user.studentName || user.email.split('@')[0]).slice(0, 14);
      var avatarHtml = user.avatarUrl
        ? '<img src="' + escapeAttr(user.avatarUrl) + '" alt="" style="width:20px; height:20px; border-radius:50%; object-fit:cover;">'
        : '<span style="width:20px; height:20px; border-radius:50%; background:#10b981; color:#041311; font-size:0.72rem; font-weight:900; display:inline-flex; align-items:center; justify-content:center;">' + escapeAttr(shortName.charAt(0).toUpperCase()) + '</span>';
      btn.innerHTML = avatarHtml + '<span>' + escapeAttr(shortName) + '</span>';
      btn.title = user.email + ' • ' + (user.studentId || '');
    } else {
      btn.classList.remove('signed-in');
      btn.innerHTML = googleGLogoSvg(15) + '<span>Gmail உள்நுழைவு</span>';
      btn.title = 'Gmail / Google வழியே மாணவர் பதிவு அல்லது உள்நுழைவு';
    }
  }

  function ensureAuthModalDom() {
    if (document.getElementById('gkdAuthModalOverlay')) return;
    var overlay = document.createElement('div');
    overlay.id = 'gkdAuthModalOverlay';
    overlay.className = 'no-print';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', 'Gmail மாணவர் உள்நுழைவு & பதிவு');
    overlay.onclick = function (e) {
      if (e.target === overlay) closeGkdAuthModal();
    };
    overlay.innerHTML = '<div class="gkd-auth-modal-card" id="gkdAuthModalCard"></div>';
    document.body.appendChild(overlay);
  }

  function renderAuthModalContent() {
    var card = document.getElementById('gkdAuthModalCard');
    if (!card) return;
    var user = getSignedInUser();
    var clientId = getConfiguredClientId();
    var savedAccounts = getSavedAccountsList();

    if (user && user.email) {
      var prog = (window.GkdSchoolProfile && window.GkdSchoolProfile.getProgressSummary)
        ? window.GkdSchoolProfile.getProgressSummary(user.enrolledGrade)
        : { gradeLessonsDone: 0, schoolLessonsDone: 0 };
      var otherAccounts = savedAccounts.filter(function (a) { return a.email !== user.email; });

      card.innerHTML =
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">' +
          '<div style="display:flex; align-items:center; gap:9px;">' +
            googleGLogoSvg(20) +
            '<strong style="font-size:1.04rem; color:#fde68a;">மாணவர் Gmail கணக்கு</strong>' +
          '</div>' +
          '<button type="button" onclick="window.GkdGoogleAuth.closeModal()" style="background:transparent; border:none; color:#94a3b8; font-size:1.15rem; cursor:pointer;">&#10005;</button>' +
        '</div>' +

        '<div style="background:rgba(15,23,42,0.85); border:1px solid rgba(52,211,153,0.38); border-radius:14px; padding:14px 16px; margin-bottom:14px;">' +
          '<div style="display:flex; align-items:center; gap:12px;">' +
            (user.avatarUrl
              ? '<img src="' + escapeAttr(user.avatarUrl) + '" alt="" style="width:44px; height:44px; border-radius:50%; border:2px solid #34d399;">'
              : '<div style="width:44px; height:44px; border-radius:50%; background:rgba(16,185,129,0.22); border:1px solid #34d399; color:#6ee7b7; font-size:1.2rem; font-weight:800; display:flex; align-items:center; justify-content:center;">' + escapeAttr((user.studentName || user.email).charAt(0).toUpperCase()) + '</div>') +
            '<div style="flex:1; min-width:0;">' +
              '<div style="font-weight:800; font-size:0.98rem; color:#fff;">' + escapeAttr(user.studentName) + '</div>' +
              '<div style="font-size:0.8rem; color:#93c5fd; word-break:break-all;">✉️ ' + escapeAttr(user.email) + (user.emailVerified ? ' <span style="color:#34d399;">✓ Verified</span>' : '') + '</div>' +
              '<div style="font-size:0.76rem; color:#fbbf24; font-family:monospace; margin-top:2px;">' + escapeAttr(user.studentId) + ' • ' + escapeAttr(user.enrolledCourseCode || 'GKD-101') + '</div>' +
            '</div>' +
          '</div>' +
          '<div style="margin-top:10px; padding-top:8px; border-top:1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; font-size:0.78rem; color:#cbd5e1;">' +
            '<span>நடப்பு வகுப்பு: <strong style="color:#5eead4;">' + prog.gradeLessonsDone + '/56</strong></span>' +
            '<span>பள்ளி மொத்தம்: <strong style="color:#fde68a;">' + prog.schoolLessonsDone + '/672</strong></span>' +
          '</div>' +
        '</div>' +

        '<div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:12px;">' +
          '<a href="' + (user.enrolledGrade === 'higher' ? 'higher-studies.html' : ('tharam-' + (user.enrolledGrade || 1) + '.html')) + '" class="gkd-mode-tab active" style="text-align:center; text-decoration:none; font-size:0.81rem;">🏛️ என் வகுப்பறை &rarr;</a>' +
          '<a href="admissions.html" class="gkd-mode-tab" style="text-align:center; text-decoration:none; font-size:0.81rem;">🪪 மாணவர் அட்டை</a>' +
          (clientId
            ? '<button type="button" class="gkd-mode-tab" style="grid-column:1 / -1; font-size:0.8rem; color:#7dd3fc !important; border-color:rgba(56,189,248,0.4) !important;" onclick="window.GkdGoogleAuth.syncDrive()">☁️ Google Drive-உடன் முன்னேற்றம் ஒத்திசைக்க</button>'
            : '') +
          '<button type="button" class="gkd-mode-tab" style="font-size:0.79rem;" onclick="if(window.GkdSchoolProfile)window.GkdSchoolProfile.exportBackupJson()">💾 JSON பதிவிறக்கு</button>' +
          '<button type="button" class="gkd-mode-tab" style="font-size:0.79rem; color:#fca5a5 !important; border-color:rgba(248,113,113,0.35) !important;" onclick="window.GkdGoogleAuth.signOut()">வெளியேறு (Sign Out)</button>' +
        '</div>' +

        (otherAccounts.length > 0
          ? '<div style="margin-top:8px; padding-top:10px; border-top:1px solid rgba(255,255,255,0.08);">' +
              '<div style="font-size:0.76rem; color:#94a3b8; margin-bottom:6px;">குடும்பத்தின் பிற மாணவர் கணக்குகளுக்கு மாறுக:</div>' +
              otherAccounts.slice(0, 3).map(function (acc) {
                return '<button type="button" onclick="window.GkdGoogleAuth.switchSavedAccount(\'' + escapeAttr(acc.email) + '\')" style="width:100%; text-align:left; background:rgba(15,23,42,0.7); border:1px solid rgba(255,255,255,0.1); border-radius:9px; padding:7px 10px; color:#e2e8f0; font-size:0.8rem; cursor:pointer; margin-bottom:5px; display:flex; justify-content:space-between;"><span>👤 ' + escapeAttr(acc.studentName) + ' (' + escapeAttr(acc.email) + ')</span><span style="color:#fbbf24;">மாறுக &rarr;</span></button>';
              }).join('') +
            '</div>'
          : '');
      return;
    }

    // Signed-out Sign-Up / Sign-In View
    var quickAccountsHtml = savedAccounts.length > 0 ? (
      '<div style="margin-bottom:12px;">' +
        '<div style="font-size:0.76rem; color:#94a3b8; margin-bottom:6px;">ஏற்கனவே இச்சாதனத்தில் பதிவு செய்த கணக்குகள் (1-Click Sign-In):</div>' +
        savedAccounts.slice(0, 3).map(function (acc) {
          return (
            '<button type="button" onclick="window.GkdGoogleAuth.switchSavedAccount(\'' + escapeAttr(acc.email) + '\')" style="width:100%; text-align:left; background:rgba(16,185,129,0.1); border:1px solid rgba(52,211,153,0.35); border-radius:10px; padding:8px 12px; color:#f8fafc; font-size:0.81rem; cursor:pointer; margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">' +
              '<span><strong>' + escapeAttr(acc.studentName) + '</strong> <span style="color:#93c5fd;">(' + escapeAttr(acc.email) + ')</span></span>' +
              '<span style="color:#6ee7b7; font-weight:800; font-size:0.76rem;">உள்நுழை &rarr;</span>' +
            '</button>'
          );
        }).join('') +
      '</div>'
    ) : '';

    card.innerHTML =
      '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">' +
        '<div style="display:flex; align-items:center; gap:9px;">' +
          googleGLogoSvg(20) +
          '<strong style="font-size:1.05rem; color:#fde68a;">Gmail மாணவர் பதிவு / உள்நுழைவு</strong>' +
        '</div>' +
        '<button type="button" onclick="window.GkdGoogleAuth.closeModal()" style="background:transparent; border:none; color:#94a3b8; font-size:1.15rem; cursor:pointer;">&#10005;</button>' +
      '</div>' +
      '<p style="color:#cbd5e1; font-size:0.82rem; line-height:1.5; margin:0 0 12px;">உங்கள் Gmail கணக்கைக் கொண்டு 100% இலவசமாகப் பள்ளிப் பதிவைத் தொடங்கலாம் அல்லது ஏற்கனவே பயின்ற முன்னேற்றத்தைத் தொடரலாம்.</p>' +

      (clientId
        ? '<div style="margin-bottom:12px;">' +
            '<div id="gkdModalGisBtnMount" style="display:flex; justify-content:center; margin-bottom:8px;"></div>' +
            '<button type="button" class="gkd-google-cta-btn" onclick="window.GkdGoogleAuth.signInWithGooglePopup(true)">' +
              googleGLogoSvg(18) +
              '<span>Continue with Google &amp; Drive Sync</span>' +
            '</button>' +
          '</div>' +
          '<div style="text-align:center; font-size:0.75rem; color:#64748b; margin:8px 0;">— அல்லது நேரடி Gmail பதிவு / உள்நுழைவு —</div>'
        : '') +

      quickAccountsHtml +

      '<form id="gkdGmailQuickForm" onsubmit="return window.GkdGoogleAuth.handleGmailFormSubmit(event)" style="display:flex; flex-direction:column; gap:10px;">' +
        '<div>' +
          '<label for="gkdModalEmail" style="display:block; font-size:0.78rem; font-weight:700; color:#fde68a; margin-bottom:4px;">Gmail முகவரி (Sign-Up / Sign-In) *</label>' +
          '<input type="email" id="gkdModalEmail" class="gkd-auth-input" placeholder="student.name@gmail.com" required autocomplete="email">' +
        '</div>' +
        '<div style="display:grid; grid-template-columns:1.1fr 0.9fr; gap:8px;">' +
          '<div>' +
            '<label for="gkdModalName" style="display:block; font-size:0.78rem; font-weight:700; color:#cbd5e1; margin-bottom:4px;">மாணவர் பெயர் *</label>' +
            '<input type="text" id="gkdModalName" class="gkd-auth-input" placeholder="செல்வன் / செல்வி பெயர்" required autocomplete="name">' +
          '</div>' +
          '<div>' +
            '<label for="gkdModalGrade" style="display:block; font-size:0.78rem; font-weight:700; color:#cbd5e1; margin-bottom:4px;">வகுப்பு</label>' +
            '<select id="gkdModalGrade" class="gkd-auth-input">' +
              Array.from({ length: 12 }, function (_, idx) {
                var g = idx + 1;
                return '<option value="' + g + '">தரம் ' + g + ' (GKD-' + (100 + g) + ')</option>';
              }).join('') +
              '<option value="higher">உயர்கல்வி (18+)</option>' +
            '</select>' +
          '</div>' +
        '</div>' +
        '<button type="submit" style="background:linear-gradient(135deg,#f59e0b,#d97706); color:#081018; border:none; border-radius:11px; padding:10px 16px; font-family:inherit; font-size:0.88rem; font-weight:800; cursor:pointer; display:flex; align-items:center; justify-content:center; gap:8px;">' +
          googleGLogoSvg(16) +
          '<span>Gmail கணக்குடன் உள்நுழை / பதிவு செய் &rarr;</span>' +
        '</button>' +
      '</form>' +

      '<details style="margin-top:12px; font-size:0.74rem; color:#64748b;">' +
        '<summary style="cursor:pointer; color:#94a3b8;">⚙️ ஆசிரம நிர்வாகி: Google OAuth Client ID அமைப்பு</summary>' +
        '<div style="margin-top:8px; display:flex; gap:6px;">' +
          '<input type="text" id="gkdAdminClientIdInput" class="gkd-auth-input" style="font-size:0.75rem; padding:6px 9px !important;" placeholder="xxxx.apps.googleusercontent.com" value="' + escapeAttr(clientId) + '">' +
          '<button type="button" onclick="window.GkdGoogleAuth.saveAdminClientId()" style="background:rgba(56,189,248,0.2); border:1px solid #38bdf8; color:#bae6fd; border-radius:8px; padding:5px 10px; font-size:0.75rem; font-weight:700; cursor:pointer; white-space:nowrap;">சேமி</button>' +
        '</div>' +
      '</details>';

    if (clientId) {
      loadGisSdk(function (ok) {
        var mount = document.getElementById('gkdModalGisBtnMount');
        if (ok && mount && window.google && window.google.accounts && window.google.accounts.id) {
          try {
            window.google.accounts.id.initialize({
              client_id: clientId,
              callback: handleGoogleCredentialResponse
            });
            window.google.accounts.id.renderButton(mount, {
              theme: 'filled_blue',
              size: 'large',
              shape: 'pill',
              text: 'continue_with',
              width: 320
            });
          } catch (e) {}
        }
      });
    }
  }

  function renderInlineAdmissionsAuthMount() {
    var mount = document.getElementById('gkdAdmissionsGoogleMount');
    if (!mount) return;
    var user = getSignedInUser();
    var clientId = getConfiguredClientId();

    if (user && user.email) {
      mount.innerHTML =
        '<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; padding:10px 13px; border-radius:12px; background:rgba(16,185,129,0.12); border:1px solid rgba(52,211,153,0.42); margin-bottom:12px;">' +
          '<div style="display:flex; align-items:center; gap:9px;">' +
            googleGLogoSvg(18) +
            '<div style="font-size:0.8rem;">' +
              '<div style="color:#ecfdf5; font-weight:800;">Gmail இணைக்கப்பட்டுள்ளது: ' + escapeAttr(user.email) + '</div>' +
              '<div style="color:#6ee7b7; font-size:0.73rem;">நிலையான மாணவர் எண்: ' + escapeAttr(user.studentId) + '</div>' +
            '</div>' +
          '</div>' +
          '<div style="display:flex; gap:6px;">' +
            (clientId ? '<button type="button" class="clean-pill" style="font-size:0.74rem; padding:4px 10px !important;" onclick="window.GkdGoogleAuth.syncDrive()">☁️ Drive Sync</button>' : '') +
            '<button type="button" class="clean-pill" style="font-size:0.74rem; padding:4px 10px !important;" onclick="window.GkdGoogleAuth.openModal()">கணக்கு மாற்றுக</button>' +
          '</div>' +
        '</div>';
      return;
    }

    mount.innerHTML =
      '<div style="padding:10px 12px; border-radius:12px; background:rgba(15,23,42,0.78); border:1px solid rgba(96,165,250,0.32); margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">' +
        '<div style="font-size:0.8rem; color:#e2e8f0;">' +
          '<strong style="color:#93c5fd;">விரைவு Gmail பதிவு / உள்நுழைவு:</strong> ஒரே கிளிக்கில் Gmail கணக்கை இணைக்கவும்.' +
        '</div>' +
        '<button type="button" onclick="' + (clientId ? 'window.GkdGoogleAuth.signInWithGooglePopup(false)' : 'window.GkdGoogleAuth.openModal()') + '" style="display:inline-flex; align-items:center; gap:8px; background:#ffffff; color:#0f172a; border:none; border-radius:999px; padding:7px 14px; font-family:inherit; font-size:0.8rem; font-weight:800; cursor:pointer; box-shadow:0 3px 10px rgba(0,0,0,0.3);">' +
          googleGLogoSvg(16) +
          '<span>Sign in / Sign up with Gmail</span>' +
        '</button>' +
      '</div>';
  }

  function refreshAllAuthWidgets() {
    renderNavAuthPill();
    renderInlineAdmissionsAuthMount();
    var overlay = document.getElementById('gkdAuthModalOverlay');
    if (overlay && overlay.classList.contains('open')) {
      renderAuthModalContent();
    }
  }

  function openGkdAuthModal() {
    injectAuthStyles();
    ensureAuthModalDom();
    renderAuthModalContent();
    var overlay = document.getElementById('gkdAuthModalOverlay');
    if (overlay) overlay.classList.add('open');
  }

  function closeGkdAuthModal() {
    var overlay = document.getElementById('gkdAuthModalOverlay');
    if (overlay) overlay.classList.remove('open');
  }

  function handleGmailFormSubmit(ev) {
    if (ev && ev.preventDefault) ev.preventDefault();
    var emailEl = document.getElementById('gkdModalEmail');
    var nameEl = document.getElementById('gkdModalName');
    var gradeEl = document.getElementById('gkdModalGrade');
    var email = emailEl ? emailEl.value.trim().toLowerCase() : '';
    var name = nameEl ? nameEl.value.trim() : '';
    var gradeVal = gradeEl ? gradeEl.value : '1';
    var enrolledGrade = gradeVal === 'higher' ? 'higher' : (parseInt(gradeVal, 10) || 1);

    if (!email || email.indexOf('@') < 1) return false;
    var prof = applyGmailIdentity(
      { email: email, name: name, email_verified: false },
      { enrolledGrade: enrolledGrade }
    );
    closeGkdAuthModal();
    notifyAuthToast('✓ Gmail கணக்கு இணைக்கப்பட்டது: ' + prof.email + ' (' + prof.studentId + ')');
    return false;
  }

  function switchSavedAccount(email) {
    var vault = loadAccountsVault();
    var entry = vault[String(email || '').toLowerCase().trim()];
    if (!entry) return;
    var prof = applyGmailIdentity(
      {
        email: entry.email,
        name: entry.studentName,
        picture: entry.avatarUrl || '',
        email_verified: Boolean(entry.emailVerified)
      },
      { enrolledGrade: entry.enrolledGrade }
    );
    closeGkdAuthModal();
    notifyAuthToast('✓ கணக்கு மாற்றப்பட்டது: ' + prof.studentName + ' (' + prof.email + ')');
  }

  function saveAdminClientId() {
    var inp = document.getElementById('gkdAdminClientIdInput');
    var val = inp ? inp.value.trim() : '';
    setConfiguredClientId(val);
    renderAuthModalContent();
    renderInlineAdmissionsAuthMount();
    notifyAuthToast(val ? '✓ Google OAuth Web Client ID சேமிக்கப்பட்டது!' : 'Google OAuth Client ID நீக்கப்பட்டது.');
  }

  function notifyAuthToast(msg) {
    if (typeof window.showToast === 'function') {
      window.showToast(msg);
      return;
    }
    var t = document.getElementById('gkdFloatingAuthToast');
    if (!t) {
      t = document.createElement('div');
      t.id = 'gkdFloatingAuthToast';
      t.style.cssText = 'position:fixed; bottom:20px; right:20px; z-index:4500; background:rgba(6,36,34,0.96); border:1px solid #34d399; color:#ecfdf5; padding:10px 16px; border-radius:12px; font-size:0.83rem; font-weight:700; box-shadow:0 12px 30px rgba(0,0,0,0.6); transition:opacity 0.25s ease;';
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.style.opacity = '1';
    t.style.display = 'block';
    clearTimeout(t._hideTimer);
    t._hideTimer = setTimeout(function () {
      t.style.opacity = '0';
      setTimeout(function () { t.style.display = 'none'; }, 260);
    }, 3200);
  }

  function initGoogleAuthEverywhere() {
    injectAuthStyles();
    ensureNavAuthPill();
    refreshAllAuthWidgets();

    // Auto-persist active user's vault whenever enrollment or lesson progress updates
    window.addEventListener('gkd:enrollment-updated', function () {
      persistActiveAccountToVault();
      renderNavAuthPill();
      renderInlineAdmissionsAuthMount();
    });
    window.addEventListener('beforeunload', persistActiveAccountToVault);

    // Initialize Google One-Tap silently if a Web Client ID is configured and user isn't signed in yet
    var clientId = getConfiguredClientId();
    if (clientId && !getSignedInUser()) {
      loadGisSdk(function (ok) {
        if (ok && window.google && window.google.accounts && window.google.accounts.id) {
          try {
            window.google.accounts.id.initialize({
              client_id: clientId,
              callback: handleGoogleCredentialResponse,
              cancel_on_tap_outside: true
            });
          } catch (e) {}
        }
      });
    }
  }

  window.GkdGoogleAuth = {
    getConfiguredClientId: getConfiguredClientId,
    setConfiguredClientId: setConfiguredClientId,
    getSignedInUser: getSignedInUser,
    getSavedAccountsList: getSavedAccountsList,
    applyGmailIdentity: applyGmailIdentity,
    signInWithGooglePopup: triggerGooglePopupSignIn,
    syncDrive: syncProgressWithGoogleDrive,
    signOut: signOutGmail,
    openModal: openGkdAuthModal,
    closeModal: closeGkdAuthModal,
    handleGmailFormSubmit: handleGmailFormSubmit,
    switchSavedAccount: switchSavedAccount,
    saveAdminClientId: saveAdminClientId,
    refreshUI: refreshAllAuthWidgets
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initGoogleAuthEverywhere);
  } else {
    initGoogleAuthEverywhere();
  }
})();

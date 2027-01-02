// Live Server Rapid Reload Guard (prevents infinite refresh loops from background file writers)
(function () {
  try {
    const RELOAD_KEY = 'gkd_last_reload_ts';
    const RELOAD_COUNT_KEY = 'gkd_rapid_reload_count';
    const now = Date.now();
    const lastReload = parseInt(sessionStorage.getItem(RELOAD_KEY) || '0', 10);
    let rapidCount = parseInt(sessionStorage.getItem(RELOAD_COUNT_KEY) || '0', 10);

    if (now - lastReload < 6000) {
      rapidCount++;
    } else {
      rapidCount = 0;
    }
    sessionStorage.setItem(RELOAD_KEY, now.toString());
    sessionStorage.setItem(RELOAD_COUNT_KEY, rapidCount.toString());

    // If page has reloaded 2+ times rapidly within 6 seconds, suppress WebSocket reload signals
    if (rapidCount >= 2) {
      console.warn('⚠️ [GKD Guard] Rapid reload loop detected from live-server or file watchers. Freezing WebSocket auto-reload.');
      const OriginalWebSocket = window.WebSocket;
      if (OriginalWebSocket) {
        window.WebSocket = function (url, protocols) {
          const ws = new OriginalWebSocket(url, protocols);
          const origAddEventListener = ws.addEventListener.bind(ws);

          ws.addEventListener = function (type, listener, options) {
            if (type === 'message') {
              const wrapped = function (event) {
                if (event && event.data === 'reload') {
                  const rCount = parseInt(sessionStorage.getItem(RELOAD_COUNT_KEY) || '0', 10);
                  if (rCount >= 2) {
                    console.warn('🛑 [GKD Guard] Suppressed Live Server reload signal to break infinite loop.');
                    return;
                  }
                }
                listener.call(this, event);
              };
              return origAddEventListener(type, wrapped, options);
            }
            return origAddEventListener(type, listener, options);
          };

          let userOnMessage = null;
          Object.defineProperty(ws, 'onmessage', {
            get() { return userOnMessage; },
            set(fn) {
              userOnMessage = fn;
              origAddEventListener('message', function (event) {
                if (event && event.data === 'reload') {
                  const rCount = parseInt(sessionStorage.getItem(RELOAD_COUNT_KEY) || '0', 10);
                  if (rCount >= 2) {
                    console.warn('🛑 [GKD Guard] Suppressed Live Server onmessage reload signal.');
                    return;
                  }
                }
                if (typeof fn === 'function') fn.call(ws, event);
              });
            }
          });

          return ws;
        };
      }
    }
  } catch (e) {
    // sessionStorage might be restricted in some browser contexts
  }
})();

// Modern Professional SVG Icon System
const GKD_ICONS = {
  home: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9.5z"/><polyline points="9 21 9 12 15 12 15 21"/></svg>',
  temple: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v3"/><path d="M7 5h10l-1.5 4H8.5L7 5z"/><path d="M5 9h14l-1.5 5H6.5L5 9z"/><path d="M3 14h18v7H3v-7z"/><path d="M10 21v-4a2 2 0 0 1 4 0v4"/></svg>',
  leaf: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 4 13a8.9 8.9 0 0 1 8.2-8.9 7 7 0 0 1 7.8 7.8A8.9 8.9 0 0 1 11 20z"/><path d="M12.5 4.5c.5 4.5-1 7.5-5 9.5"/></svg>',
  tree: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22v-8"/><path d="M12 14c-4 0-7-3-7-6a7 7 0 0 1 14 0c0 3-3 6-7 6z"/></svg>',
  om: '<svg class="gkd-icon gkd-om-icon" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M8.2 10.5c-.3-.7-.2-1.5.3-2.1.8-.9 2.2-.9 3 .1.4.5.5 1.2.2 1.8-.4.7-1.1 1.2-1.7 1.7.9.3 1.7.9 2 1.7.4 1.1 0 2.4-1 3.1-1.2.9-2.9.7-3.9-.4-.4-.5-.6-1.1-.6-1.7h1.4c0 .4.2.8.5 1 .6.5 1.5.4 2-.1.4-.4.5-1 .2-1.5-.4-.7-1.2-1-2-1v-1.2c.6 0 1.2-.2 1.5-.7.3-.4.3-.9 0-1.3-.4-.5-1.1-.6-1.6-.2-.3.2-.5.6-.5 1H8.2zm6.3-2.5c.8 0 1.5.5 1.8 1.2l-1.2.5c-.2-.4-.5-.6-.8-.6-.6 0-1 .4-1 1s.4 1 1 1c.5 0 .9-.3 1.1-.7l1.1.6c-.4.8-1.2 1.3-2.2 1.3-1.4 0-2.4-1-2.4-2.4 0-1.3 1-2.4 2.4-2.4zm1.5-1.5c.3 0 .5.2.5.5s-.2.5-.5.5-.5-.2-.5-.5.2-.5.5-.5z"/></svg>',
  trishul: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v20"/><path d="M12 6c-3.5 0-6 2.5-6 6v3h2v-3c0-2.5 1.8-4 4-4s4 1.5 4 4v3h2v-3c0-3.5-2.5-6-6-6z"/><path d="M9 16h6"/><polygon points="12 2 10.5 5 13.5 5 12 2" fill="currentColor"/></svg>',
  ganesha: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c-4 0-7 3.5-7 7.5 0 2.5 1.2 4.7 3 6l1 4.5h6l1-4.5c1.8-1.3 3-3.5 3-6C19 6.5 16 3 12 3z"/><path d="M12 9v5a1.5 1.5 0 0 1-3 0"/><circle cx="9" cy="8" r="1" fill="currentColor"/><circle cx="15" cy="8" r="1" fill="currentColor"/></svg>',
  vel: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22V9"/><path d="M12 2C9.5 5 7 8 7 11c0 3 2 4.5 5 5 3-.5 5-2 5-5 0-3-2.5-6-5-9z"/><line x1="9" y1="22" x2="15" y2="22"/></svg>',
  lotus: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4c-1.5 3-2 6-2 9 1 0 2-1 2-2 0 1 1 2 2 2 0-3-.5-6-2-9z"/><path d="M7 10c0 3 1.5 5 3 6-2 0-4-1.5-4.5-4 .5-.7 1-1.3 1.5-2z"/><path d="M17 10c0 3-1.5 5-3 6 2 0 4-1.5 4.5-4-.5-.7-1-1.3-1.5-2z"/><path d="M4 15c2 3 5 4 8 4s6-1 8-4c-2.5 0-4.5 1-8 1s-5.5-1-8-1z"/></svg>',
  chakra: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><line x1="12" y1="3" x2="12" y2="9"/><line x1="12" y1="15" x2="12" y2="21"/><line x1="3" y1="12" x2="9" y2="12"/><line x1="15" y1="12" x2="21" y2="12"/><line x1="5.6" y1="5.6" x2="9.9" y2="9.9"/><line x1="14.1" y1="14.1" x2="18.4" y2="18.4"/><line x1="18.4" y1="5.6" x2="14.1" y2="9.9"/><line x1="9.9" y1="14.1" x2="5.6" y2="18.4"/></svg>',
  music: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>',
  scroll: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H4a2 2 0 0 0-2 2v13a3 3 0 0 0 3 3h13a3 3 0 0 0 3-3V5a2 2 0 0 0-2-2h-7"/><path d="M19 18a3 3 0 0 0 0-6H6a2 2 0 0 0 0 4h12"/><line x1="8" y1="7" x2="14" y2="7"/><line x1="8" y1="11" x2="12" y2="11"/></svg>',
  flame: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2c1 3 3 4.5 4.5 7 1.5 2.5 1.5 5.5 0 8s-4 4-6.5 4c-3 0-5.5-2.5-5.5-6 0-3.5 2-6 4-8.5.5 1.5 1.5 2.5 2.5 2.5.5-2 .5-4.5 1-7z"/></svg>',
  crown: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 18h20v2H2z"/><path d="M3 18l2-11 5 5 4-7 4 7 5-5 2 11H3z"/></svg>',
  book: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>',
  target: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>',
  school: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c0 2 3 3 6 3s6-1 6-3v-5"/></svg>',
  grad: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c0 2 3 3 6 3s6-1 6-3v-5"/></svg>',
  science: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="2" fill="currentColor"/><ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(30 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(-30 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(90 12 12)"/></svg>',
  virtues: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.24 12.24a6 6 0 0 0-8.49-8.49L3 12.5V21h8.5z"/><line x1="16" y1="8" x2="2" y2="22"/><line x1="17.5" y1="15" x2="9" y2="15"/></svg>',
  clock: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
  play: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="5 3 19 12 5 21 5 3"/></svg>',
  search: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
  close: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
  fullscreen: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/></svg>',
  bulb: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M12 2a7 7 0 0 0-7 7c0 2.5 1.3 4.7 3.2 6H15.8c1.9-1.3 3.2-3.5 3.2-6a7 7 0 0 0-7-7z"/></svg>',
  pin: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
  pencil: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/></svg>',
  palette: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/><circle cx="6.5" cy="12.5" r=".5" fill="currentColor"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg>',
  check: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
  print: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>',
  chevronDown: '<svg class="gkd-icon gkd-sub-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
  chevronUp: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>',
  chevronRight: '<svg class="gkd-icon gkd-chevron-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>',
  deepam: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2c-.8 2-1.5 3.5-1.5 5a1.5 1.5 0 0 0 3 0c0-1.5-.7-3-1.5-5z" fill="currentColor"/><path d="M5 13c0 4 3 6 7 6s7-2 7-6H5z"/><path d="M10 19v2h4v-2"/></svg>',
  cinema: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2.18"/><line x1="7" y1="2" x2="7" y2="22"/><line x1="17" y1="2" x2="17" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/><line x1="2" y1="7" x2="7" y2="7"/><line x1="2" y1="17" x2="7" y2="17"/><line x1="17" y1="17" x2="22" y2="17"/><line x1="17" y1="7" x2="22" y2="7"/></svg>',
  mapPin: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
  bell: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
  question: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
  settings: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/></svg>',
  user: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
  external: '<svg class="gkd-icon gkd-external-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>',
  arrowRight: '<svg class="gkd-icon gkd-arrow-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
  arrowLeft: '<svg class="gkd-icon gkd-arrow-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>',
  arrowUp: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>',
  copy: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
  pranam: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 11V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2v3"/><path d="M14 10V4a2 2 0 0 0-2-2 2 2 0 0 0-2 2v6"/><path d="M10 10.5V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2v8"/><path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.83L7 15"/></svg>',
  headphone: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>',
  star: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
  starEmpty: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
  sound: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
  mute: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>',
  theme: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>'
};

// Global DOM Icon Hydrator
function hydrateModernIcons(root) {
  const container = root || document.body;
  if (!container) return;

  const emojiMap = {
    '🏛️': GKD_ICONS.temple, '🏛': GKD_ICONS.temple, '🏠': GKD_ICONS.home, '🏡': GKD_ICONS.home,
    '🌿': GKD_ICONS.leaf, '🌱': GKD_ICONS.leaf, '🍃': GKD_ICONS.leaf, '🌳': GKD_ICONS.tree,
    '🕉️': GKD_ICONS.om, '🕉': GKD_ICONS.om, 'ॐ': GKD_ICONS.om,
    '🎵': GKD_ICONS.music, '🎶': GKD_ICONS.music, '🎧': GKD_ICONS.headphone,
    '📜': GKD_ICONS.scroll, '✨': GKD_ICONS.flame, '🌟': GKD_ICONS.flame, '🔥': GKD_ICONS.flame,
    '👑': GKD_ICONS.crown, '⚜️': GKD_ICONS.crown, '⚜': GKD_ICONS.crown,
    '📖': GKD_ICONS.book, '📚': GKD_ICONS.book, '🎯': GKD_ICONS.target,
    '🏫': GKD_ICONS.school, '🎓': GKD_ICONS.grad, '🔬': GKD_ICONS.science,
    '🔤': GKD_ICONS.virtues, '⏰': GKD_ICONS.clock, '🔱': GKD_ICONS.trishul,
    '🐘': GKD_ICONS.ganesha, '🪶': GKD_ICONS.vel, '🌸': GKD_ICONS.lotus, '🌺': GKD_ICONS.lotus, '🪷': GKD_ICONS.lotus,
    '▶️': GKD_ICONS.play, '▶': GKD_ICONS.play, '🎬': GKD_ICONS.cinema, '📺': GKD_ICONS.cinema,
    '🔍': GKD_ICONS.search, '💡': GKD_ICONS.bulb, '📌': GKD_ICONS.pin,
    '✍️': GKD_ICONS.pencil, '✍': GKD_ICONS.pencil, '🎨': GKD_ICONS.palette,
    '✓': GKD_ICONS.check, '✔': GKD_ICONS.check, '✅': GKD_ICONS.check,
    '🖨️': GKD_ICONS.print, '🖨': GKD_ICONS.print, '🪔': GKD_ICONS.deepam,
    '📍': GKD_ICONS.mapPin, '⚙️': GKD_ICONS.settings, '⚙': GKD_ICONS.settings,
    '👤': GKD_ICONS.user, '🧑': GKD_ICONS.user, '❓': GKD_ICONS.question,
    '🏆': GKD_ICONS.star, '🎖': GKD_ICONS.star, '💎': GKD_ICONS.om,
    '🌍': GKD_ICONS.temple, '🌐': GKD_ICONS.temple, '🙏': GKD_ICONS.pranam,
    '📋': GKD_ICONS.copy, '🔔': GKD_ICONS.bell, '🔊': GKD_ICONS.sound, '🔕': GKD_ICONS.mute,
    '✕': GKD_ICONS.close, '✖': GKD_ICONS.close, '☰': '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>'
  };

  const targets = container.querySelectorAll('.strip-item-icon, .strip-sub-icon, .card-type, .badge, .btn-icon, .search-icon, .item-badge, .ashram-pedagogy-icon, .strip-dock-icon, .hb-icon, .context-tab-pill-icon, .dropdown-item-icon, .modal-box-icon');
  targets.forEach(el => {
    const txt = el.textContent.trim();
    if (emojiMap[txt]) {
      el.innerHTML = emojiMap[txt];
    }
  });
}


// Guru Kula Desam - Modern Video Portal Logic with Full Lyrics & Meaning Support
let currentFilter = 'all';
let currentNeriFilter = 'all';
let currentSubNeriFilter = 'all';
let currentAgeFilter = 'all';
let currentSearch = '';

const GKD_NERI_LABELS = {
  illara_neri: { ta: 'இல்லற நெறி', color: '#38bdf8' },
  dharma_neri: { ta: 'தர்ம நெறி', color: '#34d399' },
  bhakti_neri: { ta: 'பக்தி நெறி', color: '#fbbf24' },
  gnana_neri: { ta: 'ஞான நெறி', color: '#c084fc' }
};

function enrichItem(it) {
  if (!it) return it;
  const lookup = (window.GURUKULA_ITEMS_BY_ID && window.GURUKULA_ITEMS_BY_ID[it.id]) || {};
  const neri = it.neri || lookup.neri || '';
  return {
    ...lookup,
    ...it,
    neri: neri,
    neri_ta: it.neri_ta || lookup.neri_ta || (GKD_NERI_LABELS[neri] ? GKD_NERI_LABELS[neri].ta : ''),
    sub_neri: it.sub_neri || lookup.sub_neri || '',
    sub_neri_ta: it.sub_neri_ta || lookup.sub_neri_ta || '',
    age_band: it.age_band || lookup.age_band || '',
    age_label: it.age_label || lookup.age_label || '',
    author: it.author || lookup.author || '',
    source: it.source || lookup.source || '',
    lyrics: it.lyrics || lookup.lyrics || '',
    meaning: it.meaning || lookup.meaning || '',
    category: it.category || lookup.category || ''
  };
}

function initPage(itemsData) {
  if (Array.isArray(itemsData)) {
    window.pageItems = itemsData.map(enrichItem);
  } else {
    window.pageItems = [];
  }

  // Support direct URL parameters: ?q=..., ?v=..., ?id=..., ?age=..., ?sub=...
  try {
    const urlParams = new URLSearchParams(window.location.search);
    const qParam = urlParams.get('q');
    const vParam = urlParams.get('v') || urlParams.get('id');
    const ageParam = urlParams.get('age');
    const subParam = urlParams.get('sub');
    if (qParam) {
      currentSearch = qParam;
      const searchInputs = document.querySelectorAll('.search-box input, .context-search-input');
      searchInputs.forEach(inp => inp.value = qParam);
    }
    if (ageParam && !document.getElementById('ytAgePills')) {
      currentAgeFilter = ageParam;
    }
    if (subParam && !document.getElementById('ytSubNeriSelect')) {
      currentSubNeriFilter = subParam;
    }
    renderCards();
    if (vParam) {
      const match = window.pageItems.find(x => x.id === vParam) ||
                    (window.GURUKULA_ITEMS_BY_ID && window.GURUKULA_ITEMS_BY_ID[vParam]);
      if (match) {
        setTimeout(() => openPlayer(vParam, match.title), 250);
      }
    }
  } catch (err) {
    renderCards();
  }
}

function getFilteredItems() {
  if (!window.pageItems) return [];
  return window.pageItems.filter(it => {
    if (currentFilter !== 'all' && it.type !== currentFilter) return false;
    if (currentNeriFilter !== 'all' && it.neri !== currentNeriFilter) return false;
    if (currentSubNeriFilter !== 'all' && it.sub_neri !== currentSubNeriFilter) return false;
    if (currentAgeFilter !== 'all' && it.age_band !== currentAgeFilter) return false;
    if (currentSearch) {
      const q = currentSearch.toLowerCase();
      const titleMatch = (it.title || '').toLowerCase().includes(q);
      const idMatch = (it.id || '').toLowerCase().includes(q);
      const neriMatch = (it.neri_ta || '').toLowerCase().includes(q);
      const subMatch = (it.sub_neri_ta || '').toLowerCase().includes(q);
      const ageMatch = (it.age_label || '').toLowerCase().includes(q);
      const authorMatch = (it.author || '').toLowerCase().includes(q);
      const sourceMatch = (it.source || '').toLowerCase().includes(q);
      const lyricsMatch = (it.lyrics || '').toLowerCase().includes(q);
      const meaningMatch = (it.meaning || '').toLowerCase().includes(q);
      return titleMatch || idMatch || neriMatch || subMatch || ageMatch || authorMatch || sourceMatch || lyricsMatch || meaningMatch;
    }
    return true;
  });
}

function setNeriFilter(neriKey, btnEl) {
  currentNeriFilter = neriKey || 'all';
  document.querySelectorAll('.neri-filter-strip .filter-btn').forEach(b => b.classList.remove('active'));
  if (btnEl) btnEl.classList.add('active');
  renderCards();
}
window.setNeriFilter = setNeriFilter;

function setAgeFilter(ageKey, btnEl) {
  currentAgeFilter = ageKey || 'all';
  document.querySelectorAll('.age-filter-strip .filter-btn').forEach(b => b.classList.remove('active'));
  if (btnEl) btnEl.classList.add('active');
  renderCards();
}
window.setAgeFilter = setAgeFilter;

function setSubNeriFilter(subKey) {
  currentSubNeriFilter = subKey || 'all';
  renderCards();
}
window.setSubNeriFilter = setSubNeriFilter;

function escapeHtml(str) {
  if (!str) return '';
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

var GKD_CARDS_PER_PAGE = 6;
var gkdCurrentCardsPage = 1;
var gkdLastCardsSignature = '';

window.goToCardsPage = function(pg) {
  gkdCurrentCardsPage = pg;
  renderCards(window._gkdLastOverrideItems || undefined);
  const grid = document.getElementById('cardsGrid');
  if (grid) grid.scrollIntoView({ behavior: 'smooth', block: 'start' });
};

function renderCards(overrideItems) {
  window._gkdLastOverrideItems = Array.isArray(overrideItems) ? overrideItems : null;
  const items = Array.isArray(overrideItems) ? overrideItems.map(enrichItem) : getFilteredItems();
  const grid = document.getElementById('cardsGrid');
  const countBadge = document.getElementById('itemCountBadge');

  const sig = `${items.length}:${items[0] ? items[0].id : ''}:${items[items.length - 1] ? items[items.length - 1].id : ''}`;
  if (sig !== gkdLastCardsSignature) {
    gkdCurrentCardsPage = 1;
    gkdLastCardsSignature = sig;
  }

  if (countBadge) {
    countBadge.innerText = `காட்டப்படும் பாடல்கள்: ${items.length}`;
  }

  if (!grid) return;

  let pagerEl = document.getElementById('gkdCardsGridPager');
  if (items.length === 0) {
    grid.innerHTML = '<div style="grid-column: 1/-1; text-align: center; padding: 70px 20px; color: var(--text-muted); font-size: 1.15rem;">பொருத்தமான பாடல்கள் காணப்படவில்லை (No matching items found)</div>';
    if (pagerEl) pagerEl.innerHTML = '';
    return;
  }

  const totalPages = Math.max(1, Math.ceil(items.length / GKD_CARDS_PER_PAGE));
  if (gkdCurrentCardsPage < 1) gkdCurrentCardsPage = 1;
  if (gkdCurrentCardsPage > totalPages) gkdCurrentCardsPage = totalPages;
  const startIdx = (gkdCurrentCardsPage - 1) * GKD_CARDS_PER_PAGE;
  const pagedItems = items.slice(startIdx, startIdx + GKD_CARDS_PER_PAGE);

  grid.innerHTML = pagedItems.map(it => {
    const safeTitle = escapeHtml(it.title);
    const safeAuthor = escapeHtml(it.author);
    const safeSource = escapeHtml(it.source);
    const formattedLyrics = it.lyrics ? escapeHtml(it.lyrics).replace(/\\n/g, '<br>') : '';
    const safeMeaning = escapeHtml(it.meaning);
    const hasDetails = Boolean(it.lyrics || it.meaning || it.author);

    return `
    <div class="video-card" id="card-${it.id}" onclick="if(!event.target.closest('a, button')) openPlayer('${it.id}', '${safeTitle.replace(/'/g, "\\'")}')" style="cursor: pointer;">
      <div class="card-thumbnail" onclick="openPlayer('${it.id}', '${safeTitle.replace(/'/g, "\\'")}')">
        <img src="https://i.ytimg.com/vi/${it.id}/mqdefault.jpg" loading="lazy" alt="${safeTitle}">
        <span class="card-badge ${it.type === 'film' ? 'badge-film' : (it.type === 'short' ? 'badge-short' : 'badge-audio')}">${it.type === 'film' ? 'படம்' : (it.type === 'short' ? 'Short' : 'இசை')}</span>
        <div class="card-play-btn" title="காணொளியை இயக்குக">${GKD_ICONS.play}</div>
      </div>
      <div class="card-body" style="padding:12px 14px; display:flex; flex-direction:column; justify-content:space-between; gap:8px;">
        <div class="card-title" style="font-size:0.94rem; line-height:1.4; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;" title="${safeTitle}">
          ${safeTitle}
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; font-size:0.76rem; color:#94a3b8; padding-top:6px; border-top:1px solid rgba(255,255,255,0.06);">
          <span>${it.neri_ta ? `<strong style="color:${(GKD_NERI_LABELS[it.neri] && GKD_NERI_LABELS[it.neri].color) || '#fde68a'};">✦ ${escapeHtml(it.neri_ta)}</strong>` : (safeSource || 'குரு குல தேசம்')}</span>
          <span style="color:#fbbf24; font-weight:700;">இயக்குக &rarr;</span>
        </div>
      </div>
    </div>
    `;
  }).join('');

  if (!pagerEl) {
    pagerEl = document.createElement('div');
    pagerEl.id = 'gkdCardsGridPager';
    grid.insertAdjacentElement('afterend', pagerEl);
  }
  if (totalPages > 1) {
    pagerEl.innerHTML = `
      <div class="gkd-subpage-turn-bar" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin:20px 0 10px; padding:12px 18px;">
        <button type="button" class="gkd-pager-btn" onclick="window.goToCardsPage(${gkdCurrentCardsPage - 1})" ${gkdCurrentCardsPage <= 1 ? 'disabled style="opacity:0.4; cursor:default;"' : ''}>&larr; முந்தைய பக்கம்</button>
        <span style="color:#ffd700; font-weight:800; font-size:0.9rem;">பக்கம் ${gkdCurrentCardsPage} / ${totalPages} <span style="color:#94a3b8; font-weight:600; font-size:0.82rem;">(மொத்தம் ${items.length} காணொளிகள்)</span></span>
        <button type="button" class="gkd-pager-btn next" onclick="window.goToCardsPage(${gkdCurrentCardsPage + 1})" ${gkdCurrentCardsPage >= totalPages ? 'disabled style="opacity:0.4; cursor:default;"' : ''}>அடுத்த பக்கம் &rarr;</button>
      </div>
    `;
  } else {
    pagerEl.innerHTML = '';
  }
}

function toggleCardLyrics(e, itemId) {
  if (e) {
    e.preventDefault();
    e.stopPropagation();
  }
  const drawer = document.getElementById('drawer-' + itemId);
  const card = document.getElementById('card-' + itemId);
  const btn = card ? card.querySelector('.card-lyrics-toggle-btn') : null;
  if (!drawer) return;

  const isOpen = drawer.style.display !== 'none';
  drawer.style.display = isOpen ? 'none' : 'block';
  if (btn) {
    btn.classList.toggle('open', !isOpen);
    btn.setAttribute('aria-expanded', !isOpen ? 'true' : 'false');
  }
}

function setTypeFilter(type) {
  currentFilter = type;
  document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
  const target = document.getElementById('filter-' + type);
  if (target) target.classList.add('active');
  renderCards();
}

function onSearchInput(val) {
  currentSearch = val;
  renderCards();
}

function openPlayer(videoId, title) {
  let modal = document.getElementById('playerModal');
  let iframe = document.getElementById('modalIframe');
  let titleEl = document.getElementById('modalTitle');

  // If modal doesn't exist on page, create dynamically
  if (!modal) {
    modal = createPlayerModalElement();
    document.body.appendChild(modal);
    iframe = document.getElementById('modalIframe');
    titleEl = document.getElementById('modalTitle');
  }

  if (!iframe) return;

  iframe.src = `https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&enablejsapi=1&rel=0&playsinline=1`;
  if (titleEl) titleEl.innerText = title;

  try {
    const url = new URL(window.location);
    url.searchParams.set('v', videoId);
    window.history.replaceState({}, '', url);
  } catch (e) {}

  // Render or update direct YouTube link notice (guarantees playback if embed is restricted)
  let directNotice = document.getElementById('modalDirectYtNotice');
  if (!directNotice) {
    directNotice = document.createElement('div');
    directNotice.id = 'modalDirectYtNotice';
    directNotice.className = 'modal-direct-yt-notice';
    const iframeWrap = document.getElementById('modalIframeWrapper') || (modal && modal.querySelector('.modal-iframe-wrapper'));
    if (iframeWrap && iframeWrap.parentNode) {
      iframeWrap.parentNode.insertBefore(directNotice, iframeWrap.nextSibling);
    }
  }
  if (directNotice) {
    directNotice.innerHTML = `
      <div class="direct-notice-inner">
        <span>${GKD_ICONS.bulb} காணொளி அல்லது ஆடியோ இங்கு இயங்கவில்லை எனில் (If video playback is restricted):</span>
        <a href="https://www.youtube.com/watch?v=${videoId}" target="_blank" rel="noopener noreferrer" class="direct-yt-btn">
          ${GKD_ICONS.play} YouTube-ல் நேரடியாகத் திறக்க (Watch on YouTube) ${GKD_ICONS.external}
        </a>
      </div>
    `;
  }

  // Resolve item details (with bounded-memory LRU chunk loader for youtube.html)
  let item = (window.GURUKULA_ITEMS_BY_ID && window.GURUKULA_ITEMS_BY_ID[videoId]) ||
             (window.pageItems && window.pageItems.find(x => x.id === videoId)) ||
             { id: videoId, title: title };
  item = enrichItem(item);

  // Lazy-fetch only the single 30-video detail chunk containing this videoId (max 2 chunks in RAM)
  if (!item.lyrics && window.GKD_VIDEO_CHUNK_MAP && window.GKD_VIDEO_CHUNK_MAP[videoId] !== undefined) {
    const chunkIdx = window.GKD_VIDEO_CHUNK_MAP[videoId];
    if (!window._gkdChunkCache) {
      window._gkdChunkCache = new Map();
    }
    const cache = window._gkdChunkCache;
    const applyChunk = function(chunkData) {
      if (!chunkData || !chunkData[videoId]) return;
      const merged = enrichItem(Object.assign({}, item, chunkData[videoId]));
      const modalEl = document.getElementById('modalDetails');
      if (!modalEl) return;
      const lyrEl = modalEl.querySelector('.modal-lyrics-body, .lyrics-text');
      if (lyrEl && merged.lyrics) {
        lyrEl.innerHTML = escapeHtml(merged.lyrics).replace(/\n/g, '<br>');
      }
      const meanEl = modalEl.querySelector('.modal-meaning-body, .meaning-text');
      if (meanEl && merged.meaning) {
        meanEl.textContent = merged.meaning;
      }
    };
    if (cache.has(chunkIdx)) {
      const data = cache.get(chunkIdx);
      cache.delete(chunkIdx);
      cache.set(chunkIdx, data);
      setTimeout(function() { applyChunk(data); }, 0);
    } else {
      fetch(`assets/data/video_chunks/chunk_${chunkIdx}.json`)
        .then(function(r) { return r.ok ? r.json() : null; })
        .then(function(data) {
          if (!data) return;
          if (cache.size >= 2) {
            const oldestKey = cache.keys().next().value;
            cache.delete(oldestKey);
          }
          cache.set(chunkIdx, data);
          applyChunk(data);
        })
        .catch(function() {});
    }
  }

  // Render modal details section below the video
  let detailsEl = document.getElementById('modalDetails');
  if (!detailsEl) {
    detailsEl = document.createElement('div');
    detailsEl.id = 'modalDetails';
    detailsEl.className = 'modal-details';
    const box = document.getElementById('playerModalBox') || modal.querySelector('.player-modal-box');
    if (box) box.appendChild(detailsEl);
  }

  const safeTitle = escapeHtml(item.title || title);
  const safeAuthor = escapeHtml(item.author || '');
  const safeSource = escapeHtml(item.source || '');
  const formattedLyrics = item.lyrics ? escapeHtml(item.lyrics).replace(/\n/g, '<br>') : 'இப்பாடலின் வரிகள் சேகரிக்கப்பட்டு வருகின்றன.';
  const safeMeaning = escapeHtml(item.meaning || 'இப்பாடலின் தத்துவப் பொருள் விளக்கம் சேகரிக்கப்பட்டு வருகிறது.');
  const rawLyrics = item.lyrics || '';

  detailsEl.innerHTML = `
    <div class="modal-meta-row">
      <div class="modal-meta-tags">
        <span class="modal-meta-tag badge-${item.type === 'film' ? 'film' : 'audio'}">
          ${item.type === 'film' ? `${GKD_ICONS.cinema} முழுப் படம் (Cinematic Film)` : `${GKD_ICONS.music} இசை வெளியீடு (Sacred Audio)`}
        </span>
        ${safeAuthor ? `<span class="modal-meta-tag">${GKD_ICONS.pencil} ஆசிரியர்: <strong>${safeAuthor}</strong></span>` : ''}
        ${safeSource ? `<span class="modal-meta-tag">${GKD_ICONS.book} மூலம்: <strong>${safeSource}</strong></span>` : ''}
      </div>

      <div class="modal-action-buttons">
        <a href="https://www.youtube.com/watch?v=${videoId}" target="_blank" rel="noopener noreferrer" class="modal-btn modal-btn-yt">
          ${GKD_ICONS.play} YouTube-ல் காண்க ${GKD_ICONS.external}
        </a>
        ${rawLyrics ? `
          <button type="button" class="modal-btn modal-btn-copy" onclick="copyLyricsText(this, ${JSON.stringify(rawLyrics)})">
            ${GKD_ICONS.copy} வரிகளை நகலெடு
          </button>
        ` : ''}
      </div>
    </div>

    <div class="modal-content-grid">
      <div class="modal-box modal-lyrics-box">
        <div class="modal-box-header">
          <span class="modal-box-icon">${GKD_ICONS.scroll}</span>
          <h4 class="modal-box-title">பாடல் வரிகள் (Sacred Lyrics)</h4>
        </div>
        <div class="modal-box-body lyrics-body">${formattedLyrics}</div>
      </div>

      <div class="modal-box modal-meaning-box">
        <div class="modal-box-header">
          <span class="modal-box-icon">${GKD_ICONS.bulb}</span>
          <h4 class="modal-box-title">பொருள் விளக்கம் &amp; தத்துவம் (Spiritual Meaning)</h4>
        </div>
        <div class="modal-box-body meaning-body">${safeMeaning}</div>
      </div>
    </div>

    <div class="modal-bottom-actions">
      <button type="button" class="modal-btn modal-btn-top" onclick="scrollToModalTop()">
        ${GKD_ICONS.arrowUp} காணொளிக்குத் திரும்புக (Back to Video)
      </button>
      <button type="button" class="modal-btn modal-btn-close-bottom" onclick="closePlayer()">
        ${GKD_ICONS.close} மூடுக (Close Player)
      </button>
    </div>
  `;

  modal.classList.add('active');
  document.body.style.overflow = 'hidden';
  if (typeof pauseDiscographyForModal === 'function') {
    pauseDiscographyForModal();
  }

  // Scroll modal box to top when opening
  const modalBox = document.getElementById('playerModalBox') || modal.querySelector('.player-modal-box');
  if (modalBox) {
    modalBox.scrollTop = 0;
  }
}

function toggleModalFullscreen() {
  const modalBox = document.getElementById('playerModalBox') || document.querySelector('.player-modal-box');
  const btn = document.querySelector('.modal-fullscreen-btn');
  
  // 1. If currently in CSS Big / Theater mode, exit it
  if (modalBox && modalBox.classList.contains('modal-theater-mode')) {
    modalBox.classList.remove('modal-theater-mode');
    if ((document.fullscreenElement || document.webkitFullscreenElement) && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
    if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg> பெரிய திரை (Big Mode)';
    return;
  }

  // 2. If currently in native hardware fullscreen, exit it
  if (document.fullscreenElement || document.webkitFullscreenElement) {
    if (document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    } else if (document.webkitExitFullscreen) {
      document.webkitExitFullscreen();
    }
    if (modalBox) modalBox.classList.remove('modal-theater-mode');
    if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg> பெரிய திரை (Big Mode)';
    return;
  }

  // 3. Otherwise enter Big Mode: attempt hardware fullscreen, fallback gracefully to CSS theater mode
  const target = modalBox || document.documentElement;
  const req = target.requestFullscreen || target.webkitRequestFullscreen || target.mozRequestFullScreen || target.msRequestFullscreen;

  if (req) {
    try {
      const p = req.call(target);
      if (p && p.then) {
        p.then(() => {
          if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7"/></svg> இயல்பு (Exit Big Mode)';
        }).catch(() => {
          // Hardware fullscreen not allowed by browser/permissions-policy: activate CSS Big Mode!
          if (modalBox) modalBox.classList.add('modal-theater-mode');
          if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7"/></svg> இயல்பு (Exit Big Mode)';
        });
      } else {
        if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7"/></svg> இயல்பு (Exit Big Mode)';
      }
    } catch (e) {
      if (modalBox) modalBox.classList.add('modal-theater-mode');
      if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7"/></svg> இயல்பு (Exit Big Mode)';
    }
  } else {
    if (modalBox) modalBox.classList.add('modal-theater-mode');
    if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7"/></svg> இயல்பு (Exit Big Mode)';
  }
}

document.addEventListener('fullscreenchange', function() {
  const btn = document.querySelector('.modal-fullscreen-btn');
  const modalBox = document.getElementById('playerModalBox') || document.querySelector('.player-modal-box');
  if (!document.fullscreenElement) {
    if (modalBox && !modalBox.classList.contains('modal-theater-mode')) {
      if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg> பெரிய திரை (Big Mode)';
    }
  } else {
    if (btn) btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7"/></svg> இயல்பு (Exit Big Mode)';
  }
});

function scrollToModalDetails() {
  const details = document.getElementById('modalDetails');
  const box = document.getElementById('playerModalBox') || document.querySelector('.player-modal-box');
  if (details && box) {
    const topPos = details.offsetTop - 55;
    box.scrollTo({ top: Math.max(0, topPos), behavior: 'smooth' });
  }
}

function scrollToModalTop() {
  const box = document.getElementById('playerModalBox') || document.querySelector('.player-modal-box');
  if (box) {
    box.scrollTo({ top: 0, behavior: 'smooth' });
  }
}

function createPlayerModalElement() {
  const modal = document.createElement('div');
  modal.className = 'player-modal';
  modal.id = 'playerModal';
  modal.onclick = function(e) { if (e.target === this) closePlayer(); };
  modal.innerHTML = `
    <div class="player-modal-box" id="playerModalBox">
      <div class="modal-header">
        <div class="modal-title" id="modalTitle">Now Playing</div>
        <div class="modal-header-actions">
          <button type="button" class="modal-fullscreen-btn" onclick="toggleModalFullscreen()" title="பெரிய திரை (Toggle Big Mode / Fullscreen)"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg> பெரிய திரை (Big Mode)</button>
          <button type="button" class="modal-scroll-btn" onclick="scrollToModalDetails()" title="வரிகளுக்குச் செல்க">
            <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg> வரிகள் &amp; பொருள் <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><polyline points="19 12 12 19 5 12"></polyline></svg>
          </button>
          <button type="button" class="modal-close-btn" onclick="closePlayer()" title="மூடுக"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg> மூடுக (Close)</button>
        </div>
      </div>
      <div class="modal-iframe-wrapper" id="modalIframeWrapper">
        <iframe id="modalIframe" src="" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen" referrerpolicy="strict-origin-when-cross-origin"></iframe>
      </div>
      <div class="modal-scroll-hint" onclick="scrollToModalDetails()">
        <span><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg> கீழே பாடல் வரிகள் &amp; தத்துவப் பொருள் விளக்கம் (Scroll down for Lyrics &amp; Meaning) <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg></span>
      </div>
      <div class="modal-details" id="modalDetails"></div>
    </div>
  `;
  return modal;
}

// Global escape key listener
document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') {
    closePlayer();
  }
});

function copyLyricsText(btn, text) {
  if (!text) return;
  navigator.clipboard.writeText(text).then(() => {
    const originalText = btn.innerHTML;
    btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg> நகலெடுக்கப்பட்டது!';
    btn.style.borderColor = 'var(--gold)';
    btn.style.color = 'var(--gold-bright)';
    setTimeout(() => {
      btn.innerHTML = originalText;
      btn.style.borderColor = '';
      btn.style.color = '';
    }, 2200);
  }).catch(err => {
    console.error('Failed to copy lyrics:', err);
  });
}

function closePlayer() {
  if (document.fullscreenElement) { document.exitFullscreen().catch(() => {}); }
  const modal = document.getElementById('playerModal');
  const iframe = document.getElementById('modalIframe');

  if (modal && iframe) {
    iframe.src = '';
    modal.classList.remove('active');
    document.body.style.overflow = '';
    try {
      const url = new URL(window.location);
      url.searchParams.delete('v');
      url.searchParams.delete('id');
      window.history.replaceState({}, '', url);
    } catch (e) {}
    if (typeof resumeDiscographyAfterModal === 'function') {
      resumeDiscographyAfterModal();
    }
  }
}

function toggleMobileNav() {
  toggleLeftStrip();
}

function closeMobileNav() {
  closeMobileStrip();
}

// Multi-dropdown support
function toggleDropdown(e, dropdownId) {
  if (e) {
    e.preventDefault();
    e.stopPropagation();
  }
  const targetId = dropdownId || (e && e.currentTarget && e.currentTarget.id ? e.currentTarget.id.replace('Btn', '') : null);
  const dropdown = targetId ? document.getElementById(targetId) : (e ? e.currentTarget.closest('.nav-dropdown') : document.querySelector('.nav-dropdown'));
  if (!dropdown) return;
  const wasOpen = dropdown.classList.contains('open');
  document.querySelectorAll('.nav-dropdown').forEach(d => {
    if (d !== dropdown) d.classList.remove('open');
  });
  dropdown.classList.toggle('open', !wasOpen);
  const toggleBtn = dropdown.querySelector('.dropdown-toggle');
  if (toggleBtn) toggleBtn.setAttribute('aria-expanded', !wasOpen ? 'true' : 'false');
}

document.addEventListener('click', (e) => {
  document.querySelectorAll('.nav-dropdown').forEach(dropdown => {
    if (!dropdown.contains(e.target)) {
      dropdown.classList.remove('open');
      const toggleBtn = dropdown.querySelector('.dropdown-toggle');
      if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'false');
    }
  });
});

// Close player and menus on ESC key
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    closePlayer();
    closeMobileNav();
    document.querySelectorAll('.nav-dropdown').forEach(d => d.classList.remove('open'));
  }
});

// Sheet Modal Handlers
function openSheetModal(imgSrc, pageNum, pageTitle, gradeLabel) {
  const modal = document.getElementById('sheetModal');
  const modalImg = document.getElementById('sheetModalImg');
  const modalTitle = document.getElementById('sheetModalTitle');
  if (modal && modalImg) {
    modalImg.src = imgSrc;
    const label = gradeLabel || 'பாடநூல்';
    if (modalTitle) modalTitle.innerText = `${label} — பக்கம் ${pageNum} ${pageTitle ? '• ' + pageTitle : ''}`;
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
  }
}

function closeSheetModal() {
  const modal = document.getElementById('sheetModal');
  const modalImg = document.getElementById('sheetModalImg');
  if (modal) {
    modal.classList.remove('active');
    if (modalImg) modalImg.src = '';
    document.body.style.overflow = '';
  }
}



/* ========================================================================== */
/* GURUKULA APP SHELL: LEFT STRIP, CONTEXT BAR, USER PROFILE & PREFERENCES     */

const GKD_AVATAR_SVGS = {
  user: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
  om: GKD_ICONS.om,
  deepam: GKD_ICONS.deepam,
  trishul: GKD_ICONS.trishul,
  lotus: GKD_ICONS.lotus,
  flower: GKD_ICONS.flower,
  book: GKD_ICONS.book,
  meditation: GKD_ICONS.meditation,
  crown: GKD_ICONS.crown
};

function getAvatarSvg(avatarKey) {
  if (!avatarKey) return GKD_AVATAR_SVGS.user;
  if (GKD_AVATAR_SVGS[avatarKey]) return GKD_AVATAR_SVGS[avatarKey];
  const legacyMap = {
    '👤': GKD_AVATAR_SVGS.user,
    '🕉️': GKD_AVATAR_SVGS.om, '🕉': GKD_AVATAR_SVGS.om, 'ॐ': GKD_AVATAR_SVGS.om,
    '🪔': GKD_AVATAR_SVGS.deepam,
    '🔱': GKD_AVATAR_SVGS.trishul,
    '🌸': GKD_AVATAR_SVGS.lotus,
    '🌺': GKD_AVATAR_SVGS.flower,
    '📖': GKD_AVATAR_SVGS.book,
    '🧘': GKD_AVATAR_SVGS.meditation,
    '👑': GKD_AVATAR_SVGS.crown
  };
  return legacyMap[avatarKey] || GKD_AVATAR_SVGS.user;
}

/* ========================================================================== */

const DEFAULT_USER_PREFS = {
  name: 'அன்பான சாதகர்',
  tier: 'tier1',
  avatar: 'user',
  theme: 'cosmic',
  fontStyle: 'mukta',
  fontScale: 1.0,
  navLayout: 'sidebar', // 'sidebar' (default), 'topbar' (classic), 'hybrid' (both)
  autoplay: true,
  continuous: true,
  dailyVirtue: true,
  streakDays: 1,
  lastVisit: new Date().toISOString().split('T')[0],
  completedLessons: 0,
  bookmarks: []
};

let userPrefs = { ...DEFAULT_USER_PREFS };

function loadUserPreferences() {
  try {
    const saved = localStorage.getItem('GURUKULA_USER_PREFS');
    if (saved) {
      userPrefs = { ...DEFAULT_USER_PREFS, ...JSON.parse(saved) };
      if (userPrefs.theme === 'gold' || !userPrefs.theme) userPrefs.theme = 'cosmic';
    }
  } catch (e) {
    console.warn('Failed to load user preferences:', e);
  }

  // Track visit streak
  const today = new Date().toISOString().split('T')[0];
  if (userPrefs.lastVisit !== today) {
    const yesterday = new Date(Date.now() - 86400000).toISOString().split('T')[0];
    if (userPrefs.lastVisit === yesterday) {
      userPrefs.streakDays = (userPrefs.streakDays || 1) + 1;
    } else {
      userPrefs.streakDays = 1;
    }
    userPrefs.lastVisit = today;
    saveUserPreferences();
  }

  applyUserPreferences();
}

function saveUserPreferences() {
  try {
    localStorage.setItem('GURUKULA_USER_PREFS', JSON.stringify(userPrefs));
  } catch (e) {
    console.warn('Failed to save preferences:', e);
  }
}

function applyUserPreferences() {
  // Theme
  document.body.classList.remove('theme-cosmic', 'theme-midnight', 'theme-amoled');
  if (userPrefs.theme === 'midnight') document.body.classList.add('theme-midnight');
  else if (userPrefs.theme === 'amoled') document.body.classList.add('theme-amoled');
  else document.body.classList.add('theme-cosmic');

  // Font Style
  document.body.classList.remove('font-noto', 'font-mukta');
  if (userPrefs.fontStyle === 'noto') document.body.classList.add('font-noto');
  else document.body.classList.add('font-mukta');

  // Font Scale
  const scale = userPrefs.fontScale || 1.0;
  document.documentElement.style.setProperty('--user-font-scale', scale);
  const indicator = document.getElementById('fontScaleIndicator');
  if (indicator) indicator.innerText = Math.round(scale * 100) + '%';
  const sliderLabel = document.getElementById('sliderFontLabel');
  if (sliderLabel) sliderLabel.innerText = Math.round(scale * 100) + '% ' + (scale === 1.0 ? '(இயல்பு)' : '');

  // Navigation Shell Layout Mode
  const layout = userPrefs.navLayout || 'sidebar';
  const strip = document.getElementById('leftStripBar');
  const oldNav = document.getElementById('mainNav');
  const contextTabsNav = document.getElementById('contextTabsNav');

  document.body.classList.remove('layout-sidebar', 'layout-topbar', 'layout-hybrid');
  document.body.classList.add('layout-' + layout);

  if (layout === 'topbar') {
    // Classic top navbar mode
    if (strip) strip.style.display = 'none';
    if (oldNav) oldNav.style.display = 'flex';
    if (contextTabsNav) contextTabsNav.style.display = 'none';
    document.body.style.paddingLeft = '0';
  } else if (layout === 'hybrid') {
    // Dual Hybrid Shell
    if (strip) strip.style.display = 'flex';
    if (oldNav) oldNav.style.display = 'flex';
    if (contextTabsNav) contextTabsNav.style.display = 'flex';
    if (window.innerWidth >= 769) {
      const isExp = strip && strip.classList.contains('expanded');
      document.body.style.paddingLeft = isExp ? '290px' : '68px';
    }
  } else {
    // 'sidebar' (DEFAULT): Left sidebar dock + clean context-sensitive top tabs
    if (strip) strip.style.display = 'flex';
    if (oldNav) oldNav.style.display = 'none';
    if (contextTabsNav) contextTabsNav.style.display = 'flex';
    if (window.innerWidth >= 769) {
      const isExp = strip && strip.classList.contains('expanded');
      document.body.style.paddingLeft = isExp ? '290px' : '68px';
    }
  }

  // Update layout radio in Settings modal
  const layoutRadios = document.querySelectorAll('input[name="layoutChoice"]');
  layoutRadios.forEach(r => { r.checked = (r.value === layout); });

  // Profile Badges & Avatars in UI
  const pillAvatar = document.getElementById('pillAvatarIcon');
  const pillName = document.getElementById('pillUserName');
  const pillTier = document.getElementById('pillUserTier');
  const stripAvatar = document.getElementById('stripAvatarIcon');
  const stripName = document.getElementById('stripUserName');

  const tierMap = {
    'tier1': 'தரம் 1-4',
    'tier2': 'தரம் 5-8',
    'tier3': 'தரம் 9-12'
  };

  if (pillAvatar) pillAvatar.innerHTML = getAvatarSvg(userPrefs.avatar);
  if (pillName) pillName.innerText = userPrefs.name || 'சாதகர்';
  if (pillTier) pillTier.innerText = tierMap[userPrefs.tier] || 'சாதகர்';
  if (stripAvatar) stripAvatar.innerHTML = getAvatarSvg(userPrefs.avatar);
  if (stripName) stripName.innerText = userPrefs.name || 'சுயவிவரம்';

  // Update modal fields if open
  const largeAvatar = document.getElementById('profileLargeAvatar');
  const dispHead = document.getElementById('profileDisplayNameHead');
  const tierBadge = document.getElementById('profileTierBadge');
  const streakText = document.getElementById('profileStreakDays');
  const lessonsText = document.getElementById('profileLessonsCount');
  const nameInput = document.getElementById('prefUserNameInput');
  const tierSelect = document.getElementById('prefUserTierSelect');

  if (largeAvatar) largeAvatar.innerHTML = getAvatarSvg(userPrefs.avatar);
  if (dispHead) dispHead.innerText = userPrefs.name || 'அன்பான சாதகர்';
  if (tierBadge) {
    const fullTierMap = {
      'tier1': 'தொடக்க சாதகர் (Grade 1-4)',
      'tier2': 'இடைநிலை சாதகர் (Grade 5-8)',
      'tier3': 'உயர்நிலை சிவநேசர் (Grade 9-12)'
    };
    tierBadge.innerText = fullTierMap[userPrefs.tier] || fullTierMap['tier1'];
  }
  if (streakText) streakText.innerText = (userPrefs.streakDays || 1) + ' நாள்';
  if (lessonsText) lessonsText.innerText = (userPrefs.completedLessons || 0).toString();
  if (nameInput && nameInput.value !== userPrefs.name) nameInput.value = userPrefs.name;
  if (tierSelect) tierSelect.value = userPrefs.tier || 'tier1';

  // Radio choices in Settings modal
  const themeRadios = document.querySelectorAll('input[name="themeChoice"]');
  themeRadios.forEach(r => { r.checked = (r.value === userPrefs.theme); });
  const fontRadios = document.querySelectorAll('input[name="fontChoice"]');
  fontRadios.forEach(r => { r.checked = (r.value === userPrefs.fontStyle); });

  const apCb = document.getElementById('prefAutoplay');
  if (apCb) apCb.checked = Boolean(userPrefs.autoplay);
  const contCb = document.getElementById('prefContinuous');
  if (contCb) contCb.checked = Boolean(userPrefs.continuous);
  const dvCb = document.getElementById('prefDailyVirtue');
  if (dvCb) dvCb.checked = Boolean(userPrefs.dailyVirtue);

  // Update stats box
  const sDays = document.getElementById('statDaysVisited');
  const sLessons = document.getElementById('statLessonsCompleted');
  const sBooks = document.getElementById('statBookmarksCount');
  if (sDays) sDays.innerText = userPrefs.streakDays || 1;
  if (sLessons) sLessons.innerText = userPrefs.completedLessons || 0;
  if (sBooks) sBooks.innerText = (userPrefs.bookmarks && userPrefs.bookmarks.length) || 0;
}

function adjustFontSize(delta) {
  let scale = (userPrefs.fontScale || 1.0) + delta;
  scale = Math.max(0.82, Math.min(1.28, Math.round(scale * 100) / 100));
  userPrefs.fontScale = scale;
  saveUserPreferences();
  applyUserPreferences();
}

function changeNavLayout(layout) {
  userPrefs.navLayout = layout;
  saveUserPreferences();
  applyUserPreferences();
}

function changeTheme(themeName) {
  userPrefs.theme = themeName;
  saveUserPreferences();
  applyUserPreferences();
}

function cycleTheme() {
  const themes = ['cosmic', 'midnight', 'amoled'];
  const curIdx = themes.indexOf(userPrefs.theme || 'cosmic');
  const nextTheme = themes[(curIdx + 1) % themes.length];
  changeTheme(nextTheme);
}

function changeFontStyle(fontName) {
  userPrefs.fontStyle = fontName;
  saveUserPreferences();
  applyUserPreferences();
}

function selectAvatar(icon) {
  userPrefs.avatar = icon;
  document.querySelectorAll('.avatar-option').forEach(btn => {
    btn.classList.toggle('selected', btn.innerText.trim() === icon);
  });
  saveUserPreferences();
  applyUserPreferences();
}

function saveUserProfileFields() {
  const nameInput = document.getElementById('prefUserNameInput');
  const tierSelect = document.getElementById('prefUserTierSelect');
  if (nameInput) userPrefs.name = nameInput.value.trim() || 'அன்பான சாதகர்';
  if (tierSelect) userPrefs.tier = tierSelect.value;
  saveUserPreferences();
  applyUserPreferences();
}

function savePreferences() {
  const apCb = document.getElementById('prefAutoplay');
  if (apCb) userPrefs.autoplay = apCb.checked;
  const contCb = document.getElementById('prefContinuous');
  if (contCb) userPrefs.continuous = contCb.checked;
  const dvCb = document.getElementById('prefDailyVirtue');
  if (dvCb) userPrefs.dailyVirtue = dvCb.checked;
  saveUserPreferences();
}

function resetUserSettings() {
  if (confirm('அனைத்து அமைப்புகளையும் இயல்பு நிலைக்கு மீட்டமைக்க வேண்டுமா?')) {
    userPrefs = { ...DEFAULT_USER_PREFS };
    saveUserPreferences();
    applyUserPreferences();
  }
}

// --------------------------------------------------------------------------
// --------------------------------------------------------------------------
// PRIMARY 6-GROUP MENU DRAWER & SIDEBAR CONTROLS
// --------------------------------------------------------------------------
function expandLeftStrip() {
  const strip = document.getElementById('leftStripBar');
  const backdrop = document.getElementById('stripBackdrop');
  if (!strip) return;
  strip.classList.add('open', 'expanded');
  document.body.classList.add('primary-menu-open');
  if (backdrop && window.innerWidth <= 768) {
    backdrop.classList.add('active');
  }
  const toggleIcon = strip.querySelector('.strip-toggle-icon');
  if (toggleIcon) {
    toggleIcon.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
  }
  try {
    localStorage.setItem('GURUKULA_STRIP_EXPANDED', 'true');
  } catch (e) {}
}

function collapseLeftStrip() {
  const strip = document.getElementById('leftStripBar');
  const backdrop = document.getElementById('stripBackdrop');
  if (!strip) return;
  strip.classList.remove('open', 'expanded', 'mobile-open');
  document.body.classList.remove('primary-menu-open');
  if (backdrop) backdrop.classList.remove('active');
  const toggleIcon = strip.querySelector('.strip-toggle-icon');
  if (toggleIcon) {
    toggleIcon.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>';
  }
  try {
    localStorage.setItem('GURUKULA_STRIP_EXPANDED', 'false');
  } catch (e) {}
}

function togglePrimaryMenu() {
  const strip = document.getElementById('leftStripBar');
  if (!strip) return;
  if (strip.classList.contains('open') || strip.classList.contains('expanded')) {
    collapseLeftStrip();
  } else {
    expandLeftStrip();
  }
}

function openPrimaryMenu() {
  expandLeftStrip();
}

function closePrimaryMenu() {
  collapseLeftStrip();
}

function toggleLeftStrip() {
  togglePrimaryMenu();
}

function closeMobileStrip() {
  closePrimaryMenu();
}

function openUserSettingsModal(tab) {
  let modal = document.getElementById('userSettingsModal');
  if (!modal) {
    mountAppShell();
  hydrateModernIcons();
    modal = document.getElementById('userSettingsModal');
  }
  if (modal) {
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
    switchUserTab(tab || 'profile');
  }
}

function closeUserSettingsModal() {
  const modal = document.getElementById('userSettingsModal');
  if (modal) {
    modal.classList.remove('active');
    document.body.style.overflow = '';
  }
}

function switchUserTab(tabId) {
  const tabProfileBtn = document.getElementById('userTabProfileBtn');
  const tabPrefsBtn = document.getElementById('userTabPrefsBtn');
  const contentProfile = document.getElementById('tabContentProfile');
  const contentPrefs = document.getElementById('tabContentPreferences');

  if (tabId === 'preferences') {
    if (tabProfileBtn) tabProfileBtn.classList.remove('active');
    if (tabPrefsBtn) tabPrefsBtn.classList.add('active');
    if (contentProfile) contentProfile.classList.remove('active');
    if (contentPrefs) contentPrefs.classList.add('active');
  } else {
    if (tabProfileBtn) tabProfileBtn.classList.add('active');
    if (tabPrefsBtn) tabPrefsBtn.classList.remove('active');
    if (contentProfile) contentProfile.classList.add('active');
    if (contentPrefs) contentPrefs.classList.remove('active');
  }
}

// --------------------------------------------------------------------------
// CONTEXT-SENSITIVE SEARCH DISPATCHER
// --------------------------------------------------------------------------
function handleContextSearch(val) {
  const clearBtn = document.getElementById('contextSearchClear');
  if (clearBtn) clearBtn.style.display = val ? 'inline-block' : 'none';

  // 1. If catalog search function exists on this page
  if (typeof onSearchInput === 'function') {
    onSearchInput(val);
  }

  // 2. Also filter in-page text or cards
  const query = val.toLowerCase().trim();
  const searchTargets = document.querySelectorAll('.video-card, .virtue-card, .lesson-unit-panel, .canonical-card, .quiz-card, .grade-card, .degree-program-card, .sheet-item');
  if (searchTargets.length > 0 && typeof onSearchInput !== 'function') {
    searchTargets.forEach(el => {
      const text = el.innerText.toLowerCase();
      el.style.display = (!query || text.includes(query)) ? '' : 'none';
    });
  }
}

function clearContextSearch() {
  const input = document.getElementById('contextQuickSearch');
  if (input) {
    input.value = '';
    handleContextSearch('');
    input.focus();
  }
}

// Keyboard shortcuts: '/' or 'Ctrl+K' to open universal search, 'Esc' to close modals
document.addEventListener('keydown', e => {
  if ((e.key === '/' || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k')) && document.activeElement.tagName !== 'INPUT' && document.activeElement.tagName !== 'TEXTAREA') {
    e.preventDefault();
    openUniversalSearch();
  }
  if (e.key === 'Escape') {
    closeUniversalSearch();
    closeUserSettingsModal();
    closeMobileStrip();
  }
});

// --------------------------------------------------------------------------
// 1. AMBIENT MEDITATIVE TANPURA DRONE (Web Audio API)
// --------------------------------------------------------------------------
let droneAudioCtx = null;
let droneOscillators = [];
let droneGainNode = null;
let isDronePlaying = false;

function toggleAmbientDrone() {
  if (isDronePlaying) {
    stopAmbientDrone();
  } else {
    startAmbientDrone();
  }
}

function startAmbientDrone() {
  try {
    const AudioCtxClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtxClass) return;
    if (!droneAudioCtx) {
      droneAudioCtx = new AudioCtxClass();
    }
    if (droneAudioCtx.state === 'suspended') {
      droneAudioCtx.resume();
    }

    droneGainNode = droneAudioCtx.createGain();
    droneGainNode.gain.setValueAtTime(0.001, droneAudioCtx.currentTime);
    droneGainNode.gain.exponentialRampToValueAtTime(0.12, droneAudioCtx.currentTime + 2.5);
    droneGainNode.connect(droneAudioCtx.destination);

    // C# Tanpura Harmonic Frequencies:
    // Kharaj Sa (C#3 - 138.59 Hz), Pa (G#3 - 207.65 Hz), Sa (C#4 - 277.18 Hz), Sa (C#4 - 277.65 Hz)
    const freqs = [138.59, 207.65, 277.18, 277.65];
    droneOscillators = freqs.map((freq, i) => {
      const osc = droneAudioCtx.createOscillator();
      const oscGain = droneAudioCtx.createGain();
      osc.type = (i === 0) ? 'triangle' : 'sine';
      osc.frequency.setValueAtTime(freq, droneAudioCtx.currentTime);

      const lfo = droneAudioCtx.createOscillator();
      lfo.frequency.setValueAtTime(0.12 + (i * 0.04), droneAudioCtx.currentTime);
      const lfoGain = droneAudioCtx.createGain();
      lfoGain.gain.setValueAtTime(0.4, droneAudioCtx.currentTime);
      lfo.connect(lfoGain);
      lfoGain.connect(osc.frequency);
      lfo.start();

      oscGain.gain.setValueAtTime(i === 0 ? 0.35 : 0.22, droneAudioCtx.currentTime);
      osc.connect(oscGain);
      oscGain.connect(droneGainNode);
      osc.start();
      return { osc, lfo };
    });

    isDronePlaying = true;
    updateDroneUI(true);
  } catch (err) {
    console.error('Ambient drone initialization error:', err);
  }
}

function stopAmbientDrone() {
  if (droneGainNode && droneAudioCtx) {
    try {
      droneGainNode.gain.exponentialRampToValueAtTime(0.0001, droneAudioCtx.currentTime + 1.2);
    } catch(e){}
    setTimeout(() => {
      droneOscillators.forEach(o => {
        try { o.osc.stop(); o.lfo.stop(); } catch(e){}
      });
      droneOscillators = [];
      isDronePlaying = false;
      updateDroneUI(false);
    }, 1200);
  } else {
    isDronePlaying = false;
    updateDroneUI(false);
  }
}

function updateDroneUI(playing) {
  const btns = document.querySelectorAll('.ambient-drone-btn');
  btns.forEach(btn => {
    if (playing) {
      btn.classList.add('playing');
      btn.title = 'நாத தியான ஒலி இயங்குகிறது (நிறுத்த கிளிக் செய்க)';
    } else {
      btn.classList.remove('playing');
      btn.title = 'நாத தியான ஒலி (Ambient Tanpura Drone)';
    }
  });
}

// --------------------------------------------------------------------------
// 2. UNIVERSAL SITE-WIDE SEARCH MODAL ENGINE
// --------------------------------------------------------------------------
const UNIVERSAL_SEARCH_ITEMS = [
  // Flagship Living Dharma Tools
  { title: "பஞ்ச மகா யக்ஞ டிராக்கர் (Daily Pancha Maha Yagna Habit Tracker)", desc: "தினசரி 5 வேள்விகள், சினமின்மை, இல்லற நல்லிணக்கம் & தொடர் சாதனா டிராக்கர்", url: "kalvi.html#grihasthaTracker", category: "இல்லற சாதனா", badge: "தினசரி சாதனா" },
  { title: "மாண்புறு குடும்ப அறநெறி சாசனம் (Printable Noble Family Living Charter)", desc: "இல்லத்தின் பெயர், உறுப்பினர்கள் & ஐம்பெரும் குடும்பச் சூளுரைகளுடன் சட்டமிடக்கூடிய சாசனம்", url: "kalvi.html#familyCharter", category: "இல்லற சாதனா", badge: "அச்சிடுக / PDF" },
  { title: "பதஞ்சலி 7 படிநிலைகள் (Patanjali 7-Level Self-Realization Curriculum)", desc: "சுபேச்சை முதல் துரியகா வரை 7 யோக மெய்ஞ்ஞான படிநிலைகள் & சுயமதிப்பீட்டுத் தேர்வு", url: "syllabus.html#patanjaliSyllabus", category: "பாடத்திட்டம்", badge: "7 படிநிலைகள்" },
  { title: "திருக்குறள் இல்லறவியல் 20 அதிகாரங்கள் அரங்கம் (Illaraviyal Cinema Lounge)", desc: "இல்வாழ்க்கை, துணைநலம், அன்புடைமை, பொறையுடைமை முதல் புகழ் வரை 20 தூண்கள்", url: "thirukkural.html#illaraviyalLounge", category: "திருக்குறள்", badge: "20 அதிகாரங்கள்" },
  { title: "இணையப் பள்ளி போர்டல் (Vedic-Modern Online School LMS)", desc: "21-ஆம் நூற்றாண்டு அறிவியல்-வேத சங்கமம், மாணவர் போர்டல் & படிப்பு அரங்கம்", url: "school.html", category: "பள்ளி", badge: "Online School" },
  
  // Degrees
  { title: "B.A. Grihastha Dharma (DEG-BA-GRI)", desc: "இல்லற தர்ம இளங்கலை — அறம், இல்லற மேலாண்மை & சான்றாண்மை விழுமியங்கள்", url: "higher-studies.html", category: "உயர்கல்வி", badge: "B.A. பட்டம்" },
  { title: "M.A. Applied Domestic Vedanta (DEG-MA-GRI)", desc: "பயன்முறை இல்லற வேதாந்த முதுகலை — சங்கர அத்வைதம், ராமானுஜ விசிஷ்டாத்வைதம் & இல்லற சமரசம்", url: "higher-studies.html", category: "உயர்கல்வி", badge: "M.A. பட்டம்" },
  { title: "Ph.D. in Family Self-Sacrifice as Fastest Vehicle for Nirvana (DOC-PHD-GRI)", desc: "இல்லறத் தியாக அன்பே அதிவேக முக்தி தரும் பெருவழி — முனைவர் பட்ட ஆய்வுநெறி", url: "higher-studies.html", category: "உயர்கல்வி", badge: "Ph.D. ஆய்வு" },
  { title: "Fellowship in Applied Domestic Dharma (FEL-GRI-01)", desc: "சான்றோன் இல்லற ஆய்வு கூட்டுறவு — தலைமுறை தலைமுறையாக தர்மத்தை நிலைநிறுத்தும் சாசனம்", url: "higher-studies.html", category: "உயர்கல்வி", badge: "Fellowship" },

  // Grades 1-12
  { title: "தரம் 1 — பாலப் பருவ வாழ்வியல் நெறி (Grade 1)", desc: "பாலப் பருவ அன்பு, பெற்றோர் பணிவிடை & நற்பண்புத் தொடக்கம்", url: "tharam-1.html", category: "பள்ளிக் கல்வி", badge: "Grade 1" },
  { title: "தரம் 2 — சிவ சின்னங்கள் & ஆலய வழிபாடு (Grade 2)", desc: "திருநீறு, ருத்ராட்சம், பஞ்சாட்சரம் & ஒழுக்கம்", url: "tharam-2.html", category: "பள்ளிக் கல்வி", badge: "Grade 2" },
  { title: "தரம் 3 — பஞ்சபூதம் & விழிப்புணர்வு (Grade 3)", desc: "நல்வழி, இயற்கை ஆராதனை & ஆசாரக் கல்வி", url: "tharam-3.html", category: "பள்ளிக் கல்வி", badge: "Grade 3" },
  { title: "தரம் 4 — பன்னிரு திருமுறை & சாத்வீக உணவு (Grade 4)", desc: "கொன்றை வேந்தன், திருமுறை பக்தி & அஹிம்சை", url: "tharam-4.html", category: "பள்ளிக் கல்வி", badge: "Grade 4" },
  { title: "தரம் 5 — 63 நாயன்மார்கள் & அறத்துப்பால் (Grade 5)", desc: "திருத்தொண்டர் தொகை, சுற்றந்தழால் & தேவாரம்", url: "tharam-5.html", category: "பள்ளிக் கல்வி", badge: "Grade 5" },
  { title: "தரம் 6 — நான்கு வேதங்கள் & சைவ சித்தாந்தம் (Grade 6)", desc: "தைத்திரீய சாந்தி மந்திரம், பதி-பசு-பாசம் & பஞ்ச மகா யக்ஞம்", url: "tharam-6.html", category: "பள்ளிக் கல்வி", badge: "Grade 6" },
  { title: "தரம் 7 — உபநிடத மகா வாக்கியங்கள் & கர்ம விதி (Grade 7)", desc: "பிரக்ஞானம் பிரம்ம, தத்வமஸி & புனர்ஜென்ம கர்ம நியதி", url: "tharam-7.html", category: "பள்ளிக் கல்வி", badge: "Grade 7" },
  { title: "தரம் 8 — பகவத் கீதை கர்ம யோகம் & வள்ளலார் (Grade 8)", desc: "கடமையைச் செய் பலனை எதிர்பாராதே & ஜீவகாருண்யம்", url: "tharam-8.html", category: "பள்ளிக் கல்வி", badge: "Grade 8" },
  { title: "தரம் 9 — ஆகமங்கள், ஆலய தத்துவம் & யோகம் (Grade 9)", desc: "உடலே ஆலயம், குண்டலினி சக்கரங்கள் & தியான அறிவியல்", url: "tharam-9.html", category: "பள்ளிக் கல்வி", badge: "Grade 9" },
  { title: "தரம் 10 — பதி பசு பாசம் & O/L வாழ்வியல் தேர்ச்சி (Grade 10)", desc: "சைவ சித்தாந்த முப்பொருள் உண்மை & முக்தி தத்துவம்", url: "tharam-10.html", category: "பள்ளிக் கல்வி", badge: "Grade 10" },
  { title: "தரம் 11 — கடோபநிடதம் & A/L தத்துவார்த்த ஒப்பாய்வு (Grade 11)", desc: "மரணத்தை வென்ற நசிகேதன் & பஞ்ச கோச உளவியல்", url: "tharam-11.html", category: "பள்ளிக் கல்வி", badge: "Grade 11" },
  { title: "தரம் 12 — ஜீவன் முக்தி, நடராஜர் & குவாண்டம் சங்கமம் (Grade 12)", desc: "உன்னத இல்லற வாழ்வு வழி அதிவேக முக்திப் பேறு", url: "tharam-12.html", category: "பள்ளிக் கல்வி", badge: "Grade 12" },

  // Canonical Paths
  { title: "சிவ நெறி — பன்னிரு திருமுறைகள் (Saiva Neri)", desc: "172 சிவத் திருப்பதிகங்கள், தேவாரப் பண்கள் & ஸ்ரீ ருத்ரம்", url: "saiva-neri.html", category: "ஆன்மீக நெறி", badge: "172 பாடல்கள்" },
  { title: "திருக்குறள் — உலகப் பொதுமறை அறநெறி (Thirukkural)", desc: "1330 அருங்குறள்கள், சினிமாத் திரைப்படங்கள் & இசை வெளியீடுகள்", url: "thirukkural.html", category: "ஆன்மீக நெறி", badge: "185 வெளியீடுகள்" },
  { title: "சுத்த சன்மார்க்கம் — வள்ளலார் பெருமான் (Sanmargam)", desc: "திருவருட்பா, ஜோதி வழிபாடு & பசிப்பிணி போக்கும் அன்னதானம்", url: "sanmargam.html", category: "ஆன்மீக நெறி", badge: "94 பாடல்கள்" },
  { title: "முருக நெறி — கௌமாரம் (Murugan)", desc: "கந்த சஷ்டி கவசம், திருப்புகழ் & அறுபடை வீடு திருவருள்", url: "murugan.html", category: "ஆன்மீக நெறி", badge: "முருகன்" },
  { title: "சக்தி நெறி — சாக்தம் (Sakthi)", desc: "அபிராமி அந்தாதி, லலிதா திரிசதி & தேவி போற்றிகள்", url: "sakthi.html", category: "ஆன்மீக நெறி", badge: "அம்பாள்" },
  { title: "விநாயகர் & வைணவ நெறி (Vinayagar & Vaishnavam)", desc: "விநாயகர் அகவல், திவ்யப் பிரபந்தம் & விஷ்ணு-கிருஷ்ண கானங்கள்", url: "vinayagar.html", category: "ஆன்மீக நெறி", badge: "விநாயகர்/வைணவம்" },
  { title: "காஞ்சி மகா பெரியவா அருளுரைகள் (Deivathin Kural)", desc: "வேத தர்மம், சனாதன சம்ஸ்கிருதி & மகா பெரியவா திவ்ய உபதேசங்கள்", url: "about.html", category: "குருவருள்", badge: "தெய்வத்தின் குரல்" }
];

function ensureUniversalSearchModal() {
  let modal = document.getElementById('universalSearchModal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id = 'universalSearchModal';
    modal.className = 'universal-search-modal';
    modal.onclick = function(e) { if (e.target === this) closeUniversalSearch(); };
    modal.innerHTML = `
      <div class="universal-search-box">
        <div class="universal-search-header">
          <span style="display:inline-flex; align-items:center; color:#38bdf8;"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg></span>
          <input type="text" id="universalSearchInput" class="universal-search-input" placeholder="குருகுல தேசத்தில் தேடுக... (எ.கா: தரம் 1, இல்லறம், குறள், PhD, யக்ஞம்)" autocomplete="off" oninput="handleUniversalSearchQuery(this.value)">
          <button type="button" class="universal-search-close" onclick="closeUniversalSearch()">Esc</button>
        </div>
        <div class="universal-search-results" id="universalSearchResults"></div>
      </div>
    `;
    document.body.appendChild(modal);
  }
  return modal;
}

function openUniversalSearch() {
  const modal = ensureUniversalSearchModal();
  modal.classList.add('open');
  const input = document.getElementById('universalSearchInput');
  if (input) {
    input.value = '';
    input.focus();
  }
  handleUniversalSearchQuery('');
}

function closeUniversalSearch() {
  const modal = document.getElementById('universalSearchModal');
  if (modal) modal.classList.remove('open');
}

function handleUniversalSearchQuery(q) {
  const container = document.getElementById('universalSearchResults');
  if (!container) return;

  const query = q.toLowerCase().trim();
  let results = [];

  if (!query) {
    results = UNIVERSAL_SEARCH_ITEMS.slice(0, 8);
  } else {
    results = UNIVERSAL_SEARCH_ITEMS.filter(item => {
      const haystack = (item.title + ' ' + item.desc + ' ' + item.category + ' ' + (item.badge || '')).toLowerCase();
      return haystack.includes(query);
    });

    if (window.GURUKULA_CATALOG && query.length >= 2) {
      let catalogMatches = [];
      Object.keys(window.GURUKULA_CATALOG).forEach(cat => {
        const list = window.GURUKULA_CATALOG[cat];
        if (Array.isArray(list)) {
          list.forEach(item => {
            const h = (item.title + ' ' + (item.lyrics || '') + ' ' + (item.meaning || '')).toLowerCase();
            if (h.includes(query)) {
              catalogMatches.push({
                title: item.title,
                desc: (item.meaning || item.lyrics || '').slice(0, 90) + '...',
                url: `${item.home_page || 'youtube.html'}?v=${encodeURIComponent(item.id)}`,
                category: item.neri_ta || 'குரு குல தேசம்',
                badge: item.type === 'film' ? '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2.18" ry="2.18"/><line x1="7" y1="2" x2="7" y2="22"/><line x1="17" y1="2" x2="17" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/><line x1="2" y1="7" x2="7" y2="7"/><line x1="2" y1="17" x2="7" y2="17"/><line x1="17" y1="17" x2="22" y2="17"/><line x1="17" y1="7" x2="22" y2="7"/></svg> படம்' : '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg> பாடல்'
              });
            }
          });
        }
      });
      results = results.concat(catalogMatches.slice(0, 10));
    }
  }

  if (results.length === 0) {
    container.innerHTML = `
      <div style="text-align:center; padding:30px 10px; color:#94a3b8;">
        <div style="display:flex; justify-content:center; margin-bottom:8px; color:var(--gold);"><svg class="gkd-icon" style="width:36px; height:36px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg></div>
        <div>"${q}" என்பதற்குரிய முடிவுகள் கிடைக்கவில்லை.</div>
        <div style="font-size:0.82rem; margin-top:4px; color:#64748b;">வேத தர்மம், குறள், தரம் 1-12, அல்லது இல்லறம் எனத் தேடிப் பாருங்கள்.</div>
      </div>
    `;
    return;
  }

  let html = '';
  if (!query) {
    html += '<div class="search-group-title"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg> பரிந்துரைக்கப்படும் முதன்மை வாழ்வியல் &amp; தர்மப் பாதைகள்:</div>';
  } else {
    html += `<div class="search-group-title"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg> கண்டறியப்பட்ட தேடல் முடிவுகள் (${results.length}):</div>`;
  }

  results.forEach(r => {
    html += `
      <a href="${r.url}" class="search-result-item" onclick="closeUniversalSearch()">
        <div class="search-item-info">
          <span class="search-item-title">${r.title}</span>
          <span class="search-item-desc">${r.desc}</span>
        </div>
        <span class="search-item-badge">${r.badge || r.category}</span>
      </a>
    `;
  });

  container.innerHTML = html;
}

// --------------------------------------------------------------------------
// APP SHELL DOM MOUNTING & CONTEXT RESOLUTION
// --------------------------------------------------------------------------
function resolvePageContext() {
  const path = window.location.pathname.toLowerCase();
  const filename = path.split('/').pop() || 'index.html';

  const contextMap = {
    'index.html': { root: 'ஆசிரம முகப்பு', stage: 'வித்யாபீடம்', rootLink: 'index.html', title: 'ஆன்மீகப் பெருவெளி', desc: '580 பக்தி இசை வெளியீடுகள்' },
    'kalvi.html': { root: 'பாடத்திட்டம்', stage: 'வாழ்வியல் சாதனா', rootLink: 'kalvi.html', title: 'வாழ்வியல் மையம்', desc: '12 வாழ்வியல் நிலைகள் வழிகாட்டி' },
    'school.html': { root: 'பாடத்திட்டம்', stage: 'வித்யா குடீரம்', rootLink: 'school.html', title: 'குருகுல இணையப் பள்ளி போர்டல்', desc: '21-ஆம் நூற்றாண்டு நவீன மாணவர் கற்றல் தளம்' },
    'syllabus.html': { root: 'பாடத்திட்டம்', stage: 'பாடத்திட்டம்', rootLink: 'syllabus.html', title: 'பதஞ்சலி 7-படிநிலை வரைபடம்', desc: 'WBS முறைசார் பாடநெறி & பதஞ்சலி 7-படிநிலை மதிப்பீடு' },
    'books.html': { root: 'பாடநூல்கள்', stage: '7 ஆசிரம நூல்கள்', rootLink: 'books.html', title: '7 ஆசிரமப் பாடநூல்கள் மின்னூல் அரங்கம்', desc: 'தரம் 1 முதல் 12 வரை 7 நூல்கள் முழு வாசிப்பு' },
    'classes.html': { root: 'பாடத்திட்டம்', stage: 'வகுப்புகள்', rootLink: 'classes.html', title: 'பாடநெறி நேரடி வகுப்புகள் & அட்டவணை', desc: 'குருகுல முறை நேரடிப் பயிற்சி & வழிகாட்டல்' },
    'virtues.html': { root: 'பாடத்திட்டம்', stage: 'நற்பண்புகள்', rootLink: 'virtues.html', title: 'அகர வரிசை நற்பண்பு நெறிமுறை', desc: '30+ நற்பண்புகள் • 4 வாழ்வியல் பருவங்கள்' },
    'grihastha.html': { root: 'வாழ்வியல் சாதனா', stage: 'இல்லற நெறி', rootLink: 'grihastha.html', title: 'இல்லற தர்ம சாசனம்', desc: 'பஞ்ச மகா யக்ஞ டிராக்கர் & குடும்ப சாசனம்' },
    'siddha.html': { root: 'வாழ்வியல் சாதனா', stage: 'சித்தர் வாழ்வியல்', rootLink: 'siddha.html', title: 'பதினெண் சித்தர் வாழ்வியல் & மூலிகைகள்', desc: 'முப்பிணி சமநிலை & மூலிகை மருத்துவம்' },

    // Stage 1: பாலப் பருவம் (Grades 1 - 4 • அற அடித்தளம் & புராணங்கள்)
    'tharam-1.html': { root: 'பாலப் பருவம் (1-4)', stage: 'தரம் 1', rootLink: 'school.html', title: 'தரம் 1 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'பாலப் பருவ அன்பு & இல்லறத் தொடக்கப் பழக்கங்கள்' },
    'tharam-2.html': { root: 'பாலப் பருவம் (1-4)', stage: 'தரம் 2', rootLink: 'school.html', title: 'தரம் 2 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'சிவ சின்னங்கள், பக்தி & இல்லற தர்மம்' },
    'tharam-3.html': { root: 'பாலப் பருவம் (1-4)', stage: 'தரம் 3', rootLink: 'school.html', title: 'தரம் 3 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'நல்வழி, ஒழுக்கம் & ஆசாரக் கல்வி' },
    'tharam-4.html': { root: 'பாலப் பருவம் (1-4)', stage: 'தரம் 4', rootLink: 'school.html', title: 'தரம் 4 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'கொன்றை வேந்தன் & இல்லற நன்னெறி' },
    'vinayagar.html': { root: 'பாலப் பருவம் (1-4)', stage: 'ஆரம்பக் கல்வித் தெய்வம்', rootLink: 'vinayagar.html', title: 'விநாயகர் அகவல் & மூல கணபதி', desc: 'தரம் 1–3 நற்துணை & நற்சொல் பாடம்' },
    'murugan.html': { root: 'பாலப் பருவம் (1-4)', stage: 'ஒழுக்க நெறி', rootLink: 'murugan.html', title: 'தமிழ் தெய்வம் முருகன் & கந்த சஷ்டி', desc: 'தரம் 3–7 நற்துணை & நற்செய்கை பாடம்' },

    // Stage 2: இளம் பருவம் (Grades 5 - 8 • திருமுறைகள், பண்பாடு & சமூகம்)
    'tharam-5.html': { root: 'இளம் பருவம் (5-8)', stage: 'தரம் 5', rootLink: 'school.html', title: 'தரம் 5 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'திருமுறைகள் & சுற்றந்தழால் தர்மம்' },
    'tharam-6.html': { root: 'இளம் பருவம் (5-8)', stage: 'தரம் 6', rootLink: 'school.html', title: 'தரம் 6 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'சைவ சித்தாந்த ஆரம்ப நெறி & கடமை உணர்வு' },
    'tharam-7.html': { root: 'இளம் பருவம் (5-8)', stage: 'தரம் 7', rootLink: 'school.html', title: 'தரம் 7 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'திருமுறைகள் & நாயன்மார் தியாக வரலாறு' },
    'tharam-8.html': { root: 'இளம் பருவம் (5-8)', stage: 'தரம் 8', rootLink: 'school.html', title: 'தரம் 8 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'பொறையுடைமை, ஆசிரம தர்மம் & ஆலய தத்துவம்' },
    'panpaadu.html': { root: 'இளம் பருவம் (5-8)', stage: 'பண்பாட்டு நெறி', rootLink: 'panpaadu.html', title: 'தமிழர் பண்பாடு & 12 மாத விழாக்கள்', desc: 'தரம் 6–8 நற்சொல் & நற்செய்கை பாடம்' },
    'vaishnava.html': { root: 'இளம் பருவம் (5-8)', stage: 'பக்தி இலக்கியம்', rootLink: 'vaishnava.html', title: 'அரங்கன் & கிருஷ்ணர் வைணவம்', desc: 'தரம் 2–5 & 7 நற்துணை பாடம்' },
    'sakthi.html': { root: 'இளம் பருவம் (5-8)', stage: 'சக்தி உபாசனை', rootLink: 'sakthi.html', title: 'அம்பிகை சக்தி நெறி & அபிராமி அந்தாதி', desc: 'தரம் 4–8 நற்துணை பாடம்' },

    // Stage 3: உயர்நிலைப் பருவம் (Grades 9 - 10 • அறநெறி, வள்ளலார் & சைவ சித்தாந்தம்)
    'tharam-9.html': { root: 'உயர்நிலைப் பருவம் (9-10)', stage: 'தரம் 9', rootLink: 'school.html', title: 'தரம் 9 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'சான்றாண்மை, புலனடக்கம் & குடும்ப மாண்பு' },
    'tharam-10.html': { root: 'உயர்நிலைப் பருவம் (9-10)', stage: 'தரம் 10', rootLink: 'school.html', title: 'தரம் 10 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'O/L வாழ்வியல் நன்னெறி & பதி-பசு-பாச ஆய்வு' },
    'thirukkural.html': { root: 'உயர்நிலைப் பருவம் (9-10)', stage: 'முதன்மை அறநூல்', rootLink: 'thirukkural.html', title: 'திருக்குறள் (1330 அருங்குறள்கள்)', desc: 'தரம் 1–12 நல்லறம் & நன்னெறி பாடம்' },
    'saiva-neri.html': { root: 'உயர்நிலைப் பருவம் (9-10)', stage: 'சைவ சித்தாந்தம்', rootLink: 'saiva-neri.html', title: 'பன்னிரு திருமுறைகள் & 172 பதிகங்கள்', desc: 'தரம் 5–12 நற்துணை & நற்சிந்தனை பாடம்' },
    'sanmargam.html': { root: 'உயர்நிலைப் பருவம் (9-10)', stage: 'சன்மார்க்க நெறி', rootLink: 'sanmargam.html', title: 'வள்ளலார் சுத்த சன்மார்க்கம் & திருவருட்பா', desc: 'தரம் 9–10 & 12 நற்சிந்தனை பாடம்' },

    // Stage 4: மேல்நிலை & உயர்கல்வி (Grades 11 - 12 & வேத-நவீன உயர்கல்வி)
    'tharam-11.html': { root: 'மேல்நிலை & உயர்கல்வி', stage: 'தரம் 11', rootLink: 'higher-studies.html', title: 'தரம் 11 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'A/L உயர்தர தத்துவ ஒப்பாய்வு & சிவஞானபோதம்' },
    'tharam-12.html': { root: 'மேல்நிலை & உயர்கல்வி', stage: 'தரம் 12', rootLink: 'higher-studies.html', title: 'தரம் 12 — 7 ஆசிரமப் பாடநூல்கள்', desc: 'உன்னத இல்லற தர்மம் வழி ஆத்ம நிர்வாணம் / முக்தி' },
    'higher-studies.html': { root: 'மேல்நிலை & உயர்கல்வி', stage: 'வித்யாபீடம்', rootLink: 'higher-studies.html', title: 'வேதாந்த வித்யாபீடம் — வேத-நவீன உயர்கல்வி', desc: 'பிரஸ்தானத்ரயம், மெய்கண்ட சாத்திரங்கள் & அத்வைத ஆய்வு' },
    'about.html': { root: 'மேல்நிலை & உயர்கல்வி', stage: 'வேதாந்த ஆய்வு', rootLink: 'about.html', title: 'காஞ்சி மகா பெரியவா அருளுரைகள் & தெய்வத்தின் குரல்', desc: 'தரம் 11–12 & உயர்கல்வி வேதாந்த நன்னெறி' },

    // பாட ஆதாரக் களஞ்சியம் (Curriculum Media & Source Archives)
    'irai-isai-virundhu.html': { root: 'பாட ஆதாரங்கள்', stage: 'இசை அரங்கம்', rootLink: 'irai-isai-virundhu.html', title: 'இறை இசை விருந்து (600+)', desc: 'தரம் 1–6 நற்சொல் பண்ணிசைப் பாடம்' },
    'youtube.html': { root: 'பாட ஆதாரங்கள்', stage: 'காணொளிகள்', rootLink: 'youtube.html', title: 'YouTube காணொளி ஆய்வகம்', desc: '12 வகுப்புகளுக்கான 924 கல்வி & ஆன்மிகக் காணொளிகள்' },
    'sannidhis.html': { root: 'பாட ஆதாரங்கள்', stage: 'சந்நிதிகள்', rootLink: 'sannidhis.html', title: '8 ஆசிரம சந்நிதிகள் காட்சியகம்', desc: 'திருக்கோயில் வழிபாட்டின் தத்துவம்' },
    'moola-nool.html': { root: 'பாட ஆதாரங்கள்', stage: 'சுவடிகள்', rootLink: 'moola-nool.html', title: 'மூல நூல் களஞ்சியம் (சாத்திரங்கள்)', desc: 'ஓலைச்சுவடி மூல நூல்கள்' },
    'google-site.html': { root: 'இணைப்பு', stage: 'கூகிள் தளம்', rootLink: 'google-site.html', title: 'அதிகாரப்பூர்வ கூகிள் தளம்', desc: 'Google Sites நேரடி பார்வை' },
    'review_quality.html': { root: 'பாட ஆதாரங்கள்', stage: 'திரைத் தரம்', rootLink: 'review_quality.html', title: 'திரைத் தர ஆய்வு அரங்கம்', desc: 'திருக்குறள் மாஸ்டர் சினிமா ஆய்வு' },
    'help.html': { root: 'உதவி மையம்', stage: 'வழிகாட்டி', rootLink: 'help.html', title: 'உதவி & வழிகாட்டல் மையம் (Help & Support)', desc: 'மாணவர், ஆசான் & பயனர் வழிகாட்டிகள்' }
  };

  return contextMap[filename] || { root: 'குரு குல தேசம்', stage: 'பாட அரங்கம்', rootLink: 'school.html', title: 'ஆன்மீகக் களஞ்சியம்', desc: '' };
}


/* ========================================================================== */
/* GURUKULA CONTEXT-SENSITIVE TOP MENU TABS & APP SHELL                       */
/* ========================================================================== */

function getContextTabsForPage() {
  const path = window.location.pathname.toLowerCase();
  const filename = path.split('/').pop() || 'index.html';

  // 1. Grade / Tharam Pages (tharam-1.html to tharam-12.html)
  const gradeMatch = filename.match(/^tharam-(\d+)\.html$/);
  if (gradeMatch) {
    const gradeNum = parseInt(gradeMatch[1], 10);
    const prevGrade = gradeNum > 1 ? `tharam-${gradeNum - 1}.html` : null;
    const nextGrade = gradeNum < 12 ? `tharam-${gradeNum + 1}.html` : null;

    return [
      { id: 'tab-units', icon: GKD_ICONS.book, label: 'பாட அலகுகள்', action: "scrollToSection('courseUnits', 'lessonUnitPanel1')" },
      { id: 'tab-virtues', icon: GKD_ICONS.virtues, label: 'நற்பண்பு நெறி', action: "scrollToSection('gradeVirtueBox')" },
      { id: 'tab-diagram', icon: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>', label: 'காட்சி விளக்கம்', action: "scrollToSection('visualDiagramCard')" },
      { id: 'tab-quiz', icon: GKD_ICONS.question, label: 'சுய வினாடி-வினா', action: "scrollToSection('quizSection')" },
      { id: 'tab-sadhana', icon: GKD_ICONS.deepam, label: 'தினசரி சாதனை', action: "scrollToSection('sadhanaBox')" },
      ...(prevGrade ? [{ id: 'tab-prev', icon: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="11 17 6 12 11 7"/><polyline points="18 17 13 12 18 7"/></svg>', label: `தரம் ${gradeNum - 1}`, href: prevGrade }] : []),
      ...(nextGrade ? [{ id: 'tab-next', icon: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="13 17 18 12 13 7"/><polyline points="6 17 11 12 6 7"/></svg>', label: `தரம் ${gradeNum + 1}`, href: nextGrade }] : []),
      { id: 'tab-all-grades', icon: GKD_ICONS.leaf, label: '12 வாழ்வியல் நிலைகள்', href: 'kalvi.html' }
    ];
  }

  // 2. Curriculum Hub (kalvi.html)
  if (filename === 'kalvi.html') {
    return [
      { id: 'tab-overview', icon: GKD_ICONS.leaf, label: 'வாழ்வியல் நெறி அறிமுகம்', action: "scrollToSection('kalviOverview')", active: true },
      { id: 'tab-grades', icon: GKD_ICONS.book, label: '12 வகுப்புகள் பாடநெறி', action: "scrollToSection('gradesPortalSection')" },
      { id: 'tab-stages', icon: GKD_ICONS.virtues, label: '4 வாழ்வியல் பருவங்கள்', action: "scrollToSection('virtue-mapping')" },
      { id: 'tab-tracker', icon: GKD_ICONS.check, label: 'பஞ்ச மகா யக்ஞ டிராக்கர்', action: "scrollToSection('grihasthaTracker')" },
      { id: 'tab-charter', icon: GKD_ICONS.scroll, label: 'குடும்ப சாசனம்', action: "scrollToSection('familyCharter')" },
      { id: 'tab-portals', icon: GKD_ICONS.temple, label: 'வித்யாபீடங்கள்', action: "scrollToSection('relatedPortals')" },
      { id: 'tab-school', icon: GKD_ICONS.school, label: 'இணையப் பள்ளி', href: 'school.html' },
      { id: 'tab-higher', icon: GKD_ICONS.science, label: 'உயர்கல்வி', href: 'higher-studies.html' },
      { id: 'tab-syllabus', icon: GKD_ICONS.scroll, label: 'முழு பாடத்திட்டம்', href: 'syllabus.html' }
    ];
  }

  // 2b. Gurukula Academy Portal (school.html)
  if (filename === 'school.html') {
    return [
      { id: 'tab-portal', icon: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>', label: 'மாணவர் போர்டல்', action: "scrollToSection('portalDashboard')", active: true },
      { id: 'tab-hall', icon: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>', label: 'தியான & படிப்பு அரங்கம்', action: "scrollToSection('focusStudyHall')" },
      { id: 'tab-cert', icon: GKD_ICONS.scroll, label: 'பட்டயச் சான்றிதழ்', action: "scrollToSection('certificateSection')" },
      { id: 'tab-cards', icon: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>', label: 'நினைவாற்றல் அட்டைகள்', action: "scrollToSection('flashcardsSection')" },
      { id: 'tab-parent', icon: GKD_ICONS.om, label: 'பெற்றோர் வழிகாட்டி', action: "scrollToSection('parentGuide')" },
      { id: 'tab-roadmap', icon: '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>', label: '12 தரப் பாடநெறி', action: "scrollToSection('roadmapSection')" },
      { id: 'tab-tracker', icon: GKD_ICONS.check, label: 'தினசரி தர்ம டிராக்கர்', href: 'kalvi.html#grihasthaTracker' },
      { id: 'tab-charter', icon: GKD_ICONS.scroll, label: 'குடும்ப சாசனம்', href: 'kalvi.html#familyCharter' }
    ];
  }

  // 2c. Higher Studies Vidyapeeth (higher-studies.html)
  if (filename === 'higher-studies.html') {
    return [
      { id: 'tab-hs-hero', icon: GKD_ICONS.temple, label: 'வித்யாபீட அறிமுகம்', action: "scrollToSection('vidyaHero')", active: true },
      { id: 'tab-hs-ug', icon: GKD_ICONS.scroll, label: 'இளநிலை: பிரஸ்தானத்ரயம்', action: "scrollToSection('tierUG')" },
      { id: 'tab-hs-pg', icon: GKD_ICONS.trishul, label: 'முதுநிலை: மெய்கண்ட சாத்திரங்கள்', action: "scrollToSection('tierPG')" },
      { id: 'tab-hs-phd', icon: GKD_ICONS.crown, label: 'கலாநிதி ஆய்வுப் பீடம்', action: "scrollToSection('tierPhD')" },
      { id: 'tab-hs-fusion', icon: GKD_ICONS.science, label: '8 தூண்கள் ஆய்வு', action: "scrollToSection('stemFusionSection')" },
      { id: 'tab-hs-glossary', icon: GKD_ICONS.book, label: 'வேதாந்தக் கலைச்சொற்கள்', action: "scrollToSection('glossarySection')" },
      { id: 'tab-hs-cert', icon: GKD_ICONS.scroll, label: 'ஆய்வுப் பட்டயம்', action: "scrollToSection('fellowshipSection')" },
      { id: 'tab-hs-school', icon: GKD_ICONS.school, label: 'இணையப் பள்ளி', href: 'school.html' },
      { id: 'tab-hs-grades', icon: GKD_ICONS.leaf, label: '12 நிலைகள்', href: 'kalvi.html' }
    ];
  }

  // 3. Virtues Matrix (virtues.html)
  if (filename === 'virtues.html') {
    return [
      { id: 'tab-all', icon: GKD_ICONS.flame, label: 'அனைத்து நற்பண்புகள் (30+)', action: "filterVirtues('all')", active: true },
      { id: 'tab-t1', icon: '<svg class="gkd-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7" fill="#22c55e"/></svg>', label: 'பருவம் 1: அறிதல் (தரம் 1-4)', action: "filterVirtues('tier-1')" },
      { id: 'tab-t2', icon: '<svg class="gkd-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7" fill="#eab308"/></svg>', label: 'பருவம் 2: செய்தல் (தரம் 5-8)', action: "filterVirtues('tier-2')" },
      { id: 'tab-t3', icon: '<svg class="gkd-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7" fill="#ef4444"/></svg>', label: 'பருவம் 3: காத்தல் (தரம் 9-12)', action: "filterVirtues('tier-3')" },
      { id: 'tab-kalvi', icon: GKD_ICONS.leaf, label: 'வாழ்வியல் மையம்', href: 'kalvi.html' }
    ];
  }

  // 4. Master Home (index.html - Guru Kula Desam Sanctuary)
  if (filename === 'index.html' || filename === '') {
    return [
      { id: 'tab-home', icon: GKD_ICONS.temple, label: 'குருகுல முகப்பு', action: "scrollToSection('curriculumOverview')", active: true },
      { id: 'tab-stages', icon: GKD_ICONS.grad, label: '5 கல்விப் பருவங்கள் (1–12 & உயர்கல்வி)', action: "scrollToSection('stagesSection')" },
      { id: 'tab-books', icon: GKD_ICONS.book, label: '7 ஆசிரமப் பாடநூல்கள்', action: "scrollToSection('booksSection')" },
      { id: 'tab-3ds', icon: GKD_ICONS.deepam, label: '3 Ds வாழ்வியல் சாதனா', action: "scrollToSection('sadhanaSection')" },
      { id: 'tab-school', icon: GKD_ICONS.school, label: 'வித்யா குடீரம் வகுப்பறை', href: 'school.html' },
      { id: 'tab-stories', icon: GKD_ICONS.scroll, label: '24 புராணக் கதை நூலகம்', href: 'puranas.html' },
      { id: 'tab-isai', icon: GKD_ICONS.music, label: 'இறை இசை & காணொளிகள் (924)', href: 'youtube.html' }
    ];
  }

  // 5. Saiva Neri (saiva-neri.html)
  if (filename === 'saiva-neri.html') {
    return [
      { id: 'tab-all-shiva', icon: GKD_ICONS.trishul, label: 'அனைத்து சிவப்பதிகங்கள் (172)', action: "setTypeFilter('all')", active: true },
      { id: 'tab-thevaram', icon: GKD_ICONS.leaf, label: 'தேவாரம்', action: "filterByText('தேவாரம்')" },
      { id: 'tab-thiruvasagam', icon: GKD_ICONS.om, label: 'திருவாசகம்', action: "filterByText('திருவாசகம்')" },
      { id: 'tab-thirumandhiram', icon: GKD_ICONS.om, label: 'திருமந்திரம்', action: "filterByText('திருமந்திரம்')" },
      { id: 'tab-rudram', icon: GKD_ICONS.flame, label: 'ஸ்ரீ ருத்ரம்', action: "filterByText('ருத்ரம்')" }
    ];
  }

  // 6. Traditions / Deities
  if (['murugan.html', 'sakthi.html', 'vinayagar.html', 'vaishnava.html'].includes(filename)) {
    return [
      { id: 'tab-murugan', icon: GKD_ICONS.trishul, label: 'முருகன் (Kaumaram)', href: 'murugan.html', active: filename === 'murugan.html' },
      { id: 'tab-sakthi', icon: GKD_ICONS.lotus, label: 'சக்தி (Shaktham)', href: 'sakthi.html', active: filename === 'sakthi.html' },
      { id: 'tab-vinayagar', icon: GKD_ICONS.ganesha, label: 'விநாயகர் (Ganapathyam)', href: 'vinayagar.html', active: filename === 'vinayagar.html' },
      { id: 'tab-vaishnava', icon: GKD_ICONS.lotus, label: 'வைணவம் (Vaishnavam)', href: 'vaishnava.html', active: filename === 'vaishnava.html' }
    ];
  }

  // 7. Thirukkural (thirukkural.html)
  if (filename === 'thirukkural.html') {
    return [
      { id: 'tab-all-tk', icon: GKD_ICONS.book, label: 'அனைத்து குறள்கள் (185)', action: "setTypeFilter('all')", active: true },
      { id: 'tab-illaraviyal', icon: GKD_ICONS.home, label: 'இல்லறவியல் (20)', action: "filterIllaraviyal()" },
      { id: 'tab-aram', icon: GKD_ICONS.leaf, label: 'அறத்துப்பால்', action: "filterByText('அறத்துப்பால்')" },
      { id: 'tab-porul', icon: GKD_ICONS.crown, label: 'பொருட்பால்', action: "filterByText('பொருட்பால்')" },
      { id: 'tab-inbam', icon: GKD_ICONS.lotus, label: 'காமத்துப்பால்', action: "filterByText('காமத்துப்பால்')" },
      { id: 'tab-films-tk', icon: GKD_ICONS.cinema, label: 'குறள் திரைப்படங்கள்', action: "setTypeFilter('film')" },
      { id: 'tab-review-qa', icon: GKD_ICONS.science, label: 'திரைப் பரிசோதனை கூடம் (QA)', href: 'review_quality.html' }
    ];
  }

  // 7b. Film Quality Screening Room (review_quality.html)
  if (filename === 'review_quality.html') {
    return [
      { id: 'tab-rev-5', icon: GKD_ICONS.home, label: 'அதி 5 (இல்வாழ்க்கை)', action: "loadChapter(5)" },
      { id: 'tab-rev-8', icon: GKD_ICONS.lotus, label: 'அதி 8 (அன்புடைமை)', action: "loadChapter(8)" },
      { id: 'tab-rev-16', icon: GKD_ICONS.temple, label: 'அதி 16 (பொறையுடைமை)', action: "loadChapter(16)" },
      { id: 'tab-rev-26', icon: GKD_ICONS.leaf, label: 'அதி 26 (புலால்)', action: "loadChapter(26)" },
      { id: 'tab-rev-27', icon: GKD_ICONS.om, label: 'அதி 27 (தவம்)', action: "loadChapter(27)" },
      { id: 'tab-rev-52', icon: GKD_ICONS.crown, label: 'அதி 52 (தெரிந்து)', action: "loadChapter(52)" },
      { id: 'tab-rev-54', icon: GKD_ICONS.target, label: 'அதி 54 (பொச்சா)', action: "loadChapter(54)" },
      { id: 'tab-rev-57', icon: GKD_ICONS.book, label: 'அதி 57 (வெருவந்த)', action: "loadChapter(57)" },
      { id: 'tab-rev-61', icon: GKD_ICONS.flame, label: 'அதி 61 (மடி)', action: "loadChapter(61)" },
      { id: 'tab-rev-back', icon: GKD_ICONS.book, label: 'திருக்குறள் தளம்', href: 'thirukkural.html' }
    ];
  }

  // 8. Sanmargam (sanmargam.html)
  if (filename === 'sanmargam.html') {
    return [
      { id: 'tab-all-san', icon: GKD_ICONS.deepam, label: 'திருவருட்பா படைப்புகள் (94)', action: "setTypeFilter('all')", active: true },
      { id: 'tab-jeeva', icon: GKD_ICONS.flame, label: 'ஜீவகாருண்யம்', action: "filterByText('ஜீவகாருண்யம்')" },
      { id: 'tab-jyoti', icon: GKD_ICONS.deepam, label: 'ஜோதி வழிபாடு', action: "filterByText('ஜோதி')" },
      { id: 'tab-audio-san', icon: GKD_ICONS.music, label: 'சன்மார்க்க இசை', action: "setTypeFilter('audio')" }
    ];
  }

  // 9. Irai Isai Virundhu (irai-isai-virundhu.html)
  if (filename === 'irai-isai-virundhu.html') {
    return [
      { id: 'tab-isai-all', icon: GKD_ICONS.music, label: '5 சிறப்புப் படைப்புகள்', action: "setTypeFilter('all')", active: true },
      { id: 'tab-isai-palum', icon: GKD_ICONS.deepam, label: 'பாலும் தெளிதேனும்', action: "filterByText('பாலும்')" },
      { id: 'tab-isai-guru', icon: GKD_ICONS.pranam, label: 'குரு வணக்கம்', action: "filterByText('குரு வணக்கம்')" },
      { id: 'tab-isai-kandhar', icon: GKD_ICONS.trishul, label: 'கந்தர் அநுபூதி', action: "filterByText('அநுபூதி')" },
      { id: 'tab-isai-bharathi', icon: GKD_ICONS.temple, label: 'பாரதியார் கானம்', action: "filterByText('பாரதியார்')" },
      { id: 'tab-isai-sivapuranam', icon: GKD_ICONS.deepam, label: 'சிவபுராணம்', action: "filterByText('சிவபுராணம்')" },
      { id: 'tab-isai-yt', icon: GKD_ICONS.play, label: 'காணொளிகள்', href: 'youtube.html' }
    ];
  }

  // 10. YouTube Vault (youtube.html)
  if (filename === 'youtube.html') {
    return [
      { id: 'tab-yt-all', icon: GKD_ICONS.play, label: 'அனைத்து காணொளிகள் (580)', action: "setTypeFilter('all')", active: true },
      { id: 'tab-yt-films', icon: GKD_ICONS.cinema, label: 'திரைப்படங்கள்', action: "setTypeFilter('film')" },
      { id: 'tab-yt-audio', icon: GKD_ICONS.music, label: 'இசைப் பாடல்கள்', action: "setTypeFilter('audio')" },
      { id: 'tab-yt-isai', icon: GKD_ICONS.music, label: 'இறை இசை', href: 'irai-isai-virundhu.html' },
      { id: 'tab-yt-saiva', icon: GKD_ICONS.trishul, label: 'சைவ நெறி', href: 'saiva-neri.html' },
      { id: 'tab-yt-kural', icon: GKD_ICONS.book, label: 'திருக்குறள்', href: 'thirukkural.html' }
    ];
  }

  // 11. About / Periyava (about.html)
  if (filename === 'about.html') {
    return [
      { id: 'tab-periyava-darshan', icon: GKD_ICONS.flame, label: 'மகா பெரியவா தரிசனம்', action: "scrollToSection('darshanSection')", active: true },
      { id: 'tab-deivathin-kural', icon: GKD_ICONS.book, label: 'தெய்வத்தின் குரல்', action: "scrollToSection('teachingsSection')" },
      { id: 'tab-vedic-preservation', icon: GKD_ICONS.om, label: 'வேத சம்ரக்ஷணம்', action: "scrollToSection('vedicSection')" },
      { id: 'tab-hq-address', icon: GKD_ICONS.mapPin, label: 'மைய முகவரி', action: "scrollToSection('siteFooter')" }
    ];
  }

  // 12. Syllabus (syllabus.html)
  if (filename === 'syllabus.html') {
    return [
      { id: 'tab-syl-patanjali', icon: GKD_ICONS.om, label: 'பதஞ்சலி 7 படிநிலைகள்', action: "scrollToSection('patanjaliSyllabus')", active: true },
      { id: 'tab-syl-meter', icon: GKD_ICONS.search, label: 'சுய ஆய்வு மதிப்பீடு', action: "scrollToSection('patanjaliAssessmentTool')" },
      { id: 'tab-syl-virtues', icon: GKD_ICONS.virtues, label: '4 வாழ்வியல் பருவங்கள்', action: "scrollToSection('virtue-mapping')" },
      { id: 'tab-syl-grades', icon: GKD_ICONS.leaf, label: '12 வகுப்புகள் பாடநெறி', href: 'kalvi.html' },
      { id: 'tab-syl-classes', icon: GKD_ICONS.clock, label: 'வகுப்பு அட்டவணை', href: 'classes.html' }
    ];
  }

  // 13. Classes (classes.html)
  if (filename === 'classes.html') {
    return [
      { id: 'tab-classes-overview', icon: GKD_ICONS.temple, label: 'வகுப்புகள் அட்டவணை', action: "scrollToSection('timetableSection')", active: true },
      { id: 'tab-classes-syl', icon: GKD_ICONS.book, label: 'முழு பாடத்திட்டம்', href: 'syllabus.html' },
      { id: 'tab-classes-grades', icon: GKD_ICONS.leaf, label: '12 வாழ்வியல் நிலைகள்', href: 'kalvi.html' },
      { id: 'tab-classes-school', icon: GKD_ICONS.school, label: 'இணையப் பள்ளி', href: 'school.html' }
    ];
  }

  // 14. Google Sites Mirror (google-site.html)
  if (filename === 'google-site.html') {
    return [
      { id: 'tab-gs-frame', icon: GKD_ICONS.globe, label: 'கூகிள் தளம்', action: "scrollToSection('googleSiteLinks')", active: true },
      { id: 'tab-gs-about', icon: GKD_ICONS.temple, label: 'குருவருள்', href: 'about.html' },
      { id: 'tab-gs-home', icon: GKD_ICONS.home, label: 'முகப்பு', href: 'index.html' }
    ];
  }

  // 15. Help & Support Hub (help.html)
  if (filename === 'help.html') {
    return [
      { id: 'tab-help-student', icon: GKD_ICONS.grad, label: 'மாணவர் வழிகாட்டி', action: "scrollToSection('studentGuideSection')", active: true },
      { id: 'tab-help-guru', icon: GKD_ICONS.school, label: 'ஆசான் வழிகாட்டி', action: "scrollToSection('guruGuideSection')" },
      { id: 'tab-help-user', icon: GKD_ICONS.user, label: 'பயனர் வழிகாட்டி', action: "scrollToSection('userGuideSection')" },
      { id: 'tab-help-faq', icon: GKD_ICONS.question, label: 'பொதுக் கேள்விகள் (FAQ)', action: "scrollToSection('faqSection')" },
      { id: 'tab-help-school', icon: GKD_ICONS.school, label: 'இணையப் பள்ளி', href: 'school.html' }
    ];
  }

  // Default fallback
  return [
    { id: 'tab-home', icon: GKD_ICONS.home, label: 'முகப்பு', href: 'index.html' },
    { id: 'tab-kalvi', icon: GKD_ICONS.leaf, label: 'வாழ்வியல் நெறி', href: 'kalvi.html' },
    { id: 'tab-virtues', icon: GKD_ICONS.virtues, label: 'நற்பண்புகள்', href: 'virtues.html' },
    { id: 'tab-saiva', icon: GKD_ICONS.om, label: 'சைவ நெறி', href: 'saiva-neri.html' }
  ];
}

function scrollToSection(id, optionalTabId) {
  if (optionalTabId && typeof switchCourseTab === 'function') {
    switchCourseTab(optionalTabId);
  }
  let el = document.getElementById(id) || document.querySelector('.' + id);
  if (!el) {
    const fallbacks = {
      'courseUnits': ['#course-content-start', '#unit-panel-1', '.sheets-grid', '#sheets-section', '.course-layout', '#curriculumGrid'],
      'gradeVirtueBox': ['#syllabus-highlights', '.scripture-study-section', '#side-group-virtue', '.virtue-card', '#virtue-mapping', '.virtue-section'],
      'visualDiagramCard': ['.lesson-hero-visual-card', '.visual-card', '.infographic-card', '.lesson-video-microclip-card', '.poster-container'],
      'quizSection': ['.interactive-quiz', '.quiz-card', '.quiz-container', '.quiz-panel', '#quizSection'],
      'sadhanaBox': ['.sadhana-box', '#grihasthaTracker', '#familyCharter']
    };
    if (fallbacks[id]) {
      for (let i = 0; i < fallbacks[id].length; i++) {
        el = document.querySelector(fallbacks[id][i]);
        if (el) break;
      }
    }
  }
  if (el) {
    const yOffset = -75;
    const y = el.getBoundingClientRect().top + window.pageYOffset + yOffset;
    window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
  }
}

function filterByText(keyword) {
  const searchInput = document.getElementById('contextQuickSearch') || document.getElementById('searchInput');
  if (searchInput) {
    searchInput.value = keyword;
    handleContextSearch(keyword);
  }
}

function renderTopBreadcrumbBar() {
  const headerContainer = document.querySelector('.context-bar-container') || document.querySelector('.header-container');
  if (!headerContainer) return;

  // 1. Remove or hide obsolete duplicate main-nav or fixed hamburger button
  const oldNav = document.getElementById('mainNav');
  if (oldNav) oldNav.style.display = 'none';

  const oldHamburger = headerContainer.querySelector('.primary-hamburger-btn');
  if (oldHamburger && oldHamburger.parentNode) oldHamburger.parentNode.removeChild(oldHamburger);

  // 2. If any in-page navigation tabs are inside headerContainer, move them down into main-content!
  const existingTabs = headerContainer.querySelector('#contextTabsNav');
  if (existingTabs) {
    existingTabs.classList.remove('context-tabs-nav');
    existingTabs.classList.add('inpage-content-nav');
    const main = document.querySelector('main.main-content');
    if (main && !main.contains(existingTabs)) {
      const insertTarget = main.querySelector('.controls-panel, .page-visual-showcase, .visual-heritage-split-section, .hero-banner') || main.firstChild;
      if (insertTarget && insertTarget.parentNode === main) {
        main.insertBefore(existingTabs, insertTarget);
      } else {
        main.prepend(existingTabs);
      }
    } else if (!main) {
      existingTabs.parentNode.removeChild(existingTabs);
    }
  }

  const existingTools = document.querySelector('.header-right-tools');
  if (existingTools && existingTools.parentNode) existingTools.parentNode.removeChild(existingTools);

  // 3. Resolve page context and links
  const ctx = resolvePageContext();
  const filename = (window.location.pathname.split('/').pop() || 'index.html').toLowerCase();

  let rootLink = 'index.html';
  if (ctx.root === 'வாழ்வியல்' || ctx.root === 'கல்வி' || ctx.root === 'பாடத்திட்டம்' || ctx.root === 'வகுப்புகள்') {
    rootLink = 'kalvi.html';
  } else if (ctx.root === 'சைவ நெறி' || ctx.root === 'வழிபாட்டு நெறி') {
    rootLink = 'saiva-neri.html';
  } else if (ctx.root === 'தமிழ்மறை') {
    rootLink = 'thirukkural.html';
  } else if (ctx.root === 'சன்மார்க்கம்') {
    rootLink = 'sanmargam.html';
  } else if (ctx.root === 'இசை' || ctx.root === 'காணொளி') {
    rootLink = 'irai-isai-virundhu.html';
  } else if (ctx.root === 'காஞ்சி மகா பெரியவா') {
    rootLink = 'about.html';
  }

  // 4. Ensure .context-bar-left exists and populate breadcrumbs as the top bar
  let barLeft = headerContainer.querySelector('.context-bar-left');
  if (!barLeft) {
    barLeft = document.createElement('div');
    barLeft.className = 'context-bar-left';
    headerContainer.insertBefore(barLeft, headerContainer.firstChild);
  }

  if (filename === 'index.html' || filename === '') {
    barLeft.innerHTML = `
      <button type="button" class="mobile-hamburger-btn" onclick="togglePrimaryMenu()" title="பட்டி திறக்க" aria-label="முதன்மை பட்டி">
        <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
      </button>
      <nav class="context-breadcrumbs" id="contextBreadcrumbs" aria-label="தள வழிகாட்டல்">
        <a href="index.html" class="crumb-link crumb-home" title="முகப்பு">
          <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
          <span class="crumb-text">முகப்பு</span>
        </a>
        <span class="crumb-sep">/</span>
        <span class="crumb-current" id="topBarCurrentCrumb">குரு குல தேசம் • வித்யா குடீரம்</span>
      </nav>
    `;
  } else {
    barLeft.innerHTML = `
      <button type="button" class="mobile-hamburger-btn" onclick="togglePrimaryMenu()" title="பட்டி திறக்க" aria-label="முதன்மை பட்டி">
        <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
      </button>
      <button type="button" class="breadcrumb-back-btn" onclick="if(window.history.length > 1){ window.history.back(); } else { window.location.href='${rootLink}'; }" title="பின்னே செல்ல (Go Back)">
        <svg class="gkd-icon gkd-arrow-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>
        <span>பின்னே</span>
      </button>
      <nav class="context-breadcrumbs" id="contextBreadcrumbs" aria-label="தள வழிகாட்டல்">
        <a href="index.html" class="crumb-link crumb-home" title="முகப்பு">
          <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
          <span class="crumb-text">முகப்பு</span>
        </a>
        <span class="crumb-sep">/</span>
        <a href="${rootLink}" class="crumb-link">${ctx.root}</a>
        <span class="crumb-sep">/</span>
        <span class="crumb-current" id="topBarCurrentCrumb">${ctx.title}</span>
      </nav>
    `;
  }

  // 5. Ensure .header-right-tools exists
  let rightTools = headerContainer.querySelector('.header-right-tools');
  if (!rightTools) {
    rightTools = document.createElement('div');
    rightTools.className = 'header-right-tools';
    rightTools.innerHTML = `
      <div class="context-search-wrapper">
        <span class="context-search-icon"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg></span>
        <input type="text" id="contextQuickSearch" class="context-search-input" placeholder="தேடுக... [/]" oninput="handleContextSearch(this.value)" autocomplete="off">
        <button type="button" class="context-search-clear" id="contextSearchClear" onclick="clearContextSearch()" style="display: none;"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
      </div>
      <div class="context-tool-group">
        <button type="button" class="context-tool-btn font-dec-btn" onclick="adjustFontSize(-0.06)" title="எழுத்தளவைக் குறைக்க (A-)">A⁻</button>
        <span class="font-scale-indicator" id="fontScaleIndicator" title="தற்போதைய எழுத்தளவு">100%</span>
        <button type="button" class="context-tool-btn font-inc-btn" onclick="adjustFontSize(0.06)" title="எழுத்தளவை அதிகரிக்க (A+)">A⁺</button>
      </div>
      <button type="button" class="context-tool-btn ambient-drone-btn" id="ambientDroneBtn" onclick="toggleAmbientDrone()" title="நாத தியான ஒலி (Ambient Tanpura Drone)"><span class="drone-icon" id="ambientDroneIcon"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2c-.8 2-1.5 3.5-1.5 5a1.5 1.5 0 0 0 3 0c0-1.5-.7-3-1.5-5z" fill="currentColor"/><path d="M5 13c0 4 3 6 7 6s7-2 7-6H5z"/><path d="M10 19v2h4v-2"/></svg></span></button>
      <button type="button" class="context-tool-btn theme-quick-btn" onclick="cycleTheme()" title="வண்ணக் கருப்பொருள் மாற்று">
        <span class="theme-icon" id="themeQuickIcon"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg></span>
      </button>
      <button type="button" class="context-profile-pill" onclick="openUserSettingsModal('profile')" title="பயனர் சுயவிவரம் &amp; அமைப்புகள்">
        <span class="pill-avatar" id="pillAvatarIcon"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg></span>
        <span class="pill-name" id="pillUserName">சாதகர்</span>
      </button>
    `;
    headerContainer.appendChild(rightTools);
  }
}

function renderContextTabsIntoHeader() {
  renderTopBreadcrumbBar();
}

function mountAppShell() {
  if (document.getElementById('leftStripBar')) return;

  // 1. Render Top Breadcrumb Bar
  renderTopBreadcrumbBar();

  // 2. Ensure body has has-left-strip class
  document.body.classList.add('has-left-strip');

  // 3. Remove obsolete contextSensitiveBar if present
  const oldSensitiveBar = document.getElementById('contextSensitiveBar');
  if (oldSensitiveBar && oldSensitiveBar.parentNode) oldSensitiveBar.parentNode.removeChild(oldSensitiveBar);

  // 4. Backdrop
  let backdrop = document.getElementById('stripBackdrop');
  if (!backdrop) {
    backdrop = document.createElement('div');
    backdrop.id = 'stripBackdrop';
    backdrop.className = 'strip-backdrop';
    backdrop.onclick = collapseLeftStrip;
    document.body.appendChild(backdrop);
  }

  // 5. Left Strip Bar
  const currentPath = (window.location.pathname.split('/').pop() || 'index.html').toLowerCase();
  const strip = document.createElement('aside');
  strip.id = 'leftStripBar';
  strip.className = 'left-strip-bar';
  strip.setAttribute('aria-label', 'முதன்மை பட்டி');

  const navItems = [
    { href: 'index.html', icon: GKD_ICONS.home, label: 'முகப்பு', color: 'gold', id: 'home' },
    { href: 'kalvi.html', icon: GKD_ICONS.leaf, label: 'வாழ்வியல் நெறி', color: 'emerald', id: 'kalvi' },
    { href: 'virtues.html', icon: GKD_ICONS.virtues, label: 'நற்பண்புகள்', color: 'purple', id: 'virtues' },
    { href: 'saiva-neri.html', icon: GKD_ICONS.om, label: 'சைவ நெறி', color: 'orange', id: 'saiva' },
    { href: 'irai-isai-virundhu.html', icon: GKD_ICONS.music, label: 'இறை இசை', color: 'sky', id: 'music' },
    { href: 'thirukkural.html', icon: GKD_ICONS.scroll, label: 'திருக்குறள்', color: 'amber', id: 'kural' },
    { href: 'sanmargam.html', icon: GKD_ICONS.flame, label: 'சன்மார்க்கம்', color: 'sun', id: 'sanmargam' },
    { href: 'murugan.html', icon: GKD_ICONS.vel, label: 'முருகன்', color: 'crimson', id: 'murugan' },
    { href: 'sakthi.html', icon: GKD_ICONS.lotus, label: 'சக்தி நெறி', color: 'rose', id: 'sakthi' },
    { href: 'vinayagar.html', icon: GKD_ICONS.ganesha, label: 'விநாயகர்', color: 'coral', id: 'vinayagar' },
    { href: 'vaishnava.html', icon: GKD_ICONS.chakra, label: 'வைணவம்', color: 'blue', id: 'vaishnava' },
    { href: 'syllabus.html', icon: GKD_ICONS.book, label: 'பாடத்திட்டம்', color: 'teal', id: 'syllabus' },
    { href: 'about.html', icon: GKD_ICONS.temple, label: 'பெரியவா', color: 'saffron', id: 'about' }
  ];

  strip.innerHTML = `
    <div class="strip-header">
      <a href="index.html" class="strip-brand-link" title="குரு குல தேசம்">
        <span class="strip-emblem">ॐ</span>
        <span class="strip-brand-text">குரு குல தேசம்</span>
      </a>
      <button type="button" class="strip-toggle-btn" id="stripToggleBtn" onclick="togglePrimaryMenu()" title="பட்டி மாற்று">
        <span class="strip-toggle-icon"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg></span>
      </button>
    </div>

    <nav class="strip-nav-list" id="stripNavList">
      ${navItems.map(item => `
        <a href="${item.href}" class="strip-item item-${item.color} ${currentPath === item.href ? 'active' : ''}" data-nav-id="${item.id}" data-tooltip="${item.label}">
          <span class="strip-item-icon badge-${item.color}">${item.icon}</span>
          <span class="strip-item-label">${item.label}</span>
        </a>
      `).join('')}
    </nav>

    <div class="strip-footer-dock">
      <a href="help.html" class="strip-dock-btn dock-help" data-tooltip="உதவி மையம்" title="உதவி &amp; வழிகாட்டல்">
        <span class="strip-item-icon badge-sky">${GKD_ICONS.question}</span>
        <span class="strip-dock-label">உதவி மையம்</span>
      </a>
      <button type="button" class="strip-dock-btn dock-settings" data-tooltip="அமைப்புகள்" onclick="openUserSettingsModal('preferences')" title="அமைப்புகள்">
        <span class="strip-item-icon badge-purple">${GKD_ICONS.settings}</span>
        <span class="strip-dock-label">அமைப்புகள்</span>
      </button>
      <button type="button" class="strip-dock-btn profile-dock-btn dock-profile" data-tooltip="சுயவிவரம்" onclick="openUserSettingsModal('profile')" title="சுயவிவரம்">
        <span class="strip-dock-avatar badge-emerald" id="stripAvatarIcon">${GKD_ICONS.user}</span>
        <span class="strip-dock-label" id="stripUserName">சுயவிவரம்</span>
      </button>
    </div>
  `;

  document.body.prepend(strip);

  // Restore strip expanded state on desktop if previously saved
  if (window.innerWidth >= 769 && localStorage.getItem('GURUKULA_STRIP_EXPANDED') === 'true') {
    expandLeftStrip();
  }

  highlightActiveSidebarGroup();

  // 4. User Profile & Settings Modal
  const modal = document.createElement('div');
  modal.id = 'userSettingsModal';
  modal.className = 'user-settings-modal';
  modal.onclick = function(e) { if (e.target === this) closeUserSettingsModal(); };
  modal.innerHTML = `
    <div class="user-modal-box">
      <div class="user-modal-header">
        <div class="user-modal-tabs">
          <button type="button" class="user-tab-btn active" id="userTabProfileBtn" onclick="switchUserTab('profile')">
            <span><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg> சுயவிவரம்</span>
          </button>
          <button type="button" class="user-tab-btn" id="userTabPrefsBtn" onclick="switchUserTab('preferences')">
            <span><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/></svg> விருப்பங்கள் &amp; அமைப்புகள்</span>
          </button>
        </div>
        <button type="button" class="user-modal-close-btn" onclick="closeUserSettingsModal()" title="மூடுக"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
      </div>

      <div class="user-modal-body">
        <!-- PROFILE TAB -->
        <div class="user-tab-content active" id="tabContentProfile">
          <div class="profile-hero-card">
            <div class="profile-avatar-large" id="profileLargeAvatar"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg></div>
            <div class="profile-hero-info">
              <h3 id="profileDisplayNameHead">அன்பான சாதகர்</h3>
              <span class="profile-tier-badge" id="profileTierBadge">தொடக்க சாதகர் (Grade 1-4)</span>
              <p class="profile-streak-line"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2c1 3 3 4.5 4.5 7 1.5 2.5 1.5 5.5 0 8s-4 4-6.5 4c-3 0-5.5-2.5-5.5-6 0-3.5 2-6 4-8.5.5 1.5 1.5 2.5 2.5 2.5.5-2 .5-4.5 1-7z"/></svg> தொடர் கற்றல்: <strong id="profileStreakDays">1 நாள்</strong> • படித்த அலகுகள்: <strong id="profileLessonsCount">0</strong></p>
            </div>
          </div>

          <div class="settings-form-group">
            <label class="settings-label">உங்கள் பெயர் அல்லது ஆன்மீகப் பெயர்:</label>
            <input type="text" id="prefUserNameInput" class="settings-input" placeholder="உங்கள் பெயர்" maxlength="30" oninput="saveUserProfileFields()">
          </div>

          <div class="settings-form-group">
            <label class="settings-label">ஆன்மீக நிலை / தரம் (Spiritual Learning Level):</label>
            <select id="prefUserTierSelect" class="settings-select" onchange="saveUserProfileFields()">
              <option value="tier1">தொடக்க சாதகர் — தரம் 1 முதல் 4 (அறம் அறிதல்)</option>
              <option value="tier2">இடைநிலை சாதகர் — தரம் 5 முதல் 8 (அறம் பின்பற்றுதல்)</option>
              <option value="tier3">உயர்நிலை சிவநேசர் — தரம் 9 முதல் 12 (அறம் காத்தல்)</option>
            </select>
          </div>

          <div class="settings-form-group">
            <label class="settings-label">சுயவிவரச் சின்னம் (Choose Avatar Icon):</label>
            <div class="avatar-selection-grid" id="avatarSelectionGrid">
              <button type="button" class="avatar-option" onclick="selectAvatar('user')" title="சாதகர்"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('om')" title="பிரணவம்"><svg class="gkd-icon gkd-om-icon" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2zm1 14.5a3.5 3.5 0 0 1-3.5-3.5 1 1 0 0 1 2 0 1.5 1.5 0 0 0 3 0 1.5 1.5 0 0 0-1.5-1.5H12a1 1 0 0 1 0-2h1a1.5 1.5 0 0 0 1.5-1.5A1.5 1.5 0 0 0 13 6.5a1 1 0 0 1 0-2 3.5 3.5 0 0 1 3.5 3.5 3.5 3.5 0 0 1-1.3 2.7A3.5 3.5 0 0 1 13 16.5z"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('deepam')" title="தீபம்"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2c.5 2 2 3.5 2 5.5a2 2 0 1 1-4 0c0-2 1.5-3.5 2-5.5z"/><path d="M4 14c0 3 3.5 5 8 5s8-2 8-5H4z"/><path d="M9 19v3h6v-3"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('trishul')" title="திரிசூலம்"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v20M12 11a5 5 0 0 1 5-5v3M12 11a5 5 0 0 0-5-5v3"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('lotus')" title="தாமரை"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c-2 4-2 8 0 11 2-3 2-7 0-11z"/><path d="M12 14c-4-1-7-4-8-8 3 0 7 3 8 8z"/><path d="M12 14c4-1 7-4 8-8-3 0-7 3-8 8z"/><path d="M3 16c3 2 6 2 9 0 3 2 6 2 9 0"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('flower')" title="மலர்"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M12 2a4 4 0 0 0-4 4v1a4 4 0 0 0 8 0V6a4 4 0 0 0-4-4z"/><path d="M12 17a4 4 0 0 0-4 4v1a4 4 0 0 0 8 0v-1a4 4 0 0 0-4-4z"/><path d="M22 12a4 4 0 0 0-4-4h-1a4 4 0 0 0 0 8h1a4 4 0 0 0 4-4z"/><path d="M2 12a4 4 0 0 0 4-4h1a4 4 0 0 1 0 8H6a4 4 0 0 0-4-4z"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('book')" title="திருமுறை நூல்"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('meditation')" title="தியானம்"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="5" r="2.5"/><path d="M6 21c1-4 3-7 6-7s5 3 6 7"/><path d="M4 13l4-2 4 3 4-3 4 2"/></svg></button>
              <button type="button" class="avatar-option" onclick="selectAvatar('crown')" title="மகுடம்"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4l3 12h14l3-12-6 7-4-7-4 7-6-7zm3 16h14v2H5v-2z"/></svg></button>
            </div>
          </div>

          <div class="profile-stats-card">
            <h4><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg> உங்கள் ஆன்மீகப் பயணக் குறிப்பு (Personal Dashboard)</h4>
            <div class="stats-grid">
              <div class="stat-box">
                <div class="stat-number" id="statDaysVisited">1</div>
                <div class="stat-desc">வருகை நாட்கள்</div>
              </div>
              <div class="stat-box">
                <div class="stat-number" id="statLessonsCompleted">0</div>
                <div class="stat-desc">முடித்த பாடங்கள்</div>
              </div>
              <div class="stat-box">
                <div class="stat-number" id="statBookmarksCount">0</div>
                <div class="stat-desc">சேமித்தவை</div>
              </div>
            </div>
          </div>
        </div>

        <!-- PREFERENCES TAB -->
        <div class="user-tab-content" id="tabContentPreferences">
          <div class="settings-form-group">
            <label class="settings-label"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/><circle cx="6.5" cy="12.5" r=".5" fill="currentColor"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg> வண்ணக் கருப்பொருள் (Theme Appearance):</label>
            <div class="radio-pill-group">
              <label class="radio-pill">
                <input type="radio" name="themeChoice" value="cosmic" onchange="changeTheme('cosmic')">
                <span>தர்மப் பேரொளி (Teal-Violet-Blue-Green - Default)</span>
              </label>
              <label class="radio-pill">
                <input type="radio" name="themeChoice" value="midnight" onchange="changeTheme('midnight')">
                <span>ஆழ்கடல் நீலம் (Midnight Ocean)</span>
              </label>
              <label class="radio-pill">
                <input type="radio" name="themeChoice" value="amoled" onchange="changeTheme('amoled')">
                <span>அடர் கருப்பு (OLED Pure Black)</span>
              </label>
            </div>
          </div>

          <div class="settings-form-group">
            <label class="settings-label"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.24 12.24a6 6 0 0 0-8.49-8.49L3 12.5V21h8.5z"/><line x1="16" y1="8" x2="2" y2="22"/><line x1="17.5" y1="15" x2="9" y2="15"/></svg> தமிழ் எழுத்துரு பாணி (Tamil Font Style):</label>
            <div class="radio-pill-group">
              <label class="radio-pill">
                <input type="radio" name="fontChoice" value="mukta" onchange="changeFontStyle('mukta')">
                <span>முக்த மலர் (மரபுச் செம்மொழி - Mukta Malar)</span>
              </label>
              <label class="radio-pill">
                <input type="radio" name="fontChoice" value="noto" onchange="changeFontStyle('noto')">
                <span>நோட்டோ சான்ஸ் (நவீனத் தெளிவு - Noto Sans Tamil)</span>
              </label>
            </div>
          </div>

          <div class="settings-form-group">
            <label class="settings-label"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> தளத்தின் பொது எழுத்தளவு (Base Font Scaling):</label>
            <div class="font-size-slider-row">
              <button type="button" class="btn-secondary" onclick="adjustFontSize(-0.06)">A⁻ சிறிதாக்கு</button>
              <span id="sliderFontLabel" class="slider-font-label">100% (இயல்பு)</span>
              <button type="button" class="btn-secondary" onclick="adjustFontSize(0.06)">A⁺ பெரிதாக்கு</button>
            </div>
          </div>

          <div class="settings-form-group">
            <label class="settings-label"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2.18"/><line x1="7" y1="2" x2="7" y2="22"/><line x1="17" y1="2" x2="17" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/><line x1="2" y1="7" x2="7" y2="7"/><line x1="2" y1="17" x2="7" y2="17"/><line x1="17" y1="17" x2="22" y2="17"/><line x1="17" y1="7" x2="22" y2="7"/></svg> காணொளி &amp; ஒலி விருப்பங்கள் (Media Playback):</label>
            <div class="toggle-option-row">
              <span>தானியங்கி இயக்கம் (Autoplay Video on Open)</span>
              <input type="checkbox" id="prefAutoplay" class="toggle-checkbox" onchange="savePreferences()">
            </div>
            <div class="toggle-option-row">
              <span>தொடர் பின்னணி இசை பயன்முறை (Continuous Loop)</span>
              <input type="checkbox" id="prefContinuous" class="toggle-checkbox" onchange="savePreferences()">
            </div>
          </div>

          <div class="settings-form-group">
            <label class="settings-label"><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg> நற்பண்பு வழிகாட்டல் (Virtue Prompt):</label>
            <div class="toggle-option-row">
              <span>தினம் ஒரு ஆத்திசூடி / குறள் நற்பண்பு நினைவூட்டல்</span>
              <input type="checkbox" id="prefDailyVirtue" class="toggle-checkbox" onchange="savePreferences()">
            </div>
          </div>

          <div class="settings-actions-row">
            <a href="help.html" class="btn-secondary" style="text-decoration:none; display:inline-flex; align-items:center; gap:6px;">
              <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg> உதவி மையம்
            </a>
            <button type="button" class="btn-secondary" onclick="resetUserSettings()">
              <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg> மீட்டமை (Reset)
            </button>
            <button type="button" class="btn-primary" onclick="closeUserSettingsModal()">
              <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg> சேமித்து மூடுக (Save &amp; Close)
            </button>
          </div>
        </div>
      </div>
    </div>
  `;

  document.body.appendChild(modal);

  // Initialize preferences (keep pages pure & zero-clutter: no auto-breadcrumbs or floating atmosphere)
  loadUserPreferences();
  restorePatanjaliAssessment();
  restorePalmLeafMode();
  restoreLMSProgress();
}

/**
 * Standardized Page Breadcrumb: Ensures every non-home page has a clear,
 * elegant navigation breadcrumb at the top of its main content area.
 */
function ensurePageBreadcrumb() {
  const main = document.querySelector('main.main-content');
  if (!main) return;
  // If a breadcrumb already exists in the document, don't duplicate
  if (main.querySelector('.page-breadcrumb') || main.querySelector('.breadcrumb-container')) return;

  const path = window.location.pathname.toLowerCase();
  const filename = path.split('/').pop() || 'index.html';
  if (filename === 'index.html' || filename === '') return; // No breadcrumb needed on root homepage

  const ctx = resolvePageContext();
  let rootLink = 'index.html';
  if (ctx.root === 'வாழ்வியல்' || ctx.root === 'கல்வி' || ctx.root === 'பாடத்திட்டம்' || ctx.root === 'வகுப்புகள்') {
    rootLink = 'kalvi.html';
  } else if (ctx.root === 'சைவ நெறி' || ctx.root === 'வழிபாட்டு நெறி') {
    rootLink = 'saiva-neri.html';
  } else if (ctx.root === 'தமிழ்மறை') {
    rootLink = 'thirukkural.html';
  } else if (ctx.root === 'சன்மார்க்கம்') {
    rootLink = 'sanmargam.html';
  } else if (ctx.root === 'இசை' || ctx.root === 'காணொளி') {
    rootLink = 'irai-isai-virundhu.html';
  } else if (ctx.root === 'காஞ்சி மகா பெரியவா') {
    rootLink = 'about.html';
  }

  const bc = document.createElement('div');
  bc.className = 'page-breadcrumb';
  bc.innerHTML = `
    <button type="button" class="breadcrumb-back-btn" onclick="if(window.history.length > 1){ window.history.back(); } else { window.location.href='${rootLink}'; }" title="பின்னே செல்ல (Go Back)">
      <svg class="gkd-icon gkd-arrow-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>
      <span>பின்னே</span>
    </button>
    <a href="index.html">${GKD_ICONS.home} முகப்பு</a>
    <span class="bc-sep">${GKD_ICONS.chevronRight}</span>
    <a href="${rootLink}">${ctx.root}</a>
    <span class="bc-sep">${GKD_ICONS.chevronRight}</span>
    <span class="bc-current">${ctx.title}</span>
  `;
  main.prepend(bc);
}

/**
 * Automatically highlights and expands the active group in the left strip bar
 * so the user always knows exactly where they are in the site hierarchy.
 */
function highlightActiveSidebarGroup() {
  const path = window.location.pathname.toLowerCase();
  const filename = path.split('/').pop() || 'index.html';
  const urlParams = new URLSearchParams(window.location.search);
  const textParam = urlParams.get('text');
  const bookParam = urlParams.get('book');

  document.querySelectorAll('#leftStripBar .strip-group').forEach(group => {
    const groupKey = group.getAttribute('data-group');

    // 1. Direct link match (excluding query param links for root matching)
    const matchingLink = group.querySelector(`a[href="${filename}"]`);
    if (matchingLink) {
      group.classList.add('active', 'open');
      matchingLink.classList.add('active');
    }

    // 2. Stages group matching
    if (groupKey === 'stages') {
      const stagePages = [
        'tharam-1.html', 'tharam-2.html', 'tharam-3.html', 'tharam-4.html',
        'tharam-5.html', 'tharam-6.html', 'tharam-7.html', 'tharam-8.html',
        'tharam-9.html', 'tharam-10.html', 'tharam-11.html', 'tharam-12.html',
        'vinayagar.html', 'murugan.html', 'panpaadu.html', 'vaishnava.html',
        'sakthi.html', 'thirukkural.html', 'saiva-neri.html', 'sanmargam.html',
        'higher-studies.html', 'about.html'
      ];
      if (stagePages.includes(filename) || filename.startsWith('tharam-')) {
        group.classList.add('active', 'open');
        const stagePill = group.querySelector(`a[href="${filename}"]`);
        if (stagePill) stagePill.classList.add('active');
      }
    }

    // 3. Books Library matching (puranas.html & moola-nool.html)
    if (groupKey === 'books-library' && (filename === 'puranas.html' || filename === 'moola-nool.html')) {
      group.classList.add('active', 'open');
      const idParam = urlParams.get('id') || urlParams.get('purana');
      if (idParam) {
        const activeSub = group.querySelector(`a[href*="id=${idParam}"]`) || group.querySelector(`a[href*="purana=${idParam}"]`);
        if (activeSub) activeSub.classList.add('active');
      } else if (textParam) {
        const activeSub = group.querySelector(`a[href*="text=${textParam}"]`);
        if (activeSub) activeSub.classList.add('active');
      }
    }

    // 4. 7 Ashram Books matching (books.html)
    if (groupKey === 'books' && filename === 'books.html') {
      group.classList.add('active', 'open');
      if (bookParam) {
        const activeSub = group.querySelector(`a[href*="book=${bookParam}"]`);
        if (activeSub) activeSub.classList.add('active');
      }
    }
  });
}

// Auto mount when DOM is ready
function initAppShellAndHighlight() {
  mountAppShell();
  highlightActiveSidebarGroup();
  hydrateModernIcons();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initAppShellAndHighlight);
} else {
  initAppShellAndHighlight();
}

// Accordion support and Drawer auto-close on selection
// Accordion support, click-to-expand collapsed strip, and Drawer auto-close
document.addEventListener('click', (e) => {
  const strip = document.getElementById('leftStripBar');
  const clickedInStrip = strip && strip.contains(e.target);

  if (clickedInStrip) {
    const isCollapsed = !strip.classList.contains('open') && !strip.classList.contains('expanded');
    
    // When strip is in collapsed icon state, clicking ANY item in it expands the strip!
    if (isCollapsed) {
      if (!e.target.closest('#stripToggleBtn')) {
        expandLeftStrip();
        
        // If they clicked an item with a sub-menu, also open that group
        const group = e.target.closest('.strip-group');
        if (group) {
          e.preventDefault();
          group.classList.add('open');
          return;
        }
      }
    }
  }

  // 1. If clicked on a group header that has sub-items, TOGGLE THE ACCORDION!
  const subToggle = e.target.closest('.strip-item.strip-has-sub');
  if (subToggle) {
    e.preventDefault();
    e.stopPropagation();
    const group = subToggle.closest('.strip-group');
    if (group) {
      const wasOpen = group.classList.contains('open');
      // Close other open groups for clean single-accordion behavior
      document.querySelectorAll('.strip-group').forEach(g => {
        if (g !== group) {
          g.classList.remove('open');
          const ind = g.querySelector('.strip-sub-indicator');
          // Handled via CSS transform rotate
          // ind.innerText = '▾';
        }
      });
      group.classList.toggle('open', !wasOpen);
      const indicator = subToggle.querySelector('.strip-sub-indicator');
      if (indicator) {
        // Handled via CSS transform rotate
        // indicator.innerText = !wasOpen ? '▴' : '▾';
      }
    }
    return;
  }

  // 2. If clicked on an actual destination leaf link inside the drawer on mobile, close drawer
  const leafLink = e.target.closest('#leftStripBar .strip-sub-item, #leftStripBar .strip-item:not(.strip-has-sub)');
  if (leafLink && window.innerWidth <= 768) {
    collapseLeftStrip();
    return;
  }

  // 3. If clicked on backdrop, close drawer
  if (e.target.id === 'stripBackdrop') {
    collapseLeftStrip();
    return;
  }
});

// Graceful fallback for Google Sites scan images blocked cross-site (CORP: same-site)
document.addEventListener('error', function (e) {
  var img = e.target;
  if (!img || img.tagName !== 'IMG' || !/sitesv-images-rt/.test(img.src || '')) return;
  img.style.display = 'none';
  var thumb = img.closest('.sheet-thumb');
  if (thumb && !thumb.querySelector('.sheet-fallback')) {
    var d = document.createElement('div');
    d.className = 'sheet-fallback';
    d.style.cssText = 'display:flex;align-items:center;justify-content:center;min-height:140px;color:#94a3b8;font-size:0.85rem;text-align:center;padding:12px;';
    d.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H4a2 2 0 0 0-2 2v13a3 3 0 0 0 3 3h13a3 3 0 0 0 3-3V5a2 2 0 0 0-2-2h-7"/><path d="M19 18a3 3 0 0 0 0-6H6a2 2 0 0 0 0 4h12"/><line x1="8" y1="7" x2="14" y2="7"/><line x1="8" y1="11" x2="12" y2="11"/></svg> பக்கம் — Google Site இல் காண்க <svg class="gkd-icon gkd-external-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>';
    thumb.appendChild(d);
    var ov = thumb.querySelector('.sheet-zoom-overlay'); if (ov) ov.style.display = 'none';
    thumb.removeAttribute('onclick');
  }
}, true);

/* ========================================================================== */
/* FEATURE 1: PATANJALI 7-STAGE SELF-REALIZATION ASSESSMENT & RATING ENGINE   */
/* ========================================================================== */

function calculatePatanjaliScore() {
  const qNames = ['pq1', 'pq2', 'pq3', 'pq4', 'pq5', 'pq6', 'pq7'];
  let totalScore = 0;
  const answers = {};

  for (let i = 0; i < qNames.length; i++) {
    const radios = document.getElementsByName(qNames[i]);
    let val = 1;
    for (let r of radios) {
      if (r.checked) {
        val = parseInt(r.value, 10);
        break;
      }
    }
    answers[qNames[i]] = val;
    totalScore += val;
  }

  try {
    localStorage.setItem('gurukula_patanjali_answers', JSON.stringify(answers));
    localStorage.setItem('gurukula_patanjali_score', totalScore);
  } catch (e) {}

  renderPatanjaliResult(totalScore);
}

function renderPatanjaliResult(score) {
  const resultBox = document.getElementById('patScoreResultBox');
  const levelNameEl = document.getElementById('patResultLevelName');
  const starsEl = document.getElementById('patResultStars');
  const descEl = document.getElementById('patResultDesc');
  const actionEl = document.getElementById('patResultAction');

  if (!resultBox) return;

  let levelName = '';
  let stars = '';
  let desc = '';
  let badgeColor = '#38bdf8';
  let ratingNum = '1.0';
  let legacyAdvice = '';

  if (score <= 9) {
    ratingNum = '1.5';
    levelName = 'நிலை 1: சுபேச்சை (Subheccha) — நல்விருப்ப தொடக்க நிலை';
    stars = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>';
    badgeColor = '#38bdf8';
    desc = 'நீங்கள் தர்ம நெறியின் முதற்படியில் அடியெடுத்து வைத்துள்ளீர்கள். ஆன்மீக அமைதியை நாட வேண்டும் என்ற உன்னத விருப்பம் (சுபேச்சை) மலர்ந்துள்ளது. தரம் 1 - 4 தொடக்கப் பாடங்களை வாசித்து, கோபம் தணித்தல், தாய்-தந்தை வழிபாடு மற்றும் தினசரி எளிய தியானத்தில் ஈடுபடுங்கள்.';
    legacyAdvice = 'இல்லற அடித்தளம்: குடும்பத்தில் தினசரி 10 நிமிடம் அமைதி காத்தல், ஒரு குறள் வாசித்தல்.';
  } else if (score <= 12) {
    ratingNum = '2.8';
    levelName = 'நிலை 2: விசாரணை (Vicharana) — மெய்விசாரணை சாதகர் நிலை';
    stars = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>';
    badgeColor = '#2dd4bf';
    desc = 'சாத்திர விவேகமும் மெய்ப்பொருள் ஆய்வும் உங்களில் மலர்ந்துள்ளது. நித்திய-அநித்திய பகுத்தறிவுடன் வாழ்வியல் முடிவுகளை எடுக்கிறீர்கள். தரம் 5 - 8 பாடங்கள், திருமுறைத் தேவாரங்கள் மற்றும் பகவத் கீதை சிந்தனைகள் உங்கள் விவேகத்தை மேலும் கூர்மையாக்கும்.';
    legacyAdvice = 'இல்லற தர்மம்: குழந்தைகளுக்கு நல்லொழுக்கக் கதைகள் கற்பித்தல், எளிய ஜீவகாருண்ய தானம்.';
  } else if (score <= 15) {
    ratingNum = '4.2';
    levelName = 'நிலை 3: தனுமானசி (Tanumanasa) — நுண்ணிய மன அடக்கம் & இல்லற ஒழுக்கம்';
    stars = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>';
    badgeColor = '#c084fc';
    desc = 'புலனடக்கமும், கோப மேலாண்மையும் கைகூடியுள்ளது. மனம் சிதறாமல் தர்மத்தில் ஒருமுகப்பட்டுள்ளது. இல்லறத்தில் பஞ்ச மகா யக்ஞங்களைத் தவறாது கடைப்பிடித்து, சினமின்மை என்ற மாபெரும் தவத்தை உங்கள் இல்லத்தில் நிலைநிறுத்துங்கள்.';
    legacyAdvice = 'இல்லற தர்மம்: தினசரி பஞ்ச மகா யக்ஞ டிராக்கரை 30 நாட்கள் தொடர்ச்சியாக பூர்த்தி செய்தல்.';
  } else if (score <= 17) {
    ratingNum = '5.4';
    levelName = 'நிலை 4: சத்வாபத்தி (Sattvapatti) — தூய சத்துவ நிலை & பிரம்ம பாவனை';
    stars = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>';
    badgeColor = '#facc15';
    desc = 'அகத்தூய்மையும், விருப்பு-வெறுப்பற்ற சமநிலையும் ஆழமாக நிலவுகிறது. உலக சவால்கள் உங்கள் நிம்மதியைக் குலைப்பதில்லை. பதி, பசு, பாச மெய்யறிவை உணர்ந்து, உங்கள் குடும்பத்தை ஆன்மீகத் திருத்தலமாக வழிநடத்தும் சான்றோனாக மிளிர்கிறீர்கள்.';
    legacyAdvice = 'இல்லற தலைமை: குடும்ப அறநெறி சாசனம் (Family Charter) உருவாக்கி தலைமுறை நெறியாக்குதல்.';
  } else if (score <= 19) {
    ratingNum = '6.3';
    levelName = 'நிலை 5: அசம்சக்தி (Asamsakti) — பற்றற்ற நிஷ்காம கர்ம யோகம்';
    stars = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>';
    badgeColor = '#fb923c';
    desc = 'தாமரை இலைத் தண்ணீர் போல குடும்பப் பொறுப்புகளை முழுமையான அன்போடும் கடமையுணர்ச்சியோடும் நிறைவேற்றுகிறீர்கள்; அதே சமயம் எவ்வித சுயநலப் பற்றுமின்றி ஈசன் செயல் என சரணடைகிறீர்கள். மரண பயமற்ற ஜீவன் முக்திப் பாதைக்கு மிக அருகில் உள்ளீர்கள்.';
    legacyAdvice = 'உன்னத மரபு (Legacy): சமுதாய அறப்பணிகள், வித்யா தானம், இளைஞர்களுக்கு தர்ம வழிகாட்டல்.';
  } else {
    ratingNum = '7.0';
    levelName = 'நிலை 6 & 7: பதார்த்த பாவனை & துரியகா (Turiya) — ஜீவன் முக்தி & உன்னத சால்பு';
    stars = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 18h20v2H2z"/><path d="M3 18l2-11 5 5 4-7 4 7 5-5 2 11H3z"/></svg> <svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg> <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 18h20v2H2z"/><path d="M3 18l2-11 5 5 4-7 4 7 5-5 2 11H3z"/></svg>';
    badgeColor = '#e11d48';
    desc = '‘வையத்துள் வாழ்வாங்கு வாழ்பவன் வான்உறையும் தெய்வத்துள் வைக்கப் படும்’ (குறள் 50). குடும்பத்தை அறவழியில் உயர்த்தி, தலைமுறைகள் போற்றும் அழியாத தர்ம மரபை (Enduring Legacy) நிறுவிய நிறைவு நிலை. பிறவிப் பெருங்கடலை நீந்தி அதிவேக முக்தியை அடைந்துவிட்டீர்கள்!';
    legacyAdvice = 'மரபுச் சின்னம்: முழு சமுதாயத்திற்கும் தெய்விக சான்றாண்மையின் நேரடி கலங்கரை விளக்கம்.';
  }

  if (levelNameEl) levelNameEl.innerHTML = `<span style="color:${badgeColor}; font-size:1.1rem; display:block; margin-bottom:4px;">ஆன்ம முதிர்ச்சி எண்: ${ratingNum} / 7.0 (மதிப்பெண்: ${score}/21)</span>${levelName}`;
  if (starsEl) starsEl.innerHTML = stars;
  if (descEl) {
    descEl.innerHTML = `
      <div style="margin-bottom:12px;">${desc}</div>
      <div style="background:rgba(255,255,255,0.06); border-left:3px solid ${badgeColor}; padding:10px 14px; border-radius:6px; font-size:0.88rem; color:#f1f5f9; text-align:left;">
        <strong><svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 4 13a8.9 8.9 0 0 1 8.2-8.9 7 7 0 0 1 7.8 7.8A8.9 8.9 0 0 1 11 20z"/><path d="M12.5 4.5c.5 4.5-1 7.5-5 9.5"/></svg> இல்லற &amp; மரபு வழிகாட்டல் (Legacy Action):</strong> ${legacyAdvice}
      </div>
    `;
  }

  if (actionEl) {
    actionEl.innerHTML = `
      <div style="display:flex; justify-content:center; gap:12px; flex-wrap:wrap; margin-top:14px;">
        <button type="button" onclick="window.print()" class="sheet-btn" style="background:linear-gradient(135deg,#059669,#0d9488); color:#ffffff; font-weight:700; padding:8px 18px; border-radius:10px; cursor:pointer;">
          <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg> மதிப்பீட்டுச் சான்றிதழை அச்சிடுக
        </button>
        <a href="kalvi.html#grihasthaTracker" class="sheet-btn" style="background:linear-gradient(135deg,#d4af37,#996515); color:#000000; font-weight:700; padding:8px 18px; border-radius:10px; text-decoration:none;">
          <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg> பஞ்ச மகா யக்ஞ சாதனா தொடங்குக <svg class="gkd-icon gkd-external-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>
        </a>
      </div>
    `;
  }

  resultBox.style.display = 'block';
  resultBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function restorePatanjaliAssessment() {
  try {
    const raw = localStorage.getItem('gurukula_patanjali_answers');
    if (!raw) return;
    const answers = JSON.parse(raw);
    for (let k in answers) {
      const radios = document.getElementsByName(k);
      for (let r of radios) {
        if (parseInt(r.value, 10) === answers[k]) {
          r.checked = true;
        }
      }
    }
    const score = parseInt(localStorage.getItem('gurukula_patanjali_score'), 10);
    if (score && document.getElementById('patScoreResultBox')) {
      renderPatanjaliResult(score);
    }
  } catch (e) {}
}

/* ========================================================================== */
/* FEATURE 2: ASHRAM SOUNDSCAPE & DINACHARYA BELL (WEB AUDIO SYNTHESIS)       */
/* ========================================================================== */

let _audioCtx = null;
let _omOsc1 = null;
let _omOsc2 = null;
let _omGain = null;
let _isOmPlaying = false;

function getAudioContext() {
  if (!_audioCtx) {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (AudioContext) {
      _audioCtx = new AudioContext();
    }
  }
  if (_audioCtx && _audioCtx.state === 'suspended') {
    _audioCtx.resume();
  }
  return _audioCtx;
}

/**
 * Synthesizes an authentic bronze temple bell with inharmonic resonant partials.
 * @param {number} baseFreq Base frequency in Hz (Default: 432 Hz sacred A / 528 Hz)
 */
function playAshramTempleBell(baseFreq = 432) {
  const ctx = getAudioContext();
  if (!ctx) return;

  const now = ctx.currentTime;
  const masterGain = ctx.createGain();
  masterGain.connect(ctx.destination);

  // Inharmonic bell partial multipliers (approx. resonant ratios of traditional temple bells)
  const partials = [
    { ratio: 1.0, gain: 0.6, decay: 3.5 },
    { ratio: 2.02, gain: 0.4, decay: 2.8 },
    { ratio: 3.01, gain: 0.25, decay: 2.0 },
    { ratio: 4.24, gain: 0.18, decay: 1.5 },
    { ratio: 5.43, gain: 0.12, decay: 1.1 },
    { ratio: 6.81, gain: 0.08, decay: 0.8 }
  ];

  masterGain.gain.setValueAtTime(0.8, now);

  partials.forEach(p => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();

    osc.type = 'sine';
    osc.frequency.setValueAtTime(baseFreq * p.ratio, now);

    // Strike attack and exponential decay
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(p.gain, now + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + p.decay);

    osc.connect(gain);
    gain.connect(masterGain);

    osc.start(now);
    osc.stop(now + p.decay + 0.1);
  });
}

/**
 * Plays a distinct melodic chime for each of the 4 Ashram Yamas.
 * @param {number} yamaIndex 0: Usha (528Hz), 1: Vidya (432Hz), 2: Seva (384Hz), 3: Sandhya (288Hz)
 */
function playYamaChime(yamaIndex) {
  const freqs = [528, 432, 384, 288];
  const freq = freqs[yamaIndex] || 432;
  playAshramTempleBell(freq);

  // Show a gentle visual toast if possible
  const yamaNames = ['உஷா காலம் (பிரம்ம முகூர்த்தம்)', 'வித்யா யாமம் (சுவடிப் பாடம்)', 'சேவா யாமம் (கோ சேவை)', 'சந்தியா யாமம் (தீபாராதனை)'];
  console.log('ஆசிரம யாம நாதம் ஒலித்தது:', yamaNames[yamaIndex] || 'ஆசிரம மணி');
}

/**
 * Toggles ambient continuous Pranava Om (136.1 Hz) + Tambura harmonic drone.
 */
function toggleAshramOmDrone() {
  const ctx = getAudioContext();
  if (!ctx) return false;

  const btn = document.getElementById('ashramSoundToggleBtn');

  if (_isOmPlaying) {
    if (_omGain) {
      _omGain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 1.0);
      setTimeout(() => {
        if (_omOsc1) { _omOsc1.stop(); _omOsc1.disconnect(); }
        if (_omOsc2) { _omOsc2.stop(); _omOsc2.disconnect(); }
        _isOmPlaying = false;
        if (btn) {
          btn.classList.remove('active');
          btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2c-.8 2-1.5 3.5-1.5 5a1.5 1.5 0 0 0 3 0c0-1.5-.7-3-1.5-5z" fill="currentColor"/><path d="M5 13c0 4 3 6 7 6s7-2 7-6H5z"/><path d="M10 19v2h4v-2"/></svg> <span>ஓம் நாதம் கேட்க</span>';
        }
      }, 1000);
    }
    return false;
  } else {
    const now = ctx.currentTime;
    _omGain = ctx.createGain();
    _omGain.gain.setValueAtTime(0.0001, now);
    _omGain.gain.linearRampToValueAtTime(0.25, now + 1.5);
    _omGain.connect(ctx.destination);

    // Fundamental Om tone (136.1 Hz - Earth frequency / Cosmic Aum)
    _omOsc1 = ctx.createOscillator();
    _omOsc1.type = 'sine';
    _omOsc1.frequency.setValueAtTime(136.1, now);

    // Fifth harmonic (204.15 Hz Pa / Panchama tanpura string)
    _omOsc2 = ctx.createOscillator();
    _omOsc2.type = 'sine';
    _omOsc2.frequency.setValueAtTime(204.15, now);

    _omOsc1.connect(_omGain);
    _omOsc2.connect(_omGain);

    _omOsc1.start(now);
    _omOsc2.start(now);
    _isOmPlaying = true;

    if (btn) {
      btn.classList.add('active');
      btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg> <span>ஓம் நாதம் நிறுத்துக</span>';
    }
    return true;
  }
}

/* ========================================================================== */
/* FEATURE 4: PALM-LEAF MANUSCRIPT (ஓலைச்சுவடி வடிவம்) CONTROLLER             */
/* ========================================================================== */

function togglePalmLeafMode() {
  document.body.classList.toggle('palm-leaf-mode-active');
  const isEnabled = document.body.classList.contains('palm-leaf-mode-active');
  try {
    localStorage.setItem('gurukula_palm_leaf_mode', isEnabled ? 'true' : 'false');
  } catch (e) {}

  const btn = document.getElementById('palmLeafToggleBtn');
  if (btn) {
    btn.classList.toggle('active', isEnabled);
    btn.innerHTML = isEnabled ? (GKD_ICONS.scroll + ' <span>இயல்பு வடிவம் (Modern)</span>') : (GKD_ICONS.scroll + ' <span>ஓலைச்சுவடி வடிவம் (Palm-Leaf)</span>');
  }
}

function restorePalmLeafMode() {
  try {
    const isEnabled = localStorage.getItem('gurukula_palm_leaf_mode') === 'true';
    if (isEnabled) {
      document.body.classList.add('palm-leaf-mode-active');
      const btn = document.getElementById('palmLeafToggleBtn');
      if (btn) {
        btn.classList.add('active');
        btn.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H4a2 2 0 0 0-2 2v13a3 3 0 0 0 3 3h13a3 3 0 0 0 3-3V5a2 2 0 0 0-2-2h-7"/><path d="M19 18a3 3 0 0 0 0-6H6a2 2 0 0 0 0 4h12"/><line x1="8" y1="7" x2="14" y2="7"/><line x1="8" y1="11" x2="12" y2="11"/></svg> <span>இயல்பு வடிவம் (Modern)</span>';
      }
    }
  } catch (e) {}
}

/* ========================================================================== */
/* FEATURE 5: PWA & OFFLINE SERVICE WORKER REGISTRATION                       */
/* ========================================================================== */

if ('serviceWorker' in navigator && (window.location.protocol === 'https:' || window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')) {
  let _gkdRefreshingSw = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (_gkdRefreshingSw) return;
    if (sessionStorage.getItem('gkd_sw_v10_refreshed') === '1') return;
    _gkdRefreshingSw = true;
    sessionStorage.setItem('gkd_sw_v10_refreshed', '1');
    window.location.reload();
  });
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then((reg) => {
      reg.update().catch(() => {});
    }).catch((err) => {
      console.warn('PWA Service Worker registration skipped or failed:', err);
    });
  });
}

/* ========================================================================== */
/* FEATURE 6: GURU SPEECH SYNTHESIS ENGINE (குரு உரை கேட்போம்)                 */
/* ========================================================================== */

let _currentSpeechUtterance = null;

function speakLessonText(text, btnElement) {
  if (!('speechSynthesis' in window)) {
    alert('உங்கள் உலாவியில் குரல் வாசிப்பு வசதி (Speech Synthesis) ஆதரிக்கப்படவில்லை.');
    return;
  }

  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    if (btnElement && btnElement.classList.contains('speaking')) {
      btnElement.classList.remove('speaking');
      btnElement.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg> குரு உரை கேட்க';
      return;
    }
  }

  const cleanText = text.replace(/<[^>]*>/g, '').trim();
  if (!cleanText) return;

  const utterance = new SpeechSynthesisUtterance(cleanText);
  utterance.rate = 0.88; // Calm, meditative pace
  utterance.pitch = 1.0;

  // Search for available Tamil voice
  const voices = window.speechSynthesis.getVoices();
  const tamilVoice = voices.find(v => v.lang.startsWith('ta')) || voices.find(v => v.lang.includes('IN'));
  if (tamilVoice) {
    utterance.voice = tamilVoice;
  }

  if (btnElement) {
    btnElement.classList.add('speaking');
    btnElement.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="currentColor"><rect x="5" y="5" width="14" height="14" rx="2"/></svg> நிறுத்துக';
  }

  utterance.onend = function() {
    if (btnElement) {
      btnElement.classList.remove('speaking');
      btnElement.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg> குரு உரை கேட்க';
    }
  };

  utterance.onerror = function() {
    if (btnElement) {
      btnElement.classList.remove('speaking');
      btnElement.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg> குரு உரை கேட்க';
    }
  };

  _currentSpeechUtterance = utterance;
  window.speechSynthesis.speak(utterance);
}

/* ========================================================================== */
/* FEATURE 7: UNIVERSAL TEMPLE BELL & AUDIO CHIME (432Hz HARMONICS)           */
/* ========================================================================== */

let _gkdAudioContext = null;

function getGurukulaAudioContext() {
  if (!_gkdAudioContext) {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (AudioContext) {
      _gkdAudioContext = new AudioContext();
    }
  }
  return _gkdAudioContext;
}

function playTempleBell() {
  try {
    const ctx = getGurukulaAudioContext();
    if (!ctx) return;
    if (ctx.state === 'suspended') {
      ctx.resume();
    }
    const now = ctx.currentTime;
    // Fundamental Bell strike + Harmonics (432Hz root, 864Hz octave, 1296Hz fifth, 1728Hz)
    const freqs = [432, 864, 1296, 1728];
    const gains = [0.4, 0.25, 0.15, 0.08];

    freqs.forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gainNode = ctx.createGain();

      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, now);

      gainNode.gain.setValueAtTime(gains[i], now);
      gainNode.gain.exponentialRampToValueAtTime(0.0001, now + 3.2);

      osc.connect(gainNode);
      gainNode.connect(ctx.destination);

      osc.start(now);
      osc.stop(now + 3.3);
    });
  } catch (err) {
    console.warn('Audio bell synthesis skipped:', err);
  }
}

/* ========================================================================== */
/* FEATURE 8: UNIVERSAL TOAST NOTIFICATION SYSTEM                            */
/* ========================================================================== */

function showToast(message, duration) {
  duration = duration || 3500;
  let container = document.getElementById('gurukula-toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'gurukula-toast-container';
    container.style.cssText = 'position:fixed;bottom:24px;right:24px;z-index:100000;display:flex;flex-direction:column;gap:10px;pointer-events:none;';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = 'gurukula-toast';
  toast.style.cssText = 'background:rgba(15,23,42,0.96);border:1px solid var(--border-gold-hover,#f6e05e);color:#ffffff;padding:12px 20px;border-radius:12px;box-shadow:0 10px 25px rgba(0,0,0,0.5),0 0 15px rgba(246,224,94,0.2);font-size:0.92rem;font-weight:600;display:flex;align-items:center;gap:10px;transform:translateY(20px);opacity:0;transition:all 0.3s cubic-bezier(0.16,1,0.3,1);pointer-events:auto;max-width:420px;line-height:1.5;';
  toast.innerHTML = '<span>' + message + '</span>';
  container.appendChild(toast);

  // Animate in
  requestAnimationFrame(() => {
    toast.style.transform = 'translateY(0)';
    toast.style.opacity = '1';
  });

  // Animate out
  setTimeout(() => {
    toast.style.transform = 'translateY(20px)';
    toast.style.opacity = '0';
    setTimeout(() => {
      if (toast.parentNode) {
        toast.parentNode.removeChild(toast);
      }
    }, 300);
  }, duration);
}

/* ========================================================================== */
/* FEATURE 9: GURUKULA STUDENT LMS PROGRESS TRACKER & COMPLETION SYSTEM      */
/* ========================================================================== */

function isChapterCompleted(grade, chapter) {
  try {
    return localStorage.getItem('gkd_completed_' + grade + '_' + chapter) === 'true';
  } catch (e) {
    return false;
  }
}

function updateLMSButtonUI(grade, chapter, isCompleted) {
  const btn = document.getElementById('lms-btn-' + grade + '-' + chapter);
  const icon = document.getElementById('lms-icon-' + grade + '-' + chapter);
  const text = document.getElementById('lms-text-' + grade + '-' + chapter);
  const box = document.getElementById('lms-box-' + grade + '-' + chapter);

  if (btn) {
    if (isCompleted) {
      btn.classList.add('completed');
      btn.style.background = 'rgba(16, 185, 129, 0.22)';
      btn.style.borderColor = '#10b981';
      btn.style.color = '#10b981';
      if (icon) icon.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>';
      if (text) text.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg> பாடம் நிறைவுற்றது (Completed)';
    } else {
      btn.classList.remove('completed');
      btn.style.background = 'rgba(56, 189, 248, 0.12)';
      btn.style.borderColor = 'rgba(56, 189, 248, 0.4)';
      btn.style.color = '#38bdf8';
      if (icon) icon.innerHTML = '<span class="gkd-status-circle"></span>';
      if (text) text.textContent = 'பாடம் முடிந்தது எனக் குறிக்கவும்';
    }
  }

  if (box) {
    if (isCompleted) {
      box.style.borderColor = 'rgba(16, 185, 129, 0.5)';
      box.style.background = 'rgba(16, 185, 129, 0.06)';
    } else {
      box.style.borderColor = '';
      box.style.background = '';
    }
  }
}

function toggleChapterCompletion(grade, chapter) {
  try {
    const key = 'gkd_completed_' + grade + '_' + chapter;
    const currentState = localStorage.getItem(key) === 'true';
    const newState = !currentState;

    if (newState) {
      localStorage.setItem(key, 'true');
      updateLMSButtonUI(grade, chapter, true);
      showToast('தரம் ' + grade + ' — பாடம் ' + chapter + ' வெற்றிகரமாக நிறைவுற்றது! (+50 வேத ஞான XP)');
      playTempleBell();
    } else {
      localStorage.removeItem(key);
      updateLMSButtonUI(grade, chapter, false);
      showToast('பாடப் பதிவு மீட்டமைக்கப்பட்டது.');
    }

    // If on school.html, update overall metrics dynamically
    if (typeof calculateOverallSchoolProgress === 'function') {
      calculateOverallSchoolProgress();
    }
  } catch (err) {
    console.error('Error toggling LMS chapter completion:', err);
  }
}

function restoreLMSProgress() {
  try {
    const buttons = document.querySelectorAll('[id^="lms-btn-"]');
    buttons.forEach(btn => {
      const parts = btn.id.split('-');
      if (parts.length >= 4) {
        const grade = parts[2];
        const chapter = parts[3];
        if (isChapterCompleted(grade, chapter)) {
          updateLMSButtonUI(grade, chapter, true);
        }
      }
    });

    if (typeof calculateOverallSchoolProgress === 'function') {
      calculateOverallSchoolProgress();
    }
  } catch (e) {
    console.warn('Could not restore LMS progress:', e);
  }
}

/* ========================================================================== */
/* FEATURE 10: PATANJALI 7-LEVEL MATRIX FILTER (SYLLABUS PORTAL)             */
/* ========================================================================== */

function filterPatLevel(level) {
  // Update pill active states
  const pills = document.querySelectorAll('.pat-pill-btn');
  pills.forEach(pill => {
    const oc = pill.getAttribute('onclick') || '';
    if (oc.includes("'" + level + "'")) {
      pill.classList.add('active');
    } else {
      pill.classList.remove('active');
    }
  });

  // Filter cards
  const cards = document.querySelectorAll('.pat-level-card');
  cards.forEach(card => {
    const cardLevel = card.getAttribute('data-pat-level');
    if (level === 'all' || cardLevel === level) {
      card.style.display = 'block';
    } else {
      card.style.display = 'none';
    }
  });

  if (level !== 'all') {
    const targetCard = document.querySelector('.pat-level-card[data-pat-level="' + level + '"]');
    if (targetCard) {
      targetCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }
}

/* ========================================================================== */
/* FEATURE 11: VIRTUES & ETHICAL TIERS FILTER (VIRTUES PORTAL)              */
/* ========================================================================== */

function filterVirtues(tier, btn) {
  // Sync tab pills
  document.querySelectorAll('.context-tab-pill').forEach(b => {
    const oc = b.getAttribute('onclick') || '';
    if (oc.includes("'" + tier + "'")) {
      b.classList.add('active');
    } else if (oc.includes('filterVirtues')) {
      b.classList.remove('active');
    }
  });

  // Sync tier-filter-btn
  document.querySelectorAll('.tier-filter-btn').forEach(b => {
    const oc = b.getAttribute('onclick') || '';
    if (oc.includes("'" + tier + "'")) {
      b.classList.add('active');
    } else {
      b.classList.remove('active');
    }
  });

  // Toggle display of .virtue-grade-block
  const blocks = document.querySelectorAll('.virtue-grade-block');
  blocks.forEach(b => {
    if (tier === 'all' || b.classList.contains(tier)) {
      b.style.display = 'block';
    } else {
      b.style.display = 'none';
    }
  });
}

// Alias for backwards compatibility
function filterTier(tier, btn) {
  filterVirtues(tier, btn);
}

/* ========================================================================== */
/* FEATURE 12: GKD INTERACTIVE DASHBOARD & WORKFLOW DRILL-DOWN CONTROLLER     */
/* ========================================================================== */

const GKD_GRADE_DETAILS = {
  1: {
    num: 1,
    title: "தரம் 1 — அறநெறி & ஆத்திசூடி",
    engTitle: "Grade 1 — Early Moral Foundation & Aathichoodi",
    age: "6-7 ஆண்டுகள்",
    ashrama: "பாலப் பருவம் (Early Childhood)",
    scripture: "ஔவையார் ஆத்திசூடி & கொன்றைவேந்தன்",
    competencies: ["அகிம்சை", "உண்மை பேசுதல்", "பெரியாரைப் பேணுதல்", "இயற்கை அன்பு"],
    desc: "அகர முதல எழுத்தறிவும், நற்பண்புகளும் தொடங்கும் அடிப்படைத் தளம். எளிய பாடல்கள் மற்றும் கதைகள் வழி நற்குண விதைப்பு.",
    url: "tharam-1.html"
  },
  2: {
    num: 2,
    title: "தரம் 2 — ஐந்திணையும் இயற்கை வழிபாடும்",
    engTitle: "Grade 2 — Compassion for Nature & Classical Landscapes",
    age: "7-8 ஆண்டுகள்",
    ashrama: "பாலப் பருவம் (Early Childhood)",
    scripture: "சங்க இலக்கிய ஐந்திணை & திருக்குறள் அறம்",
    competencies: ["மரங்களை நேசித்தல்", "மிருக கருணை", "ஆலய மரியாதை", "நீர்நிலைகள் பாதுகாப்பு"],
    desc: "குறிஞ்சி, முல்லை, மருதம், நெய்தல், பாலை நிலங்களின் தர்மமும், உயிர்களிடத்தில் அருள் செலுத்தும் இல்லறத் தொடக்கமும்.",
    url: "tharam-2.html"
  },
  3: {
    num: 3,
    title: "தரம் 3 — நால்வர் பெருமக்கள் தேவாரம்",
    engTitle: "Grade 3 — Four Nayanmar Saints & Devotional Music",
    age: "8-9 ஆண்டுகள்",
    ashrama: "வளரும் பருவம் (Growth & Wonder)",
    scripture: "அப்பர், சம்பந்தர், சுந்தரர், மாணிக்கவாசகர் தேவாரம்",
    competencies: ["தேவார இன்னிசை", "ஆலயத் தொண்டு", "உழவாரப்பணி", "பக்தி நெறி"],
    desc: "தமிழ் மறையான பன்னிரு திருமுறைகளின் தித்திக்கும் பதிகங்களை நாவாரப் பாடி மன அமைதியும் பக்தியும் பெறும் கானப் பயிற்சி.",
    url: "tharam-3.html"
  },
  4: {
    num: 4,
    title: "தரம் 4 — பொறையுடைமையும் சினமறுத்தலும்",
    engTitle: "Grade 4 — Forbearance, Truth & Conquering Wrath",
    age: "9-10 ஆண்டுகள்",
    ashrama: "வளரும் பருவம் (Growth & Wonder)",
    scripture: "திருக்குறள் (அறத்துப்பால் - துறவறவியல்)",
    competencies: ["பொறுமை", "சினமறுத்தல்", "இன்சொல்", "நல்லிணக்க நட்பு"],
    desc: "அகக் கோபத்தை வென்று பொறுமையோடு பிறரை மன்னிக்கும் உயர் குணப் பயிற்சி. நாலடியார் மற்றும் அறநெறிச்சார உசாவுதல்.",
    url: "tharam-4.html"
  },
  5: {
    num: 5,
    title: "தரம் 5 — ஊக்கமுடைமையும் சோழர் கலை அறிவியலும்",
    engTitle: "Grade 5 — Industry, Energy & Temple Sanctum Science",
    age: "10-11 ஆண்டுகள்",
    ashrama: "இடைப்பருவம் (Formative Intellect)",
    scripture: "பஞ்ச பூதத் தத்துவம் & சோழர் ஸ்தபதி நெறி",
    competencies: ["விடாமுயற்சி", "கட்டிடக்கலை அறிவியல்", "பஞ்ச பூத ஞானம்", "சுறுசுறுப்பு"],
    desc: "சோழர் கால பிரம்மாண்டக் கற்றளிகள், ஆகம சாஸ்திரம், மற்றும் சோம்பலின்றி செயலாற்றும் ஊக்கமுடைமைப் பயிற்சி.",
    url: "tharam-5.html"
  },
  6: {
    num: 6,
    title: "தரம் 6 — ஆள்வினையுடைமையும் தபோவனமும்",
    engTitle: "Grade 6 — Relentless Effort & Pancha Maha Yagnas",
    age: "11-12 ஆண்டுகள்",
    ashrama: "இடைப்பருவம் (Formative Intellect)",
    scripture: "திருவாசகம் (யாத்திரைப் பத்து) & குறள்",
    competencies: ["பஞ்ச மகா வேள்வி", "தபோவன சாதனை", "சுய ஒழுக்கம்", "குடும்ப மரியாதை"],
    desc: "அனுதினமும் குடும்பத்தில் ஆற்றவேண்டிய 5 மகா வேள்விகள் (பிரம்ம, தேவ, பித்ரு, மனுஷ்ய, பூத யக்ஞங்கள்) செயல்முறை பயிற்சி.",
    url: "tharam-6.html"
  },
  7: {
    num: 7,
    title: "தரம் 7 — தவ நெறியும் திருமந்திர யோகமும்",
    engTitle: "Grade 7 — Inner Mastery, Yogic Science & Meditation",
    age: "12-13 ஆண்டுகள்",
    ashrama: "முதிர் பருவம் (Adolescent Nobility)",
    scripture: "திருமூலர் திருமந்திரம் (அஷ்டாங்க யோகம்)",
    competencies: ["பிராணாயாமம்", "ஆசனம்", "நாடி சுத்தி", "உணவு மிதவாதம்"],
    desc: "உடம்பினை முன்னம் இழுக்கென்று எண்ணிப் பின்னர் உடம்பினுள்ளே உத்தமனைக் கண்ட திருமூலரின் யோக சாத்திர ஞானம்.",
    url: "tharam-7.html"
  },
  8: {
    num: 8,
    title: "தரம் 8 — நான்கு ஆசிரமங்களும் வாழ்வியல் நெறியும்",
    engTitle: "Grade 8 — Four Ashramas of Life & Grihastha Foundation",
    age: "13-14 ஆண்டுகள்",
    ashrama: "முதிர் பருவம் (Adolescent Nobility)",
    scripture: "வர்ணாசிரம தர்மம் & திருக்குறள் இல்லறவியல்",
    competencies: ["பிரம்மச்சரிய மாண்பு", "இல்லற நோக்கு", "வாழ்க்கைத் துணை நெறி", "சமூகக் கடமை"],
    desc: "பிரம்மச்சரியம், கிரகஸ்தம், வானப்பிரஸ்தம், சந்நியாசம் ஆகிய 4 நிலைகளில் இல்லறமே தலையாய தர்மம் என்பதை உணரும் தத்துவத் தெளிவு.",
    url: "tharam-8.html"
  },
  9: {
    num: 9,
    title: "தரம் 9 — சைவ சித்தாந்தமும் தருக்க சாத்திரமும்",
    engTitle: "Grade 9 — Saiva Siddhanta Dialectics & 28 Agamas",
    age: "14-15 ஆண்டுகள்",
    ashrama: "உயர் கல்வி நிலை (Philosophical Inquirer)",
    scripture: "28 சைவ ஆகமங்கள் & மெய்கண்ட சாத்திரங்கள்",
    competencies: ["பதி-பசு-பாசம்", "தருக்கம் & விவாதம்", "அளவையியல்", "மெய்ப்பொருள் காண்டல்"],
    desc: "அறிவியல் பூர்வமான சைவ சித்தாந்த தத்துவம், பிரமாணங்கள், மற்றும் இந்திய தத்துவங்களின் (ஷட்தரிசனங்கள்) ஆழ்ந்த ஒப்பாய்வு.",
    url: "tharam-9.html"
  },
  10: {
    num: 10,
    title: "தரம் 10 — தெரிந்து வினையாடலும் தலைமைத்துவமும்",
    engTitle: "Grade 10 — Deliberation in Action & Citizen Leadership",
    age: "15-16 ஆண்டுகள்",
    ashrama: "உயர் கல்வி நிலை (Leadership Disciple)",
    scripture: "திருக்குறள் பொருட்பால் (அரசியல் & அமைச்சு)",
    competencies: ["தெரிந்து செயல்வகை", "காலமறிதல்", "இடனறிதல்", "சூழ்ச்சித் திறன்"],
    desc: "சமூகத்திலும் தொழிலிலும் தர்ம வழியில் வெற்றிகரமாகத் தலைமை தாங்கி வழிநடத்தும் பொருட்பால் அரசமைச்சியல் தெளிவு.",
    url: "tharam-10.html"
  },
  11: {
    num: 11,
    title: "தரம் 11 — மெய்யுணர்தலும் செங்கோன்மையும்",
    engTitle: "Grade 11 — Truth Realization, Governance & Family Nobility",
    age: "16-17 ஆண்டுகள்",
    ashrama: "தலைமைப் பருவம் (Senior Statesman)",
    scripture: "திருக்குறள் மெய்யுணர்தல் & நீதிசாஸ்திரம்",
    competencies: ["செங்கோன்மை", "கொடுங்கோன்மை மறுப்பு", "மெய்யுணர்வு", "குடும்ப ஆட்சி"],
    desc: "அநீதிக்குத் தலைவணங்காத செங்கோல் ஆட்சி, இல்லறத்தில் குடும்பத் தலைவனாக நின்று உலகிற்கு நல்வழி காட்டும் சான்றாண்மை.",
    url: "tharam-11.html"
  },
  12: {
    num: 12,
    title: "தரம் 12 — அரசாளும் மாண்பும் ஜீவன்முக்திப் பேறும்",
    engTitle: "Grade 12 — Sovereignty, Grihastha Nirvana & Mukti",
    age: "17-18 ஆண்டுகள்",
    ashrama: "நிறைவுப் பருவம் (Jivanmukti & Samskara)",
    scripture: "திருக்குறள் இறைமாட்சி & சிவஞான போதம்",
    competencies: ["இறைமாட்சி", "கொல்லாமை", "ஜீவன்முக்தி", "சான்றோன் நிறைவு"],
    desc: "குருகுலக் கல்வியின் உச்சம்: சான்றோனாகி குடும்பத்தை வழிநடத்தி உலகியல் பந்தங்களை அறுத்தெறிந்து வாழ்விலேயே முக்தி பெறுதல்.",
    url: "tharam-12.html"
  }
};

// 1. Switch Dashboard Workflow
function setDashboardWorkflow(workflowId) {
  // Update Tab Buttons
  document.querySelectorAll('.workflow-tab-btn').forEach(btn => {
    if (btn.getAttribute('data-workflow') === workflowId) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  // Update Panels
  document.querySelectorAll('.dashboard-workflow-panel').forEach(panel => {
    if (panel.id === 'panel-' + workflowId) {
      panel.style.display = 'block';
    } else {
      panel.style.display = 'none';
    }
  });

  // Update Breadcrumb
  const crumbEl = document.getElementById('dashCurrentCrumb');
  const shortTitles = {
    'curriculum': '12 வாழ்வியல் நிலைகள்',
    'thirukkural': 'திருக்குறள் சினிமா அரங்கம்',
    'hymns': 'திருமுறைகள் & சந்நிதிகள்',
    'dinacharya': 'தினசரி ஆசிரம சாதனா'
  };

  if (crumbEl) {
    const titles = {
      'curriculum': 'தடம் 1: குருகுலக் கல்வி நிலைகள் (Grades 1-12)',
      'thirukkural': 'தடம் 2: திருக்குறள் சினிமா அரங்கம் (133 அதிகாரங்கள்)',
      'hymns': 'தடம் 3: திருமுறைகள் & சந்நிதிகள் (604 சுவடிகள்)',
      'dinacharya': 'தடம் 4: தினசரி ஆசிரம சாதனா & காலச்சக்கரம்'
    };
    crumbEl.textContent = titles[workflowId] || workflowId;
  }

  // Update Top Bar Breadcrumb
  const topBarCrumb = document.getElementById('topBarCurrentCrumb');
  if (topBarCrumb) {
    topBarCrumb.textContent = shortTitles[workflowId] || 'டாஷ்போர்டு';
  }

  // Save to localStorage
  try {
    localStorage.setItem('gkd_last_dashboard_workflow', workflowId);
  } catch (e) {}
}

// 2. Select Grade in Curriculum Drilldown
function selectGradeDrilldown(gradeNum) {
  const g = GKD_GRADE_DETAILS[gradeNum];
  if (!g) return;

  // Update Grade Pills
  document.querySelectorAll('.grade-pill-item').forEach(pill => {
    if (parseInt(pill.getAttribute('data-grade'), 10) === gradeNum) {
      pill.classList.add('active');
    } else {
      pill.classList.remove('active');
    }
  });

  // Render Grade Preview Box
  const previewBox = document.getElementById('gradeDrilldownPreview');
  if (previewBox) {
    const badgesHtml = g.competencies.map(c => `<span class="drilldown-tag" style="background:rgba(45,212,191,0.12); color:#2dd4bf; border:1px solid rgba(45,212,191,0.3);">${c}</span>`).join(' ');
    
    previewBox.innerHTML = `
      <div style="background: linear-gradient(135deg, rgba(10,23,40,0.95), rgba(6,17,30,0.95)); border: 1px solid var(--border-gold); border-radius: 14px; padding: 22px; box-shadow: 0 8px 25px rgba(0,0,0,0.45);">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; margin-bottom: 12px;">
          <div>
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
              <span class="source-badge" style="background: rgba(56,189,248,0.15); color: #38bdf8; border-color: rgba(56,189,248,0.35);">
                ${g.ashrama} • ${g.age}
              </span>
              <span style="font-size: 0.8rem; color: #94a3b8;">பாட நிலை #${g.num}</span>
            </div>
            <h3 style="color: #ffffff; font-size: 1.35rem; font-weight: 800; margin-bottom: 4px;">${g.title}</h3>
            <div style="color: #7dd3fc; font-size: 0.88rem; font-weight: 600;">${g.engTitle}</div>
          </div>
          <div style="display: flex; gap: 10px; flex-wrap: wrap;">
            <a href="${g.url}" class="sheet-btn sheet-btn-view" style="font-weight: 700; padding: 10px 18px; text-decoration: none; display: inline-flex; align-items: center; gap: 6px;">
              வகுப்பிற்குள் நுழைக <svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </a>
            <a href="syllabus.html" class="sheet-btn" style="background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.2); color: #cbd5e1; font-weight: 600; padding: 10px 16px; text-decoration: none; border-radius: 8px;">
              பாடத்திட்டம்
            </a>
          </div>
        </div>

        <p style="color: #cbd5e1; font-size: 0.92rem; line-height: 1.6; margin-bottom: 14px;">${g.desc}</p>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 14px; background: rgba(0,0,0,0.25); padding: 12px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06);">
          <div>
            <div style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase;">முதன்மை சுவடி / மூலம்:</div>
            <div style="font-size: 0.88rem; color: #f8fafc; font-weight: 600; margin-top: 2px;">${g.scripture}</div>
          </div>
          <div>
            <div style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase;">முக்கிய ஆளுமைகள் &amp; நற்பண்புகள்:</div>
            <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 4px;">${badgesHtml}</div>
          </div>
        </div>
      </div>
    `;
  }
}

// 3. Filter Grade Tiers in Curriculum
function filterGradeTier(tier) {
  document.querySelectorAll('.tier-pill-btn').forEach(btn => {
    if (btn.getAttribute('data-tier') === tier) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  const rangeMap = {
    'all': [1, 12],
    'foundation': [1, 4],
    'middle': [5, 8],
    'senior': [9, 12]
  };

  const range = rangeMap[tier] || [1, 12];
  document.querySelectorAll('.grade-pill-item').forEach(pill => {
    const num = parseInt(pill.getAttribute('data-grade'), 10);
    if (num >= range[0] && num <= range[1]) {
      pill.style.display = 'flex';
    } else {
      pill.style.display = 'none';
    }
  });

  // Select the first visible grade
  selectGradeDrilldown(range[0]);
}

// 4. Filter Thirukkural Chapters in Dashboard
function filterDashboardKuralPal(pal) {
  document.querySelectorAll('.kural-pal-pill').forEach(btn => {
    if (btn.getAttribute('data-pal') === pal) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  document.querySelectorAll('.kural-drilldown-card').forEach(card => {
    const cardPal = card.getAttribute('data-pal');
    if (pal === 'all' || cardPal === pal) {
      card.style.display = 'flex';
    } else {
      card.style.display = 'none';
    }
  });
}

// 5. Filter Sacred Hymns by Tradition in Dashboard
function filterDashboardHymns(tradition) {
  document.querySelectorAll('.hymn-tradition-pill').forEach(btn => {
    if (btn.getAttribute('data-tradition') === tradition) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  document.querySelectorAll('.hymn-drilldown-card').forEach(card => {
    const cardTrad = card.getAttribute('data-tradition');
    if (tradition === 'all' || cardTrad === tradition) {
      card.style.display = 'flex';
    } else {
      card.style.display = 'none';
    }
  });
}

// 6. Interactive Daily Sadhana / Yagna Checklist
function toggleYagnaCheck(index) {
  let state = [false, false, false, false, false];
  try {
    const saved = localStorage.getItem('gkd_daily_yagna_state');
    if (saved) state = JSON.parse(saved);
  } catch (e) {}

  state[index] = !state[index];
  try {
    localStorage.setItem('gkd_daily_yagna_state', JSON.stringify(state));
  } catch (e) {}

  renderYagnaChecklistUI(state);
}

function renderYagnaChecklistUI(state) {
  let doneCount = 0;
  state.forEach((isDone, idx) => {
    const item = document.getElementById('yagnaItem-' + idx);
    const box = document.getElementById('yagnaBox-' + idx);
    if (item && box) {
      if (isDone) {
        item.classList.add('done');
        box.innerHTML = '<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" style="width:14px;height:14px;"><polyline points="20 6 9 17 4 12"/></svg>';
        doneCount++;
      } else {
        item.classList.remove('done');
        box.innerHTML = '';
      }
    }
  });

  // Update progress
  const pct = Math.round((doneCount / 5) * 100);
  const fillEl = document.getElementById('yagnaProgressFill');
  const countEl = document.getElementById('yagnaDoneCount');
  if (fillEl) fillEl.style.width = pct + '%';
  if (countEl) countEl.textContent = `${doneCount}/5 (${pct}%)`;

  const kpiYagna = document.getElementById('kpiSadhanaPct');
  if (kpiYagna) kpiYagna.textContent = pct + '%';
}

function resetDailyYagnas() {
  const emptyState = [false, false, false, false, false];
  try {
    localStorage.setItem('gkd_daily_yagna_state', JSON.stringify(emptyState));
  } catch (e) {}
  renderYagnaChecklistUI(emptyState);
}

// 7. Auto-detect Active Yamam of the Day
function detectActiveYamam() {
  const now = new Date();
  const h = now.getHours();
  const m = now.getMinutes();
  const timeVal = h * 60 + m;

  let activeIdx = 0; // default Ushath (4:30 to 7:00)
  if (timeVal >= 270 && timeVal < 420) {
    activeIdx = 0; // Ushath 4:30 AM to 7:00 AM
  } else if (timeVal >= 420 && timeVal < 720) {
    activeIdx = 1; // Vidhya 7:00 AM to 12:00 PM
  } else if (timeVal >= 720 && timeVal < 1050) {
    activeIdx = 2; // Seva 12:00 PM to 5:30 PM
  } else {
    activeIdx = 3; // Sandhya / Sayahnam 5:30 PM to 8:30 PM+
  }

  // Highlight active Yamam card
  for (let i = 0; i < 4; i++) {
    const card = document.getElementById('yamaInteractive-' + i);
    if (card) {
      if (i === activeIdx) {
        card.classList.add('active-yamam');
      } else {
        card.classList.remove('active-yamam');
      }
    }
  }

  const kpiYamam = document.getElementById('kpiActiveYamam');
  if (kpiYamam) {
    const names = ['உஷத் காலம்', 'வித்யா காலம்', 'சேவா காலம்', 'சந்தியா காலம்'];
    kpiYamam.textContent = names[activeIdx] || 'உஷத் காலம்';
  }
}

// Initialize on DOM Ready
document.addEventListener('DOMContentLoaded', () => {
  // Detect last saved workflow or default to curriculum
  let lastWorkflow = 'curriculum';
  try {
    const saved = localStorage.getItem('gkd_last_dashboard_workflow');
    if (saved && document.getElementById('panel-' + saved)) {
      lastWorkflow = saved;
    }
  } catch (e) {}

  if (document.querySelector('.gkd-dashboard-shell')) {
    setDashboardWorkflow(lastWorkflow);
    selectGradeDrilldown(1);

    // Init yagnas
    let yState = [false, false, false, false, false];
    try {
      const s = localStorage.getItem('gkd_daily_yagna_state');
      if (s) yState = JSON.parse(s);
    } catch (e) {}
    renderYagnaChecklistUI(yState);

    // Detect Yamam
    detectActiveYamam();
  }

  if (document.querySelector('.zen-sanctuary-shell')) {
    goToZenSlide(0);
  }

  if (document.getElementById('kalviGradeFocusStage')) {
    selectKalviZenGrade(1);
  }
});

// ==========================================================================
// ZEN SANCTUARY FOCUS CONTROLLER — ONE CONTENT AT A TIME
// ==========================================================================
let currentZenIndex = 0;
const totalZenSlides = 5;

function goToZenSlide(index) {
  if (index < 0) index = totalZenSlides - 1;
  if (index >= totalZenSlides) index = 0;
  currentZenIndex = index;

  for (let i = 0; i < totalZenSlides; i++) {
    const card = document.getElementById('zenSlide-' + i);
    if (card) {
      if (i === currentZenIndex) {
        card.classList.add('active');
      } else {
        card.classList.remove('active');
      }
    }
  }

  document.querySelectorAll('.zen-step-item').forEach((btn, idx) => {
    if (idx === currentZenIndex) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  const counterEl = document.getElementById('zenCurrentIndex');
  if (counterEl) {
    counterEl.textContent = (currentZenIndex + 1);
  }

  const topBarCrumb = document.getElementById('topBarCurrentCrumb');
  const zenTitles = [
    'வாழ்வியல் கல்வி (12 நிலைகள்)',
    'அமுதத் திருக்குறள் நெறி',
    'திருமுறைகள் & இறை நாதம்',
    'தினசரி ஆசிரம சாதனா',
    'உயர்கல்வி & சமாவர்த்தனம்'
  ];
  if (topBarCrumb) {
    topBarCrumb.textContent = zenTitles[currentZenIndex] || 'முகப்பு';
  }
}

function nextZenSlide() {
  goToZenSlide(currentZenIndex + 1);
}

function prevZenSlide() {
  goToZenSlide(currentZenIndex - 1);
}

// ==========================================================================
// KALVI ZEN FOCUS CONTROLLER — ONE GRADE AT A TIME
// ==========================================================================
const GKD_GRADE_IMAGES = {
  1: "assets/images/lessons/children_feeding_creatures.jpg",
  2: "assets/images/lessons/shiva_tripundram.jpg",
  3: "assets/images/lessons/grade3_naalvar_saints.jpg",
  4: "assets/images/lessons/grade4_appar_service.jpg",
  5: "assets/images/lessons/grade5_sundarar_thiruvarur.jpg",
  6: "assets/images/lessons/grade6_pancha_maha_yajna.jpg",
  7: "assets/images/lessons/grade7_periyapuranam_sekkizhar.jpg",
  8: "assets/images/lessons/grade8_chatur_ashrama.jpg",
  9: "assets/images/lessons/grade9_saiva_agamas.jpg",
  10: "assets/images/lessons/grade10_pati_pasu_pasam.jpg",
  11: "assets/images/lessons/grade11_nachiketas_yama.jpg",
  12: "assets/images/lessons/grade12_grihastha_nirvana.jpg"
};

let currentKalviZenGrade = 1;

function selectKalviZenGrade(gradeNum) {
  if (gradeNum < 1) gradeNum = 12;
  if (gradeNum > 12) gradeNum = 1;
  currentKalviZenGrade = gradeNum;

  const data = GKD_GRADE_DETAILS[gradeNum];
  if (!data) return;

  // Update stepper buttons
  document.querySelectorAll('.zen-grade-btn').forEach(btn => {
    const g = parseInt(btn.getAttribute('data-grade'), 10);
    if (g === gradeNum) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  // Update counter
  const counter = document.getElementById('kalviZenCounter');
  if (counter) counter.textContent = `வகுப்பு ${gradeNum} / 12`;

  // Update image
  const img = document.getElementById('kalviZenImg');
  if (img) {
    img.src = GKD_GRADE_IMAGES[gradeNum] || 'assets/images/lessons/children_feeding_creatures.jpg';
    img.alt = data.title;
  }

  // Update badge
  const badge = document.getElementById('kalviZenBadge');
  if (badge) badge.textContent = `தரம் ${gradeNum} • ${data.ashrama}`;

  // Update titles
  const title = document.getElementById('kalviZenTitle');
  if (title) title.textContent = data.title;

  const engTitle = document.getElementById('kalviZenEngTitle');
  if (engTitle) engTitle.textContent = data.engTitle;

  // Update meta
  const meta = document.getElementById('kalviZenMeta');
  if (meta) meta.textContent = `பருவம்: ${data.age} • ${data.ashrama}`;

  const scripture = document.getElementById('kalviZenScripture');
  if (scripture) scripture.textContent = data.scripture;

  // Update desc
  const desc = document.getElementById('kalviZenDesc');
  if (desc) desc.textContent = data.desc;

  // Update competencies
  const compContainer = document.getElementById('kalviZenCompetencies');
  if (compContainer && Array.isArray(data.competencies)) {
    compContainer.innerHTML = data.competencies.map(c => 
      `<span style="background: rgba(45, 212, 191, 0.12); color: #2dd4bf; border: 1px solid rgba(45, 212, 191, 0.3); padding: 4px 10px; border-radius: 8px; font-size: 0.8rem; font-weight: 600;">${c}</span>`
    ).join('');
  }

  // Update CTA link
  const link = document.getElementById('kalviZenLink');
  if (link) {
    link.href = data.url;
    link.textContent = `தரம் ${gradeNum} பாடநூல் & கையேட்டைத் திறக்க →`;
  }
}

function nextKalviZenGrade() {
  selectKalviZenGrade(currentKalviZenGrade + 1);
}

function prevKalviZenGrade() {
  selectKalviZenGrade(currentKalviZenGrade - 1);
}

function toggleKalviFullGrid() {
  const grid = document.getElementById('kalviFullGradesGrid');
  const btn = document.getElementById('kalviGridToggleBtn');
  if (!grid) return;
  const isHidden = window.getComputedStyle(grid).display === 'none';
  if (isHidden) {
    grid.style.display = 'grid';
    if (btn) {
      btn.innerHTML = `<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg> <span>முழுப் பட்டியலை மறைத்து ஒற்றை வகுப்புக் காட்சியைக் காண்க (Focus Mode)</span>`;
    }
    grid.scrollIntoView({ behavior: 'smooth' });
  } else {
    grid.style.display = 'none';
    if (btn) {
      btn.innerHTML = `<svg class="gkd-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg> <span>அனைத்து 12 வகுப்புகளையும் ஒரே பார்வையில் காண்க (Show Full Grid)</span>`;
    }
  }
}

window.addEventListener('keydown', function(e) {
  if (document.querySelector('.zen-sanctuary-shell')) {
    if (e.key === 'ArrowRight') {
      nextZenSlide();
    } else if (e.key === 'ArrowLeft') {
      prevZenSlide();
    }
  } else if (document.getElementById('kalviGradeFocusStage')) {
    if (e.key === 'ArrowRight') {
      nextKalviZenGrade();
    } else if (e.key === 'ArrowLeft') {
      prevKalviZenGrade();
    }
  }
});

/* ============================================================== */
/* ATMOSPHERIC SACRED SANCTUM: LIVING DHEEPA, DHOOPA & DRIZZLE     */
/* ============================================================== */

let gkdDrizzleActive = true;
let gkdDrizzleAnimId = null;

function initSpiritualAtmosphere() {
  if (typeof document === 'undefined' || !document.body) return;
  if (document.body.classList.contains('divine-home')) return; // Keep homepage pure & zero-clutter
  if (document.getElementById('gkdAtmosphereContainer')) return;

  const container = document.createElement('div');
  container.id = 'gkdAtmosphereContainer';
  container.className = 'gkd-atmosphere-container';
  container.setAttribute('aria-hidden', 'true');
  container.innerHTML = `
    <!-- Mild Falling Drizzle Canvas -->
    <canvas id="gkdDrizzleCanvas" class="gkd-drizzle-canvas"></canvas>

    <!-- Living Dheepa (Bottom-Left Corner) -->
    <div class="gkd-corner-sanctuary gkd-corner-dheepam" id="gkdCornerDheepam" title="மங்கல அகல் தீபம் — நல்வாழ்வின் பேரொளி (Click to invoke light &amp; chime)" role="button" tabindex="0" aria-label="மங்கல தீபம்">
      <svg class="gkd-dheepam-svg" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="32" cy="22" r="18" fill="url(#gkdDheepamHaloGlow)" class="gkd-flame-halo" />
        <path class="gkd-flame-outer" d="M32 6 C28 14 22 22 25 29 C27 34 37 34 39 29 C42 22 36 14 32 6 Z" fill="url(#gkdDheepamFlameOuterGrad)" />
        <path class="gkd-flame-inner" d="M32 12 C30 17 26 23 28 28 C29.5 31 34.5 31 36 28 C38 23 34 17 32 12 Z" fill="url(#gkdDheepamFlameInnerGrad)" />
        <line x1="32" y1="28" x2="32" y2="34" stroke="#451a03" stroke-width="2" stroke-linecap="round" />
        <ellipse cx="32" cy="38" rx="22" ry="7" fill="url(#gkdDheepamBrassGradRim)" />
        <path d="M10 38 C10 46 20 54 32 54 C44 54 54 46 54 38 Z" fill="url(#gkdDheepamBrassGradBody)" />
        <path d="M22 53 L20 59 L44 59 L42 53 Z" fill="url(#gkdDheepamBrassGradStand)" />
        <ellipse cx="32" cy="40" rx="16" ry="3" stroke="#fef08a" stroke-width="0.8" opacity="0.6" />
        <defs>
          <radialGradient id="gkdDheepamHaloGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#fbbf24" stop-opacity="0.8" />
            <stop offset="60%" stop-color="#f59e0b" stop-opacity="0.3" />
            <stop offset="100%" stop-color="#d97706" stop-opacity="0" />
          </radialGradient>
          <linearGradient id="gkdDheepamFlameOuterGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#fef08a" />
            <stop offset="45%" stop-color="#f59e0b" />
            <stop offset="85%" stop-color="#dc2626" />
            <stop offset="100%" stop-color="#991b1b" />
          </linearGradient>
          <linearGradient id="gkdDheepamFlameInnerGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#ffffff" />
            <stop offset="60%" stop-color="#fef08a" />
            <stop offset="100%" stop-color="#f59e0b" />
          </linearGradient>
          <linearGradient id="gkdDheepamBrassGradRim" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#d97706" />
            <stop offset="50%" stop-color="#fde68a" />
            <stop offset="100%" stop-color="#b45309" />
          </linearGradient>
          <linearGradient id="gkdDheepamBrassGradBody" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#f59e0b" />
            <stop offset="60%" stop-color="#b45309" />
            <stop offset="100%" stop-color="#78350f" />
          </linearGradient>
          <linearGradient id="gkdDheepamBrassGradStand" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#78350f" />
            <stop offset="50%" stop-color="#fde68a" />
            <stop offset="100%" stop-color="#78350f" />
          </linearGradient>
        </defs>
      </svg>
      <span class="gkd-corner-label">மங்கல தீபம்</span>
    </div>

    <!-- Living Dhoopa (Bottom-Right Corner) -->
    <div class="gkd-corner-sanctuary gkd-corner-dhoopam" id="gkdCornerDhoopam" title="சுகந்த சாம்பிராணித் தூபம் — மன அமைதி &amp; தெய்வீக நறுமணம் (Click to invoke peace &amp; fragrance)" role="button" tabindex="0" aria-label="சுகந்த தூபம்">
      <div class="gkd-dhoopam-smoke-stage">
        <span class="gkd-smoke-wisp wisp-1"></span>
        <span class="gkd-smoke-wisp wisp-2"></span>
        <span class="gkd-smoke-wisp wisp-3"></span>
        <span class="gkd-smoke-wisp wisp-4"></span>
      </div>
      <svg class="gkd-dhoopam-svg" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
        <ellipse cx="32" cy="30" rx="14" ry="5" fill="url(#gkdDhoopamEmberGrad)" class="gkd-dhoopam-embers" />
        <circle cx="28" cy="29" r="2.2" fill="#ffedd5" class="gkd-ember-spark spark-1" />
        <circle cx="35" cy="31" r="1.8" fill="#fef08a" class="gkd-ember-spark spark-2" />
        <path d="M18 30 C18 20 25 15 32 15 C39 15 46 20 46 30 Z" fill="url(#gkdDhoopamBrassGradLid)" opacity="0.88" />
        <circle cx="32" cy="20" r="1.5" fill="#18181b" />
        <circle cx="27" cy="24" r="1.3" fill="#18181b" />
        <circle cx="37" cy="24" r="1.3" fill="#18181b" />
        <circle cx="32" cy="26" r="1.5" fill="#f97316" />
        <ellipse cx="32" cy="30" rx="19" ry="6" stroke="url(#gkdDhoopamBrassGradRim)" stroke-width="2.5" fill="none" />
        <path d="M13 30 C13 42 22 47 32 47 C42 47 51 42 51 30 Z" fill="url(#gkdDhoopamBrassGradBody)" />
        <path d="M14 34 C8 36 6 42 8 46 C10 49 14 47 16 43" stroke="url(#gkdDhoopamBrassGradRim)" stroke-width="2.8" stroke-linecap="round" fill="none" />
        <path d="M26 47 L23 57 L27 57 L29 47 Z" fill="url(#gkdDhoopamBrassGradStand)" />
        <path d="M38 47 L35 47 L37 57 L41 57 Z" fill="url(#gkdDhoopamBrassGradStand)" />
        <path d="M30 47 L31 58 L33 58 L34 47 Z" fill="url(#gkdDhoopamBrassGradStand)" />
        <defs>
          <radialGradient id="gkdDhoopamEmberGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#ffedd5" />
            <stop offset="35%" stop-color="#f97316" />
            <stop offset="75%" stop-color="#dc2626" />
            <stop offset="100%" stop-color="#450a0a" />
          </radialGradient>
          <linearGradient id="gkdDhoopamBrassGradLid" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#fde68a" />
            <stop offset="60%" stop-color="#b45309" />
            <stop offset="100%" stop-color="#78350f" />
          </linearGradient>
          <linearGradient id="gkdDhoopamBrassGradRim" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#b45309" />
            <stop offset="50%" stop-color="#fef08a" />
            <stop offset="100%" stop-color="#92400e" />
          </linearGradient>
          <linearGradient id="gkdDhoopamBrassGradBody" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#d97706" />
            <stop offset="70%" stop-color="#78350f" />
            <stop offset="100%" stop-color="#451a03" />
          </linearGradient>
          <linearGradient id="gkdDhoopamBrassGradStand" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#92400e" />
            <stop offset="100%" stop-color="#451a03" />
          </linearGradient>
        </defs>
      </svg>
      <span class="gkd-corner-label">சுகந்த தூபம்</span>
    </div>

    <!-- Atmosphere Controls & @guru-kula-desam Discography Auto-Player Pill -->
    <div class="gkd-atmosphere-controls" id="gkdAtmoControls">
      <div class="gkd-disco-controls-group" id="gkdDiscoBar" title="@guru-kula-desam Discography Auto-Player (50% Volume)">
        <button type="button" class="gkd-atmo-btn gkd-disco-play-btn active" id="gkdDiscoPlayBtn" onclick="toggleGurukulaDiscography()" title="@guru-kula-desam இசை: இயக்கு / நிறுத்து (Play / Pause Discography)">
          <span id="gkdDiscoPlayIcon">⏸️</span>
          <span class="gkd-disco-badge">@guru-kula-desam</span>
        </button>
        <button type="button" class="gkd-disco-track-btn" id="gkdDiscoTrackBtn" onclick="openCurrentDiscographyVideo()" title="தற்போதைய பாடலை காணொளியாகத் திறக்க (Click to view video &amp; lyrics)">
          <span class="gkd-disco-eq" id="gkdDiscoEq"><span></span><span></span><span></span></span>
          <span class="gkd-disco-title" id="gkdDiscoTitle">இறை இசைப் பெட்டகம் (Discography)...</span>
        </button>
        <button type="button" class="gkd-atmo-btn gkd-disco-nav-btn" onclick="prevGurukulaDiscographyTrack()" title="முந்தைய பாடல் (Previous Song)">⏮</button>
        <button type="button" class="gkd-atmo-btn gkd-disco-nav-btn" onclick="nextGurukulaDiscographyTrack()" title="அடுத்த பாடல் (Next Song)">⏭</button>
        <span class="gkd-disco-vol-wrap" title="ஒலியளவு (Volume: 50% Default)">
          <span class="gkd-disco-vol-icon" id="gkdDiscoVolIcon" onclick="toggleGurukulaDiscographyMute()">🔉</span>
          <input type="range" id="gkdDiscoVolSlider" class="gkd-disco-vol-slider" min="0" max="100" value="50" oninput="setGurukulaDiscographyVolume(this.value)" aria-label="Discography Volume">
          <span class="gkd-disco-vol-label" id="gkdDiscoVolLabel">50%</span>
        </span>
      </div>
      <span class="gkd-atmo-sep" style="opacity: 0.35;">|</span>
      <button type="button" class="gkd-atmo-btn active" id="gkdDrizzleToggleBtn" onclick="toggleDrizzleEffect()" title="தூறல் கட்டுப்பாடு (Toggle Drizzle)">
        <span>🌧️</span> <span id="gkdDrizzleBtnLabel">தூறல்</span>
      </button>
      <span class="gkd-atmo-sep" style="opacity: 0.35;">|</span>
      <button type="button" class="gkd-atmo-btn" onclick="playTempleBell(); showToast('🔔 <strong>கோவில் மணி நாதம்:</strong> ஓம் நமச்சிவாய — மங்கலம் பெருகுக!', 3000);" title="ஆலய மணி நாதம் ஒலிக்க">
        <span>🔔</span> <span class="gkd-bell-label">மணி நாதம்</span>
      </button>
    </div>
  `;

  document.body.appendChild(container);

  // Setup interactions
  const dheepam = document.getElementById('gkdCornerDheepam');
  if (dheepam) {
    const handleDheepam = () => {
      playTempleBell();
      dheepam.classList.add('blessed');
      setTimeout(() => dheepam.classList.remove('blessed'), 1200);
      showToast('🪔 <strong>மங்கல அகல் தீபம்:</strong> குருவருள் பேரொளி எங்கும் பரவுக — அக இருள் நீங்கி நல்வொளி பெருகுக!', 3500);
    };
    dheepam.addEventListener('click', handleDheepam);
    dheepam.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') handleDheepam(); });
  }

  const dhoopam = document.getElementById('gkdCornerDhoopam');
  if (dhoopam) {
    const handleDhoopam = () => {
      playTempleBell();
      dhoopam.classList.add('fragrant');
      setTimeout(() => dhoopam.classList.remove('fragrant'), 1200);
      showToast('🌿 <strong>சுகந்த சாம்பிராணித் தூபம்:</strong> தூய நறுமணம் பரவுக — இல்லமும் உள்ளமும் தூய்மையும் அமைதியும் பெறுக!', 3500);
    };
    dhoopam.addEventListener('click', handleDhoopam);
    dhoopam.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') handleDhoopam(); });
  }

  // Start Canvas Drizzle
  startDrizzleEngine();

  // Start @guru-kula-desam Discography Auto-Player at 50% volume
  initGurukulaDiscographyPlayer();
}

function startDrizzleEngine() {
  const canvas = document.getElementById('gkdDrizzleCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  // Respect reduced motion
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    gkdDrizzleActive = false;
    canvas.style.display = 'none';
    const btn = document.getElementById('gkdDrizzleToggleBtn');
    if (btn) btn.classList.remove('active');
    return;
  }

  // Check saved preference
  const savedDrizzle = localStorage.getItem('gkd_drizzle_enabled');
  if (savedDrizzle === 'false') {
    gkdDrizzleActive = false;
    canvas.style.display = 'none';
    const btn = document.getElementById('gkdDrizzleToggleBtn');
    if (btn) btn.classList.remove('active');
    return;
  }

  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  window.addEventListener('resize', () => {
    if (!canvas) return;
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  }, { passive: true });

  const dropCount = width < 768 ? 32 : 65;
  const drops = [];

  for (let i = 0; i < dropCount; i++) {
    drops.push({
      x: Math.random() * (width + 100) - 50,
      y: Math.random() * height,
      len: Math.random() * 12 + 10,
      speed: Math.random() * 3.5 + 4.5,
      slant: 0.12 + Math.random() * 0.08,
      opacity: Math.random() * 0.18 + 0.08,
      isGolden: Math.random() < 0.22,
      thickness: Math.random() * 0.6 + 0.8
    });
  }

  function renderDrizzle() {
    if (!gkdDrizzleActive) return;
    ctx.clearRect(0, 0, width, height);

    for (let i = 0; i < drops.length; i++) {
      const d = drops[i];

      ctx.beginPath();
      ctx.moveTo(d.x, d.y);
      ctx.lineTo(d.x + d.len * d.slant, d.y + d.len);

      if (d.isGolden) {
        ctx.strokeStyle = 'rgba(253, 224, 71, ' + (d.opacity * 1.4) + ')';
      } else {
        ctx.strokeStyle = 'rgba(186, 230, 253, ' + d.opacity + ')';
      }

      ctx.lineWidth = d.thickness;
      ctx.lineCap = 'round';
      ctx.stroke();

      d.y += d.speed;
      d.x += d.speed * d.slant;

      if (d.y > height) {
        d.y = -d.len - 10;
        d.x = Math.random() * (width + 100) - 50;
      }
      if (d.x > width + 50) {
        d.x = -20;
      }
    }

    gkdDrizzleAnimId = requestAnimationFrame(renderDrizzle);
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      if (gkdDrizzleAnimId) cancelAnimationFrame(gkdDrizzleAnimId);
    } else if (gkdDrizzleActive) {
      gkdDrizzleAnimId = requestAnimationFrame(renderDrizzle);
    }
  });

  gkdDrizzleAnimId = requestAnimationFrame(renderDrizzle);
}

function toggleDrizzleEffect() {
  gkdDrizzleActive = !gkdDrizzleActive;
  localStorage.setItem('gkd_drizzle_enabled', gkdDrizzleActive ? 'true' : 'false');
  const canvas = document.getElementById('gkdDrizzleCanvas');
  const btn = document.getElementById('gkdDrizzleToggleBtn');
  if (canvas) {
    canvas.style.display = gkdDrizzleActive ? 'block' : 'none';
  }
  if (btn) {
    btn.classList.toggle('active', gkdDrizzleActive);
  }
  if (gkdDrizzleActive) {
    startDrizzleEngine();
    showToast('🌧️ <strong>மங்கலத் தூறல்:</strong> இயங்குகிறது (Drizzle Active)', 2200);
  } else {
    if (gkdDrizzleAnimId) cancelAnimationFrame(gkdDrizzleAnimId);
    showToast('🌧️ <strong>மங்கலத் தூறல்:</strong> நிறுத்தப்பட்டது (Drizzle Paused)', 2200);
  }
}



/* ===== UX FIX: shared course-sidebar handlers + a11y helpers (pages that lack inline copies) ===== */
(function () {
  if (typeof window.toggleCourseSidebar !== 'function') {
    window.toggleCourseSidebar = function () {
      var s = document.getElementById('courseSidebar'), o = document.getElementById('courseSidebarOverlay');
      if (!s || !o) return;
      var open = s.classList.toggle('open');
      o.classList.toggle('active', open);
      document.body.style.overflow = open ? 'hidden' : '';
    };
  }
  if (typeof window.closeCourseSidebar !== 'function') {
    window.closeCourseSidebar = function () {
      var s = document.getElementById('courseSidebar'), o = document.getElementById('courseSidebarOverlay');
      if (!s || !o) return;
      s.classList.remove('open'); o.classList.remove('active'); document.body.style.overflow = '';
    };
  }
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') window.closeCourseSidebar(); });
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('img:not([alt])').forEach(function (i) { i.setAttribute('alt', ''); });
    document.querySelectorAll('button').forEach(function (b) {
      if (!(b.textContent || '').trim() && !b.getAttribute('aria-label') && !b.title) b.setAttribute('aria-label', 'பொத்தான்');
    });
  });
})();

/* ==========================================================================
   ASHRAM CONTEXTUAL DRAWER & POPUP MODAL ENGINE
   Retains context from trigger button; zero scroll disruption
   ========================================================================== */

const ASHRAM_STAGE_DATA = {
  primary: {
    badge: '1. பாலப் பருவம் • தொடக்கக் கல்வி (Grades 1 – 4)',
    title: 'பாலப் பருவம் — ஆரம்ப & வளர்ச்சி நிலை',
    subtitle: 'வயது 6 – 9 • 1–2 நூல்கள் • விளையாடிப் பயிலல் & 3 Ds அறநெறி',
    overview: 'தொடக்கக் கல்வியின் நோக்கம் குழந்தைகளைச் சுமையின்றி மகிழ்ச்சியுடன் கற்க வைப்பதாகும். தரம் 1 & 2 வகுப்புகளுக்கு "நற்செய்கை" என்ற ஒரே ஒரு நூல் மட்டுமே — அதில் 60/64 பக்க அசல் சித்திரப் பாடப்புத்தகம் வடிவில் பாலர் பயில்வு அமைக்கப்பட்டுள்ளது. தரம் 3 & 4 வகுப்புகளுக்கு "நற்செய்கை" மற்றும் "நற்பண்பு" (பண்பும் ஒழுக்கமும்) ஆகிய 2 நூல்கள் மட்டுமே. விளையாடிப் பயிலல், பகிர்ந்து உண்ணல், எளிய ஒழுக்க நெறிமுறைகள் 3 Ds (கடமை, கட்டுப்பாடு, கண்ணியம்) வழியில் புகட்டப்படுகின்றன.',
    books: [
      { name: 'நற்செய்கை (Narcheyal)', desc: 'தரம் 1 & 2 (1 நூல் மட்டுமே): எளிய நற்செய்கைகள், பெரியோரை வணங்குதல், இயற்கை நேயம், 60/64 பக்க அசல் சித்திரப் பாடநூல்', meta: '7 அத்தியாயங்கள்' },
      { name: 'நற்பண்பு (Narpanbu)', desc: 'தரம் 3 & 4 (கூடுதல் 2-வது நூல்): வாய்மை, பணிவு, பொறுமை, பகிர்தல் மற்றும் நல்ல பழக்கவழக்கங்கள்', meta: '7 அத்தியாயங்கள்' }
    ],
    grades: [
      { title: 'தரம் 1', sub: 'நற்செய்கை (1 நூல்)', url: 'tharam-1.html' },
      { title: 'தரம் 2', sub: 'நற்செய்கை (1 நூல்)', url: 'tharam-2.html' },
      { title: 'தரம் 3', sub: 'நற்செய்கை & நற்பண்பு (2 நூல்கள்)', url: 'tharam-3.html' },
      { title: 'தரம் 4', sub: 'நற்செய்கை & நற்பண்பு (2 நூல்கள்)', url: 'tharam-4.html' }
    ],
    flagshipUrl: 'tharam-1.html',
    flagshipLabel: 'தரம் 1 வகுப்பறைக்குச் செல்க ➔'
  },
  middle: {
    badge: '2. இளம் பருவம் • நடுநிலைப் பள்ளி (Grades 5 – 8)',
    title: 'இளம் பருவம் — பண்பாடு & சமூக நெறி',
    subtitle: 'வயது 10 – 13 • 5 நூல்கள் • 35 அத்தியாயங்கள் • பக்தி, பண்பு & இல்லற சாதனா',
    overview: 'இளம் பருவ மாணவர்களுக்கு உள்ளொழுக்கமும் சமூகப் பொறுப்பும் கற்பிக்கப்படுகிறது. நற்சிந்தனை மற்றும் நற்சொல் தவிர்த்து மற்ற 5 நூல்கள் பாடத்திட்டமாக அமைகின்றன. திருமுறை பக்திப் பாடல்கள், பெரியபுராண நாயன்மார்களின் தியாக வரலாறு, அன்றாட பஞ்ச மகா யாகங்கள் மற்றும் ஜீவகாருண்ய ஒழுக்கம் ஆகியவை 3 Ds நெறிமுறைகளுடன் கற்பிக்கப்படுகின்றன.',
    books: [
      { name: '1. நன்னெறி (Nanneri)', desc: 'ஆசிரிய பக்தி, பெற்றோர் மரியாதை, மனக்கட்டுப்பாடு', meta: '7 அத்தியாயங்கள்' },
      { name: '2. நல்லறம் (Nallaram)', desc: 'இல்லற நெறி, பிறருதவி, ஜீவகாருண்யம்', meta: '7 அத்தியாயங்கள்' },
      { name: '3. நற்பண்பு (Narpanbu)', desc: 'வாய்மை, சகிப்புத்தன்மை, நேர்மை, இன்முகம்', meta: '7 அத்தியாயங்கள்' },
      { name: '4. நற்துணை (Narthunai)', desc: 'தேவாரத் திருமுறை, அபயம், சரணாகதி', meta: '7 அத்தியாயங்கள்' },
      { name: '5. நற்செய்கை (Narcheyal)', desc: 'தினசரி சாதனா, வழிபாட்டு நெறி, சமூகத் தொண்டு', meta: '7 அத்தியாயங்கள்' }
    ],
    grades: [
      { title: 'தரம் 5', sub: '5 நூல்கள் (35 அத்.)', url: 'tharam-5.html' },
      { title: 'தரம் 6', sub: '5 நூல்கள் (35 அத்.)', url: 'tharam-6.html' },
      { title: 'தரம் 7', sub: '5 நூல்கள் (35 அத்.)', url: 'tharam-7.html' },
      { title: 'தரம் 8', sub: '5 நூல்கள் (35 அத்.)', url: 'tharam-8.html' }
    ],
    flagshipUrl: 'tharam-5.html',
    flagshipLabel: 'தரம் 5 வகுப்பறைக்குச் செல்க ➔'
  },
  secondary: {
    badge: '3. உயர்நிலைப் பருவம் • உயர்நிலைப் பள்ளி (Grades 9 – 10)',
    title: 'உயர்நிலைப் பருவம் — அறநெறி, வாய்மை & சமூகம்',
    subtitle: 'வயது 14 – 15 • 6 நூல்கள் • 42 அத்தியாயங்கள் • இன்சொல், வள்ளலார் & சைவ சித்தாந்தம்',
    overview: 'உயர்நிலைப் பள்ளியில் மாணவர்களின் சொல்வன்மையும் அறவுணர்வும் செழுமை பெறுகின்றன. இங்கு நற்சொல் (இனியவை கூறல், வாய்மை, நாவடக்கம்) சேர்க்கப்பட்டு மொத்தம் 6 நூல்கள் பயிற்றுவிக்கப்படுகின்றன. வள்ளலாரின் ஜீவகாருண்ய ஒழுக்கம், சைவ சித்தாந்த அடிப்படைகள் மற்றும் சமுதாய அறப்பணிகள் முன்னிறுத்தப்படுகின்றன.',
    books: [
      { name: '1. நன்னெறி (Nanneri)', desc: 'ஆத்ம சுத்தி, மன ஒருமைப்பாடு, உறுதி', meta: '7 அத்தியாயங்கள்' },
      { name: '2. நல்லறம் (Nallaram)', desc: 'சமூக சமத்துவம், பொதுநலம், அறக்கொடை', meta: '7 அத்தியாயங்கள்' },
      { name: '3. நற்பண்பு (Narpanbu)', desc: 'வீரம், விவேகம், தர்ம உறுதி', meta: '7 அத்தியாயங்கள்' },
      { name: '4. நற்துணை (Narthunai)', desc: 'திருவாசகம், திருப்புகழ் தத்துவப் பயில்வு', meta: '7 அத்தியாயங்கள்' },
      { name: '5. நற்சொல் (Narchol)', desc: 'இனியவை நாற்பது, திருக்குறள் இன்சொல், வாக்குச் சுத்தி', meta: '7 அத்தியாயங்கள்' },
      { name: '6. நற்செய்கை (Narcheyal)', desc: 'பஞ்ச மகா யாகங்கள், சுற்றுச்சூழல் தர்மம்', meta: '7 அத்தியாயங்கள்' }
    ],
    grades: [
      { title: 'தரம் 9', sub: '6 நூல்கள் (42 அத்.)', url: 'tharam-9.html' },
      { title: 'தரம் 10', sub: '6 நூல்கள் (42 அத்.)', url: 'tharam-10.html' }
    ],
    flagshipUrl: 'tharam-9.html',
    flagshipLabel: 'தரம் 9 வகுப்பறைக்குச் செல்க ➔'
  },
  senior: {
    badge: '4. மேல்நிலைப் பருவம் • மேல்நிலைப் பள்ளி (Grades 11 – 12)',
    title: 'மேல்நிலைப் பருவம் — தர்ம யோகம் & பள்ளி இறுதி',
    subtitle: 'வயது 16 – 17 • 6 நூல்கள் • பகவத் கீதை யோகம் & தைத்திரீய உபநிடதம்',
    overview: 'பள்ளிப் படிப்பின் இறுதி கட்டத்தில் மாணவர்களுக்கு விவேகமும் தர்மயோகமும் ஊட்டப்படுகின்றன. பகவத் கீதையின் கர்ம யோகம், பக்தி யோகம், ஞான யோகம் மற்றும் தைத்திரீய உபநிடத சீக்ஷாவல்லி (சத்யம் வத, தர்மம் சர) ஆகிய உயர்ந்த அறக்கட்டளைகள் பயிற்றுவிக்கப்படுகின்றன. பள்ளிப் பட்டயச் சான்றிதழுடன் உயர்கல்விக்கான தார்மீகத் தயாரிப்பு நிறைவடைகிறது.',
    books: [
      { name: '1. நன்னெறி (Nanneri)', desc: 'வேதாந்த நன்னெறி, சத்துவ குணம், ஆத்ம ஞானம்', meta: '7 அத்தியாயங்கள்' },
      { name: '2. நல்லறம் (Nallaram)', desc: 'உலகளாவிய சகோதரத்துவம், சுயநலமின்மை', meta: '7 அத்தியாயங்கள்' },
      { name: '3. நற்பண்பு (Narpanbu)', desc: 'உபநிடத ஒழுக்கம்: சத்யம் வத, தர்மம் சர', meta: '7 அத்தியாயங்கள்' },
      { name: '4. நற்துணை (Narthunai)', desc: 'பகவத் கீதை சரணாகதி & திருவருட்பா', meta: '7 அத்தியாயங்கள்' },
      { name: '5. நற்சொல் (Narchol)', desc: 'மெய்யுரை, பிரம்ம வாக்கியங்கள், தூய மொழி', meta: '7 அத்தியாயங்கள்' },
      { name: '6. நற்செய்கை (Narcheyal)', desc: 'யோக சாதனா, தியானம், நிஷ்காம கர்மம்', meta: '7 அத்தியாயங்கள்' }
    ],
    grades: [
      { title: 'தரம் 11', sub: '6 நூல்கள் (42 அத்.)', url: 'tharam-11.html' },
      { title: 'தரம் 12', sub: '6 நூல்கள் (பள்ளி இறுதி)', url: 'tharam-12.html' }
    ],
    flagshipUrl: 'tharam-11.html',
    flagshipLabel: 'தரம் 11 வகுப்பறைக்குச் செல்க ➔'
  },
  collegiate: {
    badge: '5. உயர்கல்வி வித்யாபீடம் • பட்டப் படிப்புகள் & ஆய்வு',
    title: 'உயர்கல்வி வித்யாபீடம் — வேத-நவீன அறிவியல் சங்கமம்',
    subtitle: 'வயது 18+ • அனைத்து 7 நூல்கள் • 49 அத்தியாயங்கள் • குவாண்டம் இயற்பியல் & வேதாந்தம்',
    overview: 'உயர்கல்வி வித்யாபீடத்தில் அனைத்து 7 ஆசிரம நூல்களும் முழுமையாக ஆராயப்படுகின்றன (நற்சிந்தனை உட்பட). வேதாந்த-குவாண்டம் இயற்பியல் சங்கமம், பிரபஞ்சப் பெருவெடிப்பு, உணர்வு நிலை (Consciousness), காஞ்சி மகா பெரியவா அருளுரைகள் மற்றும் மெய்ப்பொருள் ஆய்வு ஆகியவை உயர்மட்டப் பாடங்களாகத் திகழ்கின்றன.',
    books: [
      { name: '1. நன்னெறி (Nanneri)', desc: 'பிரம்மசூத்திரம், ஆதிசங்கரர் வேதாந்த நன்னெறி', meta: 'உயர்கல்விப் பாடநூல்' },
      { name: '2. நல்லறம் (Nallaram)', desc: 'தர்ம சாஸ்திர ஒப்பீடு, உலக நெறிமுறைகள்', meta: 'உயர்கல்விப் பாடநூல்' },
      { name: '3. நற்பண்பு (Narpanbu)', desc: 'மெய்ப்பொருள் உணர்தல் & மெய்யியல் நெறி', meta: 'உயர்கல்விப் பாடநூல்' },
      { name: '4. நற்துணை (Narthunai)', desc: 'உபநிடத மகா வாக்கியங்கள் & அத்வைத சாரம்', meta: 'உயர்கல்விப் பாடநூல்' },
      { name: '5. நற்சிந்தனை (Narchinthanai)', desc: 'குவாண்டம் மெக்கானிக்ஸ், நனவு நிலை & பிரபஞ்ச இயல்', meta: 'உயர்கல்விப் பாடநூல்' },
      { name: '6. நற்சொல் (Narchol)', desc: 'வேத மந்திர விஞ்ஞாநம் & ஒலி அதிர்வுகள்', meta: 'உயர்கல்விப் பாடநூல்' },
      { name: '7. நற்செய்கை (Narcheyal)', desc: 'ராஜ யோகம், குண்டலினி சாதனா & பரிபூரண நிஷ்டை', meta: 'உயர்கல்விப் பாடநூல்' }
    ],
    grades: [
      { title: 'B.A. / B.Sc.', sub: 'இளங்கலை (3 ஆண்டுகள்)', url: 'higher-studies.html#tierUG' },
      { title: 'M.A. / M.Sc.', sub: 'முதுகலை (2 ஆண்டுகள்)', url: 'higher-studies.html#tierPG' },
      { title: 'Ph.D. ஆய்வு', sub: 'முனைவர் பட்ட ஆய்வு', url: 'higher-studies.html#tierPhD' }
    ],
    flagshipUrl: 'higher-studies.html',
    flagshipLabel: 'உயர்கல்வி வித்யாபீடம் காண்க ➔'
  }
};

const ASHRAM_VISUAL_DATA = {
  tapovanam: {
    badge: 'ஆசிரமக் களம் • தபோவனம்',
    title: 'குருகுல ஆலமர வித்யாபீடம்',
    subtitle: 'இயற்கை மடியில் மரத்தடி கல்வி • அமைதியான தபோவனச் சூழல்',
    overview: 'பழங்கால குருகுலங்கள் அடர்ந்த காடுகளிலும், ஆலமரத்தடி நிழலிலும் இயங்கின. அங்கு மாணவர்கள் இயற்கை சூழலில், வணிகப் பகட்டுகளின்றி குருவின் அருளுடன் கல்வி கற்றனர். அதே விழுமியங்களை நவீன இணையத் தளத்தில் பிரதிபலிக்கும் வகையில் குரு குல தேசம் வடிவமைக்கப்பட்டுள்ளது.',
    highlights: [
      'மழை, காற்று, மரங்களின் ஓசை இணைந்த அமைதியான கற்றல் களம்',
      'அலைபேசி அல்லது மடிக்கணினியில் அமர்ந்து கற்கும் ஆசிரம வித்யாபீடம்',
      'வணிக விளம்பரங்களோ இடையூறுகளோ அற்ற தூய கல்விப் பெட்டகம்'
    ],
    actionUrl: 'school.html',
    actionLabel: 'பள்ளிப் போர்டல் காண ➔'
  },
  tradition: {
    badge: 'சாத்திரப் பெட்டகம் • குரு சீடர் மரபு',
    title: 'குரு சீடர் பாரம்பரியமும் 7 பாடநூல்களும்',
    subtitle: 'நன்னெறி முதல் நற்செய்கை வரை • 49 அத்தியாய முழுமைப் பயில்வு',
    overview: 'குரு சீடர் பாரம்பரியம் என்பது வெறும் புத்தகப் படிப்பல்ல; அது குருவின் நெறிமுறைகளைத் தன் வாழ்க்கையில் உணர்ந்து வாழ்வது. நன்னெறி, நல்லறம், நற்பண்பு, நற்துணை, நற்சிந்தனை, நற்சொல், நற்செய்கை என்ற 7 நூல்களும் மாணவனை ஒரு முழு மனிதனாக உருவாக்கும் 3 Ds நெறிகளை ஊட்டுகின்றன.',
    highlights: [
      'மழலை முதல் உயர்கல்வி வரை படிப்படியாக விரிவடையும் நூல்கள்',
      'அறம், பக்தி, விஞ்ஞானம், தொண்டு இணைந்த ஒருங்கிணைந்த பாடத்திட்டம்',
      'திருமுறைகள், திருக்குறள், கீதை, வள்ளலார் நெறிகளின் கலவை'
    ],
    actionUrl: 'books.html',
    actionLabel: '7 நூல்கள் அரங்கம் செல்ல ➔'
  }
};

const ASHRAM_PILLAR_DATA = {
  school: {
    badge: 'பள்ளி அரங்கம் • வித்யா குடீரம்',
    title: 'வித்யா குடீரம் இணையப் பள்ளி அரங்கம்',
    subtitle: '12 வாரக் கால அட்டவணை • வினாடி-வினா • சாதனா மதிப்பெண்கள்',
    overview: 'ஒவ்வொரு வகுப்பிற்கும் பிரத்யேக 12 வாரக் கால அட்டவணை, வாராந்திர அத்தியாய வாசிப்பு, சுயமதிப்பீட்டு வினாடி-வினா மற்றும் சாதனா புள்ளிகளுடன் கூடிய முழுமையான வகுப்பறை அனுபவம். கூகிள் கிளாஸ்ரூமை விட எளிமையான, கவனச் சிதறலற்ற ஆன்மீகப் பள்ளி அமைப்பு.',
    highlights: [
      'வாராந்திரப் பாடத் திட்டம் (12 Weeks Curriculum Roadmap)',
      'அத்தியாய முடிவில் சுயமதிப்பீட்டு வினாடி-வினா (Quizzes)',
      'பாடக் குறிப்புகள் சேமிப்பு மற்றும் சாதனா முன்னேற்ற கண்காணிப்பு'
    ],
    actionUrl: 'school.html',
    actionLabel: 'வகுப்பறைக்குச் செல்க ➔'
  },
  books: {
    badge: 'பாடநூல்கள் பெட்டகம்',
    title: '7 ஆசிரமப் பாடநூல்கள் அலமாரி',
    subtitle: 'நன்னெறி, நல்லறம், நற்பண்பு, நற்துணை, நற்சிந்தனை, நற்சொல், நற்செய்கை',
    overview: 'அறநெறி, ஜீவகாருண்யம், உண்மை பேசுதல், இறை பக்தி, அறிவியல் சிந்தனை, இனிய மொழி, சமூக நற்செய்கை என்ற 7 தூண்களின் கீழ் வகுக்கப்பட்ட 7 புனித பாடநூல்கள். அனைத்துப் பள்ளிப் பாடங்களும் இந்த 7 கொள்கலன்களுக்குள்ளேயே வகைப்படுத்தப்பட்டுள்ளன.',
    highlights: [
      'ஒவ்வொரு நூலிலும் 7 அத்தியாயங்கள் (மொத்தம் 49 அத்தியாயங்கள்)',
      'பருவ வாரியாக எளிமைப்படுத்தப்பட்ட நூல்களின் எண்ணிக்கை (1, 2, 5, 6, 7)',
      'முழுமையான உரை, விளக்கம், மேற்கோள்கள் மற்றும் தியானப் பயிற்சி'
    ],
    actionUrl: 'books.html',
    actionLabel: 'நூலகம் காண்க ➔'
  },
  sadhana: {
    badge: 'வாழ்வியல் தர்மம் • சாதனா',
    title: '3 Ds தர்ம வாழ்வியல் சாதனா நெறி',
    subtitle: 'கடமை (Duty) • கட்டுப்பாடு (Discipline) • கண்ணியம் (Dignity)',
    overview: 'படித்த கல்வியை அன்றாட வாழ்வில் கடைப்பிடிப்பதே சாதனாவாகும். இல்லற தர்மம், பெற்றோர் வழிபாடு, பஞ்ச மகா யாகங்கள், அமைதியான சிந்தனை, நேர்மையான உழைப்பு ஆகியவற்றைக் கற்பிக்கும் வாழ்வியல் நெறிமுறைகள்.',
    highlights: [
      'கடமை (Duty): பெற்றோர், ஆசிரியர், சமுதாயத்திற்கான கடமைகளை உணர்தல்',
      'கட்டுப்பாடு (Discipline): நேரம் தவறாமை, உள்ளொழுக்கம், புலனடக்கம்',
      'கண்ணியம் (Dignity): பிற உயிர்களிடத்தில் அன்பு, நாவடக்கம், நேர்மை'
    ],
    actionUrl: 'grihastha.html',
    actionLabel: 'வாழ்வியல் நெறி காண்க ➔'
  }
};

let ashramLastFocusedElement = null;

function ensureAshramDrawerDOMElements() {
  if (!document.getElementById('ashramDrawerBackdrop')) {
    const backdrop = document.createElement('div');
    backdrop.id = 'ashramDrawerBackdrop';
    backdrop.className = 'ashram-drawer-backdrop';
    backdrop.setAttribute('aria-hidden', 'true');
    backdrop.addEventListener('click', closeAshramDrawer);
    document.body.appendChild(backdrop);
  }

  if (!document.getElementById('ashramDrawerShell')) {
    const shell = document.createElement('div');
    shell.id = 'ashramDrawerShell';
    shell.className = 'ashram-drawer-shell';
    shell.setAttribute('role', 'dialog');
    shell.setAttribute('aria-modal', 'true');
    shell.setAttribute('aria-label', 'ஆசிரம விவரப் பேழை');
    document.body.appendChild(shell);
  }
}

function openAshramDrawer(config) {
  ensureAshramDrawerDOMElements();
  ashramLastFocusedElement = document.activeElement;

  const shell = document.getElementById('ashramDrawerShell');
  const backdrop = document.getElementById('ashramDrawerBackdrop');
  if (!shell || !backdrop) return;

  const badgeHtml = config.badge ? `<span class="ashram-drawer-badge">${config.badge}</span>` : '';
  const subtitleHtml = config.subtitle ? `<div class="ashram-drawer-subtitle">${config.subtitle}</div>` : '';
  
  let footerHtml = '';
  if (config.primaryAction) {
    footerHtml += `<a href="${config.primaryAction.url}" class="ashram-drawer-btn primary">${config.primaryAction.label}</a>`;
  }
  footerHtml += `<button type="button" class="ashram-drawer-btn secondary" onclick="closeAshramDrawer()">மூடுக (Close)</button>`;

  shell.innerHTML = `
    <div class="ashram-drawer-header">
      <div class="ashram-drawer-header-content">
        ${badgeHtml}
        <h2 class="ashram-drawer-title">${config.title || 'விவரங்கள்'}</h2>
        ${subtitleHtml}
      </div>
      <button type="button" class="ashram-drawer-close-btn" onclick="closeAshramDrawer()" aria-label="மூடுக">✕</button>
    </div>
    <div class="ashram-drawer-body">
      ${config.bodyHtml || ''}
    </div>
    <div class="ashram-drawer-footer">
      ${footerHtml}
    </div>
  `;

  document.body.classList.add('drawer-open');
  backdrop.classList.add('active');
  shell.classList.add('active');

  const closeBtn = shell.querySelector('.ashram-drawer-close-btn');
  if (closeBtn) closeBtn.focus();
}

function closeAshramDrawer() {
  const shell = document.getElementById('ashramDrawerShell');
  const backdrop = document.getElementById('ashramDrawerBackdrop');

  if (shell) shell.classList.remove('active');
  if (backdrop) backdrop.classList.remove('active');
  document.body.classList.remove('drawer-open');

  if (ashramLastFocusedElement && typeof ashramLastFocusedElement.focus === 'function') {
    ashramLastFocusedElement.focus();
  }
}

function openStageDrawer(stageKey) {
  const data = ASHRAM_STAGE_DATA[stageKey];
  if (!data) return;

  let booksHtml = '';
  if (data.books && data.books.length) {
    booksHtml = `
      <div class="ashram-drawer-card">
        <h4 class="ashram-drawer-card-title">📖 இப்பருவத்தின் பாடநூல்கள் (${data.books.length} Books)</h4>
        <div class="ashram-drawer-books-list">
          ${data.books.map(b => `
            <div class="ashram-drawer-book-row">
              <div>
                <span class="ashram-drawer-book-name">${b.name}</span>
                <p style="font-size:0.82rem; color:#94a3b8; margin:3px 0 0 0;">${b.desc}</p>
              </div>
              <span class="ashram-drawer-book-meta">${b.meta}</span>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  let gradesHtml = '';
  if (data.grades && data.grades.length) {
    gradesHtml = `
      <div class="ashram-drawer-card">
        <h4 class="ashram-drawer-card-title">🎓 வகுப்புத் தேர்வுகள் (Direct Launch)</h4>
        <div class="ashram-drawer-grades-grid">
          ${data.grades.map(g => `
            <a href="${g.url}" class="ashram-drawer-grade-link">
              <span class="ashram-drawer-grade-name">${g.title}</span>
              <span class="ashram-drawer-grade-sub">${g.sub}</span>
            </a>
          `).join('')}
        </div>
      </div>
    `;
  }

  const bodyHtml = `
    <div class="ashram-drawer-card">
      <h4 class="ashram-drawer-card-title">🌿 பருவத்தின் சிறப்பம்சம் &amp; நோக்கம்</h4>
      <p class="ashram-drawer-text">${data.overview}</p>
    </div>
    ${booksHtml}
    ${gradesHtml}
  `;

  openAshramDrawer({
    title: data.title,
    badge: data.badge,
    subtitle: data.subtitle,
    bodyHtml: bodyHtml,
    primaryAction: {
      url: data.flagshipUrl,
      label: data.flagshipLabel
    }
  });
}

function openVisualDrawer(visualKey) {
  const data = ASHRAM_VISUAL_DATA[visualKey];
  if (!data) return;

  const highlightsHtml = data.highlights ? `
    <div class="ashram-drawer-card">
      <h4 class="ashram-drawer-card-title">✨ முக்கியத் தூண்கள்</h4>
      <ul style="padding-left:18px; margin:0; color:#cbd5e1; font-size:0.9rem; line-height:1.7;">
        ${data.highlights.map(h => `<li>${h}</li>`).join('')}
      </ul>
    </div>
  ` : '';

  const bodyHtml = `
    <div class="ashram-drawer-card">
      <h4 class="ashram-drawer-card-title">🏛️ பின்னணி &amp; விழுமியங்கள்</h4>
      <p class="ashram-drawer-text">${data.overview}</p>
    </div>
    ${highlightsHtml}
  `;

  openAshramDrawer({
    title: data.title,
    badge: data.badge,
    subtitle: data.subtitle,
    bodyHtml: bodyHtml,
    primaryAction: {
      url: data.actionUrl,
      label: data.actionLabel
    }
  });
}

function openPillarDrawer(pillarKey) {
  const data = ASHRAM_PILLAR_DATA[pillarKey];
  if (!data) return;

  const highlightsHtml = data.highlights ? `
    <div class="ashram-drawer-card">
      <h4 class="ashram-drawer-card-title">✨ சிறப்பம்சங்கள்</h4>
      <ul style="padding-left:18px; margin:0; color:#cbd5e1; font-size:0.9rem; line-height:1.7;">
        ${data.highlights.map(h => `<li>${h}</li>`).join('')}
      </ul>
    </div>
  ` : '';

  const bodyHtml = `
    <div class="ashram-drawer-card">
      <h4 class="ashram-drawer-card-title">🌿 தத்துவ வழிகாட்டல்</h4>
      <p class="ashram-drawer-text">${data.overview}</p>
    </div>
    ${highlightsHtml}
  `;

  openAshramDrawer({
    title: data.title,
    badge: data.badge,
    subtitle: data.subtitle,
    bodyHtml: bodyHtml,
    primaryAction: {
      url: data.actionUrl,
      label: data.actionLabel
    }
  });
}

// Global escape key handler for drawer
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') {
    const shell = document.getElementById('ashramDrawerShell');
    if (shell && shell.classList.contains('active')) {
      closeAshramDrawer();
    }
  }
});

// Expose globals
window.openAshramDrawer = openAshramDrawer;
window.closeAshramDrawer = closeAshramDrawer;
window.openStageDrawer = openStageDrawer;
window.openVisualDrawer = openVisualDrawer;
window.openPillarDrawer = openPillarDrawer;


/* ==========================================================================
   @GURU-KULA-DESAM DISCOGRAPHY AUTO-PLAYER ENGINE (50% DEFAULT VOLUME)
   Automatically plays the @guru-kula-desam discography across the website
   at 50% volume with cross-page session continuity and gesture fallback.
   ========================================================================== */

const GKD_DISCO_DEFAULT_VOLUME = 50;
const GKD_DISCO_FALLBACK_TRACKS = [
  { id: 'SWAjAbur-TQ', title: 'திருக்குறள்: அதிகாரம் 1 - கடவுள் வாழ்த்து | Kadavul Vazhthu', category: 'thirukkural' },
  { id: 'f1jxgAbXcdE', title: 'திருக்குறள்: அதிகாரம் 2 - வான் சிறப்பு | Vaan Sirappu', category: 'thirukkural' },
  { id: 'G6NSHWKhQcY', title: 'திருக்குறள்: அதிகாரம் 16 - பொறையுடைமை | Porai Udaimai', category: 'thirukkural' },
  { id: 'MXK8vB3_fBE', title: 'திருக்குறள்: அதிகாரம் 25 - அருளுடைமை | Aruludaimai', category: 'thirukkural' },
  { id: 'AD6LgqNksFQ', title: 'திருக்குறள்: அதிகாரம் 30 - வாய்மை | Vaaymai', category: 'thirukkural' }
];

let gkdDiscoPlaylist = [];
let gkdDiscoCurrentIndex = 0;
let gkdDiscoYtPlayer = null;
let gkdDiscoPlayerReady = false;
let gkdDiscoIsPlaying = false;
let gkdDiscoWasPlayingBeforeModal = false;
let gkdDiscoUserPaused = false;
let gkdDiscoVolume = GKD_DISCO_DEFAULT_VOLUME;
let gkdDiscoMuted = false;
let gkdDiscoProgressTimer = null;
let gkdDiscoUnlockBound = false;

function buildGurukulaDiscographyPlaylist() {
  if (gkdDiscoPlaylist.length > 0) return gkdDiscoPlaylist;

  const catalog = window.GURUKULA_CATALOG;
  if (!catalog || typeof catalog !== 'object') {
    return [];
  }

  const seenIds = new Set();
  const discographyItems = [];
  const otherItems = [];

  // Preferred category order for spiritual ambiance
  const categories = ['shiva', 'thirukkural', 'murugan', 'vinayagar', 'amman', 'vishnu_krishna', 'vallalar_cultural'];
  const allCats = categories.concat(Object.keys(catalog).filter(k => !categories.includes(k)));

  allCats.forEach(cat => {
    const items = catalog[cat];
    if (!Array.isArray(items)) return;
    items.forEach(item => {
      if (!item || !item.id || seenIds.has(item.id)) return;
      seenIds.add(item.id);
      const track = {
        id: item.id,
        title: item.title || 'குரு குல தேசம் இசை (@guru-kula-desam)',
        category: item.category || cat,
        type: item.type || 'audio'
      };
      if (Array.isArray(item.playlists) && item.playlists.includes('Discography')) {
        discographyItems.push(track);
      } else {
        otherItems.push(track);
      }
    });
  });

  gkdDiscoPlaylist = discographyItems.length > 0 ? discographyItems : otherItems;
  return gkdDiscoPlaylist;
}

function ensureCatalogLoadedForDiscography(callback) {
  if (window.GURUKULA_CATALOG && Object.keys(window.GURUKULA_CATALOG).length > 0) {
    callback();
    return;
  }
  const existingScript = document.querySelector('script[src*="catalog.js"]');
  if (existingScript) {
    existingScript.addEventListener('load', () => callback(), { once: true });
    setTimeout(() => callback(), 1200);
    return;
  }
  const script = document.createElement('script');
  script.src = 'assets/data/catalog.js';
  script.async = true;
  script.onload = () => callback();
  script.onerror = () => callback();
  document.head.appendChild(script);
}

function loadGurukulaDiscographyState() {
  try {
    const savedIdx = sessionStorage.getItem('gkd_disco_index');
    if (savedIdx !== null) {
      const parsed = parseInt(savedIdx, 10);
      if (!isNaN(parsed) && parsed >= 0) {
        gkdDiscoCurrentIndex = parsed;
      }
    } else if (gkdDiscoPlaylist.length > 0) {
      gkdDiscoCurrentIndex = 0;
    }

    // Default volume is strictly 50% unless adjusted in current session
    const savedVol = sessionStorage.getItem('gkd_disco_volume');
    if (savedVol !== null) {
      const v = parseInt(savedVol, 10);
      gkdDiscoVolume = (!isNaN(v) && v >= 0 && v <= 100) ? v : GKD_DISCO_DEFAULT_VOLUME;
    } else {
      gkdDiscoVolume = GKD_DISCO_DEFAULT_VOLUME;
      sessionStorage.setItem('gkd_disco_volume', String(GKD_DISCO_DEFAULT_VOLUME));
    }

    const savedPaused = sessionStorage.getItem('gkd_disco_user_paused');
    gkdDiscoUserPaused = (savedPaused === 'true');
  } catch (e) {
    gkdDiscoVolume = GKD_DISCO_DEFAULT_VOLUME;
  }
}

function saveGurukulaDiscographyState() {
  try {
    sessionStorage.setItem('gkd_disco_index', String(gkdDiscoCurrentIndex));
    sessionStorage.setItem('gkd_disco_volume', String(gkdDiscoVolume));
    sessionStorage.setItem('gkd_disco_user_paused', gkdDiscoUserPaused ? 'true' : 'false');
    if (gkdDiscoYtPlayer && gkdDiscoPlayerReady && typeof gkdDiscoYtPlayer.getCurrentTime === 'function') {
      const t = Math.floor(gkdDiscoYtPlayer.getCurrentTime() || 0);
      const curTrack = getCurrentDiscographyTrack();
      if (curTrack && t > 0) {
        sessionStorage.setItem('gkd_disco_video_id', curTrack.id);
        sessionStorage.setItem('gkd_disco_time', String(t));
      }
    }
  } catch (e) {}
}

function getCurrentDiscographyTrack() {
  if (!gkdDiscoPlaylist || gkdDiscoPlaylist.length === 0) {
    gkdDiscoPlaylist = GKD_DISCO_FALLBACK_TRACKS.slice();
  }
  if (gkdDiscoCurrentIndex < 0 || gkdDiscoCurrentIndex >= gkdDiscoPlaylist.length) {
    gkdDiscoCurrentIndex = 0;
  }
  return gkdDiscoPlaylist[gkdDiscoCurrentIndex];
}

function updateGurukulaDiscographyUI() {
  const track = getCurrentDiscographyTrack();
  const titleEl = document.getElementById('gkdDiscoTitle');
  const playBtn = document.getElementById('gkdDiscoPlayBtn');
  const playIcon = document.getElementById('gkdDiscoPlayIcon');
  const eqEl = document.getElementById('gkdDiscoEq');
  const volSlider = document.getElementById('gkdDiscoVolSlider');
  const volLabel = document.getElementById('gkdDiscoVolLabel');
  const volIcon = document.getElementById('gkdDiscoVolIcon');

  if (titleEl && track) {
    const cleanTitle = (track.title || '').replace(/\s*\[(Film|Audio|Remix)\]\s*$/i, '');
    titleEl.textContent = cleanTitle;
    titleEl.title = `${cleanTitle} — @guru-kula-desam (${gkdDiscoCurrentIndex + 1}/${gkdDiscoPlaylist.length})`;
  }

  if (playIcon) {
    playIcon.textContent = gkdDiscoIsPlaying ? '⏸️' : '▶️';
  }
  if (playBtn) {
    playBtn.classList.toggle('active', gkdDiscoIsPlaying);
  }
  if (eqEl) {
    eqEl.classList.toggle('playing', gkdDiscoIsPlaying);
  }
  if (volSlider && document.activeElement !== volSlider) {
    volSlider.value = String(gkdDiscoMuted ? 0 : gkdDiscoVolume);
  }
  if (volLabel) {
    volLabel.textContent = (gkdDiscoMuted ? 0 : gkdDiscoVolume) + '%';
  }
  if (volIcon) {
    if (gkdDiscoMuted || gkdDiscoVolume === 0) {
      volIcon.textContent = '🔇';
    } else if (gkdDiscoVolume <= 55) {
      volIcon.textContent = '🔉';
    } else {
      volIcon.textContent = '🔊';
    }
  }
}

function bindDiscographyAutoplayUnlock() {
  if (gkdDiscoUnlockBound) return;
  gkdDiscoUnlockBound = true;

  const unlockHandler = (e) => {
    if (gkdDiscoUserPaused) return;
    // Ignore clicks on the play/pause button itself so we don't double-toggle
    if (e && e.target && e.target.closest && e.target.closest('#gkdDiscoPlayBtn')) return;
    const modal = document.getElementById('playerModal');
    if (modal && modal.classList.contains('active')) return;

    if (gkdDiscoYtPlayer && gkdDiscoPlayerReady) {
      try {
        gkdDiscoYtPlayer.unMute();
        gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
        const state = typeof gkdDiscoYtPlayer.getPlayerState === 'function' ? gkdDiscoYtPlayer.getPlayerState() : -1;
        if (state !== 1 && state !== 3) {
          gkdDiscoYtPlayer.playVideo();
        }
      } catch (err) {}
    }
  };

  ['click', 'touchstart', 'keydown', 'pointerdown'].forEach(evt => {
    document.addEventListener(evt, unlockHandler, { passive: true, capture: true });
  });
}

function initGurukulaDiscographyPlayer() {
  if (typeof document === 'undefined' || !document.body) return;
  if (document.getElementById('gkdDiscoYtHost')) return;

  // Create offscreen host for YouTube IFrame Player API
  const hostWrap = document.createElement('div');
  hostWrap.id = 'gkdDiscoYtHost';
  hostWrap.style.cssText = 'position:fixed;bottom:0;left:0;width:1px;height:1px;opacity:0.01;pointer-events:none;overflow:hidden;z-index:-1;';
  hostWrap.setAttribute('aria-hidden', 'true');
  const playerDiv = document.createElement('div');
  playerDiv.id = 'gkdDiscoYtIframe';
  hostWrap.appendChild(playerDiv);
  document.body.appendChild(hostWrap);

  ensureCatalogLoadedForDiscography(() => {
    buildGurukulaDiscographyPlaylist();
    loadGurukulaDiscographyState();
    updateGurukulaDiscographyUI();
    bindDiscographyAutoplayUnlock();
    loadYouTubeIframeApiForDiscography();
  });

  window.addEventListener('beforeunload', saveGurukulaDiscographyState);
}

function loadYouTubeIframeApiForDiscography() {
  if (window.YT && window.YT.Player) {
    createGurukulaDiscographyYtPlayer();
    return;
  }

  const prevReady = window.onYouTubeIframeAPIReady;
  window.onYouTubeIframeAPIReady = function () {
    if (typeof prevReady === 'function') {
      try { prevReady(); } catch (e) {}
    }
    createGurukulaDiscographyYtPlayer();
  };

  if (!document.querySelector('script[src*="youtube.com/iframe_api"]')) {
    const tag = document.createElement('script');
    tag.src = 'https://www.youtube.com/iframe_api';
    tag.async = true;
    document.head.appendChild(tag);
  }
}

function createGurukulaDiscographyYtPlayer() {
  if (gkdDiscoYtPlayer || !window.YT || !window.YT.Player) return;

  const track = getCurrentDiscographyTrack();
  if (!track) return;

  let startSeconds = 0;
  try {
    const savedVid = sessionStorage.getItem('gkd_disco_video_id');
    const savedTime = parseInt(sessionStorage.getItem('gkd_disco_time') || '0', 10);
    if (savedVid === track.id && !isNaN(savedTime) && savedTime > 2) {
      startSeconds = savedTime;
    }
  } catch (e) {}

  gkdDiscoYtPlayer = new window.YT.Player('gkdDiscoYtIframe', {
    height: '1',
    width: '1',
    videoId: track.id,
    playerVars: {
      autoplay: gkdDiscoUserPaused ? 0 : 1,
      controls: 0,
      disablekb: 1,
      enablejsapi: 1,
      fs: 0,
      iv_load_policy: 3,
      modestbranding: 1,
      playsinline: 1,
      rel: 0,
      start: startSeconds,
      origin: window.location.origin
    },
    events: {
      onReady: onGurukulaDiscographyPlayerReady,
      onStateChange: onGurukulaDiscographyPlayerStateChange,
      onError: onGurukulaDiscographyPlayerError
    }
  });
}

function onGurukulaDiscographyPlayerReady(event) {
  gkdDiscoPlayerReady = true;
  try {
    // Enforce 50% default volume (or session volume)
    event.target.unMute();
    event.target.setVolume(gkdDiscoVolume);
    updateGurukulaDiscographyUI();

    const modal = document.getElementById('playerModal');
    const isModalOpen = modal && modal.classList.contains('active');

    if (!gkdDiscoUserPaused && !isModalOpen && userPrefs.autoplay !== false) {
      event.target.playVideo();
      // Verify playback started; if browser blocked unmuted autoplay, keep ready for first gesture
      setTimeout(() => {
        if (!gkdDiscoYtPlayer || gkdDiscoUserPaused) return;
        try {
          const st = gkdDiscoYtPlayer.getPlayerState();
          if (st === 1) {
            gkdDiscoYtPlayer.unMute();
            gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
            gkdDiscoIsPlaying = true;
            updateGurukulaDiscographyUI();
          }
        } catch (e) {}
      }, 900);
    }
  } catch (err) {
    console.warn('Discography player ready warning:', err);
  }

  if (gkdDiscoProgressTimer) clearInterval(gkdDiscoProgressTimer);
  gkdDiscoProgressTimer = setInterval(() => {
    if (gkdDiscoIsPlaying) {
      saveGurukulaDiscographyState();
    }
  }, 4000);
}

function onGurukulaDiscographyPlayerStateChange(event) {
  if (!window.YT) return;
  const state = event.data;

  if (state === window.YT.PlayerState.PLAYING) {
    gkdDiscoIsPlaying = true;
    try {
      if (!gkdDiscoMuted) {
        event.target.unMute();
        event.target.setVolume(gkdDiscoVolume);
      }
    } catch (e) {}
    updateGurukulaDiscographyUI();
    saveGurukulaDiscographyState();
  } else if (state === window.YT.PlayerState.PAUSED) {
    gkdDiscoIsPlaying = false;
    updateGurukulaDiscographyUI();
  } else if (state === window.YT.PlayerState.ENDED) {
    gkdDiscoIsPlaying = false;
    nextGurukulaDiscographyTrack(true);
  }
}

function onGurukulaDiscographyPlayerError() {
  // Automatically skip unembeddable or unavailable videos to keep discography continuous
  setTimeout(() => {
    nextGurukulaDiscographyTrack(true);
  }, 600);
}

function playGurukulaDiscographyTrackAtIndex(index, autoStart = true) {
  if (!gkdDiscoPlaylist || gkdDiscoPlaylist.length === 0) {
    buildGurukulaDiscographyPlaylist();
  }
  const len = gkdDiscoPlaylist.length;
  if (len === 0) return;

  gkdDiscoCurrentIndex = ((index % len) + len) % len;
  const track = gkdDiscoPlaylist[gkdDiscoCurrentIndex];
  if (!track) return;

  try {
    sessionStorage.setItem('gkd_disco_index', String(gkdDiscoCurrentIndex));
    sessionStorage.setItem('gkd_disco_video_id', track.id);
    sessionStorage.setItem('gkd_disco_time', '0');
  } catch (e) {}

  updateGurukulaDiscographyUI();

  if (gkdDiscoYtPlayer && gkdDiscoPlayerReady) {
    try {
      gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
      if (autoStart) {
        gkdDiscoUserPaused = false;
        sessionStorage.setItem('gkd_disco_user_paused', 'false');
        gkdDiscoYtPlayer.loadVideoById({ videoId: track.id, startSeconds: 0 });
        gkdDiscoYtPlayer.unMute();
        gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
      } else {
        gkdDiscoYtPlayer.cueVideoById({ videoId: track.id, startSeconds: 0 });
      }
    } catch (e) {}
  }
}

function toggleGurukulaDiscography() {
  if (!gkdDiscoYtPlayer || !gkdDiscoPlayerReady) {
    gkdDiscoUserPaused = false;
    loadYouTubeIframeApiForDiscography();
    return;
  }

  try {
    const state = gkdDiscoYtPlayer.getPlayerState();
    if (state === 1 || gkdDiscoIsPlaying) {
      gkdDiscoUserPaused = true;
      gkdDiscoIsPlaying = false;
      gkdDiscoYtPlayer.pauseVideo();
      saveGurukulaDiscographyState();
      updateGurukulaDiscographyUI();
      showToast('⏸️ <strong>@guru-kula-desam இசை:</strong> தற்காலிகமாக நிறுத்தப்பட்டது (Paused)', 2200);
    } else {
      gkdDiscoUserPaused = false;
      gkdDiscoMuted = false;
      gkdDiscoYtPlayer.unMute();
      gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
      gkdDiscoYtPlayer.playVideo();
      gkdDiscoIsPlaying = true;
      saveGurukulaDiscographyState();
      updateGurukulaDiscographyUI();
      const track = getCurrentDiscographyTrack();
      showToast(`🎵 <strong>@guru-kula-desam (${gkdDiscoVolume}% ஒலி):</strong> ${track ? track.title : 'இசை இயங்குகிறது'}`, 2800);
    }
  } catch (e) {}
}

function nextGurukulaDiscographyTrack(fromAutoAdvance = false) {
  playGurukulaDiscographyTrackAtIndex(gkdDiscoCurrentIndex + 1, true);
  if (!fromAutoAdvance) {
    const track = getCurrentDiscographyTrack();
    if (track) {
      showToast(`⏭ <strong>அடுத்த பாடல் (${gkdDiscoVolume}%):</strong> ${track.title}`, 2400);
    }
  }
}

function prevGurukulaDiscographyTrack() {
  playGurukulaDiscographyTrackAtIndex(gkdDiscoCurrentIndex - 1, true);
  const track = getCurrentDiscographyTrack();
  if (track) {
    showToast(`⏮ <strong>முந்தைய பாடல் (${gkdDiscoVolume}%):</strong> ${track.title}`, 2400);
  }
}

function setGurukulaDiscographyVolume(val) {
  const num = Math.max(0, Math.min(100, parseInt(val, 10) || 0));
  gkdDiscoVolume = num;
  gkdDiscoMuted = (num === 0);
  try {
    sessionStorage.setItem('gkd_disco_volume', String(gkdDiscoVolume));
  } catch (e) {}

  if (gkdDiscoYtPlayer && gkdDiscoPlayerReady) {
    try {
      if (gkdDiscoMuted) {
        gkdDiscoYtPlayer.mute();
      } else {
        gkdDiscoYtPlayer.unMute();
        gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
      }
    } catch (e) {}
  }
  updateGurukulaDiscographyUI();
}

function toggleGurukulaDiscographyMute() {
  gkdDiscoMuted = !gkdDiscoMuted;
  if (gkdDiscoYtPlayer && gkdDiscoPlayerReady) {
    try {
      if (gkdDiscoMuted) {
        gkdDiscoYtPlayer.mute();
      } else {
        if (gkdDiscoVolume === 0) gkdDiscoVolume = GKD_DISCO_DEFAULT_VOLUME;
        gkdDiscoYtPlayer.unMute();
        gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
      }
    } catch (e) {}
  }
  updateGurukulaDiscographyUI();
}

function openCurrentDiscographyVideo() {
  const track = getCurrentDiscographyTrack();
  if (track && typeof openPlayer === 'function') {
    openPlayer(track.id, track.title);
  }
}

function pauseDiscographyForModal() {
  if (gkdDiscoIsPlaying && gkdDiscoYtPlayer && gkdDiscoPlayerReady) {
    gkdDiscoWasPlayingBeforeModal = true;
    try {
      gkdDiscoYtPlayer.pauseVideo();
    } catch (e) {}
    gkdDiscoIsPlaying = false;
    updateGurukulaDiscographyUI();
  } else {
    gkdDiscoWasPlayingBeforeModal = false;
  }
}

function resumeDiscographyAfterModal() {
  if (gkdDiscoWasPlayingBeforeModal && !gkdDiscoUserPaused && gkdDiscoYtPlayer && gkdDiscoPlayerReady) {
    gkdDiscoWasPlayingBeforeModal = false;
    try {
      gkdDiscoYtPlayer.unMute();
      gkdDiscoYtPlayer.setVolume(gkdDiscoVolume);
      gkdDiscoYtPlayer.playVideo();
      gkdDiscoIsPlaying = true;
      updateGurukulaDiscographyUI();
    } catch (e) {}
  }
}

window.toggleGurukulaDiscography = toggleGurukulaDiscography;
window.nextGurukulaDiscographyTrack = nextGurukulaDiscographyTrack;
window.prevGurukulaDiscographyTrack = prevGurukulaDiscographyTrack;
window.setGurukulaDiscographyVolume = setGurukulaDiscographyVolume;
window.toggleGurukulaDiscographyMute = toggleGurukulaDiscographyMute;
window.openCurrentDiscographyVideo = openCurrentDiscographyVideo;

/* ==========================================================================
   UNIVERSAL SLOW-REVEAL SUB-PAGE & SECTION PAGINATION ENGINE
   Enforces <= 4-5x viewport scroll height across all content & course pages!
   ========================================================================== */
(function() {
  'use strict';

  window.switchGkdModeTab = function(groupKey, paneId, btnEl) {
    document.querySelectorAll(`[data-mode-group="${groupKey}"].gkd-mode-pane`).forEach(p => {
      p.classList.toggle('active', p.id === paneId);
    });
    if (btnEl && btnEl.parentElement) {
      btnEl.parentElement.querySelectorAll('.gkd-mode-tab').forEach(b => {
        b.classList.toggle('active', b === btnEl);
      });
    }
  };

  function extractShortLabel(el, idx) {
    const h = el.querySelector('h2, h3, h1, .section-main-title, .tier-title-group h2');
    if (h) {
      let txt = h.textContent.replace(/\s+/g, ' ').trim();
      txt = txt.split('(')[0].split('—')[0].trim();
      if (txt.length > 26) txt = txt.slice(0, 24) + '…';
      if (txt) return `${idx}. ${txt}`;
    }
    return `பகுதி ${idx}`;
  }

  function paginateTallInnerBlocks(container) {
    if (!container) return;
    const candidates = Array.from(container.querySelectorAll(
      '.degree-tier-section, .sb-phases-container, .pat-framework-container, .prajapati-grid, .manus-grid, .virtues-grid, #virtuesContainer, .sannidhi-grid, #sannidhisGrid, .faq-grid, .festivals-grid, .timeline-container, table tbody'
    ));
    candidates.forEach((box) => {
      if (box.dataset.gkdInnerPaged === '1') return;
      if (box.tagName === 'TBODY') {
        const rows = Array.from(box.querySelectorAll(':scope > tr'));
        if (rows.length <= 5) return;
        box.dataset.gkdInnerPaged = '1';
        let curPg = 1;
        const perPg = 5;
        const tot = Math.ceil(rows.length / perPg);
        const pager = document.createElement('div');
        pager.className = 'gkd-subpage-turn-bar';
        pager.style.cssText = 'display:flex; justify-content:space-between; align-items:center; gap:10px; margin-top:12px; padding:10px 16px;';
        const tableWrap = box.closest('div') || box.closest('table');
        if (tableWrap && tableWrap.parentNode) tableWrap.insertAdjacentElement('afterend', pager);

        const renderRows = (p) => {
          curPg = Math.max(1, Math.min(tot, p));
          const s = (curPg - 1) * perPg;
          rows.forEach((r, i) => { r.style.display = (i >= s && i < s + perPg) ? '' : 'none'; });
          pager.innerHTML = `
            <button type="button" class="gkd-pager-btn" ${curPg <= 1 ? 'disabled style="opacity:0.4;"' : ''}>&larr; முந்தையவை</button>
            <span style="color:#ffd700; font-weight:800; font-size:0.84rem;">பக்கம் ${curPg} / ${tot}</span>
            <button type="button" class="gkd-pager-btn next" ${curPg >= tot ? 'disabled style="opacity:0.4;"' : ''}>அடுத்தவை &rarr;</button>
          `;
          const btns = pager.querySelectorAll('button');
          if (btns[0]) btns[0].onclick = () => renderRows(curPg - 1);
          if (btns[1]) btns[1].onclick = () => renderRows(curPg + 1);
        };
        renderRows(1);
        return;
      }

      const items = Array.from(box.querySelectorAll(
        ':scope > article, :scope > .pat-level-card, :scope > .prajapati-card, :scope > .manu-card, :scope > .degree-program-card, :scope > .sb-phase-card, :scope > .virtue-card, :scope > .virtue-grade-block, :scope > .grade-virtue-block, :scope > .sannidhi-card, :scope > .faq-item, :scope > .festival-card'
      ));
      const perPg = (box.classList.contains('degree-tier-section') || box.id === 'virtuesContainer') ? 1 : ((box.classList.contains('faq-grid') || box.id === 'sannidhisGrid' || box.classList.contains('sannidhi-grid') || box.classList.contains('prajapati-grid') || box.classList.contains('manus-grid')) ? 4 : 2);
      if (items.length <= perPg) return;
      box.dataset.gkdInnerPaged = '1';
      let curPg = 1;
      const tot = Math.ceil(items.length / perPg);
      const pager = document.createElement('div');
      pager.className = 'gkd-subpage-turn-bar';
      pager.style.cssText = 'display:flex; justify-content:space-between; align-items:center; gap:10px; margin-top:14px; padding:10px 16px; grid-column: 1 / -1;';
      box.appendChild(pager);

      const renderItems = (p) => {
        curPg = Math.max(1, Math.min(tot, p));
        const s = (curPg - 1) * perPg;
        items.forEach((it, i) => { it.style.display = (i >= s && i < s + perPg) ? '' : 'none'; });
        pager.innerHTML = `
          <button type="button" class="gkd-pager-btn" ${curPg <= 1 ? 'disabled style="opacity:0.4;"' : ''}>&larr; முந்தையவை</button>
          <span style="color:#ffd700; font-weight:800; font-size:0.85rem;">பக்கம் ${curPg} / ${tot}</span>
          <button type="button" class="gkd-pager-btn next" ${curPg >= tot ? 'disabled style="opacity:0.4;"' : ''}>அடுத்தவை &rarr;</button>
        `;
        const btns = pager.querySelectorAll('button');
        if (btns[0]) btns[0].onclick = () => { renderItems(curPg - 1); box.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
        if (btns[1]) btns[1].onclick = () => { renderItems(curPg + 1); box.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
      };
      renderItems(1);
    });
  }

  function foldSingleContainerIntoSubPages(containerEl) {
    if (!containerEl || containerEl.dataset.gkdSlowReveal === '1') return;
    const vh = window.innerHeight || 900;
    if ((containerEl.offsetHeight || document.documentElement.scrollHeight) <= vh * 2.3) return;

    const pinnedHeader = containerEl.querySelector(':scope > .gkd-clean-header');
    const rawChildren = Array.from(containerEl.children).filter(el => {
      if (el === pinnedHeader) return false;
      if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE') return false;
      if (el.classList.contains('inpage-content-nav') || el.classList.contains('degree-nav-filters')) return false;
      if (getComputedStyle(el).display === 'none') return false;
      return true;
    });

    if (rawChildren.length < 2) return;
    containerEl.dataset.gkdSlowReveal = '1';

    Array.from(containerEl.querySelectorAll(':scope > .inpage-content-nav, :scope > .degree-nav-filters')).forEach(n => {
      n.style.display = 'none';
    });

    const MAX_GROUP_PX = 1200;
    const groups = [];
    let curGroup = [];
    let curH = 0;

    rawChildren.forEach((el) => {
      const h = el.offsetHeight || 350;
      if (curGroup.length > 0 && (curH + h > MAX_GROUP_PX)) {
        groups.push(curGroup);
        curGroup = [el];
        curH = h;
      } else {
        curGroup.push(el);
        curH += h;
      }
    });
    if (curGroup.length > 0) groups.push(curGroup);
    if (groups.length < 2) return;

    let activeSubPage = 1;

    const topNav = document.createElement('nav');
    topNav.className = 'gkd-slowreveal-top-nav no-print';
    topNav.setAttribute('aria-label', 'பக்க உட்பிரிவுகள்');

    const botNav = document.createElement('div');
    botNav.className = 'gkd-subpage-turn-bar no-print';
    botNav.style.cssText = 'display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin:20px 0 6px; padding:12px 18px;';

    if (pinnedHeader && pinnedHeader.nextSibling) {
      containerEl.insertBefore(topNav, pinnedHeader.nextSibling);
    } else {
      containerEl.insertBefore(topNav, containerEl.firstChild);
    }
    containerEl.appendChild(botNav);

    const labels = groups.map((grp, idx) => extractShortLabel(grp[0], idx + 1));

    function showSubPage(pgNum, doScroll) {
      activeSubPage = Math.max(1, Math.min(groups.length, pgNum));
      groups.forEach((grp, gIdx) => {
        const vis = (gIdx + 1 === activeSubPage);
        grp.forEach(el => { el.style.display = vis ? '' : 'none'; });
      });

      topNav.innerHTML = groups.map((_, gIdx) => {
        const p = gIdx + 1;
        return `<button type="button" class="gkd-lesson-part-tab ${p === activeSubPage ? 'active' : ''}" data-sp="${p}">${labels[gIdx]}</button>`;
      }).join('');

      topNav.querySelectorAll('button').forEach(b => {
        b.onclick = () => showSubPage(parseInt(b.dataset.sp, 10), true);
      });

      botNav.innerHTML = `
        <button type="button" class="gkd-pager-btn" ${activeSubPage <= 1 ? 'disabled style="opacity:0.4; cursor:default;"' : ''}>&larr; முந்தைய பகுதி</button>
        <span style="color:#ffd700; font-weight:800; font-size:0.88rem;">பகுதி ${activeSubPage} / ${groups.length}</span>
        <button type="button" class="gkd-pager-btn next" ${activeSubPage >= groups.length ? 'disabled style="opacity:0.4; cursor:default;"' : ''}>அடுத்த பகுதி: ${activeSubPage < groups.length ? labels[activeSubPage] : ''} &rarr;</button>
      `;
      const btns = botNav.querySelectorAll('button');
      if (btns[0] && activeSubPage > 1) btns[0].onclick = () => showSubPage(activeSubPage - 1, true);
      if (btns[1] && activeSubPage < groups.length) btns[1].onclick = () => showSubPage(activeSubPage + 1, true);

      if (doScroll) {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    }

    function jumpToElementSubPage(targetId) {
      if (!targetId) return false;
      const cleanId = targetId.replace(/^#/, '');
      const el = document.getElementById(cleanId);
      if (!el) return false;
      for (let i = 0; i < groups.length; i++) {
        if (groups[i].some(rootEl => rootEl === el || rootEl.contains(el))) {
          showSubPage(i + 1, false);
          setTimeout(() => el.scrollIntoView({ behavior: 'smooth', block: 'start' }), 60);
          return true;
        }
      }
      return false;
    }

    const origScrollToId = window.scrollToId;
    window.scrollToId = function(id) {
      if (!jumpToElementSubPage(id) && typeof origScrollToId === 'function') {
        origScrollToId(id);
      }
    };
    window.addEventListener('hashchange', () => {
      if (window.location.hash) jumpToElementSubPage(window.location.hash);
    });

    showSubPage(1, false);
    if (window.location.hash) {
      jumpToElementSubPage(window.location.hash);
    }
  }

  function initGlobalSlowRevealSubPages() {
    const path = (window.location.pathname || '').split('/').pop() || 'index.html';
    if (path === 'index.html' || path === '' || path === 'puranas.html' || path === 'books.html' || path === 'moola-nool.html' || /^tharam-\d+\.html$/.test(path)) {
      return;
    }

    const mainEl = document.querySelector('main');
    if (!mainEl) return;

    paginateTallInnerBlocks(mainEl);

    if (mainEl.querySelector('.gkd-mode-tabs')) {
      mainEl.querySelectorAll('.gkd-mode-pane').forEach(pane => {
        if (pane.id !== 'tradVideosPane' && pane.id !== 'grihVideosPane' && pane.id !== 'virtVideosPane') {
          foldSingleContainerIntoSubPages(pane);
        }
      });
      return;
    }

    foldSingleContainerIntoSubPages(mainEl);
  }

  window.addEventListener('load', () => {
    setTimeout(initGlobalSlowRevealSubPages, 100);
  });

  // Auto-load universal Gmail / Google Sign-In & Sign-Up widget across all pages
  function ensureGlobalGoogleAuthScript() {
    if (window.GkdGoogleAuth || document.querySelector('script[src*="gkd-google-auth.js"]')) return;
    if (!document.querySelector('.gkd-site-nav')) return;
    const s = document.createElement('script');
    s.src = 'assets/js/gkd-google-auth.js?v=6.0';
    s.defer = true;
    document.head.appendChild(s);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ensureGlobalGoogleAuthScript);
  } else {
    ensureGlobalGoogleAuthScript();
  }
})();

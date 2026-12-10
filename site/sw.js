/**
 * Guru Kula Desam — Network-First Progressive Web App Service Worker (v10)
 * Always serves fresh HTML, JS, CSS, and JSON when online; falls back to cache offline.
 */

const CACHE_NAME = 'gurukuladesam-v17';

const STATIC_ASSETS = [
  './',
  'index.html',
  'books.html',
  'school.html',
  'classes.html',
  'admissions.html',
  'puranas.html',
  'moola-nool.html',
  'assets/css/style.css?v=6.0',
  'assets/css/books-reader.css?v=6.0',
  'assets/data/online_school_courses.js?v=6.0',
  'assets/js/gkd-google-auth.js?v=6.0',
  'assets/js/main.js?v=6.0',
  'manifest.json'
];

self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(STATIC_ASSETS).catch(() => {});
    })
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    const staleKeys = keys.filter((key) => key !== CACHE_NAME);
    const hadStale = staleKeys.length > 0;
    await Promise.all(staleKeys.map((key) => caches.delete(key)));
    await self.clients.claim();
    if (hadStale) {
      const windowClients = await self.clients.matchAll({ type: 'window' });
      for (const client of windowClients) {
        try { await client.navigate(client.url); } catch (e) {}
      }
    }
  })());
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);

  if (url.origin.includes('youtube.com') || url.origin.includes('googlevideo.com') || url.origin.includes('youtu.be')) {
    return;
  }

  const isDocOrCode =
    event.request.mode === 'navigate' ||
    url.pathname === '/' ||
    /\.(html|js|css|json)$/i.test(url.pathname);

  if (isDocOrCode) {
    event.respondWith(
      fetch(event.request, { cache: 'no-cache' })
        .then((networkResponse) => {
          if (networkResponse && networkResponse.status === 200 && networkResponse.type === 'basic') {
            const clone = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return networkResponse;
        })
        .catch(() => {
          return caches.match(event.request).then((cached) => cached || caches.match('index.html'));
        })
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      if (cachedResponse) return cachedResponse;
      return fetch(event.request).then((networkResponse) => {
        if (networkResponse && networkResponse.status === 200 && networkResponse.type === 'basic') {
          const clone = networkResponse.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
        }
        return networkResponse;
      });
    })
  );
});

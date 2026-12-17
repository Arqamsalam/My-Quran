// Offline helper: network first for the app's own files, falling back to the last copy when there is no connection.
// Audio is not handled here — saved surahs are kept by the page itself (Cache Storage "qms-audio-v1").
const APP = 'qms-app-v1';
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || r.headers.has('range') || /\.mp3$/i.test(u.pathname)) return;
  e.respondWith(fetch(r).then(res => {
    if (res.ok && res.status === 200) { const copy = res.clone(); caches.open(APP).then(c => c.put(r, copy)); }
    return res;
  }).catch(() => caches.match(r, { ignoreSearch: true }).then(m => m || (r.mode === 'navigate' ? caches.match('./') || caches.match('index.html') : Response.error()))));
});

// Offline support for the Cash King purchase agreement app.
// Pages are fetched fresh when online (so updates arrive) and served from the cache when offline.
// Everything else (scripts, photo-reading files, logos) is served from the cache first.
const CACHE = 'cash-king-v16';
const FILES = ['./', 'index.html', 'manifest.webmanifest', 'lib/pdf-lib.min.js', 'cash-king-logo.png', 'cash-king-logo-white.png', 'icon-192.png', 'icon-512.png',
  'ocr/tesseract.min.js', 'ocr/worker.min.js', 'ocr/eng.traineddata.gz', 'ocr/tesseract-core-simd-lstm.wasm.js', 'ocr/tesseract-core-lstm.wasm.js'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('cash-king-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  if (req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')){
    e.respondWith(fetch(req, {cache: 'no-cache'}).then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); return res; })
      .catch(() => caches.match(req, {ignoreSearch: true}).then(r => r || caches.match('index.html'))));
    return;
  }
  e.respondWith(caches.match(req, {ignoreSearch: true}).then(r => r || fetch(req).then(res => {
    if (res.ok){ const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
    return res;
  })));
});

const CACHE = 'ada-om-2026-01-v4';
const ASSETS = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-maskable-192.png', './icon-maskable-512.png', './apple-touch-icon.png', './favicon-32.png', './favicon-64.png'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  if (e.request.mode === 'navigate') {   // 頁面：網路優先，離線時用快取
    e.respondWith(fetch(e.request).then(res => {
      // 只有文件首頁本身且回應成功才更新快取，避免 404 或其他頁面蓋掉離線版
      const path = new URL(e.request.url).pathname;
      const isManual = /\/(index\.html)?$/.test(path) && path.startsWith(new URL('./', self.registration.scope).pathname);
      if (res.ok && isManual) { const copy = res.clone(); caches.open(CACHE).then(c => c.put('./index.html', copy)); }
      return res;
    }).catch(() => caches.match('./index.html')));
    return;
  }
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(res => {
    const copy = res.clone();
    if (res.ok && new URL(e.request.url).origin === location.origin) caches.open(CACHE).then(c => c.put(e.request, copy));
    return res;
  })));  // 圖示等資源離線又沒快取時讓它失敗，不要回傳 HTML 冒充圖片
});

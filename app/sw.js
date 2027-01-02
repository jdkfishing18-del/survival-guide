// Change this number every time the app is updated.
const CACHE = 'survapp-v16';
const FILES = ['./', './manifest.webmanifest', './icon-180.png', './icon-192.png', '../map.json','../math.js','../dict.gz','../wiki-small.dat','../books.dat','../mathpack-1.bin','../mathpack-2.bin','../mathpack-3.bin','../mathpack-4.bin', '../bible-1.json', '../bible-2.json'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith(CACHE.replace(/\d+$/, '')) && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
// The page itself: get the newest one if there's signal, but never wait more than 2.5 seconds. Everything else: use the saved copy.
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const saved = () => caches.open(CACHE).then(c => c.match(e.request, { ignoreSearch: true }));
  if (e.request.mode !== 'navigate') return e.respondWith(saved().then(r => r || fetch(e.request)));
  e.respondWith(new Promise(done => {
    const old = () => saved().then(r => r || caches.open(CACHE).then(c => c.match('./')));
    const t = setTimeout(() => old().then(r => r && done(r)), 2500);
    fetch(e.request, { cache: 'no-cache' }).then(r => {
      clearTimeout(t);
      if (!r.ok) return old().then(o => done(o || r));
      const copy = r.clone();
      caches.open(CACHE).then(c => c.put('./', copy));
      done(r);
    }).catch(() => { clearTimeout(t); old().then(o => done(o || Response.error())); });
  }));
});

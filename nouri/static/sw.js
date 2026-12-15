const nombre = 'nouri-publico-v3';
const recursos = ['/static/offline.html','/static/nouri.css','/static/beta.css',
                  '/static/nouri-192.png','/static/nouri-512.png','/static/nouri.svg'];
self.addEventListener('install', event => event.waitUntil((async () => {
  const cache = await caches.open(nombre);
  await cache.addAll(recursos.map(url => new Request(url, {credentials:'omit',cache:'reload'})));
  await self.skipWaiting();
})()));
self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const clave of await caches.keys()) {
    if (clave.startsWith('nouri-publico-') && clave !== nombre) await caches.delete(clave);
  }
  await self.clients.claim();
})()));
self.addEventListener('fetch', event => {
  const req = event.request;
  const url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  const pagina = req.mode === 'navigate';
  if (!pagina && !recursos.includes(url.pathname)) return;
  event.respondWith(fetch(req).catch(async () => {
    const cache = await caches.open(nombre);
    return await cache.match(pagina ? '/static/offline.html' : url.pathname) || Response.error();
  }));
});

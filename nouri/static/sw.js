const nombre = 'nouri-publico-v5';
const recursos = ['/static/arranque.js?v=4','/static/pwa.js','/static/push.js?v=5','/static/offline.html','/static/nouri.css','/static/beta.css',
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
  const ruta = url.pathname + url.search;
  if (!pagina && !recursos.includes(ruta)) return;
  event.respondWith(fetch(req).catch(async () => {
    const cache = await caches.open(nombre);
    return await cache.match(pagina ? '/static/offline.html' : ruta) || Response.error();
  }));
});
self.addEventListener('push', event => {
  let aviso;
  try { aviso = event.data?.json() || {}; } catch { aviso = {}; }
  event.waitUntil(self.registration.showNotification('Nouri', {
    body: aviso.texto || 'Tienes una nueva notificación.',
    icon:'/static/nouri-192.png', tag:aviso.tag, data:aviso.ruta
  }));
});
self.addEventListener('notificationclick', event => {
  const path = event.notification.data;
  event.notification.close();
  const destino = ['/pedidos','/despensa','/plus','/lista','/avisos','/perfil'].includes(path) ? path : '/avisos';
  event.waitUntil(clients.openWindow(new URL(destino, self.location.origin).href));
});

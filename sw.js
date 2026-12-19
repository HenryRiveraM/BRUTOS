self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
// Nunca almacenar sesiones, actas ni fotos privadas.
self.addEventListener('fetch', event => {
  if (event.request.mode !== 'navigate' || event.request.method !== 'GET') return;
  event.respondWith(fetch(event.request).catch(() => new Response(
    '<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Bruto FC</title><body style="background:#191919;color:#fffaf2;padding:12%;font:18px system-ui"><h1>Bruto FC</h1><p>Sin conexión. Vuelve a conectarte para entrar al vestuario.</p><button style="font:inherit;padding:12px" onclick="location.reload()">Reintentar</button></body></html>',
    {headers: {'Content-Type':'text/html;charset=utf-8','Cache-Control':'no-store'}})));
});
self.addEventListener('push', event => {
  const {title,body,url,tag} = event.data.json();
  event.waitUntil(self.registration.showNotification(title,{body,tag,icon:'/assets/icono-192.png',data:url}));
});
self.addEventListener('notificationclick', event => {
  event.notification.close();
  const url = new URL(event.notification.data, self.location.origin);
  if (url.origin === self.location.origin) event.waitUntil(self.clients.openWindow(url.href));
});

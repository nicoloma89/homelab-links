'use strict';
const CACHE_NAME = 'homelab-shell-v1';
const SHELL = ['/', '/index.html', '/styles.css', '/app.js', '/settings.js', '/pwa.js', '/manifest.webmanifest', '/icons/app-192.png', '/icons/app-512.png', '/icons/app.svg'];
const STATIC_PATHS = new Set(SHELL);
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('homelab-shell-') && key !== CACHE_NAME).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  // Discovery/configuration and device sites must always come from the network.
  if (request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/') || url.pathname === '/discovered.json') return;
  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).then(async response => {
      if (response.ok) { const cache = await caches.open(CACHE_NAME); await cache.put('/',response.clone()); }
      return response;
    }).catch(() => caches.match('/')));
  } else if (STATIC_PATHS.has(url.pathname)) {
    event.respondWith(fetch(request).then(async response => {
      if (response.ok) { const cache = await caches.open(CACHE_NAME); await cache.put(url.pathname,response.clone()); }
      return response;
    }).catch(() => caches.match(url.pathname)));
  }
});

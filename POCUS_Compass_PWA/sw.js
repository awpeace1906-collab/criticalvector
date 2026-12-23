const CACHE_NAME = 'pocus-field-guide-v8';
const ASSETS = [
  "./",
  "app.js",
  "styles.css",
  "mobile.css",
  "manifest.json",
  "index.html",
  "content/guide.css",
  "content/manifest.json",
  "sweeps.js",
  "content/sweeps.json",
  "content/sweeps/heart-clear.jpg",
  "content/sweeps/heart-fluid.jpg",
  "content/sweeps/lung-clear.jpg",
  "content/sweeps/lung-point.jpg",
  "content/sweeps/lung-ptx.jpg",
  "content/sweeps/luq-clear.jpg",
  "content/sweeps/luq-fluid.jpg",
  "content/sweeps/pelvis-long-f-clear.jpg",
  "content/sweeps/pelvis-long-f-fluid.jpg",
  "content/sweeps/pelvis-long-m-clear.jpg",
  "content/sweeps/pelvis-long-m-fluid.jpg",
  "content/sweeps/pelvis-short-f-clear.jpg",
  "content/sweeps/pelvis-short-f-fluid.jpg",
  "content/sweeps/pelvis-short-m-clear.jpg",
  "content/sweeps/pelvis-short-m-fluid.jpg",
  "content/sweeps/ruq-clear.jpg",
  "content/sweeps/ruq-fluid.jpg",
  "content/sections_meta.json",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/icon-maskable-192.png",
  "icons/icon-maskable-512.png",
  "content/sections/s01.html",
  "content/sections/s02.html",
  "content/sections/s03.html",
  "content/sections/s04.html",
  "content/sections/s05.html",
  "content/sections/s06.html",
  "content/sections/s07.html",
  "content/sections/s08.html",
  "content/sections/s09.html",
  "content/sections/s10.html",
  "content/sections/s11.html",
  "content/sections/s12.html",
  "content/sections/s13.html",
  "content/sections/s14.html",
  "content/sections/s15.html",
  "content/sections/s16.html",
  "content/sections/s17.html",
  "content/sections/s18.html",
  "content/sections/s19.html",
  "content/images/s01-1.jpg",
  "content/images/s01-2.jpg",
  "content/images/s01-2-labels.png",
  "content/images/s01-3.jpg",
  "content/images/s01-3-labels.png",
  "content/images/s02-10.jpg",
  "content/images/s02-10-labels.png",
  "content/images/s02-11.jpg",
  "content/images/s02-11-labels.png",
  "content/images/s02-12.jpg",
  "content/images/s02-12-labels.png",
  "content/images/s02-13.jpg",
  "content/images/s02-13-labels.png",
  "content/images/s02-4.jpg",
  "content/images/s02-4-labels.png",
  "content/images/s02-5.jpg",
  "content/images/s02-5-labels.png",
  "content/images/s02-6.jpg",
  "content/images/s02-6-labels.png",
  "content/images/s02-7.jpg",
  "content/images/s02-7-labels.png",
  "content/images/s02-8.jpg",
  "content/images/s02-8-labels.png",
  "content/images/s02-9.jpg",
  "content/images/s02-9-labels.png",
  "content/images/s04-14.jpg",
  "content/images/s04-14-labels.png",
  "content/images/s04-15.jpg",
  "content/images/s04-15-labels.png",
  "content/images/s04-16.jpg",
  "content/images/s04-16-labels.png",
  "content/images/s04-17.jpg",
  "content/images/s04-17-labels.png",
  "content/images/s04-18.jpg",
  "content/images/s04-18-labels.png",
  "content/images/s04-19.jpg",
  "content/images/s04-19-labels.png",
  "content/images/s04-20.jpg",
  "content/images/s04-20-labels.png",
  "content/images/s05-21.jpg",
  "content/images/s05-21-labels.png",
  "content/images/s05-22.jpg",
  "content/images/s05-22-labels.png",
  "content/images/s05-23.jpg",
  "content/images/s05-23-labels.png",
  "content/images/s06-24.jpg",
  "content/images/s06-24-labels.png",
  "content/images/s06-25.jpg",
  "content/images/s06-25-labels.png",
  "content/images/s06-26.jpg",
  "content/images/s06-26-labels.png",
  "content/images/s08-27.jpg",
  "content/images/s08-27-labels.png",
  "content/images/s09-28.jpg",
  "content/images/s09-28-labels.png",
  "content/images/s09-29.jpg",
  "content/images/s09-29-labels.png",
  "content/images/s12-30.jpg",
  "content/images/s12-30-labels.png",
  "content/images/s12-31.jpg",
  "content/images/s12-31-labels.png",
  "content/images/s13-32.png",
  "content/images/s14-33.jpg",
  "content/images/s14-33-labels.png",
  "content/images/s15-34.jpg",
  "content/images/s15-34-labels.png",
  "content/images/s16-35.jpg",
  "content/images/s16-35-labels.png"
];

self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS.map((u) => new Request(u, {cache: 'reload'}))))
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((names) =>
      Promise.all(names.filter(n => n !== CACHE_NAME).map(n => caches.delete(n)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((res) => {
        return caches.open(CACHE_NAME).then((cache) => {
          cache.put(event.request, res.clone());
          return res;
        });
      }).catch(() => cached);
    })
  );
});

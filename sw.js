const CACHE_NAME = "coops-free-phone-video-v5";
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE_NAME).then((c) => c.addAll(["./index.html", "./privacy.html", "./manifest.json", "./icon-192.png", "./icon-512.png"])));
});
self.addEventListener("fetch", (e) => {
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request)));
});

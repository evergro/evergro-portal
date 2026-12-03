// The portal's service worker (spec 036). It caches the built app shell only: the hashed scripts, styles and icons.
// Pages and API answers always come from the network, so a customer never sees old visits or invoices.
const CACHE = "evergro-shell-v1";
const SHELL_PATH = "/assets/portal/portal/";

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((names) => Promise.all(names.filter((name) => name !== CACHE).map((name) => caches.delete(name)))).then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin || !url.pathname.startsWith(SHELL_PATH)) return;
  event.respondWith(
    caches.open(CACHE).then(async (cache) => {
      const cached = await cache.match(event.request);
      if (cached) return cached;
      const response = await fetch(event.request);
      if (response.ok) cache.put(event.request, response.clone());
      return response;
    }),
  );
});

// A push from the server (spec 036 Phase 2): a title, a body and the portal page it opens
self.addEventListener("push", (event) => {
  const data = event.data ? event.data.json() : {};
  event.waitUntil(
    self.registration.showNotification(data.title || "Evergro", { body: data.body || "", icon: "/assets/portal/portal/icons/icon-192.png", data: { url: data.url || "/portal" } }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(self.clients.openWindow(event.notification.data.url));
});

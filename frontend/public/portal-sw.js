// The portal's service worker (spec 036). It caches the built app shell only: the hashed scripts, styles and icons.
// Pages and API answers always come from the network, so a customer never sees old visits or invoices.
// Other apps on this address (Evergro Team) keep their own caches, so only names with this prefix are ever deleted.
const PREFIX = "evergro-shell-";
const CACHE = `${PREFIX}v1`;
const SHELL_PATH = "/assets/portal/portal/";

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((names) => Promise.all(names.filter((name) => name.startsWith(PREFIX) && name !== CACHE).map((name) => caches.delete(name)))).then(() => self.clients.claim()),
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

// A push from the server (spec 044): one Notification Log, with the Evergro icon and badge and the screen it opens.
// The tag is the log, so the same notification never shows twice on one phone.
self.addEventListener("push", (event) => {
  const data = event.data ? event.data.json() : {};
  event.waitUntil(
    self.registration.showNotification(data.title || "Evergro", {
      body: data.body || "",
      icon: data.icon || "/assets/portal/portal/icons/icon-192.png",
      badge: data.badge || "/assets/portal/portal/icons/badge-96.png",
      tag: data.tag,
      data: { url: data.url || "/portal" },
    }),
  );
});

// A tap opens the exact screen: in the open portal window when there is one, else in a new one
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = new URL(event.notification.data.url, self.location.origin).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
      const portal = windows.find((client) => new URL(client.url).pathname.startsWith("/portal"));
      return portal ? portal.navigate(url).then((client) => (client || portal).focus()) : self.clients.openWindow(url);
    }),
  );
});

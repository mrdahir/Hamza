/* global self, caches, fetch */
const SHELL_CACHE = "journal-shell-v3";
const PAGE_CACHE = "journal-pages-v1";

const SHELL_PATHS = [
  "/static/css/dist/styles.css",
  "/static/journal/js/htmx.min.js",
  "/static/journal/js/category-swipe.js",
  "/offline/",
];

function isShellAssetRequest(url) {
  return SHELL_PATHS.some((p) => url.pathname === p);
}

function isOfflineReadablePage(url, req) {
  if (req.mode !== "navigate") return false;
  if (url.pathname === "/") return true;
  return /^\/post\/(\d+|[0-9a-f-]{36})\/$/i.test(url.pathname);
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL_CACHE)
      .then((cache) =>
        Promise.all(
          SHELL_PATHS.map((path) =>
            cache.add(path).catch(() => {
              /* Precache best-effort */
            }),
          ),
        ),
      )
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k !== SHELL_CACHE && k !== PAGE_CACHE).map((k) => caches.delete(k))),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (isShellAssetRequest(url)) {
    event.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => res)),
    );
    return;
  }

  const isDocument = req.mode === "navigate";
  const isHtmx = req.headers.get("HX-Request") === "true";

  if (isOfflineReadablePage(url, req)) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const clone = res.clone();
            caches.open(PAGE_CACHE).then((c) => c.put(req, clone));
          }
          return res;
        })
        .catch(() => caches.match(req).then((hit) => hit || caches.match("/"))),
    );
    return;
  }

  if (isDocument || isHtmx) {
    event.respondWith(
      fetch(req).catch(async () => {
        const offline = await caches.match("/offline/");
        return offline || new Response("Offline", { status: 503, statusText: "Offline" });
      }),
    );
    return;
  }

  event.respondWith(fetch(req));
});

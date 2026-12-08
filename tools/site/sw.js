/* 江山图鉴 service worker: the second visit opens at once and the map works without a network (2026-12-05).
   Made from tools/site/sw.js by tools/build_site.py, which fills in BUILD (a fingerprint of this build's page and data)
   and SHELL (the page and the data files it fetches as it starts).

   - The page and its data: kept per build. A visit is served from what this phone already has, at once; the browser
     checks for a newer sw.js on every visit, and a new build is fetched in the background and used from the next visit.
   - Fonts: their folders are named by version or content, so a file kept once is right forever.
   - Everything else (city pages, the about page, county outlines, the stories file): the network first, and what was
     kept last time when there is no network.
   - The visit counter and the owner's dashboard (api/, stats.html) are never kept or answered from here.

   To switch it off for everyone: replace this file with one that only unregisters itself (self.registration.unregister())
   and deploy; every phone drops it on its next visit. */
const BUILD = "__BUILD__";
const SHELL = __SHELL__;
const PAGE = "page-" + BUILD, FONTS = "fonts", MORE = "more";

self.addEventListener("install", e => {
  e.waitUntil(caches.open(PAGE).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: "no-cache" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("page-") && k !== PAGE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const never = u => u.pathname.includes("/api/") || u.pathname.endsWith("/stats.html");
const isFont = u => /\/fonts\/[^/]+\/[^/]+\.woff2$/.test(u.pathname);
const home = new URL("./", self.registration.scope).pathname;

async function fromPage(req, key) {
  const c = await caches.open(PAGE);
  return (await c.match(key || req, { ignoreSearch: true })) || fetch(req);
}
async function fontFirst(req) {
  const c = await caches.open(FONTS), hit = await c.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok) c.put(req, res.clone());
  return res;
}
async function networkFirst(req) {
  const c = await caches.open(MORE);
  try {
    const res = await fetch(req);
    if (res.ok && res.type === "basic") c.put(req, res.clone());
    return res;
  } catch (err) {
    const hit = await c.match(req, { ignoreSearch: req.mode === "navigate" });
    if (hit) return hit;
    throw err;
  }
}

self.addEventListener("message", e => {   // the page names the fonts it loaded before this worker was in charge
  const keep = e.data && Array.isArray(e.data.keep) ? e.data.keep.filter(n => isFont(new URL(n, self.location.href))) : [];
  if (keep.length) e.waitUntil(caches.open(FONTS).then(c => Promise.all(keep.map(n => c.match(n).then(hit => hit || c.add(n).catch(() => null))))));
});

self.addEventListener("fetch", e => {
  const req = e.request, u = new URL(req.url);
  if (req.method !== "GET" || u.origin !== self.location.origin || never(u)) return;
  if (isFont(u)) return e.respondWith(fontFirst(req));
  const path = u.pathname;
  if (req.mode === "navigate" && (path === home || path === home + "index.html")) return e.respondWith(fromPage(req, home + "index.html"));
  if (SHELL.some(s => new URL(s, self.registration.scope).pathname === path)) return e.respondWith(fromPage(req));
  e.respondWith(networkFirst(req));
});

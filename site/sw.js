/* SensorLens service worker (2.1.0). Solo stessa origine, nessuna terza parte.
   - Pagine (navigazioni) e dati JSON: prima la rete, cache solo se offline,
     così il catalogo aggiornato dall'updater non resta mai vecchio.
   - Miniature lens-img/ e cam-img/ (nomi con hash, immutabili): prima la cache.
   - Foto hero e icone: subito dalla cache, aggiornate in background.
   - Foto reali delle sezioni «Apertura equivalente» e «Zona nitida» (hero/dof-*.webp): come le foto hero;
     le due della scena della zona nitida sono anche nella copia offline (precache).
   - Versioni grandi delle foto per la finestra di ingrandimento (hero/hf-*-2400.webp, hero/dof-*-1920.webp,
     hero/dof-scene-person-1120.webp): come le foto hero, scaricate solo quando si apre la finestra.
   - Cache versionata: all'attivazione le versioni precedenti vengono cancellate. */
"use strict";
const APP_VERSION = "2.1.0";
const VERSION = "sensorlens-v2-2";
const CORE = VERSION + "-core";
const RUNTIME = VERSION + "-runtime";
const PRECACHE = [
  "./",
  "manifest.webmanifest",
  "favicon.ico",
  "icon-192.png",
  "icon-512.png",
  "icon-maskable-192.png",
  "icon-maskable-512.png",
  "lenses.json",
  "fotocamere.json",
  "update-status.json",
  "hero/dof-scene-bg.webp",
  "hero/dof-scene-person.webp",
  "hero/hero-768.webp",
  "privacy-cookie.html"
];
const NETWORK_FIRST = /\/(lenses|fotocamere|update-status|resolving-power)\.json$|\/hero\/credits\.json$|\/manifest\.webmanifest$/;
const MAX_RUNTIME = 300;

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const c = await caches.open(CORE);
    await c.add(new Request("./", { cache: "reload" }));            // la pagina è obbligatoria
    await Promise.all(PRECACHE.slice(1).map((u) =>                   // il resto: best effort
      c.add(new Request(u, { cache: "reload" })).catch(() => {})));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k.startsWith("sensorlens-") && !k.startsWith(VERSION + "-"))
      .map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

async function put(cacheName, req, res) {
  if (!res || !res.ok || res.type !== "basic") return;
  try {
    const c = await caches.open(cacheName);
    await c.put(req, res);
    if (cacheName === RUNTIME) {
      const keys = await c.keys();
      for (let i = 0; i < keys.length - MAX_RUNTIME; i++) await c.delete(keys[i]);
    }
  } catch (e) {}
}

async function networkFirst(req, cacheName, fallbackUrl) {
  try {
    const res = await fetch(req);
    put(cacheName, req, res.clone());
    return res;
  } catch (e) {
    const hit = await caches.match(req, { ignoreVary: true });
    if (hit) return hit;
    if (fallbackUrl) {
      const fb = await caches.match(fallbackUrl);
      if (fb) return fb;
    }
    return new Response("Offline", { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  }
}

async function cacheFirst(req) {
  const hit = await caches.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  put(RUNTIME, req, res.clone());
  return res;
}

async function staleWhileRevalidate(event, req) {
  const hit = await caches.match(req);
  const net = fetch(req).then((res) => { put(RUNTIME, req, res.clone()); return res; });
  if (hit) { event.waitUntil(net.catch(() => {})); return hit; }
  return net;
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;              // mai terze parti
  if (url.pathname.endsWith("/sw.js")) return;
  if (req.mode === "navigate") {
    const root = new URL("./", self.registration.scope).href;
    event.respondWith(networkFirst(req, CORE, root));
    return;
  }
  if (NETWORK_FIRST.test(url.pathname)) {
    event.respondWith(networkFirst(req, CORE));
    return;
  }
  if (/\/(lens|cam)-img\/[^/]+\.(webp|avif|jpe?g|png)$/i.test(url.pathname)) {
    event.respondWith(cacheFirst(req));
    return;
  }
  if (/\.(webp|avif|jpe?g|png|svg|ico)$/i.test(url.pathname)) {
    event.respondWith(staleWhileRevalidate(event, req));
  }
});

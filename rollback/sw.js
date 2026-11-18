/* SensorLens: service worker di ROLLBACK. Da usare SOLO se si torna alla v9h
   e si vuole togliere il service worker dai browser che l'hanno già installato.
   Si cancella da solo, svuota le cache sensorlens-* e ricarica le schede aperte. */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k.startsWith("sensorlens-")).map((k) => caches.delete(k)));
    await self.registration.unregister();
    const cs = await self.clients.matchAll({ type: "window" });
    cs.forEach((c) => c.navigate(c.url));
  })());
});

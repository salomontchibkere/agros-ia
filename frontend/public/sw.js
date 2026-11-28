/* Service Worker sobre offline-first (Section 24, 31, 40) */
const CACHE_NAME = "agrosmart-shell-v6";
const APP_SHELL = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./hero/champ_mais_arachide.jpg",
  "./hero/scan_feuille_mobile.jpg",
  "./hero/discussion_terrain.svg",
  "./hero/cooperative_champ.svg",
  "./atlas/mais_sain.svg",
  "./atlas/mais_chenille.svg",
  "./atlas/mais_jaunissement.svg",
  "./atlas/arachide_saine.svg",
  "./atlas/arachide_taches.svg",
  "./atlas/arachide_rosette.svg",
  "./atlas/tomate_saine.svg",
  "./atlas/tomate_taches.svg",
  "./atlas/sorgho_sain.svg",
  "./atlas/stress_hydrique.svg",
  "./atlas/sol_sain.svg",
  "./atlas/sol_degrade.svg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // Ne jamais mettre en cache aveuglément les endpoints privés/authentifiés dans le Cache Storage partagé
  if (url.pathname.includes("/api/")) return;

  event.respondWith(
    caches.match(req).then((cached) => {
      const networkFetch = fetch(req)
        .then((res) => {
          if (res && res.status === 200 && res.type === "basic") {
            const clone = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, clone));
          }
          return res;
        })
        .catch(() => cached);
      return cached || networkFetch;
    })
  );
});


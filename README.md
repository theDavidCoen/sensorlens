# SensorLens

SensorLens is a full-frame equivalence calculator for focal length and aperture. It shows what a lens does on another sensor, and on a phone it keeps your kit, wishlist, and calculations on the device.

Current version: **2.5.0**. See [CHANGELOG.md](CHANGELOG.md). The interface is in Italian.

Live site: [https://www.sensorlens.it](https://www.sensorlens.it).

The project can be run on your own server: a small Python origin, the nginx templates in `deploy/nginx/`, and an optional dynamic DNS updater. The full procedure is in [docs/DEPLOY.md](docs/DEPLOY.md).

## Desktop page and the mobile app

One file, `site/index.html`, holds both layers.

- The classic page is the desktop calculator. It stays on screen when the window is wide and the pointer is fine, and whenever the URL has `?mobile=0`.
- The mobile app turns on by adding the class `sl2` to the root element (`html.sl2`). That happens for `?mobile=1`, for a viewport up to 820 px, and for an installed app (standalone, fullscreen, or minimal-ui, including a Play Store TWA) that also has a coarse pointer. A wide desktop window with a fine pointer stays on the classic page, even when the app is installed.

The phone shell is `src/v2/` (`logic.js`, `quiz.js`, `app.js`, `v2.css`). Styles apply only under `html.sl2`. The calculation engine copied into the classic page is not modified.

## The 2.x app

The phone UI has four tabs: Calcola, Esplora, Corredo, and Guida. It reads the catalogues already embedded in the page. A new kit starts empty. "Prova con un esempio" is labeled as an example. The phone shell is a fixed `100dvh` column with one scroller. The tab bar is a sibling at the bottom, with safe-area padding in the bar, so it stays at the bottom of the screen when the browser chrome changes height.

- **Calculator.** Three steps: lens, camera or sensor format, result. It shows the equivalent focal length, the equivalent aperture, and the crop factor. A lens on the wrong mount is marked "Attacco diverso" and is not given a fake equivalent. In format-only mode the result button stays disabled when that mount is not used on the chosen sensor, and the step shows "Obiettivo con attacco diverso".
- **Corredo and kits by mount.** Owned lenses, wishlist, and a body. A body on another mount keeps its own lenses. Several example kits (Fuji X, Canon RF, Nikon Z, Sony E, Micro 4/3, full frame) rotate, and the next draw skips the previous one.
- **Borsa / "Cosa porto oggi?".** Pick one or more lenses. The bag compares the first two. "Pronto, si parte" opens a recap with coverage, suggested use, back, and share.
- **Esplora.** Search of the real RCE Foto catalogue. A switch at the top chooses Obiettivi or Corpi. Lens search keeps the mount filter, the genre tiles, and the OpticalLimits sort. Body search lists camera bodies and filters them by mount, brand, and sensor format. A body card can set that camera as the current one. Text search does not follow the genre tiles. Filtri Azzera clears the open sheet in place, including the mount that follows the body, updates the count, and shows "Filtri azzerati". The button is disabled when there is nothing to clear. The same reset applies to the body filters.
- **Guida.** Five cards. Approfondisci opens the longer text. Numbered steps sit about 16 px above it, and each one has a chevron that rotates, a pressed state, and `aria-expanded`. On a full-frame body the crop and blur cards compare full frame with APS-C 1,5×. The kit pill on a card opens that lens at step 2 of the calculator, and back returns to the same card.
- **Quiz.** A bank of 62 Italian questions. Each session draws 3 that have not been seen, then reshuffles. The end screen has a score, a recap, and actions to retry, return to the guide, or share.
- **Che fotografo sei.** Import an EXIF count summary, not the photos. The file is JSON, at most 256 KB. Accepted shape: `version` 1, `camera` (body name), `shots`, and `lenses`. Each lens has `lensModel`, `focalLength`, `focalLength35mm`, `fNumber`, and `count`. File names, paths, dates, and GPS are rejected. Unknown models can be matched by hand or ignored.
- **Wishlist.** Real RCE Foto prices and product links where the catalogue has them. "L'ho comprato" moves a lens into the kit and opens a full-screen note. A saved used-price target stays on the device, and the control that edits it is hidden until price monitoring exists.
- **Sharing.** Only when you choose it. The profile image carries the title, the shot count, the preferred focal length, the aperture, and the words Scarica SensorLens. A calculation shares focal length, aperture, crop factor, and the body name or the format. The bag and the quiz can share a recap image (the chosen lenses, or the score and the verdict) with Scarica SensorLens and no link. Text shares still end with https://www.sensorlens.it/. Text and images stay on the device until you send them. The Android app runbook is [docs/play-android-app.md](docs/play-android-app.md).
- **Backup.** Export and import the kit as JSON. The file carries price targets and the day streak. It does not carry saved guide cards or saved calculations. A file that omits one of the keys it does carry leaves the value already on the device. Import rejects a file over 256 KB and a document the app cannot read. An unreadable kit is kept. A copy is written to `sensorlens.v2.unreadable` only when it fits (not over 2 MB, and only while storage accepts it). At most three copies are kept, and pruning never deletes the copy of the document that is held. "Esporta copia" downloads the raw file. A download click is not treated as proof that the file was saved. When that copy failed, Ricomincia, Azzera, and Importa backup ask before replacing the original.
- **Light and dark theme.** The home header has one icon: a moon while the theme is light (the label is "Tema scuro") and a sun while it is dark (the label is "Tema chiaro"). Light is the default. The choice is stored in the kit, applied with `data-theme` on `html` before first paint, and included in the backup. Only `light` and `dark` are stored. The phone UI does not follow `prefers-color-scheme`.
- **About.** The information button on Guida opens a sheet with the logo, the name, a short description, the version (`APP_VERSION`), the GitHub repository, and a link to `privacy-cookie.html` on the same host.

The kit lives in `localStorage` under `sensorlens.v2` (body, lenses, wishlist, last calculation, guides already read, theme) and is mirrored in IndexedDB database `sensorlens-v2`, store `kit`. `sensorlens.v2.extra` holds the day streak (last day and consecutive days), saved calculations, wishlist price targets, marked guides, quiz questions already seen, and which example kit was shown. Nothing in these records is sent to a server.

## Privacy

There is no account and there are no analytics cookies. Choices and the kit stay on the device.

nginx writes an access log in the default combined format: IP address, time, request line with the path, status, bytes, referer, and user agent. Cloudflare is the DNS and the CDN in front of the site, so that log may show a Cloudflare edge address rather than the visitor's. The origin server behind nginx logs the proxy address, the path, the time, the status, and the size. It does not log the user agent.

Privacy page: [https://www.sensorlens.it/privacy-cookie.html](https://www.sensorlens.it/privacy-cookie.html) (`site/privacy-cookie.html`). Notes on what the page stores: [docs/COOKIE-AUDIT.md](docs/COOKIE-AUDIT.md).

## Install as a PWA

`site/manifest.webmanifest` uses `display: standalone`, with maskable icons. `site/sw.js` keeps a versioned cache. In 2.5.0 the cache name is `sensorlens-v2-6`. Activation deletes older `sensorlens-*` caches. The worker precaches the page, `privacy-cookie.html`, the icons, and the catalogues. Pages and JSON are network-first, so an update is used when the network is up, and the last copy is used offline.

After a calculation or a return visit, Chromium can show an install banner. iOS and iPadOS Safari show how to add the app to the Home Screen. "Non ora", and cancelling the browser install dialog, store only an expiry about 30 days ahead, in `localStorage` key `equivFF.installa`. That value is not a visit counter and is not sent to a server.

## Android app

Version 2.5.0 ships a standalone Android app, package `it.sensorlens.app`, versionCode 4. The app shows the bundled page in the system WebView. The page and its scripts come from the package. The lens list, the camera list, and the photos are requested from the SensorLens server when the phone is online, and the last copy is used offline. A kit stored by the previous Chrome packaging is not migrated. The kit of the new app starts empty.

The unsigned release bundle is built in continuous integration. Signing, the Play upload, and the phone recording are described in [docs/play-android-app.md](docs/play-android-app.md). The earlier Trusted Web Activity checklist is kept only as a historical note in [docs/play-store-twa.md](docs/play-store-twa.md).

## Classic calculator

The desktop page is still the full calculator: pick a camera from the RCE Foto catalogue (sensor format and resolution are filled in) or a sensor format, then a lens or a typed focal length and aperture. Parity check: **23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8 on full frame**.

Also on that page: a mount filter, a zoom ring for zoom lenses, depth of field on real photos, the OpticalLimits judgement when a verdict exists, resolving power only from official dated sources, and the same PWA install invitation. Format sizes are in [docs/FORMATS.md](docs/FORMATS.md). Mounts are in [docs/MOUNTS.md](docs/MOUNTS.md). The classic page follows `prefers-color-scheme` for its own light and dark theme. That is separate from the phone theme.

## Project structure

```
site/                  Published root (the origin serves it as <DOCROOT>/obiettivi/)
  index.html           Single page. Reference file of the current version.
  manifest.webmanifest, sw.js, icon-*.png, screenshots/   PWA
  privacy-cookie.html, robots.txt, sitemap.xml, favicon.ico
  lenses.json          RCE lens catalogue snapshot (rewritten nightly in production)
  fotocamere.json      RCE camera catalogue with verified sensor data
  cam-img/             Camera thumbnails
  lens-img/            Lens thumbnails (initial snapshot; production cache is not committed)
  update-status.json   Last catalogue update
  resolving-power.json Resolving-power table
  hero/                Sample photos, credits
  .well-known/         assetlinks.json template for a Play Store TWA
rollback/sw.js         Self-unregistering service worker (rollback only)
src/                   Page sources. src/v2/ is the phone app. See src/README.md.
tools/updater/         Origin server, nightly lens updater, nightly camera updater
tools/resolving-power/ Resolving-power table tools
deploy/nginx/          Public vhost, security headers, proxy snippet, limits
deploy/systemd/        Origin server, catalogue timers, alert, optional DDNS
deploy/ddns/           Optional DDNS script and env.example (placeholder only)
scripts/               run-tests.sh, set-site-url.py
tests/                 Engine, UI, cameras, frames, PWA, origin, updaters
docs/                  Deployment, formats, mounts, cookie audit, photo evidence
data/                  OpticalLimits verdicts used by the page
CREDITS.md             Photo credits and the OpticalLimits permission
CONTRIBUTING.md        How to propose a change
LICENSE                PolyForm Noncommercial 1.0.0
```

## Build

The phone layer is applied on the frozen 0.17.0 page. That input is `.build/index.v9o.html`, sha256 `2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a`, produced by `src/v9o/build_v9o.py`.

```bash
python3 src/v2/build_v2.py          # writes .build/index.v2.html
cp .build/index.v2.html site/index.html
```

`src/v2/build_v2.py` checks that the engine copy is unchanged and that the sources do not contain a closing script or style tag. `python3 src/v9m/build_seo.py` refreshes the manifest, `robots.txt`, `sitemap.xml`, and the canonical host on the privacy page.

To point a copy at another public URL:

```bash
python3 scripts/set-site-url.py https://sensorlens.example.org/ --dry-run
python3 scripts/set-site-url.py https://sensorlens.example.org/
```

After that, update the site owner in the JSON-LD `author` of `site/index.html` and in `site/privacy-cookie.html`. The sha256 of `site/index.html` will then differ from the reference in `CHANGELOG.md`. That is expected.

## Tests

Requirements: Python 3, Pillow, Playwright for Python with Chromium (`python3 -m playwright install chromium`, or a Chrome binary in `CHROME`), and openssl.

```bash
scripts/run-tests.sh
```

The script serves `site/` on port 8765 and a local HTTPS stand-in for the nginx vhost on port 8443. Override them with `PORT` and `TLS_PORT`. Logs and screenshots go to `.test-output/` (gitignored). The classic UI tests open `index.html?mobile=0`, so they do not enter the phone shell. Phone tests are `tests/v2/test_v2_logic.py` (no browser) and `tests/v2/test_v2_mobile.py`.

CI runs the same script on every push and pull request (`.github/workflows/ci.yml`).

## Versioning

Versions follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

`APP_VERSION` in `src/v2/logic.js` is the single source of truth. It is exported as `VERSION`. `site/sw.js` repeats the same string as `APP_VERSION`. The top `## [x.y.z]` heading in `CHANGELOG.md` must match. The About sheet reads that version.

The service worker cache name is the separate constant `VERSION` in `site/sw.js`. It changes when a precached file changes (the page or `privacy-cookie.html`). In 2.5.0 the cache name is `sensorlens-v2-6`.

## Deployment

New server, update, and rollback: [docs/DEPLOY.md](docs/DEPLOY.md).

In short: check `SHA256SUMS` before replacing files, copy `sw.js` before `index.html`, and move `index.html` into place last. nginx templates use placeholders (`<SERVER_NAME>`, `<UPSTREAM_HOST>`, `<PORT>`, and the others listed in that document). The origin is `tools/updater/sensorlens_web_server.py`. A secret DDNS webcall URL, if you use one, stays only in the service user's env file, never in this repository.

Count catalogue photos with `python3 tools/updater/conta-foto.py <DOCROOT>/obiettivi`.

## Data rules

- Never invent a missing value. Say that it is missing.
- Resolving power comes only from official, dated manufacturer sources. Otherwise the page says "Dato non disponibile". The nightly source check records candidates for review and does not write a value by itself.
- "Consigliato dal produttore" is used only where an official manufacturer source exists.
- Camera sensor data comes from official pages, cited and dated. Without one, a value is accepted only when at least two independent sources agree, and it is shown as "Dato non ufficiale".
- Mounts come from official product pages or from the mount that defines a product line. Rules: `docs/MOUNTS.md`.
- The calculation engine (`src/v9e/script_v8.js`) stays unchanged. The parity check above must keep passing.
- The repository has no passwords, tokens, keys, or DDNS webcall URL.

## Contributing

SensorLens is under a non-commercial license. Pull requests are welcome. Open a draft pull request, keep CI green, and describe the change. Details: [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

Third-party photos and marks keep their own licences. They are not covered by the project license. Full tables, files, and the OpticalLimits permission are in [CREDITS.md](CREDITS.md).

- Depth-of-field photos: CC BY 2.0 (waiam cia / Flickr), CC BY-SA 4.0 (Alex1ruff), CC0 (Wilfredor, the tree-lined avenue), and CC BY-SA 4.0 (Alex Neman, the person seen from behind).
- Large versions for the zoom dialog use the same authors and licences. Example photos of "Quanto campo vedi": CC0, Fons Heijnsbroek, Wilfredor, Marco Bonomo, and Stuart Price. See `CREDITS.md`.
- Hero carousel photos: CC0, from Wikimedia Commons. See `site/hero/credits.json`.
- Genre photos on the classic page: `src/v9e/genres/credits.json`.
- The hero image made for this site was upscaled with Real-ESRGAN x4plus.
- Brand logos belong to their owners (Wikimedia Commons and the producers) and are a visual reference only. The classic page credits them in the footer.
- OpticalLimits verdicts and the header logo: Klaus Schroiff, opticallimits.com. The email permission recorded in `CREDITS.md` covers verdict ratings, one quoted sentence, and a link to the review. It does not cover test charts or measurement numbers. The logo is for attribution. `CREDITS.md` notes that use of the logo itself was still waiting for confirmation.
- Catalogue data and product photos are used to link to RCE Foto. They are not relicensed here.

## License

SensorLens is licensed under the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/). The text is in [LICENSE](LICENSE). SPDX identifier: `PolyForm-Noncommercial-1.0.0`.

Required Notice: Copyright (c) 2026 David Coen.

## Roadmap

- Price monitoring and notifications for used lens price targets (targets UI hidden until then)

## History

Versions through 0.17.0 (internal names v9e to v9o) are the classic page. 2.0.0 added the phone layer on the frozen 0.17.0 page. 2.1.0 is the phone QA release: the fixed tab bar, sheet drag, the quiz bank, kits by mount, the light and dark theme, the About sheet, and the guard that keeps an unreadable kit. 2.2.0 documents that app, corrects the privacy description of the server logs, and hides the used-price target editor until price monitoring exists.

The calculation engine is `src/v9e/script_v8.js` and is embedded unchanged. From 0.10.0 the classic page can be rebuilt from the 0.9.0 file by the scripts listed in [src/README.md](src/README.md). `tests/v9l/test_v9l.py` runs that chain and checks `src/v2/build_v2.py` against `site/index.html`. The v9e to v9i steps cannot be rebuilt from scratch with one command. That limit is described in `src/README.md`.

# SensorLens

A **full-frame equivalence calculator** for focal length and aperture, with the used-lens catalogue of
**RCE Foto**, lens photos, and **resolving power** data when an official manufacturer source exists.

Current version: **0.17.0** (internal name v9o), see [CHANGELOG.md](CHANGELOG.md). The user interface is in Italian.

SensorLens is meant to be deployable by anyone on their own server: a small Python origin server,
a reverse proxy (nginx templates included) and, optionally, a dynamic DNS updater.

## What it does

Pick your camera (from the RCE catalogue: sensor format and resolution are filled in for you) or just a sensor
format, then a lens (from the RCE catalogue, or type focal length and aperture):
SensorLens computes the equivalent focal length and aperture on full frame (36x24 mm), the crop factor
and the depth-of-field equivalence, and shows how much of the scene each format frames.
Parity check: **23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8 on full frame**.

## Features

- **Equivalence calculator**: equivalent focal length, equivalent aperture (depth of field), crop factor,
  table of 12 formats from 1" to 6x6 (Micro Four Thirds, APS-C 1.6x, APS-C 1.5x, Super 35 1.46x, APS-H 1.29x,
  APS-H 1.26x, full frame, Medio formato 44×33, 49×37 and 53×40, 6x6). Format names are neutral (no brand
  names); sizes of the formats added in 0.11.0 and their official sources are in [docs/FORMATS.md](docs/FORMATS.md).
- **Camera first**: the first step is "Fotocamera o formato". Choosing a camera from the RCE Foto used-camera
  catalogue (312 bodies, local photos in `cam-img/`, refreshed every night) fills in the sensor format and the
  resolution and locks them; "Ricomincia" starts over. Choosing a sensor format keeps the resolution manual and
  optional. Sensor data comes from official manufacturer pages, or is tagged "Dato non ufficiale" when only two
  or more independent sources agree; otherwise "Dati sensore non disponibili".
- **Mount filter**: once a camera is chosen, the lens list shows only lenses with the camera's native mount
  ("N obiettivi compatibili con attacco X", no adapters). The table of the 312 catalogue bodies and its sources
  are in [docs/MOUNTS.md](docs/MOUNTS.md); a camera added later by the nightly updater has no mount entry and gets
  no filter (the page says so). "Modifica" next to the chosen camera changes it without starting over: lens and
  aperture stay when the lens fits the new mount, otherwise the lens is removed with a notice.
- **Zoom ring** under the lens photo, only when a zoom lens is chosen: it changes the focal length within the
  lens range (and the calculation). Label "X mm · ≈ Y mm equivalenti". No ring with a prime or without a lens.
  The selected-lens card has no focal-length slider: with a zoom it shows the range, its full-frame equivalent and
  the focal length used in the calculation.
- **Zoom dialog**: the example photo of "Quanto campo vedi" (with the sensor frames, same frame to photo ratio as
  the card) and the comparisons of the depth-of-field sections (real photo pair, blocks, sharp-zone scene with its
  distance slider) open in a near full screen dialog: zoom 1x to 6x, drag or two-finger pinch, arrow keys,
  "Centra"; in the comparisons zoom and position are shared by the photos. Larger versions of the same photos
  (same licences) are loaded only when the dialog opens.
- **Depth of field on real photos**: the "Apertura equivalente" section uses real photos (Wikimedia Commons), and
  the sharp-zone scene is a CC0 tree-lined avenue with a person seen from behind (CC BY-SA 4.0); the subject
  distance slider (up to 12 m) changes a CSS blur of the background from the thin-lens blur circle (amplified x3
  for both sensors, reduced by a common factor above 40 px, as stated on the page). Credits and licences:
  [CREDITS.md](CREDITS.md).
- **RCE Foto lens catalogue** (used lenses, about 1800 items) with links to the shop pages, brand filter
  (logos), thumbnails (`lens-img/`), refreshed every night by the updater.
- **OpticalLimits judgement** on the selected-lens card and in the quick result, only when that lens has a
  verdict: overall grade, partial judgements, quote and review link. A lens with no verdict shows no OpticalLimits block.
  Partial scores stay inline and can wrap in the narrow quick-result box. With a catalogue lens, the
  brand logos under the quick result keep only the brands whose cameras accept that lens mount. The map
  is read from the copies embedded in the page (see [docs/MOUNTS.md](docs/MOUNTS.md)). With no catalogue
  lens the logo row is unchanged.
- **"How much you frame"** and **"Sensor format"** views: frames drawn at a common scale on sample photos
  (portrait, landscape, street, architecture, animals); formats larger than full frame (medium format, 6x6)
  share a single scale.
- **Lens resolving power**: only from official, dated sources (for example the Fujifilm list of lenses
  for 40 MP sensors), otherwise "Dato non disponibile" (data not available). Full guide in a modal dialog.
- **Guides** on equivalent focal length, equivalent aperture, crop factor and resolving power, with sources.
- **Installable web app (PWA)**: manifest with `display: standalone`, maskable icons, service worker
  (`sw.js`) with a versioned cache; page and JSON data are network-first, offline shows the last copy.
  After a calculation or a return visit, Chromium shows an install banner and iOS/iPadOS Safari shows
  how to add the app to the Home Screen. The banner sits inside the quick result card, under the equivalent numbers, in normal flow.
  "Not now", and cancelling the browser's own install dialog, store an expiry about 30 days ahead in `localStorage` only.
  Two limits: an in-app Safari view on iOS (SFSafariViewController) uses the same browser string as Safari,
  so it may show the Home Screen instructions even where that action is not available. After a successful
  install, the original Safari tab does not receive an install event, so the instructions can remain there
  until "Non ora" or until the tab is left (that hides them for the rest of the page view).
- Light/dark theme, keyboard accessible, AA contrast, honours `prefers-reduced-motion`,
  no heavy `backdrop-filter`.
- **Privacy**: no cookies, no third-party resources, only technical `localStorage`
  (see `docs/COOKIE-AUDIT.md` and `site/privacy-cookie.html`). Strict CSP both in `<meta>` and in the
  nginx header.

## Repository layout

```
site/                  Published root (served as <DOCROOT>/obiettivi/ by the origin)
  index.html           Single page (HTML+CSS+JS, embedded images). Reference file.
  manifest.webmanifest, sw.js, icon-*.png, screenshots/   PWA
  privacy-cookie.html, robots.txt, sitemap.xml
  lenses.json          RCE catalogue snapshot (rewritten by the updater in production)
  fotocamere.json      RCE used-camera catalogue with verified sensor data (rewritten nightly in production)
  cam-img/             WebP camera thumbnails (snapshot; managed by the camera updater in production)
  update-status.json   Last update run (rewritten by the updater in production)
  resolving-power.json Resolving-power table v1.0.0 (official sources)
  hero/                Hero images (AVIF/WebP), og-image, credits
  lens-img/            WebP thumbnails (initial snapshot; grows every night in production)
rollback/sw.js         Self-unregistering service worker (rollback only)
src/                   Page sources and build/patch scripts (see src/README.md)
tools/updater/         Origin server, nightly lens updater, nightly camera updater + camera-specs.json
tools/resolving-power/ Resolving-power table tools (build, match, source check)
deploy/nginx/          Public vhost template, security-header and proxy snippets, limits
deploy/systemd/        Units: origin server, catalogue/sources timers, alert, optional DDNS
deploy/ddns/           Optional DDNS script + env.example (placeholder only)
scripts/               run-tests.sh (all tests), set-site-url.py (point the site at your URL)
tests/                 Tests: engine and UI, camera step, frames, PWA, origin/updaters, resolving power
docs/                  Deployment, SEO, cookie audit, formats, mounts (MOUNTS.md, mounts.json), photo credit evidence
CREDITS.md             Photo credits, and the OpticalLimits permission for verdicts and the logo
```

## Architecture

```
Internet --HTTPS--> reverse proxy (nginx)   vhost <SERVER_NAME>
                     - Let's Encrypt certificate (certbot certonly --webroot)
                     - allowlist: SensorLens paths only, everything else 404
                     - GET/HEAD only (405 otherwise), request and connection limits
                     - security headers + CSP (deploy/nginx/snippets/)
                          | proxy_pass  /  ->  /obiettivi/
                          v
              sensorlens-web.service (user <SERVICE_USER>)  <UPSTREAM_HOST>:<PORT>
              python3 sensorlens_web_server.py --directory <DOCROOT>
              (SensorLens lives in <DOCROOT>/obiettivi/)
```

- **Origin**: `tools/updater/sensorlens_web_server.py`, a drop-in replacement for
  `python3 -m http.server` (standard library only). It serves `lenses.json` with `ETag`,
  `Cache-Control: no-cache` and `X-Lenses-*` headers and can refresh the catalogue.
- **nginx**: `deploy/nginx/sensorlens` (vhost), `snippets/sensorlens-security-headers.conf`,
  `snippets/sensorlens-proxy-params.conf`, `conf.d/sensorlens-limits.conf`. Anything outside the
  allowlist (other files in the document root, `/obiettivi/`, backups `index.v*.html`, analysis
  files) answers 404.
- **Dynamic DNS (optional)**: for a server behind a changing public IPv4, `sensorlens-ddns.timer`
  (every 5 minutes) runs `sensorlens-ddns.sh`, which calls your DNS provider's webcall **only when the
  public IPv4 changes** (two sources must agree). The webcall URL is a secret: it lives **only** in
  `~/.config/sensorlens-ddns/env` (mode 0600) of the service user, never in the repository or in logs.

### Nightly RCE catalogue pipeline

Units in `deploy/systemd/`:

| Unit | When | What it does |
| --- | --- | --- |
| `sensorlens-catalog.timer` -> `.service` | daily 03:17 (+ up to 30 min random) | `sensorlens_web_server.py --once`: downloads the used-lens catalogue from rcefoto.com (honours robots.txt, pauses between requests, declared User-Agent), updates `lenses.json` atomically, downloads/refreshes thumbnails in `lens-img/`, re-runs the match with `resolving-power.json`. |
| `sensorlens-sources.timer` -> `.service` | Mondays 04:50 (+ up to 30 min) | `--sources`: checks the official resolving-power sources and records only candidates **to review** (no value is written automatically). |
| `sensorlens-cameras.timer` -> `.service` | daily 03:57 (+ up to 15 min) | `sensorlens_cameras_update.py`: downloads the used-camera listings from rcefoto.com (same robots.txt rules, pause and User-Agent as the lens refresh, same lock), rewrites `fotocamere.json` atomically with sensor data only from `camera-specs.json`, refreshes thumbnails in `cam-img/`, records models without verified data in `<CACHE_DIR>/sensorlens/cameras-pending.json` for manual review. Version 1.2 (0.11.0) uses the same 13-format table as the page. |
| `sensorlens-update-alert.service` | `OnFailure` of the units above | Writes `<CACHE_DIR>/sensorlens/ALERT` and updates `update-status.json`. |

Safeguards: file lock against parallel runs, plausibility check (minimum number of lenses and at least
60% of the previous count); on error the last good `lenses.json` (or `fotocamere.json`) stays in place and the
site keeps working.
Count photos: `python3 tools/updater/conta-foto.py <DOCROOT>/obiettivi`.

**Photo cache**: `site/lens-img/` holds only the initial snapshot (18 thumbnails, about 100 KB).
In production the directory is managed by the updater (hashed, immutable names) and rebuilds itself at the
next nightly run. Do not commit the production cache.

## Configuration

Deployment files use placeholders. Replace them before installing (for example with `sed`).

| Placeholder | Meaning | Example |
| --- | --- | --- |
| `<SERVER_NAME>` | Public host name of your instance | `sensorlens.example.org` |
| `<ADMIN_EMAIL>` | Contact e-mail for Let's Encrypt | `admin@example.org` |
| `<UPSTREAM_HOST>` | Address the origin listens on, as seen by nginx | `127.0.0.1` |
| `<BIND_ADDR>` | `--bind` address of the origin (usually the same as `<UPSTREAM_HOST>`) | `127.0.0.1` |
| `<PORT>` | Origin port | `8099` |
| `<SERVICE_USER>` | Unprivileged system user running the units | `sensorlens` |
| `<INSTALL_DIR>` | Where `tools/updater/*` (including `camera-specs.json`, and `tools/resolving-power/` as `resolving-power/`, plus `sensorlens-ddns.sh`) are installed | `/opt/sensorlens` |
| `<DOCROOT>` | Origin document root; the site goes in `<DOCROOT>/obiettivi/` | `/srv/sensorlens` |
| `<CACHE_DIR>` | Updater cache (lock, status, RCE page cache, ALERT) | `/var/cache/sensorlens` |
| `<DDNS_WEBCALL_URL>` | Secret DDNS webcall URL (only in the env file on the server) | |

Environment variables read by the tools:

| Variable | Used by | Default |
| --- | --- | --- |
| `SENSORLENS_CACHE` | origin server, lens and camera updaters | `~/.cache/sensorlens` |
| `SENSORLENS_SITE` | `sensorlens_update.py`, `sensorlens_cameras_update.py`, `conta-foto.py` (when no path is given) | none (required) |
| `SENSORLENS_RP_DIR` | updater (resolving-power tools and table) | `<site>/../potere-risolvente` |
| `SENSORLENS_CATALOG` | `tools/resolving-power/match.py` | `site/lenses.json` |
| `SENSORLENS_DDNS_ENV`, `SENSORLENS_DDNS_STATE` | `sensorlens-ddns.sh` | `~/.config/sensorlens-ddns/env`, `~/.cache/sensorlens-ddns/last-ipv4` |
| `SITE_ORIGIN`, `SITE_AUTHOR` | tests (override the values read from `site/`) | from `manifest.webmanifest` and the JSON-LD |
| `CHROME`, `PORT`, `TLS_PORT`, `OUT` | tests | bundled Chromium, 8765, 8443, `.test-output/` |

**Public URL**: the page needs its absolute URL (canonical, `og:url`, JSON-LD, manifest `id`/`scope`,
`robots.txt`, `sitemap.xml`). To use your own domain:

```bash
python3 scripts/set-site-url.py https://sensorlens.example.org/ --dry-run
python3 scripts/set-site-url.py https://sensorlens.example.org/
```

Also update the site owner (JSON-LD `author` in `site/index.html` and the controller/contact section of
`site/privacy-cookie.html`) to your own details. After these edits the sha256 of `site/index.html`
differs from the reference value below; that is expected.

## Build

`site/index.html` is the reference file of version 2.1.0. The 0.17.0 page
(sha256 `2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a`)
is the input of `src/v2/build_v2.py`, which adds the phone interface.

It is rebuilt from the 0.9.0 page with five verifiable patches, `src/v9j/build_v9j.py` (camera step, label
changes), `src/v9j1/build_v9j1.py` (fixes), `src/v9j2/build_v9j2.py` (wording), `src/v9j3/build_v9j3.py`
(neutral format names, new formats; first 0.11.0 cut) and `src/v9j4/build_v9j4.py` (review fixes: no 48x36
format, short summary labels, camera catalogue of the updater 1.3):

```bash
mkdir -p .build && git show 0ea60fb:site/index.html > .build/index.v9i.html   # 0.9.0 page, sha256 be710ff9...
git show b074d23:site/fotocamere.json > .build/fotocamere.v9j.json            # 0.10.0 camera catalogue, sha256 e2cc4b46...
python3 src/v9j/build_v9j.py      # -> .build/index.v9j.html  (sha256 0472617f...)
python3 src/v9j1/build_v9j1.py    # -> .build/index.v9j1.html (sha256 801bb492...)
python3 src/v9j2/build_v9j2.py    # -> .build/index.v9j2.html (sha256 c2f7afbe..., 0.10.0)
git show 4f2fc81:site/fotocamere.json > .build/fotocamere.v9j3.json           # first 0.11.0 cut catalogue, sha256 7328ebb7...
python3 src/v9j3/build_v9j3.py    # -> .build/index.v9j3.html (sha256 5b3eabc4..., first 0.11.0 cut)
python3 src/v9j4/build_v9j4.py    # -> .build/index.v9j4.html (sha256 942cc2d9..., 0.11.0)
python3 src/v9l/build_v9l.py      # -> .build/index.v9l.html  (sha256 a6f967a8..., first 0.12.0 cut)
python3 src/v9l1/build_v9l1.py    # -> .build/index.v9l1.html (sha256 af8cb186..., 0.12.0)
python3 src/v9l2/build_v9l2.py    # -> .build/index.v9l2.html (sha256 edf059a4..., 0.13.0)
python3 src/v9m/build_v9m.py      # -> .build/index.v9m.html  (sha256 409e2221..., 0.14.1)
python3 src/v9m/build_v9m2.py     # -> .build/index.v9m2.html (sha256 efe4d0b9..., 0.14.2)
python3 src/v9m/build_v9m3.py     # -> .build/index.v9m3.html (sha256 3e79e7c9..., 0.15.0)
python3 src/v9n/build_v9n.py     # -> .build/index.v9n.html  (sha256 a2b64058..., 0.16.0)
python3 src/v9o/build_v9o.py     # -> .build/index.v9o.html  (sha256 2dcbf483..., frozen 0.17.0 page)
python3 src/v2/build_v2.py       # -> .build/index.v2.html   (same as site/index.html, 2.1.0)
python3 src/v9m/build_seo.py     # manifest, robots, sitemap, privacy-cookie (canonical host)
```

`src/v9l/build_v9l.py` (0.12.0) adds the mount filter, "Modifica", the zoom ring and the depth-of-field photos;
`src/v9l1/build_v9l1.py` applies the review changes (subject seen from behind, ring only with a zoom lens, common
blur factor, 12 m limit); `src/v9l2/build_v9l2.py` (0.13.0) removes the focal-length slider from the lens card
and adds the zoom dialog (`src/v9l2/v9l2.js`, `src/v9l2/v9l2.css`); its large photos are made by
`src/v9l2/photos/` (evidence in `docs/credits/commons-large/`). `src/v9m/build_v9m.py` (0.14.1) adds the
install invitation (`src/v9m/install.js`, `src/v9m/install.css`). `src/v9m/build_v9m2.py` (0.14.2) adds the
`favicon.ico` asset link (`site/favicon.ico` from `src/v9e/favicon_v9/`). `src/v9m/build_v9m3.py` (0.15.0) sets the
canonical public URL to `https://www.sensorlens.it/`; `src/v9m/build_seo.py` updates the other served SEO files.
`src/v9n/build_v9n.py` (0.16.0) adds the OpticalLimits judgement (`src/v9n/v9n.js`, `src/v9n/v9n.css`) from
`data/opticallimits_verdicts.json` and inlines `site/img/opticallimits-logo.png` as a data URI. The engine copy is not touched.
`src/v9o/build_v9o.py` (0.17.0) copies that judgement into the quick result and filters the brand logos by the chosen lens mount (`src/v9o/v9o.js`, `src/v9o/v9o.css`). The engine copy is not touched.
`src/v2/build_v2.py` (2.1.0) adds the phone interface (`src/v2/logic.js`, `src/v2/quiz.js`, `src/v2/app.js`, `src/v2/v2.css`) on that frozen page. Desktop viewports stay on the classic UI. The engine copy is not touched.
What may be shown, and the logo status, are recorded in [CREDITS.md](CREDITS.md).
It embeds `src/v9l/mountdb.json` (rebuilt from `site/fotocamere.json` by `src/v9l/mounts/build_mounts.py`) and
checks the photos in `site/hero/` against the evidence in `docs/credits/commons/` (fetched by the scripts in
`src/v9l/photos/`, see [CREDITS.md](CREDITS.md)).

`tests/v9j4/test_v9j4_formats.py` runs the chain up to 0.11.0 and `tests/v9l/test_v9l.py` runs the two 0.12.0 steps, the 0.13.0 step (checked by sha), the 0.14.1, 0.14.2, 0.15.0, 0.16.0, 0.17.0 and 2.0.0 steps; each checks the result byte for byte
(they need the git history; CI checks out with `fetch-depth: 0`).

Three data files in `site/` were edited in the repository after the 0.9.0 deployment, to drop references to the
original build environment (comments and source-path metadata only; no content shown on the page changed).
Their sha256 therefore differs from the deployed copies:

| File | Deployed 0.9.0 | Repository |
| --- | --- | --- |
| `site/robots.txt` | `856d89699a1ffb88...` | `8127501ac16f81cd...` |
| `site/hero/credits.json` | `fc586ab66accb508...` | `b671100926481997...` |
| `site/resolving-power.json` | `eea50cf5f3e9fb06...` | `2725778e253bec02...` |

Changes are made as verifiable patches (see `src/patches/build_v9i.py`): sha of the input file,
replacements with an exact count (`assert`), sha of the result printed. The calculation engine
(`src/v9e/script_v8.js`, sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`)
is embedded unchanged in the page and **is not modified**. Limits of the historical build chain are in
`src/README.md`.

## Mobile

Version 2.0.0 adds a phone interface on the same page. A desktop window still gets the classic SensorLens page. The phone UI turns on when the viewport is at most 820px wide, when an installed app (standalone, fullscreen, or minimal-ui, including a Play Store TWA) also has a coarse pointer, or when the URL has `?mobile=1`. A desktop PWA at a wide fine-pointer window stays on the classic page. `?mobile=0` forces the classic page, including on a phone. The classic test suite uses that flag.

The phone UI is Italian. It has four tabs (Calcola, Esplora, Corredo, Guida), reads the catalogues already embedded in the page, and stores the kit on the device (`localStorage` key `sensorlens.v2`, mirrored to IndexedDB `sensorlens-v2`). A new kit starts empty. "Prova con un esempio" is labeled as an example. Version 2.1.0 keeps the desktop page as it is and adds the phone QA fixes: a fixed tab bar, sheet drag, a 62-question quiz, mount kits, and a Light / Dark setting (Chiaro / Scuro, Light by default, stored in `sensorlens.v2`, not taken from the system theme). The Play Store link in the share card is the placeholder `PLAY_STORE_URL` in `src/v2/app.js`. Replace it before launch. Play Store TWA steps are in [docs/play-store-twa.md](docs/play-store-twa.md).

## Tests

Requirements: Python 3, Pillow, Playwright for Python with Chromium (`python3 -m playwright install chromium`, or a
Chrome binary in `CHROME`), openssl.

```bash
scripts/run-tests.sh                 # all tests (ports 8765 and 8443; change with PORT and TLS_PORT)
```

By hand:

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory site &
export URL=http://127.0.0.1:8765/index.html
python3 tests/v9g/test_v9g.py          # engine, parity, accessibility, CSP     (expected: PASS 1443, FAIL 0)
python3 tests/v9g/test_v9g_ui.py       # modal dialog, privacy page, layout     (expected: PASS 113, FAIL 0)
python3 tests/v9i/test_v9i_frames.py   # common-scale frames (6x6 > H6D > GFX) (expected: 1893 PASS, 0 FAIL)
python3 tests/v9j/test_v9j_cameras.py  # camera step, data rules, engine lines  (expected: 85 PASS)
python3 tests/v9j/test_v9j1_fixes.py   # camera card, lens step, lock, restart (expected: PASS 144 / FAIL 0)
python3 tests/v9j/test_v9j2_text.py    # "Consigliato dal produttore" wording   (expected: PASS 18  FAIL 0)
python3 tests/v9j4/test_v9j4_formats.py # formats, engine data, build chain     (expected: 119 PASS, 0 FAIL)
python3 tests/v9j4/test_v9j4_review.py  # H3DII-39, mf48 migration, strip, host   (expected: 44 PASS, 0 FAIL)
# PWA behind the simulated vhost (allowlist and headers from deploy/nginx/), local self-signed HTTPS:
#   see scripts/run-tests.sh for certificate, SPKI and tests/v9i/sim_nginx.py  (expected: 41 PASS, 0 FAIL)
python3 tests/v9l/test_v9l.py          # mount filter, Modifica, zoom ring, photos, build (expected: 137 PASS, 0 FAIL)
python3 tests/v9l2/test_v9l2.py        # lens card, zoom dialog, large photos, build    (expected: 121 PASS, 0 FAIL)
python3 tests/v9n/test_v9n.py          # OpticalLimits judgement on the lens card
python3 tests/v9o/test_v9o.py          # judgement in the quick result, APS-C logos by mount
python3 tests/updater/test_web_server.py            # origin server + lens updater (offline)
python3 tests/v9j/test_v9j_updater.py               # camera updater against a local fake RCE (offline, 66 PASS)
python3 tests/resolving-power/test_potere_risolvente.py
```

Screenshots and logs go to `.test-output/` (ignored by git). CI runs the same script on every push and
pull request (`.github/workflows/ci.yml`).

## Deploy

Full procedure for a new server, for updates and for rollback: [docs/DEPLOY.md](docs/DEPLOY.md). In short:

1. Package with `SHA256SUMS`; on the server run `sha256sum -c` before touching anything.
2. If nginx changes: timestamped backup (`.sensorlens.bak-<version>-<STAMP>`, outside `sites-enabled/`),
   `patch --dry-run`, then `sudo nginx -t && sudo systemctl reload nginx`.
3. Files in `<DOCROOT>/obiettivi/`: keep a copy of the current version (`index.v<prev>.html`), copy new files
   with a `.new` suffix, verify sha, move `index.html` **last** (`mv`).
4. No restart of `sensorlens-web.service`, no `daemon-reload`, timers, updater or DDNS unless needed.
5. Check from outside, over HTTPS only: `/` with the expected sha, `/sw.js` as JavaScript and `no-cache`,
   manifest as `application/manifest+json`, paths outside the allowlist 404, `POST` 405, CSP with `worker-src 'self'`.

## Data rules

- **Never invent data.** If a value is missing or unreliable, say so; do not guess.
- **Resolving power only from official sources** (manufacturers), cited and dated; otherwise
  "Dato non disponibile". The updater never writes new values automatically: it only records candidates to review.
- The label **"Consigliato dal produttore"** (recommended by the manufacturer) is used only where an official
  manufacturer source exists (for example the Fujifilm list of lenses for 40 MP). It replaces "Adatto" since 0.10.0.
- **Camera sensor data** (format, crop, effective megapixels, pixel dimensions) only from official manufacturer
  pages, cited and dated. Without one, a value is accepted only when at least two independent credible sources
  agree (Wikipedia does not count), and it is shown as "Dato non ufficiale". Otherwise
  "Dati sensore non disponibili" and the resolution stays manual.
- **No Lenstip data**: it is neither imported nor shown. A "suitable" criterion based on independent measurements
  stays on hold until a source with a licence that allows reuse with attribution is available.
- **Calculation engine unchanged** (`script_v8.js`, sha above). Parity test required for every version:
  **23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8** (the format was labelled "APS-C Fuji" up to 0.9.0).
- **Mounts** come from official product pages or from the mount that defines a product line, never guessed
  (rules and sources in `docs/MOUNTS.md`).
- Catalogue and photos belong to RCE Foto and are used to link to the shop pages; credits for the sample
  photos and hero images are in `site/hero/credits.json`, `src/v9e/genres/credits.json` and, for the 0.12.0
  depth-of-field photos and the 0.13.0 large versions, `CREDITS.md`.

## Secrets

The repository contains no passwords, tokens, keys or DDNS webcall URL. `.gitignore` excludes `.env`,
`env` files, keys and certificates. Before every commit: `gitleaks dir .` (or `gitleaks git .`).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

SensorLens is licensed under the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/). The text is in [LICENSE](LICENSE). SPDX identifier: `PolyForm-Noncommercial-1.0.0`.

Required Notice: Copyright (c) 2026 David Coen.

Third-party photos and marks keep their own licences and are not covered by PolyForm:

- Depth-of-field photos: CC BY 2.0 (waiam cia / Flickr), CC BY-SA 4.0 (Alex1ruff), and CC0. Details and files are in [CREDITS.md](CREDITS.md).
- Hero carousel photos: CC0, from Wikimedia Commons. See `site/hero/credits.json`.
- The hero image made for this site was upscaled with Real-ESRGAN x4plus. Brand logos belong to their owners (Wikimedia Commons and the producers) and are a visual reference only. The classic page credits them in the footer.
- Catalogue data and product photos are used to link to RCE Foto. They are not relicensed by this file.

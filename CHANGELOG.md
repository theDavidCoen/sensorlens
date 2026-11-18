# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Internal names (v9e, v9g, v9i, ...) are kept in parentheses for reference.

## [Unreleased]

## [0.10.0] - 2026-11-18

Internal names v9j, v9j.1 and v9j.2. `site/index.html` sha256
`c2f7afbe75c4b0630379fb7039852a89cd28e25a54d3d7ea8fa251f9b56bf7cb`, `site/sw.js` sha256
`73660845b63288d631ebd2bc7af1b01e421d87259baf7135e68e7bb14763a8e1`.

### Added

- New first step "Fotocamera o formato": choose either a camera ("Seleziona macchina fotografica") or a sensor
  format ("Formato sensore"), then the lens and the aperture as before.
- When a camera is chosen, the sensor format and the resolution are filled in automatically from that model.
  With a sensor format the resolution stays manual and optional.
- Camera catalogue from the RCE Foto used-camera listings (312 bodies: mirrorless, DSLR, medium format) with
  local WebP photos (`site/fotocamere.json`, `site/cam-img/`), embedded in the page and refreshed from
  `fotocamere.json` of the same origin.
- Nightly camera updater `tools/updater/sensorlens_cameras_update.py` with the verified sensor table
  `tools/updater/camera-specs.json` and the units `deploy/systemd/sensorlens-cameras.service` and `.timer`
  (03:57, after the lens refresh). It shares the lens refresh lock, honours robots.txt, writes atomically,
  keeps the last good `fotocamere.json` on any failure and exits 1 so `OnFailure` raises the ALERT.
- Sensor data (format, crop, effective megapixels, pixel dimensions) only from official manufacturer pages,
  cited and dated. Without an official source, a value is used only when at least two independent credible
  sources agree; such entries are tagged "Dato non ufficiale" (unofficial data). Otherwise the camera shows
  "Dati sensore non disponibili" and the resolution stays manual. Nothing is estimated.
- nginx vhost template: `location = /fotocamere.json` and `location ~* ^/cam-img/[^/]+\.webp$` (long cache).
- Tests: `tests/v9j/test_v9j_cameras.py` (camera step, data rules, engine lines, CSP, accessibility),
  `tests/v9j/test_v9j1_fixes.py` (regressions of the fixes below), `tests/v9j/test_v9j2_text.py` (wording of
  the "Consigliato dal produttore" explanation), `tests/v9j/test_v9j_updater.py` (camera updater against a
  local fake RCE, no network), all run by `scripts/run-tests.sh`.

### Changed

- Format label "APS-C Fuji" renamed to "APS-C 1.5x" in all visible text. The internal format id stays
  `apsc-fuji`, so saved preferences and `lenses.json` keep working.
- The positive resolving-power verdict now reads "Consigliato dal produttore" (recommended by the manufacturer)
  instead of "Adatto", and only an official manufacturer source can give it. A DxOMark ratio above 85% no
  longer produces a positive verdict.
- Wording of the "Consigliato dal produttore" explanation in the "Potere risolvente" card when the chosen
  resolution is below the source threshold: the sentence "il consiglio del produttore vale a fortiori (regola di
  lettura dichiarata: il caso più esigente è già coperto dalla fonte)" is replaced by the plain
  "Se è consigliato per N MP, va bene anche per risoluzioni più basse.", where N is the threshold of the source
  (40 for the official Fujifilm 40 MP list). Text only; the verdict logic is unchanged.
- With a camera chosen, sensor format and resolution are locked everywhere in the page. To change them, use
  "Ricomincia" (also available in the camera card) and pick "Formato sensore".
- "Ricomincia" also clears the chosen camera and the resolution it filled in.
- Service worker cache renamed to `sensorlens-v9j-3`; `fotocamere.json` is precached and network-first,
  `cam-img/` is cache-first. Caches of older versions are deleted on activation.
- `tests/v9i/test_v9i_pwa.py` moved to `tests/v9j/test_v9j_pwa.py` and extended to `fotocamere.json`,
  `cam-img/` and the removal of the older `sensorlens-v9j-1` and `sensorlens-v9j-2` caches. `tests/v9g/test_v9g.py`: the obsolete "Adatto" check is replaced by the
  "Consigliato dal produttore" check, and both v9g tests use the "APS-C 1.5x" label.
- Page sources: `src/v9j/` (camera step module, CSS, build patch), `src/v9j1/` (fixes) and `src/v9j2/`
  (wording). All three builds are verifiable patches; from the 0.9.0 page they reproduce `site/index.html`
  byte for byte.

### Fixed

- Camera card showed "Dati sensore non disponibili" even when the sensor data was present.
- The lens step offered "Avanti: formato del sensore" although the format was already set by the camera, and
  the button scrolled to "Perché cambia" instead of the result.
- Cameras with a format the calculator does not handle no longer show an unrelated default format in the
  step summary.

### Unchanged

- Calculation engine `script_v8.js` (sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`);
  parity 23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8.
- No Lenstip data anywhere (page, data files, tests). A "suitable" criterion based on independent measurements
  stays on hold.
- CSP unchanged from 0.9.0: no new origins.

## [0.9.0] - 2026-11-16

First versioned release (internal name v9i). `site/index.html` sha256
`be710ff9e7b53226f4b20a28f8fc1add07fe036351063668148cf289836b3fba`.

### Added

- Full-frame equivalence calculator: equivalent focal length and aperture, crop factor, depth-of-field
  equivalence, formats from 1" to 6x6. Calculation engine `script_v8.js`
  (sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`); parity
  23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8.
- RCE Foto used-lens catalogue (about 1800 lenses) with shop links, brand filter and thumbnails, plus the origin
  server and nightly updater (catalogue, photos, plausibility checks, atomic writes, ALERT on failure).
- Lens resolving power only from official, dated manufacturer sources (table v1.0.0), otherwise
  "Dato non disponibile"; weekly source check that records candidates for review only.
- Installable web app (PWA): manifest with `display: standalone`, maskable icons, install screenshots, service
  worker with a versioned cache, network-first page and data, offline start.
- Guides (equivalent focal length and aperture, crop factor, resolving power) in a modal dialog, privacy page,
  SEO metadata, light/dark theme, AA contrast, keyboard access, reduced-motion support.
- Deployment templates: nginx vhost with a strict allowlist and security headers, systemd units and timers,
  optional DDNS updater.

### Fixed

- Frames in "Quanto campo vedi" and "Formato del sensore": formats larger than full frame (GFX, H6D, 6x6) share
  one scale, so 6x6 is no longer drawn smaller than H6D; frames are redrawn when the photo is resized.
- PWA manifest blocked by the page CSP: added `manifest-src 'self'` and `worker-src 'self'`.

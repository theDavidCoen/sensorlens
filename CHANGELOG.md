# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Internal names (v9e, v9g, v9i, ...) are kept in parentheses for reference.

## [Unreleased]

### Planned

- New first step: choose either a camera (from the RCE Foto used-camera catalogue, with photos and the same
  nightly update as the lenses) or a sensor format, then the lens as today.
- When a camera is chosen, the resolution field is filled in from that model; models without reliable data are
  flagged, never guessed. With a sensor format the resolution stays manual and optional.
- Rename "APS-C Fuji" (crop 1.5) to "APS-C 1.5x" everywhere.
- Label "Consigliato dal produttore" (recommended by the manufacturer) instead of "Adatto" where the verdict comes
  from an official manufacturer source.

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

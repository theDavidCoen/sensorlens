# src/: page sources

`site/index.html` is a single file (HTML + CSS + JS + images as data URIs). **It** is the reference version
(0.11.0, internal name v9j.3, sha256 `5b3eabc4c075ec455f69a62f91fad9c3bb9de05651abf45217027d7520d0dccb`).

This directory keeps the sources it was built from, so they can be read and modified:

| Directory | Contents |
| --- | --- |
| `v9e/` | Component base: `body.html`, `style.css`, `script_v8.js` (**calculation engine**, sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`, do not modify), `vis_v9e.js` (visual part), `assemble.py` -> `template_v9e.html`, `build_v9e.py` (embeds hero, logos, favicons, genre photos, resolving-power table; reads the table from `SENSORLENS_RP_DIR`, default `tools/resolving-power/`). |
| `patches/` | Later steps applied as patches to the assembled file: `replace-url.py` and `validate_seo.py` (v9f, public URL and SEO), `build_v9g.py` (guide in a modal dialog, privacy page; working directory from `SENSORLENS_BUILD_DIR`, public URL from `SITE_URL`), `build_v9i.py` (PWA, CSP `manifest-src`/`worker-src`, 6x6/H6D/GFX frames). |
| `v9j/` | 0.10.0 step 1: `v9j_module.js` (camera or format step, camera card, resolution filled in from the camera), `v9j.css`, `build_v9j.py` (patch on the 0.9.0 page: camera step, "APS-C 1.5x" label, "Consigliato dal produttore", embedded `site/fotocamere.json`). |
| `v9j1/` | 0.10.0 step 2: `v9j1_module.js` (replaces `v9j_module.js` in the page: camera card data, lens-step button and scroll, camera lock, "Ricomincia"), `v9j1_extra.css`, `build_v9j1.py`. |
| `v9j2/` | 0.10.0 step 3: `build_v9j2.py` (text only: "Se è consigliato per N MP, va bene anche per risoluzioni più basse." in the resolving-power card). |
| `v9j3/` | 0.11.0: `build_v9j3.py` (neutral format names, five new formats in the engine data table `F` and its aliases, guide and resolving-power format names, camera module tweaks for cameras without sizes in mm, embedded `site/fotocamere.json` of the camera updater 1.2). The `script_v8.js` formula is unchanged. Sources of the new formats: `docs/FORMATS.md`. |
| `icons/` | Favicon, maskable icon and hero generators. |

Known limits: the v9e -> v9i chain cannot be rebuilt from scratch with a single command. `build_v9e.py` still
expects files of the old working directory (`index.v3.html` for one photo), the v9f -> v9g and v9h steps were
not kept as separate scripts, and `build_v9i.py` starts from `index.v9h.html` (sha256 `9025bf0c...`), which is
not in this repository. From 0.10.0 on, the chain is reproducible from the 0.9.0 page: `src/v9j/build_v9j.py` then
`src/v9j1/build_v9j1.py`, then `src/v9j2/build_v9j2.py`, then `src/v9j3/build_v9j3.py` rebuild `site/index.html` byte for byte (`src/v9j/build_v9j.py` needs the 0.10.0 camera catalogue in `.build/fotocamere.v9j.json`) (commands in the README, section "Build"). Future changes are made as verifiable patches on `site/index.html` (in the style of
`build_v9i.py`: sha of the input file, replacements with an exact count, sha of the result), followed by the
full test suite. To deploy under another domain use `scripts/set-site-url.py` (see the README).

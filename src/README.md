# src/: page sources

`site/index.html` is a single file (HTML + CSS + JS + images as data URIs). **It** is the reference version
(2.0.0). The frozen 0.17.0 page (internal name v9o, sha256 `2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a`)
is the input of `v2/build_v2.py`.

This directory keeps the sources it was built from, so they can be read and modified:

| Directory | Contents |
| --- | --- |
| `v9e/` | Component base: `body.html`, `style.css`, `script_v8.js` (**calculation engine**, sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`, do not modify), `vis_v9e.js` (visual part), `assemble.py` -> `template_v9e.html`, `build_v9e.py` (embeds hero, logos, favicons, genre photos, resolving-power table; reads the table from `SENSORLENS_RP_DIR`, default `tools/resolving-power/`). |
| `patches/` | Later steps applied as patches to the assembled file: `replace-url.py` and `validate_seo.py` (v9f, public URL and SEO), `build_v9g.py` (guide in a modal dialog, privacy page; working directory from `SENSORLENS_BUILD_DIR`, public URL from `SITE_URL`), `build_v9i.py` (PWA, CSP `manifest-src`/`worker-src`, 6x6/H6D/GFX frames). |
| `v9j/` | 0.10.0 step 1: `v9j_module.js` (camera or format step, camera card, resolution filled in from the camera), `v9j.css`, `build_v9j.py` (patch on the 0.9.0 page: camera step, "APS-C 1.5x" label, "Consigliato dal produttore", embedded `site/fotocamere.json`). |
| `v9j1/` | 0.10.0 step 2: `v9j1_module.js` (replaces `v9j_module.js` in the page: camera card data, lens-step button and scroll, camera lock, "Ricomincia"), `v9j1_extra.css`, `build_v9j1.py`. |
| `v9j2/` | 0.10.0 step 3: `build_v9j2.py` (text only: "Se è consigliato per N MP, va bene anche per risoluzioni più basse." in the resolving-power card). |
| `v9j3/` | 0.11.0, first cut (deployed as v9j.3, sha256 `5b3eabc4...`): `build_v9j3.py` (neutral format names, five new formats in the engine data table `F` and its aliases, guide and resolving-power format names, camera module tweaks for cameras without sizes in mm, embedded camera catalogue of the camera updater 1.2, read from `.build/fotocamere.v9j3.json` when present). The `script_v8.js` formula is unchanged. Sources of the new formats: `docs/FORMATS.md`. |
| `v9j4/` | 0.11.0: `build_v9j4.py` (review fixes on the first cut: no 48x36 format, the Hasselblad H3DII-39 in 49x37 with a migration of the stored id `mf48`, short summary labels "MF 44×33", "MF 49×37", "MF 53×40", ellipsis as last resort in the summary strip, embedded `site/fotocamere.json` of the camera updater 1.3). Only the format data table `F` and the aliases of the engine copy change. |
| `v9l/` | 0.12.0: `build_v9l.py` (patch on the 0.11.0 page 942cc2d9...: mount filter, "Modifica" for the camera, zoom ring, depth-of-field photos and scene), `v9l.js`, `v9l.css`, `mountdb.json` (mount table embedded in the page). `mounts/`: scripts that build `mountdb.json` and `docs/mounts.json` (rules in `docs/MOUNTS.md`). `photos/`: scripts that fetch the Commons photos and their evidence (`docs/credits/commons/`) and build the scene images in `site/hero/`. |
| `v9l1/` | 0.12.0 (v9l.1): `build_v9l1.py` (patch on the first cut a6f967a8...: depth-of-field subject seen from behind, `hero/dof-scene-person.webp`; zoom ring only with a zoom lens; common blur factor above 40 px; subject distance up to 12 m). |
| `v9l2/` | 0.13.0 (v9l.2): `build_v9l2.py` (patch on 0.12.0 af8cb186...: no focal-length slider in the selected-lens card, zoom dialog), `v9l2.js`, `v9l2.css`. `photos/`: `fetch_large.py` (larger Commons thumbnails, licence check, evidence in `docs/credits/commons-large/`) and `make_large.py` (the `-2400`, `-1920` and `-1120` files in `site/hero/`). The lens card is changed by wrapping `buildLensCard` and `lensInfo`: the engine copy is not touched. |
| `v9m/` | 0.14.1 (v9m): `build_v9m.py` (patch on 0.13.0 edf059a4...: install invitation), `install.js`, `install.css`. 0.14.2: `build_v9m2.py` (favicon.ico link). 0.15.0: `build_v9m3.py` and `build_seo.py` (canonical public URL `https://www.sensorlens.it/`, see `site_url.py`). The engine copy is not touched. |
| `v9n/` | 0.16.0: `build_v9n.py` (patch on 0.15.0 3e79e7c9...: OpticalLimits judgement from `data/opticallimits_verdicts.json`, logo inlined from `site/img/opticallimits-logo.png`), `v9n.js`, `v9n.css`. The lens card is changed by wrapping `buildLensCard`. The engine copy is not touched. |
| `v9o/` | 0.17.0: `build_v9o.py` (patch on 0.16.0 a2b64058...: the same judgement inside the quick result, brand logos filtered by the chosen lens mount), `v9o.js`, `v9o.css`. `buildLensCard` and `dropLens` are wrapped. The engine copy is not touched. Output is the frozen page `2dcbf483...`, not the live `site/index.html`. |
| `v2/` | 2.1.0: `build_v2.py` (phone interface on the frozen 0.17.0 page), `logic.js` (crop, coverage, EXIF match, kit, theme), `quiz.js`, `app.js`, `v2.css`. Active when `html.sl2` is set: `?mobile=1`, a viewport up to 820px, or a standalone display mode with a coarse pointer. `?mobile=0` forces the classic page. The engine copy is not touched. |
| `icons/` | Favicon, maskable icon and hero generators. |

Known limits: the v9e -> v9i chain cannot be rebuilt from scratch with a single command. `build_v9e.py` still
expects files of the old working directory (`index.v3.html` for one photo), the v9f -> v9g and v9h steps were
not kept as separate scripts, and `build_v9i.py` starts from `index.v9h.html` (sha256 `9025bf0c...`), which is
not in this repository. From 0.10.0 on, the chain is reproducible from the 0.9.0 page: `src/v9j/build_v9j.py` then
`src/v9j1/build_v9j1.py`, then `src/v9j2/build_v9j2.py`, then `src/v9j3/build_v9j3.py`, then `src/v9j4/build_v9j4.py`, then `src/v9l/build_v9l.py`, then `src/v9l1/build_v9l1.py`, then `src/v9l2/build_v9l2.py`, then `src/v9m/build_v9m.py`, then `src/v9m/build_v9m2.py`, then `src/v9m/build_v9m3.py`, then `src/v9n/build_v9n.py`, then `src/v9o/build_v9o.py`, then `src/v2/build_v2.py` rebuild `site/index.html` byte for byte (`src/v9j/build_v9j.py` and `src/v9j3/build_v9j3.py` need the historical camera catalogues in `.build/fotocamere.v9j.json` and `.build/fotocamere.v9j3.json`; `src/v9m/build_seo.py` updates the other served SEO files) (commands in the README, section "Build"). Future changes are made as verifiable patches on `site/index.html` (in the style of
`build_v9i.py`: sha of the input file, replacements with an exact count, sha of the result), followed by the
full test suite. To deploy under another domain use `scripts/set-site-url.py` (see the README).

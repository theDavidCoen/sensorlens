# src/: page sources

`site/index.html` is a single file (HTML + CSS + JS + images as data URIs). **It** is the reference version
(0.9.0, internal name v9i, sha256 `be710ff9e7b53226f4b20a28f8fc1add07fe036351063668148cf289836b3fba`).

This directory keeps the sources it was built from, so they can be read and modified:

| Directory | Contents |
| --- | --- |
| `v9e/` | Component base: `body.html`, `style.css`, `script_v8.js` (**calculation engine**, sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`, do not modify), `vis_v9e.js` (visual part), `assemble.py` -> `template_v9e.html`, `build_v9e.py` (embeds hero, logos, favicons, genre photos, resolving-power table; reads the table from `SENSORLENS_RP_DIR`, default `tools/resolving-power/`). |
| `patches/` | Later steps applied as patches to the assembled file: `replace-url.py` and `validate_seo.py` (v9f, public URL and SEO), `build_v9g.py` (guide in a modal dialog, privacy page; working directory from `SENSORLENS_BUILD_DIR`, public URL from `SITE_URL`), `build_v9i.py` (PWA, CSP `manifest-src`/`worker-src`, 6x6/H6D/GFX frames). |
| `icons/` | Favicon, maskable icon and hero generators. |

Known limits: the v9e -> v9i chain cannot be rebuilt from scratch with a single command. `build_v9e.py` still
expects files of the old working directory (`index.v3.html` for one photo), the v9f -> v9g and v9h steps were
not kept as separate scripts, and `build_v9i.py` starts from `index.v9h.html` (sha256 `9025bf0c...`), which is
not in this repository. Future changes are made as verifiable patches on `site/index.html` (in the style of
`build_v9i.py`: sha of the input file, replacements with an exact count, sha of the result), followed by the
full test suite. To deploy under another domain use `scripts/set-site-url.py` (see the README).

# SEO metadata

Metadata of `site/index.html` (introduced in v9f, unchanged in 0.9.0). The calculation engine is not
affected (`script_v8.js`, sha `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`).

## Public URL

The page carries its absolute public URL in: `canonical`, `og:url`, `hreflang`, JSON-LD (`url` and `image`),
`twitter:image`, `og:image`, the manifest (`id`, `start_url`, `scope`), `robots.txt` and `sitemap.xml`.
To deploy under your own domain, run:

```bash
python3 scripts/set-site-url.py https://sensorlens.example.org/ --dry-run
python3 scripts/set-site-url.py https://sensorlens.example.org/
```

The script requires `https://`, refuses localhost and private addresses, adds the trailing slash and
replaces the current URL (read from `site/manifest.webmanifest`) in every file listed above. Never point
`canonical` or `og:url` at a private network address.

## Page metadata

| Field | Value |
| --- | --- |
| `lang` | `it` |
| `<title>` | `SensorLens: calcolatore focale equivalente e crop factor` (56 characters, at most 60) |
| meta description | `Calcola la focale equivalente e il fattore di crop tra APS-C, full frame e altri formati. Confronta l'inquadratura e consulta le guide, con fonti citate.` (153 characters, target 140 to 160) |
| `robots` | `index,follow` |
| `canonical` | the public URL |
| `hreflang` | `it` and `x-default` on the same URL (single language) |
| `theme-color` | light `#F4F1FA`, dark `#0B1226` |
| Open Graph | `og:type=website`, title, description, url, image 1200x630 (JPEG crop of the hero, descriptive alt), `og:locale=it_IT`, `og:site_name=SensorLens` |
| Twitter | `summary_large_image`, same title, description, image and alt |
| JSON-LD | `WebApplication` + `SoftwareApplication`: `applicationCategory=MultimediaApplication`, free `offers` (`price: 0`, `priceCurrency: EUR`), `inLanguage: it`, `author` (the site owner, a `Person`), `isAccessibleForFree: true`. **No** `aggregateRating` and no reviews. |
| Favicon / apple-touch-icon | data URIs in the page |
| `manifest.webmanifest` | icons 192 and 512, maskable icons, screenshots |
| `h1` | a single one: "Trova il tuo equivalente perfetto" |

### FAQPage and BreadcrumbList: not used

- **FAQPage.** Google requires questions and answers to be visible on the page. The guides have declarative
  titles, not questions. No Q&A is invented.
- **BreadcrumbList.** Single page without a visible navigation path: a one-item breadcrumb adds nothing.

## CSP and JSON-LD

The page CSP (meta) is:

```
default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; manifest-src 'self'; worker-src 'self'
```

JSON-LD sits in `<script type="application/ld+json">`, a data block that modern browsers do not execute, so
it is not subject to `script-src`. The Open Graph image is only a URL in the metadata (crawlers fetch it,
the page does not), so `img-src 'self' data:` is enough.

## Related files

| File | Role |
| --- | --- |
| `site/hero/og-1200x630.jpg` | Open Graph image 1200x630, crop of the 3840x2160 hero |
| `site/manifest.webmanifest` | web app manifest, `lang=it` |
| `site/icon-192.png`, `site/icon-512.png` | icons from the existing favicon |
| `site/robots.txt` | `Allow: /` and `Sitemap:` |
| `site/sitemap.xml` | a single URL plus the privacy page (no invented `lastmod`) |

`robots.txt` and `sitemap.xml` must be served at the root of the public host, which the nginx vhost does.

## Checks

`src/patches/validate_seo.py` is the historical v9f validator (title and description length, JSON-LD
fields, no invented ratings, no private address in the metadata, CSP, single `h1`). The current checks
run in `tests/v9g/test_v9g.py` as part of `scripts/run-tests.sh`.

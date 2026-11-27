#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validazione locale dei metadata SEO della v9f (parser JSON-LD + lunghezze)."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def _is_lan(s: str) -> bool:
    try:
        ip = ipaddress.ip_address(s)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local
V9F = ROOT / "index.v9f.html"
V9E = ROOT / "index.v9e.html"
PLACEHOLDER = "https://SENSORLENS_URL/"
CSP = (
    "default-src 'none'; img-src 'self' data:; "
    "style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'"
)
ENGINE = "f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee"
TITLE_MAX = 60
DESC_MIN, DESC_MAX = 140, 160

FAIL: list[str] = []
OK: list[str] = []


def chk(name: str, cond, info=None) -> None:
    if cond:
        OK.append(name)
    else:
        FAIL.append(f"{name}: {info}")
        print("FAIL", name, info)


def main() -> int:
    html = V9F.read_text()
    v9e = V9E.read_text()
    head = html[: html.find("</head>") + 7]

    chk("v9e sha invariato",
        hashlib.sha256(V9E.read_bytes()).hexdigest()
        == "fe8874fb8ceb6d870d0d9ec9b3f6983c37ef32371456a642af70325a55e3e969")
    engine = ROOT / "tools" / "v9e" / "script_v8.js"
    chk("motore script_v8 invariato",
        engine.exists() and hashlib.sha256(engine.read_bytes()).hexdigest() == ENGINE,
        hashlib.sha256(engine.read_bytes()).hexdigest() if engine.exists() else "missing")

    chk("corpo identico alla v9e",
        v9e[v9e.find("</head>"):] == html[html.find("</head>"):])
    chk("CSP invariata", CSP in head and html.count(CSP) == 1)
    chk("nessun unsafe-eval / CSP allentata",
        "unsafe-eval" not in head and head.count("unsafe-inline") == 2)  # style-src + script-src, already in v9e
    chk("lang=it", '<html lang="it">' in html[:200])

    title_m = re.search(r"<title>([^<]+)</title>", html)
    title = title_m.group(1) if title_m else ""
    chk(f"title unico ≤{TITLE_MAX}", title_m and html.count("<title>") == 1 and 1 <= len(title) <= TITLE_MAX,
        f"len={len(title)!r} {title!r}")
    for kw in ("SensorLens", "calcolatore", "focale equivalente", "crop factor"):
        chk(f"title contiene «{kw}»", kw.lower() in title.lower(), title)

    descs = re.findall(r'<meta name="description" content="([^"]*)"', html)
    desc = descs[0] if descs else ""
    chk("una sola meta description", len(descs) == 1, descs)
    chk(f"description {DESC_MIN}-{DESC_MAX}", DESC_MIN <= len(desc) <= DESC_MAX, f"len={len(desc)} {desc}")
    for kw in ("APS-C", "full frame", "focale equivalente", "fattore di crop"):
        chk(f"description contiene «{kw}»", kw.lower() in desc.lower(), desc)

    chk("robots index,follow", 'name="robots" content="index,follow"' in head)
    chk("canonical = segnaposto", f'<link rel="canonical" href="{PLACEHOLDER}">' in head)
    chk("hreflang it", f'<link rel="alternate" hreflang="it" href="{PLACEHOLDER}">' in head)
    chk("hreflang x-default", f'<link rel="alternate" hreflang="x-default" href="{PLACEHOLDER}">' in head)
    chk("og:type website", 'property="og:type" content="website"' in head)
    chk("og:title", f'property="og:title" content="{title}"' in head)
    chk("og:description", f'property="og:description" content="{desc}"' in head)
    chk("og:url = segnaposto", f'property="og:url" content="{PLACEHOLDER}"' in head)
    chk("og:image 1200x630 path", f'property="og:image" content="{PLACEHOLDER}hero/og-1200x630.jpg"' in head)
    chk("og:image:width 1200", 'property="og:image:width" content="1200"' in head)
    chk("og:image:height 630", 'property="og:image:height" content="630"' in head)
    chk("og:image:alt presente", "og:image:alt" in head and "Obiettivo fotografico" in head)
    chk("og:locale it_IT", 'property="og:locale" content="it_IT"' in head)
    chk("og:site_name SensorLens", 'property="og:site_name" content="SensorLens"' in head)
    chk("twitter:card summary_large_image", 'name="twitter:card" content="summary_large_image"' in head)
    chk("theme-color light", 'name="theme-color" content="#F4F1FA" media="(prefers-color-scheme: light)"' in head)
    chk("theme-color dark", 'name="theme-color" content="#0B1226" media="(prefers-color-scheme: dark)"' in head)
    chk("manifest link", 'rel="manifest" href="manifest.webmanifest"' in head)
    chk("favicon e apple-touch restano",
        'rel="icon" type="image/svg+xml"' in head and 'rel="apple-touch-icon"' in head
        and 'rel="icon" href="favicon.ico"' in head)

    # LAN must not appear in head / seo files
    seo_files = [
        V9F,
        ROOT / "robots.txt",
        ROOT / "sitemap.xml",
        ROOT / "manifest.webmanifest",
        Path(__file__).parent / "robots.txt",
        Path(__file__).parent / "sitemap.xml",
        Path(__file__).parent / "manifest.webmanifest",
        Path(__file__).parent / "SITE_URL.txt",
    ]
    for p in seo_files:
        txt = p.read_text()
        lan = [ip for ip in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", txt)
               if _is_lan(ip)]
        chk(f"no private/loopback address in {p.name}",
            not lan and "localhost" not in txt.lower().replace("non usare localhost", ""),
            lan or "localhost")

    chk("un solo h1", html.count("<h1") == 1 and "Trova il tuo" in html)
    chk("nessun FAQPage inventato", "FAQPage" not in html)
    chk("nessun BreadcrumbList inventato", "BreadcrumbList" not in html)

    # JSON-LD
    blocks = re.findall(
        r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S
    )
    chk("un blocco JSON-LD", len(blocks) == 1, len(blocks))
    data = None
    if blocks:
        try:
            data = json.loads(blocks[0])
            chk("JSON-LD è JSON valido (parser locale)", True)
        except json.JSONDecodeError as e:
            chk("JSON-LD è JSON valido (parser locale)", False, e)
    if data is not None:
        types = data.get("@type")
        if isinstance(types, str):
            types = [types]
        chk("JSON-LD @type WebApplication+SoftwareApplication",
            isinstance(types, list)
            and "WebApplication" in types
            and "SoftwareApplication" in types,
            types)
        chk("JSON-LD name SensorLens", data.get("name") == "SensorLens")
        chk("JSON-LD url segnaposto", data.get("url") == PLACEHOLDER)
        chk("JSON-LD description = meta", data.get("description") == desc)
        chk("JSON-LD applicationCategory", data.get("applicationCategory") == "MultimediaApplication")
        offers = data.get("offers") or {}
        chk("JSON-LD offers gratuiti",
            offers.get("@type") == "Offer"
            and str(offers.get("price")) == "0"
            and offers.get("priceCurrency") == "EUR",
            offers)
        chk("JSON-LD inLanguage it", data.get("inLanguage") == "it")
        author = data.get("author") or {}
        chk("JSON-LD author is a named Person",
            author.get("@type") == "Person" and bool(author.get("name")),
            author)
        chk("JSON-LD niente aggregateRating/review",
            "aggregateRating" not in data
            and "review" not in data
            and "reviewCount" not in json.dumps(data)
            and "ratingValue" not in json.dumps(data),
            list(data))
        chk("JSON-LD isAccessibleForFree", data.get("isAccessibleForFree") is True)

    # assets
    og = ROOT / "hero" / "og-1200x630.jpg"
    chk("og image esiste", og.is_file(), og)
    if og.is_file():
        im = Image.open(og)
        chk("og image 1200×630 JPEG", im.size == (1200, 630) and im.format == "JPEG",
            (im.size, im.format))
    for name, size in (("icon-192.png", (192, 192)), ("icon-512.png", (512, 512))):
        p = ROOT / name
        chk(f"{name} esiste", p.is_file())
        if p.is_file():
            im = Image.open(p)
            chk(f"{name} {size[0]}×{size[1]}", im.size == size, im.size)
    man = json.loads((ROOT / "manifest.webmanifest").read_text())
    chk("manifest lang=it name=SensorLens", man.get("lang") == "it" and man.get("name") == "SensorLens")
    chk("manifest start_url/scope segnaposto",
        man.get("start_url") == PLACEHOLDER and man.get("scope") == PLACEHOLDER, man)
    robots = (ROOT / "robots.txt").read_text()
    chk("robots Allow e Sitemap", "Allow: /" in robots and f"Sitemap: {PLACEHOLDER}sitemap.xml" in robots)
    sm = (ROOT / "sitemap.xml").read_text()
    chk("sitemap loc = segnaposto", f"<loc>{PLACEHOLDER}</loc>" in sm)
    chk("sitemap niente lastmod inventato", "<lastmod>" not in sm)

    print(f"\nPASS {len(OK)}  FAIL {len(FAIL)}")
    for f in FAIL:
        print(" -", f)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())

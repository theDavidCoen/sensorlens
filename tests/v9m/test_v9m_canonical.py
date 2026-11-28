#!/usr/bin/env python3
"""0.15.0 (v9m): canonical public URL https://www.sensorlens.it/ in served SEO metadata."""
import hashlib
import json
import os
import re
import subprocess
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SITE = os.path.join(REPO, "site")
BASE = "https://www.sensorlens.it/"
OLD = "https://sensorlens.davidcoen.it/"
OK, FAIL = [], []


def chk(name, cond, info=""):
    (OK if cond else FAIL).append(name if cond else f"{name}: {info}")
    print(("ok  " if cond else "FAIL"), name, "" if cond else info)


H = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
head = H[H.find("<head>") : H.find("</head>") + 7]

chk("index: canonical", f'<link rel="canonical" href="{BASE}">' in head)
chk("index: hreflang it", f'<link rel="alternate" hreflang="it" href="{BASE}">' in head)
chk("index: hreflang x-default", f'<link rel="alternate" hreflang="x-default" href="{BASE}">' in head)
chk("index: og:url", f'property="og:url" content="{BASE}"' in head)
chk("index: og:image on canonical host", f'property="og:image" content="{BASE}hero/og-1200x630.jpg"' in head)
chk("index: twitter:image on canonical host", f'name="twitter:image" content="{BASE}hero/og-1200x630.jpg"' in head)
chk("index: no old host in head", OLD not in head)
seo_head = re.sub(
    r"info@davidcoen\.it|https://davidcoen\.it/",
    "",
    head,
)
chk("index: no old sensorlens host in SEO head", OLD not in seo_head)

blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', H, re.S)
chk("index: one JSON-LD block", len(blocks) == 1, len(blocks))
if blocks:
    data = json.loads(blocks[0])
    chk("JSON-LD url", data.get("url") == BASE)
    chk("JSON-LD image", data.get("image") == f"{BASE}hero/og-1200x630.jpg")
    chk("JSON-LD no old host", OLD not in json.dumps(data))

PV = open(os.path.join(SITE, "privacy-cookie.html"), encoding="utf-8").read()
pv_head = PV[: PV.find("</head>") + 7]
chk(
    "privacy: canonical",
    f'<link rel="canonical" href="{BASE}privacy-cookie.html">' in pv_head,
)
chk("privacy: no old sensorlens host in head", OLD not in pv_head)

rob = open(os.path.join(SITE, "robots.txt"), encoding="utf-8").read()
chk("robots: Sitemap", f"Sitemap: {BASE}sitemap.xml" in rob)
chk("robots: no old host", OLD not in rob)

sm = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read()
chk("sitemap: no old host", OLD not in sm)
root = ET.fromstring(sm)
ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
locs = [e.text for e in root.findall("sm:url/sm:loc", ns)]
chk("sitemap: home loc", BASE in locs, locs)
chk(
    "sitemap: privacy loc",
    f"{BASE}privacy-cookie.html" in locs,
    locs,
)

with open(os.path.join(SITE, "manifest.webmanifest"), encoding="utf-8") as f:
    man = json.load(f)
for key in ("id", "start_url", "scope"):
    val = man.get(key)
    chk(f"manifest: {key} relative", val == "/", val)
    chk(f"manifest: {key} not absolute URL", not (isinstance(val, str) and val.startswith("https://")), val)
chk("manifest: no old host", OLD not in json.dumps(man))

sw = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read()
chk("SW cache sensorlens-v9m-7", 'const VERSION = "sensorlens-v9m-7";' in sw)

V9M2_SHA = "efe4d0b9f8b4b4c23335ec5ba74dc58d5a3b232d984e0e1bf0aeffaae00925ac"
V9M3_SHA = "3e79e7c947d35992396415f06f7d43a76e002b62a6278105a2bc4cef9c5cd7e9"
page15 = subprocess.run(
    ["git", "-C", REPO, "show", "34e8aa17:site/index.html"],
    capture_output=True,
    check=True,
).stdout
chk(
    "0.15.0 site/index.html sha256 (frozen)",
    hashlib.sha256(page15).hexdigest() == V9M3_SHA,
    hashlib.sha256(page15).hexdigest()[:16],
)

B = tempfile.mkdtemp(prefix="sl-can-")
try:
    v9m2_text = page15.decode("utf-8").replace(BASE, OLD)
    chk("v9m2 input sha", hashlib.sha256(v9m2_text.encode()).hexdigest() == V9M2_SHA)
    open(os.path.join(B, "index.v9m2.html"), "w", encoding="utf-8").write(v9m2_text)
    _r = subprocess.run(
        [sys.executable, os.path.join(REPO, "src", "v9m", "build_v9m3.py")],
        env=dict(os.environ, SENSORLENS_BUILD_DIR=B),
        capture_output=True,
        text=True,
    )
    built = (
        open(os.path.join(B, "index.v9m3.html"), "rb").read()
        if _r.returncode == 0 and os.path.isfile(os.path.join(B, "index.v9m3.html"))
        else b""
    )
    chk(
        "build: src/v9m/build_v9m3.py reproduces the 0.15.0 page byte for byte",
        _r.returncode == 0 and built == page15,
        _r.stderr[-300:] if _r.returncode else (len(built), len(page15)),
    )

    _r2 = subprocess.run(
        [sys.executable, os.path.join(REPO, "src", "v9m", "build_seo.py")],
        capture_output=True,
        text=True,
    )
    chk(
        "build: src/v9m/build_seo.py idempotent on site/",
        _r2.returncode == 0 and "already canonical" in _r2.stdout,
        _r2.stdout,
    )
finally:
    shutil.rmtree(B, True)

print("\n", len(OK), "ok,", len(FAIL), "fail")
for f in FAIL:
    print(" ", f)
sys.exit(1 if FAIL else 0)
#!/usr/bin/env python3
"""Point a SensorLens instance at your own public URL.

The site needs its absolute public URL in a few places (canonical link, og:url,
og:image, JSON-LD, manifest id/start_url/scope, robots.txt, sitemap.xml).
This script replaces the current URL (read from site/manifest.webmanifest "id")
with yours in every file of site/ that contains it.

Usage:
    python3 scripts/set-site-url.py https://sensorlens.example.org/ [--dry-run]

Only https URLs with a public host name are accepted. The calculation engine is
not touched. Note: site/index.html changes, so its sha256 differs from the
reference value in README.md and CHANGELOG.md.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

SITE = Path(__file__).resolve().parents[1] / "site"
FILES = ["index.html", "privacy-cookie.html", "manifest.webmanifest", "robots.txt", "sitemap.xml"]


def normalize(url: str) -> str:
    url = url.strip()
    if not url.startswith("https://"):
        sys.exit("the URL must start with https://")
    host = (urlparse(url).hostname or "").lower()
    if not host or host == "localhost" or host.endswith(".localhost"):
        sys.exit("use a public host name, not localhost")
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        ip = None
    if ip is not None and (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified):
        sys.exit(f"use a public host name, not a private address ({host})")
    return url if url.endswith("/") else url + "/"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="public URL of your instance, for example https://sensorlens.example.org/")
    ap.add_argument("--dry-run", action="store_true", help="show the replacements without writing")
    a = ap.parse_args()
    new = normalize(a.url)
    old = json.loads((SITE / "manifest.webmanifest").read_text(encoding="utf-8"))["id"]
    if old == new:
        print("already set:", new)
        return 0
    for name in FILES:
        p = SITE / name
        t = p.read_text(encoding="utf-8")
        n = t.count(old)
        print(f"{name}: {n} replacement(s)")
        if n and not a.dry_run:
            p.write_text(t.replace(old, new), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

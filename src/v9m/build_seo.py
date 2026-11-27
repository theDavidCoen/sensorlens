#!/usr/bin/env python3
"""Apply the canonical public URL to static SEO files under site/ (0.15.0).

Reads each listed file from $SENSORLENS_SITE_DIR (default: repo site/), replaces
the previous deployment host with https://www.sensorlens.it/, and writes back.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import json

from site_url import NEW_BASE, OLD_BASE

SITE = Path(os.environ.get("SENSORLENS_SITE_DIR") or REPO / "site")
MANIFEST = "manifest.webmanifest"
FILES = (
    MANIFEST,
    "robots.txt",
    "sitemap.xml",
    "privacy-cookie.html",
)
MANIFEST_SCOPE_KEYS = ("id", "start_url", "scope")


def apply(text: str) -> tuple[str, int]:
    n = text.count(OLD_BASE)
    if n == 0:
        return text, 0
    return text.replace(OLD_BASE, NEW_BASE), n


def relative_manifest_scope(text: str) -> tuple[str, bool]:
    data = json.loads(text)
    dirty = False
    for key in MANIFEST_SCOPE_KEYS:
        if data.get(key) != "/":
            data[key] = "/"
            dirty = True
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n", dirty


def main() -> int:
    changed = 0
    for name in FILES:
        path = SITE / name
        if not path.is_file():
            print(f"missing {path}")
            return 1
        text = path.read_text(encoding="utf-8")
        if name == MANIFEST:
            new, n = apply(text)
            if n:
                print(f"{name}: {n} URL replacement(s)")
            new, rel = relative_manifest_scope(new if n else text)
            if n or rel:
                path.write_text(new, encoding="utf-8")
                changed += 1
            else:
                print(f"{name}: ok")
            continue
        new, n = apply(text)
        if n:
            print(f"{name}: {n} replacement(s)")
            path.write_text(new, encoding="utf-8")
            changed += 1
        else:
            print(f"{name}: ok")
    for name in FILES:
        if OLD_BASE in (SITE / name).read_text(encoding="utf-8"):
            print(f"{name}: still contains old URL")
            return 1
    print(f"done ({changed} file(s) updated)" if changed else "already canonical")
    return 0


if __name__ == "__main__":
  raise SystemExit(main())
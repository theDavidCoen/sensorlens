#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sostituisce il segnaposto https://SENSORLENS_URL/ con l'URL pubblico definitivo.

Uso:
    python3 tools/v9f/replace-url.py https://www.esempio.it/
    python3 tools/v9f/replace-url.py https://www.esempio.it/obiettivi/

Richiede https. Rifiuta indirizzi LAN e localhost. Aggiunge la barra finale
se manca, così i percorsi delle risorse (hero/og-1200x630.jpg) restano corretti.

Eseguire sulla copia da pubblicare, non è necessario toccare questo script
prima: il segnaposto è lo stesso token in tutti i file elencati sotto.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

TOKEN = "https://SENSORLENS_URL/"
TOKEN_BARE = "https://SENSORLENS_URL"  # senza barra, per sicurezza

ROOT = Path(__file__).resolve().parents[2]  # equivalenza-ff/
TOOLS = Path(__file__).resolve().parent

FILES = [
    ROOT / "index.v9f.html",
    ROOT / "manifest.webmanifest",
    ROOT / "robots.txt",
    ROOT / "sitemap.xml",
    TOOLS / "manifest.webmanifest",
    TOOLS / "robots.txt",
    TOOLS / "sitemap.xml",
    TOOLS / "SITE_URL.txt",
]


def normalize(url: str) -> str:
    url = url.strip()
    if not url.startswith("https://"):
        sys.exit("Serve un URL che inizi con https://")
    # host check: no localhost, no private/loopback/link-local addresses
    from urllib.parse import urlparse
    host = (urlparse(url).hostname or "").lower()
    if not host:
        sys.exit("URL senza host")
    if host == "localhost" or host.endswith(".localhost") or host == "sensorlens_url":
        sys.exit("Non usare localhost né lasciare il segnaposto")
    import ipaddress
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        ip = None
    if ip is not None and (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified):
        sys.exit(f"Non usare un indirizzo LAN ({host})")
    if ":" in host:  # IPv6
        if host in ("::1",) or host.startswith("fc") or host.startswith("fd") or host.startswith("fe80"):
            sys.exit(f"Non usare un indirizzo LAN ({host})")
    if not url.endswith("/"):
        url += "/"
    return url


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url", help="URL pubblico definitivo, con o senza barra finale")
    ap.add_argument("--dry-run", action="store_true", help="mostra le sostituzioni senza scrivere")
    args = ap.parse_args()
    dest = normalize(args.url)
    if dest == TOKEN:
        sys.exit("L'URL coincide ancora con il segnaposto")
    print(f"Segnaposto: {TOKEN}")
    print(f"Destinazione: {dest}")
    changed = 0
    for path in FILES:
        if not path.exists():
            print(f"  (assente) {path}")
            continue
        text = path.read_text()
        n = text.count(TOKEN) + (text.count(TOKEN_BARE) - text.count(TOKEN))
        # Replace TOKEN first (with slash), then any leftover bare token
        new = text.replace(TOKEN, dest)
        # leftover bare: only if followed by end or a non-path char; avoid double-replacing
        if TOKEN_BARE in new:
            # after TOKEN replace, remaining bare ones
            new2 = new.replace(TOKEN_BARE, dest.rstrip("/"))
            new = new2
        if new == text:
            print(f"  (invariato) {path}")
            continue
        count = text.count(TOKEN) + text.replace(TOKEN, "").count(TOKEN_BARE)
        print(f"  {path.relative_to(ROOT)}: {count} sostituzioni")
        if not args.dry_run:
            path.write_text(new)
        changed += 1
    if args.dry_run:
        print("Dry-run: nessun file scritto.")
    else:
        print(f"Aggiornati {changed} file.")
        print("Verifica canonical, og:url e sitemap prima di pubblicare.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

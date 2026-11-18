#!/usr/bin/env python3
"""Stampa N con foto / N totali (e i file in lens-img/)."""
import json, os, sys
from pathlib import Path

def default_site():
    """Cartella del sito (<DOCROOT>/<SITE_DIR>): argomento o $SENSORLENS_SITE."""
    v = os.environ.get("SENSORLENS_SITE")
    if v:
        return Path(v)
    sys.exit("uso: conta-foto.py <DOCROOT>/<SITE_DIR>  (oppure SENSORLENS_SITE=...)")

site = Path(sys.argv[1]) if len(sys.argv) > 1 else default_site()
p = site / "lenses.json"
d = json.loads(p.read_text())
ls = d.get("lenses") or []
n = sum(1 for L in ls if isinstance(L, dict) and L.get("img"))
dest = site / "lens-img"
nf = len([f for f in os.listdir(dest) if f.endswith(".webp")]) if dest.is_dir() else 0
print(f"{n} con foto / {len(ls)} totali")
print(f"{nf} file WebP in lens-img/")

#!/usr/bin/env python3
"""Mount table of the page (src/v9l/mountdb.json, embedded as #mountdb) and per-camera evidence (docs/mounts.json).
Rule: a body gets a mount only when its product family is in the SYS table of mounts_rules.py (native mounts, no
adapters; a body not in the table gets no filter). On top of that, the mount line is searched in the official
spec page already used for the sensor (field "src" of site/fotocamere.json): "scheda ufficiale" when found,
"linea di prodotto" otherwise.
Input: site/fotocamere.json, $SENSORLENS_MOUNT_HITS (output of mount_evidence.py, default .build/mount-hits.json)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
from mounts_rules import SYS, SIGN, rule
SIGN.update({"nikon-z": r"Z\s*mount|Z\s*マウント|Z-mount|Nikon Z", "pentax-q": r"Q[\s-]*mount|Qマウント", "leica-m": r"Leica[ -]M|M[- ]bayonet|M-Bajonett|Leica M"})
cams = json.load(open(os.path.join(REPO, "site", "fotocamere.json"), encoding="utf-8"))["cameras"]
H = json.load(open(os.environ.get("SENSORLENS_MOUNT_HITS") or os.path.join(REPO, ".build", "mount-hits.json"), encoding="utf-8"))
cl = lambda h: re.sub(r"\s*\|\s*", " ", h).replace("\xa0", " ").strip()
rows, table = [], {}
for c in cams:
    sid = rule(c["id"], c["n"], c["k"])
    hits = [cl(h) for h in H.get(c["id"], {}).get("hits", [])]
    q = next((h for h in hits if sid and re.search(SIGN[sid], h, re.I)), "")
    ev = "scheda ufficiale" if q else "linea di prodotto"
    if sid:
        table[c["id"]] = sid
    rows.append({"id": c["id"], "name": c["n"], "system": sid, "mount": SYS[sid][0] if sid else None,
                 "native_lens_mounts": SYS[sid][1] if sid else [], "evidence": ev, "src": c.get("src", ""), "quote": q[:220]})
systems = {k: {"l": v[0], "m": v[1], "n": v[2]} for k, v in SYS.items() if k in set(table.values())}
page = {"version": "1.0.0", "updated_at": "2026-11-23", "rule": "attacco nativo per famiglia di prodotto; nessun adattatore; corpo non in tabella = nessun filtro",
        "systems": systems, "cameras": dict(sorted(table.items()))}
json.dump(page, open(os.path.join(HERE, "..", "mountdb.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump(rows, open(os.path.join(REPO, "docs", "mounts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
n_off = sum(r["evidence"] == "scheda ufficiale" for r in rows if r["system"])
print(len(table), "bodies with a mount;", n_off, "with the official spec line;", len(rows) - len(table), "without a mount")
for r in rows:
    if r["system"] and r["evidence"] != "scheda ufficiale": print("  product line only:", r["id"], r["mount"], r["src"][:80])

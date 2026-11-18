#!/usr/bin/env python3
"""v9j.2 = v9j.1 (live, 801bb492…) + testo della riga «Consigliato dal produttore»
quando la risoluzione è sotto la soglia della fonte. Motore (script_v8) invariato.

Input:  $SENSORLENS_BUILD_DIR/index.v9j1.html (output of src/v9j1/build_v9j1.py, sha256 801bb492...).
Output: $SENSORLENS_BUILD_DIR/index.v9j2.html = site/index.html of 0.10.0 (sha256 c2f7afbe...)."""
import hashlib, os
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
src_path = os.path.join(ROOT, "index.v9j1.html")
src = open(src_path, encoding="utf-8").read()
sha = hashlib.sha256(src.encode()).hexdigest()
assert sha.startswith("801bb4925b049227"), sha
OLD = (
    "L'ottica figura nell'elenco ufficiale Fujifilm per i sensori APS-C da 40,2 MP. "
    "La risoluzione scelta è inferiore a 40 MP: il consiglio del produttore vale a fortiori "
    "(regola di lettura dichiarata: il caso più esigente è già coperto dalla fonte). "
    "Non è una misura aggiuntiva."
)
NEW = (
    "L'ottica figura nell'elenco ufficiale Fujifilm per i sensori APS-C da 40,2 MP. "
    'La risoluzione scelta è inferiore a "+String(FUJI_MIN).replace(".",",")+" MP. '
    'Se è consigliato per "+String(FUJI_MIN).replace(".",",")+" MP, va bene anche per risoluzioni più basse. '
    "Non è una misura aggiuntiva."
)
assert src.count(OLD) == 1, src.count(OLD)
out = src.replace(OLD, NEW)
assert "fortiori" not in out
assert "caso più esigente è già coperto dalla fonte" not in out
assert 'Se è consigliato per "+String(FUJI_MIN).replace(".",",")+" MP, va bene anche per risoluzioni più basse.' in out
dst = os.path.join(ROOT, "index.v9j2.html")
open(dst, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))

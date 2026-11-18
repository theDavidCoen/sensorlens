#!/usr/bin/env python3
"""v9j.1 = v9j (live, 0472617f…) + correzioni: scheda fotocamera, pulsanti/scroll del flusso,
fotocamera in sola lettura (Ricomincia per cambiare). Motore (script_v8) invariato.

Input:  $SENSORLENS_BUILD_DIR/index.v9j.html (output of src/v9j/build_v9j.py, sha256 0472617f...).
Output: $SENSORLENS_BUILD_DIR/index.v9j1.html (sha256 801bb492...), input of src/v9j2/build_v9j2.py."""
import hashlib, os
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
H = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(ROOT, "index.v9j.html"), encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest().startswith("0472617f500b8df2")
out = src
def rep(a, b, n=1):
    global out
    assert out.count(a) == n, (a[:90], out.count(a)); out = out.replace(a, b)
old = open(os.path.join(REPO, "src", "v9j", "v9j_module.js"), encoding="utf-8").read()
new = open(os.path.join(H, "v9j1_module.js"), encoding="utf-8").read()
assert "</script" not in new.lower()
rep(old, new)
css = open(os.path.join(H, "v9j1_extra.css"), encoding="utf-8").read()
rep("</style>\n</head>", "\n" + css + "</style>\n</head>")
rep('<button type="button" class="vb-edit" id="ed2" aria-expanded="false" aria-controls="st3">Modifica</button>',
    '<button type="button" class="vb-edit" id="ed2" aria-expanded="false" aria-controls="st3">Modifica</button>\n    <span class="cam-lock-hint" id="camLockHint" title="Per cambiare fotocamera o formato tocca «Ricomincia»" hidden>bloccato<span class="sr">: per cambiare fotocamera o formato tocca «Ricomincia»</span></span>')
rep('<button type="button" class="vb-edit" id="ed3" aria-expanded="false" aria-controls="st4">Modifica</button>',
    '<button type="button" class="vb-edit" id="ed3" aria-expanded="false" aria-controls="st4">Modifica</button>\n    <span class="cam-lock-hint" id="camLockHintR" title="Risoluzione dalla fotocamera: per cambiarla tocca «Ricomincia»" hidden>dalla fotocamera<span class="sr">: per cambiarla tocca «Ricomincia»</span></span>')
dst = os.path.join(ROOT, "index.v9j1.html")
open(dst, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))

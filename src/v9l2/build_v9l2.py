#!/usr/bin/env python3
"""v9l.2 (0.13.0) = v9l.1 (0.12.0, af8cb186...) + three requests:
1) selected-lens card: no focal-length slider; with a zoom lens the card shows the range and its full-frame
   equivalent plus the focal length used in the calculation (changed with the zoom ring, which still drives the
   result card slider and the calculation);
2) "Quanto campo vedi": the expand button opens a near full screen dialog with the example photo and the sensor
   frames (same frame to photo ratio and zoom ring as the card); zoom 1x to 6x, drag, arrow keys, "Centra";
3) the same dialog for the comparisons: real photo pair and blocks of "Apertura equivalente", depth-of-field scene
   (same blur as the card, subject distance slider inside the dialog); zoom and position shared by the photos.
Larger photos (same Commons files and licences, new names in site/hero/, see src/v9l2/photos/) are loaded only
when the dialog opens. Engine unchanged: the lens card is changed by wrapping buildLensCard and lensInfo in the new
script, as v9l does with pick and searchLenses. The page text stays in Italian.

Input:  $SENSORLENS_BUILD_DIR/index.v9l1.html (sha256 af8cb186..., output of src/v9l1/build_v9l1.py).
Output: $SENSORLENS_BUILD_DIR/index.v9l2.html (== site/index.html)."""
import hashlib, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9l1.html"); DST = os.path.join(ROOT, "index.v9l2.html")
src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == "af8cb18633336a51198d868e58f45c2dc95304e15ed0fd4cf0c90ffab477384f", "unexpected v9l.1 input"
def engine(h):
    i = h.index('\nconst FF=Math.hypot(36,24);'); a = h.rindex("<script>", 0, i); b = h.index("\n},{timeout:1500});", i)
    return h[a:b]
E0 = engine(src); out = src
def rep(a, b, n=1):
    global out
    c = out.count(a); assert c == n, (c, a[:140]); out = out.replace(a, b)

# ---------- CSS ----------
css = open(os.path.join(HERE, "v9l2.css"), encoding="utf-8").read()
assert "</" not in css
rep('''.foot-priv a{color:var(--acc);font-weight:650}

</style>''', '''.foot-priv a{color:var(--acc);font-weight:650}
''' + css + '''
</style>''')

# ---------- HTML: the expand button becomes a real button that opens the dialog ----------
rep('''<a class="hf-exp" href="#rapido" aria-label="Apri il confronto inquadratura" title="Confronto completo">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3H3v6M15 3h6v6M9 21H3v-6M21 15v6h-6"/><path d="M3 3l7 7M21 3l-7 7M3 21l7-7M21 21l-7-7"/></svg>
        </a>''', '''<button type="button" class="hf-exp" aria-haspopup="dialog" aria-label="Ingrandisci la foto di esempio con i riquadri dei sensori" title="Ingrandisci la foto">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3H3v6M15 3h6v6M9 21H3v-6M21 15v6h-6"/><path d="M3 3l7 7M21 3l-7 7M3 21l7-7M21 21l-7-7"/></svg>
        </button>''')
DIALOG = '''<dialog class="zmod" id="zMod" aria-labelledby="zModH" aria-modal="true">
  <div class="zmod-p" role="document">
    <div class="zmod-hd">
      <h2 id="zModH">Foto ingrandita</h2>
      <div class="zmod-tools" role="toolbar" aria-label="Ingrandimento e posizione">
        <button type="button" class="zmod-b zi" id="zModOut" aria-label="Riduci">−</button>
        <output class="zmod-lv" id="zModLv" aria-live="polite">1×</output>
        <button type="button" class="zmod-b zi" id="zModIn" aria-label="Ingrandisci">+</button>
        <button type="button" class="zmod-b" id="zModC">Centra</button>
      </div>
      <button type="button" class="zmod-x" data-zclose aria-label="Chiudi">×</button>
    </div>
    <div class="zmod-bd" id="zModBd"></div>
  </div>
</dialog>
'''
js = open(os.path.join(HERE, "v9l2.js"), encoding="utf-8").read()
assert js.lower().count("</script") == 1 and js.rstrip().endswith("</script>")
rep('''<script>
/* v9i: web app installabile.''', DIALOG + js + '''<script>
/* v9i: web app installabile.''')

# ---------- checks ----------
assert engine(out) == E0, "engine changed"
cut = re.sub(r"base64,[A-Za-z0-9+/=]+", "", out)
assert not re.search(r"lenstip|opticallimits|v9k|unsplash|Brooke Cagle", cut, re.I)
open(DST, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))

#!/usr/bin/env python3
"""v9l (0.12.0) = v9j.4 (0.11.0, 942cc2d9...) + five requests from the RCE Foto review:
1) lens list filtered by the native mount of the chosen camera (table src/v9l/mountdb.json, sources in
   docs/mounts.json and docs/MOUNTS.md); 2) zoom ring under the example photo (the sensor frames stay
   overlaid); 3) real photos with verified licences in "Apertura equivalente" (CC BY 2.0 and CC BY-SA 4.0,
   docs/credits/commons/series.json); 4) "Modifica" on the chosen camera (change camera without "Ricomincia");
5) depth-of-field scene on real photos (CC0 background and cut-out portrait; the portrait is replaced in v9l.1):
   the background gets a CSS blur proportional to the thin-lens blur circle, x3 for both sensors.
Engine (inline copy of script_v8.js, from its <script> to "},{timeout:1500});"): unchanged, byte for byte.
Only HTML, CSS, the "Fotocamera o formato" step (outside the engine) change, plus a v9l script that wraps UI
functions only. The page text stays in Italian.

Input:  $SENSORLENS_BUILD_DIR/index.v9j4.html (sha256 942cc2d9..., output of src/v9j4/build_v9j4.py or
        `git show v0.11.0:site/index.html`), src/v9l/{v9l.css,v9l.js,mountdb.json},
        docs/credits/commons/{series,scene}.json, site/hero/dof-*.webp (must exist).
Output: $SENSORLENS_BUILD_DIR/index.v9l.html (sha256 a6f967a8..., first 0.12.0 cut; input of src/v9l1/build_v9l1.py)."""
import hashlib, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
CRED = os.path.join(REPO, "docs", "credits", "commons")
src = open(os.path.join(ROOT, "index.v9j4.html"), encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == "942cc2d9205d4f10963046433ff875ff0d9f44f30141f70b98cf96186f5e4b46", "unexpected v9j.4 input"
def engine(h):
    i = h.index('\nconst FF=Math.hypot(36,24);'); a = h.rindex("<script>", 0, i); b = h.index("\n},{timeout:1500});", i)
    return h[a:b]
E0 = engine(src)
out = src
def rep(a, b, n=1):
    global out
    c = out.count(a); assert c == n, (c, a[:140]); out = out.replace(a, b)

# ---------- CSS ----------
rep('''body.cam-lock #paneC .field,body.cam-lock #paneC .filters,body.cam-lock #cres{display:none!important}
body.cam-lock #ed2,body.cam-lock #ed3{display:none!important}''',
    '''body.cam-lock:not(.cam-edit) #paneC .field,body.cam-lock:not(.cam-edit) #paneC .filters,body.cam-lock:not(.cam-edit) #cres{display:none!important}
body.cam-lock #ed3{display:none!important}''')
css = open(os.path.join(HERE, "v9l.css"), encoding="utf-8").read()
rep('''body.cam-lock #camSeg{display:none!important}
</style>
</head>''', '''body.cam-lock #camSeg{display:none!important}
''' + css + '''</style>
</head>''')

# ---------- HTML: 4. "changing camera" bar ----------
rep('''    <div class="pane pk cam-pk" id="paneC" role="tabpanel" aria-labelledby="tabC">
''', '''    <div class="pane pk cam-pk" id="paneC" role="tabpanel" aria-labelledby="tabC">
      <div class="cedit-bar" id="camEditBar" hidden><span>Scegli un'altra fotocamera (ora: <b id="camEditCur"></b>). Obiettivo e diaframma restano, se l'obiettivo si monta sulla nuova fotocamera. Per scegliere solo il formato del sensore serve «Ricomincia».</span><button class="cedit-x" type="button" id="camEditX">Annulla</button></div>
      <p class="note lens-warn" id="lensWarnC" role="status" hidden></p>
''')
# ---------- HTML: 1. mount note and "lens removed" warning ----------
rep('''        <select id="fm" class="sel" aria-label="Filtra per attacco"><option value="">Tutti gli attacchi</option></select>
      </div>
''', '''        <select id="fm" class="sel" aria-label="Filtra per attacco"><option value="">Tutti gli attacchi</option></select>
      </div>
      <p class="note mount-n" id="mountN" aria-live="polite" hidden></p>
      <p class="note lens-warn" id="lensWarn" role="status" hidden></p>
''')
# ---------- HTML: 2. zoom ring under the photo ----------
rep('''    <div class="hf-dots" id="hfDots" role="tablist" aria-label="Scegli il genere della foto"></div>
''', '''    <div class="hf-dots" id="hfDots" role="tablist" aria-label="Scegli il genere della foto"></div>
    <div class="zr-wrap" id="zWrap">
      <div class="rhead"><span id="zS">Ghiera dello zoom</span><b class="zr-val" id="zV"></b></div>
      <div class="zring" id="zRing" tabindex="0" role="slider" aria-label="Ghiera dello zoom: avvicina o allontana la foto" aria-describedby="zHint"><div class="zr-knurl"></div><div class="zr-strip" id="zStrip"></div><div class="zr-shade"></div><div class="bar-idx"></div></div>
      <p class="barhint" id="zHint"></p>
    </div>
''')
# ---------- HTML: 3. real photos in the "Apertura equivalente" section ----------
rep('''    <figure class="dfr"><svg id="dfS1" viewBox="0 0 100 66" role="img" aria-labelledby="dfA1"></svg><figcaption><b id="dfA1"></b><span id="dfA2"></span></figcaption></figure>
    <figure class="dfr me"><svg id="dfS2" viewBox="0 0 100 66" role="img" aria-labelledby="dfB1"></svg><figcaption><b id="dfB1"></b><span id="dfB2"></span></figcaption></figure>
  </div>''', '''    <figure class="dfr" id="dfF1"><svg id="dfS1" viewBox="0 0 100 66" role="img" aria-labelledby="dfA1"></svg><img class="dph" id="dfP1" alt="" width="768" height="512" decoding="async"><figcaption><b id="dfA1"></b><span id="dfA2"></span><span class="dph-n" id="dfN1"></span></figcaption></figure>
    <figure class="dfr me" id="dfF2"><svg id="dfS2" viewBox="0 0 100 66" role="img" aria-labelledby="dfB1"></svg><img class="dph" id="dfP2" alt="" width="768" height="512" decoding="async"><figcaption><b id="dfB1"></b><span id="dfB2"></span><span class="dph-n" id="dfN2"></span></figcaption></figure>
  </div>
  <p class="dph-cred" id="dfCred" hidden></p>''')
S = json.load(open(os.path.join(CRED, "series.json"), encoding="utf-8"))
def ph(x):
    au = x["author_url"]
    if "User:Alex1ruff" in au: au = "https://commons.wikimedia.org/wiki/User:Alex1ruff"
    name = "hero/dof-%s-f%s.webp" % (x["series"], x["f"].replace(".", "-"))
    assert os.path.exists(os.path.join(REPO, "site", name)), name
    return {"f": float(x["f"]), "src": name, "title": x["title"][5:].rsplit(".", 1)[0], "page": x["page"], "author": x["author"],
            "author_url": au, "license": x["license"], "license_url": x["license_url"].replace("http://", "https://")}
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
SC = json.load(open(os.path.join(CRED, "scene.json"), encoding="utf-8"))
# Subject of the first 0.12.0 cut (v9l), replaced in v9l.1 (src/v9l1/build_v9l1.py) by a person seen from behind.
# Kept here as a literal so that this step still reproduces the v9l page; docs/credits/commons/ describes the current subject.
V9L_SUBJECT_PAGE = "https://commons.wikimedia.org/wiki/File:Man_in_denim_jacket_posing_(Unsplash).jpg"
def _a(u, t): return f'<a href="{esc(u)}" target="_blank" rel="noopener noreferrer">{t}</a>'
SCRED = ("Foto: sfondo " + _a(SC["scene-bg"]["page"], "«Promenade des Premiers Ministres, Tree-lined promenade, Quebec City 01»") + " di " + _a("https://commons.wikimedia.org/wiki/User:Wilfredor", "Wilfredor")
         + "; ritratto " + _a(V9L_SUBJECT_PAGE, "«Man in denim jacket posing (Unsplash)»") + " di " + _a("https://unsplash.com/@brookecagle", "Brooke Cagle")
         + ". Entrambe " + _a("https://creativecommons.org/publicdomain/zero/1.0/", "CC0") + ", via Wikimedia Commons; ridimensionate; ritratto ritagliato, scontornato e con luce adattata al viale.")
PH = {"m": [ph(x) for x in S if x["series"] == "m"], "b": [ph(x) for x in S if x["series"] == "b"]}
PH["m"].sort(key=lambda p: p["f"]); PH["b"].sort(key=lambda p: p["f"])
def nf(v): return (("%g" % v).replace(".", ","))
b0 = PH["b"][0]
blocks = ''.join(f'<figure><img src="{esc(p["src"])}" alt="Cubetti in fila a f/{nf(p["f"])}: più è basso l\'f-number, meno cubetti sono a fuoco" width="768" height="512" loading="lazy" decoding="async"><figcaption>f/{nf(p["f"])}</figcaption></figure>' for p in PH["b"])
rep('''  <svg class="dofbar" id="dofB" viewBox="0 0 200 62" role="img" aria-label="Profondità di campo: zona nitida intorno al soggetto"></svg>
  </div>''', '''  <svg class="dofbar" id="dofB" viewBox="0 0 200 62" role="img" aria-label="Profondità di campo: zona nitida intorno al soggetto"></svg>
  <div class="dph-ser"><p><b>Un altro esempio reale:</b> stessi cubetti, stessa inquadratura, cambia solo il diaframma.</p>
    <div class="dph-row">''' + blocks + '''</div>
    <p class="dph-cred">Foto <a href="''' + esc(PH["b"][0]["page"]) + '''" target="_blank" rel="noopener noreferrer">«Dof blocks f1 4»</a>, <a href="''' + esc(PH["b"][1]["page"]) + '''" target="_blank" rel="noopener noreferrer">«Dof blocks f4 0»</a> e <a href="''' + esc(PH["b"][2]["page"]) + '''" target="_blank" rel="noopener noreferrer">«Dof blocks f22»</a> di <a href="''' + esc(b0["author_url"]) + '''" target="_blank" rel="noopener noreferrer">''' + esc(b0["author"]) + '''</a>, licenza <a href="''' + esc(b0["license_url"]) + '''" target="_blank" rel="noopener noreferrer">''' + esc(b0["license"]) + '''</a>, via Wikimedia Commons; ridimensionate.</p></div>
  <div class="dsim" id="dsim">
    <p class="dsim-h" id="dsimH">Zona nitida (profondità di campo) a parità di inquadratura</p>
    <div class="dsim-g">
      <figure class="dsim-f"><div class="dsph" id="dsA" role="img" aria-labelledby="dsimH dsAc"><img class="dsbg" src="hero/dof-scene-bg.webp" alt="" width="960" height="640" decoding="async"><img class="dssub" src="hero/dof-scene-subject.webp" alt="" width="640" height="424" decoding="async"></div><figcaption id="dsAc"></figcaption></figure>
      <figure class="dsim-f me"><div class="dsph" id="dsB" role="img" aria-labelledby="dsimH dsBc"><img class="dsbg" src="hero/dof-scene-bg.webp" alt="" width="960" height="640" decoding="async"><img class="dssub" src="hero/dof-scene-subject.webp" alt="" width="640" height="424" decoding="async"></div><figcaption id="dsBc"></figcaption></figure>
    </div>
    <svg class="dsim-z" id="dsZ" viewBox="0 0 300 58" role="img" aria-label="Zona nitida calcolata su una scala delle distanze: barra grigia full frame, barra colorata il tuo sensore, linea arancione il soggetto"></svg>
    <div class="dsim-ctl"><label for="dsR"><span>Distanza del soggetto (sposta il soggetto)</span><b id="dsV">–</b></label><input type="range" id="dsR" min="0" max="1000" step="1" value="400"></div>
    <p class="dsim-n" id="dsimN">Simulazione illustrativa su foto reali: un ritratto scontornato (piano di messa a fuoco, sempre nitido) davanti a un viale fotografato nitido, messo a una distanza indicativa di circa 15 m. La sfocatura dello sfondo è proporzionale al diametro del cerchio di sfocatura della lente sottile, f² · (d − s) / (N · (s − f) · d), riportato sulla diagonale della scena e amplificato 3 volte per entrambi i sensori, così si vede anche su uno schermo piccolo (il rapporto tra le due scene resta quello calcolato). Il soggetto non cambia grandezza quando sposti il cursore: cambia solo la sfocatura. La zona nitida usa un cerchio di confusione pari alla diagonale del sensore / 1500. Focale, f-number e crop sono quelli del calcolatore, con la stessa formula di sempre. Non tiene conto della distanza minima di messa a fuoco né della resa del singolo obiettivo.</p>
    <p class="dsim-cred" id="dsCred">''' + SCRED + '''</p>
  </div>
  </div>''')
rep('''<footer>Foto del carosello: opere CC0 da Wikimedia Commons (autori indicati sotto ogni foto).''',
    '''<footer>Foto del carosello: opere CC0 da Wikimedia Commons (autori indicati sotto ogni foto). Foto reali delle sezioni «Apertura equivalente» e «Zona nitida»: Wikimedia Commons, licenze CC BY 2.0, CC BY-SA 4.0 e CC0 (autori e licenze indicati sotto le foto).''')

# ---------- "Fotocamera o formato" step (outside the engine): 4. "Modifica" ----------
rep('''Formato e risoluzione vengono da questa fotocamera e non si modificano. Per cambiare fotocamera o scegliere solo il formato del sensore, tocca «Ricomincia».''',
    '''Formato e risoluzione vengono da questa fotocamera e non si modificano a mano. Per cambiare fotocamera tocca «Modifica»; per scegliere solo il formato del sensore, tocca «Ricomincia».''')
rep('''  [["ed2","camLockHint"],["ed3","camLockHintR"]].forEach(([e,h])=>{const b=$(e),t=$(h);
    if(b){b.hidden=lk;if(lk)b.setAttribute("aria-expanded","false")}if(t)t.hidden=!lk});''',
    '''  [["ed3","camLockHintR"]].forEach(([e,h])=>{const b=$(e),t=$(h);
    if(b){b.hidden=lk;if(lk)b.setAttribute("aria-expanded","false")}if(t)t.hidden=!lk});
  /* v9l: con una fotocamera il pulsante «Modifica» resta e cambia fotocamera (non il formato) */
  {const b=$("ed2"),t=$("camLockHint");if(b){b.hidden=false;b.title=lk?"Cambia fotocamera (il formato segue la fotocamera)":""}if(t)t.hidden=true}''')
rep('''  document.querySelectorAll('#steps [data-edit="2"]').forEach(b=>{b.hidden=lk});''',
    '''  document.querySelectorAll('#steps [data-edit="2"]').forEach(b=>{b.hidden=false});''')
rep('''  const r=e.target.closest&&e.target.closest("#list .rowx,#fmtsw .fmtsw-b,#mpPresets .mp-p,#ed2,#ed3");''',
    '''  const r=e.target.closest&&e.target.closest("#list .rowx,#fmtsw .fmtsw-b,#mpPresets .mp-p,#ed3");''')
rep('''function camPick(c,restore){
  CAM=c;p(KC,c.id);cOpen(false);''', '''function camPick(c,restore){
  CAM=c;p(KC,c.id);cOpen(false);
  if(typeof window.v9lCamPick==="function")window.v9lCamPick(c,!!restore); /* v9l: filtro per attacco e obiettivo compatibile */''')
rep('''  camCard();camFmtNote();camSync();camLockUi();
}
function camFmtNote(){''', '''  camCard();camFmtNote();camSync();camLockUi();
  if(typeof window.v9lCamPick==="function")window.v9lCamPick(null,false);
}
function camFmtNote(){''')

# B2 (v9j): with a complete flow the result card scrolls to the top; the zoom ring makes the hero row taller and the
# card stayed mid-screen (under the 60% threshold): threshold now 35% of the viewport height
rep('''    if(force||b.top<70||b.top>innerHeight*.6)r.scrollIntoView(''', '''    if(force||b.top<70||b.top>innerHeight*.35)r.scrollIntoView(''')
# ---------- mount table + v9l script, before the service worker ----------
mdb = open(os.path.join(HERE, "mountdb.json"), encoding="utf-8").read()
assert "</" not in mdb
js = open(os.path.join(HERE, "v9l.js"), encoding="utf-8").read().replace("/*V9L_PHOTOS*/null", json.dumps(PH, ensure_ascii=False, separators=(",", ":")))
assert js.lower().count("</script") == 1 and js.rstrip().endswith("</script>")
rep('''<script>
/* v9i: web app installabile.''', '''<script type="application/json" id="mountdb">''' + mdb + '''</script>
''' + js + '''<script>
/* v9i: web app installabile.''')

# ---------- checks ----------
assert engine(out) == E0, "engine changed"
import re
cut = re.sub(r"base64,[A-Za-z0-9+/=]+", "", out)
assert not re.search(r"lenstip|opticallimits|v9k", cut, re.I)
dst = os.path.join(ROOT, "index.v9l.html")
open(dst, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))

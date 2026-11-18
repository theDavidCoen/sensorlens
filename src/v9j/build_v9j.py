#!/usr/bin/env python3
"""v9j = v9i (live) + passo 1 «Fotocamera o formato» + rinomina «APS-C 1.5x»
+ «Consigliato dal produttore» al posto di «Adatto» (solo fonti ufficiali).
Motore di calcolo (script_v8) invariato: il controllo è in tests/v9j/test_v9j_cameras.py.

Input:  $SENSORLENS_BUILD_DIR/index.v9i.html = site/index.html of 0.9.0 (sha256 be710ff9...),
        for example: git show 0ea60fb:site/index.html > .build/index.v9i.html
        camera list embedded in the page: $SENSORLENS_BUILD_DIR/fotocamere.v9j.json if present (the 0.10.0
        catalogue, sha256 e2cc4b46...: git show b074d23:site/fotocamere.json > .build/fotocamere.v9j.json),
        otherwise site/fotocamere.json. From 0.11.0 on site/fotocamere.json is the newer catalogue, so the
        byte-identical 0.10.0 chain needs the 0.10.0 file.
Output: $SENSORLENS_BUILD_DIR/index.v9j.html (default build directory: .build/ in the repository)."""
import hashlib, json, os, re, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(ROOT, "index.v9i.html"), encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == "be710ff9e7b53226f4b20a28f8fc1add07fe036351063668148cf289836b3fba"
out = src
def rep(old, new, count=1):
    global out
    assert out.count(old) == count, (old[:90], out.count(old))
    out = out.replace(old, new)

# 1) Rinomina del formato (testo visibile, dati, guida). L'id interno "apsc-fuji" resta
#    (chiave salvata nei browser, in lenses.json dell'updater e nella tabella del potere risolvente).
rep('{id:"apsc-fuji",n:"APS-C Fuji",s:"APS-C Fuji",d:"anche Sony e Nikon",',
    '{id:"apsc-fuji",n:"APS-C 1.5x",s:"APS-C 1.5x",d:"Fujifilm X, Sony APS-C, Nikon DX, Pentax",')
n_left = out.count("APS-C Fuji")
out = out.replace("APS-C Fuji", "APS-C 1.5x")
assert "APS-C Fuji" not in out and n_left == 7, n_left
# alias di ricerca: anche «aps-c 1.5x»
rep('"apsc-fuji":["apsc","aps-c","aps c",', '"apsc-fuji":["apsc","aps-c","aps c","aps-c 1.5x","apsc 1.5x","apsc15",')

# 2) «Adatto» → «Consigliato dal produttore» (tutte le fonti che danno quel livello sono ufficiali)
rep('return lv==="adatto"?"Adatto"', 'return lv==="adatto"?"Consigliato dal produttore"')
rep("si considera adatta a fortiori (regola di lettura dichiarata: il caso più esigente è già coperto dalla fonte)",
    "il consiglio del produttore vale a fortiori (regola di lettura dichiarata: il caso più esigente è già coperto dalla fonte)")
rep("<p>- **Adatto**, se una fonte ufficiale raccomanda o dichiara",
    "<p>- **Consigliato dal produttore**, se una fonte ufficiale del produttore raccomanda o dichiara")
rep("risulta «adatta» in base a quella fonte", "risulta «consigliata dal produttore» in base a quella fonte")
rep("Le soglie «adatto / al limite / non adatto» su quel rapporto (85% e 60%) sono una regola di lettura di SensorLens, non un dato DxOMark.",
    "Le soglie «al limite / non adatto» su quel rapporto (85% e 60%) sono una regola di lettura di SensorLens, non un dato DxOMark. Sopra l'85% non si dà alcun giudizio positivo: «Consigliato dal produttore» resta riservato alle fonti ufficiali dei produttori.")
# misura DxOMark (nessuna voce nella tabella attuale): sopra l'85% niente «Adatto»
rep('if(ratio>=PMPIX_ADATTO){level="adatto";band=',
    'if(ratio>=PMPIX_ADATTO){level="dato_non_disponibile";band=')

# 3) Fascia delle variabili: «Fotocamera o formato» per prima
vb_start = out.index('<div class="varband" aria-label="Le variabili del calcolo">')
vbs = [m.start() for m in re.finditer(r'\n  <div class="vb">', out[vb_start:vb_start + 6000])]
assert len(vbs) == 4, vbs
body = out[vb_start:vb_start + 6000]
end = body.index('\n</div>\n<div class="steps"')
blocks = [body[vbs[i]:(vbs[i + 1] if i < 3 else end)] for i in range(4)]
assert 'id="vb3"' in blocks[2] and 'id="ed2"' in blocks[2]
b3 = blocks[2].replace("<b>Formato del sensore</b>", "<b>Fotocamera o formato</b>").replace(
    '<span id="vb3" data-empty>APS-C, Full Frame…</span>', '<span id="vb3" data-empty>Da scegliere</span>').replace(
    '<rect x="3" y="6" width="18" height="12" rx="1.5"/><rect x="6.5" y="8.5" width="11" height="7" rx="1"/>',
    '<rect x="3" y="7" width="18" height="12" rx="2"/><path d="M8 7l1.5-2.5h5L16 7"/><circle cx="12" cy="13" r="3.5"/>')
assert b3 != blocks[2]
newbody = body[:vbs[0]] + b3 + blocks[0] + blocks[1] + blocks[3] + body[end:]
out = out[:vb_start] + newbody + out[vb_start + 6000:]

# 4) Passo «Fotocamera o formato» (st3, data-step 2) spostato prima dell'obiettivo
st3_old = '''<section class="card step" id="st3" data-step="2" data-state="locked" aria-labelledby="st3t">
  <div class="sh"><span class="num">3</span><div class="tt"><b id="st3t">Formato del sensore</b><small id="sum3"></small></div><button class="ed" type="button" data-edit="2">Modifica</button></div>
  <div class="sb">
    <p class="lead2">Su quale sensore monti l'obiettivo? Focale e f-number vengono moltiplicati per il fattore di crop di quel sensore.</p>
    <div class="chips" id="chips" role="group" aria-label="Formati"></div>
    <button class="next" type="button" id="n3">Mostra il risultato →</button>
  </div>
</section>
'''
st3_new = '''<section class="card step" id="st3" data-step="2" data-state="locked" aria-labelledby="st3t">
  <div class="sh"><span class="num">1</span><div class="tt"><b id="st3t">Fotocamera o formato</b><small id="sum3"></small></div><button class="ed" type="button" data-edit="2">Modifica</button></div>
  <div class="sb">
    <p class="lead2">Da dove parti? Scegli la tua macchina fotografica (formato del sensore e risoluzione si compilano da soli) oppure solo il formato del sensore. Focale e f-number vengono moltiplicati per il fattore di crop di quel sensore.</p>
    <div class="seg cam-seg" id="camSeg" role="tablist" aria-label="Fotocamera o formato" data-m="cam"><button type="button" role="tab" id="tabC" aria-selected="true" aria-controls="paneC" data-m="cam">Seleziona macchina fotografica</button><button type="button" role="tab" id="tabF" aria-selected="false" aria-controls="paneF" data-m="fmt" tabindex="-1">Formato sensore</button></div>
    <div class="pane pk cam-pk" id="paneC" role="tabpanel" aria-labelledby="tabC">
      <div class="field"><label for="cq">Cerca la tua fotocamera</label><div class="w">
        <input id="cq" type="search" autocomplete="off" spellcheck="false" placeholder="es. X-T5, A7 IV, Z6, R6" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="cres"></div></div>
      <div class="filters"><select id="cb" class="sel" aria-label="Filtra le fotocamere per marca"><option value="">Tutte le marche</option></select></div>
      <div id="cres" class="lres cres" role="listbox" aria-label="Fotocamere" hidden></div>
      <div id="csel" class="lsel csel" hidden></div>
      <p class="note" id="camN">Catalogo fotocamere in caricamento…</p>
    </div>
    <div class="pane" id="paneF" role="tabpanel" aria-labelledby="tabF" hidden>
      <p class="note fmt-note" id="fmtNote" hidden></p>
      <div class="chips" id="chips" role="group" aria-label="Formati"></div>
    </div>
    <button class="next" type="button" id="n3">Avanti: obiettivo →</button>
  </div>
</section>
'''
rep(st3_old, "")
rep('<div class="steps" id="steps">\n', '<div class="steps" id="steps">\n' + st3_new)
rep('<div class="sh"><span class="num">1</span><div class="tt"><b id="st1t">Obiettivo</b>',
    '<div class="sh"><span class="num">2</span><div class="tt"><b id="st1t">Obiettivo</b>')
rep('<div class="sh"><span class="num">2</span><div class="tt"><b id="st2t">Apertura</b>',
    '<div class="sh"><span class="num">3</span><div class="tt"><b id="st2t">Apertura</b>')
rep('<button class="next" type="button" id="n2">Avanti: formato →</button>',
    '<button class="next" type="button" id="n2">Mostra il risultato →</button>')

# 5) Passo risoluzione: riga «compilata dalla fotocamera»
rep('<div class="mp-presets" id="mpPresets" role="group" aria-label="Preset di risoluzione"></div>',
    '<div class="mp-presets" id="mpPresets" role="group" aria-label="Preset di risoluzione"></div>\n    <p class="note mp-cam" id="mpCam" aria-live="polite" hidden></p>')

# 6) Piè di pagina: data del catalogo fotocamere
rep('<span id="updRp"></span>', '<span id="updRp"></span><span id="updCam"></span>')

# 7) CSS
css = open(os.path.join(HERE, "v9j.css"), encoding="utf-8").read()
rep("</head>", "<style>\n" + css + "\n</style>\n</head>")

# 8) Dati fotocamere incorporati + modulo v9j (prima della registrazione del service worker)
_cam_v9j = os.path.join(ROOT, "fotocamere.v9j.json")
cam = json.load(open(_cam_v9j if os.path.exists(_cam_v9j) else os.path.join(REPO, "site", "fotocamere.json"), encoding="utf-8"))
camjs = json.dumps(cam, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\u0021--")
mod = open(os.path.join(HERE, "v9j_module.js"), encoding="utf-8").read()
assert "</script" not in mod.lower()
rep("<script>\n/* v9i: web app installabile.",
    '<script type="application/json" id="camdb">/*CAMERAS_START*/' + camjs + '/*CAMERAS_END*/</script>\n<script>\n' + mod +
    "\n</script>\n<script>\n/* v9i: web app installabile.")

dst = os.path.join(ROOT, "index.v9j.html")
open(dst, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))

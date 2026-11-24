#!/usr/bin/env python3
"""0.11.0 (v9j.4): neutral format names (no brand names), missing formats (Super 35, two APS-H, medium format
49x37), crop from the diagonal, camera updater aligned with the page, engine unchanged (only the format data
table F and the search aliases). The 48x36 format of the first 0.11.0 cut (v9j.3) is gone: the official
H3DII-39 datasheet gives 36.8x49.1 mm, so that camera is in 49x37.

The v9j.2 page (0.10.0) is rebuilt in a temporary directory with the build chain
(0.9.0 page from git history -> src/v9j -> src/v9j1 -> src/v9j2 -> src/v9j3 -> src/v9j4), so this test also
checks that src/v9j4/build_v9j4.py reproduces site/index.html byte for byte. Needs the full git history
(CI: fetch-depth 0)."""
import hashlib, importlib.util, json, math, os, re, subprocess, sys, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
CHROME = os.environ.get("CHROME") or None  # None = Playwright bundled Chromium
OK, FAIL = [], []
def chk(n, c, info=None):
    (OK if c else FAIL).append(n)
    print(("PASS " if c else "FAIL ") + n + ("" if c else f"  -> {str(info)[:400]}"))

BUILD = tempfile.mkdtemp(prefix="sensorlens-build-")
_env = dict(os.environ, SENSORLENS_BUILD_DIR=BUILD)
with open(os.path.join(BUILD, "index.v9i.html"), "wb") as _f:
    _f.write(subprocess.run(["git", "-C", REPO, "show", "0ea60fb:site/index.html"], check=True, capture_output=True).stdout)
with open(os.path.join(BUILD, "fotocamere.v9j.json"), "wb") as _f:   # 0.10.0 camera catalogue (sha256 e2cc4b46...)
    _f.write(subprocess.run(["git", "-C", REPO, "show", "b074d23:site/fotocamere.json"], check=True, capture_output=True).stdout)
with open(os.path.join(BUILD, "fotocamere.v9j3.json"), "wb") as _f:   # first 0.11.0 cut (v9j.3) catalogue (sha256 7328ebb7...)
    _f.write(subprocess.run(["git", "-C", REPO, "show", "4f2fc81:site/fotocamere.json"], check=True, capture_output=True).stdout)
for _step in ("v9j/build_v9j.py", "v9j1/build_v9j1.py", "v9j2/build_v9j2.py", "v9j3/build_v9j3.py", "v9j4/build_v9j4.py"):
    subprocess.run([sys.executable, os.path.join(REPO, "src", _step)], check=True, env=_env, capture_output=True)
H2 = open(os.path.join(BUILD, "index.v9j2.html"), encoding="utf-8").read()
H3 = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
chk("build chain: src/v9j3/build_v9j3.py reproduces the live v9j.3 page (5b3eabc4...)",
    hashlib.sha256(open(os.path.join(BUILD, "index.v9j3.html"), "rb").read()).hexdigest().startswith("5b3eabc4c075ec45"))
# From 0.12.0 site/index.html is the v9l page, built on top of this one by src/v9l/build_v9l.py (checked in
# tests/v9l/test_v9l.py); this step must still reproduce the 0.11.0 page of the v0.11.0 tag.
_v011 = subprocess.run(["git", "-C", REPO, "show", "v0.11.0:site/index.html"], capture_output=True).stdout or \
    subprocess.run(["git", "-C", REPO, "show", "55f1ad0f2b2e24f253cd898a5b0af414baf63d22:site/index.html"], capture_output=True).stdout
chk("build chain: src/v9j4/build_v9j4.py reproduces the 0.11.0 page (v0.11.0, 942cc2d9...) byte for byte",
    open(os.path.join(BUILD, "index.v9j4.html"), "rb").read() == _v011
    and hashlib.sha256(_v011).hexdigest().startswith("942cc2d9205d4f10"))
chk("base v9j.2 invariata (c2f7afbe…)", hashlib.sha256(H2.encode()).hexdigest().startswith("c2f7afbe75c4b063"))
v8 = open(os.path.join(REPO, "src", "v9e", "script_v8.js"), encoding="utf-8").read()
chk("script_v8.js invariato (f1ec30d2…)", hashlib.sha256(v8.encode()).hexdigest().startswith("f1ec30d2"))
spec = importlib.util.spec_from_file_location("upd", os.path.join(REPO, "tools", "updater", "sensorlens_cameras_update.py"))
U = importlib.util.module_from_spec(spec); spec.loader.exec_module(U)

# ---------------- 1. motore: cambia solo la tabella dati ----------------
def engine(h):
    # regione del motore = copia in linea di script_v8.js: dall'apertura dello <script> fino alla sua ultima riga
    i = h.index('\nconst FF=Math.hypot(36,24);'); a = h.rindex("<script>", 0, i); b = h.index("\n},{timeout:1500});", i)
    assert h.count("\n},{timeout:1500});") == 1
    return h[a:b]
E2, E3 = engine(H2), engine(H3)
def blocks(e):
    fa = e.index("const F=["); fb = e.index("].map(f=>({...f,c:FF/Math.hypot(f.w,f.h)}));", fa)
    aa = e.index("const ALIAS={"); ab = e.index("\n};", aa)
    return fa, fb, aa, ab
f2a, f2b, a2a, a2b = blocks(E2); f3a, f3b, a3a, a3b = blocks(E3)
strip2 = E2[:f2a] + "@F@" + E2[f2b:a2a] + "@A@" + E2[a2b:]
strip3 = E3[:f3a] + "@F@" + E3[f3b:a3a] + "@A@" + E3[a3b:]
chk("motore: fuori da F e ALIAS il codice è identico byte per byte alla v9j.2", strip2 == strip3,
    [l for l in strip3.splitlines() if l not in strip2.splitlines()][:3])
chk("motore: formula del crop invariata (FF/Math.hypot(w,h)) e FF = diagonale 36×24",
    "].map(f=>({...f,c:FF/Math.hypot(f.w,f.h)}));" in E3 and "const FF=Math.hypot(36,24);" in E3)
FROWS = [l for l in E3[f3a:f3b].splitlines()[1:] if l.strip()]
KEYS_OK = all(re.fullmatch(r' \{id:"[^"]+",n:"[^"]+",s:"(?:\\"|[^"])*",(d:"[^"]+",)?w:[\d.]+,h:[\d.]+,br:\[[^\]]*\]\},?', l) for l in FROWS)
chk("motore: la tabella F contiene solo dati (id, n, s, d, w, h, br), nessun codice", KEYS_OK and len(FROWS) == 12, FROWS[:2])
PF = {m.group(1): dict(n=m.group(2), s=m.group(3), d=m.group(5), w=float(m.group(6)), h=float(m.group(7)))
      for m in re.finditer(r'\{id:"([^"]+)",n:"([^"]+)",s:"((?:\\"|[^"])*)",(d:"([^"]+)",)?w:([\d.]+),h:([\d.]+),', E3[f3a:f3b])}
PF2 = {m.group(1): (float(m.group(6)), float(m.group(7)))
       for m in re.finditer(r'\{id:"([^"]+)",n:"([^"]+)",s:"((?:\\"|[^"])*)",(d:"([^"]+)",)?w:([\d.]+),h:([\d.]+),', E2[f2a:f2b])}
chk("formati v9j.2: stessi id e stesse misure (id interni conservati)", all(PF.get(k) and (PF[k]["w"], PF[k]["h"]) == v for k, v in PF2.items()), PF2)
NEWF = {"s35": (26.2, 13.8), "apsh-129": (27.9, 18.6), "apsh-126": (28.7, 19.1), "mf49": (49.1, 36.7)}
chk("formati nuovi presenti con le misure delle schede ufficiali", all(k in PF and (PF[k]["w"], PF[k]["h"]) == v for k, v in NEWF.items()), {k: PF.get(k) for k in NEWF})
ALI3 = re.findall(r'^ "([^"]+)":\[', E3[a3a:a3b], re.M)
chk("alias: una voce per ogni formato (la ricerca non si rompe)", sorted(ALI3) == sorted(PF), (ALI3, list(PF)))

# ---------------- 2. nessun nome di marca nelle etichette ----------------
BR = re.compile(r"fuji|canon|nikon|sony|hasselblad|pentax|leica|panasonic|lumix|olympus|om system|sigma|ricoh|kodak|mamiya|phase one|gfx|\bh6d\b|\bxcd\b", re.I)
lab = {k: (v["n"], v["s"]) for k, v in PF.items()}
chk("nessun nome di marca nelle etichette dei formati (n e s)", not [x for v in lab.values() for x in v if BR.search(x)], lab)
VC = dict(re.findall(r'^  "([^"]+)":\{label:"([^"]+)"', H3, re.M))
chk("nessun nome di marca nelle etichette «Fotocamere con sensore …»", VC and not [v for v in VC.values() if BR.search(v)] and set(VC) == set(PF), VC)
rp = json.loads(re.search(r"window\.visRPData=(\{.*?\});?\n", H3).group(1))["sensor_formats"]
chk("dati potere risolvente: nomi dei formati senza marche e con tutti i formati", set(rp) == set(PF) and not [v["name"] for v in rp.values() if BR.search(v["name"])], rp)
guide = re.search(r"\| Formato \| Dimensioni \(mm\) \|.*?</p>", H3).group(0)
grow = re.findall(r"<br>\| ([^|]+?) \| ([\d,]+) × ([\d,]+) \|", guide)
chk("guida: tabella del passo dei pixel senza marche, con i formati nuovi", not [r[0] for r in grow if BR.search(r[0])] and
    {"Super 35 1.46x", "APS-H 1.29x", "APS-H 1.26x", "Medio formato 49×37", "Medio formato 53×40", "APS-C 1.6x"} <= {r[0] for r in grow}, grow)
def pitch(w, h, m): return f"{math.sqrt(w*h/m):.2f}".replace(".", ",") + " µm"
def fl(x): return float(x.replace(",", "."))
badrows = [n for n, a, b in grow if f"| {n} | {a} × {b} | " + " | ".join(pitch(fl(a), fl(b), m) for m in (20, 40, 61, 100)) + " |" not in guide]
chk("guida: ogni riga della tabella calcolata con la formula dichiarata (radice di L×A/MP)", len(grow) == 11 and not badrows, badrows)
for old in ("Fuji GFX", "APS-C Canon", "Hasselblad 53×40", "Hasselblad 53x40", 's:"Hasselblad H6D"', "sensore GFX da"):
    chk(f"vecchia etichetta assente: {old}", old not in H3)
chk("updater: etichette identiche a quelle della pagina", U.FORMAT_LABELS == {k: v["n"] for k, v in PF.items()}, U.FORMAT_LABELS)
chk("updater: nessun nome di marca nelle etichette", not [v for v in U.FORMAT_LABELS.values() if BR.search(v)])
chk("updater: stessi formati e misure della pagina", {k: tuple(map(float, v)) for k, v in U.FORMATS.items()} == {k: (v["w"], v["h"]) for k, v in PF.items()}, U.FORMATS)

# ---------------- 3. crop dalla diagonale ----------------
FFD = math.hypot(36, 24)
CROP = {k: FFD / math.hypot(v["w"], v["h"]) for k, v in PF.items()}
EXP = {"s35": "1,46", "apsh-129": "1,29", "apsh-126": "1,26", "mf49": "0,71", "h6d": "0,65", "gfx": "0,79", "apsc-canon": "1,61", "apsc-fuji": "1,53"}
chk("crop dalla diagonale (43,27 mm / diagonale del formato), valori attesi", all(f"{CROP[k]:.2f}".replace(".", ",") == v for k, v in EXP.items()), {k: round(CROP[k], 4) for k in EXP})
chk("etichette con crop coerenti col crop calcolato (1.6x, 1.5x, 1.46x, 1.29x, 1.26x)",
    all(abs(CROP[k] - x) < 0.05 for k, x in (("apsc-canon", 1.6), ("apsc-fuji", 1.5), ("s35", 1.46), ("apsh-129", 1.29), ("apsh-126", 1.26))))

# ---------------- 4. catalogo: ogni fotocamera con misure ha un formato ----------------
CJ = json.load(open(os.path.join(REPO, "site", "fotocamere.json"), encoding="utf-8"))
emb = H3[H3.index("/*CAMERAS_START*/") + 17:H3.index("/*CAMERAS_END*/")]
chk("catalogo incorporato = site/fotocamere.json", emb == open(os.path.join(REPO, "site", "fotocamere.json"), encoding="utf-8").read())
cams = CJ["cameras"]
nomap = [c["id"] for c in cams if c.get("sw") and c.get("st") != "ok"]
chk("ogni fotocamera con misure note ha un formato del calcolatore", not nomap, nomap)
bad = [c["id"] for c in cams if c.get("sw") and U.fmt_for(c["sw"], c["sh"]) != c.get("fmt")]
chk("formato di ogni fotocamera = fmt_for(misure) dell'updater", not bad, bad[:5])
chk("ogni formato del catalogo esiste nella pagina", {c["fmt"] for c in cams if c.get("fmt")} <= set(PF))
fx = [c["id"] for c in cams if c["st"] == "fx"]
chk("resta fuori solo Pentax Q7 (solo «1/1,7 pollici», nessuna misura in mm)", fx == ["pentax-q7"] and not any("sw" in c for c in cams if c["st"] == "fx"), fx)
chk("contatori: 311 con formato, 1 senza misure, 0 senza dati", (CJ["with_data"], CJ["other_format"], CJ["without_data"]) == (311, 1, 0), (CJ["with_data"], CJ["other_format"], CJ["without_data"]))
byid = {c["id"]: c for c in cams}
CASES = {"hasselblad-h3dii-39": "mf49", "hasselblad-h4d-50-2": "mf49", "hasselblad-x2d-100c": "gfx", "hasselblad-x2d-ii-100c": "gfx",
         "hasselblad-x1d": "gfx", "hasselblad-x1d-ii-50c": "gfx", "hasselblad-x1d-50c": "gfx", "fujifilm-gfx100-ii": "gfx",
         "canon-1d-mark-ii": "apsh-126", "canon-1d-mark-iin": "apsh-126", "canon-1d-mark-iv": "apsh-129",
         "canon-eos-c70": "s35", "fujifilm-s2-pro": "apsc-fuji"}
for k, f in CASES.items():
    chk(f"caso {k} → {f}", byid[k]["st"] == "ok" and byid[k]["fmt"] == f, byid[k])
SP = json.load(open(os.path.join(REPO, "tools", "updater", "camera-specs.json"), encoding="utf-8"))["models"]
h6 = SP.get("hasselblad-h6d-100c", {})
chk("H6D-100c: misure ufficiali Hasselblad (53,4 × 40,0 mm) con riga citata", (h6.get("sw"), h6.get("sh")) == (53.4, 40.0) and "53.4 × 40.0mm" in h6["evidence"]["sensor"] and "hasselblad.com" in h6["src"], h6)
ev = open(os.path.join(REPO, "docs", "FORMATS.md"), encoding="utf-8").read()
chk("docs/FORMATS.md: official source and quoted line for every added format and for H6D-100c",
    all(x in ev for x in ("cdn.hasselblad.com/manuals/h6d/current/H6D_USER-GUIDE_EN.pdf", "Sensor Dimensions 53.4 × 40.0mm",
                          "canon-europe.com/video-cameras/eos-c70/specifications", "global.canon/en/c-museum/product/dslr803.html",
                          "global.canon/en/c-museum/product/dslr785.html", "uk_h3dii39_datasheet_v4.pdf", "36.8x49.1 mm",
                          "uk_us_h4d_range_user-manual_v16.pdf", "Pentax Q7")))
cs, _, _ = U.build([{"raw": "Hasselblad H6D-100c", "url": "https://www.rcefoto.com/scheda-prodotto/hasselblad-h6d-100c-x/", "cat": "hasselblad", "sub": "medio-formato-d"}], {"models": SP})
chk("caso H6D-100c: l'updater lo mappa su h6d (Medio formato 53×40)", cs and cs[0].get("fmt") == "h6d" and cs[0]["st"] == "ok", cs)
chk("fmt_for H3DII-39 49,1×36,8 → mf49, H4D-50 49,1×36,7 → mf49, X2D 43,8×32,9 → gfx, H6D 53,4×40 → h6d; 48×36 no format",
    (U.fmt_for(49.1, 36.8), U.fmt_for(49.1, 36.7), U.fmt_for(43.8, 32.9), U.fmt_for(53.4, 40.0), U.fmt_for(48, 36)) == ("mf49", "mf49", "gfx", "h6d", None))
chk("fmt_for: tolleranza «pochi decimi» (0,5 mm) e non oltre", U.fmt_for(23.0, 15.5) == "apsc-fuji" and U.fmt_for(22.9, 15.5) is None and U.fmt_for(24.9, 18.7) is None)
s2 = byid["fujifilm-s2-pro"]
chk("S2 Pro raggruppato in APS-C 1.5x con nota trasparente", s2.get("note", "").startswith("Sensore 23,0 × 15,5 mm"), s2)

# ---------------- 5. browser ----------------
with sync_playwright() as p:
    for w, mob in ((390, True), (1280, False)):
        T = f"[{w}] "
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": w, "height": 844 if mob else 900}, is_mobile=mob, has_touch=mob, locale="it-IT")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until="domcontentloaded"); pg.wait_for_timeout(800)
        crops = pg.evaluate("()=>F.map(f=>[f.id,f.c,f.n,f.s])")
        chk(T + "crop in pagina = 43,27/diagonale per ogni formato", all(abs(c - CROP[i]) < 1e-12 for i, c, _, _ in crops), crops)
        chips = pg.evaluate("()=>[...document.querySelectorAll('#chips .chip')].map(b=>b.innerText.trim())")
        chk(T + "chip dei formati: 12, nessun nome di marca", len(chips) == 12 and not [c for c in chips if BR.search(c)], chips)
        rows = pg.evaluate("()=>[...document.querySelectorAll('#list .rowx .n')].map(n=>n.firstChild.textContent.trim())")
        chk(T + "tabella dei formati: etichette senza marche", len(rows) == 12 and not [r for r in rows if BR.search(r)], rows)
        # stessi risultati della v9j.2 per gli 8 formati che c'erano (griglia 19 × 15 × 8 = 2280)
        GJS = """(ids)=>{const FOC=[7,12,14,16,18,23,24,28,35,50,56,85,90,100,135,200,300,400,600],APS=[0.95,1.0,1.2,1.4,1.8,2,2.2,2.8,3.5,4,5.6,8,11,16,22],o=[];
            for(const L of FOC)for(const A of APS)for(const id of ids){const f=FI[id];o.push([L,A,id,f.c,mm(L*f.c),fe(A*f.c),fs(A*f.c)])}return o}"""
        g3 = pg.evaluate(GJS, list(PF2))
        # the v9j.2 page rebuilt above, served on the same origin under a path that does not exist in site/
        U2 = URL.rsplit("/", 1)[0] + "/__v9j2__.html"
        ctx.route(U2, lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=H2))
        p2 = ctx.new_page(); p2.goto(U2, wait_until="domcontentloaded"); p2.wait_for_timeout(500)
        g2 = p2.evaluate(GJS, list(PF2)); p2.close()
        chk(T + "griglia 2280 dei formati esistenti identica alla v9j.2 (crop, focale, apertura)", len(g3) == 2280 and g3 == g2, (len(g3), len(g2)))
        # parità del motore
        par = pg.evaluate("""()=>{choose('apsc-fuji');$('foc').value='23';$('ap').value='1,8';
            for(const i of ['foc','ap'])$(i).dispatchEvent(new Event('input',{bubbles:true}));flush&&flush();
            const r=document.querySelector('.rowx[data-id="apsc-fuji"]');return [r.children[1].lastChild.textContent,r.children[2].lastChild.textContent]}""")
        chk(T + "parità: 23 mm f/1.8 su APS-C 1.5x = 35 mm f/2,8", par == ["35 mm", "f/2,8"], par)
        par2 = pg.evaluate("""()=>Object.fromEntries(['s35','apsh-129','apsh-126','mf49'].map(id=>{const r=document.querySelector(`.rowx[data-id="${id}"]`);return [id,[r.children[1].lastChild.textContent,r.children[2].lastChild.textContent]]}))""")
        expv = {k: [f"{round(23*CROP[k])} mm", "f/" + f"{1.8*CROP[k]:.1f}".replace(".", ",")] for k in NEWF}
        chk(T + "formati nuovi: focale e apertura equivalenti dal motore", par2 == expv, (par2, expv))
        for q, want, fid in (("X2D 100C", "Hasselblad X2D 100C", "gfx"), ("H3DII", "Hasselblad H3DII-39", "mf49"), ("H4D-50", "Hasselblad H4D-50", "mf49"),
                             ("GFX100 II", "Fujifilm GFX100 II", "gfx"), ("1D Mark IV", "Canon EOS 1D Mark IV", "apsh-129"),
                             ("1D Mark II", "Canon EOS 1D Mark II", "apsh-126"), ("C70", "Canon EOS C70", "s35"), ("S2 Pro", "Fujifilm S2 Pro", "apsc-fuji")):
            pg.evaluate("localStorage.clear()"); pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(700)
            pg.evaluate("visOpen(2)"); pg.wait_for_timeout(250)
            if pg.evaluate("$('camSeg').dataset.m") != "cam": pg.click("#tabC")
            pg.fill("#cq", q); pg.wait_for_timeout(350)
            names = pg.evaluate("()=>[...document.querySelectorAll('#cres .opt')].map(o=>o.innerText.replace(/\\s+/g,' '))")
            i = next((k for k, n in enumerate(names) if want + " " in n + " " and "Mark IIn" not in n.replace(want, "") ), None)
            if i is None: chk(T + f"{want}: trovata", False, names[:5]); continue
            row = names[i]
            pg.locator("#cres .opt").nth(i).click(); pg.wait_for_timeout(450)
            s = pg.evaluate("()=>({sel:S.sel,locked:visCam.locked(),small:document.querySelector('#csel .nm small').innerText,vb3:$('vb3').innerText,sum3:$('sum3').innerText,card:$('csel').innerText})")
            lbl = PF[fid]["n"]; sl = PF[fid]["s"]; crop = f"{CROP[fid]:.2f}".replace(".", ",")
            chk(T + f"{want}: formato {fid}, bloccato, etichetta «{lbl}» e crop {crop}×",
                s["sel"] == fid and s["locked"] and lbl in s["small"] and f"crop {crop}×" in s["small"] and sl in row and "non previsto" not in row + s["card"], (row, s))
            vb = pg.evaluate("()=>{const e=$('vb3');return [e.innerText,e.scrollWidth,e.clientWidth,e.title||'']}")
            # Strict: the short label (field s, e.g. "MF 44x33") always fits, with any font (the CI runner uses
            # DejaVu Sans); tests/v9j4/test_v9j4_review.py repeats this with DejaVu Sans forced at 1280 and 390 px.
            chk(T + f"{want}: fascia con il formato intero (scrollWidth <= clientWidth + 1), nome completo nel title",
                sl in vb[0] and vb[1] <= vb[2] + 1 and want.split(" ", 1)[1] in vb[3], vb)
            chk(T + f"{want}: riepiloghi senza marche nel formato", not BR.search(s["vb3"].split("·")[-1]) and not BR.search(s["sum3"].split("·")[-1]), (s["vb3"], s["sum3"]))
        # riquadro «Formato del sensore»: terzo rettangolo = formato di riferimento (49×37 → 44×33), ORDER intatto
        dg = pg.evaluate("""()=>{visCam.drop();const out={};for(const id of ['mf49','apsh-126','s35','apsc-fuji','h6d','gfx']){choose(id);visHomeDiag(FI[id]);
            out[id]=[...$('homeCmp').querySelectorAll('text')].map(t=>t.textContent).join(' | ')}return {out,n:ORDER.length}}""")
        chk(T + "riquadro formato: 49×37 confrontato col 44×33, APS-H col 1.5x, Super 35 col 1.6x; 1.5x e 53×40 come prima",
            dg["n"] == 12 and "MF 44×33" in dg["out"]["mf49"] and "48×36" not in dg["out"]["mf49"]
            and "APS-C 1.5x" in dg["out"]["apsh-126"] and "APS-C 1.6x" in dg["out"]["s35"] and "APS-C 1.6x" in dg["out"]["apsc-fuji"] and "MF 44×33" in dg["out"]["h6d"], dg)
        # H6D-100c (non in catalogo RCE oggi): voce come la produrrebbe l'updater
        h = cs[0]
        r = pg.evaluate("""(c)=>{const d={updated_at:'2026-11-18T00:00:00+01:00',cameras:visCam.db().L.slice(0,30).map(({i,_k,_k2,...x})=>x).concat([c])};
            visCam.setDB(d);visCam.pick(visCam.db().byId.get(c.id));return {sel:S.sel,small:document.querySelector('#csel .nm small').innerText}}""", h)
        chk(T + "H6D-100c: Medio formato 53×40, crop 0,65×", r["sel"] == "h6d" and "Medio formato 53×40" in r["small"] and "crop 0,65×" in r["small"], r)
        # formato sconosciuto alla pagina (updater futuro): nessun errore, trattato come «non previsto»
        r = pg.evaluate("""()=>{const d={updated_at:'2026-11-18T00:00:00+01:00',cameras:visCam.db().L.slice(0,30).map(({i,_k,_k2,...x})=>x)};
            d.cameras.push({id:'zz-new',b:'Prova',n:'Prova Nuovo',u:'/x/',st:'ok',fmt:'zz',sw:30,sh:20,mp:20,src:'https://example.com/',chk:'2026-11-18',sourceType:'official'});
            visCam.setDB(d);const c=visCam.db().byId.get('zz-new');visCam.pick(c);return {st:c.st,locked:visCam.locked(),small:document.querySelector('#csel .nm small').innerText}}""")
        chk(T + "formato sconosciuto: diventa «non previsto», niente blocco, niente errore", r["st"] == "fx" and not r["locked"] and "30 × 20 mm" in r["small"], r)
        chk(T + "niente errori JavaScript", not errs, errs[:3])
        b.close()
import shutil; shutil.rmtree(BUILD, True)
print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

#!/usr/bin/env python3
"""0.11.0 (v9j.4): fixes from the review of the first 0.11.0 cut (v9j.3).
1) H3DII-39 = 49.1 x 36.8 mm (official H3DII datasheet) -> mf49; no mf48 any more; a stored "mf48" is migrated.
2) summary strip: the format label always fits (scrollWidth <= clientWidth + 1) with DejaVu Sans forced and with
   the default font, at 1280 and 390 px, with no camera and with the longest-named camera of each format.
4) photos only from https://media.rcefoto.com (parsed URL).  5) privacy-cookie.html updated."""
import importlib.util, json, os, re, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
SHOTS = os.path.join(os.environ.get("OUT") or os.path.join(REPO, ".test-output"), "v9j4")
UPD = os.path.join(REPO, "tools", "updater", "sensorlens_cameras_update.py")
SPECS = os.path.join(REPO, "tools", "updater", "camera-specs.json")
PRIV = os.path.join(REPO, "site", "privacy-cookie.html")
PAGE = os.path.join(REPO, "site", "index.html")
CHROME = os.environ.get("CHROME") or None
os.makedirs(SHOTS, exist_ok=True)
OK, FAIL = [], []
def chk(n, c, info=None):
    (OK if c else FAIL).append(n)
    print(("PASS " if c else "FAIL ") + n + ("" if c else f"  -> {str(info)[:500]}"))

spec = importlib.util.spec_from_file_location("upd", UPD); U = importlib.util.module_from_spec(spec); spec.loader.exec_module(U)
H = open(PAGE, encoding="utf-8").read()
code = H[:H.index("/*CAMERAS_START*/")] + H[H.index("/*CAMERAS_END*/"):]

# ---- 1. H3DII-39 e mf48 ----
SP = json.load(open(SPECS, encoding="utf-8"))
h3 = SP["models"]["hasselblad-h3dii-39"]
chk("camera-specs: H3DII-39 49,1 x 36,8 mm dalla scheda ufficiale H3DII (riga citata)",
    (h3["sw"], h3["sh"]) == (49.1, 36.8) and "36.8x49.1 mm" in h3["evidence"]["sensor"] and "hasselblad.com/media/1342803/uk_h3dii39_datasheet_v4.pdf" in h3["src"]
    and h3["sourceType"] == "official", h3)
chk("updater: mf48 tolto, mf49 = 49,1 x 36,7", "mf48" not in U.FORMATS and "mf48" not in U.FORMAT_LABELS and U.FORMATS["mf49"] == (49.1, 36.7))
chk("updater: H3DII-39 -> mf49 (entro 0,1 mm), 48 x 36 -> nessun formato", U.fmt_for(49.1, 36.8) == "mf49" and U.fmt_for(36.8, 49.1) == "mf49" and U.fmt_for(48, 36) is None)
chk("updater: tolleranza 0,5 mm commentata (S2 Pro, parità)", all(x in open(UPD, encoding="utf-8").read() for x in ("# FMT_TOL:", "S2 Pro (23.0 x 15.5 mm) into APS-C 1.5x", "Ties: the closest format")))
chk("pagina: nessun formato mf48 nel codice (solo la migrazione)",
    [l for l in code.splitlines() if "mf48" in l and "mf49" not in l] == [] and 'id:"mf48"' not in code and '"mf48":' not in code)
chk("pagina: preset MP di mf49 = 39 e 50 (H3DII-39 e H4D-50)", '"mf49":[39,50],' in code)

# ---- 4. host delle foto ----
good = ["https://media.rcefoto.com/a/b.jpg", "https://MEDIA.rcefoto.com/x.webp", "https://media.rcefoto.com:443/x.jpg"]
bad = ["http://media.rcefoto.com/a.jpg", "https://media.rcefoto.com.evil.example/a.jpg", "https://evil.example/media.rcefoto.com/a.jpg",
       "https://media.rcefoto.com@evil.example/a.jpg", "https://user:pw@media.rcefoto.com/a.jpg", "https://media.rcefoto.com:8443/a.jpg",
       "//media.rcefoto.com/a.jpg", "ftp://media.rcefoto.com/a.jpg", "https://xmedia.rcefoto.com/a.jpg", "", None, "https://[::1/a"]
chk("updater: is_photo_url accetta solo https://media.rcefoto.com", all(U.is_photo_url(u) for u in good) and not [u for u in bad if U.is_photo_url(u)],
    [u for u in bad if U.is_photo_url(u)])
chk("updater: first_img scarta un host diverso anche se contiene media.rcefoto.com",
    U.first_img('<img srcset="https://media.rcefoto.com.evil.example/a.jpg 400w">') == "" and
    U.first_img('<img srcset="https://media.rcefoto.com/ok.jpg 400w">') == "https://media.rcefoto.com/ok.jpg")
cs, _, _ = U.build([{"raw": "Hasselblad H3DII-39", "url": "https://www.rcefoto.com/scheda-prodotto/hasselblad-h3dii-39/", "cat": "hasselblad", "sub": "x",
                     "img_url": "https://media.rcefoto.com.evil.example/a.jpg"},
                    {"raw": "Hasselblad H4D-50", "url": "https://www.rcefoto.com/scheda-prodotto/hasselblad-h4d-50-2/", "cat": "hasselblad", "sub": "x",
                     "img_url": "https://media.rcefoto.com/b.jpg"}], SP)
chk("updater: build() non assegna foto da host diversi; H3DII-39 -> mf49", "img" not in cs[0] and "img" in cs[1] and cs[0].get("fmt") == "mf49", cs)
import tempfile
dest = tempfile.mkdtemp(prefix="v9j4-photos-")
called = []
_orig = U.urllib.request.urlopen
U.urllib.request.urlopen = lambda *a, **k: (called.append(a), (_ for _ in ()).throw(OSError("offline")))[1]
try:
    U.fetch_photos([{"img_url": "https://media.rcefoto.com.evil.example/a.jpg"}, {"img_url": "http://media.rcefoto.com/a.jpg"}], dest, delay=0)
finally:
    U.urllib.request.urlopen = _orig
chk("updater: fetch_photos non scarica nulla da host non ammessi", called == [], called)

# ---- 5. privacy ----
P = open(PRIV, encoding="utf-8").read()
keys = sorted(set(re.findall(r'"(equivFF\.[A-Za-z0-9]+)"', code)))
chk("privacy: elenca tutte le chiavi equivFF.* usate dalla pagina", keys and all(f"<code>{k}</code>" in P for k in keys), [k for k in keys if f"<code>{k}</code>" not in P])
chk("privacy: niente «APS-C Fuji», esempio neutro APS-C 1.5x", "APS-C Fuji" not in P and "APS-C 1.5x" in P)
chk("privacy: service worker e fotocamere.json descritti, data aggiornata", "service worker" in P and "fotocamere.json" in P and "25 novembre 2026" in P and "8 dicembre 2026" in P)
chk("privacy: nessun trattino lungo", "\u2014" not in P)

# ---- browser ----
FONT = ':root{--font:"DejaVu Sans"!important}'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    for w, mob in ((1280, False), (390, True)):
        for font in ("DejaVu Sans", None):
            T = f"[{w}{' DejaVu' if font else ''}] "
            ctx = b.new_context(viewport={"width": w, "height": 900 if not mob else 844}, is_mobile=mob, has_touch=mob, locale="it-IT")
            if font:
                ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent=%s;document.head.appendChild(s)})" % json.dumps(FONT))
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL, wait_until="domcontentloaded"); pg.wait_for_timeout(700)
            fam = pg.evaluate("getComputedStyle($('vb3')).fontFamily")
            if font: chk(T + "font forzato", "DejaVu Sans" in fam, fam)
            # senza fotocamera: ogni formato (anche con «≈ »)
            res = []
            pg.evaluate("visCam.drop()")
            for fid in pg.evaluate("F.map(f=>f.id)"):
                pg.evaluate("(id)=>{choose(id);complete(2)}", fid); pg.wait_for_timeout(120)
                res.append(pg.evaluate("(id)=>{const e=$('vb3');return [id,e.innerText,e.scrollWidth,e.clientWidth,FI[id].s]}", fid))
            over = [r for r in res if r[2] > r[3] + 1 or r[1].strip() != r[4]]
            chk(T + f"fascia senza fotocamera: le {len(res)} etichette brevi intere (strict scrollWidth <= clientWidth + 1)", not over and len(res) == 12, over)
            # variante «≈ formato» (fotocamera con formato non previsto): misurata sullo stesso elemento
            approx = pg.evaluate("""()=>{const e=$('vb3'),o=[];for(const f of F){e.textContent='≈ '+f.s;o.push([f.id,e.scrollWidth,e.clientWidth])}return o}""")
            chk(T + "fascia: anche «≈ formato» sta intero per ogni formato", not [r for r in approx if r[1] > r[2] + 1], [r for r in approx if r[1] > r[2] + 1])
            # con fotocamera: per ogni formato la fotocamera dal nome breve più lungo, scelta davvero
            picks = pg.evaluate("""()=>{const L=visCam.db().L.filter(c=>c.st==='ok');const best={};
                for(const c of L){const k=c.fmt;const n=String(c.n).length;if(!best[k]||n>best[k][1])best[k]=[c.id,n]}
                return Object.values(best).map(x=>x[0])}""")
            bad2 = []
            for cid in picks:
                r = pg.evaluate("""(id)=>{const c=visCam.db().byId.get(id);visCam.pick(c);const e=$('vb3');
                    return [id,c.fmt,e.innerText,e.scrollWidth,e.clientWidth,e.title||'',FI[c.fmt].s]}""", cid)
                if not (r[3] <= r[4] + 1 and r[6] in r[2]): bad2.append(r)
            chk(T + f"fascia con fotocamera ({len(picks)} formati, nome più lungo): formato intero, strict", picks and not bad2, bad2)
            if w == 1280 and font:
                pg.evaluate("visCam.drop()"); pg.evaluate("$('vb3').scrollIntoView({block:'center'})"); pg.wait_for_timeout(200)
                pg.evaluate("(id)=>{choose(id);complete(2)}", "gfx"); pg.wait_for_timeout(200)
                bx = pg.evaluate("()=>{const r=$('vb3').closest('.vb-txt').parentElement.parentElement.getBoundingClientRect();return {x:Math.max(0,r.x),y:Math.max(0,r.y),width:Math.min(r.width,innerWidth),height:r.height}}")
                pg.screenshot(path=os.path.join(SHOTS, "v9j4-1280-dejavu-fascia.png"), clip=bx)
            # migrazione mf48 -> mf49
            pg.wait_for_timeout(600)  # let pending saves of the previous step run first
            pg.evaluate("localStorage.clear();localStorage.setItem('equivFF.formato','mf48')"); pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(700)
            m = pg.evaluate("()=>({sel:S.sel,def:S.def,ls:localStorage.getItem('equivFF.formato'),chip:(document.querySelector('#chips .chip[aria-pressed=\"true\"]')||{}).innerText||''})")
            chk(T + "migrazione: «mf48» salvato diventa mf49 (pagina e localStorage)", m["sel"] == "mf49" and m["def"] == "mf49" and m["ls"] == "mf49", m)
            r = pg.evaluate("""()=>{const d={updated_at:'2026-11-18T00:00:00+01:00',cameras:visCam.db().L.slice(0,20).map(({i,_k,_k2,...x})=>x)};
                d.cameras.push({id:'hasselblad-h3dii-39-old',b:'Hasselblad',n:'Hasselblad H3DII-39 (vecchio catalogo)',u:'/x/',st:'ok',fmt:'mf48',sw:48,sh:36,mp:39,src:'https://example.com/',chk:'2026-11-18',sourceType:'official'});
                visCam.setDB(d);const c=visCam.db().byId.get('hasselblad-h3dii-39-old');visCam.pick(c);return {fmt:c.fmt,st:c.st,sel:S.sel,locked:visCam.locked()}}""")
            chk(T + "catalogo vecchio con fmt «mf48»: diventa mf49, bloccato, nessun errore", r == {"fmt": "mf49", "st": "ok", "sel": "mf49", "locked": True}, r)
            # scheda H3DII-39 dal catalogo vero
            pg.evaluate("localStorage.clear()"); pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(700)
            r = pg.evaluate("""()=>{const c=visCam.db().byId.get('hasselblad-h3dii-39');visCam.pick(c);
                return {sel:S.sel,small:document.querySelector('#csel .nm small').innerText,card:$('csel').innerText,vb3:$('vb3').innerText,mp:$('mp')?$('mp').value:''}}""")
            chk(T + "H3DII-39: Medio formato 49×37, crop 0,71×, 49,1 × 36,8 mm, fonte ufficiale", r["sel"] == "mf49" and "Medio formato 49×37" in r["small"] and "crop 0,71×" in r["small"]
                and "sensore 49,1 × 36,8 mm" in r["small"] and "non previsto" not in r["card"], r)
            if w == 390 and not font:
                pg.evaluate("visOpen(2)"); pg.wait_for_timeout(400)
                pg.locator("#csel").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
                pg.screenshot(path=os.path.join(SHOTS, "v9j4-390-scheda-h3dii-39.png"))
            if w == 390 and font:
                pg.evaluate("(id)=>{visCam.drop();choose(id);complete(2)}", "h6d"); pg.wait_for_timeout(200)
                bx = pg.evaluate("()=>{const r=$('vb3').closest('.vb-txt').parentElement.parentElement.getBoundingClientRect();return {x:Math.max(0,r.x),y:Math.max(0,r.y),width:Math.min(r.width,innerWidth),height:r.height}}")
                pg.screenshot(path=os.path.join(SHOTS, "v9j4-390-dejavu-fascia.png"), clip=bx)
            chk(T + "niente errori JavaScript", not errs, errs[:3])
            ctx.close()
    b.close()
print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

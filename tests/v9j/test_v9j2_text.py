#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9j.2: il testo «a fortiori» è sostituito da «Se è consigliato per N MP, va bene anche per risoluzioni più basse.»
N è la soglia della fonte (40 per l'elenco Fujifilm 40 MP), in formato italiano."""
import hashlib, os, sys
from playwright.sync_api import sync_playwright

URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHROME = os.environ.get("CHROME") or None  # None = Playwright bundled Chromium
OK, FAIL = [], []

def chk(name, cond, info=None):
    if cond:
        OK.append(name)
    else:
        FAIL.append(f"{name}: {info}")
        print("FAIL", name, info)

# ---------- statico ----------
H = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
v8 = open(os.path.join(REPO, "src", "v9e", "script_v8.js"), encoding="utf-8").read()
chk("script_v8.js invariato (f1ec30d2…)", hashlib.sha256(v8.encode()).hexdigest().startswith("f1ec30d2"))
for needle in (
    "fortiori",
    "il consiglio del produttore vale a fortiori",
    "si considera adatta a fortiori",
    "caso più esigente è già coperto dalla fonte",
    "regola di lettura dichiarata: il caso più esigente",
):
    chk(f"frase vecchia assente: {needle}", needle not in H)
chk(
    "nuovo testo con N dinamico da FUJI_MIN",
    'Se è consigliato per "+String(FUJI_MIN).replace(".",",")+" MP, va bene anche per risoluzioni più basse.' in H,
)
# le altre frasi «Consigliato dal produttore» (40-45 MP, GF, Hasselblad, Nikon) restano senza quella formula
# (non avevano la frase a fortiori)
chk("una sola occorrenza del nuovo testo", H.count("va bene anche per risoluzioni più basse") == 1)
sw = open(os.path.join(REPO, "site", "sw.js"), encoding="utf-8").read()
chk("SW cache sensorlens-v9m-4", 'const VERSION = "sensorlens-v9m-4";' in sw)
chk("SW cancella le cache sensorlens-* precedenti",
    'k.startsWith("sensorlens-") && !k.startsWith(VERSION + "-")' in sw)

# ---------- browser ----------
def pick(pg, query, want):
    pg.evaluate("""()=>{
      try{if(typeof setMode==='function')setMode('rce')}catch(e){}
      if(typeof visOpen==='function')visOpen(0);
    }""")
    pg.wait_for_timeout(200)
    pg.locator("#q").wait_for(state="visible", timeout=8000)
    pg.fill("#q", query)
    pg.wait_for_timeout(400)
    names = pg.evaluate("()=>[...document.querySelectorAll('#lres .opt,#lres .so')].map(o=>(o.innerText||'').replace(/\\s+/g,' '))")
    i = next((k for k, n in enumerate(names) if want in n), None)
    if i is None:
        return False, names[:8]
    pg.locator("#lres .opt, #lres .so").nth(i).click()
    pg.wait_for_timeout(500)
    return True, names[i]

def rp_info(pg):
    return pg.evaluate("""() => {
      const c = $('rpCard');
      return {
        hidden: c && c.hidden,
        level: c && c.getAttribute('data-level'),
        title: ($('rpLevel') && $('rpLevel').innerText) || '',
        txt: ($('rpTxt') && $('rpTxt').innerText) || ''
      };
    }""")

NEW = "Se è consigliato per 40 MP, va bene anche per risoluzioni più basse."
OLD_BITS = ("fortiori", "caso più esigente", "consiglio del produttore vale")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="it-IT")
    pg = ctx.new_page()
    pg.goto(URL, wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    ok, info = pick(pg, "XF 23mm f/1.4 R LM WR", "XF 23mm f/1.4 R LM WR")
    chk("trovato XF 23 LM WR", ok, info)
    if ok:
        pg.evaluate("()=>{if(typeof visOpen==='function')visOpen(2); if(typeof choose==='function')choose('apsc-fuji');}")
        pg.wait_for_timeout(200)
        # sotto soglia: 26 MP
        pg.evaluate("()=>{visMPSet(26); visRPRender()}")
        pg.wait_for_timeout(200)
        r = rp_info(pg)
        chk("26 MP: card visibile, «Consigliato dal produttore»", r["hidden"] is False and r["level"] == "adatto" and r["title"] == "Consigliato dal produttore", r)
        chk("26 MP: nuovo testo con 40 MP (soglia Fujifilm, formato italiano)", NEW in r["txt"], r["txt"])
        chk("26 MP: nessuna traccia della frase a fortiori", not any(x in r["txt"] for x in OLD_BITS), r["txt"])
        # alla soglia: testo della classe 40-45, non la frase «più basse»
        pg.evaluate("()=>{visMPSet(40); visRPRender()}")
        pg.wait_for_timeout(150)
        r40 = rp_info(pg)
        chk("40 MP: ancora «Consigliato dal produttore»", r40["level"] == "adatto" and r40["title"] == "Consigliato dal produttore", r40)
        chk("40 MP: non usa il testo «va bene anche per risoluzioni più basse»", NEW not in r40["txt"] and "classe 40-45" in r40["txt"], r40["txt"][:220])
        chk("40 MP: nessuna frase a fortiori", not any(x in r40["txt"] for x in OLD_BITS), r40["txt"])
        # un decimale in italiano non compare come 40.2 nella nuova frase (N è 40)
        pg.evaluate("()=>{visMPSet(26); visRPRender()}")
        pg.wait_for_timeout(100)
        r26 = rp_info(pg)
        chk("N in pagina è 40, non 40.2 né 40,2 nella nuova frase", "per 40 MP, va bene" in r26["txt"] and "per 40,2 MP, va bene" not in r26["txt"] and "per 40.2 MP" not in r26["txt"], r26["txt"])
    ctx.close(); b.close()

print(f"PASS {len(OK)}  FAIL {len(FAIL)}")
if FAIL:
    for f in FAIL:
        print(" ", f)
sys.exit(1 if FAIL else 0)

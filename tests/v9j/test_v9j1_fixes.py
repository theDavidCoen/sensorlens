#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9j.1: regressioni per i bug segnalati in prova (18/11) + fotocamera in sola lettura.
B1 scheda fotocamera «Dati sensore non disponibili» con dati presenti
B2 pulsante del passo obiettivo «Avanti: formato del sensore» e scroll a «Perché cambia»
B3 con una fotocamera scelta formato/risoluzione non modificabili; si cambia solo con «Ricomincia»
B4 Ricomincia lasciava la fotocamera selezionata (e la sua risoluzione)
B5 riassunto del passo 1 con il formato predefinito per fotocamere senza formato previsto"""
import json, os, re, sys
from playwright.sync_api import sync_playwright
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
CHROME = os.environ.get("CHROME") or None  # None = Playwright bundled Chromium
SHOTS = os.path.join(os.environ.get("OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".test-output"), "v9j1-")
os.makedirs(os.path.dirname(SHOTS), exist_ok=True)
OK, FAIL = [], []
def chk(n, c, info=None):
    (OK if c else FAIL).append(n if c else f"{n}: {info}")
    if not c: print("FAIL", n, info)
def lin(c):
    c = c/255; return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
def lum(s):
    r, g, b = [float(x) for x in re.findall(r"[\d.]+", s)[:3]]; return .2126*lin(r)+.7152*lin(g)+.0722*lin(b)
def cr(a, b):
    A, B = lum(a), lum(b); return (max(A, B)+.05)/(min(A, B)+.05)
ST = """()=>({pop:visPop.i,ready:FL.ready,done:FL.done.slice(),sel:S.sel,lens:S.lens&&S.lens.n,mp:visMPGet(),locked:visCam.locked(),
 cam:visCam.get()&&visCam.get().id,n1:$('n1').innerText,n3:$('n3').innerText,vb3:$('vb3').innerText,sum3:$('sum3').innerText,
 csel:$('csel').hidden?'':$('csel').innerText.replace(/\\s+/g,' '),tabF:$('tabF').disabled,tab:$('camSeg').dataset.m})"""
def new(p, w, mob, scheme="light"):
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": w, "height": 844 if mob else 900}, is_mobile=mob, has_touch=mob, locale="it-IT", color_scheme=scheme)
    pg = ctx.new_page(); pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(URL, wait_until="domcontentloaded"); pg.wait_for_timeout(700)
    return b, pg
def fresh(pg):
    pg.evaluate("localStorage.clear()"); pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(700)
def st(pg): return pg.evaluate(ST)
def cam(pg, q, want):
    pg.evaluate("visOpen(2)"); pg.wait_for_timeout(250)
    if pg.evaluate("$('camSeg').dataset.m") != "cam": pg.click("#tabC")
    pg.fill("#cq", q); pg.wait_for_timeout(350)
    names = pg.evaluate("()=>[...document.querySelectorAll('#cres .opt')].map(o=>o.innerText.replace(/\\s+/g,' '))")
    i = next((k for k, n in enumerate(names) if want in n), None)
    if i is None: return False
    pg.locator("#cres .opt").nth(i).click(); pg.wait_for_timeout(450); return True
def lens(pg, q, want):
    pg.evaluate("()=>{setMode('rce');visOpen(0)}"); pg.wait_for_timeout(250)
    pg.fill("#q", q); pg.wait_for_timeout(450)
    names = pg.evaluate("()=>[...document.querySelectorAll('#lres .opt')].map(o=>o.innerText.replace(/\\s+/g,' '))")
    i = next((k for k, n in enumerate(names) if want in n), None)
    if i is None: return False
    pg.locator("#lres .opt").nth(i).click(); pg.wait_for_timeout(900); return True
def settle(pg, timeout_ms=4000):
    """Waits until smooth scrolling has stopped (scrollY unchanged for 300 ms), so slower machines (CI)
    measure the final position instead of a frame in the middle of the animation."""
    pg.evaluate("""(t)=>new Promise(res=>{let last=scrollY,same=0;const t0=Date.now();
      const iv=setInterval(()=>{if(scrollY===last){same+=50}else{same=0;last=scrollY}
        if(same>=300||Date.now()-t0>t){clearInterval(iv);res()}},50)})""", timeout_ms)
def top_of(pg, sel): return pg.evaluate(f"()=>{{const e=document.querySelector('{sel}');return e?Math.round(e.getBoundingClientRect().top):null}}")
def vis(pg, sel): return pg.evaluate(f"()=>{{const e=document.querySelector('{sel}');if(!e)return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}}")

with sync_playwright() as p:
  for w, mob in [(390, True), (1280, False)]:
    T = f"[{w}] "
    b, pg = new(p, w, mob)
    # ---------- B1 ----------
    for q, want, exp in [("D3", "Nikon D3", ["Full frame 35 mm", "12,1 MP effettivi"]), ("D5", "Nikon D5", ["Full frame 35 mm", "20,8 MP effettivi"]),
                         ("X-E5", "Fujifilm X-E5", ["APS-C 1.5x", "40,2 MP effettivi"]), ("R6", "Canon EOS R6", ["Full frame", "MP effettivi"]),
                         ("A7 IV", "Sony A7 IV", ["Full frame", "33 MP effettivi"]), ("sd Quattro", "Sigma SD Quattro", ["APS-C 1.5x", "19,6 MP effettivi"]),
                         ("DMC-L1", "Panasonic DMC-L1", ["Micro 4/3", "7,5 MP effettivi", "Dato non ufficiale"]),
                         ("1D Mark IV", "Canon EOS 1D Mark IV", ["27,9 × 18,6 mm", "16,1 MP effettivi"])]:
        fresh(pg); ok = cam(pg, q, want); s = st(pg)
        chk(T+f"B1 {want}: trovata", ok, q)
        head = pg.evaluate("()=>{const e=document.querySelector('#csel .nm small');return e?e.innerText:''}")
        chk(T+f"B1 {want}: riga dati con formato e MP", all(x in head for x in exp), head)
        chk(T+f"B1 {want}: niente «Dati sensore non disponibili»", "non disponibili" not in s["csel"], s["csel"][:160])
        if w == 390 and q in ("D3", "DMC-L1"): pg.screenshot(path=f"{SHOTS}after-{w}-cam-{q}.png")
    # dato «nd» resta segnalato (catalogo sintetico)
    nd = pg.evaluate("""()=>{const d=JSON.parse(JSON.stringify({updated_at:'2026-11-18T00:00:00+01:00',cameras:visCam.db().L.slice(0,25).map(({i,_k,_k2,...c})=>c)}));
      d.cameras.push({id:'zz-nd',b:'Prova',n:'Prova ND',u:'/x/',st:'nd',img:''});visCam.setDB(d);visCam.pick(visCam.db().byId.get('zz-nd'));
      return {small:document.querySelector('#csel .nm small').innerText,locked:visCam.locked(),tabF:$('tabF').disabled}}""")
    chk(T+"B1 fotocamera senza dati: «Dati sensore non disponibili» e niente blocco", nd["small"] == "Dati sensore non disponibili" and not nd["locked"] and not nd["tabF"], nd)
    # fx: non bloccata, formato scelto a mano, riassunti coerenti (B5)
    fresh(pg); cam(pg, "Q7", "Pentax Q7"); s = st(pg)
    chk(T+"B5 Pentax Q7 (formato non previsto): riassunto senza formato predefinito", "formato da scegliere" in s["sum3"] and s["vb3"] == "Da scegliere", s)
    chk(T+"fx: non bloccata, scheda «Formato sensore» aperta", not s["locked"] and not s["tabF"] and s["tab"] == "fmt", s)
    pg.locator('#chips .chip[data-id="1in"]').click(); pg.wait_for_timeout(300); s = st(pg)
    chk(T+"fx: formato scelto a mano, vb3 con «≈»", s["sel"] == "1in" and "≈" in s["vb3"], s)

    # ---------- B2 + B3: X-E5 + XF 23 mm f/2 ----------
    fresh(pg); cam(pg, "X-E5", "Fujifilm X-E5"); s = st(pg)
    chk(T+"B3 camera: bloccata", s["locked"] and s["cam"] == "fujifilm-x-e5" and s["mp"] == 40.2, s)
    chk(T+"B3 tab «Formato sensore» disabilitata e barra nascosta", s["tabF"] and not vis(pg, "#camSeg"), s)
    chk(T+"B3 ricerca fotocamera nascosta (niente cambio)", not vis(pg, "#cq") and not vis(pg, "#cb"))
    chk(T+"B3 niente «×» sulla scheda, c'è «Ricomincia»", pg.evaluate("!$('cx')") and vis(pg, "#camAgain"))
    chk(T+"B3 chip formato tutti disabilitati", pg.evaluate("[...document.querySelectorAll('#chips .chip')].every(b=>b.disabled)"))
    # 0.12.0 (request 4): step 1 keeps "Modifica", which changes the camera only; the resolution stays locked
    chk(T+"B3 band (0.12.0): step 1 \"Modifica\" visible (changes camera), resolution edit hidden, resolution hint visible",
        vis(pg, "#ed2") and not vis(pg, "#ed3") and not vis(pg, "#camLockHint") and vis(pg, "#camLockHintR"))
    chk(T+"B3 risoluzione: campo in sola lettura, preset/pulsanti nascosti",
        pg.evaluate("$('mpIn').readOnly&&$('mpOk').disabled&&$('mpClear').disabled") and not vis(pg, "#mpPresets"))
    mpn = pg.evaluate("$('mpCam').innerText")
    chk(T+"B3 nota risoluzione senza «Puoi cambiarla», con «Ricomincia»", "Puoi cambiarla" not in mpn and "Ricomincia" in mpn, mpn)
    fn = pg.evaluate("$('fmtNote').innerText")
    chk(T+"B3 nota formato senza «Se scegli un altro formato»", "Se scegli un altro formato" not in fn and "Ricomincia" in fn, fn)
    if w == 390: pg.screenshot(path=f"{SHOTS}after-{w}-xe5-locked-card.png")
    pg.click("#n3"); pg.wait_for_timeout(400)
    chk(T+"passo 1 → obiettivo", st(pg)["pop"] == 0)
    lens(pg, "XF 23mm f/2", "23mm f/2 R"); s = st(pg)
    chk(T+"B2 obiettivo scelto: flusso completo", s["ready"] and s["lens"] and s["sel"] == "apsc-fuji", s)
    chk(T+"B2 etichetta n1 = «Mostra il risultato su APS-C 1.5x →»", s["n1"] == "Mostra il risultato su APS-C 1.5x →", s["n1"])
    chk(T+"B2 nessun pulsante «Avanti: formato del sensore»", "formato del sensore" not in pg.evaluate("document.body.innerText"))
    chk(T+"B2 popover chiuso a flusso completo", s["pop"] == -1, s)
    settle(pg); t = top_of(pg, "#rapido"); vh = pg.evaluate("innerHeight")
    # Same rule as showResult() since 0.12.0: no scroll when the result card already starts in the upper 35% of
    # the viewport (font metrics differ between machines, so the card can land just above that line).
    chk(T+"B2 scheda del risultato in vista (non «Perché cambia»)", t is not None and -5 <= t <= max(200, vh * .35), (t, vh))
    ph = top_of(pg, "#pairH")
    chk(T+"B2 «Perché cambia» non in cima", ph is None or ph > 300, ph)
    chk(T+"B2 risultato 23 mm f/2 su APS-C 1.5x = 35 mm f/3,1", pg.evaluate("$('qFoc').innerText") == "35 mm" and pg.evaluate("$('qAp').innerText") == "f/3,1")
    if w == 390: pg.screenshot(path=f"{SHOTS}after-{w}-xe5-xf23-result.png")
    # riaprire il passo obiettivo e premere il pulsante: va al risultato e mette il fuoco sulla scheda
    pg.evaluate("window.scrollTo(0,0)"); pg.click("#ed0"); pg.wait_for_timeout(400)
    chk(T+"B2 n1 riaperto: etichetta corretta", st(pg)["n1"] == "Mostra il risultato su APS-C 1.5x →", st(pg)["n1"])
    pg.click("#n1"); pg.wait_for_timeout(900)
    settle(pg); t = top_of(pg, "#rapido"); a = pg.evaluate("document.activeElement.id")
    chk(T+"B2 tap su n1 → scheda del risultato (fuoco su #rapidoCard)", -5 <= (t or -999) <= 200 and a == "rapidoCard", (t, a))
    # ---------- B3: nessun'altra via cambia il formato ----------
    pg.evaluate("choose('m43')"); pg.wait_for_timeout(300)
    chk(T+"B3 choose() di un altro formato ignorato", st(pg)["sel"] == "apsc-fuji")
    pg.evaluate("document.querySelector('#list .rowx[data-id=\"ff\"]').click()"); pg.wait_for_timeout(300)
    chk(T+"B3 riga della tabella ignorata", st(pg)["sel"] == "apsc-fuji" and st(pg)["cam"] == "fujifilm-x-e5")
    pg.evaluate("document.querySelector('#list .rowx[data-id=\"ff\"]').focus()"); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
    chk(T+"B3 tastiera sulla tabella ignorata", st(pg)["sel"] == "apsc-fuji")
    chk(T+"B3 righe della tabella aria-disabled", pg.evaluate("document.querySelector('#list .rowx[data-id=\"ff\"]').getAttribute('aria-disabled')") == "true")
    pg.evaluate("spApply({type:'f',f:FI['ff']})"); pg.wait_for_timeout(400)
    chk(T+"B3 ricerca globale: formato ignorato", st(pg)["sel"] == "apsc-fuji")
    pg.evaluate("visMPSet(61)"); pg.wait_for_timeout(200)
    chk(T+"B3 risoluzione non modificabile", st(pg)["mp"] == 40.2)
    pg.evaluate("openStep(2)"); pg.wait_for_timeout(200)
    pg.evaluate("localStorage.setItem('equivFF.mp','99')"); pg.reload(); pg.wait_for_timeout(900); s = st(pg)
    chk(T+"B3 ricarica: fotocamera e blocco restano, MP dalla fotocamera", s["locked"] and s["mp"] == 40.2 and s["sel"] == "apsc-fuji", s)
    chk(T+"B3 band after reload (0.12.0: \"Modifica\" to change camera)", vis(pg, "#ed2") and not vis(pg, "#ed3") and not vis(pg, "#camLockHint"))
    if w == 1280: pg.screenshot(path=f"{SHOTS}after-{w}-locked-varband.png")
    # ---------- B4: Ricomincia ----------
    pg.evaluate("visOpen(2)"); pg.wait_for_timeout(300); pg.click("#camAgain"); pg.wait_for_timeout(900); s = st(pg)
    chk(T+"B4 Ricomincia (scheda): fotocamera tolta, risoluzione tolta, niente blocco", not s["cam"] and s["mp"] is None and not s["locked"] and s["csel"] == "", s)
    chk(T+"B4 Ricomincia: passo 1 aperto, «Formato sensore» disponibile", s["pop"] == 2 and not s["tabF"] and vis(pg, "#camSeg") and not s["lens"], s)
    chk(T+"B4 Ricomincia: «Modifica» di nuovo visibili", vis(pg, "#ed2") and vis(pg, "#ed3") and not vis(pg, "#camLockHint"))
    pg.click("#tabF"); pg.wait_for_timeout(300); pg.locator('#chips .chip[data-id="m43"]').click(); pg.wait_for_timeout(300)
    chk(T+"B4 dopo Ricomincia: formato scelto a mano", st(pg)["sel"] == "m43" and not st(pg)["locked"])
    pg.evaluate("visOpen(3)"); pg.wait_for_timeout(300); pg.fill("#mpIn", "20"); pg.click("#mpOk"); pg.wait_for_timeout(300)
    chk(T+"B4 percorso formato: risoluzione manuale modificabile", st(pg)["mp"] == 20)
    pg.evaluate("visOpen(2)"); pg.wait_for_timeout(200); pg.click("#n3"); pg.wait_for_timeout(300)
    lens(pg, "50mm f/1.8", "50mm"); s = st(pg)
    chk(T+"percorso formato: risultato, n1 corretto, popover chiuso", s["ready"] and s["n1"].startswith("Mostra il risultato su M4/3") and s["pop"] == -1, s)
    pg.click("#again"); pg.wait_for_timeout(900); s = st(pg)
    chk(T+"Ricomincia (percorso formato) non azzera la risoluzione manuale", s["mp"] == 20 and not s["lens"], s)
    # Ricomincia dalla scheda viola con fotocamera
    fresh(pg); cam(pg, "D5", "Nikon D5"); pg.click("#n3"); pg.wait_for_timeout(300); lens(pg, "AF-S 50", "AF-S 50mm f/1.8 G")
    pg.click("#again"); pg.wait_for_timeout(900); s = st(pg)
    chk(T+"B4 Ricomincia (scheda viola) toglie la fotocamera", not s["cam"] and s["mp"] is None and s["pop"] == 2, s)
    chk(T+"nessun errore JS", not pg.errs, pg.errs[:3])
    b.close()
  # ---------- tastiera + contrasto (tema scuro) ----------
  for scheme in ("dark", "light"):
    b, pg = new(p, 1280, False, scheme)
    pg.evaluate("visOpen(2)"); pg.wait_for_timeout(400)
    chk(f"[{scheme}] fuoco sul campo di ricerca", pg.evaluate("document.activeElement.id") == "cq")
    pg.keyboard.type("X-T5"); pg.wait_for_timeout(300); pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter"); pg.wait_for_timeout(500)
    chk(f"[{scheme}] tastiera: fotocamera scelta, fuoco su Avanti", visCam_ok := pg.evaluate("visCam.locked()&&document.activeElement.id==='n3'"))
    pg.keyboard.press("Shift+Tab"); a = pg.evaluate("document.activeElement.id||document.activeElement.className")
    chk(f"[{scheme}] Shift+Tab da Avanti raggiunge la scheda (Ricomincia o RCE)", a in ("camAgain", "rce"), a)
    c = pg.evaluate("""()=>{const b=$('camAgain'),s=getComputedStyle(b);const h=$('camLockHint');const hs=getComputedStyle(h);
       let bg=null,e=h;while(e){const c=getComputedStyle(e).backgroundColor;if(c&&c!=='rgba(0, 0, 0, 0)'&&!c.endsWith(', 0)')){bg=c;break}e=e.parentElement}
       let bg2=null;e=$('camLockTxt');const ts=getComputedStyle(e).color;while(e){const c=getComputedStyle(e).backgroundColor;if(c&&c!=='rgba(0, 0, 0, 0)'&&!c.endsWith(', 0)')){bg2=c;break}e=e.parentElement}
       return {fg:s.color,bg:s.backgroundColor,hfg:hs.color,hbg:bg,tfg:ts,tbg:bg2}}""")
    chk(f"[{scheme}] contrasto «Ricomincia» ≥ 4,5", cr(c["fg"], c["bg"]) >= 4.5, (c, cr(c["fg"], c["bg"])))
    chk(f"[{scheme}] contrasto avviso fascia ≥ 4,5", c["hbg"] and cr(c["hfg"], c["hbg"]) >= 4.5, c)
    chk(f"[{scheme}] contrasto testo blocco ≥ 4,5", c["tbg"] and cr(c["tfg"], c["tbg"]) >= 4.5, c)
    pg.keyboard.press("Tab"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    chk(f"[{scheme}] tastiera: Avanti → passo obiettivo con fuoco sulla ricerca", pg.evaluate("visPop.i===0&&document.activeElement.id==='q'"))
    pg.screenshot(path=f"{SHOTS}after-1280-{scheme}-kbd.png")
    chk(f"[{scheme}] nessun errore JS", not pg.errs, pg.errs[:3])
    b.close()
print(f"PASS {len(OK)} / FAIL {len(FAIL)}")
for f in FAIL: print(" -", f)
sys.exit(1 if FAIL else 0)

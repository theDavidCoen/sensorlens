#!/usr/bin/env python3
"""v9j (0.10.0): passo 1 «Fotocamera o formato», compilazione automatica della risoluzione,
regola «niente stime», rinomina APS-C 1.5x, «Consigliato dal produttore», niente Lenstip,
motore invariato, CSP, accessibilità (tastiera, contrasto AA, reduced-motion, tema scuro)."""
import hashlib, json, os, re, sys
from playwright.sync_api import sync_playwright
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHROME = os.environ.get("CHROME") or None  # None = Playwright bundled Chromium
# CSP of 0.9.0 (v9i): 0.10.0 must not add any origin.
CSP_090 = "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; manifest-src 'self'; worker-src 'self'"
R = []
def chk(n, ok, info=""):
    R.append((n, bool(ok))); print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"  -> {str(info)[:400]}"))
def lin(c):
    c = c / 255.0; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def lum(rgb):
    r, g, b = [float(x) for x in re.findall(r"[\d.]+", rgb)[:3]]; return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
def cr(a, b):
    L1, L2 = lum(a), lum(b); return (max(L1, L2) + 0.05) / (min(L1, L2) + 0.05)

# ---------------- controlli statici ----------------
H = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
v8 = open(os.path.join(REPO, "src", "v9e", "script_v8.js"), encoding="utf-8").read()
chk("script_v8.js invariato (f1ec30d2…)", hashlib.sha256(v8.encode()).hexdigest().startswith("f1ec30d2"))
REN = [('n:"APS-C Fuji",s:"APS-C Fuji",d:"anche Sony e Nikon",', 'n:"APS-C 1.5x",s:"APS-C 1.5x",d:"Fujifilm X, Sony APS-C, Nikon DX, Pentax",'),
       ('"apsc-fuji":["apsc","aps-c","aps c",', '"apsc-fuji":["apsc","aps-c","aps c","aps-c 1.5x","apsc 1.5x","apsc15",'), ("APS-C Fuji", "APS-C 1.5x"),
       # 0.11.0 (v9j.3/v9j.4): labels only (no brand names) and aliases; sizes and formula unchanged (full check in tests/v9j4/test_v9j4_formats.py)
       ('n:"APS-C Canon",s:"APS-C Canon",w:22.3', 'n:"APS-C 1.6x",s:"APS-C 1.6x",d:"Canon EF-S, RF-S ed EF-M",w:22.3'),
       ('s:"Fuji GFX",d:"Fuji GFX, Hasselblad X2D e 907X"', 's:"MF 44×33",d:"Fujifilm GFX, Hasselblad X1D, X2D e 907X"'),
       ('n:"Hasselblad 53×40",s:"Hasselblad H6D",d:"H6D-100c e 400c"', 'n:"Medio formato 53×40",s:"MF 53×40",d:"Hasselblad H6D-100c e 400c"'),
       ('"canon aps-c","ef-s"', '"canon aps-c","aps-c 1.6x","apsc 1.6x","ef-s"'),
       ('"44x33","x2d"', '"medio formato 44","mf 44","44x33","x1d","x2d"'),
       ('"h6d":["h6d","53x40"', '"h6d":["h6d","medio formato 53","mf 53","53x40"')]
def ren(l):
    for a, b in REN: l = l.replace(a, b)
    return l
L8 = [l for l in v8.splitlines() if l.strip()]
miss9i = {l for l in L8 if "@@" in l}   # build placeholders, replaced when the page is assembled
miss = [l for l in L8 if l not in miss9i and ren(l) not in H]
chk("motore: ogni riga di script_v8 presente nella v9j (solo etichette rinominate)", not miss, miss[:3])
chk("motore: misure del formato APS-C 1.5x invariate (23,5 × 15,6 mm)", 'id:"apsc-fuji",n:"APS-C 1.5x",s:"APS-C 1.5x",d:"Fujifilm X, Sony APS-C, Nikon DX, Pentax",w:23.5,h:15.6,' in H)
chk("rinomina: nessun «APS-C Fuji» nella pagina", "APS-C Fuji" not in H and "aps-c fuji" not in H.lower())
chk("id interno apsc-fuji conservato (preferenze salvate, lenses.json)", 'id:"apsc-fuji"' in H)
chk("nessun riferimento a Lenstip", "lenstip" not in H.lower())
chk("nessun «Adatto» come giudizio (solo «Consigliato dal produttore»)", '"Adatto"' not in H and "**Adatto**" not in H and 'lv==="adatto"?"Consigliato dal produttore"' in H)
chk("DxOMark sopra l'85% non dà un giudizio positivo", 'if(ratio>=PMPIX_ADATTO){level="dato_non_disponibile"' in H)
csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', H)
chk("CSP identica alla 0.9.0 (nessuna nuova origine)", csp and csp.group(1) == CSP_090, csp and csp.group(1))
mod = H[H.index("/* ================= v9j"):]
mod = mod[:mod.index("</script>")]
ext = sorted(set(re.findall(r"https?://[a-z0-9.-]+", mod)) - {"https://www.rcefoto.com"})  # base dei link «Vedi su RCE Foto» (solo href)
chk("modulo v9j: nessuna URL esterna caricata (solo link testuali)", ext == [], ext)
m = re.search(r"/\*CAMERAS_START\*/(.*?)/\*CAMERAS_END\*/", H, re.S)
D = json.loads(m.group(1).replace("<\\/", "</")) if m else {}
cams = D.get("cameras", [])
chk("elenco fotocamere incorporato", len(cams) >= 100, len(cams))
chk("data di aggiornamento nel file fotocamere", bool(D.get("updated_at")))
ok = [c for c in cams if c["st"] == "ok"]; nd = [c for c in cams if c["st"] == "nd"]
chk("ogni fotocamera «ok» ha formato, MP, fonte https e data", all(c.get("fmt") and c.get("mp") and c.get("src", "").startswith("https://") and c.get("chk") for c in ok))
chk("nessuna fotocamera senza dati ha formato o MP (niente stime)", all(not any(k in c for k in ("fmt", "mp", "sw", "sh", "src")) for c in nd))
chk("foto locali (cam-img/…webp)", all(c["img"].startswith("cam-img/") for c in cams if c.get("img")))
OFF = r"([a-z0-9-]+\.)*(sony\.com|sony\.jp|fujifilm-x\.com|fujifilm\.com|fujifilm\.co\.jp|fujifilm-dsc\.com|nikon\.com|nikon-image\.com|nikonimglib\.com|nikonusa\.com|canon-europe\.com|global\.canon|ricoh-imaging\.co\.jp|sigma-global\.com|hasselblad\.com|panasonic\.com|panasonic\.jp|omsystem\.com|olympus\.co\.jp|leica-camera\.com|pixii\.fr)(:\d+)?/"
def official_url(u):
    m = re.match(r"https://web\.archive\.org/web/\d+(id_)?/(https?://.*)$", u)     # pagina ufficiale archiviata
    return bool(re.match(r"https?://" + OFF, m.group(2))) if m else bool(re.match(r"https://" + OFF, u))
off = [c for c in cams if c.get("sourceType") == "official"]; un = [c for c in cams if c.get("sourceType") == "unofficial-corroborated"]
chk("ogni fotocamera con dati ha sourceType official o unofficial-corroborated", all(c.get("sourceType") in ("official", "unofficial-corroborated") for c in cams if c["st"] != "nd"))
chk("fonti ufficiali: solo domini del produttore (anche archiviati)", all(official_url(c["src"]) for c in off), [c["src"] for c in off if not official_url(c["src"])][:5])
hostof = lambda u: re.sub(r"^www\.", "", re.match(r"https://([^/]+)", u).group(1))
chk("dati non ufficiali: almeno 2 fonti https di siti diversi, Wikipedia esclusa dal conteggio, ognuna con riga citata e data",
    all(len({hostof(x["url"]) for x in c.get("sources", []) if "wikipedia.org" not in x["url"]}) >= 2
        and all(x["url"].startswith("https://") and x.get("quote") and x.get("checked") for x in c["sources"]) for c in un), [c["n"] for c in un])
chk("dati non ufficiali: nessuna fonte del produttore (altrimenti sarebbero ufficiali)", all(not official_url(x["url"]) for c in un for x in c["sources"]))
chk("D.by_source_type coerente con le schede", D.get("by_source_type", {}).get("official") == len(off) and D.get("by_source_type", {}).get("unofficial-corroborated") == len(un), D.get("by_source_type"))
sw = open(os.path.join(REPO, "site", "sw.js")).read()
chk("SW: cache sensorlens-v9l-*", 'const VERSION = "sensorlens-v9l-3";' in sw)
chk("SW: fotocamere.json network-first e precache", "fotocamere" in sw.split("NETWORK_FIRST")[1][:120] and '"fotocamere.json"' in sw)
chk("SW: cam-img cache-first", "(lens|cam)-img" in sw)

# ---------------- browser ----------------
def launch(p, w=1280, h=900, scheme="light", mobile=False, reduced=False):
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, is_mobile=mobile, has_touch=mobile,
                        locale="it-IT", reduced_motion="reduce" if reduced else "no-preference")
    pg = ctx.new_page(); errs, third = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("request", lambda r: third.append(r.url) if not re.match(r"^(http://(127\.0\.0\.1|localhost)|data:|blob:)", r.url) else None)
    pg.goto(URL, wait_until="domcontentloaded"); pg.wait_for_timeout(500)
    return b, pg, errs, third
J = lambda pg, s: pg.evaluate(s)
with sync_playwright() as p:
    b, pg, errs, third = launch(p)
    st = J(pg, """()=>({ids:[...document.querySelectorAll('#steps>.step')].map(s=>s.id),
       num:$('st3').querySelector('.num')?.textContent, t:$('st3t')?.textContent, cur:FL.cur, first:visFirstUnset(),
       vb:[...document.querySelectorAll('.varband .vb b')].map(x=>x.textContent),
       tabs:[$('tabC')?.textContent,$('tabF')?.textContent], role:$('camSeg')?.getAttribute('role'),
       sel:[$('tabC').getAttribute('aria-selected'),$('tabF').getAttribute('aria-selected')],
       nums:[$('st1').querySelector('.num')?.textContent,$('st2').querySelector('.num')?.textContent]})""")
    chk("passo 1 = Fotocamera o formato (primo nel flusso)", st["ids"][0] == "st3" and st["num"] == "1" and st["t"] == "Fotocamera o formato", st)
    chk("obiettivo = passo 2, apertura = passo 3", st["nums"] == ["2", "3"], st["nums"])
    chk("prima variabile da impostare: fotocamera o formato", st["first"] == 2 and st["cur"] == 2, st)
    chk("fascia variabili: «Fotocamera o formato» per prima", st["vb"][0] == "Fotocamera o formato", st["vb"])
    chk("due scelte: «Seleziona macchina fotografica» o «Formato sensore»", st["tabs"] == ["Seleziona macchina fotografica", "Formato sensore"] and st["role"] == "tablist", st)
    chk("scheda fotocamera selezionata all'inizio", st["sel"] == ["true", "false"], st["sel"])
    chk("catalogo: data di aggiornamento in pagina", "aggiornato" in J(pg, "()=>$('camN').textContent") and "fotocamere:" in J(pg, "()=>$('updCam').textContent"))
    # apertura del passo dalla fascia e focus sulla ricerca
    pg.click("#ed2"); pg.wait_for_timeout(500)
    o = J(pg, "()=>({i:visPop.i, f:document.activeElement&&document.activeElement.id})")
    chk("Modifica apre il passo 1 con il focus sulla ricerca", o["i"] == 2 and o["f"] == "cq", o)
    # ricerca + tastiera
    pg.keyboard.type("x-t5"); pg.wait_for_timeout(400)
    res = J(pg, "()=>({n:document.querySelectorAll('#cres .copt').length, t:[...document.querySelectorAll('#cres .copt')].map(o=>o.innerText.replace(/\\s+/g,' ')).slice(0,3), img:(document.querySelector('#cres .copt img')||{}).getAttribute?.('src'), exp:$('cq').getAttribute('aria-expanded'), role:(document.querySelector('#cres .copt')||{}).getAttribute?.('role')})")
    chk("ricerca «x-t5» trova la Fujifilm X-T5", res["n"] >= 1 and "X-T5" in res["t"][0], res)
    chk("risultati come listbox accessibile (role=option, aria-expanded)", res["exp"] == "true" and res["role"] == "option", res)
    chk("foto della fotocamera dalla cache locale", (res["img"] or "").startswith("cam-img/"), res["img"])
    pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter"); pg.wait_for_timeout(500)
    a = J(pg, """()=>({cam:visCam.get()&&visCam.get().n, sel:S.sel, d2:FL.done[2], mp:visMPGet(), auto:localStorage.getItem('equivFF.mpAuto'),
        mpCam:$('mpCam').hidden?'':$('mpCam').innerText, vb3:$('vb3').innerText, vb4:$('vb4').innerText,
        card:$('csel').innerText, src:[...document.querySelectorAll('#csel a')].map(a=>a.href), chip:(document.querySelector('#chips .chip[data-id="apsc-fuji"]')||{}).innerText,
        orig:localStorage.getItem('equivFF.origine')})""")
    chk("tastiera: freccia giù + Invio sceglie la fotocamera", a["cam"] == "Fujifilm X-T5", a)
    chk("formato dalla fotocamera: APS-C 1.5x", a["sel"] == "apsc-fuji" and a["d2"], a)
    chk("risoluzione compilata da sola: 40,2 MP", abs((a["mp"] or 0) - 40.2) < 0.01 and a["auto"], a)
    chk("fascia: risoluzione 40,2 MP", "40,2" in a["vb4"], a["vb4"])
    chk("fascia: nome fotocamera e formato", "X-T5" in a["vb3"] and "APS-C 1.5x" in a["vb3"], a["vb3"])
    chk("nota risoluzione con fonte ufficiale", "X-T5" in a["mpCam"] and "fujifilm" in a["mpCam"].lower(), a["mpCam"])
    chk("scheda: fonte ufficiale con data di controllo", any("fujifilm-x.com" in u for u in a["src"]) and re.search(r"\d{2}/\d{2}/\d{4}", a["card"]), a)
    chk("scheda: link RCE Foto", any("rcefoto.com/scheda-prodotto/" in u for u in a["src"]), a["src"])
    chk("chip formato: «APS-C 1.5x»", (a["chip"] or "").startswith("APS-C 1.5x"), a["chip"])
    # parità del calcolo con il formato scelto dalla macchina
    J(pg, "()=>{setMode('mm');const f=$('foc'),ap=$('ap');f.value='23';f.dispatchEvent(new Event('input',{bubbles:true}));ap.value='1.8';ap.dispatchEvent(new Event('input',{bubbles:true}));invalidate()}")
    pg.wait_for_timeout(300)
    eq = J(pg, "()=>({f:($('rFoc')||{}).innerText||'', a:($('rAp')||{}).innerText||''})")
    chk("parità: 23 mm f/1.8 su APS-C 1.5x = 35 mm f/2,8", "35" in eq["f"] and ("2,8" in eq["a"] or "2.8" in eq["a"]), eq)
    # v9j.1: con la fotocamera scelta i MP non si cambiano a mano (prima la v9j lo consentiva)
    J(pg, "()=>visMPSet(26)"); pg.wait_for_timeout(200)
    m2 = J(pg, "()=>({mp:visMPGet(), auto:localStorage.getItem('equivFF.mpAuto'), cam:!!visCam.get()})")
    chk("v9j.1: MP della fotocamera non modificabili", abs((m2["mp"] or 0) - 40.2) < .01 and m2["auto"] and m2["cam"], m2)
    pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(600)
    r2 = J(pg, "()=>({cam:visCam.get()&&visCam.get().id, sel:S.sel, mp:visMPGet()})")
    chk("dopo il ricaricamento la fotocamera resta scelta", r2["cam"] == "fujifilm-x-t5" and r2["sel"] == "apsc-fuji" and abs((r2["mp"] or 0) - 40.2) < .01, r2)
    # v9j.1: con la fotocamera la scheda «Formato sensore» non si apre; si passa da «Ricomincia»
    J(pg, "()=>{visOpen(2);visCam.tab('fmt')}"); pg.wait_for_timeout(200)
    chk("v9j.1: scheda «Formato sensore» bloccata con la fotocamera", J(pg, "()=>$('camSeg').dataset.m") == "cam" and J(pg, "()=>$('tabF').disabled"))
    pg.click("#camAgain"); pg.wait_for_timeout(600)
    J(pg, "()=>{visOpen(2);visCam.tab('fmt')}"); pg.wait_for_timeout(200)
    pg.click('#chips .chip[data-id="ff"]'); pg.wait_for_timeout(300)
    c3 = J(pg, "()=>({cam:visCam.get(), sel:S.sel, mp:visMPGet(), orig:localStorage.getItem('equivFF.origine')})")
    chk("Ricomincia + formato: fotocamera tolta, MP automatici svuotati", c3["cam"] is None and c3["sel"] == "ff" and c3["mp"] is None and c3["orig"] == "fmt", c3)
    # formato scelto: MP restano manuali e facoltativi
    pg.click('#chips .chip[data-id="m43"]'); pg.wait_for_timeout(300)
    c4 = J(pg, "()=>({sel:S.sel, mp:visMPGet(), d2:FL.done[2]})")
    chk("formato sensore scelto: risoluzione non compilata (manuale, facoltativa)", c4["sel"] == "m43" and c4["mp"] is None, c4)
    # tastiera sulle schede
    pg.focus("#tabF"); pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(150)
    k = J(pg, "()=>({m:$('camSeg').dataset.m, f:document.activeElement.id, pc:$('paneC').hidden, pf:$('paneF').hidden})")
    chk("tastiera: frecce tra le schede (roving tabindex)", k["m"] == "cam" and k["f"] == "tabC" and not k["pc"] and k["pf"], k)
    # regola «niente stime»: modello senza dati
    # se il catalogo non ha più modelli senza dati, se ne aggiunge uno di prova (solo in questa pagina)
    J(pg, """()=>{const D=visCam.db();if(D.L.some(c=>c.st==='nd'))return;
      const cams=D.L.map(({i,_k,_k2,...r})=>r);cams.push({id:'prova-senza-dati',b:'Prova',n:'Prova Senza Dati X1',u:'/scheda-prodotto/prova/',k:'',p:'',st:'nd'});
      visCam.setDB({updated_at:D.upd,base:D.base,cameras:cams})}""")
    ndid = J(pg, "()=>{const c=visCam.db().L.find(c=>c.st==='nd');return c.id}")
    J(pg, "()=>visMPSet(null)")
    before = J(pg, "()=>S.sel")
    pg.fill("#cq", ""); pg.fill("#cq", J(pg, f"()=>visCam.db().byId.get('{ndid}').n")); pg.wait_for_timeout(400)
    fl = J(pg, "()=>[...document.querySelectorAll('#cres .copt')].map(o=>o.innerText.replace(/\\s+/g,' '))[0]")
    chk("modello senza dati segnalato nell'elenco: «Dati sensore non disponibili»", fl and "Dati sensore non disponibili" in fl, fl)
    pg.locator("#cres .copt").first.click(); pg.wait_for_timeout(400)
    n1 = J(pg, "()=>({cam:visCam.get()&&visCam.get().st, sel:S.sel, mp:visMPGet(), tab:$('camSeg').dataset.m, card:$('csel').innerText, note:$('fmtNote').hidden?'':$('fmtNote').innerText})")
    chk("senza dati: nessun formato né MP indovinati", n1["cam"] == "nd" and n1["sel"] == before and n1["mp"] is None, n1)
    chk("senza dati: messaggio chiaro e passaggio al formato", "Dati sensore non disponibili" in n1["card"] and n1["tab"] == "fmt", n1)
    # blocco del formato del passo 1 quando si sceglie un obiettivo di altro innesto
    J(pg, "()=>{visCam.drop();visCam.tab('fmt')}"); pg.click('#chips .chip[data-id="ff"]'); pg.wait_for_timeout(200)
    J(pg, "()=>{setMode('rce');visOpen(0)}"); pg.wait_for_timeout(200)
    pg.fill("#q", "XF 23mm f/1.4 R LM WR"); pg.wait_for_timeout(400)
    names = J(pg, "()=>[...document.querySelectorAll('#lres .opt,#lres .so')].map(o=>o.innerText)")
    i = next((k for k, n in enumerate(names) if "XF 23mm" in n), None)
    if i is not None:
        pg.locator("#lres .opt, #lres .so").nth(i).click(); pg.wait_for_timeout(400)
    lk = J(pg, "()=>({sel:S.sel, lens:S.lens&&S.lens.fmt, note:(document.querySelector('#lsel .v9j-ln')||{}).innerText||''})")
    chk("formato del passo 1 non sovrascritto dall'obiettivo", i is not None and lk["sel"] == "ff" and lk["lens"] == "apsc-fuji", lk)
    chk("avviso vignettatura per obiettivo di formato più piccolo", "vignettare" in lk["note"], lk["note"])
    chk("niente errori JavaScript", not errs, errs[:3])
    chk("nessuna richiesta a terzi", not third, third[:5])
    b.close()

    # contesto nuovo senza scelta al passo 1: obiettivo prima → il formato dall'innesto va confermato
    b, pg, errs, third = launch(p)
    J(pg, "()=>{setMode('rce');visOpen(0)}"); pg.wait_for_timeout(200)
    pg.fill("#q", "XF 23mm f/1.4 R LM WR"); pg.wait_for_timeout(400)
    names = J(pg, "()=>[...document.querySelectorAll('#lres .opt,#lres .so')].map(o=>o.innerText)")
    i = next((k for k, n in enumerate(names) if "XF 23mm" in n), 0)
    pg.locator("#lres .opt, #lres .so").nth(i).click(); pg.wait_for_timeout(400)
    s5 = J(pg, "()=>({sel:S.sel, n1:$('n1').innerText})")
    chk("senza passo 1: formato dall'innesto (comportamento v9i)", s5["sel"] == "apsc-fuji", s5)
    pg.click("#n1"); pg.wait_for_timeout(400)
    chk("«Avanti» porta alla conferma di fotocamera o formato", J(pg, "()=>visPop.i") == 2 and "formato" in s5["n1"].lower(), s5)
    b.close()

    # dati non ufficiali concordi (regola delle 2 fonti): etichetta visibile con i link alle fonti
    b, pg, errs, third = launch(p)
    J(pg, "()=>visOpen(2)"); pg.wait_for_timeout(300)
    unid = J(pg, "()=>{const c=visCam.db().L.find(c=>c.st==='ok'&&c.sourceType==='unofficial-corroborated');return c&&c.id}")
    offid = J(pg, "()=>{const c=visCam.db().L.find(c=>c.st==='ok'&&c.sourceType==='official');return c&&c.id}")
    chk("catalogo: almeno un modello con dati non ufficiali concordi", bool(unid), unid)
    if unid:
        pg.fill("#cq", J(pg, f"()=>visCam.db().byId.get('{unid}').n")); pg.wait_for_timeout(400)
        fl = J(pg, "()=>{const o=document.querySelector('#cres .copt');return o&&{t:o.innerText,tag:!!o.querySelector('.unoff')}}")
        chk("elenco: «Dato non ufficiale» accanto a formato e MP", fl and fl["tag"] and "Dato non ufficiale" in fl["t"], fl)
        pg.locator("#cres .copt").first.click(); pg.wait_for_timeout(400)
        u1 = J(pg, f"""()=>{{const c=visCam.db().byId.get('{unid}');const card=$('csel');const mpn=$('mpCam');
          return {{st:visCam.get()&&visCam.get().id, sel:S.sel, fmt:c.fmt, mp:visMPGet(), cmp:c.mp, card:card.innerText,
                   tag:card.querySelectorAll('.unoff').length, links:[...card.querySelectorAll('.csrc-un a')].map(a=>a.href),
                   srcs:c.sources.map(x=>x.url), mpn:mpn&&!mpn.hidden?mpn.innerText:'', mptag:!!(mpn&&mpn.querySelector('.unoff')),
                   mplinks:mpn?[...mpn.querySelectorAll('a')].map(a=>a.href):[], fn:$('fmtNote').innerText}}}}""")
        chk("scheda: formato e MP compilati dal dato non ufficiale", u1["st"] == unid and u1["sel"] == u1["fmt"] and u1["mp"] == u1["cmp"], u1)
        chk("scheda: etichetta «Dato non ufficiale» visibile", u1["tag"] >= 1 and "Dato non ufficiale" in u1["card"], u1["card"])
        chk("scheda: link a tutte le fonti (≥2)", len(u1["srcs"]) >= 2 and sorted(u1["links"]) == sorted(u1["srcs"]), (u1["links"], u1["srcs"]))
        chk("scheda: non parla di «specifiche ufficiali»", "specifiche ufficiali" not in u1["card"], u1["card"])
        chk("risoluzione compilata: etichetta e link alle fonti accanto ai MP", u1["mptag"] and sorted(u1["mplinks"]) == sorted(u1["srcs"]), u1["mpn"])
        chk("nota formato: «dato non ufficiale»", "dato non ufficiale" in u1["fn"], u1["fn"])
    if offid:
        J(pg, "()=>visCam.drop()")
        pg.fill("#cq", ""); pg.fill("#cq", J(pg, f"()=>visCam.db().byId.get('{offid}').n")); pg.wait_for_timeout(400)
        pg.locator("#cres .copt").first.click(); pg.wait_for_timeout(400)
        o1 = J(pg, "()=>({id:visCam.get()&&visCam.get().id, tag:document.querySelectorAll('#csel .unoff, #cres .unoff, #mpCam .unoff').length, card:$('csel').innerText})")
        chk("dato ufficiale: nessuna etichetta «Dato non ufficiale»", o1["tag"] == 0 and "specifiche ufficiali" in o1["card"], o1)
    # formato non previsto senza dimensioni in mm (es. Pentax Q7 «1/1,7 pollici»): si mostra il formato dichiarato
    fxid = J(pg, "()=>{const c=visCam.db().L.find(c=>c.st==='fx'&&!c.sw);return c&&c.id}")
    if fxid:
        J(pg, "()=>visCam.drop()")
        pg.fill("#cq", ""); pg.fill("#cq", J(pg, f"()=>visCam.db().byId.get('{fxid}').n")); pg.wait_for_timeout(400)
        fl = J(pg, "()=>{const o=document.querySelector('#cres .copt');return o&&o.innerText}")
        pg.locator("#cres .copt").first.click(); pg.wait_for_timeout(400)
        f1 = J(pg, "()=>$('csel').innerText")
        chk("formato non previsto senza mm: elenco e scheda senza «undefined»/NaN", fl and "undefined" not in fl + f1 and "NaN" not in fl + f1 and "dato non disponibile" in fl and "non le stimiamo" in f1, (fl, f1))
    chk("niente errori JavaScript (dati non ufficiali)", not errs, errs[:3])
    chk("nessuna richiesta a terzi (dati non ufficiali)", not third, third[:5])
    b.close()

    # contrasto AA, tema scuro, backdrop-filter, reduced-motion, mobile
    for scheme in ("light", "dark"):
        b, pg, errs, third = launch(p, scheme=scheme)
        J(pg, "()=>{visOpen(2)}"); pg.wait_for_timeout(300)
        pg.fill("#cq", "pentax q7"); pg.wait_for_timeout(400)   # v9j.3: the Canon 1D bodies now have a format
        cc = J(pg, """()=>{const f=document.querySelector('#cres .cflag');const t=$('tabC'),tf=$('tabF');
          const bg=e=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(c&&!/rgba\\(0, 0, 0, 0\\)|transparent/.test(c))return c}return 'rgb(255,255,255)'};
          const n=$('camN');
          const u=(()=>{$('cq').value='dmc-l1';$('cq').dispatchEvent(new Event('input',{bubbles:true}));return null})();
          return {flag:f&&[getComputedStyle(f).color,bg(f)], tab:[getComputedStyle(t).color,bg(t)], tabf:[getComputedStyle(tf).color,bg(tf)],
                  note:[getComputedStyle(n).color,bg(n)],
                  bf:[...document.querySelectorAll('#st3, #st3 *')].filter(e=>{const s=getComputedStyle(e);return (s.backdropFilter&&s.backdropFilter!=='none')}).length}}""")
        chk(f"[{scheme}] contrasto AA etichetta «Dati sensore non disponibili»", cc["flag"] and cr(*cc["flag"]) >= 4.5, cc["flag"])
        pg.wait_for_timeout(400)
        uc = J(pg, """()=>{const f=document.querySelector('#cres .unoff');const bg=e=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(c&&!/rgba\\(0, 0, 0, 0\\)|transparent/.test(c))return c}return 'rgb(255,255,255)'};return f&&[getComputedStyle(f).color,bg(f)]}""")
        chk(f"[{scheme}] contrasto AA etichetta «Dato non ufficiale»", uc and cr(*uc) >= 4.5, uc)
        chk(f"[{scheme}] contrasto AA schede", cr(*cc["tab"]) >= 4.5 and cr(*cc["tabf"]) >= 4.5, (cc["tab"], cc["tabf"], cr(*cc["tab"]), cr(*cc["tabf"])))
        chk(f"[{scheme}] contrasto AA nota catalogo", cr(*cc["note"]) >= 4.5, (cc["note"], cr(*cc["note"])))
        chk(f"[{scheme}] nessun backdrop-filter nel passo 1", cc["bf"] == 0, cc["bf"])
        b.close()
    b, pg, errs, third = launch(p, reduced=True)
    J(pg, "()=>visOpen(2)"); pg.wait_for_timeout(300)
    rm = J(pg, "()=>{const s=getComputedStyle($('camSeg'),'::before');return {d:s.transitionDuration, a:s.animationName}}")
    chk("reduced-motion: indicatore delle schede senza animazione", all(float(x.strip()[:-1] or 0) <= 0.01 for x in rm["d"].split(",")) , rm)
    b.close()
    b, pg, errs, third = launch(p, 390, 844, mobile=True)
    J(pg, "()=>visOpen(2)"); pg.wait_for_timeout(400)
    pg.fill("#cq", "sony a7"); pg.wait_for_timeout(400)
    ov = J(pg, "()=>({sw:document.documentElement.scrollWidth, w:document.documentElement.clientWidth, tabs:[$('tabC').getBoundingClientRect().height,$('tabF').getBoundingClientRect().height]})")
    chk("390 px: nessuno scorrimento orizzontale", ov["sw"] <= ov["w"] + 1, ov)
    chk("390 px: schede alte almeno 44 px (tocco)", min(ov["tabs"]) >= 44, ov["tabs"])
    chk("390 px: niente errori JavaScript", not errs, errs[:3])
    b.close()
n_ok = sum(1 for _, o in R if o)
print(f"\n{n_ok}/{len(R)} PASS")
sys.exit(0 if n_ok == len(R) else 1)

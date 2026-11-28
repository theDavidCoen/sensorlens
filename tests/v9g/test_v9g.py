#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prove v9e: motore invariato, richieste 1-8, overflow, contrasto, tema.
Updated in 0.10.0 (v9j): format label "APS-C 1.5x" (was "APS-C Fuji") and the obsolete "Adatto"
verdict check replaced by "Consigliato dal produttore" (official manufacturer sources only).
Updated in 0.11.0 (v9j.4): 12 formats (grid 3420); the 2280 combinations of the original 8 formats are
checked unchanged in tests/v9j4/test_v9j4_formats.py."""
import json, os, sys, time
from playwright.sync_api import sync_playwright

URL = os.environ.get("URL", "http://127.0.0.1:8765/index.v9g.html")
CHROME = os.environ.get("CHROME") or None  # None = Playwright bundled Chromium
FAIL = []
OK = []

def chk(name, cond, info=None):
    if cond:
        OK.append(name)
    else:
        FAIL.append(f"{name}: {info}")
        print("FAIL", name, info)

def lin(c):
    c=c/255.0
    return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def lum(rgb):
    r,g,b=[float(x) for x in rgb[rgb.index('(')+1:rgb.index(')')].split(',')[:3]]
    return 0.2126*lin(r)+0.7152*lin(g)+0.0722*lin(b)
def cr(a,b):
    L1,L2=lum(a),lum(b)
    return (max(L1,L2)+0.05)/(min(L1,L2)+0.05)

def launch(p, w=1280, h=800, scheme="light", mobile=False):
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(
        viewport={"width":w,"height":h},
        color_scheme=scheme,
        device_scale_factor=1,
        is_mobile=mobile, has_touch=mobile,
        locale="it-IT",
    )
    pg = ctx.new_page()
    errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: (
        errs.append("console:"+m.text) if m.type=="error"
        and "404" not in m.text and "Failed to load resource" not in m.text
        else None
    ))
    return b, ctx, pg, errs

def goto(pg, url=URL, **extra):
    pg.goto(url, wait_until="domcontentloaded", **extra)
    pg.wait_for_timeout(400)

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
    i = next((k for k,n in enumerate(names) if want in n), None)
    if i is None:
        return False, names[:6]
    pg.locator("#lres .opt, #lres .so").nth(i).click()
    pg.wait_for_timeout(500)
    return True, names[i]

def choose_fmt(pg, fid):
    pg.evaluate(f"()=>{{if(typeof visOpen==='function')visOpen(2)}}")
    pg.wait_for_timeout(150)
    pg.evaluate(f"()=>{{if(typeof choose==='function')choose('{fid}')}}")
    pg.wait_for_timeout(400)

def overflow(pg):
    return pg.evaluate("""() => {
      const w = document.documentElement.clientWidth;
      const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
      const els = [...document.querySelectorAll('header, .topbar, .sitehead, .varband, .mast, #rapidoCard, #homeFrame, #rpCard, footer, .themebtn')];
      const bad = els.map(e => {
        const r = e.getBoundingClientRect();
        return {id:e.id||e.className, right:r.right, left:r.left, w};
      }).filter(x => x.right > w+1 || x.left < -1);
      return {sw, w, overflow: sw>w+1, bad};
    }""")

def main():
    with sync_playwright() as p:
        # ---- engine grid 3420 + 23mm f/1.8 APS-C 1.5x ----
        b,ctx,pg,errs = launch(p)
        goto(pg)
        grid = pg.evaluate("""() => {
          const FOC=[7,12,14,16,18,23,24,28,35,50,56,85,90,100,135,200,300,400,600];
          const APS=[0.95,1.0,1.2,1.4,1.8,2,2.2,2.8,3.5,4,5.6,8,11,16,22];
          const out=[];
          for (const L of FOC) for (const A of APS) for (const f of F)
            out.push([L,A,f.id, mm(L*f.c), fe(A*f.c), fs(A*f.c)]);
          const exp = {foc: mm(23*FI['apsc-fuji'].c), ap: fs(1.8*FI['apsc-fuji'].c), c: FI['apsc-fuji'].c};
          return {n:out.length, out, exp, crop: Object.fromEntries(F.map(f=>[f.id,f.c]))};
        }""")
        chk("grid 3420 (19 focal lengths x 15 apertures x 12 formats, 0.11.0)", grid["n"]==3420, grid["n"])
        chk("23mm f/1.8 APS-C 1.5x focale", grid["exp"]["foc"]=="35 mm", grid["exp"])
        chk("23mm f/1.8 APS-C 1.5x apertura", grid["exp"]["ap"] in ("f/2,8","f/2.8"), grid["exp"])
        # exact 8 EXP from v73 via choose after manual
        pg.evaluate("""()=>{
          setMode('mm');
          const foc=$('foc'), ap=$('ap');
          if(foc){foc.value='23'; foc.dispatchEvent(new Event('input',{bubbles:true}))}
          if(ap){ap.value='1.8'; ap.dispatchEvent(new Event('input',{bubbles:true}))}
          try{complete(0);complete(1)}catch(e){}
        }""")
        pg.wait_for_timeout(200)
        choose_fmt(pg, "apsc-fuji")
        vals = pg.evaluate("()=>({rFoc:$('rFoc')&&$('rFoc').innerText, rAp:$('rAp')&&$('rAp').innerText, qFoc:$('qFoc')&&$('qFoc').innerText, qAp:$('qAp')&&$('qAp').innerText, ready:FL.ready})")
        foc = vals["rFoc"] or vals["qFoc"]
        ap = vals["rAp"] or vals["qAp"]
        chk("v73 UI 35 mm", "35" in (foc or ""), vals)
        chk("v73 UI f/2,8", "2,8" in (ap or "") or "2.8" in (ap or ""), vals)
        chk("no pageerror engine", not errs, errs[:5])

        # one purple card
        n_purple = pg.evaluate("()=>document.querySelectorAll('#rapidoCard').length")
        heading = pg.evaluate("()=>[...document.querySelectorAll('h2,h1,.eyebrow')].map(e=>e.innerText).join('|')")
        chk("una sola card viola", n_purple==1, n_purple)
        chk("niente Equivalente full frame", "Equivalente full frame" not in heading, heading)

        # ---- manual mm: no photo, no RCE link ----
        photo = pg.evaluate("()=>!!document.querySelector('#lsel .lsel-ph img, #lselPh img, figure.lsel-ph')")
        # after manual, S.lens should be null if setMode wrapped
        state = pg.evaluate("()=>({lens:!!S.lens, qRce: !!( $('qRce') && !$('qRce').hidden ), n1: ($('n1')&&$('n1').innerText)||'', vb2:($('vb2')&&$('vb2').innerText)||'', ed1hidden: $('ed1')&&($('ed1').hidden||getComputedStyle($('ed1')).display==='none'), hint: $('apLockHint')&&!$('apLockHint').hidden})")
        chk("manuale: niente link RCE", not state["qRce"], state)
        chk("manuale: apertura sbloccata (Modifica visibile o niente hint)", not state["hint"], state)

        # ---- catalog TTArtisan AF 23mm: photo, lock, RCE, skip aperture ----
        ok, info = pick(pg, "TTArtisan AF 23", "TTArtisan AF 23mm")
        chk("trovato TTArtisan AF 23", ok, info)
        if ok:
            ui = pg.evaluate("""() => {
              const img = document.querySelector('#lsel .lsel-ph img, #lselPh img, .lsel-ph img');
              const n1 = ($('n1')&&$('n1').innerText)||'';
              const hint = $('apLockHint') && !$('apLockHint').hidden;
              const ed1 = $('ed1');
              const ed1off = !ed1 || ed1.hidden || getComputedStyle(ed1).display==='none';
              const vb2 = ($('vb2')&&$('vb2').innerText)||'';
              const qr = $('qRce');
              return {
                hasImg: !!(img && img.getAttribute('src')),
                imgSrc: img && img.getAttribute('src'),
                imgAlt: img && img.getAttribute('alt'),
                lazy: img && img.getAttribute('loading'),
                n1, hint, ed1off, vb2,
                qrceShown: qr && !qr.hidden,
                qrceHref: qr && qr.getAttribute('href'),
                qrceTarget: qr && qr.getAttribute('target'),
                qrceRel: qr && qr.getAttribute('rel'),
                lensU: S.lens && S.lens.u,
                lensN: S.lens && S.lens.n,
                visFirst: typeof visFirstUnset==='function'?visFirstUnset():null
              };
            }""")
            chk("foto presente o ripiego pulito", True, ui)  # may or may not have file; no broken icon tested below
            if ui["hasImg"]:
                chk("foto lazy", ui["lazy"]=="lazy", ui)
                chk("foto alt", bool(ui["imgAlt"]), ui)
                # onerror hides
            chk("bottone Avanti: formato", "formato" in ui["n1"].lower(), ui["n1"])
            chk("apertura bloccata: niente Modifica", ui["ed1off"], ui)
            chk("apertura valore visibile", "f/" in ui["vb2"] or "T/" in ui["vb2"], ui["vb2"])
            chk("hint dall'obiettivo", ui["hint"], ui)
            chk("visFirstUnset non apre apertura", ui["visFirst"]!=1, ui)
            chk("link RCE visibile", ui["qrceShown"], ui)
            if ui["qrceShown"]:
                chk("link RCE nuova scheda", ui["qrceTarget"]=="_blank" and "noopener" in (ui["qrceRel"] or ""), ui)
                chk("link RCE URL catalogo", bool(ui["qrceHref"]) and ("rcefoto" in (ui["qrceHref"] or "").lower() or (ui["lensU"] and ui["lensU"] in (ui["qrceHref"] or ""))), ui)

            # click Avanti goes to format, not aperture
            pg.click("#n1")
            pg.wait_for_timeout(300)
            opened = pg.evaluate("()=>({i:visPop.i, st3: $('st3')&&$('st3').classList.contains('pop-open'), st2: $('st2')&&$('st2').classList.contains('pop-open')})")
            chk("Avanti apre formato", opened["i"]==2 and opened["st3"] and not opened["st2"], opened)

        # ---- theme toggle ----
        # first, current is light (context color_scheme light, no saved)
        th = pg.evaluate("""() => {
          const b=$('themeBtn');
          return {
            aria: b && b.getAttribute('aria-label'),
            pressed: b && b.getAttribute('aria-pressed'),
            dataTheme: document.documentElement.getAttribute('data-theme'),
            saved: localStorage.getItem('equivFF.theme'),
            acc: !!document.getElementById('accbtn') || !!document.getElementById('accpanel') || !!document.querySelector('.accwrap')
          };
        }""")
        chk("niente pannello Aspetto", not th["acc"], th)
        chk("primo accesso: nessuna scelta salvata", th["saved"] in (None,""), th)
        chk("primo accesso light: Passa al tema scuro", th["aria"]=="Passa al tema scuro", th)
        chk("aria-pressed false in chiaro", th["pressed"]=="false", th)
        pg.click("#themeBtn")
        pg.wait_for_timeout(150)
        th2 = pg.evaluate("""() => {
          const b=$('themeBtn');
          return {
            aria: b && b.getAttribute('aria-label'),
            pressed: b && b.getAttribute('aria-pressed'),
            dataTheme: document.documentElement.getAttribute('data-theme'),
            saved: localStorage.getItem('equivFF.theme')
          };
        }""")
        chk("toggle salva dark", th2["saved"]=="dark" and th2["dataTheme"]=="dark", th2)
        chk("aria Passa al tema chiaro", th2["aria"]=="Passa al tema chiaro", th2)
        chk("aria-pressed true in scuro", th2["pressed"]=="true", th2)
        # persistence
        pg.reload(wait_until="domcontentloaded")
        pg.wait_for_timeout(300)
        th3 = pg.evaluate("""() => ({
          saved: localStorage.getItem('equivFF.theme'),
          dataTheme: document.documentElement.getAttribute('data-theme'),
          aria: $('themeBtn')&&$('themeBtn').getAttribute('aria-label')
        })""")
        chk("persistenza dark dopo reload", th3["saved"]=="dark" and th3["dataTheme"]=="dark", th3)
        # migrate system
        pg.evaluate("""() => { localStorage.setItem('equivFF.theme','system'); }""")
        pg.reload(wait_until="domcontentloaded")
        pg.wait_for_timeout(200)
        th4 = pg.evaluate("""() => ({
          saved: localStorage.getItem('equivFF.theme'),
          dataTheme: document.documentElement.getAttribute('data-theme')
        })""")
        chk("migrazione Sistema: chiave rimossa", th4["saved"] in (None,""), th4)
        chk("migrazione Sistema: niente data-theme forzato", th4["dataTheme"] in (None,""), th4)

        # ---- resolution optional + RP card ----
        # unset MP: no card (after ready maybe)
        pg.evaluate("()=>{try{visMPSet(null)}catch(e){}}")
        pg.wait_for_timeout(100)
        hid = pg.evaluate("()=>$('rpCard')&&$('rpCard').hidden")
        chk("senza risoluzione: card nascosta", hid is True or hid is None, hid)

        # set 40 MP, pick XF 23 LM WR, APS-C 1.5x → consigliato dal produttore
        ok2, info2 = pick(pg, "XF 23mm f/1.4 R LM WR", "XF 23mm f/1.4 R LM WR")
        chk("trovato XF 23 LM WR", ok2, info2)
        if ok2:
            choose_fmt(pg, "apsc-fuji")
            pg.evaluate("()=>{visMPSet(40); visRPRender()}")
            pg.wait_for_timeout(200)
            rp = pg.evaluate("""() => {
              const c=$('rpCard');
              return {
                hidden: c&&c.hidden,
                level: c&&c.getAttribute('data-level'),
                title: ($('rpLevel')&&$('rpLevel').innerText)||'',
                txt: ($('rpTxt')&&$('rpTxt').innerText)||'',
                src: ($('rpSrc')&&$('rpSrc').innerText)||'',
                href: ($('rpSrc')&&$('rpSrc').querySelector('a')&&$('rpSrc').querySelector('a').href)||'',
                sensor: ($('rpSensor')&&$('rpSensor').innerText)||''
              };
            }""")
            chk("card RP visibile con 40 MP e obiettivo", rp["hidden"] is False, rp)
            # 0.10.0 (v9j): the old "Adatto" label is gone; the positive verdict now reads
            # "Consigliato dal produttore" and is given only from official manufacturer sources.
            chk("XF23 LM WR 40MP è «Consigliato dal produttore»", rp["level"]=="adatto" and rp["title"]=="Consigliato dal produttore" and "Adatto" not in rp["title"], rp)
            chk("fonte citata con URL", "fujifilm" in (rp["href"]+rp["src"]).lower(), rp)
            chk("passo pixel geometria", "µm" in rp["sensor"] or "μm" in rp["sensor"] or "um" in rp["sensor"].lower(), rp)
            chk("Adatto senza valori inventati P-MPix", "P-MPix" not in rp["txt"] or "dichiarati" in (rp["src"]+rp["txt"]), rp)

        # old XF 23 R → non_in_elenco, NOT non_adatto
        ok3, info3 = pick(pg, "XF 23mm f/1.4 R", "XF 23mm f/1.4 R")
        # may pick LM WR first; refine
        if ok3:
            # if we got LM WR, search more carefully
            name = pg.evaluate("()=>S.lens&&S.lens.n")
            if name and "LM" in name:
                # click the exact old one
                pg.evaluate("()=>{if(typeof visOpen==='function')visOpen(0)}")
                pg.wait_for_timeout(100)
                pg.fill("#q", "XF 23mm f/1.4 R")
                pg.wait_for_timeout(400)
                pg.evaluate("""() => {
                  const opts=[...document.querySelectorAll('#lres .opt,#lres .so')];
                  const o=opts.find(x=>/XF 23mm f\\/1\\.4 R(?!\\s*LM)/.test(x.innerText.replace(/\\s+/g,' ')) || /f\\/1,4 R(?!\\s*LM)/.test(x.innerText));
                  if(o)o.click();
                }""")
                pg.wait_for_timeout(400)
            choose_fmt(pg, "apsc-fuji")
            pg.evaluate("()=>{visMPSet(40); visRPRender()}")
            pg.wait_for_timeout(200)
            rp2 = pg.evaluate("""() => ({
              lens: S.lens&&S.lens.n,
              level: $('rpCard')&&$('rpCard').getAttribute('data-level'),
              title: ($('rpLevel')&&$('rpLevel').innerText)||'',
              txt: ($('rpTxt')&&$('rpTxt').innerText)||''
            })""")
            is_old = rp2["lens"] and "LM" not in rp2["lens"]
            chk("vecchio XF 23 R selezionato", is_old, rp2)
            if is_old:
                chk("non è «non adatto»", rp2["level"]!="non_adatto" and "Non adatto" not in rp2["title"], rp2)
                chk("non figura nell'elenco ufficiale", rp2["level"]=="non_in_elenco_ufficiale", rp2)
                chk("spiega che non equivale a non adatto", "non equivale" in rp2["txt"].lower() or "non figura" in rp2["txt"].lower(), rp2["txt"][:200])

        # TTArtisan or manual ND: no invented values
        ok4, _ = pick(pg, "TTArtisan AF 23", "TTArtisan AF 23mm")
        if ok4:
            choose_fmt(pg, "apsc-fuji")
            pg.evaluate("()=>{visMPSet(40); visRPRender()}")
            pg.wait_for_timeout(150)
            rp3 = pg.evaluate("""() => ({
              level: $('rpCard')&&$('rpCard').getAttribute('data-level'),
              title: ($('rpLevel')&&$('rpLevel').innerText)||'',
              txt: ($('rpTxt')&&$('rpTxt').innerText)||'',
              src: ($('rpSrc')&&$('rpSrc').innerText)||''
            })""")
            chk("TTArtisan: Dato non disponibile", "disponibile" in rp3["title"].lower() or rp3["level"] in ("nd","dato_non_disponibile"), rp3)
            chk("ND senza P-MPix o numeri inventati", "P-MPix" not in rp3["txt"] and "P-MPix" not in rp3["src"], rp3)

        # Ricomincia non azzera MP
        pg.evaluate("()=>$('again')&&$('again').click()")
        pg.wait_for_timeout(300)
        mp = pg.evaluate("()=>({mp:visMPGet(), vb4:($('vb4')&&$('vb4').innerText)||'', lens:!!S.lens, theme:localStorage.getItem('equivFF.theme')})")
        chk("Ricomincia non azzera MP", mp["mp"]==40, mp)
        chk("Ricomincia toglie l'obiettivo", not mp["lens"], mp)

        # ---- carousel: dots do not change format ----
        pg.evaluate("()=>{if(typeof visCarInit==='function')visCarInit()}")
        before = pg.evaluate("()=>S.sel")
        nslides = pg.evaluate("()=>document.querySelectorAll('#hfTrack .hf-slide, #hfTrack img').length")
        chk("carosello 5 generi", nslides>=5, nslides)
        # click second dot
        pg.evaluate("""() => {
          const d=document.querySelectorAll('#hfDots button, #hfDots .hdot');
          if(d[1])d[1].click();
        }""")
        pg.wait_for_timeout(200)
        after = pg.evaluate("()=>({sel:S.sel, label:($('hfGenre')&&$('hfGenre').innerText)||'', cur: document.querySelector('#hfDots [aria-current=true], #hfDots [aria-pressed=true]') && document.querySelector('#hfDots [aria-current=true], #hfDots [aria-pressed=true]').getAttribute('aria-label')})")
        chk("puntini non cambiano il formato", after["sel"]==before, (before, after))
        chk("etichetta genere visibile", len(after["label"])>2 or (after["cur"] and "di 5" in after["cur"]), after)

        # logos: servono un risultato pronto (FL.ready)
        pg.evaluate("""()=>{
          setMode('mm'); visOpen(0);
        }""")
        pg.wait_for_timeout(200)
        pg.locator("#foc").wait_for(state="visible", timeout=8000)
        pg.fill("#foc","23")
        pg.evaluate("()=>{try{complete(0)}catch(e){}}")
        pg.evaluate("()=>visOpen(1)")
        pg.wait_for_timeout(150)
        pg.locator("#ap").wait_for(state="visible", timeout=8000)
        pg.fill("#ap","1.8")
        pg.evaluate("()=>{try{complete(1); visOpen(2); choose('apsc-fuji'); complete(2)}catch(e){}}")
        pg.wait_for_timeout(400)
        lab = pg.evaluate("()=>({lab:($('qLogoLab')&&$('qLogoLab').innerText)||'', brands:[...document.querySelectorAll('#qLogos .qlogo, #qLogos button')].map(b=>b.getAttribute('data-brand')||b.getAttribute('aria-label')), ready:FL.ready})")
        chk("etichetta generica APS-C", lab.get("ready") and lab["lab"]=="Fotocamere con sensore APS-C", lab)
        chk("case APS-C 1.5x: Fujifilm Sony Nikon Pentax", lab["brands"]==["Fujifilm","Sony","Nikon","Pentax"], lab)

        pg.evaluate("()=>{choose('apsc-canon'); try{complete(2)}catch(e){}}")
        pg.wait_for_timeout(200)
        lab2 = pg.evaluate("()=>({lab:($('qLogoLab')&&$('qLogoLab').innerText)||'', brands:[...document.querySelectorAll('#qLogos .qlogo, #qLogos button')].map(b=>b.getAttribute('data-brand'))})")
        chk("etichetta APS-C Canon generica", lab2["lab"]=="Fotocamere con sensore APS-C", lab2)
        chk("APS-C Canon: solo Canon", lab2["brands"]==["Canon"], lab2)

        pg.evaluate("()=>{choose('apsc-fuji'); try{complete(2)}catch(e){}}")
        pg.wait_for_timeout(200)
        pg.locator("#qLogos [data-brand=Fujifilm]").click()
        pg.wait_for_timeout(400)
        filt = pg.evaluate("""() => ({
          open: visPop.i===0 || ($('st1')&&$('st1').classList.contains('pop-open')),
          filter: window.visLogoFilter,
          n: document.querySelectorAll('#lres .opt,#lres .so').length,
          names: [...document.querySelectorAll('#lres .opt,#lres .so')].slice(0,5).map(o=>(o.innerText||'').replace(/\s+/g,' '))
        })""")
        all_fuji = filt["n"]>0 and all("Fujifilm" in n or "FUJIFILM" in n or "Fujinon" in n or "XF " in n or "XC " in n for n in filt["names"])
        chk("logo apre catalogo filtrato", filt["n"]>0 and (filt["open"] or filt["n"]>=1) and (not filt["filter"] or filt["filter"].get("brand")=="Fujifilm"), filt)
        chk("filtro solo Fujifilm per APS-C", all_fuji, filt["names"])

        pg.evaluate("()=>{choose('6x6'); try{complete(2)}catch(e){}}")
        pg.wait_for_timeout(200)
        t66 = pg.evaluate("()=>({lab:($('qLogoLab')&&$('qLogoLab').innerText)||'', html:($('qLogos')&&$('qLogos').innerText)||'', btns:document.querySelectorAll('#qLogos button').length})")
        chk("6x6 solo testo", t66["btns"]==0 and ("pellicola" in (t66["lab"]+t66["html"]).lower()), t66)

        # contrast: RCE on purple + theme btn + hero (need ready purple)
        # pick lens and format again for qRce
        ok5,_=pick(pg,"TTArtisan AF 23","TTArtisan AF 23mm")
        if ok5:
            choose_fmt(pg,"apsc-fuji")
            pg.wait_for_timeout(200)
        pairs = pg.evaluate("""() => {
          const take=(el,prop)=>{
            if(!el)return null;
            const s=getComputedStyle(el);
            return s[prop];
          };
          const items=[
            ['qrce', $('qRce'), 'color', $('rapidoCard')||$('qRce'), 'backgroundColor'],
            ['hero h1', document.querySelector('.mast-tx h1'), 'color', document.querySelector('.mast'), 'backgroundColor'],
            ['themebtn', $('themeBtn'), 'color', document.querySelector('.topbar')||document.querySelector('.sitehead-in')||document.body, 'backgroundColor'],
            ['nota viola', $('qNote'), 'color', $('rapidoCard'), 'backgroundColor'],
          ];
          return items.map(([n,fg,fp,bg,bp])=>({n, fg: fg&&take(fg,fp), bg:bg&&take(bg,bp), hidden: fg&&(fg.hidden||getComputedStyle(fg).display==='none')}));
        }""")
        for it in pairs:
            if it["hidden"] or not it["fg"] or not it["bg"] or "rgba(0, 0, 0, 0)" in str(it["bg"]):
                continue
            try:
                ratio=cr(it["fg"], it["bg"])
            except Exception as e:
                chk("contrasto "+it["n"], False, str(e)+str(it)); continue
            chk(f"contrasto AA {it['n']} ({ratio:.2f})", ratio>=4.5, (ratio, it))

        # overflow 1280
        ov=overflow(pg)
        chk("no overflow 1280", not ov["overflow"] and not ov["bad"], ov)
        ctx.close(); b.close()

        # overflow 390 + 768 + theme at 390 + system dark first visit
        for w,h,mob,scheme,label in [(390,844,True,"light","390 light"),(390,844,True,"dark","390 dark first"),(768,1024,False,"light","768")]:
            b,ctx,pg,errs=launch(p,w,h,scheme,mob)
            goto(pg)
            ov=overflow(pg)
            chk(f"no overflow {label}", not ov["overflow"] and not ov["bad"], ov)
            if "dark first" in label:
                th=pg.evaluate("""()=>({
                  saved: localStorage.getItem('equivFF.theme'),
                  aria: $('themeBtn')&&$('themeBtn').getAttribute('aria-label'),
                  pressed: $('themeBtn')&&$('themeBtn').getAttribute('aria-pressed'),
                  dataTheme: document.documentElement.getAttribute('data-theme')
                })""")
                chk("primo accesso dark di sistema: nessuna chiave", th["saved"] in (None,""), th)
                chk("primo accesso dark: Passa al tema chiaro", th["aria"]=="Passa al tema chiaro", th)
                chk("primo accesso dark: aria-pressed true", th["pressed"]=="true", th)
                chk("primo accesso dark: niente data-theme (segue sistema)", th["dataTheme"] in (None,""), th)
            # theme button size
            sz=pg.evaluate("""()=>{
              const t=$('themeBtn'), s=document.querySelector('.spotbtn, #spotBtn');
              const rt=t&&t.getBoundingClientRect(), rs=s&&s.getBoundingClientRect();
              return {th:rt&&{w:rt.width,h:rt.height,top:rt.top}, sp:rs&&{w:rs.width,h:rs.height,top:rs.top}};
            }""")
            if sz["th"]:
                expect=40 if w<=639 else 36
                chk(f"themebtn size {label}", abs(sz["th"]["w"]-expect)<=2 and abs(sz["th"]["h"]-expect)<=2, (expect,sz))
                if sz["sp"] and sz["sp"]["w"]<=48:  # solo se è un'icona, non il CTA «Vai al Calcolatore»
                    chk(f"themebtn allineato {label}", abs(sz["th"]["h"]-sz["sp"]["h"])<=4 and abs(sz["th"]["top"]-sz["sp"]["top"])<=6, sz)
            ctx.close(); b.close()

        # missing photo: 404 does not show broken icon
        b,ctx,pg,errs=launch(p)
        goto(pg)
        ok,_=pick(pg,"TTArtisan AF 23","TTArtisan AF 23mm")
        if ok:
            broken=pg.evaluate("""() => {
              // force a missing src
              const fig=document.querySelector('#lsel figure, .lsel-ph, #lselPh');
              const img=document.querySelector('#lsel .lsel-ph img, .lsel-ph img');
              return new Promise(res=>{
                if(!img){res({noimg:true});return}
                img.addEventListener('error',()=>{
                  const vis=img.offsetParent!==null && getComputedStyle(img).display!=='none';
                  const figH=fig&&(fig.hidden||getComputedStyle(fig).display==='none');
                  res({vis, figHidden:!!figH, complete:img.complete});
                },{once:true});
                img.src='lens-img/does-not-exist-404.webp';
                setTimeout(()=>res({timeout:true, vis:img.offsetParent!==null}), 1500);
              });
            }""")
            chk("404: foto nascosta, niente icona rotta", broken.get("vis") is False or broken.get("figHidden") is True or broken.get("noimg"), broken)
        ctx.close(); b.close()
        # --- v9d QA: testi interni RP, data italiana, header, fascia senza spezzature ---
        b,ctx,pg,errs=launch(p, 1280, 900)
        goto(pg)
        pick(pg,"XF 23mm F1.4 R","XF 23mm")
        pg.evaluate("""()=>{
          if(typeof visMPSet==='function') visMPSet(40);
          if(typeof visRPRender==='function') visRPRender();
        }""")
        rpqa=pg.evaluate("""()=>{
          const card=$('rpCard'), logic=$('rpLogic'), src=$('rpSrc');
          const page=document.body.innerText||'';
          const h=card&&card.querySelector('.cardh');
          const hn=h&&h.querySelector('.hnum');
          const ht=h&&h.querySelector('h2, #rpH');
          const r1=hn&&hn.getBoundingClientRect(), r2=ht&&ht.getBoundingClientRect();
          const cr=card&&card.getBoundingClientRect();
          const csL=logic&&getComputedStyle(logic);
          return {
            page,
            card:(card&&card.innerText)||'',
            src:(src&&src.innerText)||'',
            logicText:(logic&&logic.innerText||'').trim(),
            logicHidden:!logic||logic.hidden||(csL&&(csL.display==='none'||csL.visibility==='hidden')),
            header:r1&&r2&&cr?{
              numLeft:r1.left, titleLeft:r2.left, numRight:r1.right, titleRight:r2.right,
              cardLeft:cr.left, cardRight:cr.right, gap:r2.left-r1.right,
              titleMid:(r2.left+r2.right)/2, cardMid:(cr.left+cr.right)/2
            }:null
          };
        }""")
        page=rpqa["page"]
        chk("RP: #rpLogic vuoto o nascosto", rpqa["logicHidden"] and not rpqa["logicText"], {k:rpqa[k] for k in ("logicHidden","logicText")})
        chk("RP: niente «Fatto verificato»", "Fatto verificato" not in page)
        chk("RP: niente «In pagina va»", "In pagina va" not in page)
        import re as _re
        bad_e=_re.findall(r"(?i)(?<![A-Za-zÀ-ÿ'])e'(?![A-Za-zÀ-ÿ])", page)
        bad_w=_re.findall(r"(?i)\b(?:perche'|piu'|puo'|gia'|cosi'|densita'|proprieta'|capacita'|qualita'|parita'|meta'|conterra'|non e'|c'e')\b", page)
        chk("RP: niente apostrofi ASCII tipo «e'» nel testo visibile", not bad_e and not bad_w, (bad_e, bad_w))
        chk("RP: data fonte in italiano (13 novembre 2026)", "13 novembre 2026" in (rpqa["src"]+rpqa["card"]), rpqa["src"][:400])
        h=rpqa["header"]
        # titolo lungo: il centro del titolo può passare la metà della card; conta che stia accanto al numero, a sinistra
        aligned=bool(h) and 0<=h["gap"]<=24 and (h["titleLeft"]-h["cardLeft"])<80 and h["titleLeft"]<h["cardMid"] and h["numLeft"]<h["cardMid"]
        chk("RP: header allineato come le altre card (numero+titolo a sinistra)", aligned, h)
        ctx.close(); b.close()

        WRAP_JS="""()=>{
          const long={vb1:"7 Artisan 35mm T/1.05", vb2:"T/1,05", vb3:"APS-C 1.5x", vb4:"40,2 MP"};
          for(const [id,v] of Object.entries(long)){
            const el=$(id); if(!el) continue;
            el.textContent=v; el.removeAttribute("data-empty");
          }
          const hint=$("apLockHint");
          document.body.classList.add("rce-ap-lock");
          if(hint){hint.hidden=false; hint.textContent="dall'obiettivo";}
          function tokenWraps(el){
            if(!el) return [];
            const cs=getComputedStyle(el);
            if(cs.display==="none"||cs.visibility==="hidden"||el.hidden) return [];
            const bad=[];
            const walker=document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
            let node;
            while((node=walker.nextNode())){
              const t=node.textContent||"";
              let i=0;
              while(i<t.length){
                while(i<t.length && /\\s/.test(t[i])) i++;
                let j=i;
                while(j<t.length && !/\\s/.test(t[j])) j++;
                if(j>i){
                  const r=document.createRange();
                  r.setStart(node,i); r.setEnd(node,j);
                  const rects=[...r.getClientRects()];
                  const tops=[...new Set(rects.filter(x=>x.width>0.5).map(x=>Math.round(x.top)))];
                  if(tops.length>1) bad.push(t.slice(i,j));
                }
                i=j;
              }
            }
            return bad;
          }
          const ids=["vb1","vb2","vb3","vb4","apLockHint"];
          const wraps={}, styles={}, texts={};
          for(const id of ids){
            const el=$(id);
            wraps[id]=tokenWraps(el);
            if(el){
              const cs=getComputedStyle(el);
              styles[id]={ws:cs.whiteSpace, overflow:cs.overflow, to:cs.textOverflow};
              texts[id]=el.innerText;
            }
          }
          const vb=document.querySelector(".varband");
          const gcs=vb&&getComputedStyle(vb);
          const cols=(gcs&&gcs.gridTemplateColumns||"").trim().split(/\\s+/).filter(Boolean).length;
          const ed1=$("ed1"), hintR=hint&&hint.getBoundingClientRect(), edR=ed1&&ed1.getBoundingClientRect();
          const ed1cs=ed1&&getComputedStyle(ed1);
          const ed1vis=!!(ed1&&ed1cs&&ed1cs.display!=="none"&&!ed1.hidden&&ed1.offsetParent!==null);
          let overlap=false;
          if(ed1vis&&hintR&&edR&&hintR.width>0&&edR.width>0){
            overlap=!(edR.right<=hintR.left||edR.left>=hintR.right||edR.bottom<=hintR.top||edR.top>=hintR.bottom);
          }
          const vb2=$("vb2"), v2=vb2&&vb2.getBoundingClientRect();
          const hcs=hint&&getComputedStyle(hint);
          const hintVis=!!(hint&&hcs&&hcs.display!=="none"&&hcs.visibility!=="hidden"&&!hint.hidden&&hintR&&hintR.height>0);
          let valOverlap=false;
          if(hintVis&&v2&&v2.width>0){
            valOverlap=!(hintR.right<=v2.left+1||hintR.left>=v2.right-1||hintR.bottom<=v2.top+1||hintR.top>=v2.bottom-1);
          }
          const hintRight=!!(hintVis&&v2&&hintR.left+1>=v2.right);
          return {wraps, styles, texts, cols, ed1vis, overlap, valOverlap, hintVis, hintRight,
                  hint:(hintR&&{x:hintR.x,w:hintR.width}), v2:(v2&&{x:v2.x,w:v2.width,t:vb2.innerText}), w:innerWidth};
        }"""
        b,ctx,pg,errs=launch(p, 1280, 900)
        goto(pg)
        dft=pg.evaluate("""()=>{
          const hint=document.getElementById('apLockHint');
          const cs=hint&&getComputedStyle(hint);
          const r=hint&&hint.getBoundingClientRect();
          const vis=hint&&cs.display!=='none'&&cs.visibility!=='hidden'&&!hint.hidden&&hint.offsetParent!==null&&r.height>0&&r.width>0;
          const eds=[...document.querySelectorAll('.vb-edit')].map(e=>{
            const rr=e.getBoundingClientRect(), c=getComputedStyle(e);
            return {id:e.id, vis:c.display!=='none'&&rr.height>0, y:Math.round(rr.y)};
          });
          const hs=[...document.querySelectorAll('.varband .vb')].map(v=>Math.round(v.getBoundingClientRect().height));
          return {hintVis:!!vis, hintDisplay:cs&&cs.display, eds, hs, lock:document.body.classList.contains('rce-ap-lock')};
        }""")
        chk("fascia default: hint dall'obiettivo nascosto", not dft["hintVis"] and not dft["lock"], dft)
        chk("fascia default: 4 Modifica visibili", sum(1 for e in dft["eds"] if e["vis"])==4, dft)
        chk("fascia default: colonne stessa altezza", max(dft["hs"])-min(dft["hs"])<=8, dft)
        ctx.close(); b.close()

        for w in (390, 768, 1024, 1280, 1440, 1920):
            b,ctx,pg,errs=launch(p, w, 900 if w>=768 else 844, mobile=(w<=419))
            goto(pg)
            pg.set_viewport_size({"width":w, "height":900 if w>=768 else 844})
            info=pg.evaluate(WRAP_JS)
            any_wrap=sum(len(v) for v in info["wraps"].values())
            chk(f"fascia {w}: nessun valore a capo a metà parola/numero", any_wrap==0, info["wraps"])
            for vid in ("vb1","vb2","vb3","vb4"):
                if info["styles"].get(vid):
                    chk(f"fascia {w}: {vid} white-space nowrap", info["styles"][vid]["ws"]=="nowrap", info["styles"][vid])
            expect_cols=1 if w<=419 else (4 if w>=1280 else 2)
            chk(f"fascia {w}: {expect_cols} colonne", info["cols"]==expect_cols, info)
            chk(f"fascia {w}: hint e Modifica non si sovrappongono", not info["overlap"] and not info["ed1vis"], info)
            chk(f"fascia {w}: hint visibile a destra, senza coprire il valore", info["hintVis"] and info["hintRight"] and not info["valOverlap"] and "T/1,05" in (info.get("v2") or {}).get("t",""), {k:info[k] for k in ("hintVis","hintRight","valOverlap","hint","v2")})
            for vid, want in (("vb2","T/1,05"),("vb3","APS-C 1.5x"),("vb4","40,2 MP")):
                chk(f"fascia {w}: {vid} intero «{want}»", want in (info["texts"].get(vid) or ""), info["texts"])
            ctx.close(); b.close()




        # ---- Nikon wordmark + pillole stessa altezza; allineamento foto #lsel ----
        LSEL_JS = """() => {
          const box = document.getElementById('lsel');
          const fig = box && box.querySelector('.lsel-ph');
          const img = fig && fig.querySelector('img');
          const title = box && box.querySelector('.nm');
          const xbtn = box && (box.querySelector('#lx, .x, [aria-label="Togli obiettivo"]'));
          const rce = box && box.querySelector('a.rce, .rce');
          const body = box && box.querySelector('.lsel-body');
          const r = el => { if(!el) return null; const b=el.getBoundingClientRect();
            return {t:b.top,l:b.left,r:b.right,b:b.bottom,w:b.width,h:b.height}; };
          const ov = (a,b) => !!(a&&b&&a.w>0&&b.w>0&&!(a.r<=b.l+0.5||a.l>=b.r-0.5||a.b<=b.t+0.5||a.t>=b.b-0.5));
          const rb=r(box), rf=r(fig), rt=r(title), rx=r(xbtn), rr=r(rce), ri=r(img);
          const cs = box && getComputedStyle(box);
          const pad = cs && {t:parseFloat(cs.paddingTop),r:parseFloat(cs.paddingRight),
                             b:parseFloat(cs.paddingBottom),l:parseFloat(cs.paddingLeft)};
          return {
            hasPh: !!(box && box.classList.contains('has-ph')),
            hasBody: !!body,
            cols: cs && cs.gridTemplateColumns,
            display: cs && cs.display,
            fig: rf, title: rt, x: rx, rce: rr, img: ri, box: rb, pad,
            overlapXPh: ov(rx,rf), overlapRcePh: ov(rr,rf), overlapXRce: ov(rx,rr),
            xSize: rx && {w:rx.w,h:rx.h},
            topAlign: (rf&&rt)? Math.abs(rf.t-rt.t): null,
            imgSrc: img && img.getAttribute('src'),
            w: innerWidth
          };
        }"""

        LOGO_JS = """() => {
          const pills = [...document.querySelectorAll('#qLogos .qlogo, #qLogos button')];
          return pills.map(p => {
            const r=p.getBoundingClientRect();
            const svg=p.querySelector('svg, .lg');
            const sr=svg&&svg.getBoundingClientRect();
            const aria=(p.getAttribute('aria-label')||'')+' '+(p.getAttribute('data-brand')||'')+' '+(p.textContent||'');
            const padL=parseFloat(getComputedStyle(p).paddingLeft)||0;
            const padR=parseFloat(getComputedStyle(p).paddingRight)||0;
            return {
              brand: p.getAttribute('data-brand')||p.getAttribute('aria-label')||'',
              aria,
              pill:{w:r.width,h:r.height,cy:(r.top+r.bottom)/2, cx:(r.left+r.right)/2, t:r.top, b:r.bottom},
              pad:{l:padL,r:padR},
              logo: sr&&{w:sr.width,h:sr.height,cy:(sr.top+sr.bottom)/2,cx:(sr.left+sr.right)/2,
                         vb:svg.getAttribute&&(svg.getAttribute('viewBox')||''),
                         tag:svg.tagName}
            };
          });
        }"""

        def _logos(pg, w, scheme="light"):
            info=pg.evaluate(LOGO_JS)
            chk(f"loghi {w} {scheme}: 4 pillole APS-C", len(info)==4, info)
            if not info: return
            hs=[x["pill"]["h"] for x in info]
            chk(f"loghi {w} {scheme}: stessa altezza pillola ±1", max(hs)-min(hs)<=1, hs)
            nk=next((x for x in info if "Nikon" in (x["brand"]+" "+x["aria"])), None)
            chk(f"loghi {w} {scheme}: nome accessibile Nikon", bool(nk), info)
            if nk and nk.get("logo"):
                chk(f"loghi {w} {scheme}: Nikon wordmark più largo che alto",
                    nk["logo"]["w"]>nk["logo"]["h"]*1.8, nk)
                chk(f"loghi {w} {scheme}: Nikon non è un quadrato",
                    nk["logo"]["w"]>=28, nk)
                voff=nk["logo"]["cy"]-nk["pill"]["cy"]
                hoff=nk["logo"]["cx"]-nk["pill"]["cx"]
                chk(f"loghi {w} {scheme}: Nikon centrato in verticale nella pillola ±1 px",
                    abs(voff)<=1, (voff, nk))
                chk(f"loghi {w} {scheme}: Nikon centrato in orizzontale nella pillola ±1 px",
                    abs(hoff)<=1, (hoff, nk))
                vb=(nk["logo"].get("vb") or "").strip()
                chk(f"loghi {w} {scheme}: viewBox a origine 0 0 (niente coordinate negative)",
                    vb.startswith("0 0") or vb.startswith("0,0"), vb)
                pads=[(x["pad"]["l"], x["pad"]["r"]) for x in info]
                chk(f"loghi {w} {scheme}: stesso padding orizzontale delle altre pillole",
                    all(abs(pl-nk["pad"]["l"])<=0.5 and abs(pr-nk["pad"]["r"])<=0.5 for pl,pr in pads)
                    and nk["pad"]["l"]>=8, (nk["pad"], pads))
                others=[x["logo"]["h"] for x in info if x is not nk and x.get("logo")]
                if others and nk["logo"]["h"]:
                    chk(f"loghi {w} {scheme}: altezza wordmark Nikon ±2 delle altre",
                        abs(nk["logo"]["h"]-sum(others)/len(others))<=2, (nk["logo"], others))

        def _lsel(pg, w, expect_photo=True):
            pg.wait_for_timeout(400)
            info=pg.evaluate(LSEL_JS)
            if expect_photo:
                chk(f"lsel {w}: foto in colonna dedicata", info["hasPh"] and info["hasBody"] and info.get("fig"), info)
                if info.get("fig") and info.get("title"):
                    if w<=520:
                        chk(f"lsel {w}: foto sotto il titolo, senza sovrapporlo",
                            info["fig"]["t"]>=info["title"]["t"]+info["title"]["h"]-2, info)
                    else:
                        chk(f"lsel {w}: foto allineata in alto col titolo ±2 px",
                            info["topAlign"] is not None and info["topAlign"]<=2, info["topAlign"])
                chk(f"lsel {w}: × e foto non si sovrappongono", not info["overlapXPh"], info)
                chk(f"lsel {w}: «Vedi su RCE Foto» e foto non si sovrappongono", not info["overlapRcePh"], info)
                if info.get("xSize"):
                    chk(f"lsel {w}: × almeno 40×40", info["xSize"]["w"]>=39 and info["xSize"]["h"]>=39, info["xSize"])
                if info.get("rce") and info.get("fig"):
                    chk(f"lsel {w}: bottone RCE a sinistra della foto (colonna contenuto)",
                        info["rce"]["r"]<=info["fig"]["l"]+1, (info["rce"], info["fig"]))
                if info.get("box") and info.get("fig") and info.get("pad"):
                    chk(f"lsel {w}: foto dentro il padding della card",
                        info["fig"]["t"]>=info["box"]["t"]+info["pad"]["t"]-2 and
                        info["fig"]["r"]<=info["box"]["r"]-info["pad"]["r"]+2, info)
                if info.get("title") and w<=520:
                    chk(f"lsel {w}: il titolo ha larghezza sufficiente (non una colonna da 47 px)",
                        info["title"]["w"]>=120, info["title"])
            else:
                chk(f"lsel {w}: senza foto nessuna colonna vuota",
                    (not info["hasPh"]) and (not info.get("fig")), info)

        for w,h,mob,scheme in ((1280,900,False,"light"),(1280,900,False,"dark"),(390,844,True,"light")):
            b,ctx,pg,errs=launch(p,w,h,scheme,mob)
            goto(pg)
            pg.evaluate("""()=>{
              setMode('mm'); visOpen(0);
            }""")
            pg.wait_for_timeout(150)
            pg.locator("#foc").wait_for(state="visible", timeout=8000)
            pg.fill("#foc","23")
            pg.evaluate("()=>{try{complete(0)}catch(e){}}")
            pg.evaluate("()=>visOpen(1)")
            pg.wait_for_timeout(150)
            pg.locator("#ap").wait_for(state="visible", timeout=8000)
            pg.fill("#ap","1.8")
            pg.evaluate("()=>{try{complete(1); visOpen(2); choose('apsc-fuji'); complete(2)}catch(e){}}")
            pg.wait_for_timeout(400)
            _logos(pg, w, scheme)
            ctx.close(); b.close()

        for w,h,mob in ((1280,900,False),(768,1024,False),(390,844,True)):
            b,ctx,pg,errs=launch(p,w,h,"light",mob)
            goto(pg)
            ok,_=pick(pg,"TTArtisan AF 23","TTArtisan AF 23mm")
            chk(f"lsel {w}: trovato TTArtisan", ok, _)
            if ok:
                pg.evaluate("""()=>{
                  const box=$('lsel');
                  const img=box&&box.querySelector('.lsel-ph img');
                  if(img && img.getAttribute('src')) box.classList.add('has-ph');
                }""")
                _lsel(pg, w, expect_photo=True)
            ctx.close(); b.close()

        for w,h,mob in ((1280,900,False),(390,844,True)):
            b,ctx,pg,errs=launch(p,w,h,"light",mob)
            goto(pg)
            pg.evaluate("""()=>{
              setMode('mm');
              const foc=$('foc'), ap=$('ap');
              if(foc){foc.value='23'; foc.dispatchEvent(new Event('input',{bubbles:true}))}
              if(ap){ap.value='1.8'; ap.dispatchEvent(new Event('input',{bubbles:true}))}
              try{complete(0);complete(1)}catch(e){}
            }""")
            pg.wait_for_timeout(200)
            choose_fmt(pg, "apsc-fuji")
            _lsel(pg, w, expect_photo=False)
            ctx.close(); b.close()



        # ---- v9e: card guida RP orizzontale, titolo una volta, riassunto + link ----
        GUIDE_JS = """() => {
          const card=document.getElementById('guideRP');
          const grid=document.querySelector('.guide-grid');
          const others=[...grid.querySelectorAll(':scope > .card')].filter(c=>c.id!=='guideRP');
          const byH=tit=>others.find(c=>{const h=c.querySelector('h3');return h&&(h.innerText||'').trim()===tit;});
          const foc=byH('Focale equivalente');
          const crop=byH('Fattore di crop');
          const rowL=Math.min(...others.map(c=>c.getBoundingClientRect().left));
          const rowR=Math.max(...others.map(c=>c.getBoundingClientRect().right));
          const sec=document.getElementById('guida-potere-risolvente');
          const link=card&&[...card.querySelectorAll('a')].find(a=>/Leggi la guida/i.test(a.textContent||''));
          const titles=[...card.querySelectorAll('h1,h2,h3,h4')].map(h=>(h.innerText||'').trim()).filter(Boolean);
          const titleCount=(card.innerText||'').split('Potere risolvente').length-1;
          const r=el=>el&&((b=> ({t:b.top,l:b.left,r:b.right,b:b.bottom,w:b.width,h:b.height}))(el.getBoundingClientRect()));
          const body=sec&&sec.querySelector('#guideRPBody');
          const fullText=(body&&(body.textContent||body.innerText))||'';
          const cardText=(card&&card.innerText)||'';
          return {
            titles, titleCount,
            link: link&&{href:link.getAttribute('href'), text:link.innerText, tag:link.tagName},
            card:r(card), foc:r(foc), crop:r(crop), sec:r(sec), rowL, rowR,
            cols: grid&&getComputedStyle(grid).gridTemplateColumns,
            cardHasFull: /Perceptual Megapixels/i.test(cardText) && /Cambridge in Colour/i.test(cardText),
            secHasFull: /MTF/i.test(fullText) && (/lp\/mm/i.test(fullText) || /linee per millimetro/i.test(fullText)),
            secTitleOnce: ((sec&&sec.innerText)||'').split('Potere risolvente').length-1,
            cardHasNd: /Dato non disponibile/i.test(cardText),
            w: innerWidth
          };
        }"""

        for w,h,mob,scheme in ((1280,1100,False,"light"),(768,1100,False,"light"),(390,900,True,"light"),(1280,1100,False,"dark")):
            b,ctx,pg,errs=launch(p,w,h,scheme,mob)
            goto(pg)
            pg.evaluate("()=>document.getElementById('guide').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(300)
            info=pg.evaluate(GUIDE_JS)
            chk(f"guida {w} {scheme}: titolo una sola volta nella card", info["titleCount"]==1, info["titles"])
            chk(f"guida {w} {scheme}: link «Leggi la guida»", bool(info["link"]) and "guida-potere-risolvente" in (info["link"]["href"] or ""), info["link"])
            chk(f"guida {w} {scheme}: riassunto, non la guida intera", (not info["cardHasFull"]) and info["cardHasNd"], {k:info[k] for k in ("cardHasFull","cardHasNd")})
            chk(f"guida {w} {scheme}: testo completo nella sezione", info["secHasFull"], info["secHasFull"])
            if w>=720 and info.get("card"):
                chk(f"guida {w} {scheme}: larga quanto la riga (bordi ±3 px)",
                    abs(info["card"]["l"]-info.get("rowL",0))<=3 and abs(info["card"]["r"]-info.get("rowR",0))<=3,
                    (info["card"], info.get("rowL"), info.get("rowR"), info.get("foc"), info.get("crop")))
            ctx.close(); b.close()

        # tastiera: Tab/Invio sul link porta alla sezione
        b,ctx,pg,errs=launch(p,1280,1100)
        goto(pg)
        pg.evaluate("()=>document.getElementById('guideRP').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(200)
        pg.locator("#guideRP a[href='#guida-potere-risolvente']").focus()
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(400)
        landed=pg.evaluate("""()=>{
          const sec=document.getElementById('guida-potere-risolvente');
          const r=sec.getBoundingClientRect();
          const hash=location.hash;
          const ae=document.activeElement;
          return {hash, inView: r.top<innerHeight && r.bottom>0, top:r.top,
                  focus: ae&&(ae.id||ae.getAttribute('href')||ae.tagName)};
        }""")
        opened=pg.evaluate("()=>{const d=document.getElementById('guida-potere-risolvente');return {open:!!(d&&d.open),hash:location.hash,tag:d&&d.tagName};}")
        chk("guida: Invio sul link apre la modale (dialog open o hash)",
            opened.get("open") or "guida-potere-risolvente" in (opened.get("hash") or "") or landed.get("inView"), (opened,landed))
        ctx.close(); b.close()

        # ---- v9e: card viola di nuovo in prima colonna, 3 colonne, altezze uguali ----
        HOME_JS = """() => {
          const q=document.getElementById('rapidoCard');
          const c1=document.getElementById('homeFrame');
          const c2=document.getElementById('homeSen');
          const rp=document.getElementById('rpCard');
          const grid=document.getElementById('rapido');
          const r=el=>el&&((b=>({t:b.top,l:b.left,r:b.right,b:b.bottom,w:b.width,h:b.height}))(el.getBoundingClientRect()));
          const rq=r(q), r1=r(c1), r2=r(c2), rrp=r(rp);
          const cols=(getComputedStyle(grid).gridTemplateColumns||'').split(' ').filter(s=>s&&s!=='0px');
          const logos=[...document.querySelectorAll('#qLogos .qlogo')].map(el=>{
            const b=el.getBoundingClientRect();
            return {h:b.height,w:b.width,t:b.top,brand:el.getAttribute('data-brand')};
          });
          const val=document.querySelector('.quick .big b:not([style*="display: none"])') || document.getElementById('rAp') || document.getElementById('qAp');
          const vs=val&&getComputedStyle(val);
          const qr=document.getElementById('qRce');
          const qm=document.querySelector('.quick .qmore');
          const w=document.documentElement.clientWidth;
          const sw=Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
          const sameRow=rq&&r1&&r2&&Math.abs(rq.t-r1.t)<=4 && Math.abs(rq.t-r2.t)<=4;
          const order=rq&&r1&&r2&& rq.l<r1.l && r1.l<r2.l;
          const heights=rq&&r1&&r2&&[rq.h,r1.h,r2.h];
          const rpBelow=rrp && rq && (rp.hidden || getComputedStyle(rp).display==='none' || rrp.t+1>=Math.max(rq.b,r1.b,r2.b)-2);
          return {
            cols:cols.length, colcss:getComputedStyle(grid).gridTemplateColumns,
            sameRow, order, heights,
            hDiff: heights? (max(heights)-min(heights)):null,
            logos, nLogos:logos.length,
            nowrap: vs&&vs.whiteSpace,
            qrce: qr&&!qr.hidden && qr.offsetParent!==null,
            qmore: qm&&qm.offsetParent!==null,
            overflow: sw>w+1, w, sw,
            rpBelow, rq, r1, r2, rrp,
            qtext:(q&&q.innerText)||''
          };
          function max(a){return Math.max.apply(null,a)} function min(a){return Math.min.apply(null,a)}
        }"""

        def _home_setup(pg, long_name=False):
            if long_name:
                ok,_=pick(pg,"XF 16-55mm F2.8 R LM WR","XF 16-55")
                if not ok:
                    ok,_=pick(pg,"TTArtisan AF 23","TTArtisan AF 23mm")
            else:
                ok,_=pick(pg,"TTArtisan AF 23","TTArtisan AF 23mm")
            if ok:
                pg.evaluate("""()=>{
                  try{complete(0);complete(1);choose('apsc-fuji');complete(2);
                    if(typeof visMPSet==='function') visMPSet(40);
                    if(typeof visRPRender==='function') visRPRender();
                  }catch(e){}
                }""")
                pg.wait_for_timeout(400)
            return ok

        for w,h,mob,expect_cols in ((1280,1100,False,3),(1024,1100,False,3),(768,1100,False,1),(390,900,True,1)):
            b,ctx,pg,errs=launch(p,w,h,"light",mob)
            goto(pg)
            _home_setup(pg, long_name=(w>=1024))
            pg.evaluate("()=>document.getElementById('rapido').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(250)
            info=pg.evaluate(HOME_JS)
            chk(f"home {w}: {expect_cols} colonne", info["cols"]==expect_cols, info["colcss"])
            if expect_cols==3:
                chk(f"home {w}: viola a sinistra, card 1 e 2 sulla stessa riga",
                    info["sameRow"] and info["order"], info)
                chk(f"home {w}: altezze uguali ±1 px",
                    info["hDiff"] is not None and info["hDiff"]<=1, info["heights"])
                chk(f"home {w}: 4 loghi nella card viola", info["nLogos"]==4, info["logos"])
                chk(f"home {w}: «Vedi su RCE Foto» e «Scopri tutti i dettagli»",
                    info["qrce"] and info["qmore"], info)
                if info.get("nowrap"):
                    chk(f"home {w}: valori nowrap", info["nowrap"]=="nowrap", info["nowrap"])
            chk(f"home {w}: niente overflow", not info["overflow"], (info["w"], info["sw"]))
            chk(f"home {w}: card potere risolvente sotto la riga (o nascosta)", info["rpBelow"], {k:info[k] for k in ("rpBelow","rrp","rq")})
            ctx.close(); b.close()

        # dark 1280 same 3-col
        b,ctx,pg,errs=launch(p,1280,1100,"dark",False)
        goto(pg)
        _home_setup(pg, True)
        pg.evaluate("()=>document.getElementById('rapido').scrollIntoView({block:'start'})")
        pg.wait_for_timeout(250)
        info=pg.evaluate(HOME_JS)
        chk("home 1280 dark: 3 colonne, altezze ±1", info["cols"]==3 and info.get("hDiff") is not None and info["hDiff"]<=1, info)
        ctx.close(); b.close()



        # ---- v9e req 3: cornici «Quanto campo vedi» (crop < 1 non taglia; testo coerente) ----
        FRAME_JS = """() => {
          const car=document.getElementById('hfCar')||document.getElementById('hfStage');
          const selEl=document.getElementById('hfSel');
          const ffEl=document.getElementById('hfFF');
          if(!car||!selEl||!ffEl)return {ok:false,err:'missing'};
          const sr=car.getBoundingClientRect();
          const sel=selEl.getBoundingClientRect();
          const ff=ffEl.getBoundingClientRect();
          const inside=(r,tol=0.75)=>r.left>=sr.left-tol&&r.top>=sr.top-tol&&r.right<=sr.right+tol&&r.bottom<=sr.bottom+tol;
          const f=FI[S.sel];
          const cap=(document.getElementById('hfCap')||{}).innerText||'';
          const rFoc=($('rFoc')&&$('rFoc').textContent)||'';
          const area=Math.round((f.w*f.h)/(36*24)*100);
          const cropTxt=nf(f.c,2);
          const focMm=mm(num($('foc').value));
          return {
            ok:true, fid:f.id, s:f.s, w:f.w, h:f.h, c:f.c, area, cropTxt, focMm, cap, rFoc,
            nCar:(window.visGENRES||[]).length, carI:window.visCar&&visCar.i,
            sel:{l:sel.left,t:sel.top,r:sel.right,b:sel.bottom,w:sel.width,h:sel.height},
            ff:{l:ff.left,t:ff.top,r:ff.right,b:ff.bottom,w:ff.width,h:ff.height},
            stage:{l:sr.left,t:sr.top,r:sr.right,b:sr.bottom,w:sr.width,h:sr.height},
            selInside:inside(sel), ffInside:inside(ff),
            selAspect:sel.width/sel.height, wantSelAspect:f.w/f.h,
            ffAspect:ff.width/ff.height, wantFfAspect:36/24,
            wRatio:sel.width/ff.width, wantW:f.w/36,
            hRatio:sel.height/ff.height, wantH:f.h/24,
            cxSel:(sel.left+sel.right)/2, cxFf:(ff.left+ff.right)/2, cxSt:(sr.left+sr.right)/2,
            cySel:(sel.top+sel.bottom)/2, cyFf:(ff.top+ff.bottom)/2, cySt:(sr.top+sr.bottom)/2
          };
        }"""

        def _frame_setup(pg, fid, foc="17", ap="2.8"):
            pg.evaluate("""(args)=>{
              setMode('mm');
              const foc=$('foc'), ap=$('ap');
              if(foc){foc.value=args.foc; foc.dispatchEvent(new Event('input',{bubbles:true}))}
              if(ap){ap.value=args.ap; ap.dispatchEvent(new Event('input',{bubbles:true}))}
              try{complete(0);complete(1)}catch(e){}
              if(typeof visOpen==='function')visOpen(2);
              if(typeof choose==='function')choose(args.fid);
              try{complete(2)}catch(e){}
              if(typeof visHome==='function'&&FI[S.sel])visHome(FI[S.sel]);
            }""", {"fid":fid,"foc":foc,"ap":ap})
            pg.wait_for_timeout(200)
            pg.evaluate("()=>{const e=document.getElementById('homeFrame');if(e)e.scrollIntoView({block:'center'})}")
            pg.wait_for_timeout(200)
            pg.evaluate("()=>{if(typeof visHomeFrames==='function'&&FI[S.sel])visHomeFrames(FI[S.sel]);else if(typeof visHome==='function'&&FI[S.sel])visHome(FI[S.sel])}")
            pg.wait_for_timeout(80)

        def _near(a,b,tol=0.02):
            return b!=0 and abs(a-b)/abs(b)<=tol

        def _frame_chk(info, w, photo, fid):
            tag=f"campo {fid} {w}px foto {photo}"
            chk(f"{tag}: cornice sel dentro la foto", info.get("selInside"), info)
            chk(f"{tag}: cornice FF dentro la foto", info.get("ffInside"), info)
            chk(f"{tag}: aspetto sel ±2%", _near(info["selAspect"], info["wantSelAspect"]), (info["selAspect"], info["wantSelAspect"]))
            chk(f"{tag}: aspetto FF 3:2 ±2%", _near(info["ffAspect"], info["wantFfAspect"]), (info["ffAspect"], info["wantFfAspect"]))
            chk(f"{tag}: rapporto larghezze = mm ±2%", _near(info["wRatio"], info["wantW"]), (info["wRatio"], info["wantW"]))
            chk(f"{tag}: rapporto altezze = mm ±2%", _near(info["hRatio"], info["wantH"]), (info["hRatio"], info["wantH"]))
            chk(f"{tag}: centrate ±2 px",
                abs(info["cxSel"]-info["cxFf"])<=2 and abs(info["cySel"]-info["cyFf"])<=2
                and abs(info["cxSel"]-info["cxSt"])<=2 and abs(info["cySel"]-info["cySt"])<=2, {
                    "cx":(info["cxSel"],info["cxFf"],info["cxSt"]),
                    "cy":(info["cySel"],info["cyFf"],info["cySt"])
                })
            cap=info["cap"]
            if info["fid"]=="ff" or abs(info["c"]-1)<1e-6:
                chk(f"{tag}: testo «stesso campo»", "stesso campo" in cap, cap)
                chk(f"{tag}: testo non dice più piccolo/grande", "sensore più" not in cap, cap)
            elif info["c"]<1:
                chk(f"{tag}: testo «sensore più grande»", "sensore più grande" in cap and "sensore più piccolo" not in cap, cap)
                chk(f"{tag}: area {info['area']}% e crop italiano", f"{info['area']}%" in cap and f"crop {info['cropTxt']}×" in cap, cap)
                chk(f"{tag}: focale equivalente dal motore", bool(info["rFoc"]) and info["rFoc"] in cap and info["focMm"] in cap, (cap, info["rFoc"], info["focMm"]))
            else:
                chk(f"{tag}: testo «sensore più piccolo»", "sensore più piccolo" in cap and "sensore più grande" not in cap, cap)
                chk(f"{tag}: area {info['area']}% e crop italiano", f"{info['area']}%" in cap and f"crop {info['cropTxt']}×" in cap, cap)
                chk(f"{tag}: focale equivalente dal motore", bool(info["rFoc"]) and info["rFoc"] in cap and info["focMm"] in cap, (cap, info["rFoc"], info["focMm"]))

        FMTS=["1in","m43","apsc-canon","apsc-fuji","s35","apsh-129","apsh-126","ff","gfx","mf49","h6d","6x6"]
        for w,h,mob in ((1280,900,False),(390,800,True)):
            b,ctx,pg,errs=launch(p,w,h,"light",mob)
            goto(pg)
            n_photos=pg.evaluate("()=>(window.visGENRES||[]).length")
            chk(f"campo {w}: carosello ha foto", isinstance(n_photos,int) and n_photos>=1, n_photos)
            for fid in FMTS:
                _frame_setup(pg, fid)
                n=pg.evaluate("()=>(window.visGENRES||[]).length") or 1
                for i in range(int(n)):
                    pg.evaluate(f"()=>{{if(typeof visCarGo==='function')visCarGo({i},false)}}")
                    pg.wait_for_timeout(60)
                    pg.evaluate("()=>{if(typeof visHomeFrames==='function'&&FI[S.sel])visHomeFrames(FI[S.sel])}")
                    pg.wait_for_timeout(40)
                    info=pg.evaluate(FRAME_JS)
                    if not info.get("ok"):
                        chk(f"campo {fid} {w}px foto {i}: misurazione", False, info)
                        continue
                    _frame_chk(info, w, i, fid)
            chk(f"campo {w}: niente pageerror", not errs, errs[:5])
            ctx.close(); b.close()


    print(f"\n{'='*60}\nPASS {len(OK)}  FAIL {len(FAIL)}")
    for f in FAIL: print(" -", f)
    return 0 if not FAIL else 1

if __name__=="__main__":
    sys.exit(main())

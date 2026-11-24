#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prove UI v9g: modale guida, cookie audit runtime, screenshot, 23 mm f/1.8.
Updated in 0.10.0 (v9j): format label "APS-C 1.5x" (was "APS-C Fuji").
Updated in 0.11.0: privacy page dated 18 November 2026 (0.10.0 storage keys, service worker, camera catalogue)."""
import json, os, sys, time, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = os.environ.get("URL", "http://127.0.0.1:8765/index.v9g.html")
CHROME = os.environ.get("CHROME") or None  # None = Playwright bundled Chromium
OUT = Path(os.environ.get("OUT", str(Path(__file__).resolve().parents[2] / ".test-output")))
OUT.mkdir(parents=True, exist_ok=True)
FAIL, OK = [], []

def chk(name, cond, info=None):
    if cond:
        OK.append(name); print("ok", name)
    else:
        FAIL.append(f"{name}: {info}"); print("FAIL", name, info)

def launch(p, w=1280, h=900, scheme="light", mobile=False):
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(
        viewport={"width":w,"height":h},
        color_scheme=scheme,
        device_scale_factor=1,
        is_mobile=mobile, has_touch=mobile,
        locale="it-IT",
        reduced_motion="reduce" if os.environ.get("REDUCED_MOTION")=="1" else "no-preference",
    )
    pg = ctx.new_page()
    set_cookies = []
    third = []
    pg.on("response", lambda r: (
        set_cookies.append((r.url, r.headers.get("set-cookie") or r.headers.get("Set-Cookie")))
        if (r.headers.get("set-cookie") or r.headers.get("Set-Cookie")) else None
    ))
    def on_req(req):
        u = req.url
        if not (u.startswith("http://127.0.0.1") or u.startswith("http://localhost") or u.startswith("data:")):
            third.append(u)
    pg.on("request", on_req)
    errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until="domcontentloaded", timeout=20000)
    pg.wait_for_timeout(200)
    return b, ctx, pg, errs, set_cookies, third

def shots(pg, tag):
    # closed: scroll to guide card
    pg.evaluate("()=>{const c=document.getElementById('guideRP');if(c)c.scrollIntoView({block:'start'})}")
    pg.wait_for_timeout(200)
    # make sure closed
    pg.evaluate("()=>{if(window.closeGuidaRP)closeGuidaRP()}")
    pg.wait_for_timeout(150)
    p1 = OUT / f"{tag}-chiusa.png"
    pg.screenshot(path=str(p1), full_page=False)
    # open
    pg.evaluate("()=>{if(window.openGuidaRP)openGuidaRP()}")
    pg.wait_for_timeout(250)
    p2 = OUT / f"{tag}-modale.png"
    pg.screenshot(path=str(p2), full_page=False)
    info = pg.evaluate("""()=>{
      const dlg=document.getElementById('guida-potere-risolvente');
      const card=document.getElementById('guideRP');
      const p=dlg&&dlg.querySelector('.gmodal-p');
      const r=el=>el&&((b=>({t:b.top,l:b.left,r:b.right,b:b.bottom,w:b.width,h:b.height}))(el.getBoundingClientRect()));
      const cs=p&&getComputedStyle(p);
      const bd=dlg&&getComputedStyle(dlg);
      const backdropFilter=(cs&&cs.backdropFilter)||(bd&&bd.backdropFilter)||'none';
      const body=document.getElementById('guideRPBody');
      return {
        open: !!(dlg&&(dlg.open||dlg.hasAttribute('open'))),
        hash: location.hash,
        role: dlg&&dlg.getAttribute('role')||(dlg&&dlg.tagName),
        ariaModal: dlg&&dlg.getAttribute('aria-modal'),
        labelledby: dlg&&dlg.getAttribute('aria-labelledby'),
        panel: r(p), card: r(card), vw: innerWidth, vh: innerHeight,
        backdropFilter,
        overflow: document.body.style.overflow,
        htmlOverflow: document.documentElement.style.overflow,
        focus: document.activeElement&&(document.activeElement.getAttribute('aria-label')||document.activeElement.id||document.activeElement.tagName),
        textLen: (body&&(body.innerText||body.textContent)||'').length,
        hasMTF: /MTF/i.test((body&&(body.innerText||body.textContent))||''),
        cardInView: card&&(()=>{const b=card.getBoundingClientRect();return b.bottom>0&&b.top<innerHeight})(),
      };
    }""")
    return p1, p2, info

def main():
    with sync_playwright() as p:
        # --- 23 mm f/1.8 APS-C 1.5x = 35 mm f/2.8 ---
        b,ctx,pg,errs,sc,third = launch(p,1280,900)
        pg.evaluate("""()=>{
          if(typeof setMode==='function')setMode('mm');
          const foc=$('foc'), ap=$('ap');
          if(foc){foc.value='23'; foc.dispatchEvent(new Event('input',{bubbles:true}))}
          if(ap){ap.value='1.8'; ap.dispatchEvent(new Event('input',{bubbles:true}))}
          if(typeof choose==='function')choose('apsc-fuji');
          if(typeof invalidate==='function')invalidate();
        }""")
        pg.wait_for_timeout(200)
        eq = pg.evaluate("""()=>{
          const t=document.body.innerText;
          return {
            rFoc: (document.getElementById('rFoc')||{}).innerText,
            rAp: (document.getElementById('rAp')||{}).innerText,
            text: t.includes('35') && t.includes('2,8') || t.includes('2.8')
          };
        }""")
        # engine result fields
        chk("23 mm f/1.8 APS-C 1.5x: focale equivalente 35",
            eq and ("35" in (eq.get("rFoc") or "")), eq)
        chk("23 mm f/1.8 APS-C 1.5x: apertura ~2,8",
            eq and (("2,8" in (eq.get("rAp") or "")) or ("2.8" in (eq.get("rAp") or ""))), eq)
        chk("23 mm: niente pageerror", not errs, errs)

        # --- cookie audit runtime ---
        stor = pg.evaluate("""()=>({
          cookie: document.cookie,
          ls: Object.fromEntries(Object.entries(localStorage)),
          ss: Object.fromEntries(Object.entries(sessionStorage)),
        })""")
        chk("runtime: document.cookie vuoto", stor["cookie"]=="", stor["cookie"])
        chk("runtime: sessionStorage vuoto", stor["ss"]=={}, stor["ss"])
        # localStorage may have theme/formato after interaction
        unexpected = [k for k in stor["ls"] if not k.startswith("equivFF.")]
        chk("runtime: localStorage solo chiavi equivFF.*", unexpected==[], stor["ls"])
        chk("runtime: nessuna Set-Cookie", sc==[], sc[:5])
        chk("runtime: nessuna richiesta a terzi", third==[], third[:8])
        ctx.close(); b.close()

        # --- screenshots + modal closed/open ---
        configs = [
            (1280, 900, False, "light", "v9g-1280-light"),
            (1280, 900, False, "dark", "v9g-1280-dark"),
            (390, 844, True, "light", "v9g-390-light"),
            (390, 844, True, "dark", "v9g-390-dark"),
        ]
        for w,h,mob,scheme,tag in configs:
            b,ctx,pg,errs,sc,third = launch(p,w,h,scheme,mob)
            # closed: full guide must NOT be visible as a block under the card
            closed = pg.evaluate("""()=>{
              const dlg=document.getElementById('guida-potere-risolvente');
              const card=document.getElementById('guideRP');
              const secVis=dlg && (dlg.open||dlg.hasAttribute('open'));
              const cr=card.getBoundingClientRect();
              const below=dlg && !dlg.open;
              // is the dialog in normal flow under the card?
              const cs=getComputedStyle(dlg);
              const inFlow = cs.position!=='fixed' && cs.position!=='absolute' && cs.display!=='none' && !dlg.close;
              return {
                tag: dlg&&dlg.tagName,
                open: !!(dlg&&(dlg.open||dlg.hasAttribute('open'))),
                display: cs.display,
                position: cs.position,
                ariaModal: dlg&&dlg.getAttribute('aria-modal'),
                labelledby: dlg&&dlg.getAttribute('aria-labelledby'),
                cardBottom: cr.bottom,
                dlgTop: dlg.getBoundingClientRect().top,
                dlgH: dlg.getBoundingClientRect().height,
                dlgDisplayNoneOrClosed: cs.display==='none' || !dlg.open,
                cardHasFull: /Perceptual Megapixels/i.test(card.innerText) && /Cambridge in Colour/i.test(card.innerText),
                link: (card.querySelector('a')||{}).getAttribute('href'),
                h1: document.querySelectorAll('h1').length,
              };
            }""")
            chk(f"{tag}: dialog presente, chiuso all'avvio",
                closed["tag"]=="DIALOG" and closed["open"] is False and closed["dlgDisplayNoneOrClosed"],
                closed)
            chk(f"{tag}: la card non contiene la guida intera", not closed["cardHasFull"], closed)
            chk(f"{tag}: aria-labelledby=guidaRPH", closed["labelledby"]=="guidaRPH", closed)
            chk(f"{tag}: link Leggi la guida", "guida-potere-risolvente" in (closed["link"] or ""), closed)
            chk(f"{tag}: un solo h1", closed["h1"]==1, closed)

            p1,p2,info = shots(pg, tag)
            chk(f"{tag}: screenshot chiusa e modale", p1.is_file() and p2.is_file() and p1.stat().st_size>1000 and p2.stat().st_size>1000, (p1,p2))
            chk(f"{tag}: modale aperta", info["open"] is True, info)
            chk(f"{tag}: hash deep link", "guida-potere-risolvente" in info["hash"], info)
            chk(f"{tag}: aria-modal", info["ariaModal"]=="true", info)
            chk(f"{tag}: testo guida visibile (MTF)", info["hasMTF"] and info["textLen"]>200, info)
            chk(f"{tag}: body locked", info["overflow"]=="hidden" or info["htmlOverflow"]=="hidden", info)
            chk(f"{tag}: niente backdrop-filter pesante",
                (info["backdropFilter"] in (None,"none","None","") or "none" in str(info["backdropFilter"]).lower()),
                info["backdropFilter"])
            # panel inside viewport, no overflow
            pan=info["panel"]
            if pan:
                chk(f"{tag}: pannello dentro il viewport",
                    pan["l"]>=-1 and pan["t"]>=-1 and pan["r"]<=info["vw"]+2 and pan["b"]<=info["vh"]+2,
                    pan)
                if w<=400:
                    # nearly full screen at 390
                    chk(f"{tag}: quasi a tutto schermo",
                        pan["w"]>=info["vw"]*0.92 and pan["h"]>=info["vh"]*0.92,
                        (pan, info["vw"], info["vh"]))
            # focus is in the dialog (close button)
            chk(f"{tag}: focus nel dialog",
                info["focus"] and ("Chiudi" in str(info["focus"]) or info["focus"] in ("guidaRPH","BUTTON","gmodal-x")),
                info["focus"])

            # Esc closes, focus returns to link
            # first set lastFocus by clicking the link path
            pg.evaluate("()=>{if(window.closeGuidaRP)closeGuidaRP()}")
            pg.wait_for_timeout(100)
            pg.locator("#guideRP a[href='#guida-potere-risolvente']").focus()
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(200)
            opened=pg.evaluate("()=>{const d=document.getElementById('guida-potere-risolvente');return !!(d&&d.open)}")
            chk(f"{tag}: Invio sul link apre la modale", opened is True, opened)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(200)
            after=pg.evaluate("""()=>{
              const d=document.getElementById('guida-potere-risolvente');
              const ae=document.activeElement;
              return {
                open:!!(d&&d.open),
                hash:location.hash,
                focusHref: ae&&ae.getAttribute('href'),
                focusText: ae&&(ae.innerText||'').trim(),
                overflow: document.body.style.overflow
              };
            }""")
            chk(f"{tag}: Esc chiude", after["open"] is False, after)
            chk(f"{tag}: focus torna al link «Leggi la guida»",
                (after.get("focusHref") or "").find("guida-potere-risolvente")>=0
                or "Leggi la guida" in (after.get("focusText") or ""),
                after)
            chk(f"{tag}: body sbloccato", after["overflow"] in ("", None), after)
            chk(f"{tag}: hash rimosso", "guida-potere-risolvente" not in (after["hash"] or ""), after)

            # overlay click
            pg.locator("#guideRP a[href='#guida-potere-risolvente']").click()
            pg.wait_for_timeout(150)
            # click the dialog itself (backdrop)
            pg.evaluate("""()=>{
              const d=document.getElementById('guida-potere-risolvente');
              d.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:1,clientY:1}));
            }""")
            # more reliable: click at corner of viewport which is the dialog backdrop
            # Native dialog: click at (2,2)
            try:
                # if still open, click visually
                if pg.evaluate("()=>document.getElementById('guida-potere-risolvente').open"):
                    pg.mouse.click(2, 2)
                    pg.wait_for_timeout(150)
            except Exception as e:
                pass
            ov=pg.evaluate("()=>!!document.getElementById('guida-potere-risolvente').open")
            chk(f"{tag}: click sull'overlay chiude", ov is False, ov)

            # × button
            pg.locator("#guideRP a[href='#guida-potere-risolvente']").click()
            pg.wait_for_timeout(150)
            pg.locator("dialog.gmodal [data-close]").click()
            pg.wait_for_timeout(150)
            xcl=pg.evaluate("()=>!!document.getElementById('guida-potere-risolvente').open")
            chk(f"{tag}: pulsante × chiude", xcl is False, xcl)

            # deep link
            pg.evaluate("()=>{location.hash='#guida-potere-risolvente'}")
            pg.wait_for_timeout(200)
            dl=pg.evaluate("()=>!!document.getElementById('guida-potere-risolvente').open")
            chk(f"{tag}: #guida-potere-risolvente apre la modale", dl is True, dl)

            # focus trap: Tab stays in dialog
            pg.keyboard.press("Tab")
            pg.keyboard.press("Tab")
            pg.keyboard.press("Tab")
            trap=pg.evaluate("""()=>{
              const d=document.getElementById('guida-potere-risolvente');
              return d.contains(document.activeElement) || document.activeElement===d;
            }""")
            chk(f"{tag}: Tab resta nel dialog (focus trap)", trap is True, trap)
            chk(f"{tag}: niente pageerror", not errs, errs[:3])
            ctx.close(); b.close()

        # --- deep link on load ---
        b = p.chromium.launch(executable_path=CHROME)
        ctx = b.new_context(viewport={"width":1280,"height":900}, locale="it-IT")
        pg = ctx.new_page()
        pg.goto(URL+"#guida-potere-risolvente", wait_until="domcontentloaded", timeout=20000)
        pg.wait_for_timeout(400)
        onload=pg.evaluate("()=>!!document.getElementById('guida-potere-risolvente').open")
        chk("caricamento con hash: modale già aperta", onload is True, onload)
        ctx.close(); b.close()

        # --- privacy page ---
        b = p.chromium.launch(executable_path=CHROME)
        ctx = b.new_context(viewport={"width":1280,"height":900}, locale="it-IT")
        pg = ctx.new_page()
        pg.goto(URL.rsplit("/",1)[0]+"/privacy-cookie.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(200)
        # Site owner: the JSON-LD author of index.html (or $SITE_AUTHOR), never hard-coded here.
        import re as _re, urllib.request as _ur
        _idx=_ur.urlopen(URL).read().decode("utf-8","ignore")
        _m=_re.search(r'"author":\s*\{[^}]*"name":\s*"([^"]+)"',_idx)
        author=os.environ.get("SITE_AUTHOR") or (_m.group(1) if _m else "")
        pt=pg.evaluate("""(AUTHOR)=>{
          const t=document.body.innerText;
          return {
            title: document.title,
            h1: document.querySelector('h1')&&document.querySelector('h1').innerText,
            hasEmail: !!document.querySelector('a[href^="mailto:"]'),
            hasGarante: /Garante/.test(t) && /2021/.test(t),
            hasNoBanner: /non è richiesto un banner/i.test(t) || /non e richiesto un banner/i.test(t),
            hasLS: /equivFF\\.theme/.test(t) && /equivFF\\.lente/.test(t),
            hasNoCookie: /non impostano cookie/i.test(t) || /non usa cookie/i.test(t),
            hasRCE: /RCE Foto/.test(t),
            hasAuthor: !!AUTHOR && t.includes(AUTHOR),
            hasDate: /Ultimo aggiornamento: 24 novembre 2026/.test(t)
          };
        }""", author)
        pg.screenshot(path=str(OUT/"v9g-privacy-1280.png"), full_page=True)
        chk("privacy: titolo e h1", "Privacy" in (pt["title"] or "") and "rivacy" in (pt["h1"] or ""), pt)
        chk("privacy: contact e-mail link (mailto)", pt["hasEmail"], pt)
        chk("privacy: Garante 2021, niente banner richiesto", pt["hasGarante"] and pt["hasNoBanner"], pt)
        chk("privacy: elenca le chiavi localStorage", pt["hasLS"], pt)
        chk("privacy: dichiara assenza cookie", pt["hasNoCookie"], pt)
        chk("privacy: RCE, site owner (JSON-LD author), date", pt["hasRCE"] and pt["hasAuthor"] and pt["hasDate"], pt)
        ctx.close(); b.close()

    print(f"\nPASS {len(OK)}  FAIL {len(FAIL)}")
    for f in FAIL:
        print(" -", f)
    return 0 if not FAIL else 1

if __name__=="__main__":
    sys.exit(main())

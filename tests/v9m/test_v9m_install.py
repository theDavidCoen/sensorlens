#!/usr/bin/env python3
"""0.14.1 (v9m): install invitation. When to show or hide, dismissal expiry,
standalone detection, iOS Safari detection. No cookies, no network."""
import os, sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
JS = os.path.join(REPO, "src", "v9m", "install.js")
PAGE = os.path.join(REPO, "site", "index.html")
PRIV = os.path.join(REPO, "site", "privacy-cookie.html")
SW = os.path.join(REPO, "site", "sw.js")
OK, FAIL = [], []

def chk(n, c, info=None):
    (OK if c else FAIL).append(n)
    print(("PASS " if c else "FAIL ") + n + ("" if c else "  -> " + str(info)[:500]))

NOW = 1700000000000
DAY = 24 * 60 * 60 * 1000
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
IPAD = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15"
MAC = IPAD
CRIOS = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/120.0.6099.119 Mobile/15E148 Safari/604.1"
FXIOS = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) FxiOS/120.0 Mobile/15E148 Safari/605.1.15"
EDGIOS = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) EdgiOS/120.0.2210.105 Version/17.0 Mobile/15E148 Safari/604.1"
IG = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 300.0.0.0.0"
FB = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 [FBAN/FBIOS;FBAV/1.0]"
GSA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) GSA/300.0.0 Mobile/15E148 Safari/604.1"
WEBVIEW = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Safari/604.1"
FIREFOX = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
EDGE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0"
SAMSUNG = "Mozilla/5.0 (Linux; Android 14; SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/23.0 Chrome/115.0.0.0 Mobile Safari/537.36"
ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.43 Mobile Safari/537.36"

def base(**kw):
    e = dict(ua="", navPlatform="", maxTouchPoints=0, displayModeStandalone=False, navStandalone=False,
             chromiumPrompt=False, priorVisit=False, calcDone=False, painted=True, installed=False,
             dismissStored=None, now=NOW)
    e.update(kw)
    return e

src = open(JS, encoding="utf-8").read() if os.path.exists(JS) else ""
chk("install.js exists", bool(src), JS)
chk("install.js: no cookie and no sessionStorage",
    src and "document.cookie" not in src and "sessionStorage" not in src)
chk("install.js: dismissal key is equivFF.installa", '"equivFF.installa"' in src)
chk("install.js: no long dash", "\u2014" not in src)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    pg = b.new_page()
    pg.set_content("<!doctype html><title>t</title>")
    pg.add_script_tag(content=src)
    def decide(env):
        return pg.evaluate("(e)=>slInstall.decide(e)", env)
    def show(env):
        d = decide(env)
        return d["show"], d["kind"]

    chk("hidden before first paint", show(base(ua=CHROME, chromiumPrompt=True, priorVisit=True, painted=False)) == (False, None))
    chk("hidden until a calculation or a return visit", show(base(ua=CHROME, chromiumPrompt=True, painted=True)) == (False, None))
    chk("chromium: show after a calculation when the browser offers install",
        show(base(ua=CHROME, chromiumPrompt=True, calcDone=True)) == (True, "chromium"))
    chk("chromium: show on a return visit when the browser offers install",
        show(base(ua=ANDROID, chromiumPrompt=True, priorVisit=True)) == (True, "chromium"))
    chk("Edge and Samsung Internet use the same prompt, only after it fires",
        show(base(ua=EDGE, chromiumPrompt=True, calcDone=True)) == (True, "chromium")
        and show(base(ua=SAMSUNG, chromiumPrompt=True, priorVisit=True)) == (True, "chromium")
        and show(base(ua=EDGE, chromiumPrompt=False, calcDone=True)) == (False, None)
        and show(base(ua=SAMSUNG, chromiumPrompt=False, calcDone=True)) == (False, None))
    chk("Firefox desktop: never, even if a prompt flag is set",
        show(base(ua=FIREFOX, chromiumPrompt=True, calcDone=True, priorVisit=True)) == (False, None))
    chk("Chrome without beforeinstallprompt: nothing",
        show(base(ua=CHROME, chromiumPrompt=False, calcDone=True)) == (False, None))
    chk("iPhone Safari: instructions after engagement",
        show(base(ua=IPHONE, calcDone=True)) == (True, "ios"))
    chk("iPadOS Safari (desktop UA, touch): instructions",
        show(base(ua=IPAD, navPlatform="MacIntel", maxTouchPoints=5, priorVisit=True)) == (True, "ios"))
    chk("Mac Safari: nothing",
        show(base(ua=MAC, navPlatform="MacIntel", maxTouchPoints=0, calcDone=True)) == (False, None))
    chk("iOS Chrome, Firefox, Edge: nothing",
        show(base(ua=CRIOS, calcDone=True)) == (False, None)
        and show(base(ua=FXIOS, calcDone=True)) == (False, None)
        and show(base(ua=EDGIOS, calcDone=True)) == (False, None))
    chk("iOS in-app browsers: nothing",
        show(base(ua=IG, calcDone=True)) == (False, None)
        and show(base(ua=FB, priorVisit=True)) == (False, None)
        and show(base(ua=GSA, calcDone=True)) == (False, None)
        and show(base(ua=WEBVIEW, calcDone=True)) == (False, None))
    chk("already installed (display-mode standalone): hidden",
        show(base(ua=CHROME, chromiumPrompt=True, calcDone=True, displayModeStandalone=True)) == (False, None))
    chk("already installed (navigator.standalone): hidden",
        show(base(ua=IPHONE, calcDone=True, navStandalone=True)) == (False, None))
    chk("appinstalled: hidden",
        show(base(ua=CHROME, chromiumPrompt=True, calcDone=True, installed=True)) == (False, None))
    chk("Non ora hides for about 30 days",
        show(base(ua=CHROME, chromiumPrompt=True, calcDone=True, dismissStored=str(NOW + 30 * DAY))) == (False, None)
        and show(base(ua=IPHONE, calcDone=True, dismissStored=str(NOW + 1000))) == (False, None))
    chk("dismissal expires: the banner can return",
        show(base(ua=CHROME, chromiumPrompt=True, priorVisit=True, dismissStored=str(NOW))) == (True, "chromium")
        and show(base(ua=IPHONE, calcDone=True, dismissStored=str(NOW - 1))) == (True, "ios"))
    chk("a broken dismissal value does not hide the banner",
        show(base(ua=IPHONE, priorVisit=True, dismissStored="no")) == (True, "ios"))
    chk("an expiry further ahead than 30 days does not hide the banner",
        show(base(ua=CHROME, chromiumPrompt=True, calcDone=True, dismissStored=str(NOW + 30 * DAY + 1))) == (True, "chromium"))
    chk("an in-memory dismissal hides the banner when storage cannot be written",
        show(base(ua=CHROME, chromiumPrompt=True, calcDone=True, sessionDismiss=True)) == (False, None))
    ms = pg.evaluate("slInstall.DISMISS_MS")
    chk("dismissal length is 30 days", ms == 30 * DAY, ms)
    chk("dismissUntil is now plus 30 days", pg.evaluate("(n)=>slInstall.dismissUntil(n)", NOW) == NOW + 30 * DAY)

    # page
    H = open(PAGE, encoding="utf-8").read()
    P = open(PRIV, encoding="utf-8").read()
    sw = open(SW, encoding="utf-8").read()
    chk("page: banner markup, Italian actions, hidden until shown",
        'id="slInstall"' in H and "hidden" in H.split('id="slInstall"', 1)[1][:80]
        and ">Installa<" in H and ">Non ora<" in H and "Aggiungi alla schermata Home" in src)
    chk("page: install script is inline (CSP has no external script host)",
        "src/v9m/install.js" not in H and "install.js" not in H and src.strip() in H)
    chk("privacy: lists equivFF.installa, the expiry, the return visit, and still says no cookies",
        "<code>equivFF.installa</code>" in P and "data di scadenza" in P and "annulli la finestra di installazione del browser" in P
        and "non è la prima visita" in P
        and "contatore di visite" in P and "non impostano cookie" in P and "25 novembre 2026" in P)
    chk("SW cache sensorlens-v9m-5", 'const VERSION = "sensorlens-v9m-5";' in sw)

    PLACE = """()=>{
      function hit(a,b){return b.width>0&&b.height>0&&!(a.bottom<=b.top+.5||a.top>=b.bottom-.5||a.right<=b.left+.5||a.left>=b.right-.5);}
      const el=document.getElementById('slInstall');
      const head=document.querySelector('.sitehead');
      const bbox=el.getBoundingClientRect();
      const hbox=head.getBoundingClientRect();
      const targets=[
        ['brand',document.querySelector('.sitehead .brand')],
        ['spotBtn',document.getElementById('spotBtn')],
        ['themeBtn',document.getElementById('themeBtn')],
        ['navCalcolatore',document.querySelector('.headnav .navcta')],
        ['n1',document.getElementById('n1')],['n2',document.getElementById('n2')],['n3',document.getElementById('n3')],
        ['again',document.getElementById('again')],
        ['hzr',document.getElementById('hzr')],
        ['rFoc',document.getElementById('rFoc')],
        ['rapidoCard',document.getElementById('rapidoCard')],
        ['homeFrame',document.getElementById('homeFrame')],
        ['homeSen',document.getElementById('homeSen')],
      ];
      const overlaps={};
      for(const [name,node] of targets){
        if(!node||node.hidden) continue;
        const box=node.getBoundingClientRect();
        if(box.width<1||box.height<1) continue;
        overlaps[name]=hit(bbox,box);
      }
      const top0=bbox.top;
      const headStuck=Math.abs(hbox.top)<2;
      function place(){window.dispatchEvent(new Event('scroll'));}
      window.scrollTo(0,40); place();
      const nudgeHead=head.getBoundingClientRect();
      const nudgeBan=el.getBoundingClientRect();
      window.scrollTo(0,Math.max(0,document.body.scrollHeight-window.innerHeight)); place();
      const farHead=head.getBoundingClientRect();
      const farBan=el.getBoundingClientRect();
      const tracks=(nodeHead,nodeBan)=>Math.abs(nodeBan.top-Math.max(0,nodeHead.bottom))<3;
      const pad=parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)||0;
      const calc=document.getElementById('calcolatore');
      const rap=document.getElementById('rapido');
      const sm=parseFloat(getComputedStyle(calc).scrollMarginTop)||0;
      const smRap=parseFloat(getComputedStyle(rap).scrollMarginTop)||0;
      document.documentElement.style.scrollBehavior='auto';
      rap.scrollIntoView({block:'start',behavior:'auto'});
      const rapTop=rap.getBoundingClientRect().top;
      calc.scrollIntoView({block:'start',behavior:'auto'});
      const anchorTop=calc.getBoundingClientRect().top;
      const once=96+(el.hidden?0:bbox.height);
      const inBand=(t)=>t>=once-20&&t<=once+16;
      const anchorOk=inBand(anchorTop)&&inBand(rapTop)&&Math.abs(sm-96)<1&&Math.abs(smRap-96)<1&&Math.abs(pad-(el.hidden?0:bbox.height))<4;
      window.scrollTo(0,0); place();
      const skip=document.querySelector('.skip');
      skip.focus();
      const skipBox=skip.getBoundingClientRect();
      const skipFocused=getComputedStyle(skip).outlineStyle!=='none'||document.activeElement===skip;
      const skipOk=skipBox.width>8&&skipBox.height>8&&!hit(bbox,skipBox);
      document.getElementById('themeBtn').focus();
      const tb=document.getElementById('themeBtn').getBoundingClientRect();
      const focusOk=tb.top>=0&&tb.bottom<=innerHeight+1&&!hit(bbox,tb);
      const inner=el.querySelector('.sl-install-in');
      const ib=inner?inner.getBoundingClientRect():bbox;
      const center=ib.left+ib.width/2;
      return {
        pos:getComputedStyle(el).position,
        belowHead:bbox.top>=hbox.bottom-1,
        headBottom:hbox.bottom,bannerTop:bbox.top,pinned:headStuck&&Math.abs(top0-hbox.bottom)<3,
        tracksNudge:tracks(nudgeHead,nudgeBan),
        tracksFar:farHead.bottom<1&&farBan.top<2,
        overlaps,anyOverlap:Object.values(overlaps).some(Boolean),
        pad,sm,anchorTop,rapTop,once,anchorOk,skipOk,skipFocused,focusOk,
        height:bbox.height,
        fullWidth:bbox.left<=2&&bbox.right>=innerWidth-2,
        centered:Math.abs(center-innerWidth/2)<24,
        card:ib.width<=680&&ib.width<innerWidth-40,
        slVar:parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sl-install-h'))||0
      };
    }"""

    def run_calc(page):
        page.evaluate("""()=>{
      document.documentElement.style.scrollBehavior='auto';
      visCam.drop();choose('apsc-fuji');
      $('foc').value='23'; $('foc').dispatchEvent(new Event('input',{bubbles:true}));
      $('n1').click();
      $('ap').value='1,8'; $('ap').dispatchEvent(new Event('input',{bubbles:true}));
      $('n2').click();
      $('n3').click();
      flush();
    }""")

    ctx = b.new_context(viewport={"width": 320, "height": 700}, is_mobile=True, has_touch=True,
                        locale="it-IT", reduced_motion="reduce")
    pg2 = ctx.new_page()
    errs = []
    reqs = []
    pg2.on("pageerror", lambda e: errs.append(str(e)))
    pg2.on("request", lambda r: reqs.append(r.url))
    pg2.goto(URL, wait_until="domcontentloaded")
    pg2.wait_for_timeout(500)
    early = pg2.evaluate("""()=>{
      const skip=document.querySelector('.skip');
      const next=skip&&skip.nextElementSibling;
      return {
        hidden: document.getElementById('slInstall').hidden,
        cookie: document.cookie,
        pos: getComputedStyle(document.getElementById('slInstall')).position,
        afterSkip: !!(next&&next.id==='slInstall')
      };
    }""")
    chk("first visit: banner stays hidden, no cookie, fixed shell after the skip link",
        early["hidden"] is True and early["cookie"] == "" and early["pos"] == "fixed" and early["afterSkip"] is True, early)
    run_calc(pg2)
    pg2.wait_for_timeout(600)
    hidden_anchor = pg2.evaluate("""()=>{
      const r=document.getElementById('rapido');
      const calc=document.getElementById('calcolatore');
      document.documentElement.style.scrollBehavior='auto';
      const auto=r.getBoundingClientRect().top;
      r.scrollIntoView({block:'start',behavior:'auto'});
      const rapTop=r.getBoundingClientRect().top;
      calc.scrollIntoView({block:'start',behavior:'auto'});
      const calcTop=calc.getBoundingClientRect().top;
      return {auto, rapTop, calcTop,
        pad:parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)||0,
        sm:parseFloat(getComputedStyle(r).scrollMarginTop)||0,
        hidden:document.getElementById('slInstall').hidden};
    }""")
    chk("banner hidden: calculation auto-scroll and anchors land at 96 px, not 192",
        hidden_anchor["hidden"] and hidden_anchor["pad"] < 2 and abs(hidden_anchor["sm"] - 96) < 1
        and 80 <= hidden_anchor["auto"] <= 120 and 80 <= hidden_anchor["rapTop"] <= 120
        and 80 <= hidden_anchor["calcTop"] <= 120, hidden_anchor)
    before_n = len(reqs)
    pg2.evaluate("()=>window.dispatchEvent(new Event('beforeinstallprompt', {cancelable: true}))")
    pg2.wait_for_timeout(200)
    fmt = pg2.evaluate("""()=>{
      const ev={defaultPrevented:true};
      const el=document.getElementById('slInstall');
      const foc=document.getElementById('rFoc');
      const txt=document.getElementById('slInstallTxt');
      return {hidden:el.hidden,ready:document.body.classList.contains('ready'),
        go:document.getElementById('slInstallGo').textContent,
        later:document.getElementById('slInstallLater').textContent,
        wide:txt.scrollWidth<=txt.clientWidth+1,
        region:el.getAttribute('role')==='region',
        aria:el.getAttribute('aria-label')||''};
    }""")
    chk("beforeinstallprompt is cancelled and the banner shows after a real calculation",
        fmt["hidden"] is False and fmt["ready"] is True
        and fmt["go"] == "Installa" and fmt["later"] == "Non ora", fmt)
    pg2.evaluate("window.scrollTo(0,0)")
    lay320 = pg2.evaluate(PLACE)
    chk("at 320 px banner sits below the header, does not cover controls, and follows the header when it leaves",
        lay320["pos"] == "fixed" and lay320["belowHead"] and lay320["pinned"] and lay320["tracksNudge"]
        and lay320["tracksFar"] and not lay320["anyOverlap"]
        and lay320["height"] <= 140 and lay320["fullWidth"], lay320)
    chk("at 320 px anchors use the banner height once and stay below a double offset",
        lay320["anchorOk"] and lay320["anchorTop"] <= lay320["once"] + 16
        and lay320["rapTop"] <= lay320["once"] + 16 and lay320["slVar"] <= lay320["height"] + 2, lay320)
    chk("at 320 px Tab focus on theme and skip link stays visible, not under the banner",
        lay320["focusOk"] and lay320["skipOk"], lay320)

    ctx390 = b.new_context(viewport={"width": 390, "height": 700}, is_mobile=True, has_touch=True,
                            locale="it-IT", reduced_motion="reduce")
    pg390 = ctx390.new_page()
    pg390.goto(URL, wait_until="domcontentloaded")
    pg390.wait_for_timeout(400)
    run_calc(pg390)
    pg390.wait_for_timeout(500)
    pg390.evaluate("()=>window.dispatchEvent(new Event('beforeinstallprompt', {cancelable: true}))")
    pg390.wait_for_timeout(200)
    pg390.evaluate("window.scrollTo(0,0)")
    lay390 = pg390.evaluate(PLACE)
    chk("at 390 px banner follows the header, anchors land once, and controls stay clear",
        lay390["pos"] == "fixed" and lay390["belowHead"] and lay390["pinned"] and lay390["tracksNudge"]
        and lay390["tracksFar"] and not lay390["anyOverlap"] and lay390["fullWidth"]
        and lay390["anchorOk"] and lay390["rapTop"] <= lay390["once"] + 16 and lay390["focusOk"], lay390)
    ctx390.close()

    chk("showing the banner sends no request", reqs[before_n:] == [], reqs[before_n:][:4])
    page_host = urlparse(URL).netloc
    hosts = sorted({urlparse(u).netloc for u in reqs if urlparse(u).scheme in ("http", "https")})
    chk("every observed request stays on this origin", hosts == [page_host], hosts)

    pg2.locator("#slInstallLater").click()
    dismissed = pg2.evaluate("""()=>{
      const v = localStorage.getItem('equivFF.installa');
      const n = Number(v);
      return {hidden: document.getElementById('slInstall').hidden, days: (n - Date.now())/86400000,
        cookie: document.cookie, focus: document.activeElement && document.activeElement.id,
        keys: Object.keys(localStorage)};
    }""")
    chk("Non ora stores the expiry, hides the banner, and moves focus to Ricomincia",
        dismissed["hidden"] is True and 29 <= dismissed["days"] <= 31 and dismissed["cookie"] == ""
        and dismissed["focus"] == "again" and all(k.startswith("equivFF.") for k in dismissed["keys"]), dismissed)
    after_later = len(reqs)
    pg2.evaluate("""()=>{ localStorage.setItem('equivFF.installa', String(Date.now()-1000)); slInstall.recompute(); }""")
    chk("an expired dismissal shows the banner again", pg2.evaluate("document.getElementById('slInstall').hidden") is False)
    chk("dismissal writes no request", reqs[after_later:] == [], reqs[after_later:][:4])

    def arm(outcome):
        pg2.evaluate("""(outcome)=>{
          window.__calls = 0;
          slInstall.rememberPrompt({
            prompt: function () {
              window.__calls++;
              if (window.__calls > 1) throw new Error('prompt twice');
              var other = outcome === 'dismissed' ? 'accepted' : 'dismissed';
              return Promise.resolve({outcome: other});
            },
            userChoice: Promise.resolve({outcome: outcome})
          });
        }""", outcome)
    arm("dismissed")
    pg2.evaluate("""()=>{ const go = document.getElementById('slInstallGo'); go.click(); go.click(); }""")
    pg2.wait_for_function("() => document.getElementById('slInstall').hidden === true")
    gone = pg2.evaluate("""()=>({calls: window.__calls, days: (Number(localStorage.getItem('equivFF.installa'))-Date.now())/86400000})""")
    chk("cancelling the native dialog dismisses for 30 days and a second click does not call prompt again",
        gone["calls"] == 1 and 29 <= gone["days"] <= 31, gone)
    pg2.evaluate("localStorage.removeItem('equivFF.installa')")
    arm("accepted")
    pg2.evaluate("""()=>{ const go = document.getElementById('slInstallGo'); go.click(); go.click(); }""")
    pg2.wait_for_function("() => document.getElementById('slInstall').hidden === true")
    accepted = pg2.evaluate("()=>({calls: window.__calls, stored: localStorage.getItem('equivFF.installa')})")
    chk("accepting the native dialog hides the banner without storing a dismissal, and prompt() runs once",
        accepted["calls"] == 1 and accepted["stored"] is None, accepted)

    pg2.evaluate("""()=>{
      const orig = localStorage.setItem.bind(localStorage);
      localStorage.setItem = function (k, v) { if (k === 'equivFF.installa') throw new Error('blocked'); return orig(k, v); };
      slInstall.rememberPrompt({prompt: function(){ return Promise.resolve({outcome:'accepted'}); }});
    }""")
    chk("banner is back so Non ora can be tried without storage", pg2.evaluate("document.getElementById('slInstall').hidden") is False)
    pg2.locator("#slInstallLater").click()
    blocked = pg2.evaluate("""()=>({hidden: document.getElementById('slInstall').hidden, stored: localStorage.getItem('equivFF.installa'),
      focus: document.activeElement && document.activeElement.id})""")
    chk("when storage throws, Non ora still hides the banner for this page view and moves focus",
        blocked["hidden"] is True and blocked["stored"] is None and blocked["focus"] == "again", blocked)
    order = pg2.evaluate("""()=>{
      const zoomBox = document.getElementById('hZoom');
      const again = document.getElementById('again');
      const later = document.getElementById('slInstallLater');
      zoomBox.hidden = false;
      later.click();
      const zoomFocus = document.activeElement && document.activeElement.id;
      zoomBox.hidden = true;
      again.hidden = true;
      later.click();
      const fallback = document.activeElement && document.activeElement.id;
      again.hidden = false;
      return {zoomFocus: zoomFocus, fallback: fallback};
    }""")
    chk("after close, focus goes to the zoom slider when it is visible, else to the header",
        order["zoomFocus"] == "hzr" and order["fallback"] == "themeBtn", order)

    pg2.evaluate("""()=>{
      slInstall.render(slInstall.decide({ua: %s, navPlatform:'', maxTouchPoints:0, displayModeStandalone:false,
        navStandalone:false, chromiumPrompt:false, priorVisit:true, calcDone:false, painted:true, installed:false,
        dismissStored:null, sessionDismiss:false, now: Date.now()}));
    }""" % __import__("json").dumps(IPHONE))
    ios = pg2.evaluate("""()=>{
      const go = document.getElementById('slInstallGo');
      return {hidden: document.getElementById('slInstall').hidden, go: go.hidden, txt: document.getElementById('slInstallTxt').textContent};
    }""")
    chk("iOS Safari copy explains Condividi then Aggiungi alla schermata Home, no Installa button",
        ios["hidden"] is False and ios["go"] is True and "Condividi" in ios["txt"] and "Aggiungi alla schermata Home" in ios["txt"], ios)
    pg2.evaluate("""()=>{ slInstall.rememberPrompt({prompt:function(){ return Promise.resolve({outcome:'accepted'}); }});
      window.dispatchEvent(new Event('appinstalled')); }""")
    chk("appinstalled hides the banner", pg2.evaluate("document.getElementById('slInstall').hidden") is True)
    chk("no JavaScript errors", not errs, errs[:3])
    ctx.close()

    wide = b.new_context(viewport={"width": 1280, "height": 800}, locale="it-IT", reduced_motion="reduce")
    pgw = wide.new_page()
    pgw.goto(URL, wait_until="domcontentloaded")
    pgw.wait_for_timeout(400)
    run_calc(pgw)
    pgw.wait_for_timeout(500)
    pgw.evaluate("()=>window.dispatchEvent(new Event('beforeinstallprompt', {cancelable: true}))")
    pgw.wait_for_timeout(200)
    pgw.evaluate("window.scrollTo(0,0)")
    lay = pgw.evaluate(PLACE)
    chk("at 1280 px banner follows the header as a centered card, no overlap, anchors land once",
        lay["pos"] == "fixed" and lay["belowHead"] and lay["pinned"] and lay["tracksNudge"] and lay["tracksFar"]
        and not lay["anyOverlap"] and lay["centered"] and lay["card"] and lay["height"] <= 140
        and lay["anchorOk"] and lay["rapTop"] <= lay["once"] + 16 and lay["focusOk"], lay)
    wide.close()
    b.close()

print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

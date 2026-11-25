#!/usr/bin/env python3
"""0.14.0 (v9m): install invitation. When to show or hide, dismissal expiry,
standalone detection, iOS Safari detection. No cookies, no network."""
import os, sys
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
chk("install.js: no cookie, sessionStorage, fetch or third-party URL",
    src and "document.cookie" not in src and "sessionStorage" not in src and "fetch(" not in src and "http://" not in src and "https://" not in src)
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
    chk("privacy: lists equivFF.installa and still says no cookies",
        "<code>equivFF.installa</code>" in P and "non impostano cookie" in P and "25 novembre 2026" in P)
    chk("SW cache sensorlens-v9m-1", 'const VERSION = "sensorlens-v9m-1";' in sw)

    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="it-IT")
    pg2 = ctx.new_page()
    errs = []
    pg2.on("pageerror", lambda e: errs.append(str(e)))
    pg2.goto(URL, wait_until="domcontentloaded")
    pg2.wait_for_timeout(400)
    early = pg2.evaluate("""()=>({
      hidden: document.getElementById('slInstall').hidden,
      cookie: document.cookie,
      pos: getComputedStyle(document.getElementById('slInstall')).position
    })""")
    chk("first visit: banner stays hidden, no cookie, not fixed or sticky",
        early["hidden"] is True and early["cookie"] == "" and early["pos"] in ("static", "relative"), early)
    pg2.evaluate("""()=>{
      slInstall.markCalcDone();
      slInstall.rememberPrompt({prompt: function(){ window.__prompted = true; }, userChoice: Promise.resolve({outcome:'dismissed'})});
    }""")
    pg2.wait_for_timeout(50)
    shown = pg2.evaluate("""()=>{
      const el = document.getElementById('slInstall');
      const go = document.getElementById('slInstallGo');
      const later = document.getElementById('slInstallLater');
      const txt = document.getElementById('slInstallTxt');
      const theme = document.getElementById('themeBtn').getBoundingClientRect();
      const box = el.getBoundingClientRect();
      const overlap = !(box.bottom <= theme.top || box.top >= theme.bottom || box.right <= theme.left || box.left >= theme.right);
      const hit = document.elementFromPoint(theme.left + theme.width/2, theme.top + theme.height/2);
      return {hidden: el.hidden, go: go.hidden, label: go.textContent, later: later.textContent,
        aria: el.getAttribute('aria-label') || el.querySelector('[aria-label]') && el.querySelector('[role=region],[aria-label]').getAttribute('aria-label'),
        region: !!el.querySelector('[role=region]') || el.getAttribute('role')==='region',
        txt: txt.textContent, overlap, hitTheme: !!(hit && (hit.id==='themeBtn' || hit.closest('#themeBtn'))),
        wide: txt.scrollWidth <= txt.clientWidth + 1, cookie: document.cookie};
    }""")
    chk("after a calculation, Chromium shows Installa and Non ora without covering the theme button",
        shown["hidden"] is False and shown["go"] is False and shown["label"] == "Installa" and shown["later"] == "Non ora"
        and "app" in shown["txt"].lower() and shown["overlap"] is False and shown["hitTheme"] is True and shown["wide"] is True
        and shown["cookie"] == "", shown)
    chk("banner region is labelled for assistive tech", shown["region"] and "install" in (shown["aria"] or "").lower(), shown)
    pg2.locator("#slInstallGo").click()
    chk("Installa calls the native prompt and does not write storage",
        pg2.evaluate("window.__prompted===true && localStorage.getItem('equivFF.installa')===null"))
    pg2.locator("#slInstallLater").click()
    dismissed = pg2.evaluate("""()=>{
      const v = localStorage.getItem('equivFF.installa');
      const n = Number(v);
      const left = n - Date.now();
      return {hidden: document.getElementById('slInstall').hidden, v, days: left/86400000, cookie: document.cookie,
        keys: Object.keys(localStorage)};
    }""")
    chk("Non ora hides the banner for about 30 days, only equivFF.installa, no cookie",
        dismissed["hidden"] is True and 29 <= dismissed["days"] <= 31 and dismissed["cookie"] == ""
        and all(k.startswith("equivFF.") for k in dismissed["keys"]), dismissed)
    pg2.evaluate("""()=>{ localStorage.setItem('equivFF.installa', String(Date.now()-1000)); slInstall.markCalcDone(); slInstall.recompute(); }""")
    chk("an expired dismissal shows the banner again", pg2.evaluate("document.getElementById('slInstall').hidden") is False)

    pg2.evaluate("""()=>{
      slInstall.render(slInstall.decide({ua: %s, navPlatform:'', maxTouchPoints:0, displayModeStandalone:false,
        navStandalone:false, chromiumPrompt:false, priorVisit:true, calcDone:false, painted:true, installed:false,
        dismissStored:null, now: Date.now()}));
    }""" % __import__("json").dumps(IPHONE))
    ios = pg2.evaluate("""()=>{
      const go = document.getElementById('slInstallGo');
      return {hidden: document.getElementById('slInstall').hidden, go: go.hidden, txt: document.getElementById('slInstallTxt').textContent};
    }""")
    chk("iOS Safari copy explains Condividi then Aggiungi alla schermata Home, no Installa button",
        ios["hidden"] is False and ios["go"] is True and "Condividi" in ios["txt"] and "Aggiungi alla schermata Home" in ios["txt"], ios)
    pg2.evaluate("window.dispatchEvent(new Event('appinstalled')); slInstall.recompute()")
    # appinstalled only matters for the live state, not for a direct render. Drive it through the live path:
    pg2.evaluate("""()=>{ slInstall.markCalcDone(); slInstall.rememberPrompt({prompt:function(){}, userChoice:Promise.resolve({outcome:'accepted'})});
      window.dispatchEvent(new Event('appinstalled')); }""")
    chk("appinstalled hides the banner", pg2.evaluate("document.getElementById('slInstall').hidden") is True)
    chk("no JavaScript errors", not errs, errs[:3])
    ctx.close()
    b.close()

print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

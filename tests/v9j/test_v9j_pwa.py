#!/usr/bin/env python3
"""v9j (0.10.0): verifica installabilità PWA con Chrome vero (era tests/v9i/test_v9i_pwa.py).
Simulated real origin: the host from site/manifest.webmanifest "id" (or $SITE_ORIGIN)
is mapped to 127.0.0.1:$TLS_PORT (sim_nginx.py applies the vhost allowlist and headers). Controlli: manifest caricato e
senza errori, nessuna violazione CSP, SW registrato e attivo con scope '/',
Page.getInstallabilityErrors vuoto, cache versionata, avvio offline,
dati JSON network-first (non serviti vecchi quando la rete c'è)."""
import json, os, sys, time
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
_MANIFEST=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../site/manifest.webmanifest")
_MAN=json.load(open(_MANIFEST,encoding="utf-8"))
_mid=_MAN.get("id")
if os.environ.get("SITE_ORIGIN"):
    ORIGIN=os.environ["SITE_ORIGIN"]
elif isinstance(_mid,str) and _mid.startswith("https://"):
    ORIGIN=_mid
else:
    ORIGIN="https://www.sensorlens.it/"
if not ORIGIN.endswith("/"):
    ORIGIN+="/"
HOST=urlparse(ORIGIN).hostname
OUT=os.environ.get("OUT",os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.test-output"))
os.makedirs(OUT,exist_ok=True)
OK,FAIL=[],[]
def chk(n,c,info=""):
    (OK if c else FAIL).append(n if c else f"{n}: {info}"); print(("ok  " if c else "FAIL"),n,"" if c else info)
# Installability APIs (Page.getAppId) need full Chrome/Chromium, not the headless shell:
# use $CHROME if set, otherwise Playwright's full Chromium build (channel "chromium", new headless).
BROWSER={"executable_path":os.environ["CHROME"]} if os.environ.get("CHROME") else {"channel":"chromium"}
with sync_playwright() as p:
    import shutil, tempfile
    SPKI=open(os.environ.get("SPKI_FILE","/tmp/sl-spki")).read().strip()   # self-signed test certificate, trusted only here
    ARGS=["--no-sandbox","--ignore-certificate-errors-spki-list="+SPKI,
          "--host-resolver-rules=MAP "+HOST+":443 127.0.0.1:"+os.environ.get("TLS_PORT","8443")]
    prof=tempfile.mkdtemp(prefix="sl-pwa-")
    ctx=p.chromium.launch_persistent_context(prof,**BROWSER,args=ARGS,
        viewport={"width":390,"height":844},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=ctx.pages[0] if ctx.pages else ctx.new_page(); cons=[]
    pg.on("console",lambda m: cons.append((m.type,m.text)))
    cdp=ctx.new_cdp_session(pg); cdp.send("Page.enable"); cdp.send("Log.enable")
    logs=[]; cdp.on("Log.entryAdded",lambda e: logs.append(e["entry"]))
    pg.goto(ORIGIN,wait_until="load"); 
    sw=pg.evaluate("""async()=>{const r=await Promise.race([navigator.serviceWorker.ready,new Promise((_,j)=>setTimeout(()=>j('timeout'),15000))]);
        for(let i=0;i<100&&r.active&&r.active.state!=='activated';i++)await new Promise(z=>setTimeout(z,100));
        return {scope:r.scope,state:r.active&&r.active.state,script:r.active&&r.active.scriptURL,ctrl:!!navigator.serviceWorker.controller}}""")
    chk("SW registrato e attivo",sw.get("state")=="activated",sw)
    chk("SW scope = radice",sw.get("scope")==ORIGIN,sw)
    chk("SW script = /sw.js",sw.get("script")==ORIGIN+"sw.js",sw)
    pg.reload(wait_until="load"); pg.wait_for_timeout(800)
    chk("pagina controllata dal SW dopo reload",pg.evaluate("!!navigator.serviceWorker.controller"))
    man=cdp.send("Page.getAppManifest")
    chk("manifest trovato",man.get("url","").endswith("/manifest.webmanifest"),man.get("url"))
    chk("manifest senza errori di parsing",not man.get("errors"),man.get("errors"))
    pm=man.get("parsed") or {}
    js=json.loads(man.get("data") or "{}")
    chk("display standalone",js.get("display")=="standalone",js.get("display"))
    chk("manifest id/start_url/scope relative",all(js.get(k)=="/" for k in ("start_url","scope","id")),js)
    chk("icone maskable 192 e 512",{i["sizes"] for i in js["icons"] if i.get("purpose")=="maskable"}=={"192x192","512x512"})
    inst=cdp.send("Page.getInstallabilityErrors")
    chk("Page.getInstallabilityErrors vuoto",inst.get("installabilityErrors")==[],inst)
    try:
        ids=cdp.send("Page.getAppId"); chk("Page.getAppId = origine",ids.get("appId")==ORIGIN,ids)
    except Exception as e: print("info getAppId non disponibile",e)
    csp=[l for l in logs if "Content Security Policy" in l.get("text","")]+[c for c in cons if "Content Security Policy" in c[1]]
    chk("nessuna violazione CSP (pagina, manifest, SW)",not csp,csp[:3])
    errs=[c for c in cons if c[0]=="error"]
    chk("nessun errore in console",not errs,errs[:3])
    # icone e screenshot raggiungibili tramite allowlist e decodificabili
    F=lambda u: pg.evaluate("""async(u)=>{const r=await fetch(u,{cache:'no-store'});const h={};r.headers.forEach((v,k)=>h[k]=v);return {s:r.status,h}}""",u)
    CAMIMG=pg.evaluate("()=>{const c=visCam.db().L.find(c=>c.img);return c&&c.img}")
    for u in ("favicon.ico","icon-maskable-192.png","icon-maskable-512.png","screenshots/mobile-1.png","screenshots/desktop-1.png","sw.js","manifest.webmanifest","fotocamere.json",CAMIMG,"hero/dof-m-f2-0.webp","hero/dof-b-f22.webp","hero/dof-scene-bg.webp","hero/dof-scene-person.webp","hero/hf-street-2400.webp","hero/dof-m-f4-0-1920.webp","hero/dof-b-f22-1920.webp","hero/dof-scene-bg-1920.webp","hero/dof-scene-person-1120.webp"):
        r=F(ORIGIN+u); chk(f"GET /{u} 200 (allowlist simulata)",r["s"]==200,r["s"])
    for u in ("index.v9h.html","obiettivi/","screenshots/x.txt","cam-img/x.txt","cam-img/../index.html.bak"):
        r=F(ORIGIN+u); chk(f"GET /{u} 404 (fuori allowlist)",r["s"]==404,r["s"])
    r=F(ORIGIN+"sw.js"); h=r["h"]
    chk("sw.js Cache-Control no-cache",h.get("cache-control")=="no-cache",h.get("cache-control"))
    chk("sw.js MIME JavaScript","javascript" in h.get("content-type",""),h.get("content-type"))
    chk("CSP header con worker-src 'self'","worker-src 'self'" in h.get("content-security-policy",""))
    keys=pg.evaluate("caches.keys()")
    chk("cache versionate sensorlens-v2-9-*",set(keys)>={"sensorlens-v2-9-core"} and all(k.startswith("sensorlens-v2-9-") for k in keys),keys)
    pre=pg.evaluate("""async()=>{const c=await caches.open('sensorlens-v2-9-core');return (await c.keys()).map(r=>new URL(r.url).pathname)}""")
    chk("precache pagina e dati",{"/","/lenses.json","/fotocamere.json","/update-status.json","/manifest.webmanifest","/favicon.ico","/privacy-cookie.html"}<=set(pre),pre)
    chk("precache: the two photos of the depth-of-field scene (0.12.0)",{"/hero/dof-scene-bg.webp","/hero/dof-scene-person.webp"}<=set(pre),pre)
    chk("precache does not include the OpticalLimits logo file", "/img/opticallimits-logo.png" not in set(pre), pre)
    # pulizia vecchie cache: crea una cache finta 'sensorlens-v9h-0-core', forza update+activate di un SW nuovo non serve: verifichiamo la logica con una cache finta e un nuovo SW registrato con query
    # network-first per i dati: il SW non deve rispondere dalla cache quando la rete c'è
    stamp=pg.evaluate("""async()=>{const r=await fetch('update-status.json',{cache:'no-cache'});return r.headers.get('date')}""")
    chk("update-status.json dalla rete (header Date presente)",bool(stamp),stamp)
    # offline: la pagina deve aprirsi dalla cache
    ctx.set_offline(True)
    try:
        pg.reload(wait_until="load",timeout=15000); pg.wait_for_timeout(500)
        t=pg.title(); chk("avvio offline dalla cache",t.startswith("SensorLens"),t)
        ok=pg.evaluate("""async()=>{try{const r=await fetch('lenses.json');return r.ok}catch(e){return false}}""")
        chk("lenses.json disponibile offline (ultima copia)",ok)
        ok=pg.evaluate("""async()=>{try{const r=await fetch('fotocamere.json');return r.ok&&(await r.json()).cameras.length>0}catch(e){return false}}""")
        chk("fotocamere.json disponibile offline (ultima copia)",ok)
    except Exception as e: chk("avvio offline dalla cache",False,str(e)[:200])
    ctx.set_offline(False)
    # standalone simulato: display-mode emulato via CDP + viewport senza barra del browser
    try:
        cdp.send("Emulation.setEmulatedMedia",{"features":[{"name":"display-mode","value":"standalone"}]})
        dm=pg.evaluate("matchMedia('(display-mode: standalone)').matches"); print("info display-mode standalone emulato:",dm)
    except Exception as e: print("info display-mode non emulabile",e)
    pg.set_viewport_size({"width":390,"height":800}); pg.reload(wait_until="load"); pg.wait_for_timeout(1200)
    pg.evaluate("window.scrollTo(0,0)")
    pg.screenshot(path=f"{OUT}/v9j-standalone-simulata-390.png")
    ctx.close()
    # pulizia delle cache vecchie: profilo nuovo, cache finta di versione precedente, poi registrazione
    prof2=tempfile.mkdtemp(prefix="sl-pwa2-")
    ctx=p.chromium.launch_persistent_context(prof2,**BROWSER,args=ARGS)
    pg=ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto(ORIGIN+"robots.txt")  # pagina fuori dal sito, nessun SW ancora
    pg.evaluate("""async()=>{
      await caches.open('sensorlens-v9j-1-core').then(c=>c.put('/x',new Response('x')));
      await caches.open('sensorlens-v9j-2-core').then(c=>c.put('/y',new Response('y')));
      await caches.open('sensorlens-v9j-3-core').then(c=>c.put('/z',new Response('z')));
      await caches.open('sensorlens-v9j-4-core').then(c=>c.put('/w',new Response('w')));
      await caches.open('sensorlens-v9j-5-core').then(c=>c.put('/v',new Response('v')));
      await caches.open('sensorlens-v9j-5-runtime').then(c=>c.put('/u',new Response('u')));
      await caches.open('sensorlens-v9l-1-core').then(c=>c.put('/t',new Response('t')));
      await caches.open('sensorlens-v9l-1-runtime').then(c=>c.put('/s',new Response('s')));
      await caches.open('sensorlens-v9l-2-core').then(c=>c.put('/r',new Response('r')));
      await caches.open('sensorlens-v9l-2-runtime').then(c=>c.put('/q',new Response('q')));
      await caches.open('sensorlens-v9l-3-core').then(c=>c.put('/p',new Response('p')));
      await caches.open('sensorlens-v9l-3-runtime').then(c=>c.put('/o',new Response('o')));
      await caches.open('sensorlens-v9m-5-core').then(c=>c.put('/n',new Response('n')));
      await caches.open('sensorlens-v9m-5-runtime').then(c=>c.put('/m',new Response('m')));
      await caches.open('sensorlens-v9m-6-core').then(c=>c.put('/ol6',new Response('6')));
      await caches.open('sensorlens-v9m-6-runtime').then(c=>c.put('/ol6r',new Response('6r')));
      await caches.open('sensorlens-v9m-7-core').then(c=>c.put('/ol7',new Response('7')));
      await caches.open('sensorlens-v9m-7-runtime').then(c=>c.put('/ol7r',new Response('7r')));
      await caches.open('sensorlens-v9m-8-core').then(c=>c.put('/ol8',new Response('8')));
      await caches.open('sensorlens-v9m-8-runtime').then(c=>c.put('/ol8r',new Response('8r')));
      await caches.open('sensorlens-v2-1-core').then(c=>c.put('/v21',new Response('v21')));
      await caches.open('sensorlens-v2-1-runtime').then(c=>c.put('/v21r',new Response('v21r')));
      await caches.open('sensorlens-v2-2-core').then(c=>c.put('/v22',new Response('v22')));
      await caches.open('sensorlens-v2-2-runtime').then(c=>c.put('/v22r',new Response('v22r')));
      await caches.open('sensorlens-v2-3-core').then(c=>c.put('/v23',new Response('v23')));
      await caches.open('sensorlens-v2-3-runtime').then(c=>c.put('/v23r',new Response('v23r')));
      await caches.open('sensorlens-v2-4-core').then(c=>c.put('/v24',new Response('v24')));
      await caches.open('sensorlens-v2-4-runtime').then(c=>c.put('/v24r',new Response('v24r')));
      await caches.open('sensorlens-v2-5-core').then(c=>c.put('/v25',new Response('v25')));
      await caches.open('sensorlens-v2-5-runtime').then(c=>c.put('/v25r',new Response('v25r')));
      await caches.open('sensorlens-v2-6-core').then(c=>c.put('/v26',new Response('v26')));
      await caches.open('sensorlens-v2-6-runtime').then(c=>c.put('/v26r',new Response('v26r')));
      await caches.open('sensorlens-v2-7-core').then(c=>c.put('/v27',new Response('v27')));
      await caches.open('sensorlens-v2-7-runtime').then(c=>c.put('/v27r',new Response('v27r')));
      await caches.open('sensorlens-v2-8-core').then(c=>c.put('/v28',new Response('v28')));
      await caches.open('sensorlens-v2-8-runtime').then(c=>c.put('/v28r',new Response('v28r')));
    }""")
    pg.goto(ORIGIN,wait_until="load")
    pg.evaluate("navigator.serviceWorker.ready"); pg.wait_for_timeout(800)
    keys=pg.evaluate("caches.keys()")
    chk("activate cancella le cache di versioni precedenti (sensorlens-v9j-1-* ... v9j-5-*, v9l-1-*, v9l-2-*, v9l-3-*, runtime compresa)",
        "sensorlens-v9j-1-core" not in keys and "sensorlens-v9j-2-core" not in keys and "sensorlens-v9j-3-core" not in keys and "sensorlens-v9j-4-core" not in keys
        and "sensorlens-v9j-5-core" not in keys and "sensorlens-v9j-5-runtime" not in keys and "sensorlens-v9l-1-core" not in keys and "sensorlens-v9l-1-runtime" not in keys and "sensorlens-v9l-2-core" not in keys and "sensorlens-v9l-2-runtime" not in keys and "sensorlens-v9l-3-core" not in keys and "sensorlens-v9l-3-runtime" not in keys and "sensorlens-v9m-1-core" not in keys and "sensorlens-v9m-1-runtime" not in keys and "sensorlens-v9m-3-core" not in keys and "sensorlens-v9m-4-core" not in keys and "sensorlens-v9m-4-runtime" not in keys and "sensorlens-v9m-5-core" not in keys and "sensorlens-v9m-5-runtime" not in keys and "sensorlens-v9m-6-core" not in keys and "sensorlens-v9m-6-runtime" not in keys and "sensorlens-v9m-7-core" not in keys and "sensorlens-v9m-7-runtime" not in keys and "sensorlens-v9m-8-core" not in keys and "sensorlens-v9m-8-runtime" not in keys and "sensorlens-v2-1-core" not in keys and "sensorlens-v2-1-runtime" not in keys and "sensorlens-v2-2-core" not in keys and "sensorlens-v2-2-runtime" not in keys and "sensorlens-v2-3-core" not in keys and "sensorlens-v2-3-runtime" not in keys and "sensorlens-v2-4-core" not in keys and "sensorlens-v2-4-runtime" not in keys and "sensorlens-v2-5-core" not in keys and "sensorlens-v2-5-runtime" not in keys and "sensorlens-v2-6-core" not in keys and "sensorlens-v2-6-runtime" not in keys and "sensorlens-v2-7-core" not in keys and "sensorlens-v2-7-runtime" not in keys and "sensorlens-v2-8-core" not in keys and "sensorlens-v2-8-runtime" not in keys and any(k.startswith("sensorlens-v2-9-") for k in keys),keys)
    ctx.close(); shutil.rmtree(prof,True); shutil.rmtree(prof2,True)
print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

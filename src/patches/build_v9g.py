from pathlib import Path
import hashlib, os

# Working directory with index.v9f.html (default: current directory).
ROOT = Path(os.environ.get("SENSORLENS_BUILD_DIR", "."))
SRC = ROOT / "index.v9f.html"
DST = ROOT / "index.v9g.html"
html = SRC.read_text()
v9f_sha = hashlib.sha256(SRC.read_bytes()).hexdigest()
assert v9f_sha == "20cbe8ce9853e2c826840ccbfd58ae030d637df71f2e51096a1269c501fce1ce", v9f_sha

CSS = r'''
/* v9g: guida potere risolvente in finestra modale (non sotto la card) */
dialog.gmodal{border:0;padding:0;margin:0;max-width:none;max-height:none;width:100%;height:100%;
  background:transparent;color:var(--ink);font-family:var(--font);
  display:none;align-items:center;justify-content:center;
  position:fixed;inset:0;z-index:120}
dialog.gmodal[open]{display:flex}
dialog.gmodal::backdrop{background:rgba(8,10,22,.62)}
.gmodal-p{position:relative;display:flex;flex-direction:column;
  width:min(820px,calc(100% - 48px));max-height:min(90vh,920px);
  background:var(--bg2);border:1px solid var(--line);border-radius:var(--r);
  box-shadow:var(--sh2);color:var(--ink);
  opacity:0;transform:translateY(10px);
  transition:opacity .16s ease,transform .16s ease;
  overflow:hidden}
dialog.gmodal[open] .gmodal-p{opacity:1;transform:none}
.gmodal-hd{display:flex;align-items:center;gap:12px;padding:16px 18px 14px;
  border-bottom:1px solid var(--line);flex:none;
  padding-top:calc(14px + env(safe-area-inset-top))}
.gmodal-hd h2{margin:0;flex:1;font:700 1.15rem/1.3 var(--font);color:var(--head-ink)}
.gmodal-x{all:unset;box-sizing:border-box;cursor:pointer;width:40px;height:40px;flex:none;
  display:flex;align-items:center;justify-content:center;border-radius:50%;
  font:600 1.5rem/1 var(--font);color:var(--mut)}
.gmodal-x:hover,.gmodal-x:focus-visible{background:var(--accSoft);color:var(--ink)}
.gmodal-x:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.gmodal-bd{flex:1;overflow:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;
  padding:18px 20px calc(20px + env(safe-area-inset-bottom));
  font-size:.95rem;line-height:1.55;color:var(--ink);max-width:85ch;margin:0 auto;width:100%;box-sizing:border-box}
.gmodal-bd h4{margin:1.3em 0 .45em;font-size:1.05rem}
.gmodal-bd p{margin:0 0 .9em}
.gmodal-bd a{color:var(--acc);font-weight:650}
.gmodal-bd a:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
@media (prefers-reduced-motion:reduce){
  .gmodal-p{transition:none!important;transform:none!important}
  dialog.gmodal[open] .gmodal-p{opacity:1;transform:none}
}
@media (max-width:480px){
  .gmodal-p{width:100%;max-width:100%;height:100%;max-height:100dvh;
    border-radius:0;border-left:0;border-right:0}
}
section.guide-full{display:none}
.foot-priv{display:inline;margin-left:.35em}
.foot-priv a{color:var(--acc);font-weight:650}
'''

anchor = "potere-risolvente{padding:16px 16px}\n}\n\n</style>"
print("STEP css anchor", html.count(anchor))
assert html.count(anchor)==1
html = html.replace(anchor, "potere-risolvente{padding:16px 16px}\n}\n"+CSS+"\n</style>", 1)

OLD_SEC = '''<section class="guide-full" id="guida-potere-risolvente" aria-labelledby="guidaRPH" tabindex="-1">
  <h2 id="guidaRPH">Potere risolvente dell'obiettivo</h2>
  <div id="guideRPBody">
    <p id="guideRPWait">Il testo completo della guida (MTF, P-MPix, densità di pixel, diaframma e diffrazione), con le fonti, sarà integrato quando la ricerca sarà pronta.</p>
  </div>
</section>'''
print("STEP section", html.count(OLD_SEC))
if html.count(OLD_SEC)!=1:
    i=html.find('id="guida-potere-risolvente"')
    print(repr(html[i-80:i+600]))
    raise SystemExit('section not found')
NEW_SEC = '''<dialog class="gmodal" id="guida-potere-risolvente" aria-labelledby="guidaRPH" aria-modal="true">
  <div class="gmodal-p" role="document">
    <div class="gmodal-hd">
      <h2 id="guidaRPH" tabindex="-1">Potere risolvente dell'obiettivo</h2>
      <button class="gmodal-x" type="button" data-close aria-label="Chiudi la guida">×</button>
    </div>
    <div class="gmodal-bd" id="guideRPBody">
      <p id="guideRPWait">Il testo completo della guida (MTF, P-MPix, densità di pixel, diaframma e diffrazione), con le fonti, sarà integrato quando la ricerca sarà pronta.</p>
    </div>
  </div>
</dialog>'''
html = html.replace(OLD_SEC, NEW_SEC, 1)

FOOT_OLD = "usati solo come riferimento visivo.</footer>"
print("STEP footer", html.count(FOOT_OLD))
assert html.count(FOOT_OLD)==1
html = html.replace(FOOT_OLD, "usati solo come riferimento visivo. <span class=\"foot-priv\"><a href=\"privacy-cookie.html\">Informativa su privacy e cookie</a></span></footer>", 1)

vis_end = "  body.innerHTML=t.innerHTML;\n})();"
print("STEP vis_end", html.count(vis_end))
assert html.count(vis_end)==1

JS = r'''
(function visGuideModal(){
  const dlg=document.getElementById("guida-potere-risolvente");
  const link=document.querySelector("#guideRP a[href='#guida-potere-risolvente']");
  if(!dlg)return;
  const closeBtn=dlg.querySelector("[data-close]");
  const title=document.getElementById("guidaRPH")||dlg.querySelector("h2");
  let lastFocus=null;
  const HASH="#guida-potere-risolvente";
  function isOpen(){return !!(dlg.open||dlg.hasAttribute("open"))}
  function lock(on){
    document.documentElement.style.overflow=on?"hidden":"";
    document.body.style.overflow=on?"hidden":"";
  }
  function setHash(on){
    const has=location.hash===HASH;
    if(on&&!has){try{history.pushState(null,"",HASH)}catch(e){location.hash=HASH}}
    if(!on&&has){try{history.pushState(null,"",location.pathname+location.search)}catch(e){}}
  }
  function focusables(){
    return [...dlg.querySelectorAll('a[href],button:not([disabled]),textarea,input,select,[tabindex]:not([tabindex="-1"])')]
      .filter(el=>{
        if(el.disabled)return false;
        const s=getComputedStyle(el);
        return s.visibility!=="hidden"&&s.display!=="none";
      });
  }
  function open(){
    if(isOpen())return;
    lastFocus=document.activeElement;
    if(typeof dlg.showModal==="function"){try{dlg.showModal()}catch(e){dlg.setAttribute("open","")}}
    else dlg.setAttribute("open","");
    dlg.setAttribute("aria-modal","true");
    lock(true);
    setHash(true);
    const t=closeBtn||title;
    if(t){try{t.focus()}catch(e){}}
  }
  function close(){
    if(!isOpen())return;
    if(typeof dlg.close==="function"&&dlg.open){try{dlg.close()}catch(e){dlg.removeAttribute("open")}}
    else dlg.removeAttribute("open");
    lock(false);
    setHash(false);
    const t=(lastFocus&&document.contains(lastFocus))?lastFocus:link;
    if(t){try{t.focus()}catch(e){}}
  }
  window.openGuidaRP=open;
  window.closeGuidaRP=close;
  if(link){link.addEventListener("click",e=>{e.preventDefault();open()})}
  dlg.addEventListener("click",e=>{
    if(e.target===dlg||e.target.closest("[data-close]")){e.preventDefault();close()}
  });
  dlg.addEventListener("cancel",e=>{e.preventDefault();close()});
  dlg.addEventListener("close",()=>{lock(false)});
  dlg.addEventListener("keydown",e=>{
    if(e.key==="Escape"){e.preventDefault();close();return}
    if(e.key!=="Tab"||!isOpen())return;
    const f=focusables();
    if(!f.length)return;
    const i=f.indexOf(document.activeElement);
    const next=e.shiftKey?(i<=0?f.length-1:i-1):(i===f.length-1||i<0?0:i+1);
    e.preventDefault();f[next].focus();
  });
  function fromHash(){ if(location.hash===HASH) open(); else if(isOpen()&&location.hash!==HASH) close(); }
  window.addEventListener("hashchange",fromHash);
  window.addEventListener("popstate",fromHash);
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",fromHash);
  else fromHash();
})();
'''
html = html.replace(vis_end, vis_end+"\n"+JS, 1)

old_url = "https://SENSORLENS_URL/"
# Public URL of your instance (canonical, og:url, JSON-LD): set SITE_URL.
# Default: the "id" of site/manifest.webmanifest.
import json as _json
new_url = os.environ.get("SITE_URL") or _json.load(open(Path(__file__).resolve().parents[2] / "site" / "manifest.webmanifest", encoding="utf-8"))["id"]
n = html.count(old_url)
print("STEP urls", n)
assert n >= 8, n
html = html.replace(old_url, new_url)
assert "SENSORLENS_URL" not in html
head = html[html.find("<head>"):html.find("</head>")]
import ipaddress, re
assert not [ip for ip in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", head)
            if (lambda a: a.is_private or a.is_loopback)(ipaddress.ip_address(ip))], "private address in <head>"
assert html.count("<h1")==1
CSP = "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'"
assert CSP in html
assert 'href="privacy-cookie.html"' in html
assert "backdrop-filter" not in CSS
assert 'application/ld+json' in html
assert new_url in html

DST.write_text(html)
sha = hashlib.sha256(DST.read_bytes()).hexdigest()
print("WROTE", DST, DST.stat().st_size, sha)
print("v9f still", hashlib.sha256(SRC.read_bytes()).hexdigest())
print("v9e still", hashlib.sha256((ROOT/"index.v9e.html").read_bytes()).hexdigest())
print("OK")

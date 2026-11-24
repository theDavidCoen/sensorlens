#!/usr/bin/env python3
"""v9l.1 (0.12.0) = v9l (first 0.12.0 cut, a6f967a8...) + review changes:
1) depth-of-field scene: new subject that cannot be identified (a person seen from behind, CC BY-SA 4.0,
   docs/credits/commons/scene.json) instead of the portrait, new file hero/dof-scene-person.webp;
2) zoom ring only with a zoom lens: with a prime or no lens there is no ring and no 1x to 3x simulation;
3) scene blur: when it exceeds 40 px, both scenes are reduced by the same factor (ratio unchanged); the background
   is wider than its frame (no transparent edges) and is no longer scaled by a blur-dependent factor;
4) subject distance up to 12 m (always in front of the background, at about 15 m).
Engine unchanged (same check as src/v9l/build_v9l.py). The page text stays in Italian.

Input:  $SENSORLENS_BUILD_DIR/index.v9l.html (sha256 a6f967a8..., output of src/v9l/build_v9l.py),
        docs/credits/commons/scene.json, site/hero/dof-scene-person.webp (its size goes into the markup).
Output: $SENSORLENS_BUILD_DIR/index.v9l1.html (== site/index.html)."""
import hashlib, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9l.html"); DST = os.path.join(ROOT, "index.v9l1.html")
SCENE = os.path.join(REPO, "docs", "credits", "commons", "scene.json")
SUBJ = os.path.join(REPO, "site", "hero", "dof-scene-person.webp")
src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == "a6f967a860dfa6b2779fbb181e8460f3167b7306bccef8ee426fa1247dd493e8", "unexpected v9l input"
def engine(h):
    i = h.index('\nconst FF=Math.hypot(36,24);'); a = h.rindex("<script>", 0, i); b = h.index("\n},{timeout:1500});", i)
    return h[a:b]
E0 = engine(src); out = src
def rep(a, b, n=1):
    global out
    c = out.count(a); assert c == n, (c, a[:140]); out = out.replace(a, b)

# ---------- CSS ----------
rep('''.dsph .dsbg{inset:0;width:100%;height:100%;object-fit:cover;transform-origin:50% 50%;will-change:filter}''',
    '''.dsph .dsbg{top:-44px;left:-44px;width:calc(100% + 88px);height:calc(100% + 88px);object-fit:cover;will-change:filter}''')
rep('''.zr-wrap{margin-top:10px}''', '''.zr-wrap{margin-top:10px}
.zr-wrap[hidden]{display:none!important}''')

# ---------- HTML ----------
rep('''<div class="zr-wrap" id="zWrap">''', '''<div class="zr-wrap" id="zWrap" hidden>''')
rep('''aria-label="Ghiera dello zoom: avvicina o allontana la foto"''', '''aria-label="Ghiera dello zoom: cambia la focale dello zoom"''')
from PIL import Image
sw_, sh_ = Image.open(SUBJ).size
rep('''<img class="dssub" src="hero/dof-scene-subject.webp" alt="" width="640" height="424" decoding="async">''',
    f'''<img class="dssub" src="hero/dof-scene-person.webp" alt="" width="{sw_}" height="{sh_}" decoding="async">''', 2)
rep('''Simulazione illustrativa su foto reali: un ritratto scontornato (piano di messa a fuoco, sempre nitido) davanti a un viale''',
    '''Simulazione illustrativa su foto reali: una persona di spalle, scontornata (piano di messa a fuoco, sempre nitida), davanti a un viale''')
rep('''così si vede anche su uno schermo piccolo (il rapporto tra le due scene resta quello calcolato).''',
    '''così si vede anche su uno schermo piccolo (il rapporto tra le due scene resta quello calcolato; se la sfocatura più forte supera 40 pixel, tutte e due vengono ridotte con lo stesso fattore).''')
rep('''Il soggetto non cambia grandezza quando sposti il cursore: cambia solo la sfocatura.''',
    '''Il soggetto non cambia grandezza quando sposti il cursore: cambia solo la sfocatura. Il soggetto si sposta fino a 12 m, sempre davanti allo sfondo.''')
SC = json.load(open(SCENE, encoding="utf-8")); bg, su = SC["scene-bg"], SC["scene-subject"]
assert bg["license"] == "CC0" and su["license"] == "CC BY-SA 4.0" and su["identifiable"] is False and not su["personality_template"]
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
def _a(u, t): return f'<a href="{esc(u)}" target="_blank" rel="noopener noreferrer">{t}</a>'
i = out.index('<p class="dsim-cred" id="dsCred">'); j = out.index("</p>", i) + 4
old = out[i:j]; assert "Brooke Cagle" in old and out.count(old) == 1
new = ('<p class="dsim-cred" id="dsCred">Foto: sfondo ' + _a(bg["page"], "«Promenade des Premiers Ministres, Tree-lined promenade, Quebec City 01»")
       + " di " + _a("https://commons.wikimedia.org/wiki/User:Wilfredor", "Wilfredor") + ", " + _a("https://creativecommons.org/publicdomain/zero/1.0/", "CC0")
       + "; persona di spalle " + _a(su["page"], "«Blond woman from behind»") + " di " + _a("https://commons.wikimedia.org/wiki/User:Alex_Neman", "Alex Neman")
       + ", licenza " + _a("https://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA 4.0")
       + ". Via Wikimedia Commons; ridimensionate; la persona è ritagliata, con bordi ripuliti e luce adattata al viale, e questa versione modificata è condivisa con la stessa licenza CC BY-SA 4.0.</p>")
rep(old, new)

# ---------- v9l script ----------
rep('''   2. ghiera dello zoom sotto «Quanto campo vedi»: la foto si avvicina, i riquadri dei sensori restano fermi;''',
    '''   2. ghiera dello zoom sotto «Quanto campo vedi»: la foto si avvicina, i riquadri dei sensori restano fermi
      (v9l.1: solo con un obiettivo zoom; con un fisso o senza obiettivo la ghiera non c'è);''')
rep('''  if(l&&l.f1!==l.f2)return{mode:"lens",key:"l|"+l.u,min:l.f1,max:l.f2,v:S.zf||l.f1,L};
  const key="s|"+(l?l.u:"")+"|"+(L>0?L:"");
  return{mode:"sim",key,min:1,max:3,v:zm.key===key?zm.v:1,L};''',
    '''  if(l&&l.f1!==l.f2)return{mode:"lens",key:"l|"+l.u,min:l.f1,max:l.f2,v:S.zf||l.f1,L};
  /* v9l.1: con un obiettivo fisso, o senza obiettivo, niente ghiera e niente simulazione */
  return{mode:"none",key:"none",min:1,max:3,v:1,L};''')
rep('''  else{const L=zm.L;[1,1.25,1.5,1.75,2,2.5,3].forEach(m=>out.push({v:m,t:L>0?nf(L*m,0):"×"+nf(m,2)}))}
''', '')
rep('''  const s=Math.min(ZMAX,zm.mode==="lens"?zm.v/zm.min:zm.v);''', '''  const s=zm.mode==="lens"?Math.min(ZMAX,zm.v/zm.min):1;''')
i = out.index('''  else if(L>0){t=`${nf(L*zm.v,0)} mm'''); j = out.index('''Scegli un obiettivo per vedere i millimetri."}''', i) + len('''Scegli un obiettivo per vedere i millimetri."}''')
rep(out[i:j], '''  else{t="";vt="";h=""}''')
rep('''  const s=zm.mode==="lens"?zm.v/zm.min:zm.v;if(s>ZMAX+.01)h+=''', '''  const s=zm.mode==="lens"?zm.v/zm.min:1;if(s>ZMAX+.01)h+=''')
rep('''function zSync(){
  if(!ZR)return;const m=zModel();''', '''function zSync(){
  if(!ZR)return;const m=zModel();
  {const w=$("zWrap");if(w)w.hidden=m.mode!=="lens"}''')
rep('''const dsR=$("dsR"),SMAX=20000;''', '''const dsR=$("dsR"),SMAX=12000;   /* v9l.1: fino a 12 m, sempre davanti allo sfondo (DBG, circa 15 m) */''')
rep('''const DBG=15000,GAIN=3;''', '''const DBG=15000,GAIN=3,SDMAX=40;''')
rep('''  const sd=Math.min(40,GAIN*px/2.6);
  const bg=el.querySelector(".dsbg");
  if(bg){bg.style.filter=sd>.05?`blur(${sd.toFixed(2)}px)`:"none";bg.style.transform=`scale(${(1+Math.min(.25,3*sd/w)).toFixed(4)})`}
  el.dataset.blur=sd.toFixed(3);el.dataset.coc=b.toFixed(4);
  return{near,far,b,sd};
}''', '''  const sd=GAIN*px/2.6;
  el.dataset.coc=b.toFixed(4);
  return{near,far,b,sd};
}
/* v9l.1: la sfocatura viene applicata alle due scene insieme; se la più forte supera SDMAX pixel, tutte e due vengono
   ridotte con lo stesso fattore, così il rapporto tra full frame e il tuo sensore resta quello calcolato. Lo sfondo è
   più largo del riquadro di 44 px per lato (CSS), quindi non serve ingrandirlo per nascondere i bordi sfocati. */
function dsBlur(els,rs){
  const k=Math.min(1,SDMAX/Math.max(1e-9,...rs.map(r=>r.sd)));
  els.forEach((el,i)=>{if(!el)return;const sd=rs[i].sd*k,bg=el.querySelector(".dsbg");
    if(bg){bg.style.filter=sd>.05?`blur(${sd.toFixed(2)}px)`:"none";bg.style.transform=""}
    el.dataset.blur=sd.toFixed(3);el.dataset.k=k.toFixed(4)});
  return k;
}''')
rep('''  const a=dsPhoto($("dsA"),L*c,A,dF,DS.s),b=dsPhoto($("dsB"),L,A,dS,DS.s);''',
    '''  const a=dsPhoto($("dsA"),L*c,A,dF,DS.s),b=dsPhoto($("dsB"),L,A,dS,DS.s);
  dsBlur([$("dsA"),$("dsB")],[a,b]);''')
rep('''dof:()=>Object.assign({},DS),dsPhoto,''', '''dof:()=>Object.assign({},DS),dsPhoto,dsBlur,SMAX,DBG,SDMAX,''')

# ---------- checks ----------
assert engine(out) == E0, "engine changed"
cut = re.sub(r"base64,[A-Za-z0-9+/=]+", "", out)
assert not re.search(r"lenstip|opticallimits|v9k|unsplash|Brooke Cagle|denim", cut, re.I)
assert '"sim"' not in out and "dof-scene-subject" not in out
open(DST, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))

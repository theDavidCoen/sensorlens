<script>
/* ================= v9l.2 (0.13.0): finestra di ingrandimento =================
   Una sola finestra (dialog modale, circa 94% x 90% dello schermo) per:
   1. la foto di esempio di «Quanto campo vedi», con i riquadri dei sensori calcolati come nella card
      (stesso rapporto riquadro / foto, stessa ghiera dello zoom) e la foto che si sposta sotto i riquadri;
   2. le foto reali a confronto di «Apertura equivalente» (coppia e cubetti);
   3. la simulazione della zona nitida, con la stessa sfocatura della card e il cursore della distanza.
   Ingrandimento da 1x a 6x, trascinamento (anche con due dita), frecce della tastiera, «Centra». Nei confronti
   ingrandimento e posizione sono gli stessi in tutte le foto. Versioni grandi delle foto (stessa licenza, file nuovi
   in hero/) caricate solo all'apertura. Il motore di calcolo non viene toccato: si leggono solo i valori già mostrati. */
(function(){
"use strict";
/* ---------------- 0. scheda dell'obiettivo scelto: niente cursore della focale ----------------
   Con uno zoom la scheda mostra l'escursione (es. 10–24 mm f/4 ≈ 15–37 mm f/6,1) e la focale usata nel calcolo;
   la focale si cambia con la ghiera dello zoom di «Quanto campo vedi» (e con il cursore della card del risultato,
   che la ghiera già muove). Si avvolgono buildLensCard e lensInfo come fanno v9c, v9d e v9l: il motore non cambia. */
if(typeof buildLensCard==="function"&&typeof lensInfo==="function"){
  const _blc=buildLensCard;
  buildLensCard=function(){
    const r=_blc.apply(this,arguments);
    const z=document.querySelector("#lsel .zoom");if(z)z.remove();
    const l=S.lens,hz=$("hzr");
    if(l&&hz&&l.f1!==l.f2)hz.oninput=e=>{S.zf=+e.target.value;fillFromLens();put(KL,JSON.stringify({u:l.u,z:S.zf}));invalidate()};
    return r;
  };
  const _li=lensInfo;
  lensInfo=function(){
    const r=_li.apply(this,arguments);
    const l=S.lens;if(!l||l.f1===l.f2)return r;
    const f=FI[l.fmt]||FI.ff,c=lc(),zf=S.zf,a=apAt(l,zf),vr=l.a1!==l.a2;
    setT($("hzv"),`${nf(zf,0)} mm · f/${nf(a,1)}${vr?" ≈":""}`);
    const fr=`${nf(l.f1,0)}–${nf(l.f2,0)} mm`,ar=vr?`f/${nf(l.a1,1)}–${nf(l.a2,1)}`:`f/${nf(l.a1,1)}`;
    const er=`${nf(l.f1*c,0)}–${nf(l.f2*c,0)} mm`,ea=vr?`${fe(l.a1*c)}–${NF1.format(+(l.a2*c).toFixed(1))}`:fe(l.a1*c);
    const now=`<span class="zfoc">Nel calcolo: <b>${nf(zf,zf%1?1:0)} mm f/${nf(a,1)}</b>${l.fmt==="ff"?"":` (≈ ${nf(zf*c,0)} mm ${fe(a*c)} equivalente)`}; la focale si cambia con la ghiera dello zoom in «Quanto campo vedi».</span>`;
    setH($("eql"),(l.fmt==="ff"?`Obiettivo full frame: <b>${fr} ${ar}</b>, su full frame l'equivalente è uguale.`:
      `Obiettivo ${fr} ${ar} su ${esc(f.n)} ≈ <b>${er} ${ea}</b> equivalente full frame.`)+" "+now+
      (vr?` <span class="approx">Apertura a ${nf(zf,0)} mm stimata tra f/${nf(l.a1,1)} e f/${nf(l.a2,1)} (approssimata).</span>`:""));
    return r;
  };
}
const D=$("zMod");if(!D)return;
const BD=$("zModBd"),H2=$("zModH"),LV=$("zModLv"),ZMAX=6;
const BIG=s=>String(s||"").replace(/\.webp$/,"-1920.webp");
let V=null,ret=null,raf=0;
const lockOn=on=>document.documentElement.classList.toggle("zm-lock",on);
const noIds=n=>{const c=n.cloneNode(true);c.removeAttribute&&c.removeAttribute("id");c.querySelectorAll("[id]").forEach(x=>x.removeAttribute("id"));return c};
const ICON='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3H3v6M15 3h6v6M9 21H3v-6M21 15v6h-6"/><path d="M3 3l7 7M21 3l-7 7M3 21l7-7M21 21l-7-7"/></svg>';
/* immagine piccola subito, quella grande appena è pronta (se manca resta la piccola) */
function hiRes(img,small,large){
  img.src=small;img.dataset.hi="0";
  if(!large||large===small)return;
  const t=new Image();t.decoding="async";
  t.onload=()=>{if(img.isConnected&&img.dataset.want===large){img.src=large;img.dataset.hi="1"}};
  img.dataset.want=large;t.src=large;
}
function pane(iw,ih,cap,label,me){
  const f=document.createElement("figure");f.className="zm-f"+(me?" me":"");
  const v=document.createElement("div");v.className="zm-v";v.tabIndex=0;v.setAttribute("role","group");
  v.setAttribute("aria-roledescription","foto ingrandibile");
  v.setAttribute("aria-label",label+". Trascina o usa le frecce per spostarti, + e − per ingrandire.");
  const l=document.createElement("div");l.className="zm-l";v.appendChild(l);f.appendChild(v);
  if(cap){const c=document.createElement("figcaption");if(typeof cap==="string")c.innerHTML=cap;else c.appendChild(cap);f.appendChild(c)}
  return{f,v,l,iw,ih,W:0,H:0,Dw:0,Dh:0};
}
/* ---------------- geometria comune ---------------- */
function lay(){
  raf=0;if(!V||!D.open)return;
  const e=V.e||1;let lu=0,lv=0;
  if(V.kind!=="hero"){
    /* confronti: riquadri alti quanto la foto (niente bande vuote), affiancati su schermo largo, in colonna su telefono */
    const g=BD.querySelector(".zm-g"),mob=matchMedia("(max-width:700px)").matches,n=V.panes.length,cols=mob?1:n,rows=mob?n:1,gap=mob?8:12;
    const cw=(g.clientWidth-gap*(cols-1))/cols,rh=(g.clientHeight-gap*(rows-1))/rows;
    for(const p of V.panes){const c=p.f.querySelector("figcaption"),ch=c?c.offsetHeight+(mob?3:6):0;
      p.v.style.flex="none";p.v.style.height=Math.max(80,Math.min(rh-ch,cw*p.ih/p.iw)).toFixed(1)+"px"}
  }
  for(const p of V.panes){
    p.W=p.v.clientWidth;p.H=p.v.clientHeight;
    const k=Math.min(p.W/p.iw,p.H/p.ih);p.bw=p.iw*k;p.bh=p.ih*k;     /* foto intera visibile a 1x */
    p.Dw=p.bw*V.z*e;p.Dh=p.bh*V.z*e;
    lu=Math.max(lu,p.Dw>p.W?p.W/(2*p.Dw):.5);lv=Math.max(lv,p.Dh>p.H?p.H/(2*p.Dh):.5);
  }
  V.u=lu>=.5?.5:Math.min(1-lu,Math.max(lu,V.u));V.v=lv>=.5?.5:Math.min(1-lv,Math.max(lv,V.v));
  for(const p of V.panes){
    p.l.style.width=p.Dw.toFixed(2)+"px";p.l.style.height=p.Dh.toFixed(2)+"px";
    p.l.style.transform=`translate3d(${(p.W/2-V.u*p.Dw).toFixed(2)}px,${(p.H/2-V.v*p.Dh).toFixed(2)}px,0)`;
    if(V.onLay)V.onLay(p);
  }
  LV.textContent=nf(V.z,V.z<10?(Math.abs(V.z-Math.round(V.z))<.05?0:1):0)+"×";
  $("zModOut").disabled=V.z<=1.001;$("zModIn").disabled=V.z>=ZMAX-.001;
  D.dataset.z=V.z.toFixed(3);D.dataset.u=V.u.toFixed(4);D.dataset.v=V.v.toFixed(4);
}
const sched=()=>{if(!raf)raf=requestAnimationFrame(lay)};
function zoomAt(nz,p,px,py){
  if(!V)return;nz=Math.max(1,Math.min(ZMAX,nz));p=p||V.panes[0];
  if(px==null){px=p.W/2;py=p.H/2}
  if(p.Dw>0){const pu=V.u+(px-p.W/2)/p.Dw,pv=V.v+(py-p.H/2)/p.Dh,r=nz/V.z;
    V.u=pu-(px-p.W/2)/(p.Dw*r);V.v=pv-(py-p.H/2)/(p.Dh*r)}
  V.z=nz;lay();
}
function pan(dx,dy){const p=V.panes[0];if(!p||!p.Dw)return;V.u+=dx/p.Dw;V.v+=dy/p.Dh;lay()}
function center(){if(!V)return;V.z=V.z0;V.u=.5;V.v=.5;lay()}
function bindPane(p){
  const pts=new Map();let g=null;
  const rel=e=>{const r=p.v.getBoundingClientRect();return[e.clientX-r.left,e.clientY-r.top]};
  const start=()=>{const a=[...pts.values()];
    if(a.length>=2){const d=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y)||1;g={pinch:1,d,z:V.z}}
    else if(a.length===1)g={x:a[0].x,y:a[0].y,u:V.u,v:V.v};else g=null};
  p.v.addEventListener("pointerdown",e=>{if(e.button!=null&&e.button>0)return;try{p.v.setPointerCapture(e.pointerId)}catch(_){}
    pts.set(e.pointerId,{x:e.clientX,y:e.clientY});p.v.classList.add("drag");start()});
  p.v.addEventListener("pointermove",e=>{if(!pts.has(e.pointerId)||!g)return;pts.set(e.pointerId,{x:e.clientX,y:e.clientY});
    const a=[...pts.values()];
    if(g.pinch&&a.length>=2){const d=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y)||1,r=p.v.getBoundingClientRect();
      zoomAt(g.z*d/g.d,p,(a[0].x+a[1].x)/2-r.left,(a[0].y+a[1].y)/2-r.top);return}
    if(!g.pinch&&p.Dw){V.u=g.u-(e.clientX-g.x)/p.Dw;V.v=g.v-(e.clientY-g.y)/p.Dh;sched()}});
  const end=e=>{if(!pts.delete(e.pointerId))return;if(!pts.size)p.v.classList.remove("drag");start()};
  p.v.addEventListener("pointerup",end);p.v.addEventListener("pointercancel",end);
  p.v.addEventListener("wheel",e=>{e.preventDefault();const[x,y]=rel(e);zoomAt(V.z*Math.exp(-e.deltaY*(e.deltaMode?0.05:0.0015)),p,x,y)},{passive:false});
  p.v.addEventListener("dblclick",e=>{const[x,y]=rel(e);zoomAt(V.z>V.z0*1.2?V.z0:Math.min(ZMAX,Math.max(2.5,V.z*2)),p,x,y)});
}
/* ---------------- apertura e chiusura ---------------- */
function open(view,from){
  ret=from||document.activeElement;V=view;
  H2.textContent=view.title;
  BD.innerHTML="";
  const g=document.createElement("div");g.className="zm-g";g.style.setProperty("--n",String(view.panes.length));
  view.panes.forEach(p=>{g.appendChild(p.f);bindPane(p)});
  BD.appendChild(g);if(view.foot)BD.appendChild(view.foot);
  D.dataset.kind=view.kind;
  if(!D.open){try{D.showModal()}catch(e){D.setAttribute("open","")}}
  lockOn(true);
  V.z=1;V.u=.5;V.v=.5;lay();
  V.z0=view.z0?view.z0():1;V.z=V.z0;lay();
  requestAnimationFrame(()=>{lay();const f=view.panes[0]&&view.panes[0].v;if(f)f.focus({preventScroll:true})});
}
function close(){
  if(!D.open&&!V)return;
  try{D.close()}catch(e){D.removeAttribute("open")}
  lockOn(false);V=null;BD.innerHTML="";
  if(ret&&ret.isConnected&&ret.focus)ret.focus({preventScroll:true});ret=null;
}
D.addEventListener("cancel",e=>{e.preventDefault();close()});
D.addEventListener("close",()=>{if(V)close()});
D.addEventListener("click",e=>{if(e.target===D||e.target.closest("[data-zclose]"))close()});
$("zModIn").addEventListener("click",()=>zoomAt(V.z*1.5));
$("zModOut").addEventListener("click",()=>zoomAt(V.z/1.5));
$("zModC").addEventListener("click",center);
D.addEventListener("keydown",e=>{
  if(!V)return;const t=e.target,k=e.key;
  if(k==="Escape"){e.preventDefault();close();return}
  if(k==="Tab"){const f=[...D.querySelectorAll('button:not([disabled]),[href],input,[tabindex="0"]')].filter(x=>x.offsetParent!==null||x===document.activeElement);
    if(!f.length)return;const i=f.indexOf(document.activeElement);
    if(e.shiftKey&&(i<=0)){e.preventDefault();f[f.length-1].focus()}else if(!e.shiftKey&&(i===f.length-1||i<0)){e.preventDefault();f[0].focus()}return}
  if(t&&(t.tagName==="INPUT"||t.tagName==="SELECT"))return;
  const p=V.panes[0],st=(e.shiftKey?.3:.1);
  if(k==="ArrowLeft"){e.preventDefault();pan(-p.W*st,0)}
  else if(k==="ArrowRight"){e.preventDefault();pan(p.W*st,0)}
  else if(k==="ArrowUp"){e.preventDefault();pan(0,-p.H*st)}
  else if(k==="ArrowDown"){e.preventDefault();pan(0,p.H*st)}
  else if(k==="+"||k==="="){e.preventDefault();zoomAt(V.z*1.25)}
  else if(k==="-"||k==="_"){e.preventDefault();zoomAt(V.z/1.25)}
  else if(k==="0"||k==="Home"){e.preventDefault();center()}
});
addEventListener("resize",()=>{if(V)sched()});
if(window.ResizeObserver)new ResizeObserver(()=>{if(V)sched()}).observe(BD);
function foot(parts){const d=document.createElement("div");d.className="zmod-ft";parts.filter(Boolean).forEach(x=>d.appendChild(x));return d}
function para(cls,html){const p=document.createElement("p");p.className=cls;p.innerHTML=html;return p}
/* crediti: sempre presenti; su telefono dentro un riquadro apribile, per lasciare spazio alle foto */
function cred(html){const d=document.createElement("details");d.className="zmod-crd";d.open=!matchMedia("(max-width:700px)").matches;
  const s=document.createElement("summary");s.textContent="Crediti e licenze delle foto";d.append(s,para("zmod-cr",html));return d}
const HINT="Trascina la foto (o usa le frecce) per spostarti; rotellina, due dita o + e − per ingrandire; «Centra» per tornare all'inizio.";

/* ---------------- 1. foto di esempio di «Quanto campo vedi» ---------------- */
function ringScale(){const im=document.querySelector("#hfTrack .hf-slide img");const m=im&&/scale\(([\d.]+)\)/.exec(im.style.transform||"");return m?+m[1]:1}
function heroFrames(){
  /* riquadri della card: larghezza e altezza in frazione della foto di base (object-fit: cover, 16:10) */
  const car=$("hfCar"),W=car?car.clientWidth:0,H=car?car.clientHeight:0,bw=Math.max(W,H*1.6),bh=bw/1.6;
  const one=el=>{if(!el||!bw)return null;const cs=getComputedStyle(el);if(cs.display==="none"||cs.visibility==="hidden")return null;
    return{w:el.offsetWidth/bw,h:el.offsetHeight/bh}};
  return{ff:one($("hfFF")),sel:one($("hfSel")),lab:($("hfSelLab")||{}).textContent||""};
}
function openHero(from){
  const G=window.visGENRES||[];if(!G.length)return;
  let i=(window.visCar&&visCar.i)||0;if(typeof visCar!=="undefined")i=visCar.i||0;
  const p=pane(16,10,null,"Foto di esempio con i riquadri dei sensori",false);
  const img=document.createElement("img");img.alt="";img.draggable=false;p.l.appendChild(img);
  const ff=document.createElement("div");ff.className="hf-ff zm-ff";ff.innerHTML='<span class="hf-tag muted">FF</span>';
  const se=document.createElement("div");se.className="hf-sel zm-sel";se.innerHTML='<span class="hf-tag"></span>';
  p.v.appendChild(ff);p.v.appendChild(se);
  const gen=document.createElement("span");gen.className="zmod-gen";
  const prev=document.createElement("button"),next=document.createElement("button");
  prev.type=next.type="button";prev.className=next.className="zmod-b";prev.textContent="‹ Precedente";next.textContent="Successiva ›";
  prev.setAttribute("aria-label","Foto precedente");next.setAttribute("aria-label","Foto successiva");
  const nav=document.createElement("div");nav.className="zmod-nav";nav.append(gen,prev,next);
  const cap=para("zmod-cap",""),crd=cred(""),cr=crd.querySelector(".zmod-cr"),hint=para("zmod-hint",HINT);
  let fr=heroFrames();
  const show=k=>{
    const n=G.length;i=((k%n)+n)%n;const g=G[i];
    hiRes(img,g.src,"hero/hf-"+g.id+"-2400.webp");img.alt=g.label;
    gen.textContent=`${g.label} · foto ${i+1} di ${n}`;
    p.v.setAttribute("aria-label",`Foto di esempio ${g.label} con i riquadri dei sensori. Trascina o usa le frecce per spostarti, + e − per ingrandire.`);
    cap.textContent=($("hfCap")||{}).textContent||"";cap.hidden=!cap.textContent;
    cr.innerHTML=`${esc(g.credit||[g.author,g.license,g.source].filter(Boolean).join(" · "))}${g.page?` · <a href="${esc(g.page)}" target="_blank" rel="noopener noreferrer">pagina della foto</a>`:""}`;
  };
  prev.onclick=()=>{if(typeof visCarGo==="function")visCarGo(i-1,true);show(i-1);center()};
  next.onclick=()=>{if(typeof visCarGo==="function")visCarGo(i+1,true);show(i+1);center()};
  show(i);
  open({kind:"hero",title:"Quanto campo vedi · foto ingrandita",panes:[p],e:ringScale(),foot:foot([nav,cap,crd,hint]),
    onLay(q){
      const sz=(el,f)=>{if(!f){el.style.display="none";return null}el.style.display="";const w=f.w*q.bw*V.z,h=f.h*q.bh*V.z;
        el.style.width=w.toFixed(1)+"px";el.style.height=h.toFixed(1)+"px";el.style.aspectRatio="auto";return{w,h}};
      sz(ff,fr.ff);const s=sz(se,fr.sel);se.firstChild.textContent=fr.lab;q.sel=s;
    },
    z0(){ /* a metà strada (media geometrica) tra «si vede tutto il riquadro FF» e «il riquadro del tuo sensore riempie
             il 90% della finestra»: tutti e due i riquadri restano leggibili e la foto si può già spostare (da 1x a 2x) */
      const q=p;if(!q.bw)return 1;const ref=fr.ff||fr.sel;if(!ref)return 1;
      const fit=f=>Math.min(q.W/(f.w*q.bw),q.H/(f.h*q.bh));
      const a=fit(ref)*.98,b=fr.sel?fit(fr.sel)*.9:a;
      return Math.max(1,Math.min(2,Math.sqrt(Math.max(a,1e-3)*Math.max(b,1e-3))));
    }},from);
}
/* ---------------- 2. foto reali a confronto ---------------- */
function openPair(from){
  const ps=[["dfF1","dfP1"],["dfF2","dfP2"]].map(([fi,ii],k)=>{
    const fig=$(fi),im=$(ii);if(!fig||!im||!im.getAttribute("src"))return null;
    const cap=noIds(fig.querySelector("figcaption"));const c=document.createElement("div");c.append(...cap.childNodes);
    const p=pane(3,2,c,(fig.querySelector("figcaption b")||{}).textContent||"Foto reale",k===1);
    const img=document.createElement("img");img.alt=im.alt||"";img.draggable=false;p.l.appendChild(img);
    hiRes(img,im.getAttribute("src"),BIG(im.getAttribute("src")));return p}).filter(Boolean);
  if(!ps.length)return;
  const cr=$("dfCred");
  open({kind:"pair",title:"Apertura equivalente · foto reali a confronto",panes:ps,
    foot:foot([cr&&!cr.hidden?cred(cr.innerHTML):null,para("zmod-hint",HINT)])},from);
}
function openBlocks(from){
  const ser=document.querySelector("#dof .dph-ser");if(!ser)return;
  const ps=[...ser.querySelectorAll(".dph-row figure")].map(fig=>{
    const im=fig.querySelector("img"),t=(fig.querySelector("figcaption")||{}).textContent||"";
    const p=pane(3,2,`<b>${esc(t)}</b>`,im.alt||t,false);
    const img=document.createElement("img");img.alt=im.alt||"";img.draggable=false;p.l.appendChild(img);
    hiRes(img,im.getAttribute("src"),BIG(im.getAttribute("src")));return p});
  const cr=ser.querySelector(".dph-cred");
  open({kind:"blocks",title:"Un altro esempio reale · stessi cubetti, cambia solo il diaframma",panes:ps,
    foot:foot([cr?cred(cr.innerHTML):null,para("zmod-hint",HINT)])},from);
}
/* ---------------- 3. zona nitida a parità di inquadratura ---------------- */
function openScene(from){
  const A=$("dsA"),B=$("dsB");if(!A||!B)return;
  const mk=(src,capEl,me)=>{
    const c=document.createElement("div");
    const p=pane(3,2,c,"Simulazione della zona nitida",me);
    p.l.innerHTML=`<div class="zm-scene"><img class="zm-bg" alt="" draggable="false"><img class="zm-sub" alt="" draggable="false"></div>`;
    const bg=p.l.querySelector(".zm-bg"),sub=p.l.querySelector(".zm-sub");
    hiRes(bg,"hero/dof-scene-bg.webp","hero/dof-scene-bg-1920.webp");hiRes(sub,"hero/dof-scene-person.webp","hero/dof-scene-person-1120.webp");
    p.src=src;p.capEl=capEl;p.capBox=c;p.bg=bg;return p};
  const pa=mk(A,$("dsAc"),false),pb=mk(B,$("dsBc"),true);
  const ctl=document.createElement("div");ctl.className="dsim-ctl";
  ctl.innerHTML=`<label for="zmR"><span>Distanza del soggetto (sposta il soggetto)</span><b id="zmRv"></b></label><input type="range" id="zmR" min="0" max="1000" step="1">`;
  const ch=document.createElementNS("http://www.w3.org/2000/svg","svg");ch.setAttribute("class","dsim-z");ch.setAttribute("viewBox","0 0 300 58");ch.setAttribute("role","img");
  ch.setAttribute("aria-label",($("dsZ")&&$("dsZ").getAttribute("aria-label"))||"Zona nitida calcolata");
  const r=ctl.querySelector("input"),rv=ctl.querySelector("b"),mr=$("dsR");
  const sync=()=>{
    for(const p of [pa,pb]){const cap=p.capEl?noIds(p.capEl):null;p.capBox.innerHTML="";if(cap)p.capBox.append(...cap.childNodes);
      p.v.setAttribute("aria-label",(p.capBox.textContent||"Simulazione")+". Trascina o usa le frecce per spostarti, + e − per ingrandire.")}
    rv.textContent=($("dsV")||{}).textContent||"";
    if(mr){if(document.activeElement!==r)r.value=mr.value;r.setAttribute("aria-valuetext",mr.getAttribute("aria-valuetext")||rv.textContent)}
    ch.innerHTML=$("dsZ")?$("dsZ").innerHTML:"";
    lay();
  };
  r.addEventListener("input",()=>{if(!mr)return;mr.value=r.value;mr.dispatchEvent(new Event("input",{bubbles:true}));sync()});
  const cr=$("dsCred");
  open({kind:"scene",title:"Zona nitida a parità di inquadratura · ingrandita",panes:[pa,pb],
    foot:foot([ch,ctl,cr?cred(cr.innerHTML):null,para("zmod-hint",HINT+" La sfocatura è quella della card, in proporzione alla foto più grande.")]),
    onLay(p){
      /* stessa sfocatura della card (dopo l'eventuale riduzione comune), in proporzione alla larghezza mostrata */
      const mw=p.src.clientWidth||300,k=p.Dw/mw,sd=(+p.src.dataset.blur||0)*k,m=44*k;
      p.bg.style.filter=sd>.05?`blur(${sd.toFixed(2)}px)`:"none";
      p.bg.style.left=p.bg.style.top=(-m).toFixed(1)+"px";p.bg.style.width=p.bg.style.height=`calc(100% + ${(2*m).toFixed(1)}px)`;
      p.v.dataset.blur=sd.toFixed(3);
    }},from);
  sync();
}
/* ---------------- pulsanti ---------------- */
function addBtn(host,label,fn){
  if(!host||host.querySelector(":scope>.zm-open"))return;
  const b=document.createElement("button");b.type="button";b.className="zm-open";b.setAttribute("aria-label",label);b.title="Ingrandisci e confronta";
  b.setAttribute("aria-haspopup","dialog");b.innerHTML=ICON;b.addEventListener("click",e=>{e.preventDefault();e.stopPropagation();fn(b)});host.appendChild(b);
}
const ex=document.querySelector(".hf-exp");
if(ex){ex.addEventListener("click",e=>{e.preventDefault();e.stopPropagation();openHero(ex)});
  ["pointerdown","pointerup"].forEach(t=>ex.addEventListener(t,e=>e.stopPropagation()))}
addBtn($("dfF1"),"Ingrandisci le due foto reali a confronto",openPair);
addBtn($("dfF2"),"Ingrandisci le due foto reali a confronto",openPair);
document.querySelectorAll("#dof .dph-row figure").forEach(f=>addBtn(f,"Ingrandisci le tre foto dei cubetti a confronto",openBlocks));
document.querySelectorAll("#dsim .dsim-f").forEach(f=>addBtn(f,"Ingrandisci la simulazione della zona nitida a confronto",openScene));
/* clic sulla foto: stessa finestra (il pulsante resta la via da tastiera) */
document.addEventListener("click",e=>{
  const t=e.target;if(!t||!t.closest||D.contains(t))return;
  if(t.closest(".dfr.ph .dph"))openPair(t.closest(".dfr").querySelector(".zm-open"));
  else if(t.closest("#dof .dph-row img"))openBlocks(t.closest("figure").querySelector(".zm-open"));
  else if(t.closest("#dsim .dsph"))openScene(t.closest(".dsim-f").querySelector(".zm-open"));
});
window.v9l2={openHero,openPair,openBlocks,openScene,close,state:()=>V?{kind:V.kind,z:V.z,z0:V.z0,u:V.u,v:V.v,e:V.e||1,
  panes:V.panes.map(p=>({W:p.W,H:p.H,Dw:p.Dw,Dh:p.Dh,bw:p.bw,bh:p.bh}))}:null,zoomAt:(z)=>zoomAt(z),pan};
})();
</script>

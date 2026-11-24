<script>
/* ================= v9l (0.12.0): richieste di RCE Foto =================
   1. dopo la scelta della fotocamera l'elenco obiettivi mostra solo l'attacco nativo (tabella #mountdb, per id RCE;
      fotocamera non in tabella → nessun filtro e una nota); niente adattatori;
   2. ghiera dello zoom sotto «Quanto campo vedi»: la foto si avvicina, i riquadri dei sensori restano fermi;
   3. foto reali con licenza verificata (Wikimedia Commons) nella sezione «Apertura equivalente»;
   4. «Modifica» sulla fotocamera scelta: si cambia fotocamera senza «Ricomincia» (il formato resta non modificabile a mano);
   5. scena interattiva della zona nitida (simulazione illustrativa, cerchio di sfocatura della lente sottile).
   Il motore di calcolo (copia di script_v8.js) non cambia: si avvolgono solo funzioni di interfaccia
   (searchLenses, filtSync, pick, flowSync, dofSync, visClose), come già fanno v9c, v9d e v9j. */
(function(){
"use strict";
const body=document.body;
const MDB=(()=>{try{const t=$("mountdb").textContent;return JSON.parse(t.slice(t.indexOf("{"),t.lastIndexOf("}")+1))}catch(e){return null}})()||{systems:{},cameras:{}};
const PH=/*V9L_PHOTOS*/null;
const cur=()=>(window.visCam&&visCam.get)?visCam.get():null;
const locked=()=>!!(window.visCam&&visCam.locked&&visCam.locked());

/* ---------------- 1. filtro per attacco nativo ---------------- */
function camMount(){
  const c=cur();if(!c)return null;
  const sid=MDB.cameras[c.id],s=sid&&MDB.systems[sid];
  return s?{cam:c,sid,label:s.l,mounts:s.m,note:s.n||""}:{cam:c,sid:null};
}
const _sl=searchLenses;
searchLenses=function(q,brand,mount,fmtBoost,max){
  const cm=camMount();
  if(!cm||!cm.sid)return _sl(q,brand,mount,fmtBoost,max);
  if(mount&&!cm.mounts.includes(mount))return{total:0,top:[]};
  const r=_sl(q,brand,mount,fmtBoost,1e9),top=r.top.filter(l=>cm.mounts.includes(l.m));
  return{total:top.length,top:top.slice(0,max)};
};
const _fy=filtSync;
filtSync=function(){
  const cm=camMount(),fm=$("fm");
  if(cm&&cm.sid&&fm&&fm.value&&!cm.mounts.includes(fm.value))fm.value="";
  const r=_fy.apply(this,arguments);mountUi(cm);try{logoSync()}catch(e){}return r;
};
function mountUi(cm){
  if(cm===undefined)cm=camMount();
  const D=DB,fm=$("fm"),fb=$("fb"),n=$("mountN");
  if(fm&&fm.options[0])fm.options[0].textContent=cm&&cm.sid?"Tutti gli attacchi compatibili":"Tutti gli attacchi";
  if(!cm||!cm.sid){
    if(fm)for(const o of fm.options)o.hidden=false;
    if(fb)for(const o of fb.options)o.hidden=false;
    if(n){if(cm){n.hidden=false;n.innerHTML=`Per <b>${esc(cm.cam.n)}</b> l'attacco degli obiettivi non è verificato: l'elenco mostra tutto il catalogo. Controlla la compatibilità prima di scegliere.`}else{n.hidden=true;n.textContent=""}}
    return;
  }
  const tail=`solo attacco nativo, senza adattatori${cm.note?" ("+esc(cm.note)+")":""}`;
  if(!D){if(n){n.hidden=false;n.innerHTML=`<b>${esc(cm.cam.n)}</b>: obiettivi con attacco <b>${esc(cm.label)}</b>, ${tail}.`}return}
  const b=fb.value,m=fm.value,set=cm.mounts,cb={},cmo={};let k=0,tot=0;
  for(const l of D.L){if(!set.includes(l.m))continue;tot++;
    if(!m||l.m===m)cb[l.b]=(cb[l.b]||0)+1;if(!b||l.b===b)cmo[l.m]=(cmo[l.m]||0)+1;if((!b||l.b===b)&&(!m||l.m===m))k++}
  for(const o of fb.options)if(o.value){const c=cb[o.value]||0;o.textContent=`${o.value} (${c})`;o.disabled=!c&&o.value!==b;o.hidden=!c&&o.value!==b}
  for(const o of fm.options)if(o.value){const ok=set.includes(o.value),c=cmo[o.value]||0;o.hidden=!ok;o.disabled=!ok||(!c&&o.value!==m);if(ok)o.textContent=`Attacco ${ML(o.value)} (${c})`}
  if(n){n.hidden=false;n.innerHTML=`<b>${tot}</b> obiettivi compatibili con attacco <b>${esc(cm.label)}</b> (${esc(cm.cam.n)}): ${tail}.`+
    (tot?"":` Nel catalogo RCE Foto non ci sono obiettivi per questo attacco: puoi scrivere la focale in «Focale in mm».`)}
  const cn=$("catN");
  if(cn)cn.textContent=`${(b||m)?k:tot} obiettivi${b?" "+b:""} compatibili con attacco ${m?ML(m):cm.label}, su ${D.L.length} nel catalogo usato RCE Foto (aggiornato ${alD(D.date)}).`;
}
function warnOff(){for(const e of [$("lensWarn"),$("lensWarnC")])if(e)e.hidden=true}
function lensCheck(){
  const l=S.lens,cm=camMount(),w=$("lensWarn");
  if(!l||!cm||!cm.sid||cm.mounts.includes(l.m))return false;
  dropLens(false);
  FL.done[0]=false;FL.ready=false;saveFlow();
  const t=`«${l.n}» ha attacco ${ML(l.m)} e non si monta su ${cm.cam.n} senza adattatore: l'obiettivo è stato tolto. Scegline uno tra quelli compatibili.`;
  for(const e of [w,$("lensWarnC")])if(e){e.hidden=false;e.textContent=t}
  invalidate();
  return true;
}
const _pk=pick;pick=function(l,z,restore){
  const r=_pk.apply(this,arguments);
  if(!lensCheck())warnOff()
  else renderFlow(false);
  return r;
};
/* scorciatoie per marca (loghi sotto il risultato): con una fotocamera, solo le marche con obiettivi per il suo attacco */
function logoSync(){
  const box=$("qLogos");if(!box)return;const cm=camMount(),D=DB;
  box.querySelectorAll(".qlogo").forEach(b=>{let hide=false;
    if(cm&&cm.sid&&D&&D.L){const br=b.dataset.brand,fm=b.dataset.fmt;hide=!D.L.some(l=>l.b===br&&l.fmt===fm&&cm.mounts.includes(l.m))}
    b.hidden=hide});
}
{const qb=$("qLogos");if(qb)new MutationObserver(logoSync).observe(qb,{childList:true})}
let lastCam=null;
function refreshLenses(){try{if(DB){filtSync();if(!$("lres").hidden)pSched()}else mountUi()}catch(e){}try{logoSync()}catch(e){}}
/* chiamata dal passo «Fotocamera o formato» (camPick/camDrop) prima di completare il passo */
window.v9lCamPick=function(c){
  lastCam=c?c.id:null;
  if(body.classList.contains("cam-edit"))camEdit(false);
  refreshLenses();
  if(!c||!lensCheck())warnOff();
};

/* ---------------- 4. «Modifica» sulla fotocamera scelta ---------------- */
function camEdit(on){
  on=!!on&&!!cur();
  body.classList.toggle("cam-edit",on);
  const bar=$("camEditBar"),e2=$("ed2");
  if(bar)bar.hidden=!on;
  if(on){
    const c=cur();setT($("camEditCur"),c?c.n:"");
    visOpen(2);if(e2)e2.setAttribute("aria-expanded","true");
    const q=$("cq");q.value="";
    requestAnimationFrame(()=>requestAnimationFrame(()=>{try{q.focus({preventScroll:true})}catch(e){}
      const st=$("st3");if(st){const r=st.getBoundingClientRect();if(r.top<0||r.top>innerHeight*.7)st.scrollIntoView({block:"start",behavior:(typeof reduce!=="undefined"&&reduce.matches)?"auto":"smooth"})}}));
  }else{
    const L=$("cres");if(L&&!L.hidden){L.hidden=true;$("cq").setAttribute("aria-expanded","false");$("cq").removeAttribute("aria-activedescendant")}
  }
}
addEventListener("click",e=>{
  const t=e.target;if(!t||!t.closest)return;
  const b=t.closest("#ed2,#camEditB,#steps [data-edit='2']");
  if(b&&locked()){
    e.preventDefault();e.stopImmediatePropagation();
    if(b.id==="ed2"&&body.classList.contains("cam-edit")&&visPop.i===2){visClose(false);return}
    camEdit(true);return;
  }
  if(t.closest("#camEditX")){e.preventDefault();e.stopImmediatePropagation();visClose(false);const x=$("camEditB")||$("ed2");if(x)try{x.focus({preventScroll:true})}catch(_){};return}
},true);
const _vc=visClose;visClose=function(){const r=_vc.apply(this,arguments);if(body.classList.contains("cam-edit"))camEdit(false);return r};
/* il pulsante «Modifica» nella scheda della fotocamera: la scheda viene ridisegnata dal passo 1 */
function camCardBtn(){const box=$("csel");if(!box)return;const a=box.querySelector("#camAgain");if(a&&!box.querySelector("#camEditB")){
  const b=document.createElement("button");b.type="button";b.className="cedit";b.id="camEditB";b.textContent="Modifica";
  b.setAttribute("aria-describedby","camLockTxt");b.title="Scegli un'altra fotocamera senza ricominciare";a.parentNode.insertBefore(b,a)}}
new MutationObserver(camCardBtn).observe($("csel"),{childList:true});camCardBtn();

/* ---------------- 2. ghiera dello zoom sulla foto ---------------- */
const ZR=$("zRing"),ZS=$("zStrip"),ZV=$("zV"),ZH=$("zHint"),ZK=230,ZMAX=5;
const NICE=[4,6,8,10,12,14,16,18,20,24,28,35,40,45,50,55,60,70,75,85,90,100,105,120,135,150,180,200,250,300,350,400,500,600,800];
let zm={mode:"none",key:"",min:1,max:3,v:1},zDrag=null,zw=0,zRaf=0;
function zModel(){
  const l=S.lens,L=num($("foc").value);
  if(l&&l.f1!==l.f2)return{mode:"lens",key:"l|"+l.u,min:l.f1,max:l.f2,v:S.zf||l.f1,L};
  const key="s|"+(l?l.u:"")+"|"+(L>0?L:"");
  return{mode:"sim",key,min:1,max:3,v:zm.key===key?zm.v:1,L};
}
const zx=v=>ZK*Math.log(v/zm.min);
function zTicks(){
  const out=[];
  if(zm.mode==="lens"){const a=[zm.min,...NICE.filter(x=>x>zm.min*1.04&&x<zm.max/1.04),zm.max];a.forEach(v=>out.push({v,t:nf(v,0)}));}
  else{const L=zm.L;[1,1.25,1.5,1.75,2,2.5,3].forEach(m=>out.push({v:m,t:L>0?nf(L*m,0):"×"+nf(m,2)}))}
  return out;
}
function zBuild(){
  if(!ZR)return;zw=ZR.clientWidth||300;
  const pad=zw/2+30,W=Math.ceil(zx(zm.max)+2*pad);
  let h="",last=-1e9;
  const tk=zTicks();
  for(const k of tk){const x=pad+zx(k.v);h+=`<span class="t" style="left:${x.toFixed(1)}px"></span>`;if(x-last>=40){h+=`<span class="n" style="left:${x.toFixed(1)}px">${esc(k.t)}</span>`;last=x}}
  for(let i=0;i<tk.length-1;i++){const x=pad+(zx(tk[i].v)+zx(tk[i+1].v))/2;h+=`<span class="t m" style="left:${x.toFixed(1)}px"></span>`}
  ZS.style.width=W+"px";ZS.innerHTML=h;ZS._pad=pad;zPos();
}
function zPos(){if(!ZS._pad&&ZS._pad!==0)return;const x=ZS._pad+zx(zm.v);ZS.style.transform=`translate3d(${(zw/2-x).toFixed(1)}px,0,0)`;ZR.style.setProperty("--zk",(-zx(zm.v)*.6).toFixed(1)+"px")}
function zScale(){
  const s=Math.min(ZMAX,zm.mode==="lens"?zm.v/zm.min:zm.v);
  document.querySelectorAll("#hfTrack .hf-slide img").forEach(im=>{im.style.transform=s>1.001?`scale(${s.toFixed(4)})`:""});
  return s;
}
function zLabel(){
  const f=FI[S.sel],L=zm.L;let t,h,vt;
  if(zm.mode==="lens"){const fv=nf(zm.v,zm.v%1?1:0);t=`${fv} mm · ≈ ${nf(zm.v*f.c,0)} mm equivalenti`;vt=`${fv} millimetri, circa ${nf(zm.v*f.c,0)} equivalenti full frame`;
    h=`Gira la ghiera: cambia la focale dello zoom (${nf(zm.min,0)}–${nf(zm.max,0)} mm), anche nel calcolo. I riquadri dei sensori restano sovrapposti alla foto.`}
  else if(L>0){t=`${nf(L*zm.v,0)} mm · ≈ ${nf(L*zm.v*f.c,0)} mm equivalenti`;vt=`focale simulata ${nf(L*zm.v,0)} millimetri, circa ${nf(L*zm.v*f.c,0)} equivalenti`;
    h=`Simulazione: la foto si avvicina come con una focale più lunga, fino a 3 volte ${mm(L)}. Il calcolo resta a ${mm(L)}; i riquadri dei sensori restano sovrapposti alla foto.`}
  else{t=`Ingrandimento ×${nf(zm.v,2)}`;vt=t;h="Simulazione del cambio di focale: la foto si avvicina, i riquadri dei sensori restano sovrapposti. Scegli un obiettivo per vedere i millimetri."}
  const s=zm.mode==="lens"?zm.v/zm.min:zm.v;if(s>ZMAX+.01)h+=` La foto è ingrandita al massimo ${ZMAX} volte.`;
  setT(ZV,t);setT(ZH,h);
  ZR.setAttribute("aria-valuemin",String(+zm.min.toFixed(2)));ZR.setAttribute("aria-valuemax",String(+zm.max.toFixed(2)));
  ZR.setAttribute("aria-valuenow",String(+zm.v.toFixed(2)));ZR.setAttribute("aria-valuetext",vt);
}
function zSet(v,user){
  v=Math.max(zm.min,Math.min(zm.max,v));
  if(zm.mode==="lens"){const st=zm.max-zm.min>40?1:.5;v=Math.round(v/st)*st;v=Math.max(zm.min,Math.min(zm.max,v))}
  const ch=Math.abs(v-zm.v)>1e-9;zm.v=v;zPos();zScale();zLabel();
  if(user&&ch&&zm.mode==="lens"){const hz=$("hzr");if(hz){hz.value=String(v);hz.dispatchEvent(new Event("input",{bubbles:true}))}}
}
function zSync(){
  if(!ZR)return;const m=zModel();
  if(m.key!==zm.key||m.mode!==zm.mode){zm=m;zBuild();zScale();zLabel();return}
  zm.L=m.L;
  if(zm.mode==="lens"&&!zDrag&&Math.abs((S.zf||zm.min)-zm.v)>1e-9){zm.v=S.zf;zPos();zScale()}
  zLabel();
}
if(ZR){
  ZR.addEventListener("pointerdown",e=>{if(e.button!=null&&e.button!==0)return;zDrag={id:e.pointerId,x:e.clientX,v:zm.v};ZR.classList.add("drag");try{ZR.setPointerCapture(e.pointerId)}catch(_){}});
  ZR.addEventListener("pointermove",e=>{if(!zDrag||e.pointerId!==zDrag.id)return;const v=zDrag.v*Math.exp(-(e.clientX-zDrag.x)/ZK);
    if(!zRaf)zRaf=requestAnimationFrame(()=>{zRaf=0;if(zDrag)zSet(v,true)});zDrag.nv=v});
  const end=e=>{if(!zDrag||(e&&e.pointerId!==zDrag.id))return;const v=zDrag.nv;zDrag=null;ZR.classList.remove("drag");if(v!=null)zSet(v,true)};
  ZR.addEventListener("pointerup",end);ZR.addEventListener("pointercancel",end);ZR.addEventListener("lostpointercapture",end);
  ZR.addEventListener("keydown",e=>{
    const k=e.key,stp=zm.mode==="lens"?(zm.max-zm.min>40?1:.5):.05;let v=null;
    if(k==="ArrowRight"||k==="ArrowUp")v=zm.mode==="lens"?zm.v+stp:zm.v*1.05;
    else if(k==="ArrowLeft"||k==="ArrowDown")v=zm.mode==="lens"?zm.v-stp:zm.v/1.05;
    else if(k==="PageUp")v=zm.v*1.25;else if(k==="PageDown")v=zm.v/1.25;else if(k==="Home")v=zm.min;else if(k==="End")v=zm.max;
    if(v!=null){e.preventDefault();zSet(v,true)}});
  ZR.addEventListener("wheel",e=>{const dx=Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:(document.activeElement===ZR?e.deltaY:0);if(!dx)return;e.preventDefault();zSet(zm.v*Math.exp(dx/(ZK*2)),true)},{passive:false});
  if(window.ResizeObserver)new ResizeObserver(()=>{if(ZR.clientWidth!==zw)zBuild()}).observe(ZR);
}
/* la foto del carosello viene caricata in modo pigro: applica l'ingrandimento anche alle nuove */
{const tr=$("hfTrack");if(tr)new MutationObserver(()=>{if(ZR)zScale()}).observe(tr,{childList:true})}

/* ---------------- 3. foto reali: stessa scena, diaframmi diversi ---------------- */
const SER=PH?PH.m:[];
function nearPh(N){let b=null,bd=1e9;for(const p of SER){const d=Math.abs(Math.log(N/p.f));if(d<bd-1e-9){bd=d;b=p}}return b}
const fN=v=>"f/"+nf(v,v<1?2:1);
function phSet(fig,img,cap,N){
  const p=nearPh(N);if(!p||!img)return null;
  if(img.getAttribute("src")!==p.src){img.alt=`Foto reale della stessa scena a ${fN(p.f)}`;img.onload=()=>fig.classList.add("ph");img.onerror=()=>fig.classList.remove("ph");img.setAttribute("src",p.src);if(img.complete&&img.naturalWidth)fig.classList.add("ph")}
  const same=Math.abs(Math.log(N/p.f))<0.03;
  const lo=N<SER[0].f/1.03,hi=N>SER[SER.length-1].f*1.03;
  setT(cap,`Foto reale a ${fN(p.f)}${same?"":lo?` (la serie parte da ${fN(SER[0].f)})`:hi?` (la serie arriva a ${fN(SER[SER.length-1].f)})`:` (la più vicina a ${fN(N)} nella serie)`}`);
  return p;
}
function phCred(ps){
  const c=$("dfCred");if(!c||!PH)return;
  const u=[...new Set(ps.filter(Boolean))];if(!u.length){c.hidden=true;return}
  const a=u[0];
  c.hidden=false;
  c.innerHTML=`Foto reali: stessa scena, 50 mm su full frame, cambia solo il diaframma. ${u.map(p=>`<a href="${esc(p.page)}" target="_blank" rel="noopener noreferrer">«${esc(p.title)}»</a>`).join(" e ")} di <a href="${esc(a.author_url)}" target="_blank" rel="noopener noreferrer">${esc(a.author)}</a>, licenza <a href="${esc(a.license_url)}" target="_blank" rel="noopener noreferrer">${esc(a.license)}</a>, via Wikimedia Commons; ridimensionate.`;
}

/* ---------------- 5. scena della zona nitida (simulazione) ---------------- */
const DS={L:NaN,A:NaN,f:null,s:1500,auto:true};
const dsR=$("dsR"),SMAX=20000;
const sMin=()=>Math.max(500,Math.ceil(2*(DS.L*(DS.f?DS.f.c:1)||0)/100)*100);
const toS=r=>{const a=sMin();return a*Math.pow(SMAX/a,r/1000)};
const toR=s=>{const a=sMin();return Math.round(1000*Math.log(s/a)/Math.log(SMAX/a))};
const fmtM=mmv=>{const m=mmv/1000;return m<1?Math.round(mmv/10)+" cm":(m<10?nf(m,2):m<20?nf(m,1):nf(m,0))+" m"};
/* scena su foto reali: lo sfondo (a una distanza indicativa DBG) riceve una sfocatura CSS dal cerchio di sfocatura della
   lente sottile; il soggetto è sul piano di messa a fuoco e resta nitido. Il diametro del cerchio, in frazione della
   diagonale del sensore, diventa pixel sulla diagonale della scena mostrata; GAIN lo amplifica in modo uguale per i due
   sensori (a 300 px di larghezza la sfocatura vera sarebbe di 1-2 pixel), così il rapporto tra i due resta quello calcolato. */
const DBG=15000,GAIN=3;
function dsPhoto(el,Lmm,N,diag,s){
  const coc=diag/1500,H=Lmm*Lmm/(N*coc)+Lmm,near=s*(H-Lmm)/(H+s-2*Lmm),far=s<H?s*(H-Lmm)/(H-s):Infinity;
  const b=Lmm*Lmm*Math.abs(DBG-s)/(N*(s-Lmm)*DBG);             /* mm sul sensore */
  const w=el.clientWidth||300,h=el.clientHeight||200,px=b/diag*Math.hypot(w,h);
  const sd=Math.min(40,GAIN*px/2.6);
  const bg=el.querySelector(".dsbg");
  if(bg){bg.style.filter=sd>.05?`blur(${sd.toFixed(2)}px)`:"none";bg.style.transform=`scale(${(1+Math.min(.25,3*sd/w)).toFixed(4)})`}
  el.dataset.blur=sd.toFixed(3);el.dataset.coc=b.toFixed(4);
  return{near,far,b,sd};
}
/* righello delle distanze (scala logaritmica 0,5 – 60 m): zona nitida calcolata, piani della scena, soggetto */
const RX0=34,RX1=292,RL0=Math.log(500),RL1=Math.log(60000);
const rx=d=>RX0+(RX1-RX0)*(Math.log(Math.min(60000,Math.max(500,d)))-RL0)/(RL1-RL0);
function dsRuler(svg,a,b,s,ffSame){
  if(!svg)return;
  const bar=(r,y,cls)=>{const x1=rx(r.near),x2=isFinite(r.far)?rx(r.far):RX1;return `<rect class="${cls}" x="${x1.toFixed(1)}" y="${y}" width="${Math.max(3,x2-x1).toFixed(1)}" height="9" rx="2.5"/>${isFinite(r.far)?"":`<path class="${cls}" d="M${RX1} ${y-1}l5 5.5-5 5.5z"/>`}`};
  let t="";for(const [d,l] of [[500,"0,5"],[1000,"1"],[2000,"2"],[3000,"3"],[5000,"5"],[10000,"10"],[20000,"20"],[60000,"60 m"]])
    t+=`<line class="tk" x1="${rx(d).toFixed(1)}" x2="${rx(d).toFixed(1)}" y1="35" y2="39"/><text x="${d===60000?300:rx(d).toFixed(1)}" y="47" text-anchor="${d===60000?"end":"middle"}">${l}</text>`;
  let o="";for(const [d,l] of [[DBG,"sfondo (≈ 15 m)"]])o+=`<circle class="ob" cx="${rx(d).toFixed(1)}" cy="37" r="1.6"/><text class="obl" x="${rx(d).toFixed(1)}" y="55" text-anchor="middle">${l}</text>`;
  const xs=rx(s).toFixed(1);
  svg.innerHTML=`<line class="ax" x1="${RX0}" x2="${RX1}" y1="37" y2="37"/>${t}${o}<line class="sj" x1="${xs}" x2="${xs}" y1="1" y2="40"/>
<text class="lab" x="2" y="11.5">FF</text>${bar(a,4,"zA")}<text class="lab" x="2" y="24.5">Tu</text>${bar(b,17,"zB")}`;
}
function dsRender(){
  const L=DS.L,A=DS.A,f=DS.f,cA=$("dsAc"),cB=$("dsBc"),v=$("dsV"),n=$("dsimN");
  if(!$("dsA"))return;
  if(!(L>0&&A>0&&f)){setH(cA,"<b>Full frame</b>");setH(cB,"<b>Il tuo sensore</b>");setT(v,"–");for(const e of [$("dsA"),$("dsB")]){const g=e.querySelector(".dsbg");if(g){g.style.filter="none";g.style.transform=""}}if($("dsZ"))$("dsZ").innerHTML="";return}
  const c=f.c,dF=Math.hypot(36,24),dS=Math.hypot(f.w,f.h);
  /* distanza iniziale: mezzo busto (circa 1,1 m di altezza inquadrata) finché l'utente non sposta il cursore */
  if(DS.auto)DS.s=Math.round(1100*L*c/24/100)*100;
  const lo=sMin();if(DS.s<lo)DS.s=lo;if(DS.s>SMAX)DS.s=SMAX;
  if(dsR&&document.activeElement!==dsR)dsR.value=String(toR(DS.s));
  setT(v,fmtM(DS.s));
  dsR&&dsR.setAttribute("aria-valuetext",`soggetto a ${fmtM(DS.s)}`);
  const a=dsPhoto($("dsA"),L*c,A,dF,DS.s),b=dsPhoto($("dsB"),L,A,dS,DS.s);
  dsRuler($("dsZ"),a,b,DS.s,f.id==="ff");
  const z=r=>`zona nitida ${fmtM(r.near)} – ${isFinite(r.far)?fmtM(r.far):"infinito"}${isFinite(r.far)?` (${fmtM(r.far-r.near)})`:""}`;
  setH(cA,`<b>Full frame · ${esc(mm(L*c))} ${esc(fs(A))}</b>stessa inquadratura, stesso f-number · ${esc(z(a))}`);
  setH(cB,f.id==="ff"?`<b>Il tuo: ${esc(mm(L))} ${esc(fs(A))} su full frame</b>identico · ${esc(z(b))}`:`<b>Il tuo: ${esc(mm(L))} ${esc(fs(A))} su ${esc(f.s)}</b>come ${esc(mm(L*c))} ${esc(fe(A*c))} su full frame · ${esc(z(b))}`);
}
if(window.ResizeObserver&&$("dsA")){let rw=0;new ResizeObserver(()=>{const w=$("dsA").clientWidth;if(w!==rw){rw=w;try{if(DS.f)dsRender()}catch(e){}}}).observe($("dsA"))}
if(dsR){dsR.addEventListener("input",()=>{DS.auto=false;DS.s=toS(+dsR.value);dsRender()});}

/* ---------------- aggancio al flusso esistente ---------------- */
const _ds=dofSync;dofSync=function(L,A,f){
  const r=_ds.apply(this,arguments);
  try{const ok=L>0&&A>0;if(ok){const p1=phSet($("dfF1"),$("dfP1"),$("dfN1"),A),p2=phSet($("dfF2"),$("dfP2"),$("dfN2"),A*f.c);phCred([p1,p2])}}catch(e){}
  try{if(DS.L!==L||DS.A!==A||DS.f!==f){DS.L=L;DS.A=A;DS.f=f;dsRender()}}catch(e){}
  return r;
};
const _fw=flowSync;flowSync=function(){const r=_fw.apply(this,arguments);try{zSync()}catch(e){}return r};
$("again").addEventListener("click",()=>{warnOff();if(body.classList.contains("cam-edit"))camEdit(false)});
lastCam=(cur()||{}).id||null;
refreshLenses();zSync();invalidate();
window.v9l={camMount,camEdit,zoom:()=>Object.assign({},zm),mounts:MDB,photos:PH,dof:()=>Object.assign({},DS),dsPhoto,setS:v=>{DS.auto=false;DS.s=v;dsRender();if(dsR)dsR.value=String(toR(DS.s))}};
})();
</script>

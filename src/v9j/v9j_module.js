/* ================= v9j: primo passo «Fotocamera o formato» =================
   Nessun effetto sul motore di calcolo (script_v8): usa solo choose(), complete(),
   visMPSet() e lo stato S/FL già esistenti, avvolgendo alcune funzioni di interfaccia
   come già fa la v9c (openStep). Dati fotocamere: elenco incorporato + fotocamere.json
   della stessa origine (aggiornato di notte da sensorlens_cameras_update.py).
   Regola: formato e megapixel solo da specifiche ufficiali (fonte e data). Senza dati
   verificati il modello è segnalato e la risoluzione resta manuale: niente stime. */
(function(){
"use strict";
const KC="equivFF.camera",KSRC="equivFF.origine",KMA="equivFF.mpAuto",KT="equivFF.passo1";
const g=k=>{try{return localStorage.getItem(k)}catch(e){return null}};
const p=(k,v)=>{try{if(v==null)localStorage.removeItem(k);else localStorage.setItem(k,v)}catch(e){}};
const NUM={2:1,0:2,1:3};
let CDB=null,CAM=null,cres=[],cact=-1,inCam=false;
const nmp=v=>nf(v,v%1?1:0);
const dIt=s=>{const m=/^(\d{4})-(\d{2})-(\d{2})/.exec(s||"");return m?`${m[3]}/${m[2]}/${m[1]}`:""};
const host=u=>{try{return new URL(u).hostname.replace(/^www\./,"")}catch(e){return ""}};
const kn=s=>norm(String(s||"")).replace(/[^a-z0-9]+/g,"");
function camSetDB(d){
  const ok=d&&Array.isArray(d.cameras);
  const L=ok?d.cameras:[];
  L.forEach((c,i)=>{c.i=i;c._k=norm(c.b+" "+c.n);c._k2=kn(c.b+" "+c.n)});
  CDB={upd:ok?d.updated_at:null,base:(ok&&d.base)||"https://www.rcefoto.com",L,byId:new Map(L.map(c=>[c.id,c])),
       n:L.length,ok:L.filter(c=>c.st==="ok").length,un:L.filter(c=>c.st==="ok"&&c.sourceType==="unofficial-corroborated").length,brands:[...new Set(L.map(c=>c.b))].sort()};
  const sel=$("cb");
  if(sel){const cur=sel.value;sel.innerHTML=`<option value="">Tutte le marche</option>`+CDB.brands.map(b=>`<option value="${esc(b)}">${esc(b)}</option>`).join("");sel.value=CDB.brands.includes(cur)?cur:""}
  camNote();
}
function camParse(){
  if(CDB)return CDB;
  const el=$("camdb"),raw=el?el.textContent:"",A="/*CAMERAS_"+"START*/",B="/*CAMERAS_"+"END*/";
  const a=raw.indexOf(A),b=raw.indexOf(B);let d=null;
  if(a>=0&&b>a){try{d=JSON.parse(raw.slice(a+A.length,b))}catch(e){d=null}}
  camSetDB(d);return CDB;
}
function camDate(){const d=new Date(CDB&&CDB.upd||"");return isNaN(d)?"":d.toLocaleDateString("it-IT",{day:"numeric",month:"long",year:"numeric"})}
function camNote(){
  const n=$("camN"),u=$("updCam");if(!CDB)return;
  const dt=camDate();
  if(n)setT(n,CDB.n?`Fotocamere usate dal catalogo RCE Foto, aggiornato ${dt?alD(dt):"–"}: ${CDB.n} corpi macchina, ${CDB.ok-CDB.un} con formato e megapixel da specifiche ufficiali del produttore${CDB.un?`, ${CDB.un} da fonti non ufficiali concordi (segnalate)`:""}.`:"Catalogo fotocamere non disponibile: scegli il formato del sensore.");
  if(u)setT(u,dt?`; fotocamere: ${dt}`:"");
}
/* ---------- ricerca ---------- */
function camSearch(q,b){
  const d=camParse(),toks=norm(q||"").split(/\s+/).filter(Boolean),out=[];
  for(const c of d.L){
    if(b&&c.b!==b)continue;
    let sc=0,ok=true;
    for(const t of toks){const t2=kn(t);if(!t2)continue;
      if(c._k.includes(" "+t)||c._k.startsWith(t))sc+=2;else if(c._k2.includes(t2))sc+=1;else{ok=false;break}}
    if(!ok)continue;
    out.push([sc+(c.st==="ok"?.5:0)-c.n.length/200,c]);
  }
  if(toks.length)out.sort((x,y)=>y[0]-x[0]);
  return{total:out.length,top:out.slice(0,40).map(x=>x[1])};
}
const CAMIC=`<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="7" width="18" height="12" rx="2"/><path d="M8 7l1.5-2.5h5L16 7"/><circle cx="12" cy="13" r="3.5"/></svg>`;
const UNOFF=c=>c&&c.sourceType==="unofficial-corroborated";
const unTag=`<span class="unoff">Dato non ufficiale</span>`;
function unLinks(c){return (c.sources||[]).map(x=>`<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(host(x.url))}<span class="sr"> (si apre in una nuova scheda)</span></a>`).join(", ")}
function fxSize(c){return c.sw?`${nf(c.sw,1)} × ${nf(c.sh,1)} mm`:esc(c.sl||c.fd||"formato dichiarato dal produttore")}
function camMeta(c){
  if(c.st==="ok")return `${esc(FI[c.fmt].s)} · ${nmp(c.mp)} MP${c.k?" · "+esc(c.k):""}${UNOFF(c)?" "+unTag:""}`;
  if(c.st==="fx")return `${fxSize(c)} · ${nmp(c.mp)} MP · <span class="cflag">Formato non previsto dal calcolatore</span>${UNOFF(c)?" "+unTag:""}`;
  return `<span class="cflag">Dati sensore non disponibili</span>`;
}
function camPh(c,cls,w){return `<span class="${cls}">${c.img?`<img src="${esc(c.img)}" alt="" width="${w}" height="${w}" loading="lazy" decoding="async">`:""}${CAMIC}</span>`}
function cRender(){
  const r=camSearch($("cq").value,$("cb").value);cres=r.top;
  $("cres").innerHTML=cres.length?cres.map((c,k)=>`<div class="opt copt" role="option" id="co${c.i}" data-i="${c.i}" aria-selected="${k===cact}">${camPh(c,"cph"+(c.img?"":" noimg"),56)}<span class="t">${esc(c.n)}<small>${camMeta(c)}</small></span><span class="k">${c.p?esc(String(c.p).split(" - ")[0].replace(/^/,"da ")):""}</span></div>`).join("")+
    (r.total>40?`<div class="more">Altre ${r.total-40} fotocamere: affina la ricerca o filtra per marca.</div>`:"")
    :`<div class="more">Nessuna fotocamera trovata. Puoi scegliere il formato del sensore.</div>`;
}
let craf=0;const cSched=()=>{if(!craf)craf=requestAnimationFrame(()=>{craf=0;cRender()})};
function cOpen(o){const L=$("cres");L.hidden=!o;$("cq").setAttribute("aria-expanded",String(!!o));if(o){cact=-1;cSched()}else $("cq").removeAttribute("aria-activedescendant")}
/* ---------- scheda della fotocamera scelta ---------- */
function camCard(){
  const box=$("csel");if(!box)return;
  const c=CAM;if(!c){box.hidden=true;box.innerHTML="";box.classList.remove("has-ph");return}
  let meta,src="";
  if(c.st==="ok"){const f=FI[c.fmt];
    meta=`${esc(f.n)} (${c.sw?`sensore ${nf(c.sw,1)} × ${nf(c.sh,1)} mm`:esc(c.fd||"formato dichiarato dal produttore")}) · crop ${nf(f.c,2)}× · ${nmp(c.mp)} MP effettivi${c.px?` · ${c.px[0]} × ${c.px[1]} px`:""}`}
  else if(c.st==="fx")meta=`Sensore ${fxSize(c)}${c.sl&&c.sw?" ("+esc(c.sl)+")":""} · ${nmp(c.mp)} MP effettivi`;
  if(c.st!=="nd"&&UNOFF(c))meta+=` ${unTag}`;
  else meta=`<span class="cflag">Dati sensore non disponibili</span>`;
  if(c.src&&UNOFF(c))src=`<p class="csrc csrc-un">${unTag} Nessuna scheda ufficiale del produttore trovata: formato e megapixel coincidono in ${(c.sources||[]).length} fonti indipendenti (${unLinks(c)}), controllate il ${esc(dIt(c.chk))}.</p>`;
  else if(c.src)src=`<p class="csrc">Dati sensore: <a href="${esc(c.src)}" target="_blank" rel="noopener noreferrer">specifiche ufficiali (${esc(host(c.src))}) <span class="sr">si apre in una nuova scheda</span></a>, controllate il ${esc(dIt(c.chk))}.</p>`;
  if(c.note)src+=`<p class="csrc cnote">${esc(c.note)}</p>`;
  const warn=c.st==="ok"?"":c.st==="fx"?`<p class="note cwarn">Questo formato non è tra quelli del calcolatore: scegli a mano il formato più vicino in «Formato sensore». La risoluzione non viene compilata.</p>`
    :`<p class="note cwarn">Per questo modello non abbiamo ancora formato e megapixel da una fonte ufficiale del produttore: non li indoviniamo. Scegli il formato in «Formato sensore»; la risoluzione resta facoltativa.</p>`;
  box.hidden=false;
  box.innerHTML=`<div class="lsel-body"><div class="top"><div class="nm">${esc(c.n)}<small>${meta}</small></div><button class="x" type="button" id="cx" aria-label="Togli la fotocamera">×</button></div>${src}${warn}<a class="rce" href="${esc(CDB.base+c.u)}" target="_blank" rel="noopener noreferrer">Vedi su RCE Foto ↗</a></div>${c.img?`<figure class="lsel-ph"><img src="${esc(c.img)}" alt="${esc(c.n)}" width="200" height="200" loading="lazy" decoding="async"></figure>`:""}`;
  box.classList.toggle("has-ph",!!c.img);
  const im=box.querySelector(".lsel-ph img");if(im)im.addEventListener("error",()=>{im.parentNode.remove();box.classList.remove("has-ph")},{once:true});
  $("cx").onclick=()=>{camDrop();$("cq").focus()};
}
function camMP(c){inCam=true;try{visMPSet(c.mp)}finally{inCam=false}p(KMA,c.id)}
function camPick(c,restore){
  CAM=c;p(KC,c.id);cOpen(false);
  if(c.st==="ok"&&FI[c.fmt]){
    p(KSRC,"cam");
    if(S.sel!==c.fmt||!restore)choose(c.fmt);
    if(!restore||g(KMA)===c.id)camMP(c);
    camFmtNote();
    if(!restore)complete(2);
  }else{
    if(g(KMA)){p(KMA,null);inCam=true;try{visMPSet(null)}finally{inCam=false}}
    camFmtNote();
    if(!restore){camTab("fmt",true)}
  }
  camCard();camSync();
  if(!restore){const n=$("n3");requestAnimationFrame(()=>{if(c.st==="ok"&&n&&visPop.i===2)n.focus({preventScroll:true})})}
}
function camDrop(){
  CAM=null;p(KC,null);
  if(g(KMA)){p(KMA,null);inCam=true;try{visMPSet(null)}finally{inCam=false}}
  camCard();camFmtNote();camSync();
}
function camFmtNote(){
  const n=$("fmtNote");if(!n)return;
  if(CAM&&CAM.st!=="ok"){n.hidden=false;setT(n,CAM.st==="fx"?`${CAM.n}: sensore di formato non previsto. Scegli il formato più vicino.`:`${CAM.n}: dati sensore non disponibili. Scegli il formato della tua fotocamera.`)}
  else if(CAM){n.hidden=false;setT(n,`Formato di ${CAM.n}: ${FI[CAM.fmt].s}${UNOFF(CAM)?" (dato non ufficiale)":""}. Se scegli un altro formato la fotocamera viene tolta.`)}
  else n.hidden=true;
}
function camMPNote(){
  const n=$("mpCam");if(!n)return;
  const c=CAM;
  if(c&&c.st==="ok"&&g(KMA)===c.id&&UNOFF(c)){n.hidden=false;n.innerHTML=`Compilata dalla fotocamera <b>${esc(c.n)}</b>: ${nmp(c.mp)} MP effettivi ${unTag} (fonti non ufficiali concordi: ${unLinks(c)}, controllate il ${esc(dIt(c.chk))}). Puoi cambiarla.`}
  else if(c&&c.st==="ok"&&g(KMA)===c.id){n.hidden=false;n.innerHTML=`Compilata dalla fotocamera <b>${esc(c.n)}</b>: ${nmp(c.mp)} MP effettivi (fonte: <a href="${esc(c.src)}" target="_blank" rel="noopener noreferrer">${esc(host(c.src))}</a>, controllata il ${esc(dIt(c.chk))}). Puoi cambiarla.`}
  else n.hidden=true;
}
/* ---------- schede «Seleziona macchina fotografica» / «Formato sensore» ---------- */
function camTabNow(){return $("camSeg").dataset.m}
function camTab(m,focus){
  const sg=$("camSeg");sg.dataset.m=m;p(KT,m);
  $("tabC").setAttribute("aria-selected",String(m==="cam"));$("tabF").setAttribute("aria-selected",String(m==="fmt"));
  $("tabC").tabIndex=m==="cam"?0:-1;$("tabF").tabIndex=m==="fmt"?0:-1;
  $("paneC").hidden=m!=="cam";$("paneF").hidden=m!=="fmt";
  if(m!=="cam")cOpen(false);
  if(focus)requestAnimationFrame(()=>{const t=m==="cam"?$("cq"):(document.querySelector('#chips .chip[aria-pressed="true"]')||document.querySelector("#chips .chip"));try{t&&t.focus({preventScroll:true})}catch(e){}});
}
/* ---------- riassunti, numeri dei passi, pulsanti ---------- */
function camSync(){
  const f=FI[S.sel];if(!f)return;
  if(CAM&&CAM.st==="ok"&&S.sel!==CAM.fmt){CAM=null;p(KC,null);if(g(KMA)){p(KMA,null);inCam=true;try{visMPSet(null)}finally{inCam=false}}camCard();camFmtNote()}
  const done=FL.done[2]||FL.ready;
  const vb=$("vb3");
  if(vb){const t=done?(CAM?`${camShort(CAM)} · ${f.s}`:f.s):"Da scegliere";setT(vb,t);if(done)vb.removeAttribute("data-empty");else vb.setAttribute("data-empty","")}
  setT($("sum3"),CAM?`${CAM.n} · ${f.n}`:f.n);
  const lensDone=FL.done[0],apDone=FL.done[1]||!!S.lens;
  setT($("n3"),!lensDone?"Avanti: obiettivo →":!apDone?"Avanti: apertura →":`Mostra il risultato su ${f.s} →`);
  setT($("n2"),!FL.done[2]?"Avanti: fotocamera o formato →":`Mostra il risultato su ${f.s} →`);
  setT($("n1"),!S.lens?"Avanti: apertura →":!g(KSRC)?"Avanti: conferma fotocamera o formato →":`Mostra il risultato su ${f.s} →`);
  camMPNote();
}
function camShort(c){const n=String(c.n||""),b=String(c.b||"");return b&&n.toLowerCase().startsWith(b.toLowerCase()+" ")?n.slice(b.length+1):n}
function fixNums(){
  STEPS.forEach((el,i)=>{if(el.dataset.state!=="done"){const n=el.querySelector(".num");if(n&&n.textContent!==String(NUM[i]))n.textContent=String(NUM[i])}});
}
/* ---------- aggancio all'interfaccia esistente (il motore non cambia) ---------- */
const _rf=renderFlow;renderFlow=function(s){_rf(s);fixNums()};
const _fs=flowSync;flowSync=function(L,A,f){_fs(L,A,f);camSync()};
/* il campo numerico non accetta la virgola: con «40,2» resterebbe vuoto (succede anche nella v9i con i decimali) */
const _ms=visMPSync;visMPSync=function(){_ms();const inp=$("mpIn"),n=visMPGet();if(inp&&document.activeElement!==inp&&n!=null&&inp.type==="number"&&inp.value==="")inp.value=String(n)};
const _mp=visMPSet;visMPSet=function(n){if(!inCam)p(KMA,null);const r=_mp(n);camMPNote();return r};
visFirstUnset=function(){if(!FL.done[2])return 2;if(!FL.done[0])return 0;if(!S.lens&&!FL.done[1])return 1;return 2};
const _vo=visOpen;visOpen=function(i){_vo(i);if(visPop.i===2){requestAnimationFrame(()=>requestAnimationFrame(()=>{
  const coarse=matchMedia("(pointer:coarse)").matches;
  const t=camTabNow()==="cam"?(coarse?$("tabC"):$("cq")):(document.querySelector('#chips .chip[aria-pressed="true"]')||document.querySelector("#chips .chip"));
  try{t&&t.focus({preventScroll:true})}catch(e){}}))}};
/* obiettivo dal catalogo: se il formato è stato scelto al passo 1 (macchina o formato), resta quello */
const _pk=pick;pick=function(l,z,restore){
  const lock=!!g(KSRC)&&!!FI[S.sel],keep=S.sel;
  _pk(l,z,restore);
  if(lock&&S.sel!==keep){S.sel=keep;invalidate()}
  lensNote(l,lock);
};
function lensNote(l,lock){
  const box=$("lsel");if(!box)return;
  const old=box.querySelector(".v9j-ln");if(old)old.remove();
  const lf=FI[l.fmt],sf=FI[S.sel];
  if(!lock||!lf||!sf||!(lf.c>sf.c+0.05))return;
  const n=document.createElement("p");n.className="note v9j-ln";
  n.textContent=`Obiettivo progettato per ${lf.s}: su ${sf.s} l'immagine può vignettare ai bordi (alcune fotocamere usano in automatico il ritaglio ${lf.s}).`;
  const a=box.querySelector("a.rce");if(a&&a.parentNode)a.parentNode.insertBefore(n,a);else box.appendChild(n);
}
/* pulsanti Avanti: completano il passo e aprono il successivo nell'ordine 1 → 2 → 3 */
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("#n1,#n2,#n3");if(!b||b.disabled)return;
  e.stopPropagation();e.preventDefault();
  const id=b.id;
  if(id==="n3"&&!g(KSRC))p(KSRC,CAM?"cam":"fmt");
  complete({n1:0,n2:1,n3:2}[id]);
  requestAnimationFrame(()=>{
    /* obiettivo scelto prima del passo 1: il formato preso dall'innesto va confermato */
    if(id==="n1"&&S.lens&&!g(KSRC)){visOpen(2);return}
    if(FL.ready){visClose(false);const r=$("results")||$("rapido");if(r)r.scrollIntoView({block:"start"})}else visOpen(FL.cur)});
},true);
$("again").addEventListener("click",()=>{if(!FL.ready){FL.cur=FL.done[2]?FL.done.indexOf(false):2;renderFlow(false)}camSync()});
$("chips").addEventListener("click",e=>{
  const b=e.target.closest(".chip");if(!b)return;
  p(KSRC,"fmt");
  if(CAM&&CAM.st==="ok"&&b.dataset.id!==CAM.fmt)camDrop();
  camFmtNote();camSync();
});
/* ---------- eventi della ricerca fotocamere (combobox con elenco) ---------- */
const cq=$("cq");
cq.addEventListener("focus",()=>cOpen(true));
cq.addEventListener("input",()=>{cact=-1;cOpen(true)});
$("cb").addEventListener("change",()=>{cact=-1;cOpen(true)});
cq.addEventListener("keydown",e=>{
  if($("cres").hidden){if(e.key==="ArrowDown"){e.preventDefault();cOpen(true)}return}
  const n=cres.length;
  if((e.key==="ArrowDown"||e.key==="ArrowUp")&&n){e.preventDefault();cact=(cact+(e.key==="ArrowDown"?1:-1)+n)%n;
    const os=$("cres").querySelectorAll(".opt");os.forEach((o,k)=>o.setAttribute("aria-selected",String(k===cact)));
    const o=os[cact];if(o){o.scrollIntoView({block:"nearest"});cq.setAttribute("aria-activedescendant",o.id)}}
  else if(e.key==="Enter"&&cact>=0&&n){e.preventDefault();camPick(cres[cact])}
  else if(e.key==="Escape"){e.preventDefault();e.stopPropagation();cOpen(false)}
});
$("cres").addEventListener("pointerdown",e=>e.preventDefault());
$("cres").addEventListener("click",e=>{const o=e.target.closest(".opt");if(o){const c=camParse().L[+o.dataset.i];if(c)camPick(c)}});
$("cres").addEventListener("error",e=>{const t=e.target;if(t&&t.tagName==="IMG"){const s=t.closest(".cph");if(s)s.classList.add("noimg")}},true);
document.addEventListener("click",e=>{if(!$("cres").hidden&&!e.target.closest(".cam-pk"))cOpen(false)});
$("camSeg").addEventListener("click",e=>{const b=e.target.closest("[data-m]");if(b&&b.tagName==="BUTTON")camTab(b.dataset.m,true)});
$("camSeg").addEventListener("keydown",e=>{if(e.key==="ArrowLeft"||e.key==="ArrowRight"||e.key==="Home"||e.key==="End"){e.preventDefault();const m=camTabNow()==="cam"?"fmt":"cam";camTab(e.key==="Home"?"cam":e.key==="End"?"fmt":m,false);(camTabNow()==="cam"?$("tabC"):$("tabF")).focus()}});
/* ---------- elenco aggiornato dal server (stessa origine), come lenses.json ---------- */
async function camLive(){
  if(!/^https?:$/.test(location.protocol))return;
  try{
    const r=await fetch("fotocamere.json",{cache:"no-cache",credentials:"same-origin"});
    if(!r.ok)return;
    const d=await r.json();
    if(!d||!Array.isArray(d.cameras)||d.cameras.length<20)return;
    const cur=camParse(),tn=Date.parse(d.updated_at),tc=Date.parse(cur.upd);
    if(d.updated_at===cur.upd)return;
    if(!isNaN(tn)&&!isNaN(tc)&&tn<tc)return;
    camSetDB(d);
    if(CAM){const n=CDB.byId.get(CAM.id);CAM=n||null;if(!n)p(KC,null);camCard();camFmtNote()}
    if(!$("cres").hidden)cSched();
    camSync();
  }catch(e){}
}
/* ---------- avvio ---------- */
camParse();
{const t=g(KT)||(g(KSRC)==="fmt"?"fmt":"cam");camTab(t==="fmt"?"fmt":"cam",false)}
{const id=g(KC),c=id&&CDB.byId.get(id);
 if(c&&(c.st!=="ok"||c.fmt===S.sel))camPick(c,true);else if(id){p(KC,null);if(g(KMA)===id)p(KMA,null)}}
if(!FL.done[2]&&!FL.ready){FL.cur=2}
renderFlow(false);camSync();
(window.requestIdleCallback||(f=>setTimeout(f,300)))(()=>camLive(),{timeout:3000});
window.visCam={get:()=>CAM,db:camParse,setDB:camSetDB,pick:camPick,drop:camDrop,tab:camTab,search:camSearch};
})();

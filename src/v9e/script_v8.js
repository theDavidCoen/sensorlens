<script>
"use strict";
const LOGO=@@LOGOMETA@@;
const FF=Math.hypot(36,24);
const F=[
 {id:"1in",n:"1 pollice",s:"1\"",w:13.2,h:8.8,br:["Sony","Canon","Lumix"]},
 {id:"m43",n:"Micro 4/3",s:"M4/3",w:17.3,h:13,br:["OM System","Lumix","M43"]},
 {id:"apsc-canon",n:"APS-C Canon",s:"APS-C Canon",w:22.3,h:14.9,br:["Canon"]},
 {id:"apsc-fuji",n:"APS-C Fuji",s:"APS-C Fuji",d:"anche Sony e Nikon",w:23.5,h:15.6,br:["Fujifilm","Sony","Nikon"]},
 {id:"ff",n:"Full frame 35 mm",s:"Full frame",w:36,h:24,br:["Sony","Nikon","Canon","Lumix","Leica"]},
 {id:"gfx",n:"Medio formato 44×33",s:"Fuji GFX",d:"Fuji GFX, Hasselblad X2D e 907X",w:43.8,h:32.9,br:["Fujifilm","Hasselblad"]},
 {id:"h6d",n:"Hasselblad 53×40",s:"Hasselblad H6D",d:"H6D-100c e 400c",w:53.4,h:40,br:["Hasselblad"]},
 {id:"6x6",n:"Pellicola 6×6",s:"6×6",d:"Hasselblad V a pellicola",w:56,h:56,br:["Hasselblad"]}
].map(f=>({...f,c:FF/Math.hypot(f.w,f.h)}));
const FI=Object.fromEntries(F.map(f=>[f.id,f]));
/* alias formati (italiano/inglese) per spotlight ed espressioni */
const ALIAS={
 "1in":["1in","1inch","1 inch","1 pollice","1pollice","pollice","1\"","one inch","rx100"],
 "m43":["m43","m4/3","mft","micro 4/3","micro43","micro four thirds","micro quattro terzi","4/3","quattro terzi","four thirds","om system","olympus","lumix g"],
 "apsc-canon":["apsc canon","aps-c canon","canon apsc","canon aps-c","ef-s","efs","rf-s","rfs","ef-m","1.6x"],
 "apsc-fuji":["apsc","aps-c","aps c","fuji x","fujifilm x","x-mount","xmount","dx","nikon dx","sony e","fuji apsc","1.5x","crop"],
 "ff":["ff","full frame","fullframe","full-frame","pieno formato","24x36","36x24","fx","35mm format","135"],
 "gfx":["gfx","fuji gfx","medio formato","medium format","44x33","x2d","907x","xcd","mf","medio formato digitale"],
 "h6d":["h6d","53x40","hasselblad h","h6d-100c","h6d-400c","hc"],
 "6x6":["6x6","6×6","66","pellicola","film","medio formato pellicola","hasselblad v","120 film","rullo"]
};
const $=i=>document.getElementById(i),K="equivFF.formato",KI="equivFF.input",KL="equivFF.lente";
const get=k=>{try{return localStorage.getItem(k)}catch(e){return null}};
const putQ={};let putT=0;
const put=(k,v)=>{putQ[k]=v;clearTimeout(putT);putT=setTimeout(()=>{for(const q in putQ){try{localStorage.setItem(q,putQ[q])}catch(e){}delete putQ[q]}},250)};
const num=v=>{const x=parseFloat(String(v).replace(",","."));return x>0?x:NaN};
const NF={};const nf=(v,d=1)=>(NF[d]||(NF[d]=new Intl.NumberFormat("it-IT",{maximumFractionDigits:d}))).format(+v.toFixed(d));
const mm=v=>isNaN(v)?"–":nf(v,0)+" mm", fs=v=>isNaN(v)?"–":"f/"+nf(v,1);
const NF1=new Intl.NumberFormat("it-IT",{minimumFractionDigits:1,maximumFractionDigits:1});
const fe=v=>isNaN(v)?"–":"f/"+NF1.format(+v.toFixed(1)); // f-number equivalente: sempre un decimale (f/1,0)
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const reduce=matchMedia("(prefers-reduced-motion: reduce)");
const setT=(el,t)=>{if(el.__t!==t){el.__t=t;el.textContent=t}};
const setH=(el,h)=>{if(el.__h!==h){el.__h=h;el.innerHTML=h}};

/* ---------- stato + render batch in requestAnimationFrame ---------- */
const S={sel:null,def:null,lens:null,zf:null};
S.def=FI[get(K)]?get(K):"apsc-fuji"; S.sel=S.def;
try{const s=JSON.parse(get(KI)||"null");if(s){$("foc").value=s.f;$("ap").value=s.a}}catch(e){}
let raf=0;const invalidate=()=>{if(!raf)raf=requestAnimationFrame(flush)};

function logo(b,h=14){const L=LOGO[b];if(L&&L.ar<1.6)h=Math.round(h*1.6);
  if(!L)return `<span class="lgt" title="${esc(b)}">${esc(b)}</span>`;
  return `<svg class="lg" viewBox="${L.vb}" style="--lh:${h}px;width:${(h*L.ar).toFixed(1)}px" role="img" aria-label="${esc(b)}"><use href="#lg-${L.id}"/></svg>`}

/* costruzione statica (una volta) */
$("chips").innerHTML=F.map(f=>`<button class="chip" type="button" data-id="${f.id}" aria-pressed="false">${f.s}</button>`).join("");
const CHIPS=[...document.querySelectorAll(".chip")];
$("chips").onclick=e=>{const b=e.target.closest(".chip");if(b)choose(b.dataset.id)};
$("list").innerHTML=F.map(g=>`<div class="rowx" data-id="${g.id}" role="button" tabindex="0">
  <div class="n">${g.n}<small>${g.d?g.d+" · ":""}crop ${nf(g.c,2)}×</small><div class="rlogos">${g.br.map(b=>logo(b,11)).join("")}</div></div>
  <div class="v"><small>focale FF</small><span></span></div><div class="v"><small>apertura FF</small><span></span></div></div>`).join("");
const ROWS=[...document.querySelectorAll(".rowx")].map(r=>({el:r,id:r.dataset.id,f:r.children[1].lastChild,a:r.children[2].lastChild}));
$("list").onclick=e=>{const r=e.target.closest(".rowx");if(r)choose(r.dataset.id)};
$("list").onkeydown=e=>{if((e.key==="Enter"||e.key===" ")&&e.target.dataset.id){e.preventDefault();choose(e.target.dataset.id)}};
function choose(id){S.sel=id;S.def=id;put(K,id);invalidate()}
$("chips").addEventListener("click",e=>{if(e.target.closest(".chip"))complete(2)});

const rc=(f,c)=>({x:c-f.w/2,y:c-f.h/2,w:f.w,h:f.h});
const ORDER=[...F].sort((a,b)=>b.w*b.h-a.w*a.h);
$("cmp").innerHTML=ORDER.map(g=>{const r=rc(g,30);return `<rect class="r${g.id==="ff"?" ff":""}" data-id="${g.id}" x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}" rx=".4"/>`}).join("")+`<text class="lbl" id="cmpL"></text>`;
const CMPR=[...$("cmp").querySelectorAll("rect")];
const ffr=rc(FI.ff,29);
$("pv").innerHTML=`<path class="mask" id="pvM" fill-rule="evenodd"/><g id="pvFF"><rect class="pr ff" x="${ffr.x}" y="${ffr.y}" width="${ffr.w}" height="${ffr.h}"/><text class="tag" x="${ffr.x+.6}" y="${ffr.y-.8>2?ffr.y-.8:ffr.y+2.4}">FF</text></g><rect class="pr" id="pvR"/><text class="tag" id="pvT"></text>`;

let lastSel=null,lastDef=null;
/* sezione "apertura equivalente": stessa scena, dischi di sfocato con raggio ∝ 1/f-number equivalente (stessa inquadratura) */
const BK=[[12,10,0],[27,6,1],[41,14,0],[58,7,1],[72,12,0],[88,8,1],[20,24,1],[50,22,0],[80,26,1],[6,30,0],[94,20,0]];
const scene=k=>`<defs><linearGradient id="sk${k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b1838"/><stop offset=".62" stop-color="#3b2a52"/><stop offset="1" stop-color="#5a4153"/></linearGradient>
<radialGradient id="b0${k}"><stop offset="0" stop-color="#ffe2b0" stop-opacity=".9"/><stop offset=".78" stop-color="#ffb46a" stop-opacity=".55"/><stop offset="1" stop-color="#ffb46a" stop-opacity="0"/></radialGradient>
<radialGradient id="b1${k}"><stop offset="0" stop-color="#d9d4ff" stop-opacity=".85"/><stop offset=".78" stop-color="#8f86ff" stop-opacity=".5"/><stop offset="1" stop-color="#8f86ff" stop-opacity="0"/></radialGradient></defs>
<rect width="100" height="66" fill="url(#sk${k})"/><g>${BK.map(([x,y,c])=>`<circle cx="${x}" cy="${y}" r="5" fill="url(#b${c}${k})"/>`).join("")}</g>
<rect y="52" width="100" height="14" fill="#2a2030" opacity=".9"/>
<g fill="#f1ebe4"><circle cx="50" cy="31" r="5.2"/><path d="M38.5 66c0-11 4.6-24 11.5-24s11.5 13 11.5 24z"/></g>
<path d="M42 23v-3h3M58 23v-3h-3M42 39v3h3M58 39v3h-3" fill="none" stroke="#7cf0b0" stroke-width=".8"/>`;
$("dfS1").innerHTML=scene("a"); $("dfS2").innerHTML=scene("b");
const BKC=[[...$("dfS1").querySelectorAll("circle")].slice(0,BK.length),[...$("dfS2").querySelectorAll("circle")].slice(0,BK.length)];
$("dofB").innerHTML=`<line x1="4" y1="50" x2="196" y2="50" style="stroke:var(--line)" stroke-width=".8"/>
<path d="M6 41h9l2-2.4h4l2 2.4h1.5v8H6z" style="fill:var(--mut)"/><circle cx="16" cy="45" r="2.4" style="fill:var(--bg2)"/>
<g style="fill:var(--ink)"><circle cx="80" cy="38.5" r="2.2"/><path d="M76.4 50c0-5 1.6-9 3.6-9s3.6 4 3.6 9z"/></g>
<g style="fill:var(--mut)" opacity=".7"><path d="M168 50l5-13 5 13z"/><path d="M180 50l4-10 4 10z"/><rect x="172.4" y="47" width="1.2" height="3"/></g>
<text x="80" y="58" text-anchor="middle">soggetto</text><text x="178" y="58" text-anchor="middle">sfondo</text><text x="16" y="58" text-anchor="middle">fotocamera</text>
<rect id="dbA" y="8" height="7" rx="2" style="fill:var(--mut)" opacity=".35"/><text id="dtA" class="lab" y="13.4"></text>
<rect id="dbB" y="20" height="7" rx="2" style="fill:var(--acc)" opacity=".55"/><text id="dtB" class="lab" y="25.4"></text>
<text x="100" y="35" text-anchor="middle">zona nitida (profondità di campo) a parità di inquadratura</text>`;
let dofKey="";
function dofSync(L,A,f){
  const k=L+"|"+A+"|"+f.id; if(k===dofKey)return; dofKey=k;
  const ok=L>0&&A>0,c=f.c,E=A*c,ff=f.id==="ff";
  const rad=N=>Math.max(1.4,Math.min(12,15/N)),band=N=>Math.max(4,Math.min(150,9*N));
  if(ok){BKC[0].forEach(e=>e.setAttribute("r",rad(A).toFixed(2)));BKC[1].forEach(e=>e.setAttribute("r",rad(E).toFixed(2)))}
  const bA=band(A),bB=band(E),sx=w=>80-w*.4; // più profondità dietro al soggetto che davanti
  $("dbA").setAttribute("x",sx(bA));$("dbA").setAttribute("width",bA);$("dbB").setAttribute("x",sx(bB));$("dbB").setAttribute("width",bB);
  const tA=$("dtA"),tB=$("dtB"); tA.setAttribute("x",Math.min(196,sx(bA)+bA+3));tB.setAttribute("x",Math.min(196,sx(bB)+bB+3));
  tA.setAttribute("text-anchor",sx(bA)+bA+3>150?"end":"start");tB.setAttribute("text-anchor",sx(bB)+bB+3>150?"end":"start");
  if(sx(bA)+bA+3>150)tA.setAttribute("x",sx(bA)-3); if(sx(bB)+bB+3>150)tB.setAttribute("x",sx(bB)-3);
  if(!ok){setT($("dofL"),"Inserisci focale e apertura per vedere l'effetto sullo sfocato.");return}
  setT(tA,`${fs(A)} su full frame`); setT(tB,ff?`${fs(A)} (il tuo)`:`il tuo: come ${fe(E)} FF`);
  setT($("dofL"),ff?`Su full frame l'apertura equivalente coincide con quella reale: ${mm(L)} ${fs(A)} sfoca come ${mm(L)} ${fs(A)}.`:
    `${mm(L)} ${fs(A)} su ${f.s} inquadra come un ${mm(L*c)} e sfoca come ${fe(E)} su full frame. Non è lo sfocato di un ${fs(A)} full frame: la luce sul sensore resta quella di ${fs(A)}, la profondità di campo è quella di ${fe(E)}.`);
  setT($("dfA1"),`Stesso ${fs(A)} su full frame`); setT($("dfA2"),`${mm(L*c)} ${fs(A)} FF, stessa inquadratura`);
  setT($("dfB1"),`Il tuo ${mm(L)} ${fs(A)} su ${f.s}`); setT($("dfB2"),ff?"identico: sei già su full frame":`sfoca come ${mm(L*c)} ${fe(E)} FF · ${c>1?"sfondo meno sfocato, più piani a fuoco":"sfondo più sfocato, piani più staccati"}`);
  setT($("dfE"),`Resta ${fs(A)}: stessi tempi e stessi ISO con la stessa luce. L'apertura equivalente non cambia l'esposizione.`);
  setT($("dfX"),ff?`Come ${fs(A)}: nessuna differenza rispetto al full frame.`:`Come ${fe(E)} su full frame: ${c>1?"più profondità di campo e dischi di bokeh più piccoli":"meno profondità di campo e dischi di bokeh più grandi"} rispetto a ${fs(A)} su FF.`);
  setT($("dfNh"),c>1?"Per avere più sfocato":"Per avere lo stesso sfocato");
  setT($("dfN"),ff?"Apri il diaframma (f-number più basso) o avvicinati al soggetto.":`Per lo sfocato di ${mm(L*c)} ${fs(A)} full frame su ${f.s} servirebbe circa ${fe(A/c)} reale.`);
}
function pvText(L,f){ // stesso obiettivo, sensore diverso: quanto campo si vede rispetto al full frame
  const p=Math.round(100/f.c),ok=L>0,lt=ok?`un ${mm(L)} su ${f.s} inquadra come un ${mm(L*f.c)} su full frame`:"";
  setT($("pvN"),f.id==="ff"?`Su full frame il campo è il riquadro intero${ok?": "+mm(L)+" resta "+mm(L):""}.`:
    f.c>1?`Stesso obiettivo, sensore più piccolo: ${f.n} vede solo la parte chiara, circa il ${p}% del campo del full frame in diagonale (crop ${nf(f.c,2)}×).${ok?" Per questo "+lt+".":""}`:
    `Stesso obiettivo, sensore più grande: ${f.n} vede più del full frame (tratteggiato), circa il ${p}% del suo campo in diagonale (crop ${nf(f.c,2)}×).${ok?" Per questo "+lt+".":""}`);
}
function flush(){
  raf=0;
  const L=num($("foc").value),A=num($("ap").value),f=FI[S.sel],selCh=S.sel!==lastSel;
  put(KI,JSON.stringify({f:$("foc").value,a:$("ap").value}));
  if(selCh){
    CHIPS.forEach(b=>b.setAttribute("aria-pressed",b.dataset.id===S.sel));
    setT($("hFmt"),f.n); setT($("hDim"),`${nf(f.w)}×${nf(f.h)} mm · crop ${nf(f.c,2)}×`);
    setH($("hLogos"),f.br.map(b=>`<span class="pill">${logo(b,12)}</span>`).join(""));
    CMPR.forEach(r=>r.classList.toggle("on",r.dataset.id===S.sel));
    const cr=rc(f,30),cl=$("cmpL"); cl.setAttribute("x",cr.x+.8); cl.setAttribute("y",cr.y+2.2); cl.textContent=f.s;
    setT($("cmpN"),`${f.n} · ${nf(f.w)}×${nf(f.h)} mm`);
    const s=rc(f,29);
    $("pvM").setAttribute("d",`M0 0H58V58H0Z M${s.x} ${s.y}h${s.w}v${s.h}h-${s.w}Z`);
    const pr=$("pvR");pr.setAttribute("x",s.x);pr.setAttribute("y",s.y);pr.setAttribute("width",s.w);pr.setAttribute("height",s.h);
    const pt=$("pvT");pt.setAttribute("x",s.x+.6);pt.setAttribute("y",s.y+2.4);pt.textContent=f.s;
    $("pvFF").style.display=f.id==="ff"?"none":"";
    setT($("cmpC"),f.id==="ff"?"Full frame: diagonale 43,3 mm, crop 1×.":`Crop = diagonale del full frame ÷ diagonale del sensore: 43,3 ÷ ${nf(Math.hypot(f.w,f.h),1)} mm = ${nf(f.c,2)}×. Focale e f-number si moltiplicano per questo numero.`);
    ROWS.forEach(r=>r.el.classList.toggle("sel",r.id===S.sel));
    if(lastSel!==null&&!reduce.matches)["rFoc","rAp"].forEach(i=>$(i).animate([{opacity:.35},{opacity:1}],{duration:220,easing:"ease-out"}));
  }
  lastSel=S.sel; lastDef=S.def;
  setT($("rFoc"),mm(L*f.c)); setT($("rAp"),fe(A*f.c)); pvText(L,f);
  ringSync(A); flowSync(L,A,f); dofSync(L,A,f);
  for(const r of ROWS){const g=FI[r.id];setT(r.f,mm(L*g.c));setT(r.a,fe(A*g.c))}
  if(S.lens)lensInfo();
}
["foc","ap"].forEach(i=>$(i).addEventListener("input",invalidate));
$("foc").addEventListener("input",()=>{if(S.lens)dropLens(false)});
function dropLens(resetFmt){S.lens=null;$("lsel").hidden=true;$("hZoom").hidden=true;put(KL,"");if(resetFmt)S.sel=S.def;invalidate()}

/* ---------- catalogo obiettivi: JSON letto una volta, in modo pigro ---------- */
let DB=null,DBP=null;
const norm=s=>s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/,/g,".").replace(/\bf\s*\/\s*/g,"f").replace(/(\d)\s*mm\b/g,"$1mm");
function dbParse(){
  let raw=$("lensdb").textContent; const M1="/*LENSES_"+"START*/",M2="/*LENSES_"+"END*/";raw=raw.slice(raw.indexOf(M1)+M1.length,raw.lastIndexOf(M2));
  const d=JSON.parse(raw)||{lenses:[]}; DBP={d,L:d.lenses,k:0};
}
function dbIndex(l,i){l.i=i;const w=norm(`${l.b} ${l.n} ${l.m}`).split(/[\s()\/+]+/).filter(Boolean);l.w=w;l.bn=norm(l.b);l.h=w.join(" ")}
function getDB(){
  if(DB)return DB;
  if(!DBP)dbParse();
  const d=DBP.d,L=DBP.L; for(;DBP.k<L.length;DBP.k++)dbIndex(L[DBP.k],DBP.k);
  DBP=null; dbSet(d,L);
  return DB;
}
function catDate(s){const d=new Date(s||"");if(isNaN(d))return"–";const o={day:"numeric",month:"long",year:"numeric"};
  return /T\d/.test(s)?d.toLocaleDateString("it-IT",o)+" alle "+d.toLocaleTimeString("it-IT",{hour:"2-digit",minute:"2-digit"}):d.toLocaleDateString("it-IT",o)}
const alD=s=>(/^(8|11)\b/.test(s)?"all'":"al ")+s; // "al 10 novembre", "all'11 novembre"
function dbSet(d,L){ // L già indicizzata; ricostruisce i menu mantenendo i filtri scelti
  const uniq=a=>[...new Set(a)].sort((x,y)=>x.localeCompare(y,"it"));
  const BR=uniq(L.map(l=>l.b)),MO=uniq(L.map(l=>l.m)).sort((x,y)=>ML(x).localeCompare(ML(y),"it"));
  const fb=$("fb"),fm=$("fm"),vb=fb.value,vm=fm.value; fb.length=1; fm.length=1;
  fb.insertAdjacentHTML("beforeend",BR.map(b=>`<option value="${esc(b)}"></option>`).join(""));
  fm.insertAdjacentHTML("beforeend",MO.map(m=>`<option value="${esc(m)}"></option>`).join(""));
  fb.value=BR.includes(vb)?vb:""; fm.value=MO.includes(vm)?vm:"";
  DB={L,base:d.base||"https://www.rcefoto.com",byU:new Map(L.map(l=>[l.u,l])),date:catDate(d.updated_at),upd:d.updated_at||""};
  filtSync();
}
/* attacchi: etichetta distinta dalla marca ("Fujifilm" marca, "Attacco X (Fujifilm)" attacco) */
const MLX={"Fujifilm X":"X (Fujifilm)","Fujifilm G (GFX)":"G – GFX (Fujifilm)","Hasselblad XCD":"XCD (Hasselblad)","Hasselblad H":"H (Hasselblad)","Sigma SA":"SA (Sigma)","Sigma SA (APS-C)":"SA APS-C (Sigma)"};
const ML=m=>MLX[m]||m;
function filtSync(){ // conteggi nei menu = intersezione con l'altro filtro; aggiorna la riga del catalogo
  const D=DB;if(!D)return; const b=$("fb").value,m=$("fm").value,cb={},cm={};let n=0;
  for(const l of D.L){if(!m||l.m===m)cb[l.b]=(cb[l.b]||0)+1;if(!b||l.b===b)cm[l.m]=(cm[l.m]||0)+1;if((!b||l.b===b)&&(!m||l.m===m))n++}
  for(const o of $("fb").options)if(o.value){const c=cb[o.value]||0;o.textContent=`${o.value} (${c})`;o.disabled=!c&&o.value!==b}
  for(const o of $("fm").options)if(o.value){const c=cm[o.value]||0;o.textContent=`Attacco ${ML(o.value)} (${c})`;o.disabled=!c&&o.value!==m}
  $("catN").textContent=!D.L.length?"Catalogo obiettivi non disponibile.":(b||m)?`${n} obiettivi${b?" "+b:""}${m?" con attacco "+ML(m):""}, su ${D.L.length} nel catalogo usato RCE Foto (aggiornato ${alD(D.date)}).`:`${D.L.length} obiettivi dal catalogo usato RCE Foto, aggiornato ${alD(D.date)}.`;const u=$("catUpd");if(u&&D.date)u.textContent=alD(D.date);
}
const lf=l=>l.f1===l.f2?`${nf(l.f1,0)} mm`:`${nf(l.f1,0)}–${nf(l.f2,0)} mm`;
const la=l=>(l.t?"T":"f/")+(l.a1===l.a2?nf(l.a1,1):`${nf(l.a1,1)}–${nf(l.a2,1)}`);

/* alias → formato, per frasi intere (più lunghe prima) */
const ALI=Object.entries(ALIAS).flatMap(([id,a])=>a.map(x=>[norm(x),id])).sort((a,b)=>b[0].length-a[0].length)
  .map(([a,id])=>[a,id,new RegExp(`(^|\\s)${a.replace(/[.*+?^${}()|[\]\\\/]/g,"\\$&")}(?=\\s|$)`)]);
const ALN=Object.fromEntries(Object.entries(ALIAS).map(([id,a])=>[id,a.map(norm)]));
const ALIWORDS=new Set(ALI.flatMap(([a])=>a.split(" ")));
function findFmt(q){ // q normalizzata, ritorna {id, rest}
  for(const [a,id,re] of ALI){if(q.includes(a)&&re.test(q))return{id,rest:q.replace(re," ").trim()}}
  return{id:null,rest:q};
}
/* ricerca obiettivi con punteggio: prefisso/parola, marca, numeri di focale e apertura */
function tokInfo(t){
  let m;
  if(m=t.match(/^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)(?:mm)?$/))return{t,r:[+m[1],+m[2]]};
  if(m=t.match(/^(?:f|t)(\d+(?:\.\d+)?)$/))return{t,ap:+m[1]};
  if(m=t.match(/^(\d+(?:\.\d+)?)(mm)?$/))return{t,n:+m[1],mm:!!m[2]};
  return{t};
}
const COLL=new Intl.Collator("it",{numeric:true,sensitivity:"base"});
const sortedL=D=>D.sorted||(D.sorted=[...D.L].sort((a,b)=>COLL.compare(a.n,b.n))); // preordinato una volta, nei momenti liberi
function searchLenses(q,brand,mount,fmtBoost,max){
  const D=getDB(); const toks=norm(q).replace(/(\d)\s*-\s*(\d)/g,"$1-$2").split(/\s+/).filter(x=>x&&x!=="mm"&&x!=="f").map(tokInfo);
  const out=[];
  for(const l of (toks.length?D.L:sortedL(D))){
    if(brand&&l.b!==brand)continue; if(mount&&l.m!==mount)continue;
    let sc=0,ok=true;
    for(const k of toks){
      let s=0;
      if(k.r){if(l.f1===k.r[0]&&l.f2===k.r[1])s=15;else if(l.f1<=k.r[0]&&l.f2>=k.r[1])s=3}
      else if(k.ap!=null){if(l.a1===k.ap)s=9;else if(l.a2===k.ap)s=6}
      else if(k.n!=null){
        if(l.f1===k.n&&l.f2===k.n)s=12;else if(l.f1===k.n||l.f2===k.n)s=8;else if(!k.mm&&(l.a1===k.n||l.a2===k.n))s=7;else if(k.mm&&l.f1<k.n&&l.f2>k.n)s=3;
      } else {
        if(l.bn===k.t)s=10;else if(l.bn.startsWith(k.t))s=7;
        else{for(const w of l.w){if(w===k.t){s=6;break}if(s<4&&w.startsWith(k.t))s=4}if(!s&&k.t.length>2&&l.h.includes(k.t))s=1.5}
      }
      if(!s){if(ALIWORDS.has(k.t))continue;ok=false;break}
      sc+=s;
    }
    if(!ok||(toks.length&&sc<=0))continue; // testo vuoto: valgono solo i filtri (fix v7)
    if(fmtBoost&&l.fmt===fmtBoost)sc+=3;
    out.push([sc-l.n.length/200,l]);
  }
  if(toks.length)out.sort((a,b)=>b[0]-a[0]); // testo vuoto: ordine alfabetico già dato dall'elenco preordinato
  return{total:out.length,top:out.slice(0,max).map(x=>x[1])};
}
/* espressioni rapide: "50 1.8 apsc", "35mm f2 m43", "24-70 2.8 gfx" */
function parseExpr(q){
  const n=norm(q).replace(/(\d)\s*-\s*(\d)/g,"$1-$2"); const {id,rest}=findFmt(n);
  let f1=null,f2=null,a=null,words=0;
  for(const t of rest.split(/\s+/).filter(Boolean)){
    const k=tokInfo(t);
    if(k.r&&f1==null){f1=k.r[0];f2=k.r[1]}
    else if(k.ap!=null&&a==null)a=k.ap;
    else if(k.n!=null){if(f1==null)f1=f2=k.n;else if(a==null)a=k.n}
    else if(t!=="mm"&&t!=="f"&&t!=="su"&&t!=="on"&&t!=="="&&t!=="a")words++;
  }
  if(f1==null&&a==null)return null;
  if(f1!=null&&(f1<1||f2>2400))return null; if(a!=null&&(a<.5||a>64))return null;
  return{f1,f2,a,id,words};
}

/* ---------- picker (card a sinistra) ---------- */
let pres=[],pact=-1;const PMAX=40;
function pSearch(){
  const r=searchLenses($("q").value,$("fb").value,$("fm").value,null,PMAX); pres=r.top;
  setH($("lres"),pres.length?pres.map((l,k)=>`<div class="opt" role="option" id="o${l.i}" data-i="${l.i}" aria-selected="${k===pact}">
     <span class="lgw">${logo(l.b,13)}</span><span class="t">${esc(l.n)}<small>Attacco ${esc(ML(l.m))}${l.fmt!=="ff"?" · "+FI[l.fmt].s:""}</small></span><span class="k">${lf(l)}<br>${la(l)}</span></div>`).join("")+
     (r.total>PMAX?`<div class="more">Altri ${r.total-PMAX} obiettivi: affina la ricerca o usa i filtri.</div>`:"")
     :`<div class="more">Nessun obiettivo trovato${$("fb").value||$("fm").value?" con questi filtri":""}.</div>`);
}
let praf=0;const pSched=()=>{if(!praf)praf=requestAnimationFrame(()=>{praf=0;pSearch()})};
function openList(o){const L=$("lres");if(L.hidden===!o&&!o)return;L.hidden=!o;$("q").setAttribute("aria-expanded",o);if(o){pact=-1;pSched()}}
$("q").addEventListener("focus",()=>openList(true));
$("q").addEventListener("input",()=>{pact=-1;openList(true)});
["fb","fm"].forEach(i=>{$(i).addEventListener("focus",getDB,{once:true});$(i).addEventListener("change",()=>{getDB();filtSync();pact=-1;if($("lres").hidden)openList(true);else pSched()})});
$("q").addEventListener("keydown",e=>{
  if($("lres").hidden)return; const n=pres.length; if(!n)return;
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();pact=(pact+(e.key==="ArrowDown"?1:-1)+n)%n;
    $("lres").querySelectorAll(".opt").forEach((o,k)=>o.setAttribute("aria-selected",k===pact));const o=$("lres").querySelectorAll(".opt")[pact];if(o){o.scrollIntoView({block:"nearest"});$("q").setAttribute("aria-activedescendant",o.id)}}
  else if(e.key==="Enter"&&pact>=0){e.preventDefault();pick(pres[pact])}
  else if(e.key==="Escape"){openList(false)}
});
$("lres").addEventListener("pointerdown",e=>e.preventDefault());
$("lres").addEventListener("click",e=>{const o=e.target.closest(".opt");if(o)pick(getDB().L[+o.dataset.i])});
document.addEventListener("click",e=>{if(!$("lres").hidden&&!e.target.closest(".pk"))openList(false)});

const apAt=(l,z)=>l.a1===l.a2||l.f1===l.f2?l.a1:l.a1+(l.a2-l.a1)*Math.log(z/l.f1)/Math.log(l.f2/l.f1);
function pick(l,z,restore){
  S.lens=l; S.zf=z!=null?Math.min(l.f2,Math.max(l.f1,z)):l.f1; openList(false); $("q").blur();
  S.sel=FI[l.fmt]?l.fmt:"ff"; // formato dall'attacco (X → APS-C Fuji, FE → full frame, M4/3, GFX…)
  setMode("rce");
  buildLensCard(); fillFromLens(); put(KL,JSON.stringify({u:l.u,z:S.zf})); invalidate();
  if(!restore){FL.done=[true,true,true];advance()} // focale, apertura e formato noti: niente "Avanti", subito il risultato
}
const lc=()=>{const l=S.lens;return l.fmt==="ff"?1:(FI[l.fmt]||FI.ff).c};
function fillFromLens(){const a=apAt(S.lens,S.zf);$("foc").value=nf(S.zf,1).replace(/\./g,"");$("ap").value=nf(a,1)} // valori reali dell'obiettivo
function buildLensCard(){
  const l=S.lens,zoom=l.f1!==l.f2;
  $("lsel").hidden=false;
  $("lsel").innerHTML=`<div class="top">${logo(l.b,13)}<div class="nm">${esc(l.n)}<small>Attacco ${esc(ML(l.m))} · ${lf(l)} · ${la(l)}${l.c?" · "+esc(l.c):""}${l.p?" · "+esc(l.p):""}</small></div><button class="x" type="button" id="lx" aria-label="Togli obiettivo">×</button></div>
   ${zoom?`<div class="zoom"><label for="zr"><span>Focale dello zoom</span><b id="zv"></b></label><input type="range" id="zr" min="${l.f1}" max="${l.f2}" step="${l.f2-l.f1>40?1:.5}" value="${S.zf}"></div>`:""}
   <p class="eqline" id="eql"></p>
   <a class="rce" href="${esc(getDB().base+l.u)}" target="_blank" rel="noopener noreferrer">Vedi su RCE Foto ↗</a>`;
  $("lx").onclick=()=>dropLens(true);
  const hz=$("hzr"); $("hZoom").hidden=!zoom;
  if(zoom){hz.min=l.f1;hz.max=l.f2;hz.step=l.f2-l.f1>40?1:.5;hz.value=S.zf;
    const zin=e=>{S.zf=+e.target.value;(e.target.id==="zr"?hz:$("zr")).value=S.zf;fillFromLens();put(KL,JSON.stringify({u:l.u,z:S.zf}));invalidate()};
    $("zr").addEventListener("input",zin); hz.oninput=zin}
}
function lensInfo(){ // chiamata dentro flush()
  const l=S.lens,f=FI[l.fmt]||FI.ff,c=lc(),zf=S.zf,a=apAt(l,zf),vr=l.a1!==l.a2&&l.f1!==l.f2;
  const zv=$("zv"); if(zv){setT(zv,`${nf(zf,0)} mm · f/${nf(a,1)}${vr?" ≈":""}`);setT($("hzv"),`${nf(zf,0)} mm · f/${nf(a,1)}${vr?" ≈":""}`)}
  setH($("eql"),(l.fmt==="ff"?`Obiettivo full frame: <b>${nf(zf,0)} mm f/${nf(a,1)}</b>, su full frame l'equivalente è uguale.`:
      `Obiettivo ${nf(zf,0)} mm f/${nf(a,1)} su ${esc(f.n)} ≈ <b>${nf(zf*c,0)} mm ${fe(a*c)}</b> equivalente full frame.`)+
      (vr?` <span class="approx">Apertura a ${nf(zf,0)} mm stimata tra f/${nf(l.a1,1)} e f/${nf(l.a2,1)} (approssimata).</span>`:""));
}

/* ---------- spotlight ---------- */
const SP=$("spot"),SQ=$("sq"),SL=$("sl");let sres=[],sact=0,sret=null,sraf=0,spOpen=false;
const isMac=/Mac|iPhone|iPad/.test(navigator.platform||navigator.userAgent);$("kbdK").textContent=isMac?"⌘K":"Ctrl K";
function spOpenFn(){
  if(spOpen)return; spOpen=true; sret=document.activeElement; getDB();
  SP.hidden=false;
  requestAnimationFrame(()=>SP.classList.add("on"));
  SQ.value=""; sact=0; spRender(); SQ.focus({preventScroll:true}); fitVV();
}
function spClose(){
  if(!spOpen)return; spOpen=false; SP.classList.remove("on");
  setTimeout(()=>{if(!spOpen)SP.hidden=true},reduce.matches?0:170);
  if(sret&&sret.focus)sret.focus({preventScroll:true});
}
function fitVV(){const v=window.visualViewport;if(v)SP.style.setProperty("--vvh",Math.round(v.height)+"px")}
if(window.visualViewport)visualViewport.addEventListener("resize",()=>{if(spOpen)fitVV()});
$("spotBtn").addEventListener("click",spOpenFn);
document.addEventListener("keydown",e=>{
  if((e.key==="k"||e.key==="K")&&(e.ctrlKey||e.metaKey)){e.preventDefault();spOpen?spClose():spOpenFn();return}
  if(e.key==="/"&&!spOpen){const t=e.target,tag=t&&t.tagName;if(tag==="INPUT"||tag==="TEXTAREA"||tag==="SELECT"||(t&&t.isContentEditable))return;e.preventDefault();spOpenFn()}
});
SP.addEventListener("click",e=>{if(e.target.closest("[data-close]"))spClose()});
SP.addEventListener("keydown",e=>{
  if(e.key==="Escape"){e.preventDefault();spClose();return}
  if(e.key==="Tab"){ // focus trap: input ↔ pulsante chiudi
    const f=[SQ,SP.querySelector(".spot-in .x")];const i=f.indexOf(document.activeElement);e.preventDefault();f[(i+(e.shiftKey?-1:1)+f.length)%f.length].focus();return}
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();if(!sres.length)return;sact=(sact+(e.key==="ArrowDown"?1:-1)+sres.length)%sres.length;spMark();return}
  if(e.key==="Enter"){e.preventDefault();if(sres[sact])spApply(sres[sact])}
});
SQ.addEventListener("input",()=>{sact=0;if(!sraf)sraf=requestAnimationFrame(()=>{sraf=0;spRender()})});
SL.addEventListener("pointerdown",e=>e.preventDefault());
let sScr=false;SL.addEventListener("scroll",()=>{sScr=SL.scrollTop>0},{passive:true});
/* la pagina sotto non scorre: blocchiamo la rotellina fuori dalla lista (al posto di overflow:hidden su <html>) */
SP.addEventListener("wheel",e=>{const inL=e.target.closest(".spot-l");if(!inL||SL.scrollHeight<=SL.clientHeight)e.preventDefault()},{passive:false});
SL.addEventListener("click",e=>{const o=e.target.closest(".so");if(o)spApply(sres[+o.dataset.k])});
SL.addEventListener("pointermove",e=>{const o=e.target.closest(".so");if(o&&+o.dataset.k!==sact){sact=+o.dataset.k;spMark(true)}});
function spMark(noScroll){
  let o=null;for(const sl of POOL){if(sl.kind!=="o"||sl.el.hidden)continue;const on=+sl.el.dataset.k===sact;if(on)o=sl.el;if((sl.el.getAttribute("aria-selected")==="true")!==on)sl.el.setAttribute("aria-selected",on)}if(o){SQ.setAttribute("aria-activedescendant",o.id);if(!noScroll)o.scrollIntoView({block:"nearest"})}else SQ.removeAttribute("aria-activedescendant");
}
const SMAX=30;
function spRender(){
  const q=SQ.value.trim(); const items=[];
  const L=num($("foc").value),A=num($("ap").value);
  const ex=q?parseExpr(q):null;
  const exItems=[];
  if(ex){
    const fid=ex.id||S.sel,f=FI[fid],ff1=ex.f1!=null?ex.f1:L,ff2=ex.f2!=null?ex.f2:ff1,a=ex.a!=null?ex.a:A;
    const rng=ff2!==ff1, fl=x=>nf(x,0);
    exItems.push({type:"x",f1:ff1,f2:ff2,a,fid, // valori reali dell'obiettivo → equivalente full frame (× crop)
      title:`${rng?fl(ff1)+"–"+fl(ff2):fl(ff1)} mm f/${nf(a,1)} su ${f.n}`,
      sub:`Equivalente full frame · inserisce ${fl(ff1)} mm f/${nf(a,1)} e sceglie ${f.s}${rng?" (si applica la focale "+fl(ff1)+" mm)":""}`,
      k:`<b>${rng?fl(ff1*f.c)+"–"+fl(ff2*f.c):fl(ff1*f.c)} mm ${fe(a*f.c)}</b> FF`});
  }
  const nq=norm(q);
  const fmts=F.filter(f=>!q||norm(f.n).includes(nq)||norm(f.s).includes(nq)||ALN[f.id].some(a=>a.startsWith(nq))||(ex&&ex.id===f.id&&!ex.f1&&!ex.a));
  const fmtItems=(q?fmts:F).map(f=>({type:"f",f,title:f.n,sub:`${nf(f.w)}×${nf(f.h)} mm · crop ${nf(f.c,2)}×${f.d?" · "+f.d:""}`,k:`${mm(L*f.c)} · ${fe(A*f.c)} FF`}));
  let lr={total:0,top:[]};
  if(q)lr=searchLenses(q,"","",ex&&ex.id,SMAX);
  const lensItems=lr.top.map(l=>({type:"l",l,title:l.n,sub:`Attacco ${ML(l.m)}${l.fmt!=="ff"?" · "+FI[l.fmt].s:""}`,k:`${lf(l)}<br>${la(l)}`}));
  const groups=[];
  const fq=q?findFmt(nq):{id:null};
  if(fq.id&&!fq.rest&&!ex)groups.push(["Formati",fmtItems]);
  if(ex&&(!ex.words||!lensItems.length))groups.push(["Calcolo",exItems]);
  if(lensItems.length)groups.push([`Obiettivi RCE Foto${lr.total>lensItems.length?` · ${lensItems.length} di ${lr.total}`:` · ${lr.total}`}`,lensItems]);
  if(ex&&ex.words&&lensItems.length)groups.push(["Calcolo",exItems]);
  if(fmtItems.length&&(!q||fmts.length<F.length)&&!(fq.id&&!fq.rest&&!ex))groups.push(["Formati",fmtItems]);
  /* righe riutilizzate (pool): niente innerHTML dell'intera lista a ogni tasto */
  const rows=[];sres=[];let k=0;
  for(const [g,its] of groups){rows.push({g});for(const it of its){if(k>=SMAX+exItems.length+F.length)break;rows.push({it,k});sres.push(it);k++}}
  while(POOL.length<rows.length)POOL.push(mkSlot());
  for(let i=0;i<POOL.length;i++){const sl=POOL[i],r=rows[i];
    if(!r){if(!sl.el.hidden)sl.el.hidden=true;continue}
    sl.el.hidden=false;
    if(r.g!=null){if(sl.kind!=="g"){sl.kind="g";sl.el.className="sg";sl.el.setAttribute("role","presentation");sl.el.removeAttribute("id");sl.el.removeAttribute("aria-selected");sl.ic.style.display=sl.k.style.display="none"}setT(sl.tt,r.g);setT(sl.sb,"");continue}
    if(sl.kind!=="o"){sl.kind="o";sl.el.className="so";sl.el.setAttribute("role","option");sl.ic.style.display=sl.k.style.display=""}
    const it=r.it; sl.el.id="so"+r.k; sl.el.dataset.k=r.k;
    const ic=it.type==="l"?"l:"+it.l.b:it.type==="x"?"x":"f:"+it.f.id;
    if(sl.icK!==ic){sl.icK=ic;sl.ic.innerHTML=it.type==="l"?logo(it.l.b,12):it.type==="x"?`<span class="calc">=</span>`:`<span class="fmtic" style="width:${Math.round(10+it.f.w*.45)}px;height:${Math.round(8+it.f.h*.45)}px"></span>`}
    setT(sl.tt,it.title); setT(sl.sb,it.sub); setH(sl.k,it.k);
  }
  SE.hidden=!!sres.length;
  if(sScr){sScr=false;SL.scrollTop=0} spMark(true);
}
const POOL=[],SE=document.createElement("div");SE.className="spot-e";SE.textContent="Nessun risultato. Prova “50 1.8 apsc”, “sigma 35”, “gfx”.";
function mkSlot(){const el=document.createElement("div");el.innerHTML='<span class="lgw"></span><span class="t"><span></span><small></small></span><span class="k"></span>';
  SL.insertBefore(el,SE.parentNode===SL?SE:null);if(SE.parentNode!==SL)SL.appendChild(SE);
  return{el,ic:el.children[0],tt:el.children[1].firstChild,sb:el.children[1].lastChild,k:el.children[2],kind:null,icK:null}}
function spApply(it){
  if(it.type==="l"){spClose();pick(it.l);return}
  if(it.type==="f"){spClose();choose(it.f.id);FL.done[2]=true;advance();return}
  const f=FI[it.fid];
  if(S.lens)dropLens(false);
  $("foc").value=nf(it.f1,1).replace(/\./g,"");$("ap").value=nf(it.a,1); // valori reali, il risultato moltiplica
  S.sel=it.fid; setMode("mm"); spClose(); FL.done=[true,true,true]; advance(); invalidate();
}


/* ---------- ghiera orizzontale (barilotto visto di lato) ---------- */
/* serie standard a terzi di stop; ogni scatto = BS px di traslazione della striscia (SVG disegnato una volta) */
const STOPS=[0.7,0.8,0.9,1,1.1,1.2,1.4,1.6,1.8,2,2.2,2.5,2.8,3.2,3.5,4,4.5,5,5.6,6.3,7.1,8,9,10,11,13,14,16,18,20,22,25,29,32];
const BS=@@BS@@,BPAD=@@BPAD@@,RG=$("ring"),RR=$("ringRot"),KS="equivFF.suono",NS=STOPS.length;
const nearStop=N=>{let b=0,bd=1e9;for(let i=0;i<NS;i++){const d=Math.abs(Math.log(N/STOPS[i]));if(d<bd){bd=d;b=i}}return b};
let rIdx=nearStop(num($("ap").value)||2),rPos=rIdx,rA=null,rDrag=null,rRaf=0,rPend=null,wAcc=0,cw=0;
let snd=get(KS)!=="0";$("snd").setAttribute("aria-pressed",snd);
$("snd").onclick=()=>{snd=!snd;$("snd").setAttribute("aria-pressed",snd);put(KS,snd?"1":"0");if(snd){audioInit();tick(true)}};
const rSet=(p,mode)=>{rPos=p;RR.classList.toggle("snap",mode==="snap");RR.classList.toggle("slide",mode==="slide");RR.style.transform=`translate3d(${(cw/2-BPAD-p*BS).toFixed(1)}px,0,0)`};
/* larghezza del contenitore letta dal ResizeObserver (nessuna lettura di layout nel percorso dell'input) */
new ResizeObserver(es=>{const w=es[es.length-1].contentRect.width;if(w&&w!==cw){cw=w;rSet(rPos)}}).observe(RG);
/* clic generato una volta (Web Audio, nessuna rete), suonato solo sugli scatti */
let AC=null,TB=null,tLast=0;
function audioInit(){
  if(AC)return true; if(!snd||reduce.matches)return false; const C=window.AudioContext||window.webkitAudioContext; if(!C)return false;
  try{AC=new C();const n=Math.round(AC.sampleRate*.018);TB=AC.createBuffer(1,n,AC.sampleRate);const d=TB.getChannelData(0);
    for(let i=0;i<n;i++){const t=i/AC.sampleRate;d[i]=(Math.random()*2-1)*.55*Math.exp(-t*420)+Math.sin(2*Math.PI*3100*t)*.45*Math.exp(-t*260)}}catch(e){AC=null;return false}
  return true;
}
function tick(force){
  if(!snd||reduce.matches||!AC)return;
  const now=performance.now();if(!force&&now-tLast<28)return;tLast=now;
  try{if(AC.state==="suspended")AC.resume();const s=AC.createBufferSource(),g=AC.createGain();g.gain.value=.22;s.buffer=TB;s.connect(g);g.connect(AC.destination);s.start()}catch(e){}
}
function rApply(i,sound){
  i=Math.max(0,Math.min(NS-1,i)); if(i===rIdx&&rA===STOPS[i])return; rIdx=i;
  const v=STOPS[i]; rA=v; $("ap").value=nf(v,1); if(sound)tick(); invalidate();
}
function ringSync(A){ // da flush(): apertura digitata → la ghiera scorre al terzo di stop più vicino, il campo resta esatto
  const v=isNaN(A)?null:A;
  if(v!==rA){rA=v;if(v!=null&&!rDrag){const i=nearStop(Math.min(32,Math.max(.7,v)));rIdx=i;rSet(i,reduce.matches?null:"slide")}}
  const st=STOPS[rIdx],ex=v!=null&&Math.abs(v-st)>1e-6;
  RG.setAttribute("aria-valuenow",v==null?st:v); RG.setAttribute("aria-valuetext",v==null?"–":`f/${nf(v,1)}`);
  setT($("ringS"),ex?`Ghiera ≈ f/${nf(st,1)} (valore digitato: f/${nf(v,2)})`:`Ghiera: f/${nf(st,1)}`);
}
RG.addEventListener("pointerdown",e=>{
  if(e.button!==0)return; if(e.pointerType==="mouse")e.preventDefault();
  rDrag={x:e.clientX,id:e.pointerId}; RG.setPointerCapture(e.pointerId); RG.classList.add("drag"); RG.focus({preventScroll:true}); rSet(rPos); audioInit();
});
RG.addEventListener("pointermove",e=>{if(!rDrag||e.pointerId!==rDrag.id)return;rPend=e;if(!rRaf)rRaf=requestAnimationFrame(rFrame)});
function rFrame(){ // al massimo un aggiornamento per frame: solo transform
  rRaf=0;const e=rPend;if(!e||!rDrag)return;
  const dx=e.clientX-rDrag.x;rDrag.x=e.clientX;
  const np=Math.max(-.45,Math.min(NS-1+.45,rPos-dx/BS)); rSet(np);
  const i=Math.round(Math.max(0,Math.min(NS-1,np))); if(i!==rIdx)rApply(i,true);
}
function rEnd(e){if(!rDrag||(e&&e.pointerId!==rDrag.id))return;rDrag=null;RG.classList.remove("drag");if(rRaf){cancelAnimationFrame(rRaf);rRaf=0;rFrame()}rSet(rIdx,reduce.matches?null:"snap")}
RG.addEventListener("pointerup",rEnd);RG.addEventListener("pointercancel",rEnd);RG.addEventListener("lostpointercapture",rEnd);
function rStep(n){const i=Math.max(0,Math.min(NS-1,rIdx+n));if(i===rIdx)return;rApply(i,true);rSet(i,reduce.matches?null:"snap")}
RG.addEventListener("pointerenter",()=>{if(snd&&!reduce.matches&&!AC)idle(audioInit,{timeout:800})});
let lastScroll=-1e9;addEventListener("scroll",()=>{lastScroll=performance.now()},{passive:true});
RG.addEventListener("wheel",e=>{
  if(performance.now()-lastScroll<450&&document.activeElement!==RG)return; // la pagina sta scorrendo: non catturiamo la rotellina
  e.preventDefault(); const k=e.deltaMode===1?33:e.deltaMode===2?400:1, dx=e.deltaX*k, dy=e.deltaY*k;
  wAcc+=Math.abs(dx)>Math.abs(dy)?dx:dy; const n=Math.trunc(wAcc/50); if(n){wAcc-=n*50;rStep(Math.sign(n))}
},{passive:false});
RG.addEventListener("keydown",e=>{
  const k=e.key,m={ArrowUp:1,ArrowRight:1,ArrowDown:-1,ArrowLeft:-1,PageUp:3,PageDown:-3}[k];
  if(m||k==="Home"||k==="End")audioInit();
  if(m){e.preventDefault();rStep(m)}else if(k==="Home"){e.preventDefault();rStep(-99)}else if(k==="End"){e.preventDefault();rStep(99)}
});

/* ---------- flusso a passi: obiettivo → apertura → formato → risultato ---------- */
const KF="equivFF.flow",STEPS=[$("st1"),$("st2"),$("st3")],FL={done:[false,false,false],cur:0,ready:false};
try{const s=JSON.parse(get(KF)||"null");if(s&&Array.isArray(s.done)&&s.done.length===3)FL.done=s.done.map(Boolean)}catch(e){}
FL.cur=FL.done.indexOf(false);FL.ready=FL.cur<0;
function saveFlow(){put(KF,JSON.stringify({done:FL.done}))}
let pCur=null,pReady=null;
function renderFlow(scroll){
  if(FL.cur===pCur&&FL.ready===pReady)scroll=false; pCur=FL.cur; pReady=FL.ready;
  STEPS.forEach((el,i)=>{const st=i===FL.cur?"current":FL.done[i]?"done":"locked";
    if(el.dataset.state!==st){el.dataset.state=st;el.querySelector(".num").textContent=st==="done"?"✓":String(i+1);el.setAttribute("aria-current",st==="current"?"step":"false")}});
  ["w1","w2","w3"].forEach((id,i)=>$(id).classList.toggle("ok",FL.done[i]));
  document.body.classList.toggle("ready",FL.ready);
  if(scroll){const t=FL.cur>=0?STEPS[FL.cur]:$("results");
    if(matchMedia("(max-width:959px)").matches||FL.cur>=0)requestAnimationFrame(()=>{const r=t.getBoundingClientRect();if(r.top<70||r.top>innerHeight*.6)t.scrollIntoView({block:"start",behavior:reduce.matches?"auto":"smooth"})})}
}
function advance(){const n=FL.done.indexOf(false);FL.cur=n;if(n<0)FL.ready=true;saveFlow();renderFlow(true)}
function complete(i){FL.done[i]=true;let n=-1;for(let k=i+1;k<3&&n<0;k++)if(!FL.done[k])n=k;for(let k=0;k<i&&n<0;k++)if(!FL.done[k])n=k;
  FL.cur=n;if(n<0)FL.ready=true;saveFlow();renderFlow(true)}
function openStep(i){if(i>0&&!FL.done.slice(0,i).every(Boolean))return;FL.cur=i;renderFlow(true)}
$("steps").addEventListener("click",e=>{const b=e.target.closest("[data-edit]");const h=e.target.closest(".sh");
  if(b){openStep(+b.dataset.edit);return} if(h){const s=h.parentNode;if(s.dataset.state==="done")openStep(+s.dataset.step)}});
$("n1").onclick=()=>complete(0);$("n2").onclick=()=>complete(1);$("n3").onclick=()=>complete(2);
$("again").onclick=()=>{FL.done=[false,false,false];FL.cur=0;FL.ready=false;saveFlow();renderFlow(true)};
/* passo 1: catalogo oppure focale in mm */
function setMode(m){const sg=$("seg");if(sg.dataset.m===m)return;sg.dataset.m=m;$("tabR").setAttribute("aria-selected",m==="rce");$("tabM").setAttribute("aria-selected",m==="mm");$("paneR").hidden=m!=="rce";$("paneM").hidden=m!=="mm"}
$("seg").addEventListener("click",e=>{const b=e.target.closest("[data-m]");if(b&&b.tagName==="BUTTON"){setMode(b.dataset.m);if(b.dataset.m==="mm")$("foc").focus({preventScroll:true})}});
let lastSum="";
function flowSync(L,A,f){ // dentro flush(): riassunti dei passi e pulsanti
  const l=S.lens;
  setT($("sum1"),l?`${l.n}${l.f1!==l.f2?" a "+nf(S.zf,0)+" mm":""}`:isNaN(L)?"–":mm(L));
  setT($("sum2"),isNaN(A)?"–":fs(A));
  setT($("sum3"),f.n);
  $("n1").disabled=!(L>0); $("n2").disabled=!(A>0); setT($("n3"),`Mostra il risultato su ${f.s} →`);
  setT($("hIn"),`${l?l.n+" · ":"Obiettivo "}${mm(L)} ${fs(A)} su ${f.s} · equivalente full frame:`);
  setT($("apN"),l?(l.fmt!=="ff"?`${l.n}: apertura massima f/${nf(apAt(l,S.zf),1)} (su ${(FI[l.fmt]||FI.ff).s} ≈ ${fe(apAt(l,S.zf)*lc())} equivalente full frame).`:`${l.n}: apertura massima f/${nf(apAt(l,S.zf),1)}.`):"");
}
/* ---------- v8: catalogo aggiornato dal server (stessa origine, /obiettivi/lenses.json) ----------
   Elenco incorporato subito; poi una GET a lenses.json (che sul server può avviare l'aggiornamento in background).
   Se il server risponde X-Lenses-State: updating, ricontrolla con calma (dopo 6 s, poi 12, 18… fino a 60 s, max 20 volte,
   solo con la pagina visibile) e sostituisce l'elenco in memoria quando updated_at cambia. Server statico o offline: nulla. */
let liveTag=null,livePolls=0,liveWasUpd=false;
function liveStart(){if(/^https?:$/.test(location.protocol))liveFetch()}
function catStatus(k){const u=$("catU");
  if(k==="upd"){u.className="note catu";u.innerHTML="<i></i>Aggiornamento del catalogo RCE in corso… intanto puoi usare l'elenco attuale.";u.hidden=false}
  else if(k==="err"){u.className="note catu";u.innerHTML=`<i style="animation:none;background:var(--mut)"></i>RCE Foto non risponde ora: resta l'elenco aggiornato ${esc(alD(DB.date))}.`;u.hidden=false}
  else if(k==="done"){u.className="note catu ok";u.innerHTML=`<i></i>Catalogo aggiornato ${esc(alD(DB.date))}: ${DB.L.length} obiettivi.`;u.hidden=false}
  else u.hidden=true}
function liveLater(ms){setTimeout(()=>{if(document.hidden)document.addEventListener("visibilitychange",()=>liveFetch(),{once:true});else liveFetch()},ms)}
async function liveFetch(){
  let st=null,changed=false;
  try{
    const r=await fetch("lenses.json",{cache:"no-cache",credentials:"same-origin"});
    st=r.headers.get("X-Lenses-State"); const et=r.headers.get("ETag");
    if(r.ok&&(!et||et!==liveTag)){liveTag=et;changed=await liveApply(await r.json())}
    else if(r.body)r.body.cancel().catch(()=>{});
  }catch(e){return} // http.server senza lenses.json, rete assente, JSON rotto: resta l'elenco incorporato
  if(st==="updating"){liveWasUpd=true;catStatus("upd");if(livePolls++<20)liveLater(Math.min(60000,6000*livePolls));return}
  if(liveWasUpd){liveWasUpd=false;catStatus(changed?"done":st==="error"?"err":"")}
}
function liveApply(d){ // indicizza a blocchi nei momenti liberi, poi scambia l'elenco in memoria
  if(!d||!Array.isArray(d.lenses)||d.lenses.length<100)return Promise.resolve(false);
  const cur=getDB(),tn=Date.parse(d.updated_at),tc=Date.parse(cur.upd);
  if(d.updated_at===cur.upd&&d.lenses.length===cur.L.length)return Promise.resolve(false);
  if(!isNaN(tn)&&!isNaN(tc)&&tn<tc)return Promise.resolve(false); // l'elenco incorporato è più recente
  const L=d.lenses;let k=0;
  return new Promise(res=>idle(function step(dl){
    const t0=performance.now(); while(k<L.length&&performance.now()-t0<6){dbIndex(L[k],k);k++}
    if(k<L.length)return idle(step,{timeout:1500});
    dbSet(d,L);
    if(S.lens){const n=DB.byU.get(S.lens.u);if(n)S.lens=n}
    if(!$("lres").hidden)pSched(); if(!SP.hidden)spRender();
    invalidate(); idle(()=>sortedL(DB),{timeout:2500}); res(true);
  },{timeout:1500}));
}
/* ---------- avvio ---------- */
{let s=null;try{s=JSON.parse(get(KI)||"null")}catch(e){} if(s&&!get(KL))setMode("mm")}
renderFlow(false); invalidate();
const idle=window.requestIdleCallback||(cb=>setTimeout(cb,200));
function dbRestore(){const D=getDB();try{const s=JSON.parse(get(KL)||"null");if(s&&s.u){const l=D.byU.get(s.u);if(l)pick(l,s.z,true)}}catch(e){}}
idle(function step(dl){
  if(DB)return;
  if(!DBP){dbParse();return idle(step,{timeout:1500})}
  const L=DBP.L,t0=performance.now(); // indice a blocchi da ~6 ms
  while(DBP.k<L.length&&performance.now()-t0<6&&(!dl||!dl.timeRemaining||dl.timeRemaining()>1||dl.didTimeout)){dbIndex(L[DBP.k],DBP.k);DBP.k++}
  if(DBP.k<L.length)return idle(step,{timeout:1500});
  dbRestore();
  liveStart();
  idle(()=>sortedL(getDB()),{timeout:2500});
  idle(()=>{while(POOL.length<SMAX+F.length+4)POOL.push(mkSlot());SQ.value="";spRender()},{timeout:3000}); // spotlight pronta: il primo Ctrl+K non crea DOM
},{timeout:1500});
</script>
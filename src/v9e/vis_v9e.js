window.visGENRES=@@GENRES@@;
/* ---- v9d: foto obiettivo, salta apertura, link RCE, carosello generi, loghi case ---- */
const visCAM={
  "1in":{label:"Fotocamere con sensore 1″",brands:["Sony","Canon","Panasonic"]},
  "m43":{label:"Fotocamere con sensore M4/3",brands:["OM System","Olympus","Panasonic"]},
  "apsc-canon":{label:"Fotocamere con sensore APS-C",brands:["Canon"]},
  "apsc-fuji":{label:"Fotocamere con sensore APS-C",brands:["Fujifilm","Sony","Nikon","Pentax"]},
  "ff":{label:"Fotocamere con sensore Full frame",brands:["Sony","Nikon","Canon","Panasonic","Leica"]},
  "gfx":{label:"Fotocamere con sensore medio formato 44×33",brands:["Fujifilm","Hasselblad"]},
  "h6d":{label:"Fotocamere con sensore medio formato 53×40",brands:["Hasselblad"]},
  "6x6":{label:"Fotocamere con sensore 6×6 pellicola",brands:[],text:"Medio formato pellicola 6×6 (Hasselblad V)."}
};
let visLogoFilter=null;
let visCar={i:0,ready:false,nx:0,ny:0,drag:false,sx:0,dx:0};

function visApText(l){
  if(!l)return "";
  const a=apAt(l,S.zf), vr=l.a1!==l.a2&&l.f1!==l.f2;
  const pref=l.t?"T/":"f/";
  return pref+nf(a,1)+(vr?" ≈":"");
}
function visLensShell(box){
  /* Colonna contenuto (titolo, ×, «Vedi su RCE Foto») distinta dalla foto. */
  if(!box||box.querySelector(".lsel-body"))return;
  const body=document.createElement("div");
  body.className="lsel-body";
  const nodes=[...box.childNodes];
  for(const n of nodes){
    if(n.nodeType===1&&n.classList&&n.classList.contains("lsel-ph"))continue;
    body.appendChild(n);
  }
  box.insertBefore(body, box.firstChild);
}
function visLensPhoto(){
  const box=$("lsel"); if(!box)return;
  visLensShell(box);
  const old=box.querySelector(".lsel-ph");
  const l=S.lens;
  const src=l&&l.img?String(l.img):"";
  if(!l||!src){if(old)old.remove();box.classList.remove("has-ph");return}
  let fig=old;
  if(!fig){
    fig=document.createElement("figure");
    fig.className="lsel-ph";
    fig.innerHTML=`<img alt="" width="200" height="200" loading="lazy" decoding="async">`;
    box.appendChild(fig);
  }
  const im=fig.querySelector("img");
  im.alt=l.n||"Obiettivo selezionato";
  im.onerror=()=>{fig.remove();box.classList.remove("has-ph")};
  im.onload=()=>box.classList.add("has-ph");
  if(im.getAttribute("src")!==src)im.src=src;
  box.classList.add("has-ph");
}
function visRceLink(ready){
  const a=$("qRce"); if(!a)return;
  const l=S.lens;
  if(ready&&l&&l.u){
    const base=(getDB()&&getDB().base)||"https://www.rcefoto.com";
    a.href=base+l.u;
    a.hidden=false;
    a.setAttribute("target","_blank");
    a.setAttribute("rel","noopener noreferrer");
    a.setAttribute("aria-label","Vedi su RCE Foto (si apre in una nuova scheda)");
  }else{
    a.removeAttribute("href");
    a.hidden=true;
    a.removeAttribute("aria-label");
  }
}
function visLogoSvg(b,h=13){
  const L=LOGO[b]; if(!L)return `<span class="qlogo-txt">${esc(b)}</span>`;
  return `<svg class="lg" viewBox="${L.vb}" style="height:${h}px;width:${(h*L.ar).toFixed(1)}px;max-height:${h}px" aria-hidden="true" focusable="false"><use href="#lg-${L.id}"/></svg>`;
}
function visLogos(f,ready){
  const lab=$("qLogoLab"), box=$("qLogos");
  if(!box)return;
  if(!ready||!f){
    if(lab){setT(lab,"");lab.hidden=true}
    setH(box,"");
    return;
  }
  const cam=visCAM[f.id]||{label:"Fotocamere con questo sensore",brands:f.br||[],text:""};
  if(lab){setT(lab,cam.label);lab.hidden=false}
  if(cam.text&&!(cam.brands&&cam.brands.length)){
    setH(box,`<p class="qlogo-text">${esc(cam.text)}</p>`);
    return;
  }
  const fmtName=cam.label.replace(/^Fotocamere con sensore\s+/i,"");
  setH(box,(cam.brands||[]).map(b=>{
    const has=LOGO[b];
    return `<button type="button" class="qlogo" data-brand="${esc(b)}" data-fmt="${esc(f.id)}" aria-label="Mostra obiettivi ${esc(b)} per ${esc(fmtName)}">${visLogoSvg(b,13)}</button>`;
  }).join(""));
  if(!box._v9d){
    box._v9d=1;
    box.addEventListener("click",e=>{
      const b=e.target.closest(".qlogo"); if(!b)return;
      e.preventDefault(); e.stopPropagation();
      visOpenBrand(b.dataset.brand,b.dataset.fmt);
    });
  }
}
function visOpenBrand(brand,fmt){
  try{getDB()}catch(e){}
  const mounts=[];
  try{
    const D=getDB();
    if(D)for(const l of D.L)if(l.b===brand&&l.fmt===fmt){if(!mounts.includes(l.m))mounts.push(l.m)}
  }catch(e){}
  visLogoFilter={brand,fmt,mounts};
  try{setMode("rce")}catch(e){}
  const fb=$("fb"), fm=$("fm");
  if(fb){fb.value=brand; fb.dispatchEvent(new Event("change",{bubbles:true}))}
  if(fm){
    if(mounts.length===1){fm.value=mounts[0]; fm.dispatchEvent(new Event("change",{bubbles:true}))}
    else {fm.value=""; fm.dispatchEvent(new Event("change",{bubbles:true}))}
  }
  const qel=$("q"); if(qel){qel.value=""; qel.dispatchEvent(new Event("input",{bubbles:true}))}
  visOpen(0);
  try{if(typeof filtSync==="function")filtSync()}catch(e){}
  try{openList(true)}catch(e){}
  try{pSched()}catch(e){}
  const band=$("calcolatore"); if(band)band.scrollIntoView({block:"start",behavior:(window.reduce&&reduce.matches)?"auto":"smooth"});
}
function visLensUi(){
  const lock=!!S.lens;
  document.body.classList.toggle("rce-ap-lock",lock);
  const ed=$("ed1"), hint=$("apLockHint"), n1=$("n1"), vb2=$("vb2");
  if(ed){
    ed.setAttribute("aria-disabled",lock?"true":"false");
    if(lock){ed.setAttribute("aria-describedby","apLockHint");ed.setAttribute("title","Apertura dall'obiettivo, non modificabile")}
    else{ed.removeAttribute("aria-describedby");ed.removeAttribute("title")}
  }
  if(hint)hint.hidden=!lock;
  if(n1)setT(n1, lock?"Avanti: formato del sensore →":"Avanti: apertura →");
  if(lock&&vb2&&S.lens){
    const t=visApText(S.lens);
    setT(vb2,t); vb2.removeAttribute("data-empty");
  }
  visRceLink(!!FL.ready);
  visLensPhoto();
}

/* carosello generi: i puntini NON cambiano il formato */
function visCarGo(i,user){
  const G=window.visGENRES||[];
  if(!G.length)return;
  const n=G.length;
  i=((i%n)+n)%n;
  visCar.i=i;
  const track=$("hfTrack");
  if(track){
    const reduced=typeof reduce!=="undefined"&&reduce.matches;
    track.style.transition=(!user||reduced)?"none":"transform .32s ease";
    track.style.transform=`translateX(${-i*100}%)`;
  }
  visCarLazy(i);
  const genre=$("hfGenre"); if(genre)setT(genre,G[i].label);
  const cred=$("hfCred");
  if(cred){
    const c=G[i];
    const txt=c.credit||[c.author,c.license,c.source].filter(Boolean).join(" · ");
    setT(cred,txt||"");
    cred.hidden=!txt;
  }
  document.querySelectorAll("#hfDots .hdot").forEach((b,k)=>{
    const on=k===i;
    b.setAttribute("aria-current",on?"true":"false");
    b.setAttribute("aria-pressed",on?"true":"false");
    if(on)b.setAttribute("tabindex","0"); else b.setAttribute("tabindex","-1");
  });
  const prev=$("hfPrev"), next=$("hfNext");
  if(prev)prev.disabled=false;
  if(next)next.disabled=false;
  const car=$("hfCar");
  if(car)car.setAttribute("aria-label",`Foto ${i+1} di ${n}: ${G[i].label}`);
}
function visCarLazy(i){
  const G=window.visGENRES||[];
  document.querySelectorAll("#hfTrack .hf-slide img").forEach((im,k)=>{
    const near=Math.abs(k-i)<=1||k===0;
    if(near&&G[k]&&G[k].src){
      if(im.getAttribute("src")!==G[k].src){im.src=G[k].src; try{im.decode&&im.decode().catch(()=>{})}catch(e){}}
    }else if(!near){
      /* lascia src già caricato: evita flash; decodifica solo i vicini alla prima visita */
    }
  });
}
function visCarInit(){
  if(visCar.ready)return;
  const G=window.visGENRES||[];
  const track=$("hfTrack"), dots=$("hfDots");
  if(!track||!G.length)return;
  visCar.ready=true;
  track.innerHTML=G.map((g,k)=>`<div class="hf-slide" data-i="${k}" role="group" aria-label="Foto ${k+1} di ${G.length}: ${esc(g.label)}"><img alt="${esc(g.label)}" width="1000" height="625" decoding="async" ${k===0||k===1?`src="${g.src}"`:""} draggable="false"></div>`).join("");
  if(dots){
    dots.setAttribute("role","tablist");
    dots.setAttribute("aria-label","Scegli il genere della foto");
    dots.innerHTML=G.map((g,k)=>`<button type="button" class="hdot" role="tab" aria-label="Foto ${k+1} di ${G.length}: ${esc(g.label)}" aria-current="${k===0?"true":"false"}" aria-pressed="${k===0?"true":"false"}" data-i="${k}"></button>`).join("");
    dots.onclick=e=>{
      const b=e.target.closest(".hdot"); if(!b)return;
      e.preventDefault(); e.stopPropagation();
      visCarGo(+b.dataset.i,true);
    };
  }
  const prev=$("hfPrev"), next=$("hfNext");
  if(prev)prev.onclick=()=>visCarGo(visCar.i-1,true);
  if(next)next.onclick=()=>visCarGo(visCar.i+1,true);
  const view=$("hfView")||$("hfStage");
  if(view){
    view.addEventListener("pointerdown",e=>{
      if(e.button!=null&&e.button!==0)return;
      visCar.drag=true; visCar.sx=e.clientX; visCar.dx=0;
      try{view.setPointerCapture(e.pointerId)}catch(err){}
    });
    view.addEventListener("pointermove",e=>{
      if(!visCar.drag)return;
      visCar.dx=e.clientX-visCar.sx;
      const trackEl=$("hfTrack"); if(!trackEl)return;
      const w=view.clientWidth||1;
      trackEl.style.transition="none";
      trackEl.style.transform=`translateX(${-visCar.i*100+(visCar.dx/w)*100}%)`;
    });
    const end=e=>{
      if(!visCar.drag)return; visCar.drag=false;
      const w=view.clientWidth||1, th=Math.max(40,w*.18);
      if(visCar.dx<-th)visCarGo(visCar.i+1,true);
      else if(visCar.dx>th)visCarGo(visCar.i-1,true);
      else visCarGo(visCar.i,true);
    };
    view.addEventListener("pointerup",end);
    view.addEventListener("pointercancel",end);
  }
  const car=$("hfCar")||$("hfStage");
  if(car&&!car._kb){
    car._kb=1;
    car.addEventListener("keydown",e=>{
      if(e.key==="ArrowLeft"){e.preventDefault();visCarGo(visCar.i-1,true)}
      else if(e.key==="ArrowRight"){e.preventDefault();visCarGo(visCar.i+1,true)}
      else if(e.key==="Home"){e.preventDefault();visCarGo(0,true)}
      else if(e.key==="End"){e.preventDefault();visCarGo((window.visGENRES||[]).length-1,true)}
    });
  }
  visCarGo(0,false);
}

/* avvolgimenti: motori intatti */
(function visV9dWrap(){
  visFirstUnset=function(){return S.lens?(!FL.done[0]?0:!FL.done[2]?2:0):(!FL.done[0]?0:!FL.done[1]?1:!FL.done[2]?2:0)};
  const _visOpen=visOpen;
  visOpen=function(i){
    if(i===3||i==="res"){
      const r=_visOpen(3);
      requestAnimationFrame(()=>{try{const inp=$("mpIn");if(inp)inp.focus({preventScroll:false})}catch(e){}});
      return r;
    }
    if(S.lens&&i===1)i=2;
    return _visOpen(i);
  };
  const _build=buildLensCard;
  buildLensCard=function(){_build.apply(this,arguments);visLensPhoto();visLensUi()};
  const _drop=dropLens;
  dropLens=function(resetFmt){_drop(resetFmt);visLogoFilter=null;visLensUi();visRceLink(false)};
  const _setMode=setMode;
  setMode=function(m){
    const going=m==="mm"&&S.lens;
    _setMode(m);
    if(going){try{dropLens(false)}catch(e){}}
    visLensUi();
  };
  const _sl=searchLenses;
  searchLenses=function(q,brand,mount,fmtBoost,max){
    if(!visLogoFilter)return _sl(q,brand,mount,fmtBoost,max);
    const B=visLogoFilter.brand,fmt=visLogoFilter.fmt,mounts=visLogoFilter.mounts||[];
    const m=(mounts.length===1)?mounts[0]:(mount||"");
    const all=_sl(q,B,m,fmt,10000);
    const ok=l=>l.b===B&&l.fmt===fmt&&(!mounts.length||mounts.includes(l.m));
    const top=(all.top||[]).filter(ok);
    const cap=max==null?40:max;
    return {total:top.length, top:top.slice(0,cap)};
  };
  const _os=openStep;
  openStep=function(i){if(S.lens&&(i===1||i==="1"))return visOpen(2);return _os.apply(this,arguments)};
  const _fb=[$("fb"),$("fm")];
  _fb.forEach(el=>{if(!el)return;el.addEventListener("change",()=>{
    /* se l'utente cambia a mano i filtri, lascia visLogoFilter finché marca corrisponde; se toglie la marca, cancella */
    if(visLogoFilter&&$("fb")&&$("fb").value!==visLogoFilter.brand)visLogoFilter=null;
  })});
  if(!visV9dWrap._ed){
    visV9dWrap._ed=1;
    const ed=$("ed1");
    if(ed)ed.addEventListener("click",e=>{if(S.lens){e.preventDefault();e.stopPropagation()}},true);
    const n1=$("n1");
    if(n1)n1.addEventListener("click",()=>{if(S.lens)requestAnimationFrame(()=>visOpen(2))});
    const againBtn=$("again");
    if(againBtn)againBtn.addEventListener("click",()=>{
      try{if(S.lens)dropLens(true)}catch(e){}
      visLogoFilter=null;
      visLensUi();
    });

    const ed3=$("ed3");
    if(ed3&&!ed3._v9d){ed3._v9d=1;ed3.addEventListener("click",e=>{
      e.preventDefault();e.stopPropagation();
      if(visPop.i===3){visClose(false);return}
      visOpen(3);
    });}

  }
  const _vs=visSync;
  visSync=function(f,selCh){
    _vs(f,selCh);
    visLensUi();
    visLogos(f,!!FL.ready);
    visCarInit();
    visMPSync();
    visRPRender();
  };
  const _vh=visHome;
  visHome=function(f){
    _vh(f);
    /* visHome originale ancora riempie #qLogos con f.br e #hfDots coi formati: li sostituiamo */
    visLogos(f,!!FL.ready);
    visRceLink(!!FL.ready);
    /* non lasciare che i puntini originali (formati) restino */
    const dots=$("hfDots");
    if(dots&&dots.dataset.fmtDots){delete dots.dataset.fmtDots}
    visCarInit();
  };
})();

/* ---- v9d: tema sole/luna, risoluzione facoltativa, potere risolvente ---- */
window.visRPData=@@RPJSON@@;
window.visRPGuide=@@RPGUIDE@@;
const visMPKey="equivFF.mp";
const visMPPreset={
  "1in":[20],
  "m43":[16,20,25],
  "apsc-canon":[24,32],
  "apsc-fuji":[16,24,26,40],
  "ff":[24,33,45,50,61],
  "gfx":[51,102],
  "h6d":[50,100],
  "6x6":[]
};

function visThemeSaved(){
  try{
    let t=localStorage.getItem("equivFF.theme");
    if(t==="system"){localStorage.removeItem("equivFF.theme");t=null}
    return (t==="light"||t==="dark")?t:null;
  }catch(e){return null}
}
function visThemeNow(){
  const s=visThemeSaved();
  if(s)return s;
  return matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";
}
function visThemeSync(){
  const b=$("themeBtn"); if(!b)return;
  const now=visThemeNow(), dark=now==="dark";
  b.setAttribute("aria-label", dark?"Passa al tema chiaro":"Passa al tema scuro");
  b.setAttribute("aria-pressed", dark?"true":"false");
  b.setAttribute("data-theme-now", now);
}
function visThemeToggle(){
  const next=visThemeNow()==="dark"?"light":"dark";
  try{localStorage.setItem("equivFF.theme",next)}catch(e){}
  document.documentElement.setAttribute("data-theme",next);
  visThemeSync();
}
(function visThemeInit(){
  visThemeSync();
  const b=$("themeBtn");
  if(b&&!b._v9d){
    b._v9d=1;
    b.addEventListener("click",e=>{e.preventDefault();visThemeToggle()});
  }
  try{
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change",()=>{
      if(!visThemeSaved())visThemeSync();
    });
  }catch(e){}
})();

function visMPGet(){
  try{
    const v=localStorage.getItem(visMPKey);
    if(!v)return null;
    const n=parseFloat(String(v).replace(",","."));
    return (n>=1&&n<=400)?n:null;
  }catch(e){return null}
}
function visMPSet(n){
  try{
    if(n==null||n==="")localStorage.removeItem(visMPKey);
    else{
      const v=parseFloat(String(n).replace(",","."));
      if(!(v>=1&&v<=400))return;
      localStorage.setItem(visMPKey,String(v));
    }
  }catch(e){}
  visMPSync();
  visRPRender();
}
function visMPSync(){
  const n=visMPGet(), vb=$("vb4"), inp=$("mpIn");
  if(vb){
    if(n!=null){setT(vb, nf(n, n%1?1:0)+" MP"); vb.removeAttribute("data-empty")}
    else{setT(vb,"Facoltativa"); vb.setAttribute("data-empty","")}
  }
  if(inp&&document.activeElement!==inp)inp.value=n!=null?String(n).replace(".",","):"";
  const box=$("mpPresets"), f=FI[S.sel];
  if(box){
    const list=(f&&visMPPreset[f.id])||[];
    if(!box._built||box.dataset.fmt!==(f&&f.id)||box.dataset.mp!==String(n)){
      box.dataset.fmt=f?f.id:"";
      box.dataset.mp=String(n);
      box.innerHTML=list.map(p=>{
        const on=n!=null&&Math.abs(n-p)<1e-6;
        return `<button type="button" class="mp-p" data-mp="${p}" aria-pressed="${on?"true":"false"}">${p} MP</button>`;
      }).join("");
      if(!box._on){
        box._on=1;
        box.addEventListener("click",e=>{
          const b=e.target.closest(".mp-p"); if(!b)return;
          visMPSet(+b.dataset.mp);
        });
      }
    }
  }
}
function visMPInit(){
  if(visMPInit._ok)return; visMPInit._ok=true;
  visMPSync();
  const ok=$("mpOk"), cl=$("mpClear"), inp=$("mpIn");
  if(ok)ok.addEventListener("click",()=>{
    const v=inp?inp.value:"";
    const n=parseFloat(String(v).replace(",","."));
    if(v&&n>=1&&n<=400)visMPSet(n);
    visClose(false);
  });
  if(cl)cl.addEventListener("click",()=>{visMPSet(null);visClose(false)});
  if(inp)inp.addEventListener("keydown",e=>{
    if(e.key==="Enter"){e.preventDefault();if(ok)ok.click()}
  });
  /* Ricomincia NON azzera la risoluzione (preferenza, come il formato) */
}
visMPInit();

function visPitch(f, mp){
  if(!f||!mp||mp<=0)return null;
  const w=f.w, h=f.h;
  const pitchUm=Math.sqrt((w*h)/mp);
  const pxPerMm2=(mp*1e6)/(w*h);
  return {pitchUm, pxPerMm2, w, h};
}
function visRPNorm(s){
  return String(s||"").toLowerCase()
    .normalize("NFKD").replace(/[\u0300-\u036f]/g,"")
    .replace(/[×x]/g,"x").replace(/[–—]/g,"-")
    .replace(/[^a-z0-9]+/g," ").trim().replace(/\s+/g," ");
}
function visRPFind(lens){
  const D=window.visRPData||{};
  const entries=D.entries||[];
  if(!lens||!entries.length)return null;
  const u=lens.u||"";
  if(u){
    for(const e of entries){
      const us=e.rce_urls||e.urls||[];
      if(us.some(x=>x===u||String(x).endsWith(u)))return e;
    }
  }
  const n=visRPNorm(lens.n);
  const full=visRPNorm((lens.b||"")+" "+(lens.n||""));
  for(const e of entries){
    const names=[e.canonical_name].concat(e.aliases||[], e.names||[], e.name||[], e.n||[]);
    if(names.some(x=>{const k=visRPNorm(x);return k&&(k===n||k===full)}))return e;
  }
  return null;
}
function visRPDateIt(s){
  if(!s)return "";
  const mesi=["gennaio","febbraio","marzo","aprile","maggio","giugno","luglio","agosto","settembre","ottobre","novembre","dicembre"];
  const m=String(s).match(/(\d{4})-(\d{2})-(\d{2})/);
  if(m){
    const d=parseInt(m[3],10), mo=parseInt(m[2],10), y=m[1];
    if(mo>=1&&mo<=12)return d+" "+mesi[mo-1]+" "+y;
  }
  if(/^\d{4}$/.test(String(s).trim())) return String(s).trim();
  try{
    const dt=new Date(s);
    if(!isNaN(dt) && /\d{4}-\d{2}/.test(String(s)))return dt.getDate()+" "+mesi[dt.getMonth()]+" "+dt.getFullYear();
  }catch(e){}
  return String(s);
}
function visRPSrc(ids){
  const D=window.visRPData||{};
  const list=D.sources||[];
  const by={};
  for(const s of list) by[s.id]=s;
  return (ids||[]).map(id=>by[id]).filter(Boolean);
}
function visRPEvaluate(entry, format_id, mp){
  /* Port fedele di logic.py evaluate(): niente giudizi inventati. */
  const APSC=new Set(["apsc-fuji","apsc-canon"]);
  const GFX=new Set(["gfx"]);
  const FF=new Set(["ff"]);
  const FUJI_MIN=40, FUJI_MAX=45, GF_MAX=102, HB_MAX=100, NK_MAX=45.7;
  const PMPIX_ADATTO=0.85, PMPIX_AL_LIMITE=0.60, PMPIX_TOL=0.05;
  const f=FI[S.sel];
  const sensor=visPitch(f, mp);
  if(sensor&&f)sensor.format_name=f.s||format_id;
  const res=(level, explanation, source_ids, claims_used)=>({
    level, explanation, source_ids:[...new Set(source_ids||[])], claims_used:claims_used||[], sensor
  });
  if(mp==null||mp<=0){
    return res("dato_non_disponibile",
      "La risoluzione del sensore non è stata impostata. Senza MP non si esprime un giudizio.");
  }
  if(!entry){
    return res("dato_non_disponibile",
      "Per questo obiettivo non c'è una voce nella tabella del potere risolvente. Non esistono, tra le fonti ammesse e verificate, dichiarazioni utilizzabili. Nessuna stima viene proposta al posto del dato.");
  }
  const claims=entry.claims||[];

  const listClaims=claims.filter(c=>c.type==="fujifilm_xf_40mp_list");
  if(listClaims.length&&APSC.has(format_id)){
    const c=listClaims[0];
    const src=c.source_ids||[];
    if(c.value==="listed"){
      if(mp<=FUJI_MAX){
        const msg=mp>=FUJI_MIN
          ?"L'ottica figura nell'elenco ufficiale Fujifilm delle XF con potere risolvente da 40 MP da bordo a bordo alla massima apertura (sensori X-H2 / X-T5 da 40,2 MP). Il formato scelto è APS-C e la risoluzione rientra nella classe 40-45 MP coperta da quell'elenco."
          :"L'ottica figura nell'elenco ufficiale Fujifilm per i sensori APS-C da 40,2 MP. La risoluzione scelta è inferiore a 40 MP: si considera adatta a fortiori (regola di lettura dichiarata: il caso più esigente è già coperto dalla fonte). Non è una misura aggiuntiva.";
        return res("adatto", msg, src, [c]);
      }
      return res("dato_non_disponibile",
        "L'ottica è nell'elenco ufficiale per i 40,2 MP (X-H2/X-T5), ma Fujifilm non ha dichiarato la stessa prestazione per un APS-C oltre 45 MP. Il fatto dell'elenco 40 MP resta visibile; il giudizio su questa risoluzione più alta non viene esteso.",
        src, [c]);
    }
    if(c.value==="not_listed"){
      return res("non_in_elenco_ufficiale",
        "L'ottica non figura nell'elenco ufficiale Fujifilm delle XF con potere risolvente da 40 MP da bordo a bordo alla massima apertura. Fujifilm precisa che tutti gli obiettivi X-mount si possono usare su X-H2 e X-T5, e che anche le ottiche non elencate permettono di sperimentare il miglioramento di risoluzione del sensore da 40 MP. L'assenza dall'elenco non equivale a «non adatto».",
        src, [c]);
    }
  }

  const design=claims.filter(c=>c.type==="manufacturer_design_resolution");
  if(design.length){
    const gf=design.filter(c=>String(c.value||"").startsWith("designed_for_over_100mp"));
    if(gf.length&&GFX.has(format_id)){
      const src=gf.flatMap(c=>c.source_ids||[]);
      if(mp<=GF_MAX){
        return res("adatto",
          "Fujifilm dichiara che le ottiche della linea GF sono progettate per risoluzioni superiori a 100 megapixel (e, in una pagina di prodotto, «resolves sensors over 100MP»; su GF32-64 è citato un insieme da 102 MP con GFX100S). Il formato scelto è il medio formato 44×33 e la risoluzione ("+String(mp).replace(".",",")+" MP) non supera i 102 MP coperti da queste fonti.",
          src, gf);
      }
      return res("dato_non_disponibile",
        "Le dichiarazioni Fujifilm sulla linea GF coprono risoluzioni superiori a 100 MP e il sistema da 102 MP. Non c'è una fonte per un sensore GFX da "+String(mp).replace(".",",")+" MP, oltre quel tetto.",
        src, gf);
    }
    const hb=design.filter(c=>c.value==="designed_for_100mp");
    if(hb.length&&GFX.has(format_id)){
      const src=hb.flatMap(c=>c.source_ids||[]);
      if(mp<=HB_MAX){
        return res("adatto",
          "Hasselblad, sulla pagina ufficiale di questa ottica XCD, dichiara che soddisfa i requisiti di risoluzione di un sensore da 100 milioni di pixel (formato 44×33, come X2D 100C). La risoluzione scelta non supera i 100 MP.",
          src, hb);
      }
      return res("dato_non_disponibile",
        "La dichiarazione Hasselblad è riferita a un sensore da 100 megapixel. Non viene estesa a "+String(mp).replace(".",",")+" MP.",
        src, hb);
    }
    const nk=design.filter(c=>c.value==="resolving_power_for_45_7mp");
    if(nk.length&&FF.has(format_id)){
      const src=nk.flatMap(c=>c.source_ids||[]);
      if(mp<=NK_MAX+0.3){
        return res("adatto",
          "Il comunicato ufficiale Nikon del 14 febbraio 2019 attribuisce a questa ottica (NIKKOR Z 24-70mm f/2.8 S, non la versione II) un potere risolvente che sfrutta il potenziale di fotocamere come la Z 7 da 45,7 MP effettivi. Il formato è full frame e la risoluzione scelta non supera quel valore.",
          src, nk);
      }
      return res("dato_non_disponibile",
        "La dichiarazione Nikon è riferita a 45,7 MP (Z 7). Non viene estesa a "+String(mp).replace(".",",")+" MP.",
        src, nk);
    }
  }

  const pm=claims.filter(c=>c.type==="dxomark_pmix");
  if(pm.length){
    /* Solo se la voce ha un P-MPix misurato sulla combinazione obiettivo+corpo, con corpo nello stesso formato e MP vicini. In v1.0.0 non ci sono voci. */
    for(const c of pm){
      const body=c.body||{};
      const bodyFmt=body.format||c.format_id;
      const bodyMp=body.megapixels||c.body_mp;
      const pmix=c.value!=null?Number(c.value):(c.pmix!=null?Number(c.pmix):NaN);
      if(!bodyFmt||bodyFmt!==format_id)continue;
      if(!(bodyMp>0)||Math.abs(bodyMp-mp)/bodyMp>PMPIX_TOL)continue;
      if(!(pmix>=0))continue;
      const ratio=pmix/bodyMp;
      let level, band;
      if(ratio>=PMPIX_ADATTO){level="adatto";band=`P-MPix ${pmix} su ${body.name||"corpo di prova"} da ${bodyMp} MP (rapporto ${(ratio*100).toFixed(0)}% ≥ 85%)`;}
      else if(ratio>=PMPIX_AL_LIMITE){level="al_limite";band=`P-MPix ${pmix} su ${body.name||"corpo di prova"} da ${bodyMp} MP (rapporto ${(ratio*100).toFixed(0)}%, fascia 60%-85%)`;}
      else {level="non_adatto";band=`P-MPix ${pmix} su ${body.name||"corpo di prova"} da ${bodyMp} MP (rapporto ${(ratio*100).toFixed(0)}% < 60%)`;}
      const r=res(level,
        "Secondo la misura DxOMark citata, "+band+". La soglia è una regola di lettura dichiarata, applicata solo alla combinazione obiettivo+corpo della fonte, non una stima su altri corpi.",
        c.source_ids||[], [c]);
      r.pmix=pmix;
      return r;
    }
  }

  if(claims.length){
    const types=[...new Set(claims.map(c=>c.type||"?"))].sort().join(", ");
    return res("dato_non_disponibile",
      "Esiste almeno una fonte su questa ottica, ma non si applica al formato o alla risoluzione scelti (tipi di affermazione: "+types+"). Il dato non viene trasferito a un sensore diverso da quello della fonte.",
      [], claims);
  }
  return res("dato_non_disponibile",
    "Per questo obiettivo non c'è una fonte citata utilizzabile. Nessuna stima viene proposta al posto del dato.");
}
function visRPLabel(lv){
  return lv==="adatto"?"Adatto"
    :lv==="al_limite"?"Al limite"
    :lv==="non_adatto"?"Non adatto"
    :lv==="non_in_elenco_ufficiale"?"Non figura nell'elenco ufficiale"
    :"Dato non disponibile";
}
function visRPRender(){
  visMPInit();
  const card=$("rpCard"); if(!card)return;
  const mp=visMPGet(), f=FI[S.sel], lens=S.lens;
  if(mp==null){card.hidden=true;card.removeAttribute("data-level");return}
  card.hidden=false;
  const sensorEl=$("rpSensor"), lvl=$("rpLevel"), txt=$("rpTxt"), src=$("rpSrc"), log=$("rpLogic");
  function showSensor(pitch){
    if(!sensorEl)return;
    if(pitch&&f){
      setT(sensorEl, `Sul ${f.s} a ${nf(mp, mp%1?1:0)} MP il passo dei pixel è di ${nf(pitch.pitchUm,2)} µm (circa ${nf(pitch.pxPerMm2,0)} pixel/mm²), calcolato da formato e megapixel che hai indicato, non da una misura sull'obiettivo.`);
      sensorEl.hidden=false;
    }else{setT(sensorEl,"");sensorEl.hidden=true}
  }

  if(!lens){
    card.setAttribute("data-level","nd");
    if(lvl)setT(lvl,"Serve un obiettivo dal catalogo");
    if(txt)setT(txt,"Per confrontare il potere risolvente con una fonte citata serve un obiettivo scelto dal catalogo RCE Foto. Con la sola focale in millimetri non associamo un giudizio.");
    if(src){setT(src,"");src.hidden=true}
    if(log){setT(log,"");log.hidden=true}
    showSensor(visPitch(f,mp));
    return;
  }
  const entry=visRPFind(lens);
  const info=visRPEvaluate(entry, f&&f.id, mp);
  const lv=info.level||"dato_non_disponibile";
  const isNd=lv==="dato_non_disponibile"||lv==="nd"||lv==="non_disponibile";
  card.setAttribute("data-level", isNd?"nd":lv);
  if(lvl)setT(lvl, visRPLabel(lv));
  showSensor(info.sensor||visPitch(f,mp));
  if(txt)setT(txt, info.explanation||"");
  /* Fonti: solo quelle usate dal giudizio, con URL e data. P-MPix solo se nella fonte. */
  if(src){
    const bits=[];
    const sources=visRPSrc(info.source_ids);
    for(const so of sources){
      const name=so.title||so.name||so.id;
      const url=so.url||"";
      const date=so.consulted||so.source_date||so.date||"";
      let piece=name&&url
        ?`Fonte: <a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(name)} (si apre in una nuova scheda)</a>`
        :(name?"Fonte: "+esc(name):"");
      if(date) piece+=(piece?" · ":"")+"consultata il "+esc(visRPDateIt(date));
      if(so.publisher) piece+=(piece?" · ":"")+esc(so.publisher);
      if(piece) bits.push(piece);
    }
    if(info.pmix!=null) bits.push("P-MPix dichiarati dalla fonte: "+esc(String(info.pmix)));
    src.innerHTML=bits.join("<br>");
    src.hidden=!bits.length;
  }
  /* #rpLogic non mostra i testi interni della tabella (levels, note per sviluppatori). */
  if(log){setT(log,"");log.hidden=true}
}

function visUpdDates(){
  const ph=$("updPh"), rp=$("updRp");
  const D=window.visRPData||{};
  if(rp){
    if(D.updated_at){rp.textContent="; potere risolvente: "+visRPDateIt(D.updated_at); rp.hidden=false}
    else {rp.textContent="";}
  }
  /* foto: da update-status.json se disponibile, stessa origine */
  if(ph && /^https?:$/.test(location.protocol)){
    fetch("update-status.json",{cache:"no-cache",credentials:"same-origin"}).then(r=>r.ok?r.json():null).then(d=>{
      if(!d)return;
      if(d.photos&&d.photos.updated_at&&ph){
        const dt=d.photos.updated_at;
        ph.textContent="; foto obiettivi: "+(typeof alD==="function"?alD(new Date(dt)):dt);
      }
      if(d.resolving&&d.resolving.updated_at&&rp&&!((window.visRPData||{}).updated_at)){
        rp.textContent="; potere risolvente: "+d.resolving.updated_at;
      }
    }).catch(()=>{});
  }
}

/* guida completa: va nella sezione #guida-potere-risolvente, non nella card di riassunto */
(function visGuideRP(){
  const body=$("guideRPBody");
  const html=window.visRPGuide;
  if(!body||typeof html!=="string"||html.length<40)return;
  const t=document.createElement("div");
  t.innerHTML=html;
  const first=t.querySelector("h1,h2,h3,h4");
  if(first&&/potere risolvente/i.test(first.textContent||"")) first.remove();
  body.innerHTML=t.innerHTML;
})();

visUpdDates();
/* primo render se già ready */
try{visRPRender()}catch(e){}

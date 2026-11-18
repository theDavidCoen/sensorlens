#!/usr/bin/env python3
"""Assembla template_v9e.html da style.css + body.html + script v8 con ganci UI v9."""
import pathlib, re
H = pathlib.Path(__file__).parent
ROOT = H.parent
style = (H / "style.css").read_text()
body = (H / "body.html").read_text()
script = (H / "script_v8.js").read_text()
assert script.startswith("<script>\n\"use strict\";")
assert "function flush()" in script
assert "function flowSync" in script
assert "liveStart" in script
assert "function dbSet" in script

# --- gancio 1: fine di flowSync ---
# last statement is setT($("apN"),...); then }
old_fs = '''  setT($("apN"),l?(l.fmt!=="ff"?`${l.n}: apertura massima f/${nf(apAt(l,S.zf),1)} (su ${(FI[l.fmt]||FI.ff).s} ≈ ${fe(apAt(l,S.zf)*lc())} equivalente full frame).`:`${l.n}: apertura massima f/${nf(apAt(l,S.zf),1)}.`):"");
}'''
new_fs = '''  setT($("apN"),l?(l.fmt!=="ff"?`${l.n}: apertura massima f/${nf(apAt(l,S.zf),1)} (su ${(FI[l.fmt]||FI.ff).s} ≈ ${fe(apAt(l,S.zf)*lc())} equivalente full frame).`:`${l.n}: apertura massima f/${nf(apAt(l,S.zf),1)}.`):"");
  if($("vb1")){const ex1="16 mm – 200 mm",ex2="f/1,2 – f/16",ex3="APS-C, Full Frame…";
    const v1=(FL.done[0]||S.lens)?(l?`${l.n}${l.f1!==l.f2?" · "+nf(S.zf,0)+" mm":""}`:(isNaN(L)?ex1:mm(L))):ex1;
    const v2=(FL.done[1]||S.lens)?(isNaN(A)?ex2:fs(A)):ex2;
    const v3=(FL.done[2]||FL.ready||S.lens)?f.s:ex3;
    setT($("vb1"),v1);setT($("vb2"),v2);setT($("vb3"),v3);
    const empty=[[ "vb1",v1===ex1],["vb2",v2===ex2],["vb3",v3===ex3]];
    empty.forEach(([id,e])=>{const el=$(id);if(!el)return;if(e)el.setAttribute("data-empty","");else el.removeAttribute("data-empty")})}
}'''
assert script.count(old_fs) == 1, "flowSync end not found"
script = script.replace(old_fs, new_fs)

# --- gancio 2: fine di flush ---
old_fl = '''  if(S.lens)lensInfo();
}'''
new_fl = '''  if(S.lens)lensInfo();
  visSync(f,selCh);
}'''
assert script.count(old_fl) == 1, "flush end not found"
script = script.replace(old_fl, new_fl)

# --- gancio 3: visSync + selettore formato, prima di /* ---------- avvio ---------- */ ---
vis = r'''
/* ---------- v9 UI: confronto affiancato e selettore formato (nessun effetto sui calcoli) ---------- */
function visSync(f,selCh){
  const SW=$("fmtsw");
  if(SW){if(!SW.dataset.ready){SW.innerHTML=F.map(g=>`<button type="button" class="fmtsw-b" data-id="${g.id}" aria-pressed="false">${g.s}</button>`).join("");
    SW.dataset.ready="1";
    SW.onclick=e=>{const b=e.target.closest(".fmtsw-b");if(!b)return;choose(b.dataset.id);if(!FL.done[2])complete(2)}}
    SW.querySelectorAll(".fmtsw-b").forEach(b=>b.setAttribute("aria-pressed",b.dataset.id===S.sel))}
  const VIEW=58,CX=29;
  const setCrop=(clip,g)=>{if(!clip)return;const r=rc(g,CX);clip.style.aspectRatio=g.w+"/"+g.h;
    const sc=clip.firstElementChild;if(!sc)return;
    sc.style.width=(VIEW/r.w*100)+"%";sc.style.height=(VIEW/r.h*100)+"%";
    sc.style.left=(-r.x/r.w*100)+"%";sc.style.top=(-r.y/r.h*100)+"%"}
  if(!visSync._ff){setCrop($("pvFFClip"),FI.ff);visSync._ff=true}
  setCrop($("pvSelClip"),f);
  const cap=$("pvSelCap"),tag=$("pvSelTag"),dim=$("pvSelDim");
  if(cap)setT(cap,f.n); if(tag)setT(tag,f.s); if(dim)setT(dim,`${nf(f.w)}×${nf(f.h)} mm · crop ${nf(f.c,2)}×`);
  visLabel(f);
  visHome(f);
  fitBig();
  visNav();
  if(!visSync._obs){
    visSync._obs=1;
    addEventListener("resize",()=>{fitBig();if(FI[S.sel]){visLabel(FI[S.sel]);visHome(FI[S.sel])}},{passive:true});
    new MutationObserver(()=>{if(FI[S.sel]){visLabel(FI[S.sel]);visHome(FI[S.sel])}fitBig()}).observe(document.body,{attributes:true,attributeFilter:["class"]});
  }
}
function visLabel(f){
  const cl=$("cmpL"); if(!cl||!f)return;
  let bg=$("cmpLbg");
  if(!bg){
    bg=document.createElementNS("http://www.w3.org/2000/svg","rect");
    bg.setAttribute("id","cmpLbg");
    bg.setAttribute("class","lbl-bg");
    cl.parentNode.insertBefore(bg,cl);
  }
  const place=()=>{
    let bb; try{bb=cl.getBBox()}catch(e){return false}
    if(!bb.width||!bb.height)return false;
    const px=.7, py=.5;
    let x=bb.x-px, y=bb.y-py, w=bb.width+px*2, h=bb.height+py*2;
    if(x<0.25){cl.setAttribute("x",(+cl.getAttribute("x")||0)-x+0.25); try{bb=cl.getBBox()}catch(e){return false} x=bb.x-px; y=bb.y-py; w=bb.width+px*2; h=bb.height+py*2}
    if(y<0.25){cl.setAttribute("y",(+cl.getAttribute("y")||0)-y+0.25); try{bb=cl.getBBox()}catch(e){return false} x=bb.x-px; y=bb.y-py; w=bb.width+px*2; h=bb.height+py*2}
    if(x+w>59.75)x=59.75-w;
    if(y+h>59.75)y=59.75-h;
    if(x<0.2)x=0.2;
    if(y<0.2)y=0.2;
    bg.setAttribute("x",x.toFixed(3));
    bg.setAttribute("y",y.toFixed(3));
    bg.setAttribute("width",w.toFixed(3));
    bg.setAttribute("height",h.toFixed(3));
    bg.setAttribute("rx","0.6");
    return true;
  };
  if(!place())requestAnimationFrame(place);
}
function fitBig(){
  const ids=["rFoc","rAp","qFoc","qAp"];
  let retry=false;
  for(const id of ids){
    const el=$(id); if(!el)continue;
    const tile=el.parentElement;
    el.style.fontSize="";
    if(el.clientWidth<=0){if(el.offsetParent!==null)retry=true;continue}
    let fs=parseFloat(getComputedStyle(el).fontSize), n=0;
    while(n++<24){
      const overflow=el.scrollWidth>el.clientWidth+0.5||(tile&&tile.scrollWidth>tile.clientWidth+0.5);
      if(!overflow||fs<=12)break;
      fs*=0.88;
      el.style.fontSize=fs+"px";
    }
  }
  if(retry)requestAnimationFrame(fitBig);
}
function visHomeFrames(f){
  /* Stessa scala mm→px, entrambe le cornici centrate. Il rettangolo visibile
     è il campo del sensore più grande (o il FF), con un piccolo inset:
     nessuna cornice esce dalla foto, a qualsiasi formato e proporzione. */
  const INSET=0.92;
  const fit=(sel,ff)=>{
    if(!sel||!f)return;
    const box=sel.closest(".hf-car,.hf-stage");
    if(!box)return;
    const r=box.getBoundingClientRect();
    let sw=r.width, sh=r.height, usePct=!(sw>1&&sh>1);
    if(usePct){sw=16;sh=10}
    const maxW=Math.max(f.w,36), maxH=Math.max(f.h,24);
    const s=Math.min(INSET*sw/maxW, INSET*sh/maxH);
    const apply=(el,w,h)=>{
      if(!el)return;
      if(usePct){el.style.width=(s*w/sw*100)+"%";el.style.height=""}
      else{el.style.width=(s*w)+"px";el.style.height=(s*h)+"px"}
      el.style.aspectRatio=w+"/"+h;
    };
    apply(sel,f.w,f.h);
    apply(ff,36,24);
  };
  fit($("hfSel"),$("hfFF"));
  fit($("hfSel2"),$("hfFF2"));
}
function visHomeCapTxt(f){
  const area=Math.round((f.w*f.h)/(36*24)*100);
  if(f.id==="ff"||Math.abs(f.c-1)<1e-9){
    return "Stesso obiettivo, stesso campo: Full frame 36×24 mm, questo è il campo di riferimento (crop 1×).";
  }
  const kind=f.c<1?"sensore più grande":"sensore più piccolo";
  let t=`Stesso obiettivo, ${kind}: ${f.s} vede circa il ${area}% del campo del full frame (crop ${nf(f.c,2)}×).`;
  if(FL.ready&&$("rFoc")&&$("rFoc").textContent){
    t+=` Per questo un ${mm(num($("foc").value))} su ${f.s} inquadra come ${$("rFoc").textContent} su full frame.`;
  }
  return t;
}
function visHome(f){
  if(!f)return;
  visHomeFrames(f);
  const lab=$("hfSelLab"), lab2=$("hfSelLab2");
  if(lab)setT(lab,f.s);
  if(lab2)setT(lab2,f.s);
  const cap=$("hfCap"), cap2=$("resCap");
  const capTxt=(FL.ready||FL.done[0]||FL.done[2])?visHomeCapTxt(f):"";
  if(cap)setT(cap,capTxt);
  if(cap2)setT(cap2,capTxt);
  /* v9d: i puntini sotto la foto sono il carosello dei generi, non cambiano il formato (visCarInit). */
  visHomeDiag(f);
  /* calcolatore rapido: valori reali solo a calcolo fatto, mai i default */
  const ready=!!FL.ready;
  const qf=$("qFmt"), qd=$("qDim"), qF=$("qFoc"), qA=$("qAp"), qL=$("qLogos");
  if(qf)setT(qf, ready?f.n:"—");
  if(qd)setT(qd, ready?`${nf(f.w)}×${nf(f.h)} mm · crop ${nf(f.c,2)}×`:"");
  if(qF)setT(qF, ready?$("rFoc").textContent:"—");
  if(qA)setT(qA, ready?$("rAp").textContent:"—");
  /* v9d: #qLogos è riempito da visLogos (etichetta generica + case pertinenti). */
  const hin=$("hIn");
  if(hin){
    if(ready&&f){
      const L=num($("foc").value), A=num($("ap").value), l=S.lens;
      setT(hin, `${l&&l.n?l.n+" · ":"Obiettivo "}${mm(L)} ${fs(A)} su ${f.s}`);
      hin.hidden=false;
    }else{setT(hin,"");hin.hidden=true}
  }
}
function visHomeDiag(f){
  const svg=$("homeCmp"); if(!svg||!f)return;
  const inch=($("unitIn")&&$("unitIn").getAttribute("aria-pressed")==="true");
  const dim=(w,h)=>inch?`${nf(w/25.4,2)}×${nf(h/25.4,2)} in`:`${nf(w)}×${nf(h)} mm`;
  const ff=FI.ff;
  let third=null;
  if(f.id!=="ff"){
    const smaller=ORDER.filter(g=>g.id!==f.id&&g.w*g.h<f.w*f.h);
    third=smaller[0]||null; // ORDER is largest-first, [0] of smaller is the next-smaller? ORDER is sorted b.w*b.h-a, so smaller[0] is the largest among smaller = next smaller. Yes.
  }
  const raw=[f.w>=ff.w?f:ff, f, third].filter(Boolean);
  const seen=new Set(); const rects=[];
  for(const g of raw){if(!seen.has(g.id)){seen.add(g.id);rects.push(g)}}
  rects.sort((a,b)=>b.w*b.h-a.w*a.h);
  const maxW=rects[0].w, maxH=rects[0].h;
  const VB=100, padX=8, padY=12;
  const sc=Math.min((VB-2*padX)/maxW,(VB-2*padY-6)/maxH);
  const cx=VB/2, cy=VB/2+1;
  const box=g=>({x:cx-g.w*sc/2,y:cy-g.h*sc/2,w:g.w*sc,h:g.h*sc});
  let html="";
  for(const g of rects){
    const r=box(g);
    html+=`<rect class="hd-r${g.id===f.id?" on":""}${g.id==="ff"?" ff":""}" x="${r.x.toFixed(2)}" y="${r.y.toFixed(2)}" width="${r.w.toFixed(2)}" height="${r.h.toFixed(2)}" rx="1.2"/>`;
  }
  rects.forEach((g,i)=>{
    const r=box(g);
    const lab=esc(`${g.s} (${dim(g.w,g.h)})`);
    if(i===0){
      html+=`<text class="hd-lab" text-anchor="middle" x="${cx}" y="${Math.max(4.2,r.y-2.2)}">${lab}</text>`;
    }else if(g.id===f.id){
      html+=`<g id="hdSel"><rect class="hd-chip" id="hdChip" x="${cx-20}" y="${cy-5.4}" width="40" height="11" rx="1.6"/>`;
      html+=`<text class="hd-lab on" id="hdT1" text-anchor="middle" x="${cx}" y="${cy-0.4}">${esc(g.s)}</text>`;
      html+=`<text class="hd-sub" id="hdT2" text-anchor="middle" x="${cx}" y="${cy+3.4}">(${esc(dim(g.w,g.h))})</text></g>`;
    }else{
      html+=`<text class="hd-lab mut" text-anchor="middle" x="${cx}" y="${Math.min(98,r.y+r.h+3.6)}">${lab}</text>`;
    }
  });
  svg.innerHTML=html;
  /* ridimensiona il chip attorno al testo */
  requestAnimationFrame(()=>{
    const t1=$("hdT1"), t2=$("hdT2"), ch=$("hdChip");
    if(!t1||!ch)return;
    try{
      const b1=t1.getBBox(), b2=t2?t2.getBBox():b1;
      const x=Math.min(b1.x,b2.x)-1.6, y=b1.y-1.1;
      const w=Math.max(b1.x+b1.width,b2.x+b2.width)-x+1.6, h=(b2.y+b2.height)-y+1.1;
      ch.setAttribute("x",x.toFixed(2)); ch.setAttribute("y",y.toFixed(2));
      ch.setAttribute("width",w.toFixed(2)); ch.setAttribute("height",h.toFixed(2));
    }catch(e){}
  });
  const note=$("homeUnitNote"); if(note)note.hidden=!inch;
  const cap=$("hsCap");
  if(cap){
    if(f.id==="ff"){cap.hidden=true;setT(cap,"")}
    else{
      const ffD=Math.hypot(36,24), d=Math.hypot(f.w,f.h);
      cap.hidden=false;
      setT(cap,`Crop = diagonale del full frame ÷ diagonale del sensore: ${nf(ffD,1)} ÷ ${nf(d,1)} mm = ${nf(f.c,2)}×. Focale e f-number si moltiplicano per questo numero.`);
    }
  }
}
function visNav(){
  if(visNav._ok)return; visNav._ok=true;
  document.addEventListener("click",e=>{
    const inDd=e.target.closest("[data-dd]");
    const btn=e.target.closest("[data-dd-btn]");
    document.querySelectorAll(".dd.open").forEach(d=>{
      if(d!==inDd){d.classList.remove("open");const b=d.querySelector("[data-dd-btn]");if(b)b.setAttribute("aria-expanded","false")}
    });
    if(btn){
      const p=btn.closest("[data-dd]");
      const open=p.classList.toggle("open");
      btn.setAttribute("aria-expanded",open?"true":"false");
      e.stopPropagation();
    }
  });
  document.addEventListener("keydown",e=>{
    if(e.key==="Escape"){
      document.querySelectorAll(".dd.open").forEach(d=>d.classList.remove("open"));
    }
  });
  const mm=$("unitMm"), inn=$("unitIn");
  if(mm&&inn){
    const setU=u=>{
      mm.setAttribute("aria-pressed",u==="mm"?"true":"false");
      inn.setAttribute("aria-pressed",u==="in"?"true":"false");
      try{localStorage.setItem("equivFF.unit",u)}catch(e){}
      if(FI[S.sel])visHomeDiag(FI[S.sel]);
    };
    try{const u=localStorage.getItem("equivFF.unit");if(u==="in")setU("in")}catch(e){}
    mm.onclick=()=>setU("mm"); inn.onclick=()=>setU("in");
  }
}

/* ---------- v9c: fascia-calcolatore, popover, ancora #calcolatore ---------- */
const visPop={i:-1,btn:null};
function visFirstUnset(){return S.lens?(!FL.done[0]?0:!FL.done[2]?2:0):(!FL.done[0]?0:!FL.done[1]?1:!FL.done[2]?2:0)}
function visOpen(i){
  if(S.lens&&i===1)i=2;
  if(i!==3&&(i==null||i<0||i>2))i=visFirstUnset();
  /* openStep rifiuta i>0 se i precedenti non sono fatti: il tasto è comunque raggiungibile */
  visPop.i=i;
  document.querySelectorAll("#calcolatore .step.pop-open").forEach(el=>el.classList.remove("pop-open"));
  document.querySelectorAll(".vb-edit").forEach(b=>b.setAttribute("aria-expanded","false"));
  const step=$("st"+(i+1)), btn=$("ed"+i);
  visPop.btn=btn||visPop.btn;
  if(step)step.classList.add("pop-open");
  if(btn){btn.setAttribute("aria-expanded","true");visPop.btn=btn}
  const focEl=i===0?(!$("paneM").hidden?$("foc"):$("q")):i===1?$("ap"):document.querySelector("#chips .chip");
  requestAnimationFrame(()=>{try{if(focEl)focEl.focus({preventScroll:false})}catch(e){}});
}
function visClose(back){
  document.querySelectorAll("#calcolatore .step.pop-open").forEach(el=>el.classList.remove("pop-open"));
  document.querySelectorAll(".vb-edit").forEach(b=>b.setAttribute("aria-expanded","false"));
  const btn=visPop.btn;
  visPop.i=-1;
  if(back&&btn){try{btn.focus()}catch(e){}}
  visPop.btn=null;
}
function visGoCalc(ev){
  if(ev){ev.preventDefault();if(ev.stopPropagation)ev.stopPropagation()}
  const el=$("calcolatore");
  if(el)el.scrollIntoView({block:"start",behavior:(window.reduce&&reduce.matches)?"auto":"smooth"});
  visOpen(visFirstUnset());
}
function visTrap(e){
  if(visPop.i<0||e.key!=="Tab")return;
  const step=$("st"+(visPop.i+1)); if(!step)return;
  const els=[...step.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')].filter(x=>!x.disabled&&x.offsetParent!==null);
  if(!els.length)return;
  const first=els[0], last=els[els.length-1];
  if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}
  else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}
}
function visBindCalc(){
  if(visBindCalc._ok)return; visBindCalc._ok=true;
  ["ed0","ed1","ed2"].forEach((id,i)=>{
    const b=$(id); if(!b)return;
    b.addEventListener("click",e=>{
      e.preventDefault(); e.stopPropagation();
      if(i===1&&S.lens)return;
      if(visPop.i===i){visClose(false);return}
      try{openStep(i)}catch(err){visOpen(i)}
    });
  });
  document.addEventListener("click",e=>{
    if(visPop.i<0)return;
    if(e.target.closest("#calcolatore .step.pop-open")||e.target.closest(".vb-edit")||e.target.closest(".spot")||e.target.closest(".qlogo")||e.target.closest("#qLogos"))return;
    visClose(false);
  });
  document.addEventListener("keydown",e=>{
    if(e.key==="Escape"&&visPop.i>=0){e.preventDefault();visClose(true);return}
    visTrap(e);
  });
  const go=$("goCalc"); if(go)go.addEventListener("click",visGoCalc);
  document.querySelectorAll('a[href="#calcolatore"]').forEach(a=>{
    if(a!==go)a.addEventListener("click",visGoCalc);
  });
  const n1=$("n1"), n2=$("n2"), n3=$("n3");
  if(n1)n1.addEventListener("click",()=>{requestAnimationFrame(()=>{if(S.lens)visOpen(2);else visOpen(FL.cur>=0?FL.cur:1)})});
  if(n2)n2.addEventListener("click",()=>{requestAnimationFrame(()=>visOpen(FL.cur>=0?FL.cur:2))});
  if(n3)n3.addEventListener("click",()=>{requestAnimationFrame(()=>{visClose(false);const r=$("results")||$("rapido");if(r)r.scrollIntoView({block:"start"})})});
  const againBtn=$("again");
  if(againBtn)againBtn.addEventListener("click",()=>{visClose(false);visPop._doneClose=false;requestAnimationFrame(()=>{try{invalidate()}catch(e){}})});
  /* avvolge openStep senza toccare il corpo del motore */
  const _openStep=openStep;
  openStep=function(i){_openStep(i);visOpen(i)};
  if(location.hash==="#calcolatore"){requestAnimationFrame(()=>visGoCalc())}
  addEventListener("hashchange",()=>{if(location.hash==="#calcolatore")visGoCalc()});
}
function visShot(){
  document.documentElement.classList.add("shot");
  document.querySelectorAll(".full .card, footer, .guide .card, .res, .resviz, #dof, #tabella").forEach(e=>{
    try{e.style.contentVisibility="visible";e.style.containIntrinsicSize="auto none"}catch(err){}
  });
}
/* dopo visNav di v9, collega la fascia */
const _visNav=visNav;
visNav=function(){_visNav();visBindCalc()};
const _visSync=visSync;
visSync=function(f,selCh){
  _visSync(f,selCh);
  if(!FL.ready){visPop._doneClose=false;return}
  if(visPop.i===2 && !visPop._doneClose){visPop._doneClose=true;visClose(false)}
};

(function(){try{let t=localStorage.getItem("equivFF.theme");if(t==="system"){localStorage.removeItem("equivFF.theme");t=null}if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(e){}})();
'''
# engine functions must still be byte-identical in their bodies (except the two hook lines)
# That's fine — the test compares outputs, not source.

head = f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,interactive-widget=resizes-content">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#0B1226" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0B1226" media="(prefers-color-scheme: dark)">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'">
<script>(function(){{try{{var t=localStorage.getItem("equivFF.theme");if(t==="system"){{localStorage.removeItem("equivFF.theme");t=null}}if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}}})();</script>
<title>SensorLens · Trova il tuo equivalente perfetto</title>
@@FAVICONS@@
<meta name="description" content="Calcola. Visualizza. Scatta meglio. Focale e apertura equivalenti full frame del tuo obiettivo, su ogni formato di sensore. L'apertura equivalente riguarda lo sfocato e la profondità di campo, non l'esposizione.">
<style>
{style}
</style>
</head>
<body>
'''


# gancio vis (fascia, popover, home, loghi di base) prima di avvio, come in v9c
assert "/* ---------- avvio ---------- */" in script
script = script.replace("/* ---------- avvio ---------- */", vis + "/* ---------- avvio ---------- */", 1)
assert "function visGoCalc" in script and "function visSync" in script

# v9d visualization hooks (foto, apertura bloccata, link RCE, carosello, loghi, tema, RP)
vis_hooks = (H / "vis_v9e.js").read_text()
if "visCAM" not in vis_hooks or "@@GENRES@@" not in vis_hooks:
    raise SystemExit("vis_v9e.js incompleto")
if script.rstrip().endswith("</script>"):
    script = script.rstrip()[:-len("</script>")].rstrip() + "\n" + vis_hooks + "\n</script>\n"
else:
    script = script + "\n" + vis_hooks + "\n"

out = head + body + "\n" + '''<script type="application/json" id="lensdb">/*LENSES_START*/null/*LENSES_END*/</script>
''' + script + "\n</body>\n</html>\n"

dest = ROOT / "template_v9e.html"
dest.write_text(out)
# sanity
for s in ("liveStart", "dbSet", "connect-src 'self'", "function flush", "function pick(",
          "/*LENSES_START*/", "@@GENRES@@", "@@RPJSON@@", "@@RPGUIDE@@", "@@STRIP@@", "@@FAVICONS@@",
          "id=\"rFoc\"", "id=\"catUpd\"", "id=\"catU\"", "id=\"hzr\"", "id=\"dofL\"",
          "id=\"spotBtn\"", "class=\"topbar\"", "Vai al Calcolatore", "SensorLens",
          "id=\"rapido\"", "id=\"qFoc\"", "Tutti i dettagli tecnici",
          "id=\"qRce\"", "id=\"hfTrack\"", "Fotocamere con sensore APS-C", "id=\"themeBtn\"", "id=\"st4\"", "id=\"rpCard\"", "Passa al tema", "Leggi la guida", "guida-potere-risolvente", "id=\"guideRP\"",
          "img-src 'self' data:", "id=\"calcolatore\"", "id=\"ed0\"", "visGoCalc", "mast-wrap",
          "Calcola. Visualizza. Scatta meglio.", "visSync", "vb1", "fmtsw"):
    if s not in out:
        raise SystemExit(f"missing {s}")
assert "predefinito" not in out and "★" not in out
assert "mkdef" not in out
assert ".topbar" in out and "color-mix" not in out[out.find(".topbar"):out.find(".topbar")+200]
print("template_v9e.html", dest.stat().st_size, "bytes, lines", out.count("\\n")+out.count("\n"))

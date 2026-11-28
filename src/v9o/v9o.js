<script>
/* v9o (0.17.0): lo stesso blocco di giudizio della scheda obiettivo
   anche nel riquadro «Calcolatore rapido», e i loghi delle case filtrati
   sull'attacco dell'obiettivo scelto.
   Il motore di calcolo non cambia: si avvolgono buildLensCard e dropLens.
   Dopo i loghi, il filtro per attacco gira di nuovo (aggancio lasciato da v9l). */
(function(){
"use strict";
function stripIds(node){
  if(node.removeAttribute)node.removeAttribute("id");
  node.querySelectorAll("[id]").forEach(function(el){el.removeAttribute("id")});
  return node;
}
function syncQuick(){
  const card=document.getElementById("rapidoCard");
  if(!card)return;
  const old=card.querySelector(":scope > .ol-giudizio");
  if(old)old.remove();
  const lensCard=document.getElementById("lsel");
  if(lensCard)lensCard.querySelectorAll(".ol-giudizio.ol-nd").forEach(function(el){el.remove()});
  if(typeof S==="undefined"||!S.lens)return;
  const src=lensCard&&lensCard.querySelector(".ol-giudizio");
  if(!src||src.classList.contains("ol-nd"))return;
  const node=stripIds(src.cloneNode(true));
  const label=src.getAttribute("aria-label");
  if(label)node.setAttribute("aria-label",label+" (risultato)");
  const anchor=document.getElementById("qNote");
  if(anchor&&anchor.parentNode===card)anchor.insertAdjacentElement("afterend",node);
  else card.appendChild(node);
}
function refreshBrands(){
  const sync=window.logoSync;
  if(typeof sync==="function")sync();
}
if(typeof buildLensCard==="function"){
  const prev=buildLensCard;
  buildLensCard=function(){
    const r=prev.apply(this,arguments);
    syncQuick();
    refreshBrands();
    return r;
  };
}
if(typeof dropLens==="function"){
  const prevDrop=dropLens;
  dropLens=function(){
    const r=prevDrop.apply(this,arguments);
    syncQuick();
    refreshBrands();
    return r;
  };
}

/* Attacco dell'obiettivo -> marche dei corpi che lo accettano nativamente
   (tabella #mountdb e catalogo #camdb). L'unione segue i sistemi il cui
   elenco m contiene l'attacco. Una marca con un solo corpo, su un sistema
   dove un'altra marca ha almeno 5 corpi, non conta: è un corpo isolato
   sull'attacco di qualcun altro (Fujifilm S2 Pro su Nikon F, Pixii su Leica M). */
let mountMap=null;
function brandsByMount(){
  if(mountMap)return mountMap;
  mountMap={};
  let mdb,cams;
  try{
    const mt=document.getElementById("mountdb");
    const raw=mt?mt.textContent:"";
    mdb=JSON.parse(raw.slice(raw.indexOf("{"),raw.lastIndexOf("}")+1));
    const ct=document.getElementById("camdb");
    const craw=ct?ct.textContent:"";
    const cjson=JSON.parse(craw.slice(craw.indexOf("{"),craw.lastIndexOf("}")+1));
    cams=cjson.cameras||[];
  }catch(e){return mountMap}
  const byId={};
  for(let i=0;i<cams.length;i++)byId[cams[i].id]=cams[i];
  const sysCount={};
  const camTab=mdb.cameras||{};
  for(const id in camTab){
    const c=byId[id];
    if(!c||!c.b)continue;
    const sid=camTab[id];
    if(!sysCount[sid])sysCount[sid]={};
    sysCount[sid][c.b]=(sysCount[sid][c.b]||0)+1;
  }
  const systems=mdb.systems||{};
  for(const sid in systems){
    const counts=sysCount[sid]||{};
    const brands=Object.keys(counts);
    let max=0;
    for(let i=0;i<brands.length;i++)if(counts[brands[i]]>max)max=counts[brands[i]];
    const keep=[];
    for(let i=0;i<brands.length;i++){
      const b=brands[i];
      if(counts[b]<2&&max>=5)continue;
      keep.push(b);
    }
    const mounts=(systems[sid]&&systems[sid].m)||[];
    for(let i=0;i<mounts.length;i++){
      const m=mounts[i];
      if(!mountMap[m])mountMap[m]=new Set();
      for(let k=0;k<keep.length;k++)mountMap[m].add(keep[k]);
    }
  }
  return mountMap;
}
function lensBrandFilter(){
  const lens=(typeof S!=="undefined")?S.lens:null;
  if(!lens||!lens.m)return;
  const box=document.getElementById("qLogos");
  if(!box)return;
  const allow=brandsByMount()[lens.m]||null;
  box.querySelectorAll(".qlogo").forEach(function(b){
    b.hidden=!(allow&&allow.has(b.dataset.brand));
  });
}
window.v9oAfterLogos=lensBrandFilter;
})();
</script>

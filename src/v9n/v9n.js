<script>
/* v9n (0.16.0): giudizio OpticalLimits nella scheda dell'obiettivo.
   I dati (solo voto, etichetta, tre voti parziali, citazione e link) stanno in #ol-verdicts.
   buildLensCard viene avvolto come in v9l.2: la copia del motore non cambia. */
(function(){
"use strict";
const MISS="Per questo obiettivo non c'è una recensione OpticalLimits con Verdict per il modello e l'attacco esatti. Nessuna stima viene proposta al posto del dato.";
function loadDB(){
  let db={};
  try{
    const el=document.getElementById("ol-verdicts");
    db=el?JSON.parse(el.textContent):{};
  }catch(e){db={}}
  if(!db||typeof db!=="object"||Array.isArray(db))db={};
  return db;
}
function olEsc(s){
  return String(s).replace(/[&<>"']/g,function(c){
    return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c];
  });
}
function num(v){
  if(typeof v!=="number"||!isFinite(v))return null;
  return String(v);
}
function slugOf(u){
  const p=String(u||"").split("/").filter(Boolean);
  return p.length?p[p.length-1]:"";
}
function reviewHref(u){
  if(typeof u!=="string"||!u)return "";
  let url;
  try{url=new URL(u);}catch(e){return "";}
  if(url.protocol!=="https:")return "";
  const host=url.hostname.toLowerCase();
  if(host!=="opticallimits.com"&&host!=="www.opticallimits.com")return "";
  return url.href;
}
function kicker(){
  return '<div class="ol-kicker"><span class="ol-logo"><img src="__OL_LOGO_DATA_URI__" alt="OpticalLimits" width="67" height="20"></span><h3>Giudizio OpticalLimits</h3></div>';
}
function block(lens){
  const DB=loadDB();
  const slug=slugOf(lens&&lens.u);
  const d=slug&&Object.prototype.hasOwnProperty.call(DB,slug)?DB[slug]:null;
  const sec=document.createElement("section");
  sec.className="ol-giudizio"+(d?"":" ol-nd");
  sec.setAttribute("aria-label","Giudizio OpticalLimits");
  if(!d){
    sec.innerHTML=kicker()+'<p class="ol-missing">Dato non disponibile</p><p class="ol-explain">'+olEsc(MISS)+"</p>";
    return sec;
  }
  const max=d.overall_max===10?10:100;
  const overall=num(d.overall);
  let html=kicker();
  if(overall){
    html+='<p class="ol-overall"><b>'+olEsc(overall+"/"+max)+"</b>";
    if(d.label!=null&&d.label!=="")html+=' <span class="ol-label">'+olEsc(d.label)+"</span>";
    html+="</p>";
  }
  const bits=[];
  const rows=[["Optical Quality",d.optical],["Build Quality",d.build],["Price / Performance",d.price_performance]];
  for(let i=0;i<rows.length;i++){
    const n=num(rows[i][1]);
    if(n==null)continue;
    bits.push('<span class="ol-crit">'+rows[i][0]+' <b class="ol-crit-n">'+olEsc(n+"/10")+"</b></span>");
  }
  if(bits.length)html+='<p class="ol-ratings">'+bits.join("")+"</p>";
  if(typeof d.quote==="string"&&d.quote)html+='<p class="ol-quote">« '+olEsc(d.quote)+" »</p>";
  const href=reviewHref(d.review_url);
  if(href){
    html+='<p class="ol-src">Fonte: OpticalLimits · <a href="'+olEsc(href)+'" target="_blank" rel="noopener noreferrer">Apri la recensione</a></p>';
  }
  sec.innerHTML=html;
  return sec;
}
if(typeof buildLensCard==="function"){
  const prev=buildLensCard;
  buildLensCard=function(){
    const r=prev.apply(this,arguments);
    const card=document.getElementById("lsel");
    if(!card)return r;
    const old=card.querySelector(".ol-giudizio");
    if(old)old.remove();
    const node=block(typeof S!=="undefined"?S.lens:null);
    const eql=card.querySelector("#eql");
    if(eql&&eql.parentNode)eql.insertAdjacentElement("afterend",node);
    else card.appendChild(node);
    return r;
  };
}
})();
</script>

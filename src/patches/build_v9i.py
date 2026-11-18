import re, hashlib
src=open("index.v9h.html",encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest()=="9025bf0cf1b114baf2940a5b6641285fd99ce1c0f8c5c971caeed4555b69d83a"
out=src
def rep(old,new,count=1):
    global out
    assert out.count(old)==count,(old[:80],out.count(old))
    out=out.replace(old,new)
# 1) CSP meta: manifest e service worker
rep("""script-src 'unsafe-inline'; connect-src 'self'">""",
    """script-src 'unsafe-inline'; connect-src 'self'; manifest-src 'self'; worker-src 'self'">""")
# 2) Riquadri "Quanto campo vedi": scala comune per gruppo + ricalcolo su resize del riquadro
old_start=out.index("function visHomeFrames(f){")
old_end=out.index("function visHomeCapTxt(f){")
new_frames=r'''function visHomeFrames(f){
  /* v9i: scala mm→px COMUNE, non più ricalcolata sul singolo formato.
     Gruppo 1: formati che stanno dentro il full frame (36×24) → scala del FF.
     Gruppo 2: formati più grandi del FF in almeno un lato → una sola scala,
     quella che fa stare nella foto il più grande di tutto il gruppo (6×6).
     Così GFX, H6D e 6×6 sono confrontabili tra loro, il riquadro FF resta
     uguale in tutto il gruppo e ogni riquadro rispetta il rapporto col FF
     su entrambi i lati. Nessuna cornice esce dalla foto. */
  const INSET=0.92;
  const big=g=>g.w>36+1e-9||g.h>24+1e-9;
  const grp=(big(f)?F.filter(big):[{w:36,h:24}]);
  const maxW=Math.max(36,...grp.map(g=>g.w)), maxH=Math.max(24,...grp.map(g=>g.h));
  const fit=(sel,ff)=>{
    if(!sel||!f)return;
    const box=sel.closest(".hf-car,.hf-stage");
    if(!box)return;
    let sw=box.clientWidth, sh=box.clientHeight, usePct=!(sw>1&&sh>1);
    if(usePct){sw=16;sh=10}
    /* l'altezza della foto varia un po' col contenuto della card accanto:
       per una scala stabile si usa al massimo un'altezza 3:2 della larghezza */
    else sh=Math.min(sh,sw/1.5);
    const s=Math.min(INSET*sw/maxW, INSET*sh/maxH);
    const apply=(el,w,h)=>{
      if(!el)return;
      if(usePct){el.style.width=(s*w/sw*100)+"%";el.style.height=""}
      else{el.style.width=(s*w)+"px";el.style.height=(s*h)+"px"}
      el.style.aspectRatio=w+"/"+h;
    };
    apply(sel,f.w,f.h);
    apply(ff,36,24);
    sel.dataset.scale=big(f)?"grande":"ff";
  };
  fit($("hfSel"),$("hfFF"));
  fit($("hfSel2"),$("hfFF2"));
  /* il riquadro della foto cambia altezza dopo il primo calcolo (griglia, font,
     testi delle card): ricalcola quando cambia davvero, una volta per frame */
  if(!visHomeFrames._ro&&window.ResizeObserver){
    const car=$("hfCar");
    if(car){
      let raf=0;
      visHomeFrames._ro=new ResizeObserver(()=>{
        if(raf)return;
        raf=requestAnimationFrame(()=>{raf=0;const g=FI[S.sel];if(g)visHomeFrames(g)});
      });
      visHomeFrames._ro.observe(car);
    }
  }
}
'''
out=out[:old_start]+new_frames+out[old_end:]
# 3) Card "Formato del sensore": scala sul massimo di larghezza E altezza tra i rettangoli
rep("  const maxW=rects[0].w, maxH=rects[0].h;\n  const VB=100, padX=8, padY=12;",
    "  /* v9i: stessa logica della card «Quanto campo vedi»: scala comune per i formati\n     più grandi del FF (quella del più grande, 6×6), così GFX, H6D e 6×6 sono\n     confrontabili anche passando da uno all'altro */\n  const bigF=g=>g.w>36+1e-9||g.h>24+1e-9;\n  const ref=bigF(f)?rects.concat(F.filter(bigF)):rects;\n  const maxW=Math.max(...ref.map(g=>g.w)), maxH=Math.max(...ref.map(g=>g.h));\n  const VB=100, padX=8, padY=12;")
# 3b) etichetta del formato più piccolo: se lo spazio sotto il suo rettangolo è troppo
#     stretto (scala comune dei medio formato), va dentro il rettangolo, senza toccare i bordi
rep('html+=`<text class="hd-lab mut" text-anchor="middle" x="${cx}" y="${Math.min(98,r.y+r.h+3.6)}">${lab}</text>`;',
    'const ob=box(rects[0]), gap=(ob.y+ob.h)-(r.y+r.h);\n      html+=`<text class="hd-lab mut" text-anchor="middle" x="${cx}" y="${gap<5?(r.y+r.h-1.8):Math.min(98,r.y+r.h+3.6)}">${lab}</text>`;')
# 4) Registrazione del service worker (solo contesti sicuri; nessuna terza parte)
rep("</body>","""<script>
/* v9i: web app installabile. Il service worker sta alla radice (scope "/"). */
(function(){
  if(!("serviceWorker" in navigator)||!window.isSecureContext)return;
  addEventListener("load",function(){
    navigator.serviceWorker.register("sw.js",{scope:"./"}).catch(function(e){try{console.warn("SensorLens SW:",e&&e.message)}catch(_){}});
  });
})();
</script>
</body>""")
open("index.v9i.html","w",encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))

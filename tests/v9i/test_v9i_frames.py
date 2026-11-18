#!/usr/bin/env python3
"""v9i: ordine e proporzioni dei riquadri in «Quanto campo vedi» e «Formato del sensore».
Per ogni larghezza (390, 360, 1280), ogni foto del carosello e ogni formato:
 - rapporto riquadro/FF corretto su larghezza e altezza (±1,5%)
 - riquadri dentro la foto
 - stessa scala (FF identico) per tutti i formati dello stesso gruppo
 - ordine in px coerente coi mm dentro il gruppo; ordine dei rapporti col FF su tutti
   (6x6 > h6d > gfx > ff > apsc, sia in larghezza sia in altezza)
 - card «Formato del sensore»: rettangoli proporzionali ai mm e dentro il viewBox."""
import os, sys, itertools
from playwright.sync_api import sync_playwright
URL=os.environ.get("URL","http://127.0.0.1:8765/index.v9i.html")
MM={"1in":(13.2,8.8),"m43":(17.3,13),"apsc-canon":(22.3,14.9),"apsc-fuji":(23.5,15.6),"ff":(36,24),
    "gfx":(43.8,32.9),"h6d":(53.4,40),"6x6":(56,56)}
big=lambda k: MM[k][0]>36 or MM[k][1]>24
OK,FAIL=[],[]
def chk(n,c,info=""):
    (OK if c else FAIL).append(n if c else f"{n}: {info}")
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None,args=["--no-sandbox"])
    for W,H in ((390,844),(360,780),(1280,900)):
        pg=b.new_page(viewport={"width":W,"height":H})
        pg.goto(URL,wait_until="load"); pg.wait_for_timeout(600)
        n=pg.evaluate("(window.visGENRES||[]).length")
        chk(f"{W} carosello ha foto",n>=1,n)
        for sl in range(n):
            pg.evaluate(f"visCarGo({sl},false)")
            M={}
            for k in MM:
                pg.evaluate(f"choose('{k}')"); pg.wait_for_timeout(200)
                M[k]=pg.evaluate("""()=>{const r=id=>{const e=document.getElementById(id).getBoundingClientRect();return [e.x,e.y,e.width,e.height]};
                  const svg=document.getElementById('homeCmp');const rs=[...svg.querySelectorAll('rect.hd-r')].map(x=>[+x.getAttribute('x'),+x.getAttribute('y'),+x.getAttribute('width'),+x.getAttribute('height'),x.classList.contains('on')]);
                  return {car:r('hfCar'),sel:r('hfSel'),ff:r('hfFF'),svg:rs}}""")
            tag=f"{W}px foto{sl+1}"
            for k,m in M.items():
                (cx,cy,cw,ch),(sx,sy,sw,sh),(fx,fy,fw,fh)=m["car"],m["sel"],m["ff"]
                rw,rh=MM[k][0]/36,MM[k][1]/24
                chk(f"{tag} {k} rapporto larghezza",abs(sw/fw/rw-1)<0.015,(sw/fw,rw))
                chk(f"{tag} {k} rapporto altezza",abs(sh/fh/rh-1)<0.015,(sh/fh,rh))
                for nm,(x,y,w,h) in (("sel",(sx,sy,sw,sh)),("ff",(fx,fy,fw,fh))):
                    chk(f"{tag} {k} {nm} dentro la foto",x>=cx-1 and y>=cy-1 and x+w<=cx+cw+1 and y+h<=cy+ch+1,((x,y,w,h),(cx,cy,cw,ch)))
                # card formato: rettangoli proporzionali e dentro il viewBox 100x86
                rs=m["svg"]; on=[r for r in rs if r[4]]
                chk(f"{tag} {k} card formato evidenzia il selezionato",len(on)==1,rs)
                for x,y,w,h,_ in rs: chk(f"{tag} {k} card formato dentro viewBox",x>=0 and y>=0 and x+w<=100.01 and y+h<=86.01,(x,y,w,h))
                if on: chk(f"{tag} {k} card formato proporzione",abs((on[0][2]/on[0][3])/(MM[k][0]/MM[k][1])-1)<0.01,on[0])
            for g in (False,True):
                ks=[k for k in MM if big(k)==g]
                ffw=[M[k]["ff"][2] for k in ks]
                chk(f"{tag} gruppo {'grande' if g else 'FF'}: stessa scala",max(ffw)-min(ffw)<=1.0,ffw)
                for a,c in itertools.combinations(ks,2):
                    for i,side in ((2,"larghezza"),(3,"altezza")):
                        ma,mc=MM[a][i-2],MM[c][i-2]
                        if abs(ma-mc)<0.5: continue
                        pa,pc=M[a]["sel"][i],M[c]["sel"][i]
                        chk(f"{tag} ordine px {a}/{c} {side}",(pa>pc)==(ma>mc),(pa,pc))
            for g in (False,True):
                ks=[k for k in MM if big(k)==g]
                sc=[[r for r in M[k]["svg"] if r[4]][0][2]/MM[k][0] for k in ks]
                chk(f"{tag} card formato gruppo {'grande' if g else 'FF'}: stessa scala",max(sc)/min(sc)-1<0.01,sc)
                ksel={k:[r for r in M[k]["svg"] if r[4]][0] for k in ks}
                for a,c in itertools.combinations(ks,2):
                    for i,side in ((2,"larghezza"),(3,"altezza")):
                        ma,mc=MM[a][i-2],MM[c][i-2]
                        if abs(ma-mc)<0.5: continue
                        chk(f"{tag} card formato ordine {a}/{c} {side}",(ksel[a][i]>ksel[c][i])==(ma>mc),(ksel[a][i],ksel[c][i]))
            seq=["6x6","h6d","gfx","ff","apsc-fuji"]
            for i,side in ((2,"larghezza"),(3,"altezza")):
                rat=[M[k]["sel"][i]/M[k]["ff"][i] for k in seq]
                chk(f"{tag} ordine 6x6>h6d>gfx>ff>apsc ({side})",all(rat[j]>rat[j+1] for j in range(len(rat)-1)),rat)
            # stesso gruppo grande: ordine assoluto 6x6>h6d>gfx in entrambi i lati
            for i,side in ((2,"larghezza"),(3,"altezza")):
                px=[M[k]["sel"][i] for k in ("6x6","h6d","gfx")]
                chk(f"{tag} px 6x6>h6d>gfx ({side})",px[0]>px[1]>px[2],px)
        pg.close()
    b.close()
for f in FAIL: print("FAIL",f)
print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

import os, sys, json
from playwright.sync_api import sync_playwright
URL=os.environ.get("URL","http://127.0.0.1:8765/index.v9h.html")
OUT=os.environ.get("OUT",os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.test-output"))
TAG=os.environ.get("TAG","prima")
IDS=["1in","m43","apsc-canon","apsc-fuji","ff","gfx","h6d","6x6"]
res={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None,args=["--no-sandbox"])
    for W,H in ((390,844),(1280,900)):
        pg=b.new_page(viewport={"width":W,"height":H})
        pg.goto(URL,wait_until="load"); pg.wait_for_timeout(600)
        nslides=pg.evaluate("(window.visGENRES||[]).length")
        for sl in range(nslides):
            pg.evaluate(f"visCarGo({sl},false)")
            for fid in IDS:
                pg.evaluate(f"choose('{fid}')"); pg.wait_for_timeout(250)
                m=pg.evaluate("""()=>{const r=id=>{const e=document.getElementById(id).getBoundingClientRect();return {x:e.x,y:e.y,w:e.width,h:e.height}};return {car:r('hfCar'),sel:r('hfSel'),ff:r('hfFF')}}""")
                res[f"{W}|{sl}|{fid}"]=m
                if sl==0 and fid in ("6x6","h6d","gfx"):
                    pg.locator("#homeFrame").scroll_into_view_if_needed()
                    pg.locator("#homeFrame").screenshot(path=f"{OUT}/campo-{TAG}-{fid}-{W}.png")
                    pg.locator("#homeSen").screenshot(path=f"{OUT}/formato-{TAG}-{fid}-{W}.png")
        pg.close()
    b.close()
json.dump(res,open(f"/tmp/frames-{TAG}.json","w"),indent=0)
for W in (390,1280):
    print("W",W,"slide0  car", {k:round(v) for k,v in res[f"{W}|0|ff"]["car"].items()})
    for fid in IDS:
        m=res[f"{W}|0|{fid}"]
        print(f"  {fid:10s} sel {m['sel']['w']:6.1f}x{m['sel']['h']:6.1f}  ff {m['ff']['w']:6.1f}x{m['ff']['h']:6.1f}  ratio w {m['sel']['w']/m['ff']['w']:.3f} h {m['sel']['h']/m['ff']['h']:.3f}")

#!/usr/bin/env python3
"""0.13.0 (v9l.2): selected-lens card without the focal-length slider, zoom dialog for the example photo of
"Quanto campo vedi" and for the comparisons (real photo pair, blocks, depth-of-field scene). Checked as a visitor
at 1280 and 390 px, plus: engine unchanged (byte for byte against 0.11.0), parity, build reproducibility, large
photos (licences, sizes, new names), service worker cache. Screenshots in $OUT/v9l2/."""
import hashlib, json, math, os, re, subprocess, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
SHOTS = os.path.join(os.environ.get("OUT") or os.path.join(REPO, ".test-output"), "v9l2"); os.makedirs(SHOTS, exist_ok=True)
SITE = os.path.join(REPO, "site"); HERO = os.path.join(SITE, "hero")
OK, FAIL = [], []
def chk(n, c, info=None):
    (OK if c else FAIL).append(n); print(("PASS " if c else "FAIL ") + n + ("" if c else f"  -> {str(info)[:600]}"))
def git_show(path):
    for ref in ("v0.11.0", "55f1ad0f2b2e24f253cd898a5b0af414baf63d22"):
        r = subprocess.run(["git", "-C", REPO, "show", f"{ref}:{path}"], capture_output=True)
        if r.returncode == 0: return r.stdout
    raise SystemExit("0.11.0 page not found in git history (tag v0.11.0); run with full history")
def engine(h):
    i = h.index('\nconst FF=Math.hypot(36,24);'); a = h.rindex("<script>", 0, i); b = h.index("\n},{timeout:1500});", i); return h[a:b]

# ---------------- static ----------------
H = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
chk("engine: calculation region identical byte for byte to 0.11.0", engine(H) == engine(git_show("site/index.html").decode("utf-8")))
chk("script_v8.js unchanged (f1ec30d2...)", hashlib.sha256(open(os.path.join(REPO, "src", "v9e", "script_v8.js"), "rb").read()).hexdigest().startswith("f1ec30d2"))
SW = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read()
chk("SW: cache sensorlens-v9m-6", 'const VERSION = "sensorlens-v9m-6";' in SW and "sensorlens-v9l-3\"" not in SW)
chk("markup: the expand button is a <button> that opens a dialog (no link to #rapido)",
    re.search(r'<button type="button" class="hf-exp" aria-haspopup="dialog" aria-label="Ingrandisci[^"]*"', H) is not None and 'class="hf-exp" href="#rapido"' not in H)
chk("markup: one modal dialog (aria-modal, labelled, close button labelled \"Chiudi\", Centra, zoom buttons)",
    H.count('<dialog class="zmod" id="zMod" aria-labelledby="zModH" aria-modal="true">') == 1 and 'data-zclose aria-label="Chiudi"' in H and '>Centra</button>' in H
    and 'id="zModIn" aria-label="Ingrandisci"' in H and 'id="zModOut" aria-label="Riduci"' in H)
chk("CSS: prefers-reduced-motion turns the dialog transition off", "@media (prefers-reduced-motion:reduce){.zmod-p{transition:none!important}}" in H)
noB64 = re.sub(r"base64,[A-Za-z0-9+/=]+", "", H)
chk("no reference to Lenstip, OpticalLimits or v9k", not re.search(r"lenstip|opticallimits|v9k", noB64, re.I))
chk("no external image in the markup (no hotlinking)", not re.findall(r'<img[^>]+src="https?://', H) and "upload.wikimedia.org" not in noB64)
from PIL import Image
BIG = {f"hf-{k}-2400.webp": (2400, 1500) for k in ("street", "ritratto", "paesaggio", "animali", "architettura")}
BIG.update({f"dof-m-f{a}-1920.webp": (1920, 1280) for a in ("0-95", "1-4", "2-0", "2-8", "4-0", "5-6", "8-0", "16")})
BIG.update({f"dof-b-f{a}-1920.webp": (1920, 1280) for a in ("1-4", "4-0", "22")})
BIG.update({"dof-scene-bg-1920.webp": (1920, 1280)})
bad = [(f, s) for f, s in BIG.items() if not os.path.exists(os.path.join(HERO, f)) or Image.open(os.path.join(HERO, f)).size != s]
chk(f"large photos: {len(BIG)} files with new names and the expected sizes in site/hero/", not bad, bad)
_p = Image.open(os.path.join(HERO, "dof-scene-person-1120.webp")); _a = _p.getchannel("A")
_s = Image.open(os.path.join(HERO, "dof-scene-person.webp"))
chk("large subject: same cut-out at twice the width (1120 px, alpha, same aspect as the 560 px file)",
    _p.mode == "RGBA" and _p.width == 1120 and abs(_p.height / _p.width - _s.height / _s.width) < .004 and _a.getpixel((3, 3)) == 0 and _a.getpixel((_p.width // 2, _p.height - 1)) == 255, (_p.size, _s.size))
small_ok = all(os.path.exists(os.path.join(HERO, f)) for f in ("dof-m-f4-0.webp", "dof-b-f22.webp", "dof-scene-bg.webp", "dof-scene-person.webp"))
chk("the small photos used by the page are unchanged files (same names, immutable cache)", small_ok and Image.open(os.path.join(HERO, "dof-m-f4-0.webp")).size == (768, 512))
EV = json.load(open(os.path.join(REPO, "docs", "credits", "commons-large", "large.json"), encoding="utf-8"))
LIC = {"g": ("CC0",), "m": ("CC BY 2.0",), "b": ("CC BY-SA 4.0",)}
chk("large photos: Commons evidence for all 16 downloads, same licences as the small versions (CC0, CC BY 2.0, CC BY-SA 4.0), no NC/ND",
    len(EV) == 16 and all(e["license"] in LIC[e["key"][0]] or (e["key"][0] == "g" and e["license"].startswith("CC0")) for e in EV)
    and all("NC" not in e["license"] and "ND" not in e["license"] and e["page"].startswith("https://commons.wikimedia.org/wiki/File:") and len(e["download_sha256"]) == 64 for e in EV), [(e["key"], e["license"]) for e in EV])
GEN = json.loads(re.search(r"window\.visGENRES=(\[.*?\]);", H).group(1))
gp = {g["id"]: g["page"].split("/wiki/")[1] for g in GEN}
ep = {e["key"][2:]: e["page"].split("/wiki/")[1] for e in EV if e["key"].startswith("g-")}
import urllib.parse as _u
chk("large genre photos: same Commons files as the photos already on the page", all(_u.unquote(gp[k]).replace(" ", "_") == _u.unquote(ep[k]).replace(" ", "_") for k in gp), (gp, ep))
cr = open(os.path.join(REPO, "CREDITS.md"), encoding="utf-8").read()
chk("CREDITS.md: the large versions are listed with their licence", "hf-street-2400.webp" in cr and "dof-scene-person-1120.webp" in cr and "-1920.webp" in cr)
for f in ("src/v9l2/build_v9l2.py", "src/v9l2/photos/fetch_large.py", "src/v9l2/photos/make_large.py", "tests/v9l2/test_v9l2.py"):
    t = open(os.path.join(REPO, f), encoding="utf-8").read()
    chk(f"{f}: no em dash", "\u2014" not in t)

# ---------------- browser ----------------
CAMS = """(re)=>{const c=visCam.db().L.find(c=>c.st==='ok'&&new RegExp(re).test(c.n));return c&&c.id}"""
ST = "()=>v9l2.state()"
def layer(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll('#zMod .zm-v')].map(v=>{const r=v.getBoundingClientRect(),l=v.querySelector('.zm-l').getBoundingClientRect();
      return {vx:r.x,vy:r.y,vw:r.width,vh:r.height,lx:l.x-r.x,ly:l.y-r.y,lw:l.width,lh:l.height}})""")
def drag(pg, ctx, mob, dx, dy, idx=0):
    bb = pg.locator("#zMod .zm-v").nth(idx).bounding_box(); x0, y0 = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
    if mob:
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
        for i in range(1, 9): cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + dx * i / 8, "y": y0 + dy * i / 8}]}); pg.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    else:
        pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move(x0 + dx, y0 + dy, steps=8); pg.mouse.up()
    pg.wait_for_timeout(150)
def dialog_ok(pg, T, name, W, Hh, mob):
    r = pg.evaluate("""()=>{const d=$('zMod'),p=d.querySelector('.zmod-p').getBoundingClientRect(),a=document.activeElement;
      return {open:d.open,modal:d.matches(':modal'),pw:p.width,ph:p.height,inside:d.contains(a),bd:getComputedStyle(d,'::backdrop').backgroundColor,lock:document.documentElement.classList.contains('zm-lock')}}""")
    wf, hf = (0.94, 0.90) if not mob else (0.96, 0.96)
    chk(T + f"{name}: modal dialog open, near full screen ({round(r['pw'])}x{round(r['ph'])}), dark backdrop, focus inside, page scroll locked",
        r["open"] and r["modal"] and r["pw"] >= W * wf - 14 and r["ph"] >= Hh * min(hf, .9) - 14 and r["pw"] <= W and r["inside"] and r["lock"] and "rgba(4, 6, 14" in r["bd"], r)
    return r
def tab_trap(pg, T, name):
    seen = set()
    for _ in range(16):
        pg.keyboard.press("Tab"); seen.add(pg.evaluate("$('zMod').contains(document.activeElement)"))
    for _ in range(4):
        pg.keyboard.press("Shift+Tab"); seen.add(pg.evaluate("$('zMod').contains(document.activeElement)"))
    chk(T + f"{name}: focus trap (Tab and Shift+Tab stay inside the dialog)", seen == {True}, seen)
def esc_close(pg, T, name, opener):
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    r = pg.evaluate("(s)=>({open:$('zMod').open,back:document.activeElement===document.querySelector(s),lock:document.documentElement.classList.contains('zm-lock')})", opener)
    chk(T + f"{name}: Esc closes, focus goes back to the button that opened it, page scroll unlocked", not r["open"] and r["back"] and not r["lock"], r)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME") or None)
    for w, mob in ((1280, False), (390, True)):
        T = f"[{w}] "; Hh = 900 if not mob else 844
        ctx = b.new_context(viewport={"width": w, "height": Hh}, is_mobile=mob, has_touch=mob, locale="it-IT", device_scale_factor=1 if not mob else 2)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until="domcontentloaded"); pg.wait_for_timeout(900)
        # parity
        pg.evaluate("()=>{visCam.drop();choose('apsc-fuji');complete(2);$('foc').value='23';$('ap').value='1,8';$('foc').dispatchEvent(new Event('input',{bubbles:true}));$('ap').dispatchEvent(new Event('input',{bubbles:true}));complete(0);complete(1);flush()}")
        pg.wait_for_timeout(500); t = pg.evaluate("document.body.innerText")
        chk(T + "parity: 23 mm f/1,8 on APS-C 1.5x = 35 mm f/2,8", "35 mm" in t and "f/2,8" in t)
        pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(800)
        # ---- 1. selected-lens card ----
        cid = pg.evaluate(CAMS, "Fujifilm X-E5$"); pg.evaluate("(id)=>visCam.pick(visCam.db().byId.get(id))", cid); pg.wait_for_timeout(200)
        pg.evaluate("()=>{setMode('rce');visOpen(0)}"); pg.wait_for_timeout(250)
        pg.fill("#q", "XF 10-24"); pg.wait_for_timeout(500)
        names = pg.evaluate("()=>[...document.querySelectorAll('#lres .opt')].map(o=>o.innerText.replace(/\\s+/g,' '))")
        k = next((i for i, n in enumerate(names) if "10-24mm f/4 R OIS" in n and "WR" not in n), next((i for i, n in enumerate(names) if "10-24" in n), None))
        chk(T + "card: XF 10-24mm f/4 R OIS found in the list", k is not None, names[:5])
        if k is not None: pg.locator("#lres .opt").nth(k).click()
        pg.wait_for_timeout(1000)
        c = pg.evaluate("""()=>({lens:S.lens&&S.lens.n,slider:!!document.querySelector('#lsel input[type=range]'),zoomdiv:!!document.querySelector('#lsel .zoom'),zr:!!$('zr'),
            eql:$('eql').innerText,zf:S.zf,ring:!$('zWrap').hidden,hz:!$('hZoom').hidden,hzv:$('hzv').innerText,rFoc:$('rFoc').innerText,rAp:$('rAp').innerText,c:FI[S.sel].c,rce:!!document.querySelector('#lsel .rce')})""")
        e1, e2 = round(10 * c["c"]), round(24 * c["c"])
        chk(T + "card: no focal-length slider in the selected-lens card (no range input, no .zoom, no #zr)", not c["slider"] and not c["zoomdiv"] and not c["zr"] and c["rce"], c)
        chk(T + f"card: range and its equivalent \"10–24 mm f/4 su APS-C 1.5x ≈ {e1}–{e2} mm f/6,1 equivalente full frame\"",
            f"Obiettivo 10–24 mm f/4 su APS-C 1.5x ≈ {e1}–{e2} mm f/6,1 equivalente full frame." in c["eql"], c["eql"])
        chk(T + "card: the focal length used in the calculation is stated (10 mm f/4) and the result follows it", "Nel calcolo: 10 mm f/4" in c["eql"] and c["rFoc"] == f"{round(10 * c['c'])} mm" and c["rAp"] == "f/6,1", c)
        chk(T + "card: zoom ring of \"Quanto campo vedi\" still shown with a zoom lens", c["ring"], c)
        pg.evaluate("visOpen(0)"); pg.wait_for_timeout(250); pg.locator("#lsel").scroll_into_view_if_needed(); pg.wait_for_timeout(250)
        pg.locator("#lsel").screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-scheda-senza-cursore.png"))
        pg.evaluate("$('zRing').scrollIntoView({block:'center'})"); pg.focus("#zRing")
        for _ in range(6): pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(400)
        c2 = pg.evaluate("()=>({zf:S.zf,eql:$('eql').innerText,hzv:$('hzv').innerText,hzr:$('hzr').value,foc:$('foc').value,rFoc:$('rFoc').innerText,stored:JSON.parse(localStorage.getItem('equivFF.lente')||'{}').z})")
        chk(T + "ring alone drives the calculation: 13 mm after six steps, result card slider, focal field and card text follow",
            c2["zf"] == 13 and c2["hzr"] == "13" and c2["foc"] == "13" and c2["rFoc"] == f"{round(13 * c['c'])} mm" and "Nel calcolo: 13 mm f/4" in c2["eql"] and c2["hzv"].startswith("13 mm"), c2)
        pg.wait_for_timeout(400); chk(T + "ring: the chosen focal length is saved as before (localStorage)", pg.evaluate("JSON.parse(localStorage.getItem('equivFF.lente')||'{}').z") == 13)
        pg.evaluate("()=>{const h=$('hzr');h.value='20';h.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.wait_for_timeout(400)
        c3 = pg.evaluate("()=>({zf:S.zf,eql:$('eql').innerText,ring:v9l.zoom().v,foc:$('foc').value})")
        chk(T + "result card slider (still there) changes the focal length without errors; ring and card follow", c3["zf"] == 20 and c3["foc"] == "20" and abs(c3["ring"] - 20) < 1e-6 and "Nel calcolo: 20 mm" in c3["eql"], c3)
        pg.evaluate("()=>{const l=DB.L.find(l=>/XF 23mm f\\/2 R/.test(l.n));pick(l)}"); pg.wait_for_timeout(400)
        c4 = pg.evaluate("()=>({eql:$('eql').innerText,slider:!!document.querySelector('#lsel input[type=range]'),ring:!$('zWrap').hidden})")
        chk(T + "prime (XF 23mm f/2): card text as before (23 mm f/2 ≈ 35 mm f/3,1), no slider, no ring",
            "Obiettivo 23 mm f/2 su APS-C 1.5x ≈ 35 mm f/3,1 equivalente full frame." in c4["eql"] and "Nel calcolo" not in c4["eql"] and not c4["slider"] and not c4["ring"], c4)
        pg.evaluate("()=>{const l=DB.L.find(l=>l.m==='Fujifilm X'&&l.f1===18&&l.f2===55);pick(l)}"); pg.wait_for_timeout(400)
        c5 = pg.evaluate("()=>({eql:$('eql').innerText,c:FI[S.sel].c})")
        chk(T + "variable aperture zoom (XF 18-55 f/2,8-4): aperture range and its equivalent, estimate note kept",
            re.search(r"Obiettivo 18–55 mm f/2,8–4 su APS-C 1\.5x ≈ \d+–\d+ mm f/4,\d–\d,\d equivalente full frame\.", c5["eql"]) is not None and "stimata" in c5["eql"], c5)
        # ---- 2. "Quanto campo vedi" dialog ----
        pg.evaluate("$('homeFrame').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
        main = pg.evaluate("""()=>{const c=$('hfCar').getBoundingClientRect(),bw=Math.max(c.width,c.height*1.6),bh=bw/1.6,f=$('hfFF'),s=$('hfSel');
            return {ff:[f.offsetWidth/bw,f.offsetHeight/bh],sel:[s.offsetWidth/bw,s.offsetHeight/bh],lab:$('hfSelLab').textContent,ring:(()=>{const m=/scale\\(([\\d.]+)\\)/.exec(document.querySelector('#hfTrack .hf-slide img').style.transform);return m?+m[1]:1})()}}""")
        pg.locator(".hf-exp").click(); pg.wait_for_timeout(900)
        dialog_ok(pg, T, "photo dialog", w, Hh, mob)
        s0 = pg.evaluate(ST)
        m = pg.evaluate("""()=>{const v=document.querySelector('#zMod .zm-v'),f=v.querySelector('.zm-ff'),s=v.querySelector('.zm-sel'),i=v.querySelector('.zm-l img');
            return {ff:[f.offsetWidth,f.offsetHeight],sel:[s.offsetWidth,s.offsetHeight],lab:s.textContent,src:i.getAttribute('src'),hi:i.dataset.hi,nw:i.naturalWidth,
              fc:[f.getBoundingClientRect().x+f.offsetWidth/2-v.getBoundingClientRect().x,f.getBoundingClientRect().y+f.offsetHeight/2-v.getBoundingClientRect().y],vw:v.clientWidth,vh:v.clientHeight}}""")
        q = s0["panes"][0]; zz = s0["z"]
        rel = lambda a, b: abs(a - b) / max(b, 1e-9)
        chk(T + "photo dialog: sensor frames with the same frame-to-photo ratio as the card (FF and your sensor), same label",
            rel(m["ff"][0], main["ff"][0] * q["bw"] * zz) < .02 and rel(m["sel"][0], main["sel"][0] * q["bw"] * zz) < .02 and rel(m["sel"][1], main["sel"][1] * q["bh"] * zz) < .02 and m["lab"] == main["lab"], [m, main, s0])
        chk(T + "photo dialog: same zoom ring magnification as the card (photo scaled, frames not)", abs(s0["e"] - main["ring"]) < 1e-3 and rel(q["Dw"], q["bw"] * zz * main["ring"]) < .002, [s0, main])
        chk(T + "photo dialog: frames centred in the window", abs(m["fc"][0] - m["vw"] / 2) < 2 and abs(m["fc"][1] - m["vh"] / 2) < 2, m)
        chk(T + f"photo dialog: opens zoomed in between 1x and 2x ({zz:.2f}x) so the photo can be moved at once", 1 <= zz <= 2 and (q["Dw"] > q["W"] + 1 or q["Dh"] > q["H"] + 1), s0)
        pg.wait_for_timeout(1500)
        hi = pg.evaluate("()=>{const i=document.querySelector('#zMod .zm-l img');return {src:i.getAttribute('src'),hi:i.dataset.hi,nw:i.naturalWidth}}")
        chk(T + "photo dialog: large version (2400 px, hero/hf-*-2400.webp) loaded in place of the small one", hi["hi"] == "1" and hi["nw"] == 2400 and re.match(r"hero/hf-[a-z]+-2400\.webp$", hi["src"]), hi)
        pg.screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-modale-foto.png"))
        drag(pg, ctx, mob, 140, 50); s1 = pg.evaluate(ST)
        chk(T + "photo dialog: dragging moves the centre point (pointer/touch)", s1["u"] < s0["u"] - .01 and (s1["v"] <= s0["v"] + 1e-9), [s0, s1])
        pg.locator("#zMod .zm-v").first.focus(); pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight"); s2 = pg.evaluate(ST)
        chk(T + "photo dialog: arrow keys move the photo", s2["u"] > s1["u"] + .005, [s1, s2])
        for _ in range(30): pg.keyboard.press("ArrowRight")
        for _ in range(30): pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(100); L = layer(pg)[0]
        chk(T + "photo dialog: clamped to the image (right and bottom edges of the photo reach the window edge, never beyond)",
            abs((L["lx"] + L["lw"]) - L["vw"]) < 1.5 and (L["lh"] <= L["vh"] + 1 or abs((L["ly"] + L["lh"]) - L["vh"]) < 1.5) and L["lx"] <= .5, L)
        pg.screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-modale-foto-spostata.png"))
        pg.locator("#zModIn").click(); pg.wait_for_timeout(100); s3 = pg.evaluate(ST)
        chk(T + "photo dialog: + zooms in (frames grow with the photo)", s3["z"] > s2["z"] * 1.4 - 1e-6 or s3["z"] == 6, [s2, s3])
        pg.locator("#zModC").click(); pg.wait_for_timeout(100); s4 = pg.evaluate(ST)
        chk(T + "photo dialog: \"Centra\" goes back to the centre and the opening zoom", abs(s4["u"] - .5) < 1e-6 and abs(s4["v"] - .5) < 1e-6 and abs(s4["z"] - s4["z0"]) < 1e-6, s4)
        g0 = pg.evaluate("visCar.i"); pg.locator("#zMod .zmod-nav button").nth(1).click(); pg.wait_for_timeout(300)
        chk(T + "photo dialog: next photo also moves the card carousel", pg.evaluate("visCar.i") == (g0 + 1) % 5 and "foto 2 di 5" in pg.evaluate("document.querySelector('#zMod .zmod-gen').textContent"))
        crd = pg.evaluate("()=>({t:document.querySelector('#zMod .zmod-cr').textContent,l:[...document.querySelectorAll('#zMod .zmod-cr a')].map(a=>a.href)})")
        chk(T + "photo dialog: photo credit (author, CC0, Commons page link)", "CC0" in crd["t"] and any("commons.wikimedia.org/wiki/File:" in u for u in crd["l"]), crd)
        tab_trap(pg, T, "photo dialog")
        esc_close(pg, T, "photo dialog", ".hf-exp")
        pg.locator(".hf-exp").click(); pg.wait_for_timeout(300); pg.locator("#zMod [data-zclose]").click(); pg.wait_for_timeout(200)
        chk(T + "photo dialog: the close button closes it", not pg.evaluate("$('zMod').open"))
        # ---- 3. real photo pair ----
        pg.evaluate("$('dfF1').scrollIntoView({block:'center'})"); pg.wait_for_timeout(900)
        src = pg.evaluate("[$('dfP1').getAttribute('src'),$('dfP2').getAttribute('src')]")
        pg.locator("#dfF1 .zm-open").click(); pg.wait_for_timeout(1500)
        dialog_ok(pg, T, "real photos dialog", w, Hh, mob)
        r = pg.evaluate("""()=>{const v=[...document.querySelectorAll('#zMod .zm-v')];return {n:v.length,src:v.map(x=>x.querySelector('img').getAttribute('src')),hi:v.map(x=>x.querySelector('img').dataset.hi),
            nw:v.map(x=>x.querySelector('img').naturalWidth),cap:[...document.querySelectorAll('#zMod figcaption')].map(c=>c.innerText),cr:(document.querySelector('#zMod .zmod-cr')||{}).textContent||'',
            box:v.map(x=>{const b=x.getBoundingClientRect();return [b.x,b.y,b.width,b.height]}),ids:[...document.querySelectorAll('#zMod [id]')].map(e=>e.id)}}""")
        chk(T + "real photos dialog: the two photos of the card, large versions (1920 px)", r["n"] == 2 and r["src"] == [s.replace(".webp", "-1920.webp") for s in src] and r["hi"] == ["1", "1"] and r["nw"] == [1920, 1920], r)
        chk(T + "real photos dialog: captions and credits kept (waiam cia, CC BY 2.0)", "full frame" in r["cap"][0] and "APS-C" in r["cap"][1] and "waiam cia" in r["cr"] and "CC BY 2.0" in r["cr"], r)
        chk(T + "real photos dialog: no duplicated id from the copied captions", not any(i in ("dfA1", "dfA2", "dfN1", "dfB1", "dfB2", "dfN2") for i in r["ids"]), r["ids"])
        bx = r["box"]
        chk(T + ("real photos dialog: side by side" if not mob else "real photos dialog: stacked"),
            (abs(bx[0][1] - bx[1][1]) < 2 and bx[1][0] > bx[0][0] + bx[0][2] - 1) if not mob else (bx[1][1] >= bx[0][1] + bx[0][3] - 1 and abs(bx[0][0] - bx[1][0]) < 2), bx)
        chk(T + f"real photos dialog: photos larger than on the page ({round(bx[0][2])} px wide)", bx[0][2] >= (500 if not mob else 340), bx)
        pg.screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-modale-foto-reali.png"))
        pg.locator("#zModIn").click(); pg.locator("#zModIn").click(); pg.wait_for_timeout(100)
        drag(pg, ctx, mob, -120, -60, 1); pg.wait_for_timeout(200); s = pg.evaluate(ST); L = layer(pg)
        same = all(abs(L[0][k] - L[1][k]) < 1 for k in ("lx", "ly", "lw", "lh")) if L[0]["vw"] == L[1]["vw"] and L[0]["vh"] == L[1]["vh"] else abs((L[0]["vw"] / 2 - L[0]["lx"]) / L[0]["lw"] - (L[1]["vw"] / 2 - L[1]["lx"]) / L[1]["lw"]) < .002
        chk(T + f"real photos dialog: zoom ({s['z']:.2f}x) and pan shared by the two photos (drag on the second moves both)", s["z"] > 2 and s["u"] > .5 and same, [s, L])
        pg.screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-modale-foto-reali-zoom.png"))
        tab_trap(pg, T, "real photos dialog"); esc_close(pg, T, "real photos dialog", "#dfF1 .zm-open")
        pg.locator("#dfP2").click(); pg.wait_for_timeout(400)
        chk(T + "real photos: clicking a photo also opens the dialog", pg.evaluate("$('zMod').open&&$('zMod').dataset.kind==='pair'")); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        # ---- blocks ----
        pg.evaluate("document.querySelector('.dph-row').scrollIntoView({block:'center'})"); pg.wait_for_timeout(700)
        pg.locator("#dof .dph-row figure .zm-open").nth(1).click(); pg.wait_for_timeout(1500)
        r = pg.evaluate("""()=>({n:document.querySelectorAll('#zMod .zm-v').length,nw:[...document.querySelectorAll('#zMod .zm-l img')].map(i=>i.naturalWidth),cap:[...document.querySelectorAll('#zMod figcaption')].map(c=>c.innerText),
            cr:(document.querySelector('#zMod .zmod-cr')||{}).textContent||'',box:[...document.querySelectorAll('#zMod .zm-v')].map(x=>{const b=x.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})})""")
        chk(T + "blocks dialog: f/1,4, f/4, f/22 large (1920 px), credits Alex1ruff CC BY-SA 4.0", r["n"] == 3 and r["nw"] == [1920] * 3 and r["cap"] == ["f/1,4", "f/4", "f/22"] and "Alex1ruff" in r["cr"] and "CC BY-SA 4.0" in r["cr"], r)
        bx = r["box"]; chk(T + ("blocks dialog: three side by side" if not mob else "blocks dialog: stacked"), (abs(bx[0][1] - bx[2][1]) < 2) if not mob else (bx[2][1] > bx[1][1] > bx[0][1]), bx)
        pg.locator("#zModIn").click(); pg.wait_for_timeout(1000)
        pg.screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-modale-cubetti-zoom.png"))
        esc_close(pg, T, "blocks dialog", "#dof .dph-row figure:nth-child(2) .zm-open")
        # ---- 4. depth-of-field scene ----
        pg.evaluate("$('dsim').scrollIntoView({block:'center'})"); pg.wait_for_timeout(400)
        pg.evaluate("v9l.setS(2000)"); pg.wait_for_timeout(200)
        pg.locator("#dsim .dsim-f .zm-open").first.click(); pg.wait_for_timeout(1500)
        dialog_ok(pg, T, "scene dialog", w, Hh, mob)
        def scene():
            return pg.evaluate("""()=>{const v=[...document.querySelectorAll('#zMod .zm-v')];return {mb:[+$('dsA').dataset.blur,+$('dsB').dataset.blur],mw:$('dsA').clientWidth,
              b:v.map(x=>+x.dataset.blur),f:v.map(x=>getComputedStyle(x.querySelector('.zm-bg')).filter),fs:v.map(x=>getComputedStyle(x.querySelector('.zm-sub')).filter),
              Dw:v9l2.state().panes.map(p=>p.Dw),nw:v.map(x=>[x.querySelector('.zm-bg').naturalWidth,x.querySelector('.zm-sub').naturalWidth]),
              cap:[...document.querySelectorAll('#zMod figcaption')].map(c=>c.innerText),main:[$('dsAc').innerText,$('dsBc').innerText],v:$('zmRv').innerText,dv:$('dsV').innerText,
              r:$('zmR').value,dr:$('dsR').value,chart:(document.querySelector('#zMod .dsim-z')||{}).innerHTML===$('dsZ').innerHTML,cr:(document.querySelector('#zMod .zmod-cr')||{}).textContent||''}}""")
        d = scene()
        k0 = [d["Dw"][i] / d["mw"] for i in (0, 1)]
        chk(T + "scene dialog: same blur as the card, scaled with the shown width (both photos, ratio FF / yours unchanged)",
            all(abs(d["b"][i] - d["mb"][i] * k0[i]) < .02 for i in (0, 1)) and d["mb"][1] > 0 and abs(d["b"][0] / d["b"][1] - d["mb"][0] / d["mb"][1]) < .01, d)
        chk(T + "scene dialog: background blurred, subject sharp, large versions loaded (1920 and 1120 px)", all(f.startswith("blur(") for f in d["f"]) and d["fs"] == ["none", "none"] and d["nw"] == [[1920, 1120], [1920, 1120]], d)
        chk(T + "scene dialog: captions, distance, bar chart and credits as on the card", d["cap"] == d["main"] and d["v"] == d["dv"] == "2 m" and d["chart"] and "Alex Neman" in d["cr"] and "Wilfredor" in d["cr"], d)
        pg.screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-modale-zona-nitida.png"))
        pg.evaluate("()=>{const r=$('zmR');r.value='120';r.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.wait_for_timeout(300)
        d2 = scene()
        chk(T + "scene dialog: the distance slider in the dialog moves the subject (card and dialog together, more blur when closer)",
            d2["dr"] == "120" and d2["v"] == d2["dv"] and d2["v"] != d["v"] and d2["cap"] == d2["main"] and d2["mb"][0] > d["mb"][0] and all(abs(d2["b"][i] - d2["mb"][i] * d2["Dw"][i] / d2["mw"]) < .02 for i in (0, 1)), [d, d2])
        pg.locator("#zModIn").click(); pg.wait_for_timeout(200); d3 = scene()
        chk(T + "scene dialog: zooming in scales the blur with the photo (same look, larger)", all(abs(d3["b"][i] / d2["b"][i] - d3["Dw"][i] / d2["Dw"][i]) < .01 for i in (0, 1)) and d3["Dw"][0] > d2["Dw"][0], [d2, d3])
        drag(pg, ctx, mob, -80, -40, 0); pg.wait_for_timeout(1000); L = layer(pg)
        chk(T + "scene dialog: pan shared by the two scenes", abs((L[0]["vw"] / 2 - L[0]["lx"]) / L[0]["lw"] - (L[1]["vw"] / 2 - L[1]["lx"]) / L[1]["lw"]) < .002 and pg.evaluate(ST)["u"] > .5, L)
        pg.screenshot(path=os.path.join(SHOTS, f"v9l2-{w}-modale-zona-nitida-zoom.png"))
        tab_trap(pg, T, "scene dialog"); esc_close(pg, T, "scene dialog", "#dsim .dsim-f .zm-open")
        pg.evaluate("v9l.setS(3000)")
        chk(T + "no horizontal overflow on the page", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        chk(T + "no JavaScript errors", not errs, errs[:3])
        ctx.close()
    # reduced motion
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce", locale="it-IT"); pg = ctx.new_page()
    pg.goto(URL, wait_until="domcontentloaded"); pg.wait_for_timeout(800)
    pg.evaluate("$('homeFrame').scrollIntoView({block:'center'})"); pg.locator(".hf-exp").click(); pg.wait_for_timeout(200)
    td = pg.evaluate("getComputedStyle(document.querySelector('#zMod .zmod-p')).transitionDuration")
    chk("reduced motion: no transition on the dialog", all(float(x.strip().rstrip("s") or 0) == 0 for x in td.split(",")), td)
    ctx.close(); b.close()
print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

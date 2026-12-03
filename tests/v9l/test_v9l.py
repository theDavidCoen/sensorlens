#!/usr/bin/env python3
"""0.12.0 (v9l, revised as v9l.1): the five RCE Foto requests, checked as a visitor at 1280 and 390 px.
1 lens filter by native mount  2 zoom ring  3 real photos with verified licences  4 "Modifica" on the camera
5 depth-of-field scene on real photos. Plus: engine unchanged (byte for byte against the 0.11.0 page, read from
git: tag v0.11.0), parity, build reproducibility, no clipped label (DejaVu Sans), camera updater unchanged.
v9l.1: subject seen from behind (CC BY-SA 4.0), zoom ring only with a zoom lens, common blur factor, subject up to 12 m.
Screenshots in $OUT/v9l/."""
import hashlib, json, os, re, sys, math, subprocess, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
SHOTS = os.path.join(os.environ.get("OUT") or os.path.join(REPO, ".test-output"), "v9l")
SITE = os.path.join(REPO, "site"); CRED = os.path.join(REPO, "docs", "credits", "commons")
def git_show(path):
    for ref in ("v0.11.0", "55f1ad0f2b2e24f253cd898a5b0af414baf63d22"):
        r = subprocess.run(["git", "-C", REPO, "show", f"{ref}:{path}"], capture_output=True)
        if r.returncode == 0: return r.stdout
    raise SystemExit("0.11.0 page not found in git history (tag v0.11.0); run with full history")
os.makedirs(SHOTS, exist_ok=True)
OK, FAIL = [], []
def chk(n, c, info=None):
    (OK if c else FAIL).append(n); print(("PASS " if c else "FAIL ") + n + ("" if c else f"  -> {str(info)[:600]}"))

H = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
H4 = git_show("site/index.html").decode("utf-8")
def engine(h):
    i = h.index('\nconst FF=Math.hypot(36,24);'); a = h.rindex("<script>", 0, i); b = h.index("\n},{timeout:1500});", i); return h[a:b]
chk("engine: calculation region identical byte for byte to 0.11.0 (v9j.4)", engine(H) == engine(H4))
chk("base 0.11.0 page = 942cc2d9...", hashlib.sha256(H4.encode()).hexdigest().startswith("942cc2d9"))
v8 = open(os.path.join(REPO, "src", "v9e", "script_v8.js"), encoding="utf-8").read()
chk("script_v8.js unchanged (f1ec30d2...)", hashlib.sha256(v8.encode()).hexdigest().startswith("f1ec30d2"))
noB64 = re.sub(r"base64,[A-Za-z0-9+/=]+", "", H)
chk("no reference to Lenstip or v9k", not re.search(r"lenstip|v9k", noB64, re.I))
csp = lambda h: re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', h)
chk("CSP unchanged (img-src 'self' data:, no external host)", csp(H) and csp(H4) and csp(H).group(1) == csp(H4).group(1) and "img-src 'self' data:" in csp(H).group(1))
chk("no external image in the markup (no hotlinking)", not re.findall(r'<img[^>]+src="https?://', H))
# mount table
MDB = json.loads(re.search(r'<script type="application/json" id="mountdb">(.*?)</script>', H, re.S).group(1))
CJ = json.load(open(os.path.join(SITE, "fotocamere.json"), encoding="utf-8"))
LJ = json.load(open(os.path.join(SITE, "lenses.json"), encoding="utf-8")) if os.path.exists(os.path.join(SITE, "lenses.json")) else None
ids = [c["id"] for c in CJ["cameras"]]
chk(f"mounts: all {len(ids)} cameras of site/fotocamere.json have a system", all(i in MDB["cameras"] for i in ids), [i for i in ids if i not in MDB["cameras"]][:5])
chk("mounts: no id in the table that is not in the catalogue", set(MDB["cameras"]) <= set(ids), list(set(MDB["cameras"]) - set(ids))[:5])
EV = json.load(open(os.path.join(REPO, "docs", "mounts.json"), encoding="utf-8"))
chk("mounts: every body has a source (official spec page with the quoted line, or product line)", all(r["src"].startswith("http") and (r["evidence"] != "scheda ufficiale" or r["quote"]) for r in EV))
_mb = os.path.join(REPO, "src", "v9l", "mountdb.json")
chk("mounts: the table embedded in the page is src/v9l/mountdb.json and matches docs/mounts.json",
    json.load(open(_mb, encoding="utf-8")) == MDB and {r["id"]: r["system"] for r in EV if r["system"]} == MDB["cameras"])
_B = tempfile.mkdtemp(prefix="sensorlens-v9l-")
open(os.path.join(_B, "index.v9j4.html"), "wb").write(git_show("site/index.html"))
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9l", "build_v9l.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
_v9l = open(os.path.join(_B, "index.v9l.html"), "rb").read() if _r.returncode == 0 else b""
chk("build: src/v9l/build_v9l.py on the 0.11.0 page gives the first 0.12.0 cut (v9l, a6f967a8...)",
    hashlib.sha256(_v9l).hexdigest() == "a6f967a860dfa6b2779fbb181e8460f3167b7306bccef8ee426fa1247dd493e8", _r.stderr[-400:])
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9l1", "build_v9l1.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v9l1/build_v9l1.py on the v9l page gives v9l.1 (0.12.0, af8cb186...)",
    _r.returncode == 0 and hashlib.sha256(open(os.path.join(_B, "index.v9l1.html"), "rb").read()).hexdigest() == "af8cb18633336a51198d868e58f45c2dc95304e15ed0fd4cf0c90ffab477384f", _r.stderr[-400:])
# 0.13.0 is frozen at edf059a4...; 0.14.1 (src/v9m/build_v9m.py) reproduces site/index.html
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9l2", "build_v9l2.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v9l2/build_v9l2.py on the v9l.1 page gives 0.13.0 (edf059a4...)",
    _r.returncode == 0 and hashlib.sha256(open(os.path.join(_B, "index.v9l2.html"), "rb").read()).hexdigest() == "edf059a4d6fc88cd1b6cdac6552470a5d364700e9e53e8021ca57347a664b0a8", _r.stderr[-400:])
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9m", "build_v9m.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v9m/build_v9m.py on the v9l.2 page gives 0.14.1 (409e2221...)",
    _r.returncode == 0 and hashlib.sha256(open(os.path.join(_B, "index.v9m.html"), "rb").read()).hexdigest() == "409e22218cd8801793af2ee466c77064478dbe52575958de95a8ce48ddec7c82", _r.stderr[-400:])
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9m", "build_v9m2.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v9m/build_v9m2.py on the v9m page gives 0.14.2 (efe4d0b9...)",
    _r.returncode == 0 and hashlib.sha256(open(os.path.join(_B, "index.v9m2.html"), "rb").read()).hexdigest() == "efe4d0b9f8b4b4c23335ec5ba74dc58d5a3b232d984e0e1bf0aeffaae00925ac", _r.stderr[-400:])
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9m", "build_v9m3.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v9m/build_v9m3.py on the v9m2 page gives 0.15.0 (3e79e7c9...)",
    _r.returncode == 0 and hashlib.sha256(open(os.path.join(_B, "index.v9m3.html"), "rb").read()).hexdigest() == "3e79e7c947d35992396415f06f7d43a76e002b62a6278105a2bc4cef9c5cd7e9", _r.stderr[-400:])
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9n", "build_v9n.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v9n/build_v9n.py on the v9m3 page gives 0.16.0 (a2b64058...)",
    _r.returncode == 0 and hashlib.sha256(open(os.path.join(_B, "index.v9n.html"), "rb").read()).hexdigest() == "a2b640586f05fdb356435396d9bbab19c4fdd370a33969637b784fcef9f69026", _r.stderr[-400:])
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v9o", "build_v9o.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v9o/build_v9o.py on the v9n page gives the frozen 0.17.0 page (2dcbf483...)",
    _r.returncode == 0 and hashlib.sha256(open(os.path.join(_B, "index.v9o.html"), "rb").read()).hexdigest() == "2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a", _r.stderr[-400:])
_r = subprocess.run([sys.executable, os.path.join(REPO, "src", "v2", "build_v2.py")], env=dict(os.environ, SENSORLENS_BUILD_DIR=_B), capture_output=True, text=True)
chk("build: src/v2/build_v2.py on the frozen 0.17.0 page reproduces site/index.html byte for byte",
    _r.returncode == 0 and open(os.path.join(_B, "index.v2.html"), "rb").read() == open(os.path.join(SITE, "index.html"), "rb").read(), _r.stderr[-400:])
import shutil; shutil.rmtree(_B, True)
# photos and licences
PH = json.loads(re.search(r'const PH=(\{.*?\});', H).group(1)) if re.search(r'const PH=(\{.*?\});', H) else None
if PH is None:
    m = re.search(r'"m":\[\{"f":.*?\]\,"b":\[.*?\]\}', H); PH = json.loads("{" + m.group(0)) if m else None
chk("photos: embedded list (series m and b)", PH and len(PH["m"]) == 8 and len(PH["b"]) == 3, PH and {k: len(v) for k, v in PH.items()})
ALLOWED = {"CC0": "creativecommons.org/publicdomain/zero/1.0", "CC BY 2.0": "creativecommons.org/licenses/by/2.0", "CC BY-SA 4.0": "creativecommons.org/licenses/by-sa/4.0"}
bad = []
for s in ("m", "b"):
    for p in PH[s]:
        if p["license"] not in ALLOWED or ALLOWED[p["license"]] not in p["license_url"] or not p["page"].startswith("https://commons.wikimedia.org/wiki/File:") or not p["author"]:
            bad.append(p)
        if not os.path.exists(os.path.join(SITE, p["src"])): bad.append(("missing", p["src"]))
chk("photos: only CC0 / CC BY / CC BY-SA, Commons page, author, local file in site/", not bad, bad[:3])
evd = CRED
lic = []
for f in sorted(os.listdir(evd)):
    if f in ("series.json", "scene.json"): continue
    j = json.load(open(os.path.join(evd, f), encoding="utf-8"))
    em = j["imageinfo"]["extmetadata"]
    ls = (em.get("LicenseShortName") or {}).get("value", ""); lu = (em.get("LicenseUrl") or {}).get("value", "")
    lic.append((f, ls, lu, "NC" in ls or "ND" in ls))
chk("photos: Commons extmetadata saved for every photo, licence CC BY 2.0 / CC BY-SA 4.0 / CC0, no NC/ND",
    len(lic) == 13 and all(l[1] in ("CC BY 2.0", "CC BY-SA 4.0", "CC0") and not l[3] for l in lic), lic)
SCJ = json.load(open(os.path.join(evd, "scene.json"), encoding="utf-8"))
_sw = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read()
chk("depth-of-field scene: background CC0, subject CC BY-SA 4.0 (extmetadata), local files in site/hero and in the SW precache",
    SCJ["scene-bg"]["license"] == "CC0" and SCJ["scene-subject"]["license"] == "CC BY-SA 4.0" and SCJ["scene-subject"]["title"] == "File:Blond woman from behind.png"
    and all(os.path.exists(os.path.join(SITE, "hero", f)) for f in ("dof-scene-bg.webp", "dof-scene-person.webp"))
    and '"hero/dof-scene-bg.webp"' in _sw and '"hero/dof-scene-person.webp"' in _sw, SCJ)
chk("v9l.1 subject: not identifiable (seen from behind), no personality-rights template, no \"review needed\" category, field renamed to personality_template",
    SCJ["scene-subject"]["identifiable"] is False and SCJ["scene-subject"]["personality_template"] is False and "personality" not in SCJ["scene-subject"]
    and not any(re.search(r"review|unsplash", c, re.I) for k in ("scene-bg", "scene-subject") for c in SCJ[k]["categories"]), SCJ["scene-subject"])
chk("v9l.1: the old portrait is gone (no dof-scene-subject.webp in site/, page and SW; no Unsplash or Brooke Cagle)",
    not os.path.exists(os.path.join(SITE, "hero", "dof-scene-subject.webp")) and "dof-scene-subject" not in H and "dof-scene-subject" not in _sw
    and not re.search(r"unsplash|Brooke Cagle", H, re.I))
from PIL import Image
_s = Image.open(os.path.join(SITE, "hero", "dof-scene-person.webp"))
_a = _s.getchannel("A"); _h = _a.histogram()
chk("cut-out subject: WebP with alpha, transparent top corners, solid bottom edge (head to mid back)",
    _s.mode == "RGBA" and _a.getpixel((2, 2)) == 0 and _a.getpixel((_s.width - 3, 2)) == 0 and _a.getpixel((_s.width // 2, _s.height - 1)) == 255 and _h[0] > 1000 and _h[255] > 1000)
chk("markup: subject size in the page = file size", f'src="hero/dof-scene-person.webp" alt="" width="{_s.width}" height="{_s.height}"' in H)
cr = open(os.path.join(REPO, "CREDITS.md"), encoding="utf-8").read()
chk("CREDITS.md: authors, licences and links", all(x in cr for x in ("waiam cia", "Alex1ruff", "CC BY 2.0", "CC BY-SA 4.0", "creativecommons.org/licenses/by/2.0", "creativecommons.org/licenses/by-sa/4.0",
    "Wilfredor", "CC0", "Promenade_des_Premiers_Ministres", "Alex Neman", "Blond_woman_from_behind", "dof-scene-person.webp")) and "Smiling_woman" not in cr and "rawpixel" not in cr
    and "Brooke Cagle" not in cr and "Man_in_denim" not in cr)
sw = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read()
chk("SW: cache sensorlens-v2-1 (0.17.0), deletes the previous sensorlens-* caches (v9m-7 included)", 'const VERSION = "sensorlens-v2-1";' in sw and 'k.startsWith("sensorlens-") && !k.startsWith(VERSION + "-")' in sw and "opticallimits-logo.png" not in sw)
chk("page: \"Simulazione illustrativa su foto reali\" notice and the declared x3 amplification", "Simulazione illustrativa su foto reali" in H and "amplificato 3 volte per entrambi i sensori" in H)
chk("page: no vector figure left in the scene (no \"fiori / lampione / alberi\")", not re.search(r"fiori|lampione|alberi a 40", H))
chk("page: common blur reduction and the 12 m limit declared in the note", "tutte e due vengono ridotte con lo stesso fattore" in H and "fino a 12 m, sempre davanti allo sfondo" in H)
chk("page: no 1x to 3x simulation left for primes (no \"sim\" mode, no \"Ingrandimento\")", '"sim"' not in H and "Ingrandimento ×" not in H and "fino a 3 volte" not in H)
PV = open(os.path.join(SITE, "privacy-cookie.html"), encoding="utf-8").read()
chk("privacy page: credit links to Flickr and Creative Commons, date updated (25 November 2026)",
    'href="https://www.flickr.com/"' in PV and 'href="https://creativecommons.org/"' in PV and "Ultimo aggiornamento: 25 novembre 2026." in PV and "unsplash" not in PV.lower())

UPD = os.path.join(REPO, "tools", "updater", "sensorlens_cameras_update.py")
chk("camera updater unchanged since 0.11.0: the mount filter needs no updater change", open(UPD, "rb").read() == git_show("tools/updater/sensorlens_cameras_update.py"))
chk("updater: fotocamere.json has (and needs) no mount field; the page uses its own table by id", not any("mount" in c or "m" in c for c in CJ["cameras"]))
# ---- browser ----
FONT = ':root{--font:"DejaVu Sans"!important}'
def newpg(b, w, mob, font=True):
    ctx = b.new_context(viewport={"width": w, "height": 900 if not mob else 844}, is_mobile=mob, has_touch=mob, locale="it-IT", device_scale_factor=1 if not mob else 2)
    if font: ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent=%s;document.head.appendChild(s)})" % json.dumps(FONT))
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until="domcontentloaded"); pg.wait_for_timeout(800)
    return ctx, pg, errs
CAMS = """(re)=>{const c=visCam.db().L.find(c=>c.st==='ok'&&new RegExp(re).test(c.n));return c&&c.id}"""
def camPick(pg, rx):
    cid = pg.evaluate(CAMS, rx); pg.evaluate("(id)=>visCam.pick(visCam.db().byId.get(id))", cid); pg.wait_for_timeout(150); return cid
def lensState(pg):
    return pg.evaluate("""()=>{const r=searchLenses('','','',null,1e9);const ms=[...new Set(r.top.map(l=>l.m))].sort();
      const nl=DB.L.length;return {total:r.total,mounts:ms,note:$('mountN').hidden?'':$('mountN').innerText,nl,
      fm:[...$('fm').options].filter(o=>!o.hidden&&o.value).map(o=>o.value).sort(),cat:$('catN')?$('catN').innerText:''}}""")
def fits(pg, sel):
    return pg.evaluate("""(sel)=>[...document.querySelectorAll(sel)].filter(e=>e.offsetParent!==null&&e.getClientRects().length)
      .map(e=>[sel,e.id||e.className,(e.innerText||'').slice(0,60),e.scrollWidth,e.clientWidth]).filter(r=>r[3]>r[4]+1)""", sel)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME") or None)
    for w, mob in ((1280, False), (390, True)):
        T = f"[{w}] "
        ctx, pg, errs = newpg(b, w, mob)
        fam = pg.evaluate("getComputedStyle($('zV')).fontFamily"); chk(T + "DejaVu Sans forced", "DejaVu" in fam, fam)
        # parity
        r = pg.evaluate("()=>{visCam.drop();choose('apsc-fuji');complete(2);$('foc').value='23';$('ap').value='1,8';$('foc').dispatchEvent(new Event('input',{bubbles:true}));$('ap').dispatchEvent(new Event('input',{bubbles:true}));complete(0);complete(1);flush()}"); pg.wait_for_timeout(500); r = pg.evaluate("document.body.innerText")
        chk(T + "parity: 23 mm f/1,8 on APS-C 1.5x = 35 mm f/2,8", "35 mm" in r and "f/2,8" in r)
        # 1. lens filter by mount
        DBL = pg.evaluate("DB.L.map(l=>l.m)")
        cnt = lambda ms: sum(1 for m in DBL if m in ms)
        cases = [("Fujifilm X-E5$", ["Fujifilm X"], "Fujifilm X"), ("Sony A7 IV$", ["Sony E (APS-C)", "Sony FE"], "Sony E"),
                 ("Nikon Z6 ?II$|Nikon Z ?6 ?II$|Nikon Z6$", ["Nikon Z", "Nikon Z (DX)"], "Nikon Z"), ("OM-D E-M10 Mark (III|IV)|Lumix G9$|DC-G9$", ["Micro 4/3"], "Micro 4/3"),
                 ("GFX ?100S$|GFX ?50S II$", ["Fujifilm G (GFX)"], "Fujifilm G (GFX)"), ("X2D|907X", ["Hasselblad XCD"], "Hasselblad XCD"),
                 ("EOS R6$|EOS R6 Mark II$", ["Canon RF", "Canon RF-S"], "Canon RF"), ("EOS 5D Mark III", ["Canon EF"], "Canon EF"), ("EOS 800D|800D$", ["Canon EF", "Canon EF-S"], "Canon EF-S")]
        for rx, ms, lab in cases:
            cid = camPick(pg, rx)
            if not cid: chk(T + f"mount filter: camera {rx} in the catalogue", False, rx); continue
            s = lensState(pg); want = sorted(m for m in ms if cnt([m]))
            chk(T + f"mount filter {cid}: only {'+'.join(ms)} ({s['total']}), note \"{s['total']} obiettivi compatibili con attacco {lab}\"",
                s["mounts"] == want and s["total"] == cnt(ms) and f"{cnt(ms)} obiettivi compatibili con attacco {lab}" in s["note"] and s["fm"] == want and "senza adattatori" in s["note"], s)
        cid = camPick(pg, "Nikon 1 J1|Nikon 1")
        if cid:
            s = lensState(pg); chk(T + "mount filter Nikon 1: 0 lenses, explained", s["total"] == 0 and "0 obiettivi compatibili" in s["note"] and "Focale in mm" in s["note"], s)
        # format-only path: no filter
        pg.evaluate("()=>{visCam.drop();visCam.tab('fmt');choose('apsc-fuji');complete(2)}"); pg.wait_for_timeout(150)
        s = lensState(pg); chk(T + "format only: no filter, no note (whole catalogue)", s["total"] == s["nl"] and s["note"] == "" and len(s["fm"]) >= 20, s)
        # camera not in the table (new from the updater): no filter + note
        r = pg.evaluate("""()=>{const D=visCam.db();const cams=D.L.map(({i,_k,_k2,...x})=>x);
            cams.push({id:'fujifilm-x-e9-test',b:'Fujifilm',n:'Fujifilm X-E9 (test)',u:'/x/',st:'ok',fmt:'apsc-fuji',sw:23.5,sh:15.7,mp:40.2,src:'https://example.com/',chk:'2026-11-23',sourceType:'official'});
            visCam.setDB({updated_at:D.upd,base:D.base,cameras:cams});visCam.pick(visCam.db().byId.get('fujifilm-x-e9-test'));
            const r=searchLenses('','','',null,1e9);return {total:r.total,nl:DB.L.length,note:$('mountN').innerText,hid:$('mountN').hidden}}""")
        chk(T + "new camera not in the table: no filter and the \"non è verificato\" note", r["total"] == r["nl"] and "non è verificato" in r["note"] and not r["hid"], r)
        # catalogue regenerated by the camera updater 1.3 (site/fotocamere.json, no mount field): the filter works the same
        r = pg.evaluate("""(d)=>{visCam.setDB(d);visCam.pick(visCam.db().byId.get('fujifilm-x-e5'));const r=searchLenses('','','',null,1e9);
            return {gen:d.generator,total:r.total,ms:[...new Set(r.top.map(l=>l.m))],note:$('mountN').innerText}}""", CJ)
        chk(T + "updater 1.3: with the catalogue regenerated by the updater the filter stays (X-E5 -> only Fujifilm X)", r["ms"] == ["Fujifilm X"] and r["total"] == cnt(["Fujifilm X"]) and str(r["gen"]).endswith("/1.3"), r)
        pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(800)
        # 4. "Modifica"
        camPick(pg, "Fujifilm X-E5$")
        pg.evaluate("()=>{const l=DB.L.find(l=>/XF 23mm f\\/2 R/.test(l.n));pick(l)}"); pg.wait_for_timeout(200)
        pg.evaluate("visOpen(2)"); pg.wait_for_timeout(350)
        st = lambda: pg.evaluate("""()=>({cam:visCam.get()&&visCam.get().id,lens:S.lens&&S.lens.n,ap:$('ap').value,sel:S.sel,locked:visCam.locked(),edit:document.body.classList.contains('cam-edit'),
            warn:$('lensWarn').hidden?'':$('lensWarn').innerText,warnC:$('lensWarnC').hidden?'':$('lensWarnC').innerText,
            chips:!!($('chips')&&$('chips').offsetParent),fmtTab:!!(document.querySelector('#camSeg')&&document.querySelector('#camSeg').offsetParent),cq:!!$('cq').offsetParent,ed3:!!($('ed3')&&$('ed3').offsetParent),
            modB:!!($('camEditB')&&$('camEditB').offsetParent),again:!!($('camAgain')&&$('camAgain').offsetParent)})""")
        lg = pg.evaluate("""()=>[...document.querySelectorAll('#qLogos .qlogo')].map(b=>[b.dataset.brand,b.hidden,DB.L.some(l=>l.b===b.dataset.brand&&l.fmt===b.dataset.fmt&&l.m==='Fujifilm X')])""")
        chk(T + "brand logos with the X-E5: only brands with X-mount lenses visible (Sony hidden)", lg and all(h == (not has) for br, h, has in lg) and any(h for br, h, has in lg if br == "Sony"), lg)
        s0 = st(); chk(T + "Modifica: button next to \"Ricomincia\" with a chosen camera", s0["modB"] and s0["again"] and s0["locked"], s0)
        chk(T + "Modifica: untouched, the sensor stays locked (no manual format, ed3 hidden)", not s0["chips"] and not s0["fmtTab"] and not s0["ed3"] and not s0["cq"], s0)
        pg.locator("#camEditB").click(); pg.wait_for_timeout(350); s1 = st()
        chk(T + "Modifica: opens the camera search without Ricomincia; formats still not selectable", s1["edit"] and s1["cq"] and not s1["chips"] and not s1["fmtTab"] and s1["lens"] and s1["locked"], s1)
        if w == 1280: pg.locator("#paneC").screenshot(path=os.path.join(SHOTS, "v9l-1280-modifica.png"))
        pg.fill("#cq", "X-T5"); pg.wait_for_timeout(450); pg.locator("#cres .opt").first.click(); pg.wait_for_timeout(350); s2 = st()
        chk(T + "Modifica -> X-T5: lens XF 23mm f/2 and f/2 stay, no warning", s2["cam"] == "fujifilm-x-t5" and s2["lens"] == "Fujifilm XF 23mm f/2 R WR" and s2["ap"] == "2" and not s2["warn"] and not s2["edit"], s2)
        pg.evaluate("visOpen(2)"); pg.wait_for_timeout(300); pg.locator("#camEditB").click(); pg.wait_for_timeout(300)
        pg.locator("#camEditX").click(); pg.wait_for_timeout(300); s3 = st()
        chk(T + "Modifica -> Annulla: same camera and lens", s3["cam"] == "fujifilm-x-t5" and s3["lens"] and not s3["edit"], s3)
        pg.evaluate("visOpen(2)"); pg.wait_for_timeout(300); pg.locator("#camEditB").click(); pg.wait_for_timeout(300)
        pg.fill("#cq", "Sony A7 IV"); pg.wait_for_timeout(450); pg.locator("#cres .opt").first.click(); pg.wait_for_timeout(350); s4 = st()
        chk(T + "Modifica -> Sony A7 IV: X lens removed with a warning, aperture stays, full frame format from the camera",
            s4["cam"] == "sony-a7-iv" and s4["lens"] is None and "non si monta su Sony A7 IV" in s4["warn"] and s4["warn"] == s4["warnC"] and s4["ap"] == "2" and s4["sel"] == "ff" and s4["locked"], s4)
        if mob:
            pg.locator("#csel").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
            pg.screenshot(path=os.path.join(SHOTS, "v9l-390-modifica-avviso.png"))
        r = pg.evaluate("()=>{$('again').click();return {cam:visCam.get(),warn:$('lensWarn').hidden&&$('lensWarnC').hidden,edit:document.body.classList.contains('cam-edit')}}")
        chk(T + "Ricomincia: everything reset, warnings gone", r["cam"] is None and r["warn"] and not r["edit"], r)
        # B2: with a complete flow the result card is scrolled into the upper 35% of the viewport (threshold
        # changed from 60% in 0.12.0 because the zoom ring makes the hero row taller)
        chk(T + "B2: showResult() scroll threshold is 35% of the viewport height", "b.top>innerHeight*.35)r.scrollIntoView(" in H and "b.top>innerHeight*.6)r.scrollIntoView(" not in H)
        pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(800)
        camPick(pg, "Fujifilm X-E5$")
        pg.evaluate("()=>{setMode('rce');visOpen(0)}"); pg.wait_for_timeout(250)
        pg.fill("#q", "XF 23mm f/2"); pg.wait_for_timeout(450)
        _n = pg.evaluate("()=>[...document.querySelectorAll('#lres .opt')].map(o=>o.innerText.replace(/\\s+/g,' '))")
        _i = next((k for k, n in enumerate(_n) if "23mm f/2 R" in n), None)
        if _i is not None:
            pg.locator("#lres .opt").nth(_i).click(); pg.wait_for_timeout(900)
            pg.evaluate("""(t)=>new Promise(res=>{let last=scrollY,same=0;const t0=Date.now();
              const iv=setInterval(()=>{if(scrollY===last){same+=50}else{same=0;last=scrollY}
                if(same>=300||Date.now()-t0>t){clearInterval(iv);res()}},50)})""", 4000)
        _t = pg.evaluate("()=>{const e=document.querySelector('#rapido');return e?Math.round(e.getBoundingClientRect().top):null}"); _vh = pg.evaluate("innerHeight")
        chk(T + "B2: X-E5 + XF 23mm f/2 from the list, result card in the upper 35% of the viewport", _i is not None and _t is not None and -5 <= _t <= max(200, _vh * .35), (_i, _t, _vh))
        pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(800)
        # 2. zoom ring (v9l.1: only with a zoom lens)
        camPick(pg, "Fujifilm X-E5$")
        zvis = lambda: pg.evaluate("()=>{const w=$('zWrap');return {hidden:w.hidden,shown:!!w.offsetParent,mode:v9l.zoom().mode,tf:[...document.querySelectorAll('#hfTrack .hf-slide img')].map(i=>i.style.transform).join('')}}")
        z = zvis(); chk(T + "ring: no lens chosen -> no zoom ring and no simulation", z["hidden"] and not z["shown"] and z["mode"] == "none" and "scale" not in z["tf"], z)
        pg.evaluate("()=>{const l=DB.L.find(l=>l.m==='Fujifilm X'&&l.f1===18&&l.f2===55);pick(l)}"); pg.wait_for_timeout(300)
        pg.evaluate("$('zRing').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
        fr = lambda: pg.evaluate("""()=>{const q=s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect(),o=document.querySelector('.hf-stage').getBoundingClientRect();return [r.x-o.x,r.y-o.y,r.width,r.height].map(v=>Math.round(v))};
            const im=document.querySelector('#hfTrack .hf-slide img');return {ff:q('.hf-ff'),sel:q('.hf-sel'),tf:im?im.style.transform:'',zf:S.zf,foc:$('foc').value,zv:$('zV').innerText,now:$('zRing').getAttribute('aria-valuenow')}}""")
        a0 = fr()
        e18 = pg.evaluate("nf(18*FI[S.sel].c,0)")
        chk(T + f"ring (XF 18-55 zoom): label \"18 mm · ≈ {e18} mm equivalenti\" (focal length x engine crop)", a0["zv"] == f"18 mm · ≈ {e18} mm equivalenti", a0)
        bb = pg.locator("#zRing").bounding_box()
        if mob:
            cdp = ctx.new_cdp_session(pg); y = bb["y"] + bb["height"] / 2; x0 = bb["x"] + bb["width"] * .7
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y}]})
            for i in range(1, 11): cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 - i * 18, "y": y}]}); pg.wait_for_timeout(20)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        else:
            pg.mouse.move(bb["x"] + bb["width"] * .7, bb["y"] + bb["height"] / 2); pg.mouse.down()
            for i in range(1, 11): pg.mouse.move(bb["x"] + bb["width"] * .7 - i * 18, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(20)
            pg.mouse.up()
        pg.wait_for_timeout(400); a1 = fr()
        exp = a1["zf"] and round(a1["zf"] * 1.53) if a1["zf"] else None
        chk(T + f"ring ({'touch' if mob else 'mouse'}): dragging zooms in, the calculation follows (focal length field) and the photo enlarges",
            a1["zf"] > a0["zf"] and a1["foc"].replace(",", ".").startswith(("%g" % a1["zf"]).split(".")[0]) and "scale(" in a1["tf"] and a1["zv"].startswith(("%g mm" % a1["zf"]).replace(".", ",")), [a0, a1])
        chk(T + "ring: the sensor frames stay the same on the photo", a0["ff"] == a1["ff"] and a0["sel"] == a1["sel"] and a0["ff"] is not None, [a0, a1])
        mm_eq = int(re.search(r"≈ (\d+) mm", a1["zv"]).group(1)); chk(T + "ring: equivalent mm = focal length x engine crop", abs(mm_eq - a1["zf"] * pg.evaluate("FI[S.sel].c")) <= .51, a1)
        if w == 1280:
            pg.evaluate("$('hfTrack').closest('section,.card,div').scrollIntoView({block:'start'})"); pg.wait_for_timeout(200)
            pg.evaluate("$('zRing').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(SHOTS, "v9l-1280-ghiera-zoom.png"))
        pg.focus("#zRing"); [pg.keyboard.press("End")]; pg.wait_for_timeout(200)
        chk(T + "ring: keyboard (End -> 55 mm)", pg.evaluate("S.zf") == 55)
        if mob:
            pg.keyboard.press("Home"); pg.wait_for_timeout(150)
            pg.evaluate("$('zRing').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
            pg.screenshot(path=os.path.join(SHOTS, "v9l-390-ghiera-zoom.png"))
        # prime (v9l.1): no ring, no simulation, the photo is not enlarged, the calculation stays at 23 mm
        pg.evaluate("()=>{const l=DB.L.find(l=>/XF 23mm f\\/2 R/.test(l.n));pick(l)}"); pg.wait_for_timeout(300)
        z = zvis(); z1 = fr()
        chk(T + "ring with a prime (XF 23mm f/2): no zoom ring, no 1x to 3x simulation, photo not enlarged, calculation at 23 mm",
            z["hidden"] and not z["shown"] and z["mode"] == "none" and "scale" not in z["tf"] and z1["foc"] == "23", [z, z1])
        pg.evaluate("$('hfTrack').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
        pg.screenshot(path=os.path.join(SHOTS, f"v9l-{w}-obiettivo-fisso-senza-ghiera.png"))
        # back to a zoom lens: the ring comes back with the real focal length range
        pg.evaluate("()=>{const l=DB.L.find(l=>l.m==='Fujifilm X'&&l.f1===18&&l.f2===55);pick(l)}"); pg.wait_for_timeout(300)
        z = zvis(); zz = pg.evaluate("v9l.zoom()")
        chk(T + "ring with a zoom again (XF 18-55): ring visible, range = real focal lengths 18 to 55 mm", not z["hidden"] and z["shown"] and zz["mode"] == "lens" and zz["min"] == 18 and zz["max"] == 55, [z, zz])
        pg.evaluate("()=>{const l=DB.L.find(l=>/XF 23mm f\\/2 R/.test(l.n));pick(l)}"); pg.wait_for_timeout(300)
        # 3. real photos
        pg.evaluate("$('dfF1').scrollIntoView({block:'center'})"); pg.wait_for_timeout(900)
        r = pg.evaluate("""()=>({s1:$('dfP1').getAttribute('src'),s2:$('dfP2').getAttribute('src'),ph:[$('dfF1').classList.contains('ph'),$('dfF2').classList.contains('ph')],
            nw:[$('dfP1').naturalWidth,$('dfP2').naturalWidth],n1:$('dfN1').innerText,n2:$('dfN2').innerText,cred:$('dfCred').innerText,links:[...$('dfCred').querySelectorAll('a')].map(a=>a.href),
            ser:[...document.querySelectorAll('.dph-ser img')].map(i=>i.naturalWidth),serc:document.querySelector('.dph-ser .dph-cred').innerText,svg:getComputedStyle($('dfS1')).display})""")
        chk(T + "real photos: f/2 (your f-number) and f/2,8 (closest to the f/3,1 equivalent), served by the site, instead of the drawing",
            r["s1"] == "hero/dof-m-f2-0.webp" and r["s2"] == "hero/dof-m-f2-8.webp" and all(r["ph"]) and min(r["nw"]) == 768 and r["svg"] == "none" and "f/3,1" in r["n2"], r)
        chk(T + "real photos: attribution under the photos (author, CC BY 2.0 licence, Commons and licence links)",
            "waiam cia" in r["cred"] and "CC BY 2.0" in r["cred"] and any("commons.wikimedia.org/wiki/File:" in u for u in r["links"]) and any("creativecommons.org/licenses/by/2.0" in u for u in r["links"]), r)
        pg.evaluate("$('dph-ser')||document.querySelector('.dph-ser').scrollIntoView({block:'center'})"); pg.wait_for_timeout(700)
        r2 = pg.evaluate("()=>({ser:[...document.querySelectorAll('.dph-ser img')].map(i=>i.naturalWidth),serc:document.querySelector('.dph-ser .dph-cred').innerText})")
        chk(T + "blocks series f/1,4 · f/4 · f/22 loaded, credits Alex1ruff CC BY-SA 4.0", r2["ser"] == [768, 768, 768] and "Alex1ruff" in r2["serc"] and "CC BY-SA 4.0" in r2["serc"], r2)
        if w == 1280:
            pg.evaluate("document.querySelector('.dfr').closest('section,div').scrollIntoView({block:'start'})"); pg.evaluate("$('dfF1').scrollIntoView({block:'start'});scrollBy(0,-120)"); pg.wait_for_timeout(400)
            pg.screenshot(path=os.path.join(SHOTS, "v9l-1280-foto-reali.png"))
        # 5. depth-of-field scene
        pg.evaluate("$('dsim').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
        d = pg.evaluate("""()=>{const L=23,A=2,f=FI[S.sel],c=f.c,coc=x=>x/1500,dof=(Lm,N,dg,s)=>{const C=coc(dg),Hh=Lm*Lm/(N*C)+Lm;return [s*(Hh-Lm)/(Hh+s-2*Lm),s<Hh?s*(Hh-Lm)/(Hh-s):1/0]};
            v9l.setS(3000);const dg=Math.hypot(f.w,f.h);const a=dof(L*c,A,Math.hypot(36,24),3000),b=dof(L,A,dg,3000),e=dof(L*c,A*c,Math.hypot(36,24),3000);
            const sd=id=>[+$(id).dataset.blur];
            return {a,b,e,ca:$('dsAc').innerText,cb:$('dsBc').innerText,v:$('dsV').innerText,sa:sd('dsA'),sb:sd('dsB'),z:$('dsZ').querySelectorAll('rect').length,n:$('dsimN').innerText,
              fA:getComputedStyle($('dsA').querySelector('.dsbg')).filter,fS:getComputedStyle($('dsA').querySelector('.dssub')).filter,
              nw:[...document.querySelectorAll('.dsph img')].map(i=>i.naturalWidth),cred:$('dsCred').innerText,cl:[...$('dsCred').querySelectorAll('a')].map(a=>a.href),
              vh:(()=>{const r=document.createRange();r.selectNodeContents($('dsV'));const q=[...r.getClientRects()];return [new Set(q.map(x=>Math.round(x.top))).size,$('dsV').getBoundingClientRect().height]})(),ruler:$('dsZ').textContent}}""")
        chk(T + "DoF scene: your 23 mm f/2 APS-C = 35 mm f/3,1 FF (same sharp zone, thin-lens formula)", abs(d["b"][0] - d["e"][0]) / d["e"][0] < .02 and abs(d["b"][1] - d["e"][1]) / d["e"][1] < .02, d)
        chk(T + "DoF scene: captions with the computed limits, subject at 3 m", "3 m" in d["v"] and "zona nitida" in d["ca"] and "zona nitida" in d["cb"] and d["z"] >= 2, d)
        chk(T + "DoF scene: background blurrier on full frame at the same f-number", max(d["sa"]) > max(d["sb"]) > 0, d)
        chk(T + "DoF scene: declared as an illustrative simulation", d["n"].startswith("Simulazione illustrativa su foto reali"), d["n"][:80])
        chk(T + "DoF scene: real photos loaded (background 960, subject 560), CSS blur on the background, sharp subject",
            d["nw"] == [960, 560, 960, 560] and d["fA"].startswith("blur(") and d["fS"] == "none", d)
        chk(T + "DoF scene: attribution under the scene (Wilfredor CC0, Alex Neman CC BY-SA 4.0, Commons pages, licence links)",
            "Wilfredor" in d["cred"] and "Alex Neman" in d["cred"] and "CC BY-SA 4.0" in d["cred"] and "CC0" in d["cred"] and "Brooke" not in d["cred"]
            and sum("commons.wikimedia.org/wiki/File:" in u for u in d["cl"]) == 2 and any("publicdomain/zero" in u for u in d["cl"]) and any("licenses/by-sa/4.0" in u for u in d["cl"]), d)
        chk(T + "DoF scene: ruler with \"sfondo (≈ 15 m)\" and none of the old scene objects", "sfondo (≈ 15 m)" in d["ruler"] and "lampione" not in d["ruler"], d["ruler"])
        chk(T + "DoF scene: distance value on a single line", d["vh"][0] == 1 and d["vh"][1] < 30, d["vh"])
        r2 = pg.evaluate("""()=>{v9l.setS(1000);const a=+$('dsA').dataset.blur;v9l.setS(5000);const b=+$('dsA').dataset.blur;v9l.setS(3000);return [a,b]}""")
        chk(T + "DoF scene: a closer subject blurs the background more", r2[0] > r2[1] > 0, r2)
        # v9l.1: subject distance up to 12 m, always in front of the background (about 15 m)
        r3 = pg.evaluate("()=>{const L=v9l;$('dsR').value='1000';$('dsR').dispatchEvent(new Event('input',{bubbles:true}));const s=v9l.dof().s;v9l.setS(20000);const s2=v9l.dof().s;v9l.setS(3000);return {smax:L.SMAX,dbg:L.DBG,s,s2}}")
        chk(T + "DoF scene: slider at the end = 12 m, below the background distance (15 m); 20 m is clamped to 12 m",
            r3["smax"] == 12000 and r3["smax"] < r3["dbg"] and abs(r3["s"] - 12000) < 1 and abs(r3["s2"] - 12000) < 1, r3)
        # v9l.1: when the stronger blur exceeds 40 px, both scenes are scaled by the same factor (ratio unchanged)
        r4 = pg.evaluate("""()=>{const A=$('dsA'),B=$('dsB'),f=FI[S.sel],dF=Math.hypot(36,24),dS=Math.hypot(f.w,f.h);
            const out=[];for(const [L,N,s] of [[23,2,3000],[50,1.2,600],[90,1.4,600],[23,8,8000]]){
              const a=v9l.dsPhoto(A,L*f.c,N,dF,s),b=v9l.dsPhoto(B,L,N,dS,s),k=v9l.dsBlur([A,B],[a,b]);
              out.push({raw:[a.sd,b.sd],shown:[+A.dataset.blur,+B.dataset.blur],k,
                tf:[A.querySelector('.dsbg').style.transform,B.querySelector('.dsbg').style.transform]})}
            v9l.setS(3000);return out}""")
        okr = all(abs(max(o["shown"]) - min(40, max(o["raw"]))) < .01 and (min(o["raw"]) < 1e-6 or abs(o["shown"][0] / o["shown"][1] - o["raw"][0] / o["raw"][1]) < .01 * o["raw"][0] / o["raw"][1]) and o["tf"] == ["", ""] for o in r4)
        chk(T + "DoF scene: blur capped at 40 px with one common factor, FF / your sensor ratio unchanged, no blur-dependent scaling",
            okr and any(o["k"] < 1 for o in r4) and any(o["k"] == 1 for o in r4), r4)
        _bg = pg.evaluate("()=>{const p=$('dsA').getBoundingClientRect(),g=$('dsA').querySelector('.dsbg').getBoundingClientRect();return [g.left-p.left,p.right-g.right,g.top-p.top,p.bottom-g.bottom]}")
        chk(T + "DoF scene: background 44 px wider than the frame on every side (blurred edges never show)", all(abs(x + 44) < 1.5 for x in _bg), _bg)
        bx = pg.locator("#dsR").bounding_box(); v0 = pg.evaluate("v9l.dof().s")
        if mob:
            cdp = ctx.new_cdp_session(pg); y = bx["y"] + bx["height"] / 2
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": bx["x"] + bx["width"] * .5, "y": y}]})
            for i in range(1, 8): cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": bx["x"] + bx["width"] * (.5 - i * .05), "y": y}]}); pg.wait_for_timeout(20)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        else: pg.mouse.click(bx["x"] + bx["width"] * .15, bx["y"] + bx["height"] / 2)
        pg.wait_for_timeout(300); v1 = pg.evaluate("v9l.dof().s")
        chk(T + f"DoF scene: distance slider ({'touch' if mob else 'mouse'}) moves the subject", v1 < v0, [v0, v1])
        pg.evaluate("v9l.setS(2000)"); pg.wait_for_timeout(400)
        pg.locator("#dsim").screenshot(path=os.path.join(SHOTS, f"v9l-{w}-zona-nitida.png"))
        for _s, _n in ((1000, "vicino-1m"), (12000, "lontano-12m")):
            pg.evaluate(f"v9l.setS({_s})"); pg.wait_for_timeout(400)
            pg.locator("#dsim").screenshot(path=os.path.join(SHOTS, f"v9l-{w}-zona-nitida-{_n}.png"))
        # labels fully visible
        over = []
        for sel in ("#zV", "#zS", "#dsV", ".dsim-ctl label span", "#camEditB", "#camAgain", "#mountN", ".dph-n", ".dph-row figcaption", "#dsAc", "#dsBc", "#vb3", "#lensWarn", "#camEditBar span"):
            over += fits(pg, sel)
        pg.evaluate("visOpen(2)"); pg.wait_for_timeout(300); over += fits(pg, "#camEditB") + fits(pg, "#camAgain")
        chk(T + "no new label clipped (DejaVu Sans, scrollWidth <= clientWidth + 1)", not over, over)
        chk(T + "no JavaScript errors", not errs, errs[:3])
        ctx.close()
    b.close()
print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

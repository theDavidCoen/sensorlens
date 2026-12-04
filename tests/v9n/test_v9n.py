#!/usr/bin/env python3
"""0.16.0 (v9n): OpticalLimits judgement on the lens card, for the 216 safe matches only.
Engine copy unchanged. Screenshots in $OUT/v9n/."""
import base64
import hashlib
import json
import os
import re
import subprocess
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests"))
from frozen_v9m3 import index_v9m3, nginx_vhost
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
SHOTS = os.path.join(os.environ.get("OUT") or os.path.join(REPO, ".test-output"), "v9n")
SITE = os.path.join(REPO, "site")
os.makedirs(SHOTS, exist_ok=True)
OK, FAIL = [], []


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(info)[:700]}"))


def engine(h):
    i = h.index("\nconst FF=Math.hypot(36,24);")
    a = h.rindex("<script>", 0, i)
    b = h.index("\n},{timeout:1500});", i)
    return h[a:b]


def slug(url):
    parts = [p for p in str(url or "").split("/") if p]
    return parts[-1] if parts else ""


H = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
page15 = index_v9m3().decode("utf-8")
chk(
    "engine: calculation region identical byte for byte to 0.15.0",
    engine(H) == engine(page15),
)
v8 = open(os.path.join(REPO, "src", "v9e", "script_v8.js"), "rb").read()
chk(
    "script_v8.js unchanged (f1ec30d2...)",
    hashlib.sha256(v8).hexdigest() == "f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee",
)
chk("page: no ANTEPRIMA badge", "ANTEPRIMA" not in H)
LOGO_SHA = "e62d92cb3764d7db89ec5170cf5ed00cca3bba1f6fd2b7c3b8a66b209f8ec271"
logo = open(os.path.join(SITE, "img", "opticallimits-logo.png"), "rb").read()
chk(
    "logo file: official OpticalLimits header, 7772 bytes, sha256 e62d92cb...",
    len(logo) == 7772 and hashlib.sha256(logo).hexdigest() == LOGO_SHA,
)
logo_srcs = re.findall(r'src="(data:image/png;base64,[A-Za-z0-9+/=]+)"', H)
logo_src = logo_srcs[0] if len(logo_srcs) == 1 else ""
decoded = base64.b64decode(logo_src.split(",", 1)[1]) if logo_src else b""
chk(
    "page inlines the logo as data:image/png;base64 and the bytes match the PNG",
    logo_src.startswith("data:image/png;base64,") and hashlib.sha256(decoded).hexdigest() == LOGO_SHA,
    hashlib.sha256(decoded).hexdigest() if decoded else "missing data URI",
)
chk(
    "page does not request /img/opticallimits-logo.png and does not hotlink opticallimits.com",
    "opticallimits-logo.png" not in H
    and "opticallimits.com/wp-content" not in H
    and not re.findall(r'<img[^>]+src="https?://', H),
)
sw = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read()
chk(
    "SW cache sensorlens-v2-2 does not precache the logo file",
    'const VERSION = "sensorlens-v2-2";' in sw and "opticallimits-logo.png" not in sw,
)
nginx = open(os.path.join(REPO, "deploy", "nginx", "sensorlens"), "rb").read()
_anchor = b"    # Explicit denies (defence in depth; already covered by location /).\n"
_asset = (
    b"    # Digital Asset Links for the Play Store TWA (template, no secrets).\n"
    b"    location = /.well-known/assetlinks.json {\n"
    b"        include /etc/nginx/snippets/sensorlens-proxy-params.conf;\n"
    b"        include /etc/nginx/snippets/sensorlens-security-headers.conf;\n"
    b"        add_header Cache-Control \"public, max-age=3600\" always;\n"
    b"        proxy_hide_header Cache-Control;\n"
    b"        proxy_pass http://sensorlens_backend/obiettivi/.well-known/assetlinks.json;\n"
    b"    }\n"
    b"\n"
)
_base = nginx_vhost()
chk(
    "deploy/nginx/sensorlens is the 0.15.0 vhost plus the assetlinks location",
    _base.count(_anchor) == 1 and nginx == _base.replace(_anchor, _asset + _anchor, 1),
)

raw = json.load(open(os.path.join(REPO, "data", "opticallimits_verdicts.json"), encoding="utf-8"))
verdicts = raw["lenses"]
cat = json.load(open(os.path.join(SITE, "lenses.json"), encoding="utf-8"))
by = {}
for lens in cat["lenses"]:
    by.setdefault(slug(lens.get("u")), []).append(lens["u"])
unmatched = [k for k, hits in ((k, by.get(k, [])) for k in verdicts) if len(hits) != 1]
chk("216 verdict keys each join exactly one lens", len(verdicts) == 216 and not unmatched, unmatched[:6])
chk(
    "labels_note records the spelling and casing normalization",
    raw.get("labels_note") == "labels normalized for spelling and casing",
    raw.get("labels_note"),
)
chk("labels_note is not embedded in the page", "labels_note" not in H)
chk(
    "mf_note explains the Tokina Firin MF scores",
    raw.get("mf_note")
    == "tokina-firin-20mm-f2-fe-mf shares the AF review. Build and Price/Performance are null so the manual-focus card does not show the AF lens scores. Overall, optical, label and the review link stay.",
    raw.get("mf_note"),
)
chk("mf_note is not embedded in the page", "mf_note" not in H)
firin = verdicts["tokina-firin-20mm-f2-fe-mf"]
chk(
    "Tokina Firin MF keeps overall and optical; build and price are null",
    firin["overall"] == 7
    and firin["overall_max"] == 10
    and firin["optical"] == 7.5
    and firin["label"] is None
    and firin["build"] is None
    and firin["price_performance"] is None
    and firin["quote"] is None
    and firin["review_url"] == "https://opticallimits.com/sony/tokina-firin-20mm-f-2-fe-af-review/",
)
af = verdicts["tokina-firin-20mm-f2-fe-af"]
chk(
    "Tokina Firin AF keeps its own build and price scores",
    af["build"] == 8 and af["price_performance"] == 8 and af["optical"] == 7.5,
)
canon1124 = verdicts["canon-ef-11-24mm-f4-l-usm"]
chk(
    "Canon EF 11-24mm quote is the verdict conclusion",
    canon1124["quote"]
    == "The center quality is nothing short of outstanding straight from f/4 and throughout the focal length range. However, the outer image region isn't all that hot at 11mm and especially at max. aperture and the high level of lateral CAs (extreme in the corners) doesn't help either here.",
)
null_quotes = {k for k, row in verdicts.items() if row.get("quote") is None}
chk(
    "null quotes are nikon-z-14-24mm-f2-8-s and tokina-firin-20mm-f2-fe-mf",
    null_quotes == {"nikon-z-14-24mm-f2-8-s", "tokina-firin-20mm-f2-fe-mf"},
    sorted(null_quotes),
)
gm85 = verdicts["sony-fe-85mm-f1-4-gm-ii"]
chk(
    "Sony FE 85mm f/1.4 GM II data: 95/100 Highly Recommended, 9.5/10/8",
    gm85["overall"] == 95
    and gm85["overall_max"] == 100
    and gm85["label"] == "Highly Recommended"
    and gm85["optical"] == 9.5
    and gm85["build"] == 10
    and gm85["price_performance"] == 8
    and isinstance(gm85["quote"], str)
    and gm85["quote"],
)
m = re.search(r'<script type="application/json" id="ol-verdicts">(.*?)</script>', H)
embedded = json.loads(m.group(1)) if m else None
SHOW = {"overall", "overall_max", "label", "optical", "build", "price_performance", "quote", "review_url"}
chk(
    "page embeds the 216 display fields only",
    embedded
    and set(embedded) == set(verdicts)
    and all(set(row) == SHOW for row in embedded.values())
    and all(embedded[k][f] == verdicts[k][f] for k in verdicts for f in SHOW),
    None if embedded else "missing ol-verdicts",
)
chk("embedded data has no MTF or chart fields", embedded and not any(
    k.lower() in ("mtf", "chart", "resolution", "center", "border") for row in embedded.values() for k in row
))
css_src = open(os.path.join(REPO, "src", "v9n", "v9n.css"), encoding="utf-8").read()
chk(
    "card text uses font-size, not a font shorthand without a family",
    "font-size:.82rem" in css_src
    and "font-size:.86rem" in css_src
    and "font-size:.8rem" in css_src
    and "font:.82rem" not in css_src
    and "font:.86rem" not in css_src
    and "font:.8rem" not in css_src
    and "font-size:.82rem" in H,
)


def without_v9n(html):
    out, n = re.subn(
        r'<script type="application/json" id="ol-verdicts">.*?</script>',
        "",
        html,
        count=1,
        flags=re.S,
    )
    assert n == 1
    out, n = re.subn(r"<script>\n/\* v9n \(0\.16\.0\):.*?</script>", "", out, count=1, flags=re.S)
    assert n == 1
    out, n = re.subn(
        r"/\* v9n \(0\.16\.0\): OpticalLimits judgement.*?(?=</style>)",
        "",
        out,
        count=1,
        flags=re.S,
    )
    assert n == 1
    return out


def without_sl2(html):
    """The 2.0.0 phone layer is allowed to name OpticalLimits. It is not part of the classic card."""
    for start, end in (
        ("<!--sl2-boot-->", "<!--/sl2-boot-->"),
        ("<!--sl2-css-->", "<!--/sl2-css-->"),
        ("<!--sl2-mount-->", "<!--/sl2-mount-->"),
    ):
        i = html.find(start)
        if i < 0:
            continue
        j = html.find(end, i)
        assert j > i
        j += len(end)
        if html[j:j + 1] == "\n":
            j += 1
        html = html[:i] + html[j:]
    return html


rest = without_v9n(without_sl2(H))
chk(
    "OpticalLimits strings appear only in the v9n CSS, data and card script, or the 2.0.0 phone layer",
    not re.search(r"opticallimits", rest, re.I),
    re.findall(r".{0,40}opticallimits.{0,40}", rest, re.I)[:4],
)
head = re.search(r"<head>.*?</head>", H, re.S).group(0)
head_wo_style = re.sub(r"<style>.*?</style>", "", head, flags=re.S)
chk(
    "no OpticalLimits string in head meta or JSON-LD",
    not re.search(r"opticallimits", head_wo_style, re.I)
    and not re.search(
        r"opticallimits",
        "\n".join(re.findall(r'<script type="application/ld\+json">.*?</script>', H, re.S)),
        re.I,
    ),
)
for extra in ("sitemap.xml", "robots.txt", "manifest.webmanifest"):
    extra_text = open(os.path.join(SITE, extra), encoding="utf-8").read()
    chk(f"{extra} has no OpticalLimits string", "opticallimits" not in extra_text.lower())
priv = open(os.path.join(SITE, "privacy-cookie.html"), encoding="utf-8").read()
chk("privacy-cookie.html names OpticalLimits only as a link you open",
    "https://www.opticallimits.com/" in priv and "solo se la apri tu" in priv)

import tempfile

B = tempfile.mkdtemp(prefix="sl-v9n-")
open(os.path.join(B, "index.v9m3.html"), "w", encoding="utf-8").write(page15)
_r = subprocess.run(
    [sys.executable, os.path.join(REPO, "src", "v9n", "build_v9n.py")],
    env=dict(os.environ, SENSORLENS_BUILD_DIR=B),
    capture_output=True,
    text=True,
)
built = open(os.path.join(B, "index.v9n.html"), "rb").read() if _r.returncode == 0 else b""
chk(
    "build: src/v9n/build_v9n.py reproduces the 0.16.0 page (a2b64058...)",
    _r.returncode == 0 and hashlib.sha256(built).hexdigest() == "a2b640586f05fdb356435396d9bbab19c4fdd370a33969637b784fcef9f69026",
    _r.stderr[-400:] if _r.returncode else hashlib.sha256(built).hexdigest()[:16],
)
import shutil

shutil.rmtree(B, True)

MISS = "Per questo obiettivo non c'è una recensione OpticalLimits con Verdict per il modello e l'attacco esatti. Nessuna stima viene proposta al posto del dato."
PICK = """(slug) => {
  const l = DB.L.find(x => String(x.u).split('/').filter(Boolean).pop() === slug);
  if (!l) return {missing: true};
  pick(l);
  const card = document.getElementById('lsel');
  const ol = card.querySelector('.ol-giudizio');
  if (!ol) {
    const quick = document.getElementById('rapidoCard');
    const cardText = (card.innerText || '') + '\\n' + (quick ? quick.innerText : '');
    return {name: l.n, absent: true, blocks: document.querySelectorAll('.ol-giudizio').length, cardText, text: '', html: '', cls: '', href: null};
  }
  const eql = card.querySelector('#eql');
  const rce = card.querySelector('a.rce');
  const img = ol && ol.querySelector('img');
  const box = card.getBoundingClientRect();
  const ob = ol.getBoundingClientRect();
  const cs = getComputedStyle(card);
  const fig = card.querySelector('.lsel-ph');
  const fb = fig ? fig.getBoundingClientRect() : null;
  return {
    name: l.n,
    text: ol.innerText,
    html: ol.innerHTML,
    cls: ol.className,
    alt: img && img.alt,
    src: img && img.getAttribute('src'),
    ih: img ? img.getBoundingClientRect().height : 0,
    href: ol.querySelector('a') && ol.querySelector('a').getAttribute('href'),
    target: ol.querySelector('a') && ol.querySelector('a').target,
    rel: ol.querySelector('a') && ol.querySelector('a').rel,
    order: eql && rce && ol.compareDocumentPosition(eql) & Node.DOCUMENT_POSITION_PRECEDING
      && ol.compareDocumentPosition(rce) & Node.DOCUMENT_POSITION_FOLLOWING,
    full: Math.abs(ob.left - (box.left + parseFloat(cs.paddingLeft))) < 2
      && Math.abs(ob.right - (box.right - parseFloat(cs.paddingRight))) < 2,
    beside: fb ? ob.right < fb.left - 8 : null,
    overlap: fb ? !(ob.right <= fb.left + 0.5 || ob.left >= fb.right - 0.5 || ob.bottom <= fb.top + 0.5 || ob.top >= fb.bottom - 0.5) : false,
    w: innerWidth
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME") or None)
    for w, mob in ((1366, False), (390, True)):
        T = f"[{w}] "
        ctx = b.new_context(
            viewport={"width": w, "height": 900 if not mob else 844},
            is_mobile=mob,
            has_touch=mob,
            locale="it-IT",
            device_scale_factor=1,
        )
        pg = ctx.new_page()
        errs = []
        logo_hits = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", lambda r: logo_hits.append(r.url) if "opticallimits-logo" in r.url else None)
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_timeout(700)
        pg.emulate_media(color_scheme="light")
        pg.evaluate("()=>document.documentElement.setAttribute('data-theme','light')")
        pg.evaluate("()=>{setMode('rce'); if (typeof visOpen==='function') visOpen(0)}")
        gm = pg.evaluate(PICK, "sony-fe-85mm-f1-4-gm-ii")
        chk(T + "Sony FE 85mm f/1.4 GM II is on the card", gm.get("name") == "Sony FE 85mm f/1.4 GM II", gm.get("name"))
        chk(
            T + "GM II: 95/100 Highly Recommended, Optical Quality 9.5/10, Build Quality 10/10, Price / Performance 8/10",
            "95/100" in gm["text"]
            and "Highly Recommended" in gm["text"]
            and "Optical Quality 9.5/10" in gm["text"]
            and "Build Quality 10/10" in gm["text"]
            and "Price / Performance 8/10" in gm["text"]
            and "Giudizio OpticalLimits" in gm["text"],
            gm["text"],
        )
        q = verdicts["sony-fe-85mm-f1-4-gm-ii"]["quote"]
        chk(T + "GM II: quote in guillemets, review link", ("« " + q + " »") in gm["text"] and gm["href"] == verdicts["sony-fe-85mm-f1-4-gm-ii"]["review_url"] and gm["target"] == "_blank" and "noopener" in gm["rel"] and "noreferrer" in gm["rel"], gm["href"])
        shown = gm.get("src") or ""
        shown_bytes = base64.b64decode(shown.split(",", 1)[1]) if shown.startswith("data:image/png;base64,") else b""
        chk(
            T + "logo next to the title, about 20 px, alt OpticalLimits, inlined data URI",
            gm["alt"] == "OpticalLimits"
            and shown.startswith("data:image/png;base64,")
            and hashlib.sha256(shown_bytes).hexdigest() == LOGO_SHA
            and 18 <= gm["ih"] <= 22
            and not logo_hits,
            (gm["ih"], logo_hits[:3]),
        )
        chk(T + "block sits after the equivalent focal length and before the RCE link", bool(gm["order"]), gm["order"])
        chk(T + "no ANTEPRIMA on the card", "ANTEPRIMA" not in gm["text"] and "ol-anteprima" not in gm["html"])
        if w <= 520:
            chk(T + "mobile: judgement spans the full card width", gm["full"] is True, gm)
        else:
            chk(T + "desktop: judgement sits in the content column beside the photo", gm["beside"] is True and gm["overlap"] is False, gm)
        sizes = pg.evaluate("""() => {
          const q = document.querySelector('#lsel .ol-quote');
          const r = document.querySelector('#lsel .ol-ratings');
          const s = document.querySelector('#lsel .ol-src');
          const root = parseFloat(getComputedStyle(document.documentElement).fontSize);
          return {q: parseFloat(getComputedStyle(q).fontSize), r: parseFloat(getComputedStyle(r).fontSize), s: parseFloat(getComputedStyle(s).fontSize), root};
        }""")
        chk(
            T + "quote, ratings and source use the intended rem sizes",
            abs(sizes["q"] - 0.86 * sizes["root"]) < 0.6
            and abs(sizes["r"] - 0.82 * sizes["root"]) < 0.6
            and abs(sizes["s"] - 0.8 * sizes["root"]) < 0.6,
            sizes,
        )

        def shot(theme, name):
            pg.emulate_media(color_scheme=theme)
            pg.evaluate("(t)=>document.documentElement.setAttribute('data-theme', t)", theme)
            pg.locator("#lsel").scroll_into_view_if_needed()
            pg.wait_for_timeout(150)
            return pg.evaluate("() => getComputedStyle(document.querySelector('#lsel .ol-logo')).backgroundColor")

        light_bg = shot("light", "light")
        pg.locator("#lsel").screenshot(path=os.path.join(SHOTS, f"v9n-{w}-light-sony-fe-85-gm-ii.png"))
        dark_bg = shot("dark", "dark")
        pg.locator("#lsel").screenshot(path=os.path.join(SHOTS, f"v9n-{w}-dark-sony-fe-85-gm-ii.png"))
        chk(T + "logo backing stays dark in light and dark themes", light_bg == dark_bg == "rgb(18, 20, 44)", (light_bg, dark_bg))
        pg.emulate_media(color_scheme="light")
        pg.evaluate("()=>document.documentElement.setAttribute('data-theme','light')")

        ten = pg.evaluate(PICK, "canon-ef-35mm-f1-4l-ii-usm")
        chk(T + "overall_max 10 is shown as 6/10, not 6/100", "6/10" in ten["text"] and "6/100" not in ten["text"] and "/100" not in ten["text"], ten["text"])

        nq = pg.evaluate(PICK, "nikon-z-14-24mm-f2-8-s")
        chk(T + "null quote omits the quotation line", "ol-quote" not in nq["html"] and "«" not in nq["text"] and "80/100" in nq["text"], nq["text"])

        pp = pg.evaluate(PICK, "sigma-105mm-f1-4-dg-hsm-art-2")
        chk(
            T + "null price/performance is omitted; 8/10 Highly Recommended, optical 8.5 and build 10 stay",
            "8/10" in pp["text"]
            and "Highly Recommended" in pp["text"]
            and "Optical Quality 8.5/10" in pp["text"]
            and "Build Quality 10/10" in pp["text"]
            and "Price / Performance" not in pp["text"],
            pp["text"],
        )
        mf = pg.evaluate(PICK, "tokina-firin-20mm-f2-fe-mf")
        chk(
            T + "null build is omitted; Tokina Firin MF shows 7/10 and optical 7.5, no Build or Price",
            "7/10" in mf["text"]
            and "Optical Quality 7.5/10" in mf["text"]
            and "Build Quality" not in mf["text"]
            and "Price / Performance" not in mf["text"]
            and "ol-quote" not in mf["html"]
            and mf["href"] == verdicts["tokina-firin-20mm-f2-fe-mf"]["review_url"],
            mf["text"],
        )
        wide = pg.evaluate(PICK, "canon-ef-11-24mm-f4-l-usm")
        chk(
            T + "Canon EF 11-24mm shows the full verdict quote",
            verdicts["canon-ef-11-24mm-f4-l-usm"]["quote"] in wide["text"],
            wide["text"][:320],
        )
        em = verdicts["sigma-17mm-f4-dg-dn-c-2"]["quote"]
        sig = pg.evaluate(PICK, "sigma-17mm-f4-dg-dn-c-2")
        chk(T + "source quote is kept as given", em in sig["text"], sig["text"][:240])

        missing = pg.evaluate(PICK, "sony-fe-35mm-f1-4-gm")
        chk(T + "lens without data: Sony FE 35mm F/1.4 GM", "35mm" in missing.get("name", "") and "F/1.4 GM" in missing.get("name", ""), missing.get("name"))
        chk(
            T + "missing verdict: no OpticalLimits block and no Dato non disponibile",
            missing.get("absent") is True
            and missing.get("blocks") == 0
            and "Dato non disponibile" not in missing.get("cardText", "")
            and "Giudizio OpticalLimits" not in missing.get("cardText", "")
            and MISS not in missing.get("cardText", ""),
            missing.get("cardText"),
        )
        pg.locator("#lsel").scroll_into_view_if_needed()
        pg.wait_for_timeout(150)
        pg.locator("#lsel").screenshot(path=os.path.join(SHOTS, f"v9n-{w}-sony-fe-35-gm-missing.png"))
        chk(T + "no JavaScript errors", not errs, errs[:3])
        ctx.close()

    ctx = b.new_context(viewport={"width": 1366, "height": 900}, locale="it-IT", device_scale_factor=1)
    pg = ctx.new_page()
    pg.goto(URL, wait_until="domcontentloaded")
    pg.wait_for_timeout(400)
    hostile = pg.evaluate("""() => {
      const el = document.getElementById('ol-verdicts');
      const db = JSON.parse(el.textContent);
      const slug = 'sony-fe-85mm-f1-4-gm-ii';
      const lens = DB.L.find(x => String(x.u).split('/').filter(Boolean).pop() === slug);
      const cases = [
        {label:'<img src=x onerror=alert(1)>', quote:'<script>alert(1)</script>', review_url:'javascript:alert(1)'},
        {label:'Recommended', quote:'plain', review_url:'https://evil.example/review'},
        {label:'Recommended', quote:'plain', review_url:'http://opticallimits.com/review'},
        {label:'Recommended', quote:'plain', review_url:'https://opticallimits.com.evil.com/review'},
        {label:'Recommended', quote:'plain', review_url:'https://opticallimits.com@evil.example/review'},
        {label:'Recommended', quote:'plain', review_url:'https://www.opticallimits.com/sony/review/'},
        {label:'Recommended', quote:'plain', review_url:'https://opticallimits.com/sony/review/'},
        {label:'Recommended', quote:'plain', review_url:'https://WWW.OpticalLimits.com/sony/review/'}
      ];
      const out = [];
      for (const c of cases) {
        db[slug].label = c.label;
        db[slug].quote = c.quote;
        db[slug].review_url = c.review_url;
        el.textContent = JSON.stringify(db);
        pick(lens);
        const ol = document.querySelector('#lsel .ol-giudizio');
        const a = ol.querySelector('a');
        out.push({
          text: ol.innerText,
          html: ol.innerHTML,
          scripts: ol.querySelectorAll('script').length,
          onerror: ol.querySelectorAll('[onerror]').length,
          badimg: [...ol.querySelectorAll('img')].filter(i => i.getAttribute('alt') !== 'OpticalLimits').length,
          href: a ? a.getAttribute('href') : null
        });
      }
      return out;
    }""")
    bad, off, http_host, suffix_host, userinfo, www, bare, upper = hostile
    chk(
        "hostile label and quote stay inert text, javascript: URL is not a link",
        "<script>alert(1)</script>" in bad["text"]
        and "<img src=x onerror=alert(1)>" in bad["text"]
        and "&lt;script&gt;alert(1)&lt;/script&gt;" in bad["html"]
        and "&lt;img src=x onerror=alert(1)&gt;" in bad["html"]
        and "<script" not in bad["html"]
        and bad["scripts"] == 0
        and bad["onerror"] == 0
        and bad["badimg"] == 0
        and bad["href"] is None,
        bad,
    )
    chk(
        "review link omitted unless https and host is opticallimits.com or www",
        off["href"] is None
        and http_host["href"] is None
        and suffix_host["href"] is None
        and userinfo["href"] is None
        and www["href"] == "https://www.opticallimits.com/sony/review/"
        and bare["href"] == "https://opticallimits.com/sony/review/"
        and upper["href"] == "https://www.opticallimits.com/sony/review/",
        [row["href"] for row in hostile],
    )
    ctx.close()
    b.close()

print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)

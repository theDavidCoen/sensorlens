#!/usr/bin/env python3
"""0.17.0 (v9o): OpticalLimits judgement also in the quick result, and APS-C brand logos by mount.
Engine copy unchanged. The logo file stays a single data URI in the 0.16.0 card script."""
import hashlib
import os
import re
import subprocess
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html")
SITE = os.path.join(REPO, "site")
OK, FAIL = [], []


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(info)[:700]}"))


def engine(h):
    i = h.index("\nconst FF=Math.hypot(36,24);")
    a = h.rindex("<script>", 0, i)
    b = h.index("\n},{timeout:1500});", i)
    return h[a:b]


H = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
# Stored hash of the calculation region. No git history is required.
ENGINE_SHA = "d43c24c9aec7ee6937029d7567013b43517566e6964ebb5961bc1fbe47b7081e"
V9N_SHA = "a2b640586f05fdb356435396d9bbab19c4fdd370a33969637b784fcef9f69026"
V9O_SHA = "2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a"
chk(
    "engine: calculation region matches the stored 0.16.0 hash",
    hashlib.sha256(engine(H).encode()).hexdigest() == ENGINE_SHA,
)
v8 = open(os.path.join(REPO, "src", "v9e", "script_v8.js"), "rb").read()
chk(
    "script_v8.js unchanged (f1ec30d2...)",
    hashlib.sha256(v8).hexdigest() == "f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee",
)
logo_srcs = re.findall(r'src="(data:image/png;base64,[A-Za-z0-9+/=]+)"', H)
chk("page still inlines the judgement logo once", len(logo_srcs) == 1, len(logo_srcs))
sw = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read()
chk(
    "SW cache sensorlens-v2-9",
    'const VERSION = "sensorlens-v2-9";' in sw and "opticallimits-logo.png" not in sw,
)

def strip_v9o(page):
    """Inverse of src/v9o/build_v9o.py, so the 0.16.0 page is recovered without git."""
    css = open(os.path.join(REPO, "src", "v9o", "v9o.css"), encoding="utf-8").read()
    js = open(os.path.join(REPO, "src", "v9o", "v9o.js"), encoding="utf-8").read()
    new_sync = """    b.hidden=hide});
  const afterLogos=window.v9oAfterLogos;if(afterLogos)afterLogos();
}
window.logoSync=logoSync;
"""
    old_sync = """    b.hidden=hide});
}
"""
    assert page.count(new_sync) == 1
    page = page.replace(new_sync, old_sync, 1)
    marker_js = "/* v9n (0.16.0): giudizio OpticalLimits nella scheda dell'obiettivo."
    i = page.index(marker_js)
    j = page.index("</script>", i) + len("</script>")
    inserted = "\n" + js
    assert page.startswith(inserted, j)
    page = page[:j] + page[j + len(inserted) :]
    marker = "/* v9n (0.16.0): OpticalLimits judgement on the selected-lens card. */"
    i = page.index(marker)
    j = page.index("</style>", i)
    inserted = css + "\n"
    assert page.endswith(inserted, i, j) or page[j - len(inserted) : j] == inserted
    page = page[: j - len(inserted)] + page[j:]
    return page


def strip_v2(page):
    """Inverse of src/v2/build_v2.py. Markers are unique and each block ends with a newline. After 2.7.0 the three sl-tester blocks are removed with the three sl2 blocks."""
    for start, end in (
        ("<!--sl2-boot-->", "<!--/sl2-boot-->"),
        ("<!--sl2-css-->", "<!--/sl2-css-->"),
        ("<!--sl2-mount-->", "<!--/sl2-mount-->"),
        ("<!--sl-tester-boot-->", "<!--/sl-tester-boot-->"),
        ("<!--sl-tester-css-->", "<!--/sl-tester-css-->"),
        ("<!--sl-tester-card-->", "<!--/sl-tester-card-->"),
    ):
        i = page.index(start)
        j = page.index(end, i) + len(end)
        if page[j:j + 1] == "\n":
            j += 1
        page = page[:i] + page[j:]
    return page


import tempfile

frozen = strip_v2(H)
chk(
    "strip: removing the 2.0.0 layer recovers the 0.17.0 page (2dcbf483...)",
    hashlib.sha256(frozen.encode()).hexdigest() == V9O_SHA,
)
recovered = strip_v9o(frozen)
chk(
    "strip: removing the v9o patch recovers the 0.16.0 page (a2b64058...)",
    hashlib.sha256(recovered.encode()).hexdigest() == V9N_SHA,
)
B = tempfile.mkdtemp(prefix="sl-v9o-")
open(os.path.join(B, "index.v9n.html"), "w", encoding="utf-8").write(recovered)
_r = subprocess.run(
    [sys.executable, os.path.join(REPO, "src", "v9o", "build_v9o.py")],
    env=dict(os.environ, SENSORLENS_BUILD_DIR=B),
    capture_output=True,
    text=True,
)
built = open(os.path.join(B, "index.v9o.html"), "rb").read() if _r.returncode == 0 else b""
chk(
    "build: src/v9o/build_v9o.py reproduces the frozen 0.17.0 page",
    _r.returncode == 0 and built == frozen.encode(),
    _r.stderr[-400:] if _r.returncode else (len(built), hashlib.sha256(built).hexdigest() if built else ""),
)
_r2 = subprocess.run(
    [sys.executable, os.path.join(REPO, "src", "v2", "build_v2.py")],
    env=dict(os.environ, SENSORLENS_BUILD_DIR=B),
    capture_output=True,
    text=True,
)
built2 = open(os.path.join(B, "index.v2.html"), "rb").read() if _r2.returncode == 0 else b""
chk(
    "build: src/v2/build_v2.py reproduces site/index.html byte for byte",
    _r2.returncode == 0 and built2 == open(os.path.join(SITE, "index.html"), "rb").read(),
    _r2.stderr[-400:] if _r2.returncode else (len(built2), hashlib.sha256(built2).hexdigest() if built2 else ""),
)
import shutil

shutil.rmtree(B, True)

MISS = "Per questo obiettivo non c'è una recensione OpticalLimits con Verdict per il modello e l'attacco esatti. Nessuna stima viene proposta al posto del dato."
READY = """() => {
  setMode('mm');
  if (typeof visOpen === 'function') visOpen(0);
  $('foc').value = '23';
  $('foc').dispatchEvent(new Event('input', {bubbles:true}));
  complete(0);
  visOpen(1);
  $('ap').value = '1.8';
  $('ap').dispatchEvent(new Event('input', {bubbles:true}));
  complete(1);
  visOpen(2);
  choose('apsc-fuji');
  complete(2);
  flush();
  return true;
}"""
BRANDS = """() => ({
  lab: ($('qLogoLab') && $('qLogoLab').innerText) || '',
  visible: [...document.querySelectorAll('#qLogos .qlogo')].filter(b => !b.hidden).map(b => b.dataset.brand),
  all: [...document.querySelectorAll('#qLogos .qlogo')].map(b => b.dataset.brand),
  ready: typeof FL !== 'undefined' && !!FL.ready
})"""
PICK = """(mount) => {
  getDB();
  const l = DB.L.find(x => x.m === mount);
  if (!l) return {missing: true, mount};
  pick(l);
  choose('apsc-fuji');
  flush();
  return {n: l.n, m: l.m, b: l.b};
}"""
BLOCK = """() => {
  const card = document.getElementById('lsel');
  const quick = document.getElementById('rapidoCard');
  const norm = s => (s || '').replace(/\\s+/g, ' ').trim();
  const a = card && card.querySelector('.ol-giudizio');
  const b = quick && quick.querySelector(':scope > .ol-giudizio');
  const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
  const dup = ids.filter((id, i) => ids.indexOf(id) !== i);
  const img = b && b.querySelector('img');
  const box = quick.getBoundingClientRect();
  const ob = b ? b.getBoundingClientRect() : null;
  const cs = getComputedStyle(quick);
  const insetL = parseFloat(cs.borderLeftWidth) + parseFloat(cs.paddingLeft);
  const insetR = parseFloat(cs.borderRightWidth) + parseFloat(cs.paddingRight);
  const link = b && b.querySelector('a');
  return {
    lensHidden: card.hidden,
    lensText: a ? a.innerText : '',
    quickText: b ? b.innerText : '',
    same: !!(a && b && norm(a.textContent) === norm(b.textContent) && a.className === b.className),
    cls: b ? b.className : '',
    nQuick: quick.querySelectorAll('.ol-giudizio').length,
    nLens: card.querySelectorAll('.ol-giudizio').length,
    dup,
    alt: img && img.alt,
    src: img && img.getAttribute('src'),
    href: link && link.getAttribute('href'),
    labelLens: a && a.getAttribute('aria-label'),
    labelQuick: b && b.getAttribute('aria-label'),
    ratings: (() => {
      const r = b && b.querySelector('.ol-ratings');
      if (!r) return null;
      const s = getComputedStyle(r);
      return {dir: s.flexDirection, wrap: s.flexWrap};
    })(),
    full: !!(b && Math.abs(ob.left - (box.left + insetL)) < 2
      && Math.abs(ob.right - (box.right - insetR)) < 2),
    inQuick: !!(b && b.parentElement === quick)
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME") or None)
    for w, mob in ((390, True), (1366, False)):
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
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_timeout(700)
        pg.evaluate(READY)
        pg.wait_for_timeout(250)
        base = pg.evaluate(BRANDS)
        chk(
            T + "no lens: APS-C row still lists Fujifilm, Sony, Nikon and Pentax",
            base.get("ready") and base["lab"] == "Fotocamere con sensore APS-C" and base["visible"] == ["Fujifilm", "Sony", "Nikon", "Pentax"] and base["all"] == base["visible"],
            base,
        )
        none = pg.evaluate("() => document.querySelector('#rapidoCard .ol-giudizio')")
        chk(T + "no lens: quick result has no judgement block", none is None, none)

        gm = pg.evaluate(
            """() => {
              getDB();
              const l = DB.L.find(x => String(x.u).split('/').filter(Boolean).pop() === 'sony-fe-85mm-f1-4-gm-ii');
              if (!l) return {missing: true};
              pick(l);
              flush();
              return {n: l.n};
            }"""
        )
        pg.wait_for_timeout(200)
        block = pg.evaluate(BLOCK)
        chk(T + "Sony FE 85mm f/1.4 GM II is chosen", gm.get("n") == "Sony FE 85mm f/1.4 GM II", gm)
        chk(
            T + "judgement is in the quick result and still on the lens card, same text, no duplicate ids",
            block["same"] and block["nQuick"] == 1 and block["nLens"] == 1 and block["inQuick"] and block["dup"] == []
            and "95/100" in block["quickText"] and "Highly Recommended" in block["quickText"]
            and "Giudizio OpticalLimits" in block["quickText"]
            and "Optical Quality 9.5/10" in block["quickText"]
            and "Build Quality 10/10" in block["quickText"]
            and "Price / Performance 8/10" in block["quickText"]
            and "« " in block["quickText"] and " »" in block["quickText"]
            and block["alt"] == "OpticalLimits" and (block["src"] or "").startswith("data:image/png;base64,")
            and block["href"] and block["href"].startswith("https://opticallimits.com/"),
            block,
        )
        chk(T + "judgement spans the full width of the quick result", block["full"] is True, block)
        chk(
            T + "quick-result copy has its own accessible name",
            block["labelLens"] == "Giudizio OpticalLimits" and block["labelQuick"] == "Giudizio OpticalLimits (risultato)",
            (block.get("labelLens"), block.get("labelQuick")),
        )
        if w > 520:
            chk(
                T + "desktop: partial scores stay inline and may wrap",
                block["ratings"] == {"dir": "row", "wrap": "wrap"},
                block.get("ratings"),
            )
        else:
            chk(
                T + "phone: partial scores are stacked",
                block["ratings"] and block["ratings"]["dir"] == "column",
                block.get("ratings"),
            )

        pg.evaluate("() => { choose('apsc-fuji'); flush(); }")
        pg.wait_for_timeout(200)
        sony = pg.evaluate(BRANDS)
        chk(
            T + "Sony FE on APS-C: only the Sony logo",
            sony["lab"] == "Fotocamere con sensore APS-C" and sony["visible"] == ["Sony"] and sony["all"] == ["Fujifilm", "Sony", "Nikon", "Pentax"],
            sony,
        )
        sig = pg.evaluate(PICK, "Sony FE")
        pg.wait_for_timeout(200)
        # PICK returns the first Sony FE lens, which may be the GM II again. Force a non-Sony brand on FE.
        third = pg.evaluate(
            """() => {
              const l = DB.L.find(x => x.m === 'Sony FE' && x.b !== 'Sony');
              if (!l) return {missing: true};
              pick(l); choose('apsc-fuji'); flush();
              return {n: l.n, b: l.b, m: l.m};
            }"""
        )
        pg.wait_for_timeout(200)
        third_br = pg.evaluate(BRANDS)
        chk(
            T + "a non-Sony lens on Sony FE still shows only Sony",
            third.get("b") and third["b"] != "Sony" and third["m"] == "Sony FE" and third_br["visible"] == ["Sony"] and third_br["lab"] == "Fotocamere con sensore APS-C",
            (third, third_br),
        )

        missing = pg.evaluate(
            """() => {
              const l = DB.L.find(x => String(x.u).split('/').filter(Boolean).pop() === 'sony-fe-35mm-f1-4-gm');
              if (!l) return {missing: true};
              pick(l); choose('apsc-fuji'); flush();
              return {n: l.n};
            }"""
        )
        pg.wait_for_timeout(200)
        miss = pg.evaluate(
            """() => {
              const nodes = document.querySelectorAll('.ol-giudizio');
              const lens = document.getElementById('lsel');
              const quick = document.getElementById('rapidoCard');
              const text = ((lens && lens.innerText) || '') + '\\n' + ((quick && quick.innerText) || '');
              return {n: nodes.length, text};
            }"""
        )
        chk(T + "lens without a verdict is Sony FE 35mm F/1.4 GM", "35mm" in missing.get("n", "") and "GM" in missing.get("n", ""), missing)
        chk(
            T + "no verdict: no OpticalLimits block anywhere and no Dato non disponibile",
            miss["n"] == 0
            and "Dato non disponibile" not in miss["text"]
            and "Giudizio OpticalLimits" not in miss["text"]
            and MISS not in miss["text"],
            miss["text"],
        )
        again = pg.evaluate(
            """() => {
              const l = DB.L.find(x => String(x.u).split('/').filter(Boolean).pop() === 'sony-fe-85mm-f1-4-gm-ii');
              pick(l);
              flush();
              return document.querySelectorAll('.ol-giudizio').length;
            }"""
        )
        pg.wait_for_timeout(150)
        back_block = pg.evaluate(BLOCK)
        chk(
            T + "a later lens with a verdict shows the block again in the result and on the card",
            again == 2 and back_block["same"] and back_block["nQuick"] == 1 and back_block["nLens"] == 1 and "95/100" in back_block["quickText"],
            (again, back_block.get("quickText")),
        )

        for mount, brand in (("Fujifilm X", "Fujifilm"), ("Fujifilm G (GFX)", "Fujifilm"), ("Nikon Z", "Nikon"), ("Nikon F", "Nikon"), ("Pentax K", "Pentax")):
            got = pg.evaluate(PICK, mount)
            pg.wait_for_timeout(150)
            row = pg.evaluate(BRANDS)
            chk(
                T + f"{mount}: APS-C row shows only {brand}",
                got.get("m") == mount and row["lab"] == "Fotocamere con sensore APS-C" and row["visible"] == [brand] and row["all"] == ["Fujifilm", "Sony", "Nikon", "Pentax"],
                (got, row),
            )

        canon = pg.evaluate(PICK, "Canon EF")
        pg.wait_for_timeout(150)
        empty = pg.evaluate(BRANDS)
        chk(
            T + "Canon EF on the APS-C 1.5x row: label stays, no brand logo (that mount is not in the row)",
            canon.get("m") == "Canon EF" and empty["lab"] == "Fotocamere con sensore APS-C" and empty["visible"] == [] and empty["all"] == ["Fujifilm", "Sony", "Nikon", "Pentax"],
            (canon, empty),
        )

        pg.evaluate("() => { dropLens(true); flush(); }")
        pg.wait_for_timeout(250)
        back = pg.evaluate(BRANDS)
        gone = pg.evaluate("() => document.querySelector('#rapidoCard .ol-giudizio')")
        chk(T + "no lens again: judgement block removed from the quick result", gone is None, gone)
        chk(
            T + "no lens again: APS-C logos are Fujifilm, Sony, Nikon and Pentax",
            back["lab"] == "Fotocamere con sensore APS-C" and back["visible"] == ["Fujifilm", "Sony", "Nikon", "Pentax"],
            back,
        )
        chk(T + "no JavaScript errors", not errs, errs[:3])
        ctx.close()
    b.close()

print(f"\n{len(OK)} PASS, {len(FAIL)} FAIL")
sys.exit(1 if FAIL else 0)
